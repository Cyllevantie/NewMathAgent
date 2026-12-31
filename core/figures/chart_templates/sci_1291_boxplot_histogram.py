# -*- coding: utf-8 -*-
"""多组信号与词类分析。数值按参考图估读，散点和离群点为定种子模拟。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.ticker import AutoMinorLocator

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus": False,"svg.fonttype":"none","mathtext.fontset":"stix",
                     "axes.spines.top":False,"axes.spines.right":False,"font.size":6.3,
                     "axes.linewidth":.39,"xtick.major.width":.39,"ytick.major.width":.39,
                     "xtick.major.size":2.4,"ytick.major.size":2.4,"xtick.major.pad":2.2,"ytick.major.pad":2.2})

colors = ["#f1e644","#009f78","#0072b2","#e99f00","#cd79a5"]
ink = "#102f30"
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette=list(get_palette("auto"))
    colors=[palette[i%len(palette)] for i in range(5)]
    ink=palette[0]
elif os.getenv("NMA_FIG_CMAP"):
    colors=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12,.86,5))
    ink=colors[0]

def tint(c,t):
    return np.array(to_rgb(c))*(1-t)+t

light=[tint(c,.29) for c in colors]
rng=np.random.default_rng(8827)
W,H=2168,2275
fig=plt.figure(figsize=(W/240,H/240),dpi=240)
def label(x,y,s,**kw):
    fig.text(x/W,1-y/H,s,ha="center",va="center",**kw)

def axes(x,y,r,b,xlim,ylim,xt,yt,ylabel="",xlabel=""):
    a=fig.add_axes([x/W,1-b/H,(r-x)/W,(b-y)/H])
    a.set(xlim=xlim,ylim=ylim,xticks=xt,yticks=yt)
    if ylabel: a.set_ylabel(ylabel,labelpad=3)
    if xlabel: a.set_xlabel(xlabel,labelpad=3)
    return a

for k,x,y in zip("abcdefghijklmno",[11,669,1275,1783,11,666,1592,11,665,1588,11,1109,36,817,1515],
                 [16,16,16,26,452,452,452,916,916,916,1440,1440,1908,1908,1908]):
    label(x,y,k,fontsize=9.8,weight="bold",fontname="DejaVu Sans")

def minor(a):
    a.yaxis.set_minor_locator(AutoMinorLocator(2))
    a.tick_params(axis='y',which='minor',length=2.4,width=.39)

def legend(x,y):
    for i,s in enumerate(["组6","组8","组9","组11","常态"]):
        yy=y+22*i
        fig.add_artist(plt.Line2D([x/W,(x+33)/W],[1-yy/H]*2,transform=fig.transFigure,
                                  lw=3.3,color=light[i],solid_capstyle="butt"))
        label(x+66,yy,s,fontsize=5.8)

a=axes(105,37,540,356,(-50,350),(2.4,3.8),[-50,0,100,200,300],[2.4,3,3.6],"信号频率（赫兹）","时间（毫秒）")
a.set_yticklabels(["2.4","3.0","3.6"])
a.set_xticks([50,150,250,350],minor=True)
a.set_yticks([2.6,2.8,3.2,3.4,3.8],minor=True)
a.tick_params(which="minor",length=2.2,width=.39)
x=np.arange(-50,351)
trend=[2.91,2.78,2.84,2.84,2.88,2.85,2.85,2.81,2.94,2.8,2.94,2.89,2.74,2.84,2.84,2.76,2.83,2.84,2.96,2.97,2.91,2.98,2.94,3,3.09,3.23,3.09,3.21,3.11,3.2,3.19,3.27,3.38,3.42,3.07,3,2.97,2.81,2.94,2.72,2.79,2.86,2.84,2.99,2.93,2.82,2.89,2.89,2.85,2.87,2.96]
v=np.interp(x,np.linspace(-50,350,len(trend)),trend)+np.convolve(rng.normal(0,.04,len(x)),[.2,.6,.2],"same")
sd=.19+.02*np.sin(x/25)+rng.normal(0,.014,len(x))
a.fill_between(x,v-sd,v+sd,color=tint(ink,.82),lw=0)
a.axvline(0,color=".6",lw=2)
a.plot(x,v,color=ink,lw=2.8)
label(183,109,"词语起点",rotation=90)
label(452,343,"共 3,019 个词")

for i,name in enumerate(["组6","组8","组9","组11"]):
    col,row=i%2,i//2
    xx=735+220*col
    yy=36+155*row
    a=axes(xx,yy,xx+200,yy+151,(-2,5),(.32,250),[-2,0,2,4],[1,10,100])
    a.set_yscale('log')
    a.set_yticks([1,10,100],labels=["1","10","100"])
    a.tick_params(which="both",direction="in",length=.55,width=.28,labelleft=not col,labelbottom=bool(row))
    a.set_xticks(np.arange(-2,5,.2),minor=True)
    if not col: a.set_ylabel("频率（赫兹）",labelpad=2,fontsize=5.8)
    if row: a.set_xlabel("词频（对数）",labelpad=3)
    label(xx+37,yy+23,name)
    n=[3900,2900,4500,3500][i]
    u=rng.choice(np.round(np.clip(rng.normal(2.1,1.48,950),-2,4.55),2),n)
    z=np.log10([3,2.1,3.8,5.5][i])+[.069,.076,.073,.055][i]*(u+2)
    v=10**(z+rng.normal(0,[.42,.32,.39,.4][i],n))
    a.scatter(u,v,s=.067,linewidths=0,c=[colors[i]],alpha=.78)
    a.plot([-2,5],np.array([1,10**(7*[.069,.076,.073,.055][i])])*[3,2.1,3.8,5.5][i],color='k',lw=1.3,ls=(0,(1.6,1.4)))

def distribution(ax,start,step,bars,scale):
    for i,(offset,h) in enumerate(bars):
        ax.bar(start+step*(offset+np.arange(len(h))),np.array(h)/scale,width=step,align="edge",color=light[i],lw=0)
    minor(ax)
a=axes(1343,37,1662,346,(-.366,.906),(0,.45),[-.2,0,.2,.4,.6,.8],[0,.1,.2,.3,.4],"单元占比","相关系数 ($r$)")
distribution(a,-.05,.05,[(4,[56,98,131,196,164,145,120,45]),(8,[154,284,180,61]),(7,[92,160,107,61,61,15]),(0,[16,32,52,58,56,105,81,73,57,60,49,6]),(0,[10,86,155,55,58,43,25,33,69,53,59,33,6])],687)
legend(1584,55)
a=axes(1853,37,2143,346,(-.2,.99),(0,.35),[0,.2,.4,.6,.8],[0,.1,.2,.3],"单元占比","相关系数 ($r$)")
a.set_xticks([-.2,0,.2,.4,.6,.8],["−0.2","0","0.2","0.4","0.6","0.8"])
distribution(a,-.03,.052,[(3,[55,121,155,195,276,221,112]),(6,[180,205,242,112]),(5,[110,139,139,62]),(1,[24,24,50,90,105,105,94,90,118,83,59,12,24]),(0,[3,0,11,53,208,253,118,92,90,29,23,5])],883)

sem=["专有名词","地点","情感","心理","社交","物体","视觉","数字","动作","身份","功能词"]
pos=["感叹词","物主代词","疑问词","连词","副词","形容词","限定词","代词","介词","名词","动词"]
def categories(a,names):
    a.set_xticks(range(11),labels=names,fontsize=5.1 if a.bbox.width<630 else 6.1,rotation=70 if a.bbox.width<630 else 45,ha="right",rotation_mode="anchor")
    a.tick_params(axis="x",length=0,pad=4)

def stacked(rect,lim,names,values):
    a=axes(*rect,(-1.25,11),(0,lim),[],np.arange(7)*lim/6,"词数（个）")
    categories(a,names)
    a.set_yticklabels([f"{k:,.0f}" for k in a.get_yticks()])
    bottom=np.zeros(11)
    for i,total in enumerate(np.array(values).T):
        a.bar(range(11),total-bottom,bottom=bottom,width=.8,fc=colors[i],ec="black",lw=.4)
        bottom=total

stacked((105,470,626,789),600,sem,[[4,4,4,5,13],[5,10,15,17,29],[8,11,15,17,34],[13,21,25,29,55],[13,22,31,35,66],[14,24,31,36,70],[20,34,47,53,98],[28,32,36,45,109],[31,48,64,74,154],[68,81,95,117,275],[96,170,245,273,523]])
legend(129,486)
stacked((104,931,610,1262),3000,pos,[[93,93,93,113,326],[95,117,145,186,435],[76,112,134,145,277],[179,235,290,363,824],[193,306,430,495,1018],[177,334,494,546,900],[240,412,580,640,1220],[434,542,650,790,1850],[338,587,835,923,1750],[507,825,1141,1296,2530],[572,846,1125,1315,2780]])
legend(119,951)
def grouped(rect,names,data,scale):
    a=axes(*rect,(-.46,10.46),(0,scale),[],range(0,101,20),"单元占比（%）")
    categories(a,names)
    for j,values in enumerate(data):
        if values[-1]>0:
            a.hlines(values[-1],j-.33,j+.33,color=tint(colors[4],.2),lw=1.6,zorder=.8)
        for i,h in enumerate(values[:4]):
            if h: a.bar(j+(i-1.5)*.19,h,width=.152,fc=tint(colors[i],.2),ec="k",lw=.4)
grouped((758,476,1530,801),sem,[[13,0,0,0,14],[43,10,10.6,2,26],[21.5,0,3.5,2,22],[17.2,19.5,18,0,1.3],[26,57,25.5,1,62.4],[21.5,39,7,12.5,43],[3.5,27,27.6,10.2,4.7],[7.2,2,1,0,1.2],[0,23.5,.8,0,6.7],[56,0,.7,4.8,51],[60.5,99,88.5,3.8,58.7]],104.8)
grouped((777,952,1528,1252),pos,[[17.5,0,0,0,3],[0,0,0,0,1.2],[0,.7,0,0,3],[4.4,0,0,0,3.7],[8.7,3,0,2.2,15.5],[52,60.5,32,0,27.6],[13,93.5,47.5,3.6,62],[52,0,0,4.6,50],[13,82.5,49.5,0,43],[95.6,100,78.6,38,79.5],[0,0,0,0,0]],110)
def stairs(rect,top,series):
    a=axes(*rect,(0,100),(0,top),range(0,101,20),range(top+1),"语义类别数" if top==8 else "词性类别数","单元占比（%）")
    a.set_xticks(np.arange(10,100,20),minor=True)
    a.tick_params(which="minor",length=2.2,width=.39)
    for c,(start,jumps) in zip(colors,series):
        a.step([0,*jumps,100],list(range(start,start+len(jumps)+1))+[start+len(jumps)],where="post",color=c,lw=1.9,solid_capstyle="butt",clip_on=False)
stairs((1674,485,2142,819),8,[(0,[7,16,48.5,70.7,89,98]),(1,[11,38.4,75.7,97,100]),(0,[9,37.5,73.6,97,99]),(0,[69.7,93]),(0,[15.1,35.3,53.5,61.6,72.7,84.8,93.9,99])])
stairs((1674,952,2140,1285),7,[(1,[15.7,57.3,75.6,98]),(2,[11.7,49.2,100]),(0,[12.7,32,60.3,87.8]),(0,[59.3,95,100]),(0,[8.6,30,47.1,60.3,76.6,95,100])])

# 逐箱估读上须、上四分位、中位、下四分位、下须，按两幅图各自的刻度换算。
left=[
[(0,1517,1559,1575,1592,1636),(4,1498,1518,1527,1535,1560)],
[(0,1522,1559,1573,1592,1640),(1,1483,1511,1521,1532,1563),(2,1493,1555,1571,1583,1621)],
[(0,1498,1524,1535,1545,1574),(1,1467,1510,1520,1540,1580),(2,1525,1570,1590,1609,1664),(3,1506,1557,1577,1605,1670),(4,1497,1510,1516,1521,1535)],
[(0,1539,1566,1578,1590,1624),(1,1491,1512,1523,1532,1565),(2,1517,1548,1559,1570,1596),(3,1528,1579,1596,1616,1672),(4,1560,1576,1582,1587,1605)],
[(0,1527,1555,1565,1575,1604),(1,1481,1502,1512,1521,1546),(2,1502,1520,1533,1543,1566),(3,1473,1511,1525,1540,1577),(4,1511,1521,1526,1530,1541)],
[(0,1553,1578,1588,1599,1626),(1,1510,1531,1540,1547,1567),(2,1535,1565,1575,1586,1613),(3,1503,1536,1551,1563,1603),(4,1514,1525,1529,1533,1543)],
[(0,1564,1582,1590,1597,1620),(1,1499,1524,1532,1541,1561),(2,1546,1569,1577,1587,1613),(3,1520,1556,1572,1586,1626),(4,1540,1551,1556,1559,1567)],
[(0,1574,1588,1596,1605,1623),(1,1498,1549,1569,1595,1673),(2,1573,1596,1616,1645,1709),(3,1536,1568,1583,1593,1626),(4,1583,1595,1599,1604,1615)],
[(0,1577,1595,1601,1608,1628),(1,1519,1537,1545,1550,1571),(2,1549,1568,1575,1582,1603),(3,1542,1573,1585,1595,1625),(4,1563,1571,1576,1580,1588)],
[(0,1557,1568,1572,1576,1586),(1,1534,1555,1564,1575,1593),(2,1545,1574,1585,1594,1619),(3,1543,1563,1569,1575,1596),(4,1551,1557,1561,1565,1570)],
[(0,1562,1568,1572,1576,1584),(2,1497,1500,1503,1507,1509),(3,1525,1529,1532,1536,1539),(4,1540,1573,1579,1584,1599)]]
right=[
[(0,1497,1543,1556,1573,1617),(3,1499,1585,1625,1652,1751),(4,1510,1522,1528,1534,1554)],
[(0,1516,1544,1557,1570,1606),(1,1480,1554,1583,1609,1682),(2,1476,1543,1573,1601,1682),(3,1496,1549,1573,1597,1662),(4,1526,1549,1558,1565,1590)],
[(0,1523,1561,1573,1588,1626),(1,1452,1530,1555,1583,1659),(2,1479,1560,1588,1624,1706),(3,1476,1567,1597,1633,1730),(4,1512,1538,1546,1556,1576)],
[(0,1526,1549,1559,1569,1593),(1,1497,1548,1567,1582,1634),(2,1485,1538,1559,1579,1640),(3,1512,1554,1571,1586,1630),(4,1522,1536,1540,1546,1558)],
[(0,1518,1541,1551,1558,1583),(1,1488,1513,1521,1532,1558),(2,1512,1545,1556,1569,1602),(3,1477,1504,1518,1532,1569),(4,1508,1522,1527,1532,1540)],
[(0,1502,1526,1534,1542,1563),(1,1467,1488,1497,1507,1534),(2,1520,1538,1547,1558,1582),(3,1470,1508,1525,1544,1596),(4,1478,1492,1497,1502,1514)],
[(0,1511,1528,1537,1544,1566),(1,1466,1479,1485,1491,1515),(2,1482,1502,1509,1515,1532),(3,1476,1516,1533,1546,1590),(4,1488,1498,1502,1506,1516)],
[(0,1521,1534,1539,1544,1558),(1,1483,1513,1524,1535,1563),(2,1519,1552,1562,1574,1606),(3,1507,1533,1541,1550,1575),(4,1512,1518,1522,1526,1534)],
[(0,1524,1543,1549,1555,1571),(1,1475,1489,1494,1500,1514),(2,1499,1523,1532,1537,1556),(3,1495,1530,1544,1555,1590),(4,1513,1522,1526,1531,1539)],
[(0,1510,1522,1526,1531,1542),(1,1450,1463,1469,1473,1485),(2,1485,1497,1503,1508,1518),(3,1456,1478,1486,1494,1517),(4,1463,1467,1471,1475,1479)],
[(0,1545,1566,1571,1577,1590),(1,1545,1562,1568,1575,1591),(2,1546,1564,1571,1578,1597),(3,1542,1572,1581,1591,1616),(4,1551,1560,1564,1568,1576)]]

def box(a,x,stats,c,width=.11,plus=False):
    hi,q3,med,q1,lo=stats
    a.bar(x,q3-q1,bottom=q1,width=width,color=c,ec="black",lw=.45,zorder=2)
    a.vlines([x,x],[lo,q3],[q1,hi],color="k",lw=.72,zorder=3)
    a.hlines([lo,hi],x-width*.27,x+width*.27,color="k",lw=.7,zorder=3)
    a.hlines(med,x-width*.5,x+width*.5,color="k",lw=2.6,zorder=4)
    if plus is not None:
        for end,sign in [(hi,1),(lo,-1)]:
            if rng.random()<.51:
                pts=end+sign*(.006+rng.exponential(.012,rng.integers(1,4)))
                a.scatter(x+rng.normal(0,.011,len(pts)),pts,c="red",s=3 if plus else 1.7,
                          marker="+" if plus else "_",linewidth=.62,zorder=1)

for j,(rect,names,data) in enumerate([((104,1441,1081,1765),sem,left),((1187,1436,2167,1767),pos,right)]):
    a=axes(*rect,(-.56,10.64),(.1,.8 if j else .9),[],np.arange(1,8 if j else 9)/10,"解码准确率")
    categories(a,names)
    a.tick_params(axis='x',length=2.4)
    a.axhline(.5,c=".68",lw=1.4,zorder=0)
    for n,group in enumerate(data):
        for idx,*heights in group:
            stats=.1+(rect[3]-np.array(heights))/(473 if j else 405)
            box(a,n+(idx-2)*.148,stats,colors[idx],plus=bool(j))
    if not j:
        a.scatter([7,7-.15,7-.15,2.15,10.3],[.1,.246,.255,.23,.604],s=2,c='r',marker='_')
        box(a,10.3,[.616,.61,.604,.597,.59],"black",plus=None)

a=axes(123,1925,746,2203,(-10.9,10.8),(-.4,.6),range(-10,11,2),[-.4,-.2,0,.2,.4,.6],"平均相关系数","过去 ← 词序号 → 未来")
minor(a)
a.axhline(0,c="k",ls=(0,(4,4)),lw=.72)
x=np.arange(-10,11)
mean=np.array([.005,.001,.003,.002,.002,0,.006,.014,.028,.107,.368,.089,.044,.019,.011,.007,.005,.004,.002,.002,.003])
for k,v in zip(x,mean):
    m=v+rng.uniform(-.013,.013)
    stats=[.62,.485,.406,.278,-.034] if k==0 else [m+.16,m+.044,m,m-.045,m-.17]
    if abs(k)==1: stats=[m+.21,m+.092,m+.04,m-.04,m-.235]
    box(a,k,stats,".7",.33,None)
    for edge,sign in [(stats[0],1),(stats[-1],-1)]:
        if k:
            pts=edge+sign*rng.exponential(.035,rng.integers(3,12))
            a.scatter(k+rng.normal(0,.035,len(pts)),pts,s=1,c="red",marker="_",linewidth=.68)
a.plot(x,mean,lw=1.45,c="black",zorder=5)
a.plot(x,mean*.58+.006,lw=1.43,c=light[4],zorder=6)

for j,(rect,xlim,ticks,start,step,counts) in enumerate([
    ((885,1953,1472,2207),(-.075,.166),[-.05,0,.05,.10,.15],-.063,.00925,[1,1,2,3,7,11,13,11,17,12,19,14,24.5,18.5,30.5,37.3,43.2,25.5,33.3,22.5,12,6,5,0,.6]),
    ((1580,1953,2163,2207),(-.02,.105),[-.02,0,.02,.04,.06,.08,.1],-.0155,.00574,[1,4,9,14,24,39,34,33,36,20,16,19,25,19,21,13,14,11,3,3])]):
    a=axes(*rect,xlim,(0,40),ticks,range(0,41,10),"单元数量","斯皮尔曼相关系数 ($ρ$)")
    minor(a)
    a.set_xticks(ticks,["0" if t==0 else f"{t:.2f}" for t in ticks])
    a.bar(start+np.arange(len(counts))*step,counts,width=step*(1 if j else .79),align="edge",
          edgecolor="k",lw=.39,fc=light[4] if j else "white",clip_on=False)
    a.axvline(0,c="black",ls=(0,(4,4)),lw=.68)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.text(.002,.002," ",fontsize=1)
fig.text(.998,.998," ",fontsize=1)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.015,facecolor="#FFFFFF")
plt.close(fig)


