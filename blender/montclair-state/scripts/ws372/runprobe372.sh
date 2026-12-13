# ws372 probe runner: env as wip372 (subrend305 subset, terrain modifiers ON); CAM, CULL, PIX, OUT required
cd /workspace/nj-scenes/montclair-state
Y316="$(for i in 0 1 2 3 4 5 6; do echo -n "WS316_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
Y317="$(for i in 0 1 2 3 4 5; do echo -n "WS317_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
export HIDE="BD_farfield" KEEPJ=$PWD/scripts/ws323/keep323.json KEEPMOD="${Y316}${Y317}Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt"
FILE=$PWD/${F:-montclair_state.blend} EXTRAJ=${EP:-$PWD/scripts/ws371/extra371.json} CHAIN="${CHAIN:-}" WD_MIN=1500 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python scripts/ws372/probe372.py 2>&1 | grep -E "^HIT|rror|Trace|WATCH" > "$OUT"
