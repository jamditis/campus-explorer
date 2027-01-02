// A step of the site build on several cores (site.sh `spread`). Each process reads all of the tiles and changes its share of them:
// SHARE=2/4 is the second of four, and SHARE_TO is a folder of its own, for the others still read the tiles as they were.
// Only for a step that changes each tile by itself, from what all tiles were before it: then the files are the same for any number of processes.
import { statSync } from 'node:fs';

const [own, of] = (process.env.SHARE ?? '1/1').split('/').map(Number);
if (!(own >= 1 && own <= of) || (of > 1 && !process.env.SHARE_TO)) throw new Error(`share: no such share: ${process.env.SHARE}`);

const WHOLE = 8; // times the work for each byte of a file of the whole campus (context.glb): its ground lies under most of the other tiles
/** Which of `of` shares has each file ({ name, size in bytes }): tiles that lie beside each other, by the place in their names, in one, so that it needs
 * the ground of one part of the campus; the shares are about as large as each other. */
export function dealt(files, of) {
  const at = files.map(({ name }) => { const [, x, y] = /t_(-?\d+)_(-?\d+)\.glb$/.exec(name) ?? [0, 0, -1e3]; return [+y, +x]; }); // a file of the whole campus comes first
  const order = files.map((_, i) => i).sort((a, b) => at[a][0] - at[b][0] || at[a][1] - at[b][1] || (files[a].name < files[b].name ? -1 : 1));
  const work = files.map(({ size }, i) => size * (at[i][0] === -1e3 ? WHOLE : 1)), all = work.reduce((s, w) => s + w, 0), out = Array(files.length); let sum = 0;
  for (const i of order) { out[i] = Math.min(of - 1, Math.floor((sum + work[i] / 2) / all * of)); sum += work[i]; }
  return out;
}
/** The files of `dir` that this process changes. */
export const mine = (dir, files) => { const to = dealt(files.map(name => ({ name, size: statSync(`${dir}/${name}`).size })), of); return files.filter((_, i) => to[i] === own - 1); };
export const shared = of > 1;
/** Where it writes them. */
export const out = dir => process.env.SHARE_TO ?? dir;
