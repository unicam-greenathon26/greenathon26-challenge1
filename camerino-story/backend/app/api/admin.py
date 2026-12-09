"""Endpoint admin: gestione sorgenti (crawling) e prova del retrieval."""
import hashlib
import io
import logging
from urllib.parse import urlparse

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from PIL import Image as PILImage
from pydantic import BaseModel

from .. import retrieve
from ..config import settings
from ..db import get_conn
from ..ingest.pipeline import start_source
from ..llm import embed_texts

log = logging.getLogger("admin")
router = APIRouter(prefix="/admin", tags=["admin"])


class SourceIn(BaseModel):
    root_url: str
    max_depth: int = 3
    max_pages: int = 150
    include_prefix: str | None = None


def _remove_files(filenames: list[str]):
    for name in filenames:
        try:
            (settings.images_path / name).unlink(missing_ok=True)
        except OSError as e:
            log.warning("impossibile cancellare %s: %s", name, e)


def _image_files(conn, source_id: int) -> list[str]:
    rows = conn.execute(
        "SELECT i.filename FROM images i JOIN pages p ON p.id = i.page_id WHERE p.source_id = %s", (source_id,)
    ).fetchall()
    return [r["filename"] for r in rows]


@router.post("/sources")
async def create_source(body: SourceIn):
    url = body.root_url.strip()
    if not url.startswith(("http://", "https://")):
        raise HTTPException(400, "root_url deve iniziare con http:// o https://")
    prefix = (body.include_prefix or "").strip() or None
    with get_conn() as conn:
        if conn.execute("SELECT 1 FROM sources WHERE root_url = %s", (url,)).fetchone():
            raise HTTPException(409, "Sorgente già presente: usa Ricrawla")
        row = conn.execute(
            "INSERT INTO sources (root_url, max_depth, max_pages, include_prefix) VALUES (%s, %s, %s, %s) RETURNING id",
            (url, max(body.max_depth, 0), max(body.max_pages, 1), prefix),
        ).fetchone()
    start_source(row["id"])
    return {"id": row["id"]}


@router.get("/sources")
async def list_sources():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM sources ORDER BY id DESC").fetchall()


@router.post("/sources/{source_id}/recrawl")
async def recrawl(source_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT status FROM sources WHERE id = %s", (source_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Sorgente non trovata")
        if row["status"] in ("crawling", "queued"):
            raise HTTPException(409, "Crawling già in corso su questa sorgente")
        files = _image_files(conn, source_id)
        conn.execute("DELETE FROM pages WHERE source_id = %s", (source_id,))
        conn.execute(
            "UPDATE sources SET status='queued', error=NULL, pages_found=0, pages_done=0, images_done=0, updated_at=now() WHERE id=%s",
            (source_id,),
        )
    _remove_files(files)
    start_source(source_id)
    return {"id": source_id}


@router.delete("/sources/{source_id}")
async def delete_source(source_id: int):
    with get_conn() as conn:
        files = _image_files(conn, source_id)
        conn.execute("DELETE FROM sources WHERE id = %s", (source_id,))  # le cascade puliscono pagine, chunk e immagini
    _remove_files(files)
    return {"ok": True}


@router.get("/sources/{source_id}/pages")
async def source_pages(source_id: int):
    with get_conn() as conn:
        return conn.execute(
            """SELECT p.id, p.url, p.title, length(p.text) AS chars,
                      (SELECT count(*) FROM chunks c WHERE c.page_id = p.id) AS chunks,
                      (SELECT count(*) FROM images i WHERE i.page_id = p.id) AS images
               FROM pages p WHERE p.source_id = %s ORDER BY p.id""",
            (source_id,),
        ).fetchall()


@router.get("/search")
async def search(q: str):
    try:
        res = await retrieve.hybrid_search(q, k=8)
    except Exception as e:
        raise HTTPException(502, f"Retrieval fallito: {e}")
    vec = res["vec"]
    chunks = res["chunks"]
    images = retrieve.search_images(vec, k=6)
    return {
        # score = pertinenza del reranker (0..1); confidence/answerable = cosa farebbe /ask con questa domanda
        "confidence": res["confidence"],
        "answerable": res["answerable"],
        "chunks": [
            {"id": c["id"], "score": c["score"], "content": c["content"],
             "title": c["heading"] or c["title"], "url": c["url"]}
            for c in chunks
        ],
        "images": [
            {"id": i["id"], "score": i["score"], "url": f"/images/{i['filename']}", "alt": i["alt"], "context": i["context"]}
            for i in images
        ],
    }


# ---------- v2: kids_ok, copertura immagini, foto fissate ----------

class KidsIn(BaseModel):
    kids_ok: bool


class PinIn(BaseModel):
    keyword: str
    image_id: int
    alt: str | None = None


def _kw(keyword: str) -> str:
    kw = (keyword or "").strip().lower()
    if len(kw) < 3:
        raise HTTPException(400, "La parola chiave deve avere almeno 3 caratteri")
    return kw


@router.patch("/sources/{source_id}")
async def patch_source(source_id: int, body: KidsIn):
    with get_conn() as conn:
        row = conn.execute("UPDATE sources SET kids_ok = %s WHERE id = %s RETURNING id", (body.kids_ok, source_id)).fetchone()
    if not row:
        raise HTTPException(404, "Sorgente non trovata")
    return {"ok": True}


@router.get("/coverage")
async def coverage():
    sec_cond = "(sec->'image' = 'null'::jsonb OR NOT sec ? 'image')"
    with get_conn() as conn:
        t = conn.execute(
            """SELECT (SELECT count(*) FROM pages) AS pages,
                      (SELECT count(*) FROM pages p WHERE NOT EXISTS (SELECT 1 FROM images i WHERE i.page_id = p.id)) AS pages_without_images,
                      (SELECT count(*) FROM images) AS images,
                      (SELECT count(*) FROM image_pins) AS pins"""
        ).fetchone()
        t2 = conn.execute(
            f"""SELECT count(*) AS sections, count(*) FILTER (WHERE {sec_cond}) AS sections_without_image
                FROM stories, jsonb_array_elements(sections) AS sec"""
        ).fetchone()
        pages = conn.execute(
            """SELECT p.id, p.url, p.title, p.source_id FROM pages p
               WHERE NOT EXISTS (SELECT 1 FROM images i WHERE i.page_id = p.id) ORDER BY p.id LIMIT 200"""
        ).fetchall()
        secs = conn.execute(
            f"""SELECT s.id, s.created_at, s.mode, s.place, sec FROM stories s, jsonb_array_elements(s.sections) AS sec
                WHERE {sec_cond} ORDER BY s.created_at DESC LIMIT 50"""
        ).fetchall()
    return {
        "totals": {**t, **t2},
        "pages_without_images": pages,
        "sections_without_image": [
            {
                "story_id": str(r["id"]),
                "created_at": r["created_at"].isoformat(),
                "mode": r["mode"],
                "place": (r["place"].get("name") or "") if isinstance(r["place"], dict) else "",
                "question": r["sec"].get("question"),
                "card_titles": [c.get("title", "") for c in r["sec"].get("cards", [])],
            }
            for r in secs
        ],
    }


@router.get("/pages/{page_id}/images")
async def page_images(page_id: int):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, filename, alt, context, width, height FROM images WHERE page_id = %s ORDER BY id", (page_id,)
        ).fetchall()
    return [
        {"id": r["id"], "url": f"/images/{r['filename']}", "alt": r["alt"], "context": r["context"], "width": r["width"], "height": r["height"]}
        for r in rows
    ]


@router.delete("/images/{image_id}")
async def delete_image(image_id: int):
    with get_conn() as conn:
        row = conn.execute("DELETE FROM images WHERE id = %s RETURNING filename", (image_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Immagine non trovata")
    _remove_files([row["filename"]])
    return {"ok": True}


@router.get("/pins")
async def list_pins():
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT p.id, p.keyword, p.image_id, p.alt, p.credit, p.credit_url, p.created_at,
                      COALESCE(i.filename, p.filename) AS filename, i.alt AS image_alt, pg.url AS page_url
               FROM image_pins p LEFT JOIN images i ON i.id = p.image_id LEFT JOIN pages pg ON pg.id = i.page_id
               ORDER BY p.id DESC"""
        ).fetchall()
    out = []
    for r in rows:
        credit, credit_url = r["credit"], r["credit_url"]
        if r["image_id"] and r["page_url"]:
            credit = credit or urlparse(r["page_url"]).netloc
            credit_url = credit_url or r["page_url"]
        out.append({
            "id": r["id"], "keyword": r["keyword"], "image_id": r["image_id"], "url": f"/images/{r['filename']}",
            "alt": r["alt"] or r["image_alt"] or "", "credit": credit, "credit_url": credit_url,
            "created_at": r["created_at"].isoformat(),
        })
    return out


@router.post("/pins")
async def create_pin(body: PinIn):
    kw = _kw(body.keyword)
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM images WHERE id = %s", (body.image_id,)).fetchone():
            raise HTTPException(404, "Immagine non trovata")
        row = conn.execute(
            "INSERT INTO image_pins (keyword, image_id, alt) VALUES (%s, %s, %s) RETURNING id",
            (kw, body.image_id, (body.alt or "").strip() or None),
        ).fetchone()
    return {"id": row["id"]}


@router.post("/pins/upload")
async def upload_pin(
    file: UploadFile = File(...),
    keyword: str = Form(...),
    alt: str = Form(""),
    credit: str = Form(""),
    credit_url: str = Form(""),
):
    kw = _kw(keyword)
    data = await file.read(15 * 1024 * 1024 + 1)
    if len(data) > 15 * 1024 * 1024:
        raise HTTPException(400, "File troppo grande (max 15 MB)")
    try:
        PILImage.open(io.BytesIO(data)).verify()
        im = PILImage.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        raise HTTPException(400, "Il file non è un'immagine valida")
    im.thumbnail((1024, 1024))
    filename = f"pin_{hashlib.sha1(data).hexdigest()}.jpg"
    settings.images_path.mkdir(parents=True, exist_ok=True)
    im.save(settings.images_path / filename, "JPEG", quality=85)
    with get_conn() as conn:
        row = conn.execute(
            "INSERT INTO image_pins (keyword, filename, alt, credit, credit_url) VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (kw, filename, alt.strip() or None, credit.strip() or None, credit_url.strip() or None),
        ).fetchone()
    return {"id": row["id"], "url": f"/images/{filename}"}


@router.delete("/pins/{pin_id}")
async def delete_pin(pin_id: int):
    with get_conn() as conn:
        row = conn.execute("DELETE FROM image_pins WHERE id = %s RETURNING filename", (pin_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Pin non trovato")
        fn = row["filename"]
        if fn and not conn.execute("SELECT 1 FROM image_pins WHERE filename = %s", (fn,)).fetchone():
            _remove_files([fn])
    return {"ok": True}
