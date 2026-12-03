# Task 05 – Immagini: mai più slot vuoti (backend)

Leggi prima `CLAUDE.md` e `tasks/v2-contratto.md`. Porta uvicorn di prova: **8001**.

## File tuoi (solo questi)
- `backend/app/story/images.py` (oggi è uno stub che riproduce il comportamento vecchio: riscrivilo)
- `backend/app/retrieve.py` (puoi **aggiungere** funzioni; NON cambiare firma e comportamento di `search_chunks`, che ha già il filtro `kids`)
- `backend/app/ingest/images.py`, `backend/app/ingest/pipeline.py` (solo le costanti/filtri indicati sotto)

NON toccare `generate.py`, `prompts.py`, `models.py`, `admin.py`: chiamano le tue funzioni con le firme che trovi nello stub. Le firme di `candidates` e `choose` sono il contratto: non cambiarle.

## Perché oggi mancano le immagini
`search_images` confronta l'embedding della domanda con le immagini (soglia 0.15) ignorando i chunk vincitori; l'LLM può mettere `image_id: null`; filtri di ingestion severi. Esempio noto: "Sono in piazza" → prima sezione senza immagine.

## 1. `candidates(vec, chunks, exclude_urls) -> list[dict]` (prima dell'LLM)
Ritorna fino a `K_IMAGES = 6` dict `{id, score, filename, alt, context, page_url}` (stesse chiavi di oggi: `prompts.build_user` le usa).
1. Dalle pagine dei chunk vincitori: `page_score = max(score dei chunk di quella pagina)`. Una query SQL sulle immagini con `page_id = ANY(...)` che calcola anche `sim = 1 - (embedding <=> vec)`.
2. Ranking `score = page_score * max(sim, 0.01)`, **nessuna soglia fissa**. Escludi gli URL in `exclude_urls` (`"/images/" + filename`).
3. Se restano meno di 6, completa con la ricerca globale di oggi (`search_images`, soglia 0.15), senza doppioni.

## 2. `choose(raw, cands, chunks, place, question, exclude_urls) -> Image | None` (dopo l'LLM)
Scala di fallback; ogni gradino salta gli URL in `exclude_urls`; la prima immagine trovata vince:
0. **Pin manuali** (`image_pins`): testo di confronto = minuscolo di (`place["name"]` solo se `question is None`) + `question` + titoli dei primi 3 chunk. Un pin combacia se la sua `keyword` è sottostringa del testo. A parità vince la keyword più lunga, poi il pin più recente. Pin con `image_id` → `Image(id=images.id, url="/images/"+filename, alt=pin.alt or images.alt or "", source_page_url=url della pagina)`. Pin upload (`filename`) → `Image(id=0, url="/images/"+pin.filename, alt=pin.alt or "", source_page_url=pin.credit_url or "", credit=pin.credit)`.
1. **Scelta dell'LLM**: `raw.get("image_id")` se è tra `cands`; altrimenti `cands[0]`. Il `null` dell'LLM NON è più un veto.
2. **Altre immagini delle pagine vincitrici** (tutte, non solo le top 6), ordinate per `page_score`.
3. **Stessa sorgente, nome del luogo**: parole significative del nome luogo (`place["name"]`, len ≥ 4, escludi parole generiche tipo via, viale, piazza, corso, largo, chiesa di, della, delle, degli) cercate con `ILIKE` in `alt`/`context` delle immagini della sorgente del chunk top (`chunks[0]["source_id"]`), poi in tutte le sorgenti. Se `place` è None salta.
4. **Wikimedia Commons** solo se `settings.allow_commons_images` e `place` ha lat/lon. API: `https://commons.wikimedia.org/w/api.php` con `action=query&generator=geosearch&ggscoord=LAT|LON&ggsradius=1000&ggsnamespace=6&ggslimit=10&prop=imageinfo&iiprop=url|extmetadata|mime&iiurlwidth=1024&format=json`. Tieni solo jpeg/png, prendi `thumburl`. `Image(id=0, url=thumburl, alt=ObjectName o titolo file senza "File:" ed estensione, source_page_url=descriptionurl, credit="Wikimedia Commons · " + LicenseShortName)`. User-Agent = `settings.osm_user_agent`, timeout totale 4 s, cache in memoria per (lat, lon arrotondati a 3 decimali), qualsiasi errore → salta.
5. Niente → `None` (il frontend mostra un placeholder).

Le query DB sono sincrone: usa `asyncio.to_thread`. Tieni tutto semplice: funzioni piccole, niente classi.

## 3. Ingestion meno severa (vale solo per i prossimi crawl/ricrawl: NON ricrawlare tu)
- `ingest/images.py`: lato corto minimo 300 → **200**; togli `"stemma"` da `BAD_WORDS`.
- `ingest/pipeline.py`: `IMAGES_PER_PAGE` 8 → **15**, `IMAGES_PER_SOURCE` 250 → **400**.

## Verifica (a mano, veloce)
Uvicorn sulla 8001. Prima/dopo, annota se la sezione ha immagine e quale gradino l'ha data (un `log.info` nel tuo modulo va bene):
1. start `{"text":"Sono davanti alla Rocca"}` → immagine pertinente alla Rocca.
2. start `{"text":"Sono in piazza"}` → ora deve avere un'immagine.
3. ask sulla storia 2: "Cos'è la Corsa alla Spada?" poi "Chi erano i da Varano?" → immagini diverse tra loro e dalla prima.
4. Pin: inserisci a mano un pin (`INSERT INTO image_pins (keyword, image_id) VALUES ('rocca borgesca', <id di un'immagine qualunque>)`), ripeti la 1 e verifica che vinca il pin; poi **cancella il pin**.
5. Commons: chiama `choose` da uno script con `allow_commons_images=True` (o `ALLOW_COMMONS_IMAGES=true` nell'env del tuo uvicorn), `cands=[]`, `chunks=[]` e un place a Camerino (43.135, 13.068) → immagine da Commons con credito.
Chiudi uvicorn. Riepilogo ≤ 10 righe con i risultati prima/dopo.
