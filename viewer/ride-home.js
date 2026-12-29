// The way back to the campus (viewer/ride.js). In Newark it is on the screen in every mode: a button at the top, in the place
// of the campus search, that opens the stops to choose from. Beside a standing train, in Newark or Bloomfield, the same
// stops are over the lower edge.

const ARROW = '<svg viewBox="0 0 20 20" width="16" height="16" aria-hidden="true"><path d="M11.5 4 5.5 10l6 6M6 10h10" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';

const KEYS = { msu: 'E', heights: 'H' }; // beside the train: E as at the campus's stations

/** `stops`: { id: { name } }; `ride(id)` starts the ride to a stop. */
export function createRideHome({ stops, ride }) {
  const box = document.createElement('div'); box.id = 'ride-home'; box.className = 'ride-home'; box.hidden = true;
  const main = button(''); main.className = 'ride-back';
  main.innerHTML = `${ARROW}<span><span class="ride-long">Back to </span>Montclair</span><kbd aria-hidden="true">B</kbd>`;
  main.title = 'Back to Montclair (B)'; main.setAttribute('aria-label', 'Back to Montclair'); main.setAttribute('aria-controls', 'ride-stops');
  const list = group('ride-stops', 'Ride to'), near = group('ride-near', 'Board to', true);
  box.append(main, list);
  document.getElementById('top')?.append(box); document.body.append(near);

  function button(text) { const b = document.createElement('button'); b.type = 'button'; b.textContent = text; return b; }
  function group(id, text, keys = false) {
    const g = document.createElement('div'), p = document.createElement('p'); g.id = id; g.className = 'ride-choice'; g.hidden = true; p.id = `${id}-name`; p.textContent = text;
    g.setAttribute('role', 'group'); g.setAttribute('aria-labelledby', p.id); g.append(p);
    for (const [stop, { name }] of Object.entries(stops)) { const b = button(name); b.dataset.stop = stop; if (keys) { const k = document.createElement('kbd'); k.textContent = KEYS[stop]; k.setAttribute('aria-hidden', 'true'); b.prepend(k); b.setAttribute('aria-keyshortcuts', KEYS[stop]); } b.addEventListener('click', () => { open(false); ride(stop); }); g.append(b); }
    return g;
  }
  function open(on, focus = false) {
    list.hidden = !on; main.setAttribute('aria-expanded', on);
    if (on && focus) { document.exitPointerLock?.(); list.querySelector('button').focus(); }
  }
  open(false);
  main.addEventListener('click', () => open(list.hidden));
  document.addEventListener('pointerdown', e => { if (!box.contains(e.target)) open(false); });
  document.addEventListener('keydown', e => {
    if ((box.hidden && near.hidden) || e.ctrlKey || e.metaKey || e.altKey || e.repeat || e.target.closest?.('input, textarea, select, [contenteditable], dialog')) return;
    if (e.code === 'KeyB' && !box.hidden) { e.preventDefault(); open(list.hidden, true); }
    else if (e.key === 'Escape' && !list.hidden) { open(false); main.focus(); }
    else { const stop = !near.hidden && Object.keys(KEYS).find(s => e.code === `Key${KEYS[s]}`); if (stop) { e.preventDefault(); near.querySelector(`[data-stop=${stop}]`).click(); } }
  });
  return {
    /** The button at the top: Newark is shown, or not (nor during a ride). */
    show(on) { box.hidden = !on; if (!on) { open(false); near.hidden = true; } },
    /** The walker stands beside the train back. */
    beside(on) { if (near.hidden === !!on) near.hidden = !on; },
  };
}
