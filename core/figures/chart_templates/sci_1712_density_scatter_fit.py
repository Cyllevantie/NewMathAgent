# -*- coding: utf-8 -*-
"""双样本红移、质量和效率分布。数值由图中刻度及可见标记估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix","font.size":8.7,"axes.linewidth":.7})

def colors():
    pal = ["#ff0000", "#d25757", "#509fda", "#f6e9e9", "#e8f1f7", "#202020"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p=list(get_palette("auto"))
        pal=[p[i%len(p)] for i in [0,0,1,0,1,2]]
        for i in (3,4):
            pal[i]=.87+.13*np.array(matplotlib.colors.to_rgb(pal[i]))
    if os.getenv("NMA_FIG_CMAP"):
        cmap=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        pal[1:5]=[cmap(.24),cmap(.68),.85+.15*np.array(cmap(.24)[:3]),.85+.15*np.array(cmap(.68)[:3])]
    return pal

red,warm,cold,rose,ice,ink=colors()
W,H=2114,1304
fig=plt.figure(figsize=(W/240,H/240),dpi=240)
def panel(x,y,w,h):
    ax=fig.add_axes((x/W,1-(y+h)/H,w/W,h/H))
    ax.set_yscale("log")
    ax.tick_params(which="both",direction="in",width=.66,length=2.5,pad=3)
    ax.tick_params(which="major",length=5)
    return ax

def label(x,y,s,fs=8.6,ha="center",**kw):
    fig.text(x/W,1-y/H,s,fontsize=fs,va="center",ha=ha,**kw)

def mark(x,y,m,size,col,alpha=1,ew=0,fc=None):
    fig.add_artist(Line2D([x/W],[1-y/H],transform=fig.transFigure,ls="none",marker=m,ms=size,
                          color=col,alpha=alpha,mew=ew,mfc=fc if fc else col))

a=panel(113,154.5,1165,1058)
a.set(xlim=(4.8,9.5),ylim=(5e8,1e12),xticks=np.arange(5,10))
a.tick_params(which="both",right=True)
top=a.secondary_xaxis("top")
top.set_xticks([4.902,5.665,6.734,8.368],["1.2","1.0","0.8","0.6"])
top.tick_params(direction="in",length=5,width=.66,pad=2.5)
label(696,83,"宇宙年龄（十亿年）")
label(695,1279,r"$z_{\mathrm{spec}}$",10)
label(20,679,r"$M_{\star}\ (M_{\odot})$",10,rotation=90)
label(12,17,"甲",9.1,weight="bold")
label(1342,17,"乙",9.1,weight="bold")
label(1333,737,"丙",9.1,weight="bold")
mark(67,17,"o",3.9,"#e6e6e6")
label(84,18,r"母样本：$\mathrm{H}\alpha$ 和 $[\mathrm{O\,III}]$ 发射线星系",ha="left")
mark(609,17,"o",8.2,red,.31)
label(631,18,"子样本：尘埃星系",ha="left")
mark(926,17,"s",5.2,"black",.4,.65,"none")
mark(926,17,"+",9,"black",.4,.65)
label(948,18,"文献 12 的仅测光红移源",ha="left")
# 将量取的图版坐标映射到光谱红移和质量，纵轴为对数尺度。
def z(x):
    return 4.8+(np.asarray(x)-113)*4.7/1165
def mass(y):
    return 10**(12-(np.asarray(y)-154.5)*3/962)
x=z([113,162,292,420,565,722,896,1079,1278])
bound=[63,80,131,181,236,292,343,401,475]
a.fill_between(x,mass(bound),1e13,color="#d9d9d9",lw=0)
a.plot(x,mass(bound),color="black",lw=1.35)
for dy,tint,line in [(0,rose,warm),(224,ice,cold)]:
    hi=np.array([183,202,255,305,360,417,469,527,600])+dy
    lo=np.array([312,326,385,428,489,567,636,687,826])+dy
    center=np.array([251,267,323,367,422,491,553,609,674])+dy
    a.fill_between(x,mass(hi),mass(lo),color=tint,lw=0)
    a.plot(x,mass(center),color=line,lw=.68,dashes=(9.2,3.8))
label(842,293,r"$\Lambda\mathrm{CDM}$ 模型排除区（$\varepsilon=1.0$，$+3\sigma$）",8.4,rotation=-16.5)
label(1153,214,r"$M_\star^{\max}=\varepsilon f_{\mathrm{b}}M_{\mathrm{halo}}^{\max}$",9.5)
label(527,442,r"$(\varepsilon=1.0)$",10,rotation=-20)
label(395,595,r"$(\varepsilon_{\mathrm{max,obs}}=0.2)$",9.5,rotation=-20)
# 稠密部分只记录可辨点位，其误差棒按可见高度分布近似。
points=np.fromstring("""
300 891 290 892 259 899 640 899 729 900 1112 901 238 902 229 904 781 905 206 906 1073 907 499 909 258 910
293 911 239 912 273 912 937 915 943 915 640 916 726 916 906 918 892 919 782 920 470 924 207 925 292 926
240 927 433 930 692 931 729 931 896 931 259 932 276 934 315 934 638 934 173 938 240 939 458 939 706 941
1001 941 206 942 511 942 433 944 732 945 188 947 680 947 667 948 433 949 240 952 274 952 550 952 259 953
293 953 395 954 823 955 190 956 894 956 1003 956 275 961 636 961 743 961 1127 963 366 964 680 965 206 967
468 970 895 971 274 972 455 976 778 976 435 977 550 977 667 977 485 978 904 980 207 981 499 981 635 981
680 981 314 982 1001 983 706 984 822 984 232 985 823 989 456 991 790 991 217 992 669 992 511 994 433 995
894 995 743 996 311 997 1004 997 707 998 1127 998 283 1001 728 1001 680 1002 822 1005 316 1006 358 1006
195 1008 550 1008 437 1010 892 1010 233 1011 670 1011 393 1012 708 1012 310 1013 602 1013 656 1013 725 1014
763 1015 808 1015 778 1017 281 1019 357 1020 614 1021 823 1022 272 1023 455 1023 131 1024 255 1025 311 1025
677 1025 392 1028 894 1028 901 1028 627 1029 792 1029 372 1030 426 1032 658 1032 778 1032 707 1034 975 1034
807 1036 1073 1036 233 1037 271 1037 283 1037 678 1037 1003 1037 641 1038 821 1038 904 1038 256 1039 134 1040
313 1040 283 1043 1127 1044 187 1045 790 1045 657 1046 391 1048 438 1048 273 1049 356 1049 256 1050 611 1050
806 1051 709 1052 780 1052 821 1052 764 1053 510 1054 170 1055 307 1055 405 1055 628 1055 322 1056 677 1056
233 1057 719 1058 600 1060 764 1060 658 1061 135 1062 792 1063 284 1064 425 1064 438 1064 210 1066 370 1067
392 1067 642 1070 628 1071 818 1071 612 1072 737 1072 778 1073 170 1074 315 1074 152 1075 215 1075 537 1075
552 1075 659 1075 210 1076 354 1076 240 1077 233 1081 391 1081 471 1081 676 1083 708 1083 818 1083 808 1084
372 1086 607 1086 169 1087 138 1088 286 1088 629 1088 403 1089 642 1089 233 1090 353 1090 511 1091 779 1091
538 1092 273 1093 820 1093 215 1094 764 1094 210 1095 151 1097 316 1097 658 1097 233 1098 552 1098 674 1098
508 1099 847 1099 437 1100 710 1100 422 1101 794 1102 286 1103 352 1104 391 1105 215 1106 315 1106 604 1106
642 1107 231 1108 831 1108 209 1109 820 1109 256 1110 675 1110 475 1111 167 1112 272 1112 239 1113 391 1113
409 1113 230 1114 370 1114 337 1115 384 1115 287 1116 424 1117 807 1117 393 1119 791 1119 315 1121 355 1123
538 1124 710 1124 369 1125 603 1125 660 1125 673 1125 259 1128 273 1128 409 1128 472 1128 139 1129 314 1129
820 1129 961 1130 714 1131 629 1132 233 1134 166 1135 216 1135 537 1135 847 1136 208 1137 669 1138 806 1138
1073 1138 248 1140 694 1140 353 1141 369 1141 674 1141 409 1142 746 1142 260 1143 768 1143 820 1144 286 1145
384 1145 489 1145 862 1147 369 1148 393 1148 635 1148 551 1149 605 1149 167 1150 353 1150 711 1150 768 1150
791 1150 207 1151 216 1151 314 1152 436 1152 138 1153 675 1153 692 1153 474 1154 230 1155 410 1156 510 1156
536 1156 261 1158 271 1158 384 1159 490 1159 820 1159 168 1160 294 1160 664 1160 593 1161 393 1162 313 1163
370 1163 551 1163 603 1163 623 1163 711 1164 718 1164 249 1165 787 1165 409 1168 216 1169 338 1170 675 1170
207 1171 326 1171 355 1171 538 1172 474 1173 272 1174 171 1175 233 1175 660 1175 691 1176 139 1177 285 1177
369 1177 384 1177 392 1177 462 1177 718 1177 820 1177 312 1178 249 1179 604 1180 299 1181 434 1181 806 1181
207 1182 262 1182 535 1182 746 1182 271 1183 184 1184 409 1184 623 1184 635 1185 675 1185 215 1186 325 1186
666 1186 693 1186 894 1187 908 1187 355 1190 370 1190 474 1190 249 1191 286 1191 392 1193 148 1194 215 1195
310 1195 438 1195 489 1195 847 1195 172 1196 497 1196 474 1197 260 1198 384 1198 604 1198 184 1199 462 1200
832 1200 137 1201 324 1201 163 1202 410 1202 659 1202 907 1202 129 1203 233 1203 624 1203 637 1203 772 1204
""",sep=" ").reshape(-1,2)
points=points[(points[:,0]<969)&((points[:,0]<900)|(points[:,1]>940))]
rng=np.random.default_rng(9100)
points=points[(points[:,0]<320)|(rng.random(len(points))<.66)]
points=np.vstack([points,np.column_stack([rng.normal(212,5,43),rng.uniform(800,1230,43)])])
span=rng.uniform(29,79,len(points))
cloud=np.column_stack([points,points[:,1]-span,points[:,1]+span*rng.uniform(.78,1.32,len(points))])
cloud=np.vstack([cloud,[
 [258,652,599,705],[217,728,673,783],[491,732,583,841],[273,775,730,820],[665,795,746,852],
 [814,794,755,835],[398,810,780,840],[424,813,766,866],[185,816,769,864],[355,826,774,894],
 [237,837,781,890],[302,835,783,898],[693,842,808,884],[601,850,817,902],[907,854,811,906],
 [803,834,801,874],[801,868,820,915],[641,883,850,923],[784,888,855,927],[693,882,843,937],
 [250,826,784,869],[256,842,804,902],[257,858,802,901],[273,860,821,902],[289,892,853,939],
 [1001,983,935,1044],[1004,997,950,1050],[1127,998,957,1038],[1073,1037,902,1145],[975,1034,986,1079],
 [1005,1227,1157,1278],[940,1230,1180,1260]]])
def dots(data,col,alpha,size,edge="none",width=0,order=3):
    xx,yy,up,down=np.asarray(data).T
    a.vlines(z(xx),mass(down),mass(up),color=col,alpha=alpha,lw=1.95,zorder=order+.2)
    a.scatter(z(xx),mass(yy),s=size**2,facecolor=col,alpha=alpha,edgecolor=edge,lw=width,zorder=order)
dots(cloud,ink,.105,3.9)
dots([[200,609,569,662],[209,695,660,740],[295,720,658,782],[184,756,720,797],
      [204,783,738,845],[222,817,790,841],[282,809,792,827],[175,887,849,925],
      [217,874,844,904],[223,945,916,978],[244,974,937,1006],[252,995,966,1032],
      [175,997,955,1052],[295,993,971,1021],[354,937,900,978],[416,969,946,998],
      [211,1030,1001,1058],[262,1072,1046,1102],[198,1088,1059,1117],[186,1124,1099,1160],
      [303,1150,1054,1216],[273,1243,1187,1300],[667,643,606,680],[823,641,585,694],
      [612,805,786,826],[599,875,845,909],[705,797,771,831],[758,939,903,985],
      [1058,945,896,993],[868,1021,983,1067],[692,1063,1016,1103],[694,1064,1022,1126],
      [737,1118,1098,1143]],red,.31,8.2,order=2.4)
dots([[306,355,321,398],[238.5,417,345,472],[207,461,407,519]],red,1,11.3,"#181818",1.35,5)
for xx,yy,txt in [(335,376,"源1"),(262,449,"源2（GN10）"),(217,497,"源3"),(138,642,"HDF850.1")]:
    label(xx,yy,txt,ha="left")
refs=np.array([[777,584,767,788,555,610],[1174,741,1079,1251,680,816],
 [737,812,651,807,780,844],[941,825,517,1055,732,921],[933,860,564,1055,783,947],
 [1112,863,1089,1154,812,908],[737,1163,722,752,1148,1177]])
xx,yy,left,right,up,down=refs.T
a.vlines(z(xx),mass(down),mass(up),color="black",lw=.67,alpha=.4,zorder=4)
a.hlines(mass(yy),z(left),z(right),color="black",lw=.67,alpha=.4,zorder=4)
a.scatter(z(xx),mass(yy),marker="s",s=5.1**2,ec="black",fc="none",lw=.67,alpha=.4,zorder=4)

def distribution(y,limits,edges,totals,subset):
    ax=panel(1423.5,y,690,463.5)
    ax.set_xscale("log")
    ax.set(xlim=limits,ylim=(.8,100))
    ax.set_xticks(10.0**np.arange(8,13) if y==162 else 10.0**np.arange(-4,1))
    ax.set_yticks([1,10,100])
    ax.spines[["top","right"]].set_visible(False)
    ax.set_ylabel(r"$N$",fontsize=10,labelpad=5)
    for counts,fc,ec,alpha in [(totals,"#e6e6e6","#949494",1),(subset,red,red,.20)]:
        ax.stairs(counts,edges,baseline=.5,fill=True,facecolor=fc,edgecolor=ec if alpha==1 else "none",alpha=alpha,lw=1.3)
    return ax

b=distribution(162,(10**7.8,10**12.2),10**np.linspace(8,11.45,26),
 [16,34,42,51,47,71,75,63,76,58,43,31,17,18,14,3,3,2,2,0,0,0,1,1,1],
 [0,0,1,0,1,0,1,2,3,4,3,4,3,0,5,1,2,1,2,0,0,0,1,1,1])
label(1788,119,r"FRESCO 巡天中光谱红移 $z_{\mathrm{spec}}>5$ 的星系")
label(1768,697,r"$M_{\star}\ (M_{\odot})$",10)
mark(1809,224,"s",7.7,"#e6e6e6")
mark(1809,268,"s",7.7,red,.2)
label(1833,224,r"$\mathrm{H}\alpha$ 和 $[\mathrm{O\,III}]$ 发射源",8.2,ha="left")
label(1833,268,"尘埃星系",ha="left")
c=distribution(749,(10**-4.3,3),10**np.linspace(-4.14,0,25),
 [1,7,6,17,36,43,45,64,71,73,72,61,55,50,37,15,19,7,6,1,2,2,0,1],
 [0,0,0,0,0,0,1,1,1,2,3,3,2,5,1,4,4,2,2,0,2,2,0,1])
for val,col,txt,xpos in [(.2,cold,r"$\varepsilon_{\mathrm{max,obs}}=0.2$",1976),(1,warm,r"$\varepsilon=1.0$",2069)]:
    c.axvline(val,color=col,lw=.65,dashes=(3,2.5))
    label(xpos,833 if val<1 else 793,txt,9.6,rotation=90,color="#4c4c4c")
label(1768,1283,r"$\varepsilon_{\min}=M_{\star}/(f_{\mathrm{b}}M_{\mathrm{halo}}^{\max})$",9.6)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.012,facecolor="#FFFFFF")
plt.close(fig)

