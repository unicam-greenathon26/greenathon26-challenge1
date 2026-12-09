"""Snapshot of the archive's own numbers for the presentation, so the deck works even when the RAG is stopped.
Everything here is copied from data/processed (built by the RAG pipeline); nothing is invented.
usage: build_pitch_data.py <greenathon root> <out.json>"""
import json, sys, collections
import numpy as np
root, out = sys.argv[1:3]
P = root + '/data/processed/'
jl = lambda f: [json.loads(l) for l in open(P + f) if l.strip()]
st = json.load(open(P + 'build_stats.json'))
ev = json.load(open(P + 'eval_results.json'))['summary']
evq = json.load(open(P + 'eval_questions_results.json'))
evq = evq.get('summary', evq)
srcs = jl('sources.jsonl')
sources = [{'id': s['source_id'], 'title': (s.get('title') or s['source_id'])[:150], 'publisher': (s.get('publisher') or '')[:90],
            'cls': s.get('evidence_class') or 'other', 'group': s.get('independence_group') or '', 'url': s.get('url') or s.get('landing_url') or ''} for s in srcs]
conflicts = [{'id': c['issue_id'], 'type': c['type'], 'reason': (c.get('reason') or '')[:420],
              'says': [{'src': a.get('source_id') or '', 'value': str(a.get('value'))[:160]} for a in (c.get('assertions') or [])][:4],
              'urls': [u for u in (c.get('source_urls') or []) if str(u).startswith('http')][:2], 'status': c.get('display_status') or ''} for c in jl('conflicts.jsonl')]
g = json.load(open(P + 'graph.json'))
ids = {n['id']: i for i, n in enumerate(g['nodes'])}
edges = [(ids[e['subject']], ids[e['object']], e.get('method') or '', e.get('predicate') or '') for e in g['edges'] if e['subject'] in ids and e['object'] in ids and e['subject'] != e['object']]
n = len(ids); rng = np.random.default_rng(7)
pos = rng.normal(size=(n, 3)); deg = np.zeros(n)
E = np.array([(a, b) for a, b, _, _ in edges]); W = np.array([0.35 if m == 'co_mention' else 1.0 for _, _, m, _ in edges])
for a, b in E: deg[a] += 1; deg[b] += 1
k = 1.0 / np.cbrt(n)
for it in range(320):                                   # Fruchterman-Reingold in 3D
    d = pos[:, None, :] - pos[None, :, :]; dist = np.linalg.norm(d, axis=2) + 1e-6
    rep = (d / dist[..., None]) * (k * k / dist)[..., None]; np.einsum('iij->ij', rep)[:] = 0
    disp = rep.sum(axis=1)
    de = pos[E[:, 0]] - pos[E[:, 1]]; le = np.linalg.norm(de, axis=1) + 1e-6
    att = (de / le[:, None]) * (le * le / k * W)[:, None]
    np.add.at(disp, E[:, 0], -att); np.add.at(disp, E[:, 1], att)
    disp -= pos * 0.06                                   # gentle pull to the centre
    t = 0.12 * (1 - it / 320) + 0.004
    ln = np.linalg.norm(disp, axis=1) + 1e-9
    pos += disp / ln[:, None] * np.minimum(ln, t)[:, None]
pos -= pos.mean(axis=0); pos /= np.percentile(np.linalg.norm(pos, axis=1), 97)
nodes = [{'label': (nd.get('label') or nd['id'])[:60], 'type': nd.get('type') or 'other', 'p': [round(float(v), 3) for v in pos[i]], 'deg': int(deg[i])} for i, nd in enumerate(g['nodes'])]
data = {
  'built_on': st.get('built_on'),
  'files': st['files'], 'sources_total': st['sources']['total'], 'by_class': st['sources']['by_evidence_class'], 'witnesses': st['sources']['independence_groups'],
  'units': {k2: st['units'][k2] for k2 in ('total', 'by_language', 'by_collection')}, 'claims_total': st['claims']['total'], 'entities_total': st['entities']['total'],
  'eval': {'claims': ev['claims'], 'correct': ev['correct'], 'false_green': len(ev.get('false_green') or []), 'by_category': ev['by_category']},
  'eval_questions': {'questions': evq['questions'], 'passed': evq['passed'], 'mode': evq.get('mode'), 'by_category': evq.get('by_category'),
                     'failures': [{'id': f['id'], 'question': f['question'], 'why': f.get('failed_checks')} for f in evq.get('failures', [])]},
  'sources': sources, 'conflicts': conflicts,
  'graph': {'nodes': nodes, 'edges': [[a, b, 1 if m == 'co_mention' else 0, p[:40]] for a, b, m, p in edges]},
}
json.dump(data, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
import os
print('sources', len(sources), dict(collections.Counter(s['cls'] for s in sources).most_common(4)), '| witnesses', data['witnesses'], '| conflicts', len(conflicts), '| graph', len(nodes), len(edges), '| eval', data['eval']['correct'], '/', data['eval']['claims'], 'false green', data['eval']['false_green'], '| questions', data['eval_questions']['passed'], '/', data['eval_questions']['questions'], '| file', os.path.getsize(out) // 1024, 'KB')
