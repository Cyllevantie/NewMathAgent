# -*- coding: utf-8 -*-
"""九面板纵向响应图。箱线统计、散点和连线为从参考图估读的示意值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Wedge, Polygon
from matplotlib.colors import to_rgb
from scipy.interpolate import CubicSpline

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
plt.rcParams["savefig.pad_inches"] = 0
rng = np.random.default_rng(8981)
base = ["#86a4ce","#295080","#96368f","#2065ae","#ffd880","#ff9528","#ff8480","#6897ce","#fb501d","#439238","#3653a0","#234e6b","#aaa0b9"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    base = [pal[i % len(pal)] for i in range(len(base))]
elif os.getenv("NMA_FIG_CMAP"):
    base = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.08,.92,len(base)))
L,H,P,B,Y,O,R,S,V,G,N,T,U=base
K="#090809"
gray="#e7e7e7"
grid="#f3f4f5"
fig=plt.figure(figsize=(1711/120,1800/120))
ax=fig.add_axes([0,0,1,1],xlim=(0,1711),ylim=(1800,0))
ax.axis("off")

def txt(x,y,s,size=16,c=K,ha="center",rot=0,va="center"):
    ax.text(x,y,str(s),color=c,fontsize=size*.6,ha=ha,va=va,rotation=rot,linespacing=1.06)
def line(x,y,X,Z,c=K,w=1.5,dash="-",alpha=1):
    ax.plot([x,X],[y,Z],color=c,lw=.6*w,ls=dash,solid_capstyle="butt",alpha=alpha,zorder=2)
def rect(x,y,w,h,c,e="none",lw=1.5):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=e,lw=.6*lw,zorder=2))
def dots(x,y,c,r=4.2,ec=K,w=1.5):
    ax.scatter(x,y,s=(1.2*r)**2,facecolors=c,edgecolors=ec,linewidths=.6*w,zorder=2)
def axis(x,y,end,ticks,minor=False):
    line(x,y,x,end)
    for i,(yy,n) in enumerate(ticks):
        line(x-10,yy,x,yy)
        txt(x-12,yy,'$10^{%d}$'%n if n is not None else "1",18,ha="right")
        if minor and i:
            for j in range(2,10):
                yy2=yy-63.5*np.log10(j)
                line(x-(7 if j==5 else 4),yy2,x,yy2)
def bottom(x,X,y,loc,names,sz=16,dy=11):
    line(x,y,X,y)
    for a,b in zip(loc,names):
        line(a,y,a,y+9)
        txt(a,y+dy,b,sz,va="top")
def bars(x,X,y,t,hi):
    rect(x,y,X-x,23,H if hi else gray)
    txt((x+X)/2,y+11,"第 %s 周"%t,16,"white" if hi else K)
def bracket(x,X,y,s):
    line(x,y,x,y+6);line(x,y,X,y);line(X,y,X,y+6)
    txt((x+X)/2,y-8,s,13)
def box(x,c,summary,pts,w=43,jit=.9):
    a,m,b=summary
    line(x,min(pts),x,max(pts))
    rect(x-w/2,a,w,b-a,c,K)
    line(x-w/2,m,x+w/2,m,K,3)
    dots(x+rng.normal(0,jit,len(pts)),pts,c)
def arrow(x,X,y):
    line(x,y,X-6,y,'#9f9fa2',1.4,(0,(3,4)))
    ax.add_patch(Polygon([(X-12,y-5),(X,y),(X-12,y+5),(X-10,y)],fc='#9f9fa2',zorder=2))
for x,y,s in [(13,13,'A'),(13,258,'B'),(293,258,'C'),(13,562,'D'),(327,562,'E'),(683,562,'F'),(14,1080,'G'),(17,1354,'H'),(618,1080,'I')]:
    txt(x,y+2,s,28)

# A  时间点和观测通道
for y,s,c in [(55,'方案甲 + 辅助模块',K),(73,'对照组（8 例）','#bfbfbf'),(93,'低档 30 单位（20 例）',L),(114,'高档 300 单位（19 例）',H)]:
    txt(110,y,s,16,c)
for y,s in [(154,"周次"),(178,"通道一"),(201,"通道二")]:
    txt(182,y,s,16,ha='right')
for y in (180,202):
    line(204,y,1588,y,gray)
line(204,134,1570,134,T,5.7)
ax.add_patch(Polygon([(1562,124),(1588,134),(1562,145),(1567,134)],fc=T,zorder=2))
for x in (548,963,1378):
    rect(x-8,129,16,10,'white');line(x-8,134,x+8,134,T,1.4,':')
for x,t in zip((204,298,444,652,859,1066,1274,1481),(-4,0,2,8,10,24,26,48)):
    line(x,126,x,143,T)
    txt(x,154,t)
    if t!=-4:rect(x-7,173,14,14,'#95bde1' if not os.getenv('NMA_FIG_PALETTE') else L,'#555',1)
    if t in (-4,10,26):rect(x-7,195,14,14,U,'#555',1)
    if t in (0,8,24):
        for a,b in [(-8,51),(-2,57),(0,61),(9,59),(-7,69)]:
            dots(x+a+rng.normal(0,3,45),b+rng.normal(0,3,45),'#657587',1.4,'#1d3446',.3)
        line(x,71,x,90,T,1.2,':')
        line(x,88,x,122,T);line(x-4,88,x+4,88,T,2)
        rect(x-3,93,6,16,'white',T,1.8);line(x-6,93,x+6,93,T,2)
        for y in (97,101,105):line(x-3,y,x,y,T)
        line(x,110,x,114,T,3)

# B  稀释响应
ticks=[(299,5),(337,4),(374,3),(412,2),(449,1),(479,0)]
for y,_ in ticks:line(62,y,259,y,grid)
axis(62,290,488,ticks);line(62,488,259,488)
txt(12,390,'信号强度',16,rot=90);txt(160,507,'稀释倍数')
txt(199,335,'方案甲响应\n（第 10 周）',16)
xs=np.linspace(89,245,6)
for color,n,curve,spread in [(gray,8,[428,445,459,471,478,479],16),(L,20,[355,382,411,438,462,474],15),(H,19,[339,361,389,415,440,452],14)]:
    for i in range(n):
        ys=np.minimum(479,np.array(curve)+rng.normal()*spread+rng.normal(0,6,6))
        if i==0 and color is H: ys=[319,324,349,380,411,423]
        ax.plot(xs,ys,lw=.85,color=color)
        dots(xs,ys,color,5.2)

# C  分周箱线，三元组依次为箱顶、中位线、箱底，随后是观测点的纵坐标
data=[
[((418,437,446),[403,411,421,436,437,444,449,468]),((413,431,455),[407,409,411,414,415,421,425,426,430,441,442,448,450,454,456,457,460,461,463,462]),((414,424,441),[393,401,404,407,410,413,415,418,420,421,424,430,433,435,436,444,446,449,451])],
[((421,445,454),[398,412,424,445,446,452,457,465]),((417,434,454),[389,409,412,415,419,421,424,429,431,435,440,445,447,450,458,460,461,463,465,478]),((405,420,434),[377,386,395,396,403,409,411,415,417,421,426,430,431,438,443,445,449,454,456])],
[((420,449,460),[412,413,422,447,455,463,465,466]),((352,361,374),[334,343,351,353,355,357,357,359,360,361,363,366,367,369,370,371,373,379,384,388]),((344,348,353),[321,329,333,336,338,342,343,344,345,347,348,349,350,351,352,354,357,365,369])],
[((432,443,456),[413,428,433,441,443,454,463,464]),((378,389,401),[353,359,371,376,379,383,385,388,389,390,394,396,400,402,406,408,410]),((372,378,392),[342,342,356,364,369,372,373,376,377,378,380,383,385,389,391,398,403,407])],
[((433,447,450),[413,429,434,445,447,449,451,453]),((324,330,347),[316,319,323,325,326,327,328,330,331,333,335,338,341,345,351,352,361,365]),((321,325,330),[315,317,319,320,321,322,323,324,325,326,327,328,329,330,331,332,334,342])],
[((435,456,460),[425,432,436,455,456,457,459,467]),((336,349,358),[324,328,334,336,338,340,345,347,349,350,351,353,355,357,358,361,367,373]),((331,340,351),[320,329,330,331,332,334,336,338,339,341,343,346,348,350,352,354,358,371])]]
names=['对照','低档','高档']
axis(345,290,488,ticks);txt(291,389,'曲线下面积',16,rot=90)
for i,(week,groups) in enumerate(zip([2,8,10,24,26,48],data)):
    x=345+207.4*i
    bars(x,x+198,245,week,i in (1,3))
    for y,_ in ticks:line(x+1,y,x+198,y,grid)
    xx=x+np.array([37,99,161])
    bottom(x,x+198,488,xx,names,15)
    bracket(xx[1],xx[2],307,'**' if i==2 else '无显著差异')
    for a,c,(b,pts) in zip(xx,[gray,L,H],groups):box(a,c,b,pts)
for y,c,s in [(339,gray,"对照组"),(382,L,"低档组\n(30 单位)"),(429,H,"高档组\n(300 单位)")]:
    box(1608,c,(y-7,y,y+7),[y],22,0);line(1608,y-12,1608,y-7);line(1608,y+7,1608,y+12)
    txt(1626,y,s,15,ha='left')

# D 与 I 的向量示意结构。周期样条描绘外廓，局部色层表现凹凸。
def blob(x,y,w,h,c,rough=.09,edge='#999999',shading=False):
    t=np.arange(18)*2*np.pi/18
    r=1+rng.normal(0,rough,len(t))
    p=np.column_stack((np.cos(t)*w*r,np.sin(t)*h*r))
    p=CubicSpline(np.arange(19),np.vstack((p,p[0])),bc_type='periodic')(np.linspace(0,18,110))
    ax.add_patch(Polygon(p+[x,y],fc=c,ec=edge,lw=.55,zorder=2))
    if shading:
        for a in np.linspace(.97,.05,24):
            col=np.clip(np.array(to_rgb(c))*(.8+.38*(1-a)),0,1)
            ax.add_patch(Polygon(p*a+[x+w*.27*(1-a),y-h*.4*(1-a)],fc=col,ec='none',zorder=2))
for i,cy in enumerate((698,911)):
    for a,b,w,h in [(0,26,53,46),(-33,-12,39,42),(30,-13,47,54),(-6,-29,45,39)]:
        blob(144+a,cy+b,w,h,'#d6d6d6',.085,'#b8b8b8')
    for j in range(90):
        a,b=rng.uniform(-68,68,2)
        if (a/69)**2+(b/70)**2<1:blob(144+a,cy+b,6,8,'#dfdfdf',.18,'none')
    if i==0:
        blob(146,639,50,13,'#ebc79d',.12,'#f6a455')
        for a in (106,124,152,172):dots(a,640,'#ffb864',5,'none')
        for j,s in enumerate(['点位156','点位160']):txt(60,590+j*20,s,15)
        for j,s in enumerate(['点位167','点位168','点位169']):txt(237,579+j*20,s,15)
        line(89,602,124,638,O,1);line(206,602,170,638,O,1)
    else:
        blob(106,899,27,30,L,.12,L)
        for a,b in [(100,889),(90,902),(101,913),(114,920)]:dots(a,b,S,6,'none')
        txt(62,843,'点位279');txt(62,955,'点位368')
        line(61,851,101,889,B,1);line(61,948,101,912,B,1)
    txt(197,cy+66,'方案甲\n去除区域'+('一' if not i else '二'),15,'#999a9e','left')
    arrow(228,291,cy);arrow(606,669,cy)
# E 成对观测
txt(510,576,"第 26 周");txt(452,591,'低档');txt(567,591,'高档')
pairs=[
([631,632,636,639,653,654,656,662,674,676,685,701,707,709,712,716,722,734],[630,631,635,638,653,657,662,666,676,672,681,698,714,713,714,704,714,733]),
([626,631,633,641,646,650,652,655,658,661,665,667,668,690],[626,630,634,640,647,650,649,660,655,648,669,670,671,695]),
([848,854,857,870,873,878,891,893,903,918,927,932,939,951],[873,904,869,889,914,904,907,925,920,934,946,973,941,975]),
([844,849,850,853,858,864,867,870,873,877,881,884,886,908],[851,861,878,885,891,896,906,893,905,911,918,917,954,933])]
def paired(x,X,a,b,c):
    for p,q in zip(a,b):line(x,p,X,q,c,1.5)
    dots([x]*len(a),a,c);dots([X]*len(b),b,c)
for i,(a,b) in enumerate(pairs):
    x=400+i%2*114;dy=i//2*217
    for j in range(3):line(x,658+dy+63.5*j,x+105,658+dy+63.5*j,grid)
    if i%2==0:
        axis(x,604+dy,785+dy,[(658+dy,4),(721+dy,3),(785+dy,2)],True)
        txt(337,708+dy,'稀释 250 倍时的\n净信号强度',16,rot=90)
        for y in [604,608,614,620,628,639,650]:line(x-4,y+dy,x,y+dy)
    bottom(x,x+105,785+dy,[x+28,x+76],['原型','去除\n区域'+('一' if i<2 else '二')],14)
    paired(x+28,x+76,a,b,[L,H][i%2])

# F 阈值响应和计数
counts=[[1,0,0,0,0,0,0,0],[7,10,6,15,10,14,13,17]]
totals=[19,19,17,18,18,18,18,18]
rows=[[(689,693,697),(692,697,703),(681,684,686),(682,689,692),(692,695,696),(692,693,695),(690,693,695),(688,691,693)],[(877,883,889),(871,880,884),(874,885,890),(866,871,874),(853,872,894),(856,870,877),(859,870,882),(856,866,874)]]
limits=[[(659,723),(673,712),(662,698),(679,695),(690,715),(690,702),(684,702),(682,699)],[(846,909),(841,901),(830,898),(854,886),(832,906),(833,890),(824,892),(817,881)]]
txt(691,793,'相对响应比\n原型 / 去除区域后的方案',16,rot=90)
for row in (0,1):
    d=row*217
    axis(762,586+d,785+d,[(617+d,1),(693+d,0),(769+d,-1)])
    for i,t in enumerate((10,24,26,48)):
        x=762+209*i
        if not row:bars(x,x+199,553,t,i==1)
        rect(x+1,663+d,198,60,'#fdfbf5' if not row else '#f3f4f8')
        for y in [617,769]:line(x+1,y+d,x+199,y+d,grid)
        for y in [663,723]:line(x+1,y+d,x+199,y+d,'#bfbfbf',1.3,(0,(5,5)))
        line(x,693+d,x+199,693+d,K,1.5,(0,(5,5)))
        if row:bottom(x,x+199,785+d,[x+54,x+145],names[1:])
        else:line(x,785,x+199,785)
        for j in range(2):
            k=i*2+j;n=totals[k];m=counts[row][k];a=x+54+j*91
            lo,hi=limits[row][k]
            q=rows[row][k]
            cutoff=663+d
    
            pts=np.interp(np.linspace(0,1,n),[0,.25,.5,.75,1],[lo,*q,hi])
            if not row and lo<681:pts[1:5]=np.linspace(q[0]-3,q[0],4)
            pts[:m]=np.minimum(pts[:m],cutoff-1)
            pts[m:]=np.maximum(pts[m:],cutoff+1)
            box(a,[L,H][j],q,pts,45,1.5)
            txt(a,759+d,f'{m}/{n}',14)
    txt(1588,759+d,'区域'+('二' if row else '一')+'响应数',14,ha='left')
    line(1587,663+d,1616,663+d,K,1.3,'--')
    line(1600,663+d,1600,638+d)
    ax.add_patch(Polygon([(1596,642+d),(1600,634+d),(1604,642+d),(1600,640+d)],fc=K))
    txt(1606,634+d,'>2.5 倍\n区域'+('二' if row else '一')+'\n特异响应',14,ha='left')
bracket(1025,1116,817,'**')

# G 分组分布
axis(65,1104,1270,[(1138,4),(1178,3),(1218,2),(1258,1)])
txt(13,1190,'阈值指数 50（方案甲）',15,rot=90)
gvals=[([1234,1203,1194,1178,1160],[1153,1161,1188,1193,1197,1198,1201,1210,1212,1218,1227,1233,1257]),([1114,1129,1130,1138,1146,1148,1153,1155,1174,1176,1182,1184,1190,1192,1197,1213],[1118,1121,1127,1135,1149,1150,1152,1153,1154,1155,1157,1158,1159,1160,1163,1166,1169,1213]),([1141,1157,1160,1168,1170,1184,1186,1193,1194,1201,1205,1209,1210,1214,1221,1230],[1131,1137,1151,1159,1169,1170,1174,1177,1182,1184,1186,1188,1190,1191,1193,1198,1201])]
for i,t in enumerate([10,26,48]):
    x=65+175*i
    txt(x+83,1072,'第 %d 周'%t)
    rect(x+1,1258,165,10,gray)
    for y in [1138,1178,1218]:line(x+1,y,x+166,y,grid)
    xx=x+np.array([31,83,135])
    bottom(x,x+166,1270,xx,names,15,10)
    bracket(xx[1],xx[2],1100,'*' if not i else '无显著差异')
    for j,a in enumerate(xx):
        c=[gray,L,H][j];n=(8,18 if i else 18,18 if i else 19)[j]
        values=[] if j==0 else gvals[i][j-1]
        if values:
            box(a,c,[[(1240,1257,1258),(1196,1211,1257)],[(1143,1164,1192),(1139,1155,1164)],[(1174,1200,1215),(1170,1185,1190)]][i][j-1],values,36)
        z=n-len(values)
        if z:dots(np.linspace(a-1.5*(z-1),a+1.5*(z-1),z),[1257]*z,c)
        txt(a,1310,f'{len(values)}/{n}',14)
# H 配对指数与下降比例
txt(38,1450,'阈值指数 50',16,rot=90)
for i,(x,title,info,lim) in enumerate([(95,'方案甲',[(1393,4),(1439,3),(1484,2),(1530,1)],1498),(282,'方案乙',[(1431,2),(1507,1)],1530),(469,'方案丙',[(1387,4),(1435,3),(1482,2),(1530,1)],1530)]):
    txt(x+57,1350,title,17)
    for y,_ in info:line(x,y,x+115,y,grid)
    rect(x+1,lim,114,1535-lim,gray)
    axis(x,1365,1537,info)
    bottom(x,x+115,1537,[x+31,x+83],['原型','去除\n区域二'],15)
    for j,c in enumerate([L,H]):
        n=[[16,8,7],[18,10,12]][j][i]
        u=np.clip(rng.normal([1422,1445,1447][i]-j*10,32,n),1373,1476-[0,-22,0][i])
        v=np.clip(u+rng.normal([31,49,28][i],19,n),1405,lim)
        u[0]=1373 if j else [1384,1416,1392][i]
        v[0]=[1406,1459,1408][i]
        if i==1:v[1]=1415
        paired(x+31,x+83,u,v,c)
        m=[[13,8,3],[17,8,9]][j][i]
        y=1644+j*106
        ax.add_patch(Wedge((x+57,y),42,-90,-90+360*m/n,width=17,fc=c,ec=c))
        txt(x+57,y,f'{m}/{n}',14)
txt(83,1642,'低档');txt(83,1748,'高档');txt(39,1693,'下降超过\n2.5 倍',15)
# I 行号自上而下。顶端柱高为原图给出的百分比。
sets=[[[14],[1,2,3,5,9],list(range(1,14))+[15,16,17,18],[],[],[2],[6],[],[2,3,4,6,7,8,11,15],[]],
[[],[1,2,3,4,5,6,7,11,12,15,16,18],list(range(1,19)),[3,4,8,9,12,14],[11,12,14,15,16,17],[3,6,13],[5,6,7,8,9,10,11,12,13,15,18],[9],[2,3,4,7,8,9,10,11,12,13,14,16,17],[12]]]
cols=[K,'#afb0b4',P,Y,O,R,S,V,B,G]
labels=['无响应','单模块','基础区域','区域三','区域四','区域五','区域六','内侧区','区域二','区域一']
for i,x in enumerate([686,1041]):
    tit=['低档','高档'][i]
    txt(x+150,1072,tit+'（第 26 周）',16)
    line(x+8 if i==0 else x,1087,x+282,1087)
    line(x,1117,x,1688)
    txt(x-15,1450,tit+'组样本序号',16,rot=90)
    if i==0:txt(631,1166,'样本占比（%）',15,rot=90)
    for v in [0,25,50,75,100]:
        y=1214-.97*v
        line(x-(10 if v%50==0 else 5),y,x,y)
        if v: 
            if v%50==0:txt(x-13,y,v,16,ha='right')
    line(x,1214,x+282,1214)
    line(x,1688,x+282,1688)
    for r in range(18):
        y=1231+r*25.85
        line(x,y,x+282,y,'#bdc0c6',1.3,(0,(1,2.3)))
    for j,(items,c,s) in enumerate(zip(sets[i],cols,labels)):
        a=x+j*29.85
        line(a,1688,a,1698)
        txt(a,1701,s,16,rot=90,ha='center',va='top')
        if j:
            h=len(items)/18*97
            rect(a-10,1214-h,20,h,c)
            off=30 if i and j==4 else 9
            if off>9:line(a,1214-h,a,1214-h-20,'#555',1)
            txt(a,1214-h-off,f'{len(items)/18:.0%}',15)
        if items:dots([a]*len(items),1231+(np.array(items)-1)*25.85,c,8.3 if j else 7,'none')
line(606,1214,686,1214,K,1.5,'--')
for i,y in enumerate([1244,1460]):
    yy=[1244,1503][i]
    for a,b in [(1042,yy),(1341,y)]:
        w,h=(280,26) if a==1042 else (348,185+i*43)
        for x1,y1,x2,y2 in [(a,b,a+w,b),(a+w,b,a+w,b+h),(a+w,b+h,a,b+h),(a,b+h,a,b)]:
            line(x1,y1,x2,y2,'#444',1.2,(0,(5,4)))
    line(1322,yy+13,1341,yy+13,'#444',1)
    txt(1470,y+15,'侧视图',14);txt(1622,y+15,'俯视图',14)
    for a,b,w,h,c in [(1505,145,19,29,P),(1495,119,12,18,P),(1435,76,26,28,'#c2c2c2'),(1457,93,27,38,'#a7a7a7'),(1487,67,33,35,'#e2e2e2'),(1433,59,22,29,N),(1593,137,16,24,N),(1590,92,21,26,'#d8d8d8'),(1646,109,25,24,'#cbcbcb'),(1632,57,22,25,'#d4d4d4'),(1620,83,18,18,'#bdbdbd')]:
        blob(a,y+b+i*23,w,h,c,.09,'#777',True)
    if i:
        for a,b,w,h,c in [(1424,104,22,25,S),(1476,48,26,10,G),(1493,63,13,15,G),(1522,139,20,25,O),(1495,130,15,22,'#e4e4aa'),(1579,141,18,22,S),(1657,154,15,22,O),(1640,147,14,22,'#e4e4aa'),(1636,122,16,25,G),(1607,120,11,20,G),(1618,105,15,6,G)]:
            blob(a,y+b,w,h,c,.12,'#777',True)
    for j,k in enumerate([8,2] if not i else [8,6,9,2,3,4]):
        txt(1348,y+(155 if not i else 109)+20*j,labels[k],15,cols[k],'left')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)


