# ws364 insp364c: what the CCIS LiDAR roof object puts along the east eave north of the bay (v > 21.6): materials, z, nz per v bin
import bpy, collections
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
o=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=o.data; mw=o.matrix_world; R3=mw.to_3x3()
S=collections.defaultdict(list)
for f in me.polygons:
    c=mw@f.center; u,v,z=uvz(c); n=(R3@f.normal).normalized()
    nu=n.dot(U); nv=n.dot(V)
    zs=[(mw@me.vertices[i].co).z for i in f.vertices]
    S[me.materials[f.material_index].name].append((v,u,z,n.z,nu,nv,min(zs),max(zs),f.area))
for k,L in S.items():
    print('MAT',k,len(L),'z %.2f-%.2f'%(min(x[6] for x in L),max(x[7] for x in L)))
for k in ('Wall_stucco_mission','Eave_fascia_dark_wood','Eave_tile_top_soffit_under','WS326_coping_light_grey_PH11'):
    L=[x for x in S.get(k,[])]
    print('==',k)
    for x in sorted(L)[:400:4]: print('  v %.1f u %.1f z %.2f-%.2f nz %.2f nu %.2f nv %.2f area %.2f'%(x[0],x[1],x[6],x[7],x[3],x[4],x[5],x[8]))
# walls under: building object top z near the east eave
for ob in bpy.data.objects:
    if 'Computing' in ob.name and ob.type=='MESH': print('OBJ',ob.name,len(ob.data.polygons),'zmax %.2f'%max((ob.matrix_world@vv.co).z for vv in ob.data.vertices))
