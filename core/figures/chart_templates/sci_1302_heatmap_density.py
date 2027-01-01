# -*- coding: utf-8 -*-
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from scipy.ndimage import gaussian_filter, map_coordinates
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
W,H=2779,3648
fig=plt.figure(figsize=(W/200,H/200))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
rng=np.random.default_rng(8841)
ink="#151410"
tones8841=["#e4cee1","#cde1db","#fff2c4","#f3d1a8","#319535","#ce4c7c","#e3a800","#263686","#c5c5c5","#305795","#bc1024","#204375","#6298bb","#b5d4ee","#791842","#ae4771","#ce81a2","#dbaec4","#f1dbe7"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    p=list(get_palette("auto"))
    tones8841=[p[i%len(p)] for i in range(len(p))]
cmap=LinearSegmentedColormap.from_list("density",["#30539a","#1467a7","#4097a3","#93c582","#fff270"])
if os.getenv("NMA_FIG_CMAP"): cmap=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
def col(i): return tones8841[i%len(tones8841)] if isinstance(i,(int,np.integer)) else i
def txt(x,y,s,f=35,b=False,a="center",r=0,c=ink):
    ax.text(x,y,s,ha=a,va="center",fontsize=f*.36,rotation=r,color=col(c),weight="bold" if b else "normal",linespacing=1.02,zorder=20)
def box(x,y,w,h,c,rad=0,l=3.5,ec=ink,z=2):
    p=FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={rad}",fc=col(c),ec=ec,lw=l*.36,zorder=z) if rad else Rectangle((x,y),w,h,fc=col(c),ec=ec,lw=l*.36,zorder=z)
    ax.add_patch(p)
    return p
def line(xs,ys,l=3.5,c=ink,d="-",z=3):
    ax.plot(xs,ys,color=col(c),lw=l*.36,ls=d,zorder=z,solid_capstyle="round",dash_capstyle="round")
def dots(x,y):
    ax.scatter([x]*3,[y-17,y,y+17],s=15,c=ink,zorder=9)
def down(x,y,h):
    ax.add_patch(Polygon([(x-3,y),(x+3,y),(x+3,y+h-24),(x+12,y+h-30),(x,y+h),(x-12,y+h-30),(x-3,y+h-24)],fc=ink))
def strip(edges,y,h,colors,labels=None,mini=False):
    rad=8 if mini else 17
    bd=box(edges[0],y,edges[-1]-edges[0],h,colors[0],rad,0,z=4)
    for j,(a,b,k) in enumerate(zip(edges,edges[1:],colors)):
        if j:
            seg=box(a,y,b-a,h,k,l=0,z=4)
            seg.set_clip_path(bd)
            line([a,a],[y,y+h],2.4 if mini else 3.5,"#928b90" if mini else ink,(0,(.6,2)) if mini else "-",4)
        if labels: txt((a+b)/2,y+h/2,labels[j],31)
    box(edges[0],y,edges[-1]-edges[0],h,"none",rad,2.8 if mini else 3.5,z=4)
for x,y,t in [(30,35,"A"),(30,1686,"B"),(1754,35,"C"),(1597,1686,"D"),(30,2818,"E"),(1597,2818,"F")]:
    txt(x,y,t,58,True)
# A：原始模块与拼接顺序
for a,b,c,d,y,h in [(330,1495,380,1460,350,190),(380,678,70,640,577,103),(728,1070,668,1140,577,103),(1119,1460,1165,1612,577,103)]:
    for i in range(50):
        t=i/50
        ax.add_patch(Polygon([(a+(c-a)*u,y+h*u) for u in (t,t+.022)]+[(b+(d-b)*u,y+h*u) for u in (t+.022,t)],fc="#e6ddd5",alpha=.74*(t if y==350 else 1-t),lw=0,zorder=0))
for x,s in [(808,"基础\n区域"),(978,"连接\n单元"),(1260,"激活区域")]: txt(x,54 if x<1000 else 72,s,32)
for i,(x,end,y) in enumerate([(396,1401,106),(396,1177,183),(483,1331,259),(340,1273,337)]):
    txt(328,y+30,f"指标0{i+1}",39,a="right")
    box(x,y,end-x,59,i,21)
    box(730,y,157,59,5,30,3)
    box(905,y,147,59,6)
for x,y,w,k in [(1178,106,146,4),(488,183,146,4),(362,337,201,4),(669,337,48,7)]: box(x,y,w,59,k)
txt(666,423,"辅助区",31)
for x in [723,1069]: line([x,x],[106,493],5,"#424242",(0,(3,3)))
for x,sg in [(781,1),(1011,-1)]:
    for dy in [-1,1]:
        a=np.array([.84,dy*.55])
        ctr=np.array([x,454])+a*23*sg
        ax.add_patch(matplotlib.patches.Ellipse(ctr,20,12,angle=dy*33,fc="none",ec=ink,lw=1.2))
        line([x-36*sg,x+12*sg],[454-dy*23*sg,454+dy*8*sg],4)
dots(895,454)
line([400,1400],[541]*2,z=1)
for x,w,s in [(378,300,"前端效应"),(727,344,"中央连接"),(1119,343,"后端效应")]:
    box(x,498,w,85,"#dadada",15,3.5,"#393939")
    txt(x+w/2,540,s+"\n功能模块",31,True)
for j,(x,end,bar,s) in enumerate([(70,640,469,"前端效应"),(669,1140,937,"中央连接"),(1165,1612,1433,"后端效应")]):
    txt((x+end)/2,633,s+"模块库\n（数量 = 24）",31,True)
    for i in range(3):
        start=x+[[0,0,83],[0,0,0],[0,53,90]][j][i]
        strip([start,bar,bar+48,end],680+84.5*i,67,[[18,1,2][i],8,[18,1,2][i]])
    dots(bar+24,954)
    txt((x+bar)/2+30,945,"模块",34)
    txt(bar+112,945,"编码",33)
for x,y,bar,end,k,s in [(330,988,728,900,1,"02前段"),(607,1095,875,1078,2,"03中段"),(828,1201,1096,1275,18,"01后段")]:
    strip([x,bar,bar+48,end],y,67,[k,8,k],[s,"",s])
for x,a,y in [(728,607,1055),(776,1078,1055),(875,838,1162),(923,1260,1162)]: line([x,a],[y,y+40],3,"#555",(0,(3,3)))
down(947,1278,59)
txt(624,1317,"重组功能模块",35,True)
txt(1344,1317,"兼容读取的组合编码",35,True)
for j,(edges,order) in enumerate([([182,484,789,1091],[1,2,0]),([352,557,861,1091],[2,0,1]),([327,629,933,1091],[0,1,2])]):
    labels=[f"0{i+1}{s}段" for i,s in zip(order,"前中后")]
    colors=[[18,1,2][i] for i in order]
    strip(edges+[1139,1278,1418,1556],1348+83*j,67,colors+[8]+colors[::-1],labels+[""]+labels[::-1])
dots(944,1634)
# C：四组输入和三段迭代重组
for y,h in [(51,574),(749,792)]: box(1833,y,911,h,"#f8f8f8",36,z=1)
txt(2288,101,"24 个原始指标的模块组合",48,True)
txt(1992,175,"指标分组",36,True)
for i,(x,y,n) in enumerate([(2062,237,4),(2078,333,3),(2048,438,11),(2048,541,6)]):
    txt(1975,y,f"指标0{i+1}",37)
    txt(2412,y,f"（组内编号 01、02…）\n  数量 = {n}",30,a="left")
    for j in reversed(range(n)):
        u=x+(j%6)*[16,12,6.6,6.6][i]+(34 if j>=6 else 0)
        v=y-min(j,5)*[13.5,14,7.2,7.2][i]+(4 if j>=6 else 0)
        strip([u,u+94,u+166,u+263],v,42,[i]*3,mini=True)
txt(2255,683,"模块迭代\n重组",37,a="right")
down(2300,651,73)
txt(2460,683,"24 × 24 × 24\n前段   中段   后段",37)
txt(2288,803,"13,824 种重组指标组合",49,True)
for row in range(4):
    for j in reversed(range(25)):
        for k in reversed(range(min(j+1,6))):
            x=1892+91*row+10.35*j
            y=1150+87*row-10.4*j-20.5*k+min(j,5)*13.5
            strip([x,x+90,x+175,x+260],y,38,rng.integers(0,4,3),mini=True)
dots(2295,1494)
down(2300,1625,73)
# B：按叶节点编号和分支横坐标重建三棵树
txt(89,2300,"原始指标序列\n相似度",47,r=90)
groups=[(1,3),(3,6),(2,11),(0,4)]
orders=[[5,6,7,19,20,21,22,23,24,8,9,10,11,12,13,14,15,16,17,18,1,2,3,4],[3,2,1,4,18,11,8,9,5,6,7,13,10,12,16,17,22,23,24,19,20,21,14,15],[22,23,24,5,6,7,8,9,18,11,10,13,14,15,16,17,12,21,20,19,1,4,2,3]]
trees=[(162,(203,(320,(354,0,1),2),(283,3,4),5),(268,6,7),8,(193,9,10,11),12,(229,13,14),(201,15,16),17,18,19,(237,(262,(283,20,21),22),23)),
(648,(669,(691,(726,(766,(827,(847,(877,0,1),2),3),(837,4,5),6,7),(804,8,9),10),11,12),(725,13,14,15)),(701,(801,(874,16,17),18),(797,(852,19,20),21),22,23)),
(1112,(1178,0,1),2,(1201,3,4,5),6,7,(1235,8,9),10,11,(1179,12,13),14,15,16,(1255,17,18),19,(1160,(1182,(1205,20,21),22),23))]
for j,(x,end,w,title) in enumerate([(272,473,338,"前端模块"),(810,917,245,"中央模块"),(1183,1363,316,"后端模块")]):
    txt([455,844,1316][j],1756,title,46)
    def cat(i): return np.searchsorted([4,7,18,24],orders[j][i])
    ys=1829+np.arange(24)*36.8
    start=0
    for i in range(24):
        if i==23 or cat(i)!=cat(i+1):
            box(x,ys[start]-23,w,(i-start)*36.8+45,np.array(to_rgb(tones8841[cat(i)]))*.55+.45,14,0,z=0)
            start=i+1
    def tree(node):
        if isinstance(node,int):
            u=[{5:283,8:268},{2:877,3:847,4:890,5:890,10:804,18:874,21:852},{}][j].get(node,end)
            txt(u+13,ys[node],f"项{orders[j][node]:02}",31,a="left")
            return u,ys[node]
        u=node[0]
        children=[tree(k) for k in node[1:]]
        for v,y in children: line([u,v],[y,y])
        y1,y2=children[0][1],children[-1][1]
        line([u,u],[y1,y2])
        return u,(y1+y2)/2
    tree(trees[j])
txt(160,1728,"指标分组",33)
box(25,1756,272,102,"white")
for i in range(4):
    x=40+128*(i//2)
    y=1772+42*(i%2)
    box(x,y,24,24,i,l=0)
    txt(x+36,y+12,f"组0{i+1}",31,a="left")
# D–F：坐标变换统一按图内长度设定
def axes(x,y,w,h,xt,yt,xlabel="",ylabel="",off=94):
    line([x,x,x+w],[y-h,y,y],4)
    for u,t in xt:
        line([u,u],[y,y+12])
        txt(u,y+34,t,32)
    for v,t in yt:
        line([x-12,x],[v,v])
        txt(x-19,v,t,32,a="right")
    if xlabel: txt(x+w/2,y+106,xlabel,36)
    if ylabel: txt(x-off,y-h/2,ylabel,36,r=90)
def logs(vals): return [(x,"1e-"+str(i)) for i,x in enumerate(vals,1)]
txt(2283,1756,"组装后的组合指标库",48)
axes(1727,2557,474,698,logs([2166,2027,1889,1751]),[(2529-i*157,str(500*i)) for i in range(5)],"组合读取占比（%）\n（对数尺度）","频数",127)
heights=[14,0,0,0,20,23,0,27,60,28,79,92,160,245,300,513,673,652,599,413,248,109,45,43,47,39,24,17,9,3]
for j,h in enumerate(heights): box(1765+13.35*j,2557-h,13.5,h,9,l=0)
for x in [1916,2055]: line([x,x],[1892,2553],5,"red",(0,(3.5,3.5)))
txt(1762,1905,"99.8%\n覆盖率",34,a="left")
line([1996,2114,2114],[2242,2322,2357],1.8)
txt(2129,2418,"89%\n在一个\n数量级内",30)
axes(2334,2557,396,698,list(zip([2428,2544,2658],["前段","中段","后段"])),[(2457,"1"),(2262,"3"),(2044,"10")],"功能模块","读取占比（%，对数尺度）",87)
line([2336,2733],[2201]*2,5,"red",(0,(3.5,3.5)),1)
for j,ys in enumerate([[1910,2155,2172,2181,2165,2171,2200,2200,2207,2229,2230,2237,2241,2250,2260,2270,2285,2286,2289,2326,2326,2374,2394,2199],[2117,2124,2134,2158,2159,2160,2171,2177,2194,2199,2204,2206,2209,2218,2221,2229,2235,2237,2249,2259,2277,2283,2503,2212],[2113,2130,2142,2160,2166,2177,2180,2187,2192,2198,2210,2218,2221,2238,2240,2244,2254,2258,2266,2272,2287,2170,2199,2237]]):
    xs=rng.uniform(-32,25,24)+[2428,2544,2658][j]
    if j==0: xs[0]=2452
    ax.scatter(xs,ys,s=45,c=rng.permutation(np.repeat(tones8841[:4],[4,3,11,6])),edgecolors="#666",lw=.7,zorder=6)
txt(2670,1836,"指标分组",33)
box(2600,1885,144,180,"white")
for i in range(4):
    ax.scatter(2624,1916+40*i,s=45,c=tones8841[i],ec="#666",zorder=5)
    txt(2688,1916+40*i,f"组0{i+1}",33)
txt(760,2828,"组合指标库的长序列读取",48)
txt(2195,2828,"调整后系统的编码读取",48)
for x,t in [(522,"整体编码准确率"),(1247,"单项组合编码准确率"),(1927,"分布一致性"),(2426,"整合效率")]: txt(x,2892,t,37)
axes(152,3506,694,573,[],[(3506-i*114.6,str(i*20)) for i in range(6)],ylabel="含三个编码的读取占比（%）")
axes(481,3388,318,336,[],[(3388-i*84,str(i*25)) for i in range(5)])
for x,w,y,h,vals,ks in [(178,217,3506,573,[89.99,10.01],[4,10]),(513,77,3388,336,[54,41,5],[13,12,11]),(694,77,3388,336,[60,1,11,28],[17,16,15,14])]:
    for v,k in zip(vals,ks):
        y-=h*v/100
        box(x,y,w,h*v/100,k,l=2)
txt(286,3246,"89.99%\n正确",39,c="white")
txt(286,2971,"10.01%\n不匹配",31,c="white")
for x,t,s in [(556,"8.89%","编码\n不匹配"),(734,"1.12%","模块\n缺失")]:
    txt(x,3001,"占总体\n"+t,33)
    txt(x,3443,s,34)
    ax.annotate("",(x-55,2987),(402,2975 if x==556 else 2953),arrowprops=dict(arrowstyle="-|>",lw=1,mutation_scale=10,color=ink,connectionstyle="arc3,rad=-.14"))
for i,(x,y,t) in enumerate([(444,3531,"3 项"),(580,3531,"2 项"),(717,3531,"1 项"),(458,3574,"> 1"),(560,3574,"前段"),(660,3574,"中段"),(761,3574,"后段")]):
    box(x,y,21,21,11+i,l=1.5)
    txt(x+30,y+10,t,29,a="left")
# 根据参考图估计分布，密度取二维直方图的高斯平滑值
def cloud(x,y,x0,x1,y0,y1,trend):
    x=np.clip(x,x0,x1)
    y=np.clip(y,y0,y1)
    ij=np.array([x-x0,y-y0])
    grid=np.zeros((x1-x0+1,y1-y0+1))
    np.add.at(grid,tuple(ij.astype(int)),1)
    d=map_coordinates(gaussian_filter(grid,13),ij,order=1)
    order=np.argsort(d)
    ax.scatter(x[order],y[order],c=d[order],s=6,cmap=cmap,edgecolors="none",alpha=.76,rasterized=True,zorder=2)
    line([x0,x1],trend,5,"#e63329")
def scale(x,y,values):
    txt(x+41,y-30,"密度",31)
    ax.pcolormesh([x,x+21],np.linspace(y,y+198,100),np.arange(99)[::-1,None],cmap=cmap,zorder=2)
    box(x,y,21,198,"none",l=2)
    for yy,s in values:
        line([x,x+4],[yy]*2,2)
        txt(x+29,yy,s,31,a="left")
xt=lambda x:[(x+102*i,str(500+500*i)) for i in range(4)]
axes(1000,3504,425,576,xt(1063),[(2947+149*i,str(100-25*i)) for i in range(4)],"指标长度（单位）","正确编码读取占比（%）")
axes(1725,3508,394,578,logs([2086,1971,1856,1740]),logs([2930,3116,3303,3489]),"组合读取占比（%）\n（对数尺度）","系统读取占比（%，对数尺度）",120)
axes(2214,3508,425,576,xt(2285),logs([2952,3081,3210,3340,3469]),"指标长度（单位）")
n=13824
def lengths():
    return rng.choice(np.arange(410),n,p=(p:=sum(w*np.exp(-.5*((np.arange(410)-m)/s)**2) for m,s,w in [(23,14,1),(74,28,1),(149,44,.9),(198,34,1.1),(283,76,.24)]))/p.sum())
u=lengths()
v=3029+u*.011+rng.normal(0,16,n)+rng.exponential(57,n)*(rng.random(n)<.08)
v[:9]=2948
cloud(1015+u,v,1015,1425,2948,3461,[3029,3033])
txt(1297,3471,"R² < 0.01",32)
scale(1388,3290,[(3329,"2000"),(3369,"1500"),(3409,"1000"),(3449,"500")])
u=np.log10(np.maximum(1,np.rint(10**rng.normal(1.58,.321,n))))*116
u[:160]=rng.choice([0,35,55,69,81],160)
v=3447-u*1.545+rng.normal(size=n)*np.clip(108-u*.32,15,90)
cloud(1760+u,v,1760,2080,2933,3489,[3447,2955])
txt(1816,2955,"R² = 0.63",32)
scale(2000,3294,[(3299,"2.5e3"),(3375,"1.5e3"),(3452,"0.5e3")])
u=lengths()
v=3124-u*.021+rng.normal(0,28,n)+rng.exponential(60,n)*(rng.random(n)<.17)-rng.exponential(19,n)*(rng.random(n)<.14)
v[(u>52)&(u<90)]-=rng.exponential(24,((u>52)&(u<90)).sum())
cloud(2243+u*.98,v,2243,2644,2952,3485,[3124,3116])
txt(2309,2953,"R² < 0.01",32)
txt(2567,2968,"99.8%\n覆盖率",33)
scale(2674,3288,[(3301,"400"),(3348,"300"),(3394,"200"),(3440,"100")])
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


