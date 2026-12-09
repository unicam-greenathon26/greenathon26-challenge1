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

-- ---------- v2 (IDEAS.md): idempotente, si può rieseguire su un DB esistente ----------

-- modalità della storia: adult | kids
ALTER TABLE stories ADD COLUMN IF NOT EXISTS mode TEXT NOT NULL DEFAULT 'adult';

-- sorgenti adatte ai bambini (in modalità kids il retrieval ignora le sorgenti con kids_ok = false)
ALTER TABLE sources ADD COLUMN IF NOT EXISTS kids_ok BOOLEAN NOT NULL DEFAULT true;

-- foto "fissate" a mano dall'admin: hanno la precedenza su tutto quando keyword combacia
CREATE TABLE IF NOT EXISTS image_pins (
  id SERIAL PRIMARY KEY,
  keyword TEXT NOT NULL,                 -- minuscolo, es. "rocca borgesca": match su nome luogo / domanda / titoli dei chunk
  image_id INT REFERENCES images(id) ON DELETE CASCADE,  -- pin di un'immagine già crawlata...
  filename TEXT,                         -- ...oppure upload manuale, servito come /images/{filename}
  alt TEXT,
  credit TEXT,                           -- testo del credito per l'upload (es. "Foto di Mario Rossi")
  credit_url TEXT,                       -- link del credito per l'upload (opzionale)
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (image_id IS NOT NULL OR filename IS NOT NULL)
);

-- ---------- v3: ingestione strutturata + ricerca ibrida (idempotente) ----------

-- metadati della pagina (titolo già normalizzato in pages.title)
ALTER TABLE pages ADD COLUMN IF NOT EXISTS site_name TEXT;
ALTER TABLE pages ADD COLUMN IF NOT EXISTS description TEXT;
ALTER TABLE pages ADD COLUMN IF NOT EXISTS published TEXT;          -- YYYY-MM-DD se noto

-- "Titolo pagina > Sezione > Sottosezione": dice a chi si riferiscono i fatti del chunk
ALTER TABLE chunks ADD COLUMN IF NOT EXISTS heading TEXT;
-- ricerca per parole chiave (italiano, con stemming): trova le parole rare che l'embedding non coglie ("terzieri")
ALTER TABLE chunks ADD COLUMN IF NOT EXISTS tsv tsvector
  GENERATED ALWAYS AS (to_tsvector('italian', coalesce(heading, '') || ' ' || content)) STORED;
CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING gin (tsv);
