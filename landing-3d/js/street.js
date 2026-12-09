// A walkable street: a 3D person with real walk/run animation, steered freely, with the
// illustrated buildings standing along both sides. The street is a schematic straight line that
// follows the ORDER of the twelve streets and squares in the 2026 race rules; it is not a map.
// Narrow where the rules name a "via", open where they name a "piazza".
import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';

export const SEG = 12;                       // length of one named street segment
const WALK = 2.7, RUN = 6.4, TURN = 9;

export function createStreet({ renderer, canvas, reducedMotion = false, route, buildings, props, halfAt, squares = [], bannerAt }) {
  const LENGTH = route.length * SEG;
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0xdcecf5, 28, 110);
  const camera = new THREE.PerspectiveCamera(46, 1, 0.1, 400);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xb9a98f, 2.1));
  const sun = new THREE.DirectionalLight(0xfff0d8, 2.2); sun.position.set(6, 12, 8); scene.add(sun);

  const loader = new THREE.TextureLoader();
  const maxAniso = renderer.capabilities.getMaxAnisotropy();
  const tex = (url) => new Promise((res, rej) => loader.load(url, (t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = maxAniso; res(t); }, undefined, rej));
  let seed = 11; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

  // ---- ground: cobbles in the streets, big paving slabs in the squares ------------------------
  {
    const paint = (draw) => { const c = document.createElement('canvas'); c.width = c.height = 512; draw(c.getContext('2d')); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = maxAniso; return t; };
    const cobble = paint((g) => {
      g.fillStyle = '#9f927f'; g.fillRect(0, 0, 512, 512);
      const tones = ['#c9bca6', '#bfb09a', '#d2c6b1', '#b5a691', '#c4b39b'];
      for (let row = 0; row < 12; row++) for (let col = -1; col < 9; col++) {
        g.fillStyle = tones[Math.floor(rnd() * tones.length)];
        g.beginPath(); g.roundRect(col * 64 + (row % 2 ? 32 : 0) + rnd() * 5, row * 42.7 + 3, 56 + rnd() * 10, 36, 9); g.fill();
      }
    });
    const slabs = paint((g) => {
      g.fillStyle = '#b9a98f'; g.fillRect(0, 0, 512, 512);
      const tones = ['#e6dac4', '#dccfb6', '#eadfcb', '#d6c8ad'];
      for (let row = 0; row < 4; row++) for (let col = 0; col < 4; col++) { g.fillStyle = tones[Math.floor(rnd() * tones.length)]; g.fillRect(col * 128 + 3, row * 128 + 3, 122, 122); }
      g.fillStyle = '#c8372d'; for (let k = 0; k < 4; k++) g.fillRect(k * 128 + 54, k * 128 + 54, 20, 20);     // small red accent tiles
    });
    const flat = (w, len, z, map, y, rx, ry) => { const t = map.clone(); t.needsUpdate = true; t.repeat.set(rx, ry); const m = new THREE.Mesh(new THREE.PlaneGeometry(w, len), new THREE.MeshBasicMaterial({ map: t })); m.rotation.x = -Math.PI / 2; m.position.set(0, y, z); scene.add(m); };
    flat(30, LENGTH + 60, -LENGTH / 2, cobble, 0, 8.6, (LENGTH + 60) / 5.2);
    for (const s of squares) flat(s.half * 2 + 0.8, s.z0 - s.z1, (s.z0 + s.z1) / 2, slabs, 0.012, (s.half * 2) / 5, (s.z0 - s.z1) / 5);
    const land = new THREE.Mesh(new THREE.PlaneGeometry(260, LENGTH + 240), new THREE.MeshBasicMaterial({ color: 0x9db36c }));
    land.rotation.x = -Math.PI / 2; land.position.set(0, -0.03, -LENGTH / 2); scene.add(land);
    const line = (z, color, w) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, 0.5), new THREE.MeshBasicMaterial({ color })); m.rotation.x = -Math.PI / 2; m.position.set(0, 0.025, z); scene.add(m); };
    line(-1.5, 0xffffff, halfAt(-1.5) * 2); line(-(LENGTH - SEG * 0.55), 0xc8372d, halfAt(-(LENGTH - 6)) * 2);
  }

  // ---- buildings: an illustrated front, with a plain body behind so it has depth ----------
  const roofMat = new THREE.MeshLambertMaterial({ color: 0xc9764a });
  function addBuilding(b) {
    const group = new THREE.Group();
    const half = b.half ?? halfAt(b.z);
    if (b.along) {                                                                 // an end wall where the street narrows
      group.position.set(b.x, 0, b.z); group.rotation.y = b.along > 0 ? 0 : Math.PI;
    } else {
      group.position.set(b.cap ? 0 : b.side * (half + 0.35 + (b.setback || 0)), 0, b.z);
      group.rotation.y = b.cap ? 0 : (b.side < 0 ? Math.PI / 2 : -Math.PI / 2);    // which way the front looks
    }
    const mat = new THREE.MeshBasicMaterial({ color: 0xdccaa6, alphaTest: 0.5, alphaToCoverage: true });
    const front = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mat);
    const body = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshLambertMaterial({ color: b.wall || 0xdccaa6 }));
    const roof = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), roofMat);
    group.add(front, body, roof);
    const shape = (h) => {
      front.scale.set(b.width, h, 1); front.position.y = h / 2;
      const bh = h * (b.bodyHeight || 0.7), depth = b.depth || 6;
      body.scale.set(b.width * 0.94, bh, depth); body.position.set(0, bh / 2, -depth / 2 - 0.05);
      roof.scale.set(b.width * 0.98, 0.3, depth + 0.3); roof.position.set(0, bh + 0.15, -depth / 2 - 0.05);
      roof.visible = body.visible = !b.open;
    };
    shape(b.width * 0.85);
    tex(b.img).catch((err) => (b.fallback ? tex(b.fallback) : Promise.reject(err))).then((t) => {      // a missing picture borrows another design
      if (b.flip) { t.wrapS = THREE.RepeatWrapping; t.repeat.x = -1; t.offset.x = 1; }
      mat.map = t; mat.color.set(b.tint || 0xffffff); mat.needsUpdate = true;
      shape(b.width * (t.image.height / t.image.width) * (b.stretch || 1));
    }).catch(() => {});
    scene.add(group);
  }
  buildings.forEach(addBuilding);

  // ---- props that always face the camera (bonfire, fountain, stalls, the prize) --------------
  const sprites = [], solid = [];
  for (const p of props) {
    const mat = new THREE.SpriteMaterial({ transparent: true, alphaTest: 0.1 });
    const s = new THREE.Sprite(mat); s.center.set(0.5, 0); s.position.set(p.x, 0, p.z); s.visible = false;
    tex(p.img).then((t) => {
      mat.map = t; mat.needsUpdate = true; s.scale.set(p.height * t.image.width / t.image.height, p.height, 1); s.visible = true;
      if (p.r) solid.push({ x: p.x, z: p.z, r: p.r });          // only things you can see get in the way
    }).catch(() => {});
    scene.add(s); sprites.push({ p, s });
  }

  // ---- banners strung across the street, in the colours of the Terziere whose area it is ------
  {
    const half = new THREE.PlaneGeometry(0.34, 1.25);
    const rope = new THREE.MeshBasicMaterial({ color: 0x5a4a3a });
    const mats = new Map();
    const colour = (c) => mats.get(c) || (mats.set(c, new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })), mats.get(c));
    for (let z = -16; z > -LENGTH + 6; z -= 10.5) {
      const w = halfAt(z);
      const r = new THREE.Mesh(new THREE.BoxGeometry(w * 2 + 0.6, 0.04, 0.04), rope); r.position.set(0, 6.6, z); scene.add(r);
      const pairs = bannerAt(z), n = Math.max(3, Math.round(w / 1.5));
      for (let k = 0; k < n; k++) {
        const x = (k - (n - 1) / 2) * (w * 1.5 / n), [a, c] = pairs[k % pairs.length];
        [a, c].forEach((col, j) => { const m = new THREE.Mesh(half, colour(col)); m.position.set(x + (j ? 0.17 : -0.17), 5.95, z); scene.add(m); });
      }
    }
  }

  // ---- the person -------------------------------------------------------------------------------
  const person = new THREE.Group(); person.visible = false; person.scale.setScalar(1.18); scene.add(person);
  const shadow = new THREE.Mesh(new THREE.CircleGeometry(0.42, 24), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.22, depthWrite: false }));
  shadow.rotation.x = -Math.PI / 2; shadow.position.y = 0.03; person.add(shadow);
  let mixer = null, current = null, tint = '#C8372D';
  const skinMats = [], actions = {};
  const ready = new GLTFLoader().loadAsync('vendor/models/Xbot.glb').then((gltf) => {
    const model = gltf.scene;
    model.traverse((o) => {
      if (!o.isMesh) return;
      o.frustumCulled = false;
      o.material = o.material.clone();
      if (/Joints/i.test(o.material.name)) o.material.color.set(0x2a2422); else skinMats.push(o.material);
      o.material.roughness = 0.75; o.material.metalness = 0;
    });
    person.add(model);
    mixer = new THREE.AnimationMixer(model);
    for (const clip of gltf.animations) if (['idle', 'walk', 'run'].includes(clip.name)) actions[clip.name] = mixer.clipAction(clip);
    play('idle', 0);
    setTint(tint);
    person.visible = true;
  });
  function play(name, fade = 0.25) {
    const next = actions[name];
    if (!next || next === current) return;
    next.reset().setEffectiveWeight(1).fadeIn(fade).play();
    if (current) current.fadeOut(fade);
    current = next;
  }
  function setTint(hex) { tint = hex; skinMats.forEach((m) => m.color.set(hex)); }

  // ---- state ------------------------------------------------------------------------------------
  const st = { x: 0, z: -3, yaw: Math.PI, camYaw: Math.PI, input: { x: 0, y: 0, run: false }, auto: null, ox: 0, oy: 0, cox: 0, coy: 0, snap: true, vw: 1, vh: 1 };
  const camPos = new THREE.Vector3(), camAt = new THREE.Vector3(), desPos = new THREE.Vector3(), desAt = new THREE.Vector3();
  const angDiff = (a, b) => { let d = (a - b) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; return d; };
  function clampPos() {
    st.z = Math.max(-LENGTH - 1.5, Math.min(2.5, st.z));
    for (const o of solid) {                                        // walk around fountains, stalls and the bonfire
      const dx = st.x - o.x, dz = st.z - o.z, d = Math.hypot(dx, dz);
      if (d < o.r) { const k = o.r / (d || 0.001); st.x = o.x + (dx || 0.01) * k; st.z = o.z + dz * k; }
    }
    const lim = halfAt(st.z) - 0.7;
    st.x = Math.max(-lim, Math.min(lim, st.x));
  }

  function update(dt) {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (w !== st.vw || h !== st.vh) { st.vw = w; st.vh = h; camera.aspect = w / h; camera.updateProjectionMatrix(); }
    const portrait = w / h < 0.85;

    // --- movement: manual input wins over an automatic walk
    let moving = false, speed = 0;
    const { x: ix, y: iy } = st.input;
    const mag = Math.min(1, Math.hypot(ix, iy));
    if (mag > 0.12) {
      st.auto && st.auto.done(false); st.auto = null;
      const fx = Math.sin(st.camYaw), fz = Math.cos(st.camYaw);                 // camera forward on the ground
      const want = Math.atan2(fx * iy - fz * ix, fz * iy + fx * ix);            // forward*iy + right*ix
      st.yaw += angDiff(want, st.yaw) * Math.min(1, dt * TURN);
      speed = (st.input.run || mag > 0.92 ? RUN : WALK) * (mag < 0.5 ? 0.6 : 1);
      if (Math.abs(angDiff(want, st.yaw)) < 1.3) moving = true;
      if (Math.abs(angDiff(want, st.camYaw)) < 2.3) st.camYaw += angDiff(st.yaw, st.camYaw) * Math.min(1, dt * 1.5);   // walking toward the camera does not spin it
    } else if (st.auto) {
      const a = st.auto;
      let dx = a.x - st.x, dz = a.z - st.z;
      const dist = Math.hypot(dx, dz);
      if (dist > 0.25) {
        dx /= dist; dz /= dist;
        for (const o of solid) {                                     // steer around anything in the way
          const ax = st.x - o.x, az = st.z - o.z, d = Math.hypot(ax, az);
          if (d < o.r + 1.5 && Math.hypot(a.x - o.x, a.z - o.z) > o.r + 0.4) {
            let side = (dx * az - dz * ax) > 0 ? -1 : 1;                  // keep going round the side we are already on
            if (Math.abs(o.x) > 1.2 && Math.sign(-az * side) === Math.sign(o.x)) side = -side;   // unless that side is the wall: then pass on the street side
            const pull = (o.r + 1.5 - d) / 1.5;
            dx += (-az / d * side * 1.6 + ax / d * 0.5) * pull; dz += (ax / d * side * 1.6 + az / d * 0.5) * pull;
          }
        }
        const want = Math.atan2(dx, dz);
        st.yaw += angDiff(want, st.yaw) * Math.min(1, dt * TURN);
        speed = Math.min(dist > 9 ? RUN : WALK * 1.25, dist / Math.max(dt, 0.001));
        moving = true;
        st.camYaw += angDiff(st.yaw, st.camYaw) * Math.min(1, dt * 1.5);
        a.t = (a.t || 0) + dt;
        if (a.t - (a.mark || 0) > 2) {                                // not getting closer: step toward the middle of the street
          if (a.best != null && dist > a.best - 0.4) st.x *= 0.6;
          a.best = dist; a.mark = a.t;
        }
        if (a.t > 60) { st.auto = null; a.done(false); }
      } else if (a.face != null && Math.abs(angDiff(a.face, st.yaw)) > 0.05) {
        st.yaw += angDiff(a.face, st.yaw) * Math.min(1, dt * 6);
        st.camYaw += angDiff(a.face, st.camYaw) * Math.min(1, dt * 2.2);
      } else { st.auto = null; a.done(true); }
    }
    if (moving) { st.x += Math.sin(st.yaw) * speed * dt; st.z += Math.cos(st.yaw) * speed * dt; clampPos(); }
    play(moving ? (speed > WALK * 1.6 ? 'run' : 'walk') : 'idle');
    if (mixer) mixer.update(reducedMotion && !moving ? 0 : dt);
    person.position.set(st.x, 0, st.z); person.rotation.y = st.yaw;

    // --- camera: behind and above the person
    const back = portrait ? 8.6 : 6.9, up = portrait ? 4.4 : 3.5;
    desAt.set(st.x + Math.sin(st.camYaw) * 2.2, 1.8, st.z + Math.cos(st.camYaw) * 2.2);
    desPos.set(st.x - Math.sin(st.camYaw) * back, up, st.z - Math.cos(st.camYaw) * back);
    const a = st.snap || reducedMotion ? 1 : 1 - Math.exp(-dt * 5);
    st.snap = false;
    camPos.lerp(desPos, a); camAt.lerp(desAt, a);
    st.cox += (st.ox - st.cox) * a; st.coy += (st.oy - st.coy) * a;
    camera.position.copy(camPos); camera.lookAt(camAt);
    camera.setViewOffset(w, h, st.cox * w, st.coy * h, w, h);

    const t = performance.now() / 1000;
    for (const { p, s } of sprites) if (p.flicker && !reducedMotion && s.visible) s.scale.y = p.height * (1 + Math.sin(t * 9) * 0.03 + Math.sin(t * 23) * 0.02);
    renderer.render(scene, camera);
  }

  const v = new THREE.Vector3();
  return {
    ready, update, setTint, length: LENGTH,
    get x() { return st.x; }, get z() { return st.z; },
    /** index of the named street segment the person is standing in */
    get segment() { return Math.max(0, Math.min(route.length - 1, Math.floor(-st.z / SEG))); },
    place(x, z, yaw = Math.PI) { st.x = x; st.z = z; st.yaw = st.camYaw = yaw; st.auto = null; st.snap = true; clampPos(); },
    setInput(x, y, run = false) { st.input.x = x; st.input.y = y; st.input.run = run; },
    /** Walk to a point by itself; resolves true on arrival, false if the visitor took over. */
    walkTo(x, z, face = null) {
      st.auto && st.auto.done(false);
      if (reducedMotion) { st.x = x; st.z = z; if (face != null) st.yaw = st.camYaw = face; st.snap = true; return Promise.resolve(true); }
      return new Promise((done) => { st.auto = { x, z, face, done }; });
    },
    setOffset(ox, oy) { st.ox = ox; st.oy = oy; },
    setSky(hex) { scene.fog.color.set(hex); },
    /** Where a point of the street currently is on screen, in CSS pixels. */
    project(x, y, z) {
      v.set(x, y, z).project(camera);
      return { x: (v.x * 0.5 + 0.5) * st.vw, y: (-v.y * 0.5 + 0.5) * st.vh, visible: v.z < 1 && Math.abs(v.x) < 1.02 && Math.abs(v.y) < 1.02 };
    },
  };
}
