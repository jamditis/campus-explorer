# ws395 WIPs / tests: 1 = close-up of the W9 corner from the W (ws394 V1); 2 = close-up looking down on the corner from the SSW;
# 3 = profile of the corner from the W at roof level; 4 = from below the corner, from the S; 5 = eye from the W lawn (ws394 V3);
# 6 = eye from the WSW lawn; 7 = high oblique from the NW (ws394 V5); 8 = high oblique from the SW.
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-4000}
Y316="$(for i in 0 1 2 3 4 5 6; do echo -n "WS316_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
Y317="$(for i in 0 1 2 3 4 5; do echo -n "WS317_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
export KEEPJ=$PWD/scripts/ws323/keep323.json KEEPMOD="${Y316}${Y317}Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws395}; D=${D:-wip}; ONLY=${ONLY:-1578}; P=ws395; CH=ws259/crop259.py
EP=${EP:-$PWD/scripts/ws387/extra387.json}
CB=${CB:--20,70,165,240}; CB2=${CB2:--45,70,160,240}
V1=${V1:-3.08,197.90,157.20,8.30,199.68,154.30,40}    # camera u -4.5 v 5.5 z 157.2 -> u -0.4 v 9.2 z 154.3
V2=${V2:-2.88,193.63,159.50,8.04,198.81,154.30,40}    # camera u -3 v 1.5 z 159.5 -> u -0.3 v 8.3 z 154.3
V3=${V3:-1.77,201.18,154.60,8.32,198.70,154.40,40}    # camera u -7 v 8 z 154.6 -> u 0 v 8.3 z 154.4
V4=${V4:-5.86,193.98,152.00,8.08,198.91,154.30,40}    # camera u -0.4 v 3 z 152 -> u -0.3 v 8.4 z 154.3
V5=${V5:--4.90,238.87,140.60,18.99,228.61,148.00,28}  # eye W lawn: camera u -28 v 40 z 140.6 -> u -2 v 40 z 148
V6=${V6:--15.83,203.30,140.60,8.20,198.42,151.00,30}  # eye WSW lawn: camera u -24 v 3 z 140.6 -> u 0 v 8 z 151 (first try u -20 v -12 was inside a tree canopy)
V7=${V7:-5.11,267.23,172.00,18.85,223.23,151.00,30}   # high oblique from the NW: camera u -30 v 70 z 172 -> u 0 v 35 z 151
V8=${V8:--28.44,189.13,172.00,10.96,204.85,151.00,30} # high oblique from the SW: camera u -30 v -15 z 172 -> u 0 v 15 z 151
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_closeup_CCIS_W9_corner_from_W_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_closeup_CCIS_W9_corner_from_SSW_above_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB" "$V3" ${P}_closeup_CCIS_W9_corner_profile_from_W_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB" "$V4" ${P}_closeup_CCIS_W9_corner_from_S_below_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *5* ]] && EXTRAJ=$EP srun "$CB" "$V5" ${P}_eye_CCIS_W_side_from_W_lawn_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *6* ]] && EXTRAJ=$EP srun "$CB2" "$V6" ${P}_eye_CCIS_SW_corner_from_WSW_lawn_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *7* ]] && EXTRAJ=$EP srun "$CB" "$V7" ${P}_oblique_CCIS_W_side_from_NW_high_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *8* ]] && EXTRAJ=$EP srun "$CB2" "$V8" ${P}_oblique_CCIS_W_side_from_SW_high_${TAGM}_sub $F $D "ws239/upd239.py $CH"
true
