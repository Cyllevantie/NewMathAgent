# -*- coding: utf-8 -*-
"""分区一致性与信号富集。以参考版面坐标重绘，数值为示意。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, FancyArrowPatch
from matplotlib.path import Path as Curve
import numpy as np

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

def colors():
    base = ['#3082ba','#6baed6','#d9d9d9','#00adeb','#8b0000','#c0c0c0','#adccdd','#3174a0','#ccd6da','#00417f','#7098c9','#669bd0','#101b77','#c6c6c6','#666666','#9fb2b7','#515167','#009e73','#d55e00','#70a9ca','#5d2f99','#ff0000']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        p=list(get_palette('auto'))
        base=[p[i%len(p)] for i in range(len(base))]
    if os.getenv('NMA_FIG_CMAP'):
        cmap=plt.get_cmap(os.environ['NMA_FIG_CMAP'])
        base[:3]=[cmap(v) for v in (.12,.52,.85)]
        base[8:12]=[cmap(v) for v in (.9,.15,.46,.62)]
    return base

c=colors()
W,H=2244,3469
fig=plt.figure(figsize=(W/225,H/225))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
u=72/225
k='black'
def label(x,y,s,size=40,angle=0,ha='center',bold=False,ink=k,back=False):
    ax.text(x,y,str(s),fontsize=size*u,rotation=angle,ha=ha,va='center',color=ink,
            fontweight='bold' if bold else 'normal',zorder=8,
            bbox=dict(fc='white',ec='none',pad=1.6) if back else None)
def line(x,y,X,Y,width=3,ink=k,style='-'):
    ax.plot([x,X],[y,Y],lw=width*u,color=ink,ls=style,solid_capstyle='butt',zorder=3)
def rect(x,y,w,h,fill,edge='none',lw=2,ls='-'):
    ax.add_patch(Rectangle((x,y),w,h,fc=fill,ec=edge,lw=lw*u,ls=ls))
def poly(points,fill,edge='none'):
    ax.add_patch(Polygon(points,fc=fill,ec=edge,lw=2*u))
def dots(x,y,size,ink,alpha=1):
    ax.scatter(x,y,s=(size*u)**2,c=[ink],linewidths=0,alpha=alpha,zorder=4)
def arrow(x,y,X,Y,ink=k,width=2,ms=16,style='-|>',bend=0):
    ax.add_patch(FancyArrowPatch((x,y),(X,Y),arrowstyle=style,mutation_scale=u*ms,
                 connectionstyle=f'arc3,rad={bend}',shrinkA=0,shrinkB=0,lw=u*width,color=ink,zorder=5))
for letter,(x,y) in zip('ABCDEFGHI',[(28,31),(1662,31),(26,1052),(1662,1177),(24,2009),(1439,2009),(27,2794),(831,2794),(1649,2794)]):
    label(x,y,letter,58,bold=True)

# A 同一坐标区间的分层覆盖图
def profile(base,sign,step,layers):
    for col,peaks in zip(c[2::-1],layers):
        for x,h in peaks:
            poly([(x-h,base),(x,base+sign*h),(x+h,base)],col)
    for x in np.arange(58,1537,step):
        poly([(x-step/2,base),(x,base-sign*step*.46),(x+step/2,base)],c[0])
profile(287,-1,8,[
 [(111,65),(259,87),(382,41),(476,62),(562,57),(666,54),(736,118),(917,201),(1264,147),(1301,117),(1446,95)],
 [(96,49),(130,46),(257,84),(380,38),(457,35),(518,20),(574,39),(665,51),(914,197),(1152,34),(1222,37),(1255,65),(1310,41),(1351,45),(1360,42),(1382,31),(1474,64)],
 [(115,30),(261,81),(380,34),(439,16),(476,16),(566,31),(665,46),(782,65),(897,45),(1030,80),(1152,30),(1225,32),(1287,19),(1313,8),(1335,17),(1384,12),(1464,46),(1522,16)]])
profile(787,1,12.4,[
 [(203,148),(411,87),(546,49),(621,99),(762,69),(861,31),(990,136),(1237,148),(1274,148),(1466,81)],
 [(203,148),(300,50),(436,87),(621,99),(787,68),(886,32),(991,100),(1038,87),(1255,130),(1280,142),(1484,63)],
 [(85,29),(281,44),(423,73),(658,38),(775,56),(842,11),(879,12),(904,12),(1021,70),(1108,19),(1255,117),(1484,62)]])
for x,y,s in [(52,287,'49.5'),(1536,287,'59.4'),(60,787,'30.45'),(1544,787,'36.45')]:
    sign=1 if y==287 else -1
    line(x,y,x,y+sign*21,7)
    label(95 if x<100 else 1515,y+sign*45,s+' 百万',36)
label(733,150,'每个像素表示两个指定位置处于同一区段的工况数',35)
dots(905,180,12,k)
for x in [796,1015]: arrow(905,180,x,287)
for y,d,labels in [(373,-1,['7（全部）','4–6（多数）','1–3（少数）']),(678,1,['4（全部）','2–3（多数）','1（少数）'])]:
    for i,s in enumerate(labels):
        rect(197+i*391,y,391,30,c[i])
        label(392+391*i,y+15+d*45,s,38)
label(39,436,'系统甲  区间 03',40,ha='left',bold=True)
label(39,649,'系统乙  区间 11',40,ha='left',bold=True)
label(751,513,'两个指定位置处于同一区段的工况总数',42)
label(751,566,'（比例尺为每像素 50 千单位）',39)
for y,Y in [(478,432),(611,658)]: arrow(719,y,719,Y,width=5,ms=27)
# B 一致性判定
for y,h in [(8,238),(346,784)]: rect(1729,y,486,h,'none',k,2,(0,(7,7)))
for y,h in [(412,299),(781,333)]: rect(1750,y,449,h,'none',k,2,(0,(3,4)))
def pair(y,spans):
    for start,end in spans: rect(start,y-78,end-start,79,c[3])
    line(1773,y,2173,y,3)
    for x in (1852,1997): rect(x,y-36,95,36,k)
pair(185,[(1761,2183)])
pair(512,[])
pair(656,[(1763,2185)])
pair(919,[(1985,2181)])
pair(1065,[(1763,1978),(1988,2184)])
label(1796,56,'区段')
label(2051,56,'相邻单元')
for x,X in [(1807,1809),(1908,1941),(2026,1993)]: arrow(x,148,X,85)
for y,n in [(215,'01'),(349,'02')]:
    label(1943,y,'工况',40,back=True)
    label(2026,y,n,41,bold=True,ink=c[12],back=True)
for y,s in [(415,'与工况 01 一致'),(784,'与工况 01 不一致')]:
    label(1930,y,s,37,back=True)
for y,s in [(265,'（相邻单元处于同一区段）'),(538,'两个单元均在区段外'),(688,'同一区段'),(944,'仅一个单元在区段内'),(1092,'不同区段')]:
    label(1973,y,s,32)

def legend(x,y,cols,labels,w,h,gap,fs,edges=False):
    for j,(col,name) in enumerate(zip(cols,labels)):
        yy=y+j*gap
        rect(x,yy-h/2,w,h,col,k if edges else 'none')
        label(x+w+17,yy,name,fs,ha='left')
# C 分组柱
for x,y,top,x0,dx,w,unit,actual,null,name,lx in [
 (148,1702,1125,200,81,25,750,[.017,.026,.036,.035,.057,.103,.729],[.399,.397,.165,.037,.002,0,0],'系统甲',196),
 (940,1707,1131,997,158.5,29,692,[.033,.05,.127,.79],[.736,.237,.025,.002],'系统乙',1025)]:
    line(x,top,x,y,5)
    line(x,y,x+592,y,5)
    for t in [0,.2,.4,.6]:
        yy=y-unit*t
        line(x-18,yy,x,yy,5)
        label(x-25,yy,f'{t:.1f}',39,ha='right')
    for i,(a,b) in enumerate(zip(actual,null)):
        xx=x0+i*dx
        rect(xx-w,y-unit*b,w-1,unit*b,c[5])
        rect(xx+1,y-unit*a,w-1,unit*a,c[4])
        line(xx,y,xx,y+18,5)
        label(xx,y+45,i,39)
    label(x-125,1423,'相邻单元对所占比例',38,90)
    label(x+262,1792,'判断一致的其他工况数',37)
    label(x+238,1856,name,42,bold=True)
    legend(lx,1202,[c[4],c[5]],['实际值','零假设'],106,37,74,41)
# D、F 箱线统计量
def box(x,w,scale,values,fill,lw=3):
    low,q1,med,q3,high,mean=map(scale,values)
    for y,Y in [(low,q1),(q3,high)]:
        line(x,y,x,Y,lw)
        line(x-w*.28,y,x+w*.28,y,lw)
    rect(x-w/2,q3,w,q1-q3,fill,k,lw)
    line(x-w/2,med,x+w/2,med,lw)
    dots(x,mean,w*.31,k)
line(1846,1194,1846,1797,5)
def logscale(value): return 1767-231*np.log10(value)
for t in [i*10.**j for j in [-1,0,1,2] for i in range(1,10) if .8<=i*10.**j<=200]:
    yy=logscale(t)
    major=t in [1,2,5,10,100]
    line(1846-(13 if major else 7),yy,1846,yy,4)
    if major: label(1829,yy,int(t),38,ha='right')
label(1719,1523,'区段容量（单元数）',39,90)
for x,v,col,n in [(1923,[1,3,4,8,36,6.5],c[6],'系统甲'),(2077,[1,2,4,8,54,7.7],c[7],'系统乙')]:
    box(x,51,logscale,v,col)
    label(x,1856,n,40,bold=True)
# E 结构与汇总富集
label(770,2035,'信号 01 分布（汇总）',42)
regions=['区段外部','外侧边界','区段边界','内侧边界','区段内部']
bounds=[125,189,242,294,560,612,664,728]
for j,(left,right) in enumerate(zip(bounds,bounds[1:])):
    poly([(left,2555),(left,[2555,2466,2466,2495,2495,2466,2466][j]),(right,[2466,2466,2495,2495,2466,2466,2555][j]),(right,2555)],c[8+min(j,6-j)],k)
    arrow(left+4,2576,right-4,2576,width=1.8,style='<->')
    label((left+right)/2,2595,'~800' if j==3 else '50',22)
line(62,2556,790,2556,7)
for x,s in zip([219,303,386,459,544],regions): label(x,2287,s,24,62)
def pointer(points,ink,ls='-'):
    path=Curve(points,[1]+[4]*(len(points)-1))
    ax.add_patch(FancyArrowPatch(path=path,arrowstyle='-|>',mutation_scale=14*u,color=ink,ls=ls,lw=1.7*u))
for j,(x,y,a,b,col) in enumerate([(151,2360,109,758,k),(228,2358,145,695,c[1]),(314,2340,219,634,c[12]),(357,2342,275,583,c[3])]):
    ls=(0,(3,5)) if j in (0,3) else '-'
    pointer([(x,y),(x-28,y+32),(a-35,2440),(a,[2552,2519,2463,2480][j])],col,ls)
    level=2456-13*j
    pointer([(x,y),(x-20,y+35),(x-51,level),(x+12,level),(x+100,level),(b-80,level),(b-58,level),(b-26,level),(b-4,level+13),(b,[2552,2504,2464,2479][j])],col,ls)
arrow(503,2343,422,2489,c[3],1.7,bend=.05)
label(405,2650,'区段边界和内部区域的长度\n（千单位）',34)
line(1026,2161,1026,2558,3.5)
line(1026,2558,1453,2558,3.5)
for t in range(8):
    yy=2558-t*53.3
    line(1017,yy,1026,yy)
    label(1014,yy,t,27,ha='right')
for i,(a,b) in enumerate(zip([1,5.57,7.05,4.28,3.69],[1,4.62,6.49,3.47,2.8])):
    xx=1060+67.5*i
    for off,value,col in [(-27,a,c[13]),(0,b,c[14])]:
        h=value*53.3
        rect(xx+off,2558-h,27,h,col)
    if not i:
        for yy in range(2508,2557,9): line(xx-27,yy,xx+27,yy,1.6)
    line(xx,2558,xx,2566)
    label(xx-26,2627,regions[i],22,64)
legend(1401,2187,c[13:15],['系统甲','系统乙'],48,17,42,31)
for x,y in [(922,2319),(1720,2357)]: label(x,y,'富集倍数\n（区段外部 = 1）',37,90)
# F 各工况
label(1926,2035,'信号 01 富集（分工况）',41)
line(1823,2112,1823,2597,4)
def linear(v): return 2595-40.2*v
for t in range(0,13,2):
    yy=linear(t)
    line(1815,yy,1823,yy)
    label(1811,yy,t,27,ha='right')
line(1823,linear(1),2184,linear(1),3,c[21],(0,(2,4)))
for i,v in enumerate([[5,6.45,7.38,8.3,11.13,7.45],[5.66,6.15,6.55,7.4,8.55,6.78],[3.15,3.5,3.75,3.97,4.6,3.75],[2.56,2.7,2.78,2.94,3.3,2.81]]):
    box([1897,1934,2082,2119][i],36,linear,v,c[15+i%2],2)
legend(1928,2156,c[15:17],['系统甲 (n = 665)','系统乙 (n = 109)'],45,15,34,29,True)
for x,s in [(1915,'边界'),(2102,'内部')]: label(x,2634,'区段\n'+s,29)
# G、H 以对数刻度上的关键点重建两组曲线
dist=np.array([3,10,16,25,40,62,88,112,137,175,225,300,400,500,600,700,875])
profiles=[
 ([2978,2988,3002,3018,3040,3060,3084,3101,3119,3144,3179,3208,3240,3265,3291,3292,3307],
  [2961,2985,2999,3028,3044,3070,3101,3121,3142,3164,3199,3237,3273,3289,3305,3317,3330]),
 ([2968,2975,2980,2993,3007,3027,3051,3072,3088,3115,3148,3184,3221,3246,3272,3280,3301],
  [2960,2969,2975,2998,3008,3042,3069,3096,3117,3149,3181,3226,3266,3288,3299,3312,3329])]
for j,(inside,outside) in enumerate(profiles):
    x=133+811*j
    origin=x+26
    label(x+321,2866,'信号 02 富集（汇总）',41)
    label(x+318,2918,['上游','下游'][j],39)
    line(x,2940,x,3348,3.5)
    line(x,3348,x+615,3348,3.5)
    for t in range(0,801,200):
        xx=origin+t*.64
        line(xx,3348,xx,3361)
        label(xx,3379,f'{t*1000:,}',28)
    for exp in (-5,-4,-3):
        for i in range(1,10):
            yy=3331-(exp+5+np.log10(i))*195
            if yy<2945: continue
            line(x-(13 if i==1 else 8),yy,x,yy,3.5)
            if i==1: label(x-13,yy,'$10^{'+str(exp)+'}$',36,ha='right')
    label(x-102,3130,'信号 02 出现概率（p）',35,90)
    label(x+295,3440,'距起始点的距离',35)
    for ys,idx,name,ly in [(outside,18,'区段外',3052),(inside,17,'区段内',3014)]:
        xx=origin+.64*dist
        ax.plot(xx,ys,color=c[idx],lw=u*3,zorder=3)
        dots(xx,ys,14.5,c[idx])
        line(x+250,ly,x+327,ly,3,c[idx])
        dots(x+289,ly,14.5,c[idx])
        label(x+354,ly,name,32,ha='left')
for x,yt,s,tx in [(1209,3268,'外',1179),(1249,3223,'内',1276)]:
    line(x,3348,x,yt,3,'#444444')
    line(x,yt,1227,yt,3,'#444444')
    label(tx,3304,'p'+s,30,ink=c[12])
label(1382,3160,'概率倍数 = p内 / p外',32,ink=c[12])
arrow(1524,3136,1640,3089,c[12],1.8,21,bend=-.32)
# I 按纵坐标逐点排布，保持局部点间距
label(1935,2866,'信号 02 富集（分工况）',40)
line(1748,2950,1748,3432,3.5)
for i in range(8):
    yy=3344-(i-1)*61.4
    line(1738,yy,1748,yy,3.5)
    label(1730,yy,f'{.8+i*.2:.1f}',28,ha='right')
label(1666,3170,'概率倍数的中位数',35,90)
line(1748,3344,2240,3344,3,c[21],(0,(2,4)))
for x,idx,points,name in [
 (1871,19,[2974,3120,3130,3132,3139,3152,3163,3176,3193,3194,3202,3206,3208,3212,3216,3219,3222,3228,3230,3231,3235,3237,3240,3242,3244,3245,3255,3256,3258,3260,3263,3267,3271,3275,3279,3281,3282,3283,3284,3285,3288,3293,3298,3301,3302,3304,3309,3312,3313,3318],'上游'),
 (2116,20,[3031,3114,3117,3146,3148,3150,3164,3175,3181,3185,3186,3186,3196,3198,3208,3209,3210,3211,3212,3213,3219,3220,3221,3223,3225,3226,3228,3230,3231,3233,3234,3236,3239,3241,3242,3244,3248,3251,3252,3260,3264,3267,3273,3275,3277,3281,3287,3298,3304,3307,3325,3351,3408],'下游')]:
    placed=[]
    for y in points:
        offsets=[0]
        for a,b in placed:
            if abs(y-b)<12:
                delta=np.sqrt(144-(y-b)**2)
                offsets.extend([a+delta,a-delta])
        offset=next(v for v in sorted(offsets,key=abs) if all((v-a)**2+(y-b)**2>143.99 for a,b in placed))
        placed.append((offset,y))
    dots(x+np.array(placed)[:,0],points,11.6,c[idx],.82)
    label(x-10,3441,name,35)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

