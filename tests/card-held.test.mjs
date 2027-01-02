// The card in the hand (viewer/card-held.js) and the hands that hold it, with their real files.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { register } from 'node:module';
import { NOTCH_AT, SHAPE, STUB_AT } from '../viewer/card-art.js';
import { backPose, backSeen, turnWrist } from '../viewer/cards-math.js';

register('./three-hook.mjs', import.meta.url);
globalThis.self ??= globalThis;
const THREE = await import('three'), { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js'), { MeshoptDecoder } = await import('three/addons/libs/meshopt_decoder.module.js'), { cardShape } = await import('../viewer/card-held.js');

test('the card is a ticket 1 high with its picture on the whole of each side', () => {
  const g = cardShape(); g.computeBoundingBox(); const { min, max } = g.boundingBox;
  assert.ok(Math.abs(max.y - min.y - 1) < 1e-6 && Math.abs(max.x - min.x - SHAPE) < 1e-6 && max.z > 0.005 && max.z < 0.02);
  const p = g.attributes.position, uv = g.attributes.uv; for (let i = 0; i < p.count; i++) assert.ok(Math.abs(uv.getX(i) - p.getX(i) / SHAPE - 0.5) < 1e-5 && Math.abs(uv.getY(i) - p.getY(i) - 0.5) < 1e-5);
  let notch = 1; for (let i = 0; i < p.count; i++) if (Math.abs(p.getY(i) - STUB_AT + 0.5) < 1e-4) notch = Math.min(notch, Math.abs(p.getX(i))); assert.ok(Math.abs(notch - SHAPE / 2 + NOTCH_AT) < 1e-3);
});

test('the text of the back lies on the card in every pose, and flat on its place at rest', () => {
  const W = 390, H = 844, T = Math.tan(14 * Math.PI / 180), eye = new THREE.PerspectiveCamera(28, W / H, 0.1, 60), f = H / (2 * T), box = { x: 3, y: -42, high: 501 }, half = [box.high * SHAPE / 2, box.high / 2];
  const hand = new THREE.Group(), body = new THREE.Group(), v = new THREE.Vector3(); hand.add(body); hand.position.set(box.x / box.high, -box.y / box.high, -f / box.high);
  const pose = turn => { body.rotation.y = turn; hand.updateMatrixWorld(true); return body.matrixWorld.elements; };
  const near = (a, b, what) => assert.ok(Math.abs(a - b) < 1e-6, `${what}: ${a}, not ${b}`);
  // the third column moves nothing: the text has no depth
  backPose(pose(Math.PI), f, box).forEach((n, i) => { if (i >> 2 !== 2) near(n, i % 5 ? 0 : 1, `at rest, number ${i}`); });
  hand.rotation.set(0.1, -0.2, 0.05); hand.scale.setScalar(0.7); hand.position.x += 0.2;
  for (const turn of [0, 0.8, 1.5, 1.7, 2.6, Math.PI]) {
    const m = pose(turn), c = backPose(m, f, box);
    const at = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => {
      const x = sx * half[0], y = sy * half[1], w = c[3] * x + c[7] * y + c[15], p = [(c[0] * x + c[4] * y + c[12]) / w, (c[1] * x + c[5] * y + c[13]) / w];
      v.set(-sx * SHAPE / 2, -sy / 2, 0).applyMatrix4(body.matrixWorld).project(eye); near(p[0] + box.x, v.x * W / 2, 'across'); near(p[1] + box.y, -v.y * H / 2, 'down'); return p;
    });
    const area = at.reduce((s, [x, y], i) => s + x * at[(i + 1) % 4][1] - y * at[(i + 1) % 4][0], 0); assert.equal(backSeen(m), area > 0, `turned by ${turn}`); // mirrored: seen from the front
  }
});

test('each character has a hand that holds both sides on empty parts of the stub', async () => {
  for (const id of ['hawk', 'hawkette', 'screech']) {
    const url = new URL(`../models/walkers/hand-${id}.glb`, import.meta.url), b = readFileSync(url); assert.ok(statSync(url).size < 80e3);
    const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), './'), meshes = []; scene.updateMatrixWorld(true); scene.traverse(o => { if (o.isMesh) meshes.push(o); });
    assert.equal(meshes.length, 1); const [{ geometry: g, matrixWorld }] = meshes, v = new THREE.Vector3(), on = { front: 0, back: 0 }; assert.ok(g.index.count / 3 < 12500 && g.attributes.color);
    for (let i = 0; i < g.attributes.position.count; i++) {
      v.fromBufferAttribute(g.attributes.position, i).applyMatrix4(matrixWorld); if (v.y < -0.48) continue; // under the words of the stub
      const side = v.z > 0 ? 'front' : 'back', x = (side === 'front' ? v.x : -v.x) / SHAPE + 0.5; on[side]++; // from the left edge, as one reads that side
      assert.ok(v.y < STUB_AT - 0.5, `${id}: over the line of holes at ${v.y}`);
      const [from, to] = side === 'front' ? [0.14, 0.64] : [0.52, 0.83]; assert.ok(x > from && x < to, `${id}: on the words or the stamp of the ${side} at ${x}`);
    }
    assert.ok(on.front > 5 && on.back > 5, `${id}: does not hold the card from both sides`);
  }
});

test('the wrist starts softly, swings a little past the end, rests there, and turns round on the way', () => {
  const run = (turn, to, seconds, fps = 60) => { let most = -Infinity, n = 0; for (; n < seconds * fps && turnWrist(turn, to, 1 / fps); n++) most = Math.max(most, turn.at); return { most, seconds: n / fps }; };
  const turn = { at: 0, v: 0 }; turnWrist(turn, Math.PI, 1 / 60); assert.ok(turn.at > 0 && turn.at < 0.04, `starts with ${turn.at}`);
  const there = run(turn, Math.PI, 3); assert.equal(turn.at, Math.PI); assert.ok(there.most > Math.PI + 0.01 && there.most < Math.PI + 0.12, `past the end by ${there.most - Math.PI}`); assert.ok(there.seconds < 1.3, `${there.seconds} s`);
  run(turn, 0, 0.2); const at = turn.at; assert.ok(at > 0.3 && at < Math.PI); turnWrist(turn, Math.PI, 1 / 60); assert.ok(Math.abs(turn.at - at) < 0.3, 'jumps when it turns round'); run(turn, Math.PI, 3); assert.equal(turn.at, Math.PI);
  const slow = { at: 0, v: 0 }, quick = { at: 0, v: 0 }; for (let i = 0; i < 3; i++) turnWrist(slow, Math.PI, 0.1); for (let i = 0; i < 36; i++) turnWrist(quick, Math.PI, 1 / 120); assert.ok(Math.abs(slow.at - quick.at) < 0.02, 'goes by the frame rate');
});

test('a hand whose file does not come leaves the card alone, and not in the hand of another', () => {
  const code = readFileSync(new URL('../viewer/card-held.js', import.meta.url), 'utf8'), take = code.slice(code.indexOf('async function take'), code.indexOf("app.on('walker'"));
  assert.ok(take.indexOf('palm.visible = false') < take.indexOf('await fetch'));
});
