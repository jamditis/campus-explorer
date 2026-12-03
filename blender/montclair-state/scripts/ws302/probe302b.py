# ws302 probe B (#347): object names near the RHD apron; yellow faces on WS215 SE sidewalk; ground under the apron skirts.
import bpy, os
from mathutils import Vector
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(MAIN) as (a,b): names=list(a.objects)
c=[n for n in names if 'WS215' in n or 'RHD' in n or n.startswith('KX') or n.startswith('KY') or 'WS68' in n]
print('P302B cand',c)
