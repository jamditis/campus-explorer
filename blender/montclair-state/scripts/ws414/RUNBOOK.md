# ws414 runbook (PR #479 Codex fixes, Speech NW eave junction, NE wall-base spikes, and West Court DTM smooth)

## ws414 (Dec 17, 2026, 8:31-9:15 PM ET)
- Backup: \`montclair_state_pre_20261217ws414c.blend\` = \`ws413c\` (sha256 \`a44fe25c...9987\`, cmp OK).
- \`f414a.py\`:
  - Renamed \`Speech Building walls\` -> \`Speech Building walls (ws412 NW eave height UNVERIFIED)\` to mark inferred wall-top height in the object name per AGENTS.md (fixes PR #479 Codex P1). Also added the renamed key to \`scripts/ws205/bbox205.json\`.
  - Raised 5 missed wall-top vertices at the NW eave junction (\`u 18..21, v 164.8..168.0\`, notably \`v136, v141\` at \`z = 141.67\`) to \`z = 142.10\` to close the small dark triangle under Speech Building's NW eave band (height UNVERIFIED).
  - Assigned \`Wall_stucco_mission\` to the two newly vertical NE north-step wall faces (polys 53 and 54, verts \`{84,532,85}\` and \`{532,84,569}\`) on \`Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)\` (fixes PR #479 Codex P2).
- \`f414b.py\`: Raised 102 sunken interior/wall-edge vertices on \`QM_terrain_band_underlay_UNVERIFIED\` along Speech Building's NE wall (\`u 21..41.5, v 162.5..168.5\`) up to the smooth exterior lawn grade measured at \`v 168.5..171.5\` + upward-only Laplacian seam smoothing (119 verts), eliminating the jagged grass-tip poke-through and wall-base trench without lowering the exterior lawn or uncovering \`Terrain_LiDAR_DTM_1m\` spikes (grade UNVERIFIED).
- \`f414c.py\`:
  - Added Geometry Nodes modifier \`WS414_west_court_terrain_smooth\` on \`Terrain_LiDAR_DTM_1m\` (raycasts terrain onto a uniform 1 m Grid over \`x 45..93, y 101..141\`, runs 25 iterations of Blur Attribute on Z, and samples the smooth Z field back within a 4 m smoothstep-feathered box \`x 50..88, y 106..136\`), cutting West Court steep fan faces from 3,468 down to 1,403 (grade UNVERIFIED).
  - Removed the remaining 51 floating undraped polygons (\`z > 136.5\`) from \`Footpath control + expansion joints (3h)\` in the Speech/Memorial West Court (\`x 50..90, y 105..140\`).
- Main promoted to \`montclair_state_ws414c.blend\` (POKE208 restored 1249 notback 0; University Hall untouched).
- Viewer tiles \`t_0_0\` and \`context\` exported from \`ws414c\` via \`KEEP_RAW=1 SKIP_PLAN=1 ONLY="t_0_0 context" SOURCE_VERSION=ws414c GATE=3000 bash tools/web-export/build_web.sh\`.
