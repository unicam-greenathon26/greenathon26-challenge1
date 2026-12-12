// Some segments in the street data follow the perimeter of a public square.
// That perimeter can also be the wall of a house. Give the avatar space on
// the pedestrian side without changing the map or the recorded street spans.
export function walkingLine({ route, cum, length, buildings }) {
  const count = Math.ceil(length * 2);
  const step = length / count;
  const clearance = 1.19;
  const cells = new Map();
  const cell = (n) => Math.floor(n / 8);
  const key = (x, z) => x * 65536 + z;
  for (const { p } of buildings) {
    const signed = p.reduce((sum, [x, z], i) => {
      const [u, v] = p[(i + 1) % p.length];
      return sum + x * v - z * u;
    }, 0);
    for (let i = 0; i < p.length; i++) {
      const [x, z] = p[i], [u, v] = p[(i + 1) % p.length];
      const dx = u - x, dz = v - z, len = Math.hypot(dx, dz);
      if (len < .01) continue;
      const out = Math.sign(signed) / len;
      const wall = { x, z, dx, dz, nx: dz * out, nz: -dx * out, len2: len * len };
      for (let a = cell(Math.min(x, u) - clearance); a <= cell(Math.max(x, u) + clearance); a++) {
        for (let b = cell(Math.min(z, v) - clearance); b <= cell(Math.max(z, v) + clearance); b++) {
          const id = key(a, b);
          if (!cells.has(id)) cells.set(id, []);
          cells.get(id).push(wall);
        }
      }
    }
  }

  function displace(x, z) {
    const nearby = cells.get(key(cell(x), cell(z)));
    if (!nearby) return [x, z];
    for (const wall of nearby) {
      const t = Math.max(0, Math.min(1, ((x - wall.x) * wall.dx + (z - wall.z) * wall.dz) / wall.len2));
      const a = x - wall.x - t * wall.dx, b = z - wall.z - t * wall.dz;
      const distance2 = a*a + b*b;
      if (distance2 >= clearance * clearance) continue;
      const distance = Math.sqrt(distance2);
      const scale = clearance - distance;
      x += scale * (distance > .001 ? a / distance : wall.nx);
      z += scale * (distance > .001 ? b / distance : wall.nz);
    }
    return [x, z];
  }

  // At turnarounds separate the outward and return legs of a shared street.
  const offsets = route.map(([x, z], i) => {
    if (!i) return 0;
    const [a, b] = route[i - 1];
    return route.some(([u, v], j) => j && u === a && v === b &&
      route[j - 1][0] === x && route[j - 1][1] === z) ? .65 : 0;
  });
  const distances = [], points = [];
  let i = 1;
  for (let k = 0; k <= count; k++) {
    const s = k * step;
    while (i < cum.length - 1 && s > cum[i]) i++;
    const [x, z] = route[i - 1], dx = route[i][0] - x, dz = route[i][1] - z;
    const t = (s - cum[i - 1]) / (cum[i] - cum[i - 1]);
    const lateral = offsets[i] / Math.hypot(dx, dz);
    distances.push(s);
    points.push(displace(x + dx*t + dz*lateral, z + dz*t - dx*lateral));
  }

  // Ease sharp bends over a few steps, rechecking wall clearance each pass.
  let line = points;
  for (let pass = 0; pass < 18; pass++) {
    line = line.map(([x, z], j) => {
      if (!j || j === count) return [x, z];
      const [ax, az] = line[j - 1], [bx, bz] = line[j + 1];
      return displace((ax + 2*x + bx) / 4, (az + 2*z + bz) / 4);
    });
  }
  return { points: line, distances, step };
}
