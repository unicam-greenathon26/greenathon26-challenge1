# Task 03 – Frontend della storia (in parallelo con 01 e 02)

Obiettivo: la SPA che vede il turista. Lavora **prima con i mock** (il backend vero arriva in parallelo), poi passa all'API reale cambiando una variabile. Leggi `CLAUDE.md` prima di iniziare, soprattutto il contratto API.

## File che possiedi
Tutta la cartella `frontend/`. Non toccare nulla in `backend/`.

## Setup
- `npm create vite@latest frontend -- --template vue-ts`, poi Tailwind CSS v4 (plugin `@tailwindcss/vite`).
- `vite.config.ts`: proxy di `/api` e `/images` verso `http://localhost:8000`.
- `src/types.ts`: i tipi del contratto, copiati tali e quali da `CLAUDE.md`.
- `src/api.ts`: `startStory`, `ask`, `getStory`. Se `import.meta.env.VITE_USE_MOCK === 'true'` restituisci i mock da `src/mocks/` con un ritardo finto di 1,5 s.
- `src/mocks/start.json` e `src/mocks/ask.json`: dati realistici sulla Rocca e sulla Corsa alla Spada, con immagini segnaposto (`https://picsum.photos/seed/rocca/1024/768`).
- Stato: un semplice `reactive` in `src/store.ts`. Niente Pinia, niente router (al massimo un `?story=<id>` nell'URL per ricaricare).

## Schermata 1 – Partenza
- A tutto schermo, centrata: la domanda "Dove sei a Camerino? Cosa stai facendo?", una textarea e due azioni: "Usa la mia posizione" (`navigator.geolocation`, mostra "Posizione rilevata ✓" oppure l'errore) e "Raccontami".
- Si può inviare con il solo testo, con il solo GPS o con entrambi.
- Sotto, 3 o 4 chip di esempio che compilano la textarea ("Sono davanti alla Rocca", "Sono in piazza Cavour", "Cos'è la Corsa alla Spada?").

## Schermata 2 – Storia (scroll story)
Ogni `Section` è un blocco alto circa quanto lo schermo:
- **Desktop:** griglia a 3 colonne. Card `left` a sinistra, immagine al centro (grande, angoli arrotondati, `object-cover`), card `right_top` e `right_bottom` impilate a destra. Le card possono sovrapporsi leggermente ai bordi dell'immagine.
- **Mobile:** prima l'immagine, poi le card impilate.
- Se `image` è null: un riquadro decorativo con il nome del luogo al posto dell'immagine.
- Ogni card mostra un'etichetta per il kind (Storia, Da vedere, Da fare, Curiosità), il titolo, il testo e, in piccolo, le fonti come chip cliccabili (titolo abbreviato, link a `source.url` in una nuova scheda).
- Sotto l'immagine, il credito: "Immagine da <dominio>" con il link a `source_page_url`.
- Nella prima sezione, dopo le card: una striscia "Nelle vicinanze" con i `nearby` (nome, categoria, distanza in metri) e una nota piccola "Dati © OpenStreetMap".
- **Barra delle domande** fissa in basso: le chip delle `suggested_questions` dell'ultima sezione più un input libero. Inviando, aggiungi subito sotto una sezione scheletro (shimmer, frase di attesa che cambia: "Sto sfogliando l'archivio…", "Cerco le immagini…"), fai lo scroll morbido fino a lì e al termine sostituiscila con la sezione vera.
- Animazioni: quando una sezione entra nel viewport (IntersectionObserver), l'immagine sfuma, la card sinistra entra da sinistra e quelle destre da destra, con uno sfasamento di 100–150 ms. Solo `transform` e `opacity`. Rispetta `prefers-reduced-motion`.
- Errori: un toast discreto con "Riprova".

## Direzione visiva
Calda e "storica" ma pulita. Sfondo color carta o pietra chiara, testo quasi nero, un accento rosso scuro, titoli serif (es. Cormorant Garamond o Playfair Display da Google Fonts) e testo sans (Inter). Card bianche con un'ombra morbida e leggera trasparenza. Niente gradienti vistosi, niente emoji. Deve stare bene su un proiettore durante la demo.

## Componenti suggeriti
`StartScreen.vue`, `StoryView.vue`, `StorySection.vue`, `StoryCard.vue`, `NearbyStrip.vue`, `AskBar.vue`, `SectionSkeleton.vue`.

## Fatto quando
Con `VITE_USE_MOCK=true` l'intero flusso funziona (partenza → storia → 2 domande → 3 sezioni con animazioni). Con `VITE_USE_MOCK=false` e il backend acceso funziona uguale con i dati veri.

Riepilogo finale: come si avvia, cosa manca, schermate o componenti da rifinire.
