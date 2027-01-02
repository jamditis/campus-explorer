// What scripts are made of, for the key of a cache: each script named, every file it imports (and those import, and so on)
// and every file it opens beside itself (`new URL('x.json', import.meta.url)`), then the Node version. Packages are only
// checked: each must be in package-lock.json, which the caller puts into the key. A way to load a file that cannot be
// followed here stops with an error, so no cache is taken for a changed tool.
// Of our own scripts only the code that runs counts, so a comment, or a part of a viewer file that the script never uses, leaves
// the key as it is: esbuild puts a script and its imports into one file and drops each statement that nothing uses and that
// does nothing by itself. What it is not sure of stays, so the key can only be too wide. Files from vendor/ and data files count whole.
//   node --experimental-vm-modules --no-warnings tools/web-export/tool_files.mjs [--names] [--apart=FILE:a,b] SCRIPT.mjs...   (--names: only the names of the files;
//   --apart: FILE, as its importers name it, stays out of the text, for the caller's key has what its exports a and b answer. Any other use of it stops)
import { existsSync, readFileSync } from 'node:fs';
import { builtinModules } from 'node:module';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { SourceTextModule } from 'node:vm';

const here = dirname(fileURLToPath(import.meta.url));
const locked = JSON.parse(readFileSync(join(here, 'package-lock.json'), 'utf8')).packages;
const MAP = resolve(here, '../../tests/three-hook.mjs'), PAGE = { three: '../../vendor/three.module.js' }, ADDONS = 'three/addons/'; // the page's import map, as that file gives it
const VENDOR = /\/vendor\//; // other people's files: nothing in them loads a file but their imports
const BESIDE = /\bnew URL\(\s*'(\.?[^':$\\]+)'\s*,\s*import\.meta\.url\s*\)/g; // a plain name only
const NAMED = /\bimport\(\s*'([^'$\\]+)'\s*\)/g, HOOK = /\bregister\('(\.\.\/\.\.\/tests\/three-hook\.mjs)', import\.meta\.url\)/g; // a plain name only
const SELF = /\bresolve\(process\.argv\[1\]\) === fileURLToPath\(import\.meta\.url\)|\bimport\.meta\.url === pathToFileURL\(process\.argv\[1\]\)\.href/; // is this the script that was started
const HIDDEN = /\bimport\s*(?:\/\*[\s\S]*?\*\/\s*)?\(|\brequire\b|\bcreateRequire\b|\bimport\.meta\b|\bregister\s*\(|\bgetBuiltinModule\b|\bnew Worker\b|\bchild_process\b/;
const stop = (file, why) => { console.error(`tool files: ${relative(here, file)}: ${why}`); process.exit(1); };

const args = process.argv.slice(2), names = args.includes('--names');
const [apart, answers] = (args.find(a => a.startsWith('--apart='))?.slice(8) ?? '').split(':');
const scripts = args.filter(a => !a.startsWith('--')), seen = new Map(), whole = new Set(), todo = scripts.map(f => resolve(here, f));
if (!todo.length) stop(here, 'no script named');
while (todo.length) {
  const file = todo.pop(); if (seen.has(file)) continue;
  if (!existsSync(file)) stop(file, 'no such file');
  const text = readFileSync(file, 'utf8'); seen.set(file, text);
  if (!/\.m?js$/.test(file)) continue;
  const ours = !VENDOR.test(file) && file !== MAP, hidden = ours && HIDDEN.exec([BESIDE, NAMED, HOOK, SELF].reduce((t, known) => t.replace(known, ''), text));
  if (hidden) stop(file, `loads something in a way that the key cannot follow: ${hidden[0]}`);
  if (ours) for (const known of [BESIDE, HOOK]) for (const [, name] of text.matchAll(known)) { const at = resolve(dirname(file), name); todo.push(at); whole.add(at); }
  let m; try { m = new SourceTextModule(text, { identifier: pathToFileURL(file).href }); } catch (e) { stop(file, e.message); }
  for (const asked of [...m.moduleRequests?.map(r => r.specifier) ?? m.dependencySpecifiers, ...(ours ? [...text.matchAll(NAMED)].map(n => n[1]) : [])]) {
    const to = PAGE[asked] ?? (asked.startsWith(ADDONS) ? `../../vendor/addons/${asked.slice(ADDONS.length)}` : asked);
    if (to !== asked) { todo.push(resolve(here, to)); continue; }
    if (/^\.\.?\//.test(to)) { todo.push(resolve(dirname(file), to)); continue; }
    if (builtinModules.includes(to.replace(/^node:/, ''))) continue;
    const name = to.split('/').slice(0, to.startsWith('@') ? 2 : 1).join('/');
    if (!locked[`node_modules/${name}`]) stop(file, `imports ${to}, which package-lock.json does not name`);
  }
}
const all = [...seen.keys()].sort(), name = f => relative(here, f);
if (names) console.log(all.map(name).join('\n'));
else {
  const { build } = await import('esbuild'); // here, for --names does without the export's Node tools
  const outside = { name: 'outside', setup: b => b.onResolve({ filter: /^\./ }, a => (VENDOR.test(a.path) || a.path === apart ? { path: a.path, external: true } : null)) };
  const { outputFiles } = await build({ entryPoints: scripts, absWorkingDir: here, outdir: here, write: false, bundle: true, format: 'esm', platform: 'node', packages: 'external', plugins: [outside],
    treeShaking: true, ignoreAnnotations: true, minifyWhitespace: true, legalComments: 'none', charset: 'utf8', logLevel: 'error' });
  const from = text => [...text.matchAll(/\bimport([^;'"]*)from\s*(['"])(.*?)\2/g)].filter(m => m[3] === apart); // as esbuild writes it
  const taken = outputFiles.flatMap(({ text }) => from(text).flatMap(m => m[1].replace(/[{}\s]+/g, ' ').split(',').map(n => n.trim().split(' as ')[0])));
  if (apart && (!taken.length || taken.some(n => !answers.split(',').includes(n)))) stop(resolve(here, apart), `not only ${answers} are taken from it: ${taken}`);
  for (const { path, text } of outputFiles) console.log(`${name(path)}\n${text}`);
  for (const f of all) if (whole.has(f) || VENDOR.test(f) || !/\.m?js$/.test(f)) console.log(`${name(f)}\n${seen.get(f)}`);
  console.log(process.version);
}
