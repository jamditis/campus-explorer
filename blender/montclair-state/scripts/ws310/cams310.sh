# ws309 renders: 1 oblique of the Kasser east stair + E-W ADA ramp from SE high; 2 eye from the E plaza looking WNW (photo 02
# angle); 3 eye from the S plaza looking N at the ramp's south wall; 4 close-up of the ramp mouth looking W up the ramp (photo 01).
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-7500}
export KEEPJ=$PWD/scripts/ws306/keep306.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws310a}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws309}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws310/extra310.json
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "-210,-150,-100,-30" "-158.0,-92.0,150.0,-181.0,-61.0,131.0,26" ${P}_oblique_Kasser_E_stair_EW_ramp_from_SE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-205,-158,-70,-38" "-166.5,-57.8,131.85,-195.1,-52.0,133.6,24" ${P}_eye_Kasser_E_stair_from_E_plaza_photo02_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-205,-160,-80,-45" "-189.6,-67.5,131.8,-181.9,-61.9,131.3,24" ${P}_eye_Kasser_ramp_S_wall_from_SW_plaza_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "-200,-165,-75,-45" "-172.9,-63.6,131.8,-188.5,-58.6,131.2,22" ${P}_closeup_Kasser_ramp_mouth_up_ramp_photo01_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
