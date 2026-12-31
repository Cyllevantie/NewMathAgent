# -*- coding: utf-8 -*-
"""七面板示意。谱形按图估读，散点、噪声和电势波动为模拟值。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline
from matplotlib.patches import Polygon, Rectangle, Circle
from matplotlib.colors import to_rgb

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix","lines.solid_capstyle":"round","lines.dash_capstyle":"round"})
colors=['#0017ce','#48beff','#76a9d8','#62cdf1','#96def9','#ffaaaa','#8cb9d9','#4073cc','#ff914c','#b6c8e7','#ffd2d2']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
if os.getenv('NMA_FIG_CMAP'):
    cmap=plt.get_cmap(os.environ['NMA_FIG_CMAP'])
    colors[2:5]=[cmap(v) for v in (.35,.63,.82)]
blue,cyan,steel,sky,light,pink,wire,edge,orange,pale,rose=colors
rng=np.random.default_rng(8631)
W,H=2161,2005
fig=plt.figure(figsize=(W/144,H/144))
def panel(x,y,w,h):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H],xlim=(x,x+w),ylim=(y+h,y))
    a.set_axis_off()
    return a
A=panel(0,0,W,H)
def label(x,y,s,size=26,ha='center',**kw):
    A.text(x,y,s,fontsize=size/2,va='center',ha=ha,**kw)
def line(x,y,u,v,c='k',w=1.3,style='-'):
    A.plot([x,u],[y,v],color=c,lw=w/2,ls=style)
def poly(points,c,ec='none',lw=1):
    A.add_patch(Polygon(points,fc=c,ec=ec,lw=lw/2))
def box(x,y,w,h,c):
    A.add_patch(Rectangle((x,y),w,h,fc=c))
for letter,(x,y) in zip('abcdefg',[(12,18),(798,18),(1527,18),(14,815),(1625,815),(11,1447),(1253,1447)]):
    label(x,y,letter,39,fontweight='black',fontfamily='DejaVu Sans')
def frame(x,y,r,b,xt,yt):
    A.add_patch(Rectangle((x,y),r-x,b-y,fill=False,lw=.65))
    for t,s in xt:
        line(t,b,t,b-12)
        label(t,b+23,s,23)
    for t,s in yt:
        line(x,t,x+12,t)
        label(x-14,t,s,23,'right')
    return panel(x,y,r-x,b-y)
def smooth(points,x):
    p=np.array(points).reshape(-1,2)
    return CubicSpline(*p.T,bc_type="natural")(x)

# 三种偏振下的光谱，以参考版面中的峰顶、谷底为样条控制点
spectra=[
[[89,621,95,612,112,635,125,636,151,594,173,592,201,586,231,553,255,517,288,579,314,509,336,374,354,479,382,506,414,543,441,448,465,554,489,626,516,643,544,620,562,619,581,610,600,617,632,620,677,619],
[89,605,98,578,121,610,142,609,156,570,185,565,215,550,240,512,263,459,295,536,319,439,333,354,356,451,384,471,410,504,442,417,466,559,490,627,515,641,542,615,560,617,585,603,606,608,635,604,677,603],
[89,626,102,631,113,609,136,615,183,618,232,607,283,592,331,628,388,625,430,598,456,580,482,595,513,607,531,598,553,630,574,638,608,640,677,638]],
[[875,632,891,614,905,623,931,529,954,519,990,493,1011,439,1035,409,1055,504,1078,489,1104,347,1125,475,1144,468,1168,545,1192,514,1209,487,1234,593,1260,631,1284,607,1318,625,1335,598,1349,606,1386,605,1422,608],
[875,574,890,578,901,567,916,582,937,506,961,479,991,443,1011,375,1040,287,1067,431,1086,404,1106,303,1126,406,1150,410,1169,470,1190,414,1209,388,1238,523,1264,578,1285,530,1308,599,1343,574,1367,579,1390,566,1422,564],
[875,631,892,630,901,620,935,624,1005,621,1056,602,1087,626,1130,634,1180,613,1221,592,1241,608,1265,617,1286,611,1306,630,1334,633,1353,635,1422,636]],
[[1602,617,1615,595,1630,603,1657,515,1680,511,1714,494,1742,444,1762,424,1787,510,1810,469,1832,394,1853,508,1872,503,1894,565,1936,535,1959,613,1978,626,1999,614,2017,577,2046,613,2063,586,2076,596,2115,601,2153,605],
[1602,577,1623,559,1641,577,1660,507,1689,487,1721,446,1745,376,1766,334,1795,450,1810,448,1831,369,1852,453,1876,454,1896,507,1937,452,1968,572,1987,580,2018,550,2042,606,2068,568,2087,584,2118,573,2153,571],
[1602,637,1617,637,1626,629,1685,633,1750,628,1786,621,1825,637,1884,632,1947,612,1961,620,1975,620,1995,626,2011,624,2039,639,2061,638,2153,639]]]
dash=(0,(4.7,3,0.6,3))
for j,(x,r,title,lx,ly) in enumerate([(89,677,'活性层',527,113),(875,1422,'活性层 / 界面层甲',1256,133),(1602,2153,'活性层 / 正己烷 / 界面层甲',1986,126)]):
    a=frame(x,29,r,675,[(x+(r-x)*i/240,f'{1350+i:,}') for i in range(0,201,50)],[(644-i*30.77,str(i)) for i in range(0,21,5)])
    label(x-73,351,'和频强度（任意单位）',26,rotation=90)
    label((x+r)/2,741,'波数（cm$^{-1}$）')
    label(r-20 if j==0 else r-41,[60,92,87][j],title,26,'right')
    for k,(ls,c,pol) in enumerate([('-','k','ssp'),(dash,blue,'ppp'),('-','gray','sps')]):
        line(lx,ly+37*k,lx+68,ly+37*k,c,4.8,ls)
        label(lx+82,ly+37*k,pol,26,'left',fontstyle='italic',fontfamily='DejaVu Sans')
    for k,p in enumerate(spectra[j]):
        t=np.linspace(x,r,360)
        fit=smooth(p,t)
        noise=(5+np.maximum(0,630-fit)*.086)*[.84,1,.54][k]
        sample=fit+rng.normal(size=len(t))*noise
        if k==1:
            for u,v in [[(342,285)],[(1034,159),(1033,194)],[(1762,233),(1761,242)]][j]:
                sample[np.argmin(abs(t-u))]=v
        a.scatter(t,sample,s=[27,28,20][k],c=['gray',cyan,'silver'][k],lw=0,alpha=.99 if j else .78)
        a.plot(t,fit,color=['k',blue,'gray'][k],lw=2.4,ls=dash if k==1 else '-',zorder=3)

# 光路与截面放大
navy='#192e50'
poly([(140,255),(378,255),(460,174),(460,182),(378,263),(140,263)],steel,navy,2.5)
for i in range(140,460):
    y1=max(174,394-i)
    y2=min(255,634-i)
    A.plot([i,i],[y1,y2],zorder=1.1,color=np.array(to_rgb(light))*(i-140)/320+np.array([.91,.93,.98])*(460-i)/320,lw=.9)
poly([(140,255),(222,174),(460,174),(378,255)],'none',navy,2.5)
A.plot([140,222,460,378,140],[255,174,174,255,255],color=navy,lw=1.25)
line(378,255,378,262,navy,2)
for x,y,u,v,c in [(305,216,480,216,'k'),(305,216,305,75,'k'),(108,159,285,212,orange),(314,207,437,77,edge)]:
    A.arrow(x,y,u-x,v-y,zorder=1.8,width=4,head_length=17,head_width=14,fc=c,ec='none',length_includes_head=True,shape='full',overhang=.23)
for x,y,u,v,c,n,amp in [(118,149,262,218,orange,7,13),(161,79,256,181,'#ffa7b7',3,16),(316,190,437,96,steel,7.5,13)]:
    t=np.linspace(0,1,320)
    ang=np.arctan2(v-y,u-x)
    h=amp*np.sin(t*2*np.pi*n)
    A.plot(x+(u-x)*t-h*np.sin(ang),y+(v-y)*t+h*np.cos(ang),color=c,lw=2.2)
line(165,75,305,216,'#ffa7b7',4,dash)
label(139,129,r'$\omega_{\mathrm{VIS}}$',30)
label(236,91,r'$\omega_{IR}$',30)
label(378,67,r'$\omega_{SFG}$',30)
label(497,215,'x',25,fontstyle='italic')
label(309,57,'y',25,fontstyle='italic')
line(400,235,553,244,edge,2.4,'--')
line(394,250,478,358,edge,2.4,'--')
for x,y,r in [(395,242,10),(551,324,80)]:
    A.add_patch(Circle((x,y),r,fc='none',ec='#2b5399',lw=1.2,zorder=3))
for y in (299,348):
    line(475,y,627,y,edge,2.5)
for y,s in [(282,'界面层'),(326,'活性层'),(381,'导电层')]:
    label(551,y,s,24)

# 局部谱线对比
names=['界面层甲','界面层乙','界面层丙']
curves=[
[[91,1047,116,1018,145,1037,167,1015,186,1048,202,1052,217,1077,246,1086,311,1078,348,1053,382,1074,426,1086,460,1086],
[91,1201,117,1174,154,1209,175,1199,197,1231,228,1242,313,1250,355,1247,407,1258,460,1257]],
[[606,1044,624,1008,657,1051,691,1039,728,1114,762,1145,822,1131,861,1085,901,1132,943,1146,976,1146],
[606,1225,638,1222,673,1232,682,1228,693,1240,720,1257,800,1273,857,1255,906,1272,976,1275]],
[[1125,1031,1151,1013,1196,1060,1249,1150,1305,1178,1340,1134,1375,1080,1421,1153,1464,1185,1495,1187],
[1125,1201,1150,1196,1200,1216,1265,1254,1331,1256,1378,1225,1426,1251,1495,1265]]]
for j,x in enumerate([91,606,1125]):
    a=frame(x,859,x+369,1301,[(x+(v-1410)*2.05,str(f'{v:,}')) for v in [1450,1500,1550]],[(1287-142.7*i,str(i)) for i in range(4)])
    label(x+185,834,names[j])
    label(x+64,879,'ssp',26,fontstyle='italic',fontfamily='DejaVu Sans')
    label(x-62,1080,'强度（任意单位）',rotation=90)
    label(x+185,1370,'波数（cm$^{-1}$）')
    for k,p in enumerate(curves[j]):
        label(x+354,960+246*k,['方法三','方法一'][k],26,'right')
        t=np.linspace(x,x+369,340)
        fit=smooth(p,t)
        amp=np.exp(-(t-x)/127)
        noisy=fit+rng.normal(size=t.size)*(1.3+24*amp)
        for u in rng.uniform(x,x+340,24):
            noisy-=rng.exponential(12)*np.exp(-((t-u)/rng.uniform(.6,3))**2)
        for u,h in [[[(103,78),(388,-28)],[(103,46),(180,66),(280,91)]], [[(618,55),(862,48),(903,43)],[(618,68),(694,68)]], [[(1138,158),(1214,113),(1382,101)],[(1315,49),(1424,30)]]][j][k]:
            noisy-=h*np.exp(-((t-u)/1.25)**2)
        a.plot(t,noisy,c=['gray','silver'][k],lw=1.6)
        a.plot(t,fit,c=[blue,'k'][k],lw=2.4)
# 探针和器件层
box(1680,817,436,16,wire)
poly([(1680,833),(1731,833),(1705,899)],wire)
line(2114,830,2114,1321,wire,3.5)
A.add_patch(Circle((2114,1067),48,fc=wire,ec='white',lw=2,zorder=2.5))
label(2114,1066,'V')
line(2016,1225,2114,1225,edge,2.7)
for i,w in enumerate([43,27,18]):
    line(2114-w,1324+15*i,2114+w,1324+15*i,edge,2.3)
line(1646,917,1748,917,edge,4.5,(0,(1,2.5)))
for x,d in [(1633,1),(1763,-1)]:
    poly([(x,917),(x+d*18,910),(x+d*14,917),(x+d*18,924)],edge)
for x,y,w,c,s in [(1773,889,241,sky,'银电极'),(1688,967,328,pink,'界面层'),(1651,1047,366,steel,'活性层'),(1651,1127,366,light,'空穴传输层'),(1651,1206,366,sky,'透明导电层'),(1651,1284,366,light,'玻璃基底')]:
    box(x,y,w,68,c)
    label(x+w/2,y+33,s)
# 电势剖面
for x,s,c in [(210,'方法一',cyan),(498,'方法三',blue),(803,'活性层','k')]:
    line(x,1459,x+67,1459,c,4.8)
    label(x+83,1459,s,26,'left')
baseline=rng.normal(0,8,128)+1886
for j,(x,y,z,dy) in enumerate([(112,1488,1642,140),(507,1489,1651,135),(907,1491,1653,134)]):
    a=frame(x,y,x+278,1922,[(x+23+115*i,s) for i,s in enumerate(['0','0.5','1.0'])],[(z-i*dy,str(i*100)) for i in [-2,-1,0,1]])
    label(x+139,1521,names[j])
    t=np.linspace(x+23,x+253,128)
    for c,m,sd in [(cyan,[1680,1631,1714][j],[7,12,5][j]),(blue,[1622,1574,1659][j],[7,9,6][j]),('k',0,0)]:
        a.plot(t,baseline if c=='k' else rng.normal(m,sd,t.size)+3*np.sin((t-x)/23),c=c,lw=2.4)
label(14,1704,'电势（mV）',rotation=90)
label(646,1987,'位置（μm）')
# 能级差
label(1359,1495,'真空能级')
line(1254,1535,1465,1535,edge,2.4)
box(1312,1636,95,280,steel)
label(1359,1776,'活性层',rotation=-90)
for x,y,h,s,v,w in [(1583,1553,50,names[2],131,175),(1807,1584,51,names[0],131,193),(2032,1615,68,names[1],192,233)]:
    line(x-106,y,x+106,y,edge,2.4)
    label(x,y-22,f'{v} mV')
    poly([(x-54,y+4),(x+54,y+4),(x+89,y+4+h),(x-89,y+4+h)],pale)
    label(x,y+2+h/2,f'{w} mV')
    b=1695 if x==1583 else 1704
    poly([(x-48,b),(x+48,b+53),(x+48,1974 if x==1583 else 1966),(x-48,1915)],rose)
    label(x,1829,s,rotation=-90)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

