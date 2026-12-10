# ws351 f351b: CCIS east face tan block base band beside the Schmitt-CCIS link (Joe's photo 09: the CCIS ground floor
# right of the link sits on the same tan ashlar base as the link piers; sunlit median sRGB (213,198,163)).
# Skin 4 cm proud of the stucco skin on: E face u=14.43 (v 6.95..9.45), S return v=9.45 (u 14.43..17.17), E face u=17.17
# (v 9.45..VMAX) -- only the first segment is built (see below). Top 139.40 (just under the lowest ground-floor window frame 139.41, ray probe insp351d); bottom 0.3 m
# under the lowest ground sampled. VMAX = last v before a window/door frame reaches below 139.45. Extent/height UNVERIFIED.
import bpy, bmesh, os
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
TOP=139.30; T=0.04
# lowest window/door frame per v along the u=17.17 face
low={}
for o in bpy.data.objects:
    if o.type!='MESH' or not (o.name.startswith(('QF_CCIS','QE_CCIS')) or 'CCIS' in o.name and ('win' in o.name.lower() or 'door' in o.name.lower())): continue
    if 'stucco_skin' in o.name: continue
    mw=o.matrix_world
    for p in o.data.polygons:
        for i in p.vertices:
            w=mw@o.data.vertices[i].co; u,v=uvof(w)
            if 16.8<u<17.6 and 9.0<v<45 and w.z<139.45:
                k=round(v,1); low[k]=min(low[k],w.z) if k in low else w.z
vfr=sorted(low); VMAX=min([v for v in vfr if v>9.6],default=30.0)-0.3
print('F351B low frames',[(v,round(low[v],2)) for v in vfr][:12],'VMAX',round(VMAX,2))
flips=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.modifiers: continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if min(b.x for b in bb)<35 and max(b.x for b in bb)>15 and min(b.y for b in bb)<215 and max(b.y for b in bb)>185:
        for m in o.modifiers:
            if not m.show_viewport: m.show_viewport=True; flips.append(m)
dg.update(); print('F351B flipped',len(flips))
def ground(u,v):
    ok,loc,n,i,ob,_=sc.ray_cast(dg,P(u,v,150),Vector((0,0,-1)))
    return (loc.z,ob.name) if ok else (None,None)
gs=[]
for (u,v) in [(14.9,7.0),(14.9,7.5),(14.9,8.25),(14.9,9.0),(14.9,9.4)]:
    z,nm=ground(u,v); gs.append(z); print('F351B g',u,v,round(z,2) if z else None,nm)
print('F351B ground', [round(z,2) for z in gs if z], 'min', round(min(z for z in gs if z),2), 'max', round(max(z for z in gs if z),2))
for m in flips: m.show_viewport=False
dg.update()
BOT=min(z for z in gs if z)-0.3
if os.environ.get('DRY'): raise SystemExit('F351B DRY')
bm=bmesh.new()
def slab(a,b,out):
    # wall-face segment a->b (u,v), outward unit 'out' (Vector), T proud
    pa=P(a[0],a[1],0); pb=P(b[0],b[1],0)
    vs=[]
    for p in (pa,pb,pb+out*T,pa+out*T):
        vs.append(bm.verts.new((p.x,p.y,BOT))); 
    for p in (pa,pb,pb+out*T,pa+out*T):
        vs.append(bm.verts.new((p.x,p.y,TOP)))
    f=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
    for q in f: bm.faces.new([vs[i] for i in q])
# outer face of the CCIS stucco skin (ws351b test: the first try at u=14.43 sat ~0.13 m behind it, hidden)
us=[]
for vv in (7.2,8.2,9.2):
    for zz in (138.7,139.0):
        ok,loc,n,i,ob,_=sc.ray_cast(dg,P(16.5,vv,zz),-U)
        if ok: d=Vector((loc.x,loc.y,0))-O; us.append(round(d.dot(U),3)); print('F351B skin',vv,zz,ob.name[:40],round(d.dot(U),3))
US=max(us)
slab((US,6.95),(US,9.45),U)
# S return and the u=17.17 face NOT built: the model's ground-floor frames there reach 138.7-139.2 (glazing near
# grade), which a base band would cut across; photo 09 suggests a base there too but the openings would need redrawing.
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
me=bpy.data.meshes.new('WS351_CCIS_E_face_tan_block_base_PH09_UNVERIFIED'); bm.to_mesh(me); bm.free()
me.materials.append(bpy.data.materials['QF_CCIS_plinth_tan_ashlar_photo'])
ob=bpy.data.objects.new(me.name,me)
col=bpy.data.objects['WS328_link_E_bay4_tan_block_base_PH09_UNVERIFIED'].users_collection[0]; col.objects.link(ob)
print('F351B built',ob.name,'BOT',round(BOT,2),'TOP',TOP,'VMAX',round(VMAX,2),'faces',len(me.polygons),'col',col.name)
