"""八面板图示。编号表示抽象节点，数值仅用于示意。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, Circle, Rectangle, Wedge, PathPatch
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
from matplotlib.font_manager import FontProperties
from matplotlib.colors import to_rgb
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix","savefig.pad_inches":0})
colors=['#c4a29f','#7992c1','#9eb3a8','#908679','#b3c1d8','#e2af55','#817e89','#d98060','#c3b599','#906f6e','#b6b6b6']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
elif os.getenv('NMA_FIG_CMAP'):
    colors=plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.1,.9,11))
rose,blue,green,taupe,ice,gold,slate,orange,sand,brown,grey=colors
black='#191719'
white='white'
def tint(c,k):
    return 1-k*(1-np.array(to_rgb(c)))
W,H=3319,3040
fig=plt.figure(figsize=(W/200,H/200))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')
def line(points,c=black,w=3.5,z=3):
    ax.plot(*np.array(points).T,color=c,lw=w*.36,solid_capstyle='round',zorder=z)
def box(x,y,w,h,c,e='none',lw=3,z=2):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=e,lw=.36*lw,zorder=z))
def dot(x,y,c=white,r=10,e=black,lw=3.4):
    ax.add_patch(Circle((x,y),r,fc=c,ec=e,lw=.36*lw,zorder=6))
def poly(p,c,e='none',lw=3,z=2):
    ax.add_patch(Polygon(p,fc=c,ec=e,lw=.36*lw,zorder=z))
def txt(x,y,s,f=38,c=black,b=False,a=0,ha='center',**kw):
    ax.text(x,y,s,fontsize=f*.36,color=c,weight='bold' if b else 'normal',rotation=a,ha=ha,va='center',zorder=8,**kw)
def glyph(x,y,s,w,h,c=black,a=0):
    path=TextPath((0,0),str(s),prop=FontProperties(family='DejaVu Sans',weight='normal' if len(str(s))==3 else 'bold'))
    r=path.get_extents()
    trans=Affine2D().translate(-r.x0-r.width/2,-r.y0-r.height/2).scale(w/r.width,-h/r.height).rotate_deg(a).translate(x,y)
    ax.add_patch(PathPatch(path,transform=trans+ax.transData,fc=c,ec='none',zorder=7))
for lab,x,y in zip('ABCDEFGH',[23,1057,2155,23,867,2005,24,1677],[31]*3+[1418]*3+[2332]*2):
    txt(x,y,lab,59,b=True)
# A 模块和扇区
def module(x,y,w,h,c):
    poly([(x,y),(x+w-20,y),(x+w,y+h/2),(x+w-20,y+h),(x,y+h)],c,black,3.5,4)
line([(310,84),(926,84)])
module(306,58,66,50,'#dddddf')
module(382,57,208,53,rose)
module(593,57,211,53,blue)
box(691,57,73,53,green,black,3,5)
box(812,53,47,59,taupe)
poly([(930,59),(889,59),(868,84),(889,108),(930,108)],'#ddd',black,3,4)
for i in range(45):
    for x in [305+i,930-i]:box(x,53,1.3,60,(*to_rgb(white),1-i/45),z=5)
txt(210,82,'系统 3',43)
txt(727,83,'核心',26,white)
for x,s in zip([482,695,862],['模块甲','模块乙','信号区']):txt(x,138,s,35)
for lo,hi,co in [(-16.5,165,blue),(179,269,rose),(270,318,slate)]:
    ax.add_patch(Wedge((571,751),571,lo,hi,width=456,fc=tint(co,.41 if co==rose else .30 if co==blue else .20),ec='none'))
for x,y,i in [(726,1220,1),(191,432,2),(698,291,3)]:
    txt(x,y,'类别 '+str(i),31,b=True,bbox=dict(facecolor=white,edgecolor='none',pad=0.6))
trunk=[(516,876),(533,868),(548,857),(566,834),(579,813),(574,790),(564,774),(543,764),(495,732)]
line(trunk)
branches=[
((543,764),[(245,741),(282,694)]),((495,732),[(220,581),(380,640),(368,600)]),
((554,769),[(475,654),(447,558),(407,394)]),((564,774),[(514,545),(537,427)]),
((571,781),[(597,535)]),((581,757),[(637,489),(696,553),(706,458),(800,509)]),
((574,790),[(855,579),(883,619)]),((577,808),[(837,713),(817,754)]),
((597,824),[(813,808)]),((644,854),[(844,869),(850,899),(846,937),(838,962)]),
((674,886),[(855,1021),(841,1052),(764,1010),(734,1036)]),((566,834),[(635,1015)]),
((548,857),[(590,1055),(575,1195),(528,1076)]),((533,868),[(481,1156),(447,1096),(413,1088),(432,1011)]),
((516,876),[(411,981),(320,1026),(299,993),(345,938),(333,914),(168,904)])]
line([(579,813),(597,824),(644,854),(674,886)])
n=0
for start,ends in branches:
    for p in ends:
        n+=1
        d=np.subtract(p,start)
        u=d/np.linalg.norm(d)
        line([start,p])
        angle=np.degrees(np.arctan2(d[1],d[0]))
        if d[0]<0:angle+=180
        if n in (10,22):
            co=brown if n==10 else blue
            center=p+u*114
            line([p+u*27,p+u*201],co,45)
            glyph(*center,'03-01 (07)' if n==10 else '03-02 (08)',191,28,white,angle)
        else:
            glyph(*(p+u*47),f'{n:03}',72,25,black,angle)
txt(82,1285,'比例 1',32,'#555')
line([(156,1294),(156,1287),(223,1287),(223,1294)],'#555')
# B 四组强度谱
txt(1692,76,'系统 3 信号分布',40)
dark='#58595c'
for k,y in enumerate([109,371,635,899]):
    box(1394,y,675,240,'none',dark,3.5,4)
    line([(1394,y+119),(2069,y+119)],dark,3)
    line([(1374,y+12),(1374,y+222)],'#ccc',7)
    txt(1361,y+119,['对照','模块甲变体','模块乙变体','双模块变体'][k],37,ha='right')
    txt(2059,y+32,'[−141千, 141千]',36,dark,ha='right')
rng=np.random.default_rng(8605)
for i in range(120):
    v=np.interp(i,[0,7,23,31,50,54,73,96,97,110,119],[17,23,58,71,71,92,92,71,36,19,14])+rng.normal(0,1.2)
    box(1546+i*2.2,228-v,2.12,v,tint(taupe,.9))
txt(2110,575,'归一化计数（每百万）',33,a=-90)
for i,x in enumerate([1453,1613,1776,1938]):
    line([(x,1140),(x,1162)],dark)
    txt(x,1194,['4.6','4.7','4.8','4.9 千位'][i],38)
line([(1380,1267),(2071,1267)])
module(1380,1237,140,60,blue)
box(1548,1245,259,47,taupe,z=4)
txt(1450,1267,'乙',38,white)
txt(1677,1267,'信号区',39,white)
# C 节点分布图
txt(2318,125,'节点出现\n频率',31)
txt(2318,230,'编号一致\n比例',31)
for i,(x,y,co,pct) in enumerate([(2433,100,rose,97),(2433,141,'k',90),(2584,100,slate,75),(2584,141,white,50)]):
    dot(x,y,co,11)
    txt(x+62,y,str(pct)+'%',32)
    if i<3:
        yy=230 if i==2 else y+107
        txt(x,yy,'#',31,co)
        txt(x+62,yy,str(pct)+'%',32)
txt(2825,174,'显著\n同步变化',32)
box(2922,151,52,52,green)
txt(2644,805,'系统 3 节点图',38,b=True)
txt(2644,850,'（32 个样本）',32,b=True)
txt(2953,744,'模板区',38,orange,True)
t=np.linspace(-.57,.08,35)
line(list(zip(2595+265*np.cos(t),822+245*np.sin(t))),orange,14)
def node(p,s):
    if s=='n':glyph(*p,rng.integers(1,10),14,19,slate)
    else:dot(*p,{'o':white,'b':'black','p':rose,'g':slate}[s],9.2,black,2.7)
def chain(points,types):
    for j,p in enumerate(points):node(p,types[j%len(types)])
def stem(a,b,d,sa,sb,hi=()):
    for j,(s,q) in enumerate(zip(sa,sb)):
        p=np.array(a)+j*np.array(d)
        r=np.array(b)+j*np.array(d)
        if j in hi:line([p,r],tint(green,.68),24,1)
        line([p*.66+r*.34,p*.34+r*.66],'k',4.5)
        node(p,s)
        node(r,q)
stem((2506,660),(2543,636),(-14.8,-23.2),'onppppppgoooo','pnpbgggoooooo')
chain([(2355,473),(2329,463),(2330,435),(2342,405)],'o')
chain([(2469,700),(2486,678),(2454,723),(2443,748),(2436,775),(2432,803),(2431,830),(2435,857)],'onoonnbp')
chain([(2569,625),(2595,618),(2622,615),(2649,616),(2677,620),(2704,628),(2729,639)],'oooonbb')
stem((2752,654),(2785,683),(18.5,-20.4),'nnonbnbnbnbbb','nnbbbgnbnobbn',[6,7,11,13])
chain([(2991,389),(3025,420),(2918,470),(2891,469),(2876,446),(2884,420),(2909,409),(2933,424)],'bbboooog')
stem((3020,343),(3051,373),(18.6,-20.0),'bgngggngon','bgggggggog')
chain([(3209,153),(3230,133),(3256,140),(3264,166),(3242,183)],'ogggg')
chain([(2801,705),(2815,730),(2825,755),(2831,782),(2835,808),(2834,836),(2829,864),(2822,890),(2810,915),(2794,938),(2777,958),(2756,977),(2733,992),(2708,1004),(2682,1013)],'nnnnnnbnnbnbbgg')
stem((2245,919),(2259,961),(26.4,-8.7),'pnpp','pnbp',[0,1,2])
chain([(2221,904),(2194,903),(2171,918),(2157,942),(2158,969),(2173,992),(2198,1004),(2225,1002),(2248,986)],'pppbogoog')
chain([(2317,867),(2326,840),(2349,824),(2376,824),(2399,840),(2361,950),(2390,948),(2411,933)],'noopnnnp')
stem((2409,866),(2439,858),(12,40),'nn','pp')
chain([(2462,924),(2478,946),(2497,966),(2518,983)],'onnp')
stem((2542,997),(2584,1012),(-9.6,25.7),'nppp','oooo',[2])
chain([(2496,1096),(2504,1123),(2530,1132),(2553,1117),(2679,1113)],'o')
stem((2611,1017),(2655,1017),(0,27.5),'ooooobbbo','bbbbnbbbo',[8])
chain([(2481+27.5*i,1257) for i in range(31)],'bbngnobbbooonbnnbgggnggggggbbnn')
txt(2445,1257,'起',24)
# D 流程示意
txt(256,1494,'读取记录并\n与参考数据匹配',39)
poly([(512,1460),(575,1460),(604,1433),(682,1435),(693,1490),(693,1553),(529,1558),(513,1541)],'#d1d2d4',black,4)
poly([(617,1440),(671,1441),(678,1481),(622,1480)],white,black,4)
line([(575,1460),(603,1491),(692,1491)])
box(525,1481,76,75,'#a5a5a9',black,4)
box(535,1515,79,33,'#595a5e',black,4,5)
def arrow(a,b):
    ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='simple,head_width=1.0,head_length=1,tail_width=.44',color='#a7a8ac',mutation_scale=14))
line([(614,1596),(614,1678)],'#a7a8ac',17)
arrow((614,1675),(541,1727))
arrow((614,1675),(687,1727))
arrow((729,1977),(643,2129))
for x,w,s in [(20,407,'主数据集'),(439,86,'子集')]:
    box(x,1757,w,112,'none',grey)
    for i in range(3,w-3,4):
        ht=rng.choice([11,29,53,87],p=[.90,.04,.045,.015])
        box(x+i,1868-ht,3,ht,ice)
    line([(x,1896),(x+w,1896)],grey,7)
    txt(x+w/2,1930,s)
poly([(698,1781),(780,1781),(774,1881),(703,1881)],'#e2e3e6',dark,6)
line([(688,1781),(790,1781)],dark,7)
line([(719,1781),(721,1764),(757,1764),(759,1781)],dark,6)
for y in [1813,1832,1851]:
    line([(x,y+2*np.sin((x-710)/9)) for x in range(711,767)],blue,6)
txt(738,1930,'未匹配')
txt(231,2249,'分析特征模式',38)
for i,h in enumerate([82,48,70,61,95,83,48,70,94,57]):
    glyph(394+39*i,2269-h/2,1+i%4,28,h,[rose,green,gold,ice,ice][i%5])
# E 特征权重及占比
for i in range(30):
    h=144-max(0,i-22)**2*.43
    glyph(1053+i*30.4,1680-h/2,1+i%2,28,h,[rose,gold][i%2])
line([(1029,1535),(1029,1681),(1955,1681)])
txt(985,1602,'信息量',32,a=90)
for i in [0,2]:
    y=1681-i*73
    line([(1019,y),(1029,y)])
    txt(1006,y,str(i),34)
for i in [10,20,30]:
    x=1053+(i-1)*30.4
    line([(x,1681),(x,1694)])
    txt(x,1718,str(i),34)
txt(1724,1502,'评分 = 9.0 × 10$^{17,697}$，样本量 = 310,255',29)
for i in range(132):
    box(1040+3.44*i,1727+i,900-6.6*i,1.35,tint(grey,i/370),z=1)
line([(1031,1810),(1031,2134),(1953,2134)])
box(1031,1859,897,88,grey,black,3.5)
for x,y in [(1933,1881),(1930,1924),(1032,2020),(1032,2063)]:dot(x,y)
txt(1004,1904,'对照',38,ha='right')
txt(1004,2042,'双变体',38,ha='right')
for i in range(6):
    x=1031+184.4*i
    line([(x,2134),(x,2155)])
    txt(x,2187,str(i*20))
txt(1493,2251,'含特征模式的未匹配记录占比（%）',39)
# F 编号网络及各节点的变化倍数
for i in range(315):
    x=2595+i
    top=max(1368,1980-i*1.93)
    if x<2728:top=1782+np.sqrt(max(0,225**2-(x-2503)**2))
    elif x<2760:top=1782-2.85*(x-2728)
    box(x,top,1.4,1980+i*.53-top,tint(grey,(315-i)/440),z=1)
def digits(points,c=black):
    for p in points:glyph(*p,rng.integers(1,10),16,18,c)
def ladder(a,b,d,n):
    for i in range(n):
        p=np.array(a)+i*np.array(d)
        q=np.array(b)+i*np.array(d)
        digits([p,q])
        line([.8*p+.2*q,.2*p+.8*q])
ladder((2456,1961),(2533,1961),(0,32.7),10)
ladder((2728,2059),(2805,2059),(0,32.7),7)
digits([(2565+32.5*i,2255) for i in range(5)]+[(2838+33*i,2255) for i in range(5)])
digits([(2728,2027),(2751,2004),(2783,2004),(2805,2027),(2564,1951),(2593,1936),(2618,1917),(2640,1893)])
arc=[(2657+22*np.sin(i*np.pi/5),1703+33*i) for i in range(6)]
line(arc,'#70634f',28)
digits(arc,white)
ladder((2649,1679),(2603,1633),(22.8,-23.3),5)
digits([(2704,1507),(2763,1563),(2793,1555)],slate)
digits([(2592,1623),(2565,1609),(2534,1599),(2502,1595)])
ladder((2397,1623),(2470,1597),(-11,-31),3)
digits([(2353,1537),(2351,1505),(2369,1477),(2400,1467),(2430,1476),(2448,1503)])
digits([(2371,1642),(2349,1666),(2331,1692),(2318,1723),(2331,1860),(2350,1887),(2373,1911),(2398,1931),(2426,1948)])
ladder((2311,1755),(2317,1832),(-32.5,2.2),3)
ladder((2135,1768),(2141,1845),(-32.5,2.2),4)
digits([(2220,1740),(2189,1735),(2158,1745),(2229,1859),(2199,1869),(2167,1864),(2006,1777),(1985,1801),(1987,1832),(2011,1854)])
for x,y,u,v,i in [(2200,1933,2199,1889,20),(2253,1702,2299,1718,40),(2566,1557,2603,1587,60),(2771,1650,2727,1619,110),(2705,1933,2656,1905,120),(2657,2222,2709,2222,140),(2939,2317,2937,2276,160)]:
    line([((x+u)/2,(y+v)/2),(u,v)],dark,3)
    txt(x,y,str(i),31,dark)
line([(3054,1370),(3054,2190),(3318,2190)])
for i,w in enumerate([213,161,109,1,8,23,4,1,12,109,20,152,161]):
    y=1412+61.4*i
    box(3054,y-19.5,w,39,sand,black,2.8)
    line([(3045,y),(3054,y)])
    txt(3033,y,'对照' if not i else '节点 '+str(111+i),34,ha='right')
    for j in range(3):
        dx=[0,0,0] if i in (0,1,2,3,7,9,12) else [-min(w,8),16,-min(w,7)]
        if i==11:dx=[9,-42,9]
        dot(3054+w+dx[j],y+16*(j-1),white,6.3,black,3.1)
for i in [0,2,4]:
    x=3054+53*i
    line([(x,2191),(x,2202)])
    txt(x,2230,'$10^{%d}$'%i,33)
txt(3185,2293,'效能降低\n倍数',36)
# G、H 两组统计，保留断轴与双观测点
def chart(x,base,step,heights,points,ticks,cut=None,bluebar=False,group=0):
    co=ice if bluebar else rose
    labels=['对照','双变体','组113','组117'] if group==0 else ['对照','变体甲','变体乙','双变体']
    line([(x,ticks[-1][0]),(x,base),(x+4.27*step,base)])
    for j,(top,observations) in enumerate(zip(heights,points)):
        cx=x+99+j*step
        box(cx-47,top,94,base-top,co,black,3.5)
        line([(cx,base),(cx,base+20)])
        txt(cx,base+69,labels[j],35)
        for k,y in enumerate(observations):
            dot(cx+(2*k-1)*(21 if abs(observations[1]-observations[0])<26 and j!=2 else 0),y,white,10.5)
    if cut:box(x-8,cut[0],165,cut[1]-cut[0],white,z=5)
    for y,s in ticks:
        line([(x-20,y),(x,y)],black,3.4,6)
        txt(x-38,y,s,32,ha='right')
    txt(x-(173 if cut else 123),2665,('甲' if not bluebar else '乙')+'类指标归一化计数（每百万）',33,a=90)
chart(201,2942,148,[2560,2936,2797,2942],[(2540,2575),(2936,2932),(2783,2808),(2942,2942)],[(2942,'0'),(2864,'10 千'),(2785,'20 千'),(2707,'30 千'),(2662,'400 千'),(2545,'500 千'),(2428,'600 千')],(2662,2707))
chart(1007,2932,152,[2535,2905,2789,2932],[(2502,2564),(2886,2918),(2701,2872),(2932,2932)],[(2932,'0'),(2758,'2 千'),(2583,'4 千'),(2409,'6 千')],bluebar=True)
chart(1870,2930,148,[2523,2925,2853,2928],[(2523,2518),(2925,2920),(2837,2865),(2926,2924)],[(2930,'0'),(2850,'1 千'),(2770,'2 千'),(2690,'3 千'),(2645,'200 千'),(2525,'300 千'),(2405,'400 千')],(2645,2690),group=1)
chart(2691,2934,144,[2524,2864,2928,2918],[(2527,2515),(2835,2888),(2934,2917),(2920,2912)],[(2934,'0'),(2798,'100'),(2663,'200'),(2528,'300'),(2392,'400')],bluebar=True,group=1)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
fig.savefig(out_png,dpi=240,bbox_inches='tight',facecolor='#FFFFFF')

