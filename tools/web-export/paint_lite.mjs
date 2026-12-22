// The lot markings for a phone: every paint sheet at half size, 5 cm a pixel, as lite/paint_<prefix>.webp. The sheets
// are mostly empty, so their files are small, but a GPU holds every pixel: about 180 MB for the eight at full size.
//   node paint_lite.mjs DIR       (DIR: models/main of the site build)
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import sharp from 'sharp';

const DIR = process.argv[2], LIST = `${DIR}/paint.json`;
if (!DIR) { console.error('usage: node paint_lite.mjs DIR'); process.exit(64); }
const sheets = existsSync(LIST) ? JSON.parse(readFileSync(LIST)) : [];
mkdirSync(`${DIR}/lite`, { recursive: true });
let full = 0, half = 0;
for (const { file } of sheets) {
  const im = sharp(`${DIR}/${file}`), { width, height } = await im.metadata();
  const out = await im.resize(Math.ceil(width / 2), Math.ceil(height / 2), { fit: 'fill' }).webp({ nearLossless: true }).toFile(`${DIR}/lite/${file}`);
  full += width * height; half += out.width * out.height;
}
console.log(`paint_lite: ${sheets.length} sheets, ${(full / 1e6).toFixed(1)} -> ${(half / 1e6).toFixed(1)} million pixels`);
