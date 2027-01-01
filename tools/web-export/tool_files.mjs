// The text of scripts and of all that they are made of, for the key of a cache: each script named, every file it imports
// (and those import, and so on) and every file it opens beside itself (`new URL('x.json', import.meta.url)`), then the
// Node version. Packages are only checked: each must be in package-lock.json, which the caller puts into the key.
// A way to load a file that cannot be followed here stops with an error, so no cache is taken for a changed tool.
//   node --experimental-vm-modules --no-warnings tools/web-export/tool_files.mjs [--names] SCRIPT.mjs...   (--names: only the names of the files)
import { existsSync, readFileSync } from 'node:fs';
import { builtinModules } from 'node:module';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { SourceTextModule } from 'node:vm';

const here = dirname(fileURLToPath(import.meta.url));
const locked = JSON.parse(readFileSync(join(here, 'package-lock.json'), 'utf8')).packages;
const BESIDE = /\bnew URL\(\s*'(\.?[^':$\\]+)'\s*,\s*import\.meta\.url\s*\)/g; // a plain name only
const HIDDEN = /\bimport\s*(?:\/\*[\s\S]*?\*\/\s*)?\(|\brequire\b|\bcreateRequire\b|\bimport\.meta\b|\bregister\s*\(|\bgetBuiltinModule\b|\bnew Worker\b|\bchild_process\b/;
const stop = (file, why) => { console.error(`tool files: ${relative(here, file)}: ${why}`); process.exit(1); };

const args = process.argv.slice(2), names = args.includes('--names');
const seen = new Map(), todo = args.filter(a => a !== '--names').map(f => resolve(here, f));
if (!todo.length) stop(here, 'no script named');
while (todo.length) {
  const file = todo.pop(); if (seen.has(file)) continue;
  if (!existsSync(file)) stop(file, 'no such file');
  const text = readFileSync(file, 'utf8'); seen.set(file, text);
  if (!/\.m?js$/.test(file)) continue;
  const hidden = HIDDEN.exec(text.replace(BESIDE, ''));
  if (hidden) stop(file, `loads something in a way that the key cannot follow: ${hidden[0]}`);
  for (const [, name] of text.matchAll(BESIDE)) todo.push(resolve(dirname(file), name));
  let m; try { m = new SourceTextModule(text, { identifier: pathToFileURL(file).href }); } catch (e) { stop(file, e.message); }
  for (const to of m.moduleRequests?.map(r => r.specifier) ?? m.dependencySpecifiers) {
    if (/^\.\.?\//.test(to)) { todo.push(resolve(dirname(file), to)); continue; }
    if (builtinModules.includes(to.replace(/^node:/, ''))) continue;
    const name = to.split('/').slice(0, to.startsWith('@') ? 2 : 1).join('/');
    if (!locked[`node_modules/${name}`]) stop(file, `imports ${to}, which package-lock.json does not name`);
  }
}
for (const file of [...seen.keys()].sort()) console.log(names ? relative(here, file) : `${relative(here, file)}\n${seen.get(file)}`);
if (!names) console.log(process.version);
