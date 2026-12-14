# ws394 WIPs: 1 = close-up looking down on the W9 pipe top (u -0.4 v 9.2) under the coping, from the W; 2 = close-up of the NW55 pipe top
# (u -3.77 v 55.88) under the west eave, from the W; 3 = eye from the west lawn; 4 = eye from the NE lawn (ws393 V3); 5 = high oblique from the NW.
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-4000}
Y316="$(for i in 0 1 2 3 4 5 6; do echo -n "WS316_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
Y317="$(for i in 0 1 2 3 4 5; do echo -n "WS317_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
export KEEPJ=$PWD/scripts/ws323/keep323.json KEEPMOD="${Y316}${Y317}Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws394}; D=${D:-wip}; ONLY=${ONLY:-1345}; P=ws394; CH=ws259/crop259.py
EP=${EP:-$PWD/scripts/ws387/extra387.json}
CB=${CB:--20,70,165,240}
V1=${V1:-3.08,197.90,157.20,8.30,199.68,154.30,40}    # camera u -4.5 v 5.5 z 157.2 -> W9 pipe top u -0.4 v 9.2 z 154.3
V2=${V2:-18.67,241.81,157.50,23.63,243.90,154.30,40}  # camera u -7.5 v 52 z 157.5 -> NW55 pipe top u -3.77 v 55.88 z 154.3
V3=${V3:--4.90,238.87,140.60,18.99,228.61,148.00,28}  # eye W lawn: camera u -28 v 40 z 140.6 -> u -2 v 40 z 148
V4=${V4:-59.6,211.2,140.6,26.8,198.1,148,28}          # eye NE lawn (ws393 V3)
V5=${V5:-5.11,267.23,172.00,18.85,223.23,151.00,30}   # high oblique from the NW: camera u -30 v 70 z 172 -> u 0 v 35 z 151
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_closeup_CCIS_W9_pipe_top_under_coping_from_W_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_closeup_CCIS_NW55_pipe_top_under_W_eave_from_W_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB" "$V3" ${P}_eye_CCIS_W_side_from_W_lawn_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB" "$V4" ${P}_eye_CCIS_E_side_from_NE_lawn_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *5* ]] && EXTRAJ=$EP srun "$CB" "$V5" ${P}_oblique_CCIS_W_side_from_NW_high_${TAGM}_sub $F $D "ws239/upd239.py $CH"
true
