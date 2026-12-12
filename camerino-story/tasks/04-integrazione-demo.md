# Task 04 – Integrazione e demo (DOPO 01, 02 e 03, un solo agente, ~45 min)

Obiettivo: far girare tutto insieme con i dati veri e preparare una demo che non può fallire. Leggi `CLAUDE.md`. In questo task puoi toccare qualsiasi file, ma solo per correggere bug d'integrazione: niente feature nuove.

## Passi
1. Avvia DB, backend e frontend (`VITE_USE_MOCK=false`). Sistema gli errori di integrazione (tipi non allineati, proxy, percorsi `/images`).
2. Dall'`/admin` carica le sorgenti con limiti prudenti:
   - sito della Corsa alla Spada (URL da inserire): profondità 3, 150 pagine;
   - `https://www.comune.camerino.mc.it/`: con `include_prefix` sulle sezioni di turismo, storia e monumenti, 100 pagine;
   - pagine di turismo regionale su Camerino (es. le schede su `eventi.turismo.marche.it`): profondità 1.
3. Prova queste 6 richieste e annota cosa esce male:
   - "Sono davanti alla Rocca" (solo testo)
   - GPS simulato sul centro di Camerino (lat 43.135, lon 13.068, da verificare) senza testo
   - "Sono in piazza" e poi la domanda "Cos'è la Corsa alla Spada?"
   - "Dove posso mangiare qui vicino?" (deve usare i nearby di OSM, senza inventare)
   - "Chi erano i da Varano?"
   - Una domanda su un luogo che non c'è nei dati (deve rispondere onestamente che non ha informazioni)
4. Taratura: soglie di retrieval, lunghezza delle card, scelta dell'immagine (niente loghi o immagini ripetute). Correggi i filtri delle immagini se passano loghi o banner.
5. **Rete di sicurezza per la demo**: salva le risposte vere delle 3 richieste migliori in `frontend/src/mocks/` (sostituendo quelle finte, con le immagini copiate in `frontend/public/demo/`). Così, se il Wi-Fi della sala cade, si passa a `VITE_USE_MOCK=true` e la demo continua con contenuti veri.
6. Scrivi `DEMO.md`: comandi di avvio in ordine, il copione della demo (3 passaggi da 1 minuto) e il piano B.

Riepilogo finale: stato di ogni richiesta di prova, problemi aperti.
