"""复合数据图。坐标和曲线为示意数据。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Ellipse, Polygon
from matplotlib.ticker import MultipleLocator
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],
 "axes.unicode_minus":False, "svg.fonttype":"none","mathtext.fontset":"stix","axes.linewidth":1,"font.size":11.5,"savefig.pad_inches":0})
K,R,B,M,O,A,D,G,P,H = ['#000000','#ff0000','#0000ff','#cc00ff','#ff8000','#0076be','#4072ce','#bbbbbb','#f6bfb5','#f67db6']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    K,R,B,M,O,A,D,G,P,H = (pal*10)[:10]
if os.getenv('NMA_FIG_CMAP'):
    G=plt.get_cmap(os.environ['NMA_FIG_CMAP'])(.6)
rng=np.random.default_rng(8567)
W,Y=2147,1176
fig=plt.figure(figsize=(W/144,Y/144))
q=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(Y,0))
q.axis('off')
q.set_zorder(2)
q.patch.set_visible(False)
def txt(x,y,s,c='black',sz=11.5,ha='center',**kw):
    q.text(x,y,s,color=c,fontsize=sz,ha=ha,va='center',**kw)
def line(x,y,xx,yy,c='black'):
    q.plot([x,xx],[y,yy],color=c,lw=1)
def arrow(x,y,xx,yy):
    q.annotate('',(xx,yy),(x,y),arrowprops=dict(arrowstyle='simple,head_length=7,head_width=6,tail_width=1',mutation_scale=1,color='black',lw=0,shrinkA=0,shrinkB=0))
def axes(x,y,w,h):
    ax=fig.add_axes([x/W,1-(y+h)/Y,w/W,h/Y])
    ax.spines[['right','top']].set_visible(False)
    ax.tick_params(width=1,length=4,pad=3)
    return ax
for x,y,s in [(8,16,'a'),(8,590,'b'),(633,16,'c'),(1156,16,'d'),(1596,16,'e'),(1596,304,'f'),(1596,580,'g'),(1596,860,'h')]:
    txt(x,y,s,sz=16,ha='left',weight='bold',family='DejaVu Sans')
# 信号块与数据池
def tile(x,y,r,i):
    verts=np.array([[-1,-.36],[-.75,-.66],[.34,-.9],[.83,-.72],[1,-.19],[.15,.89],[-.3,.86],[-1,.09]])*r
    q.add_patch(Polygon(verts+[x,y],fc='#a1b8e0',ec=D,lw=.095*r,joinstyle='round'))
    q.add_patch(Ellipse((x,y),.76*r,.76*r,color=[G,O,'#763c9f',A,H,'#ffbd19',P][i%7],lw=0))
for i,(x,y) in enumerate([(260,64),(232,64),(298,70),(214,94),(284,88),(255,93),(307,107),(232,107),(276,116),(249,130),(220,134),(298,141),(271,151),(234,157)]):
    tile(x,y,18,[1,0,2,3,4,2,3,0,5,6,4,6,4,0][i])
txt(354,105,'综合信号库\n（全局索引与\n特征编码）',ha='left',linespacing=1.15)
line(260,183,260,202)
line(159,202,364,202)
for x in (159,364):line(x,202,x,220)
for i,(x,y) in enumerate([(162,274),(365,277),(162,430),(361,430)]):
    for dy,h,fc in [(6,76,P),(-7,76,'none')]:
        q.add_patch(Ellipse((x,y+dy),93,h,fc=fc,ec='#888888',lw=.6))
    for j,(u,v) in enumerate([(0,-24),(-14,-17),(15,-17),(-26,-9),(0,-6),(24,-5),(-28,7),(-14,0),(1,9),(15,7),(30,11),(-15,19),(6,22)]):
        if i==3 and j in [1,6,7,10]:continue
        tile(x+u,y+v,7,[5,4,6,1,2,0,2,6,0,4,1,3,0][j] if i!=3 else 4-j%2*2)
for x,s in [(162,'基准组'),(362,'分组甲')]:
    txt(x+58,274,s,ha='left')
    arrow(x,328,x,378)
    txt(x+51,350,'阶段二')
arrow(259,445,259,495)
txt(256,518,'特征提取与统计分析')
# 差异分布
ax=axes(66,634,484,430)
ax.set(xlim=(-2.6,1.64),ylim=(-.3,6.9),xticks=[-2,-1,0,1],yticks=[0,2,4,6],xlabel='变化量的对数（组间比值）',ylabel='显著性得分')
x=rng.normal(0,.29,6000)
x=np.r_[x,rng.normal(-.65,.44,900),rng.normal(.56,.21,640)]
y=1.92*abs(x)**1.54+rng.gamma(1.28,.49,len(x))
y=np.minimum(y,4.85+rng.random(len(x))*.68)
x=np.r_[x,[-1.82,-1.59,-1.08,1.01,1.23]]
y=np.r_[y,[5.88,5.54,5.44,6.56,5.72]]
for m,c in [(~((abs(x)>.5)&(y>2)),G),((x<-.5)&(y>2),D if os.getenv('NMA_FIG_PALETTE') else '#3f6190'),((x>.5)&(y>2),R)]:
    ax.scatter(x[m],y[m],s=3.8,c=[c],alpha=.41,lw=.35)
for v in [-.5,.5]:ax.axvline(v,color='k',ls=(0,(4,4)),lw=.9)
ax.axhline(2,color='k',ls=(0,(4,4)),lw=.9)
txt(191,602,'负向变化指标',A)
txt(512,602,'正向变化指标',R)
for i,(x,y,u,v) in enumerate([(130,653,131,675),(262,683,244,662),(202,751,179,731),(282,763,267,740),(501,653,549,650)]):
    c=A if i<4 else R
    ax.scatter((x-66)/114-2.6,(1064-y)/59.72-.3,color=c,s=17)
    txt(u,v,'指标%02d'%(i+1),c,sz=10)
for i,(x,y,u,v,a,b) in enumerate([(176,811,249,817,292,823),(165,855,210,862,265,884),(164,897,212,896,246,910),(463,697,474,679,476,659),(522,754,514,769,497,790),(498,821,439,826,422,845)]):
    line(u,v,a,b,'#808080')
    txt(x,y,'特征%02d'%(i+1),'#595959',sz=10)
# 并行数据处理
q.add_patch(FancyBboxPatch((663,257),458,891,boxstyle='round,pad=0,rounding_size=54',fc='#f1f1f1',ec='k',ls=(0,(8,3)),lw=1))
txt(641,677,'双分支信号转换与特征汇总流程',rotation=90)
txt(784,56,'初始输入量')
arrow(792,87,792,129)
txt(868,102,'转换器',c='gray')
txt(784,152,'中间量')
for x,y,h in [(784,182,40),(780,314,40),(776,438,56),(983,440,56),(774,591,56),(982,595,56)]:
    arrow(x,y,x,y+h)
    arrow(x+14,y+14,x+14,y+h+14)
txt(784,285,'共享数据集')
for i,y in enumerate([393,555,704,848,978,1088]):
    txt(784,y,['输入状态甲','分支甲序列','特征组合甲','校正后特征组合甲','输出甲','甲组汇总值'][i])
    txt(996,y,['输入状态乙','分支乙扩展序列','特征组合乙','特征组合乙′','输出乙','乙组汇总值'][i])
for x,y in [(864,393),(867,1088)]:arrow(x,y,x+53,y)
for x in (779,991):
    for y in (756,895,1007):arrow(x,y,x,y+56)
    for j,y in enumerate([473,626,777,921,1028]):
        txt(799 if x==779 else 1004,y,'指标%02d'%[2,1,3,4,5][j],A if j<4 else '#ff5454',ha='left')
# 对数横轴响应图，示意性拟合及误差
series=[
 [( .44,2.1,0),(-.03,3.0,0),(.02,4.1,0)],
 [(.31,2.3,0),(-.20,4.55,0),(-.18,4.45,0)],
 [(.40,4.6,0),(-.15,5.8,0),(-.12,16,0)],
 [(.47,2.15,0),(-.26,1.74,0),(-.02,2.75,0)],
 [(-.42,20,0),(.20,8.8,0)],
 [(-.41,2.53,0),(.27,1.08,5)],
 [(.40,5.2,0),(.88,3.2,72),(.91,5.5,0),(-.22,5.6,0),(-.18,3.75,0)],
 [(.94,2.5,0),(.18,2.36,0)]]
for n,curves in enumerate(series):
    row=n%4
    left=n<4
    x0=1244 if left else 1684
    y0=[58,332,618,895][row]
    w=(306 if left else [306,318,310,308][row])
    ax=axes(x0,y0,w,[204,213,204,204][row])
    ax.set(xlim=(-1,1.21),ylim=(0,120),yticks=[0,30,60,90,120],xticks=[-1,0,1],ylabel='相对响应率 (%)')
    ax.set_xticks(np.r_[np.log10(np.arange(2,10)) -1,np.log10(np.arange(2,10)),np.log10(12)],minor=True)
    ax.tick_params(which='minor',width=1,length=2.4)
    if row<3:ax.tick_params(labelbottom=False)
    else:ax.set_xlabel('输入强度（对数刻度）',labelpad=1)
    if left:txt(1386,y0-25,'指标%02d'%[2,1,3,4][row])
    names=[['基准','分组 1','分组 2'],['基准组','指标04组'],['参照组','特征10组'],['基准','指标05 甲组','指标05 乙组','指标04 甲组','指标04 乙组'],['基准组','指标05组']][max(0,n-3)]
    for j,(mid,slope,floor) in enumerate(curves):
        def fit(t):
            return floor+(100-floor)/(1+10**((t-mid)*slope))
        c=[K,R,B,M,O][j]
        marker='osDsD'[j]
        t=np.linspace(-1,1,240)
        ax.plot(t,fit(t),color=c,lw=.96)
        u=np.array([-1,-.7,-.40,-.10,0,.15,.26,.40,.48,.55,.60,.78,.88,.93,1]) if left else np.array([-1,-.7,-.40,-.1,.14,.25,.39,.60,.81,1])
        if n==2:u=u[[0,1,2,3,5,6,7,9,11,13,14]]
        if n==7:u=np.array([-1,-.52,-.30,-.1,0,.15,.26,.40,.65,.70,.78,.88,.91,1])
        v=fit(u)+rng.normal(0,3,len(u))+2
        e=(.8+rng.random(len(u))*2+np.sin(np.pi*fit(u)/100)*rng.uniform(2,10,len(u)))
        if n==4:
            v=[[114,103,24,15,6,4,3,3,2,2],[108,117,113,110,73,26,7,4,3,3]][j]
        if n==5:e=e*(1.65 if j else .85)
        if n==6 and j>2:
            u=u[:-1]
            v=v[:-1]+np.array([-4,0,-4,5,9,7,7,4,2])
            e=np.ones(len(u))*6
        if n==7 and j==1:u,v=u[:-2].copy(),v[:-2].copy();u[-2:]=[.88,1]
        opts=dict(marker=marker,ms=3.6,mew=.85,mfc='none' if j>2 else c,color=c)
        ax.errorbar(u,np.clip(v,2,118),yerr=None if n in (4,7) else e,fmt='none',ecolor=c,elinewidth=.9,capsize=2,capthick=.9,clip_on=False)
        ax.plot(u,np.clip(v,2,118),ls='',clip_on=False,**opts)
        lx=x0+(.75 if left else 1.01)*w
        ly=y0+14+j*(29 if n==6 else 27)
        q.plot([lx-11,lx,lx+11],[ly]*3,markevery=[1],lw=1,**opts)
        txt(lx+16,ly+1,names[j],ha='left',sz=10.3)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
