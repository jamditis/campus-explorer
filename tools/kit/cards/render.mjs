// The picture of a card from a small scene, in the viewer's own light, materials and trees.
//   node tools/kit/cards/render.mjs SCENE.glb OUT.png      (the site built with tools/web-export/site.sh)
// The scene's extras hold `trees`: [kind, x, y, foot, height]. z is up in it, the picture is 1500 x 1000. Then: cwebp, and the
// file's sha256 in viewer/cards.json.
import { spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync } from 'node:fs';
import { open, ROOT, serve, waitFor } from '../../viewer-test/lib.mjs';

const VIEW = { eye: [-8, -17, 2.1], at: [0.9, 15, 3.5], fov: 30, time: '2026-10-20T16:35:00-04:00', exposure: 1.65 };
const UP = 120; // metres: the scene stands above the ground map, whose shade would fall on its grass

// run again under the locks of shots.mjs (the working tree, whose site this serves, then the one browser) and a time limit, as viewer-test/offline.mjs does
const LOCK = process.env.SHOTS_LOCK || '/tmp/campus-shots';
if (!process.env.CARD_RENDER_LOCKED) {
  const mask = process.umask(0);
  try { mkdirSync(LOCK, { mode: 0o777 }); } catch (e) { if (e.code !== 'EEXIST') throw e; } finally { process.umask(mask); }
  const r = spawnSync('flock', ['-x', ROOT, 'flock', '-x', LOCK, 'timeout', '-k', '30', '20m', process.execPath, ...process.argv.slice(1)], { stdio: 'inherit', env: { ...process.env, CARD_RENDER_LOCKED: '1' } });
  process.exit(r.status ?? 1);
}

const [glb, out] = process.argv.slice(2), site = await serve(), { browser, page, problems } = await open(`${site.url}?tiles=1&quality=high&lite=0`, { width: 1500, height: 1000 });
await waitFor(page, 'loaded');
await page.evaluate(async ({ glb, UP, VIEW }) => {
  const { app, THREE, goto, trees } = window.__campus, { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js'), { treeRecord, treeRows } = await import('./viewer/trees-math.js');
  const { scene: root } = await new GLTFLoader().parseAsync(Uint8Array.from(atob(glb), c => c.charCodeAt(0)).buffer, './');
  root.position.y = UP; root.updateMatrixWorld(true);
  root.userData.treeList = treeRows(root.userData.trees.map(([kind, x, y, z, h]) => {
    const r = h * 0.36, t = h * 0.22; return treeRecord(kind, { c: [x, z + UP + (h + t) / 2, -y], s: [r, (h - t) * 0.475, r], base: [x, z + UP, -y], h, rad: h / 2, trunkH: t });
  }));
  const named = app.scene.children.filter(o => o.name && !/^(night_sky|tree_impostors|shadow_casters)$/.test(o.name)); // the campus and what moves on it
  const hide = () => { for (const o of named) o.visible = false; };
  trees.prepare(root); app.look.decorate(root); app.scene.add(root); trees.visit([root]); app.look.visit([root]); hide(); app.on('frame', hide);
  app.setTime(new Date(VIEW.time)); app.renderer.toneMappingExposure *= VIEW.exposure; app.camera.fov = VIEW.fov; app.camera.updateProjectionMatrix();
  const to = ([x, y, z]) => [x, z + UP, -y]; goto(...to(VIEW.eye), ...to(VIEW.at)); app.look.invalidateShadows();
  app.renderer.domElement.id = 'shot';
}, { glb: readFileSync(glb).toString('base64'), UP, VIEW });
await page.addStyleTag({ content: 'body *{visibility:hidden!important}body #shot{visibility:visible!important}' });
// the trees near the eye have grown, and then 25 frames: the season's colours and the shadows are in
await page.evaluate(() => { let n = 0; return window.__within(60, () => { window.__campus.app.invalidate(); n = window.__campus.trees.stats.grown?.waiting === 0 ? n + 1 : 0; return n > 25; }); });
await page.screenshot({ path: out });
if (problems.length) console.error('problems:', problems);
await browser.close(); site.close(); process.exit(problems.length ? 1 : 0);
