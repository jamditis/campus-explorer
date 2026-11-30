# ws285 renders: Student Center door 1 (south face, level 2), eye 12 m out and close-up 5 m out.
# usage: SRUN=<path to blender/srun.sh> F=<file> TAGM=<tag> D=wip|test bash scripts/ws285/cams285.sh
source "${SRUN:?path to blender/srun.sh}"
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-30} GATE=${GATE:-6000}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws234/subrend234.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws285a}; D=${D:-test}; P=${P:-ws285}; CH=${CH:-ws259/crop259.py}
rc=0
srun "-47,33,252,332" "-14.70,282.09,142.45,-7.25,291.96,142.00,40" ${P}_eye_studentcenter1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "-47,33,252,332" "-7.82,286.77,142.40,-6.66,293.34,141.90,50" ${P}_close_studentcenter1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
exit $rc
