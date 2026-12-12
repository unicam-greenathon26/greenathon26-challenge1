// The articulated guide shares its costume and proportions with the book scenes.
import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';

export const WALK = 1.24, RUN = 4.65;
const SCALE = 1.15;
// Contact distance × cycles per second / planted fraction, in world metres.
// These are the foot paths from tools/miniatures/performance.py and walker.py.
const speedAtNormalRate = {
  walk: .59 / .53 * .58 * SCALE,
  run: .82 * 1.75 / .326 * .58 * SCALE,
};

export function createGuide(scene, reducedMotion) {
  const person = new THREE.Group();
  person.visible = false;
  person.scale.setScalar(SCALE);
  scene.add(person);
  const shade = document.createElement('canvas');
  shade.width = shade.height = 64;
  const ctx = shade.getContext('2d');
  const spot = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
  spot.addColorStop(0, '#170c0c99');
  spot.addColorStop(1, '#170c0c00');
  ctx.fillStyle = spot;
  ctx.fillRect(0, 0, 64, 64);
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(1, .77),
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(shade), transparent: true, depthWrite: false }));
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = .04;
  person.add(shadow);

  let mixer, current, tint = '#D2382E';
  const actions = {};
  const fabrics = new Set();
  function setTint(hex) {
    tint = hex;
    for (const fabric of fabrics) fabric.color.set(hex);
  }

  const ready = new GLTFLoader().loadAsync('assets/stage/guide.glb').then((gltf) => {
    gltf.scene.traverse((part) => {
      if (!part.isMesh) return;
      part.castShadow = part.receiveShadow = true;
      part.material.side = THREE.FrontSide;
      if (part.material.name === 'Livery') fabrics.add(part.material);
    });
    person.add(gltf.scene);
    mixer = new THREE.AnimationMixer(gltf.scene);
    for (const clip of gltf.animations) actions[clip.name] = mixer.clipAction(clip);
    current = actions.idle.play();
    mixer.update(0);
    setTint(tint);
    person.visible = true;
  });

  function animate(speed, dt) {
    if (!mixer) return;
    const pace = Math.abs(speed);
    const gait = !pace ? 'idle' : pace < 2.2 ? 'walk' : 'run';
    const action = actions[gait];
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
    // Finish a blend into idle before freezing a reduced-motion pose.
    mixer.update(reducedMotion && !pace && action.time >= .2 ? 0 : dt);
  }
  return { person, setTint, ready, animate };
}
