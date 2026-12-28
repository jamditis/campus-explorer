// NJ Transit's trains of each day at the campus station, and what the live news makes of them (viewer/service.js, live-trains.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { addDays, railHoliday, timetableOf, readLive, lateBy, serviceDays, nextTrain, trainRow, trainSource } from '../viewer/service.js';
import { followTrains, RELAY } from '../viewer/live-trains.js';

const real = JSON.parse(readFileSync(new URL('../viewer/service.json', import.meta.url)));
// Tuesday to Monday, 22 to 28 December 2026: Thursday has fewer trains, Friday to Sunday none
const week = { east: [400], west: [1040, 1524], trains: { east: [[10, null, null]], west: [[21, null, null], [23, null, null]] } };
const eve = { east: [400], west: [], trains: { east: [[10, null, null]], west: [] } };
const days = { '2026-12-22': 0, '2026-12-23': 0, '2026-12-24': 1, '2026-12-25': null, '2026-12-26': null, '2026-12-27': null, '2026-12-28': 0 };
const service = { timetables: [week, eve], days };
const at = (date, h, m) => ({ day: new Date(`${date}T12:00Z`).getUTCDay(), minute: h * 60 + m, second: 0, date });
const news = trains => ({ asOf: 0, days: trains });

test('service.json: a timetable for every date it holds, and the ordinary weekday first', () => {
  const dates = Object.keys(real.days);
  assert.equal(dates[0], real.from); assert.equal(dates.at(-1), real.to);
  dates.forEach((d, i) => assert.equal(d, addDays(real.from, i), 'no date is left out'));
  assert.ok(real.timetables[0].east.length >= 25 && real.timetables[0].west.length >= 25);
  for (const t of real.timetables) for (const dir of ['east', 'west']) assert.deepEqual(t[dir], [...t[dir]].sort((a, b) => a - b), 'in the order of the day');
  const often = real.timetables.map((_, k) => dates.filter(d => real.days[d] === k).length);
  assert.equal(Math.max(...often), often[0]);
  assert.match(real.source, /^https:\/\/www\.njtransit\.com\//);
});

test('timetableOf: the schedule of the date; past its end the ordinary weekday, and none on weekends and holidays', () => {
  assert.equal(timetableOf(service, '2026-12-22'), week); assert.equal(timetableOf(service, '2026-12-24'), eve);
  assert.equal(timetableOf(service, '2026-12-25'), null);
  assert.equal(timetableOf(service, '2027-06-02'), week, 'a Wednesday');
  for (const d of ['2027-06-05', '2027-06-06', '2027-05-31']) assert.equal(timetableOf(service, d), null, d);
});

test('railHoliday: the days NJ Transit names', () => {
  for (const d of ['2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2026-04-03', '2027-05-31', '2027-07-04', '2027-09-06', '2027-10-11', '2027-11-11', '2027-11-25', '2027-11-26', '2026-11-27', '2026-12-25']) assert.ok(railHoliday(d), d);
  for (const d of ['2026-12-24', '2027-01-11', '2027-03-25', '2027-03-29', '2027-05-24', '2027-09-13', '2027-10-04', '2027-11-18', '2027-11-19', '2027-12-03']) assert.ok(!railHoliday(d), d);
});

test('serviceDays: today, and yesterday with its trains past midnight', () => {
  assert.deepEqual(serviceDays({ minute: 30, second: 5, date: '2027-01-01' }), [{ date: '2027-01-01', t: 1805 }, { date: '2026-12-31', t: 88205 }]);
});

test('nextTrain: the next one of the day, last night’s after midnight, and over days without trains', () => {
  const pick = (...a) => { const { dir, wait, clock, days, late } = nextTrain(service, at(...a)); return { dir, wait, clock, days, late }; };
  assert.deepEqual(pick('2026-12-22', 6, 30), { dir: 'east', wait: 10, clock: 400, days: 0, late: null });
  assert.deepEqual(pick('2026-12-23', 1, 0), { dir: 'west', wait: 24, clock: 84, days: 0, late: null }, 'Tuesday night’s last train');
  assert.deepEqual(pick('2026-12-24', 7, 0), { dir: 'east', wait: 3 * 1440 + 1440 - 20, clock: 400, days: 4, late: null }, 'Monday');
  assert.equal(nextTrain({ timetables: [], days: {} }, at('2026-12-22', 6, 30)), null);
});

test('nextTrain and trainRow at Montclair Heights: its own minutes, and only the trains that stop there', () => {
  // the first goes past, the second stands there three minutes after the station; the third comes there before the station
  const tt = { east: [400, 430], west: [1040], trains: { east: [[10, null, null], [12, 433, null]], west: [[21, 1036, null]] } };
  const s = { timetables: [tt], days: { '2026-12-22': 0, '2026-12-25': null, '2026-12-26': null, '2026-12-27': null } };
  const row = (h, m, live) => trainRow(s, at('2026-12-22', h, m), live && news({ '2026-12-22': live }), 'heights');
  assert.deepEqual([nextTrain(s, at('2026-12-22', 6, 30)).train, nextTrain(s, at('2026-12-22', 6, 30), null, 'heights').train], [10, 12]);
  assert.equal(row(6, 30), 'Next train here: to New York, 7:13 AM, in 43 min');
  assert.equal(row(17, 0), 'Next train here: from New York, 5:16 PM, in 16 min');
  assert.equal(row(17, 0, { 21: { late: 300, cancelled: false } }), 'Next train here: from New York, 5:21 PM, 5 min late, in 21 min');
  assert.equal(trainRow(s, at('2026-12-26', 10, 0), null, 'heights'), 'No trains here today. Next: Monday 7:13 AM');
  assert.equal(trainRow(s, at('2026-12-22', 6, 30), null, 'msu'), 'Next train here: to New York, 6:40 AM, in 10 min', 'the panel names the campus station only: on a platform it is its own');
  // the real timetables: every train that has a minute there is found at it
  for (const t of real.timetables) assert.ok(t.trains.east.some(r => r[1] !== null) && t.trains.west.some(r => r[1] !== null));
});

test('nextTrain with live news: late trains come later, cancelled ones not at all', () => {
  const late = nextTrain(service, at('2026-12-22', 6, 45), news({ '2026-12-22': { 10: { late: 610, cancelled: false } } }));
  assert.deepEqual([late.train, late.wait, late.clock, late.late], [10, 5, 410, 10], 'its minute has passed, but it has not come');
  const off = nextTrain(service, at('2026-12-22', 6, 30), news({ '2026-12-22': { 10: { late: 0, cancelled: true } } }));
  assert.deepEqual([off.train, off.cancelled], [21, [{ dir: 'east', clock: 400 }]]);
  assert.equal(nextTrain(service, at('2026-12-22', 6, 30), news({ '2026-12-21': { 10: { late: 610, cancelled: false } } })).late, null, 'the news of another day');
  // last night's last train, hours late, comes after this morning's first
  const both = nextTrain(service, at('2026-12-22', 23, 45), news({ '2026-12-22': { 23: { late: 6 * 3600, cancelled: false } } }));
  assert.deepEqual([both.train, both.clock, both.days], [10, 400, 1], '06:40, before the one of 01:24 that comes at 07:24');
  assert.equal(lateBy({ late: -90 }, 'east'), 0, 'a departure waits for its minute'); assert.equal(lateBy({ late: -90 }, 'west'), -90);
});

test('trainRow: one short line for the panel', () => {
  const row = (d, h, m, live) => trainRow(service, at(d, h, m), live && news({ [d]: live }));
  assert.equal(row('2026-12-22', 6, 30), 'Next train: to New York, 6:40 AM, in 10 min');
  assert.equal(row('2026-12-22', 17, 20), 'Next train: from New York, due now');
  assert.equal(row('2026-12-22', 8, 20), 'Next train: from New York, 5:20 PM');
  assert.equal(row('2026-12-23', 2, 0), 'Next train: to New York, 6:40 AM');
  assert.equal(row('2026-12-24', 21, 40), 'Next train: to New York, Monday 6:40 AM');
  assert.equal(row('2026-12-26', 10, 0), 'No trains here today. Next: Monday 6:40 AM');
  assert.equal(row('2026-12-22', 6, 30, { 10: { late: 240, cancelled: false } }), 'Next train: to New York, 6:44 AM, 4 min late, in 14 min');
  assert.equal(row('2026-12-22', 6, 30, { 10: { late: 12, cancelled: false } }), 'Next train: to New York, 6:40 AM, on time, in 10 min');
  assert.equal(row('2026-12-22', 6, 30, { 10: { late: 0, cancelled: true } }), 'Next train: from New York, 5:20 PM. The 6:40 AM to New York is cancelled.');
  assert.equal(trainRow({ timetables: [], days: {} }, at('2026-12-22', 6, 30)), '');
});

test('readLive: the relay’s form, no older than 10 minutes, and nothing that is not in it', () => {
  const now = Date.parse('2026-12-28T13:05:50Z'), json = { asOf: '2026-12-28T13:05:20Z', trains: [
    { train: '6224', day: '20261228', late: 240, cancelled: false }, { train: '6207', day: '20261227', late: 0, cancelled: true },
    { train: 'x', day: '20261228', late: 1, cancelled: false }, { train: '1', day: '2026', late: 1, cancelled: false }, { train: '2', day: '20261228', late: null, cancelled: false }, { train: '3', day: '20261228', late: 1e9 }, null,
  ] };
  const live = readLive(json, now);
  assert.deepEqual(live, { asOf: now - 30000, days: { '2026-12-28': { 6224: { late: 240, cancelled: false } }, '2026-12-27': { 6207: { late: 0, cancelled: true } } } });
  assert.equal(readLive(json, now + 10 * 60000), null, 'old'); assert.equal(readLive(json, now - 5 * 60000), null, 'from the future');
  for (const bad of [null, {}, { asOf: 'soon', trains: [] }, { asOf: json.asOf }, 'x']) assert.equal(readLive(bad, now), null);
});

test('trainSource: live only when there is news of a train in the line above it', () => {
  const now = Date.parse('2026-12-28T13:05:50Z'), clock = at('2026-12-28', 8, 5), next = nextTrain(service, clock).train;
  const says = (news, later = 0) => trainSource(service, clock, news && { asOf: now - 30000, days: { '2026-12-28': news } }, now + later);
  assert.match(says({ [next]: { late: 0, cancelled: false } }), /^Live from NJ Transit;/);
  assert.match(says({ [next]: { late: 240, cancelled: false } }, 150000), /^Live from NJ Transit, 3 min ago;/);
  assert.match(says({ [next]: { late: 0, cancelled: true } }), /^Live/, 'the line names the cancelled train');
  assert.match(says({ 9999: { late: 240, cancelled: false } }), /not live/, 'news of other trains only'); assert.match(says({}), /not live/); assert.match(says(null), /not live/);
});

test('followTrains: asks only for a wanted train on a seen page, less often when the relay fails, and never without an address', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  const page = { hidden: false, addEventListener() {}, removeEventListener() {} }, had = globalThis.document; globalThis.document = page;
  t.after(() => { globalThis.document = had; });
  const calls = [], got = []; let wanted = true, ok = true;
  const get = async (url, options) => { calls.push([url, options]); return { ok, status: ok ? 200 : 503, json: async () => ({ n: calls.length }) }; };
  const pass = async ms => { t.mock.timers.tick(ms); for (let i = 0; i < 8; i++) await Promise.resolve(); };
  followTrains({ url: '', wanted: () => true, take: j => got.push(j), get }); await pass(60000); assert.equal(calls.length, 0);
  assert.ok(RELAY === '' || /^https:\/\/[^/]+\/msu\.json$/.test(RELAY));
  const relay = followTrains({ url: 'https://relay.test/msu.json', wanted: () => wanted, take: j => got.push(j), get });
  await pass(0); assert.deepEqual(got, [{ n: 1 }]); assert.equal(calls[0][1].credentials, 'omit'); assert.equal(calls[0][1].referrerPolicy, 'no-referrer');
  await pass(59000); assert.equal(calls.length, 1); await pass(1000); assert.equal(calls.length, 2);
  wanted = false; await pass(60000); await pass(60000); assert.equal(calls.length, 2, 'no train is near');
  wanted = true; page.hidden = true; await pass(60000); assert.equal(calls.length, 2, 'the page is hidden');
  page.hidden = false; ok = false; await pass(60000); assert.equal(calls.length, 3);
  await pass(59000); assert.equal(calls.length, 3); await pass(1000); assert.equal(calls.length, 4); await pass(60000); assert.equal(calls.length, 4, 'longer after each failure'); await pass(60000); assert.equal(calls.length, 5);
  assert.equal(got.length, 2); relay.stop(); ok = true; await pass(3600000); assert.equal(calls.length, 5);
});

test('followTrains: one request and one timer at a time, also when the page is seen again while an answer is awaited', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  let seen; const page = { hidden: false, addEventListener: (_, f) => { seen = f; }, removeEventListener() {} }, had = globalThis.document; globalThis.document = page;
  t.after(() => { globalThis.document = had; });
  const open = []; let calls = 0; const get = () => { calls++; return new Promise(r => open.push(() => r({ ok: true, json: async () => ({}) }))); };
  const pass = async ms => { t.mock.timers.tick(ms); for (let i = 0; i < 8; i++) await Promise.resolve(); };
  const relay = followTrains({ url: 'https://relay.test/msu.json', wanted: () => true, take() {}, get });
  await pass(0); assert.equal(calls, 1);
  seen(); await pass(1000); assert.equal(calls, 1, 'the first answer is still awaited');
  open.pop()(); await pass(0); await pass(59000); assert.equal(calls, 1);
  await pass(1000); assert.equal(calls, 2); open.pop()(); await pass(0);
  seen(); seen(); await pass(300); assert.equal(calls, 3, 'seen again: at once'); open.pop()(); await pass(0);
  await pass(60000); assert.equal(calls, 4, 'one timer goes on'); open.pop()(); await pass(0);
  relay.stop(); await pass(3600000); assert.equal(calls, 4, 'stopped for good');
});
