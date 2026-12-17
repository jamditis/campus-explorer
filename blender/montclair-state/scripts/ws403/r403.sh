# ws402 renders (subrend212, terrain GN on); ONLY selects shots
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws401h}; D=${D:-test}; ONLY=${ONLY:-1}
[[ $ONLY == *1* ]] && srun "-40,60,20,140" "-21,45,160,3,51,146,35" ws403_closeup_Life_Hall_W_band_from_W_above_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "-60,110,-40,160" "-45,10,215,25,60,147,35" ws403_oblique_Life_Hall_from_SW_high_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && srun "0,110,20,140" "78,52,137.2,52,70,143.5,26" ws403_eye_Life_Hall_E_side_from_SE_lawn_${TAGM}_sub $F $D ""
true
[[ $ONLY == *4* ]] && srun "-60,40,0,120" "-30,28,${EZ:-138.5},4,48,142,26" ws403_eye_Life_Hall_W_side_from_W_lawn_${TAGM}_sub $F $D ""
true
[[ $ONLY == *5* ]] && srun "-40,40,40,100" "-16.3,66.9,152,2.5,69,145.5,50" ws403_closeup_Life_Hall_W_pavilion_from_W_${TAGM}_sub $F $D ""
true
