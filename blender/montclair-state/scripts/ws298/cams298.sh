# ws298 renders (Codex P1 on #353: west edge of the Kasser plaza deck regrade). Same pattern as ws297/cams297.sh.
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-40} GATE=${GATE:-4300}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws234/subrend234.py
export EXTRA=""
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws298a}; D=${D:-test}; ONLY=${ONLY:-1234}; P=${P:-ws298}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws262/extra262p.json
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "-235,-150,-105,-30" "-212.0,-92.0,146.0,-190.0,-64.0,129.0,30" ${P}_oblique_Kasser_lower_plaza_W_edge_from_SW_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-230,-170,-90,-40" "-192.5,-69.0,130.4,-205.0,-64.0,128.8,30" ${P}_eye_Kasser_lower_plaza_looking_W_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-230,-170,-90,-40" "-206.0,-70.0,130.2,-192.0,-64.0,129.5,30" ${P}_eye_Kasser_lower_plaza_from_W_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "-215,-180,-85,-45" "-201.5,-72.5,130.2,-197.0,-65.0,128.6,30" ${P}_closeup_Kasser_deck_W_edge_seam_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
