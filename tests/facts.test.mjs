import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';

const root = new URL('../', import.meta.url);
const { facts } = JSON.parse(readFileSync(new URL('viewer/facts.json', root), 'utf8'));

test('each film line has its own id, fits in five seconds or so, and names its source', () => {
  assert.equal(new Set(facts.map(f => f.id)).size, facts.length, 'an id is used twice');
  for (const f of facts) {
    assert.match(f.id, /^[a-z0-9-]+$/);
    assert.ok(f.text.length > 0 && f.text.length <= 110, `${f.id}: ${f.text.length} characters`);
    assert.doesNotMatch(f.text, /!|^did you know/i, f.id);
    assert.ok([undefined, 'keyboard'].includes(f.needs), `${f.id}: needs`);
    assert.ok(['any','to-bloomfield', 'to-montclair'].includes(f.direction), `${f.id}: direction`);
    assert.ok(f.source && (f.source.startsWith('https://') || existsSync(new URL(f.source, root))), `${f.id}: source`);
    assert.ok(Number.isInteger(f.checked), `${f.id}: year checked`);
  }
});
