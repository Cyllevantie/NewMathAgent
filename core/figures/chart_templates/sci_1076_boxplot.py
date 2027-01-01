# -*- coding: utf-8 -*-
"""分段信号和评分分布。数据为按图估读的示意值，编号仅用于本图。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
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

def colors():
    base = ['#323f91','#ff901e','#cde5c4','#dbc9e1','#228530','#f46273','#319aff','#cb00c7','#9fc17d','#984913','#a698ff','#eba0f7','#ffa300']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        pal = list(get_palette('auto'))
        base = [pal[i%len(pal)] for i in range(len(base))]
    if os.getenv('NMA_FIG_CMAP'):
        cmap = plt.get_cmap(os.environ['NMA_FIG_CMAP'])
        base[:4] = [cmap(t) for t in (.15,.9,.65,.38)]
    return base

blue,orange,green,purple,*tracks = colors()
fig = plt.figure(figsize=(2917/180,2375/180))
ax = fig.add_axes([0,0,1,1], xlim=(0,2917), ylim=(2375,0))
ax.axis("off")
def label(x,y,s,size=44,c="black",align="center",bold=False,angle=0):
    ax.text(x,y,s,fontsize=size*.4,ha=align,va="center",color=c,weight="bold" if bold else "normal",
            rotation=angle,rotation_mode="anchor",fontfamily="Arial" if s.isascii() else "sans-serif")
def line(xs,ys,c='black',w=3,**opts):
    ax.plot(xs,ys,color=c,lw=w*.4,solid_capstyle='butt',**opts)
def rect(x,y,r,b,c,alpha=1):
    ax.add_patch(Rectangle((x,y),r-x,b-y,facecolor=c,edgecolor="none",alpha=alpha))

label(23,32,'A',62,bold=True)
for l,r,name,col in [(313,1477,'区段 1（453 格）',green),(1478,2771,'区段 2（503 格）',purple)]:
    rect(l,57,r,80,col)
    label((l+r)/2,27,name,48,bold=True)
label(301,127,'信号一',42,blue,'left')
label(2910,127,'信号二',42,orange,'right')
line([277,293,293,277],[149,149,374,374],blue,4)
line([277,293],[261,261],blue,6)
label(270,162,'59',39,blue,'right')
label(270,358,'-19',39,blue,'right')
line([2836,2819,2819,2836],[176,176,260,260],orange,3.5)
label(2913,185,'210',40,orange,'right')
levels = [225,215,200,193,189,185,182,185,193,202,212,216,222,229,233,236,239,240,242,242,246,249,251,252,253,254,255,255,252,251,249,248,248,247,246,243,244,243,246,244,243,243,246,247,247,248,249,251,251]
ax.fill_between(np.linspace(306,2807,len(levels)),levels,261,step='post',color=orange,alpha=.58,lw=0)
peaks = [(327,-18),(339,-6),(345,-18),(352,-12),(364,-18),(374,-72),(379,-42),(392,-12),(400,-12),(438,2),
         (509,-18),(516,-18),(519,-6),(536,-6),(556,-6),(559,-12),(565,-6),(574,-18),(579,-24),(592,-108),
         (624,4),(633,8),(641,22),(644,8),(654,-12),(657,12),(744,2),(835,4),(901,10),(915,50),(950,6),
         (963,6),(973,4),(1027,-6),(1065,-6),(1169,2),(1217,-12),(1277,-6),(1325,20),(1328,64),(1331,69),
         (1349,6),(1355,4),(1364,23),(1391,6),(1503,-6),(1707,2),(1810,-6),(1855,-6),(1969,-6),(1972,4),
         (1984,-18),(1999,-24),(2010,-12),(2012,6),(2026,4),(2084,-6),(2144,-6),(2329,2),(2375,4),(2386,6),
         (2408,10),(2425,4),(2432,-18),(2437,108),(2453,8),(2460,4),(2465,8),(2480,87),(2486,41),(2489,10),
         (2510,6),(2515,-6),(2517,20),(2533,-6),(2560,-6),(2598,4),(2605,4),(2615,10),(2635,14),(2638,-18),
         (2644,12),(2651,20),(2661,-12),(2666,6),(2672,-6),(2727,6),(2734,25),(2784,-12),(2795,-12)]
x=np.arange(306,2811)
y=np.zeros_like(x,dtype=float)
for t,h in peaks:
    y+=h*np.maximum(0,1-abs(x-t)/2.1)
line(x,261-y,blue,7.4,alpha=.82,solid_joinstyle='round')
line([306,2810],[261,261],blue,6)
label(142,483,'区段移除',48)
label(142,544,'（信号簇）',44)
for g,ends,col in [(1,[313,511,770,1128,1477],green),(2,[1478,1773,2115,2403,2771],purple)]:
    for i,(a,b) in enumerate(zip(ends,ends[1:])):
        top=436+i%2*40
        rect(a,top,b,top+18,col)
        label((a+b)/2,top-22-(i%2)*7,f'{g}.{i+1}',46,'#4c4c4c',bold=True)
for i,(a,b,top) in enumerate([(770,830,538),(830,989,574),(989,1177,538),(1177,1344,574),(830,1477,611)],5):
    rect(a,top,b,top+14,green,.85)
    label((a+b)/2,top-20,f'1.{i}',44,'#4c4c4c',bold=True)
label(1463,691,'选定的信号标记变更',48)
rows=[758,818,877,937,996,1055,1113,1172,1246]
for i,mid in enumerate(rows):
    if i%2==0:
        rect(291,mid-(44 if i==8 else 29.6),2793,mid+(44 if i==8 else 29.6),'#f8f8f8')
    label(275,mid,f'标记 {i+1:02}',42,tracks[i],'right')
line([1477,1477],[729,1289],w=1)
# 起点、带方向的长度、纵向偏移
def marker(row,x,width,dy=0,small=False):
    y=rows[row]+dy
    h=10 if small else 16 if row==8 else 20
    tip=x+width
    base=tip-np.sign(width)*10
    ax.add_patch(Polygon([(x,y-h),(base,y-h),(tip,y),(base,y+h),(x,y+h)],
        facecolor=tracks[row],edgecolor='none' if small else '#363439',alpha=.45 if small else .85,
        lw=1.45,hatch='//' if row==8 else None))
for i,group in enumerate([[(542,38),(821,-38)],[(667,-38)],[(2159,-41),(2229,-41),(2252,38),(2326,-38),(2372,-38)],
        [(464,-33),(544,-38),(868,-33),(1233,-33),(1326,-34)],[(346,49)],[],[],[],[(788,-53,-20),(811,-56,20)]]):
    for data in group:
        marker(i,*data)
for i,group in [(1,[(1997,-38,-14),(2010,-38,11),(2074,-38,-14),(2395,-38,-14)]),(2,[(593,-39)]),
        (5,[(359,43),(660,-49),(1290,-49),(2072,41,-12),(2143,-43,12),(2746,43)]),
        (6,[(933,41),(1380,41),(1858,41,-12),(1925,-41,12)]),(7,[(449,-44),(1146,-44),(1226,-36),(2334,-36),(2483,-36),(2545,-49)])]:
    for data in group:
        marker(i,*data,small=True)

label(23,1425,'B',62,bold=True)
rect(490,1421,1601,2127,'#f6f6f6')
for x,s in [(350,'对照组'),(1040,'区段移除'),(2210,'信号标记变更')]:
    label(x,1446,s,50)
for x,r,i in [(1664,2263,1),(2348,2707,2)]:
    label((x+r)/2,1531,f'区段 {i} 变更组',45)
    line([x,r],[1564]*2,'#2a2627',2.8)
def py(v):
    return 2127-6.69*np.asarray(v)
line([171,171,2776],[1458,2127,2127],w=3.2)
label(55,1743,'活动评分',46,angle=90)
for v in range(0,101,10):
    line([157,171],[py(v)]*2)
    label(151,py(v),str(v),40,'#4d4d4d','right')
for v,text,offset in [(46.5,'基准',-4),(14.3,'移2',-10),(11.1,'移1',9)]:
    line([171,2776],[py(v)]*2,w=2.2,ls=(0,(3.8,3.8)),zorder=5)
    label(2829,py(v)+offset,text,34,bold=True)
# 箱须两端、四分位数及估读散点分别列出，保留独立的离群值。
stats=[
(42,45,46.5,48,50,[41.4,42.5,44.6,45,46,46.5,47,47.5,48,48.8,49,50.7]),
(10,10.8,11,11.4,12,[10.5,11,11.4,12]),
(13,13.8,14.6,15.6,16.5,[13.3,13.6,14,14.5,15,15.5,16.2,16.4]),
(17,18.2,19,21,22,[17.4,18,18.5,19,20.6,21,22.7]),
(10,10.8,11.2,11.8,12.3,[10.5,10.8,11,11.2,11.5,12,14.4]),
(15,17.1,18.2,19.4,20,[14.8,16,17,17.5,18,18.3,19,19.5,25,26.3]),
(57.5,64.7,67.8,72.5,80.7,[57.5,64.3,64.7,66,69.8,69.9,80.7,94.8]),
(14,14.4,14.8,15.2,16,[14.2,14.5,14.6,15,15.8]),
(29,30.6,31.2,31.9,32.5,[28.7,30,30.6,31,31.5,32.2,32.4]),
(54,56.4,64.9,66.7,75,[54.5,55,55.8,58,64,65.5,66,67,68.2,75]),
(50.6,57.5,61.1,68,68,[50.6,60,62.5,84.8]),
(33,36.6,47.5,51.5,53,[33.4,34.4,43.6,51.4,51.7,53]),
(37,41.6,45.5,48.8,52,[37.3,41,42,44.5,47,47.8,52,64.4]),
(41.5,41.8,43.4,45.2,48,[28.5,41.5,42.5,44.6,45,47.7]),
(12.6,12.8,13.2,13.6,15,[12.6,13,13.5,15.8]),
(27.7,39,57,65.5,79,[27.7,31.2,41.5,55.5,58.7,62.8,74,79]),
(10,11.1,11.7,12.2,13,[10.7,11,11.2,11.6,12,12.5]),
(11,11.5,12.1,13.5,16,[11,11.3,12.6,13.3,16]),
(18.5,18.7,20,23.2,26,[18.2,18.6,19,21,22.8,24,26]),
(24,24.9,26.1,27.2,30,[23.8,24,25,25.6,26,27,29.6,30.2]),
(29.6,33.6,37,37.8,41,[29.6,33.1,33.6,36.5,37.4,37.7,40.9]),
(36.7,39.4,42.6,47,52,[36.7,39,40,45,47.6,52]),
(42,44.5,47.5,51,57.3,[42,43.5,46.8,48,52,57.3]),
(41.5,44.2,48.8,50,51,[41.5,43,47.5,49.8,50.1,51]),
(11.5,12.8,13.8,14.7,16,[11.5,12.4,13.5,14,14.7,16]),
(28.7,31.7,37,45,47.5,[28.7,30.3,32.1,35.1,38.9,44.6,46.4,47.5]),
(37,37.3,39.7,43.4,45,[21.5,36.7,37.4,38,39,40.1,42.6,43.8,53.6,54.6]),
(47.5,48,51.1,54.4,55,[37.7,47.8,49,53.5,54.7,55]),
(41,45.3,59.5,62.6,76.4,[18,41,58,61.3,63,76.4])]
positions = [247,325,403]+[535+78.1*i for i in range(9)]+[1317+78*i for i in range(4)]+[1683+78*i for i in range(8)]+[2361+78*i for i in range(5)]
codes = ['基准','移1','移2']+[f'1.{i}' for i in range(1,10)]+[f'2.{i}' for i in range(1,5)]
ids=[0,1,3,4,5,2,6,7,2,1,5,7,6]
codes += [f'标{i+1:02}' for i in ids]
fills=['white']*3+[green]*9+[purple]*4+[tracks[i] for i in ids]
fills[6]=tracks[4]
rng=np.random.default_rng(8604)
for j,(x,code,fill,(lo,q1,m,q3,hi,values)) in enumerate(zip(positions,codes,fills,stats)):
    line([x,x],[2127,2142])
    label(x+10,2157,code,40 if j<16 else 37,'#4d4d4d','right',angle=47)
    line([x,x],[py(lo),py(hi)],'#333333',3.7,zorder=2)
    ax.add_patch(Rectangle((x-27,py(q3)),54,py(q1)-py(q3),facecolor=fill,edgecolor='#333333',lw=1.6,zorder=3))
    line([x-27,x+27],[py(m)]*2,'#333333',8,zorder=4)
    ax.scatter(x+rng.uniform(-7,7,len(values)),py(values),s=76,facecolors='none',edgecolors='black',linewidths=1,zorder=6)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#ffffff')
plt.close(fig)

