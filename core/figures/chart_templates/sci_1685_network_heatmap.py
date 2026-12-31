# -*- coding: utf-8 -*-
"""三类系统映射、训练与关联矩阵。数值为据图估读的示例。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, Circle, Ellipse, Rectangle, Wedge, PathPatch, FancyArrowPatch
from matplotlib.path import Path as Curve
from matplotlib.colors import to_rgb

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
base = ['#640000','#317db1','#987372','#008200','#ff00f5','#ff791c','#008386','#ef5826','#409a7a','#9f009f','#a8babe','#9c9dec','#a0d3aa','#a8cecf','#abce92','#ffbdb4','#ff8980','#ff403e','#ab9ad0','#065bdf','#01c501','#0000ff','#b6159f','#808000']
pal = list(get_palette("auto")) if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS") else base
C = [pal[i%len(pal)] for i in range(len(base))]
fig = plt.figure(figsize=(12,2279/144))
ax = fig.add_axes([0,0,1,1], xlim=(0,1728),ylim=(2279,0))
ax.axis("off")
K='black'
def label(x,y,s,h=25,c=K,rot=0,align='center',bold=False):
    ax.text(x,y,s,fontsize=h/2,color=c,rotation=rot,ha=align,va='center',fontweight='bold' if bold else 'normal',linespacing=1.15,zorder=9)
def line(p,c=K,w=2,ls='-',**kw):
    ax.plot(*zip(*p),color=c,lw=w/2,ls=ls,zorder=2,**kw)
def shape(p,fill='none',c=K,w=2,alpha=1):
    ax.add_patch(Polygon(p,fc=fill,ec=c,lw=w/2,alpha=alpha,zorder=2))
def oval(x,y,a,b,fill='none',c=K,w=2):
    ax.add_patch(Ellipse((x,y),2*a,2*b,fc=fill,ec=c,lw=w/2,zorder=2))
def path(p,c=K,w=2,arrow=False,ls='-',fill='none'):
    q=Curve(p,[1]+[4]*(len(p)-1))
    if arrow:
        ax.add_patch(FancyArrowPatch(path=q,arrowstyle='-|>',fc=c,ec=c,lw=1.1,mutation_scale=12,zorder=2))
    else:
        ax.add_patch(PathPatch(q,fc=fill,ec=c,lw=w/2,ls=ls,zorder=2))
def arrow(a,b,c=K,w=2):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='Simple,head_length=6,head_width=5,tail_width=1.1',mutation_scale=w/2,color=c,lw=0,shrinkA=0,shrinkB=0,zorder=2))
def dashed(a,b):
    t=np.array(b)-np.array(a)
    p=np.array(b)-t*11/np.linalg.norm(t)
    line([a,p],'gray',2.3,(0,(3.5,3.5)))
    arrow(p,b,'gray')
# 三种通用图形分别表示模块、传感器和分支网。
def icon(i,x,y,r,c):
    if i==0:
        t=np.linspace(0,np.pi*2,151)
        u=1+.065*np.cos(t*10)
        line(np.c_[x+r*u*np.cos(t),y+.76*r*u*np.sin(t)],c,r*.082)
        for j in range(6):
            a=j*np.pi/3
            t=np.linspace(a-.5,a+1.65,25)
            line(np.c_[x+r*(.47*np.cos(a)+.25*np.cos(t)),y+.76*r*(.47*np.sin(a)+.25*np.sin(t))],c,r*.078)
        oval(x,y,r*.17,r*.13,'none',c,r*.07)
        line([(x+r*.11,y+r*.74),(x+r*.18,y+r*.95),(x+r*.32,y+r*.95),(x+r*.28,y+r*.75)],c,r*.08)
    elif i==1:
        for s in [-1,1]:
            path([(x-r,y),(x-.52*r,y+s*.8*r),(x+.52*r,y+s*.8*r),(x+r,y)],c,.085*r)
        oval(x,y,.52*r,.52*r,'none',c,.08*r)
        oval(x,y,.31*r,.31*r,c,c,0)
        oval(x-.2*r,y-.2*r,.1*r,.1*r,'white','none',0)
        for a in np.linspace(-1.15,1.15,5):
            line([(x+r*m*np.sin(a),y-.8*r*m*np.cos(a)) for m in [.9,1.23]],c,.08*r)
    else:
        for a in np.linspace(-.35,3.6,7):
            d=np.array([np.cos(a),-np.sin(a)])
            v=np.array([-d[1],d[0]])
            start=np.array([x,y])+r*(.36*d+[0,.14])
            line([start,start+r*.28*d+r*.07*v,start+r*.64*d],c,.056*r)
            for k in [0,.22]:
                for s in [-1,1]:
                    p=start+r*(.15+k)*d
                    line([p,p+r*(.14*d+s*.12*v),p+r*(.28*d+s*.14*v)],c,.049*r)
        oval(x,y+.28*r,.46*r,.5*r,'none',c,.056*r)
        for j in [-.16,0,.16]:
            line([(x+r*j,y+.76*r),(x+r*j,y+1.05*r)],c,.05*r)
for x,y,s in [(42,16,'a'),(902,15,'b'),(77,1024,'c'),(914,1021,'d'),(21,1565,'e')]:
    label(x,y,s,38,bold=True)
label(165,81,'一对多映射\n（与基准组对照）',24)
label(52,423,'无任一类别异常记录',26,rot=90)
label(209,706,'基准',21,rot=53)
label(271,770,'全类别组',22,rot=53)
line([(202,141),(392,426),(394,522),(136,870)],'gray',4.3,(0,(2,2)))
for a,b,n in [((267,309),(396,220),10),((267,309),(417,258),10),((310,483),(444,454),11),((310,483),(443,509),11),((268,633),(403,668),12),((268,633),(371,724),12)]:
    arrow(a,b,C[n],7.3)
for x,y in [(111,147),(175,183),(109,258),(194,264),(120,352),(191,339),(268,332),(106,440),(192,433),(280,423),(109,523),(182,516),(264,508),(116,620),(187,597),(258,584),(127,708)]:
    for j in [0,1]:
        a=x+34*j
        oval(a,y,6,6,'white',K,2.3)
        m=3*j
        p=[(-8,17),(-8-m,42),(-3,42),(-3,64),(0,66),(3,64),(3,42),(8+m,42),(8,17),(10+m,35),(14+m,34),(13,12),(10,9),(-10,9),(-13,12),(-14-m,34),(-10-m,35),(-8,17)]
        # 双腿分开绘制
        p[2:7]=[(-7,42),(-7,64),(-4,66),(0,64),(0,37),(0,64),(4,66),(7,64),(7,42)]
        line(np.array(p)+[a,y],K,2.2,solid_joinstyle='round')
for i,x,y,s in [(0,546,39,'类别 01、02'),(1,533,347,'类别 03—08'),(2,635,710,'类别 09')]:
    label(x,y,s)
for i,r,groups in [
(0,34,[(0,[(414,95),(395,144)]),(1,[(514,88),(484,152),(452,203)]),(2,[(630,91),(597,144)]),(3,[(658,166),(630,219),(718,221),(688,278)]),(5,[(604,273),(547,301)]),(4,[(541,180),(500,246),(561,233)])]),
(1,36,[(6,[(524,398),(469,440),(549,447),(493,487)]),(2,[(634,439),(628,490)]),(7,[(448,541),(532,541),(614,547),(474,594),(565,594)])]),
(2,32,[(8,[(440,671),(500,693),(401,744),(459,778),(524,760),(388,811),(425,845)]),(9,[(601,772),(662,765),(521,830),(603,840),(666,822),(460,905),(536,903),(624,912)])])]:
    for j,pts in groups:
        for x,y in pts: icon(i,x,y,r,C[j])
for a,b in [((698,176),(958,94)),((640,525),(736,508)),((697,815),(972,828))]: dashed(a,b)
label(351,265,'…',23,rot=-55)
label(378,480,'…',23,rot=-86)
# 透视投影散点
rng=np.random.default_rng(8587)
for j,(p,x,y) in enumerate([([(938,30),(1074,35),(1100,192),(961,190),(963,103),(1036,104)],1001,157), ([(735,416),(809,418),(852,441),(817,550),(728,553),(741,495)],770,471), ([(970,765),(1055,765),(1101,815),(1060,905),(962,908),(977,832)],1007,858)]):
    a,b,d,e,f,g=p
    for pts,col in [([a,b,g,f],'#a3a3cd'),([f,g,d,e],'#bcbce7'),([b,d,g],'#9999bc')] if j==0 else [([a,b,(1040,832) if j==2 else (799,495),g],'#bdbdfa'),([g,(1040,832) if j==2 else (799,495),e,f],'#aaaae0'),([b,d,e,(1040,832) if j==2 else (799,495)],'#9999bc')]:
        shape(pts,col,'none')
    line([(x,a[1]+8),(x,e[1]+3)],'#444455',.45)
    line([(x-49,y+31),(x+50,y+31)],'#444455',.45)
    for n,dy,co in [(260,-35,C[1]),(280,-19,'#77ce35'),(270,0,C[22]),(240,9,'#f77371'),(690,8,K)]:
        u,v=np.clip(rng.standard_normal((2,n)),-2.6,2.6)
        xx=x+u*(21 if j==0 else 15)+dy*.3
        yy=y+dy+v*14+u*2
        keep=(yy>min(a[1],b[1]))&(yy<e[1])
        ax.scatter(xx[keep],yy[keep],s=1.4 if j==0 else .63,facecolor=co,edgecolor=K,lw=.14,zorder=3)
label(1012,15,'模块一特征')
label(799,371,'模块二特征')
label(1163,885,'模块三特征')
for a,b in [((880,475),(983,223)),((880,475),(982,741)),((1179,468),(1076,215)),((1179,468),(1078,733))]:
    arrow(a,b); arrow(b,a)
label(932,414,'组内关联\n代理关联\n全局关联\n后续分析',21,align='left')
for p in [[(1108,126),(1270,161),(1391,208),(1420,269),(1442,313),(1453,342),(1471,375)],[(880,476),(1089,603),(1348,642),(1452,490)],[(1105,780),(1210,759),(1380,716),(1418,633),(1437,596),(1450,562),(1468,531)]]:
    path(p,arrow=True)
for s in [-1,1]:
    path([(1179,468),(1251,468+s*16),(1265,468+s*90),(1423,468+s*7)],arrow=True)
label(1276,148,'6 项模块一特征或综合评分',21,rot=-21)
label(1254,612,'3 项模块二特征或综合评分',21)
label(1274,764,'2 项模块三特征或综合评分',21,rot=23)
def wave(x,y,w,c,angle=0):
    t=np.linspace(-1,1,60)
    for s in [-1,1]:
        line(np.c_[x+w*t/2,y+s*w*.082*np.sin(t*5)],c,w*.05)
    for k in np.linspace(-.85,.85,7):
        line([(x+w*k/2,y+s*w*.082*np.sin(k*5)) for s in [-1,1]],c,w*.04)
def screen(x,y,w,c):
    for a,b,u,v in [(-.5,-.29,1,.59),(-.23,.38,.46,.06),(-.35,-.14,.51,.29)]:
        ax.add_patch(Rectangle((x+a*w,y+b*w),u*w,v*w,lw=.65,ec=c,fc='none',zorder=2))
    for i in range(5):
        line([(x+(.1*i-.3)*w,y+.12*w),(x+(.1*i-.3)*w,y-.09*w)],c,w*.047)
    for i in [-1,1]:
        oval(x+.33*w,y+i*.1*w,.047*w,.047*w,'none',c,1.6)
    wave(x-.18*w,y-.35*w,.57*w,c)
t=np.linspace(0,1,100)
for j in range(2):
    for s in [-1,1]:
        line(np.c_[1000+52*t if j==0 else 1072+s*5*np.sin(7*t),532-51*t-9*np.cos(t*5)+s*4*np.sin(25*t) if j==0 else 474+58*t],C[21+j],3)
screen(1121,502,63,C[23])
for j in [-1,0,1]:
    x,y=1264,469+26*j
    shape([(x-8,y-8),(x+8,y-8),(x+8,y+8),(x-8,y+8)],'white',K,1.4)
    path([(1272,y),(1292,y),(1275,469),(1297,469)],K,1.2)
    line([(1259,y-5),(1269,y),(1259,y+5),(1259,y-5)],K,1)
    line([(1297,469),(1321,469+14*j)],K,1)
    oval(1321,469+14*j,4,4,'white',K,1.3)
oval(1297,469,4,4,'white',K,1.3)
label(1365,469,'预测',21)
shape([(1432,443),(1450,420),(1508,420),(1527,443),(1520,474),(1479,510),(1439,474)],'none',K,3)
line([(1438,465),(1458,465),(1464,478),(1494,451),(1500,465),(1522,465)],K,3)
for x,y in [(1469,455),(1491,474)]: oval(x,y,6,6,'none',K,3)
label(1699,391,'异常事件发生率\n历史配置记录\n失效率',21,align='right')
label(1699,457,'系统状态演变\n与方案验证',21,align='right')
# 编码与重建层，按中心、宽、高和斜率绘制。
def layer(x,y,w,h,s):
    a=np.array([[x-w/2,y-s*w/8-h/2],[x+w/2,y+s*w/8-h/2],[x+w/2,y+s*w/8+h/2],[x-w/2,y-s*w/8+h/2]])
    b=a+[s*10,-17]
    for p in [b,[b[0],b[1],a[1],a[0]],[a[1],b[1],b[2],a[2]],a]:
        shape(p,'#f2f2f2',K,.95,.51)
    q=a.copy()
    q[:2,1]+=h*.44
    q[2:,1]-=h*.44
    shape([*q[:2],q[1]+[s*4,-4],q[0]+[s*4,-4]],'#b8e8ff','#304352',.8,.5)
    shape(q,'#addcf5','#304352',.8,.55)
    return q
for seq,s in [([(132,1160,11,102),(180,1168,44,76),(249,1184,53,63),(325,1202,57,49),(401,1223,57,49)],1), ([(163,1480,57,48),(239,1459,57,49),(315,1440,53,62),(384,1424,44,76),(432,1416,11,102)],-1), ([(516,1299,57,45),(593,1280,57,45),(668,1262,53,58),(737,1247,44,71),(786,1240,11,95)],-1)]:
    last=None
    for vals in seq:
        q=layer(*vals,s)
        if last is not None:
            shape([last[1],last[2],q[0],q[3]],'#f6a99e',K,.9,.5)
        last=q
for x,y in [(103,1069),(463,1124),(462,1315),(806,1165)]:
    line([(x+1,y),(x,y+144)],K,4)
for x,y,txt in [(84,1151,'x'),(94,1486,'z'),(466,1298,'x'),(823,1237,"y'"),(565,1090,"y' = f(x,z)")]:
    label(x,y,'$'+txt+'$',28)
# 数据源及验证分组
for y,j,txt in [(1009,13,'数据集甲\n训练集'),(1275,14,'数据集甲\n测试集')]:
    oval(1044,y+153,86,23,C[j])
    shape([(958,y),(1130,y),(1130,y+153),(958,y+153)],C[j],'none')
    for x in [958,1130]:line([(x,y),(x,y+153)],K,2.3)
    oval(1044,y,86,23,C[j])
    label(1043,y+51,txt,23)
    wave(1010,y+99,65,K)
    screen(1078,y+103,50,K)
    for i in range(3): icon(i,[988,1046,1101][i],y+151,[21,24,21][i],K)
dashed((1042,1185),(1042,1297))
dashed((1042,1185),(1255,1374))
path([(1125,1007),(1195,944),(1262,1009),(1321,1056)],'gray',2.2,ls=(0,(3.5,3.5)))
arrow((1318,1053),(1330,1063),'gray')
for j,x in enumerate([1317,1474,1630]):
    if j: dashed((1218,985),(x,1067))
    shape([(x-62,1068),(x+62,1068),(x+62,1193),(x-62,1193)],C[15+j])
    label(x,1101,['数据集乙','数据集丙','数据集丁'][j],24)
    icon(0,x-31,1163,21,K)
screen(1342,1159,50,K)
wave(1655,1165,65,K)
label(1387,1211,'连续状态变化',21)
t=np.linspace(0,1,155)
u=1255+431*t
v=1220+17*t+30*np.sin(2*np.pi*t)
for i in range(len(t)-1):
    shape([(u[i],v[i]),(u[i+1],v[i+1]),(u[i+1],1220+17*t[i+1]),(u[i],1220+17*t[i])],np.array(to_rgb(C[15]))*(1-t[i])+np.array(to_rgb(C[17]))*t[i],'none')
line(np.c_[u,v],K,5)
arrow((1680,1234),(1695,1242),K,3)
for j,x in enumerate([1516,1600]):
    wave(x,1267,59,C[19+j])
    label(x,1290,['来源甲','来源乙'][j],21)
shape([(1255,1373),(1286,1311),(1662,1311),(1693,1373),(1662,1436),(1286,1436)],C[18])
label(1474,1371,'数据集丁后续采样')
icon(0,1307,1410,21,K)
wave(1371,1411,65,K)
line([(964,1475),(1688,1475)])
label(1326,1497,'多源联合研究')
# 每行四组参数，每组五项，数值按扇区占比估读（百分数）
values=[
[[50,37,38,37,42, 28,39,39,42,37, 27,43,40,41,37, 29,37,31,36,33],
 [28,27,28,53,50, 61,63,47,48,42, 69,62,46,42,40, 48,41,42,40,39],
 [38,37,37,46,52, 68,58,57,60,49, 65,63,60,53,48, 50,48,48,48,43],
 [44,45,45,45,46, 68,63,68,65,59, 61,59,59,57,52, 51,52,50,48,51],
 [50,50,51,51,48, 99,64,64,64,59, 63,61,56,58,56, 53,50,48,49,50],
 [53,54,55,53,54, 69,65,63,60,60, 63,63,59,57,57, 53,54,52,51,51]],
[[61,76,91,82,94, 40,68,64,45,60, 54,54,44,47,44, 40,47,46,43,46],
 [39,42,46,99,51, 52,47,59,67,61, 55,55,51,60,65, 56,59,55,63,65],
 [47,43,49,51,88, 56,61,56,64,64, 65,64,61,64,65, 69,69,69,68,71],
 [56,59,56,56,57, 69,65,64,64,71, 75,68,71,66,71, 79,79,77,77,75],
 [61,62,61,62,59, 74,69,69,65,65, 81,79,72,69,72, 86,89,83,79,78],
 [65,65,65,64,65, 78,71,74,70,70, 85,81,78,75,72, 93,98,89,84,81]],
[[85,99,85,81,76, 58,85,84,84,67, 48,68,73,71,64, 59,69,53,64,58],
 [85,85,81,80,77, 53,59,78,81,74, 48,56,66,64,68, 57,55,53,64,58],
 [68,69,71,74,62, 45,47,47,51,58, 45,43,45,53,56, 43,43,42,50,51],
 [49,46,50,55,57, 42,45,42,47,58, 39,38,42,45,52, 41,38,39,41,47],
 [33,40,39,43,53, 42,47,42,44,52, 42,41,42,42,51, 46,40,37,39,44],
 [34,37,45,46,52, 48,47,45,43,47, 43,45,45,45,53, 50,47,44,38,42]]]
line([(52,1578),(124,1666)])
label(85,1581,'$λ$',29)
xx=[124,371,619,867,1123,1377]
for j,x in enumerate(xx):
    label(x+116,1576,'$k$='+str(j+2),25)
    for i,t in enumerate(['0.05','0.20','0.40','0.80','1.60']):
        label(x+23+46*i,1629,t,21,rot=90)
for i,y in enumerate([1666,1879,2084]):
    cm=plt.get_cmap(os.getenv('NMA_FIG_CMAP') or ['YlOrBr','RdBu','Purples'][i])
    icon(i,33,y+92,28,[C[5],C[1],'#6248b7'][i])
    for l,v in enumerate(['0.2','2.0','4.0','8.0']): label(112,y+23+46*l,v,21,align='right')
    for j,x in enumerate(xx):
        for a in range(6):line([(x+46*a,y),(x+46*a,y+184)],'#bbbbbb',1.4)
        for b in range(5):line([(x,y+b*46),(x+230,y+b*46)],'#bbbbbb',1.4)
        for n,val in enumerate(values[i][j]):
            X,Y=x+23+n%5*46,y+23+n//5*46
            col=cm(np.clip((val-10)/88 if i!=1 else (val-4)/91,0,1))
            oval(X,Y,19.6,19.6,'white',col,.98)
            ax.add_patch(Wedge((X,Y),19.6,-90,-90+3.6*val,facecolor=col,edgecolor=K,lw=.66,zorder=3))
            if val==99:ax.add_patch(Rectangle((X-23,Y-23),46,46,fc='none',ec='red',lw=1.7,zorder=4))
    for m in range(128):
        ax.add_patch(Rectangle((1610,y+184*m/128),7,1.6,fc=cm(1-m/127),ec='none',zorder=2))
    ax.add_patch(Rectangle((1610,y),7,184,fc='none',ec=K,lw=.7,zorder=3))
    for k,t in enumerate([['0.24','0.33','0.5'][i],'0']):
        line([(1617,y+184*k),(1626,y+184*k)],K,1.5)
        label(1640,y+184*k+(5 if k==0 else -5),t,21,align='left')
label(1711,1972,'$R$ 指标相关性',24,rot=-90)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


