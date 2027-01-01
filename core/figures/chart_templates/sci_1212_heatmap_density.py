# -*- coding: utf-8 -*-
"""六面板统计图，所有编码、分数和曲线均为无量纲模拟数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False, "svg.fonttype":"none", "mathtext.fontset":"stix",
                     "font.size":12, "axes.linewidth":.75, "xtick.major.size":6,
                     "ytick.major.size":6, "xtick.major.width":1.25, "ytick.major.width":1.25})
rng = np.random.default_rng(8745)
colors = ["#000080","#4682b4","#b0c4de","#000000","#ff705a","#370326","#40a6ae",
          "#210d4c","#525252","#780042","#fed4ca","#b6ebd2","#d2d5d8","#43ae79","#440480"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette = list(get_palette("auto"))
    colors = [palette[i%len(palette)] for i in range(len(colors))]
cmap = plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "Blues")
W,H = 2889,3222
fig = plt.figure(figsize=(W/240,H/240),dpi=240)
def axes(x,y,w,h):
    return fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
def label(x,y,s,size=12,bold=False,ha="center",**kw):
    fig.text(x/W,1-y/H,s,ha=ha,va="center",fontsize=size,weight="bold" if bold else "normal",**kw)
def rule(x,y,u,v,lw=1.4,color="black",**kw):
    fig.add_artist(Line2D([x/W,u/W],[1-y/H,1-v/H],lw=lw,color=color,**kw))
for letter,x,y in zip("ABCDEF",[6,1536,5,5,5,1770],[32,32,916,1886,2396,1886]):
    label(x,y,letter,18,True,"left",family="DejaVu Sans")
ids = [f"项目-{i:03d}" for i in range(1,10)]
emphasis = {2,3,4,6,8}
def top_ticks(ax):
    ax.set_xticks(np.arange(9),ids,rotation=90)
    for i,t in enumerate(ax.get_xticklabels()):
        if i in emphasis:
            t.set_fontweight("bold")

a = axes(262,11,1060,598)
series = [[0,0,0,0,21,12,40,3,20],[0,0,2,15,26,32,45,95,111],[1,1,6,16,28,37,49,99,114]]
for i,(s,title) in enumerate(zip(series,["双项联合统计","单项统计","高分项目统计"])):
    a.bar(np.arange(9)+(i-1)*.233,s,width=.233,color=colors[i],edgecolor="black",linewidth=.55,label=title)
a.set(xlim=(-.6,8.6),ylim=(0,120),yticks=np.arange(0,101,20),ylabel="模拟项目数量")
top_ticks(a)
a.legend(loc="upper left",borderaxespad=.5,handlelength=2,framealpha=1,borderpad=.3,labelspacing=.27)

def matrix(ax,z,limit,bar,ticks,title,reverse=False):
    cm = (cmap.reversed() if reverse else cmap).copy()
    cm.set_bad("#d3d3d3")
    mesh = ax.pcolormesh(np.arange(z.shape[1]+1)-.5,np.arange(z.shape[0]+1)-.5,z,
                         cmap=cm,vmin=0,vmax=limit,shading="flat")
    ax.invert_yaxis()
    cb = fig.colorbar(mesh,cax=axes(*bar),ticks=ticks)
    cb.set_label(title,fontsize=13,labelpad=4)
    cb.ax.minorticks_off()
    return mesh

b = axes(1831,18,754,589)
z = rng.choice([0,1,2],size=(7,9),p=[.77,.17,.06])
z[5] = [9,8,10,2,3,3,4,2,3]
z[6] = [1,0,0,0,0,0,0,0,0]
matrix(b,z,10,(2654,18,29,588),[0,2,4,6,8],"与最近参考项的距离")
b.set_yticks(range(7),[f"区段{i:02d}" for i in range(1,8)])
b.set_ylabel("指标分区")
top_ticks(b)

# 明细表
rule(238,926,238,1792)
rule(21,1021,2882,1021)
centers = [130,394,643,878,1117,1337,1559,1742,2088,2503,2772]
head = ["","分组方式","甲类编号","甲类参考\n相似度","乙类编号","乙类参考\n相似度","分区甲","分区乙","特征编码甲","特征编码乙","综合\n分位数"]
for x,h in zip(centers,head):
    label(x,970,h,11.2,True,linespacing=1.03)
def code(n):
    return "-".join(f"{k:03d}" for k in rng.integers(0,1000,n))
for j,i in enumerate([0,2,3,1,4,5,6,7,8]):
    row = [ids[i],["随机分组","随机分组","相似度分组","随机分组","甲类分组","甲类分组","相似度分组","甲类分组","甲类分组"][j],
           f"甲-{rng.integers(100,999)}",f"{rng.uniform(.81,1):.2f}",f"乙-{rng.integers(100,999)}",f"{rng.uniform(.83,1):.2f}",
           f"区-{rng.integers(10,99)}",f"区-{rng.integers(10,99)}",code([4,6,3,4,5,3,5,3,3][j]),code(3),f"{rng.uniform(.71,1):.2f}"]
    for k,(x,s) in enumerate(zip(centers,row)):
        y = 1065+j*85.9
        if k in (8,9):
            label(1836 if k==8 else 2348,y,s,10.3,False,"left",family="DejaVu Sans Mono")
        else:
            label(x,y,s,10.8 if k==0 else 11.4,k==0 and i in emphasis)

cols = [ids[i] for i in (4,8,6,3,7,2)]
def annotated(ax,z,bar,title,rows,columns,reverse=False):
    mesh = matrix(ax,z,1,bar,[0,.25,.5,.75,1] if reverse else [0,.33,.66],title,reverse)
    ax.set_xticks(range(len(columns)),columns,rotation=45,fontsize=10.7)
    ax.set_yticks(range(len(rows)),rows)
    ax.tick_params(axis="x",pad=4)
    for (j,i),value in np.ndenumerate(z):
        if np.isfinite(value):
            rgb = mesh.cmap(value)[:3]
            shade = "white" if np.dot(rgb,[.3,.59,.11]) < .64 else "black"
            ax.text(i,j,format(value,".2f"),fontsize=10,ha="center",va="center",color=shade)
d = axes(399,1920,1111,300)
zd = np.array([[.89,.91,.90,.82,.38,.87,.97,.01],[.01,.02,.23,.01,.02,.12,.99,.01],
               [.06,.03,.17,.01,.03,.15,.96,.02],[.02,.01,.02,.01,.02,.01,.02,.31]])
annotated(d,zd,(1537,1920,30,300),"累计得分",["基准模式","对比模式一","对比模式二","对比模式三"],cols+["参考甲组","参考乙组"])
d.set_ylabel("模式类别")
e = axes(405,2498,754,538)
ze = np.array([[.02,.49,.52,.76,1,1],[.51,1,.54,.49,.55,1],[1,1,.79,1,1,1],[.5,1,.76,1,np.nan,np.nan],
               [1,1,1,np.nan,np.nan,np.nan],[.01,.23,.78,np.nan,np.nan,np.nan],[.03,1,.75,np.nan,np.nan,np.nan],[1]*6])
annotated(e,ze,(1206,2498,27,538),"归一化偏差",["基准模式"]+[f"对比模式{i:02d}" for i in range(1,8)],cols,True)
e.set_ylabel("模拟系统的模式类别",fontsize=12.5)

# 归一化横轴上的统计趋势与扰动点
f = axes(1993,2029,820,547)
f.spines[["top","right"]].set_visible(False)
f.spines[["left","bottom"]].set_linewidth(1.6)
f.set(xlim=(0,1),ylim=(0,100),xticks=np.linspace(0,1,5),yticks=np.arange(0,101,25))
f.set_xlabel("归一化位置",fontsize=13,labelpad=8)
f.set_ylabel("相对得分（%）",fontsize=13)
f.set_title(ids[4],fontsize=13,pad=13)
xx = np.linspace(0,.835,250)
xp = np.linspace(0,.835,8)
for i in reversed(range(12)):
    c = colors[3+i]
    def trend(x):
        if i < 7:
            return 100/(1+np.exp((x-[.53,.59,.44,.34,.5,.23,.16][i])*[10,13,9,10,12,11,9][i]))
        return [13,5,7,0,4.5][i-7]*np.exp(-x*[1.2,.4,0,0,.8][i-7])
    yp = np.clip(trend(xp)+rng.normal(0,3.5,len(xp)),0,100)
    if i==10:
        yp *= 0
    f.plot(xx,trend(xx),color=c,lw=.7)
    marker = dict(marker="o",ms=6.5,mfc="white" if i==4 else c,mec="black" if i==4 else c,mew=1.4 if i==4 else .35)
    f.errorbar(xp,yp,yerr=rng.uniform(.15,3,8),color=c,linestyle="none",capsize=3,elinewidth=.75,clip_on=False,**marker)
    x = [1943,2302,2548][i//4]
    y = 2800+i%4*73
    rule(x-28,y,x+28,y,.75,c)
    rule(x,y,x,y,0,c,**marker)
    label(x+59,y,"基准模式" if i==0 else f"模式 {i:02d}",13,False,"left")
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)

