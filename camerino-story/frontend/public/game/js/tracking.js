// Fit a continuous camera path along the walking line once, when the
// street opens. The same curve can then be played at any pace, either way.
const BINS = 72;
const ANGLE = 2 * Math.PI / BINS;
const ARM = 9.6;
const CRUISE = 20;  // fast travel in metres per second
const at = (data, i) => data[Math.max(0, Math.min(i, data.length - 1))];

function bearings(points, reach) {
  // At each half-metre, score views around the guide at five-degree
  // intervals. Prefer a long view along the last few metres of road.
  // Remember the best predecessor for each option. Only adjacent angles
  // can connect, so a good view never demands an instant cut at a corner.
  const path = new Uint8Array(points.length * BINS);
  let cost = new Float64Array(BINS), next = new Float64Array(BINS);
  for (let k = 0; k < points.length; k++) {
    const [x,z] = points[k], [u,v] = at(points,k-9), [a,b] = at(points,k+1);
    const forward = Math.atan2(a-u, b-v);
    for (let i = 0; i < BINS; i++) {
      const left = (i+BINS-1) % BINS, right = (i+1) % BINS;
      const best = cost[left] < cost[right] ? left : right;
      const turn = cost[best]+.12 < cost[i];
      const yaw = i*ANGLE;
      const loss = 1 - reach(x,z,yaw,ARM,.57)/ARM;
      path[k*BINS+i] = turn ? best : i;
      next[i] = (turn ? cost[best]+.12 : cost[i]) + 1-Math.cos(forward-yaw) + 2*loss*loss;
    }
    [cost, next] = [next, cost];
  }
  // Recover the best complete shot and unwrap angles across north.
  let bin = cost.indexOf(Math.min(...cost));
  let angle = bin*ANGLE;
  const result = new Float64Array(points.length);
  for (let k = points.length - 1; k >= 0; k--) {
    result[k] = angle;
    const prev = path[k*BINS + bin];
    if (bin !== prev) angle += prev === (bin+1) % BINS ? ANGLE : -ANGLE;
    bin = prev;
  }
  return result;
}

function soften(values, radius) {
  return values.map((value, i) => {
    for (let j = 1; j <= radius; j++) value += at(values,i-j) + at(values,i+j);
    return value / (radius*2+1);
  });
}

// Approach constraints progressively from both directions.
function ramp(values, delta) {
  for (let k = 1; k < values.length; k++) values[k] = Math.min(values[k], values[k-1]+delta);
  for (let k = values.length - 2; k >= 0; k--) values[k] = Math.min(values[k], values[k+1]+delta);
  return values;
}

// Bring the lens closer as a visitor turns to look across the street.
// A wall that blocks a partial turn limits the entire sweep. The arm is
// shortened in proportion to the input, so solve for the largest turn
// that gives the necessary shortening before reaching each obstruction.
const CLOSE = 4.2;
function sideways(points, yaw, distance, step, reach, side) {
  const turn = yaw.map((heading, k) => {
    const [x,z] = points[k], back = distance[k];
    const increment = 1.25/20;
    let limit = 1.25;
    for (let angle = increment; angle <= limit; angle += increment) {
      const room = reach(x,z,heading + side*angle,back,.51);
      if (room <= CLOSE) return angle - increment;
      if (room < back) limit = Math.min(limit, (angle - .5*increment)*(back-CLOSE)/(back-room));
    }
    return limit;
  });
  ramp(turn, .125*step);
  return soften(turn,3).map((average, k) => Math.min(average, turn[k]));
}

export function tracking(points, step, reach) {
  const yaw = soften(soften(bearings(points, reach), 3), 3);
  // Keep a little extra room along the arm as the lens sweeps an arc
  // between samples. Full-length views remain unchanged on open streets.
  const distance = yaw.map((angle, k) => reach(...points[k], angle, ARM+.15, .5)-.15);
  ramp(distance, .37*step);
  const left = sideways(points, yaw, distance, step, reach, -1);
  const right = sideways(points, yaw, distance, step, reach, 1);
  // Cap the turn rate during fast travel. Limiting the change of squared
  // speed over distance gives constant acceleration into and out of bends.
  const pace = yaw.map((angle, k) => {
    const turn = Math.max(.001, Math.abs(angle - at(yaw,k-1)), Math.abs(angle - at(yaw,k+1)));
    return Math.min(CRUISE, 1.5*step/turn) ** 2;
  });
  ramp(pace, 2*16*step);
  return (s, pan = 0, far = ARM) => {
    const t = Math.max(0, Math.min(s/step, points.length-1));
    const i = Math.min(Math.floor(t), points.length-2);
    const read = data => data[i] + (t-i)*(data[i+1]-data[i]);
    const back = Math.min(far, read(distance));
    return {
      yaw: read(yaw) + pan * read(pan < 0 ? left : right),
      back: back + Math.abs(pan)*(CLOSE-back),
      speed: Math.sqrt(read(pace)),
    };
  };
}

const clamp = (x, bound) => Math.min(bound, Math.max(-bound, x));

// A landmark may face across the street or back toward the start. Sweep
// the arc from the current view, allowing for the guide moving under it.
// Pull in ahead of obstructions instead of cutting as a wall reaches us.
export function orbit({ bearing, back, s }, turn, length, dt, speed, at, reach) {
  const corner = Math.abs(turn) > dt*2.1;
  const rate = corner ? Math.min(1.85, 10.8/back) : 2.1;
  const change = clamp(turn, dt*rate);
  let desired = length;
  if (corner) {
    for (let i = 1; i <= 16; i++) {
      const t = i*.05;
      const p = at(s + speed*t);
      const yaw = bearing + clamp(turn, t*rate);
      desired = Math.min(desired, reach(p.x,p.z,yaw,length) + .28*(i-1));
    }
  }
  return { yaw: bearing + change, back: back + clamp(desired-back, dt*10.4) };
}
