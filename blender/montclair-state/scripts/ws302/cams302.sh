# ws302 renders (#347 RHD drive apron skirt paint). Pattern of ws301/cams301.sh: terrain GN on (subrend212 + KEEPMOD), crop259.
# View 2 is the #347 reproduction camera: viewer [-291.09, g+1.65, 38.69] -> [-277.54, g+1.65, 42.18] = model (x, -z).
source scripts/ws263/srun263.sh
export HIDE="${HIDE:-BD_farfield}" CROPM=${CROPM:-40} GATE=${GATE:-4300}
export KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt" SUBR=scripts/ws212/subrend212.py
export EXTRA=""
F=${F:-montclair_state.blend}; TAGM=${TAGM:-ws302a}; D=${D:-wip}; ONLY=${ONLY:-1234}; P=${P:-ws302}; CH=${CH:-ws259/crop259.py}
EP=$PWD/scripts/ws262/extra262p.json
[[ $ONLY == *1* ]] && EXTRAJ=$EP srun "-320,-230,-90,-10" "-312.0,-58.0,146.0,-272.0,-45.0,124.0,30" ${P}_oblique_RHD_drive_apron_from_WSW_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *2* ]] && EXTRAJ=$EP srun "-320,-230,-90,-10" "-291.09,-38.69,${Z2:-126.0},-277.54,-42.18,${Z2T:-125.4},30" ${P}_eye_RHD_drive_apron_W_side_347cam_from_W_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *3* ]] && EXTRAJ=$EP srun "-320,-230,-90,-10" "-257.5,-51.0,126.4,-272.0,-45.0,124.6,30" ${P}_eye_RHD_SE_walk_toward_apron_from_E_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *4* ]] && EXTRAJ=$EP srun "-300,-250,-70,-25" "-281.0,-49.5,125.4,-275.0,-43.5,124.0,30" ${P}_closeup_RHD_apron_W_skirt_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
# #342 Kasser shell cut (f302b): exterior oblique from NE (fly tower E face above the auditorium roof must stay closed) and the
# #342 mezzanine-to-stage camera inside the roof shell.
[[ $ONLY == *5* ]] && EXTRAJ=$EP srun "-255,-160,-80,15" "-168.0,12.0,176.0,-210.0,-28.0,140.0,30" ${P}_oblique_Kasser_roof_shell_from_NE_high_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
[[ $ONLY == *6* ]] && EXTRAJ=$EP srun "-255,-160,-80,15" "-195.277,-31.444,138.11,-220.998,-25.067,134.0,${FL6:-24}" ${P}_eye_Kasser_mezzanine_to_stage_342cam_inside_shell_${TAGM}_main_sub $F $D "ws239/upd239.py $CH"
true
