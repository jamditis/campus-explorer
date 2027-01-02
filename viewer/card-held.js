// A card that was picked up: a real one in front of the eye, over a dark and soft still picture of what was seen (app.instead). The hand of the
// visitor's own character takes it from its place, brings it to the eye and holds it until it is away: it leans with the pointer or the phone, and the wrist turns it over. The text of its back is card-view.js's and is laid on it here. Nothing of the world is drawn while it is held.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { cellDiceGLSL } from './noise-math.js';
import { SHAPE, STUB_AT, NOTCH_AT } from './card-art.js';
import { backPose, backSeen, turnWrist } from './cards-math.js';
import { walkerFile } from './avatar-math.js';

const FOV = 28, THICK = 0.011; // degrees of the eye that sees the card alone; its thickness, for a card 1 high
const FLY = 0.45, LEAVE = 0.28; // seconds from its place to the eye, and away
const LEAN = 0.24, REST = [-0.05, 0.1, -0.025]; // radians: the most it leans with the pointer, and how it is held
const REACH = 0.16, LOW = 0.5; // seconds in which the hand comes to a card that lies somewhere, and from how far under it, in card heights
const GRIP = [-0.08, -0.53]; // the middle of the grip, from the card's middle: the wrist turns the card about it
const THUMB = -0.0768, FINGERS = [-0.1728, -0.064]; // where the digits lie on the stub, from its middle: tools/kit/hands.py
const SWAY = 0.2, LIFT = 0.045; // what the wrist adds halfway through a turn: radians to the side, card heights upward
// the arm of tools/kit/hands.py: where it leaves the hand, how long it is, and how many bones bend it. The elbow is right of the card and under the view
const WRIST = [-0.0832, -1.0248, -0.0512], ARM = 0.72, BONES = 8, ELBOW = [0.55, -0.35, 0.3];
const SOFT = 200; // pixels in the height of the soft picture
const AWAY = 0.35; // where it goes when it is put away, in shares of the view's width from the middle: out of the view, on the side of the button of the found cards

const FLAT = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const BLUR = `uniform sampler2D from; uniform vec2 step1; varying vec2 vUv;
  void main() { vec3 c = vec3(0.0); float w = 0.0; for (int i = -7; i <= 7; i++) { float g = exp(-float(i * i) / 18.0); c += g * texture2D(from, vUv + step1 * float(i)).rgb; w += g; } gl_FragColor = vec4(c / w, 1.0); }`;
const BACK = `uniform sampler2D sharp, soft; uniform float k; varying vec2 vUv;
  void main() { gl_FragColor = vec4(mix(texture2D(sharp, vUv).rgb, texture2D(soft, vUv).rgb * 0.5, k), 1.0); }`;
const SHADE = `uniform float k; varying vec2 vUv;
  void main() { vec2 d = abs(vUv - 0.5) * 2.0; gl_FragColor = vec4(0.0, 0.0, 0.0, 0.5 * k * smoothstep(1.0, 0.62, d.x) * smoothstep(1.0, 0.7, d.y)); }`;
const SHOWN = 'vec3 shown(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }';
/** The tone of the light: a strong colour behind the card, such as a red bench, leaves its paper the colour of paper. */
const TONE = 'vec3 tone(vec3 a, float l) { return mix(vec3(1.0), clamp(a / max(l, 0.08), 0.88, 1.12), 0.3); }';
const CARD_V = `varying vec2 vUv; varying vec3 vN, vSide, vEye;
  void main() { vUv = uv; vSide = normal; vN = normalize(normalMatrix * normal); vec4 p = modelViewMatrix * vec4(position, 1.0); vEye = p.xyz; gl_Position = projectionMatrix * p; }`;
// the light on it is that of the soft picture: its mean gives the strength and the tone, its sides the slope of it
const CARD_F = `uniform sampler2D front, back, soft; uniform vec3 paper; uniform float grip; uniform vec4 tips; varying vec2 vUv; varying vec3 vN, vSide, vEye;
  float shadow(float x, vec2 tip) { vec2 q = vec2((vUv.x - 0.5) * ${SHAPE.toFixed(4)} - x - 0.01 * sign(vSide.z), max(0.0, vUv.y + 0.012 - tip.x + tip.y)); return smoothstep(tip.y + 0.022, tip.y * 0.6, length(q)); }
  ${cellDiceGLSL('hash')}
  float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
${SHOWN}${TONE}
  void main() {
    vec3 n = normalize(vN), c = paper * 0.84;
    if (vSide.z > 0.5) c = shown(texture2D(front, vUv).rgb); else if (vSide.z < -0.5) c = shown(texture2D(back, vec2(1.0 - vUv.x, vUv.y)).rgb);
    vec2 e = min(vUv, 1.0 - vUv) * vec2(${SHAPE.toFixed(4)}, 1.0);
    float worn = smoothstep(0.013, 0.0, min(e.x, e.y) + 0.016 * (noise(vUv * 41.0) - 0.3));
    c = mix(c, vec3(0.97, 0.94, 0.86), worn * 0.5) * (0.985 + 0.03 * noise(vUv * 260.0));
    vec3 a = textureLod(soft, 0.5 + n.xy * 0.35, 5.0).rgb; float l = dot(a, vec3(0.3, 0.59, 0.11));
    c *= tone(a, l) * clamp(0.76 + 0.5 * l, 0.76, 1.04);
    c *= 1.0 - 0.21 * grip * (vSide.z > 0.0 ? shadow(${THUMB}, tips.xy) : max(shadow(${FINGERS[0]}, tips.zw), shadow(${FINGERS[1]}, tips.zw))); // close under each digit, to the right as the light comes from the left
    c += 0.13 * pow(max(dot(reflect(normalize(vEye), n), normalize(vec3(-0.3, 0.55, 0.78))), 0.0), 14.0);
    gl_FragColor = vec4(c, 1.0);
  }`;

// the hand goes as one piece with the card, by the first bone; from the wrist on each point lies between two bones
const HAND_V = `uniform mat4 bones[${BONES + 1}]; varying vec3 vN, vC;
  void main() {
    vec4 p = modelMatrix * vec4(position, 1.0); float s = clamp((${WRIST[1].toFixed(4)} - p.y) / ${ARM.toFixed(2)}, 0.0, 1.0) * ${BONES}.0; int i = int(min(s, ${BONES - 1}.0)); float k = s - float(i);
    mat4 b = bones[i] * (1.0 - k) + bones[i + 1] * k; vC = color; vN = normalize(mat3(b) * mat3(modelMatrix) * normal); gl_Position = projectionMatrix * b * p;
  }`;
const HAND_F = `uniform sampler2D soft; varying vec3 vN, vC;
  ${SHOWN}${TONE}
  void main() {
    vec3 n = normalize(vN), a = textureLod(soft, 0.5 + n.xy * 0.35, 5.0).rgb; float l = dot(a, vec3(0.3, 0.59, 0.11));
    vec3 c = vC * (0.42 + 0.78 * max(dot(n, normalize(vec3(-0.35, 0.6, 0.72))), 0.0));
    gl_FragColor = vec4(shown(min(c, 1.0)) * tone(a, l) * clamp(0.76 + 0.5 * l, 0.76, 1.04), 1.0);
  }`;

/** A ticket 1 high about its middle, with its two notches, its front to +z. Its caps are group 0, its rim group 1. */
export function cardShape() {
  const w = SHAPE / 2, r = 0.012, s = new THREE.Shape(), y = STUB_AT - 0.5, q = Math.PI / 2;
  s.moveTo(-w + r, -0.5); s.lineTo(w - r, -0.5); s.absarc(w - r, r - 0.5, r, -q, 0); s.lineTo(w, y - NOTCH_AT); s.absarc(w, y, NOTCH_AT, -q, q, true);
  s.lineTo(w, 0.5 - r); s.absarc(w - r, 0.5 - r, r, 0, q); s.lineTo(r - w, 0.5); s.absarc(r - w, 0.5 - r, r, q, 2 * q); s.lineTo(-w, y + NOTCH_AT); s.absarc(-w, y, NOTCH_AT, q, -q, true);
  s.lineTo(-w, r - 0.5); s.absarc(r - w, r - 0.5, r, 2 * q, 3 * q);
  const g = new THREE.ExtrudeGeometry(s, { depth: THICK, bevelEnabled: false, curveSegments: 6 }), p = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / SHAPE + 0.5, p.getY(i) + 0.5);
  return g;
}
const smooth = (a, b, v) => { const t = THREE.MathUtils.clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const ease = t => 1 - (1 - t) ** 3;

/** `calm()`: whether the visitor wants less motion. */
export function createHeld(app, calm) {
  const { renderer } = app, scene = new THREE.Scene(), eye = new THREE.PerspectiveCamera(FOV, 1, 0.1, 60), T = Math.tan(FOV * Math.PI / 360);
  const plane = new THREE.PlaneGeometry(2, 2), one = new THREE.PlaneGeometry(1, 1), mat = (vertexShader, fragmentShader, uniforms, more = {}) => new THREE.ShaderMaterial({ vertexShader, fragmentShader, uniforms, ...more });
  const soft = [0, 1].map(i => new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false, generateMipmaps: i === 1, minFilter: i ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter }));
  const blur = mat(FLAT, BLUR, { from: { value: null }, step1: { value: new THREE.Vector2() } }, { depthTest: false, depthWrite: false });
  const wall = mat(FLAT, BACK, { sharp: { value: null }, soft: { value: soft[1].texture }, k: { value: 0 } }, { depthTest: false, depthWrite: false });
  const shade = mat('varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', SHADE, { k: { value: 0 } }, { transparent: true, depthWrite: false, depthTest: false });
  const face = mat(CARD_V, CARD_F, { front: { value: null }, back: { value: null }, soft: { value: soft[1].texture }, grip: { value: 0 }, tips: { value: new THREE.Vector4() }, paper: { value: new THREE.Color().setRGB(0.937, 0.89, 0.776) } }, { transparent: true }); // it is not, but so it comes after its shadow; that one lies so near that a card cuts it as it turns
  const bones = Array.from({ length: BONES + 1 }, () => new THREE.Matrix4()), flesh = mat(HAND_V, HAND_F, { soft: { value: soft[1].texture }, bones: { value: bones } }, { vertexColors: true, transparent: true }), palm = new THREE.Group(); // transparent as the card is, to come after its shadow
  const behind = new THREE.Mesh(plane, wall), under = new THREE.Mesh(one, shade), body = new THREE.Mesh(cardShape(), face), hand = new THREE.Group(); // hand: where the card is held; the palm follows it by its bones
  behind.frustumCulled = false; behind.renderOrder = -2; under.renderOrder = -1; body.renderOrder = 1; hand.add(body); palm.visible = false; scene.add(behind, under, hand, palm);
  const passScene = new THREE.Scene(), pass = new THREE.Mesh(plane, blur); pass.frustumCulled = false; passScene.add(pass);

  const from = { p: new THREE.Vector3(), q: new THREE.Quaternion(), s: 1 }, rest = { p: new THREE.Vector3(), q: new THREE.Quaternion() }, lean = new THREE.Vector2(), want = new THREE.Vector2();
  const _e = new THREE.Euler(), _q = new THREE.Quaternion(), _v = new THREE.Vector3(), _s = new THREE.Vector3(), _r = new THREE.Quaternion(), _m = new THREE.Matrix4(), [_a, _b, _c, _d] = [0, 1, 2, 3].map(() => new THREE.Vector3()), turn = { at: 0, v: 0 };
  let still = null, state = '', t = 0, reach = 1, last = 0, over = false, off = null, done = null, box = null, text = null, asked = false, painted = -1, held = null; // held: the character whose hand it is

  /** What is on the canvas now becomes the picture behind the card: as it is, and soft. */
  function keep() {
    const size = renderer.getDrawingBufferSize(new THREE.Vector2());
    if (!still || still.image.width !== size.x || still.image.height !== size.y) { still?.dispose(); still = new THREE.FramebufferTexture(size.x, size.y); still.minFilter = still.magFilter = THREE.LinearFilter; }
    renderer.setRenderTarget(null); renderer.copyFramebufferToTexture(still);
    const h = SOFT, w = Math.max(1, Math.round(h * size.x / size.y)); for (const r of soft) r.setSize(w, h);
    const u = blur.uniforms; u.from.value = still; u.step1.value.set(1 / w, 0); renderer.setRenderTarget(soft[0]); renderer.render(passScene, eye);
    u.from.value = soft[0].texture; u.step1.value.set(0, 1 / h); renderer.setRenderTarget(soft[1]); renderer.render(passScene, eye); renderer.setRenderTarget(null);
    wall.uniforms.sharp.value = still;
  }
  /** The card at rest lies on the box that the page keeps for it: a card 1 high is that many pixels. */
  function place() {
    const w = innerWidth, h = innerHeight; eye.aspect = w / h; eye.updateProjectionMatrix();
    const d = h / (2 * T * box.height); rest.p.set((box.left + box.width / 2 - w / 2) / box.height, (h / 2 - box.top - box.height / 2) / box.height, -d);
  }
  /** Out of the view, under its lower edge: `x` in shares of its width from the middle. */
  function away(x) { const high = -T * rest.p.z; from.p.set(x * 2 * high * eye.aspect, -high - 0.7, rest.p.z); from.q.setFromEuler(_e.set(-0.3, 0.15, -0.3)); from.s = 0.9; }
  /** From the card's place in the world, as the walker's eye sees it, to the same place and size for this one. */
  function start(mesh) {
    if (!mesh) { away(0.2); return; }
    app.camera.updateMatrixWorld(); _m.copy(app.camera.matrixWorld).invert().multiply(mesh.matrixWorld).decompose(from.p, from.q, _s);
    const k = Math.tan(app.camera.fov * Math.PI / 360) / T, far = -from.p.z; from.s = _s.y; from.p.set(from.p.x, from.p.y, -far * k); // the sides stay, the depth gives the lens
  }
  function pose(dt) {
    const quick = calm(), to = over ? Math.PI : 0; let turns = false;
    if (quick) { turn.at = to; turn.v = 0; } else turns = turnWrist(turn, to, dt);
    _v.set(over || quick ? 0 : want.x, over || quick ? 0 : want.y, 0); lean.x += (_v.x - lean.x) * (1 - Math.exp(-dt * 10)); lean.y += (_v.y - lean.y) * (1 - Math.exp(-dt * 10));
    const leans = Math.abs(_v.x - lean.x) + Math.abs(_v.y - lean.y) > 0.002; if (!leans) lean.copy(_v); // a back at rest is flat to the last digit, for sharp type
    const k = ease(t), half = Math.sin(turn.at), flat = (1 + Math.cos(turn.at)) / 2;
    rest.q.setFromEuler(_e.set(REST[0] * flat + lean.y * LEAN, REST[1] * flat + lean.x * LEAN, REST[2] * flat, 'XYZ'));
    hand.position.lerpVectors(from.p, rest.p, k); hand.quaternion.copy(from.q).slerp(rest.q, k); hand.scale.setScalar(from.s + (1 - from.s) * k);
    // the wrist turns the card about its grip, and carries the grip over so that each side comes to rest on the same place
    _q.setFromEuler(_e.set(0, turn.at, SWAY * half, 'ZYX')); _s.set(GRIP[0], GRIP[1], 0).applyQuaternion(_q);
    _v.set(GRIP[0] * (2 * flat - 1), GRIP[1] + LIFT * half, 0).sub(_s).multiplyScalar(hand.scale.x).applyQuaternion(hand.quaternion); hand.position.add(_v); hand.quaternion.multiply(_q);
    const s = hand.scale.x; under.position.copy(hand.position).add(_s.set(0.012, -0.03, -0.08).multiplyScalar(s)); under.scale.set(s * SHAPE * 1.25 * Math.max(0.15, Math.abs(Math.cos(turn.at))), s * 1.18, 1); shade.uniforms.k.value = state === 'out' ? 0 : k * k;
    wall.uniforms.k.value = k; face.uniforms.grip.value = palm.visible ? smooth(0.6, 1, reach) : 0; bend();
    return turns || leans;
  }
  /** The bones of the hand: the first is the card's own place, the others bend from the wrist to an elbow that stays where it is, and take the wrist's turn back on the way. */
  function bend() {
    hand.updateMatrix(); bones[0].copy(hand.matrix).multiply(_m.makeTranslation(0, -LOW * (1 - smooth(0, 1, reach)), THICK * 0.6));
    const s = hand.scale.x, far = hand.position.z / rest.p.z, up = _a.set(0, 1, 0).applyQuaternion(hand.quaternion), wrist = _b.fromArray(WRIST).applyMatrix4(bones[0]);
    const elbow = _c.set(rest.p.x + ELBOW[0], Math.min(T * rest.p.z, rest.p.y - 1) + ELBOW[1], rest.p.z + ELBOW[2]).multiplyScalar(far); elbow.y = Math.min(elbow.y, wrist.y - 0.5 * s);
    const knee = _d.copy(wrist).addScaledVector(up, -0.35 * wrist.distanceTo(elbow));
    for (let i = 1; i <= BONES; i++) {
      const k = i / BONES, along = _v.subVectors(wrist, knee).multiplyScalar(2 - 2 * k).addScaledVector(_s.subVectors(knee, elbow), 2 * k), long = along.length(); along.divideScalar(long);
      _q.setFromUnitVectors(up, along).multiply(hand.quaternion).premultiply(_r.setFromAxisAngle(along, -turn.at * smooth(0, 1, k)));
      _s.copy(wrist).multiplyScalar((1 - k) ** 2).addScaledVector(knee, 2 * k * (1 - k)).addScaledVector(elbow, k * k); const wide = s + (far - s) * k;
      bones[i].compose(_s, _q, _v.set(wide, long / ARM, wide)).multiply(_m.makeTranslation(-WRIST[0], k * ARM - WRIST[1], -WRIST[2]));
    }
  }
  const stir = () => { asked = true; app.invalidate(); };
  function draw() {
    const now = performance.now(), dt = Math.min(0.1, (now - last) / 1000), { version } = face.uniforms.front.value; last = now;
    if (!asked && version === painted) return; // something of the world asks for a picture, which is not seen: the card stays on the canvas as it is
    asked = false; painted = version;
    if (state === 'in' && reach < 1) reach = Math.min(1, reach + dt / REACH); else if (state === 'in') t = Math.min(1, t + dt / FLY); else if (state === 'out') t = Math.max(0, t - dt / LEAVE);
    if (calm()) { t = state === 'out' ? 0 : 1; reach = 1; }
    if (state === 'out' && t === 0) { end(); return; }
    const moves = pose(dt) || t < 1;
    renderer.setRenderTarget(null); renderer.render(scene, eye);
    const m = body.matrixWorld.elements, at = { x: box.left + (box.width - innerWidth) / 2, y: box.top + (box.height - innerHeight) / 2, high: box.height };
    text.style.visibility = backSeen(m) ? 'visible' : ''; text.style.transform = `matrix3d(${backPose(m, innerHeight / (2 * T), at).map(v => v.toFixed(9))})`;
    if (moves) stir();
  }
  function end() {
    off?.(); off = null; state = ''; app.instead = null; text.style.visibility = text.style.transform = ''; want.set(0, 0); lean.set(0, 0); face.uniforms.front.value = null;
    const then = done; done = null; app.invalidate(); then?.();
  }
  /** The hand of the character that the visitor walks as. Without its file the card stands alone. */
  async function take(id) {
    if (held === id) return; held = id; palm.visible = false; if (state) stir(); // not the hand of another
    try {
      const got = await fetch(walkerFile(`hand-${id}`)); if (!got.ok) throw new Error(`hand-${id}.glb: ${got.status}`);
      const { scene: root } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(await got.arrayBuffer(), './'); if (held !== id) return;
      const tips = face.uniforms.tips.value.set(0, 0, 0, 0); root.updateMatrixWorld(true);
      root.traverse(o => {
        if (!o.isMesh) return;
        o.material.dispose(); o.material = flesh; o.renderOrder = 1; o.frustumCulled = false; const p = o.geometry.attributes.position;
        for (let i = 0; i < p.count; i++) { // how high over the lower edge the digits of each side lie, and how wide they are
          const { x, y, z } = _v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld); if (y < -0.48) continue;
          if (z > 0) { tips.x = Math.max(tips.x, y + 0.5); tips.y = Math.max(tips.y, Math.abs(x - THUMB)); } else { tips.z = Math.max(tips.z, y + 0.5); tips.w = Math.max(tips.w, Math.min(...FINGERS.map(f => Math.abs(x - f)))); }
        }
      });
      palm.traverse(o => o.geometry?.dispose()); palm.clear(); palm.add(root); palm.visible = true; if (state) stir();
    } catch (e) { if (held === id) held = null; console.warn(e); }
  }
  app.on('walker', ({ id }) => { if (held) take(id); });
  /**
   * Picks the card up. `front`, `back`: its pictures; `mesh`: the card as it lay, which has left the world already, or
   * null for one from the pile; `rect`: where the page keeps its place; `written`: the page's text of the back. The next picture of the world becomes the background.
   */
  function open({ front, back, mesh, rect, written }) {
    if (state) end();
    state = 'wait'; over = false; turn.at = turn.v = 0; t = 0; reach = mesh && palm.visible ? 0 : 1; box = rect; text = written; face.uniforms.front.value = front; face.uniforms.back.value = back; place(); start(mesh); take(app.walker);
    off = app.on('drawn', () => { off(); off = null; keep(); app.look.sharpen(); state = 'in'; last = performance.now(); app.instead = draw; asked = true; draw(); });
    app.invalidate();
  }
  /** Puts it away; `atOnce`: a walker goes on and wants to see the way. `then` runs at the end. */
  function close({ atOnce = false, then = null } = {}) {
    if (!state) { then?.(); return; }
    done = then; if (atOnce || state === 'wait' || calm()) { end(); return; }
    away(AWAY); state = 'out'; last = performance.now(); stir();
  }
  /** Before a card can be picked up: its programs and pictures go to the graphics chip, so that the pick-up does not wait for them. */
  async function ready(textures, wanted) {
    await take(app.walker); for (const x of textures) { await app.pictures.toChip?.(x, wanted); if (!wanted()) return; renderer.initTexture(x); } // one after a picture (world.js)
    face.uniforms.front.value ??= textures[0]; face.uniforms.back.value ??= textures[1];
    await Promise.all([renderer.compileAsync(scene, eye), renderer.compileAsync(passScene, eye)]);
  }
  return {
    open, close, ready,
    turn(on) { over = on; if (state) stir(); },
    /** How far the pointer is from the card's middle, -1 to 1 each way: the card leans that way. */
    lean(x, y) { want.set(THREE.MathUtils.clamp(x, -1, 1), THREE.MathUtils.clamp(y, -1, 1)); if (state && !over) stir(); },
    place(rect) { box = rect; if (state) { place(); stir(); } },
    get shown() { return !!state; },
  };
}
