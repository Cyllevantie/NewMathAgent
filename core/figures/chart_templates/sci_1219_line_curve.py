# -*- coding: utf-8 -*-
"""多组信号及脉冲响应。数据为据图估读及波形模拟，仅供版式复刻。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, FancyArrowPatch
from matplotlib.colors import to_rgb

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

def tint(c,f):
    return (1-f)*np.array(to_rgb(c))+f

colors = ["#587fc3","#9e7cc9","#a654b7","#ed0712","#d12492","#808080","#bbbbbb","#000000","#94b6d4"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = [pal[i%len(pal)] for i in range(len(colors))]
elif os.getenv("NMA_FIG_CMAP"):
    colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.04,.94,9))
blue,purple,violet,red,pink,gray,silver,dark,sky = colors
rng=np.random.default_rng(8753)
W,H=1520,1847
fig=plt.figure(figsize=(W/144,H/144))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')
def label(x,y,s,size=26,c='k',align='center',rot=0,bold=False):
    ax.text(x,y,s,fontsize=size/2,ha=align,va='center',rotation=rot,color=c,
            weight='bold' if bold else 'normal',zorder=10)
def line(x,y,c='k',w=1.3,**kw):
    ax.plot(x,y,color=c,lw=w/2,solid_capstyle='butt',solid_joinstyle='miter',**kw)
def box(x,y,width,height,c):
    ax.add_patch(Rectangle((x,y),width,height,color=c,lw=0))
def dot(x,y,c,r=9,alpha=1):
    ax.scatter(x,y,s=r*r,c=[c],linewidths=0,zorder=5,alpha=alpha)
def axis_y(x,y1,y2,ticks,values,show=True):
    line([x,x],[y1,y2])
    for y,v in zip(ticks,values):
        line([x-12,x],[y,y])
        if show: label(x-21,y,str(v),23,align='right')
def arrow(x,y,X,Y,both=False,w=2.2):
    ax.add_patch(FancyArrowPatch((x,y),(X,Y),arrowstyle='<->' if both else 'simple,head_width=0.6,head_length=0.75,tail_width=0.18',
                  mutation_scale=12,lw=w/2 if both else 0,color='k',shrinkA=0,shrinkB=0,zorder=6))

for x,y,s in [(0,14,'a'),(1092,14,'b'),(0,540,'c'),(938,540,'d'),(0,1082,'e')]:
    label(x,y,s,38,align='left',bold=True)
label(106,22,'通道 01  >  激励信号与响应信号',25,align='left')
axis_y(102,68,223,[68,161],[0.3,0])
axis_y(102,259,414,[259,336,414],[0.1,0,-0.1])
for y in [145,335]: label(15,y,'ΔF/F',26,rot=90)
for x in np.arange(102,1040,31.52):
    box(x,71,8.1,343,tint(red,.91))
    box(x,65,8.1,6,red)
for i in range(2):
    t=np.linspace(0,30,2400,endpoint=False)
    cycle=t.astype(int)
    phase=(t%1)**1.0
    profile=np.interp(phase,[0,.10,.24,.31,.40,.62,.84,1],[0,.66,.92,1,.8,.44,.12,0])
    peaks=np.array(([101,116,122,104,125,111,133,111,117,105,117,128,122,124,132,128,129,123,130,117,133,111,109,121,114,131,132,121,128,136],
                    [313,287,298,310,301,307,297,318,314,321,307,295,320,292,291,301,297,293,290,305,294,314,320,309,315,288,294,311,307,292])[i])
    lows=(198 if not i else 365)+rng.normal(0,6 if not i else 10,31)
    base=np.interp(t,np.arange(31),lows)
    trace=base+(peaks[cycle]-base)*profile+rng.normal(0,4.6 if not i else 7,len(t))+4*np.sin(26*t)
    line(102+31.52*t,trace,gray if i else dark,1.6)
line([1016,1048],[428,428],w=4.4)
label(1032,448,'2 秒')
# 功率谱及两组不确定性带
axis_y(1210,85,395,[103,249,395],['7.0','3.5','0'])
label(1110,240,'$(ΔF/F)^2$ × 10$^{-3}$',27,rot=90)
label(1438,105,'11 个样本')
line([1228,1505],[413,413])
for i,s in enumerate(['0','0.5','1.0','1.5','2.0']):
    x=1228+i*69
    line([x,x],[413,426]); label(x,446,s,23)
label(1366,488,'频率（赫兹）')
f=np.linspace(0,2,500)
def peak(center,width):
    return np.exp(-.5*((f-center)/width)**2)
for i in [1,0]:
    x=1228+138*f
    y=394-([45,30][i]*peak(0,.06)+[4,10][i]*np.exp(-f*4)+[230,220][i]*peak(.5,.052)+[18,28][i]*peak(1,.055)+[2,5][i]*peak(1.5,.06))
    spread=2+72*peak(.5,.070)+[7,18][i]*peak(1,.06)+[12,15][i]*np.exp(-f*5)+4*peak(1.5,.06)
    ax.fill_between(x,y-spread,y+spread,color=gray,alpha=.47,lw=0)
    line(x,y,gray if i else dark,2.4)
# 30 分钟分箱的活动曲线
label(106,547,'通道 01 ∩ 分组 02 > 激励信号',25,align='left')
label(1044,547,'通道 01 ∩ 分组 03 > 激励信号',25,align='left')
def activity(left,right,begin,end,ticks,values,mid=False):
    axis_y(left,596,904,[596,699,801,904],[30,20,10,0],not mid)
    if not mid:
        label(left-83,749,'每 30 分钟内的静息时长（分钟）',24,rot=90)
        label(left+19,598,'+ 条件组',26,blue,'left')
        label(left+19,632,'− 条件组',26,tint(gray,.25),'left')
    box(begin,593,end-begin,311,'#fbe6e9' if isinstance(red,str) and red=='#ed0712' else tint(red,.9))
    box(left,904,right-left,14,'k')
    for x,s in ticks:
        line([x,x],[918,929]); label(x,949,str(s),22)
    label((left+right)/2,988,'日内时刻（小时）')
    if mid:
        for y in (576,903): box(773,y,18,17,pink)
    v=np.array(values)
    x=np.linspace(left,right,len(v))
    a=x>begin
    control=v+rng.normal(0,1.1,len(x))
    if mid:
        control[a]=[7.3,18,19,16.5,19,17.5,18,17.5,15,15.5,15.7,2.3,5,23,21,18,16,13.2,13,12.4,12.7,13,11,9.5][:a.sum()]
    else:
        control[a]=np.interp(x[a],[begin,begin+5,begin+10,begin+35,begin+85,end,right],
                            [14,5,17,17,11,11,15] if left<500 else [7,17,18,19,15,13,15])+rng.normal(0,.87,a.sum())
    for data,c in [(control,silver),(v,blue)]:
        y=904-data*308/30
        std=rng.uniform(9,19,len(y))
        ax.fill_between(x,y-std,y+std,color=c,alpha=.47,lw=0)
        line(x,y,c,4.3)
activity(101,579,340,459,zip([101,220,340,459,579],[8,20,8,20,8]),
 [16.7,19.5,18,15,15.5,17,17.5,16.7,16.3,17.8,16.4,14,15.6,16.1,16.7,16,14.7,15.9,12.1,12.5,13.1,13,13.4,10.6,12,12,11.9,13.2,12.1,13.7,12.8,13.5,14.1,13.8,13.4,13,13.9,14.5,12.9,14.4,14.4,14.1,13.8,15.7,14.9,15.2,15.3,14.1,12,7.7,17.5,20,23,22.7,21.4,20.9,21.2,22.1,21.1,21.8,19.1,19.3,18.6,18.7,19.4,17.7,17.1,17.6,17.4,15.6,15.8,14.1,13.2,14.3,12.9,11.7,11,10.7,11.4,10,10.5,11.1,10.7,10.9,13.1,11,10.6,12.8,12.5,12.1,12,12.1,13.5,13.4,13.2,12.1,12.8])
activity(602,890,674,890,[(674,8),(890,20)],
 [15.6,15.1,15.6,14.9,16.4,17.6,14.4,18.8,16,11.7,20.4,23.3,23.8,22.8,25.8,25.2,23.2,22.5,24.4,21.8,3.8,8,25.7,24.5,23.8,21.6,21.2,17.1,20.2,20.1,19.5,15.5,12.8],True)
activity(1038,1501,1269,1386,zip([1038,1154,1269,1386,1501],[8,20,8,20,8]),
 [22.5,20.6,20.8,19.7,20.7,20.8,18.8,20.9,19.4,18.9,20,18.1,19,17.1,21,18.4,19.2,18,17.6,18,16.4,14.4,15.7,14.6,14.5,13.5,14.8,13.7,12.9,13.7,15.6,14.9,14.8,15.6,16.6,16.8,18.4,19.9,19.3,19.8,18,18.7,18.4,20.6,18,20,19.6,22.5,11.2,20.5,24.6,25.1,23.6,25,24.9,24,25.3,23.5,23.9,24.2,23.4,23,24.6,23.7,21.9,22.5,21.5,21.7,20.8,21,20,20.1,18.9,13.1,13.4,14.2,14.9,14.7,16.4,16.9,17.1,15.9,16,16.5,16.7,15.3,15.6,16.5,19.4,16.2,16.3,19.3,18.1,16.8,15])
# 脉冲序列示意图
label(220,1087,'簇内脉冲频率')
label(220,1119,'每簇 5–50 个脉冲')
label(220,1191,'脉冲簇重复频率')
grays=['#c7c7c7','#9c9c9c','#565656','#000000']
for i,s in enumerate(['0.1','0.2','0.5','1.0']):
    box(104+i*48,1221,48,35,grays[i])
    label(128+i*48,1238,s,22,'white')
label(324,1238,'赫兹',23)
for y,h in [(1107,32),(1130,8),(1214,24),(1250,24)]:
    x=464+np.arange(14)*25.6
    vals=np.arange(14)%2; vals[-1]=0
    if y==1250: vals[2:11]=0; vals[13]=0
    ax.step(x,y-h*vals,where='post',color='k',lw=1.12)
arrow(810,1068,810,1134,True)
arrow(487,1170,742,1170,True)
line([745,797],[1266,1266],w=4.5)
label(771,1290,'1 秒')
for y,c,g,n in [(1083,blue,2,'i'),(1128,purple,3,'ii'),(1230,violet,3,'iii')]:
    dot(861,y,c)
    label(884,y,f'通道 01 ∩ 分组 0{g} > 激励信号',25,align='left')
    label(1337,y,'('+n+')')
for x,s in zip([0,487,901,1289],['i','ii','iii','iv']):
    label(x,1337,'('+s+')',align='left')
# 统计面板。误差为根据原图上下端点估读的非对称误差
def stats(left,upper,main,light,nrows,series,arrow_y):
    axis_y(left,1447,1755,np.linspace(1447,1755,round((upper-.8)*5)+1),
           [f'{p:.1f}' for p in np.arange(upper,.79,-.2)])
    num=len(nrows[0])
    x=left+31.5+63*np.arange(num)
    def pos(a): return 1755-(np.asarray(a)-.8)*308/(upper-.8)
    line([left,left+63*num],[pos(1)]*2,w=1.25,ls=(0,(5,5)))
    label(left-32,1365,'$n$',29)
    for j,row in enumerate(nrows):
        for k,value in enumerate(row):
            if value: label(x[k],1344+j*32+(16 if k==0 and j==0 and num==5 else 0),str(value),22,[main,light,'#b5b5b5'][j])
    for xp,v in zip(x,([0,5,10,20,50] if num==5 else [2,4,10,20])):
        label(xp,1788,str(v),23)
    label(x.mean(),1830,'每秒脉冲数')
    for (mean,err),c in reversed(list(zip(series,[main,light,'#cecece']))):
        y=pos(mean)
        line(x,y,c,4.4)
        for xp,yp,end in zip(x,y,pos(np.array(mean)+np.array(err))):
            dot(xp,yp,c)
            line([xp,xp],[yp,end],c,4.5)
            line([xp-10,xp+10],[end,end],c,4.5)
    start = left + (44 if left==541 else 100)
    arrow(start,arrow_y,start+34,arrow_y)
label(25,1601,'归一化静息时长',26,rot=90)
stats(117,1.8,blue,sky,[[11,29,72,44,46],[0,22,22,26,30],[10,29,30,43,32]],
      [([1.034,1.247,1.572,1.627,1.671],[.124,.087,.136,.171,.098]),
       ([1.032,1.112,.902,1.294,1.435],[.02,.055,.068,.176,.128]),
       ([.924,1.016,.967,1.133,1.133],[-.061,-.054,-.04,-.048,-.095])],1518)
stats(541,1.6,purple,tint(purple,.42),[[21,40,37,56,55],[0,20,30,53,46],[10,29,30,43,32]],
      [([.98,1.155,1.205,1.395,1.284],[.04,.065,.061,.073,.073]),
       ([.986,.99,1.03,1.127,1.22],[.03,.063,.052,.044,.115]),
       ([.925,1.012,.974,1.136,1.136],[-.064,-.054,-.061,-.047,-.099])],1619)
stats(960,1.6,violet,tint(violet,.4),[[49,30,32,56],[23,39,30,53]],
      [([1,.97,1.27,1.395],[.075,.035,.056,.071]),
       ([1.019,1.034,1.028,1.125],[-.078,-.034,-.049,-.043])],1574)
for start,end,c in zip([960,1031,1091,1152],[1031,1091,1152,1213],grays):
    box(start,1446,end-start,13,c)
axis_y(1445,1447,1756,[1447,1524,1601,1679,1756],['0.06','0.04','0.02','0','−0.02'])
label(1321,1601,'单位脉冲频率对应的\n归一化静息时长变化',25,rot=90)
line([1445,1510],[1679,1679],ls=(0,(5,5)))
for c,values in [(sky,[.021,.015,.009,.006,-.012]),(purple,[.02,.009,.005,-.002]),(blue,[.055,.0495,.031,.0135]),(violet,[.027,.02,.001,-.007])]:
    for v in values: dot(1484,1679-v*3850,c,alpha=.85)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


