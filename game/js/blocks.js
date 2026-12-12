import {
  Box3, BufferAttribute, DynamicDrawUsage, Frustum, Matrix4, Vector3,
} from '../vendor/three.module.min.js';

// Streets and walls have one draw per finish, each spanning the whole town.
// Submit only runs of triangles visible to the visitor or the moving sun.
// Preserve submission order for overlapping paving and contact shadows.
export function streetBlocks() {
  const sheets = [];
  // Only for the non-indexed, world-space geometry built in town.js.
  function track(mesh) {
    const geometry = mesh.geometry;
    const points = geometry.attributes.position;
    const runs = [];
    const box = new Box3(), point = new Vector3();
    const Indices = points.count >= 65535 ? Uint32Array : Uint16Array;
    const index = new BufferAttribute(new Indices(points.count), 1).setUsage(DynamicDrawUsage);
    geometry.setIndex(index);
    // Break the run at 48 triangles or a jump to a different block.
    for (let start = 0; start < points.count;) {
      box.makeEmpty();
      let end = start;
      const x = points.getX(start), z = points.getZ(start);
      do {
        for (let i = 0; i < 3; i++) box.expandByPoint(point.fromBufferAttribute(points, end++));
      } while (end < points.count && end-start < 144 &&
               Math.abs(points.getX(end)-x) < 32 && Math.abs(points.getZ(end)-z) < 32);
      runs.push({ start, end, box: box.clone().expandByScalar(.03) });
      start = end;
    }
    sheets.push({ mesh, runs, index });
    return mesh;
  }

  const view = new Frustum(), clip = new Matrix4();
  const previous = new Matrix4(), light = new Matrix4();
  function draw(camera, sun) {
    camera.updateMatrixWorld();
    sun.updateMatrixWorld();
    sun.shadow.updateMatrices(sun);
    clip.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    if (previous.equals(clip) && light.equals(sun.shadow.matrix)) return;
    previous.copy(clip);
    light.copy(sun.shadow.matrix);
    view.setFromProjectionMatrix(clip);
    const shade = sun.shadow.getFrustum();
    for (const { mesh, runs, index } of sheets) {
      let changed = false;
      for (const run of runs) {
        const show = view.intersectsBox(run.box) ||
          (mesh.castShadow && shade.intersectsBox(run.box));
        if (show !== run.visible) {
          run.visible = show;
          changed = true;
        }
      }
      if (!changed) continue;
      let count = 0;
      for (const run of runs) {
        if (!run.visible) continue;
        for (let i = run.start; i < run.end; i++) index.array[count++] = i;
      }
      mesh.geometry.setDrawRange(0, count);
      index.clearUpdateRanges();
      if (count) index.addUpdateRange(0, count);
      index.needsUpdate = true;
    }
  }
  return { track, draw };
}
