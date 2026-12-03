# ws308 renders (pattern of ws307/cams307.sh): 1 oblique of the Kasser front stair + east wrap from SE high; 2 eye of the stair from
# S (photo 02 angle); 3 eye from E along the plaza (wrap side steps); 4 close-up of the east wrap corner.
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-10} GATE=${GATE:-3000}
export KEEPJ=$PWD/scripts/ws306/keep306.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws308a}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws308}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws308/extra308.json
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "-210,-150,-100,-30" "-158.0,-92.0,150.0,-181.0,-61.0,131.0,26" ${P}_oblique_Kasser_front_stair_E_wrap_from_SE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-200,-165,-78,-45" "-185.07,-66.15,131.85,-179.27,-59.93,131.3,22" ${P}_eye_Kasser_front_stair_from_S_photo02_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-200,-160,-80,-45" "-168.45,-65.92,131.9,-179.01,-58.97,131.0,26" ${P}_eye_Kasser_stair_E_wrap_from_E_plaza_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "-195,-165,-75,-48" "-174.54,-67.41,132.3,-177.24,-61.03,130.7,30" ${P}_closeup_Kasser_stair_E_wrap_corner_from_SE_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
