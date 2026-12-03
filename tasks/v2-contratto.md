# v2 – Delta del contratto (IDEAS.md) — GIÀ APPLICATO nel backend

Questo file estende il contratto di CLAUDE.md. È legge come quello: non cambiarlo da solo, se serve scrivilo nel riepilogo.

## Fatto dall'orchestratore (non rifarlo)
- `backend/schema.sql` + migrazione già applicata al DB: `stories.mode`, `sources.kids_ok`, tabella `image_pins`.
- `backend/app/models.py`, `config.py` (`ALLOW_COMMONS_IMAGES`), `api/story.py`, `story/generate.py` (cablaggio), dipendenza `python-multipart`.
- Stub da riempire: `backend/app/story/images.py` (task 05), funzioni per modalità in `backend/app/story/prompts.py` (task 07).

## Tipi (TypeScript; in Pydantic in models.py)

```ts
type Mode = "adult" | "kids";

type Image = {
  id: number;               // images.id; 0 per immagini fuori da `images` (upload pin, Wikimedia Commons)
  url: string;              // "/images/<filename>" OPPURE URL assoluto (Wikimedia Commons)
  alt: string;
  source_page_url: string;  // pagina da cui è presa; "" se non c'è (upload senza link)
  credit?: string | null;   // testo credito (es. "Wikimedia Commons · CC BY-SA 4.0"); null -> mostra il dominio di source_page_url
};

type Section = {
  ...come prima...
  mission?: string | null;  // solo modalità kids: mini-missione/indovinello da fare sul posto (max ~25 parole)
};
```

## Endpoint
- `POST /api/story/start` request: `{ text?, lat?, lon?, mode?: Mode }` (default `"adult"`); response: `{ story_id, mode, place, nearby, section }`.
- `POST /api/story/{id}/ask` request: `{ question, mode?: Mode }`. Se `mode` c'è, la storia passa a quella modalità da questa sezione in poi (salvata in `stories.mode`).
- `GET /api/story/{id}` → `{ story_id, mode, place, nearby, sections }`.
- In modalità kids: card body max ~30 parole (il backend taglia a 40), `mission` valorizzata quando i documenti offrono un dettaglio osservabile, retrieval che ignora le sorgenti con `kids_ok = false`.
- Le immagini già usate in una storia sono escluse per **URL** (non più per id).
- `section.image` è `null` solo se la scala di fallback non trova nulla: il frontend mostra un placeholder.

## DB (già applicato)
```sql
ALTER TABLE stories ADD COLUMN mode TEXT NOT NULL DEFAULT 'adult';
ALTER TABLE sources ADD COLUMN kids_ok BOOLEAN NOT NULL DEFAULT true;
CREATE TABLE image_pins (id SERIAL PK, keyword TEXT NOT NULL /* minuscolo */, image_id INT NULL -> images ON DELETE CASCADE,
  filename TEXT NULL /* upload, servito da /images/ */, alt TEXT, credit TEXT, credit_url TEXT, created_at TIMESTAMPTZ,
  CHECK (image_id IS NOT NULL OR filename IS NOT NULL));
```

## Regole operative comuni (per gli agenti v2)
- Il backend "ufficiale" gira in Docker (porta 8000 NON esposta sull'host). Per provare avvia un tuo uvicorn **sulla porta del tuo task** e chiudilo a fine lavoro:
  `cd backend; $env:DATABASE_URL="postgresql://greenathon:greenathon@127.0.0.1:5432/greenathon"; uv run uvicorn app.main:app --port <PORTA>`
  (usa `127.0.0.1`, NON `localhost`: con `localhost` la connessione impiega 8 s e il pool va in timeout). In bash: `DATABASE_URL=... uv run uvicorn ...`.
- DB: `docker compose exec -T db psql -U greenathon -d greenathon -c "..."`.
- **Vietato** avviare crawl, ricrawl o cancellare sorgenti/pagine/immagini reali: costano soldi e tempo, e i dati sono quelli della demo. Se crei righe di prova, cancellale.
- Per i JSON con accenti usa file + `curl --data-binary @file.json`.
- Non toccare file fuori dal tuo task. Niente test automatici. Riepilogo finale ≤ 10 righe.
