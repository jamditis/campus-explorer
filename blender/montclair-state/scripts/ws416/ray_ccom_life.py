import bpy, mathutils

# Fast raycast using obj.ray_cast only on non-hidden meshes overlapping x=-25..65, y=-25..110, z>135
objs = []
for o in bpy.data.objects:
    if o.type != "MESH" or o.hide_render:
        continue
    bb = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
    if max(v.x for v in bb) < -26 or min(v.x for v in bb) > 65: continue
    if max(v.y for v in bb) < -26 or min(v.y for v in bb) > 112: continue
    if max(v.z for v in bb) < 135: continue
    if (max(v.x for v in bb) - min(v.x for v in bb)) > 300: continue
    objs.append((o, o.matrix_world, o.matrix_world.inverted()))

print(f"Testing {len(objs)} overlapping meshes...")

legend = {}
chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcdefghijklmnopqrstuvwxyz"
def code(name):
    if not name: return "."
    if "Life Hall roof" in name: return "L"
    if "School of Communication and Media roof" in name: return "C"
    if "CCOM_east" in name: return "E"
    if "WS281" in name: return "W"
    if "Life Hall" in name: return "l"
    if "School of Communication" in name or "CCOM" in name: return "c"
    if name not in legend:
        legend[name] = chars[len(legend) % len(chars)]
    return legend[name]

print("Grid (z>135): L=LifeRoof, C=CCOMRoof, E=CCOM_east, W=WS281, l=otherLife, c=otherCCOM, .=OPEN/TERRAIN")
hdr = "      " + "".join(f"{x:3d}" for x in range(-24, 64, 4))
print(hdr)
for y in range(108, -28, -4):
    row = f"y={y:3d}:"
    for x in range(-24, 64, 4):
        best_z = -1e9
        best_name = None
        for o, mw, mwi in objs:
            orig = mwi @ mathutils.Vector((x, y, 200.0))
            dire = (mwi.to_3x3() @ mathutils.Vector((0, 0, -1))).normalized()
            ok, loc, norm, idx = o.ray_cast(orig, dire)
            if ok:
                wz = (mw @ loc).z
                if wz > best_z and wz > 135:
                    best_z = wz
                    best_name = o.name
        row += f"  {code(best_name)}"
    print(row)

print("\nLegend:")
for k, v in sorted(legend.items(), key=lambda kv: kv[1]):
    print(f"  {v} = {k}")
