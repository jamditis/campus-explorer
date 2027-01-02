// How long a phone waits for the first view of Bloomfield, for two or more builds that are already served.
//   node townfirst.mjs [--rounds 10] main=http://127.0.0.1:8431 new=http://127.0.0.1:8432
// Each round opens every build once, in an order that moves on by one each round: a machine that slows down during the series then slows every build alike.
// Compare the medians and the differences within the rounds. The times are those of this machine's graphics chip, or of software rendering where it has none, and say nothing of a real phone.
import { cpus, loadavg } from 'node:os';
import { open } from './lib.mjs';
import { kept, roundDone } from './slot.mjs';
process.env.CAMPUS_HERE = '1'; // it compares times: every build and round on one machine

const args = process.argv.slice(2), i = args.indexOf('--rounds'), rounds = i < 0 ? 10 : Number(args.splice(i, 2)[1]);
const builds = args.map(a => [a.slice(0, a.indexOf('=')), a.slice(a.indexOf('=') + 1).replace(/\/$/, '')]), times = new Map(builds.map(([name]) => [name, []]));
if (builds.length < 2 || times.size < builds.length || !(rounds > 0) || builds.some(([name, url]) => !name || !/^https?:/.test(url))) { console.error('usage: node townfirst.mjs [--rounds N] name=URL name=URL ...'); process.exit(2); }

/** Seconds from the wish to go to the town until it is shown, or null when it did not open. */
async function once(url) {
  const { browser, page, problems } = await open(`${url}/?lite=1&welcome=0`, { width: 390, height: 844, touch: true, minutes: 1 }); // on the graphics chip where there is one: times of two machines do not compare
  try {
    await page.waitForFunction(() => window.__campus?.ready, null, { polling: 250, timeout: 45000 });
    const from = Date.now(); await page.evaluate(() => { window.__campus.app.toBloomfield(); });
    await page.waitForFunction(() => window.__campus.app.away === 'bloomfield' && !window.__campus.app.covered, null, { polling: 100, timeout: 45000 });
    return (Date.now() - from) / 1000;
  } catch (e) { console.log(`  did not open: ${String(e).slice(0, 120)}`, problems.slice(0, 3)); return null; } finally { await browser.close(); }
}
const median = list => { const s = [...list].sort((a, b) => a - b), k = s.length / 2; return s.length ? (s[Math.floor(k - 0.5)] + s[Math.ceil(k - 0.5)]) / 2 : NaN; };

for (const [name, list] of kept() ?? []) times.set(name, list); // the rounds of the turns before (slot.mjs)
for (let n = [...times.values()][0].length; n < rounds; n++) {
  for (let k = 0; k < builds.length; k++) {
    const [name, url] = builds[(n + k) % builds.length], s = await once(url); times.get(name).push(s);
    console.log(`round ${n + 1}  ${name}  ${s?.toFixed(1) ?? '-'} s  load ${loadavg()[0].toFixed(0)} of ${cpus().length}`);
  }
  if (n + 1 < rounds) roundDone([...times]);
}
const [[first, base]] = times;
for (const [name, list] of times) {
  const good = list.filter(s => s !== null), pairs = list.map((s, n) => (s === null || base[n] === null ? null : s - base[n])).filter(d => d !== null);
  console.log(`${name}: ${good.length} of ${rounds} opened, median ${median(good).toFixed(1)} s, ${Math.min(...good).toFixed(1)} to ${Math.max(...good).toFixed(1)} s${name === first ? '' : `; in one round ${median(pairs).toFixed(1)} s more than ${first} (median)`}`);
}
if ([...times.values()].some(list => list.includes(null))) process.exitCode = 1;
