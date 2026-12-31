# -*- coding: utf-8 -*-
"""双面板分布示意。轮廓、散点分位数与区间均由参考图估读，非实测数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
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

def colors():
    base = ["#ab6b09","#5792ab","#25699c","#2a4479"]
    fills = ["#efbd69","#b2d3e1","#69a9d2","#6886b9"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        base = [pal[i % len(pal)] for i in range(4)]
        fills = base
    if os.getenv("NMA_FIG_CMAP"):
        fills = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.86,.15,4))
    return base, fills

# 各纵坐标上的半宽、散点分位数、中心区间、侧方菱形及上下界
panels = [
    [
        ([-81,-60,-30,-10,15,50,90,125,160,205,237],[2,7,28,37.5,34,25,11,5,3,1,0],
         [-81,-45,-30,-15,10,36,66,112,173,237],[-16,10,52],[2,12,20]),
        ([-72,-45,0,60,100,150,220,300,400],[9,15,29,37.5,35,25,14,6,2],
         [-72,-35,-13,10,62,124,180,250,340,380],[-5,81,150],[64,77,90]),
        ([-82,-50,0,50,100,150,200,285,400],[4,10,28,37.5,31,21,16,8,5],
         [-82,-35,-8,23,87,159,205,272,365,394],[36,87,183],[64,78,93]),
        ([-69,-35,0,55,100,146,200,300,400],[6,12,21,34,37.5,34,24,10,4],
         [-69,-34,0,43,117,180,236,297,350,395],[66,117,200],[83,98,115])
    ],
    [
        ([-89,-74,-60,-46,-34,-17,3,25,60,100],[6,17,31,37.5,34,24,15,6,4,1],
         [-89,-80,-69,-56,-39,-19,1,35,80,87],[-54,-39,-12],[-43,-39,-34]),
        ([-84,-68,-48,-24,0,30,60,100],[17,24,33,37.5,34,25,15,6],
         [-84,-70,-59,-42,-22,2,23,51,75,86],[-42,-18,17],[-22,-16,-9]),
        ([-76,-56,-35,-17,5,35,70,100],[15,29,37.5,35,24,12,8,5],
         [-76,-68,-58,-44,-28,-7,20,56,89,96],[-44,-22,13],[-25,-19,-12]),
        ([-83,-68,-49,-30,-10,10,33,65,100],[12,24,34,37.5,33,23,14,6,1],
         [-83,-75,-62,-50,-27,-7,16,48,66,72],[-49,-23,7],[-28,-22,-16])
    ]
]

def percentage(x):
    return ('+' if x>0 else '−' if x<0 else '') + str(abs(x)) + '%'

def draw():
    fig = plt.figure(figsize=(1819/150,704/150),dpi=150)
    rng = np.random.default_rng(8660)
    ink, fill = colors()
    unit = 72/150
    def label(x,y,s,size,**kw):
        fig.text(x/1819,1-y/704,s,fontsize=size*unit,ha=kw.pop('horizontalalignment','center'),va='center',**kw)

    for j,panel in enumerate(panels):
        left = (146.4,1075.9)[j]
        high = (400,100)[j]
        ax = fig.add_axes([left/1819,112.5/704,742.5/1819,554.2/704])
        ax.set(xlim=(0,742.5),ylim=(-100,high))
        ax.set_axis_off()
        def segment(xs,ys,c,lw,**kw):
            ax.plot(xs,ys,color=c,lw=lw*unit,solid_capstyle='butt',clip_on=False,**kw)
        lo,mid,hi = panel[0][-1]
        ax.axhspan(lo,hi,color=fill[0],alpha=.13,lw=0)
        segment([0,742.5],[0,0],'#9ba6ba',2.5,ls=(0,(5,2.5)))
        segment([0,742.5],[mid,mid],ink[0],2.5,ls=(0,(3.4,3.4)))
        segment([0,0,742.5],[high,-100,-100],'black',1.3)
        for val in range(-100,high+1,(100,50)[j]):
            segment([-14,0],[val,val],"black",1.3)
            label(left-24,591.5-(val+100)*554.2/(high+100),percentage(val),23.6,
                  fontfamily="Arial",horizontalalignment='right')
        label((11,950)[j],15,'ab'[j],39,fontfamily='DejaVu Sans',weight='bold')
        label((14,951)[j],314,('指标甲相对于基线的变化幅度（%）','指标乙相对于基线的变化幅度（%）')[j],26.5,rotation=90)
        for i,(levels,width,q,interval,estimate) in enumerate(panel):
            x = 93.5 + i*169.85
            c = ink[i]
            z = np.linspace(levels[0],levels[-1],400)
            w = PchipInterpolator(levels,width)(z)
            ax.fill_betweenx(z,x-w,x+w,fc=(*to_rgb(fill[i]),.64),ec=(*to_rgb(c),.4),lw=2.6*unit)
            count = [181,167,142,140][i]
            p = (np.arange(count)+rng.random(count))/count
            p[0],p[-1]=0,1
            values = np.interp(p,[0,.035,.10,.25,.5,.75,.90,.965,.99,1],q)
            ax.scatter(x+rng.uniform(-22,22,count),values,s=(5.2*unit)**2,c=[c],alpha=.35,linewidths=0)
            a,b,d = interval
            for col,size in [('white',7.8),(c,3.55)]:
                ax.plot([x,x],[a,d],color=col,lw=size*unit,solid_capstyle='round',zorder=3)
                segment([x-12,x+12],[b,b],col,size,zorder=4 if col=='white' else 5)
            a,b,d = estimate
            t=x+47
            segment([t,t],[a,d],c,4)
            for end in [a,d]:
                segment([t-9,t+9],[end,end],c,4)
            ax.plot(t,b,'D',ms=20*unit,mfc='white',mec=c,mew=4.3*unit,zorder=6)
            ax.text(t+16,b,percentage(b),color=c,fontsize=23.5*unit,fontfamily='Arial',va='center')
            segment([x,x],[-100,-100-14*(high+100)/554.2],'black',1.3)
            label(left+x,627,'参照方案' if i==0 else '测试方案',22.3)
            label(left+x,655,str([10,30,60,90][i])+' 单位',22)
            label(left+x,691,f'(样本数 = {count})',20)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
    plt.close(fig)

if __name__ == '__main__':
    draw()
