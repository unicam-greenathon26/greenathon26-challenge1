// The articulated guide shares its costume and proportions with the book scenes.
import * as THREE from '../vendor/three.module.min.js';
import { onGrade } from './grade.js';
import { mountPip } from './companion.js';
import { playSound } from './foley.js';
import { shadow } from './contact.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';

export const WALK = 1.24, RUN = 4.65;
const SCALE = 1.15;
// Contact distance × cycles per second / planted fraction, in world metres.
// These are the foot paths from tools/miniatures/performance.py and walker.py.
const speedAtNormalRate = {
  walk: .59 / .53 * .58 * SCALE,
  run: .82 * 1.75 / .326 * .58 * SCALE,
};

export function createGuide(scene) {
  const person = new THREE.Group();
  person.visible = false;
  person.scale.setScalar(SCALE);
  scene.add(person);
  const patch = shadow(1, .77, .55);
  patch.position.y = .04;
  person.add(patch);
  const feet = [{ joint: patch }];

  let contact = 0;
  let mixer, current, fly, ride, glider, tint = '#D2382E';
  const actions = {};
  const fabrics = new Set();
  function setTint(hex) {
    tint = hex;
    for (const fabric of fabrics) fabric.color.set(hex);
  }

  const loader = new GLTFLoader();
  const load = async (id) => {
    const model = await loader.loadAsync('assets/stage/' + id + '.glb');
    model.scene.traverse((part) => {
      if (part.isMesh && part.userData.name?.startsWith('Boot')) {
        feet.push({ joint: part.parent.parent, boot: part });
      }
      if (!part.isMesh) return;
      part.castShadow = part.receiveShadow = true;
      part.material.side = THREE.FrontSide;
      if (part.material.name === 'Livery') fabrics.add(part.material);
    });
    return model;
  };
  // Losing the companion download must still leave a playable walk.
  const ready = Promise.all([load('guide'), load('pip').catch(() => null)]).then(([gltf, pip]) => {
    person.add(gltf.scene);
    ride = gltf.scene.getObjectByName('Ride') || gltf.scene;
    glider = ride.getObjectByName('Glider');
    if (glider) glider.visible = false;
    mixer = new THREE.AnimationMixer(gltf.scene);
    for (const clip of gltf.animations) actions[clip.name] = mixer.clipAction(clip);
    current = actions.idle.play();
    mixer.update(0);
    if (pip) {
      fly = mountPip(ride, gltf.scene.getObjectByName('Doublet'), pip);
      fly(0, 0, false);
    }
    setTint(tint);
    person.visible = true;
  });

  function animate(speed, dt, reducedMotion) {
    if (!mixer) return;
    const pace = Math.abs(speed);
    const gait = !pace ? 'idle' : pace < 2.2 ? 'walk' : 'run';
    const action = actions[gait];
    const firstStep = pace && current === actions.idle;
    if (action !== current) {
      action.reset().setEffectiveWeight(1).play();
      if (gait !== 'idle' && current !== actions.idle) {
        // Match left and right foot phase through a change in stride length.
        const oldCycles = current === actions.walk ? 4 : 7;
        action.time = (current.time * oldCycles % 4) / (gait === 'walk' ? 4 : 7);
      }
      action.crossFadeFrom(current, .16);
      current = action;
    }
    if (pace) action.timeScale = THREE.MathUtils.clamp(pace / speedAtNormalRate[gait], .48, 1.8);
    // Each four-second take has four walking or seven running strides.
    // Read contact from the clip so it follows speed changes and reversals.
    const stepsPerSecond = action === actions.walk ? 2 : 3.5;
    const before = Math.floor(action.time * stepsPerSecond);
    // Finish a blend into idle before freezing a reduced-motion pose.
    mixer.update(reducedMotion && !pace && action.time >= .2 ? 0 : dt);
    if (pace && dt && (firstStep || before !== Math.floor(action.time * stepsPerSecond))) {
      playSound('step' + contact, gait === 'walk' ? .64 : .81);
      contact = (contact + 1) % 4;
    }
    fly?.(pace / RUN, dt, reducedMotion);
  }
  // Fit the leg chains to the slope on foot or the local deck in flight.
  // The contact shadow always stays on the road.
  const inverse = new THREE.Matrix4();
  const ankle = new THREE.Matrix4();
  const riderSpace = new THREE.Matrix4();
  function plant(elevation) {
    const riding = glider?.visible;
    if (riding) {
      ride.updateWorldMatrix(true, false);
      riderSpace.copy(ride.matrixWorld).invert();
    }
    for (const { joint: part, boot } of feet) {
      part.parent.updateWorldMatrix(true, false);
      part.matrixAutoUpdate = false;
      part.updateMatrix();
      const pose = part.matrix.premultiply(part.parent.matrixWorld);
      if (boot) {
        // The GLB anchors the soles at keyframes. Interpolation and the
        // short crossfade between gaits can still pull a toe underground.
        if (riding) pose.premultiply(riderSpace);
        const floor = riding ? 0 : person.position.y;
        boot.parent.updateMatrix();
        boot.updateMatrix();
        const m = ankle.copy(pose).multiply(boot.parent.matrix).multiply(boot.matrix).elements;
        const vertices = boot.geometry.attributes.position;
        let lift = 0;
        for (let i = 0; i < vertices.count; i++) {
          const y = m[1]*vertices.getX(i) + m[5]*vertices.getY(i) + m[9]*vertices.getZ(i) + m[13];
          lift = Math.max(lift, floor-y);
        }
        pose.elements[13] += lift;
      }
      if (boot && riding) pose.premultiply(ride.matrixWorld);
      else onGrade(pose, pose.elements[13]-elevation);
      pose.premultiply(inverse.copy(part.parent.matrixWorld).invert());
    }
  }
  return { person, setTint, ready, animate, plant };
}
