// The browser slots of a machine (tools/viewer-test/slot.mjs)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { MORE, SOFT_SLOTS, TURN, cardSlotsFor, chipSlotsFor, draws, hold, joinWorkers, kept, load, mayStart, next, othersWait, pressure, recordOf, roundDone, runsOf, slotForBrowser, slotsFor, takeSlot, usedBy, watchStill, workerOf } from '../tools/viewer-test/slot.mjs';

const none = spawnSync('flock', ['--version']).error ? 'flock is not installed' : false;
const folder = t => { const dir = mkdtempSync(join(tmpdir(), 'slot-')); t.after(() => rmSync(dir, { recursive: true, force: true })); return dir; };
const free = (dir, name = '') => spawnSync('flock', ['-n', '-x', join(dir, name), 'true']).status === 0;
/** Every lock in the folder comes back: a killed child drops its own a moment after the signal, so this waits for each, 20 s at most. */
const allFree = dir => ['', 'gate', 'slot-1'].every(n => spawnSync('flock', ['-w', '20', '-x', join(dir, n), 'true']).status === 0);
/** The run's answer, or 'waits' when it has none though a later, unhindered lock of another folder has come. */
const now = async (run, t) => { const probe = hold(folder(t)); await probe.got; probe.drop(); return Promise.race([run.then(() => 'runs'), new Promise(f => setImmediate(() => f('waits')))]); };

test('slots: one for 6 threads and 8 GB, and always one', () => {
  assert.deepEqual([[12, 64e9], [32, 128e9], [4, 16e9], [12, 8e9], [2, 2e9]].map(a => slotsFor(...a)), [2, 5, 1, 1, 1]);
  assert.deepEqual([16, 32, 64, 4].map(cardSlotsFor), [3, 5, 5, 1], 'on a graphics card: a4000, Legion, never more than was measured');
  assert.deepEqual([[32, 128e9], [12, 32e9], [64, 256e9], [2, 4e9]].map(a => chipSlotsFor(...a)), [6, 2, 6, 1], 'on the graphics chip of a Linux machine: halo');
});

test('a timed run beside the others starts at once, holds nobody up and stands in the record', { skip: none }, async t => {
  const dir = folder(t), a = await takeSlot({ dir, slots: 1, who: 'a' }), timed = await takeSlot({ dir, slots: 1, who: 'b', alone: true, beside: true });
  assert.equal(load(dir).runs, 1, 'what else worked there'); const next = takeSlot({ dir, slots: 1, who: 'c' }); a(); (await next)(); timed();
  assert.deepEqual(runsOf(readFileSync(recordOf(dir), 'utf8')).map(r => [r.who, r.place, r.end !== null]), [['a', 'slot 1', true], ['b', 'timed', true], ['c', 'slot 1', true]]);
  assert.ok(allFree(dir));
});

test('watchStill: a run that stands still while another one waits is told once; one that works, or that nobody waits for, is not', async t => {
  t.mock.timers.enable({ apis: ['setInterval', 'Date'] }); let seconds = 0, waits = true, told = 0;
  const stop = watchStill({ pid: 1, every: 1000, still: 3000, least: 0.2, seen: true, waits: () => waits, read: () => new Map([[1, 5], [2, seconds]]), onStill: () => told++ }), run = (n, work) => { for (let i = 0; i < n; i++) { seconds += work; t.mock.timers.tick(1000); } };
  run(5, 1); assert.equal(told, 0, 'it works'); run(2, 0.1); run(1, 1); run(2, 0.1); assert.equal(told, 0, 'a short rest');
  waits = false; run(4, 0.1); assert.equal(told, 0, 'nobody waits'); waits = true; run(1, 0.1); assert.equal(told, 1); run(9, 0); assert.equal(told, 1); stop();
  const other = watchStill({ pid: 1, every: 1000, still: 1000, seen: true, waits: () => true, read: () => new Map(), onStill: () => told++ }); other(); run(5, 0); assert.equal(told, 1, 'a run that ended');
});

test('limit and watchStill: a pause of all workers does not end a run', async t => {
  const { limit } = await import('../tools/viewer-test/lib.mjs');
  t.mock.timers.enable({ apis: ['setInterval'] }); let now = 1e6, ends = 0, told = 0; t.mock.method(Date, 'now', () => now);
  const run = (n, ms = 1000) => { for (let i = 0; i < n; i++) { now += ms; t.mock.timers.tick(1000); } }, timer = limit(() => ends++, 60000);
  const stop = watchStill({ pid: 1, every: 1000, still: 30000, seen: true, waits: () => true, read: () => new Map(), onStill: () => told++ });
  run(20); run(1, 600000); assert.equal(timer.passed, 25000); assert.equal(told, 0); run(8); assert.equal(told, 1, 'it stands still without a pause too'); stop();
  run(26); assert.equal(ends, 0); run(1); assert.equal(ends, 1); run(70); assert.equal(ends, 1);
  t.mock.timers.reset(); t.mock.restoreAll(); clearTimeout(limit(() => ends++, 5)); await new Promise(f => setTimeout(f, 50)); assert.equal(ends, 1, 'clearTimeout ends it');
});

test('usedBy: the processor time of a process and of what it started', { skip: !existsSync('/proc/self/stat') }, async t => {
  const sh = spawn('sh', ['-c', 'sh -c "i=0; while [ \\$i -lt 200000 ]; do i=\\$((i+1)); done; echo done; exec cat"; true'], { stdio: ['pipe', 'pipe', 'inherit'] }); t.after(() => sh.stdin.end());
  await new Promise(f => sh.stdout.once('data', f)); const used = usedBy(sh.pid); assert.equal(used.size, 2); assert.ok([...used.values()].reduce((a, b) => a + b) > 0);
});

test('pictures: as many at the same time as there are slots, and the next one starts when one ends', { skip: none }, async t => {
  const dir = folder(t), holders = [], take = () => takeSlot({ dir, slots: 2, holders });
  const a = await take(), b = await take(), third = take();
  assert.equal(await now(third, t), 'waits');
  assert.equal(free(dir), false, 'a plain flock on the folder waits for them');
  b(); const c = await third; a(); c();
  assert.deepEqual(holders, [], 'no lock child is left'); assert.ok(allFree(dir));
});

test('a run alone waits for every picture run; one that comes later works beside the first, and the next one stands behind it', { skip: none }, async t => {
  const dir = folder(t), holders = [], take = (alone, who = 'a') => takeSlot({ dir, slots: 2, holders, alone, who }), tickets = n => new Promise(f => { const look = () => (readdirSync(join(dir, 'line')).length === n ? f() : setImmediate(look)); look(); });
  const first = await take(false), timing = take(true); await tickets(2);
  const beside = await take(false, 'b'), next = take(false, 'b'); await tickets(4);
  first(); await tickets(3); assert.equal(await now(next, t), 'waits', 'a slot is free, but it is the timed run\'s turn'); assert.equal(await now(timing, t), 'waits');
  beside(); const done = await timing; assert.equal(await now(next, t), 'waits');
  done(); (await next)(); assert.deepEqual(holders, []); assert.ok(allFree(dir));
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
  assert.deepEqual(asks('b A c'), [1], 'the pictures that came first'); 
  assert.deepEqual(asks('b A B'), [1], 'a timed run does not pass pictures'); assert.deepEqual(asks('A B'), [1]);
  assert.deepEqual(asks('a:run a:run a:run b b A', 5), [4, 5]); assert.deepEqual(asks('a:run a a b C', 2), [4], 'the half of a worker is no place for a timed run');
});

test('next: while a run alone waits for one that came before it, pictures behind it use the free slots; after that nobody passes it', () => {
  assert.deepEqual(asks('b:run A c d', 3), [3, 4]); assert.deepEqual(asks('b:run A c d', 2), [3]); assert.deepEqual(asks('b:run A B c', 2), [4], 'pictures only, not the next run alone');
  const line = [{ n: 2, alone: true, state: 'wait', who: 'a' }, { n: 3, alone: false, state: 'run', who: 'c' }, { n: 4, alone: false, state: 'wait', who: 'd' }];
  assert.deepEqual(next(line, 3), [], 'the run from before it has ended: what passed it finishes its turn, and no more come'); assert.deepEqual(next(line.toSpliced(1, 1), 3).map(t => t.n), [2]);
});

test('next: a command that may not know of turns does not pass a run alone; in its own turn it starts like pictures', () => {
  const line = [{ n: 1, alone: false, state: 'run', who: 'b' }, { n: 2, alone: true, state: 'wait', who: 'a' }, { n: 3, alone: false, endless: true, state: 'wait', who: 'c' }, { n: 4, alone: false, state: 'wait', who: 'd' }];
  assert.deepEqual(next(line, 3).map(t => t.n), [4]); assert.deepEqual(next(line.toSpliced(1, 1), 3).map(t => t.n), [3, 4]);
  assert.deepEqual(asks('b:run A a d', 3), [4], 'nor does a picture run of the same worker');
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

test('othersWait: another worker in the line counts, the own runs and those at work do not', { skip: none }, async t => {
  const dir = folder(t), tickets = n => new Promise(f => { const look = () => (readdirSync(join(dir, 'line')).length === n ? f() : setImmediate(look)); look(); });
  const mine = await takeSlot({ dir, slots: 1, who: 'a' }); assert.equal(await othersWait({ dir, who: 'a' }), false);
  const own = takeSlot({ dir, slots: 1, who: 'a' }); await tickets(2); assert.equal(await othersWait({ dir, who: 'a' }), false);
  const other = takeSlot({ dir, slots: 1, who: 'b', alone: true }); await tickets(3); assert.equal(await othersWait({ dir, who: 'a' }), true);
  mine(); (await own)(); const last = await other; assert.equal(await othersWait({ dir, who: 'a' }), false); last(); await tickets(0); assert.ok(allFree(dir));
});

test('a command in rounds: a turn that is over keeps its state, lets others past and goes on where it was', { skip: none }, async t => {
  const dir = folder(t), file = fileURLToPath(new URL('../tools/viewer-test/slot.mjs', import.meta.url)), log = join(dir, 'log'), env = { ...process.env, SHOTS_LOCK: dir, SHOTS_WORKER: 'a' };
  // one round in each turn: the exit code says that there is more, until the third
  const rounds = `n=$(cat "$SLOT_KEEP" 2>/dev/null || echo 0); n=$((n + 1)); echo $n > "$SLOT_KEEP"; echo $n >> ${log}; [ $n = 1 ] && until [ $(ls ${dir}/line | wc -l) = 2 ]; do sleep 0.01; done; [ $n = 3 ] && exit 5; exit ${MORE}`;
  const run = spawn(process.execPath, [file, '--alone', 'sh', '-c', rounds], { env, stdio: 'inherit' }), ended = new Promise(f => run.once('exit', f));
  while (!readdirSync(dir).includes('log')) await new Promise(f => setImmediate(f));
  const other = await takeSlot({ dir, who: 'b', slots: 1 }); assert.equal(readFileSync(log, 'utf8'), '1\n', 'b came after one round'); other();
  assert.equal(await ended, 5); assert.equal(readFileSync(log, 'utf8'), '1\n2\n3\n'); assert.ok(allFree(dir));
});

test('a command alone that never ends a round is ended after two turns, but only when another worker waits', { skip: none }, async t => {
  const dir = folder(t), file = fileURLToPath(new URL('../tools/viewer-test/slot.mjs', import.meta.url)), env = { ...process.env, SHOTS_LOCK: dir, SHOTS_WORKER: 'a', SHOTS_TURN: '0.0005' }; // 30 ms
  const run = spawn(process.execPath, [file, '--alone', 'sh', '-c', 'echo up; exec sleep 300'], { env, stdio: ['ignore', 'pipe', 'pipe'] }), ended = new Promise(f => run.once('exit', f)); let said = ''; run.stderr.on('data', d => { said += d; });
  await new Promise(f => run.stdout.once('data', f));
  (await takeSlot({ dir, who: 'b', slots: 1 }))(); assert.equal(await ended, 124); assert.match(said, /while others wait: ended/); assert.ok(allFree(dir));
});

test('roundDone: nothing before the turn is over or outside the slot tool; then the state is kept', t => {
  const file = join(folder(t), 'state.json'), codes = [], exit = c => codes.push(c);
  assert.equal(kept(file), null); assert.equal(kept(''), null);
  roundDone({ n: 1 }, { file, ms: TURN - 1, exit }); roundDone({ n: 1 }, { file: '', ms: TURN + 1, exit }); assert.deepEqual([codes, kept(file)], [[], null]);
  roundDone({ n: 2 }, { file, ms: TURN + 1, exit }); assert.deepEqual([codes, kept(file)], [[MORE], { n: 2 }]);
});

test('a run that is killed with all its children leaves no ticket in the way: the next one starts', { skip: none }, async t => {
  const dir = folder(t), file = fileURLToPath(new URL('../tools/viewer-test/slot.mjs', import.meta.url)), line = () => readdirSync(join(dir, 'line'));
  const comes = async (ok, what) => { for (let i = 0; i < 400; i++) { if (ok()) return; await new Promise(f => setTimeout(f, 25)); } assert.fail(what); };
  const child = spawn('node', [file, '--alone', 'sleep', '600'], { env: { ...process.env, SHOTS_LOCK: dir, SHOTS_WORKER: 'x' }, stdio: 'ignore' });
  await comes(() => existsSync(join(dir, 'line')) && line().some(f => f.includes('.run.')), 'the first works');
  const second = takeSlot({ dir, slots: 2, who: 'y' }); await comes(() => line().length === 2, 'the second waits'); assert.equal(await now(second, t), 'waits');
  const all = pid => [pid, ...spawnSync('pgrep', ['-P', String(pid)], { encoding: 'utf8' }).stdout.split('\n').filter(Boolean).flatMap(p => all(Number(p)))];
  for (const pid of all(child.pid)) try { process.kill(pid, 'SIGKILL'); } catch { /* it went with its parent */ }
  (await second)(); assert.ok(allFree(dir));
});

test('a process that is held to one processor counts the slots of the whole machine', { skip: none || (spawnSync('taskset', ['--version']).status !== 0 && 'no taskset') }, () => {
  const file = new URL('../tools/viewer-test/slot.mjs', import.meta.url).href;
  assert.equal(spawnSync('taskset', ['-c', '0', process.execPath, '--input-type=module', '-e', `console.log((await import('${file}')).SOFT_SLOTS)`], { encoding: 'utf8' }).stdout.trim(), String(SOFT_SLOTS));
});

test('mayStart: the guard of a desktop decides; no answer and an old one mean no', () => {
  const at = (says, now = 1000) => mayStart({ windows: true, now, read: () => (typeof says === 'string' ? says : JSON.stringify(says)) });
  assert.equal(at({ sampled_at: 991, start: true, why: '' }), null);
  assert.match(at({ sampled_at: 1000, start: false, why: 'python.exe holds 6.1 GB of the graphics card' }), /^python\.exe holds/); assert.match(at({ sampled_at: 1000, start: 'yes' }), /somebody uses/);
  assert.match(at({ sampled_at: 989, start: true }), /old/); assert.match(at({ start: true }), /old/); assert.match(at('{"sampled'), /no answer/);
  assert.match(mayStart({ windows: true, read: () => { throw new Error('ENOENT'); } }), /no answer.*ENOENT/);
  assert.equal(mayStart({ windows: false, read: () => { throw new Error('not asked'); } }), null, 'a machine without a desktop');
});

test('the record: one row for each run, with its end; a run that is killed is written down as dead by the next one', { skip: none }, async t => {
  const dir = folder(t), file = fileURLToPath(new URL('../tools/viewer-test/slot.mjs', import.meta.url)), env = { ...process.env, SHOTS_LOCK: dir, SHOTS_WORKER: 'x' }, runs = () => runsOf(readFileSync(recordOf(dir), 'utf8'));
  (await takeSlot({ dir, slots: 1, who: 'a' }))(); (await takeSlot({ dir, alone: true, who: 'b' }))();
  assert.deepEqual(runs().map(r => [r.who, r.place, r.died, r.pid, r.start <= r.end]), [['a', 'slot 1', false, process.pid, true], ['b', 'alone', false, process.pid, true]]);
  const child = spawn(process.execPath, [file, 'cat'], { env, stdio: ['pipe', 'ignore', 'ignore'] });
  for (let i = 0; i < 400 && runs().length < 3; i++) await new Promise(f => setTimeout(f, 25));
  assert.equal(runs()[2].end, null, 'it works'); child.kill('SIGKILL'); (await takeSlot({ dir, alone: true, who: 'c' }))();
  assert.deepEqual(runs().map(r => [r.who, r.died]), [['a', false], ['b', false], ['x', true], ['c', false]]);
  assert.match(spawnSync(process.execPath, [file, '--record'], { env, encoding: 'utf8' }).stdout, /\(died\) {2}x {2}slot \d {2}\d+/);
});

test('slotForBrowser: the browsers of one process share one slot, and it is free when the last one is gone', { skip: none }, async t => {
  const dir = folder(t), one = await slotForBrowser({ dir, slots: 1 }), two = await slotForBrowser({ dir, slots: 1 }), other = takeSlot({ dir, slots: 1, who: 'b' });
  assert.ok(existsSync(process.env.SHOTS_SLOT), 'what this process starts works in its place'); one(); one(); assert.equal(await now(other, t), 'waits');
  two(); (await other)(); assert.equal(process.env.SHOTS_SLOT, undefined); assert.ok(allFree(dir));
});

test('a ticket says whether its run ends its turn: one that does not has the name that older copies of the tool give to pictures', { skip: none }, async t => {
  const dir = folder(t), name = async options => { const back = await takeSlot({ dir, slots: 1, who: 'a', ...options }), [file] = readdirSync(join(dir, 'line')); back(); return file.split('.')[1]; };
  assert.deepEqual([await name({}), await name({ endless: true }), await name({ alone: true })], ['turns', 'pictures', 'alone']);
});

test('slot.mjs: a command whose browser is on another machine gives its place back while it works', { skip: none, timeout: 60000 }, async t => {
  const dir = folder(t), file = fileURLToPath(new URL('../tools/viewer-test/slot.mjs', import.meta.url)), env = { ...process.env, SHOTS_LOCK: dir }, works = () => readdirSync(join(dir, 'line')).filter(f => f.includes('.run.')).length;
  const run = spawn(process.execPath, [file, 'sh', '-c', `till() { while [ ! -e ${dir}/$1 ]; do sleep 0.05; done; }; echo began; till one; echo > "$SHOTS_RELEASE"; till two; exit 7`], { env, stdio: ['ignore', 'pipe', 'inherit'] }), ended = new Promise(f => run.on('exit', f)); t.after(() => run.kill());
  await new Promise(f => run.stdout.once('data', f)); assert.equal(works(), 1); writeFileSync(join(dir, 'one'), ''); while (works()) await new Promise(f => setTimeout(f, 20)); assert.ok(allFree(dir));
  writeFileSync(join(dir, 'two'), ''); assert.equal(await ended, 7);
});

test('a run on a shared machine joins the slice of the workers once, and goes on where there is none', async t => {
  const slice = folder(t), calls = []; let at = '0::/user.slice/session-1.scope';
  const call = (...a) => { calls.push(a); setTimeout(() => { at = '0::/user.slice/workers.slice/pictures-1.scope'; }, 30); }, group = () => at;
  assert.equal(await joinWorkers({ slice, group, call }), true); assert.ok(calls[0].includes(String(process.pid)) && calls[0].includes('workers.slice'));
  assert.equal(await joinWorkers({ slice, group, call }), true); assert.equal(calls.length, 1, 'it is in there');
  at = ''; assert.equal(await joinWorkers({ slice: join(slice, 'none'), group, call }), false); assert.equal(calls.length, 1);
  assert.equal(await joinWorkers({ slice, group, call() { throw new Error('no systemd'); } }), false);
});
