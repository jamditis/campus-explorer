# ws373 WIPs (copy of wip372; view 4 = ws371 close-up of the brick block NW corner) (copy of wip371; view 4 = close-up of the brick block S-end coping junction from the SW) (copy of wip368; view 4 = close-up of the deck west edge from the W/NW, high; views 5/6 = ws367/ws368 eye cameras) (renders/wip), wip325 harness (subrend305 = subrend212 + extras, terrain modifiers ON):
# 1 high oblique CCIS E bay from the plaza E; 2 eye from the photo-09 spot (SE); 3 eye from the NE lawn; 4 close-up of the arched heads
cd /workspace/nj-scenes/montclair-state
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-5} GATE=${GATE:-4000}
Y316="$(for i in 0 1 2 3 4 5 6; do echo -n "WS316_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
Y317="$(for i in 0 1 2 3 4 5; do echo -n "WS317_SC_Annex_S_hedge_yew_0${i}_Shrub_Yew_PH07_UNVERIFIED "; done)"
export KEEPJ=$PWD/scripts/ws323/keep323.json KEEPMOD="${Y316}${Y317}Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws305/subrend305.py
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws373}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=ws373; CH=ws259/crop259.py
EP=${EP:-$PWD/scripts/ws371/extra371.json}
CB=${CB:--20,70,165,240}; CB4=${CB4:--20,80,165,310}
V1=${V1:-70,180,165,27,198,147,28}
V2=${V2:-58,185,141,27,199,147.5,26}
V3=${V3:-59.6,211.2,140.6,26.8,198.1,148,28}
V4=${V4:--10.18,206.31,158.0,6.54,214.38,154.2,50}  # ws373: close-up of the brick block NW corner from the SW (ws371 camera)
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "$CB" "$V1" ${P}_oblique_CCIS_E_bay_from_E_plaza_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "$CB" "$V2" ${P}_eye_CCIS_E_bay_photo09_spot_from_SE_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "$CB" "$V3" ${P}_eye_CCIS_E_bay_from_NE_lawn_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "${CB4X:--30,70,165,240}" "$V4" ${P}_closeup_CCIS_brick_block_NW_corner_from_SW_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"

V5=${V5:--25.7,195.6,140.4,7.8,205.1,149.5,30}  # ws371: west eye-level camera from the SW lawn (u -30, v -8), photo-11 direction; first try u -30,v 8 was blocked by a tree (test 1653)
[[ $ONLY == *5* ]] && EXTRAJ=$EP srun "${CB5:--30,70,165,240}" "$V5" ${P}_eye_CCIS_W_brick_block_from_W_lawn_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
V6=${V6:-39.4,301.5,140.4,25.0,233.0,152.0,40}  # ws371: north eye-level camera from the lawn N of CCIS (u -12, v 115; first try u 5, v 85 was too close to see the roof, wip 1848)
[[ $ONLY == *6* ]] && EXTRAJ=$EP srun "${CB6:--20,80,165,310}" "$V6" ${P}_eye_CCIS_N_end_from_N_lawn_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
