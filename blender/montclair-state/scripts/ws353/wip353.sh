# ws353 WIPs (renders/wip) of main ws352b: same four views as ws352 (wip325 views 1-3 + SE close-up of the CCIS E bay base)
F=${F:-montclair_state.blend} TAGM=${TAGM:-ws352b} P=ws353 D=${D:-wip} EP=$PWD/scripts/ws352/extra352.json ONLY=${ONLY:-1234} GATE=${GATE:-4000} \
 CLOSE=CCIS_E_bay_tan_base_raised_sills_PH09_from_SE CB4=-5,60,160,230 V4=27.22,186.98,140.0,25.28,194.35,139.6,30 bash scripts/ws325/wip325.sh
