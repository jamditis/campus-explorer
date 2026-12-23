import test from 'node:test';
import assert from 'node:assert/strict';
import { YEAR, dayOf, seasonOf, seasonAt } from '../viewer/season-math.js';
import { HABIT } from '../viewer/tree-grow-math.js';
import { GREEN, sheds } from '../viewer/treecards-math.js';

const KINDS = Object.keys(YEAR), lum = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
/** Every kind on a day, 25 trees of each. */
const on = (month, day) => KINDS.flatMap(name => Array.from({ length: 25 }, (_, i) => ({ name, ...seasonOf(dayOf(month, day), name, (i % 5) / 4, Math.floor(i / 5) / 4, GREEN[name]) })));
const mean = list => list.reduce((a, b) => a + b, 0) / list.length, turned = t => t.colour[0] > 1.15 * t.colour[1];

test('every kind that sheds has its year, in order, and an evergreen has none', () => {
  assert.deepEqual([...KINDS].sort(), Object.keys(HABIT).sort()); assert.ok(KINDS.every(sheds));
  for (const [k, { leaf, turn, fall, tones }] of Object.entries(YEAR)) {
    assert.ok(leaf[0] < leaf[1] && leaf[1] < turn[0] && turn[0] < turn[1] && fall[0] < fall[1] && turn[0] < fall[0] && turn[1] < fall[1], k); assert.equal(tones.length, 2);
    assert.ok(leaf[0] >= dayOf(4, 8) && leaf[1] <= dayOf(5, 24), `${k} opens in April and May`); assert.ok(turn[1] >= dayOf(10, 17) && turn[1] <= dayOf(11, 6), `${k} at its height`); assert.ok(fall[1] <= dayOf(11, 26), `${k} bare`);
  }
  for (const day of [1, 100, 200, 300, 360]) assert.deepEqual(seasonOf(day, 'WhitePine', 0.2, 0.7, GREEN.WhitePine), { down: 0, colour: GREEN.WhitePine });
});
test('summer is the campus as it stands without a season: all leaves, each tree in its own green', () => {
  for (const [m, d] of [[6, 21], [7, 19], [8, 31], [9, 20]]) for (const t of on(m, d)) { assert.equal(t.down, 0, t.name); t.colour.forEach((v, i) => assert.ok(Math.abs(v - GREEN[t.name][i]) < 1e-9, t.name)); }
});
test('the days of the dated photographs', () => {
  const april = on(4, 17), of = (list, name) => list.filter(t => t.name === name); // the maples' first leaves are out (2023 was early: they had most of them), the oaks bare
  assert.ok(mean(of(april, 'RedMaple').map(t => t.down)) < 0.9 && mean(of(april, 'PinOak').map(t => t.down)) > 0.97); assert.ok(lum(of(april, 'RedMaple')[0].colour) > 1.2 * lum(GREEN.RedMaple), 'young leaves are light');
  const early = on(10, 8); assert.ok(mean(early.map(t => t.down)) < 0.02); const share = mean(early.map(t => +turned(t))); assert.ok(share > 0.08 && share < 0.35, `${share} turned on 8 October`);
  const height = on(10, 27); assert.ok(mean(height.map(t => +turned(t))) > 0.75); assert.ok(mean(height.map(t => t.down)) < 0.45, 'most leaves still on');
  for (const [m, d] of [[12, 10], [2, 5], [11, 30], [4, 1], [12, 31], [1, 1]]) assert.ok(on(m, d).every(t => t.down === 1), `bare on ${m}/${d}`);
});
test('maples turn red and orange, locusts and tulip trees yellow, oaks and beeches brown', () => {
  const tone = k => seasonOf(YEAR[k].turn[1] + 8, k, 0.5, 0.5, GREEN[k]).colour, [red, orange, locust, tulip, oak, beech] = ['RedMaple', 'SugarMaple', 'HoneyLocust', 'TulipPoplar', 'PinOak', 'AmericanBeech'].map(tone), yellow = c => c[1] / c[0];
  assert.ok(yellow(red) < 0.35 && yellow(orange) > 0.35 && yellow(orange) < 0.55 && yellow(locust) > 0.6 && yellow(tulip) > 0.6); for (const brown of [oak, beech]) assert.ok(lum(brown) < 0.8 * lum(orange) && yellow(brown) > 0.4);
});
test('no tree jumps from one day to the next, nor over the new year', () => {
  for (const name of KINDS) for (const a of [0, 0.5, 1]) for (let day = 1; day <= 366; day++) {
    const [p, q] = [seasonOf(day, name, a, 0.5, GREEN[name]), seasonAt(day === 366 ? 1 : day + 1)(name, a, 0.5, GREEN[name])];
    assert.ok(Math.abs(p.down - q.down) < 0.09, `${name} ${day}`); p.colour.forEach((v, i) => { if (p.down < 1 || q.down < 1) assert.ok(Math.abs(v - q.colour[i]) < 0.03, `${name} ${day}: ${v} ${q.colour[i]}`); });
  }
});
