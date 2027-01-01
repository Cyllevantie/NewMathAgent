# -*- coding: utf-8 -*-
"""电路与校验统计。数据按参考图中的柱高和误差棒位置估读。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Arc, FancyBboxPatch
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core/figures/plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],
                     "axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})

def colors():
    base = ["#ae9661","#5d8fab","#bd1d2c","#3b1b6c","#b39163"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p=list(get_palette("auto"))
        return [p[i%len(p)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12,.88,5))
    return base

gold,blue,red,violet,tan=colors()
ink="#241f20"
W,H=2165,980
unit=.5
fig=plt.figure(figsize=(W*unit/72,H*unit/72),dpi=144)
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")

def label(x,y,s,size=21,ha='center',rotation=0,bold=False):
    kw={} if any('\u4e00'<=c<='\u9fff' for c in s) else {'family':'DejaVu Sans'}
    ax.text(x,y,s,fontsize=size*unit,ha=ha,va='center',rotation=rotation,
            weight='heavy' if bold else 'normal',zorder=10,**kw)

def line(x,y,X,Y,w=1.25,c='black',ls='-'):
    ax.plot([x,X],[y,Y],lw=w*unit,color=c,solid_capstyle='butt',ls=ls)

def box(x,y,w,h,fill='white',edge=ink,lw=4.4,ls='-',z=3):
    ax.add_patch(Rectangle((x,y),w,h,fc=fill,ec=edge,lw=lw*unit,ls=ls,zorder=z))

def gate(x,y,s,w=40,h=40,dot=False):
    box(x-w/2,y-h/2,w,h,ls=(0,(1,.85)) if dot else '-')
    label(x,y,s,20)

def node(x,y):
    ax.add_patch(Circle((x,y),8.3,color=ink,zorder=4))

def meter(x,y):
    box(x-37,y-20,75,40)
    ax.add_patch(Arc((x,y+16),51,39,theta1=180,theta2=360,lw=2.3,color=ink,zorder=4))
    ax.arrow(x,y+15,20,-29,width=4,head_width=10,head_length=10,
             color=ink,lw=0,length_includes_head=True,zorder=5)

def wire(x,y,end):
    line(x,y,end,y,4.4,ink)

def ket(s):
    return r'$|\mathsf{'+s+r'}\rangle$'

ys=np.linspace(55.2,248.2,5)
for i,y in enumerate(ys):
    for x in [51,1037]:
        label(x,y,r'$|'+('A_1' if not i else 'D_'+str(i))+r'\rangle$',23)
    label(1510,y,ket('0'),23)
    for a,b in [(81,197),(259,961),(1059,1365 if not i else 1270)]:
        wire(a,y,b)
    gate(583,y,r'$X_{180}$',53,40)
    gate(918,y,r'$S$')
    if i:
        gate(1099,y,r'$H$',dot=True)
        gate(1227,y,r'$H$',dot=True)
    else:
        for x in (1099,1227):
            gate(x,y,r'$H$')
    wire(1528,y+0.6*i+2,1888 if not i else 1798)
    gate(1568,y+0.6*i+2,r'$H$')
    gate(1696 if i else 1756,y+0.6*i+2,r'$H$')

for x in (139,1163,1632):
    node(x,ys[0])
    line(x,55,x,91,4.4,ink)
    gate(x,176 if x!=1632 else 178,'DCZ',63,184)
label(226,152,'=',17)
for j,x in enumerate([320,380,440,499.5,666,726,785.5,845]):
    y=ys[1+j if j<4 else 8-j]
    node(x,55)
    line(x,55,x,y,4.4,ink)
    gate(x,y,r'$S$')
    for dx in (-32,-22):
        ax.fill([x+dx-7,x+dx-7,x+dx+7],[48,62,55],color=ink,lw=0)
for dx in (526,536,872,882):
    ax.fill([dx-7,dx-7,dx+7],[48,62,55],color=ink,lw=0)
for x,sign in [(888,1),(948,-1)]:
    line(x,31,x,79,2,ink)
    for y in (31,79):
        line(x,y,x+13*sign,y,2,ink)
label(963,28,'$w$')
meter(1306,55)
meter(1829,57)
for x in (1379,1905):
    label(x,55,'$a_1$',22)
for y,c,s in [(92,tan,'ZZZZ'),(184,blue,'XXXX')]:
    box(1286,y,143,78,c,'none')
    label(1322,y+38,'$a_1=$',21)
    label(1379,y+23,'$'+s+'$',21)
    label(1379,y+53,'奇偶性',18)
box(1281.5,180,151.5,86,'none',ink,4.5,(0,(1,.85)))
line(1725,37,1725,284,4.4,ink,(0,(1.8,1.7)))
gate(1767,178,'QST',63,184)
line(1828,103,1828,252,2.2)
for y in (104,251,178):
    line(1828,y,1843 if y==178 else 1815,y,2.2)

def state(n,sign):
    return r'$\frac{1}{\sqrt{2}}\left(|\mathsf{'+('0'*n)+r'}\rangle'+sign+r'|\mathsf{'+('1'*n)+r'}\rangle\right)$'

for y,c,sign in [(133,blue,'+'),(223,violet,'-')]:
    label(1909,y,r'$a_1='+sign+r'1\ \longrightarrow$',20)
    ax.add_patch(FancyBboxPatch((1961.5,y-39),201.5,78,boxstyle='round,pad=0,rounding_size=12',fc='none',ec=c,lw=2.2))
    label(2062,y,state(4,sign),21)
ax.add_patch(FancyBboxPatch((1560,291),321.5,65,boxstyle='round,pad=0,rounding_size=12',fc='none',ec=red,lw=2.2))
label(1720,324,ket('GHZ')+' = '+state(5,'+'),20.5)

for x,y,ch in [(0,13,'a'),(1020,13,'b'),(1497,13,'c'),(0,324,'d'),(853,324,'e'),(1309,324,'f')]:
    label(x,y,ch,31,'left',bold=True)

# 两组按位反序排列的基态，空心柱表示理想值
for y,c,basis in [(326,gold,'Z'),(357,blue,'X')]:
    box(197,y-7.5,42,15,c,'none')
    label(251,y,'$'+basis+'$ 型测量',20,'left')
box(493,318.5,42,15,'none','black',1.3)
label(548,326,'理想值',20,'left')
heights=[[.18,.81,.772,.24,.80,.222,.235,.773,.75,.193,.191,.797,.204,.793,.782,.253],
         [.272,.803,.773,.22,.773,.251,.243,.76,.753,.275,.278,.716,.29,.727,.715,.257]]
for row,(base,c) in enumerate([(566.5,gold),(851.2,blue)]):
    line(121,base-181.5,121,base)
    line(121,base,798,base)
    for k in range(5):
        y=base-181.5*k/4
        line(106,y,121,y)
        label(94,y,'%.2f'%(k/4) if k else '0',20,'right')
    label(20,base-91,'辅助位翻转概率',20,rotation=90)
    for i,h in enumerate(heights[row]):
        x=146.2+i*42.27
        box(x-17,base-181.5*h,34,181.5*h,c,'none',z=1)
        bits=f'{i:04b}'[::-1]
        if bits.count('1')%2:
            box(x-17,base-181.5,34,181.5,'none','black',1.25)
        line(x,base,x,base+15)
        s=bits if not row else bits.translate(str.maketrans('01','+-'))
        label(x,base+57,ket(s),19 if not row else 16.8,rotation=90)
label(459,964,r'目标态 $|D_1D_2D_3D_4\rangle$ 的制备',20)

# 两个散点面板共用误差棒和坐标轴样式
def frame(left,right,low,xs,xt,ylab,xlab):
    box(left,385,right-left,453.7,'none','black',1.25,z=1)
    for v in range(low,101,10):
        y=385+(100-v)*453.7/(100-low)
        line(left-15,y,left,y)
        label(left-27,y,str(v),20,'right')
    for x,t in zip(xs,xt):
        line(x,839,x,854)
        label(x,873,str(t),20)
    label(left-81,612,ylab,20,rotation=90)
    label((left+right)/2,908,xlab,20)

frame(947.4,1248,50,[979,1097.6,1216.4],[2,3,4],'奇偶校验准确率 (%)','奇偶校验权重 $w$')
frame(1398.1,2149.6,40,[1492,1679.9,1867.8,2055.6],[2,3,4,5],'保真度 (%)','GHZ 态规模')
line(1398,763,2150,763,2.2,'black',(0,(3.5,1.5)))
label(1415,781,'真正多体纠缠阈值',20,'left')

def points(x,kind,samples):
    marker,c=[('o',gold),('D',blue),('o',red),('s',violet)][kind]
    for y,err in samples:
        ax.errorbar(x,y,yerr=err,fmt=marker,color='black',mfc=c,mec='black',ms=8.5,
                    mew=1.17,elinewidth=3.2,capsize=8.5,capthick=1.15,zorder=5)

points(961,0,[(519,4),(598,7),(585,7),(577,6),(569,6)])
points(996.5,1,[(569,7),(563,6),(559,5),(542,6),(538,5),(535,5)])
points(1080,0,[(611,5),(635,7),(626,6),(630,5)])
points(1115.5,1,[(604,6),(647,9),(657,8),(637,7)])
points(1198.6,0,[(637,6)])
points(1234,1,[(684.5,6)])
for i,basis in enumerate('ZX'):
    y=411.5+i*30
    points(1115,i,[(y,10.5)])
    label(1144,y,'$'+basis+'$ 校验',20,'left')

points(1454.5,2,[(423.5,8.5),(473,9),(507,12),(548.5,10.5)])
points(1492,1,[(688.8,12.3),(611.8,15),(545.5,15),(541,15),(526,13),(517.5,12)])
points(1529.6,3,[(466,11.5),(577,13.5),(562,11),(553,14),(538,14),(547,15)])
points(1642,2,[(499,10),(516,11.5),(540,10),(550,11),(586,11)])
points(1679.9,1,[(663,12.5),(573,13.5),(600,13),(610,13.5)])
points(1718,3,[(665.5,14.5),(615,14.5),(607,13.5),(622,14.5),(593.5,14)])
points(1830,2,[(562,12.5),(577.5,11),(604,11.5),(645,10.5)])
points(1867.8,1,[(665.5,14)])
points(1905.5,3,[(641,14)])
points(2055.6,2,[(738,8.5)])
for k,(y,s) in enumerate([(412,'包含辅助位 $A_1$ 的 GHZ 态'),(444,'经 $X$ 校验制备的 GHZ 态，$a_1=+1$'),(480,'经 $X$ 校验制备的 GHZ 态，$a_1=-1$')]):
    points(1680,[2,1,3][k],[(y,10.5)])
    label(1720,y,s,20,'left')

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='white')
plt.close(fig)

