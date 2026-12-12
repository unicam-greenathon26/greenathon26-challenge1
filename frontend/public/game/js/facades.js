import * as THREE from '../vendor/three.module.min.js';

const REACH = 44;

// Position the Blender components on the same bays as the painted backdrop.
// Only build the strips facing open air within sight of the course.
function lineStreet(walls, { at, length, indoors }, church, place) {
  const way = [];
  for (let d = 0; d < length; d += 6) way.push(at(d));
  for (const wall of walls) {
    const { a, dx, dz, nx, nz, len, bays, h, g0, floors, colour, start, upper } = wall;
    const mx = a[0]+dx/2, mz = a[1]+dz/2;
    if (len < 2.15 || Math.hypot(mx-church.mx,mz-church.mz) < .02) continue;
    if (!way.some(p => (p.x-mx)**2+(p.z-mz)**2 < (REACH+len/2)**2 && (p.x-mx)*nx+(p.z-mz)*nz > 0)) continue;
    const size = len/bays;
    const width = size/3.3;
    const storey = (h-g0)/floors;
    const formal = wall.palace || colour === 4 || (colour === 0 && bays >= 6);
    const turn = Math.atan2(nx,nz);
    function add(name, t, y, sx = 1, sy = 1) {
      place(name, a[0]+dx*t, a[1]+dz*t, nx, nz, y, turn, sx, sy);
    }
    let count = 0;
    for (let j = 0; j < bays; j++) {
      const t = (j+.5)/bays;
      if (indoors(a[0]+dx*t+nx*.65, a[1]+dz*t+nz*.65)) continue;
      count++;
      const kind = (start+j)%4;
      add(kind%2 ? 'Bottega' : 'Portone', t, 0, width * (kind === 0 ? .85 : 1), g0/3.6);
      if (size >= 2.62 && (j === 0 || j === bays-1 || formal)) {
        const shift = .36/len;
        if (j === 0) add('Parasta',shift,0,1,g0/3.6);
        add('Parasta',(j+1)/bays-(j === bays-1 ? shift : 0),0,1,g0/3.6);
      }
      if (h <= g0) continue;
      if (j > 0 && (start+j+colour)%4 === 1) add('Applique', j/bays, g0+.28);
      for (let k = 0; k < floors; k++) {
        const y = g0 + (k+.48)*storey;
        const open = (upper+j+2*k+colour)%3 !== 2;
        const name = formal ? 'PalazzoWindow' : open ? 'Finestra' : 'Persiane';
        add(name, t, y, width, storey/3.1);
        if (k === 0 && (formal || open) && (j+colour+start)%3 === 0 && size >= 2.54) {
          add('Balcone',t,y-.313*storey,width,.97);
        }
      }
    }
    if (count) {
      add('Cornice',.5,h-.197,len);
      if (h > g0) add('Fascia',.5,g0,len);
    }
  }
}

export function mountFacades(scene, kit, route, church) {
  const batches = new Map(kit.children.map(item => [item.name, { item, slots: [] }]));
  const prop = new THREE.Object3D();
  lineStreet(route.walls, route, church, (name, x, z, nx, nz, y, turn, sx, sy) => {
    prop.position.set(x,y,z);
    prop.rotation.y = turn;
    prop.scale.set(sx,sy,1);
    prop.updateMatrix();
    batches.get(name).slots.push({ x, z, nx, nz, pose: prop.matrix.clone() });
  });
  // Each design draws in one batch. Hide details facing away from the viewer,
  // beyond the neighbouring block or between the camera and the actor.
  for (const batch of batches.values()) {
    const { item, slots } = batch;
    const mesh = new THREE.InstancedMesh(item.geometry, item.material, slots.length);
    mesh.name = item.name;
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    batch.mesh = mesh;
    batch.extent = item.geometry.boundingBox.max.z + .18;
    const bounds = item.geometry.boundingSphere;
    for (const slot of slots) {
      slot.sphere = bounds.clone().applyMatrix4(slot.pose);
      // Include part of the neighbouring bay for off-camera shadows.
      slot.sphere.radius += 1.65;
    }
    scene.add(mesh);
  }
  const view = new THREE.Frustum(), clip = new THREE.Matrix4();
  const last = new THREE.Vector3(Infinity, Infinity, Infinity);
  const direction = new THREE.Quaternion(), projection = new THREE.Matrix4();
  return camera => {
    if (camera.position.distanceToSquared(last) < .055 &&
        camera.quaternion.angleTo(direction) < .021 &&
        projection.equals(camera.projectionMatrix)) return;
    last.copy(camera.position);
    direction.copy(camera.quaternion);
    projection.copy(camera.projectionMatrix);
    camera.updateMatrixWorld();
    view.setFromProjectionMatrix(clip.multiplyMatrices(projection,camera.matrixWorldInverse));
    const { x: cx, z: cz } = last;
    for (const { mesh, slots, extent } of batches.values()) {
      mesh.count = 0;
      for (const slot of slots) {
        const u = cx-slot.x, v = cz-slot.z;
        if (u*u+v*v > REACH*REACH || u*slot.nx+v*slot.nz <= extent) continue;
        if (!view.intersectsSphere(slot.sphere)) continue;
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
