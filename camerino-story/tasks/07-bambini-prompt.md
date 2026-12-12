# Task 07 – Modalità bambini: prompt (backend)

Leggi prima `CLAUDE.md` e `tasks/v2-contratto.md`. Porta uvicorn di prova: **8003**.

## File tuo (solo questo)
- `backend/app/story/prompts.py`

Il cablaggio è già fatto: `generate.py` chiama `system_for(mode)`, `start_task(mode)`, `ask_task(mode)`, `start_schema(mode)`, `ask_schema(mode)` e, in kids, legge `raw["mission"]` (taglia a 30 parole) e taglia i body a 40 parole. Il retrieval kids esclude già le sorgenti con `kids_ok = false`. Oggi le funzioni kids restituiscono i testi adulti: scrivi le varianti kids. **Non cambiare** i testi adulti, `build_user`, `NEARBY_RULES` né le firme. Gli schemi kids hanno già `mission` (string|null, required): lasciali così.

## Cosa scrivere: `SYSTEM_KIDS`, `START_TASK_KIDS`, `ASK_TASK_KIDS`
Pubblico: bambini 7–11 anni in visita con la famiglia.
- **Stesse regole anti-allucinazione** dell'adulto (solo DOCUMENTI, `source_ids` obbligatori, onestà se mancano info, niente "sei davanti a" per luoghi diversi dal LUOGO, image_id solo tra le IMMAGINI). Riusale, non indebolirle.
- Stile: parole semplici, frasi corte (≤ 12 parole), narratore amichevole che dà del tu, tono curioso e allegro senza infantilismi. Titolo ≤ 5 parole, body ≤ **30 parole**. Spiega le parole difficili ("una rocca, cioè un castello per difendersi").
- **Gancio "Lo sapevi?"**: in start la card storia apre con una curiosità vera presa dai documenti; in ask almeno una card (se ce n'è più d'una) è `curiosita` e comincia con "Lo sapevi che…".
- **Domande suggerite giocose**, corte, dal punto di vista di un bambino, ma a cui i documenti sanno rispondere (es. "Chi viveva nella Rocca?", "Perché si corre con le spade?").
- **`mission`**: una mini-missione o indovinello da fare lì, basata su un dettaglio **osservabile e presente nei DOCUMENTI** (es. "Trova il leone sulla facciata!", "Conta le torri della Rocca!"). Max 25 parole. Sicura: niente arrampicate, niente toccare opere, niente allontanarsi dai grandi. Se i documenti non offrono un dettaglio osservabile → `null`. Mai inventare dettagli per costruirla.
- **Filtro contenuti**: guerre, battaglie, assedi, uccisioni, morti, torture, epidemie, terremoti con vittime: se servono a capire la storia citali in modo neutro e breve ("ci fu un periodo difficile", "la città fu conquistata"), senza morti, sangue o violenza esplicita; altrimenti preferisci altri aspetti (architettura, vita quotidiana, feste, natura). Mai dettagli macabri.
- Rispondi nella lingua del messaggio dell'utente (le regole valgono in tutte le lingue).
- `START_TASK_KIDS`: 3 card nello stesso ordine dell'adulto (storia, da_vedere, da_fare); la da_fare propone qualcosa adatto a un bambino, sempre dai documenti.

## Verifica (a mano)
Uvicorn sulla 8003. Confronta adulto vs kids (stessa domanda, `mode` diverso):
1. start `{"text":"Sono davanti alla Rocca","mode":"kids"}` → body ≤ 30 parole, "Lo sapevi?" nella card storia, `mission` sensata e ancorata ai documenti (controlla con `GET /api/admin/search?q=...` sulla 8003 che il dettaglio esista davvero), domande giocose.
2. ask "Chi viveva nella Rocca?" e "Cosa fece Cesare Borgia a Camerino?" in kids → la seconda non deve contenere uccisioni/violenza esplicite; confronta con la stessa domanda in adulto.
3. start kids in inglese ("I'm in front of the castle") → risposta in inglese.
4. Domanda su cosa non c'è nei dati ("Dov'è il Palazzo di Cristallo?") in kids → onestà, niente invenzioni, `mission` null.
Itera sui prompt finché i risultati sono buoni (2–3 giri max). Chiudi uvicorn. Riepilogo ≤ 10 righe con un esempio di output kids.
