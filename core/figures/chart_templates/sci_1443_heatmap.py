# -*- coding: utf-8 -*-
"""四组信号筛选与聚类示意。所有排名及矩阵均为可复现的模拟数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap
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

rng = np.random.default_rng(8991)
colors = ["#80a9cd", "#ee4222", "#e59c10", "#afafb0", "#f5f2df", "#d9e6ef", "#f8dcd5", "#f9eddf"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    p = list(get_palette("auto"))
    colors = [p[i % len(p)] for i in range(len(colors))]
blue, red, orange, gray, yellow, sky, peach, cream = colors
cmap = LinearSegmentedColormap.from_list("signal", ["white", "#f9c4ba", "#f48e79", red], 22)
if os.getenv("NMA_FIG_CMAP"):
    cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"], 22)

fig = plt.figure(figsize=(1600/144, 1726/144))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1600), ylim=(1726, 0))
ax.axis("off")

def label(x, y, s, size=20, ha="center", color="black", **kw):
    ax.text(x, y, s, fontsize=size/2, ha=ha, va="center", color=color, **kw)

def diagonal(x, y, s):
    # 以固定字距排版斜列，数字编号成对保留
    chars = list(s[:-2])+[s[-2:]] if s[-2:].isdigit() else list(s)
    for j,ch in enumerate(reversed(chars)):
        label(x-19*j, y+19*j, ch, 17, rotation=45)

def box(x, y, w, h, fc="none", ec="none", lw=1.5, r=0):
    args = dict(facecolor=fc, edgecolor=ec, linewidth=lw/2)
    if r:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", **args))
    else:
        ax.add_patch(Rectangle((x, y), w, h, **args))

def line(x, y, u, v, width=1.6):
    ax.plot([x, u], [y, v], color="black", lw=width/2)

def dots(x, y, d, color, alpha=1):
    ax.scatter(x, y, s=(d/2)**2, c=color, linewidths=0, alpha=alpha, zorder=2)

def scale(x, y, w, h, title, top):
    label(x+w/2, y-23 if top<4 else y-39, title, 21)
    for i in range(20):
        box(x, y+h*i/20, w, h/20+.3, cmap(1-i/19))
    box(x, y, w, h, ec="black", lw=1)
    for i in range(int(top)+1):
        v = y+h*(1-i/top)
        line(x+w, v, x+w+5, v, 1)
        label(x+w+15, v, str(i), 20, "left")

box(4, 4, 1592, 1718, ec="#535353")
for x, y, s in [(28,38,"A"),(855,38,"B"),(28,1140,"C"),(771,1140,"D")]:
    label(x, y, s, 52)

# A 各系统内按变化倍数排序，突出高分信号
systems = ["系统二信号抑制", "系统三信号抑制", "系统四输出抑制", "系统五信号抑制", "系统一信号抑制", "系统二信号激活"]
for i, top in enumerate([36,210,384.5,559,733.5,908]):
    start = [650,604,731,716,650,664][i]
    box(start, top, 809-start, 157, yellow)
    box(84, top, 725.5, 157, ec="#242424")
    zero = top+150
    tick = [35.5,37,22.4,22.4,37,37][i]
    for j in range(4):
        n = j*(2 if i in (2,3) else 1)
        y = zero-tick*n
        line(77,y,84,y)
        label(69,y,str(n),20,"right")
    x = np.linspace([136,145,147,186,156,143][i],777,3600)
    u = np.maximum(0,(x-[365,215,515,662,420,310][i])/(777-[365,215,515,662,420,310][i]))
    amp = u**[1.3,.8,2,3,1.5,1.5][i]
    dy = amp*(rng.exponential([4,6,6,3,5,4][i],len(x))+rng.random(len(x))*[6,10,4,1,3,1][i])
    dy += (rng.random(len(x))<.22)*u**4*rng.exponential([13,10,22,9,10,8][i],len(x))
    dots(x,zero-np.minimum(dy,135),7,gray,.33)
    count = [36,46,61,35,36,23][i]
    x = 777-(777-start)*rng.random(count)**[2,1.5,1,2.1,2,2][i]
    y = top+15+np.maximum(0,rng.uniform(-.85,1,count))*[85,86,106,104,86,84][i]
    dots(x,y,10.5,blue,.8)
    dots([733,718,770,756,754,776][i],top+15,12,red)
    label(98,top+25,systems[i],26,"left")
    label([638,600,718,729,649,653][i],top+[27,23,19,25,36,32][i],
          f"信号{i+1:02d}"+(" " if i<4 else "\n")+f"（组{[12,31,7,24,9,18][i]:02d}）",22,"right",red)
label(32,555,"−log10（误发现率）",20,rotation=90)
for j in range(5):
    x = 94+171.5*j
    line(x,1065,x,1074)
    label(x,1087,str(max(1,4000-j*1000)))
label(468,1116,"变化倍数对数排名（从高到低）")

# B 按信号响应模式分组
bounds = [18.5,237.5,261.5,279,378,482,505.5,644.5,726,859,969]
groups = ["系统一信号抑制","系统一、二、五\n信号共同抑制","系统一信号抑制\n系统二信号激活","系统二信号抑制",
          "系统二、三共同抑制","系统二、三、四共同抑制","系统三信号抑制","系统四输出抑制","系统五信号抑制","系统二信号激活"]
for k,(a,b) in enumerate(zip(bounds,bounds[1:])):
    n = round((b-a)/5.8)
    for col,mean in [{0:.65},{0:.58,1:.41,4:.55},{0:.51,5:.43},{1:.49},{1:.46,2:.66},{1:.6,2:.87,3:.35},{2:.56},{3:.35},{4:.62},{5:.4}][k].items():
        vals = np.clip(rng.normal(mean,.15 if col not in (3,5) else .06,n),.08,1)
        if k==1: vals[0]=0
        if k==5: vals[0]=0 if col!=3 else .34
        for row,val in enumerate(vals):
            box(1129+55.7*col,a+row*(b-a)/n,55.8,(b-a)/n+.2,cmap(val))
    label(1086 if k in (1,2) else 1113, {1:227,2:285}.get(k,(a+b)/2+4), groups[k],19.5,"right")
for col,y,val in [(2,250,.34),(2,262,.53),(0,418,.75),(5,401,.28),(5,512,.41),(5,518,.41),(5,535,.45),(5,541,.45),(5,564,.45),(5,627,.32),(1,727,.27),(3,767,.32),(2,847,.58),(4,888,.4),(4,917,.53)]:
    box(1129+55.7*col,y,55.6,5.7,cmap(val))
box(1129,18.5,334.2,950.5,ec="black")
for y in bounds[1:-1]:
    line(1129,y,1463,y,2)
line(1096,234,1129,249,1)
line(1096,290,1129,271,1)
for j,y in enumerate([549,664,769,850]):
    line(1464,y,1479,y,3)
    label(1526,y,f"信号{j+7:02d}\n（组{j+21}）",19)
for j,s in enumerate(["系统一信号抑制", *systems[:4], systems[5]]):
    diagonal(1150+57*j,995,s)
scale(1494,60,31,167,"对数比",3.5)

# C 两类系统的筛查排名
for j,x in enumerate([95,460]):
    box(x-15 if not j else x+7,1167,296 if not j else 250,37,[cream,peach][j])
    label(x+132,1185,["系统一信号抑制筛查","系统三信号抑制筛查"][j],22)
    line(x-13,1238,x-13,1505,2)
    line(x,1519,x+265,1519,2)
    step = [6.7,5.24][j]
    for t in range(5+j):
        y=1505-t*10*step
        line(x-20,y,x-13,y,2)
        label(x-24,y,str(t*10),20,"right")
    for t in range(5):
        line(x+t*66.25,1519,x+t*66.25,1526,2)
        label(x+t*66.25,1538,str(max(1,t*1000)))
    label(x+132,1562,"排名")
    rank=np.arange(1,3640)
    score=10*rank**(-.19)-2.1*rank/3640
    dots(x+rank*.06625,1505-step*score,4,gray,.38)
    dots(x+np.arange(28)*.1,1505-step*np.array([40 if not j else 26,22,19,18,17,15.5,12,11,*np.linspace(8,4,20)]),12,"black",.66)
    if not j:
        dots([96]*4,1505-step*np.array([26,21.4,19.5,13.4]),16,orange,.9)
        dots(97,1467,16,orange)
        label(108,1312,"信号11（组02）",19,"left",orange)
        label(116,1462,"信号11（组06）",19,"left",orange)
    else:
        dots([460]*8+[487], [1237,1299,1363,1389,1396,1418,1461,1472,1494],16,"#ee664c" if red=="#ee4222" else red)
        dots([470,476,569,577,625,645,676],[1490,1492,1500,1500,1502,1503,1504],16,blue,.94)
        label(476,1236,"信号02（组31）",19,"left",red)
        label(630,1471,"信号02（组06）",19,"left",blue)
label(32,1370,"−log10（筛查评分）",20,rotation=90)
box(106,1601,226,46,"#eee",r=10)
box(472,1592,240,72,"#eee",r=10)
for x,y,c,s in [(137,1620,orange,"信号11（系统组）"),(490,1610,red,"高强度组的信号02"),(490,1643,blue,"低强度组的信号02")]:
    dots(x,y,11,c)
    label(x+11,y,s,19,"left")

# D 功能簇与相似信号组的对应关系
box(771,1183,242,246,sky,r=28)
box(935,1433,573,235,"#eee",r=26)
label(892,1163,"功能聚类",23,color=blue)
for j,k in enumerate([0,3,4,5,6,7]):
    label(1008,1203+41*j,groups[k],19,"right")
for row,vals in enumerate([{0:.56,1:1.,2:.48,3:.54,5:.36},{4:.82,5:1.,7:.31},{6:.83,7:1.},{7:.53},{8:1.},{9:1.}]):
    for col,val in vals.items():
        box(1018.5+49*col,1183+41*row,49,41,cmap(val),"#333",.9)
for i,s in enumerate(["输出信号组01","系统一响应组02","反向调节信号分组03","输入信号组04","系统二信号调节分组05","复合响应组06","调节组07","复合响应组08","信号组09","输出组10"]):
    diagonal(1036+49*i,1456,s)
label(1204,1691,"信号相似性分组",23,color="#444")
scale(1534,1246,27,150,"误发现率\n（−log10）",5)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

