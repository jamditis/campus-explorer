# ws304 renders (UNIFY W73 rest: SC north lawn beds, walk 313028552 lift, door threshold). Pattern of ws303/cams303.sh.
# 1 oblique from NNE high (= ws303 view 4); 2 eye from NW on the lawn at the W wing foot; 3 eye from NE on the Quad Road walk
# (= ws303 view 5); 4 close-up of the lifted diagonal walk and the S bed from NW; 5 close-up of the door threshold (= ws303 view 3).
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-40} GATE=${GATE:-3000}
Y="$(for i in 0 1 2 3 4 5 6 7 8; do echo -n "WS304_SC_N_bed_yew_0${i}_Shrub_Yew_ortho2020_UNVERIFIED "; done)"
export EXTRA="${EXTRA:-WS304_SC_N_planting_beds_mulch_ortho2020_UNVERIFIED $Y}" KEEPMOD="$Y Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws212/subrend212.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws304a}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws304}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws262/extra262p.json
B="-50,30,300,380"
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$B" "8.0,372.0,165.0,-9.0,336.0,142.0,30" ${P}_oblique_SC_N_lawn_beds_from_NNE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$B" "-36.0,353.0,141.9,-16.0,342.0,141.0,32" ${P}_eye_SC_N_W_wing_foot_from_NW_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$B" "6.0,346.0,141.6,-12.0,343.0,141.0,32" ${P}_eye_SC_N_beds_from_NE_on_walk_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$B" "-25.0,356.5,142.3,-19.0,349.0,140.4,35" ${P}_closeup_SC_N_diag_walk_bed_edge_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *5* ]] && EXTRAJ=$EP srun "$B" "-5.71,337.89,141.95,-7.67,333.28,141.60,35" ${P}_closeup_SC_N_door_threshold_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *6* ]] && EXTRAJ=$EP srun "$B" "-6.0,350.0,142.5,-12.5,344.0,140.6,35" ${P}_closeup_SC_N_bed_yews_from_NE_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
