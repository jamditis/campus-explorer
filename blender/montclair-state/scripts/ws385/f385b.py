# ws385 f385b: CCIS high block west eave fascia. In test 0648 (ws385a) the west eave edge reads as the salmon tile edge, while the
# north and east eaves (WS375, WS383) and the 2018 photos have a dark red fascia board. Change: a dark red board (2.5 cm thick) along
# the west eave edge, v 34.5..56.9, outer face 2 cm outside the tile edge found in f385a (edge u -4.80 at v 34.5 to -4.72 at v 56.5,
# re-found here by down-rays), from 10 cm below the tile underside to 1 cm above the tile top at the edge; added to the WS385 object.
# UNVERIFIED: board height copied from the east eave look; no photo of the west eave.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
ob=bpy.data.objects['WS385_CCIS_high_block_W_eave_soffit_brackets_UNVERIFIED']
def ray(st,d,maxd=8.0,skip=('Context_skirt','BD_farfield','WS385')):
    for _ in range(8):
        hit,loc,n,i,o,m=sc.ray_cast(dg,st,d,distance=maxd)
        if not hit: return None
        if o.hide_render or o.name.startswith(skip): st=loc+d*0.005; continue
        me=o.data; mi=me.polygons[i].material_index if i<len(me.polygons) else -1
        return loc,o.name,(me.materials[mi].name if mi>=0 and me.materials and me.materials[mi] else 'None')
rows=[]
for k in range(0,90):
    v=round(34.5+0.25*k,2)
    if v>56.9: break
    vv=min(v,56.5)
    e0=-4.80+(vv-34.5)*(0.08/22.0)
    # edge: walk outward from e0+0.06 with down-rays until the tile top stops
    e=None; u=e0+0.06
    while u>e0-0.10:
        r=ray(W(u,vv,160.0),-Z)
        if r and r[1].startswith('QF_CCIS_windows') and 153.9<r[0].z<154.4: e=(u,r[0].z)
        else: break
        u=round(u-0.01,3)
    if e is None: print('F385B v %.2f no tile edge near %.2f'%(v,e0),flush=True); continue
    ue,zt=e; zu=zt-0.13
    rows.append((v,ue,zt))
for i,(v,ue,zt) in enumerate(rows[:3]+rows[-3:]): print('F385B row v %.2f edge u %.2f top %.3f'%(v,ue,zt),flush=True)
print('F385B rows',len(rows),'edge u %.2f..%.2f'%(min(r[1] for r in rows),max(r[1] for r in rows)),'top %.3f..%.3f'%(min(r[2] for r in rows),max(r[2] for r in rows)),flush=True)
# smooth edge u and top with a straight-line fit (one straight board)
n=len(rows); mv=sum(r[0] for r in rows)/n
def fit(j):
    my=sum(r[j] for r in rows)/n; b=sum((r[0]-mv)*(r[j]-my) for r in rows)/sum((r[0]-mv)**2 for r in rows); return lambda v:my+b*(v-mv)
fu=fit(1); fz=fit(2)
print('F385B fit edge u %.3f..%.3f top %.3f..%.3f'%(fu(34.5),fu(56.9),fz(34.5),fz(56.9)),flush=True)
me=ob.data; bm=bmesh.new(); bm.from_mesh(me)
v0,v1=34.5,56.9
def box(v):
    uo=fu(v)-0.02; ui=uo+0.025; zt=fz(v)+0.01; zb=fz(v)-0.13-0.10
    return [bm.verts.new(W(u,v,z)) for (u,z) in ((uo,zb),(ui,zb),(ui,zt),(uo,zt))]
A=box(v0); B=box(v1)
bm.faces.new(A[::-1]); bm.faces.new(B)
for i in range(4): bm.faces.new([A[i],A[(i+1)%4],B[(i+1)%4],B[i]])
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[-6:]); bm.to_mesh(me); bm.free(); me.update()
print('F385B fascia board added, faces now',len(me.polygons),flush=True)
