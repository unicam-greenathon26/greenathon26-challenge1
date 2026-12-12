import * as THREE from '../vendor/three.module.min.js';
import { drape } from './drape.js';

// Soft contact where sunlight cannot reach under the sill. The real-time
// directional shadow still moves independently as the sun goes down.
export function wallShade(scene, walls) {
  const pos = [], uv = [];
  for (const { a, dx, dz, nx, nz, len } of walls) {
    if (len < .67) continue;
    const reach = Math.min(1.48, len*.84);
    for (const i of [0,1,2,2,1,3]) {
      const t = i%2, d = i < 2 ? 0 : reach;
      pos.push(a[0]+t*dx+d*nx, .043, a[1]+t*dz+d*nz);
      uv.push(t, i < 2 ? 0 : 1);
    }
  }

  const sheet = document.createElement('canvas');
  sheet.width = 4;
  sheet.height = 64;
  const g = sheet.getContext('2d');
  const shadow = g.createLinearGradient(0,0,0,64);
  for (const [t,opacity] of [[0,0],[.45,.055],[.78,.175],[.94,.37],[1,.55]]) {
    shadow.addColorStop(t, 'rgba(58,30,30,' + opacity + ')');
  }
  g.fillStyle = shadow;
  g.fillRect(0,0,4,64);
  const texture = new THREE.CanvasTexture(sheet);
  texture.colorSpace = THREE.SRGBColorSpace;
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  const paint = new THREE.MeshBasicMaterial({
    map: texture, transparent: true, depthWrite: false, side: THREE.DoubleSide,
  });
  paint.forceSinglePass = true;
  const mesh = new THREE.Mesh(drape(geometry),paint);
  mesh.name = 'Masonry contact';
  scene.add(mesh);
}
