"""HTTP API and web interface:  python -m heritage_rag.api   (http://127.0.0.1:8000, port via HR_PORT)

Read-only over data/processed/. The knowledge collection is the default everywhere; hackathon
instructions and AI-generated image descriptions are only searched when explicitly selected.
"""
from __future__ import annotations
import warnings

warnings.filterwarnings("ignore")

import json                                             # noqa: E402
import os                                               # noqa: E402
from contextlib import asynccontextmanager              # noqa: E402

from fastapi import FastAPI, HTTPException              # noqa: E402
from fastapi.responses import FileResponse, Response    # noqa: E402
from fastapi.staticfiles import StaticFiles             # noqa: E402
from pydantic import BaseModel                          # noqa: E402

from . import config                                    # noqa: E402
from .util import read_json, read_jsonl                 # noqa: E402

K, H, AI = config.COLLECTION_KNOWLEDGE, config.COLLECTION_HACKATHON, config.COLLECTION_AI
COLLECTIONS = {"knowledge": (K,), "hackathon": (H,), "ai": (AI,), "all": (K, H, AI)}
MEDIA_PREFIX = "data/processed/media/"
STATE: dict = {}


# ------------------------------------------------------------------------------------ helpers
def _json(obj) -> Response:
    def default(o):
        try:
            import numpy as np
            if isinstance(o, np.generic):
                return o.item()
            if isinstance(o, np.ndarray):
                return o.tolist()
        except Exception:
            pass
        if isinstance(o, (set, tuple)):
            return list(o)
        return str(o)
    return Response(json.dumps(obj, ensure_ascii=False, default=default), media_type="application/json")


def _url(path: str | None) -> str | None:
    if not path:
        return None
    if path.startswith(MEDIA_PREFIX):
        return "/media/" + path[len(MEDIA_PREFIX):]
    if path.startswith("data/raw/"):
        return "/raw/" + path[len("data/raw/"):]
    return None


def _media(m: dict | None) -> dict | None:
    if not m:
        return None
    out = {"preview": _url(m.get("preview")), "thumb": _url(m.get("thumb")) or _url(m.get("preview"))}
    if m.get("frames"):
        out["frames"] = [{"timecode_s": f.get("timecode_s"), "url": _url(f.get("path"))} for f in m["frames"]]
    return out


def _walk_media(obj):
    """Rewrite every `media` dict inside a verification result to served URLs."""
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            if k == "media" and isinstance(v, dict) and ("preview" in v or "thumb" in v) and not str(v.get("preview") or "").startswith("/"):
                obj[k] = _media(v)
            else:
                _walk_media(v)
    elif isinstance(obj, list):
        for x in obj:
            _walk_media(x)
    return obj


def _retriever():
    if "retriever" not in STATE:
        from .retrieve import get_retriever
        STATE["retriever"] = get_retriever()
    return STATE["retriever"]


def _engine():
    if "engine" not in STATE:
        from .reliability import get_engine
        STATE["engine"] = get_engine()
    return STATE["engine"]


def _compact(hit: dict) -> dict:
    u, r = hit["unit"], _retriever()
    src = r.sources.get(u["source_id"], {})
    return {
        "unit_id": u["unit_id"], "text": u["text"], "context": u.get("context"), "source_id": u["source_id"], "source_ids": u.get("source_ids"),
        "source_title": src.get("title"), "publisher": src.get("publisher"), "url": src.get("url") or src.get("landing_url"),
        "evidence_class": src.get("evidence_class"), "locator_text": u.get("locator_text"), "lang": u.get("lang"),
        "representation": u.get("representation"), "evidence_weight": u.get("evidence_weight"), "epistemic": u.get("epistemic", []),
        "collection": u.get("collection"), "scores": hit.get("scores", {}), "media": _media(u.get("media")), "also_in": u.get("also_in", []),
        "translation_of": u.get("translation_of"), "section": u.get("section"), "section_author": u.get("section_author"),
        "time_scope": u.get("time_scope"), "entities": [e["name"] for e in u.get("entities", [])][:12],
        "matched_via_duplicate": hit.get("matched_via_duplicate"),
    }


def _card(card: dict) -> dict:
    card = dict(card)
    card["media"] = _media(card.get("media"))
    files = STATE.get("files_by_id") or {}
    f = files.get(card.get("asset_key"))
    card["original_url"] = _url(f["path"]) if f else None
    return card


def _fallback_answer(question: str) -> dict:
    hits = _retriever().search(question, k=6, collections=(K,))
    texts = [h["unit"]["text"] for h in hits[:3]]
    return {"answer": " ".join(t if t.rstrip().endswith((".", "!", "?")) else t + "." for t in texts) or "No relevant passage was found in the corpus.",
            "mode": "extractive", "model": None, "retrieved": hits,
            "notes": ["Fallback extractive answer: the three most relevant passages, quoted as they are."]}


# -------------------------------------------------------------------------------------- app
@asynccontextmanager
async def lifespan(app: FastAPI):
    STATE["files_by_id"] = {f["file_id"]: f for f in read_jsonl(config.PROCESSED / "files.jsonl")}
    try:                                   # warm the models so the first question is fast
        eng = _engine()
        _retriever()
        eng.verify_claim("La Corsa alla Spada e Palio nasce nel 1982.")
        STATE["ready"] = True
    except Exception as exc:               # the UI still serves the static registries
        STATE["ready"] = False
        STATE["startup_error"] = repr(exc)
        print("startup warning:", exc)
    yield


app = FastAPI(title="Camerino Heritage RAG", lifespan=lifespan)


class AskBody(BaseModel):
    question: str
    mode: str | None = "auto"
    fresh: bool = False


class VerifyBody(BaseModel):
    text: str


@app.get("/")
def index():
    return FileResponse(config.ROOT / "web" / "index.html")


@app.get("/api/stats")
def stats():
    s = read_json(config.PROCESSED / "build_stats.json", {}) or {}
    return _json({"ready": STATE.get("ready"), "startup_error": STATE.get("startup_error"), "stats": s,
                  "models": {"embedding": config.EMBED_MODEL, "reranker": config.RERANK_MODEL, "nli": config.NLI_MODEL,
                             "image": config.CLIP_IMAGE_MODEL},
                  "thresholds": {"nli_entail_strong": config.NLI_ENTAIL_STRONG, "nli_entail_weak": config.NLI_ENTAIL_WEAK,
                                 "nli_contra_strong": config.NLI_CONTRA_STRONG, "topical_rerank_min": config.TOPICAL_RERANK_MIN,
                                 "premodern_before": config.PREMODERN_BEFORE}})


ASK_CACHE: dict[tuple[str, str], dict] = {}


@app.post("/api/ask")
def ask(body: AskBody):
    q = (body.question or "").strip()
    if not q:
        raise HTTPException(400, "empty question")
    # A question already answered since the server started is served from memory (same answer, same labels).
    # Send "fresh": true to write and check it again. The cache is emptied by a restart, so it never outlives a rebuild.
    key = (" ".join(q.lower().split()), body.mode or "auto")
    if not getattr(body, "fresh", False) and key in ASK_CACHE:
        return _json(dict(ASK_CACHE[key], cached=True))
    try:
        from .generate import answer as generate_answer
        res = generate_answer(q, mode=body.mode or "auto")
    except Exception as exc:
        res = _fallback_answer(q)
        res["notes"] = list(res.get("notes", [])) + [f"generate.answer unavailable ({type(exc).__name__}: {exc})"[:200]]
    verification = _walk_media(_engine().verify_text(res.get("answer") or ""))
    out = {"question": q, "answer": res.get("answer"), "mode": res.get("mode"), "model": res.get("model"), "notes": res.get("notes", []),
           "retrieved": [_compact(h) for h in res.get("retrieved", [])][:12], "verification": verification, "cached": False}
    if res.get("answer") and not any("unavailable" in n for n in out["notes"]):     # never keep a fallback answer
        if len(ASK_CACHE) >= 500:
            ASK_CACHE.clear()
        ASK_CACHE[key] = out
    return _json(out)


@app.post("/api/verify")
def verify(body: VerifyBody):
    text = (body.text or "").strip()
    if not text:
        raise HTTPException(400, "empty text")
    return _json(_walk_media(_engine().verify_text(text)))


@app.get("/api/search")
def search(q: str, k: int = 10, collection: str = "knowledge", lang: str | None = None, source: str | None = None, ads: bool = False):
    if collection not in COLLECTIONS:
        raise HTTPException(400, f"collection must be one of {sorted(COLLECTIONS)}")
    hits = _retriever().search(q, k=max(1, min(k, 40)), collections=COLLECTIONS[collection], langs=[lang] if lang else None,
                               source_ids=[source] if source else None, include_ads=ads)
    return _json({"query": q, "collection": collection, "note": "Scores measure relevance to the query, not reliability.",
                  "hits": [_compact(h) for h in hits]})


@app.get("/api/images")
def images(q: str, k: int = 12):
    return _json({"query": q, "note": "Image similarity (CLIP) is relevance, not evidence.",
                  "results": [_card(c) for c in _retriever().search_images(q, k=max(1, min(k, 48)))]})


@app.get("/api/gallery")
def gallery():
    r = _retriever()
    keys = list(dict.fromkeys(u["asset_key"] for u in r.units if u.get("asset") and u.get("asset_key")))
    return _json({"assets": [_card(r.asset_card(k)) for k in keys]})


@app.get("/api/sources")
def sources():
    rows = read_jsonl(config.PROCESSED / "sources.jsonl")
    counts: dict[str, int] = {}
    for u in read_jsonl(config.PROCESSED / "units.jsonl"):
        counts[u["source_id"]] = counts.get(u["source_id"], 0) + 1
    for s in rows:
        s["unit_count"] = counts.get(s["source_id"], 0)
        for f in s.get("local_files", []):
            f["url"] = _url(f.get("path"))
    return _json({"sources": rows})


@app.get("/api/conflicts")
def conflicts():
    return _json({"conflicts": read_jsonl(config.PROCESSED / "conflicts.jsonl")})


@app.get("/api/graph")
def graph():
    return _json(read_json(config.PROCESSED / "graph.json", {"nodes": [], "edges": []}))


@app.get("/api/entities")
def entities():
    return _json({"entities": read_jsonl(config.PROCESSED / "entities.jsonl")})


@app.get("/api/claims")
def claims():
    return _json({"claims": read_jsonl(config.PROCESSED / "claims.jsonl")})


@app.get("/api/eval")
def evaluation():
    return _json(read_json(config.PROCESSED / "eval_results.json", {"summary": None, "results": []}))


@app.get("/api/unit/{unit_id:path}")
def unit(unit_id: str):
    r = _retriever()
    u = r.by_id.get(unit_id)
    if not u:
        raise HTTPException(404, "unknown unit")
    out = dict(u, media=_media(u.get("media")), source=r.sources.get(u["source_id"]))
    return _json(out)


for _route, _dir in (("/media", config.MEDIA), ("/raw", config.RAW)):
    _dir.mkdir(parents=True, exist_ok=True)
    app.mount(_route, StaticFiles(directory=str(_dir)), name=_route.strip("/"))


def main() -> None:
    import uvicorn
    port = int(os.environ.get("HR_PORT", "8000"))
    print(f"Camerino Heritage RAG -> http://127.0.0.1:{port}")
    uvicorn.run(app, host=os.environ.get("HR_HOST", "127.0.0.1"), port=port, log_level="warning")


if __name__ == "__main__":
    main()
