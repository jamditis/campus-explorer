# ws367 insp367a (read-only): brick block (WS325 tan brick) wall-top outline and CCIS LiDAR roof faces over the block (u -9..3, v 8..23)
import bpy
from mathutils import Vector
from collections import defaultdict
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return round(d.dot(U),2),round(d.dot(V),2),round(p.z,2)
for ob in bpy.data.objects:
    if ob.type!='MESH': continue
    me=ob.data; mw=ob.matrix_world; nm=[m.name if m else '' for m in me.materials]
    if not any('WS325' in n or 'brick' in n.lower() for n in nm): continue
    tops=set()
    for f in me.polygons:
        if f.material_index>=len(nm) or 'WS325' not in nm[f.material_index]: continue
        P=[uvz(mw@me.vertices[i].co) for i in f.vertices]
        zt=max(p[2] for p in P)
        for p in P:
            if p[2]>zt-0.01: tops.add(p)
    if tops: print('BRICK',ob.name,len(tops),'zmax',max(p[2] for p in tops)); [print('  T',p) for p in sorted(tops,key=lambda p:(p[1],p[0])) if p[2]>150]
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=ro.data; mw=ro.matrix_world; R=mw.to_3x3()
nm=[m.name if m else '' for m in me.materials]
print('ROOF faces with centre u -9..3 v 8..23.5')
for f in me.polygons:
    u,v,z=uvz(mw@f.center)
    if -9<=u<=3 and 8<=v<=23.5:
        print('RF %5d %-28s c(%.2f,%.2f,%.2f) nz %.2f verts %s'%(f.index,nm[f.material_index][:28],u,v,z,(R@f.normal).normalized().z,[uvz(mw@me.vertices[i].co) for i in f.vertices]))
sc=bpy.context.scene; deps=bpy.context.evaluated_depsgraph_get()
print('GRID 0.5 m top hits')
for v10 in range(235,75,-10):
    v=v10/10; row=[]
    for u2 in range(-18,8):
        u=u2/2; p=O+U*u+V*v+Vector((0,0,175))
        hit,loc,n,i,ob,mx=sc.ray_cast(deps,p,Vector((0,0,-1)))
        if not hit: row.append('  -  '); continue
        try:
            ev=ob.evaluated_get(deps); mn=ev.material_slots[ev.data.polygons[i].material_index].material.name
        except Exception: mn='?'
        tag={'WS326_flat_roof_grey_membrane':'G','WS326_coping_light_grey_PH11':'C','WS363_CCIS_roof_tile_ring':'T','Roof_tile_or_membrane':'R','WS365_CCIS_deck_membrane_light_ORTHO':'D'}.get(mn,mn[:1].lower())
        row.append('%s%4.1f'%(tag,loc.z-100))
    print('v%5.1f '%v+' '.join(row))
print('cols u',[u2/2 for u2 in range(-18,8)])
