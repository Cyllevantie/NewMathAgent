# -*- coding: utf-8 -*-
"""以参考图的版面坐标绘制。峰形、概率、箱线及热图均为读图近似，散点为模拟值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle, Polygon, PathPatch
from matplotlib.path import Path as Curve
from matplotlib.colors import LinearSegmentedColormap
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
plt.rcParams["savefig.pad_inches"] = 0
W,H=2784,3623
k=.36
fig=plt.figure(figsize=(W*k/72,H*k/72))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
colors=['#4c80bb','#dc9392','#8064a2','#ff00ff','#000000','#ff0000','#0080ff','#ff8000','#969696','#7030a0','#00b050']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
blue,pink,violet,mag,ctrl,red,freq,amp,dur,purple,green=colors
cmap=LinearSegmentedColormap.from_list("balance",["#609ed3","#fcfcfd","#ff6b00"])
if os.getenv("NMA_FIG_CMAP","").strip():
    cmap=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
rng=np.random.default_rng(8837)

def txt(x,y,s,size=42,c='k',b=False,r=0,a='center'):
    ax.text(x,y,s,fontsize=size*k,ha=a,va="center",rotation=r,color=c,
            weight="bold" if b else "normal",linespacing=1.22,zorder=10)
def line(points,c='k',w=5,dash=None):
    ax.plot(*np.array(points).T,color=c,lw=k*w,ls='-' if not dash else (0,tuple(v/w for v in dash)),
            solid_capstyle="butt",solid_joinstyle="round",zorder=2)
def seg(x,y,u,v,*args):
    line([(x,y),(u,v)],*args)
def oval(x,y,w,h,c,r=0):
    ax.add_patch(Ellipse((x,y),w,h,angle=r,fc=c,ec='none',zorder=2))
def box(x,y,w,h,c,edge='none',lw=0):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw*k,zorder=2))
def path(pts,c='k',w=5,fill="none"):
    ax.add_patch(PathPatch(Curve(pts,[1]+[4]*(len(pts)-1)),fc=fill,ec=c,lw=w*k,zorder=2,joinstyle="round"))
def arrow(x,y,u,v,c=blue,w=5,h=28,open_head=False):
    delta=np.array([u-x,v-y],float)
    e=delta/np.linalg.norm(delta)
    p=np.array([u,v])-e*h
    n=e[::-1]*[.5,-.5]*h
    line([(x,y),(u,v) if open_head else p],c,w)
    tri=[p+n,(u,v),p-n]
    if open_head: line(tri,c,w)
    else: ax.add_patch(Polygon(tri,fc=c,ec='none',zorder=2))

for ch,x,y in zip("ABCDEFGH",[34,34,922,2137,34,922,2137,34],[35,1074,1074,1074,1660,1660,1660,2367]):
    txt(x,y,ch,54,b=True)
txt(774,36,"调节模块能否控制脉冲发生频率？",54,b=True)
txt(1970,36,"启动模块能否控制脉冲大小？",54,b=True)
line([(393,278),(466,278),(466,181),(563,181),(563,278),(661,278)],blue)
line([(759,278),(856,278),(856,181),(954,181),(954,278),(1052,278)],blue)
line([(1637,326),(1710,326),(1710,228),(1808,228),(1808,326),(2101,326),(2101,228),(2199,228),(2199,326),(2297,326)],blue)
for x,y,u,v in [(661,278,759,181),(1710,228,1808,130),(2199,326,2272,228)]:
    for i,j in [((x,v),(u,v)),((u,y),(u,v))]+([((x,y),(x,v))] if x!=2199 else []):
        line([i,j],blue,5,(22,15))
for p in [(710,107,710,156),(1674,204,1674,155),(2221,197,2270,197)]:
    arrow(*p,h=33)
txt(787,380,"启动模块未激活",42)
def unit(x,y):
    oval(x,y,45,61,'#c7c4c5',31)
    oval(x,y,40,58,pink,31)
    oval(x-14,y-7,18,56,'#dfaaaa',31)
    for d in (0,10):
        path([(x+5+d,y-27),(x+11+d,y-18),(x-7+d,y+21),(x-22+d,y+26)],w=4)
def chain(xs,y,start,end):
    seg(start,y+33,xs[0]-22,y+26,'k',4)
    for i,x in enumerate(xs):
        unit(x,y)
        if i+1<len(xs):
            u=xs[i+1]
            path([(x+9,y+27),(x+23,y+51),(u-44,y+31),(u-21,y+26)],w=4)
        else: seg(x+9,y+27,end,y+40,'k',4)
chain([377,452,528,606,684,763,842,920],481,314,956)
chain([429,503,737,816,895,974],889,366,1008)
for y,base in [(441,487),(841,932)]:
    seg(652,base,652,y,blue)
    arrow(652,y,697,y,h=33)
txt(652,973,"启动模块已激活")
path([(497,723),(173,835),(295,850),(322,918),(326,943),(352,928),(370,922)],'#595959',4)
txt(367,744,"调节模块",41,r=23)
oval(469,784,44,76,blue,-28)
oval(444,823,45,43,violet)
for x in (458,700):
    path([(x,843),(x+20,844),(x+14,877),(x+35,864)],mag)
    path([(x+60,876),(x+76,879),(x+63,855),(x+78,858)],mag)
path([(521,751),(561,749),(598,798),(579,849)])
line([(573,809),(579,849),(611,825)])
arrow(628,619,628,702,'k',11,40,True)
txt(715,685,"调节单元结合\n状态标记更新\n信号通道开放",42,a='left')
arrow(1228,756,1340,756,'k',11,40,True)
txt(1488,635,"模块组装\n启动",42,a='left')
txt(2178,560,"持续运行")
txt(2637,560,"运行终止")
txt(1635,880,"脱离\n启动区",40,a='left')
txt(1855,892,"解除启动区\n附近的\n暂停状态",40,a='left')
path([(1547,782),(1640,743),(1846,744),(1914,778),(2012,823),(2266,728),(2355,752),(2440,773),(2450,728),(2632,777)])
oval(1532,791,72,72,"#ffccfb")
ax.add_patch(Polygon([(1494,740),(1554,707),(1541,774)],fc=green,zorder=2))
for x,y in [(1534,804),(1683,788),(1845,807),(2088,814),(2196,790),(2294,788),(2483,740)]:
    pts=[(0,-9),(-4,-32),(0,-63),(11,-65),(34,-72),(51,-87),(57,-84),(86,-79),(75,-53),(62,-48),(42,-34),(72,-32),(77,-26),(93,-2),(72,-2),(27,1),(17,-1),(7,-4),(0,-9)]
    path(np.array(pts)+[x,y],'#385d88',5,blue)
for p in [(1628,732,1664,732),(1771,721,1830,721),(2363,690,2434,656),(2398,731,2473,715)]:
    arrow(*p,open_head=True)
arrow(1955,759,2034,759,w=15,h=31)
for pts in [[(1697,734),(1700,749),(1731,744)],[(1850,715),(1858,756),(1889,753)],[(2089,655),(2101,640),(2126,635),(2143,643),(2141,684),(2163,715),(2177,722),(2184,746),(2211,759),(2229,758),(2244,745)],[(2035,707),(2057,739),(2072,747),(2076,770),(2103,782),(2121,782),(2138,769)],[(2182,609),(2200,609),(2221,629),(2249,632),(2260,629),(2280,648),(2283,712),(2291,738),(2326,749),(2350,734)],[(2466,560),(2436,592),(2432,616),(2440,623),(2467,598),(2472,666),(2485,667),(2526,614),(2541,608),(2554,621),(2554,635)]]:
    line(pts)

def frame(x,y,w,h,ys,xs,font=30):
    line([(x,y-h),(x,y),(x+w,y)])
    for v,s in ys:
        seg(x-10,v,x,v)
        txt(x-16,v,s,font,a="right")
    for u,s in xs:
        seg(u,y,u,y+10)
        txt(u,y+font*.89,s,font)

txt(490,1096,'调节单元 06',53,b=True)
txt(544,1660,'联合调节单元 07',53,b=True)
txt(249,1195,"对照",47,ctrl,True)
txt(636,1205,"处理",47,red,True)
txt(525,2147,"时间（分钟）",41)
peaks=[[(194,1526),(198,1430),(204,1359),(206,1375),(209,1341),(213,1350),(218,1447),(222,1452),(224,1438),(228,1460),(230,1526),(367,1526),(375,1327),(385,1200),(389,1239),(394,1459),(400,1526)],
       [(701,1526),(710,1290),(714,1342),(720,1206),(724,1317),(726,1284),(729,1369),(734,1418),(737,1397),(743,1526)],
       [(175,2069),(191,1811),(198,1849),(205,1754),(208,1878),(217,2008),(222,2069),(378,2069),(381,2005),(385,2006),(393,1947),(398,1986),(403,1914),(409,1943),(411,2022),(414,2003),(417,2069)],
       [(776,2069),(784,1879),(787,1895),(790,1884),(795,1940),(797,1876),(800,1977),(803,1961),(806,1998),(809,2069)]]
for i,pts in enumerate(peaks):
    x=[136,550][i%2]
    y,h,n,step=(1526,326,4,300) if i<2 else (2069,326,5,500)
    if i%2==0: txt(24,y-h/2,"即时信号（相对单位）",35,r=90)
    line([(x,y)]+pts+[(x+330,y)],[ctrl,red][i%2])
    frame(x,y,330,h,[(y-h*j/n,str(j*step)) for j in range(n+1)],[(x+55*j,str(j*10)) for j in range(7)])
    for j in range(n): seg(x-7,y-h*(j+.5)/n,x,y-h*(j+.5)/n)
    for j in range(6): seg(x+j*55+27,y,x+j*55+27,y+7)

for i,(x,y,h,groups,fits,rs) in enumerate([
 (1026,1498,324,[[1255,1259,1250,1269,1345],[1223,1237,1301,1306,1411,1381]],[[1258,1233,1284,1368],[1220,1224,1340,1461]],['2.48','1.42']),
 (1019,2073,330,[[1802,1811,1833,1889],[1759,1855,1881]],[[1802,1804,1908,2004],[1759,1830,1974,2073]],['1.71','0.47'])]):
    ticks=[1174,1215,1301,1407,1498] if not i else [1743,1786,1873,1981,2073]
    frame(x,y,300,h,list(zip(ticks,['1','0.5','0.1','0.01','0.001'])),[(x+j*57.3,str(j+1)) for j in range(6)],29)
    txt(x-100,y-h/2,"发生概率",42,r=90)
    txt(x+149,y+76,"脉冲次数",37)
    for j,c in enumerate([ctrl,red]):
        dx=203 if i and j else 298
        path(list(zip(x+np.array([0,.29,.65,1])*dx,fits[j])),c)
        q=list(zip(x+np.arange(len(groups[j]))*57.3,groups[j]))
        line(q,c,5,(27,19))
        u=x+36+9*j
        v=y-h+5+j*37
        seg(u,v,u+67,v,c,5,(26,17))
        txt(u+76,v,["对照","处理"][j]+f"  r={rs[j]}",28,c,a="left")
        for a,b in q+[(u+34,v)]:
            if j: oval(a,b,13,13,c)
            else: box(a-6,b-6,12,12,c)

# 箱线位置由上须、上四分位、中位、下四分位、下须和均值组成。
for x,y,top,ceiling,stats in [
 (1509,1566,1171,2500,[(1210,1375,1444,1488,1533,1412),(1233,1392,1470,1502,1540,1427)]),
 (1838,1566,1171,1000,[(1225,1354,1416,1451,1502,1398),(1293,1388,1423,1456,1502,1410)]),
 (1503,2135,1740,2000,[(1786,1955,2036,2070,2105,2000),(1904,1984,2015,2052,2091,1994)]),
 (1838,2135,1740,1000,[(1811,1942,1994,2031,2079,1976),(1858,1947,2001,2021,2088,1982)])]:
    n=5 if ceiling!=2000 else 4
    frame(x,y,171,395,[(y-395*j/n,str(j*ceiling//n)) for j in range(n+1)],[(x+43,"对照"),(x+128,"处理")],26)
    txt(x-103,y-198,"持续时间（秒）" if ceiling==1000 else "幅度（相对单位）",40,r=90)
    for j in range(n): seg(x-6,y-395*(j+.5)/n,x,y-395*(j+.5)/n)
    for j,(a,b,m,d,e,f) in enumerate(stats):
        u=x+43+j*85
        c=[ctrl,red][j]
        v=np.interp(rng.random((185 if y<2000 else 72)//(1+int(y>2000 and j))),[0,.025,.08,.25,.5,.75,1],[top+6,a,(a+b)/2,b,m,d,e])
        jitter=rng.uniform(-1,1,len(v))*np.interp(v,[top,b,m,e],[3,27,35,17])
        ax.scatter(u+jitter,v,s=8,marker='D',fc='#cdcdcd',alpha=.87,ec='none',zorder=2)
        for t in [a,e]: seg(u-5,t,u+5,t,c)
        seg(u,a,u,b,c)
        seg(u,d,u,e,c)
        box(u-34,b,68,d-b,"none",c,5)
        seg(u-34,m,u+34,m,c)
        box(u-6,f-6,12,12,"none",c,2.5)

for i,(x,y,rows,values,notes) in enumerate([
 (2291,1473,[1175,1238,1325,1386,1473],[1443,1431,1347,1236,1341,1335],["0.59","1.21","0.94"]),
 (2294,2043,[1745,1820,1895,1969,2043],[2034,2034,1890,1862,1898,1903],["0.27","1.2","0.94"])]):
    seg(x,rows[2],x+487,rows[2],dur,5,(14,11))
    frame(x,y,487,298,list(zip(rows,[['2','1.5','1','0.75','0.5'],['4','2','1','0.5','0.25']][i])),[(x+40.5+81*j,str(j%2+1)) for j in range(6)],40)
    txt(x-139,y-149,"变化倍数",47,r=90)
    txt(x-75,y+52,"重复编号",36)
    for j,c in enumerate([freq,amp,dur]):
        u=x+81+162*j
        seg(u-45,y+66,u+55,y+66)
        txt(u+9,y+98,['频率','幅度','时长'][j],41,c,True)
        v=y-334+i*50
        txt(u-8,v,notes[j],42,c)
        if j==0 or (j==2 and i==0): arrow(u+54,v-28,u+54,v+20,'k',5,22)
        elif i and j==1: arrow(u+26,v+21,u+26,v-27,'k',5,22)
        else: seg(u+39,v,u+62,v)
        for l in range(2):
            z=2*j+l
            a,b=u-40.5+l*81,values[z]
            h=[[12,13,20,26,11,14],[5,6,18,14,10,9]][i][z]
            seg(a,b-h,a,b+h,c,3)
            for t in (b-h,b+h): seg(a-3,t,a+3,t,c,2)
            box(a-9,b-9,18,18,c)

heat=[[-.9,.20,0],[-.9,0,-.2],[-.38,.29,.05],[-.69,.04,-.38],[-.99,.24,-.08],[-.80,.20,-.06],[-1.96,.18,-.06],[-1.18,.3,.02],[-.16,-.45,-.23],[-.69,-.43,-.23],[-.34,-.45,-.43],[-.4,-.5,-.06],[-.4,.02,.07],[-.08,-.23,.02],[-.89,-.34,.3]]
stars=['320','404','240','404','421','401','410','420','044','444','024','240','100','040','423']
txt(1300,2390,"扰动条件",51,b=True)
for j,s in enumerate(["脉冲发生频率","脉冲信号幅度","脉冲持续时间"]):
    txt(1683+j*254,2315,s,46,b=True,r=40)
for i,row in enumerate(heat):
    y=2451+78*i
    txt(1338,y+39,f"工况 {i+1:02}",53)
    for j,val in enumerate(row):
        x=1510+253*j
        box(x,y,253.5,78.5,cmap(.5+val/4))
        n=int(stars[i][j])
        txt(x+126,y+40+5*bool(n),"*"*n if n else "不显著",52 if n else 39)
for i,(s,y,h) in enumerate([("模块间相互作用（耦合单元）",2513,47),("信号调节单元",2723,84),("调节因子",2873,0),("启动模块识别",2983,47),("初始模块组装与运行单元接入",3160,96),("运行启动",3330,0),("脱离启动区",3461,47),("解除暂停",3581,0)]):
    txt(1132,y,s,53,'k' if i<3 else purple,True,a="right")
    if h:
        line([(1175,y-h),(1158,y-h+2),(1158,y-2),(1141,y),(1158,y+2),(1158,y+h-2),(1175,y+h)],blue,4)
for j in range(400):
    box(2477,2712+2*j,34,2.4,cmap(1-j/399))
for i,s in enumerate(["2","0","-2"]):
    y=2712+399*i
    seg(2460,y,2478,y,'k',4)
    txt(2440,y,s,52,b=True,a='right')
txt(2568,3111,"以 2 为底的对数（处理值 / 对照值）",46,r=90)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)
