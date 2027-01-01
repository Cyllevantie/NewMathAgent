# -*- coding: utf-8 -*-
"""各组样本的质量、记录覆盖与分布。柱段及可用区间依据参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Rectangle, Polygon
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"]=False
plt.rcParams["svg.fonttype"]="none"
plt.rcParams["mathtext.fontset"]="stix"
palette = list(get_palette("auto")) if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS") else []
cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"]) if os.getenv("NMA_FIG_CMAP") else None

def colors(hexes):
    base=hexes.split()
    if palette:
        return [palette[i%len(palette)] for i in range(len(base))]
    if cmap:
        return list(cmap(np.linspace(.14,.91,len(base))))
    return ["#"+s for s in base]

W,H=2167,985
fig=plt.figure(figsize=(W/120,H/120),dpi=120)
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')
def label(x,y,s,size=20,align='center',color='black',bold=False):
    ax.text(x,y,s,ha=align,va='center',color=color,fontsize=size*.60,
            fontweight='bold' if bold else 'normal',linespacing=1.16)
def rect(x,y,w,h,c,e='black',lw=1.25):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=e,lw=lw*.60))
def oval(x,y,w,h,c,e='none',lw=1,angle=0):
    ax.add_patch(Ellipse((x,y),w,h,angle=angle,fc=c,ec=e,lw=lw*.60))
def poly(p,c,e='none',lw=1):
    ax.add_patch(Polygon(p,closed=True,fc=c,ec=e,lw=lw*.60))
def line(p,c='black',lw=1.25):
    ax.plot(*zip(*p),color=c,lw=lw*.60,solid_capstyle="butt",zorder=1.5)
def arrow(x,y,u,v,c='#212121',lw=2.2):
    a=np.array([u-x,v-y],float)
    a/=np.linalg.norm(a)
    end=np.array([u,v])
    n=a[::-1]*[1,-1]
    line([(x,y),end-9*a],c,lw)
    poly([end,end-16*a+6*n,end-13*a,end-16*a-6*n],c)

for x,y,ch in [(10,12,'a'),(928,12,'b'),(1457,12,'c'),(10,550,'d')]:
    label(x,y,ch,31,bold=True)

# a 采集、处理和分发
blue=colors('3265ba')[0]
g='#929295'
light='#bcbcbc'
for x,t in zip([146,393,475,610,780],['样本采集网络','原料','样本','模型','256 个模型入库']):
    label(x,25,t)
rng=np.random.default_rng(786)
coast=[(30,232),(42,224),(32,218),(41,211),(36,204),(46,195),(36,191),(50,188),(54,178),(48,168),(38,170),(32,162),(40,153),(27,144),(34,134),(23,128),(31,119),(25,108),(36,112),(33,99),(56,89),(51,102),(41,112),(69,110),(63,127),(52,137),(64,142),(74,160),(73,168),(85,179),(94,198),(88,206),(105,200),(107,215),(97,221),(105,229),(90,237),(74,236),(63,240),(58,235),(31,249),(47,235)]
for shape in [coast,[(10,123),(18,97),(26,94),(19,114)],[(20,155),(23,132),(29,140)],[(55,90),(61,77),(63,83)],[(72,55),(77,42),(81,44)]]:
    pts=[]
    for a,b in zip(shape,shape[1:]+shape[:1]):
        for t in np.arange(0,1,.1):
            pts.append(np.array(a)*(1-t)+np.array(b)*t+rng.normal(0,1.05,2))
    poly(pts,'#ededed','#555',.8)
for x,y,u,v in [(25,74,40,131),(137,140,107,194),(49,260,70,200)]:
    arrow(x,y,u,v,light,2)
for x,y in [(44,134),(70,194),(74,222),(89,211),(99,198)]:
    poly([(x-5,y),(x,y+11),(x+5,y)],blue)
    oval(x,y,10,10,blue)
    oval(x,y,6,6,'white')
for x,y,t in [(43,64,'站点01'),(145,95,'站点02\n（制备与\n协调中心）'),(148,208,'站点03'),(130,226,'站点04'),(114,251,'站点05'),(53,277,'站点06')]:
    label(x,y,t,15, color=blue)
# 通用样本来源示意
for sign in [-1,1]:
    poly([(254+sign*x,y) for x,y in [(0,91),(10,90),(10,100),(32,106),(40,119),(44,146),(56,174),(56,197),(39,170),(26,137),(20,167),(31,198),(31,223),(0,223)]],'#f5f4f5','#d4d4d4',1)
oval(255,74,39,46,'#c6c6c6',light)
oval(255,79,27,34,'#f4f4f4',light)
poly([(239,74),(241,59),(264,55),(266,61),(255,67)],'#c6c6c6')
for x in (249,261):
    oval(x,76,5,2,light)
line([(252,87),(258,87)],light)
for y,w,h,c in [(132,43,49,'#d2d2d2'),(156,37,21,'#aeacac'),(181,40,37,'#e1c1cb'),(196,26,9,'#ce9494')]:
    oval(255,y,w,h,c)
line([(255,95),(255,144)],'#829752',4)
for y in range(164,192,6):
    line([(243,y),(248,y+3),(265,y+1),(268,y+5),(245,y+6)],'#cdc6b9',3)
label(254,235,'5 类样本',16)
label(333,91,'907 组\n样本',16)
arrow(320,129,365,129,lw=4)
def tube(x,y,w,h):
    oval(x,y+h-w/3,w*.88,w,'#ddd','#bbb',.6)
    rect(x-w*.44,y,w*.88,h-w/3,'#eaeaea','#bbb',.65)
    rect(x-w*.37,y+h*.27,w*.37,h*.51,'white','none')
    rect(x-w*.5,y,w,h*.23,'#b3b3b3','#aaa',.7)
    for dx in np.linspace(-.39,.39,5):
        line([(x+dx*w,y),(x+dx*w,y+h*.23)],'#999',.6)
    oval(x,y,w,w*.21,'#ccc','#aaa',.7)
tube(393,91,15,74)
rect(392,114,6,49,g,'none')
label(417,127,'+',27,color=light,bold=True)
for x,r,c in [(467,30,'#b2b2b4'),(612,35,'#e6e6e6')]:
    oval(x,125,r*2,r*2,c,g,.7)
    for t in np.linspace(0,6.28,21):
        xx=x+r*.82*np.cos(t)
        yy=125+r*.74*np.sin(t)
        oval(xx,yy,17,19,c,light,.75)
    if x==612:
        oval(x,125,56,53,'#f5f5f5')
    else:
        for i in range(35):
            xx,yy=rng.uniform(-21,21,2)
            oval(x+xx,125+yy,9,6,'#c6c6c6','#aaa',.5,-35)
label(534,101,'模型制备',16)
label(702,101,'质量检查',16)
arrow(515,125,561,125,lw=4)
arrow(663,124,748,124,lw=4)
oval(702,157,38,38,light)
line([(692,155),(699,162),(712,150)],'white',5)
for i in range(3):
    for j in range(3):
        tube(766+i*16+j*32,82+i*16,22,80)
line([(392,172),(392,196),(615,196),(615,172)],'#222',2.2)
line([(467,171),(467,196)],'#222',2.2)
for x,y in [(253,250),(438,196),(814,214)]:
    arrow(x,y,x,278)
for x in (296,547):
    line([(x,268),(x,361)],light,3.5)
label(112,322,'样本信息与\n采集记录')
label(438,294,'特征序列分析')
label(638,321,'模型扰动\n实验')
rect(230,295,46,64,'white','#666',3.4)
rect(239,291,26,8,light,'none')
oval(252,289,8,8,light)
for k in range(12):
    rect(234,302+k*4,37-(k%3)*3,2 if k%4 else 3,'#aaa','none')
label(266,350,'+',12)
for x,w,y,amp in [(322,65,339,13),(405,123,350,5),(705,111,342,2)]:
    xx=np.linspace(x,x+w,160)
    a=np.cos((xx-x)/w*np.pi*(1.8 if x==322 else 10))*amp
    for i in range(5,len(xx),21):
        line([(xx[i],y-a[i]),(xx[i],y+a[i])],g,1)
    for s in (1,-1):
        line(list(zip(xx,y+s*a)),g if s==1 else '#777',2.7 if x<700 else .8)
arrow(434,320,468,320,g,4)
line([(434,344),(434,318)],g,4)
for x,y,w in [(760,344,49),(774,318,31)]:
    oval(x,y,w,30,'#eaeaea')
    for k in range(-1,2):
        line([(x-w/2,y+k*7),(x+w/2,y+k*7)],g,.8)
oval(846,329,47,17,'#ddd',light,.7,-15)
poly([(822,329),(845,322),(848,337),(826,341)],'#aaa')
line([(13,391),(872,391)],light,3.6)
poly([(424,391),(424,401),(401,401),(442,422),(484,401),(461,401),(461,391)],light)
label(105,454,'资源分发')
poly([(171,488),(171,434),(205,419),(239,434),(239,488),(229,488),(229,449),(181,449),(181,488)],'#89898b')
rect(189,435,32,8,'white','none')
for j in range(2):
    rect(183,451+6*j,44,4,g,'none')
for x,y in [(183,465),(183,477),(195,477)]:
    rect(x,y,10,10,light,'none')
rect(280,438,57,21,'#aaa','none')
for x in range(283,337,5):
    line([(x,440),(x,457)],'white',.9)
poly([(249,466),(249,453),(260,450),(268,440),(279,440),(279,460),(337,460),(337,466)],'#aaa')
for x in [259,286,299,314,326]:
    oval(x,467,11,11,g,'white')
    oval(x,467,4,4,'white')
line([(353,415),(353,494)],light,3.5)
label(413,454,'开放数据\n资源')
rect(481,419,50,74,'#c5c5c7','none')
poly([(481,419),(531,419),(531,446),(506,475),(481,446)],'#68686a')
oval(506,439,26,26,'white')
oval(506,439,11,11,light)
line([(490,483),(522,483)],'white',3)
label(541,455,'样本\n模型\n档案',20,'left')
for i,h in enumerate([11,20,17,27,32,17,23,19]):
    rect(679+i*5.7,455-h,3,h-10,g,'none')
line([(679,460),(725,460),(725,481),(701,481),(701,431)],g,3)
for x,y in [(679,460),(702,460),(725,460),(702,481)]:
    oval(x,y,13,13,'white',g,4)
label(745,461,'关联数据\n挖掘工具',19,'left')

# b 各组质检计数
groups=['组%02d'%i for i in range(1,6)]
quality=[[132,5,220],[76,10,220],[20,2,91],[22,3,83],[6,1,16]]
qc=colors('64a8dc cececf eb634c')
def scale(x,y,width):
    line([(x,y),(x+width,y)])
    for i in range(5):
        p=x+width*i/4
        line([(p,y),(p,y+12)])
        label(p,y+29,str(i*25))
def key(x,y,c,s):
    rect(x,y-10.5,21,21,c)
    label(x+30,y,s,19,'left')
line([(1062,41),(1062,344)])
scale(1062,331,356)
for i,row in enumerate(quality):
    y=83+i*54.5
    label(1039,y,groups[i],20,'right')
    line([(1049,y),(1062,y)])
    x=1062
    for count,col in zip(row,qc):
        w=356*count/sum(row)
        rect(x,y-20,w,40,col,'black',.9)
        label(x+w/2,y,str(count))
        x+=w
label(1242,395,'样本占比（%）')
label(1073,449,'质检状态')
key(1132,434,qc[0],'质检通过')
key(1297,434,qc[2],'质检未通过')
key(1132,468,qc[1],'循环测试未通过')

# c 各组按顺序排列，每对端点表示一段可用样本（左闭右开）。
ranges=[
[0,25,27,107,110,180,181,205,206,256],
[0,68,132,180,228,242,249,251,255,256],
[0,3,4,6,7,11,12,18,19,20,21,25,26,27,28,30,31,34,35,39,42,43,46,47,49,51,52,53,54,61,62,63,64,65,66,73,76,77,80,84,86,90,91,92,94,98,99,101,102,103,104,105,107,108,109,113,114,116,117,119,120,122,123,124,125,126,128,130,133,134,135,146,150,156,158,174,175,178,179,184,187,190,191,196,197,199,200,203,205,211,212,215,219,223,230,232,235,236,240,241,243,248,249,250],
[0,10,11,20,22,26,27,29,30,31,32,38,39,52,53,65,66,80,81,86,88,89,90,91,92,94,95,97,99,100,104,107,108,114,116,118,119,120,121,124,128,131,132,133,134,141,143,145,147,149,151,154,156,157,158,159,160,162,163,172,173,176,177,179,181,183,187,191,192,193,202,207,209,211,216,218,219,223,224,229,231,232,234,238,240,245,248,250],
[0,41,42,256],[0,256]]
# 将两行稀疏记录的估读区间分配到 256 个样本位。
for row, gaps in zip(ranges[2:4],[[75,149,185],[81,150,184]]):
    for j,a in enumerate(row):
        row[j]=a+2*sum(a>=v for v in gaps)
avail=np.zeros((6,256),bool)
for i,row in enumerate(ranges):
    for a,b in zip(row[::2],row[1::2]):
        avail[i,a:b]=True
assert avail.sum(axis=1).tolist()==[249,133,162,171,255,256]
cc=colors('00868a cc651b ce8fbd ffda00 a2c65b 263167')
for i,name in enumerate(['资源库','项目01','测试01','样本全量记录','模型信号记录','模型全量记录','类别']):
    y=81.5+i*43.2
    label(1625,y,name,20,'right')
    line([(1635,y),(1641,y)])
    if i<6:
        label(2150,y,str(avail[i].sum()),19)
offset=0
for j,(x,right) in enumerate([(1640.5,1882.5),(1885.7,2025.5),(2028.6,2065.6),(2068.8,2110),(2113,2124)]):
    n=quality[j][0]
    width=(right-x)/n
    for i in range(6):
        for k in np.flatnonzero(avail[i,offset:offset+n]):
            rect(x+width*k,60+i*43.2,width,43.2,matplotlib.colors.to_rgba(cc[-1],.74),'none')
    rect(x,319.2,right-x,43.2,matplotlib.colors.to_rgba(cc[j],.76),'none')
    rect(x,60,right-x,302.4,'none')
    offset+=n
    key([1639,1753,1856,1958,2061][j],415,cc[j],groups[j])
key(1639,455,cc[-1],'可用数据或模型')

# d 各维度分组计数，每行按本组有效样本数归一化。
columns=[
('属性','b2dff8 4b718a',['类别甲','类别乙'],[[45,87],[5,71],[20,0],[11,11],[3,3]]),
('样本阶段','c9d865 9ac339 6f8a3c 566c2f b3b3b2',['一期','二期','三期','四期','未知'],[[10,27,38,40,17],[17,12,32,3,12],[0,1,4,7,8],[1,12,4,2,3],[1,2,1,0,2]]),
('样本分类','f6bec0 cb9a9a',['原始','衍生'],[[91,41],[76,0],[18,2],[21,1],[6,0]]),
('处理方式','8a844d ccc673 ece482 ffe6ba',['处理甲','甲与乙','其他','无'],[[41,0,5,86],[47,0,2,27],[14,1,0,5],[6,0,0,16],[5,0,0,1]]),
('使用状态','716e70 cb6888 8b485e b3b3b2',['从未使用','曾用','在用','未知'],[[36,32,10,54],[19,41,7,9],[4,1,0,15],[13,5,1,3],[0,3,1,2]]),
('时长','fbbf29 ecb323 d9a421 cb9a1d 8a6915 b3b3b2',['< 50','50–59','60–69','70–79','≥ 80','未知'],[[11,22,43,37,0,19],[3,11,39,19,0,4],[2,5,8,4,0,1],[0,8,6,6,0,2],[1,0,2,2,0,1]])]
for j,(title,hexes,keys,rows) in enumerate(columns):
    x=183.5+334.15*j
    cols=colors(hexes)
    label(x+146,560,title)
    line([(x+7,579),(x+285,579)])
    positions={2:[(34,602),(185,602)],4:[(9,602),(148,602),(9,637),(148,637)],5:[(-15,602),(89,602),(197,602),(29,637),(155,637)],6:[(10,602),(98,602),(196,602),(-10,637),(92,637),(187,637)]}
    for k,(dx,yy) in enumerate(positions[len(keys)]):
        key(x+dx,yy,cols[k],keys[k])
    for i,row in enumerate(rows):
        y=687+i*48.7+j*.29
        if not j:
            label(173,y,groups[i]+' ('+str(sum(row))+')',20,'right')
        left=x
        for count,c in zip(row,cols):
            if count:
                w=281*count/sum(row)
                rect(left,y-17,w,34,c)
                left+=w
    scale(x,907.5,281)
label(1160,973,'样本占比（%）')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

