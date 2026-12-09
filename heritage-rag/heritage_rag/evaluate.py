"""Evaluate the reliability engine on the labelled test claims (tests/claims_eval.jsonl).

  python -m heritage_rag.evaluate            # table + summary
  python -m heritage_rag.evaluate --json     # write data/processed/eval_results.json too
"""
from __future__ import annotations
import argparse
import warnings

warnings.filterwarnings("ignore")

from . import config                                   # noqa: E402
from .reliability import get_engine                    # noqa: E402
from .util import read_jsonl, write_json               # noqa: E402


def run(verbose: bool = True) -> dict:
    eng = get_engine()
    rows = read_jsonl(config.ROOT / "tests" / "claims_eval.jsonl")
    out = []
    for r in rows:
        v = eng.verify_claim(r["claim"])
        ok = v["status"] in r["expected"]
        out.append({"id": r["id"], "category": r["category"], "claim": r["claim"], "expected": r["expected"], "got": v["status"],
                    "verdict": v["verdict"], "rule": v["rule"], "ok": ok, "reasoning": v["reasoning"][:1],
                    "supporting": [(t["unit_id"], t["nli"]["entailment"]) for t in v["supporting"]][:3],
                    "partial": [(t["unit_id"], t["nli"]["entailment"], t["checks"]["dates_and_figures_missing"], t["checks"]["names_missing"]) for t in v["partially_supporting"]][:2],
                    "contradicting": [(t["unit_id"], t["nli"]["contradiction"]) for t in v["contradicting"]][:3]})
        if verbose:
            print(f"{'ok ' if ok else 'XX '} {r['id']} exp={'/'.join(r['expected']):10s} got={v['status']:6s} {v['rule']:4s} {v['verdict'][:34]:34s} | {r['claim'][:70]}")
            if not ok:
                print("      sup:", out[-1]["supporting"], "par:", out[-1]["partial"], "con:", out[-1]["contradicting"])
    cats = sorted({r["category"] for r in out})
    unsafe = [r["id"] for r in out if r["got"] == "GREEN" and "GREEN" not in r["expected"]]
    summary = {"claims": len(out), "correct": sum(r["ok"] for r in out), "accuracy": round(sum(r["ok"] for r in out) / len(out), 3),
               "false_green": unsafe, "by_category": {c: f"{sum(r['ok'] for r in out if r['category'] == c)}/{sum(1 for r in out if r['category'] == c)}" for c in cats},
               "failures": [{k: r[k] for k in ("id", "claim", "expected", "got", "verdict")} for r in out if not r["ok"]]}
    if verbose:
        print("\n", summary["correct"], "/", summary["claims"], "correct; false GREEN:", unsafe, "\n", summary["by_category"])
    return {"summary": summary, "results": out}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    res = run()
    if args.json:
        write_json(config.PROCESSED / "eval_results.json", res)
