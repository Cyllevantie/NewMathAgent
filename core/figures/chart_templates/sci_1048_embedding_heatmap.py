# -*- coding: utf-8 -*-
"""多系统指标比较。示例值按图估读，排序命中位置采用固定种子模拟。"""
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
W,H = 2161,2175
fig = plt.figure(figsize=(W/144,H/144))
ax = fig.add_axes([0,0,1,1], xlim=(0,W),ylim=(H,0))
ax.axis("off")
rng = np.random.default_rng(8573)
colors = ['#646464','#dbdbdb','#999999','#009f89','#e54c35','#4dbbd5','#8491b4','#3c5488','#00e600','#ff0000']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal = list(get_palette('auto'))
    colors = [pal[i%len(pal)] for i in range(len(colors))]
cmap = LinearSegmentedColormap.from_list('signal',['#3954ab','#7662a8','#cfbadb','white','#fba890','#f26646','#ed1b24'])
if os.getenv('NMA_FIG_CMAP'):
    cmap = plt.get_cmap(os.environ['NMA_FIG_CMAP'])
def label(x,y,s,size=22,align='center',angle=0,bold=False):
    ax.text(x,y,s,fontsize=size/2,ha=align,va='center',rotation=angle,weight='bold' if bold else 'normal',linespacing=1.04,zorder=9)
def line(x,y,u,v,c='k',width=1.3,style='-',level=3):
    ax.plot([x,u],[y,v],lw=width/2,c=c,ls=style,solid_capstyle='butt',zorder=level)
def box(x,y,w,h,fill='none',edge='none',lw=1):
    ax.add_patch(Rectangle((x,y),w,h,fc=fill,ec=edge,lw=lw/2))
def points(xs,ys,m='o',size=10,c='k',edge='none'):
    ax.scatter(xs,ys,s=(size/2)**2,marker=m,c=c,edgecolors=edge,lw=.6,zorder=6)
for ch,x,y in zip('abcdefghijk',[0,957,0,848,1203,1536,0,1037,1605,1037,1605],[18,18,567,567,567,567,1194,1194,1194,1693,1693]):
    label(x,y,ch,38,'left',bold=True)
for x,y,s in [(460,25,'系统一'),(1324,25,'系统二'),(1050,578,'系统一'),(1393,578,'系统二')]:
    label(x,y,s,26)
groups = ['工况\n基准','工况\n偏移','工况\n偏移＋补偿']
# 各组均值、误差和重复测量位置均按各子图的独立坐标系记录。
def bars(left,right,top,bottom,centers,ticks,caption,means,errors,samples,stars):
    line(left,top,left,bottom)
    line(left,bottom,right,bottom)
    label(left-130 if top<500 else left-71,(top+bottom)/2,caption,22,angle=90)
    for y,t in ticks:
        line(left-13,y,left,y)
        label(left-21,y,t,19,'right')
    for i,x in enumerate(centers):
        w=(centers[1]-centers[0])*.59
        y=means[i]
        box(x-w/2,y,w,bottom-y,colors[i],'black',2.3)
        line(x,bottom,x,bottom+13)
        label(x+(8 if i==2 else 0),bottom+(62 if i==2 else 46),groups[i],16,angle=45)
        e=errors[i]
        line(x,y-e,x,y+e)
        for a in (y-e,y+e):
            line(x-12,a,x+12,a)
        ys=samples[i]
        lanes=[]
        for a in ys:
            for dx in [0,-9,9,-18,18,-4.5,4.5]:
                if all(np.hypot(dx-b,a-d)>9 for b,d in lanes):
                    break
            lanes.append((dx,a))
        points([x+d for d,_ in lanes],ys,'os^'[i],10.5)
    for a,b,h in stars:
        line(a,h,b,h)
        label((a+b)/2,h-13,'*',28,bold=True)
def ticks(ys,vals):
    return list(zip(ys,[f'{v} × 10$^{6 if v=="5.0" else 7}$' if v else '0' for v in vals]))
bars(206,437,65,411,[252,321,390],ticks([411,295,180,65],[0,'5.0','1.0','1.5']),'低水平指标一计数',[277,333,298],[16,11,25],
 [[150,152,173,232,233,242,263,270,275,276,281,282,288,310,312,314,325,359,365,374],[271,289,296,296,303,314,328,333,343,349,355,366,390,395],[172,200,219,228,263,290,303,331,333,340,377,395,396]],[(243,330,99)])
bars(627,857,64,409,[673,742,810],ticks([294,179,64],['5.0','1.0','1.5']),'低水平指标二计数',[299,392,372],[15,7,10],
 [[172,172,200,256,278,282,284,284,292,292,300,305,310,316,323,341,346,355,363,371,378],[375,383,384,384,385,386,390,393,395,396,400,403,405],[333,334,335,342,346,364,383,385,389,393,403,405]],[(670,802,72),(668,755,116)])
bars(1083,1301,82,409,[1126,1192,1257],ticks([300,191,82],[1,2,3]),'低水平指标一计数',[311,363,336],[15,5,11],
 [[139,268,271,286,287,302,308,308,310,310,315,319,319,323,328,339,385,399],[323,337,342,342,347,357,359,360,364,369,372,391,395],[242,313,315,319,322,325,326,341,346,350,352,398,400]],[(1120,1203,96)])
bars(1498,1716,82,410,[1541,1606,1672],ticks([410,344,279,213,148,82],[0,'5.0','1.0','1.5','2.0','2.5']),'低水平指标二计数',[316,392,377],[8,5,6],
 [[148,280,296,302,307,315,316,318,318,320,326,332,332,337,350,355,387,399],[377,378,385,386,387,390,392,393,395,396,397,403],[343,360,361,363,367,371,377,381,390,406,406]],[(1537,1662,89),(1534,1617,130)])
for x,b,ys,means,err,data,stars in [
 (947,1013,[1013,908,803,697],[757,812,787],[10,11,19],[[733,741,743,748,776,784,790],[777,787,801,820,833,834,901],[732,780,783,796,810,852,893]],[(979,1047,690)]),
 (1288,1012,[1012,931,850,769,688],[721,834,767],[10,13,12],[[706,710,712,733,736,744,752],[802,811,844,869,891,965],[736,749,771,780,780,823,885]],[(1322,1460,631),(1322,1390,672)])]:
    bars(x,x+206,ys[-1],b,[x+42,x+104,x+166],[(y,'$10^%d$'%(j+2)) for j,y in enumerate(ys)],'双指标达标单元计数',means,err,data,stars)
# 时间序列
line(93,600,93,978)
line(93,978,807,978)
for t in range(0,11,2):
    y=978-37.8*t
    line(81,y,93,y)
    label(72,y,t,19,'right')
for t in range(0,41,10):
    x=93+17.84*t
    line(x,978,x,991)
    label(x,1008,t,19)
label(450,1044,'时间（天）')
label(31,789,'双指标达标单元占比（%）',angle=90)
for i,ys,es in [(2,[962,812,747,753,779,832],[0,41,42,84,65,9]),(1,[969,872,899,963,944,941],[0,67,34,7,9,25]),(0,[970,741,687,798,787,801],[0,27,17,26,25,0])]:
    xs=[93,218,235,271,360,770]
    c='#666666' if i else 'k'
    fill=colors[i] if i else 'k'
    ax.plot(xs,ys,color=c,lw=1.45,zorder=4)
    for x,y,e in zip(xs,ys,es):
        line(x,y-e,x,y+e,c)
        for z in (y-e,y+e): line(x-8,z,x+8,z,c)
    h=638+37*i
    line(592,h,621,h,c)
    points(xs+[606],ys+[h],'os^'[i],15.5,fill,c if i==1 else 'none')
    label(635,h,groups[i].replace('\n',' · '),21,'left')
# 主成分
box(1637,596,453,413,edge='k')
for t in range(-20,41,20):
    x=1772+5.9*t
    line(x,1009,x,1020)
    label(x,1037,t,19)
for t in range(-20,31,10):
    y=836-7.88*t
    line(1625,y,1637,y)
    label(1617,y,t,19,'right')
line(2067,597,2067,1008,'#eaeaea',.8)
line(1638,600,2089,600,'#eaeaea',.8)
label(1561,803,'主成分二（解释方差占比 15%）',angle=90)
label(1865,1070,'主成分一（解释方差占比 36%）')
label(1625,1119,'工况类型',21,'left')
for i,(xs,ys,key) in enumerate([([1657,1664,1677,1686,1702],[795,778,800,808,754],1990),([1828,1854,1870,1879,2069],[954,990,968,919,614],1762),([1705,1705,1743],[793,831,864],1842)]):
    points(xs+[key],ys+[1120],size=13,c=colors[i])
    label(key+14,1120,groups[i].split('\n')[1],18,'left')
# 每行 26 个分级估读值，0—9 表示低值到中性，A—F 表示高值。
matrix=[
'0000011111125A6A8C99AEEDAC',
'333338333333564785657FECAA',
'222223222222997698997FBDEB',
'3322232230008A9979877DBFAF',
'3333333333336A6789885BBDBF',
'333333333333A65776885BBFEE',
'343334333333956775655CCFCE',
'454444444446945665654BBBEF',
'AA9969695855A00113200BBCAF',
'00300081149B8969A523E68DBB',
'0000000000001BC9CBADCBACB9',
'0000010000001A78BCAFAEAAA8',
'1100111879870DDCCBABD00000']
zscale=np.array([-1.01,-.86,-.8,-.71,-.59,-.49,-.4,-.23,-.11,0,.18,.71,1.04,1.48,1.94,2.65])
z=np.array([[zscale[int(v,16)] for v in row] for row in matrix])
z+=rng.normal(0,.034,z.shape)
dx=819/26
dy=747/13
for j,group in enumerate('11212020000010020220011111'):
    box(73+j*dx,1207,dx+.05,35,colors[3+int(group)])
    for i,v in enumerate(z[:,j]):
        box(73+j*dx,1285+i*dy,dx+.05,dy+.05,cmap((v+3)/6))
for i in range(2):
    box(73+409.5*i,1244,409.5,35,colors[6+i])
for i in range(13):
    label(902,1285+(i+.5)*dy,'指标 %02d'%(i+1),25,'left')
label(902,1225,'工况类型',24,'left')
label(902,1260,'状态',24,'left')
def tree(a,b,x,rows=False):
    if b-a==1:
        return (a+.5)*(dy if rows else dx)+(1285 if rows else 73),71 if rows else 1205
    split=({13:10,10:3,7:6,6:2,4:2} if rows else {26:21,21:13,13:9,9:6,8:5,5:3}).get(b-a,(b-a)//2)
    pos,edges=zip(tree(a,a+split,x+1,rows),tree(a+split,b,x+1,rows))
    h=(1 if rows else 1135)+70*(1-.55**x)+rng.uniform(-1,1)
    def branch(p,u,q,v):
        if rows: line(u,p,v,q,width=2.1)
        else: line(p,u,q,v,width=2.1)
    for p,e in zip(pos,edges):
        branch(p,h,p,e)
    branch(pos[0],h,pos[1],h)
    return np.mean(pos),h
tree(0,26,0)
tree(0,13,0,True)
label(96,2059,'工况类型',26,'left')
for i,s in enumerate(['工况 · 基准','工况 · 偏移','工况 · 偏移＋补偿','初始状态','保持状态']):
    x=102 if i<3 else 347
    y=2095+34*(i%3)
    box(x,y-11.5,23,23,colors[3+i])
    label(x+36,y,s,21,'left')
label(631,2059,'标准化指标值',26)
for i in range(244):
    box(510+i,2079,1.05,31,cmap(i/243))
for n in range(-3,4):
    x=631+38*n
    label(x,2129,n)
    for y in (2080,2102): line(x,y,x,y+7,'white',1)
# 排序曲线以估读拐点为骨架，在拐点之间叠加细小波动。
profiles=[
([0,.003,.012,.02,.04,.07,.11,.15,.25,.36,.56,.79,1],[0,.24,.51,.69,.77,.78,.78,.782,.72,.62,.42,.19,0]),
([0,.01,.03,.06,.085,.14,.18,.21,.24,.32,.4,.54,.68,.76,.84,.91,.97,.995,1],[0,.08,.17,.23,.26,.29,.32,.33,.32,.27,.20,.06,-.105,-.16,-.19,-.186,-.11,-.04,0]),
([0,.003,.012,.026,.047,.062,.1,.16,.3,.54,.77,.95,1],[0,.31,.54,.68,.75,.78,.77,.745,.63,.4,.185,.04,0]),
([0,.006,.045,.065,.10,.123,.17,.22,.34,.55,.76,.85,.94,.985,1],[0,.14,.12,.19,.24,.304,.28,.24,.14,-.07,-.27,-.29,-.26,-.17,0])]
for i,(l,t,r,b,x0,x1,zero,sy,yt,stat) in enumerate([
(1126,1264,1573,1576,1146,1552,1545,340,[0,.2,.4,.6,.8],('2.81','5.7','49')),
(1695,1263,2146,1578,1714,2122,1459,545,[-.2,0,.2],('1.35','7.86','3')),
(1117,1748,1577,2068,1137,1556,2037,350,[0,.2,.4,.6,.8],('2.2','1.48','8')),
(1704,1749,2160,2067,1725,2135,1910,478,[-.2,0,.2],('0.971','5.57','1'))]):
    box(l,t,r-l,b-t,edge='black',lw=.9)
    label((l+r)/2,t-29,'衰减特征集 %d'%(37-i//2),26)
    label((l+r)/2,b+66,'指标排序')
    label(l-74,(t+b)/2,'富集得分（%s）'%('补偿组／基准组' if i%2 else '偏移组／基准组'),21,angle=90)
    for v in yt:
        y=zero-v*sy
        line(l-11,y,l,y)
        label(l-19,y,f'{v:g}',18,'right')
    if i==1:
        for x in np.linspace(x0,x1,6): line(x,t,x,b,'#ededed',1)
        for y in np.arange(-.2,.31,.1): line(l,zero-y*sy,r,zero-y*sy,'#ededed',1)
    for v in [0,10000,20000]:
        x=x0+v*(x1-x0)/26100
        line(x,b,x,b+11)
        label(x,b+28,f'{v:,}',18)
    line(l,zero,r,zero,'black',1)
    for y in [t+14]+([zero+106] if i==1 else [zero] if i%2==0 else []):
        line(l,y,r,y,colors[9],1.9,(0,(4,4)),2)
    peaks=[np.r_[rng.exponential(.09,340),rng.random(85)],np.r_[rng.beta(1,5,200),rng.beta(5,1,190)],np.r_[rng.exponential(.08,45),rng.random(10)],np.r_[rng.beta(1,6,23),rng.beta(6,1,17)]][i]
    xx=x0+(x1-x0)*peaks[peaks<=1]
    ax.vlines(xx,zero-17,zero+17,colors='k',lw=.28,zorder=5)
    xp,yp=profiles[i]
    u=np.linspace(0,1,700)
    vals=np.interp(u,xp,yp)
    vals+=np.interp(u,np.linspace(0,1,160),rng.normal(0,.004,160))*np.interp(u,[0,.1,.25,.7,.93,1],[0,1,0,0,int(i%2),0])
    if i>=2:
        hit=np.searchsorted(np.sort(peaks[peaks<=1]),u)
        jumps=np.r_[0,np.diff(hit)]
        vals+=np.cumsum(jumps)*(.006 if i==2 else .019)
        vals-=np.interp(u,u[::25].tolist()+[1],(vals-np.interp(u,xp,yp))[::25].tolist()+[vals[-1]])
    vals[[0,-1]]=0
    ax.plot(x0+u*(x1-x0),zero-vals*sy,color=colors[8],lw=.54,zorder=4)
    nes,q,n=stat
    label(r-80,t+[111,86,112,67][i],f'标准分 = {nes}\n$q$ = {q} × $10^{{-{n}}}$',20)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

