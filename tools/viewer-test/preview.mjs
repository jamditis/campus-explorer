// A quick look at raw squares of a town while one works on them: the files of tools/town/build.py in the viewer's materials
// and light (preview-page.js), in software, without packing, site build, campus or trees. Final pictures come from shots.mjs.
//   node tools/viewer-test/preview.mjs POSES.json OUT_DIR RAW.glb [MORE.glb ...] [--size 960x720]
// A pose is one of shots.mjs with absolute heights, and optionally `fov` and `photo` (the path of a reference photograph,
// or a list): then the picture has the photographs left of the view. Writes OUT_DIR/<name>.jpg.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { launch, ROOT, serve } from './lib.mjs';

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

// the lock of shots.mjs: one browser on the machine. The kernel drops it when this run ends, however it ends
const dir = process.env.SHOTS_LOCK || '/tmp/campus-shots', asked = performance.now(), mask = process.umask(0);
try { mkdirSync(dir, { mode: 0o777 }); } catch (e) { if (e.code !== 'EEXIST') throw e; } finally { process.umask(mask); }
console.log('waiting for the browser lock');
const holder = spawn('flock', ['-x', dir, 'sh', '-c', 'echo locked; exec cat'], { stdio: ['pipe', 'pipe', 'inherit'] });
await new Promise((done, no) => { holder.stdout.once('data', done); holder.once('error', no); holder.once('exit', c => no(new Error(`flock exited ${c}`))); });

const began = performance.now(), secs = from => ((performance.now() - from) / 1000).toFixed(1), problems = [];
console.log(`waited ${((began - asked) / 1000).toFixed(1)} s for the browser lock`);
let browser;
try {
  browser = await launch();
  const page = await browser.newPage({ viewport: { width, height } }); page.setDefaultTimeout(180000);
  page.on('console', m => { if (m.type() === 'error') problems.push(m.text()); }); page.on('pageerror', e => problems.push(e.message));
  await page.route('**/given/*', r => r.fulfill({ body: files[+r.request().url().split('/').pop()], contentType: 'application/octet-stream' }));
  await page.goto(`${url}tools/viewer-test/preview.html`);
  await page.waitForFunction(() => window.preview); await page.evaluate(m => window.preview.load(m), models);
  console.log(`loaded in ${secs(began)} s`);
  for (const { pose, photos } of jobs) {
    const t = performance.now(), data = await page.evaluate(([p, f]) => window.preview.shoot(p, f), [pose, photos]);
    writeFileSync(join(out, `${pose.name}.jpg`), Buffer.from(data, 'base64')); console.log(`${pose.name}.jpg ${secs(t)} s`);
  }
} finally { await browser?.close(); holder.stdin.end(); close(); }
console.log(`${jobs.length} pictures, the lock held ${secs(began)} s`);
if (problems.length) { console.error(`problems:\n${[...new Set(problems)].join('\n')}`); process.exitCode = 1; }
