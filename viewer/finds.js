// Things worth finding on a walk: a few real places with a sourced line of their own, and for some a small moment
// made for the place (viewer/finds-moments.js). Met in walk mode only; a plaque fades in while you stand there. Found things are kept
// on this device in a field notebook (localStorage, no account) with one hint for what is still out there.
// Loaded after the campus (app.js). Nothing runs while you are far from every find: the check waits for the
// camera to move, and less often the farther the nearest find is. Data and sources: viewer/finds.json.
import { parseFinds, findAt, nearestDistance, readFound, writeFound, nextHint } from './finds-math.js';
import { createMoments } from './finds-moments.js';
import { createArt } from './finds-art.js';

const KEY = 'campus-finds';
const FAST_WALK = 8; // m/s, faster than a run: a find this far away cannot be reached sooner
const BRIEF_MS = 20000; // a phone's plaque shrinks to its title after this

export async function createFinds(app) {
  let finds = [];
  let json = null;
  try { json = await (await fetch('./viewer/finds.json')).json(); finds = parseFinds(json); } catch { return null; }
  if (!finds.length) return null;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const found = readFound((() => { try { return localStorage.getItem(KEY); } catch { return null; } })());
  const moments = createMoments(app);
  createArt(app, json.art); // what some plaques point at that the tiles do not have
  let here = null, nextAt = 0, endMoment = () => {};

  // ---- the plaque: a quiet card while you stand at a find ----
  const plaque = el('aside', { id: 'finds-plaque', className: 'finds-plaque', hidden: true, 'aria-live': 'polite' });
  const pTitle = el('h2'), pText = el('p'), pLine = el('p', { className: 'finds-line', hidden: true }), pSource = el('a', { className: 'finds-source', target: '_blank', rel: 'noopener' });
  pSource.textContent = 'Source';
  plaque.append(pTitle, pText, pLine, pSource);
  document.body.append(plaque);

  let briefTimer = 0;
  function show(f) {
    pTitle.textContent = f.title; pText.textContent = f.text; pSource.href = f.sources[0];
    pLine.textContent = ''; pLine.hidden = true;
    plaque.hidden = false; plaque.classList.remove('brief');
    requestAnimationFrame(() => { if (here === f) plaque.classList.add('shown'); }); // not if the walker left meanwhile
    // on a phone the plaque then shrinks to its title (and live line), so the ground ahead is clear; the notebook keeps the text
    clearTimeout(briefTimer); // a find left and met again starts its own 20 s
    briefTimer = setTimeout(() => { if (here === f) plaque.classList.add('brief'); }, BRIEF_MS);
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
  let waitTimer = 0;
  function check() {
    // not walking, or between places: look again as soon as the walker stands somewhere (a teleport skips the wait)
    if (app.state.mode !== 'walk' || !app.player.placed || app.player.busy) { nextAt = 0; if (here) leave(); return; }
    const now = performance.now();
    if (now < nextAt && !here) return;
    // a first walk's controls hint (the toast) goes first: two cards at once, and the plaque would hide the hint
    // (and look again once it is gone: a walker standing still moves no camera)
    if (!here && !document.getElementById('toast')?.hidden) { nextAt = 0; clearTimeout(waitTimer); waitTimer = setTimeout(check, 500); return; }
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
    // a moment may add a live line under the text (the next train)
    endMoment = moments.start(f, { line: t => { if (here === f) { pLine.textContent = t; pLine.hidden = !t; } } });
  }
  function leave() {
    here = null; hide();
    endMoment(); endMoment = () => {};
  }
  app.on('camera', check);
  app.on('mode', check);
  app.on('cinema', ({ running }) => { if (running && here) leave(); });
  check(); // a walk that began while this module loaded (a shared walk link) may already stand at a find

  return {
    get finds() { return finds; }, get found() { return new Set(found); }, get here() { return here?.id ?? null; },
  };
}

function el(tag, props = {}) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (k in e && !k.includes('-')) e[k] = v; else e.setAttribute(k, v);
  return e;
}
