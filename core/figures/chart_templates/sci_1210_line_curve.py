# -*- coding: utf-8 -*-
"""六组排序信号的累计得分。曲线、命中位置和分色区间均由示意图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False, "svg.fonttype":"none", "mathtext.fontset":"stix"})

def colors():
    base = ['#00ed00','#ef3737','#ff5b5a','#ff7181','#ff8989','#fec0e5',
            '#d6d5ff','#c7c1ff','#8889ff','#6a57ef','#4520df','#4000ac']
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        base = [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        base[1:] = list(cmap(np.linspace(.05,.95,11)))
        if not (os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")):
            base[0] = cmap(.34)
    return base

# 横坐标以 275 个排序单位计，纵坐标为距图顶的相对距离。
hits = [
[0,3,5,8,12,14,17,20,23,25,27,29,32,34,40,42,45,48,53,57,60,66,69,73,76,78,85,87,88,89,100,106,110,116,134,137,140,142,147,154,158,160,164,175,177,185,198,204,210,235,250,264],
[0,4,5,8,12,15,18,20,23,29,35,41,44,49,54,58,61,67,70,74,77,80,87,89,101,116,135,140,143,148,155,159,165,178,185,199,210,235,250,264],
[8,10,11,14,15,19,20,23,25,26,28,30,31,33,34,36,37,38,39,41,42,44,46,48,50,52,54,56,58,60,61,64,65,72,79,83,85,92,94,101,106,108,118,128,131,137,139,141,148,152,157,168,186,214,219,257,272],
[8,11,14,15,19,20,25,26,28,30,32,34,35,40,43,46,49,50,53,56,58,60,61,63,65,73,79,83,101,106,139,148,153,157,168,214,219,257,272],
[0,1,2,3,4,5,6,7,8,9,10,11,12,15,17,19,24,25,27,29,30,36,37,40,42,49,52,57,59,60,63,68,72,83,86,87,93,95,99,101,104,110,120,133,135,140,143,149,152,160,166,168,182,196,207,208,214,245,272],
[0,1,2,3,4,5,6,7,8,9,10,18,19,23,24,26,29,30,40,42,49,56,58,63,68,72,86,94,99,104,110,119,133,140,149,160,166,168,182,207,214,245,272]]
profiles = [
[105,98,79,69,57,57,42,39,41,34,25,26,18,21,15,15,12,13,9,8,13,11,13,13,18,22,25,28,29,30,32,35,38,39,41,44,48,51,55,58,62,65,69,73,77,81,84,88,92,96,99,103,106,110,114,118],
[114,72,72,56,51,43,40,33,34,28,26,17,11,15,12,15,7,13,6,9,13,11,15,18,21,25,28,29,31,34,36,37,39,43,47,50,53,56,59,63,66,69,73,76,80,83,87,90,94,97,101,104,108,111,114,118],
[105,109,94,72,72,60,36,35,24,19,15,12,8,5,7,10,12,14,17,19,21,24,26,29,32,35,38,40,43,46,49,52,55,58,61,64,67,70,73,76,79,82,85,87,89,92,95,98,101,104,107,110,110,113,116,105],
[101,104,98,87,66,57,38,27,26,24,19,18,16,5,7,10,12,13,16,20,22,25,28,30,34,37,40,43,46,49,52,55,58,61,64,67,70,73,76,79,82,85,87,89,91,94,97,100,103,106,109,112,109,112,115,101],
[112,59,40,27,23,21,12,14,13,13,14,14,13,5,9,9,13,15,16,16,19,18,20,21,23,26,29,32,34,34,37,39,41,44,46,49,53,56,59,62,65,69,71,74,78,81,85,89,92,96,100,104,107,111,114,118],
[117,69,37,28,25,22,14,11,10,11,10,10,10,6,6,8,12,14,18,16,19,18,21,22,23,27,30,33,36,38,39,42,45,48,49,52,55,58,61,65,68,72,74,76,79,82,86,90,93,97,100,104,107,111,114,118]]
stats=[("1.53","< 0.001","0.11"),("1.54","= 0.002","0.20"),("1.78","< 0.001","0.04"),
       ("1.59","= 0.017","0.22"),("2.14","< 0.001","0.001"),("2.09","< 0.001","0.001")]
bands=[[(19,1),(86,2),(128,3),(180,4),(224,5),(249,6),(257,8),(264,9),(272,10),(275,11)],
       [(15,1),(42,2),(51,3),(94,4),(147,5),(194,6),(226,7),(241,8),(268,9),(275,11)],
       [(17,1),(115,2),(183,3),(250,4),(275,5)]]

def trace(i):
    # 在每段的命中位置分配向上跳幅，未命中区间保持下降趋势。
    xx, yy = [0], [profiles[i][0]]
    for k, target in enumerate(profiles[i][1:]):
        start = 5*k
        hs = [x for x in hits[i] if start < x <= start+5]
        slope = .72 if i//2 != 1 else .58
        jump = yy[-1]+5*slope-target
        if hs and jump>0:
            for x in hs:
                y = yy[-1]+slope*(x-xx[-1])
                xx.extend([x,x])
                yy.extend([y,y-jump/len(hs)])
        xx.append(start+5)
        yy.append(target)
    return xx, yy

def main():
    pal = colors()
    fig = plt.figure(figsize=(8.29,9.48))
    def label(x,y,s,size=20,bold=False,**kw):
        fig.text(x/829,1-y/948,s,fontsize=size*.72,weight='bold' if bold else 'normal',
                 ha='center',va='center',linespacing=1.12,**kw)
    label(52,54,'C',34,True)
    label(52,608,'D',34,True)
    label(462,624,'三类信号的加权综合得分',20,True)
    for y in (71,672):
        label(315,y,'子系统总体指标组',20,True)
        label(648,y,'子系统核心模块\n高权重指标组',20,True)
    for j,y in enumerate([190,440]):
        label(101,y,['系统甲\n（指标三下调）','系统乙\n（指标三下调）'][j],20,True,rotation=90)
    for i,(x,y) in enumerate([(171,102),(497,102),(172,352),(497,352),(172,701),(496,701)]):
        row=i//2
        ax=fig.add_axes([x/829,1-(y+176)/948,289/829,176/948])
        ax.set(xlim=(0,289),ylim=(176,0))
        ax.axis('off')
        for v in np.arange(0,290,[35.3,38.6,28.4][row]):
            ax.plot([v,v],[0,124],lw=.44,color='#dfdfdf',ls=(0,(1.3,1.4)))
        zero=[117.5,105.5 if i==2 else 100.5,118][row]
        for v in np.arange(zero,0,-[21.2,16.8,20.3][row]):
            ax.plot([0,289],[v,v],lw=.45,color='#dfdfdf',ls=(0,(1.4,1.4)))
        ax.hlines([0,zero,124,165,176],0,289,color='#cbcbcb',lw=[.45,.55,.7,.55,.67])
        ax.vlines([0,289],0,176,color='#c6c6c6',lw=.65,clip_on=False)
        last=0
        for end,c in bands[row]:
            ax.add_patch(Rectangle((last,165),end-last,11,color=pal[c],lw=0))
            last=end
        for j,t in enumerate(hits[i]):
            ax.vlines(t,125,165,lw=.75,color='black',alpha=[.8,.97,.57,.73][j%4])
            ax.vlines(t,165,176,lw=.5,color='black',alpha=.22)
        ax.plot(*trace(i),lw=1.05,color=pal[0],solid_joinstyle='round')
        nes,p,q=stats[i]
        ax.text(285,4,f'标准分 {nes}\np {p}\n误发现率 {q}',fontsize=11.3,
                ha='right',va='top',linespacing=1.08)
        if i%2==0:
            label(153,y+86,'累计富集得分',19,rotation=90)
        for dx,txt in [(21,'高'),(143,'指标排名'),(268,'低')]:
            label(x+dx,y+190 if row!=2 else y+193,txt,19)
        if row<2:
            label(x+143,y+213,['（方案甲／对照）','（方案乙／对照）'][row],19)
    for a in (0.012,0.988):
        fig.text(a,a,' ',fontsize=1,ha='center',va='center')
    out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,facecolor='white',bbox_inches='tight')
    plt.close(fig)

if __name__=='__main__':
    main()

