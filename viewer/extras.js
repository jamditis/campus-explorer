// What a visit does not need at first has programs of its own: `lit`, the light of the lamps and the shade that a walking body throws, and `wet`, water and snow on the ground. Direct3D takes more than half of
// the time of building a surface's program for them (docs/areas/drawing-speed.md). The first use asks for the other programs in the background, while the present ones draw on, and the extra fades in once
// all are ready. It stays for the visit. No three import, so node --test can run it.

// three.js makes other programs for a scene with another number of lights of a kind. The page has no point light, so a dark one in the scene says `lit`: its count is a number in the program's text.
// A light probe says `wet` (weather-glsl.js WX_GROUND)
export const LIT = 'NUM_POINT_LIGHTS > 0';
/** three.js's own code for point lights goes out of its chunks (look.js, once, before anything compiles). Returns what was not found. */
export function freeMark(chunk) {
  const lost = [];
  for (const name of ['lights_pars_begin', 'lights_fragment_begin']) { if (!chunk[name].includes(LIT)) lost.push(`${name}: ${LIT}`); chunk[name] = chunk[name].replace(LIT, '0 > 0'); }
  return lost;
}

const PASSES = 4; // what joins the scene while the programs are built has the old ones: another pass takes it, and the last one leaves the rest to the first draw

/**
 * `fade`: { name: ms to fade in }. `build(names)`: a promise, once all that the scene holds has its programs for these extras; `use(names)`: the scene draws with them from now on; `atOnce()`: nobody would see
 * a halt (no picture yet, a still); `change()`: another picture, please. Returns { share(name), want(name), step(now) }: how much of an extra shows, 0 to 1; `want` whenever something needs it; `step`
 * before each picture. `also`: { name: [names] that come with it }, for each change of the programs builds all of them anew.
 */
export function createExtras({ fade, also = {}, build, use, atOnce, change, now = () => performance.now() }) {
  const names = Object.keys(fade), wanted = new Set(), on = new Map(); // on: since when
  let building = false;
  const all = () => names.filter(n => wanted.has(n) || on.has(n)), late = () => [...wanted].some(n => !on.has(n));
  async function make() {
    while (late()) {
      const set = all(), same = () => all().length === set.length && late();
      for (let i = 0; i < PASSES && same(); i++) { const began = now(); await build(set); if (now() - began < 50) break; }
      if (!same()) continue; // one more was asked for, or all came at once: programs for these alone would be for nothing
      use(set); for (const n of set) if (!on.has(n)) on.set(n, { from: now(), share: 0 });
      change();
    }
  }
  return {
    share: name => on.get(name)?.share ?? 0,
    want(name) {
      if (on.has(name)) return;
      for (const n of [name, ...also[name] ?? []]) wanted.add(n);
      if (atOnce()) { for (const n of all()) if (!on.has(n)) on.set(n, { from: 0, share: 1 }); use(all()); return; }
      if (building) return;
      building = true; make().catch(e => { console.warn('extras:', e); for (const n of wanted) if (!on.has(n)) wanted.delete(n); }).finally(() => { building = false; });
    },
    /** True when a share has changed. */
    step(at = now()) {
      let moved = false;
      for (const [n, s] of on) if (s.share < 1) { s.share = Math.min(1, Math.max(0, at - s.from) / fade[n]); moved = true; }
      if (moved) change(); return moved;
    },
  };
}
