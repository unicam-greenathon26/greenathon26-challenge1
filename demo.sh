#!/bin/bash
# Demo pubblica: avvia database, backend e sito (build di produzione) e li lascia accesi anche a terminale chiuso.
#   ./demo.sh start | stop | status
# Il sito risponde su http://localhost:4173: è la porta da dare al tunnel pubblico (es. `ngrok http 4173`).
# L'archivio del gioco e del festival (Heritage RAG, porta 8000) è un altro progetto e si avvia a parte.
set -euo pipefail
cd "$(dirname "$0")"
BACKEND_PORT=8001   # la 8000 su questa macchina è dell'Heritage RAG
WEB_PORT=4173
LOGS="$PWD/.demo"

pid_on() { lsof -ti "tcp:$1" -sTCP:LISTEN 2>/dev/null | head -1 || true; }
up() { curl -s -m 3 -o /dev/null "$1" && echo "acceso" || echo "SPENTO"; }

# detach <log> <cartella> <comando...>: processo staccato da questo terminale (sessione propria)
detach() {
  local log=$1 dir=$2; shift 2
  (cd "$dir" && LOG="$log" perl -MPOSIX -e 'exit if fork; setsid(); open STDIN, "<", "/dev/null"; open STDOUT, ">>", $ENV{LOG}; open STDERR, ">&", \*STDOUT; exec @ARGV or die "exec: $!"' "$@")
}

status() {
  echo "database (docker)        : $(docker compose ps --status running -q db 2>/dev/null | grep -q . && echo acceso || echo SPENTO)"
  echo "backend  :$BACKEND_PORT            : $(up http://127.0.0.1:$BACKEND_PORT/openapi.json)"
  echo "sito     :$WEB_PORT            : $(up http://127.0.0.1:$WEB_PORT/)"
  echo "archivio :8000 (a parte) : $(up http://127.0.0.1:8000/api/stats)"
}

case "${1:-status}" in
  start)
    mkdir -p "$LOGS"
    docker compose up -d db
    [ -n "$(pid_on $BACKEND_PORT)" ] || detach "$LOGS/backend.log" backend uv run --frozen uvicorn app.main:app --port $BACKEND_PORT
    (cd frontend && npx vite build)
    old=$(pid_on $WEB_PORT); [ -z "$old" ] || kill "$old"
    detach "$LOGS/web.log" frontend env VITE_API_TARGET=http://localhost:$BACKEND_PORT npx vite preview --host 127.0.0.1 --port $WEB_PORT --strictPort
    for _ in $(seq 1 40); do curl -s -m 2 -o /dev/null "http://127.0.0.1:$BACKEND_PORT/openapi.json" && curl -s -m 2 -o /dev/null "http://127.0.0.1:$WEB_PORT/" && break; sleep 0.5; done
    status
    ;;
  stop)
    for port in $WEB_PORT $BACKEND_PORT; do pid=$(pid_on $port); [ -z "$pid" ] || kill "$pid"; done
    echo "sito e backend fermati (il database resta acceso: docker compose stop db)"
    ;;
  status) status ;;
  *) echo "uso: $0 start|stop|status"; exit 1 ;;
esac
