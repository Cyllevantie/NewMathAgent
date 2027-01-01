# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
import numpy as np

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
plt.rcParams["path.simplify"] = False


def colors():
    base = ["#0000ff", "#ff0000", "#00b551", "#009000", "#dd2aff", "#233fff"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in [0,1,2,3,4,0]]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.05,.8,.52,.42,.95,.05])
    return base


blue, red, guide, green, violet, cobalt = colors()
W, H = 1599, 1276
fig = plt.figure(figsize=(W/144,H/144))
def caption(x,y,s,size=26,**kw):
    fig.text(x/W,1-y/H,s,fontsize=size/2,va="center",ha="center",**kw)


def frame(x,y,w,h,xlim,ylim,xt,yt):
    ax = fig.add_axes([x/W,1-(y+h)/H,w/W,h/H],xlim=xlim,ylim=ylim)
    ax.set_xticks(xt)
    ax.set_yticks(yt)
    ax.tick_params(labelsize=11.5,length=5,width=.65,pad=5)
    for edge in ax.spines.values():
        edge.set_linewidth(.7)
    return ax


for x,y,key in [(21,15,'a'),(854,15,'b'),(15,660,'c'),(859,660,'d')]:
    caption(x,y,key,38,fontname="DejaVu Sans",weight="bold")

a = frame(113,26,632,508,(-5,88),(-19,300),range(0,81,10),range(0,301,50))
a.tick_params(direction='in',pad=6)
caption(430,600,"压力（巴）")
caption(23,281,"总吸附量（标准状态，厘米³/厘米³）",rotation=90)
caption(671,280,"可释放容量",rotation=270)
# 按图中压力与容量刻度估读两组升压和降压支路。
p = [0,.5,1,1.5,2,3,4,5,7,8.5,10,12,15,17.5,20,22.5,25,27.5,30,31.5,33,35,37.5,40,42.5,45,47.5,50,52.5,55,57.5,60,62.5,65,70,75,80]
up1 = [0,3,5,7,9,12,14,16,20,22,24,27,32,39,103,113,119,130,161,173,182,190,196,202,206,211,215,219,224,228,232,236,239,243,249,255,262]
up2 = [0,4,7,9,11,14,17,20,22,25,28,30,34,36,42,56,118,126,131,133,136,140,144,148,153,174,205,220,226,231,235,239,242,246,253,260,266]
down1 = [(0,0),(.5,3),(1,6),(1.5,8),(2,9),(4,12),(5,17),(6.25,21),(8.5,29),(10,46),(11.5,80),(13,112),(15,127),(16.5,134),(18,141),(20,149),(25,166),(30,180),(35,191),(40,202),(45,211),(50,219),(55,228),(60,236),(65,243),(70,249),(75,255),(80,262)]
down2 = [(0,0),(1,7),(3,15),(5,18),(7,21),(10,24),(12,29),(15,34),(16.5,38),(18,44),(20,59),(22.5,113),(25,162),(30,183),(35,195),(40,205),(45,214),(50,223),(55,231),(60,239),(65,246),(70,253),(75,260),(80,266)]
for idx,(c,label,xy,filled) in enumerate([
    (blue,"方案甲吸附",list(zip(p,up1)),True),(blue,"方案甲解吸",down1,False),
    (red,"方案乙吸附",list(zip(p,up2)),True),(red,"方案乙解吸",down2,False)]):
    style = dict(color=c,marker="o",ms=7.9,mew=1.1,mfc=c if filled else "white",lw=1.08)
    a.plot(*zip(*xy),**style,zorder=[5,6,4,3][idx])
    y = [67,97,130,160][idx]
    a.plot([6.2,10.1,14], [300-(y-26)*319/508]*3,markevery=[1],**style)
    caption(318,y,label,23)
for x in [4.75,35,64.7]:
    a.axvline(x,color=guide,lw=2.2,ls=(0,(5.8,4.2)),zorder=7)
for y in [14,193,243]:
    a.axhline(y,color=guide,lw=2.2,ls=(0,(5.8,4.2)),zorder=7)

b = frame(953,26,633,509,(95,220),(120,275),range(100,221,20),range(120,271,30))
b.tick_params(direction="in",pad=6)
caption(1267,600,"可释放容量（标准状态，厘米³/厘米³，5–35 巴）",25)
caption(849,279,"可释放容量\n（标准状态，厘米³/厘米³，5–65 巴）",25,rotation=90)
# 点及引线终点按原图标尺换算至数据坐标。
def coord(x,y):
    return 95+(x-953)*125/633,120+(535-y)*155/509


def symbol(x,y,kind):
    u,v=coord(x,y)
    if kind==0:
        b.scatter(u,v,s=76,c=[blue],lw=0,zorder=3)
        for j in range(8):
            col=np.array(to_rgb(blue))
            b.scatter(*coord(x-2.5,y-2.5),s=(4.7-j*.5)**2,c=[col+(1-col)*(.11+j*.116)],lw=0,zorder=4)
    else:
        b.plot(u,v,marker=['o','s','^','*'][kind],ms=[8,7,10,12][kind],
               color=[blue,green,violet,red][kind],mew=.6,zorder=5)


points=[
(1059,298,1054,283),(1064,324,1022,324),(1034,341,1007,342),
(1018,370,1016,395),(1049,364,1071,383),(1079,334,1073,357),
(1104,335,1096,318),(1105,338,1122,363),(1120,413,1117,429),
(1029,482,1066,485),(1155,328,1153,344),(1165,305,1136,300),
(1170,301,1197,294),(1180,328,1199,359),(1196,331,1225,337),
(1186,249,1147,250),(1211,278,1172,276),(1236,242,1237,227),
(1236,282,1253,261),(1231,315,1260,318),(1231,305,1263,303)]
for i,(x,y,lx,ly) in enumerate(points,1):
    if i in [2,4,5,6,7,8,14,19]:
        end=(x,ly-np.sign(ly-y)*7) if i!=2 else (1049,y)
        b.plot(*zip(coord(x,y),coord(*end)),color="black",lw=1.5)
    symbol(x,y,0)
    caption(lx,ly,f"样本{i:02}",10.5)
for kind,x,y,lx,ly,s,c in [
    (1,1257,282,1288,282,"动态甲",green),(1,1232,305,1308,303,"动态乙",green),
    (1,1191,390,1237,392,"动态丙",green),(2,983,292,992,312,"结构甲",violet),
    (2,988,407,993,426,"结构乙",violet),(3,1084,183,1085,157,"方案乙（298 开）",red),
    (3,1150,84,1148,59,"方案乙（273 开）",red),(3,1348,189,1348,162,"方案甲（298 开）",red),
    (3,1535,81,1529,56,"方案甲（273 开）",red)]:
    symbol(x,y,kind)
    caption(lx,ly,s,14 if kind==3 else 10.5,color=c)
for i,(y,s) in enumerate([(403,"刚性框架"),(433,"动态框架"),(460,"共价框架"),(492,"本研究")]):
    symbol(1364,y,i)
    b.text(*coord(1383,y+1),s,fontsize=11.5,va='center')

for k,(x,y,w,h,c) in enumerate([(113,678,633,510,cobalt),(952,677,634,513,red)]):
    ax=frame(x,y,w,h,(-6,105),(-10,115),range(0,101,20),range(0,101,20))
    caption(x+w/2,1260,"循环次数")
    caption(x-96 if k==0 else x-92,933,"可释放容量（%）",31,rotation=90,color=c)
    t=np.arange(101)
    low = (0.15*t/100 if k else 4.45*(1-(1-t/100)**1.55)).astype(float)
    low[0]=-1
    high = 100-(2.8*t/100+.9*(t/100)**4) if k else 100+.18*np.sin(t/24)-.13*(t/100)**5
    signal = np.column_stack([low,high]).ravel()
    ax.plot(np.linspace(0,100.5,len(signal)),signal,color=c,lw=1.69,solid_joinstyle="round")
    ax.plot([.238,.306],[.94 if k else .93]*2,transform=ax.transAxes,color=c,lw=1.65)
    ax.text(.326,.94 if k else .93,"目标组分变压吸附循环",transform=ax.transAxes,fontsize=11.5,va="center")

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.01,facecolor="#FFFFFF")
plt.close(fig)

