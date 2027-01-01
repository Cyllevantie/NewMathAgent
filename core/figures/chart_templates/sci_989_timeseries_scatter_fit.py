# -*- coding: utf-8 -*-
"""多组观测时序与分组比较。点位及统计量按参考图估读，仅用于示意。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],
    "axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix","font.family":"sans-serif"})
W,H=857,951
fig=plt.figure(figsize=(W/72,H/72),dpi=100)
rng=np.random.default_rng(8514)
ink,red,blue="#080808","#ff1808","#1010ff"
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    ink,red,blue=[pal[i%len(pal)] for i in range(3)]
cm=os.getenv("NMA_FIG_CMAP","").strip()
gray=plt.get_cmap(cm)(.62) if cm else "#d0cfd0"
if cm and ink=="#080808":
    ink,red,blue=[plt.get_cmap(cm)(v) for v in (.08,.78,.42)]

def label(x,y,s,size=14,align="center",rot=0,b=False):
    s=s.replace("⁺","$^{+}$").replace("⁻","$^{-}$")
    fig.text(x/W,1-y/H,s,fontsize=size,ha=align,va="center",rotation=rot,
             fontweight="bold" if b else "normal",family="Arial" if s.isascii() else "sans-serif")
def rule(x,r,y,lw=1):
    fig.add_artist(plt.Line2D([x/W,r/W],[1-y/H]*2,color="black",lw=lw))
def title(x,r,y,s):
    label((x+r)/2,y,s,14.6)
    rule(x,r,y+10)
def axes(x,r,y,t,maxx,maxy,step,dy,desc,off=42,log=False,months=False):
    a=fig.add_axes([x/W,1-y/H,(r-x)/W,(y-t)/H])
    a.spines[["top","right"]].set_visible(False)
    for sp in a.spines.values(): sp.set_linewidth(.78)
    a.tick_params(direction="out",length=4,pad=2,width=.75,labelsize=12)
    if log:
        a.set_yscale("log")
        a.set_ylim(1,maxy)
        a.set_yticks(10.**np.arange(7))
        a.minorticks_off()
    else:
        a.set_ylim(0,maxy)
        a.set_yticks(np.arange(0,maxy+.0001,dy))
    a.set_xlim(0,maxx)
    if step:
        a.set_xticks(np.arange(0,maxx+.001,step))
        label((x+r)/2,y+30,"时间（月）" if months else "时间（年）",13)
    else: a.set_xticks([])
    if desc: label(x-off,(t+y)/2,desc,13.4,rot=90)
    return a
def dots(a,x,y,c=None,m="o",s=12,outline=False):
    a.scatter(x,y,s=s*1.80,marker=m,facecolors="white" if outline else c or ink,
              edgecolors=None if m=="x" else c or ink,linewidths=1 if outline or m=="x" else 0,
              zorder=4,clip_on=False)
def key(x,y,w,kind):
    rows=[[("o",red,"01"),("o",red,"02"),("x",ink,"09"),("d",ink,"10")],
          [("s",red,"04–06、08"),("^",red,"03、07")],
          [("o",ink,"对照（49）"),("s",red,"04–06、08、10"),("^",red,"03、07")],
          [("o",ink,"对照"),("o",red,"04–06、08–09"),("o",blue,"11组")]][kind]
    h=13*len(rows)+4
    fig.add_artist(Rectangle((x/W,1-(y+h)/H),w/W,h/H,fill=False,lw=1))
    for i,(m,c,s) in enumerate(rows):
        v=y+8+i*13
        fig.add_artist(plt.Line2D([(x+7)/W],[1-v/H],marker=m,ms=5.7,color=c,
                                 markerfacecolor="white" if kind==0 and i==1 else c,markeredgewidth=1.4 if m=="x" else .7))
        label(x+13,v,s,10.2,"left")
count="单元数 / 微升"
ratio="占单元总数比例（%）"
for letter,(x,y) in zip("ABDEFGHIJKLMN",[(16,16),(227,16),(450,16),(224,196),(460,196),(15,389),(259,389),(410,389),(15,578),(483,578),(16,782),(301,782),(586,782)]):
    label(x,y,letter,28 if letter not in "GHK" else 32)
label(16,196,"C",28)
def band(a,x,lo,hi):
    a.fill_between(x,lo,hi,color=gray,edgecolor="#454545",lw=.65)
def cases(a,values):
    for (xx,yy),m,c in zip(values,["o","o","x","d"],[red,red,ink,ink]):
        dots(a,xx,yy,c,m,9,m=="o" and xx is values[1][0])
def series(a,xx,yy,tri):
    dots(a,xx,yy,red,"s",13)
    dots(a,*tri,red,"^",13)

a=axes(66,225,151,47,90,10000,10,2000,count,49,months=True)
label(138,40,"指标 03⁺ 总量",14)
band(a,[0,4,5,9,15,24,54,90],[400,770,650,600,790,520,600,580],[6900,6400,6900,6600,7900,4300,4050,3700])
cases(a,[([1,3,5,8,10,15,18,22,26,31,38,41,45,49,53,57,66,69,72,88],[280,510,410,490,820,360,310,420,280,460,490,530,620,600,740,670,330,420,520,440]),
         ([2,6,13,17,25,32,48,55],[540,420,1190,980,460,640,520,630]),
         ([2,4,7,8,12,18,20,24,31,33],[380,710,1910,1150,1080,910,1310,720,820,480]),
         ([1,3,5,7,11,16,21,22,26,29],[2080,1560,420,2400,1910,1240,760,1190,2320,360])])
key(185,49,35,0)
a=axes(288,440,145,40,70,10000,10,2000,count,49)
label(362,34,"指标 03⁺ 总量",14)
band(a,[0,1.5,3,8,13,20,70],[800,720,700,810,800,720,690],[8100,8800,4300,3900,3200,2950,2950])
series(a,[6,13,22,57],[1200,1660,1650,1170],([31,66],[130,70]))
key(376,44,65,1)
cx=np.array([.5,1,1.4,2,2.5,3,3.5,4.6,5.1,5.6,6,6.4,7,7.5,8,8.1,8.2,8.6,8.9,9.5,10.1,11,11.5,12,13,13.4,21,24.5,25.2,25.7,26,26.6,27.3,27.6,28,28.6,31,32,34,34.6,42,43,47,48,51,54,55,56,58,69])
def cloud(a,yy,xx=cx):
    dots(a,xx,yy,s=13)
title(560,802,18,"信号 αβ⁺ 单元")
title(554,808,203,"信号 γδ⁺ 单元")
for x in (577,586): label(x,37 if x==577 else 222,"初始态")
for x in (772,774): label(x,37 if x==772 else 222,"记忆态")
a=axes(502,655,146,39,70,4000,10,1000,count,44)
cloud(a,[900,1450,2400,3050,3240,600,200,1090,970,1860,870,520,720,890,1210,680,700,830,1080,910,1410,960,1200,1430,920,810,210,30,1200,470,320,840,770,290,320,910,490,210,870,450,580,640,440,510,600,320,740,200,360,320])
series(a,[2,9,13,22,64],[600,290,110,50,80],([29,66],[40,0]))
key(562,47,91,2)
a=axes(694,844,146,39,70,1500,10,500,"")
cloud(a,[820,480,850,720,1230,300,430,370,620,280,460,660,330,460,570,540,410,220,680,600,1250,450,290,310,420,690,180,80,540,210,470,270,420,130,180,520,550,360,130,130,300,350,320,340,390,240,130,380,210,180])
series(a,[3,13,22,66],[700,650,1350,960],([31,67],[140,40]))
a=axes(58,184,332,212,80,1e6,20,1,"指标 K",35,log=True)
xx=np.r_[rng.uniform(.1,79,105),rng.uniform(.1,14,35)]
yy=10**(4.75-.073*np.minimum(xx,11)-.031*np.maximum(xx-11,0)+rng.normal(0,.43,len(xx)))
dots(a,xx,yy,s=7.6)
dots(a,[4,7,36,45,58,66,70,73],[500000,160000,42,1250,4,3,2,2],s=8)
dots(a,[2,7,13,22,64],[1700,82,330,105,104],red,s=12)
dots(a,[5,5,37],[310,1600,940],blue,s=14)
key(106,209,83,3)
a=axes(279,440,333,226,90,1500,10,500,count,41,months=True)
band(a,[0,12,20,45,90],[0]*5,[200,235,220,220,210])
cases(a,[([1,2,4,5,6,7,8,10,11,15,18,21,24,29,31,36,40,44,50,55,66,69,72,88],[80,125,130,250,300,280,450,170,340,160,280,240,240,320,315,340,390,320,330,350,210,310,285,310]),
         ([3,5,9,13,17,20,25,32,35,48,52],[60,120,270,190,240,240,300,260,300,265,250]),
         ([2,4,7,10,18,25,31,33],[500,550,270,230,210,310,325,350]),
         ([0,2,4,5,7,11,19,22,26,29],[450,500,810,570,1200,750,740,1120,335,200])])
key(405,213,34,0)
a=axes(511,665,332,226,70,400,10,100,count,40)
cloud(a,[10,30,45,15,50,10,20,30,10,15,5,20,28,8,0,15,10,16,18,22,13,17,10,5,20,12,4,0,8,3,9,12,4,3,2,5,1,2,4,3,3,1,4,0,2,4,7,2,0,0])
series(a,[2,7,13,22,64],[350,94,190,30,3],([31,66],[0,0]))
a=axes(690,841,332,226,70,800,10,200,"")
cloud(a,[180,80,65,160,110,70,100,60,265,114,75,170,65,90,86,88,70,92,105,90,80,72,130,160,85,71,0,30,80,40,45,56,9,32,2,20,40,32,0,17,20,70,3,8,20,50,5,0,20,2])
series(a,[2,7,13,22,65],[645,350,610,255,95],([31,66],[5,0]))
key(753,235,91,2)

def pair(x,r,y,t,top,step,stats,vals,heading="",yl="",off=38,group="异常",stars="",vertical=False):
    a=axes(x,r,y,t,2,top,0,step,yl,off)
    if heading: label((x+r)/2,t-1,heading,14)
    a.set_xticks([.5,1.5],["对照",group],rotation=90 if vertical else 0)
    a.tick_params(axis="x",pad=1,length=3)
    for j,(five,data) in enumerate(zip(stats,vals)):
        center=j+.5
        color=ink if not j else blue if group=="11" else red
        low,q1,med,q3,high=five
        a.plot([center]*2,[low,high],color=color,lw=.8)
        for h in [low,high]:
            a.plot([center-.16,center+.16],[h,h],color=color,lw=.8)
        if q3>q1:
            a.add_patch(Rectangle((center-.27,q1),.54,q3-q1,facecolor="white",ec=color,lw=.85,zorder=2.5))
            if j: a.add_patch(Rectangle((center-.27,q1),.54,q3-q1,facecolor=color,alpha=.32,zorder=2.6))
        a.plot([center-.27,center+.27],[med]*2,color=color,lw=.85,zorder=3)
        dx=rng.uniform(-.22,.22,len(data))
        if j and len(data)==2: dx=[0,0] if abs(data[0]-data[1])>.06*top else [-.19,.19]
        dots(a,center+np.array(dx),data,color,s=7 if t<810 else 15)
    if stars:
        pos=t+((.29 if x==77 else .42) if t<500 else .08)*(y-t) if t<800 else t
        rule(x+.2*(r-x),x+.8*(r-x),pos)
        label((x+r)/2,pos-2,stars,12,b=True)
    return a

title(81,232,405,"信号 γδ⁺ 占比")
pair(77,147,533,427,100,20,[(0,0,.3,.7,2),(3,21,32,46,62)],[[.1,.5,.1,.3,.5,.8,.5,.9,.5,1.5,.4,.3,.2,.3],[3,26,28,39,43,62]],"初始态","占子集比例（%）",35,stars="****",vertical=True)
pair(173,243,533,427,100,20,[(0,2,6,12,27),(9,11,29,47,48)],[[1,3,6,12,5,8,10,11,3,20,26,2,5,6,5,1,3,4,2,9,8,14,21,13,18],[9,12,15,43,46,48]],"记忆态",stars="**",vertical=True)
for i in range(2): label(347+i*39,419,"分型"+str(i+1),13)
a=axes(330,399,533,427,2,100,0,20,"")
label(283,478,"占活跃子集的\n比例（%）",13,rot=90)
a.axvline(1,color="gray",lw=.6,ls=":")
for i,(c,v) in enumerate([(ink,[46,53,57,58,60,63,67,74]),(red,[68,74,84]),(ink,[0,2,4,7,10,11,12]),(red,[0,1,9])]):
    mid=.3+i*.47
    a.plot([mid,mid],[min(v),max(v)],color=c,lw=.75)
    for f in [min(v),np.median(v),max(v)]: a.plot([mid-.11,mid+.11],[f,f],color=c,lw=.8)
    if i%2==0: a.add_patch(Rectangle((mid-.18,v[1]),.36,v[-2]-v[1],ec=c,fc="#dedede",lw=.7))
    dots(a,mid+rng.uniform(-.09,.09,len(v)),v,c,"d",10)
a.set_xticks([.3,.77,1.24,1.71],["对","异","对","异"],rotation=90)
a.tick_params(axis="x",labelsize=11,pad=1)
for i,(x,r,top,dy) in enumerate([(463,622,6000,2000),(687,846,2500,500)]):
    a=axes(x,r,524,418,90,top,10,dy,count,43,months=True)
    label((x+r)/2,402,"指标 04⁺08⁻" if not i else "指标 04⁻08⁺")
    if not i: band(a,[0,4,5,9,15,24,60,90],[460,680,600,650,560,530,570,550],[5300,4940,5100,4600,5500,2400,1970,2050])
    else: band(a,[0,3,5,9,15,24,60,90],[360,430,570,400,390,300,300,300],[1650,1580,2200,2100,2290,1590,1800,1490])
    cases(a,[([1,3,5,8,10,16,19,23,26,31,37,41,45,49,53,57,66,69,72,88],np.array([150,360,210,270,500,260,190,230,200,310,240,320,270,310,420,380,190,210,300,190])/(1+i*1.5)),
             ([2,6,13,17,25,32,48,55],np.array([270,210,750,490,260,330,360,410])/(1+i*1.5)),
             ([2,4,7,8,12,18,20,24,31,33],np.array([220,380,1120,550,620,500,620,410,470,310])/(1+i*1.8)),
             ([0,1,3,5,7,11,16,21,22,26,29],[195,180,350,240,320,210,120,260,500,280,130] if i else [1800,1590,980,1340,430,1220,740,620,880,460,560])])
key(806,409,34,0)
title(143,385,593,"初始态 αβ 单元")
for i,(x,r,top,dy) in enumerate([(91,242,2500,500),(280,432,1000,200)]):
    a=axes(x,r,724,618,70,top,10,dy,count,47)
    label((x+r)/2,616,"指标 04⁺08⁻" if not i else "指标 04⁻08⁺",13.6)
    cloud(a,np.array([960,700,2100,610,1700,2370,430,230,240,460,1420,750,220,610,530,675,650,490,940,600,450,550,700,560,510,460,170,0,760,400,250,530,580,180,250,610,390,310,600,440,450,540,280,340,470,240,460,140,260,50]) if not i else np.array([400,180,860,430,220,620,20,125,250,430,730,320,135,210,355,295,245,215,600,345,360,700,260,330,280,255,90,0,420,130,90,320,240,85,120,215,170,200,150,225,135,90,115,135,110,40,240,0,55,0]))
    series(a,[2,7,13,22,65],[410,180,200,0,145] if not i else [110,70,60,0,0],([31,66],[0,0]))
key(346,628,91,2)
title(555,797,582,"指标 04⁻08⁻ 的占比")
for i,x in enumerate([601,744]):
    label(x,601,"初始态 αβ" if not i else "记忆态 αβ")
    label(x,619,"单元")
pair(558,644,743,630,10,2,[(0,.42,.68,1,1.5),(2.5,2.7,4.2,7.6,8.9)],[[.2,.35,.4,.4,.45,.6,.65,.66,.7,.74,.8,.9,1,1.1,1.4,1.5],[2.5,2.6,4.1,4.2,7.2,8.9]],yl="单元占比（%）",off=34,stars="****")
pair(701,786,743,630,10,2,[(.5,1,1.6,2.3,6.7),(.65,.7,1,3.6,4.5)],[[.6,.7,.75,.8,.9,1,1.1,1.2,1.25,1.4,1.7,1.8,2,2.15,2.2,2.5,2.8,3.4,3.9,4.5,6.7],[.65,.7,1,1.1,3.4,4.5]],yl="单元占比（%）",off=34)
title(97,273,786,"信号 γδ⁺ 占比")
title(370,545,786,"信号 γδ⁺ 单元")
title(652,840,781,"指标 04⁻08⁻ 的占比")
for x,s in [(127,"初始态"),(237,"记忆态"),(400,"初始态"),(509,"记忆态")]: label(x,804,s)
for i,x in enumerate([686,800]):
    label(x,799,"记忆态 αβ" if i else "初始态 αβ",13.7)
    label(x,817,"单元")
for j,(x,r,top,step,five,v,other,yl) in enumerate([
    (86,177,2.5,.5,(.15,.2,.3,.62,1.1),[.18,.2,.24,.23,.25,.28,.3,.35,.38,.4,.5,.52,.58,.8,.84,1.1],[2.12,2.34],ratio),
    (195,277,50,10,(4,10,16,21,47),[4,7,9,10,11,12,13,14,15,17,18,18,19,20,21,25,25,47],[34,34.5],""),
    (362,439,40,10,(1,2,5,8,22),[1,2,2,2,3,4,5,5,6,7,8,8,9,22],[27,33],count),
    (474,553,800,200,(115,130,170,230,720),[115,120,132,140,157,165,175,180,185,200,240,280,720],[305,550],""),
    (644,731,2.5,.5,(.12,.18,.35,.5,.98),[.12,.13,.18,.2,.23,.25,.3,.34,.36,.4,.46,.5,.52,.74,.98],[.38,.69],"单元占比（%）"),
    (757,839,8,2,(.85,1.4,3.3,4.6,7.5),[.85,.88,1.2,1.3,1.3,1.4,1.5,3,3.2,3.3,3.4,3.7,3.8,4.1,4.2,4.8,5,6,7.5],[3.8,4.3],"")]):
    mid=np.mean(other)
    pair(x,r,927,821,top,step,[five,(min(other),mid,mid,mid,max(other))],[v,other],yl=yl,off=40,group="11",stars="*" if j in [0,2] else "")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.03,facecolor="#FFFFFF")
plt.close(fig)



