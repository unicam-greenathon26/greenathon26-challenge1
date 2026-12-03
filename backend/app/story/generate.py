"""Flusso start/ask: geo + retrieval ibrido + LLM + verifica dei fatti + salvataggio in `stories`."""
import asyncio
import logging
import re
import uuid
from urllib.parse import urlparse

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from .. import llm, retrieve
from ..config import settings
from ..db import get_conn
from ..models import (
    AskResponse, Card, Image, Nearby, Place, Section, Source, StoryFull,
    StoryStartRequest, StoryStartResponse,
)
from . import geo, prompts, verify
from . import images as story_images

log = logging.getLogger("story.generate")

# Retrieval ibrido + reranker: le soglie di pertinenza stanno in retrieve.py (RERANK_KEEP / RERANK_ANSWER).
K_CHUNKS = 8

MAX_TITLE_WORDS = 8   # il prompt chiede 6, tolleranza
MAX_BODY_WORDS = {"adult": 70, "kids": 40}   # il prompt chiede 60 / 30, tolleranza
MAX_MISSION_WORDS = 30
CHUNK_CHARS = 1600    # testo massimo di un chunk nel prompt (i chunk v3 sono ~900, max 1400)

# domande che dipendono dal luogo o dalla domanda precedente
DEICTIC = re.compile(r"\b(qui|qua|questo|questa|questi|queste|quest'|lì|là|here|this|these|that)\b", re.I)
ANAPHORIC = re.compile(r"\b(su[oaie]|loro|esso|essa|ci|ne|lo|la|li|le|its|their|it|they|them)\b", re.I)

START_POSITIONS = ["left", "right_top", "right_bottom"]
START_KINDS = ["storia", "da_vedere", "da_fare"]
ASK_KINDS = {"storia", "da_vedere", "da_fare", "curiosita", "info"}

# ---------- lingua della risposta = lingua della domanda ----------
# Italiano e inglese si riconoscono qui da parole che le altre lingue non hanno (servono anche per i testi fissi);
# per le altre lingue, o se non si capisce, decide il modello leggendo il messaggio. Senza testo dell'utente (solo GPS) si risponde in inglese, la lingua dell'interfaccia.
_IT_WORDS = set("""il gli di del dello della dei degli delle che chi cosa cos come dove dov quando perché perche quale
qual quali quanto quanti è sono era erano può posso possiamo nel nella nei nelle sul sulla più anche qui qua vicino
vedere fare mangiare visitare parlami dimmi raccontami chiesa chiese città oggi""".split())
_EN_WORDS = set("""the of what who whom whose where when why how which is are am were can could do does did my you your
this that these those there here and not about tell show see visit with from""".split())
FIXED = {
    "en": {
        "unsure_title": "I'm not sure",
        "unsure_body": "I couldn't find reliable information about this in my verified sources, and I'd rather not "
                       "guess. Try asking in another way, or ask me something else about Camerino.",
        "start_titles": ["The story", "What to see", "What to do"],
        "questions": ["What is the history of Camerino?", "What can I visit in Camerino?",
                      "What is the Corsa alla Spada?"],
    },
    "it": {
        "unsure_title": "Non ne sono sicuro",
        "unsure_body": "Non ho trovato informazioni affidabili su questo nelle mie fonti verificate e preferisco non "
                       "tirare a indovinare. Prova a chiederlo in un altro modo, oppure chiedimi altro su Camerino.",
        "start_titles": ["La storia", "Cosa vedere", "Cosa fare"],
        "questions": ["Qual è la storia di Camerino?", "Cosa posso visitare a Camerino?",
                      "Che cos'è la Corsa alla Spada?"],
    },
}


def _lang(text: str | None) -> str | None:
    """'it' o 'en' se il testo è chiaramente in una delle due, altrimenti None."""
    words = re.findall(r"[a-zà-ÿ]+", (text or "").lower())
    it = sum(w in _IT_WORDS for w in words)
    en = sum(w in _EN_WORDS for w in words)
    if it > en:
        return "it"
    if en > it:
        return "en"
    return None


def _fixed(lang_hint: str | None) -> dict:
    return FIXED["it" if _lang(lang_hint) == "it" else "en"]


def _lang_rule(message: str) -> str:
    which = {"it": "italiano", "en": "inglese"}.get(_lang(message)) \
        or "la stessa lingua in cui è scritto il MESSAGGIO DELL'UTENTE (se non si capisce, inglese)"
    return (f"\nLINGUA DELLA RISPOSTA: {which}. Scrivi title, body, mission e suggested_questions in questa lingua, "
            "traducendo i fatti dai DOCUMENTI se serve (evidence resta copiata parola per parola dai documenti).")


# ---------- helper LLM / retrieval (errori -> HTTP 502) ----------

def _bad_gateway(what: str, e: Exception) -> HTTPException:
    return HTTPException(502, f"{what}: {type(e).__name__}: {e}"[:600])


def _need_key():
    if not settings.api_key:
        raise HTTPException(502, "API key missing: set OPENAI_API_KEY (or OPENROUTER_API_KEY) in .env and restart the backend.")


async def _retrieve(query: str, mode: str, exclude_urls: set[str] = frozenset()) -> tuple[list[dict], list[dict], bool]:
    """Chunk pertinenti (ibrido + reranker), immagini candidate per il prompt e `answerable`
    (False = la fonte migliore è troppo poco pertinente: bisogna dire che non si è sicuri)."""
    _need_key()
    try:
        res = await retrieve.hybrid_search(query, K_CHUNKS, mode == "kids")
        vec = res["vec"]  # riusato per scegliere le immagini
    except Exception as e:
        raise _bad_gateway("Retrieval error", e)
    chunks = res["chunks"]
    for c in chunks:
        c["content"] = c["content"][:CHUNK_CHARS]
    images = await story_images.candidates(vec, chunks, set(exclude_urls)) if chunks else []
    return chunks, images, res["answerable"]


def _ask_query(question: str, place: dict | None, sections: list[dict]) -> str:
    """La domanda da cercare. Il nome del luogo si aggiunge solo se la domanda lo richiama ("questa chiesa"):
    aggiungerlo sempre sposta la ricerca sul luogo e lontano dalla domanda ("terzieri | Piazza Cavour")."""
    q = question
    prev = next((s.get("question") for s in reversed(sections) if s.get("question")), None)
    if prev and len(question.split()) <= 6 and ANAPHORIC.search(question):
        q = f"{prev} {question}"  # "e i loro colori?" -> "Cosa sono i terzieri? e i loro colori?"
    if place and DEICTIC.search(question):
        q = f"{q} ({place['name']})"
    return q


async def _chat(mode, task, schema, message, place, chunks, images, previous_titles=None, nearby=None) -> dict:
    _need_key()
    # si risponde nella lingua della domanda (i documenti restano in italiano)
    task += _lang_rule(message)
    user = prompts.build_user(task, message, place, chunks, images, previous_titles, nearby)
    try:
        return await llm.chat_json(prompts.system_for(mode), user, schema)
    except Exception as e:
        raise _bad_gateway("LLM error", e)


# ---------- validazione dell'output ----------

def _cut(text: str, max_words: int) -> str:
    words = str(text or "").split()
    return " ".join(words) if len(words) <= max_words else " ".join(words[:max_words]).rstrip(",;:") + "…"


def _clean_cards(raw: dict, valid_ids: set[int], mode: str) -> list[dict]:
    out = []
    for c in raw.get("cards") or []:
        if not isinstance(c, dict):
            continue
        title, body = _cut(c.get("title"), MAX_TITLE_WORDS), _cut(c.get("body"), MAX_BODY_WORDS[mode])
        if not title or not body:
            continue
        ids = []
        for i in c.get("source_ids") or []:
            if isinstance(i, int) and not isinstance(i, bool) and i in valid_ids and i not in ids:
                ids.append(i)
        out.append({"kind": c.get("kind"), "title": title, "body": body, "source_ids": ids,
                    "evidence": [str(e) for e in c.get("evidence") or [] if e],
                    "uses_nearby": bool(c.get("uses_nearby"))})
    return out


def _unsure_card(position: str, kind: str, lang_hint: str | None = None, title: str | None = None) -> Card:
    fixed = _fixed(lang_hint)
    return Card(position=position, kind=kind, title=title or fixed["unsure_title"], body=fixed["unsure_body"],
                source_ids=[])


async def _verified_cards(raw: dict, chunks: list[dict], mode: str, nearby: list[dict] | None) -> list[dict]:
    """Card pulite e passate dal controllo dei fatti (verify.py): ognuna ha `verdict` keep/drop."""
    cards = _clean_cards(raw, {c["id"] for c in chunks}, mode)
    # la missione (kids) si verifica come una card in più, contro tutte le fonti delle card
    mission = str(raw.get("mission") or "").strip() if mode == "kids" else ""
    all_ids = list(dict.fromkeys(i for c in cards for i in c["source_ids"]))
    if mission and all_ids:
        cards.append({"kind": "mission", "title": "Missione", "body": mission, "source_ids": all_ids,
                      "evidence": [], "uses_nearby": False})
    cards = await verify.verify(cards, chunks, nearby)
    raw["mission"] = None
    if cards and cards[-1]["kind"] == "mission":
        m = cards.pop()
        raw["mission"] = m["body"] if m["verdict"] == "keep" else None
    for c in cards:  # il verificatore può aver riscritto il testo
        c["title"], c["body"] = _cut(c["title"], MAX_TITLE_WORDS), _cut(c["body"], MAX_BODY_WORDS[mode])
    return cards


def _cited_chunks(cards: list[dict], chunks: list[dict]) -> list[dict]:
    ids = {i for c in cards if c.get("verdict") == "keep" for i in c["source_ids"]}
    return [c for c in chunks if c["id"] in ids]


def _clean_questions(raw: dict, lang_hint: str | None = None) -> list[str]:
    qs = []
    for q in raw.get("suggested_questions") or []:
        q = str(q).strip()
        if q and q not in qs:
            qs.append(q)
    qs = qs[:3]
    for g in _fixed(lang_hint)["questions"]:
        if len(qs) >= 2:
            break
        if g not in qs:
            qs.append(g)
    return qs


def _sources(cards: list[Card], chunks: list[dict]) -> list[Source]:
    by_id = {c["id"]: c for c in chunks}
    cited = []
    for card in cards:
        for i in card.source_ids:
            if i not in cited:
                cited.append(i)
    return [Source(id=i, title=by_id[i]["title"] or urlparse(by_id[i]["url"]).netloc, url=by_id[i]["url"])
            for i in cited]


def _build_section(raw: dict, cards: list[dict], chunks: list[dict], images: list[Image], question: str | None,
                   mode: str, lang_hint: str | None) -> Section:
    """cards = output di _verified_cards. Le card scartate diventano "non ne sono sicuro"."""
    out = []
    nearby_used = False
    if question is None:
        # prima sezione: sempre 3 card, posizioni e kind forzati
        for n in range(3):
            c = cards[n] if n < len(cards) else None
            if c and c["verdict"] == "keep" and c["source_ids"]:
                out.append(Card(position=START_POSITIONS[n], kind=START_KINDS[n], title=c["title"],
                                body=c["body"], source_ids=c["source_ids"]))
            else:
                out.append(_unsure_card(START_POSITIONS[n], START_KINDS[n], lang_hint,
                                        _fixed(lang_hint)["start_titles"][n]))
    else:
        kept = [c for c in cards if c["verdict"] == "keep"]
        if any(c["source_ids"] or c["status"] == "nearby" for c in kept):
            kept = [c for c in kept if c["source_ids"] or c["status"] == "nearby"]  # via i "non so" se c'è altro
        for n, c in enumerate(kept[:3]):
            kind = c["kind"] if c["kind"] in ASK_KINDS else "info"
            if c["status"] == "noinfo":
                out.append(_unsure_card(START_POSITIONS[n], "info", lang_hint))
            else:
                nearby_used = nearby_used or c["status"] == "nearby"
                out.append(Card(position=START_POSITIONS[n], kind=kind, title=c["title"], body=c["body"],
                                source_ids=c["source_ids"]))
        if not out:
            out.append(_unsure_card("left", "info", lang_hint))
    has_facts = any(c.source_ids for c in out)
    images = images if has_facts else []
    mission = _cut(raw.get("mission"), MAX_MISSION_WORDS) if mode == "kids" and raw.get("mission") and has_facts else None
    return Section(id=str(uuid.uuid4()), question=question, image=images[0] if images else None, images=images,
                   cards=out, suggested_questions=_clean_questions(raw, lang_hint), sources=_sources(out, chunks),
                   mission=mission or None, answered=has_facts or nearby_used)


def _empty_section(question: str | None, lang_hint: str | None = None) -> Section:
    """Nessuna fonte abbastanza pertinente: niente LLM, una sola card "non ne sono sicuro"."""
    return Section(id=str(uuid.uuid4()), question=question, image=None, cards=[_unsure_card("left", "info", lang_hint)],
                   suggested_questions=_fixed(lang_hint)["questions"],
                   sources=[], answered=False)


def _used_images(sections: list[dict]) -> set[str]:
    used = {s["image"]["url"] for s in sections if s.get("image")}
    return used | {i["url"] for s in sections for i in s.get("images") or []}


async def _answer(question: str, place: dict | None, sections: list[dict], mode: str, nearby) -> Section:
    """Una sezione che risponde a `question`. `nearby` = lista di dict, oppure un task che la restituisce
    (start con GPS: Overpass gira in parallelo al retrieval)."""
    used_images = _used_images(sections)
    previous_titles = [c["title"] for s in sections for c in s.get("cards", [])]
    retrieval = _retrieve(_ask_query(question, place, sections), mode, used_images)
    if isinstance(nearby, asyncio.Task):
        (chunks, images, answerable), nearby = await asyncio.gather(retrieval, nearby)
    else:
        chunks, images, answerable = await retrieval
    nearby = nearby or []
    if not answerable:
        # fonti troppo poco pertinenti: non si passano all'LLM (inventerebbe partendo da testi che parlano d'altro)
        log.info("domanda senza fonti affidabili (%r): rispondo 'non sono sicuro'", question)
        chunks, images = [], []
    if not chunks and not nearby:
        return _empty_section(question, question)
    raw = await _chat(mode, prompts.ask_task(mode), prompts.ask_schema(mode), question, place, chunks, images,
                      previous_titles, nearby)
    cards = await _verified_cards(raw, chunks, mode, nearby)
    cited = _cited_chunks(cards, chunks)
    gallery = []
    if cited:
        first = await story_images.choose(raw, images, cited, place, question, used_images)
        gallery = await story_images.gallery(first, images, cited, used_images)
    return _build_section(raw, cards, chunks, gallery, question, mode, question)


# ---------- DB ----------

def _insert_story(story_id: str, mode: str, place: Place | None, nearby: list[Nearby], section: Section):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO stories (id, mode, place, nearby, sections) VALUES (%s, %s, %s, %s, %s)",
            (story_id, mode, Jsonb(place.model_dump() if place else None),
             Jsonb([n.model_dump() for n in nearby]), Jsonb([section.model_dump(mode="json")])),
        )


def _append_section(story_id: str, section: Section, mode: str):
    with get_conn() as conn:  # append atomico: due ask concorrenti non si sovrascrivono
        conn.execute("UPDATE stories SET sections = sections || %s, mode = %s WHERE id = %s",
                     (Jsonb([section.model_dump(mode="json")]), mode, story_id))


def _load(story_id: str) -> dict:
    try:
        uid = uuid.UUID(story_id)
    except ValueError:
        raise HTTPException(404, "Storia non trovata")
    with get_conn() as conn:
        row = conn.execute("SELECT id, mode, place, nearby, sections FROM stories WHERE id = %s", (uid,)).fetchone()
    if not row:
        raise HTTPException(404, "Storia non trovata")
    return row


# ---------- flussi pubblici ----------

async def _nearby_capped(place: Place | None) -> list[Nearby]:
    """Overpass lento o giu': meglio nessun vicino che una risposta lenta (tetto di 5s dalla partenza)."""
    if not place:
        return []
    try:
        return await asyncio.wait_for(geo.nearby(place.lat, place.lon), 5)
    except asyncio.TimeoutError:
        return []


async def _start_with_question(question: str, req: StoryStartRequest) -> StoryStartResponse:
    """Prima sezione = risposta a una domanda libera. Il GPS, se c'è, dà il LUOGO e i luoghi vicini al prompt."""
    place = None
    if req.lat is not None and req.lon is not None:
        place = await geo.reverse(req.lat, req.lon) or Place(
            name="La tua posizione", display_name=f"{req.lat:.5f}, {req.lon:.5f}", lat=req.lat, lon=req.lon)

    async def nearby_dicts() -> list[dict]:
        found = await _nearby_capped(place)
        return [n.model_dump() for n in found if n.name.lower() != place.name.lower()]

    nearby_task = asyncio.create_task(nearby_dicts()) if place else []
    try:
        section = await _answer(question, place.model_dump() if place else None, [], req.mode, nearby_task)
    except BaseException:
        if isinstance(nearby_task, asyncio.Task):
            nearby_task.cancel()
        raise
    nearby = [Nearby(**n) for n in (nearby_task.result() if isinstance(nearby_task, asyncio.Task) else [])]

    story_id = str(uuid.uuid4())
    await asyncio.to_thread(_insert_story, story_id, req.mode, place, nearby, section)
    return StoryStartResponse(story_id=story_id, mode=req.mode, place=place, nearby=nearby, section=section)


async def start_story(req: StoryStartRequest) -> StoryStartResponse:
    question = (req.question or "").strip()
    if question:
        return await _start_with_question(question, req)
    text = (req.text or "").strip()
    has_coords = req.lat is not None and req.lon is not None
    if not text and not has_coords:
        raise HTTPException(422, "Indica almeno question, text oppure lat e lon")

    # luogo (Nominatim, veloce); poi luoghi vicini (Overpass, lento) in parallelo con l'embedding
    place = None
    if has_coords:
        place = await geo.reverse(req.lat, req.lon)
        if place is None:  # reverse fallito: teniamo comunque le coordinate dell'utente
            place = Place(name="La tua posizione", display_name=f"{req.lat:.5f}, {req.lon:.5f}",
                          lat=req.lat, lon=req.lon) if not text else None
    if place is None and text:
        place = await geo.search(text)

    mode = req.mode
    query = " | ".join(p for p in (text, place.name if place else "") if p) or "Camerino"
    place_d = place.model_dump() if place else None
    # i luoghi vicini non servono al prompt di start: partono in parallelo e li aspettiamo alla fine
    nearby_task = asyncio.create_task(_nearby_capped(place))
    try:
        # start: basta avere fonti sopra la soglia di tenuta (il luogo può essere una via poco documentata:
        # le card parlano dei luoghi vicini documentati); i fatti li controlla comunque verify.py
        chunks, images, _ = await _retrieve(query, mode)
        if not chunks:
            section = _empty_section(None, text)
        else:
            raw = await _chat(mode, prompts.start_task(mode), prompts.start_schema(mode), text or "I am here.",
                              place_d, chunks, images)
            cards = await _verified_cards(raw, chunks, mode, None)
            cited = _cited_chunks(cards, chunks)
            image = await story_images.choose(raw, images, cited, place_d, None, set())
            gallery = await story_images.gallery(image, images, cited, set())
            section = _build_section(raw, cards, chunks, gallery, None, mode, text)
    except BaseException:
        nearby_task.cancel()
        raise
    nearby = await nearby_task
    if place:
        nearby = [n for n in nearby if n.name.lower() != place.name.lower()]

    story_id = str(uuid.uuid4())
    await asyncio.to_thread(_insert_story, story_id, mode, place, nearby, section)
    return StoryStartResponse(story_id=story_id, mode=mode, place=place, nearby=nearby, section=section)


async def ask_story(story_id: str, question: str, mode: str | None = None) -> AskResponse:
    question = question.strip()
    if not question:
        raise HTTPException(422, "La domanda e' vuota")
    story = await asyncio.to_thread(_load, story_id)
    mode = mode or story["mode"] or "adult"
    section = await _answer(question, story["place"], story["sections"] or [], mode, story["nearby"] or [])
    await asyncio.to_thread(_append_section, story_id, section, mode)
    return AskResponse(section=section)


async def get_story(story_id: str) -> StoryFull:
    row = await asyncio.to_thread(_load, story_id)
    return StoryFull(story_id=str(row["id"]), mode=row["mode"] or "adult", place=row["place"],
                     nearby=row["nearby"] or [], sections=row["sections"] or [])
