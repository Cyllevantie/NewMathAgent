# -*- coding: utf-8 -*-
"""九面板统计图。数值按参考图估读，仅供版式示范。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Wedge, Ellipse, Polygon
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.interpolate import PchipInterpolator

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

W,H=2969,3379
fig=plt.figure(figsize=(W/240,H/240),dpi=240)
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
base=["#8dd2c7","#83b4d5","#bfbbde","#faf6b5","#d2cfd0","#efa877","#f5adb3","#c2e7fa","#edbcaf","#dd7864","#ecd99d","#f4e3d3","#63b1c9","#94cc88","#ff9210","#cf1528","#f3e86c","#acacac"]
cm=os.getenv("NMA_FIG_CMAP")
pal=base
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
elif cm:
    pal=plt.get_cmap(cm)(np.linspace(0,1,len(base)))
green,blue,purple,yellow,gray,orange,pink,sky,salmon,red,gold,cream,teal,lime,amber,scarlet,lemon,silver=[pal[i%len(pal)] for i in range(len(base))]
black="#222021"
def txt(x,y,s,size=36,c="#080808",a="center",r=0,b=False):
    ax.text(x,y,str(s),fontsize=size*.30,ha=a,va="center",rotation=r,color=c,weight="bold" if b else "normal",zorder=6)
def rect(x,y,w,h,c,alpha=1,ec="none",lw=0):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,alpha=alpha,ec=ec,lw=lw*.3))
def line(x,y,u,v,c=black,lw=2,d="-"):
    ax.plot([x,u],[y,v],color=c,lw=lw*.3,ls=d,solid_capstyle="butt",zorder=1)
def dot(x,y,c,r=10.6):
    ax.add_patch(Circle((x,y),r,fc=c))
def poly(p,c,alpha=1):
    ax.add_patch(Polygon(p,fc=c,alpha=alpha))
def grid(l,u,zero,scale,ticks):
    for t in ticks:
        y=zero-scale*t
        line(l,y,u,y,"#d6d6d6",1.5,(0,(5,5)))
        txt(l-15,y,t,32,a="right")
def interval(x,y,low,high,c,r=10.6,star=0):
    line(x,low,x,high,c,4.4)
    dot(x,y,c,r)
    if star: txt(x,high-star,"*",48,c,b=True)
for label,x,y in zip("ABCDEFGHI",[24,983,24,1302,24,1300,24,685,1290],[38,34,828,816,1692,1665,2620,2629,2580]):
    txt(x,y,label,57,black,b=True)
# A 数据索引及分类对比
for start,end,rad,width,c in [(0,360,158,10,"#c9ccde"),(102,165,174,41,gray),(6,31,174,41,teal),(26,69,174,41,lime),(68,89,174,41,"#535252"),(131,138,175,43,teal)]:
    ax.add_patch(Wedge((242,167),rad,start,end,width=width,fc=c))
txt(242,128,"数据索引库",37)
txt(287,240,"01",32)
txt(299,368,"分区 02",32)
for x,y in [(124,289),(406,219)]:
    line(x,y,x,387,"#a9b4cf")
    dot(x,387,"#a9b4cf",7)
txt(123,428,"跨组记录",32)
txt(386,428,"编号标签",32)
for y in (649,625,603):
    ax.add_patch(Ellipse((245,y),332,192,fc="#fcfaf5",ec="#abaeb5",lw=.65))
for j in range(5):
    for i in range(-2,3):
        if abs(i)==2 and j in [0,4]:continue
        rect(221+i*56,548+j*26,47,17,[blue,green,purple,salmon,gold][(i+j*2)%5],.5)
line(242,452,242,526)
poly([(232,524),(252,524),(242,540)],black)
txt(244,781,"数据集 03")
line(592,108,592,610,"#777777")
for x,s in [(592,"响应\n单元"),(776,"分组\n记录")]:
    line(x,610,x+148,610,"#777777")
    line(x+36,156,x+112,156,"#777777")
    for xx in [x+36,x+112]:line(xx,156,xx,171,"#777777")
    txt(x+74,139,"*",35,b=True)
    txt(x+74,663,s)
txt(547,355,"编号信号的相对响应（输出 / 输入）",35,r=90)
for x,y,s in [(628,371,"随机对照"),(704,227,"响应单元"),(812,240,"组 1"),(888,395,"组 2")]:
    interval(x,y,y+38,y-38,"#bfbfbf" if x==628 else "#90ccf1",17)
    txt(x,y+(122 if x<800 else 66),s,34,r=90 if x<800 else 0)
# B 两种维度下的分层汇总
poly([(1838,111),(1933,111),(1933,196),(1838,262)],green,.4)
poly([(1833,321),(1920,154),(1920,471),(1833,471)],cream,.46)
poly([(2070,157),(2279,105),(2279,478),(2070,192)],pink,.42)
for x,y,w,c in [(1155,111,458,yellow),(1613,111,161,"#d3d3d3"),(1774,111,64,green),(1155,321,326,gold),(1481,321,124,"#d3d3d3"),(1605,321,228,cream)]:
    rect(x,y,w,151,c)
rect(1920,111,163,95,green)
rect(1920,144,163,327,cream)
rect(1933,124,137,334,"white")
rect(1933,157,137,36,pink)
rect(1933,193,137,13,green)
line(2070,175,2134,175,pink,4)
for y,width,gap,c1,c2 in [(105,129,212,sky,purple),(315,433,37,salmon,red)]:
    rect(2279,y,690,163,pink)
    rect(2292,y+13,664,137,c2)
    rect(2292,y+13,width,137,c1)
    rect(2292+width,y+13,gap,137,"#d3d3d3")
for x,y,s in [(1384,182,"10,675\n概率 > 0.1"),(1806,182,"1,478\n校正值 < 0.05"),(1318,393,"6,396\n概率 > 0.1"),(1719,393,"4,472\n校正值 < 0.05"),(2356,182,142),(2798,182,325),(2505,392,438),(2863,392,198),(2205,195,"(683)")]:
    txt(x,y,s,34,black)
for x,y,s,c in [(1155,70,"低响应单元","#f4cf05"),(1606,70,"高响应单元","#60c9b5"),(1155,509,"单组响应记录","#efb016"),(1606,509,"多组响应记录","#f2c79e"),(2286,70,"单一类别","#58cdfa"),(2750,70,"多个类别","#a292ce"),(2286,509,"未定位记录","#efa596"),(2770,509,"定位记录",red),(2136,146,"交集","#f18396"),(981,182,"统计单元",black),(1001,392,"记录项",black)]:
    txt(x,y,s,35,c,"left",b=True)
txt(2624,18,"按所属类别数量分层",33)
txt(2624,565,"按定位结果分层")
for x,y,s in [(1470,638,"评估单元的响应强度\n及不同分组间的\n记录差异"),(2103,660,"筛选交集\n记录"),(2624,660,"对交集记录\n分层统计")]:
    txt(x,y,s,36,b=True)
# C 按密度曲线转折点插值
grid(118,1015,1469,132,[0,1,2,3,4])
for i in range(4):
    x=261+i*203.6
    line(x,865,x,1469,"#d6d6d6",1.6,(0,(5,5)))
    txt(x,1530,i)
txt(23,1181,"概率密度",35,r=90)
txt(568,1591,"$\\log_2$（输出 / 输入）")
curves=[
[(159,0),(185,.04),(228,.16),(260,.45),(285,1.1),(310,2.6),(332,3.66),(342,2.7),(351,1.14),(365,.07),(380,0),(975,0)],
[(159,0),(340,0),(350,.2),(361,1.91),(375,4.27),(386,3.29),(404,1.42),(420,.61),(439,.29),(462,.23),(483,.11),(502,.14),(554,.09),(640,.08),(701,.05),(758,.04),(780,.095),(800,.04),(842,.11),(873,.05),(915,.07),(975,.05)],
[(159,0),(235,0),(261,.44),(288,1.35),(296,1.24),(308,1.66),(319,3.5),(327,4.36),(338,2.92),(348,1.66),(356,1.46),(367,.61),(380,.02),(395,0),(487,0),(505,.12),(525,0),(975,0)]]
for pts,face,edge in zip(curves,[yellow,green,gray],[lemon,green,silver]):
    X,Y=np.array(pts).T
    x=np.arange(159,976)
    y=1469-132*PchipInterpolator(X,Y)(x)
    ax.fill_between(x,y,1469,fc=face,alpha=.64 if edge==silver else .52,zorder=2)
    ax.plot(x,y,c=edge,lw=1.35,zorder=3)
for x,c,s in [(525,amber,"参照点 01"),(938,scarlet,"参照点 02")]:
    txt(x,1342,s,33,c)
    line(x,1396,x,1423,c,4)
    poly([(x-12,1418),(x+12,1418),(x,1438)],c)
for x,y,n in [(1034,1101,3),(1038,2025,2)]:
    txt(x,y,"单元状态",36,a="left",b=True)
    for j in range(n):
        cy=y+59+47*j
        rect(x,cy-17,34,34,[yellow,green,gray][j],.63 if n==3 else 1,[lemon,green,silver][j],3 if n==3 else 0)
        txt(x+47,cy,["低响应","高响应","随机对照"][j],35,a="left")
# D 与 F 共享分组、底纹、图例
centers=1515+118.3*np.arange(10)
for top,bot in [(865,1498),(1721,2354)]:
    for j,x in enumerate(centers):
        if j%2:rect(x-63.5,top,127 if j!=9 else 135,bot-top,"#ebebed")
        txt(x,bot+68,f"类别 {j+1:02}",34,r=30)
    txt(1444,top-31,"分组数据集的多通道信号统计",36,a="left",b=True)
    txt(2680,top+231,"单元状态",36,a="left",b=True)
    for k,s in enumerate(["高响应","高响应（甲类）","高响应（非甲）"]):
        dot(2690,top+289+k*52,[green,blue,purple][k])
        txt(2715,top+289+k*52,s,33,a="left")
grid(1444,2651,1479,112.4,range(6))
line(1444,1366,2651,1366,"black",3.5,(0,(5,5)))
txt(1330,1181,"各组信号峰中高响应单元的\n相对出现比值",35,r=90)
# 各行依次存储点估计、下限、上限
series=[
[[1.19,1.04,1.03,1.14,1.11,1.10,1.04,1.16,1.29,1.81],[.9,.77,.79,.85,.84,.83,.79,.87,.94,1.27],[1.56,1.36,1.32,1.50,1.43,1.42,1.36,1.50,1.73,2.54]],
[[.35,.26,.30,.36,.38,.25,.22,.27,.24,.49],[.17,.12,.16,.18,.20,.11,.1,.12,.09,.19],[.63,.51,.52,.65,.64,.48,.44,.52,.54,1.03]],
[[2.37,2.12,2.05,2.22,2.13,2.29,2.21,2.40,2.74,3.61],[1.73,1.54,1.53,1.60,1.56,1.69,1.63,1.77,1.96,2.45],[3.2,2.86,2.71,3.03,2.85,3.05,2.95,3.2,3.77,5.2]]]
for k,c in enumerate([green,blue,purple]):
    for x,vals in zip(centers,np.array(series[k]).T):
        interval(x+(k-1)*12,*(1479-112.4*vals),c,star=16 if k==2 else 0)
# E 两层分组标签
for x in [118,479,841]:rect(x,1738,174,633,"#ebebed")
grid(118,1015,2342,5.75,[0,25,50,75,100])
txt(118,1704,"与各类重复记录的重叠比例",36,a="left",b=True)
txt(23,2054,"重叠比例（%）",35,r=90)
for i,(a,b) in enumerate([(56.5,10.8),(7.8,17.8),(.12,.1),(3.36,5.9),(.1,.27)]):
    x=205+i*180.4
    for dx,val,c in [(-75,a,green),(4,b,yellow)]:
        rect(x+dx,2342-val*5.75,71,val*5.75,c)
    txt(x,2412,f"类型 {i+1}",35)
for x,y,w,s in [(118,2452,535,"非连续类"),(660,2452,174,"连续类"),(841,2452,174,"离散类"),(118,2511,716,"复合记录"),(841,2511,174,"独立记录")]:
    rect(x,y,w,51,gray)
    txt(x+w/2,y+25,s,32)
grid(1444,2651,2325,57.5,[0,2.5,5,7.5,10])
txt(1330,2038,"高响应单元各通道的\n标准化信号计数",35,r=90)
# 每类三组，列依次为下四分位数、中位数、上四分位数和上须，下须均为零
boxes=[
[(.63,1.93,3.85,8.67),(.99,2.11,4.06,8.5),(.14,1.93,3.77,9.16)],
[(0,2.16,3.95,9.7),(.14,2.18,4,9.46),(0,1.92,3.78,9.38)],
[(1.81,2.96,4.41,8.28),(1.98,3.11,4.45,8.05),(1.46,2.67,4.31,8.57)],
[(1.32,2.72,4.57,9.41),(1.44,2.86,4.63,9.25),(1.2,2.53,4.48,9.32)],
[(2.2,3.43,5.32,10),(2.53,3.63,5.34,9.54),(1.84,3.09,5.2,10)],
[(1.42,2.69,4.37,8.73),(1.6,2.76,4.33,8.41),(1.07,2.61,4.43,9.36)],
[(.69,1.95,3.62,8.02),(.81,1.97,3.42,7.21),(.59,1.86,3.91,8.8)],
[(.3,1.9,3.79,9.02),(.04,1.9,3.71,8.66),(.15,1.9,3.79,9.1)],
[(0,.85,4.16,9.92),(0,1.11,4.16,9.76),(0,.63,4.16,9.92)],[(0,0,0,0)]*3]
for x,group in zip(centers,boxes):
    for dx,c,vals in zip([-29.6,0,29.6],[green,blue,purple],group):
        l,m,u,h=2325-57.5*np.array(vals)
        xx=x+dx
        line(xx,2325,xx,h,"#333333")
        rect(xx-13.4,u,26.8,l-u,c)
        rect(xx-13.4,m-4.5,26.8,9,"#333333")
# G H
grid(181,519,3168,219,[0.,.5,1.,1.5,2.])
line(181,2949,519,2949,"black",3.5,(0,(5,5)))
txt(180,2653,"信号关联分析",36,a="left",b=True)
txt(46,2937,"关联记录中高响应单元的\n相对出现比值",35,r=90)
grid(802,1224,3108,33,[0.,2.5,5.,7.5,10.])
txt(681,2959,"$\\log_2$（模式含量）",35,r=90)
for x,m,l,u,c in [(245,2828,2875,2774,green),(350,2849,2906,2780,blue),(456,2800,2871,2714,purple)]:
    interval(x,m,l,u,c,star=13)
for i,(s,c,val) in enumerate(zip(["低响应","高响应","高响应\n甲类","高响应\n非甲"],[yellow,green,blue,purple],[-1.92,8.4,9.96,.7])):
    x=862+100.4*i
    rect(x-40.6,3108,81.2,-val*33,c)
    txt(x,3265,s,33,r=90)
    if i:txt(245+(i-1)*105,3265,s,33,r=90)
for y,end,s in [(2662,1155,"0.007"),(2697,1055,"***"),(2728,954,"***")]:
    line(813,y,end,y)
    for xx in [813,end]:line(xx,y-10,xx,y+10)
    txt((813+end)/2,y-19,s,28)
txt(1109,2734,"*** $p < 2.2 × 10^{-16}$",31)
# I 排序柱图，底部为独立的连续变量
txt(1442,2578,"高响应单元中的特征模式富集程度",36,a="left",b=True)
grid(1444,2651,3069,4.28,[0,50,100])
txt(1333,2849,"$-\\log_{10} P$",37,r=90)
maps=[LinearSegmentedColormap.from_list("percent",["#3e496e","#f5f5f5","#f9d849","#f05354"]),LinearSegmentedColormap.from_list("score",["#fdf7e5","#fee3cd","#f79c86","#e84646"])]
if cm:maps=[plt.get_cmap(cm)]*2
heights=[103,100.7,82.4,70.9,55.3,46.4,44.3,32.5,23.1,21.4,20.7,19.3,12.6,10.5,9.4,7.8,7.4,6.6,5.9]
percent=[.497,.455,.531,1,.285,.308,.98,.61,.175,.093,.246,.351,.51,0,.197,.16,.085,.38,.033]
scores=[.52,.65,0,.742,.761,.46,.128,.66,.714,.801,.555,.843,1,.499,.211,.29,.137,.659,.743]
for i,(v,p,s) in enumerate(zip(heights,percent,scores)):
    x=1477+i*62.85
    rect(x-25.5,3069-v*4.28,51,v*4.28,maps[0](float(p)))
    rect(1445+i*63.5,3103,63.6,64,maps[1](float(s)))
    txt(1477+i*63.5,3246,f"特征 {i+1:02}",34,r=90)
txt(2048,3355,"特征强度",36,b=True)
for y,cmap,ticks,title in [(2591,maps[0],[60,40,20],"包含特征的\n记录比例（%）"),(2898,maps[1],[14,10,6],"标准化计数的\n二进制对数")]:
    for j in range(212):rect(2697,y+j,43,1.2,cmap(1-j/211))
    for j,v in enumerate(ticks):
        yy=y+12+71*j
        line(2731,yy,2740,yy,"white",3)
        txt(2752,yy,v,32,a="left")
    txt(2889,y+106,title,34,r=270)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


