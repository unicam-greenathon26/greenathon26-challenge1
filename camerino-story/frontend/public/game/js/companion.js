import * as THREE from '../vendor/three.module.min.js';
import { playSound } from './foley.js';

const { smoothstep } = THREE.MathUtils;
const tau = 2 * Math.PI;

// Keep the empty rail on the moving doublet. The bird has its own frame so
// footsteps rock the perch without making a flying owl bounce with the guide.
export function mountPip(person, doublet, { scene, animations }) {
  const carrier = scene.getObjectByName('Perch');
  const rail = carrier.clone(false);
  rail.name = 'Rail';
  carrier.parent.add(rail);
  person.add(carrier);
  doublet.add(scene);

  const mixer = new THREE.AnimationMixer(carrier);
  const action = name => mixer.clipAction(THREE.AnimationClip.findByName(animations, name)).play();
  const idle = action('idle');
  const flight = action('flight');
  const relative = new THREE.Matrix4();
  const target = new THREE.Vector3();
  const level = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI);
  let progress = 0, time = 0;

  return function fly(speedRatio, dt, reducedMotion) {
    if (reducedMotion) {
      progress = 0;
      dt = 0;
    }
    const running = Math.min(1, speedRatio);
    const prior = progress;
    progress = THREE.MathUtils.clamp(progress + dt * (speedRatio ? 1.24 : -1.08), 0, 1);
    if (prior < .14 && progress >= .14) playSound('wings', .76);
    if (prior > .77 && progress <= .77) playSound('wings', .5);
    time = (time + dt) % 8;
    const flap = smoothstep(progress, 0, .45);
    idle.setEffectiveWeight(1 - flap);
    flight.setEffectiveWeight(flap);
    flight.timeScale = 1 + .21 * running;
    mixer.update(dt);

    rail.updateWorldMatrix(true, false);
    relative.copy(person.matrixWorld).invert().multiply(rail.matrixWorld);
    relative.decompose(carrier.position, carrier.quaternion, carrier.scale);
    if (!progress) return;

    // Lift out to the side before turning past the brim. Running and stopping
    // mid-takeoff can reverse the same arc without a sudden change of pose.
    const t = tau * time / 8;
    const lift = smoothstep(progress, 0, .91);
    const turn = smoothstep(progress, .18, .89);
    const arc = Math.sin(progress * Math.PI);
    target.set(-.67 + .073 * Math.sin(2 * t), 2 + .09 * Math.sin(3 * t), .4 + .16 * Math.cos(2 * t));
    const pos = carrier.position;
    pos.x += (target.x - pos.x) * lift - .31 * arc;
    pos.y += (target.y - pos.y) * lift + .28 * arc;
    pos.z += (target.z - pos.z) * turn - .15 * arc;
    carrier.quaternion.slerp(level, smoothstep(progress, 0, .46));
    carrier.rotateY(Math.PI * turn + .14 * Math.cos(2 * t) * lift);
    carrier.rotateZ(.18 * arc - .092 * Math.sin(2 * t) * lift);
  };
}
