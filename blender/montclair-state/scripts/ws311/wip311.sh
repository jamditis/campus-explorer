# ws311 WIPs: 1 oblique of the new east-stair paving from NE high; 2 eye from the E plaza (photo 02 angle); 3 eye from NE looking SW
# along the stair foot; 4 close-up of the stair foot + brick band.
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-4500}
export KEEPJ=$PWD/scripts/ws306/keep306.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws311a}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws311}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws311/extra311.json
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "-200,-145,-80,-25" "-151.3,-40.5,148.0,-170.0,-53.5,130.5,22" ${P}_oblique_Kasser_E_stair_paving_from_NE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-205,-158,-70,-38" "-166.5,-57.8,131.85,-195.1,-52.0,133.6,24" ${P}_eye_Kasser_E_stair_from_E_plaza_photo02_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-200,-145,-80,-25" "-160.5,-49.0,132.6,-176.0,-57.0,130.6,24" ${P}_eye_Kasser_E_stair_foot_from_NE_plaza_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "-190,-150,-75,-30" "-169.9,-52.1,131.9,-174.3,-53.0,130.4,24" ${P}_closeup_Kasser_E_stair_foot_straight_brick_band_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
