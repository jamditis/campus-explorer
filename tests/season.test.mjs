import test from 'node:test';
import assert from 'node:assert/strict';
import { YEAR, SORTS, TURN_GLSL, goldOf, dayOf, seasonOf, seasonAt, reachOf, woodsOn, woodsBare, lawnOn, LAWN_DAYS, followsDate } from '../viewer/season-math.js';
import { WINTER_PATCH } from '../viewer/wear-math.js';
import { HABIT } from '../viewer/tree-grow-math.js';
import { GREEN, gapsOf, sheds } from '../viewer/treecards-math.js';
import { CROWN_GREEN, LAWN_TONE } from '../viewer/farview-math.js';

const KINDS = Object.keys(YEAR), lum = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
/** Every kind on a day, 25 trees of each. */
const on = (month, day) => KINDS.flatMap(name => Array.from({ length: 25 }, (_, i) => ({ name, ...seasonOf(dayOf(month, day), name, (i % 5) / 4, Math.floor(i / 5) / 4, GREEN[name]) })));
const mean = list => list.reduce((a, b) => a + b, 0) / list.length, turned = t => t.colour[0] > 1.15 * t.colour[1], begun = t => t.turn[3] > 0.25; // begun: a fifth of the tufts is no longer green

test('every kind that sheds has its year, in order, and an evergreen has none', () => {
  assert.deepEqual([...KINDS].sort(), Object.keys(HABIT).sort()); assert.ok(KINDS.every(sheds));
  for (const [k, { leaf, turn, fall, tones }] of Object.entries(YEAR)) {
    assert.ok(leaf[0] < leaf[1] && leaf[1] < turn[0] && turn[0] < turn[1] && fall[0] < fall[1] && turn[0] < fall[0] && turn[1] < fall[1], k); assert.equal(tones.length >= 2, true);
    assert.ok(leaf[0] >= dayOf(4, 8) && leaf[1] <= dayOf(5, 24), `${k} opens in April and May`); assert.ok(turn[1] >= dayOf(10, 17) && turn[1] <= dayOf(11, 6), `${k} at its height`); assert.ok(fall[1] <= dayOf(11, 26), `${k} bare`);
  }
  for (const day of [1, 100, 200, 300, 360]) assert.deepEqual(seasonOf(day, 'WhitePine', 0.2, 0.7, GREEN.WhitePine), { down: 0, colour: GREEN.WhitePine, green: GREEN.WhitePine, turn: [0, 0, 0, 0] });
});
test('summer is the campus as it stands without a season: all leaves, each tree in its own green', () => {
  for (const [m, d] of [[6, 21], [7, 19], [8, 31], [9, 20]]) for (const t of on(m, d)) { assert.equal(t.down, 0, t.name); t.colour.forEach((v, i) => assert.ok(Math.abs(v - GREEN[t.name][i]) < 1e-9, t.name)); }
});
test('the days of the dated photographs', () => {
  const april = on(4, 17), of = (list, name) => list.filter(t => t.name === name); // the maples' first leaves are out (2023 was early: they had most of them), the oaks bare
  assert.ok(mean(of(april, 'RedMaple').map(t => t.down)) < 0.9 && mean(of(april, 'PinOak').map(t => t.down)) > 0.97); assert.ok(lum(of(april, 'RedMaple')[0].colour) > 1.2 * lum(GREEN.RedMaple), 'young leaves are light');
  const early = on(10, 8); assert.ok(mean(early.map(t => t.down)) < 0.02); const share = mean(early.map(t => +begun(t))); assert.ok(share > 0.1 && share < 0.5, `${share} have begun to turn on 8 October`); assert.ok(mean(early.map(t => +turned(t))) < 0.2, 'and most crowns are green');
  const height = on(10, 27); assert.ok(mean(height.map(t => +turned(t))) > 0.75); assert.ok(mean(height.map(t => t.down)) < 0.45, 'most leaves still on');
  for (const [m, d] of [[12, 10], [2, 5], [11, 30], [4, 1], [12, 31], [1, 1]]) assert.ok(on(m, d).every(t => t.down === 1), `bare on ${m}/${d}`);
});
test('a row of maples is not of one colour: crimson to orange-red, orange to yellow, and no step on the way', () => {
  for (const [k, from, to] of [['RedMaple', 0.12, 0.25], ['SugarMaple', 0.32, 0.6]]) {
    const row = Array.from({ length: 101 }, (_, i) => seasonOf(dayOf(11, 8), k, 0.5, i / 100, GREEN[k]).turn), part = row.map(c => c[1] / c[0]); assert.ok(part[0] < from && part[100] > to, `${k} ${part[0]} ${part[100]}`);
    for (let i = 1; i <= 100; i++) for (const c of [0, 1, 2]) assert.ok(Math.abs(row[i][c] - row[i - 1][c]) < 0.005); for (const c of row) assert.ok(lum(c) < 0.3, 'darker than the sky');
  }
});
test('maples turn red and orange, locusts and tulip trees yellow, oaks and beeches brown', () => {
  const tone = k => seasonOf(YEAR[k].turn[1] + 8, k, 0.5, 0.5, GREEN[k]).colour, [red, orange, locust, tulip, oak, beech] = ['RedMaple', 'SugarMaple', 'HoneyLocust', 'TulipPoplar', 'PinOak', 'AmericanBeech'].map(tone), yellow = c => c[1] / c[0];
  assert.ok(yellow(red) < 0.35 && yellow(orange) > 0.35 && yellow(orange) < 0.55 && yellow(locust) > 0.6 && yellow(tulip) > 0.6); for (const brown of [oak, beech]) assert.ok(lum(brown) < 0.8 * lum(orange) && yellow(brown) > 0.4);
});
test('a crown turns tuft by tuft: its colour on the mean is that of its tufts, each green, gold or at its tone, and none is left green at the end', () => {
  const at = (x, green, [r, g, b, on], late) => { const s = (a, c, v) => { const t = Math.min(1, Math.max(0, (v - a) / (c - a))); return t * t * (3 - 2 * t); }, v = on - 1.2 * late, gold = goldOf([r, g, b]); return green.map((u, i) => { const k = u + (gold[i] - u) * s(0, 0.1, v); return k + ([r, g, b][i] - k) * s(0.25, 0.35, v); }); }; // TURN_GLSL
  for (const n of ['1.200', '0.250', '0.100', '0.350']) assert.ok(TURN_GLSL.includes(n), n);
  for (const name of KINDS) for (const day of [280, 290, 300, 310]) { const t = seasonOf(day, name, 0.4, 0.6, GREEN[name]), all = Array.from({ length: 200 }, (_, i) => at(0, t.green, t.turn, (i + 0.5) / 200)); t.colour.forEach((v, i) => near(v, mean(all.map(c => c[i])), 0.006, `${name} ${day}`)); }
  const late = seasonOf(YEAR.RedMaple.turn[0] + 1.6 * (YEAR.RedMaple.turn[1] - YEAR.RedMaple.turn[0]), 'RedMaple', 0.5, 0.5, GREEN.RedMaple); late.colour.forEach((v, i) => near(v, late.turn[i], 0.02));
});
test('no tree jumps from one day to the next, nor over the new year', () => {
  for (const name of KINDS) for (const a of [0, 0.5, 1]) for (let day = 1; day <= 366; day++) {
    const [p, q] = [seasonOf(day, name, a, 0.5, GREEN[name]), seasonAt(day === 366 ? 1 : day + 1).of(name, a, 0.5, GREEN[name])];
    assert.ok(Math.abs(p.down - q.down) < 0.09, `${name} ${day}`); p.colour.forEach((v, i) => { if (p.down < 1 || q.down < 1) assert.ok(Math.abs(v - q.colour[i]) < 0.03, `${name} ${day}: ${v} ${q.colour[i]}`); });
  }
});
test('a kind says how far its trees are, so that nothing grows that none of them wears', () => {
  for (const name of KINDS) for (let day = 1; day <= 366; day += 3) {
    const [least, most] = reachOf(day, name), S = seasonAt(day); assert.ok(least <= most); assert.deepEqual(S.reach(name), [least, most]); assert.ok(S.most >= most);
    for (const a of [0, 0.3, 0.7, 1]) { const { down } = S.of(name, a, 0.5, GREEN[name]); assert.ok(down >= least - 1e-9 && down <= most + 1e-9, `${name} ${day}`); }
  }
  assert.deepEqual(seasonAt(dayOf(12, 23)).reach('RedMaple'), [1, 1]); assert.equal(seasonAt(dayOf(6, 21)).most, 0); assert.deepEqual(seasonAt(dayOf(12, 23)).reach('WhitePine'), [0, 0]);
});
/** A row of woodsOn. */
const wood = (list, i) => { const [r, g, b, down, x, y, z, sheds] = list.slice(i * 8, i * 8 + 8), green = CROWN_GREEN[0]; return { colour: [r + green[0] * x, g + green[1] * y, b + green[2] * z], down, sheds }; };
test('the woods beyond stand in summer as they are painted, and on every day as the trees before them do', () => {
  const N = SORTS.length, summer = woodsOn(null); assert.equal(summer.length, (N + 1) * 8);
  for (const list of [summer, woodsOn(dayOf(6, 21)), woodsOn(dayOf(9, 22))]) for (let i = 0; i <= N; i++) { const w = wood(list, i); assert.equal(w.down, 0); w.colour.forEach((v, k) => assert.ok(Math.abs(v - CROWN_GREEN[0][k]) < 1e-6)); }
  assert.ok(woodsBare(summer) === 0); near(woodsBare(woodsOn(dayOf(12, 23))), wood(summer, N).sheds, 1e-6); // only the needles are left
  const pines = wood(summer, N).sheds; assert.ok(pines > 0.8 && pines < 0.98, 'a few evergreens');
  for (const [m, d] of [[4, 28], [5, 6], [10, 8], [10, 24], [11, 8], [11, 20]]) {
    const list = woodsOn(dayOf(m, d)), leaves = on(m, d), down = mean(leaves.map(t => gapsOf(t.down))), all = wood(list, N); near(all.down, down * all.sheds, 0.09, `${m}/${d} down`);
    if (all.down > 0.45) continue; const red = t => t.colour[0] / t.colour[1], trees = [...leaves, ...Array(25).fill({ down: 0, colour: GREEN.WhitePine })], seen = trees.map(t => 1 - gapsOf(t.down)); near(red(all), red({ colour: [0, 1].map(k => mean(trees.map((t, i) => t.colour[k] * seen[i]))) }), 0.25, `${m}/${d} colour`);
  }
  const height = woodsOn(dayOf(10, 24)), hues = Array.from({ length: N }, (_, i) => wood(height, i)).map(w => w.colour[0] / w.colour[1]); assert.ok(Math.max(...hues) > 2.2 && Math.min(...hues) < 0.9, 'some red, some still green');
});
const near = (a, b, e, m) => assert.ok(Math.abs(a - b) <= e, `${m ?? ''} ${a} is not ${b}`);
test('a crown that has lost a third of its leaves still hides most of what is behind it, and all leaves down is all bare', () => {
  assert.equal(gapsOf(0), 0); near(gapsOf(1), 1, 1e-9); assert.ok(gapsOf(0.33) < 0.16 && gapsOf(0.7) < 0.5); for (let d = 0; d < 1; d += 0.05) assert.ok(gapsOf(d + 0.05) > gapsOf(d));
});
test('the trees follow the date unless a link wants summer, and the address goes over a link', () => {
  assert.equal(followsDate(null, true), false, 'a link with s=1'); assert.equal(followsDate(null, false), true); assert.equal(followsDate('1', true), true); assert.equal(followsDate('0', false), false);
  assert.equal(followsDate(null), true); assert.equal(followsDate('0'), false); assert.equal(followsDate('x'), true);
});
test('the lawns are olive and a little darker from late December to the middle of March, uneven to straw, and as green as ever from May to the middle of November', () => {
  const light = ([r, g, b]) => 0.2126 * r + 0.7152 * g + 0.0722 * b, summer = light(LAWN_TONE);
  const on = (m, d, patch) => LAWN_TONE.map((v, i) => v * (1 + (lawnOn(dayOf(m, d))[i] - 1) * (WINTER_PATCH.lush[i] * (1 - patch) + WINTER_PATCH.straw[i] * patch)));
  for (const day of [null, dayOf(5, 1), dayOf(7, 4), dayOf(10, 27), dayOf(11, 15)]) assert.deepEqual([...lawnOn(day)], [1, 1, 1]);
  for (const [m, d] of [[12, 23], [1, 1], [2, 17], [3, 10]]) {
    const w = on(m, d, 0.5), lush = on(m, d, 0), straw = on(m, d, 1); near(w[0] / w[1], 0.84, 0.05, 'olive'); assert.ok(light(w) > 0.05 && light(w) < summer, `${light(w)}`);
    assert.ok(lush[0] / lush[1] < 0.78 && straw[0] / straw[1] > 0.95, `${lush} ${straw}`); near(light(lush), light(straw), 0.02, 'patches differ in hue more than in light');
  }
  for (let day = 1; day <= 366; day++) { const a = lawnOn(day), b = lawnOn(day % 366 + 1); a.forEach((v, i) => near(v, b[i], 0.021, `no day snaps: ${day}`)); }
  assert.deepEqual(seasonAt(dayOf(1, 1)).lawn, lawnOn(dayOf(1, 1))); assert.ok(LAWN_DAYS.fade[1] < 366);
});
