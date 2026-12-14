# ws398 Memorial Auditorium views (subrend212, terrain GN on). ONLY digits
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" GATE=${GATE:-4000} SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws397a}; D=${D:-test}; ONLY=${ONLY:-123}; P=ws398
CB=${CB:--10,140,30,175}
V1=${V1:-112,150,185,62,100,147,35}   # close oblique from NE above
V2=${V2:-36,152,140,58,105,146,26}    # eye from N walk
V3=${V3:-18,58,178,62,100,148,35}     # oblique from SW above
V4=${V4:-120,62,139,72,98,147,30}     # eye from SE
[[ $ONLY == *1* ]] && srun "$CB" "$V1" ${P}_closeup_Memorial_Aud_roofs_from_NE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "$CB" "$V2" ${P}_eye_Memorial_Aud_from_N_walk_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && srun "$CB" "$V3" ${P}_oblique_Memorial_Aud_from_SW_above_${TAGM}_sub $F $D ""
[[ $ONLY == *4* ]] && srun "$CB" "$V4" ${P}_eye_Memorial_Aud_from_SE_${TAGM}_sub $F $D ""
true
