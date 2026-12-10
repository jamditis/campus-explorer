# ws346 WIPs (cameras 1-4 = ws345; 5 = #245 walk beds eye check from the E, to renders/test)
# panel, plant clumps); 3 eye from the N lawn into the planted court (leaf clumps at mid distance); 4 close-up panel base + head
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-3500}
export KEEPJ=$PWD/scripts/ws346/keep346.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws346c}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws346}; CH=${CH:-ws259/crop259.py}
EP=${EP:-$PWD/scripts/ws346/extra346.json}
CB="-135,-40,-100,-30"
V1=${V1:--70.0,-45.0,165.0,-93.0,-75.0,133.0,28}
V2=${V2:--88.46,-78.62,135.3,-97.31,-81.26,133.6,28}
V3=${V3:--90.0,-69.5,135.8,-91.0,-86.0,132.6,22}
V4=${V4:--96.07,-82.99,133.45,-97.19,-81.18,132.75,30}
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_oblique_Cole_east_block_and_addition_from_NE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_eye_Cole_addition_E_face_gravel_strip_from_court_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB" "$V3" ${P}_eye_Cole_court_plant_clumps_from_N_lawn_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB" "$V4" ${P}_closeup_Cole_gravel_strip_wall_foot_wet_line_cobbles_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
V5=${V5:--65.97,-68.82,136.0,-79.58,-65.54,134.6,30}
[[ $ONLY == *5* ]] && EXTRAJ=$EP srun "$CB" "$V5" ${P}_eye_245_Cole_walk_beds_E_of_round_plaza_from_E_${TAGM}_main_sub $F test "ws239/upd239.py $CH"
true
