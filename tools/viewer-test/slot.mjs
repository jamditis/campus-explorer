// The machine's browsers: a run that takes pictures or checks a page has one of a few slots, a run that measures time has the machine alone.
//   node tools/viewer-test/slot.mjs [--alone] COMMAND [ARGS...]     runs a command in a slot; its exit code is this one's
// All locks are kernel locks (flock) in a shared folder, each held by a child process: the kernel drops a lock when its child ends, however the run ends, so no
// stale lock exists, and runs of root and of users share them. SHOTS_LOCK names another folder than /tmp/campus-shots.
//   line/       a ticket for each run that waits or works, locked by it; the name says its number, its kind, its state and its worker. A ticket that nobody locks is thrown away
//   book        held for a moment by whoever reads or writes the line; next() says who may start
// What a run takes once next() lets it start, as the tool did before it had a line, so copies of both kinds keep out of each other's way:
//   slot-1 ... slot-N   one browser each
//   the folder itself   shared by every run in a slot, whole for a run alone (a plain `flock /tmp/campus-shots COMMAND` is alone too)
//   gate                taken on the way to the folder
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, watch } from 'node:fs';
import { availableParallelism, constants, totalmem } from 'node:os';
import { join, sep } from 'node:path';
import { pathToFileURL } from 'node:url';

export const LOCK = process.env.SHOTS_LOCK || '/tmp/campus-shots';
/** How many browsers work side by side: drawing in software takes about 6 threads and 8 GB each. */
export const slotsFor = (threads, bytes) => Math.max(1, Math.min(Math.floor(threads / 6), Math.floor(bytes / 8e9)));
export const SLOTS = slotsFor(availableParallelism(), totalmem());

/** Lock the folder `dir`, alone or shared, by a child in a process group of its own, whose number stands in `holders` while it lives. `got`: it has the lock; `drop` gives it back, or stops waiting. */
export function hold(dir, { shared = false, holders = [] } = {}) {
  return held(dir, shared, 'echo locked; exec cat', holders);
}
function held(dir, shared, script, holders, ...args) {
  const child = spawn('flock', [shared ? '-s' : '-x', dir, 'sh', '-c', script, 'sh', ...args], { stdio: ['pipe', 'pipe', 'inherit'], detached: true });
  if (child.pid) holders.push(child.pid);
  const got = new Promise((done, reject) => {
    child.stdout.once('data', done);
    child.once('error', reject);
    child.once('exit', code => reject(new Error(`flock ${dir} exited ${code}`)));
  });
  got.catch(() => {}); // one that is dropped while it waits is no error
  return { got, end: () => child.stdin.end(), drop() {
    const i = holders.indexOf(child.pid); if (i < 0) return;
    holders.splice(i, 1); try { process.kill(-child.pid, 'SIGKILL'); } catch { /* already gone */ }
  } };
}

/** Who works here: the folder under `...-workers`, else the folder itself. SHOTS_WORKER says it otherwise. */
export const workerOf = (at = process.cwd(), name = process.env.SHOTS_WORKER) => (name || at.match(/-workers\/([^/]+)/)?.[1] || at.split(sep).filter(Boolean).join('.')).replace(/[^\w.-]/g, '_').slice(-60);

/**
 * Who may start now: first come, first served. `line`: the tickets { n: number in order of arrival, alone, state: 'wait' | 'run', who }. Gives the tickets that start.
 * What a run waits for is always the end of another run, never a time:
 *  - A run alone waits for its turn, then for the runs before it to end, and has the machine to itself. Nobody behind it starts before it does.
 *  - Pictures start in order while slots are free. A worker has at most half of the slots while another one waits for pictures too: those of the other go past. While nobody
 *    else waits it leaves one free, where there are three or more.
 * 'batch' is a mark that older copies of this tool give to runs alone: they wait until the first so marked has run, and so does everyone.
 */
export function next(line, slots) {
  const all = [...line].sort((a, b) => a.n - b.n), run = all.filter(t => t.state === 'run'), batch = all.find(t => t.state === 'batch'), wait = all.filter(t => t.state === 'wait');
  if (run.some(t => t.alone)) return [];
  if (batch) return run.length ? [] : [batch];
  const turn = wait.findIndex(t => t.alone), pictures = turn < 0 ? wait : wait.slice(0, turn), start = []; // those whose turn comes before the first run alone
  if (!pictures.length) return turn < 0 || run.length ? [] : [wait[turn]];
  const has = who => [...run, ...start].filter(t => t.who === who).length, half = Math.ceil(slots / 2);
  for (const t of pictures) {
    const others = pictures.some(o => o.who !== t.who && !start.includes(o));
    if (run.length + start.length < slots && has(t.who) < (others ? half : slots > 2 ? slots - 1 : slots)) start.push(t);
  }
  return start;
}
/** Whether a run draws its number now. A worker has one timed run in line at a time: the next one draws when that is over, so it goes to the end of the line. */
export const draws = (line, { alone, who }) => !alone || !line.some(t => t.alone && t.who === who);

const nameOf = t => `${String(t.n).padStart(6, '0')}.${t.alone ? 'alone' : 'pictures'}.${t.state}.${t.who}`;
const ticketOf = name => { const [n, kind, state, ...who] = name.split('.'); return { n: Number(n), alone: kind === 'alone', state, who: who.join('.'), name }; };
/** The tickets in `line` whose runs live. The others go: nobody locks them. */
async function living(line) {
  const names = readdirSync(line); if (!names.length) return [];
  const free = await new Promise((done, reject) => {
    const sh = spawn('sh', ['-c', 'for t; do flock -n -s "$t" true && echo "$t"; done; true', 'sh', ...names], { cwd: line, stdio: ['ignore', 'pipe', 'inherit'] }); let out = '';
    sh.stdout.on('data', d => { out += d; }); sh.once('error', reject); sh.once('close', () => done(new Set(out.split('\n'))));
  });
  for (const name of free) if (name) rmSync(join(line, name), { force: true });
  return names.filter(name => !free.has(name)).map(ticketOf);
}

/** Stand in line (draws()) until next() lets this run start. Returns the function that takes its ticket out of the line. */
async function standInLine({ alone, dir, slots, holders, who }) {
  const line = join(dir, 'line'), book = join(dir, 'book');
  const reading = async f => { const h = hold(book, { holders }); try { await h.got; return await f(await living(line)); } finally { h.drop(); } };
  let mine, ticket, wake = () => {}, left = true; // `left`: a ticket went since the line was read last
  // a ticket that goes is what a waiting run waits for; its name also goes when the run starts, which costs one look more
  const eye = watch(line, (_, name) => { if (!name || !existsSync(join(line, name))) { left = true; wake(); } });
  const leave = () => { eye.close(); ticket?.end(); };
  try {
    const draw = async tickets => {
      if (!draws(tickets, { alone, who })) return false;
      mine = { n: Math.max(0, ...tickets.map(t => t.n)) + 1, alone, state: 'wait', who };
      // the ticket's child takes the file away when this process ends, also when it is killed, and only then lets the lock go
      ticket = held(join(line, nameOf(mine)), false, 'echo locked; cat; rm -f "$1".*', [], join(line, String(mine.n).padStart(6, '0')));
      await ticket.got; return true;
    };
    for (;;) {
      left = false;
      const go = mine ? await reading(tickets => {
        const me = next(tickets, slots).find(t => t.n === mine.n); if (!me) return false;
        renameSync(join(line, me.name), join(line, nameOf({ ...me, state: 'run' }))); return true;
      }) : await reading(draw) && null;
      if (go === null) continue; // it has its number: now who may start
      if (go) { eye.close(); return leave; }
      if (!left) await new Promise(f => { wake = f; if (left) f(); });
    }
  } catch (e) { leave(); throw e; }
}

/** Wait for a slot, or for the machine alone. Returns the function that gives it back. */
export async function takeSlot({ alone = false, dir = LOCK, slots = SLOTS, holders = [], who = workerOf() } = {}) {
  const gateDir = join(dir, 'gate'), names = Array.from({ length: slots }, (_, i) => join(dir, `slot-${i + 1}`)), mine = [];
  // umask 0 for the mkdir, so the folders are open to every user from the moment they exist
  const mask = process.umask(0);
  try { for (const d of [dir, gateDir, join(dir, 'line'), join(dir, 'book'), ...names]) try { mkdirSync(d, { mode: 0o777 }); } catch (e) { if (e.code !== 'EEXIST') throw e; } } finally { process.umask(mask); }
  const leave = await standInLine({ alone, dir, slots, holders, who });
  const take = async (d, shared) => { const h = hold(d, { shared, holders }); mine.push(h); await h.got; return h; };
  const back = () => { for (const h of mine.splice(0)) h.drop(); leave(); };
  try {
    // from here on only older copies of this tool can stand in the way
    if (!alone) { // the first slot that is free is this run's, and it leaves the other lines
      const lines = names.map(d => hold(d, { holders })); mine.push(...lines);
      const first = await Promise.race(lines.map(h => h.got.then(() => h)));
      for (const h of lines) if (h !== first) h.drop();
    }
    const gate = await take(gateDir, false);
    await take(dir, !alone);
    gate.drop();
    return back;
  } catch (e) { back(); throw e; }
}

/** Percent of the last 10 seconds in which something on this machine waited for a processor (Linux, /proc/pressure/cpu), or null where the kernel does not say. */
export function pressure(read = () => readFileSync('/proc/pressure/cpu', 'utf8')) {
  try { return Number(/^some avg10=([\d.]+)/m.exec(read())[1]); } catch { return null; }
}
export const QUIET = 5; // percent: below this nothing else takes a processor from the run that measures

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const args = process.argv.slice(2), alone = args[0] === '--alone'; if (alone) args.shift();
  if (!args.length) { console.error('usage: node tools/viewer-test/slot.mjs [--alone] COMMAND [ARGS...]'); process.exit(2); }
  const holders = [], say = setTimeout(() => console.error(`waiting for ${alone ? 'the machine alone' : `one of ${SLOTS} browser slots`} (${LOCK})`), 1000);
  let child = null; const group = sig => { try { return process.kill(-child.pid, sig); } catch { return false; } }; // the command and all that it started
  const leave = () => { for (const h of holders) try { process.kill(-h, 'SIGKILL'); } catch { /* already gone */ } };
  process.on('exit', leave);
  for (const sig of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(sig, () => { if (child) group(sig); else process.exit(128 + constants.signals[sig]); });
  await takeSlot({ alone, holders }); clearTimeout(say);
  child = spawn(args[0], args.slice(1), { stdio: 'inherit', detached: true });
  child.on('error', e => { console.error(e.message); process.exit(127); });
  child.on('exit', async (code, sig) => { // what the command left running goes before the slot does
    group('SIGKILL'); for (let i = 0; i < 50 && group(0); i++) await new Promise(f => setTimeout(f, 100));
    process.exit(code ?? 128 + constants.signals[sig]);
  });
}
