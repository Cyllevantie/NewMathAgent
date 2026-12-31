# -*- coding: utf-8 -*-
"""两组信号的四轨比较。各轨转折点为图形估读，仅供示意。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon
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

def colors():
    base = ["#fbb853", "#f67c50", "#feeacc", "#ecb495"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        base = [p[i % len(p)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        base[2:] = [cmap(.86), cmap(.62)]
    return base

# 各轨共用画布坐标，以阶梯折线表示分段信号
profiles = {
 (0,0): [(181,125),(184,124),(191,116),(194,112),(210,111),(215,109),(228,109),(247,105),(253,105),(260,111),(269,114),(274,115),(285,112),(289,118),(310,123),(312,126),(336,130),(351,132),(388,132),(408,135)],
 (0,1): [(181,217),(187,214),(191,206),(197,202),(203,202),(206,200),(220,200),(238,196),(243,193),(253,193),(260,199),(270,200),(285,204),(291,210),(310,214),(312,218),(339,223),(350,224),(382,225),(407,229)],
 (1,0): [(498,135),(548,135),(553,133),(566,133),(572,131),(605,131),(617,133),(632,133),(646,130),(659,125),(663,121),(678,120),(686,116),(702,112),(710,109),(713,106),(721,106),(723,114),(728,107),(740,111),(743,119),(756,122),(763,125),(768,127),(800,129),(812,130),(817,136)],
 (1,1): [(499,229),(548,229),(574,227),(597,226),(606,227),(635,227),(655,225),(663,221),(678,220),(694,216),(708,211),(733,211),(741,213),(749,218),(766,219),(771,220),(803,220),(811,222),(814,229)],
 (1,2): [(520,339),(525,342),(542,345),(554,347),(586,350),(621,354),(630,356),(648,355),(656,350),(659,336),(664,331)]
}

def main():
    amber, coral, pale, peach = colors()
    fig = plt.figure(figsize=(8.68,6.2))
    ax = fig.add_axes([0,0,1,1], xlim=(0,868), ylim=(620,0))
    ax.axis("off")
    def label(x,y,s,size=23,**kw):
        ax.text(x,y,s,ha="center",va="center",fontsize=.72*size,**kw)
    def line(x,y,c="black",w=1.25):
        ax.plot(x,y,color=c,lw=.72*w,solid_capstyle="butt")
    label(49,51,"d",32,weight="bold",fontfamily="DejaVu Sans")
    for y,face,s in [(98,pale,"信号一"),(284,peach,"信号二")]:
        ax.add_patch(FancyBboxPatch((41,y),43,174,boxstyle="round,pad=0,rounding_size=7",fc=face,ec="none"))
        label(62,y+91,s,22,rotation=90)
    rng = np.random.default_rng(8707)
    for col,x in enumerate([92.5,480.5]):
        label(x+173,65,"信号组 "+str(col+1),22)
        label(x+322,75,"幅值",21)
        for row in range(4):
            top = 90+93.2*row
            mid = top+46.6
            line([x,x+346],[mid,mid],"#b6b6b7",2.3)
            if (col,row) in profiles:
                xp,yp = np.array(profiles[col,row]).T
                xx = np.unique(np.r_[xp,np.arange(xp[0],xp[-1],2)])
                yy = np.round(np.interp(xx,xp,yp))
                ax.fill_between(xx,mid,yy,step="post",color=amber if row<2 else coral,lw=0)
                line([xx[0]+5,xx[-1]],[mid-1.1,mid-1.1],"#947f65",.65)
            elif col==0:
                xx = np.arange(93,439)
                line(xx,mid+rng.normal(0,.12 if row==2 else .03,len(xx)),"#756f6c",1.9 if row==2 else 1.35)
                for a,b in ([(94,106),(121,146),(151,188),(227,343),(385,432)] if row==2 else [(176,180)]):
                    line([a,b],[mid+.8]*2,"#c3633e",.8)
            ax.add_patch(Rectangle((x,top),346,93.2,fill=False,lw=.9,zorder=4))
            if row:
                line([x,x+346],[top,top],"black",2.2)
            label(x+34,top+19,["基准","变化"][row%2],21)
            scale = (("6","1"),("2.5","4"))[col][row//2]
            power = 3 if col==0 and row>=2 else 5
            m = scale+" × 10$^{"+str(power)+"}$"
            ax.text(x+342,top+14,"[−"+m+", "+m+"]",ha="right",va="center",fontsize=15,fontfamily="Arial",path_effects=[pe.withStroke(linewidth=1.3,foreground="white")])
        ticks = [[176,232,301,369,438],[519,578,636,693,751,805]][col]
        for t in ticks:
            line([t,t],[463,472])
        for t,n in zip(ticks[col::2],range(100+100*col,401,100)):
            label(t,491,str(n),25)
    label(106,491,"位置",21)
    for left,right,start in [(182,426,103),(490,813,473)]:
        for j in range(18):
            shade = str(.98-j*.055)
            line([start+j,start+j+1],[540,540],shade,2.5)
            line([right+j*.8,right+j*.8+.8],[540,540],str(.04+j*.055),2.5)
        line([start+18,left],[540,540],"black",2.5)
        ax.add_patch(Polygon([(left,529.5),(right-8,529.5),(right,540.5),(right-8,551.5),(left,551.5)],fc=amber,ec="black",lw=1.8,zorder=3))
        label((left+right)/2,569,"主区段",22)
    line([166,166,178],[540,519,519],"black",2.4)
    ax.add_patch(Polygon([(172,513),(188,519),(172,526),(176,519)],fc="black"))
    ax.add_patch(Polygon([(530,529.5),(657.5,529.5),(657.5,551.5),(530,551.5),(522,540.5)],fc=coral,ec="black",lw=1.8,zorder=4))
    label(590,539,"子区段",20,color="white",zorder=5)
    fig.text(.028,.039," ",fontsize=1)
    fig.text(.972,.961," ",fontsize=1)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__=="__main__":
    main()

