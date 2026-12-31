# -*- coding: utf-8 -*-
"""通用分组响应示例。数值由图形估读，纹理和散点仅用于示意。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle
from matplotlib.colors import to_rgb, LinearSegmentedColormap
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
p=['#7296b6','#e0ab48','#508f5e','#f4d8df','#e86062','#b9bb5b','#adddea','#a4b4d8','#d28f90','#c3c2c1','#fff000','#404899','#00a344','#f39809','#292776','#62a2d1']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    p=[pal[i%len(pal)] for i in range(len(p))]
cm=plt.get_cmap(os.environ['NMA_FIG_CMAP']) if os.getenv('NMA_FIG_CMAP') else LinearSegmentedColormap.from_list('balance',['#444793','#94a9d7','#e2e6ed','#ec9777','#b41419'])
rng=np.random.default_rng(8785)
W,H=2784,3609
fig=plt.figure(figsize=(W/180,H/180))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')
ink='#171717'
def text(x,y,s,n=31,b=False,h='center',color=ink,r=0):
    ax.text(x,y,str(s),ha=h,va='center',fontsize=n*.4,fontweight='bold' if b else 'normal',rotation=r,color=color,linespacing=1.09,zorder=8)
def box(x,y,w,h,c='none',e='none',l=1.8):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=e,lw=l*.4))
def circle(x,y,r,c,e='none',alpha=1):
    ax.add_patch(Circle((x,y),r,fc=c,ec=e,lw=.6,alpha=alpha))
def line(x,y,X,Y,c=ink,w=2,d='-'):
    ax.plot([x,X],[y,Y],color=c,lw=w*.4,ls=d,zorder=0.9 if w>20 else 3)
def arrow(x,y,X,Y):
    ax.annotate('',(X,Y),(x,y),arrowprops=dict(arrowstyle='-|>',color=ink,lw=1,mutation_scale=12))
def banner(x,y,w,h,s,end=True):
    ax.add_patch(Polygon([(x,y),(x+w,y),(x+w+46*end,y+h/2),(x+w,y+h),(x,y+h)],fc='#d9d9d9'))
    text(x+w/2,y+h/2,s,34,True)
def grid(x,y,n,m,size,cols):
    for j in range(m):
        for i in range(n):
            box(x+i*size,y+j*size,size*.86,size*.86,p[rng.choice(cols)],'#888',.6)
def icon(x,y,c):
    for i in reversed(range(3)):
        box(x-22+i*8,y-31-i*7,45,63,c,'#444',1.4)
    for i in range(3):
        line(x-15,y-16+i*15,x+14,y-16+i*15,'#555',2)
def group(x,y,c):
    for i in range(3):
        circle(x+34*i,y,9,c,ink)
        box(x-13+i*34,y+13,26,57,c,ink,1)
        for k in [27,39,51]:
            line(x-8+i*34,y+k,x+8+i*34,y+k,'#555',1)
for x,y,w,h in [(20,196,506,1177),(578,278,506,501),(575,855,507,518),(1137,160,507,1213),(1692,160,506,1213),(2249,160,507,1213)]:
    box(x,y,w,h,'#fafafa','#999')
for i,(x,y) in enumerate([(497,1348),(1060,756),(1059,1350),(1620,1350),(2174,1350),(2733,1350)]):
    text(x,y,f'({i+1})',30,True)
banner(18,69,1066,50,'两类工况下的多通道响应分析',False)
banner(18,136,522,51,'独立信号筛选',False)
banner(540,136,544,51,'关联信号筛选')
banner(577,195,509,117,'甲类与乙类的候选特征')
banner(574,789,508,117,'多源特征对照')
banner(1134,69,510,117,'多源数据整合\n与整体分布')
banner(1691,69,509,117,'响应对象的\n共有特征')
banner(2248,69,509,117,'响应特征与\n运行状态的关联',False)
for dx in [0,1130]:
    text(dx+70,315,'甲类\n乙类',29)
    for j in range(3): icon(dx+145,254+j*59,'#fff' if j!=1 else p[8])
    arrow(dx+188,311,dx+226,311)
    circle(dx+246,268,27,p[5])
    circle(dx+246,268,13,'#7d812c')
    text(dx+291,268,'基础数据集' if dx else '输入记录\n主通道',30,h='left')
box(235,318,54,47,p[8])
text(318,343,'辅助记录\n对照通道',29,h='left')
text(274,440,'输入记录汇总')
arrow(274,469,274,523)
text(274,555,'按信号强度排序')
arrow(170,587,382,587)
def chart(x,y):
    for i in range(5):
        box(x+i*46,y,23,150,p[9])
        if i<4:
            for j in range(6):
                circle(x+i*46+34+rng.uniform(-6,6),y+131-rng.exponential(18),rng.uniform(2,7),p[rng.choice([5,8,9,10])])
    box(x,y+135,207,15,p[9])
chart(170,613)
box(278,705,39,45,e=ink,l=1)
for x,X in [(278,75),(317,479)]: line(x,750,X,773,d=':')
box(75,773,404,140,e=ink,l=1)
text(277,790,'各组记录的信号构成')
for j,s in enumerate(['主通道信号','辅助通道信号','背景波动']):
    circle(103,831+j*32,13,p[[5,8,9][j]])
    text(135,831+j*32,s,28,h='left')
arrow(274,930,274,986)
text(327,956,'汇总',26)
chart(127,1038)
text(68,1055,'特征一',26)
arrow(104,1075,155,1103)
for j,c in enumerate([9,10]):
    for i in range(3):circle(418+30*i%60+15*(i==2),1050+84*j+22*(i==2),11,p[c])
text(430,1100,'特征二、三',26)
text(430,1191,'特征四',26)
grid(613,337,4,3,29,[8,4])
arrow(750,391,837,391)
text(955,390,'类别编码\n数据对齐\n特征提取',30)
arrow(955,447,955,502)
for i in range(8):
    circle(871+i*24,534+24*(i%2),12,p[5 if i!=4 else 4])
text(956,602,'候选特征集',28)
arrow(956,682,956,625)
text(947,719,'关联模式\n汇总',29)
arrow(783,720,841,720)
grid(628,494,6,3,23,[5,5,4,1])
for x in [632,690,747]: line(x,568,658,637)
circle(658,637,25,p[9])
text(685,718,'特征组合\n分组统计',29)
arrow(787,405,745,493)
box(709,930,251,83,e=ink,l=1)
text(834,971,'候选特征集\n对照特征集',29)
for x in (709,960):line(x,1013,767,1092,d='--')
def cluster(x,y,r,sparse=False):
    circle(x,y,r,'white',ink)
    for j in range(-3,4):
        for i in range(-3,4):
            if i*i+j*j<10 and (not sparse or rng.random()<.31):
                X=x+i*r*.267+rng.uniform(-3,3)
                Y=y+j*r*.267+rng.uniform(-3,3)
                circle(X,Y,r*.115,p[rng.choice([5,5,6,9,9,1] if not sparse else [6,9,9,9])])
                circle(X,Y,r*.055,'#333',alpha=.46)
cluster(668,1108,75,True)
cluster(990,1108,75)
arrow(767,1106,899,1106)
text(668,1215,'初始')
text(990,1215,'汇总')
text(683,1308,'信号分类')
line(774,1277,774,1346,d=':')
for j in [0,1]:
    circle(818,1290+41*j,13,p[9-4*j])
    text(846,1290+41*j,['未响应','已响应'][j],29,h='left')
arrow(1387,357,1387,446)
text(1392,498,'合并记录与通道特征')
for i,y in enumerate([580,690]):
    line(1190,y,1260,637,'#d4edf7',43)
    for k in range(3):circle(1191+23*k,y+(1-2*i)*18*k,13 if not i else 6,p[5 if not i else 10])
line(1260,637,1461,637,'#d4edf7',43)
for x in [1282,1321,1402,1447]:circle(x,637,15,p[5])
for y,Y in [(530,592),(742,680)]:arrow(1346,y,1346,Y)
arrow(1492,637,1546,637)
text(1591,637,'输出')
text(1240,739,'数据流')
text(1400,739,'合并')
arrow(1387,794,1387,866)
for j,s in enumerate(['对照组参考记录','待分析记录']):
    circle(1192+j*190,934+j*54,27,p[12 if not j else 5])
    text(1234+j*190,934+j*54,s,29,h='left')
text(1386,1086,'多通道联合分布',31,True)
for j,(x,y,w,h) in enumerate([(1327,1197,61,34),(1370,1267,50,36),(1515,1176,35,31),(1485,1225,53,26),(1426,1234,43,16),(1287,1271,26,29),(1385,1158,21,23)]):
    a=rng.uniform(0,6.28,4800)
    q=rng.random(4800)**.57
    ax.scatter(x+w*np.cos(a)*q,y+h*np.sin(a)*q+9*np.sin(3*a)*q+rng.normal(0,5,len(a)),s=.42,c=p[[6,2,4,1,0,11,15][j]],alpha=.76,lw=0)
arrow(1225,1330,1225,1297)
arrow(1225,1330,1258,1330)
for y,s in [(234,'类别与特征映射'),(595,'目标类别预测'),(960,'特征表现对比')]:
    text(1947,y,s,31,True)
    line(1718,y+26,2180,y+26)
cluster(1955,420,98)
for x,y,s,X,Y in [(1837,316,'未分类',1883,378),(2060,292,'目标类别',2005,342),(1817,534,'对照类别',1911,494)]:
    text(x,y,s,28)
    line((x+X)/2,(y+Y)/2,X,Y)
for j,x in enumerate([1782,2104]):
    group(x-34,663,p[6+j])
    text(x,809,['训练数据\n组别一','验证数据\n组别二'][j])
arrow(1854,739,2032,739)
text(1940,705,'预测')
box(1770,1015,203,201,'white',ink,1)
for j,a in enumerate([16,8,7,1.4]):
    t=np.linspace(0,1,80)
    ax.plot(1780+t*184,1205-180*(1-(1-t**.75)**a),color=p[[15,6,1,4][j]],lw=.8)
text(1733,1114,'命中率',29,r=90)
text(1870,1244,'区分度',29)
text(2084,1163,'已有记录\n特征汇总',29)
for j,y in enumerate([216,506,803,1103]):
    text(2499,y,'方案'+'一二三四'[j]+'的状态评估',28,True)
    line(2294,y+25,2702,y+25)
    for i in range(2):group(2312+41*i,y+61+29*i,p[[6,8,4,5][j]+i*(j==0)])
    text(2552,y+64,['多通道模式','独立模式','双通道模式','联合模式'][j],27)
    arrow(2452,y+130,2608,y+130)
    for x in np.linspace(2453,2570,[5,3,3,8][j]):
        ax.plot(x,y+112,'v',ms=4,c=ink)
    for i,x in enumerate(np.linspace(2453,2571,2+j//2)):
        ax.plot(x,y+147,'^',ms=4,c=p[4])
        text(x,y+183,str(i+1).zfill(2),25,color=p[4])
    text(2670,y+131,['稳定\n波动','提前\n偏离','稳定\n偏离','高 / 低'][j],26)
    text(2299,y+231,'记录组 '+str(j+1).zfill(2)+'\n'+['常规对照','独立对照','分组对照','联合对照'][j],26,h='left')
# B 由周期纹理、噪声和局部峰值生成通道阵列
names=['特征一','特征二','特征三','特征四','综合']
for i,lab in enumerate(['输入']+names+['综合与\n特征一','低响应','高响应']):
    x=56+i*205
    text(x+115,1480 if i!=6 else 1468,lab,32)
    Y,X=np.mgrid[:360,:96]
    region=(X-47)**2+np.maximum(Y-323,0)**2 < 34**2
    ring=np.abs(np.hypot(X-47,np.maximum(Y-323,0))-34)<1.2
    base=.28+.24*region+.066*(np.sin(X*.485)+np.cos(Y*.485))+rng.normal(0,.032,X.shape)
    for j in range(9):
        base+=rng.uniform(-.23,.3)*np.exp(-((X-rng.integers(23,72))**2+(Y-rng.integers(293,343))**2)/16)
    rgb=np.repeat(base[...,None],3,axis=2)
    rgb[ring]=[.13,.34,.15]
    dark=(.14-.052*region+.009*rng.normal(size=X.shape))[...,None]*np.array([.87,.91,1.4])
    dark[~region]+=np.array(to_rgb(p[12 if i==0 else 11]))*.18
    dark[ring]=[.09,.28,.17]
    for k,(u,v) in enumerate([[(58,317)],[(54,323)],[(60,331)],[(39,336)],[(45,343)],[(50,334),(75,331)],[(40,316),(57,282),(18,324)],[],[(39,336),(17,335),(64,308)]][i]):
        color=p[12 if i==0 else 11 if i==1 or (i>5 and k==0) else 10]
        dark+=np.array(to_rgb(color))*np.exp(-((X-u)**2+(Y-v)**2)/(44 if not k else 19))[...,None]*(.48 if i in [3,4] else 1.6)
    ax.imshow(np.clip(np.concatenate([rgb,dark],axis=1),0,1),extent=[x,x+192,1869,1510],aspect='auto',zorder=0)
    keys=[('基础图',9),(['输入信号','特征一','特征二','特征三','特征四','特征二','特征一','特征一','特征一'][i],[12,11,10,10,10,10,11,11,11][i])]
    if i==5: keys.extend([('特征三',10),('特征四',10)])
    elif i>5: keys.append(('综合信号',10))
    for k,(s,c) in enumerate(keys):
        circle(x+11,1911+44*k,11,p[c] if k else '#848484')
        text(x+30,1911+44*k,s,26,h='left')
# C 集合交集
text(2400,1480,'响应记录共 333 条',34)
line(2041,1512,2765,1512)
for x,y,r,c in [(2212,1781,111,9),(2323,1781,85,11),(2548,1718,90,11),(2545,1815,74,8),(2594,1781,58,10)]:
    circle(x,y,r,p[c],alpha=.55 if c!=9 else .95)
circle(2323,1781,85,p[15],alpha=.28)
lens=Circle((2323,1781),85,fc='#cfeaf8',lw=0)
lens.set_clip_path(Circle((2212,1781),111,transform=ax.transData))
ax.add_patch(lens)
for x,y,v in [(2188,1783,190),(2284,1783,49),(2358,1783,94),(2550,1703,64),(2516,1779,7),(2564,1779,16),(2601,1750,6),(2637,1792,11),(2591,1820,6),(2532,1844,33)]:
    text(x,y,v,26)
for x,y,s in [(2093,1605,'特征一\n共 239 条'),(2310,1610,'综合信号\n共 143 条'),(2540,1559,'特征二\n共 93 条'),(2700,1875,'特征三\n共 39 条'),(2570,1965,'特征四\n共 62 条'),(2296,1942,'共同响应')]:
    text(x,y,s,26)
for a in [(2140,1640,2155,1664),(2310,1657,2310,1685),(2541,1590,2541,1617),(2643,1830,2665,1847),(2554,1899,2565,1926),(2290,1874,2290,1918)]:line(*a)
line(2323,1696,2523,1630,d='--')
line(2323,1865,2537,1896,d='--')
# D、E 读图估计每段高度（百分点）
groups=[
[(.63,0,0)],[(.72,.24,.24),(1.52,.08,0)],[(0,.31,1.29),(.15,.24,0),(.07,.16,.08)],
[(.55,0,0),(.8,0,.07)],[(1.76,.07,.25)],[(.07,.16,.32),(.39,.16,.17)],[(.15,1.61,.32)],
[(1.28,.08,.08)],[(.31,.24,.17),(.47,0,.08)],[(.31,.16,0),(.47,0,.08)],[(.23,.24,0),(.8,.07,.33)],
[(.39,1.21,.56)],[(1.92,.73,.4)],[(.31,.16,.16),(.8,.16,.24)],[(.47,.08,.08),(.55,.25,.07)]]
other=[[(.15,.16,0)]*2,[(0,.31,.08),(.16,1.25,.25)],[(.31,0,.08)],[(.07,.24,.08),(.15,.72,.16)],[(.15,0,0)],[(.15,.08,0)]]
for j,(x,end,centers,data) in enumerate([(314,1754,[351,434,580,719,807,890,977,1034,1118,1231,1347,1432,1489,1571,1686],groups),(2221,2683,[2283,2375,2452,2528,2601,2657],other)]):
    box(x-92*j,2124,end-x+98*j,46,p[3+j])
    text((end+x)/2-46*j,2146,['甲类工况下的分组响应','乙类工况下的分组响应'][j],34,True,color='white' if j else ink)
    line(x,2196,x,2579)
    line(x,2579,end,2579)
    text(x-158,2387,'响应记录占比（%）',33,r=90)
    text(x-201,2615,'组别',33)
    for i in range(8):
        y=2579-383*i/7
        line(x-25,y,x,y)
        text(x-66,y,f'{i*.5:.1f}',34)
    for i,(xx,vals) in enumerate(zip(centers,data)):
        text(xx,2616,f'{i+1+53*j:02}',34)
        for k,v in enumerate(vals):
            y=2579
            for l,z in enumerate(v):
                if z:box(xx+(k-len(vals)/2)*34,y-z*109.43,34,z*109.43,p[l],ink,2)
                y-=z*109.43
    for k,s in enumerate(['特征一响应','综合信号响应','共同响应']):
        xx,yy=(2247,2675+k*41) if j else (471+k*419,2685)
        box(xx,yy-7,60,14,p[k],ink,1)
        text(xx+82,yy,s,32,h='left')
# F、G 分组均值、误差线和散点
def stat(x,y,w,h,limit,ticks,means,errs,points,big=False):
    line(x,y,x+w,y)
    line(x,y,x,y-h)
    for i in range(ticks+1):
        Y=y-h*i/(limit if big else ticks)
        line(x-14,Y,x,Y)
        text(x-21,Y,('%d'%i if big else format(limit*i/ticks,'.2f' if limit==.15 else '.1f')),30 if big else 26,h='right')
    for j,(m,err,pts) in enumerate(zip(means,errs,points)):
        X=x+w*(.285+.43*j)
        z=y-h*m/limit
        box(X-w*.14,z,w*.28,y-z,p[3+j],ink)
        d=h*err/limit
        line(X,z-d,X,z+d,w=1)
        for t in [z-d,z+d]:line(X-14,t,X+14,t,w=1)
        for a,b in enumerate(pts):
            pos=(a*.618%1-.5)*min(1,.21/max(b/limit,.001))
            circle(X+pos*w*.23,y-b*h/limit,7 if big else 5.6,'white',ink)
text(215,2955,'目标响应',34)
text(220,3054,'p = 0.0114',34)
text(39,3204,'记录占比（%）',33,r=90)
stat(105,3413,230,402,4.6,4,[1.23,.58],[.16,.18],[[.6,.64,.75,.42,.54,.9,.8,.83,.55,.75,.39,.61,1.24,1.3,1,1.62,1.94,2,2.15,2.23,2.5,3.3],[.44,.42,.35,.26,.16,.4,.49,1.22,1.67]],True)
for i in range(2):
    for x,y in [(138,3476+i*53),(1060+i*206,2878)]:
        box(x,y-9,62,18,p[3+i],ink,1.4)
        text(x+79,y,['甲类','乙类'][i],33,h='left')
ax.plot([339,521,1953,1953,521,339],[3012,2851,2851,3607,3607,3410],color=ink,lw=.8,ls=(0,(6,6)))
rows=[
[(2.5,5,.62,.04,.12,.03,[.11,.33,.47,.5,.13,.38,.43,.85,.73,.54,.84,.48,.68,.5,.93,.29,.09,.4,1.63,1.72,1.76,2.08],[0,.09,0,.13,.17,.08]),
(2,4,.085,.14,.04,.09,[.04,.1,.14,.06,.18,.12,.08,1.52],[0,.08,.28,.76]),
(1,5,0,0,0,0,[],[]),(.3,3,.038,.066,.015,.018,[.083,.098,.085,.125,.25,.26],[.085,.092,.086,.085,.17,.09]),(2,4,.145,.035,.06,.025,[.1,.16,.22,.11,.17,.33,.44,1.51],[.18,.08,.06])],
[(.3,3,.064,.077,.016,.027,[.08,.09,.081,.11,.18,.19,.195,.27],[.08,.095,.17,.275]),(.4,4,.056,.035,.018,.016,[.09,.11,.13,.17,.18,.22,.33,.081,.1],[.083,.081,.084,.082]),(.15,3,.031,0,.01,0,[.086,.099,.097,.092,.11,.125],[]),(.8,4,.059,.097,.029,.055,[.083,.09,.085,.18,.27,.66],[.16,.25,.47]),(.6,3,.073,.038,.029,.022,[.08,.09,.11,.25,.25,.44,.5],[.078,.09,.169])]]
for j,row in enumerate(rows):
    y=3197+j*350
    text(1236,y-274,['分组一','分组二'][j],34)
    line(508,y-243,1886,y-243)
    text(492,y-100,'记录占比（%）',27,r=90)
    for i,(limit,ticks,m,n,u,v,a,b) in enumerate(row):
        x=[584,869,1152,1417,1689][i]
        stat(x,y,182,196,limit,ticks,[m,n],[u,v],[[0]*max(0,22-len(a))+a,[0]*max(0,9-len(b))+b])
        text(x+91,y+33,names[i],29)
# H 聚类热图
text(2384,2851,'重构特征的响应分布',34)
line(2034,2886,2735,2886)
heat=[[1,-.76,-.26],[1,-.75,-.29],[.89,-1,-.02],[1,-.55,-.49],[1,-.55,-.49],[1,-.55,-.51],[1,-.51,-.5],[1,-.59,-.43],[1,-.42,-.63],[1,-.51,-.54],[.94,-.1,-.93],[.94,-.08,-.93],[.99,-.19,-.82],[.99,-.2,-.82],[-.05,-.98,.91],[-.1,-.91,.97],[-.3,-.99,.99],[-.67,-.69,1],[-.69,-.67,1]]
for j,s in enumerate(['目标','自身','对照']):text(2144+j*94,2915,s,31)
for i,row in enumerate(heat):
    y=2943+i*29.7+(31 if i>=16 else 0)
    for j,z in enumerate(row):box(2097+94*j,y,94,29.7,cm((z+1)/2),ink,1)
    box(2394,y,14,29.7,p[13 if i>=16 else 10 if i in (2,14,15) else 15 if i>=10 else 14])
for y,h in [(2943,297),(3240,119),(3359,59),(3449,89)]:box(2394,y,14,h,e=ink,l=1)
def tree(a,b,x):
    if a==b:return 2090,2958+29.7*a
    mid={ (0,15):1,(2,15):6,(7,15):9,(10,15):13 }.get((a,b),(a+b)//2)
    X,Y=tree(a,mid,x+(2090-x)*.63)
    U,V=tree(mid+1,b,x+(2090-x)*.58)
    ax.plot([X,x,x,U],[Y,Y,V,V],lw=.6,c=ink)
    return x,(Y+V)/2
tree(0,15,2030)
text(2438,2960,'响应类别',34,h='left')
for i,s in enumerate(['目标','目标 / 自身','对照 / 目标','独立对照']):
    box(2443,3010+i*45,59,14,p[[14,15,10,13][i]],ink,1)
    text(2519,3017+i*45,s,32,h='left')
text(2540,3459,'平均响应',28)
for i in range(100):box(2461+i*1.36,3480,1.5,16,cm(i/99))
box(2461,3480,136,16,e=ink,l=1)
for i in range(3):text(2474+i*56,3519,i-1,29)
for label,(x,y) in zip('ABCDEFGH',[(6,26),(6,1428),(1995,1428),(6,2117),(1995,2117),(6,2798),(456,2798),(1995,2798)]):
    text(x,y,label,52,True,'left')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF",pad_inches=.01)
plt.close(fig)
