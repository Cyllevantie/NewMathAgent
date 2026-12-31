# -*- coding: utf-8 -*-
"""按图估读的示例数据，编号和示意图仅表示通用数据系列。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, FancyArrowPatch, Polygon, Circle
from matplotlib.colors import LinearSegmentedColormap

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix","savefig.pad_inches":0})

base=['#1515ea','#00465a','#bd5600','#134b15','#007885','#aa0000','#aaa9ad','#322d85','#009de9','#ff2049','#9b3666','#009190','#61cbee','#82b993','#ec0000','#6059c5','#6cb2c0','#66959d','#ffa267','#bd6369','#90d9fa','#df6ba4']
pal=list(get_palette("auto")) if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS") else base
c=[pal[i%len(pal)] for i in range(len(base))]
cm=os.getenv("NMA_FIG_CMAP")
density=plt.get_cmap(cm) if cm else LinearSegmentedColormap.from_list("signal",["white","#ffdddd",c[14]])
W,H=1222,1630
fig=plt.figure(figsize=(W/120,H/120))
a=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.axis("off")
def label(x,y,s,n=24,rot=0,ha="center",bold=False,color="black"):
    a.text(x,y,s,ha=ha,va="center",rotation=rot,fontsize=.6*n,weight="bold" if bold else "normal",color=color,zorder=9)
def line(x,y,u,v,col="black",w=1.2):
    a.plot([x,u],[y,v],lw=.6*w,color=col,solid_capstyle="butt",zorder=4)
def box(x,y,w,h,fc="none",ec="black",lw=1.2,z=3):
    a.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,lw=lw*.6,zorder=z))
def arrow(x,y,u,v,bend=0,double=False):
    a.add_patch(FancyArrowPatch((x,y),(u,v),arrowstyle="<|-|>" if double else "-|>",mutation_scale=7 if double else 13,connectionstyle=f"arc3,rad={bend}",color="#141414",lw=.85,zorder=6))
def sigmoid(x,m,k):
    return 1/(1+np.exp(-(x-m)*k))
for name,x,y in zip("ABCDEFGHI",[17,14,516,878,14,878,16,401,873],[16,572,572,572,908,908,1245,1245,1245]):
    label(x,y,name,25)
for x,s in [(206,"关键位置识别"),(652,"数据集分组"),(1067,"局部模式比较")]:
    label(x,35,s,26,bold=True)
label(145,89,"数据列")
for i in range(3):label(81+i*65,118,str(i+1))
def strip(x,y,mark,segments=()):
    for j in range(3):box(x+16+66*j,y,40,9,c[12],"none")
    box(x,y,210,9)
    for j in mark:
        line(x+j-2,y+2,x+j+2,y+7,c[14]);line(x+j+2,y+2,x+j-2,y+7,c[14])
    for j in segments:box(x+j,y-1,4,11,"white","black")
for i,j in enumerate([19,34,50,90,104,119,152,170,182]):strip(42,134+i*15.6,[j])
label(585,88,"分组数据片段")
for i,m in enumerate([[20],[51],[120],[20,97],[51,111,157],[37,173]]):
    strip(477,104+i*21.5+52*(i>=3),m,[[43,168],[59,115],[26,161],[],[],[]][i])
arrow(585,164,585,212);label(636,185,"索引\n分组",17)
label(1082,89,"局部列组合\n与分组比较",23)
strip(973,130,[22,41]);arrow(1082,141,1082,186)
def chart_icon(x,y,r,col):
    a.add_patch(Circle((x,y),r,facecolor=c[13],alpha=.75,edgecolor=c[3],lw=.55))
    for j,h in enumerate([.67,1.23,.94]):
        box(x+r*(-.63+j*.46),y+r*(.57-h),.32*r,r*h,col,"none")
chart_icon(336,221,32,c[1]);chart_icon(1083,250,32,c[14])
for j in range(12):chart_icon(768+j%4*29+j//4*9,249-j//4*27+6*np.cos(j),9,[c[7],c[4],c[3]][j%3])
label(336,274,"数据概览")
for args in [(260,114,316,149,.46),(334,307,297,363,.45),(351,335,425,335,0),(695,249,763,233,.48),(792,289,755,345,.4),(809,335,883,335,0),(1184,249,1174,317,.41)]:arrow(*args)
for i,(x,y) in enumerate([(42,491),(513,493),(971,491)]):
    line(x,y,x,y-158,w=2);line(x,y,x+228,y,w=1.6)
    label(x-25,y-79,"响应指标",23,90);label(x+114,y+23,"输入强度")
    t=np.linspace(3,225,201)
    for j,m in enumerate([[131,145],[102,132],[47,123]][i]):
        z=.65*sigmoid(t,m,.106)+.35*sigmoid(t,m,.031)
        a.plot(x+t,y-(z-z[0])*(148-19*j+[0,-5,12][i]),color=c[10+j],lw=2.05)
    label(x+[92,73,74][i],y-161,["位置","分组模式","局部模式"][i],23)
    label(x+187,y-82-i*6,"基准",22)
    arrow(x+[125,97,48][i],y-81,x+[156,139,130][i],y-81,double=True)
for x,s in zip([112,260,409],["基准组","组 01","组 02"]):label(x,644,s)
label(405,601,"指标 01")
label(24,737,"信号乙",23,90);label(257,830,"信号甲")
label(24,1088,"信号乙",23,90);label(405,1182,"信号丙")
for y in [824,1182]:
    line(44,y,216 if y==824 else 330,y);arrow(298 if y==824 else 477,y,480 if y==824 else 787,y)
    arrow(23,y-134 if y==824 else y-143,23,y-173)
    line(23,y-36 if y==824 else y-46,23,y-24)
label(403,937,"数据集 01 分组统计")
line(195,956,615,956);label(693,936,"对照\n数据集 02",22)
for x,s in zip([109,258,406,555,695],["基准组","分组 1","分组 3","分组 5","分组 5"]):label(x,994,s)
def contours(x,y,i,upper):
    w=135 if upper else 133
    Y,X=np.mgrid[0:w:145j,0:w:145j]
    u=X-([76,73,72][i] if upper else [49,53,47,43,45][i])
    v=Y-([72,71,71][i] if upper else [61,55,49,39,71][i])
    if upper:
        z=np.exp(-.5*((u/8.7)**2+((v+.55*u)/5.8)**2))+.22*np.exp(-.5*((u/8.4)**2+((v-12)/8.1)**2))
    else:
        z=np.exp(-.5*((u/6.7)**2+(v/8.8)**2))+.43*np.exp(-.5*(((u+12)/13)**2+(v/9)**2))+.22*np.exp(-.5*((u/6)**2+((v-17)/11)**2))
        z+=.11*np.exp(-((Y-w)/3.5)**2-((u+5)/11)**2)+.1*np.exp(-(X/2)**2-((Y-63)/24)**2)
    z=z/z.max()
    a.contourf(x+X,y+Y,z,levels=np.linspace(.01,1.01,40),cmap=density)
    levels=[.069,.22,.42,.63,.82,.93]
    a.contour(x+X,y+Y,z,levels=levels,colors=[c[14]],linewidths=[1.5,.9,.85,.82,.72,.72])
    a.contour(x+X,y+Y,z,levels=np.array(levels[1:])+.058,colors=["white"],linewidths=.55)
    box(x,y,w,w,lw=.7)
    for side in range(2):
        for j in range(1,7):
            q=(j+np.log10(np.arange(1,10))-1)*w/6
            ln=[4]+[1.7]*8
            for d,k in zip(q,ln):
                if side:line(x-k,y+w-d,x,y+w-d,w=.65)
                else:line(x+d,y+w,x+d,y+w+k,w=.65)
    if upper:
        a.add_patch(Polygon([(x+51,y+4),(x+96,y+2),(x+98,y+60),(x+49,y+88)],fill=False,lw=.56,zorder=5))
        label(x+74,y+20,["41.2","62.8","76.8"][i])
        label(x+77,y+122,"值 "+["7272","8736","10241"][i],22)
    else:
        box(x+2,y+2,[59,58,56,58,54][i],[43,42,46,42,40][i],ec=c[14],lw=2,z=5)
        label(x+86,y+24,["0.51","5.71","23.1","76.9","0"][i],23)
for i,x in enumerate([46,194,343]):contours(x,667,i,True)
for i,x in enumerate([45,191,337,484,633]):contours(x,1019,i,False)

def legend(x,y,items,gap=30):
    for i,(k,s) in enumerate(items):
        v=y+gap*i
        if k!=6 and s!="参照组":line(x,v,x+35,v,c[k],3)
        a.scatter(x+17,v,s=35,edgecolor=c[k],facecolor='white',lw=.85,zorder=6)
        label(x+54,v,s,23,ha="left")
def graph(x,y,yticks,scale,exp,series):
    X=lambda t:x+(np.array(t)+4)*28.65
    Y=lambda t:y-np.array(t)*scale
    line(x,y-172,x,y,w=.95);line(x,y,x+258,y,w=.95)
    for j in range(-4,5,2):
        line(X(j),y,X(j),y+13,w=.95);label(X(j),y+31,str(j))
    for j in yticks:
        line(x-13,Y(j),x,Y(j),w=.95);label(x-16,Y(j),str(j),ha="right")
    label(x+129,y+61,"输入强度对数")
    label(x-65,y-81,"响应差值 (×10$^"+str(exp)+"$)",22,90)
    for k,limit,m,rate,vals,errors in series:
        if limit:
            t=np.linspace(-3,4,240)
            a.plot(X(t),Y(limit*sigmoid(t,m,rate)),lw=1.97,color=c[k],zorder=5)
        t=[-3,-2,-1,0,1,2,3,4][-len(vals):]
        a.errorbar(X(t),Y(vals),yerr=np.array(errors)*scale,color=c[k],marker="o",ms=6,markerfacecolor="white",markeredgewidth=.72,ls="none",capsize=2.6,elinewidth=.58,zorder=6)
legend(589,597,[(0,"基准组"),(1,"组 01"),(2,"组 02")],32)
graph(581,801,[0,4,8],17.25,3,[
 (2,7.35,-.74,2.25,[0,.85,2.6,5.8,7.3,7.7,8.5],[0,.1,.2,.55,0,.05,.4]),
 (1,6.15,-.98,2.75,[1.65,2.85,4.5,5.65,5.95,7.05,6.6],[.15,.3,.12,0,.25,.25,.25]),
 (0,5.8,.84,2.28,[0,.14,.5,1.75,3.25,4.7,6.04,6.3],[0,0,.35,.88,.77,.72,.2,.4])])
legend(959,611,[(0,"基准组"),(3,"组 03"),(2,"组 04"),(4,"组 05"),(0,"参照组")],28.5)
graph(952,800,[0,4,8,12],11.5,3,[
 (3,9.6,1.42,2.4,[.8,.4,1.2,3.4,6.8,9.5,10.1],0),
 (2,10.1,1.69,2.2,[.1,.18,.3,1.7,6.5,9.4,10.2],[0,0,0,.45,.56,.5,.5]),
 (4,10.7,1.77,2.12,[.1,.1,.45,.82,6.8,9.65,10.9],.24),
 (0,9.05,2.15,2.3,[0,.08,0,.15,.72,3.8,7.5,8.95],.28),
 (0,0,0,0,[.9,.64,.89],0)])
legend(959,970,[(5,"组 06"),(0,"基准组"),(6,"参照组")],33)
graph(952,1154,[0,10,20],6.85,4,[
 (6,0,0,0,[0,.05,np.nan,np.nan,np.nan,.8,.6,.8],0),
 (5,21,0.61,2.42,[0,np.nan,2.8,5.5,13.65,16.3,21.2,24.1],[0,0,0,.53,.5,1.2,.45,1.3]),
 (0,13.5,1.72,2.42,[0,np.nan,np.nan,np.nan,2.5,8,11.9,14.2],[0,0,0,0,.3,.99,.55,.6])])
label(198,1327,"关键位置")
box(47,1358,302,103)
label(117,1377,"数据段");label(279,1377,"字段 01")
label(110,1440,"序列 12-2");label(245,1440,"甲乙",22)
for j,s in enumerate("丙丁戊"):label(281+18*j,1440,s,17,color=c[14] if j!=1 else "black")
for x in (281,317):arrow(x,1394,x,1430)
label(606,1245,"关键位置比较")
legend(475,1286,[(7,"基准组"),(8,"组 07"),(9,"组 08"),(6,"参照组")],22.7)
t=np.linspace(-2,4,200)
g1=1504-115*sigmoid(t,.38,2.35)
g2=1504-115*sigmoid(t,1.7,2.7)
a.fill_between(585+t*28.65,g1,g2,facecolor=c[6],alpha=.48)
for g in [g1,g2]:a.plot(585+t*28.65,g,lw=2,ls=(0,(2,3)),color=c[6])
graph(471,1504,[0,5,10,15],11.5,4,[
 (6,0,0,0,[.44,.12,.3,.26,.45,.34,.26,.42],0),
 (7,8.85,1.99,2.2,[0,0,.1,.2,.8,3.85,7.56,8.93],.26),
 (8,10.45,-.43,2.16,[0,.83,3.76,6.6,9.96,11.65,11.07,9.27],[0,.2,.5,.35,.4,.74,.5,1.25]),
 (9,11.25,-.29,2.2,[.2,np.nan,3.5,6.49,11.52,11.42,11.55,10.65],[0,0,.3,.4,.38,.79,.58,.48])])
arrow(678,1454,638,1439);label(687,1454,"位置与分组\n模式范围",23,ha="left")
line(945,1333,945,1505,w=.9);line(945,1505,1204,1505,w=.9)
label(884,1426,"阈值对数",23,90)
for j in range(7,11):
    y=1505-(j-7)*49
    line(932,y,945,y,w=.85);label(930,y,str(-j),ha="right")
for i,(top,err) in enumerate([(1488,15),(1467,14),(1461,22),(1456,14),(1403,16),(1379,4),(1378,11)]):
    x=969+i*35.1
    box(x-11,top,22,1505-top,c[15+i],lw=1.8)
    line(x,top,x,top-err,w=1.55);line(x-6,top-err,x+6,top-err,w=1.55)
    line(x,1505,x,1518,w=1)
    label(x-9,1552,["基准","组03","组05","组04","组06","组07","组08"][i],20,76)
for y,x,low,s in [(1365,1109,1465,"**"),(1324,1144,1346,"****"),(1283,1180,1305,"****")]:
    a.plot([969,969,x,x],[low,y,y,1359 if x>1110 else 1383],color="black",lw=1)
    label((969+x)/2,y-13,s,22,bold=True)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)

