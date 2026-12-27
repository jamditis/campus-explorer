// A claim: an area that takes over ground other scripted areas published first (the streets area over the
// normal area's Valley Road). The claimed areas cannot be built again (their LiDAR boxes were never recorded),
// so their ground is cut out of the scripted tiles (sw_) in place, as the other sources' ground is cut out of
// theirs. Pure, so node --test can check it without gltf-transform.

/** The short hash of an area's rules that a done primitive is marked with (supersede.mjs). */
export const hashOf = rules => {
  let h = 2166136261;
  for (const c of JSON.stringify([rules.footprint, rules.clip, rules.drop ?? [], rules.tuck ?? 0.5, rules.cut ?? 0.6, ...(rules.volumes ? [rules.volumes] : [])])) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0;
  return 'r' + h.toString(16);
};

/** Every scripted area's ground and curbs but the claimant's own. Not a list of the claimed names: the export
 * joins primitives of one material across meshes (gltf-transform --join), so in sw_t_-1_-2 the normal area's
 * asphalt sits in a mesh named after core. The test that a claimant keeps clear of every area it does not claim
 * (tests/py/test_scripted.py) is what keeps this pattern to the claimed ground. */
export const claimPattern = name => new RegExp(`^SW_(ground|curbs)_(?!${name}_)`);

/** The claimant's own tiles (layout.tile_group: the area name, then two cell codes). */
export const ownTile = name => new RegExp(`^sw_${name}(?:[mp][a-z]+){2}_t_-?\\d+_-?\\d+\\.glb$`);

/** The rules a claim cuts the sw_ tiles with. Its hash does not depend on the list of claimed areas, so naming
 * one more later does not make the tiles already cut stale. */
export const claimRules = rules => ({ name: `${rules.name} claim`, footprint: rules.footprint, clip: [claimPattern(rules.name).source], drop: [], tuck: rules.tuck ?? 0.5 });

/** Which areas' rules a tile is cut with: a scripted tile (sw_) only by the claims that are not its own; any other
 * tile by the areas. An area may claim ground of a claimant (route46 a strip of cloveeast, which claims overlook):
 * the claimant's cut leaves the tiles of such `heirs` alone, or it would take the new ground away again. */
export const tileRules = (f, areas, claims) =>
  (f.startsWith('sw_') ? claims.filter(c => ![c.own, ...(c.heirs ?? [])].some(own => own.test(f))) : areas);

/** The scripted tiles that hold every area without tiles of its own. */
const SHARED = /^sw_(t_-?\d+_-?\d+|context)\.glb$/;

/** Which of an area's volumes a tile is cut with: the plain ones on the other sources' tiles, those marked `scripted`
 * on the scripted tiles (sw_) that are not the area's own, those marked `scripted: 'shared'` on the shared ones only. */
export const tileVolumes = (f, { own, vols }) =>
  vols.filter(v => (f.startsWith('sw_') ? v.scripted && !own.test(f) && (v.scripted !== 'shared' || SHARED.test(f)) : !v.scripted));

/** The volumes of an area that work in this run. An area that is not exported (`skip`) keeps its `scripted` ones once
 * its own tiles are published, as a claim does: a fresh export of a claimed area's tile must lose those pieces again. */
export const activeVolumes = (rules, published) =>
  (rules.volumes ?? []).filter(v => !rules.skip || (v.scripted && published));
