import * as THREE from '../vendor/three.module.min.js';

// An invisible tabletop studio reflected in the enamel and the turned rim.
// Three prefilters the radiance map once for the different roughnesses.
export function softboxes(renderer) {
  if (!renderer.extensions.has('EXT_color_buffer_float') &&
      !renderer.extensions.has('EXT_color_buffer_half_float')) return null;
  const w = 256, h = 128;
  const pixels = new Uint16Array(w*h*4);
  const half = THREE.DataUtils.toHalfFloat;
  const tau = 2*Math.PI;
  const panels = [
    // Azimuth (turns), elevation, half width, half height, linear radiance.
    [.34,.38,.068,.59, 5.2,4.74,4.04],
    [.105,.27,.029,.78, 3.09,3.8,5.06],
    [-.3,.44,.091,.22, 6.27,5.39,3.91],
    [-.11,.03,.021,.55, 2.98,2.4,1.79],
  ];
  // The panels have disjoint longitudes. Choose each column just once.
  const columns = Array.from({ length: w }, (_, i) => {
    const x = (i+.5)/w - .5;
    const box = panels.find(p => Math.abs(x-p[0]) < p[2]*1.07);
    return box && { box, across: Math.abs((x-box[0])/box[2]) };
  });
  for (let j=0; j<h; j++) {
    const latitude = ((j+.5)/h - .5)*Math.PI;
    const floor = 1 - THREE.MathUtils.smoothstep(latitude, -1.32, -.1);
    const top = THREE.MathUtils.smoothstep(latitude, .96, 1.49);
    for (let i=0; i<w; i++) {
      const column = columns[i];
      const n = (j*w+i)*4;
      let r = .11 + .49*floor + .92*top;
      let g = .1 + .316*floor + .99*top;
      let b = .117 + .225*floor + 1.22*top;
      if (column) {
        const p = column.box;
        const d = Math.max(column.across, Math.abs((latitude-p[1])/p[3]));
        const f = 1 - THREE.MathUtils.smoothstep(d,.91,1.07);
        r += p[4]*f;
        g += p[5]*f;
        b += p[6]*f;
      }
      pixels[n] = half(r);
      pixels[n+1] = half(g);
      pixels[n+2] = half(b);
      pixels[n+3] = 0x3c00;
    }
  }
  const sky = new THREE.DataTexture(pixels, w, h, THREE.RGBAFormat, THREE.HalfFloatType);
  sky.mapping = THREE.EquirectangularReflectionMapping;
  sky.magFilter = sky.minFilter = THREE.LinearFilter;
  sky.needsUpdate = true;
  return sky;
}
