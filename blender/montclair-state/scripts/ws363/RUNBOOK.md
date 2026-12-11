# ws363 — CCIS E face first bay: tile ring to the ridge (grey saw-tooth gone), ridge and hip cap, apex air terminal, silver air terminals (photo 09)
Start: main ws362b (da2aaf48…480a). Backup montclair_state_pre_20261211ws363.blend = ws362b (cmp checked).
Evidence: photo 09 (roof zoom /tmp/ws362/p09_roofzoom.png): tile runs to the ridge with no grey; a silver spike stands at the left hip's apex; spikes read silver, not dark grey.
Probes: insp363a (Roof_tile_or_membrane nodes, LiDAR roof faces near the break), insp363b (camera-ray picks under the grey: all on the CCIS LiDAR roof, slope faces nz 0.80-0.97).
Trials (not kept, files deleted): f363a/f363b tile drape over the break (read as a smooth flat band); f363c/f363d roofc colour override (no visible change, so the grey is not ortho colour).
1. Build: CHAIN="ws363/f363e.py" OUTN=montclair_state_ws363e.blend IDS=none bash scripts/ws363/run363.sh   (from ws362b; ws363e = MAIN)
   - WS362 object's steel slot -> new WS363_air_terminal_silver (base 0.86, metallic 1, roughness 0.2); shared Galvanized_Steel untouched.
   - 122 slope faces of 'Center for Computing and Information Science roof (LiDAR)' (centroid u >= 11.3, v 8.5-21.6, z > 153.9, nz 0.6-0.985)
     -> WS363_CCIS_roof_tile_ring (copy of Roof_tile_or_membrane, base colour from the tile image path only). Old indices in face attr ws363_mi_prev.
   - New WS363_CCIS_ridge_break_cap_apex_rod_PH09_UNVERIFIED: half-round cap (r 0.11) along the break line u 11.11, v 8.6-21.4 (z = local LiDAR max + 2 cm, smoothed),
     air terminal 0.66 m at v 13.6 (south end of the level ridge).
2. WIPs: TAGM=ws363e bash scripts/ws363/wip363.sh (extra363.json = extra362 + WS363).
3. Tile t_0_1: chunks.json t_0_1 + WS363 (457 -> 458), tools/web-export/build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws363e GATE=3000.
UNVERIFIED: ring extent and face selection, cap radius and line, apex rod position and height.
Revert: copy montclair_state_pre_20261211ws363.blend back to montclair_state.blend.
