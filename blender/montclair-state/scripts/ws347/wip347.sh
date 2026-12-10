# ws347 WIPs: 1 high oblique NE (= ws346 V1); 2 eye at the addition face from the court, gravel strip cobbles (= ws346 V2);
# 3 eye #245 walk beds E of the round plaza from the E (= ws346 V5, now in wip); 4 close-up dry court plants with bare stems from the N;
# 5 close-up gravel strip cobbles (= ws346 V4) to renders/test
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-3500}
export KEEPJ=$PWD/scripts/ws346/keep346.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws347c}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws347}; CH=${CH:-ws259/crop259.py}
EP=${EP:-$PWD/scripts/ws346/extra346.json}
CB="-135,-40,-100,-30"
V1=${V1:--70.0,-45.0,165.0,-93.0,-75.0,133.0,28}
V2=${V2:--88.46,-78.62,135.3,-97.31,-81.26,133.6,28}
V3=${V3:--65.97,-68.82,136.0,-79.58,-65.54,134.6,30}
V4=${V4:--89.75,-77.25,133.95,-90.4,-78.75,133.05,30}
V5=${V5:--96.07,-82.99,133.45,-97.19,-81.18,132.75,30}
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_oblique_Cole_east_block_and_walk_beds_from_NE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_eye_Cole_addition_E_face_gravel_strip_cobbles_from_court_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB" "$V3" ${P}_eye_245_Cole_walk_bed_shrubs_varied_from_E_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB" "$V4" ${P}_closeup_Cole_court_dry_plants_bare_stems_from_N_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *5* ]] && EXTRAJ=$EP srun "$CB" "$V5" ${P}_closeup_Cole_gravel_strip_cobble_sizes_${TAGM}_main_sub $F test "ws239/upd239.py $CH"
true
