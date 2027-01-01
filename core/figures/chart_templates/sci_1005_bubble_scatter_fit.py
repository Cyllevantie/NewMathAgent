# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle
from matplotlib.colors import LinearSegmentedColormap

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def color_scale():
    stops = ["#ff0710", "#ed0071", "#9724a8", "#304f9e"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        stops = [pal[i % len(pal)] for i in range(4)]
    name = os.getenv("NMA_FIG_CMAP", "").strip()
    return plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("signal", stops)

# 由参考图按刻度估读的标准化得分、气泡直径与校正值
groups = [
    ("系统组件", 173.5, 289.8, 1.5, 0.1, 189.1, 21.85,
     [1.938,1.893,1.839,1.823,1.779,1.656,1.632,1.595,1.524,1.515,
      1.481,1.468,1.463,1.458,1.452],
     [6,5,9,7,6,5,10,6.5,5.5,5.5,13,16.6,5,4.3,10.5],
     [.008,.006,.01,.012,.009,.095,.128,.144,.256,.231,.315,.323,.29,.262,.248],
     ["高密度传输单元","汇集模块","三级连接件","输入缓冲区边界","采集单元边界",
      "一级存储颗粒","初始接收模块","复合组件","前端活动区\n边界集成组件","微型接口边界",
      "输入缓存","外部封装结构","末端延伸部","次级处理模块","采集缓存"]),
    ("系统运行过程",423.3,542.2,2.35,.05,442.3,28.1,
     [2.514,2.499,2.437,2.418,2.404,2.402,2.395,2.386,2.383,2.330,2.326],
     [11,8.8,11.8,10.3,16.6,8.5,9.8,14.5,10.2,11.2,5.5],
     [.001]*11,
     ["系统对信号甲的响应","对外部激励响应的\n正向调节","信号甲响应","活性组分的\n转换过程",
      "传播过程","单元定向迁移","信号转换过程的\n调节","传播周期","输出过程的正向调节",
      "单元清除过程的\n调节","信号甲介导的\n信息传递路径"])
]

def draw():
    fig = plt.figure(figsize=(583/48,385/48))
    ax = fig.add_axes([0,0,1,1], xlim=(0,583), ylim=(385,0))
    ax.axis("off")
    scale = color_scale()

    def label(x,y,s,size=8.7,align="center"):
        ax.text(x,y,s,ha=align,va="center",fontsize=size*1.5,linespacing=.94)

    def line(x,y,u,v,c="#ececec",w=.94):
        ax.plot([x,u],[y,v],color=c,zorder=0 if c=="#ececec" else 2,lw=w*1.5,solid_capstyle="butt")

    def rect(x,y,w,h,c="white",edge="none"):
        ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=1.4))

    for k,(title,left,right,t0,dt,p0,dp,scores,sizes,q,labels) in enumerate(groups):
        label((left+right)/2,45.2,title,11)
        rows = np.linspace(65.5+3.7*k,310.7-3.8*k,len(labels))
        for i in range(-2,11):
            x = p0+i*dp/2
            if left < x < right:
                line(x,55,x,321)
                if i%2==0 and 0<=i<=8:
                    line(x,321,x,323,"#555555",.65)
                    label(x,328.5,f"{t0+i*dt/2:.{1+k}f}",8.9)
        for i,(y,name) in enumerate(zip(rows,labels)):
            line(left,y,right,y)
            line(left-2,y,left,y,"#555555",.7)
            label(left-4,y,f"{i+1:02d} {name}",8.1,"right")
        rect(left,55,right-left,266,"none","#222222")
        label((left+right)/2,341,"标准化得分",8.5)
        for y,val,d,p in zip(rows,scores,sizes,q):
            x=p0+(val-t0)*dp/dt
            ax.add_patch(Circle((x,y),d/2,color=scale(p/.33),lw=0))
        # 嵌入式色标和面积图例
        cx=475.5 if k else 212.4
        sx=510.7 if k else 261
        top=284.5 if k else 267
        height=32.5 if k else 44
        rect(cx-19,top-12,52,height+13)
        rect(sx-12,254,40,65)
        label(cx,top-6.6,"校正值",9)
        for j in range(100):
            rect(cx-4.3,top+j*height/100,8.6,height/100+.1,scale(.003 if k else 1-j/100))
        for y,t in ([(301,"0.0")] if k else [(273,"0.3"),(287,"0.2"),(301,"0.1")]):
            line(cx-4.3,y,cx-2.5,y,"white",.65)
            line(cx+2.5,y,cx+4.3,y,"white",.65)
            label(cx+6.5,y,t,8.9,"left")
        label(sx,260.4,"规模",9)
        for j,(y,d) in enumerate([(273.5,11.5),(288,14.2),(306.3,16.4)]):
            ax.add_patch(Circle((sx,y+1.45*k),d/2,fc="black",lw=0))
            label(sx+10.6,y+1.45*k+.7,str(100*(j+1)),8.8,"left")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    draw()

