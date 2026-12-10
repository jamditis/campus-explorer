import bpy
for m in bpy.data.materials:
    if 'tan' in m.name.lower() and ('plinth' in m.name.lower() or 'ashlar' in m.name.lower() or 'CCIS' in m.name):
        us=[o.name for o in bpy.data.objects if o.type=='MESH' and m.name in [s.name for s in o.data.materials if s]]
        print('MAT',m.name,'users',len(us),us[:30])
        if m.use_nodes:
            for n in m.node_tree.nodes:
                vals=[]
                for i in n.inputs:
                    if hasattr(i,'default_value') and not i.is_linked and i.name in ('Base Color','Color','Color1','Color2','A','B','Roughness','Fac','Scale','Value'):
                        try: vals.append((i.name,tuple(round(x,3) for x in i.default_value)))
                        except TypeError: vals.append((i.name,round(i.default_value,3)))
                extra=''
                if n.type=='VALTORGB': extra=[(round(e.position,3),tuple(round(c,3) for c in e.color)) for e in n.color_ramp.elements]
                if n.type=='TEX_IMAGE' and n.image: extra=n.image.filepath
                print('  N',n.type,n.name,vals,extra)
            for l in m.node_tree.links: print('  L',l.from_node.name,l.from_socket.name,'->',l.to_node.name,l.to_socket.name)
# what material is on Schmitt base near link
for o in bpy.data.objects:
    if o.type=='MESH' and ('base' in o.name.lower() or 'plinth' in o.name.lower()) and ('Schmitt' in o.name or 'CCIS' in o.name or o.name.startswith(('OG','ON_','OK_','QE','QF'))):
        print('OBJ',o.name,[s.name for s in o.data.materials if s])
