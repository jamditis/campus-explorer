import json,strip as st
C=[[470.5,811.1],[545.6,993.2],[575.0,1064.5]]
f=st.Frame([C[0],C[1]]);r=lambda s,t:[round(v,3) for v in f.xy(s,t)]
END=180.0
EV="ortho2020 (0.15 m), naip2023 (0.3 m), osm; read in a frame along the road"
streets=[dict(name="valley_rd",frame="valley_rd",right=[["st",-3.1,6.38],["st",0.0,6.38],["st",18.0,5.9],["st",END,5.9]],left=[["st",-3.1,-5.87],["st",0.0,-5.87],["st",30.0,-6.2],["st",END,-6.2]],
  evidence=EV,unverified="edges read to about 0.3 m; the west edge is under trees from s 5 to 50 and s 160 to 175")]
frames={"valley_rd":dict(centre=[C[0],C[1]])}; at=[]
def mouth(name,p,q,half,ret,ev,un):
    frames[name]=dict(centre=[r(*p),r(*q)]); L=round(st.Frame(frames[name]['centre']).length,3)
    streets.append(dict(name=name,frame=name,right=[["run",0.0,L,half]],left=[["run",0.0,L,-half]],evidence=ev,unverified=un))
    # the two corners: where the sides meet the road's edge
    e=6.0 if q[1]>0 else -6.2; k=(e-p[1])/(q[1]-p[1]); s=p[0]+k*(q[0]-p[0])
    for d in(-half,half): at.append(dict(xy=r(s+d,e),r=ret,why=f"{name}: {un.split(';')[-1].strip()}"))
A="curb returns from the gutter line"
mouth("pino_ct",(29.3,3),(25.3,13.3),4.2,4.0,EV,"centre from OpenStreetMap, width from the two crosswalk lines; "+A)
mouth("adams_ter",(87.0,-3),(89.5,-12.6),3.6,4.0,EV,"width from the paving between the corner ramp and the hedge; "+A)
D="sides read to about 0.5 m; a flat driveway flare assumed"
mouth("drive_w_40",(40.8,-3),(40.9,-11.1),1.7,0.8,"osm (service way 1135056426), under trees in both photos","width assumed; a flat driveway flare assumed")
mouth("drive_e_45",(45.1,3),(45.1,10.5),2.2,0.8,EV,D)
mouth("lot_e_60",(60.3,3),(60.3,10.5),6.6,0.8,EV,D)
mouth("lot_e_100",(100.2,3),(100.2,10.5),6.8,0.8,EV,D)
mouth("station_w",(122.8,-3),(122.8,-11.1),27.2,0.8,EV,"the filling station's open front, drawn as one mouth; sides read to about 0.5 m")
mouth("drive_e_162",(162.0,3),(162.0,10.5),4.6,0.8,EV,D)
walk=lambda a,b,u:dict(name=f"valley_rd_E_walk_{int(a) if a>0 else 0}",frame="valley_rd",s=[a,b],t=[5.7,7.9],evidence=EV,unverified=u,)
walks=[walk(-3.1,114.0,"a worn grey strip behind the curb, concrete only at s 32 to 42 and s 50; drawn as one concrete walk"),walk(114.0,END,"concrete; laid under the asphalt so the mouths cross it (dropped curbs not drawn)")]
paint=[]
for i,(a,b) in enumerate([(-3.1,20.0),(33.0,82.0),(92.0,END)]):
    for side,t in(("W",-0.1),("E",0.1)):
        paint.append(dict(name=f"valley_CL_{side}_{i+1}",type="line",frame="valley_rd",path=[["run",a,b,t]],width=0.1,colour="yellow",evidence=EV,unverified="double yellow; open at the side streets"))
paint+=[dict(name="pino_ct_crosswalk",type="crosswalk",frame="valley_rd",line=[["st",20.4,9.2],["st",31.8,7.4]],width=2.0,style="lines",colour="white",evidence=EV),
 dict(name="pino_ct_stop_bar",type="line",frame="valley_rd",path=[["st",26.0,11.4],["st",30.0,10.7]],width=0.5,colour="white",evidence=EV)]
def band(a,b,l,rr): return dict(frame="valley_rd",s=[a,b],left=[[a,b,l]],right=[[a,b,rr]])
side=lambda n,w:(lambda L:dict(frame=n,s=[0.0,L],left=[[0.0,L,-w]],right=[[0.0,L,w]]))(round(st.Frame(frames[n]['centre']).length-0.1,3))
bands=[band(-3.0,END,-11.0,10.4),side("pino_ct",8.0),side("adams_ter",7.0)]
net=dict(zone="vn_network",prefix="vn",
 notes="Valley Road from the descent area's cut (y 811) north toward US 46, with the mouths of Pino Court and Adams Terrace, the driveways and the filling station's open front. One carriageway outline (network.py).",
 footprint_notes="The ground this area owns: the bands in network.json outline, 0.1 m clear of every area it does not claim.",
 own_tiles_why="The area takes the last 2 m of Valley Road over from descent (a claim) and shares an edge with no other area, so its objects go in tiles of their own and the export needs only this area built.",
 evidence=EV,unverified="edges and curb returns read from the photos to about 0.3 m",
 frames=frames,streets=streets,islands=[],returns=dict(default=3.0,at=at),walks=walks,areas=[],paint=paint,
 outline=dict(gap=0.1,bands=bands),
 rules=dict(notes="claim: the last 2 m of descent's Valley Road, so the two roads meet edge to edge. clip: the far ground (the 4 km skirt and the north model's far field) is the only other ground here. far_houses are not dropped: the band runs past their fronts.",clip=["Context_skirt","BD_farfield_3DEP"],tuck=0.5,claim=["descent"]))
if __name__=='__main__': json.dump(net,open('../campus-explorer/blender/scripted/interchange/network.json','w'),indent=1)
