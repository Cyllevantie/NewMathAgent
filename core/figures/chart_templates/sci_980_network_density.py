# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Ellipse, FancyBboxPatch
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

def colors():
    c = ["#252325","#40a2c6","#a9d6b5","#28778e","#799985","#128181","#83cfd9","#b872a0","#a43e91","#167546"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        c = [p[i % len(p)] for i in range(len(c))]
    elif os.getenv("NMA_FIG_CMAP"):
        c = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.08,.93,len(c)))
    return c

k,b,g,blue,green,teal,cyan,pink,purple,forest = colors()
fig = plt.figure(figsize=(12.3,4.0125))
ax = fig.add_axes([0,0,1,1], xlim=(0,984), ylim=(321,0))
ax.axis("off")
rng = np.random.default_rng(8504)

def txt(x,y,s,size=11,c=k,r=0,align="center"):
    ax.text(x,y,s,ha=align,va="center",fontsize=size*.9,color=c,rotation=r,linespacing=1.0,zorder=8)
def line(xs,ys,c=k,w=.65,ls="-"):
    ax.plot(xs,ys,color=c,lw=w*.9,ls=ls,zorder=5)
def box(x,y,w,h,c,alpha=1,edge="none",lw=.5):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw,alpha=alpha))
def oval(x,y,w,h,c,a=0,alpha=1):
    ax.add_patch(Ellipse((x,y),w,h,angle=a,fc=c,alpha=alpha))
def poly(points,c,edge="none"):
    ax.add_patch(Polygon(points,fc=c,ec=edge,lw=.34))
def arrow(x,y,u,v,c=k,rad=0,scale=8,w=1):
    ax.annotate("",(u,v),(x,y),arrowprops=dict(arrowstyle="->" if scale<6 else "fancy",color=c,
        shrinkA=0,shrinkB=0,lw=w*.8,mutation_scale=scale,connectionstyle=f"arc3,rad={rad}"),zorder=6)
def hist(x,y,width,height,data,c,alpha=1):
    data=np.array(data,float)
    h=height*data/data.max()
    ax.bar(x+np.arange(len(h))*width/len(h),h,width=width/len(h)+.04,bottom=y-h,
           align="edge",color=c,alpha=alpha,linewidth=0)
def layer(x,y,n=6,step=12):
    for i in range(n):
        t=x+i*step
        poly([(t,y),(t+7,y+2),(t+19,y-16),(t+12,y-18)],"#7bbdd6","white")
        poly([(t,y),(t+7,y+2),(t+7,y+29),(t,y+27)],b,"white")
        poly([(t+7,y+2),(t+19,y-16),(t+19,y+11),(t+7,y+29)],"#67b2ce","white")
def scene(x,y):
    box(x,y,26,26,"#728793")
    for _ in range(58):
        oval(x+rng.uniform(2,24),y+rng.uniform(2,24),4,4,rng.choice(["#222826","#454935","#8c9ca0","#485453","#c4c6b5"]))
    poly([(x+4,y+23),(x+4,y+9),(x+16,y+7),(x+21,y+12),(x+21,y+23)],"#424347")
    box(x+8,y+12,7,11,"#babdb5")
    box(x+10,y+14,5,9,"#171e1f")
def profile(x,y,s):
    def pts(coords):
        return [(x+u*s,y+v*s) for u,v in coords]
    poly(pts([(14,26),(12,19),(18,11),(29,10),(44,2),(68,0),(85,6),(100,20),(107,42),(102,69),(87,91),(65,107),(49,112),(44,101),(29,88),(14,83),(10,71),(1,64),(0,53),(6,43),(14,36)]),"#e7e7e7","#cccccc")
    for i in range(12):
        u,v=rng.uniform(25,83),rng.uniform(25,70)
        oval(x+u*s,y+v*s,21*s,13*s,"#dedede",i*19,.76)
    oval(x+55*s,y+19*s,57*s,31*s,"#d1a1a4",1,.78)
    for i in range(5):
        line([x+s*j for j in [31+i*9,39+i*9,44+i*9]],[y+24*s,y+14*s,y+12*s],"#c09798",.35)
    oval(x+29*s,y+34*s,13*s,7*s,"#bda7a4",22)
    oval(x+33*s,y+35*s,4*s,4*s,"#715b59")
    oval(x+26*s,y+60*s,40*s,45*s,"#efefef")
    line([x+3*s,x+14*s,x+15*s],[y+65*s,y+67*s,y+72*s],"#bbbbbb",.55)

for x,y,label in [(14,20,"a"),(307,19,"b"),(306,131,"c"),(624,19,"d")]:
    txt(x,y,label,25)
# a 三种处理方式与响应直方图
for y in [46,152,252]:
    scene(10,y)
    arrow(37,y+13,49,y+13,"#424242")
txt(23,84,"输入图像",8)
txt(104,22,"线性与非线性\n组合模型",12)
box(52,40,42,40,"#bdbdbf")
for j,c in enumerate([k,"white",k]):
    oval(67+j*5,55+j*6,8,25,c,45)
arrow(98,59,111,59)
ax.add_patch(FancyBboxPatch((114,47),28,25,boxstyle="round,pad=0,rounding_size=11",fc="white",ec=k,lw=1))
line([118,129,136],[63,63,53],k,1.7)
arrow(145,59,159,59)
txt(100,126,"任务驱动网络\n（深层模型）",13,blue)
layer(53,162)
arrow(141,165,157,165)
txt(94,230,"实际信号记录\n（区域甲）",13,green)
profile(53,246,.49)
line([82,112],[261,261])
for i in range(6):
    line([115+4.7*i]*2,[248,293],"#787878",.5,"--")
    for yy in rng.uniform(251,287,3):
        line([115+4.7*i]*2,[yy,yy+4],g,1.5)
for yy in [248,293]: line([115,139],[yy,yy],"#666666",.6,"--")
txt(134,305,"脉冲\n计数",9)
arrow(144,271,160,271)
for y,c in [(56,k),(162,b),(267,g)]: box(164,y,8,8,c)
for x,y,right,vals,title,c in [(200,73,271,[0,20,40,60],"组合单元",k),(201,178,277,[0,2,4,6],"网络单元",b),(199,286,293,[40,80,120,160],"区域甲单元",g)]:
    line([x,right],[y,y],k,.7)
    line([x-4,x-4],[y-46,y-8],k,1.7)
    txt(x-12,y-21,"图像数",10,k,90)
    txt((x+right)/2,y+17,"响应（相对单位）",9)
    txt(241,y-60 if y!=286 else 212,title,10,green if y==286 else blue if y==178 else k)
    for u,val in zip(np.linspace(x,right-5 if y==73 else right,4),vals):
        line([u,u],[y,y+2])
        txt(u,y+7,str(val),8)
hist(200,73,66,58,[95,83,75,55,36,24,14,9,5,3,2,1,1,1,.6],k)
hist(201,178,30,62,[100,25,15,6,5,4,4,3,1,1,1,1],b)
hist(200,286,101,78,[8,12,20,22,37,45,58,65,60,82,85,68,85,60,100,59,84,49,45,30,21,22,10,7,4,1],g)
for x,y,u,v in [(265,39,237,65),(245,147,217,171)]:
    txt(x,y,"单侧长尾",13)
    arrow(x-18,y+8,u,v,k,-.25,5)
txt(262,255,"双侧长尾",13)
for u in [205,293]: arrow(251,263,u,278,k,.32 if u==205 else -.32,5)
# b 两端样本用原创几何纹理示意
for i in range(12):
    x=(324 if i<6 else 510)+(i%3)*32
    y=15+(i%6//3)*32
    c=forest if i<6 else purple
    box(x,y,29,29,["#554734","#4d593b","#48414f","#5a8591","#537a3d","#3c3f4d","#486b94","#20b8cc","#b3b3d7","#486a94","#acc932","#483435"][i],edge=c,lw=1.2)
    if i in [1,2,3,4,5]:
        for j in range(7):
            line([x+1+j*4,x+11+j],[y+28,y+1],"#b6ba8b" if i in [1,4] else "#7e8fa0",.5)
            line([x+1,x+28],[y+2+4*j]*2,"#80837d",.35)
    elif i in [6,7,8,9]:
        for j in range(1+(i%3)):
            oval(x+9+j*5,y+15-j*2,8,2,k,-32 if i==8 else 18)
        if i==9: line([x+1,x+12,x+26],[y+21,y+10,y+12],"#c7ebe4",1)
    else:
        for j in range(44):
            oval(x+rng.uniform(3,26),y+rng.uniform(3,26),3,3,rng.choice(["#f6f5e9","#c4bec1","#807474"] if i==11 else ["#aaae43","#927b36","#2a281a"]),alpha=.8)
hist(429,93,78,69,[1,5,11,18,25,27,28,26,24,22,18,13,13,12,10,7,6,5,5,2,2,1,2,1,1,1,.5],g)
line([429,505],[93,93])
for i in range(4): txt(429+i*24,99,str(i*20),7)
txt(467,109,"响应（相对单位）",10)
txt(481,44,"实测\n单元",8,green)
for x,u,c,s in [(369,430,forest,"低偏好"),(552,509,purple,"高偏好")]:
    txt(x,90,s+"图像",12,c)
    arrow(x+44 if x<400 else x-40,82,u,89,c,.42 if x<400 else -.42,5)
# c 偏度示例与总体分布
txt(373,136,"偏度",14)
for x,w,d,c,t in [(350,58,[2,3,5,8,9,13,17,27,30,27,31,20,17,10,9,5,4,2,1],g,0),(444,58,[14,26,33,29,25,21,16,12,8,7,4,3,2,1,1,1,.5,.3],b,1),(538,57,[35,17,8,5,4,3,2,1,1,.5,.5,.4,.4,.3,.3,.3,.2,.2,.2,.1],b,2)]:
    hist(x,193,w,46,d,c)
    txt(x+48 if not t else x+27,151,rf"$\mathcal{{K}}\approx {t}$",11)
    txt(x-7 if not t else x+34,172,["区域甲\n单元","网络\n单元一","网络\n单元二"][t],7.5,green if not t else blue)
for x,u in [(383,396),(457,431),(545,471)]:
    line([x,x,u],[194,196,196])
    arrow(u,196,u,203,k,0,4)
line([344,344,614],[209,284,284])
txt(330,250,"密度",11,k,90)
txt(336,216,"0.7",9)
hist(370,283,202,71,[0,8,22,40,71,54,50,48,34,22,15,11,8,6,3,2,1,1,1],g,.65)
hist(413,283,178,50,[1,12,29,50,49,46,30,24,16,12,4,5,6,3,1,3,1],b,.5)
for x,c in [(421,green),(467,blue)]: line([x,x],[204,284],c,1.35,"--")
txt(379,223,"区域甲\n单元",14,green)
txt(516,233,"网络单元",14,blue)
line([425,440],[207,207]);line([450,464],[207,207]);txt(445,209,"*",12)
# d 区域及层级间比较
for y in [142,285]:
    line([651,651,933],[y-93,y,y])
    txt(635,y-43,"图像数\n（归一化）",9,k,90)
    txt(646,y,"0",10)
    txt(641,y-83,"1" if y==142 else "0.8",10)
for x,y,step in [(396,292,34.2),(688,149,34.8),(688,293,34.8)]:
    for i in range(7): txt(x+i*step,y,str(i),10)
    txt(x+77 if x==396 else x+105,y+14,r"偏度，$\mathcal{K}$",14)
hist(677,142,83,91,[31,42,73,92,65,42,54,42,36,17,9,5,2,1],teal,.5)
hist(677,142,98,86,[2,17,27,49,75,88,67,51,45,28,15,13,11,10,7,4,1],cyan,.63)
hist(677,142,198,52,[1,4,13,21,36,46,51,40,54,34,46,17,11,23,9,6,6,12,7,5,14,17,9,8,4,6,2,5,2,2,1,4,1],pink,.49)
for x,c in [(701,teal),(712,cyan),(728,pink)]: line([x,x],[49,142],c,1,"--")
txt(670,32,"区域甲\n单元",13,teal)
txt(735,32,"区域乙\n单元",13,cyan)
txt(785,110,"区域丙单元",13,pink)
profile(810,11,1)
txt(934,18,"参考系统",14,green)
for x,y,u,v,c,s in [(798,74,864,46,cyan,"乙\n（后段）"),(918,74,874,40,teal,"甲（中段）"),(949,51,890,35,pink,"丙（前段）")]:
    txt(x,y,s,11,c)
    arrow(x+12 if x<810 else x-29,y-5 if x<810 else y-2,u,v,c,0,7)
hist(651,285,185,89,[1,0,0,2,0,13,10,24,56,40,47,90,48,64,48,62,41,26,32,20,10,8,4,8,3,2,6,2,1,1,1,1,1],pink,.5)
hist(695,285,184,62,[1,2,4,16,18,26,43,57,41,19,34,62,49,55,33,32,35,24,20,19,12,14,7,6,6,7,4,2,2,7,3,2,1],teal,.5)
hist(751,285,182,47,[1,0,1,2,4,4,7,6,14,19,26,22,33,31,36,37,47,45,38,33,32,24,28,19,18,18,12,10,11,7,5,4,3],cyan,.55)
for x,c in [(721,pink),(759,teal),(842,cyan)]: line([x,x],[192,285],c,1,"--")
txt(686,208,"前层\n单元",13,pink)
txt(788,206,"中层\n单元",13,teal)
txt(905,249,"后层\n单元",13,cyan)
layer(876,173,7,12)
arrow(860,176,872,176)
line([977,983],[176,176])
txt(965,147,"网络",14,blue)
for x,c,s in [(870,pink,"前层"),(917,teal,"中层"),(963,cyan,"后层")]:
    txt(x,211,s,13,c)
    arrow(x,204,895 if x<900 else 922 if x<940 else 949,192,c,0,7)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
