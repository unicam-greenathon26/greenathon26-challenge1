# Architecture

## Data model

```
file ──► source ──► evidence unit ──► claim            (what a source states)
 │          │             │       ├──► entity mention ──► entity
 │          │             │       ├──► relation edge    (knowledge graph, with its evidence)
 │          │             │       └──► issue / conflict (two or more units that disagree)
 │          └── independence group, evidence class, depends_on
 └── SHA-256, archive member, bytes
```

**File** (`files.jsonl`). One row per extracted file: path, archive and member name, size, SHA-256. Originals are never modified.

**Source** (`sources.jsonl`). An identifiable page, publication, document or media collection. It records title, authors
and how they are known, publisher, URL, licence, access status, the local files that belong to it, and three fields that
drive verification:

- `independence_group`: who the underlying witness is (publisher or author). Two pages of the Comune are one witness.
- `evidence_class`: institutional catalogue, scholarly publication, municipal heritage, church archive, government
  document, festival association, organizer material, hackathon instruction.
- `depends_on`: recorded dependencies with their basis (shares text and author, embeds, cites, bibliographic listing).

**Evidence unit** (`units.jsonl`). One retrievable passage. Fields that matter:

- `text`: never rewritten. `context`: section title or entity name, used as a prefix for embedding and entailment.
- `locator` and `locator_text`: PDF page, spread half and printed page; paragraph number; slide; table row; or the
  structured record and the source's own locator.
- `representation`: how the text was obtained: `verbatim_text`, `table_row_transcription`, `curated_paraphrase`,
  `structured_record_rendering`, `authentic_caption`, `filename_caption`, `ocr_text`, `machine_transcript`,
  `ai_description`, and others. It fixes the `evidence_weight`: `full`, `weak` or `none`.
- `epistemic`: flags such as `reenactment`, `tradition_or_legend`, `hypothetical_or_proposal`, `hedged_attribution`,
  `archaizing_text_undated`, `not_current_status`, `advertising`, `mentions_premodern_past`.
- `collection`: `heritage_knowledge`, `hackathon_instructions` or `ai_generated`.
- links: `duplicate_of` / `also_in`, `translation_of`, `shares_text_with`, `asset_key` for media.

**Claim** (`claims.jsonl`). What a source states: the 41 curated assertions of the research dataset, and sentences
extracted by machine from the organizer texts (unreviewed). A claim record is not a verdict.

**Entity** (`entities.jsonl`) and **relation** (`relations.jsonl`, `graph.json`). Entities come from a curated gazetteer
and from spaCy. Each graph edge has a `method` (`curated_dataset`, `structured_record`, `text_pattern`, `co_mention`) and
its evidence passages. `co_mention` edges are a discovery aid, not factual relations.

**Issue** (`conflicts.jsonl`). A documented limitation or disagreement, with the passages on each side, its origin and
its review status.

## Pipeline

`python -m heritage_rag.pipeline` runs nine stages; each writes to `data/processed/`.

| Stage | Module | Output |
|---|---|---|
| 1 Inventory and extraction | `ingest.py`, `ocr.py` | `files.jsonl`, `extracted/`, `media/`, `ocr/` |
| 2 Source registry | `sources.py` | `sources.jsonl` |
| 3 Evidence units | `corpus.py` | `units.jsonl`, `booklet_tables.json` |
| 4 Entities | `entities.py` | `entities.jsonl`, entity mentions on units |
| 5 Embeddings, de-duplication, translation alignment | `index.py` | links on units |
| 6 Indexes | `index.py` | `index/` (FAISS, BM25 tokens, CLIP image vectors) |
| 7 Knowledge graph | `graph.py` | `graph.json`, `graph.graphml`, `relations.jsonl` |
| 8 Claims and contradictions | `claims.py`, `contradictions.py` | `claims.jsonl`, `conflicts.jsonl` |
| 9 Report | `report.py` | `docs/EXTRACTION_AND_VALIDATION_REPORT.md` |

Extraction details worth knowing:

- The booklet PDF is made of two-page spreads. Blocks are split by half, each half is mapped to its printed page, headings
  are detected by typeface, broken paragraphs are rejoined, and tables (roll of honour, rosters) are read from word
  coordinates. Half-pages with no text layer are OCR'd.
- Photographs keep their file name as the only authentic caption, plus EXIF capture time and photographer when present.
- The Word document with Italian text and English translation is split into the two halves and aligned paragraph by paragraph.
- Dataset records are ingested under the source they cite. `rag_documents.jsonl` repeats those records and is merged, not added.
- Approved web sources (`websources.py`) are not run through the generic extractors. Each one declares in
  `data/curated/approved_web_sources.json` the page ranges (PDF) or the start and stop of the article text (HTML) to take.
  PDF paragraphs are rejoined across lines and pages, footnote text is separated from body text by type size, printed page
  numbers are read from the page, and a paragraph cut by the edge of a declared range is dropped rather than shown truncated.
  A PDF whose text layer was produced by OCR is stored as `ocr_text` (weak evidence).

## Retrieval

```
query ──► BM25 (stemmed IT/EN tokens)        ─┐
      ──► dense vectors (bge-m3, cosine)     ─┼─► reciprocal rank fusion ─► cross-encoder rerank ─► collapse duplicates ─► hits
      ──► entity match (gazetteer ids)       ─┘
```

Search is restricted to a collection (the knowledge collection by default), and optionally to languages or sources.
Each hit carries its BM25, dense, fusion and rerank scores. Duplicates collapse to the canonical unit, which lists the
other locations. Image search uses a multilingual CLIP text encoder against image vectors and returns, for each image, the
authentic caption, any OCR text and the AI description in separate fields.

## Verification

```
answer text
   │  decompose (sentences, clauses, pronoun resolution; questions and abstentions set aside)
   ▼
claim ──► retrieve top passages from the knowledge collection
            │
            ▼  for each passage
        entailment model (passage ⊨ claim? passage contradicts claim?)   on the paragraph, its sentences, its short section
        dates / figures check   every year, date, edition, quantity of the claim present? a different value of the same kind?
        names check             every named entity or proper name of the claim present?
            │
            ▼  stance per passage:  supports | partial | contradicts | neutral
        add the other side of any registered conflict that touches a supporting passage, and test it too
            │
            ▼
        group supporting sources into independent witnesses
            │
            ▼  ordered rules R1b … R11
        GREEN / ORANGE / RED  +  rule id, reasoning, supporting and contradicting passages with locators
```

A passage supports a claim only when entailment is high and every date, figure and name of the claim is in the passage.
A passage contradicts a claim only when it is about the same thing: it gives an incompatible figure of the same kind, or
it denies the claim for the same subject and time, or (when nothing supports the claim) it gives another date for the
same subject or another name for the same date. A passage about a different year or a different person is treated as a
different fact, not as a disagreement.

Four guards keep the entailment model from deciding on its own:

- When claim and passage are in the same language, at least half of the claim's content words must occur in the passage
  before it can support the claim (`SUPPORT_MIN_WORD_COVERAGE`). A shared date is not enough.
- A "denies the claim" contradiction with no differing date, figure or name is accepted only between texts in the same
  language; a cross-lingual score alone is not treated as a conflict.
- A passage that is about the same subject but lacks the claim's own figure or date is not a second "version": if other
  passages give a different figure and none gives the claim's, the claim is RED, not ORANGE.
- If any supporting source presents the statement only as an attribution or an inference, the claim is ORANGE unless it
  carries the same qualification, even when another source states it plainly.

Names are compared through the gazetteer (so "Saint Venantius" matches "San Venanzio"), with a small table of English and
Italian forms of the same name, and month names are never treated as names. A count given per group ("ten athletes per
district") is kept apart from a total ("thirty athletes").

### Independent witnesses

`sources.witness_groups` partitions the sources that support one claim. Two sources are the same witness when they share
an independence group or when one is recorded as depending on the other. The check is local to the sources cited for that
claim, so one catalogue record that cites the municipality does not merge the whole Ministry with the whole Comune. The
count is reported with every GREEN label; one witness is reported as "supported by the cited source", not as corroboration.

Sufficiency is by evidence class. An institutional catalogue, a scholarly publication, a municipal heritage page, a church
archive, a Holy See document, a state archive or a government document can support a claim about the pre-modern past. The festival association is treated as
authoritative for its own event since 1982 and as a secondary account for medieval and Renaissance history.

## Design decisions

**Entailment plus deterministic checks, not a model's opinion of itself.** A language model's stated confidence says how
fluent it finds a sentence, not whether a source supports it. The engine never asks a generator for confidence. It uses a
separate entailment classifier over (passage, claim) and, because such classifiers are weak on numbers and names,
deterministic extraction of years, dates, editions, quantities and named entities. Both must agree for GREEN.

**Similarity selects, it does not judge.** BM25, cosine and reranker scores decide which passages are tested. They are
shown to the user labelled as relevance and never enter a label.

**A curated note is never a second witness.** The research dataset's notes paraphrase their sources. They are ingested
under the cited source id and counted as that source. The same holds for a translation, for a text that repeats another,
and for two pages of one publisher.

**Conflicts are data.** Disagreements found at build time are stored with both passages and brought back at answer time,
so a claim that matches one side is shown with the other side instead of turning GREEN.

**Weak text stays weak.** OCR output, file names and transcripts can point to a passage but cannot verify a claim alone,
whatever confidence the OCR engine reports.

**Collections instead of filters added later.** Hackathon instructions and AI descriptions are in separate collections
from the start, so leaving them out of historical answers is the default behaviour and is covered by a test.

**Exact NumPy search at query time.** The corpus has a few hundred vectors, so an exact inner product is instant and gives
the same ranking as a flat FAISS index. On macOS, PyTorch and FAISS cannot share a process (two OpenMP runtimes), so FAISS
is built in a subprocess as the portable index file and is an opt-in query backend elsewhere.

**Rules are ordered and named.** Each label comes with a rule id, so a reviewer can see why a claim is ORANGE and disagree
with the rule, not with a number.

**Curated decisions are files.** Independence groups, dependencies, aliases and issue triggers are JSON under
`data/curated/`, each with a stated basis, so a humanities reviewer can change them without reading code.
