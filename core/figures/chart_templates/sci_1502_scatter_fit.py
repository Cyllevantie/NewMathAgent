# -*- coding: utf-8 -*-
"""三阶段对照图。角度、散点和误差限均据参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Rectangle, Arc
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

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

def resolve():
    series = ["#00fafa","#03198d","#ff0000","#fff600","#00f400","#002aff","#0097ff","#e01b00"]
    cats = ["#f40000","#ff1c00","#ff4700","#ff6a00","#ffab00","#ffbb00","#ffd000","#fff300","#f5ff00","#dfff00","#baff00","#90ff00","#6dff00","#35ff00","#0bff00","#00f900","#00ff20","#00ff45","#00ff70","#00ff99","#00ffbe","#00ffe8","#00f6ff","#00dcff","#00caff","#00bafb","#0084ff","#005cff","#003ffc",series[1],series[0]]
    cmap = os.getenv("NMA_FIG_CMAP","")
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        series = [p[i%len(p)] for i in range(8)]
        cats = [p[i%len(p)] for i in range(31)]
    if cmap:
        cats = list(plt.get_cmap(cmap)(np.linspace(.03,.97,31)))
    cats[-2:] = series[1],series[0]
    return series,cats

colors,cat = resolve()
blue,sky,red = colors[5:]
fig = plt.figure(figsize=(15.03,21),dpi=100)
ax = fig.add_axes([0,0,1,1],xlim=(0,1503),ylim=(2100,0))
ax.set_axis_off()
def line(x,y,u,v,c="k",w=2,style="-",z=2):
    ax.plot([x,u],[y,v],color=c,lw=w*.72,ls=style,solid_capstyle="butt",zorder=z)
def label(x,y,t,s=22,b=True,a="center",r=0):
    ax.text(x,y,t,fontsize=s*.72,weight="bold" if b else "normal",ha=a,va="center",rotation=r,zorder=6)
def dot(x,y,c="k",d=12,h=False,m="o"):
    ax.plot(x,y,marker=m,ms=(d-2 if h else d)*.72,mec=c,mfc="white" if h else c,mew=1.8 if h else 0,ls="none",zorder=4)
def box(x,y,w,h,c,e="k",lw=1.5):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=e,lw=lw*.72,zorder=2.2))
def bracket(x,u,y,t,tx=None):
    line(x,y,u,y,w=1.6)
    for k in (x,u): line(k,y-6.5,k,y+6.5,w=1.6)
    label(tx or (x+u)/2,y-12,t,19,False)

# 各扇区从十二点顺时针计，五层外弧由类别组合决定。
masks = sorted(range(1,32), key=lambda i:(-i.bit_count(),-i))
def pie(x,y,r,parts):
    start=0
    z=r/78
    for end,j in parts:
        ax.add_patch(Wedge((x,y),r,start-90,end-90,fc=cat[j-1],ec="#59504c",lw=1.6*z*.72))
        for i in range(5):
            if masks[j-1] & (1<<i):
                radius=r+(10+10.4*i)*z
                gap=min(.48,(end-start)*.18)
                ax.add_patch(Arc((x,y),2*radius,2*radius,theta1=start-90+gap,theta2=end-90-gap,color=colors[i],lw=6.2*z))
        start=end

label(61,42,"A",32)
label(490,62,"系统甲  状态一",28)
for x,name in zip([388,622,925,1095],["干预前","干预后"]*2): label(x,65 if x>800 else 149,name,22)
label(149,332,"方案一联合\n双通道调节",22)
label(144,675,"对照组",23)
pie(377,328,78,[(1,1),(21,5),(24,11),(31,13),(37,17),(41,21),(44,24),(273,26),(284,30),(360,31)])
pie(615,328,78,[(1,1),(11,5),(13,10),(16,13),(20,19),(22,22),(180.5,26),(181.3,28),(320,30),(360,31)])
pie(377,685,78,[(2,1),(16,5),(23,11),(26,13),(34,17),(38,20),(41,24),(246,26),(249,27),(360,31)])
pie(615,685,78,[(1,1),(13,5),(17,11),(21,13),(24,16),(29,19),(32,22),(252,26),(254,28),(257,30),(360,31)])
pie(928,191.5,57.6,[(1,1),(24,5),(28,11),(33,13),(42,17),(45,24),(268,26),(280,30),(360,31)])
pie(1103.5,191.5,57.6,[(1,1),(12,5),(16,11),(20,18),(23,22),(158,26),(159,28),(325,30),(360,31)])
pie(928,424,57.6,[(1,1),(14,5),(18,17),(21,22),(310,26),(313,29),(360,31)])
pie(1103.5,424,57.6,[(4,5),(8,11),(12,17),(15,21),(293,26),(294,27),(360,31)])
for x,y,p in [(384,486,"0.613"),(384,813.5,"0.743"),(929,292,"0.553"),(929,524.5,"0.677")]:
    u=x+(186 if x<500 else 172)
    dot(x,y)
    line(x,y,u,y,w=3)
    line(u,y-9,u,y+9,w=3)
    label(u+9,y,"$P$="+p,24,False,"left")
line(733,310,762,310,w=3)
line(761.5,208,761.5,409,w=3)
for y in [209.5,407.5]: line(761,y,833,y,w=3)
label(798,192,"响应",21)
label(801,425,"未响应",21)
names=["通道甲","通道乙","通道丙","通道丁","通道戊"]
label(1266,484,"扇区类别",19,r=90)
for i,n in enumerate(names):
    label(1334+i*27.5,105,n,17,r=90)
    box(1087,709+28.4*i,37,23.5,colors[i])
    label(1131,721+28.4*i,n,19,a="left")
label(1084,675,"饼图外弧\n通道图例",19,a="left")
for j,mask in enumerate(masks):
    y=151.6+22.8*j
    box(1285,y-10.5,34,21,cat[j],lw=1.1)
    label(1302,y,str(j+1),14)
    for i in range(5): label(1334+i*27.5,y,"+" if mask&(1<<i) else "-",20)

# 干预安排及采样时点
label(61,898,"B",32)
box(143,938,480,37,"#d0cecf","none")
box(318,948,305,27,"white","none")
grad=LinearSegmentedColormap.from_list("phase",[(0,"white"),(.1,"#fae4e1"),(.29,red),(.55,"#ed9986"),(1,"white")])
for k in range(360): box(623+k,937,1.12,37,grad(k/359),"none")
line(133,976,990,976,w=3)
dot(133,976,d=9,m="D")
dot(990,976)
for x,t in [(145,"干预开始"),(621,"解除干预")]:
    line(x,937,x,906,w=3)
    line(x,907,x+22,907,w=3)
    dot(x+22,907,d=12,m=">")
    label(x+36,905,t,22,a="left")
for x,t in [(189,"-7"),(318,"0"),(465,"7"),(621,"17"),(964,"38")]:
    line(x,966,x,995,w=3)
    label(x,1016,t,23)
for i in range(6):
    x=318+29.4*i
    if i not in (0,5): line(x,971,x,993,w=3)
    dot(x,959,blue,10,m="v")
    if i%2: dot(x,947,red,10,m="v")
for x in [189,964]: dot(x,1050,d=24)
label(390,923,"方案一联合调节",22)
label(568,962,"洗脱期",22)
label(899,954,"信号回升",22)
label(94,1016,"周次",23)
label(106,1049,"系统甲",22)
label(1144,908,"系统甲",21)
for x,t in [(1110,"-"),(1144,"+")]:label(x,934,t,21)
for i,(t,c) in enumerate(zip(["联合调节组（响应）","联合调节组（未响应）","空白对照组"],[blue,sky,red])):
    y=965+33.4*i
    dot(1110,y,c,15,True)
    dot(1144,y,c,15)
    label(1160,y,t,20,a="left")

# 每项为柱高、误差限、各观测值；带星号的点属于浅蓝组。
left=[
 (3.1,2.5,4.2,[3,4.4,1.8,2.6,3.2,4]),
 (3.5,2.7,4,[2.5,4,3.1,4,2.7]),
 (3.7,3.45,4.7,[3.4,3.9,3.6,4.5,5,3.5]),
 (3.9,3.45,4.5,[3.65,4.5,3,3.5,4.05,4.7]),
 (5.7,5.35,6.2,[5.75,5.45,5.9,6.5,4.6,5.7]),
 (5.65,5.3,6.15,[5.85,4.7,5.45,5.9,6.55,5.55]),
 (2.65,2.55,2.8,[2.5,2.8]),(3.55,2.8,3.9,[2.8,3.9]),
 (3.45,3.3,3.65,[3.3,3.7]),(4.05,3.35,4.35,[3.35,4.35]),
 (5.5,5.35,5.6,[5.35,5.65]),(5.5,5.25,5.75,[5.25,5.75])]
right=[
 (3,2.35,4,[2.05,2.65,3.35,3.75,4.4,2.45]),
 (2.4,1.7,2.85,[1.7,2.15,2.75,1.75,2.5,3.05]),
 (8.75,7.5,9.5,[9.5,5.55,7.55,9.05,7.95,9.5]),
 (4.35,3.6,5,[3.8,4.9,1.85,3.7,4.7,5.25]),
 (9.5,8.85,10.25,[9.05,9.9,6.2,10.8,8.95,9.8]),
 (4.5,4.3,4.85,[5.05,3.15,4.3,4.85,2,4.7]),
 (3,2.92,3.08,[2.95,3.05]),(2.1,1.85,2.35,[1.9,2.35]),
 (7.35,6.9,7.65,[6.9,7.65]),(5.7,4.4,6.1,[4.4,6.1]),
 (8.7,8.35,8.95,[8.35,8.95]),(6,5,6.3,[5,6.3])]
label(64,1391,"信号强度对数（单位/毫升）",20,r=90)
for side,(x0,data,title,breakx) in enumerate([(121,left,"干预前（第 -7 周）",441),(818,right,"解除干预后（第 38 周）",1138.5)]):
    label(414 if not side else 1083,1109,title,24)
    line(x0,1262,x0,1532,w=2.8)
    line(x0,1514.5,x0+639,1514.5,w=2.2,style=(0,(1,1.3)))
    line(breakx,1263,breakx,1531,w=2.3,style=(0,(1,1.3)))
    def Y(v): return 1531-(v-1)*24.32
    for v in range(1,13):
        line(x0-(11 if v%2==0 else 6),Y(v),x0,Y(v),w=2.6)
        if v%2==0:label(x0-17,Y(v),str(v),20,False,"right")
    for j,(avg,lo,hi,vs) in enumerate(data):
        x=([173,216,268,311,363,406,475,518,571,614,666,709],[870,913,965,1008,1060,1103,1172,1215,1267,1310,1363,1406])[side][j]
        c=blue if j<6 else red
        box(x-16,Y(avg),32,1531-Y(avg),"white",c,2.6)
        ec="k" if j%2 else c
        for y in (Y(lo),Y(hi)): line(x-9,y,x+9,y,ec,1.5,z=4.2)
        line(x,Y(lo),x,Y(hi),ec,1.5,z=4.2)
        offsets=([-12,-12,0,0,0,12] if j==0 else [-12,-12,0,0,12,12]) if len(vs)==6 else [-12,-12,0,12,12] if len(vs)==5 else [0,0] if j%2 else [-12,12]
        for k,(dx,v) in enumerate(zip(offsets,vs)):
            light = j<6 and k in [[0,4],[2,3],[0,1],[0,1],[0,4],[1,3]][j]
            dot(x+dx,Y(v),sky if light else c,12.6,not j%2)
        line(x,1531,x,1543,w=2.9)
        if j%2:label(x-21,1553,"第%d天"%(3+2*((j//2)%3)),19)
    line(x0-6,1531,x0+640,1531,w=3)
    for i,(x,y,tx,t) in enumerate(zip(
            [866,905,970.5,1005,1062,1098] if side else [173,212,277,312,368,405],
            [1154,1179,1206,1231,1261,1286] if side else [1240,1265,1291,1316,1347,1372],
            [906,970,1029,1091,1185,1252] if side else [209,275,346,412,485,555],
            [">0.999","0.857","0.429","0.429","0.429","0.071"] if side else ["0.429",">0.999","0.429","0.857","0.429","0.643"])):
        bracket(x,x+304,y,t,tx)

# 分段纵轴：两组使用各自的横向采样位置。
label(61,1633,"C",32)
label(64,1839,"响应值（450 纳米）",24,r=90)
label(673,2056,"观测周次",26)
for side,x in enumerate([132,731]):
    label(x+233 if not side else x+245,1632,"联合调节组" if not side else "空白对照组",28)
    for k,t in zip([44,207,358,463],["调节\n前","调节后","停止\n干预","停止\n干预后"]):
        label(x+k,1679,t,21)
    for k in [88.5,310,398]:line(x+k,1713,x+k,1997,w=2.1,style=(0,(1,1.3)))
    line(x,1714,x,1916-5*side,w=2.7)
    line(x-7,1916-5*side,x+7,1916-5*side,w=2.6)
    line(x-7,1932,x+7,1932,w=2.6)
    line(x,1932,x,1997,w=2.7)
    line(x,1997,x+487,1997,w=2.7)
    line(x,1994,x+487,1994,w=2,style=(0,(1,1.3)))
    for i in range(4):
        y=1725+i*(53 if side else 56)
        line(x-10,y,x,y,w=2.6)
        label(x-16,y,str(4-i),20,False,"right")
    for i in range(6):
        y=1997-13*i
        line(x-(10 if i==0 else 6),y,x,y,w=2.4)
        if i in (0,5): label(x-16,y,str(i/10),20,False,"right")
    for j,(k,t) in enumerate(zip([38,131,196,262,354,449] if side else [44,133,199,266,354,443],[1,6,11,16,17,33])):
        u=x+k
        line(u,1997,u,2008,w=2.6)
        label(u,2025,str(t),23)
        if side:
            for dx,dy in zip([-15,-5,5,15],[0,-1,1,0]):dot(u+dx,1995+dy,red,10)
        elif j in [0,4,5]:
            for dx,dy in zip([-18,-11,-4,3,10,18],[[0,-2,0,-1,0,0],[],[],[],[-1,-5,-2,-4,0,-3],[0,-1,0,-1,0,-1]][j]):
                dot(u+dx,1995+dy,blue,10)
        else:
            top,q1,mid,q3,bottom,ys=[
                (1747,1761,1770,1779,1787,[1747,1765,1766,1775,1776,1787]),
                (1867,1869,1887,1941,1990,[1877,1869,1867,1897,1924,1990]),
                (1966,1971,1977,1985,1995,[1966,1971,1971,1982,1984,1995])][j-1]
            for y in [top,bottom]:line(u-11,y,u+11,y,blue,1.1)
            line(u,top,u,q1,blue,1.1)
            line(u,q3,u,bottom,blue,1.1)
            for y in [q1,mid,q3]:line(u-21,y,u+21,y,blue,1.1)
            for v in [u-21,u+21]:
                if j==2:
                    line(v,q1,v,1916,blue,1.1)
                    line(v,1932,v,q3,blue,1.1)
                else:line(v,q1,v,q3,blue,1.1)
            for dx,y in zip([[0,-8,7,-8,7,0],[0,-7,7,0,0,0],[-15,0,14,-7,7,0]][j-1],ys):dot(u+dx,y,blue,10)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


