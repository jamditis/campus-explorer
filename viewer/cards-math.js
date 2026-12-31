// Pure. The cards that a walker can find (viewer/cards.js, data in viewer/cards.json): their list, what is saved of them
// on this device, when one is found, and the numbers for the panel.

/** The saved record's place in localStorage. Its form: {"v":1,"found":{"<card id>":"2027-01-03"}}. */
export const KEY = 'campus-cards';
/** Metres from a card to the walker's eye at which it is found, when they look its way; and the cosine of how far it may be from the middle of the view. */
export const FOUND_AT = 1.8, FACING = 0.6;
/** Metres within which a card not yet found is heard. */
export const HEARD_AT = 9;
/** A glint crosses a card in `GLINT` seconds, once in `EVERY`. */
export const GLINT = 1.8, EVERY = 6;

const text = v => typeof v === 'string' && v !== '';

/** The sets of cards.json, each with its cards. A broken card, a second one of the same id and a set without cards are left out. */
export function parseCards(json) {
  const ids = new Set(), list = v => (Array.isArray(v) ? v : []);
  return list(json?.sets).filter(s => text(s?.id) && text(s.many) && text(s.colour) && text(s.icon)).map(s => ({
    ...s, cards: list(json.cards).filter(c => {
      const good = c?.set === s.id && text(c.id) && !ids.has(c.id) && text(c.room) && text(c.title) && text(c.text) && Array.isArray(c.sources) && c.sources.length > 0;
      if (good) ids.add(c.id);
      return good;
    }),
  })).filter(s => s.cards.length);
}

/** The saved record as an object. Whatever is not one gives an empty record; what a later version put in stays in. */
export function readRecord(saved) {
  let r = null;
  try { r = JSON.parse(saved); } catch { /* not ours, or cut off */ }
  if (!r || typeof r !== 'object' || Array.isArray(r)) r = {};
  const found = r.found && typeof r.found === 'object' && !Array.isArray(r.found) ? r.found : {};
  return { ...r, v: Number.isFinite(r.v) ? r.v : 1, found: { ...found } };
}
/** The record with the card `id` found on `day` (YYYY-MM-DD). The day of the first time stays, and so do ids nobody knows. */
export const withCard = (record, id, day) => (Object.hasOwn(record.found, id) ? record : { ...record, found: { ...record.found, [id]: day } });
export const hasCard = (record, id) => Object.hasOwn(record.found, id);
/** Two records as one: another tab found a card since this one read them. */
export const merged = (a, b) => ({ ...a, ...b, found: { ...b.found, ...a.found } });

/** The day of a date where the visitor is, as YYYY-MM-DD. */
export const dayOf = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

/** How many cards of a set are found. */
export const countOf = (set, record) => set.cards.filter(c => hasCard(record, c.id)).length;
/** The line that a find shows. */
export const lineFor = (set, record) => `${countOf(set, record)} of ${set.cards.length} ${set.many} collected`;

/** Whether a walker whose eye is at `eye` and who looks along `look` (one metre long) finds the card at `at`. Points are { x, y, z }. */
export function finds(at, eye, look) {
  const x = at.x - eye.x, y = at.y - eye.y, z = at.z - eye.z, d = Math.hypot(x, y, z);
  return d <= FOUND_AT && x * look.x + y * look.y + z * look.z >= FACING * d;
}
/** How loud (0 to 1) a card not yet found is, `d` metres away. */
export const loudness = d => Math.max(0, 1 - d / HEARD_AT) ** 2;
/** Where a glint is on its way over a card after `t` seconds (0 to 1), or null while it rests. */
export const glintAt = t => { const k = (t % EVERY) / GLINT; return k < 1 ? k : null; };
