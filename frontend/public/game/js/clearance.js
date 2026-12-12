// Footprints for furniture placement and for the street camera. A local
// index keeps both queries independent of the total size of the town.
const cell = x => Math.floor(x / 8);
const id = (x, z) => x*65536 + z;
const RADIUS = 14;  // longest camera arm, including clearance at the lens

function index(cells, item, x0, x1, z0, z1) {
  for (let x = cell(x0); x <= cell(x1); ++x) {
    for (let z = cell(z0); z <= cell(z1); ++z) {
      const key = id(x, z);
      if (!cells.has(key)) cells.set(key, []);
      cells.get(key).push(item);
    }
  }
}

export function streetClearance(buildings) {
  const plots = new Map(), walls = new Map();
  for (const { p } of buildings) {
    const xs = p.map(q => q[0]), zs = p.map(q => q[1]);
    index(plots, p, Math.min(...xs), Math.max(...xs), Math.min(...zs), Math.max(...zs));
    for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
      const [x, z] = p[j], [u, v] = p[i];
      index(walls, { x, z, u, v },
        Math.min(x,u)-RADIUS, Math.max(x,u)+RADIUS,
        Math.min(z,v)-RADIUS, Math.max(z,v)+RADIUS);
    }
  }

  function indoors(x, z) {
    const nearby = plots.get(id(cell(x), cell(z)));
    if (!nearby) return false;
    for (const p of nearby) {
      let hit = false;
      for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
        const [a, b] = p[i], [u, v] = p[j];
        if ((b > z) !== (v > z) && x < (u - a) * (z - b) / (v - b) + a) hit = !hit;
      }
      if (hit) return true;
    }
    return false;
  }

  // Clip wall segments against a strip from the guide to the camera.
  // Local coordinates are depth along that strip and distance to its side.
  // Sampling a few rays instead would miss the tip of a sharp corner.
  function reach(x, z, yaw, limit, width = .39) {
    const nearby = walls.get(id(cell(x), cell(z)));
    if (!nearby) return limit;
    const dx = -Math.sin(yaw), dz = -Math.cos(yaw);
    let depth = limit + width;
    for (const wall of nearby) {
      const ax = wall.x - x, az = wall.z - z, bx = wall.u - x, bz = wall.v - z;
      const a = ax*dz - az*dx, b = bx*dz - bz*dx;
      if ((a > width && b > width) || (a < -width && b < -width)) continue;
      let da = ax*dx + az*dz, db = bx*dx + bz*dz;
      if ((da >= depth && db >= depth) || (da < 0 && db < 0)) continue;
      const slope = b !== a ? (db - da) / (b - a) : 0;
      if (Math.abs(a) > width) da += (Math.sign(a)*width - a) * slope;
      if (Math.abs(b) > width) db += (Math.sign(b)*width - b) * slope;
      if (da >= 0 || db >= 0) depth = Math.min(depth, da, db);
    }
    return Math.max(.46, depth - width);
  }
  return { indoors, reach };
}
