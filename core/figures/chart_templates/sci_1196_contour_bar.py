# -*- coding: utf-8 -*-
"""多工况测量结果复刻。数据根据图示估读，区域示意图由解析场绘制。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle
from matplotlib.colors import LinearSegmentedColormap, to_rgb
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
W,H = 2912,3447
fig = plt.figure(figsize=(W/200,H/200))
ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
palette = list(get_palette("auto")) if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS") else []
cmap = plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "viridis")
def color(i,default):
    if palette:
        return palette[i%len(palette)]
    return cmap((i%13)/13) if os.getenv("NMA_FIG_CMAP") else default

black="#080808"
gray,pink,red,brick,orange,yellow = [color(i,c) for i,c in enumerate(["#606060","#ff7975","#de0000","#a01300","#ff9000","#ffd171"])]
groups=[gray,pink,red]
names=["基准组","中度组","高度组"]
def txt(x,y,s,size=33,ha="center",c=black,rot=0,bold=False):
    ax.text(x,y,s,fontsize=size*.36,ha=ha,va="center",color=c,rotation=rot,
            fontweight="bold" if bold else "normal",linespacing=1.02,zorder=10)
def line(x,y,u,v,c=black,w=2.7):
    ax.plot([x,u],[y,v],color=c,lw=w*.36,solid_capstyle="butt",zorder=5)
def rect(x,y,w,h,c,edge="none",lw=2.7):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=edge,lw=lw*.36,zorder=2))
def point(x,y,r,c,alpha=1,edge="none",m="o"):
    ax.scatter(x,y,s=(2*r*.36)**2,marker=m,facecolor=c,edgecolor=edge,lw=1,alpha=alpha,zorder=4)
def arrow(x,y,u,v,c=black):
    ax.arrow(x,y,u-x,v-y,width=2.8,head_width=13,head_length=23,color=c,lw=0,length_includes_head=True)
def sig(x,u,y,label="*"):
    line(x,y,u,y)
    txt((x+u)/2,y-20,label,26 if label=="无显著差异" else 34,bold=label.startswith("*"))
def timeline(x,y,ticks,labels):
    point(x,y,11,black)
    line(x,y,ticks[-1],y,black,7)
    for xx,t in zip(ticks,labels):
        line(xx,y-11,xx,y+11,black,7)
        txt(xx,y+34,t,36)
def unit(x,y,hot=False):
    # 带探头与软线的测量单元
    t=np.linspace(0,1,80)
    ax.plot(x-49+48*t-32*np.sin(t*np.pi),y+40-30*t,c=black,lw=1.6)
    ax.add_patch(Polygon(np.array([[-48,21],[-42,-8],[-23,-30],[15,-30],[35,-22],
        [58,-21],[77,-2],[73,6],[46,6],[32,17],[-25,24]])+[x,y],fc=black))
    for dx in [-29,25]:
        rect(x+dx,y+16,19,10,black)
    point(x+57,y-9,3,"white")
    point(x+46,y-25,8,red if hot else black)
    if hot:
        for r in range(9,22,2):
            point(x+46,y-25,r,red,.09)
def field(x,y,w,c,k):
    t=np.linspace(-1,1,85)
    a,b=np.meshgrid(t,t)
    f=(a*a+b*b)**.5+.05*np.cos(5*a)+.03*np.sin(9*b+a*5)
    g=.74-.12*f+.065*np.cos(11*a+3*b)*np.cos(7*b)+.045*np.sin(26*f+k)
    g+=np.random.default_rng(k).normal(0,.026,g.shape)
    g=np.ma.masked_where(f>.99,g)
    ax.contourf(x+w*a/2,y+w*.36*b,g,levels=np.linspace(.38,1,25),cmap="gray",extend="both")
    theta=np.linspace(0,2*np.pi,100)
    r=[.244,.20,.23,.14,.197,.226,.268][k]*(1+.09*np.sin(5*theta+k)+.055*np.sin(8*theta))
    xx=x+w*(.23+r*np.cos(theta))
    yy=y+w*r*np.sin(theta)*1.18
    ax.fill(xx,yy,color="white",alpha=.50,zorder=3)
    ax.plot(xx,yy,color=c,lw=1,ls=(0,(2,2)),zorder=4)
def axis(x,y,u,v,step,maximum,caption,offset,dec=0):
    line(x,y,x,v)
    line(x,v,u,v)
    for n in np.arange(0,maximum+.0001,step):
        yy=v-(v-y)*n/maximum
        line(x-18,yy,x,yy)
        txt(x-24,yy,f"{n:.{dec}f}",32,"right")
    txt(x-offset,(v+y)/2,caption,36,rot=90)
    return lambda n:v-(v-y)*np.asarray(n)/maximum
def labels(xs,v,strings=names):
    for x,s in zip(xs,strings):
        line(x,v,x,v+16)
        angle = 45 if len(s) > 3 else 78
        txt(x-7,v+80,s,27,rot=angle)

for s,x,y in zip("ABCDEFGHIJK",[2,759,1400,2,2,632,2096,2,2,1520,1520],[26,26,26,798,1542,1548,1567,2450,2778,2450,2778]):
    txt(x,y,s,54,"left",bold=True)
# A
unit(198,112,True)
txt(144,176,"测量单元 06",33)
txt(337,77,"基准组\n干预组",32)
timeline(320,139,[320,492],["第 0 天","第 3 天"])
arrow(488,202,488,259)
txt(378,276,"状态偏离程度评分",37)
for i,(x,c,s) in enumerate([(302,pink,"中度\n57%"),(468,red,"高度\n43%")]):
    field(x,356,114,c,i)
    txt(x,427,s,28,c=c)
    line([189,398][i],461,[393,553][i],461,c)
rect(185,475,211,47,pink)
rect(185,475,211,47,"#ffffff70")
rect(396,475,157,47,brick)
line(185,451,185,545)
line(185,545,553,545)
for i in range(9):
    x=185+46*i
    line(x,545,x,551+4*(i%2==0))
    if not i%2: txt(x,570,str(int(i*12.5)))
txt(369,610,"各偏离等级的样本占比（%）",30)
# B
line(892,76,892,578)
for i in range(4):
    y=557-144.5*i
    line(885,y,892,y)
    txt(882,y,str(100*i),32,"right")
txt(794,320,"指标丰富度",38,rot=90)
samples=[[37,43,46,50,52,81,89,91,119],[3,5,10,13,27,34,41,94],[2,3,4,5,6,7,8,9],
         [123,158,163,179,218,229,235,240,245],[142,194,208,222,232],[162,220,232]]
for j,x in enumerate([988,1170]):
    rect(x-81,43,162,41,"none",black)
    txt(x,62,["类型甲","类型乙"][j],32)
    line([892,1074][j],578,[1037,1239][j],578)
    for i,c in enumerate(groups):
        xx=924+j*187+42*i
        line(xx,578,xx,585)
        ys=557-1.445*np.array(samples[j*3+i])
        point(xx+np.random.default_rng(j+i).uniform(-3,3,len(ys)),ys,14 if j else 10.6,c,.59 if j and i==2 else .36,m="^" if j else "o")
        ym=[484,528,550,235,258,241][j*3+i]
        line(xx-8,ym,xx+8,ym,black,4)
for x,u,y,s in [(923,970,369,"**"),(925,1023,335,"****"),(977,1032,295,"无差异"),(1102,1159,179,"无差异"),(1099,1213,153,"无差异"),(1158,1216,124,"无差异")]:
    line(x,y,u,y)
    txt((x+u)/2,y-16,s,21 if s=="无差异" else 33,bold=s!="无差异")
# C
rect(1480,44,542,533,"none","#404040")
for x,y,u,v in [(1481,318,2021,318),(1826,45,1826,576)]:
    ax.plot([x,u],[y,v],lw=.85,color="#eaeaea",zorder=2)
for i in range(-2,2):
    x=1826+120*i
    line(x,578,x,584)
    txt(x,600,str(i))
    if i>=-1:
        y=318-149*i
        line(1474,y,1480,y)
        txt(1470,y,str(i),32,"right")
txt(1778,640,"排序轴 1",38)
txt(1425,298,"排序轴 2",38,rot=90)
dots=[[(1788,325),(1802,319),(1789,337),(1791,346),(1797,331),(1799,341),(1802,337),(1826,341)],
      [(1715,68),(1730,99),(1771,138),(1760,218),(1779,311),(1795,321),(1806,353),(1819,335)],
      [(1505,553),(1567,485),(1672,171),(1663,295),(1686,326),(1745,327)],
      [(1879,305),(1880,319),(1884,324),(1899,301),(1904,318),(1893,332),(1903,331),(1923,337),(1968,350),(1974,330)],
      [(1907,286),(1931,308),(1965,298),(1991,332),(1998,348)],[(1912,423),(1944,335),(1964,375)]]
for i in [1,2,0,4,5,3]:
    x,y=zip(*dots[i])
    point(x,y,11 if i>=3 else 8,groups[i%3],.74,m="^" if i>=3 else "o")
for j,x in enumerate([2061,2271]):
    txt(x-18,58,["运行工况","样本类型"][j],36,"left")
    for i,s in enumerate(["类型甲","类型乙"] if j else names):
        point(x,105+i*40,10,black if j else groups[i],m="^" if j and i else "o")
        txt(x+19,103+i*40,s,31,"left")
for i,s in enumerate(["工况","样本类型","交互作用"]):
    txt(2038,364+80*i,s,32,"left")
    txt(2038,404+80*i,"R² = %.2f,  $p$ = 0.001"%[.15,.33,.55][i],33,"left")
# D
cm = cmap if os.getenv("NMA_FIG_CMAP") else LinearSegmentedColormap.from_list("effect",["#080808","#d1d1d1","#e9977f","#e66f47","#c53435"])
values=[[8.45,-12.85,-12.9,-13.5,-13.8,-14.75,-14.75,-14.94,-15.15,-15.2,-15.3],
        [8.5,5,-6,-6.2,-6.9,-7.1,-10.27,-12.25,-13.8,-14,-14.2,-14.3]]
levels=[[.50,.78,.99,.99,.99,.58,.98,.92,.99,.92,.65],[.10,.10,.10,.055,0,.10,.10,.10,.10,.10,.10,.10]]
families=["输入信号处理模块","门控信号处理模块","反馈调节模块","输出控制模块","通道校准模块","增益控制模块"]
metrics=["输入端平均响应幅度","门控信号稳态传输效率","通道 27873 分量 40307","通道 27885 分量 40319","通道 14001 分量 21428","通道 1576 分量 2167","动态响应延迟","反馈信号峰值恢复时间","反馈信号波动幅度","稳态信号传输效率","通道 24132 分量 35935","反馈调节周期平均值","输出端峰值幅度","双通道相位差","独立测量单元 013 的反馈信号平均响应强度","通道 27861 分量 40295","动态响应频率","增益信号稳态幅度"]
for j,(x,z,u,dx) in enumerate([(851,1042,1162,11.94),(2373,2523,2617,9.38)]):
    txt([306,1584][j],833,"模块类别",36)
    txt([701,2242][j],833,"测量指标",36)
    txt([1056,2610][j],833,["基准组与高度组比较","中度组与高度组比较"][j],37)
    arrow(z-3,873,x+6,873,pink if j else "#999999")
    arrow(z+3,873,u-6 if not j else u+33,873,red)
    line(x,881,x,1365)
    line(x,1365,u,1365)
    for i,v in enumerate(values[j]):
        y=902+i*(40 if j else 43.8)
        h=35 if j else 39
        rect(z,y-h/2,v*dx,h,cm(levels[j][i]))
        line(x-11,y,x,y)
        fid=([0,1]+[2]*9,[0,2,3,2,2,2,4,2,2,5,2,2])[j][i]
        mid=([*range(11)],[0,11,12,10,13,14,15,16,6,17,8,9])[j][i]
        txt([398,1705][j],y-2,families[fid],32,"right")
        txt(x-17,y-2,metrics[mid],31,"right")
    for n in range(-15,11,5):
        xx=z+n*dx
        line(xx,1365,xx,1375)
        txt(xx,1394,str(n),29)
    txt((x+u)/2,1437,"变化倍数对数（底数 2）",30)
txt(2803,1080,r"$-\log_{10}(q)$",34)
for i in range(128):
    rect(2736,1125+i*1.56,35,1.75,cm(1-i/127))
for i in range(7):
    y=1125+i*28.5
    line(2736,y,2744,y,"white")
    line(2763,y,2771,y,"white")
    if i%2==0: txt(2778,y,str(2.-i*.25),31,"left")
# E
def errorbar(x,y,h,w=26,c=black):
    line(x,y-h,x,y+h,c)
    for a in [y-h,y+h]:line(x-w/2,a,x+w/2,a,c)
def cloud(x,ys,c,dx,r=10,edge="none",alpha=1):
    point(x+np.array(dx),ys,r,c,alpha,edge)
scale=axis(218,1605,448,2109,2,10,"甲类样本信号强度对数\n（输入信号处理模块）",106)
labels([265,332,399],2109)
for i,(x,y,h) in enumerate([(265,2034,95),(332,2036,101),(399,1819,108)]):
    rect(x-24,y,48,2109-y,[color(0,"#bfbfbf"),pink,color(2,"#bb1e2d")][i])
    errorbar(x,y,h)
    ys=[[1918,1921,1961,2109,2109,2109,2109],[1907,1946,2109,2109,2109,2109,2109],[1663,1728,1740,1785,1868,1861,1923,1983]][i]
    cloud(x,ys,black,[[-4,5,0,-14,-5,5,14],[0,0,-14,-6,0,6,14],[0,-14,14,0,-14,14,0,0]][i])
sig(265,399,1610)
sig(332,399,1647)
line(255,1647,324,1647)
txt(289,1629,"无差异",21)
# F
line(790,1569,790,2190)
line(790,2190,947,2190)
for y,t in [(2190,"0"),(1976,"0.5"),(1762,"1")]:
    line(784,y,790,y)
    txt(774,y,t,31,"right")
txt(696,1874,"目标信号的标准化强度（每百万次）",36,rot=90)
labels([816,868,920],2190)
stack=[color(i,c) for i,c in enumerate(["#f9a91e","#f39d7f","#009c84","#51b9cd","#df0000","#e64b35","#e5e8ac","#91d1c2","#05462a","#53414b","#7e6148","#808184","#dddddd"])]
txt(1004,1587,"各模块对目标信号的贡献",36,"left")
for i,s in enumerate(["门控信号处理模块  ·  门控信号稳态传输效率","输入信号处理模块  ·  输入端平均响应幅度","滤波处理模块  ·  通道 0968 的滤波强度","回路控制模块  ·  回路信号平均响应幅度","回路控制模块  ·  动态增益","反馈调节模块  ·  反馈调节周期平均值","反馈调节模块  ·  通道 14014 分量 21441","反馈调节模块  ·  通道 24132 分量 35935","反馈调节模块  ·  通道 14001 分量 21428","反馈调节模块  ·  独立测量单元 013 的反馈信号平均响应强度","反馈调节模块  ·  通道 1576 分量 2167","未分类","其他"]):
    y=1630+i*36.8
    rect(1004,y-14,29,29,stack[i])
    txt(1045,y-2,s,30,"left")
for x,parts in zip([796,848,900],[[4,0,6,0,0,95,11,31,10,6,15,13,9],[10,0,0,0,0,0,0,8,6,18,8,40,5],[0,80,0,10,8,13,0,5,0,0,0,484,21]]):
    y=2190
    for k in reversed([4,1,0,2,8,6,10,7,9,5,3,11,12]):
        y-=parts[k]
        if parts[k]:rect(x,y,39,parts[k],stack[k] if k!=11 else gray)
# G
scale=axis(2306,1580,2489,2121,.5,2,"甲类样本信号浓度\n（单位/克）",126,1)
labels([2342,2397,2452],2121)
for x,c,ys,ym in [(2342,color(0,"#aaa"),[2065,2091,2097,2101],2092),(2397,pink,[2086,2093,2096,2102],2095),(2452,brick,[1614,1913,1968,1996,2046,2089,2093],1976)]:
    cloud(x,ys,c,[0]*(len(ys)-2)+[5,-5],13.5)
    line(x-18,ym,x+18,ym,black,5)
sig(2344,2458,1553)
sig(2400,2457,1593)
line(2336,1593,2393,1593)
txt(2365,1575,"无差异",21)
# H and J
for j,(x,y,ticks,days,arrows) in enumerate([(317,2631,[317,521,601,870,984,1183],["-18","-15","-14","-3","0","+3"],[521,601,870]),(1830,2625,[1830,2009,2199,2396],["-14","-7","0","+3"],[*np.arange(1866,1985,29.5),*np.arange(2043,2162,29.5)])]):
    unit(x-82 if not j else x-93,y-51)
    txt(x-123,y-112,"测量单元 06",34)
    timeline(x,y,ticks,days)
    txt(x-92,y+34,"天数",35)
    c=[pink,orange][j]
    txt(arrows[0]-36,y-143,["输入方案\n标准信号或修正信号","输入方案\n对照、乙或丙"][j],34,"left",c)
    for xx in arrows:arrow(xx,y-91,xx,y-15,c)
    for xx,t in zip(ticks[-2:],["干预","评估干预后\n系统状态"]):
        txt(xx-34 if t=="干预" else xx-67,y-124,t,34,"left")
        arrow(xx,y-91,xx,y-15)
txt(415,2576,"初始状态\n预处理",32)
def pale(c,k=.53):
    return 1-(1-np.array(to_rgb(c)))*k
conditions=["对照组","方案乙","方案丙"]
cc=[black,orange,yellow]
for i,c in enumerate(cc):
    point(2715,2515+i*52,17,pale(c,.38 if not i else .53),edge=c)
    txt(2747,2515+i*52,conditions[i],32,"left")
# I and K
for j,(x,y,w) in enumerate([(150,2896,127),(1683,2897,143)]):
    for i,t in enumerate(conditions if j else ["标准信号","修正信号"]):
        yy=y+i*155
        txt(x,yy-69,t,36)
        field(x,yy,w,cc[i] if j else [black,pink][i],2+j*2+i)
    txt([539,2038][j],[2765,2789][j],"第 3 天",33)
    if not j:
        scale=axis(433,2820,652,3280,20,80,"偏离区域体积（毫米³）",99)
        xx=[495,589]
        labels(xx,3280,["标准信号","修正信号"])
        ys=[[2835,2848,2885,2910,2938,2991,3052],[2968,3005,3034,3037,3098,3186,3224]]
        sig(495,591,2820,"**")
    else:
        scale=axis(1950,2831,2139,3281,20,120,"偏离区域体积（毫米³）",114)
        xx=[1988,2044,2101]
        labels(xx,3281,conditions)
        ys=[[3016,3021,3066,3135,3142,3170,3180,3189,3250,3256],
            [2941,2998,3037,3093,3117,3141,3149,3177,3197,3205,3214],
            [2884,2998,3016,3020,3028,3070,3090,3107,3164]]
        sig(1987,2101,2867)
        line(1989,2922,2047,2922)
        txt(2018,2903,"无差异",22)
    for i,xc in enumerate(xx):
        c=cc[i] if j else [black,pink][i]
        top,err=([(3144,85),(3117,92),(3043,80)] if j else [(2925,81),(3082,95)])[i]
        width=36 if j else 58
        rect(xc-width/2,top,width,3280-top,pale(c,.4 if i==0 else .5),c)
        errorbar(xc,top,err,width*.58,c)
        offsets=([[-22,22,0,0,0,0,0],[0,0,-22,22,0,0,0]],
                 [[5,-5,0,5,-5,0,9,0,5,-5],[0,0,0,0,0,9,0,0,0,9,-9],[0,0,10,-10,0,0,10,0,0]])[j][i]
        cloud(xc,ys[i],pale(c,.4 if i==0 else .78) if j else c,offsets,9,c if j else "none",.9)
        if not j:
            point(1180,2821+i*44,15,pale(c,.36),edge=c)
            txt(1201,2821+i*44,["标准信号","修正信号"][i],32,"left",c)
scores=[
    [[[25,24,24,22,12,11,9],[24,10,9,8,7,5,4]],[[23,22,15,15,15,11,8],[18,7,7,7,6,5,4]],[[25,19,18,17,11,9,2],[13,9,5,4,4,4,3]]],
    [[[19,17,16,16,13,12,9,9,6,6,2],[26,20,18,17,16,15,13,13,11,4,1],[24,23,20,18,17,17,16,15,10]],
     [[21,15,8,8,8,6,5,4,4,3,3],[37,23,18,17,15,13,12,8,8,2,1],[29,24,21,18,14,14,13,11,6]],
     [[18,12,9,6,5,5,5,4,3,3,2,1],[30,22,21,19,14,12,7,7,7,3,3],[29,27,17,16,11,9,9,8]]]]
for j,days in enumerate(scores):
    x,y,u,v,step,m=(2283,2815,2912,3281,10,40) if j else (851,2800,1152,3276,5,30)
    scale=axis(x,y,u,v,step,m,"系统状态评分",89)
    for i,data in enumerate(days):
        center=([896,1001,1106],[2381,2597,2813])[j][i]
        line(center,v,center,v+19)
        txt(center,v+39,str(i+1),32)
        for k,a in enumerate(data):
            c=cc[k] if j else [black,pink][k]
            xx=center+([-19,19],[-59,0,59])[j][k]
            dx=[]
            for b in range(len(a)):
                occupied=[dx[r] for r in range(b) if abs(a[r]-a[b])<=j]
                dx.append(next(o for o in [0,-13,13,-23,23] if o not in occupied))
            cloud(xx,scale(a),pale(c,.40 if not k or not j else .78),dx,7 if j else 9.5,c)
            ym=scale(np.median(a))
            line(xx-(24 if j else 16),ym,xx+(24 if j else 16),ym,black,5.5)
        if j:
            line(center-60,2834,center,2834)
            txt(center-30,2817,"无差异",21)
            sig(center-60,center+60,2794,"*" if i else "无显著差异")
        else:
            line(center-20,2863,center+20,2863)
            txt(center,2844,"*" if i!=2 else "无差异",35 if i!=2 else 22)
    txt((x+u)/2,v+78,"时间（天）")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
