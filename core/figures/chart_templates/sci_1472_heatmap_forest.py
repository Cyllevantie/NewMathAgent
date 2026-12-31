# -*- coding: utf-8 -*-
"""分组关联森林图。各行依次为两组和调节强度的点估计、区间下端、区间上端。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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

# 原图印刷数值按千分位录入。c 最后五行强度区间按原图从大到小排列。
A = [
    [1116,1096,1135,1163,1139,1187,1042,1039,1046],
    [1129,1112,1147,1181,1162,1202,1046,1045,1048],
    [1116,1098,1134,1165,1144,1186,1044,1041,1046],
    [1150,1130,1170,1128,1105,1152,982,978,985],
    [1172,1154,1191,1138,1117,1159,970,968,973],
    [1154,1136,1173,1126,1106,1146,975,973,977],
]
B = [
    [2786,2655,2924,3293,3047,3559,1182,1118,1250],
    [1134,1015,1266,1265,1158,1382,1115,1003,1240],
    [1102,1029,1180,1236,1172,1303,1121,1050,1197],
    [405,393,417,386,372,401,953,924,983],
    [1161,1112,1213,1065,986,1150,917,870,966],
    [1222,1163,1283,1089,1005,1180,891,842,944],
    [1139,1064,1219,1053,944,1174,924,855,1000],
]
C = [
    [1130,1120,1140,1164,1144,1184,1030,1022,1039],
    [1127,1123,1130,1154,1147,1161,1024,1022,1027],
    [1120,1115,1125,1148,1138,1157,1025,1021,1029],
    [1150,1146,1153,1176,1168,1183,1022,1019,1025],
    [1133,1126,1140,1168,1154,1182,1031,1025,1037],
    [1159,1136,1183,1187,1160,1215,1024,1021,1027],
    [1135,1124,1146,1166,1149,1183,1027,1022,1033],
    [1146,1133,1159,1181,1156,1205,1030,1021,1040],
    [1157,1148,1167,1182,1163,1202,1022,1014,1030],
    [1146,1135,1157,1168,1147,1190,1019,1010,1028],
    [901,885,917,912,899,924,1012,1016,1008],
    [825,807,843,829,820,839,1006,1016,995],
    [843,833,853,852,847,858,1011,1017,1005],
    [857,845,870,873,866,879,1018,1025,1011],
    [868,858,877,880,875,885,1014,1019,1009],
]
D = [
    [1150,1128,1172,1136,1126,1146,988,978,998],
    [1151,1142,1159,1140,1137,1144,991,987,995],
    [1145,1134,1156,1130,1125,1134,986,981,992],
    [1170,1162,1178,1153,1149,1156,985,981,989],
    [1149,1134,1165,1139,1132,1146,991,984,999],
    [1182,1154,1210,1162,1139,1186,983,980,987],
    [1157,1140,1174,1139,1129,1150,985,980,990],
    [1168,1139,1196,1153,1140,1165,987,974,1000],
    [1183,1162,1204,1161,1152,1171,982,972,991],
    [1167,1143,1191,1147,1137,1158,983,972,994],
    [910,898,923,900,883,916,988,984,993],
    [830,821,839,814,795,833,980,968,993],
    [852,847,857,835,824,846,980,973,987],
    [871,865,877,852,839,866,979,971,987],
    [878,873,883,866,856,876,986,980,992],
]

def colors(hexes):
    base = ['#'+c for c in hexes.split()]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.18,.88,len(base)))
    return base

ca = colors("fee2bb e5c997 d7cfb2 a3ab84 adbcaa 678f74 96b29f 598172 829e99 41666a 738b95 2a4c65")
cb = colors("fee2bb e5c997 dbd0b0 b1b288 b8c0a8 809b7c 96b29f 678f74 8da99b 53796e 7f9998 3d626a 728a96 2a4c65")
cc = colors("""a7c4bf a1b099 d3ceb1 debd87 fed6a5 fec37d f0d2ac d0b990 cdcab9 a2afa6
               d5b2ac cfa49d e5ccc7 e6c9c3 f5e6e1 f2dbd5 e7d9d8 cab7bb ccbfc8 a392a2
               b4af77 ad9f54 d8c799 e2c285 fee2bb ffd49f ddd3af a2ac7a 9eb696 477f58""")
gray, sand, gold, green, cream, sage = colors("bfbfbf dbd0b0 e5c997 96b29f f2e4ca cbd8ce")
W,H = 2167,2068
fig = plt.figure(figsize=(W/144,H/144))
ax = fig.add_axes([0,0,1,1], xlim=(0,W), ylim=(H,0))
ax.set_axis_off()

def label(x,y,s,size=19,bold=False,align='center',angle=0):
    ax.text(x,y,s,ha=align,va="center",fontsize=size/2,rotation=angle,
            fontweight='bold' if bold else 'normal',
            fontfamily="DejaVu Sans" if s.isascii() else "sans-serif")

def rect(x,y,w,h,c,**kw):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,**kw))

def line(x,y,u,v,w=1.3,**kw):
    ax.plot([x,u],[y,v],color='black',lw=w/2,solid_capstyle='butt',**kw)

def dot(x,y,c="white",size=13.4,edge=1.4):
    ax.plot(x,y,'o',ms=size/2,mfc=c,mec="black",mew=edge/2,zorder=2.5)

def values(x,y,row,c,step=28,width=192):
    rect(x-width/2,y+2*step-11,width,22,c)
    for k,(m,a,b) in enumerate(np.array(row).reshape(3,3)/1000):
        label(x,y+k*step,f"{m:.3f} ({a:.3f}–{b:.3f})",18.6,k>0)

def ticks(y,entries):
    for x,s in entries:
        line(x,y,x,y+11)
        label(x,y+32,s,22)

def strip(x,y,h,c,s):
    rect(x-13,y,26,h,c)
    label(x,y+h/2,s,21,True,angle=-90)

for x,y,name in [(43,18,'a'),(53,886,'b'),(801,18,'c'),(1551,18,'d')]:
    label(x,y,name,37,True)
windows = ["甲$^{6}$","乙$_{1}$","乙$_{2}$","丙$^{6}$","甲$^{12}$"]
ratio = '关联比（95% 置信区间）'
signal = '信号强度（每增加 10 单位）'
label(41,356,'观测时间窗口',25,True,angle=90)
strip(646,52,299,cream,'高值日数调节（低／高）')
strip(646,377,326,sage,'500 米覆盖度调节（低／高）')
for i,row in enumerate(A):
    y = 61.3+i*112.95
    label(87,y+14,windows[(0,3,4)[i%3]],21)
    for k in range(2):
        m,a,b = 125+(np.array(row[k*3:k*3+3])-1100)*2.35
        line(a,y+28*k,b,y+28*k,1.1)
        dot(m,y+28*k,ca[2*i+k],16.5,1.35+1.7*k)
    values(501,y+3,row,gray,width=196)
line(77,739,643,739)
ticks(739,[(125,'1.1'),(595,'1.3')])
label(360,772,ratio,24)
label(224,718,signal,21)

# b 的横轴分段不等距，按各行读出点和区间在图内的横向位置。
positions = [
    (398,372,424,489,446,531),(242,182,302,301,253,349),
    (226,189,264,289,260,318),(101,86,117,75,55,96),
    (255,231,279,208,166,250),(282,255,309,220,176,263),
    (244,207,281,201,142,261)]
names = ['外部辅助处理（标准流程）','基础信号传输异常','基础循环系统异常','准备阶段资源充分','初始连接过程异常','基础循环系统异常','基础压力偏高']
for x,y,w,h,c in [(155,883,521,371,gold),(41,1260,635,488,green)]:
    rect(x,y,w,h,'none',edgecolor=c,lw=1.1,linestyle=(0,(2.7,1.2)))
strip(645,894,359,cream,'历史事件调节（无／有）')
strip(645,1274,469,sage,'辅助系统调节（无／有）')
for i,row in enumerate(B):
    y = 934.5+i*122.74
    label(180 if i==0 else 600,y-29,names[i],19,False,'left' if i==0 else 'right')
    for k,(m,a,b) in enumerate(np.array(positions[i]).reshape(2,3)):
        rect(a,y+k*31-12.4,b-a,24.8,cb[2*i+k])
        dot(m,y+k*31,size=15.8)
    values(274 if i==0 else 501,y+1,row,gray,30.6,196)
line(173.5,904,173.5,1794,2.2,ls=(0,(3.8,3.7)))
line(49,1794,697,1794)
ticks(1794,[(49,'-1.0'),(174,'0'),(656,'1.5')])
label(253,1826,'关联比对数',20)
label(502,1767,ratio,20,True)

for x,table in [(856,C),(1604,D)]:
    for j,(base,lo,hi,caption) in enumerate([(620,1100,1250,signal),(1275,1100,1300,'高值日数（每增加 10 天）'),(1928,800,1000,'500 米覆盖度（每增加 0.1 单位）')]):
        line(x,base-592,x,base)
        line(x,base,x+544,base)
        ticks(base,[(x,str(lo/1000)),(x+544,str(hi/1000))])
        label(x+16,base-30,caption,20,False,'left')
        for r in range(5):
            i = 5*j+r
            y = base-563.5+112.7*r
            line(x-11,y+14,x,y+14)
            label(x-37,y+14,windows[r],21)
            for k in range(2):
                m,a,b = x+(np.array(table[i][3*k:3*k+3])-lo)*544/(hi-lo)
                # 原图 d 下部第二行下限标注为 0.795，横条实际起点在坐标轴右侧。
                if table is D and i==11 and k==1:
                    m,a,b = x+56.5,x+7,x+107
                rect(a,y+28*k-11.4,b-a,22.8,cc[2*i+k])
                dot(m,y+28*k,edge=1.35+1.1*k)
            values(x+446,y+3,table[i],(sand,gold,green)[j],width=194)
    label(x+272,1962,ratio,24)
    for k in range(2):
        label(x+167,1999+28*k,f'子组 {k}',18.5,True,'right')
        detail = ('历史事件记录' if x==856 else '辅助系统支持')
        label(x+178,1999+28*k,('有' if k else '无')+detail,18.5,False,'left')
label(1016,59,'子组 0',19,False,'left')
label(999,87,'子组 1',19,False,'right')
label(1,1914,'关联程度以关联比及其 95% 置信区间表示',21,False,'left')
for i,s in enumerate(['无调节作用时的关联程度','有调节作用时的关联程度']):
    dot(14,1942+29*i,[sand,green][i],21.7,1.4+i*2)
    label(37,1942+29*i,s,18.5,False,'left')
for i,(prefix,desc) in enumerate([('常规数字','调节因素不存在或水平较低'),('粗体数字','调节因素存在或水平较高'),('加底色的粗体数字','调节强度')]):
    label(1,2000+27*i,prefix,18,i>0,'left')
    label(9+18*len(prefix),2000+27*i,'表示'+desc,18,False,'left')

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

