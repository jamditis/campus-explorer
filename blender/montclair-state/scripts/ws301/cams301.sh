# ws301 renders (#354 rule-6 route: DTM clamp dropped, lower plaza deck raised to clear the DTM). Pattern of ws274/cams274.sh: terrain GN on (subrend234 + KEEPMOD), crop259.
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-40} GATE=${GATE:-4300}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws212/subrend212.py
export EXTRA=""
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws301a}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws301}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws262/extra262p.json
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "-235,-150,-105,-30" "-212.0,-92.0,146.0,-186.0,-62.0,129.5,30" ${P}_oblique_Kasser_plaza_stair_from_SW_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-225,-160,-90,-40" "-200.0,-65.5,130.4,-185.0,-63.0,130.2,30" ${P}_eye_Kasser_stair_from_W_lower_plaza_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-225,-160,-90,-40" "-177.5,-64.5,131.8,-192.0,-63.5,129.2,30" ${P}_eye_Kasser_stair_from_E_upper_plaza_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "-215,-170,-85,-45" "-195.5,-70.5,130.6,-190.0,-63.5,129.4,30" ${P}_closeup_Kasser_stair_foot_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
