# -*- coding: utf-8 -*-
"""分组状态变化、构成比与关联分析。曲线及散点由参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Wedge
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

def _resolve_colors():
    base = ["#3e59b4","#fc3339","#00896b","#1b65ae","#862d70","#0070bc","#ff0000","#cc00cc","#000000","#999999","#2f5494","#800000","#8d9ba7","#ff5100"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i%len(p)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(base)))
    return base

colors = _resolve_colors()
W,H = 2125,1726
u = .36
fig = plt.figure(figsize=(W*u/72,H*u/72))
ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
rng = np.random.default_rng(8636)
def txt(x,y,s,ha="center",size=20,color="black",**kwargs):
    ax.text(x,y,str(s),ha=ha,va="center",fontsize=size*u,color=color,**kwargs)
def line(x,y,a,b,c="black",w=2.2):
    ax.plot([x,a],[y,b],color=c,lw=w*u,solid_capstyle="butt")
def box(x,y,w,h,c):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor="black",lw=2*u))
def dot(x,y,r,c,w=.95):
    ax.add_patch(Circle((x,y),r,facecolor=c,edgecolor="black",lw=w*u))
for x,y,label in [(10,12,"a"),(1689,12,"b"),(10,1100,"c"),(645,1100,"d"),(1265,1100,"e")]:
    txt(x,y,label,size=33,fontweight="bold",fontfamily="DejaVu Sans")

# 每组的折点为（月数，剩余比例），按样本量估计折点之间的阶梯密度。
curves = [
([(0,1),(.6,.99),(1.3,.96),(1.8,.85),(3.4,.73),(4.3,.69),(5.7,.56),(7,.48),(9,.38),(10,.36),(12,.28),(14,.22),(15.5,.18),(16.8,.11),(18.8,.11)],
 [(0,1),(.7,.99),(1.1,.91),(1.8,.75),(2.5,.65),(4,.59),(5,.46),(6.8,.31),(8,.27),(9.5,.26),(11,.22),(12.6,.17),(13.4,.11),(15.6,.075),(33.5,.075)]),
([(0,1),(1,.985),(2.5,.9),(5,.79),(7,.73),(8.8,.69),(9.2,.66),(12,.58),(14,.56),(16,.53),(17.3,.48),(20,.445),(21.5,.40),(23.6,.36),(26.7,.32),(28.9,.215),(32.9,0)],
 [(0,1),(1.1,.98),(2.2,.89),(4,.83),(5,.75),(6,.73),(7,.65),(8.2,.58),(9.7,.57),(11.1,.51),(12,.45),(13,.4),(15.5,.345),(17.2,.32),(21.9,.29),(42,.29)]),
([(0,1),(.9,.98),(1.5,.86),(2.4,.83),(4.1,.68),(4.8,.65),(6.2,.47),(7.4,.4),(9,.38),(10,.36),(11.3,.28),(12.7,.27),(14.3,.17),(16.5,.125),(33.4,.125)],
 [(0,1),(1,.93),(1.6,.59),(2.2,.54),(2.9,.47),(4.1,.4),(5.2,.33),(5.8,.215),(6.8,.13),(15.6,0)]),
([(0,1),(1.3,.96),(3.8,.94),(5.1,.82),(7,.76),(9,.71),(10.3,.65),(12.5,.55),(15,.53),(17,.465),(19.6,.435),(20.5,.418),(28.9,.315),(32.9,.157),(42,.157)],
 [(0,1),(1.9,.93),(2.5,.83),(3,.76),(4.6,.76),(5.8,.62),(6.6,.62),(7.8,.48),(9.6,.38),(11,.355),(13.4,.305),(15,.19),(17.2,.14),(20.6,0)])]
counts = [
([317,121,39,2,0,0,0,0],[119,40,11,1,1,1,0,0]),
([320,242,169,71,21,2,0,0],[119,84,46,14,5,1,1,1]),
([102,37,13,2,0,0,0,0],[42,9,1,0,0,0,0,0]),
([103,80,56,22,8,3,1,1],[42,26,14,1,0,0,0,0])]
stats=[("7.0","4.8","= 0.002","1.60","1.24–2.07"),("16.7","11.1","= 0.014","1.55","1.18–2.05"),("5.7","2.7","< 0.0001","2.07","1.35–3.17"),("16.6","7.6","< 0.0001","2.24","1.42–3.54")]
def survival(i,x,t,r,b,ty,ry):
    X=lambda m:x+(r-x)*m/42
    Y=lambda p:b-(b-t)*p
    line(x,t,x,b)
    line(x,b,r,b)
    for k in range(6):
        y=Y(k/5)
        line(x-15,y,x,y)
        txt(x-20,y,k/5 if k else 0,"right")
    for k in range(8):
        xx=X(k*6)
        line(xx,b,xx,b+15)
        txt(xx,b+30,k*6)
        for j in range(2):
            txt(xx,ry+26+j*22,counts[i][j][k])
    txt(x-74,(b+t)/2,f"状态{i%2+1}保持概率",rotation=90)
    txt((x+r)/2,b+57,"时间（月）")
    txt(x-28,ry,"在险样本数","left")
    h=x+83 if i%2==0 else x+116
    s=stats[i]
    for dx,v in [(0,f"指标{i//2+1}"),(92,"数量"),(156,f"状态{i%2+1}中位时长（月）")]:
        txt(h+dx,ty,v,"left",19)
    txt(h,ty+76,"对数秩检验 P "+s[2],"left")
    txt(h,ty+101,f"多因素风险比 {s[3]}（95% 区间 {s[4]}）","left",18.5)
    for j,points in enumerate(curves[i]):
        c=colors[j]
        y=ty+24+j*25
        line(h-22,y,h-7,y,c,3.3)
        line(x-40,ry+26+j*22,x-25,ry+26+j*22,c,3.3)
        for dx,v in [(0,["甲组","乙组"][j]),(92,counts[i][j][0]),(156,s[j])]:
            txt(h+dx,y,v,"left")
        ts=[0]; ps=[1]
        for (a,p),(z,q) in zip(points,points[1:]):
            n=max(1,round((p-q)*counts[i][j][0]*(1-.043*a))) if z-a<3 else 1
            ts.extend(sorted(rng.uniform(a,z,n-1))+[z])
            ps.extend(np.linspace(p,q,n+1)[1:])
        ax.step(X(np.array(ts)),Y(np.array(ps)),where="post",lw=4.3*u,c=c,solid_capstyle="butt",zorder=1.8)
        end=ts[-1] if ps[-1]>0 else ts[-2]
        marks=list(rng.uniform(.8,min(end,28 if i%2 else 16),[[114,37],[130,45],[39,7],[51,7]][i][j]))
        marks+= [[(18.3,18.8),(15,33.5)],[(30.2,),(42,)],[(19,33.4),(8.5,9)],[(30.1,42),(17.5,)]][i][j]
        for m in marks:
            yy=Y(ps[np.searchsorted(ts,m,"right")-1])
            line(X(m),yy-5,X(m),yy+5,c,1.65)
            line(X(m)-5,yy,X(m)+5,yy,c,1.65)
for i,spec in enumerate([(93,51,543,328,20,400),(685,35,1140,324,20,400),(94,538,553,852,538,925),(686,546,1138,856,538,927)]):
    survival(i,*spec)

def bars(x,t,r,b,values,palette,title,significance):
    line(x,t,x,b)
    line(x,b,r,b)
    for pct in range(0,101,20):
        y=b-(b-t)*pct/100
        line(x-6,y,x,y)
        txt(x-11,y,pct,"right")
    txt(x-66,(t+b)/2,title,rotation=90)
    txt((x+r)/2,t-26,significance)
    spacing=(r-x)/len(values)
    for j,row in enumerate(values):
        center=x+spacing*(j+.5)
        y=b
        for k,v in enumerate(row):
            height=(b-t)*v/100
            box(center-spacing*5/12,y-height,spacing*5/6,height,colors[palette[k]])
            txt(center,y-height/2,f"{v:.1f}%",color="white")
            y-=height
        if len(values)==2:
            txt(center,b+20,["甲组","乙组"][j])
        else:
            combination(center,b+20,j)
            sample=["6,427","1,027","571","567"][j]
            txt(center,b+71,"n = "+sample)
def combination(x,y,j):
    txt(x,y,"指标1"+("甲" if j%2==0 else "乙"))
    txt(x,y+25,"指标2"+("甲" if j<2 else "乙"))
for i,data in enumerate([[[40.9,40.9,18.2],[33,36.5,30.5]],[[43,40,17],[14.3,40.5,45.2]]]):
    y=76+514.5*i
    bars(1292-2*i,y,1562-2*i,y+234,data,[2,3,4],f"指标{i+1}最佳响应占比（%）",["无显著差异","P < 0.0001"][i])
    for k,label in enumerate(["状态恶化（类别1）","状态稳定（类别2）","部分或完全改善（类别3）"]):
        cy=y+296+k*30
        box(1231,cy-5,10,10,colors[4-k])
        txt(1249,cy,label,"left")
for i,values in enumerate([[74.8,12,6.6,6.6],[67.6,16.7,5.9,9.8]]):
    y=277.5+i*381
    txt(1827,y-153,["全部样本","指标3乙组"][i])
    angle=-90
    for j,v in enumerate(values):
        end=angle+3.6*v
        mid=np.deg2rad((angle+end)/2)
        ax.add_patch(Wedge((1827,y),129.5,angle,end,facecolor=colors[5+j],edgecolor="black",lw=1.8*u))
        radius=([61,88,105,112],[56,89,103,106])[i][j]
        txt(1827+radius*np.cos(mid),y+radius*np.sin(mid),f"{v:.1f}%",color="white")
        angle=end
for j in range(4):
    box(1974,352+j*70,32,22,colors[5+j])
    combination(2062,360+j*70,j)

bars(89,1132,562,1450,[[70,30],[60.9,39.1],[35.4,64.6],[62.1,37.9]],[9,10],"占全部样本的比例（%）","P < 0.0001")
bars(716,1139,1197,1446,[[38.3,27,34.7],[62.6,24.1,13.3],[39,27,34],[65.1,22.2,12.7]],[9,10,11],"占全部样本的比例（%）","P < 0.0001")
for j,op in enumerate(["<","≥"]):
    box(6+j*306,1549,20,20,colors[9+j])
    txt(35+j*306,1559,f"指标4密度 {op} 10 次/单位长度","left",19)
txt(321,1600,"指标4密度中位数（次/单位长度）")
for y in [1619,1685,1725]:
    line(90,y,553,y)
for j,v in enumerate(["5.22","7.83","13.05","7.83"]):
    combination(135+122*j,1641,j)
    txt(135+122*j,1706,v)
for j,interval in enumerate(["< 1%","1–49%","≥ 50%"]):
    box(857,1550+j*34,17,17,colors[9+j])
    txt(882,1558+j*34,"指标5占比 "+interval,"left")

# 关联图采用对数刻度变换后的坐标，标注点和背景点独立维护。
line(1339,1122,1339,1553)
line(1339,1553,2119,1553)
X=lambda v:1729+88.6*v
Y=lambda v:1533-4.6*v
for v in range(-4,5,2):
    line(X(v),1553,X(v),1556)
    txt(X(v),1569,v)
for v in range(0,81,20):
    line(1336,Y(v),1339,Y(v))
    txt(1331,Y(v),v,"right")
txt(1276,1331,"$-\\log_{10}(P)$",rotation=90)
txt(1729,1607,"$\\log_2$ 优势比")
for j in range(2):
    dot(1819,1127+j*36,7.8,colors[12+j])
    txt(1838,1127+j*36,["指标5低值组（n = 1,866）","指标5高值组（n = 2,806）"][j],"left")
for _ in range(115):
    v=rng.normal(0,.77)
    dot(X(v),Y(rng.exponential(.38)),rng.uniform(.8,1.8),"black",.25)
for x,y,r in [(1428,1524,2.3),(1548,1509,3.8),(1561,1519,3),(1559,1526,2.6),(1602,1526,3),(1629,1511,5),(1649,1508,6),(1684,1519,7),(1706,1527,9),(1791,1515,6),(1812,1517,5),(1830,1507,5.5),(1847,1499,5.5),(1850,1518,4),(1932,1523,3),(1959,1519,3),(1984,1527,2.3),(1995,1526,2.3)]:
    dot(x,y,r,colors[12+int(x>1729)])
for a,b,n in [(1620,1705,30),(1753,1786,19),(1818,1875,10)]:
    for x in rng.uniform(a,b,n):
        r=rng.uniform(2.3,7 if a<1800 else 3.5)
        dot(x,1531-r*rng.uniform(.6,2.4),r,colors[12+int(x>1729)])
for x,y,r,lx,ly,tx,ty,label in [
    (1568,1144,14,1582,1166,1610,1179,"指标1"),
    (1598,1326,11.5,1617,1310,1665,1284,"指标1乙\n指标2甲"),
    (1602,1419,8.5,1587,1405,1574,1378,"指标1乙\n指标2乙"),
    (1567,1471,5.7,1537,1471,1492,1470,"指标6"),
    (1628,1463,8.2,1616,1450,1563,1445,"指标7"),
    (1671,1492,10,1678,1456,1683,1442,"指标2"),
    (1791,1491,18.3,1749,1425,1751,1398,"指标2乙\n指标1甲"),
    (1800,1445,14.5,1823,1425,1857,1417,"指标3"),
    
    (1898,1457,6,1920,1441,1948,1433,"指标9"),
    (1876,1477,6,1892,1482,1932,1486,"指标10"),
    (2048,1508,3.5,2061,1490,2077,1476,"指标11"),
    (2015,1515,2.7,2026,1524,2065,1537,"指标12")]:
    dot(x,y,r,colors[12+int(x>1729)])
    line(x,y,lx,ly,w=1.35)
    txt(tx,ty,label)
line(1803,1488,1825,1471,w=1.35)
txt(1852,1461,"指标8")
txt(2028,1607,"出现比例（%）")
for j,(x,r) in enumerate([(1948,14),(1987,16.5),(2035,20.5),(2093,24)]):
    txt(x,1632,20*(j+1))
    dot(x,1668,r,"none",2.3)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

