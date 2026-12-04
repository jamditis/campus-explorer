source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-5000}
export KEEPJ=$PWD/scripts/ws306/keep306.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws311a}; D=${D:-test}; CH=${CH:-ws259/crop259.py}
EXTRAJ=$PWD/scripts/ws311/extra311.json srun "${CR:--200,-145,-80,-25}" "$CAMS" ${NAME}_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
