# ws349 WIPs (renders/wip): 1 high oblique Chapin S lot from NE; 2 eye lot from SW (S curb corner + corner fill);
# 3 eye island N edge from the drive E (new N curb); 4 close-up SW corner from SE (corner fill, curb end)
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-3500}
export KEEPJ=$PWD/scripts/ws346/keep346.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws349c}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws349}; CH=${CH:-ws259/crop259.py}
EP=${EP:-$PWD/scripts/ws349/extra349.json}
CB=${CB:--250,-180,-272,-226}
V1=${V1:--190.0,-228.0,142.0,-214.0,-253.0,121.0,28}
V2=${V2:--236.0,-262.0,122.0,-212.0,-248.0,121.0,30}
V3=${V3:--222.0,-244.4,121.7,-232.0,-247.4,120.3,30}
V4=${V4:--226.2,-255.6,121.3,-228.9,-253.3,120.35,35}
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_oblique_Chapin_S_lot_from_NE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-250,-110,-272,-200" "$V2" ${P}_eye_Chapin_S_lot_from_SW_corner_fill_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB" "$V3" ${P}_eye_Chapin_S_island_N_curb_from_drive_E_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB" "$V4" ${P}_closeup_Chapin_S_lot_SW_corner_fill_curb_end_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
