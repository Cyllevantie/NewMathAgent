# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse
from matplotlib.colors import LinearSegmentedColormap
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

gray,red,blue,orange = "#585858","#a50000","#0000ff","#ff6500"
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    p = list(get_palette("auto"))
    gray,red,blue,orange = [p[i%len(p)] for i in (4,0,1,2)]
cmname = os.getenv("NMA_FIG_CMAP","").strip()
fig=plt.figure(figsize=(800/72,929/72))
ax=fig.add_axes([0,0,1,1],xlim=(0,800),ylim=(929,0))
ax.axis("off")

def label(x,y,s,size=9,color="black",ha="center",bold=False,rot=0):
    ax.text(x,y,s,fontsize=size,color=color,ha=ha,va="center",weight="bold" if bold else "normal",rotation=rot)
def line(x,y,X,Y,c="black",w=.9):
    ax.plot([x,X],[y,Y],lw=w,color=c,solid_capstyle='butt',zorder=.5 if c=='#c5c5c5' else 2)
def box(x,y,w,h,c="none",edge="black",lw=1):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=edge,lw=lw))
def points(data,i):
    xs,ys=zip(*data)
    ax.scatter(xs,ys,s=33 if i==0 else 35,c=[gray,red][i],marker=['o','s'][i],
               edgecolors=["#333333",red][i],linewidths=.6,zorder=4)
def axis(x,top,bottom,width,ticks,size=9):
    line(x,top,x,bottom)
    line(x,bottom,x+width,bottom)
    for y,t in zip(np.linspace(bottom,top,len(ticks)),ticks):
        line(x-4,y,x,y)
        label(x-7,y,str(t),size,ha="right")
for x,y,s in [(14,25,"A"),(426,25,"B"),(14,232,"C"),(16,758,"D")]:
    label(x,y,s,15,bold=True)
for x,y,c,s in [(102,40,blue,"区域一"),(313,40,orange,"区域二"),(478,40,blue,"区域一"),(662,40,orange,"区域二"),(435,234,blue,"区域一"),(643,234,orange,"区域二")]:
    label(x,y,s,15,c,bold=True)
for x,c,s,i in [(638,gray,"基准组",0),(700,red,"对照组",1)]:
    points([(x,14)],i)
    label(x+9,14,s,11,c,"left",True)

# A. Whiskers, quartiles and individual observations, read in panel coordinates.
panels=[
(51,69,193,range(6),[(63,107,113,120,138,166,[108,116,122,110,112,92,130,148,166]),(86,94,110,114,165,175,[174,167,170,123,124,94,104,117,118,123])]),
(150,69,193,[0,100,200,300],[(163,86,103,131,147,157,[91,130,113,134,143,156,86,125,134]),(184,94,106,129,178,184,[95,148,119,134,108,174,94,115,184,180])]),
(258,70,194,["3.5","4.0","4.5","5.0"],[(270,101,111,115,149,161,[115,110,118,102,108,138,114,148,161]),(293,123,130,140,146,148,[147,133,141,128,132,124,144,136,147,134])]),
(356,69,193,[100,200,300,400],[(368,86,91,96,116,118,[91,98,92,86,90,97,115,116,113]),(390,93,103,113,125,169,[100,110,119,125,104,93,169,109,124,103])])]
for j,(x,t,b,ticks,groups) in enumerate(panels):
    axis(x,t,b,47,ticks)
    label(x-30,133,["多样性指数","丰富度指数"][j%2],10,rot=90)
    for i,(cx,hi,q3,m,q1,lo,ys) in enumerate(groups):
        c=[gray,red][i]
        line(cx,hi,cx,lo,c)
        box(cx-7.5,q3,15,q1-q3,matplotlib.colors.to_rgba(c,.32),c)
        line(cx-7.5,m,cx+7.5,m,c)
        points([(cx+dx,y) for dx,y in zip([-5,-1,4,0,5,-3,2,0,-1,6],ys)],i)
# B. Cluster boundaries and principal coordinates.
for x,rx,ry in [(517,84,84),(704,84,84)]:
    line(x-rx,120,x+rx,120)
    line(x,36,x,204)
    for k in [-1,-.5,.5,1]:
        line(x+k*rx,120,x+k*rx,123)
        label(x+k*rx,125,f"{k:.1f}",5.5)
        line(x-3,120-ry*k,x,120-ry*k)
        label(x-4,120-ry*k,f"{k:.1f}",5.5,ha="right")
for x,y,w,h,a,c in [(541.5,113.5,60,141,-16,gray),(490.5,127,88,124,-22,red),(712.5,100,99,51,37,gray),(683.5,130,122,61,45,red)]:
    ax.add_patch(Ellipse((x,y),w,h,angle=a,fc="none",ec=c,lw=1.4))
points([(452,134),(465,92),(482,75),(494,125),(499,148),(492,157),(510,177),(513,156),(525,102),(650,89),(667,134),(670,157),(678,133),(683,121),(695,157),(705,87),(706,148),(707,165),(724,142)],1)
points([(482,77),(527,61),(544,87),(560,85),(553,106),(564,125),(559,142),(540,142),(553,166),(678,97),(697,91),(709,73),(706,99),(720,112),(742,96),(743,110),(751,119),(741,126)],0)
label(767,90,"**",17,bold=True)

# C. Signed scores and quantized relative abundance estimates, row-major.
scores=[2.85,2.35,-2.16,-2.5,-2.4,-2.5,-2.6,-2.65,-3.25,-4.15,-4.94,3.85,3.67,3.44,3.32,3.22,-2.2,-2.26,-2.3,-2.35,-2.37,-2.55,-2.58,-2.61,-2.68,-2.68,-2.82,-3]
second={1:2.18,5:-4.1,7:-2.05,9:-3.9}
for i in range(2):
    label(77+i*77,248,["基准组 ＞","对照组"][i],10,[gray,red][i],bold=True)
    label(77+i*77,260,["对照组","＞ 基准组"][i],10,[red,gray][i],bold=True)
for k in range(-6,7,2):
    x=114.4+11.94*k
    line(x,272,x,708,"#c5c5c5" if k else "black")
    label(x,719,str(k),9)
box(42.7,272,143.3,436,lw=1.35)
label(114,733,"判别得分",9)
for j,val in enumerate(scores):
    y=272+(j+.5)*436/28
    label(193,y,f"指标 {j+1:04d}＿类别 {1+(j*7)%13:02d}",8.6,ha="left")
    box(114.4,y-3.4,val*11.94,6.6,blue if j<11 else orange,lw=.85)
    if j in second:
        box(114.4,y+5.3,second[j]*11.94,6.4,orange,lw=.85)
data=[
"""090580000 000000000 A098A04A0 50005B630 DC9FEDFF7 03C0A0906 5697A8709 98798B7A0 CBEAD0BC7 FFFDEADD7 DEDEDBFEF 005060650 00502C000 00970FCAB 030000000 050000400 8000A0890 00A000000 000020760 0700903A0 CEDEC0EDE 030000300 007000000 000000604 00A040000 007320000 000080500 000070400""",
"""ABB60389B 7059AF407 000500003 000000000 657E90D0E 005000000 075050700 805000005 B9AB00409 C9AE00A0D 637FE84DC 0C6600007 4C53A5000 DCDFF59FD 80000000B 835000505 000000000 053090006 300000000 000000000 003EC5009 000000000 000000000 000000000 000000003 090000000 000000000 000000000""",
"""0008CA7CA 000000300 758153686 000000000 C5ADB9DDB BCCDDCCDD CCACDDCDD 858575873 CCCBCBCBC DDECCADCC 770063A99 0BA8A8B3C CB535C85B 306009055 000030580 000000590 505695980 9ACA76767 770063A99 080865590 ABBC75B96 CB0300650 0970A0390 A700509BB A9BB967B6 CBA9A7A85 0005AA9AA 3000BACBB""",
"""EADC090DDD 409063E022 0000000005 0000000000 0000D0CD0C 00C05300BA 09CCBC0BCC 3000406042 C9ABC9A9AB A97ADC5A9C 0000040000 CCCDCDC95C CCBCCDB9D8 AA5DCC00C6 B00D2AC0CC D580084BC9 0004010000 6609248346 0000040000 0000000000 0000B70024 0000200000 0000050000 0000000000 0074656808 8958640672 0003260000 0000000000"""]
for j,(l,r) in enumerate([(336,435),(435,535),(548.5,643.5),(643.5,748.5)]):
    cmap=plt.get_cmap(cmname) if cmname else LinearSegmentedColormap.from_list("scale",["#f8f8ff" if j<2 else "#fffaf5",blue if j<2 else ("#ff7800" if orange=="#ff6500" else orange)])
    values=np.array([[int(v,16) for v in row] for row in data[j].split()])
    ax.pcolormesh(np.linspace(l,r,values.shape[1]+1),np.linspace(270,706.5,29),values,cmap=cmap,vmin=0,vmax=16.5 if j<2 else 15)
    box(l,270,r-l,436.5,lw=1.35)
    label((l+r)/2,257,["基准组","对照组"][j%2],12,[gray,red][j%2],bold=True)
    if j in (0,3):
        ax.pcolormesh(np.linspace(l,r,101),[714.5,727],np.linspace(0,1,100)[None,:],cmap=cmap)
        box(l,714.5,r-l,12.5,lw=1.3)
        for k,x in enumerate(np.linspace(l,r,6)):
            line(x,715,x,718)
            line(x,724,x,727)
            label(x,736,str(k-5),11)
label(540,728,"丰度对数（底数为10）",10)

# D. Means, standard errors and replicate measurements.
charts=[
("总量",51,60,3,881,864,874,854,797,"**",[860,861,877,884,887,893,900,907,864],[819,848,853,854,860,867,868,876,859,876]),
("组分一",145,35,7,882,858,876,853,797,"**",[859,869,879,887,892,885,902,906,873],[813,831,841,850,861,874,883,885,874,861]),
("组分二",236,15,3,893,869,888,865,797,"**",[885,877,891,894,897,885,910,911,870],[829,862,867,877,886,881,870,889,865,880]),
("组分三",327,15,3,877,878,870,873,None,"",[828,853,880,893,899,900,906,909,855],[834,865,872,881,886,893,888,901,875,891]),
("组分四",421,.6,3,890,854,884,846,798,"**",[852,872,883,893,896,898,901,916,901],[817,826,830,837,850,861,871,892,872,862]),
("组分五",516,.3,3,887,855,878,848,798,"*",[839,857,882,892,896,899,901,914,897],[817,822,835,840,852,861,866,888,897,904]),
("组分六",615,.6,3,876,850,866,836,None,"",[833,835,854,884,896,897,897,907,907],[795,804,806,824,830,860,889,894,899,901]),
("组分七",710,.4,4,891,857,885,849,798,"**",[849,879,889,895,897,901,903,912,898],[816,829,849,850,853,864,867,879,879,898])]
label(28,852,"含量（毫摩尔/克）",10,rot=90)
for title,x,m,n,y1,y2,e1,e2,bracket,stars,a,b in charts:
    label(x+33,767,title,11,bold=True)
    axis(x,786.5,918,66,[f"{k*m/n:.1f}" if m<1 else str(int(k*m/n)) for k in range(n+1)],7.5)
    for i,(cx,y,e,ys) in enumerate([(x+17,y1,e1,a),(x+48,y2,e2,b)]):
        c=[gray,red][i]
        box(cx-14,y,28,918-y,matplotlib.colors.to_rgba(c,.43) if i==0 or os.getenv("NMA_FIG_PALETTE") else "#ff9d9d","none")
        line(cx,e,cx,2*y-e,c)
        for h in [e,2*y-e]:
            line(cx-6,h,cx+6,h,c)
        points([(cx+dx,yy) for dx,yy in zip([-8,1,-3,-8,5,0,-4,6,9,8],ys)],i)
    if bracket:
        ax.plot([x+17,x+17,x+48,x+48],[min(a)-7,bracket,bracket,min(b)-7],lw=.9,color="black")
        label(x+32.5,791,stars,16,bold=True)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

