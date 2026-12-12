// The page joints stay bound to the archive's Blender action. Borrow
// the book while the reader is open, preserving the stage and its clock.
import * as THREE from '../vendor/three.module.min.js';

export function makeDesk({ root, mixer }, renderer, environment, small) {
  const book = root.getObjectByName('Open_book');
  if (!book) return null;
  const { parent } = book;
  const position = book.position.clone(), rotation = book.quaternion.clone();
  const returnTime = mixer.time;
  const scene = new THREE.Scene();
  scene.environment = environment;
  scene.environmentIntensity = .46;
  const camera = new THREE.PerspectiveCamera(26, 1, .1, 25);
  const lamp = new THREE.DirectionalLight(0xffedce, environment ? 1.21 : 1.61);
  lamp.position.set(-2.2, 4, 1.8);
  lamp.castShadow = true;
  lamp.shadow.mapSize.setScalar(small ? 1024 : 2048);
  Object.assign(lamp.shadow.camera, { left: -1.96, right: 1.96, bottom: -1.96, top: 1.96, near: .5, far: 9 });
  lamp.shadow.camera.updateProjectionMatrix();
  lamp.shadow.radius = .17;
  lamp.shadow.normalBias = .002;
  lamp.shadow.bias = -.00012;
  const rim = new THREE.DirectionalLight(0xffe0b0, .48);
  rim.position.set(1, 2.3, -3.4);
  scene.add(lamp, rim, new THREE.HemisphereLight(0xf1f6ff, 0xcbacbc, environment ? .547 : 1.07), book);
  book.position.set(0, -.253, 0);
  book.quaternion.identity();

  // Match spreads.py. Include the raised corners throughout both turns.
  const canvas = renderer.domElement;
  let redraw = true, last = -1;
  function resize() {
    const w = canvas.clientWidth || 1, h = canvas.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    const frame = Math.max(3.48 / camera.aspect, 3.48 * 880 / 1440);
    const d = frame / (2 * Math.tan(camera.fov * Math.PI / 360));
    const pitch = 75 * Math.PI / 180;
    camera.position.set(0, .05 + d*Math.sin(pitch), d*Math.cos(pitch));
    camera.lookAt(0, .05, 0);
    camera.updateProjectionMatrix();
    redraw = true;
  }

  return {
    resize,
    draw(progress) {
      if (!redraw && progress === last) return;
      // Skip the quiet holds between the two outward turns in films.LEAVES.
      const frame = progress <= 1 ? 2 + 28*progress : 34 + 27*(progress-1);
      mixer.setTime(frame / 24);
      renderer.render(scene, camera);
      last = progress;
      redraw = false;
    },
    close() {
      parent.add(book);
      book.position.copy(position);
      book.quaternion.copy(rotation);
      mixer.setTime(returnTime);
      lamp.shadow.dispose();
    },
  };
}
