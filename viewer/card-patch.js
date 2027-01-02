// The warm patch: a walker near a card that still lies outdoors gets a warm patch on the small map (hud.js), and the map rises where it is not out.
// Nothing says what it is. A card that was found gives none, and neither does one behind a door. Event `patch` { patch }: the one to show now, or null.
import { patchAt, patchOf } from './patch-math.js';
import { hasCard } from './cards-math.js';

export function createCardPatch(app) {
  const ids = new Map(app.cards.sets.flatMap(set => set.cards.map(c => [c.room, c.id]))); let of = null, patches = [], now = null;
  /** Of the rooms of this place: those outdoors with a card. */
  function places() {
    const rooms = app.smallRooms?.rooms ?? null;
    if (rooms !== of) { of = rooms; patches = (rooms ?? []).filter(r => r.open && r.card && ids.has(r.id)).map(r => ({ card: ids.get(r.id), ...patchOf(r.id, { x: r.card.at[0], z: r.card.at[2] }) })); }
    return patches.filter(p => !hasCard(app.cards.record, p.card));
  }
  function check() {
    const walks = app.state.mode === 'walk' && app.player.placed && !app.player.busy, next = walks && app.smallRooms ? patchAt(places(), app.player.position, now) : null;
    if (next?.id === now?.id) return;
    now = next; app.emit('patch', { patch: now });
  }
  for (const event of ['camera', 'mode', 'away', 'card', 'room']) app.on(event, check);
  app.cardPatch = { get now() { return now; } }; // for a small map that comes later than the first event
  check();
  return app.cardPatch;
}
