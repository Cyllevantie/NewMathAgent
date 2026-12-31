# -*- coding: utf-8 -*-
"""多组条件下的信号对比。定量点为图示估读值，火山图背景为模拟分布。"""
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i%len(pal)] for i in (0,1,3)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(i) for i in (.1,.7,.45)]
    return "#ff0000","#bebebe","#000000"

red,grey,ink = colors()
rng = np.random.default_rng(8971)
W,H = 2780,3648
fig = plt.figure(figsize=(W/200,H/200))
canvas = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
canvas.set_axis_off()

def label(x,y,s,size=25,rot=0,ha="center",bold=True):
    if rot==45:
        # 斜排类别用字形轮廓，沿文字法向检查相邻行的净间隔。
        from matplotlib.font_manager import FontProperties
        from matplotlib.textpath import TextPath
        from matplotlib.patches import PathPatch
        from matplotlib.transforms import Affine2D
        path=TextPath((0,0),s,size=size,prop=FontProperties(weight="bold"))
        b=path.get_extents()
        transform=Affine2D().translate(-b.xmax,-(b.ymin+b.ymax)/2).rotate_deg(45).scale(1,-1).translate(x,y)
        canvas.add_patch(PathPatch(path,transform=transform+canvas.transData,fc="black",ec="none"))
        return
    canvas.text(x,y,s,fontsize=.36*size,rotation=rot,ha=ha,va="center",
                weight="bold" if bold else "normal",rotation_mode="anchor",linespacing=1.08)

def line(xx,yy,width=2,color="black",style="-"):
    canvas.plot(xx,yy,lw=.36*width,color=color,ls=style,solid_capstyle="butt",zorder=1)

def dots(xx,yy,diameter,color):
    canvas.scatter(xx,yy,s=(diameter*.36)**2,c=[color],linewidths=0,zorder=2)

for i,(x,y) in enumerate([(29,24),(845,24),(1566,24),(1922,24),
    (24,976),(637,976),(1207,976),(1743,976),(2280,976),
    (24,1886),(641,1886),(1202,1886),(1745,1886),(2292,1886),(29,2857),(751,2857)]):
    label(x,y,chr(65+i),56)

for x,y,t in [(446,23,"初始系统各指标的信号强度对比"),(1184,23,"输出单元的信号强度对比"),
              (1743,23,"单位信号含量"),(2330,23,"不同分离方法下输出单元的信号强度对比"),
              (357,979,"增强组输出单元\n系统一的响应强度测定"),(889,979,"分离组输出单元\n系统一的响应强度测定"),
              (1450,979,"标准组输出单元\n系统一的响应强度测定"),(2008,975,"系统一的响应强度测定"),
              (2520,975,"系统二的响应强度测定"),(337,1903,"48 小时定量检测\n系统二的响应强度测定"),
              (867,1903,"48 小时定量检测\n系统二的响应强度测定"),(1460,1899,"混合条件下的响应测定"),
              (1986,1899,"混合条件下的响应测定"),(2560,1899,"混合条件下的响应测定"),
              (396,2883,"循环系统的稳定性测定"),(971,2878,"增强组输出单元\n系统一的响应强度测定\n温度循环 10 次")]:
    label(x,y,t,27 if y<1000 else 24)

# (目标点横纵坐标，注释中心横纵坐标)，以原始构图的归一化绘图区为参照
notes = [
[(206,229,213,246),(186,326,203,345),(231,414,213,395),(216,489,197,438),
 (224,471,213,605),(261,449,283,465),(259,510,336,538),(268,542,332,586),
 (558,170,595,169),(527,250,489,230),(585,277,621,262),(532,297,458,324),
 (558,289,648,293),(537,325,462,357),(541,331,628,321),(501,341,476,394),
 (602,340,660,353),(532,369,646,381),(538,372,640,406),(564,404,654,444),
 (740,428,734,411),(592,467,676,482),(683,534,716,507),(524,447,518,547)],
[(917,217,963,150),(944,265,990,198),(976,277,989,232),(972,313,944,292),
 (1008,294,963,339),(961,374,948,360),(981,449,947,418),(990,388,949,470),
 (1015,350,959,557),(1013,256,1091,230),(1034,311,1086,262),(1041,339,1097,293),
 (1023,335,1090,326),(1027,375,1094,355),(1189,284,1198,267),(1218,374,1182,323),
 (1183,360,1150,378),(1183,395,1159,410),(1183,471,1146,472),(1262,330,1262,298),
 (1253,351,1295,366),(1296,332,1370,302),(1315,339,1356,341),(1206,453,1331,402),
 (1270,434,1351,444),(1264,452,1343,477),(1281,499,1372,512),(1238,540,1278,554),(1433,167,1395,167)],
[(1991,253,2003,267),(2053,362,2022,347),(2231,116,2186,114),(2212,184,2167,168),
 (2235,211,2078,212),(2226,233,2183,239),(2187,277,2144,270),(2210,343,2161,309),
 (2182,363,2141,346),(2153,384,2108,384),(2200,380,2123,416),(2276,429,2224,425),
 (2185,451,2148,465),(2242,529,2214,513),(2191,545,2131,543),(2210,572,2171,574),
 (2257,569,2242,553),(2268,580,2272,618),(2273,183,2308,167),(2355,230,2403,201),
 (2355,233,2423,245),(2738,267,2711,251),(2652,346,2673,330),(2624,383,2586,366),
 (2667,391,2731,387),(2666,421,2694,437),(2669,554,2684,570)]]

def volcano(k,left,right,top,bottom,zero,dx,dy,xt,yt,threshold,xcaption):
    line([left,left,right],[top,bottom,bottom],4.6)
    for n in xt:
        x=zero+dx*n
        line([x,x],[bottom,bottom+28],4.6)
        if k!=2 or n%5==0:
            label(x,bottom+43,str(int(n)),29,bold=False)
    for n in yt:
        y=bottom-dy*n
        line([left-19,left],[y,y],4.6)
        if k!=2 or n%2==0:
            label(left-37,y,str(n),28,bold=False)
    label(left-69,350,"−log10（显著性水平）",27,90)
    label((left+right)/2,bottom+76,xcaption,26)
    for x in [zero-threshold,zero+threshold]:
        line([x,x],[top,bottom],2,"#959595",":")
    cut=[562,543,605][k]
    line([left+5,right],[cut,cut],[4,2,4][k],"#888888",":")
    # 异方差漏斗，左侧高密度分量与右侧稀疏分量分别采样。
    count=[4050,1710,2090][k]
    neg=rng.random(count)<[.68,.82,.91][k]
    u=rng.gamma([2.3,2.1,2.5][k],np.where(neg,[18,16,33][k],[16,17,18][k]))
    x=zero+np.where(neg,-u,u)
    amp=np.where(neg,[.042,.051,.020][k],[.019,.013,.007][k])
    height=[455,495,557][k]*(1-np.exp(-u*amp))**1.7*rng.beta(1.16,[3.8,2.4,1.7][k],count)
    y=bottom-height+rng.uniform(-2,3,count)
    good=(x>left+2)&(x<right-5)
    sig=(y<cut)&(np.abs(x-zero)>threshold)
    for mask,col in [(good&~sig,grey),(good&sig,red)]:
        dots(x[mask],y[mask],[10,8.7,7.2][k],col)
    if k==0:
        dots([471,339,341,340,332,348,491],[99,228,269,286,317,297,289],10,grey)
    if k==1:
        dots([1029,1042],[117,144],8.7,red)
    if k==2:
        dots([2532,2556,2545,2577],[388,390,432,460],7,grey)
    for j,(x,y,a,b) in enumerate(notes[k]):
        if abs(x-a)>40 or abs(y-b)>21:
            f=min(31/max(abs(x-a),.1),10/max(abs(y-b),.1))
            line([x,a+(x-a)*f],[y,b+(y-b)*f],1.6)
        dots(x,y,[10,8.7,7.2][k],red)
        label(a,b,f"指标{j+1:02}",19,bold=False)

volcano(0,159,769,82,697,387,114,100,range(-2,4),range(0,7,2),114,"log2（增强组与标准组的初始信号比值）")
volcano(1,912,1458,88,698,1105,38.6,119,[-5,0,5],range(6),38.6,"log2（增强组与标准组的输出信号比值）")
volcano(2,1971,2776,86,687,2497,42.1,72.7,np.arange(-10,6,2.5),range(9),84,"log2（增强组与分离组的输出信号比值）")

dose=["未激活","激活","3×10^8 单位/毫升 + 激活","1×10^9 单位/毫升 + 激活","3×10^9 单位/毫升 + 激活","1×10^10 单位/毫升 + 激活"]
groups=["激活 + 增强条件下的输出单元","激活 + 标准条件下的输出单元","激活 + 分离组单元","激活 + 可溶组分","激活","未激活"]
four=groups[:2]+groups[-2:]
def panel(key,x0,x1,top,base,first,space,lo,hi,step,caption,ticks,values,brackets=(),bar=31):
    def sy(v):
        return base-(v-lo)*(base-top)/(hi-lo)
    thin=key=="H"
    width=3 if thin else 4.5
    line([x0,x0,x1],[top,base,base],width)
    for v in np.arange(lo,hi+step*.1,step):
        y=sy(v)
        line([x0-15,x0],[y,y],width)
        label(x0-18,y,f"{v:.1f}" if step<1 else str(int(v)),22 if key in "LMNP" else 24,ha="right")
    if caption:
        label(x0-(119 if key in "IO" else 91 if key=="N" else 79),(top+base)/2,caption,24,90)
    if ticks:
        assert space/np.sqrt(2)>26, "相邻类别间距不足"
    for i,group in enumerate(values):
        x=first+i*space
        if ticks:
            line([x,x],[base,base+15],width)
            label(x+7,base+26,ticks[i],22 if space<50 else 23,45,"right")
        # 重复值横向排开，纵坐标保持不变。
        v=np.array(group)
        yy=sy(v)
        diameter=10 if key in "HLMN" else 12 if key in "IJKOP" else 13
        offsets=np.zeros(len(v))
        for j in range(len(v)):
            hits=np.where(np.abs(yy[:j]-yy[j])<diameter*.85)[0]
            for offset in (0,-1,1,-2,2,-3,3):
                if offset not in offsets[hits]:
                    offsets[j]=offset
                    break
        m=sy(v.mean())
        if key not in "CN":
            e=v.std(ddof=1)*(base-top)/(hi-lo)
            w=1.2 if key in "EFGLMP" else 2.5
            line([x,x],[m-e,m+e],w,ink)
            for z in (m-e,m+e):
                line([x-bar*.26,x+bar*.26],[z,z],w,ink)
        line([x-bar/2,x+bar/2],[m,m],2 if key in "CEFGLMOP" else 6 if key=="H" else 4,ink)
        dots(x+offsets*diameter*.81,yy,diameter,ink)
    for a,b,y,n in brackets:
        xa,xb=first+a*space,first+b*space
        line([xa,xa,xb,xb],[y+14,y,y,y+14],1.15)
        label((xa+xb)/2,y-12,"*"*n,30 if key in "LMN" else 33)

panel("C",1642,1842,186,500,1682,60.5,0,1.5,.5,"含量（毫克/10^11 单元）",["标准组输出单元","增强组输出单元","分离组输出单元"],[[1.11,1.03,.76],[1.37,1.28,1.10,.91],[.29,.23,.13]],bar=41)
for k,(left,right,first,data,stars) in enumerate([
 (169,496,203,[[.04,.04,.04],[1.09,1.12,1.10,.70],[.82,.64,.67],[.58,.53,.62],[.70,.59,.42],[.66,.42,.34]],[3,2,2,1]),
 (709,1037,743,[[.06,.01,.01],[1.03,.98,.98],[.89,.84,.88],[.87,.77,.66],[.68,.61,.67],[.74,.53,.46]],[3,3,1]),
 (1284,1611,1317,[[.02,.01,.01],[1.25,1.02,.86,.86],[.99,.90,.81,.73],[.97,.83,.56,.59],[.54,.55,.48,.51],[.48,.35,.29,.34]],[3,3,1])]):
    panel("EFG"[k],left,right,1168,1509,first,51.8,0,1.5,.5,"指标一（相对值）",dose,data,[(1,5-j,[1076,1108,1141,1190][j],n) for j,n in enumerate(stars)],35)
panel("H",1862,2092,1166,1512,1908,69,0,.5,.1,"指标一（相对值）",["分离组单元 + 激活","标准组输出单元 + 激活","增强组输出单元 + 激活"],[[.41,.4,.38,.37,.33,.29],[.42,.41,.42,.34,.28],[.355,.34,.255,.23,.235]],[(1,2,1141,1)],46)
panel("I",2405,2663,1165,1510,2435,45.3,25000,50000,5000,"指标二（平均强度）",groups,[[38400,35400,37000,36900],[34600,38700,38600,38500],[35600,41400,39900,38900],[42800,41100,42700,42100],[45900,44400,43300,44100],[29100,27000,26900,27000]],[(0,4,1076,3),(1,4,1108,3),(2,4,1141,3),(0,3,1190,3),(1,3,1220,2),(2,3,1249,1)])
for k,data in enumerate([[[.09,.14,.12],[.16,.163,.16,.134],[.182,.152,.107,.117],[.414,.34,.226,.243],[.427,.386,.31,.32],[0,0,0]],
 [[.74,.57,.75,.59],[.64,.56,.64,.64],[.71,.59,.65,.64],[1.19,.92,.87,.89],[.94,.85,.72,.84],[.08,.01,.01]]]):
    a=540*k
    panel("JK"[k],169+a,445+a,2112,2458,200+a,45,0,[.5,1.5][k],[.1,.5][k],["指标一（单位/毫升）","指标三（单位/毫升）"][k],groups,data,[(j,4,2021+j*33,[3,3,3][j] if not k else [1,2,1][j]) for j in range(3)]+[(1,3,2150,2+k)])
    line([200+a,290+a],[2178,2178],1.2)
panel("L",1288,1577,2112,2458,1349,62.5,0,6,2,"目标群占比（%）",four,[[5.74,4.59,4.74,4.57,4.48,4.58],[4.38,4.09,3.92,3.92,4.18,3.9],[3.93,3.2,2.75,2.65,2.73,2.65],[2.08,1.73,1.1,.91,.98,.97]],[(0,2,2054,3),(1,2,2087,2)],41)
panel("M",1858,2136,2112,2458,1907,62.5,0,10,2,"增长单元占比（%）",four,[[3.8,5.25,5.33,5.32,5.47,4.92],[2.97,2.87,2.6,3.2,2.47,2.89],[5.72,6.36,8.27,7.57,7.98,8.45],[2.73,2.2,1.8,2.07,2.58,2.04]],[(0,2,2054,3),(1,2,2087,3)],41)
panel("N",2404,2686,2112,2457,2454,62.5,0,1500,500,"指标四（计数/单元）",four,[[1170,1400,1430,1080],[985,1040,1050,960,985],[913,827,792,827],[340,369,304,354]],[(0,2,2087,1)],41)
panel("O",212,601,3239,3422,260,73,0,2000,500,"",["初始","对照","增强组输出单元","标准组输出单元","参照组"],[[780,590,126,0,15,10,12],[1300,840,765,575,512,440,133,128,0,0,55],[560,490,480,340,252,233,223,254,55,113],[1100,910,786,622,256,266,90,111,150]],bar=48)
panel("O",212,224,3020,3125,552,73,30000,40000,5000,"",[],[[38700,33600]],bar=48)
label(94,3221,"循环系统复合信号强度（微克/升）",24,90)
line([552,552],[3422,3440],4.5)
label(559,3444,"参照组",23,45,"right")
panel("P",805,1105,3107,3417,836,47.4,0,1.5,.5,"指标一（相对值）",dose,[[.02,.01,.02],[1.12,1.02,.98,.9],[1.16,.91,.83,.72],[.59,.52,.39,.40],[.39,.32,.37,.36],[.44,.38,.39,.39]],[(1,5,2987,3),(1,4,3018,3),(1,3,3051,3)])
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.03,facecolor="#FFFFFF")
plt.close(fig)
