// Each script, style sheet and data file of the page gets a second name with the hash of what is in it, in the same folder (viewer/ui.js ->
// viewer/ui.0123456789ab.js), and index.html asks for those names. So a page gets all its files from one release, also while the next one goes out:
// a name never holds two contents, and the names of earlier releases stay for a day (tools/edge/publish.sh).
// An import map in index.html leads each plain name to its hashed one, so no script changes, and a change in one file gives a new name to that file alone.
// A worker has no import map: its scripts get copies in which the hashed names are written. The plain names stay, for pages of earlier releases.
// site.sh runs it last before the list of the offline shell, when nothing of the page changes any more.
//   node tools/web-export/release_names.mjs SITE
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { importsOf } from './preload.mjs';

const MAP = /(<script type="importmap">)([^<]*)(<\/script>)/, WORKER = /new Worker\(import\.meta\.resolve\('([^']+)'\)/g;
const NAMED = /^(?:(?:viewer|vendor)\/.+\.(?:js|json)|[^/]+\.(?:js|css))$/, NOT = new Set(['sw.js']); // a service worker keeps its address
const hash = body => createHash('sha256').update(body).digest('hex').slice(0, 12);
export const nameWith = (file, h) => file.replace(/(\.\w+)$/, `.${h}$1`);

/** Writes the copies and the new index.html. Resolves to { plain name: hashed name }. */
export function giveNames(site) {
  const files = readdirSync(site, { recursive: true, withFileTypes: true }).filter(d => d.isFile()).map(d => relative(site, join(d.parentPath, d.name))).filter(f => NAMED.test(f) && !NOT.has(f)).sort();
  const text = f => readFileSync(join(site, f), 'utf8'), names = {};
  const inWorker = {}, under = new Set(); // plain name -> the name of the copy for workers
  /** The copy of `file` for workers: its imports by the names of their own copies, the deepest first. */
  const forWorker = file => {
    if (inWorker[file]) return inWorker[file];
    if (under.has(file)) throw new Error(`${file} imports itself by way of others: a worker cannot have it by a hashed name`);
    under.add(file); let code = text(file);
    const asked = new Set([...importsOf(code), ...[...code.matchAll(/\bimport\('([^']+)'\)/g)].map(m => m[1])]);
    for (const name of asked) {
      const to = relative(site, resolve(site, dirname(file), name)); if (!name.startsWith('.') || !existsSync(join(site, to))) throw new Error(`${file} is for a worker and imports ${name}, which is no file of the site`);
      const copy = relative(dirname(file), forWorker(to)), new_ = copy.startsWith('.') ? copy : `./${copy}`;
      code = code.replaceAll(`'${name}'`, `'${new_}'`).replaceAll(`"${name}"`, `"${new_}"`);
    }
    under.delete(file); const name = nameWith(file, hash(code)); writeFileSync(join(site, name), code);
    return (inWorker[file] = name);
  };
  const workers = new Set(files.filter(f => f.endsWith('.js') && !f.startsWith('vendor/')).flatMap(f => [...text(f).matchAll(WORKER)].map(m => relative(site, resolve(site, dirname(f), m[1])))));
  for (const f of workers) forWorker(f);
  Object.assign(names, inWorker); // the page takes those copies too, so that what it shares with a worker comes once
  for (const f of files) if (!names[f]) { names[f] = nameWith(f, hash(readFileSync(join(site, f)))); copyFileSync(join(site, f), join(site, names[f])); }

  const page = join(site, 'index.html'), html = readFileSync(page, 'utf8'), map = MAP.exec(html); if (!map) throw new Error('index.html has no import map');
  const first = JSON.parse(map[2]).imports, imports = {}, own = f => f.replace(/^\.\//, '');
  for (const [key, to] of Object.entries(first)) {
    if (!key.endsWith('/')) { imports[key] = `./${names[own(to)]}`; continue; }
    for (const f of files) if (f.startsWith(own(to)) && f.endsWith('.js')) imports[key + f.slice(own(to).length)] = `./${names[f]}`;
  }
  for (const f of files) if (!f.endsWith('.css')) imports[`./${f}`] = `./${names[f]}`;
  const asks = html.replace(/\b((?:href|src)=")\.\/([^"?]+\.(?:js|css))"/g, (all, before, f) => { if (!names[f]) throw new Error(`index.html asks for ${f}, which has no hashed name`); return `${before}./${names[f]}"`; });
  writeFileSync(page, asks.replace(MAP, (all, a, b, c) => a + JSON.stringify({ imports }) + c));
  return names;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const names = giveNames(resolve(process.argv[2])); console.log(`names with a hash: ${Object.keys(names).length} files of the page`);
}
