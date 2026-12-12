import { penumbra } from './penumbra.js';
import { grainTile } from './grain.js';
import * as THREE from '../vendor/three.module.min.js';

// Indexed by the Blender _FINISH attribute (tools/miniatures/finishes.py).
// Linear roughness, metallic fraction and sheen strength. Every triangle
// belongs to one swatch, even when several share a single moving joint.
const finishes = [
  [.69, 0,   0],   // painted ceramic
  [.83, 0, .34],   // cloth
  [.33, .50, 0],   // brass
  [.52, 0,   0],   // turned oak
  [.47, 0,   0],   // leather
  [.22, 0,   0],   // glass
  [.86, 0, .26],   // down
  [.81, 0,   0],   // paper
  [.33, .05, 0],   // enamel
  [.41, .18, .24], // iridescent neck feathers
];

// Channel, tile width in local units, relief and variation in the dye.
const grain = [
  [0, .74, .0019, .145],
  [1, .51, .0031, .23],
  [0, .46, .0003, .04],
  [2, .96, .0034, .44],
  [3, .62, .0028, .26],
  [0, .42, 0,     0],
  [0, .51, .0027, .23],
  [0, .67, .0011, .13],
  [0, .54, .0005, .04],
  [0, .23, .0009, .073],
].map(v => new THREE.Vector4(...v));

// Project in each part's own coordinates so the thread follows the elbow
// and the grain stays on the revolving plinth. Blend across rounded edges.
const grainShader = `
  vec3 weight = vSide * vSide;
  weight /= dot(weight,vec3(1.));
  vec4 layers = texture2D(stamps,vPoint.zy)*weight.x
              + texture2D(stamps,vPoint.xz)*weight.y
              + texture2D(stamps,vPoint.xy)*weight.z;
  float dye = layers[int(vGrain.x)] - .52;
  float height = dye * vGrain.z;
  diffuseColor.rgb *= 1. + dye*vGrain.w;
  // Convert height derivatives into a surface gradient in view space.
  vec3 x = -dFdx(vViewPosition);
  vec3 y = -dFdy(vViewPosition);
  vec3 rx = cross(y,normal), ry = cross(normal,x);
  float area = dot(x,rx);
  vec3 slope = (dFdx(height)*rx + dFdy(height)*ry) * sign(area);
  normal = normalize(normal - slope/max(abs(area), 1.e-10));
  if (vFinish.w == 9.) {
    // At grazing angles the jade barbs turn violet and vice versa.
    float facing = saturate(dot(normal,normalize(vViewPosition)));
    diffuseColor.rgb = mix(diffuseColor.grb, diffuseColor.rgb, facing);
  }
`;

export function stageFinish(reflections) {
  const tile = grainTile();
  const values = finishes.map(([r, metal, sheen]) => new THREE.Vector3(r, reflections ? metal : metal*.5, sheen));
  const coating = new THREE.MeshPhysicalMaterial({
    name: 'Tabletop', vertexColors: true, sheen: 1, sheenRoughness: .68,
  });
  coating.onBeforeCompile = shader => {
    shader.uniforms.finishes = { value: values };
    shader.uniforms.grain = { value: grain };
    shader.uniforms.stamps = { value: tile };
    const surface = `
      flat varying vec4 vFinish;
      flat varying vec4 vGrain;
      varying vec3 vPoint;
      varying vec3 vSide;
    `;
    shader.vertexShader = surface +
      'attribute float _finish; uniform vec3 finishes[10]; uniform vec4 grain[10];\n' +
      shader.vertexShader.replace('#include <begin_vertex>', `
        #include <begin_vertex>
        vFinish = vec4(finishes[int(_finish)], _finish);
        vGrain = grain[int(_finish)];
        vPoint = position / vGrain.y;
        vSide = normal*normal;
      `);
    shader.fragmentShader = surface + 'uniform sampler2D stamps;\n' + shader.fragmentShader
      .replace('#include <shadowmap_pars_fragment>', penumbra)
      .replace('#include <normal_fragment_maps>', grainShader)
      .replace('#include <metalnessmap_fragment>', `
        #ifdef USE_METALNESSMAP
          #include <metalnessmap_fragment>
        #else
          float metalnessFactor = vFinish.y;
          roughnessFactor = vFinish.x;
        #endif
      `)
      .replace('#include <lights_physical_fragment>', `
        #include <lights_physical_fragment>
        material.sheenColor = vFinish.z * mix(sqrt(diffuseColor.rgb), vec3(1.), .16);
      `);
  };

  return root => {
    // All four printed sheets share a pair of textures. Keep the gilding
    // and paper on one material, including the rigged folds.
    let print;
    root.traverse(node => {
      if (!node.isMesh || !node.geometry.hasAttribute('_finish')) return;
      const { map, roughnessMap, metalnessMap } = node.material;
      if (!map) {
        node.material = coating;
        return;
      }
      if (!print) {
        print = coating.clone();
        print.onBeforeCompile = coating.onBeforeCompile;
        print.map = map;
        print.roughnessMap = roughnessMap;
        print.metalnessMap = metalnessMap;
        print.metalness = reflections ? 1 : .5;
        for (const texture of [map, roughnessMap, metalnessMap]) {
          if (texture) texture.anisotropy = 4;
        }
      }
      node.material = print;
    });
  };
}
