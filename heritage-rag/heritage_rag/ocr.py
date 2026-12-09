"""OCR with a persistent cache.

Engine: Apple Vision (via ocrmac) on macOS, Tesseract if installed, otherwise none.
Every result is cached in data/processed/ocr/<sha256>.json together with the engine name and
per-line confidence, so the knowledge base can be rebuilt on a machine that has no OCR engine.
OCR text is always labelled `ocr_text` downstream and never silently merged with a text layer.
"""
from __future__ import annotations
import io
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageOps

from . import config
from .util import read_json, write_json, sha256_file

Image.MAX_IMAGE_PIXELS = None
_LANGS = ["it-IT", "en-US"]


def _engine() -> str:
    try:
        import ocrmac  # noqa: F401
        return "apple_vision"
    except Exception:
        pass
    return "tesseract" if shutil.which("tesseract") else "none"


def _vision(img: Image.Image) -> list[dict]:
    from ocrmac import ocrmac
    res = ocrmac.OCR(img, language_preference=_LANGS, recognition_level="accurate").recognize()
    lines = []
    for text, conf, bbox in res:  # bbox = (x, y, w, h) normalised, origin bottom-left
        x, y, w, h = bbox
        lines.append({"text": text, "conf": round(float(conf), 3),
                      "bbox": [round(x, 4), round(1 - y - h, 4), round(w, 4), round(h, 4)]})
    lines.sort(key=lambda l: (round(l["bbox"][1], 2), l["bbox"][0]))
    return lines


def _tesseract(img: Image.Image) -> list[dict]:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    out = subprocess.run(["tesseract", "stdin", "stdout", "-l", "ita+eng", "tsv"], input=buf.getvalue(),
                         capture_output=True, check=False).stdout.decode("utf-8", "ignore")
    rows, lines = [r.split("\t") for r in out.splitlines()[1:]], {}
    for r in rows:
        if len(r) >= 12 and r[11].strip() and float(r[10]) >= 0:
            key = (r[2], r[3], r[4])
            lines.setdefault(key, []).append((r[11], float(r[10]) / 100))
    return [{"text": " ".join(w for w, _ in ws), "conf": round(sum(c for _, c in ws) / len(ws), 3), "bbox": None}
            for ws in lines.values()]


def ocr_image(path: Path, cache_key: str | None = None, max_side: int = 3200, crop: tuple | None = None) -> dict:
    """OCR one image file. `crop` is an optional (left, top, right, bottom) box in relative units."""
    key = cache_key or sha256_file(path)
    if crop:
        key += "_" + "_".join(f"{int(c * 1000)}" for c in crop)
    cache = config.OCR_CACHE / f"{key}.json"
    cached = read_json(cache)
    if cached is not None:
        return cached
    engine = _engine()
    if engine == "none":
        return {"engine": "none", "lines": [], "text": "", "mean_conf": None, "cached": False}
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    if crop:
        w, h = img.size
        img = img.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    if max(img.size) > max_side:
        img.thumbnail((max_side, max_side))
    lines = _vision(img) if engine == "apple_vision" else _tesseract(img)
    lines = [l for l in lines if l["text"].strip()]
    result = {
        "engine": engine,
        "languages": _LANGS,
        "source_image": str(path),
        "image_size": list(img.size),
        "lines": lines,
        "text": "\n".join(l["text"] for l in lines),
        "mean_conf": round(sum(l["conf"] for l in lines) / len(lines), 3) if lines else None,
    }
    write_json(cache, result)
    return result
