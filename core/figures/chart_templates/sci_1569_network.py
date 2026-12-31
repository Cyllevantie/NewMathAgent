# -*- coding: utf-8 -*-
"""十面板信号对比。坐标按版面尺寸标定，未列出的观测值由固定种子近似。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle, FancyArrowPatch
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def _resolve_colors():
    colors = ["#e91926","#70b8ea","#009745","#ffa912","#172194","#5b338f",
              "#b2abd4","#e36122","#dadada","#555555","#d14647","#80b9e2",
              "#9ac49f","#d4d4d7","#ba272e","#f1bb1e","#808083","#446e52"]
    cm = LinearSegmentedColormap.from_list("intensity",["#ffffff","#ffdc20","#ff7520","#b71920"])
    if os.getenv("NMA_FIG_CMAP"):
        cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors = list(cm(np.linspace(.05,.96,len(colors))))
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
    return colors, cm

colors, cmap = _resolve_colors()
red,blue,green,gold,navy,purple,lilac,orange,gray,dk,rose,sky,leaf,silver,wine,yellow,ash,pine = colors
rng = np.random.default_rng(9124)
fig = plt.figure(figsize=(12,1130/150),facecolor="white")
ax = fig.add_axes([0,0,1,1], xlim=(0,1800), ylim=(1130,0))
ax.axis("off")
def label(x,y,s,size=19,c="black",align="center",bold=False,angle=0):
    ax.text(x,y,s,fontsize=size*.48,ha=align,va="center",color=c,
            weight="bold" if bold else "normal",rotation=angle,zorder=12)
def line(x,y,c="black",w=1.5,style="-",z=3):
    ax.plot(x,y,color=c,lw=.48*w,ls=style,solid_capstyle="butt",zorder=z)
def rect(x,y,w,h,c,edge="none",lw=1,style="-"):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw*.48,ls=style,zorder=3))
def oval(x,y,w,h,c="white",edge="black",lw=1,z=5):
    ax.add_patch(Ellipse((x,y),w,h,fc=c,ec=edge,lw=.48*lw,zorder=z))
def arrow(x,y,u,v,dash=False,rad=0):
    ax.add_patch(FancyArrowPatch((x,y),(u,v),arrowstyle="Simple,tail_width=0.8,head_width=4,head_length=5",
                  connectionstyle=f"arc3,rad={rad}",lw=0,color="black",zorder=4))
    if dash:
        # 用白色间隙标出间接连接
        line([x,u],[y,v],"white",2.7,(0,(3,4)),5)
def peak(t,m,s):
    return np.exp(-.5*((t-m)/s)**2)
def axis(l,r,t,b,maximum,ticks,dec=False):
    line([l,l,r],[t,b,b],w=1.9)
    for a in ticks:
        y=b-(b-t)*a/maximum
        line([l-8,l],[y,y],w=1.7)
        label(l-11,y,f"{a:.1f}" if dec else str(a),18,align="right")
def trace(l,r,b,h,c,center,spread,noise=1):
    x=np.arange(l,r+.5,.5)
    a=peak(x,center,spread)*.79+.19*peak(x,center+2,spread*.23)
    a+=noise*np.interp(x,x[::6],rng.random(len(x[::6]))**3)*.105
    a+=peak(x,center,spread*1.35)*rng.random(len(x))*.1
    y=np.convolve(np.pad(a,4,mode="edge"),np.ones(9)/9,mode="valid")
    ax.fill_between(x,b,b-h*y,color=c,lw=0)
    line([l,r],[b,b],c,.8)

for x,y,s in [(22,20,"A"),(569,20,"B"),(1120,20,"C"),(570,370,"D"),(856,370,"E"),
              (1320,368,"F"),(24,758,"G"),(384,758,"H"),(921,758,"I"),(1238,758,"J")]:
    label(x,y,s,34,"#201c1d",bold=True)

# A  区间、离散观测和九层信号
for x,s,c in [(112,"区间 1","#aaaaaa"),(290,"模块 2","black"),(481,"区间 3","#aaaaaa")]:
    label(x,48,s,18,c,bold=(x==290))
for a,b,marks,c in [(84,107,[84,90,96,99,101,104,106],"#bbbbbb"),
                    (154,415,[155,157,160,162,166,172,178,220,243,246,261,265,269,320,342,361,373,379,382,394,406,410,413],"#17141b"),
                    (508,514,[508,514],"#bbbbbb")]:
    line([a,b],[81,81],c,1)
    for p in marks:
        line([p,p],[66,95],c,2.6 if p in (160,379,382,410,413) or a!=154 else 1.3)
rect(225,56,13,47,"none","black")
line([91,225,238,532],[131,103,103,130],w=1)
label(313,133,"位点 17834140",17)
axis(91,535,154,319,15,range(0,16,5))
label(38,231,r"$-\log_{10}P$",18,angle=90)
for x in range(131,465,82):
    line([x,x],[319,325])
label(133,338,"57.384")
label(462,338,"57.392")
line([91,534],[236,236],w=1,style=(0,(1.5,1.5)))
line([312.5,312.5],[154,720],w=.9,style=(0,(3,3)),z=7)
xx=np.r_[rng.uniform(108,519,109),rng.normal(409,26,54)]
yy=312-np.minimum(rng.exponential(4,len(xx)),15)-peak(xx,440,34)*rng.random(len(xx))*5
dots=list(zip(xx,yy,[gray]*len(xx)))
dots.extend((x,y,red) for x,y in [(213,150),(234,150),(278,178),(334,181),(339,156)])
dots.extend((x,y,"#4263b1") for x,y in [(167,310),(205,311),(229,242),(324,285),(342,285),(395,252),(459,311)])
dots.extend((x,y,gray) for x,y in [(227,274),(443,284),(450,288),(459,285),(498,284)])
for x,y,c in dots:
    oval(x,y,6.6,6.6,c,lw=1.85)
ax.scatter([312.5],[152],marker="D",s=10,c=[purple],edgecolors="black",linewidths=1.2,zorder=8)
label(119,175,"位点 80093687",16,ash,"left")
label(119,198,"R²=1.0",18,ash,"left")
line([200,213],[164,151],ash,1)
label(423,146,"r²",17)
for i,c in enumerate([red,gold,"#51b852","#5acadd","#4869ad"]):
    oval(444,146+i*18,11,11,c)
    label(455,146+i*18,f"{.8-i*.2:.1f} – {1-i*.2:.1f}",16,c="black",align="left")
label(37,534,"综合信号 / 分层信号（标准化强度）",18,angle=90)
for i,(h,s,val) in enumerate(zip([31,35,22,18,14,5,3,4,2],[5,13,9,10,13,10,8,9,5],[370,52,29,29,20,8,5,3,1])):
    b=398+i*40.2
    col=leaf if i%2==0 else silver
    ink=pine if i%2==0 else dk
    trace(91,534,b,h,col,311,s,2.4 if i>1 else 1.1)
    if i in [0,2]:
        u=np.arange(435,490)
        ax.fill_between(u,b,b-(5 if not i else 11)*peak(u,471 if not i else 465,2 if not i else 6),color=col,lw=0)
    line([86,91,91],[b-35,b-35,b],w=2)
    label(83,b-35,400 if not i else 60,18,ink,"right")
    label(105,b-20,"总信号" if not i else f"分量 {i}",18,ink,"left")
    label(534,b-20,val,18,ink,"right")

# B  状态转换网络
label(619,49,"信号可达性",19,align="left")
label(619,73,"位点 17834140",18,align="left",bold=True)
for i in range(100):
    rect(1051,44+i*.87,18,1,cmap(1-i/100))
rect(1051,44,18,87,"none","black")
label(1035,87,"可达性",17,angle=90)
for edge in [(883,88,883,119),(867,143,772,216),(899,143,954,170),(950,180,885,206),
             (983,191,1002,210),(1000,243,991,277),(1017,242,1034,271),
             (742,235,666,280),(747,240,707,281),(754,243,738,281),(765,243,777,281),
             (866,244,862,281),(887,245,901,278),(902,237,941,275)]:
    arrow(*edge)
for x,y,u,v in [(863,133,773,167),(777,179,849,201),(965,199,955,276),(774,237,818,280)]:
    line([x,u],[y,v],w=1.7,style=(0,(4,5)))
    arrow(u+.16*(x-u),v+.16*(y-v),u,v)
theta=np.linspace(.8,5.5,100)
line(847+14*np.cos(theta),71-14*np.sin(theta),w=1.8)
arrow(852,84,867,76)
t=np.linspace(0,1.48,90)
line(900+112*np.sin(t),70+147*(1-np.cos(t)),w=1.7,style=(0,(5,5)))
arrow(1011,192,1012,209)
nodes=[(883,70,.99,885,42),(883,133,.96,855,112),(757,174,.72,760,147),(867,195,.26,811,222),
       (967,180,.66,970,154),(758,225,.01,720,224),(849,225,.30,811,225),
       (886,225,.04,889,255),(1006,225,.38,1045,224)]
for i,(x,y,a,tx,ty) in enumerate(nodes):
    oval(x,y,31,31,cmap(a),"black",1.3)
    oval(x,y,24,24,"none","black",.9)
    if i not in (3,7):
        label(tx,ty,"状态"+str(i+1),16)
for i,x in enumerate([656,697,738,779,823,865,906,951,996,1049]):
    t=np.linspace(0,2*np.pi,160)
    if i<4:
        for a in (1,.7):
            oval(x,297,36*a,29*a,cmap(.025 if i!=1 else 0))
    elif i<7:
        r=1+(.31 if i==4 else .13)*np.cos((7+i%2)*t)
        line(x+17*r*np.cos(t),296+15*r*np.sin(t),w=1)
        oval(x,296,20,20)
    elif i==7:
        oval(x,296,45,35)
        oval(x,296,32,25)
        for a in range(17):
            oval(x+rng.uniform(-4,17),rng.uniform(282,302),3.8,3.8)
    elif i==8:
        for u,v in [(-9,-8),(10,-4),(-4,9)]:
            oval(x+u,296+v,17,17,cmap(.05))
            oval(x+u,296+v,13,13,cmap(.05),dk,.7)
    else:
        oval(x,292,58,45)
        for a in range(8):
            oval(x+12*np.cos(a*1.9),296+8*np.sin(a*1.9),12,9)
    label(x,325,"类"+str(i+1),16)

# C  跨区间联系
line([1307,1624],[59,59],w=1)
for x in [1307,1624]:
    line([x,x],[51,67],w=1)
label(1472,40,"132 千单位",21)
label(1461,92,"双通道相关系数 r=0.65",21,navy)
label(1655,106,"位点 17834140",20)
label(1289,161,"模块 2",20,align="right")
u=np.linspace(0,1,180)
line(1311+305*u,149-32*4*u*(1-u),navy,1.4,(0,(5,5)))
for x in np.arange(1302,1783,3.6):
    line([x,x+1.5,x],[156,158,161],w=.7)
for x in (1303,1305,1316,1660):
    line([x,x],[152,165],w=1.7)
line([1628,1628],[125,138])
rect(1622,137,12,121,"none","black",1,(0,(3,3)))
x=np.arange(1297,1786,.2)
p=rng.random(len(x))*.8
for m,h,s in [(1301,18,1),(1373,39,.55),(1382,16,.7),(1398,19,.7),(1505,24,.45),
              (1547,17,.5),(1606,55,.59),(1628,65,.45),(1637,11,.5),(1678,32,.48),
              (1751.5,66,.52),(1758.7,51,.57),(1764,51,.53)]:
    p+=peak(x,m,s)*h
for m in rng.uniform(1298,1785,74):
    p+=peak(x,m,.45)*rng.uniform(1,6)
ax.fill_between(x,248,248-p,color=red,lw=0)
line([1297,1785],[248,248],red,.8)
line(1301+461*u,258+53*4*u*(1-u),w=1.4)
line(1628+134*u,258+14*4*u*(1-u),w=1.4)
label(1288,238,"状态 1 · 通道 1",20,red,"right")
label(1288,271,"状态 1 / 状态 2",20,align="right")
label(1288,298,"区间耦合强度",20,align="right")

# D、E、I、J 共用带独立重复观测的柱状图
def bars(l,r,t,b,top,values,errs,points,cols,names,stars,xt,start=0):
    axis(l,r,t,b,top,np.arange(0,1.01,.2) if top==1 else range(0,3001,500),top==1)
    span=(b-t)/top
    for i,(v,e,obs,c,name,star) in enumerate(zip(values,errs,points,cols,names,stars)):
        x=xt[i]
        y=b-v*span
        rect(x-19.5,y,39,b-y,c,"black",1.8)
        line([x,x],[b,b+9],w=1.7)
        if e:
            line([x,x],[y-e*span,y+e*span],w=1.7,z=6)
            for k in (-1,1):
                line([x-11,x+11],[y+k*e*span]*2,w=1.7,z=6)
        for dx,val in zip(np.linspace(-15,15,len(obs)) if not e or top!=1 else [0,-7,7,0],obs):
            oval(x+dx,b-val*span,9.5,9.5,"white",lw=1.35,z=8)
        if star:
            label(x,min(y-e*span,b-max(obs)*span)-20,star,21,bold=True)
        if name:
            label(x-12,b+start,name,17,angle=45)
label(709,389,"增强区调节\n标准工况下的样本",18)
label(595,551,"模块 2 相对输出",18,angle=90)
bars(655,815,458,642,1,[1,.65,.59],[0,.055,.105],[[1]*3,[.746,.64,.58],[.79,.56,.43]],
     [gray,lilac,purple],["对照组","增强 1","增强 2"],["","*","**"],[685,735,784],47)
label(1108,390,"不同方案的响应测试\n标准工况下的样本",18)
label(877,551,"信号几何平均值",18,angle=90)
bars(954,1164,473,642,3000,[492,1830,2640,2270],[40,45,70,42],
     [[481,510,487],[1834,1860,1836],[2560,2702,2680],[2205,2310,2275]],
     [ash,yellow,wine,sky],[""]*4,[""]*4,[984,1034,1084,1134])
for l,r,t,b1,b2 in [(984,1032,469,600,522),(1036,1082,469,522,477),
                    (1086,1134,469,477,496),(1036,1134,447,449,449)]:
    line([l,l,r,r],[b1,t,t,b2],w=.85)
    label((l+r)/2,t-6,"****",20,bold=True)
for y,s,vals in [(666,"模块 2 启动区",["空载","+","+","+"]),(693,"增强区",["−","−","+[甲]","+[乙]"])]:
    label(950,y,s,17,align="right")
    for j,v in enumerate(vals):
        label(984+j*50,y,v,17,[red,blue][j-2] if y==693 and j>=2 else "black")
def distribution(l,r,b,modes,amps,widths,c,h):
    x=np.linspace(l,r,320)
    a=sum(k*peak(x,m,w) for k,m,w in zip(amps,modes,widths))
    a*=np.interp(x,x[::5],rng.uniform(.93,1.07,len(x[::5])))
    if l==1173:
        a[x<1192]=0
    y=b-h*a
    ax.fill_between(x,b,y,fc=c,alpha=.32,lw=0,zorder=4)
    line(x,y,c,1.2,z=6)
for i,(c,m,w) in enumerate(zip(["black",yellow,wine,sky],[1194,1220,1225,1228],[8,14,13,13])):
    b=554+29*i
    distribution(1173,1297,b,[m,m+9,m-21],[.67,.38,.27] if i else [1,.22,0],
                 [w,w*.65,w*.5],c,47 if i else 43)
    if i:
        label(1296,b-14,["1.00","1.58","1.31"][i-1],17,align="right")
label(1297,524,"相对\n强度",17,align="right")
line([1221,1221],[534,643],ash,1,(0,(3,3)),7)
def logticks(l,r,b,xs,labels):
    for a,d in zip(xs[:-1],xs[1:]):
        for j in range(1,10):
            x=a+(d-a)*np.log10(j)
            line([x,x],[b,b+ (6 if j==1 else 3)],w=.9)
    for x,s in zip(xs,labels):
        label(x,b+17,s,17)
logticks(1173,1297,641,[1183,1210,1245,1282],["0","10³","10⁴","10⁵"])
label(1240,694,"信号",18)

# F  符号频率与成对读数
label(1582,389,"模块 3 的偏移量\n双模式样本组",18)
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
from matplotlib.patches import PathPatch
def symbol(x,b,s,h,c):
    path=TextPath((0,0),s,size=1,prop={"family":"DejaVu Sans"})
    box=path.get_extents()
    tr=Affine2D().translate(-box.x0,-box.y0).scale(24/box.width,-h/box.height).translate(x-12,b)
    ax.add_patch(PathPatch(path,transform=tr+ax.transData,fc=c,ec="none"))
for i,(s,h,c) in enumerate(zip("AGAT AAG".replace(" ",""),[52,113,120,126,112,102,38],
                                [green,gold,green,red,green,green,gold])):
    x=1369+25.4*i
    symbol(x,564 if i in [2,3] else 560 if i==4 else 552 if i in (0,6) else 562,s,h,c)
    if i in (0,4,5,6):
        symbol(x,565,"G",2,gold)
        symbol(x,563,"C",2,blue)
        symbol(x,561,"T" if i!=6 else "A",8 if i in (0,6) else 2,red if i!=6 else green)
for i,(c,s) in enumerate([(red,"CGATAAG"),(blue,"CAATAAG")]):
    y=608+i*36
    label(1342,y,["甲","乙"][i],17,c,bold=True)
    for j,ch in enumerate(s):
        label(1369+j*25.4,y,ch,18,c if j==1 else "black",bold=j==1)
rect(1384,593,23,65,"none","black",1.1,(0,(2,2)))
label(1454,692,"位点 17834140",18)
axis(1628,1786,447,642,100,range(0,101,20))
label(1573,543,"位点 17834140 读数占比（%）",17,angle=90)
line([1629,1785],[544,544],dk,.9,(0,(2,2)))
for i,(x,vals) in enumerate(zip([1650,1688,1726,1764],[[50,53,50,53,51],[50,48,51,50,48],
                                                    [61,64,60,56,59,68],[40,37,40,32,44,41]])):
    c=blue if i%2 else red
    for j,(dx,v) in enumerate(zip([-11,-5,-3,7,11,6],vals)):
        ax.scatter(x+dx,642-v*1.95,marker="o" if j<3 else "^",s=8,facecolor="white",edgecolor="black",lw=.55,zorder=6)
    y=642-np.mean(vals)*1.95
    line([x-11,x+11],[y,y],c,1.6,z=8)
    line([x,x],[642,651],w=1.7)
    label(x,667,"乙" if i%2 else "甲",17,c,bold=True)
for x,s,txt in [(1650,"无显著性","输入"),(1726,"****","模块 3\n输出")]:
    line([x,x,x+36,x+36],[461,452,452,461],w=.9)
    label(x+18,440,s,13 if x==1650 else 19,bold=x!=1650)
    line([x-10,x+51],[687,687],w=1.8)
    label(x+18,706 if x==1650 else 714,txt,16)
label(1729,489,"61%",18,red)
label(1764,599,"39%",18,blue)

# G  配对散点与比例
label(225,772,"双模式偏移量\n通道 1 读数",18)
axis(121,257,834,1042,100,range(0,101,20))
label(59,935,"通道 1 读数占比（%）",18,angle=90)
for a,b,u,v in [(159,860,218,1017),(154,891,224,987),(165,897,212,980)]:
    line([a,u],[b,v],w=1,style=(0,(3,3)))
    oval(a,b,10,10,"white",red,1.3)
    oval(u,v,10,10,"white",blue,1.3)
for x,y,c,s in [(159,883,red,"甲"),(218,994,blue,"乙")]:
    line([x,x],[1042,1049])
    line([x,x],[y-19,y+19],c)
    for off,k in [(19,10),(-19,10),(0,19)]:
        line([x-k,x+k],[y+off,y+off],c)
    label(x,1061,s,17,c,bold=True)
line([159,217],[836,836],w=1)
label(190,831,"*",20,bold=True)
label(193,1092,"位点 17834140",17)
from matplotlib.patches import Wedge
for left,right,c in [(12,270,rose),(270,372,sky)]:
    ax.add_patch(Wedge((309,929),29,left,right,fc=c,ec="white",lw=.45,transform=Affine2D().scale(1,-1).translate(0,1858)+ax.transData))
label(307,855,"甲读数\n(185)",18)
label(307,1000,"乙读数\n(72)",18)
line([307,314],[887,899],w=1)
line([317,311],[958,970],w=1)

# H  区间结构与处理流程
label(525,761,"位点 17834140",18)
trace(436,633,815,32,silver,526,34,.5)
for y,w,h,c,n,val in [(846,14,37,lilac,1,100),(894,36,37,purple,2,300)]:
    rect(529-w/2,y-h/2,w,h,c)
    label(496,y,f"增强 {n}",22,c,"right",True)
    label(557,y,f"约 {val} 位",21,c,"left")
line([529,529],[790,914],ash,1.8,(0,(2,2)),6)
line([675,864],[796,796],navy,1.8)
rect(705,770,135,46,silver)
label(772,793,"模块 2 区段 1",19)
line([728,746,750,750,753,757,759,759,763,824],[832,832,835,864,868,868,865,830,827,827],orange,1.3)
for y in range(837,866,2):
    line([751,758],[y,y],sky,.65)
for x in range(766,824,3):
    line([x,x],[827,831],navy,.65)
label(769,893,"模块 2 关闭",22,orange,bold=True)
label(457,965,"待测样本组",18)
for x,y in [(443,1002),(471,1015),(447,1031)]:
    oval(x,y,27,27,"#fff5cb","#ddc78b",1.1)
    oval(x,y,14,14,"#f9d49e","none")
label(457,1075,"调整参数\n测试方案差异",17)
arrow(502,1020,549,1020)
label(638,1015,"筛选目标样本\n（标准工况）",18)
line([721,730,730,730],[1021,1021,965,1078],w=1.8)
for y,s in [(965,"序列检测"),(1021,"模块 2\n输出水平"),(1078,"模块 2\n产物丰度")]:
    arrow(730,y,777,y)
    label(787,y if y==965 else y+1,s,18,align="left")

for x,title in [(1093,"模块 2 输出"),(1545,"模块 2 产物丰度")]:
    label(x,772,title+"\n标准工况下的样本",18)
label(974,949,"模块 2 相对输出",18,angle=90)
label(1260,949,"模块 2 相对丰度",18,angle=90)
names=["对照","增强 1","增强 2","关闭组"]
bars(1046,1207,841,1050,1,[1,.79,.745],[0,.068,.11],[[1]*4,[.89,.78,.77,.73],[.87,.81,.69,.62]],
     [gray,lilac,purple],names[:3],["","*","**"],[1076,1127,1177],39)
bars(1327,1544,841,1050,1,[1,.75,.67,.244],[0,.032,.05,.078],
     [[1]*3,[.785,.72,.74],[.725,.62,.68],[.156,.301,.281]],
     ["#e1e1e1",lilac,purple,orange],names,["","**","***","****"],[1358,1409,1461,1512],40)
for a,y in [(1461,833),(1409,853)]:
    line([a,1512],[y,y],w=.9)
    label((a+1512)/2,y-6,"****",20,bold=True)
for i,(c,m,w) in enumerate([(dk,1739,9),(lilac,1735,10),(navy,1731,11),(red,1695,15)]):
    b=911+i*46.3
    distribution(1591,1781,b,[m,m-13,m-35],[1,.19,.03],[w,w*1.55,w*2.3],c,85 if i<2 else 74 if i==2 else 92)
    label(1580,b-23,names[i],17,c,"left")
line([1739,1739],[814,1050],ash,1.4,(0,(5,3)),7)
logticks(1591,1781,1050,[1592,1653,1715,1777],["10²","10³","10⁴","10⁵"])
label(1692,1098,"内部信号强度",18)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)



