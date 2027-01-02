// Pure. The cards that a walker can find (viewer/cards.js, data in viewer/cards.json): their list, what is saved of them
// on this device, when one can be picked up, and how it shines and sounds.

/** The saved record's place in localStorage. Its form: {"v":1,"found":{"<card id>":"2027-01-03"}}. */
export const KEY = 'campus-cards';
/** Metres from a card to the walker's eye at which it can be picked up, when they look its way; and the cosine of how far it may be from the middle of the view. */
export const FOUND_AT = 2.2, FACING = 0.6;
/** Metres from a walker's eye within which specks rise from a card, within which a card that lies in sight turns the character's head, within which it is heard, and within which light runs over it. */
export const SENSED_AT = 25, NOTICED_AT = 12, HEARD_AT = 15, GLINT_AT = 3;
/** Metres over a card, or before one that hangs, so that a line to it meets one that lies flat. */
export const RAISED = 0.06;
/**
 * The line that says whether a walker sees the card at `at` from `eye` (both { x, y, z }): { from, dir, far }. It runs from the card to the eye, because to a walker
 * a bench is one solid box up to the top of its back, and a ray that begins in a box leaves it freely. `front`: the way out of the wall that a card hangs on. Its line
 * begins that way off it, clear of its tack.
 */
export function sightLine(at, eye, front = { x: 0, y: 1, z: 0 }) {
  const from = { x: at.x + front.x * RAISED, y: at.y + front.y * RAISED, z: at.z + front.z * RAISED }, d = [eye.x - from.x, eye.y - from.y, eye.z - from.z], far = Math.hypot(...d) || 1;
  return { from, dir: { x: d[0] / far, y: d[1] / far, z: d[2] / far }, far };
}
/** A glint lasts `GLINT` seconds, once in `EVERY`. */
export const GLINT = 1.8, EVERY = 6;
/** The specks of a card: how many rise over it, metres they rise, seconds that one takes, and a speck's width on the screen in CSS pixels, the same at any
 * distance: at 15 m the column is still about 90 pixels high on a phone, over the back of a bench. */
export const MOTES = 22, MOTE_HIGH = 2.2, MOTE_SECONDS = 5, MOTE_PX = 11;
/** And how many drift loose round it, up to so many metres away: a phone's view is narrow, and a walker passes some cards 8 m to the side of it. They lie
 * all round the card, thicker near it, so they say that something is near and not where. */
export const STRAYS = 26, STRAY_FAR = 6.5;
/** Speck `i` of MOTES + STRAYS after `t` seconds: [x, y, z] metres from the card and its strength (0 to 1). One of the first rises on a widening turn and fades
 * in and out; a stray goes slowly round the card and bobs. */
export function moteAt(i, t) {
  if (i >= MOTES) {
    const j = i - MOTES, out = 1 + (STRAY_FAR - 1) * (j + 0.5) / STRAYS, turn = j * 2.4 + t * (j % 2 ? 0.07 : -0.07);
    return [Math.cos(turn) * out, 0.5 + 1.3 * ((j * 0.618) % 1) + 0.2 * Math.sin(t * 0.9 + j), Math.sin(turn) * out, 0.75 + 0.25 * Math.sin(t * 1.7 + j * 2)];
  }
  const k = (t / MOTE_SECONDS + i / MOTES) % 1, turn = i * 2.4 + t * 0.7, out = 0.08 + 0.45 * k * (0.4 + 0.6 * ((i * 7) % MOTES) / MOTES);
  return [Math.cos(turn) * out, 0.1 + MOTE_HIGH * k, Math.sin(turn) * out, Math.min(1, 8 * k, 3 * (1 - k))];
}

const text = v => typeof v === 'string' && v !== '';

const link = v => /^https:\/\//.test(v.url);
const good = c => ['id', 'room', 'number', 'place', 'year', 'title', 'what', 'of', 'text'].every(k => text(c?.[k])) && ['file', 'alt', 'title'].every(k => text(c.picture?.[k])) && ['author', 'license', 'changes'].every(k => c.picture[k] === undefined || text(c.picture[k])) && link(c.picture)
  && Array.isArray(c.facts) && c.facts.every(f => text(f?.[0]) && text(f[1])) && Array.isArray(c.sources) && c.sources.length > 0 && c.sources.every(s => text(s?.name) && link(s));

/** The sets of cards.json, each with its cards, and each card with its kind as { name, icon }. A broken card, a second one of the same id and a set without cards are left out. */
export function parseCards(json) {
  const ids = new Set(), list = v => (Array.isArray(v) ? v : []), kinds = new Map(list(json?.kinds).filter(k => text(k?.id) && text(k.name) && text(k.icon)).map(k => [k.id, k]));
  return list(json?.sets).filter(s => text(s?.id) && text(s.sign)).map(s => ({
    ...s, cards: list(json.cards).filter(c => c?.set === s.id && good(c) && kinds.has(c.kind) && !ids.has(c.id) && ids.add(c.id)).map(c => ({ ...c, kind: kinds.get(c.kind) })),
  })).filter(s => s.cards.length);
}

/** The saved record as an object. Whatever is not one gives an empty record; what a later version put in stays in. */
export function readRecord(saved) {
  let r = null;
  try { r = JSON.parse(saved); } catch { /* not ours, or cut off */ }
  if (!r || typeof r !== 'object' || Array.isArray(r)) r = {};
  const found = r.found && typeof r.found === 'object' && !Array.isArray(r.found) ? r.found : {};
  return { ...r, v: Number.isFinite(r.v) ? r.v : 1, found: Object.fromEntries(Object.entries(found).filter(([, day]) => text(day) && /^\d{4}-\d\d-\d\d$/.test(day))) }; // a find without its day is not one
}
/** The record with the card `id` found on `day` (YYYY-MM-DD). The day of the first time stays, and so do ids nobody knows. */
export const withCard = (record, id, day) => (Object.hasOwn(record.found, id) ? record : { ...record, found: { ...record.found, [id]: day } });
export const hasCard = (record, id) => Object.hasOwn(record.found, id);
/** Two records as one: another tab found a card since this one read them. */
export const merged = (a, b) => ({ ...a, ...b, found: { ...b.found, ...a.found } });

/** The day of a date where the visitor is, as YYYY-MM-DD. */
export const dayOf = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

/** Of the cards `all`, [{ card, ... }], those that are found, the newest first; of one day the later in the list first. */
export const foundOf = (all, record) => all.filter(e => hasCard(record, e.card.id)).reverse().sort((a, b) => record.found[b.card.id].localeCompare(record.found[a.card.id]));

/** Whether a walker whose eye is at `eye` and who looks along `look` (one metre long) can pick up the card at `at`. Points are { x, y, z }. `front`: the way out of the wall that the card hangs on, which nobody reaches through. */
export function finds(at, eye, look, front = null) {
  const x = at.x - eye.x, y = at.y - eye.y, z = at.z - eye.z, d = Math.hypot(x, y, z);
  return !(front && x * front.x + y * front.y + z * front.z >= 0) && d <= FOUND_AT && x * look.x + y * look.y + z * look.z >= FACING * d;
}
/** What follows the title of a picture in its record. A picture without `author` or `license` has none to name. */
export const creditOf = ({ author, license, changes }) => `${author ? ` by ${author}` : ''}.${[license && `${license}.`, changes].filter(Boolean).map(s => ` ${s}`).join('')}`;
/** What a screen reader says of a card: its front, then its back. */
export const wordsOf = c => [`${c.title}.`, c.what, ...c.facts.map(([label, value]) => `${label}: ${value}.`), c.text].join(' ');
/** How large a card's name is, in its text size: a short one fills the line, a long one goes on two or three. */
export const nameSize = title => Math.min(3, Math.max(1.9, 31 / title.length));

/**
 * The CSS matrix3d that lays the page's text on the back of a card 1 high. `m`: the card's matrix, column-major, as an eye at the origin sees it;
 * `f`: pixels from the eye to the screen; `box`: where the text lies flat, `high` pixels high, its middle `x`, `y` pixels from the middle of the view.
 */
export function backPose(m, f, { x, y, high }) {
  const column = (i, k, w) => { const X = m[i] * k, Y = m[i + 1] * k, Z = m[i + 2] * k, W = -Z / f; return [X - x * W, -Y - y * W, Z + w * f, W]; };
  return [...column(0, -1, 0), ...column(4, -1, 0), ...column(8, -1, 0), ...column(12, high, 1)];
}
/** Whether the eye sees the back of the card with that matrix. */
export const backSeen = m => m[8] * m[12] + m[9] * m[13] + m[10] * m[14] > 0;

/** How the wrist turns a card: a spring that starts softly, comes to rest with a small swing past the end, and goes back from where it is. */
const QUICK = 8.5, DAMPED = 0.8, STEP_S = 1 / 240;
/** The turn `dt` seconds later. `turn`: { at, v }, radians and radians a second; `to`: where it goes. True while it moves. */
export function turnWrist(turn, to, dt) {
  for (let left = dt; left > 1e-9; left -= STEP_S) { const h = Math.min(left, STEP_S); turn.v += (QUICK * QUICK * (to - turn.at) - 2 * DAMPED * QUICK * turn.v) * h; turn.at += turn.v * h; }
  if (Math.abs(to - turn.at) < 0.002 && Math.abs(turn.v) < 0.02) { turn.at = to; turn.v = 0; }
  return turn.at !== to;
}

/** Metres from its place at which a card in the hand is put away, and how far a walker goes after a stop until it does. */
const LEFT_AT = 2.4, STEP = 0.4, STOOD_MS = 400;
/**
 * Whether a walker with a card in the hand has walked on. Who still walks up to its place keeps it; who has stood and walks again does not.
 * `way` is kept between the calls: { x, z, at, stop }; `p` where the walker is; `card` where it lay, or null for one from the pile.
 */
export function walkedOn(way, p, now, card) {
  if (card && Math.hypot(p.x - card.x, p.z - card.z) > LEFT_AT) return true;
  if (way.x === undefined) Object.assign(way, { x: p.x, z: p.z, at: now, stop: card ? null : { x: p.x, z: p.z } });
  if (Math.hypot(p.x - way.x, p.z - way.z) > 0.005) {
    if (now - way.at > STOOD_MS) way.stop ??= { x: way.x, z: way.z }; // the first stop alone: with slow frames every step looks like one
    Object.assign(way, { x: p.x, z: p.z, at: now });
  }
  return !!way.stop && Math.hypot(p.x - way.stop.x, p.z - way.stop.z) > STEP;
}

/** How loud (0 to 1) a card is, `d` metres away. */
export const loudness = d => Math.max(0, 1 - d / HEARD_AT) ** 2;
/** Where a glint is on its way over a card after `t` seconds (0 to 1), or null while it rests. */
export const glintAt = t => { const k = (t % EVERY) / GLINT; return k < 1 ? k : null; };
/** The glint's clock, `dt` later. At rest it ends the crossing under way and then stands just before the next one, which starts at the first touch. */
export const glintClock = (t, dt, rests) => (rests && (glintAt(t) === null || glintAt(t + dt) === null) ? EVERY - 1e-6 : t + dt);
