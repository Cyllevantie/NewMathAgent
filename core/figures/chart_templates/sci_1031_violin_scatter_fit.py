# -*- coding: utf-8 -*-
"""三组指标的分布比较。密度、样本和摘要统计量均为图示估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.integrate import cumulative_trapezoid

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["savefig.pad_inches"] = 0.0
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [(pal[j % len(pal)], None) for j in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [(matplotlib.colors.to_hex(cmap(v)), None) for v in (.15,.52,.84)]
    return [("#6cc36f","#b9dfb6"),("#47aebb","#afd7dc"),("#ffa34f","#ffd0a5")]

# 各组纵坐标与对应密度半宽，单位分别为指标值与版面单位
profiles = [
[
([0,.04,.16,.4],[78,46,7,0]),
([0,.12,.38,.8,1.5,2.9,5,11],[78,35,15,8,5,3,.5,0]),
([0,.45,1,2,3,5,6.8,8,11,14,16.5],[70,78,59,27,13,10,6,4,2,1,0]),
([0,1,2.8,5,9,13,17,21,24,29,34.1],[58,70,78,68,39,26,25,16,6,6,2]),
([0,.035,.12,.45,1],[78,62,24,5,1]),
([0,.42,.8,1.1],[35,78,44,32]),
([.08,.3,.7,1.12],[76,78,67,78]),
([.15,2.85,5.55],[78,37,78]),
([0,.04,.25,.8,2],[78,53,17,5,0]),
([0,.06,.26,.66,1.32,1.55,2],[78,77,48,17,6,2,12])
],[
([.22,.42,.65,.8],[11,78,18,4]),
([.24,.8,1.3,1.8,2.2,2.65,3.2,3.95],[6,78,68,39,23,5,3,1]),
([.32,1.4,2.2,2.55,3.2,3.8,4.4,5.5,6.08],[8,78,52,44,18,17,7,4,1]),
([.5,1.5,2.1,2.6,3.6,5.35,6.5,7.31],[17,60,66,65,78,18,6,3]),
([.34,.65,1.2,1.38,1.7,2.11],[35,78,6,11,.5,11]),
([.53,.66,1.04,1.45,1.71],[72,78,42,20,22]),
([.43,.72,1.65,2.21],[64,78,15,33]),
([.84,1.04,1.25],[78,36,78]),
([.06,.42,.72,.95,1.23],[1,78,25,8,1]),
([.31,.59,.85,1.17,1.77],[66,78,78,70,30])
],[
([.05,.22,.35,.55,.66,.89],[3,78,66,10,1,0]),
([.07,.25,.37,.49,.62,.72,.94,1],[2,55,68,78,35,10,4,1]),
([.09,.34,.6,.78,.94,1.22,1.42],[1,38,78,38,15,8,2]),
([.16,.32,.52,.73,.94,1.06,1.36,1.53,1.76,2.005],[2,20,59,78,62,57,12,6,.3,2]),
([.145,.29,.42,.55,.61],[14,41,78,39,22]),
([.315,.342,.444,.515],[68,78,36,34]),
([.36,.42,.55,.595],[55,66,78,72]),
([.116,.136,.158],[78,36,78]),
([.09,.33,.5,.69,.94,1.29,1.46],[13,78,35,9,.2,.2,3]),
([.145,.25,.42,.54,.62,.64],[26,12,78,30,41,38])
]]
# 每项为下须、第一四分位数、中位数、第三四分位数、上须
boxes = [
{0:(0,0,.01,.1,.15),1:(0,.01,.12,.54,1.25),2:(0,.31,.87,2.96,6.8),3:(0,2,5.56,12.72,28.25),4:(0,0,.03,.2,.43),8:(0,0,.04,.15,.27),9:(0,.01,.06,.4,.8)},
{0:(.22,.38,.44,.52,.69),1:(.24,.76,1.14,1.54,2.56),2:(.31,1.24,1.69,2.48,4.36),3:(.5,1.94,3.17,3.97,6.63),4:(.34,.59,.68,.87,1.03),8:(.06,.4,.5,.61,.95),9:(.31,.42,.92,1.14,1.77)},
{0:(.05,.19,.275,.363,.57),1:(.07,.33,.44,.53,.82),2:(.09,.48,.6,.74,1.115),3:(.16,.6,.775,1.025,1.52),4:(.22,.346,.407,.454,.605),8:(.09,.24,.34,.45,.674),9:(.166,.37,.424,.5,.642)}
]
# 比较起止组（半整数代表合并组中心）、顶部高度、显著性星号个数
brackets = [
[(3,8,82,3),(1,3,111.5,3),(2,8,145,3),(3,6,207,2),(3,4.5,258,3),(.5,2,283.5,3)],
[(2,9,966,2),(1,8,996,3),(2,8,1028,3),(2,4,1056,3),(3,8.5,1071,3),(2,5,1105,1),(3,6,1132,3),(1,3,1135,3),(3,4.5,1167,3),(.5,2,1182,3),(4,8,1200,3),(4,7,1226,2),(0,1,1234,3)],
[(2,9,1900,1),(3,8,1934,3),(2,8,1967,3),(2,4,2001,3),(1,3,2031,3),(3,4.5,2078,3),(.5,2,2104,3),(4,8,2122,3),(0,1,2149,3),(7,8,2175,1)]]
extra = [
{0:[.38],1:[3.3,4.3,4.8,11],2:[8.2,8.9,9.4,9.8,10.8,11,12.4,14.6,15.3,16.5],3:[25.4,25.8,28.1,28.3,29.4,31,34.1],5:[0,.2,.39,.48,.8,1.1],6:[.08,.2,1,1.13],7:[.15,5.55],8:[1.25,2],9:[2]},
{1:[3,3.15,3.3,3.5,3.66,3.96],2:[4.35,4.6,4.93,5.3,6.08],3:[6.1,7.31],5:[.53,.54,.65,.77,1.13,1.71],6:[.43,.7,1,2.21],7:[.84,1.25],8:[.06,1.21]},
{0:[.89],1:[.74,.8,.89,.96,1],2:[.09,1.27,1.38,1.42],3:[.16,1.46,1.52,2],5:[.315,.33,.35,.37,.47,.515],6:[.36,.44,.56,.595],7:[.116,.158],8:[.66,.83,1.46]}]
ink="#241f20"
rng=np.random.default_rng(8556)
fig=plt.figure(figsize=(2102/240,2692/240),dpi=240)
ax=fig.add_axes([0,0,1,1],xlim=(0,2102),ylim=(2692,0))
ax.axis("off")
def line(x,y,w=1.3,c=ink,**kw):
    ax.plot(x,y,lw=w*.3,color=c,solid_capstyle="butt",**kw)
def label(x,y,s,fs=26,**kw):
    ax.text(x,y,s,fontsize=fs*.3,color=ink,ha="center",va="center",**kw)
def X(i):
    return 222.65+195.52*i
def dots(x,y,c):
    ax.scatter(x,y,s=2.78**2,facecolors=c,edgecolors="#57565b",linewidths=.42,zorder=3)
def ring(x,y):
    ax.scatter(x,y,s=4.15**2,facecolors="none",edgecolors="#e2409a",linewidths=.99,zorder=4)
for p,(accent,fill) in enumerate(colors()):
    top,base,zero,scale,limit,step,cut=[(39,639.3,612.2,16,30,10,1.31),(967,1567.5,1545.6,75.4,6,2,.98),(1859,2459.4,2444.9,278.5,2,.5,.705)][p]
    def Y(v):
        return zero-scale*np.asarray(v)
    label(12,[11,931,1846][p],"abc"[p],38,fontfamily="DejaVu Sans",weight="bold")
    line([105,105,2099],[top,base,base])
    for v in np.arange(0,limit+.01,step):
        line([96,105],[Y(v)]*2)
        label(76 if p!=2 else 67,Y(v),f"{v:g}" if p!=2 or not v else f"{v:.1f}",23)
    label(22,(top+base)/2,["系统指标一的信号强度（相对单位）","系统指标二的信号占比（%）","系统指标三的信号占比（%）"][p],25,rotation=90)
    for i,(vals,widths) in enumerate(profiles[p]):
        x=X(i)
        v=np.linspace(vals[0],vals[-1],800)
        w=PchipInterpolator(vals,widths)(v)
        ax.fill_betweenx(Y(v),x-w,x+w,color=fill or accent,alpha=1 if fill else .45,lw=0)
        n=[138,443,225,158,17,6,4,2,102,12][i]
        tail=extra[p].get(i,[])
        k=n-len(tail)
        integral=cumulative_trapezoid(w,v,initial=0)
        ceiling=[(0.07,3,8.2,21,1,2,2,6,.4,1.3),(1,2.78,4.2,6,3,2,3,2,.93,2),(0.68,.73,1.23,1.4,1,1,1,1,.65,1)][p][i]
        q=(np.arange(k)+rng.random(k))/max(k,1)
        samples=np.r_[np.interp(q*np.interp(ceiling,v,integral),integral,v),tail]
        dx=np.interp(samples,v,w)*rng.uniform(-1,1,n)
        if p==0 and i in (0,1,8,9):
            flat={0:132,1:380,8:93,9:8}[i]
            samples[:flat]=0
            dx[:flat]=rng.uniform(-78,78,flat)
        if i==7: dx[:]=0
        if i in (7,8): dx[-1 if i==7 else 0]=0
        prob=[.01,.126,.396,.79,.059,0,0,.5,.061,.167][i]
        strength=samples/(np.mean(samples)+.0001)
        positive=rng.random(n)<np.clip(prob*(.37+.63*strength),0,.94)
        face=np.where(positive,accent,"#bfc3c2").astype(object)
        face[rng.random(n)<[.03,.12,.17,.24,.08,.1,.1,0,.02,.08][i]]="#fafafa"
        if p==0 and i==3: face[-1]="#fafafa"
        if i==7: face[:]=["#bfc3c2",accent]
        dots(x+dx,Y(samples),list(face))
        if i in (7,8): ring(x,Y([[5.55,1.25],[1.25,1.21],[.116,.66]][p][i-7]))
        if i in boxes[p]:
            lo,q1,med,q3,hi=Y(boxes[p][i])
            b=x+97.76
            h=min((q1-q3)*.26,[24,21,16][p])
            line([b,b],[lo,hi],2.3)
            side=np.array([10,10,5,10,10])
            yy=[q1,med+h,med,med-h,q3]
            ax.fill(np.r_[b-side,b+side[::-1]],yy+yy[::-1],facecolor="white",edgecolor=ink,lw=.73,zorder=2.5)
            line([b-5,b+5],[med,med],3.7,zorder=3)
        line([x,x],[base,base+9])
        label(x,base+34,["基准$^{-}$","基准$^{+}$","过渡$^{+}$","高值","混合甲","混合乙","分组丙","分组丁","过渡$^{-}$","其他"][i],24)
        for j,rate in enumerate(([0,100,100,100,40,50,50,50,0,58.3][i],[1,12.6,39.6,79,5.9,0,0,50,6.1,16.7][i])):
            pct=str(rate) if rate in (0,100) else f"{rate:.1f}"
            label(x,base+67+j*29,"甲乙"[j]+"$^{+}$ "+pct+"%",21)
    line([105,2099],[Y(cut)]*2,2.3,"#68666a",dashes=(2.5,2.5),zorder=4)
    for a,b,y,stars in brackets[p]:
        line([X(a),X(a),X(b),X(b)],[y+8,y,y,y+8],2.3,zorder=5)
        label(X((a+b)/2),y-8,"*"*stars,31,fontfamily="Arial",zorder=6)
        for j in (a,b):
            if j%1 or (j==1 and a==1 and b==3) or (j==8 and a==3):
                half=.5 if j%1 else 1
                line([X(j-half),X(j+half)],[y+8]*2,4.5,zorder=5)
    label(1102,base+138,"状态分组",28)
    ly=[855,1789,2675][p]
    for j,t in enumerate(["信号阴性","信号阳性","信号未知","特殊标记样本"]):
        xx=638+j*214
        if j==3: ring(xx,ly)
        else: dots(xx,ly,["#bfc3c2",accent,"white"][j])
        label(xx+(94 if j==3 else 72),ly,t,24)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.015,facecolor="#FFFFFF")
plt.close(fig)

