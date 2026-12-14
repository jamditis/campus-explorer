# ws398 campus overviews (subrend212, terrain GN on). ONLY=12
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" GATE=${GATE:-4000} SUBR=scripts/ws212/subrend212.py PCT=${PCT:-100}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws397a}; D=${D:-test}; ONLY=${ONLY:-12}; P=ws398
O1=${O1:-130,-70,330,-30,140,140,30}     # high oblique from SSE over the core
O2=${O2:--330,-150,320,-150,40,140,30}   # high oblique from SW over Cole/Kasser/Panzer side
[[ $ONLY == *1* ]] && srun "${C1:--200,130,-20,330}" "$O1" ${P}_overview_core_from_SSE_high_${TAGM}_sub $F $D ""
[[ $ONLY == *2* ]] && srun "${C2:--300,-20,-260,140}" "$O2" ${P}_overview_W_from_SW_high_${TAGM}_sub $F $D ""
# ws398 closer obliques (ONLY=34)
O3=${O3:-160,10,225,50,100,150,32}     # Memorial Aud / Speech / Life Hall from SE high
O4=${O4:--40,-40,215,25,60,148,35}      # Life Hall / SCM from SW high
[[ $ONLY == *3* ]] && srun "${C3:--10,150,20,175}" "$O3" ${P}_oblique_Memorial_Speech_Life_from_SE_high_${TAGM}_sub $F $D ""
[[ $ONLY == *4* ]] && srun "${C4:--60,90,-30,110}" "$O4" ${P}_oblique_Life_SCM_from_SW_high_${TAGM}_sub $F $D ""
true
