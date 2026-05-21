#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$DIR/venv"
PID_FILE="$DIR/server.pid"
LOG_FILE="$DIR/logs/server.log"

mkdir -p "$DIR/logs" "$DIR/data/chroma"

if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
    echo "[semantic-memory] Déjà en cours (PID $(cat "$PID_FILE"))"
    exit 0
fi

> "$LOG_FILE"

"$VENV/bin/python" "$DIR/server.py" >> "$LOG_FILE" 2>&1 &
echo $! > "$PID_FILE"
echo "[semantic-memory] Démarré (PID $!)"
