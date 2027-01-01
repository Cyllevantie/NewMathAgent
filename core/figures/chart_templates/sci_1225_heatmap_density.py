# -*- coding: utf-8 -*-
"""四类模拟信号的组间比较。数据为示意值，编号与峰位均为虚构。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, FancyArrowPatch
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

def colors():
    c = ['#d67ea1','#cccdfa','#ff007a','#eb3780','#743598','#b2b2b2','#111111','#888888']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        palette = list(get_palette('auto'))
        c = [palette[i % len(palette)] for i in range(len(c))]
    if os.getenv('NMA_FIG_CMAP'):
        cmap = plt.get_cmap(os.environ['NMA_FIG_CMAP'])
        c[3],c[6],c[7] = cmap(.75),cmap(.25),cmap(.48)
    return c

pink,lilac,hot,rose,purple,gray,ink,muted = colors()
fig = plt.figure(figsize=(3097/240,3264/240))
a = fig.add_axes([0,0,1,1],xlim=(0,3097),ylim=(3264,0))
a.axis('off')
rng = np.random.default_rng(8759)

def txt(x,y,s,n=23,align='center',c='black',b=True,r=0,italic=False):
    a.text(x,y,s,ha=align,va='center',fontsize=n*.3,color=c,rotation=r,
           fontweight='bold' if b else 'normal',style='italic' if italic else 'normal')

def line(x,y,u,v,w=3,c='black'):
    a.plot([x,u],[y,v],lw=w*.3,color=c,solid_capstyle='butt',zorder=1)

def box(x,y,w,h,c,s,n=21,border=4):
    a.add_patch(Rectangle((x,y-h/2),w,h,facecolor=c,edgecolor='black',lw=.3*border))
    txt(x+w/2,y,s,n)

def dot(x,y,c,r=6,edge='black',w=3):
    a.add_patch(Circle((x,y),r,fc=c,ec=edge,lw=.3*w,zorder=2))

def diagram(x,k):
    for j in range(2):
        y = 118+j*161
        txt(x+90,y-32,['基准系统','简化系统'][j],21)
        for h in [y,y+34]:
            line(x,h,x+457,h,5)
            if j == 0:
                box(x+6,h,93,27,pink,'输入')
                box(x+106,h,33,27,pink,'转',18)
                box(x+145,h,49,27,pink,'选')
            box(x+208,h,112,27,lilac,'指标'+k)
            box(x+320,h,35,27,'#ddd','汇')
            box(x+355,h,58,27,gray,'出')
        # 通用信号处理器与输出簇
        c = pink if not j else '#5d5d5d'
        txt(x+588,y-77,'10 周期',24,b=False)
        a.add_patch(FancyArrowPatch((x+519,y-33),(x+655,y-34),
                    connectionstyle='arc3,rad=.35',arrowstyle='-|>',mutation_scale=6,color=c,lw=.85))
        line(x+461,y-51,x+550,y-4,4,c)
        line(x+470,y-46,x+531,y-13,1,'white')
        a.plot(x+np.arange(57)+478,y+35+8*np.sin(np.arange(57)/6),color=c,lw=1)
        dot(x+562,y+21,c,34,c,1)
        dot(x+562,y+21,'white',20,c,1)
        dot(x+562,y+21,c,11,c,1)
        line(x+585,y+21,x+632,y+21,16,c)
        for i in range(9):
            t=i*np.pi/4
            u=x+667+(i!=8)*23*np.cos(t)
            v=y+17+(i!=8)*32*np.sin(t)
            dot(u,v,c,13,'#7e8fa4' if not j else '#333',1.4)
            dot(u,v,'white',5,c,1)

def paired(x,y,upper,step,values,group,title,stars='',small=False):
    w,h=(197,294) if small else (210,314)
    txt(x+w/2,y-54,title,27 if small else 29)
    line(x,y,x,y+h)
    line(x,y+h,x+w,y+h)
    txt(x-78,y+h/2,'指标变化频率（%）',23 if small else 25,r=90)
    for tick in np.arange(0,upper+.001,step):
        yy = y+h*(1-tick/upper)
        line(x-13,yy,x,yy)
        txt(x-17,yy,f'{tick:.1f}' if step<1 else str(int(tick)),21 if small else 23,'right')
    X = x+w*np.array([.20,.50,.80])
    for xx,name in zip(X,['基准',group,'参照组']):
        line(xx,y+h,xx,y+h+13)
        txt(xx+6,y+h+27+len(name)*7,name,18 if small else 21,'right',r=45)
    for p,q in values:
        u,v=y+h*(1-np.array([p,q])/upper)
        line(X[0],u,X[1],v)
        dot(X[0],u,hot)
        dot(X[1],v,'white')
    baseline = (.22,.15,.07,.06,.018,.015,.044,.035,.055,.06,.08,.09,.02,.017,.079,.045)
    for dx,f in zip([-14,0,14],[.88,1.16,1]):
        dot(X[2]+dx,y+h*(1-f*(baseline[index] if small else (.039 if index<4 else .015))),'#ddd')
    line(X[0],y+20,X[1],y+20,4)
    txt(X[0]+w*.15,y+1,stars or '不显著',30 if stars else 18,b=bool(stars))

def frequencies(x,i,k):
    txt(x,1016,'系统运行中心的分组信号频率分布',33,'left',purple,italic=True)
    txt(x-69,1360,'各采样单元的指标变化频率',29,b=False,r=90)
    step=[.05,.05,.02,.05][i]
    height=[.25,.16,.085,.19][i]
    n=120
    # 随机稀疏背景与独立合成峰
    z = rng.exponential(.055,n)
    z[rng.random(n)<[.36,.17,.35,.66][i]]=0
    loc=rng.choice(n, [14,11,17,15][i],replace=False)
    z[loc]=rng.uniform(.21,.66,len(loc))
    z[loc[:3]]=[.97,.79,.72]
    for j,name in enumerate(['基准组','简化组','参照组']):
        y=1063+206*j
        box(x,y,676,32,'white',name,21)
        base=y+173
        line(x,y+16,x,base+8,2)
        for v in np.arange(0,height-.001,step):
            b=base-v*154/height
            line(x-5,b,x,b,1.5)
            txt(x-8,b,f'{v:.2f}',16,'right',b=False)
        data=z.copy()
        if j:
            data*=([.48,.24,.12,.32][i] if j==1 else .025)
            data[rng.random(n)<.42]=0
        a.bar(x+36+np.arange(n)*5.06,-154*data,bottom=base,width=6,color=[rose,ink,muted][j],linewidth=0)
        for v in [184,231,343,395,630]:
            a.plot([x+v]*2,[y+21,base+6],lw=.55,color='black',ls=(0,(4,4)),zorder=2)
    line(x,1666,x,1689,2)
    line(x,1689,x+676,1689,2)
    for j in range(4):
        xx=x+29+j*209
        line(xx,1689,xx,1695,2)
        txt(xx,1705,str(j*100),16,b=False)
    for v in rng.choice(np.arange(35,645,7),[20,29,22,25][i],replace=False):
        dot(x+v,1673,rose,4 if i<2 else 3,'none',0)
    txt(x+20,1734,'指标'+k+'  采样单元编号',33,'left')
    dot(x+495,1730,rose,4,'none',0)
    txt(x+507,1730,'特征标记',26,'left',b=False)

keys='甲乙丙丁'
for i,k in enumerate(keys):
    for row,y in enumerate([29,423,1001]):
        txt([0,796,1559,2345][i],y,chr(65+3*i+row),55,'left')
    diagram([34,840,1598,2366][i],k)
    frequencies(97+i*766,i,k)

top=[
(2,.5,[(1.57,.17),(1.19,.32),(1.12,.20),(1.04,.17),(1,.37)]),
(2.5,.5,[(2,.19),(1.89,.23),(1.8,.12),(1.59,.26),(1.55,.14)]),
(2.3,.5,[(2.08,.89),(1.98,.92),(1.21,.32),(1.12,.18),(2,.29)]),
(3.5,1,[(2.9,1.1),(2.81,1.23),(1.9,.34),(2.8,.27),(1.14,.15)]),
(4,1,[(3.5,.88),(3.4,.92),(2.86,.82),(1.47,.22)]),
(4.5,1,[(4.2,1.7),(3.4,1.12),(3.14,1.25),(2,.25)]),
(3.5,1,[(3.1,.46),(2.82,.66),(1.8,.27),(1.4,.69),(1.53,.59)]),
(3.6,1,[(3.31,.44),(3.13,.37),(2.6,.46),(2.4,.42),(1.52,1.05)])]
for index,(upper,step,vals) in enumerate(top):
    paired([149,535,925,1287,1692,2079,2497,2852][index],527,upper,step,vals,'简化组',
           '指标'+keys[index//2]+'  '+['全量信号','特征信号'][index%2],'*'*[3,4,3,3,3,4,2,2][index])

for i,k in enumerate(keys):
    dx=i%2*1556
    dy=i//2*743
    txt(dx+1,1870+dy,'MNOP'[i],55,'left')
    txt(dx+390,1868+dy,'前段输入',36,b=False)
    txt(dx+1245,1868+dy,'后段输出',36,b=False)
    for end in [484,1115]:
        a.add_patch(FancyArrowPatch((dx+800,dy+1872),(dx+end,dy+1872),arrowstyle='-|>',mutation_scale=9,lw=.9,color='black'))
    for j in range(2):
        y=1923+dy+64*j
        line(dx+60,y,dx+1540,y,10)
        for m,start in enumerate([128,587,1067]):
            x=dx+start
            if not(j and m==1):
                box(x,y,61,49,pink,'转',35,7)
                box(x+71,y,92,49,pink,'选',36,7)
            box(x+172,y,208,49,lilac,k+['前段','核心','后段'][m],36,7)
    for j in range(4):
        index=4*i+j
        upper=[2.5,4,2,3,2,3,1.5,3,2,3,2,3,2,3,2,3][index]
        mean=[1.9,2.52,1.45,2.16,1.44,2.07,1.16,1.88,1.42,1.56,1.3,2.1,1.45,2.24,1.6,2.52][index]
        vals=mean+rng.normal(0,[.07,.1,.046,.069,.13,.09,.03,.04,.09,.17,.064,.1,.025,.044,.054,.07][index],(3,2))
        paired(dx+[145,480,939,1275][j],2112+dy,upper,.5 if upper<=2 else 1,vals,k+'简化',
               k+['前段','后段'][j//2]+'指标  '+['全量信号','特征信号'][j%2],small=True)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.02,facecolor='#FFFFFF')
plt.close(fig)

