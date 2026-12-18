# ws420 Runbook — Dickson Hall & Calcia Hall Wall-Top Gap Sealing

Date: 2026-12-18 (ET)
Input: \`montclair_state.blend\` (\`ws419b\`, sha256 \`fe42c8a9348a63c89977d69e0a7a89b36a07c8fd0d3f2a3433352be176269028\`)
Output: \`montclair_state_ws420c.blend\` -> promoted to \`montclair_state.blend\`

## What ws420 does
1. **Diagnostic aerial scan**: Inspected Dickson Hall, Freeman Hall, and Sprague Library roofs/facades. Found two glaring architectural wall-top holes:
   - **Dickson Hall lower east wing SE corner & south facade**: \`Dickson Hall walls\` stopped at \`z = 142.27..144.82 m\` while the flat lower roof (\`Dickson Hall roof (LiDAR)\`) sits at \`z = 145.26 m\`, leaving a 3.0 m tall hollow black cavity under the floating SE roof corner and a jagged black gap above the south upper-floor windows.
   - **Calcia Hall west/south/east facades**: Four jagged black triangular/rectangular wall-top cutouts and three missing parapet gaps under the roof cornice (\`z = 144.15..148.12 m\`) missed by \`PT_Calcia_wall_top_infill_UNVERIFIED\` and \`WS292_Calcia_parapet_brick_UNVERIFIED\`.
2. **Seamless UV-matched wall-top sealing (\`scripts/ws420/f420a.py\`)**:
   - Detects true topmost wall boundary edges (excluding window sills/lintels and existing infill) and extrudes clean vertical buff-brick quads flush to the roof/parapet (\`z = 145.26 m\` on Dickson lower east wing, \`z = 147.42 m\` / \`148.12 m\` on Calcia), inheriting continuous \`facade\` UV coordinates from the wall below and assigning slot 1 (\`QB_Dickson_brick_no_shader_windows_UNVERIFIED\` / \`QB_Calcia_brick_no_shader_windows_UNVERIFIED\`) so masonry courses match seamlessly without fake procedural shader windows.
   - Seals 65 quads on \`Dickson Hall walls\` and 23 quads on \`Calcia Hall walls\` (welded at 2 mm, outward normals matched).
   - Preserves all 3D window openings (\`PX_Dickson_fullheight_toprow_windows_UNVERIFIED\`, \`PR_Calcia_slot_surrounds_UNVERIFIED\`) unobstructed.

## Replay command
\`\`\`bash
cd /workspace/nj-scenes/montclair-state
CHAIN="ws420/f420a.py" OUTN="montclair_state_ws420c.blend" bash scripts/ws420/run420.sh
\`\`\`

## WIP renders
- \`renders/wip/20261218_0905_ws420c_dickson_calcia_aerial_SW.jpg\`
- \`renders/wip/20261218_0905_ws420c_dickson_eye_SE.jpg\`
- \`renders/wip/20261218_0905_ws420c_dickson_closeup_SE.jpg\`
- \`renders/wip/20261218_0905_ws420c_calcia_eye_SW.jpg\`
