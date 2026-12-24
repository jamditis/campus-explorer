import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BLOCK, BRICK, PAVER, paverPixels } from '../viewer/pavers-math.js';

test('paver tile: mid-grey mean, darker joints, block tones within the spread', () => {
  const p = paverPixels(), n = PAVER.px;
  let sum = 0;
  for (let i = 0; i < p.length; i += 4) sum += p[i];
  const mean = sum / (n * n);
  assert.ok(mean > 150 && mean < 170, `mean ${mean}`); // look.js scales every texture by 2.7 (sRGB 160 ~ linear 0.37)
  const at = (x, y) => p[(y * n + x) * 4];
  assert.ok(at(1, 1) < 125 && p[3] < 100, 'a joint is darker and low'); // the tile starts on a joint corner
  const blocks = [];
  for (let row = 0; row < 16; row++) blocks.push(at(48, row * 32 + 16)); // centre of a block, one per row
  for (const b of blocks) assert.ok(b >= 164 * 0.92 && b <= 164 * 1.08, `block ${b}`); // spread plus grain
  assert.ok(new Set(blocks).size > 4, 'blocks vary in tone');
});

test('brick tile: mid-grey mean, 12 x 36 running bond, lighter joints', () => {
  const p = paverPixels(BRICK), n = BRICK.px;
  let sum = 0;
  for (let i = 0; i < p.length; i += 4) sum += p[i];
  const mean = sum / (n * n);
  assert.ok(mean > 155 && mean < 165, `mean ${mean}`);
  const joint = (x, y) => p[(y * n + x) * 4 + 3] < 100; // alpha is height: joints are low
  const courses = [], heads = [];
  for (let y = 0; y < n; y++) if (joint(10, y) && !joint(10, (y + n - 1) % n)) courses.push(y);
  for (let x = 0; x < n; x++) if (joint(x, 8) && !joint((x + n - 1) % n, 8)) heads.push(x);
  assert.equal(courses.length, 36);
  assert.equal(heads.length, 12);
  assert.ok(!joint(heads[0], 24), 'the next course is half a brick along');
  assert.ok(joint((heads[0] + 24) % n, 24));
  assert.ok(Math.abs(BRICK.size / 36 - 0.0677) < 0.0005); // three courses to 8 inches
});

test('square blocks: 12 x 12 in running bond, pale joints, one at the height of a window head', () => {
  const p = paverPixels(BLOCK), n = BLOCK.px;
  let sum = 0;
  for (let i = 0; i < p.length; i += 4) sum += p[i];
  const mean = sum / (n * n);
  assert.ok(mean > 152 && mean < 168, `mean ${mean}`);
  const joint = (x, y) => p[(y * n + x) * 4 + 3] < 100;
  const courses = [];
  for (let y = 0; y < n; y++) if (joint(12, y) && !joint(12, (y + n - 1) % n)) courses.push(y);
  assert.equal(courses.length, 12);
  // the texture's rows run up the wall from height 0; a joint starts at 140.50 m, within half a pixel (2 mm)
  const y = (140.5 / BLOCK.size % 1) * n;
  assert.ok(Math.min(...courses.map(c => Math.abs(c - y))) < 0.5, `${courses} against ${y}`);
  assert.ok(joint(0, courses[0] + 20) !== joint(0, (courses[0] + 68) % n), 'each course is half a block along');
});

test('herringbone: every cell in a 2 x 1 brick, both ways, a seamless 16-cell tile with a mid-grey mean', async () => {
  const { HERRING, herringBrick, herringbonePixels } = await import('../viewer/pavers-math.js');
  const cells = new Map();
  for (let y = -8; y < 24; y++) for (let x = -8; x < 24; x++) {
    const k = herringBrick(x, y).join();
    cells.set(k, [...(cells.get(k) ?? []), [x, y]]);
  }
  let along = 0, across = 0;
  for (const [k, cs] of cells) {
    const inside = cs.filter(([x, y]) => x >= -8 && x < 24 && y >= -8 && y < 24);
    if (cs.length !== 2) continue; // a brick cut by the test window
    const [[x0, y0], [x1, y1]] = inside;
    assert.equal(Math.abs(x1 - x0) + Math.abs(y1 - y0), 1, `brick ${k} is two touching cells`);
    if (y0 === y1) along++; else across++;
  }
  assert.ok(along > 100 && Math.abs(along - across) < along * 0.1, `${along} along, ${across} across`);
  const p = herringbonePixels(), n = HERRING.px;
  let sum = 0;
  for (let i = 0; i < p.length; i += 4) sum += p[i];
  const mean = sum / (n * n);
  assert.ok(mean > 150 && mean < 170, `mean ${mean}`);
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
    assert.deepEqual(herringBrick(x + 16, y).slice(0, 1), herringBrick(x, y).slice(0, 1)); // the tile repeats
  }
});

test('flagstone: stones of random shape in a seamless tile, pale joints, tan and grey, a mid-grey mean', async () => {
  const { FLAG, flagstonePixels } = await import('../viewer/pavers-math.js');
  const p = flagstonePixels(), n = FLAG.px, at = (x, y) => (((y + n) % n) * n + ((x + n) % n)) * 4;
  let sum = 0, joints = 0, edges = 0; const joint = i => p[i + 3] < 120;
  for (let i = 0; i < p.length; i += 4) { sum += (p[i] + p[i + 1] + p[i + 2]) / 3; joints += joint(i); edges += p[i + 3] > 84 && p[i + 3] < 186; }
  assert.ok(edges / (n * n) > 0.03, `edges ${edges / (n * n)}: a joint has a soft edge at every angle, no steps`);
  assert.ok(sum / (n * n) > 150 && sum / (n * n) < 170, `mean ${sum / (n * n)}`);
  assert.ok(joints / (n * n) > 0.04 && joints / (n * n) < 0.14, `joints ${joints / (n * n)}`);
  // every stone is one patch of ground closed by joints: flood them, over the tile's edges too
  const seen = new Uint8Array(n * n), stones = [];
  for (let s = 0; s < n * n; s++) {
    if (seen[s] || joint(s * 4)) continue;
    const todo = [s], tone = [p[s * 4], p[s * 4 + 1], p[s * 4 + 2]]; let area = 0; seen[s] = 1;
    while (todo.length) {
      const c = todo.pop(), x = c % n, y = (c - x) / n; area++;
      for (const i of [at(x + 1, y), at(x - 1, y), at(x, y + 1), at(x, y - 1)]) if (!seen[i / 4] && !joint(i)) { seen[i / 4] = 1; todo.push(i / 4); }
    }
    if (area > 30) stones.push({ m2: area * (FLAG.size / n) ** 2, tone }); // less is a corner where three joints meet
  }
  assert.equal(stones.length, FLAG.cells ** 2);
  for (const s of stones) assert.ok(s.m2 > 0.12 && s.m2 < 1.3, `a stone of ${s.m2} m2`);
  const warm = stones.map(s => s.tone[0] / s.tone[2]);
  assert.ok(Math.max(...warm) > 1.12 && Math.min(...warm) < 1.0, 'some tan, some blue-grey');
  assert.ok(new Set(stones.map(s => s.tone[1])).size > 12, 'the stones differ in lightness');
});

test('octagons: 116 stones and as many squares in a seamless tile, rows square to the Student Center, pale joints', async () => {
  const { OCTAGON, octagonPixels, octagonStone } = await import('../viewer/pavers-math.js');
  const p = octagonPixels(), n = OCTAGON.px, L = OCTAGON.size; let sum = 0, tan = 0, pink = 0; const joints = [];
  for (let i = 0; i < p.length; i += 4) { sum += (p[i] + p[i + 1] + p[i + 2]) / 3; if (p[i + 3] < 100) joints.push(p[i + 1]); else if (p[i] > p[i + 2] * 1.05) tan++; else if (p[i] < p[i + 2]) pink++; }
  assert.ok(sum / (n * n) > 150 && sum / (n * n) < 170, `mean ${sum / (n * n)}`);
  assert.ok(joints.reduce((a, b) => a + b) / joints.length > 175 && joints.length / (n * n) > 0.03 && joints.length / (n * n) < 0.16, `joints ${joints.length / (n * n)}`);
  assert.ok(tan > 0.2 * n * n && pink > 0.02 * n * n, 'warm stones and cooler ones');
  const share = [0, 0], seen = [new Set(), new Set()], wrap = v => ((v % 58) + 58) % 58;
  for (let y = 0; y < 200; y++) for (let x = 0; x < 200; x++) {
    const X = (x + 0.37) * L / 200, Y = (y + 0.37) * L / 200, [k, a, b, e] = octagonStone(X, Y);
    share[k]++; seen[k].add(`${wrap(2 * a - 5 * b)},${wrap(5 * a + 2 * b)}`); assert.ok(e >= 0 && e < 0.08);
    for (const [u, v] of [[X + L, Y], [X, Y + L]]) { const o = octagonStone(u, v); assert.equal(o[0], k); assert.ok(Math.abs(o[3] - e) < 1e-9, 'the tile repeats'); }
  }
  assert.deepEqual(seen.map(s => s.size), [116, 116]); assert.ok(Math.abs(share[1] / 40000 - 0.172) < 0.01, `squares ${share[1] / 40000}`); // 3 - 2 sqrt 2
  // from an octagon's middle, a row's next one is 0.21 m along the building's front, which runs 23.4 degrees off the x axis
  const side = L / OCTAGON.repeat, at = (i, j) => [(2 * i - 5 * j) * side / 29, (5 * i + 2 * j) * side / 29], d = at(1, -1);
  assert.ok(Math.abs(Math.hypot(...d) - 0.213) < 0.003); assert.ok(Math.abs(Math.atan2(d[1], d[0]) * 180 / Math.PI - 23.4) < 0.3);
});
