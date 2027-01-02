// Screenshots of the viewer from a list of poses, for before/after comparison and visual checks. Every worker uses
// this one tool; see tools/viewer-test/README.md for the pose file and the options.
//   node tools/viewer-test/shots.mjs <poses.json> <outdir> [--compare [--base REF] | --before-url URL] [--url URL]
//   node tools/viewer-test/shots.mjs --lend PORT --gpu    a browser for a script on another machine (far.mjs), on a desktop: it waits for a place, says where the browser listens and holds it until it is stopped
//        [--only a,b] [--quality q] [--size WxH[@DENSITY]] [--slow N] [--line MBIT[,MS]] [--ui] [--timeout MIN] [--stall MIN] [--user NAME] [--gpu | --software] [--resume]
// This process never starts a browser. It takes one of the machine's browser slots (slot.mjs),
// builds and serves the sites, and starts shots-run.mjs in its own process group to drive Chrome. On the time
// limit, Ctrl-C, SIGTERM or SIGHUP it kills that group and Chrome's (Playwright starts Chrome in a group of its own)
// with SIGKILL, and checks that nothing is left.
import { execFileSync, spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { appendFileSync, chmodSync, chownSync, copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { homedir, totalmem } from 'node:os';
import { dirname, join, relative, resolve } from 'node:path';
import { createInterface } from 'node:readline';
import { LOST, ROOT, again, checkChrome, drawsOn, renderNode, serve, shot } from './lib.mjs';
import { BUSY, LOCK, QUIET, SLOTS, SOFT_SLOTS, STALLED, TIMED_BESIDE, TURN, hold, load, mayStart, othersWait, pressure, takeSlot, windowsSession } from './slot.mjs';

const USAGE = 'usage: node tools/viewer-test/shots.mjs <poses.json> <outdir> [--compare [--base REF] | --before-url URL] [--url URL] [--only a,b] [--quality q] [--size WxH[@DENSITY]] [--slow N] [--line MBIT[,MS]] [--ui] [--timeout MIN] [--stall MIN] [--user NAME] [--gpu | --software] [--resume]';
const args = process.argv.slice(2);
const flag = (name, fallback = null) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const bool = name => { const i = args.indexOf(name); if (i >= 0) args.splice(i, 1); return i >= 0; };
const fail = (text, code = 2) => { console.error(text); process.exit(code); };

const lend = Number(flag('--lend', '0'));
const beforeUrl = flag('--before-url'), base = flag('--base', 'origin/main'), afterUrl = flag('--url');
const compare = bool('--compare') || Boolean(beforeUrl), ui = bool('--ui'), askedGpu = bool('--gpu'), software = bool('--software'), resume = bool('--resume');
const only = flag('--only')?.split(',') ?? null, quality = flag('--quality', 'medium'), size = flag('--size', '1280x800');
const slow = Number(flag('--slow', '1')), line = flag('--line')?.split(',').map(Number) ?? null; // a slower processor and line, through the debugging protocol
// on WSL with Windows interop (Legion, a4000) and on Linux with a graphics card (halo) the browser runs on it unless --software; `gpu` is settled after the
// lock, for the whole run: a before and its after are always drawn by the same one
let gpu = askedGpu || (!software && (existsSync('/proc/sys/fs/binfmt_misc/WSLInterop') || Boolean(drawsOn())));
const minutes = Number(flag('--timeout', '60')), stallMin = Number(flag('--stall', '15')), shooter = flag('--user', process.env.SHOTS_USER || 'shooter');
if (lend) args.push('-', mkdtempSync('/tmp/campus-lent-'));
const [posesFile, outArg] = args;
if (!posesFile || !outArg || args.length !== 2) fail(USAGE);
if (!(minutes > 0 && stallMin >= 1)) fail('--timeout and --stall take minutes, for example --timeout 30; --stall is 1 or more (a load reports every 10 s)');
if (askedGpu && software) fail('--gpu and --software exclude each other');
const [width, height, scale = 1] = size.split(/[x@]/).map(Number);
if (!(width > 0 && height > 0 && scale > 0)) fail('--size takes WIDTHxHEIGHT, with @DENSITY for a phone, for example --size 1280x800 or --size 390x844@3');
if (!(slow >= 1)) fail('--slow takes how many times slower the processor is, for example --slow 4');
if (line && !(line.length <= 2 && line[0] > 0 && (line[1] ?? 0) >= 0)) fail('--line takes megabits a second and, after a comma, the delay in ms, for example --line 10,50');

let poses = lend ? [] : JSON.parse(readFileSync(posesFile, 'utf8'));
if (only) poses = poses.filter(p => only.includes(p.name));
if (!poses.length && !lend) fail(`no poses to shoot in ${posesFile}${only ? ` named ${only.join(', ')}` : ''}`);
for (const p of poses) {
  const vec = (v, n) => Array.isArray(v) && v.length === n && v.every(Number.isFinite);
  if (!p.name || !/^[\w.-]+$/.test(p.name) || (!p.strip?.film && !p.stop && (!vec(p.camera, 3) || !vec(p.target, 3))) || (p.ground && !vec(p.ground, 2))) fail(`bad pose ${JSON.stringify(p)}: needs a name (letters, digits, . _ -), camera [x, y, z], target [x, y, z] (neither for a film strip or a stop), optional ground [x, z]`);
  if (p.mode && !['orbit', 'walk', 'fly'].includes(p.mode)) fail(`pose ${p.name}: mode is orbit, walk or fly`);
  const count = n => n === undefined || (Number.isInteger(n) && n > 0);
  if (p.frametime !== undefined && p.frametime !== true && !(typeof p.frametime === 'object' && count(p.frametime.frames) && count(p.frametime.seconds) && (p.frametime.warmup === undefined || p.frametime.warmup === 0 || count(p.frametime.warmup)) && (p.frametime.blank === undefined || typeof p.frametime.blank === 'boolean'))) fail(`pose ${p.name}: frametime is true or { "frames": N, "warmup": N, "seconds": N, "blank": true|false }`);
}
const out = resolve(outArg);
// the pictures are left out of the tree hash, so the folder must hold no source
if (!/^\.\.(\/|$)/.test(relative(ROOT, out)) && execFileSync('git', ['-C', ROOT, 'ls-files', '--', out], { encoding: 'utf8' })) fail(`output folder ${out} holds files of the checkout: use one of its own`);
mkdirSync(out, { recursive: true });

// ---- progress: every finished pose is recorded in <out>/progress.json as it finishes ----
// Pictures are written as they are taken. --resume skips the poses (and compare sheets) a stopped run finished, if
// the run is the same: the same poses and options, and with --compare the same before commit. Otherwise it refuses.
// Read and written only under the machine-wide lock, so two runs on one output folder cannot interleave. The fatal
// problems of finished poses are kept too, so a resumed run that skips them still fails.
const PROGRESS = join(out, 'progress.json');
// the working tree's state (commit, changes, new files and their contents, but not this run's own pictures) when the after
// build is built from it
const tree = () => {
  const g = (...a) => execFileSync('git', ['-C', ROOT, ...a], { maxBuffer: 1 << 30 });
  const fresh = g('ls-files', '-z', '--others', '--exclude-standard').toString().split('\0').filter(f => f && /^\.\.(\/|$)/.test(relative(out, join(ROOT, f))));
  return [g('rev-parse', 'HEAD'), g('diff', 'HEAD', '--binary'), ...fresh.flatMap(f => [f, createHash('sha256').update(readFileSync(join(ROOT, f))).digest('hex')])].join('\0');
};
let builtTree = null; // the tree the after build came from, set by afterSite
const treeHash = () => createHash('sha256').update(tree()).digest('hex');
let sameRun = null; // set after `gpu` is settled: pictures of a GPU run and a software run never mix
const runHash = () => createHash('sha256').update(JSON.stringify({ poses, compare, beforeUrl, afterUrl, quality, size, ui, gpu, slow, line,
  tree: builtTree, // null with --after-url or --url
  base: compare && !beforeUrl ? execFileSync('git', ['-C', ROOT, 'rev-parse', '--verify', `${base}^{commit}`], { encoding: 'utf8' }).trim() : null })).digest('hex').slice(0, 16);
let progress = null, times = []; // times: frame time results (poses with "frametime"), kept in progress.json
const saveProgress = () => { progress.updated = new Date().toISOString(); writeFileSync(`${PROGRESS}.tmp`, `${JSON.stringify(progress, null, 1)}\n`); renameSync(`${PROGRESS}.tmp`, PROGRESS); };
function loadProgress() {
  sameRun = runHash();
  progress = { run: sameRun, gpu, total: poses.length * (compare ? 3 : 1), done: {}, problems: [], frametime: [] };
  if (resume && existsSync(PROGRESS)) {
    const old = JSON.parse(readFileSync(PROGRESS, 'utf8'));
    if (old.run !== sameRun) throw new Error(`--resume: ${PROGRESS} is from another run (other poses, options, working tree or before commit); run without --resume to start again`);
    progress = old;
    console.log(`resuming: ${Object.keys(progress.done).length} of ${progress.total} finished in an earlier run`);
    if (progress.problems.length) { console.log(`problems from the earlier run:\n${progress.problems.join('\n')}`); failed = true; }
  }
  times = progress.frametime;
  for (const d of Object.values(progress.done)) for (const f of d.files) written.add(f);
  saveProgress();
}

// ---- process groups, the time limit and the signals ----
// what the run is doing now, for the time-limit and stall messages; a browser step that does not change for --stall
// minutes ends the run (a page that hangs still answers nothing, so nothing else would say so before --timeout)
let step = 'starting', stepKey, stallTimer = null, card = null; // card: what shots-run says when it asks the graphics card for a pixel, shortly before the limit of a step
function setStep(text) { step = text; clearTimeout(stallTimer); }
function browserStep(text, wait = 0) {
  setStep(text);
  stallTimer = setTimeout(() => {
    const dead = card?.card === `${step} ${stepKey ?? ''}` && !card.answers; // asked in this step
    killAll(`stalled: no progress for ${stallMin} min in step "${step}"${dead ? ', and the graphics card does not answer' : ''}; killed the browser and everything this run started`, dead ? STALLED : 124);
  }, stallMin * 60000 + wait);
}
const groups = new Set(); // process group ids this run started, except the lock holder
const lockHolders = []; // killed last, so the next run starts only after this run's browser is gone
let winPid = null; // --gpu: the Windows node.exe that drives the browser (taskkill /T stops it and its browser)
/** Keep the number, and give it with its start to the guard of a desktop (`jawn-ops heavy run`): only what is registered there counts as ours. */
function windowsProcess({ winPid: pid, winStart }) { winPid = pid; if (process.env.JAWN_HEAVY_PIDS) appendFileSync(process.env.JAWN_HEAVY_PIDS, `${pid} ${winStart}\n`); }
const alive = pgid => { try { process.kill(-pgid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
let ending = false;
async function killAll(why, code) {
  if (ending) return; ending = true;
  if (why) console.error(why);
  if (winPid) try { execFileSync('taskkill.exe', ['/F', '/T', '/PID', String(winPid)], { stdio: 'ignore' }); } catch { /* already gone */ }
  for (const g of groups) try { process.kill(-g, 'SIGKILL'); } catch { /* already gone */ }
  for (let i = 0; i < 50 && [...groups].some(alive); i++) await new Promise(r => setTimeout(r, 100));
  const left = [...groups].filter(alive);
  if (left.length) console.error(`process groups still running after SIGKILL: ${left.join(' ')}`);
  for (const h of lockHolders) try { process.kill(-h, 'SIGKILL'); } catch { /* already gone */ }
  cleanup();
  process.exit(left.length ? 1 : code);
}
let hardStop = null, budget = minutes * 60000, started = 0; // the limit counts the time in a slot, over all turns; not the time in line
/** The time limit counts from here. The wait in the line for a browser slot has none: the order does it. */
function startLimit() { clearTimeout(hardStop); started = Date.now(); hardStop = setTimeout(() => killAll(`timed out after ${minutes} min in step "${step}": killed the browser and everything this run started`, 124), budget); }
startLimit();
for (const [sig, code] of [['SIGINT', 130], ['SIGTERM', 143], ['SIGHUP', 129]]) process.on(sig, () => killAll(`${sig}: killed the browser and everything this run started`, code));

/** Run a command in its own process group, so killAll can stop it and everything it starts. */
function run(cmd, argv, opts = {}) {
  return new Promise((done, reject) => {
    const child = spawn(cmd, argv, { stdio: ['ignore', 'inherit', 'inherit'], detached: true, ...opts });
    groups.add(child.pid);
    child.on('error', reject);
    child.on('exit', code => { groups.delete(child.pid); code === 0 ? done() : reject(new Error(`${cmd} ${argv.join(' ')} exited ${code}`)); });
  });
}

// ---- the machine's browsers (slot.mjs) ----
const timing = poses.some(p => p.frametime);
let workDir = null, gpuDir = null;
function cleanup() { for (const d of [workDir, gpuDir, lend ? out : null]) if (d) rmSync(d, { recursive: true, force: true }); }
let giveBack = null, since = 0; // the slot, and when this turn in it began (slot.mjs TURN)
/** Pictures take one of the machine's slots. A run with a frame time has the machine alone, and starts once nothing else there waits for a processor. */
async function browserSlot(alone = timing) {
  const slots = gpu ? SLOTS : SOFT_SLOTS, what = alone ? TIMED_BESIDE ? 'its start, beside the other runs' : 'the machine alone, to measure frame times' : `one of ${slots} browser slots`;
  setStep(`waiting for ${what}`);
  const wait = setTimeout(() => console.log(`waiting for ${what} (${LOCK})`), 1000);
  clearTimeout(hardStop); if (since) budget -= Date.now() - started; giveBack = await takeSlot({ alone, slots, holders: lockHolders }); startLimit(); clearTimeout(wait); since = Date.now();
  const used = mayStart(); if (used) await killAll(`no browser starts here now: ${used}`, BUSY); // somebody works at this machine: what is finished stays, remote.sh takes the rest elsewhere
  if (!alone || TIMED_BESIDE || !(pressure() > QUIET)) return; // beside others the load stands with each number
  const busy = `waiting for a quiet machine: other work than browsers keeps its processors busy (${pressure()} % pressure, over ${QUIET})`;
  console.log(busy); browserStep(busy); // --stall ends the wait, so the runs behind this one go on
  while (pressure() > QUIET) await new Promise(r => setTimeout(r, 2000)); // the kernel makes the number new every 2 s
}
/** Take the kernel lock on folder `dir`; returns a function that gives it back before the run ends. */
async function lock(dir, what) {
  setStep(`waiting for the lock on ${dir} (${what})`);
  const wait = setTimeout(() => console.log(`waiting for another shots run on this machine: ${what} (flock ${dir})`), 1000), held = hold(dir, { holders: lockHolders });
  await held.got; clearTimeout(wait);
  return held.drop;
}

// ---- the sites to shoot ----
const hasSite = dir => existsSync(join(dir, 'models/main/manifest.json'));
const git = (...a) => execFileSync('git', ['-C', ROOT, ...a], { encoding: 'utf8' }).trim();
async function siteBuild(repo, outDir) {
  if (!existsSync(join(repo, 'tools/web-export/node_modules'))) await run('npm', ['ci', '--prefix', join(repo, 'tools/web-export'), '--prefer-offline', '--no-audit', '--no-fund']);
  mkdirSync(join(ROOT, '.lodcache'), { recursive: true });
  const unlock = await lock(join(ROOT, '.lodcache'), 'the cache of the site build'); // site.sh writes its entries in place
  setStep(`building the site in ${repo}`);
  await run(join(repo, 'tools/web-export/site.sh'), [outDir], { env: { ...process.env, LOD_CACHE: join(ROOT, '.lodcache') } });
  unlock();
}
/** The working tree's site, built when the tree (commit, changes, new files) is not the one the last build came from. */
async function afterSite() {
  await lock(ROOT, 'this working tree\'s site'); // to the end of the run: no other run rebuilds the site being shot
  const site = join(ROOT, '_site'), stamp = join(site, '.shots-tree'), hash = builtTree = treeHash();
  if (hasSite(site) && existsSync(stamp) && readFileSync(stamp, 'utf8') === hash) { console.log('the working tree\'s site is already built'); return site; }
  console.log('building the working tree\'s site (tools/web-export/site.sh)');
  await siteBuild(ROOT, site);
  writeFileSync(stamp, hash); // in _site, so any other site.sh run removes it
  return site;
}
const PAGES = 'https://redhawk.world/', DEPLOYS = 'repos/jamditis/campus-explorer/deployments';
/** The published site, when GitHub says its newest successful deployment is REF's commit; else null (REF is built). */
async function publishedSite(ref) {
  const sha = git('rev-parse', '--verify', `${ref}^{commit}`);
  const api = (path, jq) => execFileSync('gh', ['api', path, '--jq', jq], { encoding: 'utf8', timeout: 30000, stdio: ['ignore', 'pipe', 'ignore'] }).trim();
  try {
    const [id, live] = api(`${DEPLOYS}?environment=cloudflare&per_page=1`, '.[0] | "\\(.id) \\(.sha)"').split(' ');
    if (live === sha && api(`${DEPLOYS}/${id}/statuses?per_page=1`, '.[0].state') === 'success') {
      const r = await fetch(`${PAGES}models/main/manifest.json`, { signal: AbortSignal.timeout(20000) }).catch(() => null);
      if (r?.ok) { console.log(`before: ${ref} at ${sha.slice(0, 12)}, the published site ${PAGES}`); return PAGES; }
      console.log(`the published site does not answer (${r?.status ?? 'no connection'})`); return null;
    }
    console.log(`the published site is ${live.slice(0, 12)}, not ${ref} (${sha.slice(0, 12)})`);
  } catch { console.log('the published site\'s commit could not be read (gh api)'); }
  return null;
}
/** REF's site, built once per commit in a detached worktree under ~/.cache/campus-shots and kept for the next run. */
async function beforeSite(ref) {
  const sha = git('rev-parse', '--verify', `${ref}^{commit}`);
  const dir = join(process.env.XDG_CACHE_HOME || join(homedir(), '.cache'), 'campus-shots', sha.slice(0, 12)), site = join(dir, '_site');
  console.log(`before: ${ref} at ${sha.slice(0, 12)}`);
  mkdirSync(dirname(dir), { recursive: true });
  const unlock = await lock(dirname(dir), 'before builds'); // one at a time; a finished one never changes
  if (hasSite(site)) { unlock(); return site; }
  if (!existsSync(join(dir, '.git'))) { rmSync(dir, { recursive: true, force: true }); git('worktree', 'prune'); git('worktree', 'add', '--detach', dir, sha); }
  console.log(`building ${ref}'s site in ${dir}`);
  await siteBuild(dir, site);
  unlock();
  return site;
}

/** Pose groups that share one page load: same lite profile, quality and URL parameters. */
function groupsFor(base) {
  const byQuery = new Map();
  for (const p of poses) {
    const q = new URLSearchParams({ capture: '', quality: p.quality ?? quality });
    if (p.lite !== undefined) q.set('lite', p.lite ? '1' : '0');
    if (p.away) { q.set('tiles', '1'); q.set('interiors', '0'); } // the campus is hidden there: one tile of it is enough
    for (const [k, v] of Object.entries(p.params ?? {})) q.set(k, String(v));
    const query = `?${q}`.replace('capture=&', 'capture&'), key = `${query} ${p.away ?? ''}`;
    if (!byQuery.has(key)) byQuery.set(key, { query, away: p.away ?? null, url: new URL(query, base).href, poses: [] });
    byQuery.get(key).poses.push(p);
  }
  return [...byQuery.values()];
}

// ---- the browser, as an ordinary user ----
// Each Chrome in a slot gets a memory budget of its own: a transient scope, so it
// is not charged to the memory cap of whichever worker started the run (a full desktop load at medium quality takes
// about 4 GB between the renderer and the GPU process; Legion's worker scopes allow 4.5 GB with no swap).
// One third of the machine's memory (7G on Legion and a4000), less where more than two slots share it, or SHOTS_MEMORY.
const chromeMemory = process.env.SHOTS_MEMORY || `${Math.floor(totalmem() / Math.max(3, SLOTS + 1) / 2 ** 30)}G`;
/**
 * Started as root: Chrome's sandbox needs an ordinary user, and root can give Chrome its own memory scope. Copies the
 * two scripts where that user can read them. Returns the command that starts shots-run.mjs.
 */
function asUser() {
  const plain = { cmd: process.execPath, argv: [join(ROOT, 'tools/viewer-test/shots-run.mjs')], opts: {} };
  if (process.getuid?.() !== 0) return plain;
  let entry;
  try { entry = execFileSync('getent', ['passwd', shooter], { encoding: 'utf8' }).trim().split(':'); } catch {
    throw new Error(`started as root, so Chrome runs as user ${shooter}, who does not exist: create it (useradd --system --create-home ${shooter}) or pass --user NAME`);
  }
  // in /tmp, not TMPDIR, which can sit in a folder that user cannot enter
  workDir = mkdtempSync('/tmp/campus-shots-'); chmodSync(workDir, 0o755);
  for (const f of ['lib.mjs', 'shots-run.mjs']) { copyFileSync(join(ROOT, 'tools/viewer-test', f), join(workDir, f)); chmodSync(join(workDir, f), 0o644); }
  const [, , uid, gid, , home] = entry;
  // a temp folder of that user's own: the caller's TMPDIR (root's) refuses it, and Playwright's mkdtemp fails there
  const tmp = join(workDir, 'tmp'); mkdirSync(tmp, { mode: 0o700 }); chownSync(tmp, Number(uid), Number(gid));
  const env = { ...process.env, HOME: home, USER: shooter, LOGNAME: shooter, TMPDIR: tmp };
  // systemd-run --scope puts itself in the new scope, out of the caller's, drops to the user and starts node there;
  // the process group and the IPC channel carry through
  const scope = ['--scope', '--collect', '--quiet', '-p', `MemoryMax=${chromeMemory}`, '-p', 'MemorySwapMax=0', `--uid=${uid}`, `--gid=${gid}`];
  console.log(`Chrome runs as ${shooter} in its own memory scope: MemoryMax=${chromeMemory}, no swap`);
  return { cmd: 'systemd-run', argv: [...scope, process.execPath, join(workDir, 'shots-run.mjs')], opts: { cwd: workDir, env } };
}

// ---- --gpu: the browser on the Windows side of a WSL machine, on its GPU ----
// WSL has no GPU for Chrome, so shots-run.mjs runs under Windows node.exe and drives a Windows Chrome (or Edge) with
// Direct3D 11. WSL's NAT network lets Windows reach this side's local server, not the other way round, so the
// messages travel on node.exe's stdin and stdout. Playwright for Windows is kept in %LOCALAPPDATA%\campus-shots\pw.
const GPU_PLAYWRIGHT = /^\d+\.\d+\.\d+$/.test(process.env.SHOTS_PLAYWRIGHT ?? '') ? process.env.SHOTS_PLAYWRIGHT : '1.65.1'; // the version of .github/workflows/after.yml, or the one that a borrowing script has
const GPU_BROWSERS = ['%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe', 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'];
/** Start and close the GPU browser once: a launch that fails must show before the run is committed to the GPU. */
async function tryLaunch({ cmd, argv, opts = {}, gpu }) {
  const child = spawn(cmd, argv, { stdio: ['pipe', 'pipe', 'inherit'], detached: true, ...opts });
  groups.add(child.pid);
  let why = 'it ended without a message', timer = null;
  createInterface({ input: child.stdout }).on('line', line => {
    try { const m = JSON.parse(line); if (m.winPid) windowsProcess(m); if (m.problems) why = m.problems[0].split('\n')[0]; } catch { /* not a message */ }
  });
  child.stdin.on('error', () => { /* it ended first: its exit code says so */ });
  child.stdin.write(`${JSON.stringify({ probe: true, gpu })}\n`);
  let late = false;
  const code = await new Promise((done, reject) => {
    // end it and its browser, then wait for the close: nothing of it may run beside the software browser
    timer = setTimeout(() => {
      late = true;
      if (winPid) try { execFileSync('taskkill.exe', ['/F', '/T', '/PID', String(winPid)], { stdio: 'ignore' }); } catch { /* already gone */ }
      child.stdin.end(); // shots-run ends when its input closes
      timer = setTimeout(() => { try { process.kill(-child.pid, 'SIGKILL'); } catch { /* already gone */ } }, 20000);
    }, 60000);
    child.once('error', reject); child.once('close', c => done(late ? 'no answer in 60 s' : c));
  }).finally(() => clearTimeout(timer));
  groups.delete(child.pid); winPid = null;
  if (code !== 0) throw new Error(`the GPU browser does not start (${code}): ${why}`);
}
// ---- --gpu on Linux: the local Chrome on the machine's GPU through Vulkan (halo) ----
/**
 * Whether this Windows has the part of NVIDIA's workstation driver (597.16 has it) in which the graphics process of a headless Chrome or Edge 159
 * ends soon after the viewer opens, through Direct3D 11. Through Direct3D 11 on 12 it does not: such a machine takes that.
 */
const DRIVERS = '/mnt/c/Windows/System32/DriverStore/FileRepository';
const crashes = () => { try { return readdirSync(DRIVERS).some(d => d.startsWith('nv') && existsSync(join(DRIVERS, d, 'NvMemMapStoragex.dll'))); } catch { return false; } };
async function gpuRunner() {
  if (!existsSync('/proc/sys/fs/binfmt_misc/WSLInterop')) {
    if (!renderNode({ env: {} })) throw new Error('--gpu needs WSL on a Windows machine with a GPU (Legion, a4000) or a Linux GPU render node (/dev/dri/renderD*): neither here');
    console.log('--gpu: the local Chrome through ANGLE on Vulkan');
    const runner = { ...asUser(), gpu: { angle: 'vulkan' } };
    if (!askedGpu) await tryLaunch(runner);
    return runner;
  }
  const out = (cmd, argv) => execFileSync(cmd, argv, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 30000 }).replace(/\r/g, '').trim();
  const local = windowsSession(() => out('cmd.exe', ['/c', 'echo %LOCALAPPDATA%'])), toWsl = w => out('wslpath', ['-u', w]), toWin = u => out('wslpath', ['-w', u]);
  const home = toWsl(`${local}\\campus-shots`), pw = join(home, GPU_PLAYWRIGHT === '1.65.1' ? 'pw' : `pw-${GPU_PLAYWRIGHT}`);
  mkdirSync(pw, { recursive: true });
  const have = (() => { try { return JSON.parse(readFileSync(join(pw, 'node_modules/playwright-core/package.json'), 'utf8')).version; } catch { return null; } })();
  if (have !== GPU_PLAYWRIGHT) {
    console.log(`installing playwright-core@${GPU_PLAYWRIGHT} for Windows node in ${toWin(pw)}`);
    await run('cmd.exe', ['/c', 'npm', 'install', '--no-save', '--no-package-lock', '--no-audit', '--no-fund', '--prefix', toWin(pw), `playwright-core@${GPU_PLAYWRIGHT}`]);
  }
  const browser = process.env.GPU_BROWSER || GPU_BROWSERS.map(b => b.replace('%LOCALAPPDATA%', local)).find(b => existsSync(toWsl(b)));
  if (!browser) throw new Error(`--gpu: no Chrome or Edge on the Windows side (looked for ${GPU_BROWSERS.join(', ')}); set GPU_BROWSER`);
  // what the launch would refuse, checked here, where a run that did not ask for --gpu can still fall back to software
  out('node.exe', ['--version']);
  checkChrome(out('powershell.exe', ['-NoProfile', '-Command', `(Get-Item '${browser}').VersionInfo.ProductVersion`]));
  gpuDir = mkdtempSync(join(home, 'run-'));
  for (const f of ['lib.mjs', 'shots-run.mjs']) copyFileSync(join(ROOT, 'tools/viewer-test', f), join(gpuDir, f));
  const runner = { cmd: 'node.exe', argv: [toWin(join(gpuDir, 'shots-run.mjs'))], opts: {}, pipe: true, gpu: { browser, playwright: `${toWin(pw)}\\node_modules`, ...(crashes() && { angle: 'd3d11on12' }) } };
  if (!lend) await tryLaunch(runner);
  // Windows' own programs use the card too, and no lock knows them
  if (timing) try { console.log(`the graphics card before the run: ${out('nvidia-smi.exe', ['--query-gpu=utilization.gpu,memory.used', '--format=csv,noheader'])}`); } catch { /* another maker's card */ }
  console.log(`--gpu: ${browser} through Windows node.exe, ANGLE on ${runner.gpu.angle ?? 'd3d11'}`);
  return runner;
}
/** frametime.json: every frame time so far, rewritten as each pose's arrives. */
function writeFrametimes() { writeFileSync(join(out, 'frametime.json'), `${JSON.stringify({ browser: browserVersion, gpu, size, slow, line, browsers, results: times }, null, 1)}\n`); }
// renderers that mean the GPU was not used
const SOFTWARE = /SwiftShader|Basic Render|llvmpipe|software/i;

let failed = false;
const written = new Set(); // pictures in the output folder, from this run or a resumed one
const renderers = []; // { renderer, page } for every page loaded
/** --lend: one browser in a place of this desktop, for the script at the other end of the line. */
async function lendBrowser() {
  await browserSlot(false); setStep('a browser for another machine');
  const runner = await gpuRunner(); if (!runner.pipe) throw new Error('--lend needs a Windows machine with WSL');
  const child = spawn(runner.cmd, runner.argv, { stdio: ['pipe', 'pipe', 'inherit'], detached: true }); groups.add(child.pid);
  createInterface({ input: child.stdout }).on('line', line => { let m; try { m = JSON.parse(line); } catch { console.log(line); return; } if (m.winPid) windowsProcess(m); if (m.lend) console.log(`LEND ${JSON.stringify(m.lend)}`); if (m.problems) console.error(m.problems.join('\n')); });
  child.stdin.write(`${JSON.stringify({ lend, gpu: runner.gpu })}\n`);
  return new Promise(done => child.on('close', code => done(code ?? 1)));
}
/**
 * On halo a run that names no card is given to remote.sh, which draws it on the machine with a free place, this one among them. The sites stay here. Returns its exit code.
 * A signal goes on to it: it ends the run elsewhere before it ends itself.
 */
async function wherever(urls) {
  if (existsSync(PROGRESS)) rmSync(PROGRESS); // an earlier run's
  clearTimeout(hardStop); setStep('drawing on the machine with a free place');
  const options = ['--quality', quality, '--size', size, '--timeout', String(minutes), '--stall', String(stallMin), ...(only ? ['--only', only.join(',')] : []), ...(slow > 1 ? ['--slow', String(slow)] : []), ...(line ? ['--line', line.join(',')] : []), ...(ui ? ['--ui'] : [])];
  const child = spawn('bash', [join(ROOT, 'tools/viewer-test/remote.sh'), posesFile, out, ...urls, ...options], { stdio: ['ignore', 'inherit', 'inherit'], detached: true, env: { ...process.env, SHOTS_AUTO: '1' } });
  for (const sig of ['SIGINT', 'SIGTERM', 'SIGHUP']) { process.removeAllListeners(sig); process.on(sig, () => child.kill('SIGTERM')); }
  const code = await new Promise((done, no) => { child.on('error', no); child.on('close', c => done(c ?? 1)); });
  // what came back counts as this run's own, so that --resume carries it on; not with frame times, which two machines never share. A pose without all of its builds is drawn again, as one card draws a pair
  if (!timing && existsSync(PROGRESS)) {
    progress = JSON.parse(readFileSync(PROGRESS, 'utf8')); if (!progress.gpu) return code; // drawn in software after all: --resume on a card refuses it
    progress.run = runHash(); progress.total = poses.length * (compare ? 3 : 1);
    if (compare) for (const key of Object.keys(progress.done)) if (!progress.done[`compare/${key.slice(key.indexOf('/') + 1)}`]) delete progress.done[key];
    saveProgress();
  }
  return code;
}
let browserVersion = null;
let browsers = 1; // how many this run started, one after another
const STARTS = 3; // browsers one after another when a page loses its WebGL context
if (lend) { let code = 1; try { code = await lendBrowser(); } catch (e) { console.error(e.message ?? e); } await killAll(null, code); }
try {
  // the sites first, without a browser slot: a cold build takes minutes, and another run can shoot in them
  const servers = [];
  const urlOf = async site => { const s = await serve(site); servers.push(s); return s.url; };
  const urls = [afterUrl ?? await urlOf(await afterSite())]; if (compare) urls.push(beforeUrl ?? await publishedSite(base) ?? await urlOf(await beforeSite(base)));
  await lock(out, 'this output folder'); // two runs would write one progress.json
  if (gpu && !askedGpu && !resume && !process.env.CAMPUS_HERE && !process.env.CI && !existsSync('/proc/sys/fs/binfmt_misc/WSLInterop')) { const code = await wherever(urls); cleanup(); process.exit(code); }
  const builds = [{ label: compare ? 'after' : '', fatal: true, groups: groupsFor(urls[0]) }];
  if (compare) builds.push({ label: 'before', fatal: false, groups: groupsFor(urls[1]) });
  await browserSlot();
  let runner = null;
  if (gpu) {
    setStep('starting the GPU browser runner');
    try { runner = await gpuRunner(); } catch (e) {
      if (askedGpu) throw e;
      console.log(`no GPU browser, so this run renders in software: ${e.message}`); gpu = false;
      if (SOFT_SLOTS < SLOTS) { giveBack(); await browserSlot(); } // software takes more of the machine: a place under that limit
    }
  }
  runner ??= asUser();
  loadProgress();

  /** Whether a pose that is timed in turns has its time in every build: that comes before its picture. */
  const timed = name => compare && !poses.find(p => p.name === name)?.strip && builds.every(b => times.some(t => t.pose === name && (t.build ?? '') === b.label));
  /** Whether the time of a pose counts when its browser ends: timed in turns, or its picture is there too. */
  const whole = name => timed(name) || shot(builds, progress.done, name);
  /** One browser from its start to its end, for the poses not done yet: the exit code. */
  let letPast = false; // this browser was ended after a pose, because its turn was over and another worker waits
  const start = async () => {
    browserStep('starting the browser'); letPast = false;
    const child = spawn(runner.cmd, runner.argv, { stdio: runner.pipe ? ['pipe', 'pipe', 'inherit'] : ['ignore', 'inherit', 'inherit', 'ipc'], detached: true, ...runner.opts, env: { ...(runner.opts.env ?? process.env), SHOTS_SLOT: process.env.SHOTS_SLOT } });
    groups.add(child.pid); const own = [child.pid]; let asked = false;
    /** After a finished piece: what is done stands in progress.json, so a browser that ends here loses nothing but the next view's settling. */
    const turnOver = async () => {
      if (asked || Date.now() - since < TURN || Object.keys(progress.done).length >= progress.total) return;
      asked = true; if (!await othersWait({ holders: lockHolders })) { asked = false; return; }
      letPast = true;
      if (winPid) try { execFileSync('taskkill.exe', ['/F', '/T', '/PID', String(winPid)], { stdio: 'ignore' }); } catch { /* already gone */ }
      for (const g of own) try { process.kill(-g, 'SIGKILL'); } catch { /* already gone */ }
    };
    const onMessage = msg => {
      // `key` moves when the step does (bytes of a download), `wait` is time the step spends waiting on purpose
      if (msg.step) { if (msg.step !== step || msg.key !== stepKey) browserStep(msg.step, msg.wait); stepKey = msg.key; return; }
      if (msg.card !== undefined) { if (msg.answers === false || msg.card === card?.card) card = msg; return; }
      if (msg.version) {
        browserVersion = msg.version;
        if (msg.winPid) { windowsProcess(msg); console.log(`browser ${msg.version}, Windows process ${msg.winPid}, GPU, sandbox on`); }
        else { if (msg.chrome) { groups.add(msg.chrome); own.push(msg.chrome); } else console.error('Chrome process not found: a kill reaches only shots-run'); console.log(`Chrome ${msg.version}, process ${msg.chrome}, sandbox on`); }
      }
      if (msg.frametime) {
        // a pose stopped after its timing and before its picture is timed again on --resume: keep the newer result
        const i = times.findIndex(t => t.pose === msg.frametime.pose && t.build === msg.frametime.build);
        if (i >= 0) times.splice(i, 1);
        times.push(TIMED_BESIDE ? { ...msg.frametime, load: load() } : msg.frametime); writeFrametimes();
        if (timed(msg.frametime.pose)) { saveProgress(); turnOver(); } // a pose timed in every build is a piece too: all of them are timed before the first picture
      }
      if (msg.done) { progress.done[msg.done] = { frames: msg.frames, files: [...msg.frames.map(f => f.file), ...(msg.done.startsWith('compare/') ? [`${msg.done.slice(8)}.compare.png`] : []), ...(!compare && msg.frames.length > 1 ? [`${msg.done.split('/')[1]}-strip.png`] : [])] }; saveProgress(); turnOver(); }
      if (msg.renderer) {
        renderers.push(msg);
        if (gpu) console.log(`${msg.page}: ${msg.renderer}`);
        // kept in progress.json at once, so neither a stop nor --resume loses it
        if (gpu && SOFTWARE.test(msg.renderer)) { failed = true; progress.problems.push(`--gpu, but ${msg.page} rendered in software: ${msg.renderer} (--software allows it)`); saveProgress(); }
      }
      if (msg.log) console.log(msg.log);
      if (msg.file) { writeFileSync(join(out, msg.file), Buffer.from(msg.png, 'base64')); written.add(msg.file); }
      if (msg.problems) { console.log(`problems:\n${msg.problems.join('\n')}`); if (msg.fatal) { failed = true; progress.problems.push(...msg.problems); saveProgress(); } }
    };
    // the pictures of finished poses, for the compare sheets this run still has to draw
    const have = {};
    if (compare) for (const [key, d] of Object.entries(progress.done)) have[key] = d.frames.map(f => ({ ...f, png: readFileSync(join(out, f.file)).toString('base64') }));
    const job = { builds, compare, width, height, scale, slow, line, ui, quality, quietMs: 1500, stallMs: stallMin * 60000, gpu: runner.gpu ?? null, done: Object.keys(progress.done), timed: poses.map(p => p.name).filter(timed), have };
    if (runner.pipe) {
      // one JSON message a line; anything else on node.exe's stdout is passed through
      createInterface({ input: child.stdout }).on('line', line => { let msg; try { msg = JSON.parse(line); } catch { console.log(line); return; } onMessage(msg); });
      child.stdin.write(`${JSON.stringify(job)}\n`);
    } else {
      child.on('message', onMessage);
      child.send(job);
    }
    // 'close', not 'exit': it comes after the IPC channel is drained, so no picture still in it is lost
    const code = await new Promise(done => child.on('close', c => done(c ?? 1)));
    if (letPast) { winPid = null; for (let i = 0; i < 50 && own.some(alive); i++) await new Promise(r => setTimeout(r, 100)); for (const g of own) groups.delete(g); }
    return code;
  };
  let code, n = 1, turns = 1;
  for (; ; n++) {
    const kept = [...times]; browsers = n + turns - 1;
    code = await start();
    if (letPast) {
      // a pose that this browser timed in every build counts; one that it was at is timed again in one browser
      if (times.length) { times.splice(0, times.length, ...again(times, times.filter(t => whole(t.pose)), progress.done)); writeFrametimes(); saveProgress(); }
      console.log(`turn ${turns} over after ${Math.round((Date.now() - since) / 1000)} s, ${Object.keys(progress.done).length} of ${progress.total} finished: to the end of the line`);
      giveBack(); await browserSlot(poses.some(p => p.frametime && !whole(p.name))); turns++; n--; continue; // with pictures only left, a slot will do
    }
    if (code !== LOST) break;
    // what that browser timed does not count: both builds of such a pose are timed again, in one browser
    if (times.length) { times.splice(0, times.length, ...again(times, kept, progress.done)); writeFrametimes(); saveProgress(); }
    if (n === STARTS) { console.error(`LOST CONTEXT in ${STARTS} browsers one after another: another browser may keep it (GPU_BROWSER)`); break; }
    console.log(`starting browser ${n + 1} of ${STARTS}`);
  }
  setStep('finishing');
  if (gpu) console.log(`browsers this run started: ${n + turns - 1}, of them lost a WebGL context: ${code === LOST ? n : n - 1}`);
  if (code !== 0) failed = true;
  // a run that ends without a pose's picture failed, whatever the exit codes say
  // shots-run.mjs writes a strip sheet only for more than one frame (6 by default); one frame is a plain picture
  const missing = poses.map(p => compare ? `${p.name}.compare.png` : (p.strip?.frames ?? (p.strip?.film ? p.strip.at?.length ?? 3 : 6)) > 1 && p.strip ? `${p.name}-strip.png` : `${p.name}.png`).filter(f => !written.has(f));
  if (missing.length) { console.error(`no picture written: ${missing.join(' ')}`); failed = true; }
  const wanted = poses.filter(p => p.frametime).length * (compare ? 2 : 1);
  if (wanted) {
    writeFrametimes();
    console.log(`frame times (ms, one still frame, CPU and GPU): ${join(out, 'frametime.json')}`);
    for (const t of times) console.log(`  ${[t.build, t.pose].filter(Boolean).join(' ')}: median ${t.median_ms} (turns ${Math.min(...t.turns_ms)} to ${Math.max(...t.turns_ms)}), p95 ${t.p95_ms} (${t.frames} frames, ${t.triangles} triangles)`);
    if (times.length < wanted) { console.error(`frame times missing: ${wanted - times.length} of ${wanted}`); failed = true; }
  }
  const soft = renderers.filter(r => SOFTWARE.test(r.renderer));
  if (gpu && soft.length) console.error(`--gpu, but ${soft[0].page} rendered in software: ${soft[0].renderer}`);
  for (const s of servers) s.close();
} catch (e) {
  console.error(e.message ?? e); failed = true;
}
clearTimeout(hardStop);
// shots-run closes Chrome itself; anything still running here (a crash, a hung close) is killed now
await killAll(null, failed ? 1 : 0);
