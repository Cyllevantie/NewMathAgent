# -*- coding: utf-8 -*-
"""因果结构与多维评估。依据示意图估读的指标仅用于重现版式。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, FancyArrowPatch, PathPatch
from matplotlib.path import Path as Curve
from matplotlib.colors import to_rgb
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus": False, "svg.fonttype": "none",
                     "mathtext.fontset": "stix", "hatch.linewidth": .25})

def colors():
    base = ['#e38e80','#bfbace','#68969d','#5e856f','#bc764f',
            '#d83c22','#41782b','#caecfa','#eae9e9','#b15023']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        p = list(get_palette("auto"))
        base = [p[i%len(p)] for i in range(len(base))]
    if os.getenv('NMA_FIG_CMAP'):
        cmap = plt.get_cmap(os.environ['NMA_FIG_CMAP'])
        base[7:9] = [np.array(cmap(x)[:3])*.34+.66 for x in (.25,.76)]
    return base

pal = colors()
red,green,blue,gray,orange = pal[5:]
scale = .72
fig = plt.figure(figsize=(12.51,7.34))
ax = fig.add_axes([0,0,1,1], xlim=(0,1251), ylim=(734,0))
ax.axis('off')

def txt(x,y,s,f=12,c='black',b=False,h='center',r=0,it=False):
    ax.text(x,y,s,fontsize=f*scale,color=c,weight='bold' if b else 'normal',
            ha=h,va='center',rotation=r,style='italic' if it else 'normal',zorder=8)

def line(x,y,u,v,w=.65,c='black',ls='-'):
    ax.plot([x,u],[y,v],lw=w*scale,color=c,ls=ls,solid_capstyle='butt')

def box(x,y,w,h,fc='none',ec='black',lw=.65,r=0,ls='-',hatch=None):
    opts=dict(facecolor=fc,edgecolor=ec,linewidth=lw*scale,linestyle=ls,hatch=hatch)
    if r:
        p=FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',**opts)
    else:
        p=Rectangle((x,y),w,h,**opts)
    ax.add_patch(p)

def circle(x,y,r,fc='white',w=.85,z=3):
    ax.add_patch(Circle((x,y),r,fc=fc,ec='black',lw=w*scale,zorder=z))

def arrow(x,y,u,v,c='black',w=1,head=6,both=False):
    ax.add_patch(FancyArrowPatch((x,y),(u,v),arrowstyle='<->' if both else '->',
                 mutation_scale=head*scale,shrinkA=0,shrinkB=0,lw=w*scale,color=c,zorder=6))

def brace(a,b,y):
    m=(a+b)/2
    d=min(19,(b-a)/4)
    pts=[(a,y),(a,y+10),(m,y+1),(m,y+12),(m,y+1),(b,y+10),(b,y)]
    ax.add_patch(PathPatch(Curve(pts,[1]+[4]*6),ec='#3d7284',fc='none',lw=.8))

# 三个上方面板与推导方向
for x,w,r in [(140,193,6),(400,204,7),(675,300,13)]:
    box(x,28.5,w,245,gray,'#333333',.7,r,'--')
for i,(x,y) in enumerate([(133,28.5),(399,28.5),(672,28.5),(133,293.5),(133,491)],1):
    circle(x,y,11.2,w=1.1,z=7)
    txt(x,y,str(i),16,b=True)
for y in [280.5,477.5]:
    line(126,y,982,y,1.5,ls=(0,(4.2,3.5)))
for x,s in [(236,'真实物理系统'),(502,'真实因果结构'),(825,'以条件独立关系表示物理定律')]:
    txt(x,42,s,13,b=True)
for x,u,t1,t2 in [(333,400,'实际系统','物理定律'),(605,674,'有向分离','推导')]:
    arrow(x,151.5,u,151.5,'#38698c',.75,4)
    txt((x+u)/2,144.5,t1,9.4)
    txt((x+u)/2,158,t2,9.4)

# 两个球体使用同心矢量渐变
for x,s,c in [(179,'A','#7ccce7'),(293.5,'B','#f5b392')]:
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS') or os.getenv('NMA_FIG_CMAP'):
        c=blue if s=='A' else pal[0]
    for t in np.linspace(1,0,72):
        ax.add_patch(Circle((x,117.5-21*(1-t)),27*t,fc=1-t*(1-np.array(to_rgb(c))),ec='none',zorder=3))
    circle(x,117.5,27,'none',1.1,4)
    line(x,57,x,106,.55,ls=(0,(3,3)))
    txt(x,117,s,29)
arrow(179,74,293.5,74,w=.65,head=4,both=True)
txt(238,64,r'$r$',14)
arrow(179,118,246,118)
arrow(179,118,179,174)
txt(228,108,r'$F_{\rm ball}$',14,pal[2])
txt(202,161,r'$F_{\rm Earth}$',14)
box(152,184,168.5,57,'white')
box(152,184,168.5,26,'#dbe9f6')
for k,s in enumerate([r'$m_A$',r'$m_B$','…',r'$F_{\rm Earth}$',r'$F_{\rm ball}$']):
    x=152+k*33.7
    if k: line(x,184,x,241)
    txt(x+16.85,198,s,12.1,pal[2] if k==4 else 'black')
    txt(x+16.85,225,'...',10)
for a,b,s in [(152,287,'特征'),(287,320.5,'目标')]:
    brace(a,b,241)
    txt((a+b)/2,259,s,9.5,b=True)

nodes=[(436.5,85,'V_A'),(502.5,85,r'\rho'),(568.5,85,'V_B'),
       (436.5,156,'m_A'),(502.5,156,'m_B'),(568.5,156,'r'),
       (465.5,235,r'F_{\rm Earth}'),(539.5,235,r'F_{\rm ball}')]
for x,y,s in nodes:
    circle(x,y,22.3)
    txt(x,y,'$'+s+'$',20,pal[2] if x==539.5 else 'black')
for a,b in [(0,3),(1,3),(1,4),(2,4),(3,6),(3,7),(4,7),(5,7)]:
    x,y,_=nodes[a]
    u,v,_=nodes[b]
    arrow(x,y+22.3,u,v-22.3)

rules=[(r'F_{\rm ball}',v,r'm_A,m_B') for v in [r'\rho','V_A','V_B',r'F_{\rm Earth}']]
rules.extend([(r'\rho',r'F_{\rm Earth}','m_A'),('V_A',r'F_{\rm Earth}','m_A'),
              ('m_A','m_B',r'\rho'),('m_B',r'F_{\rm Earth}','m_A')])
def expression(i,prefix=True):
    a,b,c=rules[i]
    return '$'+(a if prefix else '')+r'\ \perp\!\!\!\perp\ '+b+r'\mid '+c+'$'

for j,s in enumerate(['目标相关定律','其他定律']):
    x=679+149*j
    box(x,57.5,142.5,98,'white','#444444',.7,6)
    txt(x+71,67,s,9,b=True)
    for k in range(4):
        y=84.5+19.3*k
        if j: txt(x+71,y,expression(4+k),11.5)
        else:
            txt(x+44,y,r'$F_{\rm ball}$',11.2,pal[2])
            txt(x+56,y,expression(k,False),11.2,h='left')
box(679,165.5,291.5,101,blue,'#444444',.75,9)
txt(825,181,'编码定律的含义示例',13,b=True)
txt(825,209,expression(4),17,orange)
txt(825,231,r'给定 $m_A$，改变 $\rho$ 不应影响',14,it=True)
txt(825,250,'地球对球体 A 的引力',14,it=True)

# 两组结论
box(131.5,286,204,187,'none',red,.85,17)
box(133.5,484,202,231.5,'none',green,.85,17)
txt(233.5,331,'传统评估指标',17,red,True,it=True)
txt(234.5,503,'我们提出的指标',17,green,True,it=True)
for y,s in [(371,'仅靠插值即可，因为'),(391,'过采样法生成的数据'),(410,'在各项评估中的表现'),(430,'最接近真实数据。'),
            (544,'仅靠插值并不够，'),(563,'因为生成模型违反了'),(582,'多条物理定律。'),
            (621,r'例如，给定 $m_A$，改变 $\rho$'),(641,'会影响地球对球体 A'),(660,'施加的引力。')]:
    txt(234,y,s,14,it=True)
txt(234,681,'违反 '+expression(4),14,orange)

# 纹理对应五种生成来源，数值为示意图估读
names=['真实数据','过采样法','变分模型','对抗模型','扩散模型']
hatches=['---','////','xxxx','....','........']
def bar(x,y,w,h,i):
    box(x,y,w,h,'none',pal[i],.34,hatch=hatches[i])
for i,x in enumerate([426,508,584,653,730]):
    bar(x,289.5,20,6,i)
    txt(x+26,292.5,names[i],9,h='left')

def grid(x,y,w,h,unit,f):
    box(x,y,w,h,'none','#888888',.6)
    for k in range(6):
        yy=y+h-unit*k/5
        line(x,yy,x+w,yy,.38,'#d7d7d7' if k else '#111111')
        txt(x-2,yy,f'{k/5:.2f}',f,h='right')

def group(x,y,w,unit,values,f):
    for i,v in enumerate(values):
        top=y-unit*v
        bar(x+(i-2.5)*w,top,w,unit*v,i)
        txt(x+(i-2)*w,top-f*.91,f'{v:.2f}',f,pal[i])

grid(400,302.5,564.5,156,120,8.8)
txt(372,380,'各项指标的评估结果',9.7,r=90)
for x in [727.5,881.5]:
    line(x,302.5,x,458.5,.8,ls=(0,(4,3)))
for x,s in [(565,'密度估计'),(804,'隐私保护'),(923,'模型效用')]:
    txt(x,317.5,s,13.5,red,True)
metrics=[('形状 ↑',[1,.90,.63,.80,.81]),('趋势 ↑',[1,.97,.56,.80,.80]),
         (r'$\alpha$-精确率 ↑',[1,.93,.69,.52,.59]),(r'$\beta$-召回率 ↑',[1,.92,.59,.44,.50]),
         ('最近距离 ↑',[0,.52,.94,.68,.61]),(r'$\delta$-存在性 ↑',[0,.08,.09,.13,.13]),
         ('局部效用 ↑',[1,.94,.65,.73,.83])]
for x,(label,values) in zip([442,523,604,685,766,846,926],metrics):


    group(x,458.5,13.2,120,values,5.3)
    txt(x,465.5,label,10.4)

# 条件独立性结果
box(340.5,662.5,442.5,51,gray,'none')
for y,w in [(483.5,1),(506.8,.43),(585.5,.43),(662.5,.43),(713.5,1)]:
    line(340.5 if y!=585.5 else 358,y,783,y,w)
txt(343,495,'真实条件独立关系',11.8,b=True,h='left')
cols=[540,596,651,705,760]
for x,name in zip(cols,names):
    txt(x,495,name,10.6,b=True)
txt(349,584,'全局结构',10.4,r=90,it=True)
txt(366.5,547,'局部结构',10.2,r=90,it=True)
for k,row in enumerate(['11111','11111','11011','11100','10011','10111','10101','10101']):
    y=517+19.3*k
    if k<4:
        txt(390,y,r'$F_{\rm ball}$',12.4,pal[2])
        txt(404.5,y,expression(k,False),12.4,h='left')
    else: txt(378,y,expression(k),12.4,h='left')
    for x,state in zip([561,612,666,721,776],row):
        if state=='1':
            line(x-3,y,x-1.2,y+3,1.2,green)
            line(x-1.2,y+3,x+3.5,y-4.5,1.2,green)
        else:
            line(x-3,y+4.5,x+3,y-4.5,1.7,red)
            line(x-2.6,y-4.3,x+2.6,y+4.3,1.7,red)
txt(343,688,'物理定律符合率',13.7,b=True,h='left')
for i,(x,v) in enumerate(zip(cols,[100,50,75,62.5,87.5])):
    txt(x,688,f'{v:.1f}%',13.4,[green,red,'black','black','black'][i],True)
grid(827,488.5,149.5,214,165,11.3)
txt(791,595,'各项指标的评估结果',12,r=90)
txt(902,507,'结构保真度',16,green,True)
group(901,702.5,18,165,[1,.24,.64,.40,.82],7.8)
txt(901,710,'全局效用（本文）↑',11.2,b=True)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

