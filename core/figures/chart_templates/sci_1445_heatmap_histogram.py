# -*- coding: utf-8 -*-
"""位置偏移与延迟的联合分布。数据为按原图分箱估读的近似值。"""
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
plt.rcParams["mathtext.fontset"] = "dejavusans"

# 每行依次对应一个偏移区间，列按延迟递增，计数以百分数表示。
counts = np.array([
[92,94,71,57,47,49,61,47,49,65,54,67,51,59,67,77,64,62,51],
[84,97,61,57,46,39,46,44,65,61,56,41,53,59,69,56,62,56,62],
[85,76,80,59,43,46,41,61,47,71,61,51,54,54,53,47,62,95,57],
[84,85,74,44,36,49,49,53,47,53,53,69,67,74,57,79,56,56,67],
[59,100,67,43,43,39,38,44,43,64,74,56,57,67,61,61,64,49,57],
[74,87,51,59,44,41,49,76,29,38,44,44,57,46,54,57,65,46,61],
[59,65,38,47,51,49,51,47,49,49,53,53,67,71,53,47,64,47,43],
[67,71,46,56,39,43,57,51,43,53,46,39,38,39,51,46,56,65,49],
[56,67,47,57,46,28,35,33,39,51,61,53,51,29,41,51,54,36,47],
[61,64,38,49,35,51,35,41,51,35,44,44,39,59,46,39,54,33,49],
[35,44,29,51,35,28,36,29,36,23,39,51,44,38,31,49,38,41,59],
[26,57,64,51,38,24,28,43,46,46,56,44,38,26,31,33,41,47,39],
[46,23,33,38,33,31,20,29,35,36,29,33,38,38,39,39,41,49,41],
[20,29,38,53,29,35,35,35,33,36,44,41,35,29,29,33,31,41,39],
[31,36,18,47,44,33,29,32,31,33,26,29,33,31,28,39,41,38,28],
[46,33,23,31,39,23,29,21,35,28,31,18,39,21,35,36,38,33,29],
[21,8,29,31,33,21,29,36,23,24,33,11,18,35,29,29,29,28,24],
[20,21,33,24,35,26,31,20,11,24,21,28,36,35,20,24,41,21,31],
[11,20,24,18,21,15,24,29,15,21,36,21,26,23,20,21,33,23,18],
[3,11,15,28,21,21,31,13,23,23,16,20,18,11,29,11,20,24,36],
[21,3,21,24,15,23,15,20,23,11,24,18,11,24,11,15,13,15,15],
[8,10,18,20,20,13,26,29,15,26,23,21,11,21,26,21,16,20,16],
[5,3,15,18,16,24,28,23,20,15,18,21,13,10,18,11,16,11,8],
[8,6,16,13,13,18,18,13,23,23,18,18,16,16,10,8,15,16,16],
[5,6,6,13,18,20,16,20,18,16,10,8,8,13,13,5,8,6,13],
[2,8,20,8,15,23,16,8,24,8,6,18,10,11,15,13,10,13,8],
[6,2,3,6,8,20,15,15,18,10,6,8,6,8,6,11,10,6,3],
[3,0,6,10,15,8,10,11,16,8,8,18,10,11,6,10,5,2,10],
[2,2,10,6,13,8,15,8,11,8,15,10,10,5,5,3,6,6,5],
[2,0,5,6,16,8,20,11,5,8,5,6,10,8,15,11,8,3,5],
[0,0,3,5,11,16,11,10,3,10,11,11,8,5,10,5,6,3,6],
[0,0,3,5,3,10,10,10,8,5,3,5,6,3,6,5,3,3,5],
[2,0,5,8,8,6,5,8,16,3,5,8,8,0,2,3,3,2,0],
[0,0,11,10,8,11,8,6,5,6,10,3,2,6,3,10,2,5,3],
[0,0,0,6,8,2,5,15,2,5,5,5,3,2,3,5,2,6,8],
[0,0,0,10,5,5,11,5,6,0,6,2,5,2,3,5,3,0,3],
[0,0,2,5,6,6,3,8,10,6,10,5,2,0,2,5,0,0,2],
[0,0,0,5,10,2,10,11,6,5,5,2,6,0,2,3,0,2,0],
[0,0,0,0,3,8,8,3,3,2,0,2,2,0,2,2,2,2,2],
[0,0,0,2,2,2,5,5,2,2,6,3,0,2,0,0,2,0,0],
[2,0,0,3,3,2,3,5,6,2,3,2,3,2,3,0,0,0,0]])
tail = np.array([[0,0,0,2,6,6,5,0,0,0,3],[0,0,0,0,3,5,8,5,2,0,3],
 [0,0,0,0,3,2,2,2,5,2,2],[0,2,0,3,3,6,5,2,0,3,2],
 [0,0,0,3,2,3,2,2,0,0,2],[0,0,2,0,2,2,3,2,2,2,0],
 [0,0,0,0,2,0,5,2,5,2,2],[0,0,0,2,0,0,3,5,0,2,0],
 [0,0,0,5,2,3,5,3,2,0,3],[0,0,0,2,2,0,2,2,0,0,0],
 [0,0,0,0,0,2,6,2,2,0,0],[0,0,3,0,0,0,3,2,0,0,0],
 [0,0,0,0,2,0,0,0,0,0,0]])
counts = np.vstack((counts, np.pad(tail, ((0,0),(0,8)))))
counts = np.column_stack((counts[:,0], counts)) / 100
edges = [-.2,-.15,-.05,.05,.15,.25,.35,.45,.6,.8,1,1.2,1.55,1.975,2.275,2.525,2.775,3.025,3.4,3.9,4.15]
# 2 ps 后横轴每格尺度加倍。
def axis_x(t):
    return np.interp(t, [-.2,2,6.3], [0,317.3,628])

# 分布曲线以最左端为零，横轴无数值刻度，使用相对计数。
profiles = [
[286,284,266,251,239,237,225,218,171,186,119,125,110,106,101,91,62,59,42,31,40,27,15,13,16,11,11,3,4,7,2,0,3,0,3,1,0,2,0,0,2,0,0,0,2,0,0,0,0,0,0,0,0,0],
[181,141,143,162,127,148,165,165,103,141,106,87,84,114,103,87,84,95,65,87,63,65,87,60,60,65,57,30,38,47,47,33,19,33,11,28,17,19,28,11,9,19,22,7,20,9,9,9,6,14,5,14,5,3],
[192,190,234,190,161,164,200,200,145,112,129,146,146,143,113,101,86,94,77,89,52,52,42,55,34,43,29,16,27,16,6,11,6,11,18,3,0,8,8,0,3,6,3,6,3,0,3,0,0,0,3,0,0,0]]
colors = ['#0000ff','#ff0000','#ffa500']
cmap = plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "cool")
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = [pal[i % len(pal)] for i in range(3)]
    if not os.getenv("NMA_FIG_CMAP"):
        cmap = matplotlib.colors.LinearSegmentedColormap.from_list("palette", colors)

W,H = 1171,517
fig = plt.figure(figsize=(W/120,H/120))
# 保留原图四周页边距，避免紧裁切改变面板占比。
fig.add_artist(plt.Rectangle((12/W,12/H),1-24/W,1-24/H,transform=fig.transFigure,facecolor="white",edgecolor="none",zorder=-10))
def box(x,y,w,h):
    return fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
def label(x,y,s,size,**kwargs):
    fig.text(x/W,1-y/H,s,ha="center",va="center",fontsize=size*.6,**kwargs)
ax = box(145,65,628,321)
right = box(807,65,314,321)
for a in (ax,right):
    a.set_ylim(0,10)
    a.set_yticks(np.arange(0,11,2))
    a.tick_params(length=6,width=.78,labelsize=13.4,pad=7)
    for spine in a.spines.values():
        spine.set_linewidth(.82)
ax.set_xlim(0,628)
ax.set_xticks(axis_x(np.arange(7)),[str(i) for i in range(7)])
offset = np.arange(55)*.1875
ax.pcolormesh((np.array(edges)+.2)*144.4,offset,counts,cmap=cmap,vmin=0,vmax=1)
ax.hlines(offset[1:-1],0,628,color="white",alpha=.19,lw=.24)
ax.vlines((np.array(edges[2:-1])+.2)*144.4,0,10,color="white",alpha=.17,lw=.24)
ax.axhline(1.33,color='white',lw=1.3,ls=(0,(12.5,10.8)))
ax.plot(axis_x([-.2,-.1,0,.1,.2,.3,.5,.7,.9,1.1,1.35,1.8,2.2,2.75,3.4,4.4,5.2,6.3]),
        [1.42,1.56,1.42,2.12,2.42,2.87,2.96,2.68,2.71,2.39,2.37,2.26,2.22,2.08,2.15,2.04,2.15,2.06],
        lw=1.35,color='black',ls=(0,(3.7,3.7)))
label(60,64,"d",38,fontweight="black",fontfamily="DejaVu Sans")
label(459,453,"延迟（皮秒）",24)
label(65,225,r"$|x_0(t)-x_0^{\mathrm{ref}}|$（纳米）",25,rotation=90)
right.set_xlim(-14,300)
right.set_xticks([])
right.tick_params(labelleft=False,length=5)
for i,(curve,c,t) in enumerate(zip(profiles,colors,["< 0","≈ 0.5","≈ 5"])):
    right.plot(curve,offset[:-1]+.09375,color=c,lw=1.3,solid_capstyle="round")
    right.plot([147,171],[9.31-i]*2,color=c,lw=1.3)
    right.text(182,9.34-i,"$t$ "+t+" 皮秒",va="center",fontsize=12.1)
label(964,412,"位置数量",25)
back = box(422,74,340,66)
back.set_xticks([])
back.set_yticks([])
for s in back.spines.values():
    s.set_visible(False)
bar = box(436,115,311,15.5)
bar.pcolormesh(np.linspace(0,1,257),[0,1],np.linspace(0,1,256)[None,:],cmap=cmap)
bar.set_xticks([])
bar.set_yticks([])
label(436,98,"0",22)
label(747,98,"1",22)
label(586,94,"归一化计数",22)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches=fig.bbox_inches,pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)




