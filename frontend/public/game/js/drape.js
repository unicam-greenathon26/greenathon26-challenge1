import { Float32BufferAttribute } from '../vendor/three.module.min.js';
import { along, cuts, level } from './grade.js';

// Split the surfaces at the same lines of constant elevation. Lifting only
// the original corners leaves a long stone triangle poking through a road,
// and moving the texture separately would make the course arrows slide.
export function drape(geometry) {
  const { position: p, uv } = geometry.attributes;
  const source = geometry.index;
  const read = index => {
    const i = source ? source.getX(index) : index;
    const x = p.getX(i), z = p.getZ(i);
    return [x, p.getY(i), z, uv.getX(i), uv.getY(i), along(x,z)];
  };
  const points = [], texels = [];
  function emit(vertex) {
    points.push(vertex[0], vertex[1]+level(vertex[5]), vertex[2]);
    texels.push(vertex[3],vertex[4]);
  }
  function fan(polygon) {
    for (let k = 2; k < polygon.length; k++) {
      emit(polygon[0]);
      emit(polygon[k-1]);
      emit(polygon[k]);
    }
  }

  const count = source ? source.count : p.count;
  for (let i = 0; i < count; i += 3) {
    let right = [read(i), read(i+1), read(i+2)];
    const low = Math.min(right[0][5],right[1][5],right[2][5]);
    const high = Math.max(right[0][5],right[1][5],right[2][5]);
    for (const cut of cuts) {
      if (cut <= low) continue;
      if (cut >= high) break;
      const left = [], rest = [];
      let a = right.at(-1);
      for (const b of right) {
        if ((a[5]-cut)*(b[5]-cut) < 0) {
          const t = (cut-a[5])/(b[5]-a[5]);
          const edge = a.map((v,k) => v+(b[k]-v)*t);
          edge[5] = cut;
          left.push(edge);
          rest.push(edge);
        }
        if (b[5] <= cut) left.push(b);
        if (b[5] >= cut) rest.push(b);
        a = b;
      }
      fan(left);
      right = rest;
    }
    fan(right);
  }

  geometry.setIndex(null);
  geometry.setAttribute('position', new Float32BufferAttribute(points, 3));
  geometry.setAttribute('uv', new Float32BufferAttribute(texels, 2));
  geometry.deleteAttribute('normal');
  geometry.computeVertexNormals();
  return geometry;
}
