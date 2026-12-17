# ws408 renders (subrend212, terrain GN on); ONLY selects shots. Camera "cx,cy,cz,tx,ty,tz,lens" in world coords.
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export EXTRA="${EXTRA:-WS408_Dickson_wing_east_step_wall_UNVERIFIED}" HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws408a}; D=${D:-test}; ONLY=${ONLY:-1}
CB="-230,-90,60,180"
[[ $ONLY == *1* ]] && srun "$CB" "-98,62,192,-158,120,146,35" ws408_oblique_Dickson_from_SE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "$CB" "-218,182,192,-158,120,146,35" ws408_oblique_Dickson_from_NW_above_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && srun "$CB" "-146,72,140,-158,118,147,26" ws408_eye_Dickson_from_S_${TAGM}_sub $F $D ""
[[ $ONLY == *4* ]] && srun "-200,60,-120,180" "-138,96,162,-161,121,149,30" ws408_closeup_Dickson_wing_step_from_SE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *5* ]] && srun "$CB" "-112,166,139,-140,130,144,26" ws408_eye_Dickson_from_NE_lawn_${TAGM}_sub $F $D ""
[[ $ONLY == *T* ]] && srun "-200,60,-120,180" "-161,118,215,-161,118.5,147,35" ws408_top_Dickson_wing_step_${TAGM}_sub $F $D ""
true
