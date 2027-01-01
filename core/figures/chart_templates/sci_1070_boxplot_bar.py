# -*- coding: utf-8 -*-
"""八面板对照图。箱线统计量、观测值和趋势由示意图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.colors import to_rgb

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

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal=list(get_palette("auto"))
        return [pal[i%len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.1,.5,.85])
    return "blue","red","#d3d3d3"

blue,red,gray=colors()
def tint(c,v):
    return np.array(to_rgb(c))*(1-v)+v

W,H=2028,2295
fig=plt.figure(figsize=(W/180,H/180))
ax=fig.add_axes([0,0,1,1],xlim=(-5,W+5),ylim=(H+5,-5))
ax.axis("off")
def txt(x,y,s,size=26,r=0,ha="center",**kw):
    ax.text(x,y,s,fontsize=.4*size,rotation=r,ha=ha,va="center",rotation_mode="anchor",**kw)
def line(x,y,X,Y,c="k",w=1.3):
    ax.plot([x,X],[y,Y],color=c,lw=.4*w,solid_capstyle="butt",zorder=1)
def rect(x,t,b,width,c,ec="k"):
    ax.add_patch(Rectangle((x-width/2,t),width,b-t,fc=c,ec=ec,lw=.88,zorder=1))
def dot(x,y,c,d=11,m="o",ec="k"):
    ax.plot(x,y,m,ms=d*.4,mfc=c,mec=ec,mew=.85,zorder=2)
def bracket(x,X,y,L=15,R=None):
    line(x,y,X,y)
    line(x,y,x,y+L)
    line(X,y,X,y+(L if R is None else R))
def p(x,y,s):
    txt(x,y,r"$P$ "+("< "+s[1:] if s.startswith("<") else "= "+s),22)
def star(x,y,n,r=0):
    txt(x,y+4,"*"*n,26,r)
def axes(x,X,t,b,lo,hi,ticks,title,tx,dec=False,base=True):
    def Y(v):
        return b-(b-t)*(v-lo)/(hi-lo)
    line(x,t,x,b)
    if base: line(x,b,X,b)
    for v in ticks:
        line(x-11,Y(v),x,Y(v))
        txt(x-21,Y(v),f"{v:.1f}" if dec and v else f"{v:g}",ha="right")
    txt(tx,(b+t)/2,title,25,90)
    return Y
def group(x,X,y,s):
    bracket(x,X,y,-14)
    txt((x+X)/2,y+26,s,25)
def key(x,y,c,s,m=None):
    if m:
        line(x-16,y,x+16,y,c,2)
        dot(x,y,c,21,m,c)
    else:
        rect(x,y-9,y+9,26,c,"#333333")
    txt(x+26,y,s,25,ha="left")

for ch,(x,y) in zip("abcdefgh",[(0,12),(1608,12),(0,726),(689,726),(1539,726),(0,1561),(724,1561),(1318,1561)]):
    txt(x,y,ch,33,ha="left",weight="black",family="DejaVu Sans")

# 每组依次为五数概括和单次观测
def pair(x,X,t,b,lo,hi,step,title,tx,centers,stats,by,sy,py,n,prob):
    y=axes(x,X,t,b,lo,hi,np.arange(np.ceil(lo/step)*step,hi+.01,step),title+"\n（以方案一为基准）",tx,hi!=3 or b<600)
    for j,(cx,(five,points)) in enumerate(zip(centers,stats)):
        col=[blue,red][j]
        a,q,m,Q,z=map(y,five)
        line(cx,a,cx,z,w=2)
        for k in [a,z]: line(cx-19,k,cx+19,k,w=2)
        rect(cx,Q,q,75,col)
        line(cx-39,m,cx+39,m,w=2)
        for off,v in points: dot(cx+off,y(v),tint(col,.2 if j else .03))
        line(cx,b,cx,b+11)
        txt(cx+4,b+28,["方案一基准","方案二调整"][j],25,45,"right")
    u,v=centers
    bracket(u,v,by,sy-by,15)
    star((u+v)/2,by-18,n)
    p((u+v)/2,py,prob)

pair(143,406,72,515,.5,2,.2,"指标一基础值",29,[218,330],[
([.84,.905,1.016,1.077,1.16],[(0,.84),(0,.92),(0,.99),(11,1.04),(-11,1.05),(0,1.16)]),
([1.465,1.485,1.60,1.68,1.686],[(0,1.465),(0,1.53),(-11,1.675),(11,1.686)])],135,306,75,4,"<0.0001")
pair(615,879,69,514,0,3,.5,"指标一峰值",501,[690,803],[
([.54,.63,.86,1.52,1.57],[(0,.54),(0,.65),(0,.74),(0,.98),(-11,1.51),(11,1.57)]),
([2.08,2.12,2.34,2.64,2.71],[(0,2.08),(0,2.25),(0,2.44),(0,2.71)])],82,267,35,3,"0.0006")
pair(1756,2027,71,514,.5,2,.2,"指标二平均强度",1640,[1833,1949],[
([.79,.83,1,1.17,1.21],[(0,.79),(0,.935),(0,1.07),(0,1.21)]),
([1.09,1.15,1.395,1.525,1.545],[(0,1.09),(0,1.315),(0,1.475),(0,1.545)])],176,290,115,1,"0.038")
pair(156,428,838,1310,0,3,1,"指标三与指标四之比",63,[233,349],[
([.83,.84,.865,1.05,1.105],[(-22,.83),(22,.835),(0,.89),(0,1.105)]),
([1.47,1.51,2.06,2.54,2.56],[(0,1.47),(0,1.605),(-11,2.51),(11,2.56)])],876,1120,803,2,"0.009")

def series(xs,Y,values,errors,c,m,ec):
    ys=np.array([Y(v) for v in values])
    for x,y,v,e in zip(xs,ys,values,errors):
        if e:
            h=Y(v+e)
            line(x,h,x,y,ec,2)
            line(x-11,h,x+11,h,ec,2)
    ax.plot(xs,ys,color=c,lw=.8,marker=m,ms=8.8,mec=c,zorder=2)

Y=axes(1067,1533,70,513,0,600,range(0,601,100),"指标一（单位／分钟）",964)
for v in range(0,81,20):
    x=1067+466*v/80
    line(x,513,x,522)
    txt(x,544,str(v))
txt(1300,582,"时间（分钟）")
for i,x in enumerate([1160,1272,1385]):
    txt(x,89,f"干预{i+1}",24)
    ax.arrow(x,112,0,41,width=1.9,head_width=11,head_length=14,length_includes_head=True,color="k",lw=0)
key(1079,33,blue,"方案一（基准）","o")
key(1302,33,red,"方案二（调整后）","^")
xs=np.linspace(1075,1493,12)
series(xs,Y,[188,175,174,75,69,68,468,357,318,46,46,46],[0]*6+[27,48,55,0,0,0],red,"^","k")
series(xs,Y,[116,112,111,48,45,46,206,178,168,32,28,28],[0]*6+[34,25,20,0,0,0],blue,"o","k")

Y=axes(851,1327,851,1309,0,2,[0,.5,1,1.5,2],"指标一基础值\n（以方案一为基准）",737,True)
labels=["基准组","工况一","工况二"]
for i,(vals,color) in enumerate(zip([[1.04,.94,1.015],[.795,.4,.748],[.916,.83,.87],[1.79,1.635,1.753],[1.155,1.305,1.155],[1,1.175,1.375]],
[np.array(to_rgb(blue))*.75,tint(blue,.34),tint(blue,.75),red,tint(red,.5),tint(red,.88)])):
    x=901+75*i
    line(x,1309,x,1320)
    txt(x+5,1336,labels[i%3],25,45,"right")
    line(x,Y(min(vals)),x,Y(max(vals)),w=2)
    for v in [min(vals),max(vals)]: line(x-13,Y(v),x+13,Y(v),w=2)
    line(x-25,Y(np.median(vals)),x+25,Y(np.median(vals)),w=3.5)
    for dx,v in zip([-15,0,15] if i<5 else [0,0,0],vals):
        dot(x+dx,Y(v),color,19)
for u,v,h,l,r,sx,px,py,n,prob in [
(897,976,1013,26,83,936,996,994,1,"0.025"),(897,1051,966,26,98,976,1037,945,1,"0.014"),
(897,1126,867,77,9,1033,1031,808,4,"<0.0001"),(1127,1201,844,14,130,1135,1214,826,3,"0.0008"),
(1127,1276,792,25,152,1203,1271,774,2,"0.005")]:
    bracket(u,v,h,l,r)
    star(sx,h-18,n)
    p(px,py,prob)
group(840,1074,1451,"方案一")
group(1089,1322,1451,"方案二")
txt(746,1477,"系统一\n分组")

# 堆积柱与独立样本
def bars(x,X,t,b,tx,xs,width,values,points,toperr,err):
    Y=axes(x,X,t,b,0,120,range(0,121,20),"百分比",tx)
    for i,(cx,v,vs,a,e) in enumerate(zip(xs,values,points,toperr,err)):
        rect(cx,Y(100),Y(v),width,gray,"#333333")
        rect(cx,Y(v),b,width,red)
        for q,d in [(100,a),(v,e)]:
            line(cx,Y(q),cx,Y(q+d),"#333333",2.5)
            line(cx-13,Y(q+d),cx+13,Y(q+d),"#333333",2.5)
        for j,h in enumerate(vs):
            dot(cx+([-10,0,10][j] if max(vs)-min(vs)<14 and (b==2133 or i==1) and not (b==2133 and x==240 and i==2) else 0),Y(h),"k",10)
        line(cx,b,cx,b+10)
        if b<1500: txt(cx+4,b+28,labels[max(0,i-1)],25,45,"right")
        else: txt(cx,b+34,["−","+"][i%2])
    if b>1500:
        txt(x-13,b+33,"干预",25,ha="right")
key(1652,734,red,"指标五")
key(1824,734,gray,"指标六（基准）")
bars(1694,2022,837,1310,1591,[1738,1815,1892,1970],50,[23.5,56.8,15.2,21.5],[[15.5,19.8,35],[61,50,58.5],[9,16,20],[14,21.5,29.5]],[6,3.5,3.5,5],[6,3.4,3,4.7])
for x,X,h,l,r,n in [(1738,1814,1040,118,20,2),(1816,1892,1000,23,211,3),(1817,1968,955,31,212,2)]:
    bracket(x,X,h,l,r)
    star((x+X)/2,h-24,n,90)
for x,y,s in [(1766,864,"0.008"),(1856,841,"0.0008"),(1892,799,"0.003")]:
    line(x-50 if y!=799 else x-82,y,x+50 if y!=799 else x+82,y)
    p(x-10 if y==864 else x,y-18,s)
group(1690,1769,1452,"方案一")
group(1778,2017,1452,"方案二")
txt(1596,1477,"指标五\n分组")

for x,s in [(223,"指标五"),(891,"指标五（方案二）")]:
    key(x,1568,gray,"指标六（基准）")
    key(x,1613,red,s)
bars(240,530,1677,2133,145,[279,350,422,493],46,[34,43.5,89,36],[[20.5,38,42.5],[41,46.5,43],[83.5,90.5,93.5],[33.5,41,34]],[7,2,3,2.5],[7,2,3,2.5])
bracket(279,422,1712,300,58)
bracket(422,493,1686,19,279)
star(332,1694,2)
star(457,1669,3)
p(335,1667,"0.001")
p(456,1639,"0.0002")
txt(227,2231,"指标五分组",ha="right")
group(244,368,2201,"方案一")
group(391,515,2201,"方案二")
bars(861,1151,1677,2133,769,[897,970,1042,1114],46,[62.5,29.2,80,78],[[61,63,62],[25,29.5,33],[71.5,96.5,72],[73,87.5,74]],[.8,2,8,5],[.5,2.5,8,5])
bracket(897,971,1840,26,141)
star(934,1811,3,90)
line(879,1717,978,1717)
line(1030,1703,1129,1703)
p(930,1693,"0.0001")
p(1077,1679,"0.85")
txt(849,2231,"配置",ha="right")
group(874,998,2202,"空白")
group(1019,1143,2202,"配置一")

Y=axes(1400,1942,1672,2178,-.5,5,range(6),"指标五与指标六之比",1331,base=False)
line(1430,2208,1942,2208)
xs=np.linspace(1464,1928,8)
for i,x in enumerate(xs):
    line(x,2208,x,2218)
    txt(x,2240,str(i))
txt(1685,2280,"时间（月）")
lblue,lred=tint(blue,.56),tint(red,.5)
for x,y,c,s,m in [(1481,1569,blue,"方案一 对照","o"),(1481,1617,lblue,"方案一 干预","s"),(1690,1569,red,"方案二 对照","^"),(1690,1617,lred,"方案二 干预","v")]:
    key(x,y,c,s,m)
series(xs,Y,[.43,.74,1.04,1.38,1.74,2.59,2.61,2.71],[0,.12,.18,.28,.31,.6,.65,.75],red,"^",red)
series(xs,Y,[.28,.31,.4,.31,.34,.47,.43,.45],[0]*8,lred,"v",lred)
series(xs,Y,[.37,.38,.57,.53,.42,.52,.53,.6],[0,0,.13,.12,.12,.18,.17,.22],lblue,"s",lblue)
series(xs,Y,[.33,.37,.55,.66,.33,.25,.38,.22],[0,0,.15,.2,.07,.08,.12,.1],blue,"o",blue)
for x,(px,py,sy,n,s) in zip(xs[1:],[(1510,2006,2035,2,"0.001"),(1589,1974,2002,2,"0.003"),(1642,1933,1962,3,"0.0002"),(1715,1893,1926,4,"<0.0001"),(1744,1797,1821,2,"0.004"),(1851,1768,1814,2,"0.006"),(1968,1760,1796,1,"0.014")]):
    star(x,sy,n)
    p(px,py,s)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


