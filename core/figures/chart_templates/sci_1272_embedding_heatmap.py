# -*- coding: utf-8 -*-
"""十面板示意图。坐标、密度和矩阵系数由参考图估读，用于版式复现。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patches, colors
import numpy as np
from scipy.interpolate import splprep, splev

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
rng = np.random.default_rng(8807)
base = ["#f6afb9","#dc1e19","#ef7b18","#359937","#83c5ed","#e76fa3","#4065ae","#b5b5b5","#11a6df","#ed2117"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette = list(get_palette("auto"))
    base = [palette[i%len(palette)] for i in range(10)]
pink,blue,gray,cyan,red = base[5:]
cm = os.getenv("NMA_FIG_CMAP","").strip()
corr = plt.get_cmap(cm or "RdBu_r")
heat = plt.get_cmap(cm) if cm else colors.LinearSegmentedColormap.from_list("signal",["white","#9a1d22"])
W,H = 3333,2508
fig = plt.figure(figsize=(W/120,H/120),dpi=120)
a = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.set_axis_off()
ink="#231c19"

def txt(x,y,s,f=34,r=0,c="black",b=False,h="center"):
    a.text(x,y,s,fontsize=f*.6,rotation=r,color=c,weight="bold" if b else "normal",
           ha=h,va="center",zorder=10)

def line(xs,ys,c=ink,w=3,ls="-",z=5):
    a.plot(xs,ys,color=c,lw=w*.6,ls=ls,zorder=z,solid_capstyle="butt")

def box(x,y,w,h,fc="none",ec=ink,lw=1.6,z=4):
    a.add_patch(patches.Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,lw=lw*.6,zorder=z))

def dot(x,y,d,c,e="none",z=6):
    a.add_patch(patches.Circle((x,y),d/2,facecolor=c,edgecolor=e,lw=.9,zorder=z))

def scatter(x,y,d,c,alpha=1,z=2):
    a.scatter(x,y,s=(.6*d)**2,c=c,linewidths=0,alpha=alpha,zorder=z)

def badge(x,y,k,size=50):
    a.scatter(x,y,s=(.6*size)**2,marker=["o","D","s","p","^"][k],color=base[k],lw=0,zorder=7)
    txt(x,y+1,str(k+1),size*.43,c="white",b=True)

def arrow(x,y,u,v,w=2.7,c=ink):
    a.arrow(x,y,u,v,width=w,head_width=w*3.6,head_length=w*3.6,length_includes_head=True,color=c,lw=0,zorder=6)

def tree(x,ys,dx,size):
    def branch(i,j,p):
        mid=(ys[i]+ys[j])/2
        line([p,p,p+dx],[ys[j],ys[i],ys[i]])
        line([p,p+dx],[ys[j]]*2)
        return mid
    t=branch(0,1,x+dx*2)
    u=branch(2,3,x+dx*2)
    line([x+dx*2,x+dx,x+dx,x+dx*2],[t,t,u,u])
    line([x+dx,x,x,x+3*dx],[(t+u)/2,(t+u)/2,ys[4],ys[4]])
    for y,k in zip(ys,[0,1,3,4,2]):
        badge(x+dx*6,y,k,size)
        txt(x+dx*13,y,f"系统 {k+1:02}",size*.66)

for ch,x,y in zip("ABCDEFGHIJ",[37,931,37,931,931,1791,2637,37,1018,2499],[36,36,849,849,1207,849,849,1610,1610,1610]):
    txt(x,y,ch,60,b=True)

# A 采集流程
ys=[293,386,482,573,656]
tree(17,ys,15.4,54)
txt(456,128,"样本采集",39)
line([335,574],[160]*2)
for x,s in [(378,"乙区"),(537,"甲区")]:
    txt(x,186,s,37)
    line([x-67,x+67],[209]*2)
for x,s in zip([346,425,502,557],["点1","点2","点3","点4"]):
    txt(x,235,s,32)
box(312,262,284,426,lw=3)
for j,(k,cols) in enumerate(zip([0,1,3,4,2],[[346,428,557],[346,425],[346,502],[346,502],[346,502]])):
    for x in cols:
        dot(x,ys[j],33,base[k])
a.scatter(502,386,marker="^",s=600,color=base[1])
arrow(600,390,53,0,8,"#707070")
txt(730,298,"正向样本",38)
arrow(731,378,0,99,12,"#f48782")
for j,(x,y) in enumerate([(705,345),(751,345),(701,371),(728,371),(758,364),(743,384),(716,400),(747,407),(735,429)]):
    dot(x,y,15,["#9ad4c9","#b2a5c6","#9ad4c9","#85b5d9","#85b5d9","#f1ca69","#efa296","#efa296","#f1ca69"][j],"#bebebe")
box(710,495,43,56,"#dedede","#888")
box(720,496,22,54,"#aaa","#888")
for i,c in enumerate(["#f8cd6f","#f69b93",base[4]]):
    dot(731,505+18*i,13,c)
box(720,553,22,17,"#bbb")
line([702,772],[554]*2,"#96b284",2)
for i in range(12):
    for j in range(19):
        dot(667+i*3+j*5,596+i*3.3-j*.6,4,"#d2e6f5","#9db7c9")
line([691,722],[609,573],"#aaa",4)
line([741,770],[573,607],"#aaa",4)
txt(730,670,"批量采样",38)

# B 椭圆混合分布，按局部分量权重抽取区域子集
groups=[
[[(1046,200,35,23,-25),(1090,176,30,10,0),(1147,207,37,24,-20),(1110,230,38,13,-15),(1093,269,46,20,0)],
 [(993,274,32,40,-25),(1016,255,18,21,-10),(1025,293,24,13,0)],
 [(1068,326,68,23,4),(1139,335,60,20,8),(1173,365,35,21,0),(1239,392,60,34,-18),(1233,425,35,26,0),(1166,445,24,28,24)]],
[[(1484,206,40,22,-27),(1568,193,48,18,0),(1540,222,74,43,0,38)],[(1556,301,30,17,-15),(1555,319,13,17,-15,15)],[(1530,338,15,18,0),(1474,429,67,24,0),(1501,430,39,31,10),(1732,360,17,10,30),(1686,357,30,4,0,3)]],
[[(1945,247,29,24,-40),(1960,219,22,29,26),(2012,255,40,23,-17),(2086,258,30,22,20,68),(1905,258,52,13,0,45)],[],[(2078,343,32,23,-8),(2061,345,71,23,-24,100),(1930,402,59,15,-24),(1972,407,13,29,-13),(1886,426,13,22,17),(1924,456,48,14,8,88),(1961,451,11,24,10,30)]],
[[],[(2305,377,30,15,-30)],[(2384,306,11,22,-4),(2397,329,15,12,0),(2365,352,15,8,-25),(2425,374,18,14,-25),(2444,344,10,19,0,43),(2444,417,10,23,5,40),(2459,450,22,17,-26,69),(2409,462,10,9,0,25),(2485,354,14,19,25),(2559,358,12,15,35),(2589,310,17,25,25),(2607,297,13,9,0,22)]],
[[(2948,198,17,13,0),(2987,217,50,25,-8,148),(3023,204,25,20,5),(2956,233,11,14,0,38)],[(2882,245,22,10,0)],[(2858,282,29,17,0),(2918,295,33,18,0),(2900,380,33,16,-45),(2879,403,30,13,-26),(2824,428,47,12,-29),(2763,457,40,12,-18)]]]
outlines=[
[[(995,200),(1060,157),(1156,163),(1205,195),(1179,217),(1140,285),(1065,285),(1034,239)],[(949,251),(977,214),(1030,235),(1046,265),(1060,295),(1023,318),(986,330)]],
[[(1424,197),(1489,154),(1567,162),(1647,184),(1630,250),(1567,279),(1476,272)],[(1513,313),(1524,287),(1598,279),(1595,304),(1583,323),(1575,349),(1530,338)]],
[[(1840,257),(1914,217),(1953,178),(2023,204),(2083,219),(2122,297),(2073,294),(1948,300),(1901,287)],[]],
[[(2368,183),(2386,150),(2453,165),(2452,204),(2416,212),(2386,196)],[(2264,379),(2291,352),(2345,351),(2335,385),(2294,407)]],
[[(2923,204),(2946,168),(2992,176),(3045,175),(3063,205),(3033,245),(2980,252),(2940,250)],[(2846,239),(2873,224),(2899,230),(2923,248),(2892,262),(2858,262)]]]
def loop(coords,scale=1,offset=(0,0),dashed=True):
    if not coords:
        return
    p=np.array(coords+[coords[0]]).T
    t,_=splprep(p,s=0,per=True)
    xx,yy=splev(np.linspace(0,1,150),t)
    line(xx*scale+offset[0],yy*scale+offset[1],w=2.6,ls=(0,(2,2)) if dashed else "-")

def cloud(component,n):
    x,y,rx,ry,angle=component[:5]
    theta=np.deg2rad(angle)
    u,v=np.clip(rng.normal(size=(2,n)),-2.4,2.4)
    return x+.51*(rx*u*np.cos(theta)-ry*v*np.sin(theta)),y+.51*(rx*u*np.sin(theta)+ry*v*np.cos(theta))

line([982,3091],[495]*2,ls=(0,(4,4)),w=2.7)
for k,(left,top,small,diam,scale) in enumerate(zip([1036,1445,1935,2383,2826],[160,158,179,146,167],[(940,1148),(1395,1592),(1787,1992),(2233,2462),(2721,2905)],[7,10.4,6,6,6], [.53,.575,.645,.65,.61])):
    badge(left,83,k,74)
    txt(left+137,85,f"系统 {k+1:02}",45)
    if k<4:
        x=[1357,1775,2214,2691][k]
        line([x,x],[167,714],w=2.7)
    xmin=[947,1422,1840,2264,2715][k]
    for side in [0,1]:
        txt(small[side]+[104,67,119,116,112][k],748,["甲区","乙区"][side],39)
    for j in [2,0,1]:
        for m,part in enumerate(groups[k][j]):
            n=part[5] if len(part)>5 else int(part[2]*part[3]*[.37,.139,.28,.40,.4][k])
            x,y=cloud(part,n)
            scatter(x,y,diam,[pink,blue,gray][j],.97)
            u,v=cloud(part,int(n*1.8))
            frac=([.035,.9,.44],[.015,.76,.03],[.89,.7,.48],[.92,.95,.045],[.85,.7,.09])[k][j]
            if k==2 and j==0 and m>1: frac=.08
            if k==2 and j==2 and m in (3,4): frac=.11
            for side in [0,1]:
                X=small[side]+(u-xmin)*scale
                Y=519+(v-top)*scale*.91
                scatter(X,Y,[2,3.3,3.4,2.3,1.9][k],"#ddd",.86)
                mask=rng.random(len(X)) < (frac if side==0 else 1-frac)
                scatter(X[mask],Y[mask],[2,3.3,3.4,2.3,1.9][k],[cyan,red][side],.96,3)
    loop(outlines[k][0])
    loop(outlines[k][1],dashed=False)
    for sx in small:
        loop([(x,top+(y-top)*.91) for x,y in outlines[k][0]],scale,(sx-xmin*scale,519-top*scale))
arrow(953,778,0,-84)
arrow(953,778,84,0)
for y,c,s in zip([338,382,427],[pink,blue,gray],["第一类","第二类","其他类别"]):
    dot(3091,y,21,c)
    txt(3109,y,s,37,h="left")
# C 分组小提琴
badge(123,879,0,55)
for j,s in enumerate(["点位1","点位2","点位4"]):
    txt(104,1016+j*150-38*(j==2),s,32)
    if j<2: line([149,149],[961+152*j,1068+152*j],w=2.4)
peaks=[[.14,.54,.52,.02,.02,0,.59],[.01,.01,.01,.59,.56,.54,.57],[.16,.5,.43,.015,.03,0,.53],[0,0,0,.69,.57,.65,.52],[.09,0,0,0,0,0,.61]]
for j,x in enumerate([165,259,353,447,541,635,729]):
    txt(x+55,864,f"指标 {j+1:02}",32,57)
    box(x,934,83,391,lw=2)
    for i,y in enumerate([979,1054,1129,1204,1279]):
        loc=peaks[i][j]
        end=[[1,1,1,.81,.82,.63,.96],[.05,.73,.87,1,.85,.9,.88],[.25,.70,.64,.59,.45,.52,.65],[.04,.42,.54,1,.79,.86,1],[.75,.84,.94,.66,.9,.64,.94]][i][j]
        t=np.linspace(0,end,120)
        v=np.exp(-((t-loc)/(.26 if loc>.1 else .065))**2)
        if j>0: v+=np.exp(-(t/.111)**2)*(.85 if loc>.1 else 1.8)
        if j==0 and i==0: v+=.23*np.exp(-((t-.62)/.15)**2)
        if j==0 and i==2: v=.45+10*(t-.12)**2
        if i==4 and j<6: v+=.46*np.exp(-((t-.66)/.25)**2)
        v=33.5*v/v.max()
        xx=x+4+t*75
        a.fill_between(xx,y-v,y+v,color=[pink,blue][i%2],alpha=.81,edgecolor="black",linewidth=1)
        for p in np.clip(np.array([loc-.14,loc,loc+.14]),.016,end-.01):
            dy=np.interp(p,t,v)
            line([x+4+p*75]*2,[y-dy,y+dy],"black",1.6)
        line([x-6,x],[y]*2,w=1.5)
    for q,value in enumerate([2,3,4] if j==0 else [0,2,4]):
        u=x+4+q*(36 if j==0 else 30)
        line([u,u],[1325,1330],w=2)
        txt(u,1342,value,26)
txt(484,1374,"标准化强度对数值",32)
for x,c,s in [(172,pink,"第一类及相似样本"),(587,blue,"第二类样本")]:
    box(x,1403,22,23,c)
    txt(x+30,1415,s,28,h="left")

# D、E 密度散点和分布
for j,(x,x2,s,val) in enumerate(zip([1051,1278,1504],[1057,1286,1515],["基准区","点位1","点位2"],["94.6%","20.2%","29.6%"])):
    txt(x+102,885,s,31)
    txt(x2+94,1218,s,30)
    box(x,903,206,206)
    comp=[[(139,157,14,5,-12,1100),(146,146,11,15,5,380),(52,155,6,8,0,68),(94,105,45,58,0,26)],
          [(62,157,23,4,-5,550),(139,155,22,7,-14,284),(75,117,12,20,0,180),(99,84,38,13,-38,110),(130,100,50,53,0,14)],
          [(104,158,47,2,0,600),(114,152,24,9,0,185),(48,159,8,2,0,92),(140,127,11,26,12,55),(83,143,22,12,0,30)]][j]
    X,Y=np.hstack([cloud(p,p[-1]) for p in comp])
    hist,_,_=np.histogram2d(X,Y,bins=69,range=[[0,207],[0,207]])
    den=hist[np.clip((X//3).astype(int),0,68),np.clip((Y//3).astype(int),0,68)]
    order=np.argsort(den)
    scatter(x+X[order],903+Y[order],3.5,plt.get_cmap(cm or "turbo")(.08+.85*den[order]/den.max()),.81)
    xx,yy,ww,hh=[(1166,1035,65,43),(1390,1037,71,36),(1614,1045,72,31)][j]
    box(xx,yy,ww,hh)
    txt(xx+ww/2,1092,val,27)
    for t in range(4):
        for m in range(1,11):
            off=10+46*t+46*np.log10(m)
            for xx,yy in [(x,1109),(x2,1423)]:
                line([xx+off,xx+off],[yy,yy+(5 if m==1 else 2)],w=1)
                line([xx-(5 if m==1 else 2),xx],[yy-off]*2,w=1)
    if j==0:
        for off,v in zip([10,49,94,144,195],["-10³","0","10³","10⁴","10⁵"]):
            txt(x+off,1129,v,24)
            txt(x-12,1109-off,v,25,h="right")
    box(x2,1237,187,186)
    txt(x2-23,1272,["0.015","0.012","0.015"][j],29,90)
    txt(x2-23,1420,"0",30,90)
    t=np.linspace(0,187,500)
    for k,c in enumerate([cyan,red]):
        mu,sigma,amp=[[(144,9,184),(108,10,155)],[(98,20,102),(81,16,110)],[(94,13,127),(77,12,108)]][j][k]
        d=np.exp(-((t-mu)/sigma)**2)
        if j==1: d+=.58*np.exp(-((t-mu+(-22 if k==0 else 21))/16)**2)
        if j==2 and k==1: d+=.45*np.exp(-((t-99)/8)**2)
        d*=amp*(1+.08*np.sin(t*.52)+.09*np.cos(t*.35))
        a.fill_between(t+x2,1422,1422-d,facecolor=colors.to_rgba(c,.33),edgecolor=c,lw=.5)
badge(936,1004,0,44)
txt(977,993,"指标04",26,90)
txt(1163,1161,"指标02",31)
arrow(994,1160,0,-32)
arrow(994,1160,30,0)
txt(994,1315,"单位面积",28,90)
arrow(1059,1444,28,0)
txt(1142,1447,"指标08",31)
for x,c,s in [(1364,red,"指标02正向"),(1545,cyan,"指标02负向")]:
    box(x,1438,24,16,colors.to_rgba(c,.53),"none")
    txt(x+30,1446,s,26,h="left")

# F 共享投影与分组高亮
components=[(157,20,29,11,21),(158,56,56,21,-9),(121,80,25,34,10),(170,96,35,57,3),(196,150,37,50,11),(146,154,36,17,21),(67,189,52,19,9),(36,165,21,32,-37)]
xx,yy=np.hstack([cloud(p,int(1.15*p[2]*p[3])) for p in components])
mask=(xx>1)&(xx<240)&(yy>1)&(yy<218)
xx,yy=xx[mask],yy[mask]
first=xx>np.clip(108+(yy-155)*.6,80,160)+rng.normal(0,6,len(xx))
for j,k in enumerate([None,3,4,0,1,2]):
    x,y=1829+248*(j%3),926+273*(j//3)
    box(x,y,241,220)
    txt(x,y-19,"全部样本" if j==0 else f"系统{k+1:02} 点位1",32,h="left")
    if j: badge(x+28,y+34,k,44)
    scatter(x+xx,y+yy,4,"#dfdfdf",.47)
    p=[1,0,0,.27,.13,.08][j]
    q=[1,.045,.09,.17,.003,0][j]
    for flag,c,rate in [(first,pink,p),(~first,blue,q)]:
        take=flag&(rng.random(len(xx))<rate)
        if j==4: take&=yy>120
        scatter(x+xx[take],y+yy[take],3.3,c,.78,3)
for x,c,s in [(1849,pink,"第一类及相似样本"),(2340,blue,"第二类样本")]:
    dot(x,1440,25,c)
    txt(x+22,1442,s,30,h="left")

# G 三角相关阵，方块面积编码相关强度
matrix=[[-.35,.11,.06,.09,-.29,.56,.08,.35,.56,.59,.55,.85,1],
[-.35,-.14,-.14,.11,-.31,.53,.5,.56,.56,.59,.58,1],
[-.32,-.14,-.11,-.14,-.14,.08,.32,.38,.33,1,1],
[-.35,-.17,-.12,-.14,-.35,-.07,.33,.54,.35,1],
[.11,-.05,-.11,.37,.06,.36,.16,.33,1],
[-.4,-.39,-.16,-.4,-.39,.12,.82,1],
[-.32,-.5,-.41,-.35,-.38,-.04,1],
[-.1,.12,.1,.17,.12,1],[.56,.82,.82,.82,1],[.54,.55,.59,1],[.32,.82,1],[.14,1],[1]]
steps=[0,1,3,4,2,2,4,3,0,2,2,0,1]
unit=38.2
def hue(k):
    return np.array(colors.to_rgb(base[k]))*.8+.2
for i,row in enumerate(matrix):
    x=2778+i*unit
    y=976+i*unit
    box(x,932,unit,21,hue(steps[12-i]),lw=1)
    box(2732,y,21,unit,hue(steps[i]),lw=1)
    for j,v in enumerate(row):
        xx=2778+j*unit
        box(xx,y,unit,unit,"white","#aaa",.9,1)
        w=unit*abs(v)**.45
        box(xx+(unit-w)/2,y+(unit-w)/2,w,w,corr(.5+.47*v),"none",0,3)
    end=2778+(13-i)*unit
    line([end,end,end-unit],[y,y+unit,y+unit],w=4.5)
box(2778,953,5*unit,21,blue)
box(2778+5*unit,953,8*unit,21,pink)
box(2753,976,21,8*unit,pink)
box(2753,976+8*unit,21,5*unit,blue)
line([2778+5*unit]*2,[976,976+8*unit],w=4.4)
line([2778,2778+5*unit],[976+8*unit]*2,w=4.4)
line([2778+5*unit,3275],[976]*2,w=4.4)
line([2778]*2,[1282,1473],w=4.4)
txt(2743,1457,"*",31)
for y,s,c in [(1025,"乙区相似类","#cb1023"),(1190,"甲区第一类",ink),(1374,"第二类样本",ink)]:
    txt(2691,y,s,28,90,c)
    line([2720,2720],[y-64,y+64],w=1.6)
for k in range(5):
    box(3010,1304+32*k,25,23,hue(k),lw=.8)
    txt(3040,1316+32*k,f"系统{k+1:02}",27,h="left")
txt(3186,1354,"相关系数",26,90)
for j in range(10):
    box(3205,1234+24.3*j,18,24.3,corr(1-j/9),"none")
for j in range(11):
    txt(3236,1234+24.3*j,f"{1-j*.2:g}",22,h="left")
    line([3223,3231],[1234+24.3*j]*2,w=1)
box(3205,1234,18,243)
# H 强度矩阵
values=[[98,65,100,100,61,100,100,100,89,41,81,92,68],
[74,77,100,100,100,5,7,24,15,0,0,0,0],
[61,64,0,41,89,0,9,0,5,0,0,0,0],
[100,38,100,91,66,7,27,15,9,0,0,0,0],
[69,65,0,60,7,5,0,0,0,0,0,0,0],
[63,97,100,100,92,15,11,24,5,5,13,0,0],
[7,14,0,13,13,47,78,30,76,76,91,84,100],
[5,0,0,5,7,30,52,0,0,24,37,100,100],
[15,5,0,0,0,84,64,38,99,86,84,0,0],
[0,5,0,0,11,45,52,100,60,0,0,0,100],
[0,0,0,0,0,7,14,34,12,7,10,68,54]]
txt(459,1626,"标准化信号强度",38)
for i in range(160):
    box(272+i*2.33,1650,2.5,38,heat(i/159),"none")
for j in range(3): txt(273+j*150,1670,j,38)
for i,row in enumerate(values):
    y=1703+i*49.8+10*(i>0)+10*(i>5)
    txt(764,y+25,f"指标 { [7,4,9,10,6,5,2,3,8,11,1][i]:02}",34,h="left")
    for j,v in enumerate(row):
        x=99+49.8*j+10*(j>=5)
        box(x,y,49.8,49.8,heat(v/100),"#ccc",1)
for j,k in enumerate([0,1,2,4,3,0,0,1,1,2,2,4,3]):
    x=99+49.8*j+10*(j>=5)
    txt(x+25,2245,(["0.00"]*5+["0.17","0.35","0.76","0.28","0.13","0.24","1.57","1.30"])[j],23,45,"white" if j==11 else ink)
    box(x,2273,49.8,25,hue(k),lw=1)
    if j>=5: txt(x+25,2340,"乙区" if j in [6,8,10] else "甲区",26,71,"#ba1721" if j in [6,8,10] else ink)
box(99,1763,249,249,ec="#3b2b2ac0",lw=5,z=6)
box(358,2022,398,249,ec="#3b2b2ac0",lw=5,z=6)
line([99,346],[2308]*2)
line([346,754],[2386]*2)
txt(221,2337,"第二类样本",38)
txt(560,2414,"第一类样本",38)

# I 分组差异与显著特征
txt(1102,1544,"1  甲区第一类与第二类样本对比",31,h="left")
txt(1102,1581,"2  乙区相似类与第二类样本对比",31,h="left")
txt(1025,2012,"对数变化倍数",34,90)
for v in [4,0,-4]:
    y=2011-v*58
    txt(1071,y,v,31,h="right")
    line([1077,1091],[y]*2,"#333",6)
up=[[8,11,2,3,12,1],[2,12,11,3,8,1],[11,1,2,12],[8,11,2,12,1],[2,8,12,3,1],[2,8,3,12,1],[3,1,2,12],[2,3,11,1,13]]
down=[[5,6,4,10],[10,5,6,4],[5,4,10,6],[4,5,6,10],[5,6,4,10],[5,6,4,10],[6,5,4,10],[6,5,4,10]]
above=[[1849,1870,1895,1910,1925,1958],[1837,1844,1854,1871,1892,1919],[1795,1895,1909,1943],[1824,1844,1822,1837,1910],[1821,1813,1894,1905,1943],[1821,1844,1886,1903,1941],[1806,1836,1885,1947],[1750,1765,1827,1845]]
below=[[2079,2149,2199,2246],[2095,2127,2170,2184],[2086,2126,2177,2183],[2115,2142,2198,2242],[2179,2207,2276,2304],[2195,2262,2286],[2188,2228,2285,2310],[2208,2219,2290,2310]]
for j,k in enumerate([0,0,1,1,2,2,4,3]):
    x=1091+j*148.6
    txt(x+71,1628,2 if j in [1,3,5] else 1,40)
    box(x,1656,143,34,hue(k),lw=1)
    txt(x+71,1673,f"系统 {k+1:02}",29)
    box(x,1698,141,684,ec="#777",lw=2.7)
    for y in [1997,2026]:
        line([x,x+141],[y]*2,"#808080",5,(0,(9,8)))
    v=rng.laplace(0,34+3*j,6300)
    u=.135*v+np.tanh(v/63)*6+rng.normal(0,6,len(v))
    u-=rng.exponential(4+abs(v)*.035)
    px=x+82+u
    py=2011+v
    ok=(px>x+4)&(px<x+137)&(py>1725)&(py<2364)
    for mask,c in [(np.ones_like(ok),"#cecece"),((v<-30)&(u<-17),pink),((v>35)&(u>-11),blue)]:
        idx=mask&ok
        scatter(px[idx],py[idx],4.6,c,.72)
    for i,y in enumerate(above[j]):
        dot(x+40+(y-1840)*.23+rng.uniform(-6,7),y,23,pink,ink)
    for i,y in enumerate(below[j]):
        dot(x+91+(y-2150)*.12+rng.uniform(-19,12),y,23,blue,ink)
    for i,num in enumerate(up[j]):
        yy=[[1737,1766,1795,1824,1933,1981],[1720,1749,1778,1810,1899,1958],[1768,1844,1874,1942],[1732,1761,1790,1856,1941],[1788,1850,1879,1924,1978],[1748,1778,1868,1916,1972],[1778,1842,1917,1951],[1728,1764,1795,1828,1878]][j][i]
        txt(x+([62,80,66,77][i%4]),yy,f"指标{num:02}",26)
    for i,num in enumerate(down[j]):
        yy=[[2100,2177,2224,2278],[2069,2136,2202,2232],[2080,2159,2215,2246],[2086,2143,2174,2241],[2170,2236,2273,2305],[2188,2230,2265,2296],[2156,2228,2282,2315],[2183,2241,2287,2322]][j][i]
        txt(x+55,yy,f"指标{num:02}",26)
    for i in range(5):
        xx=x+4+i*33
        line([xx]*2,[2382,2394],"#333",6)
        if i in (0,2) or (i==4 and j==7): txt(xx-6,2425,["−1.0","0.0","1.0"][i//2],26,45)
txt(2303,1846,"第一类信号上调",33,90,pink)
txt(2303,2202,"第二类信号上调",33,90,blue)
txt(1697,2476,"百分比差值",32)

# J 覆盖情况
tree(2509,[1867,1978,2087,2197,2297],18,65)
txt(3022,1734,"第一类样本",50)
for y in [1767,1830,2332]:
    line([2869,3176],[y]*2,w=4)
for j,x in enumerate([2931,3094]):
    txt(x,1797,["甲区","乙区"][j],44)
    for i,y in enumerate([1867,1978,2087,2197,2297]):
        if j and i in [2,3]:
            line([x,x+27],[y-14,y+13])
            line([x,x+27],[y+13,y-14])
        else:
            line([x,x+11,x+36],[y,y+12,y-16])

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

