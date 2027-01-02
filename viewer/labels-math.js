// Pure helpers for place labels and the guided tour: priority, decluttering, fading, stop selection
// and caption text. No DOM and no three, so node --test can run them.

/** How much a kind of place matters when labels compete for room. */
export const KIND_WEIGHT = { building: 4, station: 4, landmark: 4, intersection: 4, sports: 2, parking: 1 };

/**
 * The guided tour of each place: its stops in visiting order. The names match the list of the place (viewer/places.json, `places` of
 * viewer/bloomfield.json). Each has its view in viewer/tour-view.js.
 */
export const TOURS = {
  montclair: [
    'Alexander Kasser Theater', 'Susan A. Cole Hall', 'College of Communication and Media',
    'Life Hall', 'Memorial Auditorium', 'Schmitt Hall', 'Dickson Hall', 'Feliciano School of Business',
    'Student Center', 'University Hall', 'Center for Environmental and Life Sciences', 'Blanton Hall',
    'Montclair State University Ice Arena', 'Yogi Berra Stadium', 'NJ Transit Deck',
  ],
  bloomfield: [
    'Bloomfield station', 'Six Points', 'Bloomfield Municipal Building', 'Westminster Arts Center', 'Seibert Hall', 'Sacred Heart Church',
    'Bloomfield Public Library', 'Bloomfield Town Green', 'Bloomfield Presbyterian Church', 'Bloomfield High School',
  ],
};

/**
 * The university's own short names for buildings whose full names do not fit a label. The label shows the short
 * name; the full name is its accessible name and tooltip, and a tap names it. Sources: montclair.edu (CCOM on the
 * college's pages and signs, as tools/places/build_rooms.py; CCIS, the School of Computing's building pages; CELS,
 * montclair.edu/csam/cels/).
 */
export const SHORT_NAMES = {
  'College of Communication and Media': 'CCOM',
  'Center for Computing and Information Science': 'CCIS',
  'Center for Environmental and Life Sciences': 'CELS',
};

/** The text a place's label shows: its short name where the university has one, else its full name. */
export function labelText(name) {
  return SHORT_NAMES[name] ?? name;
}

const KIND_TEXT = {
  building: 'Building', parking: 'Parking', sports: 'Sports', station: 'Station', landmark: 'Landmark', intersection: 'Intersection',
  room: 'Room', campus: 'Campus', address: 'Address', street: 'Street', corner: 'Corner',
  // what a building or a landmark is used for, where the place says so (`use`, tools/town/bloomfield/names.py)
  church: 'Church', college: 'College building', school: 'School', library: 'Library', townhall: 'Town hall', firehouse: 'Fire station', park: 'Park',
  university: 'University building', theater: 'Theater', rink: 'Ice rink', residence: 'Residence hall',
};
/** The use of a building that the map says by its tags. */
const useOf = ({ amenity, leisure, building } = {}) => (amenity === 'theatre' ? 'theater' : leisure === 'ice_rink' ? 'rink' : { dormitory: 'residence', university: 'university' }[building]);
/** What a place is, in words: its use where that is known, else its kind. */
export const kindOf = place => KIND_TEXT[place?.use ?? useOf(place?.tags)] ?? KIND_TEXT[place?.kind] ?? '';

/**
 * Label priority: kind weight x footprint size x nearness. Bigger is more important.
 * The square root keeps a huge lot from beating a nearby hall on size alone.
 */
export function labelPriority(kind, r, distance) {
  const w = KIND_WEIGHT[kind] ?? 1;
  const size = Math.sqrt(Math.max(4, Number.isFinite(r) ? r : 0));
  const near = 1 / (1 + Math.max(0, distance) / 250);
  return w * size * near;
}

/**
 * Opacity for a label `distance` metres from the camera: full up to `near`, none beyond `far`.
 */
export function distanceOpacity(distance, near = 800, far = 1400) {
  if (!(distance < far)) return 0;
  if (distance <= near) return 1;
  return 1 - (distance - near) / (far - near);
}

/**
 * How far place labels reach in a camera mode: `far` hides them, `fadeFrom` starts the fade. From the
 * air a label 1.4 km off sits over the place it names. At eye level (walk) the same label floats over
 * the lawn and the trees in front of the place, which the walker cannot see (leaves do not block the
 * view rays), so walk reaches 250 m: about the farthest a building shows between the campus trees.
 * From the air the reach is 1400 m, and more in a view that stands farther from its middle than that:
 * the campus overview stands 1.4 km from the middle of the campus.
 */
export function labelReach(mode, range = 0) {
  if (mode === 'walk') return { far: 250, fadeFrom: 150 };
  const far = Math.max(1400, range * 1.6); // range: the eye's distance to what it looks at, so a view from far off has its names
  return { far, fadeFrom: far * 4 / 7 };
}

/** Whether a place of `kind` may show at `distance` metres. Parking only shows close up, never beyond `far`. */
export function inRange(kind, distance, { far = 1400, parking = 350, minimum = 0 } = {}) {
  if (!(distance >= minimum)) return false;
  return distance <= (kind === 'parking' ? Math.min(parking, far) : far);
}

function overlaps(a, b, pad) {
  return a.x < b.x + b.w + pad && b.x < a.x + a.w + pad && a.y < b.y + b.h + pad && b.y < a.y + a.h + pad;
}

/**
 * Greedy declutter. `items` are { x, y, w, h, priority, forced } boxes in screen pixels (x, y top left).
 * Forced items go first and always show; the rest are taken by priority, skipping any that would
 * overlap one already placed, until `max` are shown. Non-forced items that overlap a `blocked` box
 * (screen areas covered by the interface) are skipped too. Returns the indices shown, in placing order.
 */
export function declutter(items, { max = Infinity, pad = 2, blocked = [] } = {}) {
  const order = items.map((_, i) => i).sort((a, b) => (items[b].forced ? 1 : 0) - (items[a].forced ? 1 : 0)
    || items[b].priority - items[a].priority);
  const placed = [];
  for (const i of order) {
    const it = items[i];
    if (!it.forced && placed.length >= max) break;
    if (!it.forced && (placed.some(j => overlaps(items[j], it, pad)) || blocked.some(b => overlaps(b, it, 0)))) continue;
    placed.push(i);
  }
  return placed;
}

/**
 * Where a label of w by h stands whose own place { x, y } lies outside the view or under the interface: in the view,
 * beside each `blocked` box where the width has room for it, else below it.
 */
export function heldIn({ x, y, w, h }, { width, height, blocked = [], pad = 8 }) {
  const at = { x: Math.max(pad, Math.min(width - w - pad, x)), y: Math.max(pad, Math.min(height - h - pad, y)), w, h };
  for (const b of [...blocked].sort((a, b) => a.y - b.y)) {
    if (!overlaps(b, at, pad)) continue;
    const beside = Math.max(at.x, b.x + b.w + pad);
    if (beside + w + pad <= width) at.x = beside; else at.y = b.y + b.h + pad;
  }
  return { x: at.x, y: at.y };
}

/** Tour stops: the places named in `names`, in that order, skipping names that are missing. */
export function selectStops(places, names) {
  if (!Array.isArray(places)) return [];
  const byName = new Map();
  for (const p of places) if (p && typeof p.name === 'string' && !byName.has(p.name)) byName.set(p.name, p);
  return names.map(n => byName.get(n)).filter(Boolean);
}

/**
 * Caption text for a tour stop: the name, what it is and when it was built or opened, where the place has that with its source (`built`, `opened`)
 * or OpenStreetMap has a start_date.
 */
export function tourCaption(place, index, count) {
  const details = [kindOf(place)].filter(Boolean);
  const start = place?.built?.year ?? place?.tags?.start_date;
  if (typeof start === 'string' && start.trim()) details.push(`Built ${start.trim()}`);
  else if (place?.opened) details.push(`Opened ${place.opened.year}`);
  return { title: place?.name ?? '', counter: `${index + 1} of ${count}`, details };
}

/**
 * Camera offset for a tour stop, framed like app.goToPlace but looking from the south-west.
 * Returns { dx, dy, dz } to add to the target. Viewer axes: +x east, -z grid north, so south-west is (-x, +z).
 */
export function southWestOffset(r) {
  const dist = Math.max(70, (r || 20) * 2.4);
  const h = dist * 0.8 / Math.SQRT2;
  return { dx: -h, dy: dist * 0.6, dz: h };
}
