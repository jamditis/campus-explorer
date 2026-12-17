# ws400 resume renders (subrend212, terrain GN on); ONLY selects shots
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state_ws400a.blend}; TAGM=${TAGM:-ws400a}; D=${D:-test}; ONLY=${ONLY:-1}
[[ $ONLY == *1* ]] && srun "-80,30,-100,10" "25,-95,180,-24,-44,146,35" ws400_oblique_Morehead_from_SE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "-90,20,-110,10" "-85,-95,185,-24,-44,146,35" ws400_oblique_Morehead_from_SW_above_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && srun "-90,20,-110,10" "-50,-35,137.25,-34,-52,141.5,24" ws400_eye_Morehead_from_W_walk_${TAGM}_sub $F $D ""
[[ $ONLY == *4* ]] && srun "-90,20,-120,10" "-22,-88,134.6,-28,-55,142,24" ws400_eye_Morehead_from_S_${TAGM}_sub $F $D ""
[[ $ONLY == *5* ]] && srun "-80,20,-110,10" "-6,-80,151,-20,-62,145,35" ws400_closeup_Morehead_SE_hip_projection_eave_${TAGM}_sub $F $D ""
true
# east entrance eye level: u -3, v -33 -> world
[[ $ONLY == *6* ]] && srun "-60,40,-110,10" "6.27,-53.96,136.6,-25.73,-45.91,143.0,28" ws400_eye_Morehead_E_side_middle_${TAGM}_sub $F $D ""
[[ $ONLY == *7* ]] && srun "-60,40,-110,10" "6.00,-75.54,136.3,-19.22,-69.20,143.5,28" ws400_eye_Morehead_E_side_S_${TAGM}_sub $F $D ""
[[ $ONLY == *8* ]] && srun "-60,40,-110,10" "9.41,-61.97,136.3,-15.80,-55.62,143.5,28" ws400_eye_Morehead_E_side_N_${TAGM}_sub $F $D ""
