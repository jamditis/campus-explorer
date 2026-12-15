# ws399 after renders of the stain fix (subrend212, terrain GN on), main ws399a
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py PCT=${PCT:-100}
F=${F:-montclair_state_ws399a.blend}; TAGM=${TAGM:-ws399a}; D=${D:-test}; ONLY=${ONLY:-123}
[[ $ONLY == *1* ]] && srun "-10,150,20,175" "160,10,225,50,100,150,32" ws399_oblique_Memorial_Speech_Life_from_SE_high_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && PCT=75 srun "-80,30,-100,10" "25,-95,180,-24,-44,146,35" ws399_oblique_Morehead_from_SE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && PCT=75 srun "-10,140,30,175" "36,152,140,58,105,146,26" ws399_eye_Memorial_Aud_from_N_walk_${TAGM}_sub $F $D ""
true
