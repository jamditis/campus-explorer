# ws349 survey renders: A eye SW corner from SE; B eye island N edge from the drive E; C eye SW corner from N (drive)
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-3500}
export KEEPJ=$PWD/scripts/ws346/keep346.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws348c}; D=${D:-test}; ONLY=${ONLY:-ABC}; P=${P:-ws349}; CH=${CH:-ws259/crop259.py}
EP=${EP:-$PWD/scripts/ws349/extra349.json}
CB=${CB:--250,-180,-272,-226}
VA=${VA:--223.5,-258.0,121.7,-229.0,-253.5,120.3,30}
VB=${VB:--223.0,-244.6,121.7,-231.5,-247.5,120.3,30}
VC=${VC:--226.0,-247.5,121.7,-229.0,-254.5,120.3,30}
[[ $ONLY == *A* ]] && EXTRAJ=$EP srun "$CB" "$VA" ${P}_eye_Chapin_S_lot_SW_corner_from_SE_${TAGM}${SFX}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *B* ]] && EXTRAJ=$EP srun "$CB" "$VB" ${P}_eye_Chapin_S_island_N_edge_from_drive_E_${TAGM}${SFX}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *C* ]] && EXTRAJ=$EP srun "$CB" "$VC" ${P}_eye_Chapin_S_lot_SW_corner_from_N_${TAGM}${SFX}_main_sub $F $D "ws239/upd239.py $CH"
true
