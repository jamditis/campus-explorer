import bpy
from mathutils import Vector

deps = bpy.context.evaluated_depsgraph_get()
scene = bpy.context.scene

# W camera exact parameters from subrend212.py: let's check camera sensor/aspect!
cam_pos = Vector((45.1, 146.5, 139.5))
target = Vector((80.9, 133.4, 143.5))
fwd = (target - cam_pos).normalized()
right = fwd.cross(Vector((0, 0, 1))).normalized()
up = right.cross(fwd).normalized()
hw = 18.0 / 26.0; hh = 10.125 / 26.0

# Trace multi-hit along rays at u=0.45 (right edge of Speech Building) and u=0.65 (over dark green pit)
for u in [0.40, 0.55, 0.70]:
    print(f"=== W CAM RAY TRACE AT u={u} ===")
    for vi in range(-40, -90, -4):
        v = vi / 100.0
        d = (fwd + right * (u * hw) + up * (v * hh)).normalized()
        ok, loc, norm, idx, obj, mat = scene.ray_cast(deps, cam_pos, d)
        if ok:
            # Also trace straight down from loc
            okd, locd, _, _, objd, _ = scene.ray_cast(deps, loc + Vector((0, 0, -0.08)), Vector((0, 0, -1)))
            under = f"down->{objd.name}@z={locd.z:.2f}(dz={loc.z-locd.z:.2f})" if okd else "down->NONE"
            print(f"  v={v:+.2f}: {obj.name}@({loc.x:.1f},{loc.y:.1f},{loc.z:.2f}) dist={(loc-cam_pos).length:.1f} {under}")
