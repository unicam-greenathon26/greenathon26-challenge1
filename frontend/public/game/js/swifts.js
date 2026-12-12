import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';
import { ground } from './grade.js';
import { playSet } from './miniature.js';

// Separate rings outside the towers. The birds gain a few metres of height
// in each turn. The small differences in speed loosen the group over time.
const paths = [
  // radius, heading offset, angular speed, wing phase, scale
  [42, -.30, .218, 1.63, 4.2],
  [46, -.44, .236, 4.16, 3.9],
  [49, -.62, .205, .18, 4.8],
  [52, -.71, .223, 6.05, 4.2],
  [56, -.88, .192, 3.33, 4.35],
];

export async function circling(scene, spots) {
  const { scene: bird, animations } = await new GLTFLoader().loadAsync('assets/stage/swift.glb');
  // The cathedral's tall paired towers need the highest circuit. Keep
  // each centre over a fixed point even while the viewer is walking.
  const orbit = ({ x, z }, height, angle) => ({ x, z, y: ground(x,z) + height, angle });
  const squares = [
    orbit(spots.basilica, 37.9, .40),
    orbit(spots.duomo, 43, -2.28),
    orbit(spots.santamaria, 35.6, 2.79),
  ];
  const flock = paths.map(([r, angle, rate, phase, size]) => {
    const { root, mixer } = playSet({ scene: bird.clone(), animations });
    root.name = 'Swift';
    root.visible = false;
    root.traverse(ob => { ob.castShadow = ob.receiveShadow = false; });
    scene.add(root);
    return { root, mixer, r, angle, rate, phase, size };
  });

  // One cast serves all three distant squares. Reposition only when the
  // previous group is completely lost in the haze.
  let time = 0;
  return (dt, camera) => {
    time += dt;
    const eye = camera.position;
    const town = squares.find(p => (p.x-eye.x)**2 + (p.z-eye.z)**2 < 209**2);
    for (const { root, mixer, r, angle, rate, phase, size } of flock) {
      if (!town) { root.visible = false; continue; }
      const a = angle + town.angle + time*rate;
      const lift = 2*a + phase;
      root.position.set(town.x + r*Math.cos(a), town.y + 2.4*Math.sin(lift), town.z + r*Math.sin(a));
      const distance = root.position.distanceTo(eye);
      root.visible = distance < 149;
      if (!root.visible) continue;
      // The exported nose points along +Z. Aim it tangent to the rising
      // arc and lean into the turn using the centripetal acceleration.
      root.rotation.set(-Math.atan2(4.8*Math.cos(lift),r), -a, Math.atan(r*rate*rate/9.81), 'YXZ');
      root.scale.setScalar(size * (1 - THREE.MathUtils.smoothstep(distance, 109, 149)));
      mixer.setTime(time + phase);
    }
  };
}
