# -*- coding: utf-8 -*-
"""双工况时点变化。全部示例数值按参考图估读，密集分布由固定随机种子生成。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, Polygon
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

rng = np.random.default_rng(8509)
base = ["#fc6969","#0787ff","#8900ff","#bbbabc","#88cbee","#cb6777","#ddce77","#332184","#a64593","#ff847e","#009dff","#ee702c","#e6b62e"]
name = os.getenv("NMA_FIG_CMAP","").strip()
cmap = plt.get_cmap(name or "bwr")
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    base = [pal[i%len(pal)] for i in range(len(base))]
elif name:
    base = cmap(np.linspace(.05,.95,len(base)))
W,H = 2897,2748
fig = plt.figure(figsize=(W/240,H/240),dpi=240)
ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()

def text(x,y,t,size=30,bold=False,ha="center",rot=0):
    ax.text(x,y,t,fontsize=size*.3,weight="bold" if bold else "normal",ha=ha,va="center",rotation=rot,zorder=10)
def line(points,width=2,color="black",**kw):
    ax.plot(*zip(*points),color=color,lw=width*.3,solid_capstyle="butt",**kw)
def box(x,y,w,h,c,edge="none",lw=1,z=1):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=.3*lw,zorder=z))
def oval(x,y,w,h,c,edge="black",lw=1,z=3):
    ax.add_patch(Ellipse((x,y),w,h,fc=c,ec=edge,lw=.3*lw,zorder=z))

for x,y,l in [(30,29,"A"),(1449,29,"B"),(29,1087,"C"),(1541,1087,"D"),(25,2085,"E")]:
    text(x,y,l,59,True)

def machine(x,y,s):
    def path(pts,w,c):
        line([(x+a*s,y+b*s) for a,b in pts],w*s,c,solid_joinstyle="round",zorder=3)
    def disk(a,b,w,c):
        oval(x+a*s,y+b*s,w*s,w*s,c,"#333333",.6)
    def shape(pts,c):
        ax.add_patch(Polygon([(x+a*s,y+b*s) for a,b in pts],fc=c,ec="#333333",lw=.15,zorder=4))
    disk(94,115,47,"#626262")
    for pts,w in [([(18,144),(122,144)],4), ([(24,145),(39,118),(17,71)],6), ([(0,70),(27,70)],4), ([(113,145),(82,54),(108,49)],5), ([(40,116),(89,75)],8), ([(45,119),(103,114)],23)]:
        path(pts,w,"#262626")
    disk(45,119,17,"#111111")
    shape([(34,43),(65,59),(50,82),(48,101),(38,98),(44,75),(50,66),(30,63)],"#dfdfdf")
    shape([(15,41),(26,32),(56,18),(68,16),(76,40),(45,50),(42,56)],"#949494")
    shape([(64,19),(68,8),(86,8),(87,20),(81,27),(73,24),(70,27)],"#dedede")
    shape([(66,15),(68,6),(74,1),(81,1),(88,7),(88,13),(80,11),(75,16),(73,13)],"#717171")
    shape([(59,43),(70,41),(75,45),(108,43),(110,49),(71,53)],"#dedede")
    shape([(14,39),(27,42),(42,48),(56,55),(49,65),(41,63),(43,74),(30,79),(11,55)],"#0b0b0b")
    shape([(30,78),(42,73),(47,78),(46,120),(38,122)],"#eeeeee")
    shape([(37,121),(46,121),(62,128),(60,132),(37,132)],"black")

def vial(x,y):
    oval(x,y+110,20,20,"#eeeeee","#777777")
    box(x-10,y+22,20,89,"#eeeeee","#777777",1,4)
    oval(x,y+109,17,18,base[12],"none",z=5)
    box(x-8.5,y+92,17,17,base[12],z=5)
    oval(x,y+92,17,4,"#ffdf7c","#bf912c",.6,6)
    box(x-7,y+27,3,80,"#ffffff66",z=6)
    oval(x,y+26,25,6,base[11],"#963110",1,6)
    box(x-11.5,y+4,23,21,base[11],"#963110",1,6)
    for a in range(-9,11,3):
        line([(x+a,y+7),(x+a,y+22)],1,"#b94e1d",zorder=7)
    oval(x,y+4,23,6,base[11],"#983417",1,7)

groups=["中等强度持续运行","高强度间歇运行"]
for j,b in enumerate((345,857)):
    machine(323-12*j,134+497*j,1+.1*j)
    text(977,b-318+8*j,groups[j]+("（甲组）" if not j else "（乙组）"),33,True)
    text(381,311+512*j,groups[j],30,True)
    text(381,347+512*j,["（甲组）","（乙组）"][j],30,True)
    text(381,391+512*j,f"（样本量 {9+j}）",29)
    line([(652,b-288),(652,b),(1308,b)],2.5)
    for dy,l in [(162,"100%"),(287,"200%")]:
        line([(636,b-dy),(652,b-dy)])
        text(632,b-dy,l,30,ha="right")
    for x,l in zip([652,802 if j else 975,1226],["基线","+0时","+3时"]):
        line([(x,b),(x,b+16)])
        text(x,b+30,l,30)
        vial(x,b+46+6*j)
    if j:
        for i,h in enumerate([281,257,236,226,209,196]):
            box(672+23.2*i,b-h,13.5,h,base[3],"#4b4b4b")
        text(934,708,"6次 × 30秒",32)
        text(934,749,"最大负荷",32)
    else:
        box(652,280,323,64,base[3],"black",2.2)
        text(812,246,"持续运行90分钟",32)

# 57列分属两组，每组各三个时点。以簇均值和列偏移量构造行内相关性。
left,right=1619,2709
for i,(a,b) in enumerate([(left,2134),(2134,right)]):
    text((a+b)/2,25,groups[i],33,True)
    box(a,87,b-a,32,base[7+i])
    for k in range(3):
        box(a+k*(b-a)/3,50,(b-a)/3,31,base[4+k])
profiles=[
[0,0,.15,.2,-.1,.1],[0,.05,-.1,-.1,.2,-.2],[0,.3,-.12,-.34,.42,-.27],
[0,.42,-.12,-.3,.57,-.42],[0,0,.1,-.15,.23,.02],[-.1,.12,.1,-.44,.7,-.06],
[0,.05,.05,-.18,.43,-.23],[0,0,0,-.08,.13,-.05],[.26,-.1,-.07,-.14,.55,-.34],
[.16,-.02,.05,-.23,.48,-.24],[0,0,.08,-.19,.57,-.2]]
bounds=[0,34,54,139,260,347,405,485,530,666,732,851]
blocks=[]
for i,p in enumerate(profiles):
    n=bounds[i+1]-bounds[i]
    mu=np.repeat(np.array(p,float),[9]*3+[10]*3)+rng.normal(0,.18,57)
    if i in (2,3):
        mu[[1,2,12,24,25,36,38,52,53]]+=.46
        mu[[6,7,21,33,51]]-=.48
    if i==6:
        mu[40]=1.6
        mu[50]=-2.6
        mu[53]=-1.0
    if i in (8,9,10):
        mu[[3,13,54]]-=.7
        mu[[5,8,38,42]]+=.74
    noise=.58 if i in (0,1,4,7) else .29
    blocks.append(mu+rng.normal(0,noise,(n,57))+rng.normal(0,.13,(n,1)))
matrix=np.vstack(blocks)
ax.imshow(matrix,extent=(left,right,980,129),aspect="auto",interpolation="nearest",vmin=-3.12,vmax=3.12,cmap=cmap)
box(1616,126,1098,857,"none","black",4.5)
def tree(a,b,x):
    if b-a<2:
        return 1615,129+a
    mid=a+int(np.clip(round((b-a)*rng.uniform(.20,.80)),1,b-a-1))
    children=[tree(u,v,x+(1615-x)*rng.uniform(.035,.19)) for u,v in [(a,mid),(mid,b)]]
    (u,y),(v,z)=children
    line([(u,y),(x,y),(x,z),(v,z)],1.9)
    return x,(y+z)/2
tree(0,851,1455)
ax.imshow(np.linspace(1,0,256)[:,None],extent=(2721,2740,403,128),cmap=cmap,aspect="auto")
for i in range(5):
    text(2746,164+i*51,str(4-i*2),18,True,"left")
for y,t in [(133,"运行强度"),(235,"采集时点")]:
    text(2774,y,t,21,True,"left")
for y,k,t in [(146,7,"甲组"),(179,8,"乙组"),(248,4,"基线"),(281,5,"0时"),(313,6,"3时")]:
    box(2775,y,30,30,base[k])
    text(2810,y+15,t,21,True,"left")

# 散点图注释按指标编号跨面板对应
labels_c=[
(707,1241,1,764,1224,7),(907,1234,2,974,1220,4),(717,1335,0,770,1310,8),
(831,1356,2,885,1326,9),(629,1375,1,543,1341,10),(960,1352,0,1040,1352,11),
(1346,1399,0,1319,1350,12),(962,1432,0,1042,1432,13),(549,1484,0,521,1411,14),
(453,1484,0,450,1446,15),(977,1559,0,1060,1559,16),(915,1575,0,975,1615,17),
(383,1612,0,387,1650,18),(592,1625,1,509,1654,19),(600,1678,1,518,1695,20),
(605,1705,1,521,1747,21),(678,1731,2,644,1773,22),(706,1723,0,760,1762,23),
(770,1693,2,843,1719,24),(1001,1789,2,1084,1789,3)]
labels_d=[
(2139,1222,1,2220,1222,6),(2100,1343,1,2175,1318,8),(2107,1354,1,2190,1362,7),
(1992,1429,1,2073,1429,5),(2136,1475,2,2207,1459,25),(2003,1502,1,1925,1469,26),
(1984,1509,1,1907,1531,14),(2127,1536,0,2208,1536,27),(2117,1546,0,2184,1581,28),
(2562,1579,0,2642,1579,12),(1940,1682,1,1863,1658,29),(1973,1659,1,2053,1659,30),
(1959,1743,1,1882,1724,20),(1922,1762,1,1852,1774,22),(1957,1760,1,2039,1761,21),
(1919,1825,1,1846,1825,31)]
def point(x,y,k):
    oval(x,y,21,21,base[k],"black",1.65,6)
for j,(l,r,t,b,x0,y0,dx,dy) in enumerate([(321,1375,1154,1859,598,1545,111,156.75),(1716,2762,1155,1855,1977,1622,130.8,116.65)]):
    box(l,t,r-l,b-t,"none","black",3.5)
    for pts in [[(x0,t),(x0,b)],[(l,y0),(r,y0)]]:
        line(pts,3.4,ls=(0,(.01,2.1)),dash_capstyle="round")
    text((l+r)/2,1110,groups[1-j],53)
    for k in range(-2,7,2):
        x=x0+k*dx
        line([(x,b),(x,b+28)],3.5)
        text(x,b+65,str(k),51)
    for k in range(-2,5 if j else 3,2 if j else 1):
        y=y0-dy*k
        line([(l-28,y),(l,y)],3.5)
        text(l-37,y,str(k),51,ha="right")
    text((l+r)/2,1979,"即刻与基线的对数倍数变化",44)
    text(l-151,(t+b)/2,"3小时与基线的对数倍数变化",44,rot=90)
    box(r-139,t+5,132,123,"#f8f8f8","black",2)
    for i,s in enumerate(["0时","3时","两者"]):
        oval(r-113,t+25+i*40,28,28,base[i])
        text(r-57,t+25+i*40,s,32)
    if not j:
        for n,mx,my,sx,sy,k in [(30,758,1407,79,41,2),(18,785,1419,63,42,0),(14,613,1460,31,39,1),(10,531,1557,21,41,0),(7,617,1669,20,34,1),(360,707,1545,47,46,0),(44,746,1643,38,38,0)]:
            for x,y in rng.normal([mx,my],[sx,sy],(n,2)):
                if k==0 and 585<x<623: x=623+rng.random()*25
                if 1325<y<1710: point(x,y,k)
        for x,y in [(905,1499),(952,1551),(897,1588),(841,1575),(857,1595),(823,1406)]:
            point(x,y,0)
    else:
        for x,y,k in [(1982,1498,1),(2037,1492,1),(2094,1491,1),(2049,1538,1),(2007,1563,1),(2000,1557,1),(2046,1589,0),(2069,1600,0),(2102,1546,0)]:
            point(x,y,k)
    for x,y,k,u,v,num in (labels_d if j else labels_c):
        line([(x,y),(u+np.sign(x-u)*min(43,abs(x-u)),v)],1.7,zorder=5)
        point(x,y,k)
        text(u,v,f"指标{num:02d}",26)

# 每项依次给出坐标位置、上下限、刻度间隔、均值、误差及比较跨度。
series=[
(112,445,2180,2680,-1,3,1,[[.03,.27,.32],[-.1,1.92,.58]],[[.34,.28,.3],[.2,.35,.48]],1),
(614,949,2177,2679,-1,2,.5,[[-.13,-.04,-.27],[-.17,1.32,-.45]],[[.21,.30,.25],[.16,.29,.21]],1),
(1117,1450,2178,2678,-2,6,2,[[.04,.5,-.66],[.6,4.23,-.95]],[[.53,.3,.3],[.2,.6,.2]],1),
(1586,1918,2180,2678,-2,3,1,[[-.98,-.52,.31],[-.98,1.8,1.01]],[[.36,.36,.46],[.3,.23,.31]],1),
(2085,2419,2178,2680,-1,2,.5,[[-.26,-.15,1.39],[-.26,-.11,-.29]],[[.12,.12,.21],[.12,.12,.21]],2),
(2563,2892,2187,2681,-2,4,1,[[-.96,.31,2.47],[-.75,-.64,-.72]],[[.33,.76,.43],[.37,.36,.44]],2)]
text(23,2422,"标准化丰度",41,rot=90)
for i,(l,r,t,b,lo,hi,step,means,errors,span) in enumerate(series):
    text((l+r)/2,2119,f"指标{i+1:02d}",50)
    line([(l,t),(l,b),(r,b)],2.3)
    def ordinate(value):
        return b-(value-lo)/(hi-lo)*(b-t)
    for value in np.arange(lo,hi+.01,step):
        y=ordinate(value)
        line([(l-20,y),(l,y)],2.1)
        text(l-27,y,f"{value:.1f}" if step==.5 else str(int(value)),36,ha="right")
    xs=l+np.array([.2,.5,.8])*(r-l)
    for x,s in zip(xs,["基线","0时","3时"]):
        line([(x,b),(x,b+20)],2)
        text(x,b+46,s,34)
    for k in range(2):
        ys=ordinate(np.array(means[k]))
        line(list(zip(xs,ys)),2.3)
        for x,y,e in zip(xs,ys,errors[k]):
            h=e*(b-t)/(hi-lo)
            line([(x,y-h),(x,y+h)],1.4,"#444444")
            for q in [y-h,y+h]:
                line([(x-6,q),(x+6,q)],1.4,"#444444")
            oval(x,y,25,25,base[9+k],"black",1.2,6+k)
    line([(xs[0]-1,t+306),(xs[0]-1,t+36),(xs[span]+1,t+36),(xs[span]+1,t+52)],2.2)
    text((xs[0]+xs[span])/2,t+22,"*"*[1,1,2,2,3,1][i],46,True)
for i,label in enumerate(["乙组","甲组"]):
    oval(374,2197+47*i,29,29,base[10-i])
    text(441,2197+47*i,label,39)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

