#!/usr/bin/env python3
"""
Generate the ONE thing Krishank needs to check by hand.

For every bug our detector flagged as "the report names the faulty file",
show the matched word and the sentence it appeared in, so a human can say
Y (really naming the file) or N (coincidence) in a few seconds.
"""
import json, os, re, csv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl")
# Writes the BLANK check sheet, not the filled-in labels. It used to land at
# CHECK_THIS.csv in the repo root, where it sat next to -- and was easily confused
# with -- the completed 38 labels. The completed labels are the irreplaceable
# artifact and live at labels/labels_verified.csv (staged by REPRODUCE.sh) and
# audit/human_labels.csv. This script regenerates only the empty worksheet, so it
# writes somewhere that cannot be mistaken for them.
OUT  = os.path.join(ROOT, "audit/check_sheet_blank.csv")

GENERIC = {"core","main","file","time","init","base","test","util","utils","data",
           "list","hash","lock","page","node","port","link","user","mode","type",
           "info","name","addr","size","stat","proc","dev","driver","drivers",
           "sound","video","audio","input","power","net","tree","table","queue",
           "event","timer","clock","cache","debug","error","print","string"}

rows = []
for line in open(DATA):
    b = json.loads(line)
    rep = f"{b.get('title','')}\n{b.get('description','')}"
    r, p = rep.lower(), b["paths"][0].lower()
    base = p.split("/")[-1]
    stem = base.rsplit(".", 1)[0]

    matched, kind = None, None
    if p in r:
        matched, kind = p, "FULL PATH"
    elif base in r:
        matched, kind = base, "FILENAME"
    elif len(stem) >= 4 and stem not in GENERIC and ("_" in stem or len(stem) >= 8):
        m = re.search(r"(?<![a-z0-9_])" + re.escape(stem) + r"(?![a-z0-9_])", r)
        if m:
            matched, kind = stem, "WORD"
    if not matched:
        continue

    i = r.find(matched)
    ctx = re.sub(r"\s+", " ", rep[max(0, i - 90): i + len(matched) + 90]).strip()
    rows.append([b["id"], kind, matched, b["paths"][0], f"...{ctx}...", ""])

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["bug_id", "match_type", "word_found", "correct_answer_file",
                "where_it_appears_in_the_report", "REALLY_NAMING_THE_FILE? (Y/N)"])
    w.writerows(rows)

print(f"{len(rows)} bugs to check -> {OUT}")
