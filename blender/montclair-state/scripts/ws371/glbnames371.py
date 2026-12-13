import json,struct,sys
f=open(sys.argv[1],'rb').read()
l=struct.unpack('<I',f[12:16])[0]; j=json.loads(f[20:20+l])
pat=sys.argv[2].lower() if len(sys.argv)>2 else ''
for i,m in enumerate(j['meshes']):
    if pat in m['name'].lower():
        print(i,m['name'],[ (j['materials'][p.get('material',0)]['name'] if 'material' in p else None, j['accessors'][p['indices']]['count']//3 if 'indices' in p else None) for p in m['primitives']])
for n in j['nodes']:
    if pat and pat in n.get('name','').lower(): print('node',n.get('name'),n.get('mesh'))
