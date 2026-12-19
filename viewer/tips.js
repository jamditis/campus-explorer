// Icon buttons say what they are. With a mouse, hovering one shows its name (a `title` from its accessible name, set
// the first time the pointer is over it). On touch, holding one shows its name in a small bubble under it; the tap
// that ends the hold does not press the button.
const HOLD_MS = 450; // how long a touch stays down before it is a hold
const MOVE_PX = 10; // a touch that moves this far is a drag, not a hold

const nameOf = b => (b.getAttribute('aria-label') || b.textContent).replace(/\s+/g, ' ').trim();
// an icon button: a picture and no text beside it, so about as wide as it is tall
const iconOnly = b => { const r = b.getBoundingClientRect(); return !!b.querySelector('svg') && r.width > 0 && r.width <= r.height * 1.5; };

export function startTips(doc = document) {
  const tip = doc.createElement('div');
  tip.className = 'tip'; tip.hidden = true; tip.setAttribute('aria-hidden', 'true'); // the name is already the button's
  doc.body.append(tip);
  let timer = 0, shown = false, swallow = false, x0 = 0, y0 = 0;
  const buttonOf = e => e.target.closest?.('button');
  const show = b => {
    tip.textContent = nameOf(b); tip.hidden = false; shown = swallow = true;
    const r = b.getBoundingClientRect(), half = tip.offsetWidth / 2, w = doc.documentElement.clientWidth;
    tip.style.left = `${Math.min(Math.max(r.left + r.width / 2, half + 8), w - half - 8)}px`;
    tip.style.top = `${r.bottom + 6}px`;
  };
  const end = () => { clearTimeout(timer); timer = 0; if (shown) { tip.hidden = true; shown = false; } };
  doc.addEventListener('mouseover', e => { const b = buttonOf(e); if (b && !b.title && iconOnly(b)) b.title = nameOf(b); });
  doc.addEventListener('pointerdown', e => {
    end(); swallow = false; // a hold the browser cancelled sends no click: never swallow a later tap
    const b = buttonOf(e);
    if (e.pointerType !== 'touch' || !b || !iconOnly(b) || !nameOf(b)) return;
    x0 = e.clientX; y0 = e.clientY;
    timer = setTimeout(() => show(b), HOLD_MS);
  });
  doc.addEventListener('pointermove', e => { if (timer && !shown && Math.hypot(e.clientX - x0, e.clientY - y0) > MOVE_PX) end(); });
  doc.addEventListener('pointerup', end);
  doc.addEventListener('pointercancel', end);
  doc.addEventListener('click', e => { if (swallow) { swallow = false; e.preventDefault(); e.stopPropagation(); } }, true);
  doc.addEventListener('contextmenu', e => { if (timer || shown) e.preventDefault(); }); // no browser menu over the bubble
}
