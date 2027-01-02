// What the system of a phone does to the page: its Back closes what is open before it leaves the page, and its keyboard takes the lower part of the screen.
const MIN_KEYS = 80; // pixels: what is less than this is the bar of the browser, which comes and goes

/** Whether something is open that Escape closes. A dialog is not in it: the browser gives its Back to that one itself. */
export const isOpen = (app, $ = id => document.getElementById(id)) => document.body.classList.contains('menu-open') || document.body.classList.contains('holding') || !$('sky').hidden || !$('info').hidden
  || !!app.travelling || ['tour', 'film'].includes(app.view.owner);

/** How many pixels of the page's lower end the keyboard covers: `inner` the height of the page, `seen` the visualViewport. */
export const keyboardOver = (inner, seen) => { const under = Math.round(inner - seen.height - seen.offsetTop); return seen.scale > 1.01 || under < MIN_KEYS ? 0 : under; };

export function createPhone(app) {
  if (!matchMedia('(pointer: coarse)').matches) return;
  // ---- Back, where the browser has the event for it (Chrome on Android): the address is replaced and never pushed, so the history has no step to go back to ----
  if (window.CloseWatcher) {
    let watcher = null, byKey = false; // byKey: a real Escape is down, which the page has heard already
    const look = () => {
      if (!isOpen(app)) { watcher?.destroy(); watcher = null; return; }
      if (watcher) return;
      watcher = new CloseWatcher();
      watcher.onclose = () => { watcher = null; if (!byKey) (document.activeElement?.id === 'search' ? document.activeElement : document.body).dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', code: 'Escape', bubbles: true, cancelable: true })); look(); };
    };
    for (const type of ['keydown', 'keyup']) addEventListener(type, e => { if (e.isTrusted && e.key === 'Escape') byKey = type === 'keydown'; }, { capture: true });
    const seen = new MutationObserver(look); seen.observe(document.body, { attributeFilter: ['class'] }); for (const id of ['sky', 'info']) seen.observe(document.getElementById(id), { attributeFilter: ['hidden'] });
    app.on('view', look); app.on('travel', look); app.on('away', look); look();
  }
  // ---- the keyboard: `--keyboard` in the styles ----
  const view = window.visualViewport; if (!view) return;
  const put = () => document.documentElement.style.setProperty('--keyboard', `${keyboardOver(innerHeight, view)}px`);
  view.addEventListener('resize', put); view.addEventListener('scroll', put);
}
