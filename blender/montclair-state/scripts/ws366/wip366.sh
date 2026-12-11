# ws366 WIPs (copy of wip365; + view 5 = high oblique from the W, check only) (renders/wip), wip325 harness (subrend305 = subrend212 + extras, terrain modifiers ON):
# 1 high oblique CCIS E bay from the plaza E; 2 eye from the photo-09 spot (SE); 3 eye from the NE lawn; 4 close-up of the arched heads
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-4000}
Y316="$(for i in 0 1 2 3 4 5 6; do echo -n "WS316_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
Y317="$(for i in 0 1 2 3 4 5; do echo -n "WS317_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
export KEEPJ=$PWD/scripts/ws323/keep323.json KEEPMOD="${Y316}${Y317}Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws366}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=ws366; CH=ws259/crop259.py
EP=$PWD/scripts/ws366/extra366.json
CB=${CB:--20,70,165,240}; CB4=${CB4:--5,60,165,240}
V1=${V1:-70,180,165,27,198,147,28}
V2=${V2:-58,185,141,27,199,147.5,26}
V3=${V3:-59.6,211.2,140.6,26.8,198.1,148,28}
V4=${V4:--12,203,170,9,216,154.5,30}  # ws366: W close-up of the slope north of the brick block meeting the deck (ws365 view 4 was 45.5,222,170,22.5,222.5,154.5,32)
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_oblique_CCIS_E_bay_from_E_plaza_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_eye_CCIS_E_bay_photo09_spot_from_SE_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB" "$V3" ${P}_eye_CCIS_E_bay_from_NE_lawn_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "$CB4" "$V4" ${P}_closeup_CCIS_W_slope_tile_to_deck_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"

V5=${V5:--35,195,178,14,212,151,28}
[[ $ONLY == *5* ]] && EXTRAJ=$EP srun "$CB" "$V5" ${P}_oblique_CCIS_W_slope_from_W_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
