// The small map's pictures: the model drawn from above into a target that holds what the canvas would. The renderer tones
// and encodes them as it does the view, so the view's own programs draw them, and the pixels come back when the graphics
// card has them: nothing waits.
import * as THREE from 'three';
import { exposureAt, glslScreen } from './haze-math.js';
import { toPicture } from './hud-math.js';

/** `px`: pixels a side; `paper`: the colour (0 to 255) where the model has nothing. */
export function createMapPicture(app, px, paper) {
  const { renderer } = app, gl = renderer.getContext(), _c = new THREE.Color();
  const PAPER = new THREE.Color().setRGB(...paper.map(v => v / 255), THREE.SRGBColorSpace), NOTHING = new THREE.Color(0, 0, 0), EYE = new THREE.Camera();
  let shown = null, linear = null, quad = null, buffer = null;
  /** The colours of the canvas. */
  function screenTarget() {
    const t = new THREE.WebGLRenderTarget(px, px, { colorSpace: THREE.SRGBColorSpace, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    t.isXRRenderTarget = true; // three gives a target the canvas's tone and encoding only by this mark (setProgram)
    t.texture.internalFormat = 'RGBA8'; // the shaders encode: an sRGB texture would do it once more
    return t;
  }
  /** High: the view goes to a linear target and is toned at the end (look.js), so the picture is too, for a clear day. */
  function toneQuad() {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      name: 'map-tone', uniforms: { shot: { value: null } }, depthTest: false, depthWrite: false, blending: THREE.NoBlending,
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      // nothing drawn: the cleared colour exactly. Alpha alone is no test: the ground's shaders write low alpha
      fragmentShader: `uniform sampler2D shot; varying vec2 vUv;${glslScreen('shownAs', 'unused', exposureAt(90).toFixed(4))}
        void main() { vec4 c = texture2D(shot, vUv); if (c == vec4(0.0)) discard; gl_FragColor = vec4(shownAs(c.rgb), 1.0); }`,
    }));
    m.frustumCulled = false; return m;
  }
  return {
    /** False while the graphics card is lost: there is nothing to ask. */
    get ready() { return !gl.isContextLost(); },
    /** What `cam` sees of the model, as the RGBA pixels of a picture, north first. Rejects when the graphics card gives none. */
    async take(cam) {
      const { scene } = app, high = app.look.drawTarget !== null;
      const target = renderer.getRenderTarget(), colour = renderer.getClearColor(_c).clone(), alpha = renderer.getClearAlpha(), background = scene.background;
      shown ??= screenTarget(); buffer ??= new Uint8Array(px * px * 4);
      if (high) { linear ??= new THREE.WebGLRenderTarget(px, px, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); quad ??= toneQuad(); }
      let pixels;
      try {
        scene.background = null;
        if (high) renderer.setClearColor(NOTHING, 0); else renderer.setClearColor(PAPER, 1);
        app.renderPlain(cam, high ? linear : shown);
        if (high) { renderer.setClearColor(PAPER, 1); quad.material.uniforms.shot.value = linear.texture; renderer.setRenderTarget(shown); renderer.render(quad, EYE); }
        pixels = renderer.readRenderTargetPixelsAsync(shown, 0, 0, px, px, buffer);
        gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); // three (r170) leaves its buffer bound while it waits, and the haze's read of the sky would fail
      } finally {
        scene.background = background; renderer.setClearColor(colour, alpha); renderer.setRenderTarget(target);
      }
      return toPicture(await pixels, px);
    },
    dispose() { shown?.dispose(); linear?.dispose(); quad?.material.dispose(); quad?.geometry.dispose(); shown = linear = quad = buffer = null; },
  };
}
