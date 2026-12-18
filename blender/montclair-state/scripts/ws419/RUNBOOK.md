# ws419 Runbook — Susan A. Cole Hall Planar Hip Roof Rebuild & Central Cupola Seating

Date: 2026-12-18 (ET)
Input: `montclair_state.blend` (`ws418b`, sha256 `9546b372fc564c290d4cf5b368fdb2f1c9d1e3561c5143020e63c01eee59830f`)
Output: `montclair_state_ws419b.blend` -> promoted to `montclair_state.blend` (sha256 `fe42c8a9348a63c89977d69e0a7a89b36a07c8fd0d3f2a3433352be176269028`)

## What ws419 does
1. **Diagnostic scan of remaining large scanned-LiDAR roofs**: Rendered aerials of School of Communication and Media (clean), Feliciano School of Business (clean planar `PN_Feliciano_hip_roof_*`), and **Susan A. Cole Hall** — which had a 6,867-triangle crumpled, lumpy, melted-looking LiDAR roof across the entire main historic U-shaped landmark.
2. **Rebuilds `Susan A. Cole Hall roof (LiDAR)` slot 0 (`Roof_tile_or_membrane`)** (`scripts/ws419/f419a.py`):
   - Computes the exact 2D orthogonal straight skeleton over Cole Hall's measured 24-corner eave perimeter (building axis `theta = -13.2121°`, eave `Z_EAVE = 142.930 m`, uniform pitch `PITCH = 0.455` / ~24.5° calibrated to LiDAR ridge heights: main spine `148.14 m`, E/W north blocks `149.20 m`, south wing legs `146.1–146.4 m`).
   - Replaces 6,867 crumpled LiDAR triangles with 164 crisp, flat-shaded, watertight planar terracotta hip-and-valley faces (`area diff = 0.000000 m²`, `0` flipped normals, `0` non-manifold internal edges).
   - Preserves slot 1 (`Eave_tile_top_soffit_under`, 516 faces) and slot 2 (`Eave_fascia_dark_wood`, 516 faces) untouched so the existing eave soffit, fascia, rafter tails, and barrel-tile eave course align with zero gap.
   - Sets uniform warm terracotta `roofc = (0.33, 0.18, 0.14, 1.0)` and `em_ringforce = 1.0` on all slot-0 faces (zero grey patches).
   - Note: eave perimeter and ridge heights are LiDAR-measured; exact internal hip/valley geometry is UNVERIFIED architectural reconstruction.
3. **Seats central cupola plinth on `TW_Cole_roof_towers_UNVERIFIED`**:
   - Eye-level self-review of `ws419a` caught the central cupola's square wood plinth base (`z = 149.00 m`) floating ~0.85 m above the clean central ridge. Extended its 4 bottom vertices down to `z = 146.50 m` (matching the two wing cupolas at `z = 146.30 m`) so it seats solidly into the ridge from all angles.

## Replay command
```bash
cd /workspace/nj-scenes/montclair-state
CHAIN="ws419/f419a.py" OUTN="montclair_state_ws419b.blend" bash scripts/ws419/run419.sh
```

## WIP renders
- `renders/wip/20261218_0648_ws419b_cole_aerial_S.jpg`
- `renders/wip/20261218_0648_ws419b_cole_eye_SW.jpg`
- `renders/wip/20261218_0648_ws419b_cole_eye_NE.jpg`
- `renders/wip/20261218_0648_ws419b_cole_closeup_E_hip.jpg`
