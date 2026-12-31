# -*- coding: utf-8 -*-
"""七面板时序与信号图。曲线为估读值，轨道及散点为固定种子的模拟数据。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon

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
    base = ['#4371cd','#f77d27','#a4a4a4','#ffc000','#599bd7','#70ae41',
            '#27447b','#a8480b','#002060','#261895','#3767ff','#353535',
            '#a6d387','#4586bd','#856000','#ffdb61']
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.06,.94,len(base)))
    return base


colors = _resolve_colors()
rng = np.random.default_rng(8729)
W,H = 1978,744
fig = plt.figure(figsize=(W/120,H/120))
ax = fig.add_axes([0,0,1,1], xlim=(0,W), ylim=(H,0))
ax.axis("off")


def label(x,y,s,size=20,ha="center",rot=0,bold=False):
    ax.text(x,y,s,fontsize=size*.6,ha=ha,va="center",rotation=rot,
            weight="bold" if bold else "normal",family="DejaVu Sans" if s.isascii() else "sans-serif")


def line(x,y,c="black",w=2.3,**kw):
    ax.plot(x,y,color=c,lw=w*.6,solid_capstyle="butt",**kw)


def rect(x,y,w,h,c):
    ax.add_patch(Rectangle((x,y),w,h,lw=0,fc=c))


def frame(x,y,w,h,xt,yt,mx,my,lw=2.3):
    line([x,x,x+w],[y-h,y,y],w=lw)
    for v in xt:
        u=x+w*v/mx
        line([u,u],[y,y+7],w=lw)
        label(u,y+21,str(v),19)
    for v in yt:
        u=y-h*v/my
        line([x-7,x],[u,u],w=lw)
        label(x-13,u,f"{v:,}",19,"right")


for letter,(x,y) in zip("abcdefg",[(0,17),(407,17),(856,17),(1268,17),(856,426),(1268,426),(1649,426)]):
    label(x,y,letter,32,"left",bold=True)

# a. 非等距事件，末端峰值单独标出。
trajectories = [
    [(0,5200),(1,4720),(2,3500),(4,1990),(7,2970),(12,2230),(16,3430),(20,1990),
     (24,3180),(28,2480),(32,2160),(36,2700),(40,2500),(44,1770),(48,1590),
     (52,900),(56,960),(64,800),(68,690),(76,580),(80,610),(88,420),(92,570),
     (96,470),(100,480),(104,600),(108,1120),(112,820),(116,1420),(120,1410),
     (132,1580),(136,730),(140,710)],
    [(0,4800),(1,2800),(3,2310),(6,1000),(10,600),(14,800),(17,350),(22,200),
     (26,45),(31,160),(35,70),(39,175),(45,85),(49,185),(53,65),(60,160),
     (64,140),(68,500),(72,180),(77,85),(80,280),(88,80),(96,90),(104,160),
     (114,145),(120,30),(123,160),(127,50),(129,140),(132,165),(134,2600),(136,9750),(137,9550)],
    [(0,1300),(.5,830),(1.2,1100),(2,770),(4,430),(6,385),(8,360),(10,210),
     (12,120),(18,65),(20,12),(25,260),(28,49),(30,20),(32,45),(38,18),
     (40,25),(43,108),(46,17),(48,105),(50,89),(52,238),(54,146),(56,89),
     (64,65),(68,45),(70,80),(74,25),(82,72),(84,26),(90,15),(96,18),(98,69),
     (101,50),(104,101),(108,57),(112,89),(114,57),(115,215),(116,2000)]
]
events = [[(224,90,217,137,'部分响应'),(366,126,368,164,'升高')],
          [(178,383,169,424,'完全响应'),(319,390,346,419,'升高')],
          [(181,618,158,656,'完全响应'),(321,640,352,665,'升高')]]
for j,(y,maximum,step,period) in enumerate([(185,6000,2000,144),(433,15000,5000,144),(681,2000,1000,120)]):
    frame(134,y,237,162,range(0,period+1,24),range(0,maximum+1,step),period,maximum)
    label(23,y-81,"异常单元数\n（个／单位体积）",16,rot=90)
    label(253,y+48,'自登记起经过的时间（周）',19)
    label(246 if j<2 else 238,y-165 if j==0 else y-144,f"样本{j+1}",19)
    t,s = np.array(trajectories[j]).T
    line(134+t*237/period,y-162*s/maximum,w=3.4)
    for x0,y0,x1,y1,s in events[j]:
        label(x0,y0,s,18)
        ax.annotate("",(x1,y1),(x0,y0+11),arrowprops=dict(arrowstyle="fancy",mutation_scale=12,color="black",lw=0,shrinkB=0))
label(350,508,"15,275",19)

# b. 同组指标共用观测时点。
series = [
    ([.4,80,20,.1], [0,4,20,36,48,80], [0,1,3,4], [1,2,3,4],
     [[.317,.350,.282,.226,.196,.151],[.176,.165,.115,.099,.085,.059],
      [.045,.048,.022,.034,.024,.014],[.026,.018,.018,.018,.018,-.004]]),
    ([.8,120,20,.2], [0,20,44,66,108], [0,1,2,3,4,5,6], [5,6,7,7,8,9,10],
     [[.685,.37,.135,.07,.015],[.54,.23,.07,.04,0],[.38,.15,.05,.04,0],
      [.52,.22,.066,.036,0],[.38,.20,.052,.045,.004],[.32,.145,.05,.04,0],[.19,.085,0,0,0]]),
    ([.5,48,12,.1],[0,4,16,24,36,46],list(range(8)),[11,12,5,13,14,12,9,15],
     [[.424,.245,.058,.003,.005,.012],[.219,.124,.03,0,.003,.005],[.205,.153,.03,.002,.003,.004],
      [.211,.129,.034,.002,0,.006],[.205,.132,.029,.002,.001,.005],[.2,.119,.029,0,0,.003],
      [.19,.112,.031,0,.002,.003],[.18,.104,.027,0,0,.002]])]
for j,((my,mx,dx,dy),t,idx,ids,values) in enumerate(series):
    y=[185,433,681][j]
    h=[159,160,164][j]
    frame(490,y,236,h,range(0,mx+1,dx),np.round(np.arange(0,my+dy/2,dy),1),mx,my)
    label(424,y-h/2,"信号占比",19,rot=90)
    label(611,y+48,"自登记起经过的时间（周）",19)
    label(598,y-h+4,f"样本{j+1}",19)
    for k,(ci,num,v) in enumerate(zip(idx,ids,values)):
        c=colors[ci]
        line(491+np.array(t)*237/mx,y-np.array(v)*h/my,c,2.3,marker="o",ms=5.5,mew=0)
        xx=[677,682,700][j]
        yy=[13,269,512][j]+[23.5,22.3,21.8][j]*k
        line([xx,xx+20,xx+40],[yy]*3,c,2.2,marker='o',markevery=[1],ms=5.5,mew=0)
        label(xx+48,yy+1,f"指标{num:02}",18,"left")

# c. 基线归一化轨迹
frame(957,279,232,225,range(0,201,50),range(0,201,50),200,200)
for i in range(21):
    x,y = 957+i*11.6,279-i*11.25
    r=7 if i%5==0 else 5
    line([x,x],[166.5-r,166.5+r],"#bbbbbb",1.2)
    line([1073-r,1073+r],[y,y],"#bbbbbb",1.2)
line([957,1189],[166.5]*2,"#bbb",1.3)
line([1073]*2,[54,279],"#bbb",1.3)
paths=[
    (12,[(2,82),(3,62),(11,70),(30,57),(48,83),(36,123),(58,136),(100,100)]),
    (0,[(2,74),(8,63),(17,74),(44,71),(100,100),(49,32),(19,27),(10,42)]),
    (13,[(100,100),(18,27),(12,25),(3,74),(12,67),(100,100)]),
    (5,[(12,26),(40,47),(100,100)]),
    (6,[(4,40),(9,26),(13,55),(21,58),(100,100)]),
    (3,[(7,14),(54,61),(100,100)]),
    (14,[(7,14),(100,100),(139,56),(10,45)]),
    (15,[(100,100),(107,46),(78,26),(64,15),(49,9),(37,7),(30,9),(48,7),(51,9)])]
for ci,p in paths:
    x,y=np.array(p).T
    line(957+x*1.16,279-y*1.125,colors[ci],3.3)
label(1078,343,"异常单元数相对基线\n的变化（%）",19)
label(868,167,"信号强度相对基线\n的变化（%）",19,rot=90)
label(1083,84,"相关系数 = 0.41\n显著性 = 0.00351",18,"left")

# d. 两个窗口内七条局部信号轨道
for x,name in [(1355,"110 千单位（区段 6）"),(1656,"40 千单位（区段 11）")]:
    label(x+145,17,name,18)
    line([x,x,x+291],[44,364,364],w=2.6)
    line([x+7,x+282],[32,32])
    for u,d in [(x+3,1),(x+287,-1)]:
        ax.add_patch(Polygon([(u,32),(u+15*d,26),(u+12*d,32),(u+15*d,39)],fc="black",lw=0))
    t=np.linspace(0,1,730)
    def peak(mu,width):
        return np.exp(-.5*((t-mu)/width)**2)
    for row in range(7):
        b=86+45.7*row
        col=colors[2 if row==0 else 10 if row%2==0 else 11]
        if x==1355:
            a=.085+.31*peak(.245,.05)+.18*peak(.297,.008)+.2*peak(.177,.018)+.25*peak(.466,.029)
            a+=peak(.469,.006)*[0,.95,0,1.7,0,2.3,0][row]
            a+=.07*peak(.66,.024)
        else:
            a=.12+.54*peak(.13,.016)+.23*peak(.065,.024)+.24*peak(.47,.042)
            a+=.28*peak(.45,.004)+.22*peak(.44,.005)
            a+=peak(.48,.006)*[0,.6,.05,.94,.25,1.5,.63][row]
            if row in [3,4]:
                a+=.48*peak(.446,.044)+.32*peak(.524,.008)
        z=a*(rng.gamma(2,.25,len(t))+.36)
        z=np.convolve(z,[.25,.5,.25],"same")
        z=z/z.max()*([14,39,9,39,10,39,14] if x==1355 else [21,30,6,39,14,39,23])[row]
        ax.fill_between(x+2+286*t,b,b-z,color=col,lw=.35)
    for start,end,n in ([(27,35,2),(122,158,8),(187,280,25)] if x==1355 else [(33,47,5),(124,141,5),(152,276,22)]):
        line([x+start,x+end],[374]*2,"blue",.65)
        for pos in np.linspace(start,end,n):
            h=rng.uniform(4,12)
            rect(x+pos,374-h/2,rng.choice([.5,.7,1.2,4]),h,"blue")
    label(x+128,394,"模块一" if x==1355 else "模块二",20)
label(1348,64,"常规状态",18,"right")
for k,num in enumerate([1,5,8]):
    yy=135+91.5*k
    line([1306]*2,[yy-40,yy+40])
    label(1300,yy,f"样本{num}",18,"right")
    label(1348,yy-29,"初始",17,"right")
    label(1348,yy+18,["部分","完全","部分"][k],17,"right")
label(1966,208,"采样信号强度（0–50）",19,rot=90)

# e. 分组计数
frame(994,681,227,229,[],range(0,41,10),3,40)
for i,(num,up,down) in enumerate([(1,8.8,35.2),(5,2.7,33.5),(8,1.3,35)]):
    x=1031.5+i*75.7
    for offset,value,ci in [(-19.5,up,1),(2.5,down,8)]:
        rect(x+offset,681-5.72*value,17.3,5.72*value,colors[ci])
    label(x,706,f"样本{num}",19)
for x in np.linspace(994,1221,4):
    line([x,x],[681,688])
label(902,566,"调节后发生变化的\n信号簇数\n（×1,000）",19,rot=90)
for x,ci,s in [(1033,1,"升高"),(1112,8,"降低")]:
    rect(x,432,19,14,colors[ci])
    label(x+24,439,s,19,"left")

# f. 平均信号
frame(1375,681,238,221,[],[],1,1)
for i in range(4):
    y=642-i*51
    line([1371,1375],[y,y])
    label(1368,y,str(i/100) if i else '0',19,'right')
for x,s in [(1375,"−2 千"),(1428,"起点"),(1559,"终点"),(1613,"2 千")]:
    line([x,x],[681,689])
    label(x,703,s,18)
label(1302,570,"平均信号强度",20,rot=90)
label(1495,447,"全部区段 ± 2 千单位",19)
for ci,title,y,pts in [
    (9,"调节后",510,[(0,613),(8,607),(17,585),(26,580),(31,565),(35,568),(41,562),(47,586),(52,613),(55,605),(66,637),(92,664),(110,668),(125,665),(155,668),(181,655),(185,634),(189,656),(205,654),(230,658),(238,655)]),
    (1,"初始状态",482,[(0,524),(9,514),(16,500),(29,493),(35,501),(41,520),(51,632),(55,598),(60,587),(68,582),(90,594),(103,604),(122,607),(156,618),(182,614),(185,608),(190,620),(196,611),(221,605),(233,608),(238,603)])]:
    line([1440,1470],[y,y],colors[ci],3.3)
    label(1481,y,title,19,"left")
    t=np.arange(239)
    a,b=np.array(pts).T
    line(1375+t,np.interp(t,a,b)+rng.normal(0,1.5,len(t)),colors[ci],3.3)

# g. 带零值聚集的双变量偏差分布
line([1743,1743,1951],[447,647,647],w=1.6)
for i in range(-4,5,2):
    x,y=1850+19.8*i,545-19*i
    line([x,x],[647,651],w=1.5)
    line([1739,1743],[y,y],w=1.5)
    label(x,664,str(i),18)
    label(1733,y,str(i),18,"right")
label(1849,701,"指标甲计数变化\n（×1,000）",18)
label(1679,551,"指标乙计数变化\n（×1,000）",18,rot=90)
n=4200
a=rng.exponential(.48,n)
b=rng.exponential(.37,n)
a[:900]=0
b[:900]=rng.normal(0,.74,900)
a[900:970]*=3
b[970:1040]*=3
x=1850-19.8*a+rng.normal(0,np.where(a==0,.32,3.2))
y=545-19*b+rng.normal(0,np.where(a==0,1,2.2))
sel=(x>1745)&(y>450)&(y<641)
ax.scatter(x[sel],y[sel],s=2.3,color="black",alpha=.29,linewidths=0)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

