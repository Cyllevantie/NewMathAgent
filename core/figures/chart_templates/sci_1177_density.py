# -*- coding: utf-8 -*-
"""分组统计示例。密度轮廓由图示锚点估读，示意区为抽象节点。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Wedge, FancyBboxPatch, Polygon
from scipy.interpolate import PchipInterpolator
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
colors = ["#ca3928","#0476b7","#ef7931","#4eb9ad","#b0b0b0","#7b7b7b"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    p=list(get_palette("auto"))
    colors=[p[i%len(p)] for i in range(6)]
if os.getenv("NMA_FIG_CMAP"):
    colors[2:]=plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.77,.38,.72,.28])
red,blue,orange,teal,light,dark=colors
W,H=2880,3551
fig=plt.figure(figsize=(W/240,H/240),dpi=120)
a=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.axis("off")
ink="#242223"
gray="#c7c6c5"
def txt(x,y,s,size=38,b=False,c='black',rot=0):
    a.text(x,y,s,ha='center',va='center',color=c,fontsize=size*.3,fontweight='bold' if b else 'normal',rotation=rot,zorder=10,
           fontfamily="DejaVu Sans" if str(s).isascii() else "sans-serif")
def line(x,y,c=ink,w=3,style='-'):
    a.plot(x,y,color=c,lw=w*.3,ls=style,solid_capstyle='butt',zorder=3)
def box(x,y,w,h,c,e='none'):
    a.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=e,lw=1))
def poly(points,c,e='none'):
    a.add_patch(Polygon(points,facecolor=c,edgecolor=e,lw=.8))
def arrow(x,y,u,v,c='#3d5059',w=14):
    a.arrow(x,y,u-x,v-y,width=w,head_width=w*3.1,head_length=w*2.8,length_includes_head=True,color=c,lw=0)
def callout(x,y,tip,s):
    poly([(x,y),(tip-10,y),(tip,y-54),(tip+30,y),(x+350,y),(x+350,y+76),(x,y+76)],'#f4f0e5','#555')
    txt(x+175,y+38,s)
for letter,x,y in zip("ABCDEFGHI",[30,30,1630,30,1475,30,1550,30,1540],[31,565,565,1004,1004,1840,1840,2685,2685]):
    txt(x,y,letter,60,True)
# A  编号与分区
txt(365,27,"系统索引（示意图）",39,True)
poly([(155,110),(88,285),(603,285)],'#f7f7f7')
for x,w in [(130,596),(723,2004)]:
    a.add_patch(FancyBboxPatch((x,59),w,59,boxstyle="round,pad=0,rounding_size=33",facecolor='#e2e2e2',edgecolor=ink,lw=.85))
def track(xp,yp,spans):
    f=PchipInterpolator(xp,yp)
    for l,r,c,w in [(xp[0],xp[-1],gray,10)]+[(l,r,c,13) for l,r,c in spans]:
        x=np.linspace(l,r,100)
        line(x,f(x),c,w)
track([88,305,599],[285,242,287],[(259,320,blue),(430,499,red)])
arrow(234,203,340,204,blue,10)
arrow(522,211,426,211,red,10)
txt(351,307,"区段划分与范围标记",37,True)
for x,y,w in [(88,341,517),(105,362,517),(121,388,517),(87,432,17)]:
    line([x,x+w],[y,y])
    for i in (x,x+w):line([i,i],[y-8,y+8])
txt(265,430,"标记间距",38,True)
for x,u in [(716,878),(1389,1550),(2108,2245)]:arrow(x,303,u,303)
for x,title,cap,y,z in [(1120,"节点编号","分组标记",273,345),(1857,"节点关联","关联示意",247,356)]:
    txt(x,198,title,39,True)
    line([x-220,x+220],[y,y],blue,12)
    line([x-220,x+220],[z,z],red,11)
    txt(x,y+(28 if x>1500 else -26),"01  02  03  04  05  06  07",32)
    txt(x,z-26,"11  12  13  14  15  16  17",32)
    if x>1500:
        for i in np.linspace(x-200,x+200,19):line([i,i],[293,312],'#444',5)
    txt(x,z+51,cap)
callout(1320,392,1433,"关联标记")
def arc(x,y,r,w,c):
    a.add_patch(Wedge((x,y),r,180,360,width=w,facecolor=c,zorder=2))
arc(2607,367,120,44,orange)
track([2280,2440,2828],[377,354,389],[(2479,2540,blue),(2670,2740,red)])
txt(2596,198,"候选连接",39,True)
for x,y,s in [(2253,375,'起'),(2853,390,'止'),(2508,401,'节点甲'),(2710,420,'节点乙')]:txt(x,y,s,35,True)
# B  抽象双轨网络
for x,title,n,c in [(415,"错位节点","01",ink),(902,"空缺节点","02",ink),(1330,"对应节点","03",teal)]:
    txt(x,580,title,39,True)
    txt(x,666,n,38,True,c)
for i,x in enumerate(np.linspace(251,1478,35)):
    if i!=18:line([x,x],[714,806],teal,12,':' if i==4 else '-')
for y,s,c in [(714,-1,blue),(806,1,red)]:
    x=np.linspace(165,1510,950)
    dy=14*np.maximum(0,(246-x)/81)**2+3*np.exp(-((x-395)/25)**2)
    if s==1:dy+=37*np.maximum(0,1-abs(x-901)/38)**1.35
    t=np.linspace(0,np.pi/2,60)
    line(np.r_[x,1510+47*(1-np.cos(t)**4)],np.r_[y+s*dy,760+s*46*(1-np.sin(t)**4)],c,15)
    txt(128,y+s*15,"甲" if s<0 else "乙",35)
# C  分组示意
for x,y,t,c in [(1866,573,"候选连接",orange),(2600,490,"已调整",ink),(2600,782,"未调整",ink)]:
    txt(x,y,t,38,True,c)
for x,u,y in [(1683,2230,720),(2447,2758,626),(2442,2763,894)]:box(x,y-5,u-x,10,gray)
for x,y,r,w,c,shade in [(1815,720,99,44,orange,3),(2016,720,50,22,orange,0),(2159,720,72,32,orange,2),(2600,626,113,48,red,3),(2517,894,69,49,blue,0),(2680,894,89,48,blue,2)]:
    arc(x,y,r,w,c)
    l,u=x-r+w/2,x+r-w/2
    for bit,j in [(1,l),(2,u)]:
        if bit&shade:
            box(j-w*.65,y+5,w*1.3,65,'#f0efef')
            line([j-w*.65,j+w*.65],[y+70]*2,'black',5,':')
        line([j-w*.43,j+w*.43],[y+32]*2,c,10)
    line([l,u],[y+32]*2,c,3,(0,(2,2)))
arrow(2268,695,2422,626)
arrow(2268,769,2432,794)
callout(1803,855,1903,"状态分类")
# D  总量和构成
txt(296,1004,"连接数（百万）")
groups=["重复组","非重复组"]
def key(x,y,c,s,e='none',w=49,h=44):
    box(x,y,w,h,c,e)
    txt(x+w+16+19*len(s),y+h/2,s)
key(561,984,light,groups[0])
key(891,984,dark,groups[1])
key(51,1541,red,"已调整",ink)
key(51,1620,blue,"未调整",ink)
poly([(127,1140),(1197,1140),(573,1480)],'#f1f1f1')
poly([(1197,1140),(1312,1140),(1288,1501),(1087,1501)],'#d9d9d9')
box(127,1095,1070,46,light)
box(1197,1095,115,46,dark)
line([127,1372],[1095]*2)
for i in range(6):
    x=127+i*230.6
    line([x,x],[1089,1097],ink,4)
    txt(x,1065,str(i))
for x,y,r,ang,v,total in [(533,1385,215,124,1231966,4637325),(1188,1499,102,175,4597,497429)]:
    mid=ang+360*v/total
    for lo,hi,col in [(ang,mid,red),(mid,ang+360,blue)]:
        a.add_patch(Wedge((x,y),r,lo,hi,facecolor=col,edgecolor=ink,lw=1))
for x,y,s in [(601,1336,'3,405,359'),(411,1397,'1,231,966'),(1180,1468,'492,832')]:txt(x,y,s,35,False,'#dddddd')
line([1004,1087],[1474,1504])
for x,y,s in [(965,1445,'4,597'),(410,1645,groups[0]),(650,1645,'4,637,325'),(1030,1645,groups[1]),(1320,1645,'497,429')]:txt(x,y,s,36)
# E–I  横坐标按图中刻度映射，曲线用局部横向位置与距基线高度描述
def density(k,x,y,w,h,base,dx,span,scale,fmt,count,title,redpts,bluepts):
    group=k//2
    box(x,y,w,h,['#f7f7f7','#f1f1f1'][k%2])
    line([x,x,x+w],[y,y+h,y+h],'black',3.3)
    for j in range(count):
        pos=base-j*scale
        line([x-18,x],[pos,pos],'black')
        lab=fmt(j)
        if lab:txt(x-35-11*len(lab),pos,lab,36)
    ticksets=[[25,100,300,1000,5000],[3,10,30,100,300],[70,80,90,100],[-1000,-750,-500,-250,0],[1,10,100,1000,10000]]
    ticks=ticksets[group]
    def location(v):
        return x+dx+span*(np.log(v/ticks[0])/np.log(ticks[-1]/ticks[0]) if group in [0,1,4] else (v-ticks[0])/(ticks[-1]-ticks[0]))
    if group in [0,1,4]:
        for z in range(4):
            for m in range(2,10):
                v=m*10**z
                if v>ticks[0] and v not in ticks and location(v)<x+w:line([location(v)]*2,[y+h,y+h+11],'black')
    for v in ticks:
        u=location(v)
        line([u,u],[y+h,y+h+19],'black')
        txt(u,y+h+50,str(v),35)
    for pts,col in [(redpts,red),(bluepts,blue)]:
        xp,yp=np.array(pts).T
        u=np.linspace(0,xp[-1],850)
        a.fill_between(x+dx+u,base,base-PchipInterpolator(xp,yp)(u),facecolor=matplotlib.colors.to_rgba(col,.85),edgecolor=ink,lw=1,zorder=2)
    txt(*title,groups[k%2])
def decimals(step,n):
    return lambda i:f"{i*step:.{n}f}"
density(0,1560,1047,543,625,1643,25,493,151,decimals(2,0),4,(1943,1104),
[(0,0),(70,4),(130,21),(155,43),(167,37),(183,55),(193,52),(211,79),(224,188),(231,563),(233,560),(241,275),(248,110),(259,34),(282,11),(291,9),(299,23),(307,11),(340,7),(380,1),(493,0)],
[(0,0),(25,15),(44,36),(73,92),(98,125),(109,122),(142,77),(166,43),(202,24),(214,26),(223,46),(233,123),(246,36),(263,8),(329,3),(493,0)])
density(1,2261,1037,542,625,1634,24,493,119.5,decimals(.5,1),5,(2590,1095),
[(0,3),(33,60),(60,113),(89,148),(123,249),(160,351),(187,295),(211,224),(262,70),(292,36),(311,31),(340,17),(370,22),(403,9),(465,2),(493,5)],
[(0,2),(15,23),(22,43),(25,41),(39,122),(44,135),(62,321),(80,492),(100,568),(113,529),(134,355),(153,195),(173,87),(195,38),(226,16),(285,6),(393,1),(493,0)])
key(2528,1230,'#ce5344' if red=='#ca3928' else red,"已调整",ink,66,38)
key(2528,1316,blue,"未调整",ink,66,38)
density(2,130,1899,586,651,2521,26,478,120.5,decimals(.5,1),6,(555,1960),
[(0,0),(80,1),(122,10),(151,50),(180,140),(217,439),(244,591),(260,556),(279,435),(311,123),(338,27),(368,4),(422,0),(532,0)],
[(0,0),(58,1),(75,6),(89,25),(111,110),(141,379),(165,517),(200,377),(222,282),(267,156),(296,67),(325,18),(366,3),(422,0),(532,0)])
density(3,881,1891,584,653,2514,26,478,192.5,decimals(1,0),4,(1240,1946),
[(0,0),(57,3),(87,13),(119,52),(233,260),(348,90),(408,24),(468,3),(531,0)],
[(0,0),(55,2),(79,9),(95,39),(116,185),(157,591),(207,176),(239,42),(264,13),(319,2),(531,0)])
density(4,1623,1914,509,620,2506,23,462,133.3,decimals(.02,2),5,(1735,1947),
[(0,26),(9,43),(43,68),(75,104),(116,202),(155,331),(208,481),(253,564),(267,555),(286,493),(344,102),(366,42),(394,17),(408,22),(433,5),(451,1),(462,17)],
[(0,23),(4,416),(11,507),(38,462),(74,391),(119,322),(130,317),(145,297),(178,268),(206,249),(222,246),(264,217),(310,133),(339,70),(394,17),(409,22),(435,4),(451,1),(462,17)])
density(5,2306,1910,543,628,2509,23,462,137.5,decimals(.025,3),5,(2611,1958),
[(0,57),(49,121),(99,110),(173,177),(197,186),(305,276),(334,273),(391,220),(462,46)],
[(0,55),(4,397),(17,563),(45,530),(83,427),(129,290),(173,178),(217,103),(254,64),(303,33),(317,34),(340,20),(359,21),(383,11),(407,14),(442,3),(462,10)])
density(6,194,2739,547,680,3388,25,496,191.6,decimals(.005,3),4,(349,2808),
[(0,2),(55,5),(133,3),(200,6),(230,31),(267,179),(293,116),(304,102),(360,43),(408,54),(434,39),(460,24),(488,1),(496,0)],
[(0,0),(190,1),(226,9),(266,44),(294,29),(350,14),(403,24),(436,39),(451,84),(461,167),(471,346),(479,617),(483,480),(489,117),(496,1)])
density(7,905,2739,547,680,3388,25,496,134,lambda i:{0:"0.000",4:"0.020"}.get(i),5,(1090,2795),
[(0,0),(179,3),(232,12),(268,14),(310,25),(342,31),(404,79),(428,89),(445,87),(459,89),(488,25),(496,8)],
[(0,0),(328,1),(388,5),(421,16),(442,48),(453,99),(465,207),(470,323),(480,619),(483,508),(490,53),(496,1)])
density(8,1603,2766,567,651,3387,26,514,141,decimals(.2,1),5,(1734,2834),
[(0,0),(32,3),(39,35),(46,2),(59,18),(71,5),(108,16),(171,21),(217,28),(264,78),(313,165),(350,265),(401,459),(431,554),(449,509),(484,578),(496,544),(504,416),(514,0)],
[(0,0),(31,1),(38,34),(47,3),(53,5),(61,224),(69,5),(78,24),(82,8),(90,29),(99,13),(110,18),(140,16),(201,23),(224,31),(231,39),(237,36),(275,64),(306,101),(339,187),(377,312),(407,474),(427,583),(436,591),(450,492),(487,555),(500,519),(506,430),(514,0)])
density(9,2285,2769,566,648,3390,26,514,143,decimals(.2,1),5,(2460,2824),
[(0,4),(13,19),(70,160),(98,148),(126,158),(235,61),(266,86),(303,193),(379,529),(419,353),(455,135),(490,43),(514,16)],
[(0,0),(23,2),(39,47),(49,15),(61,143),(72,36),(91,43),(161,43),(219,51),(263,83),(320,179),(376,360),(418,530),(430,552),(451,439),(472,396),(493,340),(501,300),(514,75)])
for x,y,t in [(2195,1770,"连接长度（单位）"),(705,2649,"最长连续区段（单位）"),(2177,2632,"对应节点占比（%）"),(688,3527,"综合指标（单位）"),(2190,3522,"区间长度（单位）")]:
    txt(x,y,t)
for x,y in [(1466,1410),(23,2228),(25,3104)]:txt(x,y,"密度",37,rot=90)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

