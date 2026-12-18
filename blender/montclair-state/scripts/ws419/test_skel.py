import math

# Pure-Python exact straight-skeleton wavefront solver for simple orthogonal polygons (CCW)
# Uses exact analytic event times (edge collapse + split/reflex collision) and produces
# exact planar faces (one per original polygon edge, or split pieces) with (u, v, z = Z0 + m * t).

def poly_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i+1)%n]
        a += x0*y1 - x1*y0
    return 0.5 * a

# Clean orthogonalized 24-corner polygon (from exact measured LiDAR mat-0 boundary, snapped to exact orthogonal grid)
# Let's snap nearly-collinear coordinates by weighted average to ensure exact 90-degree orthogonality (<0.05m shift, matching eave)
RAW = [
    ( 11.067,  -8.979), # 0
    ( 11.067, -12.906), # 1
    (  5.280, -12.916), # 2
    (  5.278, -10.908), # 3
    ( -4.185, -10.915), # 4
    ( -4.183, -12.958), # 5
    (-10.605, -12.959), # 6
    (-10.592,  -8.903), # 7
    (-36.901,  -8.886), # 8
    (-36.928, -21.129), # 9
    (-52.036, -21.124), # 10
    (-51.931,  23.295), # 11
    (-24.505,  23.281), # 12
    (-24.522,  14.191), # 13
    (-12.008,  14.195), # 14
    (-11.999,  17.610), # 15
    ( 12.228,  17.633), # 16
    ( 12.224,  13.796), # 17
    ( 24.935,  13.813), # 18
    ( 24.939,  23.174), # 19
    ( 52.493,  23.237), # 20
    ( 52.506, -23.277), # 21
    ( 38.472, -23.302), # 22
    ( 38.469,  -8.930), # 23
]
print("RAW area:", poly_area(RAW))
# Reverse so it is CCW (positive area)
if poly_area(RAW) < 0:
    RAW = list(reversed(RAW))
print("CCW area:", poly_area(RAW))

# Wait: for a 2D polygon with straight edges, let's check if pyclipper or shapely or scipy is installed!
for mod in ("shapely", "pyclipper", "scipy", "numpy"):
    try:
        __import__(mod)
        print("AVAILABLE:", mod)
    except ImportError:
        print("missing:", mod)
