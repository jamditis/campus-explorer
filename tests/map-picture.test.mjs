// The small map's pictures (viewer/map-picture.js) with a stand-in for the renderer: what is asked of it, and that nothing waits.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';
import { readFileSync } from 'node:fs';
register('./three-hook.mjs', import.meta.url);
const THREE = await import('three');
const { createMapPicture } = await import('../viewer/map-picture.js');

const PX = 4;
/** A renderer that notes its calls. `read(buffer)` stands for the graphics card: the read ends when the test lets it. */
function stage({ high = false } = {}) {
  const log = [], waits = []; let target = null;
  const clear = { c: new THREE.Color(0x123456), a: 0.5 };
  const gl = { PIXEL_PACK_BUFFER: 1, bindBuffer: (_, b) => log.push(['unbind', b]), isContextLost: () => false };
  const renderer = {
    getContext: () => gl, getRenderTarget: () => target, setRenderTarget(t) { target = t; },
    getClearColor: c => c.copy(clear.c), getClearAlpha: () => clear.a, setClearColor(c, a = 1) { clear.c.set(c); clear.a = a; },
    render(scene) { log.push(['quad', target, scene.material.uniforms.shot.value]); },
    readRenderTargetPixelsAsync: (t, x, y, w, h, out) => { log.push(['read', t, w, h]); return new Promise((ok, fail) => waits.push({ ok: fill => { fill(out); ok(out); }, fail })); },
  };
  const app = { renderer, scene: { background: 'sky' }, look: { drawTarget: high ? {} : null },
    renderPlain(cam, t) { log.push(['draw', t, app.scene.background, clear.c.clone(), clear.a]); if (cam === 'lost') throw new Error('lost'); } };
  return { app, log, waits, clear, target: () => target };
}

test('a map picture is drawn by the programs of the view, and nothing waits for its pixels', async () => {
  const s = stage(), map = createMapPicture(s.app, PX, [233, 236, 239]); let done = false;
  const shot = map.take('cam').then(p => { done = true; return p; });
  const [name, t, background, paper, alpha] = s.log[0]; assert.equal(name, 'draw');
  // the tone and the encoding of the canvas: another would make three check every material's program, and link new ones
  assert.equal(t.isXRRenderTarget, true); assert.equal(t.texture.colorSpace, THREE.SRGBColorSpace);
  assert.equal(t.texture.internalFormat, 'RGBA8', 'the shader encodes, not the texture'); assert.equal(t.texture.type, THREE.UnsignedByteType); assert.equal(t.samples, 0);
  assert.equal(background, null); assert.equal(alpha, 1);
  const c = paper.getRGB({ r: 0, g: 0, b: 0 }, THREE.SRGBColorSpace); assert.deepEqual([c.r, c.g, c.b].map(x => Math.round(x * 255)), [233, 236, 239], 'empty ground is paper');
  // all is as it was as soon as the picture is asked for, and a plain read of others is not caught by the buffer of this one
  assert.equal(s.app.scene.background, 'sky'); assert.equal(s.clear.c.getHex(), 0x123456); assert.equal(s.clear.a, 0.5); assert.equal(s.target(), null);
  assert.deepEqual(s.log.map(l => l[0]), ['draw', 'read', 'unbind']); assert.equal(s.log[2][1], null);
  await new Promise(r => setTimeout(r, 5)); assert.equal(done, false);
  s.waits[0].ok(out => { for (let i = 0; i < PX * PX; i++) out.set([i, 1, 2, 7], 4 * i); });
  const p = await shot; assert.equal(p.length, PX * PX * 4);
  assert.deepEqual([...p.slice(0, 4)], [12, 1, 2, 255], 'north, the last row the card gives, comes first, and solid'); assert.equal(p[4 * 15], 3);
  map.take('cam'); assert.equal(s.log[3][1], t, 'the same target again'); map.dispose();
});

test('on High, where the view keeps its light unencoded, the picture gets the tone in one more pass', () => {
  const s = stage({ high: true }), map = createMapPicture(s.app, PX, [233, 236, 239]); map.take('cam');
  const [draw, quad, read] = s.log; assert.equal(draw[0], 'draw'); assert.equal(quad[0], 'quad'); assert.equal(read[0], 'read');
  assert.equal(draw[1].isXRRenderTarget, undefined); assert.equal(draw[1].texture.type, THREE.HalfFloatType); assert.equal(draw[4], 0, 'nothing drawn is nothing, not black');
  assert.equal(quad[2], draw[1].texture); assert.equal(read[1], quad[1]); assert.equal(quad[1].isXRRenderTarget, true);
});

test('a graphics card that is lost gives the scene back and says so, and is not asked again while it is away', async () => {
  const s = stage(), map = createMapPicture(s.app, PX, [233, 236, 239]);
  await assert.rejects(map.take('lost')); assert.equal(s.app.scene.background, 'sky'); assert.equal(s.target(), null);
  const shot = map.take('cam'); s.waits[0].fail(); await assert.rejects(shot);
  assert.equal(map.ready, true); s.app.renderer.getContext().isContextLost = () => true; assert.equal(map.ready, false);
  assert.match(readFileSync(new URL('../viewer/hud.js', import.meta.url), 'utf8'), /\|\| !picture\.ready\) return schedule\(/); // or the console gets a line a second
});

test('the map keeps the fog of the scene, with no strength', () => {
  const look = readFileSync(new URL('../look.js', import.meta.url), 'utf8'), from = look.indexOf('function renderPlain('), body = look.slice(from, look.indexOf('\n  }\n', from));
  assert.doesNotMatch(body, /scene\.fog = null/, 'a scene without fog is another program for every material');
  assert.match(body, /FOG\.density = [\w.= ]*0;/); assert.doesNotMatch(body, /\bcull\(/, 'what is culled is given back as it was, so the shadows stand');
});
