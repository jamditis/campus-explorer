# ws398 Dickson Hall views (subrend212, terrain GN on)
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" GATE=${GATE:-4000} SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws398c}; D=${D:-test}; ONLY=${ONLY:-123}; P=ws398
CB=${CB:--230,-90,60,180}
V1=${V1:--98,62,192,-158,120,146,35}   # oblique from SE above
V2=${V2:--218,182,192,-158,120,146,35}  # oblique from NW above
V3=${V3:--146,72,140,-158,118,147,26}   # eye from S
[[ $ONLY == *1* ]] && srun "$CB" "$V1" ${P}_oblique_Dickson_from_SE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "$CB" "$V2" ${P}_oblique_Dickson_from_NW_above_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && srun "$CB" "$V3" ${P}_eye_Dickson_from_S_${TAGM}_sub $F $D ""
true
