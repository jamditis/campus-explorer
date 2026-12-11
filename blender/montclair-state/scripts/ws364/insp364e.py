# ws364 insp364e: QE drape cover facade of the CCIS north wing: name, top z and s-extent; roof z behind it; top-floor window heads
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
N=(U*0.9188+V*0.3947).normalized(); S=(U*-0.3947+V*0.9188).normalized(); base=P(13.9,25.6,0)
def sd(p): q=Vector((p.x,p.y,0))-base; return q.dot(S),q.dot(N)
for o in bpy.data.objects:
    if o.name.startswith('QE_CCIS_drape_cove') or o.name.startswith('QF_qe_cover_wall') or o.name.startswith('QH_CCIS_NE_junctio'):
        mw=o.matrix_world; pts=[mw@v.co for v in o.data.vertices]
        near=[p for p in pts if abs(sd(p)[1]-(1.42+0.0081*sd(p)[0]))<0.15]
        print('OBJ',o.name,len(pts),'mods',[m.type for m in o.modifiers],'mats',[m.name for m in o.data.materials if m])
        if near:
            ss=[sd(p)[0] for p in near]; print('  facade verts',len(near),'s %.2f..%.2f'%(min(ss),max(ss)),'z %.2f..%.2f'%(min(p.z for p in near),max(p.z for p in near)))
            for sb in range(-6,50,4):
                zz=[p.z for p in near if sb<=sd(p)[0]<sb+4]
                if zz: print('   s %d..%d ztop %.2f'%(sb,sb+4,max(zz)))
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']
bm=bmesh.new(); bm.from_mesh(ro.data); bm.transform(ro.matrix_world); T=BVHTree.FromBMesh(bm)
for s in range(-4,48,4):
    row=[]
    for off in (-0.6,-1.0,-1.2,-1.6,-2.0):
        d=1.42+0.0081*s+off; h=T.ray_cast(base+S*s+N*d+Vector((0,0,170)),Vector((0,0,-1)))
        row.append('%.1f:%s'%(off,'%.2f'%h[0].z if h[0] else '-'))
    print('ROOF s',s,' '.join(row))
for o in bpy.data.objects:
    if 'window' in o.name.lower() and 'CCIS' in o.name:
        mw=o.matrix_world; pts=[mw@v.co for v in o.data.vertices]; near=[p for p in pts if -3<sd(p)[0]<40 and abs(sd(p)[1]-1.5)<0.6]
        if near: print('WIN',o.name[:60],'z top %.2f'%max(p.z for p in near),len(near))
