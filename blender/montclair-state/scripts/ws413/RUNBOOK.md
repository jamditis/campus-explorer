# ws412 + ws413 runbook (Speech Building NW eave wall, step-wall corners, and West Court floating footpath joints)

## ws412 (Dec 17, 2026, 2:36-3:24 PM ET)
- Backup: \`montclair_state_pre_20261217ws412.blend\` = \`ws411c\` (sha256 \`ae2a5169...4df5\`).
- \`f412a.py\` (\`ws412a\`): raised the NW low-block wall tops on \`Speech Building walls\` to \`z = 142.10\` under the overhanging eave slab so the dark gap seen from the west lawn is closed (wall top height UNVERIFIED).
- \`f412b.py\` + \`f412c.py\` (\`ws412b\`, \`ws412c\`): squared the south and NW ends of Speech Building's west step wall and squared the NE corner of the north step onto the step line \`v = 164.25\` on \`Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)\` (corner geometry UNVERIFIED).
- Main promoted to \`ws412c\` at 3:15 PM ET (sha256 \`3cc92f2a...9230\`); session stopped before tile export and closeout.

## ws413 (Dec 17, 2026, 6:34-7:20 PM ET)
- Backup: \`montclair_state_pre_20261217ws413b.blend\` = \`ws412c\` (cmp OK).
- \`f413b.py\` (\`ws413c\`): removed 294 floating undraped polygons (>0.35 m above \`Terrain_LiDAR_DTM_1m\`) from \`Footpath control + expansion joints (3h)\` in the Speech/Memorial west courtyard (\`x 50..90, y 105..140\`), where \`OZ_walk_joints_auto_GN_UNVERIFIED\` already draws draped walk joints.
- Note: trial edits \`f413a.py\` / \`f413a2.py\` on \`QM_terrain_band_underlay_UNVERIFIED\` along Speech's NE lawn were rejected during visual self-review because lowering the underlay uncovered jagged \`Terrain_LiDAR_DTM_1m\` boundary spikes; \`ws413c\` is built cleanly from \`ws412c\` + \`f413b.py\` only.
- Main = \`ws413c\` (sha256 \`a44fe25c4ef939c067d4beb7652b7b8181d45c21f00e278bb8389e9180839987\`, 339,340,598 B).
- Viewer tiles \`t_0_0\` and \`context\` exported from \`ws413c\` via \`KEEP_RAW=1 SKIP_PLAN=1 ONLY="t_0_0 context" SOURCE_VERSION=ws413c GATE=3000 bash tools/web-export/build_web.sh\` (paint files restored).
