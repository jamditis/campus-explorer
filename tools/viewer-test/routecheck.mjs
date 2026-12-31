// Walks every edge of viewer/paths.json on the model, each way, as the walker moves along the line (viewer/player.js
// tryStep): 0.2 m substeps from the top surface (under a bridge also from the road below: standing.mjs); a ray down from a step (0.5 m) over the feet, where rising ground
// steeper than normal.y 0.45 or no ground ahead stops it; and its body at knee height against a bank of wide, low
// pieces (bigOnly: ground, paving, seating; not a bench or a post, which a walker goes round) whose top stands more than
// a step over the feet. At such a stop it tries up to 1 m to either side (a post, a bin, a stair's middle rail). A stop blocks the edge that way. Writes viewer/paths-blocked.json; route-math.js parsePaths
// routes round those edges (down the same edge is fine), so a route does not send a walker up a bank it cannot climb
// (the amphitheater's seating on the way to Dickson Hall).
//   node tools/viewer-test/routecheck.mjs [--town bloomfield] [--url <site>] [--out viewer/paths-blocked.json]
// `--town`: that town's <town>-paths.json instead, into <town>-paths-blocked.json.
// It needs the whole model (`?all`): the built site (tools/web-export/site.sh) or --url, the published site. Run it under the
// shots lock (SHOTS_LOCK, as shots.mjs), on a GPU if there is one; on halo it takes about 4 minutes.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { standing } from './standing.mjs';
import { ROOT, launch, serve, still, waitFor } from './lib.mjs';

const flag = (name, d = null) => { const i = process.argv.indexOf(name); return i > 0 ? process.argv[i + 1] : d; };
const server = flag('--url') ? null : await serve();
const url = flag('--url') ?? server.url;
const town = flag('--town'), name = `viewer/${town ? `${town}-` : ''}paths`, old = join(ROOT, `${name}-blocked.json`), out = flag('--out', old);
const browser = await launch(process.env.CAMPUS_GPU ? { angle: process.env.CAMPUS_GPU } : null);
try {
  const page = await (await browser.newContext({ viewport: { width: 800, height: 600 } })).newPage();
  page.setDefaultTimeout(30 * 60 * 1000);
  await page.goto(still(url + (url.includes('?') ? '&' : '?') + `lite=0&${town ? 'tiles=2' : 'all'}&quality=low&sw=0`) + (town ? `#p=${town}` : ''));
  await waitFor(page, town ? 'ready' : 'loaded');
  if (town) { // every square of it
    const { squares } = JSON.parse(readFileSync(join(ROOT, `viewer/${town}.json`), 'utf8'));
    await page.waitForFunction(([town, n]) => { const { app } = window.__campus; return app.away === town && !app.travelling && app.scene.children.filter(o => new RegExp(`^${town}_-?\\d`).test(o.name)).length >= n; }, [town, squares.length]);
  }
  const res = await page.evaluate(async ([standingSource, name]) => {
    const standing = (0, eval)(`(${standingSource})`);
    const { app, THREE } = window.__campus, w = app.world, STEP = 0.5, SUB = 0.2, FOOT = [[0, 0], [0.02, 0], [-0.02, 0], [0, 0.02], [0, -0.02]],
      ASIDE = [0.5, -0.5, 1, -1];
    const o = new THREE.Vector3(), DOWN = new THREE.Vector3(0, -1, 0);
    const j = await (await fetch(`./${name}.json`)).json();
    const X = i => j.nodes[2 * i], Z = i => j.nodes[2 * i + 1];
    const surfaces = (x, z) => {
      const out = [];
      for (let top = app.bounds.max.y + 50, h; out.length < 16 && (h = w.raycast(o.set(x, top, z), DOWN, 1500)); top = h.point.y - 0.05) out.push({ y: h.point.y, name: h.object.name });
      return out;
    };
    // null when the walker gets there from one of the heights it can start at (standing.mjs), else the first stop
    const walk = (x0, z0, x1, z1) => {
      const stops = [];
      for (const y of standing(surfaces(x0, z0))) {
        const stop = walkFrom(y, x0, z0, x1, z1);
        if (!stop) return null;
        stops.push(stop);
      }
      return stops[0] ?? null;
    };
    const walkFrom = (y, x0, z0, x1, z1) => {
      const len = Math.hypot(x1 - x0, z1 - z0) || 1;
      const ahead = new THREE.Vector3((x1 - x0) / len, 0, (z1 - z0) / len);
      const step = (x, z) => {
        // the body: a bank of ground or seating (wide, low pieces: bigOnly) facing it at knee height stops it; a bench
        // or a post does not count, the walker goes round those
        const f = w.raycast(o.set(x - ahead.x * SUB, y + STEP + 0.1, z - ahead.z * SUB), ahead, SUB + 0.3, { bigOnly: true });
        // (a door where the edge ends is no bank: the route has arrived)
        if (f && Math.abs(f.normal.y) < 0.45 && Math.hypot(f.point.x - x1, f.point.z - z1) > 0.1) {
          // and only a bank whose top, just past its face, stands more than a step over the feet (seating, a ledge)
          const top = w.groundAt(f.point.x + ahead.x * 0.3, f.point.z + ahead.z * 0.3, y + 3);
          if (top !== null && top > y + STEP) return { why: 'bank' };
        }
        // (a ray can fall through a joint between two slabs, a few millimetres wide: a foot does not)
        let hit = null;
        for (const [dx, dz] of FOOT) if ((hit = w.raycast(o.set(x + dx, y + STEP, z + dz), DOWN, STEP + 60))) break;
        if (!hit) return { why: 'no ground' };
        if (hit.point.y > y + 0.02 && hit.normal.y < 0.45) return { why: 'steep' };
        return { g: hit.point.y };
      };
      const n = Math.max(1, Math.ceil(len / SUB));
      for (let k = 1; k <= n; k++) {
        const x = x0 + (x1 - x0) * k / n, z = z0 + (z1 - z0) * k / n;
        let r = step(x, z);
        // a lamp post, a litter bin or a stair's middle rail on the line: the walker goes round it, up to a metre to either side
        for (const d of r.why === 'steep' || r.why === 'bank' ? ASIDE : []) {
          const beside = step(x - ahead.z * d, z + ahead.x * d);
          if (beside.g !== undefined) { r = beside; break; }
        }
        if (r.g === undefined) return { at: [+x.toFixed(1), +z.toFixed(1)], why: r.why };
        y = r.g;
      }
      return null;
    };
    const edges = [];
    for (let i = 0; i < j.edges.length; i++) {
      const [a, b, flags] = j.edges[i];
      // each way on its own: a rise the walker cannot climb going up is a drop it walks down the other way
      const up = walk(X(a), Z(a), X(b), Z(b)), down = walk(X(b), Z(b), X(a), Z(a));
      if (up) edges.push([X(a), Z(a), X(b), Z(b), flags, up.why, ...up.at]);
      if (down) edges.push([X(b), Z(b), X(a), Z(a), flags, down.why, ...down.at]);
      if (i % 200 === 0) await new Promise(r => setTimeout(r, 0));
    }
    return { count: j.edges.length, edges };
  }, [standing.toString(), name]);
  // ways shut by hand, over planting the walker could cross: the model cannot tell, so they are carried over
  const kept = (existsSync(old) ? JSON.parse(readFileSync(old, 'utf8')).edges : []).filter(e => e[5] === 'planting');
  const edges = [...res.edges, ...kept];
  const body = {
    source: `tools/viewer-test/routecheck.mjs: edges of ${name.slice(7)}.json the walker cannot follow on the model`,
    checked: new Date().toISOString().slice(0, 10), of: res.count,
    format: '[fx, fz, tx, tz, flags, why, x, z]: the edge (its ends and flags) walked from (fx, fz) to (tx, tz), why the walker stops, and where',
    edges,
  };
  writeFileSync(out, JSON.stringify(body) + '\n');
  console.log(`${edges.length} ways blocked on ${res.count} edges: ${out}`);
} finally { await browser.close(); server?.close(); }
