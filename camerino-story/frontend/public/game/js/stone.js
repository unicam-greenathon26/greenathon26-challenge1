import * as THREE from '../vendor/three.module.min.js';

const size = 512, mask = size - 1;
const index = (x,y) => (y & mask)*size + (x & mask);
const clamp = t => Math.max(0, Math.min(1,t));

// Untreated street stone. Bake a repeatable colour tile and its relief
// together. Heights are in texels, with deeper joints on the small setts.
export function stoneMaps(wide, anisotropy) {
  const width = wide ? 64 : 32, rows = wide ? 12 : 16;
  const height = size/rows;
  const depth = wide ? 1.14 : 1.82;
  let seed = wide ? 7248 : 3612;
  const rnd = () => (seed = seed*16807%2147483647)/2147483647;
  const paint = new Uint8Array(size*size*4);
  const relief = new Float32Array(size*size);
  for (let r = 0; r < rows; r++) {
    // Stretch a few stones in each row. Meet the first joint exactly.
    let x = r%2*width/2;
    const edge = x + size;
    const y = Math.round(r*height), bottom = Math.round((r+1)*height);
    for (let c = 1; c <= size/width; c++) {
      const right = c*width === size ? edge :
        Math.round((c+r%2*.5)*width + width*.25*(rnd()-.5));
      const tone = wide ? 176 + rnd()*27 : 148 + rnd()*45;
      const warm = rnd()*16-7;
      const corner = (wide ? 2 : 4) + rnd()*2.75;
      const slope = (rnd()-.5)*.043;
      const joint = wide ? .64 : .93;
      for (let j = y; j < bottom; j++) {
        const v = Math.min(j-y,bottom-j-1)+.5;
        for (let i = x; i < right; i++) {
          const u = Math.min(i-x,right-i-1)+.5;
          const k = index(i,j);
          // Wear the arrises and chip the occasional edge.
          let d = Math.min(u,v);
          if (d < corner && Math.max(u,v) < corner) {
            d = corner - Math.sqrt((corner-u)**2 + (corner-v)**2);
          }
          const grain = rnd()-.5;
          const chip = grain > .446 ? 1 : 0;
          const rim = clamp((d-joint+.84*grain-chip)/(wide ? 1.6 : 2.67));
          const edgeLight = clamp((d-joint+.65+grain-chip)/1.74);
          const crown = Math.min(1,d/11);
          relief[k] = depth*(rim*(2-rim) + .17*crown) + .12*grain + slope*d;
          const value = tone + 10*grain - 7*chip + 6*crown;
          paint[k*4] = 122 + (value + warm + 9 - 122)*edgeLight;
          paint[k*4+1] = 112 + (value - 112)*edgeLight;
          paint[k*4+2] = 99 + (value - warm*.35 - 15 - 99)*edgeLight;
          paint[k*4+3] = 255;
        }
      }
      x = right;
    }
  }

  return reliefMaps(paint, relief, size, size, anisotropy);
}

// Both dimensions must be powers of two. Data textures start with the
// bottom row, so positive V is upward on masonry and along the paving.
export function reliefMaps(paint, relief, width, height, anisotropy) {
  const index = (x,y) => (y & (height - 1))*width + (x & (width - 1));
  const normal = new Uint8Array(paint.length);
  // Central differences wrap on both axes, including across half joints.
  for (let j = 0; j < height; j++) {
    for (let i = 0; i < width; i++) {
      const dx = relief[index(i-1,j)] - relief[index(i+1,j)];
      const dy = relief[index(i,j-1)] - relief[index(i,j+1)];
      const scale = 127/Math.sqrt(4 + dx*dx + dy*dy);
      const k = index(i,j)*4;
      normal[k] = 128 + dx*scale;
      normal[k+1] = 128 + dy*scale;
      normal[k+2] = 128 + 2*scale;
      normal[k+3] = 255;
    }
  }
  function tile(data, colorSpace) {
    const t = new THREE.DataTexture(data, width, height);
    t.colorSpace = colorSpace;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.generateMipmaps = true;
    t.minFilter = THREE.LinearMipmapLinearFilter;
    t.magFilter = THREE.LinearFilter;
    t.anisotropy = anisotropy;
    t.needsUpdate = true;
    return t;
  }
  return { map: tile(paint, THREE.SRGBColorSpace), normalMap: tile(normal, THREE.NoColorSpace) };
}
