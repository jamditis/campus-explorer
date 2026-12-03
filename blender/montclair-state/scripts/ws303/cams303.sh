# ws303 renders (#348 Student Center north entrance). Pattern of ws302/cams302.sh: terrain GN on (subrend212 + KEEPMOD), crop259.
# View 1 = #348's camera (model (-7.9, 346.0) looking due south at eye height); 2 = eye 12 m out on the door's normal;
# 3 = close-up 5 m out; 4 = oblique from NNE high; 5 = eye from the NE on the Quad Road walk.
# Views 2 and 3 follow the door at (-7.67, 333.28) (ws303c); ws303a/b test renders used (-9.20, 335.47).
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-40} GATE=${GATE:-3000}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws212/subrend212.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws303a}; D=${D:-wip}; ONLY=${ONLY:-12345}; P=${P:-ws303}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws262/extra262p.json
B="-50,30,300,380"
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$B" "-7.9,346.0,141.7,-7.9,330.0,141.5,30" ${P}_eye_SC_N_approach_348cam_from_N_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$B" "-2.98,344.33,141.90,-7.67,333.28,141.70,35" ${P}_eye_SC_N_entrance_from_NNE_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$B" "-5.71,337.89,141.95,-7.67,333.28,141.60,35" ${P}_closeup_SC_N_entrance_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$B" "8.0,372.0,165.0,-9.0,336.0,142.0,30" ${P}_oblique_SC_N_face_from_NNE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *5* ]] && EXTRAJ=$EP srun "$B" "6.0,346.0,141.6,-7.67,333.28,141.5,30" ${P}_eye_SC_N_entrance_from_NE_on_walk_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
