// The Blender models use Z-up in the studio. The GLB exporter has already
// transformed their bones, normals and animation tracks to Three's Y-up frame.
import { ambience, stageSounds } from './foley.js';
import * as THREE from '../vendor/three.module.min.js';
import { footlights } from './contact.js';
import { bonfire } from './bonfire.js';
import { makePicker } from './picking.js';
import { playSet } from './miniature.js';
import { lensPath } from './lens.js';
import { clockwork } from './dial.js';
import { stageFinish } from './finishes.js';
import { softboxes } from './softboxes.js';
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
  scene.environment = softboxes(renderer);
  const glaze = stageFinish(scene.environment);
  const camera = new THREE.PerspectiveCamera(26, 1, .1, 80);
  const picker = makePicker(canvas, camera);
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
  const bounds = key.shadow.camera;
  key.shadow.radius = .112 * (bounds.far - bounds.near) / (bounds.right - bounds.left);
  key.shadow.normalBias = .009;
  key.shadow.bias = -.00032;
  scene.add(hemisphere, key, edge, fire);

  let width, height, distance, current, index = -1;
  let time = 0, elapsed = 0, dirty = true, paused = reducedMotion;
  let angle = .16, aim = .16, tilt = .31, targetTilt = .31, drag = null;
  let spin = null, drift = 0, sway = 0;
  let reader = null;
  let zoom = 1, targetZoom = 1;
  const centre = new THREE.Vector3(0, 1.69, 0), mark = centre.clone(), start = centre.clone();
  let inspection, follow, transit = 1, bearing = 0, startZoom = 1, travel;
  let last = performance.now(), frameId, room = null, roomId = 0, interior;
  const loader = new GLTFLoader();
  const sets = new Map();

  function load(id) {
    if (!sets.has(id)) {
      const file = 'assets/stage/' + id + '.glb';
      const request = loader.loadAsync(file).then((gltf) => {
        const { root, mixer, action } = playSet(gltf);
        glaze(root);
        if (id === 'vigilia') bonfire(root, mixer, small);
        const clock = id === 'santamaria' ? clockwork(root) : undefined;
        return { id, root, mixer, action, clock, updateContacts: footlights(root, id) };
      }).catch((error) => {
        sets.delete(id);
        console.warn('Using the rendered still for ' + file, error);
        return null;
      });
      sets.set(id, request);
    }
    return sets.get(id);
  }

  function stageTarget() {
    if (current?.id === 'archivio' && !stage.closest('[data-spy]')) {
      picker.listen(current.root, ['Open book'], hit => {
        if (hit && !reader && !api.override && !room && current?.id === 'archivio') api.onBook?.();
      });
    }
    return current.root;
  }

  async function show(i) {
    if (stage.classList.contains('exhibit')) return;
    if (i === index && current) return stageTarget();
    picker.clear();
    index = i;
    stage.classList.remove('playing', 'awarded');
    if (current) scene.remove(current.root);
    current = null;
    const set = await load(chapters[i].id);
    // A swipe or trip into the town can finish before this GLB decodes.
    if (!set || index !== i || stage.classList.contains('exhibit')) return;
    mount(set, chapters[i].id);
    if (i + 1 < chapters.length && !navigator.connection?.saveData) load(chapters[i + 1].id);
    return stageTarget();
  }

  function mount(set, id) {
    if (current) scene.remove(current.root);
    current = set;
    current.clock?.();
    scene.add(set.root);
    const night = id === 'vigilia';
    scene.environmentIntensity = night ? .04 : .145;
    hemisphere.intensity = scene.environment ? (night ? .78 : .98) : (night ? 1.02 : 1.63);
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
  }

  function resize() {
    if (reader) return reader.desk.resize();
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
    if (reader) {
      if (!document.hidden) reader.desk.draw(reader.progress(dt, paused));
      return;
    }
    if (api.override) {
      if (document.querySelector('dialog[open]')) return;
      api.override(dt);
      api.onFrame?.();
      dirty = true;
      return;
    }
    if (room) {
      ambience('hall');
      if (!document.querySelector('dialog[open]') && (!paused || dirty)) {
        room.frame?.(dt, paused);
        dirty = false;
      }
      return;
    }
    ambience(current?.id);
    if (!current) return;
    const still = paused || document.querySelector('dialog[open]:not(.focus-view)');
    if (still && !dirty) return;
    if (!still) {
      time += dt;
      elapsed += dt;
      current.mixer.update(dt);
      current.clock?.();
      stageSounds(current.id, current.mixer.time, dt);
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
    const changingView = inspection && transit < 1;
    if (inspection) {
      // Blend towards the moving point itself instead of smoothing its
      // coordinates each frame. Once settled there is no tracking lag.
      if (follow) {
        follow.getWorldPosition(mark);
        bearing = Math.atan2(mark.x, mark.z);
      }
      if (changingView) {
        transit = still ? 1 : Math.min(1, transit + dt / travel);
        const path = lensPath(startZoom, targetZoom, start.distanceTo(mark), transit);
        centre.lerpVectors(start, mark, path.fraction);
        zoom = transit === 1 ? targetZoom : path.zoom;
      } else if (follow) centre.copy(mark);
    }
    const calm = inspection ? 1 / zoom : 1;
    const yaw = angle + bearing + drift * calm;
    const pitch = tilt + sway * calm;
    const medal = current.id === 'medal';
    const framing = medal
      ? Math.max(4.78, 3.78 / camera.aspect) / (2 * Math.tan(camera.fov * Math.PI / 360))
      : distance;
    let d = framing * (1 + .067 * Math.exp(-elapsed * 5));
    if (!changingView && zoom !== targetZoom) {
      zoom = still ? targetZoom : damp(zoom, targetZoom, 9, dt);
      if (Math.abs(zoom - targetZoom) < .001) zoom = targetZoom;
    }
    // Move the eye as well as the lens. Limit the dolly so that an orbit
    // around a detail can never put the camera inside a wall.
    const dolly = inspection ? Math.min(Math.sqrt(zoom), framing / 10) : 1;
    d /= dolly;
    if (camera.zoom !== zoom / dolly) {
      camera.zoom = zoom / dolly;
      camera.updateProjectionMatrix();
    }
    if (!inspection) centre.set(0, (medal ? -.29 : 1.69) + .38 * (zoom - 1), 0);
    camera.position.set(d * Math.sin(yaw) * Math.cos(pitch), d * Math.sin(pitch),
      d * Math.cos(yaw) * Math.cos(pitch)).add(centre);
    camera.lookAt(centre);
    if (fire.visible) fire.intensity = 9 + 1.6 * Math.sin(14*time) + 1.14 * Math.cos(27*time);
    current.updateContacts();
    renderer.render(scene, camera);
    picker.follow();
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
    if (event.button || reader || api.override || room) return;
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
    if (reader || api.override || room) return;
    if (event.key === 'Enter' && current?.id === 'archivio' && !stage.closest('[data-spy]')) {
      api.onBook?.();
    } else if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      rotate(event.key === 'ArrowLeft' ? .34 : -.34);
    } else if (event.key === 'Home') {
      spin = null;
      aim = angle - Math.atan2(Math.sin(angle - .16), Math.cos(angle - .16));
      targetTilt = current?.id === 'medal' ? .1 : .31;
      dirty = true;
    } else return;
    event.preventDefault();
    event.stopPropagation();
  });

  // Street view shares this WebGL context. A room uses its full illustrated
  // interior as a static reference alongside the archive, outside the theatre.
  const api = {
    setZoom(value) { targetZoom = value; dirty = true; },
    get exhibit() { return stage.classList.contains('exhibit') ? current?.id : null; },
    hasPart(name) { return !!current?.root.getObjectByName(name); },
    inspect(view, names, onPick) {
      if (!api.exhibit) return;
      if (!inspection) {
        inspection = { angle, tilt };
        picker.listen(current.root, names, (part, point) => {
          if (part && inspection) onPick(part, point);
        });
      }
      spin = drag = null;
      start.copy(centre);
      transit = 0;
      // Preserve the eye's direction when entering or leaving a moving orbit.
      const lastYaw = angle + bearing;
      follow = view.track ? current.root.getObjectByName(view.track) : null;
      if (follow) follow.getWorldPosition(mark);
      else mark.fromArray(view.at);
      startZoom = zoom;
      travel = .64 + Math.min(.51, .12 * Math.abs(Math.log(view.zoom / zoom)) + .07 * start.distanceTo(mark));
      bearing = follow ? Math.atan2(mark.x, mark.z) : 0;
      angle = lastYaw - bearing;
      aim = angle + Math.atan2(Math.sin(view.yaw - angle), Math.cos(view.yaw - angle));
      targetTilt = view.pitch;
      dirty = true;
    },
    endInspection() {
      if (!inspection) return;
      angle = aim = inspection.angle;
      tilt = targetTilt = inspection.tilt;
      picker.clear();
      inspection = follow = drag = spin = null;
      bearing = 0;
      zoom = targetZoom = 1;
      dirty = true;
    },
    renderer, show, resize, rotate, picker, onFrame: null, onBook: null, override: null,
    faceFront() {
      spin = drag = null;
      drift = sway = 0;
      angle = aim = .16;
      tilt = targetTilt = .31;
      dirty = true;
    },
    setPaused(value) {
      paused = value;
      if (paused) { spin = null; aim = angle; targetTilt = tilt; }
      dirty = true;
    },
    async read(progress, signal) {
      const [{ makeDesk }, archive] = await Promise.all([import('./desk.js'), load('archivio')]);
      if (signal.aborted || !archive || reader || room || api.override) return false;
      const desk = makeDesk(archive, renderer, scene.environment, small);
      if (!desk) return false;
      reader = { desk, progress };
      picker.clear();
      drag = null;
      signal.addEventListener('abort', () => {
        desk.close();
        reader = null;
        if (current?.id === 'archivio') stageTarget();
        resize();
      }, { once: true });
      return true;
    },
    async showMedal() {
      // Keep the last scene visible until the reward is ready. Leaving the
      // dialog calls show() and cancels this handoff, even on a slow link.
      index = -1;
      const set = await load('medal');
      if (!set || index !== -1 || !stage.closest('.focus-view[open]')) return false;
      set.action.reset().setLoop(THREE.LoopOnce, 1).play();
      set.action.clampWhenFinished = true;
      set.mixer.setTime(paused ? set.action.getClip().duration : 0);
      mount(set, 'medal');
      stage.classList.add('awarded');
      aim = angle = .042;
      tilt = targetTilt = .1;
      return true;
    },
    async showRoom(def) {
      const id = ++roomId;
      if (def.model) {
        // Use the same light rig and orbit controls as the story. Keep index
        // pointing to the reader’s chapter so the walk can always return.
        const set = await load(def.model);
        if (roomId !== id) return;
        if (set) {
          stage.classList.add('exhibit');
          mount(set, def.model);
          resize();
          return;
        }
      }
      if (def.interior) {
        try {
          interior ??= import('./navata.js').then(({ makeInterior }) => makeInterior(renderer));
          const hall = await interior;
          if (roomId !== id) return;
          room = hall;
          stage.classList.add('inside');
          resize();
          return;
        } catch (error) {
          interior = null;
          console.warn('Using the interior illustration.', error);
        }
      }
      const image = new Image();
      image.className = 'room-image';
      image.alt = '';
      image.src = def.model ? 'assets/stage/' + def.model + '.webp' : (small ? def.small : def.large);
      await image.decode();
      if (roomId !== id) return;
      room = image;
      stage.append(image);
    },
    closeRoom() {
      api.endInspection();
      roomId++;
      room?.remove?.();
      room = null;
      stage.classList.remove('inside');
      if (stage.classList.contains('exhibit')) {
        stage.classList.remove('exhibit');
        const chapter = index;
        index = -1;
        show(chapter);
        resize();
      }
      dirty = true;
    },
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
