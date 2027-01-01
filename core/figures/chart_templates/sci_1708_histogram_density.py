# -*- coding: utf-8 -*-
"""配对命中分布。分箱频次和分位数从图中估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
from matplotlib.path import Path as Curve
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
    base = ["#efa440","#f7f7f7","#9b8fc4","#31a255","#fbb44e","#d35c46","#505050","#ededed","#656565"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(base)))
    return base

# 从左到右为 40 个宽度 0.025 的区间
frequencies = [
    [90,1700,1020,1770,2150,2950,4090,4980,5650,7730,8080,7840,8150,7270,7480,8110,7790,7650,7110,7380,
     5610,5190,4200,4220,3250,2960,3160,3290,2670,2720,1470,1160,510,410,250,240,320,130,70,160],
    [15,80,125,405,875,1420,2270,2120,2140,2720,2580,2550,2840,2670,2520,2340,2190,1810,1510,1600,
     1250,1060,1060,1010,890,610,820,540,425,425,285,240,180,175,140,50,85,20,10,12],
    [3,11,22,73,69,121,148,216,267,316,302,327,405,382,515,398,367,421,453,593,
     465,574,519,585,611,625,602,732,750,795,593,614,465,529,354,213,420,140,30,262],
]

def draw():
    orange, gray, purple, green, gold, red, charcoal, light, dark = _resolve_colors()
    fig = plt.figure(figsize=(2164/144,874/144),dpi=144)
    ax = fig.add_axes([0,0,1,1],xlim=(0,2164),ylim=(874,0))
    ax.axis("off")
    def txt(x,y,s,size=26,ha="center",**kwargs):
        ax.text(x,y,s,fontsize=size/2,ha=ha,va="center",linespacing=1.23,**kwargs)
    def rect(x,y,w,h,fc="none",ec="black",lw=.67):
        ax.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,linewidth=lw))
    def line(x,y,u,v,lw=.65,c="black"):
        ax.plot([x,u],[y,v],lw=lw,color=c,solid_capstyle="butt")
    def stack(x,y,w,h,shares,colors,labels=True):
        edges=x+w*np.cumsum([0]+shares)
        for a,b,color in zip(edges,edges[1:],colors):
            rect(a,y,b-a,h,color)
        if labels:
            for i in range(5):
                u=x+w*i/4
                line(u,y+h,u,y+h+8)
                txt(u,y+h+26,f"{i*25}%",22)
    def key(x,y,c,s):
        rect(x,y-11.75,23.5,23.5,c)
        txt(x+35,y,s,26,"left")
    for x,y,s in [(16,20,"甲"),(16,470,"乙"),(16,754,"丙"),(977,20,"丁"),(977,612,"戊")]:
        txt(x,y,s,32,weight="bold")

    # 甲：分组配对频次（百万）
    counts=[6.5,1.945,1.10,.756,.540,.428,.345,.292,.25,1.35,.617,.39,.282,.20,.17,.14,.104,.09,1.04]
    txt(507,32,"每对系统与模式之间的关联信号数量",27)
    txt(32,180,"观测次数（百万次）",rotation=90)
    rect(111.5,60,790,265.5)
    for i in range(0,7,2):
        y=323-40*i
        line(102,y,111.5,y)
        txt(91,y,str(i),22,"right")
    for i,n in enumerate(counts):
        x=136.4+i*41.15
        rect(x-18.5,323-n*40,37,n*40,light if i<9 else dark)
        line(x,325.5,x,335)
        if i<9:
            txt(x,354,str(i+1),22)
        else:
            label=f"{10*(i-8)}–{10*(i-8)+9}" if i<18 else "≥100"
            txt(x-4,372,label,14,rotation=55,fontfamily="DejaVu Sans",fontstretch="condensed",weight="bold" if i==9 else "normal")
    line(124,372,462,372,1.3)
    line(468,411,854,411,1.2)
    for points in [[(119,382),(83,405),(77,463),(97,491)],
                   [(862,416),(891,444),(895,478),(868,501)],
                   [(819,603),(876,681),(863,732),(806,759)]]:
        ax.add_patch(FancyArrowPatch(path=Curve(points,[1,4,4,4]),arrowstyle="-|>,head_width=2.1,head_length=4.5",
                                    mutation_scale=1,color="#404040",lw=1.1,linestyle=(0,(4,4))))
    # 乙、丙：分类和特征占比
    for x,p,title in [(107.6,.459,"命中 1 至 9 个信号"),(510,.768,"命中 10 个及以上信号")]:
        txt(x+173.6,472,title,27)
        stack(x,496.4,347.3,49.4,[p,1-p],[green,gold])
    line(777,594,858,594,1.1)
    txt(215,645,"模式所属类别\n与系统已知归属\n的一致性")
    key(427,612,green,"同一类别")
    key(427,673,gold,"分类不一致\n（本级或更高层级）")
    txt(179,770,"系统是否包含\n指定特征单元")
    key(309,752,red,"是")
    key(309,801,charcoal,"否")
    stack(417,733.6,375.7,49.2,[.576,.424],[red,charcoal])
    txt(598,853,"系统与模式的配对占比",27)

    # 丁：三组相同比例区间，独立的纵轴刻度
    txt(1516,16,"不同系统与模式配对中观测到的信号命中类型",26)
    for x,a,b,s in [(1323,1398,1235,"低相似度命中较多"),(1635,1535,1732,"近乎完全匹配较多")]:
        txt(x,50,s,22)
        ax.add_patch(FancyArrowPatch((a,71),(b,71),arrowstyle="Simple,tail_width=1,head_width=5.5,head_length=6.5",
                                     mutation_scale=1,shrinkA=0,shrinkB=0,color="black",lw=0))
    txt(975,236,"观测次数",26,rotation=90)
    categories=[orange,gray,purple]
    groups=["全部优质系统的\n最佳匹配模式","与已知归属一致的\n系统与模式\n配对","与已知归属不一致的\n系统与模式\n配对"]
    for row,(y,step,dy,caption) in enumerate(zip([177.2,274.0,394.0],[4000,1000,400],[42,30.2,41.5],groups)):
        line(1092.7,y-90,1092.7,y+4)
        for k in range(3):
            v=y-k*dy
            line(1085,v,1093,v)
            txt(1073,v,f"{k*step:,}",22,"right")
        for i,n in enumerate(frequencies[row]):
            h=n*dy/step
            rect(1098+i*19.74,y-h,19.74,h,categories[int(i>=20)+int(i>=32)])
        txt(2048,y-43,caption,22)
    txt(2049,82,"系统与模式配对",26)
    line(1098,396,1887.6,396)
    for i in range(5):
        x=1098+197.4*i
        line(x,396,x,404)
        txt(x,424,f"{i/4:.2f}" if i else "0",22)
    txt(1531,477,"每对系统与模式中，近乎完全匹配的信号命中数（差异 0 或 1 处）\n占全部信号命中数（差异 0 至 3 处）的比例",26)
    txt(1183,546,"命中类别")
    key(1256,548,orange,"以低相似度为主")
    key(1510,548,gray,"混合型")
    key(1664,548,purple,"以近乎完全匹配为主")

    # 戊：分位数及分类占比
    txt(1103,693,"系统是否\n包含指定\n特征单元")
    rect(1236.5,617,292,148.7)
    rect(1572,617,420.4,148.7)
    for i,(low,q1,med,q3,high,c,shares,n) in enumerate([
            (1,15,41,82,182,red,[.228,.607,.165],2462824),
            (1,2,6,15,34,charcoal,[.706,.262,.032],1582148)]):
        y=657.5+67.5*i
        txt(1219,y,["是","否"][i],22,"right")
        for x in [1236.5,1572]:
            line(x-7,y,x,y)
        a,b,m,d,e=1248.5+np.array([low,q1,med,q3,high])*1.468
        line(a,y,b,y,.6,"#333333")
        line(d,y,e,y,.6,"#333333")
        rect(b,y-25.5,d-b,51,c,"#333333")
        line(m,y-25.5,m,y+25.5,1.25,"#333333")
        stack(1591.2,y-23.7,382.2,47.4,shares,categories,False)
        txt(2020,y,f"$n$ = {n:,}",21,"left")
    for i in range(5):
        x=1591.2+95.55*i
        line(x,766,x,773)
        txt(x,793,f"{25*i}%",22)
        if i<4:
            x=1248.5+73.4*i
            line(x,766,x,773)
            txt(x,793,str(50*i),22)
    txt(1382,844,"不同模式的\n配对数量",24)
    txt(1783,836,"系统与模式的配对占比",26)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__=="__main__":
    draw()


