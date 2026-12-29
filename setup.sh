#!/bin/bash
# One-time setup (macOS, Intel / Apple Silicon). Usage: bash setup.sh
set -e
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "python3 not found. Run: xcode-select --install"; exit 1; }
python3 -m venv .venv
.venv/bin/python -m pip install -U pip
.venv/bin/python -m pip install -r requirements.txt
if command -v brew >/dev/null; then brew install tesseract tesseract-lang || true
else echo "Homebrew not found: install it from https://brew.sh to get Tesseract (OCR fallback)."; fi
echo "Done. Start the app with: bash run.sh"
