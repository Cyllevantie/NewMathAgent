# -*- coding: utf-8 -*-
"""多阶段对比。数据按图估读，分布示意点由固定种子生成。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, Polygon, FancyBboxPatch
import numpy as np
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
colors=['#ecb66d','#7bc0cc','#50989c']
dark=['#c4883c','#007590','#004658']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    colors=[pal[i%len(pal)] for i in range(3)]
elif os.getenv('NMA_FIG_CMAP'):
    colors=plt.get_cmap(os.environ['NMA_FIG_CMAP'])([.16,.5,.85])
if any(os.getenv(i) for i in ['NMA_FIG_CMAP','NMA_FIG_PALETTE','NMA_FIG_CUSTOM_COLORS']):
    dark=[np.array(matplotlib.colors.to_rgb(c))*.67 for c in colors]
rng=np.random.default_rng(8685)
W,H=1652,3782
fig=plt.figure(figsize=(W/160,H/160))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')
k=.45
def t(x,y,s,f=17,h='center',rot=0,b=False,c='black'):
    ax.text(x,y,s,ha=h,va='center',rotation=rot,fontsize=f*k,fontweight='bold' if b else 'normal',color=c)
def line(xs,ys,c='black',lw=2):
    ax.plot(xs,ys,color=c,lw=lw*k,solid_capstyle='butt',zorder=1)
def box(x,y,w,h,c='none',e='black',lw=2):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=e,lw=k*lw))
def oval(x,y,w,h,c,e='none',lw=1,a=0,alpha=None):
    p=Ellipse((x,y),w,h,angle=a,fc=c,ec=e,lw=k*lw,alpha=alpha)
    ax.add_patch(p)
    return p
def dot(x,y,c,d=6,square=False):
    if square: box(x-d/2,y-d/2,d,d,c,'none')
    else: oval(x,y,d,d,c)
def brace(x,r,y,s):
    line([x,x,r,r],[y+13,y,y,y+13],lw=2.3)
    t((x+r)/2,y-16,s,23 if '*' in s else 15,b='*' in s)
for ch,(x,y) in zip('ABCDEFGHIJKLMNOPQRS',[(30,30),(690,30),(1335,30),(26,634),(828,634),(23,1360),(358,1360),(848,1360),(14,1916),(1140,1916),(26,2322),(1078,2322),(29,2725),(1181,2725),(28,3096),(532,3096),(1054,3096),(26,3482),(810,3482)]):
    t(x,y,ch,59,b=True)
# A：采集流程与设备
teal='#1b92aa'
for i in range(2): box(212+161*i,30,161,22,colors[i],'none')
line([212,534],[95]*2,lw=7)
stages=['初始','第6月','第12月']
for i,x in enumerate([213,373,534]):
    line([x,x],[68,121],lw=7)
    t(x,137,stages[i],19,b=True)
    line([x,x],[154,180],teal)
line([124,555],[180]*2,teal)
def arrow(x,y,v):
    line([x,x],[y,v],teal)
    line([x-5,x,x+5],[v-10,v,v-10],teal)
skin='#efdfd6'
oval(115,29,36,42,skin,'#ddcfc7')
ax.add_patch(Polygon([(108,42),(108,54),(80,66),(64,129),(76,135),(91,94),(96,145),(142,145),(146,94),(159,135),(173,129),(154,66),(123,54),(123,42)],fc=skin))
for i,(x,y,c) in enumerate([(115,24,'#d99c96'),(134,79,colors[1]),(118,127,'#da8481')]):
    oval(x,y,27,20,c,'white')
    u=np.linspace(0,6*np.pi,90)
    line(x+np.cos(u)*u*.58,y+np.sin(u)*u*.43,'#fff1be',1)
line([118,122,122,117],[32,52,99,124],colors[0],1.7)
for x,y in [(125,6),(128,41)]:line([x+4,x-2,x+2,x-4],[y,y+7,y+7,y+15],'#e8604b' if y==6 else teal,2)
for i,x in enumerate([124,325,555]):
    arrow(x,180,204)
    t(x,291,['采集样本甲','采集样本乙','评估运行效果'][i],14,b=True)
    if i<2:
        for j in [-25,0,25]:
            X=x+j
            w=[11,19][i]
            box(X-w/2,219,w,50,'#e8edef','#aaaaaa',1)
            oval(X,269,w,11,'#e8edef','#aaaaaa')
            box(X-w/2-1,211,w+2,13,['#cf510e','#754322'][i],'none')
            oval(X,211,w+2,5,['#ed6622','#915329'][i])
            box(X-w/2+2,255,w-5,13,['#e6b328','#88604c'][i],'none')
            line([X-2]*2,[225,264],'white',2)
    else:
        box(512,209,45,64,'white',dark[1],4)
        for y in range(217,270,15):
            line([516,542],[y]*2,teal)
            line([516,542],[y+4]*2,colors[1])
            box(545,y,6,6,'white',teal,1)
        oval(578,252,49,20,colors[1],a=43)
        line([548,592],[249,233],dark[1],6)
        line([558,579],[235,257],'white',2)
line([325,528],[313]*2,teal)
for i,x in enumerate([124,325,528]):
    arrow(x,303 if i<2 else 312,330)
    if i==1:
        ax.add_patch(Polygon([(x-48,398),(x-40,339),(x+16,336),(x+65,352),(x+63,430),(x+40,446),(x-48,432)],fc='#a1a2a3',ec='#333333'))
        box(x-36,342,46,34,'#e3f1f5','#333333',4)
        box(x-60,381,103,58,'#555557','#222222')
    else:
        box(x-62,353,59,83,'#888b90','#484b50')
        for j in range(4):
            box(x-61,356+j*20,56,15,'#c1c5ca','#555555',1)
            box(x-60,359+j*20,25,10,'#4f535a','none')
            box(x-55,361+j*20,12,4,'#78a6df','none')
        box(x-14,369,77,68,'#404146','#555555')
        box(x+16,365,43,69,'#ebebeb','#b7b7b7')
        box(x-11,390,20,32,'#666666','#dddddd',2)
        dot(x-1,403,'#dddddd',12)
    t(x,460,['指标甲分析','系统特征分析','指标甲分析'][i],14,b=True)
    arrow(x,472,498)
    for side,c in [(-1,'#f06d60'),(1,'#79b866')]:
        for j in range(16):
            X=x+side*39+rng.uniform(-27,27)
            Y=rng.uniform(506,557)
            if i==1: oval(X,Y,10,3,c,a=rng.uniform(0,180))
            else:
                a=np.linspace(0,2*np.pi,7)
                if j%2: line(X+5*np.cos(a),Y+5*np.sin(a),c,1.3)
                else: dot(X,Y,c,6)
    t(x,532,'→',19,c='#89aeda')
    t(x,584,'差异系统特征\n及功能' if i==1 else '差异指标\n组合',14,b=True)
# 通用坐标和阶段
def axes(x,y,r,v,lo,hi,n,title,xs,fs=16,offset=62):
    line([x,x,r],[y,v,v],lw=2.5)
    for value in np.linspace(lo,hi,n):
        yy=v-(value-lo)/(hi-lo)*(v-y)
        line([x-10,x],[yy]*2,lw=2.2)
        t(x-13,yy,f'{value:.3f}' if hi<1 else f'{value:.1f}' if hi==1.5 else str(round(value)),fs,'right',b=True)
    t(x-offset,(y+v)/2,title,fs+2,rot=90,b=True)
    for j,X in enumerate(xs):
        line([X,X],[v,v+10],lw=2.2)
        s=('甲乙'[j//3]+'组' if len(xs)>3 else '')+stages[j%3]
        t(X-8,v+15+len(s)*fs*.36,s,fs,rot=45,b=True)
for x,y,r,xs,hi,n,lab,rows,br in [
 (758,161,962,[799,859,920],1.5,4,'事件频率（月均）',[(262,262,285),(262,282,289),(262,295,303),(262,289,345),(262,329,329),(262,364,364),(262,367,419),(262,398,404),(262,329,445),(262,465,465)],[(189,'***'),(232,'**')]),
 (1056,156,1262,[1097,1158,1220],25,6,'综合评分',[(205,205,230),(205,255,292),(255,279,292),(292,316,341),(304,329,329),(317,453,453),(329,329,329),(329,341,341),(341,341,341)],[(130,'**'),(174,'*')])]:
    axes(x,y,r,465,0,hi,n,lab,xs,18,61)
    for row in rows:line(xs,row,lw=2.5)
    for row in rows:
        for j,Y in enumerate(row): dot(xs[j],Y,colors[j] if x>800 or j<2 else dark[j-1],10.5)
    for j,(Y,s) in enumerate(br):brace(xs[0],xs[2-j],Y,s)
def bars(xs,v,top,err,pts):
    for j,(X,Y,U,V) in enumerate(zip(xs,top,err,pts)):
        c=dark[j%3]
        box(X-22,Y,44,v-Y,colors[j%3],'none')
        line([X]*2,[U,2*Y-U],c,1.5)
        for yy in [U,2*Y-U]:line([X-11,X+11],[yy]*2,c,1.5)
        for i,yy in enumerate(V): dot(X+(i%5-2)*9 if yy>=v-6 else X+rng.uniform(-4,4),yy,c,9 if v<500 else 6,j>=3)
xs=[1466,1534,1601]
axes(1421,130,1648,468,0,3,4,'特征编号 09\n相对丰度',xs,20,62)
bars(xs,468,[457,375,436],[428,268,391],[[466]*5+[368],[466]*5+[433,357,309,274,220,203],[466]*5+[455,409,352,354,433]])
brace(1466,1601,135,'*');brace(1466,1534,169,'*')
# D、E 判别得分，宽度按原图刻度换算
def ranks(x,y,step,scale,ends,split,j,legend):
    for i,col in enumerate([0,j]):
        X=legend+130*i
        box(X,634,46,16,colors[col],'black',2.4)
        t(X+58,640,stages[col],24,'left')
    for i,end in enumerate(ends):
        Y=y+i*step
        pos=i<split
        box(min(x,end),Y-step*.4,abs(x-end),step*.8,colors[j if pos else 0],'black',2.5)
        label=['类别','分组','特征'][i%3]+f'编号 {i+1:02d}'+['',' · 子项',' · 未分类',' · 分支Ⅱ',' · 细分项'][i%5]
        t(x-10 if pos else x+10,Y,label,18 if j==1 else 16,'right' if pos else 'left')
        if j==1 and i==8:box(x-203,Y-15,198,30,'none',colors[0],4)
    Y=1193 if j==1 else 1200
    for i in range(-3,5):
        X=x+scale*i
        line([X,X],[Y,Y+8]);t(X,Y+26,str(i),24)
    t(x+35,1252,'判别得分（常用对数）',23)
ranks(417,701,25.9,87.6,[807,807,787,752,752,747,747,738,731,721,718,712,694,154,147,145,127,118,108],13,1,82)
ranks(1181,696.5,22.92,83,[1530,1495,1476,1476,1470,1469,1465,1458,1455,1442,1441,1440,1440,1437,932,932,930,923,913,910,907,895],14,2,871)
# F、K、L、O、P 箱线统计量自上而下为上限、上四分位数、中位数、下四分位数、下限
def boxes(xs,stats,w=41):
    for j,(X,(u,a,m,b,v)) in enumerate(zip(xs,stats)):
        c=dark[j%3]
        line([X,X],[u,v],c)
        for yy in [u,v]:line([X-w/4,X+w/4],[yy]*2,c)
        box(X-w/2,a,w,b-a,colors[j%3],c,2)
        line([X-w/2,X+w/2],[m]*2,c)
        for yy in [u,v,a,b,m,*rng.uniform(a,b,5 if len(xs)<4 else 1),rng.uniform(b,v)]:
            dot(X+rng.uniform(-w*.25,w*.25) if a<=yy<=b else X,yy,c,5.5,j>=3)
xs=[159,216,274]
axes(120,1472,314,1761,2000,8000,4,'丰富度指数',xs,17)
boxes(xs,[(1581,1613,1630,1650,1672),(1528,1584,1627,1633,1653),(1604,1622,1643,1695,1712)],36)
brace(216,274,1499,'**')
# G 主坐标分析
t(439,1469,'置换分析  R²=0.06',23,'left',b=True);t(445,1499,'P=0.406',23,'left',b=True)
t(562,1527,'主坐标分析',16,b=True)
box(420,1548,284,262,'white','black',1.2)
for i in range(-2,3):
    x=569+i*53.5
    line([x,x],[1548,1810],'#b3b3b3' if i%2==0 else '#eeeeee',1)
    if i%2==0:t(x,1820,f'{i*.25:g}',14)
for i in range(-3,4):
    y=1677-i*34.5
    line([420,704],[y,y],'#aaaaaa' if i%2==0 else '#eeeeee',1)
    if i%2==0:t(414,y,f'{i*.125:g}',14,'right')
t(562,1839,'主坐标1（25.57%）',14);t(371,1679,'主坐标2（15.07%）',14,rot=90)
for j,(x,y,w,h,a) in enumerate([(569,1682,218,242,-18),(575,1674,300,123,-47),(562,1673,306,179,35)]):
    oval(x,y,w,h,matplotlib.colors.to_rgba(colors[j],.265),colors[j],1,a)
    dot(723,1657+19*j,colors[j],7);t(733,1657+19*j,stages[j],13,'left')
for j,pts in enumerate([[(499,1624),(502,1631),(535,1721),(554,1713),(564,1699),(571,1657),(592,1711),(593,1728),(593,1743),(609,1683),(648,1591)],[(496,1618),(511,1660),(545,1675),(540,1689),(551,1698),(548,1723),(577,1701),(584,1739),(633,1620),(651,1580)],[(483,1608),(490,1610),(496,1617),(545,1691),(557,1722),(562,1724),(574,1735),(593,1678),(617,1705),(627,1650),(638,1662)]]):
    for X,Y in pts:dot(X,Y,colors[j],5.5)
# H 富集气泡
t(1320,1343,'功能模块富集散点图',25,b=True)
box(1157,1382,326,440,'none','#666666',1)
for i,(X,d) in enumerate(zip([1436,1436,1435,1430,1405,1396,1389,1387,1386,1386,1385,1370,1363,1359,1351,1334,1290,1282,1228,1204],[8,8,12,9,25,9,36,8,15,29,10,21,13,9,14,10,10,12,12,11])):
    Y=1412+20*i
    t(1152,Y,f'模块 {i+1:05d} ｜ '+['信号识别与修复','分量降解','基础转换','复合系统转换','通道运输','特征转换','多环境下的系统功能变化','分量合成','群组通信','基础分量合成'][i%10],11.8,'right')
    line([1154,1157],[Y,Y],lw=1)
    oval(X,Y,d,d*1.08,colors[1],colors[1])
box(963,1500,198,23,'none',colors[0],4)
for i in range(3):
    t(1169+116*i,1833,f'{.17+.01*i:.2f}',12)
    dot(1512,1512+29*i,'#191919',13+8*i);t(1537,1512+29*i,str(3000*(i+1)),14,'left')
t(1320,1862,'富集因子',18,b=True);t(827,1602,'功能通路',18,rot=90,b=True)
t(1494,1484,'特征数量',14,'left',b=True);t(1494,1607,'P 值',14,'left',b=True)
box(1495,1625,17,98,colors[1],'none');t(1517,1675,'< 0.0001',15,'left')

# I、M 得分分布
def score(j,X,Y,groups,xx,yy,values):
    xc,yc=X+145,Y+130
    t(xc,Y-21,'正交投影得分',10,b=True)
    frame=Rectangle((X,Y),290,260,fc='white',ec='black',lw=k)
    ax.add_patch(frame)
    for n,dx in enumerate(xx):
        pos=xc+dx*136/max(xx)
        line([pos]*2,[Y,Y+260],'#b5b5b5' if dx else 'black',1)
        t(pos,Y+275,str(dx),8)
    for dy in yy:
        pos=yc-dy*121/max(yy)
        line([X,X+290],[pos]*2,'#b5b5b5' if dy else 'black',1)
        t(X-15,pos,str(dy),8,rot=90)
    oval(xc,yc,269,240,'none','black',1.2)
    for z,(g,u,v,w,h,a) in enumerate(groups):
        p=oval(xc+u,yc+v,w,h,'none',colors[g],1.1,a)
        p.set_clip_path(frame)
        for _ in range(11):
            angle=rng.uniform(0,2*np.pi)
            radius=np.sqrt(rng.random())*.9
            dx=w*.5*radius*np.cos(angle)
            dy=h*.5*radius*np.sin(angle)
            theta=np.deg2rad(a)
            x=xc+u+dx*np.cos(theta)-dy*np.sin(theta)
            y=yc+v+dx*np.sin(theta)+dy*np.cos(theta)
            if Y+2<y<Y+258:dot(x,y,colors[g],3.6,True)
        box(X+6,Y+5+z*26,8,26,colors[g],'none')
        t(X+16,Y+18+z*26,stages[g],6,'left',c=colors[g])
    t(X-34,yc,'正交轴',8,rot=90)
    for dx,name,value in zip([-13,29,87,145,202,246,274],['拟合甲','拟合乙','预测值','主轴','误差','分量','正交'],values):
        t(X+dx,Y+291,name+'\n'+value,8.3)
for j,(groups,mx,my,vals) in enumerate([
 ([(0,47,0,56,216,3),(1,-47,0,61,230,-3)],200,150,['0.195','0.943','0.508','10%','0.128','1','1']),
 ([(0,46,0,91,186,6),(2,-46,0,47,254,-2)],200,200,['0.225','0.912','0.481','10%','0.159','1','1']),
 ([(1,45,0,145,75,-48),(2,-45,0,64,290,-6)],200,150,['0.269','0.864','0.449','13%','0.199','1','1']),
 ([(0,46,0,64,236,1),(1,-46,0,100,210,-3)],30,40,['0.212','0.887','0.238','7%','0.181','1','1']),
 ([(0,47,0,55,243,4),(2,-47,0,70,203,-6)],40,40,['0.229','0.934','0.595','9%','0.138','1','1']),
 ([(1,44,0,100,158,-5),(2,-45,0,79,286,2)],30,40,['0.258','0.872','0.373','7%','0.193','1','1'])]):
    score(j,[76,428,781][j%3],1940 if j<3 else 2751,groups,range(-mx,mx+1,100 if mx>=100 else 10 if mx==30 else 20),range(-my,my+1,50 if my==150 else 100 if my==200 else 20),vals)
# J、N 两集合及交集
for x,y,r,R,q,vals in [(1326,2070,131,1498,116,[437,89,323]),(1319,2884,131,1459,108,[278,92,159])]:
    left=oval(x,y,2*r,2*r,colors[1],'white')
    oval(R,y,2*q,2*q,colors[0],'white')
    p=oval(R,y,2*q,2*q,'#dbca90' if isinstance(colors[0],str) and colors[0]=='#ecb66d' else np.mean([matplotlib.colors.to_rgb(c) for c in colors[:2]],axis=0),'white')
    p.set_clip_path(left)
    oval(x,y,2*r,2*r,'none','white')
    for X,n in zip([x-47,(x+r+R-q)/2,R+42],vals):t(X,y,n,21)
    t(x-62,y+98,'初始与第12月',18,b=True);t(R+56,y+83,'初始与第6月',18,b=True)
# K、L、O、P、Q
for left,top,right,bottom,lo,hi,n,title,xs,stats,tests in [
(105,2378,320,2592,0,400,5,'指标甲（样本乙）',[148,212,277],[(2390,2404,2432,2478,2572),(2441,2517,2543,2558,2575),(2419,2525,2544,2566,2591)],[(0,1,2364,'**'),(0,2,2333,'**')]),
(420,2367,641,2587,0,20,5,'指标乙（样本乙）',[464,530,597],[(2391,2404,2430,2472,2546),(2456,2496,2511,2528,2559),(2440,2459,2499,2512,2550)],[(0,1,2365,'**'),(0,2,2319,'无显著差异')]),
(748,2373,964,2587,0,800,5,'指标丙（样本乙）',[791,855,920],[(2432,2526,2540,2552,2566),(2543,2547,2550,2554,2573),(2462,2538,2549,2577,2587)],[(0,1,2395,'不显著'),(0,2,2357,'*')]),
(1160,2367,1594,2582,0,400,5,'指标甲（样本乙）',[1205,1274,1342,1410,1479,1547],[(2379,2387,2399,2438,2446),(2431,2487,2539,2552,2565),(2408,2489,2519,2553,2576),(2416,2420,2468,2532,2563),(2505,2509,2512,2551,2566),(2471,2504,2547,2569,2582)],[(0,1,2357,'***'),(0,2,2321,'*'),(3,4,2356,'不显著'),(3,5,2319,'不显著')]),
(175,3152,382,3359,.014,.026,7,'指标甲（样本甲）',[217,278,340],[(3210,3270,3292,3301,3321),(3194,3247,3254,3286,3292),(3188,3265,3273,3277,3304)],[(0,1,3155,'0.0519'),(0,2,3121,'**')]),
(596,3147,1020,3358,.014,.026,7,'指标甲（样本甲）',[641,707,774,841,907,974],[(3206,3253,3288,3308,3320),(3243,3250,3264,3285,3291),(3184,3209,3265,3272,3280),(3267,3274,3294,3299,3301),(3190,3203,3247,3283,3289),(3261,3267,3275,3287,3302)],[(0,1,3154,'不显著'),(0,2,3117,'*'),(3,4,3157,'不显著'),(3,5,3117,'不显著')]),
(1156,3139,1588,3354,0,3,4,'特征编号 09\n相对丰度',[1201,1269,1337,1405,1473,1541],[],[(0,1,3162,'**'),(0,2,3126,'*'),(3,4,3161,'不显著'),(3,5,3124,'不显著')])]:
    axes(left,top,right,bottom,lo,hi,n,title,xs,15,69 if hi<1 else 54)
    if stats:boxes(xs,stats,42)
    else:bars(xs,bottom,[3352,3251,3332,3341,3351,3337],[3351,3189,3302,3312,3339,3306],[[3353]*5,[3253,3230,3283,3353,3197,3186],[3353]*3+[3280,3317,3332],[3353]*4+[3291],[3353]*5+[3332],[3353]*4+[3281]])
    for a,b,y,s in tests:brace(xs[a],xs[b],y,s)
# R、S 回归及图中统计注释
for x,y,v,zero,dy,step,low,high,lab,stat,fit,pts in [
(125,3512,3769,3683,42.8,100,-2,4,'指标甲变化量（样本乙）','R²=0.5516\nP=0.0088',[3665,3549],[(0,3728),(26,3677),(33,3650),(41,3586),(85,3569),(87,3648),(128,3606),(131,3589),(172,3583),(257,3558),(257,3572)]),
(490,3561,3742,3682,30.2,.002,-2,4,'指标甲变化量（样本甲）','R²=0.1072\nP=0.3257',[3644,3677],[(0,3592),(28,3689),(36,3665),(44,3608),(90,3664),(92,3667),(136,3657),(137,3720),(182,3643),(271,3658),(271,3677)]),
(908,3512,3769,3683,42.8,100,-2,4,'指标甲变化量（样本乙）','R²=0.5806\nP=0.0064',[3671,3534],[(0,3728),(26,3648),(34,3612),(41,3705),(85,3552),(88,3594),(129,3628),(131,3590),(172,3576),(257,3534),(257,3560)]),
(1284,3533,3713,3683,30,.001,-1,5,'指标甲变化量（样本甲）','R²=0.1285\nP=0.2790',[3662,3621],[(0,3626),(27,3671),(35,3699),(43,3685),(89,3641),(92,3675),(135,3614),(138,3557),(181,3651),(270,3624),(270,3646)])]:
    big=step>1
    width=257 if big else 270
    c=colors[2] if big else '#fe8c2e'
    line([x,x],[y,v])
    line([x,x+width],[zero]*2)
    for i in range(low,high+1):
        Y=zero-i*dy
        line([x-8,x],[Y,Y]);t(x-11,Y,str(i*step) if big else f'{i*step:.3f}',15 if big else 12,'right',b=True)
    for i in range(1,21):
        X=x+width*i/20
        line([X,X],[zero,zero+(9 if i%10==0 else 5)])
        if i%10==0:t(X,zero+21,f'{i/20:.1f}',15 if big else 13,b=True)
    t(x+width*.56,zero+(48 if big else 40),'事件频率降低幅度',17 if big else 14,b=True)
    t(x-(61 if big else 60),(y+v)/2,lab,17 if big else 14,rot=90,b=True)
    t(x+16,y-(17 if big and x==125 else -12),stat,17 if big else 14,'left')
    line([x,x+width],fit,c,2.6)
    for dx,Y in pts:dot(x+dx,Y,c,10.5 if big else 6.5)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


