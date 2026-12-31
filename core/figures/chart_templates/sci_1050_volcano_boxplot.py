# -*- coding: utf-8 -*-
"""十四面板。误差范围与显著性由图中估读，模拟散点仅用于展示。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0,str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],
                     "axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
colors=["#ff2116","#314fb3","#009a37","#ff8512","#c63ca3","#bfbfbf","#83bfeb","#edab7c","#9bcb52","#191819"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
elif os.getenv("NMA_FIG_CMAP"):
    colors=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(colors)))
r,b,g,o,m,gray,sky,peach,lime,k=colors
rng=np.random.default_rng(8575)
fig=plt.figure(figsize=(1696/144,2100/144))
a=fig.add_axes([0,0,1,1],xlim=(0,1696),ylim=(2100,0))
a.axis("off")
def t(x,y,s,f=19,c=k,rot=0,h="center",weight="normal"):
    a.text(x,y,s,fontsize=f/2,color=c,ha=h,va="center",rotation=rot,weight=weight,zorder=8)
def ln(x,y,X,Y,c=k,w=1.6,ls="-"):
    a.plot([x,X],[y,Y],lw=w/2,c=c,ls=ls,solid_capstyle="butt")
def box(x,y,w,h,c="white",ec=k):
    a.add_patch(Rectangle((x,y),w,h,fc=c,ec=ec,lw=.8))
def pts(x,y,c=k,d=6,alpha=1,z=4):
    a.scatter(x,y,s=(d/2)**2,color=c,linewidths=0,alpha=alpha,zorder=z)
def axis(x,y,X,Y,ticks,lab="",offset=50,digits=None,fs=19):
    ln(x,y,x,Y)
    ln(x,Y,X,Y)
    for v in ticks:
        yy=Y-v[1]
        ln(x-9,yy,x,yy)
        t(x-11,yy,str(v[0]) if digits is None else f'{v[0]:.{digits}f}',fs,h="right")
    if lab:t(x-offset,(y+Y)/2,lab,fs+1,rot=90)
def scale(vals,u):
    return [(v,v*u) for v in vals]
def bar(x,Y,u,w,mean,err,c,fill="white",dots=(),d=7):
    top=Y-u*mean
    box(x-w/2,top,w,Y-top,fill)
    for s in (-1,1):
        end=top+s*u*err
        ln(x,top,x,end,c,1.35)
        ln(x-w*.29,end,x+w*.29,end,c,1.35)
    for i,v in enumerate(dots):
        pts(x+(i%3-1)*w*.15,Y-u*v,c,d)
def bracket(x,X,y,lo,hi,p,fs=17):
    ln(x,lo,x,y)
    ln(x,y,X,y)
    ln(X,y,X,hi)
    a.text((x+X)/2,y-5,"P="+p,rotation=90,fontsize=fs/2,ha="center",va="bottom")
for letter,(x,y) in zip("ABCDEFGHIJKLMN",[(14,13),(1031,13),(14,347),(256,347),(446,347),(15,958),(132,958),(530,958),(770,958),(1133,958),(26,1583),(707,1583),(1151,1583),(1444,1583)]):
    t(x,y,letter,33,weight="bold")
# A
for i,s in enumerate(["混合输入信号库","每项指标配置两路信号","低负载，每单元平均 0.3 路"]):
    t(2,49+24*i,s,19,h="left")
for i,(x,y) in enumerate([(20,169),(61,168),(94,168),(40,144),(71,141)]):
    angles=np.arange(20)*np.pi/10
    rad=np.tile([13,9],10)
    a.fill(x+rad*np.cos(angles),y+rad*np.sin(angles),c=g)
    a.add_patch(Circle((x,y),7,fc="white"))
    ln(x-4,y+3,x+4,y-4,[sky,r,o,o,b][i],2)
for x in [154,193,232,386,425,464]:
    for j in range(2):
        y=201+j*41+(11 if x in [193,425] else 0)+(8 if x>300 else 0)
        X=x+rng.uniform(-2,2)
        a.add_patch(Circle((X,y),17,fc=lime,ec=peach,lw=.65))
        c=gray if x<300 else [o,b,r][([386,425,464].index(x)+j*2)%3]
        a.add_patch(Circle((X+rng.uniform(-4,4),y+rng.uniform(-4,4)),10,fc=c,ec=m if x<300 else c,alpha=.65,lw=.5))
for x,X in [(59,121),(253,359),(500,679)]:
    a.annotate("",(X,226),(x,187 if x==59 else 226),arrowprops=dict(arrowstyle="->",color=k,lw=.85,mutation_scale=9,connectionstyle="angle,angleA=-90,angleB=180,rad=10" if x==59 else "arc3"))
t(99,293,"表达模块 09 的基准单元\n或指标 01 的变体单元",19,h="left")
t(429,158,"第 8 天")
t(589,201,"1）与信号探针\n进行匹配",18)
t(566,247,"2）分选")
ln(713,144,713,290)
ln(713,290,959,290)
t(694,219,"单元数",18,rot=90)
t(828,129,"分离单元并进行\n高深度信号读取")
xx=np.linspace(766,887,300)
yy=290-116*(np.exp(-((xx-828)/30)**2)*.45+.55*np.maximum(0,1-abs(xx-828)/61)**1.3)
for l,h,alpha in [(765,813,.16),(813,842,.31),(842,890,.64)]:
    a.fill_between(xx,yy,290,where=(xx>=l)&(xx<=h),color=g,alpha=alpha)
a.plot(xx,yy,c=k,lw=.8)
for x in [813,842]:ln(x,195,x,290,ls="--")
t(757,207,"低 30%")
t(903,207,"高 30%")
t(832,309,"指标 02 / 指标 03")
# B
axis(1041,139,1686,778,[(i,7+90.4*i) for i in range(8)],"-log$_{10}$ P 值",53)
for i in range(-3,4):
    x=1363+107.4*i
    ln(x,778,x,789)
    t(x,801,str(i))
t(1360,846,"指标 01 变体筛选中的 log$_2$ 倍数变化\n（已剔除基准组命中项）",21)
t(1115,109,"指标 02 升高\n（特定状态）",19,"#b60024")
t(1601,109,"指标 02 降低\n（特定状态）",19,"#b60024")
t(1367,100,"•  关联项",20,weight="bold")
for x in [1255,1470]:ln(x,140,x,778,k,.9,":")
ln(1041,589,1684,589,k,1.2,"--")
for n,c,alpha in [(8500,k,.23),(1040,k,.98)]:
    v=rng.exponential(1.05,n)
    side=rng.choice([-1,1],n)
    u=side*(np.sqrt(v)*(.265+.115*min(1,n/3000))+rng.normal(0,.080+.045*v,n))
    u[::137]*=2.1
    v=np.minimum(6.65,.07+v*.86+rng.exponential(.10,n))
    mask=np.abs(u)<2.94
    pts(1363+107.4*u[mask],771-90.4*v[mask],c,5,alpha)
pts(1524,170,r,10)
pts(1524,170,k,5,z=5)
t(1524,156,"指标 04",17,r)
# C, D
axis(59,401,218,724,scale(range(0,16,5),21.5),"指标 02 相对基准组的水平",45)
axis(303,402,409,724,scale([0,.5,1,1.5],215),"指标 02 相对基准组的水平",56,1)
for x,u,mean,err,c,ds,lab,p in [(91,21.5,12.8,.8,k,[12.1,12.8,13.7],"指标 01 变体",""),(139,21.5,.94,.13,r,[.84,1.11,.99],"变体缺失 04 组 1","1.7E-5"),(188,21.5,1,.22,r,[.78,1.25,1.14],"变体缺失 04 组 2","2.0E-5"),(334,215,1.02,.28,k,[.71,1.13,1.25],"基准组",""),(379,215,1,.067,r,[1.06,.94,1.02],"基准组缺失 04","0.8971")]:
    bar(x,724,u,28,mean,err,c,dots=ds,d=12)
    ln(x,724,x,735)
    a.text(x+7,735,lab,ha="right",va="top",rotation=80,fontsize=8.4)
    if p:a.text(x,724-u*(mean+err)-13,"P="+p,ha="center",va="bottom",rotation=90,fontsize=8)
# E
axis(488,402,982,722,scale(np.arange(5)*.2,400),"信号输入占比（%）",53,1)
for i,(x,v,e) in enumerate(zip([507,535,564,592,624,637,652,663,687,709,721,753,781,810,838,870,881,905,933,956,966],[.076,.124,.57,.183,.014,.015,.018,.029,.08,.022,.023,.215,.33,.272,.208,.031,.039,.043,.061,.057,.065],[.096,.027,.014,.036,.003,.003,.005,.009,.015,.005,.004,.055,.083,.021,.062,.008,.016,.046,.033,.011,.01])):
    c=[m,k,r,b,m,m,k,k,r,b,b][i%11]
    bar(x,722,400,10 if i%11 in [4,5,6,7,9,10] else 16,v,e,c,"white" if i<11 else gray,[v-e*.63,v+e*.72],7)
for data in [(507,534,638,648,648,"0.5525"),(534,564,454,638,475,"0.0022"),(629,657,695,707,707,"0.2508"),(657,687,655,695,675,"0.0438"),(687,714,643,655,678,"0.0252"),(753,781,539,608,550,"0.2390"),(781,811,527,539,591,"0.4331"),(811,839,521,527,596,"0.2879"),(876,905,674,687,681,"0.8779"),(905,934,634,674,675,"0.6655"),(934,962,628,634,678,"0.9130")]:bracket(*data,fs=15.5)
ln(564,454,564,421)
ln(564,421,592,421)
ln(592,421,592,622)
t(599,410,"P=0.0049",16)
for x in [507,629,753,876]:
    X=x+(85 if x in [507,753] else 86)
    ln(x,722,x,731)
    ln(x,731,X,731)
    ln(X,731,X,722)
    t((x+X)/2,744,"特征 1" if x in [507,753] else "特征 2",18)
for x,s in [(504,"指标 02"),(752,"指标 05")]:
    ln(x,759,x+213,759)
    t(x+107,771,s)
for x,s,c in [(560,"•基准缺失",m),(644,"•基准",k),(734,"•指标 01 变体",r),(886,"•变体缺失 04",b)]:t(x,799,s,18,c)
for y,c,marks,label in [(823,b,[470,539,610,627,672,679,754,764,945],"02"),(869,k,[547,554,574,591,636,698,750,808,944],"05")]:
    ln(469,y,945,y,c,2)
    for x in np.arange(481,943,17):a.plot([x+2,x,x+2],[y-3,y,y+3],c=c,lw=.65)
    for x in marks:box(x-2,y-9,4,18,c,c)
    if c==k:box(467,y-5,85,10,k)
    t(976,y,"指标"+label,16)
    t(905,y+14,"配对区间 ><",13,m)
# F
for x,n in [(21,6),(57,5)]:
    t(x,1018,"模块"+str(110 if n==6 else 90),19,rot=-90)
    box(x-12,1051,24,401,"#555555","#555555")
    for i,(y,H) in enumerate([(1061,47),(1129,41),(1195,76),(1290,78),(1393,50),(1453,68)][:n]):
        box(x-12,y,24,H,sky,sky)
        t(x,y+H/2,["域 1","域 2","区域 03","区域 04","域 5","区域 06"][i],17,rot=-90)
# G
axis(168,1074,456,1369,scale(range(5),73.75),"指标 02 相对水平",43)
ln(168,1295,456,1295,k,2,(0,(10,6)))
for i,(v,e,p) in enumerate(zip([2.76,1.95,1.18,2.6,1.32,1.27],[.63,.36,.16,.64,.14,.48],["0.0094","0.0356","0.0756","0.0129","0.0097","0.3927"])):
    x=198+45.5*i
    bar(x,1369,73.75,27,v,e,r,dots=[v+e,v-e*.14,v-e],d=11)
    ln(x,1369,x,1377)
    a.text(x+7,1380,["＋模块 110","＋模块 90","＋110 缺域 2","＋110 缺域 1","＋110 缺域 3","＋110 缺域 5"][i],fontsize=8,rotation=80,ha="right",va="top")
    if i%3==0:t(x+11,1369-73.75*(v+e)-31,"P="+p,17)
    else:a.text(x,1369-73.75*(v+e)-10,"P="+p,fontsize=8,rotation=90,ha="center",va="bottom")
ln(161,1493,434,1493)
t(296,1507,"指标 01 变体缺失 04",18)
# H
axis(574,1074,707,1370,[(i,174+31.5*i) for i in [2,0,-2,-4]],"扰动单元相对基准单元的\nlog$_2$ 倍数变化",68)
for i,(x,c) in enumerate([(604,"#a9c9e8"),(672,peach)]):
    y=np.linspace(1086+i*31,1357-i*38,200)
    width=27*np.exp(-.5*((y-1239-i*3)/23)**2)+.6
    a.fill_betweenx(y,x-width,x+width,fc=c,ec="#777777",lw=.7,alpha=.89)
    yy=rng.normal(1240,21,115)
    pts(x+rng.normal(0,3,len(yy)),yy,k,2,.38)
    ln(x-10,1238+i*4,x+11,1238+i*4)
    ln(x,1370,x,1380)
    t(x,1442,["基准单元中\n的扰动模式 1","缺失 04 单元中\n的扰动模式 1"][i],18,rot=90)
t(660,1106,"P=0.9432",17)
# I
t(939,1023,"对照配对",19,b)
t(939,1047,"候选配对",19,r)
for j,Y in enumerate([1186,1380]):
    s=["校正前","校正后"][j]
    axis(808,Y-131,1053,Y,[(i,5+i*10) for i in range(0,13,2)],s+"模式 2\n倍数变化",51,None,16)
    ln(819,Y-5,1053,Y-105,k,1)
    for i in range(0,11,2):
        x=819+i*23.4
        ln(x,Y,x,Y+6)
        t(x,Y+12,str(i),16)
    t(934,Y+34,s+"模式 1 的倍数变化",17)
    for col,N in [(b,700),(r,330)]:
        u=rng.exponential(.48,N)
        v=np.minimum(11.85,rng.pareto(1.65,N)*.54)
        if col==b:
            X=np.maximum(.15,rng.normal(1.28,.43,N)+u*.29)
            V=1.5+v+abs(rng.normal(0,.45,N))
        else:
            X=1.5+u*1.32
            V=.52+v*.42+abs(rng.normal(0,.45,N))
        if j:
            X=np.maximum(.04,X-.14)
            V=np.maximum(.94,V-.15)
            if col==b:X[:575]=.85
            else:V[:265]=.94
        pts(819+X*23.4,Y-5-V*10,col,2,.72)
# J
axis(1150,1076,1585,1370,[(f"{i/5:g}",14+53.3*i) for i in range(6)],"累计比例",50)
for i in range(-8,9,2):
    x=1366+26.2*i
    ln(x,1370,x,1378)
    t(x,1389,str(i))
for col,mu,s,tail in [(r,-.65,.29,.16),(o,-.35,.235,.07),(g,-.27,.166,.05),(b,-.06,.29,.02),(m,.02,.32,.02)]:
    arr=np.sort(np.r_[rng.logistic(mu,s,1350),rng.logistic(-1.38,.61,int(tail*1350)),-7.5,7.6])
    a.step(1366+26.2*arr,1356-np.linspace(0,267,len(arr)),where="post",lw=.95,c=col)
for y,s,c in [(1228,"候选配对",r),(1249,"对照配对（P=2E-146）",b),(1289,"其他配对中包含的观测指标",k),(1310,"与候选配对共有（P=2E-194）",m),(1331,"基准模式 1 倍数 > 1（P=8E-117）",g),(1351,"两种模式倍数均 ≥ 1.5（P=6E-19）",o)]:
    t(1373,y,s,15,c,h="left")
t(1217,1421,"log$_2$（",21)
ln(1247,1422,1527,1422)
t(1387,1410,"模式 1 缺失 04 时的倍数变化",17)
t(1387,1435,"模式 1 基准组的倍数变化",17)
t(1544,1421,"）",25)
# K–N
def group(x,X,y,s,f=17):
    ln(x,y,X,y)
    t((x+X)/2,y+14,s,f)
def foot(x,labels,cs,sp):
    for i,(s,c) in enumerate(zip(labels,cs)):
        t(x+sp[i],2042 if len(cs)==3 else 2090,"•"+s,18,c)
for j,(left,right,centers,u,values,errs,ps,tops,ids) in enumerate([
(105,657,[155,245,335,425,515,605],96,[[1,1.47,1.07],[1,1.55,1.07],[.99,2.18,1.49],[1,.96,1.11],[.99,.90,1.12],[1,.92,.90]],[[.07,.04,.05],[.04,.026,.075],[.057,.09,.074],[.21,.26,.22],[.05,.2,.2],[.14,.31,.13]],["0.0001","0.0001","7E-5","0.0005","1.5E-5","0.0004","0.8241","0.4670","0.4781","0.2487","0.6965","0.9573"],[1758,1765,1755,1762,1685,1692,1780,1787,1780,1787,1788,1794],[6,7,8,9,10,11]),
(787,1064,[837,926,1015],136,[[1,1.37,.75],[1,1.47,.30],[1,.86,1.13]],[[.07,.22,.18],[.1,.24,.13],[.19,.055,.25]],["0.0431","0.0177","0.0354","0.0017","0.2516","0.1525"],[1682,1689,1669,1676,1729,1706],[12,13,14]),
(1193,1380,[1228,1287,1346],160,[[1,1.03],[1,.72],[1.01,1.03]],[[.22,.18],[.09,.06],[.25,.08]],["0.8842","0.0124","0.8994"],[],[6,7,8]),
(1509,1637,[1543,1602],160,[[1,.95],[1,.93]],[[.21,.07],[.04,.22]],["0.7193","0.6329"],[],[12,13])]):
    axis(left,1689,right,1928,scale(np.arange(6 if j==0 else 4)*.5,u),"相对水平",61 if j<2 else 50,1,18)
    for i,x in enumerate(centers):
        ds=values[i]
        xs=x+(np.arange(len(ds))-(len(ds)-1)/2)*30
        for h,(xx,v,e,c) in enumerate(zip(xs,ds,errs[i],[k,r,b])):
            bar(xx,1928,u,18,v,e,c,gray if (j==0 and i>=3) or (j==1 and i==2) else "white",[v+e*.97,v-e*.19,v-e*.89],6.5)
        ln(xs[0],1928,xs[0],1934)
        ln(xs[-1],1928,xs[-1],1934)
        ln(xs[0],1934,xs[-1],1934)
        if j<2:
            t(x,1948,f"指标 {ids[i]:02d}",17)
            for h in range(2):
                z=i*2+h
                bracket(xs[h],xs[h+1],tops[z],1928-u*(ds[h]+errs[i][h])-7 if h==0 else tops[z-1],1928-u*(ds[h+1]+errs[i][h+1])-7,ps[z],18)
        else:
            t(x,1975,f"指标 {ids[i]:02d}",17,rot=90)
            a.text(xs[1],1928-u*(ds[1]+errs[i][1])-10,"P="+ps[i],rotation=90,ha="center",va="bottom",fontsize=9)
    mid=(left+right)/2
    if j<2:
        split=3-j
        group(centers[0]-30,centers[split-1]+30,1966,"候选配对")
        group(centers[split]-32,centers[-1]+32,1966,"对照配对")
        group(left+13,right-14,1999,"系统 562 中模块 09 的目标指标",19)
        foot(mid,["对照",f"指标 {15+j}",f"指标 {15+j} 与 17"],[k,r,b],[-105,-32,74])
    else:
        group(centers[0]-22,centers[-1]+22,2020,"系统 562 缺失 04",18)
        t(mid,2062,"模块 09 的目标指标",18)
        foot(mid,["对照",f"指标 {13+j}"],[k,r],[-41,35])

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.012,facecolor="#FFFFFF")
plt.close(fig)


