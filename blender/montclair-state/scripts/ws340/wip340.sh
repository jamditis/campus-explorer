# ws339 WIPs: 1 oblique N high over Cole east block + addition; 2 eye from N lawn into set-back; 3 eye from E at the addition east face (windows, service panel); 4 close-up service panel/plinth
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-3500}
export KEEPJ=$PWD/scripts/ws330/keep330.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws340a}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws340}; CH=${CH:-ws259/crop259.py}
EP=${EP:-$PWD/scripts/ws339/extra339.json}
CB="-135,-40,-100,-30"
V1=${V1:--70.0,-45.0,165.0,-93.0,-75.0,133.0,28}
V2=${V2:--90.0,-69.5,135.8,-91.0,-86.0,132.6,22}
V3=${V3:--74.0,-79.0,135.0,-85.6,-86.0,137.0,40}
V4=${V4:--89.5,-73.5,134.6,-91.5,-79.5,132.6,35}
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_oblique_Cole_east_block_and_addition_from_NE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_eye_Cole_east_block_setback_planting_from_N_lawn_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB" "$V3" ${P}_eye_Cole_east_block_end_wall_from_E_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB" "$V4" ${P}_closeup_Cole_court_plant_rows_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
