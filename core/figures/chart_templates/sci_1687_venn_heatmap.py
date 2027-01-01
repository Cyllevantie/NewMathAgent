# -*- coding: utf-8 -*-
"""多阶段信号对照示意。各分布按图估读，供模板演示。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle, Ellipse, Wedge, FancyBboxPatch, Polygon
from matplotlib.colors import LinearSegmentedColormap, to_rgb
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
colors = ['#2b348f','#ef2023','#23ae44','#24aee4','#ffb12c','#8e9ccc','#e88f8f','#8bca8a','#55579d']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
B,R,G,C,O,V,P,L,D=colors
def scale(seq):
    name=os.getenv('NMA_FIG_CMAP','').strip()
    return plt.get_cmap(name) if name else LinearSegmentedColormap.from_list('s',seq)
heat=scale(['#24237d','#8587c0','#fafafa','#e99493','#cc2728'])
trend=scale(['#3049a3','#663e95','#e41150','#ee1b1b'])
rain=scale(['#474fa1','#8986b7','#60bc55','#ffed00','#ff9d1a','#e91b1b'])
prob=scale(['#6350a5','#8a46a0','#ea026b','#ed191a'])
rng=np.random.default_rng(8617)
fig=plt.figure(figsize=(18.92,26.99))
ax=fig.add_axes([0,0,1,1],xlim=(0,1892),ylim=(2699,0))
ax.axis('off')
def txt(x,y,s,n=19,c='k',a='center',rot=0,b=False):
    ax.text(x,y,str(s),fontsize=.72*n,ha=a,va='center',color=c,rotation=rot,weight='bold' if b else 'normal',linespacing=1.12,zorder=15)
def line(x,y,u,v,c='k',w=1,**kw):
    ax.plot([x,u],[y,v],color=c,lw=w*.72,solid_capstyle='butt',**kw)
def box(x,y,w,h,f='none',e='k',lw=1,r=0,**kw):
    args=dict(fc=f,ec=e,lw=lw*.72,**kw)
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',**args) if r else Rectangle((x,y),w,h,**args))
def dot(x,y,r,f,e='k',w=.6,**kw):
    ax.add_patch(Circle((x,y),r,fc=f,ec=e,lw=.72*w,**kw))
def arrow(x,y,u,v):
    ax.annotate('',(u,v),(x,y),arrowprops=dict(arrowstyle='->',lw=1.65,mutation_scale=12,shrinkA=0,shrinkB=0))
def ball(x,y,r,c):
    for t in np.linspace(1,.1,32):
        dot(x-.3*r*(1-t),y-.3*r*(1-t),r*t,1-(1-np.array(to_rgb(c)))*t**1.65,'none')
def bar(x,y,w,h,cm,labels,n=17,rev=False):
    z=np.linspace(0,1,100)[:,None]
    ax.pcolormesh([x,x+w],np.linspace(y,y+h,101),z if rev else 1-z,cmap=cm,shading='flat')
    for j,s in enumerate(labels):
        yy=y+j*h/(len(labels)-1)
        line(x+w,yy,x+w+3,yy)
        txt(x+w+9,yy,s,n,a='left')
for letter,(x,y) in zip('abcdefghijklm',[(0,15),(752,15),(0,381),(0,931),(402,931),(345,1288),(1104,935),(1113,1288),(0,1824),(420,1821),(351,2224),(1139,1739),(1201,2236)]):
    txt(x,y,letter,37,a='left',b=True)
# a 方向与反馈
arrow(98,25,577,25)
box(307,7,82,28,'white','none',zorder=4)
txt(347,20,'演变',22)
for i in range(480):
    t=i/480
    box(98+i,38,1.2,47*(1-t),np.array(to_rgb(B))*(1-t)**2+1-(1-t)**2,'none')
    box(98+i,85-47*t,1.2,47*t,np.array(to_rgb(R))*t*t+1-t*t,'none')
box(98,38,481,47,lw=1.5)
line(98,85,579,38,w=1.5)
txt(122,59,'初态',19,'white')
txt(551,63,'末态',19,'white')
box(82,94,262,233,'#f1f1f1','#cccccc',1,6)
txt(64,204,'反馈调节回路',21,rot=90)
for j,(x,y,c) in enumerate([(115,149,'#009952'),(264,149,O),(451,149,'#ff571c'),(600,149,R),(115,295,'#57595a'),(264,295,B)]):
    ball(x,y,30,c)
    line(x+16,y-24,x+28,y-36)
    txt(x+30,y-43,'态'+str(j+1),17,a='left')
for x,u in [(156,222),(344,409),(491,557)]:
    arrow(x,149,u,149)
    txt((x+u)/2,137,'驱动',16,R)
for p in [(112,257,112,193),(235,268,145,177),(264,190,264,253),(225,295,159,295)]: arrow(*p)
txt(99,222,'恢复',15,rot=90)
txt(197,212,'反馈调节',15,rot=-45)
txt(288,217,'输入',15,B)
txt(531,198,'不可逆状态转换',21)
# b 两条处理流程
def knot(x,y,col):
    t=np.linspace(0,2*np.pi,120)
    ax.plot(x+11*np.cos(3*t)+5*np.sin(7*t),y+11*np.sin(4*t)+5*np.cos(5*t),color=col,lw=4.1)
def unit(x,y,kind=0):
    if kind<2: knot(x,y,B)
    knot(x+33,y-14,R)
    knot(x+64,y+5,C)
    knot(x+26,y+24,G)
    for dx,dy,sg in [(45,-22,-1),(78,-2,-1),(41,30,1)]:
        line(x+dx,y+dy,x+dx+20,y+dy+sg*14)
        txt(x+dx+33,y+dy+sg*14,'端'+str(kind+1),12)
        if dy==30 or kind==0: ball(x+dx+58,y+dy+sg*14,6,L if kind==0 else P)
def sample(x,y):
    t=np.linspace(0,1,35)
    ax.plot(x+17+44*t,y+5+9*t-12*t*t+5*np.sin(4*t),lw=.9,color='#dc958c')
    for u,v,w,h in [(0,0,42,20),(-19,-2,21,13),(-14,-8,7,7)]:
        ax.add_patch(Ellipse((x+u,y+v),w,h,fc='#e8e2de',ec='#d9c5bb',lw=.4))
    dot(x-23,y-3,1,'k')
    for i in [-10,13]: line(x+i,y+6,x+i-5,y+14,'#db9482',2)
def peaks(x,y):
    line(x,y,x+83,y)
    line(x,y,x,y-60)
    for i,v in enumerate([24,12,43,32,8,22,16,30,15,26,35,8]):
        line(x+5+6.3*i,y,x+5+6.3*i,y-v,'#8188d3')
    txt(x-11,y-30,'强度',14,rot=90)
    txt(x+42,y+12,'比值',13)
def waves(x,y,c):
    for i in range(9):
        t=np.linspace(0,1,16)
        ax.plot(x+13*(i%3)+10*t,y+12*(i//3)+3*np.sin(6*t+i),lw=1.2,color=c)
def flow(x,u,y,a,b=''):
    arrow(x,y,u,y)
    txt((x+u)/2,y-17,a,18)
    if b: txt((x+u)/2,y+17,b,17)
for dy in (0,402):
    txt(1121,17+dy,('信号乙' if dy else '信号甲')+'的分离与富集流程',26)
    txt(898,53+dy,'基准组 / 对照组',20)
    for j,s in enumerate(['10 周','10 个月','18 个月']):
        txt(858,95+dy+j*34,s,21,a='right')
        sample(892,97+dy+j*34)
    txt(1011,86+dy,'目标模块\n独立提取',18)
    for i in range(42):
        t=np.linspace(0,6.29,45)
        a=rng.uniform(0,6.28)
        rr=rng.uniform(0,1)
        ax.plot(1010+26*np.cos(a)*rr+9*np.cos(t),135+dy+17*np.sin(a)*rr+8*np.sin(t),color='#edc1c2',lw=.7)
    line(961,144+dy,1012,108+dy,'#222',5)
    line(1012,108+dy,1012,160+dy,ls=':')
    flow(1049,1135,134+dy,'分解','试剂乙' if dy else '试剂甲')
    ball(1056,149+dy,8,P if dy else L)
    unit(1160,131+dy,int(bool(dy)))
    if dy:
        knot(1155,589,G)
        arrow(1163,579,1185,561)
    flow(1293,1449,133+dy,'预处理','去除杂质')
    unit(1481,131+dy,int(bool(dy)))
    ball(1448,69+dy,12,'#f7c9ca')
    line(1455,79+dy,1475,115+dy,'#aaa',3)
    flow(1602,1721,135+dy,'还原' if dy else '转换','二次标记' if dy else '标记物')
    unit(1722 if dy else 1750,131+dy,2)
def back(x,y,u,v):
    ax.plot([x,x,x-10,u+10,u,u],[y,y+17,y+26,y+26,y+35,v-5],'k',lw=1.6)
    arrow(u,v-10,u,v)
back(1808,192,954,247)
back(1767,599,956,655)
unit(889,299,2)
ball(1008,243,12,'#f6c7c7')
line(1008,255,1008,281,'#aaa',3)
txt(812,298,'高容量载体\n结合并捕获\n目标信号',18)
flow(1012,1116,306,'洗脱','缓冲液')
knot(1136,310,C)
flow(1181,1290,306,'分解')
waves(1299,291,C)
flow(1344,1442,306,'联用分析','识别')
peaks(1476,328)
txt(857,665,'耦合反应\n光解标记\n连接单元',18)
unit(893,710,2)
flow(1031,1188,715,'高容量载体','结合并捕获\n目标信号')
unit(1184,710,2)
line(1283,751,1317,759,'#777',2)
ball(1328,762,12,'#f6c7c7')
flow(1314,1408,715,'洗脱','光照')
knot(1432,711,G)
flow(1474,1575,715,'分解')
waves(1586,698,G)
flow(1636,1740,715,'联用分析','识别')
peaks(1771,737)
# c 分区环图
for y in range(399,875,7):
    for x,s in [(50,1),(70,-1)]:
        dot(x,y,2.5,'#8ca8cf','none')
        for d in [-2,2]:line(x,y,x+10*s,y+d,'#b9cff0')
for j in range(6):
    t=np.linspace(-1.3,1.3,80)
    ax.plot(144+j*15+47*np.cos(t),489+(52+4*j)*np.sin(t),lw=5,zorder=.5,color='#d9def2')
    ax.plot(588+(141+9*j)*np.cos(t+1.96),411+(142+10*j)*np.sin(t+1.96),zorder=.5,lw=4,color='#c6d2e9')
box(445,395,224,84,'#e2e6f5','none')
dot(599,446,38,'#b6c3e4','none')
for j in range(4):
    ax.add_patch(Ellipse((572,751),90-10*j,207-9*j,angle=37,fc='#fae2df',ec='#ecaaaa',lw=.7))
line(136,808,209,746,'#8cc6a7',4)
for x,y,s in [(206,424,'中转模块'),(386,423,'内部调节\n网络'),(577,440,'核心区'),(352,632,'缓冲区'),(174,715,'支撑结构'),(603,692,'能量模块')]:txt(x,y,s,18)
txt(13,577,'外部边界层',18,rot=90)
for i,(x,y) in enumerate([(60,532),(61,612),(165,473),(240,505),(355,487),(419,533),(533,494),(610,496),(313,677),(392,677),(121,772),(227,782),(598,744),(542,802)]):
    for j,r in enumerate([34.5,26,17]):
        a=([22,77,83,63,49,34,34][i//2] if i%2 else [126,116,110,123,132,123,116][i//2])-j*9
        dot(x,y,r,'#dddddd')
        ax.add_patch(Wedge((x,y),r,-90,-90+(a if i%2==0 else 28-j*5),fc=R,alpha=.75,ec='k',lw=.3))
        if i%2:ax.add_patch(Wedge((x,y),r,-62-j*5,2+j*8,fc='#29356b',alpha=.75,ec='k',lw=.3))
    txt(x,y+(-46 if i==0 else 44),'信号乙' if i%2 else '信号甲',16)
for x,s,c in [(102,'保持不变','#ddd'),(262,'上升',R),(398,'下降','#29356b')]:
    box(x,856,14,14,c,'k',1.6)
    txt(x+26,863,s,18,a='left')
# d i 热图，按分块均值和列间差异模拟
for second,y,rows,n in [(False,988,703,6),(True,1872,447,8)]:
    h=697 if not second else 711
    txt(157,y-60,'信号乙' if second else '信号甲',26)
    txt(157,y-24,'标准化信号强度',24)
    if not second:
        for j in range(n):box(2+j*51.5,979,51.5,3,heat(1-j/5),'none')
    z=np.empty((rows,n))
    for i in range(rows):
        t=i/rows
        if second:
            m=[-.55,-.8,-.43,-.62,.47,.37,.81,.52] if t<.264 else [.57,.49,.32,.66,-.62,-.42,-.76,-.61]
        else:
            m=[-.6,-.62,-.37,.72,.33,.53]
            m[[0,1,0,1,0,1,2,2,0,2,2,1,0,0][int(t*14)]]-=.43
            m[3+[0,1,2,0,2,0,2,2,0,1,2,0,2,1][int(t*14)]]+=.24
        if second and t>.264: m[4+int(t*20)%4]-=.5
        z[i]=rng.normal(m,.24)
    z=.79*(z-z.mean(axis=1,keepdims=True))/z.std(axis=1,keepdims=True)
    ax.pcolormesh(np.linspace(2,311,n+1),np.linspace(y,y+h,rows+1),z,cmap=heat,vmin=-1.5,vmax=1.5)
    bar(314,y-6 if not second else y+3,8,116,heat,[2,1,0,-1,-2] if second else [1.5,1,.5,0,-.5,-1,-1.5])
    line(2,y+h+7,152,y+h+7)
    line(157,y+h+7,310,y+h+7)
    txt(72,y+h+27,'10 周',26)
    txt(226,y+h+27,'18 个月',26)
# e j 重叠集合
for x,y,vals in [(647,1086,[120,150,361,83,341,339,1838]),(653,1984,[484,34,150,211,224,473,1041])]:
    for dx,dy,col in [(0,0,V),(80,0,P),(40,69,L)]:
        dot(x+dx,y+dy,80,col)
    for dx,dy,col in [(0,0,'#a95b76'),(0,69,'#4d9b7a'),(80,69,'#819552')]:
        a=np.arctan2(0 if not dy else -69,80 if not dy else dx-40)
        cx,cy=(x+dx,y) if dy else (x,y)
        if dy:a=np.arctan2(69,40-dx)
        t=np.linspace(a-np.pi/3,a+np.pi/3,60)
        xx=np.r_[cx+80*np.cos(t),cx+80*np.cos(a)-80*np.cos(t)]
        yy=np.r_[cy+80*np.sin(t),cy+80*np.sin(a)-80*np.sin(t)]
        ax.fill(xx,yy,fc=col,ec='k',lw=.3)
    verts=[]
    for a,b0,start in [(0,0,-0.01),(40,69,4*np.pi/3),(80,0,2*np.pi/3)]:
        t=np.linspace(start,start+np.pi/3,40)
        verts.extend(zip(x+a+80*np.cos(t),y+b0+80*np.sin(t)))
    # 三重相交区沿三段圆弧闭合
    pts=np.array(verts)
    pts=pts[np.argsort(np.arctan2(pts[:,1]-y-23,pts[:,0]-x-40))]
    ax.fill(*pts.T,fc='#627c45',ec='k',lw=.35)
    for (dx,dy),v in zip([(-38,-18),(40,-34),(118,-18),(-9,56),(40,21),(92,56),(40,111)],vals):txt(x+dx,y+dy,v,22)
    for u,s in [(x-138,'参考方案一'),(x+211,'参考方案二')]:
        txt(u,y-99,s,24)
        txt(u,y-73,'（样本组）',17)
    txt(x+40,y+166,'本次研究',24)
# f k 语义空间
def space(x,y,x0,y0,xt,yt,groups,labels):
    line(x,y,x,y+341)
    line(x,y+341,x+538,y+341)
    for i in xt:
        u=x0+i*28.7
        line(u,y+341,u,y+347)
        txt(u,y+368,i,22)
    for i in yt:
        v=y0-i*(17.6 if y<2000 else 18.85)
        line(x-6,v,x,v)
        txt(x-18,v,i,22,a='right')
    txt(x-74,y+162,'语义空间 X',24,rot=90)
    txt(x+272,y+409,'语义空间 Y',25)
    for cx,cy,w,h,points in groups:
        if w: box(cx-w/2,cy-h/2,w,h,'none','k',1.45,min(28,w/2.3,h/2.3),ls=(0,(4,3)))
        for dx,dy,r,c in points:dot(cx+dx,cy+dy,r,rain(c/100),w=.8)
    for u,v,s,n in labels:txt(u,v,s,n)
    u=1037
    txt(u,y+5,'调整后概率\n的常用对数',17)
    bar(u-7,y+43,15,74,rain,[-2,-4,-6,-8,-10],17,True)
    txt(u,y+180,'命中数量',18)
    for j in range(4):
        v=y+206+j*39
        dot(u,v,10.5+j*2.6,'none',w=1.6)
        txt(u+34,v,(j+1)*10,18)
space(425,1336,662,1523,[-5,0,5,10],[-5,0,5,10],[
(606,1413,85,51,[(-29,6,10,24),(9,-6,11,40),(20,-10,10,3),(18,4,17,42),(-7,1,12,38),(28,-4,9,1)]),
(555,1447,0,0,[(0,0,13,5),(29,8,10,3),(81,43,17,61),(43,76,13,60),(161,-59,11,2),(203,-70,19,68),(207,59,15,65)]),
(800,1431,45,41,[(6,-2,12,39),(-2,2,8,7),(-9,6,9,8)]),
(839,1467,99,64,[(6,-22,8,99),(29,-3,15,27),(23,-9,13,1),(-11,5,12,61),(-29,7,12,60),(0,19,10,50)]),
(507,1482,43,38,[(0,0,14,6),(-6,-5,11,41)]),(504,1532,37,37,[(-2,4,11,1),(-6,-5,9,1),(6,-4,9,43)]),
(551,1595,51,56,[(-10,-10,12,5),(7,7,14,42),(27,-21,10,8),(65,-11,15,15),(43,21,15,4),(56,24,10,55),(52,16,8,24)]),
(770,1598,167,107,[(-54,39,10,5),(-65,39,9,60),(-60,33,8,2),(13,-27,10,31),(42,-45,9,56),(34,-17,16,60),(42,19,15,75),(23,9,14,56)]),
(868,1549,95,96,[(-3,-27,17,59),(-19,-24,13,55),(-31,-25,10,18),(22,23,19,78),(-20,20,5,1)])],
[(606,1361,'信号定位\n与传送',18),(808,1351,'资源处理\n流程',14),(844,1388,'结构\n折叠',18),(483,1438,'节点\n发育',17),(960,1476,'译码与\n数据加工',17),(471,1572,'外界刺激\n响应',16),(602,1548,'周期调节',14),(711,1576,'资源转换\n过程',17),(928,1628,'状态依赖型\n处理过程',17),(653,1657,'循环过程',14),(520,1648,'节点间传输\n调节过程',17)])
space(440,2242,703,2425,[-5,0,5],[-5,0,5],[
(566,2338,101,80,[(-14,-3,13,1),(-23,6,17,89),(-14,20,12,90),(23,-21,12,1),(29,13,7,2)]),
(724,2304,163,64,[(-50,-14,8,3),(-33,-20,8,5),(-22,-16,8,1),(-64,-8,11,39),(-47,8,18,71),(-66,40,8,36),(61,-7,11,69),(59,1,10,5),(110,-17,9,25)]),
(526,2435,67,72,[(-14,-5,12,4),(-12,-15,15,38),(8,14,19,73),(-2,-9,11,49)]),
(562,2494,51,51,[(-12,-2,10,57),(7,-8,15,41),(-3,10,11,42)]),
(677,2422,71,77,[(3,-26,10,17),(-12,22,12,26),(-23,18,9,24),(18,13,11,78)]),
(655,2532,57,50,[(-4,8,12,41),(12,0,12,2),(-11,-2,11,9),(1,-7,12,15)]),
(900,2411,121,99,[(-41,-7,15,6),(-29,15,10,6),(11,-35,9,54),(13,-18,17,82),(-5,-25,11,2),(30,-32,8,20),(40,-10,14,80),(38,26,12,50),(28,29,12,70),(39,16,9,1),(-3,15,5,64),(8,5,9,7)]),
(789,2529,169,67,[(-69,4,11,32),(-26,12,15,41),(-13,-17,12,60),(18,-10,19,61),(5,13,12,50),(62,-7,13,49),(16,-60,12,1)])],
[(506,2286,'译码',18),(735,2243,'资源转换\n过程',18),(754,2285,'循环',14),(900,2335,'信号定位\n与传送',17),(458,2375,'节点发育',16),(772,2397,'结构依赖型\n处理过程',17),(497,2525,'节点组织',17),(655,2483,'刺激响应',17),(913,2480,'节点衰减的负向调节',14),(907,2551,'信号传递',17)])
# g l 各簇的三阶段变化
patterns=[
[(-1.05,.27,.88),(-.96,.47,.67),(-1.12,.02,1.04)],
[(-.68,-.42,1.12),(-.94,-.15,1.04),(.01,-1.0,1.08)],
[(-1.12,.67,.43),(-1,.98,.03),(-1.11,.47,.66)],
[(.89,.24,-1.08),(.33,.77,-1.0),(1.02,-.15,-.95)],
[(1.1,-.57,-.7),(1.04,-.18,-.94),(1.12,-.74,-.44)],
[(1.07,-.86,-.17),(.91,-1.03,.13),(1.11,-.72,-.39)],
[(.89,-1.13,.58),(.55,-1.09,.81),(1.0,-1.12,.26)],
[(.19,-1.04,1.01),(-.45,-.64,1.11),(.44,-1.13,.81)],
[(-1.04,.96,.07),(-1.11,.54,.62),(-.53,1.11,-.58)]]
for i,num in enumerate([279,90,167,101,154,192,132,76,69]):
    x=[1217,1408,1596,1253,1444,1632,1253,1444,1632][i]
    y=[1022,1782,2015][i//3]
    box(x,y,130,131,lw=1.25)
    txt(x+65,y-16,f'簇 {i%3+1}（{num}）',17)
    zero=[1085,1091,1083,1844,1855,1849,2074,2080,2081][i]
    for j in range(-2,3):
        yy=zero-j*26
        line(x-5,yy,x,yy)
        txt(x-11,yy,f'{j/2:.1f}' if j else '0',17,a='right')
    xx=x+np.array([24,65,106])
    for u,s in zip(xx,['10 周','10 月','18 月']):
        line(u,y+131,u,y+136)
        txt(u-11,y+164,s,16,rot=45)
    m,a,b=np.array(patterns[i])
    for q in np.linspace(0,1,num):
        t=rng.random()
        z=m*q+(1-q)*(a*t+b*(1-t))
        ax.plot(xx,zero-53*z,c=trend(q),lw=.56)
    if i%3==0:txt(x-88,y+67,'标准化强度\n信号'+('甲' if i==0 else '乙'),20,rot=90)
for x,y,labs in [(1778,1058,[.8,.7,.6,.5]),(1821,1933,[.7,.6,.5,.4])]:
    txt(x+10,y-36,'隶属度\n评分',18)
    bar(x,y,18,90,trend,labs)
# h m 分组富集散点
for x,y,w,h,k,points in [(1588,1274,201,383,2,[[3],[3],[1],[1],[1],[3],[3],[3],[1,3],[3],[3],[3],[3],[3],[1],[3],[3],[3],[3],[3],[1,3],[3],[3],[3],[1],[3],[3],[3]]),
(1542,2255,192,384,4,[[3],[3],[2],[2],[3],[3],[2],[4],[2,3],[2],[4],[2],[1],[3],[1],[3],[2],[2,4],[2],[2,4],[3],[2],[2,4],[],[]])]:
    labs=[1,3] if k==2 else [1,2,3,4]
    xs=dict(zip(labs,np.linspace(x+54 if k==2 else x+27,x+w-55 if k==2 else x+w-27,k)))
    for j,u in xs.items():
        line(u,y,u,y+h,'#ccc',.75)
        line(u,y+h,u,y+h+5)
        txt(u,y+h+21,j,18)
    for j,ids in enumerate(points):
        v=y+(j+.6)*h/(len(points)+.35)
        line(x,v,x+w,v,'#ccc',.75)
        line(x-5,v,x,v)
        label=['资源管理与分配模块中的','系统稳定性调节过程中的','调度模块的','复合结构与分级通路中的','多通道输入与输出模块的','状态转移过程中的','分区协作过程中的','跨层级协同调节机制中的'][j%8]+['资源加工与调度','系统稳定性调节','关键参数变换','多阶段信号传输','输入与输出平衡','局部状态变化','结构与功能协调','多通道联合处理'][j%8]
        txt(x-10,v,f'{label}（{j+1:02}）',11.9 if k==2 else 13,a='right')
        for key in ids:
            p=rng.uniform() if k==4 else (rng.uniform(.8,1) if key==1 or j in [1,5,9,11,15,22,23,25,27] else rng.uniform(0,.35))
            dot(xs[key],v,(6.15-.08*j if k==2 else 6.45-.1*j)+(j==0 and k==4),prob(p),'none',zorder=4)
    box(x,y,w,h,lw=1.3,zorder=5)
    txt(x+w/2,y+h+51,'簇编号',21)
    txt(x-375 if k==2 else x-325,y+h/2,'功能通路',20,rot=90)
    u=x+w+41
    txt(u+4,y+12,'校正后\n概率',17)
    bar(u-4,y+46,15,74,prob,['0.04','0.03','0.02','0.01'],16,True)
    txt(u+5,y+153,'富集\n倍数',17)
    for j,s in enumerate([2,4,6,8,10] if k==2 else [5,10]):
        dot(u+4,y+187+j*15,3.5+.5*j,'none',w=1.2)
        txt(u+17,y+187+j*15,s,14,a='left')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.015,facecolor="#FFFFFF")
plt.close(fig)


