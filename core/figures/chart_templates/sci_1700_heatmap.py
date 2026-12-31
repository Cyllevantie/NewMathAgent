# -*- coding: utf-8 -*-
"""多面板特征统计示例。曲线和分布由图中估读的控制点重建。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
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
rng = np.random.default_rng(8859)
cname = os.getenv("NMA_FIG_CMAP","").strip()
cmap = plt.get_cmap(cname or "gray_r")
ink, spot, guide, shade, secondary = "#050505","#ff0000","#00b050","#c5c5c5","#999999"
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    ink,spot,guide,shade,secondary=[pal[i%len(pal)] for i in range(5)]
    if not cname:
        cmap=matplotlib.colors.LinearSegmentedColormap.from_list("ramp",["white",ink])
elif cname:
    ink,spot,guide,shade,secondary=[cmap(v) for v in (.14,.9,.7,.55,.35)]

W,H=3091,1645
fig=plt.figure(figsize=(W/180,H/180))
canvas=fig.add_axes([0,0,1,1])
canvas.set(xlim=(0,W),ylim=(H,0))
canvas.axis("off")

def label(x,y,s,size=38,align="center",rot=0,bold=False):
    fig.text(x/W,1-y/H,s,fontsize=size*.4,ha=align,va="center",rotation=rot,
             fontweight="bold" if bold else "normal",linespacing=1.1)

def line(x,y,w=6.3,c=ink,**kw):
    canvas.plot(x,y,color=c,lw=w*.4,solid_capstyle="butt",**kw)

def panel(x,y,r,b,ylim,yt,ylabel,xt=(0,90,180),xlabel="位置 (cm)",offset=87,long=False):
    ax=fig.add_axes([x/W,1-b/H,(r-x)/W,(b-y)/H])
    ax.set(xlim=(xt[0],xt[-1]),ylim=ylim,xticks=xt,yticks=yt)
    ax.set_xticklabels([str(t) for t in xt])
    ax.spines[["top","right"]].set_visible(False)
    for sp in ax.spines.values():
        sp.set_linewidth(2.55)
    ax.tick_params(width=2.4,length=7 if long else 3.6,labelsize=14.5,pad=3)
    label(x-offset,(b+y)/2,ylabel,40,rot=90)
    label((x+r)/2,b+(92 if long else 90),xlabel,42)
    return ax

def interp(a,n):
    return np.interp(np.linspace(0,len(a)-1,n),np.arange(len(a)),a)

def trace(ax,heights,errors,ref,scale,noise=0,smooth=False,mark=None):
    n=100 if noise else len(heights)
    x=np.linspace(*ax.get_xlim(),n)
    y=interp(heights,n)+rng.normal(0,noise,n)
    e=interp(errors,n)*rng.normal(1,.105,n)
    if smooth:
        xx=np.linspace(x.min(),x.max(),400)
        y=PchipInterpolator(x,y)(xx)
        e=np.interp(xx,x,e)
        x=xx
    y=(ref-y)/scale
    ax.fill_between(x,y-e/scale,y+e/scale,color=shade,lw=0)
    ax.plot(x,y,lw=2.55,color=ink)
    if mark is not None:
        ax.axvline(mark,color=guide,dashes=(2,2),lw=1.25)

for letter,x,y in zip("CDEFGHIJKL",[100,638,1162,1664,2160,2558,636,1436,2276,96],[98]*6+[1001]*3+[1160]):
    label(x,y,letter,60,bold=True)
for x,s in zip([340,843,1380,1880,2351],["脉冲频率","信号值","信号斜坡","周期分量","平台段"]):
    label(x,128,s,42)

# 每行由若干峰的中心位置、强度及宽度表示。
peaks=[
[0,78,6,33,13,16],[],[0,89,23,90,49,18,177,50,21],[9,111,17,111,41,16],
[12,210,21,50,64,15],[12,103,17,174,71,22],[18,177,14,72,68,12,123,48,12],
[24,164,19,84,59,16,121,32,20],[],[24,131,23,76,54,18,177,36,8],
[45,134,43,99,74,22],[36,76,13],[57,129,30,114,56,9],[39,243,18],
[51,144,54,114,43,13],[63,111,16],[0,62,6,63,82,17,174,64,15],[69,90,24],
[69,255,26,138,181,12],[72,340,23],[6,47,6,78,160,22],[78,166,34],
[90,215,45,176,118,33],[84,56,18],[93,98,26,155,80,33],[],
[102,69,26,162,50,19],[102,64,12],[108,87,23,177,42,7],[108,223,21,75,104,17],
[105,53,19,177,36,5],[30,23,9,117,120,23],[147,110,29],[135,80,10],
[120,152,27,55,49,15],[120,103,22],[45,23,7,141,204,23],[141,40,10],
[138,183,16],[144,143,23],[150,125,16],[150,89,19],[165,154,11,112,42,25],
[0,128,9,165,290,11],[168,23,12],[168,117,22,112,51,13]]
z=np.linspace(0,180,120)
matrix=np.zeros((46,len(z)))
for i,row in enumerate(peaks):
    for pos,height,width in np.reshape(row,(-1,3)):
        matrix[i]+=height*np.exp(-.5*((z-pos)/width)**2)
    matrix[i]+=gaussian_filter1d(rng.normal(0,17,len(z)),3)
heat=fig.add_axes([176/W,1-1118/H,305/W,942/H])
heat.pcolormesh(np.linspace(0,180,121),np.arange(47)+.5,np.clip(matrix,0,255)*20/255,cmap=cmap,vmin=0,vmax=20,rasterized=False)
heat.set(ylim=(46.5,.5),xticks=[0,90,180],yticks=[1,46])
heat.spines[["top","right"]].set_visible(False)
for sp in heat.spines.values(): sp.set_linewidth(2.5)
heat.tick_params(length=6,width=2.5,labelsize=14.5)
label(135,647,"单元编号",41,rot=90)
canvas.pcolormesh([501,526],np.linspace(262,496,27),np.linspace(20,0,26)[:,None],cmap=cmap,vmin=0,vmax=20)
label(518,207,"20\nHz",36)
label(514,528,"0")
line([501,526],[498,498],1.4)
# 上排三个信号图。
for x in [930,1421,1950]:
    line([x,x],[167,432],3.1,guide,dashes=(2,2))
x=np.arange(666,1084,.5)
y=interp([433,415,413,417,404,409,405,384,393,374,381,367,376,381,385,400,396,408,431],len(x))
y+=gaussian_filter1d(rng.normal(0,13,len(x)),1.4)
for p in [748,802,833,847,870,878,882,891,901,916,923,929,935,943,946,961,973,987]:
    y-=(24 if p<820 else rng.uniform(177,205))*np.exp(-.5*((x-p)/(2 if p<820 else .46))**2)
    y-=11*np.exp(-.5*((x-p-1.3)/1.5)**2)
line(x,y,4.4)
label(643,380,"−67 mV",36)
line([627,648],[423,423])
line([778,778],[199,265])
label(746,237,"20 mV",36,rot=90)
line([1046,1186],[318,318])
label(1113,286,"2 s")
x=np.arange(1162,1576)
y=interp([413,385,386,380,370,379,326,314,305,289,318,330,352,377,420],len(x))
y+=gaussian_filter1d(rng.normal(0,1,len(x)),1.4)*interp([16,10,14,27,31,17,10],len(x))
for p,v in [(1242,42),(1296,50),(1340,37),(1410,33),(1438,80)]:
    y-=v*np.exp(-.5*((x-p)/1.65)**2)
line(x,y,4.6)
line([1484,1484],[194,256],4.5)
label(1511,228,"10 mV",36,rot=90)
line([1124,1150],[402,402])
line([1682,1682],[301,363])
label(1653,335,"5 mV",36,rot=90)
x=np.arange(1696,2115)
osc=gaussian_filter1d(rng.normal(size=len(x)),3.2)
amp=interp([14,10,16,23,46,14,20,15],len(x))
u=amp*(np.sin(x*.68+osc*3)+osc*2.2)
line(x,349+u,3.2,secondary)
line(x,305+.58*u-81*np.exp(-.5*((x-1973)/4.3)**2),3.3)
# 平台段叠加快、慢信号。
x=np.arange(2169,2493,.5)
y=PchipInterpolator([2169,2203,2216,2237,2246,2250,2261,2270,2276,2287,2294,2306,2319,2335,2368,2406,2440,2455,2476,2492],
 [408,387,390,383,371,374,353,362,354,311,287,325,285,345,379,391,381,387,383,390])(x)
line([2175,2396],[330,330],3.1,secondary,dashes=(2,2))
raw=y+gaussian_filter1d(rng.normal(0,3,len(x)),2)
for p,height in [(2244,210),(2259,186),(2278,155),(2286,87),(2294,48),(2311,119),(2320,39)]:
    raw-=height*np.exp(-.5*((x-p)/.92)**2)
    raw+=18*np.exp(-.5*((x-p-2.3)/1.35)**2)
line(x,raw,4.9)
line(x,y,3.1,spot)
line([2413,2413],[233,311])
label(2437,270,"20 mV",36,rot=90)
label(2197,281,"−35\nmV",35)
line([2246,2336],[402,402])
label(2292,426,"50 ms",36)

speed="速度 (cm/s)"
rate="脉冲频率 (Hz)"
a=panel(2659,148,2984,417,(0,40),range(0,41,10),speed,offset=93)
trace(a,[361,311,296,271,251,260,259,247,216,222,217,220,201,199,202,203,205,202,209,206,208,197,197,204,205,214,218,214,217,232,230,245,254,281,286,347],[14,12,12,10,10,9,10],417,6.725,2.5)
label(2675,385,"46 个单元",36,"left")
label(857,543,"脉冲频率",42)
a=panel(673,568,1032,816,(0,25.5),[0,10,20],"Hz",offset=82)
a.set_yticks([5,15,25],minor=True)
a.tick_params(which="minor",width=2.4,length=3.6)
trace(a,[812,815,816,816,816,816,816,816,816,816,816,816,814,805,792,781,779,780,786,793,796,792,780,762,740,722,711,708,712,705,694,683,673,665,655,648,645,642,646,646,653,649,659,678,704,727,742,754,762,768,769,774,781,788,792,790,789,792,799,805],[1,2,2,1,5,17,14,10,26,25,17,21,24,24,32,21,24,23,19,15],816,9.73,smooth=True,mark=121)
label(686,605,"共 18 轮",36,"left")
a=panel(1188,576,1534,819,(-70,-49.5),[-70,-60,-50],"mV",offset=105)
a.set_yticks([-65,-55],minor=True)
a.tick_params(which="minor",width=2.4,length=3.6)
trace(a,[798,797,796,792,787,782,781,781,783,786,788,786,779,772,770,773,774,771,766,759,754,751,747,735,720,703,694,685,676,662,651,643,639,635,625,616,607,606,603,596,597,606,614,617,625,638,648,664,674,678,690,703,714,720,733,756,780,795],[12,11,10,7,8,8,9,7,8,7,10,12,17,19,18,19,17,18,20],-10.76,11.854,smooth=True,mark=125)
label(1380,791,"共 18   轮",36)
a=panel(1700,573,2062,821,(1,6),[1,3,5],"mV",offset=64)
a.set_yticks([2,4],minor=True)
a.tick_params(which="minor",width=2.4,length=3.6)
trace(a,[778,775,776,780,783,789,783,781,779,774,768,762,763,764,764,767,761,744,727,723,732,738,729,703,672,664,678,687,688,688,672,647,632,643,649,644,647,651,652,654,667,691,711,704,686,684,699,721,741,756,763,752,736,732,741,752,761,765,765,765],[9,10,12,13,16,16,21,17,36,26,29,42,40,39,28,32,19,24,32,12],870.6,49.6,smooth=True,mark=121)
label(1895,790,"共 18   轮",36)
a=panel(2239,580,2433,816,(0,7),[0,7],"计数",[0,.3],"持续时间 (s)",61)
a.set_yticks(np.arange(1,7),minor=True)
a.set_xticks([.1,.2],minor=True)
a.tick_params(which="minor",width=2.4,length=3.6)
a.stairs([4,7,4,7,3,2,2,2,3,2],np.linspace(.003,.06,11),fill=True,facecolor=secondary,edgecolor=ink,lw=1.25)
a.bar(.159,1.1,width=.01,color=secondary,edgecolor=ink,lw=1.25)
label(2270,629,"32.8 ± 5.2 ms\n37.2 ± 3.1 mV\n4.6 ± 0.7 / 百次\n46 个单元",32,"left")
a=panel(2659,554,2989,821,(1,5),[1,2,3,4,5],rate,[0,10,20,30,40],speed,85)
x=np.r_[8.4,10.1,12.4,13.5,14.2,rng.uniform(15,25,20),rng.uniform(25,30,23),rng.uniform(30,33,34)]
y=1.13+.097*x+rng.normal(0,.21,len(x))
y[:5]=[2.44,2.46,2.48,2.28,2.53]
y[x>30]+=0.11
a.scatter(x,np.minimum(y,4.65),s=14,color=ink)
a.plot([8.4,33],[1.85,4.23],color=secondary,lw=2.5)
label(2675,595,"p = 5.4e-36\nr = 0.90",36,"left")

a=panel(174,1229,514,1459,(0,8),[0,2,4,6,8],"计数",offset=81)
a.tick_params(axis="y",length=7)
a.plot(np.arange(9,180,18),[5,6,4,4,5,3,5,6,3,5],lw=2.55,color=ink)
a=panel(780,1024,1355,1459,(0,7),[0,2,4,6],rate,offset=88,long=True)
trace(a,[1307,1295,1289,1280,1258,1244,1259,1252,1241,1236,1213,1203,1181,1173,1186,1185,1178,1180,1207,1191,1181,1199,1201,1184,1193,1215,1214,1213,1221,1244,1257,1266,1263,1290,1321],[38,35,40,43,56,51,42,42,54,55,51,52,52,66,65,61,59,48,43,44,42,57,51,48,44,38,48,39,42,46,48,33],1459,435/7,5)
a=panel(1577,1023,2145,1458,(-62,-54),[-62,-58,-54],"信号斜坡 (mV)",offset=112,long=True)
a.set_yticks([-60,-56],minor=True)
a.tick_params(which="minor",width=2.4,length=7)
trace(a,[1259,1269,1260,1251,1239,1220,1225,1223,1230,1226,1227,1218,1221,1224,1207,1195,1200,1186,1187,1177,1174,1180,1169,1171,1163,1170,1162,1174,1174,1184,1193,1181,1187,1194,1196,1206,1216,1212,1225,1231,1243],[39,42,43,43,45,44,42,41,41,39,40,40,43,42,42,40,41,40,41,42,41,38,39,37,40,42,42,43],-1912.25,435/8,3.5)
a=panel(2386,1017,2961,1455,(0,3),[0,1,2,3],"周期振幅 (V)",offset=78,long=True)
trace(a,[1148,1125,1139,1126,1135,1118,1109,1104,1112,1120,1125,1114,1126,1127,1130,1106,1109,1113,1111,1108,1093,1105,1097,1094,1098,1098,1091,1107,1098,1094,1085,1095,1090,1093,1094,1099,1111,1102,1109,1091,1105,1113,1101,1112,1114,1108,1102,1103],[15,16,19,15,14,14,15,16,15,18,18,17],1455,146,4)
for x in [185,806,1602,2406]:
    label(x,1425,"n = 46",36,"left")

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

