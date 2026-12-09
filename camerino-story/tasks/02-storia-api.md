# Task 02 – Geolocalizzazione, RAG e generazione della storia (in parallelo con 01 e 03)

Obiettivo: implementare davvero `POST /api/story/start`, `POST /api/story/{id}/ask` e `GET /api/story/{id}` secondo il contratto in `CLAUDE.md`. Leggi `CLAUDE.md` prima di iniziare.

## File che possiedi
`backend/app/story/*` (geo.py, prompts.py, generate.py), `backend/app/api/story.py` (sostituisci lo stub).
Puoi usare (senza modificarli) `llm.py`, `db.py`, `retrieve.py`, `models.py`, `config.py`.

Mentre il task 01 non ha ancora caricato dati, il DB è vuoto: per lavorare inserisci a mano 3 o 4 righe di prova in `pages` e `chunks` con uno script usa e getta (`scripts/seed_dev.py`, che puoi creare tu), usando `embed_texts` per gli embedding.

## Geo (`geo.py`) – arricchimento opzionale, non deve mai bloccare la risposta
- `reverse(lat, lon) -> Place | None`: Nominatim `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=..&lon=..&zoom=18&accept-language=it`.
- `search(text) -> Place | None`: Nominatim `/search?format=jsonv2&q=<text> Camerino&viewbox=<CAMERINO_VIEWBOX>&bounded=1&limit=1&accept-language=it`.
- `nearby(lat, lon, radius_m=500) -> list[Nearby]`: Overpass (`https://overpass-api.de/api/interpreter`). Nodi e way con `tourism`, `historic`, `amenity` in (restaurant, cafe, bar, place_of_worship, library, theatre) e `leisure=park`. Massimo 10, ordinati per distanza, ognuno con un nome.
- Header `User-Agent: OSM_USER_AGENT`, timeout di 8 s, cache in memoria (`functools.lru_cache` sulle coordinate arrotondate a 4 decimali). Rispetta 1 richiesta al secondo verso Nominatim. Su qualsiasi errore restituisci `None` o `[]`.

## Flusso `start`
1. Input: `text` e/o `lat,lon`.
2. Luogo: se ci sono le coordinate usa `reverse`, altrimenti, se c'è il testo, `search`. Se trovi un luogo con coordinate, calcola `nearby`.
3. Query di retrieval: `text` più `place.name`, se presente (ad es. "Sono davanti alla Rocca | Rocca Borgesca"). Embedding con `embed_texts`.
4. `search_chunks(k=8, min_score≈0.3)` e `search_images(k=6)`. Tara le soglie a mano con i dati veri.
5. Prompt (vedi sotto) con i chunk numerati per id e le immagini candidate (id, alt, context). L'LLM restituisce JSON: 3 card, `image_id` scelto tra i candidati (o null) e 2 o 3 domande suggerite.
6. Validazione lato server: tieni solo i `source_ids` presenti nei chunk passati; se `image_id` non è tra i candidati usa la prima immagine sopra soglia; forza le posizioni `left/right_top/right_bottom` e i kind `storia/da_vedere/da_fare`. Tronca i body troppo lunghi.
7. Salva in `stories` (place, nearby, sections) e restituisci `StoryStartResponse`.

## Flusso `ask`
Come `start`, ma la query è `question` più il nome del luogo della storia. Passa all'LLM anche i titoli delle card delle sezioni precedenti, per non ripeterle. Genera da 1 a 3 card con kind liberi (`curiosita`, `info`, `storia`...), posizioni partendo da `left`. Scegli un'immagine **non ancora usata** nella storia. Aggiungi la sezione a `stories.sections`.

## Prompt (`prompts.py`) – punto di partenza
System:
```
Sei una guida turistica di Camerino. Scrivi testi brevi, vivi e concreti per un visitatore che si trova lì adesso.
REGOLE:
- Usa SOLO le informazioni nei DOCUMENTI. Non aggiungere date, nomi o fatti che non ci sono.
- Ogni card deve citare in source_ids gli id dei documenti da cui prende le informazioni.
- Se i documenti non bastano per una card, scrivilo con onestà in una frase ("Non ho ancora informazioni verificate su...").
- Titolo: massimo 6 parole. Body: massimo 60 parole, seconda persona ("davanti a te...").
- Rispondi nella lingua del messaggio dell'utente.
- Scegli image_id solo tra le IMMAGINI fornite, quella che rappresenta meglio il luogo; null se nessuna è adatta.
- Proponi 2-3 domande che il visitatore potrebbe fare dopo, a cui i documenti sanno rispondere.
Rispondi solo con JSON valido secondo lo schema.
```
User: luogo e coordinate (se ci sono), messaggio dell'utente, `DOCUMENTI` come `[id] titolo — testo`, `IMMAGINI` come `[id] alt | context`, e per `ask` anche le card già mostrate.

Passa a `chat_json` uno schema JSON che rispecchi l'output (cards, image_id, suggested_questions).

## Casi limite
- Nessun chunk sopra soglia: una sola card `info` che dice che non ci sono ancora contenuti verificati su quel punto, più domande suggerite generiche su Camerino. Non chiamare l'LLM per inventare.
- Errore dell'LLM: HTTP 502 con messaggio chiaro. Il frontend mostrerà un errore.
- Tempo: punta a meno di 8 s per `start`. Le chiamate geo partono in parallelo con l'embedding della query (`asyncio.gather`).

## Fatto quando
`curl -X POST localhost:8000/api/story/start -d '{"text":"sono alla Rocca"}'` restituisce una storia valida per il contratto, con fonti reali, e `ask` aggiunge sezioni coerenti.

Riepilogo finale: soglie scelte, tempi medi, esempi di output.
