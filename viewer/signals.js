// The traffic lights of a place after dark: each lit lens shines, and has a soft halo. One draw call for all of them, no light of the scene, and nothing that moves:
// they stand as the models show them. Which lenses: signals-math.js, from the street kit's masts and from the squares (props.js).
import * as THREE from 'three';
import { facing, lensBody } from './signals-math.js';

const LEAST = 0.0016; // the smallest radius a lens shows, as a share of how far off it is: a light is seen from the end of the street
const THROUGH = 0.4; // of the haze on the way: a light is seen through more of it than a wall is
const NEAR = 0.008, PROUD = 0.19; // metres before the glass; before the closed front that the kit's signals have from afar (poles.py far_signal)

/** For look.js, as beacons.js. */
export function signalLight() {
  const mid = { value: 80 };
  const material = new THREE.MeshBasicMaterial({ name: 'signal_light', vertexColors: true, transparent: true, opacity: 0, depthWrite: false });
  material.onBeforeCompile = sh => {
    sh.uniforms.signalMid = mid;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 spread; attribute vec4 way; uniform float signalMid;')
      .replace('#include <begin_vertex>', `float off = distance( cameraPosition, position );
	vec3 transformed = position + spread * max( 1.0, off * ${LEAST} / way.w ) + way.xyz * ( off < signalMid ? ${NEAR} : ${PROUD} );`)
      .replace('#include <color_vertex>', '#include <color_vertex>\n\tif ( color.a < 1.0 ) vColor.a *= smoothstep( 0.05, 0.5, dot( way.xyz, normalize( cameraPosition - position ) ) ); // from the side a halo would be a streak')
      .replace('#include <fog_vertex>', `#include <fog_vertex>\n#ifdef USE_FOG\n\tvFogDepth *= ${THROUGH}; vFogPos *= ${THROUGH};\n#endif`);
    // High adds light up before the tone mapping, where half a halo looks far more than half
    sh.fragmentShader = sh.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n#ifndef TONE_MAPPING\n\tdiffuseColor.a = pow( diffuseColor.a, 2.0 );\n#endif');
  };
  material.customProgramCacheKey = () => 'signal_light';
  const mesh = new THREE.Mesh(new THREE.BufferGeometry(), material); mesh.name = 'signal_light'; mesh.frustumCulled = mesh.visible = false; mesh.userData.treeLod = true; // drawn or hidden here alone (look.js)
  let count = 0, shown = []; const see = () => { mesh.visible = count > 0 && material.opacity > 0.02; };
  function set(lenses) {
    count = lenses.length; shown = lenses; const g = new THREE.BufferGeometry(), body = lensBody(lenses);
    for (const [name, n] of [['position', 3], ['spread', 3], ['way', 4], ['color', 4]]) g.setAttribute(name, new THREE.Float32BufferAttribute(body[name], n));
    mesh.geometry.dispose(); mesh.geometry = g.setIndex(body.index); see();
  }
  set([]); // its program is made for these attributes before the first place is shown (props.js ready)
  return {
    mesh,
    /** Every lens there is (signals-math.js); none: no place with signals is shown. */
    set,
    /** Those that `eye` sees from the front (signals-math.js). */
    facing: eye => facing(shown, eye),
    /** How far they are on, 0 to 1. By day the glass keeps the colour it has in the model. */
    light(k) { material.opacity = k; see(); },
    /** Metres from which the kit's signals have a closed front (props-math.js LEVELS). */
    far(metres) { mid.value = metres; },
  };
}
