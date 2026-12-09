"""Critical slots: years, centuries, dates, editions and quantities, in Italian and English.

Entailment models are weak on numbers. A claim can only be "supported" when every date and figure
it states is actually present in the passage, and a passage that gives a different figure for the
same kind of thing is a contradiction candidate. This module does that bookkeeping deterministically.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, asdict

from .util import strip_accents

YEAR = re.compile(r"(?<![\d.,/])(?<!\d )(1[0-9]{3}|20[0-9]{2})(?!\d)(?! \d{3}\b)(?![.,]\d)")
_MONTHS = {"gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8, "settembre": 9,
           "ottobre": 10, "novembre": 11, "dicembre": 12, "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
           "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12}
_MONTH_RX = "|".join(_MONTHS)
_ABBR_MONTHS = {"jan": 1, "feb": 2, "apr": 4, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12}
_CENT_IT = {"duecento": 13, "trecento": 14, "quattrocento": 15, "cinquecento": 16, "seicento": 17, "settecento": 18, "ottocento": 19, "novecento": 20}
_CENT_EN = {"eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14, "fifteenth": 15, "sixteenth": 16, "seventeenth": 17,
            "eighteenth": 18, "nineteenth": 19, "twentieth": 20}
_ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}
_NUMWORDS = {
    "un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10,
    "undici": 11, "dodici": 12, "quindici": 15, "venti": 20, "trenta": 30, "quaranta": 40, "quarantacinque": 45, "cinquanta": 50, "cento": 100,
    "quattrocento": 400, "cinquecento": 500, "mille": 1000,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "five hundred": 500, "four hundred": 400, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "forty-five": 45, "fifty": 50, "hundred": 100, "thousand": 1000,
}
_ORDWORDS = {"quarantacinquesima": 45, "forty-fifth": 45, "prima": 1, "first": 1}
# unit word -> (class, multiplier to the base unit)
_UNITS = [
    (r"km|chilometr[oi]|kilomet(?:er|re)s?", "length_m", 1000.0), (r"metr[oi]|met(?:er|re)s?|m", "length_m", 1.0),
    (r"cm|centimetr[oi]|centimet(?:er|re)s?", "length_m", 0.01), (r"kg|chil[oi]|chilogramm[oi]|kilograms?", "mass_kg", 1.0),
    (r"minut[oi]|minutes?", "duration_min", 1.0), (r"giorn[oi]|days?", "duration_day", 1.0), (r"anni|anno|years?", "duration_year", 1.0),
    (r"atlet[ie]|athletes?|runners?|corridori|podisti", "count_athletes", 1.0),
    (r"figurant[ie]|personaggi|participants?|partecipanti|extras|costumed (?:participants|figures)|characters|figures|people|persone", "count_procession", 1.0),
    (r"costumi|costumes", "count_costumes", 1.0), (r"navate|naves|aisles", "count_naves", 1.0),
    (r"terzieri|districts|rioni", "count_districts", 1.0), (r"ville", "count_ville", 1.0), (r"castelli|castles", "count_castles", 1.0),
    (r"cappelle|chapels", "count_chapels", 1.0), (r"edizioni|editions", "count_editions", 1.0),
    (r"students?|studenti", "count_students", 1.0), (r"teams?|squadre", "count_teams", 1.0), (r"slides?", "count_slides", 1.0),
]
_UNIT_RX = "|".join(f"(?P<u{i}>{rx})" for i, (rx, _, _) in enumerate(_UNITS))
_NUM = r"\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?"
_NUMWORD_RX = "|".join(sorted(map(re.escape, _NUMWORDS), key=len, reverse=True)).replace(r"\ ", r"\s")
_QTY = re.compile(rf"(?<![\w.,])(?P<num>{_NUM}|{_NUMWORD_RX})(?:\s|-)(?:(?!{_NUM})[\wÀ-ÿ’']+\s){{0,1}}?(?:{_UNIT_RX})\b", re.I)
_QTY_PRE = re.compile(rf"\b(?P<unit>kg|cm|km|m)\s(?P<num>{_NUM})(?![\d])", re.I)       # "kg 7,3", "cm 165"
_MOD = [(r"poco pi[uù] di|just over|a little over", "gt"), (r"oltre|pi[uù] di|over|more than|at least|almeno", "gt"),
        (r"meno di|less than|under|fewer than", "lt"), (r"circa|about|approximately|around|roughly|quasi|nearly|almost|approx\.?", "approx")]


_MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
_UNIT_WORDS = {"length_m": "m", "mass_kg": "kg", "duration_min": "minutes", "duration_day": "days", "duration_year": "years",
               "count_athletes": "athletes", "count_procession": "participants", "count_costumes": "costumes", "count_naves": "naves",
               "count_districts": "districts", "count_ville": "ville", "count_castles": "castles", "count_chapels": "chapels",
               "count_editions": "editions", "count_students": "students", "count_teams": "teams", "count_slides": "slides"}


@dataclass(frozen=True)
class Slot:
    type: str            # year | century | date | edition | quantity | number
    value: float | tuple
    unit: str = ""
    modifier: str = ""   # "", approx, gt, lt
    text: str = ""

    def label(self) -> str:
        """Human-readable form, e.g. '17 May', '45th edition', '500 participants', '1130 m'."""
        if self.type == "date":
            return f"{self.value[0]} {_MONTH_NAMES[self.value[1] - 1]}"
        v = int(self.value) if isinstance(self.value, float) and self.value.is_integer() else self.value
        if self.type == "edition":
            return f"edition {v}"
        if self.type == "century":
            return f"century {v}"
        unit = self.unit[:-len("_per_group")] if self.unit.endswith("_per_group") else self.unit
        return f"{v}" + (f" {_UNIT_WORDS.get(unit, unit)}" if unit else "") + (" per group" if unit != self.unit else "")


_DISTRIBUTIVE = re.compile(r"\b(?:per ogni|per ciascun[oa]?|a terziere|per terziere|ciascun terziere|ogni terziere|for each|from each|per district|each district)\b")


def _parse_number(tok: str, lang: str) -> float | None:
    t = tok.lower()
    if t in _NUMWORDS:
        return float(_NUMWORDS[t])
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", t):                # 1.130 / 1,130 -> thousands separator
        return float(re.sub(r"[.,]", "", t))
    if re.fullmatch(r"\d+[.,]\d+", t):                           # 7,3 / 7.3 -> decimal
        return float(t.replace(",", "."))
    return float(t) if t.isdigit() else None


def _roman(s: str) -> int | None:
    s = s.lower()
    if not s or any(c not in _ROMAN for c in s):
        return None
    total = 0
    for i, c in enumerate(s):
        v = _ROMAN[c]
        total += -v if i + 1 < len(s) and _ROMAN[s[i + 1]] > v else v
    return total


def extract_slots(text: str, lang: str = "it") -> list[Slot]:
    out: list[Slot] = []
    low = strip_accents(text.lower())
    taken: list[tuple[int, int]] = []

    def free(a, b):
        return all(b <= x or a >= y for x, y in taken)

    # dates: "17 maggio", "May 18", "18th of May"
    for m in re.finditer(rf"\b(\d{{1,2}})(?:°|º|st|nd|rd|th)?\s+(?:of\s+)?({_MONTH_RX})\b", low):
        out.append(Slot("date", (int(m.group(1)), _MONTHS[m.group(2)]), text=m.group(0)))
        taken.append(m.span(1))
    for m in re.finditer(rf"\b({_MONTH_RX})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?!\d)", low):
        if not re.match(r"\d{4}", low[m.start(2):m.start(2) + 4]):
            out.append(Slot("date", (int(m.group(2)), _MONTHS[m.group(1)]), text=m.group(0)))
            taken.append(m.span(2))
    # English month-first dates with an abbreviated month: "Nov. 14, 1481", "Jan. 28, 1505"
    for m in re.finditer(r"\b(jan|feb|apr|aug|sept?|oct|nov|dec)\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?=,|\s|$)(?!\d)", low):
        if free(*m.span(2)):
            out.append(Slot("date", (int(m.group(2)), _ABBR_MONTHS[m.group(1)]), text=m.group(0)))
            taken.append(m.span(2))
    # editions: "XLV edizione", "45ª edizione", "45th edition", "quarantacinquesima edizione"
    for m in re.finditer(r"\b([xlvi]{1,7}|\d{1,3}|quarantacinquesima|forty-fifth)\s?(?:ª|°|º|a|th|st|nd|rd)?\s+(?:edizione|edition)\b", low):
        tok = m.group(1)
        val = _ORDWORDS.get(tok) or (int(tok) if tok.isdigit() else _roman(tok))
        if val:
            out.append(Slot("edition", float(val), text=m.group(0)))
            taken.append(m.span())
    # centuries
    for m in re.finditer(r"\b(" + "|".join(_CENT_IT) + r")\b", low):
        if not re.search(r"\b(figurant|personagg|atlet|metri|anni)", low[m.end():m.end() + 14]):
            out.append(Slot("century", float(_CENT_IT[m.group(1)]), text=m.group(0)))
            taken.append(m.span())
    for m in re.finditer(r"\b(\d{1,2})(?:st|nd|rd|th)[- ]centur", low):
        out.append(Slot("century", float(m.group(1)), text=m.group(0)))
        taken.append(m.span())
    for m in re.finditer(r"\b(" + "|".join(_CENT_EN) + r")[- ]centur", low):
        out.append(Slot("century", float(_CENT_EN[m.group(1)]), text=m.group(0)))
    for m in re.finditer(r"\b([xvi]{1,5})(?:\s+e\s+il\s+([xvi]{1,5}))?\s+(?:secolo|sec\.)", low):
        for g in (m.group(1), m.group(2)):
            val = _roman(g) if g else None
            if val and 5 <= val <= 21:
                out.append(Slot("century", float(val), text=m.group(0)))
        taken.append(m.span())
    for m in re.finditer(r"\b(?:secolo|sec\.)\s+([xvi]{1,5})\b", low):
        val = _roman(m.group(1))
        if val and 5 <= val <= 21:
            out.append(Slot("century", float(val), text=m.group(0)))
    # years (and round years used as centuries: "sin dal 1200", "meta del 1200")
    for m in YEAR.finditer(low):
        if not free(*m.span()):
            continue
        y = int(m.group(1))
        out.append(Slot("year", float(y), text=m.group(0)))
        taken.append(m.span())
        if y % 100 == 0 and re.search(r"(dal|del|nel|sin dal|meta del|fin dal|since the|in the)\s*$", low[max(0, m.start() - 12):m.start()]):
            out.append(Slot("century", float(y // 100 + 1), text=m.group(0)))
    # quantities with a unit
    for m in list(_QTY.finditer(low)) + list(_QTY_PRE.finditer(low)):
        num = _parse_number(m.group("num"), lang)
        if num is None or not free(*m.span("num")):
            continue
        if "unit" in m.groupdict() and m.group("unit"):
            utext = m.group("unit")
            cls, mult = next((c, k) for rx, c, k in _UNITS if re.fullmatch(rx, utext, re.I))
        else:
            idx = next(i for i in range(len(_UNITS)) if m.group(f"u{i}"))
            cls, mult, utext = _UNITS[idx][1], _UNITS[idx][2], m.group(f"u{idx}")
        if m.group("num") in ("un", "uno", "una", "one", "sei") and cls not in ("length_m", "mass_kg"):
            continue                                              # articles / "sei" are not counts
        pre = low[max(0, m.start() - 16):m.start()]
        mod = next((name for rx, name in _MOD if re.search(rf"(?:{rx})\s*(?:i\s|the\s|a\s)?$", pre)), "")
        # "dieci atleti ... per ogni terziere" is a figure per group, not a total: it must never be compared with "trenta atleti"
        dist = _DISTRIBUTIVE.search(low[m.end():m.end() + 48])
        if dist and cls.startswith("count_") and not re.search(rf"[,;:(]|\b(?:{_NUM})\b", low[m.end():m.end() + dist.start()]):
            cls += "_per_group"
        out.append(Slot("quantity", round(num * mult, 4), cls, mod, text=(pre.split()[-1] + " " if mod and pre.split() else "") + m.group(0)))
        taken.append(m.span("num"))
    # remaining bare numbers (ordinal markers and list numbers are ignored)
    for m in re.finditer(rf"(?<![\w.,/-])({_NUM})(?![\w/]|[.,]\d|\s?(?:ª|°|º))", low):
        if free(*m.span()):
            num = _parse_number(m.group(1), lang)
            if num is not None and not (num < 3 and "." not in m.group(1)):
                out.append(Slot("number", num, text=m.group(0)))
    return list(dict.fromkeys(out))


def _compatible(a: Slot, b: Slot) -> bool:
    """Are two quantities of the same class compatible (allowing 'circa', 'oltre', 'meno di')?"""
    x, y = float(a.value), float(b.value)
    for p, q in ((a, b), (b, a)):
        if p.modifier == "gt" and float(q.value) < float(p.value) * 0.98 and q.modifier != "gt":
            return False
        if p.modifier == "lt" and float(q.value) > float(p.value) * 1.02 and q.modifier != "lt":
            return False
    if "gt" in (a.modifier, b.modifier) or "lt" in (a.modifier, b.modifier):
        return True
    tol = 0.12 if "approx" in (a.modifier, b.modifier) else 0.011
    return abs(x - y) <= tol * max(abs(x), abs(y), 1e-9)


def compare(claim: list[Slot], passage: list[Slot]) -> dict:
    """Check every slot of the claim against the passage. Returns matched / missing / conflicting slots."""
    p_years = {s.value for s in passage if s.type == "year"}
    p_cent = {s.value for s in passage if s.type == "century"}
    p_dates = {s.value for s in passage if s.type == "date"}
    p_ed = {s.value for s in passage if s.type == "edition"}
    p_qty = [s for s in passage if s.type == "quantity"]
    p_all = {float(s.value) for s in passage if s.type in ("year", "edition", "quantity", "number")}
    matched, missing, conflicts = [], [], []
    for s in claim:
        if s.type == "year":
            if s.value in p_years:
                matched.append(s)
            else:
                missing.append(s)
                if p_years:
                    conflicts.append({"claim": s.label(), "passage": sorted(int(y) for y in p_years), "kind": "year_differs"})
        elif s.type == "century":
            lo = (s.value - 1) * 100
            if s.value in p_cent or any(lo <= y < lo + 100 for y in p_years):
                matched.append(s)
            else:
                missing.append(s)
                if p_cent:
                    conflicts.append({"claim": s.label(), "passage": [f"century {int(c)}" for c in sorted(p_cent)], "kind": "century_differs"})
        elif s.type == "date":
            if s.value in p_dates:
                matched.append(s)
            else:
                missing.append(s)
                if p_dates:
                    conflicts.append({"claim": s.label(), "passage": [f"{d[0]} {_MONTH_NAMES[d[1] - 1]}" for d in sorted(p_dates, key=lambda d: (d[1], d[0]))], "kind": "date_differs"})
        elif s.type == "edition":
            if s.value in p_ed or s.value in p_all:
                matched.append(s)
            else:
                missing.append(s)
                if p_ed:
                    conflicts.append({"claim": s.label(), "passage": sorted(int(e) for e in p_ed), "kind": "edition_differs"})
        elif s.type == "quantity":
            same = [q for q in p_qty if q.unit == s.unit]
            if any(_compatible(s, q) for q in same):
                matched.append(s)
            elif same:
                missing.append(s)
                conflicts.append({"claim": s.label(), "passage": [q.label() for q in same], "kind": "quantity_differs", "strong": True})
            elif float(s.value) in p_all:
                matched.append(s)
            else:
                missing.append(s)
        else:
            (matched if float(s.value) in p_all else missing).append(s)
    return {"matched": matched, "missing": missing, "conflicts": conflicts}


def slots_json(slots: list[Slot]) -> list[dict]:
    return [dict(asdict(s), label=s.label()) for s in slots]
