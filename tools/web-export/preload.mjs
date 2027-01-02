// The scripts that the page needs to start, as a flat list in its head. The browser finds a module's imports only once it
// has read that module, so a graph five steps deep costs five trips to the server, one after the other; `modulepreload`
// asks for all of them in the first one. site.sh runs it on the served index.html, before the offline shell is hashed.
//   node tools/web-export/preload.mjs SITE      (SITE: a folder with index.html)
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const MAP = /<script type="importmap">([^<]*)<\/script>\n?/, ENTRY = /<script type="module" src="([^"]+)"/g;
// what stands in a static import or a re-export: a whole statement at the start of a line, so neither import() nor a comment counts
const STATEMENT = /^\s*(?:import|export)\s*(?:[\w$*{}\s,]*?\sfrom\s*)?['"]([^'"]+)['"]/gm;

/** The specifiers that the module text `code` imports before it runs. */
export const importsOf = code => [...code.replace(/\/\*[\s\S]*?\*\//g, '').matchAll(STATEMENT)].map(m => m[1]);

/** The files of `site` that index.html's modules import before they run, nearest to the entry first, as paths from the site's root. */
export function startModules(site, html = readFileSync(join(site, 'index.html'), 'utf8')) {
  const imports = JSON.parse(MAP.exec(html)?.[1] ?? '{}').imports ?? {}, keys = Object.keys(imports).sort((a, b) => b.length - a.length);
  const find = (name, from) => {
    const key = keys.find(k => k === name || (k.endsWith('/') && name.startsWith(k)));
    return key ? resolve(site, imports[key] + name.slice(key.length)) : resolve(dirname(from), name);
  };
  const files = new Set([...html.matchAll(ENTRY)].map(m => resolve(site, m[1])));
  for (const file of files) { // a set grows while it is walked
    for (const name of importsOf(readFileSync(file, 'utf8'))) {
      const to = find(name, file); if (!existsSync(to)) throw new Error(`${relative(site, file)} imports ${name}, and there is no ${relative(site, to)}`);
      files.add(to);
    }
  }
  return [...files].map(f => relative(site, f));
}

/** `html` with a preload of each of `files` behind its import map: a browser takes no import map after the first module it was asked for. Of low priority: what the first paint shows goes ahead on a slow line. */
export function withPreloads(html, files) {
  if (!MAP.test(html)) throw new Error('index.html has no import map');
  return html.replace(MAP, map => `${map.trimEnd()}\n${files.map(f => `<link rel="modulepreload" href="./${f}" fetchpriority="low">`).join('\n')}\n`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const site = resolve(process.argv[2]), page = join(site, 'index.html'), html = readFileSync(page, 'utf8'), files = startModules(site, html);
  writeFileSync(page, withPreloads(html, files)); console.log(`preload: ${files.length} scripts asked for in the page's head`);
}
