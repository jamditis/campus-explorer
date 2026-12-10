# ws349 shared helpers (exec'd by f349a/f349b): evaluated ground BVHs (modifiers flipped on only while sampling), paving BVHs.
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
_GN=['WS110_ground_patch_S_of_y-238','Terrain_LiDAR_DTM_1m','WS113_terrain_fan_fill','WS60_terrain_edge_apron']
_dg=bpy.context.evaluated_depsgraph_get()
def _bvh(o,ev):
    flips=[]
    if ev:
        for m in o.modifiers:
            if not m.show_viewport: m.show_viewport=True; flips.append(m)
        _dg.update(); me=o.evaluated_get(_dg).to_mesh()
    else: me=o.data
    mw=o.matrix_world
    t=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[p.vertices for p in me.polygons if abs(p.normal.z)>0.2])
    if ev:
        o.evaluated_get(_dg).to_mesh_clear()
        for m in flips: m.show_viewport=False
    return t
_ob=lambda p: next(o for o in bpy.data.objects if o.name.startswith(p))
_G=[_bvh(o,True) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(tuple(_GN))]
_dg.update()
def _top(T,x,y):
    h=T.ray_cast(Vector((x,y,300)),Vector((0,0,-1)))[0]; return h.z if h else None
def gz(x,y):
    z=[z for z in (_top(t,x,y) for t in _G) if z is not None]; return max(z) if z else None
def _ss(a,b,t):
    t=min(1,max(0,(t-a)/(b-a))); return t*t*(3-2*t)
def _newobj(name,verts,faces,mat,like):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts],[],faces); me.validate(); me.update()
    o=bpy.data.objects.new(name,me)
    for c in like.users_collection: c.objects.link(o)
    me.materials.append(bpy.data.materials[mat])
    uv=me.uv_layers.new(name='UVMap')
    for l in me.loops: uv.data[l.index].uv=(me.vertices[l.vertex_index].co.x,me.vertices[l.vertex_index].co.y)
    for p in me.polygons: p.use_smooth=False
    return o
def _skirt(o,depth=0.15):
    # skirt every boundary edge straight down by depth (same material), outward winding
    bm=bmesh.new(); bm.from_mesh(o.data); bm.edges.ensure_lookup_table()
    be=[e for e in bm.edges if e.is_boundary]; n=0
    for e in be:
        f=e.link_faces[0]; v1,v2=e.verts
        # keep winding consistent with the face loop direction
        for l in f.loops:
            if l.edge==e: a,b=l.vert,l.link_loop_next.vert; break
        a2=bm.verts.new(a.co-Vector((0,0,depth))); b2=bm.verts.new(b.co-Vector((0,0,depth)))
        bm.faces.new((b,a,a2,b2)); n+=1
    bm.normal_update(); bm.to_mesh(o.data); bm.free(); o.data.update(); return n
