// The rooms and indoor graph files the site build serves (viewer/rooms.json and viewer/indoor.json are built by
// tools/web-export/site.sh, not committed): built here by the same builders from the committed interior plans and
// tiles, once per test process.
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const built = new Map();
function build(tool, file) {
  if (!built.has(file)) {
    const out = join(mkdtempSync(join(tmpdir(), 'rooms-')), file);
    execFileSync('python3', [fileURLToPath(new URL(`../tools/places/${tool}`, import.meta.url)), '--out', out]);
    built.set(file, JSON.parse(readFileSync(out, 'utf8')));
  }
  return built.get(file);
}
export const builtRooms = () => build('build_rooms.py', 'rooms.json');
/** viewer/indoor.json, built the same way (tools/places/build_indoor.py, about 13 s). */
export const builtIndoor = () => build('build_indoor.py', 'indoor.json');
