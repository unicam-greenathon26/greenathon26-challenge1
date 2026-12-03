FROM python:3.12-slim
# versione fissa: con "latest" Docker ricontrolla/riscarica l'immagine a ogni build
COPY --from=ghcr.io/astral-sh/uv:0.11.16 /uv /usr/local/bin/uv
WORKDIR /srv/backend
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/srv/backend/.venv/bin:$PATH"
COPY pyproject.toml uv.lock ./
# cache di uv tra una build e l'altra: se cambia uv.lock scarica solo i pacchetti nuovi
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project
COPY app ./app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
