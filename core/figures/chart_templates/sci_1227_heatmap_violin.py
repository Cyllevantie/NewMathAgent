# -*- coding: utf-8 -*-
"""各组的轮廓、点位和统计量均为对示意图的目测估值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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
plt.rcParams["savefig.pad_inches"] = 0
ink, red, blue, gray = "#211d1e","#f61519","#6599d0","#9fa1a4"
blues, greens = [LinearSegmentedColormap.from_list(str(i),seq) for i,seq in enumerate([
    ["#f8fafd","#c6deee","#82bada","#468cba","#205c91","#183664"],
    ["#9dd28c","#65bf60","#3e9d43","#248441","#0b6133"]])]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    red,blue,gray,ink=[pal[i%len(pal)] for i in (0,1,2,3)]
    blues,greens=[LinearSegmentedColormap.from_list(str(i),["white",c,ink]) for i,c in enumerate([blue,gray])]
if os.getenv("NMA_FIG_CMAP"):
    blues=greens=plt.get_cmap(os.environ["NMA_FIG_CMAP"])

fig=plt.figure(figsize=(2100/144,2014/144))
ax=fig.add_axes([0,0,1,1],xlim=(0,2100),ylim=(2014,0))
ax.axis("off")
def line(x,y,X,Y,w=4,c=ink,z=3):
    ax.plot([x,X],[y,Y],lw=w/2,color=c,solid_capstyle="butt",zorder=z)
def rect(x,y,w,h,c=ink,lw=2):
    ax.add_patch(plt.Rectangle((x,y),w,h,ec=c,fc="none",lw=lw/2,zorder=2))
def txt(x,y,s,f=40,r=0,a="center",bold=False):
    ax.text(x,y,s,fontsize=f/2,ha=a,va="center",rotation=r,color=ink,
            fontweight="bold" if bold else "normal",linespacing=1.18,zorder=8)
for s,x,y in zip("ABCDEFGH",[36,799,1250,1668,798,1547,800,1470],[38,114,114,114,570,570,1261,1261]):
    txt(x,y,s,53,bold=True)
txt(210,64,"单项采样",40)
txt(554,64,"批量采样",40)
txt(1430,55,"目标组后续检测与信号分布分析",42)
txt(119,123,"条件",39)
for l,h,s in [(204,341,"常规"),(368,472,"变更"),(491,725,"常规")]:
    txt((l+h)/2,123,s)
    line(l,152,h,152,6)
for x,s in zip([241,297,416,542,660],["整体样本","分组一","整体样本","整体样本","分组一"]):
    txt(x,260 if s=="整体样本" else 293,s,38,90)
rect(202,361,139,1427)
rect(360,366,380,1422)
for j in range(1,18):
    line(360,365+79.1*j,740,365+79.1*j,3)
# 左矩阵按行依次给出两列的标准化中位数、分布峰位和起始高度。
left=[
(0,.34,.59,.51,366,372),(.35,.77,.54,.36,445,445),(.01,.31,.28,.37,528,524),
(.01,.02,.50,.54,627,603),(0,.02,.30,.52,695,682),(.02,0,.54,.36,763,761),
(.50,.76,.38,.36,843,840),(0,0,.72,.32,933,919),(.91,.99,.26,.29,1003,999),
(.85,.75,.38,.34,1077,1085),(.97,.78,.36,.43,1156,1166),(.24,0,.55,.43,1235,1249),
(0,.01,.59,.40,1314,1330),(0,.01,.47,.52,1393,1393),(0,0,.42,.54,1472,1492),
(.61,.49,.57,.42,1550,1569),(.01,0,.32,.47,1629,1629),(0,0,.45,.5,1708,1780)]
# 右矩阵的每项为中心位置、半高、半宽、标准化均值。
right=[
[(435,5,51,.51),(414,17,14,.57),(386,18,15,.50)],
[(498,21,23,.52),(470,18,27,.67),(458,9,51,.73)],
[(584,16,51,.47),(566,25,32,.64),(551,24,34,.77)],
[(659,17,37,.27),(658,19,29,.31),(619,11,51,.66)],
[(744,10,44,.50),(747,11,50,.55),(708,20,27,.82)],
[(808,18,43,.44),(807,30,25,.47),(781,15,51,.60)],
[(897,12,51,.53),(892,23,25,.57),(862,19,33,.68)],
[(971,6,51,.59),(973,22,15,.58),(947,21,15,.68)],
[(1060,5,51,.94),(1059,14,16,.71),(1027,22,11,.84)],
[(1102,17,38,.94),(1104,13,51,.94),(1131,23,29,.81)],
[(1190,27,30,.72),(1185,15,51,.76),(1215,18,44,.66)],
[(1263,21,13,.73),(1260,11,25,.74),(1302,5,51,.82)],
[(1343,25,10,.58),(1345,5,51,.56),(1368,19,13,.38)],
[(1412,9,48,.23),(1405,9,51,.27),(1440,26,18,.06)],
[(1494,5,51,.48),(1493,17,14,.41),(1524,20,11,.08)],
[(1573,12,44,.94),(1574,20,27,.91),(1614,10,51,.75)],
[(1651,16,33,.53),(1651,11,51,.51),(1678,26,18,.24)],
[(1743,28,15,.81),(1754,30,14,.74),(1777,9,51,.72)]]
t=np.linspace(0,1,90)
def violin(x,y,w,c,edge,lw):
    ax.fill_betweenx(y,x-w,x+w,color=c,edgecolor=edge,linewidth=lw/2,zorder=4)
for i,(row,stats) in enumerate(zip(left,right)):
    txt(171,402+79*i,f"指标{i+1:02}",37,0,"right")
    for k,x in enumerate((238,304)):
        val,p,start=row[k],row[k+2],row[k+4]
        end=439+79*i
        if start>=end-5:
            line(x-27,end,x+27,end,3,gray)
            continue
        power=min(1,val*1.6+.08)
        if val<.05:
            power=[[.34,.1],[.32,.1],[.23,.08],[.02,.07],[.01,.04],[.10,.25],[0,0],[.01,.04],
                   [0,0],[0,0],[0,0],[0,.35],[.06,.02],[.27,.12],[.16,.04],[0,0],[.12,.03],[.04,.01]][i][k]
        w=power*np.exp(-.5*((t-p)/(.17+.07*power))**2)
        w+=max(0,1-val*1.7)*np.exp(-.5*((1-t)/(.052+.05*power))**2)
        w+=.04+.18*(val>.47 and val<.81)*np.exp(-((t-1)/.13)**2)
        violin(x,start+t*(end-start),27*w/w.max(),blues(float(val)),plt.cm.Greys(.48+.30*val),3)
    for j,(y,h,w,v) in enumerate(stats):
        u=t*2-1
        peak=.19*np.sin(i*2.7+4*j)
        a=(1-abs(u)**1.6)**1.15*np.exp(-1.36*(u-peak)**2)
        violin([420,543,666][j],y+h*u,w*(.06+.94*a/a.max()),greens(v),ink,4)
for x,w,cmap,s,ticks in [(71,254,blues,"中位数",[(0,0),(.715,2)]),(379,351,greens,"平均值",[(0,3),(1/3,6),(2/3,9),(1,12)])]:
    txt(x+w/2,1855,s+"\n信号强度",39)
    a=np.linspace(0,1,257)
    ax.pcolormesh(x+a*w,[1918,1954],a[None,:-1],cmap=cmap,shading="flat")
    rect(x,1918,w,36,ink,5)
    for pos,num in ticks:
        xx=x+w*pos
        line(xx,1954,xx,1965)
        txt(xx,1981,str(num),33)

def axes(x,end,b,step,label,offset=115):
    line(x,b,x,b-338)
    line(x-24,b,end,b)
    for i in range(1+round(335/step[0])):
        y=b-i*step[0]
        line(x-24,y,x,y)
        txt(x-30,y,str(i*step[1]),41,0,"right")
    txt(x-offset,b-171,label,33,90)
def mark(x,y,c,open_):
    ax.scatter(x,y,s=76 if open_ else 65,facecolor="white" if open_ else c,ec=c,lw=2 if open_ else 1,zorder=6)
def stat(x,b,scale,w,mean,err,pts,c,open_=False):
    y=b-scale*mean
    rect(x-w/2,y,w,b-y,c,4)
    line(x,y-err*scale,x,y+err*scale,4,c)
    for sign in (-1,1):
        line(x-w*.28,y+sign*err*scale,x+w*.28,y+sign*err*scale,4,c)
    for off,v in pts:
        mark(x+off,b-v*scale,c,open_)
def stars(x,X,y,n):
    line(x,y,X,y,6)
    txt((x+X)/2,y-8,"*"*n,36)
for x,title,lo,hi,m,e in [
(979,"指标01",[1.3,2.5,1.8,2.3,1.2,1.7],[26.8,19.5,18.4,10.6,9.5,7.3],15,7.5),
(1394,"指标03",[1,2.8,2.6,5.1,1.3,3.5],[23.5,18.9,16.1,10.9,9.9,8.8],14.3,5.8),
(1827,"指标04",[1.9,2.9,2.1,2.1,3.2,1.4],[24,20.4,17.8,16.9,13,7],16.2,5.9)]:
    axes(x,x+226,466,(111.5,10),title+"高值占比（%）",116)
    for dx in (59,163):
        line(x+dx,466,x+dx,490)
    stat(x+59,466,11.15,76,np.mean(lo),np.std(lo),zip([-34,-34,0,0,34,34] if x==1394 else np.linspace(-34,34,6),lo),ink)
    offsets={979:[0,-17,17,-17,17,0],1394:[0,0,0,-17,17,-17],1827:[0,0,17,-17,0,0]}
    stat(x+163,466,11.15,76,m,e,zip(offsets[x],hi),red,True)
    stars(x+59,x+163,132,2)
axes(972,1542,944,(67,20),"指标01高值占比（%）",129)
axes(1686,2079,944,(67,10),"指标01高值占比（%）",112)
for i,(x,m,e,lo,hi,label) in enumerate([
(1059,27,7,[4.7,5.8,5.5,5.9,4.4],[34,21,31,24,33],"常规条件\n未启动"),
(1255,61,12.5,[7,11.5,19,9,10.5],[63,50,81.5,67,52],"常规条件\n联合刺激"),
(1451,7,2.8,[1.8,2.3,1.8,1.9,1.7],[9.8,4.4,7.8,5.6,7],"变更条件三天\n恢复常规"),
(1778,18,8,[4,5,4.2,5,4.1],[16,8.5,23,31,11],"对照组（无输入）"),
(1984,36.5,19,[4.3,5,4.6,4.1,4],[23,36,48,26,78],"处理组（有输入）")]):
    line(x,944,x,968)
    stat(x-40,944,3.35,59,np.mean(lo),np.std(lo),zip(np.linspace(-24,24,5),lo),ink)
    off=[[-25,-13,0,12,25],[-25,-25,0,25,25],[-25,-25,-8,8,25],[-27,-27,0,0,27],[-27,-13,0,0,0]][i]
    dots=list(zip(off,hi))
    if i==3: dots.extend([(-13,23),(14,23)])
    if i==4: dots.extend([(13,35),(27,26)])
    stat(x+41,944,3.35,62,m,e,dots,red,True)
    txt(x-80,1085 if i<3 else 1104,label,39 if i<3 else 35,45)
for a in [(1019,1097,796,3),(1103,1494,549,3),(1106,1285,582,3),(1312,1491,580,3),(1215,1417,611,1),(1214,1293,647,3),(1737,1815,808,1),(1821,2023,608,2),(1944,2023,656,3)]:
    stars(*a)

# 分层信号分布，以各峰中心、宽度和幅度生成曲线。
txt(884,1488,"配比 1∶8，初始组\n全部样本接受刺激",38,90)
rect(1106,1292,334,446)
xs=np.linspace(1107,1439,1000)
for j,(s,c,peaks,amps) in enumerate([
    ("参照组",blue,[1206,1237,1270,1299,1333,1368],[15,78,140,146,76,40]),
    ("对照组","#000000",[1219,1244,1272,1302,1334,1368],[6,21,78,109,130,106]),
    ("处理组",red,[1214,1242,1276,1306,1338,1373],[3,49,134,142,94,59]),
    ("初始组",gray,[1211,1240,1271,1300,1334,1366],[25,106,155,147,74,27])]):
    b=1471+89*j
    txt(1096,b-19,s,40,0,"right")
    h=np.zeros_like(xs)
    for k,(loc,amp) in enumerate(zip(peaks,amps)):
        u=(xs-loc)/[7.5,6.5,7.2,7.6,7,6.5][k]
        h+=amp*(.72*np.exp(-u*u/2)+.28*np.exp(-abs(u)**1.31))
    h*=1+.016*np.sin(xs*.63)+.008*np.sin(xs*1.57)
    ax.fill_between(xs,b,b-h,color=c,lw=0,zorder=3+j*.4)
    ax.plot(xs,b-h,color="black",lw=.94,zorder=3.2+j*.4)
for j in range(3):
    for k in range(1,10):
        x=1107+111*(j+np.log10(k))
        line(x,1738,x,1749 if k==1 else 1743,2)
for i,x in enumerate([1124,1227,1340,1429]):
    txt(x,1761,"$10^{%s}$"%(3+i),17)
ax.arrow(1096,1794,62,0,width=4,head_width=37,head_length=33,overhang=.23,length_includes_head=True,color="black")
txt(1306,1794,"示踪信号强度",37)
axes(1691,2028,1659,(67,20),"初始组响应占比\n次数 > 1（%）",152)
txt(1950,1302,"批量参照\n分组",39)
for yy in range(1344,1659,106):
    line(1854,yy,1854,min(yy+54,1659),3)
for j,(x,c,m,e,s,pts) in enumerate([
    (1732,gray,83,3,"初始组",[(-14,87),(-14,81),(-7,75),(0,90),(0,85),(7,83),(7,80),(14,85),(21,84),(-7,84)]),
    (1804,red,62,14,"处理组",[(-21,69),(0,75),(0,65),(21,68),(0,38)]),
    (1913,ink,40,23,"参照一",[(-22,68),(-22,63),(-22,4),(-22,12),(-7,67),(-7,60),(-7,47),(-7,30),(-7,8),(0,38),(0,19),(7,65),(7,58),(7,47),(7,30),(7,7),(21,71),(21,63),(21,51),(21,8)]),
    (1985,blue,69,7,"参照二",[(-21,72),(-7,77),(-7,71),(-7,66),(0,53),(7,74),(7,68),(7,62),(21,77),(21,70)])]):
    line(x,1659,x,1683)
    stat(x,1659,3.35,54,m,e,pts,c,j==1)
    txt(x-34,1742,s,28,57)
    if j: txt(x,1380,"***",40)
txt(1538,1952,"编号 223–233 联合检测结果",39,0,"right")
for x,c,s in [(1567,ink,"阴性"),(1707,red,"阳性")]:
    mark(x,1954,c,c==red)
    txt(x+22,1952,s,38,0,"left")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)


