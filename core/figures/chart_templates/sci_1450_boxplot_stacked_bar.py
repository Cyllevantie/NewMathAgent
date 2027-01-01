# -*- coding: utf-8 -*-
"""分组响应分布及构成。统计量与散点根据出版图估读，不代表原始测量。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, PathPatch, FancyArrowPatch
from matplotlib.path import Path as Curve
from matplotlib.colors import to_rgb

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def _resolve_colors():
    colors = ["#e6e6e6","#e99286","#ad5c4b","#fff9db","#eac99d","#abb6c9","#88a0cb","#aaa9a7","#656563","#8bcea9","#668c73"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i%len(p)] for i in (8,1,0,4,3,5,2,7,9,6,1)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.96,11))
    return colors

c = _resolve_colors()
rng = np.random.default_rng(8998)
W,H = 1800,1798
fig = plt.figure(figsize=(W/120,H/120))
canvas = fig.add_axes([0,0,1,1],frameon=False)
canvas.set(xlim=(0,W),ylim=(H,0),xticks=[],yticks=[])
def label(x,y,s,size=18,ha="center",rot=0,**kw):
    canvas.text(x,y,s,fontsize=size*.6,ha=ha,va="center",rotation=rot,**kw)
def line(x,y,color="black",lw=1.6,**kw):
    canvas.plot(x,y,color=color,lw=.6*lw,solid_capstyle="butt",**kw)
def arrow(points,color):
    x,y = np.transpose(points)
    line(x[:-1],y[:-1],color,1.5,ls=(0,(4,3)))
    canvas.add_patch(FancyArrowPatch(points[-2],points[-1],arrowstyle="simple,head_length=7,head_width=6,tail_width=0.01",mutation_scale=1,color=color,lw=0))
    line(x[-2:],y[-2:],color,1.5,ls=(0,(4,3)))
def bracket(a,b,y,txt):
    line([a,a,b,b],[y+5,y,y,y+5])
    label((a+b)/2,y-8,txt,14)
def key(x,y,names,colors,hatch=False):
    for i,(name,col) in enumerate(zip(names,colors)):
        yy=y+23*i
        canvas.add_patch(Rectangle((x,yy-7),14,14,facecolor=c[col],edgecolor='k',lw=.95,hatch='//' if hatch else None))
        label(x+17,yy,name,17,'left')
def axes(x,y,w,h,xlim,ylim,ticks,log=False):
    a = fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    a.patch.set_visible(False)
    a.spines[['right','top']].set_visible(False)
    a.spines[['left','bottom']].set_linewidth(1)
    if log:
        a.set_yscale('log')
        a.minorticks_off()
    a.set(xlim=xlim,ylim=ylim,yticks=ticks)
    a.tick_params(length=6,width=1,pad=2,labelsize=10.6)
    a.set_axisbelow(True)
    a.yaxis.grid(color='#f5f6f7',lw=1,zorder=-1)
    return a

def box(a,x,col,q,pts,width=.7,tri=0):
    """上下四分位与中位数，独立显示每个观测。"""
    lo,med,hi=q
    a.add_patch(Rectangle((x-width/2,lo),width,hi-lo,facecolor=c[col],edgecolor="black",lw=1))
    a.plot([x-width/2,x+width/2],[med,med],lw=1.95,color="black",solid_capstyle='butt')
    if len(pts):
        a.scatter(x+rng.normal(0,.014,len(pts)),pts,s=31,facecolors=[c[col]],edgecolors='k',lw=.95,clip_on=False,zorder=4)
    if tri:
        a.scatter(x+rng.normal(0,.07,tri),np.full(tri,1.1e-4),s=41,marker='^',alpha=.33,facecolors=[c[col]],edgecolors='k',lw=.9,zorder=5)

for ch,x,y in zip("ABCDEFGHIJKL",[41,41,41,41,1050,1050,1050,1589,1050,1456,16,924],[15,361,708,1056,15,361,730,730,1106,1106,1442,1442]):
    label(x,y,ch,31,fontfamily="Arial")
# 示意图的外轮廓、内部纹路与不同响应区域
def schema(row,x,y):
    rim=['#b54b35','#b7b7b7','#b7b7b7','#b7b7b7'][row]
    fill=['#de948b','#dddddd','#dddddd','#d1d1d1'][row]
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CMAP') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        rim=c[2+2*row]
        fill=c[1] if row==0 else c[0]
    pts=np.array([(69,6),(77,0),(87,3),(95,0),(106,9),(116,9),(124,15),(136,5),(141,20),(157,17),(153,35),(170,37),(156,63),(163,78),(150,85),(155,99),(142,102),(142,113),(130,120),(130,135),(119,140),(119,156),(99,154),(86,162),(72,155),(55,159),(49,143),(36,143),(35,124),(26,122),(32,107),(1,117),(13,92),(16,87),(11,78),(17,69),(11,57),(-5,37),(6,28),(16,33),(14,26),(30,23),(36,21),(26,2),(41,0),(48,6),(60,0),(69,6)])+[x,y]
    from scipy.ndimage import gaussian_filter1d
    from scipy.interpolate import splprep,splev
    sp,_=splprep(pts.T,s=4,per=True)
    path=Curve(gaussian_filter1d(np.array(splev(np.linspace(0,1,240),sp)).T,2.25,axis=0,mode="wrap"),closed=True)
    shape=PathPatch(path,fc=fill,ec=rim,lw=1.2)
    canvas.add_patch(shape)
    def patch(x0,y0,w,h,col,angle=0):
        o=Ellipse((x+x0,y+y0),w,h,angle=angle,fc=col,ec='none')
        o.set_clip_path(shape)
        canvas.add_patch(o)
    if row==1: patch(82,8,118,43,c[4])
    if row==2: patch(40,66,66,66,c[6])
    if row==3:
        for p,q,w,h in [(25,22,53,34),(117,40,68,32),(48,120,28,37),(93,116,36,35),(130,118,37,35),(89,150,71,27)]:
            patch(p,q,w,h,c[7],32 if p==117 else 0)
    for i in range(84):
        u,v=rng.uniform([0,2],[161,157])
        t=np.linspace(-1,1,24)
        stripe,=canvas.plot(x+u+4*np.sin(t*3+i),y+v+t*11,color='white',lw=rng.uniform(3.5,6.5),alpha=.19,solid_capstyle="round")
        stripe.set_clip_path(shape)
    line(x+74+4*np.sin(np.arange(151)/5),y+np.arange(151)+4,rim,1.45,alpha=.72)
    canvas.add_patch(PathPatch(path,fc="none",ec=rim,lw=.95))

for r,name in enumerate(["全部目标","顶部区域","侧部区域","其他区域"]):
    label(123,86+r*347,f"{name}特异响应\n记忆单元",18)
    schema(r,38,114+347*r)
arrow([(49,186),(5,186),(5,1167),(70,1167)],'#555555')
arrow([(5,1167),(5,1278),(70,1278)],'#555555')
arrow([(39,1278),(39,1308),(85,1308)],'#555555')
arrow([(49,195),(15,195),(15,878),(51,878)],c[6])
arrow([(46,204),(25,204),(25,472),(61,472)],c[4])
label(226,614,"记忆单元中特异响应单元的频率 (%)",18,rot=90)

# 各行记录以原图的对数刻度为基准，记录三条箱线与各点的纵向读数。
rows=[
[(247,267,282,[197,236,251,264,268,281,285,299]),(258,272,281,[195,215,243,249,258,264,272,283,296,293,306]),(245,263,271,[214,238,244,249,262,264,274,281,285,297]),
 (247,254,272,[202,241,251,256,268,282,284]),(119,127,144,[79,99,108,114,123,130,127,143,149,161,155,176]),(112,123,132,[101,105,113,120,127,134,141,156]),
 (239,259,272,[195,231,243,251,268,270,280,309]),(119,123,130,[108,110,119,126,133,129,143]),(102,110,119,[90,99,101,104,111,114,119,128,132])],
[(599,615,630,[584,646],6),(622,643,644,[555,616,628,642],18),(605,620,632,[576,609,604,630,632],13),
 (601,609,619,[602,596,616,626],4),(537,580,615,[443,516,521,524,541,556,562,576,582,590,608,615,634,644,654],2),(489,510,556,[451,477,487,496,506,514,526,528,551,560,569,565]),
 (597,620,637,[575,620,654],5),(554,568,590,[531,541,554,560,568,580,589,598,608,623],4),(459,465,467,[427,440,454,460,465,468,484,492,499,503])],
[(984,991,997,[978,1002],7),(954,995,997,[942,954,995,998],19),(996,997,998,[967,996],18),
 (969,977,986,[967,971,977,986,989],3),(892,900,920,[872,877,879,891,898,906,912,921,928,936,943],1),(870,888,922,[830,843,860,864,869,875,881,892,915,918,921,925,928,953]),
 (967,969,971,[965,972],5),(843,865,884,[795,794,829,837,843,853,861,871,876,882,889,909,919,945]),(798,804,820,[774,777,796,799,803,809,821,846,852,870,881])],
[(1281,1300,1320,[1228,1269,1285,1298,1303,1321,1319,1336]),(1294,1307,1317,[1226,1247,1279,1285,1294,1299,1306,1314,1320,1327,1333,1347]),(1281,1301,1311,[1247,1272,1276,1283,1292,1299,1306,1310,1319,1328,1333]),
 (1283,1288,1311,[1232,1282,1285,1291,1309,1318,1342]),(1156,1164,1183,[1121,1146,1151,1158,1162,1172,1180,1189,1196,1209]),(1161,1166,1171,[1143,1152,1158,1165,1171,1186,1183,1197]),
 (1272,1296,1317,[1225,1262,1277,1285,1306,1317,1351]),(1155,1164,1171,[1150,1154,1161,1166,1175,1179,1198]),(1154,1157,1159,[1137,1152,1156,1164,1171,1174])]]
rates=[[35243,44778,30880,19283,70,58,23418,58,32],[179131,642000,302494,223644,89186,9893,322482,61765,2489],[575939,740000,772000,385246,25676,16213,306262,7325,836],[35243,47158,37000,21037,104,110,26743,106,77]]
sig=[["ns","ns","***"],["ns","**","****"],["ns","ns","***"],["ns"]*3]
for r,(top,ref,step,power) in enumerate([(56,84,51.4,1),(403,437,73.15,-1),(750,809,64.8,-1),(1098,1109,53.9,1)]):
    def value(py):
        return 10.**(power+(ref-np.asarray(py))/step)
    for j,x in enumerate([292,528.5,765]):
        if not r: label(x+88,25,["第 -4 周","第 10 周","第 26 周"][j])
        a=axes(x,top,177,265,(-.6,2.6),(value(top+265),value(top)),10.**np.arange(-3 if power==1 else -4,power+1),True)
        a.set_xticks([0,1,2],["对照","低量","高量"] if r==3 else ['']*3)
        label(x-10,top-11,'1 比',12)
        for k,col in enumerate([0,1+2*r,2+2*r]):
            i=3*j+k
            z=rows[r][i]
            label(x+33+55.3*k,top-11,f'{rates[r][i]:,}',12)
            box(a,k,col,value(z[:3]),value(z[3]),.7,z[4] if len(z)>4 else 0)
        bracket(x+88.5,x+144,top+12,sig[r][j])
    key(908,top+200,["对照组","低量组","高量组"],[0,1+2*r,2+2*r])

def week(x0,x1,y,week):
    label((x0+x1)/2,y-15,f"第 {week} 周")
    for x in [x0,x1]: arrow([((x0+x1)/2,y-6),((x0+x1)/2,y),(x,y),(x,y+25)],"k")
week(1196,1346,49,10)
week(1495,1645,49,26)
label(1070,190,"单元数量",18,rot=90)
counts=[
[(0,0,1,[1]),(12,26,52,[0,2,6,11,14,16,36,41,46,54,67,86,139])],
[(78,79,79,[77,80]),(14,59,85,[8,10,12,16,24,43,54,62,70,73,78,87,98,113,115,143])],
[(3,9,17,[1,3,8,12,17,18,29,42,93]),(22,39,62,[12,14,19,22,28,31,39,42,62,64,69,96,116])],
[(35,104,132,[2,23,27,33,40,53,70,103,106,113,122,125,135,140,142,156]),(99,117,139,[24,31,51,92,99,110,117,130,136,140,142,166])]]
for j,x in enumerate([1131,1281,1430,1580]):
    a=axes(x,62,129,257,(-.6,1.6),(0,170),range(0,161,40))
    if j: a.tick_params(labelleft=False)
    a.set_xticks([0,1],['低量','高量'])
    for k,z in enumerate(counts[j]):
        box(a,k,3+j%2*2+k,z[:3],z[3])
label(1715,267,'区域',17,'left')
key(1715,289,['顶部','侧部'],[3,5],True)

# 带单侧误差线的降序条形
for j,(means,errs,names) in enumerate([
([29.2,25,23,19.3,15.4,11.4,11.1,9,8.9,7.5],[6.5,6.4,8.5,6.9,6.6,3.5,5.8,2.8,3.3,2.1],'2-5 1-69-2 2-70 3-43 3-23 1-24 3-30 1-2 1-69 3-33'),
([30.3,15.4,9.8,9.1,7.6,7.1,6.6,6.5,6.3,6.1],[4.5,4.2,1.7,3.4,3.8,1.8,3.9,3.4,2.9,3.5],'1-2 4-59 4-39 3-66 4-38-2 5-51 2-5 4-61 1-3 3-15')]):
    y=375+360*j
    label(1080,y+116,"主通道使用率 (%)",18,rot=90)
    a=axes(1131,y,434,232,(-.6,9.6),(0,40),range(0,41,10))
    a.bar(range(10),means,width=.7,facecolor=c[4+2*j],edgecolor='k',lw=1)
    a.set_xticks(range(10),names.split(),rotation=67,ha='right',rotation_mode='anchor',fontsize=9.2)
    for i,(m,e) in enumerate(zip(means,errs)):
        a.plot([i,i],[m,m+e],color='k',lw=1)
        a.plot([i-.11,i+.11],[m+e,m+e],color='k',lw=1)
label(1572,555,'区域',17,'left')
key(1572,577,['顶部','侧部'],[4,6])
gray="#a5a7aa"
canvas.add_patch(Rectangle((1606,712),189,279,fill=False,ec=gray,lw=.95,ls=(0,(4,3))))
arrow([(1172,822),(1582,822),(1605,822)],gray)
arrow([(1701,991),(1701,1063),(1275,1063),(1275,1102)],gray)
a=axes(1695,740,91,213,(-.6,1.6),(0,101),[0,25,50,75,100])
a.set_xticks([0,1],['低量','高量'])
label(1632,845,"通道 1-2 中目标类占比 (%)",17,rot=90)
box(a,0,9,(61,84,93),[0,53,64,78,91,94,98])
box(a,1,10,(9,76,96),[0,0,9,60,75,77,89,93,97,100])

label(1055,1256,"记忆单元中\n目标类单元占比 (%)",18,rot=90)
for j,x in enumerate([1131,1281]):
    label(x+69,1116,f"第 {10 if not j else 26} 周")
    a=axes(x,1154,139,205,(-.55,1.55),(7e-5,.24),[1e-4,1e-3,1e-2,.1],True)
    a.set_xticks([0,1],['低量','高量'])
    if j: a.tick_params(labelleft=False,length=0,axis='y')
    else: label(x-9,1138,'1 比',12)
    for k,n in enumerate([[62609,94826],[26506,2548]][j]): label(x+37+66*k,1138,f'{n:,}',12)
    bracket(x+37,x+103,1161,['ns','**'][j])
    if not j:
        box(a,0,9,[.0016]*3,[.0016],.57,1)
        box(a,1,10,[.00057,.00106,.0046],[.00035,.00041,.00058,.0008,.0011,.0042,.0046,.015,.033],.57,14)
    else:
        box(a,0,9,[.0026,.0038,.0068],[.00039,.0018,.0026,.0034,.0049,.0074,.063,.097],.57,10)
        box(a,1,10,[.029,.039,.089],[.0047,.0068,.024,.032,.043,.056,.09,.12],.57,6)
label(1455,1256,"参与人数",18,rot=90)
for j,x in enumerate([1503,1597,1691]):
    label(x+43,1116,['第 10 周','第 26 周','总计'][j])
    a=axes(x,1143,87,216,(-.6,1.6),(0,19),[0,5,10,15] if not j else [])
    if j: a.spines['left'].set_visible(False)
    a.set_xticks([0,1],['低量','高量'])
    for k,(n,total) in enumerate([[(1,2),(9,18)],[(10,18),(12,17)],[(11,18),(13,19)]][j]):
        label(x+24+k*40,1136,f'{n}/{total}',12)
        a.bar(k,n,.91,color=c[9+k])
        a.bar(k,total-n,.91,bottom=n,color=c[0])
        if n>1: a.text(k,n/2,f'{n/total:.0%}',ha='center',va='center',color='white' if k else 'k',fontsize=9.2)

# 下排两项统计，按时间与用量分列
kdata=[
[(0,0,0,[0]),(49,50,50,[48,51]),(100,100,100,[100])],
[(52,71,77,[0,27,33,45,50,60,62,70,72,73,78,84,88,93,100]),(28,57,75,[0,12,20,24,28,31,46,50,53,62,65,68,72,78,81,87]),(96,99,100,[67,95,98,100,100])],
[(0,60,84,[0,0,22,56,60,66,75,80,87,93,100]),(58,76,82,[43,51,57,60,65,70,76,79,82,97,100]),(91,100,100,[0,84,88,98,100,100])],
[(68,76,85,[42,54,64,67,71,77,82,86,91,93,95]),(77,86,90,[61,67,72,77,82,87,91,94]),(91,95,98,[82,87,92,96,99,100])]]
ldata=[
[(1.7,1.7,1.7,[1.7]),(1.7,1.7,1.7,[1.7,1.7]),(2.05,2.05,2.05,[2.05])],
[(1.4,1.84,2.37,[1.1,1.4,1.6,1.8,2.1,2.4,2.7,3.4]),(1.45,2.04,2.6,[.75,1.4,1.5,1.8,2,2.2,2.7,3.1,3.8]),(1.36,1.72,2.57,[0,1.1,1.4,1.7,1.8,2.4,2.7,3.4])],
[(2.54,3.07,4.03,[1.4,2.4,2.7,3,3.1,3.7,4.3,4.45,8.3]),(3.05,3.96,4.48,[2.5,2.8,3.1,3.4,3.8,4.1,4.5,4.8,5.2]),(3.43,4.62,5.54,[2.7,3.1,3.4,3.6,4.5,4.7,5.8,8.1])],
[(2.9,3.43,4.03,[2.4,2.8,3.1,3.4,3.8,4,4.3,6]),(3.4,4.02,4.56,[2.4,2.8,3.2,3.5,3.7,3.9,4.1,4.6,4.7,6.2]),(4.45,4.91,5.26,[4.2,4.4,4.8,5.1,5.4,6.4])]]
tests=[['**','ns','***'],['**','ns','**'],['***','ns','***'],['ns','ns','ns'],['*','ns','ns'],['****','ns','**']]
for j,(data,starts,span) in enumerate([(kdata,[79,299,519,739],164),(ldata,[972,1186,1401,1616],179)]):
    label([15,925][j],1600,["扩展系列中的单元占比 (%)","变化率 (%)"][j],18,rot=90)
    for i,(x,sample) in enumerate(zip(starts,data)):
        if i%2==0:
            center=x+span/2+109
            label(center,1435,['第 10 周','第 26 周'][i//2])
            for d in [-1,1]:
                label(center+d*111,1435,"低量" if d<0 else "高量")
                arrow([(center+d*42,1435),(center+d*60,1435),(center+d*91,1435)],'black')
        a=axes(x,1494,span,206,(-.6,2.6),(-.6,9) if j else (-6.5,104.5),[0,3,6,9] if j else [0,50,100])
        a.set_xticks([0,1,2],['顶部','侧部','目标类'],fontsize=9.4,rotation=59,ha='right',rotation_mode='anchor')
        for k,z in enumerate(sample): box(a,k,([4,6,10] if i%2 else [3,5,9])[k],z[:3],z[3])
        if i:
            p=x+span/2
            step=span/3.2
            marks=tests[j*3+i-1]
            bracket(p-step,p+step,1467,marks[0])
            bracket(p-step,p,1484 if j else 1487,marks[1])
            bracket(p,p+step,1484 if j else 1487,marks[2])
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

