#!/usr/bin/env bash
# Serve a free open model locally on Apple Silicon.
set -euo pipefail
exec python -m mlx_lm server --model "${MODEL:-mlx-community/Qwen2.5-7B-Instruct-4bit}" --port "${PORT:-8081}"
