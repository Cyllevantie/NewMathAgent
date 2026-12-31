# -*- coding: utf-8 -*-
"""双工况角度、前进速度及相对信号。图上估读与模拟数据，仅作版式示例。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, PathPatch
from matplotlib.path import Path as Curve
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

# 约每 0.35 秒的速度采样，依照上方标尺还原单位
samples = [
    [227,226,225,231,235,227,216,222,235,233,235,235,224,227,233,231,228,233,235,225,214,216,225,219,206,226,231,233,238,235,230,232,231,223,203,199,199,199,199,199,199,199,199,204,200,211,208,206,215,204,204,218,231,218,199,196,197,200,204,200,198,207,209,223,234,230,228,223,224,231,232,233,225,237,235,224,224,229,228,230,227,230,217,220,233,236,235,225,207,219,230,227,236,232,223,229,229,226,230,224,227,225,222,228,218,226,231,231,234,229,226,228,228,224,205,205,201],
    [584,585,586,585,583,592,602,606,585,587,608,605,595,588,599,602,602,607,593,587,587,584,587,603,612,602,599,588,581,596,611,604,603,611,611,595,598,600,592,592,592,596,601,601,601,603,606,583,588,599,595,610,607,594,581,580,589,583,586,586,589,586,598,603,590,591,590,593,588,587,598,616,609,602,604,615,600,591,585,591,604,597,591,594,594,588,588,595,615,611,608,604,594,580,596,609,598,595,596,605,607,601,598,604,605,596,586,605,615,611,605,611,603,594,585,603,617]
]

def heat_values(rng):
    # 以四个随时间变化的峰描述16个通道的强度变化
    t = np.linspace(0,1,180)
    def envelope(seq):
        return np.interp(t,np.linspace(0,1,len(seq)),seq)[:,None]
    x = np.arange(16)
    def peak(mu,width):
        return np.exp(-.5*((x-mu)/width)**2)
    v = .08 + envelope([.55,.1,.12,.3,1,.25,.35,.15,.15,.18,.23,.12,.38])*peak(0,1.5)
    v += envelope([.38,.37,.72,.55,.25,.14,.05,.05,.14,.24,.78,1.25,1.5])*peak(10,1.13)
    v += envelope([.44,.46,1,.74,.55,.22,.13,.19,.89,.81,.82,.85,.99])*peak(12.4,1)
    v += envelope([.94,.52,1.53,1.02,1.92,1.19,.94,.48,1.31,.77,.94,.73,.77])*peak(14,.91)
    v += rng.normal(0,.06,v.shape)+rng.normal(0,.12,v.shape)*v
    return np.clip(v*1.14 + .14*peak(0,1.35) + .12*peak(11,1.2),0,2)

def main():
    rng = np.random.default_rng(8561)
    colors = ["#c139dc","#949494","#d51124","#616161","#873096"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i%len(pal)] for i in range(5)]
    purple, grey, red, dark, swatch = colors
    cmap = plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "Purples")
    fig = plt.figure(figsize=(689/96,669/96))
    ax = fig.add_axes([0,0,1,1],xlim=(0,689),ylim=(669,0))
    ax.axis("off")
    def label(x,y,s,size=22,**kw):
        ax.text(x,y,s,fontsize=size*.75,ha="center",va="center",zorder=7,**kw)
    def stroke(x,y,c="black",w=2):
        ax.plot(x,y,color=c,lw=w*.75,solid_capstyle="butt",zorder=3)
    def box(x,y,w,h,color):
        ax.add_patch(Rectangle((x,y),w,h,color=color,lw=0))
    def arrow(x,y,dx,dy,c):
        ax.arrow(x,y,dx,dy,width=.75,head_width=10,head_length=13,
                 length_includes_head=True,color=c,shape="full",overhang=.23,zorder=5)
    label(314,63,"I",33,fontfamily="DejaVu Sans",fontweight="bold")
    outline = [(329,117),(324,104),(346,104),(357,118),(362,123),(366,120),(369,115),
               (378,104),(399,104),(395,118),(382,143),(341,146),(329,117)]
    patch = PathPatch(Curve(outline,[1]+[4]*12),facecolor="#ededed",edgecolor="black",lw=1.05)
    ax.add_patch(patch)
    for a in np.linspace(-1.13,1.13,17):
        r = np.arange(15,46,4)
        ax.plot(362+r*np.sin(a),94+r*np.cos(a),"k",lw=1,ls=(0,(1.4,1.6)),clip_path=patch)
    arrow(362,150,0,23,"black")
    xx = np.linspace(318.5,410.5,17)
    ax.pcolormesh(xx,np.linspace(199,548.5,181),heat_values(rng),cmap=cmap,vmin=0,vmax=2)
    ax.pcolormesh(xx,[185.5,193.5],np.zeros((1,16)),cmap="Greys",vmin=-.16,vmax=1,edgecolors="black",linewidth=.95)
    stroke([313,313],[346,390])
    label(291,368,"5 秒",20)
    ax.pcolormesh(np.linspace(320.5,366.5,129),[555.5,565.5],np.linspace(0,2,128)[None,:],cmap=cmap)
    for x,txt in [(320.5,"0"),(366.5,"≥2")]:
        stroke([x,x],[566,575])
        label(x,588,txt,22)
    label(345,613,r"$\Delta F/F_0$",27)
    y = np.linspace(199,548.5,700)
    for j,(center,start,end) in enumerate([(113,200,229),(494.5,582.5,624)]):
        label(center-18,49,f"样本{j+3} 通道{'乙' if j else '甲'}",21)
        label(center,94,"角度")
        label(center,125,"(°)")
        mid=(start+end)/2+(5 if not j else 0)
        for yy,txt in [(66,"前进"),(96,"速度"),(125,"(毫米/秒)")]:
            label(mid,yy,txt,21)
        stroke([center-46,center+46],[192]*2)
        stroke([start-4,end+1 if j else end+15],[192]*2)
        for x,txt in [(center-46,"−180"),(center,"0"),(center+46,"180"),(start,"0"),(end,"10")]:
            stroke([x,x],[183,192])
            label(x,169,txt,23,fontfamily="Arial")
        for x in [center-46,center+34]:
            box(x,199,12,349.5,"#ebebeb")
        speeds=(np.array(samples[j])-start)*10/(end-start)
        v=PchipInterpolator(np.linspace(199,548.5,len(speeds)),speeds)(y)
        noise=np.interp(y,y[::2],rng.normal(0,.95,len(y[::2])))
        stroke(start+v*(end-start)/10+noise*np.where((j==0)&(y>302)&(y<325),.08,1),y,dark,1.5)
        drift=np.interp(y,[199,244,277,301,329,355,382,396,450,480,518,548],
                        [487,489,483,494,496,496,500,492,486,482,477,483] if j else
                        [111,110,111,115,112,113,120,110,112,117,114,115])
        phase=drift+np.interp(y,y[::7],rng.normal(0,1.7,len(y[::7])))
        wobble=4.4*np.sin(y*.67)+2.3*np.sin(y*1.33)+rng.normal(0,1,len(y))
        pos=drift+wobble+np.interp(y,y[::5],rng.normal(0,2.7 if j else 1.3,len(y[::5])))
        jump=(y>=356)&(y<377)
        pos[jump]=center+26+rng.normal(0,.28,jump.sum())
        if j:
            phase=np.interp(y,[199,235,280,300,326,356,363,372,399,430,463,488,525,549],
                            [493,490,485,499,497,496,501,491,492,490,483,486,480,484])+.8*(phase-drift)+np.interp(y,y[::3],rng.normal(0,.93,len(y[::3])))
        else:
            phase+=wobble*.91+2
            zone=(y>354)&(y<391)
            phase[zone]=np.interp(y[zone],[354,361,376,389],[114,129,141,119])+rng.normal(0,.9,zone.sum())
        stroke(pos,y,"#131313",2.6)
        stroke(phase,y,purple if j else grey,2.2)
        tx=527 if j else 151
        label(tx,286 if j else 281,"+90°",23,bbox=dict(fc="white",ec="none",pad=.35))
        label(tx,315 if j else 311,"旋转",22,bbox=dict(fc="white",ec="none",pad=.35))
        arrow(522 if j else 145,329 if j else 324,-8 if j else -5,24 if j else 27,red)
        for yy,txt,c in [(571,"标线位置","black"),(600,"乙通道相位" if j else "甲通道相位",swatch if j else grey)]:
            box(center-46,yy-6.5,13,13,c)
            ax.text(center-26,yy,txt,ha="left",va="center",fontsize=16.5)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__=="__main__":
    main()

