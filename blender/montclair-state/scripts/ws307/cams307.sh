# ws307 renders (pattern of ws306/cams306.sh): 1 oblique from SW high over the Cole arc plaza (statues, cafe tables) to Cole Hall's
# wing cupolas; 2 eye of the Kasser ramp landing + stair from WSW (photo 01 angle); 3 eye of the statues + cafe tables from E (photo 03
# angle); 4 close-up of the W wing cupola from SSE at roof height (photo 04 form).
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-10} GATE=${GATE:-3000}
export KEEPJ=$PWD/scripts/ws306/keep306.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws307b}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws307}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws307/extra307.json
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "-205,-80,-125,-50" "-208.0,-128.0,166.0,-158.0,-86.0,136.0,28" ${P}_oblique_Cole_plaza_tables_to_Cole_wing_cupolas_from_SW_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-200,-168,-78,-48" "-185.0,-69.7,131.75,-185.6,-59.0,131.9,24" ${P}_eye_Kasser_stair_ramp_landing_guards_from_S_photo02_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-195,-158,-100,-70" "-168.5,-84.0,131.6,-180.5,-83.6,130.6,30" ${P}_eye_statues_cafe_tables_arcade_from_E_photo03_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "-150,-125,-100,-78" "-133.0,-104.5,150.5,-137.0,-89.4,152.0,40" ${P}_closeup_Cole_W_wing_cupola_from_SSE_photo04_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
