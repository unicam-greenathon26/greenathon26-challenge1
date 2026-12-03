# Task 08 – Frontend v2: modalità bambini, missioni, timbri, placeholder immagini

Leggi prima `CLAUDE.md` e `tasks/v2-contratto.md` (tipi e body nuovi). Porta dev di prova: **5174**.

## File tuoi
Tutto `frontend/` (non toccare il backend). Il backend sta implementando in parallelo: lavora sul contratto e con i mock.

## 1. Tipi e API
- `types.ts`: `Mode = 'adult' | 'kids'`; `Image.credit?: string | null`; `Section.mission?: string | null`; `mode?: Mode` in `StartResponse` e `StoryResponse` (opzionale: i mock vecchi non ce l'hanno → `'adult'`).
- `api.ts`: `startStory` manda `mode`; `ask` manda sempre `{ question, mode }`.
- Mock (`npm run dev:mock`): se `mode === 'kids'` aggiungi alle sezioni restituite una `mission` di esempio ricavata dal testo delle card del mock (es. sulla Rocca Borgesca), così la UI kids si vede offline. Non modificare i JSON dei mock.

## 2. Store
- `store.mode: Mode`, iniziale = preferenza salvata in `localStorage` (`camerino-mode`, sempre in try/catch: può non esserci) altrimenti `'adult'`.
- `setMode(m)`: aggiorna store e preferenza; durante una storia la prossima `ask` la manda (il backend la salva). `restore()` prende `mode` dalla risposta.

## 3. Toggle "Modalità bambini"
- `StartScreen`: interruttore accessibile (`role="switch"`, `aria-checked`) sotto la textarea, testo "Modalità bambini" + breve spiegazione ("testi semplici, missioni e timbri"). In kids cambiano anche gli esempi (es. "Sono davanti al castello", "Chi viveva nella Rocca?").
- `StoryView`: lo stesso interruttore compatto nell'header accanto a "Nuova storia".

## 4. Tema kids (leggero, non infantile)
Con `mode === 'kids'` imposta `document.documentElement.dataset.mode = 'kids'` e in `style.css` ridefinisci i token (es. accento verde-acqua/arancio caldo al posto del rosso scuro, card più arrotondate, testo body un po' più grande). Transizione morbida dei colori. Etichette delle card in kids: storia "La storia", da_vedere "Guarda!", da_fare "Prova a…", curiosita "Lo sapevi?", info "Info".

## 5. Missione
Se `section.mission` c'è: box "Missione" sotto le card della sezione (icona lente SVG inline), testo della missione e bottone "Fatto!" → stato completato (spunta, persistito nel libro timbri: vedi 6) e piccola animazione. Visibile in qualsiasi modalità se la sezione ha `mission`.

## 6. Timbri (collezione)
- `localStorage` `camerino-stamps` (try/catch): `[{ key, name, date, missions: string[] }]`, `key` = nome luogo minuscolo.
- Si guadagna un timbro quando parte una storia in kids con `place` non null (una volta per luogo); una missione completata si aggiunge al timbro del luogo corrente.
- Toast/animazione "Nuovo timbro: <luogo>!" (riusa il pattern del toast esistente, ma non usare `store.error`).
- `StampBook.vue`: in kids, bottone nell'header "I miei timbri (N)" che apre un pannello/modale (chiudibile con Esc e click fuori) con i timbri disegnati come timbri postali: cerchio con bordo tratteggiato, leggera rotazione casuale stabile per luogo, nome, data, una stellina per missione completata. Stato vuoto gentile.

## 7. Placeholder quando `section.image` è null
- Se `store.place` ha lat/lon: mini-mappa OSM con tile `https://tile.openstreetmap.org/{z}/{x}/{y}.png`, zoom 16, griglia 3×3 di tile posizionata in modo che il luogo sia al centro del riquadro 4:3, marker al centro, nome del luogo in sovrimpressione, attribuzione obbligatoria "© OpenStreetMap" con link a `https://www.openstreetmap.org/copyright`. `loading="lazy"`, `referrerpolicy` di default.
- Altrimenti: card con icona SVG inline in base al `kind` della prima card (storia → torre/castello, da_vedere → occhio, da_fare → passi, altro → punto di domanda) + testo come oggi.

## 8. Credito immagine
- `image.credit` presente → "Immagine: {credit}" con link a `source_page_url` se non vuoto.
- Altrimenti come oggi (dominio di `source_page_url`); se `source_page_url` è vuoto niente link/credito.
- `image.url` può essere assoluto (Wikimedia): funziona già con `<img src>`, verifica solo che niente lo prefissi.

## Verifica
- `npm run build` senza errori (vue-tsc incluso).
- `npm run dev:mock -- --port 5174 --strictPort`: la pagina risponde; controlla con un `curl` che i moduli Vite compilino (es. `curl http://localhost:5174/src/components/StoryView.vue` → 200). Chiudi il dev server a fine lavoro.
- Rileggi i componenti toccati per mobile (layout a una colonna) e `prefers-reduced-motion`.
Riepilogo ≤ 10 righe.
