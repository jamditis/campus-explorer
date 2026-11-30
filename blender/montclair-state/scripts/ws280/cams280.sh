# ws280 renders: Balance Kitchen door 1 (eye 12 m out, close-up 5 m out) and a view inside past the removed zone walls.
# usage: SRUN=<checkout>/blender/srun.sh F=<file> TAGM=<tag> D=wip|test bash scripts/ws280/cams280.sh
source "${SRUN:?path to blender/srun.sh}"
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-30} GATE=${GATE:-6000}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws234/subrend234.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws280a}; D=${D:-test}; P=${P:-ws280}; CH=${CH:-ws259/crop259.py}
rc=0
srun "-148,-68,-276,-196" "-118.97,-229.83,127.05,-108.05,-235.64,126.60,40" ${P}_eye_balancekitchen1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "-148,-68,-276,-196" "-113.26,-235.89,127.00,-106.59,-236.00,126.50,50" ${P}_close_balancekitchen1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "-148,-68,-276,-196" "-105.62,-236.24,127.00,-90.00,-252.00,126.80,70" ${P}_inside_balancekitchen_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
exit $rc
