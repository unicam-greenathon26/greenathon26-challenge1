// The scroll world: six illustrated islands in one 3D space and a camera that
// flies between them. Scroll position drives the camera; nothing here is video.
import * as THREE from '../vendor/three.module.min.js';

const ISLAND_W = 10;
const ISLAND_H = (ISLAND_W * 2) / 3;
const RELIEF = 1.5;            // how far the depth map pushes the artwork toward the camera
const FOV = 34;
const DIVE = 1.0, HOLD = 0.9, HOP = 1.15;   // scroll length of each phase, in viewport heights

const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const easeSoft = (t) => t * t * (3 - 2 * t);
const clamp01 = (t) => Math.min(1, Math.max(0, t));

export function createWorld(canvas, scenes, { reducedMotion = false, small = false } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, small ? 2 : 1.5));
  renderer.setClearColor(0x000000, 0);
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0xdfeaf2, 30, 110);
  const camera = new THREE.PerspectiveCamera(FOV, 1, 0.1, 400);

  const N = scenes.length;
  const centres = scenes.map((_, i) => new THREE.Vector3((i % 2 === 0 ? 1 : -1) * 6, i * 7.5, -i * 15));
  const side = (i) => (i % 2 === 0 ? 1 : -1);   // which side of the screen the island sits on

  // ---- islands -----------------------------------------------------------
  const loader = new THREE.TextureLoader();
  const maxAniso = renderer.capabilities.getMaxAnisotropy();
  const prepTex = (t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = maxAniso; return t; };
  const loadTexOnMain = (url) => new Promise((res, rej) => loader.load(url, (t) => res(prepTex(t)), undefined, rej));
  // Pictures are decoded off the main thread (a 2880 px scene costs a few hundred ms to decode, which froze the flight),
  // then sent to the graphics card in an idle moment, before the island starts using them.
  // A decoded bitmap cannot be flipped at upload, so it is flipped while decoding instead.
  const bitmaps = typeof createImageBitmap === 'function'
    ? new THREE.ImageBitmapLoader().setOptions({ imageOrientation: 'flipY', premultiplyAlpha: 'none' }) : null;
  const whenIdle = (fn) => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 400 }) : setTimeout(fn, 0));
  const loadTex = (url) => {
    if (!bitmaps) return loadTexOnMain(url);
    return new Promise((res, rej) => bitmaps.load(url, res, undefined, rej)).then((bmp) => {
      const t = prepTex(new THREE.Texture(bmp));
      t.flipY = false; t.needsUpdate = true;
      return new Promise((res) => whenIdle(() => { try { renderer.initTexture(t); } catch { /* uploaded on first use instead */ } res(t); }));
    }, () => loadTexOnMain(url));
  };
  const loadImage = (url) => new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = rej; im.src = url; });

  const islands = scenes.map((s, i) => {
    const geo = new THREE.PlaneGeometry(ISLAND_W, ISLAND_H, small ? 150 : 210, small ? 100 : 140);
    const mat = new THREE.MeshBasicMaterial({ alphaTest: 0.5, alphaToCoverage: true, transparent: false, opacity: 1 });
    mat.visible = false;
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.copy(centres[i]);
    scene.add(mesh);
    return { mesh, geo, mat, hi: false, hiRequested: false, scene: s, sample: null };
  });

  const loadIsland = (i) => loadInto(islands[i]);
  async function loadInto(it) {
    const [tex, dimg] = await Promise.all([loadTex(it.scene.small), loadImage(it.scene.depth)]);
    const c = document.createElement('canvas');
    c.width = dimg.naturalWidth; c.height = dimg.naturalHeight;
    const ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(dimg, 0, 0);
    const px = ctx.getImageData(0, 0, c.width, c.height).data;
    const sample = (u, v) => {
      const x = clamp01(u) * (c.width - 1), y = clamp01(1 - v) * (c.height - 1);
      const x0 = Math.floor(x), y0 = Math.floor(y), x1 = Math.min(c.width - 1, x0 + 1), y1 = Math.min(c.height - 1, y0 + 1);
      const fx = x - x0, fy = y - y0;
      const p = (xx, yy) => px[(yy * c.width + xx) * 4] / 255;
      return (p(x0, y0) * (1 - fx) + p(x1, y0) * fx) * (1 - fy) + (p(x0, y1) * (1 - fx) + p(x1, y1) * fx) * fy;
    };
    const pos = it.geo.attributes.position, uv = it.geo.attributes.uv;
    for (let k = 0; k < pos.count; k++) pos.setZ(k, (sample(uv.getX(k), uv.getY(k)) - 0.4) * RELIEF);
    pos.needsUpdate = true;
    it.geo.computeBoundingSphere();
    it.sample = sample;
    const old = it.mat.map;
    it.mat.map = tex; if (!old) it.mat.needsUpdate = true; it.mat.visible = true;
    old && old !== tex && old.dispose();
  }
  const upgrade = (i) => upgradeIt(islands[i]);
  function upgradeIt(it) {
    if (!it || it.hiRequested || small || !it.scene || !it.scene.large) return;
    it.hiRequested = true;
    const want = it.scene;
    loadTex(want.large).then((t) => {
      if (it.scene !== want) return t.dispose();          // the room changed while this was loading
      const old = it.mat.map; it.mat.map = t; old && old.dispose(); it.hi = true;
    }).catch(() => {});
  }
  const ready = loadIsland(0).then(() => { for (let i = 1; i < N; i++) loadIsland(i).catch(() => {}); });

  // ---- route beads between islands ----------------------------------------
  let routeCurve = null;
  {
    const pts = [];
    centres.forEach((c, i) => {
      pts.push(c.clone().add(new THREE.Vector3(0, -1.9, -0.6)));
      if (i < N - 1) {
        const mid = c.clone().lerp(centres[i + 1], 0.5).add(new THREE.Vector3(0, -3.2, 0));
        pts.push(mid);
      }
    });
    const curve = routeCurve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.5);
    const count = (N - 1) * 34;
    const beads = new THREE.InstancedMesh(new THREE.SphereGeometry(0.075, 10, 8), new THREE.MeshBasicMaterial({ color: 0xffffff }), count);
    const m = new THREE.Matrix4();
    for (let k = 0; k < count; k++) { const p = curve.getPointAt(k / (count - 1)); m.makeTranslation(p.x, p.y, p.z); beads.setMatrixAt(k, m); }
    scene.add(beads);
  }

  // ---- clouds ---------------------------------------------------------------
  const clouds = [];
  {
    const c = document.createElement('canvas'); c.width = c.height = 256;
    const g = c.getContext('2d');
    const blob = (x, y, r, a) => { const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, `rgba(255,255,255,${a})`); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 256); };
    blob(128, 140, 110, 0.9); blob(84, 150, 70, 0.7); blob(176, 150, 76, 0.7); blob(128, 110, 70, 0.6);
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
    let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const total = small ? 16 : 30;
    for (let k = 0; k < total; k++) {
      const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, opacity: 0.35 + rnd() * 0.45, depthWrite: false, fog: true });
      const sp = new THREE.Sprite(mat);
      const t = rnd() * (N - 1);
      const i = Math.floor(t), f = t - i;
      const base = centres[i].clone().lerp(centres[Math.min(N - 1, i + 1)], f);
      sp.position.set(base.x + (rnd() - 0.5) * 60, base.y + (rnd() - 0.5) * 22 - 3, base.z - 7 - rnd() * 30);
      const sc = 9 + rnd() * 14;
      sp.scale.set(sc * 1.7, sc, 1);
      sp.userData.drift = (rnd() - 0.5) * 0.25; sp.userData.x0 = sp.position.x;
      scene.add(sp); clouds.push(sp);
    }
  }

  // ---- camera path ----------------------------------------------------------
  let aspect = 1, vw = 1, vh = 1, portrait = false;
  const poses = [];             // per island: wide / close / closeEnd, each {p, t, ox, oy}
  const tanHalf = Math.tan((FOV * Math.PI) / 360);
  const fit = (w, h) => Math.max(h / (2 * tanHalf), w / (2 * tanHalf * aspect));
  const dir = (yaw, pitch) => new THREE.Vector3(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));

  function buildPoses() {
    poses.length = 0;
    for (let i = 0; i < N; i++) {
      const s = side(i), c = centres[i], f = scenes[i].focus || [0.5, 0.5];
      const zoom = scenes[i].zoom || 1;
      const local = new THREE.Vector3((f[0] - 0.5) * ISLAND_W, (0.5 - f[1]) * ISLAND_H, RELIEF * 0.25);
      const tWide = c.clone().add(new THREE.Vector3(0, 0.1, 0));
      const tClose = c.clone().add(local);
      // the copy card covers one side (desktop) or the bottom (phones): slide the picture away from it
      const ox = portrait ? 0 : -s * 0.19, oy = portrait ? 0.17 : 0;
      const dWide = portrait ? fit(ISLAND_W * 1.04, ISLAND_H * 1.9) : fit(ISLAND_W * 1.62, ISLAND_H * 1.18);
      const dClose = (portrait ? fit(ISLAND_W * 0.62, ISLAND_H * 1.1) : fit(ISLAND_W * 0.86, ISLAND_H * 0.60)) / zoom;
      poses.push({
        wide: { p: tWide.clone().add(dir(s * 0.2, 0.2).multiplyScalar(dWide)), t: tWide, ox, oy },
        close: { p: tClose.clone().add(dir(-s * 0.13, 0.1).multiplyScalar(dClose)), t: tClose, ox, oy },
        closeEnd: { p: tClose.clone().add(dir(-s * 0.24, 0.06).multiplyScalar(dClose * 0.9)), t: tClose, ox, oy },
      });
    }
  }

  // timeline, in viewport heights of scroll
  const marks = [];
  { let u = 0; for (let i = 0; i < N; i++) { const m = { dive: u, hold: u + DIVE, hop: u + DIVE + HOLD }; u = m.hop + (i < N - 1 ? HOP : 0); m.end = u; marks.push(m); } }
  const length = marks[N - 1].hop;
  const stops = marks.map((m) => m.hold + HOLD * 0.3);

  const cur = { p: new THREE.Vector3(), t: new THREE.Vector3(), ox: 0, oy: 0 };
  const tmpA = new THREE.Vector3(), tmpB = new THREE.Vector3(), tmpC = new THREE.Vector3();
  const lerpPose = (a, b, k) => { cur.p.lerpVectors(a.p, b.p, k); cur.t.lerpVectors(a.t, b.t, k); cur.ox = a.ox + (b.ox - a.ox) * k; cur.oy = a.oy + (b.oy - a.oy) * k; };

  function poseAt(u) {
    u = Math.min(length, Math.max(0, u));
    let i = 0; while (i < N - 1 && u >= marks[i].end) i++;
    const m = marks[i], P = poses[i];
    if (u < m.hold) return lerpPose(P.wide, P.close, ease((u - m.dive) / DIVE)), i;
    if (u < m.hop || i === N - 1) return lerpPose(P.close, P.closeEnd, easeSoft(clamp01((u - m.hold) / HOLD))), i;
    // hop: pull up and back, glide across, arrive above the next island
    const k = ease((u - m.hop) / HOP), a = P.closeEnd, b = poses[i + 1].wide;
    const lift = portrait ? 6 : 9;
    tmpC.lerpVectors(a.p, b.p, 0.5).add(tmpA.set(0, 2.2, lift));
    const k1 = 1 - k;
    cur.p.set(0, 0, 0).addScaledVector(a.p, k1 * k1).addScaledVector(tmpC, 2 * k1 * k).addScaledVector(b.p, k * k);
    cur.t.lerpVectors(a.t, b.t, easeSoft(k));
    cur.ox = a.ox + (b.ox - a.ox) * k; cur.oy = a.oy + (b.oy - a.oy) * k;
    return i;
  }

  // ---- explore mode: an avatar that hops between marked spots and into rooms ----------
  const room = (() => {
    const geo = new THREE.PlaneGeometry(ISLAND_W, ISLAND_H, small ? 150 : 210, small ? 100 : 140);
    const mat = new THREE.MeshBasicMaterial({ alphaTest: 0.5, alphaToCoverage: true });
    mat.visible = false;
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(0, -220, 0);            // far from the islands, so nothing else is in view
    mesh.visible = false;
    scene.add(mesh);
    return { mesh, geo, mat, hi: false, hiRequested: false, scene: null, sample: null };
  })();
  const avatarMat = new THREE.SpriteMaterial({ transparent: true, depthTest: false, depthWrite: false, fog: false });
  const avatar = new THREE.Sprite(avatarMat);
  avatar.center.set(0.5, 0.03);               // anchored at the feet
  avatar.renderOrder = 10;
  avatar.visible = false;
  scene.add(avatar);

  const ex = { on: false, host: null, uv: [0.5, 0.5], seg: null, zoom: 1, ox: 0, oy: 0, cox: 0, coy: 0, wide: 0, aspect: 0.45, size: 1,
    inRoom: false, back: null, snap: true, camP: new THREE.Vector3(), camT: new THREE.Vector3(), pos: new THREE.Vector3() };
  const desP = new THREE.Vector3(), desT = new THREE.Vector3();

  /** World position of a point on an island picture. uv = [across, down], both 0..1. */
  function hostPoint(it, uv, out) {
    const z = it.sample ? (it.sample(uv[0], 1 - uv[1]) - 0.4) * RELIEF : 0;
    return out.set((uv[0] - 0.5) * ISLAND_W, (0.5 - uv[1]) * ISLAND_H, z + 0.1).add(it.mesh.position);
  }

  function stepExplore(dt) {
    let bounce = 0;
    const s = ex.seg;
    if (s) {
      s.t = Math.min(1, s.t + dt / s.dur);
      const k = easeSoft(s.t);
      if (s.type === 'walk') {
        ex.uv = [s.a[0] + (s.b[0] - s.a[0]) * k, s.a[1] + (s.b[1] - s.a[1]) * k];
        hostPoint(ex.host, ex.uv, ex.pos);
        bounce = Math.abs(Math.sin(s.t * Math.PI * s.hops)) * 0.2;
      } else {                                  // flying along the bead route to another island
        hostPoint(s.hostTo, s.uvTo, tmpB);
        const k1 = 1 - k;
        ex.pos.set(0, 0, 0).addScaledVector(s.A, k1 * k1).addScaledVector(s.C, 2 * k1 * k).addScaledVector(tmpB, k * k);
        ex.wide = Math.sin(Math.PI * s.t);
        ex.uv = [s.uvFrom[0] + (s.uvTo[0] - s.uvFrom[0]) * k, s.uvFrom[1] + (s.uvTo[1] - s.uvFrom[1]) * k];
        if (s.t > 0.5) ex.host = s.hostTo;
      }
      if (s.t >= 1) { ex.seg = null; ex.wide = 0; if (s.type === 'fly') { ex.host = s.hostTo; ex.uv = s.uvTo.slice(); } s.resolve(); }
    } else {
      hostPoint(ex.host, ex.uv, ex.pos);
      bounce = reducedMotion ? 0 : Math.abs(Math.sin(time * 2.4)) * 0.035;
    }
    avatar.position.copy(ex.pos); avatar.position.y += bounce;
    const h = ex.size * (ex.inRoom ? 1.55 : 1.0) * (0.8 + 0.45 * ex.uv[1]);   // nearer the front of the picture = bigger
    avatar.scale.set(h * ex.aspect, h, 1);

    // camera: frames the room, or follows the avatar across an island
    let d;
    if (ex.inRoom) {
      desT.copy(room.mesh.position).add(tmpA.set(0, -0.1, 0.4));
      d = portrait ? fit(ISLAND_W * 0.7, ISLAND_H * 1.5) : fit(ISLAND_W * 1.5, ISLAND_H * 1.08);
    } else {
      desT.copy(ex.pos).add(tmpA.set(0, 0.55 / ex.zoom, 0));
      d = (portrait ? fit(ISLAND_W * 0.72, ISLAND_H * 1.25) : fit(ISLAND_W * 1.02, ISLAND_H * 0.8)) / ex.zoom * (1 + 0.9 * ex.wide);
    }
    desP.copy(desT).add(dir(0, 0.15).multiplyScalar(d));
    const a = ex.snap || reducedMotion ? 1 : 1 - Math.exp(-dt * 3.6);
    ex.snap = false;
    ex.camP.lerp(desP, a); ex.camT.lerp(desT, a);
    ex.cox += (ex.ox - ex.cox) * a; ex.coy += (ex.oy - ex.coy) * a;
    cur.p.copy(ex.camP); cur.t.copy(ex.camT); cur.ox = ex.cox; cur.oy = ex.coy;
    const idx = islands.indexOf(ex.inRoom ? ex.back.host : ex.host);
    return idx < 0 ? 0 : idx;
  }

  const projected = new THREE.Vector3();
  const explore = {
    get active() { return ex.on; },
    get island() { return Math.max(0, islands.indexOf(ex.inRoom ? ex.back.host : ex.host)); },
    get inRoom() { return ex.inRoom; },
    get moving() { return !!ex.seg; },
    start(k, uv) {
      ex.on = true; ex.host = islands[k]; ex.uv = uv.slice(); ex.seg = null; ex.inRoom = false; ex.zoom = 1; ex.wide = 0;
      ex.camP.copy(camera.position); ex.camT.copy(cur.t); ex.cox = cur.ox; ex.coy = cur.oy; ex.snap = false;
      avatar.visible = !!avatarMat.map;
    },
    stop() { ex.on = false; ex.seg && ex.seg.resolve(); ex.seg = null; ex.inRoom = false; avatar.visible = false; room.mesh.visible = false; },
    setAvatar(url) {
      return loadTex(url).then((t) => {
        const old = avatarMat.map; avatarMat.map = t; avatarMat.needsUpdate = true; old && old.dispose();
        ex.aspect = t.image.width / t.image.height; avatar.visible = ex.on;
      });
    },
    /** Move to a spot. Same island: hop there. Another island: fly along the route. */
    moveTo(k, uv) {
      if (ex.seg) { ex.seg.resolve(); ex.seg = null; }
      if (ex.inRoom) return Promise.resolve();
      const hostTo = islands[k];
      return new Promise((resolve) => {
        if (reducedMotion) { ex.host = hostTo; ex.uv = uv.slice(); ex.snap = true; return resolve(); }
        if (hostTo === ex.host) {
          const dist = Math.hypot((uv[0] - ex.uv[0]) * ISLAND_W, (uv[1] - ex.uv[1]) * ISLAND_H);
          const dur = Math.min(1.7, Math.max(0.35, dist * 0.36));
          ex.seg = { type: 'walk', a: ex.uv.slice(), b: uv.slice(), t: 0, dur, hops: Math.max(1, Math.round(dur / 0.28)), resolve };
        } else {
          const from = islands.indexOf(ex.host), gap = Math.abs(from - k);
          const C = routeCurve.getPoint((Math.min(from, k) + gap / 2) / (N - 1)).clone().add(new THREE.Vector3(0, 1.2 + gap, 4 + 3 * gap));
          ex.seg = { type: 'fly', A: ex.pos.clone(), C, hostTo, uvFrom: ex.uv.slice(), uvTo: uv.slice(), t: 0, dur: 1.9 + 0.45 * gap, resolve };
        }
      });
    },
    /** Zoom toward the avatar's spot and slide the picture away from an open panel. */
    look(zoom = 1, ox = 0, oy = 0) { ex.zoom = zoom; ex.ox = ox; ex.oy = oy; },
    /** How tall the avatar stands on the current picture (islands are drawn at different scales). */
    setSize(v) { ex.size = v; },
    async enterRoom(def, uv) {
      room.scene = def; room.hiRequested = false; room.hi = false;
      await loadInto(room);
      upgradeIt(room);
      ex.back = { host: ex.host, uv: ex.uv.slice() };
      ex.host = room; ex.uv = uv.slice(); ex.inRoom = true; ex.seg = null; ex.snap = true;
      room.mesh.visible = true;
    },
    leaveRoom() {
      if (!ex.inRoom) return;
      ex.host = ex.back.host; ex.uv = ex.back.uv; ex.inRoom = false; ex.snap = true; room.mesh.visible = false;
    },
    /** Where a picture point currently is on screen, in CSS pixels. */
    project(k, uv) {
      const it = k === 'room' ? room : islands[k];
      hostPoint(it, uv, projected).project(camera);
      return { x: (projected.x * 0.5 + 0.5) * vw, y: (-projected.y * 0.5 + 0.5) * vh, visible: projected.z < 1 && Math.abs(projected.x) < 1.05 && Math.abs(projected.y) < 1.05 };
    },
  };

  // ---- frame ----------------------------------------------------------------
  let progress = 0, pointerX = 0, pointerY = 0, px = 0, py = 0, running = true, last = performance.now(), time = 0;
  const skyTint = new THREE.Color(0xdfeaf2);
  const white = new THREE.Color(0xffffff);

  function frame(now) {
    if (!running) return;
    requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (!reducedMotion) time += dt;
    if (api.override) { api.override(dt); if (api.onFrame) api.onFrame(); return; }   // another scene (the walkable street) is on stage
    const i = ex.on ? stepExplore(dt) : poseAt(progress);
    upgrade(i); upgrade(i + 1);

    px += (pointerX - px) * Math.min(1, dt * 3); py += (pointerY - py) * Math.min(1, dt * 3);
    camera.position.copy(cur.p);
    camera.lookAt(cur.t);
    if (!reducedMotion) {
      const d = cur.p.distanceTo(cur.t);
      camera.translateX(px * d * 0.05); camera.translateY(-py * d * 0.03);
      camera.lookAt(cur.t);
    }
    camera.setViewOffset(vw, vh, cur.ox * vw, cur.oy * vh, vw, vh);

    for (let k = 0; k < N; k++) {
      const it = islands[k], c = centres[k];
      it.mesh.position.y = c.y + Math.sin(time * 0.55 + k * 1.7) * 0.07;
      it.mesh.rotation.z = Math.sin(time * 0.4 + k) * 0.006;
    }
    for (const sp of clouds) sp.position.x = sp.userData.x0 + Math.sin(time * 0.05 + sp.userData.x0) * 2 + time * sp.userData.drift;
    scene.fog.color.copy(skyTint);
    for (const sp of clouds) sp.material.color.copy(white).lerp(skyTint, 0.15);
    renderer.render(scene, camera);
    if (api.onFrame) api.onFrame();
  }

  function resize() {
    vw = canvas.clientWidth || window.innerWidth; vh = canvas.clientHeight || window.innerHeight;
    aspect = vw / vh; portrait = aspect < 0.85;
    renderer.setSize(vw, vh, false);
    camera.aspect = aspect; camera.updateProjectionMatrix();
    buildPoses();
  }
  resize();
  requestAnimationFrame(frame);
  document.addEventListener('visibilitychange', () => { running = !document.hidden; if (running) { last = performance.now(); requestAnimationFrame(frame); } });

  const api = {
    ready, length, marks, stops, resize, explore, renderer, onFrame: null, override: null,
    setProgress(u) { progress = u; },
    setPointer(x, y) { pointerX = x; pointerY = y; },
    setSky(hex) { skyTint.set(hex); },
    phases: { DIVE, HOLD, HOP },
  };
  return api;
}
