# Task 06 – Admin: copertura immagini, foto fissate (pin), sorgenti per bambini

Leggi prima `CLAUDE.md` e `tasks/v2-contratto.md`. Porta uvicorn di prova: **8002**.

## File tuoi (solo questi)
- `backend/app/api/admin.py`
- `backend/app/static/admin.html` (JS vanilla, nessuna build: funzionale, non bello)

NON toccare altro. `python-multipart` è già installato. Tabelle `image_pins` e `sources.kids_ok` esistono già (vedi `backend/schema.sql`).
Chi usa i pin: `backend/app/story/images.py` (task 05, in parallelo) li legge da `image_pins`: rispetta lo schema così com'è. `keyword` va salvata **minuscola e senza spazi ai bordi** (min 3 caratteri).

## Endpoint nuovi (solo admin, sotto `/api/admin`)
- `PATCH /sources/{id}` `{ kids_ok: bool }` → `{ ok: true }` (404 se non esiste). `GET /sources` restituisce già `kids_ok` (è `SELECT *`).
- `GET /coverage` →
  ```json
  { "totals": { "pages": 0, "pages_without_images": 0, "images": 0, "pins": 0,
                "sections": 0, "sections_without_image": 0 },
    "pages_without_images": [{ "id": 0, "url": "", "title": "", "source_id": 0 }],          // max 200
    "sections_without_image": [{ "story_id": "", "created_at": "", "mode": "", "place": "",
                                 "question": null, "card_titles": [""] }] }               // ultime 50
  ```
  Le sezioni stanno in `stories.sections` (JSONB array): usa `jsonb_array_elements(sections)` e `sec->'image' = 'null'::jsonb OR NOT sec ? 'image'`.
- `GET /pages/{page_id}/images` → `[{ id, url: "/images/<filename>", alt, context, width, height }]`.
- `DELETE /images/{image_id}` → cancella riga e file in `settings.images_path` (per locandine/banner sbagliati). 404 se non esiste.
- `GET /pins` → `[{ id, keyword, image_id, url, alt, credit, credit_url, created_at }]` (`url` = `/images/<filename>` preso da `images` se `image_id`, altrimenti dal pin).
- `POST /pins` `{ keyword, image_id, alt? }` → pin di un'immagine crawlata (404 se l'immagine non esiste, 400 se keyword < 3 caratteri) → `{ id }`.
- `POST /pins/upload` multipart: `file` (obbligatorio), `keyword` (obbligatorio), `alt`, `credit`, `credit_url` (opzionali) → con Pillow: apri e verifica, max 15 MB, `convert("RGB")`, `thumbnail((1024, 1024))`, salva JPEG q85 come `pin_<sha1 dei byte originali>.jpg` in `settings.images_path`. File non immagine → 400. → `{ id, url }`.
- `DELETE /pins/{id}` → cancella; se era un upload e nessun altro pin usa quel `filename`, cancella anche il file.

## admin.html
- **Sorgenti**: nuova colonna "Bambini" con checkbox che fa `PATCH kids_ok` (sorgenti con guerre/violenza si escludono dalla modalità bambini).
- Campo globale in alto "Parola chiave per i pin" (input testo): lo usano tutti i bottoni "Fissa". Niente `prompt()`/`alert()`/`confirm()` nuovi: messaggi nel `#msg` esistente (i `confirm` già presenti per ricrawl/elimina restano).
- **Pagine** di una sorgente: bottone "Immagini" per riga → griglia di miniature della pagina, ognuna con "Fissa" (pin con la keyword globale) ed "Elimina immagine".
- **Prova retrieval**: ogni immagine dei risultati ha il bottone "Fissa" (serve che `GET /search` restituisca già `id`: c'è).
- Sezione nuova **Foto fissate**: form upload (file, keyword, alt, credito, link credito) + lista pin con miniatura, keyword, credito e "Rimuovi".
- Sezione nuova **Copertura immagini** (bottone "Aggiorna"): i totali in una riga, poi due `<details>`: pagine senza immagini (link alla pagina + bottone "Pagine" della sorgente) e sezioni senza immagine (data, modalità, luogo, domanda, titoli card, link `/?story=<id>`).

## Verifica (a mano)
Uvicorn sulla 8002, prova con curl ogni endpoint:
- `GET /coverage` e controlla che i numeri abbiano senso (ci sono ~600 immagini e qualche storia).
- PATCH `kids_ok=false` su una sorgente e **rimettila a true**.
- Pin di un'immagine esistente → `GET /pins` → DELETE.
- Upload: genera un JPEG di prova con Pillow nella scratchpad, caricalo, verifica che `/images/pin_....jpg` risponda 200, poi DELETE e verifica che il file sia sparito. Prova anche un file non immagine → 400.
- `DELETE /images/{id}`: provalo SOLO con un id inesistente (404). Non cancellare immagini vere.
- Apri `http://127.0.0.1:8002/admin` con curl per verificare che l'HTML sia servito; controlla a occhio il JS (niente errori di sintassi: `node --check` su uno script estratto va bene).
Lascia il DB come l'hai trovato. Riepilogo ≤ 10 righe.
