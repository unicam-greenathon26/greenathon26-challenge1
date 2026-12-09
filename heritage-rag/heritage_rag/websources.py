"""Approved web sources: official and scientific pages/PDFs added on the team's instruction.

The originals are kept unmodified in data/raw/approved_web/. What is taken from each one (which
pages, where the article text starts and stops) is declared in data/curated/approved_web_sources.json,
so the selection is reviewable and the extraction is deterministic. Text is never rewritten:
paragraphs are copied from the page, or from the PDF text layer with typographic line breaks removed.

Debug:  python -m heritage_rag.websources SOURCE_ID      (prints the blocks found and what is kept)
"""
from __future__ import annotations
import re
import sys
from collections import Counter
from html.parser import HTMLParser

import pymupdf

from . import config
from .util import clean_text, read_json, read_jsonl

SPEC_FILE = config.CURATED / "approved_web_sources.json"
ARCHIVE_KEY = "approved_web"
_SKIP = {"script", "style", "noscript", "svg", "nav", "header", "footer", "form", "aside", "button", "select", "iframe"}
_BLOCK = {"p", "div", "li", "ul", "ol", "tr", "td", "th", "table", "section", "article", "blockquote", "br", "main", "figure", "figcaption",
          "h1", "h2", "h3", "h4", "h5", "h6", "dd", "dt", "dl", "hr"}
_HEAD = {"h1", "h2", "h3", "h4", "h5", "h6"}
_TERMINAL = re.compile(r"[.!?:;»”\")\]]\s*\d{0,3}\s*$")     # a footnote number may follow the final full stop


def specs() -> list[dict]:
    return (read_json(SPEC_FILE, {}) or {}).get("sources", [])


# ------------------------------------------------------------------------------------------ HTML
class _Blocks(HTMLParser):
    """Flatten an HTML page into text blocks in reading order, dropping navigation and scripts."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks: list[dict] = []
        self._buf: list[str] = []
        self._skip = 0
        self._head = 0

    def _flush(self, heading: bool = False):
        text = clean_text(re.sub(r"\s+", " ", "".join(self._buf)))
        self._buf = []
        if text:
            self.blocks.append({"text": text, "heading": heading})

    def handle_starttag(self, tag, attrs):
        if tag in _SKIP:
            self._skip += 1
        if tag in _BLOCK:
            self._flush(bool(self._head))
        if tag in _HEAD:
            self._head += 1

    def handle_endtag(self, tag):
        if tag in _HEAD:
            self._flush(True)
            self._head = max(0, self._head - 1)
        elif tag in _BLOCK:
            self._flush(bool(self._head))
        if tag in _SKIP and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self._buf.append(data)


def html_blocks(path) -> list[dict]:
    p = _Blocks()
    p.feed(path.read_bytes().decode("utf-8", "replace"))
    p._flush()
    return p.blocks


def select_html(blocks: list[dict], spec: dict) -> list[dict]:
    """Apply the declared start/stop/drop/keep rules. Returns paragraphs with their section heading."""
    start = re.compile(spec["start"]) if spec.get("start") else None
    stop = re.compile(spec["stop"]) if spec.get("stop") else None
    drop = re.compile(spec["drop"]) if spec.get("drop") else None
    keep = re.compile(spec["keep"]) if spec.get("keep") else None
    min_chars = spec.get("min_chars", 60)
    out, on, section, n = [], start is None, "", 0
    for blk in blocks:
        t = blk["text"]
        if not on:
            if start.search(t):
                on = True
            else:
                continue
        if stop and stop.search(t) and (out or not (start and start.search(t))):
            break
        if drop and drop.search(t):
            continue
        if blk["heading"] or (len(t) < min_chars and not t.rstrip().endswith((".", "!", "?", "»", "”"))):
            if (blk["heading"] or spec.get("short_as_section")) and 4 <= len(t) <= 120:
                section = t
            continue
        n += 1
        if keep and not keep.search(t):
            continue
        out.append({"text": t, "section": section, "paragraph": n})
    return out


def html_fields(blocks: list[dict], names: list[str]) -> list[tuple[str, str]]:
    """Label/value pairs of a record page: a heading from `names` followed by its value block."""
    out = []
    for i, blk in enumerate(blocks[:-1]):
        if blk["heading"] and blk["text"] in names and not blocks[i + 1]["heading"]:
            out.append((blk["text"], blocks[i + 1]["text"]))
    return out


# ------------------------------------------------------------------------------------------- PDF
def _join_lines(lines: list[str]) -> str:
    text = ""
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        if re.search(r"[A-Za-zÀ-ÿ]{2}[-­]$", text) and ln[:1].islower():
            text = text[:-1] + ln                     # typographic hyphenation at a line end
        else:
            text += (" " if text else "") + ln
    return clean_text(text)


def pdf_paragraphs(path, seg: dict, printed_offset: int | None) -> list[dict]:
    """Body paragraphs (and numbered footnotes) of a page range, merged across line and page breaks."""
    doc = pymupdf.open(path)
    a, b = seg["pages"]
    drop = re.compile(seg["drop"]) if seg.get("drop") else None
    stop = re.compile(seg["stop"]) if seg.get("stop") else None
    start = re.compile(seg["start"]) if seg.get("start") else None
    raw, sizes, printed_no = [], Counter(), {}
    for pno in range(a, b + 1):
        height = doc[pno - 1].rect.height
        for blk in doc[pno - 1].get_text("dict")["blocks"]:
            lines, fonts = [], Counter()
            for line in blk.get("lines", []):
                txt = "".join(s["text"] for s in line["spans"])
                if txt.strip():
                    lines.append(txt)
                    for s in line["spans"]:
                        fonts[round(s["size"], 1)] += len(s["text"].strip())
            if not lines:
                continue
            size = max(fonts, key=fonts.get)
            text = _join_lines(lines)
            if re.fullmatch(r"[-–—\s]*\d{1,4}[-–—\s]*", text or ""):
                if blk["bbox"][1] < height * 0.13 or blk["bbox"][3] > height * 0.87:
                    printed_no.setdefault(pno, int(re.sub(r"\D", "", text)))   # the folio printed on the page
                continue
            if not text or (drop and drop.search(text)):
                continue                               # declared running heads
            raw.append({"text": text, "size": size, "page": pno})
            sizes[size] += len(text)
    if not raw:
        return []
    if printed_offset is None and printed_no:          # pages without a folio (chapter openings) take the neighbours' offset
        printed_offset = Counter(v - k for k, v in printed_no.items()).most_common(1)[0][0]
    def printed(p):
        return printed_no.get(p, p + printed_offset if printed_offset is not None else None)
    body = seg.get("body_size") or max(sizes, key=sizes.get)
    tol = seg.get("size_tolerance", 0.8)
    out, on = [], start is None
    for r in raw:
        if not on:
            if start.search(r["text"]):
                on = True
            else:
                continue
        if stop and stop.search(r["text"]):
            break
        is_note = r["size"] < body - tol
        short_head = (len(r["text"]) < 70 and not _TERMINAL.search(r["text"]) and not is_note and r["text"][:1].isupper()
                      and seg.get("short_lines_are_headings", True))
        is_head = not seg.get("no_headings") and (r["size"] > body + tol or short_head)
        kind = "note" if is_note else "heading" if is_head else "body"
        if kind == "note" and not seg.get("keep_footnotes", True):
            continue
        if kind == "note" and not re.match(r"\(?\d{1,3}\)?[\s.]", r["text"]) and not (out and out[-1]["kind"] == "note"):
            continue                                   # tail of a footnote begun on a page outside the range: its subject is unknown
        prev = out[-1] if out else None
        same = prev and prev["kind"] == kind and kind != "heading"
        cont = same and not _TERMINAL.search(prev["text"]) and not (kind == "note" and re.match(r"\(?\d{1,3}\)?[\s.]", r["text"]))
        if cont or (kind == "body" and prev and prev["kind"] == "body" and r["text"][:1].islower()):
            joined = _join_lines([prev["text"], r["text"]])
            prev["text"], prev["pages"] = joined, sorted(set(prev["pages"]) | {r["page"]})
        elif kind == "body" and prev and prev["kind"] != "body":
            # body text resumes after a heading or footnotes: continue the last open body paragraph if it was cut mid-sentence
            last_body = next((o for o in reversed(out) if o["kind"] == "body"), None)
            if last_body and not _TERMINAL.search(last_body["text"]) and r["text"][:1].islower():
                last_body["text"] = _join_lines([last_body["text"], r["text"]])
                last_body["pages"] = sorted(set(last_body["pages"]) | {r["page"]})
            else:
                out.append({"text": r["text"], "kind": kind, "pages": [r["page"]]})
        else:
            out.append({"text": r["text"], "kind": kind, "pages": [r["page"]]})
    keep = re.compile(seg["keep"]) if seg.get("keep") else None
    section, res = seg.get("section", ""), []
    for o in out:
        if o["kind"] == "heading":
            section = o["text"]
            continue
        o["keep"] = seg["keep"] if keep and o["pages"][0] >= seg.get("keep_from_page", a) else None
        if o["keep"] and not keep.search(o["text"]):
            continue
        if len(o["text"]) < seg.get("min_chars", 40):
            continue
        if o["kind"] == "body" and ((o["pages"][0] == a and o["text"][:1].islower() and not start)
                                    or (o["pages"][-1] == b and not _TERMINAL.search(o["text"]) and not stop)):
            continue                                   # paragraph cut by the edge of the page range: never shown truncated
        o["section"] = section
        pr = [printed(p) for p in o["pages"]]
        o["printed"] = pr if all(x is not None for x in pr) else None
        res.append(o)
    return res


def _span(nums: list[int]) -> str:
    return str(nums[0]) if len(nums) == 1 else f"{nums[0]}–{nums[-1]}"


# ----------------------------------------------------------------------------------------- units
def web_units(b, files: list[dict], chunks) -> dict:
    """Create evidence units for every approved web source. `chunks` splits long paragraphs on sentence ends."""
    by_name = {f["filename"]: f for f in files if f["archive_key"] == ARCHIVE_KEY}
    stats = {}
    for spec in specs():
        sid, f = spec["source_id"], by_name.get(spec["file"])
        if not f or sid not in b.sources:
            continue
        path = config.ROOT / f["path"]
        base = list(spec.get("epistemic", []))
        common = {"file_id": f["file_id"], "time_scope": spec.get("time_scope"), "source_urls": [spec["url"]]}
        before = len(b.units)
        if spec["format"] == "html":
            for p in select_html(html_blocks(path), spec):
                for i, part in enumerate(chunks(p["text"])):
                    b.add(sid, part, "verbatim_text", {"paragraph": p["paragraph"], "part": i + 1, "section": p["section"]},
                          f"web page, paragraph {p['paragraph']}" + (f", section «{p['section']}»" if p["section"] else ""), kind="p",
                          context=spec["context"] + (" — " + p["section"] if p["section"] else ""), epistemic=base, lang=spec.get("lang"),
                          section=p["section"], **common)
            pairs = html_fields(html_blocks(path), spec.get("fields", []))
            if pairs:
                b.add(sid, "Record fields — " + "; ".join(f"{k}: {v}" for k, v in pairs) + ".", "structured_record_rendering",
                      {"record": "labelled fields of the web page"}, "web page, labelled record fields", kind="rec", context=spec["context"],
                      epistemic=base + ["record_fields"], lang=spec.get("lang"), **common)
        elif spec["format"] == "pdf":
            ocr_layer = spec.get("text_layer") == "ocr"
            for seg in spec["segments"]:
                for p in pdf_paragraphs(path, seg, spec.get("printed_offset")):
                    loc = {"pdf_pages": p["pages"], "printed_pages": p["printed"], "kind": p["kind"], "section": p["section"]}
                    where = f"PDF p. {_span(p['pages'])}" + (f", printed p. {_span(p['printed'])}" if p["printed"] else "") + \
                            (" (footnote)" if p["kind"] == "note" else "")
                    flags = base + (["footnote"] if p["kind"] == "note" else []) + list(seg.get("epistemic", []))
                    parts = chunks(p["text"])
                    if p.get("keep"):                  # filtered page ranges: only the passages that name the subject
                        parts = [c for c in parts if re.search(p["keep"], c)]
                    for i, part in enumerate(parts):
                        b.add(sid, part, "ocr_text" if ocr_layer else "verbatim_text", dict(loc, part=i + 1), where,
                              kind="n" if p["kind"] == "note" else "p",
                              context=(seg.get("context") or spec["context"]) + (" — " + p["section"] if p["section"] else ""),
                              is_translation=seg.get("is_translation"),
                              epistemic=flags, lang=seg.get("lang") or spec.get("lang"), section=p["section"],
                              ocr={"engine": spec.get("text_layer_engine", "PDF text layer produced by OCR"), "mean_conf": None} if ocr_layer else None,
                              **common)
        elif spec["format"] == "crossref_json":
            m = read_json(path)["message"]
            authors = ", ".join(f"{a.get('given', '')} {a.get('family', '')}".strip() for a in m.get("author", []))
            year = (m.get("published", {}).get("date-parts") or [[None]])[0][0]
            text = (f"Bibliographic record: {authors}. “{m['title'][0]}”. {m['container-title'][0]}, volume {m.get('volume')}, "
                    f"published {year}. Publisher: {m.get('publisher')}. DOI {m['DOI']}. "
                    "Only this bibliographic record was retrieved; the article text is not in the archive, so its findings cannot be cited from here.")
            b.add(sid, text, "structured_record_rendering", {"record": f"Crossref works/{m['DOI']}"}, "Crossref bibliographic record for the DOI",
                  kind="bib", context=spec["context"], epistemic=base + ["bibliographic_record", "asset_not_acquired"], lang="en",
                  record={"volume": m.get("volume"), "pages": m.get("page"), "issn": m.get("ISSN"), "type": m.get("type")}, **common)
        for note in spec.get("curated_notes", []):
            b.add(sid, note["text"], "curated_paraphrase", {"record": f"approved_web_sources.json#{sid}/{note['id']}", "source_locator": note["locator"]},
                  f"{note['locator']} (curated note {note['id']}, checked against the page image)", kind="claim", context=spec["context"],
                  epistemic=["curated_note"] + list(note.get("epistemic", [])), lang="en", time_scope=note.get("time_scope"),
                  file_id=f["file_id"], source_urls=[spec["url"]], claim_id=f"{sid}-{note['id']}")
        stats[sid] = len(b.units) - before
    return stats


# ---------------------------------------------------------------------------------------- registry
def register(sources: dict, files: list[dict], ov: dict, file_ref) -> None:
    """Add the approved web sources to the source registry."""
    groups, classes = ov["independence_groups"], ov["evidence_class_by_group"]
    by_name = {f["filename"]: f for f in files if f["archive_key"] == ARCHIVE_KEY}
    for spec in specs():
        f = by_name.get(spec["file"])
        if not f:
            continue
        group = groups[spec["source_family"]]
        row = {k: spec.get(k) for k in ("source_id", "title", "authors", "authors_basis", "publisher", "source_family", "source_type", "url",
                                        "publication_date", "doi", "licence", "access", "notes", "languages")}
        row.update({
            "retrieved_on": spec.get("retrieved_on", "2026-12-02"), "independence_group": group,
            "evidence_class": classes.get(group, "unclassified"), "collection": config.COLLECTION_KNOWLEDGE,
            "provided_by": "Approved web source: link supplied by the team, checked and fetched on 2026-12-02",
            "admissibility": "official or scientific source approved by the team after verification (2026-12-02)",
            "original_in_corpus": spec["format"] != "crossref_json",
            "content_in_corpus": spec["content_in_corpus"],
            "local_files": [file_ref(f, spec.get("file_role", "original as fetched (unmodified)"))], "depends_on": [],
        })
        sources[spec["source_id"]] = {k: v for k, v in row.items() if v is not None}


if __name__ == "__main__":
    want = sys.argv[1] if len(sys.argv) > 1 else None
    files = {f["filename"]: f for f in read_jsonl(config.PROCESSED / "files.jsonl")}
    for spec in specs():
        if want and spec["source_id"] != want:
            continue
        path = config.RAW / "approved_web" / spec["file"]
        print("=" * 20, spec["source_id"], spec["format"])
        if spec["format"] == "html":
            blocks = html_blocks(path)
            if "--blocks" in sys.argv:
                for i, blk in enumerate(blocks):
                    print(f"  {i:3d} {'H' if blk['heading'] else ' '} {len(blk['text']):5d} | {blk['text'][:110]}")
            for p in select_html(blocks, spec):
                print(f"  ¶{p['paragraph']:<3d} [{p['section'][:30]}] {len(p['text']):5d} | {p['text'][:150]}")
        elif spec["format"] == "pdf":
            for seg in spec["segments"]:
                for p in pdf_paragraphs(path, seg, spec.get("printed_offset")):
                    print(f"  p{_span(p['pages']):<7s} {p['kind'][:4]} [{p['section'][:28]}] {len(p['text']):5d} | {p['text'][:140]}")
