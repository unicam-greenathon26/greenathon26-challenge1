import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';
import { playSet } from './miniature.js';
import { shadow } from './contact.js';

// The front of the church faces along the footprint's outward normal.
// Use the same named positions for the drawing fallback and HTML markers.
export async function dressTown({ scene, spots, markEdges, reducedMotion }) {
  const { root, mixer } = playSet(await new GLTFLoader().loadAsync('assets/stage/piazza.glb'));
  const church = root.getObjectByName('SanVenanzio');
  const edge = markEdges.basilica;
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
  scene.add(root, light);

  return (dt, distance) => {
    root.visible = distance < 145;
    if (root.visible && !reducedMotion) {
      mixer.update(dt);
      light.intensity = 18 + Math.sin(mixer.time * 17) * 2 + Math.sin(mixer.time * 23) * 3;
    }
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
  return [[[-29, -4], [-21, -9], [8, -14], [23, -8], [28, 17], [9, 24],
    [-13, 16], [-27, 8]]];
}
