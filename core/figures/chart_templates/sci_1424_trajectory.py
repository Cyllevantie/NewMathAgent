# -*- coding: utf-8 -*-
"""决策轨迹与模型对比。曲线及配对观测均由参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch, Ellipse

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

colors = ['#62a1ac','#d49ba8','#2496a9','#dc7688','#f4d456','#898989']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = get_palette("auto")
    colors = [pal[i%len(pal)] for i in [0,1,0,1,2,3]]
elif os.getenv("NMA_FIG_CMAP"):
    colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1,.9,6))
blue,pink,b,r,yellow,gray=colors
fig=plt.figure(figsize=(10,7.45))
ax=fig.add_axes([0,0,1,1],xlim=(0,800),ylim=(596,0))
ax.set_axis_off()
rng=np.random.default_rng(8969)
def txt(x,y,s,size=13,c='k',rot=0,bold=False,al='center'):
    ax.text(x,y,s,color=c,ha=al,va='center',rotation=rot,fontsize=size*.9,
            weight='bold' if bold else 'normal',zorder=7)
def line(x,y,c='k',w=1.35,a=1,ls='-'):
    ax.plot(x,y,ls,color=c,lw=w*.9,alpha=a,solid_capstyle='butt',zorder=3)
def box(x,y,w,h,c,e='none',a=1):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=e,alpha=a,lw=.95))
def dot(x,y,d,c,a=1,e='none'):
    ax.add_patch(Circle((x,y),d/2,facecolor=c,edgecolor=e,lw=.7,alpha=a,zorder=4))
def arrow(x,y,u,v,c='k',w=1.5,rad=0,scale=7):
    ax.add_patch(FancyArrowPatch((x,y),(u,v),arrowstyle='->',color=c,lw=.9*w,
        connectionstyle=f'arc3,rad={rad}',mutation_scale=scale,shrinkA=0,shrinkB=0,zorder=5))
def axes(x0,y0,x1,y1,xt,yt,title='',yl='',offset=44):
    line([x0,x0,x1],[y0,y1,y1],w=1.55)
    for x,s in xt:
        line([x,x],[y1,y1+4])
        txt(x,y1+13,s)
    for y,s in yt:
        line([x0-4,x0],[y,y])
        txt(x0-8,y,s,13,al='right')
    if title: txt((x0+x1)/2,y1+31,title)
    if yl: txt(x0-offset,(y0+y1)/2,yl,13,rot=90)
for letter,x,y in zip('ABCDEFGHI',[21,254,433,606,20,211,213,345,660],[21]*4+[229]*2+[409]*3):
    txt(x,y,letter,23,bold=True)

# A 试验流程及两种反馈概率
for x,lab in zip([37,86,128,169],['试验\n就绪','触发\n检测','伸出\n拨杆','选择']):
    txt(x,60,lab,10.5)
def station(x,y,state):
    line([x-18,x+18],[y,y],w=1.65)
    box(x-2.4,y-4.8,4.8,4.8,yellow if state<2 else 'white','k')
    if state>=2:
        for dx in [-12,12]: box(x+dx-2,y,4,5,'white','k')
    px=x+(-9 if state==3 else 10 if state==4 else 0)
    py=y+(4 if state==1 else 11 if state<3 else 8)
    line([px,px+2,px+1],[py+3,py+6,py+8],w=1)
    ax.add_patch(Ellipse((px,py),5,9,angle=-10 if state!=4 else 13,color='#30272a',zorder=4))
    for dx in [-2,2]:dot(px+dx,py-3,2.5,'#30272a')
for i,x in enumerate([39,86,130]):station(x,96,i)
for i,yy in enumerate([73,119]):
    station(171,yy,i+3)
    txt(170,yy+29 if not i else yy+34,['高','低'][i],11)
    for j in range(2):
        y=yy-3+j*15
        arrow(193,y,211,y,scale=5)
        txt(200,y-6,'0.7' if i==j else ('0.3' if i==0 else '0.1'),9)
        for x in [220,230]:
            dot(x,y,4.5,blue if j==0 else pink,.8)
            line([x,x+1],[y,y-4],blue if j==0 else pink,1)
            if j:line([x-2,x+3],[y-3,y+3],r,1.2)
line([241,248,248,39],[98,98,179,179],w=1.8)
arrow(39,179,39,128,scale=6)
txt(136,191,'重复 11–32 次后反转',11)

# B 带误差线的回归系数
xx=np.linspace(319,413,5)
axes(319,49,414,160,list(zip(xx,range(-5,0))),[(160-i*27.7,s) for i,s in enumerate(['-0.5','0','0.5','1','1.5'])],'此前试验轮次','β 系数',47)
line([319,414],[132,132],ls='--',w=1.8)
for i,(cy,err,c,label) in enumerate([
    ([127,125,122,103,70],[1,2,2,4,6],'#333333','奖励'),
    ([130,129,128,122,93],[1,1,1,2,4],'#858585','已选择'),
    ([134,134,135,140,140],[1,2,2,2,3],'#b4b4b4','无奖励')]):
    txt(331,53+i*13,label,11.6,c,al='left')
    line(xx,cy,c,1.7)
    for x,y,t in zip(xx,cy,err):
        line([x,x],[y-t,y+t],c,1.7)
        dot(x,y,3.1,c)
# C 切换前后
box(486,50,44,109,'#e6e6e6')
axes(486,50,591,161,list(zip(np.linspace(486,590,8),[-7,-5,-3,-1,1,3,5,7])),[(161-i*22.2,f'{i/5:.1f}') for i in range(6)],'距切换的试验轮次','正确率',42)
line([530.5]*2,[53,161],ls='--',w=2)
xx=np.linspace(486,590,15)
cy=np.array([67,67,62,66,65,65,60,159,137,121,108,99,92,88,82])
ax.fill_between(xx,cy-3,cy+3,color='.6',alpha=.17,lw=0)
line(xx,cy,'#707070')
# D 汇总指标
for i,(x,top,lab) in enumerate([(665,81,'反转前正确率'),(751,89,'反转所需轮次')]):
    ticks=[(193-j*23.8,f'{.4+.1*j:.1f}') for j in range(7)] if not i else [(193-j*28.6,j) for j in range(6)]
    axes(x,50,x+27,193,[],ticks,yl=lab,offset=41)
    box(x+3,top,21,192-top,'#b1b1b1')
    if not i:line([x+2,x+24],[169,169],'.6',2,ls='--')
    for k in range(62):
        dot(x+13+rng.normal(0,1.6),np.clip(rng.normal(top,13+5*i),52,140),rng.uniform(2.6,4.5),'k',rng.uniform(.07,.26))
    line([x+13]*2,[top-10,top+9],'.25',2)
# E 两种决策机制
for y,h,col,label in [(238,134,blue,'基于价值（Q）'),(394,182,pink,'基于状态推断（SI）')]:
    box(54,y,14,h,col,col)
    txt(27,y+h/2,label,12.3,rot=90)
for y,col in [(304,blue),(440,pink),(530,gray)]:
    dot(108,y,36,col)
for i,(y,c,label) in enumerate([(292,b,'右侧价值'),(315,b,'左侧价值'),(428,r,'右'),(451,r,'左'),(518,'.48','右'),(540,'.4','左')]):
    dy=7 if i%2 else -7
    arrow(130,y,148,y+dy,c,1.8 if i in [0,1,2,5] else .6,scale=8 if i in [0,1,2,5] else 3)
    txt(165,y+dy*1.6 if i>1 else (272 if i==0 else 332),label,12 if i in [0,1,2,5] else 9,'k' if i<2 else c)
arrow(94,507,94,461,r,1.3,-.42,6)
arrow(120,461,120,507,'.35',1.3,-.42,6)
txt(108,484,'P(s|o)',12)
# F 由切换节点和局部极值估读两条轨迹。散点沿离散试验位置分布。
for x,u in [(270,312),(359,406),(449,517),(568,603),(674,728),(755,766)]:
    box(x,239,u-x,114,'#e2e2e2')
axes(268.5,238,776,355,[(268.5+1.692*i,i) for i in range(0,301,50)],[(329,'0'),(297,'0.5'),(265,'1')],'试验轮次','右选概率',41)
switch=[269,274,321,365,410,411,415,463,465,473,529,576,604,606,629,698,701,708,712,733,757,759,765]
line(np.repeat(switch,2)[1:-1],np.repeat([329,265]*11,2),'.23',1.3)
for x in np.arange(270,765,1.69):
    state=np.searchsorted(switch,x)%2==0
    dot(x,249 if state else 345,3.5,'.45',.47)
    success=any(lo<=x<=hi for lo,hi in [(274,311),(364,405),(462,518),(576,603),(614,616),(698,727)])
    if rng.random()<.915:dot(x,255 if success else 339,3.55,b,.85)
def trace(points,color):
    x,y=np.array(points).T
    line(x,y,color,1.35)
trace([(269,286),(272,275),(276,289),(279,307),(282,280),(285,271),(290,268),(293,274),(296,267),(300,269),(303,285),(305,270),(308,280),(309,276),(313,303),(316,315),(321,325),(327,329),(355,329),(360,325),(365,301),(369,277),(374,305),(379,275),(383,270),(389,273),(392,299),(396,275),(399,266),(403,292),(406,274),(410,313),(413,295),(418,328),(426,328),(429,318),(433,329),(445,328),(448,321),(450,325),(454,307),(456,320),(459,301),(464,281),(469,274),(476,270),(485,265),(512,265),(517,270),(519,266),(525,278),(531,321),(536,304),(538,319),(541,312),(544,326),(549,328),(551,322),(555,329),(566,328),(570,314),(576,292),(578,297),(583,266),(590,268),(594,265),(598,270),(601,265),(605,271),(608,266),(614,284),(615,272),(622,294),(629,304),(634,328),(673,329),(678,325),(682,313),(685,323),(689,314),(692,325),(698,285),(703,280),(709,274),(712,280),(717,265),(728,265),(732,272),(736,322),(740,310),(744,327),(749,328),(752,322),(755,327),(758,321),(761,328),(765,325)],b)
trace([(269,276),(272,289),(275,314),(278,277),(282,281),(285,268),(301,265),(310,266),(314,278),(319,287),(322,289),(324,329),(329,324),(334,329),(363,329),(366,277),(369,267),(373,273),(377,265),(381,271),(384,266),(390,270),(394,265),(397,269),(402,266),(408,268),(413,286),(416,326),(420,322),(425,329),(449,329),(455,323),(461,326),(464,287),(470,295),(473,297),(477,267),(483,270),(487,266),(498,266),(502,271),(505,266),(520,266),(525,281),(530,282),(534,327),(537,322),(542,328),(573,329),(578,315),(582,268),(588,266),(596,265),(600,270),(604,266),(609,269),(614,283),(616,269),(623,289),(629,297),(632,327),(639,329),(646,327),(651,329),(682,329),(690,326),(696,328),(701,284),(707,296),(711,299),(714,269),(719,268),(723,266),(726,270),(729,268),(734,286),(738,327),(743,329),(751,327),(756,329),(761,327),(765,329)],r)
# G、I 配对比较
def pairs(x,end,ymin,ymax,ticks,lab,means,v1,v2,star,offset):
    def pos(v):return 547-(v-ymin)*116/(ymax-ymin)
    axes(x,431,end,547,[(x+16,'Q'),(x+48,'SI')],[(pos(t),str(t)) for t in ticks],'模型',lab,offset)
    line([x+15,x+15,x+48,x+48],[432,425,425,432],w=1.6)
    if star:txt(x+31,415,'*',15,bold=True)
    for j,m in enumerate(means):
        box(x+2+32*j,pos(m),27,547-pos(m),[blue,'#ba7985'][j],a=.91)
    for i,(u,v) in enumerate(zip(v1,v2)):
        z=x+16+rng.uniform(-2.2,2.2)
        line([z,z+32],[pos(u),pos(v)],'.43',1.45,.23)
        dot(z,pos(u),5,'k',.67)
        dot(z+32,pos(v),5,'k',.58)
    if lab!='ΔBIC':
        for j,vals in enumerate([v1,v2]):
            for v in rng.choice(vals,44):
                dot(x+16+32*j+rng.normal(0,2),np.clip(pos(v)+rng.normal(0,12),429,546),3.6,'.73',.45)
pairs(270,337,0,70,[0,20,40,60],'ΔBIC',[40,0],[62,48,43,41,39,35,29,26,17],[0]*9,True,38)
pairs(575,639,0,.315,[0.,.1,.2,.3],'与实测之差',[.097,.028],[.175,.161,.123,.117,.088,.076,.065,.054,.044],[.066,.051,.023,.036,.012,.019,.008,.001,.034],True,40)
pairs(712,775,.65,.92,[.7,.8,.9],'选择一致率',[.8,.819],[.862,.842,.829,.818,.804,.794,.773,.752,.737],[.868,.845,.842,.812,.793,.837,.803,.772,.801],False,41)
# H 选择切换与历史状态
txt(378,444,'切换概率',11.5)
txt(395,505,'此前试验',12,rot=90)
for x,c,name in [(417,blue,'Q'),(442,pink,'SI'),(485,gray,'实测')]:
    dot(x,445,18,c,.72 if x!=485 else 1)
    arrow(x,464,x,458,c,1.1,scale=5)
    for j,opacity in enumerate([.48,.27,.10]):
        dot(x,479+25*j,18,c,opacity)
        txt(x,479+j*25,-j-1,11.5)
    txt(x,561,name,13)
line([430,430,485],[429,421,421],w=1.5)
arrow(485,421,485,428,scale=5)
txt(459,411,'Δ？',12)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
