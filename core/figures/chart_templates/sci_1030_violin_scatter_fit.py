# -*- coding: utf-8 -*-
"""分布及空间相关性。轮廓、分位数和散点均按参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Rectangle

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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i % len(p)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.24,.8,.45])
    return ["#20AFDD", "#E09D23", "black"]

W,H = 1285,1482
pt = 72/135
blue,gold,ink = colors()
fig = plt.figure(figsize=(W/135,H/135))
fig.add_artist(Rectangle((0,0),1,1,transform=fig.transFigure,fc="none",ec="none"))

def label(x,y,t,size=27,angle=0,bold=False,**kw):
    fig.text(x/W,1-y/H,t,ha="center",va="center",fontsize=size*pt,
             rotation=angle,weight="bold" if bold else "normal",**kw)

def panel(l,t,r,b,xlim,ylim,xt,yt,size=26):
    a = fig.add_axes([l/W,1-b/H,(r-l)/W,(b-t)/H])
    a.set(xlim=xlim,ylim=ylim,xticks=xt,yticks=yt)
    a.tick_params(length=9*pt,width=4.8*pt,pad=9*pt,labelsize=size*pt)
    for s in a.spines.values():
        s.set_linewidth(3*pt)
    for tick in a.get_xticklabels()+a.get_yticklabels():
        tick.set_fontfamily("Arial")
    return a

for x,y,c in [(70,88,"I"),(427,88,"J"),(91,868,"M")]:
    label(x,y,c,63,bold=True,fontfamily="Arial")
a = panel(132,119,358,765,(-.5,1.5),(.25,9),[0,1],range(1,10),20)
a.tick_params(length=7*pt,pad=7*pt,labelbottom=False)
label(78,428,"每项指标的探测点数",25,90)
label(175,791,"方案甲",23)
label(305,806,"方案乙\n（定制）",23)
rng = np.random.default_rng(8555)
for k,(mass,color) in enumerate([([.05,1,.004,.025],gold),([.055,.19,.87,1],blue)]):
    levels = np.arange(1,5)+4*k
    y = np.linspace(levels[0]-.36,levels[-1]+(.6 if k else .36),650)
    density = np.exp(-.5*((y[:,None]-levels)/(.285 if k else .178))**2)@mass
    a.fill_betweenx(y,k-.4*density,k+.4*density,color=color,lw=0)
    for level,count in zip(levels,([19,65,1,9],[15,29,65,70])[k]):
        dots = k+rng.uniform(-.1,.1,count)
        a.scatter(dots,np.full(count,level),s=(9.3*pt)**2,facecolor=color,
                  edgecolor="#626262",linewidth=3*pt,zorder=3)

label(851,104,"第 1 次重复",32)
label(418,282,"对数值 ln（总计数 + 1）",25,90)
label(418,585,"独立指标数",26,90)
label(659,757,"方案甲",26)
label(1019,773,"方案乙\n（定制）",26)

# 各高度处的半宽，单位为面板中心至边框距离的 1/167。
profiles = [
    ([0,.6,1.5,2,2.3,2.6,3,3.35,3.8,4.2,4.45,4.65,4.8,5,5.3,5.7,6,6.55],
     [1,.3,2,5,11,24,53,81,106,119,126,129,134,120,84,28,5,0],(1.8,3.25,4.32,5.28,6.5)),
    ([0,.8,1.8,2.6,3.2,3.8,4.4,5,5.6,5.9,6.3,6.55,6.85,7.2,7.6,8,8.65],
     [1,.5,2,6,15,31,63,100,133,133,123,122,105,60,16,2,0],(2.5,4.5,5.7,6.88,8.6)),
    ([0,2,5,8,11,15,19,24,26,29,33,37,40,44,49,53,59],
     [1,7,38,90,118,131,131,133,132,126,103,68,46,20,4,1,0],(0,11,22,34,52.5)),
    ([0,5,11,16,21,25,28,31,35,40,44,47,51,55,59,65,74,84],
     [1,9,37,68,91,98,101,98,102,124,134,124,91,52,24,5,1,0],(0,20,36,50,79))
]
for i,(v,w,box) in enumerate(profiles):
    row,col=divmod(i,2)
    left=[492,852][col]
    ax=panel(left,[140,444][row],left+335,[424,729][row],(-167.5,167.5),
             [(-.43,9.05),(-4.5,88.4)][row],[0],np.arange(5)*(20 if row else 2),27)
    ax.tick_params(labelbottom=False,labelleft=not col)
    y=np.linspace(v[0],v[-1],500)
    width=PchipInterpolator(v,w)(y)
    ax.fill_betweenx(y,-width,width,facecolor=[blue,gold][col],edgecolor="#626262",lw=3*pt)
    low,q1,med,q3,high=box
    ax.vlines(0,low,high,color="black",lw=3*pt)
    ax.vlines(0,q1,q3,color="black",lw=24*pt)
    ax.hlines(med,-4.5,4.5,color="white",lw=5*pt)

# 估读中心位置，经两轴标尺转换为空间自相关系数。
points = [
"""274 1319 280 1318 281 1308 286 1304 293 1302 298 1297 300 1302 306 1301 318 1287
298 1243 318 1248 323 1252 326 1212 344 1163 358 1207 366 1254 369 1196 372 1144
381 1198 385 1189 385 1248 386 1222 390 1114 392 1213 397 1184 401 1136 401 1150
401 1205 401 1221 410 1221 411 1160 413 1173 413 1196 419 1222 424 1222 423 1233
425 1190 429 1184 432 1197 436 1196 438 1141 441 1223 442 1182 443 1166 444 1195
447 1174 449 1222 449 1120 450 1092 450 1164 452 1179 454 1160 455 1182 458 1171
460 1147 461 1173 465 1166 466 1136 467 1053 468 1190 469 1121 471 1112 472 1174
477 1155 480 1119 481 1141 485 1166 487 1126 488 1118 494 1150 497 1101 498 1056
500 1068 501 1027 506 1105 507 1127 510 1160 511 1105 513 1126 517 1035 519 1074
520 1084 528 1056 528 1092 528 1127 534 1012 537 1092 538 1116 539 1048 543 1110
545 1055 570 1013 682 950""",
"""793 1288 899 1238 932 1195 936 1252 936 1140 939 1200 940 1133 940 1154 949 1194
950 1154 954 1119 959 1163 962 1173 962 1214 966 1125 968 1239 968 1141 970 1145
971 1086 972 1122 976 1179 980 1194 980 1148 983 1102 988 1130 990 1082 994 1126
995 1106 998 1130 1000 1095 1003 1140 1007 1061 1007 1070 1009 1127 1009 1195
1010 1113 1011 1083 1013 1102 1017 1091 1018 1064 1020 1077 1025 1082 1027 1023
1027 1157 1029 1129 1031 1065 1033 1034 1033 1055 1034 1074 1038 1107 1040 1069
1042 1054 1044 1036 1048 1021 1049 1061 1053 1015 1054 1056 1060 1051 1062 1037
1062 1077 1064 1089 1069 1122 1072 1099 1073 1043 1076 1026 1077 1048 1079 1063
1082 1042 1085 1134 1088 1060 1089 1024 1089 995 1093 1055 1098 1009 1101 1064
1106 1107 1118 1043 1123 1098 1145 975 1147 1001 1147 1035 1149 1012 1162 956
1168 962 1173 955 1174 1005 1176 934 1182 956 1185 945 1186 940 1193 940"""
]
label(159,1127,"方案乙第 1 次重复\n（定制）",28,90)
for i,data in enumerate(points):
    u,v=np.fromstring(data,sep=" ").reshape(-1,2).T
    x=(u-[260,852][i])/[606,588][i]+[0,.4][i]
    y=([1326,1325][i]-v)/[562,560][i]+[0,.3][i]
    left,right=[(253,703),(773,1213)][i]
    ax=panel(left,915,right,1339,[(-.011,.731),(.266,1.014)][i],
             [(-.024,.731),(.275,1.032)][i],np.arange(4)*.2+i*.4,np.arange(8)*.1+i*.3)
    center=(left+right)/2
    label(center,889,["莫兰指数 I","吉尔里系数 C"][i],29)
    label(center,1398,"方案甲第 1 次重复",28)
    ax.text(.025,.98,rf"R = { [.89,.88][i]:.2f}, $p$ < 0.05",transform=ax.transAxes,
            va="top",fontsize=30*pt,fontfamily="Arial")
    grid=np.linspace(x.min(),x.max(),150)
    fit=np.poly1d(np.polyfit(x,y,1))
    se=np.sqrt(np.sum((y-fit(x))**2)/(len(x)-2))
    ci=1.985*se*np.sqrt(1/len(x)+(grid-x.mean())**2/np.sum((x-x.mean())**2))
    ax.fill_between(grid,fit(grid)-ci,fit(grid)+ci,color="#D9D9D9",lw=0)
    ax.plot(grid,fit(grid),color=ink,lw=3*pt)
    ax.scatter(x,y,s=(11.3*pt)**2,c=[ink],lw=0,alpha=.8,zorder=3)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
