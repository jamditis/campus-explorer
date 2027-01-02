// A step of the site build on several cores (site.sh `spread`). Each process reads all of the tiles and changes its share of them:
// SHARE=2/4 is the second of four, and SHARE_TO is a folder of its own, for the others still read the tiles as they were.
// Only for a step that changes each tile by itself, from what all tiles were before it: then the files are the same for any number of processes.
import { statSync } from 'node:fs';

const [own, of] = (process.env.SHARE ?? '1/1').split('/').map(Number);
if (!(own >= 1 && own <= of) || (of > 1 && !process.env.SHARE_TO)) throw new Error(`share: no such share: ${process.env.SHARE}`);

/** Which of `of` shares has each file: the largest first, always to the share with the least so far. `sizes`: bytes. */
export function dealt(sizes, of) {
  const sums = Array(of).fill(0), out = Array(sizes.length);
  for (const i of sizes.map((_, i) => i).sort((a, b) => sizes[b] - sizes[a] || a - b)) { const k = sums.indexOf(Math.min(...sums)); sums[k] += sizes[i]; out[i] = k; }
  return out;
}
/** The files of `dir` that this process changes. */
export const mine = (dir, files) => { const to = dealt(files.map(f => statSync(`${dir}/${f}`).size), of); return files.filter((_, i) => to[i] === own - 1); };
/** Where it writes them. */
export const out = dir => process.env.SHARE_TO ?? dir;
