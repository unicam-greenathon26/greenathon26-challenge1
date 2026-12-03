"""Ricerca sui contenuti verificati.

- `search_chunks`: solo vettoriale (pgvector, coseno).
- `hybrid_search`: vettoriale + parole chiave (full text italiano pesato per rarità del termine) -> reranker.
  Il punteggio del reranker (0..1) è la "fiducia": sotto le soglie il chiamante deve dire che non è sicuro.
"""
import asyncio
import logging
import math

from . import llm
from .config import settings
from .db import get_conn

log = logging.getLogger("retrieve")

CHUNK_COLS = """c.id, c.content, c.heading, p.title, p.url, c.page_id, p.source_id, p.site_name, p.published, c.ord"""

# Soglie del reranker (voyage rerank-2.5), tarate a mano su 18 domande vere (dic 2026):
# domande a cui le fonti rispondono -> migliore >= 0.73; domande fuori tema (pizza, treni, Tokyo, carbonara) -> <= 0.55
RERANK_KEEP = 0.45    # un chunk sotto questa soglia non finisce nel prompt
RERANK_ANSWER = 0.60  # se il migliore è sotto, la risposta è "non sono sicuro"
# Se il reranker non risponde si ripiega sul coseno (meno affidabile: soglie più prudenti)
VEC_KEEP = 0.45
VEC_ANSWER = 0.52
# OpenAI (text-embedding-3-large, 1024 dim, nessun reranker): coseno tarato su 23 domande vere (dic 2026):
# domande a cui le fonti rispondono -> migliore >= 0.51; fuori tema -> <= 0.40
OPENAI_KEEP = 0.42
OPENAI_ANSWER = 0.46


def search_chunks(query_vec: list[float], k: int = 8, min_score: float = 0.0, kids: bool = False) -> list[dict]:
    """Ritorna [{id, score, content, heading, title, url, page_id, source_id, ...}] ordinati per score decrescente
    (score = 1 - distanza coseno). Con kids=True ignora le sorgenti con kids_ok = false."""
    sql = f"""
        SELECT {CHUNK_COLS}, 1 - (c.embedding <=> %(q)s::vector) AS score
        FROM chunks c JOIN pages p ON p.id = c.page_id JOIN sources s ON s.id = p.source_id
        WHERE NOT %(kids)s OR s.kids_ok
        ORDER BY c.embedding <=> %(q)s::vector
        LIMIT %(k)s
    """
    with get_conn() as conn:
        rows = conn.execute(sql, {"q": query_vec, "k": k, "kids": kids}).fetchall()
    return [r for r in rows if r["score"] >= min_score]


def keyword_chunks(query: str, k: int = 30, kids: bool = False) -> list[dict]:
    """Full text italiano (stemming: terzieri ~ terziero). Ogni termine pesa quanto è raro (IDF stile BM25),
    così "camerino" (ovunque) conta poco e "terzier" (raro) conta molto. Ritorna i chunk con `kscore`."""
    with get_conn() as conn:
        terms = [r["t"] for r in conn.execute(
            "SELECT DISTINCT unnest(tsvector_to_array(to_tsvector('italian', %s))) AS t", (query,)).fetchall()]
        terms = [t for t in terms if len(t) >= 3][:12]
        if not terms:
            return []
        params = {f"t{i}": t for i, t in enumerate(terms)}
        dfs = conn.execute(
            "SELECT count(*) AS n, " + ", ".join(
                f"count(*) FILTER (WHERE tsv @@ plainto_tsquery('simple', %(t{i})s)) AS d{i}" for i in range(len(terms)))
            + " FROM chunks", params).fetchone()
        n = max(dfs["n"], 1)
        weights = {}
        for i in range(len(terms)):
            df = dfs[f"d{i}"]
            if df:
                weights[i] = math.log(1 + (n - df + 0.5) / (df + 0.5))
        if not weights:
            return []
        score_sql = " + ".join(f"(CASE WHEN c.tsv @@ plainto_tsquery('simple', %(t{i})s) THEN {w:.4f} ELSE 0 END)"
                               for i, w in weights.items())
        any_sql = " || ".join(f"plainto_tsquery('simple', %(t{i})s)" for i in weights)
        sql = f"""
            SELECT {CHUNK_COLS}, ({score_sql}) AS kscore
            FROM chunks c JOIN pages p ON p.id = c.page_id JOIN sources s ON s.id = p.source_id
            WHERE c.tsv @@ ({any_sql}) AND (NOT %(kids)s OR s.kids_ok)
            ORDER BY kscore DESC, ts_rank_cd(c.tsv, {any_sql}) DESC
            LIMIT %(k)s
        """
        return conn.execute(sql, {**params, "k": k, "kids": kids}).fetchall()


def _rerank_doc(c: dict) -> str:
    return f"{c['heading'] or c['title'] or ''}\n{c['content']}"[:2000]


async def hybrid_search(query: str, k: int = 8, kids: bool = False, rerank_query: str | None = None,
                        max_per_page: int = 3) -> dict:
    """Ritorna {chunks, confidence, answerable, reranked}.
    chunks: i migliori k (score = pertinenza 0..1, tutti sopra la soglia di tenuta), al massimo max_per_page per pagina.
    confidence: punteggio del migliore. answerable: False -> rispondere "non sono sicuro"."""
    vec = await llm.embed_query(query)
    vec_rows, kw_rows = await asyncio.gather(
        asyncio.to_thread(search_chunks, vec, 40, 0.0, kids),
        asyncio.to_thread(keyword_chunks, query, 30, kids),
    )
    cands: dict[int, dict] = {}
    for rank, r in enumerate(vec_rows):
        cands[r["id"]] = {**r, "vscore": r["score"], "rrf": 1 / (60 + rank)}
    for rank, r in enumerate(kw_rows):
        c = cands.setdefault(r["id"], {**r, "vscore": None, "rrf": 0.0})
        c["rrf"] += 1 / (60 + rank)
        c["kscore"] = r["kscore"]
    pool = sorted(cands.values(), key=lambda c: -c["rrf"])[:60]
    if not pool:
        return {"chunks": [], "confidence": 0.0, "answerable": False, "reranked": False, "vec": vec}

    reranked = True
    try:
        scores = await llm.rerank(rerank_query or query, [_rerank_doc(c) for c in pool])
        for c, s in zip(pool, scores):
            c["score"] = s
        keep, answer = RERANK_KEEP, RERANK_ANSWER
    except Exception as e:
        if not settings.use_openai:
            log.warning("reranker non disponibile, uso il coseno: %s", e)
        reranked = False
        for c in pool:
            c["score"] = c["vscore"] if c["vscore"] is not None else 0.0
        keep, answer = (OPENAI_KEEP, OPENAI_ANSWER) if settings.use_openai else (VEC_KEEP, VEC_ANSWER)

    pool.sort(key=lambda c: -c["score"])
    out, per_page = [], {}
    for c in pool:
        if c["score"] < keep or len(out) >= k:
            continue
        if per_page.get(c["page_id"], 0) >= max_per_page:
            continue
        per_page[c["page_id"]] = per_page.get(c["page_id"], 0) + 1
        out.append(c)
    confidence = pool[0]["score"]
    log.info("retrieval q=%r conf=%.3f reranked=%s top=%s", query[:80], confidence, reranked,
             [(c["id"], round(c["score"], 3), (c["heading"] or c["title"] or "")[:50]) for c in out[:5]])
    return {"chunks": out, "confidence": confidence, "answerable": confidence >= answer and bool(out),
            "reranked": reranked, "vec": vec}


def search_images(query_vec: list[float], k: int = 6, min_score: float = 0.0) -> list[dict]:
    """Ritorna [{id, score, filename, alt, context, page_url}] ordinati per score decrescente."""
    sql = """
        SELECT i.id, i.page_id, 1 - (i.embedding <=> %(q)s::vector) AS score, i.filename,
               i.alt, i.context, p.url AS page_url
        FROM images i JOIN pages p ON p.id = i.page_id
        ORDER BY i.embedding <=> %(q)s::vector
        LIMIT %(k)s
    """
    with get_conn() as conn:
        rows = conn.execute(sql, {"q": query_vec, "k": k}).fetchall()
    return [r for r in rows if r["score"] >= min_score]


def images_of_pages(query_vec: list[float], page_ids: list[int]) -> list[dict]:
    """Tutte le immagini delle pagine date: [{id, page_id, sim, filename, alt, context, page_url}]."""
    sql = """
        SELECT i.id, i.page_id, 1 - (i.embedding <=> %(q)s::vector) AS sim, i.filename,
               i.alt, i.context, p.url AS page_url
        FROM images i JOIN pages p ON p.id = i.page_id
        WHERE i.page_id = ANY(%(p)s)
    """
    with get_conn() as conn:
        return conn.execute(sql, {"q": query_vec, "p": page_ids}).fetchall()


def images_by_words(words: list[str], source_id: int | None = None, limit: int = 30) -> list[dict]:
    """Immagini con una delle parole in alt/context (ILIKE), opzionalmente di una sola sorgente."""
    pats = [f"%{w}%" for w in words]
    sql = """
        SELECT i.id, i.filename, i.alt, i.context, p.url AS page_url
        FROM images i JOIN pages p ON p.id = i.page_id
        WHERE (i.alt ILIKE ANY(%(w)s) OR i.context ILIKE ANY(%(w)s))
          AND (%(s)s::int IS NULL OR p.source_id = %(s)s)
        ORDER BY i.id LIMIT %(l)s
    """
    with get_conn() as conn:
        return conn.execute(sql, {"w": pats, "s": source_id, "l": limit}).fetchall()


def image_pins() -> list[dict]:
    """Pin manuali con i dati dell'immagine collegata (se c'e')."""
    sql = """
        SELECT pn.id, pn.keyword, pn.image_id, pn.filename AS pin_filename, pn.alt AS pin_alt, pn.credit,
               pn.credit_url, i.filename, i.alt, p.url AS page_url
        FROM image_pins pn LEFT JOIN images i ON i.id = pn.image_id LEFT JOIN pages p ON p.id = i.page_id
    """
    with get_conn() as conn:
        return conn.execute(sql).fetchall()
