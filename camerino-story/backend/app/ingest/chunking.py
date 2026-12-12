"""Chunking per sezioni.

Regole:
- una pagina corta (<= MAX caratteri) è UN solo chunk: il soggetto resta sempre insieme ai suoi fatti
  (es. "Terziero di Mezzo" + "colori verde e nero" non finiscono mai in due chunk diversi);
- altrimenti si spezza per sezione (h2/h3...): sezioni piccole vicine si uniscono, sezioni lunghe si dividono
  per frasi (mai a metà frase) con una frase di sovrapposizione;
- ogni chunk ha un `heading` = "Titolo pagina > Sezione > Sottosezione": viene salvato, indicizzato per parole
  chiave, messo davanti al testo per l'embedding e mostrato all'LLM, così ogni fatto sa a chi si riferisce.
"""
import re

TARGET = 900   # caratteri di testo per chunk (circa 200-250 token)
MAX = 1400     # oltre si spezza
MIN = 300      # sotto si prova a unire con la sezione vicina
OVERLAP_MAX = 280  # la frase ripetuta nel chunk successivo non deve essere più lunga di così

ABBREV = re.compile(r"\b(s|ss|sec|secc|ca|cfr|ecc|es|pag|pagg|n|nn|vol|op|cit|prof|dott|sig|sigg|mons|card|fr|p|sant|st|ing|avv|arch|geom|dr|mr|mrs|vs|etc|e\.g|i\.e|[A-Z])\.$", re.I)
SENT_SPLIT = re.compile(r"(?<=[.!?…])[\"”»’)]?\s+(?=[\"“«(]?[A-ZÀ-ÖØ-Ý0-9])")


def _sentences(line: str) -> list[str]:
    parts = SENT_SPLIT.split(line)
    out: list[str] = []
    for p in parts:
        if out and (ABBREV.search(out[-1]) or len(out[-1]) < 20):
            out[-1] += " " + p
        else:
            out.append(p)
    # frasi lunghissime (elenchi di nomi): taglio su ; poi , poi spazio
    final = []
    for s in out:
        while len(s) > MAX:
            cut = max(s.rfind("; ", 0, TARGET), s.rfind(", ", 0, TARGET))
            cut = cut + 1 if cut > TARGET // 3 else (s.rfind(" ", 0, TARGET) if s.rfind(" ", 0, TARGET) > 0 else TARGET)
            final.append(s[:cut].strip())
            s = s[cut:].strip()
        if s:
            final.append(s)
    return final


def _units(text: str) -> list[tuple[str, str]]:
    """[(separatore_prima, unità)]: righe intere se corte, altrimenti frasi. Il separatore conserva gli a capo."""
    units = []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if len(line) <= TARGET:
            units.append(("\n", line))
        else:
            for i, s in enumerate(_sentences(line)):
                units.append(("\n" if i == 0 else " ", s))
    return units


def _join(units: list[tuple[str, str]]) -> str:
    return "".join((sep if i else "") + u for i, (sep, u) in enumerate(units)).strip()


def _split_long(text: str) -> list[str]:
    units = _units(text)
    chunks, cur, size = [], [], 0
    for sep, u in units:
        if cur and size + len(u) + 1 > TARGET:
            chunks.append(_join(cur))
            last = cur[-1]
            cur, size = ([("\n", last[1])], len(last[1])) if len(last[1]) <= OVERLAP_MAX else ([], 0)
        cur.append((sep, u))
        size += len(u) + 1
    if cur:
        tail = _join(cur)
        # coda troppo corta: si attacca al chunk precedente se ci sta
        if chunks and len(tail) < MIN and len(chunks[-1]) + len(tail) <= MAX:
            chunks[-1] = chunks[-1] + "\n" + tail
        elif not chunks or tail != chunks[-1]:
            chunks.append(tail)
    return chunks


def _label(path: list[str]) -> str:
    return " > ".join(path)


def chunk_page(title: str, sections: list[dict]) -> list[dict]:
    """sections = [{path, text}] da extract_page. Ritorna [{heading, content}].
    heading = "Titolo > Sezione"; content = testo (con i sottotitoli interni come righe "## ...")."""
    title = title.strip() or "Pagina"
    sections = [s for s in sections if s["text"].strip()]
    if not sections:
        return []
    total = sum(len(s["text"]) for s in sections)

    def block(s, base_path):
        """Testo della sezione, con il suo titolo come riga se è più specifico dell'heading del chunk."""
        extra = s["path"][len(base_path):] if s["path"][: len(base_path)] == base_path else s["path"]
        return (f"## {_label(extra)}\n" if extra else "") + s["text"]

    # pagina corta: un solo chunk
    if total <= MAX:
        common = sections[0]["path"] if len(sections) == 1 else []
        content = "\n".join(block(s, common) for s in sections)
        return [{"heading": _label([title, *common]), "content": content}]

    out: list[dict] = []
    group: list[dict] = []  # sezioni piccole consecutive da unire

    def flush_group():
        if not group:
            return
        # gruppo troppo piccolo: si riunisce al chunk precedente (se anche quello è un gruppo di sezioni e ci sta)
        size = sum(len(g["text"]) for g in group)
        if size < MIN and out and out[-1].get("_secs") and sum(len(g["text"]) for g in out[-1]["_secs"]) + size <= MAX:
            group[:0] = out.pop()["_secs"]
        # heading comune = prefisso comune dei percorsi
        common = group[0]["path"]
        for s in group[1:]:
            n = 0
            while n < min(len(common), len(s["path"])) and common[n] == s["path"][n]:
                n += 1
            common = common[:n]
        content = "\n".join(block(s, common) for s in group)
        out.append({"heading": _label([title, *common]), "content": content, "_secs": list(group)})
        group.clear()

    for s in sections:
        size = len(s["text"])
        if size > MAX:
            flush_group()
            for piece in _split_long(s["text"]):
                out.append({"heading": _label([title, *s["path"]]), "content": piece})
            continue
        group_size = sum(len(g["text"]) for g in group)
        same_branch = not group or group[0]["path"][:1] == s["path"][:1]
        if group and (group_size + size > TARGET or not same_branch) and group_size >= MIN:
            flush_group()
        elif group and group_size + size > MAX:
            flush_group()
        group.append(s)
    flush_group()
    return [{"heading": c["heading"], "content": c["content"]} for c in out]


def embed_text(chunk: dict, site: str = "", published: str = "") -> str:
    """Testo da embeddare: contesto (pagina/sezione, sito, data) + contenuto."""
    meta = " · ".join(x for x in (site, published) if x)
    return f"{chunk['heading']}\n{meta}\n\n{chunk['content']}" if meta else f"{chunk['heading']}\n\n{chunk['content']}"


def chunk_text(text: str, title: str = "") -> list[str]:
    """Compatibilità: testo piatto -> lista di stringhe (una sola sezione senza titoli)."""
    return [c["content"] for c in chunk_page(title, [{"path": [], "text": text}])]
