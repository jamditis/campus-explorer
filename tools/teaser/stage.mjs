// The browser side of the capture: opens the viewer once (headless Chromium, software WebGL) and gives back pictures of
// film states. capture.mjs films with it; a small server round it is handy for trying cameras.
import { open, serve, waitFor } from '../viewer-test/lib.mjs';
import { installStage, thicken } from './page.mjs';
import { cameraAt, inPixels, toViewer } from './path.mjs';

/**
 * `url`: a site that is served already, or `site`: a folder to serve. `profile`: 'full' (every tile in memory, 8 GB) or
 * 'lite' (the tiles near the view, 4 GB). `over`: drawn this many times larger, then taken down. `scale`: the picture against
 * the cut's full size; `fall` and a shot's `dots` hold for the full size. `fall`: how many times wider drops and flakes are drawn.
 * `wire`: the thickness of the railway's overhead wires in metres; thinner than in the model where a long lens piles them up.
 */
export async function openStage({ url = null, site = null, width, height, profile = 'full', quality = 'high', samples = 4, jpeg = 0, over = 1, scale = 1, fall = 1, wire = 0.024, log = () => {} }) {
  const server = url ? null : await serve(site), t0 = Date.now(), at = new URL(url ?? server.url);
  at.search = new URLSearchParams({ quality, lite: profile === 'lite' ? '1' : '0', all: '1', idle: '0', live: '0', season: '1' }); // all: on the full profile every tile, wherever a shot goes
  const { browser, page, problems } = await open(at.href, { width: Math.round(width * over), height: Math.round(height * over), minutes: 40, init: () => {
    try { localStorage.clear(); } catch { /* none */ }
    let s = 7; Math.random = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; // the same grass blades in every run
  } });
  const close = async () => { await browser.close().catch(() => {}); server?.close(); };
  try { // a page that dies while it loads must not leave its browser behind
    await waitFor(page, 'ready');
    await page.evaluate(installStage);
    // the film's rain and snow are as thick on the light profile as on the full one (viewer/precip.js reads these once)
    await page.evaluate(async () => { const m = await import(new URL('viewer/weather-math.js', document.baseURI).href); for (const p of [m.RAIN, m.CURTAIN, m.SNOW, m.FLURRY, m.SPLASH]) p.lite = p.n; });
    await thicken(page, inPixels(fall, scale * over));
    await page.evaluate(o => Object.assign(window.__film, o), { samples, jpeg, wire, size: over === 1 ? null : [width, height] });
    await waitFor(page, 'loaded');
    await page.addStyleTag({ content: 'body > *:not(canvas):not(:has(canvas)){visibility:hidden!important}' });
    // the detail levels of the squares, the town's trees and the trains come after the campus
    await page.evaluate(() => window.__film.until(() => window.__campus.app.treesIn() && window.__campus.app.trains !== undefined, 180000));
    const levels = () => page.evaluate(() => { const { in: n, loading } = window.__campus.app.world.levels; return { n, loading }; });
    for (let same = 0; same < 6;) { same = (await levels()).loading ? 0 : same + 1; await page.waitForTimeout(1000); }
    log(`viewer loaded in ${((Date.now() - t0) / 1000).toFixed(0)} s, ${(await levels()).n} files of the detail levels, ${profile} profile`);
  } catch (e) { await close(); throw e; }
  return {
    page, problems,
    stage: (shot, state) => page.evaluate(([a, b]) => window.__film.stage(a, b), [{ ...shot, dots: inPixels(shot.dots ?? 1, scale * over) }, state]),
    frame: async (state, more = []) => {
      const data = await page.evaluate(([s, m]) => window.__film.frame(s, m), [state, more]);
      return { data: Buffer.from(data, 'base64'), ...await page.evaluate(() => ({ ms: window.__film.ms, late: window.__film.late.splice(0) })) };
    },
    /** The university's crest as the site has it (viewer/crest.svg), as a PNG of `px` pixels; null when the site has none. */
    crest: async (px = 1024) => {
      const data = await page.evaluate(async size => {
        const r = await fetch('./viewer/crest.svg'); if (!r.ok) return null;
        const im = new Image(), to = document.createElement('canvas'); im.src = URL.createObjectURL(await r.blob()); await im.decode();
        to.width = to.height = size; to.getContext('2d').drawImage(im, 0, 0, size, size); return to.toDataURL('image/png');
      }, px);
      return data && Buffer.from(data.slice(data.indexOf(',') + 1), 'base64');
    },
    /** Why a shot's camera path is no good (a surface within 0.6 m, a tree within 3 m), or null: the check of the viewer's own film. */
    check: async (shot, n = 6) => {
      await page.evaluate(() => window.__film.until(() => window.__campus.tools.cinema, 60000));
      const keys = Array.from({ length: n + 1 }, (_, i) => cameraAt(shot, i / n)), pos = keys.map(k => toViewer(k.pos)), look = keys.map(k => toViewer(k.look));
      return page.evaluate(async s => {
        const { app } = window.__campus;
        for (const [x, , z] of s.pos) { app.world.prioritize(x, z); await window.__film.until(() => app.world.isLoaded(x, z), 30000); }
        return window.__campus.tools.cinema.check(s);
      }, { kind: 'keys', id: shot.name, pos, look, ends: [1, 1], fov: shot.fov ?? 40, near: shot.near ?? 0.3, seconds: shot.duration, ahead: shot.ahead ?? 5 });
    },
    close,
  };
}
