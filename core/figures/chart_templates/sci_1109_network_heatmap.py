# -*- coding: utf-8 -*-
import os,sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Ellipse, FancyBboxPatch,Polygon
import numpy as np
_HERE=Path(__file__).resolve()
for _cand in (_HERE.parents[2]/"nma_runtime",_HERE.parents[3]):
    if (_cand/"core"/"figures"/"plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0,str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
base=["#000000","#ff3300","#bfbfbf","#ffb7ba","#ff0000","#003aff","#008e70","#ed2525","#e7a29f","#ffd5cd"]
cm=os.getenv('NMA_FIG_CMAP','').strip()
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette("auto"))
    base=[pal[i%len(pal)] for i in range(len(base))]
elif cm:
    base=plt.get_cmap(cm)(np.linspace(.05,.95,len(base)))
K,R,G,P,F,B,T,D,H,S=base
W='white'
fig=plt.figure(figsize=(2123/180,2142/180))
a=fig.add_axes([0,0,1,1],xlim=(0,2123),ylim=(2142,0))
a.axis('off')
rng=np.random.default_rng(8639)
def txt(x,y,s,z=23,align='center',r=0,b=False):
    a.text(x,y,str(s),fontsize=z*.4,va='center',ha=align,rotation=r,weight='bold' if b else 'normal',color='#181818' if b else 'black',linespacing=1.14)
def line(x,y,u,v,c='k',w=2.2):
    a.plot([x,u],[y,v],color=c,lw=.4*w,zorder=2)
def bar(x,y,w,h,c=W,e='k',l=2):
    a.add_patch(Rectangle((x,y),w,h,fc=c,ec=e,lw=.4*l))
def dot(x,y,c=K,d=14,e='k',l=2.5):
    a.scatter(x,y,s=(d*.4)**2,c=[c],edgecolors=e,lw=.4*l,zorder=2.4)
def sig(x,u,y,s=''):
    line(x,y,u,y,w=2.5)
    if s:txt((x+u)/2+(10 if y in (635,663) else -6 if s=="0.0390" else 5 if s=="不显著" else 0),y-16,s,21 if y in (138,635,663) else 23)
def axis(x,y,u,v,ticks,labels,title,dx=60):
    line(x,y,x,v);line(x,v,u,v)
    for p,s in zip(ticks,labels):
        line(x-9,p,x,p);txt(x-12,p,s,22,'right')
    if title:txt(x-dx,(v+y)/2,title,22,r=90)
def xt(x,y,s):
    line(x,y,x,y+8);txt(x,y+19,s,22)
def sample(x,y,v,width,values,err,c=G,ink=K,d=14):
    bar(x-width/2,y,width,v-y,c,l=2.4)
    line(x,y-err,x,min(v,y+err),ink)
    for h in [y-err,min(v,y+err)]:line(x-width*.28,h,x+width*.28,h,ink)
    for i,p in enumerate(values):
        dot(x+(0 if y==1792 else [0,-.29,.29][i%3])*width,p,ink,d)
def logaxis(x,y,u,v,lo,hi,title,dx):
    step=(v-y)/(hi-lo)
    axis(x,y,u,v,[v-i*step for i in range(hi-lo+1)],[f'$10^{{{i}}}$' for i in range(lo,hi+1)],title,dx)
    for i in range(hi-lo):
        for j in range(2,10):
            p=v-step*(i+np.log10(j));line(x-6,p,x,p)
for ch,(x,y) in zip('abcdefghijklmn',[(20,14),(510,14),(1020,14),(1555,14),(28,558),(350,558),(664,558),(1267,558),(1732,558),(16,1078),(905,1078),(1418,1078),(25,1591),(904,1568)]):
    txt(x,y,ch,32,b=True)
for x,y,c,s in [(123,31,K,'已恢复'),(289,31,R,'持续状态'),(194,59,W,'未触发')]:
    dot(x,y,c,13);txt(x+19,y,s,23,'left')
logaxis(119,105,462,429,4,9,'信号强度（每秒计数）',82)
for x,y,ps,e,c,ink in [(152,411,[420,402,396,414],11,G,W),(201,199,[285,265,255,306],33,G,K),(250,225,[197,225,220,240,284],55,P,R),(331,412,[409,405,418,410,418],7,G,W),(380,400,[392,400,400,396],5,G,K),(429,205,[201,215,213,241,227],30,P,R)]:
    sample(x,y,429,31,ps,e,c,ink,13)
for x,s in [(201,7),(380,46)]:xt(x,429,s)
txt(286,483,'时间（天）')
for p in [(144,256,107,'0.0291'),(144,193,138,'0.0390'),(209,258,138,'不显著'),(327,376,365,'>0.999'),(331,429,153,'0.0003'),(368,416,187,'0.0003')]:sig(*p)
# 每组中心和离散程度根据各象限的点云估读
def gradient(x,y,w,h,cmap,vertical=False):
    t=np.linspace(0,1,180)
    a.imshow(t[::-1,None] if vertical else t[None,:],extent=(x,x+w,y+h,y),aspect='auto',cmap=cm or cmap,interpolation='bilinear',zorder=1)
nums=[[42.7,'1.60',2.69,51.3],[62.6,20.8,4.76,7.68],[1.37,.19,'6.10','91.0'],[0,0,22.2,66.7],[37.9,1.54,4.05,49.4],[59.1,'24.0',4.82,5.07],[.96,.39,6.31,88.1],[9.52,1.59,25.4,60.3]]
clouds=[[(43,69,13,15,3600,.74),(119,107,19,17,4600,.56)],[(54,65,17,14,480,.78)],[(38,132,12,14,210,.6),(130,116,18,17,3000,.53)],[(80,120,26,15,9,.5)],[(48,89,11,17,4300,.73),(126,142,23,14,5600,.54)],[(62,74,20,17,1700,.54)],[(46,150,10,16,630,.52),(129,150,23,13,5000,.51)],[(55,145,19,19,57,.5)]]
for i,sets in enumerate(clouds):
    second=i>=4
    x=(1089 if second else 584)+192*(i%2)
    y=57+188*((i//2)%2)
    bar(x,y,185,185,l=1.4)
    if i%4<2:txt(x+64,y-20,['已恢复','持续状态'][i%2])
    for cx,cy,sx,sy,n,m in sets:
        xx=rng.normal(cx,sx,n);yy=rng.normal(cy,sy,n)
        mask=(xx>4)&(xx<181)&(yy>6)&(yy<181)
        a.scatter(x+xx[mask],y+yy[mask],s=.26,c=np.clip(rng.normal(m,.064,n)[mask],0,1),cmap=cm or 'jet',vmin=0,vmax=1,lw=0,zorder=1.5)
    q=79 if second else 68
    mid=115 if second else 97
    for j in range(4):
        left=6 if j%2==0 else q+3
        right=q-1 if j%2==0 else 171
        top=13 if j<2 else mid+4
        bot=mid-4 if j<2 else (172 if second else 144)
        if not second and j%2:
            a.add_patch(Polygon([(x+left,y+(10 if j==1 else 90)),(x+right,y+(10 if j==1 else 55)),(x+right,y+(52 if j==1 else 144)),(x+left,y+(87 if j==1 else 144))],fill=False,lw=.5))
        else:bar(x+left,y+top,right-left,bot-top,'none',l=1.25)
        txt(x+(8 if j%2==0 else 174),y+(25 if j<2 else (160 if second else 156)),nums[i][j],22,'left' if j%2==0 else 'right')
    for t in np.arange(4,184,6):
        line(x-2,y+t,x,y+t,w=1)
        if i%4>=2:line(x+t,y+185,x+t,y+188,w=1)
    if i%2==0:
        for yy,s in zip(([46,127,165] if second else [5,83,142]),['$10^5$','$10^4$','0']):
            txt(x-7,y+yy,s,21,'right')
        txt(x-66,y+90,'指标01\n通道乙' if second else '指标01 通道甲',22,r=90)
    elif second:txt(x+199,y+90,'区域甲' if i==5 else '区域乙',21,r=270)
    if i%4>=2:
        for t,s in zip([38,90,174],['0','$10^4$','$10^5$']):txt(x+t,448,s,21)
for x,label,lo,hi,key in [(584,'通道丙','−1,214','31,994','指标03'),(1089,'通道丁','−650','150,359','指标04')]:
    txt(x+108,490,'指标02\n'+label,22)
    gradient(x+256,476,80,14,'jet')
    txt(x+253,483,lo,20,'right');txt(x+340,483,hi,20,'left');txt(x+293,507,key,22)
logaxis(1628,105,2112,429,2,6,'标记01 阳性样本数量',79)
for j,(p,h,ys) in enumerate([(187,78,[182,168,169,154,286,281,192,218,244]),(232,30,[180,229,218,264,245,245,314,282,287]),(194,51,[165,186,187,172,245,233,322,193]),(369,23,[370,337,348,377,359,375,385]),(336,28,[321,301,297,386,345,350,419,420,408]),(418,28,[370,400,407,415]),(138,48,[108,120,130,139,149,152,301,321,120]),(343,28,[296,377,390,319,397,395,338,389,354])]):
    sample(1658+j//2*125+j%2*47,p,429,30,ys,h,P if j%2 else G,R if j%2 else K,13)
for j in range(4):
    x=1682+j*125
    txt(x,457,'指标0'+str(1+j%2))
for x,s in [(1748,'区域甲'),(1990,'区域乙')]:sig(x-103,x+103,480);txt(x,501,s)
for p in [(1659,1714,132,'0.212'),(1789,1844,132,'0.187'),(1905,1960,132,'0.981'),(1659,2026,37,'<0.0001'),(1789,2026,64,'<0.0001'),(1905,2026,95,'<0.0001'),(2038,2093,95,'<0.0001')]:sig(*p)
for j,x in enumerate([119,405]):
    axis(x,599,x+192,887,[887,791,695,599],([0,5,10,15] if j else [0,10,20,30]),'指标0'+str(j+3)+'（相对强度）',55)
    for i,(y,e,ps) in enumerate(([(735,54,[648,713,715,763,786,782]),(804,23,[761,798,820,809,822]),(808,29,[775,785,797,808,842,835]),(852,8,[843,851,855,864])] if j else [(730,23,[695,729,723,752,736]),(633,12,[616,647,644,613,638]),(821,5,[816,822,827]),(845,4,[842,846,848])])):
        sample(x+[17,42,83,150][i],y,887,15,ps,e,P if i==1 else G,R if i==1 else K,11)
    for t in (111,178):txt(x+t,874,'缺失',17)
    for k,t in enumerate([30,96,162]):
        line(x+t,887,x+t,898)
        for m,v in enumerate(['+−−','−++','−+−','−−+']):txt(x+t,916+m*28,v[k])
    sig(x+16,x+155,576,'<0.0001')
for i,s in enumerate(['指标01$^{+}$','指标02$^{+}$','区域甲','区域乙']):txt(119,916+i*28,s,21,'right')
for p in [(134,204,583),(134,160,591),(166,204,591),(204,272,789,'0.0837'),(422,491,606,'0.0106'),(422,450,635,'0.0142'),(450,491,663,'>0.9999'),(491,555,692,'0.1649')]:sig(*p)
axis(735,603,1177,887,[887,816,745,674,603],range(0,81,20),'特异响应\n占比（%）',81)
for i in range(1,5):xt(735+i*110,887,i*5)
txt(960,937,'时间（小时）')
t=np.arange(73)/4
for i,(c,name) in enumerate([(K,'指标01$^{+}$ 已恢复 区域甲'),(B,'指标02$^{+}$ 已恢复 区域甲'),(T,'指标02$^{+}$ 已恢复 区域乙'),(R,'指标01$^{+}$ 持续状态 区域甲')]):
    h=np.maximum(0,t-[.52,1.4,1.7,.1][i])
    v=[69*(1-np.exp(-h*.66))-.42*np.maximum(0,t-9),44*(1-np.exp(-h*.20)),39*(1-np.exp(-h*.20)),10*(1-np.exp(-h*.47))][i]+.75*np.sin(t*.46+i)+rng.normal(0,.14,len(t))
    a.errorbar(735+22.1*t,887-v*3.55,yerr=np.minimum(h*6,[14,14,28,16][i]),fmt='o-',color=c,ms=2.2,lw=.52,capsize=1,capthick=.45,zorder=4-i*.1)
    xx=670+302*(i//2);yy=979+35*(i%2)
    dot(xx,yy,c,13,c);txt(xx+15,yy,name,22,'left')
for x,y,u,s in [(1171,740,852,'0.891'),(1178,657,743,'0.0007'),(1212,656,855,'<0.0001')]:
    line(x,y,x,u);txt(x+(-15 if x==1171 else 16),(y+u)/2,s,21,r=90)
txt(1190,800,'0.029',21,r=90)
txt(1466,622,'标记01 阳性样本分组方案')
for x,y,s in [(1334,730,'已恢复'),(1334,843,'持续状态'),(1473,696,'区域甲'),(1473,760,'区域乙'),(1473,844,'区域甲')]:txt(x,y,s)
for x,y,u,v in [(1393,728,1428,696),(1393,733,1428,764),(1393,844,1430,844),(1515,761,1550,761),(1515,697,1548,671),(1515,697,1548,724),(1515,846,1548,820),(1515,846,1548,873)]:
    a.arrow(x,y,u-x,v-y,width=.95,head_width=10,head_length=13,length_includes_head=True,color='k')
names=['指标01$^{+}$','指标02$^{+}$','指标02$^{+}$','指标01$^{+}$','指标01$^{+}$\n指标02$^{+}$']
for i,c in enumerate([K,B,T,D,H]):
    y=[671,719,761,817,880][i]
    dot(1562,y,c,12,c,1);txt(1574,y,names[i],21,'left')
    xx=1789+214*(i//3);yy=950+35*(i%3)+(22 if i==4 else 0)
    dot(xx,yy,c,12,c,1);txt(xx+12,yy,names[i]+(' 区域甲' if i==1 else ' 区域乙' if i==2 else ''),20,'left')
axis(1798,597,2110,884,[597,701,803],[10,0,-10],'主成分2',64)
for xx,s in [(1869,-10),(1950,0),(2031,10)]:xt(xx,884,s)
txt(1945,931,'主成分1')
for xx,yy,w,h,ang,c in [(1833,661,58,142,-14,'blue'),(1947,852,44,59,-16,K),(2062,657,112,80,-17,F)]:
    a.add_patch(Ellipse((xx,yy),w,h,angle=ang,fc='none',ec=c,lw=.8))
for xs,ys,c in [([1947,1946,1950],[834,845,870],K),([1847,1856,1858],[717,713,704],'blue'),([1813,1825,1828],[609,625,618],T),([2027,2060,2077],[682,680,675],D),([2053,2062,2096],[643,658,632],H)]:dot(xs,ys,c,9,'k' if c==H else c,.8)
for j,x in enumerate([118,419]):
    txt(x+65,1096,['已恢复','持续状态'][j])
    axis(x,1107,x+282,1498,[],[],'')
    for i,s in enumerate(range(-2 if j else 0,3 if j else 4)):xt(x+(3 if j else 12)+i*(62 if j else 89),1498,s)
    txt(x+144,1548,'标准化得分')
    for i,y in enumerate([1214,1391]):
        line(x-4,y,x,y)
        xx=[[388,311],[690,434]][j][i]
        dot(xx,y,F,[[24,17],[20,15]][j][i],F,1)
        txt(xx+([10,-35][i==0] if j else [-36,-7][i]),y-(18 if j and i else 30),[[228,43],[266,41]][j][i])
for y,s in [(1214,'区域\n驻留状态'),(1391,'组合01/\n组合02')]:txt(107,y,s,22,'right')
gradient(711,1337,21,160,'rainbow_r',True)
for i,s in enumerate(['1.00','0.75','0.50','0.25','0']):txt(736,1337+40*i,s,22,'left')
txt(811,1411,'校正显著性',22,r=90)
# 火山图
axis(982,1108,1298,1500,[1482,1371,1261,1150],[0,10,20,30],'−$log_{10}$（校正概率）',64)
for i in range(-2,3):xt(1147+62*i,1500,i)
txt(1148,1553,'$log_{2}$（变化倍数）')
txt(1032,1089,'已恢复');txt(1267,1089,'持续状态')
xx=rng.normal(0,.54,1520);xx=xx[np.abs(xx)<2.32]
yy=xx**2*(.9+rng.exponential(1.45,len(xx)))
yy=np.minimum(yy,15)
for mask,c in [(np.abs(xx)<=1,K),(np.abs(xx)>1,F)]:
    a.scatter(1147+62*xx[mask],1482-11*yy[mask],s=15,c=[c],lw=0,alpha=.37,zorder=1)
for x in [1085,1209]:line(x,1109,x,1482)
line(982,1468,1292,1468)
for i,(x,y,u,v) in enumerate([(1078,1126,1042,1120),(1054,1144,1044,1158),(996,1217,1030,1205),(1038,1282,1038,1269),(1008,1303,1051,1303),(1008,1360,1041,1341),(1023,1422,1014,1376),(1043,1419,1060,1399),(1263,1156,1258,1136),(1282,1192,1254,1184),(1220,1281,1252,1260),(1231,1329,1258,1297),(1234,1337,1259,1350),(1205,1393,1165,1392),(1229,1425,1261,1381),(1235,1461,1275,1453)]):
    if i!=13:dot(x,y,'#ff9999' if not cm else P,10,'none')
    if i in (6,7,11,13,14,15):line(x,y,u+.52*(x-u),v+.34*(y-v),w=1.8)
    txt(u,v,f'项{i+1:02}',21)

# 网络边及节点
nodes=[(1634,1126,39,.81),(1630,1213,18,.24),(1418,1361,18,.07),(1419,1493,18,.25),(1504,1493,39,.8),(1555,1436,18,.89),(1692,1362,18,.89),(1715,1448,39,.84),(1756,1527,18,.85),(1776,1302,18,.81),(1829,1391,18,.02),(1859,1499,39,.89),(1903,1305,18,.13),(1924,1368,18,.86),(1933,1451,18,.78)]
from matplotlib.colors import LinearSegmentedColormap
nc=plt.get_cmap(cm) if cm else LinearSegmentedColormap.from_list("node",['#0065ff','white','#ff2222'])
for i,(x,y,d,h) in enumerate(nodes):
    if i:
        u,v=nodes[1 if 2<=i<=5 else 0][:2]
        t=np.linspace(0,1)
        a.plot(u+(x-u)*t+(1 if i%2 else -1)*np.sin(np.pi*t)*min(20,abs(x-u)*.17),v+(y-v)*t,color='#ccc',lw=1,zorder=.5)
    if i<2:a.add_patch(FancyBboxPatch((x-d/2,y-d/2),d,d,boxstyle="round,pad=0,rounding_size=5",ec=nc(h),fc=W,lw=1.5))
    else:dot(x,y,W,d,nc(h),3.7)
    u,v=[(1632,1089),(1640,1238),(1433,1384),(1431,1516),(1525,1527),(1572,1460),(1668,1387),(1695,1483),(1755,1552),(1798,1326),(1846,1416),(1863,1539),(1938,1328),(1942,1392),(1953,1476)][i]
    txt(u,v,'项14' if i==0 else f'项{i+16:02}',21,b=i==0)
gradient(2049,1135,18,169,'coolwarm',True)
for y,s,l in [(1143,'上升','1.53'),(1295,'下降','−2.1')]:
    txt(2044,y,s,20,'right');txt(2070,y,l,20,'left')
txt(2097,1219,'对数倍数',20,r=90)
a.add_patch(Polygon([(2025,1347),(2077,1347),(2077,1511),(2059,1511)],color='#dce6ed'))
txt(2085,1356,2);txt(2085,1502,1);txt(2099,1431,'连接数',20,r=90)
line(2026,1511,2077,1511,'gray',1)
txt(2026,1523,30,20);txt(2073,1523,0,20);txt(2047,1547,'节点大小',21)
# 堆叠分布
for j,x in enumerate([119,446]):
    txt(x+52,1598,['标记01$^{+}$','标记01$^{-}$'][j]);txt(x+31,1630,'对照',21)
    line(x,1615,x,2027)
    t=np.linspace(0,303,500)
    for i,y in enumerate([1698,1780,1862,1944,2027]):
        mu=[109,102,166-47*j,111,106][i]
        v=np.zeros_like(t)
        for m in rng.normal(mu,[29,28,35,25,28][i],110):
            v+=np.exp(-.5*((t-m)/rng.uniform(3,10))**2)
        v=v/v.max()*([49,50,30-4*j,49,48][i])
        c=F if i==2 else K
        if i:a.fill_between(t+x,y,y-v,color=c)
        a.plot(t+x,y-v,color=c,lw=.9)
        line(x,y,x+303,y,c)
    for k,s in enumerate(['−10³','0','10³','10⁴']):
        p=x+14+83*k
        xt(p,2027,s)
        for u in range(2,10):
            q=p+np.log10(u)*83
            if q<x+303:line(q,2027,q,2031)
    txt(x+145,2083,'通道戊 信号强度')
txt(82,1811,'归一化计数',22,r=90)
for x,y,v,s in [(760,1691,1852,'指标01$^{+}$'),(760,1860,2026,'指标02$^{+}$'),(805,1698,1925,'区域甲'),(805,1945,2026,'区域乙')]:
    line(x,y,x,v);txt(x+21,(y+v)/2,s,22,r=90)
for j,x in enumerate([1002,1672]):
    axis(x,1613,[1589,2065][j],2027,np.linspace(2027,1613,6),range(0,11,2),'指标05（相对强度）' if j==0 else '')
    txt(x+54,1596,['区域甲','区域乙'][j])
for x,y,e,ys,c in [(1042,1982,10,[1986,1980,1969,1990,2002,1990],G),(1100,1792,63,[1709,1788,1808,1856],P),(1189,1964,82,[1820,1990,1984,2003,2008,2004],G),(1336,1998,16,[1990,1975,1997,2001,2002,1998],G),(1394,1950,17,[1925,1943,1954,1950,1960],P),(1482,1994,8,[1988,1984,1993,2000,2002],G),(1541,1996,10,[1987,1998,1999,1990],S),(1728,2014,17,[1988,2024,2007,2020,2023,2023],G),(1925,2009,15,[1983,2017,2013,2013,2018,2013],G),(2002,1980,7,[1979,1973,1986,1978],P)]:
    sample(x,y,2027,34 if x<1600 else 47,ys,e,c,K if c==G else R,16)
for x in [1233,1789]:txt(x,2004 if x<1600 else 2011,'缺失',19)
sig(1042,1100,1660,'0.014');sig(1728,1925,1867,'0.989');sig(1925,2002,1909,'0.306')
for i,y in enumerate([2053,2084]):
    txt(1050,y,['指标01$^{+}$','指标02$^{+}$'][i],21,'right')
    for k in range(4):
        x=1071+147*k
        txt(x,y,'+−'[(i+k)%2]);line(x,2027,x,2034)
for j,x in enumerate([1142,1438]):
    sig(x-123,x+123,2107);txt(x,2126,['标记01$^{+}$','标记01$^{-}$'][j],21)
    txt(1767+196*j,2076,['标记01$^{+}$','标记01$^{-}$'][j]+'\n指标02$^{+}$',22)
    line(1767+196*j,2027,1767+196*j,2039)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)


