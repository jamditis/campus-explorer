# ws398 Kasser Theater views (subrend212, terrain GN on)
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" GATE=${GATE:-4000} SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws398c}; D=${D:-test}; ONLY=${ONLY:-12}; P=ws398
CB=${CB:--290,-130,-120,40}
V1=${V1:--140,-110,205,-210,-35,145,35}   # oblique from SE above
V2=${V2:--285,40,205,-210,-35,145,35}     # oblique from NW above
[[ $ONLY == *1* ]] && srun "$CB" "$V1" ${P}_oblique_Kasser_from_SE_above_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "$CB" "$V2" ${P}_oblique_Kasser_from_NW_above_${TAGM}_sub $F $D ""
true
