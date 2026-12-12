import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';
import { playSet } from './miniature.js';
import { shadow } from './contact.js';

// The front of the church faces along the footprint's outward normal.
// Use the same named positions for the drawing fallback and HTML markers.
export async function dressTown({ scene, spots, markEdges, reducedMotion }) {
  const { root, mixer } = playSet(await new GLTFLoader().loadAsync('assets/stage/piazza.glb'));
  const church = root.getObjectByName('SanVenanzio');
  const edge = markEdges.basilica;
  church.position.set(edge.mx, 0, edge.mz);
  church.rotation.y = Math.atan2(edge.nx, edge.nz);
  const fire = root.getObjectByName('Bonfire');
  const { x, z } = spots.bonfire;
  fire.position.set(x, .033, z);
  fire.scale.setScalar(1.24);
  const pool = shadow(3.2, 3.2, .79);
  pool.position.y = .017;
  fire.add(pool);
  const light = new THREE.PointLight(0xff8119, 18, 6);
  light.position.set(x, 1.26, z);
  scene.add(root, light);

  return (dt, distance) => {
    root.visible = distance < 145;
    if (root.visible && !reducedMotion) {
      mixer.update(dt);
      light.intensity = 18 + Math.sin(mixer.time * 17) * 2 + Math.sin(mixer.time * 23) * 3;
    }
  };
}
