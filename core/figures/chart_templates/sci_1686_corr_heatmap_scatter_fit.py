# -*- coding: utf-8 -*-
"""复合数据图。分布、散点和信号按图形估读模拟，统计标注沿用参考值。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, PathPatch
from matplotlib.path import Path as Curve
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix","axes.linewidth":0.6})
W,H=1832,2316
fig=plt.figure(figsize=(W/144,H/144))
rng=np.random.default_rng(8593)
ink="#231f20"
colors=["#ff7065","#00bfc4","#65c7ee","#ff8367","#0576a3","#de6060","#9bcfee","#ffb77c"]
name=os.getenv("NMA_FIG_CMAP")
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=get_palette("auto")
    colors=[pal[i%len(pal)] for i in range(8)]
elif name:
    colors=plt.get_cmap(name)([.85,.2,.3,.9,.05,.78,.15,.95])
red,cyan,blue,orange,deep,rose,sky,peach=colors
cm=plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("signed",
    ["#4154a7","#7761ab","#b19ad0","#e4e3e3","#ffac95","#ff6749","#ed171a"] if isinstance(colors[0],str) and red=="#ff7065" else [cyan,"#eeeeee",red])
def txt(x,y,s,size=21,ha="center",rot=0,c=ink,bold=False):
    fig.text(x/W,1-y/H,s,fontsize=size/2,ha=ha,va="center",rotation=rot,color=c,weight="heavy" if bold else "normal",fontfamily="DejaVu Sans" if bold else None)
def line(x,y,X,Y,c=ink,lw=1.2,ls="-"):
    fig.add_artist(plt.Line2D([x/W,X/W],[1-y/H,1-Y/H],transform=fig.transFigure,color=c,lw=lw/2,ls=ls,solid_capstyle="butt"))
def axis(x,y,w,h,xlim,ylim,xt,yt,box=True,tilt=False):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H],xlim=xlim,ylim=ylim)
    a.set_xticks([]); a.set_yticks([])
    for k,sp in a.spines.items():
        sp.set_color(ink); sp.set_visible(box or k in ("bottom","left"))
    for v,s in xt:
        X=x+w*(v-xlim[0])/(xlim[1]-xlim[0])
        line(X,y+h,X,y+h+8)
        txt(X-13 if tilt and v else X,y+h+(46 if tilt and v else 28),s,20.5,rot=45 if tilt else 0)
    for v,s in yt:
        Y=y+h-h*(v-ylim[0])/(ylim[1]-ylim[0])
        line(x-8,Y,x,Y);txt(x-17,Y,s,20.5,"right")
    return a
def ticks(vals,d=0,zero=False):
    return [(v,"0" if zero and v==0 else f"{v:.{d}f}".replace("-","−")) for v in vals]
for x,y,s in [(9,13,"a"),(684,13,"b"),(1368,13,"c"),(9,341,"d"),(9,1100,"e"),(9,1900,"f"),(683,1900,"g"),(1356,1899,"h")]:
    txt(x,y,s,31,"left",bold=True)
# 经验分布以反分位点重建
p=[0,.01,.03,.06,.10,.15,.20,.27,.36,.46,.56,.68,.77,.85,.92,.96,.98,.995,1]
q=np.array([-.98,-.60,-.43,-.31,-.21,-.15,-.10,-.06,-.005,.05,.095,.17,.24,.31,.41,.50,.59,.77,1])
for i,x in enumerate([111,374,779,1059,1467]):
    last=i==4
    lim=(-7.5,3.2) if last else (-1.1,1.1)
    width=[229,229,227,228,247][i]
    a=axis(x,59,width,168,lim,(0,1) if last else (-.05,1.05),ticks([-7.5,-5,-2.5,0,2.5] if last else [-1,-.5,0,.5,1],1,True),ticks([0,.25,.5,.75,1],2,True),False)
    a.axvline(0,color=ink,lw=.48,ls=(0,(3,2)))
    if i in [0,2,4]: txt(x-88,143,"累计比例",21,rot=90)
    if not last: txt(x+width/2,27,["常规组","特殊组"][i%2])
    for j,c in enumerate([blue,orange] if last else [red,cyan]):
        knots=q.copy()+j*.02
        if i==1:knots+=.02
        if i==2:knots=q*.81+.03*j
        if i==3:
            knots=np.array([-.95,-.37,-.28,-.18,-.12,-.08,-.045,.0,.035,.075,.12,.20,.26,.31,.39,.46,.55,.68,1]) if not j else np.array([-.96,-.88,-.82,-.71,-.53,-.45,-.36,-.25,-.12,-.02,.08,.22,.38,.55,.7,.82,.91,.96,1])
        if last:knots=np.array([-7.5,-6.9,-6.4,-6,-5.6,-5.15,-4.8,-4.4,-4,-3.55,-3.1,-2.6,-2,-1.35,-.55,.45,1,1.9,2.7])-(1-j)*np.linspace(.5,0,len(p))
        u=np.linspace(0,1,550)
        xx=np.sort(np.interp(u,p,knots)+rng.normal(0,.07 if last else .012,len(u)))
        a.step(np.r_[lim[0],xx,lim[1]],np.r_[0,u*.95+.01 if last else u, .96 if last else 1],color=c,lw=.69)
        Y=65+j*(28 if i>=3 else 20)
        line(x+7,Y,x+27,Y,c,4 if not last else 3)
        txt(x+36,Y,["对照","处理"][j] if last else ["状态甲","状态乙"][j] if i==3 else ["甲类","乙类"][j],19,"left")
    X=x+[87,87,95,95,114][i]
    line(X,58,X,81);line(X-4,58,X,58);line(X-4,81,X,81)
    txt(X+7,72,["不显著","不显著","*","****","*"][i],16,"left")
for x in [358,1026]:txt(x,291,"$\\log_2$［变化倍数］（处理组与对照组）",19)
txt(1590,291,"$\\log_2$［状态乙 / 状态甲］",19)
# 每个子图以自身数值坐标定义，虚线为等值线
rects=[[(186,364,275,265),(618,364,272,265),(1039,363,279,265),(1451,364,284,265)],
       [(191,740,278,265),(623,736,280,268),(1044,740,279,265),(1465,740,277,265)],
       [(181,1137,295,262),(616,1137,294,262),(1030,1137,298,262),(1455,1137,297,262)],
       [(172,1524,294,262),(614,1524,284,262),(1041,1524,292,262),(1464,1524,297,262)]]
bounds=[
[(0,.191),((-.01,.287),(-.05,.98)),((.21,1.52),(-.08,1.68)),((1.14,8.32),(.65,8.24))],
[(0,.92),((-.001,.0595),(-.015,.308)),((.049,.216),(-.02,.4)),((-.25,9.75),(-.43,9.75))],
[(0,.63),((-.015,.386),(-.05,1.14)),((.30,1.86),(-.1,2.94)),((1.5,7.96),(.54,8.96))],
[(0,.62),((.0009,.019),(-.005,.101)),((.016,.069),(-.015,.304)),((-.33,8.3),(-.4,8.08))]]
xts=[[ticks([0,.1,.2],1,True),ticks([.5,1,1.5],1),ticks([2,4,6,8])],
[ticks([0,.02,.04],2,True),ticks([.05,.1,.15,.2],2),ticks([0,2.5,5,7.5],1,True)],
[ticks([0,.1,.2,.3],1,True),ticks([.5,1,1.5],1),ticks([2,4,6])],
[ticks([.005,.01,.015],3),ticks([.02,.03,.04,.05,.06],2),ticks([0,2,4,6,8])]]
yts=[[ticks([0,.05,.1,.15],2,True),ticks([0,.25,.5,.75],2,True),ticks([0,.5,1,1.5],1,True),ticks([2,4,6,8])],
[ticks([0,.25,.5,.75],2,True),ticks([0,.1,.2,.3],1,True),ticks([0,.1,.2,.3],1,True),ticks([0,2.5,5,7.5],1,True)],
[ticks([0,.2,.4,.6],1,True),ticks([0,.3,.6,.9],1,True),ticks([0,1,2]),ticks([2,4,6,8])],
[ticks([0,.2,.4,.6],1,True),list(zip([0,.025,.05,.075,.1],["0","2.5","5.0","7.5","10"])),ticks([0,.1,.2,.3],1,True),ticks([0,2,4,6,8])]]
stats=[[(.67,.98),(.89,.98),(.99,.98)],[(.21,.52),(.35,.57),(.98,.99)],[(.60,1.23),(.81,1.03),(.96,1.01)],[(.32,.91),(.38,1.32),(.98,.98)]]
bars=[[(0,1.8,.5),(-.3,.8,.3),(-.95,.85,.5),(-1.3,.45,.5)],[(0,.88,.2),(-.06,.27,.1),(-.21,.26,.1),(-1.55,1.3,.5)],[(0,.6,.1),(-.27,.87,.3),(-1.05,1.5,.5),(-1,1.55,.5)],[(0,.59,.1),(-.019,.086,.02),(-.035,.24,.05),(-.46,1.24,.4)]]
def colorbar(r,k,x):
    top=[399,764,1160,1563][r]; height=[137,145,136,131][r]
    lo,hi,step=bars[r][k]
    b=fig.add_axes([x/W,1-(top+height)/H,15/W,height/H])
    b.set_axis_off()
    v=np.linspace(lo,hi,150)
    b.pcolormesh([0,1],v,(v[1:,None]/max(abs(lo),hi)+1)/2,cmap=cm,vmin=0,vmax=1,shading="flat")
    for n in ([-1,0,1,2] if (r,k)==(0,1) else range(int(np.ceil(lo/step)),int(np.floor(hi/step))+1)):
        val=([-.3,0,.3,.5][n+1] if (r,k)==(0,1) else n*step); y=top+height*(hi-val)/(hi-lo)
        line(x,y,x+15,y,"white",1.3,(0,(3,8)))
        txt(x+25,y,("0" if n==0 else f"{val:.2f}" if step==.02 else f"{val:.1f}").replace("-","−"),19,"left")
for r,row in enumerate(rects):
    kind=["甲类","乙类"][r%2]
    txt(960,[694,1073,1465,1851][r],"对照组 "+kind+"（$\\log_2$［信号强度］）",20)
    txt([93,101,103,96][r],row[0][1]+135,"处理组 "+kind+"（$\\log_2$［信号强度］）",18.5,rot=90)
    txt(92,row[0][1]-28,["状态甲","状态乙"][r%2],18)
    for k,(x,y,w,h) in enumerate(row):
        if k:
            xl,yl=bounds[r][k];xt=xts[r][k-1]
        else:
            xl=(-.05,.05);yl=(-bounds[r][0][1]*.05,bounds[r][0][1]);xt=ticks([-.05,-.025,0,.025,.05],3,True)
        a=axis(x,y,w,h,xl,yl,xt,yts[r][k],True,k==0)
        colorbar(r,k,x+w+5)
        stars={(1,3):"**",(2,1):"***",(2,2):"***",(2,3):"**"}.get((r,k),"")
        txt(x+10,y+20,f"Q{k+1}"+stars,20,"left")
        a.plot(xl,xl,color="#626262",ls=(0,(7,6)),lw=.54)
        if k==0:
            txt(x+10,y+46,"斜率 = ∞",20,"left")
            yy=np.r_[rng.exponential(.008,22),[[.014,.024,.048,.058,.101,.136,.182],[.096,.52,.68,.74,.88],[.06,.12,.205,.6],[.09,.15,.17,.2,.22,.24,.53,.59]][r]]
            xx=np.zeros_like(yy);d=yy/max(yy)
        else:
            corr,m=stats[r][k-1]
            s=f"$r$ = {corr:.2f}"; t=f"斜率 = {m:.2f}"
            if k==1 and r!=2 or k==3 and r>=2:txt(x+10,y+46,s+"，"+t,19,"left")
            else:txt(x+10,y+46,s+"，",20,"left");txt(x+10,y+69,t,20,"left")
            if r==3 and k==1:txt(x-29,y-21,"×10$^{-2}$",19,"left")
            n=[[160,141,119],[175,158,67],[132,115,98],[101,89,51]][r][k-1]
            z=np.sort(rng.random(n)**[1.65,1.28,2.5][k-1])
            xx=max(xl[0]+.04*np.ptp(xl),0)+.91*np.ptp(xl)*z
            intercept=[[.005,.07,.13],[.017,.037,.02],[.066,.08,.05],[.005,.005,-.08]][r][k-1]
            spread=[[.17,.16,.026],[.16,.31,.037],[.20,.116,.052],[.23,.20,.035]][r][k-1]
            noise=rng.normal(0,spread,n)*np.ptp(yl)*(.32+z*.72 if k<3 else .8-.55*z)
            yy=np.maximum(0,xx*m+intercept+noise)
            special=[[[.23,.93],[1.23,.26],[3.1,1.8]],[[.024,.293],[.114,.38],[1.1,2.35]],[[.29,1.08],[1.68,2.8],[7.65,8.6]],[[.0113,.096],[.05,.29],[.29,1.56]]][r][k-1]
            extra={(0,2):[(.42,0),(.94,.26),(.28,1.1)],(1,1):[(.05,.14),(.054,.20)],(1,2):[(.14,.34),(.09,.25)],(2,1):[(.14,1.02),(.138,.92),(.03,.55),(.08,.73),(.19,.72),(.13,.69)],(2,2):[(.71,0),(.75,2.23),(1.38,.35)],(2,3):[(3.1,4.7),(4.55,6)],(3,2):[(.042,.26),(.021,.12)],(3,3):[(.89,1.96),(1.3,2.0)]}
            ex=np.array([special]+extra.get((r,k),[]))
            xx=np.r_[xx,ex[:,0]]; yy=np.r_[yy,ex[:,1]]
            d=np.clip((yy-xx)/np.ptp(yl)/spread*.23,-.92,.88)
            u=np.array([min(xx),max(xx)])
            a.plot(u,m*u+intercept,color="#111111",lw=.6,zorder=4)
        a.scatter(xx,yy,c=cm(.5+.45*d),s=19,alpha=.86,edgecolors="none")
for x,y,s in [(55,728,"系统一  第 7 天"),(39,1443,"系统二")]:
    line(x,y-154 if x==39 else y-207,x,y+154 if x==39 else y+207,lw=2,ls=(0,(4,4)))
    txt(x-29,y,s,20,rot=90)
# 信号轨迹
for j,x0 in enumerate([139,813]):
    txt(x0-108 if j==0 else x0-119,2085,["信号强度一","信号强度二"][j],21,rot=90)
    txt(x0+235,2302-j*9,"归一化区间 ± 5 千单位",20)
    for i in range(4):
        x=x0+(266+j*13)*(i%2);y=1934-5*j+(161-j*2)*(i//2)
        w=203+5*j; h=143-2*j
        big=j or i==2
        top=6.25 if big else 1.62 if i!=3 else 1.75
        a=axis(x,y,w,h,(-1,2),(0,top),list(zip([-1,0,1,2],["−5","起点","终点","+5"] if i>=2 else [""]*4)),ticks([0,2.5,5] if big else [0,.6,1.2],1,True))
        if i%2==0: txt(x-70,y+h/2,["第 0 天","第 7 天"][i//2],20,rot=90)
        if i<2: txt(x+w/2,y-19,["乙类","甲类"][i],20)
        else:txt(x+26 if j else x+w-29,y+24 if j else y+h-19,["状态乙","状态甲"][i-2],16)
        u=np.linspace(-1,2,240)
        for k,c in enumerate([blue,orange]):
            if j:
                b=[[1.24,1.4],[1.27,1.39],[1.08,1.14],[1.28,1.51]][i][k]
                peak=[[1.35,2.21],[1.68,2.68],[.57,1.05],[1.27,4.55]][i][k]
                end=[[.82,1.37],[1.06,1.53],[.24,.5],[.73,1.9]][i][k]
                sig=b+peak*(.54*np.exp(-abs(u)/.15)+.46*np.exp(-abs(u)/.016))+end*np.exp(-abs(u-1.96)/.12)
                sig+=np.sin(4*u)*.065+(u>1)*k*.18+rng.normal(0,.055,len(u))
            else:
                b=[[1.29,1.30],[1.35,1.33],[3.08,4.45],[1.38,1.39]][i][k]
                sig=b*(1+.064*((u>=0)&(u<=1))+.012*np.sin(5*u)+rng.normal(0,.016,len(u)))
                if i==2:sig+= (.46+k*.62)*(u>=0)*np.exp(-abs(u)/.071)+.26*np.exp(-abs(u-2)/.14)
            a.plot(u,sig,c=c,lw=1)
for i,c in enumerate([blue,orange]):
    line(637,2248+33*i,684,2248+33*i,c,3);txt(694,2248+33*i,["对照组","处理组"][i],19,"left")
# 两组状态示意及交集
txt(1545,1906,"系统一（第 7 天）");txt(1545,1932,"信号二峰值")
def oval(x,y,w,h,c,alpha=1):
    fig.add_artist(Ellipse((x/W,1-y/H),w/W,h/H,transform=fig.transFigure,facecolor=c,alpha=alpha,edgecolor="none"))
for i,c in enumerate([deep,rose]):
    x=1407;y=1945+152*i
    pts=[(0,0),(15,0),(0,14),(5,46),(7,76),(18,146),(0,146),(-19,146),(-6,76),(-5,46),(0,14),(-15,0),(0,0)]
    fig.add_artist(PathPatch(Curve([((x+u)/W,1-(y+v)/H) for u,v in pts],[1]+[4]*12),transform=fig.transFigure,fc=c,ec=c))
    oval(x,y+26,12,16,"white",.32)
    txt(1368,y+39,["状态甲","状态乙"][i],17)
    for dy in [-51,34] if not i else [-32,41]:
        line(x,y+114,x+94,y+114+dy,lw=2,ls=(0,(4,4)))
for x,y,w,h,c in [(1544,2039,129,116,sky),(1612,2039,156,141,peach),(1511,2189,61,59,sky),(1535,2189,85,83,peach)]:oval(x,y,w,h,c,.52)
for x,y,s in [(1508,2049,"1,017"),(1572,2035,"1,047"),(1647,2049,"1,982"),(1476,2189,"30"),(1516,2189,"135"),(1559,2210,"194")]:txt(x,y,s,20)
for x,y,s,c in [(1482,1983,"对照",blue),(1628,2091,"处理",orange),(1485,2139,"对照",blue),(1599,2165,"处理",orange)]:txt(x,y,s,20,c=c)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,facecolor="#FFFFFF")
plt.close(fig)

