import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { reliefPixels } from '../viewer/relief-math.js';
import { PAVER, BRICK, HERRING, FLAG, OCTAGON, RUBBLE, paverPixels, herringbonePixels, flagstonePixels, octagonPixels } from '../viewer/pavers-math.js';
import { RIB, ribPixels } from '../viewer/ribs-math.js';
import { PICTURES } from '../viewer/aside-jobs.js';

const normal = (n, i) => [0, 1, 2].map(k => n[4 * i + k] / 127.5 - 1);
/** RGBA pixels of a height field, px x px, its heights (0 to 255) in alpha. */
const field = (px, h) => { const p = new Uint8Array(px * px * 4); for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) p[4 * (y * px + x) + 3] = h(x, y); return p; };

test('a slope of the heights is the same slope in the normal map, in metres', () => {
  // a ridge across u: 32 texels of 1 cm up, 32 down, one texel up = 5 mm: 26.6 degrees
  const px = 64, up = 2, n = reliefPixels(field(px, x => up * (x < 32 ? x : 64 - x)), px, 0.64, 0.005 / up * 255);
  for (const [x, sign] of [[10, -1], [50, 1]]) {
    const [a, b, c] = normal(n, 7 * px + x);
    assert.ok(Math.abs(a / c - sign * 0.5) < 0.02, `u ${x}: ${a / c}`); assert.ok(Math.abs(b) < 0.01);
  }
  const v = reliefPixels(field(px, (x, y) => up * (y < 32 ? y : 64 - y)), px, 0.64, 0.005 / up * 255), [a, b, c] = normal(v, 10 * px + 7);
  assert.ok(Math.abs(b / c + 0.5) < 0.02 && Math.abs(a) < 0.01, 'a row further is further along v');
});

const DRAWN = { pavers: [PAVER, paverPixels], brick: [BRICK, paverPixels], herringbone: [HERRING, herringbonePixels], flagstone: [FLAG, flagstonePixels], rubble: [RUBBLE, flagstonePixels], octagon: [OCTAGON, octagonPixels], ribbed: [RIB, ribPixels] };

test('the relief of drawn stones: flat faces, edges that lean both ways alike, no seam where the picture repeats', () => {
  for (const [name, [def, pixels]] of Object.entries(DRAWN)) {
    const { px, size, relief } = def, n = reliefPixels(pixels(def), px, size, relief); let flat = 0, u = 0, v = 0, steep = 1;
    for (let i = 0; i < px * px; i++) {
      const [a, b, c] = normal(n, i); u += a; v += b; steep = Math.min(steep, c); if (c > 0.995) flat++;
      assert.ok(Math.abs(Math.hypot(a, b, c) - 1) < 0.02);
    }
    assert.ok(flat / px ** 2 > 0.6, `${name}: ${flat / px ** 2} of the picture is flat`);
    assert.ok(Math.abs(u) / px ** 2 < 0.005 && Math.abs(v) / px ** 2 < 0.005, `${name} leans to one side`); // level is 128 of 255, a half step
    // a joint or a groove shows, and no edge is a cliff: from 15 to 60 degrees
    assert.ok(steep < Math.cos(15 * Math.PI / 180) && steep > Math.cos(60 * Math.PI / 180), `${name}: steepest ${Math.acos(steep) * 180 / Math.PI}`);
  }
});

test('no surface takes its relief from how a picture changes from one pixel to the next', () => {
  // near the camera that gave each pixel of a rail or a stone a light of its own, and joints torn edges
  const look = readFileSync(new URL('../viewer/ground-look.js', import.meta.url), 'utf8');
  assert.doesNotMatch(look, /dFd[xy]\(\s*tpH/);
  for (const name of Object.keys(DRAWN)) assert.equal(PICTURES[name].normals(PICTURES[name].pixels).length, PICTURES[name].w * PICTURES[name].h * 4, `${name} has a normal map of its own heights`);
});
