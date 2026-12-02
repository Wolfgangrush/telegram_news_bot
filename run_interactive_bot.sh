#!/bin/zsh

BASE_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$BASE_DIR" || exit 1

set -a
source "$BASE_DIR/.env"
set +a

"$BASE_DIR/.venv/bin/python" "$BASE_DIR/news_bot.py" --listen >> "$BASE_DIR/interactive_bot.log" 2>&1
