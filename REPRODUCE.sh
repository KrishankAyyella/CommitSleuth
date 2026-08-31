#!/usr/bin/env bash
# Full reproduction. No GPU, no API keys, no kernel builds, no reproducers.
# Total runtime: ~15 minutes after the git clone.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

echo "== 0a. pinned sources =="
# History corpus (commit metadata only; no blobs needed):
#   git clone --filter=blob:none --no-checkout https://github.com/torvalds/linux linux-history
#   cd linux-history && git checkout 11028ab62899e4191e074ee364c712b77823a9c4 && cd ..
#
# Kernel source tree used as the candidate set (data/linux), SAME pinned commit:
#   git clone https://github.com/torvalds/linux data/linux
#   cd data/linux && git checkout 11028ab62899e4191e074ee364c712b77823a9c4 && cd ../..
PINNED_SHA="11028ab62899e4191e074ee364c712b77823a9c4"
EXPECTED_CANDIDATES=55054
echo "   pinned commit: $PINNED_SHA"

echo "== 0b. ASSERT candidate set matches the published evaluation =="
# The candidate set defines every reported number. If data/linux is checked out at a
# different commit, results shift silently. Fail loudly instead.
if [ -d data/linux ]; then
  N_CAND=$(find data/linux \( -name '*.c' -o -name '*.h' \) -type f | wc -l | tr -d ' ')
  echo "   candidate .c/.h files: $N_CAND (expected $EXPECTED_CANDIDATES)"
  if [ "$N_CAND" -ne "$EXPECTED_CANDIDATES" ]; then
    echo "   ERROR: candidate-set mismatch. data/linux is NOT at $PINNED_SHA."
    echo "          Every reported number depends on this. Refusing to continue."
    exit 1
  fi
else
  echo "   ERROR: data/linux missing. Clone it at the pinned SHA (see above)."
  exit 1
fi

echo "== 0c. bootstrap human-verified leakage labels =="
# 38 hand-verified labels (34 leaked / 4 clean-of-the-flagged) live in the repo at
# labels/labels_verified.csv. The analysis scripts read /tmp/labels_clean.csv, so we
# stage them here. Without this step the audit and fusion scripts cannot run.
cp labels/labels_verified.csv /tmp/labels_clean.csv
echo "   staged $(grep -c ',' labels/labels_verified.csv) rows -> /tmp/labels_clean.csv"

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
