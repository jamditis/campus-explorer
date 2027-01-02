// The page's part of a card in the hand (card-held.js draws it): the place where it lies, its two buttons, and the text of its back, which
// card-held.js lays on the card in each picture. A click, a tap, Enter, Space or E turns it; Escape, the X, a click beside it or walking on (cards.js) puts it away.
import { INK, SECOND } from './card-art.js';
import { DISPLAY, TEXT } from './card-type.js';
import { nameSize } from './cards-math.js';

const el = (tag, cls, text = '') => Object.assign(document.createElement(tag), { className: cls, textContent: text });
const icon = d => `<svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true"><path d="${d}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const button = (label, d) => { const b = el('button', 'icon card'); b.type = 'button'; b.title = b.ariaLabel = label; b.innerHTML = icon(d); return b; };

const SCROLL_KEYS = new Set(['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'PageUp', 'PageDown', 'Home', 'End']);
/** How far a key scrolls a text of `all` px in a frame of `frame` px. Pure. */
export const scrollBy = (code, frame, all) => ({ ArrowDown: 40, ArrowUp: -40, PageDown: frame * 0.9, PageUp: -frame * 0.9, End: all, Home: -all })[code] ?? 0;
const LEAST = 0.82;   // of the reader's own text size: smaller the type of a back does not go
const PHONE_LEAN = 25; // degrees that a phone is turned for the whole lean of the card

export function createCardView(app, held) {
  const root = el('div', ''); root.id = 'card-view'; root.hidden = root.inert = true; root.setAttribute('role', 'dialog');
  for (const [k, v] of Object.entries({ ink: INK, second: SECOND, text: TEXT, display: DISPLAY })) root.style.setProperty(`--ticket-${k}`, v);
  const place = el('div', 'card-place'), front = el('div', 'sr-only'), back = el('div', 'ticket'), tools = el('div', 'card-tools');
  const turnBtn = button('Turn the card over (E)', 'M4 10a6 6 0 0 1 10.5-4M16 10a6 6 0 0 1-10.5 4M14.5 2.5V6H11M5.5 17.5V14H9'), closeBtn = button('Put the card away (Esc)', 'M5 5l10 10M15 5L5 15');
  place.append(front, back); tools.append(turnBtn, closeBtn); root.append(place, tools); document.body.append(root);
  let up = false, done = null, from = null, over = false, level = null; // up: a card is in the hand. Not read from `inert`, which the loading cover sets too (ui.js cover)

  const rect = () => { const r = place.getBoundingClientRect(); return { left: r.left, top: r.top, width: r.width, height: r.height }; };
  function turn(to = !over) { over = to; root.classList.toggle('over', over); front.inert = over; back.inert = !over; held.turn(over); }
  const head = card => { const row = el('p', 'ticket-head'); row.append(el('span', '', card.place), el('span', 'ticket-number', `No. ${card.number}`)); return row; };
  const name = card => { const h = el('h2', '', card.title); h.style.fontSize = `${Math.min(1.7, nameSize(card.title))}em`; return h; };
  const link = ({ url }, text) => Object.assign(el('a', '', text), { href: url, target: '_blank', rel: 'noopener' });
  /** The type of a long back goes down to LEAST, so that all of it is in the frame. A back that is longer even so scrolls: then it takes the keyboard. */
  const reach = () => {
    const f = back.firstElementChild, long = () => f.scrollHeight > f.clientHeight + 1; back.style.fontSize = '';
    const least = LEAST * parseFloat(getComputedStyle(document.documentElement).fontSize); let size = parseFloat(getComputedStyle(back).fontSize);
    while (long() && size > least) back.style.fontSize = `${size = Math.max(least, size - 0.5)}px`;
    if (long()) f.tabIndex = 0; else f.removeAttribute('tabindex');
  };
  new ResizeObserver(() => { if (root.hidden) return; held.place(rect()); reach(); }).observe(place);
  addEventListener('resize', () => { if (!root.hidden) held.place(rect()); }); // the window moved round a card of the same size

  function write({ card, day }) {
    front.replaceChildren(el('h2', '', card.title), el('p', '', card.picture.alt), el('p', '', card.what), el('p', '', `${card.kind.name}, ${card.of}, ${card.year}`));
    const frame = el('div', 'ticket-frame'), stub = el('div', 'ticket-stub'), facts = el('dl', ''), sources = el('p', 'ticket-small', 'Sources: '), drew = el('p', 'ticket-small', 'Picture: '), { title, author, license, changes } = card.picture;
    for (const [label, value] of card.facts) { const row = el('div', ''); row.append(el('dt', '', label), el('dd', '', value)); facts.append(row); }
    card.sources.forEach((s, i) => sources.append(i ? ', ' : '', link(s, s.name)));
    drew.append(link(card.picture, title), ` by ${author}. ${license}.${changes ? ` ${changes}` : ''}`);
    const [y, m, d] = (day ?? '').split('-').map(Number), found = y && new Date(y, m - 1, d), stamp = el('p', 'ticket-stamp');
    if (found) { stamp.append(el('b', '', `${found.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })} `), el('span', '', String(y))); stub.append(el('span', '', 'You found this card'), stamp); }
    frame.append(head(card), name(card), facts, el('p', '', card.text), sources, drew); back.replaceChildren(frame, stub);
    root.ariaLabel = card.title;
  }
  /** `pictures`: { front, back, mesh } for card-held.js; `day`: when it was found (YYYY-MM-DD); `closed` runs once at its end. */
  function open({ card, day, pictures, closed = null }) {
    close({ atOnce: true }); done = closed; from = document.activeElement; over = false; level = null; write({ card, day });
    up = true; root.hidden = root.inert = false; reach(); document.body.classList.add('holding'); held.open({ ...pictures, rect: rect(), written: back }); turn(false); free(); turnBtn.focus({ preventScroll: true });
  }
  /** The page's part is `inert` from here on, and `hidden` once the card is gone: on its way out it keeps its text. */
  function close({ atOnce = false } = {}) {
    if (!up) return;
    const had = root.contains(document.activeElement), then = done; up = false; root.inert = true; done = null;
    if (had) { document.activeElement.blur(); if (from?.isConnected && from.offsetParent !== null) from.focus({ preventScroll: true }); }
    held.close({ atOnce, then: () => { if (!up) { root.hidden = true; document.body.classList.remove('holding'); } then?.(); } });
  }
  const free = () => { if (up && document.pointerLockElement) document.exitPointerLock(); }; // the mouse is for the card now

  app.canvas.addEventListener('webglcontextrestored', () => close({ atOnce: true })); // the picture behind the card is lost with the context
  document.addEventListener('pointerlockchange', free);
  for (const [type, on] of [['pointerdown', true], ['keydown', false]]) addEventListener(type, () => document.body.classList.toggle('tapped', on), { capture: true }); // who taps needs no ring round the button that has the keyboard
  root.addEventListener('pointermove', e => { const r = rect(); held.lean((e.clientX - r.left - r.width / 2) / r.width, (e.clientY - r.top - r.height / 2) / r.height); });
  addEventListener('deviceorientation', e => { // it comes where the phone gives it unasked, or has been allowed to for the compass
    if (!up || e.beta === null) return;
    level ??= { b: e.beta, g: e.gamma }; held.lean((e.gamma - level.g) / PHONE_LEAN, (e.beta - level.b) / PHONE_LEAN);
  });
  root.addEventListener('click', e => { if (e.target === root) close(); });
  place.addEventListener('click', e => { if (!e.target.closest('a') && !String(getSelection())) turn(); });
  turnBtn.addEventListener('click', () => turn()); closeBtn.addEventListener('click', () => close());
  addEventListener('keydown', e => {
    if (!up || e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.('input, textarea, select, [contenteditable], dialog')) return;
    if (SCROLL_KEYS.has(e.code) && over) { // they scroll a text that is longer than its frame, wherever the keyboard is, and do not walk
      const f = back.firstElementChild; if (back.contains(e.target)) { e.stopPropagation(); return; }
      if (f.tabIndex === 0) { f.scrollTop += scrollBy(e.code, f.clientHeight, f.scrollHeight); e.preventDefault(); e.stopPropagation(); return; }
    }
    const own = e.target.closest?.('button, a'); // which has its own Enter and Space. Escape is stopped here, or it would close the pile that opens again after this
    if (e.key === 'Escape') { e.preventDefault(); close(); } else if (e.code === 'KeyE' || (!own && (e.code === 'Enter' || e.code === 'Space'))) { if (!e.repeat) turn(); e.preventDefault(); } else return;
    e.stopPropagation();
  }, { capture: true });
  return { open, close, get shown() { return up; } };
}
