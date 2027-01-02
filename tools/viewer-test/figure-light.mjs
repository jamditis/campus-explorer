// Each of the three figures in a room at night, in both places: its back against the floor beside it, as the picture shows them. A figure that has the night of
// the street in a lit room is nearly black there. It draws, so it takes seconds on a graphics card and a minute or two in software. Not yet in smoke.mjs.
//   node tools/viewer-test/figure-light.mjs [--url URL]
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';
import { open, serve, viewTools } from './lib.mjs';

const LEAST = 0.05; // of the floor's light. Measured in the corridor: the hawk 0.002 with the night on it and 0.103 with the room's light, the hawkette 0.042 and 1.027. Screech reads 0.93 and 1.08: the points may pass over them, not yet looked at
/** Where the walker stands (viewer metres, the height of the floor) and which way they look: a corridor of the College of Communication and Media, the park house. */
const ROOMS = [
  { name: 'the corridor of CCOM', hash: '#v=1&m=orbit&c=-120.0,260.0,140.0&t=-200.0,130.0,80.0&w=clear', at: [7, 141.8, 7.4], look: [0.97, 0.245] },
  { name: 'the park house', hash: '#v=1&p=bloomfield&m=orbit&c=480.0,70.4,6520.0&t=519.6,36.4,6486.8&w=clear', at: [519.6, 36.43, 6486.8], look: [0.95, -0.31] },
];

/** In the page, which has `viewTools`: the light (linear, 0 to 1) of the back of `who` and of the floor beside it. */
async function measure({ who, at: [x, y, z], look: [dx, dz] }) {
  const { app, camera, controls, THREE } = window.__campus, v = window.__view, p = new THREE.Vector3(x, y, z);
  await v.until(() => app.state.ready && !app.travelling && !app.covered);
  app.setTime(new Date('2026-09-22T22:00:00-04:00'));
  if (app.state.mode !== 'walk') {
    camera.position.set(x, y + 1.65, z); controls.target.set(x + 10 * dx, y + 1.4, z + 10 * dz); camera.lookAt(controls.target);
    await app.setMode('walk', { at: p }); app.setView('third');
  }
  await app.wear(who); await v.settle(500);
  const gl = app.renderer.getContext(), wide = gl.drawingBufferWidth, high = gl.drawingBufferHeight, side = new THREE.Vector3(-dz, 0, dx), px = new Uint8Array(4 * wide * high);
  await new Promise(done => { const off = app.on('drawn', () => { off(); gl.readPixels(0, 0, wide, high, gl.RGBA, gl.UNSIGNED_BYTE, px); done(); }); app.invalidate(); });
  const body = app.player.position, lin = c => (c /= 255) <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  const light = points => { // the mean of them
    let sum = 0;
    for (const [aside, up] of points) {
      const s = body.clone().addScaledVector(side, aside).add(new THREE.Vector3(0, up, 0)).project(camera), i = 4 * (Math.floor((s.y + 1) / 2 * high) * wide + Math.floor((s.x + 1) / 2 * wide));
      sum += 0.2126 * lin(px[i]) + 0.7152 * lin(px[i + 1]) + 0.0722 * lin(px[i + 2]);
    }
    return sum / points.length;
  };
  const back = [], floor = []; for (let a = -0.1; a <= 0.1; a += 0.02) { for (let u = 0.7; u <= 1.3; u += 0.02) back.push([a, u]); for (const s of [-1, 1]) floor.push([s * 0.6 + a, 0]); }
  return { back: light(back), floor: light(floor), stands: Math.hypot(body.x - x, body.z - z) < 1 && Math.abs(body.y - y) < 0.3 };
}

export async function figureLight(base) {
  const dark = [];
  for (const room of ROOMS) {
    const { browser, page, problems } = await open(`${base}?lite=0&quality=low${room.hash}`, { width: 800, height: 500, minutes: 10 });
    try {
      await page.waitForFunction(() => window.__campus?.app?.state.ready, null, { polling: 500 }); await page.evaluate(viewTools);
      for (const who of ['hawk', 'hawkette', 'screech']) {
        const { back, floor, stands } = await page.evaluate(measure, { who, ...room }); assert.ok(stands, `${who} does not stand in ${room.name}`);
        const line = `${who} in ${room.name}: ${(back / floor).toFixed(3)} of the floor's light`; console.log(`     ${line} (${back.toFixed(4)}, ${floor.toFixed(4)})`); if (!(back >= LEAST * floor)) dark.push(line);
      }
      assert.deepEqual(problems, [], 'the page reported problems');
    } finally { await browser.close(); }
  }
  assert.deepEqual(dark, [], 'a figure does not have the light of the room that it is in');
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const i = process.argv.indexOf('--url'), server = i < 0 ? await serve() : null;
  try { await figureLight(new URL('./', i < 0 ? server.url : process.argv[i + 1]).href); } finally { server?.close?.(); }
}
