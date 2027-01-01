# -*- coding: utf-8 -*-
"""多工况信号比较。依据图形估读分布与峰值，模拟数据仅用于复刻。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, Polygon
from matplotlib.colors import LinearSegmentedColormap, to_rgb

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

rng = np.random.default_rng(9104)
base = ["#f49f30","#286eb3","#4352a0","#ff7d39","#ff907e",
        "#92c4db","#0875ad","#009775","#df622d","#7070aa","#9cc889","#5da351","#ee2d89"]
theme = os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")
pal = list(get_palette("auto")) if theme else base
orange,blue,indigo,coral,dash,*bands = [pal[i%len(pal)] for i in range(len(base))]
cm = os.getenv("NMA_FIG_CMAP","").strip()
cold = plt.get_cmap(cm) if cm else LinearSegmentedColormap.from_list("cold",["#eff1f3","#c9dfef","#77bbdd","#278cc9","#07589e","#16376a"])
warm = plt.get_cmap(cm) if cm else LinearSegmentedColormap.from_list("warm",["#ffa02a","#ef2038","#8c0b20"])
W,H=1803,1213
fig=plt.figure(figsize=(W/100,H/100))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()

def label(x,y,s,size=20,ha="center",angle=0,bold=False):
    ax.text(x,y,s,fontsize=size*.72,ha=ha,va="center",rotation=angle,
            weight="bold" if bold else "normal",zorder=12,linespacing=1.14)
def line(x,y,u,v,c="k",lw=1.3,**kw):
    ax.plot([x,u],[y,v],color=c,lw=lw*.72,solid_capstyle="butt",zorder=7,**kw)
def box(x,y,w,h,c="none",edge="k",lw=1.35,z=6):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw*.72,zorder=z))
def dot(x,y,w,h,c,edge="none",lw=1,z=9):
    ax.add_patch(Ellipse((x,y),w,h,fc=c,ec=edge,lw=lw*.72,zorder=z))
def pointer(x,y,u,v,double=False):
    line(x,y,u,v,lw=2.4)
    for a,b,t in [(u,v,1),(x,y,-1)][:1+double]:
        d=t*np.array([u-x,v-y])/np.hypot(u-x,v-y)
        n=np.array([-d[1],d[0]])
        p=np.array([a,b])
        ax.add_patch(Polygon([p,p-15*d+6*n,p-11*d,p-15*d-6*n],fc="k",zorder=10))
def ticks(x,y,xs,ys,size=20):
    for px,value in xs:
        line(px,y,px,y+7)
        label(px,y+22,value,size=size)
    for py,value in ys:
        line(x-8,py,x,py)
        label(x-13,py,value,size=size,ha="right")
for x,y,s in [(14,14,"a"),(1301,14,"b"),(14,368,"c"),(1438,368,"d"),(238,955,"e"),(976,955,"f")]:
    label(x,y,s,32,bold=True)
names=["系统一","系统二","系统三"]
# 横向强度与对数变化量。采用异方差分布和强度相关的显著性边界。
for k,(x,y,r,b,x0,dx,y0,dy,num,neg) in enumerate([
    (97,60,423,240,112,21.75,151,16.4,15218,57),
    (531,64,849,237,535,28.4,151,12.05,12868,8),
    (948,50,1272,235,959,28.2,142,22.9,4176,2)]):
    line(x,y,x,b); line(x,b,r,b)
    xt=[[0,5,10],[0,2.5,5,7.5,10],[0,2.5,5,7.5,10]][k]
    yt=[[-5,-2.5,0,2.5,5],[-4,0,4],[-4,-2,0,2,4]][k]
    ticks(x,b,[(x0+i*dx,f"{i:.1f}" if i and k==1 else i) for i in xt],
          [(y0-i*dy,f"{i:.1f}" if i and k==0 else i) for i in yt])
    label((x+r)/2,16,names[k]+"：处理组与对照组")
    label((x+r)/2,292,"log$_2$(平均强度)")
    label(x-[82,70,65][k],149,"log$_2$(变化倍数)",angle=90)
    n=num+6500
    a=rng.normal([5.8,5.1,5.8][k],[1.55,1.3,1.25][k],n)
    if k==0:
        a[num:]=rng.normal(3.5,1,6500)
        z=rng.normal(2.5+.05*(a-5),.44+np.maximum(6-a,0)*.13)
        z[num:]=rng.normal(.42,.50+1.02*np.exp(-((a[num:]-2.4)/1.1)**2))
        thresh=.77+.31*np.maximum(5-a,0)**1.35
    elif k==1:
        z=rng.normal(2.9+.55*(a-5)-.078*(a-5)**2,np.clip(.95-.12*(a-4),.3,1.3))
        a[num:]=rng.normal(3.55,.55,6500)
        z[num:]=rng.normal(1.45,.54,6500)
        thresh=1.05+.4*np.maximum(4.3-a,0)+np.minimum(2.5,.75*np.maximum(a-4.3,0))
    else:
        z=rng.normal(1.49-.055*(a-6),np.clip(.43-.072*(a-5),.18,.8))
        a[num:]=rng.normal(5.15,.89,6500)
        z[num:]=rng.normal(.65,.23,6500)
        thresh=.48+.112*np.maximum(7-a,0)**1.56
    a=np.r_[a,rng.normal([2.55,2.7,3.3][k],.92,260)]
    z=np.r_[z,rng.normal([0,-.1,.24][k],[1.2,1,.46][k],260)]
    limit=np.r_[thresh,np.full(260,[1.95,2.1,1.13][k])]
    high=(z>limit)|(z<-limit)
    px=x0+a*dx; py=y0-z*dy
    inside=(px>x+7)&(px<r-6)&(py>y+19)&(py<b-30)
    for sel,c,alpha in [(~high,blue,.115),(high,orange,.42)]:
        take=inside&sel
        ax.scatter(px[take],py[take],s=[11,8,13][k],c=c,alpha=alpha,linewidths=0,zorder=2)
    line(x,y0,r,y0,dash,2.4,ls=(0,(4,3)))
    for pos,top,w,s in [
        ([125,552,970][k],[38,46,37][k],[287,286,274][k],f"上调信号：{num:,} 个峰"),
        ([175,594,1007][k],[197,204,193][k],[259,258,260][k],f"下调信号：{neg} 个峰")]:
        ax.add_patch(matplotlib.patches.FancyBboxPatch((pos,top),w,30,boxstyle="round,pad=0,rounding_size=15",ec=orange,fc="white",lw=1.6,zorder=8))
        label(pos+w/2,top+14,s)
# 百分比堆叠
line(1370,16,1370,239); line(1370,239,1495,239); line(1507,239,1581,239)
ticks(1370,239,[],[(228-2.02*i,i) for i in range(0,101,25)])
label(1300,127,"上调峰占比 (%)",angle=90)
for k,(x,heights) in enumerate([(1380,[74.5,13,3.5,3.5,.7,2.5,1,1.3]),(1436,[82.5,8,2.5,3,.5,2,1,.5]),(1520,[90.5,4,1.5,.8,.6,1.3,.7,.6])]):
    y=228
    for h,c in zip(heights,bands):
        y-=h*2.02
        box(x,y,49,h*2.02,c,"white",2)
    line(x+25,239,x+25,248)
    label(x+12,283,names[k],angle=45)
for i,s in enumerate(["三区末端","五区末端","外部区段","区间空白带","区间远端","区间近端","内部区段","启动区"]):
    box(1591,34+i*27.2,26,20,bands[-i-1],"white",1)
    label(1625,43+i*27.2,s,ha="left")
# 16 列平均峰和双区信号热图
for x,c,s in [(531,indigo,"启动区"),(693,coral,"非启动区")]:
    line(x,368,x+21,368,c,3.4); label(x+31,367,s,ha="left")
for x,r,s in [(135,334,"系统一 原始状态"),(388,587,"系统一 改动状态"),(736,935,"系统二"),(1157,1355,"系统三")]:
    line(x,413 if x<1000 else 410,r,413 if x<1000 else 410)
    label((x+r)/2,399 if x<1000 else 395,s)
for i,x in enumerate([108,240,370,503,713,840,1132,1269]):
    line(x,443,x+111,443);label(x+56,429,["对照组","处理组"][i%2])
def heat(x,t,w,b,amp,col,low):
    rows=round((b-t)*1.35)
    q=np.linspace(0,1,rows)[:,None]
    ux=np.linspace(-1,1,66)
    sigma=[.215,.21,.296,.285,.41,.41,.4,.4,.21,.21,.26,.26,.14,.15,.128,.14][col]
    width=sigma*(1.17-.51*q)*rng.uniform(.88,1.1,(rows,1))
    center=rng.normal(0,.022,(rows,1))
    profile=np.exp(-.5*((ux-center)/width)**2)
    if col in (0,1,8,9):
        decay=np.exp(-q*4.3)*.56+.44*np.exp(-q*19)
    elif col in (2,3,10,11):
        decay=(1-q*.9)**1.44
    else:
        decay=np.exp(-1.86*q)
    if low: decay=.75*np.exp(-q*9)+.25*np.exp(-q*2.6)
    noise=rng.normal(0,1,(rows,66))
    grain=(noise+np.roll(noise,1,1)+np.roll(noise,2,1))*.57
    strength=amp*decay*rng.uniform(.82,1.18,(rows,1))
    data=strength*(profile+.13*np.exp(-ux**2/.65))
    data+=np.sqrt(amp)*(.036 if col<12 else .078)*grain*(1-.4*q)
    ax.imshow(data,extent=(x,x+w,b,t),aspect="auto",origin="upper",cmap=cold,
              interpolation="bilinear",vmin=0,vmax=1,zorder=1)
    box(x,t,w,b-t)
for group,(starts,w,top,bot,mid,end,maximum,step,scale) in enumerate([
    ([102,166.5,231,295.5,360.5,425,490,554.5],59.5,456,512,765,854,255,100,175),
    ([706,769.5,833,896.5],59.2,455.5,513,793,855,12,5,140),
    ([1116,1186.5,1256.5,1327],65,448,519,821,856.5,155,50,140)]):
    left=starts[0]
    for j,x in enumerate(starts):
        i=[0,8,12][group]+j
        box(x+1,top,w,bot-top)
        u=np.linspace(-1,1,101)
        for h,c in zip(([34,29,238,174,3,1,1,1, .55,.67,11.5,10.1,48,54,141,148][i],
                      [6,4,82,60,6,5,5,5,.42,.31,5.8,4.9,32,40,104,112][i]),[indigo,coral]):
            sigma=.155 if i<12 else .126
            p=.54/(1+(u/sigma)**4)+.46*np.exp(-.5*(u/(sigma*2.25))**2)
            p+=rng.normal(0,.005,len(u))
            ax.plot(x+1+w*(u+1)/2,bot-h*(bot-top)/maximum*p-.6,color=c,lw=2.4,zorder=4)
        amp=[.64,.61,1.2,1.12,.028,.003,.003,.003,.14,.16,.98,1.02,.61,.70,1.13,1.27][i]
        heat(x,bot+6,w,mid,amp,i,False)
        heat(x,mid+5,w,end,amp*.72,i,True)
    ticks(left,bot,[],[(bot-v*(bot-top)/maximum,v) for v in range(0,maximum+1,step)],size=18.5 if group==2 else 20)
    label(left-[81,68,81][group],483,"信号\n强度",19,angle=90)
    label(left-35,(bot+mid)/2,["启动区\n(11,340 个峰)","启动区\n(10,628 个峰)","启动区 (3,792 个峰)"][group],19,angle=90)
    if group==2: label(left-10,840,"非启动区\n(384 个峰)",19,ha="right")
    else: label(left-35,(end+mid)/2,["非启动区\n(3,878 个峰)","非启动区\n(2,240 个峰)"][group],18,angle=90)
    right=starts[1]+w
    ax.imshow(np.linspace(0,1,180)[None,:],extent=(left,right,end+18,end+7),cmap=cold,aspect="auto")
    box(left,end+7,right-left,11)
    label(left,end+33,"0"); label(right-12,end+33,scale)
    label((left+right)/2,913,"信号强度 (任意单位)",18)
    xx=starts[-1]+2
    pointer(xx,end+14,xx+62,end+14,True);label(xx+31,end+35,"2 千单位",18)
# 三组富集散点及高值标记
for g,(t,b,y0,dx,dy,step,xmax,ytop,noted) in enumerate([
    (415,565,559,92.5,.388,100,2,300,[(1683,428,1744,425,4),(1671,453,1742,446,6),(1661,470,1577,438,3),(1687,475,1728,478,1),(1710,501,1748,502,7),(1691,549,1698,518,0)]),
    (682,828,821,72.3,.318,100,3,400,[(1637,747,1647,707,4),(1632,755,1617,708,6),(1628,764,1586,771,3),(1640,778,1679,744,1),(1653,788,1674,775,7),(1648,813,1714,803,0)]),
    (976,1146,1138,50.9,.257,200,5,600,[(1609,1096,1576,1043,3),(1617,1092,1615,1035,4),(1652,1105,1687,1027,7),(1608,1104,1575,1081,6),(1623,1107,1579,1112,1),(1652,1127,1685,1084,0)])]):
    line(1518,t,1518,b);line(1518,b,1799,b)
    ticks(1518,b,[(1531+dx*i,i) for i in range(xmax+1)],[(y0-dy*i,i) for i in range(0,ytop+1,step)])
    label(1658,t-15,names[g]);label(1658,b+51,"富集比");label(1439,(t+b)/2,"−log$_{10}$(显著性)",angle=90)
    n=380
    a=np.clip(rng.normal(1,.30,n),0,2.4)
    z=rng.exponential(2,n)+np.maximum(a-1,0)*rng.gamma(2,16,n)
    a=np.r_[a,rng.normal([1.37,1.34,1.89][g],[.11,.10,.33][g],55),rng.uniform(1.8,[2.8,3.7,5.1][g],10)]
    z=np.r_[z,rng.gamma(2,[41,36,64][g],55),rng.exponential(35,10)]
    px=np.r_[1531+a*dx,[p[0] for p in noted]]
    py=np.r_[y0-z*dy,[p[1] for p in noted]]
    if g==1: px=np.r_[px,1685];py=np.r_[py,689]
    if g==2:
        px=np.r_[px,1604,1621,1652,1660];py=np.r_[py,1016,999,1017,1060]
        ax.scatter([1613,1619,1627,1632,1654,1659,1740,1786,1786],[983]*7+[1131,1135],marker="^",s=21,edgecolor="#646464",facecolor="none",lw=1.5)
    ok=(py>t+4)&(px<1797)
    ax.scatter(px[ok],py[ok],s=[32,30,46][g],facecolor=(*to_rgb(blue),.23),edgecolor=(*to_rgb("#7892cb" if not theme else blue),.55),lw=1.9)
    for a,z,tx,ty,v in noted:
        right=tx>a
        label(tx,ty,"项"+str(v) if v else "总项",19,ha="left" if right else "right")
        line(a,z,tx-3 if right else tx+3,ty+(11 if ty<z-20 else 0))
# 气泡矩阵
for i,(x,n) in enumerate(zip([399,486,581],names)):
    box(x,1033,77.5,178,lw=1)
    label(x+39,1017,n)
    for j,y in enumerate([1059,1101,1144,1186]):
        if i==0:
            line(x-10,y,x,y);label(x-17,y,["目标信号集合","第二阶段检查点","周期调节结构","第一版目标集合"][j],19,ha="right")
        d=[[20,19,16,17],[22,20,18,16],[28,25,6,21]][i][j]
        value=[[.69,.59,.34,.35],[.97,.70,.40,.28],[.63,.49,.24,.24]][i][j]
        dot(x+39,y,d,d,(*warm(value)[:3],.76),warm(.95) if theme else "#aa4138",3)
label(706,1033,"−log$_{10}$\n(误差率)",18)
for j,d in enumerate([11,18,22,26]):
    dot(692,1076+28*j,d,d,"white",warm(.95) if theme else "#ad443a",3.4);label(717,1075+28*j,5*(j+1),ha="left")
label(839,1046,"优势比")
ax.imshow(np.linspace(1,0,120)[:,None],extent=(789,814,1177,1068),cmap=warm,aspect="auto")
for j in range(5):
    yy=1078+j*24.3
    line(790,yy,795,yy,"white");line(809,yy,814,yy,"white");label(829,yy,6-j)
# 状态转移与区段示意，逐层矢量渐变
def shaded(x,y,w,h,c,txt):
    for a in np.linspace(1,.12,32):
        dot(x,y,w*a,h*a,1-(1-np.array(to_rgb(c)))*a**1.75,z=9)
    dot(x,y,w,h,"none",c,1.5,10)
    label(x,y-1,txt,14 if w<25 else 18)
for x in [1085,1197,1296]:
    u=np.linspace(0,1,140)
    for shift in [0,.2]:
        ax.plot(x+86*u+shift*86,1069-8*np.cos(5*np.pi*u),color="#a0a0a0",lw=2.5)
for x,y in [(1046,985),(1232,985),(1164,1047),(1309,1045)]:
    shaded(x,y,57,34,blue if theme else "#165295","核")
for x,y in [(1026,966),(1046,959),(1064,963)]: shaded(x,y,22,22,coral if theme else "#ff5d61","标")
box(1092,950,83,28,"#ffca46" if not theme else orange,"#ca9c22")
label(1133,963,"调节因子",18)
pointer(1081,985,1197,985);pointer(1207,1002,1175,1026);pointer(1257,1001,1290,1025)
line(1198,1059,1198,1042,lw=2.4);pointer(1197,1042,1254,1042)
for x,w,c in [(1128,75,bands[0]),(1271,31,blue),(1302,21,bands[2]),(1323,12,orange),(1335,6,bands[-1]),(1341,7,bands[-3])]:
    for a in np.linspace(1,.05,24):
        box(x+w*(1-a)/2,1069-10*a,w*a,20*a,1-(1-np.array(to_rgb(c)))*a,"none",0,7)
    box(x,1059,w,20,"none",c,1.5,8)
label(1066,1110,"所属\n区段",ha="right");label(1066,1179,"功能",ha="right")
for x,s in [(1165,"75–80%\n启动区"),(1312,"20–25%\n非启动区")]:label(x,1108,s)
label(1165,1179,"周期调控\n目标信号\n其他未知功能",19);label(1312,1179,"未知")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

