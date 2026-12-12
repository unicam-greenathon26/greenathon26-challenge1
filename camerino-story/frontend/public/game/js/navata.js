import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';
import { halo, shadow } from './contact.js';
import { playSet } from './miniature.js';

// The interior borrows the town renderer and keeps a single reusable copy
// of the room. No second WebGL context is needed for an inside visit.
export async function makeInterior(renderer) {
  const { root, mixer } = playSet(await new GLTFLoader().loadAsync('assets/stage/navata.glb'));
  const hall = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(63, 1, .05, 54);
  hall.background = new THREE.Color(0xf8e4bf);
  hall.fog = new THREE.FogExp2(0xffcd86, .016);
  hall.add(root, new THREE.HemisphereLight(0xeceaff, 0xf2c8ce, 1.23));
  const day = new THREE.DirectionalLight(0xffe6b3, 1.07);
  day.position.set(-5.4, 8, 3.2);
  day.castShadow = true;
  day.shadow.mapSize.setScalar(matchMedia('(pointer: coarse)').matches ? 512 : 1024);
  Object.assign(day.shadow.camera, { left: -12, right: 12, top: 8, bottom: -7, near: .1, far: 28 });
  day.shadow.camera.updateProjectionMatrix();
  day.shadow.bias = -.0004;
  day.shadow.normalBias = .008;
  hall.add(day);
  const patches = [];
  root.traverse((part) => {
    if (!part.isMesh) return;
    // Keep the vaulted shell out of the side-light shadow map.
    if (part.name === 'Navata' || part.name.startsWith('Chandelier')) part.castShadow = false;
    if (part.name === 'Perch' || part.name.startsWith('Guest') && !part.name.includes('look')) {
      const patch = shadow(1.47, 1.16, .64);
      patch.position.set(part.position.x, .013, part.position.z);
      patches.push(patch);
    }
    if (part.name === 'Pip') {
      const patch = shadow(.66, .35, .63);
      patch.position.copy(part.position);
      patch.position.y += .011;
      part.parent.add(patch);
    }
  });
  hall.add(...patches);
  const glow = halo(0xffcb69, .36);
  glow.position.set(0, 6.17, -13.6);
  glow.scale.set(9.8, 9.8, 1);
  hall.add(glow);
  for (const z of [-8, -1.6, 4.9]) {
    const light = new THREE.PointLight(0xffe6c6, 24, 12);
    light.position.set(.4, 4.08, z);
    hall.add(light);
  }
  const bounce = new THREE.PointLight(0xc2e3ff, 24, 9);
  bounce.position.set(-2.3, 3.8, 6);
  hall.add(bounce);
  const lens = renderer.domElement;
  const stacked = matchMedia('(max-aspect-ratio: 1/1), (max-width: 700px) and (min-height: 500px)');
  let lastWidth, lastHeight, time = 0;
  return {
    frame(dt, still) {
      const w = lens.clientWidth, h = lens.clientHeight;
      if (!w || !h) return;
      if (w !== lastWidth || h !== lastHeight) {
        lastWidth = w;
        lastHeight = h;
        const offset = stacked.matches ? 0 : Math.min(w * .23, 274);
        camera.setViewOffset(w, h, offset, 0, w, h);
      }
      if (!still) {
        time += dt;
        mixer.update(dt);
      }
      camera.position.set(.243 * Math.sin(time * .57), 1.93 + .07 * Math.cos(time * .82), 7 + .48 * Math.cos(time * .48));
      camera.lookAt(0, 2.64, -3.2);
      renderer.render(hall, camera);
    },
  };
}
