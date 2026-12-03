# ws302 f302b (#342): clear the internal cross-walls of the Kasser roof (LiDAR) shell that block the mezzanine-to-stage view.
# Scope: Wall_stucco_mission faces coplanar with the two #342 hits (rear auditorium wall face 185, stage wall face 141),
# starting at the shell base (z 133.93). For each, the roof is sampled 0.6 m to both sides every ~1 m; a face with roof on
# both sides at every sample is cut horizontally at the lowest of those roof heights (−5 cm) and the part below is removed.
# Below the lower roof on both sides is inside the shell, so nothing opens to the outside; the part above the lower roof
# (e.g. the fly tower's east face over the auditorium roof) stays. A face with open sky on either side (perimeter) is skipped.
# MODE=light: empty file + the object, report only. MODE=apply: run on main and save ws302b.
import bpy, bmesh, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MODE=os.environ.get('MODE','light'); DIR='/workspace/nj-scenes/montclair-state/'
ON='Alexander Kasser Theater roof (LiDAR)'
if MODE=='light':
    with bpy.data.libraries.load(DIR+'montclair_state.blend') as (a,b): b.objects=[ON]
    bpy.context.scene.collection.objects.link(b.objects[0])
o=bpy.data.objects[ON]; me=o.data; mw=o.matrix_world; R3=mw.to_3x3()
mats=[s.material.name if s.material else '' for s in o.material_slots]; WALL=mats.index('Wall_stucco_mission')
A=Vector((-195.277,-31.444,138.110)); B=Vector((-220.998,-25.067,134.000))
def bvh():
    vs=[mw@v.co for v in me.vertices]; return vs,BVHTree.FromPolygons(vs,[tuple(p.vertices) for p in me.polygons])
def hits(bv):
    d=(B-A).normalized(); L=(B-A).length; p=A.copy(); t=0; out=[]
    while True:
        h=bv.ray_cast(p+d*1e-4,d,L-t)
        if not h[0]: return out
        t+=(h[0]-p).length; p=h[0]; out.append((h[2],[round(c,2) for c in h[0]]))
vs,bv=bvh(); print('F302B before: ray hits',hits(bv))
def roof(q):
    h=bv.ray_cast(q,Vector((0,0,1))); return h[0].z if h[0] else None
import math
def ext(bv):
    cen=Vector((-209.0,-27.0,0)); miss=[]
    for ang in range(0,360,10):
        for z in (135.0,138.0,141.0,144.0,148.0):
            p=Vector((cen.x+60*math.cos(math.radians(ang)),cen.y+60*math.sin(math.radians(ang)),z)); d=(Vector((cen.x,cen.y,z))-p).normalized()
            if not bv.ray_cast(p,d,59.0)[0]: miss.append((ang,z))
    return miss
print('F302B exterior misses before',len(ext(bv)))
plan=[]
for fi in (185,141):
    f=me.polygons[fi]; n=(R3@f.normal).normalized(); dd=n.dot(mw@f.center)
    for g in me.polygons:
        gn=(R3@g.normal).normalized()
        if g.material_index!=WALL or abs(gn.dot(n))<0.999 or abs(n.dot(mw@g.center)-dd)>0.05: continue
        ws=[vs[i] for i in g.vertices]; zmin=min(w.z for w in ws)
        if abs(zmin-133.93)>0.05: continue
        e=max(ws,key=lambda w:w.y); s=min(ws,key=lambda w:w.y); L=(e.xy-s.xy).length; k=max(2,int(L)+1); lo=1e9; ok=True
        for i in range(k):
            t=(i+0.5)/k; q=Vector((s.x+(e.x-s.x)*t,s.y+(e.y-s.y)*t,zmin+0.3)); off=Vector((gn.x,gn.y,0))*0.6
            r1,r2=roof(q+off),roof(q-off)
            if r1 is None or r2 is None: ok=False; break
            lo=min(lo,r1,r2)
        plan.append((g.index,round(zmin,2),round(max(w.z for w in ws),2),ok,round(lo-0.05,2) if ok else None))
print('F302B plan (face, zmin, zmax, interior both sides, cut z)',plan)
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); mwi=mw.inverted()
KEEP={161,163,185,141,171,178}  # the coincident rear-wall and stage-wall faces on the #342 sightline (y -46.3..-9.1); other cross-walls untouched
targets=[(bm.faces[i],zc) for i,_,zx,ok,zc in plan if i in KEEP and ok and zc and zc>133.98]
removed=0; area=0.0
for f,zc in targets:
    if not f.is_valid: continue
    co=mwi@Vector((0,0,zc)); no=(mwi.to_3x3().transposed().inverted()@Vector((0,0,1))).normalized()
    geom=[f]+list(f.edges)+list(f.verts); fn=(R3@f.normal).normalized(); dd=fn.dot(mw@f.calc_center_median())
    res=bmesh.ops.bisect_plane(bm,geom=geom,plane_co=co,plane_no=no,dist=1e-4)
    cand=[g for g in res['geom'] if isinstance(g,bmesh.types.BMFace)]
    if not cand: cand=[f]
    low=[g for g in cand if g.is_valid and g.material_index==WALL and max((mw@v.co).z for v in g.verts)<=zc+1e-3]
    for g in low: area+=g.calc_area()
    removed+=len(low); bmesh.ops.delete(bm,geom=low,context='FACES_ONLY')
print('F302B faces cut',len(targets),'lower parts removed',removed,'area m2',round(area,1))
bm.to_mesh(me); bm.free(); me.update()
vs,bv=bvh(); print('F302B after: ray hits',hits(bv))
m=ext(bv); print('F302B exterior misses after',len(m),m)
if MODE=='apply':
    bpy.ops.wm.save_as_mainfile(filepath=DIR+'montclair_state_ws302b.blend',compress=True,copy=True); print('F302B SAVED')
