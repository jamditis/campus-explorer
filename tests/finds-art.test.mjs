import { test } from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';
import { readFileSync } from 'node:fs';

register('./three-hook.mjs', import.meta.url);
const THREE = await import('three');
const { createArt } = await import('../viewer/finds-art.js');
const { rockCoat } = await import('../viewer/finds-math.js');
const { rocks } = JSON.parse(readFileSync(new URL('../viewer/finds.json', import.meta.url), 'utf8')).art;

/** The rocks' meshes on the ground `height(x, z)`. */
function stood(height, list = rocks) {
  const out = [], world = { isLoaded: () => true, isReady: () => true, groundAt: height, addSolid() {}, removeSolid() {} };
  createArt({ THREE, world, scene: { add: m => out.push(m), remove() {} }, on: () => () => {}, invalidate() {} }, { rocks: list });
  return out;
}

test('the painted rocks are whole: no broken number, normals of length one', () => {
  for (const { geometry: { attributes: a } } of stood(() => 130)) {
    for (const k of ['position', 'normal', 'color']) assert.ok(a[k].array.every(Number.isFinite), k);
    for (let i = 0; i < a.normal.count; i += 7) assert.ok(Math.abs(Math.hypot(a.normal.getX(i), a.normal.getY(i), a.normal.getZ(i)) - 1) < 1e-3);
  }
});

test('no rock floats over a slope: all round its outline its skin goes into the ground', () => {
  for (const steep of [0, 0.2, 0.5, 0.7]) for (const rock of rocks.slice(0, 14)) {
    const height = x => 130 + steep * (x - rock.x), [{ geometry: { attributes: { position: p } } }] = stood(height, [rock]), under = new Set(); let top = -9;
    for (let i = 0; i < p.count; i++) {
      const over = p.getY(i) - height(p.getX(i)), turn = Math.floor((Math.atan2(p.getZ(i) - rock.z, p.getX(i) - rock.x) / Math.PI + 1) * 6) % 12;
      if (over <= 0) under.add(turn); top = Math.max(top, over);
    }
    assert.equal(under.size, 12, `rock ${rock.id} at a slope of ${steep}: ${[...under].sort()}`);
    assert.ok(top > 0.2, `rock ${rock.id} at a slope of ${steep} shows ${top.toFixed(2)} m`);
  }
});

test('a rock with several coats shows each of them in patches, the same on every visit', () => {
  const share = [0, 0, 0, 0], N = 4000;
  for (let i = 0; i < N; i++) { // points spread over the half above the ground
    const y = (i + 0.5) / N, a = i * 2.39996, r = Math.sqrt(1 - y * y), k = rockCoat(247, [r * Math.cos(a), y, r * Math.sin(a)], 4);
    share[k]++;
  }
  for (const n of share) assert.ok(n / N > 0.08 && n / N < 0.55, `shares ${share.map(n => (n / N).toFixed(2))}`);
  assert.equal(rockCoat(247, [0.3, 0.6, 0.2], 4), rockCoat(247, [0.3, 0.6, 0.2], 4));
  assert.equal(rockCoat(3, [0.3, 0.6, 0.2], 1), 0);
});
