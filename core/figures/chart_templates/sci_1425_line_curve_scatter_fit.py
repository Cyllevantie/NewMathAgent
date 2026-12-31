# -*- coding: utf-8 -*-
"""出行调查与社会混合度。空间轮廓、点云和拟合线均据示意图估读，非调查原始数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon, PathPatch
from matplotlib.path import Path as MPath
from matplotlib.collections import LineCollection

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

def colors():
    base = ['#fbaf2e','#009478','#00b8ca','#0079ba','#fa5946',
            '#304186','#3f74a6','#f3be2e','#b11b29',
            '#ddcf68','#8080b7','#34b471','#83bf48','#87629f','#84c17f','#cad777','#e4a04a','#ed3a40',
            '#22b3ce','#ed3493','#da6e55','#d95d79','#20aa9a','#6256a6','#395db2','#ac76aa','#3771bd','#2fb470']
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        base = [pal[i%len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        base[5:9] = list(plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1,.9,4)))
    return base[:5],base[5:9],base[9:]

reg, income, poi = colors()
rng = np.random.default_rng(8970)
ink='#231f20'
fig=plt.figure(figsize=(1829/120,804/120),dpi=120)
ax=fig.add_axes([0,0,1,1],xlim=(0,1829),ylim=(804,0))
ax.axis('off')
def label(x,y,t,s=22,ha='left',**kwargs):
    ax.text(x,y,t,fontsize=s*.6,ha=ha,va='center',color=ink,zorder=20,**kwargs)
def line(p,w=3,c=ink,**kw):
    ax.plot(*np.array(p).T,color=c,lw=w*.6,zorder=8,**kw)
def box(x,y,w,h,fc,ec='none',lw=0,r=0,z=9,alpha=1):
    params=dict(facecolor=fc,edgecolor=ec,lw=lw*.6,zorder=z,alpha=alpha)
    if r:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',**params))
    else:
        ax.add_patch(Rectangle((x,y),w,h,**params))
def dot(x,y,r,c,ec='none',lw=0,z=10):
    ax.add_patch(Circle((x,y),r,fc=c,ec=ec,lw=lw*.6,zorder=z))
def poly(p,c,ec='none',w=0,z=9):
    ax.add_patch(Polygon(p,fc=c,ec=ec,lw=w*.6,joinstyle='round',zorder=z))
def arc(a,b,c,d,w):
    # 两条贝塞尔边界形成中段较粗、两端收尖的行程线
    a,b,c,d=map(np.asarray,(a,b,c,d))
    delta=(d-a)[::-1]*[1,-1]*w/np.linalg.norm(d-a)
    ax.add_patch(PathPatch(MPath([a,b+delta,c+delta,d,c-delta,b-delta,a],[1]+[4]*6),fc=ink,zorder=8,lw=0))
    v=d-c
    v=v/np.linalg.norm(v)
    normal=v[::-1]*[1,-1]
    poly([d+v*4,d-v*12+normal*6,d-v*8,d-v*12-normal*6],ink)

label(4,39,'a',38,weight='black',family='DejaVu Sans')
label(60,44,'通过出行调查衡量社会混合程度',27)
label(1030,18,'b',38,weight='black',family='DejaVu Sans')
label(1091,22,'社会混合指数',27)
# 局部海岸线，沿道路与分区中心布置兴趣点
box(0,70,992,679,'#eaeaea',z=0)
coast=[(0,70),(160,70),(150,120),(204,206),(255,185),(268,137),(303,132),(311,172),(342,161),(366,118),(342,91),(343,70),(992,70),(992,599),(970,620),(939,610),(952,658),(918,666),(932,700),(906,744),(856,748),(834,692),(817,749),(610,749),(556,707),(521,634),(453,631),(390,619),(304,567),(262,548),(181,593),(115,639),(80,720),(159,706),(218,689),(269,714),(321,749),(0,749),(0,641),(70,607),(44,571),(15,565),(83,523),(153,537),(183,554),(241,515),(314,492),(393,476),(417,451),(390,431),(318,449),(239,407),(193,418),(160,450),(97,434),(68,398),(88,334),(63,285),(27,304),(0,255)]
def irregular(p):
    out=[]
    for a,b in zip(p,p[1:]+p[:1]):
        a,b=map(np.array,(a,b))
        t=np.linspace(0,1,int(np.linalg.norm(b-a)/3)+2)[:-1,None]
        xy=a+t*(b-a)+rng.normal(size=(len(t),2))*2.6
        xy[:,0]=xy[:,0].clip(0,992)
        xy[:,1]=xy[:,1].clip(70,749)
        out.extend(xy)
    return out
land=MPath(irregular(coast))
poly(land.vertices,'#f7f8f6',z=1)
for x,y,r in [(365,561,15),(378,554,11),(510,686,15),(163,690,13),(219,676,17),(547,720,13),(103,570,34),(897,681,26)]:
    dot(x,y,r,'#fafaf9',z=1)
roads=[]
for i in range(175):
    center=rng.uniform([0,70],[992,749])
    theta=rng.uniform(-.8,.8)
    u=np.array([np.cos(theta),np.sin(theta)])
    v=u[::-1]*[1,-1]
    for vec,ort in [(u,v),(v,u)]:
        for shift in np.arange(-32,33,5):
            a=center+ort*shift
            if land.contains_point(a) and 105<a[1]<714 and 35<a[0]<955:
                roads.append([a-vec*30,a+vec*30])
ax.add_collection(LineCollection(roads,colors='white',linewidths=.42,alpha=.85,zorder=2))
routes=[[(10,550),(192,494),(301,411),(503,460),(604,487),(729,498),(824,570),(920,639)],
        [(124,72),(171,175),(221,282),(203,352),(262,422),(421,425),(520,408),(565,418),(630,501),(705,471),(789,498),(989,459)],
        [(171,725),(305,577),(361,559),(497,456),(566,410),(690,364),(746,319),(704,211),(836,99)],
        [(473,70),(553,95),(609,146),(651,209),(729,303),(748,393),(726,481),(674,558),(675,641),(620,726)],
        [(110,624),(242,411),(267,228),(352,237),(529,198),(643,222),(804,278),(987,289)],
        [(383,80),(280,176),(235,311),(420,300),(576,338),(714,289),(812,440),(964,533)],
        [(550,743),(603,640),(670,635),(733,605),(784,678),(828,718)]]
pts=[]
for path in routes:
    ax.plot(*np.array(path).T,lw=1.05,color='white',zorder=2)
    for a,b in zip(path,path[1:]):
        a,b=map(np.asarray,(a,b))
        count=int(np.linalg.norm(b-a)*rng.uniform(.12,1.3))
        pts.extend(a+rng.random((count,1))*(b-a)+rng.normal(0,5,(count,2)))
for x,y,n,sx,sy in [(205,350,530,9,22),(222,382,270,10,14),(277,205,570,7,14),(334,240,360,11,5),(561,101,340,9,19),(592,128,520,13,11),(650,219,2000,22,14),(661,238,660,13,15),(796,301,270,15,7),(728,291,160,6,13),(504,461,650,8,10),(546,417,1080,21,12),(563,442,390,8,18),(610,498,580,18,5),(693,495,1220,26,10),(700,389,650,21,13),(667,428,230,9,9),(736,370,420,9,12),(656,551,1540,13,17),(755,521,720,13,9),(677,635,1320,24,10),(621,726,320,18,9),(829,683,190,7,19),(365,559,155,5,5),(404,469,90,4,6)]:
    pts.extend(rng.normal([x,y],[sx,sy],size=(n,2)))
loose=rng.uniform([0,70],[992,748],(2800,2))
points=np.vstack([pts,loose[land.contains_points(loose)]])
points=points[(points[:,1]>71)&(points[:,1]<748)&(points[:,0]>1)&(points[:,0]<991)]
ax.scatter(*points.T,s=2.9,c=[poi[i] for i in rng.choice(18,len(points),p=np.array([3,4,3,4,7,4,3,2,4,2,5,4,4,2,5,4,12,3])/75)],alpha=.54,edgecolors='white',linewidths=.18,zorder=3)
# 图例
box(824,80,160,480,'white',alpha=.66,z=4)
label(862,105,'兴趣点类型',18)
for i,t in enumerate('艺术与博物馆 咖啡馆 社区 教育 娱乐 金融 餐饮 政府机构 食品杂货 健康服务 图书馆 办公场所 户外活动 生活服务 购物 体育 旅游 交通运输 宗教场所'.split()):
    y=130+23.15*i
    dot(845,y,3.7,poi[i])
    label(862,y,t,18)
label(47,170,'收入')
for i,c in enumerate(income):
    dot(57,203+30*i,11,c,'white',2)
label(72,204,'高')
label(72,294,'低')
line([(97,224),(97,272)],2.5)
poly([(97,279),(92,265),(97,268),(103,265)],ink)
# 活动空间及交通方式
boundary=[(56,537),(610,171),(620,167),(662,168),(686,175),(694,190),(743,350),(793,523),(792,539),(777,555),(678,626),(662,628),(73,592),(54,587),(46,575),(45,558),(49,544),(56,537)]
line(boundary,3.2,ls=(0,(1.8,1)))
label(302,638,'活动空间')
def transit(x,y):
    box(x-14,y-17,28,35,ink,r=6)
    box(x-10,y-10,20,10,'white',r=2,z=10)
    box(x-5,y-15,10,3,'white',r=1,z=10)
    for sign in (-1,1):
        dot(x+8*sign,y+12,2.6,'white')
        poly([(x+9*sign,y+16),(x+17*sign,y+29),(x+12*sign,y+29),(x+5*sign,y+19)],ink)
    box(x-10,y+17,20,4,ink)
transit(285,251)
transit(799,311)
poly([(368,438),(368,423),(372,420),(376,408),(384,406),(398,407),(402,409),(405,419),(409,424),(409,438)],ink)
poly([(376,419),(379,412),(398,412),(401,419)],'white',z=10)
for x in (372,405):
    dot(x,439,3.5,ink)
    dot(x,427,2,'white')
for p in [[(73,551),(95,563),(80,568),(75,562)],[(617,186),(632,183),(657,186),(661,208),(658,219),(642,221),(623,219)],[(643,194),(661,171),(678,174),(690,182),(688,199),(675,211),(662,216),(650,207)],[(660,532),(678,535),(681,570),(666,581),(650,573),(644,548),(658,530)],[(649,570),(659,564),(676,584),(678,592),(673,603),(652,600),(647,578)],[(737,525),(741,515),(752,506),(771,513),(774,530),(768,545),(755,542)]]:

    poly(p,'none',ink,4)
for cx,cy,rx,ry,theta in [(655,205,25,16,-.13),(662,216,23,11,-.47)]:
    t=np.linspace(0,2*np.pi,80)
    line(list(zip(cx+rx*np.cos(t)*np.cos(theta)-ry*np.sin(t)*np.sin(theta),cy+rx*np.cos(t)*np.sin(theta)+ry*np.sin(t)*np.cos(theta))),3.6)
arc((770,460),(792,341),(758,232),(681,217),3.2)
arc((620,220),(385,201),(157,347),(97,549),3.1)
arc((101,570),(289,417),(494,414),(643,581),3.1)
arc((666,561),(681,506),(702,508),(738,527),2.9)
dot(768,462,8,income[2],ink,3.5)
poly([(757,500),(757,480),(762,473),(774,473),(780,480),(780,500),(774,500),(773,528),(764,528),(763,500)],income[2],ink,3.5)
dot(631,523,3,ink)
for p in [[(625,532),(631,528),(637,533)],[(631,529),(631,541)],[(625,553),(631,540),(637,553)]]:
    line(p,4)
def composition(x,y,shares,mix,caption,tx,ty,offset=0):
    label(tx,ty,caption,22,'center')
    for c,f in zip(income,shares):
        if f: box(x,y,105*f,29,c,'white',1.8)
        x+=105*f
    label(x-52.5+offset,y+(-14 if y==130 else 48),f'混合度 {mix}%',22,'center')
composition(596,130,[.11,.55,.10,.24],65,'工作',562,150,10)
composition(105,600,[0,0,.90,.10],10,'休闲',166,587)
composition(515,617,[.25]*4,100,'购物',569,600)
composition(748,573,[.10,.10,.61,.19],20,'住宅',818,558,10)
# 右侧以条件分布重建右上方密集、左下方稀疏的调查点云
panel=fig.add_axes([1152.5/1829,91/804,647.5/1829,643/804],xlim=(0,1),ylim=(0,1))
for spine in panel.spines.values():
    spine.set(color=ink,linewidth=.77)
ticks=np.arange(6)*.2
for axis in (panel.xaxis,panel.yaxis):
    axis.set_ticks(ticks,labels=[f'{i*20}%' for i in range(6)])
panel.tick_params(length=8.4,width=.8,pad=5,colors=ink,labelsize=13.3)
x=rng.beta(1.66,1.49,93000)
x[rng.choice(len(x),800,replace=False)]=rng.choice([1/3,2/3],800)
y=1-rng.gamma(3.5,(.339-.268*x)/3.5)
y[rng.choice(np.flatnonzero(x<.7),120,replace=False)]=1/3
panel.scatter(x,np.maximum(y,0),s=2.7,c='#656567',alpha=.46,edgecolors='white',linewidths=.1,rasterized=True)
for i,(low,high) in enumerate([(.616,.91),(.452,.932),(.804,.932),(.645,.933),(.264,.972)]):
    panel.plot([0,[.993,.998,.989,.99,.986][i]],[low,high],color=reg[i],lw=3.7,solid_capstyle='round')
panel.plot([0,1],[0,1],c='#302c2e',lw=2.65,ls=(0,(3,1.65)),clip_on=False)
for i,(name,val) in enumerate(zip(['波士顿','芝加哥','香港','伦敦','圣保罗'],[63,29,14,22,41])):
    y=.266-i*.0538
    panel.plot([.562,.61],[y,y],lw=2.95,color=reg[i],solid_capstyle='butt')
    panel.text(.632,y,name+rf'（$R^2 = 0.{val}$）',va='center',fontsize=13.3,color=ink)
label(1474,790,'混合度：普查家庭收入中位数',26,'center')
label(1042,408,'混合度：出行调查家庭收入',26,'center',rotation=90)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='white')
plt.close(fig)

