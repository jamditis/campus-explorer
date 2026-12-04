# ws314 WIPs: 1 oblique Kasser ramp from SE high; 2 eye Kasser ramp from E (photo 01 angle, looking W); 3 eye SC Annex sunken walk from its W end;
# 4 close-up SC Annex door + sign + coping.
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-4500}
export KEEPJ=$PWD/scripts/ws306/keep306.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws314b}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws314}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws314/extra314.json
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "-205,-150,-90,-40" "-165.5,-78.1,140.0,-177.6,-61.4,130.8,35" ${P}_oblique_Kasser_ramp_mouth_from_SE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-205,-150,-90,-40" "-169.4,-65.5,131.7,-187.5,-59.8,131.5,24" ${P}_eye_Kasser_ramp_from_E_photo01_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-30,35,240,285" "-6.5,267.0,139.0,11.3,259.4,137.6,24" ${P}_eye_SC_Annex_sunken_walk_from_W_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "-30,35,240,285" "2.7,263.4,138.4,7.4,264.4,138.9,32" ${P}_closeup_SC_Annex_door_sign_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
