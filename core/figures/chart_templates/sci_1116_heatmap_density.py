# -*- coding: utf-8 -*-
"""多组信号统计。各散点和曲线根据图示估读，矩阵为确定性模拟。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
def _resolve_colors():
    cm = os.getenv("NMA_FIG_CMAP") or "jet"
    cmap = plt.get_cmap(cm)
    colors = ["#1f77b4", "#ff0000", "#999999"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p=list(get_palette("auto"))
        colors=[p[i%len(p)] for i in range(3)]
    elif os.getenv("NMA_FIG_CMAP"):
        colors=cmap([.22,.83,.56])
    return (*colors, cmap)

b,r,g,cm=_resolve_colors()
rng=np.random.default_rng(8646)
w,h=2906,2263
fig=plt.figure(figsize=(w/180,h/180))
ax=fig.add_axes([0,0,1,1],xlim=(0,w),ylim=(h,0))
ax.set_axis_off()
def txt(x,y,s,size=41,bold=False,rot=0,ha="center"):
    ax.text(x,y,s,ha=ha,va='center',fontsize=size*.4,rotation=rot,
            weight='bold' if bold else 'normal',linespacing=1.12)
def line(x,y,c="k",lw=2.8,**kw):
    ax.plot(x,y,color=c,lw=lw*.4,solid_capstyle="butt",solid_joinstyle=kw.pop("join","miter"),**kw)
def dot(x,y,c,d=20):
    ax.scatter(x,y,c=[c],s=(d*.4)**2,edgecolor="k",linewidth=.52,zorder=4)
def axis(x,lo,hi,values,title,tx,right=None):
    line([x,x],[lo,hi])
    for y,v in values:
        line([x,x+6],[y,y])
        txt(x-10,y,v,49 if str(v).startswith("$") else 40,ha='right')
    if right: line([x,right],[hi,hi])
    txt(tx,(lo+hi)/2,title,40,True,90)
def xticks(pairs,y,dy=36):
    for x,v in pairs:
        line([x,x],[y,y-7])
        txt(x,y+dy,v,40)
def group(x,y,ys,c,dx=None):
    line([x-40,x+40],[y,y],'k',11.5)
    dot(x+np.asarray(dx or [0]*len(ys)),ys,c)
def bracket(x,x2,y,s,offset=34):
    line([x,x,x2,x2],[y+18,y,y,y+18],'k',11.5)
    txt((x+x2)/2,y-offset,s,32)
def under(x,x2,y,s):
    line([x,x,x2,x2],[y-6,y,y,y-6])
    txt((x+x2)/2,y+35,s,40,True)
a1,a2="组01","组02\n复合工况"
def labels(x,x2,y):
    txt(x,y,a1,40,True)
    txt(x2,y+25,a2,40,True)
for k,(x,y) in enumerate([(28,30),(739,30),(1453,30),(2199,30),(22,788),(737,788),(1453,788),(2199,788),(12,1588),(739,1588),(2199,1588)]):
    txt(x,y,chr(65+k),57,True)
# A 对数时间轴，分段估读均值及误差范围
axis(153,92,582,zip([582,463,344,225,106],["0",".005",".01",".015",".02"]),"概率",28,624)
xticks(zip([196,338,481,623],[1,10,100,1000]),582)
for decade in [-1,0,1,2]:
    for m in range(2,10):
        xx=196+142.4*(decade+np.log10(m))
        if xx>153: line([xx,xx],[582,576],lw=1.5)
txt(388,674,"信号间隔（毫秒）",40,True)
for i,(c,s) in enumerate([(b,"组01\n（104个样本）"),(r,"组02 · 复合工况\n（106个样本）")]):
    line([352,431],[130+i*82]*2,c,8)
    txt(448,148+82*i,s,31,ha='left')
    x=np.r_[np.arange(153,329,7),np.arange(329,625,.55)]
    xp=[153,196,221,239,252,264,274,282,289,296,306,315,323,330,339,363,390,414,444,475,520,567,624]
    yp=([580,577,550,480,401,256,159,163,195,287,375,426,432,452,490,515,536,549,555,557,567,576,580],
        [580,580,566,537,522,497,489,487,477,476,483,478,494,473,484,499,515,531,547,562,569,576,579])[i]
    avg=np.interp(x,xp,yp)
    avg+=rng.normal(size=x.size)*np.interp(x,[260,329,455,624],[0,3,3,1])
    err=(582-avg)*(.155 if i==0 else .125)+2
    for sign in [-1,1]:line(x,avg+sign*err,c,1.6,alpha=.52,join="round")
    line(x,avg,c,6.5,join="round")
line([338,338],[95,581],"#666666",1.6,ls=(0,(1.5,2)))
# B、C 两种工况的组间与组内比较
axis(870,80,571,zip([571,407,244,80],[0,5,10,15]),"间隔众数（毫秒）",752)
group(993,387,[324,354,384,406,420,435],b,[0,0,0,25,-25,0])
group(1238,294,[388,299,293,252,240],r,[0,-25,25,0,0])
labels(993,1238,594)
bracket(993,1238,170,"p = 0.013",48)
axis(1578,95,571,zip([571,413,254,95],[0,.1,.2,.3]),"突发指数",1470)
txt(1810,45,"组别 × 状态  p = 0.087",32)
group(1639,333,[243,319,343,355,356,384],b,[0,0,0,13,-13,0])
group(1762,368,[314,340,383,401,375,397],b,[0,0,13,0,0,-13])
group(1884,474,[464,458,462,476,508],r,[-20,0,21,0,0])
group(2007,487,[497,494,483,485,474],r,[-10,7,-7,9,0])
for x,s in zip([1639,1762,1884,2007],["静止","活动"]*2):txt(x,601,s)
under(1642,1764,633,a1)
under(1887,2009,633,"组02")
txt(1948,715,"复合工况",40,True)
bracket(1638,1883,170,"p = 0.0002",44)
bracket(1760,2006,261,"p < 0.0001",38)
# D 相关与等值参考线
axis(2348,80,571,zip([571,473,375,277,179],["0",".05",".1",".15",".2"]),"突发指数（静止）",2215,2840)
xticks(zip([2348,2544,2740],[0,.1,.2]),571)
txt(2593,664,"突发指数（活动）",41,True)
line([2348,2839],[571,80],ls=(0,(4,3)))
line([2354,2761],[571,80])
txt(2480,246,"r = 0.98",32)
dot([2558,2564,2580,2590,2634,2666],[306,340,289,303,260,166],b)
dot([2440,2443,2468,2458,2454],[493,453,437,440,431],r)
for y,c,s in [(425,b,a1),(468,r,a2)]:
    dot(2635,y,c)
    txt(2667,y+(18 if c is r else 0),s,32,ha='left')
# E
axis(153,878,1366,zip([1366,1244,1122,1000,878],range(5)),"静止时的信号频率（赫兹）",29)
for x,y,c,s in [(303,1080,b,"样本量 6"),(476,1261,r,"样本量 5")]:
    ax.bar(x,1366-y,width=115,bottom=y,color=c)
    txt(x,1338,s,24,True)
dot([303,295,312,303,303,303],[905,1002,997,1138,1140,1298],"k",10)
dot([468,486,477,468,486],[1256,1255,1261,1266,1267],"k",10)
labels(303,476,1414)
bracket(303,476,866,"p = 0.025",30)
# F
axis(870,876,1367,zip([1367,1203,1040,876],[f"$10^{{{j}}}$" for j in range(-2,2)]),"信号频率（赫兹）",722)
for j in range(3):
    for n in range(2,10):
        y=1367-163.67*(j+np.log10(n))
        line([870,874],[y,y],lw=2)
txt(1118,786,"组别 × 信号类型\np = 0.005",32)
bracket(930,1176,890,"不显著（p = 0.13）",31)
bracket(1051,1297,993,"p = 0.0007",33)
group(931,1000,[954,982,1013,1007,1010,1117],b,[0,0,0,13,-13,0])
group(1054,1130,[1101,1083,1143,1159,1158,1196],b,[0,0,0,-20,20,0])
group(1177,1055,[1063,1060,1059,1048,1047],r,[0,-13,12,-13,12])
group(1300,1250,[1215,1236,1253,1274,1301],r)
for x,s in zip([920,1022,1165,1290],["单次","突发"]*2):txt(x,1393,s,39,False,30)
under(943,1065,1447,a1)
under(1188,1310,1447,"组02")
txt(1249,1531,"复合工况",40,True)
# G、H 模型预测与观测
axis(1579,876,1365,zip([1365,1202,1039,876],[0,.2,.4,.6]),"模型预测突发频率（赫兹）",1470)
group(1701,1147,[1043,1027,1166,1174,1194,1276],b,[-25,25,0,25,-25,0])
group(1945,1324,[1336,1330,1324,1319,1313],r)
labels(1701,1945,1414)
bracket(1700,1945,890,"p = 0.008",31)
axis(2347,877,1366,zip([1366,1163,959],["0",".5","1"]),"总体信号频率\n（相对组01）",2221)
line([2347,2754],[959]*2,"#666666",2.5,ls=(0,(2,2.4)))
for x,e,c in [(2469,41,b),(2713,58,g)]:
    line([x,x],[959-e,959+e],"#666666",1.5)
    for y in [959-e,959+e]:line([x-17,x+17],[y,y],"#666666",1.5)
    dot(x,959,c)
txt(2770,959,"组01的\n归一化值",30,ha="left")
bracket(2469,2715,1108,"不显著（p = 0.56）",30)
txt(2592,1147,"误差平方和 = 0.023",31)
group(2469,1195,[1181,1181,1214,1202,1198],r,[-25,25,0,0,0])
group(2713,1204,[1233,1221,1207,1192,1169],g)
txt(2469,1366,"实测")
txt(2713,1392,"突发\n预测")
under(2469,2713,1447,"组02")
txt(2591,1531,"复合工况",40,True)
# I
axis(153,1641,2129,zip([2129,2007,1885,1763,1641],[0,.2,.4,.6,.8]),"波动频率（赫兹）",29)
group(275,1870,[1797,1806,1865,1881,1917,1953],b,[25,-25,25,-25,0,0])
group(519,2078,[1999,2071,2081,2115,2122],r,[0,25,-25,-10,13])
labels(275,519,2180)
bracket(277,522,1704,"p = 0.0002",43)
# J 随机背景上叠加峰值附近的短时响应
txt(1069,1619,"突发信号频率",43,True)
txt(1826,1619,"突发信号事件直方图",45,True)
t=np.linspace(-1,1,81)
for i,top in enumerate([1659,1905]):
    m=rng.exponential(.08,(20,81))
    for j in range(20):
        m[j]+=rng.uniform(.11,.8,81)*(rng.random(81)<(.06+.12*i+.006*j))*rng.uniform(.4,2)
        m[j]+=(4.9-1.4*i-.1*j)*np.exp(-((t-rng.normal(0,.012))/.044)**2)
        m[j]+=rng.uniform(.3,1.5)*np.exp(-((t-.077)/.09)**2)
    for _ in range(6+14*i):
        m[rng.integers(20),rng.integers(81)]+=rng.uniform(.7,3)
    ax.pcolormesh(np.linspace(878,1261,82),np.linspace(top,top+236,21),m,cmap=cm,vmin=0,vmax=10,shading="flat",edgecolors='face',linewidth=.08)
    txt(867,top+15,1,40,ha="right")
    txt(867,top+218,20,40,ha="right")
    txt(846,top+118,"样本编号",35,True,90)
    txt(749 if i else 722,top+118,[a1,a2][i],40,True,90)
ax.pcolormesh([1283,1321],np.linspace(1765,2028,257),np.linspace(10,0,256)[:,None],cmap=cm,edgecolors='face',linewidth=.1)
txt(1302,1742,10)
txt(1302,2058,0)
txt(1360,1896,"标准分",39,True,90)
for x,v in zip([896,1069,1259],[-1,0,1]):txt(x,2179,v)
for x in [1069,1826]:txt(x,2234,"相对波峰的时间（秒）",40,True)
axis(1579,1655,2144,zip([2062,1900,1737],[0,1,2]),"标准化信号频率",1470,2073)
xticks(zip([1579,1702,1826,1949,2073],[-1,-.5,0,.5,1]),2144)
for x in [1777,1875]:line([x,x],[1657,2144],"#333333",1.6,ls=(0,(4,4)))
for c,y,s in [(b,1747,a1),(r,1812,a2)]:
    line([1785,1864],[y,y],c,8)
    txt(1893,y+(24 if c is r else 0),s,40,True,ha='left')
for c,ys in [(r,[2036,2077,2060,2066,2078,2057,2075,2075,2058,2070,2073,2068,2063,2003,1960,2008,2068,2081,2063,2077,2074,2076,2058,2086,2068,2073,2070,2059,2050,2077]),
             (b,[2060,2078,2073,2066,2075,2081,2074,2097,2095,2075,2082,2067,2064,1910,1882,1930,1987,2022,2013,2052,2040,2074,2067,2075,2085,2061,2080,2081,2076,2084])]:
    xp=[1579,1597,1613,1648,1664,1677,1695,1712,1730,1748,1774,1792,1807,1820,1826,1832,1838,1850,1862,1875,1900,1913,1949,1967,1997,2010,2025,2042,2062,2073]
    x=np.linspace(1579,2073,81)
    y=np.interp(x,xp,ys)+rng.normal(0,3,len(x))
    err=7+.16*np.abs(2062-y)
    ax.fill_between(x,y-err,y+err,color=c,alpha=.15,lw=0)
    line(x,y,c,7)
# K
axis(2349,1656,2144,zip([2144,1981,1819,1656],[1,2,3,4]),"突发响应峰值\n（标准分）",2240)
group(2470,1910,[1845,1857,1871,1916,1968,2003],b,[0,25,-25,0,0,0])
group(2715,2064,[1986,2019,2080,2106,2127],r)
labels(2470,2715,2180)
bracket(2470,2715,1693,"p = 0.003",42)
for y,c,v in [(1804,b,6),(1850,r,5)]:
    dot(2772,y,c,34)
    txt(2806,y,f"共{v}例",30,ha="left")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

