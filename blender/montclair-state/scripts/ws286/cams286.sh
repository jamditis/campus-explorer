# ws286 renders: CCIS door 1 and CELS door 2 (and Student Center door 2, before only: the notch it lies in), eye 12 m out and
# close-up 5 m out each. usage: SRUN=<path to blender/srun.sh> F=<file> TAGM=<tag> D=wip|test IDS="ccis1 cels2" bash scripts/ws286/cams286.sh
source "${SRUN:?path to blender/srun.sh}"
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-30} GATE=${GATE:-6000}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws234/subrend234.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws286a}; D=${D:-test}; P=${P:-ws286}; CH=${CH:-ws259/crop259.py}
rc=0
[[ " $IDS " == *" ccis1 "* ]] && { srun "-32,48,158,238" "-1.37,205.92,140.25,8.45,198.40,139.80,40" ${P}_eye_ccis1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1; }
[[ " $IDS " == *" ccis1 "* ]] && { srun "-32,48,158,238" "3.27,199.01,140.20,9.83,197.80,139.70,50" ${P}_close_ccis1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1; }
[[ " $IDS " == *" cels2 "* ]] && { srun "66,146,111,191" "98.67,141.06,139.05,106.12,150.93,138.60,40" ${P}_eye_cels2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1; }
[[ " $IDS " == *" cels2 "* ]] && { srun "66,146,111,191" "105.55,145.74,139.00,106.71,152.31,138.50,50" ${P}_close_cels2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1; }
[[ " $IDS " == *" studentcenter2 "* ]] && { srun "-48,32,294,374" "1.95,326.66,142.45,-7.92,334.11,142.00,40" ${P}_eye_studentcenter2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1; }
[[ " $IDS " == *" studentcenter2 "* ]] && { srun "-48,32,294,374" "-2.73,333.54,142.40,-9.30,334.70,141.90,50" ${P}_close_studentcenter2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1; }
exit $rc
