# -*- coding: utf-8 -*-
"""各面板均由估读的分布宽度、五数概括及曲线控制点绘制。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator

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
base = ["#dc5528","#107a9e","#43b18a","#3e7caa","#74a9c8","#a4c9da","#ca5b22","#e78f4d","#f0b17c","#3b9156","#7cb980","#a6d4a3","#606060","#939393","#d14870","#f7a17f","#ff0000"]
bands = ["#cee8fa","#f7d5b4","#e0ffdf","#faedff","#dddcdc","#ffffc3"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    base = [pal[i % len(pal)] for i in range(len(base))]
    bands = [0.72+0.28*np.array(matplotlib.colors.to_rgb(c)) for c in base[:6]]
if os.getenv("NMA_FIG_CMAP"):
    cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    base[3:12] = [cmap(i) for i in np.linspace(.12,.9,9)]
    if not os.getenv("NMA_FIG_PALETTE"):
        base[:3] = [cmap(v) for v in (.17,.52,.85)]
        base[-3:] = [cmap(v) for v in (.32,.78,.6)]
W,H = 2168,2630
unit = .36
fig = plt.figure(figsize=(W*unit/72,H*unit/72))
ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()

def label(x,y,s,size=25,ha="center",rot=0,**kw):
    ax.text(x,y,s,fontsize=size*unit,ha=ha,va="center",rotation=rot,linespacing=1.16,**kw)

def line(x,y,color="black",w=1.25,**kw):
    ax.plot(x,y,color=color,lw=w*unit,solid_capstyle="butt",**kw)

def rect(x,y,w,h,c="none",edge="black",lw=1.25):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=lw*unit))

def ticks(x,values,positions,offset=17):
    for v,y in zip(values,positions):
        line([x-10,x],[y,y])
        label(x-offset,y,str(v),23,"right")

for x,y,t in [(1,15,"a"),(1,518,"b"),(1,2034,"c"),(716,2035,"d"),(1176,2035,"e")]:
    label(x,y,t,38,"left",weight="black",fontname="Arial")

# 每条分布沿纵轴的半宽，以及叠加箱线的上须、上四分位、中位、下四分位、下须。
def violin(x,points,summary,c):
    pos,width=np.array(points).reshape(-1,2).T
    yy=np.linspace(pos[0],pos[-1],220)
    ww=PchipInterpolator(pos,width)(yy)
    ax.fill_betweenx(yy,x-ww,x+ww,facecolor=c,edgecolor="#333333",lw=4*unit,joinstyle="round")
    a,b,m,d,e=summary
    line([x,x],[a,e],w=1.7)
    rect(x-1.6,b,3.2,d-b,edge="black",lw=1.4)
    line([x-1.6,x+1.6],[m,m],w=1.6)

titles=["参考基准设定","方案二与方案三","方案二、三与方案七","样本保存方式","数据采集平台"]
for i,left in enumerate([107,530,950,1376,1800]):
    rect(left,46,334,279)
    label(left+167,23,titles[i],25)
    ticks(left,[0,.4,.8],[262,180,99],23)
    x=left+60
    if i==3:
        p=[57,6,99,.2,173,12,200,12,214,16,251,48,284,8,290,4]
        summary=[57,121,193,255,288]
    elif i==4:
        p=[57,2,104,.1,185,2,215,11,243,39,252,48,269,23,286,3,295,.2]
        summary=[204,235,249,259,285]
    else:
        p=[[167,57,57][i],.1,205,2,224,7,234,20,249,47,254,46,260,48,272,14,280,2,292,.1]
        summary=[214,242,254,262,284]
    violin(x,p,summary,base[0])
    for j in range(2):
        if i==3:
            p=[57,30,68,48,91,15,117,10,144,13,179,6,194-5*j,2]
            summary=[57,67-j*2,99,132-j*9,191-4*j]
        elif i==4:
            p=[60,12,74,48,95,19,132,4,170,1,241,.1]
            summary=[60,73-2*j,80,101-8*j,128-7*j]
        else:
            p=[57,3,62,32,66+i,48,76,21,87,8,107,2,154,.5,[[231,246],[227,242],[238,240]][i][j],.1]
            summary=[58,65,69,79,98]
        violin(x+106.2*(j+1),p,summary,base[j+1])
label(17,185,"余弦相似度",25,rot=90)
for k,(x,t) in enumerate([(789,"不同指标\n相同样本"),(1022,"相同指标\n相同样本类型\n相同批次"),(1257,"相同指标\n相同样本类型\n不同批次")]):
    rect(x,393,24,24,base[k],lw=2)
    label(x+36,404,t,22,"left")
line([1120,1120,1357,1357],[451,461,461,451])
label(1238,481,"批次效应",22)

# 五数概括按参考图各坐标轴的标尺位置记录，单值表示退化箱。
stats=[
[(589,592,595,603,611),(603,604,606,607,607),(589,602,614,615,615),(594,599,603,610,617),(583,588,591,597,603),(649,674,698,735,773),(639,656,672,674,676),(664,669,673,684,694),(878,898,918,950,983),879,1014,None,(785,785,786,793,802),(820,822,823,827,832),None,816,875],
[(584,599,614,646,678),(620,624,627,634,643),(600,615,630,631,632),(581,585,587,606,625),(622,639,655,670,686),(760,786,812,832,852),(635,640,645,657,668),(630,677,724,739,757),(809,860,910,920,931),1011,1001,None,(923,930,936,951,966),(963,963,965,966,969),None,799,880],
[(1332,1341,1350,1358,1365),(1341,1384,1427,1441,1456),(1350,1369,1387,1402,1419),(1332,1345,1357,1394,1430),(1368,1371,1373,1377,1381),(1463,1473,1483,1603,1724),(1358,1360,1361,1368,1375),(1582,1673,1763,1763,1763),(1596,1677,1758,1758,1758),1553,1636,None,(1528,1541,1553,1566,1579),(1528,1549,1568,1574,1579),None,1545,1607],
[(1365,1380,1396,1407,1420),(1381,1405,1428,1476,1523),(1375,1380,1385,1386,1387),(1349,1355,1361,1362,1363),(1330,1345,1359,1365,1371),(1478,1484,1489,1509,1529),(1521,1528,1533,1540,1547),(1575,1649,1724,1740,1756),(1554,1636,1719,1736,1754),1700,1646,None,(1679,1680,1681,1697,1715),(1554,1575,1598,1658,1718),None,1761,1700]]
headings=["异常指标判别：响应敏感型与非敏感型调节因子","网络动态分析：节点一的目标与非目标对象","结构动态分析：双标记状态与仅含第四类标记的状态","调节作用范围：长程与短程调节因子"]
scales=[([.4,.6,.8],[969,833,697]),([.4,.5,.6,.7,.8],[997,910,822,734,646]),([.2,.4,.6,.8,1.0],[1771,1662,1552,1443,1334]),([.4,.6,.8],[1657,1528,1400])]
stars=[[581,594,580,586,575,640,630,652],[577,611,591,572,611,None,624,620],[1324,1331,1340,1324,1358,None,1348],[1357,1371,1365,1340,1321,1468,1512]]
def star(x,y):
    label(x,y+6,"*",34,fontname="Arial")
def conditions(left,y):
    dx=896/18
    for j,t in enumerate(["零样本","少样本","量化","微调"]):
        label(left-14,y+(j+.5)*36.4,t,24,"right")
        if j:
            line([left,left+896],[y+j*36.4]*2,w=1.9)
    for k in range(1,18):
        line([left+k*dx]*2,[y,y+145.6],w=1.9)
    for j,cols in enumerate([[2,5,8,11,14,17],[0,1,3,4,7,10,13,16],[1,4],[6,9,12,15]]):
        for k in cols:
            label(left+(k+.5)*dx,y+(j+.5)*36.4,"无" if j==0 and k>8 else "+",21)
    for k,t in enumerate(["模型3.16亿","模型1.04亿","模型千万级","支持向量机","随机森林","逻辑回归"]):
        rect(left+3*k*dx,y+145.6,3*dx,36.5,bands[k],lw=1.9)
        label(left+(3*k+1.5)*dx,y+164,t,21)

for i,(left,top) in enumerate([(149,561),(1271,560),(150,1311),(1271,1309)]):
    label(left+446,top-27,headings[i],25)
    rect(left,top,893,474)
    ticks(left,*scales[i])
    label(left-84,top+237,"测试集宏平均 F1",25,rot=90)
    for k,s in enumerate(stats[i]):
        x=left+(k+.5)*893/18
        if s is None:
            continue
        if isinstance(s,int):
            line([x-20,x+20],[s,s],"#555555",.58)
            continue
        a,b,m,d,e=s
        line([x,x],[a,b],"#444444",.58)
        line([x,x],[d,e],"#444444",.58)
        for v in (a,e):
            line([x-10,x+10],[v,v],"#444444",.52)
        rect(x-19.8,b,39.6,d-b,base[3+k] if k<9 else base[k],"#424242",.45)
        line([x-19.8,x+19.8],[m,m],"#333333",.58)
        if k<len(stars[i]) and stars[i][k]:
            star(x,stars[i][k])
    for k,yy in enumerate([(636,640),(700,709),(1473,1451),(1540,1391)][i]):
        x=left+51+149*k
        line([x-29,x-29,x+29,x+29],[yy-8,yy,yy,yy-8])
        label(x,yy+19,"不显著",20)
    conditions(left-2,top+474)

label(350,2101,"全系统零样本状态预测\n双标记状态与单标记状态对比",25)
rect(94,2141,512,408)
vals=[0,.2,.4,.6,.8,1.0]
ticks(94,vals,2540-390*np.array(vals))
for v in vals:
    label(94+512*v,2571,str(v),23)
label(350,2612,"假阳性率",25)
label(15,2345,"真阳性率",25,rot=90)
line([96,605],[2548,2163],w=2.6,ls=(0,(4,2)))
fpr=np.array([0,.04,.12,.21,.26,.33,.37,.5,.67,.8,1])
tpr=np.array([0,.098,.32,.605,.708,.833,.87,.922,.97,.985,1])
u=np.linspace(0,1,450)
line(96+509*u,2547-385*PchipInterpolator(fpr,tpr)(u),base[-1],2.5)
line([324,378],[2520,2520],base[-1],5.6)
label(391,2520,"3.16亿  曲线下面积 0.79",19,"left")
for j,(left,top,baseline,height,rate) in enumerate([(835,2159,2594,405,.15),(1304,2157,2592,414,.34)]):
    label(left+96,2084,["指标级微调的\n相对训练时间\n（相同批量大小）","指标级微调的\n相对显存占用\n（相同批量大小）"][j],25)
    label(left-94,2371,["相对全量微调的训练时间","峰值显存占用\n（以全量微调为基准）"][j],25,rot=90)
    ticks(left,vals,baseline-height*np.array(vals),21)
    for v in vals:
        line([left,left+192],[baseline-height*v]*2,"#f5f5f5",.7,zorder=.5)
    for k,r in enumerate([1,rate]):
        mid=left+48+96*k
        rect(mid-38.5,baseline-height*r,77,height*r,base[14+k],"none")
        label(mid,2614,["全量","量化微调"][k],21)
    rect(left,top,192,baseline-top)
    if not j:
        line([left+48]*2,[2180,2198],w=.8)
    label(left+144,baseline-height*rate-17,str(rate),23)
    star(left+144,baseline-height*rate-60)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

