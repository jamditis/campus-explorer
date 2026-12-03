# ws305 renders (CCOM tower west bed: azaleas as direct copies, f305a). Pattern of ws304/cams304.sh.
# 1 oblique from WSW high; 2 eye from W on the lawn; 3 eye from NW along the tower face; 4 close-up of the bed from SW.
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-10} GATE=${GATE:-3000}
KJ=$PWD/scripts/ws305/keep305.json
export EXTRA="${EXTRA:-}" KEEPJ=$KJ KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws305b}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws305}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws305/extra305.json
B="-70,30,-30,70"; BE="-50,5,-5,50"
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$B" "-58.0,2.0,162.0,-18.0,22.0,140.0,30" ${P}_oblique_CCOM_tower_W_bed_from_WSW_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$BE" "-34.0,17.0,139.0,-20.0,21.5,138.2,32" ${P}_eye_CCOM_tower_W_bed_from_W_lawn_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$BE" "-27.0,34.0,139.0,-19.5,20.0,138.0,32" ${P}_eye_CCOM_tower_W_bed_from_NW_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$BE" "-25.0,17.0,138.8,-20.3,21.5,137.7,35" ${P}_closeup_CCOM_tower_W_bed_azaleas_from_SW_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
