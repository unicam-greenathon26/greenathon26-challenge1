import * as THREE from '../vendor/three.module.min.js';
import { halo } from './contact.js';

// Back-to-front cuts through one volume. Each fragment depth-tests against
// the set, so a nearby log occludes the part of the flame behind it.
const vertexShader = `
  uniform float slices;
  varying vec3 local;
  varying float interval;
  void main() {
    vec2 view = vec2(modelViewMatrix[0].z, modelViewMatrix[2].z);
    vec2 toward = normalize(view);
    vec2 across = vec2(toward.y, -toward.x);
    float depth = (float(gl_InstanceID)+.5)/slices-.5;
    local.xz = (across*position.x + toward*depth)*2.12;
    local.y = 1.793 + 3.34*position.y;
    interval = 2.12/(slices*max(.5,length(view)));
    gl_Position = projectionMatrix * modelViewMatrix * vec4(local,1.);
  }
`;

const fragmentShader = `
  precision highp sampler3D;
  uniform sampler3D eddies;
  uniform float phase;
  uniform float height;
  varying vec3 local;
  varying float interval;
  void main() {
    // Stretch a repeating field upward. The two frequencies travel by
    // integer periods in six seconds, sharing the Blender loop's seam.
    vec3 uvw = local*vec3(.183,.113,.183);
    uvw.y -= phase*2.;
    vec3 draft = texture(eddies,uvw*.5).rgb-.5;
    vec3 field = texture(eddies,uvw+draft*.072).rgb-.5;
    vec3 detail = texture(eddies,uvw*2.+field*.116).rgb-.5;
    vec3 gust = field*.87+detail*.46+draft*.295;
    float radius = length(local.xz+gust.rg*vec2(.623,.514));
    float cone = .595-.497*local.y/height;
    float heat = min(cone-radius+.48*gust.b, (local.y-.197)*4.);
    float fuel = smoothstep(.042,.147,heat) * (1.-smoothstep(2.6,3.346,local.y));
    if (fuel < .002) discard;
    vec3 edge = vec3(1.,.268,.038);
    vec3 tongue = vec3(1.,.787,.11);
    vec3 centre = vec3(1.,.996,.792);
    vec3 tint = mix(edge,tongue,smoothstep(.028,.202,heat));
    tint = mix(tint,centre,smoothstep(.133,.324,heat));
    gl_FragColor = vec4(tint,1.-exp(-fuel*interval*6.37));
  }
`;

function turbulence() {
  const size = 16;
  const data = new Uint8Array(size ** 3 * 4);
  let seed = 193;
  for (let k=0; k<data.length; k++) {
    seed = (Math.imul(seed,1664525) + 1013904223) >>> 0;
    data[k] = seed >>> 24;
  }
  const tile = new THREE.Data3DTexture(data,size,size,size);
  tile.minFilter = tile.magFilter = THREE.LinearFilter;
  tile.wrapS = tile.wrapT = tile.wrapR = THREE.RepeatWrapping;
  tile.needsUpdate = true;
  return tile;
}

export function bonfire(root, mixer, small) {
  const hearth = root.getObjectByName('Bonfire');
  if (!hearth) return;
  const flames = hearth.children.filter(node => node.userData.name?.startsWith('Flicker'));
  if (!flames.length) return;
  // Retain the animated meshes for picking and as the source of the pulse.
  for (const flame of flames) flame.visible = false;
  const slices = small ? 28 : 44;
  const plane = new THREE.PlaneGeometry();
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setIndex(plane.index);
  geometry.setAttribute('position', plane.attributes.position);
  geometry.instanceCount = slices;
  const uniforms = {
    slices: { value: slices }, phase: { value: 0 }, height: { value: 2 },
    eddies: { value: turbulence() },
  };
  const material = new THREE.ShaderMaterial({
    uniforms, vertexShader, fragmentShader, transparent: true, depthWrite: false,
  });
  const volume = new THREE.Mesh(geometry,material);
  volume.name = 'Updraft';
  volume.frustumCulled = false;
  volume.renderOrder = 1;
  const haze = halo(0xff770c,.4);
  haze.scale.set(2.84,3.55,1);
  haze.position.y = 1.18;
  haze.renderOrder = 2;
  volume.onBeforeRender = () => {
    const current = Math.max(...flames.map(flame => flame.scale.y));
    uniforms.height.value = 1.089+.521*current;
    uniforms.phase.value = (mixer.time/6)%1;
    haze.material.opacity = .109+.059*current;
  };
  hearth.add(volume,haze);
}
