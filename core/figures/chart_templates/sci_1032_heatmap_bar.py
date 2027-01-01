# -*- coding: utf-8 -*-
"""多模型在不同输入条件下的性能。数值及误差范围由图面估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Rectangle
import numpy as np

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

W,H = 2169,1374
fig = plt.figure(figsize=(W/160,H/160), dpi=160)
ax = fig.add_axes([0,0,1,1], xlim=(0,W), ylim=(H,0))
ax.axis("off")
unit = 72/160
rng = np.random.default_rng(8557)
pal = list(get_palette("auto")) if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS") else []
theme = os.getenv("NMA_FIG_CMAP","").strip()
cmap = plt.get_cmap(theme) if theme else LinearSegmentedColormap.from_list("rose",["white", pal[0] if pal else "#f4a7b4",pal[-1] if pal else "#b83978"])
def label(x,y,s,size=21,ha="center",angle=0,**kw):
    ax.text(x,y,s,ha=ha,va="center",fontsize=size*unit,rotation=angle,rotation_mode="anchor",**kw)
def line(x,y,X,Y,c="black",width=1.3,dash=None):
    ax.plot([x,X],[y,Y],color=c,lw=width*unit,ls=(0,np.array(dash)/width) if dash else "-",solid_capstyle="butt")
def box(x,y,w,h,fill="none",edge="none",lw=1.3):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fill,edgecolor=edge,lw=lw*unit))
for x,y,s in [(12,17,"a"),(987,17,"b"),(1571,17,"c"),(13,933,"d")]:
    label(x,y,s,38,fontfamily="DejaVu Sans",weight="bold")
scores = np.array([
 [.58,.58,.58,.56,.57,.81],[.60,.59,.60,.61,.60,.82],[.57,.63,.63,.64,.62,.87],
 [.66,.68,.64,.66,.67,.94],[.61,.70,.69,.68,.67,.89],[.66,.73,.67,.66,.68,.90],
 [.63,.66,.64,.66,.74,.94],[.68,.68,.73,.70,.73,.92],[.70,.72,.70,.70,.74,.93],
 [.61,.66,.67,.61,.65,.93],[.67,.68,.72,.71,.72,.91],[.69,.67,.74,.71,.71,.93]])
models=["领域模型","轻量版","基础版","大型版"]
label(386,128,"不同提前时间的误报预测—数据集甲",22)
for k,top in enumerate([172,322.5,473,623.8]):
    label(129,top+66.5,models[k],21,"right")
    if k: line(136,top,636,top,"#dedede")
    for r in range(3):
        y=top+r*44.4
        label(643,y+22,["逻辑回归","随机森林","梯度提升树"][r],18,"left",color="#444444")
        for j,v in enumerate(scores[k*3+r]):
            x=136+j*500/6
            color=cmap((v-.55)/.40)
            box(x,y,500/6,44.4,color,"white",1.4)
            white = np.dot(color[:3],[.299,.587,.114])<160/255 if theme or pal else v>.81
            label(x+250/6,y+21.5,f"{v:.2f}",19,color="white" if white else "black")
for j in range(6):
    label(136+(j+.5)*500/6,772,str(j-5)+" 分钟" if j<5 else "0",17.8)
label(386,804,"相对告警触发时间（分钟）")
label(386,832,"信号组合  乙通道 + 甲通道")
ax.pcolormesh([824,844],np.linspace(757,172,257),np.linspace(0,1,256)[:,None],cmap=cmap,shading="flat")
box(824,172,20,585,edge="black")
for i in range(4):
    label(851,683.8-146.25*i,f"{.6+.1*i:.1f}",19,"left")
label(908,464,"曲线下面积",20,angle=-90)

keys=["领域模型","时序模型","瞬时模型","归一化模型","特征模型","系列轻量版","系列基础版","系列大型版"]
col_b="808080 a3c1ad 90b4ed 80bfff aaf0d1 eeeefa ead4e3 f3c6d5".split()
col_c="8d8d8d abc6b4 9abcef 8dc6ff b3f2d6 f0f0fb ebd7e6 f3ccd8".split()
col_d="999999 acc0b9 a5c3f1 99ccff bbf3d9 f1f1fb eddde9 f5d1dd".split()
def chart(bounds,limits,ticks,values,errors,refs,legend,title,kind,variant=0):
    x,t,right,b=bounds
    low,high=limits
    def Y(v): return b-(v-low)*(b-t)/(high-low)
    wide=kind=="d"
    names=keys.copy()
    colors=dict(b=col_b,c=col_c,d=col_d)[kind].copy()
    if variant==1:
        names[4]="通用基座"
        colors[4]=dict(b="c7ceea",c="cdd3eb",d="d1d8ed")[kind]
    if variant==2:
        names[1:5]=["信号基座","增量模型","融合模型","通用基座"]
        colors[:5]="b9b9b9 f5d470 f9b38d b5d4f9 d1d8ed".split()
    indices=[0,2,3,5,6,7] if len(values)==6 else range(8)
    step=(right-x)/(len(values)+.6)
    for i,(idx,v,err) in enumerate(zip(indices,values,errors)):
        mid=x+(.8+i)*step
        color=pal[idx%len(pal)] if pal else (cmap(idx/8) if theme else "#"+colors[idx])
        box(mid-.39*step,Y(v),.78*step,b-Y(v),color)
        for h in [-1,1]:
            line(mid-5.6,Y(v+h*err),mid+5.6,Y(v+h*err),width=1.2)
        line(mid,Y(v-err),mid,Y(v+err),width=1)
        ax.scatter(mid+rng.uniform(-4.5,4.5,3),[Y(v+err*a) for a in [-1.16,0,1.16]],s=3,facecolors="none",edgecolors="#33333366",linewidths=.6,zorder=3)
        short = ["领域型","时序型","瞬时型","归一型","特征型" if variant==0 else "基座型","轻量版","基础版","大型版"]
        label(mid+6,b+13,names[idx] if wide else short[idx],16 if wide else 18.5,"right",45)
    for val in ticks:
        if kind=="b": line(x,Y(val),x+12,Y(val))
        s=f"{val:.1f}" if kind=="b" else (f"{val:.2f}" if wide and high<.5 and val else f"{val:g}")
        label(x-8,Y(val),s,19,"right")
    if kind=="c":
        label(x-84,(t+b)/2,"平均绝对误差",19,angle=90)
        label(x-57,(t+b)/2,"（越低越好）",18,angle=90)
    else: label(x-(61 if wide else 58),(t+b)/2,"宏平均 F1" if wide else "曲线下面积",20,angle=90)
    lx,ly=legend
    length=55 if wide else 36
    for i,v in enumerate(refs):
        color="black" if not i else (pal[0] if pal else "#ff0000")
        dash=(6,2.6) if wide else (8.6,3.6)
        line(x,Y(v),right,Y(v),color,2.3,dash)
        ty=ly+i*(39 if wide else 26)
        line(lx,ty,lx+length,ty,color,2.3,dash)
        label(lx+length+13,ty,["其他模型最优值","系列模型最优值（微调）"][i],17,"left")
    box(x,t,right-x,b-t,edge="black")
    label((x+right)/2,t-18 if not wide else t-21,title,21)
label(1274,49,"误报预测—数据集甲",22)
label(1885,37,"工况时长预测—数据集乙",22)
sig=["输入信号  甲通道","输入信号  乙通道","输入信号  乙通道 + 甲通道"]
bt=[.4,.6,.8,1.]
chart((1046,99,1502,232),(.4,1),bt,[.77,.598,.663,.758,.78,.826,.844,.81],[.014,.011,.008,.008,.008,.008,.007,.007],[.826,.877],(1249,194),sig[0],"b")
chart((1046,394,1502,527),(.4,1),bt,[.831,.773,.856,.878,.947,.838,.892,.886],[.006,.004,.005,.005,.006,.007,.008,.004],[.929,.962],(1249,488),sig[1],"b",1)
chart((1046,695.5,1502,829),(.4,1),bt,[.872,.814,.872,.905,.939,.926],[.006,.011,.007,.006,.007,.004],[.928,.965],(1249,790),sig[2],"b")
ct=[9,10,11]
chart((1655,85.7,2115.5,232),(8.75,11.5),ct,[9.53,9.88,10,10.02,9.88,9.24,9.39,9.31],[.02,.02,.03,.03,.04,.03,.07,.04],[10.29,10.02],(1862,108),sig[0],"c")
chart((1655,380,2115.5,527),(8.75,11.5),ct,[10.99,10.44,10.53,10.47,10.66,10.53,10.33,10.18],[.03,.03,.03,.09,.03,.04,.05,.05],[10.66,10.29],(1671,475),sig[1],"c",1)
chart((1655,682,2115.5,829),(8.75,11.5),ct,[9.44,10.01,10.11,9.31,9.14,9.32],[.015,.035,.04,.04,.05,.025],[10.2,9.9],(1862,705),sig[2],"c")
chart((73.5,1007.5,694,1238),(0,.745),np.arange(8)/10,[.49,.399,.345,.398,.602,.625,.675,.622],[.009,.012,.009,.024,.02,.004,.018,.009],[.63,.672],(208,1160),"状态分类—数据集丙","d",1)
chart((806,1004,1430.5,1238),(0,.38),np.arange(8)/20,[.257,.265,.231,.273,.309,.335,.361,.327],[.001,.001,.005,.006,.004,.002,.001,.001],[.341,.361],(939,1159),"状态分类—数据集丁","d",2)
chart((1544,1002,2168,1238),(0,.445),np.arange(9)/20,[.303,.309,.324,.315,.338,.302,.311,.359],[.003,.011,.006,.012,.013,.026,.009,.013],[.357,.423],(1677,1159),"状态分类—数据集戊","d")
for center,name in zip([384,1118,1856],["便携式乙通道","十二路乙通道","甲通道"]):
    label(center,1360,"输入信号  "+name,21)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.015,facecolor="#FFFFFF")
plt.close(fig)

