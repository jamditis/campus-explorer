// Which graphics a check draws on when nobody says it (tools/viewer-test/lib.mjs)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { drawsOn, renderNode } from '../tools/viewer-test/lib.mjs';

test('the card of a Linux machine that has one; software in CI, without a card and when it is asked for', t => {
  const dir = mkdtempSync(join(tmpdir(), 'dri-')); t.after(() => rmSync(dir, { recursive: true, force: true }));
  writeFileSync(join(dir, 'card1'), ''); assert.equal(renderNode({ dir, env: {} }), false, 'a screen alone is none');
  writeFileSync(join(dir, 'renderD128'), ''); assert.equal(renderNode({ dir, env: {} }), true); assert.equal(renderNode({ dir, env: { CI: 'true' } }), false);
  assert.equal(renderNode({ dir: join(dir, 'gone'), env: {} }), false);
  assert.deepEqual([drawsOn({ env: {}, card: true }), drawsOn({ env: {}, card: false })], [{ angle: 'vulkan' }, null]);
  assert.equal(drawsOn({ env: { CAMPUS_GPU: 'software' }, card: true }), null); assert.deepEqual(drawsOn({ env: { CAMPUS_GPU: 'gl' }, card: false }), { angle: 'gl' });
});
