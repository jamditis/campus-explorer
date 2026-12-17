# ws407 f407c (CHAIN for run407.sh): Life Hall north pavilion, flashing where the south and east tile faces rise out of the main flat
# roof (ws405 rising lines, inset W=(ZT-Z0)/K from the pavilion square). Real tile-to-membrane joints carry a metal flashing strip; here a
# bent strip 0.12 m onto the flat roof and 0.18 m (plan) up the tile, ~1.5 cm proud, added to the roof mesh in a new grey metal slot.
# Placed only where a ray finds the flat roof (z ~ ZT) on the outside and the tile face on the inside. Strip sizes and colour UNVERIFIED.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
K=0.7048446434468482; Z0=145.37396240234375; ZT=147.7416229248047; W=(ZT-Z0)/K
U=Vector((0.9777832367586061,-0.20961856290382183,0)); V=Vector((0.20961856290382183,0.9777832367586061,0))
def w(u,v): return U*u+V*v
NW=w(-7.92,106.88); NE=w(11.21,106.02); SW=w(-8.4,88.35); SE=NE+SW-NW
C=[SW,SE,NE,NW]; E=[]
for k in range(4):
    a=C[k]; b=C[(k+1)%4]; t=(b-a).normalized(); n=Vector((-t.y,t.x,0)); E.append((a,n))
def inset(d):
    out=[]
    for k in range(4):
        a1,n1=E[k-1]; a2,n2=E[k]
        A=n1.x*n2.y-n1.y*n2.x; c1=n1.dot(a1)+d; c2=n2.dot(a2)+d
        out.append(Vector(((c1*n2.y-c2*n1.y)/A,(n1.x*c2-n2.x*c1)/A,0)))
    return out
IW=inset(W)
ob=bpy.data.objects['Life Hall roof (LiDAR)']; me=ob.data; assert me.users==1 and ob.matrix_world.is_identity
dg=bpy.context.evaluated_depsgraph_get()
bm0=bmesh.new(); bm0.from_mesh(me); tree=BVHTree.FromBMesh(bm0); bm0.free()
def hitz(p):
    r=tree.ray_cast(Vector((p.x,p.y,170.0)),Vector((0,0,-1)))
    return r[0].z if r[0] is not None else None
mat=bpy.data.materials.get('LH407_flashing_galv_UNVERIFIED') or bpy.data.materials.new('LH407_flashing_galv_UNVERIFIED')
mat.use_nodes=True; bs=mat.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value=(0.50,0.51,0.52,1); bs.inputs['Metallic'].default_value=0.5; bs.inputs['Roughness'].default_value=0.45
me.materials.append(mat); mi=len(me.materials)-1
bm=bmesh.new(); bm.from_mesh(me)
segs=[(0,IW[0],IW[1]),(1,IW[1],IW[2])]   # south line SW->SE, east line SE->NE (edge k inward normal E[k][1])
nq=0
for k,a,b in segs:
    n=E[k][1]; o=-n; L=(b-a).length; t=(b-a)/L; steps=int(L/0.2)
    prev=None
    for i in range(steps+1):
        P=a+t*(L*i/steps)
        zo=hitz(P+o*0.3); zi=hitz(P+n*0.3)
        ok= zo is not None and abs(zo-ZT)<0.04 and zi is not None and abs(zi-(ZT+K*0.3))<0.08
        if ok:
            row=[bm.verts.new((P+o*0.12).to_3d()+Vector((0,0,ZT+0.012))),bm.verts.new(P.to_3d()+Vector((0,0,ZT+0.016))),bm.verts.new((P+n*0.18).to_3d()+Vector((0,0,ZT+K*0.18+0.016)))]
            if prev:
                for j in range(2):
                    f=bm.faces.new((prev[j],row[j],row[j+1],prev[j+1])); f.material_index=mi; f.smooth=False; nq+=1
            prev=row
        else: prev=None
    print('F407C line',k,'len %.2f'%L,flush=True)
bmesh.ops.recalc_face_normals(bm,faces=[f for f in bm.faces if f.material_index==mi])
for f in bm.faces:
    if f.material_index==mi and f.normal.z<0: f.normal_flip()
bm.to_mesh(me); bm.free(); me.update()
print('F407C flashing quads',nq,'slot',mi,flush=True)
ob['mx_note_ws407c']='ws407: metal flashing strip along the N pavilion S/E faces where they leave the flat roof (UNVERIFIED size)'
print('F407C done',flush=True)
