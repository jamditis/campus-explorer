# ws339 SC north entrance (#348) views: 1 eye from N (Quad Road), 2 close-up of the door
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-3500}
export KEEPJ=$PWD/scripts/ws330/keep330.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws339a}; D=${D:-wip}; ONLY=${ONLY:-12}; P=${P:-ws339}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws339/extra339.json
CB="-45,30,315,365"
V1=${V1:--9.0,356.0,142.0,-7.7,333.3,141.5,32}
V2=${V2:--9.5,342.0,141.9,-7.7,333.3,141.6,38}
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_eye_Student_Center_north_entrance_from_Quad_Road_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_closeup_Student_Center_north_door_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
