"""Download, filtro e ridimensionamento delle immagini candidate."""
import hashlib
import io
import logging
from urllib.parse import urlsplit

import httpx
from PIL import Image

from ..config import settings
from .crawler import bare_host, polite

log = logging.getLogger("ingest.images")

BAD_WORDS = ("logo", "icon", "sprite", "banner", "sponsor", "sfondo-trasparente", "locandina")
MAX_BYTES = 15_000_000


def url_ok(url: str) -> bool:
    low = url.lower()
    path = urlsplit(low).path
    if path.endswith((".svg", ".gif")) or any(w in low for w in BAD_WORDS):
        return False
    return True


async def fetch_image(client: httpx.AsyncClient, url: str) -> tuple[str, bytes, int, int] | None:
    """Scarica e valida. Ritorna (sha1 dei byte originali, jpeg ridimensionato, width, height) oppure None se scartata."""
    if not url_ok(url):
        return None
    try:
        await polite(bare_host(url))
        r = await client.get(url)
        if r.status_code != 200 or len(r.content) > MAX_BYTES:
            return None
        raw = r.content
        img = Image.open(io.BytesIO(raw))
        if img.format in ("GIF", "SVG"):
            return None
        w, h = img.size
        if min(w, h) < 200 or max(w, h) / min(w, h) > 3:
            return None
        img = img.convert("RGB")
        img.thumbnail((1024, 1024))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=85)
        return hashlib.sha1(raw).hexdigest(), buf.getvalue(), img.size[0], img.size[1]
    except Exception as e:
        log.info("immagine scartata %s: %r", url, e)
        return None


def save_image(sha1: str, jpeg: bytes) -> str:
    """Salva in IMAGES_DIR/{sha1}.jpg e ritorna il filename."""
    settings.images_path.mkdir(parents=True, exist_ok=True)
    name = f"{sha1}.jpg"
    (settings.images_path / name).write_bytes(jpeg)
    return name
