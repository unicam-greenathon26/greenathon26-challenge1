import { atmosphere } from './atmosphere.js';
import { ground } from './grade.js';
import * as THREE from '../vendor/three.module.min.js';

const TAU = Math.PI * 2;
const { sin, cos } = Math;

// Painted ridges inspired by the view across the valleys around Camerino.
// They turn with the view, but stay beyond the end of the walk. All bands,
// folds, fields and tiny groups of trees share one vertex-coloured mesh.
function countryside(scene) {
  const pos = [], color = [];
  const palette = new Map();
  function point(a, radius, elevation, tone, shade = 1) {
    if (!palette.has(tone)) palette.set(tone, new THREE.Color(tone));
    const { r, g, b } = palette.get(tone);
    pos.push(radius * sin(a), elevation * radius, radius * cos(a));
    color.push(r * shade, g * shade, b * shade);
  }

  function ridge(r, count, profile, top, base, fold) {
    const step = TAU / count;
    for (let i = 0; i < count; i++) {
      const a = i * step, b = a + step;
      const left = profile(a), right = profile(b);
      // A sloping fold catches the light on one face of each spur.
      const below = (left + right) * .28, tip = a - .051 + .032 * sin(7 * a);
      const side = .95 + .05 * Math.tanh((right - left) * 112) * cos(a);
      point(a, r, left, top, side);
      point(b, r, right, top, side);
      point(tip, r - 9, below, fold, side);
      point(tip, r - 9, below, fold, side);
      point(b, r, right, top, side);
      point(b - .051 + .032 * sin(7 * b), r - 9, (right + profile(b + step)) * .28, fold, side);
      const field = Array.isArray(base) ? base[Math.floor(i / 5) % base.length] : base;
      const next = b - .051 + .032 * sin(7 * b);
      for (const [angle, h] of [[tip, below], [next, (right + profile(b + step)) * .28], [b, 0],
                                [b, 0], [a, 0], [tip, below]]) {
        point(angle, h ? r - 9 : r - 16, h, field, side);
      }
    }
  }

  ridge(517, 400, a => .163 + .035 * sin(5*a) + .022 * sin(9*a + 4)
    + .013 * cos(24*a) + .009 * sin(43*a) + .004 * cos(97*a), 0xb5c9db, 0xffecdc, 0xe7d9d4);
  ridge(441, 272, a => .107 + .033 * cos(4*a + 1) + .02 * sin(15*a)
    + .005 * sin(37*a), 0x87a9b5, 0xc3cdb3, 0xb0c3bc);

  const near = a => .054 + .018 * sin(8*a + 3) + .012 * cos(14*a);
  ridge(342, 160, near, 0x91aa89, [0xb6bf84, 0x9cb583, 0xd1bb7b, 0xa2b77f], 0x94b17f);
  for (let group = 0; group < 43; group++) {
    for (let i = 0; i < 5; i++) {
      const a = group * TAU / 43 + .047 * sin(group * 11) + i * .009;
      const h = near(a) - .0025, tall = .017 + .01 * sin(5 * i + group);
      const tone = i % 2 ? 0x709786 : 0x83a18b;
      for (const sign of [-1, 1]) {
        point(a, 340, h, tone);
        point(a + sign * .0042, 340, h, tone);
        point(a, 340, h + tall, tone, 1.15);
      }
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(color, 3));
  const hills = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({
    vertexColors: true, fog: false, side: THREE.DoubleSide,
  }));
  scene.add(hills);
  return hills;
}

export function horizon(scene, sun, fill, direction) {
  const sky = atmosphere(scene, direction);
  const hills = countryside(scene);
  // The route covers a whole festival day. Tint the miniature at the
  // finish by distance, so revisiting a stop restores the same lighting.
  const day = [sun.color, fill.color, fill.groundColor, hills.material.color];
  const key = sun.intensity, bounce = fill.intensity;
  const noon = day.map(color => color.clone());
  const evening = [0xffb05e, 0xcbd6ff, 0xffb693, 0xffc7ba].map(c => new THREE.Color(c));
  let last = 0;
  return (dt, p, progress) => {
    const sunset = THREE.MathUtils.smoothstep(progress, .77, .98);
    if (sunset !== last) {
      day.forEach((color, i) => color.lerpColors(noon[i], evening[i], sunset));
      sun.intensity = THREE.MathUtils.lerp(key, 3.84, sunset);
      fill.intensity = THREE.MathUtils.lerp(bounce, 2.055, sunset);
      last = sunset;
    }
    hills.position.set(p.x, ground(p.x,p.z), p.z);
    sky(dt, progress, sunset);
    return sunset;
  };
}
