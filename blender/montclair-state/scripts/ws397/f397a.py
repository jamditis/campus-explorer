# ws397 f397a: Codex P2 on PR 454. The WS323 CCIS SW corner wall patch (u 0-0.23) was left as a thin fin at v 8.26-8.30 reaching z 154.67,
# above the new south eave (153.15) and apron. It covered the old roof drape wedge, which ws396 removed; the link roof now runs to the rebuilt
# south wall at v 8.30, so nothing is left for the patch to cover. All its faces are removed (object kept, empty mesh).
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return round(d.dot(U),2),round(d.dot(V),2),round(p.z,2)
ws=bpy.data.objects['WS323_CCIS_SW_corner_wall_patch_above_link_UNVERIFIED']; mw=ws.matrix_world
P=[uvz(mw@v.co) for v in ws.data.vertices]
print('F397 WS323 before faces',len(ws.data.polygons),'verts',len(P),'u',min(p[0] for p in P) if P else None,max(p[0] for p in P) if P else None,'v',min(p[1] for p in P) if P else None,max(p[1] for p in P) if P else None,'z',min(p[2] for p in P) if P else None,max(p[2] for p in P) if P else None,flush=True)
assert len(ws.data.polygons)<=40
bm=bmesh.new(); bm.from_mesh(ws.data)
bmesh.ops.delete(bm,geom=list(bm.verts),context='VERTS')
bm.to_mesh(ws.data); bm.free(); ws.data.update()
print('F397 WS323 after faces',len(ws.data.polygons),flush=True)
