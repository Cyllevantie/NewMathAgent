# -*- coding: utf-8 -*-
"""荧光光谱与能级跃迁。光谱按图中控制点估读，不代表实验原始值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon
from scipy.interpolate import PchipInterpolator

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                  "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["mathtext.default"] = "regular"

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.1,.85,.55])
    return ["#101015", "#ef8951", "#2066ad"]

black, orange, blue = colors()
fig = plt.figure(figsize=(8.85, 7.41))
ax = fig.add_axes([0,0,1,1], xlim=(0,885), ylim=(741,0))
ax.axis("off")
def line(x,y,c="black",w=1.3,**kw):
    ax.plot(x,y,color=c,lw=w*.72,solid_capstyle="butt",**kw)
def label(x,y,s,size=29,align="center",**kw):
    ax.text(x,y,s,fontsize=size*.72,ha=align,va="center",**kw)
def latin(x,y,s,size=29,align="center",**kw):
    label(x,y,s,size,align,fontfamily="Arial",**kw)

label(38,52,"b",33,"left",weight="bold",fontfamily="DejaVu Sans")
line([171.4,171.4,845],[75,603,603])
line([630.6,630.6],[75,603],w=1.8)
for j in range(8):
    v = j*2.5
    y = 574.5-28.53*v
    line([155,171.4],[y,y])
    latin(143,y+1,f"{v:.1f}" if j else "0",align="right")
for v in [-20,0,20]:
    x = 362.7+7.65*v
    line([x,x],[603,619])
    latin(x,642,str(v).replace("-","−"))
label(401,684,"激光频率偏移（吉赫兹）",27)
label(53,339,"荧光强度（任意单位）",26,rotation=90)

# 以版面坐标标定峰位，分别拟合三条不对称谱线。
knots = [
[(172,574),(228,574),(279,573),(318,571),(344,564),(362,560.5),(389,569),(419,571),
 (448,569),(458,566),(478,546),(502,565),(528,570),(566,573),(595,570),(630,572)],
[(172,574),(244,573),(287,570),(309,564),(321,555),(333,534),(341,497),(348,434),
 (353,357),(358,250),(362,174),(365,190),(368,241),(372,316),(376,369),(380,451),
 (385,497),(392,531),(400,547),(415,557),(435,566),(451,563),(460,557),(478,532),
 (486,535),(501,553),(507,555),(522,543),(542,562),(561,569),(591,561),(613,568),(630,568)],
[(172,573.5),(226,572.5),(266,570),(294,564),(310,555),(319,543),(327,519),(332,503),
 (337,464),(343,382),(348,245),(352,169),(355,141),(358,179),(362,241),(366,304),
 (369,363),(373,440),(380,491),(386,526),(395,547),(411,560),(432,565),(450,561),
 (459,556),(467,540),(479,519),(487,526),(500,549),(512,542),(527,553),(541,565),
 (561,569),(580,562),(596,564),(612,568),(627,566),(630,563)]]
rng = np.random.default_rng(8535)
for i,(control,c) in enumerate(zip(knots,[black,orange,blue])):
    xx, yy = np.array(control).T
    x = np.linspace(xx[0],xx[-1],960)
    y = PchipInterpolator(xx,yy)(x)
    noise = rng.normal(size=x.size)
    amplitude = .16 if not i else np.interp(x,[172,303,333,370,396,452,480,630],[.55,1,2.4,3,1,.8,1.5,1])
    line(x,y+noise*amplitude,c,4.8)

for y,s,c in [(199,"无微波",black),(232,"微波 ZY",orange),(264,"微波 ZX",blue)]:
    line([449,499.5],[y,y],c,4.7)
    label(511,y-1,s,26,"left")
for x,y,s in [(356,102,"XX′"),(408,142,"YY′"),(480,476,"ZZ′")]:
    latin(x,y,s,29,style="italic")
for x,y in [([353,353],[136.5,118]),([366,384],[171,150]),([475.5,475.5],[510.5,492])]:
    line(x,y,w=4.7,ls=(0,(1, .9)))

# 两组能级，跃迁箭头和微波耦合环。
shade = "#f2f2f2"
for top,h in [(107,108),(380,193)]:
    ax.add_patch(Rectangle((656,top),136,h,fc=shade,ec="none"))
for y,sub in [(107.5,"1z′"),(181,"1y′"),(211,"1x′"),(380,"0x"),(431.8,"0y"),(572.5,"0z")]:
    line([656,792],[y,y],"#818181",2.15)
    latin(797,y+5+{"1y′":-2,"1x′":2}.get(sub,0),"$\\mathit{T}_{"+sub+"}$",29,"left")

def head(x,y,dx,dy,c):
    d = np.array([dx,dy],float)
    d /= np.linalg.norm(d)
    side = np.array([-d[1],d[0]])
    tip = np.array([x,y])
    ax.add_patch(Polygon([tip,tip-15*d+6.2*side,tip-11*d,tip-15*d-6.2*side],
                         color=c,lw=0,zorder=4))
for x,top,end,s in [(673.2,116.5,565,"ZZ′"),(716.5,191.5,425.5,"YY′"),(759.4,222,373,"XX′")]:
    line([x,x],[top+10,282.5],w=2.2)
    line([x,x],[322.5,end],w=2.2)
    head(x,top,0,-1,"black")
    latin(x,304,s,27,style="italic")
for x,y,r,c,s,mid in [(716.5,500.5,61.5,orange,"ZY",496),(759.2,475.5,87,blue,"ZX",473)]:
    t = np.linspace(0,2*np.pi,601)
    xs,ys = x+14.7*np.cos(t),y+r*np.sin(t)
    line(xs,np.where(np.abs(ys-mid)<14.5,np.nan,ys),c,2.25)
    latin(x,mid,s,29,style="italic")
    for a in ((.35,np.pi+.51) if s=="ZY" else (.34,np.pi+.37)):
        head(x+14.7*np.cos(a),y+r*np.sin(a),14.7*np.sin(a),-r*np.cos(a),c)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

