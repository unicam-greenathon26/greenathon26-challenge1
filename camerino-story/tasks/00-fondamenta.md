# Task 00 – Fondamenta (da fare PRIMA, un solo agente, ~25 min)

Obiettivo: lasciare un repo che si avvia, con DB, client OpenRouter verificato e stub degli endpoint. Così i 3 agenti successivi possono lavorare in parallelo senza aspettarsi. Leggi `CLAUDE.md` prima di iniziare.

## File che possiedi
`docker-compose.yml`, `.env.example`, `.gitignore`, `backend/pyproject.toml`, `backend/schema.sql`, `backend/scripts/smoke_openrouter.py`, `backend/app/{main,config,db,models,llm,retrieve}.py`, `backend/app/api/admin.py` (solo stub), `backend/app/api/story.py` (solo stub), le cartelle vuote `backend/app/ingest/` e `backend/app/story/` (con `__init__.py`).

## Passi

1. **docker-compose.yml**: un servizio `db` con immagine `pgvector/pgvector:pg16`, utente/password/db `greenathon`, porta 5432, volume persistente. Monta `backend/schema.sql` in `/docker-entrypoint-initdb.d/`.
2. **.env.example** con le variabili di `CLAUDE.md`. `.gitignore` con `.env`, `backend/data/`, `node_modules`, `.venv`.
3. **Backend con uv**: `uv init`, dipendenze: `fastapi uvicorn[standard] psycopg[binary,pool] pgvector httpx trafilatura selectolax pillow pydantic-settings openai`.
4. **config.py**: `Settings` di pydantic-settings che legge `.env` dalla root del repo.
5. **db.py**: `ConnectionPool` di psycopg con `pgvector.psycopg.register_vector` su ogni connessione. Funzione di comodo `get_conn()` (context manager). Niente ORM.
6. **models.py**: i modelli Pydantic esattamente come i tipi del contratto in `CLAUDE.md` (Place, Nearby, Image, Source, Card, Section, StoryStartRequest, StoryStartResponse, AskRequest, AskResponse, StoryFull).
7. **llm.py**: client OpenRouter.
   - `async def embed_texts(texts: list[str]) -> list[list[float]]` → POST `{BASE_URL}/embeddings` con httpx, a batch da 32.
   - `async def embed_image(image_bytes: bytes, mime: str, text: str | None = None) -> list[float]` → input multimodale. Il formato documentato da OpenRouter è un `input` il cui elemento ha un array `content` con oggetti `image_url` (più un eventuale `text`). Usa una data URL base64. **Verifica il formato esatto** nella documentazione (`https://openrouter.ai/docs/api-reference/embeddings`) e con lo smoke test.
   - `async def chat_json(system: str, user: str, schema: dict | None = None, temperature: float = 0.4) -> dict` → SDK `openai` con `base_url` di OpenRouter. Usa `response_format` con `json_schema` se c'è lo schema, altrimenti `json_object`. Fai il parse; se il JSON non è valido riprova una volta, poi solleva un errore.
   - Header `HTTP-Referer` e `X-Title: Greenathon Camerino` su tutte le chiamate.
8. **retrieve.py** (lo usano sia l'ingestion/admin sia la storia):
   - `search_chunks(query_vec, k=8, min_score=0.0) -> list[dict]` con `id, score, content, title, url, page_id` (score = `1 - (embedding <=> q)`).
   - `search_images(query_vec, k=6, min_score=0.0) -> list[dict]` con `id, score, filename, alt, context, page_url`.
9. **scripts/smoke_openrouter.py** (non è un test: è un controllo una tantum del contratto con l'API):
   - embedda "Rocca di Camerino" e stampa la lunghezza del vettore;
   - embedda una piccola immagine generata con Pillow (un quadrato colorato) e stampa la lunghezza;
   - chiama `chat_json` con uno schema minimo e stampa il risultato.
   - **Se la dimensione non è 1024**: aggiorna `schema.sql` ed `EMBED_DIM`. Se lo slug del modello di embedding non funziona, prova `mongodb/voyage-multimodal-3.5` e aggiorna `.env.example` e `CLAUDE.md` (solo la riga del modello).
10. **api/story.py (stub)**: i 3 endpoint del contratto che restituiscono dati finti ma validi (una storia sulla "Rocca" con 3 card, `image: null`). **api/admin.py (stub)**: gli endpoint admin che restituiscono liste vuote o `{id: 1}`.
11. **main.py**: app FastAPI, include i due router con prefisso `/api`, monta `StaticFiles` su `/images` (da `IMAGES_DIR`, crea la cartella se non esiste) e serve `app/static/admin.html` su `/admin` (se il file non esiste ancora, restituisci un HTML placeholder).

## Fatto quando
- `docker compose up -d` avvia il DB con le tabelle.
- `uv run python scripts/smoke_openrouter.py` stampa due vettori della dimensione giusta e un JSON.
- `uv run uvicorn app.main:app --reload` risponde su `/api/story/start` con lo stub.

Riepilogo finale: comandi di avvio, slug e dimensione di embedding confermati, eventuali scostamenti dal contratto.
