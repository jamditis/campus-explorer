#!/bin/bash
# export.sh "tiles" : this area's tiles and the cut of the far ground into this clone's models/main
H=~/hlo-workers/hlo-ceroads; cd $H/campus-explorer; export WORKSPACE=$H/ws
nice -n 10 env SCENE=sw SW_AREAS=interchange ONLY="$1" tools/web-export/workspace.sh env PATH=/workspace/opt/py/bin:$PATH bash tools/web-export/build_web.sh /workspace/nj-scenes/montclair-state/vn.blend > $H/work/export.log 2>&1; echo export $?
grep -E 'FAILED|rror|^supersede|^far|label' $H/work/export.log | cut -c1-220 | tail -20; git status --short | head -20
