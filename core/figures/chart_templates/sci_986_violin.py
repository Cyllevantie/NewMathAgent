"""七个测点的双向交换速率。密度轮廓与误差按参考图估读。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from scipy.interpolate import PchipInterpolator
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
plt.rcParams["savefig.pad_inches"] = 0

fills = ["#ffec88", "#8ecaff"]
edges = ["#ff6444", "#536dff"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    edges = list(get_palette("auto"))[:2]
    fills = [0.72*np.array(matplotlib.colors.to_rgb(c))+0.28 for c in edges]
elif os.getenv("NMA_FIG_CMAP"):
    cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    fills = edges = [cmap(.15), cmap(.69)]

fig = plt.figure(figsize=(502/120,380/120))
canvas = fig.add_axes([0,0,1,1], xlim=(0,502), ylim=(380,0))
canvas.axis("off")
def label(x,y,s,size=24,**kw):
    canvas.text(x,y,s,ha="center",va="center",fontsize=size*.6,**kw)

label(52,51,"k",32,weight="heavy",fontfamily="DejaVu Sans")
for j,txt in enumerate(("向内交换","向外交换")):
    canvas.add_patch(Rectangle((150.6+152.4*j,58),42.3,15,fc=fills[j],ec=edges[j],lw=.45))
    label(244+162*j,65,txt,21.5)
label(301,330,"系统测点位置",23)
label(50,197,"介质交换速率",23,rotation=90)
label(81,190,r"($\mathrm{ns}^{-1}$)",25,rotation=90)
ax = fig.add_axes([151.8/502,93.2/380,309/502,191/380])
ax.set(xlim=(.395,7.605),ylim=(0,300),xticks=range(1,8),yticks=[0,200])
ax.spines[["top","right"]].set_visible(False)
for side in ("left","bottom"):
    ax.spines[side].set_linewidth(1.35)
ax.tick_params(labelsize=14.5,width=1.2,length=3,direction="in",pad=3)
ax.tick_params(axis="x",length=0,pad=2)
for t in ax.get_xticklabels()+ax.get_yticklabels():
    t.set_fontfamily("Arial")
# 均值、误差半长、分布上限、主峰位置、下端半宽
pairs = [
    [(94,6.3,230,93,.46),(95,5.5,228,92,.43)],
    [(91,5.3,229,76,.31),(91,5.0,228,83,.40)],
    [(76,5.6,213,62,.32),(77,5.2,211,63,.54)],
    [(91,5.7,246,84,.49),(92,5.3,244,88,.39)],
    [(97,7.4,294,100,.53),(97,7.1,293,96,.51)],
    [(82,6.0,230,74,.56),(82,5.8,228,72,.55)],
    [(44,4.3,131,36,.74),(44,4.0,130,37,.69)]]
rng = np.random.default_rng(8510)
for site, pair in enumerate(pairs,1):
    for j,(mean,err,top,peak,foot) in enumerate(pair):
        x = site + (j-.5)*.302
        scale = min(1,(top-peak)/128)
        knots = [16,16+.55*(peak-16),peak,peak+36*scale,peak+72*scale,peak+109*scale,top]
        density = PchipInterpolator(knots,[foot,.86,1,.69,.26,.055,.015])
        y = np.linspace(16,top,240)
        w = .122*density(y)
        ax.fill_betweenx(y,x-w,x+w,fc=fills[j],ec=edges[j],lw=.48)
        # 细小散点按等间隔速率分层，表现原图的离散采样。
        for level in np.arange(16+(j*9),top+10,16.45):
            count = int(2+15*density(min(level,top)))
            ax.scatter(x+rng.uniform(-.085,.085,count),level+rng.normal(0,.48,count),
                       s=.68,c=[edges[j]],linewidths=0)
        ax.errorbar(x,mean,yerr=err,fmt="o",ms=2.45,color="black",lw=.62,
                    capsize=2.45,capthick=.7,zorder=5)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
