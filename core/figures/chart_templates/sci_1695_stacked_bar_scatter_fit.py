# -*- coding: utf-8 -*-
"""十二面板对比图。各组数值按可见点位估读，重合点无法确定重复数。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.ticker import NullLocator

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

def colors():
    base = ['blue','red','green','#b300df','#808080','#0000ba','#ff0000','#008000','#ff6000','#7b048d','#606060','#93621e']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        pal=list(get_palette('auto'))
        return [pal[i%len(pal)] for i in [0,1,2,3,4,0,1,2,3,4,5,6]]
    if os.getenv('NMA_FIG_CMAP'):
        return plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.05,.95,len(base)))
    return base

W,H=2917,3047
fig=plt.figure(figsize=(W/240,H/240),dpi=240)
canvas=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
canvas.axis('off')
c=colors()
def label(x,y,s,size=40,**kw):
    canvas.text(x,y,s,fontsize=size*.3,ha=kw.pop('ha','center'),va='center',**kw)
def line(x,y,xx,yy,w=2.8):
    canvas.plot([x,xx],[y,yy],color='k',lw=w*.3,solid_capstyle='butt')
def dot(x,y,color,d=21):
    canvas.scatter(x,y,s=(d*.3)**2,facecolor=color,edgecolor='k',linewidth=.45,zorder=2)
def categories(x,y,xs,labels,size=39,rot=45):
    for dx,t in zip(xs,labels):
        line(x+dx,y,x+dx,y+13)
        label(x+dx+4,y+40,t,size,ha='right',rotation=rot,rotation_mode='anchor')

names=['编号 01','编号 02','编号 03','编号 04']
def conditions(row):
    return ['基准组','方案 1','强化2' if row<2 else '联合2']

# 每列第一项为统计横线位置，其余为测点。纵向读数由下方各面板标尺转换。
series={
'A':[[546,541,546],[546],[546,535,546],[546,491,546],
     [546,482,523,546],[492,434,495,488,546],[396,336,372,407,396,438],[438,387,420,440,460],
     [375,321,370,384,408],[256,223,233,264,256,291],[185,181,185,199,212],[367,326,367,364,403,396]],
'B':[[546,471,481,546],[546],[546,481,519,546],[519,503,487,519,546],
     [543,482,491,546,543],[546,491,546],[546,454,546],[499,469,499,495,546],
     [205,183,187,207,205,250],[499,450,453,499,546],[546,453,504,546],[520,476,520,546]],
'D':[[1314],[1307,1259,1314,1304],[1314,1306,1314],[1314,1275,1300,1314],
     [1314,1298,1314],[1314,1304,1314],[1305,1279,1314,1305,1296],[1314,1274,1284,1314],
     [1198,1168,1182,1198,1211,1210],[1057,1053,1057,1083,1118],[1027,1002,1018,1027,1049,1046],[1242,1213,1237,1242,1314,1304]],
'E':[[1277,1253,1267,1277,1293,1314],[1297,1228,1265,1297,1314],[1288,1241,1273,1288,1314,1309],[1314,1262,1302,1314],
     [1314,1314,1303,1288],[1314],[1314,1295,1314],[1314],
     [1057,1029,1027,1057,1073,1105],[1312,1281,1291,1314,1312],[1314],[1314]],
'G':[[2085],[2085,1990,2040,2085],[2085],[2085,2062,2085],
     [2085,1990,2015,2085],[1951,1848,1943,1956,1951],[1873,1830,1851,1873,1890,1995],[1921,1886,1892,1921,1931,1969],
     [1872,1824,1874,1872,1859,1893],[1799,1773,1760,1799,1828,1845],[1814,1828,1808,1814,1791],[1919,1863,1918,1920,1939,1948]],
'H':[[2037,1996,2021,2044,2037,2086],[2086,2008,2077,2086],[2062,2023,2037,2062,2078],[2030,1998,2019,2030,2060,2086],
     [2009,1976,1995,2009,2086],[2044,2011,2036,2044,2086],[2013,1968,1980,2013,2086],[2006,2005,2006,2086],
     [1755,1746,1763,1758],[2047,2009,2036,2047,2062,2086],[2052,2021,2012,2052,2076,2086],[2021,1994,1989,2021,2077,2086]],
'J':[[2853],[2853,2853,2844],[2853],[2853,2853,2844],
     [2853,2853,2850],[2741,2657,2734,2745,2741,2811],[2668,2664,2685,2668,2728],[2762,2706,2728,2772,2762],
     [2619,2606,2625,2638,2619],[2553,2525,2541,2562,2553,2607],[2592,2583,2587,2597,2592,2627],[2709,2682,2702,2709,2722,2734]],
'K':[[2853],[2853,2798,2853],[2853],[2853,2798,2853],
     [2853,2795,2853],[2853,2830,2824,2853],[2853],[2853],
     [2529,2516,2523,2529,2540],[2844,2776,2811,2844,2853],[2853,2836,2853],[2853]]
}

def axes(x,b,low,high):
    ax=fig.add_axes([x/W,1-b/H,372/W,372/H],facecolor='none',xlim=(0,372))
    ax.set_xticks([])
    ax.spines[['top','right']].set_visible(False)
    for sp in ax.spines.values(): sp.set_linewidth(.88)
    ax.tick_params(axis='y',length=3.9,width=.86,pad=1,labelsize=12)
    ax.set_ylim(low,high)
    return ax

def signals(row,col,key,b):
    x=[358,1206][col]
    wide=col and row>=2
    decade=96.55 if wide else 107.5
    top=b-372+(39 if wide else 0)
    def val(v): return 10**(1+(top-np.array(v))/decade)
    ax=axes(x,b,val(b),val(b-372))
    ax.set_yscale('log')
    ax.set_yticks([.01,.1,1,10],['0.01','0.1','1','10'])
    ax.tick_params(which='minor',length=2.1,width=.8)
    label(x+184,b-502,f'系统{1+row%2}  通道{col+1}响应',46)
    label(x-131,b-194,f'高强度信号占比（通道{col+1}，%）',38,rotation=90)
    categories(x,b,[57,185,314],conditions(row))
    for j,vals in enumerate(series[key]):
        xx=21+128.3*(j//4)+24*(j%4)
        yy=val(vals[1:] or vals)
        ax.scatter(np.full(len(yy),xx),yy,s=40,color=c[j%4],edgecolor='k',lw=.44,clip_on=False,zorder=3)
        ax.plot([xx-13.5,xx+13.5],[val(vals[0])]*2,lw=2.65,color='k',solid_capstyle='butt',zorder=4,clip_on=False)
    for k,t in enumerate(names):
        y=b-360+47*k
        dot(x+414,y,c[k])
        label(x+448,y,t,41,ha='left')
    a=x+(151 if col else 173)
    y=b-(430 if row%2==0 else 406)
    line(a,y,a+129,y)
    for xx,h in [(a,159),(a+129,36)]:
        line(xx,y,xx,y+h,2.3)
        if not col: line(xx-24,y+h,xx+24,y+h)
    label(a+64,y-19,'**',46,weight='bold',family='Arial')

def stacks(row,b):
    x=2096 if row==0 else 2102
    b-=4 if row==0 else 0
    ax=axes(x,b,0,100)
    ax.set_yticks(range(0,101,20))
    label(2278,b-498,'强化方案 2' if not row else '联合方案 2',45)
    label(2278,b-442,'系统1 通道1响应类型',44)
    label(x-156,b-188,'高强度信号组成\n（占总响应的百分比）',38,rotation=90)
    boundaries=([[22,32.7,33.5,53.1,53.7,98.6,99.5],[24.6,60.2,60.5,63.9,65.2,99.5,99.5],[30.5,75.8,76.1,77,77.8,99.5,99.5]]
                if not row else [[17.3,43,45.3,49.2,49.7,98.7,99.6],[12.5,49.2,51.4,52.9,54.1,99.6,99.6],[8.3,50.7,51.7,52.7,53.5,99.6,99.6]])
    xx=[74,186,297]
    base=np.zeros(3)
    for k,end in enumerate(np.array(boundaries).T):
        ax.bar(xx,end-base,bottom=base,width=73,color=c[5+k],edgecolor='black',lw=.45)
        base=end
        y=b-356+(66 if row else 57)*k
        canvas.add_patch(Rectangle((2519,y-16),31,32,facecolor=c[5+k],edgecolor='black',lw=.45))
        label(2569,y,['信号1、2、3共现','信号1、2共现','信号1、3共现','信号2、3共现','仅信号1','仅信号2','仅信号3'][k],38,ha='left')
    categories(x,b,xx,names[:3],size=36,rot=55)

# 各组点的横向错位及纵向位置，按组保留散点堆积形状。
clouds=[
 [[(-25,300),(-15,314),(-5,269),(15,266),(25,311),(-25,267),(15,290),(5,286),(-15,288),(25,284)],
  [(-25,188),(-8,171),(8,189),(25,190),(-8,197),(8,185),(-8,133),(8,147),(8,116),(-8,100)],
  [(-25,175),(0,168),(-25,147),(25,138),(-25,119),(0,120),(25,100),(25,75),(0,78),(-25,69)]],
 [[(0,308),(-21,275),(0,280),(10,279),(22,284),(-3,225),(4,244),(13,254),(-2,255),(-13,252),(-25,267),(-18,276),(-6,268),(16,276),(25,267)],
  [(-25,147),(-13,159),(12,165),(25,158),(2,167),(-21,128),(13,126),(-12,115),(0,106),(8,104),(-8,143),(17,155),(-4,166),(21,115),(4,120),(-8,87)],
  [(-25,88),(-17,97),(0,91),(4,107),(9,84),(25,86),(0,134),(17,93),(-4,112)]]]
def loads(row,b):
    idx=row//2
    ax=axes(2050,b,1e4,1e8)
    ax.set_yscale('log')
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_yticks(10.**np.arange(4,9))
    label(2233,b-507,'系统负载量',46)
    label(1912,b-188,'系统1 负载量',40,rotation=90)
    xx=[74,186,297]
    categories(2050,b,xx,conditions(row))
    for j,points in enumerate(clouds[idx]):
        dx,h=np.array(points).T
        ax.scatter(xx[j]+dx,10**(4+h/93),s=52,facecolor=c[[4,1,0][j]],edgecolor='black',lw=.45,zorder=3)
        y=10**(4+[[286,179,119],[268,145,95]][idx][j]/93)
        ax.plot([xx[j]-37.5,xx[j]+37.5],[y,y],color='black',lw=3.15,solid_capstyle='butt',zorder=4)
        if j: label(xx[j]+2050,b-289,[['14倍','63倍'],['21倍','73倍']][idx][j-1],34)
    for left,height,s in [(2122,412,'****'),(2239,355,'***' if idx else '*')]:
        line(left,b-height,2347,b-height,3)
        label((left+2347)/2,b-height-19,s,46,weight='bold',family='Arial')

for row,b in enumerate([552,1320,2092,2859]):
    for col,x in enumerate([190,1048,1857]):
        key=chr(65+3*row+col)
        label(x,b-519,key,63,weight='bold',family='Arial',ha='left')
        if col<2: signals(row,col,key,b)
        elif row%2: loads(row,b)
        else: stacks(row,b)
for a,b,s in [(26,1512,'方案 1 + 方案 2 强化'),(1561,3047,'方案 1 + 方案 2 联合实施')]:
    line(86,a,86,b,4.6)
    label(26,(a+b)/2,s,43,weight='bold',rotation=90)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.01,facecolor="#FFFFFF")
plt.close(fig)

