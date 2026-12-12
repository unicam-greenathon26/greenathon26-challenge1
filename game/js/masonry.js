import * as THREE from '../vendor/three.module.min.js';
import { reliefMaps } from './stone.js';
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
  return mesh;
}

// The same four bays underlie the 3D windows and the distant painted houses.
// Lay sandstone or fired clay into the pale plaster between the openings.
export function wallMaterials(map) {
  const { width, height } = map.image;
  const source = map.image.getContext('2d').getImageData(0,0,width,height).data;
  return [{ map }, courses(map, source, false), courses(map, source, true)];
}

function courses(map, source, brick) {
  const { width, height } = map.image;
  const pixels = new Uint8ClampedArray(source.length);
  const relief = new Float32Array(width*height);
  let seed = brick ? 1777 : 5683;
  const random = () => (seed = seed*16807%2147483647)/2147483647;
  const pieces = brick ? 37 : 17;
  const length = width/pieces;
  const rows = brick ? 22 : 11;
  for (let row = 0; row < rows; row++) {
    const y0 = Math.round(row*height/rows), y1 = Math.round((row+1)*height/rows);
    const start = Math.round(row%2 * length/2);
    let x0 = start;
    for (let k = 1; k <= pieces; k++) {
      const x1 = k === pieces ? width + start :
        start + Math.round((k + (random()-.5)*(brick ? .17 : .46))*length);
      const warm = random()-.5;
      const tone = random()-.5;
      const r = brick ? 231 + tone*27 : 242 + tone*18;
      const g = brick ? 203 + tone*29 + 22*warm : 236 + tone*24 + 6*warm;
      const b = brick ? 183 + tone*29 + 25*warm : 226 + tone*27 + 17*warm;
      for (let y = y0; y < y1; y++) {
        const v = Math.min(y-y0, y1-y-1);
        for (let x = x0; x < x1; x++) {
          const i = x & (width-1), pos = (height-y-1)*width+i, old = (y*width+i)*4;
          const weight = Math.max(0, Math.min(1,(source[old]-224)/19));
          const u = Math.min(x-x0,x1-x-1);
          const grain = random()-.5;
          const bevel = Math.min(1, Math.max(0,
            (Math.min(u,v) + .64*grain + .31 - (u+v < 2 ? .4 : 0)) / (brick ? 1.21 : 1.72)));
          relief[pos] = weight * ((brick ? .43 : .86)*bevel + .15*grain);
          const shade = .91 + .09*bevel + grain*.049;
          pixels[pos*4]   = source[old]   * (1-weight) + r*shade*weight;
          pixels[pos*4+1] = source[old+1] * (1-weight) + g*shade*weight;
          pixels[pos*4+2] = source[old+2] * (1-weight) + b*shade*weight;
          pixels[pos*4+3] = 255;
        }
      }
      x0 = x1;
    }
  }
  return reliefMaps(new Uint8Array(pixels.buffer), relief, width, height, map.anisotropy);
}
