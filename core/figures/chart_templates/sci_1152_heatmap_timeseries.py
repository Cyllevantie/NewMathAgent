# -*- coding: utf-8 -*-
"""分组指标矩阵与时序示例。数值按图估读，误差线为示意。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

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

W,H=3362,2572
u=72/160
fig=plt.figure(figsize=(W/160,H/160))
pal=['#3865ac','#73cfe3','#ed3824','#61a5da','#080812','#7ec768','#318754','#1bc495','#228e9b']
custom=os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS')
if custom:
    p=list(get_palette('auto'))
    pal=[p[i%len(p)] for i in range(len(pal))]
blue,cyan,red,sky,ink,*greens=pal
cmap=LinearSegmentedColormap.from_list('level',['#297cbe','#65a8dd','#bbd7f1','#ffffff','#f9b9bb','#f47e7f','#ee452d'])
if os.getenv('NMA_FIG_CMAP'):
    cmap=plt.get_cmap(os.environ['NMA_FIG_CMAP'])
elif custom:
    cmap=LinearSegmentedColormap.from_list('scaled',[blue,'white',red])

def axes(x,y,w,h):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    a.set_xticks([]); a.set_yticks([])
    for s in a.spines.values():
        s.set_linewidth(3*u)
    return a

def txt(x,y,s,size=40,align='center',**kw):
    fig.text(x/W,1-y/H,s,fontsize=size*u,ha=align,va='center',**kw)

def strip(x,y,w,h,c):
    fig.add_artist(Rectangle((x/W,1-(y+h/2)/H),w/W,h/H,transform=fig.transFigure,fc=c,ec='none'))

def key(x,y,items):
    for j,(c,label) in enumerate(items):
        strip(x,y+j*44,63,21,c)
        txt(x+76,y+j*44,label,37,'left')

for letter,x,y in zip('ABCDFEG',[28,1820,26,950,1820,24,2460],[27,27,888,888,888,1784,1784]):
    txt(x,y,letter,59,weight='bold',family='DejaVu Sans')

def matrix(box,data,rows,cols,scale,cb,caption,angle=55):
    x,y,w,h=box
    a=axes(*box)
    z=np.array(data)
    m,n=z.shape
    a.pcolormesh(z,cmap=cmap,vmin=scale[0],vmax=scale[1],edgecolors=(1,1,1,.17),linewidth=.5)
    a.invert_yaxis()
    for i,row in enumerate(rows):
        yy=y+(i+.5)*h/m
        txt(x-22,yy,row,38 if m==6 else 42,'right')
        strip(x-14,yy,14,3,'k')
        if m!=6:
            for j,v in enumerate(z[i]):
                a.text(j+.5,i+.5,str(v),ha='center',va='center',fontsize=(39 if m==3 else 35)*u,color='white' if v<8 and w>1000 else 'black')
    for j,col in enumerate(cols):
        xx=x+(j+.5)*w/n
        txt(xx-20,y+h+(79 if m==6 else 73),col,33 if n==12 else (34 if m==6 else 40),rotation=angle)
        if m==6: strip(xx-1,y+h,3,9,'k')
    b=axes(x+w+cb,y,34 if m!=6 else 22,h)
    b.pcolormesh(np.linspace(*scale,256)[:,None],cmap=cmap)
    b.set_ylim(0,256)
    b.set_yticks((np.arange(20,101,20)-scale[0])*256/(scale[1]-scale[0]),labels=['20','40','60','80','100'])
    b.tick_params(axis='y',length=10*u,width=3*u,left=True,right=True,labelleft=False,labelright=True,pad=20*u,direction='in',labelsize=(35 if m==6 else 41)*u)
    txt(x+w+cb+(160 if m==6 else 185),y+h/2,caption,38,rotation=-90,linespacing=1.65,multialignment='center')

txt(896,54,'系统甲的分组指标分布',44)
matrix((285,106,1103,521),[[98,100,98,101,107,101,101,101,101],[106,102,98,108,99,102,94,102,96],[2,7,29,41,47,50,43,51,86],[32,42,54,76,47,54,42,49,81]],['基准组','对比组一','对比组二','对比组三'],['指标%02d'%i for i in [1,2,3,4,6,7,10,11,12]],(2,108),34,'相对变化水平\n（占基准值的比例 %）')
strip(289,783,451,8,cyan);strip(753,783,633,8,red)
key(1393,676,[(cyan,'一类高值组'),(red,'二类高值组')])
txt(2560,99,'系统乙的分组指标分布',44)
bc=['甲组%02d'%i for i in range(1,4)]+['乙组%02d'%i for i in range(1,4)]
matrix((2035,156,1052,404),[[28,22,4,35,51,29],[95,100,101,100,101,80],[10,18,12,80,97,48]],['基准指标组','对比组一','对比指标组二'],(bc),(4,102),15,'响应占比\n（占总量的比例 %）',45)
strip(2045,727,457,8,sky);strip(2523,727,515,8,red)
key(3074,629,[(sky,'低值组'),(red,'高值组')])
txt(2549,1026,'系统甲各指标的相对变化',44)
matrix((2053,1072,969,282),[[101,99,100,101,98,100,95,100,97,100,104,96],[9,4,3,27,6,79,71,74,64,64,100,89],[92,96,97,96,89,91,97,81,95,106,102,93],[99,98,97,103,100,98,96,90,102,108,112,92]],['基准组','分组一','对比指标组二','分组三'],['指标%02d'%i for i in range(1,13)],(2,112),24,'相对变化水平\n（占基准值的比例 %）',59)
for x,w,c in [(2052,282,cyan),(2348,65,blue),(2424,574,red)]:strip(x,1521,w,8,c)
key(3031,1464,[(cyan,'一类高值组'),(red,'二类高值组'),(blue,'三类高值组')])
txt(2865,1830,'系统乙各指标的响应占比',44)
matrix((2666,1893,387,397),[[9,99,97,99],[12,30,19,14],[6,101,100,98],[23,32,31,35],[4,101,101,99],[12,37,35,41]],[bc[i] for i in (2,5,0,3,1,4)],['基准','指标一','指标二','指标三'],(3,103),39,'响应占比\n（占总量的比例 %）',45)

def chart(x,y,w,h,end,top,step,labels,colors,marks,dy,offset,sz):
    a=axes(x,y,w,h)
    a.spines[['top','right']].set_visible(False)
    a.set_xlim(-1.35,end+1.35);a.set_ylim(0,top)
    ticks=np.arange(0,end+1,step)
    a.set_xticks(ticks)
    a.set_xticks(np.arange(0,end+1,1 if end==48 else 4),minor=True)
    a.tick_params(axis='x',labelbottom=False,width=3*u,length=6*u)
    a.tick_params(axis='x',which='minor',length=4*u,width=2*u)
    for t in ticks:
        txt(x+(t+1.35)*w/(end+2.7),y+h+(45 if end==48 else 30),str(t),sz,rotation=45)
    a.set_yticks(np.linspace(0,top,5 if end==24 else 4))
    a.tick_params(axis='y',labelsize=(35 if end==24 else 40)*u,width=3*u,length=6*u,pad=7*u)
    txt(x+w/2,y+h+102,'时间（序号）',43 if end==48 else 39)
    txt(x-122,y+h/2,'信号强度比（指标甲 / 指标乙）',37,rotation=90)
    for j,(s,c,m) in enumerate(zip(labels,colors,marks)):
        yy=y+offset+dy*j
        filled=end==48 and j>0
        fig.add_artist(plt.Line2D(np.array([x+18,x+38,x+58])/W,[1-yy/H]*3,transform=fig.transFigure,color=c,marker=m,markevery=[1],ms=13*u,mew=2.5*u,mfc=c if filled else 'none',lw=2.4*u))
        txt(x+70,yy,s,32 if end==72 else 36,'left')
    return a

def trace(a,t,v,e,c,m,filled=False):
    a.errorbar(t,v,yerr=e,color=c,lw=2.3*u,marker=m,ms=(12 if len(t)==25 else 14)*u,mfc=c if filled else 'none',mew=2.5*u,capsize=7*u,elinewidth=2.2*u)

def bracket(coords):
    xx,yy=np.array(coords).T
    fig.add_artist(plt.Line2D(xx/W,1-yy/H,transform=fig.transFigure,lw=3*u,c='k'))

txt(495,913,'系统甲',44)
cs=[blue]*3+[cyan]*3+[red]*3
marks='os^'*3
a=chart(183,1033,592,532,72,.3,8,['指标%02d（%s）'%(i+1,'丙甲乙'[i//3]) for i in range(9)],cs,marks,37.5,-36,35)
series=[
[6,10,14,110,130,178,211,242,265,283],
[7,14,25,44,63,90,122,170,211,260],
[7,10,20,30,47,79,115,148,186,226],
[23,28,65,82,86,105,119,133,148,165],
[20,29,64,92,128,163,192,223,248,272],
[11,20,36,60,90,120,153,181,211,225],
[6,7,11,17,27,39,54,69,85,101],
[17,21,29,36,41,53,65,77,87,103],
[12,14,22,31,43,55,62,70,84,98]]
rng=np.random.default_rng(8683)
t=np.arange(0,73,2)
for j,v in enumerate(series):
    q=np.interp(t,np.arange(0,73,8),v)
    if j==0: q[8:12]=[28,94,111,112]
    if j==4: q[5:8]=[53,61,62]
    q+=rng.normal(0,1.4,len(t))
    e=(5+np.sqrt(q)*rng.uniform(.45,1.6,len(t)))*(.7 if j in (0,3) else 1)
    trace(a,t,q/1000,e/1000,cs[j],marks[j])
for y,b in [(1055,1294),(1328,1423)]:
    bracket([(779,y),(787,y),(787,b),(779,b)])
bracket([(787,1130),(796,1130),(796,1368),(787,1368)])
txt(821,1238,'p=0.0042',34,rotation=90)
txt(1375,913,'系统乙',44)
txt(1375,971,'（甲组低值，乙组高值）',42)
cs=[sky]*3+[red]*3
a=chart(1088,1033,531,532,24,.2,2,bc,cs,marks,49,18,24)
t=np.arange(0,25,2)
for i,v in enumerate([[6,6,7,8,26,87,135,144,140,131,122,115,112],[4,4,4,5,10,45,90,107,109,110,111,114,117],[8,11,13,17,31,62,91,104,109,111,113,115,120],[22,25,29,34,41,49,55,61,67,73,78,83,88],[23,26,31,37,47,55,61,67,73,80,86,92,96],[22,25,30,34,36,39,40,42,45,48,51,55,59]]):
    err=np.array([2,3,3,6,10,17,21,19,15,12,11,10,10]) if i==0 else np.array([3,3,4,5,8,10,8,8,7,8,8,9,10]) * [1,.45,.85,1.55,1.9,.95][i]
    trace(a,t,np.array(v)/1000,err/1000,cs[i],marks[i])

cs=[ink,ink]+greens
marks='osov^s'
t=np.arange(0,49,2)
for k,(x,title) in enumerate(zip([216,994,1772],['指标02（一类高值组）','指标05（三类高值组）','指标09（二类高值组）'])):
    txt(x+270,1799,title,44)
    a=chart(x,1852,585,586,48,.3,4,['基准组','分组一','对比指标组二','对比指标组三','对比指标组四','对比指标组五'],cs,marks,49,24,27)
    if k<2:
        bracket([(x+214,1925),(x+335,1925),(x+335,1978),(x+325,1978)])
        txt(x+344,1951,'P < 0.0001',33,'left')
    for j,(c,m) in enumerate(zip(cs,marks)):
        end=[[65,210,83,162,141,165],[39,199,47,190,170,209],[45,79,52,68,67,72]][k][j]
        if k==0:
            q=np.interp(t,[0,6,8,10,14,20,24,48],[12,19,26,53,58,67,80,end]) if j not in (0,2) else np.interp(t,[0,8,48],[12,20,end])
            if j==1:q+=np.interp(t,[0,14,24,38,48],[0,0,17,20,0])
        elif k==1:
            q=np.interp(t,[0,12,14,20,24,48],[16,25,35,90,98,end]) if j not in (0,2) else np.interp(t,[0,12,48],[15,22,end])
            if j==1:q+=np.interp(t,[0,16,20,25,48],[0,-8,8,0,0])
        else:
            q=16+(end-16)*(t/48)**1.27
        q+=rng.normal(0,.65,len(t))
        err=(4+.08*q)*[1,1,.55,.83,.8,.49][j]
        if k==1:err+=np.exp(-((t-20)/5)**2)*[0,11,0,7,6,14][j]
        trace(a,t,q/1000,err/1000,c,m,j>0)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.025,facecolor='#FFFFFF')
plt.close(fig)

