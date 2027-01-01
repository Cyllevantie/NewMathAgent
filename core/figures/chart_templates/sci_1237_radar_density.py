# -*- coding: utf-8 -*-
"""多组响应分布与综合比较。数据据参考图估读，样本点与分布噪声为模拟。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle, Wedge, Polygon
from scipy.interpolate import PchipInterpolator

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
W,H=1220,1757
fig=plt.figure(figsize=(W/120,H/120))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
rng=np.random.default_rng(8771)
colors=['#6565d6','#6db3bf','#ffa465','#67959e','#c26666','#92dcfa','#e36aa3','#d3d3d3']
pie=['#ffb77d','#ffff00','#ff0000','#0014d5','#bb01d9','#f9ffbe','#facbf0','#d3d3d3']
hist,edge,ref='#b4dbff','#4baaff','#305593'
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(8)]
    pie=colors.copy()
    hist=edge=colors[1]
    ref=colors[0]
if os.getenv('NMA_FIG_CMAP'):
    cm=plt.get_cmap(os.environ['NMA_FIG_CMAP'])
    pie=cm(np.linspace(.03,.97,8))
    hist,edge,ref=cm(.73),cm(.4),cm(.12)
names=['基准组','方案乙','方案甲','方案丙','方案丁','方案戊','联合组','对照组']
def txt(x,y,s,size=24,ha='center',rot=0):
    ax.text(x,y,s,fontsize=size*.6,ha=ha,va='center',rotation=rot,zorder=8)
def line(x,y,w=1,c='k',**kw):
    ax.plot(x,y,lw=w*.6,color=c,zorder=4,**kw)
def rect(x,y,w,h,c='none',lw=1):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor='k',lw=lw*.6))
def arrow(x,y,u,v,size=11):
    ax.annotate('',(u,v),(x,y),arrowprops=dict(arrowstyle='-|>',mutation_scale=size,shrinkA=0,shrinkB=0,color='k',lw=.65))
for letter,(x,y) in zip('ABCDEFGHIJ',[(19,18),(324,18),(633,18),(942,18),(15,419),(15,707),(501,707),(16,1114),(861,1115),(16,1494)]):
    txt(x,y,letter,24)
def bars(x,y,step,scale,ticks,values,errs,brackets,order=range(8),angle=False):
    xs=x+step*(np.arange(8)+.67)
    line([x,x],[y,y-scale*ticks[-1]])
    line([x,x+step*8.35],[y,y])
    for t in ticks:
        yy=y-scale*t
        line([x-12,x],[yy,yy])
        txt(x-15,yy,t,24,'right')
    for i,(xx,m,e,j) in enumerate(zip(xs,values,errs,order)):
        yy=y-scale*m
        rect(xx-step*.33,yy,step*.66,y-yy,colors[j] if not (x==114 and j==3 and not os.getenv("NMA_FIG_PALETTE") and not os.getenv("NMA_FIG_CUSTOM_COLORS")) else '#689b61')
        line([xx,xx],[y,y+12])
        line([xx,xx],[yy,yy-e*scale],1.4)
        line([xx-step*.15,xx+step*.15],[yy-e*scale]*2,1.4)
        n=6 if angle else 8
        sx=xx+step*np.tile([-.17,.12],n//2)+rng.uniform(-.08,.08,n)*step
        sy=yy-scale*e*(np.linspace(-2.6,2.3,n)+rng.normal(0,.32,n))
        ax.scatter(sx,np.minimum(sy,y-1),s=15 if x==114 else 5 if angle else 2.8,marker=(8,1,0) if x==114 else 'o',c='k',linewidths=0,zorder=5)
        if angle:
            txt(xx,y+48,names[j],18 if x==950 else 21,rot=90)
    for k,(idx,top,end,count) in enumerate(brackets):
        line([xs[0],xs[0],xs[idx],xs[idx]],[top+(40 if k==0 else 13),top,top,end])
        txt((xs[0]+xs[idx])/2,top-9,'*'*count,22)
for i,x in enumerate([175,483,790,1093]):
    txt(x,29,'指标'+ '一二三四'[i])
txt(625,55,'处理后样本的响应水平',22)
for x,name in zip([16,326,636,949],['指标一','指标二','指标三','指标四']):
    txt(x,257,name+'占比（%）',19,rot=90)
bars(95,321,22.55,1.25,range(0,101,20),[28,33,39,44,52,60,60,1],[4,4,5,4,5,6,6,1],[(3,219,237,2),(4,189,223,4),(5,159,223,4),(6,129,223,4),(7,99,300,4)])
bars(396,321,24.1,5.35,range(0,26,5),[4.1,4.7,6.6,7.3,8.5,11.9,14.8,1.7],[1,1,1,1.7,1.8,1.5,2,.8],[(5,187,217,3),(6,139,187,4)])
bars(706,321,24.1,2.67,range(0,51,10),[9.5,19.5,21.5,25.2,26.5,33,33.2,.6],[2,3.5,4,2,2.5,3,3,.2],[(2,185,195,1),(3,160,211,2),(4,131,211,3),(5,100,193,4),(6,72,185,4)])
bars(1012,322,22,4.07,range(0,31,10),[3.4,7.1,7.8,9.4,9,13,13.7,.2],[1,1.7,1.8,2,1.2,2.9,3.6,.5],[(5,178,218,2),(6,127,196,2)])
for i,x in enumerate([9,153,305,457,611,766,922,1104]):
    rect(x,352,32,13,colors[i])
    txt(x+48,358,names[i],21,'left')
txt(626,419,'增长分布')
# 每条分布用等间距的包络节点、局部随机扰动和两段阈值线重建。
profiles=[
[0,0,0,0,0,2,1,6,11,30,44,88,10,1,0,0,0],
[0,0,0,1,5,1,4,10,9,12,38,94,68,31,7,0,0],
[0,0,1,2,5,13,27,20,36,54,46,64,88,30,13,1,0],
[0,5,3,10,15,16,36,30,46,41,78,97,54,18,8,4,0],
[0,3,7,18,22,44,40,69,78,60,80,92,52,16,6,2,0],
[0,0,3,8,20,66,90,86,108,92,72,78,56,20,4,0,0],
[3,20,40,64,80,95,93,82,73,92,97,85,42,13,1,0,0],
[0,0,0,0,0,0,0,2,12,60,110,86,22,5,0,0,0]]
for i,(x,j,p,a) in enumerate(zip([16,167,317,468,619,769,920,1074],[0,1,3,2,4,6,5,7],profiles,[16.7,18,44.4,46.7,65.3,70.8,75,1.65])):
    txt(x+63,454,names[j],23)
    u=np.linspace(0,16,210)
    h=PchipInterpolator(np.arange(17),p)(u)
    noise=rng.normal(size=len(u))*((.7+.37*np.sqrt(h)) if i==7 else (1.3+1.35*np.sqrt(h)))
    if i<3:
        noise+=rng.exponential(1.8 if i==2 else 3,len(u))*np.sqrt(h)*.64
    v=603-np.clip(h+noise,0,125)
    xx=x+u*126/16
    ax.fill_between(xx,603,v,color=hist,lw=0)
    line(xx,v,.55,edge)
    rect(x,469,126,134,lw=.65)
    for t in range(1,27):
        line([x-2-(t%5==0)*2,x],[603-t*4.95]*2,.6)
        line([x+t*4.6]*2,[603,605+(t%5==0)*2],.6)
    b=x+(65 if i==7 else 76)
    y=566 if i==7 else 575
    for l,r,yy in [(x,b,y),(b,x+126,y+7)]:
        line([l,l,r,r],[yy-3,yy,yy,yy+3],1.2)
    txt(x+2,484,f'{a:.2f}' if i==7 else f'{a:.1f}',15,'left')
    txt(x+95,484,f'{100-a:.1f}',15)
arrow(13,626,1198,626,13)
txt(13,652,'追踪信号强度',24,'left')
txt(249,707,'增长率')
txt(33,890,'处理后样本的\n增长占比（%）',22,rot=90)
bars(114,998,38.3,2.675,range(0,81,20),[8,14,14,24.5,29,47,50,.4],[2,3,4,5,4,5,4,.6],[(3,858,874,1),(4,825,883,2),(5,789,822,4),(6,747,809,4)],[0,2,1,3,4,5,6,7],True)
txt(879,778,'连续负载下的衰减测试',23)
txt(680,813,'重复加载单元',22)
txt(577,987,'基准传感单元',23)
# 输入、载荷和测量过程示意
for r,c in [(29,'#b6dfbd'),(18,'#6bb087')]:
    ax.add_patch(Circle((581,900),r,fc=c,ec='#638e76',lw=.45))
angles=np.arange(6)*np.pi/3+np.pi/2
for t in angles:
    d=np.array([np.cos(t),np.sin(t)])
    for side in [-2,2]:
        a=np.array([581,900])+side*d[::-1]*[-1,1]
        line(*(a[:,None]+d[:,None]*[26,52]),.8,'#145468')
        line(*(a[:,None]+d[:,None]*[41,53]),3,'#096991')
for i,x in enumerate([684,772,864,946]):
    t=np.linspace(0,2*np.pi,80,endpoint=False)
    for r,c,off in [(22,'#ffb7b7',0),(10,'#dd8587',3)]:
        rad=r*rng.uniform(.89,1.11,len(t))
        ax.add_patch(Polygon(np.c_[x+off+rad*np.cos(t),862+off+rad*np.sin(t)],fc=c,ec='#d87273',lw=.4))
    arrow(x+3,897,x+13,917,9)
    xx=[696,786,875,957][i]
    line([xx,xx],[922,929],.7)
    txt(xx,945,i*2)
arrow(696,925,995,925,5)
txt(833,990,'天')
rect(1007,886,205,77,lw=1.3)
txt(1109,924,'衰减程度\n综合评估',23)
shares=[[4.5,8,23,11,9,21,4,19.5],[1.5,16,22.5,3,13,23,10,11],[5.5,12,22,6,10,18,7,19.5],[2,14,25,4,15,17,14,9],[3,11,11.5,4,10,21,18,21.5],[2,14,18,4,12.5,20,14.5,15],[1,16,18,2,14,22,17,10],[1.7,.5,.2,.5,.2,2,.2,94.7]]
for j,parts in enumerate(shares):
    x=[65,189,313,437][j%4]
    y=1227+154*(j//4)
    txt(x,y-76,names[[0,2,1,3,4,5,6,7][j]],22)
    start=-90
    for val,c in zip(parts,pie):
        stop=start+3.6*val
        ax.add_patch(Wedge((x,y),53,start,stop,fc=c,ec='none'))
        start=stop
    ax.add_patch(Circle((x,y),53,fill=False,lw=.75))
for x,label in zip([574,646,722],['信号甲','信号乙','信号丙']):
    txt(x,1163,label,20)
for j,pattern in enumerate(['-+-','-++','+++','++-','+-+','+--','--+','---']):
    y=1190+j*29.4
    rect(520,y-4.5,24,9,pie[j])
    for x,s in zip([574,646,722],pattern):
        txt(x,y,s,24)
txt(1063,1116,'指标五')
txt(1177,1133,'第8天',22)
txt(870,1294,'指标五达标占比（%）',21,rot=90)
bars(950,1379,30.7,1.71,[0,50,100],[79,79,75,76,73,58,55,10],[4,3,2,4,4,8,3,2],[(5,1194,1230,2),(6,1153,1183,2)],[0,2,1,3,4,5,6,7],True)
# 四轴矩形雷达图。由左上起顺时针，单位为百分比。
dims=[[5,21,21,11],[6,27,23,12],[6,33,23,23],[9,30,27,30],[18,33,44,48],[18,34,46,50]]
for x,j,vals in zip([15,213,413,615,815,1017],[2,1,3,4,5,6],dims):
    txt(x+94,1495,names[j],23)
    center=np.array([x+94,1629])
    rays=np.array([[-94,-79],[94,-79],[94,79],[-94,79]])
    for k in range(1,6):
        ax.add_patch(Polygon(center+rays*k/5,fill=False,ec='k',lw=.75 if k==5 else .48,zorder=4,ls='-' if k==5 else (0,(5,4))))
    for ray in rays:
        line(*np.array([center,center+ray]).T,.6,ls=(0,(2,2)))
    for data,c,opacity in [(vals,colors[{1:2,2:1}.get(j,j)] if j!=3 or os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS') else '#839870',.77),([6,11,20,9],ref,.86)]:
        ax.add_patch(Polygon(center+rays*np.array(data)[:,None]/50,fc=c,alpha=opacity,ec='k',lw=.65,zorder=3))
for k in range(3):
    txt(60+k*23,[1556,1581,1601][k],str(50-k*20)+'%',23)
for x,y,s in [(410,1519,'作用强度'),(646,1523,'联合响应'),(398,1738,'增长率'),(613,1740,'未达标率')]:
    txt(x,y,s,22)
for pts in [(400,1535,411,1548),(613,1535,602,1549),(402,1727,412,1711),(616,1726,602,1711)]:
    arrow(*pts)
rect(1099,1520,26,16,ref)
txt(1165,1528,names[0],21)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

