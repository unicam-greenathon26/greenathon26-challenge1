"""Question-level evaluation (tests/questions_eval.jsonl).

Each question is answered (extractive mode by default, so no LLM is needed), the answer is broken
into claims and verified, and the result is checked against the expectations of the test:

  must_cite_sources        every listed source id appears among the evidence shown for the answer
  must_cite_any            at least one of the listed source ids appears
  expected_statuses_include  at least one claim has one of these labels
  must_not_be_all_green    the answer is not entirely GREEN (a conflict or gap must stay visible)
  expect_abstention        nothing is asserted as verified: the answer abstains or has no GREEN claim
  (always)                 no AI-generated description and no hackathon instruction is used as evidence

    python -m heritage_rag.evaluate_questions [--mode extractive|auto]
"""
from __future__ import annotations
import argparse
import re
import warnings

warnings.filterwarnings("ignore")

from . import config                                   # noqa: E402
from .util import read_jsonl, write_json               # noqa: E402

_ABSTAIN = re.compile(r"not (established|found|stated|documented|available)|no (evidence|source|passage|information)|cannot|"
                      r"do(es)? not (say|state|contain|establish)|non (è|risulta|sono|ho trovato)|nessun[ao]? (fonte|passaggio|informazione)", re.I)
_FORBIDDEN = {"ai_description", "hackathon_instruction"}


def _evidence(verified: dict) -> list[dict]:
    out = []
    for c in verified["claims"]:
        for key in ("supporting", "partially_supporting", "contradicting", "related_passages"):
            out += c.get(key, [])
    return out


def run(mode: str = "extractive", verbose: bool = True) -> dict:
    from .generate import answer            # imported here: the generator is a separate module
    from .reliability import get_engine
    eng = get_engine()
    results = []
    for q in read_jsonl(config.ROOT / "tests" / "questions_eval.jsonl"):
        ans = answer(q["question"], mode=mode)
        text = ans.get("answer") or ""
        ver = eng.verify_text(text) if text.strip() else {"claims": [], "summary": {"GREEN": 0, "ORANGE": 0, "RED": 0, "GREY": 0}}
        ev = _evidence(ver)
        cited = {s for e in ev for s in e.get("source_ids", [e.get("source_id")]) if s}
        cited |= {s for c in ver["claims"] for i in c.get("issues", []) for s in (i.get("source_ids") or [])}
        retrieved = {s for h in ans.get("retrieved", []) for s in (h.get("unit", h).get("source_ids") or [])}
        statuses = {k: v for k, v in ver["summary"].items() if v}
        checkable = [c for c in ver["claims"] if c["status"] != "GREY"]
        failed = []
        missing = [s for s in q.get("must_cite_sources", []) if s not in cited | retrieved]
        if missing:
            failed.append(f"sources not cited: {', '.join(missing)}")
        if q.get("must_cite_any") and not (set(q["must_cite_any"]) & (cited | retrieved)):
            failed.append(f"none of {q['must_cite_any']} cited")
        want = q.get("expected_statuses_include") or []
        if want and not any(statuses.get(s) for s in want):
            failed.append(f"no claim labelled {'/'.join(want)}")
        if q.get("must_not_be_all_green") and checkable and all(c["status"] == "GREEN" for c in checkable):
            failed.append("answer is entirely GREEN")
        if q.get("expect_abstention") and statuses.get("GREEN") and not _ABSTAIN.search(text):
            failed.append("asserts verified content where an abstention was expected")
        bad = sorted({e["unit_id"] for e in ev if e.get("representation") in _FORBIDDEN})
        if bad:
            failed.append(f"inadmissible evidence used: {bad[:3]}")
        results.append({"id": q["id"], "category": q["category"], "lang": q.get("lang"), "question": q["question"],
                        "expected_behaviour": q.get("expected_behaviour"), "answer": text, "answer_mode": ans.get("mode"), "model": ans.get("model"),
                        "statuses": statuses, "cited_sources": sorted(cited), "passed": not failed, "failed_checks": failed,
                        "claims": [{"text": c["text"], "status": c["status"], "verdict": c.get("verdict"), "rule": c.get("rule")} for c in ver["claims"]]})
        if verbose:
            print(f"{'ok ' if not failed else 'XX '} {q['id']:4s} {q['category']:13s} {str(statuses):44s} | {q['question'][:60]}")
            for f in failed:
                print("       -", f)
    cats = sorted({r["category"] for r in results})
    summary = {"questions": len(results), "passed": sum(r["passed"] for r in results), "mode": mode,
               "by_category": {c: f"{sum(r['passed'] for r in results if r['category'] == c)}/{sum(1 for r in results if r['category'] == c)}" for c in cats},
               "failures": [{"id": r["id"], "question": r["question"], "failed_checks": r["failed_checks"]} for r in results if not r["passed"]]}
    out = {"summary": summary, "results": results}
    write_json(config.PROCESSED / "eval_questions_results.json", out)
    if verbose:
        print(f"\n{summary['passed']} / {summary['questions']} questions passed;", summary["by_category"])
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="extractive")
    run(ap.parse_args().mode)
