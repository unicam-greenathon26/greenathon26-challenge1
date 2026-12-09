"""Stage 4 - named entity recognition and entity linking.

Two layers, kept distinguishable:
  * `gazetteer` - curated name variants (data/curated/entity_aliases.json) plus names taken from
    structured records (race winners, rosters). High precision, bilingual.
  * `spacy`     - statistical NER (Italian and English models) for people, places and organisations
    that the gazetteer does not know. Lower precision, so these are marked as machine-detected.
"""
from __future__ import annotations
import re
from collections import defaultdict
from functools import lru_cache

from . import config
from .util import fold, read_json, read_jsonl, write_jsonl

_SPACY_LABELS = {"PER": "person", "PERSON": "person", "LOC": "place", "GPE": "place", "FAC": "place", "ORG": "organization"}
_GENERIC = {"association", "festival association", "patron saint", "santo patrono", "venanzio", "venantius", "valentino", "cathedral",
            "cattedrale", "duomo", "etra", "statuta", "red book", "bonfire", "falo", "great bonfire", "vici", "sacchi", "giori", "clodio",
            "poletti", "crivelli", "tiepolo", "vergelli", "muralto", "sossanta", "di mezzo", "de mezzo", "san filippo", "san francesco",
            "san domenico", "giulio cesare", "giovanni maria", "camerino", "national catalogue", "unicam", "iccd", "visse"}


_NER_STOP = {"associazione", "comune", "italia", "italy", "marche", "medioevo", "rinascimento", "santo", "signori", "giovani", "corsa",
             "spada", "palio", "terziero", "europe", "europa", "stato", "arti maggiori", "arti minori", "priori", "podesta"}


class Gazetteer:
    def __init__(self, extra_people: dict[str, str] | None = None):
        data = read_json(config.CURATED / "entity_aliases.json")
        self.entities = {e["entity_id"]: dict(e) for e in data["entities"]}
        for name, role in (extra_people or {}).items():
            eid = "PERSON_" + fold(name).upper().replace(" ", "_")
            if not any(fold(name) in {fold(a) for a in [e["name"], *e["aliases"]]} for e in self.entities.values()):
                self.entities[eid] = {"entity_id": eid, "type": "person", "name": name, "aliases": [], "from": role}
        self.alias_to_id: dict[str, str] = {}
        for e in self.entities.values():
            for a in [e["name"], *e["aliases"]]:
                self.alias_to_id.setdefault(fold(a), e["entity_id"])
        keys = sorted(self.alias_to_id, key=len, reverse=True)
        self._rx = re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(k) for k in keys if k) + r")(?![a-z0-9])")

    def find(self, text: str) -> list[dict]:
        """Longest-match entity mentions in `text` (accent/case-insensitive)."""
        folded, out = fold(text), {}
        for m in self._rx.finditer(folded):
            eid = self.alias_to_id[m.group(1)]
            generic = m.group(1) in _GENERIC
            if eid not in out:
                e = self.entities[eid]
                out[eid] = {"entity_id": eid, "name": e["name"], "type": e["type"], "matched": m.group(1), "method": "gazetteer", "generic": generic}
            elif out[eid]["generic"] and not generic:          # a specific spelling outranks a generic one
                out[eid].update(matched=m.group(1), generic=False)
        return list(out.values())

    def names_of(self, entity_id: str) -> list[str]:
        """Specific spellings of an entity (its name and aliases, without generic words such as 'cathedral')."""
        e = self.entities.get(entity_id) or {}
        return [a for a in [e.get("name", ""), *e.get("aliases", [])] if a and fold(a) not in _GENERIC]

    def ids(self, text: str, specific_only: bool = False) -> set[str]:
        return {m["entity_id"] for m in self.find(text) if not (specific_only and m["generic"])}


@lru_cache(maxsize=1)
def gazetteer() -> Gazetteer:
    people: dict[str, str] = {}
    for r in read_jsonl(config.RAW_OFFICIAL / "race_results.jsonl"):
        if r.get("sword_winner"):
            people[r["sword_winner"]] = "Spada winner (official results table)"
    tables = read_json(config.PROCESSED / "booklet_tables.json", {}) or {}
    for r in tables.get("rosters", []):
        for n in r["names"]:
            people.setdefault(n, f"listed in the 2026 booklet roster ({r['event']})")
    for r in tables.get("archers_results", []):
        m = re.match(r"([A-ZÀ-Ý][\w’']+(?: [A-ZÀ-Ý][\w’']+)+)\s*\(", r.get("winner") or "")
        if m:
            people.setdefault(m.group(1), "archers' palio winner (2026 booklet table)")
    return Gazetteer(people)


def annotate(units: list[dict], use_spacy: bool = True) -> list[dict]:
    """Attach entity mentions to every unit and write the entity registry (entities.jsonl)."""
    from . import models
    gz = gazetteer()
    registry: dict[str, dict] = {}

    def reg(eid, name, typ, method, unit):
        r = registry.setdefault(eid, {"entity_id": eid, "name": name, "type": typ, "method": method, "mentions": 0,
                                      "source_ids": set(), "unit_ids": [], "aliases": gz.entities.get(eid, {}).get("aliases", []),
                                      "not_in_corpus": gz.entities.get(eid, {}).get("not_in_corpus", False),
                                      "from": gz.entities.get(eid, {}).get("from")})
        r["mentions"] += 1
        r["source_ids"].add(unit["source_id"])
        if len(r["unit_ids"]) < 40:
            r["unit_ids"].append(unit["unit_id"])

    by_lang = defaultdict(list)
    for u in units:
        u["entities"] = [{k: m[k] for k in ("entity_id", "name", "type", "method")} for m in gz.find(u["context"] + " . " + u["text"])
                         if not (m["generic"] and m["matched"] in ("association", "etra", "statuta", "red book", "bonfire", "falo"))]
        skip = u["collection"] != config.COLLECTION_KNOWLEDGE or u["representation"] not in ("verbatim_text", "curated_paraphrase", "authentic_caption") \
            or "advertising" in u["epistemic"] or "credits_colophon" in u["epistemic"]
        if use_spacy and not skip and u["lang"] in config.SPACY_MODELS:
            by_lang[u["lang"]].append(u)
    for lang, us in by_lang.items():
        nlp = models.spacy_nlp(lang)
        for u, doc in zip(us, nlp.pipe([x["text"] for x in us], batch_size=32)):
            known = {fold(e["name"]) for e in u["entities"]} | {fold(a) for e in u["entities"] for a in gz.entities[e["entity_id"]]["aliases"]}
            for ent in doc.ents:
                typ = _SPACY_LABELS.get(ent.label_)
                name = ent.text.strip(" .,;:’'\"“”()")
                key = fold(name)
                if not typ or len(key) < 4 or key in known or key in gz.alias_to_id or not name[:1].isupper():
                    continue
                if re.search(r"[\d·→/|:]", name) or key in _NER_STOP or (typ == "person" and " " not in key):
                    continue
                if any(key in k or k in key for k in known):
                    continue
                eid = f"NER_{typ.upper()}_{key.upper().replace(' ', '_')}"[:80]
                if eid not in {e["entity_id"] for e in u["entities"]}:
                    u["entities"].append({"entity_id": eid, "name": name, "type": typ, "method": "spacy"})
    for u in units:
        for e in u["entities"]:
            reg(e["entity_id"], e["name"], e["type"], e["method"], u)
    rows = []
    for r in sorted(registry.values(), key=lambda r: (-r["mentions"], r["entity_id"])):
        r["source_ids"] = sorted(r["source_ids"])
        rows.append({k: v for k, v in r.items() if v not in (None, [], False)})
    write_jsonl(config.PROCESSED / "entities.jsonl", rows)
    return rows


# ----------------------------------------------------------------------------- name checking
_CAP = re.compile(r"(?<![.!?]\s)(?<!^)\b([A-ZÀ-Ý][a-zà-ÿ’']{2,}(?:\s(?:d[aei]l?l?[ao]?|de|di|da|of|the|in|e|and|von)?\s?[A-ZÀ-Ý][a-zà-ÿ’']+)*)")
_NOT_NAMES = {"the", "il", "la", "le", "lo", "gli", "its", "their", "this", "that", "these", "those", "according", "in", "on", "nel", "nella",
              "may", "maggio", "sunday", "domenica", "italian", "english", "renaissance", "medieval", "middle", "ages", "roman", "romanesque",
              "corinthian", "franciscan", "dominican", "catholic", "pope", "saint", "san", "santa", "church", "palace", "piazza", "square",
              "duke", "lord", "lady", "cardinal", "palio", "spada", "sword", "race", "corsa", "terziero", "terzieri", "january", "october",
              "ottobre", "april", "june", "july", "december", "monday", "europe", "italy", "italia", "marche", "christian", "edition",
              # dates are checked as dates, never as names
              "february", "march", "august", "september", "november", "gennaio", "febbraio", "marzo", "aprile", "giugno", "luglio", "agosto",
              "settembre", "novembre", "dicembre", "tuesday", "wednesday", "thursday", "friday", "saturday", "lunedi", "martedi", "mercoledi",
              "giovedi", "venerdi", "sabato", "lent", "easter", "quaresima", "pasqua",
              # institutional nouns that English capitalises in titles
              "order", "ordine", "poor", "monastery", "monastero", "convent", "archive", "archivio", "state", "stato", "ministry", "ministero",
              "culture", "section", "sezione", "register", "council", "museum", "library", "university", "chapel", "abbess", "bishop",
              "archbishop", "prince", "princess", "blessed", "beata", "holy", "father", "sister", "brother", "mass", "homily", "feast"}

# The same name written in English and in Italian. Used only to avoid calling a name "missing" when the passage has it in the other language.
_NAME_EQUIV = [{"gregory", "gregorio"}, {"clare", "chiara"}, {"clares", "clarisse"}, {"benedict", "benedetto"}, {"julius", "giulio"},
               {"caesar", "cesare"}, {"alexander", "alessandro"}, {"leo", "leone"}, {"john", "giovanni"}, {"paul", "paolo"}, {"peter", "pietro"},
               {"francis", "francesco"}, {"dominic", "domenico"}, {"anthony", "antonio"}, {"mary", "maria"}, {"venantius", "venanzio"},
               {"baptist", "battista"}, {"rome", "roma"}, {"milan", "milano"}, {"florence", "firenze"}, {"naples", "napoli"}, {"venice", "venezia"},
               {"cathedral", "cattedrale"}, {"vatican", "vaticano"}, {"macerata"}, {"sixtus", "sisto"}, {"james", "giacomo"}, {"andrew", "andrea"}]
_EQUIV = {w: grp for grp in _NAME_EQUIV for w in grp}


def name_tokens(text: str) -> set[str]:
    """Folded tokens of proper names in `text` that are NOT covered by a gazetteer entity."""
    gz = gazetteer()
    covered = " ".join(m["matched"] for m in gz.find(text))
    out = set()
    for i, sent in enumerate(re.split(r"(?<=[.!?])\s+", text)):
        words = sent.split()
        for j, w in enumerate(words):
            core = w.strip(".,;:!?()[]«»“”\"'’")
            if j == 0 or len(core) < 4 or not core[:1].isupper() or not core[1:].islower():
                continue
            f = fold(core)
            if f in _NOT_NAMES or f in covered.split():
                continue
            out.add(f)
    return out


def check_names(claim: str, passage: str, context: str = "") -> dict:
    """Do the named people/places/things of the claim occur in the passage?

    Gazetteer entities are compared by id (so 'Saint Venantius' matches 'San Venanzio'); other
    capitalised names must literally occur in the passage.
    """
    gz = gazetteer()
    c_ents = gz.find(claim)
    p_ids = gz.ids(context + " . " + passage)
    p_fold = fold(context + " " + passage)
    # the gazetteer keeps the longest match, so "Basilica di San Venanzio" hides the saint's own name: accept the name as written
    missing_e = [m for m in c_ents if m["entity_id"] not in p_ids and f" {fold(m['matched'])} " not in f" {p_fold} "
                 and not any(f" {fold(a)} " in f" {p_fold} " for a in gz.names_of(m["entity_id"]) if len(a) >= 6)]
    p_tok = set(p_fold.split())
    missing_n = sorted(t for t in name_tokens(claim) if t not in p_tok and not (_EQUIV.get(t, set()) & p_tok))
    total = len(c_ents) + len(name_tokens(claim))
    return {"entities_in_claim": [m["entity_id"] for m in c_ents], "missing_entities": [m["name"] for m in missing_e],
            "missing_specific_entities": [m["name"] for m in missing_e if not m["generic"]], "missing_names": missing_n,
            "coverage": 1.0 if total == 0 else round(1 - (len(missing_e) + len(missing_n)) / total, 3)}
