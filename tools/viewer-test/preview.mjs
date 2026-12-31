// A quick look at raw squares of a town while one works on them: the files of tools/town/build.py in the viewer's materials
// and light (preview-page.js), in software, with the street kit but without packing, site build, campus or trees. Final pictures come from shots.mjs.
//   node tools/viewer-test/preview.mjs POSES.json OUT_DIR RAW.glb [MORE.glb ...] [--size 960x720]
// A pose is one of shots.mjs with absolute heights, and optionally `fov` and `photo` (the path of a reference photograph,
// or a list): then the picture has the photographs left of the view. Writes OUT_DIR/<name>.jpg.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { homedir, loadavg, setPriority } from 'node:os';
import { join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { launch, ROOT, serve, still } from './lib.mjs';

const usage = m => { console.error(`${m}\nusage: node tools/viewer-test/preview.mjs POSES.json OUT_DIR RAW.glb [MORE.glb ...] [--size 960x720]`); process.exit(2); };
const { values, positionals: [poseFile, out, ...raws] } = parseArgs({ allowPositionals: true, options: { size: { type: 'string', default: '960x720' } } });
const [width, height] = values.size.split('x').map(Number);
if (!raws.length || !width || !height) usage('poses, an output folder and at least one raw file are needed');
const poses = JSON.parse(readFileSync(poseFile, 'utf8')), files = [], given = path => `/given/${files.push(readFileSync(resolve(path.replace(/^~(?=\/)/, homedir())))) - 1}`;
for (const p of poses) if (!/^[\w.-]+$/.test(p.name) || p.camera?.length !== 3 || p.target?.length !== 3) usage(`pose ${p.name}: a name of letters, digits, '.', '_' or '-', a camera and a target are needed`);
// everything is read before the lock, so a missing file costs nobody a turn
const models = raws.map(given), jobs = poses.map(({ photo, ...pose }) => ({ pose, photos: [photo ?? []].flat().map(given) }));
mkdirSync(out, { recursive: true });
const node = [join(ROOT, '../node_modules'), join(homedir(), 'loj-workers/bt-site/node/node_modules')].find(d => existsSync(join(d, 'playwright-core'))); // halo
if (node) process.env.PLAYWRIGHT_PATH ??= node; // else where lib.mjs looks
const { url, close } = await serve(ROOT); // 127.0.0.1, this repository only

// three previews at a time on the machine, beside the one browser of shots.mjs, and one when it is busy or short of memory. The
// kernel drops a slot when its holder ends, and Chrome ends when its pipe to this process closes, however this run ends
setPriority(10); // the browser inherits it
const dir = '/tmp/campus-preview', asked = performance.now(), mask = process.umask(0);
try { mkdirSync(dir, { mode: 0o777 }); } catch (e) { if (e.code !== 'EEXIST') throw e; } finally { process.umask(mask); }
const free = () => +/MemAvailable:\s+(\d+)/.exec(readFileSync('/proc/meminfo', 'utf8'))[1] / 2 ** 20;
const take = slot => new Promise((done, no) => {
  const held = spawn('flock', ['-n', '-x', join(dir, `${slot}`), 'sh', '-c', 'echo locked; exec cat'], { stdio: ['pipe', 'pipe', 'inherit'] });
  held.stdout.once('data', () => done(held)); held.once('error', no); held.once('exit', () => done(null));
});
let holder = null;
while (!holder) {
  for (const slot of loadavg()[0] > 40 || free() < 24 ? [1] : [1, 2, 3]) if ((holder = await take(slot))) break;
  if (!holder) await new Promise(done => setTimeout(done, 500));
}

const began = performance.now(), secs = from => ((performance.now() - from) / 1000).toFixed(1), problems = [];
console.log(`waited ${((began - asked) / 1000).toFixed(1)} s for a slot`);
let browser;
const limit = setTimeout(() => { console.error('stopped after 4 minutes'); process.kill(process.pid, 'SIGTERM'); }, 240000); // a page that hangs keeps no slot
try {
  browser = await launch();
  const page = await browser.newPage({ viewport: { width, height } }); page.setDefaultTimeout(180000);
  page.on('console', m => { if (m.type() === 'error') problems.push(m.text()); }); page.on('pageerror', e => problems.push(e.message)); page.on('response', r => { if (r.status() >= 400) problems.push(`HTTP ${r.status()}: ${r.url()}`); });
  await page.route('**/given/*', r => r.fulfill({ body: files[+r.request().url().split('/').pop()], contentType: 'application/octet-stream' }));
  await page.goto(still(`${url}tools/viewer-test/preview.html`));
  await page.waitForFunction(() => window.preview, null, { timeout: 30000 }).catch(() => { throw new Error(`the page did not start: ${problems.join('; ')}`); }); await page.evaluate(m => window.preview.load(m), models);
  console.log(`loaded in ${secs(began)} s`);
  for (const { pose, photos } of jobs) {
    const t = performance.now(), data = await page.evaluate(([p, f]) => window.preview.shoot(p, f), [pose, photos]);
    writeFileSync(join(out, `${pose.name}.jpg`), Buffer.from(data, 'base64')); console.log(`${pose.name}.jpg ${secs(t)} s`);
  }
} finally { clearTimeout(limit); await browser?.close(); holder.stdin.end(); close(); }
console.log(`${jobs.length} pictures, the slot held ${secs(began)} s`);
if (problems.length) { console.error(`problems:\n${[...new Set(problems)].join('\n')}`); process.exitCode = 1; }
