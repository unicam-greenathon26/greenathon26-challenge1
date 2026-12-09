# Camerino Heritage RAG

Greenathon Twenty26, Challenge 01: AI for Cultural Heritage Discovery and Archiving.

This is a multimodal knowledge base about Camerino and the Corsa alla Spada e Palio, built from two archives (the team's
researched source dataset and the organizers' shared folder) plus twelve official or scientific web sources that the team
approved after each link was fetched and read (see "Approved web sources" below). It answers questions in Italian and English, and its main
feature is a reliability engine that splits every answer into individual claims and labels each one GREEN, ORANGE or RED
from the evidence in the sources, with the reasoning and the exact passages shown.

Retrieval and verification run locally and need no API key. An LLM is optional and only writes the answer text; it never decides a label. By default answers are written by Claude through the local Claude Code CLI (your Claude subscription).

## Quick start

```bash
./run.sh            # install if needed, build the knowledge base, start http://127.0.0.1:8000
```

Or step by step:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
uv pip install --python .venv/bin/python \
  "it_core_news_md @ https://github.com/explosion/spacy-models/releases/download/it_core_news_md-3.8.0/it_core_news_md-3.8.0-py3-none-any.whl" \
  "en_core_web_md @ https://github.com/explosion/spacy-models/releases/download/en_core_web_md-3.8.0/en_core_web_md-3.8.0-py3-none-any.whl"

.venv/bin/python scripts/download_models.py        # one-off, about 6 GB of local models
.venv/bin/python -m heritage_rag.pipeline          # build everything (about 20 s once extraction is cached)
.venv/bin/python -m heritage_rag.api               # web interface on http://127.0.0.1:8000  (port: HR_PORT)

.venv/bin/python -m pytest -q tests/test_knowledge_base.py   # structural invariants, no models loaded
.venv/bin/python -m heritage_rag.evaluate --json             # labelled claims -> GREEN/ORANGE/RED accuracy
.venv/bin/python -m heritage_rag.evaluate_questions          # question-level tests
.venv/bin/python -m heritage_rag.report                      # rewrite the extraction and validation report
```

The two ZIP archives must be in the project root. The first build extracts them, runs OCR and speech-to-text and caches
the results; later builds reuse the cache.

## Deliverables

| Requested deliverable | Where it is |
|---|---|
| Clean, consolidated RAG corpus | `data/processed/units.jsonl` (one evidence unit per passage, with locator, language, representation, epistemic flags) |
| Source registry with complete provenance | `data/processed/sources.jsonl`, `data/processed/files.jsonl` (SHA-256 of every file) |
| Structured historical claims and relationships | `data/processed/claims.jsonl`, `data/processed/relations.jsonl` |
| Searchable vector index | `data/processed/index/` (`dense.faiss`, `embeddings.npy`, `bm25_tokens.json`, `clip.npy` for images) |
| Knowledge graph | `data/processed/graph.json`, `data/processed/graph.graphml`, entities in `entities.jsonl` |
| Evidence verification pipeline | `heritage_rag/reliability.py` (rules), `slots.py` (dates and figures), `entities.py` (names), `sources.py` (independent witnesses) |
| Contradictions across sources | `data/processed/conflicts.jsonl`, `heritage_rag/contradictions.py` |
| Extraction and validation report | `docs/EXTRACTION_AND_VALIDATION_REPORT.md` (regenerated from the data) |
| Test questions: supported, contradictory, missing | `tests/claims_eval.jsonl`, `tests/questions_eval.jsonl`, `tests/test_knowledge_base.py` |
| Documentation | this file, `docs/ARCHITECTURE.md`, `docs/DEMO_SCRIPT.md` |

## Approved web sources

On 2026-12-02 the team submitted a list of 42 links. Each was fetched and read; twelve were approved and added, the rest were
left out (devotional and news pages, a private copy of an encyclopedia entry, an unrelated site, bare home pages, dead links).

- Originals are kept unmodified in `data/raw/approved_web/` and hashed in `files.jsonl`.
- `data/curated/approved_web_sources.json` records, for each source, publisher, author, URL, licence note, and exactly which
  pages or which span of the page is ingested. `heritage_rag/websources.py` does the extraction; nothing is rewritten.
- The 1954 study by G. Boccanera has only an OCR text layer, so its page text counts as weak evidence. Its main findings are
  also stored as nine English notes with printed-page locators, each checked against the page image.
- One article (Sisti, Di Ludovico, Prota 2023) could not be fetched: it is registered as a bibliographic record only, and the
  archive says so when asked what the article found.
- The festival's own "Cenni storici" page is recorded as a summary of Boccanera, so the two never count as two witnesses. The
  Vatican biography appears in two publications and is collapsed to one witness.
- To add another source: put the fetched original in `data/raw/approved_web/`, add an entry to the JSON file, add its
  publisher to `independence_groups` in `data/curated/source_overrides.json`, and rebuild.

## Directory map

```
Camerino_Official_RAG_Dataset.zip, Greenathon Cartella condivisa-….zip   the two inputs, untouched
data/raw/official_dataset/     extracted research dataset
data/raw/organizer/            extracted organizer folder (originals are never modified)
data/raw/approved_web/         originals of the twelve approved web sources, as fetched
data/curated/                  hand-authored, reviewable decisions
    source_overrides.json          organizer sources, independence groups, evidence classes, dependencies
    entity_aliases.json            name variants and Italian/English equivalents
    issue_triggers.json            when a documented issue applies to a claim
    observed_issues.jsonl          issues noted while reading the material
    ai_image_descriptions.jsonl    AI-generated image descriptions (+ .meta.json provenance)
data/processed/                everything the pipeline generates (safe to delete and rebuild)
heritage_rag/                  the code
    ingest.py  ocr.py              inventory, hashing, PDF/DOCX/PPTX/image/video extraction, OCR cache
    sources.py                     source registry, witness grouping
    corpus.py                      evidence units, booklet tables, epistemic flags
    entities.py  graph.py          NER, entity linking, relations, knowledge graph
    index.py  retrieve.py          embeddings, de-duplication, translation alignment, hybrid search, image search
    slots.py                       years, centuries, dates, editions, quantities (IT/EN)
    reliability.py                 claim decomposition and GREEN/ORANGE/RED rules
    claims.py  contradictions.py   claims store, conflict registry
    generate.py                    answer generators: Claude CLI, Anthropic API, Codex CLI, extractive
    api.py                         FastAPI server; web/index.html is the interface
    evaluate.py  evaluate_questions.py  report.py  pipeline.py
tests/   docs/   scripts/download_models.py   run.sh
```

## How a label is decided

A claim is retrieved against the knowledge collection only (hybrid BM25 + dense + entity match, reranked). Each candidate
passage is tested with a multilingual entailment model (passage as premise, claim as hypothesis) and with deterministic
checks: every year, date, edition and quantity in the claim must be present in the passage, and every named person or
place must be there too. Supporting sources are then grouped into independent witnesses. The rules are applied in this order:

| Rule | Label | When |
|---|---|---|
| R0 | no label | Not a factual statement: a question, a framing sentence, or a statement that information is missing. Shown without a colour and not checked (the engine's internal status for it is `GREY`). |
| R1b | RED | A documented issue says this information is not available in the corpus (for example current opening status, a downloadable 3D model). |
| R4 | ORANGE | A documented, unresolved evidence issue applies (for example the standing/seated Sisto V conflict). |
| R2 | RED | No passage supports the claim and at least one passage states something incompatible. |
| R1 | RED | No passage supports the claim. "Not established here", not "false". |
| R3 | ORANGE | Sources disagree: some passages support the claim, others give an incompatible figure or deny it for the same subject and date. |
| R5 | ORANGE | Only partial support: same subject, but a date, figure or name of the claim is not in the passage, or entailment is weak. |
| R6 | ORANGE | The only support is machine-read text (OCR, transcript) or a bare file name. |
| R7a | ORANGE | The support describes a hypothetical reconstruction or design proposal, not a survey. |
| R7b | ORANGE | The source presents it as tradition or legend; the claim states it as fact. |
| R7c | ORANGE | The source qualifies it (an attribution); the claim drops the qualification. |
| R7d | ORANGE | The only support is the undated, archaic-style proclamation text of the modern ceremony. |
| R9 | ORANGE | The only support is organizer material whose author and sources are not identified. |
| R8 | ORANGE | A claim about the pre-modern past, or about origin/authenticity, supported only by the modern festival association. |
| R10 | ORANGE | A claim about the present supported only by a record of an earlier date. |
| R11 | GREEN | Explicit support from a full-weight passage of a credible source, all dates, figures and names matched, nothing in the corpus against it. The reasoning states how many independent witnesses there are. |

Every result carries the rule id, the reasoning in words, and the supporting, partially supporting and contradicting
passages with source, locator and the entailment score. Retrieval scores are shown too, labelled as relevance, and are never
used as evidence. No generator confidence is requested or read.

## Safeguards and where they live

| Safeguard | Enforced in |
|---|---|
| Hackathon instructions kept out of historical knowledge | separate collection set in `data/curated/source_overrides.json`; `Retriever.search` defaults to the knowledge collection; `tests/test_knowledge_base.py::test_collections_are_kept_apart` |
| AI image descriptions never used as evidence | `corpus.py` (`ai_description`, weight `none`, collection `ai_generated`); the engine only searches the knowledge collection; the interface shows them apart from authentic captions |
| Modern re-enactment is not medieval evidence | `reenactment` and `archaizing_text_undated` flags in `corpus.py`; rules R7d and R8 in `reliability.py` |
| Survey vs hypothetical reconstruction | `hypothetical_or_proposal` flag; rule R7a; documented issue I07 via `issue_triggers.json` |
| Translations and derivative texts are dependent evidence | `index.align_translations`, `index.deduplicate`, dependencies in `source_overrides.json`, `sources.witness_groups` |
| Conflicts preserved, not resolved | `contradictions.py` writes `conflicts.jsonl`; the engine pulls in the other side of any registered conflict; rules R3 and R4 |
| OCR is weak evidence | representation `ocr_text` has weight `weak`; rule R6 |
| Nothing fabricated when information is missing | `generate.py` abstains below a relevance floor; rules R1 and R1b |
| Self-reported confidence is not evidence | `generate.py` never asks for it; `reliability.py` uses only entailment and deterministic checks |

## Extending

**Add a source.** Put the file in a folder under `data/raw/`. Add an entry to `organizer_sources` in
`data/curated/source_overrides.json` with a `source_id`, the file name to match, title, authors and how you know them,
`source_family` and `collection`. Map the family to an independence group in `independence_groups`, and the group to an
evidence class in `evidence_class_by_group`. If the source copies, translates or cites another one, add a line to
`dependencies` with the basis. If it is a new file format or needs its own paragraph logic, add an extractor in
`ingest.py` and a `*_units` function in `corpus.py` (the Storia document is a short model to copy). Rebuild.

**Add name variants.** Edit `data/curated/entity_aliases.json`. Aliases are spellings and translations only.

**Register an issue.** Add a line to `data/curated/observed_issues.jsonl` with `match` snippets that identify the
passages, and optionally a trigger in `data/curated/issue_triggers.json` (entities + keyword regex). Only issues from the
research dataset and from ingestion change a label; observed and auto-detected ones are shown as notes.

**Add test claims or questions.** Append to `tests/claims_eval.jsonl` (`claim`, `expected` list of acceptable labels,
`category`) or `tests/questions_eval.jsonl`, then run the evaluators.

## Configuration

`heritage_rag/config.py` holds all thresholds (entailment and contradiction levels, top-k values, the pre-modern cut-off year).
Environment variables:

| Variable | Purpose |
|---|---|
| `HR_EMBED_MODEL`, `HR_RERANK_MODEL`, `HR_NLI_MODEL`, `HR_CLIP_IMAGE_MODEL`, `HR_CLIP_TEXT_MODEL`, `HR_WHISPER_MODEL` | swap a local model (rebuild after changing the embedding model) |
| `HR_DEVICE` | force `cpu`, `mps` or `cuda` |
| `HR_DENSE_BACKEND=faiss` | query the FAISS index instead of exact NumPy search (not on macOS, see below) |
| `HR_PORT`, `HR_HOST` | web server address |
| `HR_GENERATOR` | who writes the answer: `claude_cli` (Claude Code CLI, Claude subscription), `anthropic` (API key), `codex_cli` (Codex CLI, ChatGPT subscription), `extractive` (quotes only). Unset = first available in that order |
| `ANTHROPIC_API_KEY` (or `ANTHROPIC_AUTH_TOKEN`) | only for `anthropic` mode; `HR_ANTHROPIC_MODEL` selects the Claude model for both Claude modes (default `claude-opus-5-5`) |
| `HR_CODEX_MODEL`, `HR_LLM_TIMEOUT` | Codex model override (default: the CLI's own default) and the per-answer timeout in seconds (default 180) |
| `HERITAGE_RAG_ROOT` | project root if the package is run from elsewhere |

The Ask tab has a selector for the generator. The two CLI modes send the question and the retrieved passages to the
provider through your own subscription, with all tools disabled and in an empty temporary directory. If a call fails or
times out, the answer falls back to extractive: the most relevant sentences quoted from the sources. Whatever writes the
text, it is split into claims and verified in exactly the same way.

## Platform notes

- **macOS.** OCR uses Apple Vision through `ocrmac`. PyTorch and FAISS each bundle an OpenMP runtime and crash when
  loaded in one process, so the FAISS index is built in a subprocess and queries use exact inner-product search in NumPy
  over the same vectors, which gives the same ranking as a flat FAISS index at this size.
- **Linux/Windows.** `ocrmac` is not installed. OCR results are cached in `data/processed/ocr/`, so a rebuild works
  without an OCR engine as long as that folder is kept; Tesseract (`ita+eng`) is used if it is installed.
- `ffmpeg`/`ffprobe` are needed only when the video has not been extracted yet.

## Troubleshooting

- *Python exits silently or with an OpenMP error*: FAISS and PyTorch were loaded together. Unset `HR_DENSE_BACKEND`.
- *"Missing archive"*: the two ZIP files must be in the project root with their original names (`config.ARCHIVES`).
- *`unzip` fails on the organizer archive*: expected, some names have accented characters. The pipeline extracts with Python.
- *First question is slow*: three models are loaded on first use (about 20 to 40 s); later questions take one or two seconds.
- *Models cannot be downloaded at the venue*: run `scripts/download_models.py` beforehand; afterwards everything is offline.
- *Changed a curated file and nothing happened*: rebuild with `python -m heritage_rag.pipeline` and restart the server.

## Limits to keep in mind

Most researched sources are in the corpus only as the team's English notes with locators, not as verbatim originals. No
primary medieval document is in the corpus. The test sets were written by the same team that tuned the rules. Nothing has
been reviewed by a humanities expert yet. Section 9 of the report lists these and others in full.
