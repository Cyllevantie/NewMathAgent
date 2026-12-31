# -*- coding: utf-8 -*-
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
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
    c = ['#009bfa','#e6ac20','#409a79','#bd799d','#f1e94c','#ff1318','#ff8951','#5dc5c6','#d4d4d4','#fbe7e8','#f4e65a','#e2c842','#c89f2a','#af7f1c','#925002','#797979']
    name = os.getenv('NMA_FIG_CMAP')
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        p = list(get_palette("auto"))
        c = [p[i%len(p)] for i in range(len(c))]
    if name:
        cm = plt.get_cmap(name)
        c[10:] = list(cm(np.linspace(.93,.18,6)))
        if not os.getenv('NMA_FIG_PALETTE') and not os.getenv('NMA_FIG_CUSTOM_COLORS'):
            c[:10] = list(cm(np.linspace(.1,.95,10)))
    return c

c = colors()
rng = np.random.default_rng(648)
fig = plt.figure(figsize=(15,13.16))
ax = fig.add_axes([0,0,1,1], xlim=(0,1500),ylim=(1316,0))
ax.axis('off')
ink = '#231f20'
def txt(x,y,s,size=19,rot=0,align='center',color='black',bold=False):
    ax.text(x,y,s,fontsize=.72*size,rotation=rot,ha=align,va='center',color=color,
            weight='bold' if bold else 'normal', linespacing=1.1,zorder=9)
def line(x,y,u,v,col=ink,w=.8,ls='-',alpha=1):
    ax.plot([x,u],[y,v],color=col,lw=w,ls=ls,alpha=alpha,zorder=3)
def box(x,y,w,h,fc='none',ec='none',alpha=1,hatch=None):
    ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec,lw=.8,alpha=alpha,hatch=hatch))
def dots(x,y,col,m='o',d=7,ec=ink,alpha=1):
    ax.scatter(x,y,facecolors=col,marker=m,s=(d*.72)**2,lw=.58,edgecolors=ec,zorder=5,alpha=alpha)
for k,x,y in zip('ABCDEFG',[1,635,1292,1,745,1,830],[11,11,11,382,382,1014,1014]):
    txt(x,y,k,28,align='left',bold=True)

# 两组分层散点，数据仅为模拟分布
for p,(left,right,centers) in enumerate([(96,624,[151,260,369,477,581]),(738,1270,[793,903,1013,1125,1230])]):
    box(left,66,right-left,52,c[9])
    box(left,66,right-left,207,ec=ink)
    line(left,118,right,118,'gray',.7,'--')
    line(left,169,right,169)
    for i in range(9):
        y=66+i*25.875
        line(left-8-5*(i%2==0),y,left,y)
        if i%2==0:
            txt(left-17,y,['5.0' if p else '1.0','0.5','0.0','-0.5','-1.0'][i//2],19,align='right')
    if p:
        box(left-6,110,12,7,'white')
        line(left-9,110,left+9,110)
        line(left-9,118,left+9,118)
    txt(left-75,169,['偏差信号甲','偏差信号乙'][p]+'\n相对基准的对数变化量',18,90)
    for j,m in enumerate('osvD'):
        x=left+65+106*j
        dots(x,43,'#555555',m,6,'#555555')
        txt(x+12,42,'模式'+ '甲乙丙丁'[j],19,align='left')
    for g,x in enumerate(centers):
        line(x,273,x,286)
        txt(x,311,f'指标 {g+1:02d}\n分组 {g+11:02d}')
        for j in ([3] if g==4 else range(3)):
            n=122 if g==4 else 29
            mid=x if g==4 else x+(j-1)*31
            sd=(.14 if g==4 else .036) if p else (.145 if g==4 else .16)
            values=rng.normal(0,sd,n)
            values[:2]=rng.uniform(-.41,-.12,2) if p else rng.uniform(-.39,.42,2)
            if p and g==4: values[:9]=[.56,.58,.59,.66,.67,.72,.74,.85,.94]
            elif not p:
                values[0]=[[-.48,.61,-.62],[-.72,.62,.44],[-.84,-.69,-.70],[.56,-.64,.79], [0,0,0,.73]][g][j]
                if g==4: values[1:4]=[-.77,-.64,.54]
                if j==2 and g==3: values[1]=.72
            elif g==0 and j==2: values[2]=.4
            xx=mid+rng.uniform(-1,1,n)*(29 if g==4 else 10)*np.clip(1-abs(values)*1.65,.05,1)
            if p and g==4: xx[:9]=mid+np.array([-7,1,7,-7,0,7,-4,4,0])
            for high in [False,True]:
                sel=(values>.5)==high
                dots(xx[sel],169-values[sel]*104,c[5 if high else g],'osvD'[j],5 if j==3 else 6.7,alpha=.92)

box(1350,65,98,209,ec=ink)
for i,y in enumerate([108,169,231]):
    line(1350,y,1448,y,'#d1d1d1',.65)
    line(1448,y,1453,y)
    txt(1461,y,['5.00','0.50','0.05'][i],17,align='left')
txt(1318,168,'确认记录中的\n偏差占比（%）',19,90)
for i,ys in enumerate([[209,221,232,236,241,242,247,248,260,266],[97,125,132,137,155,156,160,165,167,173,178,196,196,212,220]]):
    x=1349+54*i
    dots(x,43,c[6+i])
    txt(x+10,43,'甲组' if not i else '乙组',18,align='left')
    for j,y in enumerate(ys):
        dots(1376+i*45+[-1,-1,8,-4,8,-9,2,-4,2,-4,0,-4,4,0,0][j],y,c[7 if i or j in [0,5] else 6])
    txt(1364+55*i,311,'偏差甲' if not i else '偏差乙',17,45)

# 表格与对数横条
for p,(left,top,X) in enumerate([(8,444,459),(755,460,1206)]):
    vals=([85,38,114,104,105,106,95,140,78,54,85,67,59,87,85,120,85,146],
          [179,220,136,176,119,75,64,94,37,96,90,131,71,90,45,77,87])[p]
    refs=([70,26,107,87,88,97,81,129,66,52,79,53,50,70,65,98,68,132],
          [173,209,37,47,20,30,46,29,23,31,49,65,56,34,29,47,46])[p]
    cats=([0]*3+[1]*5+[2]*3+[3]*5+[4]*2 if not p else [0]*2+[4]*15)
    n=len(vals)
    base=top+27.5*n
    txt(left+68,top-15,'编号')
    txt(left+360,top-15,'类别')
    for j in range(4):
        txt(left+185+j*33,top-43,'状态'+'甲乙丙丁'[j],17,78)
    txt(X+123,top-30,'各组记录中的\n偏差'+ '甲乙'[p]+'占比（%）')
    box(X,top,233,base-top+1,ec=ink)
    for i,(v,r,k) in enumerate(zip(vals,refs,cats)):
        y=top+(i+.5)*27.5
        box(left,y-13.75,451,27.5,c[k],alpha=.17)
        box(left,y-13.75,2.3,27.5,c[k])
        col='#999999' if (i in ([1,2,5,6,7,8,9,10] if not p else [0,1])) else ink
        txt(left+68,y,f'指标 {i+1+20*p:02d}',19,color=col)
        selected=([2,2,2,0,2,2,0,2,3,3,3,0,2,2,0,2,2,2],
                  [2,2,0,1,1,2,2,0,0,2,0,2,2,0,0,2,2])[p][i]
        for j in range(4):
            dots(left+167+33*j,y,col if selected==j else 'none',d=13.5,ec=col)
        txt(left+360,y,'—' if i in ([3,6,12,16] if not p else [2,7,8,10,13,14]) else f'类别 {i+11:02d}',19,color=col)
        for a,b,fc in [(r,-4.5,c[8]),(v,4.5,c[k])]:
            box(X+.6,y+b-4.5,a,9,fc)
            dots(X+a+rng.normal(0,6,3),y+b+rng.uniform(-3,3,3),'black',d=3,ec='black')
    for j in range(6):
        x=X+j*46.6
        line(x,base+1,x,base+(15 if j%2==0 else 8))
        if j%2==0: txt(x,base+31,['0.01','0.1','1','10'][p+j//2])
    x=X+187
    y=base-121
    for j in range(5):
        box(x-16+(j%3)*12+(j//3)*6,y-5-(j//3)*12,10,10,c[j])
    txt(x,y+21,'观测组')
    box(x-5,y+58,10,10,c[8])
    txt(x,y+85,'基准组')

# 断轴柱图、对数散点与图例
for a,b in [(103,319),(405,541)]:
    box(a,1067,b-a,179,ec=ink)
    txt((a+b)/2,1033,'目标指标\n达成率' if a==103 else '目标指标\n纯度')
    txt((a+b)/2,1273,'方案')
txt(26,1160,'满足指定条件的\n记录占比（%）',18,90)
txt(342,1160,'指标比值',19,90)
line(103,1176,319,1176,ls='--')
box(99,1186,8,6,'white')
for y,label in [(1076,100),(1126,75),(1176,50),(1214,10),(1246,0)]:
    line(89,y,103,y)
    txt(85,y,label,18,align='right')
for y in [1186,1192]: line(94,y,112, y)
for j in range(7):
    y=1246-j*25.6
    line(397-6*(j%2==0),y,405,y)
    if j%2==0: txt(388,y,'$10^{'+str(j//2)+'}$',20,align='right')
for j,label in enumerate(['方案甲','方案甲（增强型）','方案乙','方案丙（标准型）','方案丙（简化型）','无调整']):
    col=c[j+10]
    x=126+34*j
    line(x,1246,x,1254)
    for z,h in enumerate([[164,0],[164,0],[124,0],[138,14],[111,43],[69,0]][j]):
        u=x-12+13*z
        box(u,1245-h,11,h,col,'#484848' if z else 'none',hatch='////' if z else None)
        dots(u+np.array([2,5,9]),1245-h+rng.normal(0,0 if h==0 else (6 if j==3 else 2),3),'black',d=3)
    if j<5:
        u=428+22.5*j
        y=[1109,1103,1099,1188,1221][j]
        line(u,1246,u,1254)
        dots(u+np.array([-4,0,4]),y+rng.normal(0,4,3),col)
        ax.plot([u-9,u+9],[y,y],color='black',lw=1,zorder=7)
    y=1104+j*27
    box(570,y-5,10,10,col)
    box(602,y-5,10,10,col,'#484848',hatch='///')
    dots(637,y,col)
    txt(653,y,label,18,align='left')
for x,label in [(581,'指标甲'),(614,'偏差'),(645,'比值')]: txt(x,1051,label,16,74)

# 两组配对点图
txt(839,1161,'方案',19,90)
txt(1116,1302,'相对基准的对数变化量')
for p,(a,b,mid) in enumerate([(869,1155,917),(1175,1318,1246)]):
    box(mid+24,1068,b-mid-24,178,c[9])
    box(a,1068,b-a,178,ec=ink)
    line(mid+24,1068,mid+24,1246,'gray',.7,'--')
    txt((a+b)/2,1033,'非目标指标\n偏差'+'乙甲'[p])
    for i in range(-2,11 if not p else 3):
        x=mid+i*23.85
        line(x,1246,x,1253+7*(i%2==0))
        if i%2==0: txt(x,1275,str(i//2))
    ys=np.array([1099,1138,1177,1216])
    xx=rng.normal([0,.04,-.1,-.07],[.25,.22,.19,.17],(68,4))
    if not p:
        xx[:11,0]=[1.1,1.5,1.7,2,2.3,2.4,3.45,3.6,4.56,1.5,2.2]
        xx[:8,1]=[.6,.8,.9,1.2,1.3,1.45,2.3,2.5]
        xx[:,3]=rng.normal(-.1,.07,68)
    for row in mid+47.7*xx[:,:3]:
        ax.plot(row,ys[:3],color='black',alpha=.12,lw=.7,zorder=2)
    for i,y in enumerate(ys):
        dots(mid+47.7*xx[:,i],np.full(len(xx),y),c[10+[0,1,2,4][i]])
        line(b if p else a-9,y,b+9 if p else a,y)
        if p: txt(1343,y,['方案甲','方案甲（增强型）','方案乙','方案丙（简化型）'][i],18,align='left')
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

