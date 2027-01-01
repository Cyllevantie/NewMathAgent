# -*- coding: utf-8 -*-
"""按参考图估读的示意数据。散点、谱线细节和噪声均为合成数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.ticker import StrMethodFormatter, FixedLocator, NullFormatter

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus": False, "svg.fonttype": "none",
                     "mathtext.fontset": "stix", "font.size": 8, "axes.linewidth": .65,
                     "xtick.major.width": .65, "ytick.major.width": .65})
def colors():
    base = ["#808080","#ff0000","#000000","#705562","#ec5359","#00afa5","#2896ed"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        base = [p[i%len(p)] for i in (4,0,3,5,0,1,2)]
    if os.getenv("NMA_FIG_CMAP"):
        cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        base[0],base[3],base[5] = cm(.35),cm(.18),cm(.75)
    return base

gray,red,black,model,obs,main,hot = colors()
rng = np.random.default_rng(8621)
fig = plt.figure(figsize=(1600/144,942/144))
def panel(x,y,w,h):
    return fig.add_axes([x/1600,1-(y+h)/942,w/1600,h/942])
for letter,x,y in [('A',66,17),('B',66,500),('C',761,17)]:
    fig.text(x/1600,1-y/942,letter,weight='bold',fontsize=13.5,va='center')

a = panel(86,38,579,357)
a.set(xlim=(-.5,4),ylim=(13,-1),xlabel='蓝红色指数',ylabel=r'$M_{\mathrm{G}}$')
a.tick_params(labelsize=10,pad=6)
a.xaxis.label.set_size(14)
a.yaxis.label.set_size(16)
a.xaxis.labelpad=1
a.yaxis.labelpad=1
a.xaxis.set_major_formatter(StrMethodFormatter('{x:.1f}'))
ridge = PchipInterpolator([-.5,0,.6,1,1.6,2,2.5,3,3.6,4.5],
                         [-2,1,3.1,5.55,7.4,8.25,9.8,11.1,13.5,16])
cloud=[]
for mu,s,n in [(.68,.34,2600),(1.1,.38,3700),(2.2,.44,11500),(2.67,.34,23200),(3,.33,11000)]:
    x=rng.normal(mu,s,n)
    delta = rng.normal(0,.31+.17*(x>2.1),n)
    delta -= (rng.random(n)<.22)*rng.uniform(.35,1,n)
    cloud.append((x,ridge(x)+delta))
for x,y,sx,sy,k,n in [(1.15,1.75,.08,1.1,-7,230),(1.15,.47,.065,.22,0,100),
                        (.85,7.8,.11,1.25,-.8,340),(1.55,7.8,.51,1,2.7,1050),
                        (1.45,10.7,.51,.95,0,245),(-.17,11.34,.28,.34,3.5,395),
                        (2.8,10.6,.69,.85,1.3,630),(.95,5,.55,3,0,90)]:
    dx=rng.normal(0,sx,n)
    cloud.append((x+dx,y+k*dx+rng.normal(0,sy,n)))
a.scatter(*np.hstack(cloud),s=1.56,color=gray,lw=0)
a.scatter(1.1,1.8,marker='*',s=118,color=red,label='目标 J0008+0128')
a.legend(loc='upper right',fontsize=10,borderpad=.35,handletextpad=.55)

# 三段局部吸收线的位置和深度，以面板坐标标定。
lines=[
[(90,22),(100,11),(107,42),(157,19),(177,18),(226,32),(235,42),(247,20),(265,28),(272,24),(297,15),(302,19),(316,41),(326,53),(337,18),(360,12),(415,14),(444,32),(451,16),(456,55),(468,23),(505,43),(532,18),(542,31),(572,64),(613,62),(662,10)],
[(94,25),(122,25),(130,60),(135,29),(141,38),(156,13),(166,11),(187,19),(249,36),(260,44),(268,34),(335,57),(375,12),(380,30),(396,33),(423,13),(446,23),(469,73),(490,30),(499,52),(550,34),(589,48),(631,22)],
[(128,41),(170,71),(179,31),(189,51),(198,77),(227,39),(243,11),(251,29),(255,41),(264,56),(276,30),(298,17),(305,42),(324,22),(334,30),(342,66),(421,14),(430,21),(438,13),(449,18),(520,21),(539,43),(566,17),(574,15),(585,19),(614,39),(665,44)]]
for i,(start,top,bottom,baseline,scale) in enumerate([(15500,518,620,529,241),(16000,645,747,661,240),(16500,773,875,792,375)]):
    b=panel(87,top,578,bottom-top)
    p=np.linspace(87,665,1157)
    x=start+(p-87)*150/578
    depth=1.8*np.sin(p*.035)+1.3*np.cos(p*.079)
    for center,amp in lines[i]+list(zip(rng.uniform(87,665,135),rng.uniform(1,7,135))):
        depth+=amp*np.exp(-.5*((p-center)/rng.uniform(1.05,2.35))**2)
    fit=1+( [535,668,799][i]-baseline-depth)/scale
    noise=np.interp(p,np.arange(87,666,1.4),rng.normal(0,1.65,len(np.arange(87,666,1.4))))
    b.plot(x,fit+noise/scale,color=black,lw=1.45)
    b.plot(x,fit,color=red,lw=.69)
    b.set(xlim=(start,start+150),ylim=(1+([535,668,799][i]-bottom)/scale,1+([535,668,799][i]-top)/scale))
    b.set_xticks(np.arange(start,start+150,20))
    b.set_yticks([.8,.9,1] if i==2 else [.8,1])
    b.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
    b.tick_params(labelsize=7.6,length=2.5,pad=2)
fig.text(.018,.263,'归一化通量',rotation=90,va='center',ha='center',fontsize=14)
fig.text(.235,.023,'波长 (Å)',ha='center',va='center',fontsize=14)

# 参考图横坐标按波长的自然对数缩放，三行采用同一套拟合和测量。
def wave(u):
    return np.exp((np.asarray(u)-1251)/202.6)
u=np.linspace(785,1596,8111)
def spectrum(knots,regions):
    px,py=np.array(knots).T
    y=np.interp(u,px,py)
    valid=(u>=px[0])&(u<=px[-1])
    y[valid]=PchipInterpolator(px,py)(u[valid])
    y[~valid]=np.nan
    for low,high,n,s in regions:
        for c,t in zip(rng.uniform(low,high,n),rng.exponential(s,n)):
            m=np.abs(u-c)<1.8
            y[m]+=t*np.exp(-((u[m]-c)/rng.uniform(.12,.63))**2)
    return y
m=spectrum([(873,519),(891,474),(904,419),(923,361),(936,302),(940,304),(949,282),(954,283),(959,290),(965,258),(970,268),(976,217),(978,217),(984,166),(990,192),(992,197),(1002,131),(1007,139),(1013,112),(1027,102),(1044,87),(1052,80),(1062,87),(1066,70),(1081,65),(1090,57),(1114,52),(1155,46),(1200,47),(1251,51),(1300,58),(1351,65),(1373,73),(1407,88),(1426,101),(1452,112),(1500,134),(1562,168),(1596,188)],
[(1006,1065,210,10),(1065,1086,65,7),(1086,1148,100,2.2),(1148,1235,100,1.15),(1290,1419,50,1.25),(1419,1430,25,2)])
m+=rng.normal(0,.57,len(u))*np.where(u<1006,.16,np.where(u<1237,1,.34))
g=spectrum([(796,602),(803,587),(807,478),(814,473),(820,518),(824,595),(831,419),(842,373),(860,357),(910,352),(962,357),(1000,353),(1048,352),(1056,320),(1080,325),(1150,343),(1250,372),(1325,398),(1410,431),(1596,504)],
[(804,819,62,10),(831,845,38,18),(845,998,250,4),(998,1048,95,.6),(1048,1057,20,10),(1216,1235,20,4),(1336,1362,20,3),(1430,1596,33,1.35)])
for c in [1057,1060,1064,1070,1082,1105,1166,1235,1242,1252,1269,1343,1348,1352,1357,1363,1372,1378,1386,1408]:
    g+=max(7,359-np.interp(c,u,g))*np.exp(-((u-c)/.36)**2)
cool=spectrum([(877,878),(887,867),(896,823),(911,794),(930,765),(938,729),(955,711),(966,728),(978,695),(985,684),(994,706),(1004,674),(1032,663),(1056,656),(1070,650),(1150,646),(1250,655),(1350,670),(1435,692),(1596,741)],
[(885,925,98,7),(932,1065,347,10),(1065,1115,43,4),(1115,1235,61,1.7),(1235,1596,45,2.3)])
h=spectrum([(800,894),(804,829),(810,840),(824,918),(840,816),(847,810),(852,822),(857,796),(869,795),(878,799),(887,795),(980,801),(1052,807),(1079,797),(1134,807),(1200,822),(1300,847),(1406,876),(1596,937)],[])
for c,t in [(1058,8),(1063,13),(1070,20),(1082,23),(1105,21),(1166,14),(1241,7),(1378,4)]:
    h+=t/(1+((u-c)/1.05)**2)
points=np.array([954.5,1115.5,1200.5,1294.5,1352.5,1407.5,1497.5,1561.5])
flux=lambda y:10.**(-10-(np.asarray(y)-63)/84.5)
for i,(y0,origin,dy) in enumerate([(38,63,84.5),(317,395,66.9),(596,619,49.5)]):
    ax=panel(785,y0,811,279)
    ax.set(xscale='log',yscale='log',xlim=wave([785,1596]),ylim=10.**(-10-(np.array([y0+279,y0])-origin)/dy))
    ax.yaxis.set_major_locator(FixedLocator(10.**np.arange([-13,-13,-15][i],[-9,-8,-9][i])))
    if i==1:
        ax.get_yticklabels()[-1].set_verticalalignment('top')
    ax.set_ylabel(r'$\lambda F_\lambda$ (尔格 厘米$^{-2}$ 秒$^{-1}$)',fontsize=13,labelpad=2)
    ax.xaxis.set_major_locator(FixedLocator([1,2,3,4,5]))
    ax.xaxis.set_major_formatter(StrMethodFormatter('{x:g}'))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.tick_params(labelbottom=i==2,length=2.5,pad=3)
    ax.tick_params(which='minor',length=1.4)
    ax.plot(wave(u[u<=1562]),flux(m[u<=1562]),color=model,lw=1.43)
    if i==1:
        ax.plot(wave(u),10**(-10-(g-395)/66.9),color=main,lw=.8,label=r'主序星，质量为太阳的 2.2 倍')
    if i==2:
        ax.fill_between(wave([862,881]),4.5e-15,4.4e-15*10**.96,color='#ececec')
        ax.arrow(wave(872),4.5e-15,0,-3.45e-15,head_width=.011,head_length=7e-16,length_includes_head=True,color='#b4b4b4')
        ax.hlines(4.5e-15,*wave([864,880]),color='#b4b4b4')
        ax.plot(wave(u),10**(-10-(cool-619)/49.5),color=main,lw=.8,label='2 颗主序星（各为太阳质量的 1.1 倍）')
        ax.plot(wave(u),10**(-10-(h-619)/49.5),color=hot,lw=1.5,label='2 颗白矮星（各为太阳质量的 1.1 倍，12000 K）')
        ax.set_xlabel('波长 λ (μm)',fontsize=14,labelpad=1)
    if i:
        ax.legend(loc='lower right',fontsize=9,borderaxespad=.5,handlelength=2)
    yp=flux([261,59,48,57,67,89,132,168])
    xl=wave([920,1056,1161,1281,1336,1396,1476,1537])
    xr=wave([984,1162,1234,1308,1367,1419,1517,1583])
    ax.errorbar(wave(points),yp,xerr=[wave(points)-xl,xr-wave(points)],fmt='s',ms=6,color=obs,elinewidth=1.1,zorder=5)
    ax.vlines(wave(points[0]),0,flux(229),lw=1.1,color=obs)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.025,facecolor="#FFFFFF")
plt.close(fig)


