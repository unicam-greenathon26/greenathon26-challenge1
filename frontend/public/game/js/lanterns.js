import { onGrade } from './grade.js';
import * as THREE from '../vendor/three.module.min.js';
import { falloff } from './contact.js';

// Record the original glTF paint, including the baked shadows. Recalculate
// only the glass from that baseline so walking back exactly restores noon.
export function lightGlass(geo, weight, tint) {
  const { position, color } = geo.attributes;
  const panes = [];
  const paint = new THREE.Float32BufferAttribute(new Float32Array(color.count * 3), 3);
  const point = new THREE.Vector3();
  for (let i = 0; i < color.count; i++) {
    const base = new THREE.Color().fromBufferAttribute(color, i);
    paint.setXYZ(i, base.r, base.g, base.b);
    const scale = weight(point.fromBufferAttribute(position, i), base);
    if (scale) panes.push({ i, base, scale });
  }
  geo.setAttribute('color', paint);
  return intensity => {
    for (const { i, base, scale } of panes) {
      const t = intensity * scale;
      paint.setXYZ(i, base.r + tint[0]*t, base.g + tint[1]*t, base.b + tint[2]*t);
    }
    paint.needsUpdate = true;
  };
}

// A pair of shared soft lights for all visible fixtures. One kisses the
// glass, the other falls across the nearby plaster or paving.
export function lightStreet(scene) {
  const lamps = [
    { mesh: scene.getObjectByName('Applique'), centre: new THREE.Vector3(0, -.444, .798), wall: true,
      base: -.679, top: -.209 },
    { mesh: scene.getObjectByName('Lantern'), centre: new THREE.Vector3(0, 3.34, 0), wall: false,
      base: 3.066, top: 3.619 },
  ].filter(item => item.mesh?.isInstancedMesh);
  let count = 0;
  for (const lamp of lamps) {
    // Only the honey-coloured glass between the two rims catches the light.
    lamp.light = lightGlass(lamp.mesh.geometry, ({ y }, paint) =>
      (Math.abs(y - lamp.base) < .001 || Math.abs(y - lamp.top) < .001) && paint.r > .18,
    [4.5, 1.65, .35]);
    count += lamp.mesh.instanceMatrix.count;
  }
  const plane = new THREE.PlaneGeometry();
  function glow(color) {
    const light = new THREE.InstancedMesh(plane, new THREE.MeshBasicMaterial({
      map: falloff(), color, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    }), count);
    light.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    light.frustumCulled = false;
    light.visible = false;
    scene.add(light);
    return light;
  }
  const halo = glow(0xff9a38), patch = glow(0xff9042);
  const local = new THREE.Matrix4(), pos = new THREE.Vector3(), view = new THREE.Vector3();
  const face = new THREE.Object3D(), pool = new THREE.Object3D();
  let last = 0;
  return (sunset, camera) => {
    const strength = THREE.MathUtils.smoothstep(sunset, .31, .82);
    if (strength !== last) {
      for (const lamp of lamps) lamp.light(strength);
      halo.material.opacity = .64 * strength;
      patch.material.opacity = .39 * strength;
      last = strength;
    }
    halo.visible = patch.visible = strength > 0;
    if (!strength) return;
    let n = 0;
    for (const { mesh, centre, wall } of lamps) {
      if (!mesh.visible) continue;
      for (let i = 0; i < mesh.count; i++) {
        mesh.getMatrixAt(i, local);
        pos.copy(centre).applyMatrix4(local);
        const distance = pos.distanceTo(camera.position);
        if (distance > 42) continue;
        const fade = 1 - THREE.MathUtils.smoothstep(distance, 29, 42);
        view.subVectors(camera.position, pos).normalize();
        face.position.copy(pos).addScaledVector(view, wall ? .26 : .4);
        face.quaternion.copy(camera.quaternion);
        face.scale.setScalar((wall ? 1.98 : 2.64) * fade);
        face.updateMatrix();
        halo.setMatrixAt(n, face.matrix);
        pool.position.set(0, wall ? -.57 : 0, wall ? .043 : 0);
        pool.rotation.x = wall ? 0 : -Math.PI / 2;
        pool.scale.setScalar((wall ? 3.27 : 6.96) * fade);
        pool.updateMatrix();
        pool.matrix.premultiply(local);
        if (!wall) onGrade(pool.matrix, .047);
        patch.setMatrixAt(n++, pool.matrix);
      }
    }
    halo.count = patch.count = n;
    halo.instanceMatrix.needsUpdate = patch.instanceMatrix.needsUpdate = true;
  };
}
