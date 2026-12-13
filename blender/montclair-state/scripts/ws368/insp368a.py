# ws368 insp368a (read-only): what stands at the CCIS north end (bay frame u -10..20, v 25..60): objects, z ranges, materials; WS365 deck outline in uv
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uv(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
for ob in bpy.data.objects:
    if ob.type!='MESH' or ob.hide_render: continue
    mw=ob.matrix_world; bb=[mw@Vector(c) for c in ob.bound_box]
    xs=[b.x for b in bb]; ys=[b.y for b in bb]
    if max(xs)<10 or min(xs)>50 or max(ys)<215 or min(ys)>255: continue
    if (max(xs)-min(xs))>300: continue
    me=ob.data; n=0; zs=[]; us=[]; vs=[]
    for vt in me.vertices:
        p=mw@vt.co; u,v=uv(p)
        if -10<=u<=20 and 25<=v<=60: n+=1; zs.append(p.z); us.append(u); vs.append(v)
    if n: print('OB %-70s n %6d u %.1f..%.1f v %.1f..%.1f z %.1f..%.1f mats %s'%(ob.name[:70],n,min(us),max(us),min(vs),max(vs),min(zs),max(zs),[m.name[:30] for m in me.materials if m][:6]))
d=bpy.data.objects['WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED']; mw=d.matrix_world
print('DECK top verts uv', sorted({(round(uv(mw@v.co)[0],1),round(uv(mw@v.co)[1],1)) for v in d.data.vertices if abs((mw@v.co).z-156.96)<0.01})[:400])
