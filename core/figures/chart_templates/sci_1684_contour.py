# -*- coding: utf-8 -*-
"""十面板流程与分布示意。数据按参考图估读，仅用于展示版式。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Polygon, Rectangle, FancyArrowPatch
from matplotlib.path import Path as MPath
from matplotlib.patches import PathPatch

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
rng = np.random.default_rng(8581)
colors = ["#ff1910","#0066a6","#00a550","#00b6ff","#409a8d","#285b55","#9f519a","#f4e400","#d79b5e","#929292"]
cm = plt.get_cmap(os.environ.get("NMA_FIG_CMAP") or "jet")
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette = list(get_palette("auto"))
    colors = [palette[i % len(palette)] for i in range(len(colors))]
elif os.getenv("NMA_FIG_CMAP"):
    colors = cm(np.linspace(.08,.94,len(colors)))
red,blue,green,cyan,teal,deep,purple,yellow,ochre,gray = colors
k = "#101010"
fig = plt.figure(figsize=(12,7.79),dpi=100)
ax = fig.add_axes([0,0,1,1],xlim=(0,1200),ylim=(779,0))
ax.axis("off")

def txt(x,y,s,size=13,c=k,rot=0,align="center",bold=False):
    ax.text(x,y,s,ha=align,va="center",fontsize=size*.72,color=c,rotation=rot,
            fontweight="bold" if bold else "normal",linespacing=1.04,zorder=9,
            family="DejaVu Sans" if str(s).isascii() else "sans-serif")

def line(x,y,u,v,c=k,w=.65):
    ax.plot([x,u],[y,v],lw=w,color=c,zorder=4)

def arrow(x,y,u,v,scale=11):
    ax.add_patch(FancyArrowPatch((x,y),(u,v),arrowstyle="Simple,tail_width=0.65,head_width=5,head_length=8",
                   mutation_scale=scale/10,linewidth=.16,color=k,shrinkA=0,shrinkB=0))

def box(x,y,w,h,c=k,lw=.8):
    ax.add_patch(Rectangle((x,y),w,h,fill=False,edgecolor=c,lw=lw,zorder=6))

def oval(x,y,w,h,c,ec=k,lw=.6,angle=0):
    ax.add_patch(Ellipse((x,y),w,h,facecolor=c,edgecolor=ec,lw=lw,angle=angle,zorder=5))

def poly(vertices,fc,ec=k,w=.65):
    ax.add_patch(Polygon(vertices,closed=True,facecolor=fc,edgecolor=ec,lw=w,zorder=5))

for a,x,y in zip("ABCDEFGHIJ",[10,10,10,10,10,615,610,777,604,608],[16,129,244,449,593,10,201,201,392,593]):
    txt(x,y,a,24,bold=True)

# A 连接流程
for j,(x,y,u,v) in enumerate([(22,58,120,56),(202,69,282,56),(337,46,415,60),(469,71,543,53)]):
    oval(x,y,30,30,teal)
    oval(x,y+3,18,18,deep,deep)
    t = np.linspace(0,np.pi*2,160)
    r = 15+6*np.cos(t*7+j*.35)+3*np.cos(t*14)+2*np.sin(3*t)
    poly(np.c_[u+1.14*r*np.cos(t),v+.9*r*np.sin(t)],purple)
    z=x+25
    oval(z,y+2,16,4,ochre)
    sy = [50,60,38,63][j]
    sx = [61,243,377,508][j]
    poly([(sx-8,sy-2),(sx-4,sy-6),(sx+4,sy-6),(sx+7,sy),(sx+1,sy-2),(sx-1,sy+1),(sx+2,sy+6),(sx-4,sy+6)],yellow)
    px,py=[(82,44),(243,44),(376,48),(508,41)][j]
    oval(px,py,15,4,"#767676")
    oval(px+6,py-3,3,3,red)
    if j: oval(sx+4,sy+2 if j!=3 else sy-28,5,5,red)
    if j<3: arrow(u+23,61,[185,322,452][j],61,5)
oval(145,44,6,6,red)
for x,y,s in [(46,27,"模块甲"),(87,27,"组５"),(34,83,"单元甲"),(77,78,"接口甲"),(174,44,"信号段")]:
    txt(x,y,s,11.5)
txt(148,21,"标记",12,red)
for x,y,u,v in [(50,34,58,43),(88,34,86,40),(48,65,40,74),(81,50,81,70),(151,29,146,39)]:
    line(x,y,u,v,"#606060",.45)

# B、D 方案示意
def system(x,y):
    path=MPath([(x-37,y+7),(x-21,y-6),(x-13,y+15),(x,y+4),(x+7,y-11),(x+32,y-9),(x+40,y),(x+35,y+6),(x+30,y),(x+23,y+8),(x+18,y+4),(x+12,y+9),(x,y+4)],
               [1]+[4]*12)
    ax.add_patch(PathPatch(path,facecolor="#231f20",edgecolor=k,lw=1))
    oval(x+30,y-7,5,6,k)
    oval(x+34,y-2,1.3,1.3,"white","white",.15)
for i,(x,y,mid,end) in enumerate([(144,187,279,404),(187,523,322,447)]):
    system(x-68,y-5) if not i else system(53,485)
    txt(74 if not i else 86,208 if not i else 506,"系统甲（配置一）" if not i else "系统乙（混合配置）",13)
    if i:
        txt(25,525,"配置甲（75%）",14,align="left")
        txt(25,542,"配置乙（25%）",14,align="left")
    txt(x-72,y-52,"导入增强型模块组\n及基础信号单元",14,align="left")
    txt(mid,y-52 if not i else y-43,"方案甲或对照\n± 辅助信号" if not i else "方案甲",14)
    txt(end,y-43,"标记信号段",14)
    line(x,y,end,y)
    for m in range(3): line(end+4+14*m,y,end+14+14*m,y)
    arrow(end+44,y,end+59,y,9)
    for z,s in zip([x,mid,end,end+48],["第0天","第1天","第2天","2小时"]):
        if z<=end: arrow(z,y-29,z,y-6,8)
        txt(z,y+11,s,12)
    txt(end+83,y,"分布\n检测",14)

def key(x,y,c,s,size=12):
    oval(x,y,8,8,c)
    txt(x+9,y,s,size,align="left")
key(479,229,k,"对照")
key(531,229,red,"方案甲")
key(479,244,blue,"方案甲＋辅助信号")
key(469,590,red,"增强型配置甲",13)
key(469,612,"white","基础型配置乙",13)
key(1137,648,blue,"类型一",14)
key(1137,665,green,"类型二",14)
for i,(c,s) in enumerate(zip([gray,k,blue,red],["无模块","基础模块","阴性模块","阳性模块"])):
    key(1115,67+15*i,c,s)
    
# 各分布窗用局部坐标表示，混合正态等高线与长尾散点共用中心位置
def frame(x,y,w,h,first=True,mode="C"):
    box(x,y,w,h,"#aaa" if mode in "CEI" else k,.68)
    for i in range(1,21):
        line(x+w*i/21,y+h,x+w*i/21,y+h+(3 if i%5==0 else 1.3),k,.45)
        line(x,y+h*i/21,x-(3 if i%5==0 else 1.4),y+h*i/21,k,.4)
    if first:
        for f,s in zip([.08,.33,.57,.78],["10⁵","10⁴","10³","0"]):
            txt(x-2,y+h*f,s,10,align="right")
    if mode!="F" or first:
        for f,s in zip([.19,.52,.76,.93],["0","10³","10⁴","10⁵"]):
            txt(x+w*f,y+h+11,s,11.5)

def density(x,y,w,h,components,n,levels=9,ink="#555555",show=True):
    xx,yy=np.meshgrid(np.linspace(0,w,155),np.linspace(0,h,155))
    total=0
    for a,b,s,t,r,p in components:
        X,Y=(xx-a)/s,(yy-b)/t
        total+=p*np.exp(-.5*(X*X-2*r*X*Y+Y*Y)/(1-r*r))
        if show:
            z=rng.standard_normal((int(n*p),2))
            pts=np.c_[a+s*z[:,0],b+t*(r*z[:,0]+np.sqrt(1-r*r)*z[:,1])]
            dots(x,y,w,h,pts[(z*z).sum(1)>5],k,1.5)
    ax.contour(x+xx,y+yy,total,levels=np.geomspace(.035,.98,levels),colors=ink,linewidths=.48,zorder=3)

def dots(x,y,w,h,z,c,s=1,alpha=1):
    valid=(z[:,0]>2)&(z[:,0]<w-2)&(z[:,1]>2)&(z[:,1]<h-2)
    ax.scatter(x+z[valid,0],y+z[valid,1],c=c,s=s,alpha=alpha,edgecolors="none",zorder=2)
    
def xlabel(x,y,s,end,width):
    txt(x,y,s,14,align="left")
    arrow(x+width,y,end,y)
for j,(x,y,w,h,s,val,n) in enumerate([(37,265,127,127,"对照","0.09",2),(175,265,127,127,"方案甲","2.35",420),(312,265,128,127,"方案甲＋辅助信号","0.11",2),(35,616,125,125,"基础型配置乙","0",0),(168,616,125,125,"增强型配置甲","2.06",115)]):
    frame(x,y,w,h,j in (0,3),"C")
    txt(x+w/2,y-11,s,15)
    box(x+7,y+9,w-21,h-54)
    txt(x+w-22,y+21,val,13.5,align="right")
    comps = [(25,106,5.6,5,-.16,1),(43,104,8,3,.32,.42),(61,106,7,4.5,-.25,.86)]
    if j>=3: comps=[(29,93,4,4,.05,1),(49,93,9,3,0,.4),(67,93,7,4,.04,.84)]
    if j==1: comps=[(26,102,6.1,5,-.3,1),(42,102,8,4,.35,.54),(60,103,7,4,-.3,.89)]
    density(x,y,w,h,comps,700 if j==1 else 170,10)
    if n:
        cloud=np.c_[rng.normal(57,8,n),98-rng.gamma(3,6,n)]
        cloud[:n//4,0]-=28
        if n<4: cloud=np.array([[19,80],[71,80]]) if j==0 else np.array([[48,69],[70,68]])
        dots(x,y,w,h,cloud,k,2.1)
for y,s in [(361,"标记强度"),(710,"标记强度")]:
    txt(7,y,s,12,rot=90)
    arrow(8,y-31,8,y-82)
xlabel(37,416,"通道一信号",421,83)
xlabel(34,764,"通道一信号",288,83)
for j,x in enumerate([649,779,817,947]):
    y=30 if j<2 else 219
    frame(x,y,124,124,j%2==0,"F")
    txt(x+62,y-13,["阴性模块","阳性模块"][j%2],16)
    box(x+4 if j<2 else x+9,y+19 if j<2 else y+8,78 if j<2 else 109,98 if j<2 else 57)
    txt(x+8 if j<2 else x+13,y+31 if j<2 else y+19,["17.7","50.8","0.65","5.22"][j],14,align="left")
    if j<2:
        for mean,std,n in [([89,92+4*j],[4,3],130+100*j),([71,95+4*j],[12,2.5],45+290*j)]:
            dots(x,y,124,124,rng.normal(mean,std,(n,2)),k,.7,.36)
    else:
        for a,b,s,t,n in [(50,81,7,6,910),(74,82,10,5,670),(74,55,11,9,24 if j==2 else 96)]:
            z=rng.standard_normal((n,2))
            score=np.exp(-.5*(z*z).sum(1))*min(1,n/650)
            score=np.clip(score+rng.normal(0,.17,len(score)),0,1)
            order=np.arange(len(score))
            dots(x,y,124,124,(z*[s,t]+[a,b])[order],cm(score[order]),2.15,.88)
txt(618,120,"状态判定",14,rot=90)
arrow(618,78,618,35)
txt(785,306,"通道三",14,rot=90)
arrow(786,263,786,226)
xlabel(649,178,"通道二",898,49)
xlabel(817,369,"通道二",1062,49)

for x in (649,815,949):
    frame(x,413,127,127,x!=949,"I")
density(649,413,127,127,[(76,42,5.7,6.5,-.6,1),(59,32,7,4,-.4,.37),(49,46,13,3.5,-.2,.2)],165,11)
poly([(692,450),(700,434),(719,433),(725,438),(710,455)],"none",cyan,.9)
poly([(708,471),(710,457),(731,430),(739,429),(744,440),(736,473),(729,475)],"none",red,.9)
txt(677,426,"10.4\n固定型",12)
txt(749,484,"72.9\n流动型",13)
for x,c,s,f in [(815,cyan,"固定型模块","0.07"),(949,red,"流动型模块","1.94")]:
    txt(x+63,402,s,16,c)
    box(x+50,416,69,71,c,.9)
    txt(x+111,427,f,14,align="right")
density(815,413,127,127,[(96,92,4.2,5.5,-.35,1)],220)
density(949,413,127,127,[(84,94,7.5,6.6,-.34,1)],1550,12)
dots(949,413,127,127,rng.normal([84,73],[9,12],(530,2)),k,1.9)
txt(616,499,"通道四信号",14,rot=90)
txt(782,511,"标记强度",14,rot=90)
arrow(624,455,624,422)
arrow(789,473,789,423)
xlabel(649,566,"通道五信号",776,91)
xlabel(815,566,"通道四信号",1072,86)

# 柱图保留组内点、误差线和图示显著性，数值为视觉估计
def chart(x,y,right,bottom,top,step,label,lx,decimal=False):
    line(x,y,x,bottom)
    line(x,bottom,right,bottom)
    def yy(v):
        return bottom-v/top*(bottom-y)
    for v in np.arange(0,top+.001,step):
        line(x-3,yy(v),x,yy(v))
        txt(x-5,yy(v),f"{v:.1f}" if decimal else f"{v:g}",11.5,align="right")
    txt(lx,(y+bottom)/2,label,15,rot=90)
    return yy

def bar(x,yy,vals,c,width=18,spread=6,radius=5.2,avg=None,err=None):
    m=np.mean(vals) if avg is None else avg
    e=np.std(vals,ddof=1) if err is None else err
    box(x-width/2,yy(m),width,yy(0)-yy(m),k,.55)
    line(x,yy(m),x,yy(m+e),k,.55)
    line(x-3,yy(m+e),x+3,yy(m+e),k,.55)
    for dx,v in zip(rng.permutation(np.linspace(-spread,spread,len(vals))),vals):
        oval(x+dx,yy(v),radius,radius,c)
def sig(a,b,y,s):
    line(a,y,b,y)
    txt((a+b)/2,y-5,s,11)
yy=chart(493,272,574,394,6,2,"标记阳性占比（%）",470)
for x,vs,c in [(506,[0,.13,.05,.06,.7,.28],k),(533,[1.3,1.5,1.9,2.2,2.8,3.05,4.9,1.85],red),(561,[0,.2,.12,.57,.18],blue)]:
    bar(x,yy,vs,c,17)
sig(506,531,289,"****")
sig(534,561,274,"****")
yy=chart(973,31,1095,153,500,100,"输出量（计数）",936)
for x,c,vs in zip([992,1020,1048,1076],[gray,k,blue,red],[[0,0,0],[50,72,116],[87,98,79,125],[188,232,269,333,382]]):
    bar(x,yy,vs,c,18,6 if x in [992,1048] else .1,4.7)
txt(1062,165,"方案甲",12)
for i,s in enumerate(["****","***","***"]): sig(992+28*i,1076,54-16*i,s)
def pair(x,y,r,b,top,step,lx,name,vs,angle=False):
    yy=chart(x,y,r,b,top,step,name,lx)
    for j,(vals,c) in enumerate(zip(vs,[blue,red])):
        u=x+(r-x)*(.28+.43*j)
        bar(u,yy,vals,c,23,8,4.9)
        txt(u,b+(22 if angle else 17),(["固定型","流动型"] if angle else ["阴性\n模块","阳性\n模块"])[j],11.5,rot=42 if angle else 0)
    sig(x+20,r-23,y+6,"****")
pair(669,229,743,339,30,10,632,"指标三阳性占比（%）",[[5.2,7.5,7.4,8.5,11.2,11.5,13,14.6],[16.2,19.2,19.4,19.9,20.1,24.9]])
pair(1116,219,1199,344,8,2,1085,"指标三阳性占比（%）",[[.4,.5,.6,.7,.77,.82,1.2,1.28,1.3,1.7,1.9],[1.7,1.9,2.2,2.7,3.1,4,4.7,5.8]])
pair(1117,418,1197,540,8,2,1091,"标记阳性占比（%）",[[0,.1,.2,.27,.4,.13,.08,.03,.07],[.8,1.4,1.6,1.9,3.7,3.9,4.5,5,5.5,6.5,7.2]],True)
for idx,x in enumerate([360,675,936]):
    b=743 if not idx else 741
    yy=chart(x,621 if not idx else 619,x+182,b,2.5 if not idx else 100,.5 if not idx else 20,
             ["标记阳性占比（%）","流动型中占比（%）","阳性组中占比（%）"][idx],x-34,not idx)
    for j,g in enumerate("DJIC"):
        center=x+23+46*j
        if idx==0:
            vals=[[.45,.57,.72,1.58],[.98,1.61,1.71,1.87],[.74,.87,1.14,1.18],[.86,1,1.25,1.29]][j]
            low=[[0,.02,.08,.15],[0,.04,.12,.36],[0,.01,0,0],[0,.01,.01,0]][j]
            bar(center-9,yy,vals,red,13,3,5.5)
            bar(center+9,yy,low,"white",13,3,5.5)
        else:
            means=[[57,34,52,33,42,44,51,31],[43,53,34,52,24,62,36,54]][idx-1]
            errors=[[11,7,12,12,10,13,10,7],[13,13,26,17,21,20,23,16]][idx-1]
            for i,c in enumerate([blue,green]):
                m,e=means[2*j+i],errors[2*j+i]
                vals=np.clip(rng.normal(m,.78*e,12),5,84)
                bar(center-9+18*i,yy,vals,c,13,3.2,5.5,m,e)
        sig(center-9,center+9,[[658,643,669,670],[643,655,661,659],[646,638,632,635]][idx][j],
            [["***","****","****","****"],["****","****","ns","****"],["ns","*","****","ns"]][idx][j])
        txt(center,b+10,g,12)
    line(x+10,b+21,x+174,b+21)
    txt(x+92,b+30,"分组",11.5)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)



