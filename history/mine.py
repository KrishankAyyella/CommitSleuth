#!/usr/bin/env python3
"""
Mine (commit message -> changed files) pairs from Linux git history.

This is the signal the LinuxFLBench authors said they could not use:
  "we do not leverage this historical bug fix feature of BugLocator
   due to the unavailability of the necessary data."

Mines year by year so each run fits in an interactive timeout; re-run until
it prints DONE.

Output: history/data/commits_YYYY.jsonl.gz
  {"d": "2011-03-04", "s": "subject line", "f": ["fs/ext4/super.c", ...]}

Run repeatedly:  python3 history/mine.py
"""
import os, sys, gzip, json, subprocess, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(ROOT, "linux-history")
OUT = os.path.join(ROOT, "history/data")
os.makedirs(OUT, exist_ok=True)

# LinuxFLBench bugs span 2003-2020; git history starts 2005.
YEARS = list(range(2005, 2022))
MAX_FILES = 12          # skip mega-commits (tree-wide renames etc.) as noise
BUDGET = 33


def mine_year(y):
    dst = os.path.join(OUT, f"commits_{y}.jsonl.gz")
    if os.path.exists(dst):
        return False
    cmd = ["git", "-C", REPO, "log", "--no-merges", "--no-renames",
           "--name-only", "--format=@@@%ad|%s", "--date=short",
           f"--since={y}-01-01", f"--until={y}-12-31"]
    p = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    n = 0
    tmp = dst + ".tmp"
    with gzip.open(tmp, "wt") as out:
        date = subj = None
        files = []

        def flush():
            nonlocal n, date, subj, files
            if date and files and len(files) <= MAX_FILES:
                out.write(json.dumps({"d": date, "s": subj, "f": files}) + "\n")
                n += 1
            date = subj = None
            files = []

        for line in p.stdout.splitlines():
            if line.startswith("@@@"):
                flush()
                body = line[3:]
                if "|" in body:
                    date, subj = body.split("|", 1)
            elif line.strip():
                if line.endswith((".c", ".h")):
                    files.append(line.strip())
        flush()
    os.replace(tmp, dst)
    print(f"  {y}: {n} commits")
    return True


def main():
    t0 = time.time()
    did = False
    for y in YEARS:
        if time.time() - t0 > BUDGET:
            print("budget reached - run again")
            return
        if mine_year(y):
            did = True
    if not did or all(os.path.exists(os.path.join(OUT, f"commits_{y}.jsonl.gz"))
                      for y in YEARS):
        total = 0
        for y in YEARS:
            fp = os.path.join(OUT, f"commits_{y}.jsonl.gz")
            if os.path.exists(fp):
                with gzip.open(fp, "rt") as f:
                    total += sum(1 for _ in f)
        print(f"DONE - {total} commits mined across {len(YEARS)} years")


if __name__ == "__main__":
    main()
