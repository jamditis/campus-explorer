// The browser slots of a machine (tools/viewer-test/slot.mjs)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { draws, hold, next, pressure, slotsFor, takeSlot, workerOf } from '../tools/viewer-test/slot.mjs';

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
  while (readdirSync(join(dir, 'line')).length < 2) await new Promise(f => setImmediate(f)); // it is in line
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

/** A line from words such as 'a:run', 'A' (alone), 'b' (pictures of worker b), in order of arrival; its answer as the words' numbers. */
const asks = (words, slots = 5) => {
  const line = words.split(' ').map((w, i) => { const [who, state = 'wait'] = w.split(':'); return { n: i + 1, alone: who !== who.toLowerCase(), state, who: who.toLowerCase() }; });
  return next(line, slots).map(t => t.n);
};

test('next: pictures start in order while slots are free', () => {
  assert.deepEqual(asks('a b c d e f'), [1, 2, 3, 4, 5]);
  assert.deepEqual(asks('a:run b:run c:run d:run e f'), [5]);
  assert.deepEqual(asks('a:run b:run', 2), []);
});

test('next: one worker does not take every slot', () => {
  assert.deepEqual(asks('a a a a a a b'), [1, 2, 3, 7], 'half while another waits');
  assert.deepEqual(asks('a a a a a a'), [1, 2, 3, 4], 'one stays free for who comes next');
  assert.deepEqual(asks('a a a', 2), [1, 2]); assert.deepEqual(asks('a', 1), [1]);
});

test('next: first come, first served: a run alone has its turn like any other, and nobody behind it starts before it', () => {
  assert.deepEqual(asks('A B c'), [1]); assert.deepEqual(asks('A:run B c'), []);
  assert.deepEqual(asks('b A c'), [1], 'the pictures that came first'); assert.deepEqual(asks('b:run A c d'), [], 'c and d came after A');
  assert.deepEqual(asks('b A B'), [1], 'a timed run does not pass pictures'); assert.deepEqual(asks('A B'), [1]);
  assert.deepEqual(asks('a:run a:run a:run b b A', 5), [4, 5]); assert.deepEqual(asks('a:run a a b C', 2), [4], 'the half of a worker is no place for a timed run');
});

test('next: a mark of an older copy of the tool is heeded, so that neither waits for the other', () => {
  assert.deepEqual(asks('c A:batch B:batch d'), [2]); assert.deepEqual(asks('c:run A:batch d'), []);
});

test('draws: a worker has one timed run in line; its next one goes to the end', () => {
  const line = [{ n: 1, alone: true, state: 'run', who: 'a' }, { n: 2, alone: false, state: 'wait', who: 'b' }];
  assert.equal(draws(line, { alone: true, who: 'a' }), false); assert.equal(draws(line, { alone: false, who: 'a' }), true); assert.equal(draws(line, { alone: true, who: 'b' }), true);
});

test('two timed runs of a worker asked for at once: pictures that wait meanwhile come between them', { skip: none }, async t => {
  const dir = folder(t), order = [], take = (name, who, alone) => takeSlot({ dir, slots: 2, who, alone }).then(back => { order.push(name); return back; }), tickets = () => readdirSync(join(dir, 'line')).length;
  const first = await take('a1', 'a', true), second = take('a2', 'a', true), pictures = take('b', 'b', false);
  while (tickets() < 2) await new Promise(f => setImmediate(f));
  assert.equal(await now(second, t), 'waits'); assert.equal(tickets(), 2, 'the second has no number yet');
  first(); (await pictures)(); (await second)(); assert.deepEqual(order, ['a1', 'b', 'a2']); assert.ok(allFree(dir));
});

test('next: in any order of arrivals every run has its turn, and never more than its limit is at work', () => {
  let seed = 11; const rnd = n => (seed = (seed * 16807) % 2147483647) % n;
  for (let round = 0; round < 200; round++) {
    const slots = 1 + rnd(5); let line = [], n = 0, passed = new Map();
    for (let step = 0; step < 300; step++) {
      if (step < 200 && rnd(3)) line.push({ n: ++n, alone: rnd(3) === 0, state: 'wait', who: 'abc'[rnd(3)] });
      for (;;) {
        const start = next(line, slots); if (!start.length) break;
        start[0].state = 'run'; for (const t of line) if (t.state === 'wait' && t.n < start[0].n) passed.set(t.n, (passed.get(t.n) ?? 0) + 1);
      }
      const run = line.filter(t => t.state === 'run'); assert.ok(run.length || !line.length, 'somebody works while somebody waits');
      assert.ok(run.some(t => t.alone) ? run.length === 1 : run.length <= slots);
      if (run.length && (step >= 200 || rnd(2))) { const gone = run[rnd(run.length)]; line = line.filter(t => t !== gone); }
    }
    while (line.length) { for (const t of next(line, slots)) t.state = 'run'; line = line.filter(t => t !== line.find(r => r.state === 'run')); }
    for (const [t, by] of passed) assert.ok(by < 60, `run ${t} was passed ${by} times`);
  }
});

test('a run that waits holds no slot, and a waiting run that is killed leaves the line', { skip: none }, async t => {
  const dir = folder(t), file = fileURLToPath(new URL('../tools/viewer-test/slot.mjs', import.meta.url)), env = { ...process.env, SHOTS_LOCK: dir };
  const first = await takeSlot({ dir, slots: 1, who: 'a' }), stuck = spawn(process.execPath, [file, '--alone', 'true'], { env, stdio: 'ignore' });
  while (readdirSync(join(dir, 'line')).length < 2) await new Promise(f => setImmediate(f));
  const later = takeSlot({ dir, slots: 1, who: 'b' }); while (readdirSync(join(dir, 'line')).length < 3) await new Promise(f => setImmediate(f));
  assert.ok(free(dir, 'gate')); stuck.kill('SIGKILL'); first(); (await later)();
  while (readdirSync(join(dir, 'line')).length) await new Promise(f => setImmediate(f));
  assert.ok(allFree(dir));
});

test('workerOf: the folder of the worker, whatever clone of it the run starts in', () => {
  assert.equal(workerOf('/home/me/loj-workers/hlo-town/clean', ''), 'hlo-town'); assert.equal(workerOf('/srv/campus explorer', ''), 'srv.campus_explorer'); assert.equal(workerOf('/x', 'me/2'), 'me_2');
});
