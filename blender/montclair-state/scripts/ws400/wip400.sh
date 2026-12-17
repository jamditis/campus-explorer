# ws400 resume WIP renders (subrend212, terrain GN on), main ws400z
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE=BD_farfield GATE=4000 SUBR=scripts/ws212/subrend212.py PCT=${PCT:-75}
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws400z_main}; D=${D:-wip}
srun "-90,20,-110,10" "-85,-95,185,-24,-44,146,35" ws400_oblique_Morehead_from_SW_above_${TAGM}_sub $F $D ""
srun "-90,20,-110,10" "-50,-35,137.25,-34,-52,141.5,24" ws400_eye_Morehead_from_W_walk_${TAGM}_sub $F $D ""
srun "-90,20,-120,10" "-22,-88,134.6,-28,-55,142,24" ws400_eye_Morehead_from_S_${TAGM}_sub $F $D ""
srun "-80,20,-110,10" "-6,-80,151,-20,-62,145,35" ws400_closeup_Morehead_SE_hip_projection_eave_${TAGM}_sub $F $D ""
true
