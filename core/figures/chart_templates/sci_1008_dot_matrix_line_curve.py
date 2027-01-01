# -*- coding: utf-8 -*-
"""各面板数据按参考图估读，降维点云为固定种子的示意数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from matplotlib.path import Path as Outline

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
base = ["#000000","#2444ab","#c7c7c7","#ff1000"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    base = [pal[i % len(pal)] for i in range(len(base))]
k,b,grey,red = base
def gradient(colors):
    name=os.getenv("NMA_FIG_CMAP")
    return plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("scale",colors)
heat=gradient(["#093567","#509dcc","#d6e6ef","#f7f7f7","#f6ad86","#ce3b31","#63001c"])
bubble=gradient(["#5a0d51","#080708","#4e5221","#f8ee00"])
cloud=gradient(["#c8bfd6","#8557ba","#333c99"])
fig=plt.figure(figsize=(15,13.7))
a=fig.add_axes([0,0,1,1],xlim=(0,1800),ylim=(1644,0))
a.set_axis_off()
s=.6
def text(x,y,t,f=20,h="center",r=0,bold=False):
    a.text(x,y,str(t),ha=h,va="center",rotation=r,fontsize=f*s,weight="bold" if bold else "normal")
def line(x,y,u,v,w=2.5,c="black",style="-"):
    a.plot([x,u],[y,v],color=c,lw=w*s,ls=style,solid_capstyle="butt",dash_capstyle="round")
def dots(x,y,d,c=k,open_=False,w=2.4,z=4):
    a.scatter(x,y,s=(np.asarray(d)*s)**2,facecolors="white" if open_ else c,
              edgecolors=c if open_ else "none",lw=w*s if open_ else 0,zorder=z)
def rect(x,y,w,h,c,edge="none",lw=0):
    a.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw*s))
def bar(x,y,w,h,cm):
    for i in range(128):
        rect(x,y+h*i/128,w,h/128+.06,cm(1-i/127))
for char,(x,y) in zip("ABCDEFG",[(21,14),(849,14),(852,332),(21,710),(884,710),(20,1165),(890,1165)]):
    text(x,y,char,33)
# A
sizes=[[2,25,5,2,7,2,5,25],[24,7,6,17,3,24,4,2],[7,3,5,9,2,25,2,2],[19,8,10,15,2,25,2,2],[24,2,3,17,2,25,3,2],[23,8,3,17,2,25,3,2],[21,6,6,10,2,17,2,2],[25,8,2,25,2,25,2,2],[2,14,5,2,19,3,5,24],[5,14,5,2,2,19,2,14]]
levels=[[.2,.46,.33,.1,.34,.1,1,.39],[1,1,1,.75,.33,.69,.3,.3],[.19,.2,.26,.2,.33,.25,.27,.32],[.2,.23,.32,.35,.24,.31,.25,.3],[.45,.15,.15,.5,.15,.4,.33,.2],[.5,.23,.16,.58,.22,.42,.26,.2],[.18,.14,.24,.24,.33,.2,.28,.22],[.29,.23,.15,.71,.2,.9,.24,.2],[.21,.31,.21,.1,1,.1,.26,1],[.19,.37,.61,.08,.25,.05,.27,.24]]
line(263,40,263,493,2)
line(263,493,615,493,2)
for j,y in enumerate(np.linspace(67,467,10)):
    text(251,y,["局部区域一","外层区域","内部空间","初始状态区域一","初始状态区域二","初始状态区域三","特定工况下的复合区域","中心区域","界面区域","稳定状态区域"][j],20,"right")
    line(256,y,263,y,1.8)
    dots(np.linspace(289,589,8),np.full(8,y),sizes[j],bubble(levels[j]))
for i,x in enumerate(np.linspace(289,589,8)):
    line(x,493,x,500,1.8)
    text(x-9,526,f"指标{i+1}",13,r=45)
for y in [51,405]:rect(115,y,492,36,"none",red,1.5)
text(638,97,"平均信号强度",23,"left")
bar(639,121,26,132,bubble)
for i,v in enumerate([2,1,0,-1]):
    text(677,139+i*37,v,20,"left")
    for x in (639,660):line(x,139+i*37,x+5,139+i*37,.7,"#eeeeee")
text(638,290,"信号占比（%）",22,"left")
for i,v in enumerate([0,25,50,75,100]):
    dots(653,325+27*i,2+5.7*i)
    text(680,325+27*i,v,20,"left")
# B
values=np.array([
[3, .45,.25,.50,1,.5,1.2,-.5,-.7,-1.2,-1.1,-1,-1.2,-1.1,-1.2,-.5,-.9,-1.1,-1,-.7,-.4,-1.2],
[3,.2,.18,-.5,-.4,-1.45,.6,-1.45,-1.3,-.9,-.8,.2,-.8,1.2,1,.65,0,.1,-.3,-.3,-1.75,-1.35],
[1.7,.2,.4,.35,-.2,-.25,.4,-.8,-.8,-.9,-.9,-.9,-.8,-.85,-.3,-.9,-.9,-.9,-1,-.7,-.7,3],
[-1,-1.4,-1.3,-1.3,-1.1,-1.35,-1.15,-1.45,-1.3,-1.45,-1.45,-.65,.05,.45,1.1,1.4,1.8,.8,.75,1.2,2,0],
[-.1,-1.3,-1.15,-1.18,-1,-1.3,-.55,-1.5,-1.25,-1.5,-1.5,-1,-1.15,.15,.8,1.5,1.9,.5,.8,1.5,2.1,.35],
[-1.28,-1.35,-1.2,-1.45,-1.2,-1.3,-1.15,-1.4,-1.43,-1.4,-1.4,-.2,-.3,-.25,.6,.9,.7,1.15,1.65,1.8,1.45,1.15],
[-.4,-1.4,-1.38,-1.44,-1.39,-1.37,-1.33,-1.49,-1.4,-1.5,-1.5,.5,.5,1.45,1,.9,1.4,.75,.5,.25,1,1.55]])
a.pcolormesh(np.linspace(1056,1631,23),np.linspace(84.5,284,8),values,cmap=heat,vmin=-3,vmax=3)
def tree(coords,merges,vertical):
    nodes=list(coords)
    def branch(x,y,u,v):
        if vertical:line(x,y,u,v,.73,"#595959")
        else:line(y,x,v,u,.73,"#595959")
    for p,q,y in merges:
        x,t=nodes[p];u,v=nodes[q]
        branch(x,t,x,y);branch(u,v,u,y);branch(x,y,u,y)
        nodes.append(((x+u)/2,y))
tree([(1069.5+26.13*i,84.5) for i in range(22)],[(3,4,80),(2,22,79),(1,23,83),(5,6,74),(9,10,81),(8,26,78),(7,27,76),(25,28,73),(24,29,71),(12,13,78),(11,31,69),(30,32,63),(14,15,77),(16,34,74),(18,19,78),(17,36,76),(35,37,71),(38,20,66),(33,39,53),(40,21,43),(0,41,37)],True)
tree([(99+i*28.5,1056) for i in range(7)],[(0,1,975),(7,2,944),(3,4,1033),(9,5,1010),(10,6,997),(8,11,920)],False)
for i in range(7):
    y=99+i*28.5
    line(1631,y,1636,y,1);text(1643,y,f"指标{i+1}",13,"left")
text(1697,184,"指标名称",13,r=90)
bar(917,30,15,52,heat)
for i,v in enumerate([2.5,0,-2.5]):
    text(941,34+i*22,v,11,"left");line(933,34+i*22,937,34+i*22,1)
text(978,56,"标准分",11,r=90)
for x in np.arange(1071,1621,26.1):line(x,284,x,288,1)
for x,t in [(1072,"甲组"),(1359,"乙组")]:
    line(x,299,x+260,299,1.4)
    for xx in (x,x+260):line(xx,295,xx,299,1.3)
    text(x+130,311,t,12)
# C
rng=np.random.default_rng(8533)
outline=Outline([(903,522),(911,505),(949,492),(993,495),(1017,515),(1056,522),(1084,508),(1124,478),(1163,469),(1199,480),(1232,520),(1219,549),(1197,563),(1146,575),(1100,571),(1050,550),(1016,528),(989,545),(926,544)])
xy=rng.uniform([902,468],[1233,576],(37000,2))
xy=xy[outline.contains_points(xy)]
pieces=[xy+rng.normal(0,2.65,xy.shape)]
for pos,spread,n in [((1093,428),(17,10),1550),((1060,483),(12,10),670),((1070,458),(5,10),200),((912,577),(2,3),70),((1033,577),(5,2),65)]:
    pieces.append(rng.normal(pos,spread,(n,2)))
for x,y,u,v,n in [(1011,543,1033,577,180),(1080,423,1133,403,170),(912,581,939,580,40),(1112,421,1151,477,55),(1016,507,1059,481,70)]:
    pieces.append(np.linspace([x,y],[u,v],n)+rng.normal(0,2,(n,2)))
X,Y=np.vstack(pieces).T
for i,offset in enumerate([0,492.5]):
    dy=-2*i
    text(1064+offset,363+dy,["指标4","指标1"][i],15,bold=True)
    line(871+offset,377+dy,871+offset,604+dy,1.2)
    line(871+offset,604+dy,1257+offset,604+dy,1.2)
    for v in [-10,-5,0,5]:
        x=1095+offset+v*20.7
        line(x,604+dy,x,608+dy,1)
        text(x,615+dy,v,11)
    for v in [-5,0,5]:
        y=515+dy-v*15.9
        text(865+offset,y,v,11,"right");line(867+offset,y,871+offset,y,1)
    text(1064+offset,629+dy,"降维轴 1",13)
    text(844+offset,492+dy,"降维轴 2",13,r=90)
    dots(X+offset,Y+dy,1.5,grey)
    p=np.where(X<1025,.33,.0002)*np.where(Y<445,.7,1) if i else .06*np.exp(-((X-1008)/28)**2)
    if i:p+=.38*((X<1080)&(Y<440))
    mask=rng.random(len(X))<p
    dots(X[mask]+offset,Y[mask]+dy,1.6,cloud(rng.beta(1.2,2,mask.sum())),z=5)
    x=1270+502*i
    bar(x,455+dy,14,71,cloud)
    for j,v in enumerate([[3.5,3,2.5,2,1.5],[5,4,3,2]][i]):text(x+20,459+dy+i*8+j*14,v,11,"left")
text(250,652,"初始系统样本",22,"right")
line(268,653,316,653,1.7)
text(461,619,"7 天",22);text(461,652,"条件甲＋条件乙＋信号一",21)
line(600,653,644,653,1.7)
text(688,619,"30 分钟",22);text(701,652,"信号二",22)
# D-G
def axis(x,end,top,bot,low,high,step,label,zero=False,dotted=False,f=18):
    def y(v):return bot-(np.asarray(v)-low)*(bot-top)/(high-low)
    line(x,top,x,bot,2.8)
    line(x,y(0) if zero else bot,end,y(0) if zero else bot,2.7)
    if dotted:line(x,y(0),end,y(0),2.5,k,(0,(.14,2)))
    for v in np.arange(low,high+step*.2,step):
        t=f"{v:.2f}" if high==.04 else f"{v:.1f}" if step==.5 else str(round(v))
        line(x-10,y(v),x,y(v),2.5)
        text(x-14,y(v),t,f,"right",bold=True)
    text(x-(83 if x==101 else 91 if x==629 else 62),(bot+top)/2,label,f,r=90,bold=True)
    return y
def bracket(x,u,y,last,t):
    line(x,last,x,y);line(x-1,y,u+1,y);line(u,y,u,last if last<y+25 else y+15)
    text((x+u)/2,y-12,t,27 if t!="不显著" else 16,bold=True)
def groups(xs,values,means,labels,y,bottom,style="plain",errors=None):
    for j,(x,vals,m,lab) in enumerate(zip(xs,values,means,labels)):
        color=b if (style=="four" and j>=2) or (style=="three" and j==2) else k
        hollow=(style=="four" and j%2) or (style=="three" and j>0)
        n=len(vals)
        order=np.argsort(np.argsort(vals))
        jitter=np.array([0,-1,1,0,-2,2,0,-1,1,0,-2,2,0,0][:n])[order]
        dots(x+jitter*(7 if style=="plain" else 7.3),y(vals),7 if style=="plain" else 9.7 if style=="four" else 7.8,color,hollow)
        w=22 if len(xs)==2 else 19 if style=="four" else 17 if style=="three" else 15
        line(x-w,y(m),x+w,y(m),2.6)
        if errors is not None:
            err=errors[j]
            line(x,y(m)-err,x,y(m)+err,1.5)
            for u in [-err,err]:line(x-10,y(m)+u,x+10,y(m)+u,1.5)
        line(x,bottom,x,bottom+10)
        text(x-8,bottom+39+max(0,len(lab)-3)*7,lab,15 if style=="plain" else 16,r=45 if style=="plain" else 70,bold=True)
for x,t in [(175,"指标一读数"),(445,"信号一释放量"),(702,"信号二释放量")]:text(x,723,t,20)
y=axis(101,260,811,1037,0,.04,.01,"指标一读数\n（相对基准值）",f=17)
groups([146,214],[[.0196,.0312,.0318,.0362,.0368,.0374],[.001,.0012,.0014,.0016,.0018,.0025]],[.034,.0014],["条件甲","甲＋乙"],y,1037)
bracket(146,214,799,814,"****");line(214,813,214,1010)
y=axis(368,518,819,1045,-50,100,50,"信号一释放量\n（基准归一化）",dotted=True,f=17)
groups([398,443,489],[[0]*10,[22,47,50,61,64,65,83,87,89],[-44,-43,-29,-25,-4,20,38,46,51]],[0,63,1],["未处理","条件甲","甲＋乙"],y,1045)
bracket(398,443,809,957,"**");bracket(443,489,763,778,"***");line(489,777,489,880)
y=axis(629,790,817,1048,0,100000,20000,"信号二（单位/毫升）",f=17)
groups([667,713,759],[[0,0,10200,13500],[33600,37000,42300,43000,48500,56500],[48500,52000,55000,83000,85000,89000]],[5800,44000,69000],["未处理","条件甲","甲＋乙"],y,1048)
bracket(667,708,814,1004,"**");line(708,829,708,905)
bracket(718,759,814,829,"**");line(718,829,718,905)
four=["基准组","处理组","基准组＋调节","处理组＋调节"]
three=["无输入","输入＋对照","输入＋调节"]
def trajectories(xs,y,series,err,legend,active=False,tail=False):
    for j,(vals,e,lab) in enumerate(zip(series,err,four if active else three)):
        c=b if j>=2 else k
        hollow=(j%2 if active else j>0)
        yy=y(vals)
        for x,u,v in zip(xs[1:],yy[1:],e):
            line(x,u-v,x,u+v,1.35,c)
            for t in (u-v,u+v):line(x-6,t,x+6,t,1.3,c)
        a.plot(xs,yy,color=c,lw=(2.4 if active else 1.4)*s,ls="--" if tail and j==0 else "-")
        dots(xs[1:],yy[1:],10.5 if hollow else 12,c,hollow)
        x,u=legend;u+=j*36
        line(x,u,x+29,u,2 if active else 1.5,c,"--" if tail and j==0 else "-")
        dots(x+14,u,10 if hollow else 11,c,hollow)
        text(x+43,u,lab,20,"left")
    dots(xs[0],yy[0],13,k,z=6)
def timeaxis(xs,u,minor=False):
    for j,x in enumerate(xs):
        if j==0 and xs[0]==88:continue
        if j%2==0 or len(xs)==7 and xs[0]==992:
            line(x,u,x,u+11)
            text(x,u+26,j*10,19,bold=True)
    if minor:
        for x in np.linspace(xs[0],xs[-1],31):line(x,u,x,u+6)
    if xs[0]!=992: text(xs[3]-23 if xs[0]==88 else xs[3],u+58,"时间（分钟）",19,bold=True)
label="温度变化（°C）"
text(1159,727,"主动局部响应",22)
y=axis(965,1350,757,1014,-1.5,1,.5,label,True,f=19)
xs=np.linspace(992,1323,7)
timeaxis(xs,860)
trajectories(xs,y,[[0,.08,.26,.22,.24,.28,.25],[0,-.54,-.77,-.89,-.97,-.78,-.73],[0,.34,.54,.52,.55,.57,.54],[0,-.22,-.34,-.31,-.22,-.2,-.11]],[[23,18,13,16,20,19],[19,28,34,38,39,36],[21,22,20,18,15,17],[23,31,26,26,30,22]],(983,999),True)
for x in [1619,1704]:line(x,669,x,760,1.5)
for j,(name,p,sig) in enumerate([("交互作用","0.7194","不显著"),("调节条件","0.1007","不显著"),("处理条件","0.0022","**")]):
    text(1508,686+29*j,name,19,"left");text(1661,686+29*j,p,20);text(1734,686+29*j,sig,16)
y=axis(1496,1753,755,1012,-4,2,2,label,dotted=True,f=19)
groups([1535,1595,1654,1713],[[-1.1,-.8,-.4,-.4,-.2,.4,.6,.6,1.1,1.2],[-3.5,-2.4,-1.8,-1.8,-1.1,-.8,-.7,.3,.5,.7],[-.6,-.6,-.2,-.1,.7,.9,1.1,1.2,1.3,1.5],[-1.6,-1.2,-1.1,-.8,-.8,-.7,-.5,.3,1.1,1.2]],[.1,-1.05,.52,-.4],four,y,1012,"four",[10,18,11,13])
text(271,1180,"被动局部响应",22)
y=axis(88,480,1239,1496,-2,1,.5,label,True,f=19)
xs=np.linspace(88,474,7);timeaxis(xs,1325)
trajectories(xs,y,[[0,.25,.2,.13,.08,-.04,-.1],[0,-1.49,-1.25,-.75,-.48,-.3,-.38],[0,-1.14,-.43,.13,.15,.25,.2]],[[6,10,6,9,10,8],[23,36,31,20,12,13],[13,14,6,10,19,17]],(113,1502))
y=axis(631,803,1252,1509,-4,0,1,label,dotted=True,f=19)
groups([666,717,768],[[-.4,-.2,0,0],[-2.5,-2.2,-2.1,-1.3,-.9,-.6],[-1.7,-1.3,-1.3,-1,-.9,-.6]],[-.15,-1.6,-1.14],three,y,1509,"three")
bracket(666,712,1222,1238,"**");line(712,1238,712,1277)
bracket(722,768,1222,1277,"不显著");line(768,1237,768,1277)
text(1174,1175,"被动整体响应",22)
y=axis(965,1351,1245,1502,-6,0,2,label,dotted=True,f=19)
xs=np.linspace(965,1351,7);timeaxis(xs,1502,True)
trajectories(xs,y,[[0,-2.55,-1.7,-.98,-.59,-.34,-.46],[0,-4.21,-5.07,-4.31,-3.14,-2.58,-2.38],[0,-2.98,-1.94,-.87,-.56,-.38,-.45]],[[12,13,8,6,6,5],[11,15,24,33,36,37],[10,13,9,14,16,17]],(964,1560),tail=True)
y=axis(1499,1670,1246,1503,-8,0,2,label,dotted=True,f=19)
groups([1533,1584,1636],[[-3.1,-3,-2.9,-2.1,-1.7],[-7.5,-5.6,-4.9,-4.9,-4.7,-4.3,-4.2],[-3.5,-3.5,-3.4,-3.2,-3.1,-2.8,-2.7,-1.5]],[-2.55,-5.15,-2.95],three,y,1503,"three")
bracket(1533,1584,1264,1287,"***");line(1584,1287,1584,1367)
bracket(1584,1636,1213,1229,"***");line(1636,1229,1636,1281)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.025,facecolor="#FFFFFF")
plt.close(fig)


