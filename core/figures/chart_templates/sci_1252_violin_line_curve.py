# -*- coding: utf-8 -*-
"""多通道时序与分布示意。曲线、区间和统计量均为参考图估读，散点为模拟值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Ellipse, Rectangle, FancyArrowPatch
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
colors = ["#2fa657","#000000","#7970bd","#ffb300","#de5418","#dfb7b7","#666666","#f71822","#a4ded0"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = get_palette("auto")
    colors = [pal[i%len(pal)] for i in range(len(colors))]
elif os.getenv("NMA_FIG_CMAP"):
    colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1,.93,len(colors)))
green,black,purple,gold,orange,shade,gray,red,teal = colors
rng = np.random.default_rng(8787)
W,H=2168,2137
fig=plt.figure(figsize=(W/180,H/180))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()

def text(x,y,t,s=24,ha='center',**kw):
    ax.text(x,y,t,ha=ha,va='center',fontsize=s*.4,zorder=10,**kw)
def line(x,y,c='k',w=1.3,**kw):
    ax.plot(x,y,color=c,lw=w*.4,solid_capstyle='butt',**kw)
def rect(x,y,w,h,c,alpha=1,edge='none'):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=edge,lw=.55,alpha=alpha))
def frame(x,y,r,b,ticks,title,xt=(),xlabel='',offset=66,minor=1):
    line([x,x,r],[y,b,b])
    for i,(p,t) in enumerate(ticks):
        line([x-8,x],[p,p])
        if t!='': text(x-17,p,t,25,'right')
        if i and minor>1:
            for q in np.linspace(ticks[i-1][0],p,minor+1)[1:-1]:
                line([x-8,x],[q,q])
    if title:text(x-offset,(b+y)/2,title,23,rotation=90)
    for p,t in xt:
        line([p,p],[b,b+8])
        if t!='':text(p,b+29,t,24)
    if xlabel:text((r+x)/2,b+69,xlabel,23)
def times(x,step):
    return list(zip(x+step*np.arange(7),['−200','0','200','400','600','800','1,000']))
def legend(x,y,items,length=50):
    for j,(c,t) in enumerate(items):
        p=y+j*32
        line([x,x+length],[p,p],c,8.8)
        text(x+length+10,p,t,23,'left')
pair=[(green,'偏差信号'),(black,'标准信号')]
classes=[(purple,'类别'),(green,'偏差')]
for ch,x,y in zip("abcdefghijk",[0,359,1007,1609,0,755,1473,0,718,1316,0],[14]*4+[501]*3+[1073]*3+[1645]):
    text(x,y,ch,32,'left',weight='heavy',family='DejaVu Sans')
# 两段时序
for i,(y,label) in enumerate([(64,'第一组'),(294,'第二组')]):
    text(196,y-23,label)
    line([116,121,132,181,196,211,259,272,276],[y,y-1,y-2,y-2,y-4,y-2,y-2,y-1,y],w=2.6)
    for j in range(5):
        odd=(j==3) if not i else (j!=1)
        c=red if odd else black
        x=[110,147,184,221,257][j]+i*2
        p=y+90-22*i+24*odd
        ax.add_patch(Ellipse((x,p),22,16,angle=42,fc=c))
        line([x+8,x+8],[p+4,p-57],c,4.5)
    text(147+78*i,y+17,'标准信号')
    text(225-80*i,y+142-i*20,'偏差信号')
ax.add_patch(FancyArrowPatch((72,187),(72,375),arrowstyle='->,head_length=5,head_width=2',lw=1.1,color='k'))
text(52,280,'时间',rotation=90)
# 以图中等间隔时间锚点插值，带宽按各段估计
def wave(x,r,v,band,c,w=9,jitter=2,alpha=.27,fill=None,z=3):
    t=np.linspace(x,r,560)
    def smooth(a):
        return PchipInterpolator(np.linspace(x,r,len(a)),a)(t)
    noise=smooth(rng.normal(size=112))*.72+smooth(rng.normal(size=43))*.55+rng.normal(size=len(t))*.2
    m=smooth(v)+jitter*noise
    d=smooth(band)+jitter*(smooth(rng.normal(size=54))+rng.normal(size=len(t))*.32)
    ax.fill_between(t,m-d,m+d,color=c if fill is None else fill,alpha=alpha,lw=0,zorder=z-1)
    line(t,m,c,w,zorder=z)
rect(536,26,33,355,shade,.95)
frame(453,26,453,375,[(71,'1.2'),(221,'0.9'),(375,'0.6')],'响应频率（赫兹）',offset=80,minor=3)
wave(453,948,[329,226,253,238,219,224,232,256,283,268,282,270,242,201,225,170,135,129,158,168,189,211,184,166,231,259,233,251,256,255,267,318,296,287,280,223,191,153,129,148,184,207,183,239,204,152,178,202,210,208,238,286,257,244,259,222,231,229,205,218,206,243,217,184],[32,36,29,37,34,40,33,35],black,9,3,.2)
rect(453,236,495,62,gray,.41)
ax.patches[-1].set_zorder(4)
for y in [236,267,298]:line([453,949],[y,y],'#505050',3.4,zorder=5)
line([757,789],[348,348],w=2.6)
# 两组直方图，首图叠加双峰密度
frame(1099,26,1549,380,[(26,''),(97,'0.2'),(168,''),(238,'0.1'),(309,''),(380,'0')],'单元占比',[(1099+40.9*i,f'{100*i:,}' if i%2==0 else '') for i in range(12)],'时间（毫秒）',80)
for j,p in enumerate([331,76,240,265,314,339,240,240,314,281,339,355,322,257]):
    rect(1099+30.65*j,p,30.65,380-p,gray,edge='k')
t=np.arange(1101,1550)
line(t,380-217*np.exp(-.5*((t-1158)/20.5)**2)-72*np.exp(-.5*((t-1358)/98)**2),orange,9)
frame(1704,40,2168,399,[(40,'0.6'),(160,'0.4'),(279,'0.2'),(399,'0')],'单元占比',[(1725+i*42.1,{0:'0',4:'0.2',8:'0.4'}.get(i,'')) for i in range(11)],'辨别指数',82,2)
for j,p in enumerate([369,323,93,261,353]):
    rect(1725+84.25*j,p,84.25,399-p,gray,edge='k')
# 平滑响应与试次标记
frame(119,545,674,729,[(582,'6'),(631,'4'),(680,'2'),(729,'0')],'响应频率（赫兹）',[(p,'') for p,_ in times(121,92)],offset=62)
u=np.linspace(121,665,500)
for c,level,peaks,width in [(green,702,[(229,111,19),(524,86,18),(586,68,25),(636,28,15)],40),(black,687,[(217,14,38),(455,24,28),(595,31,36)],17)]:
    v=level+6*np.sin(u/16)+3*np.cos(u/8)
    for center,a,sigma in peaks:v-=a*np.exp(-.5*((u-center)/sigma)**2)
    d=12+width*.75*np.clip((level-v)/85,0,1)+3*np.cos(u/20)
    ax.fill_between(u,v-d,v+d,color=c,alpha=.49,lw=0)
    line(u,v,c,2)
rect(212,525,45,204,shade,.65)
ax.patches[-1].set_zorder(.5)
legend(530,528,pair)
frame(119,768,678,954,[(768,'300'),(829,'200'),(891,'100'),(952,'0')],'计数',times(121,92.8),'时间（毫秒）',86,2)
for c,n,low,high,size in [(black,193,805,951,7.7),(green,72,768,805,8.7)]:
    ax.scatter(rng.uniform(122,670,n),rng.uniform(low,high,n),s=(size*.4)**2,marker='s',c=[c],lw=0)
for x,y,r,b,step,yt,title,segments in [
    (861,525,1406,954,89.4,[(525,'1.5'),(632,'1.0'),(739,'0.5'),(847,'0'),(954,'−0.5')],'响应频率（赫兹）',[(990,1044)]),
    (1575,525,2117,955,87,[(538,'80'),(578,''),(632,''),(686,''),(739,'0'),(793,''),(847,''),(901,''),(955,'−80')],'信号电位（微伏）',[(1690,1760)]),
    (108,1101,653,1531,87.2,[(1128,'1.0'),(1262,'0.5'),(1396,'0'),(1531,'−0.5')],'高频振幅（微伏）',[(208,229),(243,261)])]:
    frame(x,y,r,b,yt,title,times(x,step),'时间（毫秒）',86)
    rect(x+step,y+18*(x==108),step/2,b-y-18*(x==108),shade,.95)
    for l,q in segments:line([l,q],[y+1+17*(x==108)]*2,red,2)
    legend(r-138,y+3+11*(x==108),pair)
wave(861,1406,[906,862,864,839,833,817,840,839,862,841,831,842,816,829,851,855,872,844,813,862,849,844,843,878,870,858,819,793,787,837,838,814,828,773,766,801,812,822,873,863,850,831,854,842,828,854,838],[35,40,47,40,44,46,38],black,13,4,.25)
wave(861,1406,[856,806,850,828,813,870,886,873,836,849,802,773,730,631,616,620,680,728,796,788,844,856,841,840,846,875,837,855,860,825,841,795,759,799,844,862,851,849,841,840,812,785,817,777,861,833,808,805,778,837,845,789],[56,54,48,72,54,50,62,52,51],green,10,5,.68,z=5)
wave(1575,2118,[733,746,739,745,719,744,763,736,750,719,737,730,744,741,763,743,701,720,734,737,732,726,739,725,755,765,751,759,744,719,723,744,713,719,707,710,736],[34,39,42,36,42,38],black,10,4,.25)
wave(1575,2118,[806,777,749,768,746,685,692,678,717,741,740,803,823,857,847,843,870,834,806,813,805,786,767,739,705,716,710,715,702,649,667,709,745,750,738,752,725,740,762,712,667,702,695,719,727,748,759],[30,44,32,31,47,54,28,41,30],green,10,4,.36,z=4)
wave(108,653,[1416,1405,1400,1408,1387,1396,1393,1381,1395,1435,1410,1407,1408,1388,1405,1401,1441,1438,1427,1441,1419,1370,1341,1358,1388,1384,1369,1350,1383,1394,1397,1425,1438,1435,1422,1432,1419,1430,1445,1425,1406,1406],[52,64,54,48,63,79,57,46,54],black,10,4,.72,teal)
wave(108,653,[1373,1355,1344,1387,1442,1471,1410,1397,1336,1278,1255,1335,1305,1273,1317,1339,1447,1429,1444,1430,1413,1432,1401,1439,1450,1474,1422,1391,1421,1405,1429,1388,1367,1423,1393,1372,1343,1390,1387,1412,1428,1416,1409,1414,1379,1337,1331],[44,54,79,63,43,53,44,46,48],green,10,5,.36,z=4)
# 对称密度轮廓及可复现的分组样点
frame(804,1101,1243,1531,[(1101,'3'),(1316,'0'),(1531,'−3')],'回归系数',[(870,'类别'),(998,'偏差'),(1143,'混合')],'特征',72,3)
for x,c,ys,widths,n in [
    (870,purple,[1259,1283,1293,1313,1326,1341,1360],[0,6,24,55,27,8,0],95),
    (998,green,[1109,1163,1224,1260,1314,1375,1406,1474],[3,1,14,33,55,20,9,1],150),
    (1143,gold,[1191,1234,1257,1286,1315,1359,1395,1444],[0,7,11,42,54,17,6,0],155)]:
    curve=PchipInterpolator(ys,widths)
    p=np.linspace(ys[0],ys[-1],450)
    d=curve(p)
    ax.fill_betweenx(p,x-d,x+d,facecolor=matplotlib.colors.to_rgba(c,.69),edgecolor='#494949',lw=1.3)
    q=np.r_[ys[0],ys[-1],rng.choice(p,n,p=(d+1)/(d+1).sum())]
    ax.scatter(x+curve(q)*rng.uniform(-.97,.97,len(q)),q,s=11,c=[c],edgecolors='#505050',linewidths=.42)
    line([x,x],[ys[0],ys[-1]],'#484848',3)
    line([x,x],[1313-d.max()*.51*(x!=870),1313+d.max()*.51*(x!=870)],'#484848',7)
    ax.scatter(x,1313,c='#777777',s=20,zorder=4)
for a,b in [(870,995),(1005,1142)]:
    line([a,a,b,b],[1102,1087,1087,1102])
    text((a+b)/2,1080,'***')
# 缺口箱线图。各组参数为上须、上四分位、中位、下四分位、下须与离群点。
def box(x,stats,c,w):
    hi,q,m,p,lo,*out=stats
    line([x,x],[hi,lo],w=2.3)
    for y in [hi,lo]:line([x-w/2,x+w/2],[y,y],w=2.3)
    a=min(7,(p-q)*.12)
    u=np.array([-1,1,1,.52,1,1,-1,-1,-.52,-1])
    ax.fill(x+w*u,[q,q,m-a,m,m+a,p,p,m+a,m,m-a],fc='white',ec=c,lw=.87,zorder=3)
    line([x-w*.52,x+w*.52],[m,m],'#222222',2.5,zorder=4)
    for y in out:
        line([x-7,x+7],[y,y],'#252020',2.2)
        line([x,x],[y-6,y+6],'#252020',2.2)
def group(x,y,r,b,ticks,label,xs,values,stars,title):
    frame(x,y,r,b,ticks,label,list(zip(xs,['组5','组6']*2)),'样本组',81,4 if y<1200 else 2)
    text((x+r)/2,y-9,title)
    for i,(pos,v) in enumerate(zip(xs,values)):
        box(pos,v,purple if i<2 else green,20 if y<1200 else 18.3)
        if i in stars:text(pos,y+52 if y<1200 else y+43,'*' if y<1200 else '***')
    line([x,r],[1435 if y<1200 else 1967]*2,w=2.3,ls=(0,(3.6,3.6)),zorder=5)
jt=[(1147,'0.8'),(1339,'0.6'),(1531,'0.4')]
group(1409,1101,1718,1531,jt,'解码准确率',[1456,1536,1616,1697],[(1286,1315,1327,1340,1374,1277),(1220,1246,1254,1263,1284,1224),(1305,1387,1415,1443,1511,1481),(1309,1405,1440,1471,1531)],range(3),'单元')
group(1837,1101,2149,1531,jt,'',[1885,1964,2044,2125],[(1284,1323,1337,1349,1373,1277,1287,1400),(1219,1238,1247,1255,1279,1285),(1279,1372,1408,1441,1530),(1311,1399,1433,1472,1530)],range(3),'响应电位')
legend(1641,1185,classes,27)
kt=[(1699,'0.8'),(1789,'0.7'),(1878,'0.6'),(1967,'0.5'),(2057,'')]
series=[
[(1807,1829,1835,1846,1869),(1877,1902,1911,1919,1943,1863,1871,1874,1945),(1861,1898,1910,1923,1960,1855,1859),(1916,1952,1963,1977,2010,1904,1908,2030)],
[(1778,1802,1810,1818,1838,1844),(1838,1861,1869,1880,1898,1830,1832),(1978,2011,2026,2044,2057),(1929,1964,1974,1987,2018,1914,1927,2024)],
[(1817,1838,1847,1856,1879),(1741,1763,1770,1779,1797),(1903,1938,1956,1976,2017),(1866,1894,1905,1916,1946,1860,1952,1962)],
[(1785,1799,1806,1815,1838),(1735,1749,1755,1761,1773,1732,1780,1782),(1933,1976,1991,2005,2039,2049,2051),(1886,1926,1938,1955,1991)],
[(1787,1806,1812,1819,1840,1847),(1728,1742,1747,1752,1764,1725),(1912,1953,1968,1985,2019,2037,2040,2044),(1856,1892,1908,1918,1955,1962)],
[(1738,1749,1752,1756,1765,1735,1768),(1708,1718,1722,1726,1735),(1866,1904,1918,1932,1972),(1867,1910,1925,1941,1983,1852)]]
for i,(x,title,stars,stats) in enumerate(zip([107,447,787,1127,1468,1808],['极低频','低频','中低频','中频','低伽马频段','伽马频段'],[[0,1,2],[0,1],[0,1,3],[0,1,3],[0,1,3],[0,1,2,3]],series)):
    group(x,1655,x+294,2057,kt if not i else [(p,'') for p,_ in kt],'解码准确率' if not i else '',x+36.5+73.4*np.arange(4),stats,stars,title)
legend(282,1719,classes,27)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.02,facecolor='#FFFFFF')
plt.close(fig)

