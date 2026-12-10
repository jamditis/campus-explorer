# ws348 survey/WIP renders. 1 high oblique Chapin S lot from NE; 2 eye SW corner notch from NE; 3 eye S curb foot from N; 4 eye lot from SW
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-3500}
export KEEPJ=$PWD/scripts/ws346/keep346.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws347c}; D=${D:-test}; ONLY=${ONLY:-1234}; P=${P:-ws348}; CH=${CH:-ws259/crop259.py}
EP=${EP:-$PWD/scripts/ws348/empty.json}
CB=${CB:--250,-180,-272,-226}
V1=${V1:--190.0,-228.0,142.0,-214.0,-253.0,121.0,28}
V2=${V2:--223.5,-249.0,121.9,-228.5,-253.5,120.4,30}
V3=${V3:--211.0,-251.5,122.2,-213.5,-257.0,120.9,30}
V4=${V4:--236.0,-262.0,122.0,-212.0,-248.0,121.0,30}
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_oblique_Chapin_S_lot_from_NE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_eye_Chapin_S_lot_SW_corner_island_curb_from_NE_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB" "$V3" ${P}_eye_Chapin_S_lot_S_curb_foot_x-213_from_N_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB" "$V4" ${P}_eye_Chapin_S_lot_from_SW_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
