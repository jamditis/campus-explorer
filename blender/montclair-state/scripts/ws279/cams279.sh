# ws279 renders: each door of doors279.json from outside (eye, 12 m out, 3 m to the left) and a close-up (5 m out), subrend234 + crop259; CULL = xmin,xmax,ymin,ymax.
# usage: F=<file> TAGM=<tag> D=wip|test IDS="feliciano1 feliciano3" bash scripts/ws279/cams279.sh
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-30} GATE=${GATE:-6000}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws234/subrend234.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws279a}; D=${D:-test}; P=${P:-ws279}; CH=${CH:-ws259/crop259.py}
[[ " $IDS " == *" balancekitchen1 "* ]] && srun "-148,-68,-276,-196" "-118.97,-229.83,127.05,-108.05,-235.64,126.60,40" ${P}_eye_balancekitchen1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" balancekitchen1 "* ]] && srun "-148,-68,-276,-196" "-113.26,-235.89,127.00,-106.59,-236.00,126.50,50" ${P}_close_balancekitchen1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" ccis1 "* ]] && srun "-31,49,160,240" "1.60,189.91,140.25,9.05,199.78,139.80,40" ${P}_eye_ccis1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" ccis1 "* ]] && srun "-31,49,160,240" "8.48,194.59,140.20,9.64,201.16,139.70,50" ${P}_close_ccis1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" ccis2 "* ]] && srun "-10,70,202,282" "37.62,251.37,140.25,30.17,241.50,139.80,40" ${P}_eye_ccis2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" ccis2 "* ]] && srun "-10,70,202,282" "30.74,246.69,140.20,29.58,240.12,139.70,50" ${P}_close_ccis2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" cels1 "* ]] && srun "37,117,149,229" "67.35,196.48,139.05,77.35,189.20,138.60,40" ${P}_eye_cels1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" cels1 "* ]] && srun "37,117,149,229" "72.15,189.68,139.00,78.74,188.64,138.50,50" ${P}_close_cels1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" cels2 "* ]] && srun "66,146,111,191" "98.67,141.06,139.05,106.12,150.93,138.60,40" ${P}_eye_cels2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" cels2 "* ]] && srun "66,146,111,191" "105.55,145.74,139.00,106.71,152.31,138.50,50" ${P}_close_cels2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" cels3 "* ]] && srun "38,118,122,202" "70.99,152.33,139.05,78.27,162.33,138.60,40" ${P}_eye_cels3_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" cels3 "* ]] && srun "38,118,122,202" "77.79,157.13,139.00,78.83,163.72,138.50,50" ${P}_close_cels3_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" feliciano1 "* ]] && srun "-233,-153,154,234" "-181.39,189.92,140.45,-193.22,193.54,140.00,40" ${P}_eye_feliciano1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" feliciano1 "* ]] && srun "-233,-153,154,234" "-188.15,194.78,140.40,-194.72,193.62,139.90,50" ${P}_close_feliciano1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" feliciano2 "* ]] && srun "-256,-176,127,207" "-219.34,155.42,135.65,-215.72,167.25,135.20,40" ${P}_eye_feliciano2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" feliciano2 "* ]] && srun "-256,-176,127,207" "-214.48,162.18,135.60,-215.64,168.75,135.10,50" ${P}_close_feliciano2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" feliciano3 "* ]] && srun "-260,-180,179,259" "-216.32,230.42,135.65,-219.94,218.59,135.20,40" ${P}_eye_feliciano3_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" feliciano3 "* ]] && srun "-260,-180,179,259" "-221.18,223.66,135.60,-220.02,217.09,135.10,50" ${P}_close_feliciano3_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" nursing1 "* ]] && srun "-136,-56,227,307" "-107.97,270.52,141.85,-96.21,266.69,141.40,40" ${P}_eye_nursing1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" nursing1 "* ]] && srun "-136,-56,227,307" "-101.30,265.54,141.80,-94.71,266.59,141.30,50" ${P}_close_nursing1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" nursing2 "* ]] && srun "-109,-29,224,304" "-57.40,260.46,141.85,-69.16,264.29,141.40,40" ${P}_eye_nursing2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" nursing2 "* ]] && srun "-109,-29,224,304" "-64.07,265.44,141.80,-70.66,264.39,141.30,50" ${P}_close_nursing2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" studentcenter1 "* ]] && srun "-46,34,251,331" "-13.37,281.52,142.45,-5.92,291.39,142.00,40" ${P}_eye_studentcenter1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" studentcenter1 "* ]] && srun "-46,34,251,331" "-6.49,286.20,142.40,-5.33,292.77,141.90,50" ${P}_close_studentcenter1_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" studentcenter2 "* ]] && srun "-48,32,294,374" "1.95,326.66,142.45,-7.92,334.11,142.00,40" ${P}_eye_studentcenter2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ " $IDS " == *" studentcenter2 "* ]] && srun "-48,32,294,374" "-2.73,333.54,142.40,-9.30,334.70,141.90,50" ${P}_close_studentcenter2_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
