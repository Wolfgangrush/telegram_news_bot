#!/bin/zsh

BASE_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$BASE_DIR" || exit 1
LOG_FILE="$BASE_DIR/news_bot.log"

SLOT="${1:-auto}"

echo "[$(/bin/date '+%Y-%m-%d %H:%M:%S')] Scheduled digest started with slot $SLOT" >> "$LOG_FILE"

set -a
source "$BASE_DIR/.env"
set +a

"$BASE_DIR/.venv/bin/python" "$BASE_DIR/news_bot.py" --slot "$SLOT" >> "$LOG_FILE" 2>&1
EXIT_CODE=$?
echo "[$(/bin/date '+%Y-%m-%d %H:%M:%S')] Scheduled digest finished with exit code $EXIT_CODE" >> "$LOG_FILE"
exit $EXIT_CODE
