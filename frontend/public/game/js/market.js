import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';
import { playSet } from './miniature.js';
import { shadow } from './contact.js';

const designs = ['Torrone', 'Libri', 'Pasta', 'Fiori'];

// These are imaginary festival shops. Fit their windows over the arched
// ground-floor bays that face the course, away from the busiest crowds.
export function shopSites({ walls, at, length, indoors, members }) {
  const way = [];
  for (let d = 0; d < length; d += .7) way.push(at(d));
  const possible = [];
  for (const wall of walls) {
    const { a, dx, dz, nx, nz, len, bays, start, g0, palace } = wall;
    const width = len / bays;
    if (palace || width < 2.77 || g0 < 3.46) continue;
    for (let j = 0; j < bays; j++) {
      if ((j + start) % 2 !== 1) continue;
      const t = (j + .5) / bays;
      const x = a[0] + dx*t, z = a[1] + dz*t;
      let index, best = 121;
      for (let i = 0; i < way.length; i++) {
        const d = (way[i].x-x)**2 + (way[i].z-z)**2;
        if (d < best) { best = d; index = i; }
      }
      if (index == null || best < 2.83**2) continue;
      const s = index*.7;
      if (s < 33 || s > length-27) continue;
      const u = way[index].x-x, v = way[index].z-z;
      if (u*nx + v*nz < .74*Math.sqrt(best)) continue;
      const sx = Math.min(1.22, width/3.3);
      if ([-1.21*sx, 0, 1.21*sx].some(offset => [.24,.91,1.66].some(d =>
        indoors(x+nz*offset+nx*d, z-nx*offset+nz*d)))) continue;
      const cx = x+.63*nx, cz = z+.63*nz;
      const radius = Math.hypot(sx*1.22,.64);
      if (members.some(m => (m.x-cx)**2+(m.z-cz)**2 < (m.radius+radius)**2)) continue;
      if (way.some(p => (p.x-cx)**2+(p.z-cz)**2 < (radius+1.01)**2)) continue;
      let blocked = false;
      for (let k = .2; k < .97; k += .12) {
        if (indoors(x+u*k,z+v*k)) { blocked = true; break; }
      }
      if (blocked) continue;
      possible.push({ x, z, nx, nz, sx, sy: g0/3.6, s,
        footprint: { x: cx, z: cz, radius }, score: Math.abs(4.5-Math.sqrt(best)) });
    }
  }

  const sites = [];
  for (const site of possible.sort((a,b) => a.score-b.score)) {
    if (sites.every(other => Math.abs(site.s-other.s) > 22)) sites.push(site);
  }
  sites.sort((a,b) => a.s-b.s);
  sites.forEach((site, i) => { site.design = designs[i % designs.length]; });
  return sites;
}
