# ws282 renders: Partridge Hall (School of Nursing/The Graduate School) doors 1 and 2, eye 12 m out and close-up 5 m out.
# usage: SRUN=<checkout>/blender/srun.sh F=<file> TAGM=<tag> D=wip|test bash scripts/ws282/cams282.sh
source "${SRUN:?path to blender/srun.sh}"
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-30} GATE=${GATE:-6000}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws234/subrend234.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws282a}; D=${D:-test}; P=${P:-ws282}; CH=${CH:-ws259/crop259.py}
rc=0
srun "-136,-56,225,305" "-108.08,268.88,141.85,-96.32,265.05,141.40,40" ${P}_eye_nursing1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "-136,-56,225,305" "-101.41,263.90,141.80,-94.82,264.95,141.30,50" ${P}_close_nursing1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "-109,-29,223,303" "-57.51,258.87,141.85,-69.27,262.70,141.40,40" ${P}_eye_nursing2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "-109,-29,223,303" "-64.18,263.85,141.80,-70.77,262.80,141.30,50" ${P}_close_nursing2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
exit $rc
