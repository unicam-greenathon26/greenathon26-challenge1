import { ground } from './grade.js';
import { stageSounds } from './foley.js';
import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';
import { playSet } from './miniature.js';
import { clockwork } from './dial.js';
import { duomoPose, entrance, palaceDoor, palacePose } from './cavour.js';

function onApproach(scene, id, centre, prepare) {
  let requested = false, set;
  async function load() {
    const asset = await new GLTFLoader().loadAsync(`assets/stage/${id}.glb`);
    set = prepare(asset);
    set.clock?.();
    scene.add(set.building);
  }
  return (dt, point) => {
    const distance = Math.hypot(point.x - centre.x, point.z - centre.z);
    const nearby = distance < 195;
    if (nearby && !requested) {
      requested = true;
      load().catch(error => console.warn(`Using the mapped ${id} only.`, error));
    }
    if (!set) return;
    set.building.visible = nearby;
    if (nearby && dt) {
      set.mixer?.update(dt);
      set.clock?.();
      if (id === 'duomo' && distance < 84) {
        const gain = .78 * (1 - THREE.MathUtils.smoothstep(distance, 14, 84));
        stageSounds(id, set.mixer.time, dt, gain);
      }
    }
  };
}

export function cathedral(scene) {
  return onApproach(scene, 'duomo', entrance, asset => {
    // Keep only the architecture and bell tracks. The owl, plinth and
    // foreground pigeons stay in the tabletop view.
    const building = asset.scene.getObjectByName('Duomo');
    const clip = asset.animations[0];
    clip.tracks = clip.tracks.filter(track => building.getObjectByName(THREE.PropertyBinding.parseTrackName(track.name).nodeName));
    const { mixer } = playSet({ scene: building, animations: [clip] });
    const { x: mx, z: mz, yaw, size } = duomoPose;
    building.position.set(mx, ground(mx,mz)+.046, mz);
    building.rotation.y = yaw;
    building.scale.setScalar(size);
    const choir = new THREE.Mesh(new THREE.BoxGeometry(4.48, 2.366, 1.54),
      new THREE.MeshLambertMaterial({ color: 0xe89977 }));
    choir.castShadow = choir.receiveShadow = true;
    choir.position.set(0, 1.18, -2.39);
    building.add(choir);
    return { building, mixer };
  });
}

export function sanctuary(scene, edge, spot) {
  // The mapped front looks down Via Pieragostini. Nest the back of the
  // miniature in that footprint, with the steps just inside the square.
  return onApproach(scene, 'santamaria', spot, asset => {
    const building = asset.scene.getObjectByName('Santuario');
    building.traverse(part => {
      if (!part.isMesh) return;
      part.castShadow = part.receiveShadow = true;
      part.material.side = THREE.FrontSide;
    });
    building.position.set(edge.mx + edge.nx * .9, ground(edge.mx,edge.mz)+.044, edge.mz + edge.nz * .9);
    building.rotation.y = Math.atan2(edge.nx, edge.nz);
    building.scale.setScalar(4.32);
    return { building, clock: clockwork(building) };
  });
}

export function palace(scene) {
  return onApproach(scene, 'ducale', palaceDoor, asset => {
    const { root: building, mixer } = playSet(asset);
    const { x: cx, z: cz, yaw } = palacePose;
    building.position.set(cx, ground(cx,cz)+.037, cz);
    building.rotation.y = yaw;
    return { building, mixer };
  });
}
