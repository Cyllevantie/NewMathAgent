# -*- coding: utf-8 -*-
"""光谱与后验分布。数据按参考图读数估算，不代表原始测量结果。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix","font.size":12,"axes.linewidth":.65,"xtick.direction":"in","ytick.direction":"in"})
colors=['#303030','#30cfff','#c584e0','#bb9073','#79ba7a','#cacaca','#a5a5a5','#ffa600','#ff4900','#00a675']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
if os.getenv('NMA_FIG_CMAP'):
    cm=plt.get_cmap(os.environ['NMA_FIG_CMAP'])
    colors[2:7]=[cm(t) for t in np.linspace(.1,.92,5)]
dark,blue,purple,brown,green,gray,gas,orange,red,teal=colors
W,H=2166,1099
fig=plt.figure(figsize=(W/144,H/144))
def txt(x,y,s,**kw):
    fig.text(x/W,1-y/H,s,va='center',**kw)
def panel(x,y,w,h):
    ax=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    ax.spines[['top','right']].set_visible(False)
    ax.tick_params(length=5,width=.65,pad=5)
    ax.tick_params(which='minor',length=2.6,width=.55)
    return ax
def swatch(x,y,w,h,c,alpha=1):
    fig.add_artist(Rectangle((x/W,1-(y+h/2)/H),w/W,h/H,transform=fig.transFigure,fc=c,ec='none',alpha=alpha))
for x,y,s in [(0,13,'a'),(1295,13,'b'),(0,820,'c')]:
    txt(x,y,s,fontsize=16,weight='bold',family='DejaVu Sans')
a=panel(120,45,1132,684)
c=panel(120,834,1132,184)
def wave(t): return (np.asarray(t)+3)/246
def depth(t): return .575-(np.asarray(t)-45)/14560
for ax,y in [(a,795),(c,1084)]:
    ax.set_xlim(.5,5.1)
    ax.set_xticks(range(1,6))
    ax.xaxis.set_minor_locator(MultipleLocator(.1))
    txt(686,y,r'波长 ($\mathrm{\mu m}$)',ha='center')
a.set_ylim(.528,.575)
a.set_yticks(np.arange(.53,.576,.005))
a.yaxis.set_minor_locator(MultipleLocator(.0005))
txt(14,386,'凌星深度',ha='center',rotation=90)
txt(47,926,r'残差 ($\sigma$)',ha='center',rotation=90)
c.set_ylim(-4,4)
c.set_yticks([-4,-2,0,2,4])
c.yaxis.set_minor_locator(MultipleLocator(1))
# Estimates of spectral contributions, in source-axis coordinates.
def profile(nodes,fill=None,alpha=1,**style):
    t,z=np.array(nodes).reshape(-1,2).T
    x=np.linspace(t[0],t[-1],max(120,int(t[-1]-t[0])*2))
    y=depth(PchipInterpolator(t,z)(x))
    if fill is not None:
        a.fill_between(wave(x),.528,y,color=fill,alpha=alpha,lw=0)
    else:
        a.plot(wave(x),y,**style)
profile([120,270,260,287,360,305,410,304,490,315,600,318,710,319,780,332,870,363,953,412,1050,505,1110,588,1195,745],gray)
profile([202,730,206,318,210,295,216,284,222,310,228,363,236,293,244,285,254,300,260,322,266,300,277,293,290,287,300,304,310,343,319,296,340,285,360,299,370,309,380,357,390,303,412,288,433,290,457,295,477,309,492,323,515,310,533,297,560,284,589,289,610,300,626,293,645,315,660,367,680,525,705,688,728,514,750,379,776,305,801,290,830,274,850,286,878,302,902,324,926,366,945,383,965,446,1005,730],'#b29bbc' if purple=='#c584e0' else purple,1)
profile([794,730,798,402,803,298,815,283,837,278,850,285,865,318,872,730],brown,.68)
for nodes in [[120,343,130,385,141,484,153,730],[258,730,272,578,277,580,287,644,294,618,305,730],[373,730,394,479,415,384,440,340,475,327,512,327,545,336,580,343,600,358,620,400,644,482,670,632,687,730],[1054,730,1057,604,1061,604,1064,730]]:
    profile(nodes,'#757b71' if purple=='#c584e0' and nodes[0]!=1054 else green,.96)
profile([120,270,215,283,304,294,380,302,422,291,492,304,544,295,595,296,625,299,710,309,765,303,825,278,852,282,899,294,944,297,980,300,1020,299,1043,301,1052,299,1059,294,1070,301,1100,302,1130,305,1160,310,1190,312,1252,308],color=blue,lw=3.3,ls=(0,(2,.32)))
profile([120,270,155,275,182,279,220,285,246,288,267,292,290,287,311,298,338,287,368,301,380,305,398,294,420,287,442,291,459,298,490,305,511,304,538,292,564,286,588,290,610,299,626,293,650,299,668,306,682,313,711,316,740,302,766,305,792,289,820,278,839,278,855,284,872,298,895,309,912,320,924,331,939,345,950,342,968,371,982,389,1000,403,1011,406,1020,416,1036,443,1048,456,1058,425,1070,489,1082,509,1100,532,1114,562,1134,601,1153,640,1197,734],lw=4.4,color=dark)
X=[134,137,139,144,148,152,154,160,164,169,174,179,185,192,198,204,214,221,231,242,252,264,276,289,302,316,330,345,360,374,389,404,419,433,448,462,476,489,503,516,529,542,555,567,579,591,603,614,626,637,648,658,670,680,691,701,711,721,731,740,751,760,770,779,788,797,806,815,823,833,842,850,858,867,875,883,892,900,908,916,924,931,939,947,954,962,969,977,984,991,998,1006,1013,1020,1027,1034,1041,1048,1055,1061,1068,1075,1082,1088,1095,1101,1108,1114,1121,1127,1133,1140,1146,1152,1158,1171,1183,1189,1218]
Y=[204,266,288,277,294,287,280,274,280,288,290,276,284,272,300,280,280,289,288,282,305,282,309,288,310,299,302,318,301,314,284,301,281,301,284,302,292,305,343,287,295,308,311,276,278,316,308,314,275,304,323,311,313,294,330,268,347,313,308,284,287,326,308,355,267,284,300,297,271,268,233,251,287,270,314,277,324,307,314,382,366,347,324,387,357,291,367,437,346,444,405,399,377,438,477,446,478,411,501,426,499,414,462,494,518,542,495,412,635,587,532,627,602,597,630,659,722,684,696]
err=np.interp(X,[134,140,150,165,200,310,400,520,640,705,780,850,920,980,1050,1110,1220],[48,33,23,16,12,9,10,15,21,24,28,31,37,43,54,61,80])
a.errorbar(wave(X),depth(Y),yerr=err/14560,fmt='o',ecolor='#666666',elinewidth=2.1,mec='black',mew=1.45,mfc=orange,ms=6.4,zorder=6)
for x,y,label in [(150,225,'霾'),(268,253,'CH$_4$'),(398,248,'CH$_4$'),(546,238,'CH$_4$'),(668,224,'云层'),(765,209,'CH$_4$'),(806,171,'C$_2$H$_6$?'),(1039,332,'PH$_3$?'),(1095,263,'夜侧\n辐射')]:
    txt(x,y,label)
a.annotate('',(wave(1181),depth(474)),(wave(1181),depth(310)),arrowprops=dict(arrowstyle='->',color='#c91a19',lw=1,mutation_scale=10,shrinkA=0,shrinkB=0))
for y,col,ls,label in [(79,dark,'-','最佳拟合'),(117,blue,(0,(2.4,.5)),'无辐射')]:
    a.plot(wave([264,301]),depth([y,y]),lw=2.6,color=col,ls=ls)
    txt(315,y,label)
for x,y,col,label in [(534,79,purple,'CH$_4$'),(534,118,brown,'C$_2$H$_6$'),(721,79,green,'PH$_3$'),(721,117,gray,'气溶胶'),(951,79,gas,'H$_2$ + He')]:
    swatch(x,y,56,23,col)
    txt(x+68,y,label)
a.errorbar(wave([962,998]),depth([117,117]),yerr=13/14560,fmt='o',ecolor='#666666',elinewidth=2.6,mec='black',mew=1.45,mfc=orange,ms=6.4)
txt(1020,117,'观测数据')
res=[894,923,937,930,943,937,934,925,931,945,946,922,933,909,959,919,917,931,926,911,960,899,971,915,958,927,955,987,930,951,889,942,904,943,906,930,913,927,982,902,921,950,956,910,913,963,943,946,902,937,953,937,934,912,943,883,958,924,927,913,915,946,931,972,907,919,938,940,919,916,892,902,922,905,933,909,934,920,923,963,945,932,912,950,924,886,954,901,951,926,923,909,938,950,928,935,907,965,919,931,893,918,923,930,905,873,948,929,897,928,915,909,916,958,927,952,914,929,948,943,944,903,970]
rx=list(X[:114])+[1177,1183,1189,1195,1201,1207,1213,1218,1225]
for h,col in [(2,'#f2f2f2'),(1,'#dcdcdc')]:
    c.fill_between(wave([134,1225]),-h,h,color=col,lw=0)
c.axhline(0,lw=1.3,ls=(0,(6,6)),color='black')
c.plot(wave(rx),(926-np.array(res))/23,lw=1.4,color=dark)
# Binned relative frequencies of the two estimated posterior distributions.
txt(1735,23,'大气成分',ha='center')
txt(1735,604,'质量与气溶胶',ha='center')
for y,col,name in [(506,'#edae7e' if red=='#ff4900' else red,'方法一'),(543,'#99dac9' if teal=='#00a675' else teal,'方法二')]:
    swatch(1663,y,50,18,col)
    txt(1727,y,name)
params=[
(r'\log\,\mathrm{CH}_4',(-8,-.3),2,(-1.11,.41,.45),(-1.17,.45,.52)),
(r'\log\,\mathrm{C}_2\mathrm{H}_6',(-8,-.3),2,(-4.79,2.59,4.40),(-4.04,2.05,4.53)),
(r'\log\,\mathrm{PH}_3',(-8,-.2),2,(-4.78,.69,2.12),(-4.72,.61,.93)),
(r'M_{\mathrm{p}}',(0,22),5,(7.83,3.05,2.65),(6.72,2.83,2.40)),
(r'\log\,P_{\mathrm{云}}',(-3,.5),1,(-1.31,.27,.34),(-1.24,.29,.35)),
(r'\gamma',(-17,2),5,(-10.11,1.94,1.70),(-9.95,1.89,1.76))]
rng=np.random.default_rng(8632)
for i,(name,lim,step,u,v) in enumerate(params):
    left=[1305,1603,1900][i%3]
    top=145 if i<3 else 734
    ax=panel(left,top,265,284)
    ax.set(xlim=lim,ylim=(0,1.1),yticks=[])
    ax.set_xticks(np.arange(np.ceil(lim[0]/step),np.floor(lim[1]/step)+1)*step)
    ax.xaxis.set_minor_locator(MultipleLocator(step/4 if i<3 else step/5))
    for j,((m,p,n),color) in enumerate(zip([u,v],[red,teal])):
        y=(69 if i<3 else 657)+42*j
        swatch(left,y,19,3,color)
        label=rf'${name}={m:.2f}^{{+{p:.2f}}}_{{-{n:.2f}}}$'
        if i==4:
            label=rf'$\log\,P_{{\mathrm{{c}}}}={m:.2f}^{{+{p:.2f}}}_{{-{n:.2f}}}$'
        txt(left+31,y,label,fontsize=13.1)
        edges=np.arange(lim[0],[0,0,0,22,.5,2][i]+.01,[.14,.27,.195,.62,.086,.46][i])
        x=(edges[:-1]+edges[1:])/2
        mode=[-1.12,-2.03,-4.68,7.05,-1.21,-10.1][i]+j*[-.09,.12,.05,-1.05,.07,.20][i]
        sd=[(.49,.37),(1.05,.46),(.74,.55),(2.35,3.18),(.34,.22),(1.82,1.93)][i]
        h=np.exp(-.5*((x-mode)/np.where(x<mode,sd[0],sd[1]))**2)
        if i==1:
            h=h*.60+np.interp(x,[-8,-5,-2,-1.2,-.6],[.31,.38,.41,.32,.025])
        if i==2:
            h+=np.where(x<-4.7,(.085-j*.038)*np.exp((x+5)/6),0)
        if i==4:
            h+=.035*np.exp(-((x+1.72)/.65)**2)
        h*=rng.normal(1,.055,len(h))
        h=h/h.max()*(.966 if j==(i==3) else 1)
        ax.stairs(h,edges,fill=True,color=color,alpha=.39)
        ax.stairs(h,edges,color='black',linewidth=1.1)
        ax.axvline(m,color=color,alpha=.72,lw=2.7)
        for value in (m-n,m+p):
            ax.axvline(value,color=color,ls=(0,(6,6)),lw=1.3)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.015,facecolor='white')
plt.close(fig)
