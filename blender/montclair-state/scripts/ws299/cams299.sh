# ws299 renders: Kasser lower plaza deck SW edge straightened (f299a) + landing lip closed (f299b). subrend212 (terrain GN on), crop259.
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-40} GATE=${GATE:-4300}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws212/subrend212.py
export EXTRA=""
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws299b}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws299}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws262/extra262p.json
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "-235,-150,-105,-30" "-212.0,-92.0,146.0,-190.0,-64.0,129.0,30" ${P}_oblique_Kasser_lower_plaza_SW_edge_from_SW_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-225,-170,-100,-45" "-204.0,-84.0,130.3,-193.0,-72.0,128.9,30" ${P}_eye_Kasser_deck_SW_edge_from_berm_lawn_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-215,-160,-85,-45" "-178.0,-62.0,131.9,-188.0,-65.0,130.2,30" ${P}_eye_Kasser_upper_plaza_landing_from_E_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "-215,-180,-95,-60" "-201.5,-81.0,130.0,-196.5,-76.5,128.4,30" ${P}_closeup_Kasser_deck_SW_edge_straight_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
