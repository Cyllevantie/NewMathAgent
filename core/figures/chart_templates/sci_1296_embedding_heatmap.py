# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from scipy.interpolate import splprep, splev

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

colors = ["#199F2D","#E31C11","#898787","#EE78B4","#A25745","#A863B0","#147BC3","#FF7B00","#C4C000"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = [pal[i % len(pal)] for i in range(len(colors))]
cmap = LinearSegmentedColormap.from_list("density",
    ["#0D0C09","#191533","#392067","#682078","#9A216D","#CE325C","#F25350","#FC8862","#FEC081","#FFFAAA"])
if os.getenv("NMA_FIG_CMAP"):
    cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])

# 两个工况共用的嵌入坐标。各簇由若干带有横纵抖动的折线段采样。
rng = np.random.default_rng(8833)
fig = plt.figure(figsize=(8.18,9.34))
ax = fig.add_axes([0,0,1,1], xlim=(0,818), ylim=(934,0))
ax.axis("off")
def label(x,y,s,size=31,**kw):
    ax.text(x,y,s,fontsize=size*.72,ha="center",va="center",color="#100F0C",**kw)

def cloud(old):
    shift=old*394
    def group(k,n,sx,sy,pts):
        count=n[old]
        xp,yp=np.array(pts).T
        t=rng.uniform(0,len(xp)-1,count)
        a=np.arange(len(xp))
        x=np.interp(t,a,xp)+sx*rng.standard_normal(count)
        y=np.interp(t,a,yp)+sy*rng.standard_normal(count)
        mask=((x-252)/143)**2+((y-271)/83)**2<1
        mask|=(y>289)&(y<389-old*13)&(x>220)&(x<367)
        ax.scatter(x[mask],shift+y[mask],s=8.7,marker=oval,color=colors[k],linewidths=0)
    group(0,(210,340),7,7,[(160,218),(147,239),(124,247),(113,272),(133,298),(158,305)])
    group(0,(45,50),7,6,[(129,262),(158,249),(166,227)])
    group(2,(87,145),7,6,[(166,302),(189,287),(181,268),(212,261)])
    group(1,(190,315),8,9,[(165,226),(182,215),(204,231),(230,238),(196,260)])
    group(1,(27,52),17,13,[(221,238),(253,240)])
    group(3,(75,87),8,8,[(208,278),(232,299),(250,312),(267,318)])
    group(3,(20,25),7,9,[(239,291),(248,247)])
    group(4,(150,157),5,5,[(236,323),(245,350),(258,364),(275,380-10*old),(291,383-14*old)])
    group(4,(18,54),8,7,[(253,347),(278,302),(296,329)])
    group(5,(44,335),7,8,[(274,311),(295,321),(310,345),(321,365),(331,345)])
    group(5,(24,38),6,6,[(293,382-9*old),(324,370-7*old),(327,352)])
    group(8,(72,107),4,6,[(347,355),(373,331),(390,314),(373,274)])
    group(6,(205,380),8,8,[(249,240),(273,217),(299,230),(324,251),(342,273)])
    group(6,(205,400),9,8,[(258,254),(292,257),(326,267),(307,295),(284,305)])
    group(6,(80,235),10,11,[(283,238),(294,267),(310,271),(328,290)])
    group(1,(25,95),8,9,[(176,218),(184,231),(210,237)])
    group(5,(10,106),9,7,[(283,311),(309,329),(328,353)])
    group(7,(160,180),6,8,[(268,270),(319,264),(359,278),(370,309),(337,341)])
    group(7,(697,98),7,5,[(337,337),(348,313),(336,293),(358,311),(351,323)])
    for k,pts in ([(6,[(203,366),(230,415),(242,414)]),(7,[(260,422),(277,414),(278,416)]),(5,[(270,405),(277,393)])] if old else
                  [(6,[(274,402)]),(7,[(254,432),(266,434),(272,430),(275,429)])]):
        x,y=np.array(pts).T
        ax.scatter(x,y+shift,s=8.7,marker=oval,color=colors[k],linewidths=0)

angle=np.linspace(0,2*np.pi,20)
oval=np.c_[np.cos(angle),.74*np.sin(angle)]
# 热度由椭圆高斯核叠加，参数为峰位置、主轴宽度、旋转角和权重。
young=[(37,68,18,11,-36,.26),(32,93,15,12,52,.20),(51,111,18,8,11,.18),
       (72,55,24,12,-16,.27),(100,52,22,13,32,.30),(111,89,25,13,-29,.17),(64,74,14,19,12,.075),
       (173,67,23,18,-23,.29),(211,72,26,20,18,.31),(232,93,25,16,30,.39),
       (238,119,13,16,8,.85),(134,114,17,10,20,.14),(163,164,25,9,35,.22),
       (197,140,11,22,-35,.10),(268,113,10,13,5,.12)]
aged=[(38,70,20,12,-35,.60),(35,93,19,12,54,.38),(55,110,19,9,11,.31),
      (74,49,23,12,-17,.39),(95,47,14,12,12,.45),(111,58,18,10,16,.38),
      (106,88,24,12,-32,.20),(192,79,12,10,0,.25),(65,73,14,19,12,.08),(178,46,23,11,7,.52),(196,70,31,17,-20,.75),
      (230,66,20,13,22,.48),(240,95,20,19,30,.51),(213,113,28,15,0,.29),
      (147,112,17,14,10,.32),(194,146,24,14,53,.97),(165,164,23,10,8,.42),
      (238,130,21,10,-32,.20)]
outlines=[
[(9,101),(16,64),(50,35),(90,18),(131,26),(144,48),(133,88),(102,115),(59,130),(23,123)],
[(145,70),(164,37),(198,27),(232,40),(243,71),(227,101),(194,112),(167,106)],
[(222,138),(232,98),(252,72),(266,71),(270,99),(253,131),(237,153)],
[(249,172),(258,142),(282,105),(291,109),(282,143),(263,170)],
[(122,109),(136,95),(155,95),(169,111),(166,128),(148,132),(131,125)],
[(128,146),(142,133),(166,143),(187,171),(187,198),(158,198),(135,177)],
[(171,134),(185,119),(213,134),(231,163),(228,185),(205,182),(182,158)]]
def density(old):
    x0,y0=440+3*old,197+394*old
    y,x=np.mgrid[:237,:296]
    z=np.zeros_like(x,float)
    for cx,cy,u,v,theta,w in aged if old else young:
        t=np.deg2rad(theta)
        a,b=np.cos(t),np.sin(t)
        z+=w*np.exp(-.5*(((x-cx)*a+(y-cy)*b)**2/u**2+((y-cy)*a-(x-cx)*b)**2/v**2))
    ax.imshow(z**.87,extent=(x0,x0+296,y0+237,y0),cmap=cmap,interpolation="nearest",vmin=0,vmax=z.max()**.87*.97)
    for ring in outlines:
        spline,_=splprep(np.array(ring+[ring[0]]).T,s=0,per=True)
        xx,yy=splev(np.linspace(0,1,220),spline)
        ax.plot(xx+x0,yy+y0,color="#F4F4F4",lw=2,ls=(0,(4,4)))

for i,title in enumerate(["早期","晚期"]):
    cloud(i)
    density(i)
    for xpos in (267,586):
        label(xpos,144+i*381,title+"组（甲型/乙型）",32)
ax.plot([92,92,772],[124,852,852],lw=2.2,color="#100F0C",solid_capstyle="butt")
label(55,474,"嵌入维度 2",32,rotation=90)
label(425,880,"嵌入维度 1",32)
label(64,65,"B",62,fontweight="bold",fontfamily="Arial")
label(418,85,"密度",32)
label(527,85,"低",32)
label(719,85,"高",32)
ax.imshow(np.linspace(0,1,150)[None,:],extent=(564,677,98,76),cmap=cmap,aspect="auto")
for x in (596,628,660):
    ax.plot([x,x],[76,80],lw=1.5,color="white")
    ax.plot([x,x],[94,98],lw=1.5,color="white")

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

