// The pitch as one 3D table: a model of Camerino built from its real street plan and building
// footprints, with the archive's own data standing on it. Every number comes from
// assets/pitch/data.json (a snapshot of the RAG's build and test output); the "Ask it now" slide
// talks to the live RAG through serve.py.
import * as THREE from '../vendor/three.module.min.js';
import { ask, normalize } from './rag.js';

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const V3 = THREE.Vector3;

const [D, T] = await Promise.all([fetch('assets/pitch/data.json').then((r) => r.json()), fetch('assets/town/town.json').then((r) => r.json()),
  document.fonts.load('700 56px "Bricolage Grotesque"').catch(() => {})]);

// ------------------------------------------------------------------ stage
const canvas = $('#stage');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0xece3d1, 2300, 6200);
const camera = new THREE.PerspectiveCamera(40, 1, 2, 12000);
scene.add(new THREE.HemisphereLight(0xffffff, 0xcdbfa6, 2.0));
const sun = new THREE.DirectionalLight(0xfff1dc, 2.0); sun.position.set(500, 900, 400); scene.add(sun);

let minX = 1e9, maxX = -1e9, minZ = 1e9, maxZ = -1e9;
for (const b of T.buildings) for (const q of b.p) { minX = Math.min(minX, q[0]); maxX = Math.max(maxX, q[0]); minZ = Math.min(minZ, q[1]); maxZ = Math.max(maxZ, q[1]); }
const CX = (minX + maxX) / 2, CZ = (minZ + maxZ) / 2;

function label(text, h = 40, { color = '#2A2422', bg = 'rgba(255,247,234,.96)' } = {}) {
  const c = document.createElement('canvas'), g = c.getContext('2d'), px = 56, font = `700 ${px}px "Bricolage Grotesque", sans-serif`;
  g.font = font; c.width = Math.ceil(g.measureText(text).width) + 48; c.height = px + 36;
  g.font = font; g.fillStyle = bg; g.beginPath(); g.roundRect(0, 0, c.width, c.height, c.height / 2); g.fill();
  g.fillStyle = color; g.textBaseline = 'middle'; g.fillText(text, 24, c.height / 2 + 3);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, depthTest: false, transparent: true }));
  s.scale.set((h * c.width) / c.height, h, 1); s.renderOrder = 20; return s;
}
function ribbon(points, half, y, color) {
  const pos = [], idx = [];
  for (let i = 0; i < points.length; i++) {
    const a = points[Math.max(0, i - 1)], b = points[Math.min(points.length - 1, i + 1)];
    let tx = b[0] - a[0], tz = b[1] - a[1]; const L = Math.hypot(tx, tz) || 1; tx /= L; tz /= L;
    pos.push(points[i][0] - tz * half, y, points[i][1] + tx * half, points[i][0] + tz * half, y, points[i][1] - tx * half);
    if (i) { const k = i * 2; idx.push(k - 2, k, k - 1, k, k + 1, k - 1); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
  return new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide }));
}

// ---- the model: real footprints as plain blocks, real streets, the traced race route ----------
{
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(20000, 20000), new THREE.MeshBasicMaterial({ color: 0xe9ddc6 }));
  ground.rotation.x = -Math.PI / 2; ground.position.y = -1; scene.add(ground);
  for (const r of T.roads) scene.add(ribbon(r.p, r.w / 2 + 0.6, 0.1, 0xd6c6a6));
  const wall = new THREE.MeshLambertMaterial({ color: 0xf3e7cf });
  const roofs = [0xc8693f, 0xb85a34, 0xcdbfa6].map((c) => new THREE.MeshLambertMaterial({ color: c }));
  for (const b of T.buildings) {
    const g = new THREE.ExtrudeGeometry(new THREE.Shape(b.p.map((q) => new THREE.Vector2(q[0], -q[1]))), { depth: b.h * 2.2, bevelEnabled: false });
    g.rotateX(-Math.PI / 2);
    scene.add(new THREE.Mesh(g, [roofs[b.k % 3], wall]));
  }
  scene.add(ribbon(T.route, 5.5, 0.5, 0xffffff), ribbon(T.route, 3.2, 0.8, 0xc8372d));
}
const routeAt = (s) => {
  s = Math.max(0, Math.min(T.length, s)); let i = 1; while (i < T.cum.length - 1 && T.cum[i] < s) i++;
  const a = T.route[i - 1], b = T.route[i], k = (s - T.cum[i - 1]) / Math.max(0.001, T.cum[i] - T.cum[i - 1]);
  const dx = b[0] - a[0], dz = b[1] - a[1], L = Math.hypot(dx, dz) || 1;
  return { x: a[0] + dx * k, z: a[1] + dz * k, dx: dx / L, dz: dz / L };
};

// ------------------------------------------------------------------ actors
const actors = {};
const dummy = new THREE.Object3D(), col = new THREE.Color();
let time = 0, seed = 5; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

// --- sources: 68 sheets that float scattered, then sort themselves into stacks by kind of source
const CLASS = {
  scholarly_publication: ['Scholarly publications', '#2F7FC1'], institutional_catalogue: ['Institutional catalogues', '#2F8F5B'], municipal_heritage: ['Municipal heritage pages', '#B9821F'],
  festival_association: ['Festival association', '#C8372D'], organizer_material: ['Organizer material', '#D98A6A'], holy_see_document: ['Holy See documents', '#7A5C9A'],
  state_archive: ['State archive', '#3F6B7A'], church_archive: ['Church archive', '#8C6E4A'], government_document: ['Government document', '#5F7F55'],
  hackathon_instruction: ['Hackathon instructions', '#9A9186'], package_documentation: ['Package documentation', '#BDB5A8'],
};
const classOrder = Object.entries(D.by_class).sort((a, b) => b[1] - a[1]).map(([k]) => k);
{
  const n = D.sources.length, mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(60, 5, 42), new THREE.MeshLambertMaterial(), n);
  mesh.frustumCulled = false;
  const A = [], B = [], seen = {};
  D.sources.forEach((s, i) => {
    const ci = Math.max(0, classOrder.indexOf(s.cls)), j = (seen[s.cls] = (seen[s.cls] || 0) + 1) - 1;
    const ang = rnd() * Math.PI * 2, rad = 120 + rnd() * 420;
    A.push({ p: new V3(CX + Math.cos(ang) * rad, 150 + rnd() * 330, CZ + Math.sin(ang) * rad * 0.8), q: new THREE.Quaternion().setFromEuler(new THREE.Euler(rnd() * 1.2 - 0.6, rnd() * 6.3, rnd() * 1.2 - 0.6)) });
    B.push({ p: new V3(CX + (ci - (classOrder.length - 1) / 2) * 72, 4 + j * 6.4, maxZ + 170), q: new THREE.Quaternion() });
    mesh.setColorAt(i, col.set((CLASS[s.cls] || ['', '#888'])[1]));
  });
  const counts = new THREE.Group();
  classOrder.forEach((k, ci) => { const l = label(String(D.by_class[k]), 30); l.position.set(CX + (ci - (classOrder.length - 1) / 2) * 72, 26 + D.by_class[k] * 6.4, maxZ + 170); counts.add(l); });
  const group = new THREE.Group(); group.add(mesh, counts); scene.add(group);
  let mix = 0;
  actors.sheets = {
    group, target: 0, mesh,
    update(dt) {
      mix += (this.target - mix) * (reduced ? 1 : Math.min(1, dt * 2.2));
      const e = mix * mix * (3 - 2 * mix);
      for (let i = 0; i < n; i++) {
        dummy.position.lerpVectors(A[i].p, B[i].p, e); dummy.position.y += Math.sin(time * 0.6 + i) * 9 * (1 - e);
        dummy.quaternion.slerpQuaternions(A[i].q, B[i].q, e); dummy.scale.setScalar(1); dummy.updateMatrix(); mesh.setMatrixAt(i, dummy.matrix);
      }
      mesh.instanceMatrix.needsUpdate = true; mesh.boundingSphere = null; counts.visible = e > 0.85;
    },
    tip: (i) => `<b>${esc((CLASS[D.sources[i].cls] || [D.sources[i].cls])[0])}</b>${esc(D.sources[i].title)}`,
    click(i) {
      const s = D.sources[i];
      $('#detail').innerHTML = `<h2>${esc(s.title)}</h2><p class="meta">${esc((CLASS[s.cls] || [s.cls])[0])}${s.publisher ? ' · ' + esc(s.publisher) : ''}<br>Witness group: ${esc(s.group || 'not set')} · id ${esc(s.id)}</p>${/^https?:/.test(s.url) ? `<p><a href="${esc(s.url)}" target="_blank" rel="noopener">Open the source</a></p>` : ''}`;
    },
  };
}

// --- how it works: five stations and one claim that travels through them
const STEPS = [
  ['Retrieve', 'Keyword and meaning search find candidate passages. Similarity selects; it never judges.'],
  ['Write', 'Claude writes a short answer from those passages only. Offline, the answer is built from quoted sentences.'],
  ['Split', 'The answer is cut into single claims, so each can be checked on its own.'],
  ['Test', 'An entailment model tests each claim against the passages. Exact checks compare dates, figures and names.'],
  ['Label', 'Named rules give green, orange or red. The model’s own confidence is never used.'],
];
{
  const group = new THREE.Group(), z = minZ - 240, xAt = (i) => CX + (2 - i) * 168;
  STEPS.forEach(([name], i) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(116, 34, 116), new THREE.MeshLambertMaterial({ color: 0xf3e7cf })); m.position.set(xAt(i), 17, z); group.add(m);
    const cap = new THREE.Mesh(new THREE.BoxGeometry(116, 4, 116), new THREE.MeshLambertMaterial({ color: 0x2a2422 })); cap.position.set(xAt(i), 36, z); group.add(cap);
    const l = label(name, 42); l.position.set(xAt(i), 150, z); group.add(l);
  });
  group.add(ribbon(STEPS.map((_, i) => [xAt(i), z]), 5, 0.6, 0x2a2422));
  const token = new THREE.Mesh(new THREE.SphereGeometry(27, 32, 20), new THREE.MeshLambertMaterial({ color: 0xfff7ea })); token.position.set(xAt(0), 76, z); group.add(token);
  scene.add(group);
  const OUT = [0x1f7a4d, 0xb25e09, 0xb3261e];
  actors.pipeline = { group, step: 0, update(dt) {
    token.position.x += (xAt(this.step) - token.position.x) * (reduced ? 1 : Math.min(1, dt * 4));
    token.position.y = 76 + Math.abs(Math.sin(time * 2.2)) * (reduced ? 0 : 10);
    token.material.color.set(this.step === 4 ? OUT[Math.floor(time / 1.3) % 3] : 0xfff7ea);
  } };
}

// --- live answer: each sentence stands in the town as a pillar in its colour
const STATUS = { green: ['Supported', 0x1f7a4d], orange: ['Uncertain', 0xb25e09], red: ['Not established', 0xb3261e], grey: ['Not a factual claim', 0x6b5f57] };
{
  const group = new THREE.Group(); scene.add(group);
  actors.live = { group, pillars: [], sel: -1,
    set(claims) {
      group.clear(); this.pillars = []; this.sel = -1;
      const yaw = -0.7, rx = Math.cos(yaw), rz = -Math.sin(yaw), n = Math.min(claims.length, 9);
      for (let i = 0; i < n; i++) {
        const m = new THREE.Mesh(new THREE.CylinderGeometry(24, 24, 230, 28), new THREE.MeshLambertMaterial({ color: (STATUS[claims[i].status] || STATUS.grey)[1] }));
        const off = (i - (n - 1) / 2) * 92; m.position.set(CX + rx * off, 115, CZ + rz * off); m.scale.y = 0.01; m.userData.i = i;
        const l = label(String(i + 1), 44); l.position.set(m.position.x, 268, m.position.z); group.add(m, l); this.pillars.push(m);
      }
      refreshPicks();
    },
    select(i) { this.sel = i; },
    update(dt) { this.pillars.forEach((m, i) => { m.scale.y += (1 - m.scale.y) * (reduced ? 1 : Math.min(1, dt * 3)); m.position.y = 115 * m.scale.y; const s = i === this.sel ? 1.35 : 1; m.scale.x += (s - m.scale.x) * 0.2; m.scale.z = m.scale.x; }); },
  };
}

// --- open issues: one beacon for each recorded conflict or gap
{
  const group = new THREE.Group(), geo = new THREE.OctahedronGeometry(17), list = [];
  D.conflicts.forEach((c, i) => {
    const p = routeAt(((i + 0.5) / D.conflicts.length) * T.length), side = i % 2 ? 46 : -46;
    const m = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color: 0xb25e09 })); m.position.set(p.x - p.dz * side, 96, p.z + p.dx * side); m.userData.i = i;
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, 80), new THREE.MeshBasicMaterial({ color: 0x2a2422 })); stem.position.set(m.position.x, 40, m.position.z);
    group.add(m, stem); list.push(m);
  });
  scene.add(group);
  actors.issues = { group, list, at: 0, update() { list.forEach((m, i) => { const on = i === this.at, s = on ? 2.1 : 1; m.scale.setScalar(m.scale.x + (s - m.scale.x) * 0.18); m.rotation.y = time * (on ? 1.4 : 0.4) + i; m.material.color.set(on ? 0xc8372d : 0xb25e09); }); } };
}

// --- tests: one cube for every labelled claim and every test question
{
  const info = [];
  for (const [cat, v] of Object.entries(D.eval.by_category)) for (let k = 0; k < Number(String(v).split('/')[1]); k++) info.push({ set: 0, cat, ok: true });
  const nClaims = info.length, fails = D.eval_questions.failures.slice();
  for (const [cat, v] of Object.entries(D.eval_questions.by_category || {})) { const [ok, all] = String(v).split('/').map(Number); for (let k = 0; k < all; k++) info.push({ set: 1, cat, ok: k < ok, fail: k < ok ? null : fails.shift() }); }
  const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(30, 30, 30), new THREE.MeshLambertMaterial(), info.length); mesh.frustumCulled = false;
  const X = maxX + 250, ROWS = 8, P = 39, c1 = Math.ceil(nClaims / ROWS), c2 = Math.ceil((info.length - nClaims) / ROWS), cols = c1 + 2 + c2;
  info.forEach((it, i) => {
    const k = it.set ? i - nClaims : i, c = Math.floor(k / ROWS) + (it.set ? c1 + 2 : 0), r = k % ROWS;
    dummy.position.set(X, 20 + r * P, CZ + ((cols - 1) / 2 - c) * P); dummy.quaternion.identity(); dummy.scale.setScalar(1); dummy.updateMatrix(); mesh.setMatrixAt(i, dummy.matrix);
    mesh.setColorAt(i, col.set(it.ok ? 0x2f7fc1 : 0xc8372d));
  });
  const group = new THREE.Group(); group.add(mesh);
  const l1 = label(`${D.eval.claims} labelled claims`, 38), l2 = label(`${D.eval_questions.questions} questions`, 38);
  l1.position.set(X, 60 + ROWS * P, CZ + ((cols - 1) / 2 - (c1 - 1) / 2) * P); l2.position.set(X, 60 + ROWS * P, CZ + ((cols - 1) / 2 - (c1 + 2 + (c2 - 1) / 2)) * P); group.add(l1, l2);
  scene.add(group);
  const nice = (s) => String(s).replace(/_/g, ' ');
  actors.tests = { group, mesh, update() {}, tip: (i) => (info[i].set
    ? `<b>Question test: ${esc(nice(info[i].cat))}</b>${info[i].ok ? 'Passed' : esc(`Failed. ${info[i].fail ? info[i].fail.question : ''}`)}`
    : `<b>Labelled claim: ${esc(nice(info[i].cat))}</b>Labelled as expected`) };
}

// --- knowledge graph: positions were laid out when the snapshot was built
{
  const G = D.graph, group = new THREE.Group(); group.position.set(CX, 560, CZ); group.scale.setScalar(340);
  const TYPE = { person: 0x2f7fc1, edition: 0xb9821f, place: 0x2f8f5b, source: 0x9a9186, event: 0xc8372d };
  const mesh = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 14, 10), new THREE.MeshLambertMaterial(), G.nodes.length); mesh.frustumCulled = false;
  G.nodes.forEach((nd, i) => { dummy.position.fromArray(nd.p); dummy.quaternion.identity(); dummy.scale.setScalar(0.011 + 0.0052 * Math.sqrt(nd.deg)); dummy.updateMatrix(); mesh.setMatrixAt(i, dummy.matrix); mesh.setColorAt(i, col.set(TYPE[nd.type] ?? 0x2a2422)); });
  const lines = (pick, color, opacity) => {
    const pos = []; for (const e of G.edges) if (pick(e)) pos.push(...G.nodes[e[0]].p, ...G.nodes[e[1]].p);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    return new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color, transparent: true, opacity }));
  };
  const strong = lines((e) => !e[2], 0x2a2422, 0.3), weak = lines((e) => e[2], 0x2a2422, 0.1); weak.visible = false;
  let hot = new THREE.LineSegments(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: 0xc8372d }));
  group.add(strong, weak, hot, mesh);
  G.nodes.map((nd, i) => [nd.deg, i]).sort((a, b) => b[0] - a[0]).slice(0, 5).forEach(([, i]) => { const l = label(G.nodes[i].label, 0.07); l.position.fromArray(G.nodes[i].p); l.position.y += 0.09; group.add(l); });
  scene.add(group);
  actors.graph = { group, mesh, weak, spin: true,
    update(dt) { if (this.spin && !reduced) group.rotation.y += dt * 0.07; },
    tip: (i) => `<b>${esc(G.nodes[i].label)}</b>${esc(G.nodes[i].type)} · ${G.nodes[i].deg} links`,
    click(i) {
      const pos = [], near = [];
      for (const e of G.edges) if (e[0] === i || e[1] === i) { if (!e[2] || weak.visible) { pos.push(...G.nodes[e[0]].p, ...G.nodes[e[1]].p); near.push([G.nodes[e[0] === i ? e[1] : e[0]].label, e[2] ? 'mentioned together' : e[3].replace(/_/g, ' ')]); } }
      hot.geometry.dispose(); hot.geometry = new THREE.BufferGeometry(); hot.geometry.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      $('#detail').innerHTML = `<h2>${esc(G.nodes[i].label)}</h2><p class="meta">${esc(G.nodes[i].type)} · ${G.nodes[i].deg} links in all</p>` +
        (near.length ? `<ul class="says">${near.slice(0, 7).map(([n, p]) => `<li><b>${esc(p)}</b>${esc(n)}</li>`).join('')}</ul>${near.length > 7 ? `<p class="meta">and ${near.length - 7} more</p>` : ''}` : '<p class="meta">Only co-mention links. Turn them on to see them.</p>');
    },
  };
}

// --- the walk: a marker runs the traced route
{
  const group = new THREE.Group(), m = new THREE.Mesh(new THREE.SphereGeometry(8, 24, 16), new THREE.MeshLambertMaterial({ color: 0xc8372d })); group.add(m); scene.add(group);
  actors.walk = { group, s: 0, p: routeAt(0), update(dt) { this.s = (this.s + dt * (reduced ? 0 : 62)) % T.length; this.p = routeAt(this.s); m.position.set(this.p.x, 16, this.p.z); } };
}

// ------------------------------------------------------------------ slides
const PARTS = ['Question', 'Sources', 'AI and prototype', 'Uncertainty', 'Impact'];
const MODEL = 'The model is Camerino’s real street plan and 383 building footprints from OpenStreetMap. Building heights are estimates, drawn at about double height so the model reads from a distance. The red line traces the 2026 route through the official list of streets; it is not an official track.';
const fig = (rows) => `<ul class="figures">${rows.map(([n, t]) => `<li><b>${esc(n)}</b>${esc(t)}</li>`).join('')}</ul>`;
const team = () => `<span contenteditable="plaintext-only" spellcheck="false" data-team>${esc(localStorage.getItem('pitch-team') || 'Click here to add your team and names')}</span>`;
const failing = D.eval_questions.failures.map((f) => `“${esc(f.question)}”`).join(' and ');

const SLIDES = [
  { part: 0, head: 'Which sentence can you trust?', cam: { t: [CX, 0, CZ], d: 1320, yaw: 0.55, pitch: 0.42, spin: 0.03 }, show: [],
    body: `<p class="lead">Ask the Archive answers questions about Camerino and the Corsa alla Spada e Palio, and checks its own answer one sentence at a time.</p>
      <p class="who">Greenathon Twenty26 · Challenge 01 · ${team()}</p>
      <p class="hint"><kbd>→</kbd> or <kbd>Space</kbd> to go on · drag to turn the model · scroll to zoom · <kbd>F</kbd> full screen</p>` },
  { part: 0, head: 'The knowledge is scattered', cam: { t: [CX, 150, CZ], d: 1380, yaw: 0.2, pitch: 0.3, spin: 0.02 }, show: ['sheets'], sheets: 0,
    body: `<p class="lead">What is known about the festival sits in a programme booklet, web pages, catalogue records, scientific papers, photographs and one video, in Italian and English.</p>
      <p>An AI assistant will blend all of it into one confident story. A historian, a curator or a visitor needs something else: which sentence can I trust, and where does it come from?</p>
      ${fig([[D.files.total, 'files collected'], [D.sources_total, 'sources registered'], [D.units.total, 'passages, each with its locator']])}
      <p class="hint">Each sheet over the town is one source. Point at one.</p>` },
  { part: 1, head: `${D.sources_total} sources, ${D.witnesses} independent witnesses`, cam: { t: [CX, 80, maxZ + 170], d: 1240, yaw: 0, pitch: 0.2 }, show: ['sheets'], sheets: 1,
    body: `<p class="lead">Only institutional, scientific and organizer sources. Every passage keeps its page or record locator, and every file is hashed.</p>
      <p>Two pages from one publisher, a translation, or a text that repeats another count as <strong>one witness</strong>. Repeating something does not corroborate it.</p>
      <ul class="legend">${classOrder.map((k) => `<li><i style="background:${(CLASS[k] || ['', '#666'])[1]}"></i><b>${D.by_class[k]}</b> ${esc((CLASS[k] || [k])[0])}</li>`).join('')}</ul>
      <p class="hint">Click a slab to see which source it is. Hackathon instructions and package notes are kept apart and never used as historical evidence.</p>` },
  { part: 2, head: 'What the AI does', cam: { t: [CX, 70, minZ - 240], d: 1150, yaw: Math.PI, pitch: 0.22 }, show: ['pipeline'], steps: STEPS.length,
    body: `<p class="lead">One claim goes through five stations.</p><ol class="steps">${STEPS.map(([n, t], i) => `<li data-step="${i}"><b>${esc(n)}</b><span>${esc(t)}</span></li>`).join('')}</ol>` },
  { part: 2, head: 'Ask it now', cam: { t: [CX, 110, CZ], d: 1250, yaw: -0.7, pitch: 0.45 }, show: ['live'],
    body: `<form class="ask" autocomplete="off"><input name="q" maxlength="300" required placeholder="Ask about Camerino or the festival…" aria-label="Your question for the archive"><button class="btn solid" type="submit">Ask</button></form>
      <div class="qs"><button type="button" data-q="Who won the Spada in 2026?">Who won the Spada in 2026?</button>
      <button type="button" data-q="How many people take part in the historical procession?">How many people take part in the historical procession?</button>
      <button type="button" data-verify="The Corsa alla Spada e Palio was established in 1982. It was founded in 1975 by Leonardo da Vinci. The Basilica of San Venanzio has five naves. The 2020 edition was cancelled because of the pandemic.">Check a text with two true and two invented sentences</button></div>
      <p class="hint">This is the live archive. Each sentence of the answer rises in the town in its colour.</p>` },
  { part: 2, head: 'People, editions and places, linked by evidence', cam: { t: [CX, 560, CZ], d: 1180, yaw: -0.3, pitch: 0.08 }, show: ['graph'],
    body: `<p class="lead">${D.graph.nodes.length} nodes and ${D.graph.edges.length} links: winners, districts, editions, places, sources. Each link keeps the passage it came from.</p>
      <p>Links that only say two names appear in the same passage help discovery, not proof, so they stay hidden until asked for.</p>
      <div class="row"><button class="btn" type="button" data-weak aria-pressed="false">Show co-mention links</button></div>
      <p class="hint">Drag to turn the graph. Click a node.</p>` },
  { part: 2, head: 'A walk on the real streets', show: ['walk'],
    cam: () => { const w = actors.walk.p; return { t: [w.x + w.dx * 40, 10, w.z + w.dz * 40], d: 430, yaw: Math.atan2(-w.dx, -w.dz), pitch: 0.55 }; },
    body: `<p class="lead">The same archive sits behind a public page: a walk along the race route on Camerino’s real street plan.</p>
      <p>Places are drawn from the organizers’ photographs, and each drawing is shown beside the photo it came from. At every stop the visitor reads what the archive holds and can ask it a question.</p>
      <div class="row"><a class="btn solid" href="index.html" target="_blank" rel="noopener">Open the walk</a></div>` },
  { part: 3, head: `${D.conflicts.length} open issues, kept visible`, cam: { t: [CX, 40, CZ], d: 1480, yaw: 0.95, pitch: 0.55 }, show: ['issues'],
    body: `<p class="lead">Disagreements and gaps found while building the archive are stored with both sides and brought back at answer time. The system does not pick one.</p>
      <div class="row"><button class="btn" type="button" data-issue="-1" aria-label="Previous issue"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button><button class="btn" type="button" data-issue="1">Next issue</button></div>` },
  { part: 3, head: 'Tested on what it must not get wrong', cam: { t: [maxX + 250, 175, CZ], d: 1180, yaw: Math.PI / 2, pitch: 0.1 }, show: ['tests'],
    body: `${fig([[`${D.eval.correct}/${D.eval.claims}`, 'labelled claims given the expected colour'], [D.eval.false_green, 'unsupported claims marked green'], [`${D.eval_questions.passed}/${D.eval_questions.questions}`, 'test questions passed']])}
      <p>Two safeguard questions still fail: ${failing}. They are the red cubes.</p>
      <p><strong>Limits.</strong> No historian has reviewed the archive yet. For most catalogue and scientific sources it holds our notes with exact locators, not the original text. It holds no medieval document, so nothing about the Middle Ages turns green on the festival association’s word alone.</p>
      <p class="hint">Point at a cube to see what it tested.</p>` },
  { part: 4, head: 'Humanities decide. The machine applies.', cam: { t: [CX, 0, CZ], d: 1450, yaw: 2.5, pitch: 0.32, spin: 0.03 }, show: [],
    body: `<p class="lead">What counts as evidence lives in plain files a historian can edit without code: witness groups, dependencies between sources, the list of open issues.</p>
      <p>The software applies those decisions to every sentence, offline, in Italian and English. Next year’s booklet is added by dropping the file in and rebuilding.</p>
      <p>What do we know? How do we know it? What does AI add? What remains uncertain? The colours answer the last one for every sentence.</p>
      <p class="who">${team()}</p>` },
];

// ------------------------------------------------------------------ page, navigation, timer
const page = $('.page'), head = $('#head'), body = $('#body'), detail = $('#detail'), tip = $('#tip');
let at = Math.max(0, Math.min(SLIDES.length - 1, (Number(location.hash.slice(1)) || 1) - 1)), step = 0, t0 = 0, swapTimer = 0;
const user = { yaw: 0, pitch: 0, zoom: 1 }, rig = { t: new V3(CX, 0, CZ), d: 2600, yaw: 0.2, pitch: 0.8 };
let picks = [];

$('.rail').innerHTML = PARTS.map((p, i) => `<button type="button" data-part="${i}">${esc(p)}<span class="dots">${SLIDES.map((s, k) => (s.part === i ? `<i data-dot="${k}"></i>` : '')).join('')}</span></button>`).join('');

function refreshPicks() {
  const s = SLIDES[at]; picks = [];
  if (s.show.includes('sheets')) picks.push({ obj: actors.sheets.mesh, a: actors.sheets });
  if (s.show.includes('tests')) picks.push({ obj: actors.tests.mesh, a: actors.tests });
  if (s.show.includes('graph')) picks.push({ obj: actors.graph.mesh, a: actors.graph });
  if (s.show.includes('live')) actors.live.pillars.forEach((m) => picks.push({ obj: m, a: { tip: () => `<b>Sentence ${m.userData.i + 1}</b>Click to see why`, click: () => selectClaim(m.userData.i) } }));
  if (s.show.includes('issues')) actors.issues.list.forEach((m) => picks.push({ obj: m, a: { tip: () => `<b>${esc(D.conflicts[m.userData.i].id)}</b>${esc(D.conflicts[m.userData.i].type.replace(/_/g, ' '))}`, click: () => showIssue(m.userData.i) } }));
}

function show(i, instant) {
  at = Math.max(0, Math.min(SLIDES.length - 1, i)); step = 0;
  const s = SLIDES[at];
  history.replaceState(null, '', '#' + (at + 1));
  user.yaw = user.pitch = 0; user.zoom = 1;
  for (const [k, a] of Object.entries(actors)) a.group.visible = s.show.includes(k);
  if (s.sheets != null) actors.sheets.target = s.sheets;
  actors.pipeline.step = 0;
  document.querySelectorAll('.rail button').forEach((b) => b.classList.toggle('on', Number(b.dataset.part) === s.part));
  document.querySelectorAll('.rail [data-dot]').forEach((d) => d.classList.toggle('at', Number(d.dataset.dot) === at));
  const fill = () => {
    head.textContent = s.head; body.innerHTML = s.body; detail.innerHTML = ''; $('#caption').textContent = MODEL; $('.page-in').scrollTop = 0;
    if (s.steps) markStep();
    if (s.show.includes('issues')) showIssue(actors.issues.at);
    if (s.show.includes('live') && lastResult) renderResult(lastResult.q, lastResult.res);
    page.classList.remove('swap');
  };
  clearTimeout(swapTimer);
  if (instant || reduced) fill(); else { page.classList.add('swap'); swapTimer = setTimeout(fill, 190); }
  refreshPicks(); tip.hidden = true;
}
function markStep() { actors.pipeline.step = step; document.querySelectorAll('.steps li').forEach((li, k) => li.classList.toggle('on', k <= step)); }
function next() { if (!t0) t0 = performance.now(); const s = SLIDES[at]; if (s.steps && step < s.steps - 1) { step++; markStep(); } else if (at < SLIDES.length - 1) show(at + 1); }
function prev() { const s = SLIDES[at]; if (s.steps && step > 0) { step--; markStep(); } else if (at > 0) show(at - 1); }

// --- issues
function showIssue(i) {
  const n = D.conflicts.length; i = ((i % n) + n) % n; actors.issues.at = i; const c = D.conflicts[i];
  detail.innerHTML = `<h2>${esc(c.type.replace(/_/g, ' '))}</h2><p class="meta">Issue ${esc(c.id)} · ${i + 1} of ${n}${c.status ? ' · shown as ' + esc(c.status.replace(/_/g, ' ')) : ''}</p><p>${esc(c.reason)}</p>` +
    (c.says.length ? `<ul class="says">${c.says.map((a) => `<li><b>${esc(a.src || 'source')} says</b>${esc(a.value)}</li>`).join('')}</ul>` : '') +
    (c.urls.length ? `<p>${c.urls.map((u, k) => `<a href="${esc(u)}" target="_blank" rel="noopener">Source ${k + 1}</a>`).join(' · ')}</p>` : '');
}

// --- live archive
let lastResult = null, askRun = 0;
function renderResult(q, res) {
  const rows = res.claims.map((c, i) => `<li data-claim="${i}"><span class="badge ${c.status}"><i></i>${esc((STATUS[c.status] || STATUS.grey)[0])}</span> <b>${i + 1}</b><p>${esc(c.text)}</p>
      ${c.why[0] ? `<p class="why">${esc(c.why[0])}</p>` : ''}${c.sources.map((s) => `<p class="src">${esc(s.title)}${s.locator ? ' · ' + esc(s.locator) : ''}${s.url ? ` <a href="${esc(s.url)}" target="_blank" rel="noopener">source</a>` : ''}</p>`).join('')}</li>`).join('');
  detail.innerHTML = `<h2>${esc(q)}</h2>` + (rows ? `<ol class="claims">${rows}</ol>` : `<p class="notice">${esc(res.answer || 'The archive returned no answer.')}</p>`) +
    `<p class="meta">${res.checked ? 'Text checked as given.' : res.quoted ? 'Sentences quoted from the sources, no language model.' : `Written by ${esc(res.model || 'a language model')} from the retrieved passages, then checked.`} Green means supported by the cited source, not proven true. Red means not established here, not false.</p>`;
  actors.live.set(res.claims);
}
function selectClaim(i) { actors.live.select(i); document.querySelectorAll('.claims li').forEach((li) => li.classList.toggle('sel', Number(li.dataset.claim) === i)); document.querySelector(`.claims li[data-claim="${i}"]`)?.scrollIntoView({ block: 'nearest', behavior: reduced ? 'auto' : 'smooth' }); }
async function runLive(q, mode) {
  q = String(q || '').trim(); if (!q) return;
  const run = ++askRun; actors.live.set([]);
  detail.innerHTML = `<h2>${esc(mode === 'verify' ? 'Checking the text' : q)}</h2><p class="notice" role="status">Searching the sources and checking every sentence. This can take up to a minute.</p>`;
  try {
    let res;
    if (mode === 'verify') {
      const r = await fetch('/api/verify', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: q }) });
      if (!r.ok) throw Object.assign(new Error('HTTP ' + r.status), { kind: r.status === 429 ? 'busy' : 'ragDown' });
      res = normalize({ verification: await r.json(), answer: q }); res.checked = true;
    } else res = await ask(q);
    if (run !== askRun) return;
    lastResult = { q: mode === 'verify' ? 'Two true sentences, two invented ones' : q, res };
    if (SLIDES[at].show.includes('live')) renderResult(lastResult.q, res);
  } catch (err) {
    if (run !== askRun) return;
    const why = { busy: 'The archive is busy with other questions. Try again in a few seconds.', pageServer: 'This page lost contact with its own server. Reload it.', timeout: 'The archive took too long. Try again.' }[err.kind]
      || 'The archive did not answer. Start it with ./run.sh serve in the greenathon folder, then ask again.';
    detail.innerHTML = `<h2>${esc(q.slice(0, 80))}</h2><p class="notice">${esc(why)}</p>`;
  }
}

// ------------------------------------------------------------------ input
document.addEventListener('click', (e) => {
  const el = e.target.closest('[data-part],[data-step],[data-q],[data-verify],[data-issue],[data-weak],[data-claim],#next,#prev,#full');
  if (!el) return;
  if (el.id === 'next') return next();
  if (el.id === 'prev') return prev();
  if (el.id === 'full') return document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.();
  if (el.dataset.part != null) return show(SLIDES.findIndex((s) => s.part === Number(el.dataset.part)));
  if (el.dataset.step != null) { step = Number(el.dataset.step); return markStep(); }
  if (el.dataset.q) return runLive(el.dataset.q);
  if (el.dataset.verify) return runLive(el.dataset.verify, 'verify');
  if (el.dataset.issue) return showIssue(actors.issues.at + Number(el.dataset.issue));
  if (el.dataset.weak != null) { const on = el.getAttribute('aria-pressed') !== 'true'; el.setAttribute('aria-pressed', String(on)); el.textContent = on ? 'Hide co-mention links' : 'Show co-mention links'; actors.graph.weak.visible = on; return; }
  if (el.dataset.claim != null) return selectClaim(Number(el.dataset.claim));
});
document.addEventListener('submit', (e) => { const f = e.target.closest('form.ask'); if (!f) return; e.preventDefault(); runLive(f.q.value); f.q.blur(); });
document.addEventListener('input', (e) => { if (e.target.matches?.('[data-team]')) localStorage.setItem('pitch-team', e.target.textContent.trim()); });
document.addEventListener('keydown', (e) => {
  if (e.target.isContentEditable || /^(INPUT|TEXTAREA)$/.test(e.target.tagName)) { if (e.key === 'Escape') e.target.blur(); return; }
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (['ArrowRight', 'PageDown', ' ', 'Enter'].includes(e.key)) { if (e.target.closest?.('button,a') && (e.key === ' ' || e.key === 'Enter')) return; e.preventDefault(); next(); }
  else if (['ArrowLeft', 'PageUp', 'Backspace'].includes(e.key)) { e.preventDefault(); prev(); }
  else if (e.key === 'Home') show(0); else if (e.key === 'End') show(SLIDES.length - 1);
  else if (/^[0-9]$/.test(e.key)) show(e.key === '0' ? 9 : Number(e.key) - 1);
  else if (e.key === 'f' || e.key === 'F') $('#full').click();
  else if (e.key === 't' || e.key === 'T') t0 = 0;
});

const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
function pickAt(x, y) {
  if (!picks.length) return null;
  ndc.set((x / innerWidth) * 2 - 1, -(y / innerHeight) * 2 + 1); ray.setFromCamera(ndc, camera);
  const hit = ray.intersectObjects(picks.map((p) => p.obj), false)[0];
  return hit ? { p: picks.find((q) => q.obj === hit.object), id: hit.instanceId ?? 0 } : null;
}
let drag = null, hoverXY = null;
canvas.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, moved: 0 }; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener('pointermove', (e) => {
  if (drag) {
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.moved += Math.abs(dx) + Math.abs(dy); drag.x = e.clientX; drag.y = e.clientY;
    if (drag.moved > 5) { user.yaw -= dx * 0.005; user.pitch = Math.max(-0.5, Math.min(0.9, user.pitch + dy * 0.004)); canvas.classList.add('dragging'); tip.hidden = true; }
  } else hoverXY = [e.clientX, e.clientY];
});
canvas.addEventListener('pointerup', (e) => {
  const was = drag; drag = null; canvas.classList.remove('dragging');
  if (was && was.moved <= 5) { const h = pickAt(e.clientX, e.clientY); if (h && h.p.a.click) h.p.a.click(h.id); }
});
canvas.addEventListener('pointerleave', () => { hoverXY = null; tip.hidden = true; });
canvas.addEventListener('wheel', (e) => { e.preventDefault(); user.zoom = Math.max(0.35, Math.min(2.2, user.zoom * Math.exp(e.deltaY * 0.0012))); }, { passive: false });
canvas.addEventListener('dblclick', () => { user.yaw = user.pitch = 0; user.zoom = 1; });

// ------------------------------------------------------------------ frame
const wrap = (a) => { a %= Math.PI * 2; if (a > Math.PI) a -= Math.PI * 2; if (a < -Math.PI) a += Math.PI * 2; return a; };
let last = performance.now(), spin = 0, first = true;
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - last) / 1000); last = now; time += dt;
  const w = innerWidth, h = innerHeight;
  if (canvas.width !== Math.round(w * renderer.getPixelRatio()) || canvas.height !== Math.round(h * renderer.getPixelRatio())) { renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
  for (const a of Object.values(actors)) if (a.group.visible) a.update(dt);

  const s = SLIDES[at], g = typeof s.cam === 'function' ? s.cam() : s.cam;
  if (g.spin && !drag && !reduced) spin += dt * g.spin; if (!g.spin) spin = 0;
  const k = first || reduced ? 1 : 1 - Math.exp(-dt * 2.3); first = false;
  rig.t.lerp(new V3(...g.t), k); rig.d += (g.d * user.zoom - rig.d) * k;
  rig.yaw += wrap(g.yaw + user.yaw + spin - rig.yaw) * k; rig.pitch += (Math.max(0.03, Math.min(1.45, g.pitch + user.pitch)) - rig.pitch) * k;
  camera.position.set(rig.t.x + Math.sin(rig.yaw) * Math.cos(rig.pitch) * rig.d, rig.t.y + Math.sin(rig.pitch) * rig.d, rig.t.z + Math.cos(rig.yaw) * Math.cos(rig.pitch) * rig.d);
  camera.lookAt(rig.t);
  const r = page.getBoundingClientRect(), side = r.height > h * 0.9;            // the page is a left column, or a bottom sheet on narrow screens
  camera.setViewOffset(w, h, side ? -r.width / 2 : 0, side ? 0 : r.height / 2, w, h);
  renderer.render(scene, camera);

  if (hoverXY) {
    const [x, y] = hoverXY; hoverXY = null; const hit = pickAt(x, y);
    canvas.classList.toggle('pointing', !!hit);
    if (hit && hit.p.a.tip) { tip.innerHTML = hit.p.a.tip(hit.id); tip.hidden = false; tip.style.left = Math.min(x + 16, w - 300) + 'px'; tip.style.top = y + 18 + 'px'; } else tip.hidden = true;
    if (SLIDES[at].show.includes('graph')) actors.graph.spin = !hit;
  }
  if (t0) { const sec = Math.floor((now - t0) / 1000), el = $('#timer'); el.textContent = `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')}`; el.classList.toggle('over', sec >= 420); } else $('#timer').textContent = '0:00';
}
show(at, true);
addEventListener('hashchange', () => { const n = Number(location.hash.slice(1)) - 1; if (n >= 0 && n !== at) show(n); });   // pitch.html#5 opens slide 5
requestAnimationFrame(frame);
$('#loading').classList.add('done');
