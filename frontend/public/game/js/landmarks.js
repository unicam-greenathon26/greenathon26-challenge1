import { ground } from './grade.js';
import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/three/addons/loaders/GLTFLoader.js';
import { playSet } from './miniature.js';

// The snapshot leaves a gap between the nave and the edge of Piazza Cavour.
// Use the two ends of the portico on the piazza polygon as a local frame.
// This addition belongs to the illustrated walk, outside the survey data.
const start = [-405.63, 205.88], end = [-389.56, 223.95];
const span = Math.hypot(end[0] - start[0], end[1] - start[1]);
const nx = (start[1] - end[1]) / span, nz = (end[0] - start[0]) / span;
const x = (start[0] + end[0]) / 2, z = (start[1] + end[1]) / 2;
const local = (right, out) => [x + nz * right + nx * out, z - nx * right + nz * out];
const size = span / 4.65;
export const entrance = { x: x + 1.76 * nx, z: z + 1.76 * nz, y: 7.64 };
// Look between the tops of the towers, behind the pin at the front steps.
export const towers = { x: x - 3.14 * nx, z: z - 3.14 * nz };
export const portico = [local(-12.4, 1.6), local(12.4, 1.6), local(12.4, -16.2), local(-12.4, -16.2)];

function onApproach(scene, id, centre, prepare) {
  let requested = false, set;
  async function load() {
    const asset = await new GLTFLoader().loadAsync(`assets/stage/${id}.glb`);
    set = prepare(asset);
    scene.add(set.building);
  }
  return (dt, point) => {
    const nearby = (point.x - centre.x) ** 2 + (point.z - centre.z) ** 2 < 195 ** 2;
    if (nearby && !requested) {
      requested = true;
      load().catch(error => console.warn(`Using the mapped ${id} only.`, error));
    }
    if (!set) return;
    set.building.visible = nearby;
    if (nearby && dt) set.mixer?.update(dt);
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
    const [mx, mz] = local(0, -2.35);
    building.position.set(mx, ground(mx,mz)+.046, mz);
    building.rotation.y = Math.atan2(nx, nz);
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
    building.castShadow = building.receiveShadow = true;
    building.material.side = THREE.FrontSide;
    building.position.set(edge.mx + edge.nx * .9, ground(edge.mx,edge.mz)+.044, edge.mz + edge.nz * .9);
    building.rotation.y = Math.atan2(edge.nx, edge.nz);
    building.scale.setScalar(4.32);
    return { building };
  });
}

// The photograph of the university shows the palace perpendicular to
// the cathedral. Use the open south-east edge of the mapped square and
// set the model back so the course and both camera approaches remain clear.
const origin = [-383.42, 235.16], corner = [-389.97, 254.02];
const heading = Math.atan2(origin[1] - corner[1], corner[0] - origin[0]);
const right = Math.cos(heading), out = Math.sin(heading);
const court = (x, z) => [origin[0] + x*right + z*out, origin[1] - x*out + z*right];
const [cx, cz] = court(10.49, -7.2);
const [px, pz] = court(14.75, -6.68);
export const palaceDoor = { x: px, z: pz, y: 4.12 };
export const palaceWalls = [
  court(-.15,-.5), court(.53,-.5), court(.53,-7.2), court(21.1,-7.2),
  court(21.1,-9.96), court(34.15,-9.96), court(34.15,4.6),
  court(35.1,4.6), court(35.1,-19), court(-.15,-19),
];
export const forecourt = [
  origin, corner, court(19.1,3.4), court(31.6,3.7),
  court(35.1,4.6), court(35.1,-19), court(0,-19),
];

export function palace(scene) {
  return onApproach(scene, 'ducale', palaceDoor, asset => {
    const { root: building, mixer } = playSet(asset);
    building.position.set(cx, ground(cx,cz)+.037, cz);
    building.rotation.y = heading;
    return { building, mixer };
  });
}
