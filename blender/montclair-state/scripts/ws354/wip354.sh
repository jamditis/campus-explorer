# ws354 WIPs (renders/wip). views: 1 high oblique CCIS E face from the plaza NE; 2 eye from E plaza at the bay N end (toward photo 09's right side);
# 3 eye from the W walk (photo-10 spot) at the link; 4 close-up CCIS E face ground floor N of v 23.6
F=${F:-montclair_state.blend} TAGM=${TAGM:-ws354} P=ws354 D=${D:-wip} EP=$PWD/scripts/ws352/extra352.json ONLY=${ONLY:-1234} GATE=${GATE:-4000} \
 CLOSE=${CLOSE:-CCIS_E_face_ground_floor_N_of_bay_base} CB=${CB:--20,70,165,240} CB4=${CB4:--5,60,165,240} \
 V1=${V1:-70,180,160,36,208,141,28} V2=${V2:-58,185,141,34,208,140,22} V3=${V3:--14,203,140.3,14,190,141.6,26} V4=${V4:-37.9,196.5,140.0,34.45,215.4,139.4,30} \
 bash scripts/ws325/wip325.sh
