// The machine's browsers: a run that takes pictures or checks a page has one of a few slots, a run that measures time has the machine alone.
//   node tools/viewer-test/slot.mjs [--alone] COMMAND [ARGS...]     runs a command in a slot; its exit code is this one's
// All locks are kernel locks (flock) on shared folders, each held by a child process: the kernel drops a lock when its child ends, however the run ends, so no
// stale lock exists, and runs of root and of users share them. SHOTS_LOCK names another folder than /tmp/campus-shots.
//   slot-1 ... slot-N   one browser each
//   the folder itself   shared by every run in a slot, whole for a run alone (a plain `flock /tmp/campus-shots COMMAND` is alone too)
//   gate                taken on the way to the folder, and kept by a run alone while it waits: runs that come later stand behind it
import { spawn } from 'node:child_process';
import { mkdirSync, readFileSync } from 'node:fs';
import { availableParallelism, constants, totalmem } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

export const LOCK = process.env.SHOTS_LOCK || '/tmp/campus-shots';
/** How many browsers work side by side: drawing in software takes about 6 threads and 8 GB each. */
export const slotsFor = (threads, bytes) => Math.max(1, Math.min(Math.floor(threads / 6), Math.floor(bytes / 8e9)));
export const SLOTS = slotsFor(availableParallelism(), totalmem());

/** Lock the folder `dir`, alone or shared, by a child in a process group of its own, whose number stands in `holders` while it lives. `got`: it has the lock; `drop` gives it back, or stops waiting. */
export function hold(dir, { shared = false, holders = [] } = {}) {
  const child = spawn('flock', [shared ? '-s' : '-x', dir, 'sh', '-c', 'echo locked; exec cat'], { stdio: ['pipe', 'pipe', 'inherit'], detached: true });
  if (child.pid) holders.push(child.pid);
  const got = new Promise((done, reject) => {
    child.stdout.once('data', done);
    child.once('error', reject);
    child.once('exit', code => reject(new Error(`flock ${dir} exited ${code}`)));
  });
  got.catch(() => {}); // one that is dropped while it waits is no error
  return { got, drop() {
    const i = holders.indexOf(child.pid); if (i < 0) return;
    holders.splice(i, 1); try { process.kill(-child.pid, 'SIGKILL'); } catch { /* already gone */ }
  } };
}

/** Wait for a slot, or for the machine alone. Returns the function that gives it back. */
export async function takeSlot({ alone = false, dir = LOCK, slots = SLOTS, holders = [] } = {}) {
  const gateDir = join(dir, 'gate'), names = Array.from({ length: slots }, (_, i) => join(dir, `slot-${i + 1}`)), mine = [];
  // umask 0 for the mkdir, so the folders are open to every user from the moment they exist
  const mask = process.umask(0);
  try { for (const d of [dir, gateDir, ...names]) try { mkdirSync(d, { mode: 0o777 }); } catch (e) { if (e.code !== 'EEXIST') throw e; } } finally { process.umask(mask); }
  const take = async (d, shared) => { const h = hold(d, { shared, holders }); mine.push(h); await h.got; return h; };
  const back = () => { for (const h of mine.splice(0)) h.drop(); };
  try {
    if (!alone) { // in line at every slot; the first that comes free is this run's, and it leaves the other lines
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
