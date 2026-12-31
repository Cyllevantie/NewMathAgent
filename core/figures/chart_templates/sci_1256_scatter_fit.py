# -*- coding: utf-8 -*-
"""电极材料及多层介质界面示意。散点和区间均据参考图估读。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patches as p
from matplotlib.colors import to_rgb
from matplotlib.path import Path as Curve
import numpy as np
from scipy.interpolate import CubicSpline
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
def mix(c,t):
    return tuple(1-(1-np.asarray(to_rgb(c)))*t)
colors=['#008355','#0c64a5','#ef595d','#ffd700','#c1debd','#e9a2cb','#a6d199','#ea6188','#ed9784','#e8ab99','#c99f65','#ed6453','#b6b747','#9da0ca','#009fe7','#00993c','#ec5119']
cm=os.getenv('NMA_FIG_CMAP')
theme=bool(os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS') or cm)
if theme:
    pal=list(get_palette('auto'))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
    if cm:
        cm=plt.get_cmap(cm)
        colors[8:11]=[cm(t) for t in (.65,.47,.32)]
green,blue,red,gold,base,pink,pos,neg,upper,lower,rim,a,b,violet,cyan,leaf,orange=colors
ink='#181818'
fig=plt.figure(figsize=(3333/240,2587/240),dpi=240)
ax=fig.add_axes([0,0,1,1],xlim=(0,3333),ylim=(2587,0))
ax.axis('off')
def txt(x,y,s,size=45,c=ink,bold=False,align='center',rot=0):
    ax.text(x,y,s,fontsize=size*.3,color=c,ha=align,va='center',rotation=rot,weight='bold' if bold else 'normal',zorder=10)
def line(x,y,c=ink,w=3.3,ls='-'):
    ax.plot(x,y,color=c,lw=w*.3,ls=ls,solid_capstyle='butt',solid_joinstyle='miter',zorder=2)
def rect(x,y,w,h,c):
    ax.add_patch(p.Rectangle((x,y),w,h,color=c,lw=0,zorder=2))
def oval(x,y,w,h,ang,c,alpha=1):
    ax.add_patch(p.Ellipse((x,y),w,h,angle=ang,fc=c,alpha=alpha,lw=0,zorder=2))
def arrow(x,y,u,v,c=ink,w=2,arc=0,ls='-'):
    ax.add_patch(p.FancyArrowPatch((x,y),(u,v),arrowstyle='Fancy,head_length=0.7,head_width=0.9,tail_width=0.1',mutation_scale=5,color=c,lw=.3*w,connectionstyle=f'arc3,rad={arc}',shrinkA=0,shrinkB=0,ls=ls,zorder=3))
def curve(coords,c,w):
    path=Curve(coords,[1]+[4]*(len(coords)-1))
    ax.add_patch(p.PathPatch(path,fill=False,edgecolor=c,lw=w*.3,zorder=2))
def band(x,y,z,c):
    ax.fill_between(x,y,z,fc=c,lw=0,zorder=2)
for ch,x,y in zip('ABCDEFGH',[24,1264,2242,24,853,23,1059,2195],[29,29,29,755,755,1615,1615,1615]):
    txt(x,y,ch,61,ink,True)
# A 材料结构与电导率范围
gray='#bbb8b9'
for i in range(3):
    y=np.linspace(126,294,160)
    line(112+69*i+10*np.sin((y-130)*np.pi/38),y,gray)
for j in range(2):
    x=np.linspace(89,266,160)
    line(x,190+j*43-10*np.sin((x-98)*np.pi/40),gray)
    for k in range(3):
        oval(103+70*k+17*j,185+39*j+5*k,10,10,0,'#555555')
x=np.linspace(481,751,220)
y=210-16*np.sin((x-497)*np.pi/61)
line(x,y,gray)
for i in [0,104,196]:
    line(x[i:i+21],y[i:i+21],'#555555',5)
for x,y in [(935,195),(969,212),(952,181)]:
    for pts,c in [([(0,0),(80,-44),(104,-31),(24,14)],'#c6bfb5'), ([(0,0),(24,14),(26,39),(-4,21)],'#aca297'), ([(24,14),(104,-31),(107,-8),(26,39)],'#766c68')]:
        ax.add_patch(p.Polygon(np.array(pts)+[x,y],ec='#6e6462',fc=c,lw=.45))
    ax.add_patch(p.Polygon(np.array([(47,2),(72,-12),(56,21),(37,32)])+[x,y],fc='w',alpha=.14))
for x,s,r in [(188,'导电水凝胶',r'$10^{-1}$ – $10^3$'),(588,'有机聚合物',r'$10^1$ – $10^5$'),(978,'金属',r'$10^{10}$')]:
    txt(x,357,s,46)
    txt(x,550,r,54)
for t in np.linspace(0,1,480):
    rect(100+952*t,490-80*t,2.3,80*t,mix(blue,.67*t))
txt(590,617,'电导率（S/m）',51)
# B、C 平面与体积界面
def charge(x,y,sign=1,dot=True):
    if dot: oval(x,y,36,36,0,pos if sign>0 else neg)
    line([x-10,x+10],[y,y],ink,3)
    if sign>0: line([x,x],[y-10,y+10],ink,3)
for x,y,s in [(1844,27,'二维平面界面'),(2913,29,'三维体积界面'),(408,833,'多层介质等效电路模型'),(1060,856,'各层直流电阻率')]:
    txt(x,y,s,45,ink,True)
for x,y in [(1611,112),(2615,114)]:
    rect(x,y,80,680,base)
    rect(x+80,y,164 if x<2000 else 224,680,gold if x<2000 else '#f2f8fb')
    k=x+(244 if x<2000 else 304)
    rect(k,y,116,680,'#dadada')
    for i in range(170):
        rect(k+116+i,y,1.2,680,mix('#dadada',1-i/170))
    txt(k+130,91,'水系介质',32)
for x,y,s,c in [(1282,97,'基底',base),(1281,186,'金',gold),(2305,79,'基底',base),(2305,169,'金',gold),(2305,273,'导电复合物',pink)]:
    rect(x,y,54,54,c)
    txt(x+81,y+27,s,39,align='left')
ax.add_patch(p.Polygon([(2305,273),(2359,273),(2305,327)],fc=blue,zorder=2))
for x,y,s,sg in [(1307,324,'阴离子',-1),(1307,427,'阳离子',1),(2332,415,'阴离子',-1),(2332,463,'空穴',0),(2332,523,'阳离子',1)]:
    charge(x,y,sg or 1,sg!=0)
    txt(x+46,y,s,38,align='left')
for y,s,c in [(596,'空穴提取','red'),(695,'离子渗透',ink)]:
    arrow(2295,y,2356,y,c,3)
    txt(2370,y,s,39,align='left')
for y in (130,247,370,490,611,748):
    charge(1833,y,-1)
    charge(1872,y)
for x,y in [(2013,313),(1942,363),(1941,483),(2010,530)]:
    charge(x,y)
for pts in [[(2773,121),(2860,170),(2710,230),(2795,314),(2859,435),(2723,430),(2789,555),(2837,667),(2718,655),(2785,780)],[(2868,125),(2958,170),(2820,226),(2881,327),(2944,430),(2824,444),(2881,551),(2947,679),(2811,646),(2882,783)],[(2737,144),(2780,174),(2735,262),(2817,311),(2904,359),(2860,417),(2896,478)],[(2716,473),(2761,496),(2733,572),(2811,613),(2891,654),(2864,695),(2906,746)]]:
    curve(pts,pink,13)
for x,y,u,v in [(2741,156,2759,241),(2798,280,2868,334),(2872,284,2911,364),(2793,394,2755,473),(2859,533,2892,615),(2806,592,2875,646),(2793,611,2755,690)]:
    line([x,u],[y,v],blue,14)
    charge((x+u)/2,(y+v)/2,1,False)
for x,y in [(2892,163),(2768,296),(2866,387),(2777,588)]: charge(x,y,-1)
for x,y in [(2924,130),(2821,241),(2926,244),(3071,275),(2979,347),(2924,388),(2984,486),(2822,494),(2927,496),(3063,527),(2926,626),(2821,752),(2926,755)]: charge(x,y)
for y in (241,499,755): arrow(2907,y,2846,y)
line([2695,2768,2768,2695,2695],[307,307,460,460,307],ink,2.6,(0,(1.3,1.3)))
charge(2731,371,1,False)
arrow(2767,447,2736,387,'red',3,-.45)
line([2857,2834],[410,474],ink,2.5,(0,(1.3,1.3)))
arrow(2853,421,2857,410)
arrow(2838,463,2834,474)
# D 两个并联支路和串联电阻
wire='#11211b'
def resistor(x,y):
    line([x]+[x+18*(-1)**i for i in range(8)]+[x+6],[y]+list(y+8+12.6*np.arange(8))+[y+105],wire)
for x,y,s in [(197,1036,'阻容模型'),(581,1033,'常相位元件模型')]:
    l,r=x-89,x+90
    line([x,x],[y-107,y],wire)
    line([l,l,r,r],[y+52,y,y,y+46],wire)
    resistor(r,y+46)
    line([r+6,r+6,l,l],[y+151,y+196,y+196,y+140],wire)
    line([x,x],[y+196,y+244],wire)
    resistor(x,y+244)
    line([x+6,x+6],[y+349,y+395],wire)
    if x==197:
        for v in (1123,1150): line([l-28,l+28],[v,v],wire)
        line([l,l],[y+52,1123],wire)
        line([l,l],[1150,y+140],wire)
    else:
        line([l,l-18,l-18,l+18,l+18,l],[y+52,y+52,y+140,y+140,y+52,y+52],wire)
    txt(l+37,y+103,r'$\mathrm{C}_{\mathrm{SC}}$' if x==197 else r'$\mathrm{Z}_{\mathrm{CPE}}$',51,align='left')
    txt(r+31,y+104,r'$\mathrm{R}_{\mathrm{SC}}$',51,align='left')
    txt(x+34,y+305,r'$\mathrm{R}_{\mathrm{S}}$',51,align='left')
    txt(x+12,1467,s,44)
# E 分层结构及三种接触边界
for y,s,c in [(967,'表面阻隔层',ink),(1040,'约 $10^{3}$ – $10^{6}$ Ω·m',ink),(1119,'次表层',cyan),(1196,'< 10 Ω·m',cyan),(1275,'中间层',leaf),(1352,'< 10 Ω·m',leaf),(1461,'底部缓冲层',orange)]:
    txt(1054,y,s,44,c)
line([1237,1373,1475],[978,1067,1067])
for y,lo,hi,c in [(1116,1073,1174,cyan),(1282,1175,1422,leaf),(1461,1422,1479,orange)]:
    line([1237,1475],[y,y],c)
    line([1475,1475],[lo,hi],c)
for j,(left,name) in enumerate([(1476,'无机材料'),(2121,'聚合物'),(2791,'湿式')]):
    txt(left+268,909,name,50,ink,True)
    u=np.linspace(0,535,536)
    x=left+u
    top=1070-7*np.cos(u/20)-3*np.sin(u/14)+7*np.sin(u/92)
    mid=1189-10*np.cos((u-25)/16)+5*np.sin(u/42)
    bot=1433-5*np.cos(u/29)+4*np.sin(u/6)+2*np.sin(u/3.7)
    band(x,top,mid,upper)
    band(x,mid-1,bot+1,lower)
    band(x,bot,1479,'#ffdc99')
    band(x,bot,1467+4*np.sin(u/11)+2*np.sin(u/4),'#f9e5bd')
    band(x,bot-2,bot+7,'#eac296')
    if j==0:
        txt(left+268,987,'非贴合金属薄膜',49)
        line(x,1045+12*np.sin(u/92)+6*np.sin(u/36),gold,26)
    elif j==1:
        txt(left+268,987,'贴合聚合物薄膜',49)
        line(x,top-16,blue,34)
    else:
        band(x[44:-47],1000,top[44:-47],'#e2f4fb')
        line([x[44],x[44],x[-48],x[-48]],[1054,1000,1000,1057],'#555555',7)
        rect(left+159,949,220,62,'#dadada')
        txt(left+269,977,'金属',48)
        txt(left+269,1037,'凝胶',44)
    line(x,top,rim,13)
    def branch(c,pts,hollow=False):
        pts=np.array(pts)+[left,-min(j,1)*3]
        curve(pts,c,4)
        xx,yy=pts[-1]
        oval(xx,yy,12,12,0,c)
        if hollow: oval(xx,yy,9,9,0,'#ffe7d4')
    branch(a,[(15,1358),(201,1366),(8,1319),(101,1255)])
    branch(a,[(32,1401),(134,1398),(160,1307),(141,1244)],True)
    branch(a,[(8,1389),(126,1359),(296,1484),(182,1238)])
    branch(a,[(2,1411),(119,1420),(184,1362),(255,1406),(297,1434),(381,1319),(356,1201)],True)
    branch(a,[(62,1383),(145,1366),(252,1402),(379,1385),(435,1379),(470,1297),(449,1245)])
    branch(b,[(13,1370),(123,1368),(122,1326),(182,1337),(305,1358),(184,1283),(264,1217)])
    branch(b,[(72,1375),(143,1369),(232,1355),(299,1300)],True)
    branch(b,[(53,1407),(137,1397),(211,1400),(305,1375),(392,1351),(441,1400),(402,1259)])
    branch(b,[(63,1385),(138,1384),(243,1399),(311,1353),(407,1290),(427,1395),(505,1333),(524,1316),(529,1281),(501,1258)],True)
# F–H 横轴使用十进制对数尺度
def log_ticks(start,end,y,lo,hi,labels):
    for e in range(int(np.floor(lo)),hi+1):
        for k in range(1,10):
            z=e+np.log10(k)
            if z<lo or z>hi: continue
            x=start+(end-start)*(z-lo)/(hi-lo)
            line([x,x],[y,y+(16 if k==1 else 8)])
            if k==1 and e in labels:
                txt(x,y+39,'$10^{'+str(e)+'}$',44)
def frame(l,r,t,d):
    line([l,l,r,r,l],[d,t,t,d,d])
def region(x,y,w,h,ang,c):
    oval(x,y,w,h,ang,c,.35 if theme else (.39 if c==violet else .092 if c==green else .075))
region(357,1962,430,638,9,green)
region(499,2107,145,397,-23,violet)
region(895,2216,86,334,16,red)
frame(138,999,1645,2444)
log_ticks(138,999,2444,-2,10,range(-2,11,2))
for e in range(-1,4):
    for k in range(1,10):
        y=2444-196*(1+e+np.log10(k))
        if y<1645: continue
        line([138,138-(14 if k==1 else 7)],[y,y])
        if k==1: txt(121,y-3,f'{10**e:g}',38,align='right')
txt(25,2061,'界面韧性（J/m²）',44,rot=90)
txt(554,2544,'弹性模量（kPa）',45)
for c,pts in [(green,[(231,1739),(425,1657),(357,1959),(328,2268)]),(blue,[(425,1928),(425,1959),(520,2258),(567,2268)]),(red,[(927,2075),(854,2366)])]:
    for x,y in pts: rect(x-8,y-9,16,18,c)
txt(367,1870,'离子凝胶',44,green)
txt(622,2074,'柔性有机材料',42,blue,align='left')
arrow(616,2073,555,2073)
txt(798,2202,'无机材料',44,red,align='right')
arrow(804,2202,865,2202)
# G 阻抗区间
for y in [1637,2470]: line([1185,2136],[y,y])
log_ticks(1185,2136,2470,0,7,range(1,8))
txt(1666,2560,'阻抗（Ω）',44)
for x,y,w,c,s in [(1723,1664,111,mix(red,.19) if theme else '#f5dfe6','无机材料'),(1820,1942,144,violet,'有机材料'),(1445,2220,304,mix(green,.24) if theme else '#c5d9cf','离子凝胶')]:
    rect(x,y,w,222,c)
    txt(1150,y+111,s,43)
# H 电压刻度按平方根排列，标记形状区分基底
region(2537,2054,285,817,-13,red)
region(2745,2402,425,140,3,violet)
region(3013,2244,439,308,-10,green)
frame(2344,3287,1639,2474)
log_ticks(2344,3287,2474,np.log10(.5),3,range(4))
for k in range(25,401,25):
    y=2474-835*np.sqrt(k/400)
    line([2344,2344-(15 if k%50==0 else 8)],[y,y])
    if k%50==0: txt(2326,y,str(k),38,align='right')
txt(2225,2012,'外加电压（V）',44,rot=90)
txt(2887,2557,'电极面积（mm²）',45)
def marker(x,y,style,c,fill):
    ax.plot(x,y,marker=style,ms=5.1,mec=c,mew=1,mfc=c,mfcalt='white',fillstyle=fill,ls='',zorder=4)
for x,y in [(2430,1702),(2566,1842),(2566,1923),(2633,2012)]: marker(x,y,'s',red,'top')
for x,y in [(2454,1699),(2573,1825),(2576,1902),(2631,1998)]: arrow(2637,1674,x,y)
for x,y in [(2851,2171),(3149,2134),(2974,2305),(3087,2370)]: marker(x,y,'o',green,'top')
for x,y in [(2572,2367),(2919,2417),(2745,2460)]: marker(x,y,'>',blue,'full')
marker(2572,2256,'s',red,'full')
marker(2566,2326,'s',red,'none')
marker(2566,2326,'x',red,'full')
marker(2629,2441,'s',red,'none')
oval(2629,2441,4,4,0,red)
for x,y,s in [(2644,1675,'刚性基底'),(2434,2051,'无机材料'),(2703,2063,'柔性基底'),(2702,2126,'软质基底'),(2355,2435,'纳米材料')]:
    txt(x,y,s,43,red,align='left')
arrow(2696,2065,2580,2239)
arrow(2694,2130,2572,2312)
arrow(2536,2444,2616,2445)
txt(3021,2226,'离子凝胶',44,green)
txt(2745,2400,'柔性有机材料',42,blue)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)


