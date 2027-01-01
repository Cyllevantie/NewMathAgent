# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Rectangle
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 逐格估读的圆外径，0 表示未绘出。数值单位为设计画布单位。
sizes = np.array([
    [[2.6,1.5,2.7,1.9,2.5,1.5],[3.3,3.1,3.1,3.2,3.2,0],
     [2.9,2.9,0,0,0,0],[7.2,4.7,9.1,3.3,9.0,0],
     [2.0,1.9,2.5,0,0,0],[2.3,2.0,4.0,2.8,4.0,1.6],
     [2.3,1.8,2.9,2.3,2.1,0],[0,2.5,3.9,3.3,2.6,0],
     [2.2,0,3,2.3,2.3,0],[1.6,2,2.8,2.3,3.1,0],
     [0,0,4.3,3,3,0],[0,0,2.9,0,0,0]],
    [[7.4,4.6,15.9,15.8,6.8,1.8],[5.4,3.4,16.5,13.8,3.4,0],
     [3.8,3.2,16.4,16.2,3.9,0],[15.4,9.2,23.6,22.5,17.2,1.8],
     [6.8,3.5,15.3,15.7,5.5,1.8],[12.3,7.1,22.6,21.8,11.9,1.7],
     [6.1,3.5,15.5,15.2,6,2],[9.4,4.9,17.5,21.2,4.8,0],
     [7.1,6.9,16.3,19.9,8.4,2.4],[7.0,3.5,18.6,18.4,8.2,1.6],
     [8.1,4.6,21.0,20.2,8.1,0],[3.8,0,11.1,13.6,4.7,0]],
    [[12.3,6.2,18.3,9.2,16,3.4],[7.8,5.4,18.1,6.1,10.8,5.6],
     [6.8,4.3,20.7,9.1,10.7,2.3],[14.8,9.1,21.2,11.2,15.7,2.1],
     [18,12,19.2,8,17.3,3.8],[15.8,9.4,24,15.5,19.7,2.6],
     [8.1,4.9,17.2,5.9,7.2,2.6],[7.2,4.9,15.9,10.3,5.6,0],
     [14.1,8.7,23,15.1,16.7,3.7],[10.4,5.9,16.4,8.9,12.3,1.6],
     [12.4,6.3,18.2,9,12.3,6],[6.2,2.6,6.3,2,3.5,1.9]]
])
# 对应的平均信号，以百分位尺度记录颜色估值。
levels = np.array([
    [[5,4,7,4,6,3],[6,6,6,5,6,0],[6,6,0,0,0,0],
     [21,11,27,6,29,0],[4,4,5,0,0,0],[5,4,8,5,8,3],
     [5,4,5,4,4,0],[0,5,7,6,5,0],[4,0,6,4,4,0],
     [3,4,5,4,6,0],[0,0,8,5,5,0],[0,0,5,0,0,0]],
    [[15,9,65,70,16,3],[9,6,60,45,6,0],[7,5,52,63,7,0],
     [45,17,100,100,72,3],[12,6,64,79,10,3],[27,10,100,100,36,3],
     [10,6,54,57,11,4],[21,8,69,100,9,0],[14,10,56,92,15,4],
     [12,6,85,94,20,3],[16,7,100,99,17,0],[7,0,38,64,10,0]],
    [[44,14,97,31,96,6],[28,14,100,16,49,24],[15,9,100,30,37,4],
     [49,17,100,32,85,4],[67,19,78,18,86,7],[53,20,100,64,100,5],
     [24,12,100,16,23,5],[18,10,89,40,15,0],[49,20,100,69,85,7],
     [34,13,82,29,55,3],[40,15,100,29,50,29],[25,5,25,4,7,4]]
]) / 100

def colors():
    tags = ['#22577a','#fa3740']
    ramp = ['#fff7f3','#fde5d8','#fbc7b3','#f8aa8e','#f58669','#f2694d',
            '#ef4833','#dc2827','#be2026','#9b1c1f','#660914']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        pal = list(get_palette('auto'))
        tags = [pal[0],pal[1 % len(pal)]]
        ramp = ['white',*tags]
    name = os.getenv('NMA_FIG_CMAP','').strip()
    return tags, plt.get_cmap(name) if name else LinearSegmentedColormap.from_list('signal',ramp)

def draw():
    tags, cmap = colors()
    fig = plt.figure(figsize=(13,7.35))
    ax = fig.add_axes([0,0,1,1],xlim=(0,1300),ylim=(735,0))
    ax.axis('off')
    def label(x,y,s,size=22,**kwargs):
        ax.text(x,y,s,ha=kwargs.pop('ha','center'),va='center',fontsize=size*.72,**kwargs)
    def line(x,y,X,Y):
        ax.plot([x,X],[y,Y],color='black',lw=.95,solid_capstyle='butt')
    def dot(x,y,d,c):
        ax.add_patch(Circle((x,y),max(.12,(d-1.35)/2),fc=c,ec='black',lw=.97))
    label(66,65,'e',38,fontfamily='DejaVu Sans',weight='bold')
    label(613,65,'初始状态下的样本分布',26)
    for j,y in enumerate(np.linspace(159.6,529.8,12)):
        label(200,y,f'组别{j+1:02}',21,ha='right')
        line(211.7,y,223.3,y)
    for k,(left,title) in enumerate(zip([223.3,489.7,755.9],['系统一','系统二','常规运行系统'])):
        label(left+123.4,106,title,26)
        ax.add_patch(Rectangle((left,126),246.8,437.4,fill=False,lw=.95))
        for i,x in enumerate(np.linspace(left+30.7,left+216.2,6)):
            line(x,563.4,x,575)
            ax.add_patch(Circle((x-1.4,590.9),7.5,fc=tags[int(i!=3)],ec='none'))
            for t,word in enumerate((f'{i//2+1}'+('甲','乙')[i%2], '指标')):
                label(x+1-25*t,612+30*t,word,16.4,rotation=50,rotation_mode='anchor',ha='right')
            for j,y in enumerate(np.linspace(159.6,529.8,12)):
                if sizes[k,j,i]:
                    dot(x,y,sizes[k,j,i],cmap(levels[k,j,i]))
    label(1140,194,'各组样本中',26)
    label(1140,226,'所占比例（%）',26)
    for x,d,n in zip(np.linspace(1067.3,1190.6,5),[10,16,21,25.5,30],[20,40,60,80,100]):
        dot(x,272.8,d,'#818181')
        line(x,292,x,299)
        label(x+(8 if n==100 else 1),307,str(n),16.7,rotation=45,rotation_mode='anchor',ha='right')
    label(1140,388,'组内平均',26)
    label(1140,420,'信号强度',26)
    for i in range(156):
        ax.add_patch(Rectangle((1056.5+i,444.6),1.02,20,fc=cmap(i/155),ec='none',antialiased=False))
    ax.add_patch(Rectangle((1056.5,444.6),156,20,fill=False,lw=.95))
    for x,s in zip([1056.5,1134.5,1212.5],['0','0.5','1.0']):
        line(x,465,x,472)
        label(x,483,s,23)
    for y,c,s in zip([633,668],tags,['抑制型','激活型']):
        ax.add_patch(Circle((1010,y),7.5,fc=c,ec='none'))
        label(1032,y,s,22,ha='left')
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv('NMA_FIG_OUT_PNG','out.png'))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
    plt.close(fig)

if __name__ == '__main__':
    draw()

