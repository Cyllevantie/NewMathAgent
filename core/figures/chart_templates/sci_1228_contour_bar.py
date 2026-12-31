"""通用信号分布与组间比较。数据为示意图估读值。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mp
import numpy as np
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
fig=plt.figure(figsize=(2164/180,2125/180))
ax=fig.add_axes([0,0,1,1],xlim=(0,2164),ylim=(2125,0))
ax.axis("off")
rng=np.random.default_rng(8762)
pal=get_palette("auto") if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS") else None
def color(i,c):
    return pal[i%len(pal)] if pal is not None else c
blue,green,orange,red,gray,light,edge,ink=[color(i,c) for i,c in enumerate(
    ['#9bbcdc','#75b573','#f6b465','#f34e13','#a7a7a7','#c0cfd8','#679aaf','#171313'])]
def t(x,y,s,size=24,ha='center',c='black',r=0,b=False):
    ax.text(x,y,s,fontsize=size*.4,ha=ha,va='center',color=c,rotation=r,weight='bold' if b else 'normal',zorder=10)
def l(x,y,X,Y,c=ink,w=1.6,d='-'):
    ax.plot([x,X],[y,Y],color=c,lw=w*.4,ls=d,solid_capstyle='butt',zorder=2)
def arrow(x,y,X,Y,c=ink):
    ax.add_patch(mp.FancyArrowPatch((x,y),(X,Y),arrowstyle='simple,head_width=5,head_length=6,tail_width=.9',color=c,lw=0,shrinkA=0,shrinkB=0,zorder=3))
def rect(x,y,w,h,f='none',ec=ink,lw=1.4,r=0,d='-',z=2):
    ax.add_patch(mp.FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',fc=f,ec=ec,lw=lw*.4,ls=d,zorder=z))
def oval(x,y,w,h,f,ec='none',a=0,lw=1):
    ax.add_patch(mp.Ellipse((x,y),w,h,angle=a,fc=f,ec=ec,lw=lw*.4,zorder=3))
def poly(p,f,ec='none'):
    ax.add_patch(mp.Polygon(p,fc=f,ec=ec,lw=.5,zorder=3))
def block(x,y,parts):
    for w,c,s in parts:
        rect(x,y,w,40,c)
        t(x+w/2,y+19,s,22)
        x+=w
for a,x,y in zip('abcdefg',[0,740,1620,740,0,0,740],[12,14,12,650,802,1503,1174]):
    t(x,y,a,34,'left',b=True)
# 分区示意
def module(x,y,k=1,vert=False):
    def xy(u,v):
        return (x+v*k,y-u*k) if vert else (x+u*k,y+v*k)
    p=matplotlib.path.Path
    pts=[(-66,-4),(-48,-84),(75,-58),(73,1),(72,41),(32,68),(-25,51),(-85,86),(-127,5),(-66,-4)]
    for off,fc in [(6,'#c4cfd4'),(0,'#dee6e8' if vert else '#dce1ef')]:
        ax.add_patch(mp.PathPatch(p([(a,b+off*k) for a,b in (xy(*q) for q in pts)],[1]+[4]*9),fc=fc,ec=edge if not off else 'none',lw=.4,zorder=1.5))
    pts=[(-55,17),(-10,17),(-10,-25),(-1,-25),(-1,10),(38,10)]
    for u,v in zip(pts,pts[1:]):
        l(*xy(*u),*xy(*v),'#89adad',3*k)
    for j in range(-16,6,5):l(*xy(-10,j),*xy(-1,j),'#89adad',1.6*k)
rect(25,5,640,238,'none','#e4e4e4',4,88)
t(195,42,'(3) 组合模块');t(515,42,'(4) 关联模块')
oval(118,111,59,42,'#fbd8da','#f7a19d')
ax.add_patch(mp.Arc((165,118),90,70,theta1=50,theta2=155,ec=edge,lw=.8))
for x,y in [(209,168),(517,178),(285,351)]:module(x,y,1.1 if y>300 else 1)
for x,w,c in [(452,37,light),(489,72,green),(561,31,blue),(592,37,light)]:rect(x,63,w,20,c)
for x,y in [(451,83),(631,68)]:oval(x,y,15,15,orange)
ax.add_patch(mp.PathPatch(matplotlib.path.Path([(450,90),(465,161),(578,29),(589,127),(585,140),(580,145),(579,147)],[1]+[4]*6),fc='none',ec=edge,lw=.8))
l(65,240,220,309,'#bfc3c6',4,'--');l(593,243,304,302,'#bfc3c6',4,'--')
t(201,343,'(1)　模块一')
for pts in [[(214,393),(265,393),(196,503),(136,503)],[(277,408),(344,408),(470,503),(400,503)]]:
    ax.add_patch(mp.Polygon(pts,fc='#ecebec',ec='none',zorder=1))
l(143,390,665,390,'#bfc3c6',11)
block(275,370,[(258,light,'区域甲')])
poly([(266,455),(280,420),(293,455)],red);t(296,480,'标记位置')
block(136,503,[(61,light,'左'),(140,green,'区段乙'),(61,blue,'丙'),(72,light,'右')])
for x in [197,398]:
    l(x,545,x,586,'#bcc1c4',2,'--');arrow(x,565,x+(50 if x<300 else -50),565,'#bcc1c4')
t(300,565,'区间一');arrow(191,613,193,696);t(331,650,'区段组合')
l(523,488,582,527,ink,2,'--');arrow(576,523,593,534)
l(548,490,576,507,red,3);l(562,499,583,463,red,3)
t(639,452,'(2)');t(639,481,'限制项');t(595,555,'其他分支');t(595,586,'（如分支二）')
l(0,730,665,730,'#bfc3c6',11)
block(50,710,[(143,green,'区段乙'),(65,blue,'丙'),(257,light,'区域甲')])
# 组合图例与序列
t(820,131,'信号甲',c='#009ce6');t(873,131,'+');t(967,131,'信号乙组合',c=red);t(1090,131,'标记',c='#9c00ed')
for start,end,col,w in [(0,360,ink,5),(242,360,red,15),(4,36,'#9b00df',15),(205,224,'#009de8',15)]:
    ax.add_patch(mp.Arc((920,241),116,120,theta1=start,theta2=end,ec=col,lw=w*.4,zorder=w/5))
def rod(x,y,X,Y,dot=True,k=1):
    for i in [-5*k,5*k]:
        l(x+i,y,X+i,Y,ink,6*k)
        l(x+i+.24*(X-x),y+.24*(Y-y),x+i+.76*(X-x),y+.76*(Y-y),'#51dc70',6*k)
    if dot:
        for u,v in [(x,y),(X,Y)]:oval(u,v,16*k,16*k,orange,'#fada9a')
rod(1077,173,1145,285);t(1170,201,'组件')
l(1310,58,1310,248);l(1310,248,1536,248)
for x,k in [(1363,1),(1456,.82)]:
    for f,s in [('#add6ff',1),('#e8edf3',.75),('#add6ff',.47)]:
        a=np.linspace(0,2*np.pi,100)
        poly(np.c_[x+s*(32*np.cos(a)-23*np.sin(a)+4*np.cos(2*a)),168+62*k*s*np.sin(a)],f)
for u,v in zip([(1396,235),(1445,97),(1499,97),(1499,235)],[(1445,97),(1499,97),(1499,235),(1396,235)]):l(*u,*v)
t(1347,100,'甲');t(1496,78,'区域乙');t(1420,277,'信号一');t(1283,165,'信号二',r=90)
arrow(906,423,1485,423);t(856,477,'序号')
for x,h,Y,X,s in [(906,939,353,1058,'节点一'),(1011,1042,492,1161,'节点二'),(1287,1317,357,1436,'分布统计')]:
    oval(x,423,20,20,'black');l(x,423,h,Y,ink,2.3);l(h,Y,X,Y,ink,2.3)
    t((h+X)/2,Y+(30 if Y>400 else -24),s)
for x,s in [(904,'1'),(1010,'2'),(1287,'3')]:t(x,476,s)
# 三组柱状统计
def axes(x,X,y,Y,vals,s):
    l(x,y,x,Y);l(x,Y,X,Y)
    for v in vals:
        j=Y-(Y-y)*v/vals[-1]
        l(x,j,x+9,j);t(x-12,j,str(v),24,'right')
    t(x-(88 if x>1000 else 69),(y+Y)/2,s,23,r=90)
def bar(x,Y,ys,fc,ec,m,jitter):
    mid=np.mean(ys)
    rect(x-20,mid,40,Y-mid,fc,ec,1.6)
    a=np.std(ys,ddof=1)
    l(x,mid-a,x,mid+a,ec,1)
    for h in (mid-a,mid+a):l(x-10,h,x+10,h,ec,1)
    ax.scatter(x+np.array(jitter),ys,s=14 if m=='o' else 10,marker=m,facecolors='white',edgecolors=ec,linewidths=.55,zorder=5)
def bracket(x,X,y,Y,Z,s,tx=None):
    l(x,Y,x,y);l(x,y,X,y);l(X,y,X,Z);t(tx or (x+X)/2,y-18,s,23)
axes(1825,2149,99,398,[0,2,4,6],'相对变化倍数\n（以组一为基准）')
for x,ys,fc,ec in [(1865,[396,395,396],'white','#545454'),(1946,[353,340,351],light,'#0084d6'),(2027,[294,288,294],gray,'#555555'),(2109,[171,115,128],'#f6bf88','#f69800')]:
    bar(x,398,ys,fc,ec,'D',[-13,0,13] if x in [1865,2027] else ([-7,0,6] if x==1946 else [0]*3))
l(1839,249,2033,249);bracket(1947,2109,68,248,94,'$P$ < 0.0001',2059)
for y,s,vs in [(422,'组件一','---+'),(457,'组件二','+++-'),(490,'组合方式',['-','-','甲','乙']),(522,'信号类别',['类别一','','类别二',''])]:
    t(1812,y,s,23,'right')
    for x,v in zip([1865,1947,2027,2109],vs):t(x,y,v,22)
l(1904,506,2145,506,gray)
for Y,top,vals,s in [(1243,873,[0,20,40,60],'信号占比 (%)'),(1954,1583,[0,50,100],'剩余信号占比 (%)')]:
    e=Y==1243
    axes(191,638,top,Y,vals,s)
    for i,x in enumerate([254,360,466,572]):
        for j in range(2):
            ys=([[1242]*3,[1179,1188,1186],[1238,1236,1237],[908,939,962],[1231,1226,1227],[951,969,952],[1235,1230,1235],[1113,1139,1148]] if e else [[1954]*3,[1953]*3,[1954]*3,[1952]*3,[1954]*3,[1585,1584,1584],[1954]*3,[1865,1874,1869]])[2*i+j]
            fc=(orange if i==1 and j else 'white') if e else (color(6,'#8a8a8a') if j else '#efefef')
            ec='#f78b00' if e else '#242424'
            bar(x+23*(2*j-1),Y,ys,fc,ec,'o' if j else 'D',[0]*3 if e and j and i in [1,3] else [-16,0,16] if not j or not e else [-8,0,8])
        t(x,Y+22,['组一','组一','组二','组一'][i])
        for j in [-22,22]:
            t(x+j,Y+49,'+' if i==1 else '-')
            t(x+j,Y+82,'-' if i==1 else '+')
            t(x+j+(13 if i==3 and j>0 else 0),Y+115,'甲' if j<0 else '乙' if i<3 else '乙丙')
    for i,s in enumerate(['组件一','组件二','信号类别']):t(191,Y+49+33*i,s,23,'right')
    for x,w,s in [(355,76,'组合一'),(596,104,'双组组合')]:
        l(x-w/2,Y+142,x+w/2,Y+142,gray,2);t(x,Y+162,s,22)
for x,m,s in [(199,'D','类别甲'),(305,'o','类别乙')]:
    ax.scatter([x],[804],s=19,marker=m,fc='white',ec='#f78b00',lw=.5);t(x+17,804,s,23,'left')
for j,f in enumerate(['#efefef',color(6,'#8a8a8a')]):
    rect(566,1708+32*j,24,13,f);t(602,1714+32*j,['类别甲','类别乙'][j],22,'left')
bracket(276,373,888,1171,900,'$P$ < 0.0001',313)
bracket(394,490,888,900,927,'$P$ = 0.475')
bracket(384,600,853,896,1067,'$P$ < 0.0001')
bracket(282,372,1534,1868,1559,'$P$ = 0.9975')
bracket(399,594,1534,1559,1639,'$P$ < 0.0001')
bracket(382,487,1565,1868,1576,'$P$ < 0.0001',469)
# 五组密度分布
levels=[.03,.05,.08,.12,.18,.26,.36,.48,.60,.72,.82,.91,1.01]
colors=['#85bfff','#e7ecf1','#dde7f1','#d6e3f0','#c8dff5','#badbfa','#add7fc','#9bccff','#ecf2fc','#c1defb','#96c9fc','#acd7ff']
if os.getenv("NMA_FIG_CMAP"):colors=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.2,.95,12))
for i,(weights,label,num) in enumerate(zip([[1,0,0],[1,.16,.08],[1,.75,.56],[1,.68,.78],[1,.27,.52]],['参照组','组一','组一与组件一','组二','双组组合'],['0%','9.4%','51.1%','46.4%','17.5%'])):
    x=833+266*i
    rect(x,711,266,266)
    t(x+53 if i==0 else x+92,687,label)
    t(x+244,955,num,24,'right')
    X,G=np.meshgrid(np.arange(12,250),np.arange(100,247))
    Z=np.zeros_like(X,dtype=float)
    for j,w in enumerate(weights):
        if not w:continue
        scale=.76 if i==0 else 1
        a=15.5*scale if j==0 else 15
        b=26*scale if j==0 else 21
        dy=(G-199-4*j)/b
        dx=(X-78-52*j+dy*8)/a
        Z+=w*np.exp(-.5*(dx**2+dy**2))*(1+.07*np.sin(X/5)*np.cos(G/6))
        v=rng.normal(size=int(1500*w))*1.2
        u=rng.normal(size=v.size)*1.2
        xx=78+52*j+u*a-8*v
        yy=199+j*4+v*b
        ok=(xx>6)&(xx<245)&(yy>100)&(yy<244)
        ax.scatter(x+xx[ok],711+yy[ok],s=.19,c=[colors[0]],edgecolors='none',zorder=.8)
    Z*=np.clip((245-G)/27,0,1)*np.clip((G-128)/30,0,1)
    ax.contourf(X+x,G+711,Z/Z.max(),levels=levels,colors=colors,zorder=1)
    ax.plot(x+np.array([96,127,250,251,96]),[970,772,767,969,970],ls='--',lw=.65,c='black')
    for j in range(5):
        xx=x+28+53.3*j
        t(xx,1005,'$10^{'+str(j+1)+'}$',26)
        for k in range(1,10):
            a=xx+53.3*np.log10(k)
            if a<x+266:l(a,977,a,984 if k==1 else 981,ink,1)
    for k in range(19):
        y=971-k*13.92
        if i==0:
            l(x-8 if k%5==0 else x-3,y,x,y,ink,1)
            if k%5==0:t(x-19,y,str(k),24,'right')
t(757,851,'信号二 ($×10^4$)',23,r=90);t(1501,1045,'信号一')
# 两种组合的结果对照
rect(787,1184,1355,474,'#fffaf4','#d5d5d5',2.4,65,z=0)
rect(912,1726,1124,364,'#fcfcfc','#dedede',2,42,'--',z=0)
arrow(1478,1758,1478,1658)
t(1430,1213,'信号组合示意');t(1430,1243,'两类模块的关联与状态分布')
t(890,1306,'组合一');t(1095,1333,'模块一');t(912,1376,'标记',c=orange)
t(904,1536,'组件一');t(1030,1547,'附件');t(1198,1778,'组合二的信号分布')
t(995,1996,'组件二');t(1162,2031,'模块一')
def stripe(x,y,k,active=False,faint=False):
    for j in [-5,5]:
        col='#cecece' if faint else 'black'
        l(x+j*k,y-66*k,x+j*k,y+66*k,col,6*k)
        if active:l(x+j*k,y-37*k,x+j*k,y+37*k,'#4cde64',5*k)
        for n in [-1,1]:
            for i in range(5):
                a=y+n*(67+i*7)*k
                l(x+j*k,a,x+j*k,a+n*5*k,col+hex(175-35*i)[2:] if faint else '#000000'+hex(175-35*i)[2:],6*k)
def cluster(x,y,k,n):
    oval(x,y,187*k,155*k,'#f2f2f2','#a8bdc2',lw=2)
    for i,(u,v) in enumerate([(-42,-31),(22,-44),(52,-18),(6,-5),(-32,-3),(0,40),(-10,-46),(32,15),(-60,20),(62,36)]):
        a=np.linspace(0,2*np.pi,90)
        h=1+.35*np.cos(3*a)
        R=np.array([[np.cos(i),-np.sin(i)],[np.sin(i),np.cos(i)]])
        cx,cy=x+u*k,y+v*k
        p=R@np.vstack((24*k*h*np.cos(a),13*k*h*np.sin(a)))
        f=i<n if n>1 else i==5
        poly(p.T+[cx,cy],green if f else '#cccccc','#159944' if f else '#b8b8b8')
        oval(cx,cy,18*k,11*k,'#329e45' if f else '#999999',a=i*57)
for i,(x,y,k) in enumerate([(1553,1461,1),(1549,1899,.86)]):
    rod(*([(887,1403,925,1510),(970,1855,1008,1945)][i]),not i,k)
    u=964 if not i else 1039
    l(u-26*k,y,u+26*k,y,ink,5);l(u,y-26*k,u,y+26*k,ink,5)
    for j,m in enumerate(([1086,1331] if not i else [1145,1357])):
        module(m,y-7*k,k,True);stripe(m+29*k,y-7*k,k)
        poly([(m+2,y+3),(m+16,y+8),(m+2,y+13)],'red')
        if not i:
            ax.add_patch(mp.Arc((m-68,y-22),99,144,angle=-25,theta1=115,theta2=287,lw=1.3,ec=edge,zorder=1.6))
            oval(m-60 if not j else m,1504 if not j else 1524,33,40,'#ffcd90','#f68b00',-30)
    if not i:rod(1339,1399,1339,1511)
    arrow(1156 if not i else 1205,y,1240 if not i else 1278,y)
    start=1399 if not i else 1416
    yy=y-125*k
    l(x,y,x,yy,ink,2);arrow(x,yy,x+155*k,yy)
    arrow(start,y,x+245*k,y)
    t((start+x)/2,y-21,'标记点',22);t((start+x)/2,y+25,'状态甲',22)
    t(x+105,y-21,'结果一' if not i else '结果二',22)
    t(x+33,yy-23,'结果二' if not i else '结果一',22)
    stripe(x+188*k,yy,.72*k,bool(i));stripe(x+275*k,y-16,.72*k,not i)
    t(x+(224*k if not i else 270),yy+8 if not i else y+7,'甲' if not i else '乙',22)
    if i:t(1820,1792,'状态乙')
    g='#cfcdca'
    l(x,y,x,y+126*k,g,2);arrow(x,y+126*k,x+155*k,y+126*k,g)
    stripe(x+191*k,y+122*k,.69*k,False,True)
    t(x+54,y+102*k,'其他',22,c=g);t(x+260*k,y+149*k,'偏差',22,c=g)
    cluster(1996 if not i else 1931,1422 if not i else 1911,k,6 if not i else 1)
t(2037,1317,'类别一');t(2055,1524,'类别二')
l(2026,1367,2036,1338,ink,1,'--');l(2055,1470,2055,1510,ink,1,'--')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF",pad_inches=.02)


