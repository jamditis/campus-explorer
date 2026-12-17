# ws409 renders (subrend212, terrain GN on); ONLY selects shots. Camera "cx,cy,cz,tx,ty,tz,lens" in world coords.
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export EXTRA="${EXTRA:-WS408_Dickson_wing_east_step_wall_UNVERIFIED}" HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws409a}; D=${D:-test}; ONLY=${ONLY:-1}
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
