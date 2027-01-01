# -*- coding: utf-8 -*-
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle, Ellipse
import numpy as np
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
colors=["#ffa143","#ff9829","#9d9da1","#479bff","#be46dd","#999999","#0000ff","#ff0000","#56a5a9","#6d89c5","#ae8957","#9dc567"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[j%len(pal)] for j in (0,0,2,3,4,1,3,0,1,2,3,4)]
if os.getenv("NMA_FIG_CMAP"):
    colors[8:]=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.18,.85,4))
orange,edge=colors[:2]
rng=np.random.default_rng(8635)
W,H=2905,2771
fig=plt.figure(figsize=(W/240,H/240))
a=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.axis("off")
def line(x,y,w=3,c="black",ls="-",z=3):
    a.plot(x,y,lw=w*.3,color=c,ls=ls,solid_capstyle="butt",zorder=z)
def label(x,y,t,s=39,rot=0,ha="center",c="black",bold=False):
    a.text(x,y,t,ha=ha,va="center",rotation=rot,rotation_mode="anchor",fontsize=s*.3,color=c,weight="bold" if bold else "normal",zorder=8)
def box(x,y,w,h,fc,ec="black",r=15,lw=3,z=2):
    a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",facecolor=fc,edgecolor=ec,lw=.3*lw,zorder=z))
def dots(x,y,d=6,c="black",alpha=1,z=5):
    a.scatter(x,y,s=(d*.3)**2,color=c,edgecolors="none",alpha=alpha,zorder=z)
for t,x,y in zip("ABCDEF",[26,1664,26,1153,2020,21],[26,26,979,979,979,2035]):
    label(x,y,t,59,bold=True)
# 双向数据总线与五个分区
for x,y,tx,ty,bx,by in [(256,278,408,358,565,240),(316,494,522,650,152,633)]:
    box(x,y,382,232,"#daf2f7","#156886",100,2,1)
    label(tx,ty,"数据缓存",46)
    box(bx,by,217,119,"white",r=18,z=4)
    label(bx+108,by+59,"索引模块",44)
line([782,1155],[299,299],5,"#191919",(0,(3,3)))
line([782,986],[299,717],5,"#191919",(0,(3,3)))
line([136,192,264],[488,396,396],5)
line([682,752,813],[649,649,551],5)
for sign,col in [(-1,"#182156"),(1,"#004f82")]:
    line([24,301,353,551,608,881],519+sign*np.array([15,15,53,53,15,15]),5,col)
    for x in [36,201,222,243,645,666,687,709,730,752,864]:
        line([x,x+10],[519+sign*10]*2,5,col)
for x,y,tx,ty in [(132,493,78,431),(810,547,863,615)]:
    box(x-53,y-29,106,58,"#96d6c9","#228d86",14,2,4)
    for u in [-30,0,30]: dots(x+u,y,14,"#e2faf5")
    label(tx,ty,"接口",41)
box(341,485,221,66,"none","#fa7568",30,5,4)
label(452,517,"消息队列",36)
line([663,663,794],[503,415,415],9,"#214263")
a.add_patch(Polygon([(784,400),(814,415),(784,430)],color="#214263"))
label(726,452,"输出",38)
for j,(x,y,w) in enumerate([(1173,184,213),(1060,422,145),(1271,422,145),(1060,640,145),(1271,646,116)]):
    fc=colors[8+max(0,j-1)]
    ec=np.array(matplotlib.colors.to_rgb(fc))*.64
    h=w*.72
    box(x-w/2,y-h/2,w,h,fc,ec,10,2)
    for k in [-1,0,1]:
        a.add_patch(Ellipse((x,y+k*h*.5),w,w*.24,facecolor=fc if k!=0 else "none",edgecolor=ec,lw=.6,zorder=3,alpha=.28 if k==0 else 1))
    label(x,y+3,"分区\n"+str(701+j),30)
def axes(x,y,xend,height,steps,unit=0):
    line([x,x,xend],[y-height,y,y],5.5,z=6)
    for j in range(steps+1):
        p=y-j*height/steps
        line([x-23,x],[p,p],5.5)
        label(x-30,p,str(unit*j) if unit else "$10^{%s}$"%j,40,ha="right")
    label(x- (156 if unit==500 else 181 if unit else 141),y-height/2,"数据块大小（单位）" if unit==500 else "相对基准的归一化响应倍数",39,90)
def tick(x,y,name):
    line([x,x],[y,y+23],5.5)
    label(x+2,y+50,name if y==1651 else name.replace("方案","型").replace("微型甲组","小甲").replace("节点","点"),36 if y==1651 else 32,45 if y==1651 else 55,"right")
def mark(x,y,t):
    label(x,y-31,t,33)
    a.add_patch(Polygon([(x-21,y),(x,y+18),(x+21,y),(x+21,y+18),(x,y+37),(x-21,y+18)],fc=edge,zorder=6))
def bar(x,b,y,e,points):
    a.add_patch(Rectangle((x-28,b),56,y-b,facecolor=orange,ec=edge,lw=.5))
    line([x,x],[y-e,y+e])
    for v in [y-e,y+e]:line([x-14,x+14],[v,v])
    dots(np.full(len(points),x),points)
axes(1812,693,2889,546,5)
label(2334,21,"索引模块",40)
for j,(y,e) in enumerate(zip([271,296,335,399,285,355,225,287,215,292,301,310],[6,5,4,7,4,7,6,5,4,7,11,5])):
    x=1870+87*j
    bar(x,693,y,e,y+np.array([-1.7,.2,1.4])*e)
    tick(x,693,["甲组","微型甲组","乙组","丙组","丁组","微型甲组","乙组","丙组","戊","己","庚","辛"][j])
    if j in [0,4,6,8]:label(x,y-34,["7320倍","5460倍","19480倍","23860倍"][[0,4,6,8].index(j)],28)
line([1865,2564],[119]*2)
line([1865,2191],[211]*2)
label(2216,94,"**",43,bold=True)
label(2040,178,"无显著差异",28)
mark(2219,186,"精简方案")
mark(2569,89,"增强方案")
line([2250,2866],[867]*2)
label(2565,903,"丁组叠加",38)
axes(219,1654,943,547,3,20000)
label(541,1001,"接口",42)
for j,(y,e) in enumerate(zip([1432,1294,1314,1316,1368,1225,1273,1382],[21,34,32,28,36,23,26,28])):
    x=277+86.45*j
    bar(x,1654,y,e,[y-e*1.8,y+(-1)**j*e*.3,y+e*1.65])
    tick(x,1654,["增强方案","节点甲","节点乙","节点丙","节点丁","节点戊","节点己","庚组"][j])
line([277,715],[1125]*2)
label(496,1101,"**",43,bold=True)
mark(711,1082,"旗舰方案")
label(711,1155,"46280倍",28)
line([314,931],[1829]*2)
label(626,1865,"增强方案叠加",38)
axes(1297,1651,1836,545,5)
schemes=["标准方案","精简方案","增强方案","旗舰方案"]
for j,(top,mid,low,end) in enumerate([(1218,1311,1344,1394),(1235,1320,1345,1375),(1167,1277,1297,1340),(1137,1220,1240,1327)]):
    x=1379+124*j
    tick(x,1651,schemes[j])
    yy=np.linspace(top,end,180)
    width=5+np.sum([amp*np.exp(-.5*((yy-center)/sd)**2) for amp,center,sd in [(18 if j<2 else 9,top+12,15),(27,mid,17),(17,low+12,18),(7,end-10,12)]],axis=0)
    width*=38/width.max()
    line(np.r_[x-width,x+width[::-1],x-width[0]],np.r_[yy,yy[::-1],top],5,edge)
    for t in [mid,low]:
        ww=np.interp(t,yy,width)
        line([x-ww,x+ww],[t,t],2,edge,"--")
    t=np.r_[top,top+6,top+13,rng.uniform(top+13,top+21,3 if j<2 else 0),rng.normal(mid,14,9),rng.normal(low+5,9,6),end-20,end-6,end].clip(top,end)
    dx=np.interp(t,yy,width)*rng.uniform(-.88,.88,len(t))
    dots(x+dx,t,8)
    if j:label(x,top-21,"无差异" if j==1 else "*",27 if j==1 else 41)
for j,(y,t) in enumerate([(1188,"0.76倍"),(1123,"2.32倍"),(1061,"3.86倍")]):
    x=1503+j*124
    line([1380,1380,x,x],[y+12,y,y,y+12])
    label((1380+x)/2,y-22,t,28)
axes(2208,1650,2857,547,4,500)
for j in range(4):line([2195,2208],[1650-(j+.5)*547/4]*2,5)
for j,(y,t) in enumerate(zip([1403,1505,1454,1429,1351,1159,1124],[903,530,717,809,1094,1796,1922])):
    x=2266+j*88
    y=1650-t*547/2000
    tick(x,1650,(schemes+["参照方案","对照甲","对照乙"])[j])
    a.add_patch(Rectangle((x-26,y),52,1650-y,fc="white",ec=colors[max(1,j-2)],lw=1.55))
    label(x,y-22,str(t),29)
line([2210,2835],[1506]*2,2.5,"black",(0,(3,3)))
# 四组模拟相关性数据
for j,(x,y,d) in enumerate([(186,2638,117.3),(899,2638,119.2),(1635,2639,116.2),(2372,2638,118.8)]):
    l=x-24
    r=l+[552,553,544,552][j]
    label((l+r)/2+13,2043,(schemes[1:]+["参照方案"])[j],41)
    for k in range(5):
        u=x+k*d
        v=y-k*d
        line([u,u],[2109,2662],4,"#e9e9e9",z=1)
        line([l,r],[v,v],4,"#e9e9e9",z=1)
        line([u,u],[2662,2673],4,"#333333")
        line([l-12,l],[v,v],4,"#333333")
        label(u,2694,k,33,c="#333333")
        label(l-30,v,k,33,c="#333333")
    line([l,l,r,r,l],[2109,2662,2662,2109,2109],2,"#222222",z=7)
    label(l-74,2385,"基准变换值（测试组）",32,90)
    label((l+r)/2,2744,"基准变换值（对照组）",32)
    t=rng.gamma(1.6,.49,7000)
    t=t[t<4.31]
    q=[.23,.22,.31,.26][j]*np.exp(-t*.95)+.019
    u=t+rng.normal(size=t.size)*q
    v=t+rng.normal(size=t.size)*q
    if j<2:
        keep=(u>=0)&(v>=0)
        u,v=u[keep],v[keep]
    else:
        u[:185]=0
        v[185:370]=0
        u[:185]=np.minimum(u[:185],1.2)
        v[:185]=np.minimum(v[:185],1.1)
        u[185:370]=np.minimum(u[185:370],1.2)
    dots(x+d*u.clip(0,4.31),y-d*v.clip(0,4.31),9.6,colors[5],.69,3)
    line([x-10,r-2],[y+10,y-r+x+2],7,colors[6],(0,(3.8,3.8)),5)
    p=[2478,2437,2451,2458][j]
    dots(x,p,14,colors[7])
    label(x+30,p,"目标",33,ha="left",c=colors[7])
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

