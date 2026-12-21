#!/usr/bin/env bash
# Full reproduction. No GPU, no API keys, no kernel builds, no reproducers.
# Total runtime: ~15 minutes after the git clone.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

echo "== 0a. pinned sources =="
# TWO DIFFERENT COMMITS, DELIBERATELY. An earlier version of this script told you to
# check both out at 11028ab6 and called them "the SAME pinned commit". That was wrong
# and self-defeating: 11028ab6 yields 63,815 .c/.h files, so following those
# instructions tripped this script's own candidate-set assertion below. Verified
# 2026-12-21 by `git ls-tree -r --name-only <sha> | grep -cE '\.(c|h)$'` on a fresh
# torvalds/linux clone.
#
# 1. Candidate set -- the ~55k files the retriever ranks (data/linux).
#    This is the tree the published evaluation was run against. It is a mid-merge-window
#    commit between v5.19 (54,499 files) and v6.0 (55,191); NO release tag equals 55,054,
#    so the tag cannot be substituted.
#      git clone https://github.com/torvalds/linux data/linux
#      cd data/linux && git checkout 79b7e67bb9747e621ff1b646a125fbea26e08d56 && cd ../..
#
# 2. History corpus -- commit metadata only, no blobs needed (linux-history).
#    Mined far past the candidate tree ON PURPOSE. prior.py filters to commits strictly
#    before each bug's report date, so a later clone only widens the pool it filters
#    from; it cannot leak future commits into a bug's score.
#      git clone --filter=blob:none --no-checkout https://github.com/torvalds/linux linux-history
#      cd linux-history && git checkout 11028ab62899e4191e074ee364c712b77823a9c4 && cd ..
KERNEL_SHA="79b7e67bb9747e621ff1b646a125fbea26e08d56"   # 2022-08-05, candidate set
HISTORY_SHA="11028ab62899e4191e074ee364c712b77823a9c4"  # 2026-07-29, mining corpus
EXPECTED_CANDIDATES=55054
echo "   candidate tree : $KERNEL_SHA"
echo "   history corpus : $HISTORY_SHA"

echo "== 0b. ASSERT candidate set matches the published evaluation =="
# The candidate set defines every reported number. If data/linux is checked out at a
# different commit, results shift silently. Fail loudly instead.
if [ -d data/linux ]; then
  # -type f alone is WRONG here and silently undercounts by 13. The tree carries 13
  # committed symlinks with .c/.h names (mode 120000, e.g. include/dt-bindings/input/
  # linux-event-codes.h). audit/audit.py builds the candidate set with os.walk, which
  # lists symlinks-to-files in `fnames`, so the pipeline counts them and the published
  # figure is 55,054. With -type f this assertion reported 55,041 and aborted on a
  # CORRECT tree -- a false alarm on the one check meant to catch a wrong tree.
  N_CAND=$(find data/linux \( -name '*.c' -o -name '*.h' \) \( -type f -o -type l \) | wc -l | tr -d ' ')
  echo "   candidate .c/.h files: $N_CAND (expected $EXPECTED_CANDIDATES)"
  if [ "$N_CAND" -ne "$EXPECTED_CANDIDATES" ]; then
    echo "   ERROR: candidate-set mismatch. data/linux is NOT at $KERNEL_SHA."
    echo "          Every reported number depends on this. Refusing to continue."
    exit 1
  fi
  ACTUAL_KERNEL_SHA=$(git -C data/linux rev-parse HEAD 2>/dev/null || echo "unknown")
  if [ "$ACTUAL_KERNEL_SHA" != "$KERNEL_SHA" ]; then
    echo "   ERROR: data/linux HEAD is $ACTUAL_KERNEL_SHA, expected $KERNEL_SHA."
    echo "          The file count matched but the commit did not. Refusing to continue."
    exit 1
  fi
  echo "   data/linux HEAD verified at pinned commit"
else
  echo "   ERROR: data/linux missing. Clone it at $KERNEL_SHA (see above)."
  exit 1
fi

echo "== 0c. ASSERT history corpus is at its own pinned commit =="
# Not fatal on its own -- the temporal filter protects correctness -- but an unpinned
# corpus makes the mined-commit count drift between runs, so report it loudly.
if [ -d linux-history ]; then
  ACTUAL_HISTORY_SHA=$(git -C linux-history rev-parse HEAD 2>/dev/null || echo "unknown")
  echo "   linux-history HEAD: $ACTUAL_HISTORY_SHA"
  if [ "$ACTUAL_HISTORY_SHA" != "$HISTORY_SHA" ]; then
    echo "   WARNING: history corpus is NOT at $HISTORY_SHA."
    echo "            Mined-commit totals will differ from the published 874,211."
  fi
else
  echo "   ERROR: linux-history missing. Clone it at $HISTORY_SHA (see above)."
  exit 1
fi

echo "== 0d. ASSERT the benchmark dataset is present =="
# data/LinuxFLBench is recorded as a gitlink (mode 160000, commit de65c395) but the
# repository has NO .gitmodules, so `git submodule update --init` cannot resolve it --
# no URL was ever committed. A fresh clone therefore gets an EMPTY directory, and
# history/prior.py:25 hits FileNotFoundError. Same class of defect as the /tmp labels.
# Fix properly by committing a .gitmodules with the upstream URL; guard it here so the
# failure is legible instead of a traceback 12 minutes into a mining run.
DATASET="data/LinuxFLBench/dataset/LINUXFLBENCH_dataset.jsonl"
if [ ! -f "$DATASET" ]; then
  echo "   ERROR: $DATASET missing."
  echo "          data/LinuxFLBench is an unresolvable gitlink (no .gitmodules)."
  echo "          Populate it from the LinuxFLBench release at commit de65c395,"
  echo "          then re-run. Refusing to continue."
  exit 1
fi
echo "   dataset present: $(wc -l < "$DATASET" | tr -d ' ') bugs"

echo "== 0e. bootstrap human-verified leakage labels =="
# 38 hand-verified labels (34 leaked / 4 clean-of-the-flagged) live in the repo at
# labels/labels_verified.csv. The analysis scripts read /tmp/labels_clean.csv, so we
# stage them here. Without this step the audit and fusion scripts cannot run.
cp labels/labels_verified.csv /tmp/labels_clean.csv
echo "   staged $(( $(grep -c ',' labels/labels_verified.csv) - 1 )) labels -> /tmp/labels_clean.csv"

echo "== 1. mine commit history (resumable; loops until complete) =="
# mine.py processes a chunk per invocation and is resumable. Loop until it reports
# completion rather than guessing an iteration count.
for i in $(seq 1 40); do
  if python3 history/mine.py | tee /tmp/mine_last.log | grep -q "DONE"; then
    echo "   mining complete after $i pass(es)"
    break
  fi
  if [ "$i" -eq 40 ]; then
    echo "   ERROR: mining did not complete in 40 passes."
    exit 1
  fi
done

echo "== 2. build content index =="
python3 audit/build_content_cache.py
python3 audit/build_bm25_cache.py

echo "== 3. leakage audit (uses the 38 human labels) =="
python3 audit/verified_audit.py

echo "== 4. independent verification suite =="
python3 audit/VERIFY.py

echo "== 5. historical prior (temporally safe, tuned df cap) =="
python3 history/prior.py

echo "== 6. fusion results (cascade + weighted RRF + standalone retriever) =="
python3 history/fusion_v2.py

echo "== 7. reviewer-question experiments =="
python3 history/reviewer_qs.py

echo "== 8. ablations =="
python3 history/ablate2.py

echo "== 9. df-cap tuning on the temporal split (held-out result) =="
python3 history/dfcap_tuned.py

echo "ALL DONE"
