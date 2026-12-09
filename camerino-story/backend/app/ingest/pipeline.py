"""Pipeline di ingestione: crawl -> chunk -> embedding -> pgvector."""
import asyncio
import logging
import re

import httpx

from ..config import settings
from ..db import get_conn
from ..llm import embed_image, embed_texts
from .chunking import chunk_page, embed_text
from .crawler import crawl
from .images import fetch_image, save_image

log = logging.getLogger("ingest.pipeline")

IMAGES_PER_PAGE = 15
IMAGES_PER_SOURCE = 400
MAX_PAGE_FAILURES = 5

_tasks: set[asyncio.Task] = set()
stats = {"chunk_chars": 0, "images_embedded": 0}  # per stimare i costi dai log


class Fatal(Exception):
    pass


def start_source(source_id: int):
    """Lancia run_source in background (senza coda esterna)."""
    t = asyncio.create_task(run_source(source_id))
    _tasks.add(t)
    t.add_done_callback(_tasks.discard)


def _update(source_id: int, **fields):
    sets = ", ".join(f"{k} = %({k})s" for k in fields)
    with get_conn() as conn:
        conn.execute(f"UPDATE sources SET {sets}, updated_at = now() WHERE id = %(id)s", {**fields, "id": source_id})


def _bump(source_id: int, field: str):
    with get_conn() as conn:
        conn.execute(f"UPDATE sources SET {field} = {field} + 1, updated_at = now() WHERE id = %s", (source_id,))


def _is_fatal(e: Exception) -> bool:
    return bool(re.search(r"embeddings (401|402|403)", str(e)))


async def _store_page(source_id: int, page: dict) -> int | None:
    """Chunk per sezioni, embedding (con titolo/sezione/sito/data come contesto) e salvataggio pagina + chunk.
    Ritorna l'id pagina (None se non ci sono chunk)."""
    chunks = chunk_page(page["title"], page["sections"])
    if not chunks:
        return None
    site, published = page.get("site_name") or "", page.get("published") or ""
    # prima l'embedding: se fallisce non resta nulla a metà
    vecs = await embed_texts([embed_text(c, site, published) for c in chunks], "document")
    stats["chunk_chars"] += sum(len(c["content"]) for c in chunks)
    with get_conn() as conn:
        row = conn.execute(
            """INSERT INTO pages (source_id, url, title, text, site_name, description, published)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (url) DO UPDATE SET source_id = EXCLUDED.source_id, title = EXCLUDED.title,
                 text = EXCLUDED.text, site_name = EXCLUDED.site_name, description = EXCLUDED.description,
                 published = EXCLUDED.published, fetched_at = now()
               RETURNING id""",
            (source_id, page["url"], page["title"], page["text"], site or None,
             (page.get("description") or "")[:1000] or None, published or None),
        ).fetchone()
        page_id = row["id"]
        conn.execute("DELETE FROM chunks WHERE page_id = %s", (page_id,))
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO chunks (page_id, ord, heading, content, embedding) VALUES (%s, %s, %s, %s, %s)",
                [(page_id, i, c["heading"], c["content"], v) for i, (c, v) in enumerate(zip(chunks, vecs))],
            )
    return page_id


async def _store_images(source_id: int, page_id: int, page: dict, client: httpx.AsyncClient, done_count: int) -> int:
    """Scarica, filtra, embedda e salva le immagini della pagina. Ritorna quante ne ha salvate."""
    saved = 0
    tried = 0
    for cand in page["images"]:
        if saved >= IMAGES_PER_PAGE or done_count + saved >= IMAGES_PER_SOURCE or tried >= IMAGES_PER_PAGE * 3:
            break
        tried += 1
        res = await fetch_image(client, cand["url"])
        if not res:
            continue
        sha1, jpeg, w, h = res
        with get_conn() as conn:
            if conn.execute("SELECT 1 FROM images WHERE sha1 = %s", (sha1,)).fetchone():
                continue
        try:
            vec = await embed_image(jpeg, "image/jpeg", text=cand["context"][:500] or None)
        except Exception as e:
            if _is_fatal(e):
                raise Fatal(str(e))
            log.warning("embedding immagine fallito (%s): %s", cand["url"], e)
            continue
        stats["images_embedded"] += 1
        filename = save_image(sha1, jpeg)
        with get_conn() as conn:
            conn.execute(
                """INSERT INTO images (page_id, src_url, sha1, filename, alt, context, width, height, embedding)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (sha1) DO NOTHING""",
                (page_id, cand["url"], sha1, filename, cand["alt"], cand["context"], w, h, vec),
            )
        saved += 1
        _bump(source_id, "images_done")
    return saved


async def run_source(source_id: int):
    """Crawla la sorgente e salva tutto. Non solleva mai: gli errori finiscono in sources.status/error."""
    try:
        if not settings.api_key:
            raise Fatal("OPENAI_API_KEY / OPENROUTER_API_KEY mancante: impossibile creare gli embedding")
        with get_conn() as conn:
            src = conn.execute("SELECT * FROM sources WHERE id = %s", (source_id,)).fetchone()
        if not src:
            return
        _update(source_id, status="crawling", error=None, pages_found=0, pages_done=0, images_done=0)

        def on_found(n):
            _update(source_id, pages_found=n)

        failures = 0
        images_done = 0
        async with httpx.AsyncClient(
            headers={"User-Agent": settings.osm_user_agent}, timeout=15, follow_redirects=True
        ) as img_client:
            async for page in crawl(src["root_url"], src["max_depth"], src["max_pages"], src["include_prefix"], on_found):
                try:
                    page_id = await _store_page(source_id, page)
                    if page_id is None:
                        continue
                    _bump(source_id, "pages_done")
                    failures = 0
                    images_done += await _store_images(source_id, page_id, page, img_client, images_done)
                except Fatal:
                    raise
                except Exception as e:
                    if _is_fatal(e):
                        raise Fatal(str(e))
                    failures += 1
                    log.warning("pagina fallita %s: %s", page["url"], e)
                    if failures >= MAX_PAGE_FAILURES:
                        raise Fatal(f"{failures} pagine di fila fallite, ultimo errore: {e}")
        _update(source_id, status="done")
        log.info(
            "sorgente %s finita: ~%d token di testo, %d immagini embeddate",
            source_id, stats["chunk_chars"] // 4, stats["images_embedded"],
        )
    except Exception as e:
        log.exception("sorgente %s in errore", source_id)
        try:
            _update(source_id, status="error", error=str(e)[:500])
        except Exception:
            log.exception("impossibile salvare lo stato di errore")
