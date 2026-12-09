"""Build the whole knowledge base:  python -m heritage_rag.pipeline

Stages (each writes its outputs to data/processed/):
  1 inventory + extraction      files.jsonl, extracted/, media/, ocr/
  2 source registry             sources.jsonl
  3 evidence units              units.jsonl (consolidated RAG corpus), booklet_tables.json
  4 entities                    entities.jsonl
  5 de-duplication, translation alignment
  6 indexes                     index/ (FAISS, BM25 tokens, CLIP)
  7 knowledge graph             graph.json, graph.graphml, relations.jsonl
  8 claims + contradictions     claims.jsonl, conflicts.jsonl
  9 report                      build_stats.json, docs/EXTRACTION_AND_VALIDATION_REPORT.md
"""
from __future__ import annotations
import argparse
import time
import warnings
import zipfile

warnings.filterwarnings("ignore")

from . import config, corpus, entities, graph, index, ingest, sources   # noqa: E402
from .util import read_jsonl, write_json, write_jsonl                   # noqa: E402


def ensure_extracted() -> None:
    """Extract the two archives into separate directories if that has not been done yet."""
    for key, base in (("official_dataset", config.RAW_OFFICIAL), ("organizer", config.RAW_ORGANIZER)):
        zp = config.ROOT / config.ARCHIVES[key]
        if base.exists() and any(base.rglob("*.*")):
            continue
        if not zp.exists():
            raise SystemExit(f"Missing archive: {zp}")
        base.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zp) as zf:          # zipfile sanitises member paths
            bad = zf.testzip()
            if bad:
                raise SystemExit(f"Corrupt member in {zp.name}: {bad}")
            zf.extractall(base)
        print(f"  extracted {zp.name} -> {base.relative_to(config.ROOT)}")


def build(skip_report: bool = False) -> dict:
    t0, stats = time.time(), {}

    def stage(n, name):
        print(f"[{n}] {name}  (+{time.time() - t0:.0f}s)", flush=True)

    stage(1, "inventory and extraction")
    ensure_extracted()
    files = ingest.run(verbose=False)
    stats["files"] = {"total": len(files), "by_kind": _count(f["kind"] for f in files), "by_archive": _count(f["archive_key"] for f in files),
                      "bytes": sum(f["bytes"] for f in files),
                      "manifest_sha256_checked": sum(1 for f in files if "manifest_sha256_ok" in f),
                      "manifest_sha256_failed": [f["filename"] for f in files if f.get("manifest_sha256_ok") is False],
                      "size_mismatch_vs_archive": [f["filename"] for f in files if f.get("size_matches_archive") is False]}

    stage(2, "source registry")
    srcs = sources.build_sources()
    stats["sources"] = {"total": len(srcs), "by_collection": _count(s["collection"] for s in srcs),
                        "by_evidence_class": _count(s["evidence_class"] for s in srcs),
                        "independence_groups": len({s["independence_group"] for s in srcs}),
                        "with_original_in_corpus": sum(1 for s in srcs if s.get("original_in_corpus")),
                        "with_dependencies": sum(1 for s in srcs if s.get("depends_on"))}

    stage(3, "evidence units")
    units, tables, media_issues = corpus.build_units(srcs)

    stage(4, "named entities")
    ents = entities.annotate(units)
    stats["entities"] = {"total": len(ents), "by_type": _count(e["type"] for e in ents), "by_method": _count(e["method"] for e in ents)}

    stage(5, "embeddings, de-duplication, translation alignment")
    emb = index.embed_units(units)
    stats["deduplication"] = index.deduplicate(units, emb)
    stats["translations"], translation_issues = index.align_translations(units, emb)
    write_jsonl(config.PROCESSED / "units.jsonl", units)
    stats["units"] = {"total": len(units), "by_collection": _count(u["collection"] for u in units), "by_language": _count(u["lang"] for u in units),
                      "by_representation": _count(u["representation"] for u in units), "by_evidence_weight": _count(u["evidence_weight"] for u in units),
                      "by_source": _count(u["source_id"] for u in units), "booklet_tables": {k: len(v) for k, v in tables.items()}}

    stage(6, "indexes (FAISS, BM25, CLIP)")
    stats["index"] = index.build_indexes(units, emb)

    stage(7, "knowledge graph")
    stats["graph"] = graph.build_graph(units, srcs)

    stage(8, "claims and contradiction detection")
    from . import claims, contradictions
    stats["claims"] = claims.build_claims(units)
    stats["conflicts"] = contradictions.detect(units, emb, tables, media_issues + translation_issues)

    stats["build_seconds"] = round(time.time() - t0, 1)
    stats["built_on"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_json(config.PROCESSED / "build_stats.json", stats)
    if not skip_report:
        stage(9, "extraction and validation report")
        from . import report
        report.write_report()
    print(f"done in {stats['build_seconds']}s: {len(files)} files, {len(srcs)} sources, {len(units)} units, "
          f"{stats['graph']['nodes']} graph nodes, {stats['graph']['edges']} edges, {stats['conflicts']['total']} conflicts/issues")
    return stats


def _count(it) -> dict:
    out: dict = {}
    for x in it:
        out[x] = out.get(x, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skip-report", action="store_true")
    build(ap.parse_args().skip_report)
