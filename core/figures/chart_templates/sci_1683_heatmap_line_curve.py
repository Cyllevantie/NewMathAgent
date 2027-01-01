"""虚构设备分组和模拟信号统计图。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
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
rng = np.random.default_rng(8512)
theme = os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")
pal = get_palette("auto") if theme else []
def col(i, default):
    return pal[i % len(pal)] if theme else default
fig = plt.figure(figsize=(3321/180,2720/180))
ax = fig.add_axes([0,0,1,1],xlim=(0,3321),ylim=(2720,0))
ax.axis("off")
def label(x,y,s,size=20,c="black",bold=False,align="left",rot=0):
    ax.text(x,y,s,fontsize=size*.4,color=c,weight="bold" if bold else "normal",
            ha=align,va="center",rotation=rot)
def seg(x,y,X,Y,c="black",w=2.4):
    ax.plot([x,X],[y,Y],lw=w*.4,color=c,solid_capstyle="butt")
def box(x,y,w,h,c,edge="black"):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=edge,lw=1.05))
for k,x,y in zip("ABCD",[16,1922,16,1922],[35,35,1273,1273]):
    label(x,y,k,60,bold=True)
label(106,145,"综合工况分类",38,bold=True)
label(1984,145,"局部特征",38,bold=True)
box(585,352,832,428,col(4,"#f3f0f7"),"none")
box(585,780,832,130,col(5,"#fbf0f5"),"none")
for x,y,Y,t in [(1425,100,258,"稳定负载设备组"),(1425,265,345,"周期性调节设备与分级控制单元"),
                (1425,354,909,"连续运行设备与自动调节单元"),(1425,915,951,"间歇运行设备组"),
                (1270,354,780,"子类别一"),(1113,783,909,"子类别二")]:
    seg(x,y,x,Y)
    label(x+12,(y+Y)/2,t,26,bold=True)
blue,red,orange,purple,green = [col(i,c) for i,c in enumerate(["#168fff","#ff122c","#ff8900","#9452ff","#008c13"])]
# Each subtree is generated independently from a group size and a plotting width.
def draw_tree(right):
    x0 = 1944 if right else 60
    dy = 21.3 if right else 21.6
    row = 0
    def cluster(n,start,end,ink,series,dense=False):
        nonlocal row
        a = row
        row += n
        def build(lo,hi,x):
            if hi-lo==1:
                y=102+lo*dy
                node=max(x,end+rng.uniform(0,12 if dense else 32))
                unit=rng.choice(["调速模块","采集模块","控制模块","输出接口","联动装置"])
                name=f"设备 {series:02d}-{lo+101}  {unit}"
                if dense and ink!=red:
                    name+=f"  监测站 {series+lo:03d}" + rng.choice(["  变负载模拟工况","  长周期连续采样","  标准循环监测","  自动调节模式"]) + f" {lo+1:02d}"
                elif ink!=red and rng.random()<.39:
                    name+="  分区测试  联动运行"
                label(node+5,y,name,19.4,ink,right or ink==red)
                return node,y
            cut=lo+int(np.clip(round((hi-lo)*rng.uniform(.34,.66)),1,hi-lo-1))
            out=[]
            for l,h in ((lo,cut),(cut,hi)):
                p,q=build(l,h,x+(end-x)*rng.uniform(.28,.57))
                seg(x,q,p,q)
                out.append(q)
                if p-x>35:
                    label(p-4,q-5.5,str(rng.integers(65,101)),10.5,align="right")
            seg(x,out[0],x,out[1])
            return x,np.mean(out)
        return build(a,row,start)
    def join(x,u,v):
        for p,q in (u,v):
            seg(x,q,p,q)
            if p-x>31:
                label(p-5,q-5.5,str(rng.integers(77,101)),10.5,align="right")
        seg(x,u[1],x,v[1])
        return x,(u[1]+v[1])/2
    if right:
        a=cluster(19,2272,2290,blue,21,True)
        b=cluster(7,2285,2303,red,22)
        c=cluster(4,2268,2292,orange,23)
        d=cluster(8,2244,2278,purple,24)
        e=cluster(2,2272,2304,green,25)
        f=cluster(2,2265,2320,"black",26)
        g=cluster(6,2147,2310,"black",27)
        h=cluster(3,1993,2395,"black",28)
        top=join(2200,join(2230,join(2247,a,b),c),join(2215,d,e))
        root=join(x0,join(1985,join(2018,top,f),g),h)
    else:
        a=cluster(8,524,605,"black",11)
        b=cluster(4,562,645,"black",12)
        c=cluster(20,629,653,"black",13,True)
        d=cluster(6,631,641,red,14)
        e=cluster(2,553,600,"black",15)
        f=cluster(6,402,758,"black",16)
        g=cluster(2,448,554,"black",17)
        h=cluster(3,195,475,"black",18)
        top=join(482,join(507,a,join(551,b,join(590,c,d))),e)
        root=join(x0,join(195,join(314,top,f),g),h)
    seg(x0-9,root[1],x0,root[1])
    x=2195 if right else 422
    seg(x-31,1196,x+31,1196)
    label(x,1210,"0.3" if right else "0.2",16,align="center")
draw_tree(False)
draw_tree(True)
label(3134,15,"模拟模式判定",24,bold=True,align="center")
seg(2958,33,3315,33)
for x,s in [(3025,"模式甲"),(3230,"模式乙")]:
    label(x,57,s,24,bold=True,align="center")
for y,Y,v,z in [(85,498,"低",""),(507,644,"高",""),(650,810,"","高"),(821,900,"低",""),(907,947,"待定","待定"),(994,1070,"高",""),(1140,1180,"高","")]:
    seg(2934,y,2934,Y)
    for x,t in [(3020,v),(3230,z)]:
        if t:
            label(x,(y+Y)/2,t,21,red if t=="高" else blue if t=="低" else "black",True,"center")
label(3020,610,"（模拟组）",19,bold=True,align="center")
# Process stages
for x,y,w,h,i,t in [(204,1331,680,50,2,"准备阶段"),(874,1343,387,51,2,"调节阶段"),(1255,1330,225,51,1,"运行"),
                    (1484,1341,29,51,0,"甲"),(1515,1331,29,50,0,""),(1529,1341,30,52,0,""),
                    (1561,1331,29,50,0,"丁"),(1592,1341,25,52,1,"戊"),(1618,1331,30,50,1,"己"),
                    (1659,1300,15,42,0,""),(1648,1342,83,51,1,"辛")]:
    box(x,y,w,h,col(i,["#92cdfc","#ff99ce","#ffcf68"][i]))
    if t:
        label(x+w/2,y+h/2,t,33 if w>40 else 22,align="center")
for x,y,s in [(1528,1299,"乙"),(1545,1424,"丙"),(1666,1270,"庚")]:
    label(x,y,s,30,align="center")
chart=fig.add_axes([198/3321,134/2720,1582/3321,1090/2720])
chart.patch.set_visible(False)
chart.set(xlim=(0,800),ylim=(0,100),xticks=np.arange(0,801,100),yticks=np.arange(0,101,20))
chart.spines[["top","right"]].set_visible(False)
chart.tick_params(labelsize=12,length=4,width=1,pad=6)
for t in chart.get_xticklabels()+chart.get_yticklabels():
    t.set_weight("bold")
label(101,2041,"信号一致率（%）",37,bold=True,align="center",rot=90)
label(995,2690,"模拟采样轮次",37,bold=True,align="center")
u=np.linspace(0,1,304)
def dip(x,width):
    return np.exp(-.5*((u-x)/width)**2)
base=69+10*np.sin(9*u+2)-27*dip(.075,.11)-25*dip(.22,.014)-14*dip(.37,.012)-38*dip(.75,.023)-76*dip(.886,.017)
base+=3*np.cos(71*u)+2*np.sin(133*u)+rng.normal(0,1,len(u))
colors=["#214d96","#ff6bc3","#ffda4b","#4e7829","#ff0505","#aca8a8","#c2dfab","#00cfea","#ff8c00","#a16b2d"]
for i,c in enumerate(colors):
    if i<5:
        y=99+np.sin(63*u)*.4+np.sin(9*u+i)*.45-1.6*dip(.06,.04)-1.5*dip(.24,.013)-2*dip(.87,.03)
        if i<2:
            y-=12*dip(.725,.016)+15*dip(.771,.016)
        y+=rng.normal(0,.14,len(u))
    elif i==5:
        y=base*.52+45-18*dip(.75,.034)+rng.normal(0,.6,len(u))
    else:
        k=[-1,0,15,-12][i-6]
        y=base+k*(.25+.85*dip(.1,.16)+.7*dip(.79,.065))+rng.normal(0,1.35,len(u))
        if i in [6,7,9]:
            y-=13*dip(.11,.04)+18*dip(.77,.009)
    c=col(i,c)
    width=[8,4,8,4,5,5,5,5,5,5][i]
    chart.plot(12+758*u,y,color=c,lw=width*.44,solid_capstyle="round")
    cy=1991+57.4*i
    seg(884,cy,953,cy,c,width)
    label(961,cy,f"调节工况  {i+1:02d}" if i<5 else ["基准组","对照组甲","对照组乙","对照组丙","对照组丁"][i-5],30,"#474747",True)
# Independent synthetic score matrix
matrix=rng.normal(0,2.3,(15,12))+np.array([65,91,54,73,34,39,25,57,70,79,71,61])
matrix[8]-=7
matrix[9]+=12
matrix[10:]=rng.uniform(96,100,(5,12))
matrix[10:,-1]-=6
cmap=plt.get_cmap(os.environ["NMA_FIG_CMAP"]) if os.getenv("NMA_FIG_CMAP") else LinearSegmentedColormap.from_list("scores",[(0,"#92b6e3"),(.6,"#fffdf6"),(.8,"#ffc18a"),(1,"#fe8500")])
hm=fig.add_axes([2314/3321,160/2720,666/3321,1144/2720])
m=hm.pcolormesh(matrix,cmap=cmap,vmin=0,vmax=100)
hm.invert_yaxis()
hm.set_yticks(np.arange(15)+.5,[f"对照设备 {i+1:02d}" for i in range(10)]+[f"调节工况 {i+1:02d}" for i in range(5)])
hm.set_xticks(np.arange(12)+.5,[f"{i+1:02d}" for i in range(12)],rotation=45,ha="right",rotation_mode="anchor")
hm.tick_params(labelsize=11,length=5,width=1,pad=5)
label(2650,1362,"各编号指标一致率（%）",32,align="center")
cb=fig.colorbar(m,cax=fig.add_axes([3032/3321,166/2720,48/3321,1140/2720]),ticks=range(0,101,20))
cb.ax.tick_params(labelsize=11,direction="in",left=True,pad=6)
out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")

