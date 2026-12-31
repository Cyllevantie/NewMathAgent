# -*- coding: utf-8 -*-
"""三组力学性能对照。点位与曲线为根据出版图估读的示例数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator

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
plt.rcParams.update({"savefig.pad_inches":.01,"axes.linewidth":.5,"xtick.major.width":.48,"ytick.major.width":.48,
                     "font.size":9.5,"xtick.major.size":2.6,"ytick.major.size":2.6,
                     "xtick.major.pad":1.7,"ytick.major.pad":1.7})
base = ['#5685b0','#ea848b','#2869b2','#cb8c0e','#8b70ac','#505153','#25b8b6','#754d51','#87b82d','#65afaf','#fc7544','#40498d','#f33035']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    base=[pal[i%len(pal)] for i in range(len(base))]
elif os.getenv("NMA_FIG_CMAP"):
    base=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.07,.95,len(base)))

# 每组依次给出两个子图的标记中心，使用原版式的坐标网格记录。
groups=[
("钛合金","s",[(301,110),(313,132),(358,167),(403,163),(409,197)],[(578,85),(601,90),(606,220),(628,148),(640,225),(563,129),(625,148)]),
("高温合金","o",[(309,172),(316,166),(329,182),(335,209),(342,165),(348,168),(352,152),(362,195),(367,194),(367,130),(370,160),(374,171),(378,179),(386,160),(386,187),(394,175),(399,165),(404,209),(433,169),(346,178),(397,171),(370,154),(400,182)],[(546,137),(552,80),(552,107),(563,63),(578,94),(579,102),(578,116),(564,137),(579,151),(587,151),(595,151),(600,159),(592,159),(584,167),(576,173),(587,181),(586,187),(573,186),(576,198),(589,193),(581,177),(603,84),(595,138),(572,85)]),
("面心立方合金","^",[(305,118),(310,102),(317,124),(329,96),(329,119),(332,134),(340,99),(343,124),(350,126),(353,160),(358,115),(362,108),(367,164),(372,164),(372,140),(376,124),(397,130),(400,139),(400,151),(402,171),(405,184),(410,126),(410,158),(414,145),(414,158),(417,170),(419,195),(421,170),(436,163),(438,138),(443,156),(452,162)],[(563,133),(570,99),(570,110),(574,86),(575,100),(577,112),(580,77),(582,58),(585,96),(589,61),(589,109),(594,113),(597,71),(600,94),(605,83),(603,110),(615,115),(619,128),(616,155),(629,148),(636,148),(633,184),(640,191),(645,206),(651,179),(655,181),(662,204),(614,202),(605,198),(570,186),(578,139),(586,135),(601,186),(608,184)]),
("体心立方合金","v",[(296,197),(300,187),(302,216),(303,195),(305,205),(306,133),(307,186),(309,206),(310,196),(312,180),(314,206),(317,208),(337,224),(340,221),(342,198),(363,212),(381,152),(404,197)],[(559,224),(562,233),(565,222),(569,229),(572,233),(575,211),(578,227),(582,210),(582,232),(585,239),(589,220),(590,231),(595,230),(622,230),(634,235)]),
("六方密排合金","D",[(346,126),(350,127),(397,159),(405,146),(452,156)],[(592,137),(607,131),(618,129),(626,96),(627,165),(644,133),(657,145)]),
("淬火配分钢","<",[(295,139),(300,147),(305,150),(309,152),(313,150),(314,154),(318,155),(322,152),(323,157),(326,145),(332,153),(332,158),(333,163),(333,167),(334,171),(339,155),(343,156),(344,136),(350,133),(352,152),(315,171),(325,183),(329,189),(395,180)],[(572,40),(578,46),(580,61),(587,64),(577,84),(580,99),(588,102),(584,111),(591,119),(596,125),(593,134),(580,141),(589,140),(594,138),(598,158),(602,162),(604,168),(605,174),(606,180),(607,185),(610,189),(595,194),(618,166),(598,230),(588,234)]),
("孪生诱导钢",">",[(380,214),(411,218),(420,185),(444,217),(458,220),(462,202),(467,200)],[(539,145),(549,133),(555,131),(564,121),(574,112),(548,167),(549,172),(556,185)]),
("相变诱导钢","h",[(315,174),(326,192),(333,197),(336,209),(341,204),(349,70),(367,222),(391,231)],[(539,105),(540,89),(546,133),(554,95),(568,135),(572,168),(558,222)]),
("马氏体时效钢","p",[(297,70),(300,86),(305,66),(306,85)],[(668,185),(669,193),(675,146),(678,171)]),
("锻造钢","s",[(372,65),(380,60)],[(655,50),(663,102)]),
("复杂浓合金","o",[(350,70)],[(680,183)]),
("不锈钢合金","^",[(331,28)],[(693,94)]),
("目标合金","*",[(334,70)],[(644,44)])]

fig=plt.figure(figsize=(8.08,2.73),dpi=100)
def panel(x,y,w,h,limx,limy):
    a=fig.add_axes([x/800,(273-y-h)/273,w/800,h/273],xlim=limx,ylim=limy)
    for spine in a.spines.values(): spine.set_color('#333333')
    return a
a=panel(42,21.5,190,217,(0,25),(0,2.4))
b=panel(286,21.5,190,217,(0,40),(.6,2.6))
c=panel(528.5,21.5,190,217,(.4,2.4),(0,.6))
for ax,x,title,ytitle in [(a,5,'工程应变 (%)','工程应力 (GPa)'),(b,247,'均匀延伸率 (%)','极限抗拉强度 (GPa)'),(c,490,'屈服强度 (GPa)','加工硬化量（抗拉与屈服强度差）(GPa)')]:
    fig.text(x/800,1-9/273,'ABC'[[a,b,c].index(ax)],fontsize=12,weight='bold',va='center',fontfamily='DejaVu Sans')
    ax.set_xlabel(title,labelpad=-.2,fontsize=9.4)
    ax.set_ylabel(ytitle,labelpad=.3,fontsize=9.4)
a.set_xticks(range(0,26,5),['0','5','10','15','20','50'])
a.set_yticks(np.arange(0,2.41,.4))
b.set_xticks(range(0,41,5))
b.set_yticks(np.arange(.6,2.61,.2))
c.set_xticks(np.arange(.4,2.41,.4))
c.set_yticks(np.arange(0,.61,.1))
from matplotlib.ticker import AutoMinorLocator
for ax in (a,b,c):
    ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    ax.yaxis.set_minor_locator(AutoMinorLocator(2))
    ax.tick_params(which='minor',length=1.4,width=.38)
red,blue,grey=base[12],base[2],base[5]
def curve(ax,x,y,col,width=.72):
    xx=np.linspace(x[0],x[-1],600)
    ax.plot(xx,PchipInterpolator(x,y)(xx),color=col,lw=width)
curve(a,[0,.2,.5,.9,1.7,4,7,10,12,13.3,14.4],[0,.63,1.27,1.61,1.73,1.91,2.08,2.15,2.14,2.1,2.01],red)
curve(a,[0,.18,.52,1,4,8,12,16,18.5,20.6],[0,.94,1.16,1.2,1.32,1.46,1.54,1.57,1.55,1.48],blue)
curve(a,[0,.2,1,6,12,18,22.8],[0,.1,.14,.26,.34,.42,.46],grey,1)
a.plot([23.2,23.8,24.6],[.51,.53,.5],color=grey,lw=1)
for y in [0,2.4]:
    for x in [22.55,23.01]:
        a.plot([x-.23,x+.23],[y-.044,y+.044],color='white',lw=1.8,clip_on=False)
        a.plot([x-.23,x+.23],[y-.044,y+.044],color='#333333',lw=.48,clip_on=False)
for x,y in [(10.4,2.12),(14.45,2),(15.7,1.59),(20.8,1.48)]:
    a.errorbar(x,y,yerr=.04,xerr=.73,fmt='o',ms=2.3,mfc='white',mec='#b2b2b2',mew=.33,color='#bbbbbb',lw=.35,capsize=1.3)
for x,y,t,k in [(10.45,2.27,'目标合金',red),(15.9,1.70,'对照合金',blue),(21.7,.65,'镍铬合金',grey)]:
    a.text(x,y,t,ha='center',va='center',fontsize=8.6,color=k)
ins=panel(117,111.5,61,70,(0,16),(4,16))
ins.set_xticks([0,4,8,12,16])
ins.set_yticks([4,8,12,16])
ins.tick_params(labelsize=5.7,length=1.5,pad=.5)
ins.set_xlabel('真应变 (%)',fontsize=6.3,labelpad=-.6)
ins.set_ylabel('真应力\n导数 (GPa)',fontsize=6.2,labelpad=.2,linespacing=1)
for k,x,y in [(red,[.7,1.3,2.5,5,8,10],[16,14,11.8,11.6,7.9,5.8]),(blue,[.5,1.4,2.2,6,10,14.8],[16,8.4,8,8.3,7.6,5.5])]:
    curve(ins,x,y,k,.56)
    curve(ins,[0,1,x[-1]],[4,5.2,y[-1]],k,.56)
    ins.plot(x[-1],y[-1],'o',ms=2,mfc='white',mec=k,mew=.55)
ins.text(4.6,11.6,'目标合金',fontsize=6.1,color=red)
ins.text(9.3,7.7,'对照组',fontsize=5.8,color=blue)

def convert(ax,xy):
    x,y=np.asarray(xy).T
    if ax is b: return (x-286)/190*40,.6+(238.5-y)*2/217
    return .4+(x-528.5)*2/190,(238.5-y)*.6/217
for ax,pts in [(b,[(286,62),(307,62),(321,84),(381,109),(409,121),(417,127),(476,154)]),(c,[(562,22),(601,63),(638,106),(676,144),(690,238)])]:
    ax.plot(*convert(ax,pts),color=red,lw=.38,ls=(0,(3,3,1,3)))
for i,(name,m,p,q) in enumerate(groups):
    color=base[i]
    spec=dict(marker=m,s=75 if i==12 else 13,facecolors='none' if i in (10,11) else color,edgecolors=color,linewidths=.42 if i in (10,11) else .1,clip_on=False)
    for ax,data in [(b,p),(c,q)]:
        ax.scatter(*convert(ax,data),**spec)
        if i==9:
            ax.scatter(*convert(ax,data),marker='s',s=3,facecolors='white',edgecolors='none')
    y=25.5+i*17.2
    c.scatter(*convert(c,[(726,y)]),**spec)
    c.text(2.55,(238.5-y)*.6/217,name,color=color,va='center',fontsize=6.8,clip_on=False)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.01,facecolor="#FFFFFF")
plt.close(fig)



