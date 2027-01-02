// The hint for a phone: the move stick comes in under the left thumb, its knob goes up and back, and it goes again.
// The stick and its place are input.js's, the moves are style.css's (.touch-hint).
import { hintDue } from './stick-hint-math.js';

const LOOK_MS = 500; // how often it looks whether the visitor stands still: no event says that nothing happened
const STORE = 'campus-stick';

/** `busy()`: something else has the visitor's eyes or the walker (viewer/ui.js). */
export function createStickHint(app, busy) {
  const { input, state } = app;
  let learned = false; try { learned = localStorage.getItem(STORE) === '1'; } catch { /* private mode */ }
  if (learned || !matchMedia('(pointer: coarse)').matches) return;
  let since = performance.now(), times = 0;
  const still = () => { since = performance.now(); input.hint(false); };
  const look = setInterval(() => {
    if (document.hidden || state.mode !== 'walk' || !app.player.placed || busy()) { still(); return; }
    if (!hintDue((performance.now() - since) / 1000, times)) return;
    if (input.hint(true)) { times++; since = Infinity; } else still(); // until it is over; a finger that rests on the stick has it
  }, LOOK_MS);
  input.onHintOver(still);
  for (const type of ['pointerdown', 'keydown']) addEventListener(type, still, true); // it goes at once, and the stick under it has this touch already
  const offs = [app.on('mode', still), app.on('view', still), app.on('player:walks', () => {
    if (input.kind !== 'touch' || !input.sticks) return; // a walk that a tap began teaches nothing of the stick
    try { localStorage.setItem(STORE, '1'); } catch { /* private mode */ }
    clearInterval(look); for (const type of ['pointerdown', 'keydown']) removeEventListener(type, still, true); for (const off of offs) off();
  })];
}
