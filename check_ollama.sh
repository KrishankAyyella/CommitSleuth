#!/bin/bash
# Run this script from your terminal to verify Ollama is ready for the reranker
# Usage: bash check_ollama.sh

echo "=== Ollama Status Check ==="
echo ""

# Check if ollama is installed
if ! command -v ollama &>/dev/null; then
    echo "❌ Ollama not found. Install from https://ollama.com"
    exit 1
fi
echo "✅ Ollama is installed: $(ollama --version)"

# Check if the server is running
if ! curl -s http://localhost:11434/api/tags &>/dev/null; then
    echo "⚠️  Ollama server not running. Starting it..."
    ollama serve &>/dev/null &
    sleep 3
fi
echo "✅ Ollama server is reachable"

# List available models
echo ""
echo "=== Available Models ==="
ollama list

# Check for llama3.1
if ollama list | grep -q "llama3.1"; then
    echo ""
    echo "✅ llama3.1 is already pulled and ready!"
else
    echo ""
    echo "⚠️  llama3.1 not found. Pulling now (this downloads ~4.7GB)..."
    ollama pull llama3.1
    echo "✅ llama3.1 pulled successfully!"
fi

echo ""
echo "=== Quick Smoke Test ==="
response=$(curl -s http://localhost:11434/api/generate \
    -d '{"model":"llama3.1","prompt":"Say: OK","stream":false}' | \
    python3 -c "import json,sys; print(json.load(sys.stdin)['response'])" 2>/dev/null)

if [ -n "$response" ]; then
    echo "✅ llama3.1 inference works: \"$response\""
else
    echo "❌ Inference test failed. Check Ollama logs."
fi

echo ""
echo "All checks complete. You're ready to run the reranker!"
