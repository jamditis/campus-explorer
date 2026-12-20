import json,math,sys,os
import mk1,strip as st,prof
from shapely.geometry import Polygon,LineString
from shapely.ops import unary_union
net=mk1.net; f=mk1.f; r=mk1.r; END=mk1.END
import geom,marks
EV="naip2025 (0.6 m) and naip2023 (0.3 m); lanes and ramps as in osm"
UN="edges read to about 0.5 m; heights: 2017 LiDAR where the road kept its line, else fitted"
R=lambda p:[round(v,2) for v in p]
def sm(P):
    out=[R(P[0])]
    for a,b,c in zip(P,P[1:],P[2:]):
        u=math.atan2(b[1]-a[1],b[0]-a[0]);w=math.atan2(c[1]-b[1],c[0]-b[0]);t=abs((w-u+math.pi)%(2*math.pi)-math.pi)
        m=min(math.dist(a[:2],b[:2]),math.dist(b[:2],c[:2]))*.45
        out.append(R(b)+([round(min(m/math.tan(t/2),600),2)] if math.radians(1)<t<math.radians(100) else []))
    return out+[R(P[-1])]
S=net['streets'];F=net['fills']=[];PR={}
def zs(P):
    out=[]
    for p in P:
        if len(p)>2: out.append([*p]);continue
        out.append([*p,None])
        for rad in(2,3,5,8):
            z=prof.gz(*p,rad)
            if z==z: out[-1][2]=round(float(z),2);break
    return out
def lidar(name,P): PR[name]=zs(P)
def st2(name,left,right,prof_=None): S.append(dict(name=name,group='highway',profile=prof_ or name,left=sm(left),right=sm(right),evidence=EV,unverified=UN))
def fill(name,ring,ends,p): F.append(dict(name=name,group='highway',profile=p,ring=[R(q) for q in ring],ends=[[R(a),R(b)] for a,b in ends],evidence=EV,unverified=UN))
# ---- heights
lidar('us46',[(240,1419),(300,1401),(360,1380),(420,1359),(470,1337),(520,1310),(570,1280),(600,1259),(620,1240,84.6),(666,1207,85.0),(700,1186,85.0)])
lidar('wb_fly',[(666,1212,85.0),(694,1211),(728,1190),(762,1168),(797,1150),(833,1133),(851,1126,89.2),(875,1119,89.9),(894,1115,90.3),(914,1110,90.6),(930,1108,90.7),(954,1106),(994,1103),(1038,1101)])
PR['wb_through']=[[990,986,85.5],[962,1008,85.3],[931,1030,84.6],[900,1056,83.6],[870,1080,83.4],[838,1101,83.8],[807,1125,84.4],[774,1149,84.8],[742,1173,85.0],[700,1203,85.0],[668,1221,85.0]]
PR['eb_through']=[[666,1205,85.0],[700,1178,84.8],[734,1150,84.1],[766,1125,82.9],[799,1103,82.2],[831,1078,82.1],[864,1054,83.0],[897,1031,84.5],[929,1006,85.4],[973,970,85.9]]
PR['eb_fly']=[[662,1192,85.0],[700,1152,85.2],[728,1130,85.9],[748,1113,86.8],[781,1091,88.0],[818,1076,89.0],[857,1067,89.9],[897,1066,90.3],[930,1069,90.45],[957,1073,90.2],[973,1074,89.7],[1000,1079,89.2],[1038,1084,88.6]]
PR['eb_ramp']=[[590,1066,78.7],[620,1062,79.6],[650,1057,81.0],[690,1054,83.1],[729,1052,85.0],[750,1051,86.0],[790,1052,87.1],[828.5,1052,88.3],[849,1051.5,88.8],[875,1052.5,89.4],[905,1055,90.2],[935,1059,90.45],[974,1066,89.7]]
PR['eb_exit']=[[750,1049,86.0],[788,1042,86.3],[827,1033,86.2],[866,1024,85.9],[903,1011,85.6],[937,990,85.6],[970,963,85.9]]
PR['loop']=[[664,1182,85.0],[680,1164,84.9],[693,1143,84.5],[698,1120,83.6],[697,1100,82.7],[688,1084,82.0],[672,1072,81.5],[650,1069,80.8],[625,1077,79.6],[606,1092,78.8],[598,1100,78.7]]
PR['wb_ramp']=[[990,996,85.4],[974,1014,85.2],[955,1042,84.8],[935,1061,84.4],[922,1076,84.3],[905,1100,84.2],[888,1115,84.2],[875,1130,84.2],[842,1154,84.1],[809,1172,84.6],[776,1185,85.1],[758,1193,85.1],[740,1201,84.7],[723,1212,83.6],[707,1224,82.1],[692,1237,80.9],[680,1253,79.9],[675,1270,80.0]]
lidar('valley_mid',[r(176,0),r(195,0),(552,1010),(566,1042),(582,1076),(600,1110),(620,1148),(628,1178),(636,1210,78.9),(645,1245,78.9),(647,1270),(650,1285)])
lidar('wb_exit',[(590,1294),(568,1306),(553,1317),(537,1329),(520,1340,82.6),(504,1352,81.2),(494,1361,80.4),(479,1373,79.6),(468,1390,80.5),(464,1409),(463,1429)])
lidar('wb_entry',[(496,1360),(487,1376),(488,1388),(500,1397),(512,1397)])
lidar('notch',[(430,1439),(470,1429),(495,1415),(520,1396),(545,1370),(570,1349),(595,1334),(615,1325),(630,1310)])
lidar('roundabout',[(632,1300),(650.7,1299.5),(670,1300)]);z=sorted(p[2] for p in PR['roundabout'])[1];PR['roundabout']=[[630,1300,z],[672,1300,z]]
lidar('valley_top',[(668,1318),(680,1335),(698,1352),(712,1368),(735,1394)])
lidar('service',[(549,1250),(571,1236),(592,1219),(607,1206),(617,1193),(624,1185)])
lidar('side_st',[(552,1008),(570,1000),(587,993)])
# smooth LiDAR profiles: no kink over 8 %
# ---- carriageways
vR=[r(END,5.9),(550,987.5),(558,1003),(565.7,1010),(570.4,1021),(577,1036),(584.4,1048),(592,1065),(603,1090),(612,1103),(616,1118.5),(620.5,1128),(637,1157.7),(644.5,1177.3),(648,1188),(654.5,1225),(656.2,1245.3),(657.4,1262),(661.9,1269.6),(668.4,1274.3)]
vL=[r(END,-6.2),(540,1001.5),(547,1017.9),(551.7,1031),(560.1,1050.5),(570.4,1074.8),(580,1096.6),(589.3,1112.9),(608,1149.3),(616.4,1165.2),(618.5,1177.3),(619,1190),(622,1203),(627,1225),(631,1245),(634.8,1262),(635,1270)]
st2('valley_mid',vL,vR)
F_=lambda a,b:(a,b)
fill('side_st',[(553,1002.5),(564.8,997.8),(585,989.3),(588,996.9),(566.7,1006),(556,1011),(550,1006)],[((585,989.3),(588,996.9))],'side_st')
usN=[(240,1441),(303.8,1418.6),(342.7,1407.7),(409.6,1386.7),(479.3,1352.2),(513,1335.2),(540,1321.5),(556,1314.6),(582,1300.4),(597,1290.8),(622.5,1268.6)]
usS=[(240,1397.6),(327,1371),(425,1334.6),(464,1316.7),(480,1307.4),(520,1284),(537.6,1274),(560,1257),(590,1233.3),(603,1224.8)]
st2('us46',usN,usS)
wbflyN=[(674.5,1230.4),(700.1,1213.6),(730,1192.5),(742,1186),(765,1170),(790,1155.5),(819,1143.5),(851.5,1131)]
wbflyS=[(667.8,1211.2),(695,1198),(720,1186),(760,1162),(786.5,1148),(800,1137),(820,1129),(849,1119.5)]
st2('wb_fly',wbflyN,wbflyS)
wbtN=[(674,1229),(720,1190),(760,1158),(786.5,1143.8),(814,1123),(833,1109),(860,1090),(881,1074.5),(912,1051),(940,1030),(978,998),(996,994)]
wbtS=[(667.8,1211.2),(695,1198),(720,1181),(750,1157),(790,1125),(800,1116.5),(839,1089),(860,1074.5),(900,1048),(935,1022),(970,991),(983,981.22)]
st2('wb_through',wbtN,wbtS)
ebtN=[(668.3,1212.6),(695,1196.5),(720,1177),(750,1150),(790,1120),(800,1110.5),(830,1089.5),(849,1075.5),(900,1038),(935,1012),(965,988),(978.5,976.79)]
ebtS=[(661.3,1192.8),(680,1180),(706,1159.5),(730,1142),(754,1122),(780,1106),(806,1088.5),(843,1058),(860,1047),(900,1017.5),(935,992),(966,964.5)]
st2('eb_through',ebtN,ebtS)
flyN=[(665.2,1204),(690,1172),(706,1158.7),(738,1130),(752,1118.5)]
flyS=[(657,1180.5),(672,1168.5),(694.8,1149),(702,1142.5),(728,1122),(745,1108.5)]
st2('eb_fly',flyN,flyS)
flyEN=[(971.5,1082.5),(1000,1088.5),(1020,1090.7),(1038,1092.3)];flyES=[(975.5,1061.5),(990,1065.5),(1010,1070.5),(1038,1076)]
st2('eb_fly_e',flyEN,flyES,'eb_fly')
wbEN=[(926.5,1114.2),(940,1113.4),(960,1111),(1017,1108.5),(1038,1108.3)];wbES=[(925,1102),(933,1101),(970,1097),(1000,1095.5),(1038,1093.6)]
st2('wb_fly_e',wbEN,wbES,'wb_fly')
loL=[(674,1178),(694.8,1149),(700.4,1129.7),(703.2,1116.7),(702.7,1105.5),(697.6,1090),(691,1080.3),(680.7,1070),(663.5,1063.4),(652,1063.4),(641,1065.5),(622.7,1069),(603,1076.5),(588,1082)]
loR=[(661.2,1177.3),(668.7,1169.9),(678.9,1156.8),(688.3,1141.4),(693,1127.9),(693.4,1113.9),(691.5,1102.7),(685.5,1091.5),(674.3,1080.7),(663,1075.5),(649.7,1073.5),(635.7,1076.7),(625.5,1083.2),(618,1093.5),(613,1104),(603,1108)]
st2('loop',loL,loR)
orL=[(588,1075),(603,1074.2),(622.7,1067),(641,1059.9),(663.5,1058),(700,1057.8),(760,1057.7),(800,1056.5),(828.5,1055)]
orR=[(580,1040),(584.4,1048),(590,1054.5),(599.3,1060),(609.6,1061),(622.7,1056),(637,1051),(660,1050),(713,1048.3),(750,1046),(786,1048.6),(828.5,1049.3)]
st2('eb_ramp',orL,orR)
exL=[(745,1055),(770,1052),(791.5,1047.5),(800,1043.5),(840,1035),(870,1027.5),(890,1021),(908,1011),(935,994),(968.7,967.16)]
exR=[(740,1046.8),(770,1042),(811,1032.4),(864.4,1021),(900,1008.4),(920,998),(940,985),(964,966),(966,964.4)]
st2('eb_exit',exL,exR)
wrS=[(979,996),(964,1018),(935,1055),(917,1079),(893,1108),(870,1129.5),(842,1150),(830,1155.5),(820,1160),(790,1174),(770,1182),(744,1193.5),(730,1201),(711.3,1216.9),(700,1226.7),(688,1240.7),(674,1256.5),(670.3,1263),(667.5,1276)]
wrN=[(996,994),(984,1010),(963,1037),(946,1055),(926,1080),(906,1105),(888,1124),(872,1139),(856,1150),(830,1166),(800,1181),(770,1194),(750,1202),(738,1210),(730,1214.5),(709.5,1230.9),(700.1,1239.7),(687,1256.5),(683.8,1267.7),(684.3,1280)]
st2('wb_ramp',wrS,wrN)
fill('wb_exit',[(575,1302),(556,1314.6),(529.7,1332),(501.7,1350.5),(478,1364),(464,1383.6),(459.3,1402),(457,1422.4),(455,1432),(470,1432),(468.7,1421),(470,1405),(475,1388),(481.7,1377.4),(489,1374),(495.2,1365.7),(500.8,1361),(529.7,1337.7),(549.3,1325.6),(563.3,1315.3),(585,1299)],[],'wb_exit')
fill('wb_entry',[(481.7,1377.4),(485,1387.2),(489,1396),(498,1402),(505,1403),(518,1390),(504.4,1393),(498,1390),(492.4,1384.4),(491,1377.9),(491,1374),(495.2,1365.7),(496,1358)],[],'wb_entry')
noS=[(430,1431.5),(448.4,1429.4),(456,1424),(471.8,1420),(487.3,1414.7),(501,1402),(516.7,1387.2),(529.7,1376),(549.3,1358.3),(572.7,1339),(591.3,1328.4),(600,1323.5),(609.5,1314),(618,1302.3),(627.3,1285.5),(633,1274.3),(635.2,1265)]
noN=[(430,1447),(442,1445),(473.3,1434.9),(504.4,1417.8),(520,1405.3),(535.3,1390),(559.6,1366.7),(575.5,1354.5),(588.5,1347.5),(600,1341.7),(615,1337.5),(637.3,1333.7)]
fill('notch',noS+[(645,1285),(650,1310),(645,1334.4)]+noN[::-1],[((430,1431.5),(430,1447))],'notch')
toN=[(637.3,1333.7),(656,1333.3),(670,1337.5),(682.1,1348.7),(689.6,1357.5),(712,1377.6),(730.7,1400)]
toE=[(684.5,1270.3),(685,1292.7),(687.3,1310.4),(689.6,1321.6),(701.7,1340.3),(707.3,1348.7),(718.5,1364),(725,1373),(740,1390.5)]
fill('valley_top',[(635,1320)]+toN+toE[::-1]+[(668,1272),(665,1300)],[((730.7,1400),(740,1390.5))],'valley_top')
C=(650.7,1299.5);circ=lambda q,n=32:[(C[0]+q*math.cos(2*math.pi*k/n),C[1]+q*math.sin(2*math.pi*k/n)) for k in range(n)]
fill('roundabout',circ(22.0),[],'roundabout')
fill('roundabout_s',[(639,1262),(658,1266.5),(663,1270.4),(669.5,1270.4),(670,1290),(634,1290),(635,1272)],[],'roundabout')
seN=[(550,1253),(576,1238.2),(597,1222),(612,1209.5),(626,1205)];seS=[(548.4,1246),(567,1233.6),(589,1215),(604.4,1202.5),(614,1194),(618.5,1184)]
st2('service',seN,seS)
# ---- islands
isl=lambda n,ring,kind='concrete':net['islands'].append(dict(name=n,group='highway',ring=[R(p) for p in ring],kind=kind,evidence=EV))
isl('roundabout_apron',circ(15.3)); isl('splitter_s',[(642.3,1278),(644.2,1266),(645,1251),(647.4,1265),(653.5,1275.7)]); isl('splitter_w',[(605.6,1330.5),(625.7,1309.5),(637.3,1323)])
isl('splitter_ne',[(668.1,1320.2),(675.6,1310.9),(682.6,1326.7),(680.3,1328.1)]); isl('signal_n',[(605.9,1099.5),(599.3,1085.5),(615.7,1080.4)]); isl('signal_s',[(592.8,1072.5),(587.7,1062.7),(602.6,1068.7)]); isl('service_tip',[(618.7,1200.2),(623.4,1187.6),(626.7,1200.7)])
# ---- areas
def area(n,ring,kind,layer,**k): net['areas'].append(dict(name=n,kind=kind,layer=layer,ring=[R(p) for p in ring],evidence=EV,**k))
area('roundabout_green',circ(9.7,24),'lawn',6)
area('ramp_island',[(599.8,1078.6),(622.7,1070),(641,1064),(660,1062.9),(663.5,1063),(663.5,1058),(660,1057.5),(641,1060.3),(622.7,1067.5),(603,1074.8)],'concrete',2.9,unverified="its top height")
def off(P,d): return [tuple(p[:2]) for p in geom.offset([tuple(p[:2]) for p in geom.expand(sm(P),False)],d)]
def walkR(n,P,side): area(n,off(P,side*.05)+off(P,side*2.2)[::-1],'concrete',2.8,road=True,unverified="concrete; dropped curbs not drawn")
walkR('walk_valley_s',vR[:3],-1)
walkR('walk_valley_n',[(618,1093.5),(616,1108),(616.6,1118.5),*vR[11:18]],-1)
walkR('walk_roundabout_e',toE[:7],-1); walkR('walk_notch_n',noN+toN[1:],1)
# ---- bridges
J=lambda a,b,k,dx:[R((a[0]+dx[0]*k,a[1]+dx[1]*k)),R((b[0]+dx[0]*k,b[1]+dx[1]*k))]
mN=[(622.5,1268.6),(657.2,1243.5),(674.5,1230.4)];mS=[(603,1224.8),(630,1204.3),(657,1180.5)];md=(.80,-.60)
fN=[(752,1118.5),(765,1111),(790,1098),(810,1089),(820,1084.5),(847,1076.2),(870,1072.8),(890,1072.2),(910,1074.5),(940,1078.2),(960,1081.5),(971.5,1082.5)]
fS=[(745,1108.5),(760,1098),(780,1086.5),(790,1081.6),(800,1076.5),(818,1068.5),(840,1062.5),(860,1059),(880,1058.1),(899,1058.4),(940,1062),(974.3,1069.3)]
wN=[(851.5,1131),(862,1129.7),(888,1123.8),(907,1119),(926.5,1114.2)];wS=[(849,1119.5),(864,1114.5),(876,1111.5),(900,1107),(917,1103),(925,1102)]
rN=[(828.5,1055),(844,1056),(870,1056.2),(898,1057.8),(940,1061.4),(974.3,1068.7)];rS=[(828.5,1049.3),(844,1047.8),(870,1048.2),(888,1049),(910,1051),(937,1055),(964,1059),(975.5,1061.5)]
X=lambda P:[R(p) for p in geom.expand(sm(P),False)]
def wing(a,k=.8):
    (x,y),(u,v)=a;d=math.dist(a[0],a[1]);i,j=(u-x)/d*k,(v-y)/d*k;return [R((x-i,y-j)),R((u+i,v+j))]
B=lambda n,p,l,q,a,th=1.3:dict(name=n,profile=p,left=X(l),right=X(q),thick=th,depth=6.5,abutments=[wing(w) for w in a],evidence=EV,unverified="deck depth, joints' walls and all heights; no piers drawn")
PR['us46'][-3:]=[[620,1240,84.8],[666,1207,85.0],[700,1186,85.0]]
bridges=[B('us46_over_valley','us46',mN,mS,[J(mN[0],mS[0],2.2,md),J(mN[-1],mS[-1],-2.2,md)]),
 B('eb_flyover','eb_fly',fN,fS,[J(fN[0],fS[0],1.5,(.78,-.62)),J(fN[-1],fS[-1],-1.5,(.98,.2))]),
 B('wb_flyover','wb_fly',wN,wS,[J(wN[0],wS[0],1.5,(.97,-.22)),J(wN[-1],wS[-1],-1.5,(.97,-.22))]),
 B('eb_ramp_bridge','eb_ramp',rN,rS,[J(rN[0],rS[0],1.5,(1,0)),J(rN[-1],rS[-1],-1.5,(.98,.2))])]
def under(n,N,S_,d,i,z):
    a,b=J(N[0],S_[0],i,d[0]);c,e=J(N[-1],S_[-1],-i,d[1]);PR[n]=z
    ring=[a,*[R(p) for p in N[1:-1]],c,e,*[R(p) for p in S_[1:-1]][::-1],b];return dict(name=n,ring=ring,profile=n)
PR['under_valley']=PR['valley_mid']
U=[under('under_main',mN,mS,(md,md),2.2,PR['valley_mid']),
 under('under_eb',fN,fS,((.78,-.62),(.98,.2)),1.5,[[750,1112,82.6],[800,1085,82.1],[835,1070,82.2],[870,1066,83.3],[900,1062,83.7],[935,1063,84.4],[968,1072,84.5]]),
 under('under_wb',wN,wS,((.97,-.22),(.97,-.22)),1.5,[[852,1126,84.1],[890,1114,84.2],[924,1108,84.3]]),
 under('under_ramp',rN,rS,((1,0),(.98,.2)),1.5,[[830,1052,82.6],[860,1050,83.0],[900,1054,84.0],[935,1058,84.4],[972,1064,84.5]])]
for u in U: area(u['name'],u['ring'],'concrete' if u['name']=='under_main' else 'gravel',.5,unverified="what lies under the deck is not seen in any photo")
# ---- barriers
bar=[]
def wall(n,P,on,down=.3,up=.85,w=.4,inset=0): bar.append(dict(name=n,path=[R(p) for p in (off(P,inset) if inset else geom.expand(sm(P),False))],on=on,up=up,down=down,width=w))
med=[(240,1423),(317.8,1399),(409.5,1366.4),(467,1340),(564.8,1284),(618.4,1243.7),(667.8,1212),(697.8,1195.5)]
wall('median','' or med,'us46',w=.6)
wall('us46_n',usN[:6],'us46',inset=-.3);wall('us46_n2',usN[7:],'us46',inset=-.3,down=3)
wall('us46_s1',usS[:7],'us46',inset=.3);wall('us46_s2',usS[6:],'us46',inset=.3,down=6)
for n,P,on in(('main_n',mN,'us46'),('main_s',mS[::-1],'us46'),('fly_n',fN,'eb_fly'),('fly_s',fS[::-1],'eb_fly'),('wb_n',wN,'wb_fly'),('wb_s',wS[::-1],'wb_fly'),('ramp_s',rS[::-1],'eb_ramp'),('ramp_n',rN[:4],'eb_ramp')): wall(n,P,on,down=1.25,inset=-.2)
wall('wb_fly_n',wbflyN,'wb_fly',inset=-.3,down=2);wall('wb_fly_s',wbflyS[4:],'wb_fly',inset=.3,down=4)
wall('fly_w_n',flyN[2:],'eb_fly',inset=-.2,down=4);wall('fly_w_s',flyS[2:],'eb_fly',inset=.2,down=5)
wall('fly_e_n',flyEN,'eb_fly',inset=-.3,down=3);wall('fly_e_s',flyES,'eb_fly',inset=.3,down=3)
wall('wb_e_n',wbEN,'wb_fly',inset=-.3,down=1);wall('wb_e_s',wbES,'wb_fly',inset=.3,down=3)
wall('eb_ramp_n',orL[4:],'eb_ramp',inset=-.2,down=5);wall('eb_ramp_s',orR[4:9],'eb_ramp',inset=.2,down=5);wall('eb_gore_s',orR[10:],'eb_ramp',inset=.2,down=3)
wall('eb_exit_s',exR,'eb_exit',inset=.3,down=1.5)
# ---- paint
L=[]
def even(P,n):
    P=[p[:2] for p in geom.expand(sm(P),False)];T=geom.length(P);o=[]
    for k in range(n):
        s=T*k/(n-1)
        for a,b in zip(P,P[1:]):
            d=math.dist(a,b)
            if s<=d+1e-6: o.append((a[0]+(b[0]-a[0])*s/d,a[1]+(b[1]-a[1])*s/d));break
            s-=d
    return o
def line(P,on,c='white',w=.15,dash=None):
    d=dict(path=[R(p) for p in P],on=on,width=w,colour=c)
    if dash: d['dash']=dash
    L.append(d)
def lanes(l,q,on,n,sl=1.2,sr=2.8,yellow='l',yes=True):
    k=max(2,round(geom.length([p[:2] for p in l])/12)+1);A,Bb=even(l,k),even(q,k)
    def at(d): # d metres in from the left edge; negative: from the right
        o=[]
        for a,b in zip(A,Bb):
            W=math.dist(a,b);t=(d(W))/W;o.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
        return o
    line(at(lambda W:sl),on,'yellow' if yellow=='l' else 'white');line(at(lambda W:W-sr),on,'yellow' if yellow=='r' else 'white')
    for i in range(1,n): line(at(lambda W,i=i:sl+(W-sl-sr)*i/n),on,w=.12,dash=[3.0,9.0])
cut=lambda P,a,b:P[a:b]
medW=med[:6]+[(612.6,1247.5)]
lanes(usN,med[:5]+[(612.6,1248)],'us46',4,sl=2.8,sr=1.2,yellow='r');lanes(med[:5]+[(612.6,1248)],usS,'us46',5,sl=1.2,sr=2.8)
mm=[(612.6,1248),(667.8,1212)]
lanes(mN,mm,'us46',4,2.8,1.2,'r');lanes(mm,mS,'us46',5,1.2,2.8)
lanes(wbflyN[3:],wbflyS[3:],'wb_fly',2,2.4,1.2,'r');lanes(wN,wS,'wb_fly',2,2.4,1.2,'r');lanes(wbEN,wbES,'wb_fly',2,2.4,1.2,'r')
lanes(wbtN[2:11],wbtS[3:11],'wb_through',2,2.8,1.2,'r');lanes(ebtN[1:],ebtS[1:],'eb_through',3,1.2,2.4)
lanes(flyN[2:],flyS[3:],'eb_fly',2,1.2,2.4);lanes(fN,fS,'eb_fly',2,1.2,2.4);lanes(flyEN,flyES,'eb_fly',3,1.2,1.5)
lanes(rN,rS,'eb_ramp',1,.8,.8);lanes(orL[4:],orR[7:],'eb_ramp',1,1.2,1.2);lanes(exL[1:8],exR[1:6],'eb_exit',1,1.0,1.2)
lanes(wrS[1:16],wrN[1:17],'wb_ramp',2,1.0,1.5);lanes(loL[2:9],loR[4:10],'loop',1,1.2,1.5)
V='valley_mid'
def dbl(P,on):
    for s in(-.12,.12): line(geom.offset([tuple(p) for p in P],s),on,'yellow',.1)
dbl([r(END,0),(542.2,987),(554.7,1014.9),(567,1044.4),(576,1066)],V);dbl([(592,1094),(606,1122),(620,1150),(630,1176.7),(635.6,1192),(645,1250)],V)
line([(551,1016),(562,1043),(571,1064)],V,w=.12,dash=[3,9]);line([(561,1016),(572,1044),(581,1062)],V,w=.12,dash=[3,9])
line([(588,1100),(601,1124),(614,1150),(623.5,1178)],V,w=.12,dash=[3,9]);line([(600,1099),(613,1125),(626.5,1151),(637,1178),(641.5,1192),(651,1250)],V,w=.12,dash=[3,9])
dbl([(430,1439.5),(455,1434.5),(490,1419),(520,1395),(545,1370.5),(570,1349),(590,1337),(605,1331)],'notch')
line([(480,1428.5),(505,1412.3),(535,1385),(560,1361.5),(590,1342),(615,1334)],'notch',w=.12,dash=[3,9])
dbl([(683,1329),(700,1350),(715,1366.5),(735.5,1395)],'valley_top')
line(circ(16.4)+circ(16.4)[:1],'roundabout','yellow',.12)
def cw(a,b,on,w=3.0,style='continental'):
    for q in marks.crosswalk([a,b],w,style,.6,1.2): L.append(dict(ring=[R(p) for p in q],on=on,colour='white'))
cw((582.5,1096),(600,1088),V);cw((571.5,1078.5),(588,1071.5),V);cw((672.5,1266),(683,1268.5),'wb_ramp');cw((674,1327.5),(681,1337),'valley_top');cw((683.5,1323),(689,1320.5),'valley_top')
# ---- footprint
def poly(P): return Polygon([p[:2] for p in P]).buffer(0)
allr=[poly(geom.expand(s['right']+s['left'][::-1],True)) for s in S if s.get('group')]+[poly(x['ring']) for x in F]+[poly(list(b['left'])+list(b['right'])[::-1]) for b in bridges]+[poly(a['ring']) for a in net['areas']]
road=unary_union(allr)
houses=[Polygon(h).buffer(0) for h in json.load(open(os.path.dirname(os.path.abspath(__file__))+'/houses.json'))]
hit=[(round(h.centroid.x),round(h.centroid.y),round(h.area),round(h.intersection(road).area)) for h in houses if h.intersection(road).area>1]
print('houses on the road',hit)
fp=road.buffer(9,join_style=1).buffer(8).buffer(-8)
near=unary_union([h.buffer(.6,join_style=2) for h in houses if h.intersects(fp) and h.intersection(road).area<=1])
fp=fp.difference(near).buffer(-1).buffer(1);fp=max(getattr(fp,'geoms',[fp]),key=lambda g:g.area).union(road)
fp=Polygon(fp.exterior)
# square ends where roads stop: cut 0.1 m inside each end
def halfplane(a,b,inside,o=25):
    (ax,ay),(bx,by)=a,b;ux,uy=bx-ax,by-ay;l=math.hypot(ux,uy);ux/=l;uy/=l;nx,ny=-uy,ux
    if (inside[0]-ax)*nx+(inside[1]-ay)*ny>0: nx,ny=-nx,-ny
    ax+=-nx*.1;ay+=-ny*.1;bx+=-nx*.1;by+=-ny*.1
    return Polygon([(ax-ux*o,ay-uy*o),(bx+ux*o,by+uy*o),(bx+ux*o+nx*60,by+uy*o+ny*60),(ax-ux*o+nx*60,ay-uy*o+ny*60)])
for a,b,i,*o in [(usN[0],usS[0],(260,1410)),(flyES[-1],wbEN[-1],(1000,1085)),((966,964.5),(996,994),(950,1010)),((430,1431.5),(430,1447),(450,1435)),((730.7,1400),(740,1390.5),(715,1370)),((585,989.3),(588,996.9),(560,1005)),(seN[0],seS[0],(570,1236),4)]: fp=fp.difference(halfplane(a,b,i,*o))
main1=Polygon([r(-5,-30),r(END,-30),r(END,30),r(-5,30)]);fp=fp.difference(main1)
fp=max(getattr(fp,'geoms',[fp]),key=lambda g:g.area).simplify(.15)
print('area',round(fp.area),'pts',len(fp.exterior.coords),'holes',len(fp.interiors),'road',round(road.area))
net['outline']['rings']=[[R(p) for p in list(fp.exterior.coords)[:-1]]]
for s in S+net['walks']: 
    pass
net['rules']={**net['rules'],'drop':['far_houses'],'notes':"claim: the last 2 m of descent's Valley Road, so the two roads meet edge to edge. clip: the far ground (the 4 km skirt and the north model's far field) is the only other ground here. drop: only far houses wholly inside the footprint go, and that is one, an outline of 92 m2 at (669, 1229) on the US 46 deck."}
net['roadworks']=dict(profiles=PR,unders=[dict(ring=u['ring'],profile=u['profile']) for u in U],bridges=bridges,barriers=bar,lines=L)
net['notes']="Valley Road from the descent area's cut (y 811) north to the roundabout at US 46 and 100 m past it, and the US 46 interchange as finished in 2025: the highway from 400 m west of Valley Road to 400 m east, its ramps and its four bridges. The first 180 m are the `carriageway` group with painted sheets; the rest is the `highway` group, with heights of its own and raised paint (roadworks)."
json.dump(net,open('../campus-explorer/blender/scripted/interchange/network.json','w'),indent=1)
json.dump({**{s['name']+'L':s['left'] for s in S if s.get('group')},**{s['name']+'R':s['right'] for s in S if s.get('group')},**{x['name']:x['ring'] for x in F},'fp':list(fp.exterior.coords)},open('trace.json','w'))
for k,P in PR.items():
    g=[(b[2]-a[2])/math.dist(a[:2],b[:2])*100 for a,b in zip(P,P[1:])];print(k,[round(p[2],1) for p in P],'max grade %.1f'%max(map(abs,g)))
