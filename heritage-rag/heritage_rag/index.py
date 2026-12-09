"""Stages 5-6 - embeddings, de-duplication, translation alignment and the searchable indexes.

Indexes written to data/processed/index/:
  dense.faiss + embeddings.npy   multilingual dense vectors (one per evidence unit)
  bm25_tokens.json               stemmed Italian/English tokens for BM25
  clip.npy + clip_assets.json    image vectors for text-to-image search
The vector index is a replaceable search layer; units.jsonl stays the system of record.
"""
from __future__ import annotations
import re
from collections import defaultdict
from difflib import SequenceMatcher

import numpy as np

from . import config, models
from .entities import gazetteer, name_tokens
from .slots import extract_slots
from .util import fold, read_json, split_sentences, tokenize, write_json


def embed_text(u: dict) -> str:
    return (u["context"] + ". " if u.get("context") else "") + u["text"]


def embed_units(units: list[dict]) -> np.ndarray:
    return models.embed([embed_text(u) for u in units])


# ----------------------------------------------------------------------------- de-duplication
_DEDUPE_REPR = {"verbatim_text", "curated_paraphrase", "authentic_caption", "curated_asset_note", "curated_place_record"}
_SRC_PRIORITY = {"A01": 0}      # the published booklet is the original of the texts it shares with ORG_STORIA


_COMMON_CAPS = {"duca", "patrono", "signora", "signore", "duecento", "trecento", "quattrocento", "santo", "terziero", "terzieri", "offerta",
                "ceri", "corsa", "spada", "palio", "maggio", "storicamente", "immaginate"}


def _sent_keys(text: str) -> list[str]:
    return [k for k in (fold(s) for s in split_sentences(text)) if len(k) > 25]


def _containment(a: list[str], b: list[str]) -> float:
    if not a or not b:
        return 0.0
    hit = sum(1 for s in a if any(s == t or SequenceMatcher(None, s, t).ratio() >= 0.9 for t in b))
    return hit / len(a)


def deduplicate(units: list[dict], emb: np.ndarray) -> dict:
    """Group near-identical passages. Nothing is deleted: the canonical unit lists every other location."""
    idx = [i for i, u in enumerate(units) if u["collection"] == config.COLLECTION_KNOWLEDGE and u["representation"] in _DEDUPE_REPR
           and len(u["text"]) >= 60]
    sims = emb[idx] @ emb[idx].T
    parent = {i: i for i in idx}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    links = []
    keys = {i: _sent_keys(units[i]["text"]) for i in idx}
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            i, j = idx[a], idx[b]
            if sims[a, b] < 0.78 or units[i]["lang"] != units[j]["lang"]:
                continue
            ca, cb = _containment(keys[i], keys[j]), _containment(keys[j], keys[i])
            if max(ca, cb) >= 0.6:
                kind = "near_verbatim" if min(ca, cb) >= 0.8 else "partly_shared_text"
                links.append((i, j, kind, round(float(sims[a, b]), 3), round(max(ca, cb), 2)))
                if kind == "near_verbatim":
                    parent[find(i)] = find(j)
    groups = defaultdict(list)
    for i in idx:
        groups[find(i)].append(i)
    n_groups = 0
    for members in groups.values():
        if len(members) < 2:
            continue
        n_groups += 1
        members.sort(key=lambda i: (_SRC_PRIORITY.get(units[i]["source_id"], 1), units[i]["representation"] != "verbatim_text",
                                    -len(units[i]["text"]), units[i]["unit_id"]))
        canon = units[members[0]]
        gid = "DUP-" + canon["unit_id"]
        canon["dup_group"], canon["dup_role"] = gid, "canonical"
        canon.setdefault("also_in", [])
        for i in members[1:]:
            d = units[i]
            d["dup_group"], d["dup_role"], d["duplicate_of"] = gid, "duplicate", canon["unit_id"]
            canon["also_in"].append({"unit_id": d["unit_id"], "source_id": d["source_id"], "locator_text": d["locator_text"]})
    for i, j, kind, cos, cont in links:
        if kind == "partly_shared_text":
            for x, y in ((i, j), (j, i)):
                units[x].setdefault("shares_text_with", []).append({"unit_id": units[y]["unit_id"], "source_id": units[y]["source_id"],
                                                                    "locator_text": units[y]["locator_text"], "sentence_overlap": cont})
    return {"candidate_pairs": len(links), "near_verbatim_groups": n_groups,
            "duplicates_collapsed": sum(1 for u in units if u.get("dup_role") == "duplicate"),
            "cross_source_pairs": sorted({tuple(sorted((units[i]["source_id"], units[j]["source_id"]))) for i, j, *_ in links
                                          if units[i]["source_id"] != units[j]["source_id"]})}


def align_translations(units: list[dict], emb: np.ndarray) -> tuple[dict, list[dict]]:
    """Link each English paragraph of ORG_STORIA to its Italian original and flag divergences."""
    pos = {u["unit_id"]: i for i, u in enumerate(units)}
    it = [u for u in units if u["unit_id"].startswith("ORG_STORIA:it:")]
    en = [u for u in units if u["unit_id"].startswith("ORG_STORIA:en:")]
    gz, issues, aligned = gazetteer(), [], 0
    for e, i in zip(en, it):
        cos = float(emb[pos[e["unit_id"]]] @ emb[pos[i["unit_id"]]])
        if len(en) != len(it) or cos < 0.55:
            continue
        aligned += 1
        e["translation_of"] = {"unit_id": i["unit_id"], "similarity": round(cos, 3), "basis": "same paragraph position; cross-lingual similarity"}
        i.setdefault("translations", []).append(e["unit_id"])

        def keyset(text, lang):
            out = set()
            for s in extract_slots(text, lang):
                if s.type == "year" and float(s.value) % 100 == 0:
                    continue                      # "1200" vs "13th century" is handled as a century
                if s.type in ("year", "date", "edition", "quantity", "century"):
                    out.add((s.type, s.label()))
            return out
        ks_it, ks_en = keyset(i["text"], "it"), keyset(e["text"], "en")
        names_it = name_tokens(i["text"]) - {fold(w) for w in e["text"].split()}
        ents_it, ents_en = gz.ids(i["text"], True), gz.ids(e["text"], True)
        lost_slots = sorted(f"{t}: {v}" for t, v in ks_it - ks_en)
        added_slots = sorted(f"{t}: {v}" for t, v in ks_en - ks_it)
        low_it = i["text"]
        lost_names = sorted(n for n in names_it if n not in fold(e["text"]) and n not in _COMMON_CAPS
                            and not re.search(rf"(?<![A-Za-zÀ-ÿ]){n}(?![a-zà-ÿ])", low_it))   # never written in lower case = a name
        if lost_slots or added_slots or lost_names or (ents_it ^ ents_en):
            issues.append({
                "type": "translation_divergence", "source_ids": ["ORG_STORIA"], "unit_ids": [i["unit_id"], e["unit_id"]],
                "detected_by": "automatic comparison of dates, figures and names between original and translation",
                "status": "auto_detected_needs_review", "display_status": "uncertain",
                "details": {"in_original_only": lost_slots, "in_translation_only": added_slots, "names_only_in_original": lost_names,
                            "entities_only_in_original": sorted(ents_it - ents_en), "entities_only_in_translation": sorted(ents_en - ents_it)},
                "passages": [{"unit_id": i["unit_id"], "lang": "it", "text": i["text"]}, {"unit_id": e["unit_id"], "lang": "en", "text": e["text"]}],
                "reason": "The English translation does not carry exactly the same dates, figures or names as the Italian original. "
                          "The Italian text is the source; the translation adds no independent evidence.",
            })
    return {"aligned_pairs": aligned, "divergences": len(issues)}, issues


# ----------------------------------------------------------------------------------- indexes
_FAISS_BUILD = """
import sys, numpy as np, faiss
emb = np.load(sys.argv[1]).astype('float32')
index = faiss.IndexFlatIP(emb.shape[1]); index.add(emb)
faiss.write_index(index, sys.argv[2])
q = emb[:5]; s, i = index.search(q, 1)
assert (i[:, 0] == np.arange(len(q))).all(), 'self-search failed'
print(index.ntotal)
"""


def build_indexes(units: list[dict], emb: np.ndarray) -> dict:
    import subprocess
    import sys
    config.INDEX_DIR.mkdir(parents=True, exist_ok=True)
    np.save(config.INDEX_DIR / "embeddings.npy", emb)
    # FAISS is built in its own process: on macOS it cannot share a process with PyTorch (two OpenMP runtimes).
    res = subprocess.run([sys.executable, "-I", "-c", _FAISS_BUILD, str(config.INDEX_DIR / "embeddings.npy"), str(config.INDEX_DIR / "dense.faiss")],
                         capture_output=True, text=True)
    faiss_ok = res.returncode == 0 and res.stdout.strip() == str(len(units))
    if not faiss_ok:
        print("  warning: FAISS index not written:", (res.stderr or res.stdout).strip()[-300:])
    write_json(config.INDEX_DIR / "unit_ids.json", [u["unit_id"] for u in units])
    write_json(config.INDEX_DIR / "bm25_tokens.json", [tokenize(embed_text(u), u["lang"]) for u in units])
    # image vectors (CLIP) for every asset with a preview
    assets, paths = [], []
    for u in units:
        m = u.get("media") or {}
        if u.get("asset") and m.get("preview") and (config.ROOT / m["preview"]).exists():
            assets.append({"asset_key": u["asset_key"], "unit_id": u["unit_id"], "source_id": u["source_id"], "preview": m["preview"],
                           "thumb": m.get("thumb")})
            paths.append(str(config.ROOT / m["preview"]))
    if paths:
        np.save(config.INDEX_DIR / "clip.npy", models.clip_embed_images(paths))
        write_json(config.INDEX_DIR / "clip_assets.json", assets)
    meta = {"faiss_index_written": faiss_ok, "faiss_self_search_check": "passed" if faiss_ok else "failed",
            "query_backend": "exact inner product (NumPy) by default; FAISS optional via HR_DENSE_BACKEND=faiss",
            "embedding_model": config.EMBED_MODEL, "dimensions": int(emb.shape[1]), "vectors": int(emb.shape[0]), "metric": "cosine (inner product on normalised vectors)",
            "bm25": "Okapi BM25 over stemmed Italian/English tokens", "image_model": config.CLIP_IMAGE_MODEL, "image_text_model": config.CLIP_TEXT_MODEL,
            "image_vectors": len(paths)}
    write_json(config.INDEX_DIR / "index_meta.json", meta)
    return meta
