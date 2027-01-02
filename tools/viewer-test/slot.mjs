// The machine's browsers: a run that takes pictures or checks a page has one of a few slots, a run that measures time has the machine alone.
//   node tools/viewer-test/slot.mjs [--alone] COMMAND [ARGS...]     runs a command in a slot; its exit code is this one's
// A run has a turn of TURN. Then it finishes the piece it is at, gives its slot back and stands at the end of the line: shots.mjs after a pose, a command
// that exits with MORE and is started again. A command alone that does not do so is ended after two turns, once another worker waits.
// All locks are kernel locks (flock) in a shared folder, each held by a child process: the kernel drops a lock when its child ends, however the run ends, so no
// stale lock exists, and runs of root and of users share them. There is one such folder on a machine, /tmp/campus-shots: nobody works beside the line (only the tool's own tests use another one).
// lib.mjs `launch` takes a slot by itself for a browser that is started outside of this tool.
//   node tools/viewer-test/slot.mjs --record [HOURS]     who worked here when: start, end, worker, place, process, folder
//   line/       a ticket for each run that waits or works, locked by it; the name says its number, its kind, its state and its worker. A ticket that nobody locks is thrown away
//   book        held for a moment by whoever reads or writes the line; next() says who may start
// What a run takes once next() lets it start, as the tool did before it had a line, so copies of both kinds keep out of each other's way:
//   slot-1 ... slot-N   one browser each
//   the folder itself   shared by every run in a slot, whole for a run alone (a plain `flock /tmp/campus-shots COMMAND` is alone too)
//   gate                taken on the way to the folder
import { execFileSync, spawn } from 'node:child_process';
import { appendFileSync, chmodSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, watch, writeFileSync } from 'node:fs';
import { constants, cpus, tmpdir, totalmem } from 'node:os';
import { dirname, join, sep } from 'node:path';
import { pathToFileURL } from 'node:url';
import { renderNode } from './lib.mjs';

const COMMON = '/tmp/campus-shots';
export const LOCK = (process.env.NODE_TEST_CONTEXT && process.env.SHOTS_LOCK) || COMMON;
/** How many browsers work side by side: drawing in software takes about 6 threads and 8 GB each. */
export const slotsFor = (threads, bytes) => Math.max(1, Math.min(Math.floor(threads / 6), Math.floor(bytes / 8e9)));
/** The same where Windows' Chrome draws on a graphics card: it takes less of the processor, and none of WSL's memory. Measured on a4000 (3) and Legion (5: each run takes 7 % longer than with 4; with 7 it takes 57 % longer, and the processors are full). */
export const cardSlotsFor = threads => Math.max(1, Math.min(5, Math.floor(threads / 5)));
/** The same where the local Chrome draws on a Linux machine's graphics chip. Measured on halo with 3 to 5 other runs beside: 5.1 runs a minute with 5 side by side, 7.1 with 8, 8.3 with 12, 7.0 with 16: its processors are full then, its chip two thirds busy.
 * With 12 the builds and checks of the other workers had no processors left (load 97 of 32 threads), so it is half of that, and the other runs go to the desktops (far.mjs, remote.sh). */
export const chipSlotsFor = (threads, bytes) => Math.max(1, Math.min(6, Math.floor(threads / 5), Math.floor(bytes / 6e9)));
/** For a browser that draws in software: inside WSL on a Windows machine, where WSL's memory is the limit. */
const WINDOWS = existsSync('/proc/sys/fs/binfmt_misc/WSLInterop'), CHIP = !WINDOWS && renderNode({ env: {} }), THREADS = cpus().length; // the machine's, also in a process that is held to a few of them: every run in the line must count the same slots
export const SOFT_SLOTS = slotsFor(THREADS, totalmem());
export const SLOTS = WINDOWS ? cardSlotsFor(THREADS) : CHIP ? chipSlotsFor(THREADS, totalmem()) : SOFT_SLOTS;
/** Whether a timed run starts at once, beside the others, and says what else worked here (load): with a graphics chip that many share, as on halo, and on Legion, which has most of the places and a person at it: while a timed run waited there for the machine alone, its other places stood empty. Its numbers compare only within the run; a4000 gives the machine alone. */
export const TIMED_BESIDE = LOCK === COMMON && (CHIP || (WINDOWS && SLOTS > 3));
/** For a browser that starts on this side: inside WSL it draws in software. */
const LOCAL_SLOTS = WINDOWS ? SOFT_SLOTS : SLOTS;
/** How long a run works before it lets others past, in ms, and the exit code of a command that has more to do (EX_TEMPFAIL). */
export const TURN = 60000 * (Number(process.env.SHOTS_TURN) || 5), MORE = 75;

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
 * Who may start now: first come, first served. `line`: the tickets { n: number in order of arrival, alone, endless: a command that may not know of turns, state: 'wait' | 'run', who }. Gives the tickets that start.
 * What a run waits for is always the end of another run, never a time:
 *  - A run alone waits for its turn, then for the runs before it to end, and has the machine to itself. Pictures behind it may start in a free slot only while a run from
 *    before it still works, for it could not start then anyway. They end their own turn soon after (TURN), and no more come: so it waits one turn more at most. An endless one stays behind it, and so does one of the same worker, which would not end its turn for its own.
 *  - Pictures start in order while slots are free. A worker has at most half of the slots while another one waits for pictures too: those of the other go past. While nobody
 *    else waits it leaves one free, where there are three or more.
 * 'batch' is a mark that older copies of this tool give to runs alone: they wait until the first so marked has run, and so does everyone.
 */
export function next(line, slots) {
  const all = [...line].sort((a, b) => a.n - b.n), run = all.filter(t => t.state === 'run'), batch = all.find(t => t.state === 'batch'), wait = all.filter(t => t.state === 'wait');
  if (run.some(t => t.alone)) return [];
  if (batch) return run.length ? [] : [batch];
  const turn = wait.findIndex(t => t.alone), pictures = turn < 0 ? [...wait] : wait.slice(0, turn), start = []; // those whose turn comes before the first run alone
  if (turn >= 0 && run.some(t => t.n < wait[turn].n)) pictures.push(...wait.slice(turn + 1).filter(t => !t.alone && !t.endless && t.who !== wait[turn].who));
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

// the kinds: 'alone', 'turns' (pictures that end their turn) and 'pictures', which copies of this tool from before the turns write as well: those never end their turn
const nameOf = t => `${String(t.n).padStart(6, '0')}.${t.alone ? 'alone' : t.endless ? 'pictures' : 'turns'}.${t.state}.${t.who}`;
const ticketOf = name => { const [n, kind, state, ...who] = name.split('.'); return { n: Number(n), alone: kind === 'alone', endless: kind === 'pictures', state, who: who.join('.'), name }; };
// ---- the record ----
/** Where the record of a lock folder is. That of the machine outlives a restart. */
export const recordOf = (dir = LOCK) => (dir === COMMON ? '/var/tmp/campus-shots.jsonl' : join(dir, 'record.jsonl'));
/** One line more: what happened ('start', 'end', or 'gone' for a run that died without a word) to the run with number `n`. A record that cannot be written stops nobody. */
function note(dir, row) {
  const file = recordOf(dir), made = !existsSync(file);
  try { appendFileSync(file, `${JSON.stringify({ at: new Date().toISOString(), ...row })}\n`); if (made) chmodSync(file, 0o666); } catch { /* no record */ }
}
/** The runs in a record, in order of their start: { start, end, died, n, who, place, pid, folder }. `end` is null while a run works; of one that died it is when the next run noticed. */
export function runsOf(text) {
  const runs = [], open = new Map(); // by number: numbers start anew when the line is empty
  for (const line of text.split('\n')) {
    let r; try { r = JSON.parse(line); } catch { continue; }
    if (r.event === 'start') { const { at, event, ...rest } = r, run = { start: at, end: null, died: false, ...rest }; runs.push(run); open.set(r.n, run); }
    else if (open.has(r.n)) { Object.assign(open.get(r.n), { end: r.at, died: r.event === 'gone' }); open.delete(r.n); }
  }
  return runs;
}

/** The tickets in `line` whose runs live. The others go: nobody locks them. */
async function living(line) {
  const names = readdirSync(line); if (!names.length) return [];
  const free = await new Promise((done, reject) => {
    const sh = spawn('sh', ['-c', 'for t; do flock -n -s "$t" true && echo "$t"; done; true', 'sh', ...names], { cwd: line, stdio: ['ignore', 'pipe', 'inherit'] }); let out = '';
    sh.stdout.on('data', d => { out += d; }); sh.once('error', reject); sh.once('close', () => done(new Set(out.split('\n'))));
  });
  for (const name of free) if (name) { rmSync(join(line, name), { force: true }); const t = ticketOf(name); if (t.state === 'run') note(dirname(line), { event: 'gone', n: t.n }); }
  return names.filter(name => !free.has(name)).map(ticketOf);
}

/** Stand in line (draws()) until next() lets this run start. Returns the function that takes its ticket out of the line. */
async function standInLine({ alone, endless, dir, slots, holders, who }) {
  const line = join(dir, 'line'), book = join(dir, 'book');
  const reading = async f => { const h = hold(book, { holders }); try { await h.got; return await f(await living(line)); } finally { h.drop(); } };
  let mine, ticket, wake = () => {}, left = true, guard = null; // `left`: a ticket went since the line was read last
  // a ticket that goes is what a waiting run waits for; its name also goes when the run starts, which costs one look more
  const eye = watch(line, (_, name) => { if (!name || !existsSync(join(line, name))) { left = true; wake(); } });
  // A run that is killed with all its children leaves its ticket lying, and no file goes. The kernel frees the ticket's lock then: one child waits for the locks of all others.
  const unguard = () => { guard?.drop(); guard = null; };
  const watchOver = others => {
    const sh = spawn('sh', ['-c', 'for t; do { flock -s 9 && echo; } 9< "$t" & done 2> /dev/null; wait', 'sh', ...others.map(t => t.name)], { cwd: line, stdio: ['ignore', 'pipe', 'ignore'], detached: true });
    sh.on('error', () => {}); if (!sh.pid) return; holders.push(sh.pid); let on = true;
    sh.stdout.on('data', () => { if (on) { left = true; wake(); } });
    guard = { drop() { on = false; const i = holders.indexOf(sh.pid); if (i < 0) return; holders.splice(i, 1); try { process.kill(-sh.pid, 'SIGKILL'); } catch { /* already gone */ } } };
  };
  const leave = () => { unguard(); eye.close(); ticket?.end(); };
  try {
    const draw = async tickets => {
      if (!draws(tickets, { alone, who })) return false;
      mine = { n: Math.max(0, ...tickets.map(t => t.n)) + 1, alone, endless, state: 'wait', who };
      // the ticket's child takes the file away when this process ends, also when it is killed, and only then lets the lock go. It writes the run down as gone; after the `end` of a run that says goodbye that changes nothing
      ticket = held(join(line, nameOf(mine)), false, 'chmod a+r "$2"; echo locked; cat; for f in "$1".*.run.*; do [ ! -e "$f" ] || echo "{\\"at\\":\\"$(date -u +%FT%TZ)\\",\\"event\\":\\"gone\\",\\"n\\":$4}" >> "$3"; done; rm -f "$1".*', [], join(line, String(mine.n).padStart(6, '0')), join(line, nameOf(mine)), recordOf(dir), String(mine.n));
      await ticket.got; return true;
    };
    for (;;) {
      unguard(); left = false; let others = [];
      const go = mine ? await reading(tickets => {
        others = tickets.filter(t => t.n !== mine.n); const me = next(tickets, slots).find(t => t.n === mine.n); if (!me) return false;
        renameSync(join(line, me.name), join(line, nameOf({ ...me, state: 'run' }))); return true;
      }) : await reading(draw) && null;
      if (go === null) continue; // it has its number: now who may start
      if (go) { eye.close(); return Object.assign(leave, { n: mine.n, ticket: join(line, nameOf({ ...mine, state: 'run' })) }); }
      if (others.length) watchOver(others);
      if (!left) await new Promise(f => { wake = f; if (left) f(); });
    }
  } catch (e) { leave(); throw e; }
}

/** Whether another worker waits in the line. */
export async function othersWait({ dir = LOCK, who = workerOf(), holders = [] } = {}) {
  const book = hold(join(dir, 'book'), { holders });
  try { await book.got; return (await living(join(dir, 'line'))).some(t => t.state !== 'run' && t.who !== who); } finally { book.drop(); }
}

/** A folder that is open to every user from the moment it exists. */
function makeFolder(d) { const mask = process.umask(0); try { mkdirSync(d, { mode: 0o777 }); } catch (e) { if (e.code !== 'EEXIST') throw e; } finally { process.umask(mask); } }

const SLICE = 'workers.slice', SYSTEMD = ['org.freedesktop.systemd1', '/org/freedesktop/systemd1', 'org.freedesktop.systemd1.Manager'];
/**
 * Puts this process, with all that it starts from now on, in a scope of its own in `workers.slice`, as `systemd-run --user --scope --slice=workers.slice` does. That slice holds the limits for all workers of a
 * shared Linux machine, and its pause. A script that another machine started over ssh stands outside of it. The name begins as that of the scope which Chrome makes for itself, so the machine's limit for one browser holds for it; Chrome stays in it (lib.mjs `chromeOptions`). Says whether it is in there; where the slice does not exist nothing happens.
 */
export async function joinWorkers({ group = () => readFileSync('/proc/self/cgroup', 'utf8'), slice = `/sys/fs/cgroup/user.slice/user-${process.getuid?.()}.slice/user@${process.getuid?.()}.service/${SLICE}`, call = (...a) => execFileSync('busctl', a, { stdio: 'ignore', timeout: 5000, env: { ...process.env, XDG_RUNTIME_DIR: process.env.XDG_RUNTIME_DIR || `/run/user/${process.getuid()}` } }) } = {}) {
  const inside = () => { try { return group().includes(`/${SLICE}/`); } catch { return false; } };
  if (inside()) return true; if (!existsSync(slice)) return false;
  try { call('--user', 'call', ...SYSTEMD, 'StartTransientUnit', 'ssa(sv)a(sa(sv))', `app-com.google.Chrome-pictures-${process.pid}-${Date.now()}.scope`, 'fail', '3', 'PIDs', 'au', '1', String(process.pid), 'Slice', 's', SLICE, 'CollectMode', 's', 'inactive-or-failed', '0'); } catch { return false; }
  for (let i = 0; i < 100 && !inside(); i++) await new Promise(f => setTimeout(f, 20)); // systemd answers before it has moved the process
  return inside();
}

/** Wait for a slot, or for the machine alone. `endless`: nothing makes this run end its turn. `beside`: a run alone starts at once, beside the others: halo, where a timed run stopped a line of ten. Returns the function that gives it back. */
export async function takeSlot({ alone = false, endless = false, dir = LOCK, slots = SLOTS, holders = [], who = workerOf(), beside = TIMED_BESIDE && dir === COMMON } = {}) {
  if (CHIP && dir === COMMON && !await joinWorkers()) console.error(`this run stands outside of ${SLICE}: the limits for all workers do not reach it`);
  if (alone && beside) { // no place, and nobody waits for it; what else worked here stands beside its numbers (load)
    let open = true; const id = `t${process.pid}`, end = () => { if (!open) return; open = false; process.off('exit', end); note(dir, { event: 'end', n: id }); delete process.env.SHOTS_SLOT; };
    makeFolder(dir); process.on('exit', end); process.env.SHOTS_SLOT = dir; note(dir, { event: 'start', n: id, who, place: 'timed', pid: process.pid, folder: process.cwd() }); return end;
  }
  const gateDir = join(dir, 'gate'), names = Array.from({ length: slots }, (_, i) => join(dir, `slot-${i + 1}`)), mine = [];
  for (const d of [dir, gateDir, join(dir, 'line'), join(dir, 'book'), ...names]) makeFolder(d);
  try { const file = join(dir, 'places'); if (!existsSync(file) || readFileSync(file, 'utf8') !== String(SLOTS)) { writeFileSync(file, String(SLOTS)); chmodSync(file, 0o666); } } catch { /* another user's: remote.sh only reads it to choose a machine */ }
  const leave = await standInLine({ alone, endless, dir, slots, holders, who });
  const take = async (d, shared) => { const h = hold(d, { shared, holders }); mine.push(h); await h.got; return h; };
  let place = 'alone', open = false;
  const end = () => { if (!open) return; open = false; process.off('exit', end); note(dir, { event: 'end', n: leave.n }); if (process.env.SHOTS_SLOT === leave.ticket) delete process.env.SHOTS_SLOT; };
  const back = () => { for (const h of mine.splice(0)) h.drop(); end(); leave(); };
  try {
    // from here on only older copies of this tool can stand in the way
    if (!alone) { // the first slot that is free is this run's, and it leaves the other lines
      const lines = names.map(d => hold(d, { holders })); mine.push(...lines);
      const first = await Promise.race(lines.map(h => h.got.then(() => h)));
      for (const h of lines) if (h !== first) h.drop();
      place = `slot ${lines.indexOf(first) + 1}`;
    }
    const gate = await take(gateDir, false);
    await take(dir, !alone);
    gate.drop();
    open = true; process.on('exit', end); process.env.SHOTS_SLOT = leave.ticket; // what this run starts works in its place (slotForBrowser)
    note(dir, { event: 'start', n: leave.n, who, place, pid: process.pid, folder: process.cwd() });
    return back;
  } catch (e) { back(); throw e; }
}

let own = null; // the slot that this process took for its browsers, and how many of them are open
/** For lib.mjs `launch`: a browser that no run of this tool started gets a slot of its own, or none starts. All browsers of one process share one, so that it never waits for itself. Returns the function to call when the browser is gone. */
export async function slotForBrowser(options = {}) {
  if (!own) {
    const say = setTimeout(() => console.error(`waiting for a browser slot (${LOCK})`), 1000);
    own = { open: 0, got: takeSlot({ endless: true, slots: LOCAL_SLOTS, ...options }).finally(() => clearTimeout(say)) };
    own.got.then(() => { own.eye = watchStill({ onStill: () => { console.error(STOOD); process.exit(124); } }); }, () => {});
  }
  const mine = own, done = back => { if (--mine.open === 0) { if (own === mine) own = null; mine.eye?.(); back(); } };
  mine.open++; let back; try { back = await mine.got; } catch (e) { own = null; throw e; }
  const busy = mayStart(); if (busy) { done(back); throw new Error(`no browser starts here now: ${busy}`); }
  let gone = false; return () => { if (!gone) { gone = true; done(back); } };
}

// ---- a machine that somebody works at ----
// Windows programs start through the WSL session socket that WSL_INTEROP names. A detached job (jawn-ops fleet run
// --detach) inherits the socket of the wsl.exe session that started it, which closes when that session ends; the
// sockets of the sessions still open under /run/WSL work. Use the first that answers `ask`, and keep it in this
// process's environment, so node.exe and taskkill.exe go through it too.
export function windowsSession(ask) {
  let sockets = [];
  try { sockets = readdirSync('/run/WSL').filter(f => f.endsWith('_interop')).map(f => `/run/WSL/${f}`); } catch { /* no WSL session folder */ }
  const own = process.env.WSL_INTEROP;
  for (const socket of [own, ...sockets.filter(s => s !== own)]) {
    if (socket) process.env.WSL_INTEROP = socket;
    try { return ask(); } catch { /* this session's socket is closed */ }
  }
  throw new Error(`no WSL session socket starts Windows programs (WSL_INTEROP ${own ?? 'unset'}, ${sockets.length} under /run/WSL); run it from a WSL shell or a foreground jawn-ops fleet run`);
}
/** The exit code of a run that did not start, or did not go on, because somebody else uses the machine. */
export const BUSY = 69;
/** The exit code of a run whose graphics card stopped answering. On a desktop its guard then starts nothing heavy until somebody has looked. */
export const STALLED = 70;
const GUARD = '/mnt/c/ProgramData/jawn-fleet/heavy.json', OLD = 10; // seconds; the guard writes every 2
/**
 * The one place that decides whether heavy work may start here now: null, or why not. Asked before each start and each new turn. Only a Windows machine with WSL is somebody's desktop.
 * There the guard of jawn-ops (docs/heavy.md in that repository) answers. No answer, and an old one, count as somebody's use. During a run the guard ends the run itself.
 */
export function mayStart({ windows = WINDOWS, read = () => readFileSync(GUARD, 'utf8'), now = Date.now() / 1000 } = {}) {
  if (!windows) return null;
  let says; try { says = JSON.parse(read()); } catch (e) { return `the guard of this machine gives no answer (${e.message.split('\n')[0]})`; }
  if (!(Math.abs(now - says.sampled_at) <= OLD)) return 'the answer of this machine\'s guard is old';
  return says.start === true ? null : says.why || 'somebody uses this machine';
}

/** Percent of the last 10 seconds in which something on this machine waited for a processor (Linux, /proc/pressure/cpu), or null where the kernel does not say. */
export function pressure(read = () => readFileSync('/proc/pressure/cpu', 'utf8')) {
  try { return Number(/^some avg10=([\d.]+)/m.exec(read())[1]); } catch { return null; }
}
/** What else works on this machine: percent that waits for a processor, percent that the graphics chip is busy (null: not known), and the browsers' runs. A run that measures time beside others writes it beside its numbers. */
export function load(dir = LOCK) {
  let chip = null; try { for (const c of readdirSync('/sys/class/drm')) if (/^card\d+$/.test(c)) try { chip = Math.max(chip ?? 0, Number(readFileSync(`/sys/class/drm/${c}/device/gpu_busy_percent`, 'utf8'))); } catch { /* it does not say */ } } catch { /* no card */ }
  let runs = 0; try { runs = readdirSync(join(dir, 'line')).filter(f => ticketOf(f).state === 'run').length; } catch { /* no line */ }
  return { cpu_waits: pressure(), chip_busy: chip, runs };
}
export const QUIET = 5; // percent: below this nothing else takes a processor from the run that measures

// ---- a run that stands still ----
/** Processor seconds of `pid` and all that it started, by process (Linux, /proc). */
export function usedBy(pid) {
  const parent = new Map(), used = new Map(), mine = new Map();
  for (const d of readdirSync('/proc')) if (/^\d+$/.test(d)) try { const s = readFileSync(`/proc/${d}/stat`, 'utf8'), f = s.slice(s.lastIndexOf(')') + 2).split(' '); parent.set(Number(d), Number(f[1])); used.set(Number(d), (Number(f[11]) + Number(f[12])) / 100); } catch { /* it ended */ }
  const kids = new Map(); for (const [p, up] of parent) kids.set(up, [...kids.get(up) ?? [], p]);
  for (const todo = [pid]; todo.length;) { const p = todo.pop(); if (used.has(p)) mine.set(p, used.get(p)); todo.push(...kids.get(p) ?? []); }
  return mine;
}
/**
 * `onStill` once the run `pid` stood still for `still` ms while another run waits. To stand still is to use less than a fifth of one processor: of 40 runs on halo none that
 * works used that little for more than 5 s (it takes 1 to 2 processors), and one that hung used a tenth of one. Returns what ends the watch. On Windows' side no process of the browser can be seen from here.
 */
export function watchStill({ pid = process.pid, onStill, every = 15000, still = 90000, least = 0.2, waits = someoneWaits, read = usedBy, seen = process.platform === 'linux' && !WINDOWS }) {
  if (!seen) return () => {};
  let before = read(pid), at = Date.now(), quiet = 0, over = false;
  const eye = setInterval(() => {
    const now = read(pid), t = Date.now(); let work = 0; for (const [p, s] of now) work += Math.max(0, s - (before.get(p) ?? 0));
    const time = Math.min(t - at, 2 * every); // a pause of all workers also stops this watch
    quiet = work * 1000 < least * time ? quiet + time : 0; before = now; at = t;
    if (quiet >= still && !over && waits()) { over = true; clearInterval(eye); onStill(); }
  }, every); eye.unref();
  return () => { over = true; clearInterval(eye); };
}
const someoneWaits = () => { try { return readdirSync(join(LOCK, 'line')).some(f => ticketOf(f).state === 'wait'); } catch { return false; } };
const STOOD = 'this run used no processor for 90 s while others wait: ended, and its place goes to the next one';

// For a command that works in rounds, started by this tool: `kept()` is what its turn before kept, or null; after each round `roundDone(state)` keeps `state` and ends the turn when it is over.
export const kept = (file = process.env.SLOT_KEEP) => (file && existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : null);
export function roundDone(state, { file = process.env.SLOT_KEEP, ms = process.uptime() * 1000, exit = process.exit } = {}) {
  if (file && ms > TURN) { writeFileSync(file, JSON.stringify(state)); exit(MORE); }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const args = process.argv.slice(2), alone = args[0] === '--alone'; if (alone) args.shift();
  if (args[0] === '--record') {
    const since = Date.now() - 3600000 * (Number(args[1]) || 24), at = s => (s ? new Date(s).toLocaleString('sv') : 'works');
    for (const r of existsSync(recordOf()) ? runsOf(readFileSync(recordOf(), 'utf8')) : []) if (Date.parse(r.end ?? r.start) >= since) console.log([at(r.start), at(r.end) + (r.died ? ' (died)' : ''), r.who, r.place, r.pid, r.folder].join('  '));
    process.exit(0);
  }
  if (!args.length) { console.error('usage: node tools/viewer-test/slot.mjs [--alone] COMMAND [ARGS...] | --record [HOURS]'); process.exit(2); }
  const holders = [], keep = mkdtempSync(join(tmpdir(), 'slot-keep-'));
  let child = null; const group = sig => { try { return process.kill(-child.pid, sig); } catch { return false; } }; // the command and all that it started
  const leave = () => { for (const h of holders) try { process.kill(-h, 'SIGKILL'); } catch { /* already gone */ } };
  process.on('exit', () => { leave(); rmSync(keep, { recursive: true, force: true }); });
  for (const sig of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(sig, () => { if (child) group(sig); else process.exit(128 + constants.signals[sig]); });
  for (;;) {
    const say = setTimeout(() => console.error(`waiting for ${alone ? 'the machine alone' : `one of ${LOCAL_SLOTS} browser slots`} (${LOCK})`), 1000);
    const back = await takeSlot({ alone, slots: LOCAL_SLOTS, endless: !alone, holders }); clearTimeout(say);
    const busy = mayStart(); if (busy) { console.error(`not started: ${busy}`); process.exit(BUSY); }
    const door = watch(keep, (_, name) => { if (name === 'release') { awake(); back(); } }); // its browser is on another machine (lib.mjs `launch`): the place here is free. Before the command starts, so that no word of it is missed
    child = spawn(args[0], args.slice(1), { stdio: 'inherit', detached: true, env: { ...process.env, SLOT_KEEP: join(keep, 'state.json'), ...(!alone && { SHOTS_RELEASE: join(keep, 'release') }) } });
    let ended = false, eye = null; const beside = alone && TIMED_BESIDE, says = when => { if (beside) console.error(`load ${when} the timed run: ${JSON.stringify(load())}`); }; says('before');
    const awake = beside ? () => {} : watchStill({ pid: child.pid, onStill: () => { ended = true; console.error(STOOD); group('SIGTERM'); } });
    const late = alone && !beside ? setTimeout(async () => { // a ticket that comes is what ends it from now on
      const look = async () => { if (!ended && await othersWait({ holders }) && !ended) { ended = true; console.error(`alone for ${2 * TURN / 60000} min while others wait: ended. Let the command work in rounds (roundDone)`); group('SIGTERM'); } };
      eye = watch(join(LOCK, 'line'), look); await look();
    }, 2 * TURN) : null;
    const code = await new Promise(f => {
      child.on('error', e => { console.error(e.message); f(127); });
      child.on('exit', (c, sig) => f(c ?? 128 + constants.signals[sig]));
    });
    clearTimeout(late); eye?.close(); door.close(); awake(); says('after');
    group('SIGKILL'); for (let i = 0; i < 50 && group(0); i++) await new Promise(f => setTimeout(f, 100)); // what the command left running goes before the slot does
    if (code !== MORE || ended) process.exit(ended ? 124 : code);
    child = null; ended = true; back();
  }
}
