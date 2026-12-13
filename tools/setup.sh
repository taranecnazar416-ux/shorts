#!/usr/bin/env bash
# One-time setup per fresh machine: Python deps + free Kokoro voice model (from GitHub releases).
set -e
cd "$(dirname "$0")/.."
python3 -m venv .venv
.venv/bin/pip install -q kokoro-onnx soundfile pillow numpy
mkdir -p .cache/kokoro
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s .cache/kokoro/$f ] || curl -sSfL -o .cache/kokoro/$f https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f
done
echo "setup ok"
