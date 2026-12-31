# -*- coding: utf-8 -*-
"""分区信号对比。数据按示意图估读，密度轨迹为确定性模拟。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle
from matplotlib.colors import to_rgb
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
plt.rcParams["savefig.pad_inches"] = 0.0
W,H=2917,3113
fig=plt.figure(figsize=(W/240,H/240))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
black="#231f20"
colors=["#006b39","#c51b2b","#283895","#00aeef","#ac794d",
        "#cdcecf","#f59795","#fcf5b8","#eee790","#fad505","#ebba1d","#ca8029","#754c29",
        "#11bde9",black,"#eb2726","#cac7c7","#a1ce59","#ecc6c6"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
elif os.getenv("NMA_FIG_CMAP"):
    colors=list(plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(colors))))
green,red,blue,cyan,tan=colors[:5]
stack,series=colors[5:13],colors[13:]
def tint(c,p):
    return 1-p*(1-np.array(to_rgb(c)))
def txt(x,y,s,size=39,c=black,ha="center",rot=0,b=True):
    ax.text(x,y,s,fontsize=size*.3,color=c,ha=ha,va="center",rotation=rot,
            weight="bold" if b else "normal",zorder=8)
def line(x,y,u,v,c=black,w=3.5,ls="-"):
    ax.plot([x,u],[y,v],color=c,lw=w*.3,ls=ls,solid_capstyle="butt",zorder=3)
def box(x,y,w,h,c,edge="none"):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=1))
def dot(x,y,r,c=black,w=0):
    ax.add_patch(Circle((x,y),r-w/2,fc=tint(c,.46) if w else c,ec=c,lw=w*.3,zorder=4))
def bracket(x,y,v,c=black,d=14):
    ax.plot([x+d,x,x,x+d],[y,y,v,v],color=c,lw=1)
rng=np.random.default_rng(8649)
for p,x,y in zip("ACBDEF",[24,1518,24,1518,24,563],[33,33,1506,1506,2275,2275]):
    txt(x,y,p,58)
txt(737,41,"各系统分区的单位信号变化负荷",47)
txt(2160,41,"各系统分区的信号变化特征构成",47)
labels=["全系统汇总","无重复单元","重复单元汇总","分区 01","分区 02","分区 03","分区 04","简单重复区","低复杂度区","分区 07","无重复单元"]+["子区 07-"+str(i) for i in range(1,6)]
ys=np.r_[np.linspace(140,643,10),np.linspace(952,1231,6)]
loads=[.945,.78,.724,.768,.99,1.06,1.37,1.48,1.52,2.965,.78,2.465,1.59,1.205,6.08,3.855]
sizes=[31,23,13,16.5,19.5,16.5,10.5,13,10.5,17,23,15,9.5,10,14,10]
# 各项为特征编号及其累计占比
segments=[[(6,13),(4,42.8),(3,97.9)],[(6,10.8),(4,37),(3,87.6),(1,99.8)],
          [(6,11),(4,40),(3,97.8)],[(6,18.7),(5,26.4),(4,58.5),(3,97.8)],
          [(6,13.1),(4,41.8),(3,97.9)],[(6,15.2),(4,48.2),(3,98.9)],
          [(6,24.7),(4,67.1),(3,99.4)],[(7,33.8),(3,97.3)],[(4,32.6),(3,98.6)],
          [(7,17.6),(4,43.6),(3,97.4)]]
segments += [segments[1],[(4,42.8),(3,95.4)],[(4,25.3),(3,100)],[(3,100)],
             [(7,23.5),(4,78.7),(2,94.1),(1,99.5)],[(7,33.9),(5,50.5),(4,78.6),(3,93.2),(1,100)]]
for x in [403,1913]:
    left=x==403
    for top,bottom in ([(107,688),(902,1264)] if left else [(107,682),(915,1264)]):
        end=1344 if left else 2654
        if left:
            for j in range(1,7):
                line(x+148.15*j,top,x+148.15*j,bottom,"#f8f8f8" if j%2 else "#e6e7e8",6)
            line(519,top,519,bottom,green,5,(0,(3,3)))
        line(x,top,x,bottom)
        line(x,bottom,end,bottom)
        for j in range(7 if left else 6):
            tx=x+j*148.15
            line(tx,bottom,tx,bottom+14)
            txt(tx,bottom+32,("0" if not j else f"{j}×10$^{{-5}}$") if left else f"{20*j}%",32,b=False)
        txt((x+end)/2,bottom+94,"单位信号变化负荷（次 / 单位长度）" if left else "信号变化特征占比（%）",39)
    bracket(x-340,224,678)
    txt(x-370,451,"重复单元分组",38,rot=90)
    bracket(x-244,984,1258,red)
    txt(x-272,1121,"分区 07",38,red,rot=90)
    for i,y in enumerate(ys):
        c=green if i in (1,10) else red if i>=9 else black
        txt(x-22,y,labels[i],38,c,"right")
        line(x-14,y,x,y)
        if left:
            ax.plot([405,1344],[y,y],color="#e6e7e8",lw=1.65,zorder=2)
            dot(x+148.15*loads[i],y,sizes[i],c,6 if c!=black else 0)
        else:
            a=0
            for k,z in segments[i]+[(0,100)]:
                box(x+7.41*a,y-26.5,7.41*(z-a),53,stack[k])
                a=z
ax.add_patch(Rectangle((1043,155),235,341,fc="white",ec=black,lw=1,zorder=3.5))
txt(1160,185,"信号变化数",37)
for i,y in enumerate([240,307,380,457]):
    dot(1085,y,[15,18,21,23][i])
    txt(1118,y,f"{i+1}0,000",38,ha="left",b=False)
for i,c in enumerate(stack):
    box(2673,204+48*i,43,43,c)
    txt(2721,225+48*i,f"类 {i+1:02}",31,ha="left",b=False)
bracket(2832,300,584,black,-8)
txt(2875,442,"扰动特征组",34,rot=270)
# 双轨信号密度
for n,y in enumerate([1659,1996]):
    mid=[859,749][n]
    box(356,y-136,1008,28,"#e3e4e5")
    for a in np.arange(364,1340,39):
        box(a,y-136,rng.uniform(6,37),28,rng.choice(["#77787a",black,"#9f9fa0","#58595b"]))
    box(mid-12,y-136,24,28,"white")
    ax.fill([mid-12,mid+12,mid+12,mid-12],[y-136,y-108,y-136,y-108],color=red,lw=0)
    txt(311,y-52,"信号变化数\n每 10 万单位",38,ha="right")
    txt(311,y+25,"分区 07",39,red,"right")
    txt(311,y+72,"独有区段",39,tan,"right")
    line(356,y-103,356,y)
    line(356,y,1364,y)
    for j in range(3):
        line(342,y-j*51.5,356,y-j*51.5)
        if j!=1: txt(324,y-j*51.5,str(j*10),26,rot=90,b=False)
    xx=np.linspace(356,1364,1600)
    mag=2+2*n+np.sin(xx*.032)**8*1.3
    for mu,s,h in ([(893,13,16),(929,5,15),(859,5,4)] if n==0 else [(749,17,6),(655,9,3)]):
        mag+=h*np.exp(-.5*((xx-mu)/s)**2)
    ax.fill_between(xx,y,y-np.minimum(rng.gamma(1.6,mag),94),color=red,lw=0)
    txt(574,y-74,["区段 01  80,000,000","区段 11  40,000,000"][n],20,b=False)
    line(680,y-82,680,y-65)
    sx=1313-38*n
    txt(sx-5,y-49,"1 千万单位",19,ha="right",b=False)
    line(sx,y-49,1353,y-49)
    for pos in (sx,1353): line(pos,y-56,pos,y-42)
    txt(mid-24,y+27,"子区 07-1 →",37,red,"right")
    box(mid-11,y+15,23,28,red)
    if n==0:
        box(871,y+15,40,28,cyan)
        box(920,y+15,15,28,cyan)
        txt(939,y+27,"← 子区 07-4",37,cyan,"left")
    for a in rng.uniform(356,1363,150-60*n):
        box(a,y+62,rng.uniform(.2,1),28,tint(tan,rng.random()*.55))
    for a,b in ([(844,911),(920,950),(422,427)] if not n else [(737,760)]):
        box(a,y+62,b-a,28,tan)
        for t in rng.uniform(a,b,(b-a)//3): box(t,y+62,.8,28,tint(tan,.45))
# 六类特征，每类 16 个通道。突出峰按图估读。
txt(2218,1527,"单点信号变化的特征分布",42)
step=1212/96
for k,c in enumerate(series):
    box(1664+203.5*k,1602,192,21,c)
    txt(1760+203.5*k,1583,f"变化 {k+1:02}",26)
peaks=[[.3,2.1,.2,.9,5.8,7.3,1.1,5.7,.2,1.2,.2,1.3,12,21.8,5.5,8.7],
       [.3,1.8,.3,.7,5.9,8,1,5.9,.2,1.2,.3,1,11.2,21.8,6.3,7.7],
       [.2,2.2,.2,.8,7,8.2,1.2,5.3,.2,.9,.2,.9,10,21.8,12.2,8.4],
       [.3,1.6,.4,.7,14.5,7.5,.9,4.8,.2,.1,.1,0,14,18,9.2,5.4],
       [.4,3.2,.3,.2,17.2,14.2,3,17.8,.0,2.3,0,0,14.8,17.3,6.8,10.4]]
for k,y in enumerate([1855,2157,2414,2673,2931]):
    unit=[9.9,9.9,9.9,12,12][k]
    vals=rng.uniform(.03,.23,96)
    vals[32:48]=peaks[k]
    vals[[4,5,6,7,9,15]]=[[4.2,.5,.6,1.8,.2,.5],[5.2,.8,1.1,2.7,.1,.5],[1.8,.4,.6,1.5,.1,.5],[3.1,.6,.3,2.7,.1,2.1],[2.2,.1,.7,3.5,2.3,.4]][k]
    vals[[20,23,28,31,51,55,60,63,64,67,71,75,76,79,87,91,95]]=rng.uniform(.14,1.08,17)
    vals[16:32]*=.35
    vals[64:]*=[.95,1,.62,.5,.4][k]
    if k==4: vals[[23,55,71,79,88]]=[.7,1.4,.9,1.3,1.4]
    ax.bar(1662+step*(np.arange(96)+.5),-vals*unit,bottom=y,width=11.4,color=np.repeat(np.array([to_rgb(c) for c in series]),16,axis=0),linewidth=0)
    line(1662,y-228,1662,y+11)
    line(1662,y+11,2875,y+11)
    for j in range(5):
        h=y-5*j*unit
        line(1655,h,1662,h)
        if j%2==0 and j<4+(k<3): txt(1634,h,f"{5*j}%",30,rot=90,b=False)
    for j in range(96):
        x=1662+step*(j+.5)
        line(x,y+11,x,y+18)
        if k==4: txt(x,2961,f"{j+1:02}",10,series[j//16],rot=90,b=False)
    txt(2867,y-200,labels[[1,5,11,7,14][k]],40,green if k==0 else black,"right")
    if k:
        factor,diff=[(1.36,.003),(3.15,.031),(1.89,.070),(7.78,.124)][k-1]
        txt(2867,y-145,f"信号变化负荷为基准的 {factor:.2f} 倍\n特征谱余弦差异为 {diff:.3f}",29,ha="right",b=False)
for y in [1747,2428]: txt(1579,y,"三元组合占比（%）",35,rot=90)
for x in [2124,2162]:
    line(x,1623,x,2944,stack[-1],1.6,(0,(4,4)))
    ax.arrow(x,2996,0,-25,width=3,head_width=13,head_length=11,color=stack[-1],length_includes_head=True)
txt(2143,3016,"类别 08 特征",33,stack[-1])
# 余弦距离
line(185,2270,185,2839)
for i in range(8):
    y=2839-i*76
    line(185,y,301,y,"#e6e7e8" if i%2==0 else "#fafafa",3)
    line(178 if i%2 else 171,y,185,y)
    if not i%2: txt(150,y,f"{i*.05:g}",31,rot=90,b=False)
line(185,2839,301,2839)
txt(52,2580,"相对余弦距离",39,rot=90)
txt(102,2580,"以无重复单元为基准",38,green,rot=90)
for x,y in [(243,2315),(243,2626),(243,2651),(243,2714),(219,2734),(265,2738),(219,2764),(265,2791),(243,2799),(219,2803),(219,2829),(243,2834),(265,2834)]:
    dot(x,y,11,red if y in (2764,2829) else blue,3.5)
for x,y,i in [(263,2315,15),(260,2622,13),(260,2652,14),(263,2705,12),(282,2735,6),(239,2765,8),(284,2795,11)]:
    txt(x,y,labels[i],25,ha="left",b=False)
box(150,2865,301,164,"white",black)
txt(300,2888,"特征谱是否有别于",28)
txt(300,2923,"无重复单元",28,green)
for i,c in enumerate([blue,red]):
    dot(209,2963+39*i,11,c,3)
    txt(227,2963+39*i,["是（p < 0.01）","否"][i],27,ha="left",b=False)
# 对数坐标下的趋势及区间估计
txt(1070,2209,"预测变化倾向与实际变化负荷",41)
txt(1393,2285,"信号变化率升高",38,ha="right")
txt(618,2656,"预测相对变化倾向",39,rot=90)
txt(668,2656,"以无重复单元为基准",38,green,rot=90)
txt(1080,3034,"相对信号变化负荷",39)
txt(1080,3083,"以无重复单元为基准",39,green)
for x in np.arange(1,8.41,.1):
    u=767+295*np.log(x)
    line(u,2335,u,2935,"#f8f8f8",3)
for y in np.arange(.3,3.75,.05):
    v=2656-232*np.log(y)
    line(767,v,1393,v,"#f8f8f8",3)
for x in [1,2,3,5,8]:
    u=767+295*np.log(x)
    line(u,2335,u,2935,"#e6e7e8",3)
    line(u,2935,u,2949)
    txt(u,2967,f"{x:.1f}",31,b=False)
for y,v in zip([.3,1,3],[2935,2656,2388]):
    line(754,v,767,v)
    line(767,v,1393,v,"#e6e7e8",3)
    txt(734,v,f"{y:.1f}",31,rot=90,b=False)
line(767,2935,1393,2935)
line(767,2318,767,2949,green,7)
line(754,2656,1410,2656,green,7)
t=np.linspace(0,1,120)
ax.fill_between(895+477*t,2656-90*t-230*t*t,2935-460*t+158*t*t,color="#999aa0",alpha=.33,zorder=3.2,lw=0)
line(895,2797,1372,2483,red,3.5,(0,(6,3)))
for x,y,lx,ly,i in [(895,2865,841,2824,13),(978,2669,979,2626,12),(1106,2650,1206,2681,11),(1238,2561,1164,2546,15),(1372,2505,1305,2468,14)]:
    dot(x,y,14,red,6)
    txt(lx,ly,labels[i],34)
txt(782,2374,"R² = 0.91\np = 0.01",31,ha="left",b=False)
for j in range(150):
    p=(j+1)/150
    box(772+j*3.95,2318,4.3,14,tint(red,p))
    box(1396,2649-j*2.03,14,2.5,tint(red,p))
    box(1396,2661+j*1.64,14,2,tint(blue,p))
for x,y,dx,dy,c in [(1363,2325,29,0,red),(1403,2364,0,-29,red),(1403,2906,0,29,blue)]:
    ax.arrow(x,y,dx,dy,width=12,head_width=34,head_length=28,color=c,length_includes_head=True)
txt(1441,2465,"变化倾向较高",38,rot=270)
txt(1441,2808,"变化倾向较低",38,rot=270)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

