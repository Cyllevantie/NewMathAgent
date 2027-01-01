# -*- coding: utf-8 -*-
"""九面板系统响应图。数值按参考图估读，重复观测及背景信号为示意数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle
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
    base=['#f2a67e','#d9d9d9','#798ee1','#ff171c','#1044c5','#ff9700','#008400','#f3893a','#00b1d8','#b9576d','#e5c0cb','#777777','#194f81','#b72727','#3649da']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        p=list(get_palette('auto'))
        return [p[i%len(p)] for i in range(len(base))]
    if os.getenv('NMA_FIG_CMAP'):
        return plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.08,.92,len(base)))
    return base

peach,gray,blue,red,navy,gold,green,orange,cyan,rose,pink,dark,steel,rust,indigo=colors()
fills=[peach,gray,blue]
edges=[orange,'#525252',indigo]
rng=np.random.default_rng(8599)
W,H=2244,2862
fig=plt.figure(figsize=(W/180,H/180))
a=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.set_axis_off()

# 使用统一的版面坐标，各面板独立映射量纲。
def t(x,y,s,size=29,c='k',bold=False,rot=0,ha='center'):
    a.text(x,y,s,fontsize=size*.4,color=c,weight='bold' if bold else 'normal',
           rotation=rot,ha=ha,va='center',linespacing=1.12,zorder=12)
def line(x,y,c='k',w=3,z=4,alpha=1,ls='-'):
    a.plot(x,y,color=c,lw=w*.4,zorder=z,alpha=alpha,ls=ls,solid_capstyle='butt')
def seg(x,y,u,v,*args,**kw):
    line([x,u],[y,v],*args,**kw)
def rect(x,y,w,h,c,ec='none',lw=3,alpha=1,z=2):
    a.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=ec,lw=lw*.4,alpha=alpha,zorder=z))
def dot(x,y,r,c,ec='none',lw=2,alpha=1):
    a.add_patch(Circle((x,y),r,facecolor=c,edgecolor=ec,lw=lw*.4,alpha=alpha,zorder=7))
def bracket(x,u,y,l,r,s,sz=27):
    line([x,x,u,u],[l,y,y,r],w=3.3)
    t((x+u)/2,y-22,s,sz)
def err(x,y,h,c='k',cap=10,w=2.4):
    seg(x,y-h,x,y+h,c,w,8)
    for p in (y-h,y+h): seg(x-cap,p,x+cap,p,c,w,8)
def axis(x,u,top,bottom,values,title,tx,fmt=str,dx=13):
    line([x,x,u],[top,bottom,bottom],w=3.4,z=9)
    for yy,v in zip(np.linspace(bottom,top,len(values)),values):
        seg(x-dx,yy,x,yy,w=3.4)
        t(x-dx-9,yy,fmt(v),25,ha='right')
    t(tx,(top+bottom)/2,title,29,rot=90)
def legend(x,y,border=False):
    for j,name in enumerate(['工况甲','工况乙','工况丙']):
        v=y+52*j
        rect(x,v-15,36,30,['#f6cbad',gray,'#8d9dcc'][j],edges[j] if border else 'k',3.4)
        t(x+54,v,name,28,ha='left')
def tick(x,y,h=11):
    seg(x,y,x,y+h,w=3.3)
def millions(v):
    return f'{v}×10$^6$' if v else '0'
for label,x,y in zip('ABCDEFGHI',[23,1312,23,1137,22,1141,23,572,1433],[31,31,727,723,1400,1396,2121,2121,2125]):
    t(x,y,label,58,bold=True)

# A 两条时间信号及镜像谱
t(310,62,'响应时间',33)
t(895,62,'双向信号谱',33)
for i,(base,peak,col) in enumerate([(331,306,navy),(590,303,gold)]):
    seg(176,base-236,176,base,w=1.2)
    seg(176,base,424,base,w=1.2)
    for k in range(11):
        yy=base-23.5*k
        seg(165 if k%5==0 else 169,yy,176,yy,w=1)
        if k%5==0:t(162,yy,10*k,20,'#24257d',ha='right')
    t(110,base-119,'相对响应幅度',26,rot=90)
    x=np.linspace(176,418,660)
    signal=rng.normal(0,2.9,len(x))*(1 if i else ((x>260)&(x<384)))
    signal+=230*np.exp(-.5*((x-peak)/1.15)**2)
    line(x,base-signal,col,1.45)
rect(282,94,45,505,'#ffc271',alpha=.38,z=6)
t(385,123,'测试组\n样本',27,navy,True)
t(386,395,'指标 01\n参照组\n标准值',26,red,True)
t(310,549,'峰时 = 9.19',26,bold=True)
for i in range(4):t(175+80*i,619,6+i*2,21,'#24257d')
t(313,659,'时间（分钟）',27)
rect(623,86,520,255,'#f5f6fb')
rect(623,341,520,252,'#fef9f3')
rect(627,208,259,288,'#e8959e',alpha=.22)
line([623,623,1146],[86,593,593],w=1.1)
seg(623,341,1146,341,w=1.1)
for k in range(-3,4):
    yy=341-79*k
    seg(609,yy,623,yy,w=1)
    t(606,yy,200*k,20,ha='right')
for x,v in zip([623,850,1077],[50,150,300]):
    seg(x,593,x,606,w=1)
    t(x,625,v,21)
t(900,655,'信号比值',25)
t(542,361,'信号强度（千次）',26,rot=90)
t(887,127,'测试组信号 01',28,navy,True)
t(890,571,'指标 01（参照组）标准信号',26,red,True)
for x in np.arange(650,1050,7):
    seg(x,341,x,341-rng.exponential(1.3),w=6)
for x,h,d in [(639,78,85),(1076,16,28)]:
    seg(x,341,x,341-h,w=7)
    seg(x,341,x,341+d,green,7)
    dot(x+1,341+d,8,green,'k',1)
seg(648,262,705,246,'#9199a4',2,ls=':')
seg(643,418,760,433,green,2,ls=':')
seg(985,387,1072,372,green,2,ls=':')
t(760,226,'59.01381',29)
t(1067,297,'299.25937',27)
t(765,467,'59.01383\n分量 02（正向）',25,green)
t(1017,417,'299.25919\n分量 18（反向）',25,green)
for x,y,n in [(735,396,2),(935,493,10)]:
    xx=x+np.arange(n+1)*13
    line(xx,y-8*(np.arange(n+1)%2),steel,1.6,alpha=.7)
    if n>2:line(xx[:8],y+16+8*(np.arange(8)%2),steel,1.6,alpha=.7)
    for k in [n-1,n]:
        seg(xx[k],y-8*(k%2),xx[k],y-17,steel,1.4)
        dot(xx[k],y-19,4,'white',rust,1.6)
# B 循环过程
def arrow(start,end,rad=0,style='-|>'):
    a.add_patch(FancyArrowPatch(start,end,connectionstyle=f'arc3,rad={-rad}',
                arrowstyle=style,mutation_scale=6.5,lw=1.05,color='k',joinstyle='miter'))
for st,en,curve in [((1596,92),(1442,317),-.25),((1441,367),(1598,586),-.24),
                    ((1826,588),(1986,363),-.24),((1987,322),(1829,91),-.25),
                    ((1538,164),(1503,243),-.79),((1505,443),(1502,510),.44),
                    ((1888,520),(1922,440),-.77),((1926,242),(1887,165),-.75)]:
    arrow(st,en,curve)
arrow((1715,563),(1715,601),style='<|-|>')
for x,y,s in [(1717,69,'初始状态 01'),(1456,344,'中间状态 02'),(1718,624,'过渡状态 03'),(2015,340,'中间状态 04')]:
    t(x,y,s,29)
for x,y,s in [(1570,166,'输入甲'),(1546,252,'输出甲'),(1534,431,'输入乙'),(1856,512,'输入丙'),(1891,428,'输出丙'),(1874,248,'输入丁'),(1820,164,'输出丁')]:t(x,y,s,24)
for x,y,s,c,rot in [(1449,166,'第一阶段\n信号转换',rust,57),(1440,527,'第二阶段\n信号整合',steel,125),(2000,527,'第三阶段\n信号转换',green,-124),(1981,170,'信号分离',gold,-60)]:
    t(x,y,s,26,c,True,rot)
t(1723,340,'系统响应\n循环过程',35,'#414141',True)
t(1716,530,'指标组 01',33,red,True)

# C、F 的五数概括，依次为下须、下四分位、中位、上四分位、上须。
C=[
[(.21,.24,.46,.74,1), (1.1,1.18,1.26,1.36,1.41),(1.78,2,2.13,2.25,2.36)],
[(1.78,2.05,2.86,4.04,5.15),(1.07,1.88,2.31,2.5,2.75),(1.71,1.74,1.92,2.28,2.78)],
[(.77,.85,1.19,1.64,1.94),(.49,.77,.99,1.13,1.27),(1.19,1.44,1.61,1.89,2.44)],
[(.77,.8,1.11,1.5,1.64),(.52,.96,1.22,1.38,1.64),(.74,.77,.88,1.02,1.08)],
[(.38,.4,.91,1.42,1.45),(.38,.41,.52,.63,.8),(.6,.71,.82,.96,1.08)],
[(.43,.46,.63,.83,.88),(.3,.44,.52,.57,.6),(.27,.29,.33,.38,.49)],
[(.38,.44,.52,.66,.74),(.32,.46,.52,.58,.66),(.8,.94,1.11,1.33,1.64)],
[(.29,.32,.39,.46,.54),(.3,.38,.45,.47,.58),(.21,.24,.3,.38,.41)]]
F=[
[(.54,.61,.66,.69,.74),(.66,.76,1,1.2,1.39),(1.6,1.9,2.07,2.45,3.43)],
[(.26,.41,.49,.52,.81),(.38,.45,.75,.95,1.25),(.26,.5,.57,.76,.83)],
[(.73,.87,.97,1.16,3.59),(.47,.71,1.16,1.37,2.89),(.43,.61,.88,1.16,1.2)],
[(.64,.83,.86,.99,1.27),(.8,1.02,1.18,1.25,1.65),(.71,1.01,1.13,1.23,1.34)],
[(.33,.43,.5,.64,1.07),(.26,.28,.43,.97,1.13),(.22,.36,.54,.69,.74)],
[(.56,.59,.62,.64,.92),(.41,.45,.67,1.02,1.25),(.29,.4,.46,.55,.76)],
[(.71,.82,.86,.99,1.4),(.5,.54,.92,1.6,1.84),(.26,.5,.57,.69,.97)],
[(.64,.71,.73,.75,.9),(.56,.59,.76,1.11,1.3),(.33,.59,.71,.87,.99)],
[(.55,.57,.72,.88,1.16),(.57,.65,.8,1.16,1.3),(.55,.66,.85,.97,.99)]]
def boxes(data,start,gap,shift,y,scale):
    for i,row in enumerate(data):
        mid=start+i*gap
        for j,vals in enumerate(row):
            x=mid+shift*(j-1)
            lo,q1,m,q3,hi=y-scale*np.array(vals)
            seg(x,lo,x,hi,w=1.2,z=1)
            for p in [lo,hi]:seg(x-10,p,x+10,p,w=1.2)
            rect(x-10.5,q3,21,q1-q3,fills[j],'k',2.2)
            seg(x-10,m,x+10,m,w=2.5)
        t(mid,y+28,f'{i+1:02d}',29,red if i==0 else 'k',i==0)
    seg(start-55,y+63,mid+45,y+63)
    t(start,y+91,'指标 01',28,red,True)
    t((start+mid)/2,y+91,'系列指标',29)
t(618,729,'系统甲的系列指标响应',33,bold=True)
axis(165,1050,758,1219,[0,2,4,6],'系列指标（峰面积）',44,millions)
boxes(C,224,110,25,1219,461/6)
legend(697,831)
for b in [(199,249,794,1027,905,'***'),(223,249,974,1025,988,'**'),(197,223,1082,1132,1095,'*'),(859,909,1036,1107,1050,'*'),(881,909,1073,1111,1087,'*')]:bracket(*b)

# D 多组柱形与重复测量
t(1779,729,'不同模块的指标 01 响应',33,bold=True)
axis(1269,2231,752,1209,range(0,11,2),'指标 01（单位质量响应）',1188,dx=18)
legend(2094,780,True)
means=[[.55,2.61,6.35],[.13,.14,.31],[.35,.58,.78],[.25,.5,.46],[.09,.11,.3],[.07,.1,.4],[.16,.19,.33],[.1,.12,.22],[.3,.18,.31],[.09,.17,.28],[.05,.09,.14],[.14,.19,.28]]
errors=[[.12,.96,1.18],[.02,.03,.08],[.31,.23,.28],[.31,.32,.18],[.03,.06,.32],[.02,.03,.36],[.04,.04,.08],[.03,.03,.04],[.25,.04,.08],[.02,.04,.12],[.01,.02,.04],[.06,.07,.05]]
for i,row in enumerate(means):
    mid=1306+80.7*i
    tick(mid,1209,19)
    t(mid+20,1282,f'模块 {i+1:02}',27,rot=45,ha='right')
    for j,v in enumerate(row):
        x=mid+(j-1)*21.5
        y=1209-45.7*v
        e=errors[i][j]*45.7
        rect(x-6.7,y,13.4,1209-y,fills[j],edges[j],3,alpha=.93)
        err(x,y,e,edges[j],5,3)
        for k in range(4):
            dot(x+rng.uniform(-3,3),y+e*[-1.3,-.2,.45,1][k],4.4 if j else 2.4,['#ed7925','#222222',indigo][j],alpha=.65)
for b in [(1285,1327,770,921,793,'***'),(1305,1327,822,930,840,'**'),(1283,1305,991,1162,1011,'**'),(1364,1407,770,1174,815,'***'),(1388,1407,848,1172,1172,'***')]:bracket(*b)
for i,level,s1,s2 in [(6,1118,'***','***'),(7,1117,'***','***'),(8,1152,'***',''),(9,1117,'**','**'),(10,1126,'***','***'),(11,1158,'*','')]:
    x=1306+i*80.7
    bracket(x-21,x if i==8 else x+21,level,1188,level+14,s1)
    if s2:bracket(x-19 if i==9 else x,x if i==9 else x+19,level+(45 if i==9 else 32),1196,level+(59 if i==9 else 46),s2)
bracket(2037,2056,1153,1192,1167,'*')

# E 两个独立系统
t(576,1399,'测试环境中的指标 01 响应',33,bold=True)
for x,limit,vals,es,title in [(166,6,[1,1.25,3.89],[.18,.12,.17],'测试系统甲'),(687,3,[1,1.06,2],[.03,.076,.015],'测试系统乙')]:
    t(x+155,1463,title,29)
    axis(x,x+302,1480,1941,np.linspace(0,limit,4),'指标 01（相对单位）',x-97,lambda v:f'{v:.1f}')
    for j in range(4):tick(x+100.65*j,1941)
    for j,(v,e) in enumerate(zip(vals,es)):
        mid=x+49+101*j
        y=1941-461*v/limit
        rect(mid-23,y,46,1941-y,['white','#7f7f7f',pink][j],'k',3.5)
        err(mid,y,461*e/limit)
        for k in range(3):dot(mid+15*(k-1),y+[.7,-1.2,.5][k]*461*e/limit,8.5,['#b5b5b5','#242424',rose][j],alpha=.58)
        t(mid,1970,['初始','条件（−）','条件（+）'][j],22)
    t(x+46,2009,'基线',27)
    seg(x+105,2005,x+306,2005)
    t(x+205,2035,'处理 12 小时',28)
    bracket(x+49,x+251,1574,1671,1591,'***')
    y=1802 if limit==6 else 1726
    bracket(x+49,x+148,y,y+17,y+17,'不显著',22)
t(1720,1399,'循环系统的系列指标响应',33,bold=True)
axis(1285,2199,1478,1936,range(6),'系列指标（峰面积）',1167,millions)
boxes(F,1343,99.5,28,1936,458/5)
legend(1879,1486)
for b in [(1315,1371,1508,1692,1546,'***'),(1343,1371,1596,1719,1609,'**'),(1315,1343,1774,1848,1787,'*')]:bracket(*b)

# G、H 绝对响应与时间变化
for x,s in [(284,'基准系统'),(940,'模块移除模型'),(1870,'对照系统')]:
    t(x,2104 if x>1400 else 2127,s,33,bold=True)
    t(x,2150 if x>1400 else 2174,'（绝对响应值）',33,bold=True)
axis(161,418,2259,2718,np.linspace(0,.8,5),'指标 01（绝对单位）',57,lambda v:f'{v:.1f}')
for i in range(4):tick(161+85.7*i,2718,13)
for j,(v,e,pts) in enumerate([(.047,.006,[.04,.05,.055,.046]),(.22,.097,[.104,.174,.278,.317]),(.437,.106,[.33,.36,.49,.56])]):
    x=203+86*j
    y=2718-v*574
    rect(x-23.5,y,47,2718-y,fills[j],'k',3.3)
    err(x,y,e*574)
    for p in pts:dot(x+rng.uniform(-6,6),2718-p*574,6.5,[rust,dark,indigo][j],alpha=.54)
    t(x,2758,['工况甲','工况乙','工况丙'][j],25)
bracket(204,375,2279,2438,2295,'***')
bracket(291,375,2352,2438,2369,'*')
bracket(206,289,2495,2638,2512,'*')
axis(699,1175,2250,2726,np.linspace(0,.2,5),'指标 01（绝对单位）',580,lambda v:f'{v:.2f}',19)
xs=np.linspace(699,1175,5)
for i,(col,vs,es) in enumerate([(orange,[.055,.071,.09,.168,.081],[.009,.006,.009,.018,.011]),(cyan,[.04,.055,.051,.07,.023],[.008,.004,.0045,.01,.002])]):
    ys=2726-2380*np.array(vs)
    line(xs,ys,col,6)
    for x,y,e in zip(xs,ys,es):
        err(x,y,e*2380,col,11,3)
        dot(x,y,9.5,col)
    y=2279+i*85
    seg(715,y,774,y,col,6)
    dot(744,y,10,col)
    # 两个系统的示意回路
    theta=np.linspace(0,2*np.pi,120)
    line(838+42*np.cos(theta),y+24*np.sin(theta),col,3.5)
    line([797,818,834,850,867],[y,y,y-12,y+12,y],col,3.5)
    dot(835,y-12,5,col)
    dot(850,y+12,5,col)
    t(940,y,['模块开启','模块关闭'][i],25,col)
for x,s in zip(xs,['基线','1 时','3 时','3 天','3 天']):
    tick(x,2726,19)
    t(x,2768,s,28)
for x,y,s in [(937,2468,'*'),(1053,2249,'***'),(1175,2470,'***')]:t(x,y,s,27)
seg(815,2796,1054,2796,w=2)
seg(1143,2796,1215,2796,w=2)
t(933,2818,'工况丙',28)
t(1175,2818,'工况甲',28)
for y,h in [(2533,18),(2673,-16)]:line([1217,1244,1244],[y,y,y+h])
t(1230,2606,'双因素方差分析\nP < 0.0001',28)

# I 配对观测。断轴上段和下段独立映射。
def pair_y(v):
    return 2706-3100*v if v<.13 else 2296-1825*(v-.16)
line([1550,1550,1846],[2350,2706,2706],w=3.3)
seg(1550,2223,1550,2330,w=3.3)
for v in [0,.05,.10,.16,.20]:
    y=pair_y(v)
    seg(1540,y,1550,y)
    t(1533,y,f'{v:.2f}',25,ha='right')
t(1446,2453,'指标 01（绝对单位）',28,rot=90)
for x in [1550,1698,1846]:tick(x,2706)
for j in range(2):
    x=1588+148*j
    vs=np.clip(rng.normal(.047,.016,36),.019,.091)
    us=np.clip(vs+rng.normal(.014 if not j else .003,.018,36),.021,.108)
    if not j:us[0]=.178
    else:vs[0],us[0]=.107,.088
    for v,u in zip(vs,us):
        seg(x,pair_y(v),x+72,pair_y(u),'k',4.5,z=3,alpha=.37)
    for v,u in zip(vs,us):
        dot(x,pair_y(v),8.5,'white','k',3.4)
        dot(x+72,pair_y(u),8.5,rose if not j else '#aaaaaa','k',3.4)
    seg(x-28,2813,x+100,2813)
    t(x+36,2840,['高响应组','低响应组'][j],27)
bracket(1589,1661,2218,2392,2243,'P = 0.00039',24)
bracket(1736,1810,2336,2347,2347,'P = 0.10',24)
bracket(1585,1737,2683,2671,2671,'P = 0.18',24)
axis(2042,2201,2223,2706,np.linspace(-.005,.020,6),'指标 01 变化量（丙减乙）',1922,lambda v:f'{v:.3f}',12)
seg(2042,2610,2202,2610,w=3,ls='--')
for y,h,c in [(2324,74,rose),(2519,54,'#aaaaaa')]:
    seg(2082,2610,2160,y,w=4)
    err(2160,y,h,w=2)
    dot(2160,y,8.5,c,'k',3.3)
dot(2082,2610,8.5,'white','k',3.3)
bracket(2083,2160,2214,2484,2230,'P = 0.00039',24)
bracket(2084,2160,2646,2628,2618,'',24)
t(2123,2664,'P = 0.10',24)
line([2181,2198,2198,2181],[2323,2323,2517,2517])
t(2229,2425,'P = 0.036',24,rot=-90)
for x in [1588,1736,2082]:
    t(x,2759,'工况乙',26,rot=90)
    t(x+74,2759,'工况丙',26,indigo,rot=90)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

