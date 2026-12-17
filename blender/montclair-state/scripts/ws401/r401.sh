# ws401 renders (subrend212, terrain GN on); ONLY selects shots
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws400z}; D=${D:-test}; ONLY=${ONLY:-1234}
[[ $ONLY == *1* ]] && srun "-60,110,-40,160" "-45,10,215,25,60,147,35" ws401_oblique_Life_Hall_from_SW_high_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "-40,60,20,140" "-30,70,137.5,-6,70,144,28" ws401_eye_Life_Hall_W_side_from_W_lawn_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && srun "0,110,20,140" "62,60,137.5,40,60,145,28" ws401_eye_Life_Hall_E_side_from_E_${TAGM}_sub $F $D ""
[[ $ONLY == *4* ]] && srun "-40,60,20,140" "-25,45,165,-6,62,147,35" ws401_closeup_Life_Hall_W_tile_band_from_SW_above_${TAGM}_sub $F $D ""
[[ $ONLY == *5* ]] && srun "-40,60,80,160" "-25,125,137,-5,100,145,28" ws401_eye_Life_Hall_N_pavilion_from_NW_${TAGM}_sub $F $D ""
true
[[ $ONLY == *6* ]] && srun "-40,60,-30,40" "-20,-5,137,16,14,145,28" ws401_eye_Life_Hall_S_end_from_SW_${TAGM}_sub $F $D ""
[[ $ONLY == *7* ]] && srun "-40,80,90,170" "-30,140,190,15,75,147,35" ws401_oblique_Life_Hall_from_NW_high_${TAGM}_sub $F $D ""
[[ $ONLY == *8* ]] && srun "30,95,35,105" "78,52,137.2,52,70,143.5,26" ws401_eye_Life_Hall_E_side_from_SE_lawn_${TAGM}_sub $F $D ""
[[ $ONLY == *9* ]] && srun "-50,30,50,130" "-34,100,137.0,-4,84,144.5,26" ws401_eye_Life_Hall_W_side_from_NW_walk_${TAGM}_sub $F $D ""
[[ $ONLY == *a* ]] && srun "-40,60,80,150" "-22,124,137.0,0,100,145,28" ws401_eye_Life_Hall_N_pavilion_from_NW_walk_${TAGM}_sub $F $D ""
[[ $ONLY == *b* ]] && srun "-40,60,80,150" "-30,70,150,-8,72,145,35" ws401_closeup_Life_Hall_W_eave_from_W_above_${TAGM}_sub $F $D ""
[[ $ONLY == *c* ]] && srun "-50,30,50,130" "-34,100,142.2,-4,84,146,26" ws401_eye_Life_Hall_W_side_from_NW_walk_hi_${TAGM}_sub $F $D ""
true
