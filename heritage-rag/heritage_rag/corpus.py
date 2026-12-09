"""Stage 3 - evidence units: the consolidated RAG corpus.

An evidence unit is one retrievable passage with everything needed to cite it: source, file,
locator (PDF page + printed page, paragraph, slide, record), language, how the text was obtained
(`representation`) and what kind of statement it is (`epistemic` flags).

Text is never rewritten. Where a unit is rendered from structured fields or a table, the
representation says so and the locator points at the exact record or table row.
"""
from __future__ import annotations
import re
from collections import defaultdict

from . import config, websources
from .util import clean_text, detect_lang, read_json, read_jsonl, split_sentences, write_json, write_jsonl

EXTRACTED = config.PROCESSED / "extracted"
K, H, AI = config.COLLECTION_KNOWLEDGE, config.COLLECTION_HACKATHON, config.COLLECTION_AI

# how much a representation can count as evidence
WEIGHT = {
    "verbatim_text": "full", "verbatim_text_reflowed": "full", "table_row_transcription": "full",
    "curated_paraphrase": "full", "structured_record_rendering": "full", "curated_asset_note": "full",
    "curated_place_record": "full", "curated_issue_note": "full", "authentic_caption": "full",
    "embedded_metadata": "full",
    "filename_caption": "weak",      # a file name is a terse label, not a documented caption
    "ocr_text": "weak",              # machine-read text; may contain misreadings
    "machine_transcript": "weak",
    "ai_description": "none",        # never evidence
    "hackathon_instruction": "none",
}

DISTRICTS = ["Sossanta", "Di Mezzo", "Muralto"]

# ----------------------------------------------------------------------------- epistemic flags
_RX = {
    "tradition_or_legend": re.compile(r"la tradizione (colloca|vuole|narra|dice)|secondo la tradizione|tradition (says|holds|places)|"
                                      r"as tradition|is a tradition|religious tradition|leggend|\blegend|si narra|crusader-import", re.I),
    "hypothetical_or_proposal": re.compile(r"hypothe|ipote[st]|design proposal|proposals? must|planned rather than built|should not be treated as built|"
                                           r"not an original measured|historical reconstruction from|conjectur|congettur|come poteva apparire|scenario attendibile", re.I),
    "hedged_attribution": re.compile(r"attribut|attribuit|\bperhaps\b|\bforse\b|probabil|presumibil|qualified, not|is qualified", re.I),
    "reenactment": re.compile(r"rievoca|re-?enact|corteo storico|figurant|costumi|in costume|historical procession|ricostruzione storica|popolani", re.I),
    "not_current_status": re.compile(r"not (a )?current|not independently verified current|cannot establish|no present-day|not current|"
                                     r"do not imply present|without update date|undated page|may be stale", re.I),
}
_ARCHAIC = re.compile(r"\b(et|de lo|de la|de li|li|lo populo|cittade|huomini|purarco|infino|soleano|seculo|messeri|madonne|"
                      r"terzeri|terzero|pallii|agone|guiderdone|accenduto|appenduta|pregheno|initio|antique|costumanze)\b", re.I)
_CENTURY_WORDS = re.compile(r"duecento|trecento|quattrocento|cinquecento|seicento|settecento|medioev|medieval|middle ages|rinasciment|"
                            r"renaissance|\b(xi{0,3}|xiv|xv|xvi{0,3})\s*(secolo|sec\.)|\b1[0-7]th[- ]century|\bsecol[oi]\b|\bcentur", re.I)
_YEAR = re.compile(r"(?<![\d.,/])(?<!\d )(1[0-9]{3}|20[0-9]{2})(?!\d)(?! \d{3}\b)")


def epistemic_flags(text: str, base: list[str] | None = None, italic: bool = False) -> list[str]:
    flags = list(base or [])
    for name, rx in _RX.items():
        if rx.search(text) and name not in flags:
            flags.append(name)
    years = [int(y) for y in _YEAR.findall(text)]
    if any(y < config.PREMODERN_BEFORE for y in years) or _CENTURY_WORDS.search(text):
        flags.append("mentions_premodern_past")
    if len(_ARCHAIC.findall(text)) >= (2 if italic else 6):
        flags.append("archaizing_text_undated")
    return list(dict.fromkeys(flags))


# ------------------------------------------------------------------------------------- helpers
class Builder:
    def __init__(self, sources: dict[str, dict]):
        self.sources, self.units, self._n = sources, [], defaultdict(int)

    def add(self, source_id: str, text: str, representation: str, locator: dict, locator_text: str, *, kind: str = "u",
            collection: str | None = None, context: str = "", epistemic: list[str] | None = None, lang: str | None = None,
            italic: bool = False, **extra) -> dict | None:
        text = clean_text(text)
        if not text:
            return None
        src = self.sources[source_id]
        self._n[(source_id, kind)] += 1
        unit = {
            "unit_id": f"{source_id}:{kind}:{self._n[(source_id, kind)]:03d}",
            "source_id": source_id,
            "source_ids": extra.pop("source_ids", [source_id]),
            "collection": collection or src["collection"],
            "text": text,
            "lang": lang or detect_lang(text),
            "context": context,
            "locator": locator,
            "locator_text": locator_text,
            "representation": representation,
            "evidence_weight": WEIGHT[representation],
            "epistemic": epistemic_flags(text, epistemic, italic),
        }
        unit.update({k: v for k, v in extra.items() if v not in (None, "", [])})
        self.units.append(unit)
        return unit


def _chunks(text: str, limit: int = 950) -> list[str]:
    """Split a long paragraph on sentence boundaries; short paragraphs stay whole."""
    if len(text) <= limit:
        return [text]
    out, cur = [], ""
    for s in split_sentences(text):
        if cur and len(cur) + len(s) + 1 > limit:
            out.append(cur)
            cur = s
        else:
            cur = (cur + " " + s).strip()
    if cur:
        out.append(cur)
    return out


def _rows(words: list, tol: float = 4.0) -> list[list]:
    rows: list[list] = []
    for w in sorted(words, key=lambda w: (w[1], w[0])):
        if rows and abs(rows[-1][0][1] - w[1]) <= tol:
            rows[-1].append(w)
        else:
            rows.append([w])
    return [sorted(r, key=lambda w: w[0]) for r in rows]


def _join(words: list) -> str:
    return " ".join(w[4] for w in words).strip()


# ------------------------------------------------------------------- booklet (A01) table parsers
def parse_booklet_tables(pages: list[dict]) -> dict:
    """Transcribe the booklet's result tables and rosters from word coordinates (no OCR involved)."""
    out = {"corsa_results": [], "santa_camilla_results": [], "archers_results": [], "rosters": []}
    for pg in pages:
        text = " ".join(b["text"] for b in pg["blocks"])
        pno, half = pg["pdf_page"], pg["width"] / 2
        rows = _rows(pg["words"])
        # --- Corsa alla Spada roll of honour: year | winner | sword district | palio district
        if "Vincitore" in text and "Spada" in text and "Palio" in text and "Albo" in text and "Arcieri" not in text:
            for r in rows:
                for side, x0 in (("left", 0.0), ("right", half)):
                    ws = [w for w in r if x0 <= w[0] < x0 + half]
                    if not ws or not re.fullmatch(r"(19|20)\d\d", ws[0][4]):
                        continue
                    year = int(ws[0][4])
                    name = _join([w for w in ws[1:] if w[0] - x0 < 205])
                    spada = _join([w for w in ws[1:] if 205 <= w[0] - x0 < 310])
                    palio = _join([w for w in ws[1:] if w[0] - x0 >= 310])
                    out["corsa_results"].append({"year": year, "sword_winner": None if name in ("-", "") else name,
                                                 "sword_district": None if spada in ("-", "") else spada,
                                                 "palio_district": None if palio in ("-", "") else palio,
                                                 "pdf_page": pno, "side": side, "printed_page": pg["printed"][side]["number"],
                                                 "row_text": _join(ws)})
        # --- rosters: three columns under the district headings
        m = re.search(r"(La Corsa alla Spada - Gli Atleti del 2026|Palio di Santa Camilla - Le Atlete del 2026)", text)
        if m:
            head = next((r for r in rows if _join(r).replace(" ", "") == "SossantaDiMezzoMuralto"), None)
            if head:
                y0 = head[0][1]
                stop = next((r[0][1] for r in rows if r[0][1] > y0 and re.search(r"Albo|^- \d+ -$", _join(r))), 1e9)
                cols = {"Sossanta": [], "Di Mezzo": [], "Muralto": []}
                for r in rows:
                    if not (y0 < r[0][1] < stop):
                        continue
                    for district, lo, hi in (("Sossanta", half, half + 135), ("Di Mezzo", half + 135, half + 275), ("Muralto", half + 275, 1e9)):
                        name = _join([w for w in r if lo <= w[0] < hi])
                        if name and not re.fullmatch(r"-|\d+", name):
                            cols[district].append(name)
                event = "Corsa alla Spada" if "Atleti" in m.group(1) else "Palio di Santa Camilla (staffetta rosa)"
                for district, names in cols.items():
                    out["rosters"].append({"event": event, "year": 2026, "district": district, "names": names, "heading": m.group(1),
                                           "pdf_page": pno, "side": "right", "printed_page": pg["printed"]["right"]["number"]})
        # --- women's relay roll of honour: (year, district) pairs
        if "Palio di Santa Camilla - Albo" in text:
            y_head = next(r[0][1] for r in rows if "Albo" in _join(r) and "Camilla" in _join(r))
            for r in rows:
                if r[0][1] <= y_head:
                    continue
                idx = [i for i, w in enumerate(r) if re.fullmatch(r"20\d\d", w[4])]
                for a, i in enumerate(idx):
                    j = idx[a + 1] if a + 1 < len(idx) else len(r)
                    val = _join(r[i + 1:j])
                    out["santa_camilla_results"].append({"year": int(r[i][4]), "district": None if val in ("-", "") else val,
                                                         "pdf_page": pno, "side": "right", "printed_page": pg["printed"]["right"]["number"],
                                                         "row_text": _join(r[i:j])})
        # --- archers' palio roll of honour: year | palio | winner (district)
        if "Palio degli Arcieri" in text:
            for r in rows:
                ws = [w for w in r if w[0] >= half]
                if not ws or not re.fullmatch(r"20\d\d", ws[0][4]):
                    continue
                palio = _join([w for w in ws[1:] if w[0] - half < 170])
                winner = _join([w for w in ws[1:] if w[0] - half >= 170])
                out["archers_results"].append({"year": int(ws[0][4]), "palio": None if palio in ("-", "") else palio,
                                               "winner": None if winner in ("-", "") else winner, "pdf_page": pno, "side": "right",
                                               "printed_page": pg["printed"]["right"]["number"], "row_text": _join(ws)})
    for key in ("corsa_results", "santa_camilla_results", "archers_results"):
        out[key].sort(key=lambda r: r["year"])
    return out


# ----------------------------------------------------------------------------- booklet (A01) text
_DAY = re.compile(r"^(luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)\s+\d{1,2}\s+(maggio|giugno)\s+2026$", re.I)
_TIME = re.compile(r"^(ore|dalle|alle)\s+\d{1,2}[.:]\d{2}$", re.I)
_ROLE = re.compile(r"Presidente|Sindaco|Cerimoniere|Direttrice|Direttore|Responsabile", re.I)
_NAME = re.compile(r"[A-ZÀ-Ý][a-zà-ÿ]+(?: [A-ZÀ-Ý][a-zà-ÿ’']+){1,2}")
RUNNING_TITLES = {"Corsa alla Spada", "e Palio", "Corsa alla Spada e Palio", "Programma XLV Edizione", "XLV edizione", "Citta’ di Camerino"}
SECTION_FALLBACK = {2: "Frontespizio, contributi, patrocini e collaborazioni", 20: "Programma XLV Edizione — introduzione",
                    26: "Prima e Dopo la Corsa", 74: "Colophon, crediti e contatti", 75: "Quarta di copertina: mappa del percorso 2026"}
BASE_FLAGS = {"festival_association_narrative", "district_description", "credits_colophon", "modern_event"}
_AD_HINT = re.compile(r"\b(srl|s\.r\.l|snc|s\.n\.c|tel\.?|cell\.?|www\.|@|via |viale |costruzioni|impresa|farmacia|pizzeria|bar\b)", re.I)


def _loc(pg: dict, side: str) -> tuple[dict, str]:
    pr = pg["printed"].get(side, {})
    loc = {"pdf_page": pg["pdf_page"], "side": side, "printed_page": pr.get("number"), "printed_page_basis": pr.get("basis")}
    txt = f"PDF p. {pg['pdf_page']}" + (f" ({side} half of spread)" if side != "single" else "")
    txt += f", printed p. {pr['number']}" if pr.get("number") else ", unnumbered page"
    return loc, txt


def booklet_units(b: Builder, file: dict, ex: dict) -> dict:
    sid = "A01"
    tables = parse_booklet_tables(ex["pages"])
    table_halves = {(r["pdf_page"], r["side"]) for key in tables for r in tables[key]}
    section, section_hint, last_unit = "", "", None
    day, day_lines, day_loc = None, [], None

    def flush_day():
        nonlocal day, day_lines, day_loc
        if day and day_lines:
            events, cur = [], []
            for ln in day_lines:
                if _TIME.match(ln) and cur:
                    events.append(cur); cur = []
                cur.append(ln)
            if cur:
                events.append(cur)
            text = day + " — " + " | ".join((e[0] + ": " + "; ".join(e[1:])) if _TIME.match(e[0]) else "; ".join(e) for e in events)
            for part in _chunks(text, 1100):
                b.add(sid, part, "verbatim_text_reflowed", day_loc[0], day_loc[1], kind="prog", context=f"Programma XLV edizione 2026 — {day}",
                      epistemic=["modern_event", "programme_schedule"], lang="it", section="Programma XLV Edizione", file_id=file["file_id"],
                      time_scope="2026 edition", event_date_text=day)
        day, day_lines, day_loc = None, [], None

    for pg in ex["pages"]:
        pno = pg["pdf_page"]
        sides = ("left", "right") if pg["spread"] else ("single",)
        if pno in SECTION_FALLBACK:
            section, last_unit = "", None
        for side in sides:
            loc, loc_txt = _loc(pg, side)
            blocks = [bl for bl in pg["blocks"] if bl["side"] == side]
            # OCR of image-only halves (adverts, photo pages, map labels)
            ocr = pg["ocr"].get(side)
            if ocr:
                lines = [l["text"] for l in ocr["lines"] if not re.fullmatch(r"-\s*\d+\s*-", l["text"]) and len(re.sub(r"[^A-Za-zÀ-ÿ]", "", l["text"])) >= 3]
                joined = " | ".join(lines)
                if lines and len(re.sub(r"[^A-Za-zÀ-ÿ]", "", joined)) >= 12:
                    is_ad = not re.search(r"San Venanzio|EDIZIONE|Foto di|Percorso|Taverna Di Mezzo", joined)
                    b.add(sid, joined, "ocr_text", loc, loc_txt + " (OCR of page image)", kind="ocr",
                          context="Sponsor advertisement in the booklet" if is_ad else "Text read by OCR from a booklet page image",
                          epistemic=["advertising"] if is_ad else ["modern_event"], lang="it", file_id=file["file_id"],
                          ocr={"engine": ocr["engine"], "mean_conf": ocr["mean_conf"]}, time_scope="2026 edition",
                          media={"preview": pg["preview"]})
            if (pno, side) in table_halves:
                continue  # table pages are transcribed row by row below
            is_programme = pno >= 20 and any(_DAY.match(bl["text"]) or _TIME.match(bl["lines"][0]) for bl in blocks)
            for bl in blocks:
                text, font = bl["text"], bl["font"]
                if bl["heading"] and len(text) < 120:
                    if text in RUNNING_TITLES:
                        section_hint = text
                        continue
                    flush_day()
                    section, last_unit = text, None
                    continue
                if _DAY.match(text):
                    flush_day()
                    day, day_loc = text, (loc, loc_txt)
                    continue
                if day and (is_programme or _TIME.match(bl["lines"][0])):
                    if _TIME.match(bl["lines"][0]):
                        day_lines.append(bl["lines"][0])
                        day_lines.append(" · ".join(bl["lines"][1:]))
                    else:
                        day_lines.append(" · ".join(bl["lines"]))
                    continue
                if len(text) < 2:
                    continue
                # signature: "Name Surname" + role line closes an article and names its author
                m = _ROLE.search(text)
                name = role = None
                if m and len(text) < 110 and _NAME.fullmatch(text[:m.start()].strip()):
                    name, role = text[:m.start()].strip(), text[m.start():].strip()
                elif m and m.start() == 0 and len(text) < 110 and last_unit is not None and _NAME.fullmatch(last_unit["text"]):
                    name, role = last_unit["text"], text
                    b.units.remove(last_unit)
                if name:
                    for u in b.units:
                        if u["source_id"] == sid and u.get("section") == section and "section_author" not in u:
                            u["section_author"], u["section_author_role"] = name, role
                            u["section_author_basis"] = f"signature line at the end of the article ({loc_txt})"
                    last_unit = None
                    continue
                italic = "-It" in font
                sec = section or SECTION_FALLBACK.get(pno, "")
                # a paragraph broken by a column/page break or wrapped around a picture
                open_prev = last_unit is not None and not last_unit["text"].rstrip().endswith((".", "!", "?", "”", "\""))
                same_place = last_unit is not None and (last_unit["locator"]["pdf_page"], last_unit["locator"]["side"]) == (pno, side)
                if open_prev and last_unit.get("section") == sec and (same_place or text[:1].islower()) and len(last_unit["text"]) < 1600:
                    last_unit["text"] = clean_text(last_unit["text"] + " " + text)
                    if not same_place and "continues_on" not in last_unit["locator"]:
                        last_unit["locator"]["continues_on"] = {"pdf_page": pno, "side": side, "printed_page": loc["printed_page"]}
                        last_unit["locator_text"] += f"; continues on PDF p. {pno}" + (f", printed p. {loc['printed_page']}" if loc["printed_page"] else "")
                    last_unit["epistemic"] = epistemic_flags(last_unit["text"], [f for f in last_unit["epistemic"] if f in BASE_FLAGS], italic)
                    continue
                base = ["festival_association_narrative"]
                if sec.startswith("Terziero"):
                    base.append("district_description")
                if pno in (2, 74):
                    base = ["credits_colophon"]
                for part in _chunks(text):
                    last_unit = b.add(sid, part, "verbatim_text", dict(loc), loc_txt, kind="p", context=sec, epistemic=base, italic=italic,
                                      section=sec, file_id=file["file_id"], time_scope="published 2026", typeface_italic=italic or None,
                                      media={"preview": pg["preview"]})
    flush_day()

    # ---- table rows, transcribed from the PDF text layer by coordinates ------------------------
    def tloc(r):
        return ({"pdf_page": r["pdf_page"], "side": r["side"], "printed_page": r["printed_page"], "table_row": r.get("row_text")},
                f"PDF p. {r['pdf_page']} ({r['side']} half), printed p. {r['printed_page']}, table row")
    for r in tables["corsa_results"]:
        if r["sword_winner"]:
            text = f"Albo d’oro, {r['year']}: Vincitore {r['sword_winner']}; Spada: {r['sword_district']}; Palio: {r['palio_district']}."
        else:
            text = f"Albo d’oro, {r['year']}: la riga non riporta alcun vincitore (trattini)."
        loc, lt = tloc(r)
        b.add(sid, text, "table_row_transcription", loc, lt, kind="albo", context="Albo d’oro della Corsa alla Spada e Palio",
              epistemic=["modern_event", "results_table"], lang="it", section="Albo d’oro", time_scope=str(r["year"]), record=r)
    for r in tables["santa_camilla_results"]:
        text = (f"Palio di Santa Camilla - Albo d’oro, {r['year']}: {r['district']}." if r["district"]
                else f"Palio di Santa Camilla - Albo d’oro, {r['year']}: la riga non riporta alcun terziero (trattino).")
        loc, lt = tloc(r)
        b.add(sid, text, "table_row_transcription", loc, lt, kind="camilla", context="Palio di Santa Camilla (staffetta rosa) - Albo d’oro",
              epistemic=["modern_event", "results_table"], lang="it", section="Palio di Santa Camilla - Albo d’oro", time_scope=str(r["year"]), record=r)
    for r in tables["archers_results"]:
        text = (f"Palio degli Arcieri - Albo d’oro, {r['year']}: Palio {r['palio']}; Vincitore/Terziero {r['winner'] or '-'}." if r["palio"]
                else f"Palio degli Arcieri - Albo d’oro, {r['year']}: la riga non riporta alcun risultato (trattini).")
        loc, lt = tloc(r)
        b.add(sid, text, "table_row_transcription", loc, lt, kind="arcieri", context="Palio degli Arcieri - Albo d’oro",
              epistemic=["modern_event", "results_table"], lang="it", section="Palio degli Arcieri - Albo d’oro", time_scope=str(r["year"]), record=r)
    for r in tables["rosters"]:
        text = f"{r['heading']} — {r['district']}: " + ", ".join(r["names"]) + "."
        loc = {"pdf_page": r["pdf_page"], "side": r["side"], "printed_page": r["printed_page"]}
        b.add(sid, text, "table_row_transcription", loc, f"PDF p. {r['pdf_page']} (right half), printed p. {r['printed_page']}, roster column",
              kind="roster", context=r["heading"], epistemic=["modern_event", "roster"], lang="it", section=r["heading"], time_scope="2026 edition", record=r)
    return tables


# ---------------------------------------------------------------------------- organizer documents
def storia_units(b: Builder, file: dict, ex: dict) -> None:
    sid, section, part_lang, seen_title = "ORG_STORIA", "", "it", 0
    for it in ex["items"]:
        if it["type"] != "paragraph":
            continue
        text, idx = it["text"], it["paragraph_index"]
        if text.strip().upper() == "CAMERINO":
            seen_title += 1
            part_lang = "it" if seen_title == 1 else "en"
            continue
        if text.startswith("http") or text.strip() == "LINK:":
            b.add(sid, text, "verbatim_text", {"paragraph_index": idx}, f"paragraph {idx + 1}", kind="link", context="Links listed in the document",
                  epistemic=["reference_link"], lang="und", file_id=file["file_id"], evidence_role="link_only") if text.startswith("http") else None
            continue
        if (len(text) < 90 and ":" not in text and not text.rstrip().endswith((".", "!"))) or text.isupper():
            section = text
            continue
        b.add(sid, text, "verbatim_text", {"paragraph_index": idx, "part": "Italian original" if part_lang == "it" else "English translation"},
              f"paragraph {idx + 1} ({'Italian text' if part_lang == 'it' else 'English translation'})", kind=part_lang, context=section,
              epistemic=["festival_association_narrative"] + (["translation"] if part_lang == "en" else []), lang=part_lang,
              section=section, file_id=file["file_id"], time_scope="document dated 2026-11-17 (file metadata)",
              is_translation=True if part_lang == "en" else None)


def rocca_varano_units(b: Builder, file: dict, ex: dict) -> None:
    sid, pending = "ORG_ROCCA_VARANO", None
    for it in ex["items"]:
        if it["type"] == "image":
            pending = it
        elif it["type"] == "paragraph" and pending is not None:
            key = "F-" + pending["sha256"][:12]
            b.add(sid, it["text"], "authentic_caption", {"paragraph_index": it["paragraph_index"], "image_no": pending["image_no"]},
                  f"caption of photograph {pending['image_no']} (paragraph {it['paragraph_index'] + 1})", kind="cap",
                  context="Rocca Varano — organizer caption of a photograph", epistemic=["caption", "unattributed_author"], lang="en",
                  file_id=file["file_id"], asset_key=key, media={"preview": pending["preview"], "thumb": pending["thumb"]},
                  asset={"asset_key": key, "kind": "embedded_photograph", "sha256": pending["sha256"], "embedded_name": pending["embedded_name"],
                         "image_metadata": pending.get("image_metadata")})
            pending = None


def photo_units(b: Builder, files: list[dict]) -> None:
    for f in files:
        if f["archive_key"] != "organizer" or f["kind"] != "image":
            continue
        ex = read_json(EXTRACTED / f"{f['file_id']}.json")
        meta = ex["image_metadata"]
        stem = re.sub(r"\.(jpe?g|png)$", "", f["filename"], flags=re.I)
        date = (meta.get("exif_datetime_original") or "")[:10].replace(":", "-") or None
        artist = meta.get("exif_artist") or meta.get("iptc", {}).get("byline")
        asset = {"asset_key": f["file_id"], "kind": "photograph", "filename": f["filename"], "sha256": f["sha256"],
                 "capture_date": date, "capture_date_basis": "EXIF DateTimeOriginal (camera clock, unverified)" if date else "no EXIF capture date",
                 "photographer": artist.replace("_", " ").title() if artist else None,
                 "photographer_basis": "EXIF/IPTC artist field" if artist else "not stated in file metadata",
                 "camera": " ".join(x for x in (meta.get("camera_make"), meta.get("camera_model")) if x) or None,
                 "gps": meta.get("gps"), "width": meta["width"], "height": meta["height"]}
        media = {"preview": ex["preview"], "thumb": ex["thumb"]}
        year = date[:4] if date else None
        b.add("ORG_PHOTOS", stem, "filename_caption", {"file": f["filename"]}, f"file name of the photograph «{f['filename']}»", kind="cap",
              context="Photograph of the modern re-enactment — organizer file-name caption" + (f" (EXIF date {date})" if date else ""),
              epistemic=["caption", "reenactment", "modern_event"], lang="it", file_id=f["file_id"], asset_key=f["file_id"], media=media,
              asset=asset, time_scope=f"photograph taken {date} (EXIF)" if date else "capture date not recorded")
        lines = [l["text"] for l in ex.get("ocr", {}).get("lines", []) if len(re.sub(r"[^A-Za-zÀ-ÿ]", "", l["text"])) >= 6]
        if len(lines) >= 2:
            b.add("ORG_PHOTOS", " | ".join(lines), "ocr_text", {"file": f["filename"]}, f"text visible in the photograph «{f['filename']}» (OCR)", kind="ocr",
                  context="Lettering visible in a photograph of the modern re-enactment (banners, signs)", epistemic=["scene_text", "reenactment"],
                  lang="it", file_id=f["file_id"], asset_key=f["file_id"], media=media, ocr={"engine": ex["ocr"]["engine"], "mean_conf": ex["ocr"]["mean_conf"]})


def video_units(b: Builder, files: list[dict]) -> list[dict]:
    issues = []
    for f in files:
        if f["kind"] != "video":
            continue
        ex = read_json(EXTRACTED / f"{f['file_id']}.json")
        tags = ex["container"]["tags"]
        title, desc = tags.get("com.apple.quicktime.title"), tags.get("com.apple.quicktime.description")
        text = (f"File name: «{f['filename']}». Embedded QuickTime title: «{title}». Embedded description: «{desc}». "
                f"Embedded keywords: «{tags.get('com.apple.quicktime.keywords')}». Embedded author: «{(tags.get('com.apple.quicktime.author') or '').strip()}». "
                f"Container creation time: {tags.get('creation_time')}. Duration: {ex['container']['duration_s']:.0f} s.")
        frames = [{"timecode_s": fr["timecode_s"], "path": fr["path"]} for fr in ex["frames"]]
        b.add("ORG_VIDEO_2025", text, "embedded_metadata", {"file": f["filename"]}, f"embedded metadata of the video file «{f['filename']}»", kind="meta",
              context="Video of the modern re-enactment — file name and embedded metadata", epistemic=["reenactment", "modern_event", "metadata_conflict"],
              lang="en", file_id=f["file_id"], asset_key=f["file_id"], media={"preview": frames[len(frames) // 2]["path"] if frames else None, "frames": frames},
              asset={"asset_key": f["file_id"], "kind": "video", "filename": f["filename"], "sha256": f["sha256"], "duration_s": ex["container"]["duration_s"],
                     "streams": ex["streams"]})
        segs = [s for s in (ex.get("transcript") or {}).get("segments", []) if s["no_speech_prob"] < 0.6 and s["avg_logprob"] > -0.9]
        for s in segs:
            b.add("ORG_VIDEO_2025", s["text"], "machine_transcript", {"file": f["filename"], "start_s": s["start"], "end_s": s["end"]},
                  f"speech-to-text {s['start']:.0f}–{s['end']:.0f} s", kind="asr", context="Machine transcript of the video audio", lang="it", file_id=f["file_id"])
        issues.append({
            "issue_id": "V01", "type": "file_metadata_conflict", "source_ids": ["ORG_VIDEO_2025"], "field": "depicted_event",
            "assertions": [{"where": "file name", "value": f["filename"]}, {"where": "embedded title", "value": title},
                           {"where": "embedded description", "value": desc}],
            "status": "unresolved", "display_status": "uncertain", "detected_by": "ingestion: embedded metadata compared with file name",
            "reason": "The file name says Corsa alla Spada 2025, the embedded title says Staffetta rosa 2025 (the women's relay) and the embedded "
                      "description says 'Corsa uomini'. The material does not say which is right, so the depicted race is not established. "
                      "Speech-to-text found no intelligible speech (segments discarded: "
                      f"{len((ex.get('transcript') or {}).get('segments', [])) - len(segs)}).",
        })
    return issues


def hackathon_units(b: Builder, files: list[dict]) -> None:
    for f in files:
        ex = read_json(EXTRACTED / f"{f['file_id']}.json")
        if f["filename"].startswith("_Greenathon_2026_Student_Challenges"):
            section = ""
            for it in ex["items"]:
                if it["type"] != "paragraph":
                    continue
                if len(it["text"]) < 70 and not it["text"].endswith("."):
                    section = it["text"]
                    continue
                b.add("HACK_BRIEF", it["text"], "hackathon_instruction", {"paragraph_index": it["paragraph_index"]}, f"paragraph {it['paragraph_index'] + 1}",
                      kind="p", context=section, epistemic=["hackathon_instruction"], lang="en", section=section, file_id=f["file_id"])
        elif f["filename"] == "Greenathon_2026_Challenges_Slide.pdf":
            for pg in ex["pages"]:
                text = " · ".join(bl["text"] for bl in pg["blocks"] if not re.fullmatch(r"\d{2}", bl["text"]))
                b.add("HACK_SLIDES_PDF", text, "hackathon_instruction", {"pdf_page": pg["pdf_page"]}, f"slide/PDF p. {pg['pdf_page']}", kind="s",
                      context="Greenathon slides", epistemic=["hackathon_instruction"], lang="en", file_id=f["file_id"], media={"preview": pg["preview"]})
        elif f["kind"] == "pptx":
            for sl in ex["slides"]:
                b.add("HACK_SLIDES_PPTX", " · ".join(sl["texts"]), "hackathon_instruction", {"slide": sl["slide"]}, f"slide {sl['slide']}", kind="s",
                      context="Greenathon slides (PPTX)", epistemic=["hackathon_instruction"], lang="en", file_id=f["file_id"])


# ---------------------------------------------------------------------- research dataset records
def dataset_units(b: Builder) -> None:
    places = {p["place_id"]: p for p in read_jsonl(config.RAW_OFFICIAL / "places.jsonl")}
    rag = {d["id"]: d for d in read_jsonl(config.RAW_OFFICIAL / "rag_documents.jsonl")}
    used = set()

    for c in read_jsonl(config.RAW_OFFICIAL / "claims.jsonl"):
        place = places.get(c["entity_id"] or "")
        dup = [rid for rid, d in rag.items() if d["metadata"].get("claim_id") == c["claim_id"]]
        used.update(dup)
        base = ["curated_note"]
        if c["claim_kind"] == "qualified_attribution":
            base.append("hedged_attribution")
        if c["time_scope"] and re.search(r"not independently verified current|assessment", c["time_scope"]):
            base.append("not_current_status")
        if c["source_ids"][0].startswith(("F_", "A0")) and c["claim_id"].startswith("F"):
            base.append("modern_event")
        b.add(c["source_ids"][0], c["text"], "curated_paraphrase",
              {"record": f"claims.jsonl#{c['claim_id']}", "source_locator": c["locator"]},
              f"{c['locator']} (as recorded in claims.jsonl {c['claim_id']})", kind="claim", context=place["name"] if place else "Corsa alla Spada e Palio",
              epistemic=base, lang="en", source_ids=c["source_ids"], claim_id=c["claim_id"], claim_kind=c["claim_kind"], entity_id=c["entity_id"],
              time_scope=c["time_scope"], corroboration_scope=c.get("corroboration_scope"), dataset_evidence_status=c["evidence_status"],
              also_in=[f"rag_documents.jsonl#{r}" for r in dup], source_urls=c["source_urls"])

    for r in read_jsonl(config.RAW_OFFICIAL / "race_results.jsonl"):
        rid = f"RACE-{r['year']}"
        used.add(rid)
        text = rag[rid]["text"] + (" " + r["notes"] if r["notes"] else "")
        b.add(r["source_ids"][0], text, "structured_record_rendering", {"record": f"race_results.jsonl#{r['year']}", "source_locator": f"Results for {r['year']}"},
              f"official results table, row {r['year']} (race_results.jsonl)", kind="race", context="Official results (Albo d’oro) of the Corsa alla Spada e Palio",
              epistemic=["modern_event", "results_table", "curated_note"], lang="en", source_ids=r["source_ids"], time_scope=str(r["year"]), record=r,
              also_in=[f"rag_documents.jsonl#{rid}"], source_urls=r["source_urls"])

    for a in read_jsonl(config.RAW_OFFICIAL / "assets.jsonl"):
        rid = f"ASSET-{a['asset_id']}"
        used.add(rid)
        text = rag[rid]["text"] if rid in rag else a.get("title", a["asset_id"])
        pages = "; ".join(f"PDF p{o.get('pdf_page')}" + (f" / printed p{o['printed_page']}" if o.get("printed_page") else "") + f": {o.get('object')}"
                          for o in a.get("object_pages", []) if isinstance(o, dict))
        extra = " ".join(x for x in (("Pages: " + pages + ".") if pages else "", ("Caution: " + a["caution"]) if a.get("caution") else "",
                                    ("Verification: " + a["verification"]) if a.get("verification") else "") if x)
        base = ["asset_note", "curated_note"]
        if a.get("geometry_download_verified") is False or "No underlying geometry" in text:
            base.append("asset_not_acquired")
        b.add(a["source_ids"][0], (text + " " + extra).strip(), "curated_asset_note", {"record": f"assets.jsonl#{a['asset_id']}"},
              f"asset record {a['asset_id']} (assets.jsonl)", kind="asset", context="Map / plan / 3D documentation record", epistemic=base, lang="en",
              source_ids=a["source_ids"], asset_id=a["asset_id"], also_in=[f"rag_documents.jsonl#{rid}"] if rid in rag else [],
              time_scope=a.get("publication_date") or a.get("publication_year"))

    for p in places.values():
        bits = [f"{p['name']} ({p['category'].replace('_', ' ')})."]
        if p.get("address"):
            bits.append(f"Address: {p['address']}.")
        if p.get("festival_relation"):
            bits.append(p["festival_relation"])
        if p.get("uncertainty"):
            bits.append("Uncertainty: " + p["uncertainty"])
        if len(bits) > 1:
            b.add(p["source_ids"][0], " ".join(bits), "curated_place_record", {"record": f"places.jsonl#{p['place_id']}"}, f"place record {p['place_id']} (places.jsonl)",
                  kind="place", context=p["name"], epistemic=["curated_note"], lang="en", source_ids=p["source_ids"], entity_id=p["place_id"])

    route = read_json(config.RAW_OFFICIAL / "festival_route_2026.json")
    seq = " → ".join(o["name"] for o in route["ordered_places"])
    b.add("A02", f"Race route prescribed by article 6.1 of the 2026 regulations, in order: {seq}. {route['alternative_route_clause']} "
                 f"{route['map_context']} {route['geometry_note']}", "structured_record_rendering", {"record": "festival_route_2026.json", "source_locator": route["locator"]},
          route["locator"] + " (festival_route_2026.json)", kind="route", context="Corsa alla Spada e Palio — 2026 race route", epistemic=["modern_event", "curated_note"],
          lang="en", source_ids=route["source_ids"], time_scope="2026 rules")

    for i in read_jsonl(config.RAW_OFFICIAL / "evidence_issues.jsonl"):
        used.add(i["issue_id"])
        text = i["reason"]
        if i.get("assertions"):
            text += " Assertions: " + "; ".join(f"{a['source_id']} says {a['value']}" for a in i["assertions"]) + "."
        if i.get("raw_value"):
            text += f" Raw value as displayed: «{i['raw_value']}»."
        src = (i.get("source_ids") or ["PKG_DATASET"])[0]
        place = places.get(i.get("entity_id") or "")
        b.add(src, text, "curated_issue_note", {"record": f"evidence_issues.jsonl#{i['issue_id']}"}, f"evidence issue {i['issue_id']} (evidence_issues.jsonl)",
              kind="issue", context=(place["name"] + " — " if place else "") + "documented evidence limitation or conflict",
              epistemic=["conflict_note", "curated_note"], lang="en", source_ids=i.get("source_ids") or ["PKG_DATASET"], issue_id=i["issue_id"],
              entity_id=i.get("entity_id"), collection=K)
    leftover = sorted(set(rag) - used)
    if leftover:
        print("  note: rag_documents not mapped to a canonical record:", leftover)


def ai_description_units(b: Builder, units_by_asset: dict[str, dict]) -> int:
    rows = read_jsonl(config.CURATED / "ai_image_descriptions.jsonl")
    meta = read_json(config.CURATED / "ai_image_descriptions.meta.json", {}) or {}
    n = 0
    for r in rows:
        key = r["asset_key"].split("@")[0]
        ref = units_by_asset.get(key)
        if not ref:
            continue
        frame = r["asset_key"].split("@")[1] if "@" in r["asset_key"] else None
        for lang in ("en", "it"):
            text = r.get(f"description_{lang}")
            if not text:
                continue
            b.add(ref["source_id"], text, "ai_description", {"asset_key": r["asset_key"]},
                  "AI-generated description of the image" + (f" (video frame at {frame})" if frame else ""), kind="ai", collection=AI,
                  context="AI-generated image description — NOT a source caption", epistemic=["ai_generated"], lang=lang, asset_key=key,
                  media=ref.get("media"), file_id=ref.get("file_id"), ai={"generator": meta.get("generator", "unspecified"),
                  "generated_on": meta.get("generated_on"), "visible_text": r.get("visible_text", []), "depicted_elements": r.get("depicted_elements", []),
                  "uncertain": r.get("uncertain", []), "image_type": r.get("image_type")})
            n += 1
    return n


# ----------------------------------------------------------------------------------------- run
def build_units(sources: list[dict]) -> tuple[list[dict], dict, list[dict]]:
    files = read_jsonl(config.PROCESSED / "files.jsonl")
    by_name = {f["filename"]: f for f in files}
    b = Builder({s["source_id"]: s for s in sources})
    dataset_units(b)
    f = by_name["_libretto_2026 ok.pdf"]
    tables = booklet_units(b, f, read_json(EXTRACTED / f"{f['file_id']}.json"))
    f = by_name["_Storia.docx"]
    storia_units(b, f, read_json(EXTRACTED / f"{f['file_id']}.json"))
    f = by_name["_Didascalie foto Rocca Varano.docx"]
    rocca_varano_units(b, f, read_json(EXTRACTED / f"{f['file_id']}.json"))
    photo_units(b, files)
    issues = video_units(b, files)
    # the two visuals shipped with the research dataset are assets of sources A01 / A03
    for credit in read_json(config.RAW_OFFICIAL / "visuals" / "credits.json", []):
        vf = by_name.get(credit["file"].split("/")[-1])
        if not vf:
            continue
        ex = read_json(EXTRACTED / f"{vf['file_id']}.json")
        kind = "map" if "route" in vf["filename"] else "architectural_drawing"
        note = ("Modern 2026 event route map; not a medieval route." if kind == "map"
                else "Plan and section reproduced from the published figure; not redrawn. The original drawing/survey date is not established.")
        b.add(credit["source_id"], f"{credit['locator']}. {credit['transformation']}. Credit: {credit['credit']}. {note}", "curated_asset_note",
              {"record": "visuals/credits.json", "file": vf["filename"], "source_locator": credit["locator"]}, f"{credit['locator']} (visuals/credits.json)",
              kind="visual", context="Map of the 2026 festival route" if kind == "map" else "Palazzo Ducale — plan and section (Figure 1 a,b)",
              epistemic=["asset_note", "curated_note"] + (["modern_event"] if kind == "map" else ["measured_or_published_drawing"]), lang="en",
              file_id=vf["file_id"], asset_key=vf["file_id"], media={"preview": ex["preview"], "thumb": ex["thumb"]},
              asset={"asset_key": vf["file_id"], "kind": kind, "filename": vf["filename"], "sha256": vf["sha256"], "licence": credit["licence"],
                     "width": ex["image_metadata"]["width"], "height": ex["image_metadata"]["height"]})
        lines = [l["text"] for l in ex.get("ocr", {}).get("lines", []) if len(re.sub(r"[^A-Za-zÀ-ÿ]", "", l["text"])) >= 4]
        if lines:
            b.add(credit["source_id"], " | ".join(lines), "ocr_text", {"file": vf["filename"]}, f"labels read by OCR from «{vf['filename']}»", kind="ocr",
                  context="Labels on the map of the 2026 festival route" if kind == "map" else "Labels on the Palazzo Ducale plan and section",
                  epistemic=["scene_text"], file_id=vf["file_id"], asset_key=vf["file_id"], media={"preview": ex["preview"], "thumb": ex["thumb"]},
                  ocr={"engine": ex["ocr"]["engine"], "mean_conf": ex["ocr"]["mean_conf"]})
    hackathon_units(b, files)
    websources.web_units(b, files, _chunks)
    by_asset = {}
    for u in b.units:
        if u.get("asset_key") and u["representation"] in ("filename_caption", "authentic_caption", "embedded_metadata", "curated_asset_note"):
            by_asset.setdefault(u["asset_key"], u)
    n_ai = ai_description_units(b, by_asset)
    write_json(config.PROCESSED / "booklet_tables.json", tables)
    return b.units, tables, issues


if __name__ == "__main__":
    from collections import Counter
    srcs = read_jsonl(config.PROCESSED / "sources.jsonl")
    units, tables, issues = build_units(srcs)
    write_jsonl(config.PROCESSED / "units.jsonl", units)
    print(len(units), "units")
    print(Counter(u["representation"] for u in units))
    print(Counter(u["collection"] for u in units), Counter(u["lang"] for u in units))
    print({k: len(v) for k, v in tables.items()})
