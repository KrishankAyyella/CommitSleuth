#!/usr/bin/env python3
"""
Phase-0 pre-flight analysis for the CrashLocator reframe.
Measures the automatable evidence for the audit thesis and emits a
30-bug worksheet for manual causal-origin labeling.
Run:  python3 preflight/analyze_preflight.py
"""
import json, re, csv, os
from collections import Counter

DATA = "data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl"
OUT  = "preflight"
os.makedirs(OUT, exist_ok=True)
bugs = [json.loads(l) for l in open(DATA)]
N = len(bugs)

cfile = re.compile(r'([a-zA-Z0-9_./-]+\.[ch]):\d+')
def crash_files(d): return set(m.group(1).lstrip('./') for m in cfile.finditer(d or ''))
def crash_funcs(d):
    fs=set()
    for m in re.finditer(r'\]\s*([a-z_][a-zA-Z0-9_]+)\+0x', d or ''): fs.add(m.group(1))
    for m in re.finditer(r'\.[ch]:\d+\s+([a-z_][a-zA-Z0-9_]+)\+0x', d or ''): fs.add(m.group(1))
    return fs
def toks(s): return set(re.split(r'[^a-z0-9]+', (s or '').lower())) - {''}
def has_crash(d): return bool(re.search(r'Call Trace|call trace|\bRIP\b|Oops|BUG:|WARNING:|kernel panic|stack backtrace', d or ''))

# ---- Metrics ----
crash_txt = [b for b in bugs if crash_files(b.get('description',''))]
same = sum(1 for b in crash_txt if b['paths'][0] in crash_files(b['description'])
           or any(b['paths'][0].split('/')[-1]==c.split('/')[-1] for c in crash_files(b['description'])))
cf_bugs = [b for b in bugs if crash_funcs(b.get('description',''))]
fdiv = sum(1 for b in cf_bugs if not (crash_funcs(b['description']) & set(b.get('methods') or [])))
comp_leak = sum(1 for b in bugs if toks(b.get('Component','')) & toks(b['paths'][0]))

stats = {
  "n_bugs": N,
  "pct_multi_file": round(sum(len(b['paths'])>1 for b in bugs)/N*100,1),
  "pct_with_crash_signal": round(sum(has_crash(b.get('description','')) for b in bugs)/N*100,1),
  "crash_names_file_n": len(crash_txt),
  "crash_points_elsewhere_pct": round((len(crash_txt)-same)/max(len(crash_txt),1)*100,1),
  "crash_func_n": len(cf_bugs),
  "fixed_func_not_in_trace_pct": round(fdiv/max(len(cf_bugs),1)*100,1),
  "component_token_in_fixpath_pct": round(comp_leak/N*100,1),
}
json.dump(stats, open(f"{OUT}/preflight_stats.json","w"), indent=2)
print(json.dumps(stats, indent=2))

# ---- 30-bug worksheet: prioritize crash bugs, then diversify by component ----
crash_ids = [b for b in bugs if has_crash(b.get('description',''))]
seen_comp=set(); rest=[]
for b in bugs:
    if b in crash_ids: continue
    c=b.get('Component','')
    if c not in seen_comp: seen_comp.add(c); rest.append(b)
sample = (crash_ids[:20] + rest)[:30]

def clip(s,n): return re.sub(r'\s+',' ',str(s or ''))[:n]
with open(f"{OUT}/labeling_worksheet.csv","w",newline='') as f:
    w=csv.writer(f)
    w.writerow(["bug_id","component","kernel_ver","reported","fix_file","fix_methods",
                "crash_files_parsed","crash_funcs_parsed","URL",
                "[FILL] root_cause_file","[FILL] root_cause==fix_file? (Y/N)",
                "[FILL] bug_class (simple/race/UAF/leak/logic/other)","[FILL] notes"])
    for b in sample:
        w.writerow([b['id'], b.get('Component',''), b.get('Kernel Version',''), b.get('Reported',''),
                    b['paths'][0], "|".join(b.get('methods') or []),
                    "|".join(sorted(crash_files(b.get('description','')))[:5]),
                    "|".join(sorted(crash_funcs(b.get('description','')))[:6]),
                    b.get('URL',''), "","","",""])

# ---- Human-readable packets ----
with open(f"{OUT}/labeling_packets.md","w") as f:
    f.write("# 30-Bug Labeling Packets\n\nFor each bug: decide the TRUE root-cause file, whether it equals the fixed file, and the bug class. ~10 min each.\n\n")
    for i,b in enumerate(sample,1):
        f.write(f"\n---\n\n## {i}. Bug {b['id']} — {clip(b.get('title'),120)}\n\n")
        f.write(f"- **Component:** {b.get('Component','')}  |  **Kernel:** {b.get('Kernel Version','')}  |  **Reported:** {b.get('Reported','')}\n")
        f.write(f"- **Fixed file:** `{b['paths'][0]}`  |  **Fixed fn:** {', '.join(b.get('methods') or [])}\n")
        cf=sorted(crash_files(b.get('description','')))
        if cf: f.write(f"- **Crash names files:** {', '.join(cf[:5])}\n")
        f.write(f"- **URL:** {b.get('URL','') or 'n/a'}\n\n")
        f.write(f"**Description (excerpt):** {clip(b.get('description'),700)}\n\n")
        patch = b.get('patch'); patch = patch[0] if isinstance(patch,list) and patch else patch
        f.write(f"**Patch (excerpt):**\n```\n{clip(patch,700)}\n```\n")
print(f"\nWrote: {OUT}/labeling_worksheet.csv, {OUT}/labeling_packets.md, {OUT}/preflight_stats.json")
print("Sample size:", len(sample), "| crash-signal bugs in sample:", sum(1 for b in sample if has_crash(b.get('description',''))))
