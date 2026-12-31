# -*- coding: utf-8 -*-
"""多组响应曲线和分区统计。曲线、点位按图估读，表中统计量为图中标注。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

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

def _resolve_colors():
    colors = ["#ffad60","#2ca02c","#db383b","#e376bf","#9565b7","#69afd4","#1f77b4",
              "#d45b00","#0072b2","#efc542","#009e73","#a31523"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
    if os.environ.get("NMA_FIG_CMAP"):
        colors[-1] = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(.25)
    return colors

c = _resolve_colors()
rng = np.random.default_rng(8821)
W,H = 2880,3478
u = 3333 / W * 72 / 240
fig = plt.figure(figsize=(3333/240,4026/240))

def label(x,y,s,size=46,align='center',rot=0,bold=False,**kw):
    fig.text(x/W,1-y/H,s,fontsize=size*u,ha=align,va="center",rotation=rot,
             fontweight="bold" if bold else "normal",**kw)

def line(x,y,X,Y,color='black',width=1.5,marker=None,ms=0,style='-',alpha=1):
    fig.add_artist(Line2D([x/W,X/W],[1-y/H,1-Y/H],transform=fig.transFigure,
                          color=color,lw=width*u,solid_capstyle='butt',ls=style,
                          marker=marker,markersize=ms*u,markeredgewidth=0,alpha=alpha))

def axis(x,y,w,h,xlim,ylim,xt,yt,lw=3,fs=43,tick=8,pad=8):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    a.set(xticks=xt,yticks=yt,xlim=xlim,ylim=ylim)
    a.spines[['right','top']].set_visible(False)
    a.spines[['left','bottom']].set_linewidth(lw*u)
    a.tick_params(width=lw*u,length=tick*u,labelsize=fs*u,pad=pad*u)
    return a

for x,y,ch in [(6,26,'A'),(6,985,'B'),(6,2250,'C'),(1451,2250,'D'),(2151,2250,'E')]:
    label(x,y,ch,53,'left',bold=True,fontfamily="DejaVu Sans")

groups=["参考组甲","参考组乙","基准工况","变更工况 3-8","变更工况 3-17","变更工况 3-8 对照","变更工况 3-8 调节"]
for i,(x,y) in enumerate([(651,115),(651,173),(1004,147),(1332,115),(1332,173),(1873,115),(1873,173)]):
    line(x,y,x+62,y,c[i],12)
    label(x+78,y,groups[i],45,'left')

# 各方向、各组的峰值和两侧基线。分离宽肩、偏心峰与零点附近的突变。
peaks=np.array([
 [[1.46,1.24,1.39,1.77,1.58,1.64,2.13],[1.36,.81,1.23,1.92,1.78,1.85,2.08]],
 [[3.14,2.62,3.89,3.56,3.21,3.96,4.83],[3.50,2.82,4.50,4.53,3.94,5.31,5.27]],
 [[3.09,2.40,3.25,4.23,3.72,4.35,5.40],[3.00,2.29,3.17,4.29,3.80,4.22,4.50]],
 [[1.72,1.31,2.93,2.17,2.04,2.67,2.85],[1.80,1.39,2.49,2.61,2.38,2.84,3.00]]])
xx=np.arange(-2.8,3.11,.1)
for j,x in enumerate([188,908,1599,2289]):
    a=axis(x,266,552,484,(-3.1,3.41),(-6,6),range(-3,4),range(-6,7,2),3.4,44,11,9)
    a.set_xticklabels(['-3','-2','-1','原点','1','2','3'])
    a.set_yticklabels([str(abs(n)) for n in range(-6,7,2)])
    label(x-105,510,'通道'+ '甲乙丙丁'[j] +' 增益',44,rot=90)
    a.axhline(0,color='black',lw=3.4*u)
    for side in range(2):
        for k in range(7):
            base=[1.22,1.43,1.38,1.22][j]+.035*k-.03*(xx+2.8)
            if j==2 and k>=3: base+=.18
            if side: base+=.08
            peak=peaks[j,side,k]
            center=[.53,.38,.39,.52][j]-.09*side
            spread=[.48,.34,.31,.42][j]
            if j==0:
                base+=.25*np.exp(-((xx+.23)/.96)**2)
            g=.45*np.exp(-((xx-.19)/1.17)**2)+.55*np.exp(-.5*((xx-center)/spread)**2)
            g+=(.04 if j in (1,2) and k>=5 else .15)*np.exp(-(xx/.15)**2)
            if side and j in (1,2): g*=np.where(xx<=.001,.68,1.)
            if not side and j==1 and k<=4: g+=.28*np.exp(-(xx/.2)**2)
            if j==0 and k<=2: g=np.exp(-((xx-.10)/.45)**2)
            noise=rng.normal(size=len(xx))*([.045,.06,.065,.085][j])*(1.3-.13*k)*(1+g*.6)
            val=base+(peak-np.interp(xx[g.argmax()],xx,base))*g/g.max()+noise
            a.plot(xx,(-1 if side else 1)*val,color=c[k],lw=3.15*u)
    for level in [-1,1]: a.axhline(level,color='black',ls='--',lw=3.3*u,zorder=4)
    a.axvline(0,color='black',ls='--',lw=3.3*u,zorder=4)
label(617,326,'非模板方向',41)
label(586,649,'模板方向',41)
label(620,862,'相对原点的距离（千单位）',46)

# 四通道各分位档的散点与趋势线，末组的乙、丙通道仅有九档。
label(1430,992,'原点下游 1 千单位',46)
label(1430,1051,'非模板方向',45)
points=[
[[1.32,1.17,.95,1.12,1.25,1.31,1.07,1.32,1.42,1.24],[2.84,2.95,3.30,3.52,3.45,3.72,3.65,3.71,4.11,4.10],[2.62,3.10,2.89,2.78,3.09,3.16,3.19,3.11,3.98,3.7],[2.49,2.56,3.03,2.83,2.82,3.19,3.10,3.00,3.31,3.96]],
[[1.61,1.59,1.63,1.56,1.58,1.65,1.66,1.70,1.8,1.92],[2.82,2.89,3,2.97,2.95,3.06,3.12,3.26,3.32,3.45],[3.40,3.41,3.64,3.49,3.58,3.72,3.86,3.99,4.10,4.51],[1.85,1.87,1.88,1.79,1.87,1.84,1.95,2,2.08,2.28]],
[[1.45,1.58,1.63,1.66,1.70,1.64,1.72,1.79,1.79,1.89],[3.27,3.52,3.72,3.55,3.66,3.94,3.75,3.91,4.05,4.20],[3.69,3.84,3.80,3.78,3.89,3.88,4.05,4.11,4.69,4.75],[1.98,2.3,1.87,2.25,2.37,1.99,2.61,2.14,2.64,2.52]],
[[1.99,2.09,2.13,2.03,2.04,2.16,2.15,2.1,2.38,2.38],[3.75,4.03,4.32,4.13,4.24,4.52,4.45,4.53,4.88],[4.32,4.44,4.75,4.72,4.83,5.15,5.11,5.28,5.63],[2.55,2.65,2.51,2.51,2.52,2.65,2.84,2.34,3.18,2.83]]]
trends=[[(1.14,1.30),(2.9,4.14),(2.65,3.64),(2.48,3.57)],
        [(1.54,1.81),(2.76,3.34),(3.29,4.26),(1.77,2.12)],
        [(1.51,1.85),(3.36,4.1),(3.57,4.54),(2.01,2.52)],
        [(1.99,2.31),(3.84,4.8),(4.27,5.6),(2.48,2.83)]]
markers='o^sD'
for j,x in enumerate([215,894,1569,2246]):
    a=axis(x,1146,505,505,(1,10.51),(0,6.02),range(1,11),range(7),6,41,11,15)
    label(x+245,1108,['基准工况','变更组','变更组对照','变更组调节'][j],45)
    for k,v in enumerate(points[j]):
        a.plot([1,len(v)],trends[j][k],color=c[7+k],lw=6*u)
        a.scatter(np.arange(len(v))+1,v,s=([18,25,18,23][k]*u)**2,marker=markers[k],color=c[7+k],lw=0)
label(118,1410,'综合增益',46,rot=90)
label(1478,1761,'基准工况输出等级（1 为低，10 为高）',46)
for k,ch in enumerate('甲乙丙丁'):
    y=1095+70*k
    line(2724,y,2779,y,c[7+k],4)
    line(2751,y,2751,y,c[7+k],0,markers[k],[20,26,20,20][k])
    label(2848,y,ch,43)

stats=[
'0.302 0.967 0.799 0.899 0.802 0.951 0.929 0.8 0.962 0.932 0.861 0.614 0.797 0.958 0.975 0.471',
'3.97E-01 4.80E-06 5.58E-03 4.05E-04 5.22E-03 2.38E-05 1.00E-04 5.42E-03 8.89E-06 8.78E-05 1.39E-03 5.92E-02 5.74E-03 1.30E-05 1.54E-06 1.70E-01',
'0.02 0.204 0.156 0.181 0.043 0.095 0.158 0.057 0.057 0.121 0.155 0.081 0.051 0.176 0.243 0.054']
for y in [1892,2075]: line(134,y,2843,y)
for x in range(5): line(134+x*677.25,1831 if x else 1892,134+x*677.25,2075)
for i,ch in enumerate('甲乙丙丁'*4): label(219+169.31*i,1860,ch,44,bold=True)
for row,values in enumerate(stats):
    y=1930+61*row
    label(66,y,['R','P','斜率'][row],43,bold=True,style='italic' if row<2 else 'normal')
    for i,s in enumerate(values.split()):
        label(298+169.31*i,y,s,35 if row==1 else 39,'right',fontfamily='Arial')

# 分象限生成稳定的点云，严格保持标注计数。
counts=[[23,82,21,60],[181,464,115,397],[317,662,296,628],[194,818,207,714]]
ratios=[['1.10','1.37'],['1.57','1.17'],['1.07','1.05'],['0.94','1.15']]
pairs=['基准与变更','基准与变更','对照与调节','基准与调节']
for j,(x,y) in enumerate([(224,2325),(951,2325),(224,2937),(951,2937)]):
    a=axis(x,y,366,418,(-3.15,3.15),(-5.25,5.25),range(-3,4),np.arange(-5,5.1,2.5),3,40,7,6)
    label(x+188,y-49,pairs[j]+'偏差'+(' ≤ 0.1' if j==0 else ' > 2'),43)
    p,q=pairs[j].split('与')
    label(x-119,y+208,'$\\log_2$'+p+'输出 − $\\log_2$'+q+'输出',37,rot=90)
    for quadrant,n in enumerate(counts[j]):
        right=quadrant%2
        top=quadrant<2
        mu=([.41,.7,.47,.81] if right else [1.15,1.04,.46,1.11])[j]
        sd=([.31,.38,.49,.54] if right else [.61,.63,.47,.70])[j]
        sx=np.abs(rng.normal(mu,sd,n))*(1 if right else -1)
        sy=np.minimum(np.abs(rng.standard_t(6,n)),4.5)*[.32,.30,.24,.53][j]*(1 if top else -1)
        if j==0 and top: sy[0]=4.7 if right else 1.89
        if j==0 and top and right: sx[0]=.21
        a.scatter(sx,sy,color=c[-1],alpha=.17,s=(5.8*u)**2,linewidths=0)
        a.text(1.56 if right else -1.68,4.63 if top else -4.60,str(n),fontsize=41*u,ha='center',va='center')
    for pos,s in zip([-1.32,1.99],ratios[j]): a.text(pos,2.66,s,fontsize=41*u,ha='center',va='center')
    a.axhline(0,ls=(0,(5,5)),color='black',lw=1.45*u)
    a.axvline(0,ls=(0,(5,5)),color='black',lw=1.45*u)
line(601,2532,789,2532,style='--')
line(697,2428,697,2652,style='--')
for x,y,i in [(645,2482,2),(749,2482,1),(645,2594,3),(749,2594,4)]:
    label(x,y,'$C_{'+str(i)+'}$',55)
label(748,3444,'asinh(变更丙值 − 基准丙值)/5',42)

a=axis(1620,2435,446,501,(-.6,3.6),(-.51,.38),range(4),[-.4,-.2,0,.2],3,41,7,6)
a.set_xticklabels([])
a.axhline(0,ls=(0,(5,5)),lw=1.55*u,color='.59')
label(1489,2686,'$C_1/C_4 - C_2/C_3$',52,rot=90)
for j,val in enumerate([.27,-.39,-.016,.207]):
    a.scatter(j,val,marker=markers[j],color=c[-1],zorder=3,s=([44,58,44,36][j]*u)**2,lw=0)
    y=2997+66*j
    line(1669,y,1669,y,c[-1],0,markers[j],[36,48,36,30][j])
    label(1727,y,pairs[j]+(' ≤ 0.1' if j==0 else ' > 2'),44,'left')
a=axis(2364,2462,406,469,(-.6,4.6),(3.8,5),range(5),np.linspace(3.8,5,7),2.7,41,7,7)
a.set_xticklabels([])
label(2214,2693,'输出水平比值\n（75% / 25%）',44,rot=90)
for j,val in enumerate([4.885,4.63,4.305,4.223,3.91]):
    m=['o','^','s','D',(8,2,0)][j]
    size=[31,42,31,29,41][j]
    a.plot(j,val,marker=m,markersize=size*u,color=c[j+2],alpha=.74,markeredgewidth=(2.8 if j==4 else 0)*u)
    y=2985+53*j
    fig.add_artist(Line2D([2376/W],[1-y/H],transform=fig.transFigure,marker=m,color=c[j+2],alpha=.74,
                          markersize=size*u,markeredgewidth=(2.8 if j==4 else 0)*u))
    label(2410,y,groups[j+2],42,'left')

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)

