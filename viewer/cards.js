// Cards that somebody left behind in the small rooms (smallrooms.js). A walker who comes near one and looks at it can pick it up: it comes to the eye
// (card-held.js, card-view.js), and its place is empty from then on. The visitor keeps it in a pile (card-stack.js) and can read it again anywhere. What is
// found is saved on this device alone (localStorage, cards-math.js KEY). A card that still lies there and is in a walker's sight has a slow glint (from further off
// warm specks rise from it), the character's head turns to it (avatar.js) and, when the sound is on, it has a quiet hum.
import * as THREE from 'three';
import { drawGlint, drawMote, paintBack, paintCard, SHAPE } from './card-art.js';
import { cardShape, createHeld } from './card-held.js';
import { createCardStack } from './card-stack.js';
import { createCardType } from './card-type.js';
import { createCardView } from './card-view.js';
import { sightLine, dayOf, finds, foundOf, GLINT_AT, glintAt, glintClock, hasCard, KEY, loudness, merged, MOTE_PX, moteAt, MOTES, NOTICED_AT, parseCards, readRecord, SENSED_AT, STRAYS, walkedOn, withCard, wordsOf } from './cards-math.js';
import { CHIME, chimeSamples } from './chime-math.js';
import { createAsker } from './pace.js';
import { bring, fetchJson } from './fetching.js';

const HIGH = 0.12; // metres: a card's height. A real one of 9 cm is too small to see on a shelf
const HUM = 0.05, HUM_HERTZ = [196, 293.66, 392.6]; // how loud a card is at its place; its three soft tones
const CHIME_GAIN = 0.35;
const TAP = 0.15; // metres beside a card's middle that a click may be
const GONE_AT = 1; // metres that the eye has moved, not on foot, when a card in the hand is put away: a film or a flight has begun
const GLINT_FPS = 15; // pictures a second for a glint in a still view
const LOOK_M = 0.25, LOOK_S = 0.5; // a card's line of sight is asked for again after the eye has moved this far, or this long after
const OFF_WALL = 0.3; // metres: the specks of a card that hangs rise this far before its wall
const PILE = 0.5; // share of a card's picture in the pile

export async function createCards(app) {
  const sets = parseCards(await bring(() => fetchJson('./viewer/cards.json'))), all = sets.flatMap(set => set.cards.map(card => ({ card, set })));
  const less = matchMedia('(prefers-reduced-motion: reduce)'), calm = { matches: less.matches }; // kept from the event: a picture that asks the browser for it makes it work out the page's style anew
  less.addEventListener('change', () => { calm.matches = less.matches; });
  const _look = new THREE.Vector3(), here = new Map(); // room -> { card, set, mesh, glint, at, sheet, front }
  let record = load(), t = 0, hum = null, near = null, way = null; // the card that the walker can pick up; how they walk since one is in the hand
  let lit = null, ran = false, noticed = null, sensed = null, drift = 0; const sight = { eye: new THREE.Vector3(Infinity, 0, 0), at: 0, entry: null }, _to = new THREE.Vector3(), _from = new THREE.Vector3(), _eye = new THREE.Vector3(); // noticed: the card in the walker's sight
  const held = createHeld(app, () => calm.matches), large = createCardView(app, held), grab = Object.assign(document.createElement('button'), { type: 'button', id: 'card-near', className: 'ride-board', hidden: true });
  grab.innerHTML = '<kbd aria-hidden="true">E</kbd><span>Pick up</span>'; grab.setAttribute('aria-keyshortcuts', 'E'); document.body.append(grab);
  const pictures = new Map(); // a card's picture, once it was asked for
  const type = createCardType({ held: () => held.shown, put: () => { for (const e of here.values()) e.sheet.paint(); show(); } });
  const pile = createCardStack({ pick: id => open(all.find(e => e.card.id === id), { closed: () => pile.open(id) }), opened: () => type.load() });
  let back = null; // the empty back, one for all cards

  function load() { try { return readRecord(localStorage.getItem(KEY)); } catch { return readRecord(null); } }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(record)); } catch { /* private mode, or full: it counts until the page closes */ } }
  const textured = canvas => { const map = new THREE.CanvasTexture(canvas); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8; return map; };
  const backOf = () => (back ??= textured(paintBack(document.createElement('canvas'))));
  /** Runs `then(image)` when the card's picture is in, at once when it is. */
  function pictureOf(card, then) {
    let p = pictures.get(card.id);
    if (!p) { p = new Image(); pictures.set(card.id, p); p.src = `./models/kit/cards/${card.picture.file}?v=${card.picture.sha256.slice(0, 12)}`; p.addEventListener('error', () => pictures.delete(card.id)); }
    if (p.complete && p.naturalWidth) then(p); else p.addEventListener('load', () => then(p), { once: true });
  }
  /** The front of a card as a picture for the graphics chip: empty paper of the full size at first, painted again when its photograph or the type comes. */
  function sheetOf({ card, set }) {
    const canvas = paintBack(document.createElement('canvas')), map = textured(canvas); let picture = null, gone = false, due = null;
    /** After a picture of the view, and once for what comes together: the photograph, the type. */
    const paint = () => due ??= app.world.inTurn(() => { due = null; if (gone) return; paintCard(canvas, card, { picture, sign: set.sign }); map.needsUpdate = true; app.invalidate(); });
    const painted = paint(); pictureOf(card, p => { picture = p; paint(); });
    return { map, paint, painted, wanted: () => !gone, dispose() { gone = true; map.dispose(); } };
  }
  const show = () => pile.show(foundOf(all, record).map(({ card, set }) => ({
    id: card.id, title: card.title, draw: canvas => { paintCard(canvas, card, { sign: set.sign, share: PILE }); pictureOf(card, picture => paintCard(canvas, card, { picture, sign: set.sign, share: PILE })); },
  })));
  const typing = e => e.target instanceof HTMLElement && (e.target.isContentEditable || ['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target.tagName));
  addEventListener('storage', e => { if (e.key !== KEY && e.key !== null) return; record = load(); for (const r of app.smallRooms?.standing ?? []) if (here.has(r.id) === hasCard(record, cardIn(r.id)?.card.id)) lay(r); show(); humAt(0); check(); }); // another tab

  // ---- a card in the hand ----
  function open(e, { mesh = null, sheet = null, closed = null, at = null } = {}) {
    const front = sheet ?? sheetOf(e); type.load();
    large.open({ card: e.card, day: record.found[e.card.id], pictures: { front: front.map, back: backOf(), mesh }, closed: () => { way = null; front.dispose(); type.settle(); closed?.(); check(); } });
    way = { card: at, eye: app.camera.position.clone() }; app.say(wordsOf(e.card)); check();
  }
  function pick() {
    if (!near || large.shown || document.querySelector('dialog[open]')) return;
    const e = near, { card } = e; here.delete(e.room); near = null; away(e); // before the next picture, which stands behind the card
    record = withCard(merged(load(), record), card.id, dayOf(new Date())); save(); show();
    open(e, { mesh: e.mesh, sheet: e.sheet, at: e.at, closed: () => app.look.invalidateShadows() }); chime(); app.emit('card', { id: card.id });
  }
  grab.addEventListener('click', pick);
  addEventListener('keydown', e => { if (e.code === 'KeyE' && !grab.hidden && !e.repeat && !e.ctrlKey && !e.metaKey && !e.altKey && !typing(e)) { e.preventDefault(); e.stopPropagation(); pick(); } }, { capture: true }); // ahead of the card view, where E turns the card
  const ray = new THREE.Raycaster(), spot = new THREE.Vector2();
  app.canvas.addEventListener('click', e => { // on the card itself: with the mouse held by the walk, in the middle of the view
    if (grab.hidden) return;
    const box = app.canvas.getBoundingClientRect(); if (document.pointerLockElement) spot.set(0, 0); else spot.set((e.clientX - box.left) / box.width * 2 - 1, 1 - (e.clientY - box.top) / box.height * 2);
    ray.setFromCamera(spot, app.camera); if (ray.ray.distanceToPoint(near.at) < TAP) pick();
  });

  function check() {
    const walks = app.state.mode === 'walk';
    if (large.shown && way) { const p = app.player.position; if (walks ? walkedOn(way, p, performance.now(), way.card) : way.card || way.eye.distanceTo(app.camera.position) > GONE_AT) { large.close({ atOnce: true }); return; } }
    const was = near, walking = walks && app.player.placed && !app.player.busy; near = null; notice(walking); const had = sensed; sensed = null; let far = SENSED_AT;
    if (walking && here.size) {
      app.camera.getWorldDirection(_look);
      for (const e of here.values()) { if (finds(e.at, _eye, _look, e.front)) near = e; const d = e.at.distanceTo(_eye); if (d < far) { far = d; sensed = e; } } // the nearest, also behind a wall: depth hides its specks, and sound passes
    }
    const loud = sensed ? loudness(far) : 0; if (sensed !== had) app.invalidate();
    grab.hidden = !near || large.shown; if (near && near !== was && !large.shown) app.say('A card lies here. You can pick it up.');
    humAt(loud);
  }

  /** Which card the walker sees: the nearest within NOTICED_AT with nothing between, also where a nearer one hangs behind a wall. Asked for again when the eye has moved, a card came or went, or the model may have changed. */
  function notice(walking) {
    const was = noticed; noticed = null;
    if (walking) {
      if (app.state.view === 'third') _eye.copy(app.player.position).setY(app.player.position.y + 1.6); else _eye.copy(app.camera.position);
      const now = performance.now() / 1000;
      if (now - sight.at > LOOK_S || sight.eye.distanceTo(_eye) > LOOK_M) {
        const close = [...here.values()].map(e => ({ e, far: e.at.distanceTo(_eye) })).filter(({ far }) => far < NOTICED_AT).sort((a, b) => a.far - b.far);
        const seen = close.find(({ e }) => { const { from, dir, far } = sightLine(e.at, _eye, e.front ?? undefined); return !app.world.raycast(_from.copy(from), _to.copy(dir), far); });
        Object.assign(sight, { entry: seen?.e ?? null, at: now }); sight.eye.copy(_eye);
      }
      noticed = sight.entry;
    }
    if (noticed !== was) { app.player.notice = noticed?.at ?? null; app.invalidate(); }
  }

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

  // ---- the cards in their places ----
  const cardIn = room => all.find(e => e.card.room === room);
  /** Out of the world. Its front stays for as long as it is in the hand. */
  function away({ mesh, glint }) {
    sight.at = -Infinity; sight.entry = null;
    app.look.forget(mesh); for (const o of [mesh, glint]) { o.removeFromParent(); o.geometry.dispose(); for (const m of [].concat(o.material)) m.dispose(); } glint.material.map.dispose();
  }
  function lay({ id, root, card: place }) {
    const old = here.get(id); if (old) { here.delete(id); away(old); old.sheet.dispose(); humAt(0); app.look.invalidateShadows(); app.invalidate(); }
    const own = root && place && cardIn(id); if (!own || hasCard(record, own.card.id)) { check(); return; }
    const x = new THREE.Vector3(...place.across), y = new THREE.Vector3(...place.up), z = new THREE.Vector3().crossVectors(x, y), at = new THREE.Vector3(...place.at).addScaledVector(y, HIGH / 2), sheet = sheetOf(own);
    const mesh = new THREE.Mesh(cardShape(), [new THREE.MeshStandardMaterial({ map: sheet.map, roughness: 0.6, metalness: 0 }), new THREE.MeshStandardMaterial({ color: '#d8ccb0', roughness: 0.9, metalness: 0 })]);
    mesh.name = `card_${own.card.id}`; mesh.castShadow = mesh.receiveShadow = true; mesh.matrix.makeBasis(x, y, z).scale(_look.setScalar(HIGH)).setPosition(at); mesh.matrixAutoUpdate = false;
    const shine = new THREE.CanvasTexture(drawGlint()); shine.colorSpace = THREE.SRGBColorSpace;
    const glint = new THREE.Mesh(new THREE.PlaneGeometry(SHAPE, 1), new THREE.MeshBasicMaterial({ map: shine, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, fog: false }));
    glint.name = 'card_glint'; glint.matrix.copy(mesh.matrix).setPosition(_look.copy(at).addScaledVector(z, 0.003)); glint.matrixAutoUpdate = false; glint.visible = false;
    const inv = root.matrixWorld.clone().invert(); for (const o of [mesh, glint]) { o.matrix.premultiply(inv); root.add(o); o.updateMatrixWorld(true); }
    app.look.decorate(mesh); // the room's own light, and its shadows
    here.set(id, { ...own, room: id, mesh, glint, at, sheet, front: y.y > 0.9 ? z : null }); sight.at = -Infinity; type.load(); sheet.painted.then(() => held.ready([sheet.map, backOf()], sheet.wanted)).catch(e => console.warn(e)); check();
  }
  // one set of specks for all cards, at the nearest
  const dot = new THREE.CanvasTexture(drawMote()); dot.colorSpace = THREE.SRGBColorSpace;
  const where = new THREE.BufferAttribute(new Float32Array(3 * (MOTES + STRAYS)), 3), tint = new THREE.BufferAttribute(new Float32Array(4 * (MOTES + STRAYS)).fill(1), 4), cloud = new THREE.BufferGeometry().setAttribute('position', where).setAttribute('color', tint);
  const motes = new THREE.Points(cloud, new THREE.PointsMaterial({ map: dot, size: MOTE_PX, sizeAttenuation: false, vertexColors: true, transparent: true, depthWrite: false, fog: false, toneMapped: false }));
  motes.name = 'card_motes'; motes.frustumCulled = false; motes.visible = false; app.scene.add(motes);
  const ask = createAsker(() => app.redraw(), GLINT_FPS);
  function frame({ dt, time }) {
    if (here.size) check(); const e = app.instead ? null : noticed, moves = e && !calm.matches, was = ran;
    if (moves) t = glintClock(t, dt, app.rests({ saving: false })); // also with a low battery: it shows where a card lies
    const k = moves ? glintAt(t) : null, close = e && e.at.distanceTo(_eye) < GLINT_AT;
    ran = k !== null; if (lit && lit !== e) lit.glint.visible = false; lit = e;
    if (e) { e.glint.visible = close && k !== null; if (k !== null) e.glint.material.map.offset.x = 1 - 2 * k; }
    const s = app.instead ? null : sensed, drifts = s && !calm.matches && !app.rests({ saving: false }); motes.visible = !!s;
    if (drifts) drift += dt;
    if (s) {
      motes.position.copy(s.at); if (s.front) motes.position.addScaledVector(s.front, OFF_WALL);
      for (let i = 0; i < MOTES + STRAYS; i++) { const [x, y, z, a] = moteAt(i, drift); where.setXYZ(i, x, y, z); tint.setW(i, a); }
      where.needsUpdate = tint.needsUpdate = true;
    }
    ask(time, drifts || (moves && (k !== null || was)));
  }
  app.on('sound', check); // it starts or stops while the walker stands
  app.on('room', lay); app.on('camera', check); app.on('mode', check); app.on('frame', frame);
  for (const e of app.smallRooms?.standing ?? []) lay(e);
  show();
  return { sets, held, get record() { return record; }, get here() { return [...here.keys()]; } };
}
