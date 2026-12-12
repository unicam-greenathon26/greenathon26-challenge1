#!/bin/bash
# Demo pubblica: avvia database, backend e sito (build di produzione) e li lascia accesi anche a terminale chiuso.
#   ./demo.sh start | tunnel | stop | status
# Il sito risponde su http://127.0.0.1:4173. `tunnel` lo espone con un quick tunnel di Cloudflare (cloudflared):
# l'indirizzo pubblico è casuale e CAMBIA ogni volta che il tunnel riparte, quindi `tunnel` rifà anche il QR
# (camerino-story-qr.png). `stop` e `start` non toccano il tunnel, così l'indirizzo resta lo stesso.
# Per chiudere il tunnel: pkill -f "cloudflared tunnel --url http://127.0.0.1:4173"
# Sulla rete dell'università Cloudflare non passa (porta 7844 bloccata): lì si usa ngrok, che esce dalla 443.
# QR per un altro indirizzo: swift tools/qr.swift <indirizzo> camerino-story-qr.png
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

tunnel_url() { grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' "$LOGS/tunnel.log" 2>/dev/null | tail -1 || true; }
tunnel_up() { pgrep -f "cloudflared tunnel --url http://127.0.0.1:$WEB_PORT" >/dev/null; }

status() {
  echo "database (docker)        : $(docker compose ps --status running -q db 2>/dev/null | grep -q . && echo acceso || echo SPENTO)"
  echo "backend  :$BACKEND_PORT            : $(up http://127.0.0.1:$BACKEND_PORT/openapi.json)"
  echo "sito     :$WEB_PORT            : $(up http://127.0.0.1:$WEB_PORT/)"
  echo "archivio :8000 (a parte) : $(up http://127.0.0.1:8000/api/stats)"
  echo "tunnel Cloudflare        : $(tunnel_up && tunnel_url || echo "spento (./demo.sh tunnel)")"
  echo "tunnel ngrok             : $(curl -s -m 2 http://127.0.0.1:4040/api/tunnels 2>/dev/null | python3 -c "import sys,json; print(next((t['public_url'] for t in json.load(sys.stdin)['tunnels'] if t['config']['addr'].endswith(':$WEB_PORT')), 'non punta al sito'))" 2>/dev/null || echo "non attivo")"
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
  tunnel)
    mkdir -p "$LOGS"
    if ! tunnel_up; then
      : > "$LOGS/tunnel.log"
      detach "$LOGS/tunnel.log" . cloudflared tunnel --url "http://127.0.0.1:$WEB_PORT" --no-autoupdate
      # l'indirizzo viene stampato subito, ma vale solo quando il tunnel si è davvero collegato a Cloudflare
      for _ in $(seq 1 60); do grep -q "Registered tunnel connection" "$LOGS/tunnel.log" && break; sleep 0.5; done
      if ! grep -q "Registered tunnel connection" "$LOGS/tunnel.log"; then
        pkill -f "cloudflared tunnel --url http://127.0.0.1:$WEB_PORT" || true
        echo "il tunnel Cloudflare non si collega da questa rete (serve la porta 7844 in uscita): QR non toccato."
        echo "dettagli in $LOGS/tunnel.log. Su questa rete usa ngrok (porta 443)."
        exit 1
      fi
    fi
    url=$(tunnel_url)
    echo "indirizzo pubblico: $url"
    swift tools/qr.swift "$url" camerino-story-qr.png
    ;;
  stop)
    for port in $WEB_PORT $BACKEND_PORT; do pid=$(pid_on $port); [ -z "$pid" ] || kill "$pid"; done
    echo "sito e backend fermati (il database resta acceso: docker compose stop db)"
    ;;
  status) status ;;
  *) echo "uso: $0 start|tunnel|stop|status"; exit 1 ;;
esac
