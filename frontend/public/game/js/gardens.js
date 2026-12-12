import { ground } from './grade.js';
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

export function gardens(scene, kit, town, squares) {
  const plots = gardenPlots(town, squares);
  const prop = new THREE.Object3D();
  const batches = kit.children.map(item => {
    const slots = plots.filter(slot => slot.name === item.name);
    for (const slot of slots) {
      prop.position.set(slot.x, ground(slot.x,slot.z)-.1, slot.z);
      prop.rotation.y = slot.turn;
      prop.scale.setScalar(slot.scale);
      prop.updateMatrix();
      slot.pose = prop.matrix.clone();
    }
    return { item, slots };
  });
  return mountScenery(scene, batches, { reach: REACH, margin: 6, step: 1.4, angle: .036 });
}
