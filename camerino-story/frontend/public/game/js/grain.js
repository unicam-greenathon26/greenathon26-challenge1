import * as THREE from '../vendor/three.module.min.js';

const size = 128;
const tau = 2*Math.PI;
const byte = f => Math.round(255*THREE.MathUtils.clamp(f,0,1));

// Periodic height fields packed into one 64 KiB tile. The same small dye
// variations disturb both the thread spacing and the long lines in the wood.
export function grainTile() {
  let seed = 22761;
  const noise = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) - .5;
  const field = n => {
    const cells = Float32Array.from({ length: n*n }, noise);
    const sample = (a,b) => cells[(b%n)*n + a%n];
    return (u,v) => {
      const x = u*n, y = v*n, i = Math.floor(x), j = Math.floor(y);
      const mix = THREE.MathUtils.lerp;
      return mix(mix(sample(i,j), sample(i+1,j), x-i), mix(sample(i,j+1),sample(i+1,j+1),x-i), y-j);
    };
  };
  const pores = field(41), knots = field(6), flecks = field(16);
  const bytes = new Uint8Array(size*size*4);
  for (let j=0; j<size; j++) for (let i=0; i<size; i++) {
    const u = (i+.5)/size, v = (j+.5)/size;
    const k = (j*size+i)*4;
    const a = pores(u,v), b = knots(u,v), c = flecks(u,v), r = noise();
    bytes[k] = byte(.5+.33*r+.43*a+.31*c+.24*b);
    // Each crossing alternates which of two perpendicular strands lies on top.
    const warp = tau*8*u+.21*c, weft = tau*8*v+.24*a;
    const over = .5+.5*Math.sin(warp)*Math.sin(weft);
    const x = Math.abs(Math.sin(warp)), y = Math.abs(Math.sin(weft));
    bytes[k+1] = byte(.04+.78*(x*over+y*(1-over))+.19*r+.14*a+.096*b);
    const line = tau*(11*v+.29*Math.sin(tau*u)+.43*b+.09*c);
    bytes[k+2] = byte(.52+.164*Math.cos(line)+.13*Math.sin(2*line)+.068*Math.sin(5*line)+.12*r+.2*b);
    bytes[k+3] = byte(.52+.64*a+.4*c-.26*Math.abs(r)+.14*b);
  }
  const tile = new THREE.DataTexture(bytes,size,size);
  tile.wrapS = tile.wrapT = THREE.RepeatWrapping;
  tile.magFilter = THREE.LinearFilter;
  tile.minFilter = THREE.LinearMipmapLinearFilter;
  tile.generateMipmaps = true;
  tile.needsUpdate = true;
  return tile;
}
