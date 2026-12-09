"""Stage 2 - source registry with complete provenance.

One row per identifiable source (a page, publication, document or media collection). The registry
merges the research dataset's sources.jsonl with the organizer-supplied files, attaches local file
hashes, and records which sources depend on each other so that copies, translations and derivative
texts are never counted as independent corroboration.
"""
from __future__ import annotations
from collections import defaultdict

from . import config, websources
from .util import read_json, read_jsonl, write_jsonl

EXTRACTED = config.PROCESSED / "extracted"


def _file_ref(f: dict, role: str) -> dict:
    return {"file_id": f["file_id"], "path": f["path"], "sha256": f["sha256"], "bytes": f["bytes"],
            "archive": f["archive"], "archive_member": f["archive_member"], "role": role}


def build_sources() -> list[dict]:
    ov = read_json(config.CURATED / "source_overrides.json")
    groups, classes = ov["independence_groups"], ov["evidence_class_by_group"]
    files = read_jsonl(config.PROCESSED / "files.jsonl")
    by_name = {f["filename"]: f for f in files}
    sources: dict[str, dict] = {}

    # --- 1. research dataset sources ----------------------------------------------------------
    for s in read_jsonl(config.RAW_OFFICIAL / "sources.jsonl"):
        group = groups.get(s["source_family"], "UNGROUPED_" + s["source_id"])
        row = dict(s)
        row.update({
            "dataset_title": s["title"],
            "title": ov["title_overrides"].get(s["source_id"], s["title"]),
            "authors": s.get("authors") or [],
            "independence_group": group,
            "evidence_class": classes.get(group, "unclassified"),
            "collection": config.COLLECTION_KNOWLEDGE,
            "provided_by": "Camerino_Official_RAG_Dataset.zip (team's prior research, checked 2026-12-02)",
            "original_in_corpus": False,
            "content_in_corpus": "curated English fact notes with locators (not verbatim passages)",
            "languages": ["en"],
            "local_files": [],
            "depends_on": [],
        })
        sources[s["source_id"]] = row

    # visuals shipped with the dataset are derivatives of two sources
    for credit in read_json(config.RAW_OFFICIAL / "visuals" / "credits.json", []):
        f = by_name.get(credit["file"].split("/")[-1])
        if f and credit["source_id"] in sources:
            ref = _file_ref(f, "derivative image: " + credit["transformation"])
            ref.update({"locator": credit["locator"], "credit": credit["credit"], "licence": credit["licence"],
                        "sha256_matches_credits": credit["sha256"] == f["sha256"]})
            sources[credit["source_id"]]["local_files"].append(ref)

    # --- 2. organizer-supplied files ----------------------------------------------------------
    assets = {a["asset_id"]: a for a in read_jsonl(config.RAW_OFFICIAL / "assets.jsonl")}
    for spec in ov["organizer_sources"]:
        matched = [f for f in files if f["archive_key"] == "organizer" and (
            f["filename"] == spec.get("match_filename") or (spec.get("match_kind") and f["kind"] == spec["match_kind"]))]
        if not matched:
            continue
        sid = spec["source_id"]
        if spec.get("merge_into_existing"):
            row = sources[sid]
            f = matched[0]
            expected = assets.get("festival-route-map-2026", {}).get("sha256")
            ref = _file_ref(f, "original document (organizer-supplied copy)")
            ref["sha256_matches_dataset_record"] = (expected == f["sha256"]) if expected else None
            row["local_files"].insert(0, ref)
            row.update({"original_in_corpus": True, "languages": ["it"],
                        "content_in_corpus": "full original PDF: text layer by page, OCR of image-only pages, plus dataset notes",
                        "also_provided_by": "Greenathon organizers' shared folder", "merge_basis": spec["basis"]})
            meta = (read_json(EXTRACTED / f"{f['file_id']}.json", {}) or {}).get("metadata", {})
            row["file_metadata"] = {k: meta[k] for k in ("creator", "producer", "creationDate", "modDate") if k in meta}
            continue
        group = groups[spec["source_family"]]
        row = {
            "source_id": sid, "title": spec["title"], "authors": spec["authors"], "authors_basis": spec["authors_basis"],
            "publisher": spec["publisher"], "source_family": spec["source_family"], "source_type": spec["source_type"],
            "url": None, "access": "original file supplied by organizers",
            "licence": "Not stated. Supplied for hackathon use; no reuse licence established.",
            "retrieved_on": "2026-12-02", "independence_group": group, "evidence_class": classes.get(group, "unclassified"),
            "collection": spec["collection"], "provided_by": "Greenathon organizers' shared folder (" + config.ARCHIVES["organizer"] + ")",
            "admissibility": "organizer-provided material", "original_in_corpus": True,
            "content_in_corpus": "original file", "languages": spec["languages"], "notes": spec.get("notes"),
            "local_files": [_file_ref(f, "original") for f in matched], "depends_on": [],
        }
        ex = read_json(EXTRACTED / f"{matched[0]['file_id']}.json", {}) or {}
        core = ex.get("core_properties") or ex.get("metadata") or (ex.get("container") or {}).get("tags") or {}
        if core:
            row["file_metadata"] = core
            created = core.get("created") or core.get("creationDate") or core.get("creation_time")
            if created:
                row["document_created"] = created
                row["date_basis"] = "embedded file metadata (not a publication date)"
        if spec.get("match_kind") == "image":
            dates = sorted(d for d in ((read_json(EXTRACTED / f"{f['file_id']}.json", {}) or {}).get("image_metadata", {})
                                       .get("exif_datetime_original") for f in matched) if d)
            if dates:
                row["capture_date_range"] = [dates[0][:10].replace(":", "-"), dates[-1][:10].replace(":", "-")]
                row["date_basis"] = "EXIF DateTimeOriginal (camera clock; not independently verified)"
            row["file_count"] = len(matched)
        sources[sid] = row

    # --- 3. the dataset's own documentation: registered, never used as historical evidence ---
    pkg = [f for f in files if f["archive_key"] == "official_dataset" and f["kind"] in ("markdown", "json", "jsonl")]
    sources["PKG_DATASET"] = {
        "source_id": "PKG_DATASET", "title": "Camerino official-source data package: README, manifest, policies and structured records",
        "authors": [], "publisher": "Team research package", "source_family": "Team research package", "source_type": "dataset documentation",
        "url": None, "access": "bundled", "licence": "Team material", "retrieved_on": "2026-12-02",
        "independence_group": "TEAM_PACKAGE", "evidence_class": "package_documentation", "collection": "package_documentation",
        "provided_by": config.ARCHIVES["official_dataset"], "original_in_corpus": True, "languages": ["en"],
        "content_in_corpus": "structured records are ingested under the source IDs they cite; the README and policy files are not evidence",
        "local_files": [_file_ref(f, "package file") for f in pkg], "depends_on": [],
        "notes": "A curated note is a paraphrase of its cited source, never a second witness.",
    }

    # --- 3b. approved web sources (official / scientific, added on the team's instruction) ------
    websources.register(sources, files, ov, _file_ref)

    # --- 4. dependencies ----------------------------------------------------------------------
    for dep in ov["dependencies"]:
        if dep["source_id"] in sources:
            sources[dep["source_id"]]["depends_on"].append({k: v for k, v in dep.items() if k != "source_id"})

    rows = list(sources.values())
    write_jsonl(config.PROCESSED / "sources.jsonl", rows)
    return rows


def witness_groups(source_ids: list[str], sources_by_id: dict[str, dict]) -> list[list[str]]:
    """Partition the given sources into independent witnesses.

    Two sources are the SAME witness when they share an independence group (same publisher/author)
    or when one is recorded as depending on the other (copy, translation, embed, citation, listing).
    The check is local to the sources actually cited for a claim, so one dependent record does not
    merge two whole institutions.
    """
    ids = [s for s in dict.fromkeys(source_ids) if s in sources_by_id]
    parent = {s: s for s in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def linked(a: dict, b: dict) -> bool:
        if a["independence_group"] == b["independence_group"]:
            return True
        for x, y in ((a, b), (b, a)):
            for dep in x.get("depends_on", []):
                if dep.get("depends_on") == y["source_id"] or dep.get("depends_on_group") == y["independence_group"]:
                    return True
        return False

    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if linked(sources_by_id[a], sources_by_id[b]):
                parent[find(a)] = find(b)
    out: dict[str, list[str]] = defaultdict(list)
    for s in ids:
        out[find(s)].append(s)
    return list(out.values())


if __name__ == "__main__":
    rows = build_sources()
    print(len(rows), "sources;", len({r["independence_group"] for r in rows}), "independence groups")
