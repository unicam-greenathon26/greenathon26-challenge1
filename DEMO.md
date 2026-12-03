# DEMO – Camerino Story

## 1. Avvio (in ordine)

```powershell
# 1. DB (Docker Desktop deve essere acceso)
docker compose up -d

# 2. Configurazione
copy .env.example .env      # poi in .env: OPENROUTER_API_KEY=..., e la mail in OSM_USER_AGENT

# 3. Smoke test OpenRouter (verifica slug modelli e dimensione embedding = 1024)
cd backend
uv sync
uv run python scripts/smoke_openrouter.py

# 4. Backend (porta 8000)
uv run uvicorn app.main:app --port 8000

# 5. Frontend (altro terminale, porta 5173)
cd frontend
npm install
npm run dev
```

Pagine: app `http://localhost:5173`, admin `http://localhost:8000/admin`.
Se cambi `.env` riavvia il backend. Se lo smoke test dice una dimensione diversa da 1024, aggiorna `vector(N)` in `backend/schema.sql` e `EMBED_DIM`, poi `docker compose down -v && docker compose up -d`.

## 2. Sorgenti caricate (già nel DB: non serve ricaricare)

| id | Sorgente | Prof./max | Pagine | Immagini |
|---|---|---|---|---|
| 7 | `https://www.corsaallaspada.it/` | 3 / 150 | 117 | 178 |
| 9 | `https://www.comune.camerino.mc.it/vivere-il-comune/luoghi` (prefix identico) | 2 / 100 | 8 | 33 |
| 11, 12, 13, 14 | `https://turismo.comune.camerino.mc.it/` (home, scheda storia, Corsa alla Spada e Palio, schede `/luogo/`) | 1 / 25-40 | 50 | 95 |
| 10 | `https://www.italia.it/it/marche/camerino` (prefix identico) | 1 / 15 | 1 | 1 |

Totale: 312 chunk, 307 immagini. `eventi.turismo.marche.it` non ha schede reali su Camerino (la ricerca trova solo la Rocca d'Ajello): sostituito da `turismo.comune.camerino.mc.it`, il sito turistico ufficiale del Comune.

Note sui siti: il Comune ha solo ~8 schede `/vivere-il-comune/luoghi/` raggiungibili via link (le altre sono in sitemap ma non linkate); `turismo.comune.camerino.mc.it` risponde in ~6 s a pagina e molte pagine `/luogo/` vanno in timeout (timeout crawler alzato a 40 s); `italia.it` è quasi tutto JavaScript (1 pagina utile). Non avviare un secondo uvicorn mentre un crawl è in corso: all'avvio marca i crawl come "interrotti" (i task del primo processo però proseguono).

Per verificare il retrieval: `GET /api/admin/search?q=Rocca Borgesca`.

## 3. Le 6 richieste di prova (fatte con dati veri, backend con la chiave)

- [x] "Sono davanti alla Rocca": Rocca Borgesca, 3 card ben ancorate (1503 Cesare Borgia, giardino 1924, ristorante nel convento), immagine pertinente, ~6 s.
- [x] Solo GPS 43.135/13.068: cade in "Via Varino Favorino" (reverse geocoding) e il retrieval propone la Rocca Varano come luogo vicino (il prompt vieta di dire "sei davanti a...").
- [x] "Sono in piazza" (Nominatim: Piazza Umberto I) poi "Cos'è la Corsa alla Spada?": risposta corretta con fonti (cenni storici, scheda turismo). La prima sezione a volte non ha immagine (nessuna sopra soglia).
- [x] "Dove posso mangiare qui vicino?": ora `/ask` passa i `nearby` OSM al prompt (blocco separato, non sono fatti storici). Con nearby vuoto usa solo i documenti (Taverna L'armigero, ecc.) e dice onestamente quando non ha dati. Il percorso con nearby pieni è stato provato iniettando due luoghi finti nel DB, perché Overpass non rispondeva (vedi problemi noti).
- [x] "Chi erano i da Varano?": risposta corretta (signori di Camerino, Rocca Varano) con fonti.
- [x] Luogo assente ("Palazzo di Cristallo", "museo del Colosseo"): risponde "Non ho ancora informazioni verificate", nessuna fonte, nessuna immagine.

Tarature fatte: `llm.chat_json` ora disattiva il reasoning di DeepSeek (`extra_body reasoning.enabled=false`: 14 s -> 2-5 s per risposta, qualità uguale); il prompt vieta conoscenze esterne e la frase "davanti a te" per luoghi diversi da quello dell'utente; i luoghi vicini partono in parallelo con embedding+LLM e hanno un tetto di 5 s; filtri immagini estesi (`banner`, `sponsor`, `stemma`, `locandina`, `sfondo-trasparente` nell'URL) e 4 immagini già presenti cancellate a mano (3 banner/sponsor + una locandina con date). Soglie `MIN_CHUNK_SCORE=0.3` e `MIN_IMAGE_SCORE=0.15` lasciate invariate: funzionano con questi dati. Bug corretto: gli embedding a volte contengono interi (0) e psycopg rifiutava la query (`cannot dump lists of mixed types`): ora sono convertiti in float in `llm._embed`.

## 4. Copione (3 passaggi da 1 minuto)

1. **Partenza (1 min).** Apri il sito, scrivi "Sono davanti alla Rocca" (oppure usa il GPS). Mostra immagine al centro, 3 card (storia, da vedere, da fare), fonti cliccabili sotto ogni card, credito dell'immagine e striscia "Nelle vicinanze" (OSM, separata dai fatti storici).
2. **Domanda (1 min).** Clicca una domanda suggerita o scrivi "Cos'è la Corsa alla Spada?". Compare lo scheletro, poi una nuova sezione sotto: scroll story, immagine nuova (mai ripetuta).
3. **Onestà (1 min).** Chiedi qualcosa che non è nei dati: l'app dice di non avere informazioni verificate invece di inventare. Chiudi spiegando: solo pagine verificate caricate da admin, ogni card cita i chunk, i luoghi vicini vengono da OpenStreetMap.

## 5. Piano B (Wi-Fi o API giù)

- `cd frontend && npm run dev:mock` (equivale a `VITE_USE_MOCK=true`): nessuna chiamata al backend, risposte da `frontend/src/mocks/start.json` e `ask.json`.
- I mock sono risposte vere (Rocca Borgesca; poi "Cos'è la Corsa alla Spada?" e "Chi erano i da Varano?"), con le immagini in `frontend/public/demo/`: funzionano offline. `ask.json` è un array: ogni domanda in modalità mock riceve la risposta successiva, a rotazione (il titolo della sezione è la domanda dell'utente).
- Per rigenerarli: backend acceso, `POST /api/story/start` e `/ask` (usa un file JSON con `--data-binary @q.json` per gli accenti), copia le immagini da `backend/data/images/` in `frontend/public/demo/` e riscrivi `url` in `/demo/<file>`.

## 6. Problemi noti

- Overpass (luoghi vicini): il server pubblico e il mirror kumi rispondevano 502/timeout durante i test, quindi `nearby` è vuoto e la striscia "Nelle vicinanze" non compare. `geo.py` prova 2 server con 5 s ciascuno e un tetto totale di 5 s: non rallenta mai la risposta. Riprovare con rete diversa prima della demo.
- Tempi: start ~6-10 s (Nominatim 1-3 s, LLM 3-5 s), ask 5-8 s.
- Se nessun chunk supera la soglia la prima sezione ha 1 sola card `info` senza LLM; il frontend la mostra.
- Se arrivano sia lat/lon sia testo, il luogo è quello del reverse geocoding e il testo serve solo per la ricerca.
- Il reverse geocoding dà il nome della via (non del monumento): per la demo meglio il testo "Sono davanti alla Rocca".
- Immagini senza alt (~200 su 307): il credito è sempre il dominio della pagina; alcune immagini di eventi Corsa alla Spada possono essere locandine (una è stata cancellata a mano): se ne compare una, `DELETE FROM images WHERE filename='...'`.
- Le domande suggerite a volte riguardano cose non presenti nei dati (es. "Museo Diocesano"): la risposta sarà onesta ma deludente.
- Senza `OPENROUTER_API_KEY` `/api/story/*` risponde 502 con `detail` e il frontend lo mostra nel toast.

## Avvio "prod" con Docker (tutto in container)

```
docker compose up -d --build     # db + backend (uvicorn, senza reload) + web (nginx col frontend buildato)
```
- App: http://localhost:8080 (cambia con `WEB_PORT` in `.env`). Admin: http://localhost:8080/admin.
- nginx serve la SPA e fa da proxy a `/api`, `/images`, `/admin` verso il backend. Il backend legge la chiave da `.env`.
- I dati restano: volume `pgdata` per il DB e `backend/data/images` montata nel backend.
- Log: `docker compose logs -f backend`. Stop: `docker compose down` (senza `-v`, per non perdere il DB).
- Attenzione: `/admin` e `/api/admin/*` NON hanno autenticazione. Non esporre la porta su internet così com'è.
- Dopo modifiche al codice: `docker compose up -d --build`.
