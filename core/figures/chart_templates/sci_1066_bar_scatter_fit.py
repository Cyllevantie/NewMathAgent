# -*- coding: utf-8 -*-
"""多指标关系与排序流向。点位、拟合线和分组为读图近似，统计量按图转录。"""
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
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix",
                     "axes.linewidth":1.4,"font.size":14,"lines.dash_capstyle":"round"})
colors = ["#ff0000","#f48181","#ffdf7d","#b5d6a6"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = [pal[i%len(pal)] for i in range(4)]
elif os.getenv("NMA_FIG_CMAP"):
    colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.45,.2,.65,.9])

W,H = 2944,3452
fig = plt.figure(figsize=(W/240,H/240))
def label(x,y,t,size=14,**kw):
    fig.text(x/W,1-y/H,t,fontsize=size,va="center",**kw)
def axes(x,y,w,h):
    a = fig.add_axes([x/W,1-y/H,w/W,h/H])
    a.spines[["top","right"]].set_visible(False)
    a.tick_params(length=4,width=1.4,pad=4)
    return a

# 各图按左下角、横纵指标、回归端点、置信界半宽、统计标记定位。
panels = [
(199,612,0,1,211,443,578,261,41,65,208,102,"27","0.0003"),
(950,612,0,2,962,477,1330,177,47,76,966,79,"42","<0.0001"),
(1702,612,0,3,1713,416,2081,272,35,55,1718,85,"24","0.0007"),
(2473,612,0,4,2486,480,2853,210,38,61,2489,85,"47","<0.0001"),
(199,1454,1,2,199,1373,608,1127,84,52,236,940,"28","0.0002"),
(950,1455,1,3,950,1308,1359,1154,55,34,990,1002,"26","0.0004"),
(1704,1454,1,4,1704,1369,2112,1149,72,45,1744,1002,"30","0.0001"),
(200,2286,2,3,200,2175,638,1931,26,22,246,1804,"76","<0.0001"),
(949,2286,2,4,949,2253,1386,1905,20,17,1018,1832,"91","<0.0001"),
(1700,2278,3,4,1743,2278,2087,1894,39,35,1715,1825,"72","<0.0001")]
# 以统一版面坐标记录读出的观测中心，转换为各面板对应的线性或对数刻度。
points = [
"""211 406 223 383 236 415 211 493 236 502 248 527 261 535 261 406 274 448 287 487 223 612 287 612 274 368 287 384 287 361 280 293 299 251 305 270 327 278 339 289 336 305 317 332 312 355 312 374 299 362 339 358 349 345 361 344 349 389 342 403 352 424 361 409 377 460 383 262 411 343 436 363 441 336 446 312 506 251 522 262 544 289 506 404 578 330""",
"""962 372 962 416 975 457 975 612 987 612 1012 612 1025 612 987 299 1000 490 1012 478 1025 435 1031 472 1038 476 1038 490 1038 348 1041 261 1056 280 1063 295 1050 311 1044 393 1063 405 1069 425 1088 251 1091 327 1091 361 1094 410 1104 391 1104 349 1113 290 1129 482 1135 208 1163 306 1188 258 1192 352 1198 226 1257 174 1257 291 1273 222 1295 177 1329 305""",
"""1714 316 1713 379 1726 424 1739 358 1739 472 1751 487 1764 577 1764 426 1776 510 1775 402 1782 457 1789 382 1792 368 1792 302 1802 298 1808 274 1814 342 1817 366 1830 416 1839 316 1842 282 1842 390 1846 353 1852 347 1853 392 1864 387 1864 335 1880 469 1886 265 1914 341 1939 264 1949 253 1949 268 1943 408 2009 246 2009 371 2024 300 2046 222 2081 384""",
"""2485 366 2485 409 2498 457 2498 563 2510 352 2510 612 2523 498 2535 568 2535 478 2548 453 2548 513 2558 481 2561 493 2564 468 2564 287 2574 396 2579 319 2586 305 2589 415 2593 420 2605 398 2611 298 2614 324 2614 414 2617 395 2624 358 2627 344 2636 324 2652 500 2658 240 2687 317 2711 287 2715 375 2721 199 2721 279 2781 214 2781 340 2796 245 2818 235 2853 314""",
"""199 1299 199 1332 287 1319 295 1332 323 1141 333 1258 340 1190 372 1324 385 1454 413 1232 421 1454 430 1132 435 1133 434 1454 431 1213 451 1199 457 1317 458 1454 462 1252 465 1243 475 1277 481 1235 481 1100 484 1103 491 1136 491 1204 501 1183 502 1147 512 1193 517 1146 517 1267 539 1068 548 1092 560 1313 565 1169 564 1018 577 1254 585 1122 595 1050 595 1063 607 1016 607 1152""",
"""950 1212 950 1267 1038 1270 1047 1330 1074 1202 1084 1222 1091 1212 1123 1312 1136 1353 1165 1223 1173 1315 1181 1179 1183 1160 1185 1199 1184 1420 1203 1221 1209 1237 1210 1258 1227 1245 1233 1107 1235 1145 1237 1217 1242 1186 1244 1235 1254 1184 1259 1231 1263 1251 1269 1209 1269 1228 1276 1096 1290 1111 1300 1158 1311 1300 1316 1065 1316 1126 1329 1259 1336 1118 1346 1143 1347 1108 1359 1089 1359 1141""",
"""1704 1298 1704 1334 1791 1321 1800 1340 1828 1194 1838 1251 1845 1297 1876 1342 1890 1354 1918 1177 1926 1454 1934 1166 1937 1207 1939 1410 1939 1248 1940 1184 1955 1197 1962 1326 1963 1405 1967 1232 1970 1260 1980 1296 1987 1308 1987 1128 1988 1131 1994 1256 1996 1147 2006 1198 2008 1158 2016 1217 2021 1262 2022 1155 2029 1041 2043 1121 2053 1139 2065 1324 2069 1076 2070 1166 2082 1241 2090 1161 2100 1086 2101 1081 2112 1056 2112 1239""",
"""200 2089 200 2146 200 2184 200 2251 322 2042 322 2161 331 2143 337 2053 342 2131 354 2097 378 2075 388 2040 399 2090 400 2051 410 2042 423 2053 435 2029 440 1991 451 2065 457 2033 461 2082 464 2042 469 2061 475 2022 485 1956 502 1971 508 2058 511 2019 514 2032 518 2011 522 2046 532 1948 552 1977 555 1938 562 1990 586 1942 590 1974 603 1937 636 1895 638 1920""",
"""949 2187 949 2237 949 2242 949 2285 1071 2172 1079 2174 1090 2156 1126 2128 1136 2095 1146 2083 1151 2065 1159 2092 1168 2141 1171 2010 1183 2081 1189 2039 1199 2089 1204 2030 1210 2049 1213 2129 1219 2030 1233 1998 1250 2071 1256 1989 1262 2026 1266 1979 1270 2014 1280 1993 1300 1960 1310 1972 1335 1953 1339 1919 1353 1914 1384 1909 1387 1888""",
"""1735 2233 1802 2178 1825 2164 1840 2278 1855 2148 1886 2145 1896 2065 1898 2229 1904 2041 1911 2120 1918 2080 1920 2021 1928 1979 1932 2020 1933 2000 1933 2151 1939 2133 1941 2006 1944 2159 1945 2086 1943 2121 1953 2018 1957 2072 1970 1970 1972 1983 1982 1996 1996 2031 1996 1965 2011 1953 2013 1911 2015 2063 2030 1990 2038 1985 2047 1952 2048 1905 2060 1865 2066 1880 2090 1900"""]
titles = ["分段综合评估得分","采样信号密度（单位/毫升）","指标甲（微克/毫升）","指标乙（毫摩尔/升）","指标丙（微摩尔/升）"]
ticks = [[0,10,20,30],[2,4,6,8],[0,1,2],[-2,-1,0,1],[0,1,2,3]]
ranges = [(0,35),(.4,8),(-.6,2.12),(-2,1),(0,3)]
def format_ticks(i):
    if i==0: return ticks[i]
    if i==1: return [r"$10^{%d}$"%v for v in ticks[i]]
    return ["%g"%10**v for v in ticks[i]]
for n,(x,y,i,j,u,v,r,s,b,c,l,m,rs,p) in enumerate(panels):
    a = axes(x,y,439,439)
    xl,xh = ranges[i]
    yl,yh = ranges[j] if j!=1 else (.4,9)
    X = lambda z: xl+(z-x)*(xh-xl)/439
    Y = lambda z: yl+(y-z)*(yh-yl)/439
    a.set(xlim=(xl,xh),ylim=(yl,yh))
    a.set_xticks(ticks[i],format_ticks(i))
    a.set_yticks(ticks[j],format_ticks(j))
    a.set_xlabel(titles[i],labelpad=5)
    a.set_ylabel(titles[j],labelpad=3)
    label([10,756,1500,2275][n if n<4 else (n-4)%3],[35,943,1773][0 if n<4 else 1 if n<7 else 2],chr(65+n),18,weight="bold")
    label(l,m,"R² = 0."+rs)
    label(l+25,m+54,"p "+(p if p.startswith("<") else "= "+p))
    if i in (1,2):
        a.plot([.7 if i==1 else -.3]*26,np.linspace(yl,yh,26),"k.",ms=5.6,clip_on=False)
    if j in (1,2):
        a.plot(np.linspace(xl,xh,26)[:-1],[.7 if j==1 else -.3]*25,"k.",ms=5.6,clip_on=False)
    px,py = np.fromstring(points[n],sep=" ").reshape(-1,2).T
    a.scatter(X(px),Y(py),s=64,c="black",lw=0,clip_on=False,zorder=3)
    t = np.linspace(0,1,301)
    mid = v+(s-v)*t
    delta = np.sqrt((b*(1-t)-c*t)**2+4*t*(1-t)*(min(b,c)*.58)**2)
    for d in [-1,1,0]:
        a.plot(X(u+(r-u)*t),Y(mid+d*delta),lw=2.7 if d else 4,color=colors[0],
               ls=(0,(2.9,2)) if d else "-",solid_capstyle="round",zorder=4,clip_on=True)

# 分层流向，按每列的等级序列匹配同色样本，保持每列各组总量。
label(10,2526,"K",18,weight="bold")
a = axes(206,3374,1340,846)
a.set(xlim=(-.42,5.42),ylim=(-2.25,47.25))
a.set_xticks(range(6),["分段评分","指标甲","指标乙","指标丙","信号密度","综合排名"])
a.set_yticks(range(0,46,5))
a.tick_params(colors="#4b4b4b",length=5,width=2)
a.set_ylabel("全部采样区段数量",labelpad=11)
a.hlines(np.arange(46),-.42,5.42,lw=1.1,color="#bdbdbd")
seq = ["000000010101111200001100111212111122222222222",
       "000000011100001001110011112121122222222222222",
       "000000011000001001011111122212211112222222222",
       "000000000011001011111121111112122222222222222",
       "000000000001111000011111122221111111222222222",
       "0"*15+"1"*15+"2"*15]
# 将近似的样本序列平衡为每个等级十五个。
def balanced(values):
    out = []
    for v in map(int,values):
        if out.count(v)<15:
            out.append(v)
    for v in range(3):
        for _ in range(15-out.count(v)):
            out.insert(10+v*12,v)
    return np.array(out)
seq = list(map(balanced,seq))
t = np.linspace(0,1,100)
for k in range(3):
    levels = [np.flatnonzero(z==k) for z in seq]
    for q in range(5):
        for left,right in zip(levels[q],levels[q+1]):
            bottom = left+(right-left)*t*t*(3-2*t)
            a.fill_between(q+.1+.8*t,bottom,bottom+1.02,color=colors[k+1],alpha=.48,lw=0)
    for q,rows in enumerate(levels):
        for row in rows:
            a.add_patch(Rectangle((q-.1,row),.2,1.02,fc=colors[k+1],alpha=.48,lw=0))
for q in range(6):
    limits = [0,16 if q==0 else 15,29 if q==4 else 30,45]
    for lo,hi,name in zip(limits,limits[1:],["较差组","中等组","优秀组"]):
        a.add_patch(Rectangle((q-.1,lo),.2,hi-lo,fc="none",ec="black",lw=4,joinstyle="round",zorder=3))
        a.text(q,(lo+hi)/2,name,ha="center",va="center",fontsize=12.6,bbox=dict(boxstyle="round,pad=.36",fc="white",ec="black",lw=1.1),zorder=4)
label(1636,2671,"系统综合状态排名")
for k,name in enumerate(["优秀","中等","较差"]):
    y = 2760+118*k
    fig.add_artist(Rectangle((1634/W,1-(y+33)/H),66/W,66/H,transform=fig.transFigure,
                             fc=colors[3-k],ec="#162c53",lw=1.5))
    label(1726,y,name)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.035,facecolor="#FFFFFF")
plt.close(fig)

