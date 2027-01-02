// What comes out on the view while it is on: the next step of the way, "Following you", the compass, the stop of the tour.
// One mechanism for all (rows: out-math.js). A thing fades in and out in its place; what stands beside it glides to its new
// place. Only transform and opacity move, so a change lays out nothing but these few lines (style.css `.out`).
import { OUT, standing } from './out-math.js';

const GLIDE_MS = 180;

export function createOut() {
  const boxes = {}, els = {}, on = new Set(), timers = {}, calm = matchMedia('(prefers-reduced-motion:reduce)'), mouse = matchMedia('(hover:hover)');
  for (const place of ['top', 'bottom']) {
    const box = boxes[place] = document.createElement('div'); box.className = `out out-${place}`; document.getElementById('overlay').append(box);
  }
  // messages stand under what is out at the top, the bar for sun and weather over what is out at the bottom
  const said = {}, say = (name, px) => { px = `${Math.round(px)}px`; if (said[name] !== px) document.documentElement.style.setProperty(name, said[name] = px); }; // each time the styles of the whole page
  const sizes = new ResizeObserver(() => { const end = boxes.top.getBoundingClientRect().bottom, rise = innerHeight - boxes.bottom.getBoundingClientRect().top; say('--out-end', end); say('--out-rise', rise); });
  for (const box of [boxes.top, boxes.bottom]) sizes.observe(box, { box: 'border-box' }); // with the room for the credit (style.css)

  function lay(place) {
    const now = standing(place, on), rows = [...boxes[place].children], before = new Map(rows.filter(el => !el.hidden).map(el => [el, el.offsetTop]));
    for (const el of rows) el.hidden = !now.includes(el.dataset.out);
    if (calm.matches) return;
    for (const [el, top] of before) if (!el.hidden && el.offsetTop !== top) el.animate({ translate: [`0 ${top - el.offsetTop}px`, '0 0'] }, { duration: GLIDE_MS, easing: 'ease-out' });
  }
  const held = el => el.matches(':has(:focus-visible)') || (mouse.matches && el.matches(':hover')); // a finger leaves its `hover` where it tapped
  function set(id, want) { if (on.has(id) === want) return; if (want) on.add(id); else on.delete(id); lay(OUT[id].place); }

  return {
    on: id => on.has(id),
    /** Put `el` in the row of `id`. It is off. */
    add(id, el) {
      const { place, order } = OUT[id], box = boxes[place]; el.dataset.out = id; el.hidden = true; els[id] = el;
      box.insertBefore(el, [...box.children].find(o => OUT[o.dataset.out].order > order) ?? null);
    },
    /** The thing is on or off now. One with a `linger` goes that long after it went off, and not while a pointer or the keyboard is on it. */
    show(id, want) {
      clearTimeout(timers[id]); const { linger } = OUT[id];
      if (want || !linger) { set(id, want); return; }
      const leave = () => { if (held(els[id])) timers[id] = setTimeout(leave, linger * 1000); else set(id, false); };
      timers[id] = setTimeout(leave, linger * 1000);
    },
  };
}
