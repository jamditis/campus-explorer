// Icon buttons say what they are. With a mouse, hovering one shows its name (a `title` from its accessible name, set
// the first time the pointer is over it). On touch, holding one shows its name in a small bubble under it; the tap
// that ends the hold does not press the button.
const HOLD_MS = 450; // how long a touch stays down before it is a hold
const MOVE_PX = 10; // a touch that moves this far is a drag, not a hold

// its aria-label, else its text pieces with a space between them ("Use my location" and its note are two spans)
function nameOf(b) {
  const label = b.getAttribute('aria-label');
  if (label) return label.trim();
  const parts = [], walk = b.ownerDocument.createTreeWalker(b, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) parts.push(walk.currentNode.nodeValue);
  return parts.join(' ').replace(/\s+/g, ' ').trim();
}
// an icon button: a picture, or one or two symbols for text (the map's ×, the route's ⋯), and no words, so about as
// wide as it is tall
const SYMBOLS = /^[^\p{L}\p{N}\s]{1,2}$/u;
const iconOnly = b => {
  const r = b.getBoundingClientRect();
  return (!!b.querySelector('svg') || SYMBOLS.test(b.textContent.trim())) && r.width > 0 && r.width <= r.height * 1.5;
};

export function startTips(doc = document) {
  const tip = doc.createElement('div');
  tip.className = 'tip'; tip.hidden = true; tip.setAttribute('aria-hidden', 'true'); // the name is already the button's
  doc.body.append(tip);
  let timer = 0, shown = false, swallow = null, x0 = 0, y0 = 0, id = null; // swallow: the held button, whose next click is the hold's; id: the holding finger
  const buttonOf = e => e.target.closest?.('button');
  const show = b => {
    tip.textContent = nameOf(b); tip.hidden = false; shown = true; swallow = b;
    const r = b.getBoundingClientRect(), half = tip.offsetWidth / 2, w = doc.documentElement.clientWidth;
    tip.style.left = `${Math.min(Math.max(r.left + r.width / 2, half + 8), w - half - 8)}px`;
    // under the button, or over it where the screen ends first (the About button at the bottom)
    const below = r.bottom + 6 + tip.offsetHeight <= doc.documentElement.clientHeight;
    tip.style.top = `${below ? r.bottom + 6 : r.top - 6 - tip.offsetHeight}px`;
  };
  const end = () => { clearTimeout(timer); timer = 0; if (shown) { tip.hidden = true; shown = false; } };
  doc.addEventListener('mouseover', e => { const b = buttonOf(e); if (b && !b.title && iconOnly(b)) b.title = nameOf(b); });
  doc.addEventListener('pointerdown', e => {
    // a second finger leaves the hold alone; a mouse or pen still ends it, so its own click goes through
    if ((timer || shown) && e.pointerType === 'touch' && e.pointerId !== id) return;
    end(); swallow = null; // a hold that sent no click (cancelled, or a phone that sends none) never swallows a later tap
    const b = buttonOf(e);
    if (e.pointerType !== 'touch' || !b || !iconOnly(b) || !nameOf(b)) return;
    x0 = e.clientX; y0 = e.clientY; id = e.pointerId;
    timer = setTimeout(() => show(b), HOLD_MS);
  });
  doc.addEventListener('pointermove', e => { if (e.pointerId === id && timer && !shown && Math.hypot(e.clientX - x0, e.clientY - y0) > MOVE_PX) end(); });
  doc.addEventListener('pointerup', e => { if (e.pointerId === id) end(); });
  doc.addEventListener('pointercancel', e => { if (e.pointerId === id) { end(); swallow = null; } }); // no click follows a cancelled touch
  // the held button's next click is the hold's; another finger's click, on it or elsewhere, leaves that one waiting
  doc.addEventListener('click', e => {
    if (!swallow || buttonOf(e) !== swallow || (e.pointerId > 0 && e.pointerId !== id)) return;
    swallow = null; e.preventDefault(); e.stopPropagation();
  }, true);
  doc.addEventListener('keydown', () => { swallow = null; }); // a key press is not the end of a hold
  doc.addEventListener('contextmenu', e => { if (timer || shown) e.preventDefault(); }); // no browser menu over the bubble
}
