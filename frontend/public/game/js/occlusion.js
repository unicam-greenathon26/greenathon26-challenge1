import { Plane, Vector3 } from '../vendor/three.module.min.js';

// The solid plaster walls are always drawn. Use the four rays through a
// wall's corners to reject the fittings *entirely* behind it. Inset the
// corners to leave room for camera motion between visibility updates.
export function screening(walls) {
  const fronts = [];
  for (const { a, dx, dz, nx, nz, len, base, h } of walls) {
    if (len < 2.4 || h < 2) continue;
    const corner = (t,y) => new Vector3(a[0]+t*dx,y,a[1]+t*dz);
    const mid = corner(.5,base+h/2), e = .31/len;
    const lower = base+.33, upper = base+h-.33;
    const corners = [corner(e,lower), corner(1-e,lower), corner(1-e,upper), corner(e,upper)];
    fronts.push({
      mid, nx, nz, corners, limit: (36+len*.5)**2,
      planes: corners.map(() => new Plane()),
    });
  }

  return function prepare(eye) {
    const near = [];
    for (const wall of fronts) {
      const { mid, nx, nz, limit, corners, planes } = wall;
      if (mid.distanceToSquared(eye) > limit || nx*(eye.x-mid.x)+nz*(eye.z-mid.z) < .7) continue;
      for (let i = 0; i < 4; i++) {
        const plane = planes[i].setFromCoplanarPoints(eye,corners[i],corners[(i+1)%4]);
        if (plane.distanceToPoint(mid) < 0) plane.negate();
      }
      near.push(wall);
    }

    return function hidden({ center, radius }) {
      for (const { mid, nx, nz, planes } of near) {
        // Keep a buffer for shadows cast just beyond the wall.
        if (nx*(mid.x-center.x)+nz*(mid.z-center.z) < radius+4) continue;
        if (planes[0].distanceToPoint(center) >= radius && planes[1].distanceToPoint(center) >= radius &&
            planes[2].distanceToPoint(center) >= radius && planes[3].distanceToPoint(center) >= radius) return true;
      }
      return false;
    };
  };
}
