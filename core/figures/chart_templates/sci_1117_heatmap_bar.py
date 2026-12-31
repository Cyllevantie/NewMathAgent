# -*- coding: utf-8 -*-
"""分组信号统计示意。矩阵编号与状态码均为虚构数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon
from matplotlib.colors import to_rgb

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
    base = ['#817a77','#e83c35','#f9dd59','#4baa60','#3d81c2','#955422',
            '#a0c6e9','#638cc9','#275aa6','#497dbd','#ef505e','#8056a3',
            '#ef1e28','#fed815','#09a650','#0d76ba']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        p = list(get_palette("auto"))
        base = [p[i%len(p)] for i in range(len(base))]
    if os.getenv('NMA_FIG_CMAP'):
        cmap = plt.get_cmap(os.environ['NMA_FIG_CMAP'])
        base[6:9] = list(cmap([.75,.5,.25]))
    return base

c = colors()
fig = plt.figure(figsize=(14,10))
ax = fig.add_axes([0,0,1,1], xlim=(0,2100), ylim=(1500,0))
ax.axis("off")

def label(x,y,s,size=27,ha='center',rot=0,color='black',bold=False):
    ax.text(x,y,s,fontsize=size*.48,ha=ha,va='center',rotation=rot,color=color,
            fontweight='bold' if bold else 'normal',family='DejaVu Sans' if bold else 'sans-serif')

def line(x,y,X,Y,w=3.5):
    ax.plot([x,X],[y,Y],color='black',lw=w*.48,solid_capstyle='butt',zorder=2)

def box(x,y,w,h,fc):
    ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec='none'))

def ink(fc):
    return 'black' if np.dot(to_rgb(fc),[.3,.59,.11])>.69 else 'white'

def arrow(x,y,X,large=False):
    k = 1.5 if large else 1
    line(x,y,X-12*k,y,4 if large else 5.5)
    ax.add_patch(Polygon([(X,y),(X-17*k,y-8*k),(X-17*k,y+8*k)],fc='black'))

for letter,x,y in zip("ABCDEF",[0,762,1,3,864,1542],[17,17,529,1066,1066,1066]):
    label(x,y,letter,37,'left',bold=True)

# A：用四个数据块展示不同版本的状态。
label(103,115,'初始数据集',28)
arrow(196,115,246)
for i,(u,v,caption) in enumerate([(254,61,'甲组 01\n数据 17\n版本 1.0'),(501,61,'乙组 02\n数据 36\n版本 1.0'),
                                   (254,231,'丙组 03\n数据 28\n版本 1.1'),(501,231,'丁组 04\n数据 92\n版本 1.2')]):
    ax.add_patch(FancyBboxPatch((u,v),187,113,boxstyle='round,pad=0,rounding_size=8',fc=c[12+i],ec='none'))
    label(u+93,v+55,caption,26,color=ink(c[12+i]))
for y in [118,288]:
    arrow(447,y,497)
ax.plot([697,725,725,198,198],[119,119,209,209,288],color='black',lw=2.6,solid_joinstyle='miter')
arrow(196,288,246)

def legend(x,y,pairs,dy=48):
    for i,(fc,name) in enumerate(pairs):
        cy = y+i*dy
        box(x,cy-10,37,20,fc)
        label(x+57,cy,name,26,'left')

def frame(x,y,right,bottom,lo,hi,step,centres,names,title,offset,log=False):
    def ordinate(t):
        return bottom-(t-lo)*(bottom-y)/(hi-lo)
    line(x,y,x,bottom)
    line(x-1,bottom,right,bottom)
    for t in range(lo,hi+1,step):
        yy = ordinate(t)
        line(x-15,yy,x,yy)
        label(x-20,yy,'$10^{%d}$'%t if log else str(t),31 if log else 27,'right')
    for xx,s in zip(centres,names):
        line(xx,bottom,xx,bottom+15)
        label(xx,bottom+35,s,26)
    if title:
        label(x-offset,(y+bottom)/2,title,26,rot=90)
    return ordinate

def bar(x,y,baseline,width,fc,pts,err):
    box(x,min(y,baseline),width,abs(y-baseline),fc)
    mid = x+width/2
    line(mid,y,mid,err,1.8)
    line(mid-width*.27,err,mid+width*.27,err,1.8)
    ax.scatter(mid+width*np.array([-.34,0,.34]),pts,marker='o',s=11,c='black',lw=0,zorder=4)

# B：对数与线性两套坐标，共用六组配色。
for x,bottom in [(905,381),(1584,379)]:
    log = x==905
    centres = x+58+133*np.arange(4)
    frame(x,37 if log else 35,x+515,bottom,-4 if log else 0,5 if log else 40,1 if log else 10,
          centres,['甲','乙','丙','参照'],'信号增益' if log else '命中率（%）',102 if log else 81,log)
    arrow(x+7,453,x+383,True)
    label(x+187,475,'筛选强度递增',26)
    if log:
        data = [[(340,348,344,332,344),(113,102,134,103,116),(59,43,91,74,44),(46,39,46,82,39),(46,39,55,39,49),(46,38,41,38,53)],
                [None,(189,172,237,213,172),(170,155,211,156,179),(131,122,152,132,123),(116,113,115,114,123),(64,57,76,57,65)],
                [None,(307,307,343,290,229),(230,265,221,267,231),(203,190,219,190,217),(165,151,179,152,179),(63,56,60,76,57)],
                [None]*5+[(50,41,41,61,53)]]
    else:
        data = [[None,(269,244,259,251,297),(227,185,259,180,243),(109,99,119,99,111),(114,53,62,100,181),None],
                [None,(369,367,368,372,367),(372,368,372,368,373),(295,278,305,276,300),(252,240,244,248,266),None],
                [None,None,None,(363,361,368,363,362),(350,339,356,337,355),None],[None]*6]
    for centre,row in zip(centres,data):
        for j,item in enumerate(row):
            h,e,*points = item or ([343]*5 if log else [379]*5)
            bar(centre-56.5+j*19.5,h,228 if log else 379,16,c[j],points,e)
    if log:
        line(x,228,x+515,228,4)
legend(1877,35,zip(c,['基准数据','甲组汇总','乙组汇总','丙组汇总','丁组汇总','校验组']))

# C：三个模块的状态矩阵，状态码仅用于视觉示例。
rows = ['基准','甲-1','乙-3','丙-1','丁-2','丁-7','丁-11']
row_colors = [0,1,2,3,4,4,4]
for i,s in enumerate(rows):
    y = 654+51.5*i
    fc = c[row_colors[i]]
    box(169,y-22,92,44,fc)
    label(215,y,s,25,color=ink(fc))
highlights = [{},{13:1,20:1,25:1},{10:2,12:2,13:1,20:1,25:1},
              {1:3,2:3,10:2,12:2,13:1,18:3,20:1,25:1,28:3},
              {**dict.fromkeys([5,7,9,13,15,17,19,22,23,29,30],4),10:2,12:2,20:1,25:1},
              {**dict.fromkeys([3,4,7,16,21,22,24,27],4),10:2,12:2,13:1,20:1,25:1},
              {**dict.fromkeys([0,3,6,8,9,10,11,14,16,21,24,26],4),13:1,20:1,25:1}]
rng = np.random.default_rng(8647)
codes = rng.integers(1,10,31)
for start,n,idx,name in [(292,4,0,'模块甲'),(542,19,4,'模块乙'),(1634,8,23,'模块丙')]:
    end = start+56*(n-1)
    label((start+end)/2,565,name,26)
    for yy in [590,627]:
        line(start-26,yy,end+26,yy,5)
    for j in range(n):
        x,k = start+56*j,idx+j
        label(x,609,str(14+24*j+3*(idx%5)),23)
        for i,marks in enumerate(highlights):
            y = 654+51.5*i
            col = 'black'
            symbol = codes[k]
            if k in marks:
                fc = c[marks[k]]
                box(x-24.5,y-22,49,44,fc)
                col = ink(fc)
                symbol = (symbol+marks[k])%10
            label(x,y,str(symbol),27,color=col)

# D、E、F：柱高、误差上界及三个观测点按面板局部坐标给出。
def series(centre,spacing,width,base,palette,values):
    for i,(fc,item) in enumerate(zip(palette,values)):
        top,err,*pts = item or [base]*5
        bar(centre+spacing*(i-(len(values)-1)/2)-width/2,top,base,width,fc,pts,err)

pal_d = ['#060606']+[c[i] for i in [0,1,2,3,6,7,8]]
d_values = [[None,(1440,1438,1442,1437,1442),(1401,1390,1411,1389,1403),(1244,1141,1353,1227,1149),
             (1223,1163,1181,1195,1293),(1342,1298,1291,1362,1372),(1341,1316,1356,1312,1354),(1406,1393,1415,1391,1413)],
            [None,(1445,1444,1446,1444,1444),(1437,1435,1442,1434,1439),(1295,1218,1378,1277,1228),
             (1261,1164,1245,1174,1365),(1418,1411,1422,1409,1421),(1430,1426,1433,1427,1433),(1416,1400,1420,1398,1428)]]
for i,x in enumerate([106,385]):
    frame(x,1103,x+229,1446,0,6,2,[x+115],['区域一' if not i else '区域二'],'命中率（%）' if not i else '',61)
    series(x+115,26.7,21,1446,pal_d,d_values[i])
legend(656,1114,zip(pal_d,['空白']+rows))
combos = ['基准模型 + 增强模块','增强模型 + 基准模块','增强模型 + 增强模块']
names = rows[-3:]
ex = [1072,1190,1308]
frame(1018,1107,1362,1450,0,5,1,ex,names,'信号增益',95,True)
legend(1152,1130,zip(c[9:12],combos),41)
for x,vals in zip(ex,[
    [(1420,1413,1424,1413,1423),(1334,1332,1332,1341,1336),(1216,1215,1219,1216,1217)],
    [(1427,1419,1433,1419,1430),(1273,1268,1275,1268,1273),(1270,1266,1265,1278,1271)],
    [(1410,1408,1407,1416,1412),(1328,1321,1332,1321,1331),(1308,1303,1312,1304,1307)]]):
    series(x,32,22,1450,c[9:12],vals)
fx = [1720,1838,1956]
frame(1667,1108,2010,1452,0,10,2,fx,names,'命中率（%）',79)
label(1839,1077,'区域一',26)
legend(1743,1124,zip(c[9:12],combos),42)
for x,vals in zip(fx,[
    [None,(1308,1250,1360,1246,1319),(1378,1372,1372,1384,1379)],
    [None,(1319,1289,1348,1289,1319),(1387,1367,1372,1380,1409)],
    [None,(1299,1285,1288,1315,1295),(1418,1414,1424,1413,1419)]]):
    series(x,32,22,1452,c[9:12],vals)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.015,facecolor="#FFFFFF")
plt.close(fig)
