// The Blender models use Z-up in the studio. The GLB exporter has already
// transformed their bones, normals and animation tracks to Three's Y-up frame.
import * as THREE from '../vendor/three.module.min.js';
import { footlights, lightFlame } from './contact.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';

const clamp = THREE.MathUtils.clamp;
const damp = THREE.MathUtils.damp;

export function createTheatre(canvas, chapters, { reducedMotion, small }) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setClearColor(0, 0);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, small ? 2 : 1.65));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const stage = canvas.parentElement;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(26, 1, .1, 80);
  const hemisphere = new THREE.HemisphereLight(0xfffaff, 0xc8abba, 1.82);
  const key = new THREE.DirectionalLight(0xffefd7, 2.1);
  const edge = new THREE.DirectionalLight(0xffdebd, 2.45);
  const fire = new THREE.PointLight(0xff8829, 0, 6);
  key.position.set(-5, 7, 5);
  edge.position.set(1, 4, -5);
  fire.position.set(0, 1.64, 1.91);
  key.castShadow = true;
  key.shadow.mapSize.setScalar(small ? 1024 : 2048);
  Object.assign(key.shadow.camera, { left: -5.3, right: 5.3, bottom: -5.3, top: 5.3, near: .5, far: 22 });
  key.shadow.camera.updateProjectionMatrix();
  key.shadow.normalBias = .009;
  key.shadow.bias = -.00032;
  scene.add(hemisphere, key, edge, fire);

  let width, height, distance, current, index = -1;
  let time = 0, elapsed = 0, dirty = true, paused = reducedMotion;
  let angle = .16, aim = .16, tilt = .31, targetTilt = .31, drag = null;
  let spin = null, drift = 0, sway = 0;
  let zoom = 1, targetZoom = 1;
  let last = performance.now(), frameId, room = null;
  const loader = new GLTFLoader();
  const sets = new Map();

  function load(i) {
    if (!sets.has(i)) {
      const file = 'assets/stage/' + chapters[i].id + '.glb';
      const request = loader.loadAsync(file).then(({ scene: root, animations }) => {
        const glow = new THREE.MeshBasicMaterial({ vertexColors: true });
        root.traverse((obj) => {
          if (!obj.isMesh) return;
          const emissive = obj.material.name === 'Light';
          obj.castShadow = obj.receiveShadow = !emissive;
          if (emissive) {
            obj.material = glow;
            if (obj.userData.name?.startsWith('Flicker')) lightFlame(obj);
          }
          else obj.material.side = THREE.FrontSide;
        });
        // glTF reuses each time array across many joints. Move the first
        // Blender frame to t=0 once per shared buffer, preserving the offsets.
        const clip = animations[0];
        const start = Math.min(...clip.tracks.map((track) => track.times[0]));
        const shifted = new Set();
        for (const track of clip.tracks) {
          if (!shifted.has(track.times)) track.shift(-start);
          shifted.add(track.times);
        }
        clip.resetDuration();
        const mixer = new THREE.AnimationMixer(root);
        mixer.clipAction(clip).play();
        mixer.update(0);
        return { root, mixer, updateContacts: footlights(root, chapters[i].id) };
      }).catch((error) => {
        sets.delete(i);
        console.warn('Using the rendered still for ' + file, error);
        return null;
      });
      sets.set(i, request);
    }
    return sets.get(i);
  }

  async function show(i) {
    if (i === index) return;
    index = i;
    stage.classList.remove('playing');
    if (current) scene.remove(current.root);
    current = null;
    const set = await load(i);
    // A fast swipe can finish on a different chapter before this GLB decodes.
    if (!set || index !== i) return;
    current = set;
    scene.add(set.root);
    const night = chapters[i].id === 'vigilia';
    hemisphere.intensity = night ? 1.02 : 1.63;
    hemisphere.color.set(night ? 0x92adff : 0xe3edff);
    key.color.set(night ? 0xc3cdff : 0xffdeba);
    key.intensity = night ? .81 : 2.18;
    edge.color.set(night ? 0x909aff : 0xffddaa);
    fire.visible = night;
    elapsed = paused ? 10 : 0;
    spin = drag = null;
    drift = sway = 0;
    dirty = true;
    aim = .16;
    angle = paused ? aim : -.19;
    tilt = targetTilt = .31;
    if (i + 1 < chapters.length && !navigator.connection?.saveData) load(i + 1);
  }

  function resize() {
    width = canvas.clientWidth || innerWidth;
    height = canvas.clientHeight || innerHeight;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    const framing = stage.closest('.focus-view') ? 9 : 7.37;
    distance = Math.max(framing, 8.86 / camera.aspect) / (2 * Math.tan(camera.fov * Math.PI / 360));
    dirty = true;
  }

  function frame(now) {
    frameId = requestAnimationFrame(frame);
    const dt = clamp((now - last) / 1000, 0, .09);
    last = now;
    if (api.override) {
      api.override(dt);
      api.onFrame?.();
      dirty = true;
      return;
    }
    if (!current || room) return;
    const still = paused || document.querySelector('dialog[open]:not(.focus-view)');
    if (still && !dirty) return;
    if (!still) {
      time += dt;
      elapsed += dt;
      current.mixer.update(dt);
    }
    if (spin && !still) {
      spin.time += dt;
      const t = Math.min(1, spin.time / 2.45);
      angle = aim = spin.start + 2 * Math.PI * t*t * (3 - 2*t);
      if (t >= 1) spin = null;
    }
    const ease = drag ? 24 : 5;
    angle = still ? aim : damp(angle, aim, ease, dt);
    tilt = still ? targetTilt : damp(tilt, targetTilt, ease, dt);
    if (!still) {
      drift = damp(drift, drag || spin ? 0 : .129 * Math.sin(time * .57), 3, dt);
      sway = damp(sway, drag || spin ? 0 : .029 * Math.cos(time * .51), 3, dt);
    }
    const yaw = angle + drift;
    const pitch = tilt + sway;
    const d = distance * (1 + .067 * Math.exp(-elapsed * 5));
    if (zoom !== targetZoom) {
      zoom = still ? targetZoom : damp(zoom, targetZoom, 9, dt);
      if (Math.abs(zoom - targetZoom) < .001) zoom = targetZoom;
      camera.zoom = zoom;
      camera.updateProjectionMatrix();
    }
    const focus = 1.69 + .38 * (zoom - 1);
    camera.position.set(d * Math.sin(yaw) * Math.cos(pitch), focus + d * Math.sin(pitch),
      d * Math.cos(yaw) * Math.cos(pitch));
    camera.lookAt(0, focus, 0);
    if (fire.visible) fire.intensity = 9 + 1.6 * Math.sin(14*time) + 1.14 * Math.cos(27*time);
    current.updateContacts();
    renderer.render(scene, camera);
    if (dirty) stage.classList.add('playing');
    dirty = false;
  }

  function rotate(amount) {
    spin = null;
    if (amount === Math.PI * 2 && !paused) spin = { start: angle, time: 0 };
    else aim += amount;
    dirty = true;
  }
  canvas.addEventListener('pointerdown', (event) => {
    if (event.button || api.override || room) return;
    if (!event.isPrimary) { drag = null; return; }
    spin = null;
    aim = angle;
    targetTilt = tilt;
    canvas.setPointerCapture(event.pointerId);
    drag = { x: event.clientX, y: event.clientY, angle: aim, pitch: targetTilt, id: event.pointerId };
  });
  canvas.addEventListener('pointermove', (event) => {
    if (event.pointerId !== drag?.id) return;
    aim = drag.angle - (event.clientX - drag.x) * 5.25 / width;
    targetTilt = clamp(drag.pitch + (event.clientY - drag.y) / height, .025, .86);
    dirty = true;
  });
  canvas.addEventListener('lostpointercapture', () => { drag = null; });
  canvas.addEventListener('keydown', (event) => {
    if (api.override || room) return;
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      rotate(event.key === 'ArrowLeft' ? .34 : -.34);
    } else if (event.key === 'Home') {
      spin = null;
      aim = angle - Math.atan2(Math.sin(angle - .16), Math.cos(angle - .16));
      targetTilt = .31;
      dirty = true;
    } else return;
    event.preventDefault();
    event.stopPropagation();
  });

  // Street view shares this WebGL context. A room uses its full illustrated
  // interior as a static reference alongside the archive, outside the theatre.
  const api = {
    setZoom(value) { targetZoom = value; dirty = true; },
    renderer, show, resize, rotate, onFrame: null, override: null,
    setPaused(value) {
      paused = value;
      if (paused) { aim = angle; targetTilt = tilt; }
      dirty = true;
    },
    async showRoom(def) {
      const image = new Image();
      image.className = 'room-image';
      image.alt = '';
      image.src = small ? def.small : def.large;
      await image.decode();
      room = image;
      stage.append(image);
    },
    closeRoom() { room?.remove(); room = null; dirty = true; },
  };
  new ResizeObserver(resize).observe(canvas);
  resize();
  frameId = requestAnimationFrame(frame);
  document.addEventListener('visibilitychange', () => {
    cancelAnimationFrame(frameId);
    if (!document.hidden) {
      last = performance.now();
      frameId = requestAnimationFrame(frame);
    }
  });
  return api;
}
