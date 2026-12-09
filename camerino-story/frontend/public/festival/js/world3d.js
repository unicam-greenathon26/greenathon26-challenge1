// The scroll world, real-photo edition. Each stop of the story is one real photograph turned into a
// 3D scene (Gaussian splats predicted from the single photo). Scrolling steps the camera into the
// photo and sweeps it slightly sideways; between stops the view dips to a blurred copy of the photo
// and comes back on the next one. The camera never leaves the small range where a single photo holds up.
import * as THREE from 'three';
import { SparkRenderer, SplatMesh } from '@sparkjsdev/spark';

const DIVE = 1.0, HOLD = 0.9, HOP = 1.15;      // scroll length of each phase, in viewport heights
const RANGE = { side: 0.15, up: 0.045, forward: 0.6 };   // metres for a subject about 2 m away; scaled per scene
const PHONE_PHOTO = 0.56;                      // on phones the photo fills this share of the screen height, above the text card
const CROP = 0.9;                              // show 90% of the photo at rest, keeping a margin for the sideways sweep

const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const smooth = (t) => t * t * (3 - 2 * t);
const clamp = (t, a = 0, b = 1) => Math.min(b, Math.max(a, t));

export function createWorld(canvas, scenes, { reducedMotion = false, small = false, backdrop = null } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: true, powerPreference: 'high-performance' });
  renderer.setClearColor(0x000000, 0);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, small ? 1.5 : 2));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(44, 1, 0.05, 500);
  const spark = new SparkRenderer({ renderer });
  scene.add(spark);

  const N = scenes.length;
  const marks = [];
  { let u = 0; for (let i = 0; i < N; i++) { const m = { dive: u, hold: u + DIVE, hop: u + DIVE + HOLD }; u = m.hop + (i < N - 1 ? HOP : 0); m.end = u; marks.push(m); } }
  const length = marks[N - 1].hop;
  const stops = marks.map((m) => m.hold + HOLD * 0.3);

  // ---- scenes: at most the current one and its neighbours are kept in memory ------------------
  const meshes = new Array(N).fill(null), loaded = new Array(N).fill(false), meta = new Array(N).fill(null);
  let firstLoaded;
  const ready = new Promise((res) => { firstLoaded = res; });

  function ensure(i) {
    if (i < 0 || i >= N || meshes[i] || !meta[i]) return;
    const mesh = new SplatMesh({ url: scenes[i].file, onLoad: () => { loaded[i] = true; if (i === 0) firstLoaded(); } });
    mesh.quaternion.set(1, 0, 0, 0);           // the photo camera looks down +z with y down; three.js looks down -z with y up
    mesh.visible = false;
    scene.add(mesh);
    meshes[i] = mesh;
  }
  function release(keep) {
    for (let i = 0; i < N; i++) {
      if (meshes[i] && Math.abs(i - keep) > 1) { scene.remove(meshes[i]); meshes[i].dispose?.(); meshes[i] = null; loaded[i] = false; }
    }
  }

  fetch(scenes[0].list, { cache: 'no-cache' }).then((r) => r.json()).then((list) => {
    scenes.forEach((s, i) => { meta[i] = list.find((m) => m.name === s.id) || null; });
    ensure(0); ensure(1);
  }).catch((err) => { console.warn('3D scene list missing', err); firstLoaded(); });

  // ---- backdrop: a blurred copy of the current photo behind the transparent 3D view ------------
  const layers = backdrop ? [...backdrop.querySelectorAll('img')] : [];
  let backIndex = -1, backLayer = 0;
  function setBackdrop(i) {
    if (i === backIndex || !layers.length) return;
    backIndex = i; backLayer = 1 - backLayer;
    layers[backLayer].src = scenes[i].photo;
    layers[backLayer].classList.add('on'); layers[1 - backLayer].classList.remove('on');
  }

  // ---- camera ---------------------------------------------------------------------------------
  let vw = 1, vh = 1, aspect = 1, portrait = false, fitted = -1;
  const pos = new THREE.Vector3(), look = new THREE.Vector3();
  let tanH = 0.5, tanV = 0.4;                 // half field of view of the window, once fitted to a scene

  function fit(i) {
    const m = meta[i]; if (!m) return;
    const pH = m.width / 2 / m.fx, pV = m.height / 2 / m.fy;                 // the photo's own half field of view
    const t = aspect > m.width / m.height ? pH / aspect : pV;                // fill the window like object-fit: cover
    tanV = t * CROP; tanH = tanV * aspect;
    // phones: the text card covers the lower half, so the whole height of the photo is fitted into the upper
    // part of the screen (a wider view than cropping the photo to a narrow vertical strip)
    if (portrait) { tanV = pV / PHONE_PHOTO * 0.96; tanH = tanV * aspect; }
    camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(tanV));
    camera.aspect = aspect; camera.updateProjectionMatrix();
    fitted = i;
  }

  function place(i, t, px, py) {
    const m = meta[i], s = scenes[i];
    const near = m.near || m.focus, scale = clamp(near / 2.1, 0.6, 5);
    const dir = s.card === 'left' ? 1 : -1;                                  // sweep toward the free side of the screen
    const forward = Math.min(RANGE.forward * scale, near * 0.22);
    const k = reducedMotion ? 0.5 : ease(clamp(t));
    pos.set(dir * (k * 2 - 1) * RANGE.side * scale + px * RANGE.side * scale * 0.5,
            (0.5 - k) * RANGE.up * scale - py * RANGE.up * scale,
            -forward * (reducedMotion ? 0.3 : k));
    // keep the subject in the part of the screen the text card leaves free
    const [su, sv] = s.subject || [0.5, 0.5];
    const sx = (su - 0.5) * m.width / m.fx * m.focus, sy = -(sv - 0.5) * m.height / m.fy * m.focus;
    const nx = portrait ? 0 : (s.card === 'left' ? 0.26 : -0.26), ny = portrait ? 0.34 : 0.04;
    const photoHalfW = m.width / 2 / m.fx * m.focus, photoHalfH = m.height / 2 / m.fy * m.focus;
    const maxX = Math.max(0, photoHalfW - tanH * m.focus) + photoHalfW * 0.16, maxY = Math.max(0, photoHalfH - tanV * m.focus) + photoHalfH * (portrait ? 0.3 : 0.05);
    look.set(clamp(sx - nx * tanH * m.focus, -maxX, maxX), clamp(sy - ny * tanV * m.focus, -maxY, maxY), -m.focus);
    if (portrait) {                                                          // photo sits in the upper part; pan sideways to the subject
      const panX = Math.max(0, photoHalfW - tanH * m.focus);
      look.set(clamp(sx, -panX, panX), -(1 - PHONE_PHOTO) * tanV * m.focus, -m.focus);
    }
    camera.position.copy(pos);
    camera.lookAt(look);
  }

  let progress = 0, pointerX = 0, pointerY = 0, px = 0, py = 0, running = true, last = performance.now(), shown = -1;

  function frame(now) {
    if (!running) return;
    requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    const u = clamp(progress, 0, length);
    let i = 0; while (i < N - 1 && u >= marks[i].end) i++;
    let show = i, fade = 1, t = (u - marks[i].dive) / (DIVE + HOLD);
    if (i < N - 1 && u >= marks[i].hop) {
      const k = (u - marks[i].hop) / HOP;
      if (k < 0.5) { fade = 1 - smooth(clamp((k - 0.12) / 0.3)); t = 1; }
      else { show = i + 1; fade = smooth(clamp((k - 0.58) / 0.3)); t = 0; }
    }
    ensure(show); ensure(show + 1); ensure(show - 1); release(show);
    setBackdrop(show);
    if (show !== shown) { for (let k = 0; k < N; k++) if (meshes[k]) meshes[k].visible = k === show; shown = show; fitted = -1; }
    if (meshes[show]) meshes[show].visible = true;
    if (!meta[show] || !loaded[show]) { canvas.style.opacity = '0'; return; }
    if (fitted !== show) fit(show);
    px += (pointerX - px) * Math.min(1, dt * 3); py += (pointerY - py) * Math.min(1, dt * 3);
    place(show, t, reducedMotion ? 0 : px, reducedMotion ? 0 : py);
    canvas.style.opacity = (reducedMotion ? (fade > 0.5 ? 1 : 0) : fade).toFixed(3);
    renderer.render(scene, camera);
  }

  function resize() {
    vw = canvas.clientWidth || window.innerWidth; vh = canvas.clientHeight || window.innerHeight;
    aspect = vw / vh; portrait = aspect < 0.85;
    renderer.setSize(vw, vh, false);
    fitted = -1;
  }
  resize();
  requestAnimationFrame(frame);
  document.addEventListener('visibilitychange', () => { running = !document.hidden; if (running) { last = performance.now(); requestAnimationFrame(frame); } });

  return {
    ready, length, marks, stops, resize,
    setProgress(u) { progress = u; },
    setPointer(x, y) { pointerX = x; pointerY = y; },
    setSky() {},
    phases: { DIVE, HOLD, HOP },
  };
}
