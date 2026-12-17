# ws411 f411c (CHAIN, after f411b): Speech Building north channel. The 1-1.5 m strip of low roof (z 143.09) between the high
# block's north step wall (v 164.25) and the outer north parapet carries the eave-tile material (Eave_tile_top_soffit_under),
# so from above and from the SE it reads as a long terracotta stripe sunk in a slot. A tile eave at the bottom of a 3 m slot is
# not a believable roof; the rest of the low roof is membrane. Fix: those flat faces take Roof_tile_or_membrane like the
# low roof around them. No vertex moves.
import bpy, math
from mathutils import Vector
o=bpy.data.objects['Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)']; me=o.data; mw=o.matrix_world; R=mw.to_3x3()
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
names=[m.name for m in me.materials]; M0=names.index('Roof_tile_or_membrane'); M1=names.index('Eave_tile_top_soffit_under')
n=0; ext=[]
for p in me.polygons:
    if p.material_index!=M1: continue
    c=mw@p.center; nz=(R@p.normal).normalized().z; u,v=c.dot(U),c.dot(V)
    if nz>0.9 and c.z<143.5 and 164.2<v<166.5 and 15.5<u<40.4:
        p.material_index=M0; n+=1; ext.append((u,v))
print('F411C north channel faces to membrane',n,'u %.2f..%.2f v %.2f..%.2f'%(min(e[0] for e in ext),max(e[0] for e in ext),min(e[1] for e in ext),max(e[1] for e in ext)) if ext else '',flush=True)
assert n>0
o['mx_note_ws411c']='ws411: north channel floor (z 143.09 between the step wall and the north parapet) changed from eave tile to membrane (finish UNVERIFIED; matches the rest of the low roof)'
