// The walkable town, built from real data: Camerino's street layout and building footprints come
// from OpenStreetMap, and the red line is the race route traced through the official list of
// streets (2026 rules). The houses are drawn in a simple animated style on those real footprints.
// Not real: building heights (estimated unless recorded), windows, roof shapes and colours.
import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';

const WALK = 5.5, RUN = 13, AUTO = 20;         // metres per second: brisk, so 1.3 km stays a short visit
const BAY = 3.3, FLOOR = 3.1;                  // one window every BAY metres, one storey every FLOOR metres
const PLASTER = [0xf2dfbd, 0xecc793, 0xe7b9a0, 0xd9cdbb, 0xf3e9d2, 0xdfb98a];
const ROOF = [0xc9764a, 0xb9603a, 0xd0855a];

export async function createTown({ renderer, canvas, reducedMotion = false, bannerAt, fronts = [], props = [] }) {
  const T = await fetch('assets/town/town.json').then((r) => r.json());
  const R = T.route, CUM = T.cum, LENGTH = T.length;
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0xdcecf5, 40, 190);
  const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 600);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xb9a98f, 1.9));
  const sun = new THREE.DirectionalLight(0xfff0d8, 2.1); sun.position.set(60, 120, 40); scene.add(sun);
  const loader = new THREE.TextureLoader();
  const maxAniso = renderer.capabilities.getMaxAnisotropy();
  const tex = (url) => new Promise((res, rej) => loader.load(url, (t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = maxAniso; res(t); }, undefined, rej));
  let seed = 11; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const paint = (size, draw) => { const c = document.createElement('canvas'); c.width = c.height = size; draw(c.getContext('2d'), size); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = maxAniso; return t; };

  // ---- the route as a curve: position and direction at s metres ---------------------------------
  function at(s) {
    s = Math.max(0, Math.min(LENGTH, s));
    let i = 1; while (i < CUM.length - 1 && CUM[i] < s) i++;
    const a = R[i - 1], b = R[i], k = (s - CUM[i - 1]) / Math.max(0.001, CUM[i] - CUM[i - 1]);
    return { x: a[0] + (b[0] - a[0]) * k, z: a[1] + (b[1] - a[1]) * k, yaw: Math.atan2(b[0] - a[0], b[1] - a[1]) };
  }
  function nearestOnRoute(x, z) { let best = 0, bd = 1e18; R.forEach((p, i) => { const d = (p[0] - x) ** 2 + (p[1] - z) ** 2; if (d < bd) { bd = d; best = i; } }); return CUM[best]; }

  // ---- ground: grass, cobbled streets from the real street lines, paved squares ------------------
  {
    const land = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000), new THREE.MeshBasicMaterial({ color: 0x9db36c }));
    land.rotation.x = -Math.PI / 2; land.position.y = -0.06; scene.add(land);
    const cobble = paint(512, (g) => {
      g.fillStyle = '#9f927f'; g.fillRect(0, 0, 512, 512);
      const tones = ['#c9bca6', '#bfb09a', '#d2c6b1', '#b5a691', '#c4b39b'];
      for (let row = 0; row < 12; row++) for (let col = -1; col < 9; col++) { g.fillStyle = tones[Math.floor(rnd() * tones.length)]; g.beginPath(); g.roundRect(col * 64 + (row % 2 ? 32 : 0) + rnd() * 5, row * 42.7 + 3, 56 + rnd() * 10, 36, 9); g.fill(); }
    });
    const pos = [], uv = [], idx = [];
    for (const road of T.roads) {
      const p = road.p, w = road.w / 2; let run = 0; const base = pos.length / 3;
      for (let i = 0; i < p.length; i++) {
        const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)];
        let tx = b[0] - a[0], tz = b[1] - a[1]; const L = Math.hypot(tx, tz) || 1; tx /= L; tz /= L;
        if (i) run += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]);
        pos.push(p[i][0] - tz * w, 0.02, p[i][1] + tx * w, p[i][0] + tz * w, 0.02, p[i][1] - tx * w);
        uv.push(0, run / 4.2, road.w / 4.2, run / 4.2);
        if (i) { const k = base + i * 2; idx.push(k - 2, k, k - 1, k, k + 1, k - 1); }
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); geo.setIndex(idx);
    scene.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: cobble, side: THREE.DoubleSide })));
    const slabs = paint(512, (g) => {
      g.fillStyle = '#b9a98f'; g.fillRect(0, 0, 512, 512);
      const tones = ['#e6dac4', '#dccfb6', '#eadfcb', '#d6c8ad'];
      for (let row = 0; row < 4; row++) for (let col = 0; col < 4; col++) { g.fillStyle = tones[Math.floor(rnd() * tones.length)]; g.fillRect(col * 128 + 3, row * 128 + 3, 122, 122); }
    });
    for (const sq of T.squares) {
      const g = new THREE.ShapeGeometry(new THREE.Shape(sq.map((q) => new THREE.Vector2(q[0], -q[1]))));
      const u = g.attributes.uv, p2 = g.attributes.position;
      for (let i = 0; i < u.count; i++) u.setXY(i, p2.getX(i) / 5, p2.getY(i) / 5);
      const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: slabs, side: THREE.DoubleSide }));
      m.rotation.x = -Math.PI / 2; m.position.y = 0.035; scene.add(m);
    }
  }

  // ---- the race route painted on the ground: white casing, dashed red line -----------------------
  {
    const ribbon = (w, y, mat, vScale) => {
      const pos = [], uv = [], idx = [];
      for (let i = 0; i < R.length; i++) {
        const a = R[Math.max(0, i - 1)], b = R[Math.min(R.length - 1, i + 1)];
        let tx = b[0] - a[0], tz = b[1] - a[1]; const L = Math.hypot(tx, tz) || 1; tx /= L; tz /= L;
        pos.push(R[i][0] - tz * w, y, R[i][1] + tx * w, R[i][0] + tz * w, y, R[i][1] - tx * w);
        uv.push(0, CUM[i] / vScale, 1, CUM[i] / vScale);
        if (i) { const k = i * 2; idx.push(k - 2, k, k - 1, k, k + 1, k - 1); }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
      scene.add(new THREE.Mesh(g, mat));
    };
    ribbon(0.62, 0.05, new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide }), 1);
    const dash = paint(64, (g) => { g.clearRect(0, 0, 64, 64); g.fillStyle = '#C8372D'; g.fillRect(0, 0, 64, 40); });
    ribbon(0.36, 0.065, new THREE.MeshBasicMaterial({ map: dash, transparent: true, alphaTest: 0.5, side: THREE.DoubleSide }), 2.4);
  }

  // ---- houses on the real footprints ---------------------------------------------------------------
  const markEdges = {};                       // for each named place: the wall that faces the route
  {
    const facade = paint(256, (g) => {
      g.fillStyle = '#ffffff'; g.fillRect(0, 0, 256, 256);
      g.fillStyle = 'rgba(0,0,0,0.05)'; for (let i = 0; i < 60; i++) g.fillRect(rnd() * 256, rnd() * 256, 10 + rnd() * 30, 2);
      g.fillStyle = '#e9e2d6'; g.fillRect(98, 84, 60, 96);                                    // stone frame
      g.fillStyle = '#7d93a3'; g.fillRect(104, 90, 48, 84);                                   // glass
      g.fillStyle = '#e9e2d6'; g.fillRect(126, 90, 4, 84); g.fillRect(104, 130, 48, 4);       // glazing bars
      g.fillStyle = '#7c9a70'; g.fillRect(82, 86, 16, 92); g.fillRect(158, 86, 16, 92);       // shutters
      g.fillStyle = 'rgba(0,0,0,0.14)'; for (let y = 92; y < 176; y += 10) { g.fillRect(84, y, 12, 2); g.fillRect(160, y, 12, 2); }
      g.fillStyle = '#cfc6b6'; g.fillRect(94, 180, 68, 8);                                    // sill
      g.fillStyle = 'rgba(0,0,0,0.06)'; g.fillRect(0, 246, 256, 10);                          // storey line
    });
    // the wall of a footprint that looks at the route: where a photo-based front is hung
    const frontEdge = (b) => {
      const p = b.p, n = p.length; let area2 = 0, best = null;
      for (let i = 0; i < n; i++) { const a = p[i], c = p[(i + 1) % n]; area2 += a[0] * c[1] - c[0] * a[1]; }
      const out = area2 > 0 ? 1 : -1;
      for (let i = 0; i < n; i++) {
        const a = p[i], c = p[(i + 1) % n], dx = c[0] - a[0], dz = c[1] - a[1], len = Math.hypot(dx, dz);
        if (len < 5) continue;
        const nx = (out > 0 ? dz : -dz) / len, nz = (out > 0 ? -dx : dx) / len, mx = (a[0] + c[0]) / 2, mz = (a[1] + c[1]) / 2;
        let d = 1e18, near = R[0]; for (const q of R) { const dd = (q[0] - mx) ** 2 + (q[1] - mz) ** 2; if (dd < d) { d = dd; near = q; } }
        d = Math.sqrt(d) || 1;
        const facing = ((near[0] - mx) * nx + (near[1] - mz) * nz) / d;          // 1 = the wall looks straight at the route
        const score = d * (2 - facing) - Math.min(len, 20) * 0.5;
        if (facing > 0.35 && (!best || score < best.score)) best = { score, mx, mz, nx, nz, len, h: b.h };
      }
      return best;
    };
    const within = (b, x, z) => { let hit = false; const p = b.p; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][1] > z) !== (p[j][1] > z) && x < ((p[j][0] - p[i][0]) * (z - p[i][1])) / (p[j][1] - p[i][1]) + p[i][0]) hit = !hit; return hit; };
    const wp = [], wn = [], wu = [], wc = [], rp = [], rn = [], rc = [];
    const col = new THREE.Color(), v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), nn = new THREE.Vector3();
    const tri = (arr, nor, cols, a, b, c, color) => {          // one triangle, wound so its face normal points up/outwards as given
      v1.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]); v2.set(c[0] - a[0], c[1] - a[1], c[2] - a[2]); nn.crossVectors(v1, v2).normalize();
      arr.push(...a, ...b, ...c); for (let i = 0; i < 3; i++) { nor.push(nn.x, nn.y, nn.z); cols.push(color.r, color.g, color.b); }
    };
    for (const b of T.buildings) {
      const p = b.p, n = p.length, h = b.h;
      let area2 = 0, cx = 0, cz = 0;
      for (let i = 0; i < n; i++) { const a = p[i], c = p[(i + 1) % n]; area2 += a[0] * c[1] - c[0] * a[1]; cx += a[0]; cz += a[1]; }
      cx /= n; cz /= n;
      const out = area2 > 0 ? 1 : -1;                           // which side of each edge is outside
      col.set(PLASTER[b.k % PLASTER.length]); if (b.mark) col.set(0xf6e6c4);
      const floors = Math.max(1, Math.round(h / FLOOR));
      for (let i = 0; i < n; i++) {
        const a = p[i], c = p[(i + 1) % n], dx = c[0] - a[0], dz = c[1] - a[1], len = Math.hypot(dx, dz);
        if (len < 0.3) continue;
        const bays = Math.max(1, Math.round(len / BAY));
        const A0 = [a[0], 0, a[1]], B0 = [c[0], 0, c[1]], B1 = [c[0], h, c[1]], A1 = [a[0], h, a[1]];
        const quad = out > 0 ? [[A0, B1, B0, [0, 0], [bays, floors], [bays, 0]], [A0, A1, B1, [0, 0], [0, floors], [bays, floors]]]
          : [[A0, B0, B1, [0, 0], [bays, 0], [bays, floors]], [A0, B1, A1, [0, 0], [bays, floors], [0, floors]]];
        for (const [q0, q1, q2, u0, u1, u2] of quad) { tri(wp, wn, wc, q0, q1, q2, col); wu.push(...u0, ...u1, ...u2); }
      }
      if (b.mark) markEdges[b.mark] = frontEdge(b);
      // roof: slopes rising to a smaller copy of the footprint, then a flat cap
      const rise = Math.min(3.2, Math.max(1.2, Math.sqrt(Math.abs(area2) / 2) * 0.16)), inner = p.map((q) => [cx + (q[0] - cx) * 0.5, cz + (q[1] - cz) * 0.5]);
      col.set(ROOF[b.k % ROOF.length]);
      const up = (a, c, e) => { v1.set(c[0] - a[0], c[1] - a[1], c[2] - a[2]); v2.set(e[0] - a[0], e[1] - a[1], e[2] - a[2]); return nn.crossVectors(v1, v2).y >= 0; };
      for (let i = 0; i < n; i++) {
        const j = (i + 1) % n, A = [p[i][0], h, p[i][1]], B = [p[j][0], h, p[j][1]], C = [inner[j][0], h + rise, inner[j][1]], D = [inner[i][0], h + rise, inner[i][1]];
        if (up(A, B, C)) { tri(rp, rn, rc, A, B, C, col); tri(rp, rn, rc, A, C, D, col); } else { tri(rp, rn, rc, A, C, B, col); tri(rp, rn, rc, A, D, C, col); }
      }
      const contour = inner.map((q) => new THREE.Vector2(q[0], q[1]));
      for (const f of THREE.ShapeUtils.triangulateShape(contour, [])) {
        const A = [inner[f[0]][0], h + rise, inner[f[0]][1]], B = [inner[f[1]][0], h + rise, inner[f[1]][1]], C = [inner[f[2]][0], h + rise, inner[f[2]][1]];
        if (up(A, B, C)) tri(rp, rn, rc, A, B, C, col); else tri(rp, rn, rc, A, C, B, col);
      }
    }
    // a porch or front block is often mapped as its own footprint in front of the main one: hang the front on that instead
    for (const key of Object.keys(markEdges)) for (let turn = 0; turn < 2; turn++) {
      const e = markEdges[key]; if (!e) break;
      const front = T.buildings.find((b) => !b.mark && within(b, e.mx + e.nx * 1.5, e.mz + e.nz * 1.5));
      const e2 = front && frontEdge(front);
      if (!e2) break;
      markEdges[key] = e2;
    }
    const mesh = (p, nrm, c, u, mat) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); if (u) g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); scene.add(new THREE.Mesh(g, mat)); };
    mesh(wp, wn, wc, wu, new THREE.MeshLambertMaterial({ map: facade, vertexColors: true }));
    mesh(rp, rn, rc, null, new THREE.MeshLambertMaterial({ vertexColors: true }));
  }

  // ---- fronts redrawn from real photos, hung on the real wall that faces the route ----------------
  const spots = {};                            // where each named place is, for markers
  for (const key of Object.keys(T.places)) { const e = markEdges[key]; spots[key] = e ? { x: e.mx + e.nx * 0.5, z: e.mz + e.nz * 0.5, y: Math.min(9, e.h + 1) } : { x: T.places[key][0], z: T.places[key][1], y: 8 }; }
  for (const f of fronts) {
    const e = markEdges[f.place]; if (!e) continue;
    tex(f.img).then((t) => {
      const w = Math.min(f.width, Math.max(f.min || 8, e.len * 1.05)), h = w * t.image.height / t.image.width;
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: t, alphaTest: 0.5, alphaToCoverage: true }));
      m.position.set(e.mx + e.nx * 0.35, h / 2, e.mz + e.nz * 0.35); m.rotation.y = Math.atan2(e.nx, e.nz);
      scene.add(m); spots[f.place].y = Math.min(h * 0.55, 9);
    }).catch(() => {});
  }
  const sprites = [];
  for (const q of props) {                     // things that stand on the route side (bonfire, the prize), drawn from real photos
    const p = at(q.at < 0 ? LENGTH + q.at : q.at), mat = new THREE.SpriteMaterial({ transparent: true, alphaTest: 0.1 });
    const s = new THREE.Sprite(mat); s.center.set(0.5, 0); s.visible = false;
    s.position.set(p.x + Math.cos(p.yaw) * q.side, 0, p.z - Math.sin(p.yaw) * q.side);
    spots[q.id] = { x: s.position.x, z: s.position.z, y: q.height + 0.6 };
    tex(q.img).then((t) => { mat.map = t; mat.needsUpdate = true; s.scale.set(q.height * t.image.width / t.image.height, q.height, 1); s.visible = true; }).catch(() => {});
    scene.add(s); sprites.push({ q, s });
  }

  // ---- banners across the route, in the colours of the Terziere whose part of town it is ----------
  if (bannerAt) {
    const half = new THREE.PlaneGeometry(0.34, 1.25), rope = new THREE.MeshBasicMaterial({ color: 0x5a4a3a }), mats = new Map();
    const colour = (c) => mats.get(c) || (mats.set(c, new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })), mats.get(c));
    for (let s = 45; s < LENGTH - 20; s += 55) {
      const p = at(s), g = new THREE.Group(); g.position.set(p.x, 0, p.z); g.rotation.y = p.yaw; scene.add(g);
      const r = new THREE.Mesh(new THREE.BoxGeometry(5.4, 0.04, 0.04), rope); r.position.y = 6.4; g.add(r);
      const pairs = bannerAt(s / LENGTH);
      for (let k = 0; k < 3; k++) { const [a, c] = pairs[k % pairs.length]; [a, c].forEach((cl, j) => { const m = new THREE.Mesh(half, colour(cl)); m.position.set((k - 1) * 1.6 + (j ? 0.17 : -0.17), 5.75, 0); g.add(m); }); }
    }
  }

  // ---- the person -------------------------------------------------------------------------------
  const person = new THREE.Group(); person.visible = false; person.scale.setScalar(1.15); scene.add(person);
  const shadow = new THREE.Mesh(new THREE.CircleGeometry(0.42, 24), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.22, depthWrite: false }));
  shadow.rotation.x = -Math.PI / 2; shadow.position.y = 0.08; person.add(shadow);
  let mixer = null, current = null, tint = '#C8372D';
  const skin = [], actions = {};
  const play = (name, fade = 0.25) => { const nx = actions[name]; if (!nx || nx === current) return; nx.reset().setEffectiveWeight(1).fadeIn(fade).play(); current && current.fadeOut(fade); current = nx; };
  const ready = new GLTFLoader().loadAsync('vendor/models/Xbot.glb').then((gltf) => {
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      o.frustumCulled = false; o.material = o.material.clone(); o.material.roughness = 0.75; o.material.metalness = 0;
      if (/Joints/i.test(o.material.name)) o.material.color.set(0x2a2422); else skin.push(o.material);
    });
    person.add(gltf.scene);
    mixer = new THREE.AnimationMixer(gltf.scene);
    for (const clip of gltf.animations) if (['idle', 'walk', 'run'].includes(clip.name)) actions[clip.name] = mixer.clipAction(clip);
    play('idle', 0); skin.forEach((m) => m.color.set(tint)); person.visible = true;
  });

  // ---- which points are inside a building (so the camera can stay out of walls) -----------------
  const boxes = T.buildings.map((b) => { let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (const q of b.p) { x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); z0 = Math.min(z0, q[1]); z1 = Math.max(z1, q[1]); } return { p: b.p, x0: x0 - 0.6, x1: x1 + 0.6, z0: z0 - 0.6, z1: z1 + 0.6 }; });
  function indoors(x, z) {
    for (const b of boxes) {
      if (x < b.x0 || x > b.x1 || z < b.z0 || z > b.z1) continue;
      let hit = false; const p = b.p;
      for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][1] > z) !== (p[j][1] > z) && x < ((p[j][0] - p[i][0]) * (z - p[i][1])) / (p[j][1] - p[i][1]) + p[i][0]) hit = !hit;
      if (hit) return true;
    }
    return false;
  }

  // ---- state and one step of time ---------------------------------------------------------------
  const st = { s: 0, back: 7, target: null, yaw: at(0).yaw, cam: at(0).yaw, look: 0, input: { x: 0, y: 0, run: false }, auto: null, ox: 0, oy: 0, cox: 0, coy: 0, snap: true, vw: 1, vh: 1 };
  const camPos = new THREE.Vector3(), camAt = new THREE.Vector3(), desPos = new THREE.Vector3(), desAt = new THREE.Vector3();
  const diff = (a, b) => { let d = (a - b) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; return d; };

  function update(dt) {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (w !== st.vw || h !== st.vh) { st.vw = w; st.vh = h; camera.aspect = w / h; camera.updateProjectionMatrix(); }
    let speed = 0;
    const iy = st.input.y;
    if (Math.abs(iy) > 0.12) {
      st.auto && st.auto.done(false); st.auto = null;
      speed = (st.input.run || Math.abs(iy) > 0.92 ? RUN : WALK) * Math.sign(iy);
    } else if (st.auto) {
      const d = st.auto.s - st.s;
      if (Math.abs(d) > 0.3) speed = Math.sign(d) * Math.min(AUTO, Math.abs(d) / Math.max(dt, 0.001), 3 + Math.abs(d) * 1.2);
      else { const a = st.auto; st.auto = null; st.s = a.s; a.done(true); }
    }
    if (speed) st.s = Math.max(0, Math.min(LENGTH, st.s + speed * dt));
    const moving = speed !== 0 && st.s > 0 && st.s < LENGTH;
    const p = at(st.s), ease = reducedMotion ? 1 : Math.min(1, dt * 8);
    if (moving || st.snap) st.yaw += diff(speed < 0 ? p.yaw + Math.PI : p.yaw, st.yaw) * (st.snap ? 1 : ease);
    play(moving ? (Math.abs(speed) > WALK * 1.6 ? 'run' : 'walk') : 'idle');
    if (mixer) mixer.update(reducedMotion && !moving ? 0 : dt);
    person.position.set(p.x, 0, p.z); person.rotation.y = st.yaw;

    // camera: behind the direction of travel; ← → look around and it swings back when released
    if (moving || Math.abs(st.input.x) > 0.12) st.target = null;                 // walking or looking around releases the view
    const want = st.target ? diff(Math.atan2(st.target.x - p.x, st.target.z - p.z), st.cam) : (Math.abs(st.input.x) > 0.12 ? -st.input.x * 1.25 : 0);
    st.look += diff(want, st.look) * (reducedMotion ? 1 : Math.min(1, dt * 3));
    st.cam += diff(p.yaw, st.cam) * (st.snap || reducedMotion ? 1 : Math.min(1, dt * 2.4));
    const yaw = st.cam + st.look, portrait = w / h < 0.85, far = portrait ? 9 : 7.2;
    let back = 2.8;                                                // step back from the person until a wall would be in the way
    const sx = Math.cos(yaw) * 0.5, sz = -Math.sin(yaw) * 0.5;     // also keep a little room on both sides of the camera
    const blocked = (d) => { const x = p.x - Math.sin(yaw) * d, z = p.z - Math.cos(yaw) * d; return indoors(x, z) || indoors(x + sx, z + sz) || indoors(x - sx, z - sz); };
    while (back < far && !blocked(back + 0.9)) back += 0.4;
    st.back += (back - st.back) * (st.snap || reducedMotion ? 1 : Math.min(1, dt * 4)); back = st.back;
    const up = (portrait ? 5.2 : 4.2) + (far - back) * 0.45;      // closer in means looking down more, so the person stays in view
    const lead = 3 * (back / far);
    desAt.set(p.x + Math.sin(yaw) * lead, 1.9, p.z + Math.cos(yaw) * lead);
    desPos.set(p.x - Math.sin(yaw) * back, up, p.z - Math.cos(yaw) * back);
    const a = st.snap || reducedMotion ? 1 : 1 - Math.exp(-dt * 5);
    st.snap = false;
    camPos.lerp(desPos, a); camAt.lerp(desAt, a);
    st.cox += (st.ox - st.cox) * a; st.coy += (st.oy - st.coy) * a;
    camera.position.copy(camPos); camera.lookAt(camAt);
    camera.setViewOffset(w, h, st.cox * w, st.coy * h, w, h);
    const t = performance.now() / 1000;
    for (const { q, s } of sprites) if (q.flicker && !reducedMotion && s.visible) s.scale.y = q.height * (1 + Math.sin(t * 9) * 0.03 + Math.sin(t * 23) * 0.02);
    renderer.render(scene, camera);
  }

  const v = new THREE.Vector3();
  return {
    ready, update, length: LENGTH, streets: T.streets, credit: T.credit, spots,
    get s() { return st.s; },
    where() { let i = T.streets.findIndex((x) => st.s <= x.to); if (i < 0) i = T.streets.length - 1; return { name: T.streets[i].name, index: i, count: T.streets.length }; },
    /** distance along the route of the point nearest to a named place */
    along(key) { const q = spots[key]; return q ? nearestOnRoute(q.x, q.z) : 0; },
    place(s) { st.s = s; st.auto = null; st.snap = true; },
    setInput(x, y, run = false) { st.input.x = x; st.input.y = y; st.input.run = run; },
    walkTo(s) { st.auto && st.auto.done(false); if (reducedMotion) { st.s = s; st.snap = true; return Promise.resolve(true); } return new Promise((done) => { st.auto = { s, done }; }); },
    setTint(hex) { tint = hex; skin.forEach((m) => m.color.set(hex)); },
    setOffset(ox, oy) { st.ox = ox; st.oy = oy; },
    /** turn the view toward a point (a building front, the bonfire) until the visitor walks on */
    lookAt(x, z) { st.target = x == null ? null : { x, z }; },
    setSky(hex) { scene.fog.color.set(hex); },
    project(x, y, z) { v.set(x, y, z).project(camera); return { x: (v.x * 0.5 + 0.5) * st.vw, y: (-v.y * 0.5 + 0.5) * st.vh, visible: v.z < 1 && Math.abs(v.x) < 1.02 && Math.abs(v.y) < 1.02 }; },
    pointAt: at,
  };
}
