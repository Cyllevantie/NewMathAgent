# -*- coding: utf-8 -*-
"""位置编码与表征相似性。曲线和点云按图示近似重建。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon, FancyArrowPatch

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
rng = np.random.default_rng(8537)
colors = ["#f7b467","#9782c5","#b6d7a8","#ea9999","#6fa8dc",
          "#66aae7","#ef7584","#91c295","#00ff00","#00ffff","#808000","#8b80f0","#ff0000","#ff00ff",
          "#ff0000","#008000","#0000ff","#800080","#ffdd00","#ffa500"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = [pal[i % len(pal)] for i in range(len(colors))]
elif os.getenv("NMA_FIG_CMAP"):
    colors = list(plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1,.95,len(colors))))
fig = plt.figure(figsize=(810/90,608/90))
ax = fig.add_axes([0,0,1,1],xlim=(0,810),ylim=(608,0))
ax.axis("off")

def label(x,y,s,size=9,align="center",**kw):
    ax.text(x,y,s,ha=align,va="center",fontsize=.8*size,**kw)

def box(x,y,w,h,fc="none",ec="black",r=0,lw=.85,ls="-"):
    args=dict(facecolor=fc,edgecolor=ec,lw=lw,ls=ls)
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",**args)
                 if r else Rectangle((x,y),w,h,**args))

def arrow(a,b,dashed=False,double=False,curve="arc3"):
    head = "<|-|>" if double else "-|>"
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle=head+",head_length=5,head_width=1.65",
        connectionstyle=curve,lw=.85,color="black",ls=(0,(3,3)) if dashed else "-",
        shrinkA=0,shrinkB=0))

# 结构示意图
for i,s in enumerate(["前馈传递","注意力"]):
    y=26.5+i*16
    arrow((24,y),(62,y),bool(i),True)
    label(68,y,s,9,"left")
box(20,67,111.5,112)
for i,(x,y) in enumerate([(48,101),(103,142)]):
    box(x-21.5,y-25,43,49.5,ls=(0,(3,3)))
    label(x,y+15 if not i else y-12,f"编号 = {i}")
    cy=y-6 if not i else y+8
    ax.add_patch(Polygon([(x,cy-10),(x-11,cy+10),(x+11,cy+10)],fc=colors[i]))
box(142.5,192,43,25,ls=(0,(3,3)))
label(164,204,"编号 = 0")
for i,(x,y,s) in enumerate([(255,76,"特征\n检索头"),(255,156,"编号\n选择头"),(164,240,"编号\n检索头")]):
    box(x-23,y-7.5,46,15,colors[2+i],"black",2)
    label(x+28,y,s,9,"left")
for x,y,stop in [(255,68,54),(255,104,84),(255,148,129),(255,276,164),(164,232,218),(164,268,248)]:
    arrow((x,y),(x,stop))
arrow((125,142),(231,76),True,True,"arc,angleA=0,angleB=180,armA=43,armB=43,rad=34")
arrow((165,191),(231,156),True,True,"angle3,angleA=90,angleB=180")
arrow((48,126),(141,240),True,True,"angle3,angleA=90,angleB=180")
label(255,40,"紫色三角形",11,weight="bold")
label(255,116,"编号 = 1")
label(25,285,"这里有一个 橙色三角形 和一个",11,"left",weight="bold",fontstretch="expanded")
t=np.linspace(0,np.pi/2,30)
for sign in [-1,1]:
    ax.plot(164+sign*np.r_[4*(1-np.cos(t)),48+4*np.sin(t)],np.r_[267+4.5*np.sin(t),276-4.5*np.cos(t)],c="black",lw=.85)
label(173,326,"(a) 位置编号架构",20)
label(601,331,"(c) 表征相似性分析",20)

# 各层的相关系数
def panel(x,y,w,h):
    return fig.add_axes([x/810,1-(y+h)/608,w/810,h/608])
line=panel(449.5,65.5,342.5,202)
series=[
[0,0,0,0,0,.003,.043,.038,.041,.555,.575,.56,.56,.48,.625,.674,.674,.65,.548,.437,.355,.325,.268,.225,.18,.165,.145,.13],
[0,0,0,0,.002,.001,.005,.008,.009,.09,.112,.157,.195,.142,.19,.378,.456,.46,.56,.67,.635,.57,.37,.198,.093,.08,.056,.047],
[.292,.287,.296,.256,.29,.265,.23,.197,.194,.155,.133,.14,.137,.11,.151,.16,.20,.204,.285,.435,.446,.59,.797,.887,.91,.912,.9,.89]]
for k,(s,desc) in enumerate(zip(series,["位置（提示词元）","位置（末位词元）","特征（末位词元）"])):
    line.plot(range(28),s,color=colors[k+5],lw=.76,label=desc)
line.set(xlim=(-1.4,28.4),ylim=(-.05,.965),xticks=range(0,28,5),yticks=np.arange(0,1,.2))
line.tick_params(length=0,labelsize=10,pad=1,colors="#252525")
line.set_xlabel("层数",fontsize=11,labelpad=1)
line.set_ylabel("相关系数 ($r$)",fontsize=11,labelpad=1)
line.spines[["top","right"]].set_visible(False)
for edge in ["left","bottom"]:
    line.spines[edge].set_linewidth(.6)
    line.spines[edge].set_color("#444444")
line.legend(loc="upper left",frameon=False,fontsize=9.8,handlelength=2,labelspacing=.32,borderaxespad=.35)

# 位置和特征投影，以不同椭圆簇表示各组
pos=colors[8:14]
feat=colors[14:]
label(77,364,"第 19 层",12.5)
label(221,364,"第 27 层",12.5)
for y,s in [(432,"位置"),(540,"特征")]:
    label(6,y,s,12,rotation=90)
def cloud(x,y,a,b,ang,n,palette,main,mix,opacity):
    u,v=rng.normal(size=(2,n))
    t=np.radians(ang)
    xx=x+a*u*np.cos(t)-b*v*np.sin(t)
    yy=y+a*u*np.sin(t)+b*v*np.cos(t)
    idx=np.where(rng.random(n)<mix,rng.integers(0,6,n),main)
    ax.scatter(xx,yy,s=1.32,c=[palette[j] for j in idx],alpha=opacity,lw=0)
left=[(81,389,5.2,6.8,-14),(113,420,5,6.6,0),(66,407,5.5,7.4,-25),(97,433,6.1,7.2,-16),(29,427,5,5.2,14),(78,460,6.1,6.2,-20)]
right=[(240,389,3.1,5.1,28),(206,462,3.2,4.9,37),(221,416,4.6,3.9,2),(157,388,6.1,3,34),(189,443,4.1,3,15)]
for i,p in enumerate(left):
    cloud(*p,1400,pos,i,0,.53)
    for j,(dx,dy) in enumerate([(-5,1),(1,-5),(1,6),(4,5),(4,-4),(-1,0)]):
        cloud(p[0]+dx,p[1]+118+dy,p[2]*.68,p[3]*.61,p[4],220,feat,j,.06,.62)
for i,p in enumerate(right):
    for j,(dx,dy) in enumerate([(-3,0),(1,2),(3,-1),(0,-3),(-1,1),(2,-3)]):
        cloud(p[0]+dx,p[1]+dy,p[2]*.76,p[3]*.72,p[4],120,pos,j,.1,.53)
    cloud(p[0]-1,p[1]+2,p[2]*.67,p[3]*.67,p[4],225,pos,1,0,.58)
    cloud(p[0],p[1]+117,*p[2:],830,feat,[5,1,0,3,2][i],0,.69)
cloud(223,533,3.1,3.5,7,620,feat,4,0,.63)
for y,h,s in [(359.5,103,"目标位置"),(477.5,118,"目标特征")]:
    box(256.5,y,93,h,"#f1f1f1","#c8c8c8",8,.7)
    label(303,y+11.5,s,11.5,weight="bold")
for i,c in enumerate(pos):
    ax.scatter(290.5+i%2*26.5,393.5+i//2*26.3,s=36,c=[c],lw=0)
for i,s in enumerate(["红色圆形","绿色三角形","蓝色方形","紫色星形","黄色心形","橙色十字"]):
    y=508+i*15.7
    ax.scatter(273.5,y,s=15,c=[feat[i]],lw=0)
    label(279,y,s,9,"left")

# 多阶段响应矩阵，每个格子为独立矢量矩形
heat=panel(508,365,209,212)
heat.set_facecolor("black")
heat.set(xlim=(-.5,27.5),ylim=(-.5,27.5),xticks=range(0,28,5),yticks=range(0,28,5))
heat.tick_params(length=0,labelsize=6.3,pad=1)
heat.set_xlabel("头编号",fontsize=7.2,weight="bold",labelpad=0)
heat.set_ylabel("层编号",fontsize=7.2,weight="bold",labelpad=0)
heat.spines[:].set_visible(False)
rgb=np.array([matplotlib.colors.to_rgb(colors[j]) for j in [16,14,15]])
if os.getenv("NMA_FIG_CMAP"):
    rgb=plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.16,.65,.92])[:,:3]
values=rng.exponential(.006,(28,28,3))
values[13:21,:,0]*=3.3
values[20:,:,1]*=2.3
values[21:,:,2]*=4.3
for stage,points in enumerate([
 [(3,16,.24),(14,17,.95),(21,18,.21),(23,15,.83),(24,15,.18),(25,15,.13),(24,17,.29),(12,14,.12)],
 [(1,20,.27),(5,20,.25),(8,20,.14),(19,21,.97),(20,21,.29)],
 [(1,22,.15),(3,26,.31),(5,21,.22),(6,23,1),(10,23,.37),(12,25,.18),(13,22,.25),(17,26,.26),(19,26,.15),(24,26,.11),(26,26,.56)]]):
    for x,y,v in points:
        values[y,x,stage]=v
for y,x in np.ndindex(28,28):
    heat.add_patch(Rectangle((x-.5,y-.5),1,1,fc=np.clip(values[y,x]@rgb,0,1),ec="none"))
heat.add_patch(Rectangle((14.6,.15),12.35,6.27,fc="#cccaca",ec="none"))
heat.text(20.8,5.55,"阶段",ha="center",va="center",fontsize=6.8)
for i,s in enumerate(["编号检索","编号选择","特征检索"]):
    y=4.08-i*1.46
    heat.add_patch(Rectangle((15,y-.35),2,.7,fc=rgb[i],ec="none"))
    heat.text(17.8,y,s,ha="left",va="center",fontsize=6.4)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

