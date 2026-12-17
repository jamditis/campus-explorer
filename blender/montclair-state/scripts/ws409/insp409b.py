# ws409 inspect b (no save): Finley and Speech roof drapes, z histogram and the stepped zigzag
import bpy, os, collections
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
for nm in ['Finley Hall roof (LiDAR)','Speech Building roof (LiDAR)','Finley Hall walls','Speech Building walls']:
    o=bpy.data.objects.get(nm)
    if not o: print('I409B missing',nm); continue
    me=o.data; mw=o.matrix_world
    P=[mw@v.co for v in me.vertices]
    h=collections.Counter(round(p.z,1) for p in P)
    print('I409B',nm,'nv',len(P),'nf',len(me.polygons),'mods',[m.name for m in o.modifiers],'mats',[m.name for m in me.materials if m],'users',me.users,flush=True)
    print('I409B  x %.1f..%.1f y %.1f..%.1f'%(min(p.x for p in P),max(p.x for p in P),min(p.y for p in P),max(p.y for p in P)),flush=True)
    print('I409B  z',sorted(h.items())[:40],flush=True)
    if 'roof' in nm:
        # normals of faces: count steep faces (step risers)
        st=[p for p in me.polygons if abs(p.normal.z)<0.3]; fl=[p for p in me.polygons if abs(p.normal.z)>=0.3]
        print('I409B  steep',len(st),'flat',len(fl),'steep area %.1f'%sum(p.area for p in st),flush=True)
        zs=collections.Counter(round((mw@p.center).z,1) for p in fl)
        print('I409B  flat face center z',sorted(zs.items())[:40],flush=True)
