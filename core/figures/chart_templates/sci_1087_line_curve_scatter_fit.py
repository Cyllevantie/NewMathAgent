# -*- coding: utf-8 -*-
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch, PathPatch, Polygon
from matplotlib.path import Path as Curve
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix","savefig.pad_inches":0})
def colors():
    base=['#e84025','#81257e','#79c692','#027e39','#ef1e29','#50af83','#979797','#bfce38','#276934']
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal=list(get_palette("auto"))
        return [pal[i%len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.06,.94,len(base)))
    return base
orange,purple,mint,green,red,teal,grey,lime,deep=colors()
K,W,B='#231f20','white','#090909'
fig=plt.figure(figsize=(1805/120,1315/120))
ax=fig.add_axes([0,0,1,1],xlim=(0,1805),ylim=(1315,0))
ax.axis('off')
def txt(x,y,s,n=24,c=K,ha='center',r=0,b=False):
    ax.text(x,y,s,fontsize=n*.6,color=c,rotation=r,va='center',ha=ha,weight='bold' if b else 'normal',clip_on=False)
def line(x,y,u,v,c=K,w=1,d='-',**kw):
    ax.plot([x,u],[y,v],color=c,lw=.6*w,ls=d,solid_capstyle='butt',**kw)
def box(x,y,w,h,c=B,e='none',lw=1):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=e,lw=.6*lw))
def dot(x,y,r,c,e='none',w=1.2):
    ax.add_patch(Circle((x,y),r,facecolor=c,edgecolor=e,lw=.6*w,zorder=2.1))
def arrow(x,y,u,v,c=K,w=1.3,size=8,style='-|>',rad=0):
    ax.annotate('',xy=(u,v),xytext=(x,y),arrowprops=dict(arrowstyle=style,color=c,lw=w*.6,mutation_scale=.6*size*2,shrinkA=0,shrinkB=0,connectionstyle=f'arc3,rad={rad}'))
def path(x,y,pts,c,e=B,w=2,s=1):
    a=[(x+u*s,y+v) for u,v in pts]
    ax.add_patch(PathPatch(Curve(a,[1]+[4]*(len(pts)-1)),fc=c,ec=e,lw=w*.6))
for ch,x,y in zip('abcdefghijk',[0,636,0,248,503,1113,1482,0,472,938,1390],[14,14,529,529,529,529,529,864,864,864,864]):
    txt(x,y,ch,32,K,'left',b=True)
def doors(x,y,f=1,drop=None):
    box(x,y,200*f,147*f)
    for i in range(2):
        u=x+(28+113*i)*f
        box(u,y+39*f,31*f,69*f,orange)
        if drop is None:
            box(u+8*f,y+66*f,16*f,15*f,'#817150')
        elif i==drop:
            h=31*f
            path(u+h*.46,y+52*f,[(0,0),(-.05*h,.27*h),(-.46*h,.82*h),(0,.85*h),(.57*h,.83*h),(.02*h,.27*h),(0,0)],'#2ab64b',W,1)
def person(x):
    dot(x,182,11.5,'#333333')
    path(x,209,[(-18,0),(-18,-17),(18,-17),(18,0)],'#333333','#333333',1)
def hand(x,y,s=1):
    def poly(p,c,e='none',lw=0):
        ax.add_patch(Polygon([(x+s*i,y+j) for i,j in p],fc=c,ec=e,lw=.6*lw))
    col='#659b77' if s==1 else '#45344b'
    poly([(-23,0),(0,-14),(23,0),(22,17),(0,29),(-23,16)],col)
    poly([(-23,0),(0,12),(23,0),(22,17),(0,29),(-23,16)],'#00000046')
    poly([(-21,3),(-13,-7),(-10,-23),(-13,-33),(-11,-41),(-7,-43),(-4,-37),(-5,-29),(-2,-26),(5,-30),(9,-36),(13,-35),(11,-31),(14,-28),(10,-25),(10,-21),(-2,-9),(-5,10)],W,B,2.5)
    dot(x,y-34,6,col,B,2)
    for i in range(5):dot(x-i*.32*s,y-34-i*.4,5-i,'#ffffff3a')
    dot(x+2*s,y+39,6.3,mint if s==1 else purple)
for x,p in [(97,1),(314,2),(668,1),(885,2)]:
    person(x)
    txt(x,229,'P'+str(p))
for x,s in [(108,1),(302,-1)]:
    path(x,156,[(0,0),(1,-9),(7,-14),(12,-16),(4,-25),(4,-40),(11,-44),(7,-67),(26,-82),(40,-68),(64,-80),(88,-68),(79,-48),(82,-27),(73,-10),(59,-9),(60,1),(24,-2),(25,-13),(13,-11),(6,-6),(0,0)],W,B,1.9,s)
    doors(x+17 if s==1 else x-71,95,.278,int(s==1))
    box(x+21 if s==1 else x-65,100,46,28,B)
    for i in (0,1):
        u=x+s*(31+i*27)
        box(u-9,100,18,28,orange)
    path(x+57*s,106,[(0,0),(-1,6),(-9,17),(1,17),(10,17),(0,6),(0,0)],'#2ab64b',W,.8)
    arrow(x+45*s,137,x+59*s,137,B,1,6)
hand(169,221)
hand(237,223,-1)
hand(751,217)
doors(104,274)
doors(358,274)
for x,y,c in [(204,327,lime),(204,368,lime),(493,327,mint),(424,368,purple)]:dot(x,y,7,c,W)
arrow(458,327,486,327,W,1,6)
arrow(459,368,431,368,W,1,6)
txt(201,445,'开始')
txt(459,445,'接触所选目标')
line(604,23,604,467,K,2.2,(0,(5,3)))
for x,t in [(975,'(i)'),(1622,'(ii)')]:txt(x,45,t)
for x,t in [(668,'行动者'),(885,'观察者'),(1185,'捕获'),(1304,'未捕获')]:txt(x,129,t)
line(1114,148,1353,148)
line(1114,148,1114,240)
for y,t,p in [(176,'正确','15%|10%'),(211,'错误','0%')]:
    txt(1104,y,t,23,K,'right')
    txt(1184,y,p)
    txt(1303,y,'0%')
for x,y in [(648,274),(899,274),(1150,275),(1522,183),(1522,349)]:
    box(x,y,200,154)
    dot(x+44,y+130,7,purple,W)
for x in [858,1108,1362]:
    for i in range(3):dot(x+i*15,351,4,K)
for x,y,t in [(905,289,'无奖励'),(1161,290,'无奖励'),(1533,200,'无奖励'),(1533,366,'有奖励')]:txt(x,y,t,23,W,'left')
for x,y,t in [(1089,410,'已捕获'),(1345,410,'未捕获'),(1715,322,'未捕获'),(1715,484,'已捕获')]:txt(x,y,t,23,W,'right')
for x,y,n,dx,dy in [(816,292,1,18,-1),(1071,370,1,18,0),(1012,339,2,-21,2),(1062,296,3,-19,3),(1240,395,2,-19,-3),(1290,352,3,21,-3),(1689,302,15,17,-15),(1648,445,7,-19,-1),(1660,410,8,-20,-2),(1692,380,9,19,-3)]:
    dot(x,y,9,deep if (n==7 or (n==1 and x>1000)) else grey,W)
    txt(x+dx,y+dy,str(n),22,W)
    if n not in (7,15) and x!=1071:arrow(x,y+9,x,y+27,grey,1,6)
for x,y,u in [(1068,383,1041),(1264,383,1319),(1666,292,1631),(1655,457,1691)]:
    dot(x,y,7,red if y==457 else mint,W if y!=457 else red)
    dot(u,y,6,B,mint)
    s=np.sign(u-x)
    arrow(u-6*s,y,x+8*s,y,mint,1.2,7)
dot(791,383,7,mint,W)
line(757,383,825,383,mint,1.2,(0,(3,3)))
for s in (-1,1):
    arrow(791+s*28,383,791+s*36,383,mint,1,6)
    path(1408,346+s*5,[(0,0),(0,57*s),(12,81*s),(60,84*s)],'none',K,2.3)
    arrow(1460,346+89*s,1473,346+89*s,K,2,12)
    txt(1501,346+83*s,'有奖励' if s==1 else '无奖励',23,r=90)
for y in [535,649]:
    box(68,y,96,66)
    for x in (77,124):box(x,y+9,31,47,orange)
    path(138 if y==535 else 92,y+17,[(0,0),(-1,11),(-15,31),(1,32),(19,32),(1,10),(0,0)],'#31b252',W,1.2)
arrow(64,681,64,566,B,2.3,14,rad=-.42)
arrow(167,566,167,681,B,2.3,14,rad=-.42)
txt(119,751,'切换风险')
box(89,774,60,17,grey,B)
arrow(75,791,170,791,B,1.3,6)
txt(200,790,'试次',22)
for x,t in [(90,'11'),(149,'24|∞')]:
    line(x,791,x,795)
    txt(x,817,t,22)
for y,t in [(538,'一致'),(666,'不一致')]:
    box(280,y,156,100 if y==538 else 96)
    txt(358,y+19,'“'+t+'”',23,W)
    for row,c in enumerate((mint,purple)):
        for s in (-1,1):
            out=row and y==666
            x=358+s*(47 if out else 19)
            v=y+57+row*21
            dot(x,v,7,c,W)
            arrow(358+s*(12 if out else 55),v,x+s*(-7 if out else 7),v,W,1.2,6)
def token(x,y,t):
    c={'g':teal,'r':red,'G':W,'R':W,'s':W,'a':red}[t]
    e={'g':teal,'r':red,'G':teal,'R':red,'s':K,'a':red}[t]
    dot(x,y,9.5,c,e)
    if t=='g':
        line(x-6,y,x+6,y,K,1.8,zorder=3)
        line(x,y-6,x,y+6,K,1.8,zorder=3)
    if t in 'sa':
        for s in [-1,1]:arrow(x-s*5,y-2*s,x+s*5,y-2*s,K,1,5)
for x in [628,738,849,948]:line(x,551,x,766,K,1.3,(0,(6,4)))
for y in [648,730]:line(502,y,1049,y,K,1,':')
ax.plot([552,579,897,924,1050],[730,648,648,730,730],color=B,lw=.75)
for y,t in [(635,'P1'),(664,'P2'),(716,'P1'),(746,'P2')]:txt(522,y,t)
for x,t in [(678,'前期'),(789,'中期'),(894,'后期')]:txt(x,550,t)
for x,t in [(638,'1'),(726,'5'),(749,'6'),(832,'10'),(867,'11'),(926,'末')]:txt(x,594,t)
for x,y,seq in [(616,634,'sgrrGRGrGrG'),(638,663,'GRRgrgRgRggs'),(937,663,'a'),(594,714,'R'),(594,746,'ra'),(860,714,'sa'),(937,714,'sgRgg'),(958,744,'GrGG')]:
    for i,t in enumerate(seq):token(x+22.0*i,y,t)
txt(776,791,'区组内试次')
for i,(x,t) in enumerate([(1149,'$N-2$'),(1228,'$N-1$'),(1305,'$N$')]):
    txt(x,751,t,26)
    for j in range(i+1):
        y=698-j*67.5
        if i==2:
            ax.add_patch(FancyBboxPatch((1273,y-27),139,54,boxstyle='round,pad=0,rounding_size=5',fc='#e6e7e8',ec=B,lw=.9))
            txt(1369,y+2,['两次未获奖','一次未获奖','一次获奖'][j],15)
        line(x-39 if i<2 else x-29,y,x+30,y,K,.8,':' if i<2 else '-')
        line(x,y-25,x,y+25)
        for k,tok in enumerate(['gGGg','rRRr','rRRr'][i-j]):
            token(x+13*(2*(k%2)-1),y+15*(2*(k//2)-1),tok)
txt(1265,791,'历史结果')
line(1629,551,1629,760,K,1.5)
for y in (615,686):line(1481,y,1785,y,K,1.2)
for x,t in [(1555,'一致'),(1711,'不一致')]:
    txt(x,564,'观察者')
    txt(x,594,'“'+t+'”')
for x,t,seq in [(1513,'获奖','gG'),(1590,'未获奖','rR'),(1671,'获奖','gs'),(1751,'未获奖','as')]:
    txt(x,633,'行动者',21)
    txt(x,663,t,21)
    for j,ch in enumerate(seq):token(x+(22 if x==1513 else 7 if x==1590 else -5 if x==1671 else -25),709+j*30,ch)
rng=np.random.default_rng(8615)
def series(x,y,c,w=1,alpha=1,ls='-'):
    ax.plot(x,y,color=c,lw=w*.6,alpha=alpha,ls=ls)
def band(x,y,err,c,alpha=.25):
    ax.fill_between(x,y-err,y+err,color=c,alpha=alpha,lw=0)
def label(x,y,c,t,sol=False):
    txt(x,y,t,24,K,'left')
    line(x+48,y,x+79,y,c,1.8)
    dot(x+63,y,5,c,W,.6)
    if sol:
        line(x+101,y,x+135,y,c,1.2,(0,(3,3)))
        dot(x+118,y,2.4,c,W,.6)
txt(261,864,'隐性切换')
txt(11,1044,'正确概率',22,r=90)
means=[
[[.877,.884,.888,.86,.144,.315,.518,.738,.815,.866,.895,.918,.937,.949,.941]],
[[.941,.933,.916,.905,.11,.32,.645,.841,.916,.938,.954,.957,.95,.936,.918]],
[[.802,.791,.774,.783,.224,.70,.91,.92,.914,.911,.867,.875,.811,.785,.768],[.892,.878,.861,.845,.165,.538,.883,.939,.938,.935,.905,.913,.891,.862,.855]],
[[.831,.796,.768,.739,.284,.595,.864,.937,.948,.925,.911,.891,.867,.841,.788],[.882,.865,.832,.794,.214,.55,.854,.945,.95,.94,.929,.911,.902,.879,.835]]]
for j,(left,right,zero,dx,top,base) in enumerate([(98,415,195,22,911,1218),(549,867,651,20.15,903,1236),(1011,1312,1113,19.8,903,1236),(1461,1766,1563,20.2,902,1236)]):
    h=base-top
    x=zero+np.arange(-4,11)*dx
    line(left,top,left,1236,K,1.4)
    line(x[0]-min(15,dx-19)*10,1236,right,1236,K,1.4)
    for v in range(2,11,2):
        y=base-h*v/10
        line(left-10,y,left,y)
        txt(left-19,y,f'{v/10:.1f}',23,K,'right')
    for t in [-4,0,4,8]:
        u=zero+t*dx
        line(u,1236,u,1246)
        txt(u,1266,str(t).replace('-','−'),23)
    txt((left+right)/2,1303,'试次',22)
    if j==1 or j==3:
        u=x[4:]
        for k,c in enumerate([K] if j==1 else [green,purple]):
            m=([.11,.213,.321,.414,.501,.569,.635,.681,.733,.767,.79] if j==1 else
               [.26,.49,.66,.76,.82,.865,.89,.905,.91,.91,.898] if not k else
               [.16,.363,.56,.698,.784,.848,.891,.912,.923,.923,.925])
            y=base-h*np.array(m)
            band(u,y,np.linspace(18,10,11),grey if j==1 else c,.4 if j==1 else .10)
            series(u,y,c,1.4,1,'--' if j==3 else '-.')
            if j==1:
                for a,b in zip(u,y):dot(a,b,2,c,W,.6)
    for k,m in enumerate(means[j]):
        y=base-h*np.array(m)
        c=K if j<2 else [green if j==2 else mint,purple][k]
        if j<2:
            for i in range(10):
                offset=rng.normal(0,.024,15)
                if i==0 and j==0:offset=np.array([-.17,-.17,-.19,-.19,-.02,-.19,-.27,-.33,-.34,-.32,-.19,-.21,-.25,-.26,-.27])
                offset[4:10]+=rng.normal(0,.065)*np.array([.7,1,1,.9,.6,.35])
                yy=base-h*np.clip(np.array(m)+offset,.06,.98)
                if i==0 and not j:yy[8:]=[1011,1001,999,1000,1011,1005,1016]
                spread=np.array([13,12,12,12,18,35,31,21,17,13,11,10,10,9,10])*rng.uniform(.45,1.5)
                yy=np.clip(yy,top+10,base-14)
                ax.fill_between(x,np.maximum(yy-spread,top+5),np.minimum(yy+spread,base-4),color='#a8abad',alpha=.28,lw=0)
                series(x,yy,K,.45,.42)
            band(x,y,np.array([6,5,5,7,17,23,24,17,10,8,6,6,6,6,6]),K,.1)
        else:
            band(x,y,np.array([10,10,11,11,9,13,10,9,9,9,11,11,14,15,16])*(.55 if j==3 else .65 if k else 1),c,.23 if k else .17)
        series(x,y,c,1.6)
        for a,b in zip(x,y):
            if j!=2 or a!=zero:dot(a,b,5.1,c,W,.85)
    line(zero,903,zero,1236,B,1.6,(0,(5,4)))
    if j==0:
        txt(367,1077,'均值（$N=10$）',22)
        line(345,1101,376,1101,K,2)
        dot(360,1101,5,K,W,.7)
    elif j==1:
        txt(814,1078,'独立学习')
        line(797,1101,831,1101,K,1.2,'--')
        dot(813,1101,2,green)
    else:
        if j==3:txt(1744,1034,'独立学习',22)
        for k,c in enumerate([green,purple]):
            label([1169,1631][j-2],[1051,1064][j-2]+30*k,c,'M'+str(k+1),j==3)
    a,b,n,bot,lo=[(315,431,5,1184,.5),(754,870,15,1184,.58),(1183,1315,14,1171,.66),(1648,1754,36,1184,.66)][j]
    sc=[134,175,266,210][j]
    line(a-10,bot-57-(j==2)*8,a-10,bot-2,K,1.4)
    line(a-5,bot,b+6,bot,K,1.4)
    for val in [.6 if j==0 else .7,.8]:
        v=bot-(val-lo)*sc
        txt(a-20,v,str(val),19,K,'right')
        line(a-14,v,a-10,v)
    for u,t in [(a,'1'),(b,str(n))]:
        line(u,bot,u,bot+4)
        txt(u,bot+18,t,19)
    txt((a+b)/2,bot+37,'场次',19)
    u=np.linspace(a,b,n)
    for k in range(10 if j<2 else 2):
        c=plt.get_cmap(os.getenv('NMA_FIG_CMAP') or 'tab10')(k/10) if j<2 else [green,purple][k]
        v=rng.normal(.70 if j==0 else .78 if j==1 else .797,.023 if j!=3 else .016,n)
        if j==0:v+=np.linspace(-.05,.05,n)+rng.uniform(-.07,.07)
        if j==1:v[0]-=.108
        if j>=2:v+=.012*(k-.5)
        if j==2:v=np.array([.84,.80,.75,.78,.75,.73,.77,.80,.80,.80,.79,.78,.78,.82] if k==0 else [.84,.81,.81,.82,.80,.79,.80,.80,.80,.84,.83,.82,.78,.81])
        v=bot-(v-lo)*sc
        band(u,v,[8,7,8,5][j],c,.14 if j<2 else .22)
        series(u,v,c,.5 if j<2 else 1.2,.64 if j<2 else 1)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
plt.close(fig)

