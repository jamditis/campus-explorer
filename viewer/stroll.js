// A tap on foot walks there, on a phone: to the ground under the finger, up to a wall or a thing, or to a card that glints.
import * as THREE from 'three';
import { FAR_M, offLine, strollStep } from './stroll-math.js';

const CARD_PX = 72, SPECKS_M = 2.2; // how near a card, or the specks that rise over it (MOTE_HIGH in cards-math.js), a finger lands that means it
const SLIP_PX = 12; // a finger that moved farther turned the view or the stick
const CARD_M = 1.2; // where the walker stops before it: within its reach (FOUND_AT in cards-math.js)

/** What a tap names, by the name of its part in the model. */
const NAMES = [
  [/Street_crossing_figures/, 'Street Crossing, seven bronze figures by George Segal, 1992'],
  [/SW_red_hawk_/, 'The Red Hawk. Its maker called it the biggest bird in New Jersey.']]; // facts.json biggest-bird

/** `busy()`: something else has the visitor's eyes or the walker (viewer/ui.js). */
export function createStroll(app, busy) {
  const { canvas, input } = app, at = app.player.position, EYE = 1.65, calm = matchMedia('(prefers-reduced-motion: reduce)'), _p = new THREE.Vector3();
  let to = null, way = null, seq = 0, free = false, x0 = 0, y0 = 0;
  const stop = () => { to = null; seq++; };
  addEventListener('pointerdown', e => { x0 = e.clientX; y0 = e.clientY; free = e.isPrimary && !busy() && app.state.mode === 'walk' && app.player.placed && !app.player.busy && !app.player.guide; stop(); }, true); // as it was before the finger came: a tap that closes the menu walks nowhere
  for (const type of ['mode', 'away', 'card']) app.on(type, stop);
  addEventListener('click', async e => { // after the listeners of the view itself: a card within reach is picked up there
    if (e.target !== canvas || !free || input.kind !== 'touch' || Math.hypot(e.clientX - x0, e.clientY - y0) > SLIP_PX || document.body.classList.contains('holding')) return;
    const my = ++seq, card = cardUnder(e), hit = card ? null : await app.world.pickSure(e.clientX, e.clientY);
    if (my !== seq || !(card || hit)) return;
    const { x, z } = card ?? hit.point, far = Math.hypot(x - at.x, z - at.z), k = Math.min(1, FAR_M / far);
    to = { x: at.x + (x - at.x) * k, z: at.z + (z - at.z) * k, near: card ? CARD_M : hit.normal.y > 0.5 ? 0.3 : 0.9, face: !!card, tilt: card ? Math.atan2(card.y - at.y - EYE, CARD_M) : null }; way = { looks: calm.matches };
    const named = hit && NAMES.find(([part]) => part.test(hit.object?.name)); const hall = hit && !named && Math.abs(hit.normal.y) < 0.5 && app.hallAt?.(hit.point.x, hit.point.z);
    if (named) app.toast(named[1]); else if (hall) app.toast(hall.opened ? `${hall.name}, opened in ${hall.opened.year}` : hall.name);
    dot(e); app.invalidate();
  });
  /** The card the walker has noticed (`player.notice`), when the finger is on it. */
  function cardUnder({ clientX, clientY }) {
    const card = app.player.notice; if (!card) return null;
    const box = canvas.getBoundingClientRect(), seen = up => { _p.copy(card).setY(card.y + up).project(app.camera); return _p.z < 1 && [(_p.x + 1) / 2 * box.width + box.left, (1 - _p.y) / 2 * box.height + box.top]; };
    const low = seen(0), high = seen(SPECKS_M); return low && high && offLine(clientX, clientY, low, high) < CARD_PX ? card : null;
  }
  function dot({ clientX, clientY }) {
    const el = Object.assign(document.createElement('i'), { className: 'tap-dot' }); el.style.left = `${clientX}px`; el.style.top = `${clientY}px`;
    el.addEventListener('animationend', () => el.remove()); document.getElementById('overlay').append(el);
  }
  input.steer = (dt, intent) => {
    if (!to) return;
    if (intent.moveX || intent.moveZ || intent.jump || app.player.guide) { stop(); return; } // the visitor walks on by themself
    if (intent.lookX || intent.lookY) way.looks = true;
    const next = strollStep(way, at, to, app.player, dt);
    if (!next) { // without motion the view is on the card at once
      if (to.face && calm.matches) { app.player.yaw = Math.atan2(at.x - to.x, at.z - to.z); app.player.pitch = to.tilt; }
      stop(); return;
    }
    intent.moveX = next.moveX; intent.moveZ = next.moveZ; intent.lookX -= next.turn; intent.lookY += next.tilt; intent.run = next.run; intent.active = true;
  };
  return { get active() { return !!to; } };
}
