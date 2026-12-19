// Things worth finding on a walk: a few real places with a sourced line of their own, and for some a small moment
// (a bell, a hawk overhead). Met in walk mode only; a plaque fades in while you stand there. Found things are kept
// on this device in a field notebook (localStorage, no account) with one hint for what is still out there.
// Loaded after the campus (app.js). Nothing runs while you are far from every find: the check waits for the
// camera to move, and less often the farther the nearest find is. Data and sources: viewer/finds.json.
import { parseFinds, findAt, nearestDistance, readFound, writeFound, nextHint, bellPartials, hawkPose } from './finds-math.js';

const KEY = 'campus-finds';
const FAST_WALK = 8; // m/s, faster than a run: a find this far away cannot be reached sooner

export async function createFinds(app) {
  let finds = [];
  try { finds = parseFinds(await (await fetch('./viewer/finds.json')).json()); } catch { return null; }
  if (!finds.length) return null;
  const { THREE } = app;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const found = readFound((() => { try { return localStorage.getItem(KEY); } catch { return null; } })());
  let here = null, nextAt = 0, hawk = null;

  // ---- the plaque: a quiet card while you stand at a find ----
  const plaque = el('aside', { id: 'finds-plaque', className: 'finds-plaque', hidden: true, 'aria-live': 'polite' });
  const pTitle = el('h2'), pText = el('p'), pSource = el('a', { className: 'finds-source', target: '_blank', rel: 'noopener' });
  pSource.textContent = 'Source';
  plaque.append(pTitle, pText, pSource);
  document.body.append(plaque);

  function show(f) {
    pTitle.textContent = f.title; pText.textContent = f.text; pSource.href = f.sources[0];
    plaque.hidden = false;
    requestAnimationFrame(() => plaque.classList.add('shown'));
  }
  function hide() {
    plaque.classList.remove('shown');
    if (calm) plaque.hidden = true;
    else setTimeout(() => { if (!here) plaque.hidden = true; }, 600);
  }

  // ---- the notebook ----
  // an icon beside the sound button, shown from the first find on: the notebook appears once there is something in it
  const btn = el('button', { type: 'button', id: 'finds', className: 'icon', hidden: !found.size, 'aria-label': 'Field notebook', title: 'Field notebook: what you found on your walks' });
  btn.innerHTML = '<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><path d="M5 3h9.5A1.5 1.5 0 0 1 16 4.5v11a1.5 1.5 0 0 1-1.5 1.5H5z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M5 3v14M8.5 7h4.5M8.5 10h4.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
  document.getElementById('sound')?.after(btn);
  const dlg = el('dialog', { id: 'finds-notebook', className: 'finds-notebook', 'aria-labelledby': 'finds-title' });
  dlg.innerHTML = '<h2 id="finds-title">Field notebook</h2><p class="finds-intro"></p><ol class="finds-list"></ol>'
    + '<p class="finds-hint"></p><form method="dialog"><button type="submit">Close</button></form>';
  document.body.append(dlg);
  btn.addEventListener('click', () => { if (dlg.open) dlg.close(); else { fill(); dlg.showModal(); } });
  // keys typed in the notebook stay in it: the viewer's shortcuts (ui.js) must not change the view behind it
  dlg.addEventListener('keydown', e => e.stopPropagation());

  function fill() {
    const list = dlg.querySelector('.finds-list'), mine = finds.filter(f => found.has(f.id));
    dlg.querySelector('.finds-intro').textContent = mine.length
      ? 'Places that had something to tell you. Kept on this device only.'
      : 'Nothing yet. Walk the campus: a few places have something to tell you. What you find is kept on this device only.';
    list.replaceChildren(...mine.map(f => {
      const li = el('li'), h = el('h3'), p = el('p'), a = el('a', { href: f.sources[0], target: '_blank', rel: 'noopener' });
      h.textContent = f.title; p.textContent = f.text; a.textContent = 'Source';
      li.append(h, p, a); return li;
    }));
    const p = app.camera.position, hint = nextHint(finds, found, p.x, p.z);
    const hintEl = dlg.querySelector('.finds-hint');
    hintEl.hidden = !hint; hintEl.textContent = hint ? `Still out there: ${hint}` : '';
  }

  // ---- meeting a find ----
  function check() {
    if (app.state.mode !== 'walk' || !app.player.placed || app.player.busy) { if (here) leave(); return; }
    const now = performance.now();
    if (now < nextAt && !here) return;
    const p = app.player.focus, f = findAt(finds, p.x, p.z, here);
    // look again when a fast walker could first reach the nearest find
    nextAt = now + Math.min(5000, 1000 * nearestDistance(finds, p.x, p.z) / FAST_WALK);
    if (f === here) return;
    if (here) leave();
    if (f) enter(f);
  }
  function enter(f) {
    here = f;
    if (!found.has(f.id)) { found.add(f.id); btn.hidden = false; try { localStorage.setItem(KEY, writeFound(finds, found)); } catch { /* private mode */ } }
    show(f);
    if (f.moment === 'bell') bell();
    if (f.moment === 'hawk') startHawk(f);
  }
  function leave() {
    here = null; hide();
    stopHawk();
  }
  app.on('camera', check);
  app.on('mode', check);
  app.on('cinema', ({ running }) => { if (running && here) leave(); });
  check(); // a walk that began while this module loaded (a shared walk link) may already stand at a find

  // ---- sounds, only while the ambient sound plays; through its master gain, so its fades and pauses apply ----
  function audio() {
    const s = app.sound;
    return s?.state === 'playing' && s.context && s.output ? { ctx: s.context, out: s.output } : null;
  }
  function strike(ctx, out, at, prime, level) {
    for (const p of bellPartials(prime)) {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = p.f;
      g.gain.setValueAtTime(0, at);
      g.gain.linearRampToValueAtTime(p.gain * level, at + 0.004);
      g.gain.setTargetAtTime(0, at + 0.004, p.decay / 4);
      o.connect(g).connect(out); o.start(at); o.stop(at + p.decay * 1.5);
    }
  }
  /** The tower's bell, our own synthesis: one soft strike as you arrive. */
  function bell() {
    const a = audio(); if (a) strike(a.ctx, a.out, a.ctx.currentTime + 0.3, 220, 0.12);
  }

  // ---- the hawk: a dark shape circling high over the find, for a minute; not with reduced motion or on a phone ----
  function startHawk(f) {
    if (calm || app.world.profile === 'lite') return;
    const y = app.world.groundAt(f.x, f.z, null, { builtOnly: true }) ?? app.camera.position.y;
    const shape = new THREE.Shape([[0, 0.25], [0.35, 0.05], [1.2, 0.12], [0.35, -0.12], [0.1, -0.45], [-0.1, -0.45], [-0.35, -0.12], [-1.2, 0.12], [-0.35, 0.05]].map(([u, v]) => new THREE.Vector2(u, v)));
    const geo = new THREE.ShapeGeometry(shape); geo.rotateX(-Math.PI / 2);
    const mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0x2a2420, side: THREE.DoubleSide }));
    mesh.scale.setScalar(0.6); // a red-tail's wings span about 1.2 m
    app.scene.add(mesh);
    // start on the far side of the place from the walker, where someone looking at it will see the bird
    const w = app.player.focus, phase = Math.atan2(f.z - w.z, f.x - w.x);
    const t0 = performance.now(), ends = t0 + 60000;
    const off = app.on('frame', ({ time }) => {
      if (time > ends) { stopHawk(); return; }
      const h = hawkPose((time - t0) / 1000, { phase });
      mesh.position.set(f.x + h.x, y + h.y, f.z + h.z);
      mesh.rotation.set(0, h.yaw, 0); mesh.rotateZ(h.bank);
      app.invalidate();
    });
    hawk = { mesh, off };
  }
  function stopHawk() {
    if (!hawk) return;
    hawk.off(); app.scene.remove(hawk.mesh); hawk.mesh.geometry.dispose(); hawk.mesh.material.dispose();
    hawk = null; app.invalidate();
  }

  return {
    get finds() { return finds; }, get found() { return new Set(found); }, get here() { return here?.id ?? null; },
  };
}

function el(tag, props = {}) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (k in e && !k.includes('-')) e[k] = v; else e.setAttribute(k, v);
  return e;
}
