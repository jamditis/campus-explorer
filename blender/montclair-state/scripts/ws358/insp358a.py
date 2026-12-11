# ws358 insp358a: what sits near the CCIS E bay wall top / eave (u 16.0..18.7, v 8..20.6, z 153.9..155.3), raw, per object: vert count + u/z ranges in bands
import bpy, collections
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for o in bpy.data.objects:
    if o.type!='MESH': continue
    mw=o.matrix_world; bb=[mw@Vector(c) for c in o.bound_box]
    if max(b.z for b in bb)<153.9 or min(b.z for b in bb)>155.3: continue
    cx=sum(b.x for b in bb)/8; cy=sum(b.y for b in bb)/8
    if abs(cx-15)>150 or abs(cy-200)>150: continue
    pts=[uvz(mw@v.co) for v in o.data.vertices]
    pts=[p for p in pts if 16.0<p[0]<18.7 and 8<p[1]<20.6 and 153.9<p[2]<155.3]
    if not pts: continue
    print('O',o.name,'n',len(pts),'u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(min(p[0] for p in pts),max(p[0] for p in pts),min(p[1] for p in pts),max(p[1] for p in pts),min(p[2] for p in pts),max(p[2] for p in pts)),'mods',len(o.modifiers),'parent',o.parent.name if o.parent else '-')
    for ub in (16.0,16.5,17.0,17.25,17.5,18.0,18.5):
        q=[p for p in pts if ub<=p[0]<ub+(0.25 if ub in (17.0,17.25) else 0.5)]
        if q: print('   u%.2f n%d z %.2f..%.2f'%(ub,len(q),min(p[2] for p in q),max(p[2] for p in q)))
