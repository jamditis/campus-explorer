import sys,json;sys.path[:0]=['blender/scripted','../work']
import geom,layout,math
from pathlib import Path
a=Path('blender/scripted/interchange');foot=layout.load(a)['footprint'];R=json.load(open(a/'vn_roads.json'))
L=math.hypot(75.1,182.1);hx,hy=75.1/L,182.1/L
for c in R['curbs']:
    for x,y,_ in geom.resample(geom.expand(c['path'],c.get('closed',False)),1.0):
        if not geom.inside(foot,x,y) and geom.line_distance(foot,x,y,closed=True)>.02:
            dx,dy=x-470.5,y-811.1;print(c['name'],round(dx*hx+dy*hy,2),round(dx*hy-dy*hx,2),round(geom.line_distance(foot,x,y,closed=True),2))
