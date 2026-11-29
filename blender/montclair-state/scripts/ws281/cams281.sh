# ws281 renders: Life Hall's low wing NE of CCOM's east bay (eye from the east lawn, high oblique from the south-east, close-up
# over the roof). Blender renders show the main model's CCOM, which the tiles replace with the scripted shell.
# usage: SRUN=<checkout>/blender/srun.sh F=<file> TAGM=<tag> D=wip|test bash scripts/ws281/cams281.sh
source "${SRUN:?path to blender/srun.sh}"
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-40} GATE=${GATE:-6000}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws234/subrend234.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws281a}; D=${D:-test}; P=${P:-ws281}; CH=${CH:-ws259/crop259.py}
rc=0
srun "0,85,-25,40" "56.20,11.04,136.30,37.26,13.58,141.40,45" ${P}_eye_LifeHall_low_wing_from_E_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "0,85,-25,40" "58.83,-20.47,162.00,36.29,13.82,141.00,40" ${P}_oblique_LifeHall_low_wing_from_SE_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "0,85,-25,40" "46.53,5.16,143.50,37.24,17.71,141.60,55" ${P}_close_LifeHall_low_roof_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
exit $rc
