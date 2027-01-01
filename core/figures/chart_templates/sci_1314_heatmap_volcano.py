# -*- coding: utf-8 -*-
"""多组统计图。数值依据图形估读，密度和信号矩阵用固定种子模拟。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from scipy.ndimage import gaussian_filter1d

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],
                     "axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix",
                     "axes.linewidth":.62,"font.size":9.1,"lines.linewidth":.65,
                     "xtick.major.width":.6,"ytick.major.width":.6,"xtick.major.size":3,"ytick.major.size":3,
                     "xtick.major.pad":3,"ytick.major.pad":3})

def colors():
    default=["#000000","#a46227","#ff9800","#9f1c1e","#bd1e2d","#c1c1c1","#fa1622","#863a99","#114e29","#303399","#ee287c","#6c6d6e","#006639"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal=list(get_palette("auto"))
        default=[pal[i%len(pal)] for i in range(len(default))]
    cm=os.getenv("NMA_FIG_CMAP","").strip()
    blue=LinearSegmentedColormap.from_list("score",["#f7fbff","#d4e5f5","#85bdd9","#398ec1","#08599e","#1c2959"])
    red=LinearSegmentedColormap.from_list("delta",["#1964ac","#4c7cb8","#fbf6f4","#d49590","#a32026"])
    return default,plt.get_cmap(cm) if cm else blue,plt.get_cmap(cm) if cm else red

C,blue,red=colors()
W,H=2167,1731
rng=np.random.default_rng(8855)
fig=plt.figure(figsize=(W/150,H/150))
base=fig.add_axes([0,0,1,1])
base.set(xlim=(0,W),ylim=(H,0))
base.axis("off")

def label(x,y,s,size=19,ha="center",**kw):
    base.text(x,y,s,fontsize=size*.48,ha=ha,va="center",linespacing=1.06,**kw)

def line(x,y,x1,y1,**kw):
    base.plot([x,x1],[y,y1],color="k",**kw)

def axes(x,y,w,h,xlim,ylim,xt=(),yt=(),box=False):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    a.set(xticks=xt,yticks=yt,xlim=xlim,ylim=ylim)
    a.spines[["top","right"]].set_visible(box)
    a.patch.set_alpha(0)
    return a

def legend(x,y,names,cols,dist,r=9,marker="o"):
    for i,(s,c) in enumerate(zip(names,cols)):
        base.scatter(x,y,s=(r*.48)**2,c=[c],edgecolors="k",linewidth=.6,marker=marker)
        label(x+r/2+6,y,s,ha="left")
        x+=dist[i]

def comparison(x,y,s,w):
    label(x,y,s)
    line(x-w/2,y+14,x+w/2,y+14)

for l,(x,y) in zip("abcdefghij",[(0,13),(579,13),(1362,13),(0,449),(885,449),(1341,449),(0,1367),(1130,1367),(1656,1367),(1910,1367)]):
    label(x,y,l,32,"left",weight="bold",fontfamily="DejaVu Sans")

def bars(a,x,vs,i,width=.8,fill=.45,diam=5):
    a.bar(x,np.mean(vs),width,color=1-(1-np.array(to_rgb(C[i])))*fill,edgecolor="k",linewidth=.6)
    a.scatter(x+rng.uniform(-.37,.37,len(vs))*width,vs,s=(diam*.48)**2,color=C[i],edgecolor="k",linewidth=.6,zorder=4)

a=axes(111,80,384,192,(-2.5,17),(-5,30),[],np.arange(-5,31,5))
a.spines.bottom.set_position(("data",0))
label(35,176,"系统内各群体数量\n（相对基准组的标准分）",rotation=90)
groups=["起始群","群组01","群组02","群组03"]
vals=[
 [[-1.6,-.9,-.7,-.5,-.4,.2,.4,.7,1.5],[2.3,3,3.4,3.6,4.5,2.4,2.8,2.2],[0,-.3,2.4,3.1,4.2,5.2,7,8,2.1],[10,10.5,13,13,15.2,17.5,18,17.6,21.5,24,26]],
 [[-1,-.9,-.6,-.3,.4,.8,2,.3],[.9,1.3,1.4,1.8,1.6,3.5,1.2],[2,2.8,3,3.6,4,4.6,5.1,6,7],[1,4.5,5.5,4.6,7.8,8.5,9,14.5,15.4,16.7,23,23.7]],
 [[-1,-.9,-.7,-.5,0,.6,.8,.9,2],[-1,-.6,-.4,-.3,.1,.4,-.2],[.6,1,1.4,1.8,2.2,2.8,3.1,4.3,6.8],[2,3,4,4.5,4.6,5,5.4,6.8,7,9]],
 [[-1.6,-1,0,.2,.6,.9,1.3],[-1.5,-1.4,-.6,.2,.5,4.5],[0,6.5,7,7.2,8.3,9.1,10.9,12.3,13,18,24,28],[5.4,8.3,10.5,12,13.7,15,16.5,17.7,19,21,24,28.2]]]
for j,vs in enumerate(vals):
    for i,v in enumerate(vs):
        bars(a,j*5+i-1.5,v,i,fill=.4)
    x=159+j*99
    label(x,278,groups[j])
    comparison(x-5,38,["<0.0001","<0.0001","0.005","<0.0001"][j],61)
    comparison(x-10,65,["0.054","0.015","0.128","<0.0001"][j],41)
for x in [114,920]:
    legend(x,315,["基准","处理 7 天","处理 15 天","处理 21 天"],C,[80,100,110,0],8)

base.add_patch(FancyBboxPatch((590,48),189,297,boxstyle="round,pad=0,rounding_size=43",fill=False,lw=.65,linestyle=(0,(7,6))))
for i in range(10):
    label(606,77+25*i,"指标%02d"%(i+1)+("（特征%02d）"%(i+1) if i>7 else ""),18,"left")
    if i<6:
        label(688,77+25*i,"指标%02d"%(i+11),18,"left")
label(1075,24,"群组02来源的高响应子群")
for i,vs in enumerate([
    [[0,.01,0,0,0,.02],[.13,.18,.12,.15,.15],[0,.1,.12,.2,.36,.17,.04,.1],[.65,.74,1.34,1.4,1.8,2,2.55,3.7,4.2,4.45]],
    [[0,0,.1,.05,.15,.08],[.08,.18,.09,.13,.2,.05],[.05,.11,.24,.33,.5,.87,1.3,1.7,.32],[1.5,1.6,1.7,1.9,2.65,3,3.8,5.7,6.9,8,8.8]]]):
    x=925+247*i
    b=axes(x,78,128,191,(-.5,3.65),(0,5+5*i),[],np.arange(6)*(i+1))
    for j,v in enumerate(vs):
        bars(b,j,v,j,.6,.5,7.5)
    label(x-68,173,["区域甲和乙的总量\n（×10⁵）","单位体积内的数量\n（×10⁴）"][i],rotation=90)
    comparison(x+63,65,["0.0002","<0.0001"][i],89)
    comparison(x+49,108,["0.7863","0.5512"][i],64)

def violin(a,x,m,s,side,tail=.0,width=.34):
    lo,hi=a.get_ylim()
    u=np.linspace(max(lo,m-4*s),min(hi,m+(4+tail)*s),110)
    t=(u-m)/s
    z=np.exp(-.5*t**2)+.25*np.exp(-.5*((t-1.25)/1.4)**2)
    z+=.45*np.exp(-.5*((t-1.8)/(1.05+tail*.25))**2)*(tail>0)
    z*=np.interp(t,np.linspace(t.min(),t.max(),24),rng.uniform(.83,1.16,24))
    z[[0,-1]]=0
    a.fill_betweenx(u,x,x+side*width*z/z.max(),facecolor=C[5 if side<0 else 4],edgecolor="k",lw=.7)
    if width<.4:
        a.plot([x,x+side*width*.95],[m,m],"k")
names=["群组02","群组03","高响应子群","预备子群","未成熟子群"]
for i,(x,lim,ticks,means,sd) in enumerate([
 (1445,(0,.335),[0,.1,.2,.3],[(.14,.15),(.15,.202),(.16,.216),(.144,.135),(.15,.15)],.023),
 (1695,(.109,.218),[.125,.15,.175,.2],[(.164,.152),(.153,.172),(.153,.162),(.144,.145),(.143,.139)],.0078),
 (1932,(0,.85),[0,.25,.5,.75],[(.14,.16),(.33,.24),(.38,.21),(.16,.13),(.12,.12)],.057)]):
    a=axes(x,63,134,207,(-.5,4.5),lim,range(5),ticks)
    a.set_xticklabels(names,rotation=90)
    if i==1:
        a.set_yticklabels([f"{v:.3f}" for v in ticks])
    label(x+60,29,["状态甲\n响应","状态乙\n响应","激励信号\n响应"][i])
    for j,p in enumerate(means):
        for side,m in zip([-1,1],p):
            violin(a,j,m,sd*[1.13,.98,1.25,.85,.9][j]*(1.52 if i==2 and j in [1,2] else 1),side)
    for dx in [54,83]:
        label(x+dx,98,"<0.0001",18,rotation=90)
label(1377,171,"归一化得分",rotation=90)
legend(2100,79,["基准"],[C[5]],[0],10)
legend(2100,103,["处理"],[C[4]],[0],10)

# d 频率分布与各次观测
dots=[
([[1.02,.84,.94,1.14,1.21],[1.14,1.39,1.65,1.98,2.08]],(.52,2.5),[1,1.5,2,2.5],"0.0117"),
([[1.12,1.23,1.35,1.36,1.45],[1.45,1.6,1.8,1.84,2.02]],(.75,2.5),[1,1.5,2,2.5],"0.0049"),
([[.70,.73,.82,.95,.96],[.62,.66,.65,.75,.85]],(.27,1.21),[.4,.6,.8,1,1.2],"0.0884"),
([[2.11,2.13,2.15,2.22,2.33],[2.3,2.36,2.57,2.96,3.16]],(1.1,4),np.arange(1.5,4.1,.5),"0.0268"),
([[2.08,2.09,2.1,2.14,2.24],[2.22,2.33,2.59,2.61,2.78]],(.5,4),[1,2,3,4],"0.0085"),
([[1.83,1.95,2.01,2.04,2.1],[2.02,2.15,2.66,2.9,2.91]],(1.1,4),np.arange(1.5,4.1,.5),"0.0212"),
([[.35,.39,.55,.82,1.23],[.84,.94,1.24,1.6,1.84]],(-.4,2.5),np.arange(0,2.6,.5),"0.0375"),
([[.47,.49,.53,1.07,1.47],[1.29,1.36,1.58,1.64,2.38]],(-.4,2.5),np.arange(0,2.6,.5),"0.0168"),
([[.29,.55,1.05,1.34,1.68],[1.28,1.58,1.66,1.74,2.02]],(-.4,2.5),np.arange(0,2.6,.5),"0.0627")]
for j,s in enumerate([groups[2],"高响应\n子群","高活性\n子群"]):
    label([397,552,761][j],466,s)
for i,y in enumerate([497,711,932]):
    a=axes(60,y,142,142,(0,1),(0,1.06),[[.31,.65,.92],[.16,.4,.65,.87],[.18,.44,.7,.92]][i])
    a.set_xticklabels([["0","10⁴","10⁵"],["0","10³","10⁴","10⁵"],["0","10³","10⁴","10⁵"]][i])
    a.set_xticks(np.linspace(.01,.99,28),minor=True)
    a.tick_params(which="minor",length=1)
    label(36,y+71,"相对频率",rotation=90)
    label(132,y+192,"通道%02d · 信号%02d"%(i+1,i+1))
    u=np.linspace(0,1,170)
    curves=[
        [[(.31,.015,.95)],[(.34,.019,.83),(.43,.08,.27),(.57,.064,.21)],[(.34,.021,.82),(.42,.087,.31),(.535,.055,.06)]],
        [[(.20,.023,.96),(.25,.028,.13)],[(.285,.045,.89),(.37,.05,.27),(.60,.076,.13)],[(.27,.042,.95),(.35,.04,.15),(.56,.09,.055)]],
        [[(.19,.023,.95),(.245,.05,.15)],[(.48,.059,.64),(.493,.012,.31),(.68,.043,.57),(.59,.035,.21)],[(.48,.055,.72),(.48,.016,.25),(.63,.061,.17)]]]
    for k,parts in enumerate(curves[i]):
        v=sum(h*np.exp(-.5*((u-m)/s)**2) for m,s,h in parts)
        v*=1+.035*gaussian_filter1d(rng.normal(size=u.size),1)
        c=["#cccccc",C[6],C[0]][k]
        a.fill_between(u,v,color=c,alpha=[.35,.26,.07][k])
        a.plot(u,v,color=c,ls="--" if not k else "-",lw=.6)
    a.errorbar(.7,.06,xerr=[.24,.23,.18][i],capsize=2,color="k")
    for k,t in enumerate([["1,358","2,020"],["208","277"],["1,072","2,380"]][i]):
        label(197,y+16+24*k,t,19,"right",color=[C[0],C[6]][k])
    for j,x in enumerate([338,505,709]):
        pair,lim,ticks,p=dots[3*i+j]
        a=axes(x,y+9,103,155,(-.74,1.74),lim,[],ticks)
        a.set_yticklabels([f"{t:.1f}" for t in ticks])
        for k,v in enumerate(pair):
            a.scatter(k+np.array([-.19,.19,.0,.18,-.19]),v,s=14,facecolor=["white",C[3]][k],edgecolor="k",lw=.6,zorder=3)
            a.plot([k-.27,k+.27],[np.mean(v)]*2,"k")
        comparison(x+62,y+([12,21,21] if i==0 else [17,27,28] if i==1 else [7,-11,5])[j],p,36)
        if j==0 or i==0 and j==2:
            label(x-70,y+86,"平均强度（×10"+("⁴" if j==2 else ["³","²","³"][i])+"）",rotation=90)
legend(476,1128,["基准","处理"],["white",C[3]],[122,0],12)

# e 直接以差值和显著性表示点，标注为通用编号
clouds=[
[(1053,514,7,1),(1053,536,9,2),(1054,548,9,3),(1069,573,7,4),(1051,613,7,5),(1043,658,7,6),(1043,682,7,7),(1057,696,7,8),(1066,652,7,9),(1069,659,9,10),(1071,678,8,11),
(1204,531,8,12),(1189,556,8,13),(1178,566,0,14),(1177,578,8,15),(1170,578,6,16),(1166,587,6,17),(1168,601,6,18),(1166,647,6,19),(1149,655,6,20),(1135,666,7,21),(1139,678,6,22),(1128,681,8,23),(1149,691,8,24),(1133,693,9,25),(1141,709,6,26),(1132,705,9,27)],
[(1054,899,7,1),(1067,928,7,4),(1053,931,9,3),(1061,938,9,2),(1037,980,7,7),(1049,989,7,5),(1070,1010,7,10),(1041,1024,7,8),(1073,1022,9,25),(1051,1031,7,9),(1076,1041,7,6),(1073,1060,0,28),(1060,1070,8,29),
(1194,859,0,13),(1183,866,8,19),(1201,871,8,12),(1179,879,6,16),(1195,877,6,17),(1162,972,6,18),(1141,982,6,30),(1147,996,7,21),(1152,1008,6,22),(1155,1019,6,20),(1133,1039,6,31),(1129,1054,8,32),(1135,1065,6,26),(1115,1073,6,33),(1135,1080,8,23)]]
for i,y in enumerate([477,854]):
    lim=.4+.1*i
    a=axes(974,y,250,250,(-lim,lim),(0,40),[-.4,-.2,0,.2,.4],range(0,41,10))
    a.set_xticklabels(["-0.4","-0.2","0","0.2","0.4"])
    for k in [-1,1]:
        a.axvline(.038*k,color=".5",ls=(0,(10,4)))
        t=rng.uniform(.04,.085 if not i else .11,60)
        a.scatter(k*t,(t-.028)*rng.uniform(20,110,t.size)+rng.uniform(0,1,t.size),color=".6",alpha=.75,s=13,lw=0)
    label(1097,y-23-i*10,groups[2+i])
    label(1098,y+305,"均值差（处理 − 基准）")
    label(906,y+133,"$-\\log_{10}$［假发现率］",rotation=90)
    for k in [-1,1]:
        records=sorted([rec for rec in clouds[i] if (rec[0]-1099)*k>0],key=lambda v:v[1])
        last=y-23
        for idx,(x0,y0,c,n) in enumerate(records):
            a.scatter((x0-1099)*lim/125,(y+250-y0)*.16,s=33,c=C[c],lw=0,clip_on=False)
            step=19 if len(records)<14 else 17.5
            yp=min(y+238-(len(records)-idx-1)*step,max(last+step,y0-3))
            xp=min(x0-10,1031) if k<0 else max(x0+10,1190)
            if k>0 and len(records)>14 and idx in (0,2,4):
                xp+=28
            if abs(yp-y0)>10 or abs(xp-x0)>27:
                base.plot([x0,xp],[y0,yp],lw=.36,color=".6")
            label(xp,yp,"项%02d"%n,15 if len(records)>14 else 16,"right" if k<0 else "left",style="italic")
            last=yp
label(883,1193,"指标所属功能类别",19,"left")
for i,t in enumerate(["综合状态响应","信号调节","系统激活","分化与发展"]):
    legend(888+213*(i%2),1219+i//2*48,[t],[C[6+i]],[0],11)
# f 分组强度矩阵，按峰值从高到低排列
label(1573,474,"信号03 区域汇总")
u=np.linspace(-1,1,60)
blocks=[(578,84),(673,205),(888,238)]
for j,x in enumerate([1378,1481,1584,1687]):
    a=axes(x,494,82,75,(-1,1),(-.4,9.6),[-1,1],[0,2,4,6,8],True)
    a.set_xticklabels([])
    a.tick_params(axis='y',labelsize=7.1)
    if j:
        a.set_yticklabels([])
    for i,(y,h) in enumerate(blocks):
        low,high=[[(0,.56),(5.25,8.2),(.6,2.85),(5.8,8.75)],[(1.42,3.17),(5.2,8.3),(3.9,6.65),(6.05,9.17)],[(2.55,4.4),(7.35,9.15),(2.9,4.47),(5.94,8.65)]][i][j]
        profile=low+(high-low)*np.exp(-.5*(u/.51)**2)
        if j==3:
            profile+=.4*np.cos(10*u+2.8)
        a.plot(u,profile+gaussian_filter1d(rng.normal(0,.18,u.size),1.5),color=C[10+i],lw=.58)
        b=axes(x,y,82,h,(-500,500),(0,1),[-500,500] if i==2 else [],[],True)
        n=h
        s=np.linspace(0,1,n)[:,None]
        mean=np.array([[8,21,10,24],[14,24,24,25],[13,27,24,29]])[i,j]
        offsets=rng.normal(0,.34,(n,1))
        amp=mean*np.exp(-s*[3.5,2.85,3.35][i])*rng.gamma(2.4,.44,(n,1))
        mat=amp*(.34+.66*np.exp(-.5*((u-offsets)/.64)**2))
        mat+=gaussian_filter1d(rng.normal(0,.8+mean/8,(n,len(u))),1.55,axis=1)
        b.pcolormesh(np.linspace(-500,500,61),np.linspace(1,0,n+1),mat,cmap=blue,vmin=0,vmax=31,shading="flat",linewidth=0)
        if i==2:
            b.set_xticklabels(["−500","+500"],rotation=90)
    label(x+41,1253,["基准","处理"][j%2],rotation=90)
for k,(y,h) in enumerate(blocks):
    base.add_patch(Rectangle((1342,y+1),24,h,fc=C[10+k],ec="none"))
a=axes(1793,578,22,548,(0,1),(0,30.7),[],range(0,31,5),True)
a.pcolormesh([0,1],np.linspace(0,30.7,257),np.arange(256)[:,None],cmap=blue)
a.yaxis.tick_right()
for k in [0,1]:
    line(1403+192*k,1288,1545+212*k,1288)
    label(1474+201*k,1310,[groups[2],"高响应子群"][k])
label(1573,1208,"距峰顶的距离（单位）")
for k,p in enumerate([[(1846,636),(1873,525),(1873,835),(1865,703)],[(1845,1005),(1872,887),(1872,1140)]]):
    base.add_patch(Polygon(p,fc=C[10+k*2],alpha=.2,ec="none"))
for x,y,seq in [(1882,498,[41,42,43,44,45,46,47,48,49,50,51]),(1984,571,[52,53,54,55,56,57,58,59,60,61,62,63,64,65]),(1882,893,list(range(66,78)))]:
    for j,n in enumerate(seq):
        label(x,y+25*j,"指标%02d"%n,19,"left",style="italic")

# g 表中双色深浅由可见色阶估计
label(514,1423,"信号03 关联区域得分")
label(104,1464,groups[2],19,"right")
label(104,1502,"响应子群",19,"right")
score=[
[[1.5,1.5,.67,1.5,1.13,1.5,1.5,.69,.99,.92],[1.5,1.5,.47,.32,-.33,1.5,1.5,.5,.36,-.1]],
[[.8,.79,.36,1.14,.66,1.5,.44,.64],[.36,.16,-.09,.38,.39,0,.27,.35]],
[[1.5,1.03,.68,.46,1.5,.46],[.42,.44,.06,.05,1.42,-.08]],
[[-.61,.94,.93,-1.36,-.94,-.26,-.62,-1.47],[-.36,-.79,-.77,-1.48,-.8,-.63,-.78,-.71]]]
ids=[52,53,78,54,79,55,56,59,60,61,46,47,50,48,80,42,41,81,69,66,82,67,68,83,84,85,86,87,88,89,90,91]
for x,mat in zip([112,389,611,782],score):
    for j in range(len(mat[0])):
        for i in range(2):
            base.add_patch(Rectangle((x+j*27,1448+34*i),27,34,fc=red(.5+mat[i][j]/3),ec="k",lw=.6))
        label(x+j*27+11,1558,"指标%02d"%ids.pop(0),18,rotation=80,style="italic")
label(1053,1410,"$\\log_2$［倍数］\n（处理比基准）")
a=axes(1069,1450,17,136,(0,1),(-1.5,1.5),[],np.arange(-1.5,1.6,.5))
a.spines[:].set_visible(False)
a.pcolormesh([0,1],np.linspace(-1.5,1.5,151),np.arange(150)[:,None],cmap=red)
a.tick_params(direction="in",length=5)

# h 独立观测及均值
for i,(x,lim,vs,p) in enumerate([
(1241,.04,[[.001,.0028,.0057],[.006,.0076,.0125,.0146,.017,.019,.022,.028,.029,.031,.031,.034]],"<0.001"),
(1407,.1,[[.019,.03,.032],[.013,.021,.026,.045,.05,.055,.064,.067,.068,.069,.072,.093]],"0.006"),
(1561,.08,[[.003,.005,.006],[.006,.008,.011,.015,.023,.024,.028,.029,.034,.045,.052,.066]],"<0.001")]):
    a=axes(x,1430,81,162,(-.66,1.62),(0,lim),[],np.linspace(0,lim,6 if i==1 else 5))
    label(x+41,1384,["起始群","过渡群",groups[2]][i])
    for j,v in enumerate(vs):
        a.bar(j,np.mean(v),.59,color=["white",C[4]][j],ec="k",lw=.6)
        a.scatter(j+rng.uniform(-.23,.23,len(v)),v,s=14,c="k",lw=0)
    top=1.01 if i==1 else .96
    a.plot([0,0,1,1],[max(vs[0])+lim*.08,lim*top,lim*top,max(vs[1])+lim*.05],color="k",clip_on=False)
    label(x+42,1415 if i==1 else 1422,p)
label(1147,1510,"占样本总量\n的比例",rotation=90)
legend(1345,1626,["对照组","实验组"],["white",C[4]],[96,0],12,"s")

# i、j 左右半分布
for i,x in enumerate([1749,2022]):
    lim=[.183,.032][i]
    a=axes(x,1405,115 if not i else 110,219,(-.6,2.6),(-lim*.05,lim),range(3),np.arange(4)*[.05,.01][i])
    a.set_xticklabels(["起始群","中间群","响应子群"],rotation=90)
    for j in range(3):
        for k in range(2):
            m=[[.051,.048,.062],[.0019,.0031,.0022]][i]
            violin(a,j,m[j]+k*(.0007 if i else .002),([.00082,.00112,.00094][j]*(1+1.45*k) if i else .018+.002*j),2*k-1,tail=(5+3*k if i else 0),width=(.49-.25*k if i else .46))
        label(x+37+j*37,1441,[["<0.0001","0.5190","0.0105"],["<0.0001"]*3][i][j],18,rotation=90)
    label(x-84,1513,["归一化得分","区域05\n综合得分"][i],rotation=90)
    legend([1715,1974][i],1376,["对照组","实验组"],[C[5],C[4]],[82,0],12)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.015,facecolor="#FFFFFF")
plt.close(fig)
