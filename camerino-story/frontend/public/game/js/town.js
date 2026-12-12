// The walkable town, built from real data: Camerino's street layout and building footprints come
// from OpenStreetMap, and the red line is the race route traced through the official list of
// streets (2026 rules), adjusted for space beside the walls. The houses are drawn in a simple animated style on those real footprints.
// Not real: building heights (estimated unless recorded), windows, doors, roof shapes and colours,
// the paving next to the houses and the hills on the horizon. The sun and its shadows are drawn too.
import { streetBlocks } from './blocks.js';
import { stoneMaps } from './stone.js';
import { wallMaterials, wallShade } from './masonry.js';
import { FLOOR } from './facades.js';
import { drape, paving } from './drape.js';
import { ground } from './grade.js';
import { ambience } from './foley.js';
import * as THREE from '../vendor/three.module.min.js';
import { cathedral, palace, sanctuary } from './landmarks.js';
import { entrance, forecourt, palaceDoor, palaceWalls, portico, towers } from './cavour.js';
import { celebration, finishSquare } from './finish.js';
import { horizon } from './horizon.js';
import { circling } from './swifts.js';
import { townMap } from './town-map.js';
import { orbit, tracking } from './tracking.js';
import { streetClearance } from './clearance.js';
import { walkingLine } from './route.js';
import { arrangeFestival, welcomeCrowds } from './festa.js';
import { flyColours } from './bunting.js';
import { dressTown, squarePaving } from './piazza.js';
import { createGuide, WALK, RUN, TAKEOFF } from './guide.js';

const ROUTE_HEIGHT = .057;
const BAY = 3.3; // metres between openings
const PLASTER = [0xf2dfbd, 0xecc793, 0xe7b9a0, 0xd9cdbb, 0xf3e9d2, 0xdfb98a];
const ROOF = [0xc9764a, 0xb9603a, 0xd0855a];

export async function createTown({ renderer, canvas, isPaused = () => false, bannerAt, fronts = [], props = [] }) {
  const T = await fetch('assets/town/town.json').then((r) => r.json());
  const { points: R, distances: CUM, step } = walkingLine(T);
  const LENGTH = T.length;
  const scene = new THREE.Scene();
  const blocks = streetBlocks();
  scene.fog = new THREE.Fog(0xdcecf5, 40, 190);
  const camera = new THREE.PerspectiveCamera(57, 1, 0.3, 600);
  // Cooler sky above, warm light bouncing back up from the stone.
  const fill = new THREE.HemisphereLight(0xe0ebff, 0xffc7a6, 1.62);
  scene.add(fill);
  const sun = new THREE.DirectionalLight(0xffe6ba, 2.95);
  // The sun casts real shadows. Its shadow box follows the walker in whole shadow-map pixels, so shadow edges do not crawl.
  const coarse = matchMedia('(pointer: coarse)').matches;          // phones and tablets get a smaller shadow map
  const SUN = new THREE.Vector3(-75, 96, 44).normalize();           // from the ground toward the sun: a mid-morning height, so houses throw shadows about as long as they are tall
  const SH_HALF = coarse ? 41 : 49, SH_MAP = coarse ? 1024 : 2048, SH_TEXEL = (SH_HALF * 2) / SH_MAP;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  sun.castShadow = true; sun.shadow.mapSize.set(SH_MAP, SH_MAP);
  Object.assign(sun.shadow.camera, { left: -SH_HALF, right: SH_HALF, top: SH_HALF, bottom: -SH_HALF, near: 60, far: 340 });
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.bias = -0.00008; sun.shadow.normalBias = 0.022;
  scene.add(sun, sun.target);
  const sunX = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), SUN).normalize(), sunY = new THREE.Vector3().crossVectors(SUN, sunX);
  function aimSun(x, z, sunset = 0) {
    // Let the sun sink towards the horizon without changing its bearing.
    SUN.set(-75, 96 - 66 * sunset, 44).normalize();
    sunY.crossVectors(SUN, sunX);
    const y = ground(x,z);
    const a = Math.round((x * sunX.x + z * sunX.z) / SH_TEXEL) * SH_TEXEL;
    const b = Math.round((x * sunY.x + y * sunY.y + z * sunY.z) / SH_TEXEL) * SH_TEXEL;
    const c = x * SUN.x + y * SUN.y + z * SUN.z;
    sun.target.position.set(sunX.x * a + sunY.x * b + SUN.x * c, sunY.y * b + SUN.y * c, sunX.z * a + sunY.z * b + SUN.z * c);
    sun.position.copy(sun.target.position).addScaledVector(SUN, 200);
    sun.target.updateMatrixWorld();
  }
  aimSun(0, 0);
  const loader = new THREE.TextureLoader();
  const maxAniso = renderer.capabilities.getMaxAnisotropy();
  const tex = (url) => new Promise((res, rej) => loader.load(url, (t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = maxAniso; res(t); }, undefined, rej));
  let seed = 61556191; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const paint = (size, draw, height = size) => { const c = document.createElement('canvas'); c.width = size; c.height = height; draw(c.getContext('2d'), size, height); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = maxAniso; return t; };
  // small irregular marks that make a flat colour read as stone, plaster or grass; drawn again across the edges so the picture tiles
  const grain = (g, w, h, count, colours, max = 3) => {
    for (let i = 0; i < count; i++) {
      g.fillStyle = colours[i % colours.length];
      const x = rnd() * w, y = rnd() * h, r = 0.6 + rnd() * max, squash = 0.5 + rnd() * 0.5, turn = rnd() * 3;
      for (const [ox, oy] of [[0, 0], [-w, 0], [0, -h], [-w, -h]]) { g.beginPath(); g.ellipse(x + ox, y + oy, r, r * squash, turn, 0, 7); g.fill(); }
    }
  };
  const lit = (opts) => new THREE.MeshLambertMaterial(opts);
  const lay = (m) => { m.receiveShadow = true; scene.add(m); return m; };

  // ---- the route as a curve: position and direction at s metres ---------------------------------
  function at(s) {
    s = Math.max(0, Math.min(LENGTH, s));
    const i = Math.max(1, Math.min(CUM.length - 1, Math.ceil(s / step)));
    const a = R[i - 1], b = R[i], k = (s - CUM[i - 1]) / Math.max(0.001, CUM[i] - CUM[i - 1]);
    return { x: a[0] + (b[0] - a[0]) * k, z: a[1] + (b[1] - a[1]) * k, yaw: Math.atan2(b[0] - a[0], b[1] - a[1]) };
  }
  function nearestOnRoute(x, z) { let best = 0, bd = 1e18; R.forEach((p, i) => { const d = (p[0] - x) ** 2 + (p[1] - z) ** 2; if (d < bd) { bd = d; best = i; } }); return CUM[best]; }

  // ---- ground: grass, cobbled streets from the real street lines, paved squares ------------------
  const surface = paving();
  const squares = [...T.squares, portico, forecourt, finishSquare(scene, paint, at(LENGTH)), ...squarePaving(scene, paint)];
  const cobble = stoneMaps(false, maxAniso);
  {
    const grass = paint(256, (g, S) => {
      g.fillStyle = '#86a05c'; g.fillRect(0, 0, S, S);
      grain(g, S, S, 700, ['rgba(58,92,40,0.16)', 'rgba(176,196,112,0.15)', 'rgba(120,142,70,0.18)'], 7);
      grain(g, S, S, 500, ['rgba(40,70,30,0.14)', 'rgba(210,220,150,0.10)'], 1.5);
    });
    grass.repeat.set(4000 / 12, 4000 / 12);
    const field = new THREE.PlaneGeometry(4000, 4000).rotateX(-Math.PI/2);
    const land = lay(new THREE.Mesh(drape(field), lit({ map: grass })));
    land.position.y = -.1;
    const pos = [], uv = [], idx = [];
    for (const road of T.roads) {
      const p = road.p, w = road.w / 2; let run = 0; const base = pos.length / 3;
      for (let i = 0; i < p.length; i++) {
        const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)];
        let tx = b[0] - a[0], tz = b[1] - a[1]; const L = Math.hypot(tx, tz) || 1; tx /= L; tz /= L;
        if (i) run += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]);
        pos.push(p[i][0] - tz * w, 0.02, p[i][1] + tx * w, p[i][0] + tz * w, 0.02, p[i][1] - tx * w);
        uv.push(0, run / 3, road.w / 3, run / 3);
        if (i) { const k = base + i * 2; idx.push(k - 2, k, k - 1, k, k + 1, k - 1); }
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); geo.setIndex(idx);
    blocks.track(lay(new THREE.Mesh(surface.add(drape(geo), .02), lit({ ...cobble, side: THREE.DoubleSide }))));
    const slabs = stoneMaps(true, maxAniso);
    for (const sq of squares) {
      const g = new THREE.ShapeGeometry(new THREE.Shape(sq.map((q) => new THREE.Vector2(q[0], -q[1]))));
      const u = g.attributes.uv, p2 = g.attributes.position;
      for (let i = 0; i < u.count; i++) u.setXY(i, p2.getX(i) / 4, p2.getY(i) / 4);
      g.rotateX(-Math.PI/2);
      const m = lay(new THREE.Mesh(drape(g), lit({ ...slabs, side: THREE.DoubleSide })));
      m.position.y = .035;
      surface.add(m.geometry, m.position.y);
    }
  }

  // ---- the race route as a narrow red band with inlaid directional chevrons -----------------------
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
      lay(new THREE.Mesh(drape(g), mat));
    };
    const inlay = paint(128, (g, w, h) => {
      g.fillStyle = '#9b3824';
      g.fillRect(0, 0, w, h);
      g.fillStyle = '#d64232';
      g.fillRect(5, 0, w - 10, h);
      for (const x of [10, 111]) {
        g.fillStyle = '#ffc669';
        g.fillRect(x, 0, 7, h);
      }
      g.strokeStyle = '#fff2ca';
      g.lineWidth = 12;
      g.lineJoin = g.lineCap = 'round';
      for (const y of [216, 262]) {
        g.beginPath();
        g.moveTo(34, y + 29);
        g.lineTo(64, y);
        g.lineTo(94, y + 29);
        g.stroke();
      }
    }, 512);
    ribbon(0.28, ROUTE_HEIGHT, lit({ map: inlay, side: THREE.DoubleSide }), 2.24);
  }

  // ---- houses on the real footprints ---------------------------------------------------------------
  const walls = [];
  const markEdges = {};                       // for each named place: the wall that faces the route
  {
    // A separate seed keeps the shop bays stable as the lawn changes.
    seed = 266659562;
    const plaster = (g, w, h) => {               // white wall with faint streaks and blotches; the house colour is multiplied in
      g.fillStyle = '#ffffff'; g.fillRect(0, 0, w, h);
      grain(g, w, h, Math.round(w * h / 300), ['rgba(90,70,50,0.03)', 'rgba(255,255,255,0.5)', 'rgba(120,100,80,0.025)'], 5);
      g.fillStyle = 'rgba(60,45,30,0.04)'; for (let i = 0; i < w / 6; i++) g.fillRect(rnd() * w, rnd() * h, 1 + rnd() * 2, 20 + rnd() * 60);   // rain streaks
    };
    // upper storeys: one picture is two window bays wide and one storey tall
    const facade = paint(512, (g) => {
      plaster(g, 512, 256);
      const win = (x, open, shutter) => {
        g.fillStyle = 'rgba(0,0,0,0.10)'; g.fillRect(x + 96, 82, 64, 104);                    // soft shadow around the frame
        g.fillStyle = '#e4dccd'; g.fillRect(x + 98, 84, 60, 96);                               // stone frame
        g.fillStyle = '#5f7686'; g.fillRect(x + 104, 90, 48, 84);                              // glass
        g.fillStyle = 'rgba(255,255,255,0.16)'; g.fillRect(x + 104, 90, 48, 26);               // sky in the glass
        g.fillStyle = 'rgba(0,0,0,0.22)'; g.fillRect(x + 104, 90, 48, 6);                      // the lintel's shade
        g.fillStyle = '#e4dccd'; g.fillRect(x + 126, 90, 4, 84); g.fillRect(x + 104, 130, 48, 4);   // glazing bars
        g.fillStyle = shutter;
        if (open) { g.fillRect(x + 82, 86, 16, 92); g.fillRect(x + 158, 86, 16, 92); } else g.fillRect(x + 104, 90, 48, 84);
        g.fillStyle = 'rgba(0,0,0,0.16)';
        for (let y = 92; y < 176; y += 7) { if (open) { g.fillRect(x + 84, y, 12, 2); g.fillRect(x + 160, y, 12, 2); } else { g.fillRect(x + 106, y, 20, 2); g.fillRect(x + 130, y, 20, 2); } }
        g.fillStyle = '#cfc6b6'; g.fillRect(x + 92, 180, 72, 8);                               // sill
        g.fillStyle = 'rgba(0,0,0,0.13)'; g.fillRect(x + 94, 188, 68, 5);                      // and its shade
        g.fillStyle = 'rgba(70,55,40,0.07)'; g.fillRect(x + 100, 193, 5, 40); g.fillRect(x + 150, 193, 4, 30);   // stains under the sill
      };
      win(0, true, '#6f8a64'); win(256, false, '#7a5d43');
      g.fillStyle = 'rgba(0,0,0,0.05)'; g.fillRect(0, 248, 512, 8);                           // storey line
    }, 256);
    // street level: one picture is four bays wide (door, window, wide portal, window) and one tall storey high
    const streetLevel = paint(1024, (g) => {
      plaster(g, 1024, 256);
      g.fillStyle = '#c3b8a5'; g.fillRect(0, 214, 1024, 42);                                  // stone base course
      g.fillStyle = 'rgba(0,0,0,0.12)'; g.fillRect(0, 212, 1024, 3);
      g.fillStyle = 'rgba(60,48,36,0.22)'; for (let x = rnd() * 40; x < 1024; x += 44 + rnd() * 30) g.fillRect(x, 216, 2, 40);
      grain(g, 1024, 256, 260, ['rgba(60,48,36,0.07)'], 5);
      const arch = (cx, w, top, fill) => {      // a round-headed opening standing on the ground
        g.fillStyle = fill; g.beginPath(); g.moveTo(cx - w / 2, 256); g.lineTo(cx - w / 2, top + w / 2); g.arc(cx, top + w / 2, w / 2, Math.PI, 0); g.lineTo(cx + w / 2, 256); g.closePath(); g.fill();
      };
      const door = (cx, w, top, wood) => {
        arch(cx, w + 26, top - 13, '#ddd4c4'); arch(cx, w, top, wood);                         // stone surround, then the leaves
        g.fillStyle = 'rgba(0,0,0,0.20)'; for (let x = cx - w / 2 + 9; x < cx + w / 2 - 3; x += 12) g.fillRect(x, top + 8, 1.5, 256 - top);
        g.fillRect(cx - 1.5, top, 3, 256 - top);                                               // where the two leaves meet
        g.fillStyle = 'rgba(0,0,0,0.25)'; g.beginPath(); g.arc(cx, top + w / 2, w / 2, Math.PI, 0); g.lineTo(cx + w / 2, top + w / 2 + 9); g.arc(cx, top + w / 2 + 9, w / 2, 0, Math.PI, true); g.fill();   // shade under the arch
        g.fillStyle = '#c9a24a'; g.fillRect(cx + 7, 168, 4, 9);                                // handle
      };
      const barred = (cx) => {                   // ground-floor window behind an iron grille
        g.fillStyle = '#ddd4c4'; g.fillRect(cx - 48, 62, 96, 108);
        g.fillStyle = '#4f6272'; g.fillRect(cx - 38, 72, 76, 88);
        g.fillStyle = 'rgba(0,0,0,0.25)'; g.fillRect(cx - 38, 72, 76, 8);
        g.fillStyle = '#2f2b28'; for (let x = cx - 38 + 11; x < cx + 38; x += 13) g.fillRect(x, 72, 2.5, 88); for (let y = 72 + 20; y < 160; y += 24) g.fillRect(cx - 38, y, 76, 2.5);
        g.fillStyle = '#cfc6b6'; g.fillRect(cx - 54, 170, 108, 9); g.fillStyle = 'rgba(0,0,0,0.13)'; g.fillRect(cx - 52, 179, 104, 5);
      };
      door(128, 96, 70, '#6a4a33'); barred(384); door(640, 150, 58, '#4f5d49'); barred(896);
    }, 256);
    // clay roof tiles: one picture = 1.6 m, eight rows of half-round tiles running down the slope
    const tiles = paint(256, (g, S) => {
      for (let col = 0; col < 8; col++) {
        const x = col * 32, shade = g.createLinearGradient(x, 0, x + 32, 0);
        shade.addColorStop(0, '#8f8780'); shade.addColorStop(0.22, '#d9d2c9'); shade.addColorStop(0.5, '#ffffff'); shade.addColorStop(0.8, '#cfc8bf'); shade.addColorStop(1, '#7d766f');
        g.fillStyle = shade; g.fillRect(x, 0, 32, S);
        for (let row = 0; row < 4; row++) {
          const y = row * 64 + (col % 2 ? 22 : 0);
          g.fillStyle = `rgba(${rnd() < 0.5 ? '70,40,20' : '255,235,200'},${0.05 + rnd() * 0.12})`; g.fillRect(x + 3, y - S, 26, 62); g.fillRect(x + 3, y, 26, 62);   // every tile fired a little differently
          g.fillStyle = 'rgba(40,24,14,0.38)'; g.fillRect(x + 2, y - 3, 28, 3); g.fillRect(x + 2, y - 3 + S, 28, 3);                                                    // the lip of the tile above
        }
      }
      grain(g, S, S, 500, ['rgba(60,35,20,0.10)', 'rgba(255,240,215,0.10)'], 2);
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
    // a footprint pushed outwards by d metres (roof overhang). Sharp corners are cut short so they never spike.
    const grown = (p, out, d) => p.map((q, i) => {
      const n = p.length, a = p[(i + n - 1) % n], c = p[(i + 1) % n];
      const x0 = q[0] - a[0], z0 = q[1] - a[1], x1 = c[0] - q[0], z1 = c[1] - q[1], l0 = Math.hypot(x0, z0) || 1, l1 = Math.hypot(x1, z1) || 1;
      const ax = out * z0 / l0, az = -out * x0 / l0, bx = out * z1 / l1, bz = -out * x1 / l1, k = d / Math.max(0.5, 1 + ax * bx + az * bz);
      return [q[0] + (ax + bx) * k, q[1] + (az + bz) * k];
    });
    const GROUND = 3.6, EAVE = 0.4, APRON = 4, TILE = 1.6;      // street-level storey, roof overhang, paving beside a house, one roof picture (metres)
    const materials = wallMaterials(streetLevel);
    const wallsByFinish = materials.map(() => ({ p: [], n: [], c: [], u: [] }));
    const hi = { p: [], n: [], c: [], u: [] }, rf = { p: [], n: [], c: [], u: [] }, pv = { p: [], n: [], u: [] };
    const col = new THREE.Color(), v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), nn = new THREE.Vector3();
    // one wall panel between heights y0 and y1; shade0/shade1 darken its bottom and top edge
    const panel = (to, a, c, y0, y1, nx, nz, flip, u0, u1, vTop, shade0, shade1, vBottom = 0) => {
      const V = [[a[0], y0, a[1], u0, vBottom, shade0], [c[0], y0, c[1], u1, vBottom, shade0], [c[0], y1, c[1], u1, vTop, shade1], [a[0], y1, a[1], u0, vTop, shade1]];
      for (const i of (flip ? [0, 2, 1, 0, 3, 2] : [0, 1, 2, 0, 2, 3])) { const q = V[i]; to.p.push(q[0], q[1], q[2]); to.n.push(nx, 0, nz); to.u.push(q[3], q[4]); to.c.push(col.r * q[5], col.g * q[5], col.b * q[5]); }
    };
    // one roof triangle, turned so that it faces the sky (or the ground, for the underside of the eaves)
    const roofTri = (a, b, c, ua, ub, uc, sky = true) => {
      v1.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]); v2.set(c[0] - a[0], c[1] - a[1], c[2] - a[2]); nn.crossVectors(v1, v2);
      if ((nn.y >= 0) !== sky) { [b, c] = [c, b]; [ub, uc] = [uc, ub]; nn.negate(); }
      nn.normalize();
      rf.p.push(...a, ...b, ...c); rf.u.push(...ua, ...ub, ...uc);
      for (let i = 0; i < 3; i++) { rf.n.push(nn.x, nn.y, nn.z); rf.c.push(col.r, col.g, col.b); }
    };
    const flat = (q) => [q[0] / TILE, q[2] / TILE];
    for (const b of T.buildings) {
      const p = b.p, n = p.length;
      // One horizontal roof per footprint. Fit the bottom of each bay
      // separately to the paving so a long street can climb underneath it.
      const base = Math.max(...p.map(([x,z]) => ground(x,z)));
      const h = base + b.h;
      let area2 = 0, cx = 0, cz = 0;
      for (let i = 0; i < n; i++) { const a = p[i], c = p[(i + 1) % n]; area2 += a[0] * c[1] - c[0] * a[1]; cx += a[0]; cz += a[1]; }
      cx /= n; cz /= n;
      const out = area2 > 0 ? 1 : -1;                           // which side of each edge is outside
      col.set(PLASTER[b.k % PLASTER.length]); if (b.mark) col.set(0xf6e6c4);
      const lo = wallsByFinish[b.k === 4 || b.k === 3 ? 1 : b.k === 2 ? 2 : 0];
      const g0 = b.h < GROUND + 1.6 ? b.h : GROUND;
      const floors = Math.max(1, Math.round((b.h - g0) / FLOOR));
      for (let i = 0; i < n; i++) {
        const a = p[i], c = p[(i + 1) % n], dx = c[0] - a[0], dz = c[1] - a[1], len = Math.hypot(dx, dz);
        if (len < 0.3) continue;
        const bays = Math.max(1, Math.round(len / BAY)), nx = out * dz / len, nz = -out * dx / len;
        const u0 = Math.floor(rnd() * 4) / 4, w0 = Math.floor(rnd() * 2) / 2;                  // start on a different bay of the picture each time
        if (b.mark !== 'basilica' && b.mark !== 'santamaria') walls.push({
          a, dx, dz, nx, nz, len, bays, h: b.h, base, g0, floors, colour: b.k,
          start: u0*4, upper: w0*2, palace: b.mark === 'palazzo',
        });
        let left = a;
        for (let j = 0; j < bays; j++) {
          const right = [a[0]+dx*(j+1)/bays, a[1]+dz*(j+1)/bays];
          const floor = ground((left[0]+right[0])/2, (left[1]+right[1])/2);
          const u = u0+j/4, v = w0+j/2;
          const extra = Math.max(0, Math.floor((base-floor)/FLOOR));
          const sill = base+g0-extra*FLOOR;
          panel(lo, left, right, floor-.36, floor+g0, nx, nz, out>0, u, u+.25, .956, .77, 1);
          // Repeat the plain band above the arches at masonry scale.
          // One stone course has the same height as two rows of brick.
          const stepHeight = (g0+.36)/(.956*11);
          for (let y = floor+g0; y < sill-.0001; y += stepHeight) {
            const next = Math.min(sill, y+stepHeight);
            const v0 = .956-1/11;
            panel(lo, left, right, y, next, nx, nz, out>0, u, u+.25,
              v0+(next-y)/stepHeight/11, 1, 1, v0);
          }
          if (extra) panel(hi, left, right, sill, base+g0, nx, nz, out>0, v, v+.5, extra, 1, 1);
          left = right;
        }
        if (b.h > g0) panel(hi, a, c, base+g0, h, nx, nz, out>0, w0, w0+bays/2, floors, 1, 1);
        // paving beside the wall and around its corner, so houses stand on stone, not on grass
        const A = [a[0], a[1]], B = [c[0], c[1]], C = [c[0] + nx * APRON, c[1] + nz * APRON], D = [a[0] + nx * APRON, a[1] + nz * APRON];
        const S = [[a[0] - APRON, a[1] - APRON], [a[0] + APRON, a[1] - APRON], [a[0] + APRON, a[1] + APRON], [a[0] - APRON, a[1] + APRON]];
        for (const t of [[A, B, C], [A, C, D], [S[0], S[1], S[2]], [S[0], S[2], S[3]]]) {
          const faceUp = (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) - (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) >= 0;
          for (const q of (faceUp ? t : [t[0], t[2], t[1]])) { pv.p.push(q[0], -0.03, q[1]); pv.n.push(0, 1, 0); pv.u.push(q[0] / 3, q[1] / 3); }
        }
      }
      if (b.mark) markEdges[b.mark] = frontEdge(b);
      // roof: tiled slopes from the eaves up to a smaller copy of the footprint, then a flat cap; boards under the overhang
      const rise = Math.min(3.2, Math.max(1.2, Math.sqrt(Math.abs(area2) / 2) * 0.16)), inner = p.map((q) => [cx + (q[0] - cx) * 0.32, cz + (q[1] - cz) * 0.32]);
      const eave = grown(p, out, EAVE);
      for (let i = 0; i < n; i++) {
        const j = (i + 1) % n, A = [eave[i][0], h, eave[i][1]], B = [eave[j][0], h, eave[j][1]], C = [inner[j][0], h + rise, inner[j][1]], D = [inner[i][0], h + rise, inner[i][1]];
        let ex = B[0] - A[0], ez = B[2] - A[2]; const el = Math.hypot(ex, ez);
        if (el < 0.05) continue;
        ex /= el; ez /= el;
        const uvOf = (q) => { const x = q[0] - A[0], y = q[1] - A[1], z = q[2] - A[2], along = x * ex + z * ez; return [along / TILE, Math.sqrt(Math.max(0, x * x + y * y + z * z - along * along)) / TILE]; };
        col.set(ROOF[b.k % ROOF.length]);
        roofTri(A, B, C, uvOf(A), uvOf(B), uvOf(C)); roofTri(A, C, D, uvOf(A), uvOf(C), uvOf(D));
        const P0 = [p[i][0], h, p[i][1]], P1 = [p[j][0], h, p[j][1]];
        col.set(0x6e5846);
        roofTri(P0, P1, B, flat(P0), flat(P1), flat(B), false); roofTri(P0, B, A, flat(P0), flat(B), flat(A), false);
      }
      col.set(ROOF[b.k % ROOF.length]);
      const contour = inner.map((q) => new THREE.Vector2(q[0], q[1]));
      for (const f of THREE.ShapeUtils.triangulateShape(contour, [])) {
        const A = [inner[f[0]][0], h + rise, inner[f[0]][1]], B = [inner[f[1]][0], h + rise, inner[f[1]][1]], C = [inner[f[2]][0], h + rise, inner[f[2]][1]];
        roofTri(A, B, C, flat(A), flat(B), flat(C));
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
    const mesh = (d, mat, casts = true) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(d.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(d.n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(d.u, 2));
      if (d.c) g.setAttribute('color', new THREE.Float32BufferAttribute(d.c, 3));
      if (d === pv) surface.add(drape(g), -.03);
      const m = lay(new THREE.Mesh(g, mat));
      m.castShadow = casts;
      blocks.track(m);
    };
    mesh(pv, lit(cobble), false);
    blocks.track(wallShade(scene, walls));
    materials.forEach((material, i) => mesh(wallsByFinish[i], lit({ ...material, vertexColors: true })));
    mesh(hi, lit({ map: facade, vertexColors: true }));
    mesh(rf, lit({ map: tiles, vertexColors: true }));
  }

  // ---- fronts redrawn from real photos, hung on the real wall that faces the route ----------------
  const spots = { duomo: entrance };                            // where each named place is, for markers
  for (const key of Object.keys(T.places)) { const e = markEdges[key]; spots[key] = e ? { x: e.mx + e.nx * 0.5, z: e.mz + e.nz * 0.5, y: Math.min(9, e.h + 1) } : { x: T.places[key][0], z: T.places[key][1], y: 8 }; }
  if (spots.basilica) spots.basilica.y = 5.85;
  function loadDrawing(f) {
    const e = markEdges[f.place]; if (!e) return;
    tex(f.img).then((t) => {
      const w = Math.min(f.width, Math.max(f.min || 8, e.len * 1.05)), h = w * t.image.height / t.image.width;
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: t, alphaTest: 0.5, alphaToCoverage: true }));
      m.position.set(e.mx + e.nx * 0.35, ground(e.mx,e.mz) + h / 2, e.mz + e.nz * 0.35); m.rotation.y = Math.atan2(e.nx, e.nz);
      scene.add(m); spots[f.place].y = Math.min(h * 0.55, 9);
    }).catch(() => {});
  }
  const fallback = [];
  for (const q of props) {                     // things that stand on the route side (bonfire, the prize), drawn from real photos
    const p = at(q.at < 0 ? LENGTH + q.at : q.at), mat = new THREE.SpriteMaterial({ transparent: true, alphaTest: 0.1 });
    const s = new THREE.Sprite(mat); s.center.set(0.5, 0); s.visible = false;
    s.position.set(p.x + Math.cos(p.yaw) * q.side, 0, p.z - Math.sin(p.yaw) * q.side);
    s.position.y = ground(s.position.x, s.position.z);
    spots[q.id] = { x: s.position.x, z: s.position.z, y: q.height + 0.6 };
    const show = () => tex(q.img).then((t) => { mat.map = t; mat.needsUpdate = true; s.scale.set(q.height * t.image.width / t.image.height, q.height, 1); s.visible = true; }).catch(() => {});
    scene.add(s);
    if (q.id === 'bonfire') fallback.push(show);
    else show();
  }

  // ---- which points are inside a building (so the camera can stay out of walls) -----------------
  const { indoors, reach } = streetClearance([...T.buildings, { p: portico }, { p: palaceWalls }]);

  const track = tracking(R, step, reach);
  const members = arrangeFestival({ at, indoors, length: LENGTH, streets: T.streets, line: R, spots,
    palace: nearestOnRoute(spots.palazzo.x, spots.palazzo.z) });
  let updateCrowds;
  const crowd = welcomeCrowds(scene, members)
    .then(update => { updateCrowds = update; })
    .catch(error => console.warn('Using the quiet street.', error));

  spots.palazzo = palaceDoor;
  const updatePalace = palace(scene);
  const updateDuomo = cathedral(scene);
  const updateSanctuary = sanctuary(scene, markEdges.santamaria, spots.santamaria);
  let updatePiazza;
  const piazza = dressTown({ scene, spots, markEdges, town: T, squares, route: { at, indoors, length: LENGTH, members, walls, pavingAt: surface.at } })
    .then((update) => { updatePiazza = update; })
    .catch((error) => {
      console.warn('Using illustrations for the square.', error);
      fronts.forEach(loadDrawing);
      fallback.forEach((show) => show());
    });

  const updateSky = horizon(scene, sun, fill, SUN);
  let soar;
  circling(scene, spots).then(update => { soar = update; })
    .catch(error => console.warn('Using the sky without swifts.', error));
  const celebrate = celebration(scene, at(LENGTH));

  // ---- the person -------------------------------------------------------------------------------
  const { person, ready, setTint, animate, plant } = createGuide(scene);

  const flutter = bannerAt && flyColours(scene, {
    at, length: LENGTH, edge: markEdges.basilica, bannerAt, indoors,
  });

  // ---- state and one step of time ---------------------------------------------------------------
  const st = { s: 0, back: 7, target: null, yaw: at(0).yaw, pan: 0, bearing: 0, input: { x: 0, y: 0, run: false }, auto: null, ox: 0, oy: 0, cox: 0, coy: 0, snap: true, vw: 1, vh: 1 };
  let dockHeight = 0, direction = 0;
  const camPos = new THREE.Vector3(), camAt = new THREE.Vector3();
  let height = 0, focus = 0;
  const diff = (a, b) => { let d = (a - b) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; return d; };

  function update(dt) {
    const reducedMotion = isPaused();
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (w !== st.vw || h !== st.vh) { st.vw = w; st.vh = h; camera.aspect = w / h; camera.updateProjectionMatrix(); }
    let speed = 0;
    const iy = st.input.y;
    if (Math.abs(iy) > 0.12) {
      st.auto && st.auto.done(false); st.auto = null;
      speed = (st.input.run ? RUN : WALK) * Math.sign(iy);
    } else if (st.auto) {
      const d = st.auto.s - st.s;
      if (reducedMotion) st.snap = true;
      if (!reducedMotion && Math.abs(d) > .3) {
        const view = track(st.s);
        // Turn away from the previous landmark at a walk before picking up speed.
        const turn = Math.abs(diff(view.yaw, st.bearing));
        const pace = THREE.MathUtils.lerp(view.speed, WALK, THREE.MathUtils.smoothstep(turn, .04, .75));
        // Stay on foot between neighbours. Give the glider a running start
        // and ease back onto the road before the last steps of a longer ride.
        st.auto.pace = Math.min(st.auto.pace + 15*dt, st.auto.limit, pace, 3 + Math.abs(d)*1.2);
        speed = Math.sign(d) * Math.min(st.auto.pace, Math.abs(d) / Math.max(dt, .001));
      } else {
        const trip = st.auto;
        st.auto = null;
        st.s = trip.s;
        trip.done(true);
      }
    }
    // Keep the new heading even while pivoting on the spot. A change of
    // direction should turn the guide before the next run-up starts.
    const forward = speed < 0 ? Math.PI : 0;
    const driving = speed < 0 ? st.s > 0 : speed > 0 && st.s < LENGTH;
    const request = driving ? Math.sign(speed) : 0;
    if (request && request !== direction && !st.snap && !reducedMotion) {
      // Once aligned, keep travelling through the sharpest bends.
      const error = Math.abs(diff(at(st.s).yaw + forward, st.yaw));
      speed *= 1 - THREE.MathUtils.smoothstep(error, .92, 1.94);
      if (st.auto) st.auto.pace = Math.abs(speed);
      direction = error <= .92 ? request : 0;
    } else direction = request;
    if (speed) st.s = Math.max(0, Math.min(LENGTH, st.s + speed * dt));
    const moving = speed !== 0 && st.s > 0 && st.s < LENGTH;
    const p = at(st.s);
    if (driving || st.snap) {
      // In flight, sight along the next quarter second of the path so
      // banking starts just before the bend and eases out with the road.
      let heading = p.yaw + forward;
      if (Math.abs(speed) > TAKEOFF) {
        const ahead = at(st.s + speed*.25);
        heading = Math.atan2(ahead.x-p.x, ahead.z-p.z);
      }
      const delta = diff(heading, st.yaw);
      st.yaw += st.snap || reducedMotion ? delta :
        THREE.MathUtils.clamp(delta * (1 - Math.exp(-dt * 9)), -dt*4.8, dt*4.8);
    }
    const turn = st.snap || !dt ? 0 : diff(st.yaw, person.rotation.y) / dt;
    const spread = animate(moving ? speed : 0, dt, reducedMotion, turn, st.snap);
    const elevation = ground(p.x,p.z);
    person.position.set(p.x, elevation+ROUTE_HEIGHT, p.z);
    person.rotation.y = st.yaw;
    plant(elevation);

    // camera: behind the direction of travel; ← → look around and it swings back when released
    if (moving || Math.abs(st.input.x) > 0.12) st.target = null;                 // walking or looking around releases the view
    const portrait = w/h < .85;
    const a = st.snap || reducedMotion ? 1 : 1 - Math.exp(-dt * 5);
    const input = Math.abs(st.input.x) > .12 ? -st.input.x : 0;
    const pan = input - st.pan;
    st.pan += st.snap || reducedMotion ? pan : THREE.MathUtils.clamp(pan*a, -dt*1.52, dt*1.52);
    const view = track(st.s, st.pan, portrait ? 9.6 : 7.65);
    // Leave room for the bell tower above and the street controls below.
    const arrival = st.target && (st.s < 1 || st.target.x === spots.santamaria.x);
    const duomo = st.target === towers;
    const courtyard = st.target === palaceDoor;
    // Start with the pediment and bell tower clear of the controls, then
    // ease back to the walking lens as the guide turns into the street.
    const opening = arrival && st.s < 1;
    const narrow = 1 - THREE.MathUtils.smoothstep(w/h, .47, .83);
    const short = 1 - THREE.MathUtils.smoothstep(h, 375, 530);
    const lens = courtyard ? 60 + 10*narrow : opening ? 60 + 11*narrow + 4*short : 57;
    const far = courtyard ? 12.95 : duomo ? 12.75 : arrival ? 10 : (portrait ? 9.6 : 7.65);
    const facing = st.target ? Math.atan2(st.target.x-p.x, st.target.z-p.z) : view.yaw;
    const length = st.target ? reach(p.x,p.z,facing,far) : view.back;
    const pose = st.snap || reducedMotion ? { yaw: facing, back: length }
      : orbit(st, diff(facing, st.bearing), length, dt, speed, at, reach);
    const yaw = st.bearing = pose.yaw;
    const back = st.back = reach(p.x, p.z, yaw, pose.back);
    // Clear the guide's hat so all three performers are visible at the finish.
    const arrivalLift = THREE.MathUtils.smoothstep(st.s, LENGTH - 6, LENGTH);
    const wide = courtyard ? 3.03 : duomo ? 2.15 : arrival ? 3.08 : portrait ? 5.2 : 4.2;
    const up = THREE.MathUtils.lerp(wide + (far - back)*.36 + arrivalLift, 3.19, Math.abs(st.pan));
    const lead = 3 * (back / far);
    const aim = courtyard ? 4.01 : opening ? 3.38 + .13*narrow - .15*short : duomo ? 4.35 : arrival ? 3.05 : 1.8;
    // Orbit a single anchor on the walker. Smoothing two world positions
    // independently lets a fast-moving subject outrun the camera at a bend.
    const dx = Math.sin(yaw), dz = Math.cos(yaw);
    camAt.set(p.x + dx*lead, 0, p.z + dz*lead);
    camPos.set(p.x - dx*back, 0, p.z - dz*back);
    height += (up + .58*(ground(camPos.x,camPos.z)-elevation) - height) * a;
    focus += (aim + .45*(ground(camAt.x,camAt.z)-elevation) - focus) * a;
    camPos.y = elevation + height;
    camAt.y = elevation + focus;
    st.snap = false;
    camera.fov += (lens - camera.fov) * a;
    st.cox += (st.ox - st.cox) * a; st.coy += (st.oy - st.coy) * a;
    camera.position.copy(camPos); camera.lookAt(camAt);
    camera.setViewOffset(w, h, st.cox * w, st.coy * h, w, h);
    // Keep both boots above the controls even with a long label, safe-area
    // inset or deep change of grade. Project the stable ground anchor so
    // the camera doesn't bounce in time with the walk cycle.
    if (dockHeight && !st.oy && !st.ox) {
      camera.updateMatrixWorld();
      v.copy(person.position);
      if (spread) {
        // Allow for a near wing even on a short, wide phone. Use a
        // stable envelope so the lens does not bob with the paper.
        v.x -= dx * 1.07 * spread;
        v.z -= dz * 1.07 * spread;
        v.y += .14 * spread;
      }
      const bottom = (1 - v.project(camera).y) * .5 * h;
      const hidden = bottom + dockHeight + 10 - h;
      if (hidden > 0) camera.setViewOffset(w, h, st.cox * w, st.coy * h + hidden, w, h);
    }
    // Let visitors keep walking while ambient motion is paused.
    const elapsed = reducedMotion ? 0 : dt;
    const distance = spots.bonfire ? Math.hypot(spots.bonfire.x - p.x, spots.bonfire.z - p.z) : Infinity;
    ambience('town', .77 * (1 - THREE.MathUtils.smoothstep(distance, 4, 17)));
    const sunset = updateSky(elapsed, p, st.s / LENGTH);
    soar?.(elapsed, camera);
    aimSun(p.x + Math.sin(yaw) * SH_HALF * 0.45, p.z + Math.cos(yaw) * SH_HALF * 0.45, sunset);       // most of the shadow box lies ahead, where the view is
    updatePiazza?.(elapsed, st.s, p, camera, sunset);
    updateCrowds?.(elapsed, p, camPos);
    celebrate(elapsed, LENGTH - st.s);
    updatePalace(elapsed, p);
    updateDuomo(elapsed, p);
    updateSanctuary(elapsed, p);
    if (elapsed) flutter?.(elapsed);
    blocks.draw(camera, sun);
    renderer.render(scene, camera);
  }

  const v = new THREE.Vector3();
  return {
    ready: Promise.all([ready, piazza, crowd]), update, length: LENGTH, streets: T.streets, credit: T.credit, spots,
    get s() { return st.s; },
    where() { let i = T.streets.findIndex((x) => st.s <= x.to); if (i < 0) i = T.streets.length - 1; return { name: T.streets[i].name, index: i, count: T.streets.length }; },
    /** distance along the route of the point nearest to a named place */
    along(key) { const q = spots[key]; return q ? nearestOnRoute(q.x, q.z) : 0; },
    place(s) { st.s = s; st.auto = null; st.snap = true; },
    stop() {
      st.input.x = st.input.y = 0;
      st.input.run = false;
      st.auto?.done(false);
      st.auto = null;
    },
    setInput(x, y, run = false) { st.input.x = x; st.input.y = y; st.input.run = run; },
    walkTo(s) {
      st.auto?.done(false);
      const limit = Math.abs(s-st.s) < 16 ? RUN : Infinity;
      return new Promise((done) => { st.auto = { s, done, limit, pace: 0 }; });
    },
    setTint,
    setDock(height) { dockHeight = height; },
    setOffset(ox, oy) { st.ox = ox; st.oy = oy; },
    /** turn the view toward a point (a building front, the bonfire) until the visitor walks on */
    lookAt(x, z) {
      if (x == null) st.target = null;
      else if (x === entrance.x && z === entrance.z) st.target = towers;
      else if (x === palaceDoor.x && z === palaceDoor.z) st.target = palaceDoor;
      else st.target = { x, z };
    },
    project(x, y, z) { v.set(x, ground(x,z)+y, z).project(camera); return { x: (v.x * 0.5 + 0.5) * st.vw, y: (-v.y * 0.5 + 0.5) * st.vh, visible: v.z < 1 && Math.abs(v.x) < 1.02 && Math.abs(v.y) < 1.02 }; },
    map(stops) { return townMap(T, R, at(st.s), stops.map(at)); },
    pointAt: at,
  };
}
