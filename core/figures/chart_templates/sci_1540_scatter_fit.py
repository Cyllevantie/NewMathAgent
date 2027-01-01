"""双组分区连接强度。点位与误差线按原图估读，重叠点仅示意可见分布。"""
import os, sys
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
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 各区甲、乙两组可辨识的读数，以千分之一为单位。
groups = [
    ([289,237,221,217,207,191,148,130,117,105,59,38,27,14,8,5,2,0],
     [148,99,79,63,41,25,17,8,6,3,0]),
    ([253,202,199,181,173,138,130,97,93,87,74,64,51,37,28,12,8,5,1,0],
     [159,111,103,98,92,64,55,47,37,27,14,11,7,4,2,0]),
    ([186,170,179,148,135,108,112,89,87,63,44,32,22,17,10,6,4,1,0],
     [251,116,95,62,51,43,47,39,26,16,7,3,0]),
    ([152,124,101,109,92,87,73,61,58,33,27,22,14,10,6,3,0],
     [32,11,9,5,2,0]),
    ([264,98,82,59,48,39,33,31,23,21,17,13,9,7,4,1,0],
     [226,214,193,198,161,157,152,142,138,116,125,92,89,40,30,24,20,15,7,4,0]),
    ([109,106,81,58,48,43,32,28,21,35,14,8,5,1,0],
     [167,124,118,111,99,96,85,54,39,33,23,17,13,9,5,3]),
    ([186,82,63,48,54,13,9,7,4,2,1,0],
     [235,191,173,162,119,106,94,91,71,67,64,53,42,37,28,23,18,10,6,3,0]),
    ([116,100,82,16,13,9,7,4,2,0],
     [184,168,165,138,120,94,78,88,54,48,36,32,27,21,15,11,7,4,0]),
    ([33,28,19,23,13,9,6,4,2,0],
     [198,182,175,135,121,103,93,86,95,68,42,39,28,21,16,12,9,6,3,0]),
    ([100,47,22,9,6,4,2,1,0],
     [247,234,193,182,121,114,102,66,47,28,18,12,8,5,2,1,0])
]
# 每个区的误差线中心、半长及显著性标记。
summaries = [
    (100,17,22,10,'***'), (92,14,42,10,'**'), (69,13,32,10,'*'),
    (65,16,5,4,'***'), (26,9,84,14,'**'), (30,8,55,9,'*'),
    (17,8,64,13,'**'), (8,5,57,11,'***'), (7,5,64,10,'***'), (6,4,68,17,'***')
]
colors = ['#f74ed6', '#55a0fb']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    colors = get_palette('auto')
elif os.getenv('NMA_FIG_CMAP'):
    colors = plt.get_cmap(os.environ['NMA_FIG_CMAP'])([0.18,0.82])

fig = plt.figure(figsize=(7.88, 4.61))
canvas = fig.add_axes([0,0,1,1])
canvas.set_axis_off()
ax = fig.add_axes([143.5/788,111.5/461,603.5/788,251.5/461])
ax.set_xlim(-0.435,9.45)
ax.set_ylim(0,.4)
ink = '#241f20'
for edge in ['right','top']:
    ax.spines[edge].set_visible(False)
for edge in ['bottom','left']:
    ax.spines[edge].set_color(ink)
    ax.spines[edge].set_linewidth(.82)
ax.set_xticks(range(10), ['分区'+c for c in '一二三四五六七八九十'],
              rotation=45, ha='right', rotation_mode='anchor')
ax.set_yticks(np.arange(5)/10, ['0','0.1','0.2','0.3','0.4'])
ax.tick_params(length=7.3,width=.8,pad=6,colors=ink,labelsize=15.6)
ax.tick_params(axis='x',labelsize=14.4,pad=6)
ax.set_ylabel('区域加权连接强度', fontsize=16, color=ink, labelpad=10)
canvas.text(40/788,1-48/461,'庚',transform=canvas.transAxes,fontsize=19,fontweight='bold',va='center')
for j,name in enumerate(['甲组','乙组']):
    x = (347.5+122.5*j)/788
    canvas.scatter([x],[1-81.5/461],transform=canvas.transAxes,
                   s=53,c=[colors[j]],edgecolors='black',linewidths=.88)
    canvas.text(x+17/788,1-81.5/461,name,fontsize=15.6,color=ink,va='center',transform=canvas.transAxes)

rng = np.random.default_rng(9091)
for i,(pair,summary) in enumerate(zip(groups,summaries)):
    xs = [i-.188,i+.188]
    bottoms = []
    for j,(x,values) in enumerate(zip(xs,pair)):
        y = np.asarray(values)/1000
        offsets = rng.uniform(-1,1,len(y))*np.interp(y,[0,.01,.03,.055],[.078,.068,.027,0])
        center,half = np.asarray(summary[2*j:2*j+2])/1000
        ax.errorbar(x,center,yerr=half,fmt='none',ecolor='black',elinewidth=.74,
                    capsize=3,capthick=.74,zorder=2)
        ax.hlines(center,x-.128,x+.128,color='black',lw=.85,zorder=2)
        ax.scatter(x+offsets,y,s=30.4,facecolors=[colors[j]],edgecolors='black',
                   linewidths=.79,zorder=3,clip_on=False)
        bottoms.append(y.max()+.024)
    ax.plot([xs[0],xs[0],xs[1],xs[1]],[bottoms[0],.336,.336,bottoms[1]],
            lw=.81,color=ink)
    ax.text(i,.352,summary[-1],fontsize=16,ha='center',va='center')
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")


