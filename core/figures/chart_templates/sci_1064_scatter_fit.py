"""双通道散点分布示意。点云是按参考外观模拟的示例数据。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, Polygon
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.pad_inches"] = 0.0
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

w,h = 1091,909
fig = plt.figure(figsize=(w/144,h/144))
ax = fig.add_axes([0,0,1,1],xlim=(0,w),ylim=(h,0))
ax.axis("off")
ink,gray,edge,green,rim,red,blue = "#181818","#d8d8d8","#717171","#64ab27","#146524","#ff0707","#6391d0"
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = get_palette("auto")
    red, blue, green, gray, rim, edge = [pal[i%len(pal)] for i in [2,0,1,4,3,5]]
if os.getenv("NMA_FIG_CMAP"):
    cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    red,blue = cmap(.25),cmap(.78)

def label(x,y,s,size=44,align="center",**kw):
    ax.text(x,y,s,ha=align,va="center",fontsize=size/2,color=ink,**kw)

def line(x,y,lw=2.5):
    ax.plot(x,y,color="#100e09",lw=lw/2,solid_capstyle="butt",zorder=3)

def arrow(x,y,end,start=None):
    if start is not None:
        line([x,x],[start,y+2],4)
    line([x,end-19],[y,y],4)
    ax.add_patch(Polygon([[end,y],[end-22,y-10],[end-22,y+10]],color="#100e09",lw=0))

def cluster(x,y,count):
    # 六个带中心环的抽象徽标
    for j,(u,v,a) in enumerate([(22,-48,0),(-26,-34,-8),(39,-7,27),(18,23,7),(-28,34,37),(0,2,0)]):
        fill,border = (green,rim) if j>=6-count else (gray,edge)
        t = np.linspace(0,2*np.pi,180)
        r = 1 + .74*(.5+.5*np.cos(6*t+.55))**3
        theta = np.deg2rad(a)
        dx,dy=24*r*np.cos(t),18*r*np.sin(t)
        xx=x+u+dx*np.cos(theta)-dy*np.sin(theta)
        yy=y+v+dx*np.sin(theta)+dy*np.cos(theta)
        ax.add_patch(Polygon(np.c_[xx,yy],fc=fill,ec=border,lw=.72))
        ax.add_patch(Ellipse((x+u,y+v),16,10,angle=a,fc="none",ec=border,lw=.7))

label(45,66,"G",62,"left",weight="bold",family="DejaVu Sans")
label(111,165,"1.  系统状态对比",47,"left")
cluster(158,288,0)
label(304,244,"基准组",42)
arrow(248,274,493)
arrow(152,451,210,364)
arrow(136,659,210,362)
for y,n,s in [(451,1,"状态一"),(654,6,"状态二")]:
    label(277,y-96,s,41)
    cluster(277,y,n)
    arrow(384 if n==1 else 376,y-5 if n==1 else y+4,491 if n==1 else 482)
label(130,763,"2.  对比分布特征",46,"left")
label(130,823,"识别目标信号簇",46,"left")
rng=np.random.default_rng(8591)

def cloud(top,second):
    # 各组共享靠近零值的窄带，右侧分布的密度与偏度不同。
    def dots(x,colour,spread=0):
        n=len(x)
        v=rng.beta(2.15,1.55,n)
        y=top+52+spread+v*(184-spread)+rng.normal(0,4,n)
        mask=(x>608)&(x<998)
        ax.scatter(x[mask],y[mask],s=.165,c=[colour],marker="s",linewidths=0)
    if second:
        dots(rng.normal(900,27,5600),blue,34)
        dots(rng.normal(858,49,3100),blue,42)
        dots(rng.uniform(693,842,1400),blue,48)
        dots(rng.normal(697,4,1900),blue,38)
    else:
        dots(696+rng.exponential(36,420),"#141313",40)
        dots(696+rng.exponential(76,520),red,43)
    dots(695+rng.exponential(9,850),"#080808",40)
    dots(rng.normal(695,1.25,3300),"#070707",33)
    if not second:
        dots(695+rng.exponential(4,1600),red,35)
        dots(rng.normal(695,1.4,2900),red,33)
    b=top+280
    ax.add_patch(Rectangle((606,top),393,280,fill=False,ec="#12110e",lw=1.1))
    gx,gy=(929,top+82) if second else (832,top+68)
    ax.add_patch(Rectangle((gx,gy),999-gx,b-24-gy,fill=False,ec="#12110e",lw=1.3))
    for i in range(1,11):
        yy=b-280*np.log10(i)
        line([606-(11 if i in (1,10) else 7 if i in (2,5) else 4),606],[yy,yy])
    for xx,s in zip([630,695,759,868,960],["10⁻³","0","10³","10⁴","10⁵"]):
        line([xx,xx],[b,b+16])
        if second:
            label(xx,b+34,s,40,family="DejaVu Sans")
    label(591,top+6,"10⁴",38,"right",family="DejaVu Sans")
    label(591,b-17,"10³",38,"right",family="DejaVu Sans")
    label(550,top+118,"信号强度",42,rotation=90)
    label(989,top+19,"状态二  9.3%" if second else "状态一  0.50%",29,"right")
    label(989,top+50,"基准组  0.0%" if second else "基准组  0.12%",29,"right")

cloud(150,False)
cloud(454,True)
label(797,833,"响应幅度（相对单位）",47)
out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")


