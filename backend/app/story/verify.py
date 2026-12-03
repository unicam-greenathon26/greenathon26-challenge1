"""Controllo dei fatti delle card PRIMA di mostrarle (anti-allucinazione).

1. Controlli deterministici (gratis, sempre):
   - una card informativa senza fonti valide non passa (salvo le card sui luoghi vicini OSM che nominano davvero un luogo dell'elenco);
   - le frasi in `evidence` devono comparire davvero nei chunk citati;
   - i numeri del testo (anni, quantità) devono comparire nei chunk citati.
2. Verifica LLM (se VERIFY_ANSWERS): un secondo modello confronta ogni card SOLO con le fonti che cita e
   la approva, la corregge togliendo le parti non supportate, oppure la scarta.

Una card scartata diventa "Non ne sono sicuro..." nella sua posizione: meglio ammettere di non sapere che inventare.
"""
import asyncio
import logging
import re
import unicodedata

from .. import llm
from ..config import settings

log = logging.getLogger("story.verify")

VERIFY_TIMEOUT = 25

VERIFY_SYSTEM = """Sei un verificatore di fatti rigoroso per una guida turistica. Ricevi delle CARD (testi brevi) e, per ognuna, le FONTI che cita.
Per ogni card controlla OGNI affermazione: nomi, numeri, date, colori, simboli, luoghi, chi ha fatto cosa, a quale soggetto si riferisce un fatto.
Un'affermazione è supportata solo se è scritta nelle FONTI di QUELLA card (anche con parole diverse o tradotta in un'altra lingua, ma con lo stesso significato).
NON è supportata se: non c'è nelle fonti; aggiunge dettagli (es. un numero preciso dove la fonte non lo dà); attribuisce a un soggetto ciò che la fonte dice di un altro (es. i colori di un terziere dati a un altro terziere); cambia un nome.
Le frasi di stile senza fatti ("Davanti a te", "Lo sapevi che...?", inviti a guardare o visitare) vanno bene.
Una card con TITOLO "Missione" è un invito per bambini a cercare o osservare qualcosa sul posto: è supportata solo se la cosa da cercare e i dettagli che dà (quanti, che forma, che colore, dove) sono scritti nelle fonti; se chiede di contare o osservare un dettaglio che le fonti non danno, va corretta ("fix") o scartata.
Per ogni card rispondi con:
- verdict "ok": tutto supportato;
- verdict "fix": qualcosa non è supportato ma il resto sì: in "body" riscrivi il testo TOGLIENDO solo le parti non supportate, senza aggiungere nulla, stessa lingua, stesso tono e stessa persona; in "title" il titolo (corretto se serve);
- verdict "drop": l'informazione principale non è supportata, oppure dopo aver tolto le parti false non resta nulla di utile.
In "unsupported" elenca SOLO le affermazioni NON supportate, massimo 12 parole ciascuna (lista vuota se è tutto ok). Non spiegare il ragionamento.
Se verdict è "ok" o "drop", lascia title e body come stringhe vuote.
Rispondi solo con JSON valido secondo lo schema."""

VERIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "cards": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "verdict": {"type": "string", "enum": ["ok", "fix", "drop"]},
                    "unsupported": {"type": "array", "items": {"type": "string"}},
                    "title": {"type": "string"},
                    "body": {"type": "string"},
                },
                "required": ["index", "verdict", "unsupported", "title", "body"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["cards"],
    "additionalProperties": False,
}

NUMBER_WORDS = re.compile(r"\d[\d.,]*")
NO_INFO_HINT = re.compile(
    r"(non (ne )?sono sicur|non ho (ancora )?(informazioni|dati|notizie|contenuti)|nessuna informazione|"
    r"not sure|(don['’]t|do not) have (any |enough )?(verified |reliable )?(information|data|details)|"
    r"no (verified|reliable) information|i don['’]t know|non lo so)", re.I)


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def evidence_found(quote: str, sources_norm: list[str]) -> bool:
    """La citazione compare (quasi) letteralmente in una delle fonti?"""
    q = _norm(quote)
    if len(q) < 8:
        return False
    if any(q in s for s in sources_norm):
        return True
    words = q.split()
    if len(words) < 5:
        return False
    # tolleranza: almeno il 90% delle parole consecutive a gruppi di 3 presenti in una fonte
    grams = [" ".join(words[i:i + 3]) for i in range(len(words) - 2)]
    return any(sum(g in s for g in grams) / len(grams) >= 0.9 for s in sources_norm)


def _numbers(text: str) -> set[str]:
    out = set()
    for m in NUMBER_WORDS.findall(text or ""):
        n = re.sub(r"[.,](?=\d{3}\b)", "", m).rstrip(".,")  # 1.300 -> 1300
        if len(n.replace(",", "").replace(".", "")) >= 2:  # le cifre singole sono spesso "tre", "3 card"...
            out.add(n)
    return out


def missing_numbers(body: str, sources: list[str]) -> set[str]:
    have = set()
    for s in sources:
        have |= _numbers(s)
    return {n for n in _numbers(body) if n not in have}


def is_no_info(card: dict) -> bool:
    return bool(NO_INFO_HINT.search(f"{card.get('title', '')} {card.get('body', '')}"))


def mentions_nearby(body: str, nearby: list[dict]) -> bool:
    b = _norm(body)
    return any(_norm(n["name"]) and _norm(n["name"]) in b for n in nearby or [])


def _source_text(c: dict) -> str:
    return f"{c.get('heading') or c.get('title') or ''}\n{c['content']}"


def precheck(cards: list[dict], chunks_by_id: dict[int, dict], nearby: list[dict] | None) -> list[dict]:
    """Aggiunge a ogni card `status`: 'ok' | 'check' (da verificare con l'LLM) | 'nearby' | 'noinfo' | 'reject',
    e `problems` (note per il verificatore)."""
    for card in cards:
        card["problems"] = []
        ids = card["source_ids"]
        if not ids:
            if card.get("uses_nearby") and mentions_nearby(card["body"], nearby):
                card["status"] = "nearby"
            elif is_no_info(card):
                card["status"] = "noinfo"
            else:
                card["status"] = "reject"
                log.warning("card senza fonti scartata: %r", card["title"])
            continue
        srcs = [_source_text(chunks_by_id[i]) for i in ids]
        srcs_norm = [_norm(s) for s in srcs]
        ev = [e for e in card.get("evidence") or [] if isinstance(e, str) and e.strip()]
        found = sum(evidence_found(e, srcs_norm) for e in ev)
        if ev and found < len(ev):
            card["problems"].append(f"{len(ev) - found} citazioni su {len(ev)} non si trovano nelle fonti")
        if (not ev or found == 0) and card.get("kind") != "mission":  # la missione non ha citazioni
            card["problems"].append("nessuna citazione verificabile")
        miss = missing_numbers(card["body"] + " " + card["title"], srcs)
        if miss:
            card["problems"].append("numeri non presenti nelle fonti: " + ", ".join(sorted(miss)))
        card["status"] = "check"
    return cards


async def _llm_verify(cards: list[dict], chunks_by_id: dict[int, dict]) -> dict[int, dict] | None:
    todo = [(i, c) for i, c in enumerate(cards) if c["status"] == "check"]
    if not todo:
        return {}
    parts = []
    for i, c in todo:
        parts.append(f"### CARD {i}\nTITOLO: {c['title']}\nTESTO: {c['body']}")
        if c["problems"]:
            parts.append("ATTENZIONE (controllo automatico): " + "; ".join(c["problems"]))
        parts.append("FONTI DI QUESTA CARD:")
        for sid in c["source_ids"]:
            parts.append(f"<fonte id=\"{sid}\">\n{_source_text(chunks_by_id[sid])}\n</fonte>")
        parts.append("")
    try:
        raw = await asyncio.wait_for(
            llm.chat_json(VERIFY_SYSTEM, "\n".join(parts), VERIFY_SCHEMA, temperature=0.0), VERIFY_TIMEOUT)
    except Exception as e:
        log.warning("verifica LLM non riuscita: %r", e)
        return None
    out = {}
    for r in raw.get("cards") or []:
        if isinstance(r, dict) and isinstance(r.get("index"), int):
            out[r["index"]] = r
    return out


async def verify(cards: list[dict], chunks: list[dict], nearby: list[dict] | None) -> list[dict]:
    """Ritorna le stesse card con `verdict`: 'keep' | 'drop', e title/body eventualmente corretti."""
    by_id = {c["id"]: c for c in chunks}
    precheck(cards, by_id, nearby)
    results = await _llm_verify(cards, by_id) if settings.verify_answers else None

    for i, card in enumerate(cards):
        st = card["status"]
        if st in ("nearby", "noinfo"):
            card["verdict"] = "keep"
            continue
        if st == "reject":
            card["verdict"] = "drop"
            continue
        hard_problem = any(p.startswith(("nessuna citazione", "numeri")) for p in card["problems"])
        r = (results or {}).get(i)
        if r is None:
            # verificatore spento o fallito: decidono solo i controlli automatici
            card["verdict"] = "drop" if hard_problem else "keep"
        elif r["verdict"] == "drop":
            card["verdict"] = "drop"
        elif r["verdict"] == "fix":
            body = (r.get("body") or "").strip()
            srcs = [_source_text(by_id[s]) for s in card["source_ids"]]
            if len(body.split()) < 5 or missing_numbers(body, srcs):
                card["verdict"] = "drop"
            else:
                card["title"] = (r.get("title") or card["title"]).strip() or card["title"]
                card["body"] = body
                card["verdict"] = "keep"
        else:  # ok
            card["verdict"] = "drop" if card["problems"] and any(p.startswith("numeri") for p in card["problems"]) else "keep"
        if card["verdict"] == "drop" or (r and r["verdict"] == "fix"):
            log.warning("verifica card %r: %s %s %s", card["title"], card["verdict"],
                        (r or {}).get("unsupported"), card["problems"])
    return cards
