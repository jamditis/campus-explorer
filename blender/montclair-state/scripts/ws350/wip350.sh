# ws350 WIPs (renders/wip): 1 high oblique Chapin S lot from NE; 2 eye island from the SE (island N edge, no dark slot);
# 3 eye lot from SW; 4 close-up SW corner from the SE (ridge overlay, island N edge beyond)
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-3500}
export KEEPJ=$PWD/scripts/ws346/keep346.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws350c}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws350}; CH=${CH:-ws259/crop259.py}
EP=${EP:-$PWD/scripts/ws350/extra350.json}
CB=${CB:--250,-180,-272,-226}
V1=${V1:--190.0,-228.0,142.0,-214.0,-253.0,121.0,28}
V2=${V2:--223.5,-258.0,121.7,-229.0,-253.5,120.3,30}
V3=${V3:--236.0,-262.0,122.0,-212.0,-248.0,121.0,30}
V4=${V4:--226.2,-255.6,121.3,-228.9,-253.3,120.35,35}
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_oblique_Chapin_S_lot_from_NE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_eye_Chapin_S_island_from_SE_N_edge_no_slot_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-250,-110,-272,-200" "$V3" ${P}_eye_Chapin_S_lot_from_SW_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB" "$V4" ${P}_closeup_Chapin_S_SW_corner_ridge_overlay_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
