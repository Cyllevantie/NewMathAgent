# -*- coding: utf-8 -*-
"""多组信号分布与交叉响应。数值按参考图估读，密集点云为模拟数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Rectangle, Circle
from matplotlib.colors import LinearSegmentedColormap, to_rgb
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
    base = ["#06060a","#df1006","#404040","#777777","#801709","#00457b","#777879","#00aaab","#810241"]
    p = list(get_palette("auto")) if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS") else base
    name = os.getenv("NMA_FIG_CMAP")
    cm = plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("response", ["#ffffff","#e4e4f4","#bfbede","#979ace","#6669b1","#303779","#010110"])
    return [p[i%len(p)] for i in range(len(base))], cm

colors, cm = _resolve_colors()
ink, red, gray, mid = colors[:4]
rng = np.random.default_rng(8863)
W,H = 2932,3456
s = .3
fig = plt.figure(figsize=(W/240,H/240))
a = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
a.axis("off")

def txt(x,y,label,size=40,align="center",rot=0,color="black",bold=False):
    a.text(x,y,label,fontsize=size*s,ha=align,va="center",rotation=rot,rotation_mode="anchor",color=color,fontweight="bold" if bold else "normal",zorder=7,clip_on=False)
def line(x,y,X,Y,lw=3,c="black",**kw):
    a.plot([x,X],[y,Y],color=c,lw=lw*s,solid_capstyle="butt",zorder=5,**kw)
def rect(x,y,w,h,c="black",lw=2,fc="none"):
    a.add_patch(Rectangle((x,y),w,h,edgecolor=c,facecolor=fc,lw=lw*s,zorder=4))
def dots(x,y,c,d=19,edge="black"):
    a.scatter(x,y,c=c,s=(d*s)**2,edgecolors=edge,linewidths=1.6*s,zorder=4,clip_on=False)
def arrow(x,y,X,Y):
    a.annotate("",(X,Y),(x,y),arrowprops=dict(arrowstyle="->",lw=.9,shrinkA=0,shrinkB=0,color="black",mutation_scale=4.5))
def group(i):
    return f"测试工况 {i:02d}"
def power(i):
    return "$10^{"+str(i)+"}$"
for letter,x,y in zip("ABCDEFGHIJ",[0,2033,0,0,0,715,1424,0,1590,2346],[29,29,702,1240,1996,1996,1996,2740,2740,2740]):
    txt(x,y,letter,54,"left",bold=True)

# A、C、E 的坐标采用与参考图一致的近零压缩刻度。
def frame(x,y,title,kind,first,w=317):
    txt(x+w/2,y-34 if kind!="E" else y-81,title)
    rect(x,y,w,w)
    for vertical in (True,False):
        major = [54,135,215,288] if vertical else ([49,136,214,287] if kind=="A" else [72,125,211,294])
        major = np.array(major)*w/317
        for pos in np.r_[np.linspace(8,major[0]-12,4),major[0]+np.arange(-10,11,2),*(lo+(hi-lo)*np.log10(np.arange(2,10)) for lo,hi in zip(major,major[1:])),np.arange(major[-1]+12,w,12)]:
            if vertical: line(x-4,y+w-pos,x,y+w-pos,1)
            else: line(x+pos,y+w,x+pos,y+w+4,1)
        for pos,lab in zip(major,["0",power(3),power(4),power(5)]):
            if vertical:
                line(x-9,y+w-pos,x,y+w-pos,2.4)
                if first: txt(x-13,y+w-pos,lab,18,"right")
            else:
                line(x+pos,y+w,x+pos,y+w+9,2.4)
                txt(x+pos,y+w+25,lab,18)
def cloud(x,y,n,cx,cy,sx,sy,c=ink,d=2,low=0,high=315,span=317):
    xx=rng.normal(cx,sx,n)
    yy=rng.normal(cy,sy,n)
    ok=(xx>1)&(xx<span-1)&(yy>low)&(yy<high)
    a.scatter(x+xx[ok],y+yy[ok],marker="s",s=(d*s)**2,c=c,lw=0,zorder=2)

for i,x in enumerate([123,503,881,1259,1637]):
    y=132
    frame(x,y,["空白对照",group(1),group(3),group(6),group(8)][i],"A",i==0)
    txt(x+215,y+50,[80,4437,954,1466,214][i],41)
    a.plot(x+np.array([0,275,275,180,102,0]),y+np.array([80,81,213,210,182,181]),lw=.57,c="black",zorder=5)
    spread=[10,10,7,9,12][i]
    cloud(x,y,3000,53,250,spread,6)
    cloud(x,y,4200,53,220,spread,20)
    cloud(x,y,[180,2900,850,1350,310][i],53,175,spread*.84,23)
    cloud(x,y,[0,1700,480,850,0][i],53,140,spread*.89,12)
    cloud(x,y,[10,900,65,85,18][i],126,167,43,28,high=255)
    cloud(x,y,[0,1320,19,19,0][i],180,154,17,15)
    cloud(x,y,[0,215,0,0,0][i],181,204,13,14)

for i,x in enumerate([122,477,833,1189,1545,1902,2258,2614]):
    y=769
    frame(x,y,group(i+1),"C",i==0)
    line(x,y+226,x+317,y+226,2)
    line(x+105,y+226,x+106,y+317,2)
    line(x+105,y+226,x+154,y,2)
    for dx,dy,v in [(51,32,[31,12,9,4,5,5,6,7]),(268,32,[1,1,.3,2,2,1,1,2]),(269,294,[6,32,26,42,50,47,39,25])]:
        txt(x+dx,y+dy,f"{v[i]}%",40)
    cloud(x,y,[2500,700,550,630,670,1250,380,130][i],73,262,9,8,d=3.3,low=226)
    nr=[320,370,180,435,490,650,230,45][i]
    cloud(x,y,nr,150,263,40,8,d=3.3,low=226)
    cloud(x,y,nr//3,200,265,15,6,d=3.3,low=226)
    nt=[1220,110,63,33,40,46,29,12][i]
    cloud(x,y,nt,72,135,15 if i==0 else 11,18,red,3.6,high=222)
    cloud(x,y,int(nt*.42),73,182,7,25,red,3.6,high=222)
    cloud(x,y,[47,10,3,15,16,12,6,2][i],174,159,27,30,red,3.6,high=225)
for x,y,k,u,v in [(51,526,80,"信号 02 检测通道","信号 01 通道"),(51,1158,80,"信号 03 通道","信号 02 检测通道"),(116,2523,105,"信号 03","信号 02 通道")]:
    arrow(x,y,x+k,y)
    arrow(x,y,x,y-k)
    txt(x+k+14,y-5,u,39,"left")
    txt(x,y-k-14,v,39,"left",90)

# 分类轴及散点条带。纵坐标数组为从图中估读的读数。
def axes(x,y,w,h,levels,labels,margin,angle=45,fs=36):
    line(x,y-1,x,y+h+2,3.2)
    line(x-1,y+h,x+w,y+h,3.2)
    for pos,label in zip(np.linspace(y+h,y,len(levels)),levels):
        line(x-14,pos,x,pos,3)
        txt(x-20,pos,label,40,"right")
    xs=np.linspace(x+margin,x+w-margin,len(labels))
    for X,lab in zip(xs,labels):
        line(X,y+h,X,y+h+14,3)
        txt(X+8,y+h+29,lab,fs,"right",angle)
    return xs
def strip(x,ys,c,bar,d=19,width=15,bc="#aaaaaa"):
    offsets=np.resize([0,-1,1,0,1,-1],len(ys))
    dots(x+width*offsets,ys,c,d)
    line(x-width-10,bar,x+width+10,bar,6.5,bc)

short=[f"工况 {i:02d}" for i in range(1,9)]
bx=axes(2243,96,680,329,[power(k) for k in range(-5,-1)],short,54,angle=70,fs=36)
txt(2115,260,"状态 01 响应占比",40,rot=90)
B=[[198,159,140,209,180,190,254,214,206,238,247,269],[165,236,224,265,267,253,287,279,274,273],[174,240,232,288,260,257,305,285,283,287,306,292],[168,235,232,286,255,248,279,270,257,287,295,275],[162,251,264,226,288,282,242,268,266,268],[168,247,246,230,273,265,287,289,298,285,274,278],[175,243,226,319,282,284,265,264,264,263],[312,280,278,360,398,395,348]]
for X,vals,m in zip(bx,B,[209,254,266,257,253,261,259,339]):
    shift=np.resize([0,-1,1,0,-1,1,1,-1,1,0,-1,1],len(vals))
    if X==bx[-1]:shift=[0,-1,1,-1,-1,1,1]
    dots(X+17*np.array(shift),vals,gray,20)
    line(X-27,m,X+27,m,6.5,"#aaa")

D=[
[[29.8,20.6,21.4,24.6,14,16,16.3,11.4,12.4,12.8,3.2],[15.5,12,13,13.5,8,7,8.6,7.3,4.2,4.5,3.7,.3],[8.6,7.5,9.2,4.6,5,6.8,3.7,1,1.7,2.6],[10.6,6.3,7.3,7.5,1.5,5.8,3.2,1.4,.9,2.2],[7.5,8.1,8.7,3.6,7,6.5,2.5,.6,5.4,2.5],[5.4,7.5,7.8,2.4,5.4,5.5,3.6,1,.9,1.3],[8,7.6,8.2,5,3.5,4.1,3.5,1.5,2.6,2.5],[11.8,8,8.5,2,4.5,6.1,1]],
[[42,19.2,21.3,36,12.3,12.5,31.3,5.6,6.6,14.1,7.8],[9.5,14.5,14.8,3,4.2,6,1.6,1,2.6,.4],[7,4.6,5.7,1,3.8,1.2,2.5,.6,.7],[5.2,9.2,10.5,1,3.7,1.6,3,.9,.6,1.2],[5.5,10,12.5,2.5,3.3,1.1,1,.8,.7],[5.6,8.5,8.6,2,4.1,2,1.2,1.6,1.7],[4,4.2,6.5,9,2,1.6,2.4,1.3,.6,1],[3.6,1.3,1.9,.8,2.4,0,1]],
[[25.8,19,20.7,5,13.4,17,6,4.9,5.9,5.5],[42.5,33.6,28.6,35,26,31,9.6,15.1,17.4,8.5,8.4,9.1],[35,33.6,33,29.5,24.5,25.6,19,10,10.4,11.6],[57.8,40.8,42.3,52.5,29,33.1,21,15.4,16.5,16.9,9.4],[53.7,43.6,47.6,50,29.3,33.8,23,13.2,14.7,17.3,17],[49.8,38.7,36.9,45,30.7,33.4,39.8,6.9,9.6,21.8,12.8],[36.9,30.5,32,16,22.3,24,13,12.3,13.5,12.5],[21.7,8.6,4,16,2.6,7.5,10.7]],
[[1.4,1,1.9,.8,1.4,.6,1.9,.3,.3],[3.2,.5,.5,1.5,.8,.2,.1],[.3,1.5,1.6,1,.2,.1,.1],[3.8,1.4,1.8,.3,.4,.5,0],[5,1.6,1.5,.2,.4,.3,.4],[2.9,1.1,1.5,1.7,.4,.4,.1],[1.1,1.3,1.9,.3,.2,.1,0],[1,.4,.6,.6,.5,0,.1]]
]
txt(52,1499,"状态 01 中的占比（%）",39,rot=90)
for j,(x,hi,lab) in enumerate(zip([161,876,1592,2306],[40,50,80,20],["信号 02","信号 04","信号 03","信号 02 与 03"])):
    txt(x+310,1282,lab+"（%）")
    xs=axes(x,1348,620,315,range(0,hi+1,10 if hi in (40,50) else hi//4),short,50,angle=71,fs=34)
    for i,(X,vals) in enumerate(zip(xs,D[j])):
        ys=1663-315*np.array(vals)/hi
        strip(X,ys,gray if i else red,ys.mean(),bc="#aaa" if i else "black")

frame(189,2116,"工况 01 的响应样本","E",True,344)
cloud(189,2116,4500,66,292,20,12,d=2.6,span=344)
cloud(189,2116,1210,70,217,18,26,d=2.4,low=151,span=344)
cloud(189,2116,320,177,293,30,11,d=2.5,span=344)
cloud(189,2116,46,184,201,27,19,d=2.4,span=344)
for x,y,w,h,c in [(204,2249,105,120,red),(204,2378,106,76,ink),(322,2378,154,76,mid)]:rect(x,y,w,h,c,3.6)
txt(272,2184,"信号 02",39,color=red)
line(247,2212,247,2260,3,red)
txt(160,2490,"基线",34)
line(192,2478,246,2415,3,"#333")
line(466,2428,540,2428,3,mid)
txt(540,2428,"信号 03",36,"left",color=mid)

txt(1074,2035,"响应强度")
txt(765,2321,"半效值（单位量）",39,rot=90)
fx=axes(901,2113,352,416,[power(k) for k in range(-4,4)],["初始","基线","组02","组03"],54)
F=[[2191,2229,2231,2219,2248,2251,2253,2274,2283,2291,2297,2303,2320,2307,2314,2349,2385],[2200,2218,2223,2229,2272,2229,2245,2282,2272,2294,2318,2318,2289,2365,2356,2343,2396,2403,2377,2416,2417,2406,2423,2430,2440,2446,2459,2468],[2184,2259,2267,2268,2297,2294,2291,2308,2300,2317,2329,2329,2343,2337,2331,2358,2360,2367,2371,2384,2356,2398,2418,2394,2405,2442,2416,2426,2468,2465],[2185,2217,2201,2258,2251,2253,2280,2275,2268,2316,2308,2303,2343,2338,2331,2353,2365,2379,2389,2403,2405,2422,2424,2425,2449,2412,2384,2435]]
for i,(X,vals) in enumerate(zip(fx,F)):
    strip(X,vals,["white",gray,red,mid][i],[2279,2346,2351,2348][i],18,17,"black")
for y,width,t,delta in [(2118,179,"0.0058",-23),(2169,95,"0.0132",-23),(2485,251,"0.0063",21)]:
    line(947,y,947+width,y,2.5)
    txt(947+width/2,y+delta,t,34)

txt(1470,2257,"状态 01 样本占比（%）",38,rot=90)
for j,x in enumerate([1589,2319]):
    txt(x+304,2037,f"工况 01 的信号 0{j+2} 样本")
    xs=axes(x,2106,603,308,range(0,101,20),[short[k] for k in [0,1,4,3,5,2]],63,angle=58,fs=38)
    line(x,2391,x+603,2391,2.4,"black",ls=":")
    for i,X in enumerate(xs):
        n=[110,62,46,48,44,40][i]
        if j==0:
            vals=rng.gamma(1.2,[18,7,2,2,1.4,1.3][i],n)
            vals=np.clip(vals+([8,0,0,0,0,0][i]),0,53)
            out=[[60,64,72,77],[30,40,48,53,61],[16,21,27,30,32,60],[20,24,30,51,60],[16,24,36,41,72],[15,19,20,34,35]][i]
        else:
            vals=np.r_[rng.gamma(1.3,4,n//2),rng.uniform(10,80,n-n//2)]
            if i==0: vals=np.r_[rng.uniform(8,80,80),rng.uniform(8,38,30)]
            out=[[62],[82,88],[92,93],[91],[83,88],[84,90]][i]
        vals=np.r_[vals,out]
        dots(X+rng.integers(-3,4,len(vals))*7.9,2414-3.08*vals,mid if j else red,15.3)
        m=2414-3.08*[[25,8,3,3,2.5,2.5],[37,18.5,15.5,12,10,8]][j][i]
        line(X-32,m,X+32,m,6.3)

# H 的两张矩阵以 16 级强度记录每个单元格的估读值。
grids = [
["A230F200AF15403000510D331FB002010100413011201BF5718061F0FF24336FF100F047000000F0045F5F00E0F",
"D010301010001100801001000060000000000001000002F0808030F2FB150010020900540000000001400030400",
"C210200050000200100002001020000000000001030010D0607000F0FF070000000000721000000000400060102",
"F0101000F00000002000000000000000000000020000126040500062000200026300B0010000001000F0010023F",
"F2201000F00000003001000010000000100100030000104340600010200300413000F000000000700150000012F"],
["6FFFFFFFF2F0FB7AFF7100F00002FF022F213235D2281346F30092F0F1706732FFF467FFD01F000F60202",
"DFFFFF00F8FFF867F00000001100FF001F000001100F0203EF00000001500025FDF2F0FDF00F2000F071F",
"8FF0FF00F3E4C955F00030003200FF032F00000200070301FF0000000330005296F2F0FFF00F000750007",
"10F0FFFF0F5F00740F0000000100F60100000100000C0000F0000000002000006DF0C0DF400D000000000",
"20F0FFFF092B00840F0000000000C5001003001201070202F00100000020000075500071000F000000002"]]
for j,y in enumerate([2786,3158]):
    txt(1000,y-35,f"工况 01 下信号 0{j+2} 样本的交叉响应")
    data=np.array([[int(v,16) for v in row] for row in grids[j]])
    a.pcolormesh(np.linspace(529,1474,data.shape[1]+1),np.linspace(y,y+276,6),data,cmap=cm,edgecolors="white",lw=.22)
    rect(529,y,945,276,lw=1.4)
    for k,id_ in enumerate([2,5,4,6,3]):
        txt(511,y+27+k*55.2,group(id_),40,"right")
txt(58,3105,"交叉响应（%）",39,rot=90)
a.pcolormesh([94,132],np.linspace(2916,3295,201),np.linspace(1,0,200)[:,None],cmap=cm)
rect(94,2916,38,379,lw=1.4)
for k in range(5):
    txt(141,2916+k*94.75,80-20*k,40,"left")
    line(94,2916+k*94.75,101,2916+k*94.75,1)

# I 的标注为独立舍入的百分数。
ring=["white","#e3e8f6","#abadd7","#777aa9","#383e79","#01010d"]
if os.getenv("NMA_FIG_CMAP"):ring=[cm(i/5) for i in range(6)]
for j,y in enumerate([2926,3296]):
    txt(1671,y,f"信号 0{2+j}\n样本",39)
    vals=[[40,31,12,7,5.5,5.5],[22,27,7,19,7,18]][j]
    theta=-90
    for k,v in enumerate(vals):
        t=theta+360*v/sum(vals)
        a.add_patch(Wedge((1895,y),142,theta,t,width=71,facecolor=ring[k],edgecolor="white",lw=.48))
        angle=np.deg2rad((theta+t)/2)
        u,b=np.cos(angle),np.sin(angle)
        if not j and k>=4:
            line(1895+133*u,y+133*b,1895+158*u,y+158*b,2.7)
            txt([1792,1892][k-4],[2766,2749][k-4],"5.5%",31)
        else:
            txt(1895+106*u,y+106*b,f"{v}%",31,color="black" if k<2 else "white")
        theta=t
    for r in (71,142):a.add_patch(Circle((1895,y),r,lw=.9,ec="black",fc="none"))
txt(2190,2890,"响应工况数",38)
for k,c in enumerate(ring):
    rect(2161,2965+50*k,35,36,lw=3,fc=c)
    txt(2222,2982+50*k,k+1)

txt(2684,2750,"信号相似性")
txt(2398,3068,"相似性指数",39,rot=90)
xs=axes(2506,2883,403,375,["0.0","0.2","0.4","0.6"],["0–2","1–2","0–3","1–3","2–3"],50,fs=40)
for i,(X,vals) in enumerate(zip(xs,[[.39,.52,.40,.334],[.087,.027,.062,.067],[.13,.323,.07,.273],[.20,.277,.075,.234],[.047,.19,.036,.044]])):
    c=colors[4+i]
    ys=3258-625*np.array(vals)
    lo,hi=np.percentile(ys,[12.5,87.5])
    line(X,min(ys),X,lo,1.5,c)
    line(X,hi,X,max(ys),1.5,c)
    for y in (min(ys),max(ys)):line(X-13,y,X+13,y,1.5,c)
    rect(X-24,lo,48,hi-lo,c,1.7,.5+.5*np.array(to_rgb(c)))
    line(X-24,np.median(ys),X+24,np.median(ys),1.7,c)
    dots(X+np.array([-17,0,17,0]) if i in (0,4) else X+np.array([-17,0,17,0])*(i==1),ys,c,16,"none")
for X,y,v in [(2619,2913,"0.0365"),(2866,2840,"0.0175")]:
    line(2548,y,X,y,3)
    txt((2548+X)/2,y-26,v,39)
fig.text(.001,.001," ",fontsize=1)
fig.text(.999,.999," ",fontsize=1)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.015,facecolor="#FFFFFF")
plt.close(fig)

