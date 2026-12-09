# Idee di miglioramento

Elenco da cui scegliere: cancella quello che non ti piace.

## A. Immagini mancanti

### Perché succede (dal codice attuale)
1. `search_images` confronta l'embedding della **domanda** con le immagini (soglia 0.15), indipendentemente dai chunk vincitori. Con domande astratte nessuna immagine supera la soglia.
2. Il prompt permette `image_id: null` e `_pick_image` rispetta il veto dell'LLM.
3. In `ask` le immagini già usate sono escluse: il pool si restringe a ogni sezione.
4. Filtri di ingestion severi: lato corto < 300px, ratio > 3:1, URL con "logo", "banner", "stemma", "locandina".
5. Limiti: 8 immagini per pagina, 250 per sorgente.

### Correzioni
- [ ] **Immagini dalle pagine dei chunk vincitori.** Ranking `score chunk × similarità immagine`, senza soglia fissa. Il guadagno più grande, lavoro minimo.
- [ ] **Scala di fallback, lo slot non è mai vuoto:**
  1. match vettoriale dalle pagine vincitrici
  2. altra immagine / `og:image` della pagina del chunk top
  3. immagine della stessa sorgente che combacia col nome del luogo
  4. Wikimedia Commons per lat/lon (licenza libera; va etichettata "Wikimedia Commons, CC BY-SA" e va contro la regola "solo contenuti verificati", quindi da attivare con un'impostazione)
  5. placeholder generato (tile di mappa o card con icona del tipo)
- [ ] **Report copertura immagini in `/admin`:** pagine senza immagini, card finite senza immagine, upload o "pin" manuale di una foto a una pagina o luogo. Per la demo 10 foto scelte a mano dei luoghi chiave battono qualsiasi algoritmo.
- [ ] **Allentare i filtri di ingestion:** minimo ~200px, togliere "stemma", 15 immagini per pagina.

## B. Modalità bambini (toggle)

Cosa cambia con l'interruttore:
- [ ] Campo `mode` (`adult` | `kids`) su `start` e `ask`, salvato in `stories`.
- [ ] Secondo blocco di prompt: parole semplici, frasi corte, narratore amichevole, gancio "Lo sapevi?", card da ~30 parole.
- [ ] Domande suggerite giocose ("Chi viveva nella Rocca?").
- [ ] Mini-missioni / indovinelli ("trova il leone sulla facciata!").
- [ ] Filtro contenuti: ammorbidire o saltare guerra, violenza, morte (tag per chunk in ingestion o per sorgente in admin).
- [ ] Badge / collezione di "timbri" per i luoghi visitati.
- [ ] Toggle nel frontend (StartScreen e StoryView).

## Ordine consigliato
1. Correzioni immagini (circa un'ora, miglioramento più visibile).
2. Modalità storie per bambini (circa un'ora).
