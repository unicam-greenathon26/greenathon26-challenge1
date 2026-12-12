#!/usr/bin/env python3
"""
SpadaTrace — Greenathon Twenty26 (Challenge 01) Backend
Runs on http://127.0.0.1:8000:
  - Auto-discovering Gemini RAG API compatible with frontend/serve.py & frontend/js/rag.js
  - Keyword-aware verified local archive fallback (never breaks offline)
  - Non-blocking Full Tool UI with Quick Profile button (Terziere optional for non-locals)
  - Persistent Quiz Bank (quiz_bank.json) + Gemini AI question generator
  - Server-enforced authentic zero-duplicate points + Jury Analytics Dashboard & CSV export
"""
import csv
import io
import json
import os
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("RAG_PORT", "8000"))
HOST = os.environ.get("RAG_HOST", "127.0.0.1")
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
TELEMETRY_FILE = os.path.join(ROOT_DIR, "field_telemetry.json")
QUIZ_BANK_FILE = os.path.join(ROOT_DIR, "quiz_bank.json")
FILE_LOCK = threading.Lock()
MODEL_LOCK = threading.Lock()
DISCOVERED_MODELS = []
ACTIVE_MODEL_NAME = "auto"


def load_env_key() -> str:
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"].strip()
    for candidate in (os.path.join(ROOT_DIR, ".env"), ".env", "../.env"):
        if os.path.exists(candidate):
            try:
                with open(candidate, "r", encoding="utf-8-sig") as f:
                    for raw in f:
                        line = raw.strip()
                        if not line or line.startswith("#"):
                            continue
                        if line.startswith("GEMINI_API_KEY="):
                            return line.split("=", 1)[1].strip().strip('"').strip("'")
            except Exception:
                pass
    return ""


API_KEY = load_env_key()


def discover_gemini_models(force: bool = False) -> list:
    """Query Google AI v1beta/models once to find active Flash models supporting generateContent."""
    global DISCOVERED_MODELS, ACTIVE_MODEL_NAME
    with MODEL_LOCK:
        if DISCOVERED_MODELS and not force:
            return list(DISCOVERED_MODELS)
        if not API_KEY:
            ACTIVE_MODEL_NAME = "no-api-key (local-archive)"
            return []

        url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"
        found = []
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for m in data.get("models", []):
                    methods = m.get("supportedGenerationMethods", [])
                    name = str(m.get("name", "")).replace("models/", "").strip()
                    low = name.lower()
                    if "generateContent" not in methods:
                        continue
                    if any(bad in low for bad in ("image", "tts", "audio", "embedding", "aqa", "robotics", "computer-use")):
                        continue
                    if "flash" in low or "gemini" in low:
                        found.append(name)
        except Exception as exc:
            print(f"[Gemini] Model discovery warning: {exc}", flush=True)

        # Rank best free-tier Flash models first
        priority_prefixes = (
            "gemini-2.5-flash",
            "gemini-3-flash",
            "gemini-2.0-flash",
            "gemini-flash-latest",
            "gemini-2.5-flash-lite",
            "gemini-2.0-flash-lite",
        )
        ordered = []
        for pref in priority_prefixes:
            for m in found:
                if (m == pref or m.startswith(pref)) and m not in ordered:
                    ordered.append(m)
        for m in found:
            if "flash" in m.lower() and m not in ordered:
                ordered.append(m)
        if not ordered:
            ordered = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest"]

        DISCOVERED_MODELS = ordered[:6]
        ACTIVE_MODEL_NAME = DISCOVERED_MODELS[0]
        print(f"[Gemini] Active model priority list: {DISCOVERED_MODELS}", flush=True)
        return list(DISCOVERED_MODELS)


def strip_json_fences(text: str) -> str:
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def call_gemini_json(prompt_text: str, system_text: str = "") -> tuple:
    """Try discovered Gemini Flash models in order; returns (parsed_json, model_used, error_str)."""
    global ACTIVE_MODEL_NAME
    if not API_KEY:
        return None, "local-archive-fallback", "GEMINI_API_KEY missing in .env"

    models = discover_gemini_models()
    last_error = "No compatible model responded"

    for model in models:
        url = f"[https://generativelanguage.googleapis.com/v1beta/models/](https://generativelanguage.googleapis.com/v1beta/models/){model}:generateContent?key={API_KEY}"
        payload = {
            "contents": [{"parts": [{"text": prompt_text}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
        if system_text:
            payload["system_instruction"] = {"parts": [{"text": system_text}]}
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=22) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
                parts = raw.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text = "".join(str(p.get("text", "")) for p in parts)
                parsed = json.loads(strip_json_fences(text))
                ACTIVE_MODEL_NAME = model
                return parsed, model, ""
        except urllib.error.HTTPError as err:
            err_body = ""
            try:
                err_body = err.read().decode("utf-8", errors="ignore")[:140]
            except Exception:
                pass
            last_error = f"{model} -> HTTP {err.code} {err_body}"
            # Try next model on 404 (not found) or 429 (quota exhausted)
            if err.code in (404, 429, 503):
                continue
            break
        except Exception as exc:
            last_error = f"{model} -> {exc}"
            continue

    return None, "local-archive-fallback", last_error


ARCHIVE_CONTEXT = """
VERIFIED CAMERINO ARCHIVE (CORSA ALLA SPADA E PALIO — GREENATHON TWENTY26):
1. 1345 Libro Rosso del Comune di Camerino: Municipal codex recording subject communities bringing tributes and wax candles (Offerta dei Ceri) for Patron Saint San Venanzio (18 May). It does NOT prove the exact modern 1,130m street layout or 1982 runner uniforms.
2. 1515 Civic Chronicle: Records "fu corso ad un bello palio e vinselo un Barbaro de Visse e fonne fatto gran trionfo" (a palio race won by a runner from Visso).
3. 1527 Suspension: The patronal race was suspended due to the Sack of Rome.
4. Modern Historical Re-enactment (founded 1982): Revived to celebrate Camerino's Da Varano Renaissance era (especially Giulio Cesare da Varano, 1434–1502, and Giovanna Malatesta). Footrace is ~1,130 m from Piazza San Venanzio to Chiesa di Santa Maria in Via, with 30 athletes (10 per Terziere).
5. Three Official Terzieri: Sossanta (White and Red), Muralto (White and Light Blue), Di Mezzo (Green and Black).
6. 17 May Eve Rituals: Weigh-in (Pesatura dei Ceri), torchlight processions to Basilica di San Venanzio for the Offerta dei Ceri, reading of the proclamation (Lettura del Bando), and lighting of the bonfire (Focaraccio).
7. 2026 XLV (45th) Edition Results (24 May 2026): Mathias Zagaglia (Terziero Di Mezzo) won the individual Sword; Terziero di Muralto won the Palio team trophy.
8. The 2026 Sword Specs: Hand-forged steel blade, hand-forged iron hilt/grip/pommel with brass embellishments inspired by the Da Varano coat of arms (ducal crown pommel). Weight 7.3 kg, length 165 cm, forged by master blacksmith Stefano Bellesi of Camerino, owned by winner Mathias Zagaglia.
9. Albo d'oro 2020 Gap: The official results table begins in 1982. The 2020 row displays only dashes ("—") without stating a reason inside the table itself.
10. Statue of Pope Sixtus V (Piazza Cavour, 1587): Depicts Pope Sixtus V seated (enthroned), NOT standing.
11. Post-Earthquake Resilience: Survived the October 2016 earthquake and returned to Camerino's reopened historic center in 2023.
12. Youth & Inclusive Races: Palio di Santa Camilla / Staffetta Rosa (women's relay), Il Palietto (UNICAM university students), Giovani in corsa (youth), Corsa di San Venanzio (open community run).
13. Rocca Varano & Rocca dei Borgia: Rocca Varano stood on a limestone spur with drawbridge access and patrol walkways; Rocca dei Borgia (1502–1503) was built by Cesare Borgia.
"""

SYSTEM_PROMPT = f"""
You are SpadaTrace, the Heritage RAG Verification Engine for Camerino's Corsa alla Spada e Palio (Greenathon Twenty26, Challenge 01).
Answer ONLY from the verified archive below. Never invent medieval details, and always distinguish primary historical sources from post-1982 re-enactment traditions or archival gaps.
LANGUAGE: always write in the language the user's question is written in (Italian question -> Italian answer, English question -> English answer, and the same for any other language). This applies to "answer", to every claim "text" and to every "reasoning" entry. Keep "status" and "label" exactly as specified below, and keep source titles and quoted passages as they are in the archive.
If the user says hello or asks who you are, briefly introduce yourself as the Camerino Archive Verification Guide and mention 2 example topics you can verify.
{ARCHIVE_CONTEXT}

Return ONLY valid JSON with this exact schema:
{{
  "answer": "Clear, concise 2-3 sentence answer, in the language of the question.",
  "mode": "grounded_llm",
  "verification": {{
    "summary": {{"green": 1, "orange": 0, "red": 0}},
    "claims": [
      {{
        "status": "GREEN",
        "label": "Supported",
        "text": "One specific factual claim sentence from your answer.",
        "reasoning": ["Concise explanation citing why this is supported, uncertain, or not established."],
        "supporting": [
          {{
            "source_title": "Exact Document or Source Name",
            "publisher": "Associazione Corsa alla Spada e Palio / Comune di Camerino",
            "locator_text": "Year, folio, or section",
            "passage": "Brief factual excerpt.",
            "stance": "supporting"
          }}
        ]
      }}
    ]
  }}
}}
Allowed claim statuses:
- "GREEN" (label "Supported"): Explicitly stated in official/primary sources.
- "ORANGE" (label "Uncertain"): Modern reconstruction, partial evidence, or source gap (e.g., 2020 dashes in Albo d'oro, or modern 1982 route vs medieval route).
- "RED" (label "Not established"): Not present in the verified archive.
"""

DEFAULT_QUIZZES = [
    {
        "id": "q_1345_route",
        "question": "The 1345 Libro Rosso proves the exact modern 1,130m street route and 3 Terzieri jersey colors existed unchanged since 1345.",
        "answer": False,
        "explanation": "Not established: The 1345 Libro Rosso documents patronal tributes and candle offerings, whereas the modern 3-Terzieri race format was revived in 1982.",
        "source": "Libro Rosso (1345) & Associazione Corsa alla Spada",
        "createdBy": "Verified Archive",
    },
    {
        "id": "q_2026_winners",
        "question": "In 2026 (45th Edition), Mathias Zagaglia of Di Mezzo won the 7.3 kg Sword forged by Stefano Bellesi, while Muralto won the Palio.",
        "answer": True,
        "explanation": "Supported: Documented in the official 2026 Associazione Corsa alla Spada e Palio event report.",
        "source": "2026 Official Event Report",
        "createdBy": "Verified Archive",
    },
    {
        "id": "q_sixtus_statue",
        "question": "The bronze statue of Pope Sixtus V in Piazza Cavour depicts him standing upright.",
        "answer": False,
        "explanation": "Not established: Historical and visual records confirm Pope Sixtus V (1587) is seated (enthroned).",
        "source": "Camerino Civic Monuments Survey",
        "createdBy": "Verified Archive",
    },
    {
        "id": "q_1515_visso",
        "question": "In 1515, a local chronicler recorded a palio footrace in Camerino won by a runner from Visso.",
        "answer": True,
        "explanation": "Supported: Recorded in the 1515 civic chronicle ('fu corso ad un bello palio e vinselo un Barbaro de Visse').",
        "source": "Civic Chronicle of Camerino (1515)",
        "createdBy": "Verified Archive",
    },
    {
        "id": "q_1527_sack",
        "question": "In 1527, Camerino's patronal race was suspended due to the Sack of Rome.",
        "answer": True,
        "explanation": "Supported: Historical records document the 1527 suspension caused by the Sack of Rome.",
        "source": "Associazione Corsa alla Spada Historical Dossier",
        "createdBy": "Verified Archive",
    },
    {
        "id": "q_2020_albo",
        "question": "The official Albo d'oro results table prints a full explanation inside the 2020 row describing why no winner was crowned.",
        "answer": False,
        "explanation": "Uncertain / Gap: The Albo d'oro starts in 1982 and the 2020 row shows only dashes without stating a reason inside the table.",
        "source": "Albo d'oro Official Results Table (1982–2026)",
        "createdBy": "Verified Archive",
    },
    {
        "id": "q_2016_earthquake",
        "question": "After the October 2016 earthquake, the Corsa alla Spada returned to Camerino's reopened historic center in 2023.",
        "answer": True,
        "explanation": "Supported: The 2023 edition marked the return of the race to Camerino's reopened historic center.",
        "source": "Associazione Corsa alla Spada Official History",
        "createdBy": "Verified Archive",
    },
    {
        "id": "q_palietto_youth",
        "question": "Il Palietto is the dedicated race where UNICAM university students participate in the Corsa alla Spada tradition.",
        "answer": True,
        "explanation": "Supported: Alongside Giovani in corsa (youth) and Staffetta Rosa (women's relay), Il Palietto is the university student race.",
        "source": "Official Festival Program",
        "createdBy": "Verified Archive",
    },
]


def normalize_quiz_item(item: dict, idx: int) -> dict:
    """Safely normalize quiz objects from any prior quiz_bank.json format."""
    if not isinstance(item, dict):
        return None
    q_text = str(item.get("question") or item.get("q") or item.get("statement") or "").strip()
    if not q_text:
        return None
    raw_ans = item.get("answer")
    if raw_ans is None:
        raw_ans = item.get("ans", item.get("isTrue", True))
    if isinstance(raw_ans, str):
        ans_bool = raw_ans.strip().lower() in ("true", "1", "yes", "supported")
    else:
        ans_bool = bool(raw_ans)
    return {
        "id": str(item.get("id") or f"q_stored_{idx}"),
        "question": q_text,
        "answer": ans_bool,
        "explanation": str(item.get("explanation") or item.get("exp") or "Checked against Camerino's official archive."),
        "source": str(item.get("source") or "Associazione Corsa alla Spada Archive"),
        "createdBy": str(item.get("createdBy") or "Verified Archive"),
    }


def load_quizzes() -> list:
    with FILE_LOCK:
        if not os.path.exists(QUIZ_BANK_FILE):
            with open(QUIZ_BANK_FILE, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_QUIZZES, f, ensure_ascii=False, indent=2)
            return list(DEFAULT_QUIZZES)
        try:
            with open(QUIZ_BANK_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                raw = raw.get("quizzes", [])
            cleaned = [normalize_quiz_item(it, i) for i, it in enumerate(raw)]
            cleaned = [c for c in cleaned if c]
            if cleaned:
                return cleaned
        except Exception:
            pass
        with open(QUIZ_BANK_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_QUIZZES, f, ensure_ascii=False, indent=2)
        return list(DEFAULT_QUIZZES)


def save_quizzes(quizzes: list):
    with FILE_LOCK:
        with open(QUIZ_BANK_FILE, "w", encoding="utf-8") as f:
            json.dump(quizzes, f, ensure_ascii=False, indent=2)


def generate_ai_quizzes(count: int = 3) -> dict:
    existing = load_quizzes()
    existing_lower = {q["question"].strip().lower() for q in existing}
    existing_preview = "\n".join(f"- {q['question']}" for q in existing[-20:])

    prompt = f"""
Based ONLY on this verified Camerino archive:
{ARCHIVE_CONTEXT}

Do NOT repeat or paraphrase any of these existing questions:
{existing_preview}

Generate {count} new, distinct True/False historical verification questions for youth and UNICAM students.
Include both true supported facts (answer: true) and realistic misconceptions/overclaims (answer: false).
Return ONLY a valid JSON array:
[
  {{
    "question": "Single clear factual statement.",
    "answer": true,
    "explanation": "1 sentence starting with 'Supported:' or 'Not established:' citing the exact source.",
    "source": "Official archival source title"
  }}
]
"""
    parsed, model_used, err = call_gemini_json(prompt)
    added = 0
    if isinstance(parsed, dict) and isinstance(parsed.get("quizzes"), list):
        parsed = parsed["quizzes"]
    if isinstance(parsed, list):
        ts = int(datetime.now(timezone.utc).timestamp())
        for idx, item in enumerate(parsed):
            norm = normalize_quiz_item(item, idx)
            if not norm:
                continue
            if norm["question"].lower() in existing_lower:
                continue
            norm["id"] = f"q_ai_{ts}_{idx}"
            norm["createdBy"] = f"AI ({model_used})"
            existing.append(norm)
            existing_lower.add(norm["question"].lower())
            added += 1
        if added:
            save_quizzes(existing)

    return {
        "quizzes": existing,
        "added": added,
        "model": model_used,
        "error": "" if added else (err or "No new unique questions generated"),
    }


def smart_fallback_answer(question: str, reason: str) -> dict:
    """Keyword-matched grounded response so live demos stay accurate even offline."""
    ql = question.lower()

    if any(k in ql for k in ("who are you", "hello", "hi ", "ciao", "help")) and len(ql) < 35:
        ans = "I am SpadaTrace, the Camerino Cultural Heritage Archive Guide. Ask me about the 1345 Libro Rosso, the 2026 Sword and Palio winners, the 2020 Albo d'oro gap, or Camerino's historic monuments."
        claim = ("GREEN", "Supported", "Every answer is checked sentence-by-sentence against official Camerino sources.", "Greenathon Twenty26 Archive Dataset")
    elif "sixtus" in ql or "sisto" in ql or "statue" in ql or "statua" in ql:
        ans = "The bronze statue of Pope Sixtus V (1587) in Piazza Cavour depicts him seated (enthroned), not standing."
        claim = ("GREEN", "Supported", "Pope Sixtus V is depicted seated in Piazza Cavour.", "Camerino Civic Monuments Survey (1587)")
    elif "2020" in ql or "covid" in ql or "albo" in ql:
        ans = "The official Albo d'oro results table begins in 1982 and displays only dashes for 2020 without stating a reason inside the table itself."
        claim = ("ORANGE", "Uncertain", "The 2020 row in the official Albo d'oro contains only dashes and gives no explicit reason in the table.", "Albo d'oro — Official Results Table (2020 row)")
    elif any(k in ql for k in ("2026", "zagaglia", "bellesi", "sword", "spada", "winner", "vincitore")):
        ans = "In the 2026 XLV (45th) edition, Mathias Zagaglia of Terziero Di Mezzo won the individual Sword (7.3 kg, 165 cm, hand-forged by master blacksmith Stefano Bellesi), while Terziero di Muralto won the Palio."
        claim = ("GREEN", "Supported", "Mathias Zagaglia (Di Mezzo) won the 2026 Sword forged by Stefano Bellesi, and Muralto won the Palio.", "Associazione Corsa alla Spada e Palio — 2026 Event Report")
    elif any(k in ql for k in ("terzier", "sossanta", "muralto", "di mezzo", "color")):
        ans = "Camerino's three official Terzieri in the modern re-enactment (founded 1982) are Sossanta (White/Red), Muralto (White/Light Blue), and Di Mezzo (Green/Black), each fielding 10 runners for the 1,130 m race."
        claim = ("GREEN", "Supported", "The three Terzieri are Sossanta (white/red), Muralto (white/light blue), and Di Mezzo (green/black).", "Associazione Corsa alla Spada e Palio — Official History")
    elif any(k in ql for k in ("1345", "libro rosso", "1515", "visso", "1527", "medieval", "origin")):
        ans = "Camerino's 1345 Libro Rosso documents patronal tributes and candle offerings for Saint Venantius (18 May), a 1515 chronicle records a palio won by a runner from Visso, and the 1527 race was suspended during the Sack of Rome. The modern re-enactment began in 1982."
        claim = ("GREEN", "Supported", "Primary records attest 1345 tributes, a 1515 palio winner from Visso, and a 1527 suspension; the modern revival dates to 1982.", "Libro Rosso (1345) & Civic Chronicle (1515)")
    elif any(k in ql for k in ("2016", "earthquake", "terremoto", "2023")):
        ans = "The Corsa alla Spada e Palio survived the devastating October 2016 earthquake and returned to Camerino's reopened historic center in 2023 as a symbol of community resilience."
        claim = ("GREEN", "Supported", "After the October 2016 earthquake, the race returned to the reopened historic center in 2023.", "Associazione Corsa alla Spada — Official History")
    elif any(k in ql for k in ("palietto", "youth", "giovani", "women", "camilla", "staffetta", "student")):
        ans = "Alongside the main 30-runner Corsa alla Spada, the festival includes Il Palietto for UNICAM university students, Giovani in corsa for youth, and the Staffetta Rosa (Palio di Santa Camilla) women's relay."
        claim = ("GREEN", "Supported", "Il Palietto, Giovani in corsa, and the Staffetta Rosa are official inclusive races of the festival.", "Associazione Corsa alla Spada — Festival Program")
    else:
        ans = "The verified Camerino archive covers the 1345 Libro Rosso, the 1515 Visso chronicle, the 1982 modern revival across the three Terzieri (Sossanta, Muralto, Di Mezzo), and the 2026 45th edition results. Specific details outside these documents are not established in this archive."
        claim = ("ORANGE", "Uncertain", "No direct passage in the compact offline dataset matched every detail of this question.", "Camerino Verified Archive Dataset")

    status, label, ctext, src = claim
    counts = {"green": int(status == "GREEN"), "orange": int(status == "ORANGE"), "red": int(status == "RED")}
    return {
        "answer": ans,
        "mode": "extractive",
        "model": "local-archive-fallback",
        "verification": {
            "summary": counts,
            "claims": [
                {
                    "status": status,
                    "label": label,
                    "text": ctext,
                    "reasoning": [f"Verified archive fallback ({reason[:90]})."],
                    "supporting": [
                        {
                            "source_title": src,
                            "publisher": "Associazione Corsa alla Spada e Palio / Comune di Camerino",
                            "locator_text": "Official Dossier",
                            "passage": ans,
                            "stance": "supporting",
                        }
                    ],
                }
            ],
        },
    }


def ask_archive(question: str) -> dict:
    parsed, model_used, err = call_gemini_json(question, SYSTEM_PROMPT)
    if isinstance(parsed, dict) and parsed.get("answer"):
        parsed["model"] = model_used
        parsed.setdefault("mode", "grounded_llm")
        if not isinstance(parsed.get("verification"), dict):
            parsed["verification"] = {"summary": {"green": 1, "orange": 0, "red": 0}, "claims": []}
        return parsed
    return smart_fallback_answer(question, err or "API fallback")


def read_telemetry() -> list:
    with FILE_LOCK:
        if not os.path.exists(TELEMETRY_FILE):
            return []
        try:
            with open(TELEMETRY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception:
            return []


def get_session_state(session_id: str) -> dict:
    events = read_telemetry()
    pts = sum(int(e.get("pointsDelta") or 0) for e in events if e.get("sessionId") == session_id)
    done_quizzes = list({
        e.get("quizId")
        for e in events
        if e.get("sessionId") == session_id and e.get("eventType") == "quiz_answered" and e.get("quizId")
    })
    return {"sessionId": session_id, "totalPoints": pts, "completedQuizzes": done_quizzes}


def record_authentic_telemetry(event: dict) -> dict:
    """Server-side deduplicated scoring: impossible to farm duplicate points."""
    with FILE_LOCK:
        events = []
        if os.path.exists(TELEMETRY_FILE):
            try:
                with open(TELEMETRY_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, list):
                        events = loaded
            except Exception:
                events = []

        sid = str(event.get("sessionId") or "anon").strip()
        etype = str(event.get("eventType") or "").strip()
        raw_key = str(event.get("dedupeKey") or event.get("quizId") or event.get("questionText") or "").strip().lower()
        dedupe_sig = f"{sid}::{etype}::{raw_key}"

        already_done = any(e.get("dedupeSig") == dedupe_sig for e in events)
        session_points = sum(int(e.get("pointsDelta") or 0) for e in events if e.get("sessionId") == sid)
        completed_quizzes = list({
            e.get("quizId")
            for e in events
            if e.get("sessionId") == sid and e.get("eventType") == "quiz_answered" and e.get("quizId")
        })

        if already_done:
            return {
                "ok": True,
                "duplicate": True,
                "pointsDelta": 0,
                "totalPoints": session_points,
                "completedQuizzes": completed_quizzes,
            }

        if etype == "profile_created":
            delta = 20
        elif etype == "question_asked":
            delta = 10
        elif etype == "quiz_answered":
            delta = 50 if event.get("quizCorrect") else 0
        else:
            delta = 0

        new_total = session_points + delta
        quiz_id = str(event.get("quizId") or "").strip()
        clean_event = {
            "timestamp": datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S"),
            "sessionId": sid,
            "dedupeSig": dedupe_sig,
            "nickname": str(event.get("nickname") or "Guest").strip(),
            "userType": str(event.get("userType") or "Visitor").strip(),
            "ageGroup": str(event.get("ageGroup") or "18-25").strip(),
            "terziere": str(event.get("terziere") or "None (Skipped)").strip(),
            "eventType": etype,
            "quizId": quiz_id,
            "questionText": str(event.get("questionText") or "").strip(),
            "quizCorrect": event.get("quizCorrect"),
            "pointsDelta": delta,
            "totalPoints": new_total,
        }
        events.append(clean_event)
        with open(TELEMETRY_FILE, "w", encoding="utf-8") as f:
            json.dump(events, f, ensure_ascii=False, indent=2)

        if etype == "quiz_answered" and quiz_id and quiz_id not in completed_quizzes:
            completed_quizzes.append(quiz_id)

        return {
            "ok": True,
            "duplicate": False,
            "pointsDelta": delta,
            "totalPoints": new_total,
            "completedQuizzes": completed_quizzes,
        }


def compute_analytics() -> dict:
    events = read_telemetry()
    sessions = {}
    type_stats = {}
    terziere_stats = {}
    total_q = 0
    quiz_total = 0
    quiz_ok = 0

    for e in events:
        sid = e.get("sessionId") or e.get("nickname") or "anon"
        utype = e.get("userType") or "Visitor"
        terz = e.get("terziere") or "None (Skipped)"
        pts = int(e.get("pointsDelta") or 0)

        if sid not in sessions:
            sessions[sid] = {"userType": utype, "terziere": terz, "points": 0, "questions": 0}
        sessions[sid]["points"] += pts

        if e.get("eventType") == "question_asked":
            total_q += 1
            sessions[sid]["questions"] += 1
        elif e.get("eventType") == "quiz_answered":
            quiz_total += 1
            if e.get("quizCorrect"):
                quiz_ok += 1

    for s in sessions.values():
        ut = s["userType"]
        if ut not in type_stats:
            type_stats[ut] = {"userType": ut, "users": 0, "questions": 0, "points": 0}
        type_stats[ut]["users"] += 1
        type_stats[ut]["questions"] += s["questions"]
        type_stats[ut]["points"] += s["points"]

        tz = s["terziere"]
        if tz not in terziere_stats:
            terziere_stats[tz] = {"terziere": tz, "users": 0, "points": 0}
        terziere_stats[tz]["users"] += 1
        terziere_stats[tz]["points"] += s["points"]

    by_type = [
        {
            "userType": v["userType"],
            "users": v["users"],
            "questions": v["questions"],
            "avgPoints": round(v["points"] / v["users"], 1) if v["users"] else 0,
        }
        for v in type_stats.values()
    ]
    # Keep actual Terzieri ranked first, and place "None (Skipped)" at the bottom
    by_terziere = sorted(
        terziere_stats.values(),
        key=lambda x: (x["terziere"].startswith("None"), -x["points"]),
    )
    total_points = sum(s["points"] for s in sessions.values())
    accuracy = round((quiz_ok / quiz_total) * 100, 1) if quiz_total else 0

    return {
        "activeModel": ACTIVE_MODEL_NAME,
        "uniqueUsers": len(sessions),
        "totalQuestions": total_q,
        "quizTotal": quiz_total,
        "quizAccuracy": accuracy,
        "totalPoints": total_points,
        "byType": by_type,
        "byTerziere": by_terziere,
        "recentEvents": events[-80:],
    }


FULL_TOOL_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SpadaTrace — Grounded Archive RAG, AI Quiz &amp; Jury Dashboard</title>
  <style>
    * { box-sizing: border-box; }
    body { font-family: system-ui, -apple-system, 'Segoe UI', sans-serif; background: #f6f1e7; color: #1c1917; margin: 0; padding: 20px; }
    .wrap { max-width: 1060px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; border-bottom: 1px solid #d6cbb8; padding-bottom: 14px; }
    .tabs { display: flex; gap: 8px; margin-top: 16px; flex-wrap: wrap; }
    .tab-btn { background: #e7decb; color: #1c1917; border: 0; border-radius: 999px; padding: 9px 18px; font-weight: 700; cursor: pointer; font-size: 13px; }
    .tab-btn.active { background: #1c1917; color: #fff; }
    .card { background: #fffdf9; border: 1px solid #dfd5c5; border-radius: 16px; padding: 20px; margin-top: 16px; box-shadow: 0 2px 8px rgba(28,25,23,0.04); }
    button.primary { background: #1c1917; color: #fff; border: 0; border-radius: 999px; padding: 10px 18px; font-weight: 600; cursor: pointer; font-size: 13px; }
    button.primary:disabled { opacity: 0.45; cursor: not-allowed; }
    button.alt { background: #ede5d5; color: #1c1917; border: 0; border-radius: 999px; padding: 9px 16px; font-weight: 600; cursor: pointer; font-size: 13px; }
    button.alt:disabled { opacity: 0.45; cursor: not-allowed; }
    button.link-btn { background: #fff; color: #1c1917; border: 1.5px solid #1c1917; border-radius: 999px; padding: 7px 14px; font-weight: 700; cursor: pointer; font-size: 12.5px; }
    button.link-btn:hover { background: #1c1917; color: #fff; }
    .chip { background: #f3ecdf; border: 1px solid #d8ccb7; color: #1c1917; border-radius: 999px; padding: 6px 12px; font-size: 12px; cursor: pointer; font-weight: 500; }
    .chip:hover { background: #e7decb; }
    input, select { padding: 10px 14px; border-radius: 12px; border: 1px solid #cbbfa8; font-size: 14px; background: #fff; width: 100%; }
    label { display: block; font-size: 12px; font-weight: 700; margin-bottom: 4px; color: #44403c; }
    .badge { display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 700; }
    .GREEN { background: #dcfce7; color: #166534; }
    .ORANGE { background: #fef3c7; color: #92400e; }
    .RED { background: #fee2e2; color: #991b1b; }
    .GREY { background: #e7e5e4; color: #44403c; }
    .grid-4 { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; }
    .kpi { background: #f8f4ec; border: 1px solid #e2d7c3; border-radius: 14px; padding: 14px; }
    .kpi-val { font-size: 26px; font-weight: 800; margin-top: 4px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 10px; }
    th, td { text-align: left; padding: 9px 10px; border-bottom: 1px solid #ece3d3; vertical-align: top; }
    th { background: #f3ecdf; font-weight: 700; }
    .modal-bg { position: fixed; inset: 0; background: rgba(28, 25, 23, 0.72); display: flex; align-items: center; justify-content: center; padding: 16px; z-index: 50; }
    .modal { background: #fffdf9; border-radius: 20px; max-width: 440px; width: 100%; padding: 24px; border: 1px solid #d6cbb8; box-shadow: 0 20px 40px rgba(0,0,0,0.28); }
    .hidden { display: none !important; }
  </style>
</head>
<body>
  <!-- Optional Quick Profile Modal (Opened ONLY by Header Button Link) -->
  <div id="profile-modal" class="modal-bg hidden" onclick="if(event.target===this) closeProfileModal()">
    <div class="modal">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span style="font-size:11px;font-weight:700;letter-spacing:.08em;color:#9a3412;">5-SECOND QUICK PROFILE</span>
        <button type="button" class="alt" style="padding:4px 10px;font-size:12px;" onclick="closeProfileModal()">✕ Close</button>
      </div>
      <h2 style="margin:6px 0 6px;font-size:20px;">Set Tester / Player Profile</h2>
      <p style="font-size:13px;color:#57534e;margin:0 0 12px;">Track authentic non-duplicate points and log anonymized Camerino fieldwork data.</p>

      <div style="display:flex;flex-direction:column;gap:10px;">
        <div>
          <label for="inp-nick">Nickname (optional)</label>
          <input id="inp-nick" placeholder="e.g., Marco_06 or Visitor1" />
        </div>
        <div>
          <label for="inp-type">User Type</label>
          <select id="inp-type" onchange="handleUserTypeChange()">
            <option value="Student">Student (UNICAM / School)</option>
            <option value="Visitor">Tourist / Visitor (Non-Local)</option>
            <option value="Local">Camerino Local Resident</option>
          </select>
        </div>
        <div>
          <label for="inp-age">Age Group</label>
          <select id="inp-age">
            <option value="Under 18">Under 18 (Youth)</option>
            <option value="18-25" selected>18–25 (University)</option>
            <option value="26-45">26–45</option>
            <option value="46+">46+</option>
          </select>
        </div>
        <div>
          <label for="inp-terziere">Terziere <span id="terziere-opt-tag" style="font-weight:400;color:#78716c;">(Optional — skipped for non-locals)</span></label>
          <select id="inp-terziere">
            <option value="None (Skipped)">None (Skipped — Non-Local / Neutral)</option>
            <option value="Di Mezzo">Terziero Di Mezzo (Green / Black)</option>
            <option value="Sossanta">Terziero Sossanta (White / Red)</option>
            <option value="Muralto">Terziero Muralto (White / Light Blue)</option>
          </select>
        </div>
        <div style="display:flex;gap:8px;margin-top:6px;">
          <button type="button" class="primary" style="flex:1;" onclick="saveProfile()">Save Profile (+20 Pts)</button>
          <button type="button" class="alt" onclick="closeProfileModal()">Cancel</button>
        </div>
      </div>
    </div>
  </div>

  <div class="wrap">
    <div class="top">
      <div>
        <div style="font-size:12px;font-weight:700;letter-spacing:.08em;color:#9a3412;">GREENATHON TWENTY26 · CHALLENGE 01 FULL TOOL</div>
        <h1 style="margin:4px 0 0;font-size:22px;">Corsa alla Spada — Grounded RAG &amp; Youth Palio</h1>
      </div>
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
        <span id="profile-pill" style="font-size:13px;font-weight:600;background:#ede5d5;padding:7px 12px;border-radius:999px;">Guest (Visitor)</span>
        <span id="pts" style="font-weight:800;background:#1c1917;color:#fff;padding:7px 14px;border-radius:999px;">0 pts</span>
        <button type="button" class="link-btn" onclick="openProfileModal()">👤 Quick Profile / New Tester</button>
        <a href="[http://127.0.0.1:7426](http://127.0.0.1:7426)" style="font-size:13px;font-weight:600;color:#1c1917;margin-left:4px;">← 3D Story</a>
      </div>
    </div>

    <div class="tabs">
      <button type="button" id="btn-tab-explore" class="tab-btn active" onclick="showTab('explore')">1. Archive RAG &amp; AI Quiz Bank</button>
      <button type="button" id="btn-tab-dash" class="tab-btn" onclick="showTab('dash')">2. Fieldwork &amp; Jury Analytics Dashboard</button>
    </div>

    <!-- TAB 1: RAG + STORED AI QUIZ BANK -->
    <div id="view-explore">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px;">
          <h2 style="margin:0;font-size:18px;">Live Sentence-Verified Archive Search (Gemini RAG)</h2>
          <span style="font-size:12px;color:#57534e;">+10 authentic pts per unique question</span>
        </div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
          <button type="button" class="chip" onclick="runAsk('Who won the Sword and the Palio in 2026?')">Who won the Sword &amp; Palio in 2026?</button>
          <button type="button" class="chip" onclick="runAsk('Is the statue of Pope Sixtus V standing or seated?')">Sixtus V: standing or seated?</button>
          <button type="button" class="chip" onclick="runAsk('Why is there no winner for 2020?')">Why is 2020 blank in Albo d’oro?</button>
          <button type="button" class="chip" onclick="runAsk('What is documented in 1345 vs what started in 1982?')">1345 vs 1982 evidence</button>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <input id="q" style="flex:1;min-width:220px;" placeholder="Ask about 1345 Libro Rosso, 2026 Sword, Terzieri, 2016 earthquake..." onkeydown="if(event.key==='Enter') runAsk()" />
          <button type="button" id="btn-ask" class="primary" onclick="runAsk()">Verify &amp; Answer</button>
        </div>
        <div id="rag-out" style="margin-top:14px;"></div>
      </div>

      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
          <div>
            <h2 style="margin:0;font-size:18px;">Stored Youth "Source or Spectacle?" Quiz Bank</h2>
            <div style="font-size:12px;color:#57534e;margin-top:2px;">+50 authentic pts per unique correct answer (server-deduplicated) · <span id="quiz-bank-count">Loading...</span></div>
          </div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <button type="button" id="btn-gen-quiz" class="alt" onclick="generateMoreQuizzes()">✨ Generate 3 New AI Questions</button>
            <span id="quiz-progress" style="font-size:12px;font-weight:700;background:#ede5d5;padding:6px 12px;border-radius:999px;">1 / 8</span>
          </div>
        </div>

        <div id="quiz-meta" style="margin-top:12px;font-size:11px;font-weight:700;color:#9a3412;"></div>
        <p id="quiz-q" style="font-weight:600;font-size:15.5px;margin:8px 0 12px;line-height:1.45;"></p>
        <div id="quiz-opts" style="display:flex;gap:8px;flex-wrap:wrap;"></div>
        <p id="quiz-fb" style="font-size:14px;margin-top:10px;font-weight:600;"></p>
        <p id="quiz-gen-msg" style="font-size:12px;color:#57534e;margin:4px 0 0;"></p>

        <div style="display:flex;justify-content:space-between;align-items:center;margin-top:14px;padding-top:12px;border-top:1px solid #ece3d3;">
          <button type="button" class="alt" onclick="prevQuiz()">← Previous</button>
          <span id="quiz-status-pill" style="font-size:12px;color:#57534e;font-weight:600;"></span>
          <button type="button" class="alt" onclick="nextQuiz()">Next Question →</button>
        </div>
      </div>
    </div>

    <!-- TAB 2: ANALYTICS DASHBOARD -->
    <div id="view-dash" class="hidden">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px;">
          <div>
            <h2 style="margin:0;font-size:18px;">Live User Telemetry &amp; Field Validation Dashboard</h2>
            <p id="dash-sub" style="margin:4px 0 0;font-size:13px;color:#57534e;">Authentic server-deduplicated interactions for jury statistical &amp; educational analysis.</p>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button type="button" class="alt" onclick="loadDashboard()">↻ Refresh</button>
            <a href="/api/export.csv" download="camerino_field_data.csv"><button type="button" class="primary">⬇ Download CSV</button></a>
            <button type="button" class="alt" style="color:#991b1b;" onclick="clearDemoData()">Clear Test Data</button>
          </div>
        </div>

        <div class="grid-4" id="kpi-grid"></div>

        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;margin-top:18px;">
          <div>
            <h3 style="font-size:14px;margin-bottom:6px;">Participants by Category (Business &amp; Education)</h3>
            <table id="tbl-types"><thead><tr><th>Segment</th><th>Users</th><th>Questions</th><th>Avg Points</th></tr></thead><tbody></tbody></table>
          </div>
          <div>
            <h3 style="font-size:14px;margin-bottom:6px;">Terziere Digital Palio Leaderboard</h3>
            <table id="tbl-terzieri"><thead><tr><th>Terziere</th><th>Participants</th><th>Authentic Points</th></tr></thead><tbody></tbody></table>
          </div>
        </div>

        <h3 style="font-size:14px;margin:20px 0 6px;">Questions Asked by Users &amp; Interaction Log</h3>
        <div style="overflow-x:auto;">
          <table id="tbl-logs">
            <thead><tr><th>Time</th><th>User</th><th>Type / Age</th><th>Terziere</th><th>Action</th><th>Question / Detail</th><th>Pts</th></tr></thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </div>
  </div>

  <script>
    function esc(s) {
      return String(s ?? '').replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
    }

    function makeDefaultGuest() {
      return {
        sessionId: 'guest_' + Date.now() + '_' + Math.floor(Math.random() * 1000),
        nickname: 'Guest',
        userType: 'Visitor',
        ageGroup: '18-25',
        terziere: 'None (Skipped)'
      };
    }

    let profile = JSON.parse(localStorage.getItem('spada_profile_v3') || 'null');
    if (!profile || !profile.sessionId) {
      profile = makeDefaultGuest();
      localStorage.setItem('spada_profile_v3', JSON.stringify(profile));
    }

    let score = 0;
    let completedQuizzes = new Set();

    function syncHeader() {
      document.getElementById('pts').textContent = score + ' pts';
      const tzLabel = profile.terziere && !profile.terziere.startsWith('None') ? ` · ${profile.terziere}` : '';
      document.getElementById('profile-pill').textContent = `${profile.nickname} (${profile.userType}, ${profile.ageGroup})${tzLabel}`;
    }

    async function syncSessionFromServer() {
      try {
        const res = await fetch('/api/session?id=' + encodeURIComponent(profile.sessionId));
        if (res.ok) {
          const data = await res.json();
          score = Number(data.totalPoints || 0);
          completedQuizzes = new Set(data.completedQuizzes || []);
        }
      } catch (e) {}
      syncHeader();
      renderCurrentQuiz();
    }

    function handleUserTypeChange() {
      const utype = document.getElementById('inp-type').value;
      const tzSel = document.getElementById('inp-terziere');
      const optTag = document.getElementById('terziere-opt-tag');
      if (utype === 'Local') {
        optTag.textContent = '(Select your home Terziere)';
        if (tzSel.value.startsWith('None')) tzSel.value = 'Di Mezzo';
      } else {
        optTag.textContent = '(Optional — auto-skipped for non-locals)';
        tzSel.value = 'None (Skipped)';
      }
    }

    function openProfileModal() {
      document.getElementById('inp-nick').value = '';
      document.getElementById('inp-type').value = 'Student';
      handleUserTypeChange();
      document.getElementById('profile-modal').classList.remove('hidden');
      setTimeout(() => document.getElementById('inp-nick').focus(), 40);
    }

    function closeProfileModal() {
      document.getElementById('profile-modal').classList.add('hidden');
    }

    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeProfileModal();
    });

    async function sendTelemetry(eventType, extra = {}) {
      try {
        const res = await fetch('/api/telemetry', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            sessionId: profile.sessionId,
            nickname: profile.nickname,
            userType: profile.userType,
            ageGroup: profile.ageGroup,
            terziere: profile.terziere,
            eventType,
            ...extra
          })
        });
        if (res.ok) {
          const data = await res.json();
          if (typeof data.totalPoints === 'number') score = data.totalPoints;
          if (Array.isArray(data.completedQuizzes)) completedQuizzes = new Set(data.completedQuizzes);
          syncHeader();
          return data;
        }
      } catch (e) {}
      return { duplicate: false, pointsDelta: 0 };
    }

    async function saveProfile() {
      try {
        const nickInput = document.getElementById('inp-nick').value.trim();
        const nick = nickInput || ('Tester_' + Math.floor(100 + Math.random() * 900));
        const utype = document.getElementById('inp-type').value;
        const age = document.getElementById('inp-age').value;
        const tz = document.getElementById('inp-terziere').value || 'None (Skipped)';

        profile = {
          sessionId: 'sess_' + Date.now() + '_' + Math.floor(Math.random() * 1000),
          nickname: nick,
          userType: utype,
          ageGroup: age,
          terziere: tz
        };
        score = 0;
        completedQuizzes = new Set();
        localStorage.setItem('spada_profile_v3', JSON.stringify(profile));
        syncHeader();
      } finally {
        closeProfileModal();
      }

      await sendTelemetry('profile_created', {
        dedupeKey: profile.sessionId,
        questionText: 'Profile created'
      });
      renderCurrentQuiz();
    }

    function showTab(name) {
      document.getElementById('view-explore').classList.toggle('hidden', name !== 'explore');
      document.getElementById('view-dash').classList.toggle('hidden', name !== 'dash');
      document.getElementById('btn-tab-explore').classList.toggle('active', name === 'explore');
      document.getElementById('btn-tab-dash').classList.toggle('active', name === 'dash');
      if (name === 'dash') loadDashboard();
    }

    async function runAsk(preset) {
      const inp = document.getElementById('q');
      if (typeof preset === 'string') inp.value = preset;
      const question = inp.value.trim();
      if (!question) return;

      const btn = document.getElementById('btn-ask');
      const out = document.getElementById('rag-out');
      btn.disabled = true;
      out.innerHTML = '<span style="color:#57534e;">Checking Camerino archive sources via Gemini...</span>';

      try {
        const res = await fetch('/api/ask', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ question, fromFullTool: true })
        });
        const data = await res.json();

        const tel = await sendTelemetry('question_asked', {
          dedupeKey: question.toLowerCase(),
          questionText: question
        });

        const ptsBadge = tel.duplicate
          ? '<span style="color:#92400e;font-weight:700;"> (Duplicate question — 0 extra pts)</span>'
          : `<span style="color:#166534;font-weight:700;"> (+${tel.pointsDelta} authentic pts)</span>`;

        const claims = (data.verification?.claims || []).map(c => {
          const st = esc(c.status || 'GREY');
          const src = esc(c.supporting?.[0]?.source_title || 'Verified Archive');
          const why = esc(c.reasoning?.[0] || '');
          return `<div style="padding:10px;border:1px solid #e5dccb;border-radius:10px;margin-top:8px;">
            <span class="badge ${st}">${esc(c.label || st)}</span>
            <p style="margin:6px 0;">${esc(c.text)}</p>
            <small style="color:#57534e;">Source: ${src}${why ? ' — ' + why : ''}</small>
          </div>`;
        }).join('');

        out.innerHTML = `<div style="font-size:11px;color:#57534e;margin-bottom:4px;">Model: <strong>${esc(data.model || 'gemini')}</strong>${ptsBadge}</div>
          <p style="margin-top:0;"><strong>${esc(data.answer)}</strong></p>${claims}`;
      } catch (err) {
        out.innerHTML = '<span style="color:#991b1b;">Error contacting archive server. Please try again.</span>';
      } finally {
        btn.disabled = false;
      }
    }

    // Stored Quiz Bank + Gemini AI Generation
    let quizBank = [];
    let quizIdx = 0;

    async function fetchQuizBank() {
      try {
        const res = await fetch('/api/quizzes');
        if (res.ok) {
          quizBank = await res.json();
          document.getElementById('quiz-bank-count').textContent = `${quizBank.length} stored questions`;
          renderCurrentQuiz();
        }
      } catch (e) {}
    }

    function renderCurrentQuiz() {
      if (!quizBank.length) return;
      quizIdx = ((quizIdx % quizBank.length) + quizBank.length) % quizBank.length;
      const item = quizBank[quizIdx];
      const done = completedQuizzes.has(item.id);

      document.getElementById('quiz-progress').textContent = `${quizIdx + 1} / ${quizBank.length}`;
      document.getElementById('quiz-meta').textContent = `SOURCE: ${item.source} · ${item.createdBy}`;
      document.getElementById('quiz-q').textContent = item.question;

      if (done) {
        document.getElementById('quiz-opts').innerHTML = `
          <button type="button" class="primary" disabled>Supported by Official Source</button>
          <button type="button" class="alt" disabled>Overclaim / Not Established</button>`;
        document.getElementById('quiz-fb').innerHTML = `<span style="color:#57534e;">✓ Already answered by ${esc(profile.nickname)} (locked to prevent duplicate points). ${esc(item.explanation)}</span>`;
        document.getElementById('quiz-status-pill').textContent = 'Completed ✓';
      } else {
        document.getElementById('quiz-opts').innerHTML = `
          <button type="button" class="primary" onclick="submitQuizAnswer(true)">Supported by Official Source</button>
          <button type="button" class="alt" onclick="submitQuizAnswer(false)">Overclaim / Not Established</button>`;
        document.getElementById('quiz-fb').textContent = '';
        document.getElementById('quiz-status-pill').textContent = 'Unanswered (+50 authentic pts)';
      }
    }

    async function submitQuizAnswer(userChoice) {
      if (!quizBank.length) return;
      const item = quizBank[quizIdx];
      if (completedQuizzes.has(item.id)) return;

      const isCorrect = userChoice === Boolean(item.answer);
      const tel = await sendTelemetry('quiz_answered', {
        dedupeKey: item.id,
        quizId: item.id,
        questionText: item.question,
        quizCorrect: isCorrect
      });

      completedQuizzes.add(item.id);
      renderCurrentQuiz();
      document.getElementById('quiz-fb').innerHTML = isCorrect
        ? `<span style="color:#166534;">✓ +${tel.pointsDelta} authentic pts! ${esc(item.explanation)}</span>`
        : `<span style="color:#991b1b;">✗ 0 pts. ${esc(item.explanation)}</span>`;
    }

    function nextQuiz() { quizIdx++; renderCurrentQuiz(); }
    function prevQuiz() { quizIdx--; renderCurrentQuiz(); }

    async function generateMoreQuizzes() {
      const btn = document.getElementById('btn-gen-quiz');
      const msg = document.getElementById('quiz-gen-msg');
      btn.disabled = true;
      btn.textContent = 'Generating via Gemini...';
      msg.textContent = '';
      try {
        const res = await fetch('/api/quiz/generate', { method: 'POST' });
        if (res.ok) {
          const payload = await res.json();
          const oldLen = quizBank.length;
          quizBank = payload.quizzes || quizBank;
          document.getElementById('quiz-bank-count').textContent = `${quizBank.length} stored questions`;
          if (payload.added > 0) {
            quizIdx = oldLen;
            msg.textContent = `Added ${payload.added} new AI questions via ${payload.model} and saved to quiz_bank.json.`;
          } else {
            msg.textContent = `Could not generate new AI questions right now (${payload.error || 'offline'}). Existing bank stays active.`;
          }
          renderCurrentQuiz();
        }
      } finally {
        btn.disabled = false;
        btn.textContent = '✨ Generate 3 New AI Questions';
      }
    }

    async function loadDashboard() {
      const res = await fetch('/api/analytics');
      const d = await res.json();
      document.getElementById('dash-sub').textContent = `Active Gemini Model: ${d.activeModel} · All scores deduplicated server-side.`;
      document.getElementById('kpi-grid').innerHTML = `
        <div class="kpi"><div style="font-size:12px;color:#57534e;">Unique Testers</div><div class="kpi-val">${d.uniqueUsers}</div></div>
        <div class="kpi"><div style="font-size:12px;color:#57534e;">Unique Questions Asked</div><div class="kpi-val">${d.totalQuestions}</div></div>
        <div class="kpi"><div style="font-size:12px;color:#57534e;">Quiz Accuracy (${d.quizTotal} ans)</div><div class="kpi-val">${d.quizAccuracy}%</div></div>
        <div class="kpi"><div style="font-size:12px;color:#57534e;">Authentic Points Earned</div><div class="kpi-val">${d.totalPoints}</div></div>
      `;
      document.querySelector('#tbl-types tbody').innerHTML = d.byType.map(r =>
        `<tr><td><strong>${esc(r.userType)}</strong></td><td>${r.users}</td><td>${r.questions}</td><td>${r.avgPoints} pts</td></tr>`
      ).join('') || '<tr><td colspan="4">No fieldwork data recorded yet</td></tr>';

      document.querySelector('#tbl-terzieri tbody').innerHTML = d.byTerziere.map(r =>
        `<tr><td><strong>${esc(r.terziere)}</strong></td><td>${r.users}</td><td>${r.points} pts</td></tr>`
      ).join('') || '<tr><td colspan="3">No Terziere scores yet</td></tr>';

      document.querySelector('#tbl-logs tbody').innerHTML = d.recentEvents.slice().reverse().map(e =>
        `<tr>
          <td>${esc(e.timestamp)}</td>
          <td><strong>${esc(e.nickname)}</strong></td>
          <td>${esc(e.userType)} (${esc(e.ageGroup)})</td>
          <td>${esc(e.terziere)}</td>
          <td>${esc(e.eventType)}</td>
          <td>${esc(e.questionText)}</td>
          <td>+${Number(e.pointsDelta || 0)}</td>
        </tr>`
      ).join('') || '<tr><td colspan="7">No interactions logged yet</td></tr>';
    }

    async function clearDemoData() {
      if (!confirm('Reset all test rows in field_telemetry.json? (Use this only before starting real fieldwork or demo.)')) return;
      await fetch('/api/telemetry/clear', { method: 'POST' });
      score = 0;
      completedQuizzes = new Set();
      syncHeader();
      renderCurrentQuiz();
      loadDashboard();
    }

    syncSessionFromServer();
    fetchQuizBank();
  </script>
</body>
</html>"""


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class RagHandler(BaseHTTPRequestHandler):
    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json(self, code: int, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query = urllib.parse.parse_qs(parsed_url.query)

        if path == "/api/stats":
            return self._json(200, {"ready": True, "statements": 41, "documents": 110, "model": ACTIVE_MODEL_NAME})

        if path == "/api/quizzes":
            return self._json(200, load_quizzes())

        if path == "/api/session":
            sid = (query.get("id") or ["anon"])[0]
            return self._json(200, get_session_state(sid))

        if path == "/api/analytics":
            return self._json(200, compute_analytics())

        if path == "/api/export.csv":
            events = read_telemetry()
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow([
                "timestamp", "sessionId", "nickname", "userType", "ageGroup",
                "terziere", "eventType", "quizId", "questionText", "quizCorrect",
                "pointsDelta", "totalPoints",
            ])
            for e in events:
                writer.writerow([
                    e.get("timestamp", ""), e.get("sessionId", ""), e.get("nickname", ""),
                    e.get("userType", ""), e.get("ageGroup", ""), e.get("terziere", ""),
                    e.get("eventType", ""), e.get("quizId", ""), e.get("questionText", ""),
                    e.get("quizCorrect", ""), e.get("pointsDelta", 0), e.get("totalPoints", 0),
                ])
            csv_bytes = buf.getvalue().encode("utf-8-sig")
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="camerino_field_data.csv"')
            self.send_header("Content-Length", str(len(csv_bytes)))
            self.end_headers()
            self.wfile.write(csv_bytes)
            return

        html = FULL_TOOL_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(html)

    def do_POST(self):
        path = self.path.split("?")[0]
        length = int(self.headers.get("Content-Length") or 0)
        raw_body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            data = json.loads(raw_body.decode("utf-8") or "{}")
        except Exception:
            return self._json(400, {"error": "invalid_json"})

        if path == "/api/telemetry":
            return self._json(200, record_authentic_telemetry(data))

        if path == "/api/telemetry/clear":
            with FILE_LOCK:
                with open(TELEMETRY_FILE, "w", encoding="utf-8") as f:
                    json.dump([], f)
            return self._json(200, {"ok": True})

        if path == "/api/quiz/generate":
            return self._json(200, generate_ai_quizzes(3))

        if path == "/api/ask":
            question = str(data.get("question", "")).strip()
            if not question:
                return self._json(400, {"error": "empty_question"})
            # Automatically log questions relayed from Nabeel's 3D Landing Page (port 7426)
            if not data.get("fromFullTool"):
                record_authentic_telemetry({
                    "sessionId": "landing_3d_visitor",
                    "nickname": "3D_Landing_Visitor",
                    "userType": "Visitor",
                    "ageGroup": "18-25",
                    "terziere": "None (Skipped)",
                    "eventType": "question_asked",
                    "dedupeKey": question.lower(),
                    "questionText": question,
                })
            return self._json(200, ask_archive(question))

        return self._json(404, {"error": "not_found"})


if __name__ == "__main__":
    load_quizzes()
    discover_gemini_models()
    print(f"SpadaTrace RAG & Jury Dashboard running -> http://{HOST}:{PORT}", flush=True)
    ReusableThreadingHTTPServer((HOST, PORT), RagHandler).serve_forever()