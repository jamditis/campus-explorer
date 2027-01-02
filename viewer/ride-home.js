// The way back to the campus by train (viewer/ride.js): beside a train that stands at a station of Bloomfield, the stops to
// choose from, over the lower edge.

const KEYS = { msu: 'E', heights: 'H' };

/** `stops`: { id: { name } }; `ride(id)` starts the ride to a stop. */
export function createRideHome({ stops, ride }) {
  const near = document.createElement('div'), title = document.createElement('p');
  near.id = 'ride-near'; near.className = 'ride-choice'; near.hidden = true; title.id = 'ride-near-name'; title.textContent = 'Board to';
  near.setAttribute('role', 'group'); near.setAttribute('aria-labelledby', title.id); near.append(title);
  for (const [stop, { name }] of Object.entries(stops)) {
    const b = document.createElement('button'), k = document.createElement('kbd'); b.type = 'button'; b.textContent = name; b.dataset.stop = stop;
    k.textContent = KEYS[stop]; k.setAttribute('aria-hidden', 'true'); b.prepend(k); b.setAttribute('aria-keyshortcuts', KEYS[stop]);
    b.addEventListener('click', () => ride(stop)); near.append(b);
  }
  document.body.append(near);
  document.addEventListener('keydown', e => {
    if (near.hidden || e.ctrlKey || e.metaKey || e.altKey || e.repeat || e.target.closest?.('input, textarea, select, [contenteditable], dialog')) return;
    const stop = Object.keys(KEYS).find(s => e.code === `Key${KEYS[s]}`); if (stop) { e.preventDefault(); ride(stop); }
  });
  return {
    /** Whether the walker stands beside a train back. */
    beside(on) { if (near.hidden === !!on) near.hidden = !on; },
  };
}
