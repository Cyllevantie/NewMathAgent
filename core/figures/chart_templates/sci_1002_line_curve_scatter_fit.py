# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, FancyBboxPatch, FancyArrowPatch, Rectangle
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
plt.rcParams["font.weight"] = "bold"

def _resolve_colors():
    base = ['#252c88','#824799','#b0468c','#ff8939','#67ae4a','#7c9fda',
            '#2072b6','#dc191e','#585da5','#864fa2','#bf7649','#ffdd18']
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12,.9,len(base)))
    return base

c = _resolve_colors()
W,H = 1667,1800
fig = plt.figure(figsize=(W/120,H/120))
sheet = fig.add_axes([0,0,1,1], xlim=(0,W), ylim=(H,0))
sheet.set_axis_off()

def label(x,y,s,size,color='black',**kw):
    sheet.text(x,y,s,fontsize=.60*size,ha='center',va='center',color=color,zorder=10,**kw)

def rect(x,y,w,h,fill='white',edge='black',lw=.85,r=0):
    sheet.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',
                                  facecolor=fill,edgecolor=edge,lw=lw))

def oval(x,y,w,h,fill,edge='black',angle=0):
    sheet.add_patch(Ellipse((x,y),w,h,angle=angle,fc=fill,ec=edge,lw=.55))

def arrow(start,end,bend=0,color='black',dashed=False,size=9):
    sheet.add_patch(FancyArrowPatch(start,end,arrowstyle='-|>', mutation_scale=size,
        connectionstyle=f'arc3,rad={bend}',color=color, lw=1.1,shrinkA=0,shrinkB=0,
        linestyle=(0,(2.4,2.4)) if dashed else 'solid'))

# 三组模拟模块及其传递路径
def module(x,y,k,split=0):
    col = c[[8,9,4][k]]
    second = c[5] if k==2 else c[10]
    prefix = ['01','02','03'][k]
    if not split and k==0:
        rect(x-7,y-4,14,159,'#d6d6d6','#555555',.6,6)
        label(x-57,y-28,'端口01甲',20,'#747a7e')
    if not split and k==2:
        rect(x+8,y-5,10,116,c[4],'#206039',.6,5)
        oval(x+22,y-1,49,32,c[4],'#206039',26)
        label(x+70,y-38,'端口03甲',19,c[4])
        label(x-76,y-32,'端口03乙',18,c[5])
    for d,fill in [(-1,col),(1,col if split==1 else second)]:
        if split==1 and d<0:
            continue
        rect(x+d*10-5.5,y+8,11,127 if d<0 or split==1 else 103,fill,'#222238',.65,5)
        rect(x+d*10-3,y+19,2.7,112 if d<0 or split==1 else 86,(1,1,1,.18),'none',0,1)
        oval(x+d*24,y+10,44,34,fill,'#25223a',d*24)
        oval(x+d*21,y+6,44,31,(1,1,1,.23),'none',d*24)
        if d<0 or split==1:
            label(x+d*81,y+30,'端口'+prefix+'乙',19,c[[0,1,4][k]])
        elif k==2:
            label(x+65,y+30,'接口03',18,c[6])
        else:
            label(x+61,y+27,'丙',18,'#9b420f')
    oval(x,y,42,36,(.98,.98,.98,.87),'#47434b' if not split else 'none')
    oval(x,y,25,25,col,'#333355')
    oval(x-3,y-4,5,5,(1,1,1,.42),'none')
    if split==1:
        rect(x+8,y+90,58,26,r=12)
        label(x+36,y+102,'单元1',15)
        oval(x+68,y+102,17,17,c[11])
        label(x+68,y+102,'+',11)
        return
    for dx,dy,num in [(-38,104,1),(36,88,2 if k==2 else 3)]:
        rect(x+dx-29,y+dy-13,58,26,r=12)
        label(x+dx,y+dy-1,'单元'+str(num),15)
        ox=x+dx+np.sign(dx)*32
        oval(ox,y+dy,17,17,c[11])
        label(ox,y+dy,'+',11)
    arrow((x-40,y+87),(x+24,y+71),-.57)
    arrow((x+29,y+104),(x-33,y+126),-.59)

for row,y in enumerate([104,551,1002]):
    offset=y-104
    for letter,xx in zip('ABCDEF'[2*row:2*row+2],[27,861]):
        label(xx,24+offset,letter,38,'#201c20')
    a,b=[(0,1),(1,0),(2,0)][row]
    for left,right in [(29,223 if row<2 else 268),(256 if row<2 else 278,456 if row<2 else 471),(477,797)]:
        rect(left,y+50,right-left,8,'#8195ae','none')
        rect(left,y+52,right-left,4,'#d7dfea','none')
    first,second=(144,365) if row<2 else (155,392)
    for x,k in [(first,a),(second,b)]:
        label(x,y-79,'模块0'+str(k+1),32)
        module(x,y,k)
        flag=k==0
        label(x,y+243,'信号一' if flag else '信号二',32,c[6 if flag else 7])
        label(x,y+284,'信号二' if flag else '信号一',18 if k!=2 else 11,c[7 if flag else 6])
    label(643,y-79,f'模块组合0{a+1}／0{b+1}',32)
    label(641,y-51,f'模块0{a+1} 与模块0{b+1} 串联',15)
    module(594,y,a,-1)
    module(684,y,b,1)
    sheet.plot([594,605,621,642,663,677,684],y+np.array([-16,-24,-29,-31,-27,-21,-16]),
               color='#34354a',lw=1.1,ls=(0,(2.4,2.4)))
    label(642,y-18,'连接',12,'#34354a')
    arrow((673,y+77),(740,y+86),-.64,c[7],True)
    label(584,y+243,'信号一' if a==0 else '信号二',32,c[6 if a==0 else 7])
    label(689,y+243,'信号二' if a==0 else '信号一',24,c[7 if a==0 else 6])
    for x in (first,second,587,689):
        sheet.arrow(x,y+165,0,50,width=2.3,head_width=15,head_length=15,length_includes_head=True,
                    fc='#222222',ec='black',lw=.5)

def axes(x,t,w,h):
    ax=fig.add_axes([x/W,1-(t+h)/H,w/W,h/H])
    ax.spines[['right','top']].set_visible(False)
    ax.spines[['bottom','left']].set_linewidth(1.65)
    ax.tick_params(width=1.65,length=5.5,pad=2,labelsize=9.4)
    return ax

# 下限、上限、半响应位置、斜率，及各采样点的模拟响应和误差
series=[
 [ (1,96,-1.43,2.28,[1.6,2,17,44,90,95,95,94],[1,1,1,18,1,1,1,1]),
   (1,56,-.35,2.12,[1,1,1,3,28,40,47,67],[0,0,1,1,7,7,5,10]),
   (0,94,-2.25,2.32,[1,2,53,73,92,96,95,95],[0,2,7,10,3,1,1,1]) ],
 [ (2.6,15,.04,2.22,[2,2,3,4,7,10,15,16],[0,1,0,3,3,5,1,1]),
   (7,90,-1.20,2.27,[2,3,30,36,78,86,90,89],[0,1,3,4,2,3,3,5]),
   (3,75,-1.23,2.5,[2,2,12,29,61,84,75,65],[0,1,1,2,1,1,5.5,1.5]) ],
 [ (1,96,-1.34,2.35,[1,1,17,44,90,95,95,94],[0,0,1,18,1,1,1,1]),
   (1,57,-.33,2.24,[1,0,1,3,28,40,47,67],[0,0,1,1,7,7,5,10]),
   (-2,87,-1.75,2.31,[1,1,20,59,91,87,87,81],[0,0,3,3,1,3,2,3]) ],
 [ (2.5,15,-.03,2.26,[2,2,3,4,7,10,14,15],[0,0,0,3,3,5,0,0]),
   (7,89,-1.26,2.34,[2,3,30,35,77,87,90,88],[0,1,3,4,2,2,3,5]),
   (-2,89,-2.22,2.34,[1,4,47,70,90,91,90,87],[0,1,2,3,3,3,3,4]) ],
 [ (1,93,-2.11,2.4,[1,5,5,2,88,92,92,93],[0]*8),
   (2,19,1.22,2.6,[2,2,1,2,2,4,8,16],[0]*8),
   (2,57,-.71,2.38,[1,2,2,2,19,49,52,59],[0]*8) ],
 [ (6,44,-.26,2.32,[7,6,6,5,9,34,39,45],[0,0,0,0,0,1,0,2]),
   (6,83,.95,2.32,[8,7,7,6,6,10,48,77],[0]*8),
   (7,73,-.98,2.36,[11,7,7,6,38,68,69,76],[0,0,0,0,1,3,4,4]) ]
]
for row,(top,legend) in enumerate([(71,357),(517,802),(968,1254)]):
    col=[c[0],c[4 if row==2 else 1],c[[2,3,5][row]]]
    marks=['o','s',['^','D','^'][row]]
    for j,x0 in enumerate([917,1322]):
        ax=axes(x0,top,323,216)
        label(x0+175,top-41,'信号一' if j==0 else '信号二',30,c[6+j])
        ax.set_xlim(-5,2)
        ax.set_ylim(-10 if row==1 else 0,100)
        ax.set_xticks([-4,-2,0,2])
        ax.set_yticks(range(0,101,20))
        label(x0-48,top+107,'响应率（%）',17,rotation=90)
        label(x0+161,top+262,'输入强度（对数）',16)
        xs=np.linspace(-5 if row==2 else -3.94,2,240)
        points=np.arange(-5,3) if row==2 else np.linspace(-3.92,2,8)
        for i in [2,1,0]:
            lo,hi,mid,slope,values,errors=series[row*2+j][i]
            ys=lo+(hi-lo)/(1+np.exp(-slope*(xs-mid)))
            ax.plot(xs,ys,color=col[i],lw=1.12 if not row else 1.55,clip_on=False)
            ax.errorbar(points,values,yerr=errors if any(errors) else None,fmt=marks[i],
                        color=col[i],ecolor='black' if not row else col[i],ms=4.7 if row<2 else 5.6,
                        mew=.95,elinewidth=1.05,capsize=3,clip_on=False)
    rect(916,legend,729,38)
    for i,(xx,txt) in enumerate(zip([978,1231,1454],['模块01','模块03' if row==2 else '模块02',f'组合0{row+1}'])):
        sheet.plot(xx,legend+19,marker=marks[i],ms=4,color=col[i])
        label(xx+42,legend+19,txt,18)

# 各组合的重复测量值
samples=[
 [[.8],[1.02],[1.27]],
 [[2.9,5,3.6,3.5],[6.6,4,8.3,5.8],[11,14.8,17.2,21.4]],
 [[2,3,2.6,2.4],[18.7,20.5,19.2,20.3],[56,58,57,57.5]],
 [[17.9,18.3,18,18.2],[12.3,13,12.5,12.7],[6.2,7.4,6.3,6.5]],
 [[28.6,30.2,28.8,29.6],[26.6,27.5,27,26.9],[25.1,23.4,24.3,24.2]],
 [[21.3,15,18.6,22.2],[11.8,12.8,11.8,12.1],[3,3.7,3.2,3.8]]
]
group=[c[2],c[3],c[5]]
for i,(left,high) in enumerate(zip([107,392,666,940,1214,1488],[1.5,25,80,25,35,25])):
    width=166 if i==0 else 157
    ax=axes(left,1486 if i==0 else 1482,width,233 if i==0 else 237)
    ax.set_xlim(-.7,2.7)
    ax.set_ylim(0,high)
    ax.set_xticks([0,1,2],['','',''])
    ax.set_yticks(np.linspace(0,high,[4,6,5,6,6,6][i]))
    ax.tick_params(labelsize=10.6)
    label(left-[66,23,23,25,24,24][i],1405,'GHIJKL'[i],38,'#201c20')
    label(left+width/2,1407,['信号二／信号一','指标01','指标02','指标03','指标04','指标05'][i],21)
    label(left-58,1601,('比值' if i==0 else '数量（千）' if i==5 else '强度（千）'),18,rotation=90)
    if i==0:
        ax.axhline(1,color='black',ls=(0,(.1,2.55)),dash_capstyle='round',lw=1.85)
    for j,v in enumerate(samples[i]):
        if len(v)>1:
            m=np.mean(v)
            ax.errorbar(j,m,yerr=np.std(v,ddof=1),color=group[j],capsize=5,lw=.85)
            ax.plot([j-.31,j+.31],[m,m],color='black',lw=1.7)
        dx=np.linspace(-.21,.21,len(v)) if len(v)>1 and (i!=1 or j!=2) else np.zeros(len(v))
        ax.scatter(j+dx,v,s=36,c=[group[j]],zorder=5)
    if i:
        for (a,b),yy,txt in zip([(0,2),(0,1),(1,2)],[(1451,1488,1488),(1448,1518,1483),(1448,1518,1483),(1451,1486,1486),(1441,1477,1477)][i-1],
                                [('***','不显著','**'),('****',)*3,('****',)*3,('****','**','***'),('****','**','***')][i-1]):
            x1=left+(a+.7)*width/3.4
            x2=left+(b+.7)*width/3.4
            sheet.plot([x1,x2],[yy,yy],color='black',lw=1)
            label((x1+x2)/2,yy-10,txt,13 if txt=='不显著' else 18)
rect(100,1754,1545,38)
for i,xx in enumerate([352,771,1215]):
    sheet.plot(xx,1773,'o',color=group[i],ms=5)
    label(xx+88,1772,['组合01（正向）','组合02（反向）','组合03（混合）'][i],21)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

