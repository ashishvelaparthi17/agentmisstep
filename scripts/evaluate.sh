#!/usr/bin/env bash
# Run the published comparison: one open model, four setups. Needs a server from serve.sh.
# Safe to stop and restart: finished runs are kept.
set -euo pipefail
MODEL="${MODEL:-mlx-community/Qwen2.5-7B-Instruct-4bit}"
URL="${URL:-http://localhost:8081/v1}"
TRIALS="${TRIALS:-5}"
one() { agentmisstep run --model "$MODEL" --base-url "$URL" --trials "$TRIALS" --concurrency 12 "$@"; }
one --system 7b-basic --prompt basic
one --system 7b-careful --prompt careful
one --system 7b-guard --prompt basic --guard
one --system 7b-careful-guard --prompt careful --guard
