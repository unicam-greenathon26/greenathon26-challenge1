// Both the festival walk and the six dioramas use the Blender set timeline.
import * as THREE from '../vendor/three.module.min.js';
import { lightFlame } from './contact.js';

export function playSet({ scene: root, animations }) {
  const glow = new THREE.MeshBasicMaterial({ vertexColors: true });
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const emissive = obj.material.name === 'Light';
    obj.castShadow = obj.receiveShadow = !emissive;
    // These few flexible sheets change silhouette well beyond their rest pose.
    if (obj.isSkinnedMesh) obj.frustumCulled = false;
    if (emissive) {
      obj.material = glow;
      if (obj.userData.name?.startsWith('Flicker')) lightFlame(obj);
    }
    else obj.material.side = THREE.FrontSide;
  });
  // glTF reuses each time array across many joints. Move the first
  // Blender frame to t=0 once per shared buffer, preserving the offsets.
  const clip = animations[0];
  const start = Math.min(...clip.tracks.map((track) => track.times[0]));
  const shifted = new Set();
  for (const track of clip.tracks) {
    if (!shifted.has(track.times)) track.shift(-start);
    shifted.add(track.times);
  }
  clip.resetDuration();
  const mixer = new THREE.AnimationMixer(root);
  const action = mixer.clipAction(clip).play();
  mixer.update(0);
  return { root, mixer, action };
}
