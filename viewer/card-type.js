// The cards' type: two small files of models/kit/fonts/ with the letters that the cards use (tools/kit/fonts.py). Nobody loads them before a card is near.
import { ofRelease } from './fetching.js';

const TABLE = './viewer/card-type.json', AT = './models/kit/fonts/';
export const TEXT = '"Card Text", Georgia, "Times New Roman", serif', DISPLAY = '"Card Display", Georgia, "Times New Roman", serif';

/**
 * `held()`: whether a card is being read, whose letters must not change under the reader's eyes; `put()` runs once the type is on the page.
 * `load()` asks for the files, once; `settle()` puts type that came meanwhile on the page. Without the files the cards keep the fallback.
 */
export function createCardType({ held, put }) {
  let asked = null, faces = null;
  const settle = () => { if (!faces || held()) return; for (const f of faces) document.fonts.add(f); faces = null; put(); };
  async function get() {
    const { fonts } = await (await fetch(ofRelease(TABLE))).json();
    faces = await Promise.all(fonts.map(f => new FontFace(f.family, `url(${AT}${f.file}?v=${f.sha256.slice(0, 12)})`, { weight: f.weight }).load()));
    settle();
  }
  return { load() { asked ??= get().catch(() => { asked = null; }); }, settle };
}
