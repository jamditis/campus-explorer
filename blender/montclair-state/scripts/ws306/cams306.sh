# ws306 renders: Kasser front wide stair + ADA ramp (Joe photos 01/02) and the Segal statue clusters (photo 03). Pattern of ws305/cams305.sh.
# 1 oblique from SW high (stair, ramp, arc + statues); 2 eye of the stair from S (photo 02 angle); 3 eye of the statues from E (inner
# side, looking W at the arcade, photo 03 angle); 4 close-up of the ramp mouth + stair west end from SW (photo 01 angle).
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-10} GATE=${GATE:-3000}
export EXTRA="${EXTRA:-}" KEEPJ=$PWD/scripts/ws306/keep306.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws306c}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws306}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws306/extra306.json
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "-212,-160,-100,-45" "-207.0,-96.0,147.0,-182.0,-72.0,130.0,30" ${P}_oblique_Kasser_front_stair_ramp_statues_from_SW_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-200,-168,-78,-48" "-185.0,-69.7,131.75,-183.1,-58.9,131.5,24" ${P}_eye_Kasser_front_stair_from_S_photo02_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-195,-158,-100,-70" "-168.5,-84.0,131.6,-180.5,-86.6,130.6,40" ${P}_eye_statues_arcade_from_E_photo03_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "-200,-170,-78,-50" "-188.8,-68.8,131.5,-187.2,-63.2,130.7,30" ${P}_closeup_Kasser_ADA_ramp_mouth_from_SW_photo01_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
