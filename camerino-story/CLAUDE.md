# Greenathon – Camerino Story (prototipo)

Prototipo da hackathon (3–4 ore). Un turista apre il sito, dice dove si trova a Camerino (testo libero e/o GPS) e riceve una pagina-storia: un'immagine del luogo al centro e 3 card (storia, cosa vedere, cosa fare). Poi fa domande e ogni risposta aggiunge una nuova sezione sotto (scroll story). I contenuti vengono SOLO da pagine già verificate, caricate da un admin tramite crawling e salvate in pgvector (RAG).

## Regole per tutti gli agenti (leggile prima di scrivere codice)

1. **Lavora solo sul tuo task** (`tasks/0X-*.md`) e **modifica solo i file che il task ti assegna**. Gli altri agenti lavorano in parallelo sullo stesso repo: se tocchi i loro file crei conflitti.
2. **Niente test.** Niente suite, niente TDD, niente file `test_*`. Verifica a mano in fretta (curl, aprire la pagina, guardare i log). Uno script di riproduzione si scrive solo quando c'è un bug concreto da isolare.
3. **Niente boilerplate o astrazioni "enterprise".** Niente ORM, niente repository pattern, niente DI container. Funzioni semplici, file piccoli.
4. **Il contratto qui sotto è legge.** Se ti serve cambiarlo, fermati e scrivilo nel riepilogo finale invece di cambiarlo da solo.
5. **Risparmia contesto:** leggi questo file, il tuo task e i file che possiedi. Non esplorare tutto il repo.
6. A fine lavoro scrivi un riepilogo di massimo 10 righe: cosa hai fatto, come si avvia, cosa manca.

## Stack

- **Backend:** Python 3.12, FastAPI, uvicorn, psycopg 3 + `pgvector` (package Python), httpx, trafilatura, selectolax, Pillow, pydantic-settings, `openai` SDK (solo per la chat). Gestione dipendenze con `uv`.
- **DB:** Postgres 16 + pgvector in Docker (`pgvector/pgvector:pg16`), avviato con docker-compose.
- **LLM e embedding:** tutto via **OpenRouter** (`https://openrouter.ai/api/v1`, API compatibile OpenAI).
  - Chat: `deepseek/deepseek-v4-flash` (il più economico della famiglia, ~0,09 $/M token in input). Nome in `LLM_MODEL`.
  - Embedding multimodale (testo e immagini nello stesso spazio): `voyageai/voyage-multimodal-3.5`, 1024 dimensioni. Nome in `EMBED_MODEL`. **Lo slug esatto va verificato** nel task 00 (su OpenRouter compare anche come `mongodb/voyage-multimodal-3.5`).
- **Geo:** OpenStreetMap. Nominatim per geocoding e reverse geocoding, Overpass per i punti d'interesse vicini.
- **Frontend:** Vite + Vue 3 + TypeScript + Tailwind CSS v4. SPA, niente SSR. In sviluppo usa il proxy di Vite verso il backend (niente CORS).
- **Admin:** una pagina HTML statica servita da FastAPI (`/admin`), JavaScript vanilla, nessuna build. Deve essere funzionale, non bella.
- Tutto gira **in locale**. Nessun deploy.

## Struttura del repo e proprietà dei file

```
greenathon/
├── CLAUDE.md                     # questo file (non modificarlo)
├── tasks/                        # i task per agente
├── docker-compose.yml            # 00
├── .env.example                  # 00
├── backend/
│   ├── pyproject.toml            # 00 (gli altri possono aggiungere dipendenze con `uv add`)
│   ├── schema.sql                # 00
│   ├── scripts/smoke_openrouter.py  # 00
│   ├── data/images/              # immagini scaricate (gitignored)
│   └── app/
│       ├── main.py               # 00: app, router, static /images e /admin
│       ├── config.py             # 00: settings da .env
│       ├── db.py                 # 00: connessione e pool
│       ├── models.py             # 00: modelli Pydantic del contratto (vedi sotto)
│       ├── llm.py                # 00: client OpenRouter (embed + chat)
│       ├── retrieve.py           # 00: ricerca vettoriale su chunk e immagini
│       ├── ingest/               # 01: crawler, estrazione, immagini, pipeline
│       ├── api/admin.py          # 00 crea gli stub → poi di 01
│       ├── static/admin.html     # 01
│       ├── story/                # 02: geo.py, prompts.py, generate.py
│       └── api/story.py          # 00 crea gli stub → poi di 02
└── frontend/                     # 03 (tutto)
```

## Variabili d'ambiente (`.env`)

```
OPENROUTER_API_KEY=
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=deepseek/deepseek-v4-flash
EMBED_MODEL=voyageai/voyage-multimodal-3.5
EMBED_DIM=1024
DATABASE_URL=postgresql://greenathon:greenathon@localhost:5432/greenathon
OSM_USER_AGENT=greenathon-camerino-prototype/0.1 (contatto: METTI_EMAIL)
# Rettangolo approssimativo attorno a Camerino: lon_min,lat_max,lon_max,lat_min
CAMERINO_VIEWBOX=13.02,43.17,13.11,43.10
IMAGES_DIR=backend/data/images
```

## Schema DB (`backend/schema.sql`)

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS sources (
  id SERIAL PRIMARY KEY,
  root_url TEXT UNIQUE NOT NULL,
  max_depth INT NOT NULL DEFAULT 3,
  max_pages INT NOT NULL DEFAULT 150,
  include_prefix TEXT,                 -- opzionale: crawla solo URL che iniziano così
  status TEXT NOT NULL DEFAULT 'queued',  -- queued | crawling | done | error
  pages_found INT NOT NULL DEFAULT 0,
  pages_done INT NOT NULL DEFAULT 0,
  images_done INT NOT NULL DEFAULT 0,
  error TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS pages (
  id SERIAL PRIMARY KEY,
  source_id INT NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
  url TEXT UNIQUE NOT NULL,
  title TEXT,
  text TEXT NOT NULL,
  fetched_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
  id SERIAL PRIMARY KEY,
  page_id INT NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
  ord INT NOT NULL,
  content TEXT NOT NULL,
  embedding vector(1024) NOT NULL
);

CREATE TABLE IF NOT EXISTS images (
  id SERIAL PRIMARY KEY,
  page_id INT NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
  src_url TEXT NOT NULL,
  sha1 TEXT UNIQUE NOT NULL,
  filename TEXT NOT NULL,              -- servito come /images/{filename}
  alt TEXT,
  context TEXT,                        -- alt + didascalia + titolo più vicino + titolo pagina
  width INT, height INT,
  embedding vector(1024) NOT NULL
);

CREATE TABLE IF NOT EXISTS stories (
  id UUID PRIMARY KEY,
  place JSONB,
  nearby JSONB,
  sections JSONB NOT NULL DEFAULT '[]',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS chunks_emb_idx ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS images_emb_idx ON images USING hnsw (embedding vector_cosine_ops);
```

Se lo smoke test del task 00 restituisce una dimensione diversa da 1024, va aggiornata in `vector(N)` e in `EMBED_DIM` **prima** che partano gli altri agenti.

## Contratto API (fonte di verità per backend e frontend)

### Tipi (TypeScript; gli stessi in Pydantic in `models.py`)

```ts
type Place = { name: string; display_name: string; lat: number; lon: number } | null;

type Nearby = { name: string; category: string; distance_m: number; lat: number; lon: number };

type Image = {
  id: number;
  url: string;              // "/images/<filename>"
  alt: string;
  source_page_url: string;  // pagina da cui è stata presa (per il credito)
};

type Source = { id: number; title: string; url: string };   // id = chunk id

type Card = {
  position: "left" | "right_top" | "right_bottom";
  kind: "storia" | "da_vedere" | "da_fare" | "curiosita" | "info";
  title: string;            // max ~6 parole
  body: string;             // max ~60 parole
  source_ids: number[];     // solo id presenti in Section.sources
};

type Section = {
  id: string;
  question: string | null;  // null per la prima sezione
  image: Image | null;
  cards: Card[];            // da 1 a 3, al massimo una per posizione
  suggested_questions: string[];   // 2 o 3
  sources: Source[];
};
```

### Endpoint pubblici

`POST /api/story/start`
```json
// request: almeno uno tra text e lat/lon
{ "text": "Sono davanti alla Rocca", "lat": 43.135, "lon": 13.068 }
// response
{ "story_id": "uuid", "place": Place, "nearby": [Nearby], "section": Section }
```
Nella prima sezione le card sono sempre 3: `left` = storia (cos'è e la sua storia), `right_top` = da_vedere, `right_bottom` = da_fare.

`POST /api/story/{story_id}/ask`
```json
{ "question": "Cos'è la Corsa alla Spada?" }
// response
{ "section": Section }
```

`GET /api/story/{story_id}` → `{ "story_id", "place", "nearby", "sections": [Section] }`

### Endpoint admin (usati solo da `/admin`)

- `POST /api/admin/sources` `{ root_url, max_depth?, max_pages?, include_prefix? }` → crea la sorgente e avvia il crawling in background → `{ id }`
- `GET /api/admin/sources` → lista con status e contatori
- `POST /api/admin/sources/{id}/recrawl` → cancella le pagine della sorgente e la ricrawla
- `DELETE /api/admin/sources/{id}`
- `GET /api/admin/sources/{id}/pages` → `[{ id, url, title, chars, chunks, images }]`
- `GET /api/admin/search?q=...` → `{ chunks: [{id, score, content, title, url}], images: [{id, score, url, alt, context}] }` (per verificare il retrieval a mano)

### Statici

- `/images/{filename}` → file in `IMAGES_DIR`
- `/admin` → `backend/app/static/admin.html`

## Principio anti-allucinazione (vale per tutto il progetto)

L'LLM scrive solo a partire dai chunk recuperati. Ogni card cita i chunk usati (`source_ids`) e il backend scarta gli id non validi. Se il contesto non basta, la card lo dice ("Non ho ancora informazioni verificate su questo") invece di inventare. I dati di OpenStreetMap (luoghi vicini) sono mostrati a parte e non mescolati con i fatti storici.

## Note

- Rispetta `robots.txt`, usa uno User-Agent che identifica il progetto e fai al massimo 1–2 richieste al secondo per dominio.
- Le immagini crawlate restano di chi le ha pubblicate: mostra sempre il credito (dominio della pagina sorgente) con il link. È un prototipo non pubblico.
- Lingua dell'interfaccia: italiano. L'LLM risponde nella lingua della domanda dell'utente.
