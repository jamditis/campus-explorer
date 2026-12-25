// Films the model shots of the travel film: node film.mjs PLAN OUT URL W H --only a,b [--every N] [--list p,p] [--again]
// With CUT=tall in the environment: the vertical film. One JPEG a picture: OUT/<shot>/<p>.jpg; pictures that are there are skipped, so a run that stopped carries on.
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { enlarge } from '../../../teaser/page.mjs';
import { openStage } from '../../../teaser/stage.mjs';
import { pictures, plateState, platesOf, stageOf, stateOf } from './state.mjs';
const [plan, out, url, W, H, ...rest] = process.argv.slice(2), opt = (n, d) => { const i = rest.indexOf('--' + n); return i < 0 ? d : rest[i + 1]; };
const only = opt('only', '').split(',').filter(Boolean), every = +opt('every', 1), list = opt('list') ? opt('list').split(',').map(Number) : null, again = rest.includes('--again');
const P = JSON.parse(readFileSync(plan, 'utf8')), CUT = process.env.CUT, big = Math.min(W, H) / 540; // the small cuts have 540 pixels on the short side
const all = (CUT ? P.cuts[CUT] : P).shots.filter(s => s.kind === 'model' && (!only.length || only.includes(s.name)));
for (const n of only) if (!all.some(s => s.name === n)) { console.error(`no shot "${n}" that is filmed from the model`); process.exit(2); }
const free = () => Math.round(+/MemAvailable:\s+(\d+)/.exec(readFileSync('/proc/meminfo', 'utf8'))[1] / 1024), say = s => console.log(new Date().toISOString().slice(11, 19), s);
const jobs = all.map(s => { if (s.plates) return [s, platesOf(s).filter(c => again || !existsSync(`${out}/${s.name}/plate${c.i}.jpg`))]; let ps = s.still_picture ? pictures(s).slice(0, 1) : pictures(s); if (list) ps = ps.filter(p => list.includes(p)); else if (every > 1) ps = ps.filter((p, i) => i % every === 0 || i === ps.length - 1);
  return [s, ps.filter(p => again || !existsSync(`${out}/${s.name}/${String(p).padStart(5, '0')}.jpg`))]; }).filter(j => j[1].length);
if (!jobs.length) { say('nothing to film'); process.exit(0); }
for (let n = 0; free() < 5500; n++) { if (n % 60 === 0) say(`waiting for memory: ${free()} MB`); await new Promise(r => setTimeout(r, 2000)); }
const stage = await openStage({ url, width: +W, height: +H, profile: 'lite', quality: opt('quality', 'medium'), jpeg: .95, over: +opt('over', 1), samples: 4, fall: big, wire: .014, log: say }); // the long lens on the train piles the wires up: thinner than in the model
let bad = 0;
try {
  await enlarge(stage.page, big);
  for (const [s, ps] of jobs) {
    mkdirSync(`${out}/${s.name}`, { recursive: true }); if (s.stand) { const at = async ([x, y]) => stage.page.evaluate(async ([x, z]) => { const w = window.__campus.app.world; w.prioritize(x, z); await window.__film.until(() => w.isLoaded(x, z), 60000); return w.groundAt(x, z); }, [x, -y]); const g = await at(s.pos[0]), l = await at(s.look_at[0]), up = s.look_at[0][2] - s.pos[0][2]; s.pos[0][2] = g + s.stand; s.look_at[0][2] = s.pos[0][2] + up; say(`${s.name}: ground ${g?.toFixed(2)} at the camera, ${l?.toFixed(2)} at the aim`); }
    const t0 = Date.now(); await stage.stage(stageOf(s), s.plates ? plateState(s, ps[0]) : stateOf(s, ps[0])); const t1 = Date.now(); let draw = 0;
    for (const p of ps) {
      if (s.plates) { await stage.page.setViewportSize({ width: p.w, height: p.h }); await stage.page.waitForTimeout(500); }
      const r = await stage.frame(s.plates ? plateState(s, p) : stateOf(s, p)), f = `${out}/${s.name}/${s.plates ? 'plate' + p.i : String(p).padStart(5, '0')}.jpg`; writeFileSync(f + '.part', r.data); renameSync(f + '.part', f); draw += r.ms;
      if (r.late.length) say(`${s.name} ${p}: drawn while waiting for ${r.late.join('; ')}`);
      if (free() < 1200) throw new Error(`only ${free()} MB left`);
    }
    if (s.plates) { await stage.page.setViewportSize({ width: +W, height: +H }); await stage.page.waitForTimeout(500); }
    say(`${s.name}: ${ps.length} pictures, staged in ${((t1 - t0) / 1000).toFixed(1)} s, ${((Date.now() - t1) / ps.length / 1000).toFixed(2)} s a picture (${(draw / ps.length / 1000).toFixed(2)} s drawing), ${free()} MB free`);
  }
} catch (e) { say('ERROR ' + e.message.split('\n')[0]); bad = 1; }
if (stage.problems.length) say('page: ' + [...new Set(stage.problems)].slice(0, 5).join(' | '));
await stage.close(); process.exit(bad);
