# ws332 WIPs: #243 remaining trees moved off walls: 1 oblique Life Hall from SE high; 2 eye Schmitt pavilion sugar maple;
# 3 eye CELS red maple from SE; 4 close-up Life Hall red maple trunk vs west wall
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-6000}
export KEEPJ=$PWD/scripts/ws330/keep330.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws332a}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws332}; CH=${CH:-ws259/crop259.py}
V1=${V1:-82.0,44.0,160.0,56.0,69.0,138.0,30}
V2=${V2:-15.0,123.0,140.0,5.0,138.0,141.0,24}
V3=${V3:-124.0,142.0,138.8,110.0,156.0,140.5,24}
V4=${V4:-61.0,61.0,137.3,54.0,71.0,139.5,28}
[[ $ONLY == *1* ]] && srun "25,40,100,100" "$V1" ${P}_oblique_Life_Hall_tree_off_wall_from_SE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && srun "-20,110,35,160" "$V2" ${P}_eye_Schmitt_pavilion_sugar_maple_from_SE_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && srun "90,130,135,175" "$V3" ${P}_eye_CELS_red_maple_off_wall_from_SE_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && srun "25,40,100,100" "$V4" ${P}_closeup_Life_Hall_red_maple_trunk_W_wall_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
