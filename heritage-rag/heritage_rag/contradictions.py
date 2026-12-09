"""Stage 8b - contradiction and evidence-issue registry (conflicts.jsonl).

Conflicting information is preserved, never silently resolved. The registry merges:
  research_dataset    the seven issues documented in evidence_issues.jsonl
  ingestion           file-metadata conflicts and translation divergences found while ingesting
  results_crosscheck  the booklet's printed roll of honour compared row by row with the results table
  quantity_scan       passages on the same subject that give incompatible figures
  graph_scan          one subject with several different values for a single-valued relation
  observed            issues noted while reading the material (data/curated/observed_issues.jsonl)
Automatically detected items are marked `auto_detected_needs_review`: they are leads for a
humanities reviewer, not verdicts.
"""
from __future__ import annotations
from collections import defaultdict

import numpy as np

from . import config, models
from .slots import _compatible, extract_slots
from .util import fold, read_jsonl, split_sentences, write_jsonl

_SCAN_CLASSES = {"count_procession": 0.50, "count_athletes": 0.55, "count_costumes": 0.55, "length_m": 0.62, "duration_day": 0.55,
                 "duration_min": 0.55, "mass_kg": 0.60, "count_districts": 0.60, "count_naves": 0.60}


def _passage(u: dict, text: str | None = None) -> dict:
    return {"unit_id": u["unit_id"], "source_id": u["source_id"], "locator_text": u["locator_text"], "lang": u["lang"], "text": text or u["text"]}


def detect(units: list[dict], emb: np.ndarray, tables: dict, extra_issues: list[dict]) -> dict:
    by_id = {u["unit_id"]: u for u in units}
    out: list[dict] = []

    # 1. documented issues of the research dataset
    for i in read_jsonl(config.RAW_OFFICIAL / "evidence_issues.jsonl"):
        note = next((u for u in units if u.get("issue_id") == i["issue_id"]), None)
        related = [u for u in units if u.get("entity_id") == i.get("entity_id") and u.get("claim_id")] if i.get("entity_id") else []
        out.append(dict(i, origin="research_dataset", detected_by="documented by the research team", status=i.get("status", "documented"),
                        passages=([_passage(note)] if note else []) + [_passage(u) for u in related[:3]]))

    # 2. ingestion findings (video metadata, translation divergences)
    n_t = 0
    for i in extra_issues:
        if i["type"] == "translation_divergence":
            n_t += 1
            i = dict(i, issue_id=f"T{n_t:02d}")
        out.append(dict(i, origin="ingestion"))

    # 3. roll of honour: printed booklet (A01) vs results table (F_RESULTS)
    dataset = {r["year"]: r for r in read_jsonl(config.RAW_OFFICIAL / "race_results.jsonl")}
    agree, mismatches, only = 0, [], []
    for r in tables.get("corsa_results", []):
        d = dataset.get(r["year"])
        if not d:
            only.append(r["year"])
            continue
        diffs = [f for f in ("sword_winner", "sword_district", "palio_district") if fold(str(r[f] or "")) != fold(str(d[f] or ""))]
        if diffs:
            mismatches.append({"year": r["year"], "fields": diffs, "booklet": {f: r[f] for f in diffs}, "results_table": {f: d[f] for f in diffs}})
        else:
            agree += 1
    missing_in_booklet = sorted(set(dataset) - {r["year"] for r in tables.get("corsa_results", [])})
    for k, m in enumerate(mismatches, 1):
        ua = next(u for u in units if u["unit_id"].startswith("A01:albo") and u["record"]["year"] == m["year"])
        ub = next(u for u in units if u["unit_id"].split(":")[1] == "race" and u["record"]["year"] == m["year"])
        out.append({"issue_id": f"X{k:02d}", "type": "conflicting_source_assertions", "origin": "results_crosscheck", "field": ", ".join(m["fields"]),
                    "source_ids": ["A01", ub["source_id"]], "status": "auto_detected_needs_review", "display_status": "uncertain",
                    "detected_by": "row-by-row comparison of the booklet's printed roll of honour with the results table",
                    "assertions": [{"source_id": "A01", "value": m["booklet"]}, {"source_id": ub["source_id"], "value": m["results_table"]}],
                    "passages": [_passage(ua), _passage(ub)],
                    "reason": f"For {m['year']} the printed booklet and the results table give different values for {', '.join(m['fields'])}."})
    crosscheck = {"years_compared": agree + len(mismatches), "rows_in_agreement": agree, "mismatches": mismatches,
                  "years_only_in_results_table": missing_in_booklet, "years_only_in_booklet": only,
                  "note": "Both tables come from the same publisher (the festival association): agreement shows consistency, not independent corroboration."}

    # 4. incompatible figures about the same subject
    sents, owners, slots_of = [], [], []
    for u in units:
        if u["collection"] != config.COLLECTION_KNOWLEDGE or u["evidence_weight"] != "full" or u.get("dup_role") == "duplicate" or u.get("is_translation"):
            continue
        if u["representation"] not in ("verbatim_text", "curated_paraphrase", "authentic_caption") or "advertising" in u["epistemic"]:
            continue
        for s in split_sentences(u["text"]):
            q = [x for x in extract_slots(s, u["lang"]) if x.type == "quantity" and x.unit in _SCAN_CLASSES]
            if q:
                sents.append(s); owners.append(u); slots_of.append(q)
    n_q = 0
    if sents:
        se = models.embed([(o["context"] + ". " if o.get("context") else "") + s for s, o in zip(sents, owners)])
        sims = se @ se.T
        seen = set()
        for a in range(len(sents)):
            for b in range(a + 1, len(sents)):
                if owners[a]["unit_id"] == owners[b]["unit_id"]:
                    continue
                for qa in slots_of[a]:
                    for qb in slots_of[b]:
                        if qa.unit != qb.unit or _compatible(qa, qb) or sims[a, b] < _SCAN_CLASSES[qa.unit]:
                            continue
                        key = (owners[a]["unit_id"], owners[b]["unit_id"], qa.unit)
                        if key in seen:
                            continue
                        seen.add(key)
                        n_q += 1
                        same_pub = owners[a]["source_id"] == owners[b]["source_id"]
                        out.append({"issue_id": f"Q{n_q:02d}", "type": "conflicting_figures", "origin": "quantity_scan", "field": qa.unit,
                                    "source_ids": sorted({owners[a]["source_id"], owners[b]["source_id"]}), "status": "auto_detected_needs_review",
                                    "display_status": "uncertain", "detected_by": "automatic scan: same kind of quantity, incompatible values, similar sentences",
                                    "sentence_similarity": round(float(sims[a, b]), 3),
                                    "assertions": [{"unit_id": owners[a]["unit_id"], "value": qa.text.strip(), "normalised": qa.label(), "author": owners[a].get("section_author")},
                                                   {"unit_id": owners[b]["unit_id"], "value": qb.text.strip(), "normalised": qb.label(), "author": owners[b].get("section_author")}],
                                    "passages": [_passage(owners[a], sents[a]), _passage(owners[b], sents[b])],
                                    "reason": f"Two passages{' in the same document' if same_pub else ''} give different figures for the same kind of thing "
                                              f"({qa.text.strip()} vs {qb.text.strip()}). They may refer to different years or count different things; "
                                              "neither figure is treated as verified until a reviewer decides."})

    # 5. one subject, several values for a relation that should have one
    rel = defaultdict(set)
    edges = read_jsonl(config.PROCESSED / "relations.jsonl")
    for e in edges:
        if e["predicate"] in ("founded_in", "built_by", "made_by"):
            rel[(e["subject"], e["predicate"])].add(e["object"])
    n_g = 0
    for (subj, pred), objs in rel.items():
        if len(objs) > 1:
            n_g += 1
            evs = [ev for e in edges if e["subject"] == subj and e["predicate"] == pred for ev in e["evidence"] if ev.get("unit_id")]
            out.append({"issue_id": f"G{n_g:02d}", "type": "multiple_values_for_relation", "origin": "graph_scan", "field": pred, "entity_id": subj,
                        "source_ids": sorted({s for ev in evs for s in ev["source_ids"]}), "status": "auto_detected_needs_review", "display_status": "uncertain",
                        "detected_by": "knowledge-graph scan", "assertions": [{"value": o} for o in sorted(objs)],
                        "passages": [{"unit_id": ev["unit_id"], "locator_text": ev["locator_text"], "text": ev["passage"]} for ev in evs[:4]],
                        "reason": f"The graph holds {len(objs)} different values for '{pred}' of {subj}. Pattern-based extraction can mis-assign a subject, so check the passages."})

    # 6. issues noted while reading the material
    for i in read_jsonl(config.CURATED / "observed_issues.jsonl"):
        passages, unresolved = [], []
        for snippet in i.pop("match", []):
            key = fold(snippet)
            hit = next((u for u in units if key in fold(u["text"]) and u["collection"] == config.COLLECTION_KNOWLEDGE and u.get("dup_role") != "duplicate"), None)
            if hit:
                sent = next((s for s in split_sentences(hit["text"]) if key in fold(s)), hit["text"])
                passages.append(_passage(hit, sent))
            else:
                unresolved.append(snippet)
        out.append(dict(i, origin="observed", status="noted_needs_humanities_review", display_status="uncertain",
                        detected_by="noted while reading the material during ingestion (assistant); not an automatic check",
                        passages=passages, unresolved_references=unresolved))
    write_jsonl(config.PROCESSED / "conflicts.jsonl", out)
    by_origin = defaultdict(int)
    for i in out:
        by_origin[i["origin"]] += 1
    return {"total": len(out), "by_origin": dict(by_origin), "by_type": {t: sum(1 for i in out if i["type"] == t) for t in sorted({i["type"] for i in out})},
            "results_crosscheck": crosscheck}
