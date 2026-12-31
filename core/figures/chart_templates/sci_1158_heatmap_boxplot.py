# -*- coding: utf-8 -*-
"""多工况指标对照。根据参考图估读趋势与分布，模拟重复观测。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap as Map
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
rng=np.random.default_rng(8689)
W,H=2111,2712
fig=plt.figure(figsize=(W/150,H/150))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')
base=['#0500ff','#b80000','#91b7ff','#535353','#ffaeab','#cd829e','#76738e','#f8759f','#fa9aab','#ffcfb9','#dff3ba','#afe1c7','#cbd1ed']
custom=os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")
pal=list(get_palette("auto")) if custom else base
blue,red,*cols=[pal[i%len(pal)] for i in range(len(base))]
def cmap(*cs):
    name=os.getenv('NMA_FIG_CMAP','').strip()
    return plt.get_cmap(name) if name else Map.from_list('scale',cs)
heat=cmap('#233f92','#faf8fa','#900000')
pink=cmap('#5350a8','#fcf8fc','#ed304b')
distance=cmap('#79c822','#fbef26','#f03a18')
prob=cmap('#3200ff','#a900ce','#db006a','#ff0000')
dens=cmap('#7af9ff','#0038ff','#1700cc','#d00000','#ff8200','#ffff00','#22da18')
def t(x,y,s,size=20,a='center',r=0,b=False):
    ax.text(x,y,str(s),fontsize=size*.48,ha=a,va='center',rotation=r,fontweight='bold' if b else 'normal',color='black',linespacing=1.12)
def line(xs,ys,c='k',w=1.3,**kw):
    ax.plot(xs,ys,color=c,lw=w*.48,solid_capstyle='butt',**kw)
def box(x,y,w,h,c='none',edge='k'):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=edge,lw=.55,zorder=2))
def dot(x,y,c='k',d=10,open_=False,alpha=1,marker='o'):
    ax.scatter(x,y,s=(d*.48)**2,facecolors='none' if open_ else c,edgecolors=c,lw=1.05 if open_ else .5,alpha=alpha,zorder=3,marker=marker)
def mesh(x,y,w,h,z,cm,v=1):
    ax.pcolormesh(np.linspace(x,x+w,z.shape[1]+1),np.linspace(y,y+h,z.shape[0]+1),z,cmap=cm,vmin=-v,vmax=v,shading='flat',snap=True)
def scale(x,y,w,h,cm):
    z=np.linspace(-1,1,180)[None,:]
    mesh(x,y,w,h,z if w>h else z.T[::-1],cm)
def axes(x,y,X,Y,xt,yt):
    line([x,x,X],[y,Y,Y])
    for u,s in xt:
        line([u,u],[Y,Y+11]); t(u,Y+27,s)
    for v,s in yt:
        line([x-11,x],[v,v]); t(x-19,v,s,20,'right')
def error(x,y,e,horizontal=False):
    if horizontal:
        line([x-e,x+e],[y,y],w=2.5)
        for u in (x-e,x,x+e): line([u,u],[y-8,y+8],w=2.5)
    else:
        line([x,x],[y-e,y+e],w=2)
        for v in (y-e,y,y+e): line([x-8,x+8],[v,v],w=2)
        line([x-16,x+16],[y,y],w=2)
for label,(x,y) in zip('abcdefghijklmn',[(19,12),(20,484),(603,12),(1376,12),(20,1066),(17,1548),(593,1128),(552,1549),(1457,1127),(1332,1548),(19,2163),(558,2163),(1010,2163),(1466,2163)]):
    t(x,y,label,32,b=True)
# a
for j,(x,vals,groups) in enumerate([(103,['0','0.2','0.4','0.6'],[[141,101,137,141],[305,318,304,317],[308,286,300,301]]),(381,['0','0.05','0.10','0.15','0.20'],[[136,153,185,234],[333,344,322,337],[332,344,331,341]])]):
    axes(x,80,x+162,360,[],zip(np.linspace(360,80,len(vals)),vals))
    t(x-73,219,f'指标 {j+1} 含量（毫摩尔／毫克）',20,r=90)
    for i,ys in enumerate(groups):
        u=x+32+48*i
        line([u,u],[360,371]);t(u,401,['对照\n组','处理\n1天','处理\n2天'][i],19)
        error(u,np.mean(ys),np.std(ys)/1.73)
        dot(u+np.array(([-12,0,0,12] if not j else [0]*4) if not i else [-12,-12 if i==1 else 0,12 if i==1 else 0,12]),ys,'k',9 if i else 8,bool(i),marker='^' if i==2 else 'o')
        if i:t(u,[266,265,294,303][j*2+i-1],'**' if j else '***',24)
# b
t(63,486,'样本量 = 17,558 个观测点',20,'left');t(63,510,'相关系数 = 0.33',20,'left')
t(266,529,'指标集合一');t(489,756,'指标集合二',r=270)
box(60,549,407,408);line([268,268],[549,957],'grey');line([60,467],[750,750],'grey')
for p,s in [(97,'−1'),(428,'1')]:t(p,975,s)
for p,s in [(583,'1'),(920,'−1')]:t(45,p,s)
for x,y,r in [(262,998,0),(10,754,90)]:t(x,y,'变化倍数对数（处理2天与对照组）',19,r=r)
z=rng.normal(size=(17558,2))
q=np.sum(z*z,axis=1)
x=268+z[:,0]*24;y=744+(z[:,1]-.33*z[:,0])*12
x[:480]=rng.normal(253,55,480);y[:480]=np.clip(rng.normal(753,31,480)-.21*(x[:480]-253),580,810);q[:480]=19
order=np.argsort(-q)
ax.scatter(x[order],y[order],c=dens(np.minimum(1,np.sqrt(q[order])/4)),marker='s',s=5,lw=0,alpha=.53,zorder=3)
scale(317,897,98,20,dens);t(366,881,'密度');t(304,907,0);t(427,907,1)
# c
traces=np.array([[146,154,151,149,144,149,144,123,115,106,94],[277,254,256,270,270,282,284,315,299,319,325],[446,443,460,485,444,419,429,417,486,454,481],[589,600,589,577,629,629,627,617,652,638,636],[752,735,749,757,753,737,751,747,799,785,811],[890,969,965,953,977,928,934,940,927,913,912]])
bounds=[56,465,600,733,852,951,1007]
counts=[1220,407,396,358,298,169]
for x in [627,1000]:
    for a,b,s in [(0,111,'对照组'),(116,224,'处理1天'),(229,313,'处理2天')]:
        t(x+(a+b)/2,23,s);line([x+a,x+b],[42,42],w=1.8)
    t(x-21,1023,'聚类')
for i,row in enumerate(traces):
    y=bounds[i];h=bounds[i+1]-y;v=57+i*160
    for a,b,l in [(597,y,h-3),(970,v,151)]:
        box(a,b,18,l,cols[i+5],'none');t(a+9,b+l/2,i+1)
    zz=(row.mean()-row)/row.std()
    data=zz*.72+rng.normal(0,.55,(int(h),11))
    mesh(627,y,315,h,data,pink,3);box(627,y,315,h)
    box(1000,v,314,150)
    xx=np.linspace(1000,1314,11)
    for p in xx[1:-1]:line([p,p],[v+1,v+149],'#dddddd',.65)
    for k in np.linspace(0,1,min(counts[i],490)):
        line(xx,np.clip(row+rng.normal(0,16-12*k,11),v+2,v+148),distance(k**.55),.53)
    line(xx,row,cols[5+i],2.8)
    t(1006,v+14,f'{counts[i]:,} 个测点',19,'left')
for x,cm,s,l in [(838,pink,'信号强度\n标准分','−3'),(1218,distance,'距聚类\n中心距离','0')]:
    t(x+37,1045,s,19);scale(x,1072,74,19,cm);box(x,1072,74,19);t(x-8,1081,l,19,'right');t(x+82,1081,'+3' if l=='−3' else '3',19,'left')
# d
for j,(x,y,X,us,ds,ps) in enumerate([(1659,48,1921,[1909,1758,1688,1678,1678,1674,1671,1671,1671],[19,13,8,7,7,6,4,4,4],[.95,0,1,0,0,.1,.31,.1,.1]),(1626,598,1916,[1903,1828,1771,1696,1685,1662,1656,1650,1639],[19,17,15,11,10,8,8,7,4],[0,0,0,0,0,.29,0,0,1])]):
    box(x,y,X-x,436);t((x+X)/2,y-16,['系统运行过程','系统组成单元'][j]);t((x+X)/2,y+492,'富集因子')
    for k,u in enumerate([1633,1690,1748,1805,1862] if j else [1667,1737,1807,1877]):
        line([u,u],[y+436,y+444]);t(u,y+460,2+k*(2-j))
    names=['信号分离过程\n调控指标','结构组织指标','复合信号转换过程\n正调控指标','信号转换过程\n调控指标','复合信号转换过程\n调控指标','模板引导传输指标','大型单元运行过程\n调控指标','信号生成指标','模板引导\n传输过程指标'] if not j else ['分离组合单元','核心节点','核心模块','内部介质','载体模块','结构材料','加速组合单元','内部复合\n功能单元','支撑结构']
    for i,(u,d,p,name) in enumerate(zip(us,ds,ps,names)):
        v=y+28+i*47.35
        dot(u,v,prob(float(p)),d);line([x-8,x],[v,v]);t(x-19,v,name,19,'right')
    a=X+34;t(a-10,y+92-j*11,'富集因子',20,'left')
    for k in range(3+j):
        v=y+121-j*12+k*23;dot(a,v,'k',11+3*k);t(a+18,v,k+3 if j else 4+k*2,19,'left')
    v=y+230+j*12;t(a-10,v-23,'校正后概率值',19,'left');scale(a-12,v,24,118,prob)
    for k,num in enumerate(['2.0','1.5','1.0','5.0'] if j else ['4.3','3.2','2.1','1.1','2.0']):
        ex=(-12 if k<3 else -13) if j else (-23 if k<4 else -37)
        t(a+19,v+2+29*k,num+' × 10$^{'+str(ex)+'}$',20,'left')
# e, j, k, n
def tree(xs,y,height):
    if len(xs)==1:return xs[0],y
    m=len(xs)//2
    a,b=tree(xs[:m],y,height*.74);c,d=tree(xs[m:],y,height*.74)
    line([a,a,c,c],[b,y-height,y-height,d],w=1.5)
    return (a+c)/2,y-height
def matrix(x,y,w,h,n,m,split,f,lim,depth):
    profiles=np.r_[-np.ones(split),np.ones(n-split)]
    z=profiles*np.where(np.arange(m)[:,None]<m*f,1,-1)
    z=z*rng.uniform(.2,1.25,(m,1))+rng.normal(0,.53,(m,n))
    if n==20:z[:,4:]*=.5
    if n==9:
        z = rng.normal(0,.22,(m,n))
        z[:8] += [1.8,.45,.5,.35,-.5,-.3,-.45,-.45,-.45]
        z[8:20] += [-.8,-.4,-.53,-.81,1.05,.37,.56,.63,.66]
        z[20:] += [-1.95,.05,-.06,-.3,.63,.34,.37,.41,.42]
    if n==10:
        z *= .78
        z[:,1:4] *= .8
    if n==20:
        z[:,4:] += rng.normal(0,.34,(m,n-4))
    mesh(x,y,w,h,z,heat,lim+.22)
    xs=x+(np.arange(n)+.5)*w/n
    a,b=tree(xs[:split],y,depth*.35);c,d=tree(xs[split:],y,depth*.32)
    line([a,a,c,c],[b,y-depth,y-depth,d],w=1.5)
    u=x+w+8;L=.7*h
    scale(u,y,16,L,heat)
    for i in range(-lim,lim+1):
        v=y+L*(.5-i/(2*lim+.44));line([u+16,u+24],[v,v]);t(u+32,v,i,19,'left')
    t(u+8,y+L+43,'标准分',20,r=90)
    t(x-20,y+h/2,'事件指标',20,r=90)
    return xs
def groups(y,labels):
    for a,b,s in labels:
        line([a,b],[y,y],w=2);t((a+b)/2,y+20,s)
matrix(104,1146,366,314,8,220,4,.79,2,76)
groups(1467,[(135,281,'对照组'),(321,466,'处理2天')]);t(287,1515,'系统一 · 工况一')
xs=matrix(1425,1652,455,390,20,185,4,.74,3,96)
groups(2055,[(1430,1509,'对照'),(1521,1596,'处理')])
for x,k in zip(xs[8:],(1,1,1,2,1,2,3,3,3,2,3,2)):t(x,2077,'+组'+str(k),18,r=90)
groups(2110,[(1604,1876,'处理组')])
matrix(76,2303,386,332,10,107,5,.38,2,81);groups(2645,[(93,260,'基准组'),(293,460,'方案一')])
matrix(1493,2286,403,345,9,35,4,1,2,84);groups(2638,[(1520,1666,'对照组'),(1691,1890,'方案二')])
for x in [111,635,1094,1540]:t(x,2181,'系统一' if x<1000 else '系统二')
# g: 以高斯峰合成各通道的信号条带
gray=cmap('black','white')
for j,(y,h) in enumerate([(1197,63),(1265,64),(1335,33)]):
    Y,X=np.mgrid[:h,:521]
    z=rng.normal(.39 if j==1 else .25,.024,X.shape)
    for i in range(16):
        for k in range(2 if j<2 else 1):
            center=([18,43] if j==0 else [24,37] if j==1 else [21])[k]
            amp=([.7,.6,1.15,1.12,.7,.74,1.12,1.1,1,.95,1,.9,.9,.72,.5,.5] if not k else [.9,.9,.11,.13,.9,.9,.08,.1,1,1,.6,.6,1,1,1,1])[i] if not j else rng.uniform(.62,1.25)
            z-=amp*np.exp(-((X-i*32.5-15)/11)**8-((Y-center-(i/6 if not j else -i/7)-rng.uniform(-1,1))/(2.3 if j<2 else 3.2))**2)
    mesh(666,y,521,h,z,gray);box(666,y,521,h)
    t(1238,y+h/2,'指标0'+str(j+1),20,'left')
    if j<2:
        line([1228,1228],[y+6,y+h-3],w=2)
        t(1206,y+32,'长\n短',18)
for i in range(8):
    u=701+65*i;t(u,1175,'甲乙'[i%2]);line([u-27,u+27],[1190,1190],w=2)
t(626,1169,'规格\n（单位）',18)
for y,s in zip([1211,1234,1286,1319,1357],[300,200,200,100,100]):
    t(628,y,s);line([655,666],[y,y])
groups(1377,[(673+130*i,791+130*i,str(n)+'小时') for i,n in enumerate([24,24,48,72])])
for a,b,s in [(678,794,'方案一\n处理'),(807,1189,'恢复阶段')]:
    ax.arrow(a,1414,b-a,0,width=1.6,head_length=14,head_width=11,length_includes_head=True,color='k')
    t((a+b)/2,1444,s)
# i, m
for j,(x,y,X,Y,xt,yt,clouds) in enumerate([(1554,1148,1829,1363,range(-20,11,5),[5,0,-5],[[1594,1214,1587,1246,1599,1243,1589,1256],[1788,1204,1795,1188,1801,1192,1797,1173],[1756,1233,1757,1249,1747,1282,1749,1328],[1734,1313,1734,1329,1758,1323,1742,1304],[1742,1279,1750,1291,1755,1306,1754,1340]]),(1083,2337,1431,2631,range(-15,6,5),[4,2,0,-2,-4],[[1128,2596,1243,2436,1258,2412,1290,2380],[1352,2426,1363,2462,1379,2479,1384,2490,1393,2501]])]):
    axes(x,y,X,Y,zip(np.linspace(x+18+8*j,X-26-4*j,len(xt)),xt),zip(np.linspace(y+49-39*j,Y-31-25*j,len(yt)),yt))
    t((x+X)/2,Y+63,'主成分1（'+['41','59.9'][j]+'% 方差）')
    t(x-67,(y+Y)/2,'主成分2（'+['7.3','12.2'][j]+'% 方差）',r=90)
    for i,points in enumerate(clouds):
        c=cols[[1,3][i] if j else i];dot(points[::2],points[1::2],c,16+6*j,alpha=.65)
        a,v=(1198,2290+27*i) if j else (1870,1221+22*i)
        dot(a,v,c,18+6*j,alpha=.68);t(a+23,v,(['对照组','方案二'] if j else ['对照组','处理组','处理＋组1','处理＋组2','处理＋组3'])[i],19,'left')
# f, h
sets=[[[445,445,464],[389,395,418],[218,234,239],[206,236,238],[141,158,160],[318,320,338,333],[327,335,336,360],[341,357,360,364],[333,358,379,378],[319,332,335,341],[265,292,294,308],[311,337,355,361],[317,324,327,344],[319,319,321,335]],[[766,770,765],[757,750,762],[771,777,770],[777,786,777],[771,774,771],[836,850,835],[783,796,775],[822,822,818]],[[1094,1125,1132],[1094,1116,1140],[1091,1109,1115],[1060,1105,1115],[1157,1193,1215],[1059,1095,1126],[1126,1161,1163],[1089,1086,1099]]]
dot(894,1582,blue);t(909,1582,'方案一',20,'left')
for j,(x,X,u,xt,stars) in enumerate([(131,484,272,[.25,.5,1,2,4,8],[2,2,2,1,3,2,2,3,2,3,1,2,2,2]),(643,858,687,[.5,1,2,4,8],[2,2,2,2,3,2,1,3]),(1009,1224,1224,[.5,.7,'1.0'],[2,1,2,1,0,1,1,3])]):
    ys=np.linspace(1637 if not j else 1656,2006 if not j else 1993,len(sets[j]))
    axes(x,1614,X,2025,zip(np.linspace(x,X-37*(j==1),len(xt)),xt),[])
    t(u,1601,'对照组' if not j else '基准组')
    dot([u]*34,np.linspace(1622,2018,34),'k',3 if not j else 4)
    t((x+X)/2,2094,['相对对照组的长短比','指标01相对基准组\n长短比','指标02相对基准组\n长短比'][j],19)
    for i,(v,pts,n) in enumerate(zip(ys,sets[j],stars)):
        t(x-20,v,('指标' if not j else '工况')+f'{i+1:02}',19,'right')
        line([x-12,x],[v,v]);error(np.mean(pts),v,np.std(pts)*.75,True)
        dot(pts,v+np.array(([0,-4,4,0][:len(pts)] if not j else [-11,0,11])),blue if j else red,10 if j else 12,not j)
        if n:t(max(pts)+13,v+2,'*'*n,21,'left')
# l
axes(640,2344,900,2635,[(700,'指标01'),(838,'指标02')],zip(np.linspace(2635,2344,6),['0','0.5','1.0','1.5','2.0','2.5']))
t(565,2490,'长短比',r=90)
for i,c in enumerate(['k',blue]):
    dot(699,2314+29*i,c,12);t(718,2314+29*i,['基准组','方案一'][i],20,'left')
for x,ys in zip([674,726,812,864],[[2598,2602,2611,2614],[2463,2500,2516,2554],[2378,2397,2400,2455,2484],[2522,2527,2534]]):
    error(x,np.mean(ys),np.std(ys)/2);dot([x]*len(ys),ys,'k' if x in [674,812] else blue,12)
    if x in [726,864]:t(x,min(ys)-15,'*',22)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.02,facecolor="#FFFFFF")
plt.close(fig)

