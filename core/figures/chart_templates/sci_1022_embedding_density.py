# -*- coding: utf-8 -*-
"""分组与分布统计示意。各组数据与密度轮廓据图估读。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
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
def colors(base):
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = get_palette("auto")
        return [p[k % len(p)] for k in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12,.88,len(base)))
    return base

fig = plt.figure(figsize=(3484/240,1369/240),dpi=240)
ax = fig.add_axes([0,0,1,1], xlim=(0,3484),ylim=(1369,0))
ax.axis("off")
rng = np.random.default_rng(8547)
def txt(x,y,s,size=48,c="black",ha="center",rot=0,**kw):
    ax.text(x,y,s,fontsize=.3*size,ha=ha,va="center",color=c,rotation=rot,**kw)
def line(x,y,c="black",w=5,z=3):
    ax.plot(x,y,color=c,lw=.3*w,solid_capstyle="round",zorder=z)
def box(x,y,w,h,c,ec="none",lw=4,alpha=1):
    ax.add_patch(plt.Rectangle((x,y),w,h,fc=matplotlib.colors.to_rgba(c,alpha),ec=ec,lw=.3*lw,zorder=2))
def dot(x,y,c,d=24,edge="none",w=4):
    ax.scatter(x,y,s=(.3*d)**2,c=[c],edgecolors=edge,lw=.3*w,zorder=4)
def axis_arrow(x,y,w,h):
    line([x,x,x+w-20],[y-h+22,y,y])
    for dx,dy in [(w,0),(0,-h)]:
        u,v=dx/w,dy/h
        a,b=np.array([[0,0],[-54,-22],[-41,0],[-54,22]]).T
        ax.fill(x+dx+a*u-b*v,y+dy+a*v+b*u,color="black",lw=0,zorder=4)
for s,x,y in zip("GHIJKL",[75,966,1841,75,1215,1888],[104]*3+[722]*3):
    txt(x,y,s,63,ha="left",weight="bold",fontfamily="DejaVu Sans")

# G：沿各簇主方向采样，叠加局部离散度。
groups=colors(["#418dc2","#ed7d80","#ff8009","#9869bd"])
names=["Ⅰ/Ⅱ 阶段初始组","Ⅲ 阶段过渡组","Ⅳ 阶段前期组","Ⅳ 阶段后期组"]
axis_arrow(212,508,159,187)
txt(314,550,"映射轴 1",51)
txt(156,438,"映射轴 2",51,rot=90)
def cloud(k,path,n,sd):
    t=np.arange(len(path))
    x,y=np.array(path).T
    u=rng.uniform(0,t[-1],n)
    dot(np.interp(u,t,x)+rng.normal(0,sd,n),np.interp(u,t,y)+rng.normal(0,sd,n),groups[k],12.8)
cloud(3,[(326,441),(344,445)],12,2)
cloud(3,[(389,449),(427,454),(455,455)],32,2)
cloud(3,[(475,458),(502,456),(516,454)],31,4)
cloud(2,[(247,403),(286,411),(313,427),(329,446)],55,4)
cloud(2,[(294,398),(302,370)],13,2)
cloud(2,[(306,351),(320,313)],13,1.8)
dot([330,341,330],[293,294,398],groups[2],12.8)
cloud(1,[(275,145),(287,163),(301,188)],18,1.6)
cloud(1,[(298,206),(315,218),(315,233)],21,3)
cloud(1,[(322,251),(330,276)],7,2)
dot([330,338,339,381,410,420,429],[221,227,264,245,254,261,258],groups[1],12.8)
cloud(0,[(397,283),(430,269),(444,266),(456,281)],23,4)
cloud(0,[(431,274),(442,285),(448,326)],25,4)
dot([331,377,377],[281,282,299],groups[0],12.8)
for i,(name,c) in enumerate(zip(names,groups)):
    dot(513,159+70*i,c,26)
    txt(537,159+72*i,name,48,c,"left")

# H、I：按相同组别顺序绘制占比与分布。
cond=colors(["#bebebe","#e67f82","#9fcce9"])
for xs,y,sz in [([1080,1319,1521],124,46),([2287,2553,2777],108,51)]:
    for x,c,s in zip(xs,cond,["基准组","局部组","远端组"]):
        box(x,y-19,39,36,c)
        txt(x+46,y,s,sz,ha="left")
for i,(p,q) in enumerate([(40,5),(30,20.5),(25,40.5),(22,26.5)]):
    y=222+79*i
    x=1378
    for frac,c in zip([p,q,100-p-q],cond):
        box(x,y-25,3.13*frac,51,c)
        x+=3.13*frac
    txt(1364,y-5,names[i],46,ha="right")
line([1378,1691,1691,1378,1378],[173,173,506,506,173])
for y in np.linspace(173,506,5): line([1366,1378],[y,y])
for x,s,ha in [(1378,"0","center"),(1534,"0.5","center"),(1691,"1.0","right")]:
    line([x,x],[506,517])
    txt(x,554,s,47,ha=ha)
txt(1522,602,"组别占比",46)
axis_arrow(1859,576,142,167)
txt(1859,317,"所属组别",48,rot=90)
txt(2017,576,"信号水平",47,ha="left")
# 每条曲线以等距控制点描述相对密度。
profiles=[
[[0,10,56,117,139,122,130,141,126,116,103,80,51,22,7,1,0],
 [1,12,69,143,151,104,84,117,166,148,116,76,35,10,2,0,0],
 [0,6,37,88,84,54,49,78,119,157,175,161,112,49,11,1,0]],
[[0,3,16,24,19,21,26,30,31,31,36,53,96,144,83,12,0],
 [0,2,10,13,10,10,13,20,28,35,46,65,104,169,90,14,0],
 [1,2,4,5,3,5,9,24,73,124,117,99,102,80,26,4,0]],
[[0,1,4,4,7,15,24,39,49,43,36,51,100,144,85,14,0],
 [0,1,5,3,3,10,14,20,29,35,46,72,112,169,88,13,0],
 [0,1,4,4,1,0,3,5,3,9,54,129,143,114,104,46,5,0]],
[[0,2,9,12,8,18,33,37,39,43,48,58,102,144,73,11,0],
 [0,1,6,7,4,7,15,21,27,40,55,74,117,167,85,13,0],
 [0,1,4,4,1,1,4,10,36,95,136,113,102,92,46,7,0]],
[[0,2,13,21,16,15,19,29,39,42,38,36,50,97,144,73,11,0],
 [0,2,10,13,10,13,15,12,14,26,42,61,105,168,91,16,0],
 [0,1,4,4,1,1,6,17,43,85,115,116,114,98,45,8,0]]]
for i,(a,curves,ticks) in enumerate(zip([1945,2234,2530,2829,3125],profiles,
    [[(46,"0"),(98,"2"),(150,"4"),(202,"6")],[(28,"0"),(114,"5"),(208,"10")],
     [(32,"0"),(169,"7.5")],[(33,"0"),(169,"7.5")],[(39,"0"),(96,"3"),(153,"6"),(210,"9")]])):
    txt(a+110,199,"指标 "+str(i+1),52,style="italic")
    x=np.linspace(0,208,300)
    for base,c,values in zip([409,452,495], [cond[0],cond[2],cond[1]],curves):
        y=base-PchipInterpolator(np.linspace(0,208,len(values)),values)(x)
        ax.fill_between(a+x,base,y,color=c,lw=0,zorder=2)
        line(a+x,y,w=4.2,z=2)
    for pos,label in ticks: txt(a+pos,521,label,46)

# J：六层偏态峰，双组共用对数刻度布局。
levels=colors(["#cf9999","#0000ff","#ff0000","#ff992d","#008000","#a0a0a0"])
for i,c in enumerate(levels):
    box(968,846+i*54,32,31,c,c,4,.4)
    txt(1041,857+i*54,["VI","V","IV","III","II","I"][i],56)
for j,(a,b) in enumerate([(180,553),(584,946)]):
    txt((a+b)/2,753,["基准组","测试组（条件甲）"][j],52)
    t=np.arange(b-a+1)
    for i,(mu,sig,amp,base,c) in enumerate(zip(
            [120,126,180,196,215,231] if not j else [114,122,189,206,221,231],
            [6,7,9,9,8,10],[97,98,95,87,93,82],[898,949,1000,1051,1102,1151],levels)):
        d=t-mu
        width=sig*(np.where(d<0,1.48,.97) if j else 1)
        h=amp*(.86*np.exp(-.5*(d/width)**2)+.14*np.exp(-abs(d)/19))
        if i==2 and not j: h+=15*np.exp(-.5*((t-126)/9)**2)
        if i>1: h+=np.maximum(0,np.exp(-.5*((d-62)/43)**2)*(6-i*.6))
        if i==1: h+=3*np.exp(-.5*((t-296)/17)**2)
        h+=np.interp(t,t[::6],rng.normal(0,1,len(t[::6])))*np.minimum(h*.16,2.4)
        y=base-np.minimum(h,base-790)
        ax.fill_between(a+t,base,y,color=c,alpha=.4,lw=0,zorder=2)
        line(a+t,y,c,3.9,2)
    line([a,b,b,a,a],[789,789,1151,1151,789],w=3.6)
    for offset in (12,44,72,110,130,198,244,290,368):
        if offset<=b-a: line([a+offset]*2,[1151,1169],w=3.5)
    for off in [44,110,130,198,290]:
        for q in range(2,10):
            x=a+off+np.log10(q)*(20 if off==110 else 60)
            if x<b: line([x,x],[1151,1159],w=3)
    line([a+49,a+153],[975+4*j]*2,w=5)
    for x in (a+49,a+153): line([x,x],[965+4*j,985+4*j])
    txt(a+133,1192,"0",46)
    txt(a+311,1192,"10⁴",46)
    txt((a+b)/2,1236,"信号强度（对数）",46)

def bracket(x1,x2,top,end1,end2,label,sz=40,shift=0):
    line([x1,x1,x2,x2],[end1,top,top,end2],w=5.5)
    txt((x1+x2)/2+shift,top-27,label,sz)
# K
kc=colors(["#bdbdbd","#dc0000"])
txt(1495,785,"阶段 Ⅳ",52)
txt(1280,1042,"完成率（%）",51,rot=90)
line([1429,1429,1663],[851,1235,1235],w=5.5)
for v in range(0,21,5):
    y=1235-19.2*v
    line([1405,1429],[y,y])
    txt(1394,y,str(v),46,ha="right")
for i,(x,y,err,pts) in enumerate([(1496,1009,18,[(1489,937),(1503,934),(1503,1009),(1475,1024),(1490,1030),(1503,1043),(1516,1030),(1475,1052)]),(1597,1148,14,[(1576,1107),(1576,1137),(1618,1129),(1576,1179),(1618,1177)])]):
    c=kc[1] if i else "black"
    box(x-31,y,62,1235-y,kc[i],c,5.5,.2 if i else 1)
    line([x,x],[y-err,y+err],c)
    for yy in (y-err,y+err): line([x-17,x+17],[yy,yy],c)
    dot(*zip(*pts),c,25)
    dot(1636,894+54*i,c if i else "#606060",24)
    txt(1656,886+54*i,["基准组","测试组"][i],51,ha="left")
txt(1655,996,"（条件甲）",46,ha="left")
bracket(1496,1597,876,912,1043,"0.0001")
line([1429,1662],[1235,1235],w=5.5)
# L：四组样本及其均值与误差。
lc=colors(["#60c5e4","#2065b5","#fac3c4","#ff4c4b"])
txt(2036,958,"标准化信号水平（×10³）",49,rot=90)
series=[
 [[.0,.22,.207],[.02,.14,.22],[.11,.5,.86],[0,.105,.295]],
 [[.08,.12,.08],[.08,.12,.08],[4.04,5.57,6.23],[1.58,1.73,3.36]],
 [[0,.42,.36],[0,.63,.88],[17.5,22.2,31.1],[6.0,8.1,18.8]]]
for i,(a,top,base,m,step,data,pvals) in enumerate(zip([2243,2659,3075],[773,770,769],[1139,1137,1135],[1,8,40],[.2,2,10],series,
    [("0.9341","0.0838","0.0771"),("0.9890","<0.0001","0.0011"),("0.9637","0.0004","0.0136")])):
    txt(a+158,706,"指标 "+str(i+6),53,style="italic")
    line([a,a,a+284],[top,base,base],w=5.6)
    for x in (a,a+142,a+284): line([x,x],[base,base+26])
    for v in np.arange(0,m+.01,step):
        y=base-v/m*(base-top)
        line([a-26,a],[y,y])
        txt(a-40,y,("%g"%v if i or v==0 else "%.1f"%v),45,ha="right")
    xs=[a+38,a+95,a+189,a+246]
    for k,(x,vals) in enumerate(zip(xs,data)):
        ys=base-np.array(vals)/m*(base-top)
        offsets=([-9,0,9] if i and k<2 else [0,-9,9] if not i and k==0 else [-9,9,0] if i and k==3 else [0]*3)
        dot(x+np.array(offsets),ys,lc[k],21,"black",4.7 if k>1 else 3.6)
        avg=ys.mean()
        err=ys.std(ddof=1)/np.sqrt(3)
        line([x,x],[avg-err,avg+err],z=3)
        for dy,w in [(0,17),(err,10),(-err,10)]: line([x-w,x+w],[avg+dy]*2,z=3)
    bracket(xs[0],xs[1],[991,1053,1017][i],[1037,1110,1100][i],[1022,1110,1100][i],pvals[0],39)
    bracket(xs[0],xs[2]-6,796,[939,983,956][i],[807,817,822][i],pvals[1],36,-7)
    bracket(xs[2]+5,xs[3]+2,796,[808,817,822][i],[993,946,931][i],pvals[2],36,23)
for k,c in enumerate(lc):
    x=2091+585*(k//2)
    y=1210+51*(k%2)
    dot(x,y,c,26,"black",4)
    txt(x+31,y,["第一类组合信号－基准组","第一类组合信号－测试组","第二类组合信号－基准组","第二类组合信号－测试组（条件甲）"][k],46,ha="left")

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

