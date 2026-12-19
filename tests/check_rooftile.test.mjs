import { test } from 'node:test';
import assert from 'node:assert/strict';
import { greyTile } from '../tools/web-export/check_rooftile.mjs';

test('a grey untextured roof tile fails, red tile and grey courses pass', () => {
  assert.equal(greyTile('MSU_Clay_Tile_Red', 'rooftile', [0.45, 0.45, 0.45, 1], false), true);
  assert.equal(greyTile('CM_roof_tile_plain_red', 'rooftile', [0.40, 0.11, 0.06, 1], false), false);
  assert.equal(greyTile('Kasser_barrel_tile_course', 'rooftile', [0.4, 0.4, 0.4, 1], false), false);
  assert.equal(greyTile('Roof_membrane', 'roof', [0.45, 0.45, 0.45, 1], false), false);
  assert.equal(greyTile('Tile', 'rooftile', [0.8, 0.8, 0.8, 1], true), false);
});
