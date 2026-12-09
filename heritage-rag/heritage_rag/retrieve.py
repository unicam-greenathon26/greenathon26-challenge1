"""Hybrid retrieval: BM25 + dense vectors + entity match, fused with reciprocal rank and reranked.

Every hit carries its individual scores so the interface can show them, and every score is
labelled for what it is: a measure of *relevance to the query*. None of these numbers says
whether a passage is true; that judgement belongs to the reliability engine.
"""
from __future__ import annotations
import os
from functools import lru_cache

import numpy as np
from rank_bm25 import BM25Okapi

from . import config, models
from .entities import gazetteer
from .index import embed_text
from .util import read_json, read_jsonl, tokenize

K, H, AI = config.COLLECTION_KNOWLEDGE, config.COLLECTION_HACKATHON, config.COLLECTION_AI


class Retriever:
    def __init__(self):
        self.units = read_jsonl(config.PROCESSED / "units.jsonl")
        self.by_id = {u["unit_id"]: u for u in self.units}
        self.sources = {s["source_id"]: s for s in read_jsonl(config.PROCESSED / "sources.jsonl")}
        self.emb = np.load(config.INDEX_DIR / "embeddings.npy")
        # Dense search backend. Default: exact inner product in NumPy over embeddings.npy, which returns
        # the same ranking as the flat FAISS index. FAISS itself is opt-in (HR_DENSE_BACKEND=faiss) because
        # on macOS PyTorch and FAISS each bundle an OpenMP runtime and crash when loaded in one process.
        self.faiss = None
        if os.environ.get("HR_DENSE_BACKEND") == "faiss":
            import faiss
            self.faiss = faiss.read_index(str(config.INDEX_DIR / "dense.faiss"))
        self.tokens = read_json(config.INDEX_DIR / "bm25_tokens.json")
        self.bm25 = BM25Okapi(self.tokens)
        self.entity_ids = [{e["entity_id"] for e in u.get("entities", [])} for u in self.units]
        clip = config.INDEX_DIR / "clip.npy"
        self.clip = np.load(clip) if clip.exists() else None
        self.clip_assets = read_json(config.INDEX_DIR / "clip_assets.json", []) or []
        self.gz = gazetteer()

    # ------------------------------------------------------------------------------- filters
    def _mask(self, collections, langs, source_ids, include_ads) -> np.ndarray:
        mask = np.zeros(len(self.units), dtype=bool)
        for i, u in enumerate(self.units):
            if u["collection"] not in collections:
                continue
            if langs and u["lang"] not in langs:
                continue
            if source_ids and not (set(u["source_ids"]) & set(source_ids)):
                continue
            if not include_ads and ("advertising" in u["epistemic"] or u.get("evidence_role") == "link_only"):
                continue
            mask[i] = True
        return mask

    # -------------------------------------------------------------------------------- search
    def search(self, query: str, k: int = 10, collections: tuple = (K,), langs: list[str] | None = None, source_ids: list[str] | None = None,
               rerank: bool = True, collapse_duplicates: bool = True, include_ads: bool = False, pool: int | None = None) -> list[dict]:
        mask = self._mask(collections, langs, source_ids, include_ads)
        if not mask.any():
            return []
        n = len(self.units)
        # 1. lexical
        bm = self.bm25.get_scores(tokenize(query))
        bm[~mask] = -1
        bm_order = [i for i in np.argsort(-bm)[:config.BM25_TOP_K] if bm[i] > 0]
        # 2. dense (FAISS inner product on normalised vectors = cosine)
        qv = models.embed([query])
        if self.faiss is not None:
            d_scores, d_idx = self.faiss.search(qv, min(n, 400))
            d_scores, d_idx = d_scores[0], d_idx[0]
        else:
            sims = self.emb @ qv[0]
            d_idx = np.argsort(-sims)[:min(n, 400)]
            d_scores = sims[d_idx]
        dense = {int(i): float(s) for i, s in zip(d_idx, d_scores) if mask[i]}
        dn_order = list(dense)[:config.DENSE_TOP_K]
        # 3. entity match: units that mention the specific entities named in the query
        q_ents = self.gz.ids(query, specific_only=True)
        en_order = []
        if q_ents:
            shared = [(len(q_ents & self.entity_ids[i]), i) for i in range(n) if mask[i] and q_ents & self.entity_ids[i]]
            en_order = [i for _, i in sorted(shared, key=lambda t: (-t[0], -dense.get(t[1], 0)))][:config.BM25_TOP_K]
        # reciprocal rank fusion
        rrf: dict[int, float] = {}
        for order, weight in ((bm_order, 1.0), (dn_order, 1.0), (en_order, 0.5)):
            for rank, i in enumerate(order):
                rrf[i] = rrf.get(i, 0.0) + weight / (config.RRF_K + rank + 1)
        cand = sorted(rrf, key=rrf.get, reverse=True)[:pool or config.RERANK_TOP_K]
        hits = []
        for i in cand:
            u = self.units[i]
            hits.append({"unit": u, "scores": {
                "bm25": round(float(bm[i]), 3) if bm[i] > 0 else 0.0, "bm25_rank": bm_order.index(i) + 1 if i in bm_order else None,
                "dense_cosine": round(dense.get(i, float(self.emb[i] @ qv[0])), 3), "dense_rank": dn_order.index(i) + 1 if i in dn_order else None,
                "entity_match": sorted(q_ents & self.entity_ids[i]), "rrf": round(rrf[i], 5), "rerank": None}})
        if rerank and hits:
            scores = models.rerank(query, [embed_text(h["unit"]) for h in hits])
            for h, s in zip(hits, scores):
                h["scores"]["rerank"] = round(float(s), 4)
            hits.sort(key=lambda h: h["scores"]["rerank"], reverse=True)
        if collapse_duplicates:
            seen, out = set(), []
            for h in hits:
                key = h["unit"].get("dup_group") or h["unit"]["unit_id"]
                if key in seen:
                    continue
                seen.add(key)
                if h["unit"].get("dup_role") == "duplicate":       # show the canonical text, keep this location
                    canon = self.by_id.get(h["unit"]["duplicate_of"])
                    if canon:
                        h = dict(h, unit=canon, matched_via_duplicate=h["unit"]["unit_id"])
                out.append(h)
            hits = out
        return hits[:k]

    # -------------------------------------------------------------------------- image search
    def search_images(self, query: str, k: int = 12) -> list[dict]:
        """Text-to-image search (CLIP). Returns each asset with its authentic caption and, separately, its AI description."""
        if self.clip is None:
            return []
        qv = models.clip_embed_text([query])[0]
        sims = self.clip @ qv
        out = []
        for i in np.argsort(-sims)[:k]:
            a = self.clip_assets[int(i)]
            out.append(dict(self.asset_card(a["asset_key"]), image_similarity=round(float(sims[i]), 3)))
        return out

    def asset_card(self, asset_key: str) -> dict:
        us = [u for u in self.units if u.get("asset_key") == asset_key]
        primary = next((u for u in us if u.get("asset")), None)
        card = {"asset_key": asset_key, "source_id": primary["source_id"] if primary else None, "asset": primary.get("asset") if primary else None,
                "media": primary.get("media") if primary else None, "context": primary.get("context") if primary else None,
                "authentic": [{"unit_id": u["unit_id"], "text": u["text"], "representation": u["representation"], "locator_text": u["locator_text"]}
                              for u in us if u["representation"] in ("filename_caption", "authentic_caption", "embedded_metadata", "curated_asset_note")],
                "ocr": [{"unit_id": u["unit_id"], "text": u["text"], "ocr": u.get("ocr")} for u in us if u["representation"] == "ocr_text"],
                "ai_generated": [{"unit_id": u["unit_id"], "lang": u["lang"], "text": u["text"], "ai": u.get("ai")} for u in us
                                 if u["representation"] == "ai_description"]}
        return card


@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    return Retriever()
