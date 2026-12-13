# ws390 WIPs: 1 = close-up of the high block NE eave corner from below the NE (new), 2 = close-up of the SE end of the east eave and
# the east bay roof join from below the SE (new), 3 = eye from the NE lawn (ws388 V3), 4 = high oblique over the NE corner and east eave from the NE (new).
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-4000}
Y316="$(for i in 0 1 2 3 4 5 6; do echo -n "WS316_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
Y317="$(for i in 0 1 2 3 4 5; do echo -n "WS317_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
export KEEPJ=$PWD/scripts/ws323/keep323.json KEEPMOD="${Y316}${Y317}Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws390}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=ws390; CH=ws259/crop259.py
EP=${EP:-$PWD/scripts/ws387/extra387.json}
CB=${CB:--20,70,165,240}
V1=${V1:-55.90,241.05,146.00,44.06,235.80,154.00,30}  # NE corner close-up: camera u 27 v 66 z 146 -> u 18.2 v 56.5 z 154
V2=${V2:-36.29,192.88,146.50,31.23,205.94,154.00,30}  # SE end close-up: camera u 28 v 14 z 146.5 -> u 18.2 v 24 z 154
V3=${V3:-59.6,211.2,140.6,26.8,198.1,148,28}
V4=${V4:-67.32,244.85,170.00,38.69,228.86,153.50,32}  # high oblique over the NE corner: camera u 36 v 74 z 170 -> u 16 v 48 z 153.5
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "${CB1:--20,80,165,310}" "$V1" ${P}_closeup_CCIS_NE_eave_corner_from_NE_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_closeup_CCIS_E_eave_SE_end_bay_join_from_SE_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB" "$V3" ${P}_eye_CCIS_E_side_from_NE_lawn_${TAGM}_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB" "$V4" ${P}_oblique_CCIS_NE_corner_E_eave_from_NE_high_${TAGM}_sub $F $D "ws239/upd239.py $CH"
true
