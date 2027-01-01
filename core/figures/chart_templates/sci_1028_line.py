# -*- coding: utf-8 -*-
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle, Ellipse, FancyArrow
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgb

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
    base = ["#68c6be","#ec7048","#79b2e3","#fa9691","#8fc86f","#f9ab44","#eb94c4","#a81220","#3149ab"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i%len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(base)))
    return base

C=colors()
teal,orange,blue,red=C[:4]
def tint(c,a):
    return 1-(1-np.array(to_rgb(c)))*a
rng=np.random.default_rng(8553)
fig=plt.figure(figsize=(10.4,11.62))
ax=fig.add_axes([0,0,1,1],xlim=(0,1040),ylim=(1162,0))
ax.set_axis_off()
def txt(x,y,s,size=19,ha='center',**kw):
    ax.text(x,y,s,fontsize=size*.72,ha=ha,va='center',zorder=10,**kw)
def line(x,y,u,v,c='k',w=1.8,ls='-',z=4):
    ax.plot([x,u],[y,v],color=c,lw=w*.72,ls=ls,zorder=z,solid_capstyle='butt')
def rect(x,y,w,h,c,e='none',lw=1.2,z=2):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=e,lw=.72*lw,zorder=z))
def dot(x,y,r,c,e='none',lw=.8):
    ax.add_patch(Circle((x,y),r,fc=c,ec=e,lw=lw*.72,zorder=5))
def arrow(x,y,u,v):
    ax.add_patch(FancyArrow(x,y,u-x,v-y,width=1.8,head_width=12,head_length=15,overhang=.24,length_includes_head=True,color='k',lw=0))
def ticks(x,ys,labels,size=19):
    for y,label in zip(ys,labels):
        line(x-5,y,x,y)
        txt(x-9,y,label,size,'right')
for x,y,l in [(0,16,'a'),(0,323,'b'),(454,323,'c'),(454,496,'d'),(0,821,'e'),(480,915,'f')]:
    txt(x,y,l,32,'left',weight='black',fontfamily='DejaVu Sans')

# 编号数据集与分类关系
for x,y,s in [(158,43,"数据集 01\n多源记录\n类别标签"),(398,46,"数据集 02\n综合视图"),(648,46,"数据集 03\n分层索引"),(908,43,"数据集 04\n特征分组\n关联结构")]:
    txt(x,y,s,20,linespacing=1.23)
for k in range(2):
    for j,(x,y) in enumerate([(73,150),(113,179),(61,199)]):
        x+=135*k
        col=C[4+j]
        ax.add_patch(Circle((x,y),21,fc=tint(col,.41),ec='k',ls='--' if k else '-',lw=.65))
        dot(x,y,10,col)
        txt(x,y,str(j+1),13,color='white',weight='bold')
        for a in np.arange(5)*1.256+1:
            dot(x+15*np.sin(a),y+15*np.cos(a),2.3,'white','#786162',.7)
txt(83,236,'记录')
for x in [139,278,512]: arrow(x,179,x+33,179)
for x,y in [(173,263),(195,262),(180,249)]: dot(x,y,5,'#ffec5d','#bbb')
txt(251,258,'＋索引\n＋标签',18)
for k in (-1,1):
    p=np.array([[320,165],[357,165],[357,127],[383,127],[383,165],[398,165],[398,127]])
    ax.plot(p[:,0],177+k*(p[:,1]-177),c='#74726e',lw=1.45)
    ax.plot([423,423,438,457,492],177+k*(np.array([127,165,165,143,143])-177),c='#74726e',lw=1.45)
    ax.annotate('',(370,177+k*23),(370,177+k*50),arrowprops=dict(arrowstyle='-|>',mutation_scale=14,color='#78858e'))
for x,y,r,c in [(364,105,7,'#494a4d'),(380,122,7,'#494a4d'),(417,177,6,'#ccecf9'),(433,177,6,'#ccecf9'),(476,177,29,'#ccecf9'),(466,172,7,'#494a4d'),(488,185,10,blue),(488,185,5,'#2367aa')]:
    dot(x,y,r,c)
txt(562,188,'统一数据编号',20,rotation=90)
line(583,100,583,279)
for j,y in enumerate([100,200,274]):
    arrow(583,y,626,y)
    for i in range(2):
        for a in range(3):
            rect(637+i*18,y-16+11*a,13,9,tint('#6b7380',.23+.22*a),'#333',.7)
            dot(640+i*18,y-12+11*a,1.2,'white')
for x,y,s in [(675,149,'索引 01\n（高密度记录）'),(642,230,'索引 02'),(644,305,'索引 03'),(775,289,'综合分类'),(894,224,'分组关系\n结构视图')]:
    txt(x,y,s,18)
for i in range(4):
    line(688+12*i,100,700+12*i,100,'#888',2)
    dot(688+12*i,100,6,C[[7,5,8,4][i]])
line(724,106,724,126,red,4)
dot(724,130,7,'white',C[7],3)
arrow(751,100,784,100)
for i in range(7):
    y=110+i*7.6
    line(844,y,933,y,'#666',1.5)
    dot(844,y,3.3,C[7 if i<3 else 8])
    if i==0 or i>2:
        x=915 if i==0 else 880
        for sign in [-1,1]: line(x-3,y+sign*3,x+3,y-sign*3,C[5 if i==0 else 7],1)
arrow(879,168,879,200)
ax.plot([702,714,714,702],[200,200,258,258],c='k',lw=1.3)
for x,u,r in [(720,755,-.35),(805,770,.35)]:
    ax.annotate('',(u,266),(x,222),arrowprops=dict(arrowstyle='-|>',mutation_scale=16,connectionstyle=f'arc3,rad={r}',color='black',lw=1.4))
def tree(x,ys):
    if len(ys)==1: return ys[0],1013
    a,b=np.array_split(ys,2)
    y1,x1=tree(x+5,a)
    y2,x2=tree(x+5,b)
    line(x,y1,x,y2)
    line(x,y1,x1,y1)
    line(x,y2,x2,y2)
    return (y1+y2)/2,x
tree(986,[184,190,195,201,211,219,229,240,258,268,278])

# 模拟双组分布与密度等值线
for x,c,s in [(160,teal,'调整前'),(275,orange,'调整后')]:
    dot(x,368,6,c)
    txt(x+14,368,s,19,'left')
line(76,406,76,683)
line(76,683,425,683)
ticks(76,[449,522,596],['6.0','4.0','2.0'])
for x,s in zip([127,196,263,332],[0,4,16,64]):
    line(x,683,x,688)
    txt(x,701,str(s))
txt(13,539,'分组规模',20,rotation=90)
txt(224,729,'每条记录的有效指标数（对数刻度）',18)
for i,(xc,yc,c) in enumerate([(260,609,teal),(325,492,orange)]):
    n=4700
    x=np.where(rng.random(n)<.68,rng.normal(xc,28,n),rng.uniform(93,xc,n))
    x=x[(x>93)&(x<421)]
    spread=np.maximum(3,((xc-x)/175+1)**2*(6.4 if i else 2.6))
    y=yc+rng.normal(size=len(x))*spread-i*(x-xc)*.07
    keep=(y>412)&(y<626)&((y<556) if i else (y>564))
    ax.scatter(x[keep],y[keep],s=1.47,color=c,lw=0,zorder=2)
    t=np.linspace(0,2*np.pi,180)
    for a in np.linspace(.09,1,12):
        u=np.cos(t)*(75 if i else 84)*a+xc-(23 if i else 36)*a**2+10*a*np.cos(t)
        v=yc+np.sin(t)*(24 if i else 20)*a-(u-xc)*i*.115-1.6*a*np.cos(2*t)
        ax.plot(u,v,color='#333',lw=.84,alpha=.88,zorder=3)
    line(76,yc,xc,yc,'k',1.8,(0,(3,3)))
    line(xc,yc,xc,683,'k',1.8,(0,(3,3)))
txt(224,435,'指标均值 = 51.7\n（规模 = 4.8）',18,'left')
txt(84,654,'指标均值 = 14.3\n（规模 = 1.6）',18,'left',bbox=dict(facecolor='white',edgecolor='none',pad=.25))
# 总量对比
for y,v,c,label in [(343,311,teal,'调整前'),(382,4831,orange,'调整后')]:
    rect(568,y,v*.0904,31,c,'k',2)
    line(559,y+18,568,y+18)
    txt(554,y+17,label,19,'right')
txt(603,355,'311',20,'left')
txt(993,397,'4,831',20,'right',color='white')
line(568,343,568,432)
line(568,422,1027,422)
for i in range(6):
    x=568+90.2*i
    line(x,422,x,432)
    txt(x,446,f'{1000*i:,}',19)
txt(791,474,'高置信度的记录差异总数',20)

# 96 个分类，双通道信号
txt(555,511,'未筛选',19,'left')
for x,c,s in [(757,blue,'通道一'),(895,red,'通道二')]:
    rect(x,515,34,14,c)
    txt(x+45,522,s,18,'left')
txt(475,687,'类别变化率\n（观测值 / 期望值）',18,rotation=90)
txt(553,657,'筛选后\n(4,831)',18,'left')
txt(551,741,'类别变化特征（参考组 35）',18,'left')
for j,(y,top,step,labels) in enumerate([(618,525,50,['0','0.5','1.0','1.5']),(723,636,11,['','2','4','6']),(844,740,6.45,['0','5','10','15'])]):
    line(546,top,546,y)
    ticks(546,[y-k*step*(.5,2,5)[j] for k in range(len(labels))],labels,18)
    if j<2: line(546,y-step,1023,y-step,'k',1.5,(0,(2,3)),1)
    for g in range(6):
        left=546+79.45*g
        line(left,y,left+75,y)
        vals=rng.uniform(.01,.19,(16,2))
        if j==0:
            vals=rng.normal([.92,.94],[.19,.22],(16,2)).clip(.35,1.8)
            vals[9,1]=1.85 if g==0 else 1.14
        elif j==1:
            vals=rng.exponential(.22,(16,2))
            if g==2: vals[:,1]=rng.uniform(4.8,7.9,16); vals[:,0]=rng.uniform(.2,1,16)
            if g==4: vals=rng.uniform([2.4,1.8],[6.6,4.4],(16,2))
        elif g==2:
            vals[:,1]=[5.5,7,11,5.8,5,6.2,8.5,7.8,5.2,10.5,14.5,9,6.6,7.3,9.4,6.2]
            vals[:,0]=rng.uniform(.3,1.2,16)
        elif g==4:
            vals[:,0]=[4.2,8.3,3,4.8,4,8.5,4.9,4.4,4,8.8,3.3,5.2,2.6,4.6,2.8,2]
            vals[:,1]=rng.uniform(.3,1.4,16)
        elif g<2: vals=rng.exponential(.33,(16,2))
        for k,row in enumerate(vals):
            for m,v in enumerate(row):
                x=left+4.65*k+2.24*m
                if j==2: rect(x-1,y-v*step,4.3,v*step,'#dedede')
                rect(x,y-v*step,2.2,v*step,(blue,red)[m])
        if j==2: txt(left+39,859,f'类 {g+1:02d}',19)
txt(783,889,'共 96 种变化类别',19)
# 频数分布
line(80,840,80,1098)
line(80,1098,435,1098)
ticks(80,[1086,1012,938,863],['0','0.5','1.0','1.5'])
txt(11,963,'记录数（千）',19,rotation=90)
for j in range(4):
    x=99+108.5*j
    line(x,1098,x,1103)
    txt(x,1115,str(10*j))
txt(260,1145,'每条记录的差异数量',19)
for x,y,c,s in [(119,817,teal,'调整前，中位数 = 1'),(189,844,orange,'调整后，中位数 = 9')]:
    rect(x,y,18,18,tint(c,.53))
    txt(x+22,y+9,s,18,'left')
for c,heights in [(teal,[235,148,75,34,13,4,2,1]),(orange,[7,15,30,41,52,52,61,56,52,47,43,38,31,30,27,22,21,18,17,11,10,9,6,5,5,3,3,2,2])]:
    for k,h in enumerate(heights):
        rect(110.6+k*10.8,1086-h,10.8,h,(*to_rgb(c),.5),'k',1.4)
for x,y in [(127,837),(197,868)]: line(x,y,x,1098,'k',1,(0,(4,3)))
# 稀疏与密集连接的模拟网络
txt(765,933,'基于记录差异的关联网络',19)
for j,(x,c,s) in enumerate([(615,teal,'低连接度\n（中位数 0，均值 4）'),(909,orange,'高连接度\n（中位数 16，均值 50.8）')]):
    n=3200
    t=np.arange(n)*2.39996
    r=np.sqrt(rng.beta(1,1.55,n))
    xy=np.column_stack((x+84*r*np.cos(t),1022+79*r*np.sin(t)))
    xy+=rng.normal(0,1.4,xy.shape)
    ax.scatter(*xy.T,s=.23,c='#222',alpha=.72,lw=0)
    core=rng.normal((x-6,1023),(8,7),(300,2))
    if j:
        edges=np.stack([xy[rng.integers(n,size=13000)],xy[rng.integers(n,size=13000)]],axis=1)
        ax.add_collection(LineCollection(edges,colors='k',linewidths=.09,alpha=.035))
        ax.scatter(*core.T,s=.62,c='k',alpha=.7,lw=0)
    else:
        ax.add_collection(LineCollection(core.reshape(-1,2,2),colors='k',linewidths=.25,alpha=.45))
    line(x-90,1108,x+90,1108,c,4)
    txt(x,1138,s,18,linespacing=1.25)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


