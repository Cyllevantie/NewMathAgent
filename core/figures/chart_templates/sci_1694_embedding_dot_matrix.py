# -*- coding: utf-8 -*-
"""编号化多面板示例。矩阵与点位均为视觉估值。"""
import os,sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, Polygon
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
_HERE=Path(__file__).resolve()
for _cand in (_HERE.parents[2]/"nma_runtime", _HERE.parents[3]):
    if (_cand/"core"/"figures"/"plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0,str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix","axes.linewidth":.55})
base=['#197bb8','#ec3935','#094f91','#ffb9b7','#cf80b1','#518987','#b52b5d','#ff4342','#a3cfe2','#ffdf8c','#ffca49','#cba237','#816721','#a21718','#00c6cf','#ff8176','#4f8800','#5d5d5d']
pal=list(get_palette("auto")) if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS') else base
C=[pal[i%len(pal)] for i in range(len(base))]
def cmap(col):
    return plt.get_cmap(os.environ['NMA_FIG_CMAP']) if os.getenv('NMA_FIG_CMAP') else LinearSegmentedColormap.from_list('matrix',['white',col])
W,H=2163,1907
fig=plt.figure(figsize=(W/144,H/144))
def panel(x,y,w,h):
    return fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
a=panel(0,0,W,H)
a.set(xlim=(0,W),ylim=(H,0))
a.axis('off')
def txt(x,y,s,f=19,ha='center',**kw):
    a.text(x,y,s,fontsize=f/2,ha=ha,va='center',**kw)
def line(x,y,u,v,c='k',lw=.65,**kw):
    a.plot([x,u],[y,v],color=c,lw=lw,**kw)
def rect(x,y,w,h,col='none',ec='k',lw=.65):
    a.add_patch(Rectangle((x,y),w,h,fc=col,ec=ec,lw=lw))
def oval(x,y,w,h,col,edge='none'):
    a.add_patch(Ellipse((x,y),w,h,fc=col,ec=edge,lw=.4))
for l,(x,y) in zip('abcdefghij',[(5,15),(1058,15),(5,478),(5,1070),(483,1070),(5,1445),(519,1445),(893,1445),(1509,1445),(1963,1445)]):
    txt(x,y,l,32,'left',weight='black',family='DejaVu Sans')
rng=np.random.default_rng(8813)
groups=['组一  模式甲','组二  单模式甲','组三  模式乙转甲','组四  模式甲转乙']
line(485,29,485,435,'#333',1.6)
line(23,225,993,225,'#333',1.6)
for i,(x,y,p,q,end,age,n,dates,span) in enumerate([
(173,118,297,412,464,'19–49',12,'1966–1996','30–57'),
(172,337,295,411,462,'0–4',8,'2012–2023','28–44'),
(644,117,817,939,993,'2–4',13,'2011–2015','28–53'),
(643,336,816,938,992,'2–6',7,'2014–2019','28–33')]):
    r=x-50
    t=y-65
    col=C[1 if i==3 else 0]
    fill='#fce7e3' if i==3 else '#e5f0fc'
    txt(r,y-96,groups[i],20)
    txt(r-71 if i else r-81,y+4 if i<2 else y+20,f'{age} 期\n样本数 {n}',19)
    oval(r,t+44,52 if not i else 39,49,fill,col)
    for d in [-1,1]:
        oval(r+d*22,t+49,10,36,fill,col)
        if i: oval(r+d*21,t+61,29,11,fill,col)
        oval(r+d*12,t+3,5,8,fill,col)
    oval(r,t,26,32,fill,col)
    a.add_patch(Polygon([(r-12,t),(r-9,t-13),(r,t-17),(r+11,t-12),(r+12,t),(r+4,t-8),(r-7,t-6)],fc=col,alpha=.5))
    for d in [-5,5]: oval(r+d,t+2,2,2,col)
    line(r-2,t+8,r+2,t+8,col,.35)
    a.arrow(x,y,end-x-2,0,width=1,head_width=10,head_length=12,length_includes_head=True,color='#242424')
    for u in ([x,p,q] if i<2 else [x,x+79,p,q]): line(u,y-5,u,y+5,lw=1)
    for u in (p,q):
        a.arrow(u,y-7,0,-27,width=1,head_width=9,head_length=11,length_includes_head=True,color='#242424')
        oval(u,y-41,10,10,'#922525')
        a.add_patch(Polygon([(u-5,y-42),(u,y-54),(u+5,y-42)],fc='#922525'))
    txt(p,y-80,'初期\n（0–2）' if not i else '初期\n（0–3）',19)
    txt(q,y-80,'恢复期\n（'+span+'）',19)
    txt(x,y+36,'起始\n（'+dates+'）',19)
    if not i: txt(x+33,y-46,'既往状态\n未知',19)
    if i>=2: txt(x+79,y-34,'初次模式'+('乙' if i==2 else '甲')+'\n输入',19)
    for u,v,j in [(p,y+22,int(i==3))]+([(x+79,y+21,int(i==2))] if i>=2 else []):
        ang=np.arange(20)*np.pi/10
        for rad in (5,9,12):
            a.scatter(u+rad*np.cos(ang+rad),v+rad*np.sin(ang+rad),s=rng.uniform(.4,4,20),c=C[j],alpha=.7,lw=0)
    txt(p,y+64,['模式甲输入\n（2015）','初次模式甲\n输入\n（2015–2023）','后续模式甲\n输入\n（2015–2018）','后续模式乙\n输入\n（2017–2022）'][i],19)
# 配对观测
line(1147,78,1147,308)
line(1147,285,2060,285,lw=1.15,ls=(0,(4,4)))
txt(1069,192,'信号强度（积分值）',20,rotation=90)
Y=lambda z:299-z*.295
for z in range(0,751,150):
    line(1141,Y(z),1147,Y(z))
    txt(1133,Y(z),str(z),20,'right')
pairs=[
([14,17,40,58,70,84,91,180,62,52,15,14],[398,429,468,331,282,288,329,263,408,391,146,362]),
([15,20,60,74,115,130,148,165,195,125,58,85],[88,155,90,175,180,182,189,232,257,174,284,80]),
([15,15,15,15,15,15,15,15],[80,98,122,230,350,369,393,15]),
([15,15,15,15,15,15,43,57],[15,15,15,15,22,70,66,103]),
([15]*11+[42,98],[15,102,182,192,210,242,256,297,350,379,223,202,373]),
([168,170,180,200,216,221,235,248,340,345,409,475,170],[150,232,257,289,300,305,335,443,378,301,454,393,296]),
([480,496,516,555,569,588,599],[674,458,616,615,528,593,615]),
([15,15,15,15,15,53,98],[15,217,353,427,451,545,638])]
for j,(s,t) in enumerate(pairs):
    i=j//2
    u=[1179,1286,1407,1517,1636,1746,1865,1976][j]
    v=u+55
    for b,d in zip(s,t): line(u,Y(b),v,Y(d),'#bcbcbc',.4)
    for xx,vals,lbl in [(u,s,'初期'),(v,t,'恢复期')]:
        a.scatter([xx]*len(vals),Y(np.array(vals)),s=23,c=C[j%2],alpha=.52,lw=0)
        line(xx-6,Y(np.median(vals)),xx+6,Y(np.median(vals)),lw=.95)
        line(xx,308,xx,314)
        txt(xx-11,345,lbl,19,rotation=45)
    line(u-30,308,v+28,308)
    txt(u+26,40,['指标甲 15','指标乙 14'][j%2],20)
    txt(u+26,66,['8.17','1.61','21.44','1.54','12.86','1.21','1.08','11.17'][j]+'×',20)
    txt(u+26,91,['$P=0.0005$','$P=0.0006$','$P=0.0156$','','$P=0.001$','','','$P=0.0312$'][j],21)
    if j%2==0:
        line(u-2,379,u+168,379)
        txt(u+83,395,groups[i],20)
# 每个十六进制数代表一个样本的分级测量值
matrix="""
757344748340423a334636313632232064534534454564386a000000000000000000010bac0b779995964959a58550000000000000000006085974695777766504
9584559583473117232524211440000032432402222022155000000000000000000005adcde9658ad3235956807510000000000000000004035343340244434400
0003420563360017121514100430000022312401002001055000010000000000000001602006419a72022836605320000000000002000002001042330043422300
000000000000055b676a69646967877987557758868097577500020000004000000044000000000024275957b3938000510300000232000206206a663377707006
000000000000000000000000000700763358472654457240007bbb9b89a8c6aa8a68be00104000001000240002000b7b59a67cabcd6d9a7755c59a8ab6aa957973
000000000000000000000000001000000042250011303020000000686002a29863195a00000000000000000000000000c3032a96582eb965005117253332245430
0000000000000000000000000000000000300300002210100000000000a0026763096800000000000000000000000000006000087a0da465014033252332232300
aab889a8ba888888758988526749c990947968699a75b8821f000000010000100000110958bbffb6f5364bff7c6660000000000000100005278392ff8aace8c189
cdb9addaadb8aac9a6bbba84996899a09679797bbb90797023000000010000100000232978daeeb7f617376f8665500000000000000000031160a1d8888ef7d476
000aadba898779b996aba863877a99a0a679898bab908a902200000000000000000033000018fdb6f6163a8f7765600110000000000000032170b1fd778cd7e477
00000000000009b9a8aca975998ffdf0c89aaaaeeeb0dca16a000000010000110000320000000100067a29cd8944500110000000000000015aa1b1ed467ac7b39b
00000000000000000000000000099784b69a787bbbb7bb90003a669cbf35a7ee867f750000000000000000000000034e0c837ec6766ac8892795a69b97aab8b78a
00000000000000000000000000033221839a786bbbb5bc90000001afdf0294fc773d5300000000000000000000000001fb124fd23258f968248392776589b7a58a
000000000000000000000000000765518389677ba9c9bd9001000100013228ff881f8400000011000000011100000001108189d34678d8682785b1ba877797958a
""".split()
def levels(s): return np.array([int(v,16) for v in s])
X=np.linspace(164,2024,131)
for j,(l,r) in enumerate([(0,47),(47,70),(70,130)]):
    rect(X[l],464,X[r]-X[l],35)
    rect(X[l],499,X[r]-X[l],525)
    txt((X[l]+X[r])/2,481,['组一  模式甲，恢复期','组三  模式乙转甲，初期','组三  模式乙转甲，恢复期'][j],20)
for i,x in enumerate((X[1:]+X[:-1])/2):
    txt(x,563,f'样本{i+1:03d}－序列{1+i%47:04d}',12.3,rotation=90)
    line(x,625,x,631)
for k,(t,b) in enumerate([(631,825),(825,1024)]):
    cm=cmap(C[17-k])
    yy=np.linspace(t,b,8)
    data=np.array([levels(s) for s in matrix[k*7:k*7+7]])
    a.pcolormesh(X,yy,data,cmap=cm,vmin=0,vmax=15 if k else 14,edgecolors='#161616',linewidth=.41)
    rect(5,t,33,b-t)
    rect(38,t,126,b-t)
    txt(22,(t+b)/2,['探测评分','测量积分'][k],20,rotation=90)
    for j,s in enumerate(['甲组 09','甲组 15','甲组 19','组合 08','乙组 09','乙组 14','乙组 21']):
        y=(yy[j]+yy[j+1])/2
        txt(151,y,s,20,'right')
        line(158,y,164,y)
    a.pcolormesh([2049,2081],np.linspace(t,b,129),np.linspace(1,0,128)[:,None],cmap=cm)
    rect(2049,t,32,b-t)
    for y,s in zip(([652,700,748,796],[857,899,940,982])[k],(['5.0','2.5','0','−2.5'],['10.0','7.5','5.0','2.5'])[k]):
        line(2075,y,2081,y)
        txt(2092,y,s,19,'left')
    txt(2149,(t+b)/2,['信号对数比值','积分值'][k],19,rotation=90)
# 降维点云由分段中心线和随机横向扰动生成
names=['初始簇','早期记忆簇','晚期记忆簇','近期迁移簇','过渡簇','终末簇']
def axes(x,y,w,h):
    ax=panel(x,y,w,h)
    ax.patch.set_visible(False)
    ax.spines[['top','right']].set_visible(False)
    ax.tick_params(labelsize=9.5,length=3,width=.6)
    return ax
d=axes(85,1068,234,279)
d.set(xlim=(-16.2,7),ylim=(-10.4,8.3),xticks=[-15,-10,-5,0,5],yticks=[-10,-5,0,5])
d.set_xlabel('降维轴 1',fontsize=10)
d.set_ylabel('降维轴 2',fontsize=10)
txt(93,1084,'特征信号样本',20,'left')
txt(93,1109,'样本数 3,117',20,'left')
for j,(path,n) in enumerate([
([(5.4,7.4,.25),(4.2,6.5,.55),(4.8,5.3,.28),(2.7,3.4,1),(4.9,2.2,.45),(5.8,4.4,.08)],935),
([(-3,0,.16),(-1.4,-1.8,.79),(-1,-4.7,.23),(-.8,-2.3,.39),(2.2,.28,.67),(3,1,.12)],1080),
([(-4.3,1,.09),(-2.6,3,.51),(-2.5,2,.8),(-.3,1.3,.1)],390),
([(-6.6,-1.9,.03),(-4.8,-.25,.18),(-3.9,1.4,.25),(-4.4,.3,.37),(-3.5,-1.6,.04)],302),
([(-1.5,-5.2,.13),(-1,-7.6,.28),(-.85,-8.6,.24),(-1.8,-8.1,.12)],368),
([(-15,.9,.08),(-14.5,.75,.08),(-14.1,1.1,.05)],42)]):
    path=np.array(path)
    v=rng.uniform(0,len(path)-1,n)
    xx,yy,s=[np.interp(v,np.arange(len(path)),p) for p in path.T]
    d.scatter(xx+rng.normal(size=n)*s,yy+rng.normal(size=n)*s*.82,s=2.55,c=C[j+2],lw=0)
    y=1170+27*j
    oval(319,y,13,13,C[j+2])
    txt(335,y,names[j],19,'left')
bubbles=[
('faffecaced8734ad9658755acfcecbc2423a55635322764','66689aaaaaa810520113126543221272232645415333433'),
('fbfff349873a8befedbdda9cdfefeea3744cb8843522994','7474843534295898886858a544356643556786533433444'),
('faffe27aaa58a9bfebdac73cefffedea734745554522684','43615367475764255363432575444689534324263333343'),
('fefff2abc799ccdffdfdf94ffffffffca54765a87533ae5','76648375428676398394832aaaaaaa99654333584334463'),
('feffc327954349ecdc9eeb79dfeeed52ab7ffde43532424','8a8a3523643125a1773aaa8135236512aaaaaaa33443224'),
('fa6fe3556722fecedfebeb4defeffeb772333289ffedffd','010213211221a825497123241284312412212129abbbbab')]
cm=plt.get_cmap(os.getenv('NMA_FIG_CMAP') or 'plasma_r')
line(699,1094,699,1285)
line(699,1285,2023,1285)
for j,(sz,hue) in enumerate(bubbles):
    y=1113+j*30.75
    txt(685,y,names[j],20,'right')
    line(692,y,699,y)
    a.scatter(715.5+np.arange(47)*28.05,[y]*47,s=(levels(sz)*.905)**2,c=cm(levels(hue)/11),lw=0)
for j in range(47):
    x=715.5+j*28.05
    line(x,1285,x,1292)
    txt(x,1343,f'指标 {j+1:02}',19,rotation=83)
txt(2048,1070,'平均\n信号值',19,'left')
a.pcolormesh([2048,2080],np.linspace(1105,1187,101),np.linspace(1,0,100)[:,None],cmap=cm)
for j in range(5):
    txt(2087,1108+j*19,str(2-j),18,'left')
    oval(2064,1265+j*22,3+6*j,3+6*j,'k')
    txt(2085,1265+j*22,str(25*j),18,'left')
txt(2049,1230,'占比\n（%）',19,'left')
# 构成图
def format_axis(ax,labs,ylab):
    ax.set_xticks(np.arange(len(labs)),labs,rotation=79,ha='right',rotation_mode='anchor',fontsize=9)
    ax.set_ylabel(ylab,fontsize=10)
    ax.set_xlim(-.6,len(labs)-.4)
f=axes(86,1459,237,286)
format_axis(f,names,'样本占比（%）')
f.set(ylim=(-5,105),yticks=[0,25,50,75,100])
parts=np.array([[91,1,7,0,0,0,1,0],[58,0,34,2,1,0,5,0],[11,0,72,2,5,0,10,0],[13,1,68,1,4,0,12,1],[25,8,51,2,6,0,8,0],[12,0,40,1,0,0,43,4]]).T
bottom=np.ones(6)*100
for j,c in enumerate([0,8,9,10,11,12,1,13]):
    bottom-=parts[j]
    f.bar(range(6),parts[j],bottom=bottom,color=C[c],width=.91)
    rect(347,1486+29.4*j,28,28,C[c],'none')
    txt(384,1500+29.4*j,f'类别 {j+1}',19,'left')
def box(ax,x,stats,c,w,n=0,pts=None):
    lo,q1,m,q3,hi=stats
    ax.bxp([dict(whislo=lo,q1=q1,med=m,q3=q3,whishi=hi,fliers=[])],positions=[x],widths=w,showcaps=False,manage_ticks=False,patch_artist=True,boxprops=dict(facecolor=c if n else 'white',alpha=.8,lw=1),medianprops=dict(color='black',lw=1.3),whiskerprops=dict(lw=.85))
    if n:
        vals=np.interp(rng.random(n),[0,.25,.5,.75,.95,1],[lo,q1,m,q3,hi*.73,hi])
        ax.scatter(x+rng.uniform(-.2,.2,n),vals,s=1.7,color='k',lw=0,zorder=4)
    else:
        ax.scatter(x+rng.uniform(-.07,.07,len(pts)),pts,s=41,color=c,alpha=.52,edgecolor='#333',lw=.65,zorder=4)
g=axes(598,1449,245,296)
format_axis(g,names,'主通道变化量（单位）')
g.set(ylim=(-2.3,52.5),yticks=range(0,51,10))
for j,stats in enumerate([(0,0,0,.24,35),(0,0,3,12,46),(0,6,15,23,49),(0,3,5,8,42),(0,0,10,18,45),(0,4,6,9,34)]):
    box(g,j,stats,C[2+j],.74,[330,650,425,357,254,76][j])
for ax,ng,upper,step in [(axes(967,1466,441,278),6,79,20),(axes(1594,1478,233,264),3,109,25)]:
    format_axis(ax,names if ng==6 else ['类别 1','类别 2','类别 3'],'样本占比（%）')
    ax.set(ylim=(-4,upper),yticks=np.arange(0,upper,step))
    specs=[(6,20,25,30,35),(12,27,35,44,67),(6,28,34,37,42),(8,19,26,31,46),(3,8,12,27,45),(3,6,11,16,27),(0,6,13,17,24),(0,5,12,16,33),(2,5,10,21,25),(0,5,9,17,38),(0,0,1,2,4),(0,0,1,2,20)] if ng==6 else [(8,18,34,42,52),(33,48,55,69,82),(42,53,58,72,80),(15,27,37,44,58),(2,5,8,10,25),(0,2,5,9,18)]
    for j,st in enumerate(specs):
        pts=np.interp(np.linspace(0,1,32 if j%2 else 12),[0,.25,.5,.75,1],st)
        box(ax,j//2+(.2 if j%2 else -.2),st,C[14 if j%2 else 15],.35,pts=pts)
    for j in range(1 if ng==6 else 2):
        y=73 if ng==6 else 97-j*13
        ax.plot([j-.2,j+.2],[y,y],color='k',lw=.85)
        ax.text(j,y+1,'$P=0.0117$' if ng==6 else '$P<0.0001$',ha='center',va='bottom',fontsize=10)
for x,y in [(1342,1475),(1800,1485)]:
    for j in range(2):
        z=y+j*38
        rect(x-14,z-10,28,20)
        line(x-14,z,x+14,z)
        line(x,z-15,x,z-10)
        line(x,z+10,x,z+15)
        a.scatter(x,z,s=43,c=C[15-j],edgecolors='k',alpha=.6,lw=.55,zorder=3)
        txt(x+24,z,['组一','其他组'][j],19,'left')
z=axes(2036,1462,86,285)
format_axis(z,['组一','其他组'],'主通道变化量（单位）')
z.set(ylim=(-3,56),yticks=range(0,51,10))
box(z,0,(0,5,16,25,50),C[15],.74,540)
box(z,1,(0,0,1,7,45),C[14],.74,1310)
line(2059,1482,2099,1482)
txt(2092,1462,'$P<0.0001$',20)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


