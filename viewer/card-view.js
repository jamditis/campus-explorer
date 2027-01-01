// A found card, large on the screen: the picture side first, and its back with the words, the sources and the day it was found.
// The walk goes on behind it. A click, a tap, Enter, Space or E turns it; Escape, the X or walking on (cards.js) closes it.
import { drawCard } from './card-art.js';

const el = (tag, cls, text = '') => Object.assign(document.createElement(tag), { className: cls, textContent: text });
const icon = d => `<svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true"><path d="${d}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const button = (label, d) => { const b = el('button', 'icon card'); b.type = 'button'; b.title = b.ariaLabel = label; b.innerHTML = icon(d); return b; };

const SCROLL_KEYS = new Set(['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'PageUp', 'PageDown', 'Home', 'End']);

export function createCardView() {
  const root = el('div', ''); root.id = 'card-view'; root.hidden = true; root.setAttribute('role', 'dialog');
  const flip = el('div', 'card-flip'), front = el('div', 'card-face'), back = el('div', 'card-face card-back'), tools = el('div', 'card-tools');
  const turnBtn = button('Turn the card over (E)', 'M4 10a6 6 0 0 1 10.5-4M16 10a6 6 0 0 1-10.5 4M14.5 2.5V6H11M5.5 17.5V14H9'), closeBtn = button('Close (Esc)', 'M5 5l10 10M15 5L5 15');
  flip.append(front, back); tools.append(turnBtn, closeBtn); root.append(flip, tools); document.body.append(root);
  let done = null, from = null;

  function turn(over = !flip.classList.contains('over')) { flip.classList.toggle('over', over); front.inert = over; back.inert = !over; }
  /** `day`: when it was found (YYYY-MM-DD); `focus`: the visitor asked for it, so the keyboard goes there; `closed` runs once at its end. */
  function open({ card, set, day, focus = false, closed = null }) {
    close(); done = closed; from = focus ? document.activeElement : null;
    const face = drawCard(card, set.colour, 1.5); face.setAttribute('role', 'img'); face.ariaLabel = card.title; front.replaceChildren(face);
    const from_ = el('p', 'card-sources', 'Sources: ');
    card.sources.forEach(({ name, url }, i) => { const a = Object.assign(el('a', '', name), { href: url, target: '_blank', rel: 'noopener' }); from_.append(i ? ', ' : '', a); });
    const [y, m, d] = (day ?? '').split('-').map(Number), when = y ? new Date(y, m - 1, d).toLocaleDateString('en-US', { dateStyle: 'long' }) : '';
    back.style.borderColor = set.colour;
    back.replaceChildren(el('h2', '', card.title), el('p', '', card.text), ...[card.when, card.note].filter(Boolean).map(t => el('p', '', t)), from_, ...(when ? [el('p', 'card-day', `Found ${when}`)] : []));
    back.scrollTop = 0; root.ariaLabel = card.title; turn(false); root.hidden = false; free();
    if (focus) turnBtn.focus({ preventScroll: true });
  }
  function close() {
    if (root.hidden) return;
    const had = root.contains(document.activeElement), then = done; root.hidden = true; done = null;
    if (had) { document.activeElement.blur(); if (from?.isConnected && from.offsetParent !== null) from.focus({ preventScroll: true }); }
    then?.();
  }
  const free = () => { if (!root.hidden && document.pointerLockElement) document.exitPointerLock(); }; // the mouse is for the card now

  document.addEventListener('pointerlockchange', free);
  flip.addEventListener('click', e => { if (!e.target.closest('a') && !String(getSelection())) turn(); });
  turnBtn.addEventListener('click', () => turn()); closeBtn.addEventListener('click', close);
  addEventListener('keydown', e => {
    if (root.hidden || e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.('input, textarea, select, [contenteditable], dialog')) return;
    if (SCROLL_KEYS.has(e.code) && back.contains(e.target)) { e.stopPropagation(); return; } // they scroll the back, and do not walk
    const own = e.target.closest?.('button, a'); // which has its own Enter and Space
    if (e.key === 'Escape') close(); else if (e.code === 'KeyE' || (!own && (e.code === 'Enter' || e.code === 'Space'))) { if (!e.repeat) turn(); e.preventDefault(); } else return;
    e.stopPropagation();
  }, { capture: true });
  return { open, close, get shown() { return !root.hidden; } };
}
