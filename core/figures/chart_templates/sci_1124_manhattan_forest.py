# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Wedge, Polygon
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

def _resolve_colors():
    base = ["#cd302a","#c4c0c0","#ecf4e6","#e6eaf6","#fae7ed","#efeff1","#d3d3d6","#bc2030","#231f20"]
    name = os.environ.get("NMA_FIG_CMAP","").strip()
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        base = [pal[i%len(pal)] for i in range(len(base))]
    if name:
        cmap = plt.get_cmap(name)
        base[2:6] = [0.72+0.28*np.array(cmap(v)[:3]) for v in (.2,.5,.85,.1)]
        base[6] = cmap(.55)
    return base

red,gray,green,blue,pink,shade,bar,accent,ink = _resolve_colors()
fig = plt.figure(figsize=(15,1258/120))
ax = fig.add_axes([0,0,1,1], xlim=(0,1800),ylim=(1258,0))
ax.axis("off")

def label(x,y,s,size=28,align="center",bold=False,color="black",**kw):
    ax.text(x,y,s,fontsize=size*.6,ha=align,va="center",weight="bold" if bold else "normal",color=color,**kw)

def line(x,y,u,v,w=1.45,c="black",ls="-"):
    ax.plot([x,u],[y,v],color=c,lw=w*.6,ls=ls,solid_capstyle="round")

def box(x,y,w,h,c,edge="none",radius=0,ls="-"):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={radius}",facecolor=c,edgecolor=edge,lw=.8,ls=ls))

for x,y,s in [(31,29,"A"),(1183,29,"B"),(31,506,"C"),(1183,506,"D")]:
    label(x,y,s,53,bold=True,color=ink,fontfamily="DejaVu Sans")

# A 三组样本的合并分析
for i,x in enumerate(np.arange(297,470,43)):
    c=red if i in (0,4) else gray
    ax.add_patch(Circle((x,41.5),8.6,color=c,lw=0))
    box(x-17.4,53,34.8,33,c,radius=3.4)
    for d in (-1,1):
        line(x+10*d,64,x+10*d,87,2.6,"white")
        line(x+5.3*d,83,x+5.3*d,120,8.4,c)
label(756,60,"多来源样本的目标状态关联分析",31)
label(756,98,"基于三个独立数据集的汇总结果",30)
for x,c,title,n,m in [(263,green,"样本库一","25,657","342,869"),(604,blue,"样本库二","11,821","135,106"),(944,pink,"样本库三","6,141","120,786")]:
    box(x-162.5,169,325,145,c,"#d8d8d8",23,(0,(4,4)))
    label(x,203,title,28)
    line(x-57,219,x+57,219,1.2)
    label(x,240,f"{n} 个目标样本")
    label(x,276,f"{m} 个对照样本")
    line(x,315,x,376)
    ax.add_patch(Polygon([(x-6,372),(x,383),(x+6,372),(x,374)],fc=ink))
box(99,384,1006,62,shade,radius=23)
label(612,413,"合并分析共纳入 43,619 个目标样本和 598,761 个对照样本",28)

# B 依据参考图估读各位置的比值与误差
ratios=[1.276,1.257,1.186,1.164,1.117,1.098,1.087,1.058,1.053,1.053,1.051,1.049,1.042,.966,.959,.957,.953,.95,.949,.944,.929,.924,.912,.845]
errs=[.111,.019,.044,.031,.016,.022,.016,.015,.016,.016,.016,.015,.015,.014,.014,.014,.015,.016,.02,.019,.015,.022,.014,.029]
line(1330,31,1330,416)
line(1330,416,1782,416)
line(1330,268,1782,268,2)
for i in range(8,15):
    y=268-(i-10)*59.35
    line(1321,y,1330,y)
    label(1315,y-2,f"{i/10:.1f}",28,"right")
for i,(value,err) in enumerate(zip(ratios,errs)):
    x=1339.5+18.85*i
    y=268-(value-1)*593.5
    ax.add_patch(Rectangle((x-7.5,268),15,y-268,fc=bar if i<23 else accent,ec="black",lw=.8))
    line(x,y-err*593.5,x,y+err*593.5,1.2)
    for sign in (-1,1):
        z=y+sign*err*593.5
        line(x-2.5,z,x+2.5,z,1.2)
label(1241,204,"目标状态的比值比",28,rotation=90)
label(1554,444,"24 个关联位置的首要指标",29)
for x,t,d in [(1452,"比值升高",-1),(1673,"比值降低",1)]:
    label(x,30,t)
    line(x-50*d,60,x+47*d,60)
    ax.add_patch(Polygon([(x+55*d,60),(x+44*d,55),(x+47*d,60),(x+44*d,65)],fc=ink))
label(1575,99,"第 24 项的负向关联",27,bold=True,color=red)
ax.plot([1739,1774,1774],[96,96,246],lw=1.5,color="black",ls=(0,(2,2)))
ax.add_patch(Polygon([(1761,238),(1774,262),(1787,238),(1774,243)],fc="black"))
ax.add_patch(Circle((1579.5,161),30,fc=gray,ec="black",lw=.9))
ax.add_patch(Wedge((1579.5,161),30,0,14.4,fc=red,ec="black",lw=.8))
for y,c,t in [(146,gray,"甲类 96%"),(178,red,"乙类 4%")]:
    ax.arrow(1624,y,18,0,width=5,head_width=13,head_length=6,length_includes_head=True,color=c,lw=0)
    label(1650,y,t,27,"left")

# C 估计值和区间采用原表的显示精度
rows=[
("分组状态","无",587026,1,1,1,""),
("","一级",59198,.84,.82,.87,"9.6E-22"),
("","二级",1489,.71,.66,.76,""),
("主要因素","因素一",21467,.81,.77,.86,"4.5E-15"),
("","因素二",6325,.87,.79,.96,"0.0052"),
("","因素三",2906,.74,.64,.85,"3.4E-5"),
("","因素四",918,.48,.30,.78,"0.0030"),
("系统类别","类别一",4012,.83,.72,.95,"0.0081"),
("","类别二",1086,.63,.50,.81,"0.0002"),
("","类别三",907,.95,.73,1.25,"0.7249"),
("","合计",6005,.80,.70,.90,"8.7E-5")]
for x,t,ha in [(85,"分析变量","left"),(508,"样本数","right"),(652,"指标 24 的效应","center"),(790,"比值比","left"),(1116,"显著性","right")]:
    label(x,539,t,27,ha,True)
for i,(group,name,n,v,lo,hi,p) in enumerate(rows):
    y=604+56.3*i
    if i%2:
        ax.add_patch(Rectangle((72,y-27),1059,54,fc=shade))
    if group:
        label(85,y-2,group,27,"left",True)
    label(280,y,name,27,"left")
    label(508,y,f"{n:,}",27,"right")
    label(789,y,"参照组" if i==0 else f"{v:.2f} [{lo:.2f}, {hi:.2f}]",26,"left")
    if p:
        label(1116,y,p,26,"right")
    a,b,x=[530+162.67*j for j in (lo,hi,v)]
    if i==10:
        ax.add_patch(Polygon([(a,y),(x,y-11),(b,y),(x,y+11)],fc=ink,ec="black",lw=.7))
    else:
        line(a,y,b,y)
        for z in (a,b):
            line(z,y-5.5,z,y+5.5)
        ax.plot(x,y,"s",color="black",ms=5.2)
ax.add_patch(Rectangle((71,570.5),1061,623.8,fill=False,lw=2.4,joinstyle="round"))
for x in (530,774):
    line(x,571,x,1194,4)
for y in (741.5,969.5):
    line(74,y,1130,y,2.5,ls=(0,(2.7,1.6)))
line(692.67,571,692.67,1194,1.5,ls=(0,(3,1.6)))
for j in range(4):
    x=530+81.33*j
    line(x,1194,x,1209,4)
    label(x,1234,f"{j/2:g}",28)

# D 纵向排列的连续指标与效应区间
label(1500,540,"指标 24 与各项观测值的关联",28)
label(1750,569,"显著性",24)
line(1380,594,1380,1115)
line(1380,1115,1730,1115)
line(1555,594,1555,1115,1.2,"#444444",(0,(3,2)))
for i in range(-2,3):
    x=1555+87.5*i
    line(x,1115,x,1121 if i%2 else 1127)
    if not i%2:
        label(x,1148,f"{i*.05:.1f}",28)
label(1550,1206,"回归系数的效应量",28)
effects=[-.0812,-.0644,-.0497,-.0402,-.0367,-.0329,-.0324,-.018,-.016,-.007]
half=[.0088,.0085,.0092,.0088,.0094,.0095,.0091,.0094,.0094,.0077]
sig=[(3.5,-74),(2.0,-50),(3.0,-26),(1.9,-19),(2.3,-14),(8.3,-12),(1.2,-10),(1.7,-4),(9.1,-4),(8.5,-2)]
for i,(v,h,(coef,exp)) in enumerate(zip(effects,half,sig)):
    y=627.5+50.45*i
    x=1555+1750*v
    line(1368,y,1380,y)
    label(1360,y-1,f"观测项 {i+1:02d}",27,"right")
    line(x-h*1750,y,x+h*1750,y,1.4,accent)
    for z in [x-h*1750,x+h*1750]:
        line(z,y-6,z,y+6,1.3,accent)
    ax.add_patch(Circle((x,y),7.5,fc=accent,zorder=3))
    label(1759,y,rf"${coef:.1f}\times 10^{{{exp}}}$",30,"right")

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
