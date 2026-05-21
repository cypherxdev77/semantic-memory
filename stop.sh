#!/usr/bin/env bash
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="$DIR/server.pid"

if [[ -f "$PID_FILE" ]]; then
    PID=$(cat "$PID_FILE")
    if kill -0 "$PID" 2>/dev/null; then
        kill "$PID"
        echo "[semantic-memory] Arrêté (PID $PID)"
    else
        echo "[semantic-memory] Process mort (PID $PID)"
    fi
    rm -f "$PID_FILE"
else
    echo "[semantic-memory] Aucun PID trouvé"
fi
