import { onGrade } from './grade.js';
import * as THREE from '../vendor/three.module.min.js';
import { falloff } from './contact.js';

// Only the honey-coloured glass between the two rims catches the evening
// light. Preserve the baked shadows and the dark metal frame from Blender.
function glass(mesh, base, top) {
  const geo = mesh.geometry;
  const { position, color } = geo.attributes;
  const panes = [];
  const tint = new THREE.Float32BufferAttribute(new Float32Array(color.count * 3), 3);
  for (let i = 0; i < color.count; i++) {
    const y = position.getY(i);
    const paint = new THREE.Color().fromBufferAttribute(color, i);
    tint.setXYZ(i, paint.r, paint.g, paint.b);
    if ((Math.abs(y - base) < .001 || Math.abs(y - top) < .001) && paint.r > .18) {
      panes.push({ i, paint });
    }
  }
  geo.setAttribute('color', tint);
  return intensity => {
    for (const { i, paint } of panes) {
      tint.setXYZ(i, paint.r + 4.5 * intensity, paint.g + 1.65 * intensity, paint.b + .35 * intensity);
    }
    tint.needsUpdate = true;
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
    lamp.light = glass(lamp.mesh, lamp.base, lamp.top);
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
