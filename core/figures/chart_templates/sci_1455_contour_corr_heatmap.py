# -*- coding: utf-8 -*-
"""多指标分组比较。格值及散点由原图估读，密度分布为示意重建。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle, Circle
from scipy.ndimage import gaussian_filter1d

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

rng = np.random.default_rng(9003)
palette = ["#ff2600","#0034ff","#9537ff","#ff39f8","#006900","#ff9900","#ff05a7","#e5c5e5","#acffff","#ff0000","#0000ff"]
name = os.environ.get("NMA_FIG_CMAP","").strip()
if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
    p = list(get_palette("auto"))
    palette = [p[i%len(p)] for i in range(len(palette))]
elif name:
    palette = plt.get_cmap(name)(np.linspace(.06,.94,len(palette)))
red,blue,violet,pink,green,orange,magenta,lilac,cyan,r,b = palette
heat = plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("signal",[blue,"white",red],512)
warm = plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("level",["white",red])
fig = plt.figure(figsize=(2152/150,8))
ax = fig.add_axes([0,0,1,1],xlim=(0,2152),ylim=(1200,0))
ax.axis("off")
u = 72/150
def text(x,y,s,size=20,ha="center",color="black",rot=0,bold=False):
    ax.text(x,y,s,ha=ha,va="center",rotation=rot,color=color,fontsize=size*u,
            fontweight="bold" if bold else "normal",zorder=12)
def line(x,y,X,Y,w=2,c="black",dash=False,z=5):
    ax.plot([x,X],[y,Y],color=c,lw=w*u,ls=(0,(4,2)) if dash else "-",zorder=z)
def box(x,y,w,h,fc="none",ec="black",lw=1.2,z=4):
    ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec,lw=lw*u,zorder=z))
def dot(x,y,radius,fc,ec="none",lw=1.3):
    ax.add_patch(Circle((x,y),radius,fc=fc,ec=ec,lw=lw*u,zorder=9))
def arrow(x,y,X,Y,c):
    ax.arrow(x,y,X-x,Y-y,width=4.4,head_width=17,head_length=21,length_includes_head=True,fc=c,ec="none",zorder=8)
def scale(x,y,h,diverging):
    cmap = heat if diverging else warm
    ax.pcolormesh([x,x+12],np.linspace(y,y+h,257),np.linspace(1,0,256)[:,None],cmap=cmap,shading="flat")
    box(x,y,12,h,lw=1.9)
    labels = range(3,-4,-1) if diverging else ["1.0","0.8","0.6","0.4","0.2","0"]
    for yy,t in zip(np.linspace(y,y+h,len(labels)),labels):
        line(x,yy,x+4,yy)
        line(x+9,yy,x+12,yy)
        text(x+23,yy,t,19,"left")
for k,x,y in zip("abcdefghijk",[0,923,1832,0,1085,0,375,736,1110,1454,1792],[15,26,26,485,502,878,878,878,878,878,878]):
    text(x,y,k,32,"left",bold=True)

# a. 12 个指标在 11 个样本中的近似对数变化
values = np.array([
[2.9,3,1.16,3,3,3,1.5,2.18,1.86,.74,.94],
[1.21,1.06,.07,1.64,2.65,2.54,.9,1.56,.97,3,1.32],
[.45,1.06,.27,1.11,2,2.98,.16,1.39,3,2.10,1.97],
[2.16,.86,.92,1.78,.02,1.31,.85,1.13,.3,1.27,.32],
[.02,.59,.19,.77,.9,.72,.33,.76,.28,1.61,.94],
[1.72,.33,.25,1.04,.16,.32,.06,.07,.60,-.04,.07],
[1.75,.58,-.16,.57,.33,.53,.31,.30,-.11,.34,.05],
[.16,.16,-.30,0,.29,.15,0,.06,1.25,1.09,.30],
[.66,.57,-.13,.42,.63,.54,.03,.65,-.10,-.19,.11],
[.87,.16,-.01,.34,.33,.20,-.01,.34,.22,-.02,.39],
[-.89,-.01,.11,.13,.14,.16,.08,.10,.94,-.21,.02],
[-.17,.20,-.56,.20,.13,-.08,-.13,.15,.04,.29,.25]])
cellmap = heat
text(11,81,"主群样本比较",20,"left")
for x,c,s in [(198,lilac,"后期组与早期组"),(403,cyan,"偏向组与均衡组")]:
    box(x,76,21,13,c)
    text(x+26,81,s,19,"left")
for j in range(11):
    x=96+j*472/11
    box(x,100,472/11,26,lilac if j<8 else cyan)
    text(x+21.45,113,j+1,19)
box(96,100,472,26,lw=2)
for i,row in enumerate(values):
    text(90,146+26.4*i,f"指标{i+1:02}",19,"right")
    for j,v in enumerate(row):
        box(96+j*472/11,133+i*317/12,472/11,317/12,cellmap(.5+v/6),lw=.53)
box(96,133,472,317,lw=1.6)
scale(586,135,305,True)
text(614,470,"相对信号 $\\log_{2}$[倍数]",18)
ids=[1,2,3,4,5,6,7,8,9,10,11,12]
protein=[1,6,3,2,4,12,11,10,8,7,9]
for x,y,order,vals,title in [
(728,397,ids,[2.72,2.19,2.06,1.33,.88,.64,.62,.46,.41,.35,.15,.06],"偏向组/均衡组（信号）"),
(1639,398,protein,[3.55,1.49,1.41,1.23,1.07,.96,.64,.61,.59,.42,.29],"偏向组/均衡组（响应）")]:
    text(x+87,y-312,title,19)
    line(x,108,x,y,2.3)
    line(x,y,x+171,y,2.3)
    line(x+42.75,107,x+42.75,y,2.2,dash=True)
    for j in range(5):
        xx=x+42.75*j
        line(xx,y,xx,y+11)
        text(xx,y+25,j)
    text(x+86,y+52,"$\\log_{2}$[倍数]",19)
    for i,(idx,v) in enumerate(zip(order,vals)):
        yy=(122.5+23.55*i) if x==728 else (120+26.6*i)
        text(x-18,yy,f"指标{idx:02}",19,"right")
        line(x-11,yy,x,yy)
        dot(x+42.75*v,yy-(7 if i==0 and x==1639 else 0),7.4,(red if v>1.4 else violet if x==728 else blue) if i<5 else "black")

# b. 门限两侧的分组分布
text(961,71,"主群筛选",20,"left")
for x,c,s in [(1131,r,"偏向组"),(1285,blue,"均衡组")]:
    box(x,55,15,15,c,"none")
    text(x+25,62,s,20,"left")
hist=[
(959,87,43,1,"43.2","3.69",[(41,5,1),(35,4,.28)],[(33,5,1),(27,6,.35)]),
(1107,87,67,3,"53.5","20.0",[(68,9,1),(53,8,.33),(82,5,.23)],[(58,9,1),(47,7,.22)]),
(1258,87,70,4,"64.6","22.9",[(72,10,1),(83,6,.8),(54,8,.3)],[(62,11,1),(40,10,.31)]),
(1400,87,88,2,"41.7","19.7",[(89,4,1),(82,5,.34)],[(84,5,1),(77,6,.31)]),
(959,278,16,8,"89.4","58.9",[(18,4,.5),(29,3,.31)],[(15,4,.89),(22,6,.31)]),
(1106,278,62,10,"67.2","43.4",[(68,3,.59),(59,6,.26)],[(12,4,.27),(66,6,.73),(54,5,.37)]),
(1257,278,61,11,"71.5","45.5",[(69,5,1),(61,6,.43),(49,7,.18)],[(64,7,.89),(49,7,.17),(23,5,.10)]),
(1400,278,91,2,"67.7","28.7",[(95,7,.82),(104,5,.22)],[(86,8,1),(100,6,.18)])]
for j,(x,y,gate,idx,pr,pb,g1,g2) in enumerate(hist):
    box(x,y,134,133,lw=1)
    t=np.arange(135)
    for n,(peaks,col,pct) in enumerate([(g1,r,pr),(g2,b,pb)]):
        a=sum(h*np.exp(-.5*((t-m)/sd)**2) for m,sd,h in peaks)
        a=(a*(1+gaussian_filter1d(rng.normal(0,.19,len(t)),1.5))+np.maximum(0,gaussian_filter1d(rng.normal(0,.045,len(t)),3)))
        yy=y+66+66*n
        ax.fill_between(x+t,yy,yy-49*a/max(1,a.max()),color=col,lw=.45)
        text(x+129,y+17+67*n,pct+"%",18,"right")
    line(x+gate,y,x+gate,y+133,2.2,dash=True)
    ticks=[0,2,3,4] if j in (0,3,6,7) else [0,3,4,5] if j in (4,5) else [0,3,4] if j==1 else [0,4,5]
    for q in range(3,134,3):
        line(x+q,y+133,x+q,y+135,.5)
    for q,e in zip(np.linspace(9,116,len(ticks)),ticks):
        line(x+q,y+133,x+q,y+137,1)
        text(x+q,y+148,"0" if not e else "10"+"⁰¹²³⁴⁵"[e],15)
    text(x+67,y+169,f"指标{idx:02}（通道{idx%4+1}）",16)

# c. 双通道倍数对照
def axes(x,y,w,h,xt,yt):
    line(x,y,x+w,y,2.25)
    line(x,y,x,y-h,2.25)
    for i,v in enumerate(xt):
        xx=x+i*w/(len(xt)-1)
        line(xx,y,xx,y+12,2.2)
        text(xx,y+27,v)
    for i,v in enumerate(yt):
        yy=y-i*h/(len(yt)-1)
        line(x-12,yy,x,yy,2.2)
        text(x-17,yy,v,20,"right")
axes(1905,368,241,241,range(5),range(5))
text(2025,93,"偏向组与均衡组")
line(1905,109,2146,109)
line(1985,127,1985,368,2.3,dash=True)
text(2024,421,"响应 $\\log_{2}$[倍数]",19)
text(1846,247,"信号 $\\log_{2}$[倍数]",19,rot=90)
for i,(x,y) in enumerate([(1924,343),(1931,331),(1934,338),(1942,340),(1943,346),(1944,359),(1964,364),(1970,288),(1980,239),(1991,244),(1995,330),(2119,204)]):
    dot(x,y,10.4,"black" if i<7 else blue if i<9 else red,"black",1.7)
for x,y,idx in [(2077,177,1),(2036,231,3),(2036,305,6)]:
    text(x,y,f"指标{idx:02}",19)

# d、e. 用二维混合分布模拟不规则等密度线和边缘散点
def density(x,y,w,h,components,color,n,levels):
    Y,X=np.mgrid[0:h,0:w]
    z=np.zeros_like(X,float)
    for mx,my,sx,sy,rho,amp in components:
        a=(X-mx)/sx
        d=(Y-my)/sy
        z+=amp*np.exp(-.5*(a*a+d*d-2*rho*a*d)/(1-rho*rho))
    z*=1+.042*np.sin(.31*X+.12*Y)+.021*np.cos(.24*Y)
    ax.contour(X+x,Y+y,z,levels=np.linspace(.067,z.max()*.98,levels),colors=[color],linewidths=(.68 if w>230 else .85)*u,linestyles=[(0,(1.5,1.5))])
    for mx,my,sx,sy,rho,amp in components:
        dx,dy=rng.normal(size=(2,int(n*amp)))
        xx=np.round(mx+sx*1.5*dx).astype(int)
        yy=np.round(my+sy*1.5*(dy*np.sqrt(1-rho*rho)+rho*dx)).astype(int)
        ok=(xx>=1)&(xx<w)&(yy>=1)&(yy<h)
        xx,yy=xx[ok],yy[ok]
        ok=z[yy,xx]<.072
        ax.scatter(xx[ok]+x,yy[ok]+y,s=((1 if w>230 else 3)*u)**2,marker="s",color=color,linewidths=0)
def frame(x,y,w,h,ticks,yticks,ylab,xlab):
    box(x,y,w,h,lw=1.3,z=7)
    for q in ticks:
        for shift in (0,3,7,12,18,26,36,46):
            if q+shift<w:
                line(x+q+shift,y+h,x+q+shift,y+h+(6 if not shift else 3),1)
    labels = ["0","10³","10⁴","10⁵"]
    if w>230:
        labels.insert(0,"−10³")
    elif len(ticks)==5:
        labels.insert(1,"10²")
    for q,s in zip(ticks,labels):
        text(x+q,y+h+20,s,19)
    for q,s in yticks:
        if ylab:
            text(x-12,y+q,s,18,"right")
        for shift in (0,-2,-5,-9,-14,-21,-30,-41):
            if q+shift>0:
                line(x-(6 if not shift else 3),y+q+shift,x,y+q+shift,1)
    if ylab:
        text(x-56,y+h/2,ylab,18,rot=90)
    text(x+w/2,y+h+47,xlab,19)
yt=[(25,"10⁵"),(84,"10⁴"),(152,"10³"),(208,"0")]
text(73,506,"复合筛选",20,"left")
text(777,506,"主群筛选",20,"left")
for j,x in enumerate([70,423,778]):
    frame(x,526,274,266,[17,62,109,182,247] if j!=2 else [],yt,"指标05（通道2）" if j!=2 else "指标05（通道1）",["指标13（通道3）","指标14（通道4）","前向信号"][j])
    density(x,526,274,266,[
        [(121,208,26,11,.09,1),(149,205,13,14,.36,.51),(94,171,19,37,0,.32),(92,132,16,25,-.22,.14)],
        [(149,211,17,11,-.12,1),(145,175,15,29,.25,.59),(87,107,10,15,.23,.20),(186,214,14,12,.28,.22),(134,132,20,14,.34,.21)],
        [(158,105,24,14,-.17,.98),(140,134,24,23,-.27,.57),(182,84,19,10,-.12,.42)]
    ][j],"black",[920,1700,85][j],21)
for x,t in [(784,"0"),(832,"50,000"),(935,"150,000"),(1040,"250,000")]:
    text(x,813,t,18)
for x in range(779,1053,10):
    line(x,792,x,795,1)
for x,y,w,h,c in [(70,526,131,264,green),(202,693,142,97,orange),(528,528,169,174,orange),(423,528,103,174,"black"),(529,703,168,89,magenta),(779,528,273,98,r),(778,628,274,96,blue)]:
    box(x,y,w,h,ec=c,lw=4.5,z=6)
for x,y,s,c in [(98,774,"67%","black"),(318,707,"35%","black"),(300,777,"子群丙",orange),(467,553,"主群","black"),(648,553,"子群甲",orange),(454,688,"7.1%","black"),(670,688,"18%","black"),(670,717,"71%","black"),(647,773,"子群乙",magenta),(835,577,"偏向组",r),(830,706,"均衡组",blue),(1026,610,"34%","black"),(1026,707,"65%","black")]:
    text(x,y,s,19,color=c)
arrow(144,561,371,561,green)
arrow(492,587,744,587,"black")
for x,y,Y,X,c in [(1066,574,474,1911,r),(1076,674,485,1379,blue)]:
    line(1054,y,x,y,4.5,c)
    line(x,y,x,Y,4.5,c)
    line(x,Y,X,Y,4.5,c)
    arrow(X,Y,X,Y+25,c)
line(1615,538,1615,809)
for j,x in enumerate([1143,1383,1688,1930]):
    c=b if j<2 else r
    if j%2==0:
        text(x+53,535,"主群筛选",19)
        text(x+227,529,"均衡组" if j==0 else "偏向组",19,color=c)
    frame(x,552,220,220,[29,96,149,200] if j%2==0 else [11,48,100,149,198],
          [(21,"10⁵"),(74,"10⁴"),(133,"10³"),(170,"0"),(204,"−10³")],"指标14（通道4）" if j%2==0 else "","指标03（通道2）" if j%2==0 else "指标01（通道1）")
    density(x,552,220,220,[
      [(94,150,15,12,.35,.94),(115,141,8,9,.12,.4)],
      [(50,151,11,11,-.21,1),(60,143,10,8,.25,.37)],
      [(108,151,16,11,-.19,1),(134,146,9,8,.21,.45)],
      [(67,151,12,11,.15,1)]][j],c,[30,175,12,95][j],14)
    gate=[111,70,111,70][j]
    box(x+gate,552,220-gate,220,ec=c,lw=4.4,z=6)
    text(x+gate+43+(j%2)*24,592,["24.1%","3.41%","53.1%","43.8%"][j],19,color=c)

# f–h. 分支层级及归一化强度
for j,x in enumerate([6,375,739]):
    colors=[[1,.31,.47,.17,.02,0,.01,.0,.14],[1,.42,.39,.14,.025,.05,0,.02,.0],[1,.37,.51,.37,.09,.02,.04,0,.14]][j]
    for X in (x,x+108):
        line(X,912,X,978,1.2,dash=True)
    for Y in (912,978):
        line(x,Y,x+108,Y,1.2,dash=True)
    for Y in (930,960):
        line(x+118,Y,x+173,945,1.2,dash=True)
    pts=[(28,931),(80,931),(174,945),(174,997),(174,1038),(174,1079),(151,1123),(228,1137),(111,1167)]
    for m,n in [(2,3),(3,4),(4,5),(5,6),(5,7),(6,8)]:
        line(x+pts[m][0],pts[m][1],x+pts[n][0],pts[n][1],4.5)
    for (xx,yy),v in zip(pts,colors):
        dot(x+xx,yy,14.3,warm(float(v)),"black")
    for xx,yy,s in [(28,963,"偏向"),(80,963,"均衡"),(222,946,"主群"),(229,1000,"子群甲"),(229,1041,"子群乙"),(229,1081,"子群丙"),(97,1126,"分支甲"),(266,1138,"分支乙"),(62,1170,"末级")]:
        text(x+xx,yy,s,18)
    scale(x+305,924,208,False)
    text(x+309,1177,f"指标{[5,3,1][j]:02}\n归一化强度",17)

# i–k. 图中报告的统计量保留原值，点位为估读
for j,(x,y,c,label,R,P) in enumerate([(1205,1120,red,"偏向组","0.8049","< 0.0001"),(1550,1122,blue,"指标03阳性组","0.7689","< 0.0001"),(1894,1122,pink,"指标01阳性组","0.7462","= 0.0066")]):
    axes(x,y,214,214,[20,30,40,50],[0,15,30,45,60])
    text(x+107,y+58,"时间（周）",19)
    text(x-75,y-107,label+"\n占主群比例（%）",18,rot=90)
    text(x+12,y-179,f"$R$ = {R}\n$P$ {P}",19,"left")
    x0,y0,x1,y1=[(1237,1088,1384,966),(1581,1061,1729,959),(1925,1076,2073,1029)][j]
    line(x0,y0,x1,y1,11.7,c)
    for xx,yy in [
        [(1244,1087),(1237,1088),(1280,1084),(1278,1079),(1266,1078),(1274,1051),(1267,1038),(1275,1023),(1267,1009),(1292,1031),(1312,1054),(1302,1050),(1309,1033),(1313,1041),(1319,1028),(1336,1026),(1355,955),(1355,967),(1384,956)],
        [(1581,1085),(1588,1056),(1622,1047),(1618,1028),(1611,1027),(1611,1024),(1618,1008),(1624,1013),(1611,1007),(1656,1013),(1653,1021),(1648,1029),(1636,1019),(1657,1032),(1664,1038),(1681,1028),(1660,988),(1700,980),(1700,949),(1729,932)],
        [(1932,1080),(1925,1074),(1968,1057),(1966,1067),(1998,1067),(1991,1068),(2003,1018),(2043,1044),(2043,1051),(2073,1023)]
    ][j]:
        dot(xx,yy,7.7,c,"black",1.25)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.015,facecolor="#FFFFFF")
plt.close(fig)

