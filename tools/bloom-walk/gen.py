# Sidewalk poses for the second walk: both sides of every street, every 10 m, and one of each front.
import json, math
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
import os
T = os.path.join(os.path.dirname(__file__), '../town/bloomfield/')
streets = json.load(open(T + 'streets.json'))['streets']
plan = json.load(open(T + 'plan.json'))
def polys(a):
    out = []
    for g in a:
        if not g: continue
        if isinstance(g[0][0][0], (int, float)):
            p = Polygon(g[0], g[1:]).buffer(0)
            if not p.is_empty: out.append(p)
        else: out += polys(g)
    return out
road = unary_union(polys(plan['road']))
def corners(b):
    if 'ring' in b: return b['ring']
    return None
x0, y0, x1, y1 = plan['box']
inside = lambda p: x0 + 5 < p[0] < x1 - 5 and y0 + 5 < p[1] < y1 - 5
pts = []
for si, s in enumerate(streets):
    line = LineString(s['line'])
    if line.length < 8: continue
    for side in (1, -1):
        d = 5.0
        while d < line.length:
            a, b = line.interpolate(max(d - 1, 0)), line.interpolate(min(d + 1, line.length))
            tx, ty = b.x - a.x, b.y - a.y; n = math.hypot(tx, ty) or 1; tx, ty = tx / n, ty / n
            nx, ny = ty * side, -tx * side  # side 1: right of travel
            c = line.interpolate(d); k = 2.0
            while k < 16 and road.contains(Point(c.x + nx * k, c.y + ny * k)): k += 0.5
            q = (c.x + nx * (k + 1.4), c.y + ny * (k + 1.4))
            if inside(q) and k < 16: pts.append(dict(st=s['name'] or 'unnamed', si=si, side=side, d=d, q=q, h=(tx * side, ty * side), n=(nx, ny)))
            d += 10
# order: nearest first to the way from the platform to the spawn (plan coordinates: y = 7040 - z)
way = LineString([(-200, 7040 - 7555), (40, 7040 - 7208), (27, 7040 - 7100)])
best = {}
for p in pts: best[(p['si'], p['side'])] = min(best.get((p['si'], p['side']), 1e9), way.distance(Point(p['q'])))
pts.sort(key=lambda p: (int(way.distance(Point(p['q'])) // 60), p['si'], -p['side'], p['d'] * p['side']))
json.dump(pts, open('points.json', 'w'))
print(len(pts), 'points;', len({p['si'] for p in pts}), 'street ways')
