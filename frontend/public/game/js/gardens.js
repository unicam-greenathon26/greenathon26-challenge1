import { shadow } from './contact.js';
import { ground, onGrade } from './grade.js';
import * as THREE from '../vendor/three.module.min.js';
import { mountScenery } from './scenery.js';

const REACH = 133;

// A metre per pixel for the distant trees and half a metre for the
// smaller flower beds. On both surveys mask out the streets and plazas.
function survey({ route, buildings, roads }, squares, near) {
  const scale = near ? 2 : 1;
  const reach = near ? 28 : REACH;
  const x = route.map(p => p[0]), z = route.map(p => p[1]);
  const left = Math.floor(Math.min(...x) - reach), top = Math.floor(Math.min(...z) - reach);
  const mask = document.createElement('canvas');
  mask.width = scale * Math.ceil(Math.max(...x) + reach - left);
  mask.height = scale * Math.ceil(Math.max(...z) + reach - top);
  const g = mask.getContext('2d');
  g.scale(scale, scale);
  g.translate(-left, -top);
  g.lineJoin = g.lineCap = 'round';
  function draw(path, width, polygon = false) {
    g.beginPath();
    for (const [x, z] of path) g.lineTo(x, z);
    if (polygon) {
      g.closePath();
      g.fill();
    }
    g.lineWidth = width;
    g.stroke();
  }
  draw(route, 2 * reach);
  g.globalCompositeOperation = 'destination-out';
  draw(route, near ? 10 : 29);
  for (const { p, w } of roads) draw(p, w + (near ? 1 : 6));
  for (const { p } of buildings) {
    draw(p, near ? 9 : 12, true);
    // Each corner in town.js also has a square of paving.
    if (near) for (const [x, z] of p) g.fillRect(x-4.5, z-4.5, 9, 9);
  }
  for (const square of squares) draw(square, near ? 1 : 8, true);
  const { width, height } = mask;
  const { data } = g.getImageData(0, 0, width, height);
  return { left, top, width, height, usable(x, z) {
    const col = Math.floor((x-left)*scale), row = Math.floor((z-top)*scale);
    return col >= 0 && col < width && row >= 0 && row < height &&
      data[4*(row*width+col)+3] === 255;
  } };
}

export function gardenPlots(town, squares) {
  const { left, top, width, height, usable } = survey(town, squares, false);

  let seed = 169;
  const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const plots = [];
  for (let i = 4; i < width - 3; i += 7) {
    for (let j = 4; j < height - 3; j += 7) {
      const col = i + Math.floor(random() * 5) - 2;
      const row = j + Math.floor(random() * 5) - 2;
      const x = col + left, z = row + top;
      if (!usable(x,z)) continue;
      // Break up straight rows with a mix of clearings and taller groves.
      const shade = Math.cos(.083*x) * Math.sin(.131*z);
      if (random() > .53 + .44 * shade) continue;
      const r = random();
      const name = r < .32 ? 'Quercia' : r < .55 ? 'Pino' : r < .78 ? 'Cipresso' : 'Siepe';
      plots.push({ x, z, name, scale: .64 + random() * .52 + .16 * shade, turn: random() * Math.PI * 2 });
    }
  }
  return plots;
}

// Align the clipped beds to the nearest street. Scatter the softer planting
// beyond them. Keep even the outer edges of the stone borders off the road.
export function gardenBeds(town, squares, { at, members }, trees) {
  const { usable } = survey(town, squares, true);
  const borders = [];
  let seed = 814;
  const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  function fit(x, z, turn, name, scale) {
    if (!usable(x,z)) return;
    const rose = name === 'Roseto';
    const radius = scale * (rose ? 1.89 : name === 'Lavanda' ? 1.07 : name === 'Cipresso' ? 1.32 : .89);
    const open = (other, r) => (other.x-x)**2+(other.z-z)**2 >= (r+radius)**2;
    if (borders.some(b => !open(b,b.radius)) || members.some(m => !open(m,m.radius))) return;
    if (trees.some(t => !open(t,(t.name === 'Siepe' ? 2.64 : .55)*t.scale))) return;

    const dx = Math.cos(turn)*scale, dz = -Math.sin(turn)*scale;
    const a = rose ? 1.61 : 1, b = rose ? .981 : .8;
    for (let i = -3; i <= 3; i++) {
      for (let j = -2; j <= 2; j++) {
        const u = a*i/3, v = b*j/2;
        if (!usable(x + dx*u - dz*v, z + dz*u + dx*v)) return;
      }
    }
    borders.push({ x, z, turn, scale, name, radius });
  }
  // Leave the view along the lane open. The taller accents mark the
  // ends of the clipped beds where there is room for a second row.
  for (let d = 14; d < town.length-7; d += 12.36) {
    const { x, z, yaw } = at(d);
    for (const sign of [-1,1]) {
      const u = x + sign*10.4*Math.cos(yaw), v = z - sign*10.4*Math.sin(yaw);
      if (borders.every(b => (b.x-u)**2+(b.z-v)**2 > 54)) {
        fit(u,v,yaw,'Cipresso',.51+.12*Math.sin(d));
      }
    }
  }
  for (let d = 13; d < town.length-6; d += 4.12) {
    const { x, z, yaw } = at(d);
    for (const sign of [-1,1]) {
      const dx = sign*Math.cos(yaw), dz = -sign*Math.sin(yaw);
      for (const width of [7.6, 12.2]) {
        if (width > 10 && Math.cos(d*.59) < -.23) continue;
        fit(x+dx*width, z+dz*width, yaw-Math.PI/2, 'Roseto', .98);
      }
    }
  }
  for (let d = 10; d < town.length-5; d += .63) {
    const { x, z, yaw } = at(d);
    for (const sign of [-1,1]) {
      const reach = sign*(5.68+random()*16);
      const u = x + reach*Math.cos(yaw), v = z - reach*Math.sin(yaw);
      const drift = Math.sin(.271*u)*Math.cos(.376*v);
      if (drift < -.63) continue;
      fit(u,v,random()*6.28,drift > .26 ? 'Lavanda' : 'Papaveri', .72+random()*.58);
    }
  }
  return borders;
}

// A soft patch beneath the canopy survives in shade, including the side
// of the hedge facing away from the sun. All plants share one draw call.
function undergrowth(scene, batches) {
  const size = {
    Quercia: [6, 5], Pino: [5, 5], Cipresso: [3.8, 3.8], Siepe: [7, 4.9],
    Roseto: [6.9, 4.4], Papaveri: [2.4, 1.7], Lavanda: [3.25, 2.34],
  };
  const base = shadow(1,1,.48);
  const contact = new THREE.InstancedMesh(base.geometry.clone().rotateX(-Math.PI/2),
    base.material, batches.reduce((n,b) => n+b.slots.length,0));
  const footprint = new THREE.Matrix4();
  let i = 0;
  for (const { item, slots } of batches) {
    const [w,h] = size[item.name];
    for (const { pose } of slots) {
      footprint.makeScale(w,1,h).premultiply(pose);
      contact.setMatrixAt(i++,onGrade(footprint,-.087));
    }
  }
  scene.add(contact);
}

export function gardens(scene, kit, town, squares, route) {
  const plots = gardenPlots(town, squares);
  const beds = gardenBeds(town, squares, route, plots);
  plots.push(...beds.filter(b => b.name === 'Cipresso'));
  const prop = new THREE.Object3D();
  const close = [], far = [];
  for (const item of kit.children) {
    const flower = ['Roseto', 'Lavanda', 'Papaveri'].includes(item.name);
    const slots = (flower ? beds : plots).filter(slot => slot.name === item.name);
    for (const slot of slots) {
      prop.position.set(slot.x, ground(slot.x,slot.z)-.1, slot.z);
      prop.rotation.y = slot.turn;
      prop.scale.setScalar(slot.scale);
      prop.updateMatrix();
      slot.pose = prop.matrix.clone();
    }
    (flower ? close : far).push({ item, slots });
  }
  undergrowth(scene, [...close, ...far]);
  for (const { slots } of close) {
    for (const { pose } of slots) onGrade(pose,-.1);
  }
  const grove = mountScenery(scene, far, { reach: REACH, margin: 6, step: 1.4, angle: .036 });
  const garden = mountScenery(scene, close, { reach: 52, margin: 2, step: .7, angle: .03 });
  return camera => {
    grove(camera);
    garden(camera);
  };
}
