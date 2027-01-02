// The cards that the visitor picked up, as a loose pile, the newest first. Its button stands beside Sound at the top of the menu once there is one. A card in it opens again in the hand.
export function createCardStack({ pick, opened }) {
  const button = document.getElementById('cards-open'), box = document.createElement('dialog'), list = document.createElement('ul'), shut = Object.assign(document.createElement('button'), { type: 'button', className: 'icon card', title: 'Close (Esc)', ariaLabel: 'Close' });
  box.id = 'card-stack'; box.ariaLabel = 'Your cards'; shut.innerHTML = '<svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true"><path d="M5 5l10 10M15 5L5 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
  box.append(list, shut); document.body.append(box);
  let drawn = [];

  /** `found`: the cards, newest first, each { id, title, draw }: `draw(canvas)` paints its front. */
  function show(found) {
    button.hidden = !found.length; drawn = found; if (!found.length && box.open) box.close(); else if (box.open) lay();
  }
  function lay() {
    list.replaceChildren(...drawn.map(({ id, title, draw }) => {
      const li = document.createElement('li'), b = Object.assign(document.createElement('button'), { type: 'button', ariaLabel: title }), canvas = document.createElement('canvas');
      b.dataset.card = id; b.append(canvas); b.addEventListener('click', () => { box.close(); pick(id); }); li.append(b); draw(canvas); return li;
    }));
  }
  /** `at`: the id of the card to have the keyboard, the one that was just put back. */
  function open(at = null) { if (!drawn.length || box.open) return; opened(); lay(); box.showModal(); (at && list.querySelector(`[data-card="${CSS.escape(at)}"]`) || list.querySelector('button')).focus(); }
  button.addEventListener('click', () => open()); shut.addEventListener('click', () => box.close());
  box.addEventListener('click', e => { if (e.target === box || e.target === list) box.close(); });
  return { show, open };
}
