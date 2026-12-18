#!/bin/bash
set -e
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export EXTRA="${EXTRA:-WS408_Dickson_wing_east_step_wall_UNVERIFIED}" HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state_ws415b.blend}; TAGM=${TAGM:-ws415b}; D=${D:-wip}; ONLY=${ONLY:-OWFC}
[[ $ONLY == *O* ]] && srun "-20,170,40,220" "180,40,240,75,125,143,28" ws415_oblique_overview_Speech_Memorial_from_SE_high_${TAGM}_sub $F $D ""
[[ $ONLY == *W* ]] && KEEPMOD="Footpaths_OSM OZ_walk_joints_auto_GN_UNVERIFIED PA_walk_panel_tone_chips_UNVERIFIED" srun "10,140,80,200" "45.1,146.5,139.5,80.9,133.4,143.5,26" ws415_eye_Speech_from_W_lawn_${TAGM}_sub $F $D ""
[[ $ONLY == *F* ]] && srun "60,170,60,200" "113.1,122.0,135.7,90.9,112.3,140,20" ws415_eye_Speech_E_front_from_NE_lawn_${TAGM}_sub $F $D ""
[[ $ONLY == *C* ]] && srun "40,140,110,180" "115,148,141.5,92,136,142.0,26" ws415_closeup_Speech_NE_${TAGM}_sub $F $D ""
