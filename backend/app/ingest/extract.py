"""Estrazione strutturata da HTML.

Invece di un unico blob di testo produce:
- un titolo normalizzato (senza "- Nome del sito", senza MAIUSCOLO urlato) + nome del sito, descrizione, data, lingua;
- `sections`: il contenuto principale diviso per titoli (h1..h6), ognuna con il percorso dei titoli che la contengono.
  Così ogni chunk sa "di cosa parla" (es. Terziero di Mezzo > Stemma) e l'LLM non attribuisce un fatto al soggetto sbagliato;
- link (senza footer, navbox, note di Wikipedia...) e immagini candidate con contesto.
"""
import json
import re
from urllib.parse import urljoin
from xml.etree import ElementTree as ET

import trafilatura
from selectolax.lexbor import LexborHTMLParser as HTMLParser

MIN_CHARS = 200

TITLE_SEP = re.compile(r"\s+[-|–—·•»:]\s+")
GENERIC_TITLE_PARTS = {"wikipedia", "wikipedia, l'enciclopedia libera", "home", "homepage", "home page", "sito ufficiale"}

# sezioni da buttare (titolo normalizzato, minuscolo)
SKIP_HEADINGS = re.compile(
    r"^(note|note e riferimenti|riferimenti|bibliografia|fonti|collegamenti esterni|link esterni|voci correlate|"
    r"altri progetti|altre immagini|galleria( d'immagini| fotografica)?|condividi( su)?|share|commenti|lascia un commento|"
    r"articoli correlati|post correlati|potrebbe interessarti|ti potrebbe interessare|leggi anche|vedi anche|"
    r"tag|categorie|navigazione|menu|indice|sommario|see also|references|external links|further reading|notes|"
    r"related posts|you may also like|contenuti correlati|ultimi articoli|articoli recenti|newsletter|seguici)$",
    re.I,
)
# righe di servizio da buttare (solo se corte)
JUNK_LINE = re.compile(
    r"^(home\s*[>»›/|]|condividi|share|leggi (di più|tutto|anche)|continua a leggere|torna (su|indietro|alla home)|vai al contenuto|"
    r"salta al contenuto|cookie|questo sito (usa|utilizza)|accett|©|copyright|tutti i diritti|all rights reserved|"
    r"powered by|stampa|print|scarica|download|clicca qui|pagina \d+|ultimo aggiornamento|ultima modifica)",
    re.I,
)
WIKI_NOISE = re.compile(
    r"\[\s*(modifica|modifica wikitesto|edit|senza fonte|citazione necessaria|chiarimento|non chiaro|\d+|nota \d+|[a-z])\s*"
    r"(\|\s*modifica wikitesto\s*)?\]|↑|\^",
    re.I,
)

# nodi da togliere prima di cercare link e immagini
NOISE_SELECTORS = (
    "script, style, noscript, template, footer, .navbox, .vertical-navbox, .reflist, .references, ol.references, "
    "#toc, .toc, .catlinks, #mw-panel, #mw-navigation, #footer, .mw-editsection, .mw-jump-link, .sharedaddy, "
    ".sharing, .share, .social, .cookie, #cookie-notice, .cookie-notice, .breadcrumb, .breadcrumbs, .comments, "
    "#comments, .comment-respond, .sistersitebox, .noprint, .metadata"
)
# antenati di un'immagine che la rendono "decorativa"
IMG_BAD_ANCESTOR_TAGS = {"header", "nav", "footer", "aside", "button"}
IMG_BAD_ALT = re.compile(r"(stemma|bandiera|flag|logo|icona|icon|mappa|map|localizzazione|cartina|qr.?code|firma)", re.I)
IMG_BAD_CLASS = re.compile(r"(logo|icon|avatar|social|sponsor|partner|banner|badge|emoji|flag|bandiera|widget|cookie)", re.I)


def _clean(s: str | None) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def _clean_text(s: str) -> str:
    s = WIKI_NOISE.sub("", s or "")
    s = s.replace("­", "")  # soft hyphen
    s = re.sub(r"[ \t ]+", " ", s)
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)
    return s.strip()


def _fix_caps(t: str) -> str:
    """'CORSA ALLA SPADA' -> 'Corsa alla spada' (titoli tutti maiuscoli dei siti comunali)."""
    letters = [c for c in t if c.isalpha()]
    if len(letters) > 6 and sum(c.isupper() for c in letters) / len(letters) > 0.8:
        return t[:1].upper() + t[1:].lower()
    return t


def _meta(tree, *keys) -> str:
    for k in keys:
        n = tree.css_first(f'meta[property="{k}"]') or tree.css_first(f'meta[name="{k}"]')
        if n and n.attributes.get("content"):
            return _clean(n.attributes["content"])
    return ""


def _json_ld(tree) -> list[dict]:
    out = []
    for n in tree.css('script[type="application/ld+json"]'):
        try:
            data = json.loads(n.text() or "")
        except (ValueError, TypeError):
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            d = stack.pop()
            if isinstance(d, dict):
                out.append(d)
                if isinstance(d.get("@graph"), list):
                    stack.extend(d["@graph"])
            elif isinstance(d, list):
                stack.extend(d)
    return out


def _ld_types(d: dict) -> set[str]:
    t = d.get("@type")
    return {x.lower() for x in (t if isinstance(t, list) else [t]) if isinstance(x, str)}


def _date(s) -> str:
    m = re.match(r"(\d{4}-\d{2}-\d{2})", str(s or ""))
    return m.group(1) if m else ""


def _strip_seps(s: str) -> str:
    return re.sub(r"^[\s\-|–—·•»:]+|[\s\-|–—·•»:]+$", "", s or "")


def _norm_title(raw: str, og: str, h1: str, site: str) -> tuple[str, str]:
    """Ritorna (titolo, nome_sito). Toglie il suffisso del sito e le parti generiche."""
    best = ""
    site = _strip_seps(site)
    raw, og = _strip_seps(raw), _strip_seps(og)
    for cand in (og, raw):
        if not cand:
            continue
        parts = [p.strip() for p in TITLE_SEP.split(cand) if p.strip()]
        if not site and len(parts) > 1:
            site = parts[-1]
        keep = [p for p in parts if p.lower() not in GENERIC_TITLE_PARTS and (not site or p.lower() != site.lower())]
        if keep:
            best = " - ".join(keep) if len(keep) <= 2 and len(" - ".join(keep)) < 90 else keep[0]
            break
    h1 = _clean(h1)
    if (not best or best.lower() == (site or "").lower()) and h1 and len(h1) < 150:
        best = h1
    best = best or h1 or site
    return _fix_caps(_clean(best)), _clean(site)


# ---------- contenuto principale -> sezioni ----------

def _itertext(el) -> str:
    return _clean_text(_clean("".join(el.itertext())))


def _table_lines(el) -> list[str]:
    rows = []
    for row in el.iter("row"):
        cells = [(c.get("role") == "head", _itertext(c)) for c in row.iter("cell")]
        if cells:
            rows.append(cells)
    if not rows:
        return []
    lines = []
    if len(rows[0]) == 1 and len(rows) > 1:  # riga-titolo unica (colspan): è una didascalia, non un'intestazione
        lines.append(rows[0][0][1])
        rows = rows[1:]
    header = [t for _, t in rows[0]] if len(rows[0]) > 1 and all(h for h, _ in rows[0]) else None
    for r in rows[1:] if header else rows:
        vals = [t for _, t in r]
        if header and len(header) == len(vals):
            lines.append("; ".join(f"{h}: {v}" for h, v in zip(header, vals) if v))
        else:
            lines.append(" | ".join(v for v in vals if v))
    return [l for l in lines if l]


def _blocks_from_xml(xml: str) -> list[tuple]:
    """[('h', livello, testo) | ('p', testo)] dal formato XML di trafilatura."""
    root = ET.fromstring(xml)
    main = root.find("main")
    if main is None:
        return []
    out = []
    _walk_xml(main, out)
    return out


def _walk_xml(parent, out: list):
    for el in parent:
        tag = el.tag
        if tag in ("div", "section", "article", "main"):  # contenitori: si scende dentro
            _walk_xml(el, out)
        elif tag == "head":
            m = re.match(r"h(\d)", el.get("rend") or "")
            out.append(("h", int(m.group(1)) if m else 3, _itertext(el)))
        elif tag == "p":
            txt = _itertext(el)
            kids = list(el)
            # paragrafo fatto solo di grassetto corto = sottotitolo ("Taverna L'Armigero")
            if (txt and len(txt) < 90 and len(kids) == 1 and kids[0].tag == "hi" and "#b" in (kids[0].get("rend") or "")
                    and not _clean(el.text) and not _clean(kids[0].tail) and not txt.endswith((".", ":"))):
                out.append(("h", 6, txt))
            elif txt:
                out.append(("p", txt))
        elif tag == "list":
            items = [_itertext(i) for i in el.iter("item")]
            items = [i for i in items if i]
            if items:
                out.append(("p", "\n".join(f"- {i}" for i in items)))
        elif tag == "table":
            lines = _table_lines(el)
            if lines:
                out.append(("p", "\n".join(lines)))
        elif tag in ("quote", "code"):
            txt = _itertext(el)
            if txt:
                out.append(("p", txt))
    return out


def _blocks_fallback(tree) -> list[tuple]:
    """Se trafilatura non trova nulla: h1..h6, p, li dal <main>/<article> (o dal body) ripulito."""
    roots = [r for r in (tree.css_first("main"), tree.css_first("article"), tree.body) if r is not None]
    nodes = next((r.css("h1, h2, h3, h4, h5, h6, p, li") for r in roots if r.css_first("p")), [])
    out = []
    for n in nodes:
        txt = _clean_text(_clean(n.text()))
        if not txt:
            continue
        if n.tag.startswith("h") and len(n.tag) == 2:
            out.append(("h", int(n.tag[1]), txt))
        else:
            out.append(("p", ("- " if n.tag == "li" else "") + txt))
    return out


def _sections(blocks: list[tuple], page_title: str) -> list[dict]:
    """Raggruppa i blocchi in sezioni [{path: [titoli], text}], scartando le sezioni di servizio e le righe spazzatura."""
    sections: list[dict] = []
    stack: list[tuple[int, str]] = []  # (livello, titolo)
    skip_level: int | None = None
    lines: list[str] = []
    seen_lines: set[str] = set()

    def flush():
        if lines:
            sections.append({"path": [t for _, t in stack], "text": "\n".join(lines)})
            lines.clear()

    for b in blocks:
        if b[0] == "h":
            _, level, title = b
            if skip_level is not None and level > skip_level:
                continue
            skip_level = None
            flush()
            if SKIP_HEADINGS.match(title.strip(" :")):
                skip_level = level
                continue
            while stack and stack[-1][0] >= level:
                stack.pop()
            # il titolo della pagina ripetuto come h1 non serve nel percorso
            if not (level == 1 and title.lower() == page_title.lower()):
                stack.append((level, _fix_caps(title)))
            continue
        if skip_level is not None:
            continue
        for line in b[1].split("\n"):
            line = line.strip()
            if not line or (len(line) < 120 and JUNK_LINE.match(line.lstrip("- "))):
                continue
            key = line.lower()
            if key in seen_lines:  # righe ripetute (menu duplicati, didascalie...)
                continue
            seen_lines.add(key)
            lines.append(line)
    flush()
    return sections


def _ld_section(lds: list[dict]) -> dict | None:
    """Dati strutturati di un evento (JSON-LD) come sezione testuale: date e luogo sono preziosi e spesso non stanno nel testo."""
    for d in lds:
        if not (_ld_types(d) & {"event", "festival", "socialevent", "exhibitionevent"}):
            continue
        bits = []
        if d.get("name"):
            bits.append(f"Evento: {_clean(str(d['name']))}")
        start, end = _date(d.get("startDate")), _date(d.get("endDate"))
        if start:
            bits.append(f"Data: dal {start} al {end}" if end and end != start else f"Data: {start}")
        loc = d.get("location")
        loc = loc[0] if isinstance(loc, list) and loc else loc
        if isinstance(loc, dict):
            addr = loc.get("address")
            addr = addr.get("streetAddress") or addr.get("addressLocality") if isinstance(addr, dict) else addr
            where = ", ".join(_clean(str(x)) for x in (loc.get("name"), addr) if x)
            if where:
                bits.append(f"Luogo: {where}")
        if len(bits) > 1:
            return {"path": ["Informazioni evento"], "text": "\n".join(bits)}
    return None


# ---------- immagini ----------

def _best_srcset(srcset: str, base: str) -> str | None:
    best, best_w = None, -1.0
    for part in srcset.split(","):
        bits = part.strip().split()
        if not bits:
            continue
        w = 0.0
        if len(bits) > 1:
            try:
                w = float(bits[1][:-1])
            except ValueError:
                pass
        if w >= best_w:
            best, best_w = bits[0], w
    return urljoin(base, best) if best else None


def _decorative(node) -> bool:
    p = node
    while p is not None:
        if p.tag in IMG_BAD_ANCESTOR_TAGS:
            return True
        a = p.attributes or {}
        if IMG_BAD_CLASS.search(f"{a.get('class') or ''} {a.get('id') or ''}"):
            return True
        p = p.parent
    return False


def _words_from_filename(src: str) -> str:
    """'.../12-Mathias-Zagaglia-al-traguardo-1024x768.jpeg' -> 'Mathias Zagaglia al traguardo'."""
    name = src.split("?")[0].rstrip("/").rsplit("/", 1)[-1]
    name = re.sub(r"\.(jpe?g|png|webp|gif|avif)$", "", name, flags=re.I)
    name = re.sub(r"-?\d+x\d+$|-scaled|-e\d{10,}|^(img|dsc|dscn|p|foto|image)?[_-]?\d+[_-]?", "", name, flags=re.I)
    words = [w for w in re.split(r"[-_.\s]+", name) if w and not w.isdigit() and len(w) > 1]
    return " ".join(words) if len(words) >= 2 else ""


def _figcaption(node) -> str:
    p = node.parent
    for _ in range(4):
        if p is None:
            break
        if p.tag == "figure":
            cap = p.css_first("figcaption")
            return _clean_text(_clean(cap.text())) if cap else ""
        p = p.parent
    return ""


# ---------- entry point ----------

def extract_page(html: str, url: str) -> dict:
    """Ritorna {title, site_name, description, published, lang, canonical, sections, text, links, images}.
    text è '' (e sections []) se la pagina ha meno di MIN_CHARS caratteri utili.
    sections = [{path: [titoli], text}]; images = [{url, alt, context}]."""
    tree = HTMLParser(html)
    lds = _json_ld(tree)

    raw_title = _clean((tree.css_first("title").text() if tree.css_first("title") else ""))
    h1_node = tree.css_first("main h1") or tree.css_first("article h1") or tree.css_first("h1")
    site = _meta(tree, "og:site_name", "application-name")
    if not site:
        site = next((_clean(str(d.get("name"))) for d in lds if "website" in _ld_types(d) and d.get("name")), "")
    title, site = _norm_title(raw_title, _meta(tree, "og:title"), h1_node.text() if h1_node else "", site)

    description = _meta(tree, "description", "og:description")
    published = _date(_meta(tree, "article:published_time", "article:modified_time", "date", "dc.date"))
    if not published:
        published = next((_date(d.get("datePublished")) for d in lds if d.get("datePublished")), "")
    lang = ((tree.css_first("html").attributes.get("lang") if tree.css_first("html") else "") or "")[:2].lower()
    canon = tree.css_first('link[rel="canonical"]')
    canonical = urljoin(url, canon.attributes["href"]) if canon and canon.attributes.get("href") else ""

    # contenuto principale
    xml = trafilatura.extract(html, url=url, output_format="xml", include_tables=True, include_comments=False,
                              include_formatting=True, include_links=False, include_images=False, deduplicate=True)
    blocks = _blocks_from_xml(xml) if xml else []
    if sum(len(b[-1]) for b in blocks if b[0] == "p") < MIN_CHARS:
        blocks = _blocks_fallback(tree) or blocks
    sections = _sections(blocks, title)
    ev = _ld_section(lds)
    if ev:
        sections.insert(0, ev)
    text = "\n\n".join(("## " + " > ".join(s["path"]) + "\n" if s["path"] else "") + s["text"] for s in sections)
    if sum(len(s["text"]) for s in sections) < MIN_CHARS:
        sections, text = [], ""

    # link e immagini su un albero ripulito dal rumore
    for n in tree.css(NOISE_SELECTORS):
        n.decompose()
    links = [urljoin(url, a.attributes["href"]) for a in tree.css("a[href]") if a.attributes.get("href")]

    images, seen = [], set()

    def add(src, alt="", *extra):
        if not src or src.startswith("data:") or src in seen:
            return
        seen.add(src)
        context = " | ".join(dict.fromkeys(x for x in (alt, *extra, title) if x))  # senza doppioni
        images.append({"url": src, "alt": alt, "context": context[:600]})

    og_img = _meta(tree, "og:image")
    if og_img:
        add(urljoin(url, og_img), "", description[:200])

    heading = ""
    for node in tree.css("h1, h2, h3, h4, h5, h6, img"):
        if node.tag != "img":
            heading = _clean(node.text()) or heading
            continue
        if _decorative(node):
            continue
        a = node.attributes
        src = a.get("src") or a.get("data-src") or a.get("data-lazy-src")
        srcset = a.get("srcset") or a.get("data-srcset")
        if srcset:
            src = _best_srcset(srcset, url) or src
        if not src:
            continue
        alt = _clean(a.get("alt"))
        if IMG_BAD_ALT.search(alt):
            continue
        full = urljoin(url, src)
        add(full, alt, _clean(a.get("title")), _figcaption(node), "" if alt else _words_from_filename(full), heading)

    return {"title": title, "site_name": site, "description": description, "published": published, "lang": lang,
            "canonical": canonical, "sections": sections, "text": text, "links": links, "images": images}
