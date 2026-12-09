#!/usr/bin/env bash
# Install, build the knowledge base and start the web interface.
#   ./run.sh            install if needed, build, serve on http://127.0.0.1:8000
#   ./run.sh build      install if needed and build only
#   ./run.sh serve      serve only (knowledge base already built)
#   ./run.sh test       structural tests + labelled claim evaluation
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
SPACY_BASE=https://github.com/explosion/spacy-models/releases/download

install() {
  if [ ! -x "$PY" ]; then
    command -v uv >/dev/null || { echo "uv is required: https://docs.astral.sh/uv/"; exit 1; }
    uv venv --python 3.12 .venv
    uv pip install --python "$PY" -r requirements.txt
    uv pip install --python "$PY" \
      "it_core_news_md @ $SPACY_BASE/it_core_news_md-3.8.0/it_core_news_md-3.8.0-py3-none-any.whl" \
      "en_core_web_md @ $SPACY_BASE/en_core_web_md-3.8.0/en_core_web_md-3.8.0-py3-none-any.whl"
  fi
  "$PY" scripts/download_models.py
}

case "${1:-all}" in
  build) install; "$PY" -m heritage_rag.pipeline ;;
  serve) exec "$PY" -m heritage_rag.api ;;
  test)  "$PY" -m pytest -q tests/test_knowledge_base.py; "$PY" -m heritage_rag.evaluate --json; "$PY" -m heritage_rag.report ;;
  all)   install; "$PY" -m heritage_rag.pipeline; exec "$PY" -m heritage_rag.api ;;
  *)     echo "usage: ./run.sh [build|serve|test]"; exit 2 ;;
esac
