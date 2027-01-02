// Which of the things that come out stand on the view now: no page, no three.js (tests/out.test.mjs). viewer/out.js moves them.

/**
 * One row for each thing that comes out while it is on, and leaves when it is not. A new one is a row, and its module says when it is on (app.out).
 * `place`: where it stands; `order`: how important it is there, the first first; `linger`: seconds it stays after it went off (2 is a guess: no signal says when a visitor has read it), for
 * a thing that shows a moment of the view and has no end of its own
 */
export const OUT = {
  way: { place: 'top', order: 1 },       // the next step of the directions
  follow: { place: 'top', order: 2 },    // the visitor's own position leads the view
  measure: { place: 'top', order: 3 },
  compass: { place: 'top', order: 4, linger: 2 },
  tour: { place: 'bottom', order: 1 },
};
/** How many stand in a place at once: the others wait until one goes. */
export const ROOM = { top: 2, bottom: 1 };

/** The ids that stand in `place`, the most important first, of those that are `on`. */
export function standing(place, on, rows = OUT) {
  return Object.keys(rows).filter(id => rows[id].place === place && on.has(id)).sort((a, b) => rows[a].order - rows[b].order).slice(0, ROOM[place]);
}
