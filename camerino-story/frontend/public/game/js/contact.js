import * as THREE from '../vendor/three.module.min.js';

let texture;
export function falloff() {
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
  // The Perch is parented to the top cover. Measure this mesh alone,
  // since its animated children include the entire owl.
  const cover = root.getObjectByName('Perch')?.parent;
  const bound = cover?.userData.name?.startsWith('Bound volume');
  // Older cached models have no separate perch.
  let book = { camerino: .63, archivio: 1.017, palazzo: .447, duomo: .213, rocca: .213, santamaria: .22 }[chapter] ?? 1.015;
  if (bound) {
    if (!cover.geometry.boundingBox) cover.geometry.computeBoundingBox();
    const top = new THREE.Vector3(0, cover.geometry.boundingBox.max.y, 0);
    book = cover.localToWorld(top).y + .0007;
  }
  const contacts = [];
  function follow(part, ground, width, length, height, opacity) {
    const disc = shadow(width, length, opacity);
    contacts.push({ part, disc, ground, height, opacity });
  }
  root.traverse((part) => {
    const name = part.userData.name || '';
    if (name.startsWith('Boot')) follow(part, level, .63, .77, .16, .46);
    if (name.startsWith('Festival guest')) follow(part, level, 1.63, 1.05, 0, .246);
    if (name.startsWith('Piccione')) follow(part, level, .55, .46, 0, .48);
    if (name === 'Pip') follow(part, book, .88, .6, 0, .49);
    if (bound && name.startsWith('Grip')) follow(part, book, .239, .231, 0, .73);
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

// Use the existing animated flame geometry to drive both colour and a small
// luminous halo. The bonfire’s main point light illuminates the surroundings.
export function lightFlame(flame) {
  const { position, color } = flame.geometry.attributes;
  const tone = new THREE.Color();
  const base = new THREE.Color(0xffef99);
  const tip = new THREE.Color(0xfb3c0c);
  for (let i = 0; i < position.count; i++) {
    const height = position.getY(i);
    tone.fromBufferAttribute(color, i)
      .lerp(base, Math.max(0, 1 - height * 1.7))
      .lerp(tip, Math.max(0, height - .52) * 1.86);
    color.setXYZ(i, tone.r, tone.g, tone.b);
  }
  color.needsUpdate = true;
  if (flame.parent.userData.name === 'Bonfire' && flame.scale.y < 1.7) return;
  const sprite = halo(0xff912e, .46);
  sprite.scale.set(2.42, 1.8, 1);
  sprite.position.y = .46;
  flame.add(sprite);
}

export function halo(color, opacity) {
  return new THREE.Sprite(new THREE.SpriteMaterial({
    map: falloff(), color, opacity, transparent: true,
    blending: THREE.AdditiveBlending, depthWrite: false,
  }));
}
