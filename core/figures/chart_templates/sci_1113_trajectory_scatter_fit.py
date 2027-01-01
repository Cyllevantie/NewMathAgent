# -*- coding: utf-8 -*-
"""协同任务示意与统计图。数据由图形估读或模拟，仅供版式展示。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, FancyArrowPatch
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
plt.rcParams.update({"axes.linewidth":.68,"text.color":"#241f20","axes.edgecolor":"#241f20"})
rng=np.random.default_rng(8643)
colors=['#bd1827','#005fac','#36b6c5','#ff8955','#159b52','#dd3546','#f0979b','#78cef3','#a7d5a0','#c1a5cc','#986cb0','#4eaf55','#333333','#e5e6e6','#686868']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
if os.getenv('NMA_FIG_CMAP'):
    cm=plt.get_cmap(os.getenv('NMA_FIG_CMAP'))
    colors[6:10]=cm([.22,.48,.73,.89])
    colors[13]=cm(.75)
red,blue,cyan,orange,green,err,pink,sky,mint,lilac,purple,leaf,ink,gray,dark=colors
W,H=2164,1975
fig=plt.figure(figsize=(W/144,H/144))
bg=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
bg.axis('off')
def txt(x,y,s,n=23,align='center',**kw):
    fig.text(x/W,1-y/H,s,ha=align,va='center',fontsize=n/2,**kw)
def seg(x,y,u,v,c=ink,w=.7,**kw):
    bg.plot([x,u],[y,v],color=c,lw=w,**kw)
def key(x,y,s,c,style='o',size=5):
    if style in ['-','--']:
        seg(x-18,y,x+18,y,c,1.35,ls=style)
    bg.plot(x,y,marker='o' if style in ['-','--'] else style,ms=size,color=c,mew=0)
    txt(x+27 if style in ['-','--'] else x+16,y,s,22,'left')
def panel(x,y,u,v,xlim,ylim,xt,yt,xlab='',ylab='',fmt=False,log=False):
    a=fig.add_axes([x/W,1-v/H,(u-x)/W,(v-y)/H])
    a.spines[['top','right']].set_visible(False)
    if log:a.set_yscale('log')
    a.set(xlim=xlim,ylim=ylim)
    a.set_xticks(xt,[f'{t:.1f}' if t==1 else f'{t:g}' for t in xt])
    a.set_yticks(yt,[f'{t:.1f}' if fmt and t else f'{t:g}' for t in yt])
    a.minorticks_off()
    a.tick_params(labelsize=11.6,length=4,width=.65,pad=4,colors='#241f20')
    if xlab:txt((x+u)/2,v+65,xlab)
    if ylab:txt(x-78,(y+v)/2,ylab,rotation=90)
    return a
for ch,x,y in zip('abcdefghijklmnopqr',[1,511,858,1,423,855,1287,1728,1,423,855,1287,1728,1,445,850,1297,1731],[14]*3+[590]*5+[1031]*5+[1502]*5):
    txt(x,y,ch,32,'left',weight='black',family='DejaVu Sans')
# 两个移动单元与四个工位
def unit(x,y,angle,c):
    d=np.deg2rad(angle)
    t=np.linspace(0,51,50)
    bg.plot(x-(21+t)*np.cos(d)-6*np.sin(t/9)*np.sin(d),y-(21+t)*np.sin(d)+6*np.sin(t/9)*np.cos(d),lw=1.4,color=c)
    bg.add_patch(Ellipse((x,y),44,21,angle=angle,fc=c,ec='#86817d',lw=1.1))
    bg.plot(x+21*np.cos(d),y+21*np.sin(d),marker=(3,0,-90-angle),ms=6,color=c)
    bg.plot(x+12*np.cos(d),y+12*np.sin(d),'o',ms=2,color='white')
for k,(x,y) in enumerate([(14,40),(259,40),(13,284),(259,284)]):
    bg.add_patch(Rectangle((x,y),188,188,fill=False,lw=1.15))
    for h in (69,97):
        for i,(dx,dy,w,hg) in enumerate([(h,0,24,14),(h,174,24,14),(0,h,14,24),(174,h,14,24)]):
            active=k==2 and i in (0,3)
            bg.add_patch(Rectangle((x+dx,y+dy),w,hg,fc='#ecdaba' if active else 'white',ec='#985523' if active else 'black',lw=1.1))
    bg.plot(x+94,y+94,'o',mfc='white',mec=ink,ms=6,mew=1.25)
    txt(x+175 if k!=3 else x+16,y+173 if k<2 else y+25,['1','3','2','3′'][k],19)
for x,y,d in [(91,101,10),(416,113,15),(104,346,8),(372,315,-98)]:unit(x,y,d,'#b0aaa6')
for x,y,d in [(77,163,-38),(416,149,-7),(97,395,-50),(416,395,-9)]:unit(x,y,d,'#dedede')
for x,y in [(461,119),(461,155),(366,270),(463,394)]:
    bg.plot(x,y,'o',color=sky,ms=9)
    bg.plot(x,y-7,'^',color=sky,ms=8)
    if y>200:bg.plot(x,y-4,'x',color='red',mew=3.6,ms=11)
for x,y,u,v in [(109,231,109,280),(207,280,249,240),(207,301,257,301),(136,165,114,140)]:
    bg.add_patch(FancyArrowPatch((x,y),(u,v),arrowstyle='Simple,head_width=7,head_length=8,tail_width=0.7',color=ink,lw=0))
for x,y,s in [(61,68,'试次间隔'),(151,189,'启动点'),(395,192,'正确'),(61,317,'试次开始'),(405,440,'错误')]:txt(x,y,s,18)
a=panel(610,161,813,429,(0,50),(0,1),[0,20,40],np.arange(6)/5,'达标天数','累计配对比例',True)
for i,(c,n,q) in enumerate([(red,62,[5,8,9,10,10,11,13,15,19,26,32,45]),(blue,27,[7,9,10,12,14,16,19,22,25,31,36,49])]):
    p=np.linspace(.02,1-i*.037,n)
    a.plot(np.round(np.interp(p,[0,.1,.2,.3,.4,.5,.6,.7,.8,.9,.96,1],q)+np.linspace(.1,.4,n)),p,color=c,lw=1.6)
    seg(565,60+37*i,588,60+37*i,c,1.55)
    txt(597,60+37*i,['甲类配对（62）','乙类配对（27）'][i],22,'left')
seg(818,151,818,182)
txt(831,170,'*')
txt(738,409,'*$P$ = 0.023')
a=panel(960,48,2008,428,(0,212),(.7,800),[0,100,200],[1,10,100],'试次编号（已排序）','时间（帧）',log=True)
x=np.arange(1,212)
first=np.interp(x,[1,11,12,15,16,30,52,62,63,75,76,81,86,92,93,118,150,170,188,198,211],[10,31,1,1,4,13,27,176,9,15,5,7,20,300,7,12,13,15,19,39,120])
second=first*rng.lognormal(1.02,.55,len(x))
second[62:75]=1
second[75:81]=[5,6,6,6,7,9]
second[92:]=first[92:]*np.tile(np.linspace(1.15,5,20),6)[:119] * np.linspace(1,.47,119)
second[[40,43,52,160,172,177,184,188,195,207]]=[75,81,70,77,290,65,133,72,137,185]
for y,c,mask in [(first,orange,np.zeros(211,bool)),(second,cyan,np.zeros(211,bool))]:
    mask[:11]=True
    mask[75:92]=True
    mask[[61,209,210]]=True
    a.scatter(x,y,s=8.6,c=np.where(mask,cyan if c==orange else orange,c),lw=0)
for j in [0.5,11.4,62.45,92.45]:a.axvline(j,c=dark,lw=.65)
for j in x:
    a.add_patch(Rectangle((j-.48,690),.96,109,fc=err if j in [3,5,13,14,63,67,72,73,75,76,79,80,110,128,131,188] else green,lw=0))
    a.fill([j-.47,j,j+.47],[.75,.995,.75],color=cyan if j<=62 else orange,lw=0)
for j in range(2):
    y=344+35*j
    for xx,ss,cc,mm in [(1436,['正确','错误'],[green,err],'s'),(1597,['单元一发起','单元二发起'],[cyan,orange],'^'),(1823,['单元一到达','单元二到达'],[cyan,orange],'o')]:
        a.plot(xx/W,1-y/H,mm,color=cc[j],ms=6,transform=fig.transFigure)
        txt(xx+17,y,ss[j],22,'left')
    b=panel(2096,128+j*208,2146,220+j*208,(-.2,2.2),(0,1),[],[0,1])
    b.bar([.6,1.3],[[.29,.71],[.18,.76]][j],width=.57,color=[cyan,orange],ec=ink,lw=.5)
    txt(2044,174+208*j,['发起比例','主导比例'][j],22,rotation=90)
    for m in [1,2]:txt(2088+m*22,238+208*j,str(m),18)
txt(630,539,'训练过程中角色差异的形成（示例配对一）')
seg(13,562,1247,562)
txt(1760,539,'角色差异与协作表现的相关性')
a=panel(92,657,349,914,(0,15),(0,1.05),[0,5,10,15],[0,.5,1],'训练天数','试次比例',True)
for i,(ys,style,c,label) in enumerate([([49,54,47,49,64,45,48,54,58,53,63,74,73,85,80,81],'-',orange,'单元二主导的试次'),([48,39,55,48,64,44,51,66,64,59,51,52,59,34,31,38],'--',orange,'单元二发起的试次'),([40,48,44,49,50,49,55,61,56,63,72,71,81,83,80],'-','#888888','协作率')]):
    a.plot(np.linspace(1,15,len(ys)),np.array(ys)/100,ls=style,marker='o',color=c,ms=2.5,lw=1)
    key(119,606+i*32,label,c,style,3.4)
def dots(ax,x,y,c=gray,s=29):
    ax.scatter(x,y,s=s,fc=c,ec=ink,lw=.22,zorder=3)
for i,(left,right,xx) in enumerate([(521,808,[.018,.036,.076,.055,.09,.071,.117,.165,.276,.318,.483,.501,.607,.614,.719]),(952,1243,[.018,.084,.14,.04,.311,.085,.311,.275,.045,.179,.24,.293,.083,.183,.377])]):
    a=panel(left,615,right,914,(-.05,.8) if not i else (-.03,.4),(.36,.92),[0,.2,.4,.6] if not i else [0,.2,.4],np.arange(4,10)/10,['主导差异','发起差异'][i],'协作率')
    yy=[.40,.445,.485,.487,.505,.558,.549,.604,.628,.49,.708,.715,.829,.799,.812] if not i else [.40,.446,.486,.488,.49,.506,.55,.60,.63,.56,.80,.814,.715,.708,.83]
    dots(a,xx,yy)
    a.plot(*([ [.02,.72],[.46,.84] ] if not i else [[.015,.378],[.51,.723]]),color=ink,lw=2)
    txt(left+7,636,['$R$ = 0.93','$R$ = 0.50'][i],24,'left')
    txt(left+7,671,['$P$ = 3.5 × 10$^{-7}$','$P$ = 0.056'][i],24,'left')
# 多组配对的观测云与示意拟合线
for i,(x0,y0,x1,y1,limx,limy,xl,yl,p) in enumerate([
    (1383,600,1694,914,(-.03,.88),(.17,1.03),'主导差异','协作率','4.4 × 10$^{-35}$'),
    (1825,600,2138,914,(-.03,1.03),(.17,1.03),'发起差异','协作率','0.0016'),
    (521,1087,826,1393,(.22,1.03),(.22,1.03),'跟随方主导的试次','主导方主导的试次','3.4 × 10$^{-12}$'),
    (952,1087,1258,1393,(.11,1.03),(.11,1.03),'响应方发起的试次','发起方发起的试次','2.0 × 10$^{-4}$')]):
    tick=[[0,.2,.4,.6,.8],[0,.5,1],[.4,.6,.8,1],[.2,.4,.6,.8,1]][i]
    a=panel(x0,y0,x1,y1,limx,limy,tick,[.4,.6,.8,1] if i==2 else [.2,.4,.6,.8,1],xl,yl,True)
    txt(x0+8,y0-21 if i>=2 else y0-3,'$P$ = '+p,24,'left')
    for j in range(34):
        if i<2:
            x=rng.beta(1,2.6,18)*.88 if not i else np.clip(rng.normal(rng.uniform(.15,.85),.24,18),.002,1)
            b=rng.uniform(.38,.8)
            m=(.91-b)/.87+rng.normal(0,.07) if not i else rng.uniform(.4,.9)-b+rng.normal(0,.13)
            y=b+m*x+rng.normal(0,.051,len(x))
        else:
            x=np.clip(rng.normal(.62,.145,18),limx[0],1)
            m=rng.normal([.82,.53][i-2],.255)
            b=rng.uniform(.55,.78)-m*.58
            y=b+m*x+rng.normal(0,.085,len(x))
        dots(a,x,np.clip(y,.27,.995))
        line=np.array([min(x),max(x)])
        a.plot(line,b+m*line,c=ink,lw=.56,zorder=4)
    if i<2:a.plot([0,[.87,1][i]],[[.59,.9],[.65,.69]][i],c=ink,lw=2.1,zorder=5)
    else:a.plot(limx,limx,c='red',ls=(0,(4,4)),lw=1,zorder=5)
    if i==0:
        for j,lab in enumerate(['单个配对','合并结果']):
            a.plot([.19,.29],[.315-j*.09]*2,c=ink,lw=.65+j*1.4,zorder=5)
            txt(1491,860+32*j,lab,22,'left',bbox=dict(fc='white',ec='none',pad=.2))
a=panel(92,1087,399,1393,(-.03,.92),(0,55),[0,.2,.4,.6,.8],[0,10,20,30,40,50],'达标时的差异','达标天数')
txt(99,1065,'$R$ = −0.57, $P$ = 1.3 × 10$^{-4}$',23,'left')
for j,(c,xx,yy) in enumerate([(pink,[.01,.08,.21,.25,.29,.30,.32,.33,.34,.42,.44,.45,.53,.55,.545,.56,.59,.62,.63,.64,.65,.66,.67,.69,.73,.8,.805,.85,.87],[51,21,43,22,10,33,18,8,30,26,22,14,11,9,10,11,12,15,17,19,8,9,8,6,14,8,6,11,7]),(sky,[.055,.13,.19,.25,.38,.43,.5,.65,.68,.7,.865],[19,23,23,12,15,17,13,13,36,26,5])]):
    a.scatter(xx,yy,c=c,s=31,lw=0)
    a.plot(.4,52-5.5*j,'o',c=c,ms=5)
    txt(253,1102+31*j,['甲类配对','乙类配对'][j],22,'left')
a.plot([.01,.87],[29,7.5],c='#241f20',lw=2.1)
a=panel(1383,1087,1686,1393,(0,32),(.4,1),[10,20,30],[.4,.6,.8,1],'训练充分的配对（已排序）','主导方主导的试次比例',True)
means=[.94,.92,.91,.90,.87,.85,.84,.84,.83,.82,.80,.785,.78,.775,.76,.75,.745,.74,.73,.70,.68,.63,.55,.94,.875,.82,.81,.72,.69,.63]
for j,m in enumerate(means):
    col,fill=(red,pink) if j<23 else (blue,sky)
    y=np.clip(rng.normal(m,.045+j%6*.007,14),.42,.99)
    a.scatter([j+1]*len(y),y,s=15,color=fill,ec=col,lw=.18)
    a.errorbar(j+1,m,yerr=.014+j%6*.003,c=col,fmt='o',ms=4,lw=1,capsize=2)
key(1440,1066,'甲类',pink, size=4)
key(1554,1066,'乙类',sky, size=4)
txt(1389,1348,'$P$ < 4.1 × 10$^{-4}$',22,'left')
txt(1389,1376,'所有配对均成立',20,'left')
for i,(l,t,r,b) in enumerate([(1825,1087,2138,1393),(93,1568,406,1882),(958,1561,1275,1877),(1823,1568,2136,1879)]):
    a=panel(l,t,r,b,(-.03,1.03) if i<2 else (0,1.01),(-.03,1.01) if i<2 else (0,1),[0,.5,1],[0,.5,1],['主导试次比例','主导试次比例','原配对中的主导比例','单元一主导比例'][i],['发起试次比例','发起试次比例','换配后主导比例','单元二主导比例'][i],True)
    a.axhline(.5,c=dark,lw=1.15,ls=(0,(3,4)))
    a.axvline(.5,c=dark,lw=1.15,ls=(0,(3,4)))
    if i<2:
        for j,s in enumerate(['跟随方','主导方']):
            txt(l+79+j*148,t-19 if not i else t-8,s)
            txt(r+13,t+68+156*j,['发起方','响应方'][j],21,rotation=90)
    if i==0:
        for j,c in enumerate([mint,lilac]):
            xx=rng.uniform(.05,.42,30)+j*.55
            yy=np.r_[rng.uniform(.6,1,16),rng.uniform(0,.4,14)]
            dots(a,xx,yy,c)
    if i==1:
        dots(a,[.05,.07,.1,.225,.33,.36,.235,.22,.30,.30,.395,.77,.78,.79,.84],[.98,.935,.92,.98,.79,.88,.32,.21,.38,.30,.33,.14,.04,.11,.89],pink)
        dots(a,[.07,.18,.38,.36,.84,.85,.72],[.66,.97,.78,.265,.27,.3,.96],sky)
    if i==2:
        dots(a,[.065,.07,.1,.125,.186,.225,.23,.24,.28,.3,.33,.33,.36,.38],[.47,.12,.2,.05,.2,.19,.09,.72,.26,.21,.25,.32,.37,.07],mint)
        dots(a,[.6,.63,.66,.665,.67,.7,.73,.75,.785,.82,.86,.89,.93,.94],[.92,.59,.76,.74,.67,.7,.21,.9,.8,.69,.95,.77,.85,.51],lilac)
        key(975,1521,'主导方',purple)
        key(975,1552,'跟随方',leaf)
    if i==3:
        a.plot([0,1],[1,0],ls=(0,(4,4)),color='red',lw=1)
        for k,(c,points) in enumerate([(purple,[(.57,.62,.65),(.72,.67,.86),(.75,.55,.76),(.82,.9,.53),(.87,.74,.95),(.94,.77,.63),(.92,.83,.87),(.83,.68,.9)]),(leaf,[(.07,.23,.81),(.13,.26,.73),(.14,.38,.76),(.18,.18,.64),(.17,.1,.84),(.28,.45,.61),(.28,.33,.75),(.43,.38,.54)])]):
            for xx,yy,end in points:
                a.plot(xx,yy,'o',ms=6,mew=1.55,mfc='none',mec=c)
                a.arrow(xx,yy,end-xx,1-end-yy,color=c,width=.003,head_width=.035,head_length=.042,length_includes_head=True)
            bg.plot(1844,1520+k*32,'o',ms=6,mfc='none',mec=c)
            txt(1860,1520+k*32,['原主导方','原跟随方'][k],22,'left')
a=panel(528,1612,813,1880,(0,5.1),(0,16),[],[0,5,10,15],'','主导方数量')
bottom=np.array([4,5,6,4])
a.bar([1,2,3,4],bottom,width=.5,color=dark,ec=ink,lw=.65)
a.bar([1,2,3,4],14-bottom,bottom=bottom,width=.5,color=gray,ec=ink,lw=.65)
for j,s in enumerate(['阶段二','阶段三','四前期','四后期']):
    txt(569+j*56,1924,s,20,rotation=45)
for j,s in enumerate(['次要角色','优势角色']):
    bg.add_patch(Rectangle((553,1569+j*35),23,23,fc=[gray,dark][j],ec=ink,lw=.7))
    txt(587,1581+j*35,s,22,'left')
a=panel(1393,1562,1703,1879,(0,50),(0,1),[0,20,40],[0,.2,.4,.6,.8,1],'达标天数','累计配对比例',True)
for j,days in enumerate([[3,4,6,7,8,9,10,13,14,18,18,21,32,33,43,50],[1,1,1,1,1,1,2,2,3,3,8,8,8,9,12,23]]):
    a.plot(days,np.arange(1,17)/16,marker='o',ls=['-',':'][j],color=ink,lw=2,ms=3.2,clip_on=False)
    a.plot([15.5,20.5],[.395-j*.13]*2,ls=['-',':'][j],c=ink,lw=2)
    a.plot(18,.395-j*.13,'o',c=ink,ms=3.2)
    txt(1532,1753+j*40,['原配对','换配后'][j],22,'left')
a.plot([45.5,45.5],[.28,.40],c=ink,lw=.65)
txt(1693,1772,'**',rotation=90)
txt(1592,1858,'**$P$ = 0.0071')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)


