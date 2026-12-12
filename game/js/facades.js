import * as THREE from '../vendor/three.module.min.js';
import { ground } from './grade.js';
import { lightGlass } from './lanterns.js';
import { screening } from './occlusion.js';
import { mountScenery } from './scenery.js';

const REACH = 68;
export const FLOOR = 3.1;

// Position the Blender components on the same bays as the painted backdrop.
// Only build the strips facing open air within sight of the course.
function lineStreet(walls, { at, length, indoors }, church, shops, place) {
  const way = [];
  for (let d = 0; d < length; d += 6) way.push(at(d));
  for (const wall of walls) {
    const { a, dx, dz, nx, nz, len, bays, h, base, g0, floors, colour, start, upper } = wall;
    const mx = a[0]+dx/2, mz = a[1]+dz/2;
    if (len < 2.15 || Math.hypot(mx-church.mx,mz-church.mz) < .02) continue;
    if (!way.some(p => (p.x-mx)**2+(p.z-mz)**2 < (REACH+len/2)**2 && (p.x-mx)*nx+(p.z-mz)*nz > 0)) continue;
    const size = len/bays;
    const width = size/3.3;
    const storey = (h-g0)/floors;
    const formal = wall.palace || colour === 4 || (colour === 0 && bays >= 6);
    const turn = Math.atan2(nx,nz);
    function add(name, t, y, sx = 1, sy = 1) {
      place(name, a[0]+dx*t, a[1]+dz*t, nx, nz, y, turn, sx, sy);
    }
    const level = t => ground(a[0]+dx*t, a[1]+dz*t);
    const pier = t => add('Parasta', t, level(t), 1, (base+g0-level(t))/3.6);
    let count = 0;
    for (let j = 0; j < bays; j++) {
      const t = (j+.5)/bays;
      if (indoors(a[0]+dx*t+nx*.65, a[1]+dz*t+nz*.65)) continue;
      count++;
      const kind = (start+j)%4;
      const foot = level(t);
      // Keep the low shop bays clear of projecting pots. Large arches go
      // on formal façades and smaller brick portals on the side streets.
      let opening;
      if (kind % 2) {
        const flowers = kind === (colour % 2 ? 1 : 3) && !wall.palace;
        const shop = flowers && shops.some(({ x, z }) =>
          Math.abs(a[0]+dx*t-x) < .01 && Math.abs(a[1]+dz*t-z) < .01);
        opening = flowers && !shop ? 'Davanzale' : 'Bottega';
      } else if (formal) {
        opening = kind === 2 ? 'PortaNobile' : 'Portone';
      } else {
        opening = kind === 0 ? 'PortaVerde' : 'Portone';
      }
      add(opening, t, foot, width * (kind === 0 ? .85 : 1), g0/3.6);
      if (size >= 2.62 && (j === 0 || j === bays-1 || formal)) {
        const shift = .36/len;
        if (j === 0) pier(shift);
        pier((j+1)/bays-(j === bays-1 ? shift : 0));
      }
      for (let k = 1; k <= Math.floor((base-foot)/FLOOR); k++) {
        add('Persiane', t, base+g0-(k-.48)*FLOOR, width);
      }
      if (h <= g0) continue;
      if (j > 0 && (start+j+colour)%4 === 1) add('Applique', j/bays, base+g0+.28);
      for (let k = 0; k < floors; k++) {
        const y = base + g0 + (k+.48)*storey;
        const open = (upper+j+2*k+colour)%3 !== 2;
        const name = formal ? 'PalazzoWindow' : open ? 'Finestra' : 'Persiane';
        add(name, t, y, width, storey/FLOOR);
        if (k === 0 && (formal || open) && (j+colour+start)%3 === 0 && size >= 2.54) {
          add('Balcone',t,y-.313*storey,width,.97);
        }
      }
    }
    if (count) {
      add('Cornice',.5,base+h-.197,len);
      if (h > g0) add('Fascia',.5,base+g0,len);
    }
  }
}

// A room keeps the same light when it leaves the frustum and comes back.
// Split just the occupied rooms into three more instanced draws for the
// whole street. Each soft ramp follows the same sunset as the lanterns.
function windowLights(batches) {
  const lamps = [];
  for (const [name, start, tint] of [
    ['Davanzale', .18, [2.28, .81, .1]],
    ['Finestra', .35, [2.92, 1.08, .14]],
    ['PalazzoWindow', .5, [2.67, .86, .062]],
  ]) {
    const source = batches.get(name);
    if (!source) continue;
    const item = source.item.clone();
    item.name += 'Luce';
    item.geometry = item.geometry.clone();
    const low = name === 'Davanzale';
    const light = lightGlass(item.geometry, ({ y, z }, paint) => {
      // Only blue glass between the bars, never the shutter or the frame.
      if (paint.b <= paint.g || paint.g <= paint.r) return 0;
      if (low ? z < .129 || z > .167 : z < .114 || z > .144) return 0;
      return THREE.MathUtils.clamp(1.05 - .46 * Math.abs(y - (low ? 1.45 : -.2)), .4, 1);
    }, tint);
    lamps.push(amount => light(THREE.MathUtils.smoothstep(amount, start, start + .46)));
    const slots = [];
    source.slots = source.slots.filter(slot => {
      const room = Math.round(slot.x * 17 + slot.z * 11 + slot.pose.elements[13] * 5);
      if (Math.abs(room) % 7 > 3) return true;
      slots.push(slot);
      return false;
    });
    batches.set(item.name, { item, slots });
  }
  let last = 0;
  return amount => {
    if (last === amount) return;
    for (const lamp of lamps) lamp(amount);
    last = amount;
  };
}

export function mountFacades(scene, kit, route, church, shops) {
  const batches = new Map(kit.children.map(item => [item.name, { item, slots: [] }]));
  const prop = new THREE.Object3D();
  lineStreet(route.walls, route, church, shops, (name, x, z, nx, nz, y, turn, sx, sy) => {
    prop.position.set(x,y,z);
    prop.rotation.y = turn;
    prop.scale.set(sx,sy,1);
    prop.updateMatrix();
    batches.get(name).slots.push({ x, z, nx, nz, pose: prop.matrix.clone() });
  });
  const lights = windowLights(batches);
  const draw = mountScenery(scene, [...batches.values()], {
    reach: REACH, margin: 1.65, step: .235, angle: .021, screen: screening(route.walls),
  });
  return (camera, sunset) => {
    draw(camera);
    lights(sunset);
  };
}
