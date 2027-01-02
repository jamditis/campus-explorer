// The menu, drawn from the one list of controls (controls.js): its buttons, its keys and their lines in the help.
import { CONTROLS, controlOf, tip } from './controls.js';

const $ = id => document.getElementById(id);
const svg = (box, size, more, lines) => `<svg viewBox="0 0 ${box} ${box}" width="${size}" height="${size}" aria-hidden="true" fill="none" stroke-linecap="round" stroke-linejoin="round"${more}>${lines}</svg>`;
const art = ({ id, icon, picture }) => (picture ? `<img src="./viewer/walker-${id}.webp" width="48" height="48" alt="">` : icon ? svg(24, 20, ' stroke="currentColor" stroke-width="1.8"', icon) : '');

/**
 * Fill the groups of the menu (index.html: `#menu-<part>`) and listen for the keys. The button of a control is `#do-<id>`.
 * @param act what each control does, by its id: called with the key's event, or with none after a press
 */
export function createMenu(app, act) {
  const button = id => $(`do-${id}`);
  const place = () => app.away ?? 'montclair', has = c => !c.places || c.places.includes(place()), lines = new Map();
  /** Show a control as on or off: pressed, or what it opens as open. */
  function set(id, on) {
    const b = button(id), { opens } = CONTROLS.find(c => c.id === id);
    b.setAttribute(opens ? 'aria-expanded' : 'aria-pressed', !!on); b.classList.toggle('active', !!on);
  }

  const keys = [];
  for (const c of CONTROLS) {
    if (c.part) {
      const b = Object.assign(document.createElement('button'), { type: 'button', id: `do-${c.id}`, innerHTML: `${art(c)}<span>${c.words}</span>` });
      if (c.shown) b.title = tip(c);
      b.onclick = () => act[c.id]();
      if (c.opens) b.setAttribute('aria-controls', c.opens);
      $(`menu-${c.part}`).append(b);
      if (c.state || c.opens || ['mode', 'figure', 'place'].includes(c.part)) set(c.id, false);
    }
    if (c.state) app.on(c.state[0], e => set(c.id, e[c.state[1]]));
    if (c.note) {
      const small = document.createElement('small'); button(c.id).append(small);
      app.on(c.note[0], e => { const t = e[c.note[1]]; if (small.textContent !== t) small.textContent = t; });
    }
    if (c.key) {
      const dt = document.createElement('dt'), dd = document.createElement('dd');
      dt.textContent = c.shown; dd.textContent = c.help ?? c.words; keys.push(dt, dd); lines.set(c, [dt, dd]);
    }
  }
  $('help-keys').prepend(...keys); // before Esc, which has no row: each tool listens for it itself
  const some = CONTROLS.filter(c => c.part && (c.modes || c.places));
  function show() {
    for (const c of some) button(c.id).hidden = !has(c) || !!c.modes && !c.modes.includes(app.state.mode);
    for (const [c, line] of lines) for (const el of line) el.hidden = !has(c);
    for (const part of new Set(some.map(c => c.part))) { const g = $(`menu-${part}`); g.hidden = [...g.children].every(b => b.hidden); }
  }
  app.on('mode', show); app.on('away', show);
  addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target;
    if (t instanceof HTMLElement && (t.isContentEditable || ['INPUT', 'SELECT', 'TEXTAREA'].includes(t.tagName))) return;
    if ($('help-dialog').open) return;
    const c = controlOf(e); if (!c || !has(c) || e.repeat && !c.repeats) return;
    act[c.id](e); e.preventDefault();
  });

  return { button, set };
}
