# ws404 renders (subrend212, terrain GN on); ONLY selects shots. Camera "cx,cy,cz,tx,ty,tz,lens" in world coords.
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws404a}; D=${D:-test}; ONLY=${ONLY:-1}
[[ $ONLY == *1* ]] && srun "-40,80,90,170" "-30,140,190,15,75,147,35" ws404_oblique_Life_Hall_from_NW_high_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "-30,60,70,150" "${NCAM:-2,124,139.5,18,97,144.5},26" ws404_eye_Life_Hall_N_pavilion_from_NW_walk_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && srun "-60,40,0,120" "-30,28,${EZ:-138.5},4,48,142,26" ws404_eye_Life_Hall_W_side_from_W_lawn_${TAGM}_sub $F $D ""
[[ $ONLY == *4* ]] && srun "-30,50,70,140" "-4,124,163,19,96,146,35" ws404_closeup_Life_Hall_N_pavilion_from_NW_above_${TAGM}_sub $F $D ""
[[ $ONLY == *5* ]] && srun "-40,40,40,100" "-16.3,66.9,152,2.5,69,145.5,50" ws404_closeup_Life_Hall_W_pavilion_from_W_${TAGM}_sub $F $D ""
[[ $ONLY == *6* ]] && srun "0,110,20,140" "78,52,137.2,52,70,143.5,26" ws404_eye_Life_Hall_E_side_from_SE_lawn_${TAGM}_sub $F $D ""
true
