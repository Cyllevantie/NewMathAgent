# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon
import numpy as np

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

def palette():
    base = ["#ce3032","#ed8121","#f6bf2f","#358e44","#00796d","#3277b8","#76378f",
            "#e47175","#ffa84e","#fff07c","#a2d4a7","#80c9c1","#74b0dc","#ab71a9",
            "#4984b0","#55a1d6","#00934a","#2376b5","#fff02c","#ee1b26","#672d8f"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p=list(get_palette("auto"))
        base=[p[i%len(p)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        cmap=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        base[14:16]=[cmap(.35),cmap(.66)]
    return base

c=palette()
fig=plt.figure(figsize=(16,19.15))
ax=fig.add_axes([0,0,1,1],xlim=(0,1600),ylim=(1915,0))
ax.axis("off")
def label(x,y,s,size=24,align="center",angle=0,bold=False):
    ax.text(x,y,s,ha=align,va="center",rotation=angle,rotation_mode="anchor",
            fontsize=.72*size,weight="bold" if bold else "normal",zorder=6)
def box(x,y,w,h,color,edge="none",r=0,lw=1.6,z=2):
    kw=dict(facecolor=color,edgecolor=edge,lw=lw*.72,zorder=z)
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",**kw)
                 if r else Rectangle((x,y),w,h,**kw))
def line(x,y,X,Y,color="black",width=3,z=1):
    ax.plot([x,X],[y,Y],lw=.72*width,c=color,solid_capstyle="butt",zorder=z)
def disc(x,y,r,color,edge="black"):
    ax.add_patch(Circle((x,y),r,facecolor=color,edgecolor=edge,lw=1.25,zorder=4))
def tint(color,f=.6):
    return (1-f)*np.asarray(matplotlib.colors.to_rgb(color))+f

for key,x,y in zip("ABCDEF",[0,0,0,1019,1019,1019],[14,747,1266,747,1158,1535]):
    label(x,y,key,30,"left",bold=True)
for x,w in [(13,445),(468,453),(934,484)]:
    box(x,66,w,295,"#f0f0f0",r=17)
box(13,374,1405,335,"#f0f0f0",r=32)
label(234,30,"数据类别概览\n（五类记录）",25,bold=True)
label(692,30,"分组统计与\n各类指标分布",25,bold=True)
label(1174,43,"分类索引",26,bold=True)
label(22,174,"记录\n类别",24,"left")
label(22,321,"分组占比",23,"left")
for i,(x,y) in enumerate([(175,147),(268,125),(367,174),(185,231),(268,222)]):
    col=[c[4],c[20],c[3],c[7],c[1]][i]
    rad=[39,42,51,25,42][i]
    disc(x,y,rad,tint(col,.77),col)
    for a in np.arange(0,360,45):
        t=np.deg2rad(a)
        line(x+.76*rad*np.cos(t),y+.76*rad*np.sin(t),x+rad*np.cos(t),y+rad*np.sin(t),col,4,5)
    label(x,y,f"{i+1:02}",21,bold=True)

def strip(x,y,w,k,n):
    for i in range(n):
        xx=x+w*i/n
        box(xx,y,w/n-3,16,tint(c[k],.71 if i%2 else .79),"#222222")
for k in range(3):
    strip(170,299+k*21,250,[3,5,0][k],[1,4,4][k])
for i,title in enumerate(["分类总览","分项占比","分组区间"]):
    y=79+i*98
    label(470,y+26,title,24,"left")
    for j,k in enumerate([3,5,0]):
        strip(655,y+j*22,263,k,1 if not i+j else 4)
        if i==2:
            for q in range(4):
                line(655+66*q,y+j*22-3,712+66*q,y+j*22-3,c[k],3,4)
label(1037,86,"指标类别",24)
label(1294,99,"组合类别\n编号",23)
for i,w in enumerate([86,131,66,111,71]):
    y=109+51*i
    box(1036-w*.5-25,y+12,w+50,31,"none","#191919",15)
    box(1036-w*.5,y,w,24,c[16+i],"black")
label(1160,229,"+",34)
for i in range(2):
    y=151+i*99
    box(1200,y+15,207,32,"none","#222222",16)
    for j,(x,w,col) in enumerate([(1212,57,"#f07da0"),(1274,87-i*20,c[15]),(1341,56,"#10dd94")][:2+i]):
        box(x,y,w,28,col,"black")
        label(x+w/2,y+14,str(1+i+j).zfill(2),21)
    label(1301,y+61,["两类组合","三类组合"][i],19)
label(1301,333,"…",24)
label(382,389,"分类样本与统计指标对照",24)

def tile(x,y,color,tag):
    pts=np.array([[-87,29],[-37,-41],[85,-31],[34,41]])
    for off,fill in [(5,tint(color,.27)),(0,tint(color,.57))]:
        ax.add_patch(Polygon(pts+[x,y+off],facecolor=fill,edgecolor="#222222",lw=1.5,zorder=3))
    disc(x,y,18,color)
    label(x-39,y+1,tag,17,bold=True)
tile(124,520,"#c5a783","00")
for i,(x,y) in enumerate([(609,554),(511,441),(650,446),(507,642),(451,550)]):
    tile(x,y,c[16+i],f"{i+1:02}")
for i in range(5):
    disc(236+i%3*43+(i//3)*23,430+i//3*40,15,tint(c[16+i],.65),c[16+i])
for x,w in [(238,125),(741,48)]:
    line(x,533,x+w,533,"#222222",3,4)
    ax.add_patch(Polygon([(x+w-21,523),(x+w,533),(x+w-21,543)],color="#222222",zorder=4))
for i,title in enumerate(["分类数量","分组差异","指标分布","类别占比"]):
    y=428+i*74
    label(909,y,title,27,"left")
    if i==0:
        disc(867,y,21,"none")
    elif i==1:
        for j in range(2):
            box(842+j*24,y-14,24,29,["white",c[19]][j],"black",3,3)
    elif i==2:
        for j in range(3):
            box(844+j*17,y+20-14*(j+1),11,14*(j+1),"#242424")
    else:
        box(838,y-35,58,70,tint(c[16],.73),r=10)
        box(843,y-30,48,60,c[16],"black",10,3)

# 两套示意统计共用类别顺序，数值为按图估读。
groups=np.repeat(np.arange(7),[8,5,4,9,8,1,1])
def stacked(y,scale,step,totals,lower):
    pitch=24.5
    for i in range(36):
        x=108+i*pitch
        line(x,y-273,x,y+13,"#e9e9e9",2.8)
    for k in range(12):
        h=k*scale*step/2
        if h>270: break
        line(94,y-h,981,y-h,"#e9e9e9",2.8 if k%2==0 else 1.7)
        if k%2==0: label(88 if step==25 else 94,y-h,str(k*step//2),25,"right")
    for i,(g,total,lo) in enumerate(zip(groups,totals,lower)):
        x=108+i*pitch
        box(x-11,y-total*scale,22,(total-lo)*scale,c[g+7])
        box(x-11,y-lo*scale,22,lo*scale,c[g])
        label(x,y+12,f"数据分类编号 {i+1:02}",18,"right",90)
    for g in range(7):
        ids=np.where(groups==g)[0]
        a,b=108+pitch*ids[[0,-1]]
        line(a-11,y+170,b+11,y+170,c[g],6)
        if g<5: label((a+b)/2,y+187,f"类别 {g+1}",19)
        else: label(a,y+179,f"类别 {g+1}",18,"right",90)
stacked(1041,2.18,25,
 [13,11,53,1,25,1,1,19,1,10,6,3,61,29,1,1,1,19,50,1,5,119,13,16,3,1,28,5,62,15,2,10,50,39,24,21],
 [11,11,40,1,23,1,1,8,1,8,6,3,52,18,1,1,1,15,15,1,4,83,11,6,2,1,24,3,57,5,1,7,46,36,12,2])
stacked(1610,.0945,1000,
 [2030,60,410,140,2740,130,190,600,3,50,20,15,220,500,3,4,8,170,490,3,30,1430,300,125,23,15,310,55,820,210,6,165,565,355,285,110],
 [1750,52,365,117,2040,103,146,490,2,30,14,10,167,305,2,3,5,75,434,3,13,775,152,97,15,12,146,37,411,177,3,78,155,144,255,80])
label(19,916,"各分类的记录数",25,angle=90)
label(19,1480,"各分类的指标总数",25,angle=90)

for a,b in [(758,826),(834,1030)]:
    line(1108,a,1108,b,"black",3.4)
line(1108,1030,1418,1030)
for v in [0,200,400,600,2000,2500]:
    y=1021-v*.294 if v<2000 else 822-(v-2000)*.117
    line(1102,y,1108,y)
    label(1096,y,str(v),20,"right")
for i,v in enumerate([2380,474,470,305,129,40,38]):
    x=1134+42.8*i
    h=min(v,630)*.294
    box(x-19.5,1021-h,39,h,c[14])
    if v>2000: box(x-19.5,777,39,48,c[14])
    line(x,1030,x,1037)
    label(x,1045,["1","2","3–5","6–10","11–20","21–30","31+"][i],16,"left" if i>1 else "center",-45 if i>1 else 0)
label(1032,893,"分组数量",25,angle=90)
label(1259,1107,"分组规模",26)
p=fig.add_axes([1129/1600,495/1915,275/1600,284/1915])
rng=np.random.default_rng(8986)
u=np.clip(rng.normal(2.25,.84,6500),-.38,5.8)
v=np.maximum(-.3,u+.55+rng.normal(size=u.size)*np.maximum(.11,.68-.124*u))
v[rng.choice(len(u),115,replace=False)]=-.3
p.scatter(np.maximum(0,np.log10(np.maximum(1,np.rint(10**u)))),v,s=9,c=[c[15]],alpha=.88,linewidths=0)
p.set(xlim=(0,6.05),ylim=(-.3,6.25))
for axis in (p.xaxis,p.yaxis):
    axis.set_ticks([1,3,5],labels=[f"$10^{i}$" for i in (1,3,5)])
    axis.set_ticks([2,4,6],minor=True)
p.tick_params(which="both",length=0,labelsize=20,pad=6)
p.set_axisbelow(True)
p.grid(color="#ebebeb")
p.grid(which="minor",color="#f7f7f7")
for spine in p.spines.values(): spine.set_visible(False)
label(1051,1279,"第二组\n记录数",26,angle=90)
label(1270,1487,"第一组\n记录数",25)
for i in range(11):
    x=1138+i*26
    line(x,1547,x,1828,"#e9e9e9",2.7)
for i in range(7):
    y=1815-43.2*i
    line(1128,y,1409,y,"#e9e9e9",2.5)
    if not i%2: label(1124,y,str(i*1000),25,"right")
for i,val in enumerate([760,653,775,1700,5900]):
    x=1164+52*i
    box(x-23.5,1815-val*.0432,47,val*.0432,c[15],"black",lw=3.4)
    label(x,1842,str(i+1),25)
label(1044,1690,"记录数量",25,angle=90)
label(1271,1885,"每条记录的\n类别数",25)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

