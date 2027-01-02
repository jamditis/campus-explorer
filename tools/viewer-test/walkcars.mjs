// Whether a walker can get into the parked cars and the other solid props of Bloomfield or of the campus, and out again.
//   node walkcars.mjs [--campus] [--cars 24] [--lite] [--near x,z] URL
// It walks, runs and jumps at each car from its four sides, at 60 and at 10 frames a second, and puts the walker into it as a link or a trip can.
// `in`: the walker stood in a box at the end of a try; `stuck`: still there after a push of a second in each of eight directions. A side with no ground to start from (a building stands there) is left out and told. Exits 1 when a try ended in a box, a walker was not placed, or a prop had no side to try.
import { readFileSync, readdirSync } from 'node:fs';
import { NodeIO } from '../web-export/node_modules/@gltf-transform/core/dist/index.js';
import { ALL_EXTENSIONS } from '../web-export/node_modules/@gltf-transform/extensions/dist/index.js';
import { MeshoptDecoder } from '../web-export/node_modules/meshoptimizer/index.js';
import { createBoxes, rowProps } from '../../viewer/props-math.js';
import { ROOT, open } from './lib.mjs';

const args = process.argv.slice(2), take = (n, d) => { const i = args.indexOf(n); return i < 0 ? d : args.splice(i, 2)[1]; }, lite = args.includes('--lite') && !!args.splice(args.indexOf('--lite'), 1), campus = args.includes('--campus') && !!args.splice(args.indexOf('--campus'), 1);
const many = Number(take('--cars', '24')), near = take('--near', campus ? '-300,-1245' : '-43,7433').split(',').map(Number), [url] = args;
if (!/^https?:/.test(url ?? '')) { console.error('usage: node walkcars.mjs [--campus] [--cars N] [--lite] [--near x,z] URL'); process.exit(2); }

const { kinds } = JSON.parse(readFileSync(`${ROOT}/viewer/kit.json`)), props = [];
await MeshoptDecoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }), dir = `${ROOT}/models/bloomfield`;
if (campus) props.push(...rowProps(JSON.parse(readFileSync(`${ROOT}/viewer/campus-props.json`)), kinds));
else for (const f of readdirSync(dir).filter(f => /^bloomfield_-?\d+_-?\d+\.glb$/.test(f))) { const { propList } = (await io.read(`${dir}/${f}`)).getRoot().listScenes()[0].getExtras(); if (propList) props.push(...rowProps(propList, kinds)); }
const boxes = createBoxes(props, kinds), cars = props.filter(p => p.kind.startsWith('car_')).sort((a, b) => Math.hypot(a.x - near[0], a.z - near[1]) - Math.hypot(b.x - near[0], b.z - near[1]));
const chosen = [...cars.slice(0, many / 2), ...Array.from({ length: Math.ceil(many / 2) }, (_, i) => cars[Math.floor((i + 1) * (cars.length - 1) / Math.ceil(many / 2))])]; // those near the place, and some all over the town
for (const k of ['signal_mast', 'bike_rack', 'hedge', 'shelter_bus', 'box_signal', 'cabinet_utility', 'planter_town', 'fence_iron', 'cafe_set', 'arborvitae']) { const p = props.find(q => q.kind === k); if (p) chosen.push(p); }

const { browser, page } = await open(`${url}/?welcome=0${lite ? '&lite=1' : ''}`, lite ? { width: 390, height: 844, touch: true, minutes: 60 } : { minutes: 60 });
let bad = 0;
try {
  await page.waitForFunction(() => window.__campus?.ready, null, { polling: 500, timeout: 600000 });
  if (campus) await page.waitForFunction(() => window.__campus.app.street && window.__campus.app.props.boxes, null, { polling: 500, timeout: 600000 });
  else {
    await page.evaluate(() => { window.__campus.app.toBloomfield(); });
    await page.waitForFunction(() => window.__campus.app.away === 'bloomfield' && !window.__campus.app.covered && !window.__campus.app.travelling, null, { polling: 500, timeout: 600000 });
  }
  await page.evaluate(async () => {
    const app = window.__campus.app, w = app.player; await app.setMode('walk'); const step = w.step; w.step = () => {}; // the page's own frames do not move the walker
    const rest = { moveX: 0, moveZ: 0, lookX: 0, lookY: 0, rise: 0, zoom: 0, run: false, jump: false };
    const at = () => [w.position.x, w.position.y, w.position.z], push = (yaw, s, dt, more = {}) => { w.yaw = yaw; for (let t = 0; t < s; t += dt) step(dt, { ...rest, moveZ: 1, ...more }); };
    window.__try = async ({ start, to, jumpAt, run, dt, y }) => {
      const stood = await w.teleport(start[0], start[1], y); if (stood !== true) return stood === false ? 'no ground' : 'not placed';
      if (to) {
        const yaw = Math.atan2(-(to[0] - start[0]), -(to[1] - start[1])); w.yaw = yaw; let left = jumpAt;
        for (let t = 0; t < 2.2; t += dt) { const d = Math.hypot(w.position.x - start[0], w.position.z - start[1]); const jump = left !== null && d >= left; if (jump) left = null; step(dt, { ...rest, moveZ: 1, run, jump }); }
      }
      for (let i = 0; i < 30; i++) step(1 / 30, rest); // it lands
      return at();
    };
    window.__push = k => { const a = at(); push(k * Math.PI / 4, 1, 1 / 60); return [a, at()]; };
  });
  const tally = {}, count = (how, what) => { const t = tally[how] ??= { tries: 0, in: 0, stuck: 0 }; t[what]++; };
  const inside = p => p && boxes.holding(...p);
  for (const [n, c] of chosen.entries()) {
    const [x0, y0, x1, y1] = kinds[c.kind].solid.map(v => v * c.scale), cos = Math.cos(c.turn), sin = Math.sin(c.turn), world = (u, v) => [c.x + u * cos - v * sin, c.z - u * sin - v * cos], tries = [['put into it', { start: world(0, 0.2 * y1), y: c.y }]];
    for (const [u, v] of [[x1 + 2.5, 0], [x0 - 2.5, 0], [0, y1 + 2.5], [0, y0 - 2.5], [x1 * 0.6, y1 + 2.5]]) {
      const start = world(u, v), to = world(u > x1 || u < x0 ? 0 : u, 0); if (boxes.holding(start[0], c.y, start[1])) continue;
      tries.push(['walked at it', { start, to, jumpAt: null, run: false, dt: 1 / 60, y: c.y }], ['ran at it, slow frames', { start, to, jumpAt: null, run: true, dt: 0.1, y: c.y }]);
      for (const jumpAt of [0.3, 0.8, 1.3, 1.8]) tries.push(['ran and jumped', { start, to, jumpAt, run: true, dt: 1 / 60, y: c.y }], ['ran and jumped, slow frames', { start, to, jumpAt, run: true, dt: 0.1, y: c.y }], ['walked and jumped', { start, to, jumpAt, run: false, dt: 1 / 60, y: c.y }]);
    }
    let ins = 0, held = 0, lost = 0, bare = 0, ran = 0;
    for (const [how, t] of tries) {
      const end = await page.evaluate(a => window.__try(a), t); if (end === 'no ground') { bare++; continue; } if (end === 'not placed') { lost++; continue; } count(how, 'tries'); ran += t.to ? 1 : 0; if (!inside(end)) continue;
      count(how, 'in'); ins++;
      let last = end; for (let k = 0; k < 8 && inside(last); k++) [, last] = await page.evaluate(k => window.__push(k), k);
      if (inside(last)) { count(how, 'stuck'); held++; }
    }
    bad += ins + lost + (ran ? 0 : 1); console.log(`${n + 1} ${c.kind} at ${c.x.toFixed(1)}, ${c.z.toFixed(1)}: ${tries.length - bare - lost} tries, ${ins} ended in it, ${held} stuck${bare ? `, ${bare} left out: no ground to start from` : ''}${lost ? `, ${lost} NOT PLACED` : ''}${ran ? '' : ', NO SIDE TRIED'}`);
  }
  console.table(tally);
} finally { await browser.close(); }
process.exit(bad ? 1 : 0);
