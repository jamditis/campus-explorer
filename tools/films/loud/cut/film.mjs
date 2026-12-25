// Films the raw pictures of a job (made by film.py) from the viewer, one browser for one run, one JPEG a picture; what is there is skipped.
// node film.mjs JOB.json   A picture is a function of its state alone (state.mjs), never of the wall clock.
// A shot whose page stops answering is left after `patience` seconds and the browser starts anew with the next one. last.txt in the job's folder: shots that wait till the end.
import { existsSync, readFileSync, readdirSync, renameSync, writeFileSync } from 'node:fs';
import { enlarge } from '../../../teaser/page.mjs';
import { openStage } from '../../../teaser/stage.mjs';
import { stageOf, stateOf } from './state.mjs';
const job = JSON.parse(readFileSync(process.argv[2], 'utf8')), LAST = job.stop.replace(/[^/]+$/, 'last.txt'), say = s => console.log(s), free = () => +/MemAvailable:\s+(\d+)/.exec(readFileSync('/proc/meminfo', 'utf8'))[1] / 1048576;
const sleep = ms => new Promise(f => setTimeout(f, ms)), last = existsSync(LAST) ? readFileSync(LAST, 'utf8').split(/\s+/) : [], late = s => last.indexOf(s.name);
job.shots.sort((a, b) => late(a) - late(b));
const begun = Date.now() / 1000; let st = null, bad = 0, shots = 0, size = null; const seen = [];
const big = job.h / (job.h > job.w ? 960 : 540); // the small cuts have 540 pixels on the short side
const start = async () => { st = await openStage({ url: job.site, width: job.w, height: job.h, profile: 'lite', quality: job.quality, jpeg: .95, samples: 4, fall: big, log: say }); await enlarge(st.page, big); size = [job.w, job.h]; };
process.on('SIGTERM', async () => { await st?.close(); process.exit(3); });
/** Waits for the page's answer, says every 40 s what it is doing, and gives up after `patience` seconds. */
async function patient(work, what, patience) {
  let done = false; const t0 = Date.now(), end = work.finally(() => { done = true; }); end.catch(() => {});
  const watch = (async () => {
    for (let n = 1; !done; n++) {
      for (let i = 0; i < 80 && !done; i++) await sleep(500); if (done) return;
      const s = await Promise.race([st.page.evaluate(() => window.__film.state()).catch(e => e.message.slice(0, 80)), sleep(8000).then(() => 'the page does not answer (it draws)')]);
      if (!done) say(`  ${what}: ${Math.round((Date.now() - t0) / 1000)} s, ${typeof s === 'string' ? s : JSON.stringify(s)}`);
      if ((Date.now() - t0) / 1000 > patience) throw Object.assign(new Error(`${what} took too long`), { stuck: true });
    }
  })(); watch.catch(() => {});
  return Promise.race([end, watch.then(() => end)]);
}
/** GB of this run's own processes. */
function memory() {
  const kids = new Map(); for (const p of readdirSync('/proc').filter(x => /^\d+$/.test(x))) try { const pp = +readFileSync(`/proc/${p}/stat`, 'utf8').replace(/^.*\) /, '').split(' ')[1]; kids.set(pp, [...kids.get(pp) ?? [], +p]); } catch { /* gone */ }
  let sum = 0; const walk = p => { try { sum += +/^Pss:\s+(\d+)/m.exec(readFileSync(`/proc/${p}/smaps_rollup`, 'utf8'))[1]; } catch { /* gone */ } for (const k of kids.get(p) ?? []) walk(k); };
  walk(process.pid); return sum / 1e6;
}
await start();
for (const s of job.shots) {
  const todo = s.list.filter(i => !existsSync(`${s.dir}/${String(i).padStart(4, '0')}.jpg`)); if (!todo.length) continue;
  if (shots++ && existsSync(job.stop)) {
    // until.txt: a time (seconds since 1970) till which this run may keep the lock, when it takes the turns of my other waiting runs as well
    const until = Math.max(begun + 540, existsSync('until.txt') ? +readFileSync('until.txt', 'utf8') : 0); // the stop file may only mean that the browser is big
    if (Date.now() / 1000 > until) { say('the browser goes back between two shots'); await st.close(); process.exit(9); }
    const big = memory(); if (big > 4.45) { say(`a new browser between two shots, ${big.toFixed(1)} GB`); await st.close(); await sleep(2000); await start(); }
  }
  try {
    if (size[0] !== s.w || size[1] !== s.h) { await st.page.setViewportSize({ width: s.w, height: s.h }); await st.page.waitForTimeout(400); size = [s.w, s.h]; }
    const t0 = Date.now(); await patient(st.stage(stageOf(s), stateOf(s, todo[0])), `${s.name} stage`, 480); const t1 = Date.now(); let draw = 0;
    const steps = await st.page.evaluate(() => window.__film.steps.splice(0)); if (t1 - t0 > 45000) say(`  ${s.name}: ${steps.join(', ')}`);
    for (const i of todo) {
      const r = await patient(st.frame(stateOf(s, i)), `${s.name} ${i}`, 300), f = `${s.dir}/${String(i).padStart(4, '0')}.jpg`; writeFileSync(f + '.part', r.data); renameSync(f + '.part', f); draw += r.ms;
      if (r.late.length) say(`${s.name} ${i}: drawn while waiting for ${r.late.join('; ')}`);
      if (free() < .9) throw new Error(`only ${free().toFixed(1)} GB left`);
    }
    say(`${s.name}: ${todo.length} pictures ${s.w}x${s.h}, staged ${((t1 - t0) / 1000).toFixed(1)} s, ${((Date.now() - t1) / todo.length / 1000).toFixed(2)} s a picture (draw ${(draw / todo.length / 1000).toFixed(2)})`);
  } catch (e) {
    say(`ERROR ${s.name}: ${e.message.split('\n')[0]}`); bad = 1; seen.push(...st.problems); if (!e.stuck && !/closed|crash/i.test(e.message)) break;
    await st.close(); await sleep(2000); if (existsSync(job.stop)) process.exit(9); await start();
  }
}
seen.push(...st.problems); if (seen.length) say('page: ' + [...new Set(seen)].slice(0, 4).join(' | '));
await st.close(); process.exit(bad);
