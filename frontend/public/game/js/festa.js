import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';
import { playSet } from './miniature.js';
import { shadow } from './contact.js';

const spectators = ['Rosa', 'Teo', 'Lia'];
const colours = ['Sossanta', 'DiMezzo', 'Muralto'];
const separation = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

// The groups are a staged illustration. The road and the width available
// on each side come from the same footprint data as the walking camera.
export function arrangeFestival({ at, indoors, length, streets, line, spots, palace }) {
  const members = [];
  const centre = name => {
    const { from, to } = streets.find(road => road.name === name);
    return (from + to) / 2;
  };
  function position(d, across, forward = 0) {
    const { x, z, yaw } = at(d);
    const dx = Math.sin(yaw), dz = Math.cos(yaw);
    return { x: x + across*dz + forward*dx, z: z - across*dx + forward*dz, yaw };
  }
  function guest(design, place, turn, scale = 1) {
    const flag = colours.includes(design);
    const radius = flag ? .77 : .445 * scale;
    const { x, z } = place;
    if (indoors(x,z) || indoors(x + radius,z) || indoors(x - radius,z) ||
        indoors(x,z + radius) || indoors(x,z - radius)) return;
    if (line.some(([u,v]) => (x-u)**2 + (z-v)**2 < (radius + .76)**2)) return;
    if (members.some(m => separation(m, place) < radius + m.radius + .08)) return;
    if (separation(place, spots.bonfire) < 1.94 || separation(place, spots.sword) < 1.46) return;
    members.push({ x, z, design, yaw: place.yaw + Math.PI + turn, scale, radius, flag });
  }
  // The banner stop is on a bend. Face all three toward the same viewpoint.
  const square = centre('Piazza dei Costanti');
  spots.banners = { ...position(square,-4.7), y: 4.65 };
  for (let i = -1; i <= 1; i++) {
    guest(colours[1+i], position(square,-4.7,2*i), -Math.PI/2, 1.04);
    guest(spectators[1+i], position(square,-3.22,2*i), -Math.PI/2 + i*.27, .91);
  }

  // At the finish the ground continues after the last route sample.
  for (let i = -1; i <= 1; i++) {
    guest(colours[1+i], position(length, i*2.35, 5.91), i*.225, 1.21);
    guest(['Tamburo','Corte','Lia'][1+i], position(length, i*1.52, 4.08), i*.17, 1);
  }
  for (const sign of [-1, 1]) {
    const facing = sign * .997;
    guest('Tamburo', position(24, 4.7, sign*2.45), 1.57 + sign*.25, .97);
    guest(sign > 0 ? 'Teo' : 'Lia', position(24, 2.96, sign*3.13), 1.57 + sign*.22);
    for (const d of [palace, length - 42]) {
      guest(sign > 0 ? 'DiMezzo' : 'Muralto', position(d + 6, sign*2.91), sign*.36);
      guest(sign > 0 ? 'Corte' : 'Tamburo', position(d + 3.82, sign*2.09), facing, 1.06);
      guest('Teo', position(d + 5.47, sign*1.95), facing, .937);
    }
    const race = centre('Via Roma'), parade = centre('Corso Vittorio Emanuele II');
    for (let i = 0; i < 10; i++) {
      const who = spectators[(i + 1 + sign) % 3];
      guest(who, position(race - 1 + 1.658*i, sign*1.69), facing + .19, .864 + .157*Math.sin(i+sign));
      guest(['Tamburo','Corte','Rosa','Lia'][i%4], position(parade + 1.93*i, sign*1.444),
        sign*.561, .879 + .044*Math.sin(i*1.33+sign));
    }
    // Smaller clusters keep the long stretches of the route inhabited.
    for (let d = 49; d < length - 8; d += 37) {
      const n = Math.round(d/37);
      const side = sign * (1.956 + .486 * Math.sin(d));
      guest(spectators[(n+sign+1)%3], position(d,side), facing, .907);
      if (n%2) guest(n%3 ? 'Corte' : 'Tamburo', position(d+1.57,side), facing, .94);
    }
  }
  return members;
}
