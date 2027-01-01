# -*- coding: utf-8 -*-
"""各分布均据参考图目测构造，仅供排版。符号和折带图为虚构示意。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Rectangle, Polygon, Circle, PathPatch
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
from matplotlib.collections import PolyCollection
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
base = ['#e6adab','#a3463e','#6b87ac','#303179','#e6b0ab','#878383','#cecbcc','#6085b9','#f1f2f5','#f3a0a1','#828282','#c4a6ca','#8ab9e1','#cbe6e7','#ffe699','#f39a9f','#100e62','#ea1121']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    base = [pal[i%len(pal)] for i in range(len(base))]
cm = os.getenv("NMA_FIG_CMAP","").strip()
heat = plt.get_cmap(cm) if cm else LinearSegmentedColormap.from_list('水平',[base[8],base[7]])
bar = heat if cm else LinearSegmentedColormap.from_list('色阶',['#efefeb','#596fa5'])
W,H=2653,3840
fig=plt.figure(figsize=(W/150,H/150))
ink='#242220'
def text(x,y,s,size=27,b=False,rot=0,color=ink,ha='center'):
    fig.text(x/W,1-y/H,s,ha=ha,va='center',fontsize=size*.48,weight='bold' if b else 'normal',rotation=rot,color=color)
def axis(x,y,w,h,lim=(0,1,0,1),lw=1):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    a.set_xticks([]); a.set_yticks([]); a.axis(lim)
    for sp in a.spines.values():
        sp.set(color=ink,lw=lw)
    return a
def box(x,y,w,h,c='none',edge='none'):
    fig.add_artist(Rectangle((x/W,1-(y+h)/H),w/W,h/H,fc=c,ec=edge,lw=.6))
for x,y,l in [(27,27,'A'),(27,595,'B'),(1473,27,'C'),(27,2395,'D'),(27,3364,'E')]:
    text(x,y,l,55,True)
a=axis(180,34,556,429,(-.5,3.5,0,.535))
values=[[.307,.438,.434,.39],[.161,.31,.32,.419],[.027,.123,.049,.273],[.019,.033,.006,.067]]
errs=[[.076,.071,.054,.051],[.054,.057,.066,.066],[.015,.038,.023,.052],[.015,.014,.009,.019]]
box(68,540,753,39,edge='#dbdbdb')
for k,(x,label) in enumerate(zip([78,222,461,606],['模型甲','模型甲＋校正','模型乙','模型乙＋校正'])):
    a.bar(np.arange(4)+(k-1.5)*.2,np.array(values)[:,k],width=.188,color=base[k],yerr=np.array(errs)[:,k],error_kw=dict(elinewidth=.8,capsize=2,capthick=.8,ecolor='#423d39'))
    text(249+139*k,489,str(3+3*k),24)
    box(x,550,44,14,base[k]);text(x+60,557,label,22,ha='left')
for i in range(6):text(145,463-i*80.2,f'{i/10:.1f}',24)
text(458,518,'扰动距离');text(65,248,'达标比例',26,rot=90);text(98,248,'目标最小值 > 非目标最大值',25,rot=90)
a=axis(904,34,472,429,(-1.1,1.32,-1.1,1.3),1.5)
for i,pts in enumerate([[(-1.04,.04),(0,.04),(1.2,1.24),(-1.04,1.24)],[(-1.04,-1.04),(-.04,-1.04),(-.04,-.03),(-1.04,-.03)],[(.04,-1.04),(1.27,-1.04),(1.27,1.18),(.04,-.03)]]):
    a.add_patch(Polygon(pts,fc=base[i+4]))
def cuts(a,lw):
    a.plot([-1,0,1.21],[0,0,1.21],'k--',lw=lw)
    a.plot([0,0],[0,-1],'k--',lw=lw)
cuts(a,1.9)
text(1135,14,'目标区域',25)
for x,y,s in [(1044,168,'预期\n选择性'),(1015,361,'无效\n响应'),(1247,320,'非预期\n选择性')]:text(x,y,s,29,True)
for i in range(-2,3):text(868,266-i*89,f'{i/2:.1f}',24)
for i in range(-1,2):text(1119+i*195,489,str(i),24)
text(817,253,'最大化指标均值',26,rot=90);text(1130,521,'最小化指标均值')
# 每组含深浅两类散点，分别给定中心和离散程度
spec=[
(21,-.39,.74,.17,.23,-.4,-.09,.15,.05,0,.96),
(23,-.26,.81,.16,.22,-.32,-.12,.14,.1,.04,.96),
(7,-.16,.47,.18,.28,-.18,-.2,.13,.17,.97,.04),
(1,-.25,.16,0,0,-.18,-.43,.071,.20,.68,0),
(3,-.32,.09,.28,.08,-.2,-.36,.15,.18,.71,0),
(0,0,0,0,0,-.22,-.37,.14,.18,.85,0),
(19,-.13,.76,.14,.21,-.31,-.14,.12,.13,.04,.97),
(19,-.18,.55,.16,.31,-.24,-.17,.08,.11,.26,.98),
(32,-.09,.85,.23,.26,-.21,-.13,.14,.05,.09,.97),
(25,.04,.66,.27,.27,-.13,-.27,.09,.12,.96,.04),
(29,-.1,.73,.11,.11,-.19,-.14,.13,.16,.06,.89),
(1,-.4,.04,0,0,-.19,-.25,.13,.1,.89,.04),
(32,-.17,.81,.16,.23,-.17,-.19,.1,.09,.09,.98),
(35,-.15,.85,.1,.16,-.16,-.14,.07,.06,.07,.96),
(18,-.08,.71,.17,.24,-.13,-.19,.11,.16,.96,.36),
(19,-.11,.68,.2,.18,-.31,-.12,.11,.13,.04,.88),
(16,-.06,.49,.19,.34,-.16,-.39,.14,.19,.96,0),
(17,-.04,.58,.18,.26,-.15,-.19,.15,.2,.96,.50),
(14,-.06,.58,.13,.24,-.11,-.19,.1,.16,.96,.57),
(17,-.07,.74,.15,.1,-.18,-.13,.11,.17,.96,.45)]
names='xx10x xx100 x0011 00010 0xx1x 00x1x x1100 01100 xx1x0 xx011 111x0 00011 x1xx0 x11x0 x1011 11100 xx01x x101x 1101x 11011'.split()
rng=np.random.default_rng(8763)
for n,(k,m,p,s,t,u,v,g,h,sx,sy) in enumerate(spec):
    r,c=divmod(n,4); x=135+324.4*c;y=643+335.15*r
    a=axis(x,y,293,276,(-1.11,1.32,-1.11,1.31))
    cuts(a,1.15)
    text(x+146,y-20,names[n],24)
    if not c:
        for i in range(-2,3):text(99,y+150-i*57,f'{i/2:.1f}',23)
        text(53,y+138,'最大化指标均值',24,rot=90)
    if r==4:
        for i in range(-1,2):text(x+134+i*121,y+299,str(i),23)
        text(x+146,y+328,'最小化指标均值',24)
    for j,(count,mx,my,dx,dy) in enumerate([(k,m,p,s,t),(44-k,u,v,g,h)]):
        xx,yy=rng.normal(size=(2,count))
        xx=xx*dx+mx; yy=yy*dy+my
        if j:
            xx[:count//6]-=.24
            yy=np.minimum(yy,np.maximum(xx,0)-.018)
            if n in (2,11,14,19):
                xx[:3]=[.06,.17,.32]; yy[:3]=[.03,.14,.27]
        else:
            yy=np.maximum(np.minimum(yy,1.03),np.maximum(xx,0)+.026)
        a.scatter(xx,yy,s=21,color='black' if j else base[9],alpha=.45,ec='white',linewidth=.2)
    a.scatter(sx,sy,s=39,marker='*',color=base[9] if sy>.85 else ink,alpha=.5)
box(421,2338,665,39,edge='#dedede')
for x,s,c in [(465,'满足全部条件',base[9]),(679,'未满足全部条件',base[10]),(997,'基准',base[10])]:
    fig.add_artist(plt.Line2D([x/W],[1-2358/H],marker='*' if x==997 else 'o',ms=8 if x==997 else 6,ls='',mec=c,mfc='white' if x==997 else c,alpha=.55 if x==465 else 1,transform=fig.transFigure))
    text(x+17,2358,s,22,ha='left')
# 空位表示未指定，0 表示低水平
rows=['xxxxx','1xxxx','x1xxx','xx1xx','xxx1x','xxxx1']+[names[i] for i in (0,4,8,12,16,1,5,9,13,17,2,6,10,14,18,3,7,11,15,19)]
models=['基准','甲3','乙+3','乙3','甲+6','甲3','乙+3','乙6','乙+6','乙3','乙+12','甲6','乙6','乙3','乙+9','乙3','乙+3','乙+9','甲3','乙3','乙+6','甲3','乙6','甲+9','乙3','甲+6']
observed={0:[.62,.98,.94,.01,.04],7:[0,None,None,.17,None],12:[.08,.45,None,.55,None],13:[None,None,0,1,.98],15:[None,1,0,.92,None],16:[None,0,0,.68,1],18:[.83,.88,.87,None,.03],19:[None,.96,0,1,.94],20:[.87,.59,0,1,None],21:[0,0,0,.12,0],22:[0,.96,.91,0,.06],23:[0,0,0,.02,.03],24:[.65,.65,.77,0,0],25:[.61,.69,0,1,.88]}
for j,x in enumerate([1749,2234]):
    a=axis(x,45,392.5,2040,(0,5,26,0),1.3)
    text(x+196,22,['目标函数','实测函数'][j])
    for r,code in enumerate(rows):
        if not j:
            mod=models[r].replace('+','增强')
            text(1730,84+78.46*r,('基准' if not r else '（模型'+mod+'）')+' '+code,26,ha='right')
        vals=[None if v=='x' else float(v) for v in code]
        if j:vals=observed.get(r,vals)
        for c,val in enumerate(vals):
            if val is not None:a.add_patch(Rectangle((c,r),1,1,fc=heat(val),ec=ink,lw=.84))
    for c,lab in enumerate(['工况甲','工况乙','工况丙','工况丁','工况戊']):
        text(x+16+78.5*c,2142,lab,25,rot=45)
a=axis(1754,2209,868,43,(0,1,0,1),0)
a.pcolormesh(np.linspace(0,1,257),[0,1],np.linspace(0,1,256)[None,:],cmap=bar,shading='flat')
for i in range(6):
    a.plot([i/5]*2,[0,-.26],color=ink,lw=1,clip_on=False)
    text(1754+173.6*i,2280,['< 0.0','0.2','0.4','0.6','0.8','> 1'][i],26)
text(2188,2315,'归一化指标',29)
# 虚构数字标志，堆叠高度为相对频次
colors=[11,12,13,14,15,11,12,13,14,15]
paths=[TextPath((0,0),str(i),size=1,prop={'family':'DejaVu Sans','weight':'bold'}) for i in range(10)]
patterns=[
['05130461','0232','2921','57049','3','1','7','48605','754123','62405'],
['19053','0321','2495','52','3','18','75','8460','2549','624'],
['510483','032','294','57','3','1','75','48605','75429','624'],
['0','0','2','5','3','1493','74235','8','7','6025'],
['0','20417','942','57','38','1','7','86','7','62'],
['015943','0327','2947','572','3','184','752','8460','754','6205193']]
dominance=[[.19,.38,.51,.53,1,1,1,.40,.59,.68],[.31,.57,.46,.91,1,.94,.91,.33,.3,.66],[.29,.64,.73,.8,1,1,.88,.42,.45,.61],[1,1,1,1,1,.46,.4,1,1,.59],[1,.42,.5,.75,.65,1,1,.75,1,.83],[.74,.78,.8,.89,1,.81,.79,.78,.85,.53]]
for n,title in enumerate(['xx01x','11011','x101x','11100','x0011','全部选择性目标']):
    r,c=divmod(n,2);x=152+c*1282;y=2421+r*293.5
    a=axis(x,y,1183,209,(0,10,0,1),1.4)
    text(x+592,y-23,title,28)
    if not c:text(74,y+105,'观测次数',27,rot=90)
    top,tick=[(53,20),(46,20),(41,20),(35,20),(12,5),(980,500)][n]
    for i in range(0,top,tick):text(x-37,y+209-i/top*209,str(i),26)
    for k,seq in enumerate(patterns[n]):
        d=dominance[n][k]; weights=np.geomspace(1,.16,max(len(seq)-1,1))
        levels=[d,*((1-d)*weights/weights.sum())]; z=1.
        for char,level in zip(seq,levels):
            z-=level;path=paths[int(char)];bb=path.get_extents()
            trans=Affine2D().translate(-bb.x0,-bb.y0).scale(.95/bb.width,level*.997/bb.height).translate(k+.025,z)
            a.add_patch(PathPatch(path,transform=trans+a.transData,fc=base[colors[int(char)]],ec='none'))
        if r==2:
            text(x+56+118.5*k,3249,str(101+k),26)
            char='0025317876'[k]
            text(x+56+118.5*k,3295,char,34,color=base[colors[int(char)]])
    if r==2:
        text(x-14,3295,'基准',24);text(x+592,3332,'符号位置',28)
# 折带和球形标记由二维几何图元构造
def ribbon(a,pts,width,tint=0,arrow=False):
    knots=np.asarray(pts)
    t=np.linspace(0,len(pts)-1,90)
    curve=CubicSpline(np.arange(len(pts)),knots)
    xy=curve(t);normal=curve(t,1)[:,::-1]*[-1,1]
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    q=t/t[-1]
    thick=width*(.75+.25*np.sin(7*q))
    if arrow:thick*=np.where(q<.77,1.,1.75*(1-q)/.23)
    offset=normal*thick[:,None]/2
    cent=np.array(to_rgb(base[16]))
    strength=np.clip((.142-abs(q-tint))*16,0,1) if tint else np.zeros_like(q)
    grey=np.array([.73,.71,.70])+(.21*np.sin(4*q-1))[:,None]
    rgb=grey*(1-strength[:,None])+cent*strength[:,None]
    for lo,hi,mul in ([(-1,-.38,.68),(-.38,.31,1.09),(.31,1,1)] if not arrow else [(-1,-.85,.74),(-.85,1,1)]):
        l=xy+lo*offset;h=xy+hi*offset
        polys=np.stack([l[:-1],h[:-1],h[1:],l[1:]],axis=1)
        a.add_collection(PolyCollection(polys,facecolors=np.clip(rgb[:-1]*mul,0,1),edgecolors='face',linewidths=.25))
def orb(a,x,y,r,c):
    col=np.asarray(to_rgb(base[c]))
    for i in range(26):
        f=i/26
        color=np.clip(col*(.32+.88*np.sqrt(f))+.51*f**8,0,1)
        a.add_patch(Circle((x+.22*f*r,y-.24*f*r),r*(1-f),fc=color,ec='none'))
tracks=[
[(240,2),(249,54),(261,91),(220,111),(183,98),(170,49),(131,41),(129,83),(93,52),(66,86),(88,146),(128,183),(197,211)],
[(36,112),(1,94),(9,54),(53,44),(73,76),(46,87),(39,115)],
[(22,257),(57,292),(75,331),(107,302),(144,318),(170,317),(161,372),(154,346),(140,319)],
[(267,207),(282,274),(285,327),(259,376),(263,400),(233,388),(202,338),(210,304),(198,245)],
[(241,236),(235,276),(255,321),(224,360),(216,331),(210,292)],
[(57,153),(62,124),(98,71),(92,46),(143,28),(196,36),(209,72),(247,99)]]
strips=[[(40,106),(55,180),(96,262)],[(56,157),(30,203),(14,264)],[(70,139),(139,214),(190,262)],[(107,102),(144,148),(191,183)],[(253,112),(218,210),(209,251)],[(250,128),(264,193),(272,255)],[(124,318),(166,237),(213,139)],[(124,171),(110,227),(103,290)]]
marks=[[(50,296,16),(61,315,16),(108,305,17),(125,314,17),(133,281,16)],[(55,314,16),(107,302,17),(122,333,16),(138,302,16),(102,321,16)],[(53,298,16),(245,248,16),(278,343,17),(259,323,16)],[(56,316,16),(102,312,17),(125,329,16),(139,311,16),(98,326,16)],[(34,57,16),(49,86,16),(61,65,16),(63,146,17),(97,154,16),(247,65,17),(257,44,16),(267,69,16)]]
labels=[[(118,3630,'节点甲 01'),(175,3723,'节点乙 02'),(329,3763,'节点丙 08')],[(643,3674,'节点甲 01'),(708,3732,'节点丙 08'),(881,3761,'节点丁 09')],[(1195,3712,'节点乙 02'),(1559,3622,'节点戊 03'),(1566,3757,'节点己 05')],[(1667,3677,'节点甲 01'),(1732,3739,'节点丙 08'),(1954,3751,'节点丁 09')],[(2140,3402,'节点庚 07'),(2590,3431,'节点辛 10'),(2166,3536,'节点壬 06')]]
for i,name in enumerate(['xx01x','x101x','x0011','11011','11100']):
    x=200+508*i
    a=axis(x-29,3349,353,420,(-29,324,420,0));a.set_axis_off()
    for j,pts in enumerate(tracks):ribbon(a,pts,5,.13 if j==0 else (.56 if (i+j)%3==0 else 0))
    for j,pts in enumerate(strips):ribbon(a,pts,[30,29,18,21,22,18,16,32][j],.69 if (i+j)%4==0 else (.3 if i==1 and j in [1,2,3] else 0),True)
    for u,v,col in marks[i]:orb(a,u,v,22 if i!=4 else 25,col)
    for u,v,label in labels[i]:text(u,v,label,25)
    text(x+147,3819,name,37,True)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

