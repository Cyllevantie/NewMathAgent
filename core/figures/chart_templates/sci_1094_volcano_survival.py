# -*- coding: utf-8 -*-
import os,sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle,Rectangle,Polygon,FancyArrowPatch,FancyBboxPatch,Arc
_HERE=Path(__file__).resolve()
for _cand in (_HERE.parents[2]/"nma_runtime",_HERE.parents[3]):
    if (_cand/"core"/"figures"/"plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0,str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"]=False
plt.rcParams["svg.fonttype"]="none"
plt.rcParams["mathtext.fontset"]="stix"
colors=['#ff2600','#b37a3c','#103bff','#aaaaaa','#470653','#4768b1','#d85448','#eaab49','#267aed','#ca3831','#ffb937','#209c03','#b5d3f4','#ffee77','#f18a41','#af2020']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
cm=plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "viridis")
red,och,blue,grey,purple,cold,hot,gold,*_=colors
rng=np.random.default_rng(8623)
W,H=2171,2532
fig=plt.figure(figsize=(W/144,H/144))
a=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.axis("off")
def t(x,y,s,f=20,h='center',r=0,c='k',b=False):
    a.text(x,y,s,fontsize=f/2,ha=h,va="center",rotation=r,color=c,weight="bold" if b else "normal",zorder=12)
def line(x,y,X,Y,c='k',w=2,z=5):
    a.plot([x,X],[y,Y],color=c,lw=w/2,zorder=z)
def box(x,y,w,h,c,edge='#555',lw=2):
    a.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw/2,zorder=3))
def dot(x,y,r,c,e='none',w=1):
    a.add_patch(Circle((x,y),r,fc=c,ec=e,lw=w/2,zorder=4))
def poly(pts,c,e='#555'):
    a.add_patch(Polygon(pts,fc=c,ec=e,lw=1.2,zorder=5))
def arrow(x,y,X,Y):
    a.add_patch(FancyArrowPatch((x,y),(X,Y),arrowstyle='Simple,head_width=6,head_length=8,tail_width=1.2',mutation_scale=1,color='k',lw=0,zorder=6))
def bracket(x,X,y,d=30):
    line(x,y,X,y);line(x,y,x,y+d);line(X,y,X,y+d)
for s,x,y in zip('abcdefghijklm',[14,1464,14,753,1464,10,1181,15,1185,10,15,766,1505],[12,12,460,460,460,1008,1008,1521,1521,1987,2310,1987,1987]):
    t(x,y,s,32,b=True)
# 抽象数据流
def ring(x,y,i,mode):
    R=[30,30,36,41][mode]
    edge=['#9c9da8','#555fa1','#aecced','#aecced'][mode]
    dot(x,y,R,'white' if mode<2 else '#edf5ff',edge,4 if not mode else 2)
    if mode==1:
        for q in np.arange(8)*np.pi/4:
            dot(x+37*np.cos(q),y+37*np.sin(q),4,cold)
        dot(x,y,26,'none',edge,2)
    if mode>=2:
        dot(x+3,y+5,R*.61,'#cfe2f7')
        for q in np.arange(10)*.62:
            dot(x+R*.8*np.cos(q),y+R*.8*np.sin(q),2,'#cfe2f7')
    if i is not None:
        c=colors[8+i];d=R if not mode else R*.62
        a.add_patch(Arc((x,y),2*d,2*d,theta1=260,theta2=350,color=c,lw=2,zorder=5))
        poly([(x+d,y+2),(x+d-8,y-11),(x+d+4,y-15)],c,c)
def device(x,y):
    poly([(x-70,y-48),(x-49,y-57),(x-49,y+60),(x-70,y+46)],'#bbb')
    box(x-50,y-56,90,114,'#dedfe0')
    box(x-18,y-65,67,53,'#535456')
    box(x-8,y-60,49,40,'#def1f6')
    box(x-45,y-15,116,71,'#515153')
    line(x-42,y-8,x+69,y-8,'#393939',1)
    for k in range(8):line(x-68,y+26+k*2,x-54,y+32+k*2,'#777',1)
def data(x,y,s=1):
    for k in range(3):
        u=x-20*s+k*6*s;v=y-20*s-k*5*s
        box(u,v,42*s,39*s,['#fbddd4','#f1cebf','#ece7e4'][k],'#c6b7ae',1)
    for k in range(3):line(x-1*s,y+(-20+9*k)*s,x+24*s,y+(-20+9*k)*s,'#bb8178',2)
    line(x-65*s,y-40*s,x-25*s,y-16*s,'#a3b3b9',6)
    line(x-47*s,y-29*s,x-31*s,y-20*s,'#207b87',6)
for k in range(4):
    for x,y,step,m in [(50,127,89,0),(311,134,78,1),(555,150,79,2)]:
        ring(x+k%2*step,y+k//2*step,k,m)
for x,X in [(184,264),(425,504),(667,746),(901,981),(1178,1257)]:arrow(x,175,X,175)
data(837,180,1.6)
for k in range(4):ring(1045+k%2*79,130+k//2*98,k,2)
for x,y in [(1031,162),(1101,154),(1078,214)]:
    dot(x,y,36,'#f9dabb','#e5a17f');dot(x,y,16,'#f0b996')
device(1337,174)
for x,s in [(98,'原始数据集\n（四类）'),(346,'编码数据集\n（四类）'),(594,'数据映射\n目标系统\n编号 92'),(841,'将编码数据导入\n目标系统'),(1089,'汇总\n输出'),(1334,'分析')]:t(x,305+s.count('\n')*12,s)
for x,i,s in [(785,None,'基础单元\n编号 92'),(1041,None,'接入模块一和模块二\n编号 92'),(1314,0,'加入优选特征\n更新后的系统\n编号 92')]:
    ring(x,533,i,3)
    if x>800:
        for u,v in [(-30,8),(-7,-25),(15,-27),(3,35)]:dot(x+u,533+v,5,'#ac3934')
    t(x,596+s.count('\n')*12,s)
for x,X,s in [(833,987,'+ 模块一'),(1087,1235,'+ 特征')]:
    arrow(x,520,X,520);t((x+X)/2,498,s)
t(910,543,'+ 模块二')
def timeline(x,X,y,marks,labels):
    line(x,y-16,x,y+16);line(X,y-16,X,y+16);arrow(x,y,X,y)
    for u in marks:poly([(u-7,y+11),(u+7,y+11),(u,y-11)],'white','k')
    for u,l in zip([x]+marks+[X],labels):t(u,y+36,l)
timeline(819,1390,889,[1066,1151,1237,1320],['节点 0',19,26,33,40,47])
bracket(1063,1321,778,42)
data(837,834);data(1210,834)
t(824,730,'数据 01\n输入系统\n（起点）');t(1192,730,'数据 02 至 05\n按阶段导入系统\n（更新）')
# 分段编码图
def block(x,y,w,s,c,tip=False):
    if tip:poly([(x,y),(x+w-44,y),(x+w-44,y-18),(x+w,y+18),(x+w-44,y+54),(x+w-44,y+36),(x,y+36)],c)
    else:box(x,y,w,36,c)
    t(x+w/2-(10 if tip else 0),y+18,s,18)
box(21,1031,1088,76,'#fafafa','k',1)
t(73,1070,'目标');t(150,1072,'筛选评分最高的 35 项指标\n（长度不超过 1 千位）',20,'left')
t(760,1078,'+ 对照')
for j,(x,y,c) in enumerate([(845,1054,purple),(943,1054,'#00bce2'),(1040,1054,'#d8bd00'),(887,1093,'#21ad43'),(995,1093,'#ae0000')]):t(x,y,'信号'+str(j+1),19,c=c)
for x,w,s,c,tip in [(25,114,'起点','#e8e8e8',1),(143,187,'选择模块','#e8a09e',0),(349,110,'入口','#eee',1),(462,261,'编码区域','#f3b9f5',0),(723,34,'','#3484c5',0),(757,33,'','#beebee',0),(790,159,'终端','#b0d57b',0)]:block(x,1134,w,s,c,tip)
for x,X in [(474,510),(745,708)]:line(x,1111,X,1134)
for x,X in [(735,720),(768,782)]:line(x,1170,x,1186);line(x,1186,X,1192)
t(715,1206,'指标\n编码',20,'right');t(791,1206,'四位\n随机编码',20,'left')
for x,s in [(108,'数据集 01'),(384,'数据集 02'),(662,'汇总输出')]:t(x,1286,s)
data(89,1362);data(395,1359)
bracket(531,789,1312)
for x in [595,735]:
    for r,c in [(32,'#ecd8d8'),(28,'#c47470'),(23,'#e8aaa2'),(12,'#93797d')]:dot(x,1352,r,c)
    arrow(x,1446,x,1397)
arrow(805,1351,864,1351);device(1011,1339);t(1013,1434,'分析')
line(78,1423,735,1423);line(78,1402,78,1443)
poly([(395,1443),(408,1443),(401,1403)],'white','k')
for x,s in zip([78,401,595,735],['节点 -36',0,3,6]):t(x,1466,s)
for y in (2043,2200):
    t(40,y-48,'组合方案一' if y==2043 else '组合方案二（停用）',21,'left')
    block(1,y,69,'首','#eee',True)
    x=72
    for j,(w,s,c) in enumerate(zip([62,145,59,66,58,141,85],['标记','模块一','连接','筛选','接口','特征 01','终端'],['#a4d4dc','#f9c0bc','#ccd3f3','#f6d7f5','#def4f8','#fafbdd','#d3ebb9'])):
        block(x,y,w,s,c);x+=w
t(124,2020,'输入信号');line(76,2034,76,2043)
line(141,2079,78,2091);line(279,2079,565,2091)
for j,(x,X) in enumerate(zip([78,214,327,406,486],[214,327,406,486,565])):block(x,2091,X-x,'单元 '+str(j+1),['#e99fa0','#de6b69','#d95354','#d34e4c','#ca3834'][j])
t(433,2180,'终止标记');line(479,2192,479,2201);dot(479,2218,14,'#c83434','k');t(479,2218,'停',13,c='white')
timeline(99,676,2468,[240,332,429],['节点 0',8,15,22,50])
bracket(240,431,2410,17);data(111,2444,.68);data(347,2444,.68)
t(104,2362,'数据 01\n输入系统\n（起点）');t(418,2362,'数据 02 至 04\n按阶段导入系统\n（更新）')
# 折线图和阶梯图，点位为图形估读
def chart(x,y,X,Y,m,n,dx,dy,yl='输出量（单位³）',xl='启动后经过的时间（天）'):
    line(x,y,x,Y,'k',1.3);line(x,Y,X,Y,'k',1.3)
    for i in range(0,m+1,dx):
        u=x+i*(X-x)/m;line(u,Y,u,Y+12,'k',1);t(u,Y+34,i)
    for i in range(0,n+1,dy):
        v=Y-i*(Y-y)/n;line(x-11,v,x,v,'k',1);t(x-23,v,f'{i:,}',20,'right')
    t(x-93,(y+Y)/2,yl,20,r=90);t((x+X)/2,Y+73,xl)
    return lambda u,v:(x+np.array(u)*(X-x)/m,Y-np.array(v)*(Y-y)/n)
def series(fn,x,rows,lx,ly,names,filled=False):
    for j,(v,e,c,m) in enumerate(rows):
        u,w=fn(x,v);d=fn(0,0)[1]-fn(0,e)[1]
        a.errorbar(u,w,yerr=d,color=c,lw=1.2,marker=m,ms=6.7,mew=1.2,mfc=c if filled else 'none',capsize=3.5,zorder=10-j)
        yy=ly+32*j
        line(lx,yy,lx+40,yy,c,2.3)
        a.plot(lx+20,yy,m,ms=6,color=c,mfc=c if filled else 'none',mew=1.2,zorder=7)
        t(lx+56,yy+1,names[j],20,'left')
def stats(x,y,ls):
    for j,(off,d,s) in enumerate(ls):
        X=x+j*33;line(X,y+off,X,y+off+d,'k',1.3);t(X+13,y+off+d/2,s,16,r=270)
fn=chart(1568,51,2068,357,25,150,5,50)
series(fn,[0,6.7,7.6,9.5,11.5,15.3,17.2,20],[([0,4,9,17,39,66,73,99],[2,3,2,6,5,12,9,24],'k','o'),([0,4,8,19,37,70,94,101],[2,3,3,9,11,28,27,31],och,'s'),([0,4,6,15,26,48,50,65],[1,2,4,3,5,5,7,8],red,'^')],1587,11,['基准','方案一','方案二'],True)
stats(1730,2,[(0,41,'无差异'),(42,34,'**'),(0,78,'*')]);arrow(1701,295,1701,336)
fn=chart(1567,513,2159,893,50,1200,10,400)
series(fn,[0,19,21,23,28,30,35,37,42,44,47],[([0,50,75,99,210,230,500,626,738,844,980],[8,10,12,15,32,29,30,68,67,71,137],'k','o'),([0,50,62,84,170,225,417,651,768,875,975],[8,8,10,17,23,50,47,106,187,171,192],och,'s'),([0,50,62,78,118,153,255,320,390,461,575],[8,10,12,14,15,20,18,12,15,26,49],red,'^'),([0,51,70,83,140,161,280,260,320,320,464],[8,10,10,8,15,19,22,13,27,30,40],blue,'v')],1577,522,['仅基准','对照组','指标 02','指标 01'])
for u,v in [(1792,860),(1873,820),(1945,747),(2037,622)]:arrow(u,v-34,u,v)
stats(1758,520,[(0,40,'无差异'),(37,40,'****'),(35,68,'****'),(68,36,'**')])
fn=chart(876,2046,1436,2442,30,600,10,200)
series(fn,[0,8,11,14,17,20,23,26],[([0,8,23,72,92,165,177,462],[3,6,7,9,13,34,24,54],grey,'o'),([0,13,37,74,106,161,175,346],[4,6,9,12,20,18,26,63],'k','v'),([0,9,6,14,28,32,55,53],[3,4,4,5,6,6,16,15],red,'^')],917,1987,['仅基准','指标 01（停用）','指标 01（增强）'])
for u,v in [(1026,2405),(1157,2356),(1283,2292)]:arrow(u,v-39,u,v)
stats(1140,1979,[(0,40,'无差异'),(37,36,'****'),(0,73,'****')])
fn=chart(1576,2049,2122,2445,50,110,10,50,'状态维持概率（%）')
for i in range(111):
    if i%5==0:line(1569,fn(0,i)[1],1576,fn(0,i)[1],'k',1)
for j,(u,v,c,name) in enumerate([([0,29,30],[100,50,0],grey,'仅基准'),([0,27,28,29,30,31],[100,71,43,29,14,0],'k','指标 01（停用）'),([0,50],[100,100],red,'指标 01（增强）')]):
    a.step(*fn(u,v),where='post',color=c,lw=1.2,zorder=8-j)
    line(1621,1988+34*j,1660,1988+34*j,c);t(1674,1988+34*j,name,20,'left')
stats(1840,1985,[(0,38,'无差异'),(36,37,'****'),(0,74,'***')])
# 评分分布
line(114,465,114,893,'k',1.3);line(114,893,691,893,'k',1.3)
for j in range(5):
    y=857-98*j;line(102,y,114,y,'k',1);t(91,y,('%0.1f'%(j*2.5)) if j else '0',20,'right')
for j in [0,5]:
    x=291+j*44;line(x,893,x,905,'k',1);t(x,925,j)
t(402,966,'指标评分');t(18,666,r'$-\log_{10}$（校正后概率）',20,r=90)
x=np.linspace(138,470,980)
y=np.interp(x,[138,350,370,396,420,438,458,470],[857,856,852,831,805,775,730,697])
a.scatter(x,y+rng.normal(0,.7,len(y)),s=13,c=cm(.03+.94*np.exp(-((x-315)/40)**2)),lw=0)
for x,y in [(474,696),(479,675),(484,662),(488,649),(492,642),(495,635),(504,603),(511,581),(518,561),(523,558)]:
    a.scatter(rng.normal(x,1.2,14),rng.normal(y,1.3,14),s=9,color=purple,lw=0)
for j,(x,y,X,Y) in enumerate([(518,561,461,492),(523,558,548,495),(523,558,550,541),(511,581,477,549),(511,581,538,583),(504,603,361,550),(504,603,301,582),(494,635,475,628),(495,633,536,622),(494,639,524,662)]):
    line(x,y,X,Y,'#333',2.5)
    t(X+(5 if X>x else -5),Y-(13 if j==1 else 0),f'指标 {j+1:02}',19,'left' if X>x else 'right')
a.plot([115,689],[778,778],'k:',lw=1.4)
for u in rng.normal(353,100,1160):
    if 220<u<687:line(u,879,u,893,(0,0,0,.2),4,3)
line(369,879,369,893,hot,5)
t(348,869,'第 90 百分位评分');t(577,869,'零分布评分');t(626,790,'邻近数（个）')
def scale(x,y,w,h,n,vertical=False):
    for i in range(n):box(x if vertical else x+i*w/n,y+i*h/n if vertical else y,w if vertical else w/n+.3,h/n+.3 if vertical else h,cm(1-i/n if vertical else i/n),'none',0)
scale(586,798,17,60,50,True)
for j,s in enumerate(['12,000','8,000','4,000']):t(615,810+j*18,s,17,'left')
# 火山图
line(1252,1024,1252,1408,'k',1);line(1252,1408,2168,1408,'k',1)
for j in range(4):
    y=1391-j*60.5;line(1243,y,1252,y,'k',1);t(1230,y,2*j,20,'right')
    x=1602+(j-1)*223;line(x,1408,x,1417,'k',1);t(x,1434,j-1)
t(1182,1212,r'$-\log_{10}$（校正后概率）',20,r=90);t(1710,1466,r'$\log_{2}$（变化倍数）')
a.plot([1292,2125],[1270,1270],ls=(0,(3,3)),color='#333',lw=2.5)
def dots(u,v,c,e='none',s=18):
    a.scatter(u,v,s=s,c=c,edgecolors=e,lw=.5,zorder=6)
for k,(c,n) in enumerate([('#bababa',5800),(cold,1550),(hot,195),(gold,170)]):
    y=rng.uniform(0,350,n) if k!=3 else rng.uniform(205,350,n)
    sign=rng.choice([-1,1],n,p=[.58,.42] if not k else [.66,.34] if k==1 else [.12,.88] if k==2 else [0,1])
    q=rng.beta(1.3,2.2,n)
    d=y*.15+rng.uniform(0,1,n)*5+q*(146 if k==0 else 92)
    if k==0:d+=np.where(rng.random(n)<.11,rng.uniform(0,80,n)*(1-y/350),0)
    if k==2:d=y*.16+rng.exponential(17,n)
    if k==3:d=91+(y-235)*.14+rng.exponential(19,n)
    if k==0:d*=np.minimum(1,.02+y/35)
    if k in (1,2):d*=np.minimum(1,.04+y/65)
    dots(1602+sign*np.minimum(d,np.where(sign<0,200-y*.03,195)),1391-y,c,'#555' if not k or k==3 else 'none',23 if not k else 17)
u=rng.normal(1901,57,280);v=1244-(u-1900)*.65-rng.exponential(28,len(u))+22
dots(u,np.maximum(v,1052),gold,'#555')
dots([1292,1295,2057,2111],[1359,1354,1137,1164],['#bbb','#bbb',gold,gold],'#555')
t(1268,1028,'指标类型',20,'left')
for j,c in enumerate([cold,hot,gold]):
    dot(1273,1063+31*j,7,c);t(1291,1063+31*j,['对照','指标 23','指标 01'][j],20,'left')
# 断轴气泡图
line(105,1543,105,1611,'k',1.2);line(105,1621,105,1751,'k',1.2);line(105,1751,1117,1751,'k',1.2)
for y in [1615,1625]:line(97,y,114,y-10,'k',1.2)
for y,s in [(1745,'0'),(1657,'0.5')]:line(95,y,105,y,'k',1);t(83,y,s,20,'right')
t(20,1640,r'$-\log_{10}$（校正后概率）',20,r=90)
for j,x in enumerate(np.linspace(135,1102,40)):
    line(x,1751,x,1762,'k',1)
    t(x,1816,'指标 '+str(j+1).zfill(3),18,r=90)
    dot(x,[1559,1685][j] if j<2 else 1739,[24,8.6][j] if j<2 else 8-j*.025,cm([1.,.23][j]) if j<2 else purple,'#505050' if j==0 else 'none',3)
line(173,1578,198,1614,'#333',2.4)
t(177,1628,'校正后概率 < 1 × $10^{-20}$',20,'left')
t(705,1568,r'$-\log_{10}$（校正后概率）',19,'left');scale(706,1594,215,26,90)
for x,s in [(783,'0.5'),(865,'1.0')]:t(x,1641,s)
t(961,1560,'综合\n评分',20,'left')
for x,r,s in [(981,19,100),(1037,24,200)]:dot(x,1607,r,'k');t(x,1644,s)
# 双层分组散点与统计线
t(1190,1677,'观测计数（对数标准化）',20,r=90)
for j,Y in enumerate([1664,1833]):
    line(1262,Y-141,1262,Y+23,'k',1);line(1262,Y+23,2168,Y+23,'k',1)
    line(1262,Y-8,2168,Y-8,'k',2,7)
    for k in range(4):
        y=Y-38*k;line(1255,y,1262,y,'k',1);t(1243,y,k*5,20,'right')
    t(1275,Y-125,['对照指标','指标 01'][j],20,'left')
    xx=np.linspace(1283,2147,25)
    vals=([4,4,4,1.6,1.6,1.5,2.8,3,3,.6,.8,.5,.3,.4,.5,.4,.3,.3,.4,.3,.3,.3,.3,.2,.2] if not j else [.6,.6,.6,.5,1,1,.7,.7,.5,2.4,1.8,2.1,.8,.9,2.4,2,2.6,2.1,2.1,2.2,1.5,2.6,2.4,2.2,2.3])
    for k,(x,m) in enumerate(zip(xx,vals)):
        line(x,Y+23,x,Y+29,'k',1)
        c=grey if k<3 else colors[13 if k<9 else 14 if k<17 else 15]
        h=np.clip(rng.gamma(1,1+1.15*m,155),0,15+rng.random()*3)
        if k<9:h=np.minimum(h,10.3 if k>=3 else 8)
        if k<3 and not j:h=np.clip(rng.normal(6,1,140),0,8.4)
        if 6<=k<9 and not j:h=np.clip(rng.normal(4.5,1.1,156),0,7)
        u=x+rng.normal(0,.22,len(h))
        if k<9 and not j:u+=rng.normal(0,4,len(h))*np.exp(-.4*(h-(6 if k<3 else 4))**2)
        dots(u,Y-h*7.6,c,'#444',10)
        dots(x+rng.uniform(-14,14,80),Y+np.zeros(80),c,'#444',10)
        for d in [-1,1]:
            y=Y-7.6*m+d*(8+2*m+rng.uniform(0,9));line(x-15,y,x+15,y,'#999',2.5,8)
    a.plot(xx,Y-7.6*np.array(vals),'-ok',lw=2.4,ms=5,zorder=10)
for x,X,s in [(1262,1372,'初始组'),(1380,1585,'节点 0'),(1598,1872,'节点 3'),(1884,2159,'节点 6')]:
    line(x,1868,X,1868,'#333',2.5);t((x+X)/2,1888,s)
t(1727,1921,'筛选样本')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.02,facecolor="#FFFFFF")
plt.close(fig)

