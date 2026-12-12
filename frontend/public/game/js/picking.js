// Pick the visible face of the miniature, even as the camera and actors move.
// Work in CSS pixels. High-DPI drawing buffers can be much larger than the canvas.
import { Box3, Raycaster, Vector2, Vector3 } from '../vendor/three.module.min.js';

export function makePicker(canvas, camera) {
  const ray = new Raycaster();
  const point = new Vector2();
  const centre = new Vector3();
  const bounds = new Box3(), part = new Box3();
  let meshes, subjects, respond, tap, hint, selection;

  function clear() {
    if (hint) hint.marker.hidden = true;
    meshes = subjects = respond = tap = hint = selection = null;
  }

  function listen(root, names, onPick) {
    clear();
    meshes = [];
    subjects = new Map(names.map(name => [name, []]));
    root.traverse(node => {
      // Let fingers reach through passing confetti, glow and contact shadows.
      if (!node.isMesh || !node.material.depthWrite || node.userData.name?.startsWith('Paper ribbon')) return;
      meshes.push(node);
      for (let group = node; group; group = group.parent) {
        const match = subjects.get(group.userData.name);
        if (match) match.push(node);
      }
    });
    respond = onPick;
    return names.every(name => subjects.get(name).length > 0);
  }

  function follow() {
    if (!hint) return;
    bounds.makeEmpty();
    for (const mesh of hint.parts) {
      const shape = mesh.isSkinnedMesh ? mesh : mesh.geometry;
      if (!shape.boundingBox || mesh.isSkinnedMesh) shape.computeBoundingBox();
      bounds.union(part.copy(shape.boundingBox).applyMatrix4(mesh.matrixWorld));
    }
    bounds.getCenter(centre).project(camera);
    hint.marker.hidden = Math.abs(centre.x) > 1 || Math.abs(centre.y) > 1 || centre.z > 1;
    hint.marker.style.left = (centre.x + 1) * 50 + '%';
    hint.marker.style.top = (1 - centre.y) * 50 + '%';
  }

  function mark(name, marker) {
    if (hint) hint.marker.hidden = true;
    hint = name ? { parts: subjects.get(name), marker } : null;
    follow();
  }

  function hit(x, y, rect) {
    point.set((x - rect.left) / rect.width * 2 - 1, 1 - (y - rect.top) / rect.height * 2);
    ray.setFromCamera(point, camera);
    const closest = ray.intersectObjects(meshes, false)[0];
    for (const [name, parts] of subjects) {
      if (parts.includes(closest?.object)) return { name, point: closest.point };
    }
  }

  canvas.addEventListener('pointerdown', event => {
    selection = null;
    tap = respond && event.isPrimary && !event.button ? event : null;
  });
  const drift = event => Math.hypot(event.clientX - tap.clientX, event.clientY - tap.clientY);
  canvas.addEventListener('pointermove', event => {
    if (tap && (event.pointerId !== tap.pointerId || drift(event) > 8)) tap = null;
  });
  canvas.addEventListener('pointercancel', () => { tap = null; });
  canvas.addEventListener('pointerup', event => {
    if (!tap || tap.pointerId !== event.pointerId || drift(event) > 8) return;
    tap = null;
    // The hem or a page can swing outside the box from a previous tap.
    // Refit once before testing the centre and the four touch offsets.
    for (const mesh of meshes) {
      if (!mesh.isSkinnedMesh) continue;
      mesh.computeBoundingSphere();
      if (mesh.boundingBox) mesh.computeBoundingBox();
    }
    const rect = canvas.getBoundingClientRect();
    const { clientX: x, clientY: y } = event;
    let match = hit(x, y, rect);
    // Let a small finger land just outside the silhouette of a moving part.
    if (!match && event.pointerType !== 'mouse') {
      for (const [dx, dy] of [[0, -10], [0, 10], [-10, 0], [10, 0]]) {
        match = hit(x + dx, y + dy, rect);
        if (match) break;
      }
    }
    selection = { match };
  });
  // Resolve the moving face at release but commit it on click. On touch,
  // the browser can focus the canvas between pointerup and the synthetic
  // click, taking focus back from the newly revealed next-round button.
  canvas.addEventListener('click', () => {
    if (!selection) return;
    const { match } = selection;
    selection = null;
    respond(match?.name, match?.point);
  });

  return { listen, mark, follow, clear };
}
