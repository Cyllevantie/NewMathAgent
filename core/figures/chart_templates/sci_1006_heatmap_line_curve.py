# -*- coding: utf-8 -*-
"""循环网络的权重与训练表现。曲线和矩阵为按参考图估读的示意数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, FancyArrowPatch
from matplotlib.path import Path as Curve
from scipy.interpolate import PchipInterpolator
from scipy.special import ndtr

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
blue, red, sky = "#20449b", "#ef513b", "#48a6fa"
cm = os.getenv("NMA_FIG_CMAP", "").strip()
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    blue, red, sky = [pal[i % len(pal)] for i in range(3)]
elif cm:
    blue, red, sky = plt.get_cmap(cm)([.05,.75,.5])
accmap = plt.get_cmap(cm or "Blues")
rng = np.random.default_rng(8531)
W,H = 3330,2636
fig = plt.figure(figsize=(W/240,H/240),dpi=240)
a = fig.add_axes([0,0,1,1], xlim=(0,W), ylim=(H,0))
a.axis("off")

def label(x,y,s,size=56,rot=0,bold=False,align="center"):
    a.text(x,y,s,fontsize=size*.3,rotation=rot,ha=align,va="center",
           weight="bold" if bold else "normal",linespacing=1.16,
           **({"fontfamily":"Arial"} if s.isascii() and sys.platform=="win32" else {}))

def line(xs,ys,c="black",w=4.6,alpha=1,ls="-"):
    a.plot(xs,ys,color=c,lw=w*.3,alpha=alpha,ls=ls,solid_capstyle="butt",solid_joinstyle="round")

def matrix(x,y,w,h,z,cmap,lw=1.6):
    a.pcolormesh(np.linspace(x,x+w,z.shape[1]+1),np.linspace(y,y+h,z.shape[0]+1),z,
                 cmap=cmap,vmin=0,vmax=1,shading="flat",antialiased=False)
    line([x,x+w,x+w,x,x],[y,y,y+h,y+h,y],w=lw)

def key(x,y,w,h,cmap,values,lw=1.6):
    matrix(x,y,w,h,np.linspace(1,0,256)[:,None],cmap,lw)
    for f,s in values:
        yy=y+h*(1-f)
        line([x+w,x+w+4.5*lw],[yy]*2,w=lw)
        label(x+w+4.5*lw+13,yy-3,s,58,align="left")

for letter,x,y in zip("ABCDEFGH",[23,1834,23,1407,22,874,1621,2490],[33,33,1015,1015,1880,1880,1880,1880]):
    label(x,y,letter,64,bold=True)

# A. 梯度下降的二次代价与指数梯度的相对熵代价
label(924,79,"相邻两步权重 w(t) 与 w(t+1) 之间的距离惩罚",55)
u=np.linspace(-1,1,18)
X,Y=np.meshgrid(u,u[::-1])
for i,(x,color,title) in enumerate([(212,blue,"梯度下降"),(1056,red,"指数梯度")]):
    cmap=LinearSegmentedColormap.from_list(title,["white",color])
    if i:
        z=np.where(X*Y>0,abs(X)*np.log(abs(X/Y))-abs(X)+abs(Y),np.nan)
    else:
        z=(X-Y)**2/2
    matrix(x,226,545,545,.2+.8*z/2,cmap)
    key(x+582,226,27,545,LinearSegmentedColormap.from_list(title,[cmap(.2),color]),[(0,"0"),(.5,"1"),(1,"2")])
    label(x+273,165,title)
    label(x+270,877,"w(t)",58)
    label(x-109,490,"w(t+1)",58,90)
    for f,s in zip([15,272.5,530],["-1","0","1"]):
        line([x+f]*2,[771,779],w=1.6)
        line([x-8,x],[771-f]*2,w=1.6)
        label(x+f,808,s,58)
        label(x-20,768-f,s,58,align="right")
for x,y in [(1194,357),(1462,635)]:
    label(x,y,"未定义",56)

# B. 各输入通道、循环连接及输出
def node(x,y,r,w,active=False):
    a.add_patch(Circle((x,y),r,fc=sky if active else "white",ec="black",lw=.3*w,zorder=4))

def ring(x,y,k):
    for j,t in enumerate(np.arange(20)*np.pi/10):
        node(x+70*np.sin(t),y-70*np.cos(t),10.4,3,j==k)

for x,y in [(2181,176),(3007,317)]:
    line([x,x+202,x+202,x+281],[y,y,y+76,y+76],w=6)
for x,y,s in [(1999,203,"固定\n输入"),(2011,367,"刺激输入\n通道一"),(2011,555,"刺激输入\n通道二"),(1996,689,"规则\n输入"),(3136,238,"固定\n输出"),(3147,690,"网络\n响应")]:
    label(x,y,s,45)
ring(2324,375,2)
ring(2324,563,12)
ring(3163,522,12)
for j,x in enumerate([2143,2201,2260,2377,2436]):
    node(x,698,20.5,6,j==2)
label(2319,706,"...",46)
for x in [2450,2943]:
    a.add_patch(FancyArrowPatch((x,457),(x+129,457),arrowstyle="Fancy,head_length=33,head_width=36,tail_width=6",mutation_scale=.3,lw=0,color="black",shrinkA=0,shrinkB=0))
label(2767,294,"循环网络",54)
a.add_patch(Circle((2767,489),138,fill=False,lw=.94))
nodes=[(2712,398),(2776,419),(2854,435),(2682,458),(2736,493),(2807,496),(2700,556),(2793,537),(2845,562),(2756,600)]
for j,k,b,c in [(0,1,(2729,414),(2747,399)),(1,5,(2819,420),(2841,459)),(2,0,(2818,399),(2765,381)),(0,4,(2711,431),(2798,468)),(4,3,(2764,452),(2728,449)),(3,9,(2713,465),(2738,549)),(9,2,(2763,510),(2794,453)),(5,3,(2777,485),(2667,568)),(6,5,(2710,495),(2744,547)),(7,6,(2787,579),(2755,574)),(8,7,(2845,518),(2825,515)),(9,8,(2794,588),(2818,616))]:
    p,q=map(np.array,[nodes[j],nodes[k]])
    q=q+(c-q)*14/np.linalg.norm(c-q)
    a.add_patch(FancyArrowPatch(path=Curve([p,b,c,q],[1,4,4,4]),arrowstyle="-|>,head_width=5,head_length=12",mutation_scale=.3,color="black",lw=.9))
for p in nodes:
    node(*p,12,4.4)

def left(x,top,bot,values):
    line([x,x],[top-2,bot+2])
    for f,s in values:
        y=bot-(bot-top)*f
        line([x-21,x],[y,y])
        label(x-41,y-9,s,58,align="right")

def bottom(x,y,w,values,title=""):
    line([x-2,x+w+2],[y,y])
    for f,s in values:
        xx=x+f*w
        line([xx,xx],[y,y+21])
        label(xx,y+52,s,58 if s.isascii() else 35)
    if title:
        label(x+w/2,y+126,title,54)

# C. 训练轨迹、测试均值与误差
ticks=[(0,"0.0"),(.5,"0.5"),(1,"1.0")]
left(399,1071,1558,ticks)
bottom(411,1570,327,[(0,"0"),(1,"6000")],"更新次数")
label(143,1310,"训练阶段\n响应准确率",57,90)
left(1096,1089,1561,ticks)
bottom(1107,1572,164,[(.25,"梯降"),(.75,"指数")])
label(860,1338,"测试阶段\n响应准确率",57,90)
t=np.arange(6001)
for i,color in enumerate((blue,red)):
    x=1148+i*82.5
    a.bar(x,465,bottom=1096,width=66,color=color)
    line([x-18,x+18],[1096]*2,w=6)
    train=PchipInterpolator([0,40,130,350,500,620,760,1100,1600,3000,6000],
        [.055,.17,.17,.26,.55,.76,.855,.918,.955,.967,.975])(np.maximum(0,t-55*i))
    if i:
        train+=.014*np.exp(-((t-1050)/420)**2)
    train+=rng.normal(0,.0012,len(t))
    for j in ([1040,1220,2980,3640,3850,4890] if not i else [1820,4320]):
        train-=rng.uniform(.016,.052)*np.exp(-((t-j)/13)**2)
    for scale,w,al in [(3,5,.19),(1,8,1)]:
        smooth=np.interp(t,[0,100,500,800,1200,1800,6000],[.06,.17,.55,.86,.93,.96,.975])
        yy=np.where(t>2000,smooth+scale*(train-smooth),train)
        line(411+t*327/6000,1558-487*yy,color,w,al)

# D. 任务分组下的检查点准确率及相似度
label(1938,1015,"各任务的响应准确率",55)
label(1432,1377,"任务编号",53,90)
label(1964,1693,"检查点编号",54)
for i,x in enumerate([1578,1996]):
    label(x+164,1096,["指数梯度","梯度下降"][i])
    z=np.full((82,11),.055)
    for start,end,base,slope in [(0,10,.05,.137),(10,14,.24,.17),(14,16,.03,.12),(16,20,.08,.144),(20,22,.03,.115),(22,32,.35,.094),(32,42,.04,.124),(42,52,.2,.092),(52,62,.18,.103),(62,66,.52,.086),(66,74,.53,.092),(74,82,.52,.158)]:
        for j in range(start,end):
            k=np.arange(11)
            onset=(5 if 66<=j<74 else 3 if j>=62 else 2)
            offset=rng.normal(0,.036)
            if j<22:
                offset=.35-.113*(j-start)
            z[j]=np.where(k<onset,.52 if j>=62 else .055,base+offset+slope*(k-onset))
            if 22<=j<62:
                z[j,8:]=np.maximum(z[j,8:], [.83,.91,.97])
            if j in (5,6,7,8,9,14,15,20,21):
                z[j,2:9]=np.linspace(.04,.14,7)
                z[j,9]=.34-.06*(j%5)
            if j in (0,1,10,11,27,28,32,37,41,52,53,56,59,60,61,62,75,78):
                z[j,6:]+=.17
    z[:,10]=1
    matrix(x,1150,327,407,np.clip(z+rng.normal(0,.009,z.shape),0,1),accmap,4.6)
    for jj in [0,50]:
        yy=1153+jj*4.96
        line([x-21,x],[yy,yy])
        if not i:
            label(x-41,yy-9,str(jj),58,align="right")
    for xx,s in [(x+15,"0"),(x+312,"10")]:
        line([xx]*2,[1557,1578])
        label(xx,1608,s,58)
key(2343,1150,20,407,accmap,[(.49,"0.5"),(1,"1.0")],4.6)
label(2594,1357,"两种方法任务准确率的\n余弦相似度",51,90)
left(2798,1094,1577,[(0,"0.9"),(1,"1.0")])
bottom(2810,1589,481,[(0,"0"),(1,"10")],"检查点编号")
for j,row in enumerate([[0,95,187,187,90,81,20,5,4,2,0],[0,18,83,74,65,41,25,8,4,1,0],[0,17,31,54,49,18,7,3,2,1,0],[0,43,82,219,93,66,29,8,4,1,0],[0,15,31,103,57,29,10,3,2,1,0],[0,41,84,127,72,44,17,10,9,3,0]]):
    line(np.linspace(2810,3296,11),1095+np.array(row),"black",11 if j==5 else 8,1 if j==5 else .20)

# E、F. 对数权重分布与标准化累积分布
label(96,2190,"概率密度",56,90)
for i,color in enumerate((blue,red)):
    y=[2154,2470][i]
    left(278,y-[227,221][i],y,[(0,"0.0"),(1,"0.5")])
    x=np.arange(-9.6,1.15,.225)
    if not i:
        heights=190*np.exp(-.5*((x+3.92)/.55)**2)+65*np.exp(-.5*((x+4.55)/1.18)**2)
    else:
        heights=242*np.exp(-.5*((x+4.27)/.71)**2)
    a.bar(290+(x+10)*42.2,-heights*(1+rng.normal(0,.021,len(x))),bottom=y,width=9.45,color=color,alpha=.5 if not i else .71)
    xx=np.linspace(-9.72,1.38,300)
    line(290+(xx+10)*42.2,y-[179,236][i]*np.exp(-.5*((xx+4.3)/[1.03,.75][i])**2),color,8.6,ls=(0,(3.8,1.65)))
bottom(290,2482,506,[(0,"−10"),(1/3,"−6"),(2/3,"−2"),(1,"2")])
label(521,2601,r"$\log |w^{\mathrm{rec}}|$",62)
left(1008,1994,2437,[(0,"0"),(1,"1")])
bottom(1020,2471,491,[(0,"−3"),(.5,"0"),(1,"3")])
label(883,2190,"累积分布",55,90)
label(1266,2600,r"$\log |w^{\mathrm{rec}}|$ 标准分数",54)
v=np.linspace(-3,3,300)
for y,c,ls in [(PchipInterpolator([-3,-2,-1,-.5,0,.5,1,1.6,2,3],[.016,.05,.14,.24,.41,.65,.88,.99,.997,1])(v),blue,"-"),(ndtr(v),red,"-"),(ndtr(v),"black",(0,(3.8,1.65)))]:
    line(1265.5+v*491/6,2437-443*y,c,8.5,ls=ls)
line([1247,1303],[2384]*2,w=5,ls=(0,(3.2,3)))
label(1410,2380,"正态分布",47)

# G、H. 符号翻转次数和拟合优度，浅色表示波动范围
left(1853,1974,2462,[(0,"0"),(.5,"2"),(1,"4")])
left(2725,1986,2458,[(0,"0.00"),(.5,"0.15"),(1,"0.30")])
for x in [1865,2736]:
    bottom(x,2473,491,[(0,"0"),(1,"6000")],"更新次数")
label(1680,2218,"符号翻转次数\n（千次）",48,90)
label(2521,2195,r"$\mathrm{R}^2$",60)
def trajectory(x,y,scale,center,spread,main,other):
    tx=x+t*491/6000
    line(tx,np.full_like(tx,y-1),other,4)
    for f in (-1,1):
        line(tx,y-scale*np.maximum(0,center+f*spread),main,5.5,.47)
    line(tx,y-scale*center,main,8.4)

g=PchipInterpolator([0,250,570,820,1800,3100,4900,5400,6000],[0,.01,1.76,1.55,1.22,1,.84,.55,0])(t)
g*=1+rng.normal(0,.034,len(t))
band=g*rng.uniform(.02,.097,len(t))
for j,h in [(965,1.4),(1053,1.5),(1207,1.36),(1230,1.52),(1310,1.14),(2790,.5),(2990,1.92),(3650,1.61),(3860,2.21),(4120,.71),(4290,1.37),(4900,2.82)]:
    pulse=h*np.exp(-((t-j)/17)**2)
    g+=.32*pulse
    band+=.65*pulse
trajectory(1865,2462,122,g,band,blue,red)
r=PchipInterpolator([0,140,280,620,1000,2300,4600,6000],[.11,.063,.087,.208,.243,.234,.222,.203])(t)
r+=rng.normal(0,.005,len(t))
band=rng.uniform(.002,.015,len(t))
for j,h in [(1050,.067),(1240,.045),(1830,.087),(2360,.062),(3080,.077),(3630,.086),(4330,.111),(4630,.051)]:
    pulse=h*np.exp(-((t-j)/8)**2)
    r-=.34*pulse
    band+=.65*pulse
trajectory(2736,2457,1570,r,band,red,blue)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


