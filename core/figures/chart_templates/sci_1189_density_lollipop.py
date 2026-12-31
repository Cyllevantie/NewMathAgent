# -*- coding: utf-8 -*-
"""从参考图估读的频率、相对强度与分组统计量，供替换数据使用。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle, Circle
from matplotlib.colors import LinearSegmentedColormap, to_rgb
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
colors = ['#656698','#88bfb4','#ae59a4','#4c94c5','#ed824f','#8bd4ee','#f6d7ad','#d62226']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal = list(get_palette("auto"))
    colors = [pal[i%len(pal)] for i in range(len(colors))]
    shades = [pal[1],pal[2],'#ffffff',pal[0]]
else:
    shades = ['#394fa3','#85bbde','#ffffff','#f06747','#ed2024']
cmap = LinearSegmentedColormap.from_list('strength',list(zip([0,.33,.667,.89,1] if len(shades)==5 else [0,.33,.667,1],shades)))
if os.getenv('NMA_FIG_CMAP'):
    cmap = plt.get_cmap(os.environ['NMA_FIG_CMAP'])

fig=plt.figure(figsize=(2165/144,1169/144),dpi=144)
ax=fig.add_axes([0,0,1,1],xlim=(0,2165),ylim=(1169,0))
ax.axis('off')
def label(x,y,s,size=24,angle=0,ha='center',bold=False):
    ax.text(x,y,s,fontsize=size/2,ha=ha,va='center',rotation=angle,
            fontweight='bold' if bold else 'normal')
def line(x,y,u,v,c='#e8e8e8',w=1.25):
    ax.plot([x,u],[y,v],color=c,lw=w/2,solid_capstyle='butt',zorder=0)
def box(x,y,w,h,fc='none',ec='#555555',lw=1):
    ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec,lw=lw/2))
def dot(x,y,r,fc='white'):
    ax.add_patch(Circle((x,y),r,fc=fc,ec='black',lw=.7))

for a,x,y in zip("abcde",[11,1404,11,763,1299],[15,15,484,484,484]):
    label(x,y+3,a,38,bold=True)

# a, b   等间距频数及相对变化
freq = [0,0,2.2,.25,0,6.4,.5,.5,7.4,.25,.75,10.8,0,0,8.85,0,0,7.9,0,.75,10.55,.5,1.75,11.8,1,.75,11.8,1,.5]
subset = {3:1.06,6:5.3,9:5.3,11:1.06,12:14.8,15:7.4,18:6.35,21:13.75,22:1.06,23:1.06,24:12.7,26:1.06,27:14.8}
for i,(left,series,title) in enumerate([(83,freq,'全部短区段的长度分布'),(774,[subset.get(k,0) for k in range(1,30)],'甲型结构')]):
    x0=left+26
    for k in range(0,31,5):
        x=x0+k*17.44
        line(x,56,x,345)
        if k%10==0: label(x,366,str(k))
    for y in np.arange(65+1.5*i,332,38.1): line(left,y,left+575,y)
    for k in range(0,16,5): label(left-12,332-k*17.8,str(k),23,ha='right')
    line(left,332,left+575,332,'#888888')
    for j,f in enumerate(series,1):
        if f: box(x0+(j-.5)*17.44,332-17.75*f,17.44,17.75*f,colors[i],'#888888',1.3)
    box(left,55.5,575,290,ec='#777777')
    label(left+287,28,title,27)
    label(left-69,200,'事件占比 [%]',26,90)
    label(left+287,407,'区段长度 [单位]',26)
label(1850,28,'甲型结构与总体的比值（仅含长度为 3 的倍数的短区段）',24)
label(1405,200,'相对强度',26,90)
label(1437,200,r'[$\log_2$（甲型/总体）]',25,90)
for k in range(20): line(1539+32.05*k,55,1539+32.05*k,345)
for y in np.arange(104.5,326,43.55): line(1533,y,2164,y)
for y,s in zip([55,145,233,322],['0.5','0','−0.5','−1.0']): label(1521,y,s,23,ha='right')
line(1533,148,2164,148,'#777777',1.5)
for j,val in enumerate([-1.05,-.265,-.47,.45,-.25,-.30,.38,.11,.33,0]):
    x=1571.5+64.07*j
    if val: box(x-9.5,148,19,-176*val,colors[2],'#969696',1.35)
    label(x,366,str((j+1)*3))
box(1533.5,55.5,631,290)
label(1849,407,'区段长度 [单位]',26)

# c   共用纵轴的分面分布
label(388,499,'短区段在甲型结构中的位置',26)
label(388,528,'按预测的结构影响分组',23)
label(34,816,'事件占比 [%]',26,90)
label(384,1139,'在甲型结构中的相对位置',26)
for k in range(0,21,5):
    y=1019.5-17.5*k
    line(106,y,117,y,'#333333')
    label(95,y,str(k),23,ha='right')
for i,(a,title,values) in enumerate([(117.5,'结构改变',[9.62,13.48,23.08,15.39,5.77,3.85,17.31,5.77,1.93,3.85]),(393.5,'结构保持',[13.04,8.7,8.7,8.7,8.7,8.7,17.39,17.39,4.35,4.35])]):
    box(a,548.5,258.5,47,'#d7d7d7')
    label(a+129,573,title,23)
    for y in np.arange(1019.5,597,-43.75): line(a,y,a+258,y)
    for j,h in enumerate(values):
        x=a+15+25.375*j
        line(x,596,x,1039)
        line(x,1039,x,1050,'#333333')
        box(x-11.6,1019.5-h*17.5,23.2,h*17.5,colors[3+i],'none')
    box(a,595.5,258.5,444)
    for x,v,t in [(a+15,'0','端部'),(a+243,'0.5','中部')]:
        label(x,1069,v,23)
        label(x,1100,t,21)

# d   用样条曲线及带状曲面模拟两组结构示意
def ribbon(points,idx,turns=0,width=2,amp=0,mark=None):
    pts=np.array(points)
    dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    t=np.linspace(0,1,max(24,int(dist[-1]*1.4)))
    p=CubicSpline(dist/dist[-1],pts)(t)
    tangent=np.gradient(p,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    n=tangent[:,::-1]*[-1,1]
    phase=2*np.pi*turns*t
    mid=p+amp*np.sin(phase[:,None])*n
    offset=(.5*width)*(.86+.14*np.cos(phase[:,None]))*n-width*.37*np.sin(phase[:,None])*tangent
    lo,hi=mid-offset,mid+offset
    faces=np.stack([lo[:-1],lo[1:],hi[1:],hi[:-1]],axis=1)
    base=np.tile(to_rgb(colors[idx]),(len(t),1))
    if mark:
        base[(t>mark[0])&(t<mark[1])]=to_rgb(colors[7])
    light=np.cos(phase[:,None]+.65) if turns else np.sin(t[:,None]*22)
    rgb=base*(.76+.24*light)+np.maximum(light,0)**3*(1-base)*.58
    ax.add_collection(PolyCollection(faces,facecolors=rgb[:-1],edgecolors=rgb[:-1],lw=.22))
label(972,494,'引发回环的短区段',27)
label(955,766,'系统一',22)
label(981,856,'保持甲型结构的短区段',27)
label(955,1055,'系统二',22)
for idx,shift in [(5,0),(6,3)]:
    ribbon([(848,704),(828,686),(806,679),(814,650),(817,622),(824,601),(820,580),(844,584),(861,580),(880,554),(896,584),(928,565),(945,564)],idx,width=3)
    ribbon([(851+shift,704),(865+shift,674),(879,646),(919,640)],idx,4,width=14,amp=10)
    ribbon([(822,624),(845,607),(863,587)],idx,2,width=11,amp=9)
    ribbon([(822,608+shift),(875,617+shift),(933,622+shift),(985,633+shift),(1021,627+shift)],idx,7.5,width=13,amp=10,mark=(.83,.92) if idx==6 else None)
ribbon([(937,718),(951,708),(965,704),(979,694),(1003,685),(1024,649),(1023,627),(1038,605),(1029,581)],6,width=3,mark=(.76,.91))
ribbon([(945,554),(969,570),(1005,573),(1030,581)],6,3.25,13,10)
ribbon([(851,604),(879,562),(902,550),(905,591),(899,622),(917,636)],5,width=3)
ribbon([(1005,645),(1025,623),(1051,636),(1083,644),(1083,669),(1094,699),(1082,727),(1069,716),(1048,718),(1021,725),(1023,750),(1034,774),(1045,783),(1051,797),(1065,810),(1078,825)],5,width=3)
ribbon([(979,615),(1014,622),(1049,635),(1074,648)],5,4.6,13,9)
ribbon([(1085,668),(1085,701),(1093,713)],5,1.8,12,8)
ribbon([(1030,714),(1057,707),(1063,723)],5,1.3,12,8)
ribbon([(751,1009),(770,998),(780,982),(793,961)],6,width=2)
ribbon([(751,1016),(800,1009),(879,988),(968,952),(1040,928),(1142,906),(1195,902)],6,23,9,6)
ribbon([(791,956),(844,962),(894,978),(975,1004),(1078,1031),(1194,1057)],6,20.8,11,7,(.72,.785))
box(1085,523.5,132,103,'white','black',1.25)
label(1092,535,'结构类型',19,ha='left')
for j,s in enumerate(['无区段','含区段','短区段']):
    y=[559,583,611][j]
    box(1089,y-9.5,18.5,18.5,colors[5+j],'black',1.25)
    label(1120,y,s,19,ha='left')
line(1085,598,1217,598,'black',1.6)

# e   气泡直径及强度均由参考图近似估算
label(1785,483,'指标组的相对强度',27)
label(1785,511,'短区段相对于较长区段的变化',23)
label(1298,757,'指标分组',26,90)
label(1740,1153,'区段所覆盖的结构特征',26)
diameters=[[38,37,31,29,31,22],[36,37,40,32,40,40],[35,40,47,45,40,69],[10,25,26,26,38,30],[22,16,9,32,45,30]]
strength=[[.133,.153,.040,-.10,.008,-.065],[-.4,-.33,-.31,.031,-.174,-.146],[.134,.2,.14,.047,-.157,.065],[-.097,.105,-.198,-.112,.08,-.108],[-.159,-.013,-.056,-.117,.075,-.092]]
for a,title in [(1570,'区段内部'),(1811.8,'相邻区段')]:
    label(a+70,548,title,23)
    for j,t in enumerate(['甲型','无序区','次级结构']):
        x=a+70.1*j
        line(x,574,x,940,w=2)
        line(x,940,x,950,'black')
        ax.text(x+10,963,t,fontsize=10,rotation=45,ha='right',va='top')
for i,name in enumerate(['促进结构形成','引起结构改变','带电型','环状型','链状型']):
    y=616.9+70.25*i
    label(1507,y,name,23,ha='right')
    line(1518,y,1528,y,'black')
    for a in [1570,1811.8]: line(a-42,y,a+182,y,w=2)
    for j,x in enumerate([1570,1640,1710.3,1811.8,1882,1952]):
        dot(x,y,diameters[i][j]/2,cmap((strength[i][j]+.4)/.6))
label(2071,530,r'$\log_{10}$',25)
label(2071,555,'（P 值）',22)
for y,d,k in zip([597.5,658,711.5,758,799.5],[49,45,40,33,26],range(5,0,-1)):
    dot(2071,y,d/2)
    label(2116,y,str(k),22)
label(2059,873,'增强程度/\n减弱程度',23)
label(2011,1011,r'$\log_2$（短/长）',23,90)
for j in range(205):
    box(2039,908+j,42,1.15,cmap(1-j/204),'none')
for y,s in [(934,'0.2'),(992,'0'),(1051,'−0.2'),(1109,'−0.4')]:
    box(2072,y,9,1.5,'white','none')
    label(2092,y,s,19,ha='left')

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

