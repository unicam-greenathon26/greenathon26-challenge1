import { ground } from './grade.js';
import * as THREE from '../vendor/three.module.min.js';

// The cable sags in the middle. Both top corners of each flag are fixed
// to the same cable curve, so the flags keep their grip as the wind moves.
export function flyColours(scene, { at, length, edge, bannerAt, indoors }) {
  const pos = [], rgb = [], indices = [], moving = [];
  const color = new THREE.Color();
  function point(x, y, z, tint, bend) {
    const index = pos.length / 3;
    pos.push(x, y, z);
    color.set(tint);
    rgb.push(color.r, color.g, color.b);
    if (bend) moving.push({ index: index * 3, ...bend });
    return index;
  }
  function quad(a, b, c, d) {
    indices.push(a, b, c, c, d, a);
  }

  function string(a, b, pairs, sag, width) {
    const dx = b.x - a.x, dz = b.z - a.z, run = Math.hypot(dx, dz);
    const count = Math.max(3, Math.floor(run / width));
    const line = (t) => ({
      x: a.x + t * dx, z: a.z + t * dz,
      y: a.y + t * (b.y - a.y) - 4 * sag * t * (1 - t),
    });
    let last;
    for (let i = 0; i <= count * 2; i++) {
      const { x, y, z } = line(i / (count * 2));
      const n = point(x, y, z, 0x594337);
      point(x, y - .036, z, 0x594337);
      if (i) quad(last, n, n + 1, last + 1);
      last = n;
    }

    for (let i = 0; i < count; i++) {
      const pair = pairs[i % pairs.length];
      const pennant = i % 3 !== 1;
      const height = width * (pennant ? 1.14 : 1.4);
      const flag = (x, y, tone) => {
        const taper = pennant ? 1 - y : .97;
        const t = (i + .5 + x * .407 * taper) / count;
        const q = line(t);
        const fold = .095 * y * Math.cos(i * 3 + x * 2);
        return point(q.x + fold * dz / run, q.y - height * y, q.z - fold * dx / run,
          tone, y && { dx: .21 * y * dz / run, dz: -.21 * y * dx / run, phase: q.x * .6 + q.z * .43 + y * 1.34 });
      };
      for (let half = 0; half < (pennant ? 1 : 2); half++) {
        const left = pennant ? -1 : half - 1, right = pennant ? 1 : half;
        const tone = pair[pennant ? (i % 2) : half];
        let l = flag(left, 0, tone), r = flag(right, 0, tone);
        for (const y of [.48, 1]) {
          const u = flag(left, y, tone), v = flag(right, y, tone);
          quad(l, r, v, u);
          l = u;
          r = v;
        }
      }
    }
  }

  if (edge) {
    // Stretch from the eaves to the lamps, keeping the bell tower clear.
    for (const sign of [-1, 1]) {
      const end = (across, forward, y) => ({
        x: edge.mx + edge.nx * forward + edge.nz * sign * across,
        z: edge.mz + edge.nz * forward - edge.nx * sign * across, y,
      });
      string(end(8.15, 3.64, 10.37), end(9.3, 19.5, 4.27), bannerAt(0), 1.86, 1.03);
      string(end(6.5, 8.55, 4.32), end(9.3, 19.5, 4.27), bannerAt(0), .56, .685);
    }
  }
  for (let d = 34; d < length - 10; d += 27) {
    const p = at(d), c = Math.cos(p.yaw), s = -Math.sin(p.yaw);
    const anchor = (sign) => {
      for (let k = 1.5; k < 13; k += .4) {
        const x = p.x + k * c * sign, z = p.z + k * s * sign;
        if (indoors(x, z)) return { x, z, y: ground(x,z)+6.21 };
      }
    };
    const a = anchor(-1), b = anchor(1);
    if (a && b) string(a, b, bannerAt(d / length), .81, .78);
  }

  const geo = new THREE.BufferGeometry();
  const vertices = new THREE.Float32BufferAttribute(pos, 3);
  geo.setAttribute('position', vertices);
  geo.setAttribute('color', new THREE.Float32BufferAttribute(rgb, 3));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  const cloth = new THREE.MeshLambertMaterial({
    vertexColors: true, side: THREE.DoubleSide, transparent: true, depthWrite: false,
  });
  cloth.forceSinglePass = true;
  // Ease a pennant out as the lens passes directly under it. Reciprocal
  // clip W gives camera depth in this perspective view. The sun still
  // uses the complete geometry for shadows on the paving below.
  cloth.onBeforeCompile = shader => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>', `
      diffuseColor.a *= smoothstep(3.2, 5.8, 1.0 / gl_FragCoord.w);
      #include <opaque_fragment>
    `);
  };
  const mesh = new THREE.Mesh(geo, cloth);
  mesh.receiveShadow = mesh.castShadow = true;
  scene.add(mesh);
  vertices.setUsage(THREE.DynamicDrawUsage);
  let time = 0;
  return (dt) => {
    time += dt * 2.9;
    for (const { index, phase, dx, dz } of moving) {
      const flutter = Math.sin(time + phase) + .27 * Math.sin(2.3 * time + phase * 1.81);
      vertices.array[index] = pos[index] + dx * flutter;
      vertices.array[index + 2] = pos[index + 2] + dz * flutter;
    }
    vertices.needsUpdate = true;
  };
}
