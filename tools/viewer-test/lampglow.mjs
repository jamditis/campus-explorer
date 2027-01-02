// The glow of a lamp after dark, read from the pixels across it: it falls from the middle outward and ends at nothing without a step, on Medium and on High, in clear air and in fog.
//   node tools/viewer-test/lampglow.mjs [URL]      Without a URL it serves the site of this checkout. Exit code 1: a glow that rises outward or ends in an edge (a ball).
import { open, serve } from './lib.mjs';

const EDGE = 0.2, RISE = 2, STEP = 0.12; // the share of the middle's brightness that may be left at 0.85 of the radius; levels of 255 that a pixel may rise outward; the most that it falls from one fiftieth of the radius to the next, near the end
const served = process.argv[2] ? null : await serve(), url = process.argv[2] ?? served.url;
const { browser, page } = await open(new URL('?live=0&capture', url).href, { width: 1000, height: 1000 });
let bad = 0;
try {
  await page.waitForFunction(() => window.__campus?.ready, null, { polling: 500 });
  for (const quality of ['medium', 'high']) for (const weather of ['clear', 'fog']) {
    const line = await page.evaluate(async ({ quality, weather }) => {
      const { app, THREE } = window.__campus, { scene, camera, look, renderer } = app, frame = () => new Promise(r => requestAnimationFrame(r));
      app.setQuality(quality); app.setTime(new Date('2026-09-23T01:00:00Z')); app.weather.set(weather, { seconds: 0 }); app.invalidate(); for (let i = 0; i < 30; i++) await frame();
      const glow = scene.getObjectByName('lamp_glow'), g = glow.geometry, at = new THREE.Vector3(), size = g.attributes.glowSize;
      let i = 0; while (size.getX(i) < 2) i++; at.fromBufferAttribute(g.attributes.position, i);
      const was = [camera.position.clone(), camera.quaternion.clone()], hid = scene.children.filter(o => o !== glow && o.visible), back = scene.background, kept = g.drawRange.count;
      // the one glow before black, 40 m off: all of it stands in the picture
      for (const o of hid) o.visible = false; scene.background = new THREE.Color(0); g.setDrawRange(i, 1);
      camera.position.copy(at).add(new THREE.Vector3(40, 0, 0)); camera.lookAt(at); camera.updateMatrixWorld(); look.render();
      const gl = renderer.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(w * 4 * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, (h >> 1) - 2, w, 4, gl.RGBA, gl.UNSIGNED_BYTE, px);
      for (const o of hid) o.visible = true; scene.background = back; g.setDrawRange(0, kept); camera.position.copy(was[0]); camera.quaternion.copy(was[1]); app.invalidate();
      return Array.from({ length: w }, (_, x) => Math.max(...[0, 1, 2].map(c => px[(w + x) * 4 + c])));
    }, { quality, weather });
    const floor = Math.min(...line), peak = Math.max(...line) - floor, mid = line.indexOf(Math.max(...line)); let end = mid; for (let x = mid; x < line.length; x++) if (line[x] - floor > 1) end = x;
    const r = end - mid, at = q => (line[Math.round(mid + q * r)] - floor) / peak, out = line.slice(mid, end + 2), says = [];
    if (peak < 60 || r < 8) says.push('no glow to read');
    if (out.some((v, k) => k && v - out[k - 1] > RISE)) says.push('it rises outward');
    if (at(0.85) > EDGE) says.push(`${Math.round(100 * at(0.85))} % of the middle is left at 0.85 of the radius: a ball with an edge`);
    for (let q = 0.7; q < 1; q += 0.02) if (at(q) - at(q + 0.02) > STEP) { says.push(`a step at ${q.toFixed(2)} of the radius`); break; }
    console.log(`${quality}, ${weather}: radius ${r} px; share at 0, 0.25, 0.5, 0.75, 0.85 of it: ${[0, 0.25, 0.5, 0.75, 0.85].map(q => at(q).toFixed(2)).join(' ')}${says.length ? `  WRONG: ${says.join('; ')}` : '  good'}`); if (says.length) bad++;
  }
} finally { await browser.close(); served?.close?.(); }
process.exit(bad ? 1 : 0);
