// Work that needs seconds of a phone's processor in one piece: done in a worker (aside-worker.js), or on the page where there is none (aside.js).
import { BLOCK, BRICK, FLAG, HERRING, OCTAGON, PAVER, RUBBLE, flagstonePixels, herringbonePixels, octagonPixels, paverPixels } from './pavers-math.js';
import { RIB, ribPixels } from './ribs-math.js';
import { SHINGLE, SIDING, shinglePixels, sidingPixels } from './cladding-math.js';
import { TERRAZZO, terrazzoPixels } from './terrazzo-math.js';
import { BOOKS, CARPET, booksPixels, carpetPixels } from './library-math.js';
import { slopes, TILE, tileNormals, tilePixels } from './roof-math.js';
import { reliefPixels } from './relief-math.js';
import { wavePicture } from './water-math.js';
import { bodies } from './lamp-math.js';
import { roundNormals, worldOf } from './points-math.js';
import { rowTrees } from './trees-math.js';
import { treeChart } from './tree-chart-math.js';
import { roomLightsOf } from './window-math.js';
import { shopLamps } from './shine-math.js';
import { bareTrack } from './trains-math.js';

/** A picture drawn in code and the normal map of its own heights. */
const inRelief = (def, pixels) => ({ w: def.px, h: def.px, size: def.size, pixels: () => pixels(def), normals: own => reliefPixels(own(), def.px, def.size, def.relief) });

/** The pictures drawn in code: pixels wide and high, metres to a repeat, and how each is made. */
export const PICTURES = {
  brick: inRelief(BRICK, paverPixels),
  square_block: inRelief(BLOCK, paverPixels), // brick named so: the ground floor of Dickson Hall
  rooftile: { w: TILE.px, h: TILE.py, size: 1, pixels: () => tilePixels(), normals: () => tileNormals() }, // clay channel tiles; they lie on their slope, not on the world's axes
  pavers: inRelief(PAVER, paverPixels),
  herringbone: inRelief(HERRING, herringbonePixels), // pavers named so: the Alumni Green plaza
  flagstone: inRelief(FLAG, flagstonePixels), // named so too: the amphitheatre's stage
  rubble: inRelief(RUBBLE, flagstonePixels), // rough stone walls of the towns
  octagon: inRelief(OCTAGON, octagonPixels), // and so: the court before the Student Center
  terrazzo: inRelief(TERRAZZO, terrazzoPixels), // the polished floors of the college; it asks for no relief
  books: inRelief(BOOKS, booksPixels), // the library's shelves
  carpet: inRelief(CARPET, carpetPixels),
  ribbed: inRelief(RIB, ribPixels), // Student Center precast ribs
  siding: inRelief(SIDING, sidingPixels), // the wooden houses of the towns, and their roofs
  shingle: inRelief(SHINGLE, shinglePixels),
};

const drawn = new Map(); // a picture whose normals were not asked for yet: they are made of it
export const JOBS = {
  picture({ name }) { const p = PICTURES[name].pixels(); drawn.set(name, p.slice()); return p; },
  normals({ name }) { const { pixels, normals } = PICTURES[name], n = normals(() => drawn.get(name) ?? pixels()); drawn.delete(name); return n; },
  /** The square of waves on all water (water.js). */
  waves: () => wavePicture(),
  // What a square of the town needs counted before it can stand (look.js decorateApart, away.js dress). `at`: a mesh's points (points-math.js spread)
  /** The light of the room behind each vertex of some glass (window-math.js), and the lamps behind the shops' (shine-math.js). */
  rooms({ meshes }) { const glass = meshes.map(({ at, index, open, town }) => ({ xyz: worldOf(at), index, open, town })), lights = roomLightsOf(glass); return { lights, shine: shopLamps(glass, lights) }; },
  /** Where the tiles of each roof lie (roof-math.js). */
  slopes: ({ meshes }) => meshes.map(({ at, index }) => slopes(worldOf(at), index)),
  /** The separate bodies of each mesh of lamp glass: lamp-math.js. */
  bodies: ({ meshes }) => meshes.map(({ at, index }) => bodies(worldOf(at), index)),
  /** The normals of round shrubs. */
  round: ({ bodies: list }) => list.map(([xyz, normals]) => roundNormals(worldOf(xyz), worldOf(normals))),
  /** The trees of a list: trees-math.js. */
  trees: ({ list }) => rowTrees(list),
  /** The railway past the model's rails: trains-math.js. */
  bareTrack: ({ routes }) => bareTrack({ routes }),
  /** Where trees stand, for the ground under them: tree-chart-math.js. */
  chart: ({ trees, beside, size, all }) => treeChart(trees, beside, size, all),
  /** A smaller copy of an ImageBitmap (fit.js). The browser scales it at once, wherever it is asked. */
  async smaller({ image, how }) { const small = await createImageBitmap(image, how); image.close(); return small; },
  /** The see-through of an ImageBitmap, a byte a pixel (words.js), or its `channel` 0: the red (ground-look.js). */
  alpha({ image, channel = 3 }) {
    const { width: w, height: h } = image, canvas = typeof OffscreenCanvas === 'function' ? new OffscreenCanvas(w, h) : Object.assign(document.createElement('canvas'), { width: w, height: h });
    const c = canvas.getContext('2d', { willReadFrequently: true }); c.drawImage(image, 0, 0); const { data } = c.getImageData(0, 0, w, h), alpha = new Uint8Array(w * h);
    for (let i = 0; i < alpha.length; i++) alpha[i] = data[4 * i + channel];
    image.close(); return { w, h, alpha };
  },
  /** What is in a gzip file (blocks.js). The browser unpacks it where it is asked, and on a phone that is some ms of the page for each sheet. */
  unpacked: async ({ file }) => new Uint8Array(await new Response(file.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()),
};
