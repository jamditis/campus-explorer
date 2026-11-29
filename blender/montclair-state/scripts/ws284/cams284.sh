# ws284 renders: CCIS door 2 and CELS doors 1 and 3, eye 12 m out and close-up 5 m out each.
# usage: SRUN=<path to blender/srun.sh> F=<file> TAGM=<tag> D=wip|test bash scripts/ws284/cams284.sh
source "${SRUN:?path to blender/srun.sh}"
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-30} GATE=${GATE:-6000}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws234/subrend234.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws284a}; D=${D:-test}; P=${P:-ws284}; CH=${CH:-ws259/crop259.py}
rc=0
srun "-10,70,202,282" "37.62,251.37,140.25,30.17,241.50,139.80,40" ${P}_eye_ccis2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "-10,70,202,282" "30.74,246.69,140.20,29.58,240.12,139.70,50" ${P}_close_ccis2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "37,117,149,229" "67.35,196.48,139.05,77.35,189.20,138.60,40" ${P}_eye_cels1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "37,117,149,229" "72.15,189.68,139.00,78.74,188.64,138.50,50" ${P}_close_cels1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "38,118,122,202" "70.99,152.33,139.05,78.27,162.33,138.60,40" ${P}_eye_cels3_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
srun "38,118,122,202" "77.79,157.13,139.00,78.83,163.72,138.50,50" ${P}_close_cels3_${TAGM}_main_sub $F $D "ws239/upd239.py $CH" || rc=1
exit $rc
