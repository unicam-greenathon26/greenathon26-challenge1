import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';
import { playSet } from './miniature.js';

// The interior borrows the town renderer and keeps a single reusable copy
// of the room. No second WebGL context is needed for an inside visit.
export async function makeInterior(renderer) {
  const { root, mixer } = playSet(await new GLTFLoader().loadAsync('assets/stage/navata.glb'));
  const hall = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(63, 1, .05, 54);
  hall.background = new THREE.Color(0xf8e4bf);
  hall.fog = new THREE.FogExp2(0xffcd86, .016);
  hall.add(root, new THREE.HemisphereLight(0xfffbf3, 0xffc7a0, 1.64));
  for (const z of [-8, -1.6, 4.9]) {
    const light = new THREE.PointLight(0xffe6bc, 28, 12);
    light.position.set(.4, 4.08, z);
    hall.add(light);
  }
  const bounce = new THREE.PointLight(0xd0eaff, 18, 9);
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
