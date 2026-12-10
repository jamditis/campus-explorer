import bpy
from mathutils import Vector
o=bpy.data.objects['WS339_Cole_court_low_plants_rows_UNVERIFIED']; me=o.data; SI=[m.name for m in me.materials].index('WS347_Court_dry_stem_grey_UNVERIFIED')
cs=[p.center for p in me.polygons if p.material_index==SI]; cl=[]
for c in cs:
    for g in cl:
        if (g[0].xy-c.xy).length<0.4: g.append(c); break
    else: cl.append([c])
for g in cl: print('STEMS',len(g),[round(x,2) for x in sum(g,Vector())/len(g)],flush=True)
