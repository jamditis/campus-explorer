// A found card, large on the screen: a ticket with its picture and name, and its back with the facts, the story, the sources and the day it was found as a stamp.
// The walk goes on behind it. A click, a tap, Enter, Space or E turns it; Escape, the X or walking on (cards.js) closes it.
import { INK, PAPER, SECOND } from './card-art.js';
import { DISPLAY, TEXT } from './card-type.js';
import { nameSize } from './cards-math.js';

const el = (tag, cls, text = '') => Object.assign(document.createElement(tag), { className: cls, textContent: text });
const icon = d => `<svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true"><path d="${d}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const shape = d => `<svg viewBox="0 0 24 24" class="ticket-icon" aria-hidden="true"><path d="${d}" fill="currentColor" fill-rule="evenodd"/></svg>`;
const button = (label, d) => { const b = el('button', 'icon card'); b.type = 'button'; b.title = b.ariaLabel = label; b.innerHTML = icon(d); return b; };

const SCROLL_KEYS = new Set(['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'PageUp', 'PageDown', 'Home', 'End']);

export function createCardView() {
  const root = el('div', ''); root.id = 'card-view'; root.hidden = true; root.setAttribute('role', 'dialog');
  for (const [k, v] of Object.entries({ paper: PAPER, ink: INK, second: SECOND, text: TEXT, display: DISPLAY })) root.style.setProperty(`--ticket-${k}`, v);
  const flip = el('div', 'card-flip'), front = el('div', 'card-face'), back = el('div', 'card-face card-back'), tools = el('div', 'card-tools');
  const turnBtn = button('Turn the card over (E)', 'M4 10a6 6 0 0 1 10.5-4M16 10a6 6 0 0 1-10.5 4M14.5 2.5V6H11M5.5 17.5V14H9'), closeBtn = button('Close (Esc)', 'M5 5l10 10M15 5L5 15');
  flip.append(front, back); tools.append(turnBtn, closeBtn); root.append(flip, tools); document.body.append(root);
  let done = null, from = null;

  function turn(over = !flip.classList.contains('over')) { flip.classList.toggle('over', over); front.inert = over; back.inert = !over; }
  /** One side of the ticket: what stands in its frame, then its stub. Larger type than fits scrolls in the frame. */
  function side(face, frame, stub) {
    const ticket = el('div', 'ticket'), inner = el('div', 'ticket-frame'), foot = el('div', 'ticket-stub');
    inner.append(...frame); foot.append(...stub); ticket.append(inner, foot); face.replaceChildren(ticket);
  }
  const head = card => { const row = el('p', 'ticket-head'); row.append(el('span', '', card.place), el('span', 'ticket-number', `No. ${card.number}`)); return row; };
  const name = (card, most) => { const h = el('h2', '', card.title); h.style.fontSize = `${Math.min(most, nameSize(card.title))}em`; return h; };
  const link = ({ url }, text) => Object.assign(el('a', '', text), { href: url, target: '_blank', rel: 'noopener' });
  /** A side that scrolls takes the keyboard. */
  const reach = () => { for (const f of root.querySelectorAll('.ticket-frame')) if (f.scrollHeight > f.clientHeight + 1) f.tabIndex = 0; else f.removeAttribute('tabindex'); };
  new ResizeObserver(reach).observe(flip);
  /** `picture`: the address of the card's picture; `day`: when it was found (YYYY-MM-DD); `focus`: the visitor asked for it, so the keyboard goes there; `closed` runs once at its end. */
  function open({ card, set, picture, day, focus = false, closed = null }) {
    close(); done = closed; from = focus ? document.activeElement : null;
    const art = Object.assign(el('img', 'ticket-picture'), { src: picture, alt: card.picture.alt }), kind = el('p', 'ticket-kind'), last = el('div', 'ticket-last');
    kind.innerHTML = shape(card.kind.icon); kind.append(`${card.kind.name} · ${card.of}`);
    last.append(el('span', '', card.year), el('span', 'ticket-small', card.picture.credit));
    side(front, [head(card), name(card, 3), art, el('p', '', card.what), kind], [el('span', 'ticket-sign'), last]); front.querySelector('.ticket-sign').innerHTML = shape(set.sign);
    const facts = el('dl', ''), sources = el('p', 'ticket-small', 'Sources: '), drew = el('p', 'ticket-small', 'Picture: '), { title, author, license, changes } = card.picture;
    for (const [label, value] of card.facts) { const row = el('div', ''); row.append(el('dt', '', label), el('dd', '', value)); facts.append(row); }
    card.sources.forEach((s, i) => sources.append(i ? ', ' : '', link(s, s.name)));
    drew.append(link(card.picture, title), ` by ${author}. ${license}.${changes ? ` ${changes}` : ''}`);
    const [y, m, d] = (day ?? '').split('-').map(Number), found = y && new Date(y, m - 1, d), stamp = el('p', 'ticket-stamp');
    if (found) stamp.append(el('b', '', `${found.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })} `), el('span', '', String(y)));
    side(back, [head(card), name(card, 1.7), facts, el('p', '', card.text), ...(card.note ? [el('p', 'ticket-small', card.note)] : []), sources, drew], [el('span', '', found ? 'You found this card' : ''), ...(found ? [stamp] : [])]);
    root.ariaLabel = card.title; turn(false); root.hidden = false; reach(); free();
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
    if (SCROLL_KEYS.has(e.code) && flip.contains(e.target)) { e.stopPropagation(); return; } // they scroll the card, and do not walk
    const own = e.target.closest?.('button, a'); // which has its own Enter and Space
    if (e.key === 'Escape') close(); else if (e.code === 'KeyE' || (!own && (e.code === 'Enter' || e.code === 'Space'))) { if (!e.repeat) turn(); e.preventDefault(); } else return;
    e.stopPropagation();
  }, { capture: true });
  return { open, close, get shown() { return !root.hidden; } };
}
