import * as THREE from '../vendor/three.module.min.js';

// Both the architecture and the trees use many copies of a few models.
// Keep one draw per design. A generous sphere also admits nearby shadows.
export function mountScenery(scene, batches, { reach, margin, step, angle, screen }) {
  for (const batch of batches) {
    const { item, slots } = batch;
    const mesh = new THREE.InstancedMesh(item.geometry, item.material, slots.length);
    mesh.name = item.name;
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    batch.mesh = mesh;
    batch.extent = item.geometry.boundingBox.max.z + .18;
    for (const slot of slots) {
      slot.sphere = item.geometry.boundingSphere.clone().applyMatrix4(slot.pose);
      slot.sphere.radius += margin;
    }
    scene.add(mesh);
  }

  const view = new THREE.Frustum(), clip = new THREE.Matrix4();
  const last = new THREE.Vector3(Infinity, Infinity, Infinity);
  const direction = new THREE.Quaternion(), projection = new THREE.Matrix4();
  return camera => {
    if (camera.position.distanceToSquared(last) < step * step &&
        camera.quaternion.angleTo(direction) < angle && projection.equals(camera.projectionMatrix)) return;
    last.copy(camera.position);
    direction.copy(camera.quaternion);
    projection.copy(camera.projectionMatrix);
    camera.updateMatrixWorld();
    view.setFromProjectionMatrix(clip.multiplyMatrices(projection, camera.matrixWorldInverse));
    const hidden = screen?.(camera.position);
    for (const { mesh, slots, extent } of batches) {
      mesh.count = 0;
      for (const slot of slots) {
        const u = last.x - slot.x, v = last.z - slot.z;
        if (u*u + v*v > reach*reach) continue;
        // A wall has a front normal. Hide its fittings from behind, or
        // when they protrude between the guide and the camera on a turn.
        if (slot.nx !== undefined && u*slot.nx + v*slot.nz <= extent) continue;
        if (!view.intersectsSphere(slot.sphere)) continue;
        if (hidden && u*u + v*v > 144 && hidden(slot.sphere)) continue;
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
