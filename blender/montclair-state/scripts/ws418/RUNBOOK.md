# ws418 Runbook — CCIS (Mallory Hall) South/West Roof & WS365 Flat Deck Rebuild

Date: 2026-12-18 (ET)
Input: `montclair_state.blend` (`ws417b`, sha256 `4bab840cff204c2cda294bacd37cf81b81e7f19e8d4e61d9b11f704c9cd0eca0`)
Output: `montclair_state_ws418b.blend` -> promoted to `montclair_state.blend`

## What ws418 does
1. **Corrects target identification from ws417 handoff**: Confirmed the building with crumpled LiDAR red-tile roof immediately north of Schmitt Hall is **Center for Computing and Information Science (CCIS / Mallory Hall)** (`x=[4.2, 41.3], y=[192.5, 244.4]`), not Richardson Hall (`QP_Richardson_*`, `x=[53, 116], y=[230, 298]`).
2. **Rebuilds `WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED`** (`scripts/ws418/f418a.py`): Replaces the 22°-skewed world-axis-aligned rectangle with a building-aligned UV membrane deck (`u=0.30..11.10, v=14.50..22.70` plus west parapet bridge `u=0.30..1.25, v=22.70..52.00`, `z=156.96 m`) and 0.25 m light-grey coping along S/W/E edges, joining `WS377` and `WS369` cleanly and sealing the NW roof-well corner gap.
3. **Rebuilds crumpled LiDAR slopes on `Center for Computing and Information Science roof (LiDAR)`**:
   - Removes 184 stray/buried LiDAR roof triangles sitting over/inside the white flat Schmitt–CCIS skybridge link (`z=146.17..146.65 m`).
   - Replaces 998 crumpled LiDAR sloped roof triangles across the south hip, SE corner, SW brick-block transition, west projecting angled bay, and west main mansard with 10 crisp, flat-shaded planar red terracotta tile slopes (`WS363_CCIS_roof_tile_ring`, uniform terracotta `roofc`, zero grey patches for Issue #419). Exact bay hip geometry is UNVERIFIED; footprint and eaves verified against 2020 NJ ortho and existing CCIS eaves/coping.
4. **Clamps coarse LiDAR wall tops**: Clamps 5 top vertices of `Center for Computing and Information Science walls` along the west angled bay from `154.67 m` down to `154.20 m` (matching `QF_CCIS_stucco_skin`) to eliminate wall-top poke-through along the bay eave.
5. **Adds `scripts/ws418/subrend_live.py`**: Subset renderer that loads `FILE` directly so `WS325`–`WS388` objects missing from stale `ws205/bbox205.json` are rendered cleanly (terrain GN kept ON; peak VmHWM ~8.0 GB).

## Replay command
```bash
cd /workspace/nj-scenes/montclair-state
CHAIN="ws418/f418a.py" OUTN="montclair_state_ws418b.blend" bash scripts/ws418/run418.sh
```

## WIP renders
- `renders/wip/20261218_0455_ws418_ccis_aerial_SE.jpg`
- `renders/wip/20261218_0455_ws418_ccis_closeup_NW_bay.jpg`
- `renders/wip/20261218_0455_ws418_ccis_eye_SW.jpg`
- `renders/wip/20261218_0455_ws418_ccis_eye_SE.jpg`
