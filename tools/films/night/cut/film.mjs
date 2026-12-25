// Films the frames of a job (made by film.py) from the viewer: colour and depth of each, one browser for one run.
// node film.mjs SITE JOB.json OUT   A frame is a function of its
// state alone: time, weather clock, sway, train, lamps' beat all come from the job, never from the wall clock.
import { readFileSync, writeFileSync, renameSync, existsSync } from 'node:fs';
import { open, waitFor } from '../../../viewer-test/lib.mjs';
import { enlarge, installStage, sameChance, thicken } from '../../../teaser/page.mjs';
const [, , site, jobFile, out] = process.argv, job = JSON.parse(readFileSync(jobFile, 'utf8')), t00 = Date.now(), el = () => ((Date.now() - t00) / 1000).toFixed(0) + ' s';
const { browser, page, problems } = await open(`${site}?quality=${job.quality ?? 'high'}&lite=1&idle=0&live=0&season=1`, { width: job.w, height: job.h, minutes: 10, init: sameChance });
const bye = async c => { await browser.close().catch(() => {}); process.exit(c); };
process.on('SIGTERM', () => bye(3));
try {
  await waitFor(page, 'ready'); await page.evaluate(installStage); await thicken(page, job.sizes.rain); await enlarge(page, job.sizes.dots); // the look was approved at 960 pixels
  await page.addStyleTag({ content: 'body > *:not(canvas):not(:has(canvas)){visibility:hidden!important}' });
  await page.evaluate(samples => {
    const c = window.__campus, { app, THREE, camera } = c, film = window.__film, r = app.renderer; film.samples = samples;
    const set = r.setRenderTarget.bind(r); let kept = null;
    r.setRenderTarget = (t, ...a) => { if (t?.depthTexture && t.texture.name.startsWith('EffectComposer')) kept = t; return set(t, ...a); };
    const mat = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { d: { value: null }, nf: { value: new THREE.Vector2() } },
      vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }',
      fragmentShader: `varying vec2 u; uniform sampler2D d; uniform vec2 nf; void main(){ float z = texture2D( d, u ).r; float m = nf.x * nf.y / ( nf.y - z * ( nf.y - nf.x ) );
        float v = clamp( ( log2( max( m, 0.25 ) ) + 2.0 ) / 18.0, 0.0, 1.0 ) * 65535.0; float hi = floor( v / 256.0 ); gl_FragColor = vec4( hi / 255.0, floor( v - hi * 256.0 ) / 255.0, 0.0, 1.0 ); }` });
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat); quad.frustumCulled = false; const sc = new THREE.Scene(); sc.add(quad); const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    let t = null, cv = null;
    film.depth = (w, h) => {
      if (!kept?.depthTexture) return null;
      if (!t || t.width !== w || t.height !== h) { t?.dispose(); t = new THREE.WebGLRenderTarget(w, h); cv = document.createElement('canvas'); cv.width = w; cv.height = h; }
      mat.uniforms.d.value = kept.depthTexture; mat.uniforms.nf.value.set(camera.near, camera.far);
      const tm = r.toneMapping; r.toneMapping = THREE.NoToneMapping; set(t); r.render(sc, cam); const px = new Uint8Array(w * h * 4); r.readRenderTargetPixels(t, 0, 0, w, h, px); set(null); r.toneMapping = tm;
      const g = cv.getContext('2d'), im = g.createImageData(w, h); for (let y = 0; y < h; y++) im.data.set(px.subarray((h - 1 - y) * w * 4, (h - y) * w * 4), y * w * 4);
      g.putImageData(im, 0, 0); return cv.toDataURL('image/png').split(',')[1];
    };
  }, job.samples ?? 4);
  // the tiles, the town's trees, the trains and the detail levels of the squares are in before the first picture (as in tools/teaser/stage.mjs)
  await waitFor(page, 'loaded'); await page.evaluate(() => window.__film.until(() => window.__campus.app.treesIn() && window.__campus.app.trains !== undefined, 180000));
  for (let same = 0; same < 3;) { same = await page.evaluate(() => window.__campus.app.world.levels.loading) ? 0 : same + 1; await page.waitForTimeout(700); }
  console.log('ready', el());
  const V = ([e, n, u]) => [e, u, 0 - n], xz = ([e, n]) => [e, 0 - n];
  let shots = 0;
  for (const s of job.shots) {
    const todo = s.frames.filter(q => !existsSync(`${out}/${q.id}.png`)); if (!todo.length) continue;
    if (shots++ && existsSync(job.stop)) { console.log('the browser goes back between shots'); await bye(9); } // someone else waits for the lock, or this browser has grown
    const state = q => ({ pos: V(q.pos), look: V(q.look), fov: q.fov, near: s.near, time: Date.parse(s.time), clock: q.clock, sway: q.sway, train: q.train ?? null, flash: null, beat: q.beat ?? 1, quiet: job.quiet ?? 60 });
    const sg = { name: s.name, weather: s.weather, shadow: { focus: V(s.shadow.at), half: s.shadow.half }, shadowLive: false, shadowPx: s.shadow.px ?? 1024, spots: s.spots.map(xz), hold: V(s.hold), grass: null, lapse: null };
    const t0 = Date.now(); await page.evaluate(([sg, st]) => window.__film.stage(sg, st), [sg, state(todo[0])]); console.log(`${s.name} staged ${((Date.now() - t0) / 1000).toFixed(1)} s, ${todo.length} frames`);
    const t1 = Date.now(); let n = 0, draw = 0;
    for (const q of todo) {
      const r = await page.evaluate(async ([st, w, h]) => { const F = window.__film; const png = await F.frame(st); return { png, ms: F.ms, depth: F.depth(w, h), late: F.late.splice(0) }; }, [state(q), job.w, job.h]);
      writeFileSync(`${out}/${q.id}.d.png`, Buffer.from(r.depth, 'base64')); writeFileSync(`${out}/${q.id}.part`, Buffer.from(r.png, 'base64')); renameSync(`${out}/${q.id}.part`, `${out}/${q.id}.png`);
      n++; draw += r.ms; if (r.late.length) console.log(`${q.id}: late ${r.late.join('; ')}`);
      if (n % 16 === 0 || n === todo.length) console.log(`${q.id}: ${n} of ${todo.length}, ${((Date.now() - t1) / 1000 / n).toFixed(2)} s a frame (draw ${(draw / 1000 / n).toFixed(2)})`);
    }
  }
  if (problems.length) console.log('page: ' + [...new Set(problems)].slice(0, 4).join(' | '));
  console.log('done', el()); await bye(0);
} catch (e) { console.log('FAILED ' + e.message.split('\n')[0], el()); await bye(1); }
