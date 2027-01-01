# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    colors = ["#5b996b","#603762","#f47512","#d60b49","#60afff","#950000","#ff7053","#009192"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(8)]
    if name := os.environ.get("NMA_FIG_CMAP", "").strip():
        colors[5:] = plt.get_cmap(name)([.1,.58,.86])
    return colors

# 按参考图的横向采样位置分组，每列记录同组点的纵向读数，绘图时换算为轴单位。
points = [
    [
        {282:[553,559,610],311:[545,556,598],518.5:[254,343,424],521:[501,588,766],538.5:[550,561]},
        {215:[532,664],234.5:[586,624],244:[371,433,484],254:[535,668],514:[299,382,454]},
        {249:[497,515,591],280:[508,623],369:[565,570,599],374:[487,510],496.5:[403,428,457],512:[543],612:[418,467,472]},
        {273:[535,591],353:[439,512],371.5:[496,652,693],447:[572,631,641],503:[500,546,579],642:[406,568,615],682:[467],716:[188,221,570]},
        {322.5:[577,581],362:[506],672:[266,311,494]}
    ],[
        {1126:[488,555,588],1154:[459,478],1360:[351,427,494],1362:[470,657],1380:[454,505]},
        {1059:[460,717],1078.5:[445,768],1088:[370,502],1097.5:[457,553,637],1356:[286,365,502]},
        {1093:[452,547,572],1124:[411,539],1211.5:[535,547],1216.5:[397,413],1338:[420,426,450],1354:[514],1453:[387,437,475]},
        {1116.5:[483,540,598],1196:[384,511],1214:[481,513,525],1289:[527,542,561],1345:[399,478,529],1483:[372,480],1522:[397],1555.5:[247,314,580]},
        {1166:[615,647],1205:[522],1512:[190,325,534]}
    ],[
        {249:[1393,1470,1592],268:[1495,1532,1759],282:[1581,1714],289.5:[1399,1469,1500],311:[1759],376:[1250,1275,1287],518.5:[1326,1374,1382],521:[1629,1631,1685],538.5:[1523,1590,1759]},
        {215:[1524,1563,1591],234.5:[1761],244:[1400,1440,1521],246.5:[1605,1692],254:[1591,1604,1676,1761],270.5:[1259,1511,1592,1638],275:[1584,1613],280:[1420,1591],305:[1761],320:[1406,1507,1510],413:[1533,1536,1596,1630],481:[1497,1525,1761],514:[1289,1324,1385]},
        {249:[1540,1546,1599],280:[1577,1581],360:[1336,1389,1445],369:[1759],374:[1533,1620,1759],410.5:[1472,1510,1582],417.5:[1444,1502,1759],460.5:[1537,1587,1759],496:[1498,1548,1759],503:[1468,1491],512:[1476,1524,1556],612:[1481,1525,1557]},
        {273:[1535,1758],275:[1556,1759],353:[1496,1547,1759],371.5:[1536,1564,1573],447:[1459,1495,1567],503:[1519,1527,1571],642:[1494,1533,1759],682:[1471,1538,1563],716:[1324,1411,1759]},
        {217.5:[1538,1560,1592],288:[1540,1545,1759],322.5:[1759],362:[1759],447.5:[1504,1534,1550],627:[1759],672:[1291,1342,1501]}
    ]
]
# 回归线与置信区间上下缘的采样锚点。
fits = [
    ([215,260,315,370,430,480,530,605,665,716],
     [572,559,545,530,513,497,483,461,442,427],
     [517,505,488,468,450,434,418,384,363,344],
     [632,615,592,574,555,544,535,517,507,498]),
    ([1059,1125,1160,1185,1210,1250,1300,1340,1380,1400,1470,1556],
     [550,530,518,510,502,488,473,459,446,439,416,386],
     [483,441,437,424,422,406,395,380,366,356,329,293],
     [618,592,581,572,564,548,536,523,509,502,489,465]),
    ([215,270,330,385,430,485,555,610,650,716],
     [1562,1551,1539,1527,1518,1507,1492,1481,1470,1456],
     [1498,1493,1484,1477,1466,1452,1429,1414,1400,1380],
     [1635,1619,1600,1588,1578,1569,1551,1546,1540,1531])
]
W,H = 1665,1943
scale = 0.6
colors = _resolve_colors()
fig = plt.figure(figsize=(W/120,H/120),dpi=120)
def label(x,y,s,size=26,**kwargs):
    fig.text(x/W,1-y/H,s,fontsize=size*scale,ha=kwargs.pop("ha","center"),va="center",**kwargs)

markers = ["o","v","D","^","s"]
diam = [17,23,15.4,23,15.2]
label(406,16,"区域")
for j,(x,name) in enumerate(zip([491,644,849,1018,1227],["西北区域","西部区域","中部区域","东部区域","北部区域"])):
    fig.add_artist(plt.Line2D([x/W],[1-15/H],transform=fig.transFigure,marker=markers[j],
        ms=diam[j]*scale*1.18,mfc="white",mec=colors[j],mew=1.84,ls="none"))
    label(x+24,16,name,ha="left")

ys = [([0,-2,-4,-6,-8],210.5,-65.75),([0,-4,-8],308,-44.45),([12,10,8,6],2142,-82.35),([],0,-1)]
titles = ["标准化通道甲输出潜力\nln(单位质量每小时输出量)","标准化 ln(通道甲与通道乙的输出比值)","标准化信号丰度\nln(单位质量信号计数)","任意纵轴刻度"]
for i,(ticks,origin,step) in enumerate(ys):
    left,right = ((125,825.5),(969.6,1664))[i%2]
    top = (161,1125.2)[i//2]
    bottom = top + 634
    mid = (left+right)/2
    ax = fig.add_axes([left/W,1-bottom/H,(right-left)/W,634/H])
    def X(v):
        return (np.asarray(v)-mid)*4.4/(right-left)
    def Y(v):
        return (np.asarray(v)-origin)/step
    ax.set(xlim=(-2.2,2.2),ylim=(Y(bottom),Y(top)),xticks=np.arange(-2,3),yticks=ticks)
    ax.tick_params(length=5.7,width=.8,pad=4.2,labelsize=13.2)
    for side in ax.spines.values():
        side.set_linewidth(.8)
    label(mid,top-78,"温度 (°C)")
    for n in range(6):
        pos = left+21.5+n*(right-left)*.162
        ax.plot([X(pos)]*2,[Y(top),Y(top-9.5)],color="k",lw=.8,clip_on=False)
        label(pos,top-31,str(n*5),22)
    label(mid,bottom+69,"中心化温度")
    label(mid,bottom+143,r"$\left(\dfrac{1}{kT_{\mathrm{c}}}-\dfrac{1}{kT}\ (\mathrm{eV}^{-1})\right)$",29)
    label([31,877,31,943][i],top+317,titles[i],25,rotation=90,linespacing=1.25)
    label([15,882][i%2],top-92,"abcd"[i],38,fontfamily="DejaVu Sans",weight="bold")
    if i == 3:
        label(1017,1155,"增长倍数",ha="left")
        x = np.linspace(-2,2,301)
        for j,(r,height,title) in enumerate(zip([1.15,.73,.41],[474,195,88],
                ["通道甲与通道乙的输出比值增加 52 倍","通道甲输出潜力增加 12 倍","信号丰度增加 4.1 倍"])):
            y = height*np.expm1(r*(x+2))/np.expm1(r*4)
            ax.plot(x,Y(1730.5-y),lw=2.3,color=colors[j+5],solid_capstyle="butt")
            row = [1202,1249,1293][j]
            ax.plot(X([986,1010]),Y([row,row]),color=colors[j+5],lw=2.45,solid_capstyle="butt")
            label(1024,row,title,25,ha="left")
        continue
    for j,columns in enumerate(points[i]):
        x,y = zip(*[(u,v) for u,values in columns.items() for v in values])
        ax.scatter(X(x),Y(y),marker=markers[j],s=(diam[j]*scale)**2,facecolors="white",
                   edgecolors=colors[j],linewidths=1.85,zorder=2)
    u,line,upper,lower = fits[i]
    ax.fill_between(X(u),Y(upper),Y(lower),color="#c4c4c4",alpha=.24,lw=0,zorder=3)
    ax.plot(X(u),Y(line),lw=4.3,color="black",solid_capstyle="butt",zorder=4)
    metric = [r"$\overline{E_{\mathrm{P}}}$ = 0.73 (0.31–1.13) eV",
              r"$\overline{E_{\mathrm{R}}}$ = 1.15 (0.55–1.73) eV",
              r"$\overline{E_{\mathrm{A}}}$ = 0.41 (0.05–0.77) eV"][i]
    label([172,1017,156][i],[211,219,1180][i],metric,26,ha="left")

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches=fig.bbox_inches,facecolor="#FFFFFF")
plt.close(fig)
