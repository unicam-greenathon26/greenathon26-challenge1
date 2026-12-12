import { ground } from './grade.js';
import * as THREE from '../vendor/three.module.min.js';
import { playSound } from './foley.js';

function local(end) {
  const x = Math.sin(end.yaw), z = Math.cos(end.yaw);
  return (side, forward) => [end.x + z*side + x*forward, end.z - x*side + z*forward];
}

// A runner for the illustrated festival, with a white finish line, gold
// stitching and a woven border in the three districts' colours.
function weave(g, width, height) {
  g.fillStyle = '#95332d';
  g.fillRect(0, 0, width, height);
  g.fillStyle = '#bf4938';
  g.fillRect(13, 0, width - 26, height);
  g.fillStyle = '#df6042';
  g.fillRect(87, 0, width - 174, height);
  for (let i = 0; i < width; i += 4) {
    g.fillStyle = i % 12 ? '#fff1be16' : '#42142812';
    g.fillRect(i, 0, 2, height);
  }
  g.fillStyle = '#fff';
  g.fillRect(0, 115, width, 26);
  for (const sign of [-1, 1]) {
    g.save();
    if (sign < 0) { g.translate(width, 0); g.scale(-1, 1); }
    g.fillStyle = '#ffcb68';
    for (const x of [11, 24, 76, 91]) g.fillRect(x, 0, 5, height);
    for (let i = 0; i < 16; i++) {
      const y = i * 64 + 32;
      for (const f of [1, .63]) {
        g.fillStyle = f === 1 ? '#ffdb88' : ['#1e70bb', '#22725a', '#b9332d'][i % 3];
        g.beginPath();
        g.moveTo(52, y - 25*f);
        g.lineTo(52 + 19*f, y);
        g.lineTo(52, y + 25*f);
        g.lineTo(52 - 19*f, y);
        g.fill();
      }
    }
    g.restore();
  }
}

export function finishSquare(scene, paint, end) {
  const map = paint(768, weave, 1024);
  const place = local(end);
  const [x, z] = place(0, 2.85);
  const runner = new THREE.Mesh(new THREE.PlaneGeometry(7.5, 10).rotateX(-Math.PI / 2),
    new THREE.MeshLambertMaterial({ map }));
  runner.position.set(x, ground(x,z)+.061, z);
  runner.rotation.y = end.yaw;
  runner.receiveShadow = true;
  scene.add(runner);
  // Fill the square between the last houses and Santa Maria in Via.
  return [[-30,-6], [-15,-5], [-10,15], [-10,23], [12,22], [11,4],
    [24,5], [27,-1], [27,-12], [13,-18], [-10,-16], [-30,-15]].map(row => place(...row));
}

export function lineFinish(place, end) {
  const spot = local(end);
  for (const sign of [-1, 1]) {
    const row = (name, across, forward, size, offset = 0) => {
      place(name, ...spot(sign * across, forward), end.yaw + offset * sign, size);
    };
    row('Lantern', 4.52, .94, 1.18);
    row('Geranium', 4.18, -.35, 1.44);
    row('Geranium', 5.19, -.04, 1.13);
    row('Orange', 5.58, 4.56, 1.21);
    row('Cypress', 4.96, 7.05, 1.19);
    row('Geranium', 4.32, 3.19, 1.22);
    row('Geranium', 4.18, 5.77, .98);
    row('Lantern', 4, 8.04, 1.11);
    row('Bench', 7.59, 2.98, 1.15, -Math.PI / 2);
    row('Orange', 8, 10.1, 1.25);
    row('Cypress', 6.32, 11.6, 1.07);
  }
  place('Orange', ...spot(3.12, -14.62), end.yaw, 1.13);
  place('Lantern', ...spot(-3.87, -5.77), end.yaw, 1.15);
  place('Geranium', ...spot(4.14, -3.24), end.yaw, 1.08);
}

// Short, finite bursts on crossing the line. A second visit is armed only
// after walking away. All the paper travels in one instanced draw.
export function celebration(scene, end) {
  const count = 132;
  const paper = new THREE.PlaneGeometry(.097, .185, 1, 2);
  const corners = paper.attributes.position;
  for (let i = 0; i < corners.count; i++) {
    corners.setZ(i, Math.abs(corners.getY(i)) * .34);
  }
  paper.computeVertexNormals();
  const shower = new THREE.InstancedMesh(paper, new THREE.MeshStandardMaterial({
    metalness: .12, roughness: .49, side: THREE.DoubleSide,
    emissive: 0x321321, emissiveIntensity: .24,
  }), count);
  shower.name = 'Coriandoli';
  shower.visible = shower.frustumCulled = false;
  shower.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  shower.position.set(end.x, ground(end.x,end.z)+.08, end.z);
  shower.rotation.y = end.yaw;
  scene.add(shower);
  const colors = [0xffc241, 0x39b98b, 0xff6945, 0xffe189, 0x5badff, 0xfffaf0];
  const pose = new THREE.Object3D();
  const rand = i => (Math.sin(i * 35.67) * 2477.33 % 1 + 1) % 1;
  const pieces = Array.from({ length: count }, (_, i) => {
    shower.setColorAt(i, new THREE.Color(colors[(i + Math.floor(i / 6)) % colors.length]));
    return {
      start: .19 + .51 * rand(i) + (i % 3 ? 0 : .72),
      height: 4.86 + 3.42 * rand(i + 245), speed: 1.53 + rand(i + 513),
      dx: .96 + 5.32 * rand(i + 148), dz: 4.12 * rand(i + 1317) - 1.38,
      spin: 3.18 + 5.3 * rand(i + 307),
    };
  });
  let elapsed = 0;
  return (dt, remaining) => {
    if (remaining > 6) {
      shower.visible = false;
      elapsed = 0;
    }
    if (!dt || (!elapsed && remaining > 1.7) || elapsed > 7) return;
    if (!elapsed) playSound('cheer');
    elapsed += dt;
    shower.visible = elapsed <= 7;
    pieces.forEach(({ start, height, speed, dx, dz, spin }, i) => {
      const t = elapsed - start, side = i % 2 ? 1 : -1;
      if (t <= 0) pose.scale.setScalar(0);
      else {
        const flight = 1 - Math.exp(-2.28 * t);
        const turn = spin * t + i;
        const y = .74 + height * flight - speed * t;
        pose.position.set(side * (3.99 - dx * flight) + .21 * Math.sin(turn),
          Math.max(0, y), .45 + dz * flight + .22 * Math.cos(turn * .7));
        pose.rotation.set(turn * .42, turn * side, Math.cos(turn) + turn * .76);
        pose.scale.setScalar(THREE.MathUtils.smoothstep(y, .02, .44));
      }
      pose.updateMatrix();
      shower.setMatrixAt(i, pose.matrix);
    });
    shower.instanceMatrix.needsUpdate = true;
  };
}
