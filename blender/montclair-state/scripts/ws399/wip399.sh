# ws399 WIP views (subrend212, terrain GN on), main ws399d. ONLY digits
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py
F=${F:-montclair_state_ws399d.blend}; TAGM=${TAGM:-ws399d_main}; D=${D:-wip}; ONLY=${ONLY:-1234}
[[ $ONLY == *1* ]] && PCT=100 srun "-200,130,-20,330" "130,-70,330,-30,140,140,30" ws399_overview_core_from_SSE_high_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && PCT=75 srun "-10,140,30,175" "36,152,140,58,105,146,26" ws399_eye_Memorial_Aud_from_N_walk_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && PCT=75 srun "-10,140,30,175" "120,62,139,72,98,147,30" ws399_eye_Memorial_Aud_from_SE_${TAGM}_sub $F $D ""
[[ $ONLY == *4* ]] && PCT=100 srun "-40,90,-10,120" "-12,28,172,25,62,147,35" ws399_closeup_Life_Hall_flat_roof_from_SW_above_${TAGM}_sub $F $D ""
true
