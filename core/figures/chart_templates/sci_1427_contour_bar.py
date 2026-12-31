# -*- coding: utf-8 -*-
"""多组信号分布、响应和关联统计。数据由图示估读，点云为固定种子模拟。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = .62

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.15,.52,.84])
    return ["#ff0000","#000000","#0000ff"]

W,H = 2136,2363
fig = plt.figure(figsize=(W/144,H/144))
C = colors()
rng = np.random.default_rng(8973)
names = ["参照方案","标准方案","增强方案"]
def label(x,y,s,size=10,**kw):
    fig.text(x/W,1-y/H,s,ha=kw.pop("ha","center"),va="center",fontsize=size,**kw)

def axes(x,b,w,h,box=False):
    a = fig.add_axes([x/W,1-b/H,w/W,h/H])
    a.tick_params(length=4.5,width=.62,pad=3,labelsize=10)
    if not box:
        a.spines[["top","right"]].set_visible(False)
    return a

def arrow(x,b,l,tx,ty):
    for u,v in [(l,0),(0,l)]:
        fig.add_artist(matplotlib.patches.FancyArrow(x/W,1-b/H,u/W,v/H,
                       width=.00045,head_width=.0045,head_length=.006,
                       transform=fig.transFigure,color="k",length_includes_head=True))
    label(x+l+9,b,tx,ha="left")
    if ty:
        label(x,b-l-39,ty,rotation=90)

# 局部坐标下叠加倾斜高斯分量，以等密度线表示簇的层级。
def cloud(x,b,i,late=False):
    j,r = i%3,i//3
    s = 262 if late else 244
    a = axes(x,b,s,s,True)
    a.set(xlim=(0,s),ylim=(0,s))
    a.tick_params(length=3,pad=3)
    a.tick_params(which="minor",length=1.8,width=.55)
    Y,X = np.mgrid[0:s:220j,0:s:220j]
    density = np.zeros_like(X)
    def cluster(cx,cy,dx,dy,rho,amp,n):
        U,V = (X-cx)/dx,(Y-cy)/dy
        density[:] += amp*np.exp(-.5*(U*U+((V-rho*U)/np.sqrt(1-rho**2))**2))
        u,v = rng.standard_normal((2,n))
        a.scatter(cx+dx*u,cy+dy*(rho*u+np.sqrt(1-rho**2)*v),
                  s=.25 if late else .48,c="k",lw=0)
    if late:
        upper = [12.4,12.9,13.8,1.91,3.56,5.94][i]
        lower = [19.,22.,18.,12.9,15.,19.3][i]
        cluster(61,76,10,11,.04,1.2,900)
        cluster(76,77,20,10,-.12,.48,600)
        cluster(115,78,47,7,0,.075,380)
        cluster([195,194,194,187,190,194][i],77,12,12,.05,.54*(lower/19)**2,490)
        cluster(177,77,16,8,.15,.17,190)
        cluster([66,65,62,68,66,68][i],175,8,11,.13,.61*(upper/13)**1.45,int(55*upper))
        cluster(65,133,8,30,.12,.10 if r==0 else .042,225)
        cluster(81,170,14,13,.12,.042,116)
        cluster(164,151,33,27,.1,.001,95 if i==4 else 25)
        for xx,yy,ww,hh in [(34,143-r*5,75,81),(144,47-r*5,97,75)]:
            a.add_patch(Rectangle((xx,yy),ww,hh,fc="none",ec=C[0],lw=1.6))
        a.text(4,241,str(upper),va="center")
        a.text(199,30,str(lower),ha="center",va="center")
        a.set_xticks([49,134,225],["$10^0$","$10^3$","$10^4$"])
        a.set_yticks([46,73,102,189],["$10^{-3}$","$10^0$","$10^3$","$10^4$"])
        a.set_xticks(np.r_[np.arange(1,98,10),49+np.arange(-12,13,2),
                           134+85*np.log10(np.arange(1,11)),np.arange(101,134,6),238,247],minor=True)
        a.set_yticks(np.r_[np.arange(5,102,7),73+np.arange(-6,7,2),
                           102+87*np.log10(np.arange(1,10)),189+87*np.log10(np.arange(1,7))],minor=True)
    else:
        value = ["8.04","15.0","30.8","7.49","15.2","28.4"][i]
        cx,cy = [44,40,51,45,47,50][i],[145,147,148,147,148,150][i]
        cluster(cx,cy,16,11,.45,.58 if i==0 else 1,370)
        cluster(cx-10,cy-6,13,12,.63,.24,120)
        cluster(cx,cy,9,5,.35,.4 if i==0 else .75,165)
        cluster(17,119,12,24,.32,.009,75)
        cluster(47,134,24,26,-.4,.009,32)
        cluster([79,81,79,84,83,82][i],[73,75,72,71,73,70][i],9,9,-.13,
                [.092,.265,.86,.083,.235,.76][i],int(float(value)*7))
        cluster(69,83,13,9,-.4,.031+float(value)/335,50)
        a.plot([25,25,66,161,161,25],[31,73,114,114,31,31],lw=1.55,c=C[0])
        a.text(228,224,value,ha="right",va="center")
        a.set_xticks(np.arange(6)*46.3,["0"]+[str(5*k)+"万" for k in range(1,6)],rotation=45)
        for tick in a.get_xticklabels()[1:]:
            tick.set_horizontalalignment("right")
            tick.set_fontsize(8.6)
        a.set_xticks(np.arange(0,244,9.26),minor=True)
        a.set_yticks([51,108,183],["$10^0$","$10^3$","$10^4$"])
        a.set_yticks(np.r_[np.arange(0,108,8),np.arange(44,60,2),
                           108+75*np.log10(np.arange(1,10)),183+75*np.log10(np.arange(1,7))],minor=True)
    if j:
        a.tick_params(labelleft=False)
    elif not late:
        a.set_ylabel("状态信号强度",labelpad=4)
    levels = np.arange(.064 if late else .056,1.68,.055)
    a.contour(X,Y,density,levels=levels,colors="k",linewidths=.66)
    if not late or not r:
        label(x+s/2,b-s-16,names[j],color=C[j])

for i in range(6):
    r,j = divmod(i,3)
    cloud(77+249.5*j+6*r,325+403*r,i)
    cloud(219+275.5*j,1918+351*r,i,True)
for r in range(2):
    label(456+6*r,14+400*r,["甲类初始系统，激励量为 200 纳单位","乙类初始系统，激励量为 200 纳单位"][r])
    fig.add_artist(plt.Line2D([(101+r*6)/W,(810+r*6)/W],[1-(29+400*r)/H]*2,
                              lw=.8,transform=fig.transFigure,c="k"))
    label(160,1694+341*r,["基准状态","调整状态"][r],ha="right")
arrow(18,804,90,"尺度信号","")
arrow(144,2325,77,"信号甲","信号乙")

def response(x,b,title,means,err,params=None):
    top = params is not None
    m = len(means[0])
    a = axes(x,b,316,211)
    a.set(xlim=(0,316),ylim=(0,121))
    a.set_yticks([0,25,50,75,100])
    a.set_ylabel("相对响应率（%，归一化）",labelpad=4)
    a.axhline(50,color=C[0],ls=(0,(4,3)),lw=.82,alpha=.78)
    a.spines["bottom"].set_visible(False)
    for start,end in [(0,30),(46,316)]:
        a.plot([start,end],[0,0],lw=.62,c="k",clip_on=False)
    for cut in (30,46):
        a.plot([cut,cut],[-3,3],lw=.62,c="k",clip_on=False)
    if top:
        pos = np.linspace(79,316,6)
        ticks = [0,24,56,93,138,182,226,271,316]
        tt = ["0"]+[f"$2^{{{k}}}$" for k in [-9,-4,-3,-2,-1,0,1,2]]
    else:
        pos = np.linspace(63,295,7) if m==7 else np.linspace(63,291,6)
        ticks = [0,30]+(list(np.linspace(75,285,6)) if m==7 else list(np.linspace(75,278,6)))
        tt = ["0"]+[f"$2^{{{k}}}$" for k in ([-9,-3,-2,-1,0,1,2] if m==7 else [-9,-2,-1,0,1,2,3])]
    a.set_xticks(ticks,tt,rotation=45 if top else 0,fontsize=8.5 if top else 9)
    label(x+158,b+70 if top else b+58,("激励量甲" if top else "激励量乙")+"（微单位）")
    label(x+158,b-265 if top else b-231,title)
    for k in [2,1,0]:
        t = np.linspace(46,316,190)
        if top:
            floor,mid,slope=params[k]
            curve = floor+(100-floor)/(1+np.exp((t-mid)/slope))
        else:
            from scipy.interpolate import UnivariateSpline
            curve = UnivariateSpline(np.r_[0,pos],np.r_[100,means[k]],s=500)(t[t<=pos[-1]])
            t = t[t<=pos[-1]]
        a.plot(t,curve,c=C[k],lw=1.1)
        a.plot([0,30],[100,100 if top else (100+means[k][0])*.5],c=C[k],lw=1.1)
        a.errorbar(np.r_[0,pos],[100]+means[k],yerr=[0]+err[k],fmt="o",color=C[k],
                   ms=5.6,lw=1.2,capsize=3,capthick=1.2,clip_on=False)

response(921,300,"甲类初始系统",[[83,43,14,8,5,4],[100,81,44,21,14,12],[98,91,69,43,26,22]],
         [[8,5,5,5,1,1],[10,7,6,1,1,1],[13,9,5,4,2,4]],[(5,114,23),(14,151,25),(21,186,34)])
response(1574,296,"甲类活跃系统",[[87,83,46,33,24,20],[91,94,75,49,36,32],[92,100,95,71,58,54]],
         [[9,6,7,12,4,8],[12,7,4,5,4,5],[11,7,15,10,12,10]],[(22,150,30),(28,191,39),(52,202,25)])
response(921,709,"乙类初始系统",[[81,49,17,8,5,4],[100,84,48,20,12,11],[95,87,64,36,21,15]],
         [[6,2,4,5,1,1],[10,6,6,1,1,1],[19,7,2,1,1,1]],[(5,120,28),(12,153,25),(12,183,33)])
response(1574,704,"乙类活跃系统",[[88,42,14,8,5,4],[99,76,38,15,10,8],[93,87,55,25,14,10]],
         [[5,3,4,5,1,1],[12,9,4,3,1,1],[22,7,2,1,1,1]],[(5,119,21),(9,151,25),(10,176,32)])
response(113,1497,"甲类系统",[[88,96,86,84,87,81],[84,87,92,82,88,78],[89,90,86,90,89,86]],
         [[4,1,8,6,6,5],[2,4,4,6,5,4],[1,7,2,1,6,1]])
response(589,1499,"乙类系统",[[80,86,62,73,57,53],[73,75,60,70,60,64],[81,80,70,81,67,60]],
         [[3,2,5,6,1,6],[6,5,5,2,1,1],[1,1,6,1,1,1]])
response(1036,1488,"丙类系统",[[79,78,66,42,36,36],[78,65,65,43,36,32],[83,71,67,43,36,32]],
         [[4,7,4,5,8,1],[4,5,5,7,2,2],[1,6,4,6,2,2]])

def scatter(x,b,xlim,xticks,ylim,pts,line,title,stats=None,tilt=False):
    a = axes(x,b,316,211)
    a.set(xlim=xlim,ylim=(0,ylim))
    a.set_xticks(xticks,[format(i,",") for i in xticks],rotation=45 if tilt else 0)
    yt = np.arange(0,ylim+.001,.5 if xlim[0]==1400 else .2)
    a.set_yticks(yt,[f"{i:.1f}" if i else "0" for i in yt])
    a.set_ylabel(("激励乙半效量" if stats is None else "激励甲半效量")+"（微单位）",labelpad=5)
    a.set_xlabel("信号乙（平均强度）" if xlim[0]>5000 else "信号甲（归一化平均强度）",labelpad=5)
    label(x+158,b-246,title)
    for col,p in zip(C,pts):
        a.scatter(*np.array(p).T,s=44,c=[col],lw=0)
    a.plot(*np.array(line).T,c="k",lw=1.15 if xlim[0]==1000 else .67)
    if stats:
        xx,yy,r,p = stats
        label(xx,yy,"$R^2$ = "+r,ha="left")
        label(xx,yy+32,"$P$ "+p,ha="left")

scatter(124,1107,(1000,1700),range(1000,1700,200),1,
        [[(1202,.166),(1297,.181),(1311,.178),(1465,.178),(1503,.173)],
         [(1181,.34),(1192,.30),(1214,.35),(1224,.4),(1260,.37),(1419,.29)],
         [(1077,.765),(1147,.66),(1188,.67),(1239,.565),(1283,.62)]],
        [(1077,.595),(1503,.12)],"甲类系统",(330,930,"0.40","= 0.009"))
scatter(572,1107,(1000,1700),range(1000,1700,200),.8,
        [[(1280,.18),(1350,.177),(1357,.18),(1520,.175),(1593,.19)],
         [(1243,.375),(1290,.397),(1321,.318),(1333,.29),(1394,.353),(1470,.339)],
         [(1134,.64),(1194,.51),(1259,.475),(1287,.59),(1352,.455)]],
        [(1134,.525),(1593,.134)],"乙类系统",(768,923,"0.43","= 0.005"))
scatter(1038,1107,(14000,24000),range(14000,24001,2000),.6,
        [[(20350,.16),(20680,.157),(21100,.135),(21450,.115)],
         [(18270,.225),(20270,.24),(20380,.232),(20700,.276)],
         [(16600,.44),(16750,.444),(18020,.438),(19050,.362)]],
        [(16600,.45),(21450,.14)],"甲类系统",(1045,1053,"0.76","< 0.001"),True)
scatter(1472,1107,(16000,28000),range(16000,28001,4000),.6,
        [[(23680,.152),(24800,.19),(25150,.18),(25250,.168)],
         [(21530,.254),(23730,.214),(23950,.3),(23950,.336)],
         [(19250,.448),(19700,.49),(21230,.452),(22930,.36)]],
        [(19250,.478),(24800,.205)],"乙类系统",(1481,1053,"0.70","< 0.001"))
scatter(1707,1479,(1400,2200),range(1400,2201,200),1.5,
        [[(1626,1.1),(1737,.78),(1893,.79),(2037,.76)],
         [(1626,.76),(1688,.85),(1690,1.31),(1972,.56)],
         [(1518,.82),(1525,.62),(1706,1.11),(1750,.76)]],
        [(1518,.92),(2037,.75)],"丙类系统",(1915,1287,"0.06","> 0.05"))
for k in range(3):
    label(1833,872+41*k,"●",18,color=C[k])
    label(1853,872+41*k,names[k],ha="left",color=C[k])

def bars(x,b,limit,values,heights,errors,tests,kind="small"):
    pair = kind in ("甲","乙")
    fold = kind=="fold"
    w = 317 if pair else 159 if fold else 141
    pos = [30,75,136,181,241,286] if pair else [32,79,127] if fold else [28,70,112]
    a = axes(x,b,w,211)
    a.set(xlim=(0,w),ylim=(0,limit))
    a.set_xticks(pos,["基准态","调整态"]*3 if pair else [""]*3,rotation=45,fontsize=8.3)
    step = (2 if limit==10 else 5) if pair else .5 if limit>1 else .2
    yt = np.arange(0,limit+.001,step)
    a.set_yticks(yt,[f"{i:g}" if pair or not i else f"{i:.1f}" for i in yt])
    a.set_ylabel(f"{kind}类系统样本数\n（每百万单位，万）" if pair else
                 "变化倍数\n（以基准状态归一化）" if fold else "激励甲半效量（微单位）",labelpad=9 if fold or pair else 4,fontsize=9 if fold or pair else 10)
    for k,(xc,vs,h,e) in enumerate(zip(pos,values,heights,errors)):
        a.bar(xc,h,width=30 if fold else 27,fc=C[k//2 if pair else k],ec="k",lw=1.1)
        a.errorbar(xc,h,yerr=e,c="k",capsize=3.6,capthick=1.25,lw=1.2)
        offsets = [-8,0,8,0,-6,6,0,8,-8][:len(vs)]
        a.scatter(np.array(offsets)+xc,vs,fc="white",ec="k",lw=1.2 if kind!="ns" else .6,s=44,zorder=4)
    for i,j,dy,p in tests:
        left,right = pos[i],pos[j]
        d = dy*limit/211
        z = 12*limit/211 if p else 0
        a.plot([left,left,right,right],[d-z,d,d,d-z],lw=1.2 if pair or fold else .65,
               c="k",clip_on=False)
        label(x+(left+right)/2,b-dy-14,"$P$ "+p if p else "不显著")

bars(1339,309,.8,[[.17,.18,.165,.175,.17],[.31,.365,.35,.32,.28,.28],[.59,.68,.59,.535,.59,.59,.48]],
     [.17,.32,.57],[.012,.05,.08],[(0,1,165,"< 0.001"),(1,2,205,"< 0.001"),(0,2,246,"< 0.001")])
bars(1994,285,1.5,[[.28,.49,.32,.28,.33],[.59,.67,.55,.57,.53],[.99,1.11,.99,.93,.62]],
     [.3,.55,.92],[.13,.105,.18],[(0,1,132,"= 0.010"),(1,2,181,"< 0.001"),(0,2,220,"< 0.001")])
bars(1339,714,.8,[[.18,.19,.18,.186,.18,.18,.187],[.39,.415,.37,.34,.295,.325],[.485,.68,.5,.62,.49,.5,.56]],
     [.18,.35,.566],[.018,.047,.09],[(0,1,157,"< 0.001"),(1,2,204,"< 0.001"),(0,2,244,"< 0.001")])
bars(1994,700,1.5,[[.17,.19,.17,.18],[.28,.34,.31,.27,.35,.27],[.38,.56,.45,.38,.46]],
     [.17,.29,.41],[.05,.07,.12],[(0,1,71,"= 0.002"),(1,2,111,"< 0.001"),(0,2,151,"< 0.001")])
bars(1450,1487,1.5,[[.76,1.1,.78,.78],[.85,1.31,.76,.56],[.82,1.11,.76,.62]],
     [.85,.87,.82],[.16,.31,.21],[(0,2,203,"")],"ns")
bars(1228,1877,10,[[7.45,6.67,7.33],[1.11,.7,.66,.45],[5.07,5.83,5.41],[1.2,1.7,1.5,1.66],
                   [6.62,6.97,7.01,7.2],[2.25,2.48,2.48,2.88]],
     [7.1,.72,5.37,1.5,6.94,2.53],[.50,.33,.43,.27,.3,.31],
     [(0,1,187,"< 0.001"),(2,3,192,"< 0.001"),(4,5,194,"< 0.001")],"乙")
bars(1673,1870,.6,[[.06,.15,.095,.111],[.30,.22,.31,.25],[.36,.417,.35,.32]],
     [.1,.27,.36],[.04,.05,.04],[(0,1,142,"< 0.001"),(1,2,186,"= 0.032"),(0,2,229,"< 0.001")],"fold")
bars(1228,2276,15,[[12,9.6,11.7],[4.7,6.45,5.1,5.4],[10.8,9.2,10.5],[5.8,6.8,6.9,6.0],
                  [8.2,9.7,8.4],[8.6,6.8,8.1,7.8]],
     [11.1,5.35,10.1,6.25,8.65,7.75],[1.4,.7,1,.57,.77,.8],
     [(0,1,200,"< 0.001"),(2,3,200,"< 0.001"),(4,5,197,"")],"甲")
bars(1667,2271,1,[[.42,.58,.46,.48],[.57,.66,.68,.6],[.92,.77,.98,.89]],
     [.48,.62,.89],[.07,.06,.09],[(0,1,177,"= 0.050"),(1,2,231,"= 0.001"),(0,2,274,"< 0.001")],"fold")
label(1246,1638,"乙类系统")
label(1246,2032,"甲类系统")
for ch,x,y in zip("abcdefgh",[0,0,956,0,954,0,1123,1123],[12,853,853,1246,1246,1630,1630,2024]):
    label(x,y,ch,16,ha="left",weight="black",family="DejaVu Sans")

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.02,facecolor="white")
plt.close(fig)

