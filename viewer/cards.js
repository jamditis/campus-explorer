// Cards that a walker can find in the small rooms (smallrooms.js). A card lies in its room; who comes near and looks at it has found
// it: the card comes up large (card-view.js), then a line of text says how many there are, and the panel shows a dash for each.
// What is found is saved on this device alone (localStorage, cards-math.js KEY). A found card opens again in its room and in the panel. A card not yet found has a slow glint and, when the sound is on, a quiet hum near it.
import * as THREE from 'three';
import { drawGlint, paintCard, SHAPE } from './card-art.js';
import { createCardType } from './card-type.js';
import { createCardView } from './card-view.js';
import { countOf, dayOf, finds, glintAt, hasCard, KEY, lineFor, loudness, merged, parseCards, readRecord, walkedOn, withCard, wordsOf } from './cards-math.js';
import { CHIME, chimeSamples } from './chime-math.js';

const HIGH = 0.089; // metres: a card's height, that of a trading card
const LINE_MS = 5000; // the line of a find is gone after this (style.css has the same)
const HUM = 0.05, HUM_HERTZ = [196, 293.66, 392.6]; // how loud a card is at its place; its three soft tones
const CHIME_GAIN = 0.35;
const TAP = 0.12; // metres beside a card's middle that a click may be
const STAR = 'M12 2.6l2.9 6 6.5.9-4.7 4.6 1.1 6.5L12 17.5l-5.8 3.1 1.1-6.5L2.6 9.5l6.5-.9z';
const svg = (d, cls, colour) => `<svg viewBox="0 0 24 24" class="${cls}" aria-hidden="true"${colour ? ` style="color:${colour}"` : ''}><path d="${d}" fill="currentColor"/></svg>`;

export async function createCards(app) {
  const sets = parseCards(await (await fetch('./viewer/cards.json')).json()), all = sets.flatMap(set => set.cards.map(card => ({ card, set })));
  const line = document.getElementById('found-line'), panel = document.getElementById('cards'), held = document.getElementById('cards-held');
  const calm = matchMedia('(prefers-reduced-motion: reduce)'), _look = new THREE.Vector3(), here = new Map(); // room -> { card, set, mesh, glint, at }
  let record = load(), t = 0, off = 0, hum = null, near = null, way = null; // the found card that the walker is at; how they walk since a card is open
  const large = createCardView(), again = Object.assign(document.createElement('button'), { type: 'button', id: 'card-near', className: 'ride-board', hidden: true });
  again.innerHTML = '<kbd>E</kbd><span>Look at the card</span>'; again.setAttribute('aria-keyshortcuts', 'E'); document.body.append(again);

  const type = createCardType({ held: () => large.shown, put: () => { for (const e of here.values()) e.paint(); } });
  const pictureOf = card => `./models/kit/cards/${card.picture.file}?v=${card.picture.sha256.slice(0, 12)}`;
  document.getElementById('info-toggle').addEventListener('click', () => { if (all.some(e => hasCard(record, e.card.id))) type.load(); }); // a found card opens from there

  function load() { try { return readRecord(localStorage.getItem(KEY)); } catch { return readRecord(null); } }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(record)); } catch { /* private mode, or full: it counts until the page closes */ } }

  // ---- the panel ----
  function show() {
    const html = sets.map(set => {
      const n = countOf(set, record), full = n === set.cards.length;
      return `<li>${svg(set.icon, 'card-icon', set.colour)}<span class="card-set">${set.name}</span><span class="sr-only">${lineFor(set, record)}</span><span class="card-dashes" aria-hidden="true" style="color:${set.colour}">${set.cards.map(c => `<i${hasCard(record, c.id) ? ' class="found"' : ''}></i>`).join('')}</span>${full ? svg(STAR, 'card-star') : ''}</li>`;
    }).join('');
    for (const el of [panel, held]) el.querySelector('ul').innerHTML = html;
    panel.querySelector('ul').append(...all.filter(e => hasCard(record, e.card.id)).map(e => {
      const li = document.createElement('li'), b = Object.assign(document.createElement('button'), { type: 'button', className: 'card-open', textContent: e.card.title });
      b.addEventListener('click', () => { document.getElementById('info-close').click(); open(e, { focus: true }); }); li.append(b); return li;
    }));
    panel.hidden = false;
  }
  const typing = e => e.target instanceof HTMLElement && (e.target.isContentEditable || ['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target.tagName));
  addEventListener('keydown', e => { if (e.code === 'KeyP' && !e.repeat && !e.ctrlKey && !e.metaKey && !e.altKey && !typing(e) && !document.getElementById('help-dialog').open) held.hidden = false; });
  addEventListener('keyup', e => { if (e.code === 'KeyP') held.hidden = true; });
  addEventListener('blur', () => { held.hidden = true; });
  addEventListener('storage', e => { if (e.key === KEY || e.key === null) { record = load(); show(); lookAgain(); } }); // another tab

  // ---- a card, large ----
  function open(e, { said = '', closed = null, focus = false, at = null } = {}) {
    large.close(); way = { card: at }; type.load(); large.open({ ...e, picture: pictureOf(e.card), day: record.found[e.card.id], focus, closed: () => { way = null; type.settle(); closed?.(); check(); } });
    app.say(`${said}${wordsOf(e.card)}`); check();
  }
  const reopen = () => { if (near && !large.shown && !document.querySelector('dialog[open]')) open(near, { focus: true, at: near.at }); };
  again.addEventListener('click', reopen);
  addEventListener('keydown', e => { if (e.code === 'KeyE' && !again.hidden && !e.repeat && !e.ctrlKey && !e.metaKey && !e.altKey && !typing(e)) { e.preventDefault(); reopen(); } });
  const ray = new THREE.Raycaster(), spot = new THREE.Vector2();
  app.canvas.addEventListener('click', e => { // on the card itself: with the mouse held by the walk, in the middle of the view
    if (again.hidden) return;
    const box = app.canvas.getBoundingClientRect(); if (document.pointerLockElement) spot.set(0, 0); else spot.set((e.clientX - box.left) / box.width * 2 - 1, 1 - (e.clientY - box.top) / box.height * 2);
    ray.setFromCamera(spot, app.camera); if (ray.ray.distanceToPoint(near.at) < TAP) reopen();
  });

  // ---- a find ----
  function find(e) {
    const { card, set } = e;
    record = withCard(merged(load(), record), card.id, dayOf(new Date())); save(); show();
    const text = lineFor(set, record);
    const count = () => {
      line.textContent = text; line.hidden = false; line.style.animation = 'none'; void line.offsetWidth; line.style.animation = ''; // from the start, also for a second find
      clearTimeout(off); off = setTimeout(() => { line.hidden = true; check(); }, LINE_MS);
    };
    open(e, { said: `${text}. `, closed: count, at: e.at }); chime(); app.emit('card', { id: card.id }); app.invalidate();
  }
  function check() {
    if (large.shown && way) { const p = app.player.position; if ((way.card && app.state.mode !== 'walk') || (app.state.mode === 'walk' && walkedOn(way, p, performance.now(), way.card))) { large.close(); return; } }
    if (!here.size) { near = null; again.hidden = true; return; }
    const eye = app.camera.position, walking = app.state.mode === 'walk' && app.player.placed && !app.player.busy; let loud = 0; near = null;
    if (walking) app.camera.getWorldDirection(_look);
    for (const e of here.values()) {
      if (!walking) continue;
      const from = app.state.view === 'third' ? { x: app.player.position.x, y: app.player.position.y + 1.6, z: app.player.position.z } : eye;
      const got = finds(e.at, from, _look);
      if (hasCard(record, e.card.id)) { if (got) near = e; } else if (got) { find(e); return; } else loud = Math.max(loud, loudness(e.at.distanceTo(from)));
    }
    again.hidden = !near || large.shown || !line.hidden; // the line has the same place
    humAt(loud);
  }
  const lookAgain = () => { humAt(0); check(); };

  // ---- sound: only while the visitor has it on (sound.js), through the room's own way out ----
  function chime() {
    const s = app.sound, ctx = s?.state === 'playing' ? s.context : null; if (!ctx) return;
    const samples = chimeSamples(CHIME, ctx.sampleRate), buffer = ctx.createBuffer(1, samples.length, ctx.sampleRate); buffer.copyToChannel(samples, 0);
    const from = ctx.createBufferSource(), gain = ctx.createGain(); from.buffer = buffer; gain.gain.value = CHIME_GAIN;
    from.connect(gain).connect(s.room); from.onended = () => gain.disconnect(); from.start();
  }
  function humAt(k) {
    const s = app.sound, ctx = s?.state === 'playing' ? s.context : null;
    if (!hum) {
      if (!ctx || !k) return;
      const gain = ctx.createGain(); gain.gain.value = 0; gain.connect(s.room);
      const tones = HUM_HERTZ.map((hertz, i) => { const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = hertz; g.gain.value = 1 / (i + 2); o.connect(g).connect(gain); o.start(); return o; });
      hum = { ctx, gain, tones };
    }
    hum.gain.gain.setTargetAtTime(HUM * k, hum.ctx.currentTime, 0.4);
    if (!k) { const { gain, tones, ctx: c } = hum; hum = null; for (const o of tones) o.stop(c.currentTime + 2); tones[0].onended = () => gain.disconnect(); }
  }

  // ---- the cards in their rooms ----
  function lay({ id, root, card: spot }) {
    const old = here.get(id); if (old) { here.delete(id); app.look.forget(old.mesh); for (const o of [old.mesh, old.glint]) { o.geometry.dispose(); o.material.map.dispose(); o.material.dispose(); } humAt(0); }
    const own = root && spot && all.find(e => e.card.room === id); if (!own) return;
    const canvas = document.createElement('canvas'), picture = new Image(), map = new THREE.CanvasTexture(canvas); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
    const x = new THREE.Vector3(...spot.across), y = new THREE.Vector3(...spot.up), z = new THREE.Vector3().crossVectors(x, y), at = new THREE.Vector3(...spot.at);
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(HIGH * SHAPE, HIGH).translate(0, HIGH / 2, 0), // it stands on `at`
      new THREE.MeshStandardMaterial({ map, roughness: 0.75, metalness: 0 }));
    mesh.name = `card_${own.card.id}`; mesh.matrix.makeBasis(x, y, z).setPosition(at.clone().addScaledVector(z, 0.001)); mesh.matrixAutoUpdate = false;
    const shine = new THREE.CanvasTexture(drawGlint()); shine.colorSpace = THREE.SRGBColorSpace;
    const glint = new THREE.Mesh(mesh.geometry.clone(), new THREE.MeshBasicMaterial({ map: shine, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, fog: false }));
    glint.name = 'card_glint'; glint.matrix.copy(mesh.matrix).setPosition(at.clone().addScaledVector(z, 0.002)); glint.matrixAutoUpdate = false; glint.visible = false;
    const inv = root.matrixWorld.clone().invert(); for (const o of [mesh, glint]) { o.matrix.premultiply(inv); root.add(o); o.updateMatrixWorld(true); }
    app.look.decorate(mesh); // the room's own light, and its shadows
    const paint = () => { if (here.get(id)?.mesh !== mesh) return; paintCard(canvas, own.card, picture.naturalWidth ? picture : null); map.needsUpdate = true; app.invalidate(); };
    here.set(id, { ...own, mesh, glint, at, paint }); paint(); check();
    picture.onload = paint; picture.src = pictureOf(own.card); type.load();
  }
  function frame({ dt }) {
    for (const { card, glint, at } of here.values()) {
      const near = !calm.matches && !hasCard(record, card.id) && at.distanceTo(app.camera.position) < 14; if (near) t += dt;
      const k = near ? glintAt(t) : null, was = glint.visible; glint.visible = k !== null;
      if (k !== null) glint.material.map.offset.x = 1 - 2 * k;
      if (near || was) app.redraw();
    }
  }
  app.on('sound', check); // it starts or stops while the walker stands
  app.on('room', lay); app.on('camera', check); app.on('mode', check); app.on('frame', frame);
  for (const e of app.smallRooms?.standing ?? []) lay(e);
  show();
  return { sets, get record() { return record; }, get here() { return [...here.keys()]; } };
}
