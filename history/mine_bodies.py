#!/usr/bin/env python3
"""
Re-mine Linux history using FULL commit messages, not just subject lines.

Measured motivation: commit bodies contain ~18.5x more text than subjects.
Subjects say "iwlwifi: fix queue handling". Bodies say WHY -- the symptom, the
trigger, the mechanism -- which is the vocabulary a USER bug report actually
uses. That is exactly the matching problem we are trying to solve.

Boilerplate must be stripped or it becomes pure noise: Signed-off-by, Cc,
Reviewed-by, Fixes:, Link:, diffs quoted in the message, etc.

Resumable -- re-run until it prints DONE.
Output: history/data_full/commits_YYYY.jsonl.gz
"""
import os, re, gzip, json, subprocess, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(ROOT, "linux-history")
OUT = os.path.join(ROOT, "history/data_full")
os.makedirs(OUT, exist_ok=True)

YEARS = list(range(2005, 2022))
MAX_FILES = 12
MAX_CHARS = 4000          # cap enormous messages
BUDGET = 30

# lines that carry no symptom information
BOILER = re.compile(
    r"^\s*(signed-off-by|co-developed-by|cc|acked-by|reviewed-by|tested-by|"
    r"reported-by|suggested-by|reported-and-tested-by|link|fixes|bug|closes|"
    r"cherry picked from|references|see also|change-id|message-id|"
    r"patchwork|buglink|resolves|addresses)\s*:", re.I)
DIFFISH = re.compile(r"^\s*(diff --git|index [0-9a-f]{7}|[-+]{3} |@@ |[+-]\s*\w)")


def clean_message(msg):
    out = []
    for ln in msg.splitlines():
        if BOILER.match(ln) or DIFFISH.match(ln):
            continue
        out.append(ln)
    return " ".join(out)[:MAX_CHARS]


def mine_year(y):
    dst = os.path.join(OUT, f"commits_{y}.jsonl.gz")
    if os.path.exists(dst):
        return False
    # \x01 separates records, \x02 separates message from file list
    cmd = ["git", "-C", REPO, "log", "--no-merges", "--no-renames",
           "--name-only", "--format=%x01%ad%x02%B%x02", "--date=short",
           f"--since={y}-01-01", f"--until={y}-12-31"]
    p = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    n = 0
    tmp = dst + ".tmp"
    with gzip.open(tmp, "wt") as out:
        for rec in p.stdout.split("\x01"):
            if not rec.strip():
                continue
            parts = rec.split("\x02")
            if len(parts) < 3:
                continue
            date = parts[0].strip()
            msg = clean_message(parts[1])
            files = [l.strip() for l in parts[2].splitlines()
                     if l.strip().endswith((".c", ".h"))]
            if not files or len(files) > MAX_FILES or not date:
                continue
            out.write(json.dumps({"d": date, "s": msg, "f": files}) + "\n")
            n += 1
    os.replace(tmp, dst)
    print(f"  {y}: {n} commits")
    return True


def main():
    t0 = time.time()
    for y in YEARS:
        if time.time() - t0 > BUDGET:
            print("budget reached - run again")
            return
        mine_year(y)
    if all(os.path.exists(os.path.join(OUT, f"commits_{y}.jsonl.gz")) for y in YEARS):
        tot = 0
        for y in YEARS:
            with gzip.open(os.path.join(OUT, f"commits_{y}.jsonl.gz"), "rt") as f:
                tot += sum(1 for _ in f)
        print(f"DONE - {tot} commits with full messages")


if __name__ == "__main__":
    main()
