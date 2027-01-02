// The words on the campus that keep their depth, for flat_words.mjs: a building's module names them beside its materials, RAISED = ("letter",), by their keys in
// MATERIALS. In Bloomfield the mark is `raised=` where the word is written (tools/town/letters.py). Pure but for the files, tested in tests/glyphs.test.mjs.
import { existsSync, readdirSync, readFileSync } from 'node:fs';

/** The names, as the tiles have them, of the materials that a module marks. */
export function marked(text) {
  const list = /^RAISED = \(([^)]*)\)/m.exec(text)?.[1]; if (!list) return [];
  return [...list.matchAll(/"(\w+)"/g)].map(([, key]) => {
    const row = new RegExp(`^    "${key}": \\("(\\w+)", "(\\w+)"`, 'm').exec(text); if (!row) throw new Error(`RAISED: no material ${key}`);
    return `SW_${row[1]}_${row[2]}`;
  });
}
/** Those of all modules under `root` (a URL of blender/scripted/). */
export function raisedWords(root) {
  const files = readdirSync(root, { withFileTypes: true }).filter(d => d.isDirectory()).flatMap(d => ['materials.py', 'parts.py'].map(f => new URL(`${d.name}/${f}`, root)));
  return new Set(files.filter(existsSync).flatMap(f => marked(readFileSync(f, 'utf8'))));
}
