cd /workspace/nj-scenes/montclair-state
export HIDE="BD_farfield" KEEPJ=$PWD/scripts/ws346/keep346.json KEEPMOD="Roads_OSM Footpaths_OSM Context_skirt_3DEP_ortho_4km WS60_terrain_edge_apron_LiDAR_to_skirt"
FILE=$PWD/${F:-montclair_state.blend} EXTRAJ=${EP:-$PWD/scripts/ws349/extra349.json} CULL="${CB:--250,-180,-272,-226}" CAM="$CAM" CHAIN="ws239/upd239.py ws259/crop259.py" CROPM=5 WD_MIN=1500 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python scripts/ws350/subprobe350.py 2>&1 | grep -E "RAY|SUB205|rror|Trace|WATCH"
