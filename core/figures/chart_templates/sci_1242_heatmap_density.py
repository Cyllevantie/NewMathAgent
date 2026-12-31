# -*- coding: utf-8 -*-
"""依据示例估读的合成信号与簇分布，仅用于图形演示。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, FancyArrow
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.ndimage import gaussian_filter1d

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

rng=np.random.default_rng(8777)
W,H=2167,1410
fig=plt.figure(figsize=(W/120,H/120),dpi=120)
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
blue,grey="#4472c4","#818181"
heat=plt.get_cmap("RdBu_r")
norm=LinearSegmentedColormap.from_list("norm",["blue","red","lime"])
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    blue,grey=pal[0],pal[1%len(pal)]
    heat=LinearSegmentedColormap.from_list("signal",[grey,"white",blue])
    norm=LinearSegmentedColormap.from_list("norms",[blue,grey,pal[-1]])
if os.getenv("NMA_FIG_CMAP"):
    heat=norm=plt.get_cmap(os.environ["NMA_FIG_CMAP"])

def label(x,y,s,size=26,ha="left",color="black",rot=0,bold=False):
    ax.text(x,y,s,fontsize=size*.6,ha=ha,va="center",rotation=rot,color=color,
            weight="bold" if bold else "normal",linespacing=1.12)
def line(x,y,u,v,lw=1):
    ax.plot([x,u],[y,v],color="black",lw=lw*.6,solid_capstyle="butt")
def box(x,y,w,h,c="black",lw=1,fc="none"):
    ax.add_patch(Rectangle((x,y),w,h,ec=c,lw=lw*.6,fc=fc,zorder=2))
def tile(x,y,w,h,a,c=heat,limits=(-3,3)):
    ax.imshow(a,extent=(x,x+w,y+h,y),aspect="auto",interpolation="bilinear",
              cmap=c,vmin=limits[0],vmax=limits[1],origin="upper")
    box(x,y,w,h)
for letter,x,y in zip("abefcghidj",[0,0,774,1506,0,774,1222,1684,0,0],
                      [20,186,186,186,575,575,575,575,842,1133]):
    label(x,y,letter,38,bold=True)
label(79,33,"信号特征提取流程")
for x,u,y in [(145,218,101),(427,477,99),(692,770,98),(1030,1097,97),(1320,1400,96),(1634,1699,93),(1920,1984,91)]:
    ax.add_patch(FancyArrow(x,y,u-x,0,width=9,head_width=28,head_length=28,
                 length_includes_head=True,color=blue,lw=0))
for x,y,w,s in [(195,66,232,"利用简单模板\n检测脉冲"),(746,65,284,"利用图算法\n进行聚类（图 2）"),(1371,61,264,"扣除背景后\n进行模板匹配")]:
    box(x,y,w,66,blue,3,"white")
    label(x+w/2,95,s,21,"center")
for x,y,s in [(586,98,"简单特征"),(1208,96,"学习得到的模板"),(1810,93,"校正特征")]:
    ax.add_patch(Ellipse((x,y),222,76,fc=blue,ec="#33558e",lw=1.1))
    label(x,y,s,21,"center","white")
label(2040,94,"准备\n聚类",21,"center")

# 双相信号，各通道按距峰值位置的距离衰减并略微错相。
def pulse(t,z,width,spread,shift=0):
    t=(t-shift)/width
    return np.exp(-.5*(z/spread)**2)*(-np.exp(-.5*t*t)+.68*np.exp(-.5*((t-3)/2)**2)-.1*np.exp(-.5*((t-8)/3)**2))
n=980
Z,T=np.mgrid[:70,:n]
rec=gaussian_filter1d(rng.normal(0,.45,(70,n)),3,axis=1)
rec+=gaussian_filter1d(rng.normal(0,.54,(1,n)),4)
for t,z in [(2,66),(20,22),(37,10),(71,34),(88,42),(91,15),(109,32),(119,7),(149,34),(166,18),(176,10),(195,14),(208,9),(215,29),(237,56),(253,10),(242,36),(251,33),(257,28),(281,37),(291,13),(306,15),(340,30),(342,22),(371,9),(385,56),(392,15),(398,10),(406,20),(431,34),(461,10),(479,22),(495,5),(500,32),(523,29),(531,10),(551,21),(569,14),(594,33),(607,28)]:
    dz=Z-z
    width=rng.uniform(2.2,4.1)
    spread=rng.uniform(1.2,4.4)
    mod=rng.uniform(.06,1,(70,1))
    rec+=7.2*mod*pulse(T-t*n/610,dz,width,spread,rng.uniform(-1.5,1.5)*dz)
rec[27:38,524:591]=0
for j,mag in enumerate([.4,3.5,.8,4.6,1,3.6,6,.6,3.3,.15]):
    rec[28+j]+=mag*pulse(T[0]-546,0,2,1,3*np.sin(j*.7))
noise=gaussian_filter1d(rng.normal(0,1.31,rec.shape),.72,axis=1)
for x,s,A in [(87,"数据（预处理后）",rec+noise),(819,"重建信号",rec),(1551,"残差（最终模型）",noise)]:
    label(x,195,s)
    tile(x,221,609,253,A)
    for k in [0,20,40,60]:
        y=222+k*3.62
        line(x-8,y,x,y)
        label(x-15,y,str(k),23,"right")
    box(x+326,320,43,37,lw=1.5)
    tile(x+488,373,121,101,A[28:38,526:591])
    k=x+(518 if x==819 else 0)
    line(k,487,k+91,487,8)
label(14,347,"通道",26,"center",rot=90)
label(189,489,"5 毫秒",24)
tile(605,487,92,12,np.linspace(-3,3,200)[None,:])
for j,s in enumerate(["−2","0","2"]):
    x=620+31*j
    line(x,499,x,505)
    label(x,519,s,22,"center")
# 两组各 30 个代表性模板。
for group,(y0,title) in enumerate([(645,"简单模板（30/45,960）"),(875,"学习得到的模板（30/669）")]):
    label(87,y0-27,title)
    for j in range(30):
        z,t=np.mgrid[:10,:48]
        zz=z-(rng.uniform(1,8) if group else 5)
        shift=rng.uniform(-.43,.43)*zz+rng.normal(0,.72,(10,1)) if group else 0
        widths=[1.4,2.8,1.8,1.5,1.9,3.2,2,2.7,1.9,1.3]
        scale=([1.3,.45,4.6,2,2.2,.5,1.1,.45,1.2,3.4,.5,4,1.5,1.5,5,.9+4,.5,1.2,5,3,6,1.7,.5,5,1.3,2,5,6,2,5][j] if not group else rng.uniform(1.3,4.8))
        amp=rng.uniform(.2,1,(10,1))
        amp[5]=1
        a=amp*6*pulse(t-rng.uniform(14,19),zz,widths[j%10],scale,shift)
        if j in (1,5,8,12,20,26) and not group: a=-a
        if group: a+=gaussian_filter1d(rng.normal(0,.36,a.shape),1,axis=1)
        tile(87+62*(j%10),y0+50*(j//10),51.5,41.5,a)

# 簇参数依次是中心、横纵标准差和方向角。
def cloud(x,y,s,t,a=0,count=None,tail=4.6):
    count=count or int(s*t*5)
    v=rng.normal(size=(2,count))
    v=v[:,np.sum(v*v,axis=0)<tail]
    c,d=np.cos(np.deg2rad(a)),np.sin(np.deg2rad(a))
    return np.array([[x],[y]])+np.array([[s*c,-t*d],[s*d,t*c]])@v
groups=[
[(900,704,18,14,18),(933,680,13,10),(844,786,11,9),(870,852,17,16),(816,902,15,16),(942,829,14,13),(934,802,8,6),(899,881,7,8),(894,915,7,7),(1053,818,21,24,-32),(1089,680,12,10),(1073,699,22,12,-10),(1154,789,7,9),(1065,872,10,6),(1003,895,8,7),(974,921,5,6),(908,995,19,14),(898,1039,9,9),(1047,952,15,4,31),(1024,997,9,6,30),(1033,1016,12,4,56),(1108,968,13,13),(1121,924,5,3,44)],
[(1342,711,21,25,26),(1512,685,22,13,-10),(1548,683,8,4),(1591,749,16,13),(1595,781,8,6),(1455,795,23,19,-20),(1282,855,19,19),(1342,897,16,16),(1334,956,11,11),(1418,907,18,17),(1550,845,10,9),(1555,925,22,18),(1471,1020,18,15)],
[(1924,677,16,10,13),(1962,679,8,3,12),(1807,746,18,17,-25),(1816,716,9,6,-25),(2000,770,19,16,19),(2100,716,11,10,28),(2109,746,5,5),(2082,760,3,1,-35),(1920,848,15,18,36),(2044,860,9,8),(1856,893,19,20,-19),(1768,922,19,21,15),(1876,956,12,10),(2045,949,19,22,-23),(1942,1034,13,11,-13)]]
for i,(x,title,params) in enumerate(zip([775,1223,1684],["简单模板提取的特征","学习所得模板提取的特征","扣除背景后提取的特征"],groups)):
    label(x,618,title)
    points=[cloud(*p,tail=6.8 if i<2 else 4.7) for p in params]
    if i<2:
        for _ in range([80,145][i]):
            a,b=params[rng.integers(len(params))][:2]
            r=rng.uniform(14,58)
            theta=rng.uniform(0,6.28)+np.linspace(0,rng.uniform(.2,1.35),rng.integers(6,35))
            arc=np.array([a+r*np.cos(theta),b+r*np.sin(theta)])+rng.normal(0,1.6,(2,len(theta)))
            points.append(arc[:,(arc[0]>x+10)&(arc[0]<x+397)&(arc[1]>667)&(arc[1]<1012)])
    u,v=np.hstack(points)
    ax.scatter(u,v,s=rng.uniform(1.2,3.0,len(u))**2,alpha=.49,color=grey,lw=0,rasterized=True)
line(783,998,783,1041,2)
line(782,1041,823,1041,2)
label(762,1018,"嵌入维度 2",17,"center",rot=90)
label(818,1062,"嵌入维度 1",17,"center")
label(87,1152,"脉冲分布（共 3,777,346 个脉冲，展示 75,546 个）")
# 底图按空间位置、离散程度、方向、模板范数构造混合分布。
centers=[(88,1215,9,15,0,18),(108,1289,15,11,-20,16),(200,1226,22,15,32,15),(256,1273,15,10,0,17),(298,1209,13,6,-51,27),(335,1193,11,10,0,18),(324,1263,13,19,18,16),(350,1291,13,11,30,18),(379,1299,12,10,0,16),(383,1240,6,16,0,27),(416,1265,11,10,0,16),(440,1210,11,19,0,16),(445,1276,11,11,0,17),(475,1298,12,11,0,17),(493,1262,7,12,0,26),(505,1207,7,13,36,24),(522,1297,10,4,-45,30),(544,1281,13,14,0,19),(552,1188,10,10,0,24),(574,1217,14,21,-35,16),(606,1312,13,10,-41,27),(658,1201,18,13,26,18),(650,1263,9,9,0,21),(714,1268,12,10,0,19),(725,1306,8,12,0,22),(752,1311,10,7,0,24),(772,1207,12,16,0,18),(778,1267,8,5,39,23),(834,1310,10,10,0,21),(860,1210,15,12,0,20),(860,1244,11,10,0,23),(902,1189,14,8,20,27),(958,1236,13,9,-28,23),(935,1303,10,9,0,18),(971,1300,16,13,32,18),(1011,1231,10,15,0,28),(1024,1202,15,9,17,16),(1016,1259,10,7,0,20),(1058,1220,11,9,0,19),(1075,1293,14,13,0,19),(1127,1208,13,13,0,17),(1155,1243,11,10,0,23),(1166,1288,13,13,0,17),(1410,1265,18,12,0,15),(1700,1239,16,11,27,15),(1757,1298,14,10,0,15),(1795,1217,7,10,0,24),(1868,1255,13,11,0,15),(1872,1295,5,6,0,30),(1890,1181,11,6,0,29),(1920,1191,7,8,0,27),(1951,1184,11,8,0,24),(1989,1269,14,15,0,15),(2043,1211,12,13,0,17),(2041,1292,8,8,0,25),(2104,1285,13,18,0,16),(2158,1260,10,14,0,17),(2161,1182,5,5,0,29)]
weights=np.array([.2 if p[0] in (1410,1757) else (1.5 if p[0]<1200 else 1)*(p[2]*p[3]**.7+32) for p in centers])
weights[[43,45]]= [16,8]
counts=rng.multinomial(75546,weights/weights.sum())
samples=[]
for (*p,m),n in zip(centers,counts):
    a=cloud(*p,count=3*n,tail=14)
    a=a[:,(a[0]>88)&(a[0]<2159)&(a[1]>1179)&(a[1]<1325)]
    samples.append(np.vstack([a[:,rng.choice(a.shape[1],n,replace=a.shape[1]<n)],rng.normal(m, .6 if m in (15,30) else 3.2,n)]))
u,v,h=np.hstack(samples)
ax.scatter(u,v,c=h,s=2.5,cmap=norm,vmin=15,vmax=30,lw=0,alpha=.16,rasterized=True)
box(87,1178,2073,148)
for j in range(800,1401,100):
    x=317+(j-800)*2.88
    line(x,1326,x,1334)
    label(x,1353,f"{j:,}",23,"center")
for j,y in [(20,1307),(40,1233)]:
    line(79,y,87,y)
    label(72,y,str(j),23,"right")
label(1124,1392,"深度（微米）",25,"center")
label(14,1252,"横向（微米）",23,"center",rot=90)
label(1345,1190,"模板范数",21,"right")
tile(1354,1184,230,17,np.linspace(15,30,256)[None,:],norm,(15,30))
for x,s in zip((1358,1470,1584),("15","21","30")):
    line(x,1201,x,1206)
    label(x,1218,s,18,"center")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

