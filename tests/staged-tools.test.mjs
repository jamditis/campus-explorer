// The export copies its Node tools beside its packages before it runs them (tools/web-export/build_web.sh)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('each tool that the export copies finds the files that it imports', () => {
  const at = new URL('../tools/web-export/', import.meta.url), read = f => readFileSync(new URL(f, at), 'utf8'), there = new Set(); let copies = 0;
  for (const line of read('build_web.sh').split('\n')) {
    const own = [...line.matchAll(/\bcp ([^;&|]*)/g)].flatMap(m => [...m[1].matchAll(/\$W\/([\w-]+\.mjs)/g)].map(f => f[1])); copies += own.length; own.forEach(f => there.add(f));
    for (const f of own) for (const [, name] of read(f).matchAll(/^(?:import|export)\b[^;]*?from '\.\/([\w-]+\.mjs)'/gm)) assert.ok(there.has(name), `${f} imports ${name}, which is not copied with it: ${line.trim()}`);
  }
  assert.ok(copies > 20, `only ${copies} copies found`);
});
