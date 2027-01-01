// The browser slots of a machine (tools/viewer-test/slot.mjs)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { hold, pressure, slotsFor, takeSlot } from '../tools/viewer-test/slot.mjs';

const none = spawnSync('flock', ['--version']).error ? 'flock is not installed' : false;
const folder = t => { const dir = mkdtempSync(join(tmpdir(), 'slot-')); t.after(() => rmSync(dir, { recursive: true, force: true })); return dir; };
const free = (dir, name = '') => spawnSync('flock', ['-n', '-x', join(dir, name), 'true']).status === 0;
/** Every lock in the folder comes back: a killed child drops its own a moment after the signal, so this waits for each, 20 s at most. */
const allFree = dir => ['', 'gate', 'slot-1'].every(n => spawnSync('flock', ['-w', '20', '-x', join(dir, n), 'true']).status === 0);
/** The run's answer, or 'waits' when it has none though a later, unhindered lock of another folder has come. */
const now = async (run, t) => { const probe = hold(folder(t)); await probe.got; probe.drop(); return Promise.race([run.then(() => 'runs'), new Promise(f => setImmediate(() => f('waits')))]); };

test('slots: one for 6 threads and 8 GB, and always one', () => {
  assert.deepEqual([[12, 64e9], [32, 128e9], [4, 16e9], [12, 8e9], [2, 2e9]].map(a => slotsFor(...a)), [2, 5, 1, 1, 1]);
});

test('pictures: as many at the same time as there are slots, and the next one starts when one ends', { skip: none }, async t => {
  const dir = folder(t), holders = [], take = () => takeSlot({ dir, slots: 2, holders });
  const a = await take(), b = await take(), third = take();
  assert.equal(await now(third, t), 'waits');
  assert.equal(free(dir), false, 'a plain flock on the folder waits for them');
  b(); const c = await third; a(); c();
  assert.deepEqual(holders, [], 'no lock child is left'); assert.ok(allFree(dir));
});

test('a run alone waits for every picture run, and those that come later stand behind it', { skip: none }, async t => {
  const dir = folder(t), holders = [], take = alone => takeSlot({ dir, slots: 2, holders, alone });
  const first = await take(false), timing = take(true);
  while (free(dir, 'gate')) await new Promise(f => setImmediate(f)); // it is in line
  const later = take(false);
  assert.equal(await now(timing, t), 'waits'); assert.equal(await now(later, t), 'waits');
  first(); const done = await timing; assert.equal(await now(later, t), 'waits');
  done(); (await later)(); assert.deepEqual(holders, []); assert.ok(allFree(dir));
});

test('the command line gives back the exit code and the slot', { skip: none }, t => {
  const dir = folder(t), file = fileURLToPath(new URL('../tools/viewer-test/slot.mjs', import.meta.url));
  for (const alone of [[], ['--alone']]) {
    const r = spawnSync(process.execPath, [file, ...alone, 'sh', '-c', `flock -n -x ${dir} true && echo free; exit 7`], { env: { ...process.env, SHOTS_LOCK: dir }, encoding: 'utf8' });
    assert.deepEqual([r.status, r.stdout], [7, ''], r.stderr); assert.ok(allFree(dir));
  }
});

test('a command that is stopped, or ends, leaves nothing running behind its slot', { skip: none }, async t => {
  const dir = folder(t), file = fileURLToPath(new URL('../tools/viewer-test/slot.mjs', import.meta.url)), env = { ...process.env, SHOTS_LOCK: dir };
  for (const [end, code] of [['wait', 143], ['exit 3', 3]]) {
    const run = spawn(process.execPath, [file, 'sh', '-c', `sleep 300 & echo $!; ${end}`], { env, stdio: ['ignore', 'pipe', 'inherit'] }), left = Number(await new Promise(f => run.stdout.once('data', f)));
    const ended = new Promise(f => run.once('exit', f)); if (end === 'wait') run.kill('SIGTERM');
    assert.equal(await ended, code); assert.throws(() => process.kill(left, 0), { code: 'ESRCH' }, `after ${end}`); assert.ok(allFree(dir));
  }
});

test('pressure: the share of the last 10 seconds, null where the kernel has none', () => {
  assert.equal(pressure(() => 'some avg10=29.43 avg60=13.79 avg300=11.68 total=26924709185\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n'), 29.43);
  assert.equal(pressure(() => { throw new Error('ENOENT'); }), null);
});
