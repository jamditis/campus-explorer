# ws315 WIPs: 1 oblique SC Annex sunken walk from SW high; 2 eye from the W stair top (photo 07 angle); 3 eye from the E end looking W;
# 4 close-up W stair, nosings, cap rails.
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-4500}
export KEEPJ=$PWD/scripts/ws306/keep306.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws315a}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws315}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws315/extra315.json
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "-30,35,240,285" "-27.67,255.48,152.0,1.5,264.33,137.5,26" ${P}_oblique_SC_Annex_sunken_walk_from_SW_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-30,35,240,285" "-11.99,269.94,140.85,7.24,260.01,138.3,20" ${P}_eye_SC_Annex_W_stair_top_photo07_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-30,35,240,285" "12.75,258.86,139.65,-7.79,268.06,138.6,24" ${P}_eye_SC_Annex_walk_from_E_end_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "-30,35,240,285" "-4.25,264.94,138.9,-8.32,267.86,138.4,26" ${P}_closeup_SC_Annex_W_stair_rails_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
