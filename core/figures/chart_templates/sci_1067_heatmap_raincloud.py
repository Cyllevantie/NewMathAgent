# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, PathPatch
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from scipy.interpolate import CubicSpline
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
colors = ["#b3b3b3","#b70000","#c7dae2","#f8dbc5","#c4735b","#5f7ea3","#6b8e6b","#ba9c4b","#4a8689","#74a2b5","#ed8651"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
    colors[2:4]=[.75+.25*np.array(to_rgb(c)) for c in colors[2:4]]
cmap=LinearSegmentedColormap.from_list("level",["#ffffff","#ffc2b6","#f79582","#e96955","#d93426"])
delta=LinearSegmentedColormap.from_list("difference",[(0,"#507ab9"),(1/3,"#aebddd"),(2/3,"white"),(1,"#ff9e89")])
if os.getenv("NMA_FIG_CMAP"):
    cmap=delta=plt.get_cmap(os.environ["NMA_FIG_CMAP"])

fig=plt.figure(figsize=(2300/200,1111/200))
ax=fig.add_axes([0,0,1,1],xlim=(0,2300),ylim=(1111,0))
ax.axis("off")
def box(x,y,w,h,fc="none",ec="black",lw=1.4):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,lw=lw*.36))
def line(x,y,X,Y,w=1.3,col="black"):
    ax.plot([x,X],[y,Y],lw=w*.36,color=col,solid_capstyle="butt",zorder=1)
def txt(x,y,s,size=22,ha="center",**opts):
    ax.text(x,y,s,fontsize=size*.36,ha=ha,va="center",**opts)
for x,k in zip([100,778,1246,1701,100],"cdefg"):
    txt(x,92 if k!="g" else 557,k,39,weight="bold",family="DejaVu Sans")
txt(270,320,"标准化信号强度",23,rotation=90)
ticks=[[(163,2),(273,1),(383,0)],[(210,2),(294,0),(377,-2),(461,-4)],[(257,1),(380,0)],[(167,2),(280,1),(392,0)]]
for i,x in enumerate([329.5,797.5,1256.7,1714]):
    box(x,149,400,342,colors[2+i//2])
    txt(x+200,112,["指标甲\n（已复核）","指标乙\n（已复核）","内部模式\n指标丙","前端变体模式\n指标丁"][i],22)
    txt(x+200-(14 if i==3 else 0),188,["***","***","+","*"][i],26,weight="bold")
    for y,v in ticks[i]:
        line(x-9,y,x,y)
        txt(x-17,y,str(v),18,"right")
    for u,label in zip([x+111,x+293],["基准组","响应组"]):
        line(u,491,u,500)
        txt(u,520,label)
# 由图中各高度估读半宽，按三次样条恢复轮廓。五个位置依次为须端、箱边、中位、箱边、须端。
profiles=[
(438.7,164,434,[236,291,324,341,396],[0,.4,1,1,1,2,2,2,2,2,4,6,9,12,16,21,26,31,35,38,41,43,46,50,56,64,73,80,82,80,72,61,48,36,27,20,16,13,12,10,7,4,2,1,.4]),
(620.3,196,475,[253,318,342,364,433],[0,.3,1,1,1,2,2,3,4,5,5,5,6,7,10,16,24,35,46,55,61,65,70,74,75,75,74,72,67,58,47,37,28,22,19,16,13,11,10,8,7,5,3,2,1,.5,.2]),
(906.4,243,475,[279,334,350,373,426],[0,.5,1,2,4,5,6,6,7,11,18,29,40,49,58,66,76,82,81,74,64,55,48,42,37,31,24,17,13,10,9,8,7,5,4,2,1,1,.4]),
(1088,164,439,[226,279,298,317,373],[0,.4,1,1,2,3,2,2,2,3,5,10,15,21,25,27,31,38,48,59,66,71,74,76,77,74,66,52,35,21,13,10,9,7,6,6,5,5,4,3,3,2,2,1,.6,.2]),
(1365.8,164,453,[283,333,355,368,419],[0,.5,1,2,2,3,2,1,1,.5,.2,0,0,0,0,.2,1,2,6,11,16,18,18,18,21,27,34,41,46,50,58,70,79,80,72,57,41,28,20,15,12,12,12,11,7,3,1,.5,.1]),
(1547.5,217,475,[299,344,362,379,426],[0,.3,.6,1,2,2,1,.5,.1,.1,1,3,5,8,11,13,16,20,26,34,46,59,69,75,79,81,79,68,51,35,23,15,11,11,11,10,8,6,4,3,1,.6,.2]),
(1823,229,475,[293,324,340,353,394],[0,.5,1,2,2,2,1,1,2,3,5,10,16,22,30,42,55,66,73,69,54,40,32,27,23,18,11,5,3,2,1,2,2,2,1,1,2,2,2,1,.3]),
(2004.8,164,417,[286,319,333,344,375],[0,.5,1,1,1,.4,.1,.1,.1,.5,1,2,3,3,1,.3,.3,1,2,3,4,9,17,27,35,41,52,67,79,80,65,43,25,17,15,10,6,5,4,2,1,.6,.2])]
for i,(x,a,b,(lo,q,m,r,hi),width) in enumerate(profiles):
    y=np.arange(a,b+1)
    w=np.maximum(0,CubicSpline([*range(a,b,6),b],width+[0])(y))
    color=colors[i%2]
    ax.fill_betweenx(y,x-w,x+w,fc=color,ec="k",lw=.49)
    line(x,lo,x,hi,1.8)
    box(x-13.5,q,27,r-q,.4+.6*np.array(to_rgb(color)),lw=1.7)
    line(x-13,m,x+13,m,5.5)
# 每项为估读的对数强度和对数变化量，空位表示缺测。
data=[
{0:(0,-.56),1:(.4,-.61),3:(.55,.18),4:(.18,-1),7:(1,.18),10:(.13,-.94),11:(1,-.27),12:(4,-1.27),13:(3.8,-1.96),
15:(5.6,-.53),16:(7.3,-.72),17:(6.7,-.55),22:(7.5,-.54),23:(5.1,-.93),24:(7.9,-.58),25:(11.4,-.48),27:(5.9,-.43),28:(4.4,-.37),30:(1,-.53),37:(3.3,-.32),39:(1.3,-.75),40:(1.6,-.5),42:(1.6,-.79),43:(.95,-.92),44:(.9,-.91),45:(2,-.77),46:(2.1,-.79)},
{0:(.85,.04),1:(.7,-.08),2:(1.6,.07),3:(1.05,-.1),4:(.95,.03),7:(1.6,-.12),10:(1,-.03),30:(1.5,-.09),39:(2.55,-.12),40:(2.7,-.24),42:(2.75,-.09),43:(.3,-.29),44:(2.75,-.18)},
{0:(.15,-.09),1:(.25,.05),4:(.25,.15),7:(1.05,-.35),10:(.25,.07),39:(1.5,.11),42:(1.7,.13),45:(3,-.04),46:(3,-.03)},
dict(enumerate(zip([6.1,6.8,6.7,5.5,7.2,8.4,6.2,6.1,5.7,5.6,6.9,5.7,7.5,7,8.8,8.8,9,9.5,8.2,9.3,9.4,8.8,9.3,9.1,9,8.4,10.1,9.5,9.1,7.7,8.3,8.3,7.7,9,9.3,7,7.7,8.1,8,2.4,2.6,3,2.5,2.5,6.5,3,3],
[.01,.02,0,.03,-.01,.09,.04,.01,.07,.02,.02,.02,0,-.01,.01,.03,.02,.06,.1,.03,.06,.01,.02,-.01,.08,.1,.09,.03,.03,.15,.04,.03,.02,.02,.04,.04,-.01,.01,-.01,-.19,-.27,-.18,-.17,-.29,-.04,-.35,-.36])))]
filled=[{0,1,4,10,12,13,15,16,22,23,39,42,43,44,45,46},{43},set(),{26,29,43,45,46}]
empty=[{17,27,30},set(),{4,7},{17,18,24,39}]
for k,y in enumerate([586.5,650,714,777.5]):
    box(150,y,27.5,60,colors[9+k//2],lw=2)
    txt(164,y+30,"指标"+"甲乙丙丁"[k],17,rotation=90,color="white")
    for j in range(2):
        Y=y+15+30*j
        line(2031,Y,2040,Y)
        txt(2046,Y,["对数强度","对数变化倍数"][j],22,"left")
groups=[(177.5,725.5,14,"增强型单元"),(729,1707.5,25,"抑制型单元"),(1710.5,1867,4,"调节单元"),(1870.5,1949,2,"辅助型"),(1952.5,2031,2,"微型组")]
offset=0
for g,(left,right,n,name) in enumerate(groups):
    step=(right-left)/n
    box(left,556.5,right-left,30,colors[g+4],lw=1.8)
    txt((left+right)/2,571,name,22,color="white")
    for k,y in enumerate([586.5,650,714,777.5]):
        for i in range(n):
            idx=offset+i
            x=left+i*step
            mid=x+step/2
            if idx in data[k]:
                v,d=data[k][idx]
                box(x,y,step,30,cmap(v/12),"#dbdbdb",1)
                box(x,y+30,step,30,delta((d+2)/3),"#dbdbdb",1)
            else:
                box(x,y,step,60,"white","#dadada",1)
                for b in range(8):
                    box(x+.5,y+1.2+b*7.5,step-1,5,"#c7c7c7","none")
            if idx in filled[k] or idx in empty[k]:
                ax.add_patch(Circle((mid,y+45),7.3,fc="black" if idx in filled[k] else "none",ec="black",lw=1.65))
            if k==3:
                line(mid,838,mid,846)
                sub=["低频","稳定","高频","复合","瞬态"][i%5]
                label=["增强","抑制","调节","辅助","微型"][g]+(sub+"单元" if g<2 else "组")+f"{i+1:02}"
                # 各列的轴标沿平行基线排布，使用字形实际边界锚定末端。
                if g<2:
                    label=label[:-2]+["","甲类","乙类","稳态分支","主分支","次级分支",""][i%7]+label[-2:]
                path=TextPath((0,0),label,size=18)
                bounds=path.get_extents()
                shift=(Affine2D().translate(-bounds.x1,-(bounds.y0+bounds.y1)/2)
                       .scale(1,-1).rotate_deg(-45).translate(mid-2,859))
                ax.add_patch(PathPatch(path,transform=shift+ax.transData,fc="black",ec="none"))
        box(left,y,right-left,60,lw=1.5)
    offset+=n
for x,title,cm,labels in [(1738,"对数变化倍数",delta,[-2,-1,0,1]),(1913,"对数强度",cmap,[0,3,6,9,12])]:
    txt(x+70,965,title,22)
    for i in range(141):
        box(x+i,989,1.15,13,cm(i/140),"none")
    for j,val in enumerate(labels):
        X=x+j*140/(len(labels)-1)
        line(X,989,X,993,1.1,"white")
        line(X,998,X,1002,1.1,"white")
        txt(X,1019,str(val),17)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="white")
plt.close(fig)
