"""Stage 8a - structured historical claims.

claims.jsonl holds two clearly separated kinds of record:
  curated            the 41 source-linked assertions of the research dataset (reviewed by the team)
  machine_extracted  verbatim sentences from the organizer texts that state a date, figure or named
                     entity; unreviewed, each with its exact passage, locator and epistemic flags
A claim record says what a SOURCE states. Whether a new statement is supported is decided by the
reliability engine at question time.
"""
from __future__ import annotations
import re

from . import config
from .entities import gazetteer
from .reliability import _PREMODERN_WORDS, _VERB_HINT
from .slots import extract_slots, slots_json
from .util import read_jsonl, split_sentences, write_jsonl


def build_claims(units: list[dict]) -> dict:
    gz = gazetteer()
    sources = {s["source_id"]: s for s in read_jsonl(config.PROCESSED / "sources.jsonl")}
    rows, n = [], 0
    for u in units:
        if u.get("claim_id"):
            rows.append({"claim_id": u["claim_id"], "origin": "curated", "review_status": "reviewed by the research team (source support checked)",
                         "text": u["text"], "lang": u["lang"], "source_ids": u["source_ids"], "unit_id": u["unit_id"], "locator_text": u["locator_text"],
                         "representation": u["representation"], "claim_kind": u.get("claim_kind"), "entity_id": u.get("entity_id"),
                         "entities": [e["entity_id"] for e in u.get("entities", [])], "dates_and_figures": slots_json(extract_slots(u["text"], u["lang"])),
                         "time_scope": u.get("time_scope"), "epistemic": u["epistemic"], "corroboration_scope": u.get("corroboration_scope"),
                         "evidence_class": sources[u["source_id"]]["evidence_class"]})
    for u in units:
        if u["collection"] != config.COLLECTION_KNOWLEDGE or u["representation"] not in ("verbatim_text", "authentic_caption"):
            continue
        if u.get("dup_role") == "duplicate" or {"credits_colophon", "advertising", "reference_link"} & set(u["epistemic"]):
            continue
        for sent in split_sentences(u["text"]):
            slots = extract_slots(sent, u["lang"])
            ents = [m for m in gz.find(sent) if not m["generic"]]
            if len(sent) < 40 or not _VERB_HINT.search(sent) or not (slots or ents):
                continue
            n += 1
            years = [s.value for s in slots if s.type == "year"]
            premodern = any(y < config.PREMODERN_BEFORE for y in years) or any(s.type == "century" and s.value <= 18 for s in slots) \
                or bool(_PREMODERN_WORDS.search(sent))
            row = {"claim_id": f"X{n:04d}", "origin": "machine_extracted", "review_status": "unreviewed", "text": sent, "lang": u["lang"],
                   "source_ids": u["source_ids"], "unit_id": u["unit_id"], "locator_text": u["locator_text"], "representation": u["representation"],
                   "entities": [m["entity_id"] for m in ents], "dates_and_figures": slots_json(slots),
                   "temporal_scope": "pre-modern past as told by a modern source" if premodern else "modern event or present-day description",
                   "epistemic": u["epistemic"], "section": u.get("section"), "section_author": u.get("section_author"),
                   "evidence_class": sources[u["source_id"]]["evidence_class"]}
            if u.get("translation_of"):
                row["dependent_on"] = {"relation": "translation_of", "unit_id": u["translation_of"]["unit_id"]}
            rows.append(row)
    write_jsonl(config.PROCESSED / "claims.jsonl", rows)
    return {"total": len(rows), "curated": sum(r["origin"] == "curated" for r in rows), "machine_extracted": n,
            "machine_extracted_premodern": sum(1 for r in rows if r.get("temporal_scope", "").startswith("pre-modern")),
            "machine_extracted_translations": sum(1 for r in rows if r.get("dependent_on"))}
