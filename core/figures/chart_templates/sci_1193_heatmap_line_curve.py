# -*- coding: utf-8 -*-
"""光谱和反应路径示意。曲线及能级按图估读，非实验原始数据。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, FancyBboxPatch
from scipy.interpolate import PchipInterpolator
from matplotlib.textpath import TextPath
from matplotlib.patches import PathPatch
from matplotlib.transforms import Affine2D

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "dejavusans"

base=['#009393','#00a3a3','#1616eb','#aa6000','#2298b2','#000000','#eb4e43','#ff9800']
cmap=plt.get_cmap(os.environ.get('NMA_FIG_CMAP') or 'Reds')
if os.environ.get('NMA_FIG_PALETTE') or os.environ.get('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    base=[pal[i%len(pal)] for i in range(len(base))]
elif os.environ.get('NMA_FIG_CMAP'):
    base=cmap(np.linspace(.15,.95,8))
teal,cyan,blue,ochre,sky,black,red,gold=base
reds=cmap(np.linspace(.23,.96,5)) if os.environ.get('NMA_FIG_CMAP') else ['#ffbcbc','#ff9999','#ff6969','#ce0303','#880000']
W,H=1830,1057
fig=plt.figure(figsize=(W/150,H/150))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')
u=72/150
def t(x,y,s,f=23,ang=0,ha='center',**kw):
    ax.text(x,y,s,fontsize=f*u,rotation=ang,ha=ha,va='center',rotation_mode='anchor',zorder=9,**kw)
def line(x,y,c='k',w=1.4,**kw):
    ax.plot(x,y,color=c,lw=w*u,solid_capstyle='butt',**kw)
def box(x,y,w,h,fc='none',ec='none',lw=1.4,**kw):
    ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec,lw=lw*u,**kw))
def arrow(x,y,X,Y,rad=0,c='k',w=2.3):
    ax.annotate('',(X,Y),(x,y),arrowprops=dict(arrowstyle='simple,head_length=.6,head_width=.48,tail_width=.10',color=c,lw=0,shrinkA=0,shrinkB=0,connectionstyle=f'arc3,rad={rad}'),fontsize=10.5,zorder=7)
for x,y,s in [(0,17,'a'),(589,17,'b'),(1265,17,'c'),(0,601,'d'),(925,601,'e')]:
    t(x,y,s,38,ha='left',weight='black',fontfamily='DejaVu Sans')
for x in (81,734,1305.5):
    box(x,42,493.5,398,ec='k')
for i in range(6):
    y=440-79.6*i
    line([69,81],[y,y]); t(56,y,str(i),ha='right')
t(15,241,'氢气产量 (mmol)',27,90)
labels=['CH₃OH/H₂O','CH₃OD/H₂O','CH₃OH/D₂O','CH₃OD/D₂O','CD₃OH/H₂O','CD₃OH/D₂O']
for i,(x,h,e) in enumerate(zip([122,234,346,384,496,533],[4.15,4.10,3.42,3.18,2.46,1.84],[.07,.14,.17,.12,.06,.08])):
    y=440-79.6*h
    box(x-17,y,34,440-y,teal)
    line([x,x],[y-80*e,y+80*e])
    for k in (-1,1): line([x-4,x+4],[y+k*80*e]*2)
    # 用化学式字形的矢量轮廓精确对齐斜排下标。
    formula=labels[i].replace('₃','$_3$').replace('₂','$_2$')
    glyphs=TextPath((0,0),formula,size=22)
    bounds=glyphs.get_extents()
    tr=Affine2D().translate(-bounds.xmax,-(bounds.ymin+bounds.ymax)/2).scale(1,-1).rotate_deg(-45).translate(x+[-2,-1,-5,5,-8,7][i],455)
    ax.add_patch(PathPatch(glyphs,transform=tr+ax.transData,fc='k',lw=0))
    if i>=2: t(x,y-80*e-20,['1.21','1.3','1.69','2.26'][i-2],22)
t(241,76,'$K_{\\mathrm{H}}/K_{\\mathrm{D}}=1.01$',22)
for x in (604,1280): t(x,241,'强度（任意单位）',26,90)
for i in range(-3,6):
    y=276-i*46.8
    line([722,734],[y,y]); t(710,y,f'{i*2000:,}'.replace('-','−'),ha='right')
for i in range(9):
    x=734+i*61.6
    line([x,x],[440,452]); t(x,473,str(332+i))
t(981,512,'磁场 (mT)',27)
for i,(s,c) in enumerate(zip(['H$_2$O','CH$_3$OH','40% CH$_3$OH'],[cyan,blue,ochre])):
    line([761,785],[61+29*i]*2,c,2.2);t(798,57+32*i,s,22,ha='left')
rng=np.random.default_rng(8725)
x=np.linspace(735,1227,1700)
def doublet(x,a,b):
    z=(x-a)/b
    return z*np.exp(.5*(1-z*z))
for i,c in enumerate([cyan,blue,ochre]):
    y=276+np.interp(x,np.arange(734,1231,3),rng.normal(0,1.3,166))+.5*rng.normal(size=len(x))
    for a,v in zip([814.8,911.5,951.9,1008.3,1048.4,1145.3],[110,112,111,106,106,104]):
        y+=doublet(x,a,4.25)*(v if i==2 else (6 if i==1 else 2))
    for a,v in zip([840,931.6,1023.8,1115.3],[30,66,64,29]):
        y+=doublet(x,a,4)*v*[1,-.10,.04][i]
    y+=[41,60,24][i]*np.exp((x-1227)/4.5)
    line(x,y,c,2)
t(1128,113,'·CH$_2$OH',22);arrow(1083,117,1045,168)
t(1062,410,'OH·',22);arrow(1047,397,1028,344)
for i in range(6):
    x=1799-i*71.5
    line([x,x],[440,452]);t(x,473,f'{1000+100*i:,}',22)
t(1553,512,'波数 (cm$^{-1}$)',27)
for i,c in enumerate(reds): box(1314,150-i*18.3,23.5,18.8,c)
for y,s in [(77,'20'),(168,'0')]:
    line([1337,1346],[y,y]);t(1359,y,s,19)
t(1387,119,'时间 (min)',22,-90)
box(1379.5,272,120.5,110,ec='k',lw=1.2,linestyle=(0,(6,4)))
box(1405.3,42,247.5,195.3,ec='k')
arrow(1447,272,1488,240)
t(1351,346,'H$_2$O',22);t(1555,284,'O–C–O$_{\\mathrm{s}}$',22);t(1742,71,'C–O',22)
t(1503,73,'O–C–O$_{\\mathrm{as}}$',22);t(1599,68,'C–H',22)
def spectra(knots):
    X,Y,D=np.array(knots).T
    xx=np.linspace(X[0],X[-1],1200)
    noise=np.interp(xx,np.arange(X[0],X[-1]+3,2),rng.normal(size=len(np.arange(X[0],X[-1]+3,2))))
    for i,c in enumerate(reds):
        yy=PchipInterpolator(X,Y+D*(1-i/4))(xx)
        line(xx,yy+.65*noise+.45*np.sin(xx*.8+i),c,1.55)
spectra([(1306,371,-9),(1310,377,-11),(1320,375,-9),(1332,384,-10),(1343,390,-9),(1351,371,0),(1360,402,3),(1375,363,-3),(1388,358,-2),(1397,348,1),(1403,331,7),(1414,310,16),(1421,311,13),(1429,292,28),(1435,302,28),(1451,352,0),(1461,338,3),(1473,299,14),(1480,306,8),(1489,280,7),(1496,310,-2),(1501,347,-3),(1512,298,5),(1520,319,-11),(1531,320,-9),(1540,344,-12),(1555,345,-15),(1562,349,-10),(1571,348,-10),(1595,358,-8),(1619,361,-6),(1626,369,-6),(1645,358,-11),(1665,330,-18),(1674,293,-37),(1683,209,-46),(1691,136,-63),(1697,143,-60),(1704,140,-62),(1714,204,-65),(1717,198,-59),(1725,235,-57),(1734,296,-35),(1741,320,-33),(1746,315,-30),(1758,249,-28),(1772,321,-29),(1779,353,-20),(1784,352,-18),(1790,359,-5),(1799,362,-4)])
spectra([(1406,216,2),(1418,198,7),(1423,197,7),(1428,170,13),(1445,149,23),(1455,128,33),(1464,131,30),(1468,125,29),(1476,126,26),(1487,94,53),(1493,96,53),(1506,110,54),(1513,137,41),(1525,166,23),(1542,205,-5),(1555,195,-12),(1568,170,-4),(1580,124,20),(1590,107,27),(1603,120,24),(1609,120,21),(1619,98,15),(1627,69,18),(1639,103,18),(1652,199,0)])
# 能级按相对能量标度排列，虚线连接不同路径。
box(93,648,431,373,'#fefaf1');box(524,652,313,369,'#eff2f8')
line([93,93,840],[650,1021,1021])
for i in range(3):
    y=712+i*123.7
    line([81,93],[y,y]);t(68,y,str(-i).replace('-','−'),ha='right')
t(17,836,'能量 (eV)',26,90);t(466,1045,'反应坐标',27)
for x,s in [(308,'光化学'),(680,'热化学')]: t(x,617,s+'\n基元反应',27)
levels=[[712,809,707,864,856,934],[712,810,708,830,825,948],[712,803,757,829,803,972]]
for j,c in zip([0,2,1],[sky,red,black]):
    for i,y in enumerate(levels[j]):
        x=149+i*115
        line([x,x+59],[y,y],c,4.3)
        if i<5: line([x+59,x+115],[y,levels[j][i+1]],c,1.3,ls=(0,(3,3)))
for x,y,s in [(178,692,'0.00'),(179,730,'h$^+$'),(293,827,'h$^+$ + CH$_3$OH*'),(407,688,'过渡态'),(512,809,'·CH$_2$OH*'),(515,845,'·CH$_2$OH*'),(526,883,'CH$_3$O·*'),(637,872,'过渡态'),(755,989,'HCHO*')]:
    t(x,y,s,21.5)
for x,y,values,order in [(350,714,['0.83','0.82','0.37'],[black,sky,red]),(588,794,['0.04','0.21','0.07'],[black,red,sky])]:
    for j,(v,c) in enumerate(zip(values,order)):
        box(x-25,y+30*j-14,50,28,c,alpha=.12);t(x,y+j*30,v,22)
t(350,680,'$E_{\\mathrm{a}}$',21);t(589,892,'$E_{\\mathrm{a}}$',21)
for i,(s,p,c) in enumerate(zip(['CH$_3$OH + h$^+$','CH$_3$OH + h$^+$','CH$_3$OH + ·OH(h$^+$)'],['CH$_3$O·','·CH$_2$OH','·CH$_2$OH'],[sky,black,red])):
    y=936+26*i
    t(279,y,s,21,ha='right');arrow(282,y,322,y,c=c);t(330,y,p,21,ha='left');t(299,y-12,'abc'[i],17)
# 光子、声子与载流子的传递示意，渐变由同心矢量图元构成。
t(925,631,'Ⅱ：声子驱动的脱氢过程',26,ha='left')
t(925,1034,'Ⅰ：光子驱动的羟基自由基介导碳氢键断裂',26,ha='left')
for y,h,c in [(668,125,'#fdf2eb'),(831,162,'#f2f8ed')]:
    ax.add_patch(FancyBboxPatch((970,y),311,h,boxstyle='round,pad=0,rounding_size=23',fc=c,ec='none'))
for x,y,s in [(1131,695,'2 HCHO + H$_2$'),(1076,749,'声子'),(1131,811,'2 · CH$_2$OH'),(1209,891,'2H$_2$O'),(1077,949,'2CH$_3$OH'),(1208,971,'2·OH'),(1305,881,'2h$^+$'),(1656,810,'2e$^-$'),(1754,708,'H$_2$'),(1789,870,'2H$^+$'),(1398,985,'TiO$_2$'),(1353,801,'PtLi$_2$'),(1596,810,'PtLi$_2$'),(1699,863,'PtLi$_2$')]:
    t(x,y,s,25)
for a in [(1131,791,1131,717,0),(1162,967,1163,893,-.75),(1247,894,1247,968,-.75),(1137,940,1129,835,-.12),(1762,870,1729,712,-.68)]:arrow(*a)
def sphere(x,y,r,a,b,dx=0,dy=0,aspect=1,angle=0):
    for z in np.linspace(0,1,86):
        zcol=z**.55 if r>100 else z
        col=(1-zcol)*np.array(matplotlib.colors.to_rgb(a))+zcol*np.array(matplotlib.colors.to_rgb(b))
        ax.add_patch(Ellipse((x+dx*z,y+dy*z),2*r*(1-z),2*r*(1-z)*aspect,angle=angle,fc=col,ec='none',zorder=3))
sphere(1477,884,110,'#939393','white',28,-43)
for x,y,a in [(1419,802,-35),(1539,809,38)]:sphere(x,y,20,'#ed782c','#fff45e',-2,-4,.64,a)
for x,y,r,dx,dy,c in [(1407,713,30,-100,-68,gold),(1616,956,21,83,39,'#dfaa88')]:
    for k in range(50):
        z=k/50
        ax.fill([x+dx*(1-z*.65),x-dy*.16*z,x-dx*.41,x+dy*.16*z],[y+dy*(1-z*.65),y+dx*.16*z,y-dy*.41,y-dx*.16*z],fc=c,alpha=.048,ec='none',zorder=2)
        ax.add_patch(Ellipse((x,y),r*(2+z),r*(2+z),fc=c,alpha=.015,ec='none',zorder=2))
    sphere(x,y,r,c,'#fffede')
for y in (811,873):line([1438,1516],[y,y],w=2.5,zorder=5)
arrow(1476,873,1476,812)
for x,y,s in [(1476,799,'导带'),(1476,889,'价带'),(1432,843,'光子'),(1480,924,'极化子'),(1481,961,'声子')]:t(x,y,s,21)
ax.add_patch(Ellipse((1478,927),89,37,fc='none',ec='k',ls=(0,(4,4)),lw=2*u,zorder=4))
for x,xx,s in [(1388,1438,'+'),(1567,1511,'−')]:
    a=np.linspace(0,1,120)
    line(x+(xx-x)*a,877+43*a+3*np.sin(a*13*np.pi),'#cc5900',1,zorder=4)
    ax.add_patch(Ellipse((x,877),21,21,fc='#ededed',ec='k',lw=.4,zorder=5))
    t(x,877,s,18,fontfamily='DejaVu Sans')
for X,Y in [(1369,875),(1587,878)]:
    d=-1 if X<1400 else 1
    a=np.linspace(0,1,90)
    line(X+d*(94*a+12*np.sin(2*np.pi*a)),Y-d*57*a,'k',2.4,zorder=5)
    arrow(X+78*d,Y-54*d,X+99*d,Y-57*d)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


