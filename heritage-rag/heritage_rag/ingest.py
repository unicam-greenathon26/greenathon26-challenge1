"""Stage 1 - inventory and raw extraction.

Every file from both archives is hashed and recorded (files.jsonl). Originals are never modified.
Text, layout, embedded metadata, previews, OCR and transcripts are written to
data/processed/extracted/<file_id>.json so later stages never touch the raw files again.
"""
from __future__ import annotations
import json
import mimetypes
import re
import subprocess
import zipfile
from datetime import datetime
from pathlib import Path

import pymupdf
from PIL import Image, ImageOps, IptcImagePlugin

from . import config
from .ocr import ocr_image
from .util import clean_text, read_json, sha256_file, write_json, write_jsonl

Image.MAX_IMAGE_PIXELS = None
EXTRACTED = config.PROCESSED / "extracted"

KIND_BY_EXT = {
    ".pdf": "pdf", ".docx": "docx", ".pptx": "pptx", ".jpg": "image", ".jpeg": "image", ".png": "image",
    ".mov": "video", ".mp4": "video", ".json": "json", ".jsonl": "jsonl", ".geojson": "json", ".md": "markdown",
    ".csv": "csv", ".html": "html",
}


# ------------------------------------------------------------------------------------ inventory
def build_inventory() -> list[dict]:
    """Hash every extracted file and link it to its archive member. Verifies the dataset manifest."""
    rows = []
    manifest = read_json(config.RAW_OFFICIAL / "manifest.json", {}) or {}
    manifest_sha = {f["path"]: f["sha256"] for f in manifest.get("files", [])}
    for archive_key, base in (("official_dataset", config.RAW_OFFICIAL), ("organizer", config.RAW_ORGANIZER), ("approved_web", config.RAW_WEB)):
        zip_path = config.ROOT / config.ARCHIVES[archive_key] if archive_key in config.ARCHIVES else None
        members = {}
        if zip_path and zip_path.exists():
            with zipfile.ZipFile(zip_path) as zf:
                for info in zf.infolist():
                    if not info.is_dir():
                        members[info.filename] = info
        for path in sorted(p for p in base.rglob("*") if p.is_file() and p.name != ".DS_Store"):
            rel = path.relative_to(base).as_posix()
            sha = sha256_file(path)
            info = members.get(rel)
            row = {
                "file_id": "F-" + sha[:12],
                "path": path.relative_to(config.ROOT).as_posix(),
                "filename": path.name,
                "kind": KIND_BY_EXT.get(path.suffix.lower(), "other"),
                "mime": mimetypes.guess_type(path.name)[0],
                "bytes": path.stat().st_size,
                "sha256": sha,
                "archive": config.ARCHIVES.get(archive_key, "none (fetched from the web on 2026-12-02; see approved_web_sources.json)"),
                "archive_key": archive_key,
                "archive_member": rel,
                "archive_member_modified": datetime(*info.date_time).isoformat() if info else None,
                "size_matches_archive": (info.file_size == path.stat().st_size) if info else None,
            }
            if archive_key == "official_dataset" and rel in manifest_sha:
                row["manifest_sha256_ok"] = manifest_sha[rel] == sha
            rows.append(row)
    write_jsonl(config.PROCESSED / "files.jsonl", rows)
    return rows


# ------------------------------------------------------------------------------------------ PDF
_PAGE_LABEL = re.compile(r"^\s*-\s*(\d{1,3})\s*-\s*$")


HEADING_FONT = "OptimusPrinceps"
_KEEP_HYPHEN = {"post", "anti", "pre", "ex", "extra", "non", "socio", "nord", "sud", "centro", "italo", "storico", "bianco"}


def _join_lines(lines: list[str]) -> str:
    text = ""
    for ln in lines:
        if text.endswith("-") and ln[:1].islower():
            last = re.findall(r"([A-Za-zÀ-ÿ]+)-$", text)
            if last and last[0].lower() in _KEEP_HYPHEN:
                text += ln                  # real compound broken at its hyphen ("post-" + "sisma")
            else:
                text = text[:-1] + ln       # typographic hyphenation ("qua-" + "le")
        else:
            text += (" " if text else "") + ln
    return clean_text(text)


def _block_segments(block: dict) -> list[dict]:
    """Split a PyMuPDF text block into segments wherever the typeface switches heading <-> body."""
    segs: list[dict] = []
    for line in block.get("lines", []):
        txt = "".join(span["text"] for span in line.get("spans", [])).strip()
        if not txt:
            continue
        fonts = {}
        for span in line.get("spans", []):
            key = (span["font"], round(span["size"], 1))
            fonts[key] = fonts.get(key, 0) + len(span["text"])
        font, size = max(fonts, key=fonts.get)
        heading = HEADING_FONT in font
        if segs and segs[-1]["heading"] == heading:
            segs[-1]["lines"].append(txt)
            segs[-1]["fonts"][(font, size)] = segs[-1]["fonts"].get((font, size), 0) + len(txt)
        else:
            segs.append({"heading": heading, "lines": [txt], "fonts": {(font, size): len(txt)}, "bbox": list(line["bbox"])})
        segs[-1]["bbox"][3] = line["bbox"][3]
    for sg in segs:
        sg["font"], sg["size"] = max(sg["fonts"], key=sg["fonts"].get)
        sg["text"] = _join_lines(sg["lines"])
        del sg["fonts"]
    return [sg for sg in segs if sg["text"]]


def extract_pdf(file: dict) -> dict:
    path = config.ROOT / file["path"]
    doc = pymupdf.open(path)
    first_w = doc[0].rect.width
    out = {"metadata": {k: v for k, v in (doc.metadata or {}).items() if v}, "page_count": doc.page_count, "pages": []}
    media_dir = config.MEDIA / "pages" / file["file_id"]
    media_dir.mkdir(parents=True, exist_ok=True)
    for pno, page in enumerate(doc, 1):
        W, H = page.rect.width, page.rect.height
        spread = W > first_w * 1.5
        blocks, labels = [], {}
        for b in page.get_text("dict")["blocks"]:
            if b.get("type") != 0:
                continue
            x0, y0, x1, y1 = b["bbox"]
            side = ("left" if (x0 + x1) / 2 < W / 2 else "right") if spread else "single"
            kept_lines = []
            for line in b.get("lines", []):
                txt = "".join(s["text"] for s in line["spans"]).strip()
                m = _PAGE_LABEL.match(txt)
                if m:
                    lx = (line["bbox"][0] + line["bbox"][2]) / 2
                    lside = ("left" if lx < W / 2 else "right") if spread else "single"
                    labels[lside] = int(m.group(1))
                else:
                    kept_lines.append(line)
            for sg in _block_segments(dict(b, lines=kept_lines)):
                blocks.append({"side": side, "bbox": [round(x0, 1), round(sg["bbox"][1], 1), round(x1, 1), round(sg["bbox"][3], 1)],
                               "text": sg["text"], "lines": sg["lines"], "font": sg["font"], "size": sg["size"], "heading": sg["heading"]})
        order = {"left": 0, "single": 0, "right": 1}
        blocks.sort(key=lambda bl: (order[bl["side"]], round(bl["bbox"][1] / 4), bl["bbox"][0]))
        # printed page numbers: read from the "- n -" labels, else inferred from the spread position
        printed = {}
        if spread:
            inferred = {"left": 2 * pno - 2, "right": 2 * pno - 1}
            for s in ("left", "right"):
                printed[s] = {"number": labels.get(s, inferred[s]), "basis": "label" if s in labels else "inferred_from_spread"}
        else:
            printed["single"] = {"number": labels.get("single"), "basis": "label" if "single" in labels else "unnumbered"}
        words = [[round(w[0], 1), round(w[1], 1), round(w[2], 1), round(w[3], 1), w[4]] for w in page.get_text("words")]
        pix = page.get_pixmap(dpi=110)
        preview = media_dir / f"p{pno:03d}.jpg"
        if not preview.exists():
            pix.pil_save(preview, format="JPEG", quality=82)
        entry = {"pdf_page": pno, "width": round(W, 1), "height": round(H, 1), "spread": spread, "printed": printed,
                 "blocks": blocks, "words": words, "image_count": len(page.get_images()),
                 "preview": preview.relative_to(config.ROOT).as_posix(), "ocr": {}}
        # OCR any half-page whose text layer is (almost) empty: adverts, photo pages, the route map
        for side in (("left", "right") if spread else ("single",)):
            chars = sum(len(bl["text"]) for bl in blocks if bl["side"] == side)
            if chars < 80 and entry["image_count"] > 0:
                hi = media_dir / f"p{pno:03d}_ocr.png"
                if not hi.exists():
                    page.get_pixmap(dpi=200).save(hi)
                crop = {"left": (0, 0, 0.5, 1), "right": (0.5, 0, 1, 1), "single": None}[side]
                res = ocr_image(hi, cache_key=f"{file['sha256']}_p{pno}", crop=crop)
                if res["lines"]:
                    entry["ocr"][side] = {"engine": res["engine"], "mean_conf": res["mean_conf"],
                                          "lines": [{"text": l["text"], "conf": l["conf"]} for l in res["lines"]]}
        out["pages"].append(entry)
    return out


# ----------------------------------------------------------------------------------------- DOCX
def _docx_core(path: Path) -> dict:
    core = {}
    with zipfile.ZipFile(path) as zf:
        if "docProps/core.xml" in zf.namelist():
            xml = zf.read("docProps/core.xml").decode("utf-8", "ignore")
            for tag in ("title", "subject", "creator", "lastModifiedBy", "created", "modified", "description", "revision"):
                m = re.search(rf"<[a-z]+:{tag}[^>]*>(.*?)</[a-z]+:{tag}>", xml, flags=re.S)
                if m and m.group(1).strip():
                    core[tag] = m.group(1).strip()
    return core


def extract_docx(file: dict) -> dict:
    import docx
    path = config.ROOT / file["path"]
    d = docx.Document(str(path))
    media_dir = config.MEDIA / "docx" / file["file_id"]
    items, n_img = [], 0
    for idx, para in enumerate(d.paragraphs):
        blips = para._p.xpath(".//a:blip/@r:embed")
        for rid in blips:
            part = d.part.related_parts.get(rid)
            if part is None:
                continue
            n_img += 1
            media_dir.mkdir(parents=True, exist_ok=True)
            ext = Path(part.partname).suffix or ".jpg"
            img_path = media_dir / f"image{n_img}{ext}"
            img_path.write_bytes(part.blob)
            items.append({"type": "image", "paragraph_index": idx, "image_no": n_img, "embedded_name": Path(part.partname).name,
                          "path": img_path.relative_to(config.ROOT).as_posix(), "sha256": sha256_file(img_path),
                          "bytes": len(part.blob)})
        text = clean_text(para.text)
        if text:
            items.append({"type": "paragraph", "paragraph_index": idx, "style": para.style.name if para.style else None,
                          "bold": bool(para.runs) and all(r.bold for r in para.runs if r.text.strip()), "text": text})
    return {"core_properties": _docx_core(path), "items": items}


# ----------------------------------------------------------------------------------------- PPTX
def extract_pptx(file: dict) -> dict:
    from pptx import Presentation
    path = config.ROOT / file["path"]
    prs = Presentation(str(path))
    slides = []
    for i, slide in enumerate(prs.slides, 1):
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                t = clean_text("\n".join(p.text for p in shape.text_frame.paragraphs if p.text.strip()))
                if t:
                    texts.append(t)
        notes = clean_text(slide.notes_slide.notes_text_frame.text) if slide.has_notes_slide else ""
        slides.append({"slide": i, "texts": texts, "notes": notes})
    cp = prs.core_properties
    core = {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in {
        "title": cp.title, "subject": cp.subject, "creator": cp.author, "lastModifiedBy": cp.last_modified_by,
        "created": cp.created, "modified": cp.modified}.items() if v}
    return {"core_properties": core, "slides": slides}


# --------------------------------------------------------------------------------------- images
def _gps_decimal(gps: dict) -> dict | None:
    try:
        def dec(vals, ref):
            d, m, s = [float(v) for v in vals]
            val = d + m / 60 + s / 3600
            return -val if ref in ("S", "W") else val
        return {"lat": round(dec(gps[2], gps[1]), 6), "lon": round(dec(gps[4], gps[3]), 6)}
    except Exception:
        return None


def extract_image(path: Path, file_id: str, do_ocr: bool = True) -> dict:
    im = Image.open(path)
    exif = im.getexif()
    ifd = exif.get_ifd(0x8769)
    gps = exif.get_ifd(0x8825)

    def s(v):
        return str(v).replace("\x00", "").strip() or None if v is not None else None

    iptc = {}
    try:
        raw = IptcImagePlugin.getiptcinfo(im) or {}
        for key, name in {(2, 80): "byline", (2, 116): "copyright", (2, 120): "caption", (2, 5): "object_name",
                          (2, 55): "date_created", (2, 25): "keywords"}.items():
            if key in raw:
                val = raw[key]
                val = val[0] if isinstance(val, list) else val
                iptc[name] = val.decode("utf-8", "ignore").strip() if isinstance(val, bytes) else str(val)
    except Exception:
        pass
    meta = {
        "width": im.size[0], "height": im.size[1], "format": im.format,
        "exif_datetime_original": s(ifd.get(36867)), "exif_datetime_modified": s(exif.get(306)),
        "exif_artist": s(exif.get(315)), "exif_copyright": s(exif.get(33432)), "exif_description": s(exif.get(270)),
        "camera_make": s(exif.get(271)), "camera_model": s(exif.get(272)), "software": s(exif.get(305)),
        "gps": _gps_decimal(gps) if gps else None, "iptc": {k: v for k, v in iptc.items() if v},
    }
    media_dir = config.MEDIA / "previews"
    media_dir.mkdir(parents=True, exist_ok=True)
    preview, thumb = media_dir / f"{file_id}.jpg", media_dir / f"{file_id}_thumb.jpg"
    if not (preview.exists() and thumb.exists()):
        rgb = ImageOps.exif_transpose(im).convert("RGB")
        p = rgb.copy(); p.thumbnail((1400, 1400)); p.save(preview, "JPEG", quality=85)
        t = rgb.copy(); t.thumbnail((420, 420)); t.save(thumb, "JPEG", quality=80)
    out = {"image_metadata": meta, "preview": preview.relative_to(config.ROOT).as_posix(),
           "thumb": thumb.relative_to(config.ROOT).as_posix()}
    if do_ocr:
        res = ocr_image(path)
        out["ocr"] = {"engine": res["engine"], "mean_conf": res["mean_conf"],
                      "lines": [{"text": l["text"], "conf": l["conf"]} for l in res["lines"]]}
    return out


# ---------------------------------------------------------------------------------------- video
def extract_video(file: dict, frame_every_s: int = 10) -> dict:
    path = config.ROOT / file["path"]
    probe = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                           capture_output=True, text=True, check=False)
    info = json.loads(probe.stdout or "{}")
    fmt = info.get("format", {})
    out = {"container": {"duration_s": float(fmt.get("duration", 0) or 0), "bit_rate": fmt.get("bit_rate"),
                         "format_name": fmt.get("format_name"), "tags": fmt.get("tags", {})},
           "streams": [{k: st.get(k) for k in ("codec_type", "codec_name", "width", "height", "r_frame_rate", "channels", "sample_rate") if st.get(k)}
                       for st in info.get("streams", []) if st.get("codec_type") in ("video", "audio")],
           "frames": [], "transcript": None}
    frames_dir = config.MEDIA / "video" / file["file_id"]
    frames_dir.mkdir(parents=True, exist_ok=True)
    if not list(frames_dir.glob("frame_*.jpg")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vf", f"fps=1/{frame_every_s},scale=1280:-2",
                        "-q:v", "4", str(frames_dir / "frame_%03d.jpg")], check=False)
    for i, fr in enumerate(sorted(frames_dir.glob("frame_*.jpg"))):
        res = ocr_image(fr)
        out["frames"].append({"timecode_s": i * frame_every_s, "path": fr.relative_to(config.ROOT).as_posix(),
                              "ocr": {"engine": res["engine"], "mean_conf": res["mean_conf"],
                                      "lines": [{"text": l["text"], "conf": l["conf"]} for l in res["lines"]]}})
    # speech-to-text (optional). A machine transcript is weak evidence and is labelled as such.
    tcache = frames_dir / "transcript.json"
    if tcache.exists():
        out["transcript"] = read_json(tcache)
    else:
        try:
            from faster_whisper import WhisperModel
            wav = frames_dir / "audio.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=False)
            import wave
            import numpy as np
            with wave.open(str(wav), "rb") as wf:   # decode ourselves: avoids PyAV version issues
                audio = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
            model = WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8")
            segments, winfo = model.transcribe(audio, vad_filter=True, beam_size=5)
            segs = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                     "avg_logprob": round(s.avg_logprob, 3), "no_speech_prob": round(s.no_speech_prob, 3)} for s in segments]
            out["transcript"] = {"engine": f"faster-whisper/{config.WHISPER_MODEL}", "language": winfo.language,
                                 "language_probability": round(winfo.language_probability, 3), "segments": segs}
            wav.unlink(missing_ok=True)
            write_json(tcache, out["transcript"])
        except Exception as exc:
            out["transcript"] = {"engine": None, "error": str(exc), "segments": []}
    return out


# ------------------------------------------------------------------------------------------ run
def run(verbose: bool = True) -> list[dict]:
    files = build_inventory()
    EXTRACTED.mkdir(parents=True, exist_ok=True)
    for f in files:
        target = EXTRACTED / f"{f['file_id']}.json"
        if target.exists() or f["archive_key"] == "approved_web":   # web sources: declared page ranges, read by websources.py
            continue
        path = config.ROOT / f["path"]
        if f["kind"] == "pdf":
            data = extract_pdf(f)
        elif f["kind"] == "docx":
            data = extract_docx(f)
            for item in data["items"]:
                if item["type"] == "image":
                    item.update(extract_image(config.ROOT / item["path"], "F-" + item["sha256"][:12]))
        elif f["kind"] == "pptx":
            data = extract_pptx(f)
        elif f["kind"] == "image":
            data = extract_image(path, f["file_id"])
        elif f["kind"] == "video":
            data = extract_video(f)
        else:
            continue  # structured JSON / markdown are read directly by later stages
        data["file_id"], data["kind"] = f["file_id"], f["kind"]
        write_json(target, data)
        if verbose:
            print(f"  extracted {f['kind']:6s} {f['filename']}")
    return files


if __name__ == "__main__":
    rows = run()
    print(f"{len(rows)} files inventoried")
