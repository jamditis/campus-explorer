// Film a cut of the trailer frame by frame from the viewer in headless Chromium (software WebGL).
//   node tools/teaser/capture.mjs OUT --cut wide|tall [--url URL | --site DIR] [--profile full|lite] [--quality high]
//        [--scale 0.333] [--step N] [--only shot,shot] [--from FRAME] [--to FRAME] [--part 1/2] [--jpeg 0.97]
//        [--over 1.5] [--fall K] [--dots K] [--glow K] [--fresh N] [--again] [--need MB] [--spare MB]
//   node tools/teaser/capture.mjs OUT --cut wide|tall [--url URL | --site DIR] --check
// Writes OUT/<cut>/NNNNN.png (raw, no grade), the plan finish.py reads (OUT/<cut>.json) and the crest of the end title
// (OUT/crest.png). --jpeg writes .jpg, a third of the disk space; --over draws larger and takes the picture down, for
// smoother edges. Nothing is written inside the repository. --check films and writes nothing: it tests every camera path
// against the walls and trees.
//
// A frame is a function of its number alone, so frames already on disk are skipped: a run that stopped carries on, and
// two runs (--part 1/2 and 2/2) share the work. When a shot, the site's models or the size has changed since, old frames
// are never mixed with new ones: the run stops and says so, and --again films those shots anew.
//
// Memory: a browser opens only when --need MB are free, and closes and waits when less than --spare are left, because on
// a machine without swap the system would kill one, and not always this one.
import { createHash } from 'node:crypto';
import { appendFileSync, existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { openStage } from './stage.mjs';
import { filmFrame, framesToFilm, madeOf, stateOf, timeline } from './path.mjs';
import { storyboard } from './storyboard.mjs';

const repo = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), argv = process.argv.slice(2), out = resolve(argv[0] ?? '');
if (!argv[0] || argv[0].startsWith('--')) { console.error('usage: capture.mjs OUT --cut wide|tall [options], see the top of this file'); process.exit(2); }
if (out === repo || out.startsWith(`${repo}/`)) { console.error('write the frames outside the repository'); process.exit(2); }
const opt = (name, d) => { const i = argv.indexOf(`--${name}`); return i > 0 ? argv[i + 1] : d; };
const cutName = opt('cut', 'wide'), plan = storyboard.cuts[cutName], scale = +opt('scale', 1), even = v => 2 * Math.round(v * scale / 2);
if (!plan) { console.error(`no cut "${cutName}": ${Object.keys(storyboard.cuts).join(', ')}`); process.exit(2); }
// --fall, --dots and --glow try other values than the plan's; they are part of a shot's stamp
const cut = { ...plan, fall: +opt('fall', plan.fall ?? 1), shots: plan.shots.map(s => ({ ...s, dots: +opt('dots', s.dots ?? 1), glow: +opt('glow', s.glow ?? 0) })) };
const width = even(cut.width), height = even(cut.height), { fps } = storyboard, step = +opt('step', 1), fresh = +opt('fresh', 400), jpeg = +opt('jpeg', 0);
const settings = { url: opt('url', null), site: resolve(opt('site', repo)), width, height, profile: opt('profile', 'full'), quality: opt('quality', 'high'), jpeg, over: +opt('over', 1), scale, fall: cut.fall };
const { starts, frames } = timeline(cut.shots, fps), endOf = i => starts[i + 1] ?? frames;

// ---- memory ----
const need = +opt('need', settings.profile === 'lite' ? 5500 : 9500), spare = +opt('spare', 1500);
const free = () => { try { return Math.round(+/MemAvailable:\s+(\d+)/.exec(readFileSync('/proc/meminfo', 'utf8'))[1] / 1024); } catch { return Infinity; } }; // MB; only Linux tells
async function open(log) {
  for (let i = 0; free() < need; i++) {
    if (i % 30 === 0) log(`waiting: ${free()} MB of memory free, a browser wants ${need}`);
    await new Promise(done => setTimeout(done, 10000));
  }
  return openStage({ ...settings, log });
}

if (argv.includes('--check')) {
  const stage = await open(console.log); let bad = 0;
  for (const s of cut.shots) { const why = await stage.check(s); console.log(`path of ${s.name}: ${why ?? 'clear'}`); if (why) bad++; }
  await stage.close(); process.exit(bad ? 1 : 0);
}

const dir = join(out, cutName); mkdirSync(dir, { recursive: true });
const log = s => { console.log(s); appendFileSync(join(out, 'capture.log'), `${new Date().toISOString()} ${cutName} ${s}\n`); };
const file = (f, type = jpeg ? 'jpg' : 'png') => join(dir, `${String(f).padStart(5, '0')}.${type}`), onDisk = f => ['png', 'jpg'].map(t => file(f, t)).filter(p => existsSync(p));

// ---- what each shot's frames are made from: old and new ones never mix ----
const manifest = 'models/main/manifest.json', models = settings.url ? await fetch(new URL(manifest, settings.url)).then(r => (r.ok ? r.text() : Promise.reject(new Error(`no ${manifest} at ${settings.url}`)))) : readFileSync(join(settings.site, manifest), 'utf8');
const stampFile = join(out, `${cutName}-shots.json`), before = existsSync(stampFile) ? JSON.parse(readFileSync(stampFile, 'utf8')) : {}, stamps = {}, old = [];
cut.shots.forEach((s, i) => {
  const made = [models, width, height, settings.over, settings.quality, settings.profile, ...madeOf(cut, i, fps)], there = [];
  for (let f = starts[i]; f < endOf(i); f++) there.push(...onDisk(f));
  stamps[s.name] = createHash('sha256').update(JSON.stringify(made)).digest('hex').slice(0, 16);
  if (there.length && before[s.name] !== stamps[s.name]) old.push([s.name, there]);
});
if (old.length && !argv.includes('--again')) {
  log(`stopped: these shots, the site's models or the size have changed since their frames were filmed: ${old.map(([n, there]) => `${n} (${there.length} frames)`).join(', ')}. --again removes those frames and films them anew; or use another folder`);
  process.exit(2);
}
for (const [n, there] of old) { for (const p of there) rmSync(p); log(`${n}: ${there.length} old frames removed`); }
writeFileSync(stampFile, JSON.stringify(stamps));

writeFileSync(join(out, `${cutName}.json`), JSON.stringify({
  fps, step, width, height, frames, full: [cut.width, cut.height], titles: cut.titles,
  shots: cut.shots.map((s, i) => ({ name: s.name, start: starts[i], end: endOf(i), grade: s.grade, grade2: s.grade2, turn: s.turn })),
}));

const todo = framesToFilm(cut.shots, fps, { step, only: opt('only') ? opt('only').split(',') : null, from: +opt('from', 0), to: +opt('to', frames), part: opt('part', '1/1').split('/').map(Number) }).filter(f => !onDisk(f).length);
log(`${todo.length} frames to film, ${width} x ${height}`);

let stage = null, staged = '', done = 0, failures = 0, spent = 0;
const crest = join(out, 'crest.png'), wantsCrest = () => cut.titles.some(t => t.crest) && !existsSync(crest);
async function takeCrest() {
  const data = await stage.crest();
  if (data) writeFileSync(crest, data); else log('the site has no viewer/crest.svg: give finish.py the crest with --crest');
}
for (let i = 0; i < todo.length;) {
  const f = todo[i], q = filmFrame(cut, f, fps);
  try {
    // a new tab now and then: a software renderer that runs for hours grows
    if (stage && done && done % fresh === 0) { await stage.close(); stage = null; }
    if (stage && free() < spare) { log(`frame ${f}: only ${free()} MB of memory left, the browser closes until there is more`); await stage.close(); stage = null; }
    if (!stage) { stage = await open(log); staged = ''; if (wantsCrest()) await takeCrest(); }
    const t0 = Date.now();
    if (staged !== q.name) { await stage.stage(q.stage, stateOf(cut.shots[q.shot], 0)); staged = q.name; log(`shot ${q.name} staged in ${((Date.now() - t0) / 1000).toFixed(0)} s`); }
    const t1 = Date.now(), r = await stage.frame(q.state, q.more);
    writeFileSync(`${file(f)}.part`, r.data); renameSync(`${file(f)}.part`, file(f)); // never half a picture
    spent += Date.now() - t1; done++; i++; failures = 0;
    if (r.late.length) log(`frame ${f}: drawn while still waiting for ${r.late.join('; ')}`);
    if (done % 10 === 0 || i === todo.length) log(`frame ${f} (${q.name}): ${i} of ${todo.length}, ${(spent / done / 1000).toFixed(1)} s a frame, ${(spent / done * (todo.length - i) / 60000).toFixed(0)} min left, ${free()} MB free`);
  } catch (e) {
    log(`frame ${f}: ${e.message.split('\n')[0]}`);
    await stage?.close(); stage = null;
    if (++failures > 3) { log('stopped after four failures in a row'); process.exit(1); }
  }
}
if (wantsCrest()) { stage ??= await open(log); await takeCrest(); }
if (stage?.problems.length) log(`the page said: ${[...new Set(stage.problems)].slice(0, 8).join(' | ')}`);
await stage?.close();
log('done');
