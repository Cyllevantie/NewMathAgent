# -*- coding: utf-8 -*-
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon, FancyBboxPatch, PathPatch
from matplotlib.path import Path as Curve
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],
                     "axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
def colors():
    base = ["#048492","#d38808","#852f7a","#20387d","#fddd04","#a0a3b4","#afd0e8","#727070",
            "#dcded2","#fff0b5","#ffecb9","#ffe073","#ffdf66","#f9c776",
            "#559da3","#ac628f","#7e9a47","#467ca9","#d8e3ed","#02467f","#d39794","#efdddd","#981f13"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p=list(get_palette("auto"))
        base=[p[i%len(p)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        cm=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        base[8:14]=list(cm(np.linspace(.15,.9,6)))
    return base
c=colors()
teal,ochre,purple,blue,yellow,gray,pale,dark=c[:8]
fig=plt.figure(figsize=(16,8.68))
ax=fig.add_axes([0,0,1,1],xlim=(0,1600),ylim=(868,0))
ax.axis("off")
def label(x,y,s,size=15,ha="center",color="#181818",rot=0,bold=False):
    ax.text(x,y,s,ha=ha,va="center",color=color,rotation=rot,fontsize=size*.72,weight="bold" if bold else "normal")
def box(x,y,w,h,col,ec="none",lw=1):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=col,edgecolor=ec,lw=lw*.72))
def line(x,y,x2,y2,col="#222222",lw=1,ls="-"):
    ax.plot([x,x2],[y,y2],color=col,lw=lw*.72,ls=ls,zorder=1.5)
def poly(pts,col):
    ax.add_patch(Polygon(pts,closed=True,color=col,lw=0))
for x,y,t in [(11,14,"A"),(803,14,"B"),(11,413,"C"),(613,413,"D")]:
    label(x,y,t,29,bold=True)
# A. 各行的色块只表示分区和对应关系。
for x1,x2,t in [(97,202,"匹配"),(229,756,"不匹配")]:
    line(x1,40,x2,40)
    label((x1+x2)/2,25,t,22)
for x,t in zip([149,277,400,608],["目标项","基准项","分组冲突","跨区错位"]):
    label(x,52,t,14)
label(49,107,"参照组",22,rot=90)
label(49,230,"重排组",21,rot=90)
for y,s in [(69,dark),(178,pale),(248,pale)]:
    box(92,y-4,355,8,s)
    box(466,y-4,301,8,s)
    for x,w,col in [(491,103,teal),(622,102,ochre),(664,25,purple)]:
        box(x,y-4,w,8,col)
for y,runs in [(178,[(122,8,blue),(295,9,yellow),(369,8,blue),(511,8,blue),(689,7,ochre),(696,8,blue)]),
               (248,[(256,25,purple),(410,9,yellow),(637,7,yellow),(647,8,blue)])]:
    for x,w,col in runs: box(x,y-4,w,8,col)
    label(91,y-15,"轨道"+str(1+(y==248)),15)
def reads(y,pairs,runs):
    for j,(x,end) in enumerate(pairs):
        yy=y+j*10.5-2.5
        box(x,yy,end-x,5,gray)
        for a,b,col,rows in runs:
            if j in rows: box(a,yy,b-a,5,col)
left=[(122,130,blue,[0,1]),(139,165,purple,[0])]
mid=[(295,302,yellow,[0,1]),(262,289,purple,[2,3])]
right=[(374,381,blue,[0,1,2,3]),(389,417,purple,[0,1]),(424,431,yellow,[0,1,4,5])]
far=[(511,519,yellow,[0]),(520,528,blue,[0]),(534,561,purple,[0,1]),(565,571,blue,[1]),(511,519,blue,[3])]
last=[(663,690,purple,[0,1,2,3]),(697,704,blue,[0,2,3]),(637,644,yellow,[1]),(652,661,blue,[1])]
reads(87,[(109,193),(116,200),(110,193),(118,202)],left)
reads(87,[(228,312),(236,319),(249,333),(233,317)],mid)
reads(87,[(361,445),(360,443),(365,449),(365,449),(361,444),(360,444)],right)
reads(87,[(497,581),(510,594),(502,585),(500,583),(501,557)],far)
reads(87,[(630,713),(636,730),(652,735),(641,725)],last)
reads(195,[(108,187),(113,192)],left)
reads(195,[(229,308),(237,316)],mid)
reads(195,[(348,427)]*2,[(369,376,blue,[0,1])])
reads(195,[(500,583)],[(511,519,blue,[0])])
reads(195,[(630,714),(639,723),(647,731),(638,721)],last[:2])
reads(264,[(112,192),(102,181)],[])
reads(264,[(231,310),(240,320)],[(255,281,purple,[0,1])])
reads(264,[(355,434),(351,430)],[(411,418,yellow,[0,1])])
reads(264,[(499,582),(501,557)],[])
reads(264,[(625,708),(630,714)],[(637,644,yellow,[0,1]),(647,655,blue,[0,1]),(663,690,purple,[0,1])])
label(332,312,"未分组的区段",16,"right")
box(339,309,99,8,pale)
box(361,309,9,8,blue)
box(408,309,9,8,yellow)
reads(329,[(350,429),(348,427)],[(362,369,blue,[0,1]),(376,401,purple,[0,1]),(409,416,yellow,[0,1])])
ax.add_patch(FancyBboxPatch((576,294),193,57,boxstyle="round,pad=0,rounding_size=13",fc="none",ec="#babaaa",lw=.65,ls="--"))
for x,y,w,h,col in [(600,305,15,15,blue),(622,305,15,15,yellow),(663,307,21,10,purple),(709,302,47,8,teal),(709,314,47,8,ochre)]:
    box(x,y,w,h,col)
for x,s in zip([617,673,731],["双标记","目标项","配对区"]): label(x,336,s,14)
# B. 柱高和四组观测点均为读图估值。
line(863,11,863,355,lw=1.4)
for k in range(5):
    label(858,354-85.75*k,f"{k/4:.2f}",16,"right","#444444")
label(806,177,"精确率",18,rot=90)
label(1147,387,"混入信号比例",18)
values=[[.21,.445,.28,.52,.54,.78],[.44,.70,.53,.76,.755,.80],[.48,.715,.56,.77,.77,.77],[.45,.70,.55,.755,.755,.75]]
errors=[[.08,.075,.095,.05,.04,.06],[.046,.07,.015,.06,.06,.043],[.045,.065,.028,.065,.065,.05],[.08,.075,.04,.078,.07,.067]]
marks=[[[.22,.295,.215,.105],[.44,.535,.45,.37],[.32,.345,.315,.14],[.52,.575,.525,.465],[.55,.585,.545,.485],[.815,.695,.812,.795]],
[[.415,.485,.406,.465],[.67,.716,.645,.78],[.53,.54,.515,.536],[.745,.745,.71,.85],[.745,.74,.72,.845],[.814,.74,.81,.835]],
[[.444,.50,.435,.54],[.685,.71,.66,.81],[.553,.544,.55,.60],[.745,.742,.725,.865],[.74,.737,.755,.865],[.79,.70,.79,.81]],
[[.445,.49,.435,.55],[.68,.68,.65,.81],[.54,.535,.54,.61],[.71,.72,.71,.87],[.73,.745,.72,.86],[.775,.65,.77,.81]]]
def marker(x,y,k):
    ax.plot(x,y,["o","^","s","x"][k],mec=c[14+k],mfc="none",ms=[4.2,5.4,4.2,5.4][k],mew=1.2,zorder=3)
for g in range(4):
    origin=863+g*143.3
    line(origin,355,origin+139,355,lw=1.4)
    label(origin+70,367,["2%","10%","20%","40%"][g],16,color="#444444")
    for i,dx in enumerate([18,45,60.5,80,95.5,123]):
        x=origin+dx
        y=355-values[g][i]*344
        box(x-7.6,y,15.2,355-y,c[8+i],"#404040" if i in [0,1,3,5] else "none",1.1)
        err=errors[g][i]*344
        line(x,y-err,x,y+err,"#777777")
        for yy in [y-err,y+err]: line(x-3,yy,x+3,yy,"#777777")
        for k,v in enumerate(marks[g][i]): marker(x+[-4,-2,2,5][k],355-v*344,k)
for i,(y,s) in enumerate(zip([46,74,102,129,175,220],["原始结果集","分组（参照组）","分组（重排组）","分组（参照组）\n  经基准筛选","分组（重排组）\n  经基准筛选","重排后对齐"])):
    box(1440,y-7,15,14,c[8+i],"#353535" if i in [0,1,3,5] else "none",1.3)
    label(1460,y+(10 if i in [3,4] else 0),s,15.5,"left")
for k in range(4):
    marker(1447,257+18*k,k)
    label(1459,257+18*k,f"方法 {k+1}",15,"left")
# C. 以计数计算各色块宽度。
label(115,459,"正确识别",15)
label(355,459,"误识别",15)
for i,(x,y,s) in enumerate([(175,476,"区域外"),(175,449,"区域内"),(419,433,"归入基准"),(419,486,"区域外"),(419,459,"区域内")]):
    box(x,y-7.5,15,15,c[18+i])
    label(x+23,y,s,14,"left")
counts=[[356,16,253,335,71],[352,16,256,316,67],[328,15,258,294,66],[144,5,259,276,66],
        [351,16,54,244,58],[352,16,52,223,54],[327,15,52,196,55],[144,5,56,189,54],
        [374,12,0,191,25],[365,14,0,155,19],[339,10,0,120,13],[144,3,0,63,3]]
for g,title in enumerate(["原始结果集","参照组分组","重排后对齐"]):
    top=[517,627,735][g]
    label(566,top+35,title,13,rot=-90)
    for j in range(4):
        y=top+23.3*j
        label(55,y,["40%","20%","10%","2%"][j],16,"right","#444444")
        vals=counts[g*4+j]
        x=60
        for k,num in enumerate(vals):
            if not num: continue
            w=num*491/sum(vals)
            box(x,y-10,w,20,c[18+k],"white",1.3)
            tx=x+w/2
            if k==1: tx=x-14 if g==1 else x+w+13
            if k==4 and g==2: tx=x-16
            label(tx,y,str(num),14,color="white" if k==2 or (k==4 and g!=2) else "#111111")
            if w<20: line(x-3 if tx<x else x+w,y,x if tx<x else x+w+3,y)
            x+=w
for j in range(5): label(64+120.5*j,827,f"{j/4:.2f}",16,color="#444444")
label(305,849,"四种方法的目标项识别结果汇总",17)
# D. 通用索引和抽象轨道，流带表示区段的次序变化。
line(664,434,1583,434,"#555555")
for x,t in [(751,"4,250,000"),(1338,"4,300,000")]:
    line(x,434,x,459,"#555555")
    label(x,420,t,16)
box(664,459,919,153,"#f8f8f8")
box(664,725,919,141,"#f3f8f5")
label(673,485,"参照组  区段11",21,"left")
label(674,848,"重排组",21,"left")
for x,y,t in [(1062,514,"4,276,716"),(1220,494,"4,291,927")]:
    label(x+(100 if y==494 else 0),483,"误识别目标项\n区段11  "+t,14)
    box(x-28,y-3,57,6,purple)
    for dx in [-28,28]: line(x+dx,y+3,x,y+13,purple,.8,(0,(2,2)))
    line(x,y+13,x,y+38,purple,.85,"--")
def arrow(x,e,y,h,col,side=1):
    d=min(12,(e-x)*.15)
    a,b=(e,x) if side==1 else (x,e)
    poly([(b,y-h/2),(a-side*d,y-h/2),(a,y),(a-side*d,y+h/2),(b,y+h/2)],col)
def strip(y,l,r,a,b,col="black",direction=-1):
    arrow(l,r,y,4.3,"#b1afb0",direction)
    box(a,y-2.15,b-a,4.3,col)
for j,(l,r) in enumerate([(973,1102),(962,1150),(924,1114),(1015,1198),(908,1087),(795,1096)]):
    strip([530,540,551,572,582,592][j],l,r,1015 if j==3 else 1008,1062,purple if j==3 else "black",1 if j in [0,1,3] else -1)
for j,(l,r) in enumerate([(1203,1395),(1197,1314),(1170,1408),(1240,1408),(1156,1299),(1185,1331)]):
    strip(509+j*10.5,l,r,max(l,1221),1275,direction=1 if j in [0,4] else -1)
for a,b,d,e,col in [(664,1112,664,1089,teal),(1112,1171,1145,1089,dark),(1171,1583,1145,1583,ochre)]:
    for y1,y2,alpha in [(612,713,.07),(612,629,.05),(696,713,.05)]:
        if y1==612 and y2==713:
            path=Curve([(a,612),(a,662),(d,662),(d,713),(e,713),(e,662),(b,662),(b,612),(a,612)],
                       [1,4,4,4,2,4,4,4,2])
            ax.add_patch(PathPatch(path,fc=col,alpha=.20 if col==dark else alpha,ec="none"))
        else:
            start,end=(a,b) if y1==612 else (min(d,e),max(d,e))
            box(start,y1,end-start,y2-y1,matplotlib.colors.to_rgba(col,alpha))
for x,sign in [(819,1),(989,1),(1289,-1),(1459,-1)]:
    ax.plot([x,x+30*sign,x],[631,662,693],color="#999999",lw=1)
label(670,623,"配对区11  4,230,966",17,"left")
label(1578,623,"配对区11  4,285,816",17,"right")
for y in [606.5,718.5,807.5]:
    ref=y<700
    a,b=(1112,1171) if ref else (1089,1146)
    arrow(664,a,y,10,teal)
    arrow(a+1,b-1,y,10,dark,1 if ref else -1)
    arrow(b,1583,y,10,ochre,-1)
    arrow(a-104,b-106,y,9.4,"black",-1)
    arrow(b+(50 if ref else 100),b+(106 if ref else 156),y,9.4,"black")
    if not ref:
        arrow(1190,1245,y,9.4,purple)
        label(661,y,"轨道1" if y<800 else "轨道2",16,"right")
for y,l,r in [(756,935,1076),(767,889,1062),(777,781,1070),(827,966,1104)]:
    strip(y,l,r,986,1041,direction=1 if y==756 else -1)
for y,l,r in [(736,1170,1338),(746,1144,1429),(757,1265,1427),(767,1155,1334),(777,1108,1345),(827,1175,1416),(838,1143,1382),(848,1064,1240)]:
    if l>1246:
        strip(y,l,r,l,1302)
        continue
    strip(y,l,r,max(1190,l),min(1246,r),purple,1 if y in [827,838] else -1)
    if r>1302: box(max(l,1246),y-2.15,1302-max(l,1246),4.3,"black")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

