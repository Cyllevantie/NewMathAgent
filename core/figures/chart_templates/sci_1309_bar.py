# -*- coding: utf-8 -*-
"""多组信号比较。示例数据按图估读，分布曲线与密集点云为模拟值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Wedge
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
    base = ["#000000","#0035ff","#3c559d","#7d7d7d","#85c7e4","#82a2cf","#b1d590","#f9d7a3","#f6d1d3","#ef8e9c","#43516a"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(base)))
    return base

colors = _resolve_colors()
black, blue, indigo, gray = colors[:4]
rng = np.random.default_rng(8849)
W,H=1960,2706
fig=plt.figure(figsize=(W/120,H/120))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")

def label(x,y,s,size=23,ha="center",rot=0,bold=False):
    s=s.replace("⁶","$^{6}$").replace("⁵","$^{5}$").replace("⁴","$^{4}$")
    ax.text(x,y,s,fontsize=size*.6,ha=ha,va="center",rotation=rot,
            fontweight="bold" if bold else "normal",linespacing=1.12,
            fontfamily="DejaVu Sans" if s.isascii() else "sans-serif")

def line(x,y,X,Y,w=1.35,c="k"):
    ax.plot([x,X],[y,Y],lw=w*.6,color=c,solid_capstyle="butt",zorder=1)

def arrow(x,y,X,Y):
    a=np.array([X-x,Y-y],float)
    a/=np.linalg.norm(a)
    b=np.array([-a[1],a[0]])
    p=np.array([X,Y])
    line(x,y,*(p-8*a),2.4,colors[-1])
    ax.add_patch(Polygon([p,p-13*a+5*b,p-10*a,p-13*a-5*b],fc=colors[-1],ec="none"))

for s,x,y in zip("abcdefghijklmnopqrstuvw",
 [0,770,1114,1475,0,0,340,654,965,1275,0,602,923,1621,0,0,359,1022,1398,0,359,1021,1396],
 [17]*4+[430]+[743]*5+[1114]*4+[1547]+[1879]*4+[2312]*4):
    label(x,y,s,38,"left",bold=True)

def logticks(x,y,end,loc,values):
    ticks=np.asarray(loc)
    for xx,v in zip(ticks,values):
        line(xx,y,xx,y+6)
        label(xx,y+26,"0" if v==0 and min(values)<0 else "$"+("−" if v<0 else "")+"10^{"+str(abs(v))+"}$",22)
    extended=[ticks[0]-(ticks[1]-ticks[0]),*ticks,ticks[-1]+ticks[-1]-ticks[-2]]
    for a,b in zip(extended,extended[1:]):
        for xx in a+np.log10(np.arange(2,10))*(b-a):
            if x<xx<end:
                line(xx,y,xx,y+3)

def cloud(x,y,w,title,ratio,bottom=False):
    h=247
    label(x+w/2,y-22,title,23 if bottom else 25)
    ax.add_patch(Rectangle((x,y),w,h,fill=False,lw=.95))
    for center,spread,count in [(.35,.068,3900),(.65,.034,1800),(.24,.16,660),(.54,.064,510)]:
        if bottom:
            center+=.005
            count=int(count*1.65)
        t=rng.normal(center,spread,count)
        u=rng.standard_t(5,count)*(.019+.012*(t>.28))*(1.15 if bottom else .8)
        u+=.438+.028*(t>.44)
        u+=rng.choice([0,.08],size=count,p=[.94,.06])
        keep=(t>0)&(t<1)&(u>0)&(u<1)
        ax.scatter(x+w*t[keep],y+h*u[keep],s=.27,c=[black],lw=0,marker="s")
    gx=x+w*(.453 if bottom else .54)
    gy=y+(33 if bottom else 52)
    ax.add_patch(Rectangle((gx,gy),x+w-gx-3,108 if bottom else 95,fill=False,lw=.94))
    label((gx+x+w)/2,gy-15,ratio,22)
    start=1 if bottom else 0
    logticks(x,y+h,x+w,x+w*np.linspace(.105 if bottom else .083,.91,6-start),range(start,6))
    dy=50 if bottom else 55.5
    for i in range(5):
        yy=y+22+i*dy
        line(x-8,yy,x,yy)
        label(x-17,yy,"$10^{"+str(5-i)+"}$",22,"right")
        for j in range(2,10):
            yt=yy-dy*np.log10(j)
            if yt>y: line(x-4,yt,x,yt)
cloud(111,68,277,"对照组","12.1")
cloud(459,68,277,"实验组","17.2")
label(30,244,"信号 04－通道 01",25,rot=90)
arrow(30,164,30,67)
label(109,381,"信号 03－02",23,"left")
arrow(256,382,737,382)
cloud(1019,1180,248,"处理 01","13.2",True)
cloud(1339,1180,248,"处理 02","18.9",True)
label(1304,1116,"系统 02 · 联合工况",25)
line(1132,1139,1476,1139)
label(939,1362,"信号 04－通道 03",24,rot=90)
arrow(939,1287,939,1180)
label(1017,1493,"信号 03－04",23,"left")
arrow(1166,1494,1587,1494)

# 点的纵坐标及误差线按原图标尺估读。
def dots(x,y,top,step,title,groups,means,sig=None,mode=0,width=180):
    h=269
    line(x,y,x,y-h)
    line(x,y,x+width,y)
    for i in range(0,top+1,step):
        yy=y-h*i/top
        line(x-11,yy,x,yy)
        label(x-21,yy,str(i),22,"right")
    label(x-(96 if top==100 or top==25 else 75),y-h/2,title,24,rot=90)
    labs=[("对照","实验"),("处理 01","处理 02"),("状态＋","状态－")][min(mode,2)]
    centers=[x+width*.285,x+width*.715]
    if mode>=2:
        for a,b in zip(*groups):
            line(centers[0],a,centers[1],b)
    for center,ys,c,lab,stats in zip(centers,groups,[black,blue],labs,means):
        line(center,y,center,y+11)
        label(center,y+31,lab,20 if mode else 22)
        if stats:
            m,d=stats
            line(center-26,m,center+26,m)
            line(center,m-d,center,m+d)
            for yy in [m-d,m+d]: line(center-13,yy,center+13,yy)
        if mode>=2:
            xs=np.zeros(len(ys))
        elif len(ys)<=4:
            xs=np.linspace(-16,16,len(ys)) if np.ptp(ys)<5 else np.zeros(len(ys))
        else:
            xs=np.array([0,-17,17,-9,9,0,17,-17][:len(ys)])
            if len(ys)==6: xs=np.array([-17,17,-11,11,-17,17])
        if mode<2 and len(ys)>4:
            for k,yy in enumerate(ys):
                choices=[xs[k],0,-17,17,-9,9,-23,23,-12,12]
                xs[k]=max(choices,key=lambda dx:min([16]+[np.hypot(dx-xs[j],yy-ys[j]) for j in range(k)]))
        ax.scatter(center+xs,ys,s=96,fc=[c],ec="k",lw=.8,zorder=2)
    if sig:
        yy,txt=sig
        line(centers[0],yy,centers[1],yy,1.5)
        label(x+width/2,yy-17,txt,20 if txt=="不显著" else 29)
    if mode:
        line(x+24,y+51,x+width-24,y+51)
        label(x+width/2,y+79,["","系统 02 · 联合工况","系统 01","系统 02 · 复合状态"][mode],21)

pct="信号 03 占比（%）\n（限定信号 04）"
combo="指标 01、02、04、05\n联合计数（×10⁶）"
dots(896,316,30,10,pct,[[172,186,180,208,186,226,222],[131,141,132,164,157,137,154]],[(197,8),(145,5)],(65,"**"))
dots(1251,316,100,20,"信号 06 占比（%）\n（限定信号 04、03）",[[84,75,78,83,82,118,134],[73,69,75,74,78,117,72]],[(94,8),(80,6)],(37,"不显著"))
dots(1611,316,100,20,"信号 07 占比（%）\n（限定信号 04、03）",[[112,100,158,127,134,153,164],[112,108,120,132,134,129]],[(135,9),(121,6)],(68,"不显著"))
for i,(x,top,step,exp,g1,g2,m1,m2,yy) in enumerate([
    (120,15,5,4,[1023,1007,997,977,967,1023,1024,1026],[810,926,939,974,975,939,1004]),
    (433,5,1,6,[983,1005,1011,1010,1003,1020,1024],[822,832,992,989,1014,1009,892]),
    (746,6,2,5,[978,1009,1009,1004,999,1015,1025],[810,826,986,978,1017,1010,887]),
    (1057,4,1,6,[1011,1001,988,1021,1000,1020,1016],[818,973,970,1005,999,866,914]),
    (1367,4,1,6,[1029,1031,1016,1006,1027,1029,1032],[780,1022,1017,1006,1021,902,1013])
][j]+[( (1003,9),(938,24),778),((1007,5),(936,32),790),((1009,5),(931,33),778),((1008,6),(935,27),786),((1024,5),(966,35),749)][j] for j in range(5)):
    dots(x,1033,top,step,f"指标 {i+1:02} 计数（×10"+str(exp).translate(str.maketrans("456","⁴⁵⁶"))+"）",[g1,g2],[m1,m2],(yy,"*" if i!=4 else "不显著"))
dots(715,1430,4,1,combo,[[1360,1354,1413,1398,1421,1417,1371],[1188,1299,1302,1357,1349,1283,1313]],[(1391,11),(1299,21)],(1156,"**"))
dots(1746,1428,30,10,pct,[[1307,1341,1356,1341,1361,1378,1376],[1247,1259,1259,1240,1270,1268,1329]],[(1351,9),(1259,9)],(1208,"****"),1)
dots(102,2182,10,2,"指标 01 计数（×10⁴）",[[2075,2130,2141,2141,2141,2134,2140,2159],[1962,2066,2065,2085,2085,1986,2036]],[(2131,10),(2041,18)],(1930,"**"),1)
dots(1145,2180,25,5,combo,[[2054,2153,2171,2138,2180,2164,2180],[1956,2110,2119,2087,2083,2045,2130]],[(2149,17),(2075,22)],(1925,"*"),1)
power="指标 01（$2^{-ΔΔT}$）"
dots(1484,2180,4,1,power,[[2112]*3,[2006,2053,2080]],[(2112,0),(2046,21)],(1974,"*"),width=168)
dots(102,2614,4,1,power,[[2546]*4,[2378,2402,2438,2462]],[(2546,0),(2420,19)],(2346,"***"),1)
dots(1145,2611,4,1,"指标 01 计数（×10⁴）",[[2510,2560,2582,2592,2606,2607],[2405,2422,2482,2526,2577,2604]],[None,None],(2373,"*"),2)
dots(1483,2611,3,1,"指标 01 计数（×10³）",[[2578,2582,2588,2589,2604,2609],[2372,2365,2408,2413,2517,2546]],[None,None],(2333,"**"),3)

def pies(cx,cy,values,muted=False):
    palette=["#94c4e2","#87a1ca","#b8d297","#f0d7a7","#ebcdd0","#db9d9c"] if muted and isinstance(colors,list) and colors[0]=="#000000" else colors[4:10]
    edge="#575757" if muted else "k"
    angle=-90
    for i,v in enumerate(values):
        end=angle-3.6*v
        ax.add_patch(Wedge((cx,cy),121,end,angle,fc=palette[i],ec=edge,lw=.82 if muted else 1))
        a=np.deg2rad((angle+end)/2)
        d=81 if muted and i==3 else 69 if v>9 else 101
        if v<1:
            line(cx,cy-121,cx+50,cy-130 if muted else cy-146)
            label(cx+52,cy-(129 if muted else 145),f"{v:.2f}",22,"left")
        else:
            label(cx+d*np.cos(a)+(7 if muted and i==3 else 0),cy+d*np.sin(a),f"{v:.2f}",19 if muted and i in (3,4) else 21 if v<9 else 22,rot=-(angle+end)/2 if i==4 or (muted and i==3) else 0)
        angle=end
for row,(centers,cy,vals) in enumerate([
    ((121.5,369),1293,[[17.31,28.91,32.88,18.05,2.62,.23],[7.28,21.84,34.39,31.58,4.53,.38]]),
    ((490,755),2072,[[11.7,32.25,42.43,10.55,2.74,.33],[13.10,29.48,43.04,11.06,3.11,.21]])]):
    for i,cx in enumerate(centers):
        pies(cx,cy,vals[i],bool(row))
        label(cx,cy-153,[["对照","实验"],["处理 01","处理 02"]][row][i],24)
    for i in range(5):
        label(centers[-1]+128 if not row else 895,cy-77+i*25,f"指标{i+1:02}",19,"left")
    for i,c in enumerate(colors[4:10]):
        x=126+49.5*i+375*row
        ax.add_patch(Rectangle((x-16,cy+136),33,34,fc=c,ec="k",lw=.85))
        label(x,cy+153,str(i),22)
label(645,1881,"系统 02 · 联合工况",24)
line(466,1898,808,1898)

# 各通道曲线由非对称峰叠加，峰参数依次为位置、左宽、右宽、相对高度。
profiles=[
 [[(164,30,21,1),(120,38,22,.30)],[(154,32,24,1),(92,42,32,.24)],[(145,34,22,1),(92,44,32,.22)]],
 [[(139,29,26,1),(100,33,18,.14)],[(125,20,25,1),(164,24,21,.31)],[(95,16,12,1),(71,21,15,.28)]],
 [[(128,18,16,1),(97,33,15,.33)],[(125,19,17,1)],[(93,17,12,1),(72,23,10,.33)]],
 [[(144,20,28,1),(116,27,20,.15)],[(141,16,16,1),(176,23,13,.33)],[(86,14,12,1),(66,19,17,.24)]],
 [[(115,17,19,1),(155,16,14,.8),(90,29,19,.26)],[(115,21,14,1),(155,14,13,.43)],[(107,17,12,1),(77,22,13,.20)]],
 [[(144,21,16,1),(100,38,16,.35)],[(105,6,8,.9),(133,20,18,1),(92,28,12,.19)],[(125,30,20,1),(76,31,22,.31)]],
 [[(177,20,22,1),(135,36,18,.34)],[(180,14,20,1),(130,42,19,.28)],[(72,13,12,1),(49,20,12,.28)]],
 [[(134,19,28,1),(100,23,21,.23)],[(125,20,19,1),(156,16,17,.50)],[(115,25,20,1),(75,31,18,.28)]],
 [[(142,19,25,1),(112,21,15,.32)],[(140,20,30,1)],[(101,15,12,1),(74,15,18,.23)]],
 [[(122,18,14,1),(87,18,17,.43)],[(115,21,14,1),(79,18,14,.35)],[(111,17,16,1)]],
 [[(91,17,18,1)],[(94,18,18,1)],[(92,14,17,1)]],
 [[(92,15,17,1),(146,23,27,.16),(197,14,12,.22)],[(47,13,18,1),(86,22,20,.75)],[(90,15,17,1)]]
]
def curves(x,end,y,j):
    t=np.arange(end-x+1)
    heights=[(82,79,84),(76,82,87),(89,88,87),(88,90,92),(87,90,89),(62,54,72),(46,58,90),(39,45,80),(59,52,88),(62,75,52),(89,79,91),(57,41,93)][j]
    for k,(peaks,c) in enumerate(zip(profiles[j],[indigo,black,gray])):
        base=y+100+49*k
        z=sum(a*np.exp(-.5*((t-p)/np.where(t<p,l,r))**2) for p,l,r,a in peaks)
        xp=t[::5]
        z*=np.interp(t,xp,rng.normal(1,.075 if j<5 else .14,len(xp)))
        z=np.convolve(z,[.12,.23,.3,.23,.12],"same")
        z=z/z.max()*heights[k]
        if j in (0,1,2,4,5,6):
            z+=np.exp(-.5*(t/1.5)**2)*([95,73,95,6,96,94,12][j] if k==0 else (94 if j in (0,4,5) else 30))
        ax.fill_between(t+x,base,base-z,color=c,lw=.52,zorder=1)
    ax.add_patch(Rectangle((x,y),end-x,198,fill=False,lw=.8,zorder=2))

for row,(y,edges,ticks) in enumerate([
    (433,[57,360,663,966,1267,1570],[[60,163,264],[388,449,509,553,633],[672,718,773,828,883,938],[975,1035,1102,1171,1239],[1275,1333,1401,1470,1538]]),
    (1569,[53,354,663,970,1273,1570],[[55,142,229,315],[388,453,520,588],[670,730,817,900],[1018,1094,1167,1241],[1280,1338,1406,1473,1540]])]):
    for i,(x,end,loc) in enumerate(zip(edges,edges[1:],ticks)):
        curves(x,end,y,5*row+i)
        start=int(i==1 or (row and i==3))
        logticks(x,y+198,end,loc,range(start,start+len(loc)))
        label(x,y+261,f"指标 {i+1:02}－通道 {i+5+row:02}",21,"left")
        arrow(x+165,y+262,end-8,y+262)
    for k,lab in enumerate([["实验组","对照组","背景"],["处理 02","处理 01","背景"]][row]):
        label(1581,y+87+49*k,lab,25,"left")
line(53,1565,1570,1565)
label(836,1545,"系统 02 · 联合工况",24)
for i,x in enumerate([381,654]):
    curves(x,x+273,2354,10+i)
    label(x+135,2334,["系统 01","系统 02 · 复合状态"][i],23)
    logticks(x,2552,x+273,[x+7,x+89,x+169,x+242],[-3,0,3,4])
label(378,2625,"指标 01－通道 11",23,"left")
arrow(572,2625,926,2625)
for i,c in enumerate([indigo,black,gray]):
    x=436+173*i
    ax.add_patch(Rectangle((x,2671),24,24,fc=c))
    label(x+36,2683,["状态－组","状态＋组","背景"][i],21,"left")

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


