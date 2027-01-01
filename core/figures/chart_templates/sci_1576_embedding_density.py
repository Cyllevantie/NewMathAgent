# -*- coding: utf-8 -*-
"""参考图近似读数，仅用于复刻版式。"""
import os,sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
for root in (Path(__file__).resolve().parents[2]/'nma_runtime',Path(__file__).resolve().parents[3]):
    if (root/'core/figures/plot_utils.py').exists():
        sys.path.insert(0,str(root))
        break
from core.figures.plot_utils import get_palette
plt.rcParams.update({'font.sans-serif':['Microsoft YaHei','SimHei','DejaVu Sans'],'axes.unicode_minus':False,'svg.fonttype':'none','font.size':10,'axes.linewidth':.9})
rng=np.random.default_rng(45)
theme=bool(os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'))
C=['#5095c9', '#103766', '#c01c14', '#fc5137', '#ffd99a']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(750, 226)
fig=plt.figure(figsize=(W/100,H/100),facecolor='white')
def axes(x,y,w,h):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    a.spines[['top','right']].set_visible(False)
    return a
def txt(x,y,s,size=10,**kw):
    fig.text(x/W,1-y/H,s,fontsize=size,ha=kw.pop('ha','center'),va='center',**kw)
def panel(x,y,s,size=13):txt(x,y,s,size,weight='bold')
def line(x,y,u,v,lw=.8):
    fig.add_artist(plt.Line2D([x/W,u/W],[1-y/H,1-v/H],transform=fig.transFigure,lw=lw,color='k'))

a=axes(0,0,750,226)
a.axis('off')
a.set(xlim=(0,750),ylim=(226,0))
def cloud(x,y,w,h,angle,n,col,alpha=.55):
    u,v=rng.normal(size=(2,n))
    mask=u*u+v*v<5
    u,v=u[mask]*w,v[mask]*h
    t=np.deg2rad(angle)
    a.scatter(x+u*np.cos(t)-v*np.sin(t),y+u*np.sin(t)+v*np.cos(t),s=.61,c=col,alpha=alpha,lw=0,rasterized=False)
for x,y,w,h,t,n,k in [(90,78,18,12,13,9500,0),(80,92,13,9,30,2600,0),(85,121,9,20,30,1050,0),(110,147,18,9,20,2600,0),(126,148,12,8,-12,3700,0),(148,118,8,16,-23,1800,1),(158,104,5,6,35,950,1),(175,121,16,1,43,520,1),(198,148,6,5,10,1200,1),(188,159,6,6,1,900,0),(161,143,12,5,-35,1000,0),(112,100,18,3,-8,850,0),(204,109,2,12,4,170,0),(72,155,8,4,-20,600,0),(258,73,6,12,13,2300,2),(258,96,8,4,10,1900,2),(263,115,16,6,5,2800,3),(266,148,16,8,35,5000,3),(286,162,13,6,9,3000,2),(296,112,22,11,-25,3400,3),(324,115,19,8,9,3400,4),(371,119,10,7,0,3000,4),(347,114,18,5,19,1000,4),(300,147,10,9,-25,950,3)]:
    cloud(x,y,w,h,t,n,C[k])
line(215,40,215,185,.35)
for x,title in [(175,'群体甲'),(346,'群体乙')]:txt(x,41,title,7,weight='bold')
for x,y,l in [(55,48,'初始'),(160,83,'簇 7'),(192,79,'簇 3'),(195,124,'调节'),(76,171,'响应'),(115,179,'记忆'),(157,169,'簇 1'),(194,181,'簇 5'),(296,51,'驻留记忆'),(307,70,'中心记忆'),(347,88,'记忆前体'),(380,95,'初始'),(244,177,'效应记忆'),(330,172,'效应')]:
    txt(x,y,l,6)
for x in [43,395]:
    line(x,182,x+25,182);line(x,182,x,159)
    txt(x+14,188,'维度 1',5.5);txt(x-5,169,'维度 2',5.5,rotation=90)
cmap=plt.get_cmap(os.getenv('NMA_FIG_CMAP') or 'viridis')
for i,x in enumerate([429,493,557,621,685]):
    for j,y in enumerate([70,140]):
        txt(x,y-32,'条件 '+str(i+1),6)
        peaks=[(-13,-13,5,4),(6,13,6,4),(-18,9,3,5),(-5,2,5,5),(18,4,4,5)] if not j else [(-12,0,6,7),(-10,12,5,4),(0,-6,4,4),(18,-1,4,2),(7,0,7,2)]
        for k,(u,v,w,h) in enumerate(peaks):
            n=520
            r,s=rng.normal(size=(2,n))
            mask=r*r+s*s<5
            z=np.exp(-.62*(r*r+s*s))*([[.36,.23,.1,.11,.09],[.43,.24,.1,.1,.16],[.13,.17,.56,.11,.16],[.09,.55,.09,.13,.25],[.06,.92,.12,.12,.11]] if j==0 else [[.24,.2,.06,.32,.09],[.09,.09,.1,.16,.08],[.13,.18,.1,.09,.1],[.93,.09,.12,.15,.1],[.32,.16,.08,.04,.07]])[i][k]
            a.scatter(x+u+w*r[mask],y+v+h*s[mask],c=z[mask],cmap=cmap,vmin=0,vmax=1,s=.72,alpha=.72,lw=0)
txt(559,178,'样本密度',6);txt(531,188,'低',6);txt(586,188,'高',6)
for i in range(45):a.add_patch(Rectangle((537+i,186),1.1,4,color=cmap(i/44),lw=0))
fig.subplots_adjust(0,0,1,1)

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.01)
plt.close(fig)
