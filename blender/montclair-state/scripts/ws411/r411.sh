# ws410 renders (subrend212, terrain GN on); ONLY selects shots. Camera "cx,cy,cz,tx,ty,tz,lens" in world coords.
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export EXTRA="${EXTRA:-WS408_Dickson_wing_east_step_wall_UNVERIFIED}" HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws411a}; D=${D:-test}; ONLY=${ONLY:-1}
[[ $ONLY == *1* ]] && srun "10,130,60,170" "112,58,190,66,114,145,35" ws409_oblique_Memorial_Speech_from_SE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "-90,0,70,150" "-8,52,182,-40,106,146,35" ws409_oblique_Finley_from_S_above_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && srun "-230,-90,60,180" "-112,166,139,-140,130,144,26" ws409_eye_Dickson_from_NE_lawn_low_${TAGM}_sub $F $D ""
[[ $ONLY == *4* ]] && srun "-230,-90,60,180" "-110,168,140.1,-140,130,144.5,26" ws409_eye_Dickson_from_NE_lawn_${TAGM}_sub $F $D ""
[[ $ONLY == *5* ]] && srun "-200,-120,110,190" "-144,173,160,-159,157,150,35" ws409_closeup_Dickson_wing_NE_corner_from_NE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *6* ]] && srun "-200,130,30,200" "-30,-40,250,-40,110,145,28" ws409_oblique_overview_Dickson_Finley_Memorial_from_S_high_${TAGM}_sub $F $D ""
[[ $ONLY == *7* ]] && srun "-230,-90,60,180" "-146,72,140,-158,118,147,26" ws409_eye_Dickson_from_S_courtyard_${TAGM}_sub $F $D ""

[[ $ONLY == *8* ]] && srun "-90,0,70,150" "-30,92,170,-40,108,145.5,35" ws409_closeup_Finley_roof_from_S_above_${TAGM}_sub $F $D ""
[[ $ONLY == *9* ]] && srun "-90,0,70,150" "-70,80,140.0,-40,107,144,24" ws409_eye_Finley_from_SW_${TAGM}_sub $F $D ""
true
[[ $ONLY == *a* ]] && srun "40,100,130,170" "140,110,190,84,130,145,35" ws410_oblique_Speech_from_SE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *b* ]] && srun "40,100,130,170" "30,150,200,85,130,145,45" ws410_top_Speech_from_NW_high_${TAGM}_sub $F $D ""
[[ $ONLY == *c* ]] && srun "40,100,130,170" "86,176,141.5,86,132,145,26" ws410_eye_Speech_from_N_${TAGM}_sub $F $D ""
[[ $ONLY == *d* ]] && srun "-40,40,90,140" "-5,30,175,20,60,146,35" ws410_oblique_Life_Hall_W_pavilion_from_SW_above_${TAGM}_sub $F $D ""
[[ $ONLY == *e* ]] && srun "40,100,130,170" "86,92,140.5,86,130,144,26" ws410_eye_Speech_from_S_courtyard_${TAGM}_sub $F $D ""
[[ $ONLY == *f* ]] && srun "40,100,135,175" "118,150,142.0,86,132,144,26" ws410_eye_Speech_from_NE_${TAGM}_sub $F $D ""
[[ $ONLY == *g* ]] && srun "10,130,60,170" "112,58,190,66,114,145,35" ws410_oblique_Memorial_Speech_from_SE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *h* ]] && srun "-200,130,30,200" "-30,-40,250,-40,110,145,28" ws410_oblique_overview_Dickson_Finley_Memorial_from_S_high_${TAGM}_sub $F $D ""
[[ $ONLY == *i* ]] && srun "0,110,20,140" "78,52,137.2,52,70,143.5,26" ws410_eye_Life_Hall_E_side_from_SE_lawn_${TAGM}_sub $F $D ""
[[ $ONLY == *j* ]] && srun "-90,0,70,150" "-70,80,140.0,-40,107,144,24" ws410_eye_Finley_from_SW_${TAGM}_sub $F $D ""
[[ $ONLY == *k* ]] && srun "30,120,90,180" "50,170,141.0,80,135,144,26" ws410_eye_Speech_from_NW_${TAGM}_sub $F $D ""
[[ $ONLY == *A* ]] && srun "40,100,130,170" "56.8,144.4,160,80,134,144.5,35" ws411_closeup_Speech_W_step_wall_from_WNW_${TAGM}_sub $F $D ""
true
# ws411 WIP set (wide CULL so the ground around the building is in the subset)
[[ $ONLY == *O* ]] && srun "-20,170,40,220" "180,40,240,75,125,143,28" ws411_oblique_overview_Speech_Memorial_from_SE_high_${TAGM}_sub $F $D ""
[[ $ONLY == *W* ]] && srun "10,140,80,200" "45.1,146.5,139.5,80.9,133.4,143.5,26" ws411_eye_Speech_from_W_lawn_${TAGM}_sub $F $D ""
[[ $ONLY == *E* ]] && srun "60,170,60,200" "118.4,119.5,135.5,96,123.2,140,24" ws411_eye_Speech_from_E_${TAGM}_sub $F $D ""
true
