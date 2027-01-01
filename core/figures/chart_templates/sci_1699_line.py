# -*- coding: utf-8 -*-
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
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

def resolve_colors():
    base = ["#C5A12C","#D36B0C","#B63D3B","#57852E","#3F929B","#2A66A0","#9D467E","#C7C51D","#BB9F7F","#707070","#767685"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.04,.96,len(base)))
    return base

colors = resolve_colors()
platforms = ["平台一","平台二","平台三","平台四"]
metrics = ["F1","召回率","精确率"]
fig = plt.figure(figsize=(16,15.16))
canvas = fig.add_axes([0,0,1,1])
canvas.set(xlim=(0,1600),ylim=(1516,0))
canvas.axis("off")
ink = "#141414"

def label(x,y,s,size=18,angle=0,align="center",bold=False):
    canvas.text(x,y,s,fontsize=size*.72,ha=align,va="center",rotation=angle,
                color=ink,weight="bold" if bold else "normal",zorder=8)

def line(xs,ys,color=ink,width=1.5,dashed=False,z=3):
    canvas.plot(xs,ys,color=color,lw=width*.72,ls=(0,(3.8,1.8)) if dashed else "-",
                solid_capstyle="butt",zorder=z)

def rect(x,y,w,h,fill,edge="none",z=1):
    canvas.add_patch(Rectangle((x,y),w,h,fc=fill,ec=edge,lw=1,zorder=z))

def point(x,y,i,shape,size=14,hollow=False,z=5):
    canvas.plot(x,y,marker=shape,ms=.72*size,mec=colors[i],mfc="none" if hollow else colors[i],
                mew=2.15 if hollow else .5,zorder=z)

def axes(x,b,w,h,metric="",zero=0,tick=6):
    bottom = b
    b -= (15 if h==150 else 8) if zero else 0
    line([x,x,x+w],[bottom-h*(1.21 if zero else 1.11),bottom,bottom])
    for n in range(0 if zero else 1,6):
        yy = b-h*n/5
        line([x,x+tick],[yy,yy])
        label(x-11,yy,f"{n/5:g}",14.5 if h<=78 else 17,align="right")
    line([x,x+w],[b-h/2]*2,dashed=True)
    if metric:
        label(x-60,b-h*.55,metric,18,90)

for x,y,t in [(0,15,"A"),(1126,15,"B"),(0,588,"C"),(0,1076,"D")]:
    label(x,y,t,33,align="left",bold=True)

# A. 按平台、指标、采样倍率排列，各列为同平台的不同方法。数值均为读图估计。
bars = [
    [[[.06,.24,.21],[.14,.35,.42],[.23,.47,.54],[.31,.51,.55],[.37,.50,.50]],
     [[.03,.16,.12],[.08,.27,.28],[.15,.39,.39],[.23,.45,.44],[.30,.50,.44]],
     [[.49,.52,.92],[.52,.55,.91],[.45,.58,.85],[.45,.60,.76],[.48,.51,.60]]],
    [[[.39,.39,.36,.51],[.47,.48,.50,.60],[.54,.56,.57,.65],[.56,.57,.63,.66]],
     [[.36,.36,.25,.41],[.50,.50,.39,.55],[.59,.60,.49,.64],[.64,.65,.56,.69]],
     [[.41,.43,.65,.65],[.46,.49,.70,.66],[.47,.51,.72,.67],[.48,.50,.73,.64]]],
    [[[.36,.36,.27,.30],[.42,.43,.45,.45],[.42,.42,.50,.52],[.42,.43,.58,.59]],
     [[.40,.40,.18,.19],[.57,.57,.36,.34],[.64,.63,.44,.42],[.72,.72,.54,.50]],
     [[.32,.32,.51,.59],[.34,.34,.60,.69],[.31,.32,.61,.68],[.30,.31,.63,.69]]],
    [[[.78,.79]],[[.83,.71]],[[.74,.90]]]
]
for k,x in enumerate([103,402,702,1001]):
    label([223,523,823,1025][k],36,platforms[k],22)
    for r,b in enumerate([153.5,291.5,429.5]):
        axes(x,b,242 if k<3 else 72,78,metrics[r] if k==0 else "")
        for j,row in enumerate(bars[k][r]):
            mid = x+([28,32,32,34][k])+j*[46.25,58,58,0][k]
            width = [11.6,11.55,11.55,13.5][k]
            for i,value in enumerate(row):
                left = mid+(i-len(row)/2)*width
                rect(left,b-value*78,width,value*78,colors[[0,3,3,7][k]+i])
                if k==3 and i:
                    line([left+5,left+9],[b-value*78]*2,width=1)
            if k<3:
                mult = ([50,100,200,300,432] if k==0 else [30,60,90,104 if k==1 else 112])[j]
                label(mid,b+17,str(mult)+"×",17.5)
for i,x in enumerate([183,304,422,543,661,780,899,1018,1137,1256]):
    rect(x,525,18,13.5,colors[i])
    label(x+27,530,f"方法{i+1:02d}" if i<9 else "综合结果集",18,align="left")

# B. 每个平台由 2 至 4 个方法组成；按同一组观测值计算四分位数。
samples = [
    [[[.25,.55,.60],[.55,.58,.57,.65],[.50,.57,.53,.49],[.85,.85]],
     [[.06,.46,.46],[.55,.51,.41,.59],[.60,.60,.38,.37],[.87,.80]],
     [[.50,.71,.94],[.61,.65,.83,.73],[.52,.54,.78,.75],[.84,.90]]],
    [[[.05,.13,.21],[.27,.24,.31,.35],[.15,.14,.18,.23],[.46,.37]],
     [[.02,.15,.15],[.40,.41,.29,.35],[.40,.40,.21,.18],[.61,.26]],
     [[.17,.15,.34],[.17,.18,.31,.35],[.09,.09,.16,.34],[.39,.69]]]
]
rng = np.random.default_rng(8853)
for k,x in enumerate([1199,1404]):
    label(x+84,33,["151 位唯一匹配","非唯一匹配"][k],21)
    for r,b in enumerate([172.5,296.5,420]):
        axes(x,b,171,94,metrics[r] if not k else "")
        for j,vs in enumerate(samples[k][r]):
            mid = x+27.5+j*40
            for i,v in enumerate(vs):
                point(mid+rng.uniform(-8,8),b-v*94,[0,3,3,7][j]+i,"o",9.5,z=2)
            lo,q1,med,q3,hi = b-94*np.percentile(vs,[0,25,50,75,100])
            for end,q in [(lo,q1),(hi,q3)]:
                line([mid,mid],[end,q])
                line([mid-8,mid+8],[end,end])
            rect(mid-14,q3,28,q1-q3,"none",ink,4)
            line([mid-14,mid+14],[med]*2,z=5)
            if r==2:
                label(mid-18,465,platforms[j],14,45)

# C. 每列按方法序号给出召回率、精确率、F1；最后两项为综合和交集结果。
records = [
 [( .15,.44,.22),(.39,.58,.47),(.39,.84,.54),(.49,.46,.47),(.50,.48,.49),(.39,.70,.51),(.55,.66,.60),(.56,.34,.42),(.56,.34,.42),(.35,.59,.44),(.34,.69,.45),(.82,.73,.78),(.70,.89,.79),(.63,.92,.76),(.30,1,.46)],
 [(.28,.40,.33),(.58,.72,.64),(.86,.81,.83),(.92,.38,.53),(.91,.35,.50),(.91,.63,.75),(.95,.74,.83),(.96,.33,.49),(.95,.33,.49),(.86,.58,.69),(.82,.69,.75),(.91,.72,.80),None,(.99,.97,.98),(.82,1,.90)],
 [(.24,.42,.30),(.66,.56,.61),(.73,.89,.80),(.80,.61,.69),(.81,.69,.75),(.80,.74,.77),(.81,.72,.76),(.87,.47,.60),(.88,.53,.66),(.73,.83,.78),(.71,.67,.69),(.89,.87,.88),None,(.93,.90,.92),(.59,1,.73)],
 [(.16,.48,.24),(.43,.22,.29),(.32,.87,.47),(.43,.59,.50),(.47,.60,.53),(.22,1,.36),(.45,.53,.49),(.54,.23,.33),(.54,.32,.40),(.18,.11,.14),(.11,0,0),(.86,.88,.87),None,(.62,.87,.72),(.14,1,.24)],
 [(.07,0,.10),(.18,0,0),(.10,0,0),(.22,.22,.22),(.23,.14,.18),(.08,0,0),(.08,0,0),(.27,.17,.21),(.27,.02,.04),(.04,0,0),(.31,.01,.01),(.73,.59,.65),None,(.35,0,0),(.04,0,0)]
]
shapes = ["^"]*3+["s"]*4+["o"]*4+["*","*","D","X"]
indices = list(range(7))+[3,4,5,6,7,8,10,10]
for k,x in enumerate([109,384.5,660,935,1210.5]):
    label(x+109,593,["全部","占比 > 5%","3% < 占比 ≤ 5%","1% < 占比 ≤ 3%","0% < 占比 ≤ 1%"][k],21)
    if k==4:
        rect(x,791,217,17,"#FCF2A6")
    axes(x,813.5,218,150,"精确率" if k==0 else "",True,3)
    for n in range(6):
        xx = x+18+36.3*n
        line([xx]*2,[810,813.5])
        label(xx,830,f"{n/5:g}")
    label(x+109,860,"召回率")
    line([x+109]*2,[633,813.5],dashed=True)
    for offset,width in [(9,42),(100,56),(179,30)]:
        rect(x+offset,899,width,90,"#EDEDED")
    axes(x,989,218,75,"F1" if k==0 else "",True,3)
    label(x+109,1007,"平台/方法")
    for i,item in enumerate(records[k]):
        if item is None:
            continue
        rec,prec,f1 = item
        point(x+18+181.5*rec,798-150*prec,indices[i],shapes[i],14.5,True)
        point(x+16+(13.1 if k==0 else 14.05)*(i-int(k>0 and i>12)),981-75*f1,indices[i],shapes[i],10.3,True)
label(1516,679,"评测平台",19)
for j,(mark,yy,name) in enumerate(zip(["^","s","o","*","D","X"],[736,771,807,847,894,943],platforms+["综合结果集","简单交集"])):
    canvas.plot(1476,yy,marker=mark,ms=[16,12,15,18,13,17][j],mfc="none",mec=ink,mew=1.1)
    label(1503,yy,name,17,align="left")

# D. 三个区间内各方法的指标变化。
trends = [
 [[(.42,.47,.53),(.45,.60,.56)],[(.10,.17,.165),(.39,.38,.40),(.35,.44,.39)],[(.46,.61,.79),(.67,.93,1)]],
 [[(.71,.85,.90),(.60,.72,.78)]],
 [[(.40,.44,.50),(.41,.46,.51),(.54,.47,.50),(.63,.55,.62)],[(.59,.52,.42),(.60,.48,.41),(.44,.36,.36),(.61,.54,.49)],[(.42,.41,.65),(.42,.45,.70),(.70,.60,.85),(.65,.55,.85)]],
 [[(.38,.41,.52),(.38,.42,.51),(.49,.42,.45),(.50,.40,.45)],[(.61,.57,.51),(.62,.56,.52),(.40,.34,.33),(.39,.31,.30)],[(.28,.32,.51),(.28,.34,.52),(.61,.49,.72),(.70,.57,.87)]]
]
for k,(start,b,title_x,title_y,pid) in enumerate([(111.5,1259.5,442,1081,0),(918,1272,997,1081,3),(116,1491,442,1317,1),(916.5,1485,1253,1317,2)]):
    label(title_x,title_y,platforms[pid],22)
    for j,rows in enumerate(trends[k]):
        x = start+257.4*j
        axes(x,b,167,139,metrics[j if k!=1 else 1],tick=3)
        xs = x+19+64*np.arange(3)
        for xx,name in zip(xs,["1千以下","1–5千","5千以上"]):
            line([xx,xx],[b,b-6])
            label(xx,min(b+17,1504),name,15)
        for i,values in enumerate(rows):
            c = [3-len(rows),7,3,3][k]+i
            ys = b-139*np.array(values)
            line(xs,ys,colors[c],2.5,z=4)
            for xx,yy in zip(xs,ys):
                point(xx,yy,c,["^","*","s","o"][k],[13,15,12,12][k],k==1)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

