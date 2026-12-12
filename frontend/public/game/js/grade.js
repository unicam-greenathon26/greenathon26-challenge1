// Cross-section of the walk along the town's NE–SW ridge in local metres.
// Adapted from the smoothed GLO-30 samples in tools/miniatures/relief.json.
// The real surface includes rooftops. Ease the climb to about two thirds
// and level the approaches to San Venanzio, Piazza Cavour and the finish.
// Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus
// Defence and Space GmbH 2014-2018 provided under COPERNICUS by the
// European Union and ESA; all rights reserved.
const stations = [
  [30, 0], [52, 1.65], [105, 7.16], [165, 11.42], [221, 16.9], [259, 20.62],
  [315, 27.1], [356, 31.3], [390, 34.04], [411, 35.1], [483, 35.1],
  [514, 37.03], [585, 40.94], [617, 41.56], [720, 41.56], [768, 39.51],
  [818, 36.49], [870, 33.25], [920, 30.17], [946, 29.16], [957, 29],
];

// Round the changes of gradient so a pair of planted boots can straddle
// a station. Each short straight chord is also a cut in the street mesh.
const profile = stations.flatMap(([u, h], i) => {
  const a = stations[i-1], b = stations[i+1];
  const before = a ? (h-a[1])/(u-a[0]) : 0;
  const after = b ? (b[1]-h)/(b[0]-u) : 0;
  if (Math.abs(after-before) < .004) return [[u,h]];
  const span = 5;
  return Array.from({ length: 6 }, (_, j) => {
    const d = 2*span*j/5;
    return [u-span+d, h+before*(d-span)+(after-before)*d*d/(4*span)];
  });
});

export const cuts = profile.map(([along]) => along);
export const along = (x, z) => -.8*x + .6*z;
const grades = profile.map(([u, h], i) => {
  const end = profile[i+1];
  return end ? (end[1]-h)/(end[0]-u) : 0;
});

function interval(u) {
  let lo = 0, hi = cuts.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (cuts[mid] <= u) lo = mid + 1;
    else hi = mid;
  }
  return lo-1;
}

export function level(u) {
  const i = interval(u);
  return i < 0 ? 0 : profile[i][1] + grades[i]*(u-cuts[i]);
}
export const ground = (x, z) => level(along(x,z));

// Shear only the horizontal footprint. Keep verticals, including trees,
// people and lamp posts, upright as the grade changes.
export function onGrade(matrix, offset = 0, influence = 1) {
  const m = matrix.elements;
  const u = along(m[12],m[14]);
  const grade = (level(u+.75)-level(u-.75))/1.5;
  m[13] += (offset + level(u) - m[13])*influence;
  for (const i of [0,4,8]) m[i+1] += influence*grade*along(m[i],m[i+2]);
  return matrix;
}
