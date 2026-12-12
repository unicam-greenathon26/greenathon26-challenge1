import * as THREE from '../vendor/three.module.min.js';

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
  runner.position.set(x, .061, z);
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
