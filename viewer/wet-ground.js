// Water and snow on the ground come with programs of their own (weather-glsl.js WX_GROUND). The first rain or snow of a visit asks for them, side by side and in the background, while the dry ones
// draw on. Once all are ready the ground turns wet or white over FADE_MS. They stay for the visit. No three import, so node --test can run it.

export const FADE_MS = 3000;
const PASSES = 4; // what joins the scene while the programs are built has dry ones: another pass takes it, and the last one leaves the rest to the first draw

/**
 * `build()`: a promise, once all that the scene holds has its programs for wet ground; `use()`: the scene draws with them from now on; `atOnce()`: nobody would see a halt (no picture yet, a still);
 * `change()`: another picture, please. Returns { share, want(), step(now) }: how much of the ground's water and snow shows, 0 to 1; `want` on each push of a weather that has some; `step` before each picture.
 */
export function createWetGround({ build, use, atOnce, change, now = () => performance.now() }) {
  let state = 'dry', share = 0, from = 0;
  async function make() {
    for (let i = 0; i < PASSES && state === 'building'; i++) { const began = now(); await build(); if (now() - began < 50) break; }
    if (state !== 'building') return;
    use(); state = 'wet'; from = now(); change();
  }
  return {
    get share() { return share; },
    want() {
      if (state !== 'wet' && atOnce()) { state = 'wet'; share = 1; use(); return; }
      if (state === 'dry') { state = 'building'; make().catch(e => { console.warn('wet ground:', e); state = 'dry'; }); }
    },
    /** True when the share has changed. */
    step(at = now()) {
      if (state !== 'wet' || share === 1) return false;
      share = Math.min(1, Math.max(0, at - from) / FADE_MS); change(); return true;
    },
  };
}
