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
];

export function stageFinish(reflections) {
  const values = finishes.map(([r, metal, sheen]) => new THREE.Vector3(r, reflections ? metal : metal*.5, sheen));
  const coating = new THREE.MeshPhysicalMaterial({
    name: 'Tabletop', vertexColors: true, sheen: 1, sheenRoughness: .68,
  });
  coating.onBeforeCompile = shader => {
    shader.uniforms.finishes = { value: values };
    const surface = 'flat varying vec3 vFinish;\n';
    shader.vertexShader = surface +
      'attribute float _finish; uniform vec3 finishes[9];\n' +
      shader.vertexShader.replace('#include <begin_vertex>', `
        #include <begin_vertex>
        vFinish = finishes[int(_finish)];
      `);
    shader.fragmentShader = surface + shader.fragmentShader
      .replace('#include <metalnessmap_fragment>', `
        float metalnessFactor = vFinish.y;
        roughnessFactor = vFinish.x;
      `)
      .replace('#include <lights_physical_fragment>', `
        #include <lights_physical_fragment>
        material.sheenColor = vFinish.z * mix(sqrt(diffuseColor.rgb), vec3(1.), .16);
      `);
  };

  return root => root.traverse(node => {
    if (node.isMesh && node.geometry.hasAttribute('_finish')) node.material = coating;
  });
}
