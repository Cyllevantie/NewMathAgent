# -*- coding: utf-8 -*-
"""七面板分布与聚类示例。点云、比例及效应按参考图估读，均为示意数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle, Polygon, Wedge, FancyBboxPatch
from matplotlib.colors import to_rgb
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})

def resolve_colors():
    colors=['#ef1515','#9e51ff','#169622','#09b8d0','#a2ff2a','#ff90d5','#7d125a','#ffae42','#755a25','#247275','#2323ff','#1effd8','#ae8679','#c6c2ff','#a1bf87','#e94230','#42b2cd','#009780','#364a80','#f76f73','#bfbfbf']
    cm=os.environ.get('NMA_FIG_CMAP') or 'RdBu_r'
    cmap=plt.get_cmap(cm)
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal=list(get_palette("auto"))
        colors=[pal[i%len(pal)] for i in range(len(colors))]
    elif os.environ.get('NMA_FIG_CMAP'):
        colors=cmap(np.linspace(.05,.95,len(colors)))
    return colors,cmap

C,cm=resolve_colors()
rng=np.random.default_rng(8637)
W,H=2168,1851
fig=plt.figure(figsize=(W/144,H/144))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')
def txt(x,y,s,size=20,align='left',color='black',**kw):
    ax.text(x,y,s,fontsize=size/2,ha=align,va='center',color=color,zorder=8,**kw)
def line(x,y,u,v,c='black',lw=1.35,**kw):
    ax.plot([x,u],[y,v],color=c,lw=lw/2,zorder=5,**kw)
def box(x,y,w,h,fc='none',ec='none',lw=1.4):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,lw=lw/2))
for letter,(x,y) in zip('abcdefg',[(3,14),(3,352),(3,630),(1008,14),(3,974),(717,973),(3,1354)]):
    txt(x,y,letter,32,weight='bold',fontfamily='DejaVu Sans')
# a 线路与局部分布
txt(3,49,'系统 07')
line(8,83,958,83,'#231f20',2.4)
for x,direction in [(0,1),(966,-1)]:
    ax.add_patch(Polygon([(x,83),(x+direction*15,77),(x+direction*11,83),(x+direction*15,89)],color='#231f20'))
for x,w in [(18,3),(58,7),(68,5),(80,6),(89,4),(98,3),(114,3),(124,8),(135,5),(149,5),(180,7),(196,9),(241,7),(261,9),(274,8),(285,8),(338,5),(351,7),(412,6),(421,5),(431,6),(449,7),(459,3),(500,8),(516,3),(524,5),(531,7),(545,5),(553,4),(564,10),(594,2),(600,7),(610,6),(630,7),(646,4),(667,6),(675,6),(693,5),(701,4),(708,3),(809,4),(823,6),(872,6),(880,5),(895,3),(923,9),(936,11)]:
    box(x,75,w,17,'#231f20')
for i,x in enumerate([287,502,534,595,608,813]):
    txt(x+(-5 if i==3 else 2 if i==4 else 0),44,str(i+1),19,'center')
    ax.add_patch(Polygon([(x,73),(x-6,58),(x,61),(x+6,58)],color=C[0]))
txt(1,118,'低频事件占比 < 1%')
box(3,133,626,112,'#f0f0f0')
for x,rows in zip([10,195,440],[['提前终止','3：事件 3641','2：事件 3255'],['序列偏移','4：事件 4208','1：事件 2126–2132'],['过渡区间','5：事件 5570 + 5','6：事件 4416 + 2']]):
    for j,s in enumerate(rows): txt(x,159+j*34,s)
def pie(x,y,r,values,colors):
    angle=270
    for p,c in zip(values,colors):
        end=angle-p*360/sum(values)
        ax.add_patch(Wedge((x,y),r,end,angle,fc=c,ec='none'))
        angle=end
pie(877,185,57,[98.7,1.3],[C[20],C[0]])
ax.add_patch(Wedge((877,182),57,270,274.7,fc=C[0],ec='white',lw=.8))
line(880,121,880,116,C[0]);line(880,116,901,116,C[0])
txt(903,115,'1.3%')
txt(712,189,'事件出现\n频率（%）',20,'center')
ax.arrow(791,190,70,0,width=5,head_width=19,head_length=23,length_includes_head=True,color='black')
# b 人形符号按组计数
for x,u,s,col in [(3,461,'系统 07 对照组（24）','#444444'),(482,707,'系统 07 异常组（12）',C[0])]:
    txt((x+u)/2,375,s,19,'center',col)
    line(x,394,u,394,col)
def person(x,y,c,dash):
    style=(0,(2,1.6)) if dash else 'solid'
    half=np.array([(0,9),(6,11),(9,21),(15,32),(18,35),(16,38),(12,34),(6,21),(7,32),(5,46),(5,63),(7,66),(3,66),(2,55),(0,35)])
    coords=np.vstack([half,half[-2:0:-1]*[-1,1]])+[x,y]
    ax.add_patch(Polygon(coords,fc=c,ec='black',lw=.34,ls=style))
    ax.add_patch(Circle((x,y+5),3.7,fc=c,ec='black',lw=.34,ls=style))
for j in range(2):
    for n,x,c in [(12,23,C[20]),(6,500,C[19])]:
        for i in range(n): person(x+38.1*i+19*j,406+j*72,c,j and i<10 and n==12)
    person(768,406+j*72,'white',j)
    txt(810,443+j*65,['本次分析','参考资料 18'][j])
# c 分布比例
for k,(x,title,vals,keys,labels) in enumerate([
    (2,'状态判定（%）',[77.8,22.2],[15,16],['是','否']),
    (248,'阶段分布（%）',[47.2,30.6,8.3,13.9],[15,16,17,18],list('1234')),
    (495,'等级分布（%）',[2.8,25,36.1,36.1],[15,16,17,18],list('2345')),
    (741,'类型分布（%）',[55.6,44.4],[15,16],['甲','乙'])]):
    txt(x,666,title)
    box(x,684,225,172,ec='black')
    pie(x+73,770,59,vals,[C[t] for t in keys])
    for j,(idx,s) in enumerate(zip(keys,labels)):
        y=786+(j-len(keys)/2)*33
        box(x+141+(18 if k==1 else 0),y,30,30,C[idx])
        txt(x+178+(18 if k==1 else 0),y+15,s)
for x,y,s in [(72,798,'77.8'),(294,766,'47.2'),(342,792,'30.6'),(539,753,'25'),(559,800,'36.1'),(787,790,'55.6'),(838,749,'44.4')]:
    txt(x,y,s,20,'center','white')
for x,y,u,v,s in [(127,698,87,743,'22.2'),(286,700,337,735,'13.9'),(376,706,358,754,'8.3'),(545,695,563,728,'2.8'),(624,708,596,752,'36.1')]:
    line(x,y+12,u,v);txt(x,y,s,19,'center')
# d 各条件共享二维嵌入，沿折线路径抽样，叠加局部响应
def cloud(paths):
    result=[]
    for count,spread,points in paths:
        pts=np.array(points)
        lengths=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
        t=rng.uniform(0,lengths[-1],count)
        result.append(np.column_stack([np.interp(t,lengths,a) for a in pts.T])+np.clip(rng.normal(size=(count,2)),-2,2)*spread)
    return np.vstack(result)
xy=cloud([(550,4,[(49,257),(30,247),(18,215),(44,192),(55,154),(57,95),(51,69),(56,57)]),
 (500,9,[(50,255),(60,242),(61,192),(72,177),(57,105)]),
 (350,10,[(40,219),(90,162),(117,129),(94,125),(60,116)]),
 (460,5,[(92,261),(89,235),(121,215),(134,230),(113,185),(122,137),(143,125),(145,102),(116,116)]),
 (80,5,[(128,292),(144,314)]),
 (800,6,[(246,137),(266,105),(305,62),(301,30),(312,22),(326,42),(303,109),(314,179),(328,246)]),
 (540,8,[(243,140),(294,115),(320,207),(310,213),(331,235)]),
 (140,5,[(248,20),(271,42),(312,53)]),(120,5,[(241,240),(261,198)]),(78,4,[(282,308),(286,270)])])
X,Y=xy.T
effects=[[(46,252,-3,90),(306,25,3,48),(296,131,1.9,56),(255,211,1,19),(330,250,-1.5,9)],
 [(64,108,-3.4,62),(265,119,2.8,36),(305,193,1,30)],
 [(99,243,-1.7,19),(248,31,1.8,18),(269,104,1.1,26)],
 [(120,203,-3.2,23),(282,286,3.3,30),(293,120,1,28)],
 [(250,224,2.9,18),(143,310,-2.1,16),(290,121,1,20)],
 [(115,117,-3.3,40),(316,228,2.7,31),(300,158,1.8,31),(274,294,-1.4,12)]]
# 标签位置与响应峰的对应关系
notes=[
 [(1138,80,1337,78),(1276,66,1336,77),(1276,100,1336,81),(1215,126,1321,123),(1265,173,1316,143),(1286,219,1330,167),(1160,228,1101,229),(1150,257,1095,294),(1163,302,1094,307),(1154,351,1093,309)],
 [(1493,74,1490,145),(1540,104,1493,156),(1600,144,1688,160),(1459,190,1495,155),(1574,225,1499,159),(1493,255,1491,179),(1709,71,1692,159),(1740,114,1695,154),(1728,207,1692,165),(1677,247,1687,172)],
 [(1945,65,2064,78),(1987,90,2063,76),(1979,125,2067,85),(2117,64,2064,81),(2118,134,2066,83),(2054,154,2067,86),(1980,244,1944,248),(1970,278,1910,298)],
 [(1207,552,1160,654),(1276,582,1160,654),(1085,667,1164,666),(1238,640,1162,654),(1219,682,1167,662),(1107,717,1167,670),(1329,661,1320,742),(1255,715,1320,742),(1236,750,1320,745),(1267,778,1328,746)],
 [(1649,585,1680,671),(1721,619,1677,686),(1735,661,1676,687),(1607,638,1669,691),(1593,676,1669,692),(1594,732,1671,699),(1716,735,1675,700),(1494,692,1571,757),(1504,774,1573,770),(1710,775,1575,764)],
 [(2050,470,1934,555),(1940,508,1935,554),(2054,518,1943,551),(1868,547,1929,563),(2023,566,1931,563),(1970,615,1927,566),(2120,579,2112,612),(2082,622,2115,612),(2078,672,2129,686),(2070,717,2126,688)]]
for k in range(6):
    row,col=divmod(k,3)
    x=1038+388.5*col;y=52+403*row
    txt(x+176,y-24,'类别 '+str(k+1).zfill(2),20,'center')
    box(x,y,352.5,335,ec='#777777',lw=.95)
    if not col: txt(x-20,y+164,'嵌入维度 1',19,'center',rotation=90)
    if row: txt(x+176,y+352,'嵌入维度 2',19,'center')
    z=sum(a*np.exp(-((X-u)**2+(Y-v)**2)/(2*r*r)) for u,v,a,r in effects[k])
    z=z*rng.uniform(.34,1.12,len(z))+rng.normal(0,.36,len(z))
    z[np.abs(z)<.43]=0
    ax.scatter(x+X,y+Y,c=z,cmap=cm,vmin=-3.5,vmax=3.5,s=3.15,lw=0)
    for j,(tx,ty,u,v) in enumerate(notes[k]):
        delta=min(1,1/max(abs(u-tx)/35,abs(v-ty)/12))
        line(tx+(u-tx)*delta,ty+(v-ty)*delta,u,v)
        txt(tx,ty,'指标 '+str(10*k+j+1).zfill(2),18,'center',C[0] if u>x+180 else 'black',style='italic')
cb=fig.add_axes([1074/W,1-855/H,1021/W,20/H])
fig.colorbar(matplotlib.cm.ScalarMappable(norm=plt.Normalize(-3.5,3.5),cmap=cm),cax=cb,orientation='horizontal',ticks=np.arange(-3,4))
cb.tick_params(labelsize=10,length=2.4,pad=5)
score=r'$-\log_{10}[P]\times\mathrm{sign}(\log_2[R])$'
txt(1584,916,score,22,'center')
# e 簇中心、分支与标签
groups=[
 (220,6,[(461,1133),(478,1177),(460,1169)]),(355,5,[(198,1016),(195,1046),(210,1081),(203,1041)]),
 (335,7,[(430,1026),(432,1072),(453,1050),(461,1068)]),(76,3,[(227,1159),(237,1172),(237,1196)]),
 (83,4,[(410,1137),(393,1178)]),(180,5,[(186,1132),(163,1154),(175,1179),(194,1188)]),
 (425,7,[(241,1074),(289,1057),(282,1082),(257,1080),(267,1104)]),
 (277,5,[(456,988),(444,1001),(471,1006),(466,1046)]),(67,4,[(277,1223),(295,1245)]),
 (70,4,[(437,1193),(425,1238)]),(94,3,[(393,979),(418,1009)]),
 (149,6,[(265,1118),(260,1160),(284,1169)]),(128,5,[(418,1056),(394,1091)]),
 (272,8,[(201,1083),(202,1134),(224,1105)]),(178,6,[(455,1076),(451,1111),(463,1129)])]
centers=[(479,1155),(209,1039),(445,1044),(244,1176),(403,1155),(185,1158),(290,1034),(471,1002),(305,1219),(437,1216),(419,985),(286,1146),(401,1080),(220,1110),(473,1103)]
import matplotlib.patheffects as pe
for i,g in enumerate(groups):
    px,py=cloud([g]).T
    ax.scatter(px,py,s=6.8,fc=C[i],ec='white',lw=.28,alpha=.68)
    txt(*centers[i],str(i),20,'center',path_effects=[pe.withStroke(linewidth=1.2,foreground='white')])
line(141,1262,141,1234);line(141,1262,177,1262)
txt(177,1283,'嵌入维度 1',18,'center')
txt(122,1231,'嵌入维度 2',18,'center',rotation=90)
# f 一致的簇色与分组说明
descriptions=[
 ('调节通道间的信号传输与反馈强度','降低输出端出现异常中断的频率'),
 ('通过相邻节点传递局部信号','依靠接口之间的连接维持不同单元的同步运行'),
 ('对输入序列进行分段处理与重新拼接','将复杂对象逐步分解为基础单元'),
 ('输出特征编码','转换信号格式'),
 ('促进系统在连续运行过程中的状态转换','解除附加标记'),
 ('调节基础单元的拆分速率','抑制复合信号的持续合成'),
 ('组装末端组件','调节中间产物的转化与利用'),
 ('提高调节模块的运行效率','维持内部能量供应'),
 ('响应来自外部协作单元的扰动','减弱由中间节点触发的信号传递'),
 ('提高基于模板生成记录的速率','降低基于模板生成记录的速率'),
 ('限制基于模板生成新记录的过程','降低第二类执行模块对记录生成过程的影响'),
 ('调节异常单元的退出过程','响应内部资源不足造成的压力'),
 ('重建受损片段并补全缺失记录','传递由识别模块触发的响应信号'),
 ('组装末端组件','调整末端组件的排列方式'),
 ('处理输入序列','整理并重排存储结构')]
for i,(a,b) in enumerate(descriptions):
    x=766 if i<8 else 1519
    y=(996+107.65*i) if i<8 else (996+108.2*(i-8))
    ax.add_patch(FancyBboxPatch((x,y),648,101,boxstyle="round,pad=0,rounding_size=2",ec=C[i],fc='none',lw=.7))
    ax.add_patch(Circle((x-39,y+50),8.5,fc=C[i],alpha=.55))
    for j,s in enumerate(['簇群 '+str(i),a,b,'、'.join('指标 %03d'%(i*5+n+1) for n in range(5))]):
        txt(x+15,y+12+j*25,s,19,style='italic' if j==3 else 'normal')
# g 以零为中心展现各组的带符号均值
data=[{14:1.12,13:-1.65,12:.49,11:-.21,10:.22,7:1.62,5:-1.72,4:.24,2:1.65,1:-.34},
{14:.68,13:-1,12:1.61,11:-.21,6:-.24,2:1.06,1:-1.8},
{11:-.09,10:1.64,3:-1.61},{11:-1.77,9:1.84},{8:-1.69,4:1.67},{14:1.67,13:-.31,11:-.33,6:-1.75,2:.31,0:1.71}]
line(76,1395,76,1763)
txt(13,1579,'簇群',20,'center',rotation=90)
for i in range(15):
    y=1751-24.56*i
    line(66,y,76,y);txt(54,y,str(i),19,'right')
for k,vals in enumerate(data):
    x=115+96.8*k
    txt(x,1370,'类 %02d'%(k+1),19,'center')
    line(x,1396,x,1763,lw=1.1,ls=':')
    line(x-22.6,1763,x+22.6,1763)
    for n in [-2,0,2]:
        line(x+n*11.3,1763,x+n*11.3,1773)
        if n: txt(x+n*11.3,1792,str(n),19,'center')
    for i,value in vals.items():
        sign=np.sign(value)
        y=1751-24.56*i
        box(x+sign,y-8.8,value*11.3-sign,17.6,np.array(to_rgb(C[i]))*.73+.15)
        if abs(value)>.25 or i==11 or (k==1 and i==6):txt(x+value*11.3+sign*8,y+4,'*',22,'center')
txt(356,1825,'均值 ['+score+']',21,'center')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.01,facecolor="#FFFFFF")
plt.close(fig)

