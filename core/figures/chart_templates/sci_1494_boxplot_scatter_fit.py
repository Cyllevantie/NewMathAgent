# -*- coding: utf-8 -*-
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Wedge, Polygon
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_rgb
from scipy.interpolate import CubicSpline
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
colors=['#1f77b4','#ff7f0e','#d62728','#9467bd','#d3d3d3','#000000']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(6)]
elif os.getenv('NMA_FIG_CMAP'):
    colors=plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.05,.95,6))
B,O,R,P,G,K=colors
rng=np.random.default_rng(9044)
W,H=2166,1564
s=72/150
fig=plt.figure(figsize=(W/150,H/150))
a=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.axis("off")
def txt(x,y,t,size=24,h='center',c='k',r=0,b=False):
    a.text(x,y,t,ha=h,va='center',fontsize=size*s,color=c,rotation=r,weight='bold' if b else 'normal',zorder=10)
def line(x,y,c='k',w=1.3,z=3,ls='-'):
    a.plot(x,y,color=c,lw=w*s,zorder=z,ls=ls,solid_capstyle='round')
def dot(x,y,c,diam=10,alpha=1,m='o',z=5):
    a.scatter(x,y,s=(diam*s)**2,c=[c],alpha=alpha,marker=m,linewidths=0,zorder=z)
def box(x,y,w,h,c='k',lw=1.3,fc='none',z=3):
    a.add_patch(Rectangle((x,y),w,h,edgecolor=c,facecolor=fc,linewidth=s*lw,zorder=z))
def axes(x,y,w,h,xx,yy,yl):
    box(x,y,w,h)
    for u,t in xx:
        line([u,u],[y+h,y+h+14]);txt(u,y+h+36,t)
    for v,t in yy:
        line([x-14,x],[v,v]);txt(x-27,v,t,h='right')
    txt(x-81,y+h/2,yl,r=90)
for x,y,t in [(0,16,'a'),(705,16,'b'),(0,552,'c'),(1121,16,'d'),(1759,552,'e'),(1549,896,'f')]:
    txt(x,y,t,33,'left',b=True)
# 时间尺度和数据组成
for i in range(280):
    box(350+i,4,1,355,'none',0,(*to_rgb(O),.22*max(0,1-((i-140)/140)**2)),1)
for i in range(400):
    box(51+i,42,1,62,'none',0,(*to_rgb(K),.20*np.clip((400-i)/130,0,1)),2)
txt(218,74,'动态模拟')
txt(490,72,'加速过程\n协同调节\n模块耦合')
line([64,654],[154,154],'#241e20',2.7)
for x,t in zip([64,236,395,567],['皮秒','纳秒','微秒','毫秒']):
    line([x,x],[140,173],'#241e20',2.7);txt(x,205,t)
for x,u,y in [(64,295,237),(73,568,299)]:
    line([x,x,u,u],[y-14,y,y,y-14],'k',3.8)
txt(155,266,'$R_1$，关联指标')
txt(298,330,'$R_2 = R_2^{\\,0}$',27)
txt(378,330,'$+\\,R_{x}$',27,c=O)
txt(495,420,'微秒至毫秒尺度的\n实验数据\n能汇集多少？')
txt(759,59,'动态数据库\n133 组 $R_1$、$R_2$ 与关联数据\n单一模块，稳定构型\n独立运行状态',24,'left')
def pie(x,y,rad,values,cs,lw):
    angle=0
    for v,c in zip(values,cs):
        a.add_patch(Wedge((x,y),rad,-angle-3.6*v,-angle,fc=c,ec='white',lw=lw*s))
        angle+=3.6*v
pie(888,310,138,[50.3,17.4,11.8,20.5],['#e2e2e2','#cdcdcd','#b5b5b5','#e7e7e9'] if isinstance(G,str) and G=='#d3d3d3' else [G,B,O,P],2)
for x,y,t in [(889,244,'资料库\n50%'),(784,372,'附表\n17%'),(877,426,'邮件\n12%'),(980,363,'图表提取\n20%')]:txt(x,y,t)
# 两组偏差分布，含长尾观测
for j,x in enumerate([1250,1758]):
    x0=x+18.6;zero=259-25.5*j;dy=3.53+.17*j
    axes(x,41,407,373,[(x0+i*370,t) for i,t in zip([0,.5,1],['0','0.5','1.0'])],[(zero-i*dy,i) for i in range(-40,61-20*j,20)],'$R_2/R_1-R_2^{\\,0}/R_1^{\\,0}$' if not j else '')
    txt(x+204,15,['环形区段','规则区段'][j]);txt(x+204,489,'关联指标')
    def cloud(u,v,c):
        dot(x0+370*np.array(u),zero-dy*np.array(v),c,7.1,.32)
    u=np.clip(rng.normal(.755+.055*j,.115,1600),.51,1)
    v=rng.normal((u-.76)*10,2.1,len(u))-rng.exponential(4,len(u))*(rng.random(len(u))<.14)
    cloud(u,v,G)
    u=np.r_[.65-rng.exponential(.105-.05*j,415),rng.uniform(.1+.24*j,.65,115-68*j),[0,0,.05]]
    u=np.maximum(-.003,u)
    v=rng.normal(-1.7,2.2,len(u))-rng.exponential(6,len(u))*(rng.random(len(u))<(.24-.13*j))
    cloud(u,np.maximum(-34,v),B)
    cloud(*([ [.35,.33,.30,.44,.5,.52,.49,.60,.49],[-36,-34,-35,-28,-36,-27,-39,-37,-35]] if not j else [[.35,.42,.39,.33,.46],[-44,-31,-24,-15,-16]]),B)
    u=np.clip(rng.normal(.765+.03*j,.10,190),.29,1)
    cloud(u,rng.exponential(5,len(u))+rng.uniform(1,4,len(u)),O)
    cloud(*([ [.83,.84,.79,.89,.78,.56,.12,.15],[57,45,33,33,42,25,1.6,1.8]] if not j else [[.78,.86,.715,.80,.113,.28,.40],[48,40,32,28,4,1,4]]),O)
# 图例与总体比例
for i,(c,t) in enumerate([( '#bfbfbf','无标签'),(B,'皮秒至纳秒波动，关联指标 < 0.65'),(O,'微秒至毫秒切换，$R_2-R_2^{\\,0}$（估计值）$> μ + 1σ$'),(R,'主序列缺少标记'),(P,'特殊单元'),(G,'缺少 $R_1$、$R_2$ 或关联数据')]):
    y=553+39*i;txt(1147,y,t,h='left')
    if i<4:dot(1122,y,c,10 if i<3 else 22,m='o' if i<3 else '*')
    elif i==4:txt(1122,y,'特',21,c=P)
    else:line([1110,1136],[y,y],'#bdbdbd',2,ls='--')
pie(1966,687,139,[65.7,10.9,5.2,3.8,9.9,4.5],[G,B,O,R,K,P],2.8)
for x,y,t in [(1926,612,66),(1920,843,11),(2013,841,5),(2059,824,4),(2113,780,10),(2132,709,4)]:txt(x,y,str(t)+'%')
# 按图中坐标估读序列。0 为缺测，纵坐标单位由各行刻度定义。
series=[
[0,679,688,685,690,687,691,683,687,688,684,697,681,690,0,687,686,685,688,693,686,678,672,665,0,679,0,661,669,668,658,659,668,667,0,660,676,677,653,669,690,681,681,685,687,693,691,678,683,690,690,682,686,687,689,680],
[0,0,0,0,0,933,902,933,0,0,910,0,917,0,0,865,903,885,0,891,911,928,924,872,0,881,0,882,910,884,876,917,894,878,920,950,944,914,941,943,946,919,902,923,924,917,0,907,0,884,908,897,879,883,910,887,875,905,899,874,887,901,872,893,904,885,872,898,900,863,880,893,0,870,927,878,833,890,0,899,923,0,0,0,889,891,0,860,883,883,0,0,900,866,873,881,880,877,885,875,874,0,871,884,873,879,881,874,871,875,887,879,913,902,926,934,961,976],
[1207,1202,1186,1195,1196,1194,1192,1196,1196,1195,1189,1194,1195,1193,1196,1172,0,1200,1183,0,1185,1091,1133,0,1195,1157,1199,0,0,1182,1191,1189,1196,1193,1179,1186,1197,1181,1201,1192,1196,1193,1196,1196,1199,0,0,1094,1196,1165,1190,1193,1193,1195,1194,1193,1191,1192,1190,1195,1196,1171,1197,1189,0,1194,1185,1153,1194,1196,1194,1198,1194,1195,1196,1196,1195,1195,1194,1196,1190,1197,1203,0,1208,1216,1221],
[0,1400,1400,1406,1409,1415,1410,1406,1402,1401,1397,1381,1410,1398,1372,1376,1382,1379,1395,1387,1378,1372,1364,1363,1410,1412,1411,1400,1408,1417,1387,1381,1364,1359,1362,1371,1399,1395,1397,1394,1422,1395,1391,1356,1393,1394,1379,1398,1395,1373,1383,1402,1462,1383,1373,1384,1385,1385,1403,1402,1401,1403,1402,1373,1370,1396,1407,1410,1390,1378,1386,1385,1385,1402,1416,1404,1394,1389,1384,1359,1359,1383,1388,1405,1379,1374,1404,1394,1405,1383,1375,1389,1378,1370,1364,1373,1382,1349,1348,1348,1346,1347,1389,1397,1395,1387,1403,1383,1382,1405,1403,1398,1415,1420,1428,1445,1440,1429,1400,1388,1382,1375,1391,1370,1377,1393,1385,1381,1389,1405,1368,1375,1384,1396,1390,1345,1388,1390,1374,1376,1378,1369,1368,1366,1371,1407,1407,1408,1405,1405,1407,1411,1393,1331,1393,1392,1392,1401,1406,1413,1387,1393,1397,1396,1397,1393,1392,1394,1394,1403,1399,1381,1388,1369,1369,1413,1415,1417,1406,1405,1400,1400,1402,1406,1402,1397,1385,1397,1404,1419,1415,1401,1389,1385,1373,1374,1380,1392,1366,1356,1355,1388,1388,1384,1390,1389,1391,1397,1397,1363,1363,1351,1352,1387,1380,1370,1388,1392,1377,1376,1379,1386,1395,1412,1414,1409,1397,1397,1398,1394,1401,1403,1405,1388,1364,1370,1370,1367,1353,1358,1421,1427,1430,1435,1411,1402,1397,1390,1422,1421,1413,1403,1387,1391,1407,1383,1381,1394,1393,1390,1386,1410,1417,1437,1438]]
for j,ys in enumerate(series):
    top=[572,817,1061,1305][j];dx=[10.396,8.74,11.81,3.894][j]
    ticks=[[0,20,40],range(0,119,20),range(0,88,10),range(0,266,50)][j]
    axes(473,top,595 if j==0 else 1040,169,[(473+dx*t,t) for t in ticks],[[(615,3),(699,2)],[(874,20),(936,10)],[(1079,30),(1131,20),(1183,10)],[(1383,40),(1469,20)]][j],'$R_2/R_1$')
    stars=[[],[1,9,10,12,19,79,82,83,84],[20,24,28,29,47,65],[1,2,43,101,210,212]][j]
    missing=[[15,25,27,35],[14,15,25,27,47,49,73,87,91,92,102],[17,46],[4,16,25,31,57,59,62,72,82,98,100,104,109,110,113,120,140,146,170,190,193,196,202,206,209,219,239,246,262,265,266]][j]
    special=[] if j!=3 else [22,47,57,77,141,148,157,174,178,200,226,230,248]
    for ids,c,ls,lw in [(stars,R,'-',.85),(missing,'#b8b8b8','--',1.8),(special,P,'-',.85)]:
        for i in ids:
            u=473+i*dx;line([u,u],[top+1,top+168],c,lw,1,ls)
            if ids is stars:dot(u,top+[0,24,38,33][j],R,18,m='*')
            if ids is special:txt(u+4,1456,'特',14,c=P)
    blue=[[2,10,11,12,13,40,41],[6,7,8,23,36,37,38,39,40,41,42,115,116,117,118],[1,38,85,86,87],[53]][j]
    orange=[[],[77],[16,19,22,23,26,30,35,48,50,67,68],[24,44,102,108,136,154]][j]
    xx=473+np.arange(1,len(ys)+1)*dx
    yy=np.array(ys,float); yy[np.isin(np.arange(1,len(ys)+1),stars+missing+special)|(yy==0)]=np.nan
    good=np.isfinite(yy)
    ref=np.interp(xx,xx[good],yy[good])
    if j==2:ref=1192+rng.normal(0,2.4,len(xx))
    if j==1:ref=np.clip(ref,878,905)+rng.normal(0,6,len(xx));ref[:10]=np.nan;ref[35:41]=[926,943,893,941,931,945];ref[80:84]=[928,930,932,946]
    if j==3:ref=np.clip(ref,1365,1408)+rng.normal(0,3,len(xx))
    line(xx[1:-3],ref[1:-3],'gray',3.6,2)
    line(xx,yy,'k',1.65)
    for i,(u,v) in enumerate(zip(xx,yy),1):
        if not np.isfinite(v):continue
        c=B if i in blue else O if i in orange else 'k'
        e=[rng.uniform(8,12),rng.uniform(3,7),max(3,(1198-v)*.22),rng.uniform(6,13)][j]
        e=min(e,v-top-2,top+167-v)
        a.vlines(u,v-e,v+e,color=c,lw=3.4*s,zorder=4)
        dot(u,v,c)
dot([490,499,508],[971,974,967],'gray');dot(1465,1199,'gray')
txt(993,1541,'单元序号')
# 参数曲带，几何投影和逐段明暗模拟转折
def chain(pts,c='#999999'):
    p=CubicSpline(np.arange(len(pts)),pts)(np.linspace(0,len(pts)-1,120))
    line(*p.T,c,2.4,1);line(*p.T,'#eeeeee',.8,1)
def coil(x,y,X,Y,n,marks={},radius=13):
    d=np.array([X-x,Y-y]);u=d/np.linalg.norm(d);v=np.array([-u[1],u[0]])
    t=np.linspace(0,1,round(n*110));q=t*2*np.pi*n
    p=[x,y]+t[:,None]*d+radius*np.outer(np.sin(q),v)+3*np.outer(np.cos(q),u)
    h=7*u+2.5*np.outer(np.sin(q+.9),v)
    polys=np.stack([(p-h)[:-1],(p+h)[:-1],(p+h)[1:],(p-h)[1:]],1)
    shade=np.clip(.60+.40*np.sin(q+.25)+.22*np.cos(q*2+.7),.12,1)
    cs=[]
    for i,lum in enumerate(shade[:-1]):
        tint=marks.get(int(t[i]*n*2))
        cs.append(np.full(3,lum) if tint is None else np.clip(np.array(to_rgb(tint))*(.55+.7*lum)+max(0,lum-.72),0,1))
    order=np.argsort(-np.cos(q[:-1]))
    a.add_collection(PolyCollection(polys[order],fc=np.array(cs)[order],ec='face',lw=.22*s,zorder=4))
def arrow(x,y,X,Y,c='#e4e4e4'):
    d=np.array([X-x,Y-y]);u=d/np.linalg.norm(d);v=np.array([-u[1],u[0]])
    p=np.array([x,y]);t=np.array([X,Y])
    a.add_patch(Polygon([p-6*v,t-15*u-6*v,t-15*u-10*v,t,t-15*u+10*v,t-15*u+6*v,p+6*v],fc=c,ec='#777777',lw=.55*s))
for y,t in [(585,'模块甲'),(776,'长链模块乙'),(1045,'调节模块丙'),(1281,'组合模块丁')]:txt(174,y,t)
chain([(167,618),(123,616),(120,635),(144,649),(141,689),(175,706)],B)
chain([(155,618),(223,642),(284,684),(269,705),(222,699)])
arrow(145,694,207,719);arrow(144,673,234,710,'#fafafa');arrow(254,682,150,643);arrow(155,620,272,673,'#bababa')
coil(166,614,254,704,3.7,{1:B})
chain([(4,840),(18,835),(18,864),(217,961),(354,1004),(364,986),(324,967),(298,939)],B)
coil(21,858,345,1006,9.4,{2:B,3:R,4:R,8:R,10:B})
coil(159,890,306,964,4.4)
coil(101,819,353,957,7.8,{0:R,1:O,14:B,15:B})
chain([(155,1248),(178,1216),(170,1146),(150,1100),(178,1066),(208,1098),(236,1083),(225,1120),(271,1134),(239,1215),(252,1261),(220,1251),(204,1215)],O)
coil(175,1070,221,1119,1.7,{0:O});coil(178,1139,178,1212,2.3);coil(260,1129,254,1214,2.8)
arrow(200,1229,227,1117);arrow(208,1229,236,1139,R);arrow(245,1142,218,1234,'#fafafa');arrow(209,1196,217,1172,O)
chain([(344,1430),(269,1409),(267,1309),(245,1358),(143,1330),(128,1408),(78,1356),(42,1455),(111,1505),(155,1471),(215,1531),(264,1503),(267,1545),(223,1553)])
for k in range(5):arrow(150+k*23,1494,145+k*26,1373,['#eeeeee','#aaa',R,'#eee','#bcbcbc'][k])
coil(76,1381,62,1459,2.5);coil(89,1479,138,1455,2);coil(140,1360,205,1406,3);coil(264,1480,248,1411,2.7);coil(126,1398,179,1468,2.6,{4:R})
for i,(x,y,X,Y,n) in enumerate([(76,1505,120,1385,4),(119,1470,171,1510,2),(147,1326,210,1416,3),(165,1366,94,1459,4),(80,1381,144,1447,2.6),(238,1399,268,1325,2.5),(307,1364,270,1449,3),(333,1434,295,1511,3),(228,1502,277,1470,2)]):
    coil(x,y,X,Y,n,{1:P} if i in [1,2,5] else {3:R} if i==4 else {},11)
# 箱须和抖动观测。每组用五数概括约束分布。
axes(1647,969,507,504,[(1774,'内部'),(2027,'表层')],[(1496-504*t,f'{t:.1f}') for t in [.2,.4,.6,.8,1]],'保留程度')
stats=[[992,1081,1174,1257,1450],[992,1072,1144,1221,1444],[992,1054,1129,1219,1345],[992,1028,1105,1199,1404],[1085,1212,1263,1296,1422],[1069,1192,1245,1273,1396],[1049,1187,1246,1280,1405],[992,1163,1243,1279,1431]]
for i,(hi,q3,med,q1,lo) in enumerate(stats):
    x=1697.5+50.75*i+50.75*(i>=4);n=[520,2500,390,230,750,3400,410,215][i%8]
    prob=rng.random(n)
    y=np.interp(prob,[0,.035,.25,.5,.75,.965,1],[990,hi,q3,med,q1,(q1+lo)/2,lo])
    dot(x+rng.uniform(-6,6,n),y,[B,G,O,R][i%4],9,.49)
    dark='#404040'
    box(x-24.8,q3,49.6,q1-q3,dark,4,z=6)
    for v,end in [(hi,q3),(lo,q1)]:
        line([x,x],[v,end],dark,4,6);line([x-12,x+12],[v,v],dark,4,6)
    line([x-24,x+24],[med,med],dark,4,6)
for x,t in zip([1693,1748,1803,1940,1995,2050],['****','*','不显著','****','不显著','不显著']):
    line([x,x,x+49,x+49],[955,946,946,955],'#333333',3.4)
    txt(x+24,925,t,16 if t=='不显著' else 24)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='white')
plt.close(fig)

