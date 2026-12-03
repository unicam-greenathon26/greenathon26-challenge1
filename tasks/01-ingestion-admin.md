# Task 01 – Crawling, embedding e pagina admin (in parallelo con 02 e 03)

Obiettivo: l'admin incolla un URL in `/admin`, il backend crawla il sito (stesso dominio, con limiti), estrae testo e immagini, crea gli embedding e li salva in pgvector. L'admin vede l'avanzamento e può verificare il retrieval. Leggi `CLAUDE.md` prima di iniziare.

## File che possiedi
`backend/app/ingest/*` (crawler.py, extract.py, images.py, chunking.py, pipeline.py), `backend/app/api/admin.py` (sostituisci lo stub), `backend/app/static/admin.html`.
Puoi usare (senza modificarli) `llm.py`, `db.py`, `retrieve.py`, `config.py`.

## Crawler (`crawler.py`)
- BFS a partire da `root_url`, fino a `max_depth` livelli e `max_pages` pagine.
- Solo lo stesso host (considera equivalenti `www.` e senza). Se c'è `include_prefix`, segui solo gli URL che iniziano così (serve per i siti grandi come quello del Comune).
- Normalizza gli URL: togli `#fragment`, togli i parametri di tracking, niente duplicati.
- Salta le risorse non HTML (pdf, immagini, zip, mailto, tel, js) e gli URL di login, ricerca, stampa e feed.
- Rispetta `robots.txt` (`urllib.robotparser`). User-Agent da `OSM_USER_AGENT`. Al massimo 3 richieste concorrenti e una pausa di 0,5 s per dominio. Timeout di 15 s.
- Un errore su una pagina viene loggato e si va avanti: il job non deve mai morire per una singola pagina.

## Estrazione (`extract.py`)
- Testo principale con `trafilatura.extract(html, include_tables=True, include_comments=False)`. Titolo dal `<title>` o dall'`og:title`.
- Scarta le pagine con meno di 200 caratteri utili.
- Link con selectolax per proseguire la BFS.
- Immagini candidate: `<img>` (`src`, `data-src`, l'elemento più grande di `srcset`) e `og:image`. Per ognuna raccogli `alt`, `title`, la `figcaption` se presente, l'heading che la precede più da vicino e il titolo della pagina. Tutto questo forma `context`.

## Chunking (`chunking.py`)
- Chunk da circa 1500 caratteri, con 200 di sovrapposizione, spezzando sui paragrafi quando possibile.
- Metti davanti a ogni chunk il titolo della pagina (`"{title}\n\n{chunk}"`): migliora molto il retrieval.

## Immagini (`images.py`)
- Scarica, apri con Pillow e scarta se: è SVG o GIF, il lato minore è sotto i 300 px, il rapporto d'aspetto supera 3, oppure nome o URL contengono `logo`, `icon`, `sprite`, `banner-cookie`.
- Deduplica con lo sha1 dei byte (vincolo UNIQUE in tabella).
- Ridimensiona al massimo a 1024 px sul lato lungo, salva come JPEG (qualità 85) in `IMAGES_DIR/{sha1}.jpg`.
- Embedding congiunto immagine + testo: `embed_image(bytes, "image/jpeg", text=context[:500])`.
- Al massimo 8 immagini per pagina e 250 per sorgente (per contenere i costi).

## Pipeline (`pipeline.py`)
- `async def run_source(source_id)`: imposta `status='crawling'`, crawla, poi per ogni pagina fa l'upsert in `pages`, chunk, `embed_texts` a batch e insert in `chunks`, quindi elabora le immagini. Aggiorna i contatori (`pages_found`, `pages_done`, `images_done`, `updated_at`) man mano. Alla fine `status='done'`; in caso di errore fatale `status='error'` più il messaggio.
- Lanciala con `asyncio.create_task` dall'endpoint (o con `BackgroundTasks` di FastAPI). Nessuna coda esterna.

## API admin (`api/admin.py`)
Gli endpoint esatti del contratto in `CLAUDE.md`. `recrawl` cancella le pagine della sorgente (le cascade puliscono chunk e immagini; elimina anche i file immagine orfani) e rilancia `run_source`. `search` embedda la query con `embed_texts` e usa `retrieve.search_chunks` e `retrieve.search_images`.

## Pagina admin (`static/admin.html`)
Un unico file, JavaScript vanilla, CSS minimo. Contiene:
1. Un form con URL, profondità (default 3), max pagine (default 150), prefisso opzionale e il pulsante "Crawla".
2. Una tabella delle sorgenti con stato, pagine trovate/fatte, immagini, ultimo aggiornamento e i pulsanti "Pagine", "Ricrawla", "Elimina". Polling ogni 2 s mentre c'è almeno una sorgente in `crawling`.
3. Un pannello "Pagine" con l'elenco delle pagine della sorgente selezionata (URL cliccabile, caratteri, chunk, immagini).
4. Un box "Prova retrieval": query, poi i top chunk con score e testo troncato e le top immagini come miniature con score e alt.

## Fatto quando
Dalla pagina `/admin` incollo `https://www.comune.camerino.mc.it/` con prefisso e limiti, vedo l'avanzamento salire, e nel box di prova "Rocca" restituisce chunk e immagini sensati.

Riepilogo finale: cosa funziona, eventuali siti che hanno dato problemi, costi di embedding stimati dai log (token e pixel).
