# ws407 renders (subrend212, terrain GN on); ONLY selects shots. Camera "cx,cy,cz,tx,ty,tz,lens" in world coords.
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws407a}; D=${D:-test}; ONLY=${ONLY:-1}
[[ $ONLY == *1* ]] && srun "-90,20,-110,10" "-85,-95,185,-24,-44,146,35" ws407_oblique_Morehead_from_SW_above_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "-70,0,-100,-40" "-52,-82,153,-40,-66,144,30" ws407_closeup_Morehead_SW_corner_from_SW_above_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && srun "-90,20,-120,10" "-22,-88,134.6,-28,-55,142,24" ws407_eye_Morehead_from_S_${TAGM}_sub $F $D ""
[[ $ONLY == *4* ]] && srun "-90,20,-110,10" "-50,-35,137.25,-34,-52,141.5,24" ws407_eye_Morehead_from_W_walk_${TAGM}_sub $F $D ""
[[ $ONLY == *5* ]] && srun "-30,50,70,140" "-4,124,163,19,96,146,35" ws407_closeup_Life_Hall_N_pavilion_from_NW_above_${TAGM}_sub $F $D ""
[[ $ONLY == *7* ]] && srun "-10,70,40,130" "44,62.2,170,21.8,94.5,147,35" ws407_closeup_Life_Hall_N_pavilion_from_SE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *8* ]] && srun "-30,60,70,150" "2,124,139.5,18,97,144.5,26" ws407_eye_Life_Hall_N_pavilion_from_NW_walk_${TAGM}_sub $F $D ""
true
[[ $ONLY == *9* ]] && srun "-20,40,60,120" "30,74,160,16,93,147,35" ws407_closeup_Life_Hall_N_pavilion_SW_valley_from_S_above_${TAGM}_sub $F $D ""
[[ $ONLY == *T* ]] && srun "-20,50,50,120" "13.7,83.0,185,13.7,83.5,147,35" ws407_top_Life_Hall_W_band_N_pavilion_${TAGM}_sub $F $D ""
true
