// A claim (tools/web-export/claim.mjs): the streets area takes the normal area's published ground out of the
// scripted tiles, and nothing else.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { hashOf, claimPattern, ownTile, claimRules, tileRules, tileVolumes, activeVolumes } from '../tools/web-export/claim.mjs';

test('a claim takes every other scripted area\'s ground and curbs, by the published names', () => {
  const p = claimPattern('streets');
  for (const label of [
    'SW_ground_normal_asphalt_-1_-3_UNVERIFIED SW_asphalt_painted_normal_p002_2',
    'SW_ground_core_asphalt_-1_-2_UNVERIFIED SW_asphalt_base', // normal's asphalt, joined into core's mesh
    'SW_ground_core_concrete_-1_-2 SW_concrete_base',
    'SW_curbs_normal_concrete SW_concrete_curb_concrete',
    'SW_curbs_valley_concrete_UNVERIFIED.001 SW_concrete_curb_concrete', // split_cells' data suffix
    'SW_ground_valley_lawn_0_-1.002 SW_lawn_base',
  ]) assert.ok(p.test(label), label);
});

test('a claim leaves the claimant\'s own ground and everything that is not ground', () => {
  const p = claimPattern('streets');
  for (const label of [
    'SW_ground_streets_asphalt_0_-1 SW_asphalt_base',
    'SW_curbs_streets_concrete_UNVERIFIED SW_concrete_curb_concrete',
    'SW_NE_bldg_CarParc_Diem_deck_UNVERIFIED x',
    'SW_N_buildings_NB_Legge_main_UNVERIFIED x',
    'SW_BKFR_F1_slab_UNVERIFIED x',
    'Context_skirt_3DEP_ortho_4km x',
    'Tree_RedMaple_LOD1_v2Oct x',
  ]) assert.ok(!p.test(label), label);
});

test('the claimant\'s own tiles are known by its group names only', () => {
  const own = ownTile('streets');
  assert.ok(own.test('sw_streetspamb_t_0_-1.glb'));
  assert.ok(own.test('sw_streetsmbmc_t_-1_-2.glb'));
  for (const f of ['sw_streetcrossing_t_-2_-1.glb', 'sw_t_-1_-2.glb', 'sw_valleypamb_t_0_-1.glb', 'sw_streets.glb'])
    assert.ok(!own.test(f), f);
});

test('a scripted tile is cut by the claims that are not its own, any other tile by the areas', () => {
  const areas = [{ name: 'normal' }], claims = [{ name: 'streets claim', own: ownTile('streets') }];
  assert.deepEqual(tileRules('t_-1_-2.glb', areas, claims), areas);
  assert.deepEqual(tileRules('sw_t_-1_-3.glb', areas, claims), claims);
  assert.deepEqual(tileRules('sw_streetspamb_t_0_-1.glb', areas, claims), []);
});

test('an area that claims a claimant keeps its own ground there', () => {
  // cloveeast claims overlook, and route46 a strip of cloveeast: cloveeast's cut must not take route46's ground away
  const clove = { own: ownTile('cloveeast'), heirs: [ownTile('route46')] }, route = { own: ownTile('route46'), heirs: [] };
  const claims = [clove, route];
  assert.deepEqual(tileRules('sw_route46papi_t_0_8.glb', [], claims), []);
  assert.deepEqual(tileRules('sw_cloveeastpapi_t_0_8.glb', [], claims), [route]);
  assert.deepEqual(tileRules('sw_t_0_8.glb', [], claims), claims);
  assert.deepEqual(tileRules('sw_trackbedpapi_t_0_8.glb', [], claims), claims);
});

test('the claim\'s hash does not depend on which areas are claimed', () => {
  const rules = { name: 'streets', footprint: [[0, 0], [1, 0], [1, 1]], clip: ['WS110'], tuck: 0.5 };
  const a = hashOf(claimRules({ ...rules, claim: ['normal'] })), b = hashOf(claimRules({ ...rules, claim: ['normal', 'descent'] }));
  assert.equal(a, b);
  assert.notEqual(a, hashOf(rules)); // nor is it the area's own hash: its marks are told apart
  assert.match(a, /^r[0-9a-f]+$/);
});

test('a scripted volume cuts the other scripted areas\' tiles, a plain one the other sources\'', () => {
  const own = ownTile('quads'), plain = { name: 'a' }, scripted = { name: 'b', scripted: true }, area = { own, vols: [plain, scripted] };
  assert.deepEqual(tileVolumes('t_0_0.glb', area), [plain]);
  assert.deepEqual(tileVolumes('sw_t_0_0.glb', area), [scripted]);
  assert.deepEqual(tileVolumes('sw_quadspapb_t_0_1.glb', area), []);
});

test('a volume for the shared tiles leaves the areas that have tiles of their own as they are', () => {
  const shared = { name: 'c', scripted: 'shared' }, area = { own: ownTile('quads'), vols: [shared] };
  for (const f of ['sw_t_-2_1.glb', 'sw_context.glb']) assert.deepEqual(tileVolumes(f, area), [shared], f);
  for (const f of ['t_-2_1.glb', 'sw_quadsmcpb_t_-2_1.glb', 'sw_businessgroundmcpb_t_-2_1.glb', 'sw_tvtowermbpd_t_-1_3.glb']) assert.deepEqual(tileVolumes(f, area), [], f);
  assert.deepEqual(activeVolumes({ volumes: [shared], skip: true }, true), [shared]);
});

test('an area that is not exported keeps its scripted volumes once its own tiles are published', () => {
  const plain = { name: 'a' }, scripted = { name: 'b', scripted: true }, volumes = [plain, scripted];
  assert.deepEqual(activeVolumes({ volumes }, false), volumes);
  assert.deepEqual(activeVolumes({ volumes, skip: true }, true), [scripted]); // a fresh tile of the claimed area loses the pieces again
  assert.deepEqual(activeVolumes({ volumes, skip: true }, false), []); // nothing stands in their place yet
  assert.deepEqual(activeVolumes({ skip: true }, true), []);
});
