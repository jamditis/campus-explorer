// Which trains stop at Montclair State University station on a date: NJ Transit's schedule of that day
// (viewer/service.json, written by tools/places/build_trains.py) and, when the relay answers, how late each one is.
// Pure: no DOM, no network, no clock of its own. A Montclair clock is { day, minute, second, date } (finds-math.js).
import { clockText } from './finds-math.js';

const LIVE_MS = 10 * 60000; // an answer older than this is no news any more: the schedule holds
const LATE_MAX = 6 * 3600; // seconds: more than this is a fault in the data, not a late train
const AHEAD = 10; // days to look for the next train: a holiday week

/** The date `k` days after a date, both as '2026-12-19'. */
export function addDays(date, k) {
  const [y, m, d] = date.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d + k)).toISOString().slice(0, 10);
}

/**
 * Whether a date ('2027-01-01') is one of the days NJ Transit names for its holiday schedule
 * (njtransit.com/holidayservice): New Year's Day, Martin Luther King Jr. Day, Presidents' Day, Good Friday, Memorial
 * Day, Independence Day, Labor Day, Columbus Day, Veterans Day, Thanksgiving, the Friday after it and Christmas Day.
 */
export function railHoliday(date) {
  const [y, m, d] = date.split('-').map(Number), wd = new Date(Date.UTC(y, m - 1, d)).getUTCDay();
  const nth = (n, want) => wd === want && d > (n - 1) * 7 && d <= n * 7;
  // Easter Sunday (anonymous Gregorian computus), for Good Friday two days before
  const a = y % 19, b = Math.floor(y / 100), c = y % 100, h = (19 * a + b - Math.floor(b / 4) - Math.floor((8 * b + 13) / 25) + 15) % 30;
  const l = (32 + 2 * (b % 4) + 2 * Math.floor(c / 4) - h - (c % 4)) % 7, mm = Math.floor((a + 11 * h + 22 * l) / 451);
  const easter = Date.UTC(y, Math.floor((h + l - 7 * mm + 114) / 31) - 1, ((h + l - 7 * mm + 114) % 31) + 1);
  return (m === 1 && (d === 1 || nth(3, 1))) || (m === 2 && nth(3, 1)) || Date.UTC(y, m - 1, d) === easter - 2 * 86400000
    || (m === 5 && wd === 1 && d > 24) || (m === 7 && d === 4) || (m === 9 && nth(1, 1)) || (m === 10 && nth(2, 1))
    || (m === 11 && (d === 11 || nth(4, 4) || (wd === 5 && d > 22 && d <= 29))) || (m === 12 && d === 25);
}

/**
 * The timetable of a date, or null when no train stops here on it. A date the schedule does not hold (before its first
 * day, after its last) runs the ordinary weekday's, and nothing on a weekend or a rail holiday.
 */
export function timetableOf(service, date) {
  if (Object.hasOwn(service.days, date)) return service.timetables[service.days[date]] ?? null;
  const day = new Date(`${date}T12:00:00Z`).getUTCDay();
  return day === 0 || day === 6 || railHoliday(date) ? null : service.timetables[0] ?? null;
}

/**
 * The relay's answer (tools/live-trains) at `now`, milliseconds: { asOf, days: { date: { train: { late, cancelled } } } },
 * late in seconds. Null when it is not in the agreed form, comes from the future or is more than 10 minutes old.
 */
export function readLive(json, now) {
  const asOf = Date.parse(json?.asOf);
  if (!(asOf <= now + 60000 && now - asOf <= LIVE_MS) || !Array.isArray(json.trains)) return null;
  const days = {};
  for (const t of json.trains) {
    const train = Number(t?.train), at = /^(\d{4})(\d\d)(\d\d)$/.exec(t?.day), cancelled = t?.cancelled === true;
    if (!Number.isInteger(train) || !at || (!cancelled && !(Number.isFinite(t.late) && Math.abs(t.late) <= LATE_MAX))) continue;
    (days[`${at[1]}-${at[2]}-${at[3]}`] ??= {})[train] = { late: cancelled ? 0 : Math.round(t.late), cancelled };
  }
  return { asOf, days };
}

/** The seconds a train runs behind its schedule: a departure is never early, it waits for its minute. 0 without news. */
export const lateBy = (news, dir) => dir === 'east' ? Math.max(0, news?.late ?? 0) : news?.late ?? 0;

/** The service days a Montclair clock falls in, with their seconds after midnight: today, and yesterday's, whose late trains run past 24 h. */
export function serviceDays({ minute, second = 0, date }) {
  const t = minute * 60 + second;
  return [{ date, t }, { date: addDays(date, -1), t: t + 86400 }];
}

/**
 * The next train at the station (`stop` 'msu'; 'heights' for Montclair Heights, where some go past) from a Montclair clock: { train, dir ('east' toward New York), wait (minutes), clock
 * (its minute of the day, as it is expected), days (ahead), late (minutes, null without live news), cancelled: the
 * trains before it that do not run, [{ dir, clock }] }. Null when none is known.
 */
export function nextTrain(service, { minute, date }, live = null, stop = 'msu') {
  const clockOf = at => ((at % 1440) + 1440) % 1440, rows = [];
  // day after day from last night's, whose trains run past midnight; a late one can come after the first of the next day
  for (let k = -1; k <= AHEAD; k++) {
    const on = addDays(date, k), tt = timetableOf(service, on);
    for (const dir of ['east', 'west']) (tt?.[dir] ?? []).forEach((t, i) => {
      const [train, heights] = tt.trains?.[dir][i] ?? [], news = live?.days[on]?.[train], late = news ? Math.round(lateBy(news, dir) / 60) : null;
      const due = stop === 'heights' ? heights : t; if (due == null) return; // it does not stop there
      const at = k * 1440 + due + (late ?? 0);
      if (at >= minute) rows.push({ train, dir, at, late, off: news?.cancelled === true });
    });
    rows.sort((a, b) => a.at - b.at);
    const n = rows.find(r => !r.off);
    if (!n || (n.at >= (k + 1) * 1440 && k < AHEAD)) continue; // none yet, or the next day can have one before it
    const cancelled = rows.slice(0, rows.indexOf(n)).map(r => ({ dir: r.dir, clock: clockOf(r.at) }));
    return { train: n.train, dir: n.dir, wait: n.at - minute, clock: clockOf(n.at), days: Math.floor(n.at / 1440), late: n.late, cancelled };
  }
  return null;
}

const WAY = { east: 'to New York', west: 'from New York' };
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

/** The panel's line for the next train at the station, or the one a walker on the platform of `stop` reads; '' when none is known. */
export function trainRow(service, clock, live = null, stop) {
  const n = nextTrain(service, clock, live, stop);
  if (!n) return '';
  const day = n.days <= 0 ? '' : n.days === 1 ? 'tomorrow ' : `${DAYS[(clock.day + n.days) % 7]} `;
  if (n.days > 0 && !timetableOf(service, clock.date)) return `No trains here today. Next: ${day}${clockText(n.clock)}`;
  const news = n.late === null ? '' : n.late >= 1 ? `, ${n.late} min late` : n.late <= -1 ? `, ${-n.late} min early` : ', on time';
  const gone = n.cancelled.map(c => ` The ${clockText(c.clock)} ${WAY[c.dir]} is cancelled.`).join('');
  const when = n.wait < 1 ? `due now${news}` : `${day}${clockText(n.clock)}${news}${n.wait < 60 ? `, in ${n.wait} min` : ''}`;
  return `Next train${stop ? ' here' : ''}: ${WAY[n.dir]}, ${when}${gone && `.${gone}`}`;
}

/** The small line under it: where its times come from, with the age of live data past a minute. Live only when NJ Transit has news of a train that it names. */
export function trainSource(service, clock, live, now) {
  const n = live && nextTrain(service, clock, live);
  if (!n || (n.late === null && !n.cancelled.length)) return 'By NJ Transit’s schedule for the day, not live; how the trains move between stations is approximate.';
  const age = Math.floor((now - live.asOf) / 60000);
  return `Live from NJ Transit${age >= 1 ? `, ${age} min ago` : ''}; how the trains move between stations is approximate.`;
}
