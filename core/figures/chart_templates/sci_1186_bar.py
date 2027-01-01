# -*- coding: utf-8 -*-
"""抽象节点关系和分组对比。柱高、点位和分段均为视觉估读示例。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon, Circle, FancyArrowPatch
from matplotlib.path import Path as Curve
from matplotlib.colors import to_rgb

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

W,H=3342,1595
fig=plt.figure(figsize=(W/120,H/120))
a=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.set_axis_off()
ink="#191919"
gray,orange,blue="#9d9d9d","#d4590e","#0074ba"
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    gray,orange,blue=[pal[k%len(pal)] for k in range(3)]
elif os.getenv("NMA_FIG_CMAP"):
    gray,orange,blue=plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.24,.74,.49])
rng=np.random.default_rng(8718)

def txt(x,y,s,size=29,rot=0,color=ink,ha="center",weight="normal"):
    a.text(x,y,s,fontsize=size*.6,color=color,ha=ha,va="center",rotation=rot,
           fontweight=weight,linespacing=1.07,zorder=8)
def line(x,y,u,v,w=3.3,c=ink):
    a.plot([x,u],[y,v],lw=w*.6,color=c,solid_capstyle="butt",zorder=4)
def arrow(x,y,u,v,*controls,c=ink,w=6.5,dots=False):
    points=[(x,y),*controls,(u,v)]
    path=Curve(points,[1]+([4]*3 if controls else [2]))
    a.add_patch(FancyArrowPatch(path=path,arrowstyle="-|>,head_length=3.8,head_width=1.45",
        mutation_scale=w*.6,lw=w*.6,color=c) if not dots else
        FancyArrowPatch(path=path,arrowstyle="-|>",mutation_scale=11,ls=":",lw=1.65,color=c))
def node(x,y,n,flags="",offset=54):
    txt(x,y,f"节点{n:02d}",25)
    for k,s in enumerate(flags):
        xx=x+offset+31*k
        col={"d":orange,"u":blue,"r":gray,"l":"#c4c4c4"}[s]
        a.add_patch(Circle((xx,y),13.8,color=col,lw=0))
        dx,dy={"d":(0,1),"u":(0,-1),"r":(1,0),"l":(-1,0)}[s]
        line(xx-10*dx,y-10*dy,xx+9*dx,y+9*dy,1.9,"white")
        for j in [-7,7]:
            line(xx+10*dx,y+10*dy,xx+j*dy,y+j*dx,1.9,"white")

for letter,x,y in zip("ABCDEFGHI",[22,922,1590,2258,2830,823,1131,2109,3022],[30]*5+[825]*4):
    txt(x,y,letter,59,weight="bold",color="black")
for spec in [(205,51,1,"dr",60),(205,157,2,"dr",60),(75,380,3,"r",60),(305,380,4),
             (612,51,6,"d",60),(612,157,7,"dl",60),(544,390,10),(678,390,8,"dr",59),
             (264,554,2,"dr",59),(543,525,4),(702,525,9,"dl",60),(485,666,11),(679,666,2),
             (454,755,3,"r",64),(204,841,5,"d",77),(498,841,12),(81,920,20,"r",75),
             (404,975,13),(504,1072,14,"u",77),(54,1182,17,"dr",62),(104,1325,16,"d",76),
             (265,1423,15,"r",79),(660,1423,19,"ur",68),(688,1270,18,"dr",80)]:
    node(*spec)
pale="#b0b0b0"
for x,y,s in [(421,29,"模块甲"),(348,121,"输入端"),(490,121,"输出端"),(507,185,"输入端"),(507,274,"输出端"),(820,687,"模块乙"),(289,1188,"关联\n模块")]:
    txt(x,y,s,28,color=pale)
arrow(378,99,466,99,(378,42),(453,42),c=pale,w=3)
arrow(566,185,566,273,(625,185),(625,267),c=pale,w=3)
for start,end in [(71,138),(182,249),(516,583),(594,661),(673,740),(752,819),(860,904)]:
    arrow(204,start,204,end)
for args in [(315,54,558,54),(612,71,612,138),(612,182,612,298),(161,365,257,365),
             (257,386,161,386),(306,842,443,842),(88,1020,88,939),(109,939,109,1020),
             (522,1260,607,1260),(607,1282,522,1282),(666,1293,666,1396),
             (600,1424,498,1424),(493,1424,373,1424)]:
    arrow(*args)
for x in [101,305]:
    arrow(204,259,x,363,(204,337),(x,259))
for x,b in [(545,602),(673,617)]:
    arrow(b,310,x,375,(x,310),(x,332))
arrow(305,406,204,511,(305,493),(204,398))
arrow(374,554,507,403,(436,554),(507,515))
arrow(391,643,499,527,(391,574),(443,527))
arrow(499,527,364,554,(443,527),(442,554))
for y in [403,534]:
    for x,mid in [(578,623),(645,600)]:
        arrow(611,y+57,x,y,(611,y+29),(mid,y+31))
        arrow(611,y+57,x,y+114,(611,y+84),(mid,y+83))
arrow(716,732,742,562,(768,697),(781,624))
arrow(541,755,710,734,(606,755),(658,760))
arrow(710,734,541,699,(638,777),(574,750))
arrow(644,755,541,755)
arrow(203,912,357,963,(203,992),(300,929))
for spec in [(118,1023,357,963,(185,956),(287,937)),(427,996,483,1054,(447,1010),(463,1030)),
             (504,1091,523,1153,(517,1116),(520,1134)),(524,1169,513,1258,(528,1205),(521,1236)),
             (509,1274,466,1343,(500,1297),(485,1320)),(457,1354,375,1408,(427,1381),(406,1396)),
             (195,1405,109,1341,(152,1388),(130,1363)),(85,1308,52,1197,(62,1267),(55,1234)),
             (54,1160,111,1032,(58,1117),(83,1066))]:
    arrow(*spec)
for spec in [(292,1154,429,1029,(297,1081),(355,1030)),(292,1154,487,1116,(319,1114),(393,1094)),
             (292,1226,94,1270,(251,1289),(154,1308)),(292,1226,177,1375,(289,1299),(234,1370))]:
    arrow(*spec,c=pale,dots=True)
line(17,1483,776,1483,1.8)
txt(24,1517,"↑↓  指标水平的对数变化（乙组相对甲组）",29,ha="left")
txt(19,1564,"←→  类别占比变化（乙组与甲组之差）",29,ha="left")

def shade(k,group):
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(.04+.068*k+.40*group)
    if not (os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")):
        return (["#ededed","#e3e3e3","#d8d8d8","#cccccc","#c1c1c1","#b4b4b4","#aaa","#9d9d9d"],
                ["#fae8e0","#f6d9c8","#efc4ab","#eab291","#e59d71","#df8451","#d96f36","#d4590e"])[group][k]
    return 1-(1-np.array(to_rgb([gray,orange][group])))*(.19+.115*k)
def key(x,y,n):
    mid=x+24*(n-1)+20
    txt(mid,y-106,"类别构成",29)
    line(x-2,y-77,x+n*48-6,y-77)
    for i in range(n):
        xx=x+i*48
        txt(xx+32,y-38,f"类{i}",27,45)
        a.add_patch(Rectangle((xx,y),40,40,color=shade(i,0),lw=0))
        a.add_patch(Polygon([(xx,y),(xx+40,y),(xx,y+40)],color=shade(i,1),lw=0))
for args in [(1772,142,7),(2928,141,8),(879,931,4),(2407,928,7)]:
    key(*args)

def chart(left,right,base,unit,centers,labels,signs,values,stack=False,tilt=True,ratio=False):
    ymax=1 if stack else 1.5
    line(left,base-unit*ymax,left,base)
    for k in range(3 if stack else 4):
        y=base-k*unit/2
        line(left-13,y,left,y)
        txt(left-22,y,str(k*50) if stack else f"{k*.5:.1f}",30,ha="right")
    txt(left-92,base-unit*ymax/2,"总量占比（%）" if stack else ("归一化比值" if ratio else "归一化水平"),29,90)
    for i,(x,label,(sig,sy),data) in enumerate(zip(centers,labels,signs,values)):
        line(x-21,sy,x+21,sy)
        txt(x,sy-19,sig,25 if sig=="无差异" else 29)
        line(x-39,base+87,x+39,base+87)
        txt(x-(26 if tilt else 0),base+(139 if tilt else 111),label,26,45 if tilt else 0)
        for j,col in enumerate([gray,orange]):
            xx=x+20*(2*j-1)
            txt(xx,base+43,["甲组","乙组"][j],30,90)
            if stack:
                prev=0
                for k,val in enumerate(data[j]):
                    yy=base-unit*val/100
                    if val>prev:
                        a.add_patch(Rectangle((xx-17,yy),34,(val-prev)*unit/100,fc=shade(k,j),lw=0))
                        err=rng.uniform(2,9) if base<750 else rng.uniform(2,16)
                        if val==100: err*=.67
                        line(xx,yy-err,xx,yy+err)
                    prev=val
            else:
                val=1 if not j else data[0]
                a.add_patch(Rectangle((xx-16.6,base-unit*val),33.2,unit*val,fc=col,lw=0))
                ys=np.array(data[j+1])
                a.scatter(xx+rng.uniform(-10,10,len(ys)),base-unit*ys,s=25,facecolor=col,edgecolor="white",linewidth=.65,zorder=6)
    line(left-2,base,right,base)
ns="无差异"
b=["指标01","指标02","指标03","指标05","指标12"]
d=["指标06","指标07","指标08","指标09"]
g=[f"指标{k}" for k in [13,14,15,16,17,18,19,20]]
chart(1022,1567,589,330,[1081,1187,1294,1398,1505],b,[("*",99),("**",189),(ns,159),("***",203),("***",216)],[
(.555,[1.4,1.17,1.12,1,.99,.86,.74,.72],[.99,.92,.83,.61,.55,.41,.07,.05]),
(.595,[1.03,1.12,1.13,1.1,.98,.95,.93,.78],[.9,.86,.82,.68,.62,.41,.25,.2]),
(.812,[1.13,1.11,1.08,1.05,1,.89,.88,.85],[1.22,1.11,1.09,.88,.84,.54,.48,.34]),
(.76,[1.08,1.06,1,1,.98,.97,.96,.96],[.89,.85,.78,.77,.75,.72,.68,.65]),
(.887,[1.05,1.02,1.01,1,1,.99,.97,.96],[.95,.94,.91,.9,.86,.84,.8,.8])])
chart(1681,2227,589,330,[1740,1846,1952,2058,2163],b,[("**",230),("**",237),("*",230),(ns,235),(ns,237)],[
([83,85,86,94,96,97,100],[82,82,83,93,95,98,101]),([74,76,79,91,93,94,100],[73,74,75,88,89,91,100]),
([85,85,86,102],[80,80,82,100]),([86,86,86,100],[82,83,83,100]),([49,54,61,100],[49,54,60,100])],True)
chart(2356,2784,589,330,[2414,2517,2621,2725],d,[("***",140),("***",108),("**",131),("***",172)],[
(.62,[1.28,1.14,1.01,1,.93,.91,.87,.86],[.85,.82,.73,.71,.67,.52,.35,.29]),
(.30,[1.38,1.12,1.1,1.05,1.05,1.04,.91,.36],[.52,.52,.44,.4,.22,.17,.09,.05]),
(.63,[1.31,1.13,1.07,1.05,.88,.87,.82],[.9,.8,.73,.71,.66,.53,.4,.33]),
(.51,[1.18,1.09,1.05,1.04,1.03,.92,.85,.85],[.8,.74,.6,.48,.46,.45,.29,.25])],tilt=False)
chart(2911,3339,582,329,[2968,3073,3176,3280],d,[(ns,212),("*",228),("*",216),("***",223)],[
([48,49,50,52,57,101],[54,58,60,72,103]),([55,57,58,68,70,72,100],[61,63,66,76,78,81,100]),
([71,71,79,102],[64,67,75,100]),([15,19,42,49,59,76,82,100],[22,28,48,57,65,82,88,100])],True,False)
chart(953,1057,1387,330,[1009],["指标12\n分项"],[("**",1029)],[([58,59,61,102],[66,67,69,101])],True)
chart(1239,2070,1384,330,[1294,1396,1499,1602,1704,1807,1909,2012],g,[(ns,978),("*",938),(ns,960),("*",997),("*",954),("*",971),("***",864),(ns,961)],[
(.96,[1.11,1.07,1.04,1.03,.96,.95,.95,.89],[1.14,1.12,1.07,1,1,.81,.81,.72]),
(1.125,[1.17,1.03,1.02,1,.96,.91,.9],[1.26,1.24,1.2,1.12,1.06,1.04,1.03,1.03]),
(.955,[1.19,1.1,1.03,1.03,.99,.98,.86,.81],[1.11,1.05,.93,.89,.87,.86,.81]),
(.875,[1.08,1.05,1.01,.99,.98,.96,.95],[1.08,.99,.93,.89,.79,.79,.74]),
(.865,[1.21,1.05,1,.99,.98,.96,.92,.88],[1.07,1.04,.93,.9,.81,.78,.72,.67]),
(.935,[1.16,1.06,1.01,1,.96,.94,.93,.93],[.99,.98,.95,.93,.92,.91,.9,.89]),
(1.28,[1.2,1.06,1.02,1,.97,.92,.92,.9],[1.49,1.4,1.4,1.27,1.24,1.23,1.13,1.11]),
(1.08,[1.19,1.08,1.06,.96,.95,.95,.95,.86],[1.2,1.18,1.12,1.07,1.06,1.05,1.02,.98])])
chart(2172,3006,1384,330,[2208+20+103*i for i in range(8)],g,[(ns,1028),(ns,1020),("**",1021),(ns,1034),("***",1021),("**",1034),("*",1035),("**",1034)],[
([31,36,59,69,85,93,100],[28,33,58,67,84,93,100]),([29,44,61,71,87,92,100],[27,43,62,72,86,92,100]),
([49,52,70,80,100],[38,45,64,76,100]),([58,61,74,86,100],[58,61,74,85,100]),
([38,42,72,86,100],[37,41,68,82,100]),([44,46,64,72,89,100],[41,43,61,69,87,100]),
([69,78,83,92,100],[68,77,82,91,100]),([44,48,65,84,100],[42,47,63,81,100])],True)
chart(3123,3342,1382,320,[3181,3284],["指标12\n比值","指标13\n比值"],[("***",936),("*",961)],[
(1.175,[1.04,1.03,1.02,1.01,.99,.98,.97,.95],[1.32,1.29,1.18,1.1,1.08,1.07,1.06]),
(1.11,[1.09,1.08,1.04,1.03,.99,.97,.93,.91],[1.24,1.22,1.13,1.11,1.07,1.04,1.03])],ratio=True)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)



