# ws348 f348b: dark slot under the S edge of WS129b_Chapin_S_drive_N_planting_strip_mulch (stands 8-10 cm over the WS128 drive N
# curb top with an open edge; probe348b at x -226..-225.5, y -240.3). Skirt every boundary edge of the mulch strip 0.15 m down
# (same mulch material), like the WS129 lot skirt. No vertex moved.
import bpy, bmesh
from mathutils import Vector
_o=next(o for o in bpy.data.objects if o.name.startswith('WS129b_Chapin_S_drive_N_planting_strip_mulch'))
_bm=bmesh.new(); _bm.from_mesh(_o.data); _bm.edges.ensure_lookup_table()
_be=[e for e in _bm.edges if e.is_boundary]; _new={}
def _dn(v):
    if v not in _new: _new[v]=_bm.verts.new(v.co-Vector((0,0,0.15)))
    return _new[v]
_n=0
for e in _be:
    a,b=e.verts; f=e.link_faces[0]
    # keep the winding opposite to the face's use of the edge so the skirt faces outward
    la=[l for l in f.loops if l.vert is a][0]
    if la.link_loop_next.vert is b: q=(b,a,_dn(a),_dn(b))
    else: q=(a,b,_dn(b),_dn(a))
    nf=_bm.faces.new(q); nf.material_index=f.material_index; nf.smooth=f.smooth; _n+=1
_bm.to_mesh(_o.data); _bm.free(); _o.data.update()
print('F348B mulch strip skirt faces',_n,'of',len(_be),'boundary edges; verts',len(_o.data.vertices),flush=True)
