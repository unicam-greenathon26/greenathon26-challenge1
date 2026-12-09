# Demo script (5 to 7 minutes)

Before the pitch: run `./run.sh serve` (or `.venv/bin/python -m heritage_rag.api`), open http://127.0.0.1:8000 and ask one
question so the models are loaded. The first answer takes 20 to 40 seconds, later ones about a second or two. Everything
runs offline.

The five parts follow the organizers' pitch points.

## 1. Problem and beneficiaries (about 45 s)

Say:

> The knowledge about the Corsa alla Spada is spread over a booklet, web pages, catalogue records, scientific papers and
> photographs, in two languages. An AI assistant will happily blend all of it into one confident story. For a historian,
> a curator or a visitor, the question is not "what does the AI say" but "which sentence can I trust, and where does it come from".

Who benefits: the festival association and the archive, researchers and students, and anyone who writes about the event.

## 2. Sources (about 60 s)

Open the **Sources** tab.

- Point at the count of sources and independence groups. Type `A01` in the filter.
- Say: "The organizers' booklet and the booklet in our research dataset have the same SHA-256, so it is one source, not two."
- Type `ORG_STORIA`. Show the author (from the Word metadata), the `depends_on` line to the booklet, and that the English
  half is a translation. Say: "Same author, shared paragraphs, a translation: this is one witness. Repeating something does not corroborate it."
- Mention: only institutional, scientific and organizer-provided sources; every passage keeps its page number, PDF page and printed page.

## 3. AI and prototype (about 2 min)

Before you start: the **Answer by** selector on the Ask tab defaults to Claude (a few seconds per answer, needs the network).
If the network is poor, switch it to **quotes only (no LLM)**: answers are then instant and built from source sentences. Either
way the labels come from the same verification step, not from the model.

Open the **Ask** tab.

**GREEN.** Type: `Who won the Spada in 2026?`
Show the claim "Mathias Zagaglia … Di Mezzo" in green. Open the evidence: the association's 2026 report, and the Storia
text. Read the reasoning line aloud, including "single witness" if shown: both come from the association.

**ORANGE, sources disagree.** Type: `How many people take part in the historical procession?`
Show the orange claim and both passages: "circa 400 personaggi" (booklet, printed p. 15, signed by the master of
ceremonies) and "oltre cinquecento figuranti" (Storia text). Say: "The system found this conflict while building the
index. It shows both and does not pick one."

**ORANGE, modern source for a medieval claim.** Open **Verify text** and type:
`Races in honour of San Venanzio were already held in Camerino in the 13th century.`
Read the reasoning: the only support is the modern association's narrative; it names the Libro Rosso of 1345, which is not in the corpus.
Say: "A re-enactment founded in 1982 is not, by itself, evidence of the Middle Ages. That is the organizers' own sentence on slide 7."

**RED, fabricated.** Still in **Verify text**, click **Load a mixed sample** (or paste):

```
The Corsa alla Spada e Palio was established in 1982. It was founded in 1975 by Leonardo da Vinci.
The Basilica of San Venanzio has five naves. The 2020 edition was cancelled because of the pandemic.
```

Click **Verify claims**. Point out: 1982 is green; 1975 is red with the passage that says 1982; five naves is red with the
catalogue's "three naves"; the 2020 sentence is red with the note "not established here, which is not the same as false":
the results tables show only dashes for 2020 and no source gives a cause.

What the AI does, in one sentence: "Retrieval finds candidate passages, an entailment model and exact checks on dates,
figures and names test each claim against them, and explicit rules turn that into a colour. The model's own confidence is never used."

## 4. Uncertainty (about 90 s)

**A documented conflict.** In **Verify text**: `The statue of Sixtus V shows the pope standing.`
Orange, rule R4: one municipal page says standing, another says seated on a throne. Open the **Conflicts** tab and show
entry I01, then scroll to show the other kinds: the video whose file name, title and description disagree (V01), the
translation that turns "un Barbaro de Visse" into "a man from Visso" (T02), twelve versus fifteen festival days.

**Authentic caption versus AI description.** Open the **Images** tab, type `bonfire at night` (or `spada`).
Open one result. Show the two separate boxes: the organizer's file-name caption with the EXIF date, and the AI-generated
description labelled as such. Say: "The AI description helps you find the picture. It is never evidence." To prove it, go
back to **Verify text** and paste: `A man in a green and black tunic raises a large sword above his head.` It is red: that
sentence exists only in an AI description.

**Survey versus reconstruction** (if time allows). **Verify text**:
`All the figures of the Rocca Borgesca in the FORTMED 2023 paper are measured surveys of its condition in 2021.`
Orange: the plan and sections show the pre-2016 state; other figures are hypotheses or design proposals.

**One limitation to say out loud.**

> For most of the catalogue and scientific sources we hold the team's notes with exact locators, not the original text.
> Green there means "matches our note of the source". And no medieval document is in the corpus at all, so the system
> cannot make any statement about the Middle Ages green on the association's word alone. Nothing has been reviewed by a historian yet.

## 5. Impact and team (about 45 s)

Open the **Graph** tab briefly: winners, districts, editions, places and the route, each edge with its passage. Type
`Sossanta` in the node search.

Say:

- The humanities side decides what counts as evidence: the independence groups, the dependencies and the issue list are
  plain files in `data/curated/` that a historian can edit without code. The registry of conflicts and the
  machine-extracted claims marked "unreviewed" are the review queue.
- The technical side makes those decisions run on every sentence.
- It works offline, in Italian and English, and a new booklet or archive document is added by dropping the file in and
  rebuilding. The association could run it on next year's material.

Close with the four questions from the brief: what do we know, how do we know it, what does AI add, what remains uncertain. The colours answer the last one for every sentence.

## Backup

- If the server is down: `docs/EXTRACTION_AND_VALIDATION_REPORT.md` has the conflict registry and the evaluation table.
- If asked for numbers: `python -m heritage_rag.evaluate` prints the labelled-claim results by category, including the count of wrong GREEN labels. Say that the test set was written by the team.
- If asked "why not just ask an LLM to rate itself": its confidence measures fluency, not support; we test against passages instead and show them.
- Example questions in Italian: `Quando è nata la Corsa alla Spada e Palio?`, `Quanti giorni dura la festa?`
