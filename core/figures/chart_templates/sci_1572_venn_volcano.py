# -*- coding: utf-8 -*-
"""多组工况下的响应、富集和信号转换示意。数据按参考图近似重建。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, Polygon, FancyBboxPatch, Arc
from matplotlib.colors import to_rgb
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],"svg.fonttype":"none","axes.unicode_minus":False,"mathtext.fontset":"stix"})
base=["#ff8b19","#6d58a6","#ebe415","#009291","#6c79bf","#005ba3","#aa0852","#e12281","#006455","#303daa","#e70e32","#ee784c","#4376a7","#e1ab22","#46a35b","#ce453d"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    base=[pal[i%len(pal)] for i in range(len(base))]
elif os.getenv("NMA_FIG_CMAP"):
    base=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.08,.9,len(base)))
def mix(c,a):
    return 1-(1-np.array(to_rgb(c)))*a
fill=["#fac490","#a599c1","#f4f397","#85b9bb","#a6aad0","#bbc7dc","#bd7e94","#e5b6ce","#7ebfb4","#9cd7e5","#dc4544","#f0a678","#4978ab"]
if any(os.getenv(k) for k in ("NMA_FIG_PALETTE","NMA_FIG_CMAP","NMA_FIG_CUSTOM_COLORS")):
    fill=[mix(c,.58) for c in base]
rng=np.random.default_rng(9127)
fig=plt.figure(figsize=(1790/144,2284/144))
ax=fig.add_axes([0,0,1,1],xlim=(-4,1794),ylim=(2290,-4))
ax.axis("off")
def t(x,y,s,size=20,ha="center",color="#231f20",**kw):
    ax.text(x,y,s,ha=ha,va="center",fontsize=size/2,color=color,**kw)
def line(x,y,X,Y,w=1.25,c="#231f20"):
    ax.plot([x,X],[y,Y],color=c,lw=w/2,solid_capstyle="butt",zorder=1.6)
def rect(x,y,w,h,i,f=None):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fill[i] if f is None else f,edgecolor=base[5 if i==12 else i],lw=.55))
def oval(x,y,w,h,f,c,lw=2):
    ax.add_patch(Ellipse((x,y),w,h,facecolor=f,edgecolor=c,lw=lw/2))
def dots(x,y,i,r=9):
    ax.scatter(x,y,s=(r/2)**2,facecolors="#d0d0d0",edgecolors=base[5 if i==12 else i],linewidths=1.25,zorder=2.2)
def arrow(x,y,X,Y,bend=0,c="#231f20"):
    ax.annotate("",(X,Y),(x,y),arrowprops=dict(arrowstyle="-|>,head_width=0.23,head_length=0.5",mutation_scale=10,color=c,lw=1,connectionstyle=f"arc3,rad={bend}"))
def bracket(x,X,y,a,b,p="< 0.0001",dx=0):
    line(x,a,x,y);line(x,y,X,y);line(X,y,X,b)
    t((x+X)/2+dx,y-13,"$P$ "+p,17)
def axis(x,y,X,top,unit,ticks,label="相对响应率 (%)",offset=78):
    line(x,top,x,y);line(x-12,y,X,y)
    for v in ticks:
        z=y-v*unit
        line(x-12,z,x,z)
        t(x-21,z,str(v),20,"right")
    t(x-offset,(top+y)/2,label,20,rotation=90)
def tick(x,y):
    line(x,y,x,y+12)
def legend(x,y,i,s):
    rect(x,y-13,47,25,i,mix("#ad8fb9",.64) if i==1 and isinstance(base[1],str) and base[1]=="#6d58a6" else fill[i])
    t(x+57,y,s,20,"left")
def bars(x,y,X,top,u,xs,vs,cs,rows=(),spread=1.3,width=14,ticks=(0,50,100),**kw):
    axis(x,y,X,top,u,ticks,**kw)
    for j,(xx,v,i) in enumerate(zip(xs,vs,cs)):
        tick(xx,y)
        d=np.atleast_1d(v)
        z=y-d.mean()*u
        rect(xx-width/2,z,width,y-z,i)
        if len(d)==1:
            noise=rng.normal(0,spread,5)
            d=d+noise-noise.mean()
        else:
            err=d.std()*u/np.sqrt(len(d))
            for zz in (z-err,z+err):
                line(xx-5,zz,xx+5,zz,2,base[i])
            line(xx,z-err,xx,z+err,2,base[i])
        dots(xx+np.linspace(-4.6,4.6,len(d)),y-d*u,i)
    for k,(name,ids) in enumerate(rows):
        yy=y+31+29*k
        t(x,yy,name,19,"right")
        for j in ids:
            t(xs[j],yy,"+",20)
for ch,(x,y) in zip("abcdefghijklmno",[(0,13),(580,13),(844,13),(0,430),(769,430),(1170,430),(0,891),(520,891),(1249,891),(0,1387),(734,1387),(1,1866),(606,1866),(1181,1866),(1635,1866)]):
    t(x,y,ch,32,"left",fontweight="black",fontfamily="DejaVu Sans")
A,B="系统甲","系统乙"
C,D="系统甲-增强","系统乙-增强"
r,s,q,h,l="处理甲","处理乙","干预项","信号甲","信号丙"
for x,title in [(187,A),(488,B),(1111,A),(1600,B)]:
    t(x,20,title)
for x,y in [(184,79),(1210,39),(246,475)]:
    legend(x,y,0,"对照");legend(x+120,y,1,"增强组")
for x,y,u,ds in [(114,335,46,[[1.17,1.05,1.27,.2,.88,1.19],[2.74,1.98,2.83,2.54,2.08,2.97,2.78,2.56],[.42,.7,.93,1.26,1.6,.44,.73,.97]]),(415,333,16.67,[[.3,1.2,1.1,2.1,.45,1.56,.23,.89],[8.26,7.61,7.04,8.59,9.97,7.4,8.45],[1.44,1.12,1.94,.4,.96,1.52,1.31]])]:
    axis(x,y,x+146,150,u,range(5) if u>20 else (0,5,10),"归一化信号甲\n相对丰度",70)
    for j,d in enumerate(ds):
        xx=x+29+44*j
        tick(xx,y)
        z=y-np.mean(d)*u
        err=np.std(d,ddof=1)*u
        for zz in [z-err,z+err]:line(xx-8,zz,xx+8,zz,2.5,"black")
        line(xx,z-err,xx,z+err,2.5,"black");line(xx-14,z,xx+14,z,3,"black")
        dots(xx+np.array([-10,-10,-4,0,0,5,10,10][:len(d)]),y-u*np.array(d),int(j>0))
    t(x,y+29,q,19,"right");t(x+117,y+29,"+")
    off=0 if u>20 else -34
    bracket(x+29,x+73,174+off,246+off,194+off)
    bracket(x+73,x+117,135+off,148+off,236 if u>20 else 269)
for x,i,label in [(619,9,"初始\n信号"),(728,7,h)]:
    oval(x,164,81,81,fill[i],base[i]);t(x,164,label)
ax.add_patch(FancyBboxPatch((690,257),103,46,boxstyle="round,pad=0,rounding_size=23",fc=fill[8],ec=base[8],lw=1))
t(742,280,"输入源");t(669,86,"转换项")
arrow(637,122,702,122,.7);arrow(702,122,637,122,-.7);arrow(740,253,724,207,.55)
for x,v in [(933,[100,92,98,86,80,82,100,92,96,91,21,32]),(1422,[100,91,97,86,81,79,100,93,92,89,21,25])]:
    xs=[x+18+27.3*j+18*(j>=6) for j in range(12)]
    bars(x,286,x+355,101,1.68,xs,v,[0]*6+[1]*6,[(r,[1,4,7,10]),(s,[2,5,8,11]),(q,[3,4,5,9,10,11])],1.9)
    z=90 if x==933 else 94
    bracket(x+256,x+319,z,z+22,z+89)
    line(x+228,z+23,x+283,z+23);line(x+305,z+89,x+333,z+89)
t(325,433,"输入源受限")
for x,title,v in [(118,A,[100,86,88,100,42,45]),(451,B,[100,86,91,100,40,40])]:
    t(x+97,511,title)
    bars(x,732,x+193,550,1.52,[x+j for j in (18,46,73,119,147,174)],v,[0]*3+[1]*3,[(r,[1,4]),(s,[2,5])],.7)
    bracket(x+122,x+162,551,568,620);line(x+148,620,x+176,620)
t(970,433,"实际工况");legend(809,471,0,"系统乙-对照");legend(809,510,1,D)
bars(858,734,1081,551,1.215,[874,899,923,948,990,1014,1039,1064],[[28,18,27,19,28],[14,26,20,15,18],[21,25,28,20,22],[11,27,16,25,17],[72,34,52,44,77,29,67,55,36],[87,74,65,50,75,88],[80,69,60,119,42,58,75,66],[14,9,25,8,14]],[0]*4+[1]*4,[(q,[1,3,5,7]),(r,[2,3,6,7])],ticks=(0,50,100,150),label="模块数量")
bracket(1026,1064,568,575,595);line(1012,575,1040,575)
for x,title,v in [(1261,C,[19,78,22,30,73,30]),(1561,D,[15,99,15,27,96,17])]:
    t(x+91,433,title)
    xs=[x+j for j in (18,43,70,113,139,165)]
    bars(x,713,x+183,524,1.72,xs,v,[2,3,4]*2,[(h,[1,4]),("信号乙",[2,5])],1.9,offset=80)
    for j in range(2):
        a=xs[3*j]
        line(a-12,792,a+55,792);t(a+21,822,q+"\n+"+[r,s][j],19)
        z=540 if x==1261 else 510-j*4
        bracket(a,a+25,z,669 if x==1261 else 620,z+23,dx=-5)
        bracket(a,a+55,z-41,z-23,z-23,[["= 0.0473","< 0.9999"],["= 0.5397","= 0.9984"]][int(x>1300)][j])
t(272,894,"输入源受限")
for x,title,v in [(116,C,[38,97,42,95]),(344,D,[40,94,40,94])]:
    t(x+57,929,title)
    bars(x,1173,x+113,985,1.71,[x+j for j in (15,38,76,98)],v,[2,3]*2,[(h,[1,3])],.45,width=11,offset=76)
    for j in range(2):
        a=x+15+60*j
        bracket(a,a+23,970+j*15,1081-j*33,985+j*15,dx=-17+j*45)
        line(a-19,1225,a+36,1225);t(a+9,1241,[r,s][j],17)
# 用平滑轮廓与嵌套色阶绘制流程中的模块
def unit(x,y,i,j,scale=1):
    a=np.linspace(0,2*np.pi,72)
    phase=rng.uniform(0,6)
    b=(1+.086*np.cos(4*a+phase)+.046*np.cos(6*a-phase))*scale
    for u in np.linspace(1,.12,13):
        xx=x+25*b*u*np.cos(a)+(1-u)*3
        yy=y+20*b*u*np.sin(a)+.32*np.cos(phase)*25*b*u*np.cos(a)-(1-u)*3
        ax.add_patch(Polygon(np.c_[xx,yy],fc=mix(base[i],.43+.57*u),ec="none"))
    for u in np.linspace(1,.23,7):
        oval(x+4*(1-u),y-3*(1-u),22*scale*u,19*scale*u,mix(base[j],.60+.4*u),"none")
def group(x,y,i,same=False):
    for k,(dx,dy) in enumerate([(0,0),(59,5),(1,56),(52,60)]):
        unit(x+dx,y+dy,i,i if same else [12,13,14,15][k],1.08 if same else 1)
for y,i in [(986,11),(1127,1)]:
    group(566+9,y,i,True)
t(586,941,"对照组");t(597,1226,"增强组")
t(669,1020,"随机干预\n模块库\n批量导入\n(强度 = 0.3)",19,"left")
arrow(669,1091,785,1091);arrow(704,1130,743,1091,.5)
for k in range(4):
    x,y=687+36*(k%2),1142+33*(k//2)
    oval(x,y,24,24,"white","#374562",3.8)
    ax.add_patch(Arc((x,y),24,24,theta1=45,theta2=130,color=base[[14,13,12,15][k]],lw=1.9))
for y,i in [(952,11),(1174,1)]:
    group(841,y,i)
    for dy,label in ([(-72,"基准"),(61,r)] if i==11 else [(-40,"基准"),(88,r)]):
        group(1081,y+dy,i)
        t(976,y+(-41 if dy<0 else 89)+(18 if i==1 else 0),label)
    y+=19*(i==1)
    arrow(944,y+15,1020,y-16);arrow(945,y+30,1020,y+60)
for y in [1264,1321]:
    t(1078,y,"×",36,color="#c30829",fontweight="bold")
for x,name in [(1432,"负向富集"),(1600,"正向富集")]:
    t(x,954,name,17);t(x,979,"增强组 + 处理甲",17)
arrow(1515,1000,1350,1000);arrow(1521,1000,1687,1000)
line(1337,1033,1337,1203);line(1337,1191,1691,1191)
for v in range(-10,11,5):
    xx=1514+17.7*v
    line(xx,1191,xx,1203);t(xx,1222,str(v))
for y,i,name,mark,lab in [(1079,3,B,1430,1422),(1147,1,A,1374,1374)]:
    line(1325,y,1337,y);t(1317,y,name,19,"right")
    xx=rng.normal(1514,28,94)
    yy=rng.normal(y,7*np.exp(-((xx-1514)/42)**2))
    ends=[1408,1420,1448,1578,1596,1604,1616,1656] if i==3 else [1365,1397,1446,1581,1600,1626]
    dots(np.r_[xx,ends],np.r_[yy,rng.normal(y,1,len(ends))],i,13)
    oval(mark,y-1,14,14,fill[10],base[10])
    t(lab,y-53,"指标五",18,color=base[10]);arrow(lab,y-43,mark-2,y-10,c=base[10])
t(1443,1278,r"$\log_2$ 相对负向评分",19,"right")
t(1457,1279,"(",45);t(1747,1279,")",45)
line(1465,1278,1740,1278)
for y,name in [(1259,"增强组"),(1297,"对照组")]:
    t(1603,y,name+" 处理甲与基准之比",19)
t(333,1410,"负向富集程度\n前五项指标")
for x,y,col,edge,name in [(256,1603,3,"#008e90",D),(429,1599,1,"#60348b",C)]:
    oval(x,y,292,292,(*to_rgb(base[col]),.44),edge,2.3)
    t(x,1781,name)
for x,n in [(171,1),(430,6)]:
    t(x,1602,"\n".join("指标"+z for z in "一二三四五六七八九"[n-1:n+3]),20,"left")
t(340,1598,"指标五",19,color=base[10])
for x,i,lab in [(1010,1,"对照"),(1156,5,"干预组 1"),(1362,12,"干预组 2")]:
    rect(x,1383,30,16,i);t(x+40,1391,lab,19,"left")
for x,title,v in [(822,C,[100,94,94,94,100,38,39,87,100,40,44,88]),(1351,D,[100,98,99,100,100,33,34,92,100,33,34,93])]:
    t(x+198,1427,title)
    xs=[x+19+29*j+19*(j//4) for j in range(12)]
    bars(x,1707,x+395,1495,1.93,xs,v,[1]*4+[5]*4+[12]*4,[(r,[1,2,3,5,6,7,9,10,11]),(h,[2,6,10]),(l,[3,7,11])],.55,width=15)
    for j in (4,8):
        a=xs[j]
        z=1475-3*(j//4-1)-10*(x>1000)
        bracket(a,a+42,z,z+25,z+7)
        line(a+26,z+7,a+58,z+7)
        bracket(a+27,a+85,z+45,z+96,z+54,dx=7)
t(1386,1834,"输入源受限")
for x,title,v in [(89,C,[100,79,79,38,39,76]),(389,D,[100,85,85,41,41,76]),(692,C,[100,96,96,44,93]),(977,D,[100,96,98,48,85]),(1269,C,[100,35,97]),(1474,D,[100,42,95])]:
    n=len(v)
    t(x+{6:92,5:77,3:49}[n],1869,title)
    xs=[x+19+28.8*j for j in range(n)]
    rows=[(r,[1,2]),(l,[2])] if n==3 else [("干预乙" if n==6 else q,[1]+list(range(3,n))),(r,range(2,n))]
    if n==6:rows.append((h,[4]))
    if n>3:rows.append((l,[n-1]))
    bars(x,2159,x+{6:184,5:155,3:98}[n],1947,1.93,xs,v,{3:[1,2,6],5:[1,1,1,2,6],6:[1,1,1,2,3,6]}[n],rows,.8,width=15)
    if n==6:
        z=1947 if x<200 else 1933
        bracket(x+47,x+104,z,z+4,z+12)
        bracket(x+79,x+104,z+35,z+51,z+96)
        bracket(x+111,x+161,z+52,z+54,z+57,dx=16)
    elif n==5:
        bracket(x+44,x+101,1911,1915,1923)
        bracket(x+76,x+101,1946,1962,2007)
        bracket(x+109,x+136,1963,1965,1967,dx=23)
    else:
        bracket(x+18,x+59,1930,1955,1938)
        line(x+43,1938,x+75,1938)
oval(1708,1938,102,102,fill[7],base[7]);t(1708,1938,h)
arrow(1708,2000,1708,2081)
t(1754,2038,"指标五",18)
oval(1708,2134,139,92,mix(base[6],.68),base[6]);t(1708,2134,l,color="white")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,facecolor="white")
plt.close(fig)

