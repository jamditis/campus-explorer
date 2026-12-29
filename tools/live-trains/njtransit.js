// Everything that touches NJ Transit's answers: the two methods the relay calls, and how a train is read from
// the GTFS-RT trip updates. README.md says what was checked with a login.
import { SCHEDULE } from './schedule.js';

const BASE = 'https://raildata.njtransit.com/api/GTFSRT/';
const STATIONS = ['38081', '19']; // Montclair State University; else Bloomfield, where trains stop that never come to the campus
const MIN = 60000, HOUR = 60 * MIN, DAY = 24 * HOUR;
const NUMBER = /^\d{1,4}$/;

/** Posts a form. Never follows a redirect: it would carry the login to another address. */
async function post(method, form) {
  const body = new FormData();
  for (const [k, v] of Object.entries(form)) body.set(k, v);
  // The limit ends only this one call, when NJ Transit takes the connection and never answers.
  const res = await fetch(BASE + method, { method: 'POST', body, redirect: 'manual', signal: AbortSignal.timeout(10000) });
  return { ok: res.ok, status: res.status, bytes: new Uint8Array(await res.arrayBuffer()) };
}

/** A new token, or null when NJ Transit gives none. */
export async function getToken(username, password) {
  const { ok, bytes } = await post('getToken', { username, password });
  const reply = ok ? JSON.parse(new TextDecoder().decode(bytes)) : null;
  return String(reply?.Authenticated).toLowerCase() === 'true' && reply.UserToken ? String(reply.UserToken) : null;
}

/** The station's trains as `{ asOf, trains }`, or null when NJ Transit refuses the token. Throws on any other answer. */
export async function getTrains(token, now) {
  const { ok, status, bytes } = await post('getTripUpdates', { token });
  if (ok && bytes[0] === 0x0a) return readFeed(bytes, now);
  const text = new TextDecoder().decode(bytes.subarray(0, 500)).trim();
  if (status === 401 || /invalid token/i.test(text) || /^"?null"?$/i.test(text)) return null;
  throw new Error('no trip updates');
}

/** The trains at the station from 30 minutes ago to 3 hours ahead, from a GTFS-RT FeedMessage. */
export function readFeed(bytes, now) {
  const feed = message(bytes), header = message(feed.get(1)[0]);
  const at = Number(header.get(3)?.[0] ?? 0) * 1000;
  // Without a time of its own the data could be of any age, and the ten minutes would never end.
  if (!(at > 0) || at > now + MIN) throw new Error('no time in the feed');
  const trains = new Map();
  for (const e of feed.get(2) ?? []) {
    const t = readTrain(message(e), now);
    // One number can be there twice, cancelled and running again: the train that runs counts.
    if (t && !(t.cancelled && trains.has(t.train + t.day))) trains.set(t.train + t.day, t);
  }
  return { asOf: Math.min(at, now), trains: [...trains.values()] };
}

function readTrain(entity, now) {
  const id = text(entity.get(1)), update = entity.get(3)?.[0];
  if (!NUMBER.test(id) || !update || Number(entity.get(2)?.[0] ?? 0)) return null;
  const train = id.padStart(4, '0'), u = message(update), trip = message(u.get(1)[0]);
  const date = text(trip.get(3)), relation = Number(trip.get(4)?.[0] ?? 0);
  if (relation === 3 || relation === 7) return entry(train, planned(train, date, now), 0, true, now); // CANCELED, DELETED
  const stops = (u.get(2) ?? []).map(message), at = STATIONS.map(id => stops.findIndex(s => text(s.get(4)) === id)).find(i => i >= 0) ?? -1, stop = stops[at];
  const service = s => Number(s.get(5)?.[0] ?? 0);
  // A train that breaks down on its way keeps running in the feed, and the stops it no longer reaches are SKIPPED.
  if (stop && stops.slice(at).every(s => service(s) === 1)) return entry(train, planned(train, date, now), 0, true, now);
  if (!stop || service(stop)) return null; // it passes both stations, or NO_DATA
  for (const f of [3, 2]) { // the departure, else the arrival
    const event = message(stop.get(f)?.[0] ?? new Uint8Array());
    const delay = event.get(1)?.[0], time = Number(event.get(2)?.[0] ?? 0) * 1000;
    if (delay !== undefined) return entry(train, time ? time - Number(delay) * 1000 : planned(train, date, now), Number(delay), false, now);
    const plan = time && (Number(event.get(4)?.[0] ?? 0) * 1000 || planned(train, date, time));
    if (plan) return entry(train, plan, Math.round((time - plan) / 1000), false, now);
  }
  return null;
}

/** One train of the answer; null outside the window. `plan` is its scheduled moment at the station. */
function entry(train, plan, late, cancelled, now) {
  if (!plan || plan > now + 3 * HOUR || plan + late * 1000 < now - 30 * MIN) return null;
  // No train stops at either station between 03:22 and 04:40, so a service day ends at 04:00.
  return { train, day: newYorkDay(plan - 4 * HOUR), late, cancelled };
}

/** The scheduled moment of a train on service day `date`, or without one the nearest to `near`. Null for an unknown train. */
function planned(train, date, near) {
  const seconds = SCHEDULE[train];
  if (seconds === undefined) return null;
  const days = /^\d{8}$/.test(date) ? [date] : [-DAY, 0, DAY].map(d => newYorkDay(near + d));
  return days.map(d => dayStart(d) + seconds * 1000).sort((a, b) => Math.abs(a - near) - Math.abs(b - near))[0];
}

const DATE = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' });
const HOURS = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', hourCycle: 'h23' });
export const newYorkDay = ms => DATE.format(ms).replaceAll('-', '');
/** GTFS counts a day's times from twelve hours before noon. */
function dayStart(day) {
  const guess = Date.UTC(day.slice(0, 4), day.slice(4, 6) - 1, day.slice(6, 8), 17);
  return guess - Number(HOURS.format(guess)) * HOUR;
}

const text = values => (values ? new TextDecoder().decode(values[0]) : '');

/** A protobuf message as field number -> values: BigInt for numbers, bytes for text and messages. Throws when cut short. */
function message(bytes) {
  const out = new Map();
  let i = 0;
  const varint = () => {
    let v = 0n;
    for (let shift = 0n; shift < 70n; shift += 7n) {
      if (i >= bytes.length) break;
      const b = bytes[i++];
      v |= BigInt(b & 127) << shift;
      if (b < 128) return BigInt.asIntN(64, v);
    }
    throw new Error('bad protobuf');
  };
  while (i < bytes.length) {
    const tag = Number(varint()), kind = tag & 7;
    let value;
    if (kind === 0) value = varint();
    else {
      const size = kind === 2 ? Number(varint()) : { 1: 8, 5: 4 }[kind];
      if (!(size >= 0) || i + size > bytes.length) throw new Error('bad protobuf');
      value = bytes.subarray(i, i += size);
    }
    const field = tag >> 3;
    if (out.has(field)) out.get(field).push(value); else out.set(field, [value]);
  }
  return out;
}
