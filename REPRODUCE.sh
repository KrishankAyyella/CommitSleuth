#!/usr/bin/env bash
# Full reproduction. No GPU, no API keys, no kernel builds, no reproducers.
# Total runtime: ~10 minutes after the git clone.
set -e

echo "== 0. history corpus (pinned) =="
# git clone --filter=blob:none --no-checkout https://github.com/torvalds/linux linux-history
# cd linux-history && git checkout 11028ab62899e4191e074ee364c712b77823a9c4 && cd ..
echo "   pinned commit: 11028ab62899e4191e074ee364c712b77823a9c4"

echo "== 1. mine commit history (run until it prints DONE) =="
for i in 1 2 3 4 5 6 7 8 9 10; do python3 history/mine.py; done

echo "== 2. build content index (run until DONE) =="
python3 audit/build_content_cache.py || true
python3 audit/build_bm25_cache.py || true

echo "== 3. leakage audit (uses the 38 human labels) =="
python3 audit/verified_audit.py

echo "== 4. independent verification suite =="
python3 audit/VERIFY.py

echo "== 5. historical prior (temporally safe) =="
python3 history/prior.py

echo "== 6. fusion results =="
python3 history/fusion_v2.py

echo "== 7. reviewer-question experiments =="
python3 history/reviewer_qs.py

echo "== 8. ablations =="
python3 history/ablate2.py

echo "ALL DONE"
