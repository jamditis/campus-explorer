// Pure. The small rooms of both campuses, behind a door or on a bench outdoors (viewer/smallrooms.js): which of them a walker needs,
// and how far along its way a thing is that moves in one. Points are { x, z } in viewer metres.

/** Metres from its door: a room comes for a walker this near, and goes when the walker is this far. */
export const ROOM_COMES = 40, ROOM_GOES = 70;

const num = Number.isFinite;

/** The rooms of smallrooms.json; broken ones and a second one with the same id are left out. */
export function parseSmallRooms(json) {
  const ids = new Set();
  return (Array.isArray(json?.rooms) ? json.rooms : []).filter(r => {
    const good = r && typeof r.place === 'string' && typeof r.id === 'string' && r.id && !ids.has(r.id) && typeof r.file === 'string' && typeof r.sha256 === 'string'
      && Array.isArray(r.door) && r.door.length === 3 && r.door.every(num) && Array.isArray(r.ring) && r.ring.length > 2 && r.ring.every(p => p.length === 2 && p.every(num)) && [r.y0, r.y1].every(num);
    if (good) ids.add(r.id);
    return good;
  });
}

/** The ids of the rooms of `place` to have for a walker at `p` who has those of `has`; none for `p` null. */
export function roomsFor(rooms, place, p, has) {
  if (!p) return new Set();
  return new Set(rooms.filter(({ id, place: its, door: [x, , z] }) => its === place && Math.hypot(p.x - x, p.z - z) <= (has.has(id) ? ROOM_GOES : ROOM_COMES)).map(r => r.id));
}

/** How far (0 to 1) a thing is on its way after `t` seconds: there in `seconds`, a rest, back again, a rest. */
export function wayAt(t, { seconds, rest = 0 }) {
  const whole = 2 * (seconds + rest), at = ((t % whole) + whole) % whole;
  if (at < seconds) return at / seconds;
  if (at < seconds + rest) return 1;
  return Math.max(0, 1 - (at - seconds - rest) / seconds);
}
