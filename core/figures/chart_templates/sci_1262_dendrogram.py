import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, PathPatch
from matplotlib.path import Path as Curve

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

W,H=2168,2107
fig=plt.figure(figsize=(W/120,H/120))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
def block(x,y,w,h,c,a=1,z=1):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec="none",alpha=a,zorder=z))
def line(x,y,X,Y,c="black",w=3.3,z=2):
    ax.plot([x,X],[y,Y],color=c,lw=w*.6,solid_capstyle="projecting",zorder=z)
def label(x,y,s,n=20,ha="center",heavy=False,box=None):
    ax.text(x,y,s,fontsize=n*.6,va="center",ha=ha,weight="bold" if heavy else "normal",
            bbox=None if box is None else dict(fc=box,ec="none",alpha=.8,pad=3),zorder=8)
def link(x,y,X,Y,c):
    m=(x+X)/2
    p=Curve([(x,y),(m+25,y),(m-25,Y),(X,Y)],[1,4,4,4])
    ax.add_patch(PathPatch(p,fc="none",ec=c,lw=3.8,alpha=.85,zorder=3))
branches=["#493c94","#e4a713","#ff6348","#8765da","#408e75","#000000"]
colors=["#61579b","#ffc534","#d4975c","#f2e58c","#c29930","#a07423","#ffefd6","#ffd9a6","#f28a3c","#f37962","#f0d3bb","#f8ad6b","#ff9184","#afc0d6","#8173de","#d8f1f2","#77d5b8","#53c087","#e4efe4","#496565","#449867"]
ages=["#9ed276","#fbb47e","#ffed51","#fff6a3"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    branches=[pal[i%len(pal)] for i in range(6)]
    colors=[pal[i%len(pal)] for i in range(len(colors))]
    ages=pal[:4]
if os.getenv("NMA_FIG_CMAP"):
    cmap=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    colors=[cmap((i*7%23+1)/25) for i in range(len(colors))]
for x,w in [(16,97),(213,106),(430,107),(644,107),(1429,219),(2107,29)]:
    block(x,36,w,1947,"#e1e1e1" if x<2100 else "#d8d8d8",z=0)
label(15,13,"a",31,"left",True)
label(1428,13,"b",31,"left",True)

# Nested fork positions. Each zero denotes the next tip in reading order.
A=(422,0,(554,0,(594,0,0)))
B=(276,(513,(541,(599,0,(635,0,0)),(637,0,(691,0,(716,0,0)))),(528,0,0)),
   (343,(419,0,(461,0,(579,(691,0,(704,0,0)),(601,0,(697,0,0))))),0))
B=(126,B,(172,(329,0,0),(295,0,0)))
C1=(403,(482,0,(520,0,(645,0,0))),(415,(514,0,(539,(600,0,0),(631,0,(730,0,0)))),
    (428,0,(449,0,(474,(526,0,(601,0,0)),(505,0,(563,(618,0,(643,0,0)),(603,0,(640,0,(717,0,0))))))))))
C=(120,(162,(214,(306,(337,0,(355,(453,0,(608,0,0)),C1)),0),0),(184,0,(319,0,0))),0)
D=(135,(267,0,(515,0,(669,0,0))),0)
E1=(572,(625,0,(665,0,0)),(592,0,(623,(641,(657,(694,0,(713,0,0)),(668,0,(703,0,0))),
     (678,0,(694,0,(726,0,0)))),0)))
E2=(419,(448,0,(526,0,(716,0,0))),(442,0,(476,(635,0,0),(550,0,(628,0,(644,0,(673,0,0)))))))
E=(70,0,(98,(120,(358,(463,0,(693,0,(714,0,0))),(390,0,0)),
    (148,(229,0,(350,E1,E2)),(223,(693,0,0),0))),0))
tips=[]
def tree(t,x,c):
    if t==0:
        y=58.5+len(tips)*18.735
        tips.append(y)
        line(x,y,750,y,c)
        return y
    u,l,r=t
    a,b=tree(l,u,c),tree(r,u,c)
    line(u,a,u,b,c)
    y=(a+b)/2
    line(x,y,u,y,c)
    return y
ya,yb,yc,yd,ye=[tree(t,x,c) for t,x,c in zip([A,B,C,D,E],[64,64,51,58,58],branches)]
for u,x,a,b in [(64,16,ya,yb),(58,51,yd,ye),(51,16,yc,(yd+ye)/2),(16,0,(ya+yb)/2,(yc+(yd+ye)/2)/2)]:
    line(u,a,u,b)
    line(x,(a+b)/2,u,(a+b)/2)
for x,y,i in [(185,75,1),(197,398,2),(173,1085,3),(209,1208,4),(151,1497,5)]:
    label(x,y,f"分类单元 · {i:02}号分支",19,box="white")
label(46,1373,"i")
# Bands, their representative tips and the corresponding right-hand records.
edges=[43,120,285,435,457,494,513,533,1057,1075,1094,1113,1131,1150,1220,1244,1263,1376,1394,1900,1951,1975]
dest=[660,695,731,766,943,837,872,1085,1156,1226,1297,1332,1368,1438,1509,1580,1651,1722,1793,1899,1969]
names={}
for i,(top,bot,Y,c) in enumerate(zip(edges,edges[1:],dest,colors)):
    block(759,top,288,bot-top,c,.86)
    ids=[j for j,y in enumerate(tips) if top<=y<bot]
    k=81 if i==18 else ids[0] if i==19 else ids[-1]
    for j in ids:
        names[j]=f"第{i+1:02}组 · "+""+["样本","观测样本","样本","对照样本","分支样本","样本"][j%6]+f" 编号 {j+1:03}"
    y=tips[k]
    line(762,y,1015,y,c,6,2)
    link(1015,y,1230,Y-3,c)
    line(1230,Y-3,1390,Y-3,c,6,3)
    block(1122,Y-24,271,29,c,.85,4)
    label(1385,Y-10,names[k],19,"right")
for j,y in enumerate(tips):
    label(765,y-7.5,names[j],15.1,"left")
# Right tree. A three-item tuple is a fork; two-item tuples are dated tips.
p=(2090,(2067,(1964,58),(2021,(1918,94),(1954,129))),
   (2066.8,(1919,164),(2021.3,(1919,200),(1920,235))))
q=(2065.5,(2067.7,(1884,271),(2021.2,(1797,306),(1979,341))),
   (2008,(1802,377),(1980,(1944,(1862,412),(1773,447)),(1898,(1797,483),(1863,(1767,519),(1771,554))))))
r=(2096.5,(1992,(1760,589),(1870,625)),
   (2066,(2013,(1401,660),(1967,(1800,(1401,695),(1779,(1401,731),(1767,(1401,766),(1731,801)))),
       (1939,(1886,(1401,837),(1812,(1401,872),(1764,908))),(1892,(1401,943),(1797,979))))),
    (2041,(1982,(1950,(1917,(1703,1014),(1895,(1730,(1524,1049),(1401,1085)),(1855,(1699,1120),(1401,1156)))),
          (1873,(1633,(1525,1191),(1401,1226)),(1828,(1622,(1523,1262),(1401,1297)),(1401,1332)))),
          (1634,(1401,1368),(1600,1403))),
      (2029,(1975,(1839,(1401,1438),(1733,1474)),(1828,(1401,1509),(1733,1545))),
       (2015,(1756,(1401,1580),(1723,1615)),(1998,(1988,(1842,(1401,1651),(1782,1686)),
          (1976,(1904,(1844,(1401,1722),(1781,1757)),(1859,(1401,1793),(1753,1828))),(1950,(1910,1863),(1401,1899)))),
          (1823,(1589,1934),(1401,1969))))))))
pos=[(2039,2092),(1992,2048),(2062,2117),(2032,2098),(1977,2064),(1971,2085),(2015,2124),(2011,2139),(1956,2058),(1882,2003),(1928,2029),(1836,1962),(1803,1923),(1930,2052),(2100,2138),(1959,2067),(1749,1850),(1731,1825),(1729,1806),(1910,2029),(2061,2130),(1822,1949),(1761,1866),(1879,1998),(1814,1964),(1858,1977),(1609,1860),(2022,2105),(1828,1958),(1769,1933),(1893,2007),(1538,1739),(1784,1956),(1927,2033),(1530,1723),(1735,1913),(1594,1685),(2005,2075),(1739,1946),(1906,2036),(1731,1936),(1711,1818),(1994,2063),(1770,1919),(1982,2047),(1782,1906),(1957,2017),(1849,1955),(1797,1921),(1946,2005),(1967,2030),(1915,1982),(1694,1954)]
mid=[85,111,138,191,217,324,322,373,423,430,470,509,536,607,585,740,726,757,784,819,848,863,890,912,961,1058,1067,1089,1102,1137,1158,1208,1257,1272,1279,1306,1385,1439,1456,1491,1527,1598,1608,1669,1724,1739,1748,1775,1810,1828,1850,1881,1952]
counts=[]
def right(t,parent):
    u=t[0]
    if len(t)==2:
        y=t[1]
        if u!=1401:
            counts.append(y)
            i=len(counts)
            shade={801:3,908:6,979:4,1049:7,1120:8,1191:9,1262:10,1403:12,1474:13,1545:14,1615:15,1686:16,1757:17,1828:18,1863:19,1934:20}.get(y)
            width={801:260,908:309,979:235,1049:281,1120:342,1191:224,1262:222,1403:197,1474:209,1545:232,1615:297,1686:249,1757:250,1828:187,1863:227,1934:223}.get(y,200)
            block(u-width-5,y-23,width,29,colors[shade] if shade!=None else "white",.85,5)
            label(u-12,y-9,("†历史分支样本 " if width<210 else "†历史分支观测样本 ")+f"{i:03}",19,"right",i in (2,13))
    else:
        a,b=right(t[1],u),right(t[2],u)
        y=(a+b)/2
        line(u,a,u,b,col(y,u))
    line(u,y,parent,y,col(y,u))
    return y
def col(y,u):
    if u>=2029: return branches[5]
    return branches[5 if y<650 or y>980 and y<1010 else 0 if y<690 else 1 if y<980 else 2 if y<1410 else 3 if y<1570 else 4]
right((2136,p,(2122,q,r)),2149)
for (a,b),y in zip(pos,mid):
    block(a,y-5,b-a,10,"#383838",.52,4)
for x,y,id,v in [(2147,347,'i','1'),(2112,123,'ii','0.68'),(2146,569,'iii','0.46'),(2102,366,'iv','0.31'),(1939,492,'v','0.61'),(2039,724,'vi','0.86'),(2059,1592,'vii','0.99'),(2050,1710,'viii','0.99')]:
    label(x,y,id,17)
    label(x,y+29,v,17)
for side,limits,ticks in [(0,[16,48,505,723,750],[(114,60),(213,50),(319,40),(430,30),(538,20),(646,10),(750,0)]),
                          (1,[2136,2108,1648,1429,1402],[(1404,""),(1429,2.58),(1650,23),(2110,66)])]:
    for a,b,c,s in zip(limits,limits[1:],ages,["甲","乙时期","丙时期","丁"]):
        block(a,1983,b-a,40,c)
        label((a+b)/2,2002,s)
    line(limits[0],2023,limits[-1],2023,w=1)
    for x,n in ticks:
        line(x,2023,x,2042,w=1.3)
        label(x,2061,str(n))
    label((limits[0]+limits[-1])/2,2093,"时间（百万年）")
out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")


