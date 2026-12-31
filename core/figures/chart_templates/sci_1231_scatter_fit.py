# -*- coding: utf-8 -*-
"""虚构办公资料分类与利用情况示意图。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon, Circle, FancyArrowPatch
from matplotlib.colors import to_rgb, LinearSegmentedColormap
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0,str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
ink="#241f21"
colors=["#cfb79b","#e8862c","#e71934","#005c7f","#002b46","#459384","#ae514c","#598aa3","#53394f"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
name=os.getenv("NMA_FIG_CMAP","")
if name and not (os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")):
    colors=plt.get_cmap(name)(np.linspace(.1,.95,9))
tan,orange,red,blue,navy,green,brick,steel,plum=colors
cm=plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("office",["#3548a7","#2e57b0","#00b7cb","#91cb48","#ffcf45"])
rng=np.random.default_rng(8765)
fig=plt.figure(figsize=(13.5,8.21875))
a=fig.add_axes([0,0,1,1],xlim=(0,2160),ylim=(1315,0))
a.axis("off")
def tint(c,w):
    return np.array(to_rgb(c))*(1-w)+w
def txt(x,y,s,size=9,ha="center",c=ink,**kw):
    a.text(x,y,s,fontsize=size,ha=ha,va="center",color=c,**kw)
def line(x,y,X,Y,c=ink,l=.65,**kw):
    a.plot([x,X],[y,Y],lw=l,color=c,**kw)
def box(x,y,w,h,c,edge=ink,l=.55):
    a.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=l))
def arrow(x,y,X,Y,bend=0):
    a.add_patch(FancyArrowPatch((x,y),(X,Y),arrowstyle="simple,head_length=8,head_width=6,tail_width=1.3",fc="#272b2b",ec="none",connectionstyle=f"arc3,rad={bend}"))
def folder(x,y,c,s=1):
    p=np.array([[-51,-36],[-14,-36],[-6,-26],[48,-26],[48,36],[-51,36]])
    a.add_patch(Polygon(p*s+[x,y],fc=c,ec=ink,lw=.6))
    box(x-43*s,y-21*s,85*s,46*s,"white")
    for j in range(2):
        line(x-36*s,y+(-15+5*j)*s,x+25*s,y+(-15+5*j)*s,c)
    a.add_patch(Polygon(np.array([[-51,36],[-44,-4],[55,-4],[48,36]])*s+[x,y],fc=tint(c,.24),ec=ink,lw=.6))
    box(x-32*s,y+7*s,31*s,10*s,"white",c)
def stack(x,y,cs):
    for j,c in enumerate(cs):
        folder(x+(j-1)*9,y+(j-1)*31,c,.93)
def panel(x,y,w,h):
    return fig.add_axes([x/2160,1-(y+h)/1315,w/2160,h/1315])
for x,y,s in [(1,15,"a"),(893,15,"b"),(1340,15,"c"),(1,390,"d"),(647,448,"e"),(325,863,"f"),(1098,764,"g")]:
    txt(x,y,s,15,"left",weight="bold")
txt(63,93,"各部门\n办公资料")
stack(65,205,[brick,steel,green])
for y,c,s in [(150,brick,"项目文档"),(261,steel,"日常报表")]:
    arrow(138,205,183,y)
    folder(234,y,c,.87)
    arrow(289,y,344,206)
    txt(235,75 if y==150 else 329,s)
line(364,40,721,40)
txt(542,23,"共享文件库")
txt(411,111,"资料目录")
for j in range(3):
    y=138+49*j
    box(355,y,110,48,"#d1d1d2")
    box(361,y+5,98,38,"#e6e7e8")
    box(395,y+13,30,11,"white")
    line(402,y+31,420,y+31,l=1.6)
arrow(471,202,545,201,.5)
arrow(547,250,474,248,.45)
box(554,158,108,82,tint(steel,.68))
box(561,165,94,68,"white")
for j,v in enumerate([23,40,29,49,35]):
    box(570+j*16,224-v,11,v,[steel,green][j%2],"none")
box(599,240,18,16,"#ccc")
box(578,256,60,6,"#ccc")
txt(611,305,"月度汇总\n与在线预览")
arrow(674,208,728,208)
stack(793,208,[brick]*3)
txt(792,111,"归档副本")
for i in range(2):
    y=31+201*i
    ax=panel(937,y,307,139)
    ax.set(xlim=(0,100),ylim=(0,100),xticks=[],yticks=[],facecolor="#f5f6f7")
    for sp in ax.spines.values(): sp.set(color="#888",linewidth=.4)
    for t in range(20,100,20):
        ax.axhline(t,color="#ddd",lw=.3)
        ax.axvline(t,color="#ddd",lw=.3)
    for j,c in enumerate([steel,orange,green,"#656565"]):
        u,v=rng.normal(size=(2,350))
        ax.scatter([17,65,79,32][j]+5*u+i*4,[68,79,34,20][j]+5*v+u*(j-1)+i*5,s=.55,color=c,alpha=.85,lw=0)
    line(924,y,924,y+153,l=1.2)
    line(924,y+153,1256,y+153,l=1.2)
    txt(905,y+70,"引用次数",rotation=90)
    txt(938,y+172,["报告页数","附件页数"][i],ha="left")
arrow(1250,93,1250,299,-.33)
txt(1315,190,"季度",8)
for y in (44,117,703): line(1341,y,2157,y,l=1.7)
columns=[(1407,"编号"),(1534,"文档类型"),(1704,"归档目录"),(1892,"所属部门"),(2072,"共享范围")]
for x,s in columns: txt(x,80,s)
for j in range(10):
    row=[f"A{217+j}",["简报","计划书","会议纪要","报告"][j%4],f"第 {j//3+1} 季度 / 第 {j%3+1} 卷",["运营部","设计部","采购部","财务部","市场部"][j%5],["全员可见","部门内部","项目成员"][j%3]]
    for (x,_),s in zip(columns,row): txt(x,146+j*58.5,s)
ax=panel(95,451,508,276)
ax.spines[["top","right"]].set_visible(False)
ax.set(xlim=(-.35,12.35),ylim=(0,400),xticks=range(13),yticks=range(0,401,100))
ax.tick_params(labelsize=8.5)
txt(19,586,"月度访问量（次）",rotation=90)
txt(350,789,"月份")
for t in [4,5]: ax.axvline(t,color=ink,ls=":",lw=1.4)
txt(171,405,"资料库上线")
txt(387,405,"新目录启用")
for x,X in [(232,269),(330,309)]:
    line(x,413,X,429)
    line(X,429,X,451)
for i,c in enumerate([tan,tan,orange,orange,red,red,blue,navy]):
    y=910+i*41
    vals=[62,203,35,129,24,100,286,186][i]+rng.normal(0,9,13)+np.sin(np.arange(13)*.61+i)*[19,38,10,32,8,30,55,36][i]
    fill="white" if i in (1,3,5) else c
    ax.plot(range(13),vals,"o-",lw=.7,mfc=fill,mec=c,c=c,ms=3.8,mew=.65)
    line(4,y,33,y,c)
    a.plot(18,y,"o",ms=4,mfc=fill,mec=c,mew=.65)
    txt(46,y,["简报下载","简报浏览","计划书下载","计划书浏览","纪要下载","纪要浏览","报告浏览","报告下载"][i],ha="left")
txt(772,452,"封面印色样本")
txt(1151,459,"纸张色样")
def swatch(x,y,c,w):
    base=tint(c,w)
    a.add_patch(Circle((x,y),26.6,fc=base,ec=tint(c,.6),lw=.35))
    r=26*rng.random(520)**.5
    theta=rng.random(520)*np.pi*2
    a.scatter(x+r*np.cos(theta),y+r*np.sin(theta),color=c,alpha=.19,s=.55,lw=0)
for j,s in enumerate(["周报","月报","项目书","年报"]):
    for i in range(2): swatch(709+i*55,505+55*j,plum,[.76,.03,.81,.22][j]+.06*i)
    txt(805,505+55*j,s,ha="left")
for j,s in enumerate(["再生纸","铜版纸","卡纸"]):
    swatch(1102+j*52,527,"#512e34",[.32,.16,.06][j])
    txt(1102+j*52,613,s,rotation=90)
ax=panel(459,856,465,356)
ax.spines[["top","right"]].set_visible(False)
ax.set(xlim=(0,100),ylim=(3.5,-.5),yticks=range(4),yticklabels=["简报","计划书","纪要","报告"])
ax.tick_params(labelsize=9)
for i,c in enumerate([tan,orange]):
    ax.barh(np.arange(4)+(i-.5)*.37,[[37,26,93,15],[24,35,9,41]][i],height=.23,xerr=[[11,6,4,7],[9,5,6,10]][i],color=c,edgecolor=ink,lw=.55,error_kw=dict(elinewidth=.5,capsize=3,capthick=.5))
    box(824,876+i*39,21,21,c)
    txt(860,886+i*39,["线上","线下"][i],ha="left")
ax.axhline(1.5,color=ink,ls=(0,(1,8)),lw=.5)
txt(345,1035,"资料类型",rotation=90)
txt(690,1280,"阅读完成率（%）")
for x,s,cs in [(1267,"纸质档案",[green]*3),(1470,"电子档案",[steel]*3),(1782,"综合档案",[steel,green,steel])]:
    txt(x,777,s)
    stack(x,894,cs)
line(1334,902,1400,902)
line(1367,869,1367,935)
arrow(1550,902,1694,902)
txt(1622,870,"合并目录")
txt(1622,937,"去重统计")
txt(1268,991,"按部门汇总")
arrow(1856,902,1930,902)
txt(2051,783,"全部文档")
arrow(1962,943,1650,1029)
for i,x in enumerate([1175,1407,1639,1944,1998]):
    w=121 if i==4 else 181
    y=845 if i==4 else 1071
    ax=panel(x,y,w,w)
    u,v=rng.normal(size=(2,5700))
    p=41+13*u
    q=46+12*v+[-6,1,12,-4,5][i]*u
    dens=np.exp(-.5*(u*u+v*v))
    order=np.argsort(dens)
    ax.scatter(p[order],q[order],c=dens[order],cmap=cm,s=.45,lw=0,vmin=0,vmax=1.12)
    ax.set(xlim=(0,100),ylim=(0,100),xticks=range(0,101,25),yticks=range(0,101,25))
    ax.tick_params(labelsize=5 if i==4 else 6.2,length=2,pad=2)
    for sp in ax.spines.values(): sp.set_linewidth(.6)
    ax.text(.96,.95,["甲","乙","丙","丁","总"][i],color=red,ha="right",va="top",transform=ax.transAxes,fontsize=8)
    if i<4: txt(x+90,1050,["运营部","设计部","采购部","市场部"][i])
    if i in (0,3,4): txt(x-66 if i<4 else x-47,y+w/2,"收藏量",8,rotation=90)
txt(1240,1300,"浏览量")
arrow(1311,1301,1823,1301)
txt(1993,1300,"浏览量")
arrow(2050,1301,2128,1301)
txt(2055,1006,"浏览量",8)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.02,facecolor="#FFFFFF")
plt.close(fig)

