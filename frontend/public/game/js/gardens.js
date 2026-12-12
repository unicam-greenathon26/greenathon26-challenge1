import * as THREE from '../vendor/three.module.min.js';

const REACH = 133;

// A metre per pixel is enough to place distant trees. Remove the paved
// ground and a safety margin from a belt along the streets in one pass.
export function gardenPlots({ route, buildings, roads }, squares) {
  const x = route.map(p => p[0]), z = route.map(p => p[1]);
  const left = Math.floor(Math.min(...x) - REACH), top = Math.floor(Math.min(...z) - REACH);
  const mask = document.createElement('canvas');
  mask.width = Math.ceil(Math.max(...x) + REACH - left);
  mask.height = Math.ceil(Math.max(...z) + REACH - top);
  const g = mask.getContext('2d');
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
  draw(route, 2 * REACH);
  g.globalCompositeOperation = 'destination-out';
  draw(route, 29);
  for (const { p, w } of roads) draw(p, w + 6);
  for (const { p } of buildings) draw(p, 12, true);
  for (const square of squares) draw(square, 8, true);
  const { data } = g.getImageData(0, 0, mask.width, mask.height);

  let seed = 169;
  const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const plots = [];
  for (let i = 4; i < mask.width - 3; i += 7) {
    for (let j = 4; j < mask.height - 3; j += 7) {
      const col = i + Math.floor(random() * 5) - 2;
      const row = j + Math.floor(random() * 5) - 2;
      if (data[4 * (row * mask.width + col) + 3] < 255) continue;
      const x = col + left, z = row + top;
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
  const batches = kit.children.map(({ name, geometry, material }) => {
    const slots = plots.filter(slot => slot.name === name);
    const mesh = new THREE.InstancedMesh(geometry, material, slots.length);
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    mesh.name = name;
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    for (const slot of slots) {
      prop.position.set(slot.x, -.1, slot.z);
      prop.rotation.y = slot.turn;
      prop.scale.setScalar(slot.scale);
      prop.updateMatrix();
      slot.pose = prop.matrix.clone();
      slot.sphere = geometry.boundingSphere.clone().applyMatrix4(slot.pose);
      slot.sphere.radius += 6;
    }
    scene.add(mesh);
    return { mesh, slots };
  });

  const view = new THREE.Frustum(), clip = new THREE.Matrix4();
  const last = new THREE.Vector3(Infinity, Infinity, Infinity);
  const direction = new THREE.Quaternion(), projection = new THREE.Matrix4();
  return camera => {
    if (camera.position.distanceToSquared(last) < 2 &&
        camera.quaternion.angleTo(direction) < .036 && projection.equals(camera.projectionMatrix)) return;
    last.copy(camera.position);
    direction.copy(camera.quaternion);
    projection.copy(camera.projectionMatrix);
    camera.updateMatrixWorld();
    view.setFromProjectionMatrix(clip.multiplyMatrices(projection, camera.matrixWorldInverse));
    for (const { mesh, slots } of batches) {
      mesh.count = 0;
      for (const slot of slots) {
        if ((slot.x - last.x)**2 + (slot.z - last.z)**2 > REACH**2 || !view.intersectsSphere(slot.sphere)) continue;
        mesh.setMatrixAt(mesh.count++, slot.pose);
      }
      mesh.visible = mesh.count > 0;
      if (mesh.visible) {
        mesh.instanceMatrix.clearUpdateRanges();
        mesh.instanceMatrix.addUpdateRange(0, mesh.count*16);
        mesh.instanceMatrix.needsUpdate = true;
      }
    }
  };
}
