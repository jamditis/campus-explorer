// Cards that a walker can find in the small rooms (smallrooms.js). A card lies in its room; who comes near and looks at it has found
// it: a line of text says how many there are, and the panel shows a dash for each. What is found is saved on this device alone
// (localStorage, cards-math.js KEY). A card not yet found has a slow glint and, when the sound is on, a quiet hum near it.
import * as THREE from 'three';
import { drawCard, drawGlint, SHAPE } from './card-art.js';
import { countOf, dayOf, finds, glintAt, hasCard, KEY, lineFor, loudness, merged, parseCards, readRecord, withCard } from './cards-math.js';
import { CHIME, chimeSamples } from './chime-math.js';

const HIGH = 0.5; // metres: a card's height
const LINE_MS = 5000; // the line of a find is gone after this (style.css has the same)
const HUM = 0.05, HUM_HERTZ = [196, 293.66, 392.6]; // how loud a card is at its place; its three soft tones
const CHIME_GAIN = 0.35;
const STAR = 'M12 2.6l2.9 6 6.5.9-4.7 4.6 1.1 6.5L12 17.5l-5.8 3.1 1.1-6.5L2.6 9.5l6.5-.9z';
const svg = (d, cls, colour) => `<svg viewBox="0 0 24 24" class="${cls}" aria-hidden="true"${colour ? ` style="color:${colour}"` : ''}><path d="${d}" fill="currentColor"/></svg>`;

export async function createCards(app) {
  const sets = parseCards(await (await fetch('./viewer/cards.json')).json()), all = sets.flatMap(set => set.cards.map(card => ({ card, set })));
  const line = document.getElementById('found-line'), panel = document.getElementById('cards'), held = document.getElementById('cards-held');
  const calm = matchMedia('(prefers-reduced-motion: reduce)'), _look = new THREE.Vector3(), here = new Map(); // room -> { card, set, mesh, glint, at }
  let record = load(), t = 0, off = 0, hum = null;

  function load() { try { return readRecord(localStorage.getItem(KEY)); } catch { return readRecord(null); } }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(record)); } catch { /* private mode, or full: it counts until the page closes */ } }

  // ---- the panel ----
  function show() {
    const html = sets.map(set => {
      const n = countOf(set, record), full = n === set.cards.length;
      return `<li>${svg(set.icon, 'card-icon', set.colour)}<span class="card-set">${set.name}</span><span class="sr-only">${[lineFor(set, record), ...set.cards.filter(c => hasCard(record, c.id)).map(c => `${c.title}. ${c.text}`)].join('. ')}</span><span class="card-dashes" aria-hidden="true" style="color:${set.colour}">${set.cards.map(c => `<i${hasCard(record, c.id) ? ' class="found"' : ''}></i>`).join('')}</span>${full ? svg(STAR, 'card-star') : ''}</li>`;
    }).join('');
    for (const el of [panel, held]) el.querySelector('ul').innerHTML = html;
    panel.hidden = false;
  }
  const typing = e => e.target instanceof HTMLElement && (e.target.isContentEditable || ['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target.tagName));
  addEventListener('keydown', e => { if (e.code === 'KeyP' && !e.repeat && !e.ctrlKey && !e.metaKey && !e.altKey && !typing(e) && !document.getElementById('help-dialog').open) held.hidden = false; });
  addEventListener('keyup', e => { if (e.code === 'KeyP') held.hidden = true; });
  addEventListener('blur', () => { held.hidden = true; });
  addEventListener('storage', e => { if (e.key === KEY || e.key === null) { record = load(); show(); lookAgain(); } }); // another tab

  // ---- a find ----
  function find({ card, set }) {
    record = withCard(merged(load(), record), card.id, dayOf(new Date())); save(); show();
    const text = lineFor(set, record);
    line.textContent = text; line.hidden = false; line.style.animation = 'none'; void line.offsetWidth; line.style.animation = ''; // from the start, also for a second find
    clearTimeout(off); off = setTimeout(() => { line.hidden = true; }, LINE_MS);
    app.say(`${text}. ${card.title}. ${card.text}`); chime(); app.emit('card', { id: card.id }); app.invalidate();
  }
  function check() {
    if (!here.size) return;
    const eye = app.camera.position, walking = app.state.mode === 'walk' && app.player.placed && !app.player.busy; let near = 0;
    if (walking) app.camera.getWorldDirection(_look);
    for (const e of here.values()) {
      if (!walking || hasCard(record, e.card.id)) continue;
      const from = app.state.view === 'third' ? { x: app.player.position.x, y: app.player.position.y + 1.6, z: app.player.position.z } : eye;
      if (finds(e.at, from, _look)) find(e); else near = Math.max(near, loudness(e.at.distanceTo(from)));
    }
    humAt(near);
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
    const map = new THREE.CanvasTexture(drawCard(own.card, own.set.colour)); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
    const x = new THREE.Vector3(...spot.across), y = new THREE.Vector3(...spot.up), z = new THREE.Vector3().crossVectors(x, y), at = new THREE.Vector3(...spot.at);
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(HIGH * SHAPE, HIGH), new THREE.MeshStandardMaterial({ map, roughness: 0.75, metalness: 0 }));
    mesh.name = `card_${own.card.id}`; mesh.matrix.makeBasis(x, y, z).setPosition(at.clone().addScaledVector(z, 0.004)); mesh.matrixAutoUpdate = false;
    const shine = new THREE.CanvasTexture(drawGlint()); shine.colorSpace = THREE.SRGBColorSpace;
    const glint = new THREE.Mesh(mesh.geometry.clone(), new THREE.MeshBasicMaterial({ map: shine, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, fog: false }));
    glint.name = 'card_glint'; glint.matrix.copy(mesh.matrix).setPosition(at.clone().addScaledVector(z, 0.008)); glint.matrixAutoUpdate = false; glint.visible = false;
    const inv = root.matrixWorld.clone().invert(); for (const o of [mesh, glint]) { o.matrix.premultiply(inv); root.add(o); o.updateMatrixWorld(true); }
    app.look.decorate(mesh); // the room's own light, and its shadows
    here.set(id, { ...own, mesh, glint, at }); check(); app.invalidate();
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
