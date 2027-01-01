# -*- coding: utf-8 -*-
"""多任务能力分布。分数及分箱计数为按参考图估读的示例数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Wedge, Rectangle
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.patheffects as pe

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

# 每组自内向外为 0、1、2、3、4、5+ 档。各列从正上方起顺时针排列。
counts = [
 [[372,0,86,1288,566,0,916,1315,0,0,1304,835,269,0,172,1320,1280,5],
  [162,630,1196,22,749,399,404,0,1272,727,22,199,383,851,27,0,717,43],
  [5,695,43,16,11,927,5,5,48,576,0,269,463,469,11,0,70,92],
  [0,0,0,0,0,0,0,0,5,22,0,22,210,5,0,0,5,11],
  [0,0,0,0,0,0,0,0,0,0,11,0,0,0,0,0,0,16],
  [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,5]],
 [[28,0,5,5,5,0,0,100,0,0,54,100,94,0,100,0,100,0],
  [12,1,51,0,14,1,3,0,2,0,6,0,0,0,0,0,0,2],
  [12,11,17,9,8,4,4,0,2,2,5,0,0,1,0,0,8,9],
  [40,68,26,53,57,78,58,0,47,69,30,0,5,14,0,0,50,53],
  [8,19,1,30,8,16,34,0,40,29,4,0,0,81,0,0,39,32],
  [0,0,0,0,0,0,0,0,1,0,0,0,1,3,0,0,3,1]],
 [[127,0,4,26,6,0,2,446,11,97,224,20,448,123,4,450,0,0],
  [35,2,321,4,28,7,7,0,33,33,68,0,0,15,0,0,39,6],
  [97,59,75,44,83,33,20,4,59,37,73,0,0,11,0,0,103,40],
  [220,255,44,193,270,332,226,0,274,176,50,7,0,22,11,0,173,97],
  [33,112,11,182,66,79,198,2,66,99,35,270,0,191,314,0,132,17],
  [0,26,0,6,2,2,2,0,11,11,7,158,2,94,125,0,7,11]],
 [[22,0,7,2,3,0,0,100,0,0,57,100,95,0,100,0,100,0],
  [4,0,46,0,5,0,2,0,0,0,12,0,0,0,0,0,0,0],
  [16,2,14,6,9,1,3,0,2,0,7,0,1,0,0,0,2,5],
  [45,60,33,32,61,74,47,0,34,51,14,0,3,16,0,0,37,52],
  [12,33,0,55,11,24,46,0,55,49,10,0,1,77,0,0,59,34],
  [0,4,0,1,0,0,0,0,9,0,0,0,0,8,0,0,2,8]]
]
axes_names = "抽象 分解 验算 推导 归纳 转换 运算 策略 逻辑 量化 数感 应用 组合 提取 迁移 综合 分析 观察".split()
scores = [3.43,4.45,3.77,4.17,4.51,4.35,3.67,6.60,4.42,4.47,3.54,4.43,5.14,4.43,4.15,4.87,4.33,3.94]

def colors():
    main = "#208c45"
    cmap = LinearSegmentedColormap.from_list("frequency", ["#ffffff","#0a215b"])
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        main = palette[0]
        cmap = LinearSegmentedColormap.from_list("frequency", ["white",palette[-1]])
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    return main,cmap

def render():
    main,cmap = colors()
    fig = plt.figure(figsize=(2164/144,1135/144))
    ax = fig.add_axes((0,0,1,1),xlim=(0,2164),ylim=(1135,0))
    ax.set_axis_off()
    def label(x,y,s,px=24,outline=False,**kwargs):
        ax.text(x,y,s,fontsize=px/2,ha="center",va="center",zorder=10,
                path_effects=[pe.withStroke(linewidth=1.1,foreground="white")] if outline else [],
                **kwargs)

    label(11,13,"a",32,weight="bold",family="DejaVu Sans")
    label(855,13,"b",32,weight="bold",family="DejaVu Sans")
    label(406,172,"推理模型甲（蒸馏版，140 亿参数）",24)
    label(860,614,"对比",22)
    center = np.array([406,609])
    directions = np.deg2rad(np.arange(0,360,20))
    rays = np.stack((np.sin(directions),-np.cos(directions)),axis=1)
    unit = 348/8
    for ray in rays:
        ax.plot(*np.array([center,center+ray*348]).T,color="#b0b0b0",lw=1.2,zorder=1)
    for k in range(1,9):
        ax.add_patch(Circle(center,k*unit,fill=False,edgecolor="black" if k==8 else "#b0b0b0",lw=1.2,zorder=1))
        label(*(center+unit*k*np.array([0.383,-0.924])),str(k),25,True)
    points = center+rays*np.array(scores)[:,None]*unit
    ax.fill(*points.T,facecolor=main,alpha=.25,edgecolor="none",zorder=2)
    ax.plot(*np.vstack((points,points[0])).T,color=main,lw=2.85,zorder=3)
    for ray,name in zip(rays,axes_names):
        x,y=center+ray*[389,377]
        label(max(26,x),y,name,23)

    def polar(x,y,title,top,rows,maximum):
        label(x,top,title,24)
        step=35.55
        for k,row in enumerate(rows):
            for j,value in enumerate(row):
                ax.add_patch(Wedge((x,y),step*(k+1),20*j-90,20*j-70,width=step,
                                   facecolor=cmap(value/maximum),edgecolor="white",lw=.55))
            ax.add_patch(Circle((x,y),step*(k+1),fill=False,edgecolor="#ccc",lw=.45,zorder=2))
            label(x-13+(7 if k==5 else 0),y-(k+.42)*step,"5+" if k==5 else str(k),24,True)
        for j,name in enumerate(axes_names):
            phi=np.deg2rad(10+20*j)
            label(x+245*np.sin(phi),y-235*np.cos(phi),name,22)
    polar(1115,312,"基础算术",28,counts[0],1320)
    polar(1790,301,"竞赛数学（简单）",28,counts[1],100)
    polar(1117,891,"综合问答",615,counts[2],450)
    polar(1790,889,"竞赛数学（困难）",615,counts[3],100)

    def bar(x,y,w,h,maximum,tick,n,offset):
        for i in range(n):
            ax.add_patch(Rectangle((x,y+h*(1-(i+1)/n)),w,h/n+.15,
                                   color=cmap(i/(n-1)),linewidth=0))
        for v in range(0,maximum+1,tick):
            yy=y+h*(1-v/maximum)
            if maximum==100:
                ax.plot([x+w,x+w+5],[yy,yy],color="black",lw=.45)
            else:
                for edge in (x,x+w-3):
                    ax.plot([edge,edge+3],[yy,yy],color="white",lw=.6)
            ax.text(x+w+12,yy,f"{v:,}",fontsize=12.5,ha="left",va="center")
        label(x+offset,y+h/2,"频次",24,rotation=90)
    bar(1360,42,20,174,1320,250,180,119)
    bar(1370,608,19,176,450,100,180,101)
    bar(2052,420,22,349,100,20,50,97)
    out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__=="__main__":
    render()
