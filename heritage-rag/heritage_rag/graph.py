"""Stage 7 - relationship extraction and the historical knowledge graph.

Every edge carries its evidence (unit id, source, exact passage) and the method that produced it:
  curated_dataset     relation recorded in the research dataset (relations.jsonl)
  structured_record   derived from a table row or structured record (results, rosters, route)
  text_pattern        matched by an explicit Italian/English pattern in a passage (both ends named)
  co_mention          two entities named in the same passage (a discovery aid, NOT a factual relation)
No relation is inferred beyond what a passage or record states.
"""
from __future__ import annotations
import re
from collections import defaultdict

import networkx as nx

from . import config
from .entities import gazetteer
from .util import fold, read_json, read_jsonl, split_sentences, write_json, write_jsonl

DISTRICT_ID = {"Sossanta": "TERZIERO_SOSSANTA", "Di Mezzo": "TERZIERO_DI_MEZZO", "Muralto": "TERZIERO_MURALTO"}

# (predicate, trigger regex, subject side: 'before'|'context', object side: 'after'|'year', epistemic note)
PATTERNS = [
    ("founded_in", r"\b(nasce|nacque|nat[oa]|fondat[oa]|costituit[oa]|istituit[oa]|established|founded|dates the modern revival)\b[^.;]{0,60}?\b((?:1[0-9]|20)\d\d)\b", "before", "year"),
    ("built_by", r"\b(erett[oa]|costruit[oa]|edificat[oa]|built|erected|construction with)\b[^.;]{0,80}?\b(?:da|by|with)\b", "before", "after"),
    ("made_by", r"\b(realizzat[oa]|realizzarla|crafted|forgiat[oa])\b[^.;]{0,60}?\b(?:da|dal|dalla|by|sar[aà])\b", "before", "after"),
    ("attributed_to", r"\b(attribut\w+|attribuit\w+)\b[^.;]{0,60}?\b(?:to|a|ad|al)\b", "before", "after"),
    ("named_after", r"\b(intitolat[oa]|porta il nome|rinominat[oa]|named after|renamed)\b", "before", "after"),
    ("held_in_honour_of", r"\b(in onore di|in onore del|in honou?r of)\b", "before", "after"),
    ("co_founder_of", r"\b(tra gli ideatori e fondatori|tra i promotori e i fondatori|fondatori della manifestazione|uno dei fondatori)\b", "before", "after"),
    ("married", r"\b(nozze tra|wedding of|married)\b", "after", "after"),
    ("located_under", r"\b(sottostante|al di sotto|below)\b", "before", "after"),
]


class GraphBuilder:
    def __init__(self, units: list[dict], sources: list[dict]):
        self.units, self.sources = units, {s["source_id"]: s for s in sources}
        self.gz = gazetteer()
        self.nodes: dict[str, dict] = {}
        self.edges: dict[tuple, dict] = {}

    def node(self, nid: str, label: str, typ: str, **attrs) -> str:
        n = self.nodes.setdefault(nid, {"id": nid, "label": label, "type": typ})
        n.update({k: v for k, v in attrs.items() if v is not None})
        return nid

    def entity_node(self, eid: str) -> str:
        e = self.gz.entities.get(eid)
        return self.node(eid, e["name"], e["type"], not_in_corpus=e.get("not_in_corpus")) if e else self.node(eid, eid, "entity")

    def edge(self, s: str, p: str, o: str, method: str, unit: dict | None = None, passage: str | None = None, time_scope: str | None = None,
             source_ids: list[str] | None = None, note: str | None = None) -> None:
        key = (s, p, o, time_scope or "")
        e = self.edges.setdefault(key, {"subject": s, "predicate": p, "object": o, "time_scope": time_scope, "method": method, "evidence": [],
                                        "source_ids": []})
        if method != e["method"] and method == "curated_dataset":
            e["method"] = method
        ev = {"source_ids": source_ids or (unit["source_ids"] if unit else [])}
        if unit:
            ev.update({"unit_id": unit["unit_id"], "locator_text": unit["locator_text"], "passage": passage or unit["text"][:400],
                       "epistemic": unit["epistemic"], "representation": unit["representation"]})
        if note:
            ev["note"] = note
        if ev not in e["evidence"]:
            e["evidence"].append(ev)
        e["source_ids"] = sorted(set(e["source_ids"]) | set(ev["source_ids"]))

    # ------------------------------------------------------------------------------- build
    def build(self) -> None:
        by_claim = {u.get("claim_id"): u for u in self.units if u.get("claim_id")}
        places = {p["place_id"]: p for p in read_jsonl(config.RAW_OFFICIAL / "places.jsonl")}
        for p in places.values():
            self.node(p["place_id"], p["name"], "artwork" if p["category"] in ("painting", "sculpture_group", "bronze_statue") else "place",
                      category=p["category"], address=p.get("address"), coordinates=p.get("coordinates"))
        # research-dataset route nodes
        route = read_json(config.RAW_OFFICIAL / "festival_route_2026.json")
        route_unit = next((u for u in self.units if u["unit_id"].startswith("A02:route")), None)
        rid_to_node = {}
        for o in route["ordered_places"]:
            eid = self.gz.alias_to_id.get(fold(o["name"]))
            nid = self.entity_node(eid) if eid else self.node("ROUTE_" + o["route_node_id"], o["name"], "place", category="street or square on the 2026 route")
            rid_to_node[o["route_node_id"]] = nid
        self.node("CORSA_2026", "Corsa alla Spada e Palio 2026 (XLV edizione)", "edition", year=2026)
        self.edge("CORSA_2026", "edition_of", self.entity_node("CORSA_ALLA_SPADA"), "structured_record", route_unit, time_scope="2026")
        for a, b in zip(route["ordered_places"], route["ordered_places"][1:]):
            self.edge(rid_to_node[a["route_node_id"]], "route_next_2026", rid_to_node[b["route_node_id"]], "structured_record", route_unit,
                      time_scope="2026 rules", note="Modern 2026 event route (regulations art. 6.1); not a medieval route.")
        # curated relations
        assets = {a["asset_id"]: a for a in read_jsonl(config.RAW_OFFICIAL / "assets.jsonl")}
        for r in read_jsonl(config.RAW_OFFICIAL / "relations.jsonl"):
            ends = []
            for x in (r["subject"], r["object"]):
                if x in rid_to_node:
                    ends.append(rid_to_node[x])
                elif x in assets:
                    ends.append(self.node("ASSET_" + x, assets[x].get("title", x)[:90], "asset", asset_id=x))
                else:
                    ends.append(x if x in self.nodes else self.entity_node(x))
            unit = next((u for u in self.units if u.get("asset_id") in (r["subject"], r["object"])), None) or \
                next((u for u in self.units if set(u["source_ids"]) & set(r["source_ids"]) and u.get("entity_id") in (r["subject"], r["object"])), None)
            self.edge(ends[0], r["predicate"], ends[1], "curated_dataset", unit, time_scope=r["time_scope"], source_ids=r["source_ids"],
                      note=f"relations.jsonl {r['relation_id']}")
        # results tables and rosters
        for u in self.units:
            rec = u.get("record") or {}
            kind = u["unit_id"].split(":")[1]
            if kind in ("race", "albo") and rec.get("year"):
                ed = self.node(f"CORSA_{rec['year']}", f"Corsa alla Spada e Palio {rec['year']}", "edition", year=rec["year"])
                self.edge(ed, "edition_of", "CORSA_ALLA_SPADA", "structured_record", u, time_scope=str(rec["year"]))
                if rec.get("sword_winner"):
                    pid = self._person(rec["sword_winner"])
                    self.edge(pid, "won_spada", ed, "structured_record", u, time_scope=str(rec["year"]))
                    if rec.get("sword_district") in DISTRICT_ID:
                        self.edge(pid, "ran_for", self.entity_node(DISTRICT_ID[rec["sword_district"]]), "structured_record", u, time_scope=str(rec["year"]))
                if rec.get("palio_district") in DISTRICT_ID:
                    self.edge(self.entity_node(DISTRICT_ID[rec["palio_district"]]), "won_palio", ed, "structured_record", u, time_scope=str(rec["year"]))
            elif kind == "camilla" and rec.get("district") in DISTRICT_ID:
                ed = self.node(f"SANTA_CAMILLA_{rec['year']}", f"Palio di Santa Camilla {rec['year']}", "edition", year=rec["year"])
                self.edge(ed, "edition_of", self.entity_node("PALIO_SANTA_CAMILLA"), "structured_record", u, time_scope=str(rec["year"]))
                self.edge(self.entity_node(DISTRICT_ID[rec["district"]]), "won_relay", ed, "structured_record", u, time_scope=str(rec["year"]))
            elif kind == "arcieri" and rec.get("palio"):
                ed = self.node(f"ARCIERI_{rec['year']}", f"Palio degli Arcieri {rec['year']}", "edition", year=rec["year"])
                self.edge(ed, "edition_of", self.entity_node("PALIO_SANT_ANSOVINO"), "structured_record", u, time_scope=str(rec["year"]))
                m = re.match(r"([A-ZÀ-Ý][\w’']+(?: [A-ZÀ-Ý][\w’']+)+)\s*\(", rec.get("winner") or "")
                if m:
                    self.edge(self._person(m.group(1)), "won_archers_palio", ed, "structured_record", u, time_scope=str(rec["year"]))
            elif kind == "roster":
                for name in rec.get("names", []):
                    self.edge(self._person(name), "listed_in_2026_roster_of", self.entity_node(DISTRICT_ID[rec["district"]]), "structured_record", u,
                              time_scope="2026", note=rec["event"])
        # sources as document nodes; entity -> described_in -> source
        for u in self.units:
            if u.get("entity_id") and u["entity_id"] in self.nodes and u["representation"] in ("curated_paraphrase", "curated_place_record"):
                for sid in u["source_ids"]:
                    s = self.sources.get(sid)
                    if s:
                        self.node("SRC_" + sid, s["title"][:90], "source", url=s.get("url"), publisher=s.get("publisher"))
                        self.edge(u["entity_id"], "described_in", "SRC_" + sid, "structured_record", u)
        self._text_patterns()
        self._co_mentions()

    def _person(self, name: str) -> str:
        eid = self.gz.alias_to_id.get(fold(name))
        return self.entity_node(eid) if eid else self.node("PERSON_" + fold(name).upper().replace(" ", "_"), name, "person")

    def _text_patterns(self) -> None:
        ok_repr = {"verbatim_text", "curated_paraphrase", "authentic_caption"}
        for u in self.units:
            if u["collection"] != config.COLLECTION_KNOWLEDGE or u["representation"] not in ok_repr or u.get("dup_role") == "duplicate":
                continue
            if "archaizing_text_undated" in u["epistemic"] or u.get("is_translation"):
                continue
            ctx_ents = [m for m in self.gz.find(u.get("context", "")) if not m["generic"]]
            prev_subject = ctx_ents[0]["entity_id"] if ctx_ents else None
            for sent in split_sentences(u["text"]):
                fs = fold(sent)
                ents = [(fs.find(m["matched"]), m) for m in self.gz.find(sent)]
                ents = sorted((pos, m) for pos, m in ents if pos >= 0)
                for pred, rx, subj_side, obj_side in PATTERNS:
                    m = re.search(rx, sent, flags=re.I)
                    if not m:
                        continue
                    tpos = len(fold(sent[:m.start()]))
                    before = [e for pos, e in ents if pos < tpos and not e["generic"]]
                    after = [e for pos, e in ents if pos >= tpos and not e["generic"]]
                    if pred == "married":
                        people = [e for e in after if e["type"] == "person"]
                        if len(people) >= 2:
                            self.edge(self.entity_node(people[0]["entity_id"]), "married", self.entity_node(people[1]["entity_id"]), "text_pattern", u, sent)
                        continue
                    things = [e for e in before if e["type"] != "person"]
                    starts_with_pronoun = bool(re.match(r"(essa|esso|it|questa|questo|this)\b", sent.strip(), flags=re.I))
                    if pred == "held_in_honour_of":
                        things = [e for e in things if e["type"] in ("event", "group")]
                        subj = things[-1]["entity_id"] if things else None
                    elif pred in ("built_by", "made_by", "attributed_to", "named_after", "located_under"):
                        subj = things[-1]["entity_id"] if things else (prev_subject if starts_with_pronoun or pred == "attributed_to" else None)
                    else:
                        subj = (things or before)[-1]["entity_id"] if (things or before) else prev_subject
                    if pred == "co_founder_of":
                        for p in [e for e in before if e["type"] == "person"]:
                            self.edge(self.entity_node(p["entity_id"]), pred, self.entity_node("CORSA_ALLA_SPADA"), "text_pattern", u, sent)
                        continue
                    if not subj:
                        continue
                    if obj_side == "year":
                        year = m.group(2)
                        self.edge(self.entity_node(subj), pred, self.node("YEAR_" + year, year, "year"), "text_pattern", u, sent, time_scope=year)
                    else:
                        cand = [e for e in after if e["entity_id"] != subj and (e["type"] == "person" or pred == "located_under")]
                        if cand:
                            self.edge(self.entity_node(subj), pred, self.entity_node(cand[0]["entity_id"]), "text_pattern", u, sent)
                specific = [e for _, e in ents if not e["generic"]]
                things_here = [e for e in specific if e["type"] != "person"]
                if things_here:
                    prev_subject = things_here[-1]["entity_id"]

    def _co_mentions(self) -> None:
        counts, example = defaultdict(int), {}
        for u in self.units:
            if u["collection"] != config.COLLECTION_KNOWLEDGE or u["evidence_weight"] != "full" or u.get("dup_role") == "duplicate":
                continue
            if u["representation"] in ("table_row_transcription", "structured_record_rendering") or "credits_colophon" in u["epistemic"]:
                continue
            ids = sorted({e["entity_id"] for e in u.get("entities", []) if e["method"] == "gazetteer" and e["entity_id"] not in ("CAMERINO", "ASSOCIAZIONE_CORSA")})
            for i, a in enumerate(ids):
                for b in ids[i + 1:]:
                    counts[(a, b)] += 1
                    example.setdefault((a, b), u)
        for (a, b), n in counts.items():
            if not any(k[0] in (a, b) and k[2] in (a, b) for k in self.edges):
                self.entity_node(a); self.entity_node(b)
                self.edge(a, "co_mentioned", b, "co_mention", example[(a, b)], note=f"named together in {n} passage(s); not a factual relation")

    # ------------------------------------------------------------------------------ export
    def export(self) -> dict:
        g = nx.MultiDiGraph()
        for n in self.nodes.values():
            g.add_node(n["id"], **{k: (v if isinstance(v, (str, int, float)) else str(v)) for k, v in n.items() if k != "id" and v is not None})
        edges = []
        for i, e in enumerate(self.edges.values()):
            e = dict(e, relation_id=f"R{i + 1:04d}", evidence_count=len(e["evidence"]))
            edges.append(e)
            g.add_edge(e["subject"], e["object"], key=e["relation_id"], predicate=e["predicate"], method=e["method"],
                       time_scope=e["time_scope"] or "", source_ids=",".join(e["source_ids"]), evidence_count=e["evidence_count"])
        nx.write_graphml(g, config.PROCESSED / "graph.graphml")
        # layout of the factual layer for the browser view
        factual = nx.Graph()
        for e in edges:
            if e["method"] != "co_mention":
                factual.add_edge(e["subject"], e["object"])
        pos = nx.spring_layout(factual, seed=7, k=0.35, iterations=120) if factual.number_of_nodes() else {}
        deg = dict(g.degree())
        nodes = [dict(n, degree=deg.get(n["id"], 0), x=round(float(pos[n["id"]][0]), 4) if n["id"] in pos else None,
                      y=round(float(pos[n["id"]][1]), 4) if n["id"] in pos else None) for n in self.nodes.values()]
        write_json(config.PROCESSED / "graph.json", {"nodes": nodes, "edges": edges})
        write_jsonl(config.PROCESSED / "relations.jsonl", edges)
        by_method, by_pred = defaultdict(int), defaultdict(int)
        for e in edges:
            by_method[e["method"]] += 1
            by_pred[e["predicate"]] += 1
        return {"nodes": len(nodes), "edges": len(edges), "by_method": dict(by_method), "by_predicate": dict(sorted(by_pred.items(), key=lambda kv: -kv[1])),
                "node_types": {t: sum(1 for n in nodes if n["type"] == t) for t in sorted({n["type"] for n in nodes})}}


def build_graph(units: list[dict], sources: list[dict]) -> dict:
    gb = GraphBuilder(units, sources)
    gb.build()
    return gb.export()
