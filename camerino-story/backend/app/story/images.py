"""Scelta dell'immagine di una sezione (task 05).

generate.py chiama solo queste due funzioni:
  1. `candidates(...)` prima dell'LLM: le immagini da mostrare nel prompt (l'LLM ne sceglie una con image_id);
  2. `choose(...)` dopo l'LLM: l'immagine finale, con la scala di fallback (pin, LLM, pagine vincitrici,
     nome del luogo, Wikimedia Commons, None).
"""
import asyncio
import logging
import re

import httpx

from .. import retrieve
from ..config import settings
from ..db import get_conn
from ..models import Image

log = logging.getLogger("story.images")

K_IMAGES = 6
MIN_IMAGE_SCORE = 0.15
GENERIC_WORDS = {"via", "viale", "piazza", "corso", "largo", "chiesa", "della", "delle", "degli", "dello", "dell"}
_commons_cache: dict[tuple, list[Image]] = {}


def _url(r: dict) -> str:
    return f"/images/{r['filename']}"


def _page_scores(chunks: list[dict]) -> dict[int, float]:
    scores: dict[int, float] = {}
    for c in chunks:
        scores[c["page_id"]] = max(scores.get(c["page_id"], 0), c["score"])
    return scores


def _to_image(r: dict) -> Image:
    return Image(id=r["id"], url=_url(r), alt=r["alt"] or "", source_page_url=r["page_url"])


async def candidates(vec: list[float], chunks: list[dict], exclude_urls: set[str]) -> list[dict]:
    """Immagini candidate per il prompt. Ogni dict: {id, score, filename, alt, context, page_url}.
    `chunks` = chunk vincitori (id, score, content, title, url, page_id). `exclude_urls` = Image.url già usati nella storia."""
    out: list[dict] = []
    scores = _page_scores(chunks)
    if scores:
        rows = await asyncio.to_thread(retrieve.images_of_pages, vec, list(scores))
        for r in rows:
            r["score"] = scores[r["page_id"]] * max(r["sim"], 0.01)
        rows.sort(key=lambda r: -r["score"])
        out = [r for r in rows if _url(r) not in exclude_urls][:K_IMAGES]
    if len(out) < K_IMAGES:
        glob = await asyncio.to_thread(retrieve.search_images, vec, K_IMAGES + len(exclude_urls) + len(out),
                                       MIN_IMAGE_SCORE)
        seen = {r["id"] for r in out}
        for r in glob:
            if r["id"] not in seen and _url(r) not in exclude_urls and len(out) < K_IMAGES:
                out.append(r)
                seen.add(r["id"])
    return out


def _by_pins(chunks, place, question, exclude_urls) -> Image | None:
    text = " ".join([place["name"] if place and question is None else "", question or ""]
                    + [c["title"] or "" for c in chunks[:3]]).lower()
    pins = [p for p in retrieve.image_pins() if p["keyword"] and p["keyword"].lower() in text]
    pins.sort(key=lambda p: (len(p["keyword"]), p["id"]), reverse=True)
    for p in pins:
        if p["image_id"] and p["filename"]:
            img = Image(id=p["image_id"], url=f"/images/{p['filename']}", alt=p["pin_alt"] or p["alt"] or "",
                        source_page_url=p["page_url"] or "")
        elif p["pin_filename"]:
            img = Image(id=0, url=f"/images/{p['pin_filename']}", alt=p["pin_alt"] or "",
                        source_page_url=p["credit_url"] or "", credit=p["credit"])
        else:
            continue
        if img.url not in exclude_urls:
            return img
    return None


def _by_winner_pages(scores: dict[int, float], exclude_urls) -> Image | None:
    """Altre immagini (tutte) delle pagine vincitrici, in ordine di page_score."""
    if not scores:
        return None
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT i.id, i.page_id, i.filename, i.alt, p.url AS page_url FROM images i "
            "JOIN pages p ON p.id = i.page_id WHERE i.page_id = ANY(%s) ORDER BY i.id", (list(scores),)).fetchall()
    rows.sort(key=lambda r: -scores[r["page_id"]])
    return next((_to_image(r) for r in rows if _url(r) not in exclude_urls), None)


def _by_place_name(place, source_id, exclude_urls) -> Image | None:
    if not place:
        return None
    words = [w for w in re.findall(r"\w+", place["name"].lower()) if len(w) >= 4 and w not in GENERIC_WORDS]
    if not words:
        return None
    for sid in ([source_id] if source_id else []) + [None]:
        rows = retrieve.images_by_words(words, sid)
        img = next((_to_image(r) for r in rows if _url(r) not in exclude_urls), None)
        if img:
            return img
    return None


def _commons(lat: float, lon: float, exclude_urls) -> Image | None:
    key = (round(lat, 3), round(lon, 3))
    if key not in _commons_cache:
        found: list[Image] = []
        try:
            params = {"action": "query", "generator": "geosearch", "ggscoord": f"{lat}|{lon}", "ggsradius": 1000,
                      "ggsnamespace": 6, "ggslimit": 10, "prop": "imageinfo", "iiprop": "url|extmetadata|mime",
                      "iiurlwidth": 1024, "format": "json"}
            r = httpx.get("https://commons.wikimedia.org/w/api.php", params=params, timeout=4,
                          headers={"User-Agent": settings.osm_user_agent})
            r.raise_for_status()
            if "error" in r.json():
                raise RuntimeError(r.json()["error"].get("code"))
            for page in (r.json().get("query") or {}).get("pages", {}).values():
                info = (page.get("imageinfo") or [{}])[0]
                if info.get("mime") not in ("image/jpeg", "image/png") or not info.get("thumburl"):
                    continue
                meta = info.get("extmetadata") or {}
                alt = re.sub(r"<[^>]+>", "", (meta.get("ObjectName") or {}).get("value") or "") or \
                    re.sub(r"\.\w+$", "", page.get("title", "").removeprefix("File:"))
                lic = (meta.get("LicenseShortName") or {}).get("value") or ""
                found.append(Image(id=0, url=info["thumburl"], alt=alt, source_page_url=info.get("descriptionurl", ""),
                                   credit="Wikimedia Commons · " + lic if lic else "Wikimedia Commons"))
        except Exception as e:
            log.info("commons: %s", e)
            return None  # errore: non metto in cache, riprovo alla prossima
        _commons_cache[key] = found
    return next((i for i in _commons_cache[key] if i.url not in exclude_urls), None)


def _images_of(page_ids: list[int]) -> list[dict]:
    with get_conn() as conn:
        return conn.execute(
            "SELECT i.id, i.page_id, i.filename, i.alt, p.url AS page_url FROM images i "
            "JOIN pages p ON p.id = i.page_id WHERE i.page_id = ANY(%s) ORDER BY i.id", (page_ids,)).fetchall()


async def gallery(first: Image | None, cands: list[dict], chunks: list[dict], exclude_urls: set[str],
                  n: int = 3) -> list[Image]:
    """Fino a `n` immagini per lo sfondo della sezione: `first` (da choose) + altre delle pagine citate,
    prima le candidate più simili, poi le altre immagini di quelle pagine. Mai immagini di pagine non citate."""
    if not first:
        return []
    out, seen = [first], {first.url} | exclude_urls
    pages = {c["page_id"] for c in chunks}
    for c in cands:
        if len(out) < n and c.get("page_id") in pages and _url(c) not in seen:
            out.append(_to_image(c))
            seen.add(_url(c))
    if len(out) < n and pages:
        scores = _page_scores(chunks)
        rows = await asyncio.to_thread(_images_of, list(pages))
        rows.sort(key=lambda r: -scores[r["page_id"]])
        for r in rows:
            if len(out) < n and _url(r) not in seen:
                out.append(_to_image(r))
                seen.add(_url(r))
    return out


async def choose(raw: dict, cands: list[dict], chunks: list[dict], place: dict | None, question: str | None,
                 exclude_urls: set[str]) -> Image | None:
    """Immagine finale della sezione. `raw` = JSON dell'LLM (raw.get("image_id")), `place` = Place come dict o None,
    `question` = None per la prima sezione. Ritorna None solo se proprio non c'è nulla (il frontend mostra un placeholder)."""
    def done(step: str, img: Image | None):
        log.warning("image step=%s url=%s", step, img.url if img else None)
        return img

    img = await asyncio.to_thread(_by_pins, chunks, place, question, exclude_urls)
    if img:
        return done("0-pin", img)

    # solo immagini delle pagine che le card citano davvero: un'immagine di un'altra pagina
    # (anche se "simile" per embedding) è quasi sempre un altro luogo
    cited_pages = {c["page_id"] for c in chunks}
    cands = [c for c in cands if _url(c) not in exclude_urls and (not cited_pages or c.get("page_id") in cited_pages)]
    if cands:
        chosen = next((i for i in cands if i["id"] == raw.get("image_id")), None)
        return done("1-llm" if chosen else "1-cands0", _to_image(chosen or cands[0]))

    img = await asyncio.to_thread(_by_winner_pages, _page_scores(chunks), exclude_urls)
    if img:
        return done("2-pagine", img)

    img = await asyncio.to_thread(_by_place_name, place, chunks[0]["source_id"] if chunks else None, exclude_urls)
    if img:
        return done("3-nome", img)

    if settings.allow_commons_images and place and place.get("lat") is not None:
        img = await asyncio.to_thread(_commons, place["lat"], place["lon"], exclude_urls)
        if img:
            return done("4-commons", img)
    return done("5-none", None)
