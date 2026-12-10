# ws348 WIPs (renders/wip): 1 high oblique Chapin S lot from NE; 2 eye lot from SW (S curb corner); 3 eye lot from E (S curb foot);
# 4 close-up WS128 drive N curb gutter + mulch strip edge (the 8 cm lawn poke and dark slot fixed)
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-3500}
export KEEPJ=$PWD/scripts/ws346/keep346.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws348c}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws348}; CH=${CH:-ws259/crop259.py}
EP=${EP:-$PWD/scripts/ws348/empty.json}
CB=${CB:--250,-180,-272,-226}
V1=${V1:--190.0,-228.0,142.0,-214.0,-253.0,121.0,28}
V2=${V2:--236.0,-262.0,122.0,-212.0,-248.0,121.0,30}
V3=${V3:--200.5,-248.0,123.1,-222.0,-253.5,120.9,30}
V4=${V4:--226.3,-243.6,121.6,-226.9,-240.2,120.3,30}
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_oblique_Chapin_S_lot_from_NE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_eye_Chapin_S_lot_from_SW_S_curb_corner_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB" "$V3" ${P}_eye_Chapin_S_lot_from_E_S_curb_foot_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB" "$V4" ${P}_closeup_Chapin_S_drive_N_curb_gutter_mulch_edge_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
