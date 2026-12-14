# ws398 Morehead Hall views (subrend212, terrain GN on)
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" GATE=${GATE:-4000} SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws398c}; D=${D:-test}; ONLY=${ONLY:-12}; P=ws398
CB=${CB:--80,30,-100,10}
V1=${V1:--70,-100,185,-24,-44,146,35}   # oblique from SW above
V2=${V2:-25,-95,180,-24,-44,146,35}     # oblique from SE above
V3=${V3:--24,-44,230,-24,-43.9,146,30}  # top down
[[ $ONLY == *1* ]] && srun "$CB" "$V1" ${P}_oblique_Morehead_from_SW_above_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "$CB" "$V2" ${P}_oblique_Morehead_from_SE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *3* ]] && srun "$CB" "$V3" ${P}_top_Morehead_${TAGM}_sub $F $D ""
true
