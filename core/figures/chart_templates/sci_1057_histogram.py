# -*- coding: utf-8 -*-
"""六面板对比图。数值和分布按参考图估读，仅用于版式示意。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle, Polygon, FancyArrowPatch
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

def _resolve_colors():
    base = ['#cf1126','#84abbd','#e6e6e6','#00a89d','#ff9197','#91aea6','#39366c','#ffdc13','#e45183']
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        base = [pal[i % len(pal)] for i in range(len(base))]
    name = os.getenv("NMA_FIG_CMAP")
    if name:
        base[3] = plt.get_cmap(name)(.61)
    return base

red,blue,gray,teal,pink,sage,purple,gold,rose = _resolve_colors()
ink = '#121215'
rng = np.random.default_rng(8583)
fig = plt.figure(figsize=(8,9.08))
ax = fig.add_axes([0,0,1,1],xlim=(0,800),ylim=(908,0))
ax.set_axis_off()
def label(x,y,s,size=11,c=ink,r=0,align='center',bold=False):
    ax.text(x,y,s,fontsize=size*.72,ha=align,va='center',rotation=r,color=c,
            weight='bold' if bold else 'normal',zorder=8,linespacing=1.07)
def line(x,y,u,v,c=ink,w=.7,ls='-'):
    ax.plot([x,u],[y,v],c=c,lw=w,ls=ls,solid_capstyle='butt',zorder=4)
def rect(x,y,w,h,fc='none',ec=ink,lw=.65,z=2):
    ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec,lw=lw,zorder=z))
def oval(x,y,w,h,fc,ec=ink,lw=.5,a=0,z=2):
    ax.add_patch(Ellipse((x,y),w,h,angle=a,fc=fc,ec=ec,lw=lw,zorder=z))
def arrow(x,y,u,v,bend=0):
    ax.add_patch(FancyArrowPatch((x,y),(u,v),connectionstyle=f'arc3,rad={bend}',arrowstyle='->',mutation_scale=6,lw=.65,color=ink,zorder=4))
for x,y,t in [(17,36,'A'),(368,36,'B'),(17,256,'C'),(17,536,'D'),(17,722,'E'),(451,722,'F')]:
    label(x,y,t,13,bold=True)
for y,s in [(22,'多组样本的状态分布与信号变化'),(525,'状态一致性指标')]:
    line(13,y,792,y,teal,.45)
    label(401,y-10,s,12,teal)
label(95,50,'样本簇群与状态分类',12)
label(55,83,'信号组合',11)
for x,y in [(44,97),(57,97),(51,106)]:
    ax.scatter(x,y,s=19,marker='*',color=pink,ec=red,lw=.35)
def cluster(x,y,multi):
    oval(x,y-5,79,18,'white','#999999')
    oval(x,y,79,21,pink,'#9c7878')
    oval(x,y-5,79,18,'none','#999999')
    for i in range(12):
        dx = (i%6-2.5)*10.5 + rng.uniform(-2,2)
        dy = (i//6-.5)*7 + rng.uniform(-1,1)
        color = teal if multi and i in (1,3,5,8,9) else purple
        oval(x+dx,y+dy,10,6,color,ink,.35,rng.uniform(-40,40),3)
        oval(x+dx,y+dy,5,3,pink,'none',z=4)
cluster(59,146,False)
cluster(141,97,True)
arrow(64,101,83,129,-.55)
arrow(115,136,124,107)
arrow(115,153,124,181)
# 抽象簇群轮廓
t = np.linspace(0,2*np.pi,120)
ax.fill(140+37*np.cos(t)+5*np.sin(3*t),198+17*np.sin(t)+2*np.cos(5*t),fc=gray,ec='#969696',lw=.55)
for j in range(16):
    oval(123+rng.normal()*4,199+rng.normal()*4,11,7,[teal,purple,pink][j%3],ink,.4,j*36,3)
for y,s in [(109,'状态一的信号'),(179,'状态二的信号')]:
    for i in range(62):
        rect(190+2*i,y-9,2,18,str(.95+.05*abs(i-31)/31),'none',0,1)
    label(240,y,s)
line(98,144,279,144)
for i,(x,c) in enumerate(zip([113,201,234,270],[purple,gold,rose,red])):
    oval(x,144,17,17,c,ink,.8,z=5)
    label(x,144,f'{i:02}',10,'white' if not i else ink)
    if i:
        for y in (122,166):
            arrow(x,144,x,y)
for x in (217,252):
    oval(x,144,3,3,ink,z=5)
label(321,144,'信号分布\n统计分析',11)
groups = ['组 01','组 02','组 03']
label(395,36,groups[0],11)
for x,u,s,c in [(425,500,'基准组',ink),(512,748,'组合组',red)]:
    line(x,46,u,46,c,1)
    label((x+u)/2,39,s)
# 四象限的点云与等密度轮廓
stats = [[.2,.1,96.3,3.4],[1,20.6,15.9,62.4],[.7,30.6,10.3,58.4],[.6,51.2,16.4,31.8],
         [2.1,.2,97.4,.3],[.9,54.8,12.6,31.7],[1.7,63.2,11.9,23.2],[1.3,82.7,5.6,10.4]]
for k,vals in enumerate(stats):
    j = k%4
    x,y = [425,512,593,673][j],64+80*(k//4)
    if k<4:
        label(x+37,56,['基准','编号一','编号二','编号三'][j],10)
    else:
        for dx,txt in zip([15,40,59],['0','10³','10⁴']):
            label(x+dx,226,txt,10)
    if not j:
        for dy,txt in [(6,'10⁴'),(22,'10³'),(56,'0')]:
            label(x-4,y+dy,txt,11,align='right')
            line(x-3,y+dy,x,y+dy)
    rect(x,y,74,74)
    line(x+22,y,x+22,y+74,w=.55)
    line(x,y+49,x+74,y+49,w=.55)
    modes = [(14,56,2.9,3,0,vals[2])]
    if j:
        a,b,w,h,ang = [(0,)*5,(41,49,7,3.8,-31),(43,46,9,4.2,-44),(45,41,10,5.5,-60),
                       (0,)*5,(52,39,8,3.9,-53),(49,36,8.6,5.2,-49),(51,31,10,6,-54)][k]
        modes += [(31,55,7,2.2,-8,vals[3]),(a,b,w,h,ang,vals[1])]
    for cx,cy,w,h,ang,n in modes:
        p = np.deg2rad(ang)
        a,b = rng.normal(size=(2,int(n*18)))
        xx = cx+a*w*np.cos(p)-b*h*np.sin(p)
        yy = cy+a*w*np.sin(p)+b*h*np.cos(p)
        ok = (xx>0)&(xx<74)&(yy>0)&(yy<74)
        ax.scatter(x+xx[ok],y+yy[ok],s=.23,c=ink,alpha=.28,lw=0)
        for q in [.75,1.15,1.5,1.9]:
            oval(x+cx,y+cy,2*q*w,2*q*h,'none','#888888',.24,ang)
    for i,n in enumerate(vals):
        label(x+(72 if i%2 else 1),y+(68 if i>=2 else 6),f'{n:.1f}',11,align='right' if i%2 else 'left')
for y,s in [(99,'状态一'),(180,'状态二')]:
    label(767,y,s,11)
arrow(394,184,394,62)
label(394,203,'指标乙',11,r=90)
label(449,240,'指标甲',11)
arrow(475,240,749,240)
def axis(x,y,u,v,m,step,title,offset,fs=11):
    line(x,y,x,v)
    line(x,v,u,v)
    for n in range(0,m+1,step):
        yy = v-(v-y)*n/m
        line(x-4,yy,x,yy)
        label(x-5,yy,str(n),fs,align='right')
    label(x-offset,(y+v)/2,title,fs,r=90)
axis(72,285,725,419,100,20,'样本占比（%）',36,11.5)
total = [[1,1,3,80,86,80],[1,2,3,84,89,89],[99,99,98,100,100,99],[99,90,61,100,99,99],[93,83,84,99,99,99],[94,65,50,99,99,100]]
low = [[0,0,1,17,27,48],[0,0,1,48,69,76],[0,0,0,60,88,92],[2,2,3,34,45,69],[0,0,0,76,95,96],[1,4,5,32,48,76]]
for g,x in enumerate([72,303,537]):
    label(x+90,265,groups[g],12)
    if g<2:
        line(x+209,283,x+209,419,ls=(0,(3,4)),w=1)
    rect(x+98,283,109,136,gray,'none',z=0) if g<2 else rect(x+93,283,94,136,gray,'none',z=0)
    for j in range(2):
        k = g*2+j
        start = x+13+j*99+(6 if g==1 and j else -4 if g==2 and j else 0)
        for i,(a,b) in enumerate(zip(total[k],low[k])):
            xx = start+i*14.5
            top = 419-a*1.34
            mid = 419-b*1.34
            rect(xx-5.8,top,11.6,mid-top,blue,ink,.55)
            rect(xx-5.8,mid,11.6,419-mid,red,ink,.55)
            for yy,e in [(top,[1,2,2,6,6,7][k]*min(1,a/35)*rng.uniform(.35,1.35)),(mid,min(b*.4,abs(a-b)*.22)*rng.uniform(.1,.65))]:
                if yy<418:
                    line(xx,yy,xx,yy-e,w=.45)
                    line(xx-3,yy-e,xx+3,yy-e,w=.45)
            label(xx,431,'-' if i<3 else '+')
        for z in (0,42):
            ax.add_patch(Polygon([(start+z-5,452),(start+z+34,441),(start+z+34,452)],fc='#b9bbbd',ec='#999999',lw=.35))
        label(start+36,461,['状态一','状态二'][j],11)
label(63,432,'项',11)
label(97,493,'编号')
for i in range(3):
    label(123+i*17,493,str(i+1))
ax.add_patch(Polygon([(118,484),(161,473),(161,484)],fc='#bbb'))
for x,c,s in [(175,red,'指标甲+  指标乙+'),(296,blue,'指标甲-  指标乙+'),(417,sage,'指标甲+  指标乙-')]:
    rect(x,478,14,7,c)
    label(x+20,481,s,11,align='left')
# 成组柱形与重复观测点
def bars(x,y,u,v,m,step,title,values,err,names,off):
    pitch=(u-x)/len(names)
    axis(x,y,u,v,m,step,title,off,10.5)
    label(x-7,v+10,'项',10)
    for j,name in enumerate(names):
        a=x+j*pitch
        label(a+pitch*.47,y-12,name,11)
        rect(a+pitch*.46,y,pitch*.43,v-y,gray,'none',z=0)
        if j:
            line(a-2,y,a-2,v,ls=(0,(2,3)),w=1)
        for i in range(4):
            b=j*4+i
            xx=a+pitch*(.128+.211*i)
            c=ink if i%2==0 else red
            top=v-values[b]*(v-y)/m
            e=err[b]*(v-y)/m
            rect(xx-4.7,top,9.4,v-top,'white',c,.55)
            line(xx,top,xx,top-e,w=.55)
            line(xx-2.7,top-e,xx+2.7,top-e,w=.55)
            ax.scatter(xx+np.array([-2,2,0]),top+np.array([.25,.55,-1.12])*e,s=9,c=c,edgecolors='white',lw=.35,zorder=6)
            label(xx,v+10,'+' if i%2 else '-',10)
        for i in range(2):
            label(a+pitch*(.14+.47*i),v+29,['状态一','状态二'][i],8.5 if pitch<62 else 9.3,r=27)
bars(49,557,268,654,20,5,'指标一占比（%）',[.2,1.2,.8,8,.3,.5,.8,12,.7,4.7,.6,9.5],[.25,1.1,.7,2.6,.7,.3,.25,6.7,.3,3.3,.2,6],groups,23)
bars(313,557,520,654,60,20,'指标二占比（%）',[1,3,.4,43,.5,1,.5,21,.1,15,.3,9],[.2,.8,.4,7,.2,.3,.3,5,.3,1,.2,4],groups,25)
bars(571,557,788,654,80,20,'指标三占比（%）',[.4,23,4,17,.1,33,3,59,.3,39,2,48],[.5,2,1,3,.2,2,1,6,.3,6,1,4],groups,25)
label(29,722,'信号强度分布',12,teal,align='left')
label(468,722,'协同指标分布',12,teal,align='left')
def hist(x,y,w,names,centers,title):
    h=25
    label(x-9,y+50,'峰值',11,r=90)
    for j,name in enumerate(names):
        a=x+j*w
        label(a+w/2,y-13,name,11)
        for i in range(4):
            b=y+(i+1)*h
            rect(a,b-h,w,h)
            t=np.linspace(0,1,135)
            mu=centers[j][i]
            sigma=[.067,.063,.056,.047][i] if x<100 else .078
            f=np.exp(-.5*((t-mu)/sigma)**2)
            f+=.16*np.exp(-.5*((t-mu+.075)/(.11 if x<100 else .14))**2)
            f=np.maximum(0,f*(1+rng.normal(0,.08 if i<2 else .15,len(t)))+rng.normal(0,.008 if i<2 else .034,len(t)))
            c=red if i%2 else ink
            ax.fill_between(a+t*w,b,b-18*f,color=c,alpha=.24,lw=0)
            ax.plot(a+t*w,b-18*f,c=c,lw=.57)
            if x>100:
                line(a+21,b-13,a+w-1,b-13,w=.5)
                label(a+37,b-18,(['0','41.5','0.8','42.2'],['0.6','36.9','0.7','49.3'])[j][i],10)
        for dx,s in zip([.25,.55,.9],['0','10³','10⁵']):
            label(a+w*dx,y+109,s,9.5)
    end=x+w*len(names)
    for j,s in enumerate(['状态一','状态二']):
        label(end+8,y+25+j*50,s,10,r=90)
    label(x+1,880,title,11,align='left')
    arrow(x+48,880,end+2,880)
    for i,c in enumerate([ink,red]):
        left=x+25+i*54 if x<100 else x+4+i*54
        line(left,897,left+11,897,c,1.4)
        label(left+15,897,['基准组','组合组'][i],10,align='left')
hist(20,758,54,groups,[[.47,.53,.59,.67],[.61,.74,.54,.8],[.57,.7,.53,.82]],'指标甲')
hist(465,757,55,groups[1:],[[.30,.37,.31,.37],[.29,.37,.29,.4]],'指标乙')
bars(261,757,437,856,4,1,'指标甲均值\n（万）',[.27,.36,1.13,1.75,.39,1.47,.2,2.68,.25,.97,.14,3.5],[.04,.03,.08,.06,.03,.06,.04,.31,.05,.04,.04,.29],groups,48)
bars(648,757,789,855,60,20,'指标乙占比（%）\n（联合状态）',[.1,40,1,39,.4,36,2,48],[.3,1,.4,3,.3,1,1,1],groups[1:],36)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

