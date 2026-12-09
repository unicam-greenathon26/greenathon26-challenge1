"""The reliability engine: claim-level evidence verification with GREEN / ORANGE / RED labels.

For every factual claim in an answer the engine
  1. retrieves candidate passages (hybrid search + reranker) from the admissible knowledge corpus,
  2. tests each passage against the claim with a natural-language-inference model
     (passage = premise, claim = hypothesis) and with deterministic checks on dates, figures and names,
  3. groups the supporting sources into independent witnesses (copies, translations and
     same-publisher pages count once),
  4. applies explicit, ordered rules (R1..R11 below) and returns the label together with the rule,
     the reasoning, and the exact supporting / contradicting passages.

What the label means
  GREEN   supported by an explicit passage from a credible source, nothing in the corpus disputes it
  ORANGE  uncertain: sources conflict, support is partial, hedged, weak, traditional or hypothetical
  RED     no supporting evidence in the corpus (optionally: the corpus says otherwise)
A label describes the evidence in THIS corpus. GREEN is "supported by the cited source", not
"proven true"; RED is "not established here", not "false".

What is deliberately NOT used
  * the generator's own confidence (never read, never requested);
  * retrieval similarity as a proxy for truth: similarity only selects which passages get tested.
"""
from __future__ import annotations
import re
from functools import lru_cache

from . import config, models
from .entities import check_names, gazetteer
from .retrieve import Retriever, get_retriever
from .slots import compare, extract_slots, slots_json
from .sources import witness_groups
from .util import detect_lang, fold, read_json, read_jsonl, split_sentences, tokenize

_TIME_TYPES = ("year", "date", "edition", "century")
GROUP_NAMES = {"ASSOCIAZIONE_CORSA": "the festival association", "COMUNE_CAMERINO": "the Comune di Camerino", "MIC_ICCD": "the Ministry of Culture catalogue (ICCD)",
               "ARCIDIOCESI_CAMERINO": "the Archdiocese of Camerino", "UNIBO_ZERI": "the Fondazione Zeri catalogue (University of Bologna)",
               "UNICAM": "the University of Camerino", "UNIVPM": "the Polytechnic University of Marche", "ARCH_CONSORTIUM": "the ARCH research consortium",
               "REGIONE_MARCHE": "the Regione Marche", "SNS": "the Scuola Normale Superiore", "INGV": "INGV", "ROCCA_VARANO_CAPTIONS": "the Rocca Varano captions",
               "ORGANIZER_MEDIA": "the organizers' photo collection"}
PREMODERN_AUTHORITATIVE = {"institutional_catalogue", "scholarly_publication", "municipal_heritage", "church_archive", "government_document",
                           "holy_see_document", "state_archive"}
LABELS = {"GREEN": "Verified against sources", "ORANGE": "Uncertain or conflicting", "RED": "No supporting evidence", "GREY": "Not a factual claim"}

_PREMODERN_WORDS = re.compile(r"medieval|middle ages|medioev|medieval[ei]|renaissance|rinasciment|ancient(ly)?|antic[oahi]+\b|centuries ago|secoli fa|"
                              r"da varano (lord|rule|signoria)|signoria|lordship|duchy|ducato", re.I)
_AUTHENTICITY = re.compile(r"\b(original(ly)?|authentic|genuine|unchanged|dates? back|risale|risalgono|originale|originari[oa]|autentic[oaihe]+|"
                           r"same as in|identical to|medieval (route|text|document|costume|proclamation)|transcri(bed|ption)|trascri)", re.I)
_CURRENT = re.compile(r"\b(today|currently|now(adays)?|at present|is open|is closed|open to (the )?(public|visitors)|can be visited|accessible|"
                      r"oggi|attualmente|ora|è aperto|è aperta|è chiuso|è chiusa|visitabile|accessibile|inagibile)\b", re.I)
_HEDGE = re.compile(r"attribut|attribuit|perhaps|possibly|probabl|forse|tradition|tradizion|legend|leggend|according to|secondo|is said|si dice|"
                    r"reported(ly)?|riporta|claims?\b|sostiene|qualified|uncertain|incert|allegedly|hypothe|ipote|may have|might have|potrebbe", re.I)
_ABSTAIN = re.compile(r"\bwe (do not|don[’']t) have (any )?(data|information|evidence)|\bnon abbiamo (dati|informazioni)|"
                      r"\b(the|these|approved|available)? ?(sources?|corpus|documents?|passages?) (do(es)? not|don't|doesn't) (say|state|mention|establish|contain|specify|provide|answer)|"
                      r"(is|are|was) not (established|stated|documented|mentioned|specified) (in|by|from) the (sources?|corpus)|"
                      r"no (evidence|information|source) (in|from|among) the (sources?|corpus)|i (could|was) not|unable to (find|determine)|"
                      r"le fonti (approvate )?non (contengono|dicono|indicano|riportano)|non (ho trovato|risulta dalle fonti)|nessuna fonte", re.I)
_META = re.compile(r"^(here is|here are|in summary|to summari[sz]e|overall|note that|please note|i hope|let me|sure[,!]|certainly|ecco|in sintesi|riassumendo)\b", re.I)
_LEAD = re.compile(r"^(?:[-•*]\s*|\d+[.)]\s+|(?:according to (?:the )?(?:sources?|documents?|booklet|corpus)|secondo le fonti|based on the sources),?\s*)", re.I)
_PRONOUN = re.compile(r"^(it|its|esso|essa|il suo|la sua)\b[\s’']", re.I)
_ABOUT_PASSAGES = re.compile(r"\b(the|these|those|no|two|both|other|retrieved) (passages?|excerpts?)\b|\bpassages? (is|are|do|does|give|gives|say|says|mention)\b|"
                             r"\b(i|nei|dei|nessun[o]?|questi) (passaggi|brani)\b|\b(passaggi|brani) (non|sono|indicano|riportano)\b", re.I)
_ANSWER_PARTICLE = re.compile(r"^(?:yes|no|sì|si|not exactly|non esattamente)\s*[,;:—–-]\s+", re.I)
_LEAD_ATTRIBUTION = re.compile(r"^(the |il |la |l[’'])?[\w’' ]{3,45}? (says|states|reports|notes|writes|explains|afferma|riporta|dice|scrive|sostiene) (?:that |che )?(?=[A-ZÀ-Ý\d]|the |a |an |il |la |lo |i |le |gli |un )", re.I)
_ATTRIBUTION = re.compile(r",?\s*\b(according to|as (stated|reported|described) (by|in)|secondo|stando a|come riporta(to)? (da|in))\b[^,.;]{3,70}?(?=[,.;]|$)", re.I)
_VERB_HINT = re.compile(r"\b(is|are|was|were|has|have|had|be|been|won|built|made|founded|held|dates?|took|takes|runs?|ran|starts?|finish|contains?|"
                        r"records?|describes?|attribut\w+|located|stands?|became|include\w*|consists?|shows?|depicts?|"
                        r"è|sono|era|erano|fu|furono|ha|hanno|aveva|vinse|vinto|nasce|nacque|costruit\w+|realizzat\w+|fondat\w+|si trova|"
                        r"si svolg\w+|parte|arriva|comprende|contiene|risale|venne|viene|divenne)\b", re.I)


# ------------------------------------------------------------------------- claim decomposition
def decompose(text: str) -> list[dict]:
    """Break an answer into individual checkable claims (deterministic, no LLM)."""
    gz = gazetteer()
    claims, topic = [], None
    text = re.sub(r"\[[^\]]{0,40}\]|\(source[^)]*\)", "", text)                      # drop inline citation markers
    for s_idx, sent in enumerate(split_sentences(re.sub(r"\n\s*[-•*]\s*", ". ", text))):
        parts = [p.strip() for p in re.split(r";\s+", sent) if p.strip()]
        lead = re.match(r"((?:In|Nel|On|Il|Nell[’']anno)\s+\d{4}),?\s", sent)
        sent_topic = None
        expanded = []
        for p in parts:
            # split two independent statements joined by "and"/"e" when each has its own verb and a figure or name
            m = re.search(r",?\s+(?:and|e|ed|while|mentre|whereas)\s+(?=(?:the|il|la|lo|i|gli|le|its|their|it|he|she|they)\b)", p, flags=re.I)
            if m and not _ABSTAIN.search(p) and _VERB_HINT.search(p[:m.start()]) and _VERB_HINT.search(p[m.end():]) \
                    and len(p[:m.start()].split()) >= 4 and len(p[m.end():].split()) >= 4:     # "We don't have data on X and Y" stays whole
                expanded += [p[:m.start()].strip(), p[m.end():].strip()]
            else:
                expanded.append(p)
        for p in expanded:
            original = p
            p = _LEAD.sub("", p).strip().rstrip(",")
            if not p:
                continue
            resolved = p
            if _PRONOUN.match(p) and topic:
                m = _PRONOUN.match(p)
                pron = m.group(1).lower()
                rest = p[m.end():].lstrip()
                if pron in ("its", "il suo", "la sua"):
                    resolved = f"{topic}: {p}"
                else:
                    resolved = f"{topic} {rest}"
            ents = [m for m in gz.find(p) if not m["generic"]]
            if ents:
                topic = sent_topic = ents[0]["name"]
            elif resolved == p and len(expanded) > 1:
                # a later part of the same sentence inherits its date and subject ("In 2026, X won; the Palio went to Y")
                if lead and not re.search(r"\b\d{4}\b", p):
                    resolved = f"{lead.group(1)}, {p[0].lower() + p[1:]}"
                if sent_topic and not re.match(r"(In|Nel)\s+\d{4}", resolved):
                    resolved = f"{sent_topic}: {resolved}"
            # the attribution ("according to the association") is kept in `original`; the bare statement is what gets tested
            resolved = _ANSWER_PARTICLE.sub("", resolved)       # "Yes, ..." / "No, ...": the particle answers the question, it is not part of the fact
            stripped = _ATTRIBUTION.sub("", _LEAD_ATTRIBUTION.sub("", resolved)).strip(" ,")
            if len(stripped.split()) >= 4:
                resolved = stripped[0].upper() + stripped[1:]
            resolved = re.sub(r"\.{2,}$", ".", resolved)
            reason = None
            words = p.split()
            if p.endswith("?"):
                reason = "question"
            elif len(words) < 4:
                reason = "too short to be a statement"
            elif _META.match(p):
                reason = "framing sentence, not a statement about the sources"
            elif _ABSTAIN.search(p):
                reason = "statement that information is missing (nothing to verify)"
            elif _ABOUT_PASSAGES.search(p):
                reason = "statement about the retrieved passages, not about the subject"
            elif len(resolved.split()) < 6 and not _VERB_HINT.search(resolved) and not extract_slots(resolved) and not gz.find(resolved):
                reason = "no verifiable content (no figure, date, name or assertion)"
            if not resolved.endswith((".", "!", "?")):
                resolved += "."
            claims.append({"claim_id": f"C{len(claims) + 1:02d}", "text": resolved, "original": original, "sentence_index": s_idx,
                           "checkable": reason is None, "skip_reason": reason, "coreference_resolved": resolved.rstrip(".") != p.rstrip(".")})
    return claims


# ------------------------------------------------------------------------------- the engine
class ReliabilityEngine:
    def __init__(self, retriever: Retriever | None = None):
        self.r = retriever or get_retriever()
        self.gz = gazetteer()
        self.issues = read_jsonl(config.PROCESSED / "conflicts.jsonl")
        self.triggers = (read_json(config.CURATED / "issue_triggers.json", {}) or {}).get("triggers", {})
        # short sections (e.g. an object description split over several one-line paragraphs) can be read as one passage
        sec: dict[tuple, list[str]] = {}
        for u in self.r.units:
            if u.get("section") and u["representation"] == "verbatim_text" and u["collection"] == config.COLLECTION_KNOWLEDGE:
                sec.setdefault((u["source_id"], u.get("lang"), u["section"]), []).append(u["text"])
        self.section_text = {k: " ".join(v) for k, v in sec.items() if len(v) > 1 and sum(map(len, v)) <= 1600}
        self.folded = {u["unit_id"]: fold(u["text"]) for u in self.r.units
                       if u["collection"] == config.COLLECTION_KNOWLEDGE and u["evidence_weight"] != "none"}
        # units that a build-time conflict links to each other (so the other side is always tested)
        self.counterparts: dict[str, set[tuple[str, str]]] = {}
        for issue in self.issues:
            if issue.get("origin") not in ("quantity_scan", "results_crosscheck", "graph_scan"):
                continue
            ids = [p["unit_id"] for p in issue.get("passages", []) if p.get("unit_id")]
            for a in ids:
                for b in ids:
                    if a != b:
                        self.counterparts.setdefault(a, set()).add((b, issue["issue_id"]))

    def _aliases(self, unit_id: str) -> set[str]:
        """A unit together with the units it duplicates or translates."""
        out, u = {unit_id}, self.r.by_id.get(unit_id, {})
        if u.get("duplicate_of"):
            out.add(u["duplicate_of"])
        if u.get("translation_of"):
            out |= self._aliases(u["translation_of"]["unit_id"])
        for a in u.get("also_in", []):
            if isinstance(a, dict) and a.get("unit_id"):
                out.add(a["unit_id"])
        return out

    def _topic(self, unit: dict) -> str:
        grp = self.r.sources.get(unit["source_id"], {}).get("independence_group")
        return "Camerino. " + ("Corsa alla Spada e Palio. " if grp == "ASSOCIAZIONE_CORSA" else "")

    # ---- evidence testing ----------------------------------------------------------------
    def _windows(self, unit: dict) -> list[str]:
        ctx = (unit["context"] + ": ") if unit.get("context") else ""
        sents = split_sentences(unit["text"])
        wins = [ctx + unit["text"]] if len(unit["text"]) <= 1300 else []
        section = self.section_text.get((unit["source_id"], unit.get("lang"), unit.get("section")))
        if section:
            wins.append(ctx + section)
        if len(sents) > 1:
            wins += [ctx + s for s in sents if len(s) > 20]
            wins += [ctx + a + " " + b for a, b in zip(sents, sents[1:])]
        return list(dict.fromkeys(wins))[:14] or [ctx + unit["text"][:1300]]

    def _test(self, claim: str, lang: str, hits: list[dict]) -> list[dict]:
        c_slots = extract_slots(claim, lang)
        pairs, owner = [], []
        for hi, h in enumerate(hits):
            for w in self._windows(h["unit"]):
                pairs.append((w, claim))
                owner.append(hi)
        probs = models.nli(pairs)
        out = []
        for hi, h in enumerate(hits):
            u = h["unit"]
            rows = [(pairs[k][0], probs[k]) for k in range(len(pairs)) if owner[k] == hi]
            ent_w, ent_p = max(rows, key=lambda r: r[1][0])
            con_w, con_p = max(rows, key=lambda r: r[1][2])
            ctx = u.get("context", "")
            section = self.section_text.get((u["source_id"], u.get("lang"), u.get("section"))) or ""
            p_slots = extract_slots(ctx + ". " + u["text"], u["lang"])              # the passage itself
            slot_own = compare(c_slots, p_slots)
            slot_full = compare(c_slots, p_slots + extract_slots(section, u["lang"]))    # plus its short section, for support only
            names = check_names(claim, u["text"] + " " + section, ctx + " " + self._topic(u))
            ents_shared = sorted(set(names["entities_in_claim"]) & {e["entity_id"] for e in u.get("entities", [])})
            topical = h.get("forced_topical") or (h["scores"].get("rerank") or 0) >= config.TOPICAL_RERANK_MIN or bool(ents_shared)
            slots_ok = not slot_full["missing"]
            names_ok = not names["missing_specific_entities"] and not names["missing_names"]
            has_time = any(sl.type in _TIME_TYPES for sl in c_slots)
            time_ok = not any(sl.type in _TIME_TYPES for sl in slot_own["missing"])
            p_has_time = any(sl.type in _TIME_TYPES for sl in p_slots)
            e, c = float(ent_p[0]), float(con_p[2])
            qty_strong = any(x.get("strong") for x in slot_own["conflicts"])
            verified_figures = len(slot_full["matched"]) >= 2 and e >= 0.65 and c < 0.10   # two or more figures/dates literally matched
            prose = u["representation"] not in ("verbatim_text_reflowed", "ocr_text", "filename_caption", "machine_transcript")
            kind = None
            # The NLI model sometimes "entails" a claim from a passage that merely shares a date. When claim and passage are in
            # the same language, most of the claim's content words must actually occur in the passage before it can count as support.
            coverage = None
            if u["lang"] == lang:
                c_tok = set(tokenize(claim, lang))
                coverage = len(c_tok & set(tokenize(ctx + " " + u["text"] + " " + section, lang))) / max(1, len(c_tok))
            worded = coverage is None or coverage >= config.SUPPORT_MIN_WORD_COVERAGE
            # A sentence that states the claim cleanly supports it even if another sentence of the same paragraph (about something
            # else) scores as "contradiction"; a differing figure or date in the paragraph still blocks this.
            clean_window = e >= config.NLI_ENTAIL_STRONG and float(ent_p[2]) < 0.10 and not slot_own["conflicts"]
            if (e >= config.NLI_ENTAIL_STRONG or verified_figures) and slots_ok and names_ok and (e > c or clean_window) and worded:
                stance = "supports"
            else:
                if topical and qty_strong and (names_ok or h.get("via_issue")):
                    kind = "different_figure"          # same kind of quantity, incompatible value, same subject
                elif topical and prose and c > e:
                    if names_ok and time_ok and c >= 0.90 and e < 0.20 and u["lang"] == lang:
                        kind = "same_subject_says_otherwise"   # same language only: a cross-lingual score alone is not a conflict
                    elif names_ok and has_time and not time_ok and p_has_time and c >= config.NLI_CONTRA_STRONG:
                        kind = "different_date"        # same subject, another date
                    elif has_time and time_ok and not names_ok and c >= config.NLI_CONTRA_STRONG:
                        kind = "different_name"        # same date/edition, another person or place
                if kind:
                    stance = "contradicts"
                elif e >= config.NLI_ENTAIL_WEAK and e > c and (slots_ok or names_ok):
                    stance = "partial"
                else:
                    stance = "neutral"
            if u["representation"] == "curated_issue_note" and stance == "supports":
                stance = "neutral"              # a note about a conflict is not evidence for either side
            src = self.r.sources.get(u["source_id"], {})
            passage = (con_w if stance == "contradicts" and kind != "different_figure" else ent_w)
            if kind == "different_figure":       # show the sentence that carries the differing figure
                best = max(split_sentences(u["text"]) or [u["text"]], key=lambda snt: len(compare(c_slots, extract_slots(snt, u["lang"]))["conflicts"]))
                passage = best
            passage = passage[len(ctx) + 2:] if ctx and passage.startswith(ctx + ": ") else passage
            out.append({
                "unit_id": u["unit_id"], "stance": stance, "source_id": u["source_id"], "source_ids": u["source_ids"],
                "source_title": src.get("title"), "publisher": src.get("publisher"), "authors": src.get("authors") or [],
                "url": src.get("url") or src.get("landing_url"), "evidence_class": src.get("evidence_class"),
                "independence_group": src.get("independence_group"), "locator": u["locator"], "locator_text": u["locator_text"],
                "passage": passage, "full_passage": u["text"], "context": ctx, "lang": u["lang"], "representation": u["representation"],
                "evidence_weight": u["evidence_weight"], "epistemic": u["epistemic"], "time_scope": u.get("time_scope"),
                "section_author": u.get("section_author"), "also_in": u.get("also_in", []), "translation_of": u.get("translation_of"),
                "media": u.get("media"), "claim_id_in_dataset": u.get("claim_id"),
                "nli": {"entailment": round(e, 3), "contradiction": round(c, 3), "model": config.NLI_MODEL.split("/")[-1]},
                "word_coverage": None if coverage is None else round(coverage, 2),
                "retrieval": dict(h["scores"], note="relevance to the claim, not reliability"),
                "contradiction_kind": kind, "via_conflict_registry": h.get("via_issue"),
                "checks": {"dates_and_figures_missing": [s.label() for s in slot_full["missing"]],
                           "dates_and_figures_matched": [s.label() for s in slot_full["matched"]],
                           "differing_values": slot_own["conflicts"], "names_missing": names["missing_specific_entities"] + names["missing_names"],
                           "shared_entities": ents_shared},
            })
        return out

    # ---- registered issues ---------------------------------------------------------------
    def _applicable_issues(self, claim: str, claim_ents: set[str], tested: list[dict]) -> list[dict]:
        out = []
        top_sources = {s for t in tested[:6] for s in t["source_ids"]}
        for issue in self.issues:
            trig = self.triggers.get(issue.get("issue_id", ""))
            if not trig:
                continue
            if not re.search(trig["keywords"], claim, flags=re.I):
                continue
            ent_ok = not trig.get("entities") or bool(claim_ents & set(trig["entities"]))
            src_ok = bool(top_sources & set(issue.get("source_ids", [])))
            if ent_ok and (src_ok or trig.get("entities")):
                out.append(dict(issue, affects_label=issue.get("origin") in ("research_dataset", "ingestion") and issue["type"] != "translation_divergence"))
        return out

    # ---- classification ------------------------------------------------------------------
    def verify_claim(self, claim: str, k: int | None = None, original: str | None = None) -> dict:
        lang = detect_lang(claim)
        lang = lang if lang in ("it", "en") else "en"
        hits = self.r.search(claim, k=k or config.EVIDENCE_TOP_K, collections=(config.COLLECTION_KNOWLEDGE,), rerank=True)
        tested = self._test(claim, lang, hits) if hits else []
        # a claim that quotes a passage word for word is supported by that passage by identity
        keys = [k for k in {fold(claim), fold(claim.split(": ", 1)[1]) if ": " in claim else ""} if len(k) >= 30]
        quoted = [uid for uid, text in self.folded.items() if any(k in text for k in keys)] if keys else []
        if quoted:
            missing = [uid for uid in quoted if uid not in {t["unit_id"] for t in tested}]
            tested += self._test(claim, lang, [{"unit": self.r.by_id[uid], "forced_topical": True, "scores": {"rerank": None}} for uid in missing[:4]])
            for t in tested:
                if t["unit_id"] in quoted and self.r.by_id[t["unit_id"]]["representation"] != "curated_issue_note":
                    t.update(stance="supports", verbatim_quotation=True, contradiction_kind=None)
        # make sure the other side of any registered conflict is tested too
        have = {t["unit_id"] for t in tested}
        extra = {}
        for t in tested:
            if t["stance"] in ("supports", "partial"):
                for alias in self._aliases(t["unit_id"]):
                    for other, issue_id in self.counterparts.get(alias, ()):
                        if other in self.r.by_id and other != t["unit_id"]:
                            extra[other] = issue_id
        if extra:
            tested = [t for t in tested if t["unit_id"] not in extra or t["stance"] == "supports"]
            extra = {u: i for u, i in extra.items() if u not in {t["unit_id"] for t in tested}}
            tested += self._test(claim, lang, [{"unit": self.r.by_id[uid], "forced_topical": True, "via_issue": iid,
                                                "scores": {"rerank": None, "note": f"added because conflict {iid} links it to a supporting passage"}}
                                               for uid, iid in extra.items()])
        c_slots = extract_slots(claim, lang)
        c_ents = self.gz.ids(claim)
        years = [s.value for s in c_slots if s.type == "year"]
        premodern = any(y < config.PREMODERN_BEFORE for y in years) or any(s.type == "century" and s.value <= 18 for s in c_slots) \
            or bool(_PREMODERN_WORDS.search(claim))
        feats = {"language": lang, "dates_and_figures": slots_json(c_slots), "entities": sorted(c_ents), "asserts_premodern_past": premodern,
                 "asserts_authenticity_or_origin": bool(_AUTHENTICITY.search(claim)), "asserts_current_status": bool(_CURRENT.search(claim)),
                 "is_hedged": bool(_HEDGE.search(original or claim))}
        sup = [t for t in tested if t["stance"] == "supports"]
        par = [t for t in tested if t["stance"] == "partial"]
        strong_full = [t for t in sup if t["evidence_weight"] == "full"]
        con_all = [t for t in tested if t["stance"] == "contradicts"]
        # With explicit support in hand, a passage about another date or another person is a different fact, not a
        # disagreement; only an incompatible figure or a same-subject, same-date denial counts as a conflict.
        sup_sections = {(self.r.by_id[t["unit_id"]]["source_id"], self.r.by_id[t["unit_id"]].get("section")) for t in sup}
        family = set()                      # a supporting passage's own duplicates and translations cannot contradict it
        for t in sup:
            family |= self._aliases(t["unit_id"]) | set(self.r.by_id[t["unit_id"]].get("translations", []))
        con_all = [t for t in con_all if t["unit_id"] not in family or t["contradiction_kind"] == "different_figure"]
        for t in tested:
            if t["stance"] == "contradicts" and t not in con_all:
                t["stance"] = "neutral"
        con = [t for t in con_all if not strong_full or t["contradiction_kind"] == "different_figure"
               or (t["contradiction_kind"] == "same_subject_says_otherwise"
                   and (self.r.by_id[t["unit_id"]]["source_id"], self.r.by_id[t["unit_id"]].get("section")) not in sup_sections)]
        for t in con_all:
            if t not in con:
                t["stance"] = "neutral"
        if not sup and con and par and all(t["checks"]["dates_and_figures_missing"] for t in par):
            for t in par:                   # same subject, but none of them gives the claim's own figure or date
                t["stance"] = "neutral"
            par = []
        issues = self._applicable_issues(claim, c_ents, tested)
        wit = witness_groups([s for t in strong_full for s in t["source_ids"]], self.r.sources)
        classes = {self.r.sources[g[0]]["evidence_class"] for g in wit} if wit else set()
        reasons: list[str] = []

        def done(status, verdict, rule):
            return self._result(claim, status, verdict, rule, reasons, sup, par, con, tested, issues, wit, feats)

        deciding = [i for i in issues if i["affects_label"]]
        missing_kind = [i for i in deciding if str(i.get("display_status", "")).startswith("missing")]
        if missing_kind and not strong_full:
            reasons.append("The corpus documents that this information is NOT available: " + " | ".join(i["reason"] for i in missing_kind))
            return done("RED", "documented_as_missing", "R1b")
        if deciding and not missing_kind:
            reasons.append("A documented evidence issue applies to this claim and is left unresolved: " + " | ".join(i["reason"] for i in deciding))
            return done("ORANGE", "documented_issue", "R4")
        if not sup and not par:
            if con:
                reasons.append(f"No passage says this, and {len(con)} passage(s) in the archive say something different (shown below).")
                return done("RED", "contradicted_by_sources", "R2")
            reasons.append("No passage in the archive says this. That means it is not established from these sources; it does not mean it is false.")
            if tested:
                reasons.append("The closest passages were checked and none of them states it (they are listed below).")
            return done("RED", "no_supporting_evidence", "R1")
        if con:
            diffs = sorted({f"{d['claim']} here, {' / '.join(map(str, d['passage']))} in another passage" for t in con for d in t["checks"]["differing_values"]})
            reasons.append(f"Sources disagree: {len(sup) + len(par)} passage(s) support this, but {len(con)} passage(s) say something incompatible"
                           + (f" ({'; '.join(diffs)})" if diffs else "") + ". Both versions are shown below; the system does not pick one.")
            return done("ORANGE", "conflicting_sources", "R3")
        if not sup:
            miss = sorted({m for t in par for m in t["checks"]["dates_and_figures_missing"] + t["checks"]["names_missing"]})
            reasons.append("Only partial support was found: the closest passages are about the same subject but do not state the whole claim"
                           + (f" (not found in them: {', '.join(miss)})." if miss else "."))
            return done("ORANGE", "partially_supported", "R5")
        if not strong_full:
            kinds = sorted({t["representation"] for t in sup})
            reasons.append(f"The only supporting text is machine-read or a bare file name ({', '.join(kinds)}). Such text can contain misreadings, "
                           "so it cannot verify a claim on its own.")
            return done("ORANGE", "weak_evidence_only", "R6")
        flags = [set(t["epistemic"]) for t in strong_full]
        if all("hypothetical_or_proposal" in f for f in flags):
            reasons.append("The supporting passages describe a hypothetical reconstruction or a design proposal, not a measured survey or a documented state.")
            return done("ORANGE", "hypothetical_reconstruction", "R7a")
        if all("tradition_or_legend" in f for f in flags) and not feats["is_hedged"]:
            reasons.append("The source presents this as tradition or legend; the claim states it as fact.")
            return done("ORANGE", "tradition_not_fact", "R7b")
        hedged_by_source: dict[str, list[bool]] = {}
        for t in strong_full:
            hedged_by_source.setdefault(t["source_id"], []).append("hedged_attribution" in t["epistemic"])
        qualifying = sorted(sid for sid, hs in hedged_by_source.items() if all(hs))
        if qualifying and not feats["is_hedged"]:
            if len(qualifying) == len(hedged_by_source):
                reasons.append("The source qualifies this statement (for example as an attribution); the claim states it without that qualification.")
            else:
                names = "; ".join(str(self.r.sources[sid].get("title"))[:70] for sid in qualifying)
                reasons.append(f"One of the supporting sources presents this only as an attribution or an inference ({names}), while another states it plainly. "
                               "The claim states it without that qualification, so it is not established as plain fact.")
            return done("ORANGE", "qualified_in_source", "R7c")
        if all("archaizing_text_undated" in f for f in flags):
            reasons.append("The only support is a text written in archaic-style Italian that the booklet prints without any date or archival reference. "
                           "It documents what is read at the modern event, not a historical document.")
            return done("ORANGE", "undated_archaizing_text", "R7d")
        if classes <= {"organizer_material"}:
            reasons.append("The only support comes from organizer-supplied material whose author and sources are not identified.")
            return done("ORANGE", "unattributed_source", "R9")
        if (premodern or feats["asserts_authenticity_or_origin"]) and not (classes & PREMODERN_AUTHORITATIVE):
            reasons.append("This is a claim about the pre-modern past (or about historical origin/authenticity), and its only support is the modern festival "
                           "association's own narrative. The association is authoritative for its event since 1982; for medieval and Renaissance history "
                           "it is a secondary account that names older documents which are not in this corpus.")
            if any("reenactment" in f for f in flags):
                reasons.append("The supporting passage is about the modern historical re-enactment, which is not by itself evidence of medieval practice.")
            return done("ORANGE", "premodern_claim_single_nonscholarly_witness", "R8")
        if feats["asserts_current_status"] and all(("not_current_status" in f) for f in flags):
            reasons.append("The claim is about the present, but the supporting record describes the situation at an earlier date "
                           f"({'; '.join(sorted({t['time_scope'] for t in strong_full if t['time_scope']}))}).")
            return done("ORANGE", "evidence_not_current", "R10")
        n = len(wit)
        if any(t.get("verbatim_quotation") for t in strong_full):
            reasons.append("The claim quotes a source passage word for word.")
        who = sorted({GROUP_NAMES.get(self.r.sources[g[0]]["independence_group"], self.r.sources[g[0]].get("publisher") or g[0]) for g in wit})
        np_ = len(strong_full)
        reasons.append(f"Stated in {np_} passage{'s' if np_ != 1 else ''} from {n} independent source{'s' if n != 1 else ''}: {', '.join(who)}. "
                       "Every date, figure and name in the statement appears in the supporting passage, and no passage in the archive contradicts it.")
        if n == 1:
            reasons.append("Only one independent source says this, so it is 'supported by that source', not independently confirmed."
                           + (" Several passages repeat it, but they come from the same publisher." if np_ > 1 else ""))
        if any(t["representation"].startswith("curated") or t["representation"] == "structured_record_rendering" for t in strong_full) and \
                not any(t["representation"] in ("verbatim_text", "table_row_transcription") for t in strong_full):
            reasons.append("The passage shown is the research team's curated note of the source (with its locator), not the source's verbatim wording.")
        return done("GREEN", "source_supported", "R11")

    def _result(self, claim, status, verdict, rule, reasons, sup, par, con, tested, issues, wit, feats) -> dict:
        related = [t for t in tested if t["stance"] == "neutral"][:3]
        return {
            "claim": claim, "status": status, "label": LABELS[status], "verdict": verdict, "rule": rule, "reasoning": reasons,
            "supporting": sup, "partially_supporting": par, "contradicting": con, "related_passages": related,
            "issues": [{k: i.get(k) for k in ("issue_id", "type", "origin", "reason", "assertions", "source_ids", "status", "raw_value", "affects_label", "passages")}
                       for i in issues],
            "independent_witnesses": len(wit), "witness_groups": wit, "claim_features": feats,
            "passages_tested": len(tested),
            "method_note": "Label derived from entailment and date/figure/name checks against retrieved source passages. "
                           "Retrieval similarity and any generator confidence are not used as evidence.",
        }

    def verify_text(self, text: str) -> dict:
        claims = decompose(text)
        results = []
        for c in claims:
            if not c["checkable"]:
                results.append(dict(c, status="GREY", label=LABELS["GREY"], verdict="not_checkable", rule="R0", reasoning=[c["skip_reason"]],
                                    supporting=[], partially_supporting=[], contradicting=[], related_passages=[], issues=[]))
            else:
                results.append(dict(c, **self.verify_claim(c["text"], original=c["original"])))
        counts = {s: sum(1 for r in results if r["status"] == s) for s in ("GREEN", "ORANGE", "RED", "GREY")}
        return {"claims": results, "summary": counts,
                "legend": {"GREEN": "supported by an explicit passage from a credible source; nothing in the corpus disputes it",
                           "ORANGE": "uncertain: conflicting, partial, hedged, traditional, hypothetical or weak evidence",
                           "RED": "no supporting evidence in the corpus (not the same as false)", "GREY": "not a factual claim"}}


@lru_cache(maxsize=1)
def get_engine() -> ReliabilityEngine:
    return ReliabilityEngine()
