# -*- coding: utf-8 -*-
"""文件交换记录示意图。所有散点及密度均为模拟数据。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon, Circle
from matplotlib.colors import to_rgb, LinearSegmentedColormap
from scipy.stats import gaussian_kde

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


def colors():
    base = ["#1977be","#ff9417","#21b575","#ff1b31","#5083ba","#bd7a37","#e75834","#40a6a3","#718d9e","#5287bc"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        base = [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        base[4:7] = [cmap(t) for t in (.22,.55,.85)]
    return base


blue, orange, green, red, *shades = colors()
ink, gray = "#231f20", "#949699"
rng = np.random.default_rng(8515)
fig = plt.figure(figsize=(2148/144,1182/144))
ax = fig.add_axes([0,0,1,1], xlim=(0,2148), ylim=(1182,0))
ax.axis("off")


def label(x,y,t,s=23,ha="center",r=0,c=ink,bold=False):
    ax.text(x,y,t,ha=ha,va="center",fontsize=s/2,rotation=r,color=c,
            weight="bold" if bold else "normal",linespacing=1.1,zorder=10)


def line(x,y,c=ink,w=2,ls="-",z=3):
    ax.plot(x,y,color=c,lw=w/2,ls=ls,solid_capstyle="butt",zorder=z)


def arrow(x,y,u,v,c=ink,w=2):
    d = np.array([u-x,v-y],float)
    d /= np.linalg.norm(d)
    p = np.array([u,v])
    n = np.array([-d[1],d[0]])
    q = p-14*d
    line([x,u-10*d[0]],[y,v-10*d[1]],c,w)
    ax.add_patch(Polygon([p,q+n*6,p-11*d,q-n*6],fc=c,ec="none",zorder=4))


def rect(x,y,w,h,c,edge=ink,lw=2):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw/2,zorder=5))


def dot(x,y,r,c):
    ax.add_patch(Circle((x,y),r,fc=c,ec=ink,lw=1,zorder=6))


for x,y,t in [(0,14,"a"),(1594,14,"b"),(0,597,"c"),(1626,597,"d")]:
    label(x,y,t,33,"left",bold=True)

# 两个文件夹与交换记录
arrow(84,419,84,75)
line([84,362],[418,418])
label(54,247,"距今时间",r=90)
line([118,220,321],[421,95,421],w=4.5)
for x,i in [(118,1),(321,2)]:
    dot(x,421,10,ink)
    label(x,453,str(i))
for x,y,u,v,k in [(199,218,262,174,blue),(188,365,141,298,green)]:
    rect(x,y,46 if k==blue else 57,21,k)
    a = 255 if y==218 else 376
    line([u,v],[a,a],gray,4,(0,(1.7,1.1)))
    arrow(v+np.sign(u-v)*12,a,v,a,gray)
rect(95,274,290,62,"white")
label(240,304,"文件夹之间的\n双向文件交换")
for x,t in [(541,"近期传入文件\n具有较长的\n相同编号段"),(749,"较早文件的\n编号段被新\n记录分隔")]:
    label(x,45,t)
for l,h in [(494,587),(707,744),(747,791)]:
    arrow(l,105,h,105)
    arrow(h,105,l,105)
for y,t in [(135,"文件 01"),(222,"文件 02")]:
    line([461,810],[y,y])
    for x,k in [(507,green),(721,blue)]:
        rect(x,y-8,64,16,k)
    label(822,y,t,ha="left")
label(822,177,"编号差异",ha="left",c=red)
for x in [471,481,500,581,599,614,622,635,650,675,697,706,744,790,800]:
    line([x,x],[147,206],red,3)
for x,y,v in [(539,149,206),(758,205,149)]:
    line([x,x],[y,v],gray,3,"--")
    arrow(x,v+np.sign(y-v)*13,x,v,gray)
arrow(506,478,506,274)
arrow(505,478,754,478)
label(462,376,"连续相同编号段的\n预期长度",r=90)
label(630,503,"文件存放时间")
x = np.linspace(519,715,140)
def decline(x):
    return 478-162*np.exp(-((x-519)/71)**.88)
line(x,decline(x),w=4)
for x,c in [(542,green),(654,blue)]:
    dot(x,decline(x),8,c)
rect(598,284,843-598,105,"white",lw=1.5)
label(706,315,"更新\n频率",22)
label(633,350,"时间",21)
label(795,334,"1")
label(795,368,"长度",21)
line([758,833],[352,352],w=1.5)
for a,b in [(669,744),(744,669)]:
    arrow(a,352,b,352,w=1.5)

# 两组模拟分布与分位点
arrow(1026,380,1026,79)
arrow(1025,380,1502,380)
label(996,230,"概率（%）",r=90)
label(1460,410,"编号段长度")
rect(1288,39,240,115,"#e6e7e8","none")
label(1408,96,"汇总每对文件的\n最长相同\n编号段")
for y,t,k in [(198,"文件夹内\n文件对",orange),(265,"文件夹间\n文件对",blue)]:
    line([1342,1375],[y,y],k,3)
    label(1450,y,t)
for w,k in [(101,blue),(336,orange)]:
    t=np.linspace(0,1,500)
    line(1026+w*t,380-237*(1-t**1.55)**.58,k,4.4)
    x=1026+w*(1-(52/237)**(1/.58))**(1/1.55)
    dot(x,328,9.5,ink)
    line([x,x],[328,452],ink,2,"--")
line([1026,1500],[328,328],ink,2,(0,(3.8,4)))
label(1480,346,"$L_{99}$")
arrow(1326,451,1137,451)
label(1235,496,"推算的文件夹间\n独立维护时间")

# 对数坐标上的经验尾部分布
label(1607,273,"概率（%）",r=90)
for j,y in enumerate([53,289]):
    label(1857,y-26,["文件组甲","文件组乙"][j])
    line([1696,1696,2018],[y,y+196,y+196],w=1.5)
    for i,v in enumerate(["100","10","1","0.1"]):
        h=y+i*196/3
        label(1679,h,v,23,"right")
        line([1687,1696],[h,h],w=1.4)
    for m,c in enumerate([blue,orange]):
        anchors=[[[1696,1765,1796,1807,1821,1835,1843],[1696,1770,1857,1898,1924,1945,1950]],
                 [[1696,1758,1814,1841,1879,1916,1928],[1696,1758,1814,1841,1876,1909,1918]]][j][m]
        heights=np.r_[0,-65.33*np.log10(np.arange(520,0,-1)/520),196]
        heights[-1]=196
        u=np.interp(heights,[0,1,12,70,100,145,196],anchors)
        u=np.maximum.accumulate(u+rng.normal(0,1.7,len(u)))
        ax.step(np.r_[1696,u,2018],y+np.r_[0,heights,196],where="post",color=c,lw=3,zorder=2)
    line([1696,2018],[y+130.5]*2,"black",2.2,(0,(3.8,3.8)))
    label(1707,y+168,[r"$P_{c}<10^{-4}$",r"$P_{c}=0.82$"][j],26,"left")
for x,i in zip([1696,1857,2018],[2,3,4]):
    line([x,x],[485,494],w=1.4)
    label(x,517,"$10^{%s}$"%i,26)
label(1857,551,"编号段长度（位）")
for y,c,t in [(317,blue,"不同文件夹之间"),(351,orange,"同一文件夹内部")]:
    line([1875,1902],[y,y],c,6)
    label(1914,y,t,22,"left")

# 模拟文件对的二维分布，坐标直接使用画布上的对数间距
for j,left in enumerate([119,645,1172]):
    label(left+218,624,["目录甲与目录乙","目录丙与目录丁","目录戊与目录丁"][j])
    line([left,left,left+436],[637,1074,1074],"black",1.35)
    for delta,v in [(48,"300"),(190,"1,000"),(320,"3,000")]:
        line([left+delta]*2,[1074,1082],w=1.3)
        label(left+delta,1101,v)
        line([left-9,left],[1074-delta]*2,w=1.3)
        label(left-15,1074-delta,v,23,"right")
    label(left+218,1142,"文件夹内的 $L_{99}$（位）")
    line([left+2,left+416],[1072,658],"black",3,(0,(3,3)))
    groups=[
        [(170,124,36,45,.42,203),(279,162,46,43,.06,92),(235,94,46,36,.1,31)],
        [(148,98,36,43,.4,15),(210,167,42,44,.54,14),(268,231,46,49,.55,20)],
        [(144,131,34,41,.54,17),(211,203,37,38,.62,20),(275,254,42,34,.43,16)]
    ][j]
    a,b=np.mgrid[0:436:240j,0:436:240j]
    field=np.zeros_like(a)
    for u,v,sx,sy,rho,n in groups:
        xx,yy=(a-u)/sx,(b-v)/sy
        field+=np.exp(-.5*(xx**2+yy**2-2*rho*xx*yy)/(1-rho**2))*(n**.55)
        pts=rng.multivariate_normal([u,v],[[sx*sx,rho*sx*sy],[rho*sx*sy,sy*sy]],n)
        pts=pts[(pts.min(axis=1)>8)&(pts.max(axis=1)<407)]
        ax.scatter(left+pts[:,0],1074-pts[:,1],s=9.6,c="black",lw=0,zorder=6)
    cm=LinearSegmentedColormap.from_list("tone",[(1,1,1),shades[j]])
    ax.contourf(left+a,1074-b,field/field.max(),levels=np.linspace(.062,1,11)**1.02,
                colors=cm(np.linspace(.24,1,10)),zorder=1)
    label(left+300,1045,["$P<10^{-4}$","$P=0.01$","$P=0.41$"][j],26,"left")
label(12,855,"文件夹间的 $L_{99}$（位）",22,r=90)
label(415,683,"近期传入\n的文件",22,r=45)
label(501,767,"独立维护\n时间较长",20,r=-45)
arrow(424,749,485,689)
arrow(449,757,510,818)
for x,y,u,v,t in [(335,805,338,830,"文件 037"),(917,682,989,731,"文件 081"),(917,715,986,730,"文件 053"),(888,749,948,772,"文件 126"),(1477,694,1512,738,"文件 081"),(1443,734,1475,771,"文件 053")]:
    label(x,y,t,23,"right")
    line([x-6,u],[y+12,v],"black",1.5)
    ax.scatter(u,v,s=9.6,c="black",lw=0,zorder=7)

# 三组分布和单条记录
line([1822,1822,2128],[600,1074,1074],"black",1.4)
for i,(y,n,title) in enumerate([(689,319,"目录甲与目录乙"),(837,50,"目录丙与\n目录丁"),(985,58,"目录戊与\n目录丁")]):
    label(1804,y,title+"\n"+r"$(n="+str(n)+")$",23,"right")
    line([1814,1822],[y,y],w=1.4)
    k=shades[3+i]
    data=[np.r_[rng.normal(2023,40,265),rng.uniform(1815,2115,54)],
          np.r_[rng.normal(1933,71,42),rng.uniform(1822,2065,8)],
          np.r_[rng.normal(1839,21,34),rng.uniform(1850,2000,24)]][i]
    data=np.clip(data,1823,[2113,2063,1998][i])
    grid=np.linspace(1822,data.max(),200)
    h=gaussian_kde(data)(grid)
    h=h/h.max()*[37,22,66][i]
    ax.fill_between(grid,y-h,y+h,fc=.45+.55*np.array(to_rgb(k)),ec=k,lw=1.5,zorder=1)
    med=np.median(data)
    span=np.interp(med,grid,h)
    line([med]*2,[y-span,y+span],k,3)
    ax.scatter(data,y+rng.uniform(-36,36,n),color=k,s=10.8,lw=0,zorder=4)
for x,t in [(1822,r"$\leq 1$"),(1975,"10"),(2128,"100")]:
    line([x,x],[1074,1082],w=1.3)
    label(x,1101,t)
line([2128,2128],[690,985],w=1.2)
for y in (837,984):
    line([2110,2129],[y,y],w=1.2)
label(2143,837,"***",24,r=90)
label(1975,1154,"估计独立维护时长\n（月）",22)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

