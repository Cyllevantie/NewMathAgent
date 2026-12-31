# -*- coding: utf-8 -*-
"""七面板信号对比。曲线和散点为据图估读的示例数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Polygon, Rectangle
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

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p=list(get_palette("auto"))
        return [p[i%len(p)] for i in (0,1,1,0,1,2)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.getenv("NMA_FIG_CMAP"))([.15,.8,.75,.2,.9,.4])
    return ["#ff9300","#009aff","#002fff","#ff9f39","#0083ff","#f50013"]

O,B,D,P,Q,R=colors()
K="#605d5e"
rng=np.random.default_rng(8669)
W,H=2919,3173
fig=plt.figure(figsize=(W/240,H/240))
a=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.set_axis_off()
def label(x,y,t,s=53,c='black',ha='center',rot=0,bold=False):
    a.text(x,y,str(t),fontsize=s*.3,color=c,ha=ha,va='center',rotation=rot,
           weight='bold' if bold else 'normal',zorder=10)
def line(x,y,c='black',w=3.6,z=3):
    a.plot(x,y,color=c,lw=w*.3,solid_capstyle='butt',zorder=z)
def dots(x,y,c,d=14,alpha=1):
    a.scatter(x,y,s=(d*.3)**2,color=c,edgecolors='none',alpha=alpha,zorder=5)
def oval(x,y,w,h,c,e='none',lw=4):
    a.add_patch(Ellipse((x,y),w,h,fc=c,ec=e,lw=lw*.3))
def star(x,y,c,r=14):
    t=np.arange(10)*np.pi/5-.2
    v=np.tile([r,r*.49],5)
    a.add_patch(Polygon(np.c_[x+v*np.cos(t),y+v*np.sin(t)],fc=c,
                        ec='black' if c=='none' else 'none',lw=.9))
def key(x,y,c,k=1):
    a.add_patch(Polygon(np.array([[0,0],[-4,30],[24,19]])*k+[x,y],fc=K))
    star(x+25*k,y+3*k,c,15*k)
def system(x,y,mode):
    oval(x,y,220,220,'#f4f2f3','#dedede')
    oval(x,y+26,179,156,'#dfddde','#a7a7a7')
    loc=[(-13,-15),(40,3),(-30,36),(40,58)] if mode==0 else [(-55,23),(-16,-17),(39,-12),(-7,27),(45,48)]
    if mode in (2,4):
        loc=[(-53,17),(-14,-15),(46,1),(-11,36),(46,55),(-19,81)]
    for i,(u,v) in enumerate(loc):
        oval(x+u,y+v,34,30,K)
        oval(x+u-8,y+v-20,14,13,K)
        if mode:
            red=mode==1 or (mode==2 and i in (0,2,4)) or (mode==4 and i in (1,3,5))
            star(x+u-8,y+v-13,R if red else 'white')
for j,off in enumerate((0,1055)):
    for x,y,m in zip((244,521,800),(237,235,228),((0,1,2),(0,3,4))[j]):
        system(x+off,y,m)
    for i,x in enumerate((381,656)):
        x+=off
        a.annotate('',(x+30,244),(x-29,244),arrowprops=dict(arrowstyle='->',lw=.68,mutation_scale=5))
        label(x,72,('状态一','状态二','状态三','状态一')[2*j+i],49)
        label(x,130,('1','≤ 24','1','≤ 2')[2*j+i],47)
        label(x-24,310,'+',36)
        key(x,300,R if i==j else 'none')
    oval(226+off,421,45,40,K)
    oval(253+off,405,18,17,K)
    label(270+off,420,'信号源',49,K,'left')
    for i,c in enumerate((R,'none')):
        key(216+off,463+i*54,c,.7)
        label(255+off,475+i*54,('信号 01 的实心标记','信号 02 的空心标记')[i],46,R if i==0 else 'black','left')

def axes(x,xr,top,base,yt,xt,title,xtitle='',ys=51):
    line([x,x,xr],[top,base,base])
    for y,v in zip(np.linspace(base,top,len(yt)),yt):
        line([x-28,x],[y,y])
        label(x-35,y,v,54,ha='right')
    for u,t in xt:
        line([u,u],[base,base+28])
        label(u,base+60,t,51)
    label(title[0],(base+top)/2,title[1],ys,rot=90)
    if xtitle:
        label((x+xr)/2,base+143,xtitle,49)
def legend(x,y,gap,col,small=False):
    for i,c in enumerate((O,col)):
        h=y+gap*i
        line([x-39,x+39],[h,h],c,5)
        dots(x,h,c,15)
        label(x+60,h,('甲组样本','乙组样本')[i] if small else ('甲组 · 信号 01','乙组 · 信号 01')[i],51,ha='left')
axes(234,922,669,1497,['0.0','0.5','1.0'],[(234+i*688/24,i) for i in (0,8,16,24)],(55,'信号 01 归一化强度'),'状态切换后的时间（小时）')
for i in range(2,24,2):
    line([234+i*688/24]*2,[1497,1512])
legend(534,704,97,D)
for i,t in enumerate(['估计半衰期','甲组  2.31 ± 0.43 小时','乙组  3.21 ± 0.30 小时']):
    label(400,950+62*i,t,44,ha='left')
t=np.linspace(0,24,250)
x=234+t*688/24
for c,half,base,err,pts in [
    (D,3.21,.032,24,[[669],[],[1025],[1127,1141,1163,1192],[1234,1245,1260,1280,1286],[1269,1290,1299,1324],[1462,1472,1496]]),
    (O,2.31,.043,44,[[669],[907,950,971],[1135,1141,1167],[1254,1268,1271],[],[],[1454,1482]])]:
    y=1497-828*(base+(1-base)*2**(-t/half))
    e=(1-np.exp(-t/8))*err+3
    a.fill_between(x,y-e,np.minimum(1497,y+e),color=c,alpha=.48,lw=0)
    line(x,y,c)
    for u,v in zip([234,262,320,348,406,463,922],pts):
        dots([u]*len(v),v,c)
axes(1249,1979,670,1500,[0,100,200,300],[(1249,0),(1614,15),(1979,30)],(1063,'信号 01 归一化强度（相对单位）'),'信号 01 记录时间（分钟）',45)
legend(1315,723,117,B)
for c,x0,y0,end,lo,hi,v,w in [(B,1279,1500,1218,94,94,[1320,1395,1447],[1126,1146,1345]),(O,1249,1489,885,115,125,[1052,1131,1309],[770,907,1010])]:
    t=np.linspace(0,1,100)
    x=x0+(1979-x0)*t
    y=y0+(end-y0)*t
    f=np.sqrt(.22+.78*(2*t-1)**2)
    a.fill_between(x,y-lo*f,np.minimum(y+hi*f,1500),color=c,alpha=.23,lw=0)
    line(x,y,c,4.5)
    dots([1614]*3+[1979]*3,v+w,c,17)
dots(1249,1500,O,17)
label(1963,1465,'p<0.005',46,ha='right')

# 各峰由左右半宽、峰顶位置以及局部起伏描述
a.add_patch(Rectangle((2051,89),862,1411,fc='none',ec='black',lw=.5,zorder=4))
for i,(base,minute,orange,blue) in enumerate([
    (346,0,(2306,46,57,186),(2298,41,58,200)),
    (573,15,(2362,60,83,201),(2357,59,75,190)),
    (808,30,(2404,73,89,177),(2383,63,78,195)),
    (1039,60,(2491,85,75,201),(2473,76,73,190)),
    (1269,90,(2511,92,70,185),(2518,96,68,173)),
    (1499,120,(2541,91,66,183),(2556,93,67,185))]):
    label(2061,base-200, f'{minute} 分钟',49,ha='left')
    for c,(mu,l,r,h) in [(P,orange),(Q,blue)]:
        x=np.arange(2051,2915,4)
        z=(x-mu)/np.where(x<mu,l,r)
        noise=np.interp(x,x[::3],rng.normal(0,.042,len(x[::3])))
        shape=np.exp(-.5*z**2)*(1+noise+.03*np.sin(x*.14))
        y=base-h*np.where(shape>.004,shape,0)
        a.fill_between(x,y,base,color=c,alpha=.095,lw=0)
        line(x,y,c,6)
for i,c in enumerate((P,Q)):
    label(2909,124+65*i,('甲组 · 信号 01','乙组 · 信号 01')[i],48,c,'right')
for u in [2116,2129,2142,2155,2174,2187,2206,2226,2245,2264,2275,2284,2294,2303,2322,2341,2360,2380,2399,2412,2425,2438,2451,2547,2598,2630,2663,2682,2701,2713,2727,2740,2817,2856]:
    major=u in [2116,2264,2284,2303,2451,2740]
    line([u,u],[1500,1546 if major else 1520],'black',12 if major else 6)
for u,v in [(2296,'0'),(2493,'10³'),(2757,'10⁴')]:
    label(u,1579,v,51)
label(2480,1640,'信号 01 通道强度（相对单位）',48)

for j,(x,xr,top,base,xs,ticks) in enumerate([(168,1031,1890,2750,[276,599,923],range(6)),(1200,2046,1897,2757,[1306,1623,1940],range(0,7,2))]):
    axes(x,xr,top,base,ticks,list(zip(xs,[30,60,90])),(38 if not j else 1069,f'信号 0{j+2} 归一化强度（相对单位）'),f'信号 0{j+2} 记录时间（分钟）',46)
    legend(x+(110 if not j else 67),1940,110,B,True)
    label(xr-38,base-32,'p<0.0001',45,ha='right')
    for k,c in enumerate((B,O)):
        y0,y1,err,limits=[
            (2571,2416,21,[(2484,2640),(2165,2588),(2288,2500)]),
            (2572,2255,32,[(2438,2657),(2255,2580),(1973,2449)]),
            (2608,2422,11,[(2568,2663),(2399,2569),(2315,2499)]),
            (2629,2236,21,[(2538,2663),(2355,2538),(1943,2411)])][2*j+k]
        t=np.linspace(0,1,80)
        u=xs[0]+(xs[2]-xs[0])*t
        y=y0+(y1-y0)*t
        e=err*np.sqrt(.32+.68*(2*t-1)**2)
        a.fill_between(u,y-e,y+e,color=c,alpha=.25 if k else .5,lw=0)
        line(u,y,c,5.6)
        for m,(xx,(low,high)) in enumerate(zip(xs,limits)):
            yy=rng.normal(y0+(y1-y0)*m/2,(high-low)*.2,27 if j else 19)
            dots([xx]*(len(yy)+2),np.r_[np.clip(yy,low,high),low,high],c)

for j,(x,top,base,xs,means,errors) in enumerate([(2371,1909,2392,[2525,2758],[2214,2097],[15,35]),(2364,2699,3095,[2514,2764],[2832,2670],[31,22])]):
    axes(x,2913,top,base,[0,500,1000,1500] if j else range(0,101,20),list(zip(xs,['甲组','乙组'])),(2149,'信号 05 总量（单位）' if j else '信号 04 均值（单位）'),ys=47)
    if j:
        line([x,x],[2596,top])
    yb=2583 if j else 1909
    label(np.mean(xs),yb-35,'p < 0.0001',44)
    line([xs[0],xs[0],xs[1],xs[1]],[yb+28,yb,yb,yb+28],'#444444',3)
    for k,(xx,y,e,c) in enumerate(zip(xs,means,errors,(O,B))):
        a.add_patch(Rectangle((xx-75,y),150,base-y,fc=matplotlib.colors.to_rgba(c,.4 if j else .51),ec=c,lw=1.2))
        line([xx,xx],[y-e,y+e],c,4)
        for yy in (y-e,y+e):
            line([xx-36,xx+36],[yy,yy],c,4)
        if not j:
            pts=[[2209,2224,2209,2219,2204,2190,2244,2166,2204,2221,2238,2208,2210,2207,2212,2208,2223],
                 [2100,2072,2105,2126,2055,2110,2147,2049,2082,2101,2123,2008,2029,2092,2111,2140,2077,2096,2139,2083,2103,2122,2087,2109]][k]
            pos=np.repeat(np.arange(-5,6),[1,1,1,2,2,2,2,2,1,1,2])*13 if not k else np.repeat(np.arange(-3,5),[1,3,3,4,5,3,3,2])*19-10
            dots(xx+pos,pts,O if not k else D,19)
        else:
            pts=[2781,2786,2791,2803,2840,2844,2846,2851,2854,2855,2857,2860,2861,2865] if not k else [2620,2643,2646,2650,2661,2663,2673,2674,2675,2677,2682,2689,2693,2697,2709]
            dots(xx+rng.uniform(-23,23,len(pts)),pts,c,14,.69)
for letter,x,y in zip('ABCDEFG',[37,1063,2058,24,1062,2117,2120],[30,30,30,1791,1791,1791,2548]):
    label(x,y,letter,62,bold=True)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.01,facecolor='#FFFFFF')
plt.close(fig)

