import * as THREE from '../vendor/three.module.min.js';

let texture;
function falloff() {
  if (!texture) {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 96;
    const ctx = canvas.getContext('2d');
    const ink = ctx.createRadialGradient(48, 48, 0, 48, 48, 48);
    ink.addColorStop(0, '#fff');
    ink.addColorStop(.4, '#ffffff9a');
    ink.addColorStop(1, '#ffffff00');
    ctx.fillStyle = ink;
    ctx.fillRect(0, 0, 96, 96);
    texture = new THREE.CanvasTexture(canvas);
  }
  return texture;
}

const plane = new THREE.PlaneGeometry(1, 1);
export function shadow(width, length, opacity) {
  const mesh = new THREE.Mesh(plane, new THREE.MeshBasicMaterial({
    map: falloff(), color: 0x311a21, transparent: true, depthWrite: false, opacity,
  }));
  mesh.scale.set(width, length, 1);
  mesh.rotation.x = -Math.PI / 2;
  return mesh;
}

// Project soft contact onto the raised surfaces in chapters.py. The main
// directional shadow still follows the light. This one follows the soles.
export function footlights(root, chapter) {
  const level = { corsa: .232, spada: .672 }[chapter] ?? .09;
  const book = chapter === 'camerino' ? .619 : 1.015;
  const contacts = [];
  function follow(part, ground, width, length, height, opacity) {
    const disc = shadow(width, length, opacity);
    contacts.push({ part, disc, ground, height, opacity });
  }
  root.traverse((part) => {
    const name = part.userData.name || '';
    if (name.startsWith('Boot')) follow(part, level, .63, .77, .16, .46);
    if (name.startsWith('Festival guest')) follow(part, level, 1.63, 1.05, 0, .246);
    if (name === 'Pip') follow(part, book, .88, .6, 0, .49);
  });
  for (const { disc } of contacts) root.add(disc);
  return function updateContacts() {
    for (const { part, disc, ground, height, opacity } of contacts) {
      part.getWorldPosition(disc.position);
      const above = Math.max(0, disc.position.y - ground - height);
      disc.material.opacity = opacity * Math.exp(-5 * above);
      disc.position.y = ground;
      if (height) disc.position.z += .06;
    }
  };
}
