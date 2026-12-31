# -*- coding: utf-8 -*-
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Polygon, Rectangle
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
base = ['#949494','#000000','#ff7000','#ff0000','#000099']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette=list(get_palette("auto"))
    base=[palette[i%len(palette)] for i in range(5)]
elif os.getenv("NMA_FIG_CMAP"):
    base=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,5))
gray,black,orange,red,blue=base
fig=plt.figure(figsize=(18.64,14.38),dpi=100)
a=fig.add_axes([0,0,1,1],xlim=(0,1864),ylim=(1438,0))
a.axis("off")
def line(x,y,c='k',w=2.15,**kw):
    a.plot(x,y,color=c,lw=w*.72,solid_capstyle='butt',**kw)
def chain(*p,w=2.15):
    line(*zip(*p),w=w)
def label(x,y,s,size=28,c='k',rot=0,ha='center',**kw):
    a.text(x,y,s,fontsize=size*.72,color=c,rotation=rot,ha=ha,va='center',zorder=6,**kw)
def atom(x,y,s):
    label(x,y,s,24,bbox=dict(facecolor='white',edgecolor='none',pad=.05))
def ring(p,color,edges,heavy=()):
    v=np.array(p)
    a.add_patch(Polygon(v,fc=matplotlib.colors.to_rgba(color,.32),ec='k',lw=1.5))
    inner=v*.79+v.mean(0)*.21
    for k in edges:
        chain(inner[k],inner[(k+1)%len(v)])
    for k in heavy:
        chain(v[k],v[(k+1)%len(v)],w=5)
def hexagon(x,y,col,edges=(0,2,4)):
    ring([(x,y-33),(x+29,y-16),(x+29,y+17),(x,y+34),(x-29,y+17),(x-29,y-16)],col,edges)
for x,y,s in [(0,17,'a'),(0,724,'b'),(550,724,'c'),(1184,17,'d')]:
    label(x,y,s,33,ha='left',weight='black',family='DejaVu Sans')
label(254,18,'共轭均聚物')
label(826,30,'自旋 1/2 自由基发光体')
for dx in [0,172]:
    ring([(155+dx,121),(165+dx,89),(199+dx,88),(210+dx,121),(183+dx,141)],'#bdbdbd',[0,2])
    atom(183+dx,141,'S')
    chain((165+dx,89),(155+dx,76))
    label(154+dx,57,r'$\mathrm{C_6H_{13}}$',27)
ring([(242,130),(269,112),(296,130),(286,162),(253,162)],'#bdbdbd',[2,4])
atom(269,112,'S')
for p,q in [((123,133),(155,121)),((210,121),(242,130)),((296,130),(327,121)),((382,121),(415,128)),((253,162),(243,176))]:
    chain(p,q)
chain((146,79),(140,79),(140,162),(146,162))
chain((391,76),(397,76),(397,158),(391,158))
label(409,157,'$n$',26)
label(236,195,r'$\mathrm{C_6H_{13}}$',27)
label(255,235,'材料甲',28,red)
label(254,265,r'$\Phi$ = 4%，低能隙')
label(230,319,'激光染料')
for x,y,e in [(190,501,[1,3,5]),(248,501,[0]),(306,501,[0,2]),(248,380,[1,3,5])]:
    hexagon(x,y,'#494949',e)
chain((248,414),(248,468))
chain((219,397),(190,414),(160,398),(132,414),(102,397))
for x in [187,193]:
    chain((x,412),(x,436))
chain((73,535),(103,518),(131,534),(161,518))
chain((334,518),(363,535),(392,518),(422,535))
chain((340,514),(356,523))
chain((334,485),(364,467))
chain((364,535),(364,558))
for x,y,s in [(160,397,'O'),(190,448,'O'),(248,535,'O'),(131,545,'N\nH'),(364,534,'N'),(364,569,'H'),(318,574,'Cl'),(363,505,r'$\oplus$'),(339,551,r'$\ominus$')]:
    label(x,y,s,23,linespacing=.94,bbox=dict(facecolor='white',edgecolor='none',pad=0))
label(243,614,'激光染料（材料乙）',28,blue)
label(237,646,r'$\Phi$ = 95%，高能隙')
def radical(dx,col):
    def poly(v,e,h=()):
        ring([(x+dx,y) for x,y in v],col,e,h)
    def bond(*v,w=2.15):
        chain(*[(x+dx,y) for x,y in v],w=w)
    poly([(562,112),(584,106),(614,122),(621,145),(598,151),(569,134)],[1,3,5],[0,1,2])
    poly([(697,145),(703,122),(731,105),(754,110),(749,132),(720,150)],[0,2,4],[3,4,5])
    poly([(645,233),(661,216),(677,233),(677,266),(661,283),(645,266)],[1,3,5],[4,5,0])
    for x,y,u,v,w in [(562,112,542,101,2),(598,151,600,170,2),(614,122,633,113,5),(703,122,681,117,2),(754,110,773,98,2),(720,150,719,172,5),(645,233,630,219,5),(677,233,691,209,2)]:
        bond((x,y),(u,v),w=w)
    bond((621,145),(659,167),(697,145))
    bond((660,167),(661,216))
    atom(659+dx,167,'C')
    label(646+dx,179,r'$\cdot$',31)
    for x,y in [(529,96),(643,103),(601,183),(673,105),(785,95),(722,185),(623,208),(695,197)]:
        atom(x+dx,y,'Cl')
    bond((661,283),(662,317))
    hexagon(662+dx,350,col,[1,3,5])
    poly([(634,367),(662,383),(655,416),(623,420),(609,390)],[])
    poly([(609,390),(623,420),(604,447),(572,444),(558,414),(577,387)],[0,2,4])
    bond((655,416),(679,439))
    atom(655+dx,415,'N')
    poly([(679,439),(711,435),(733,454),(723,479),(690,484),(667,464)],[1,3,5],[3,4,5])
    if not dx:
        poly([(733,454),(765,449),(788,469),(777,494),(744,499),(723,479)],[1,3],[3,4])
    label(661+dx,539,'材料丙' if not dx else '材料丁',28,red)
    label(661+dx,574,r'$\Phi$ = '+('86%' if not dx else '60%'))
    label(655+dx,609,'低能隙')
radical(0,orange)
radical(336,red)
rng=np.random.default_rng(8723)
def profile(x,k):
    return PchipInterpolator(*zip(*k))(x)
def spectrum(x,y,h,col,alpha=.31,w=2.4):
    a.fill_between(x,y,y-h,color=col,alpha=alpha,lw=0,zorder=1)
    line(x,y-h,col,w)
def frame(x,y,r,b):
    a.add_patch(Rectangle((x,y),r-x,b-y,fill=False,ec='k',lw=1.8,zorder=4))
names=['材料甲','材料乙','材料丙','材料丁']
cols=[gray,black,orange,red]
x=np.linspace(50,489,900)
curves=[
[(50,147),(60,72),(72,34),(89,26),(114,30),(153,44),(183,69),(216,109),(257,145),(286,148),(324,105),(343,92),(374,25),(393,6),(439,0),(489,0)],
[(50,5),(64,9),(75,15),(92,4),(180,2),(212,11),(240,44),(251,54),(261,77),(281,154),(310,11),(330,1),(489,0)],
[(50,88),(72,103),(88,158),(108,82),(118,77),(132,79),(158,58),(171,51),(200,27),(244,10),(329,19),(455,1),(489,1)],
[(50,66),(62,71),(78,91),(88,106),(102,157),(124,80),(144,83),(169,60),(180,54),(213,21),(252,10),(335,19),(450,1),(489,1)]]
for i,(y,k) in enumerate(zip([869,1028,1189,1347],curves)):
    h=profile(x,k)+rng.normal(size=x.size)*(.92*np.exp(-(x-50)/110) if i==1 else .1)
    spectrum(x,y,h,cols[i])
    label(474,y-136,names[i],27,[red,blue,red,red][i],ha='right')
a.add_patch(Rectangle((256,710),100,637,fc='#704d55',alpha=.24,zorder=1.2))
for y,s in [(844,r'$\pi\ \rightarrow\ \pi^{*}$'),(1000,r'$\pi\rightarrow\pi^{*}$'),(1140,'电荷转移'),(1300,'电荷转移')]:
    label(305,y,s,24 if y>1100 else 29)
frame(49.5,710,489.5,1347)
for v in range(350,751,50):
    xx=60+(v-350)*1.072
    line([xx]*2,[1347,1356])
    if v%100==50: label(xx,1377,str(v))
label(270,1420,'波长（纳米）')
label(15,1028,'吸光度（任意单位）',27,'k',90)
frame(597,710,1155,1347)
for y in [866,1027,1187]:
    line([597,1155],[y,y],'k',2.6)
for v in (100,500,1000,1500):
    xx=597+(v-100)*.349
    line([xx]*2,[1347,1357])
    label(xx,1378,f'{v:,}')
label(854,1420,'时间延迟（飞秒）')
label(556,1028,r'$\Delta T/T$',30,'k',90)
t=np.arange(0,558,.5)
for i,y in enumerate([790,952,1106,1262]):
    f=[8.05,8.8,51.2,51.2][i]
    noise=profile(t,list(zip(np.arange(0,570,4),rng.normal(size=143))))
    amp=np.exp(-t/[125,190,360,350][i])
    h=np.cos(2*np.pi*(t-6-5*i)/f)*amp*[58,31,57,47][i]
    h+=noise*(amp+.47)*[12,24,10,7][i]
    if i==1: h+=15*np.sin(t*.52)+9*np.cos(t*.12)
    if i==2: h+=np.sin(t*.22+2)*14+rng.normal(size=t.size)*amp*4
    if i==3: h=np.convolve(h+np.cos(t*.31)*9,np.hanning(15)/7,mode="same")
    line(597+t,y-np.clip(h,-74,76),("#686868" if i==0 and isinstance(gray,str) and gray=="#949494" else cols[i]),2.35)
    label(1142,[733,893,1050,1212][i],names[i],27,[red,blue,red,red][i],ha='right')
frame(1305.7,109.5,1862.5,1344)
line([1306,1862],[710,710])
for val in range(250,1501,250):
    xx=1358+(val-250)*.348
    for y in (109,710,1344):
        line([xx]*2,[y-7 if y==109 else y-5 if y==710 else y,y if y==109 else y+8])
    for y in [83,1374]: label(xx,y,f'{val:,}')
for y in [32,1419]: label(1572,y,r'振动频率（$\mathrm{cm}^{-1}$）')
for j in range(7):
    yy=168+73.2*j
    line([1306,1298 if j%2==0 else 1301],[yy]*2)
    if j%2==0: label(1295,yy,'$10^{'+str(10-5*j)+'}$',31,ha='right')
label(1194,399,r'非辐射跃迁速率（$\mathrm{s}^{-1}$，归一化）',27,'k',90)
label(1272,1027,r'$|\mathrm{FFT}|^2$',31,'k',90)
def peaks(x,p):
    return sum(h*np.exp(-.5*((x-u)/w)**2) for u,h,w in p)
x=np.arange(1306,1862.5,.25)
series=[
[(1478,5,3),(1523,16,2.5),(1651,3,3),(1674,3,3),(1691,3,3),(1749,22,2.4),(1772,131,3.5),(1773,18,8)],
[(1379,13,4),(1387,4,3),(1410,14,3),(1484,94,2.8),(1541,33,3),(1683,8,3),(1728,26,3.7),(1735,8,2.5),(1746.5,152,3),(1797.5,148,3),(1846.5,80,3)],
[(1314,8,4),(1349,157,3.4),(1369,22,3),(1399,9,3),(1413,12,3),(1436,9,4),(1505,7,4),(1808,3,6)],
[(1314,2,3),(1351,157,3.6),(1391,6,3),(1415,5,4),(1437,5,3),(1587,3,4)]]
for i,y in enumerate([865,1026,1186,1339]):
    noise=profile(x,list(zip(np.arange(1306,1871,6),rng.exponential(size=95))))
    h=peaks(x,series[i])+noise*[.42,1.15,.64,.53][i]
    spectrum(x,y,h,['#686868',black,orange,red][i])
    label(1591,[739,897,1052,1215][i],names[i],27,[red,blue,red,red][i])
top=[(1314,6,3),(1326,7,3),(1340,16,3),(1350.5,587,3.6),(1368,6,2),(1382,4,4),(1391,21,3),(1415,21,3.6),(1437,22,3),(1504,5,3),(1519,3,4),(1587,12,3.5),(1713,3,4),(1764,1.5,4)]
soft=0.64*np.asarray(matplotlib.colors.to_rgb(red))+.36
spectrum(x,710,4+peaks(x,top)+noise*.3,soft,.48)
xx=x[x>=1619]
spectrum(xx,643,peaks(xx,[(1619,11,5),(1640,10,4),(1657,3,5),(1677,27,3.4),(1712.5,129,3.5),(1745,15,8),(1765,53,3.3),(1812,25,3),(1824,7,3)])+noise[-len(xx):]*1.3,soft,.48)
label(1644,585,'×40')
label(1625,316,'材料丁',28,red)
for xx,yy,s,pos in [(1350.5,375,'228',1381),(1812,120,'1,560',1834)]:
    line([xx]*2,[113,708],'k',1.9,ls=(0,(2,1)))
    label(pos,423 if xx<1500 else 227,s+r' $\mathrm{cm}^{-1}$',28,'k',90)
    a.scatter(xx if xx>1500 else 1347,yy,s=155,fc='#00000022',ec='k',lw=1.3,zorder=4)
fit=[(1307,710),(1314,615),(1323,517),(1336,432),(1350,369),(1370,308),(1396,259),(1441,211),(1492,180),(1560,156),(1645,138),(1746,126),(1837,118)]
xx=np.linspace(1307,1837,800)
line(xx,profile(xx,fit),red,2.4)
pts=np.r_[1308,1314,1317,1318,1321,1323,1324,1325,1330,1335,1336,1338,1340,1341,1345,1348,1350,1354,1360,1365,1374,1380,1384,1389,1394,1397,np.arange(1412,1838,5)+rng.normal(size=86)*2]
a.scatter(pts,profile(pts,fit)+rng.normal(size=len(pts))*.9,s=65,fc='none',ec='k',lw=1.36,zorder=5)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

