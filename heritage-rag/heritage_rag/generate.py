"""Answer generation. Interchangeable generators; the reliability engine checks them all the same way.

  claude_cli  Claude via the local Claude Code CLI (`claude -p`): uses the Claude subscription, no key.
  anthropic   Claude via the Anthropic API (needs ANTHROPIC_API_KEY or ANTHROPIC_AUTH_TOKEN).
  codex_cli   an OpenAI model via the local Codex CLI (`codex exec`): uses the ChatGPT subscription.
  extractive  offline fallback - the most relevant sentences quoted verbatim from the retrieved
              passages, in their original language. Cannot invent anything, but it can still quote
              a passage that other sources dispute, so its output is verified too.
mode="auto" uses the first available of claude_cli, anthropic, codex_cli, and falls back to
extractive if the call fails. Set HR_GENERATOR to pin one.

Neither generator is asked for, or trusted on, its own confidence. Whatever text comes back is
split into claims and each claim is tested against the sources by heritage_rag.reliability.
"""
from __future__ import annotations
import json
import os
import re
import shutil
import subprocess
import tempfile

from . import config, models
from .entities import gazetteer
from .retrieve import get_retriever
from .slots import extract_slots
from .util import detect_lang, read_json, read_jsonl, split_sentences

ANTHROPIC_MODEL = os.environ.get("HR_ANTHROPIC_MODEL", "claude-opus-5-5")
CLAUDE_EFFORT = os.environ.get("HR_CLAUDE_EFFORT", "medium")     # reasoning effort of the Claude CLI writer: low | medium | high
CODEX_MODEL = os.environ.get("HR_CODEX_MODEL", "")          # empty = the Codex CLI's configured default
LLM_TIMEOUT_S = int(os.environ.get("HR_LLM_TIMEOUT", "180"))
MIN_RELEVANCE = 0.12          # below this reranker score nothing in the corpus is on topic
NO_ANSWER = {"en": "We don't have data on this in the archive.",
             "it": "Non abbiamo dati su questo nell'archivio."}

SYSTEM_PROMPT = """You answer questions about the cultural heritage of Camerino (Italy) and the Corsa alla Spada e Palio \
for an archive whose users must be able to check every statement.

Use only the numbered passages in the user message. They are the complete evidence available to you.
- State only what a passage says. If the passages do not answer the question, or only part of it, say so plainly.
- When passages disagree, report each version and which passage gives it. Do not pick one.
- Keep qualifiers that change the meaning: "attributed to", "by tradition", "perhaps".
- The festival is a modern historical re-enactment founded in 1982. Do not present what happens at the modern event \
(route, costumes, proclamation, procession) as medieval fact unless a passage documents it for the Middle Ages.
- A hypothetical reconstruction or a design proposal is not a measured survey; say which one a passage describes.
- Be brief. Answer the question directly in the first sentence. Use at most four short declarative sentences, and only \
facts that answer the question; leave out background the user did not ask for. No headings, no bullet points, no bold, no markdown.
- One fact per sentence, because each sentence is checked on its own: one main verb, no second fact attached with "and", \
a comma or an apposition. Write "X was born in 1458." and "X was the daughter of Y." as two sentences.
- Write the names of people, places, institutions and works exactly as the passage writes them, in the passage's language \
("Ordine di Santa Chiara", "Giulio Cesare da Varano", "Archivio di Stato"), even when the rest of the sentence is in English.
- Do not start sentences with "According to ..." or name the source in the sentence: the interface shows the source of \
every sentence. Keep a qualifier only when it changes the meaning ("attributed to", "by tradition").
- Name the subject in every sentence instead of using "it", "they" or "this".
- Write about the subject, not about the passages: do not describe what the passages are or contain. The one exception is \
a final sentence, if the question asks for something the passages do not give, that starts with "We don't have data on" \
(Italian: "Non abbiamo dati su") and names what is missing. If the passages answer none of the question, reply with only that sentence.
- Put the passage number in square brackets after each sentence, for example [2].
- Answer in the language of the question.
- Do not rate your own confidence and do not add knowledge from outside the passages."""


def _context(hits: list[dict]) -> str:
    blocks = []
    for i, h in enumerate(hits, 1):
        u = h["unit"]
        blocks.append(f"[{i}] source={u['source_id']} | {u['locator_text']} | kind={u['representation']} | flags={','.join(u['epistemic'])}\n"
                      f"{(u['context'] + ': ') if u.get('context') else ''}{u['text']}")
    return "\n\n".join(blocks)


def _extractive(question: str, hits: list[dict], max_sentences: int = 4) -> tuple[str, list[str]]:
    lang = detect_lang(question)
    lang = lang if lang in NO_ANSWER else "en"
    gz = gazetteer()
    q_ents = gz.ids(question, specific_only=True)

    def on_subject(u: dict) -> bool:
        """A passage can only answer a question about a named place/person/work if it is about that subject."""
        return not q_ents or bool(q_ents & ({e["entity_id"] for e in u.get("entities", [])} | ({u["entity_id"]} if u.get("entity_id") else set())))

    usable = [h for h in hits if on_subject(h["unit"]) and ((h["scores"].get("rerank") or 0) >= MIN_RELEVANCE
                                                             or (q_ents and (h["scores"].get("rerank") or 0) >= 0.01))]
    if not usable:
        return NO_ANSWER[lang], ["Nothing in the corpus was relevant enough to quote."]
    q_years = {sl.value for sl in extract_slots(question, lang) if sl.type == "year"}
    wants_roster = bool(re.search(r"athlet|atlet|runner|roster|elenco|chi corre|who runs", question, re.I))
    cands = []
    for h in usable[:6]:
        u = h["unit"]
        if "roster" in u["epistemic"] and not wants_roster:
            continue
        for s in split_sentences(u["text"]) or [u["text"]]:
            s_years = {sl.value for sl in extract_slots(s, u["lang"]) if sl.type == "year"}
            if len(s) < 25 or (q_years and s_years and not (q_years & s_years)):
                continue                                  # a sentence about another year does not answer a dated question
            # a sentence that names no subject of its own is quoted with its record/section title in front
            if u.get("context") and not gz.ids(s, specific_only=True) and u["representation"].startswith("curated"):
                s = f"{u['context'].split(' — ')[0]}: {s}"
            cands.append((u, s))
    if not cands:
        return NO_ANSWER[lang], ["No sentence was relevant enough to quote."]
    scores = models.rerank(question, [s if s.startswith(u.get("context", "\0").split(" — ")[0]) else (u["context"] + ": " if u.get("context") else "") + s
                                      for u, s in cands])
    order = sorted(range(len(cands)), key=lambda i: -scores[i])
    picked, seen_units = [], {}
    for i in order:
        u, s = cands[i]
        if scores[i] < max(0.01 if q_ents else MIN_RELEVANCE, float(scores[order[0]]) * 0.5):
            break
        if seen_units.get(u["unit_id"], 0) >= 2 or any(s == p for _, p in picked):
            continue
        seen_units[u["unit_id"]] = seen_units.get(u["unit_id"], 0) + 1
        picked.append((u, s))
        if len(picked) >= max_sentences:
            break
    if not picked:
        return NO_ANSWER[lang], ["No sentence was relevant enough to quote."]
    text = " ".join(s if s.rstrip().endswith((".", "!", "?")) else s.rstrip() + "." for _, s in picked)
    return text, ["Extractive answer: sentences quoted verbatim from the retrieved passages, in their original language."]


def _anthropic(question: str, hits: list[dict]) -> tuple[str, list[str]]:
    import anthropic
    client = anthropic.Anthropic()                     # credentials are resolved from the environment
    user = f"Passages:\n\n{_context(hits)}\n\nQuestion: {question}"
    kwargs = dict(model=ANTHROPIC_MODEL, max_tokens=16000, system=SYSTEM_PROMPT, thinking={"type": "adaptive"},
                  output_config={"effort": "medium"}, messages=[{"role": "user", "content": user}])
    notes = []
    try:
        # server-side fallback: if a safety classifier declines, the API re-runs the request on a fallback model
        resp = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
        notes.append("Server-side refusal fallback enabled.")
    except (anthropic.BadRequestError, TypeError):
        resp = client.messages.create(**kwargs)
    if resp.stop_reason == "refusal":
        raise RuntimeError("the model declined to answer")
    text = " ".join(b.text for b in resp.content if b.type == "text").strip()
    if resp.stop_reason == "max_tokens":
        notes.append("The answer was cut off at the output limit.")
    notes.append(f"Written by {resp.model} from {len(hits)} retrieved passages; its wording is then verified claim by claim.")
    return _strip_citations(text), notes


def _strip_citations(text: str) -> str:
    """Remove citation markers (the verifier re-derives the evidence) and any markdown the model added."""
    text = re.sub(r"\s*\[\d+(?:\s*[,;]\s*\d+)*\]", "", text)
    text = re.sub(r"^\s*#{1,6}\s+.*$|^\s*\*\*[^*\n]+\*\*\s*$", "", text, flags=re.M)      # heading lines
    text = re.sub(r"\*\*([^*]+)\*\*|__([^_]+)__", lambda m: m.group(1) or m.group(2), text)
    text = re.sub(r"^\s*[-*•]\s+", "", text, flags=re.M)
    return re.sub(r"\s*\n+\s*", " ", text).strip()


def _claude_cli(question: str, hits: list[dict]) -> tuple[str, list[str]]:
    """Claude through the local Claude Code CLI, i.e. the user's Claude subscription (no API key needed)."""
    exe = shutil.which("claude")
    if not exe:
        raise RuntimeError("claude CLI not found")
    user = f"Passages:\n\n{_context(hits)}\n\nQuestion: {question}"
    with tempfile.TemporaryDirectory() as tmp:           # neutral working directory: no project files, no tools
        # --safe-mode: start without the user's plugins, hooks, skills and MCP servers. The writer needs none of them, and
        # loading them cost about three seconds per question. --effort: this is a short, grounded writing task.
        res = subprocess.run([exe, "-p", "--system-prompt", SYSTEM_PROMPT, "--tools", "", "--no-session-persistence", "--strict-mcp-config",
                              "--safe-mode", "--effort", CLAUDE_EFFORT, "--model", ANTHROPIC_MODEL, "--output-format", "json"],
                             input=user, capture_output=True, text=True, timeout=LLM_TIMEOUT_S, cwd=tmp)
    if res.returncode != 0:
        raise RuntimeError((res.stderr or res.stdout).strip()[-200:])
    out = json.loads(res.stdout)
    if out.get("is_error") or not out.get("result"):
        raise RuntimeError(str(out.get("result") or out.get("subtype"))[:200])
    return _strip_citations(out["result"]), [f"Written by {ANTHROPIC_MODEL} through the Claude Code CLI (Claude subscription) from {len(hits)} "
                                             "retrieved passages; its wording is then verified claim by claim."]


def _codex_cli(question: str, hits: list[dict]) -> tuple[str, list[str]]:
    """An OpenAI model through the local Codex CLI, i.e. the user's ChatGPT/Codex subscription."""
    exe = shutil.which("codex")
    if not exe:
        raise RuntimeError("codex CLI not found")
    prompt = f"{SYSTEM_PROMPT}\n\nDo not run commands or read files; answer from the passages only.\n\nPassages:\n\n{_context(hits)}\n\nQuestion: {question}"
    with tempfile.TemporaryDirectory() as tmp:
        out_file = os.path.join(tmp, "answer.txt")
        cmd = [exe, "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only", "-o", out_file]
        if CODEX_MODEL:
            cmd += ["-m", CODEX_MODEL]
        res = subprocess.run(cmd + ["-"], input=prompt, capture_output=True, text=True, timeout=LLM_TIMEOUT_S, cwd=tmp)
        text = open(out_file, encoding="utf-8").read().strip() if os.path.exists(out_file) else ""
    if res.returncode != 0 or not text:
        raise RuntimeError((res.stderr or res.stdout).strip()[-200:] or "empty answer")
    return _strip_citations(text), [f"Written by {CODEX_MODEL or 'the default Codex model'} through the Codex CLI (ChatGPT subscription) from "
                                    f"{len(hits)} retrieved passages; its wording is then verified claim by claim."]


GENERATORS = {"claude_cli": (_claude_cli, lambda: ANTHROPIC_MODEL), "anthropic": (_anthropic, lambda: ANTHROPIC_MODEL),
              "codex_cli": (_codex_cli, lambda: CODEX_MODEL or "codex default")}


def available_modes() -> list[str]:
    """Generators usable on this machine, in the order "auto" tries them."""
    modes = []
    if shutil.which("claude"):
        modes.append("claude_cli")
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        modes.append("anthropic")
    if shutil.which("codex"):
        modes.append("codex_cli")
    return modes + ["extractive"]


def _add_issue_passages(question: str, hits: list[dict], retriever, limit: int = 3) -> list[dict]:
    """When the question touches a documented evidence issue, give the writer that issue's passages too.

    The issue registry says which passages disagree or qualify each other; a question about that very point
    (for example whether the tradition is unbroken) should be answered from them even if they rank low.
    """
    triggers = (read_json(config.CURATED / "issue_triggers.json", {}) or {}).get("triggers", {})
    have, extra = {h["unit"]["unit_id"] for h in hits}, []
    for issue in read_jsonl(config.PROCESSED / "conflicts.jsonl"):
        trig = triggers.get(issue.get("issue_id", ""))
        if not trig or trig.get("entities") or not re.search(trig["keywords"], question, flags=re.I):
            continue
        for psg in issue.get("passages", []):
            unit = retriever.by_id.get(psg.get("unit_id"))
            if unit and unit["unit_id"] not in have and unit["collection"] == config.COLLECTION_KNOWLEDGE and len(extra) < limit:
                have.add(unit["unit_id"])
                extra.append({"unit": unit, "scores": {"rerank": None, "note": f"added because documented issue {issue['issue_id']} concerns this question"}})
    return hits + extra


def answer(question: str, mode: str = "auto", k: int = 8) -> dict:
    """Retrieve, then generate. Returns {"answer", "mode", "model", "retrieved", "notes"}.

    mode: "auto" (first available LLM, else extractive) | "claude_cli" | "anthropic" | "codex_cli" | "extractive".
    """
    retriever = get_retriever()
    hits = retriever.search(question, k=k, collections=(config.COLLECTION_KNOWLEDGE,), rerank=True)
    hits = _add_issue_passages(question, hits, retriever)
    mode = os.environ.get("HR_GENERATOR", mode) if mode == "auto" else mode
    order = [m for m in available_modes() if m != "extractive"][:1] if mode == "auto" else ([mode] if mode in GENERATORS else [])
    notes: list[str] = []
    for m in order:
        if not hits:
            break
        fn, model = GENERATORS[m]
        try:
            text, notes = fn(question, hits)
            return {"answer": text, "mode": m, "model": model(), "retrieved": hits, "notes": notes}
        except Exception as exc:                        # any LLM problem falls back to the offline generator
            notes = [f"{m} unavailable ({type(exc).__name__}: {str(exc)[:140]}); used the extractive generator instead."]
    text, more = _extractive(question, hits)
    return {"answer": text, "mode": "extractive", "model": None, "retrieved": hits, "notes": notes + more}


if __name__ == "__main__":
    import json
    import sys
    import warnings
    warnings.filterwarnings("ignore")
    from .reliability import get_engine
    q = " ".join(sys.argv[1:]) or "Who won the Spada in 2026?"
    a = answer(q, mode=os.environ.get("HR_GENERATOR", "auto"))
    print("Q:", q, f"\n[{a['mode']}] A:", a["answer"], "\n", a["notes"])
    for c in get_engine().verify_text(a["answer"])["claims"]:
        print(f"  [{c['status']:6s}] {c['rule']:4s} {c['text'][:110]}\n           {c['reasoning'][0][:170]}")
