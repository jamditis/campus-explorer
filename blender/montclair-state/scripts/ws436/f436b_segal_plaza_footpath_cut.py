# sbx-cesouth S14 (merge208 CHAIN): an OSM footpath ribbon ('Footpaths_OSM') crossed the Segal plaza inside the
# freestanding arc as a pale streak near the second arch, on top of the modelled plaza deck. Its faces inside the arc
# (within the wall's inner face and between the arc's two ends, seen from the arc's centre) are removed; the
# walk-joint and tone-chip overlays are built from it and follow. No paving change. Fewer faces, no new material.
import bpy


def _s14():
    import bmesh, math
    import numpy as np
    tag = 'FSOUTH14'
    arc = next((o for o in bpy.data.objects if o.name.startswith('Plaza long arched wall ARC_ws88')), None)
    fp = bpy.data.objects.get('Footpaths_OSM')
    if arc is None or fp is None or fp.type != 'MESH':
        raise SystemExit(tag + ' missing arc wall or Footpaths_OSM mesh')
    pts = np.array([(arc.matrix_world @ v.co).xy for v in arc.data.vertices])
    sol = np.linalg.lstsq(np.c_[2 * pts, np.ones(len(pts))], (pts ** 2).sum(1), rcond=None)[0]
    cx, cy = float(sol[0]), float(sol[1])
    rad = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)
    rin = float(np.percentile(rad, 5)) + 0.18          # just under the wall's inner face
    ang = np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx)
    a0 = math.atan2(np.sin(ang).mean(), np.cos(ang).mean())
    rel = (ang - a0 + np.pi) % (2 * np.pi) - np.pi
    rmin, rmax = float(rel.min()), float(rel.max())

    def inside(w):
        r = (math.atan2(w.y - cy, w.x - cx) - a0 + math.pi) % (2 * math.pi) - math.pi
        return math.hypot(w.x - cx, w.y - cy) < rin and rmin < r < rmax

    if fp.data.users > 1:
        fp.data = fp.data.copy()
    bm = bmesh.new(); bm.from_mesh(fp.data); mw = fp.matrix_world
    kill = [face for face in bm.faces if inside(mw @ face.calc_center_median())]
    n0 = len(bm.faces)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(fp.data); bm.free(); fp.data.update()
    print(tag, 'arc centre', round(cx, 2), round(cy, 2), 'inner radius', round(rin, 2),
          'Footpaths_OSM faces removed', len(kill), 'of', n0, flush=True)


_s14()
