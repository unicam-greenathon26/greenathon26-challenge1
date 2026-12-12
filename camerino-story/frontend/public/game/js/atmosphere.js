import * as THREE from '../vendor/three.module.min.js';

// The skydome uses the same world direction as the sun casting shadows.
// Two transparent Cycles panoramas capture the same cloud volumes in
// different light. Only the clouds drift with the breeze.
export function atmosphere(scene, sun) {
  const values = {
    towardSun: { value: sun },
    evening: { value: 0 },
    afternoon: { value: 0 },
    wind: { value: 0 },
    clearSky: { value: true },
    noonCloud: { value: null },
    amberCloud: { value: null },
  };
  const loader = new THREE.TextureLoader();
  let duskRequested = false;
  function bank(name) {
    loader.load(`assets/stage/clouds-${name}.webp`, cloud => {
      cloud.wrapS = THREE.RepeatWrapping;
      cloud.colorSpace = THREE.SRGBColorSpace;
      const slot = name === 'day' ? values.noonCloud : values.amberCloud;
      slot.value = cloud;
      // Either exposure works on its own if the other hasn't arrived.
      values.noonCloud.value ??= cloud;
      values.amberCloud.value ??= cloud;
      values.clearSky.value = false;
    }, undefined, () => console.warn(`Clouds unavailable for ${name}.`));
  }
  bank('day');

  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 80, 48), new THREE.ShaderMaterial({
    uniforms: values, side: THREE.BackSide, depthWrite: false, dithering: true,
    vertexShader: `
      varying vec3 ray;
      varying vec2 cloudUv;
      void main() {
        ray = position;
        // The panorama runs from the horizon to 50 degrees above it.
        cloudUv = vec2(.25-uv.x, (uv.y-.5)*3.6);
        vec4 clip = projectionMatrix * vec4(mat3(viewMatrix)*ray, 1.);
        gl_Position = clip.xyww;
      }
    `,
    fragmentShader: `
      #include <common>
      #include <dithering_pars_fragment>
      varying vec3 ray;
      varying vec2 cloudUv;
      uniform vec3 towardSun;
      uniform float evening, afternoon, wind;
      uniform sampler2D noonCloud, amberCloud;
      uniform bool clearSky;
      void main() {
        vec3 sight = normalize(ray);
        float y = max(sight.y,0.);
        float arc = max(0., 1.-dot(sight,towardSun));
        float haze = exp(-2.2*arc);
        float daylight = smoothstep(.015,.64,y);
        vec3 upper = mix(vec3(.083,.337,.762), vec3(.053,.452,.674), afternoon);
        vec3 morning = mix(vec3(.971,.916,.779), upper, daylight);
        vec3 rose = mix(vec3(1.,.421,.274), vec3(.127,.126,.42), smoothstep(.077,.54,y));
        vec3 dusk = mix(rose, vec3(1.,.328,.079), .91*haze*(1.-smoothstep(.24,.51,y)));
        vec3 sky = mix(morning, dusk, evening);
        sky += (1.-.23*evening) * vec3(1.,.76,.338) *
               (.16*haze + .286*exp(-41.*arc) + .32*exp(-410.*arc));
        float disk = 1.-smoothstep(.00036,.00046,arc);
        sky = mix(sky, vec3(1.,1.,.863), disk);
        if (!clearSky) {
          vec2 coords = cloudUv + vec2(wind, 0.);
          vec4 white = texture2D(noonCloud,coords);
          vec4 amber = texture2D(amberCloud,coords);
          vec4 cloud = mix(white, amber, evening);
          sky = mix(sky, cloud.rgb*mix(vec3(1.),vec3(1.09,.876,.735),evening), cloud.a * (.73 + .24*daylight));
        }
        gl_FragColor = vec4(sky,1.);
        #include <colorspace_fragment>
        #include <dithering_fragment>
      }
    `,
  }));
  dome.name = 'Marche';
  dome.frustumCulled = false;
  dome.renderOrder = 100;
  scene.add(dome);

  const fog = new THREE.Color(0xfde5c8), later = new THREE.Color(0xffc19b);
  return (dt, progress, sunset) => {
    if (!duskRequested && progress > .6) {
      duskRequested = true;
      bank('evening');
    }
    values.evening.value = sunset;
    values.afternoon.value = THREE.MathUtils.smoothstep(progress, .18, .56);
    values.wind.value = (values.wind.value + dt * .00029) % 1;
    scene.fog.color.lerpColors(fog, later, sunset);
  };
}
