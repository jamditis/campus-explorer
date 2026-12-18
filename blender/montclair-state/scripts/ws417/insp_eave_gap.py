import bpy
import numpy as np

U_ax = np.array([0.918198, -0.396123])
V_ax = np.array([0.396123,  0.918198])

for name in ["Schmitt Hall barrel tile eave course", "Schmitt Hall eave soffit + fascia + rafter tails"]:
    ob = bpy.data.objects[name]
    me = ob.data; mw = ob.matrix_world
    pts = np.array([(mw @ v.co)[:] for v in me.vertices])
    u = pts[:,:2] @ U_ax; v = pts[:,:2] @ V_ax; z = pts[:,2]
    print(f"=== {name} ===")
    # South bridge east (v 93..99, u -63..-60)
    m = (v > 93.2) & (v < 98.8) & (u > -63.0) & (u < -60.0)
    if m.any():
        print(f"  Bridge E (v 93..99): u=[{u[m].min():.3f}, {u[m].max():.3f}] z=[{z[m].min():.3f}, {z[m].max():.3f}]")
    # South bridge west (v 93..99, u -67..-65)
    m = (v > 93.2) & (v < 98.8) & (u > -67.5) & (u < -65.0)
    if m.any():
        print(f"  Bridge W (v 93..99): u=[{u[m].min():.3f}, {u[m].max():.3f}] z=[{z[m].min():.3f}, {z[m].max():.3f}]")
    # South bridge south (v 91.5..93.5, u -67..-61)
    m = (v > 91.5) & (v < 93.5) & (u > -67.0) & (u < -61.0)
    if m.any():
        print(f"  Bridge S (v 91.5..93.5): v=[{v[m].min():.3f}, {v[m].max():.3f}] z=[{z[m].min():.3f}, {z[m].max():.3f}]")
    # SE east main eave (v 106..128, u -52..-49)
    m = (v > 106.0) & (v < 128.0) & (u > -52.5) & (u < -49.0)
    if m.any():
        print(f"  SE East main (v 106..128): u=[{u[m].min():.3f}, {u[m].max():.3f}] z=[{z[m].min():.3f}, {z[m].max():.3f}]")
