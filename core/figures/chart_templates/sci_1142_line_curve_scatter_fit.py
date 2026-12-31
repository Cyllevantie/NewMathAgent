# -*- coding: utf-8 -*-
"""根据图示估读的示例数据。脉冲时序和噪声仅用于复现外观。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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

def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.2,.52,.8])
    return ["#a2a2a4", "#00bd00", "#9cff9d"]

colors = _resolve_colors()
default = not any(os.getenv(k) for k in ("NMA_FIG_PALETTE","NMA_FIG_CUSTOM_COLORS","NMA_FIG_CMAP"))
dots = ["#606060","#008600","#b4b4b4"] if default else [np.array(matplotlib.colors.to_rgb(c))*.66 for c in colors]
waves = [dots[0], *colors[1:]]
rng = np.random.default_rng(8673)
fig = plt.figure(figsize=(12.91,5.02))
ax = fig.add_axes([0,0,1,1],xlim=(0,1261),ylim=(502,0))
ax.set_axis_off()

def label(x,y,t,size=20,**kw):
    ax.text(x,y,t,fontsize=size*.72,ha=kw.pop("ha","center"),va="center",**kw)

def line(x,y,lw=1.9,c="black"):
    ax.plot(x,y,color=c,lw=lw*.72,solid_capstyle="butt",solid_joinstyle="miter")

for x,t in zip([211,412,834,1050],"nopq"):
    label(x,60,t,34,fontweight="black",fontfamily="DejaVu Sans")

# 各列依次为三种工况的观测值，柱高与误差按图示读数单列。
panels = [
 (86.5,159,387.3,25.8,80,20,None,[24,35.4,18.5],[1.3,2.4,2.2],
 [[11.8,17.5,17.7,17.9,18,18.1,19,19.6,20,21.8,22,22.6,23.2,23.7,23.9,24.2,24.5,24.6,25.2,25.8,26,28.7,29,29.1,30,31],
 [25,25.4,27,28.8,29.2,29.8,30.7,31,32,32.4,32.8,34.9,35,35.4,36,37,37.4,38,38.5,38.7,48.7,80],
 [11.7,13,13.4,13.7,13.9,14.6,16.1,16.9,17.3,17.5,17.8,18,18.2,18.3,18.5,18.7,18.8,19,19.3,21,22.5,23.7,26,28.9]], [25,23,25]),
 (275.5,150.5,387.5,26.8,15,5,"甲类信号频率（赫兹）",[2.63,2.75,2.52],[.65,.49,.42],
 [[.1,.15,.22,.24,.28,.31,.36,.6,.65,.7,.85,.96,1.21,1.3,1.35,1.5,2,2.3,2.5,3.5,4,4.3,5.8,5.95,8.7,10.8,11.9],
 [.12,.2,.25,.31,.39,.43,.52,.71,1.2,1.3,1.35,1.7,1.9,2.3,2.8,2.9,3.1,3.2,3.3,3.4,4,4.1,4.7,5.7,6.95,8.55],
 [.1,.2,.25,.35,.45,.52,.8,.95,1,1.3,1.45,1.8,1.9,2,2.1,2.5,2.9,3.25,3.35,3.7,3.85,4.1,4.4,5.1,7.1,8.9]], [25,23,25]),
 (909,144.8,388,27.3,200,50,"乙类信号幅度（皮安）",[39,48.5,40.8],[4,2,6],
 [[18,22,23,24,24,25,27,28,29,29,30,30,31,32,32,33,34,35,36,37,38,39,42,46,47,48,50,54,66,72,91],
 [33,34,35,35,36,36,37,38,39,40,40,41,42,44,45,47,49,50,51,53,57,58,60,63,68,73,81,82],
 [18,18,20,22,24,25,25,25,26,27,27,28,29,29,30,31,32,33,34,35,41,43,44,51,53,149,167]], [27,23,26]),
 (1113.3,142.5,391,28,15,5,"乙类信号频率（赫兹）",[3.42,3.9,3.38],[.38,.4,.45],
 [[1,1.05,1.08,1.12,1.13,1.2,1.5,1.7,1.9,2,2.2,2.3,2.5,2.7,2.8,3,3.1,3.3,3.45,3.6,3.9,4.1,4.6,5,5.4,5.7,7.2,7.9,9.75],
 [.6,1.4,2.1,2.1,2.6,2.7,2.7,3.3,3.4,3.4,3.45,3.5,3.6,3.7,3.8,3.8,3.85,4.2,4.25,4.5,4.75,4.8,5.3,6.3,6.65,9.85],
 [.4,.7,.85,.9,1,1.1,1.2,1.4,1.55,1.8,2.1,2.1,2.1,2.5,2.6,2.7,3.5,3.7,3.8,3.8,3.8,4.8,5.5,5.6,5.8,6.1,6.4,7.6,8.1]], [27,23,26])
]
for j,(left,top,bottom,step,maximum,interval,title,means,errors,values,counts) in enumerate(panels):
    scale=(bottom-top)/maximum
    for k,(avg,err,observed,n) in enumerate(zip(means,errors,values,counts)):
        x=left+step*(k+.67)
        y=bottom-avg*scale
        ax.bar(x,avg*scale,bottom=y,width=step*.67,color=colors[k],linewidth=0)
        line([x,x],[y-err*scale,y+err*scale],1,"#555555")
        for sign in [-1,1]:
            line([x-5,x+5],[y+sign*err*scale]*2,1.3,"#555555")
        vals=np.interp(np.linspace(0,len(observed)-1,n),np.arange(len(observed)),observed)
        # 就近排布，横向错开密集点。
        coords=[]
        for val in vals:
            yy=bottom-val*scale
            candidates=np.array([0,3.7,-3.7,7.4,-7.4,9.8,-9.8])
            if rng.random()<.5:
                candidates=-candidates
            dx=next((dx for dx in candidates if all((dx-a)**2+(yy-b)**2>12 for a,b in coords)),rng.uniform(-9,9))
            coords.append((dx,yy))
        offsets,ys=np.array(coords).T
        ax.scatter(x+offsets,ys,s=5.9,c=[dots[k] if j or k==1 else "#707070"],linewidths=0,zorder=3)
        line([x,x],[bottom,bottom+6.5])
        label(x-3+1.6*(k-1),414,str(k+1).zfill(2),18,rotation=45,fontfamily="Arial")
        label(x+2*(k-1),440,f"({n})",15.2,fontfamily="Arial")
    line([left,left,left+step*3.36],[top,bottom,bottom])
    for tick in range(0,maximum+1,interval):
        y=bottom-tick*scale
        line([left-7,left],[y,y])
        label(left-10,y,str(tick),21,ha="right",fontfamily="Arial")
    if title:
        label(left-(78 if j==2 else 60),269,title,18.8,rotation=90)

for a,b,y,h,s in [(103.7,129.5,142.7,8.5,"****"),(129.5,155.2,112.5,8.5,"****"),(103.7,155.2,82.2,8.5,"*"),(927,952.7,153.7,4.4,"*"),(956.2,982.2,127.6,7.3,"***")]:
    line([a,a,b,b],[y+h,y,y,y+h])
    label((a+b)/2,y-5,s,20,fontfamily="DejaVu Sans")

events=[
 [(456,23),(467,34),(469,63),(476,51),(488,11),(495,35),(500,13),(505,47),(520,42),(537,23),(552,19),(560,29),(564,13),(569,48),(573,45),(604,9),(611,22),(626,10),(644,37),(650,24),(658,30),(688,23),(689,38),(705,43),(714,8),(731,24),(744,39),(750,29),(754,12),(770,53)],
 [(443,23),(449,66),(471,22),(485,39),(489,11),(493,10),(548,22),(551,12),(554,13),(558,8),(571.5,92),(575.5,50),(576.5,11),(578,8),(581,10),(601,39),(608.5,59),(614.6,59),(619,32),(638,35),(659.5,30),(692,7)],
 [(455.5,22),(460.5,31),(465.5,34),(480,18),(500,17),(506,7),(522,20),(526,10),(532.5,26),(558,7),(567,10),(578.5,18),(587.8,40),(597.5,12),(609,29),(641,9),(664,14),(667.6,32),(677.5,68),(685,34),(689.5,25),(693.5,32),(709,48),(720,15),(727.8,27),(735.6,34)]
]
for i,(x0,x1,base,sigma,bar_x,bar_y) in enumerate([(440,782.5,155,3.4,433,176.5),(441,782,292,4.2,433.5,310.7),(434.5,776,409,2.45,429.5,425.3)]):
    t=np.linspace(x0,x1,7500)
    y=base+np.sin(t/13)*1.2+np.cos(t/41)*1.1+rng.normal(0,sigma,t.size)
    for pos,amp in events[i]:
        dt=np.maximum(t-pos,0)
        y-=amp*np.where(t>=pos,np.exp(-dt/rng.uniform(1.45,3.2)),0)
    line(t,y,.61,waves[i])
    line([bar_x,bar_x,bar_x+138],[bar_y-(46 if i==2 else 35),bar_y,bar_y])
    label(bar_x+70,bar_y+15,"2 秒",19)
    label(413,bar_y-8 if i!=2 else 406,"100 皮安",18.8,rotation=90)
    xx=[528,593,644][i]
    ax.bar(xx,16,width=16,bottom=54.8,color="#888888" if default and not i else colors[i],linewidth=0)
    label(xx+14,62.5,f"0{i+1}",20,ha="left",fontfamily="Arial")

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

