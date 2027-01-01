# -*- coding: utf-8 -*-
"""双层信号分布、稳定性与衰减对照。数值为图上估读，非实测记录。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patches as m
from matplotlib.transforms import Affine2D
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

def colors():
    c = ["#0000ff","#5959f7","#8e8efb","white","#fe8181","#f74040","#ff0000"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        c = [p[i%len(p)] if i!=3 else "white" for i in range(7)]
    elif os.getenv("NMA_FIG_CMAP"):
        c = list(plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.03,.97,7)))
    return c+["#bcbcbe"]

C = colors()
fig=plt.figure(figsize=(2896/240,2949/240),dpi=240)
ax=fig.add_axes([0,0,1,1],xlim=(0,2896),ylim=(2949,0))
ax.set_axis_off()
ink="#171717"
def txt(x,y,s,n=25,b=True,a="center",rot=0):
    ax.text(x,y,s,fontsize=n*.3,ha=a,va="center",rotation=rot,
            fontweight="bold" if b else "normal",linespacing=1.0,zorder=6)
def line(x,y,u,v,w=3,c=ink):
    ax.plot([x,u],[y,v],lw=w*.3,color=c,solid_capstyle="round",zorder=1)
def rect(x,y,w,h,c,e=ink,l=2,r=0,d=0):
    p=m.FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",
                       facecolor=c,edgecolor=e,lw=l*.3)
    if d:
        p.set_transform(Affine2D().rotate_deg_around(x+w/2,y+h/2,d)+ax.transData)
    ax.add_patch(p)
def oval(x,y,w,h,c,e=ink,l=2,d=0):
    ax.add_patch(m.Ellipse((x,y),w,h,angle=d,fc=c,ec=e,lw=l*.3))
def heading(x,y,s,i):
    txt(x,y+28,s,42)
    txt(x,y+89,"变化率（%）" if i==2 else "对数倍数",29)
    for sign in [-1,1]:
        txt(x+sign*357,y+84,("稳定性降低" if sign<0 else "稳定性提高") if i==2 else
            ("下调" if sign<0 else "上调"),32)
        ax.arrow(x+sign*98,y+106,sign*491,0,width=3.5,head_width=29,
                 head_length=25,length_includes_head=True,fc="black",ec="none")
    labels=["＞50","25 - 50","10 - 25","0 - 10"] if i==2 else ["＞1","0.5 - 1","0.15 - 0.5","0 - 0.15"]
    for j in range(7):
        u=x+179*(j-3)
        rect(u-89.5,y+124,179,52,C[j],"none",0)
        for k in (124,167):
            line(u,y+k,u,y+k+9,3.5,"black")
        txt(u,y+205,labels[min(j,6-j)],31)
    rect(x-626.5,y+124,1253,52,"none","black",4)

def schematic(i,dx,dy):
    # 三幅图共用结构，离散编号依次为强负到强正，7 为灰色。
    def code(seq): return C[int(seq[i])]
    def t(x,y,s,n=24,r=0): txt(x+dx,y+dy,s,n,rot=r)
    def l(x,y,u,v,w=7,c=ink): line(x+dx,y+dy,u+dx,v+dy,w,c)
    def box(x,y,w,h,k,r=7,b=2,d=0): rect(x+dx,y+dy,w,h,code(k),ink,b,r,d)
    def pill(x,y,w,k,s):
        box(x-w/2,y-19,w,38,k,19,3.6)
        t(x,y-1,s,22)
    rect(38+dx,536+dy,1400,540,"#f6f6f6","none",0)
    rect(38+dx,1076+dy,1400,106,"#d1d4d6","none",0)
    for x in np.linspace(48,1427,67):
        for yy,sg in [(537,1),(622,-1)]:
            for side in [-1,1]:
                l(x+side*2,yy,x+side*4,yy+sg*27,3,"#bbbbbb")
                l(x+side*4,yy+sg*27,x+side*7,yy+sg*39,3,"#bbbbbb")
            oval(x+dx,yy+dy,21,18,"#888888","none",0)
    for x in np.linspace(40,1356,13):
        rect(x+dx,dy+1078,80,9,"#999999","#666666",3.5,5)
    t(1340,641,"系统外边界",22)
    t(1322,1055,"系统内边界",22)
    for x,k in zip([71,115,257,301],["333","433","433","333"]):
        l(x,471,x,596,8)
        box(x-16.5,421,33,54,k,5)
        l(x,605,x+(-18 if x==257 else 15 if x==115 else 0),628,2.5)
    for x,s in zip([69,132,236,301],["端口1","端口2","端口3","端口1"]):
        t(x,641,s,20)
    l(163,485,208,485,8)
    for x,sg in [(163,1),(208,-1)]:
        l(x,454,x,600,8)
        box(x-18,390,36,75,"537")
        xx=x-18
        pts=[(xx,303),(xx+8,306),(xx+16,304),(xx+22,299),(xx+29,304),(xx+36,306),(xx+36,387),(xx+32,391),(xx+4,391),(xx,387)]
        ax.add_patch(m.Polygon(np.array(pts)+[dx,dy],fc=C[7],ec=ink,lw=.78))
        q=x+sg*12.5
        l(q,560,q,680,8)
        box(q-7,676,14,113,"331")
        t(x-56*sg,367,"主路"+("1" if sg==1 else "2"),22)
        l(x-43*sg,383,x-25*sg,406,2.5)
    t(185,800,"端口4",21)
    pill(119,707,94,"343","信号7")
    pill(253,759,94,"343","信号7")
    for x,y,k,s in [(319,306,"333","甲"),(361,289,"433","乙")]:
        l(x+9,y+28,x+31,y+100,8)
        l(x+31,y+100,x+31,632,8)
        box(x-18,y-35,36,70,k,6,4,-17)
        t(x,y-9,s,23,16)
    t(321,249,"双路",21,20)
    pill(370,645,71,"543","节点1")
    pill(391,706,71,"237","节点2")
    box(443,512,20,326,"221",10,3.5)
    t(450,491,"通道",24)
    l(502,338,502,714,7)
    for y,h,w in [(315,39,23),(375,49,33),(425,49,33),(476,48,33),(635,48,19),(690,48,19)]:
        box(502-w/2,y,w,h,"543",w/2)
    t(505,296,"通道8")
    l(568,521,610,521)
    for x in [570,610]:
        l(x,480,x,669)
        box(x-19,425,36,73,"335",10,3.5)
    t(590,399,"通道2")
    for x,k,s in [(696,"537","通道1"),(820,"337","通道3")]:
        for sg in (-1,1):
            u=x+sg*7.5
            l(u,663,u,501,5.7)
            l(u,501,u+sg*3,494,5.7)
            l(u+sg*3,494,u-sg*5,483,5.7)
            box(x+sg*30-13,429,26,67,k,13,2.4,sg*38)
        t(x,410,s)
    l(909,467,909,666)
    box(889,393,41,83,"447",20,3)
    t(909,364,"通道4")
    def branch(x,y,end,k,angle):
        box(x-6,y,12,end-y,k,6,2.5)
        oval(x+dx-np.sign(angle)*12,dy+y-1,56,33,code(k),ink,2.5,angle)
        l(x,y-6,x,y+13,9,code(k))
    branch(989,446,672,"017",34)
    branch(1020,446,672,"017",-34)
    t(1005,399,"通道5")
    box(1179,425,12,270,"133",6,2.6)
    oval(1185+dx,425+dy,78,45,code("133"),ink,2.4)
    l(1185,437,1185,451,9,code("133"))
    branch(1166,426,686,"237",34)
    branch(1203,426,666,"537",-34)
    branch(1362,435,629,"637",34)
    for x,y,s in [(1090,368,"通道6乙"),(1182,348,"通道6甲"),(1284,366,"通道6丙"),(1380,396,"通道9")]:
        t(x,y,s,23)
    for a in [(1100,392,1117,407),(1184,367,1185,398),(1269,387,1248,412)]: l(*a,3)
    oval(734+dx,869+dy,336,337,"white","#939393",6.5)
    oval(734+dx,869+dy,336,337,"none","#c1c1c1",3)
    for x,y,d in [(637,788,13),(673,778,-5)]: box(x-10,y-34,20,68,"553",10,2,d)
    t(657,836,"信号1")
    cloud=[(-36,-5),(-14,-25),(12,-29),(38,-10),(6,-2),(-36,29),(-14,19),(12,30),(34,16)]
    for x,y,k,s,pts in [
        (789,784,"632","信号2",cloud),(659,919,"135","信号3",[(-41,-4),(-20,-25),(6,-28),(23,-8),(-5,-1),(-27,16),(17,24),(45,16)]),
        (800,921,"366","信号4",[(-40,5),(-18,-12),(-2,-31),(30,-29),(15,-1),(51,11),(-7,17),(-32,32),(30,32)]),
        (1097,789,"137","信号5",cloud),(1242,789,"007","信号6",cloud),
        (1097,954,"007","信号8",cloud),(1242,954,"007","信号9",cloud)]:
        for a,b in pts: oval(dx+x+a,dy+y+b,20.5,20,code(k),ink,1.8)
        t(x,y+56,s)
    for j,(x,k) in enumerate(zip([239,332,426,671,872,1073,1167,1260],["113","007","213","677","443","317","317","317"])):
        pill(x-(3 if i else 0),1133-4*(i==1),90,k,f"模块{j+1}")

for i,(dx,dy,s) in enumerate([(0,0,"输入信号丰度"),(1426,0,"输出信号丰度"),(0,1227,"输出信号半衰期")]):
    heading([730,2163,736][i],dy,s,i)
    schematic(i,dx,dy)
for x,y,s in [(0,30,"甲"),(1441,30,"乙"),(0,1255,"丙"),(1441,1255,"丁"),(0,2475,"戊")]:
    txt(x,y,s,54,True,"left")

# 每行依次给出局部坐标系、刻度、标注点、普通点和区段。
gray="#999999"
for x,k,s in [(1878,gray,"已识别"),(2047,C[6],"上调"),(2251,C[0],"下调")]:
    oval(x,1255,31,31,k,"none",0)
    txt(x+25,1252,s,24,True,"left")

def stems(title,x,y,w,sx,sy,xt,yt,marked,ordinary,blocks):
    txt(x,y-161,title,28,True,"left")
    txt(x-40,y-66,"位置评分",19,False,rot=90)
    txt(x+w/2,y+77,"序列位置（单位）",18,False)
    for v in yt:
        q=y-v*sy
        line(x,q,x+w,q,1.2,"#d3d3d3" if v else ink)
        txt(x-5,q,f"{v:.1f}" if yt[1]==.5 else str(v),16,False,"right")
    line(x,y+44,x+w,y+44,1.2)
    for v in xt:
        p=x+v*sx
        line(p,y+44,p,y+48,1)
        txt(p,y+56,str(v),16,False)
    for a,b,s in blocks:
        rect(x+a*sx,y+7,(b-a)*sx,30,"#d7d7d7","#555555",1.2)
        if s=="接":
            line(x+(a+b)*sx/2,y+22,x+b*sx+5,y+29,1)
            txt(x+b*sx+6,y+27,"接",12,False,"left")
        else:
            txt(x+(a+b)*sx/2,y+21,s,13,False)
    for pos,v,k,off in marked+[(pos,v,None,0) for pos,v in ordinary]:
        u,q=x+pos*sx,y-v*sy
        c=C[k] if k is not None else gray
        line(u,y-1,u,q,3.7,c)
        oval(u,q,14.5,14.5,c,"none",0)
        if k is not None: txt(u+off,q-22,f"位{pos}",17)

a=[0,.5,1,1.5]
stems("通道3",1505,1481,663,2.974,82.5,[50,100,150,200],a,
      [(203,1.56,0,0)],[(213,.94)],[(38,139,"特征段甲"),(161,181,"连接")])
stems("信号4",2219,1481,676,2.75,47,[50,100,150,200],[0,1,2],
      [(92,2.74,0,0)],[],[(21,245,"处理段一")])
stems("通道2",1505,1756,663,3.303,74.5,[50,100,150],a,
      [(69,1.39,0,-5),(78,1.73,0,3)],[],[(29,133,"特征段甲"),(142,162,"连接")])
stems("通道6甲",2219,1756,674,2.44,37.1,[100,200],[0,1,2,3],
      [(92,3.48,0,0),(102,2.73,0,10)],[],[(20,84,"单元一"),(124,188,"单元二"),(244,263,"连接")])
stems("通道9",1505,2055,667,1.44,60.4,[100,200,300,400],a+[2.],
      [(204,2.14,6,0)],[],[(131,231,"特征段三"),(240,264,"连接")])
stems("信号7",2229,2055,664,1.071,82.5,[200,400,600],a,
      [(484,1.56,6,0)],[(24,.62),(99,1.08),(193,.40),(217,.34),(326,.68),(377,.31),
                        (455,.95),(556,.48),(603,.33),(613,.21)],
      [(9,101,"区段一"),(163,254,"区段二"),(338,600,"调节段")])
stems("节点2",1505,2326,667,1.067,72.6,[200,400,600],a,
      [(251,1.78,0,0)],[(26,1.06),(51,.50),(106,.76),(150,1.52),(242,.74),(258,1.24),
                         (344,.81),(391,.96),(498,.61),(520,1.06)],
      [(3,110,"前段"),(171,231,"区段三"),(239,338,"区段二"),(363,616,"调节段")])
stems("通道8",2229,2326,664,.508,76.4,[250,500,750,1000,1250],a,
      [(670,1.69,6,0)],[(541,.15),(666,.96),(761,.57),(782,.95),(802,.54),(887,1.02),
                         (1095,1.18),(1151,.51),(1245,.78),(1253,.16),(1258,.45),(1270,.59)],
      [(390,483,"特征1"),(483,577,"特征2"),(577,598,"接"),(652,912,"处理单元\n第一段"),(944,1228,"处理单元\n第二段")])

# 每种工况六条曲线。末端平台和指数时间常数由图形估计。
decays=[
    ("端口4",4.8,6.6,[(.14,7),(.11,6),(.12,6.9),(.09,8),(.125,7.5),(.13,6.7)],
     [(.11,10.8),(.09,8),(.105,9.4),(.10,9),(.115,8.5),(.11,11)]),
    ("通道2",9.6,8.4,[(.20,12.8),(.18,14.4),(.16,12.5),(.14,14),(.155,13.4),(.19,14.9)],
     [(.09,12),(.135,10),(.08,10.8),(.12,11.5),(.11,12.8),(.13,12.4)]),
    ("信号4",8.4,5.6,[(.27,11.5),(.225,10.4),(.25,11.3),(.20,11.6),(.195,11),(.21,11.6)],
     [(.09,8),(.11,8.5),(.085,7.4),(.12,8.4),(.13,8.6),(.095,8.5)]),
    ("信号3",8.9,6.3,[(.205,13.5),(.19,10.3),(.18,11.3),(.19,12.8),(.185,12.3),(.175,11.1)],
     [(.095,8.8),(.075,7),(.145,8.7),(.165,10.1),(.12,9.1),(.16,8.6)])]
rng=np.random.default_rng(9056)
markers=["o","^","s","D","s","o"]
for i,(title,h1,h2,group1,group2) in enumerate(decays):
    x=[187,772,1363,1946][i]
    w=[516,518,519,520][i]
    y=2524 if i<2 else 2522
    ht=2869-y
    rect(x,y-49,w,49,"#c6c7c9","black",4.7)
    txt(x+w/2,y-25,title,32)
    rect(x,y,w,ht,"none","black",4.7)
    for j in range(5):
        u=x+w*j/4
        q=y+ht*j/4
        line(u,2869,u,2882,4.7,"black")
        line(x-13,q,x,q,4.7,"black")
        txt(u,2901,str(20*j),26)
        if not i: txt(x-17,q,f"{100-j*25}%",28,True,"right")
    txt(x+w/2,2928,"时间（小时）",27)
    if not i: txt(87,2696,"轻重信号比",28,rot=90)
    for j,s in enumerate(["显著性 < 0.0001",f"持续：{h1} 小时",f"再激励：{h2} 小时"]):
        txt(x+259,y+20+j*34,s,29,j==0,"left")
    for g,group in enumerate([group1,group2]):
        for j,(plateau,tau) in enumerate(group):
            xx=np.linspace(0,72,220)
            obs=np.array([0,1,2,4,8,12,16,24,36,48,60,72])
            def decay(t):
                return plateau+(1-plateau)*np.exp(-t/tau)
            noise=rng.normal(0,np.interp(obs,[0,4,12,36,72],[0,.027,.032,.018,.009]))
            yy=np.clip(decay(obs)+noise,0,1)
            ax.plot(x+w*xx/80,2869-ht*decay(xx),lw=.65,color="black",
                    ls="-" if g else (0,(2.5,1.5)),zorder=2)
            ax.plot(x+w*obs/80,2869-ht*yy,ls="none",marker=markers[j],ms=3.3,
                    markerfacecolor="none" if j>3 else "black",markeredgecolor="black",
                    markeredgewidth=1.15 if j>3 else 0,zorder=3)
txt(2556,2560,"样本",33)
line(2507,2578,2605,2578,3,"black")
for j,mk in enumerate(markers):
    x,y=2520+51*(j%2),2601+34*(j//2)
    txt(x,y,str(j+1),27)
    ax.plot(x+21,y,marker=mk,ms=4.5,mfc="none" if j>3 else "black",mec="black",mew=1.3 if j>3 else 0)
for j,s in enumerate(["持续","再激励"]):
    y=2709+34*j
    ax.plot([2510,2548],[y,y],color="black",lw=.65,ls="-" if j else (0,(2.5,1.5)))
    txt(2558,y,s,26,False,"left")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
