# ws366 insp366a (read-only): WS326 faces on the CCIS LiDAR roof north of the brick block (v > 22.5) by slope class,
# and what geometry lies under them (CCIS walls / other objects) in u -12..2, v 20..34.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=ro.data; mw=ro.matrix_world; R=mw.to_3x3()
nm=[m.name if m else '' for m in me.materials]; print('MATS',nm)
from collections import defaultdict
S=defaultdict(list)
for f in me.polygons:
    m=nm[f.material_index]
    if not m.startswith('WS326'): continue
    u,v,z=uvz(mw@f.center); nz=(R@f.normal).normalized().z
    cls='flat' if nz>=0.97 else ('slope' if nz>0.3 else 'steep')
    S[(m,cls,'N' if v>22.5 else 'S')].append((u,v,z))
for k,P in sorted(S.items()):
    print('F326 %-34s %-5s %s n %4d u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(k[0],k[1],k[2],len(P),min(p[0] for p in P),max(p[0] for p in P),min(p[1] for p in P),max(p[1] for p in P),min(p[2] for p in P),max(p[2] for p in P)))
deps=bpy.context.evaluated_depsgraph_get()
# ray cast whole scene from above
sc=bpy.context.scene
print('GRID top hit: letters = material initial; z')
for v in range(34,18,-1):
    row=[]
    for u in range(-13,4):
        p=O+U*u+V*v+Vector((0,0,175))
        hit,loc,n,i,ob,mx=sc.ray_cast(deps,p,Vector((0,0,-1)))
        if not hit: row.append('  -   '); continue
        try:
            ev=ob.evaluated_get(deps); mi=ev.data.polygons[i].material_index; mn=ev.material_slots[mi].material.name
        except Exception as e: mn='?'
        tag={'WS326_flat_roof_grey_membrane':'G','WS326_coping_light_grey_PH11':'C','WS363_CCIS_roof_tile_ring':'T','Roof_tile_or_membrane':'R'}.get(mn,mn[:1].lower())
        row.append('%s%5.1f'%(tag,loc.z))
    print('v%3d '%v+' '.join(row))
print('cols u',list(range(-13,4)))
# objects hit in the strip
seen=defaultdict(int)
for v in range(20,34):
    for u in range(-13,3):
        p=O+U*u+V*v+Vector((0,0,175))
        hit,loc,n,i,ob,mx=sc.ray_cast(deps,p,Vector((0,0,-1)))
        if hit:
            ev=ob.evaluated_get(deps); mi=ev.data.polygons[i].material_index; mn=ev.material_slots[mi].material.name if ev.material_slots else ''
            seen[(ob.name,mn)]+=1
for k,c in sorted(seen.items(),key=lambda t:-t[1]): print('HIT',c,k)
