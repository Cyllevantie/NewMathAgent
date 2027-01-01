# -*- coding: utf-8 -*-
"""八组趋势与分布图。数据为按图形估读的模拟值，仅用于版式示例。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix","lines.solid_capstyle":"round"})
W,H=1756,2714
fig=plt.figure(figsize=(W/144,H/144),dpi=144)
theme=os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")
cm=plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "jet")
pal=list(get_palette("auto")) if theme else ([cm(v) for v in [.15,.9,.35,.63]] if os.getenv("NMA_FIG_CMAP") else ["black","#ff0000","#0000ff","#00ae00"])
K,R,B,G=[pal[i%len(pal)] for i in range(4)]
def pt(x,y):
    return x/W,1-y/H
def txt(x,y,s,size=23,ha="center",rot=0,c="black",**kw):
    fig.text(*pt(x,y),s,fontsize=size/2,ha=ha,va="center",rotation=rot,color=c,**kw)
def line(x,y,u,v,c="black",lw=2.3,marker=None,open_m=False):
    fig.add_artist(Line2D([x/W,u/W],[1-y/H,1-v/H],transform=fig.transFigure,color=c,lw=lw/2))
    if marker:
        fig.add_artist(Line2D([(x+u)/2/W],[1-y/H],transform=fig.transFigure,color=c,marker=marker,ms=8,mew=2 if open_m else 0,mfc="none" if open_m else c))
def arrow(x,y,u,v,w=4):
    fig.add_artist(FancyArrowPatch(pt(x,y),pt(u,v),transform=fig.transFigure,arrowstyle="Simple,head_length=8,head_width=6,tail_width="+str(w/2),color="black",lw=0,shrinkA=0,shrinkB=0))
def axes(x,y,w,h,xlim,ylim,yt,log=False,dec=False,fs=23):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    if log:
        a.set_xscale("log")
    a.set(xlim=xlim,ylim=ylim)
    a.spines[["top","right"]].set_visible(False)
    for sp in a.spines.values(): sp.set_linewidth(.65)
    a.set_yticks(yt,[f"{t:.1f}" if dec and t else str(t) for t in yt])
    a.tick_params(length=5.5,width=.65,labelsize=fs/2,pad=5)
    a.tick_params(which="minor",length=2.5,width=.65)
    a.tick_params(axis="x",labelbottom=False)
    return a
def series(a,x,y,c,m=None,size=16,op=False,err=None,lw=4.4):
    if err is not None:
        a.errorbar(x,y,yerr=err,fmt="none",ecolor=c,elinewidth=lw/2,capsize=size/4,capthick=lw/2)
    a.plot(x,y,color=c,lw=lw/2,marker=m,ms=(size-4 if op else size)/2,mew=2.2 if op else 0,mfc="none" if op else c,clip_on=False)

for y,pair in zip([16,576,1308,1905],["ab","cd","ef","gh"]):
    for x,s in zip([18,971 if y<1900 else 779],pair):
        txt(x,y,s,38,fontfamily="DejaVu Sans",weight="bold")
for i,(x,y,w,h,start,step,shade,end,num) in enumerate([
    (147,29,582,388,200,79.4,596,729,14),(1119,37,575,384,1159,82.3,1570,1694,33),
    (147,2117,582,388,207,91.8,207,482,42)]):
    g=i==2
    lo=0 if i==1 else -20
    a=axes(x,y,w,h,(x,x+w),(lo,180),range(lo,181,20))
    xx=start+np.arange(6 if g else 7)*step
    a.set_xticks(xx)
    a.axvspan(shade,end,color="#dbdbdb",lw=0,ymax=1.012,clip_on=False)
    a.axhline(51,color="black",alpha=.48,lw=2.2)
    if lo: a.axhline(0,color="black",ls=(0,(4,3)),lw=1.15)
    black=[[7,4,11,-2,11,-7,6],[0,0,0,0,0,28,0],[48,25,29,3,70,27]][i]
    red=[[5,-2,38,27,2,-11,11],[0,11,82,130,99,72,0],[93,60,110,30,149,74]][i]
    for c,ys,m in [(K,black,"o"),(R,red,"s")][::-1 if i==1 else 1]:
        if i==1 and m=='s':
            series(a,xx,ys,K)
            series(a,xx,ys,c,m,lw=0)
        else:
            series(a,xx,ys,c,m)
    txt(x-114,y+h/2,"标准化信号强度\n（扣除背景值）",26,rot=90)
    txt((shade+end)/2,y+20,"跟踪阶段",22)
    txt(322 if g else x+w/2,2048 if g else y+6,f"编号 {num}",24)
    for j,(col,m,l) in enumerate([(K,"o","基准组"),(R,"s","比较组")]):
        u,v=(446,2032+j*35) if g else (x+31,y+5+j*35)
        line(u,v,u+42,v,col,4.4,m)
        txt(u+54,v,l,22,"left")
    if g:
        txt(596,2134,"追加观测",23)
        for t,l in zip(xx,["阶段\n七","结束后\n节点一","结束后\n节点二","结束后\n节点三","追加后\n节点一","追加后\n节点二"]):
            txt(t,2558,l,24)
    else:
        for j,t in enumerate(xx):
            txt(t-13,y+h+65,("观测点 "+str(j+1)) if j<6 else "末次跟踪\n观测点",21,rot=45)

def logaxis(x,y,bottom,limit,dy,label):
    a=axes(x,y,582,bottom-y,(1,1e5),(0,limit),np.arange(0,limit+.01,dy,dtype=int if dy==1 else float),True,dy<1)
    txt(x-79,(y+bottom)/2,label,25,rot=90)
    return a
def loglabels(x,bottom):
    for i,l in enumerate(["1","10"]+[rf"$1\times 10^{{{j}}}$" for j in range(2,6)]):
        txt(x+i*116.4,bottom+42,l,25)
    txt(x+291,bottom+83,"尺度倍数",25)
def table(x,y,wide,idx):
    w=401 if wide else 200
    fig.add_artist(Rectangle(pt(x,y+164),w/W,164/H,fill=False,lw=1.25,transform=fig.transFigure))
    line(x,y+82,x+w,y+82)
    if wide:
        line(x+201,y,x+201,y+164)
        txt(x+215,y+40,"阶段结束\n观测点 7",22,"left")
        txt(x+215,y+123,"跟踪阶段\n末次观测点",22,"left",c=B)
    else:
        txt(x-11,y+40,"追加观测\n第"+("三" if idx==0 else "一")+"个节点",22,"right")
        txt(x-11,y+122,"跟踪阶段\n末次观测点",22,"right")
    for j,col in enumerate([R,K,R,K] if wide else [G,B,R,K]):
        v=y+[20,58,110,148][j]
        line(x+37,v,x+66,v,col,4.4,"^" if wide and j<2 else "o",not wide and j<3)
        txt(x+81,v,["比较组","对照组"][j%2],22,"left")
xx=10.**np.arange(1,5)
for i,x in enumerate([149,1057]):
    y=620+3*i
    a=logaxis(x,y,y+388,3 if i else 4,.5 if i else 1,"幅值")
    txt(x+18,y+12,["编号 14","编号 33"][i],25,"left")
    data=([[3.07,2.98,2.48,.99],[1.18,.63,.23,.20],[.76,.67,.21,.11],[.29,.34,.15,.11]],
          [[2.77,2.48,.96,.15],[.23,.17,.07,.05],[2.52,2.03,.54,.10],[.64,.39,.09,.05]])[i]
    for j,vals in enumerate(data):
        series(a,xx,vals,[R,K][j%2],"^" if j<2 else "o",24,err=None if i else [[.01,.09,.03,.04],[.04,.10,.02,.06],[.08,.12,.03,.02],[.025,.02,.01,.01]][j])
    table([479,1352][i],579+i,True,i)
    ax=[782,1654][i]
    line(ax,744,ax,1098,lw=4.5)
    arrow(ax,1098,ax-55,1098)
    bottom=[1184,1180][i]
    a=logaxis(x,y+388,bottom,30 if i else 22.5,5,"相对值")
    a.patch.set_visible(False)
    a.set_yticks([0,5,10,15],["0","5","10","15"])
    a.axhline(5,lw=1.2,ls=(0,(4,3)),c="k")
    for col,vals,err in [(K,[12,14.5,13.5,3] if i else [2.6,4.9,10.5,5.3],[2.1,.5,.6,1] if i else [.2,.5,1,1.7]),
                         (B,[3.9,5.5,5.7,1.9] if i else [2.6,2,1.3,1],[.6,2.4,.3,.6] if i else [.2,.25,.27,.1])]:
        series(a,xx,vals,col,"o",24,err=err)
    for u in ([1228,1343] if i else [451,553]):
        arrow(u,1107 if i else 1127,u,1143 if i else 1163,2)
    for j,l in enumerate(["有响应","无响应"]):
        txt(x+503,bottom-54+34*j,l,22,"left")
    loglabels(x,bottom)
    y=[1380,1386][i]
    a=logaxis(x,y,1771,2.5 if i else 4,.5 if i else 1,"幅值")
    txt(x+30,y+15,["编号 14","编号 42"][i],25,"left")
    table([589,1444][i],1296+2*i,False,i)
    if i:
        t=np.array([10,100,330,980,3200,9500])
        series(a,t,[2.13,1.52,.82,.37,.13,.07],R,"o",20,True,[.06,.10,.02,.01,.01,.01])
        series(a,t,[2.04,1.98,1.97,1.90,1.34,.64],G,"o",20,True,[.03,.02,.01,.11,.02,.08])
        series(a,t,[.13,.08,.18,.07,.07,.06],K,"o",16,False,[.01,.01,.14,.01,.01,.01],2.8)
        series(a,t,[.15,.08,.08,.07,.07,.06],B,"o",20,True)
    else:
        for col,vals in [(G,[3.26,3.08,2.51,.71]),(B,[1.24,1.74,1.02,.22]),(R,[.76,.67,.21,.11]),(K,[.30,.34,.16,.11])]:
            series(a,xx,vals,col,"o",23,col!=K,lw=2.8 if col==K else 4.4)
    for u,v in ([(1331,1579),(1365,1612),(1398,1645)] if i else [(391,1651),(441,1675),(512,1733)]):
        arrow(u,v,u+64,v-54)
    loglabels(x,1771)

# 以相关随机变量产生四个密度分布，按各自局部密度着色。
rng=np.random.default_rng(8687)
txt(1102,1908,"通道一的信号占比（%）",24)
txt(1516,1908,"通道二的信号占比（%）",24)
txt(781,2030,"追加后首个节点",25,rot=90)
txt(823,2108,"强度",25,rot=90)
arrow(824,2058,824,1929)
txt(940,2186,"信号",24)
arrow(985,2188,1724,2188)
for i,x in enumerate([911,1116,1322,1527]):
    a=fig.add_axes([x/W,1-2127/H,191/W,191/H])
    a.set(xlim=(0,1),ylim=(0,262))
    for sp in a.spines.values(): sp.set_linewidth(.45)
    a.set_xticks([.06,.27,.48,.69,.90],[r"$-10^3$","0",r"$10^3$",r"$10^4$",r"$10^5$"])
    a.set_yticks(range(0,251,50),["0","50千","100千","150千","200千","250千"] if not i else [""]*6)
    a.minorticks_on()
    a.tick_params(labelsize=9.4,length=2.7,width=.6,pad=4)
    a.tick_params(which="minor",length=1.5,width=.4)
    a.text(.5,.91,"组合信号 01" if i%2==0 else "无附加信号",ha="center",va="center",transform=a.transAxes,fontsize=9.5)
    a.text(.64,.44,["0.36","0.007","0.47","0.008"][i],ha="center",va="center",transform=a.transAxes,fontsize=9.4)
    p=[.30,.34,.49,.44][i]
    a.plot([p,p+.035,p+.11,.98,.986,.965,p],[2,85,87,83,6,3,2],color="black",lw=.62)
    v=rng.gamma(2.55,5.4,11500)
    u=rng.normal([.225,.22,.275,.24][i]+v*.00095,[.014,.014,.044,.027][i]+v*.0003)
    v+=4
    n=[630,9,710,12][i]
    u=np.r_[u,rng.normal(.63 if i==0 else .51,.112,n)]
    v=np.r_[v,rng.normal(20 if i==0 else 14,5,n)]
    hist,_,_=np.histogram2d(u,v,bins=[120,165],range=[[0,1],[0,262]])
    z=hist[np.clip((u*120).astype(int),0,119),np.clip((v*165/262).astype(int),0,164)]
    order=z.argsort()
    a.scatter(u[order],v[order],c=z[order]**.7,s=.12,cmap=cm,linewidths=0)
for i,x in enumerate([1009,1389]):
    limit=[.8,.5][i]
    a=axes(x,2227,259,259,(-.66,5.66),(0,limit),np.linspace(0,limit,6 if i else 5),dec=True)
    a.set_xticks(range(6))
    txt(x-92,2355,"通道"+("二" if i else "一")+"信号占比（%）",24,rot=90)
    series(a,range(6),[.23,.032,.044,.025,.47,.27] if i else [.58,.07,.069,.043,.36,.53],R)
    series(a,range(6),[.014,.01,.021,.008,.009,.023] if i else [.014,.006,.004,.002,.008,.013],K)
    for j,l in enumerate(["阶段结束","结束后第一个节点","结束后第二个节点","结束后第三个节点","追加后第一个节点","追加后第二个节点"]):
        fig.text(*pt(x+27+j*41,2508),l,rotation=90,va="top",ha="center",fontsize=12)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.015,facecolor="#FFFFFF")
plt.close(fig)

