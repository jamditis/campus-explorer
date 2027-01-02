// The campus's own list of props (viewer/campus-props.json, tools/places/build_campus_props.py): whole rows of kinds
// that the kit has, and no made-up plates.
//   node --test tests/campus-props.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = name => JSON.parse(readFileSync(new URL(`../viewer/${name}`, import.meta.url)));

test('the campus list draws with the kit of the towns', () => {
  const list = read('campus-props.json'), { kinds } = read('kit.json');
  assert.equal(list.plain, true);
  assert.equal(list.rows.length % 9, 0);
  assert.deepEqual(list.kinds.filter(k => !kinds[k]), []);
  for (let i = 0; i < list.rows.length; i += 9) assert.ok(list.kinds[list.rows[i]] !== undefined && list.rows.slice(i, i + 9).every(Number.isFinite), `row ${i / 9}`);
});
