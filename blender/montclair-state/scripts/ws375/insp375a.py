# ws375 probe: which old CCIS faces poke through the WS374 roof, sit hidden inside the new block, or stick out east of the new east wall
import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def roofz(u,v):
    # WS374 roof top surface (east slope / north hip), None outside
    zs=[]
    if 12.6<=u<=18.3 and 23.0<=v<=57.2: zs.append(157.0-(u-12.6)*2.4/5.7)
    if 6.7<=u<=18.3 and 52.0<=v<=57.2: zs.append(157.0-(v-52.0)*2.4/5.2)
    return min(zs) if zs else None
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if ('CCIS' in n or 'Computing' in n) and not n.startswith('WS374')]
for o in b.objects:
    if o.type!='MESH': continue
    mw=o.matrix_world; me=o.data; poke=[]; hid=[]; out=[]
    for p in me.polygons:
        vs=[uvz(mw@me.vertices[i].co) for i in p.vertices]
        us=[x[0] for x in vs]; vv=[x[1] for x in vs]; zs=[x[2] for x in vs]
        cu=sum(us)/len(us); cv=sum(vv)/len(vv); cz=sum(zs)/len(zs)
        if max(vv)<21 : continue
        rz=roofz(cu,cv)
        if rz is not None and max(zs)>rz-0.2+0.0 and cu>12.0: poke.append((p.index,cu,cv,min(zs),max(zs),rz))
        if 3.2<cu<16.95 and 23.5<cv<56.25 and 141.0<=cz<=156.7 and (rz is None or max(zs)<rz-0.2): hid.append(p.index)
        if cu>17.3 and 21<cv<58 and cz>140: out.append((p.index,cu,cv,min(zs),max(zs)))
    if poke or hid or out:
        print('OBJ',o.name,'faces',len(me.polygons),'poke',len(poke),'hidden',len(hid),'eastout',len(out))
        for r in poke[:25]: print('  POKE f%d u%.2f v%.2f z%.2f..%.2f roof%.2f'%r)
        for r in out[:12]: print('  OUT f%d u%.2f v%.2f z%.2f..%.2f'%r)
