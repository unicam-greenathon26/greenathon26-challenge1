// The stage has one orthographic shadow map. Expand the light's footprint
// in proportion to the distance between occluder and receiving surface.
// The walk uses its own materials and leaves Three's shadow sampling intact.
export const penumbra = `
  #include <shadowmap_pars_fragment>
  #ifdef USE_SHADOWMAP
  float stageShadow(sampler2D depths, vec2 dimensions, float intensity,
                    float bias, float softness, vec4 coord) {
    vec3 p = coord.xyz / coord.w;
    // Follow the surface's slope when sampling away from the centre.
    vec3 plane = cross(dFdx(p),dFdy(p));
    if (any(lessThan(p,vec3(0.))) || any(greaterThan(p,vec3(1.)))) return 1.;
    vec2 gradient = -plane.xy * sign(plane.z) / max(abs(plane.z),1e-10);
    gradient /= max(1., length(gradient));
    p.z += bias;
    // A small fixed spiral finds the nearby occluders. Limit each gap so
    // a distant wall cannot blur the contact under a boot or a collar.
    const mat2 turn = mat2(-.73737,.67549,-.67549,-.73737);
    vec2 stepDir = vec2(1.,0.);
    float gap = 0., count = 0.;
    for (int i=0; i<10; i++) {
      vec2 offset = stepDir * (.00092 * float(i));
      float d = unpackRGBAToDepth(texture2D(depths, p.xy+offset));
      float dz = p.z + dot(gradient,offset) - d;
      float w = smoothstep(.0001,.001,dz);
      gap += w*min(dz,.064);
      count += w;
      stepDir = turn * stepDir;
    }
    // Depth range / field width converts normalized depth to UV units.
    float radius = max(1.3/dimensions.x, softness * gap/max(1.,count));
    // Rotate the taps across pixels to keep wide edges free of bands.
    float twist = 6.283185 * fract(dot(gl_FragCoord.xy,vec2(.75487767,.56984029)));
    stepDir = vec2(cos(twist),sin(twist));
    float light = 0.;
    for (int i=0; i<24; i++) {
      vec2 offset = stepDir * radius * sqrt((float(i)+.5)/24.);
      light += texture2DCompare(depths,p.xy+offset,p.z+dot(gradient,offset));
      stepDir = turn * stepDir;
    }
    return mix(1.,light/24.,intensity);
  }
  #define getShadow stageShadow
  #endif
`;
