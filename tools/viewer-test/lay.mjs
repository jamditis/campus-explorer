// The live page with the changed files of this checkout laid over it: a small change is seen in seconds, without a site build.
//   node tools/viewer-test/lay.mjs                                     serves it on this machine and says where, until it is stopped
//   node tools/viewer-test/lay.mjs POSES.json OUTDIR [options]          pictures: before = the live page, after = with the changes (remote.sh, on the machine with a free place)
// Changed: what differs from the commit where this branch left the live one, committed or not. Everything else comes from https://redhawk.world.
// What the site build makes cannot be laid over: the tiles of models/main and models/bloomfield, and the files made from them. Such changes are named, and need a build (tools/web-export/site_on.sh).
import { execFileSync, spawn } from 'node:child_process';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const LIVE = 'https://redhawk.world/', ROOT = fileURLToPath(new URL('../..', import.meta.url));
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml', '.webm': 'audio/webm', '.m4a': 'audio/mp4' };
/** The changed files by what becomes of them: `laid`, `built` (the site build makes the served file, so only a build shows the change) and the rest, which no visitor loads. */
export function sort(files) {
  const served = files.filter(f => !/^(\.|blender\/|tools\/|tests\/|docs\/|notes\/|tasks\/|[^/]+\.md$|ruff\.toml$|package\.json$)/.test(f)), made = f => /^models\/(main|bloomfield)\//.test(f) || f === 'viewer/paths.json' || f === 'viewer/bloomfield.json'; // the last one lists the town's squares with the sizes and sums of their built files
  return { laid: served.filter(f => !made(f)), built: served.filter(made) };
}
/** The file of the checkout that the address `path` asks for. The release puts a mark of 12 digits in a name: ui.d40cb4412023.js is viewer/ui.js. */
export const plain = path => (path.replace(/^\/+/, '') || 'index.html').replace(/\.[0-9a-f]{12}(?=\.[a-z0-9]+$)/, '');

const isStyle = f => f === 'style.css' || f.startsWith('styles/');
/** What changed here since this branch left the live commit, and which of it also changed in the live page since then. */
export function changes(live, root = ROOT) {
  const git = (...a) => execFileSync('git', ['-C', root, ...a], { encoding: 'utf8', maxBuffer: 1 << 28 }), list = (...a) => git(...a).split('\0').filter(Boolean), base = git('merge-base', 'HEAD', live).trim();
  const mine = [...list('diff', '--name-only', '--no-renames', '-z', base), ...list('ls-files', '-z', '--others', '--exclude-standard')], theirs = new Set(list('diff', '--name-only', '--no-renames', '-z', base, live));
  const sheets = mine.some(isStyle); // all sheets come from here then
  return { mine, both: [...theirs].filter(f => mine.includes(f) || (sheets && isStyle(f))) };
}
/** The commit that the live page shows: the newest deployment that succeeded. */
function liveCommit() {
  const api = (path, jq) => execFileSync('gh', ['api', `repos/jamditis/campus-explorer/deployments${path}`, '--jq', jq], { encoding: 'utf8', timeout: 30000 }).trim();
  for (const row of api('?environment=cloudflare&per_page=5', '.[] | "\\(.id) \\(.sha)"').split('\n')) { const [id, sha] = row.split(' '); if (api(`/${id}/statuses?per_page=1`, '.[0].state') === 'success') return sha; }
  throw new Error('no finished release among the last five');
}

/** Serve the live page with `laid` (files of `root`) over it on a free local port. */
export function serveLaid(laid, { root = ROOT, live = LIVE } = {}) {
  const mine = new Set(laid), styles = laid.some(isStyle), kept = new Map(); // what came from the live page
  const own = f => mine.has(f) || (styles && isStyle(f)); // the live style.css holds all of them in one file
  const server = createServer(async (req, res) => {
    try {
      const url = new URL(req.url, 'http://x'), f = plain(decodeURIComponent(url.pathname));
      if (own(f)) {
        const file = join(root, f); if (!existsSync(file) || !statSync(file).isFile()) { res.writeHead(404).end('deleted here'); return; }
        res.writeHead(200, { 'content-type': TYPES[extname(f)] ?? 'application/octet-stream', 'cache-control': 'no-store' }).end(readFileSync(file)); return;
      }
      const at = url.pathname + url.search;
      if (!kept.has(at)) { const get = fetch(new URL(at.replace(/^\/+/, ''), live)).then(async r => ({ status: r.status, type: r.headers.get('content-type') ?? 'application/octet-stream', body: Buffer.from(await r.arrayBuffer()) })); kept.set(at, get); get.then(r => { if (r.status !== 200) kept.delete(at); }, () => kept.delete(at)); }
      const { status, type, body } = await kept.get(at); res.writeHead(status, { 'content-type': type, 'cache-control': 'no-store' }).end(body);
    } catch (e) { res.writeHead(502).end(String(e.message)); }
  });
  return new Promise(done => server.listen(0, '127.0.0.1', () => done({ url: `http://127.0.0.1:${server.address().port}/`, close: () => { server.close(); server.closeAllConnections(); } })));
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const args = process.argv.slice(2); if (args.length === 1 || args[0]?.startsWith('-')) { console.error('usage: node tools/viewer-test/lay.mjs [POSES.json OUTDIR [options of remote.sh]]'); process.exit(2); }
  const live = liveCommit(); try { execFileSync('git', ['-C', ROOT, 'cat-file', '-e', `${live}^{commit}`], { stdio: 'ignore' }); } catch { execFileSync('git', ['-C', ROOT, 'fetch', '-q', 'origin', 'main']); }
  const { mine, both } = changes(live), { laid, built } = sort(mine);
  console.error(`live: ${live.slice(0, 8)}. Laid over it: ${laid.join(' ') || 'nothing'}`);
  if (built.length) console.error(`NOT shown, they need a site build (site_on.sh): ${built.join(' ')}`);
  const hidden = sort(both).laid; if (hidden.length) console.error(`the live page has newer changes in these files, and yours hide them: merge main first: ${hidden.join(' ')}`);
  const site = await serveLaid(laid);
  if (!args.length) console.log(site.url);
  else {
    const [poses, out, ...options] = args, run = spawn('bash', [join(ROOT, 'tools/viewer-test/remote.sh'), poses, out, site.url, LIVE, ...options], { stdio: 'inherit' });
    for (const sig of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(sig, () => run.kill('SIGTERM'));
    run.on('close', code => process.exit(code ?? 1));
  }
}
