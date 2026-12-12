// The articulated guide shares its costume and proportions with the book scenes.
import * as THREE from '../vendor/three.module.min.js';
import { ground, onGrade } from './grade.js';
import { mountPip } from './companion.js';
import { playSound } from './foley.js';
import { shadow } from './contact.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';

export const WALK = 1.24, RUN = 4.65, TAKEOFF = 5.2;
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
  let mixer, current, fly, ride, glider, bank = 0, tint = '#D2382E';
  const actions = {};
  const fabrics = new Set();
  let weights = [], duration = 0, elapsed = 0;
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

  const stepping = action => action === actions.walk || action === actions.run;
  function change(action, snap) {
    // Capture the current weights so cancelling a trip halfway through
    // takeoff can reverse the blend without briefly extending both arms.
    weights = Object.values(actions).filter(a => a.isRunning())
      .map(a => [a, a.getEffectiveWeight()]);
    elapsed = 0;
    duration = snap ? 0 : (action === actions.glide || current === actions.glide) ? .34 : .16;
    if (!action.isRunning()) {
      action.reset().setEffectiveWeight(0).play();
      weights.push([action, 0]);
    }
    if (stepping(action) && stepping(current)) {
      // Preserve left and right foot phase between the two strides.
      const cycles = a => a === actions.walk ? 4 : 7;
      action.time = (current.time * cycles(current) % 4) / cycles(action);
    }
    current = action;
  }

  function blend(dt) {
    if (!weights.length) return;
    elapsed += dt;
    const t = duration ? THREE.MathUtils.smoothstep(elapsed, 0, duration) : 1;
    for (const [action, amount] of weights) {
      action.setEffectiveWeight(THREE.MathUtils.lerp(amount, Number(action === current), t));
      if (t === 1 && action !== current) action.stop();
    }
    if (t === 1) weights = [];
  }

  function animate(speed, dt, reducedMotion, turn = 0, snap = false) {
    if (!mixer) return 0;
    const pace = Math.abs(speed);
    const glide = actions.glide && !reducedMotion && pace > TAKEOFF;
    const gait = !pace ? 'idle' : glide ? 'glide' : pace < 2.2 ? 'walk' : 'run';
    const action = actions[gait];
    const firstStep = pace && current === actions.idle;
    if (action !== current) change(action, reducedMotion && glider?.visible);
    if (reducedMotion || snap) duration = 0;
    blend(dt);
    if (stepping(action)) action.timeScale = THREE.MathUtils.clamp(pace / speedAtNormalRate[gait], .48, 1.8);
    // Each four-second take has four walking or seven running strides.
    // Read contact from the clip so it follows speed changes and reversals.
    const stepsPerSecond = action === actions.walk ? 2 : 3.5;
    const before = Math.floor(action.time * stepsPerSecond);
    // Finish a blend into idle before freezing a reduced-motion pose.
    mixer.update(reducedMotion && !pace && action.time >= .2 ? 0 : dt);
    const spread = glider?.scale.x > .0001 ? glider.scale.x : 0;
    if (glider) glider.visible = spread > 0;
    // The turn rate is signed in the direction the traveller faces.
    // Scale down a coordinated bank to suit the low clearance of a street.
    const lean = -.19 * Math.atan2(pace * turn, 9.81);
    bank = spread ? THREE.MathUtils.damp(bank, THREE.MathUtils.clamp(lean,-.2,.2), 5, dt) : 0;
    patch.scale.set(1+.76*spread, .77+.74*spread, 1);
    patch.material.opacity = .55-.24*spread;
    if (stepping(action) && spread < .2 && dt && (firstStep || before !== Math.floor(action.time * stepsPerSecond))) {
      playSound('step' + contact, gait === 'walk' ? .64 : .81);
      contact = (contact + 1) % 4;
    }
    fly?.(pace / RUN, dt, reducedMotion);
    return spread;
  }
  // Fit the leg chains to the slope on foot or the local deck in flight.
  // The contact shadow always stays on the road.
  const inverse = new THREE.Matrix4();
  const ankle = new THREE.Matrix4();
  const riderSpace = new THREE.Matrix4();
  function plant(elevation) {
    const riding = glider?.visible;
    if (glider) {
      // Pitch the whole rider frame along the hill. The yaw remains on
      // person, so the two differences sample fore-aft and cross slopes.
      const tilt = ride.parent.rotation;
      if (riding) {
        const { x, z } = person.position;
        const u = Math.sin(person.rotation.y)*.5, v = Math.cos(person.rotation.y)*.5;
        const slope = (a,b) => Math.atan(ground(x+a,z+b) - ground(x-a,z-b));
        const w = glider.scale.x;
        tilt.set(-w*slope(u,v),0,w*(slope(v,-u)+bank),'ZXY');
      } else tilt.set(0,0,0);
    }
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
      // During the last few centimetres of landing the sheet is already
      // narrower than the stance. Let each boot take the road slope back.
      const grade = boot && riding ? 1 - THREE.MathUtils.smoothstep(glider.scale.x, 0, .28) : 1;
      if (boot && riding) pose.premultiply(ride.matrixWorld);
      if (grade) onGrade(pose, pose.elements[13]-elevation, grade);
      pose.premultiply(inverse.copy(part.parent.matrixWorld).invert());
    }
  }
  return { person, setTint, ready, animate, plant };
}
