# -*- coding: utf-8 -*-
"""各组位置分布及推进动力学。数据按图中峰高与拐点估读，仅用于版式复现。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, FancyBboxPatch, Polygon, PathPatch
from matplotlib.path import Path as Curve
from scipy.interpolate import PchipInterpolator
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

def colors():
    base = ["#7ccbbf","#1d78a1","#424242","#fa101b","#009948","#fda216","#fab340","#0974b6","#662d91","#aaaab0","#979797","#bdbbbc","#d9accb","#ac9fd5","#fff56b","#c9dd61","#ff996e"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i%len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1,.95,len(base)))
    return base

mint,blue,dark,red,green,orange,gold,azure,purple,gray,silver,light,pink,lilac,yellow,lime,peach = colors()
black,white = "#080808","#ffffff"
rng = np.random.default_rng(8749)
W,H=3168,3197
unit=.32
fig=plt.figure(figsize=(W*unit/72,H*unit/72))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")

def label(x,y,s,size=38,c=black,b=False,a="center",rot=0):
    ax.text(x,y,s,fontsize=size*unit,weight="bold" if b else "normal",color=c,
            ha=a,va="center",rotation=rot,linespacing=1.17,zorder=10)

def line(x,y,u,v,c=black,w=2.7):
    ax.plot([x,u],[y,v],color=c,lw=w*unit,solid_capstyle="butt",zorder=2)

def arrow(x,y,u,v,c=black,w=7):
    ax.arrow(x,y,u-x,v-y,width=w,head_length=min(30,w*3+10),head_width=w+17,
             length_includes_head=True,fc=c,ec="none",zorder=3)

def rect(x,y,w,h,c):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec="none",zorder=1))

def tag(x,y,i,large=False):
    w,h=(142,82) if large else (129,75)
    ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle="round,pad=0,rounding_size=29",
                                fc=[mint,blue,dark][i],ec="none",zorder=5))
    label(x,y-2,["0.5 分","1 分钟","5 分钟"][i],36 if large else 32,white if i else black,True)

def badge(x,y,i,w=116):
    ax.add_patch(Ellipse((x,y),w,w*.47,fc=[gray,green,red][i],ec=black,lw=unit*(5 if not i else 3),zorder=4))
    label(x,y,"组分"+str(i+1),w*.255,white)

for x,y,s in [(29,27,"A"),(25,309,"B"),(1965,27,"C"),(25,1488,"D"),(2340,1555,"E"),(24,2476,"F"),(2343,2476,"G")]:
    label(x,y,s,56,b=True)

# A 结构图
for left,right,c,s,t in [(53,236,gold,"启动\n模块","50"),(236,400,azure,"缓冲\n模块","9"),(400,594,purple,"前端接口","10"),(594,1532,black,"目标区段的前 262 个单位","262"),(1532,1726,purple,"后端接口","19")]:
    rect(left,99,right-left,82,c)
    label((left+right)/2,140,s,33 if left<400 else 37,black if left==53 else white,True)
    label((left+right)/2,218,t+" 单位",35)
label(26,144,"5′")
label(1756,136,"3′")
label(249,31,"起点")
label(567,31,"目标区段的 +1 位置")
line(238,100,238,64,w=5)
arrow(236,64,272,64,w=5)
line(596,100,596,61,w=5)

# B 与 E 共用的矢量组件
def strip(x,y,w,c):
    for p,q,col in [(0,.204,gold),(.204,.287,azure),(.287,.357,purple),(.357,.93,c),(.93,1,purple)]:
        rect(x+w*p,y-6.8,w*(q-p)+.5,13.6,col)

def shape(x,y,w,h,c,i=0):
    t=np.linspace(0,np.pi*2,180)
    r=1+.12*np.cos(3*t+i)+.055*np.sin(6*t+i)+.04*np.cos(11*t+i)+.023*np.sin(19*t)
    if i==0:
        r+=.34*np.exp(-((t-5.17)/.29)**2)
    ax.add_patch(Polygon(np.c_[x+w*.5*r*np.cos(t+.24),y+h*.5*r*np.sin(t+.24)],fc=c,ec=black,lw=unit*2.1,zorder=4))

def thread(points,w=6):
    ax.add_patch(PathPatch(Curve(points,[1]+[4]*(len(points)-1)),fc="none",ec=red,lw=unit*w,zorder=6))

for i,(y,c) in enumerate(zip([355,405,455,548],[black,dark,silver,light])):
    strip(112,y,239,c)
    label(56,y-3,[1,2,3,1000][i],35)
ax.text(58,502,"⋮",fontsize=22*unit,color=black,ha="center",va="center",fontfamily="DejaVu Sans",zorder=10)
shape(508,432,94,96,light)
parts=[(600,388,33,24,peach),(637,369,37,36,"#f8caa7"),(586,444,29,26,yellow),(644,439,75,54,pink),(602,491,28,34,lime),(656,509,38,45,lilac)]
for i,(x,y,w,h,c) in enumerate(parts):
    shape(x,y,w,h,c,i+1)
arrow(712,480,839,480)
for j,c in enumerate([black,gray]):
    Y=420+j*129
    strip(897,Y,304,c)
    shape(947,Y-9,86,70,light)
    for i,(x,y,w,h,col) in enumerate(parts):
        shape([950,982,973,1031,936,961][i],Y+[-64,-51,-64,-30,-48,-23][i],w*1.1,h*1.4,col,i+1)
    strip(1450,Y-3,304,c)
    shape(1554,Y-2,75,76,light)
    thread([(1552,Y-18),(1541,Y-23),(1537,Y-30),(1541,Y-40)])
label(1501,340,"信号",36,red)
arrow(1272,479,1399,479)
label(1340,445,"输入 1、2、3")
for x,s in [(196,"1000 组样本库"),(409,"＋"),(613,"分离后的\n启动组分"),(1052,"形成初始\n组合单元"),(1621,"缓冲模块\n输出信号")]:
    label(x,674 if "\n" in s else 651,s)
line(1621,757,1621,863,w=7)
line(1622,860,963,860,w=7)
line(713,858,182,858,w=7)
arrow(186,857,186,951)
label(856,873,"输入 4\n＋\n控制项",32)
strip(9,1098,304,black)
strip(6,1227,304,gray)
shape(187,1090,71,72,light)
shape(283,1230,71,72,light)
thread([(190,1067),(165,1053),(204,1046),(154,1032),(130,1027),(117,1040),(93,1019)])
thread([(286,1208),(254,1193),(302,1190),(254,1169),(219,1155),(221,1192),(144,1194),(100,1194),(72,1172),(56,1153)])
for x in [365,776,1314]:
    arrow(x,1158,x+82,1158)
for k,x in enumerate([514,938]):
    for y,d in zip([1078,1157,1236],[132,72,203]):
        line(x,y,x+d,y,red,7)
        label(x-19,y-4,"5′")
        label(x+d+6,y-4,"标记 3′" if k else "3′",a="left")
rect(1436,1045,304,79,"#d1d2d3")
for c,coords in [(azure,[(0,-54),(58,-59),(48,-21),(26,3),(0,4)]),(purple,[(0,-40),(34,-33),(42,17),(9,99),(0,100)]),(lilac,[(20,-15),(52,-29),(49,8),(63,26),(67,57),(35,45),(31,98),(12,109),(10,46),(24,9)])]:
    for sign in [-1,1]:
        pts=[(1580+sign*a,1037+b) for a,b in coords]
        ax.add_patch(Polygon(pts,fc=c,ec=black,lw=1,zorder=4))
thread([(1550,936),(1604,977),(1569,1014),(1582,1175)],14)
label(1535,926,"5′",rot=-26)
label(1580,1241,"标记 3′",rot=-90)
for x,s in [(197,"延伸过程\n时间序列"),(589,"信号分离"),(1061,"信号末端标记"),(1606,"直接读取信号\n单通道检测")]:
    label(x,1353 if "\n" in s else 1330,s)

# C 分布，第二组使用断轴
def ticks(x,y,step,values,vertical=False,fmt=str,span=21,size=37,gap=51):
    for v in values:
        if vertical:
            yy=y-step*v
            line(x-span,yy,x,yy)
            label(x-span-10,yy-2,fmt(v),size,a="right")
        else:
            xx=x+step*v
            line(xx,y,xx,y+span)
            label(xx,y+gap,fmt(v),size)

distance="距目标区段起点的距离（单位）"
for k,(x,y,h,scale) in enumerate([(2112,532,501,.2505),(2117,904,237,1.22),(2117,1271,241,.241)]):
    line(x,y,x+1021,y)
    ticks(x,y,3.402,range(0,301,50),span=31 if k==0 else 16,gap=55 if k==0 else 39 if k==1 else 49)
    label(x+531,y+[104,82,106][k],distance,36)
    label(1966,y-h/2,"位置采样信号",36,rot=90)
    label(3052,[96,693,1067][k],"样本 "+str(k+1),36)
    tag(3052,[168,758,1145][k],1,True)
    if k==1:
        line(x,667,x,748)
        for yy in [748,782]:
            line(x-16,yy,x+16,yy)
        ticks(x,667,1,[0],True,lambda v:"1000")
        line(x,782,x,904)
        ticks(x,y,scale,[0,50,100],True)
    else:
        line(x,y,x,y-h)
        ticks(x,y,scale,[0,500,1000,1500,2000] if not k else range(0,1001,200),True,
              lambda v:str(abs(v-1000) if not k else v))
    if not k:
        line(x,281,x+1021,281)
        for i,c in enumerate([dark,silver]):
            line(2140,60+i*31,2178,60+i*31,c,14)
            label(2189,52+i*42,"重复测量 "+str(i+1),35,a="left")
    for j in range(2 if k==0 else 1):
        pos=np.arange(15,281)
        if k==0:
            signal=rng.exponential(1,len(pos))*np.interp(pos,[15,45,90,160,200,280],[36,64,26,23,5,1])
            signal=np.minimum(signal,125)
            peaks={23:126,28:518,33:277,37:189,39:342,42:124,45:176,49:289,54:152,63:170,116:155,162:159} if j==0 else {17:150,23:259,28:879,33:451,37:378,39:390,42:204,45:275,49:319,52:275,63:275,92:161,116:140}
        elif k==1:
            signal=np.minimum(32,rng.exponential(7,len(pos))+4)*(rng.random(len(pos))<.48)
            peaks={40:23,53:56,59:42,147:47,162:34,178:40,201:52,205:93,206:34,229:34}
        else:
            signal=np.minimum(85,rng.exponential(1,len(pos))*np.interp(pos,[15,46,85,150,170,280],[25,32,17,11,5,1]))+6
            peaks={31:99,41:149,45:158,51:205,57:721,68:79,84:115,146:68,263:153}
        for p,v in peaks.items():
            signal[p-15]=v
        xx=x+pos*3.402
        zero=281 if not k else y
        ax.vlines(xx,zero,zero+(-1)**(j+1)*scale*signal,color=([dark,silver][j] if not k else blue),lw=4.5*unit,zorder=1)
        if not k and not j:
            for p in [28,33,39,51]:
                ax.plot(x+p*3.402,281-scale*peaks[49 if p==51 else p]-12,"*",ms=8,color=black)
        if k==2:
            label(2304,1038,"+62")
            arrow(2310,1060,2310,1091,w=3.5)

# D 时间响应，尾部尖峰单独赋值
def setup_group(x,y,n,small=False):
    for i in range(n):
        badge(x+(i-(n-1)/2)*(125 if small else 142),y,i,105 if small else 116)
    label(x,y+88,"输入 1–3 的强度为 10\n输入 4 的强度为 1000",34)

p=np.arange(281)
for k,(x,y,sx,sy) in enumerate([(141,2275,2.92,11.27),(1272,2272,2.84,10.95)]):
    setup_group([521,1670][k],[1524,1524][k],1+2*k)
    line(x,y,x+315*sx,y)
    line(x,y,x,y-70*sy)
    ticks(x+10*sx,y,sx,range(0,301,50),gap=47)
    ticks(x,y,sy,range(0,61,20),True)
    for v in range(0,311,10):
        line(x+v*sx,y,x+v*sx,y+11)
    for v in range(10,71,20):
        line(x-11,y-v*sy,x,y-v*sy)
    label(x+450,2375,distance)
    label([29,1131][k],1895,"位置采样信号",rot=90)
    for j,c in enumerate([mint,blue,dark]):
        tag([772,1932][k],[1786,1889,2007][j]-k*16,j)
        if not k:
            xp=[0,12,15,19,30,36,48,65,93,150,200,240,259,267,280]
            values=[[0,0,.8,13.5,14,13,10,7,4,2,1,.6,.7,.8,0],
                    [0,0,.5,12,12,12,8,5,4,2.4,1.2,1.1,1.2,.8,0],
                    [0,0,.2,9.4,8,7,4.8,3,1.8,1.65,1.85,2.3,3.2,7,0]][j]
            spikes=[{33:16,270:5,277:6},{33:15,270:6,277:8},{33:14,211:4.7,232:4.4,262:1,265:8,268:1,270:30,271:9,272:19,273:4,275:15,277:60,278:67,279:14,280:32}][j]
        else:
            xp=[0,14,18,23,30,36,42,50,56,66,80,95,115,138,170,210,260,280]
            values=[[0,0,9,37,48,54,49,40,29,20,10,3,1,.5,.3,.2,.1,0],
                    [0,0,5,16,26,37,38,35,29,22,12,5,1,.7,.4,.2,.1,0],
                    [0,0,1,4,7,10,12,14,14,15,13,11,7,4,2,1,1,0]][j]
            spikes=[{33:59,36:60},{40:41,49:43},{41:17,232:2,265:4,270:7,277:4}][j]
        vals=np.interp(p,xp,values)*(1+rng.normal(0,.074,len(p)))
        for idx,h in spikes.items():
            vals[idx]=h
        xx=x+(np.r_[p,282]+10)*sx
        yy=y-np.r_[vals,0]*sy
        ax.fill_between(xx,y,yy,color=c,alpha=.51,zorder=2+j*.2)
        ax.plot(xx,yy,color=c,lw=unit*5,zorder=2.1+j*.2)

# E 通过指数的定义及三种情形
label(2662,1555,"通过指数")
label(2688,1643,"上游信号 + α")
line(2500,1670,2878,1670,w=3)
label(2688,1694,"总信号 + 2α")
label(2661,1764,"组分 1")
for x,s in [(2444,"上游"),(2661,"所在位置"),(2877,"下游")]:
    label(x,1813,s)
for y,points,s in [(1955,[2437,2531,2648],">0.5"),(2125,[2427,2547,2657,2782,2905],"0.5"),(2307,[2650,2738,2824,2932],"<0.5")]:
    line(2363,y,2954,y,w=5)
    line(2658,y,2658,y-112,w=5)
    label(3014,y-5,s)
    for x in points:
        shape(x,y-9,44,45,light)
        thread([(x+2,y-22),(x-13,y-34),(x+15,y-39),(x-21,y-46),(x-44,y-44),(x-49,y-49),(x-59,y-53)])

# F 累计曲线
knots=[0,14,20,35,50,65,90,115,155,200,240,260,268,274,277,280]
profiles=[
[[0,0,.07,.26,.43,.54,.68,.755,.81,.845,.875,.898,.907,.922,.925,.94],
 [0,0,.06,.23,.37,.455,.55,.62,.72,.795,.84,.867,.883,.906,.914,.93],
 [0,0,.05,.17,.26,.31,.36,.4,.46,.53,.6,.653,.69,.759,.78,.94]],
[[0,0,.042,.26,.51,.68,.795,.825,.844,.857,.871,.879,.883,.886,.89,.875],
 [0,0,.023,.19,.41,.602,.772,.816,.84,.861,.88,.89,.897,.901,.905,.89],
 [0,0,.005,.036,.11,.207,.38,.53,.697,.79,.84,.862,.875,.884,.892,.89]],
[[0,0,.035,.18,.282,.332,.38,.417,.47,.53,.59,.624,.65,.7,.8,.94],
 [0,0,.031,.15,.22,.258,.3,.33,.38,.44,.51,.55,.576,.61,.75,.86],
 [0,0,.018,.061,.097,.122,.16,.195,.255,.332,.43,.493,.53,.58,.72,.81]]]
for k,x in enumerate([173,977,1758]):
    y=3075 if k==0 else 3080
    if k<2:
        setup_group([463,1229][k],2483,1+2*k,True)
    else:
        badge(1983,2483,0,105)
        label(1983,2550,"全部输入强度为 1000",35)
    line(x,y-475,x,y)
    line(x,y,x+475,y)
    ticks(x,y,475,np.arange(6)/5,True,lambda v:f"{v:.1f}",11,36)
    ticks(x,y,475/280,range(0,251,50),span=11,gap=42)
    label(x+278,3167,"位置（单位）")
    label(x-144 if k<2 else x-116,2825,"累计通过指数",rot=90)
    ax.plot(np.linspace(x,x+475,25),np.full(25,y-237.5),"o",ms=2.7,color=black)
    for j in [2,1,0]:
        c=[mint,blue,dark][j]
        tag(x+([146,290,440][j] if k<2 else [91,234,385][j]),3017 if k<2 else 2690,j)
        vals=PchipInterpolator(knots,profiles[k][j])(p)
        vals+=rng.normal(0,.0035,len(p))*(p>260)
        ax.plot(x+p*475/280,y-475*vals,c=c,lw=unit*6,zorder=4)
        cross=x+np.interp(.5,vals,p)*475/280
        dx=[[-28,0,0],[-30,24,0],[0,0,0]][k][j]
        side=[-1,1,1 if k==2 else -1][j]
        arrow(cross+dx,y-237.5+side*43,cross,y-237.5+side*7,c,3)

# G 速率
x,y=2478,3073
sx,sy=85.7,1.82
line(x,y,x+437,y)
line(x,y,x,y-546)
ticks(x,y,sx,range(6),gap=44)
ticks(x,y,sy,range(0,301,100),True)
for v in np.arange(0,5,.2):
    line(x+sx*v,y,x+sx*v,y+11)
ax.plot(np.linspace(x,x+434,23),np.full(23,2560),"o",ms=2.7,c=black)
label(2700,3167,"时间（分钟）")
label(2344,2864,"距目标区段起点的距离（单位）",36,rot=90)
for c,m,q,values,errors,end in [(orange,101,141,[191,242,263],[9,0,0],1.36),(green,13.3,43,[50,57,110],[0,0,0],5.1),(black,25.6,53,[62,83,181],[12,15,32],5.1)]:
    line(x,y-q*sy,x+sx*end,y-(q+m*end)*sy,c,4.5)
    for t,v,e in zip([.5,1,5],values,errors):
        u=x+t*sx
        z=y-v*sy
        if e:
            ink="#073d51" if c is orange else black
            line(u,z-e*sy,u,z+e*sy,ink,5)
            for h in [-e,e]:
                line(u-10,z+h*sy,u+10,z+h*sy,ink,5)
        ax.plot(u,z,"o",ms=5.3,c=c,zorder=5)
for u,v,s,c in [(2690,2667,"速率 ≈ 101 单位/分",orange),(2690,2786,"速率 = 25.6 单位/分",black),(2775,2957,"速率 = 13.3 单位/分",green)]:
    label(u,v,s,27,c)
label(3054,2609,"输入强度 1000",30)
for v,i in [(2661,0),(2797,0),(2911,0),(2977,1),(3041,2)]:
    badge(3055,v,i)
for v,c in [(2708,orange),(2839,black),(3083,green)]:
    line(3007,v,3103,v,c,5)
    ax.plot(3055,v,"o",ms=6,c=c)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
