// The rooms file the site build serves (viewer/rooms.json is built by tools/web-export/site.sh, not committed):
// built here by the same builder from the committed interior plans and tiles, once per test process.
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

let data;
export function builtRooms() {
  if (!data) {
    const out = join(mkdtempSync(join(tmpdir(), 'rooms-')), 'rooms.json');
    execFileSync('python3', [fileURLToPath(new URL('../tools/places/build_rooms.py', import.meta.url)), '--out', out]);
    data = JSON.parse(readFileSync(out, 'utf8'));
  }
  return data;
}
