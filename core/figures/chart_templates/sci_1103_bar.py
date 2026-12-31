# -*- coding: utf-8 -*-
"""模拟数据分布与分组比较。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Polygon
import numpy as np
from scipy.ndimage import gaussian_filter

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
palette=["#dfb72a","#679edb","#303990","#999999","#6c6e70"]
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    p=list(get_palette("auto"))
    palette=[p[i%len(p)] for i in range(5)]
gold,blue,indigo,grey,slate=palette
cmap=plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "jet")
rng=np.random.default_rng(8633)
W,H=2167,1791
s=.4
fig=plt.figure(figsize=(W*s/72,H*s/72))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")

def label(x,y,t,size=24,rot=0,ha="center",color="black",bold=False):
    ax.text(x,y,t,fontsize=size*s,rotation=rot,ha=ha,va="center",color=color,
            weight="bold" if bold else "normal",zorder=9)
def line(x,y,X,Y,w=1.4,c='black',ls='-'):
    ax.plot([x,X],[y,Y],lw=w*s,c=c,ls=ls,zorder=5,solid_capstyle="butt")
def box(x,y,w,h,c='none',edge='black',lw=1.4,r=0,z=6):
    style=dict(facecolor=c,edgecolor=edge,lw=lw*s,zorder=z)
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',**style)
                 if r else Rectangle((x,y),w,h,**style))
def dot(x,y,r,c,edge="none",lw=0):
    ax.add_patch(Circle((x,y),r,fc=c,ec=edge,lw=lw*s,zorder=7))
def arrow(x,y,X,Y):
    ax.arrow(x,y,X-x,Y-y,width=2.3,head_width=12,head_length=15,overhang=.27,
             length_includes_head=True,color='black',lw=0,zorder=7)
def hexicon(x,y,r):
    a=np.arange(6)*np.pi/3
    ax.add_patch(Polygon(np.c_[x+r*np.sin(a),y+r*np.cos(a)],fc='none',ec=blue,lw=1.8))
    box(x-r*.39,y-4,r*.78,8,indigo,'none')
for k,x,y in zip('abcdefghij',[3,1100,1100,1574,3,806,1510,2,704,1510],
                 [14,14,424,14,793,793,793,1314,1314,1314]):
    label(x,y,k,32,ha='left',bold=True)

# 通用图标与数据模块索引
for a in np.arange(8)*np.pi/4+.32:
    line(103+66*np.cos(a),134+66*np.sin(a),103+89*np.cos(a),134+89*np.sin(a),5,gold)
    dot(103+89*np.cos(a),134+89*np.sin(a),5,gold)
dot(103,134,68,'white',gold,8)
dot(103,134,50,'none','#bec0c1',17)
dot(103,134,34,'none','#a7aaac',5)
for a in np.arange(48)*np.pi/24:
    ax.plot(103+np.array([40,61])*np.cos(a),134+np.array([40,61])*np.sin(a),lw=.9,c="white",zorder=8)
box(39,119,45,31,lw=3,z=8)
line(132,53,179,53,2)
label(186,53,'索引 07',ha='left')
label(106,252,'数据源甲')
label(108,307,'+')
hexicon(108,435,75)
box(33,404,151,58,lw=3)
for x in [48,151]:
    box(x,414,11,42,'white','black',2,5)
label(108,545,'数据源乙')
for x,y,X,Y in [(84,119,307,74),(84,150,307,206),(184,404,307,370),(184,462,307,494)]:
    line(x,y,X,Y,2,'#242122',(0,(2,1.8)))
box(307,74,727,132,lw=3)
for x,w in [(338,71),(409,156),(565,57),(622,66),(688,112)]:
    box(x,114,w,43,'#d0d2d3' if x<688 else '#bcbfc1','none',r=21)
for i in range(10):
    box(694+i*10,143-i*i*.5,6,15+i*1.3,'#252525','none',r=2)
label(535,178,'分组数据块')
label(824,140,'记录集 083\n与索引清单',ha='left')
for pts in [[(360,428),(635,317),(750,317),(505,430)],[(748,317),(831,317),(864,430),(789,430)]]:
    ax.add_patch(Polygon(pts,color='#ededed'))
box(307,370,727,124,lw=3)
line(356,318,1058,322,3.3)
line(307,595,1058,596,3.3)
line(395,318,590,319,3,'white',(0,(1,2)))
for x,t in [(420,'区段甲'),(555,'区段乙'),(922,'目录')]:
    label(x,279 if x>800 else 299,t)
label(925,546,'目录')
for y in [297,564]:
    for x,w,n in [(705,46,1),(850,28,2),(900,54,3),(978,89,4)]:
        if n==1 and y>300: continue
        box(x,y,w,57,slate,'none',r=8)
        label(x+w/2,y+27,str(n),color='white')
line(342,428,929,431,3)
for x in [342,929]:
    line(x,407,x,449,4)
for x in [430,804]:
    box(x,565,26,57,slate,'none',r=8)
for y in [401,565]:
    for x,w,t,c in [(457,50,'01','black'),(508,87,'字段甲',indigo),(596,50,'02','black'),
                    (647,105,'字段乙',indigo),(753,50,'03','black')]:
        box(x,y,w,58,c,'none',r=8)
        label(x+w/2,y+28,t,22,color='white')
label(412,454,'起点')
label(848,454,'终点')
box(624,478,14,31,'white','none')
arrow(631,477,631,554)

def bars(x,y,w,h,top,ticks,centers,groups,names,title,sign=None,bw=51):
    line(x,y,x,y+h)
    line(x,y+h,x+w,y+h)
    for value in np.linspace(0,top,ticks+1):
        yy=y+h*(1-value/top)
        line(x-10,yy,x,yy)
        label(x-22,yy,f'{value:g}',23,ha='right')
    label(x-(105 if top<1 else 80),y+h/2,title,22,90)
    for i,(cx,group,name) in enumerate(zip(centers,groups,names)):
        line(cx,y+h,cx,y+h+10)
        label(cx-8,y+h+19+len(name)*8,name,22,45)
        c=grey if not i else gold
        values=np.array(group)
        m=values.mean()
        err=values.std(ddof=1)/np.sqrt(len(values))*h/top
        yt=y+h*(1-m/top)
        fill=np.array(matplotlib.colors.to_rgb(c))*.49+.51
        if m>0:
            box(cx-bw/2,yt,bw,y+h-yt,fill,c,2,z=4)
            line(cx,yt-err,cx,yt+err,2,c)
            for dy in [-err,err]: line(cx-14,yt+dy,cx+14,yt+dy,2,c)
        offsets=np.linspace(-20,20,len(values))
        offsets=np.roll(offsets,len(values)//2) if len(values)==3 else offsets*.25
        for dx,v in zip(offsets,values):
            dot(cx+dx,y+h*(1-v/top),7 if len(values)==3 else 4.5,c)
    if sign:
        a,b=centers
        yy=y+sign[1]
        line(a,yy,b,yy,2.3)
        label((a+b)/2,yy-20,sign[0],23)

pair=['参照组','甲乙组合组']
bars(1199,28,352,253,80,4,[1253,1334,1415,1496],
     [[2,3,2],[53,56,43],[61,64,50],[62,66,52]],['参照组','组 31','组 42','组 53'],'指标一占比（%）')
line(1295,378,1525,378,2)
label(1410,401,'分组编号')
bars(1208,446,272,209,60,3,[1261,1342,1422],[[0]*3,[0]*3,[35,33,42]],
     ['参照组','乙组','甲乙组合组'],'指标二占比（%）')
bars(892,857,200,300,5,5,[950,1035],[[0,.01,0,.22,0],[2.31,3.03,3.66,4.07,4.74]],
     pair,'甲类记录占比（%）',('$P$ < 0.0001',-11))
bars(1261,857,200,300,20,4,[1318,1405],[[2.4,3.6,7.9,14.2,14.7],[0,0,.12,0,0]],
     pair,'乙类记录在样本中\n的占比（%）',('$P$ = 0.0104',44))
bars(1645,1379,179,301,.04,4,[1691,1778],[[.013,.017,.026,.028],[.013,.016,.017,.023]],
     pair,'甲类记录占比（%）',('无显著差异',55),54)
bars(1988,1379,179,301,25,5,[2034,2121],[[12,12.3,15,16.3],[6.8,10.8,17.5,22]],
     pair,'乙类记录在样本中\n的占比（%）',('无显著差异',2),54)

# 两组独立的数据处理流程
def flow(dx,dy,alt):
    def txt(x,y,t,**kw): label(dx+x,dy+y,t,**kw)
    txt(42 if not alt else -27,795,'基础数据集' if not alt else '扩展数据集',bold=True,ha='left')
    txt(209,850,'输入模块 041')
    txt(526,866,'分类模块 075\n输出表 026')
    dot(dx+304,dy+899,24,'none',gold,4.5)
    txt(352,899,'+')
    hexicon(dx+401,dy+899,27)
    u=np.linspace(0,1,100)
    for side in [-1,1]:
        ax.plot(dx+350+side*91*u,dy+937-23*u**22+62*(1-u)**18,c='black',lw=.9)
    for x in [166,350]:
        arrow(dx+x,dy+(997 if x==166 else 970),dx+x,dy+1045)
        txt(x+39,1023,'录入' if x==166 else '合并',size=20)
    txt(167,955,'样本记录\n集合')
    for j in range(3):
        x,y=dx+9,dy+966+30*j
        box(x,y,105,27,['#dadcde','#c6c8ca','#b5b9bc'][j],'#a4a7aa',1,6)
        dot(x+14,y+13,4,'white')
        line(x+34,y+13,x+91,y+13,3,'white')
    txt(58,1091,'数据仓')
    if alt: txt(49,1124,'扩展分区')
    arrow(dx+156,dy+1058,dx+519,dy+1058)
    for x,t in zip([177,350,480],['初始','归类','汇总']): txt(x,1090,t)
    txt(533,1070,'结果统计与\n分布对比',ha='left')
flow(0,0,False)
flow(765,528,True)

# 基于二维模拟样本的局部点密度着色
def panel(x,y,w,title,vals,mode):
    label(x+w/2,y-23,title,23)
    box(x,y,w,w)
    marks=np.r_[np.linspace(.06,.18,8),np.linspace(.19,.24,8),.29,.32,.36,.4,.47,.54,.59,.66,.71,.75,.79,.84,.87,.90,.93,.97]
    for i,t in enumerate(marks):
        d=8 if i%5==0 else 3.5
        line(x+w*t,y+w,x+w*t,y+w+d,1.1)
        line(x-d,y+w*(1-t),x,y+w*(1-t),1.1)
    points=[]
    def cloud(n,a,b,sx,sy,k=0):
        u,v=rng.normal(size=(2,n))
        points.append([a+sx*u,b+sy*(v+k*u)])
    if mode in [0,1]:
        cloud(12500,.226,.335-.018*mode,.016+.004*mode,.046,-.14)
        cloud(3000,.226,.42,.014,.094)
        cloud(25,.278,.36,.075,.042)
    elif mode in [2,3]:
        cloud(7400,.226,.69,.017,.039)
        cloud(5100,.226,.34,.017,.043)
        points.append([rng.normal(.226,.017,12300),rng.uniform(.338,.702,12300)])
        if mode==3:
            cloud(6100,.705,.693,.043,.025)
            cloud(3900,.706,.588,.042,.081)
            points.append([rng.uniform(.24,.76,9800),.73-rng.exponential(.155,9800)])
    elif mode in [4,5]:
        a=.27+.025*(mode-4)
        cloud(23000,a,.359,.017+.014*(mode-4),.052,-.23)
        cloud(11000,a+.044,.31,.033,.047,-.22)
        cloud(3900,a,.44,.022,.088)
        cloud(240,a,.697,.019,.07)
        cloud(50,.447,.379,.06,.045)
        if mode==5:
            cloud(3500,.685,.717,.061,.054)
            cloud(680,.658,.352,.074,.046)
    else:
        cloud(6900,.274,.78,.022,.006,.42)
        cloud(2700,.345,.79,.036,.009,.35)
        if mode==6:
            cloud(6300,.276,.598,.024,.092)
            cloud(20,.53,.776,.053,.039)
        else:
            cloud(2300,.65,.764,.065,.012,.15)
            cloud(700,.749,.735,.05,.026,-.72)
    a,b=np.hstack(points)
    valid=(a>.01)&(a<.99)&(b>(.10 if mode in [4,5] else .23))&(b<.86)
    a,b=a[valid],b[valid]
    hist=np.histogram2d(a,b,bins=212,range=[[0,1],[0,1]])[0]
    density=gaussian_filter(hist,1.15)[(a*212).astype(int),(b*212).astype(int)]
    order=np.argsort(density)
    ax.scatter(x+w*a[order],y+w*b[order],s=.155,marker='s',linewidths=0,
               c=.11+.83*(density[order]/density.max())**.83,cmap=cmap,vmin=0,vmax=1,zorder=3)
    if mode<6:
        line(x+w*(.29 if mode<4 else .47),y,x+w*(.29 if mode<4 else .47),y+w)
        line(x,y+w*(.48 if mode<4 else .57),x+w,y+w*(.48 if mode<4 else .57))
        for i,t in enumerate(vals):
            label(x+8 if i%2==0 else x+w-7,y+20 if i<2 else y+w-19,t,23,ha='left' if i%2==0 else 'right')
    else:
        box(x+26,y+73,114,144)
        box(x+141,y+185,145,100)
        label(x+22,y+36,'甲区\n'+vals[0],23,ha='left')
        label(x+176,y+150,'乙区\n'+vals[1],23,ha='left')
for j,(name,v) in enumerate(zip(['参照组','乙组','甲组','甲乙组合组'],
     [('97.5','0.11','2.38','0.01'),('98.1','0.52','1.36','0.02'),
      ('32.4','0.06','67.4','0.14'),('18.6','4.31','37.9','39.19')])):
    panel(1623+283*(j%2),51+326*(j//2),260,name,v,j)
panel(1559,880,278,pair[0],['99.0','0.02','0.98','0'],4)
panel(1885,881,278,pair[1],['96.1','0.65','0.25','3.00'],5)
panel(47,1344,291,pair[0],['7.81','0.03'],6)
panel(366,1344,291,pair[1],['0','3.62'],7)
for x,y,a,b,t in [(1589,565,485,74,'通道一（编号 08）'),(1524,1090,1005,895,'通道一（编号 08）'),(17,1554,1453,1356,'通道二（编号 19）')]:
    label(x,y,t,21,90)
    arrow(x,a,x,b)
for x,y,a,b,t in [(1690,671,1780,2145,'通道三（编号 27）'),(1629,1191,1730,2132,'通道四（编号 31）'),(121,1668,221,624,'通道四（编号 31）')]:
    label(x,y,t,21)
    arrow(a,y,b,y)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.03,facecolor="#FFFFFF")
plt.close(fig)

