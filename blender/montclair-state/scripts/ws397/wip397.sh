# ws396 WIPs / tests: 1 close-up of the CCIS high block south end from the SSW above; 2 profile from the S at roof level; 3 eye from the S lawn; 4 high oblique SW; 5 high oblique SE; 6 eye W lawn; 7 close-up brick block S coping.
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-4000}
Y316="$(for i in 0 1 2 3 4 5 6; do echo -n "WS316_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
Y317="$(for i in 0 1 2 3 4 5; do echo -n "WS317_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
export KEEPJ=$PWD/scripts/ws323/keep323.json KEEPMOD="${Y316}${Y317}Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws397}; D=${D:-wip}; ONLY=${ONLY:-1578}; P=ws397; CH=ws259/crop259.py
EP=${EP:-$PWD/scripts/ws387/extra387.json}
CB=${CB:--20,70,165,240}; CB2=${CB2:--45,70,160,240}
V1=${V1:--1.26,191.60,158.00,10.4,197.8,151.0,40}   # u -6 v -2 z 158 -> u 4 v 8 z 151
V2=${V2:-5.82,177.68,158.00,13.83,196.33,150.00,35}   # u 8 v -8 z 150 -> u 4 v 8.5 z 152 (profile from the S)
V3=${V3:-38.63,167.93,142.00,17.39,194.47,150.00,30}    # eye ESE: u 40 v -8 z 142 -> u 10 v 8 z 150
V4=${V4:--28.44,189.13,172.00,10.96,204.85,151.00,30} # high oblique SW
V5=${V5:-$(python3 scripts/ws397/cam.py 30 -15 172 4 15 151 30)}  # high oblique SE
V6=${V6:--15.83,203.30,140.60,8.20,198.42,151.00,30}  # eye WSW lawn: camera u -24 v 3 z 140.6 -> u 0 v 8 z 151
V7=${V7:-3.08,197.90,157.20,8.30,199.68,154.30,40}    # brick block S coping close-up
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB2" "$V1" ${P}_closeup_CCIS_high_block_S_end_from_SSW_above_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB2" "$V2" ${P}_profile_CCIS_high_block_S_end_from_S_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB2" "$V3" ${P}_eye_CCIS_S_end_from_S_lawn_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB2" "$V4" ${P}_oblique_CCIS_SW_high_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *5* ]] && EXTRAJ=$EP srun "$CB2" "$V5" ${P}_oblique_CCIS_SE_high_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *6* ]] && EXTRAJ=$EP srun "$CB2" "$V6" ${P}_eye_CCIS_SW_corner_from_WSW_lawn_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *7* ]] && EXTRAJ=$EP srun "$CB" "$V7" ${P}_closeup_CCIS_brick_block_S_coping_${TAGM}_sub $F $D "ws239/upd239.py $CH"
true
