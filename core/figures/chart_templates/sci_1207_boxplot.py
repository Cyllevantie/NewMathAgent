# -*- coding: utf-8 -*-
"""以版面坐标重构示意分布，散点按分位位置合成。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, PathPatch
from matplotlib.path import Path as Curve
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

W,H=2896,3216
fig=plt.figure(figsize=(W/240,H/240),dpi=240)
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
group=['#a8a9ab','#f05a24','#fbbc13','#7256a1']
scale='#fbbd75 #f58022 #afd689 #3a9f45 #fbc9b5 #f78b6e #ef4438 #bb1e25 #c5d4e2 #8bb9d0 #4b97c6 #1d66a6 #e0e1ec #b5b5d6 #8683ba #61459a'.split()
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    group=[pal[i%len(pal)] for i in range(4)]
    scale=[pal[i%len(pal)] for i in range(16)]
if os.getenv("NMA_FIG_CMAP"):
    scale=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.07,.96,16))
rng=np.random.default_rng(8739)
def txt(x,y,s,size=34,r=0,b=False,c='k',ha='center'):
    ax.text(x,y,str(s),fontsize=size*.3,rotation=r,weight='bold' if b else 'normal',
            color=c,ha=ha,va='center',linespacing=1.1)
def line(x,y,u,v,w=2.5,c='k'):
    ax.plot([x,u],[y,v],color=c,lw=w*.3,solid_capstyle='butt')
def bar(x,y,w,h,c):
    ax.add_patch(Rectangle((x-w/2,y-h),w,h,fc=c,ec='none'))
def lead(x,y,u,v):
    m=(x+u)/2
    ax.add_patch(PathPatch(Curve([(x,y),(m+10,y),(m-10,v),(u,v)],[1,4,4,4]),fill=False,lw=.6))
def axis(x,top,bot,right,ys,labels):
    line(x,top,x,bot)
    if right: line(x,bot,right,bot)
    for y,s in zip(ys,labels):
        line(x-16,y,x,y,c='#333333')
        txt(x-31,y,s,32,ha='right')
def bracket(x,x2,y,s,d=6):
    ax.plot([x,x,x2,x2],[y+d,y,y,y+d],lw=1.1,c='k',solid_capstyle='round')
    txt((x+x2)/2,y-21,s,29)
names=['对照组','组一','组二','组三']
labels=['对照组\n甲类','对照组\n乙类','组一\n甲类','组二\n甲类','组三\n甲类']
for x,y,s in [(24,30,'A'),(2020,30,'B'),(24,781,'C'),(2136,781,'D'),(24,2064,'E'),(840,2064,'F')]:
    txt(x,y,s,56,b=True)
# A 各工况的有符号偏移频数
profiles=[
[2,4,5,5,6,7,9,8,9,10,10,0,13,15,19,42,149,119,162,368,8,146,34,21,17,6,5,3,4,4,3,4,4,2,2,2,2,2,0,2,0],
[0,5,4,5,6,8,6,12,10,13,16,10,15,18,23,44,186,184,338,368,0,194,37,17,24,6,8,7,4,3,2,3,4,0,0,4,0,0,0,3,0],
[0,2,3,2,2,4,2,3,4,3,4,4,4,5,5,7,15,56,128,368,68,36,10,5,4,3,2,2,2,2,2,2,2,3,0,0,0,2,0,3,0],
[0,3,3,3,4,4,4,5,4,4,4,5,5,6,9,18,65,141,368,150,8,55,16,14,9,5,4,3,4,3,3,0,3,0,3,3,3,3,3,0,0]]
for i,(x,unit,step,nt) in enumerate([(182,128.5,1000,3),(642,82.2,100,5),(1121,134.6,1000,3),(1600,117.2,2000,4)]):
    txt(x+172,95,names[i],36)
    for j,h in enumerate(profiles[i]):
        bar(x+8.4+j*8.6,523,5.7,h,group[i])
    ax.plot([x+180]*2,[140,523],lw=.65,ls=(0,(3.5,4)),color='k')
    axis(x,140,523,x+360,523-unit*np.arange(nt),np.arange(nt)*step)
    for j in range(-20,21,10):
        u=x+180+j*8.6
        line(u,523,u,539)
        txt(u,563,str(j).replace('-','−'),31)
    u=x+[164,163,163,163][i]
    v=[353,177,146,146][i]
    lead(u-44,v+24,u,v)
    txt(u-65,v+24,'-2',32)
txt(40,342,'偏移事件总数',36,90)
txt(1042,611,'偏移量',36)
# B、D 以箱体和须端位置为锚点生成散点
def box(x,w,col,q,n):
    lo,a,b,m,c,d,hi=q
    line(x,a,x,d,2.6,'#333333')
    ax.add_patch(Rectangle((x-w/2,b),w,c-b,fc=col,ec='#333333',lw=.78,zorder=2))
    ax.plot([x-w/2,x+w/2],[m,m],lw=1.5,c='#333333',zorder=3)
    p=np.linspace(0,1,n)
    y=np.interp(p,[0,.04,.25,.5,.75,.96,1],q)
    ax.scatter(x+rng.uniform(-w*.27,w*.27,n),y,s=5**2*.39,c='k',lw=0,zorder=4)
axis(2169,111,494,2874,477-np.arange(5)*87,[f'{i/4:.2f}' for i in range(5)])
txt(2036,310,'偏移量为 −2 的事件占比',35,90)
for i,q in enumerate([(344,384,422,434,449,466,477),(430,439,450,457,467,471,477),(273,327,398,424,447,465,468),(216,260,287,329,384,450,462),(260,271,318,371,428,461,471)]):
    x=2250+135.6*i
    box(x,102,group[max(0,i-1)],q,[120,32,32,33,94][i])
    line(x,494,x,510)
    txt(x,572,labels[i],34)
    if i: bracket(2250,x,288-32.6*i,['','1.3e−09','0.026','3.4e−12','9.7e−14'][i],4)
data=[
[(1156,1182,1222,1238,1260,1296,1306),(1090,1100,1164,1209,1230,1275,1283),(974,979,1090,1146,1184,1307,1312),(1033,1055,1111,1167,1222,1298,1310)],
[(1754,1756,1773,1787,1805,1833,1840),(1749,1754,1764,1780,1800,1821,1835),(1725,1743,1771,1794,1812,1838,1844),(1726,1746,1775,1789,1810,1850,1855)]]
for i,row in enumerate(data):
    off=i*543
    txt(2589,829+off,['模式一','模式二'][i],36)
    axis(2288,870+off,1335+off,2892 if i else None,891+off+np.arange(6)*78.7,[512,128,32,8,2,0.5])
    for j,q in enumerate(row):
        x=2374+144*j
        box(x,108,group[j],q,[90,30,34,62][j])
        if j: bracket(2374,x,1061+off-j*50,[['','3.3e−05','5.6e−11','9.9e−12'],['','0.2','0.55','0.37']][i][j])
        if i:
            line(x,1878,x,1892)
            txt(x,1920,names[j],33)
    ax.plot([2288,2892],[1245+off]*2,lw=.8,c='k',zorder=3)
txt(2151,1365,'模式强度（实测值 / 期望值）',35,90)
txt(2580,1974,'甲类样本',36)
# C 三种频率分布。前十二组各六档，末四组分别为一至五档。
counts=[6]*12+[1,2,3,5]
edges=np.r_[236+np.arange(13)*131.3,1841,1889,1958,2067]
head='减甲 减乙 增甲 增乙 减2 减3 减4 减5+ 增2 增3 增4 增5+ 2 3 4 5+'.split()
txt(480,785,'单单位偏移',36)
txt(1270,785,'多单位偏移',36)
txt(1935,768,'局部匹配\n缩减',35)
for j,n in enumerate(counts):
    x,u=edges[j:j+2]
    bar((x+u)/2,884,u-x-2,66,scale[j])
    txt((x+u)/2,851,head[j],33,b=True,c='white' if j in (1,3,7,11,15) else 'k')
    for k in range(n):
        t=x+13+20.8*k
        line(t,1861,t,1877)
        txt(t,1902,k+int(j>=12),26)
txt(470,1948,'连续段长度',35)
txt(1258,1948,'重复单元个数',35)
txt(1938,1970,'匹配段\n长度',35)
txt(68,1387,'偏移事件占比',36,90)
spectra=[
[[3,3,6,1],[2,1,2,0,0,1],[1,1,1],[2,3,2,1,0,3],[257,135,23,4,1,1],[47,47,4,1],[6,14,2,1],[0,2,0,0,4],[3],[0,0,2],[],[0,1,0,0,0,2],[296],[49,103],[13,16,18],[2,7,7,2,5]],
[[228,116,29,7,1,1],[210,118,125,65,33],[15,35,23,18,7,17],[18,209,33,40,14,33],[0,48,20,5,13,4],[33,121,42,10,7,5],[33,217,64,44,35,14],[296,69,22,2,3,1],[57,34,13,2,2,5],[31,18],[31,14,0,1,2,2],[11,39,3,1],[27],[19,59],[65,92,192],[163,83,54,44]],
[[10,4,3,1,1,3],[9,3,4,1,2],[],[],[92,296,71,17,4,3],[7,125,28,5],[10,82,19,6,1],[6,20,4],[],[],[],[0,3],[243],[9,64],[14,38,63],[0,0,0,5]]]
for i,(base,dy,step,num) in enumerate([(1195.5,110.7,.1,3),(1528,71.3,.02,5),(1860.5,64.3,.05,5)]):
    for j,vals in enumerate(spectra[i]):
        for k,h in enumerate(vals):
            bar(edges[j]+13+20.8*k,base,18.7,h,scale[j])
    axis(236,base-311,base,2066 if i==2 else None,base-dy*np.arange(num),[f'{step*j:.2f}' for j in range(num)])
    txt(279,base-276,['模式一','模式二','参考模式四'][i],35,b=True,ha='left')
for x,y,u,v in [(718,961,762,936),(828,1169,867,1004),(1761,944,1813,898)]: lead(x,y,u,v)
for x,y,n in [(599,974,2),(1036,1007,6),(1639,958,3)]:
    for row in range(2):
        for k in range(n+8):
            if row and (5<=k<7 if n==3 else 4<=k<6): continue
            col='k'
            if 4<=k<4+n: col='#eb5050' if n==3 and k!=5 else '#399fd3'
            txt(x+(k-(n+7)/2)*23,y+row*62,f'{(k+1)%10}',30,b=True,c=col)
    txt(x+(.5 if n==3 else 1-n/2)*23,y+30,'▼',21)
# E 按样本总数和高值数绘制柱及分数
axis(211,2084,3040,775,2997-np.arange(5)*213,[f'{i/4:.2f}' for i in range(5)])
txt(60,2564,'模式一高值样本占比',35,90)
for i,(a,b) in enumerate([(4,232),(0,103),(8,36),(26,34),(66,108)]):
    x=276+108.6*i
    h=852*a/b
    bar(x,2997,98,h,group[max(0,i-1)])
    y=2936-h
    w=26 if b>=100 else 17
    line(x-w,y,x+w,y,3.5)
    txt(x,y-44,a,31)
    txt(x,y+34,b,31)
    line(x,3040,x,3057)
    txt(x,3140,labels[i],34,90)
    if i: bracket(276,x,2301-43.5*i,['','1','1.7e−05','5.6e−25','3.2e−36'][i],10)
# F 小图从左至右依次绘制 83 档，空白组合保留刻度分隔线
left=[
[[175,94,57,23,10,5],[143,81,94,47,38,59],[19,24,17,8,2,3],[28,134,16,6,8],[67,86,28,10,12,9],[39,85,26,5,5,6],[24,111,29,21,15,14],[156,37,9,4,3],[42,23,4],[29,14,4],[19,10,2],[3,3,27,20,3],[128],[30,65],[40,53,96],[104,49,34,37,55]],
[[175,68,44,20,11,7],[111,47,54,31,31,63],[9,8,3,1,2,3],[15,28,12,5,3,10],[17,23,13,6,10,17],[10,24,4,2,2,2],[9,49,10,7,5,2],[70,15,6,2,2,3],[16,6],[6,7],[9,7],[15,9],[36],[8,20],[10,20,36],[39,23,17,10,12]],
[[168,90,30,23,5,5],[143,97,95,58,30,28],[16,23,18,16,8,10],[26,139,28,51,7,37],[78,69,25,6,4],[39,99,25,9],[16,117,48,23,14],[175,20,18],[35,21,18,2,6,12],[14,2],[34,5,2,5],[14,37,2],[173],[27,80],[26,80,99],[120,67,37,25,44]],
[[175,78,39,13],[78,58,104,20,39,20],[7,7,13,6,7],[13,169,20,33,32,39],[85,110,20,7],[39,58,33],[13,123,71,26],[156,46,0,13],[39,33,7,0,7,13],[26],[26,13,0,7],[26,7],[117],[46,58],[7,46,155],[104,52,46,13,33]],
[[175,100,64,31,14,10],[132,74,83,60,54,93],[14,24,13,1,1,5],[61,99,35,8,4,7],[62,69,51,27,10,13],[33,63,14,6,3,7],[22,73,13,20,12,11],[135,52,7],[39,19],[22,12,15,3],[14,12,2],[3,25,24,5],[94],[31,58],[30,40,74],[79,62,37,42,70]]]
right=[
[[59,19,24,5,11,11],[38,22,8,11,11,43],[2,2],[11,19,6,6],[132,86,16,2,5],[16,49,16],[3,38,6,6,16],[68,8,5],[19,11,2],[5],[5,6],[],[175],[41,49],[8,16,19],[19,19,8,38,19]],
None,
[[29,27,6,2],[24,26,9,14,5,3],[10,5,3,3],[8,20,3,7,0,24],[132,75,10,1,1,6],[14,29,5,1,1,6],[12,22,8,1,5],[26,2],[7,2,2,2,6,4],[5],[9,4],[9,2],[175],[37,65],[12,22,34],[19,9,12,2,12]],
[[17,10,7],[13,7,6,4,1,3],[1,1,1],[1,11,2,4,1,7],[169,92,19,2],[29,34,4],[4,17,4,1,2],[28,4],[2],[],[2,2],[],[175],[29,64],[10,13,22],[8,10,7,3,4]],
[[25,13,12,5],[18,9,10,6,6,21],[4,1,3],[6,13,5],[158,78,16,3],[32,33,4],[5,18,3,2],[14,2],[8,3],[2],[3,2],[],[175],[30,64],[8,10,18],[7,5,5,1,17]]]
txt(1481,2090,'模式一常规值',35)
txt(2432,2090,'模式一高值',35)
line(913,2120,913,2532,2)
for j,rows in enumerate([left,right]):
    x=1038+947*j
    for i,series in enumerate(rows):
        y=2304+227.7*i
        if not j:
            txt(962,y-92,'乙类' if i==1 else '甲类',35,90)
            if i!=1: txt(869,y+22 if not i else y-92,names[max(0,i-1)],35,90)
        for k in range(1,13):
            u=x+k*65.72
            line(u,y-184,u,y,1.6,'#bcbcbc')
        if series:
            for k,vals in enumerate(series):
                start=sum(counts[:k])
                for l,h in enumerate(vals): bar(x+(start+l+.5)*65.72/6,y,9.9,h,scale[k])
            n=[[228,103,28,8,42],[4,0,8,26,66]][j][i]
            txt(x+(771 if j==0 else 895),y-162,f'样本 {n}',27,ha='right')
            line(x,y-184,x,y)
        line(x,y,x+910,y)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

