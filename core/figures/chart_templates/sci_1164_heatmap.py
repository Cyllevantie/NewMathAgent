# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Rectangle, Polygon, PathPatch
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from matplotlib.transforms import Affine2D
from matplotlib.colors import LinearSegmentedColormap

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
rng = np.random.default_rng(8695)
base = ['#c01e25','#316fa5','#9c8181','#dcdbda','#26ae4e','#3855a0','#faa616','#df1726']
custom = os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS')
pal = list(get_palette('auto')) if custom else base
red,blue,taupe,gray,*ink = [pal[i%len(pal)] for i in range(8)]
cname=os.getenv('NMA_FIG_CMAP','').strip()
heat=plt.get_cmap(cname) if cname else LinearSegmentedColormap.from_list('strength',['#fffafa',red if custom else '#eb2229'])
fig=plt.figure(figsize=(2912/240,3485/240),dpi=240)
a=fig.add_axes([0,0,1,1],xlim=(0,2912),ylim=(3485,0))
a.axis('off')
def t(x,y,s,size=37,c='k',align='center',bold=False,angle=0):
    a.text(x,y,s,fontsize=size*.3,color=c,ha=align,va='center',weight='bold' if bold else 'normal',rotation=angle,zorder=8)
def line(xs,ys,w=2,c='k',z=4):
    a.plot(xs,ys,lw=.3*w,color=c,zorder=z,solid_capstyle='round')
def rect(x,y,w,h,c,edge='none',lw=1.8):
    a.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw*.3))
def oval(x,y,w,h,c,edge='none',angle=0):
    a.add_patch(Ellipse((x,y),w,h,angle=angle,facecolor=c,edgecolor=edge,lw=.6,zorder=5))
def poly(pts,c,edge='none',lw=2):
    a.add_patch(Polygon(pts,fc=c,ec=edge,lw=lw*.3,zorder=5))
for label,y in zip('ABCD',[25,714,1634,2555]):
    t(30,y,label,53,bold=True)
# A 分组示意及模拟信号
t(27,79,'对照组 ＋',44,'k','left')
t(227,79,'实验组',44,red,'left')
for j,(y,stage,tm) in enumerate(zip([163,315,490],['初期','中期','后期'],['3 周','4 个月','8 个月'])):
    t(29,y,stage+'工况',39,'k','left')
    t(29,y+43,'（'+tm+'）',31,'k','left')
    x=285
    s=[.76,1,1][j]
    b=y+52
    body=['#48413d','#564e49','#676461'][j]
    u=np.linspace(0,1,45)
    line(x-s*(42+125*u),b+s*(10+49*u**5+7*np.sin(3*u)),7,'#bd9286')
    for dx in [-55,-16,37]:
        line([x+s*dx,x+s*(dx+3)],[b+27*s,b+49*s],8,'#996f61')
        oval(x+s*(dx+4),b+49*s,19*s,9*s,'#bf968d')
    oval(x-10*s,b-5*s,114*s,93*s,body,'#433a35',14)
    for dx in [-22,49]:
        oval(x+s*dx,b-28*s,28*s,39*s,'#b78f86','#6a5249',dx*.5)
        oval(x+s*dx,b-26*s,16*s,24*s,'#cba29a')
    oval(x+15*s,b+3*s,73*s,75*s,body,'#403935')
    for dx in [-2,29]:
        oval(x+dx*s,b+3*s,9*s,11*s,'#291f1c')
        oval(x+dx*s,b+1*s,2*s,2*s,'white')
    oval(x+14*s,b+29*s,12*s,6*s,'#cf978c')
for x in [368,673]:
    a.arrow(x,366,57,0,width=8,head_width=30,head_length=29,length_includes_head=True,color='black')
for i in range(3):
    oval(478+i*28,190,67+14*i,50+18*i,'#ddbeb6','#d9a6a0')
for x in [501,571]:
    a.plot([x,x],[139,243],ls=':',lw=.8,c='#a44245')
rect(622,155,13,106,'#eeeeee','#c8c8c8')
rect(622,232,13,29,'#69bfd8')
rect(626,125,6,34,'#eeeeee','#cccccc')
rect(610,120,38,7,'#efefef','#ccc')
line([467,467,543,543],[294,369,369,398],3)
line([642,642,566,566],[294,369,369,398],3)
for i in range(78):
    x,y=(rng.uniform(477,631),rng.uniform(299,360)) if i<58 else (rng.uniform(491,613),rng.uniform(405,455))
    oval(x,y,17,11,rng.choice(['#088047','#086b37','#9291bd','#fa8572']),'#484448',rng.uniform(-60,60))
t(457,383,'分选',23)
for i,c in enumerate(['#009b71','#ffb119','#969696','#0073ae',red]):
    dx=i-2
    x,y=554+dx*30,468-4*dx**2
    X,Y=x+dx*19,y+104-2*dx**2
    for w,col in [(25,'#211f20'),(12,'white')]:
        line([x,X],[y,Y],w,col)
    line([(X+x)/2,X],[(Y+y)/2,Y],11,c)
    line([x-10,x+10],[y+dx*2,y-dx*2],6)
line([667,680],[571,595],3)
t(711,625,'目标单元',43)
t(805,116,'指标 27',36)
t(805,160,'信号检测',36)
for y in [310,474]:
    line([739,750,785,806,850,872],[y+16,y+21,y+10,y+22,y+12,y+17],4)
    for x in [778,833]:
        for k in range(3):
            oval(x-16+k*15,y,17,51,['#bababa','#888','#575757'][k],'#292929',-22)
    line([836,839,855],[y-35,y-54,y-77],6,'#424242')
    line([832,853,871],[y-70,y-79,y-106],10,'#555')
    line([853,861],[y-79,y-55],10,'#555')
t(1136,76,'区域 01  高响应区',41,'k','left')
t(2108,76,'区域 02',41,'k','left')
line([2400,2709],[81,81],3)
for x,w in [(2399,14),(2413,5),(2425,5),(2443,5),(2492,9),(2589,43),(2632,78)]:
    h=18 if w in [14,78] else 30
    rect(x,81-h/2,w,h,'#222')
for x in range(2430,2580,22):
    line([x,x+8,x],[75,81,87],3)
for p,x in enumerate([1132,2113]):
    rect(x,150,722,507,'none','#444')
    for g in range(2):
        line([x-22]*2,[175+253*g,383+253*g],4)
        t(x-39,276+253*g,['对照','实验'][g],40,['k',red][g],'right')
    u=np.arange(722)
    for j in range(6):
        y=234+j*84.6
        t(x+20,y-42,['3 周','4 月','8 月'][j%3],34,'k','left')
        if p==0:
            peaks=[(176,5,.14),(234,23,.5),(285,11,.22),(307,6,.7),(325,7,.52),(348,16,.24),(369,6,.52),(386,10,.4),(461,12,.16),(480,6,.56),(488,3,1),(500,3,.96),(516,10,.3),(555,16,.11),(575,5,.16)]
        else:
            peaks=[(282,5,.3),(310,14,.46),(328,8,.27),(360,11,.9),(382,7,1),(419,8,.5),(440,11,.32)]
            if j<3: peaks= [(rng.integers(230,495),rng.integers(3,9),rng.random()) for _ in range(9)]
        q=sum(amp*rng.uniform(.7,1.2)*np.exp(-.5*((u-m)/w)**2) for m,w,amp in peaks)
        q*=np.interp(u,u[::2],rng.uniform(.75,1.23,len(u[::2])))
        q*=([77,58,43,80,44,31] if not p else [12,12,12,17,48,80])[j]/q.max()
        for _ in range(23):
            q+=rng.uniform(0,3)*np.exp(-.5*((u-rng.integers(722))/4)**2)
        a.fill_between(x+u,y,y-q,color=taupe if j<3 else red,lw=0,step='mid')
        line([x,x+722],[y,y],1.8,'#454545')
# B 依据图示数量合成散点
t(25,769,'峰值位置的指标 27 信号',48,'k','left')
up=[1485,3482,4047]
down=[411,1656,1736]
times=['3 周','4 月','8 月']
for j,x in enumerate([146,1138,2126]):
    dx=[57,58,58.5][j]
    dy=[54.7,57,58.5][j]
    rect(x,844,688,670,'none','k')
    for k in range(0,12,2):
        xx,yy=x+14+k*dx,1500-k*dy
        line([xx,xx],[1514,1519])
        line([x-4,x],[yy,yy])
        t(xx,1537,str(k),28,'#444')
        t(x-12,yy,str(k),28,'#444','right')
    if j==0:
        t(487,1581,'对照组  $\\mathrm{log}_2$(标准化信号 + 1)',40)
        t(60,1169,'实验组  $\\mathrm{log}_2$(标准化信号 + 1)',40,angle=90)
    t(x+676,876,times[j],44,'k','right')
    for k,(count,c,name) in enumerate([(up[j],red,'升高'),(down[j],blue,'降低')]):
        tx=x+14 if not k else x+676
        align='left' if not k else 'right'
        ty=876 if not k else 1437
        t(tx,ty,'实验组信号'+name,38,c,align)
        t(tx,ty+49,f'倍数 ≥ 2   {count:,}',37,c,align)
    n=74000
    v=11.2*rng.beta(2.1,2.9,n)
    e=rng.normal(size=n)*(.85-.065*v)
    X,Y=v-e,v+e
    for arr in [X,Y]:
        arr[:]=np.log2(1+np.maximum(0,np.rint((2**arr-1)*[6,2,3][j]))/[6,2,3][j])
    mask=(np.maximum(X,Y)>=2)&(np.maximum(X,Y)<11.35)&(np.abs(X-Y)<1.05+np.maximum(0,5.6-v)*.68)
    def dots(X,Y,c,alpha):
        a.scatter(x+14+dx*X,1500-dy*Y,s=1.44,c=c,alpha=alpha,linewidths=0)
    dots(X[mask],Y[mask],gray,.32)
    for k,count in enumerate([up[j],down[j]]):
        v=rng.triangular(3.1 if not k else 2.7,5.4 if not k else 5.1,9.15 if not k else 8.25,count)
        d=rng.exponential([.32,.56,.54][j] if not k else .3,count)
        lo=np.maximum(0,v-d*.65-np.maximum(0,5.6-v)*.25)
        hi=v+1+np.minimum(d*.35,1.4)+np.maximum(0,5.6-v)*.42
        if k: dots(hi,lo,blue,.75)
        else: dots(lo,hi,red,.79)
# C 虚构的四类符号，仅表示构图和权重
t(27,1692,'实验组目标单元中指标 27 信号增强的峰值模式',47,'k','left')
glyphs=[TextPath((0,0),s,size=1,prop=FontProperties(family='DejaVu Sans',weight='bold')) for s in 'RXQZ']
def logo(x,y,n):
    for j in range(n):
        order=rng.permutation(4)
        weights=np.sort(rng.dirichlet([.34,.34,.34,.34]))
        bottom=y+30
        for idx,h in zip(order,weights*60):
            path=glyphs[idx]
            b=path.get_extents()
            if h>1.1:
                tr=Affine2D().translate(-b.x0,-b.y0).scale(30/b.width,-h/b.height).translate(x+31*j,bottom)
                a.add_patch(PathPatch(path,transform=tr+a.transData,fc=ink[idx],lw=0))
            bottom-=h
ratios=[['52.8/15.7','41.0/12.5','8.5/1.1','20.0/9.7','12.1/5.5','8.5/3.3','3.6/0.8'],['48.5/14.1','31.0/9.3','14.7/4.1','18.7/8.0','23.5/14.1','3.3/0.8','2.1/0.4'],['47.3/13.6','27.7/9.5','17.9/5.1','12.8/4.7','2.5/0.3','16.1/9.2','4.0/1.1']]
for j,x in enumerate([29,1016,2000]):
    t(x,1766,f'{times[j]}    样本数 = {up[j]:,}',45,'k','left')
    for y in [1816,1886,2433]:
        line([x,x+901],[y,y],5)
    t(x,1850,'富集模式',34,'k','left')
    t(x+470,1850,'匹配类别',33)
    t(x+672,1833,'目标占比 (%)',24)
    t(x+672,1865,'背景占比 (%)',24)
    line([x+590,x+753],[1851]*2,2.5)
    t(x+838,1850,'显著性',33)
    rect(x-12,1976,923,71,'#f4faf4')
    for i in range(7):
        y=1940+73*i
        num=[[1,2,3,6,9,4,8],[1,2,3,4,9,7,8],[1,2,3,4,10,9,7]][j][i]
        exp=[[189,132,54,25,17,16,14],[412,227,109,73,40,29,24],[481,197,158,75,44,36,35]][j][i]
        if num in (7,10):
            rect(x+380,y-32,180,64,'#fdf3f3' if num==7 else '#fff8f2')
        logo(x-3,y,[[10,8,10,10,8,8,12],[12,8,10,8,8,10,10],[12,8,10,10,12,10,12]][j][i])
        t(x+470,y,f'模式 {num:02}',34,bold=i==1)
        t(x+672,y,ratios[j][i],31)
        t(x+838,y,f'1e-{exp}',31)
# D 六行色阶与显著性标记
t(24,2610,'富集模式',47,'k','left')
t(24,2787,'指标响应水平',45,'k','left')
line([24,336],[2815]*2,4)
values=['7556 6541 87555 8887754 7753 8755 66445 776 5002',
        '7555 6541 87555 8887876 7753 8865 66444 766 6104',
        '7556 6541 87555 9997887 7753 8754 66445 766 5115',
        '7555 6541 86455 9988787 7754 8754 66444 766 6345',
        '7556 6541 87655 9887764 7763 8765 66434 766 5003',
        '7555 6541 86455 8887765 7754 8754 66444 766 6334']
signs=['.... ..+. +.... ....... .... .... ..... ... ++..',
       '...- ..+. .--.. --..... -... ...- ..... --. +++.',
       '...- ..+. .--.. --...++ +--+ ...- ..++. -.. ++++']
for j,y in enumerate([2852,3037,3221]):
    t(78,y+74,times[j],45)
    line([164,164],[y+14,y+135],5)
    t(269,y+37,'对照组',39)
    t(269,y+113,'实验组',39,red)
    for g,x in enumerate([375,634,894,1194,1594,1847,2102,2405,2672]):
        symbols=signs[j].split()[g]
        w=len(symbols)*48
        if not j:
            t(x+w/2,2612,f'模式 {g+1:02}' if g<8 else '其他增强模式',37)
            line([x+4,x+w-5],[2653]*2,5)
        for k,s in enumerate(symbols):
            xx=x+48*k
            if not j: t(xx+27,2760,f'项 {g+1}{k+1:02}',32,angle=84)
            for r in range(2):
                value=int(values[2*j+r].split()[g][k])
                rect(xx,y+74*r,48.2,74.6,heat((value+rng.uniform(-.18,.18))/9.75))
            if s!='.':
                col=blue if s=='+' else '#865e5e'
                t(xx+13,y+116,'*',51,col,bold=True)
                d=-1 if s=='+' else 1
                a.arrow(xx+36,y+112-d*21,0,d*41,head_length=10,head_width=15,width=1.4,length_includes_head=True,color=col,lw=.35,zorder=7)
        line([x,x+w],[y+74]*2,4.5)
t(2479,3461,'$\\mathrm{log}_2$(响应值 + 1)',33,'k','right')
for i in range(6):
    rect(2504+59*i,3447,56,36,heat(i/5),'#222',2.5)
    t(2532+59*i,3420,str(i*2),34)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

