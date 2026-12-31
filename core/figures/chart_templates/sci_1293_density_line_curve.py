# -*- coding: utf-8 -*-
"""分组状态与排序统计。曲线和误差按图形估读，分布为确定性模拟。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch
from scipy.interpolate import PchipInterpolator
import numpy as np
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
rng=np.random.default_rng(8829)
colors=["#6b5ad4","#ff0000","#fbb043","#00ace3","#2074ff","#00cf59","#e700df","#955e00","#ff766b","#7c80ff"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
vio,red,gold,cyan,blue,green,pink,brown,salmon,lav=colors
cmap=plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "hsv")
W,H=2167,1527
fig=plt.figure(figsize=(W/120,H/120))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
K="#171518"
def t(x,y,s,c=K,size=20,ha="center",rot=0,bold=False):
    ax.text(x,y,s,color=c,fontsize=size*.6,ha=ha,va="center",rotation=rot,
            fontweight="bold" if bold else "normal",zorder=10)
def line(x,y,c=K,w=1.4,**kw):
    ax.plot(x,y,c=c,lw=w*.6,solid_capstyle="butt",**kw)
def seg(a,b,x,y,*args,**kw):
    line([a,x],[b,y],*args,**kw)
def box(x,y,w,h,c="white",edge=K,lw=1.2,alpha=1):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=.6*lw,alpha=alpha))
def dot(x,y,r,c,edge=K,w=1.3):
    ax.add_patch(Circle((x,y),r,fc=c,ec=edge,lw=w*.6,zorder=4))
def arrow(x,y,a,b,c=K,w=2):
    ax.add_patch(FancyArrowPatch((x,y),(a,b),arrowstyle="-|>",mutation_scale=10,lw=.6*w,color=c,zorder=3))
def smooth(xs,ys,c,w=2,**kw):
    xx=np.linspace(xs[0],xs[-1],160)
    line(xx,PchipInterpolator(xs,ys)(xx),c,w,**kw)
def axes(l,r,top,bottom,xlim,ylim,xt,yt,xlabel,ylabel,fmt="g"):
    X=lambda x:l+(np.asarray(x)-xlim[0])*(r-l)/(xlim[1]-xlim[0])
    Y=lambda y:bottom-(np.asarray(y)-ylim[0])*(bottom-top)/(ylim[1]-ylim[0])
    line([l,l,r],[top,bottom,bottom])
    for v in xt:
        seg(X(v),bottom,X(v),bottom+8)
        t(X(v),bottom+25,str(v))
    for v in yt:
        seg(l-9,Y(v),l,Y(v))
        t(l-16,Y(v),format(v,fmt),ha="right")
    t((l+r)/2,bottom+57,xlabel)
    t(l-65,(top+bottom)/2,ylabel,rot=90)
    return X,Y
for label,x,y in zip("abcdefgh",[3,1068,1640,3,0,605,1116,1592],[14,14,14,597,1024,1024,1024,1024]):
    t(x,y,label,"black",32,"left",bold=True)

# a 数据序列与矩阵状态图标
def signal(x,y,w,h,c,phase):
    u=np.linspace(0,1,180)
    val=.52+.31*np.sin(8*u+phase)+.11*np.sin(29*u+phase)
    for j in range(3):
        line(x+w*u,y+h*(val+.09*j*np.sin(12*u)),c,4-j,alpha=1-.27*j)
    for i in range(0,180,22):
        dot(x+w*u[i],y+h*val[i],3,c,K,.8)
def matrix(x,y,count,c):
    for i in range(45):
        row,col=divmod(i,9)
        dot(x+col*15,y+row*15,6,c if (i*17)%45<count else "white")
for x,col,levels in [(41,vio,[(212,"未聚合",0),(478,"已聚合",28)]),(565,red,[(162,"未聚合",0),(303,"部分聚合",22),(476,"已聚合",29)])]:
    arrow(x,479,x,48)
    t(x-27,265,"状态评分",rot=90)
    for j,(yy,label,n) in enumerate(levels):
        seg(x+14,yy,x+101,yy,col,4)
        seg(x+109,yy,1576,yy,col,2.4,alpha=.48,ls=(0,(4,3))) if n!=28 and n!=29 else None
        t(x+58,yy-21,label,col)
        signal(x+112,yy-121,158,114,col,j+1)
        matrix(x+300,yy-98,n,col)
        t(x+435,yy-66,f"{n}/45",ha="left")
t(220,296,"高度协同\n整体切换",vio)
t(390,249,"状态分类")
seg(325,262,455,262)
for j,s in enumerate(["已标记","未标记"]):
    dot(332,283+30*j,9,lav if not j else "white")
    t(351,283+30*j,s,ha="left")
rank="序号（按差值排序）"
score="指标差值（单位）"
# b 两种排序轮廓
X,Y=axes(1149,1585,63,475,[1,46],[0,7],range(1,42,10),range(8),rank,score)
smooth(X([1,3,12,16,19,21,23,26,31.3]),Y([5.42,5.22,4.82,4.51,3.82,3.43,2.94,2.63,2.16]),red,7)
smooth(X([1,4,12,22,28,33,37.3]),Y([4.67,4.53,4.34,4.13,3.95,3.68,3.05]),vio,7)
for x,y,c in [(1157,162,red),(1171,211,vio),(1353,303,red)]:
    arrow(x,477,x,y,c)
for x,y,c in [(1405,239,vio),(1417,336,red)]:
    seg(x,y,x,465,c,1,ls=":")
    arrow(x,446,x,478,c,4)
t(1200,138,"总差值",red)
t(1227,237,"总差值",vio)
t(1291,391,"局部变化\n对应差值",red)
t(1523,415,"预计标记数量\n（按状态评分\n阈值估算）")
# c 多组模拟分位轨迹
X,Y=axes(1730,2166,63,475,[1,62],[0,11],range(1,62,10),range(0,11,2),rank,score)
t(1946,41,"排序轮廓示例\n共 3,590 组\n序列长度为 28 至 64")
for j in range(430):
    n=rng.integers(28,56)
    a=rng.uniform(2.1,9.3) if j else 10.0
    b=rng.uniform(.75,1.95)
    k=rng.uniform(.27,.81)
    u=np.linspace(0,1,n)
    fall=rng.uniform(.04,.64)
    z=1/(1+np.exp(-(u-k)*rng.uniform(17,100)))
    v=(1-fall)*(.28*u**.35+.72*u**1.46)+fall*z
    v+=np.cumsum(rng.exponential(.002,n))
    v=(v-v[0])/(v[-1]-v[0])
    line(X(np.arange(n)+1),Y(a-(a-b)*v),cmap(rng.random()),4.5)

# d 通用编号数据流示意
for x,label in [(85,"（1）数据目录"),(590,"（2）分组合并与索引"),(1077,"（3）特征对比"),(1490,"（4）联合分布与信号分析")]:
    t(x,599,label,ha="left")
for y,s in [(714,"集合一"),(849,"集合二")]:
    t(28,y,s,rot=90)
for j in range(20):
    x=81+j%5*51
    y=657+j//5*68
    c=colors[(j*3+4)%10]
    for k,h in enumerate(rng.integers(9,42,5)):
        box(x+8*k,y+41-h,6,h,c,c,.6,.28 if j%3==0 else .86)
    t(x+18,y+52,f"{j+1:02}",c,15)
t(203,950,"15,715 个数据单元")
for i in range(9):
    t(371,665+17*i," ".join(map(str,rng.integers(0,10,9)))+" …",colors[(i+4)%10],14,"left")
arrow(369,826,501,846)
for x,y,c in [(541,798,green),(576,772,salmon),(612,793,gold),(575,823,cyan)]:
    dot(x,y,17,"white","#494949",4)
    ax.add_patch(matplotlib.patches.Arc((x,y),34,34,theta1=270,theta2=370,lw=3,color=c,zorder=5))
t(585,892,"索引集合\n按编号分组")
arrow(580,746,605,704)
dot(664,684,54,"#eeeeee","#798b98")
def cluster(x,y,r):
    for k in range(36):
        a=k*2.4
        d=r*np.sqrt(k/36)
        dot(x+d*np.cos(a),y+d*np.sin(a),r*.145,colors[k%10],"white",.45)
cluster(664,684,36)
arrow(679,745,709,786)
for j in range(5):
    box(712,823+j*12,88,11,gold if j>1 else "#dceaf0","#8c979a",.9)
    for k in range(3):
        dot(720+7*k,829+j*12,1.5,K,K,.3)
t(752,932,"统一索引\n合并记录")
arrow(830,923,881,898)
t(885,640,"合并后分组")
dot(886,729,69,"white","#5473a4")
for x,y,c in [(861,700,blue),(919,718,red),(850,743,green),(894,766,gold)]:
    for k in range(17):
        dot(x+rng.normal()*9,y+rng.normal()*7,3,c,"white",.5)
arrow(969,796,1107,796)
t(1037,771,"数据映射")
for j,c in enumerate([blue,red]):
    dot(1062,651+j*27,6,c)
    t(1077,651+j*27,"类别"+str(j+1),ha="left")
for j,(x,y,c) in enumerate([(1233,678,blue),(1178,791,lav),(1233,896,red)]):
    pts=rng.normal(size=(27,2))*[23,24]+[x,y]
    for point in pts:
        for m in np.argsort(np.linalg.norm(pts-point,axis=1))[1:4]:
            line(*np.stack([point,pts[m]]).T,"#bdbdbd",1)
        dot(*point,3.8,c,"white",.5)
for i in range(4):
    arrow(1258,731+16*i,1285,765+16*i)
t(1320,780,"序列号",size=17)
line([1438,1384,1438],[627,784,940],K,2.4)
t(1463,770,"纵向偏移（单位）",rot=90)
t(1665,771,"强度",rot=90)
for j in range(3):
    y=630+j*92
    box(1498,y,147,89)
    box(1686,y,191,89)
    for k in range(5):
        dot(1571+55*np.cos(k*1.26+.5),y+46+32*np.sin(k*1.26+.5),9,"#ededed","white")
    for k,(x,h,c) in enumerate([(1557,44,cyan),(1588,38,green),(1575,55,"#ff9911")]):
        dot(x,y+h+2*j,12 if k<2 else 10,c,"white")
    t(1869 if not j else 1692,y+14,f"第 {j+1} 组",ha="right" if not j else "left")
    for k,c in enumerate([cyan,green,gold]):
        for m in range(18):
            x=1694+57*j+k*21+4.7*m
            if x>1875: break
            h=(73-11*k)*np.exp(-.086*(m-3*j%5)**2)*rng.uniform(.65,1.1)
            line([x-1,x,x+1],[y+87,y+87-h,y+87],c,1)
t(1572,936,"横向偏移\n（单位）")
t(1780,920,"频段")
t(1990,740,"序列一与序列二\n多组分布对照\n\n按编号汇总\n\n统一量纲后\n比较信号强度")

# e 拟合值、误差与分位线
t(284,1027,"拟合各项速率以匹配分布")
X,Y=axes(116,452,1059,1454,[1,46],[-5,10],range(1,47,5),np.arange(-5.,10.1,2.5),"序号（按速率排序）","对数速率（标准单位）",".1f")
for lo,hi,c,name in [(1.5,5.5,blue,"工况一"),(4.5,7.5,gold,"工况二")]:
    box(116,Y(hi),336,Y(lo)-Y(hi),c,"none",0,.20 if c==blue else .28)
    t(411,Y((hi+lo)/2),name,c)
for i,(c,label) in enumerate([("#808080","先验分布"),(red,"后验分布")]):
    seg(126,1078+i*24,171,1078+i*24,c,2)
    t(183,1078+i*24,label,ha="left")
for i,(q,g) in enumerate(zip([95,75,50,25,5],[.94,.84,.74,.84,.94])):
    u=np.linspace(.001,.999,300)
    v=4.85-7*u+1.65*np.log((1.06-u)/(u+.04))*.65-i*1.62
    line(X(1+45*u[v>=-5]),Y(v[v>=-5]),str(g),2.5)
    t(293,1294+i*30,str(q),str(max(.4,g-.27)))
r=np.arange(1,44)
v=PchipInterpolator([1,5,10,16,24,31,34,35,36,37,39,43],[5.8,4.9,4.55,4.2,2.6,2,1.72,1.2,0,-1.15,-2.7,-5.7])(r)
err=np.interp(r,[1,7,14,19,25,33,35,36,43],[.25,.10,.09,.23,.15,.12,.58,1.5,1.7])
for x,y,e in zip(X(r),v,err):
    a,b=Y(y+e),Y(max(-5,y-e))
    seg(x,a,x,b,red)
    for yy in [a,b]: seg(x-4,yy,x+4,yy,red)
    if y>=-5: dot(x,Y(y),2.4,red)
seg(462,1057,462,1455)
for y in (1126,1283): seg(458,y,467,y)
for y,s in [(1092,"速率过低\n难以观测"),(1199,"不同工况下\n可观测的\n速率范围"),(1366,"速率过高\n难以观测")]: t(531,y,s)

# f 重复观测与偏差分布
t(868,1027,"不同数据集间的重复性")
X,Y=axes(679,1054,1067,1453,[1,41],[0,8],range(1,42,5),range(0,9,2),rank,score)
t(946,1065,"样本数 36，重复次数 127")
for i,(lo,q1,mid,q3,hi) in enumerate([(0,.09,.155,.223,.41),(.04,.125,.173,.222,.36)]):
    y=1102+i*43
    xx=lambda u:834+552*u
    t(805,y,["整体差值","全部差值"][i],ha="right")
    seg(xx(lo),y,xx(hi),y)
    for u in [lo,hi]: seg(xx(u),y-7,xx(u),y+7)
    box(xx(q1),y-12,xx(q3)-xx(q1),24,"#bfbfbf","#7f7f7f")
    seg(xx(mid),y-12,xx(mid),y+12)
    line([824,824,1071],[y-15,y+14,y+14])
    for u in [0,.2,.4]:
        seg(xx(u),y+14,xx(u),y+22)
        if i: t(xx(u),y+39,f"{u:g}")
t(948,1214,"绝对偏差中位数（单位）")
for i,(c,ys,n,m) in enumerate([(blue,[7.1,5.8,5.1,3.3,2.77,2.23],8,.19),(gold,[5.2,4.88,4.58,4.14,3.1,2.43],15,.18),(salmon,[4.38,3.99,3.61,2.93,2.45,2.03],14,.15)]):
    for j in range(n):
        xs=np.array([1,8,16,24,30,36.])+rng.normal(0,[0,.5,.68,.88,.62,.62])
        smooth(X(xs),Y(np.array(ys)+rng.normal(0,[.19,.09,.09,.1,.08,.10])),c,1.2)
    y=1366+i*34
    seg(691,y,718,y,c,3)
    t(726,y,f"组 {i+1}（重复 {n} 次，偏差 {m:.2f}）",ha="left")

# g 拟合曲线与独立观测
X,Y=axes(1203,1575,1068,1454,[1,37],[2,10],range(1,37,5),range(2,11,2),rank,score)
seg(1294,1095,1341,1095,K,4)
dot(1318,1126,6,"white","black",5)
t(1349,1095,"联合拟合曲线",ha="left")
t(1349,1126,"独立观测值",ha="left")
t(1567,1179,"均方根误差为 0.53 单位\n（样本数 13）",ha="right")
t(1567,1291,"展示其中 5 组\n（详见补充图 7）",ha="right")
for c,xx,yy,n in [(brown,[1,4,6,11,14,19,20],[9.1,8.33,7.6,6.97,6.3,5.76,5],15),
(cyan,[1,4,9,14,20,26,32,37],[6.91,6.48,6.02,5.4,4.54,3.97,3,2.1],33),
("#8ada83" if not os.getenv("NMA_FIG_PALETTE") else green,[1,7,12,20,24,30],[6.07,5.75,5.61,5.16,4.34,3.44],26),
(pink,[1,7,14,20,26,31],[5.38,4.88,4.07,3.55,2.96,2.25],22),
(gold,[1,8,14,20,26,31,35],[5.25,4.93,4.76,4.54,4.08,3.28,2.4],26)]:
    smooth(X(xx),Y(yy),c,4.7)
    r=np.arange(1,n+1)
    obs=np.interp(r,xx,yy)+rng.normal(0,.076,n)+.28*np.sin(r*.21)-.012*r
    if n==26 and c!=gold: obs[-6:]-=np.linspace(.24,1.14,6)
    for x,y in zip(X(r),Y(obs)): dot(x,y,4.8,c)

# h 分组数量
for x,c,s in [(1816,gold,"集合一"),(1963,cyan,"集合二")]:
    box(x,1046,43,18,c)
    t(x+51,1055,s,ha="left")
line([1773,1773,2123],[1074,1432,1432])
for j in range(5):
    x=1773+87.5*j
    seg(x,1432,x,1441)
    if j in (0,2): t(x,1456,f"{5000*j:,}")
t(1948,1490,"唯一序列数")
for i,(s,n,a) in enumerate(zip(["初始数据集","可靠识别","通过匹配","单一类型","可测量的\n稳定序列","用于建模"],[15715,10205,5778,5546,3590,3465],[10400,6400,3740,3580,1750,1750])):
    y=1104+i*59.6
    t(1762,y,s,ha="right")
    box(1773,y-21.5,.0175*a,43,gold)
    box(1773+.0175*a,y-21.5,.0175*(n-a),43,cyan)
    t(1779+.0175*n,y,f"{n:,}"+(f" ({n/15715:.0%})" if i else ""),ha="left")

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="white")
plt.close(fig)

