# ws333 WIPs: Life Hall E wall step junction (facade UV + plinth ramp) + moved red maple (EXTRAJ: renamed tree is not in bbox205.json,
# which is why the ws332 Life Hall views showed no tree): 1 oblique from SE high; 2 eye from S along the wall; 3 eye from NE; 4 close-up junction + trunk
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-6000} EXTRAJ=$PWD/scripts/ws333/extra333.json
export KEEPJ=$PWD/scripts/ws330/keep330.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws333a}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws333}; CH=${CH:-ws259/crop259.py}
CB="30,85,40,100"  # x0,x1,y0,y1 (ws332 used "25,40,100,100" = x 25-40 only, which culled the tree)
V1=${V1:-82.0,44.0,160.0,56.0,69.0,138.0,30}
V2=${V2:-59.5,52.0,136.6,55.0,72.0,138.6,26}
V3=${V3:-72.0,62.0,137.2,54.0,71.0,139.4,24}
V4=${V4:-59.0,76.5,137.2,53.7,71.2,138.0,28}
[[ $ONLY == *1* ]] && srun "$CB" "$V1" ${P}_oblique_Life_Hall_E_wall_red_maple_from_SE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && srun "$CB" "$V2" ${P}_eye_Life_Hall_E_wall_from_S_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && srun "$CB" "$V3" ${P}_eye_Life_Hall_E_wall_red_maple_from_E_lawn_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && srun "$CB" "$V4" ${P}_closeup_Life_Hall_E_wall_step_junction_from_NE_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
