import json,pyproj
J=json.load(open('../data/us46/osm.json'));W=J['elements'];N={e['id']:e for e in W if e['type']=='node'}
T=pyproj.Transformer.from_crs('EPSG:4326','EPSG:6527',always_xy=True);F=1200/3937
def _xy(n):
    x,y=T.transform(N[n]['lon'],N[n]['lat'])
    return x,y
a=_xy(next(iter(N)));k=F if abs(a[0])>3e5 and a[0]>4e5 else 1
E0,N0=575880*F,738340*F
def xy(n): 
    x,y=_xy(n)
    return ((x*k if k!=1 else x)-E0,(y*k if k!=1 else y)-N0)
def ways(): return [(e['id'],e['tags'],[xy(n) for n in e['nodes']]) for e in W if e['type']=='way' and 'highway' in e.get('tags',{})]
