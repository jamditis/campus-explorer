// Walks every edge of viewer/paths.json on the model, each way, as the walker moves along the line (viewer/player.js
// tryStep): 0.2 m substeps from the top surface (under a bridge also from the road below: standing.mjs); a ray down from a step (0.5 m) over the feet, where rising ground
// steeper than normal.y 0.45 or no ground ahead stops it; and its body at knee height against a bank of wide, low
// pieces (bigOnly: ground, paving, seating; not a bench or a post, which a walker goes round) whose top stands more than
// a step over the feet. At such a stop it tries up to 1 m to either side (a post, a bin, a stair's middle rail). A stop blocks the edge that way. Writes viewer/paths-blocked.json; route-math.js parsePaths
// routes round those edges (down the same edge is fine), so a route does not send a walker up a bank it cannot climb
// (the amphitheater's seating on the way to Dickson Hall).
//   node tools/viewer-test/routecheck.mjs [--place bloomfield] [--url <site>] [--out viewer/paths-blocked.json]
// Where the graph has no widths (the campus), it also writes `rooms`, one number for each edge in the order of the graph: how far a walker may leave the middle
// before the paving ends (decimetres, 16 times the side to the right of a to b and the other side, as `rooms` in tools/places/town_walks.py), -1 for streets and stairs.
// The graph is the one of this checkout, so a new one can be walked on a published model. --place: the graph of a town (viewer/paths-<place>.json) on the town's squares; writes viewer/paths-blocked-<place>.json.
// It needs the whole model (`?all`): the built site (tools/web-export/site.sh) or --url, the published site. Run it in a
// browser slot (slot.mjs), on a GPU if there is one; on halo it takes about 4 minutes. Runs that write to one folder go one after the other.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { hold } from './slot.mjs';
import { standing } from './standing.mjs';
import { ROOT, launch, serve, still, waitFor } from './lib.mjs';

const flag = (name, d = null) => { const i = process.argv.indexOf(name); return i > 0 ? process.argv[i + 1] : d; };
const server = flag('--url') ? null : await serve();
const url = flag('--url') ?? server.url;
const place = flag('--place'), part = place ? `-${place}` : '', list = join(ROOT, `viewer/paths-blocked${part}.json`), out = flag('--out', list);
const graph = JSON.parse(readFileSync(join(ROOT, `viewer/paths${part}.json`), 'utf8'));
const turn = hold(dirname(out)); await turn.got;
const browser = await launch(process.env.CAMPUS_GPU ? { angle: process.env.CAMPUS_GPU } : null);
try {
  const page = await (await browser.newContext({ viewport: { width: 800, height: 600 } })).newPage();
  page.setDefaultTimeout(30 * 60 * 1000);
  const at = url + (url.includes('?') ? '&' : '?');
  if (place) { // the campus stays at a few tiles: the town brings all its squares by itself
    const { squares, spawn: { x, y, z } } = JSON.parse(readFileSync(join(ROOT, `viewer/${place}.json`), 'utf8'));
    await page.goto(`${still(`${at}lite=0&tiles=2&quality=low&sw=0`)}#v=1&p=${place}&m=orbit&c=${x},${y + 60},${z + 60}&t=${x},${y},${z}`);
    await page.waitForFunction(([place, n]) => { const a = window.__campus?.app; return a?.away === place && !a.travelling && a.scene.getObjectByName('away').children.filter(o => new RegExp(`^${place}_-?\\d`).test(o.name)).length >= n; }, [place, squares.length], { polling: 1000 });
    if (!await page.evaluate(() => !!window.__campus.app.scene.getObjectByName('away').getObjectByName('prop_solids'))) throw new Error('the street props of the town did not load');
  } else {
    await page.goto(still(`${at}lite=0&all&quality=low&sw=0`));
    await waitFor(page, 'loaded');
  }
  const res = await page.evaluate(async ([standingSource, j]) => {
    const standing = (0, eval)(`(${standingSource})`);
    const { app, THREE } = window.__campus, w = app.world, STEP = 0.5, SUB = 0.2, FOOT = [[0, 0], [0.02, 0], [-0.02, 0], [0, 0.02], [0, -0.02]],
      ASIDE = [0.5, -0.5, 1, -1];
    const o = new THREE.Vector3(), DOWN = new THREE.Vector3(0, -1, 0);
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
    // what one stands on at (x, z), seen from the height y + STEP
    const under = (x, z, y) => {
      const h = w.raycast(o.set(x, y + STEP, z), DOWN, STEP + 2); if (!h) return null;
      const mat = [].concat(h.object.material)[0]?.name ?? '';
      return { y: h.point.y, kind: /^SW_(lawn|mulch)/.test(mat) ? 'green' : /^SW_asphalt/.test(mat) ? 'asphalt' : /^SW_(concrete_(?!wall|curb)|pavers)/.test(mat) ? 'paved' : mat };
    };
    const roomOf = ([a, b, flags]) => {
      const len = Math.hypot(X(b) - X(a), Z(b) - Z(a)); if (flags & 5) return -1; if (!len) return 0;
      const ux = (X(b) - X(a)) / len, uz = (Z(b) - Z(a)) / len, most = flags & 8 ? [10, 10] : [15, 15], n = Math.ceil(len / 0.5);
      let y = standing(surfaces(X(a), Z(a)))[0], seen = false; if (y === undefined) return 0;
      for (let k = 0; k <= n; k++) {
        const x = X(a) + ux * len * k / n, z = Z(a) + uz * len * k / n, mid = under(x, z, y); if (!mid) continue;
        y = mid.y; if (mid.kind === 'green') continue; // a path that the model does not have
        seen = true;
        [1, -1].forEach((way, side) => {
          for (let d = 1; d <= most[side]; d++) {
            const at = under(x - uz * way * d / 10, z + ux * way * d / 10, y);
            if (at && Math.abs(at.y - y) < 0.3 && (flags & 8 ? at.kind !== 'green' : at.kind === 'paved' || at.kind === mid.kind)) continue;
            most[side] = d - 1;
          }
        });
      }
      return seen ? most[0] * 16 + most[1] : 0;
    };
    const edges = [], rooms = j.edges.some(e => e.length > 4) ? null : [];
    for (let i = 0; i < j.edges.length; i++) {
      const [a, b, flags] = j.edges[i];
      // each way on its own: a rise the walker cannot climb going up is a drop it walks down the other way
      const up = walk(X(a), Z(a), X(b), Z(b)), down = walk(X(b), Z(b), X(a), Z(a));
      if (up) edges.push([X(a), Z(a), X(b), Z(b), flags, up.why, ...up.at]);
      if (down) edges.push([X(b), Z(b), X(a), Z(a), flags, down.why, ...down.at]);
      rooms?.push(roomOf(j.edges[i]));
      if (i % 200 === 0) await new Promise(r => setTimeout(r, 0));
    }
    return { count: j.edges.length, edges, rooms };
  }, [standing.toString(), graph]);
  // ways shut by hand, over planting the walker could cross: the model cannot tell, so they are carried over
  const kept = (existsSync(list) ? JSON.parse(readFileSync(list, 'utf8')).edges : []).filter(e => e[5] === 'planting');
  const edges = [...res.edges, ...kept];
  const body = {
    source: `tools/viewer-test/routecheck.mjs: edges of paths${part}.json the walker cannot follow on the model`,
    checked: new Date().toISOString().slice(0, 10), of: res.count,
    format: '[fx, fz, tx, tz, flags, why, x, z]: the edge (its ends and flags) walked from (fx, fz) to (tx, tz), why the walker stops, and where',
    edges, ...(res.rooms ? { rooms: res.rooms } : {}),
  };
  writeFileSync(out, JSON.stringify(body) + '\n');
  console.log(`${edges.length} ways blocked on ${res.count} edges: ${out}`);
} finally { await browser.close(); server?.close(); turn.drop(); }
