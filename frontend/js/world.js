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
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, small ? 2 : 2));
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
  const loadTex = (url) => new Promise((res, rej) => loader.load(url, (t) => res(prepTex(t)), undefined, rej));
  const loadImage = (url) => new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = rej; im.src = url; });

  const islands = scenes.map((s, i) => {
    const geo = new THREE.PlaneGeometry(ISLAND_W, ISLAND_H, small ? 150 : 210, small ? 100 : 140);
    const mat = new THREE.MeshBasicMaterial({ alphaTest: 0.5, alphaToCoverage: true, transparent: false, opacity: 1 });
    mat.visible = false;
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.copy(centres[i]);
    scene.add(mesh);
    return { mesh, geo, mat, hi: false, hiRequested: false, scene: s };
  });

  async function loadIsland(i) {
    const it = islands[i];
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
    it.mat.map = tex; it.mat.needsUpdate = true; it.mat.visible = true;
  }
  function upgrade(i) {
    const it = islands[i];
    if (!it || it.hiRequested || small || !it.scene.large) return;
    it.hiRequested = true;
    loadTex(it.scene.large).then((t) => { const old = it.mat.map; it.mat.map = t; it.mat.needsUpdate = true; old && old.dispose(); it.hi = true; }).catch(() => {});
  }
  const ready = loadIsland(0).then(() => { for (let i = 1; i < N; i++) loadIsland(i).catch(() => {}); });

  // ---- route beads between islands ----------------------------------------
  {
    const pts = [];
    centres.forEach((c, i) => {
      pts.push(c.clone().add(new THREE.Vector3(0, -1.9, -0.6)));
      if (i < N - 1) {
        const mid = c.clone().lerp(centres[i + 1], 0.5).add(new THREE.Vector3(0, -3.2, 0));
        pts.push(mid);
      }
    });
    const curve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.5);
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

  // ---- frame ----------------------------------------------------------------
  let progress = 0, pointerX = 0, pointerY = 0, px = 0, py = 0, running = true, last = performance.now(), time = 0;
  const skyTint = new THREE.Color(0xdfeaf2);
  const white = new THREE.Color(0xffffff);

  function frame(now) {
    if (!running) return;
    requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (!reducedMotion) time += dt;
    const i = poseAt(progress);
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

  return {
    ready, length, marks, stops, resize,
    setProgress(u) { progress = u; },
    setPointer(x, y) { pointerX = x; pointerY = y; },
    setSky(hex) { skyTint.set(hex); },
    phases: { DIVE, HOLD, HOP },
  };
}
