# ws439 (sbx-cebase): the CELS west door infill from ws438 read as a tan strip 0.21 m behind the wall between two
# windows, with black slots under the window sills on both sides (the old door opening ran down to the ground and
# about 1 m to each side). The infill becomes the wall's own stucco, flush with the wall plane: one panel between the
# windows from the ground to the wall above, and a strip under the sills across the old opening. Mapped by ray grid
# on ws438b: wall plane 0.215 m in front of the old pane; holes under the sills from about 1.0 m left to 0.6 m right
# of its centre, 137.3 to 137.75 m.
import bpy, bmesh
from mathutils import Vector
def _f439c():
    tag = 'F439C'
    o = bpy.data.objects.get('CELS_entry_W_pane_UNVERIFIED')
    st = bpy.data.materials.get('North_wall_CELS_stucco_UNVERIFIED')
    if o is None or st is None or len(o.data.polygons) != 1:
        raise SystemExit(tag + ' missing pane or CELS stucco, or the pane is not one face')
    mw = o.matrix_world; inv = mw.inverted()
    p = o.data.polygons[0]
    c = mw @ p.center; n = (mw.to_3x3() @ p.normal); n.z = 0; n.normalize()
    t = Vector((n.y, -n.x, 0))
    base = c + n * 0.212; base.z = 0
    if o.data.users > 1:
        o.data = o.data.copy()
    o.data.materials.clear(); o.data.materials.append(st)
    bm = bmesh.new()
    def quad(u0, u1, z0, z1):
        vs = [bm.verts.new(inv @ (base + t * u + Vector((0, 0, z)))) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
        f = bm.faces.new(vs); f.material_index = 0
        if (mw.to_3x3() @ f.normal).dot(n) < 0:
            f.normal_flip()
    quad(-0.45, 0.45, 137.0, 139.9)      # between the windows, up to the wall above
    quad(-1.3, -0.45, 137.0, 137.76)     # under the left sill
    quad(0.45, 1.0, 137.0, 137.76)       # under the right sill
    bm.to_mesh(o.data); bm.free(); o.data.update()
    print(tag, 'CELS west door infill flush, stucco, faces', len(o.data.polygons))
_f439c()
