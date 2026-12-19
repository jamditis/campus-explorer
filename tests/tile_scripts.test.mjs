// tile_scripts.json (#542): fixes kept as scripts on an exported tile. build_web.sh runs every listed script on each
// fresh export of its tile and stops the export when one is missing or fails; this test catches a wrong entry first.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const list = JSON.parse(readFileSync(join(root, 'tools/web-export/tile_scripts.json'), 'utf8'));

test('every listed tile script exists and is a Node module', () => {
  for (const [tile, scripts] of Object.entries(list)) {
    assert.match(tile, /^[\w-]+$/, `tile name ${tile}`);
    assert.ok(Array.isArray(scripts) && scripts.length, `${tile}: a list of scripts`);
    for (const s of scripts) {
      assert.match(s, /\.mjs$/, `${tile}: ${s}`);
      assert.ok(existsSync(join(root, s)), `${tile}: ${s} missing`);
    }
  }
});

test('build_web.sh runs the listed scripts on each exported tile', () => {
  const sh = readFileSync(join(root, 'tools/web-export/build_web.sh'), 'utf8');
  assert.match(sh, /tile_scripts\.json/);
  assert.match(sh, /fail "tile script/);
});
