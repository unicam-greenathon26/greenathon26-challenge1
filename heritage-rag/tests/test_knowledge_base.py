"""Structural invariants of the built knowledge base. No model is loaded; runs in a second.

    python -m pytest -q tests/test_knowledge_base.py

These tests read data/processed/. Build first with `python -m heritage_rag.pipeline`.
"""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw" / "official_dataset"


def jl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


@pytest.fixture(scope="module")
def kb():
    if not (P / "units.jsonl").exists():
        pytest.skip("knowledge base not built: run python -m heritage_rag.pipeline")
    return {"units": jl(P / "units.jsonl"), "sources": jl(P / "sources.jsonl"), "files": jl(P / "files.jsonl"),
            "conflicts": jl(P / "conflicts.jsonl"), "graph": json.load(open(P / "graph.json", encoding="utf-8")),
            "tables": json.load(open(P / "booklet_tables.json", encoding="utf-8")), "claims": jl(P / "claims.jsonl")}


def test_every_unit_has_provenance(kb):
    ids = {s["source_id"] for s in kb["sources"]}
    seen = set()
    for u in kb["units"]:
        assert u["unit_id"] not in seen, f"duplicate unit id {u['unit_id']}"
        seen.add(u["unit_id"])
        assert u["source_id"] in ids, u["unit_id"]
        assert set(u["source_ids"]) <= ids, u["unit_id"]
        assert u.get("locator") and u.get("locator_text"), u["unit_id"]
        assert u.get("representation") and u.get("evidence_weight") in ("full", "weak", "none"), u["unit_id"]
        assert u["text"].strip(), u["unit_id"]


def test_collections_are_kept_apart(kb):
    for u in kb["units"]:
        if u["representation"] == "ai_description":
            assert u["collection"] == "ai_generated", u["unit_id"]
        if u["representation"] == "hackathon_instruction":
            assert u["collection"] == "hackathon_instructions", u["unit_id"]
        if u["collection"] == "heritage_knowledge":
            assert u["representation"] not in ("ai_description", "hackathon_instruction"), u["unit_id"]
            assert not u["source_id"].startswith("HACK_"), u["unit_id"]
    hack_sources = {s["source_id"] for s in kb["sources"] if s["collection"] == "hackathon_instructions"}
    assert hack_sources and all(u["collection"] == "hackathon_instructions" for u in kb["units"] if u["source_id"] in hack_sources)


def test_ai_descriptions_are_never_evidence(kb):
    ai = [u for u in kb["units"] if u["representation"] == "ai_description"]
    assert ai, "no AI descriptions found"
    for u in ai:
        assert u["evidence_weight"] == "none" and "ai_generated" in u["epistemic"], u["unit_id"]
        assert u.get("ai", {}).get("generator"), u["unit_id"]


def test_machine_read_text_is_weak(kb):
    for u in kb["units"]:
        if u["representation"] in ("ocr_text", "machine_transcript", "filename_caption"):
            assert u["evidence_weight"] == "weak", u["unit_id"]
        if u["representation"] == "ocr_text":
            assert u.get("ocr", {}).get("engine"), u["unit_id"]


def test_every_source_is_classified(kb):
    for s in kb["sources"]:
        assert s.get("independence_group"), s["source_id"]
        assert s.get("evidence_class") and s["evidence_class"] != "unclassified", s["source_id"]
        assert s.get("collection") and s.get("title"), s["source_id"]
        assert "depends_on" in s and "local_files" in s, s["source_id"]


def test_booklet_is_one_source_with_matching_hash(kb):
    a01 = next(s for s in kb["sources"] if s["source_id"] == "A01")
    originals = [f for f in a01["local_files"] if f["role"].startswith("original")]
    assert len(originals) == 1
    asset = next(a for a in jl(RAW / "assets.jsonl") if a["asset_id"] == "festival-route-map-2026")
    assert originals[0]["sha256"] == asset["sha256"]
    assert originals[0]["sha256_matches_dataset_record"] is True
    assert not any(s["source_id"].startswith("ORG_LIBRETTO") for s in kb["sources"])


def test_local_files_exist_and_hashes_recorded(kb):
    by_id = {f["file_id"]: f for f in kb["files"]}
    for s in kb["sources"]:
        for lf in s["local_files"]:
            assert lf["file_id"] in by_id and (ROOT / lf["path"]).exists(), lf["path"]
            assert lf["sha256"] == by_id[lf["file_id"]]["sha256"]
    assert all(f.get("manifest_sha256_ok", True) for f in kb["files"])
    assert all(f["size_matches_archive"] in (True, None) for f in kb["files"])


def test_graph_edges_carry_method_and_evidence(kb):
    node_ids = {n["id"] for n in kb["graph"]["nodes"]}
    for e in kb["graph"]["edges"]:
        assert e["method"] in ("curated_dataset", "structured_record", "text_pattern", "co_mention"), e["relation_id"]
        assert e["subject"] in node_ids and e["object"] in node_ids, e["relation_id"]
        if e["method"] != "co_mention":
            assert e["evidence"], e["relation_id"]
            assert e["source_ids"], e["relation_id"]


def test_conflict_registry_contents(kb):
    ids = {c["issue_id"] for c in kb["conflicts"]}
    assert {f"I0{i}" for i in range(1, 8)} <= ids
    assert "V01" in ids
    for c in kb["conflicts"]:
        assert c.get("reason") and c.get("origin") and c.get("type"), c["issue_id"]
    figures = [c for c in kb["conflicts"] if c["origin"] == "quantity_scan"]
    assert any(c["field"] == "count_procession" for c in figures), "the 400-vs-500 procession conflict should be detected"


def test_translations_are_linked_and_dependent(kb):
    en = [u for u in kb["units"] if u["unit_id"].startswith("ORG_STORIA:en:")]
    it = [u for u in kb["units"] if u["unit_id"].startswith("ORG_STORIA:it:")]
    assert en and len(en) == len(it)
    it_ids = {u["unit_id"] for u in it}
    for u in en:
        assert u.get("is_translation") and u.get("translation_of", {}).get("unit_id") in it_ids, u["unit_id"]
    storia = next(s for s in kb["sources"] if s["source_id"] == "ORG_STORIA")
    a01 = next(s for s in kb["sources"] if s["source_id"] == "A01")
    assert storia["independence_group"] == a01["independence_group"]
    assert any(d.get("depends_on") == "A01" for d in storia["depends_on"])


def test_roll_of_honour_matches_results_table(kb):
    rows = kb["tables"]["corsa_results"]
    assert len(rows) == 44 and [r["year"] for r in rows] == list(range(1982, 2026))
    official = {r["year"]: r for r in jl(RAW / "race_results.jsonl")}
    for r in rows:
        o = official[r["year"]]
        for f in ("sword_winner", "sword_district", "palio_district"):
            assert (r[f] or None) == (o[f] or None), (r["year"], f, r[f], o[f])
    assert next(r for r in rows if r["year"] == 2020)["sword_winner"] is None


def test_curated_claims_all_present(kb):
    curated = {c["claim_id"] for c in kb["claims"] if c["origin"] == "curated"}
    web = json.load(open(ROOT / "data" / "curated" / "approved_web_sources.json", encoding="utf-8"))["sources"]
    web_notes = {f"{s['source_id']}-{n['id']}" for s in web for n in s.get("curated_notes", [])}
    assert curated == {c["claim_id"] for c in jl(RAW / "claims.jsonl")} | web_notes
    for c in kb["claims"]:
        assert c["unit_id"] and c["source_ids"] and c["locator_text"], c["claim_id"]
        if c["origin"] == "machine_extracted":
            assert c["review_status"] == "unreviewed"


def test_duplicates_keep_their_references(kb):
    by_id = {u["unit_id"]: u for u in kb["units"]}
    for u in kb["units"]:
        if u.get("dup_role") == "duplicate":
            canon = by_id[u["duplicate_of"]]
            assert any(isinstance(a, dict) and a.get("unit_id") == u["unit_id"] for a in canon.get("also_in", [])), u["unit_id"]


def test_approved_web_sources(kb):
    """The twelve approved web sources: original kept, hash recorded, provenance complete, only declared content ingested."""
    import hashlib
    spec = json.load(open(ROOT / "data" / "curated" / "approved_web_sources.json", encoding="utf-8"))["sources"]
    src = {s["source_id"]: s for s in kb["sources"]}
    assert len(spec) == 12
    for sp in spec:
        s = src[sp["source_id"]]
        assert s["url"].startswith("https://") and s["publisher"] and s["collection"] == "heritage_knowledge"
        assert s["independence_group"] and s["evidence_class"] != "unclassified"
        lf = s["local_files"][0]
        assert hashlib.sha256((ROOT / lf["path"]).read_bytes()).hexdigest() == lf["sha256"], sp["source_id"]
        units = [u for u in kb["units"] if u["source_id"] == sp["source_id"]]
        assert units, sp["source_id"]
        for u in units:
            assert u["collection"] == "heritage_knowledge" and sp["url"] in u["source_urls"]
            if sp.get("text_layer") == "ocr" and u["representation"] != "curated_paraphrase":
                assert u["representation"] == "ocr_text" and u["evidence_weight"] == "weak"     # OCR text never verifies on its own
            if u["representation"] in ("verbatim_text", "ocr_text") and sp["format"] == "pdf":
                assert u["locator"]["pdf_pages"], u["unit_id"]
    # the article that was not acquired contributes a bibliographic record only
    sisti = [u for u in kb["units"] if u["source_id"] == "W_SISTI_2023"]
    assert len(sisti) == 1 and "asset_not_acquired" in sisti[0]["epistemic"] and src["W_SISTI_2023"]["original_in_corpus"] is False
    # the same Vatican biography in two publications is one witness and its copies are collapsed
    assert src["W_VAT_CAUSESANTI"]["independence_group"] == src["W_VAT_LIBRETTO"]["independence_group"] == src["W_VAT_HOMILY"]["independence_group"]
    assert any(u.get("dup_role") == "duplicate" for u in kb["units"] if u["source_id"] in ("W_VAT_CAUSESANTI", "W_VAT_LIBRETTO"))
    # the festival's history page is recorded as a summary of Boccanera, not a second witness
    assert any(d.get("depends_on") == "W_BOCCANERA_1954" for d in src["F_HISTORY"]["depends_on"])
