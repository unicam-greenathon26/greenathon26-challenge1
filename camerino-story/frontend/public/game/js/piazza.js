import { ground, onGrade } from './grade.js';
import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';
import { playSet } from './miniature.js';
import { openShops, shopSites } from './market.js';
import { mountFacades } from './facades.js';
import { gardens } from './gardens.js';
import { lineFinish } from './finish.js';
import { lightStreet } from './lanterns.js';
import { shadow } from './contact.js';

// The front of the church faces along the footprint's outward normal.
// Use the same named positions for the drawing fallback and HTML markers.
export async function dressTown({ scene, spots, markEdges, town, squares, route }) {
  const { root, mixer } = playSet(await new GLTFLoader().loadAsync('assets/stage/piazza.glb'));
  const templates = root.getObjectByName('Prospetti');
  templates?.removeFromParent();
  const grove = root.getObjectByName('Giardino');
  grove?.removeFromParent();
  const plant = grove && gardens(scene, grove, town, squares, route);
  const church = root.getObjectByName('SanVenanzio');
  const edge = markEdges.basilica;
  const shops = shopSites(route);
  const showFacades = templates && mountFacades(scene, templates, route, edge, shops);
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
  const showFurniture = furnish(root, scene, edge, {
    ...route, members: [...route.members, ...shops.map(site => site.footprint)],
  });
  let showShops;
  // Do not delay the first walk while the four windows arrive.
  openShops(scene, shops).then(draw => { showShops = draw; })
    .catch(error => console.warn('Using the plain arches.', error));
  scene.add(root, light);
  const lights = lightStreet(scene);

  return (dt, distance, point, camera, sunset) => {
    showFurniture(point, camera.position);
    showFacades?.(camera, sunset);
    showShops?.(dt, camera);
    plant?.(camera);
    lights(sunset, camera);
    root.visible = distance < 175;
    if (root.visible && dt) {
      mixer.update(dt);
      light.intensity = 18 + Math.sin(mixer.time * 17) * 2 + Math.sin(mixer.time * 23) * 3;
    }
  };
}

// One shared mesh per design, even along the full 1.3 km route. Rebuild
// the visible instance lists only after the visitor moves a few metres.
function furnish(root, scene, edge, { at, indoors, length, members, pavingAt }) {
  const designs = ['Orange', 'Cypress', 'Geranium', 'Bench', 'Lantern'];
  const placements = Object.fromEntries(designs.map((name) => [name, []]));
  const prop = new THREE.Object3D();
  function place(name, x, z, turn, scale = 1) {
    const space = { Orange: 1.26, Cypress: .76, Lantern: .34, Bench: 1.24, Geranium: .47 }[name];
    if (members.some(m => (m.x - x)**2 + (m.z - z)**2 < (m.radius + space*scale)**2)) return;
    const level = pavingAt(x,z);
    prop.position.set(x, ground(x,z)+level, z);
    prop.rotation.y = turn;
    prop.scale.setScalar(scale);
    prop.updateMatrix();
    const matrix = prop.matrix.clone();
    if (name === 'Bench') onGrade(matrix,level);
    placements[name].push({ x, z, level, matrix });
  }

  // Face the benches into the square and plant along the two sight lines
  // to the church. Leave the compass and the approach to the steps clear.
  const heading = Math.atan2(edge.nx, edge.nz);
  for (const sign of [-1, 1]) {
    const row = (name, across, forward, size, rotation = 0) => {
      const x = edge.mx + edge.nx * forward + edge.nz * across * sign;
      const z = edge.mz + edge.nz * forward - edge.nx * across * sign;
      if (!indoors(x, z)) place(name, x, z, heading + sign * rotation, size);
    };
    row('Cypress', 10.1, 5.3, 1.23);
    row('Orange', 12.2, 7.6, 1.26);
    row('Geranium', 9.84, 6.63, 1.52);
    row('Geranium', 8.53, 6.23, .95);
    row('Lantern', 6.5, 8.55, 1.19);
    row('Geranium', 7.05, 8.89, .93);
    row('Bench', 8.08, 12.8, 1.29, -1.23);
    row('Orange', 8.73, 15.58, 1.31);
    row('Geranium', 7.47, 15.63, 1.32);
    row('Lantern', 9.3, 19.5, 1.18);
    row('Bench', 9.1, 21.8, 1.34, -1.43);
    row('Cypress', 9.1, 24.62, 1.28);
    row('Geranium', 8.01, 24.25, 1.3);
  }

  // The mapped streets squeeze between houses in places. Test each side
  // against the footprints and the neighbouring span before adding a prop.
  const pattern = ['Orange', 'Geranium', 'Lantern', 'Bench', 'Cypress', 'Geranium'];
  for (let k = 0; k < 15; k++) {
    const x = -26 + k * 2.8, z = 19 + 3 * Math.cos(k * 23);
    if (!indoors(x, z)) place(k % 3 ? 'Cypress' : 'Orange', x, z, k * 2, 1 + .43 * Math.sin(k * 7.42));
  }
  // Keep the view through to the five arches open on the bend in
  // Piazza Cavour. Both legs of the bend share this group of planters.
  place('Orange', -393.55, 246.37, -.35, .91);
  place('Cypress', -393.97, 244.91, .21, .89);
  place('Geranium', -394.81, 246.32, .27, 1.12);
  lineFinish(place, at(length));
  let seq = 1;
  for (let d = 14.7; d < length - 10; d += 6.7) {
    const a = at(d);
    for (const sign of [-1, 1]) {
      const kind = pattern[(seq + (sign < 0 ? 2 : 0)) % pattern.length];
      const size = .89 + .12 * Math.cos(d * sign + .52) + (kind === 'Geranium' ? .35 : 0);
      if (d < 30 && sign > 0) continue;
      const offset = sign * (kind === 'Orange' ? 4.1 : 3.21 + .45 * Math.sin(seq * 9));
      const x = a.x + Math.cos(a.yaw) * offset;
      const z = a.z - Math.sin(a.yaw) * offset;
      const r = kind === 'Bench' ? 1.12 : kind === 'Orange' ? 1.36 : .63;
      if (x > -396.7 && x < -389 && z > 242 && z < 249) continue;
      if (indoors(x, z) || indoors(x + r, z) || indoors(x - r, z)
          || indoors(x, z + r) || indoors(x, z - r)) continue;
      const clear = [-3, 3].every((delta) => {
        const b = at(d + delta);
        return (b.x - x) ** 2 + (b.z - z) ** 2 > (r + 1.4) ** 2;
      });
      if (clear) place(kind, x, z, a.yaw - sign * Math.PI / 2, size);
    }
    seq++;
  }

  const batches = designs.map((name) => {
    const sample = root.getObjectByName(name);
    sample.removeFromParent();
    const items = placements[name];
    const mesh = new THREE.InstancedMesh(sample.geometry, sample.material, items.length);
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    mesh.name = name;
    scene.add(mesh);
    const radius = { Orange: 1.74, Cypress: .85, Lantern: .36, Bench: .45, Geranium: .5 }[name];
    return { mesh, items, radius };
  });
  const template = shadow(1, 1, .52);
  const patches = new THREE.InstancedMesh(template.geometry.clone().rotateX(-Math.PI / 2),
    template.material, batches.reduce((all, batch) => all + batch.items.length, 0));
  patches.frustumCulled = false;
  patches.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  scene.add(patches);
  const footprint = new THREE.Matrix4();
  const dimensions = {
    Orange: [2.4, 2.4], Cypress: [2.05, 2.05], Geranium: [1.32, 1.32],
    Bench: [3.4, 1.62], Lantern: [1, 1],
  };
  let px = Infinity, pz = Infinity, cx = Infinity, cz = Infinity;
  return ({ x, z }, camera) => {
    if ((px - x) ** 2 + (pz - z) ** 2 < .36 &&
        (camera.x - cx) ** 2 + (camera.z - cz) ** 2 < .36) return;
    px = x;
    pz = z;
    cx = camera.x;
    cz = camera.z;
    // Keep objects clear of the line of sight as the camera turns a corner.
    const dx = cx - px, dz = cz - pz, lens = dx * dx + dz * dz || 1;
    patches.count = 0;
    for (const { mesh, items, radius } of batches) {
      const [width, depth] = dimensions[mesh.name];
      mesh.count = 0;
      for (const item of items) {
        const u = item.x - x, v = item.z - z;
        const distance = u * u + v * v;
        if (distance > 106 ** 2) continue;
        if (distance < 220) {
          const t = THREE.MathUtils.clamp((u * dx + v * dz) / lens, 0, 1);
          if ((u - t * dx) ** 2 + (v - t * dz) ** 2 < (radius + .76) ** 2) continue;
        }
        mesh.setMatrixAt(mesh.count++, item.matrix);
        footprint.makeScale(width, 1, depth).premultiply(item.matrix);
        // The bench already carries the slope in its frame.
        if (mesh.name === 'Bench') footprint.elements[13] += .012;
        else onGrade(footprint, item.level+.012);
        patches.setMatrixAt(patches.count++, footprint);
      }
      mesh.instanceMatrix.needsUpdate = true;
    }
    patches.instanceMatrix.needsUpdate = true;
  };
}

// Decorative paving follows the square in the local street coordinate system.
// The inlaid compass is a set detail, not a feature in the map data.
export function squarePaving(scene, paint) {
  const tile = paint(1024, (g, n) => {
    g.translate(n / 2, n / 2);
    function ring(r, width, count, palette, angle = 0) {
      const step = Math.PI * 2 / count;
      g.lineWidth = width - 2;
      for (let i = 0; i < count; i++) {
        g.strokeStyle = palette[i % palette.length];
        g.beginPath();
        g.arc(0, 0, r, angle + i * step + .002, angle + (i + 1) * step - .002);
        g.stroke();
      }
    }
    const sandstone = ['#e7c194', '#eed0a6', '#efc99c', '#ebbc8e'];
    const brick = ['#ca7750', '#af583f', '#cb8155', '#d38c60'];
    g.fillStyle = '#8d6447';
    g.beginPath();
    g.arc(0, 0, 496, 0, Math.PI * 2);
    g.fill();
    for (let r = 0; r < 15; r++) {
      const radius = r * 33 + 16;
      const tones = r === 14 || r === 11 || r === 8 ? brick : sandstone;
      ring(radius, 33, (r + 1) * 5, tones, r % 2 * .16);
    }
    ring(330, 47, 64, ['#ae5735', '#f4dbb8']);
    for (let j = 0; j < 16; j++) {
      g.rotate(Math.PI / 8);
      for (const sign of [-1, 1]) {
        g.fillStyle = sign === 1 ? '#c9764a' : '#a5533c';
        g.beginPath();
        g.moveTo(0, 0);
        g.lineTo(sign * 53, -101);
        g.lineTo(0, j % 2 ? -185 : -284);
        g.fill();
      }
    }
    ring(69, 32, 12, sandstone);
  });
  const compass = new THREE.Mesh(new THREE.PlaneGeometry(10.2, 10.2),
    new THREE.MeshLambertMaterial({ map: tile, alphaTest: .5 }));
  compass.position.set(1.7, .044, 1.1);
  compass.rotation.x = -Math.PI / 2;
  compass.receiveShadow = true;
  scene.add(compass);
  return [[[-32.8, -4.8], [-21, -9], [8, -14], [23, -8], [28, 17], [9, 24],
    [-13, 16], [-24.5, 13.1], [-32.8, 11.6]],
  // Extend the illustrated stone apron beneath the lamps and bench.
  [[-392.9, 252.09], [-383.42, 235.16], [-377.4, 240.8], [-382.9, 258.35], [-388.8, 257.3]]];
}
