#!/bin/bash
# expand_kernel_source.sh
# ========================
# Adds fs/, mm/, net/, arch/, kernel/, include/ to the sparse git checkout
# at data/linux/, then rebuilds ChromaDB from all indexed files.
#
# Run from project root: bash expand_kernel_source.sh
# Estimated time: ~5-10 min (download) + ~10-20 min (re-index)

set -e
LINUX_DIR="data/linux"

echo "======================================"
echo " CrashLocator — Expand Kernel Source"
echo "======================================"

# ── Verify this is a git repo with sparse-checkout ────────────────────────
if [ ! -d "$LINUX_DIR/.git" ]; then
    echo "ERROR: $LINUX_DIR is not a git repository."
    echo "Expected a sparse checkout of the Linux kernel."
    echo ""
    echo "To create one from scratch:"
    echo "  mkdir -p $LINUX_DIR && cd $LINUX_DIR"
    echo "  git init"
    echo "  git remote add origin https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git"
    echo "  git sparse-checkout init --cone"
    echo "  git sparse-checkout set drivers"
    echo "  git fetch --depth=1 origin v6.1"
    echo "  git checkout v6.1"
    exit 1
fi

echo ""
echo "[1/4] Current sparse-checkout dirs:"
cd "$LINUX_DIR"
git sparse-checkout list 2>/dev/null || echo "  (sparse-checkout not initialized)"

# ── Directories to add ────────────────────────────────────────────────────
NEW_DIRS=(
    "kernel"
    "mm"
    "fs"
    "net"
    "arch"
    "include"
    "block"
    "ipc"
    "lib"
    "security"
)

echo ""
echo "[2/4] Adding subsystem directories to sparse-checkout..."
# Make sure sparse-checkout is in cone mode
git sparse-checkout init --cone 2>/dev/null || true

# Get current set and add new dirs
CURRENT=$(git sparse-checkout list 2>/dev/null | tr '\n' ' ')
git sparse-checkout set $CURRENT ${NEW_DIRS[@]}

echo "  Updated sparse-checkout:"
git sparse-checkout list

echo ""
echo "[3/4] Fetching new directories from remote (depth=1)..."
# Pull just the new paths
git fetch --depth=1 origin HEAD 2>&1 | tail -5

echo ""
echo "  Directories now present:"
ls -1 . | grep -v '^\.' | head -20

cd - > /dev/null

# ── Count files available ─────────────────────────────────────────────────
echo ""
echo "[4/4] File count by subsystem:"
for dir in drivers kernel mm fs net arch include block; do
    count=$(find "$LINUX_DIR/$dir" -name "*.[ch]" 2>/dev/null | wc -l | tr -d ' ')
    echo "  $dir/  →  $count .c/.h files"
done

echo ""
echo "======================================"
echo " Now rebuilding ChromaDB index..."
echo " Run: python3 rebuild_chromadb.py"
echo "======================================"
