# -*- coding: utf-8 -*-
"""模型规模与下游表现。点、汇总统计及密度轮廓按参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],
    "axes.unicode_minus":False, "svg.fonttype":"none", "mathtext.fontset":"stix",
    "font.size":9.6, "axes.labelsize":11, "axes.linewidth":.5, "axes.labelpad":8,
    "xtick.major.width":.5, "ytick.major.width":.5, "xtick.major.pad":5, "ytick.major.pad":5})

def colors():
    base = ["#581d68","#bf417a","#982a40","#48a0d6","#e45845","#b30c24","#1865ba",
            "#301048","#82408b","#dbc0d7"]
    cmap = plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "RdBu")
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        base = [p[i%len(p)] for i in range(len(base))]
    elif os.getenv("NMA_FIG_CMAP"):
        base = cmap(np.linspace(.06,.94,10))
    return base[:3],base[3:7],base[7:],cmap

tasks,groups,bars,cmap = colors()
W,H=2173,1713
fig=plt.figure(figsize=(W/144,H/144))
def axes(x,y,w,h):
    return fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
for letter,x,y in zip("abcde",[0,0,740,1460,0],[9,609,609,609,1237]):
    fig.text(x/W,1-y/H,letter,fontsize=19,family="DejaVu Sans",weight="bold",va="center")

scores=np.array([[.730,.725,.764,.735,.724,.747,.730,.730,.763],
                 [.706,.681,.686,.712,.723,.705,.686,.685,.732],
                 [.590,.555,.603,.572,.587,.586,.575,.587,.607]])
scales=[
    ([5,30,37,100,170,500,1140,1490,3135],(-150,3290),range(0,3001,500),"千幅图像",
     [(0.49,.13),(.41,.21),(.46,.15)],[(.726,.757),(.693,.719),(.580,.601)]),
    ([5,11,13,30,30,333,306,120,225],(-11,349),range(0,301,50),"千个样本",
     [(.73,.042),(.35,.4),(.29,.48)],[(.715,.749),(.688,.707),(.579,.589)]),
    ([2,25,25,20,31,17,10,17,175],(-6.5,184),range(0,176,25),"千个采集位点",
     [(.74,.034),(.61,.11),(.58,.13)],[(.717,.761),(.690,.734),(.577,.605)]),
    ([.2,1.2,15],(-.54,15.75),range(0,15,2),"百万个图块",
     [(.08,.95),(-.26,.83),(.16,.9)],[(.731,.736),(.688,.670),(.599,.608)])]
for k,(x,lim,ticks,unit,stats,ends) in enumerate(scales):
    ax=axes([152,869,1609,152][k],16 if k<3 else 624,551,492)
    ax.set(xticks=list(ticks),xlim=lim,ylim=(.50,.85),yticks=np.arange(.50,.86,.05),
           xlabel=f"预训练数据集规模（{unit}）",ylabel="各类下游任务的平均表现\n（曲线下面积）")
    ax.set_xticklabels([f"{t:,}" for t in ticks])
    ax.grid(color="#cccccc",lw=.85)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set(color="#cccccc",linewidth=1)
    vals = scores if k<3 else [[.698,.766,.733],[.652,.726,.667],[.568,.632,.605]]
    if k<3:
        x=list(x)
        extra_x=[[5,30],[11,13],[13,25]][k]
        x.extend(extra_x)
        vals=np.column_stack((vals,[.699,.665,.587],[.725,.701,.577]))
        if k==1:
            vals[0]=[.699,.707,.725,.723,.725,.747,.730,.730,.763,.707,.725]
            vals[1]=[.665,.681,.686,.723,.723,.705,.686,.685,.732,.681,.687]
            vals[2]=[.590,.555,.577,.587,.587,.586,.575,.587,.607,.555,.577]
        if k==2:
            vals[0]=[.730,.707,.725,.735,.724,.730,.699,.730,.763,.699,.707]
            vals[1]=[.706,.681,.686,.712,.723,.685,.665,.685,.732,.685,.686]
            x[9]=17
            vals[2]=[.587,.555,.577,.572,.587,.587,.590,.587,.607,.587,.577]
    for c,y,(r,p),e,label in zip(tasks,vals,stats,ends,["形态识别","指标判别","趋势预测"]):
        ax.plot([min(x),max(x)],e,color=c,lw=1.75,solid_capstyle="round")
        ax.scatter(x,y,s=58,color=c,edgecolors=c,alpha=.79,lw=.7,
                   label=label+f" ($r$ = {r}, $P$ = {p})",zorder=3)
    ax.legend(loc="upper right",framealpha=.78,edgecolor="none",handlelength=1,handletextpad=.4,
              labelspacing=.22,borderaxespad=.4)

ax=axes(869,631,517,502)
ax.set(xlim=(-4,86),ylim=(.60,.77),xticks=np.arange(0,81,20),yticks=np.arange(.60,.77,.02),
       xlabel="预训练数据集中各类图像的占比（%）",ylabel="各类样本的下游任务\n平均表现（曲线下面积）")
ax.grid(lw=.45,color="#aeaeae")
markers="osD^XPvp"
points=[
    [(8.4,.710),(9.7,.7085),(9.8,.758),(9.7,.731),(45,.758),(6.1,.717),(4,.745),(0,.714)],
    [(3.4,.673),(4,.665),(6.7,.677),(3.9,.668),(.6,.687),(3.5,.684),(3,.717),(0,.683)],
    [(7.5,.690),(8.8,.633),(3.3,.688),(8.8,.685),(2.7,.667),(25,.659),(19,.704),(82,.708)],
    [(11.7,.640),(5.7,.633),(8.3,.658),(5.7,.609),(30,.679),(3.2,.648),(6,.691),(18,.662)]]
fits=[([0,45],[.721,.758]),([0,6.7],[.688,.674]),([3,82],[.673,.705]),([3,30],[.642,.678])]
handles=[]
for n,(pts,c,(xs,ys),(r,p)) in enumerate(zip(points,groups,fits,[(.55,.16),(-.28,.5),(.44,.28),(.45,.27)])):
    ax.plot(xs,ys,color=c,lw=1.1)
    for (x,y),m in zip(pts,markers):
        ax.plot(x,y,m,color=c,ms=4.6,mew=.5)
    handles.append(Line2D([],[],marker="o",ls="",color=c,ms=4,label=f"类别{'甲乙丙丁'[n]} ($r$ = {r}, $P$ = {p})"))
legend_style=dict(fontsize=8.6,title_fontsize=9.3,handlelength=.8,handletextpad=.35,labelspacing=.26,borderpad=.3)
ax.add_artist(ax.legend(handles=handles,title="样本类别",loc="upper right",bbox_to_anchor=(1.044,.985),
                        edgecolor="none",**legend_style))
model_ids=[15,18,3,14,8,10,1,20]
ax.legend(handles=[Line2D([],[],marker=m,color="black",ls="",ms=4,label=f"模型 {i:02d}") for m,i in zip(markers,model_ids)],
          title="模型",loc="lower right",bbox_to_anchor=(1.05,.04),**legend_style)

def categories(ax,order):
    ax.set_xticks(np.arange(len(order)),[f"模型 {i:02d}" for i in order],rotation=87,fontsize=8.6,ha="right",
                  rotation_mode="anchor",va="center")
ax=axes(1563,637,604,439)
values=np.array([
    [.676,.673,.662,.6575,.6555,.654,.652,.651,.645,.642,.638,.632,.629,.625,.624,.614,.612,.606,.597],
    [.618,.616,.603,.613,.614,.595,.580,.593,.592,.580,.573,.565,.571,.580,.575,.555,.560,.567,.550],
    [.568,.579,.565,.574,.581,.545,.547,.547,.554,.550,.556,.543,.541,.545,.539,.535,.552,.530,.536]])
for j,(row,color,n) in enumerate(zip(values,bars,[300,150,75])):
    ax.bar(np.arange(19)+(j-1)*.255,row,width=.255,color=color,label=f"{n} 个样本")
ax.set(ylim=(.51,.69),yticks=np.arange(.52,.69,.02),ylabel="29 项任务的平均曲线下面积")
ax.set_title("下游任务训练集缩减后的样本数",fontsize=11,pad=5)
categories(ax,range(1,20))
ax.grid(axis="y",lw=.45,color="#aeaeae")
ax.legend(edgecolor="none",handlelength=1.2,handleheight=1.1,handletextpad=.55)

orders=[[5,2,4,1,3,12,9,17,10,8,7,14,6,13,15,16,19,11,18],
        [1,2,5,4,3,6,8,9,10,7,14,16,12,15,18,13,17,11,19],range(1,20)]
medians=[[.550,.566,.535,.528,.550,.532,.545,.518,.552,.549,.525,.538,.545,.522,.535,.520,.526,.525,.530],
         [.595,.598,.584,.587,.592,.588,.578,.578,.577,.550,.553,.557,.530,.559,.557,.558,.540,.533,.526],
         [.654,.663,.631,.645,.650,.637,.636,.622,.635,.632,.608,.618,.595,.600,.586,.595,.595,.568,.557]]
highs=[[.845,.858,.854,.830,.772,.757,.767,.727,.654,.755,.718,.771,.716,.718,.692,.739,.640,.617,.611],
       [.926,.962,.963,.936,.875,.922,.913,.907,.818,.892,.890,.899,.836,.862,.813,.848,.893,.755,.843],
       [.970,.988,.960,.988,.985,.960,.964,.968,.957,.888,.950,.961,.958,.945,.939,.938,.966,.922,.953]]
lows=[[.395,.35,.39,.35,.38,.366,.39,.41,.34,.34,.33,.373,.34,.34,.38,.36,.437,.408,.363],
      [.475,.438,.441,.475,.446,.434,.426,.476,.465,.437,.438,.444,.430,.458,.474,.45,.416,.46,.473],
      [.510,.482,.486,.518,.486,.464,.484,.45,.466,.503,.464,.470,.479,.443,.483,.412,.46,.456,.441]]
rng=np.random.default_rng(8783)
for k,(order,med,hi,lo,n) in enumerate(zip(orders,medians,highs,lows,[75,150,300])):
    ax=axes([110,835,1571][k],1271,596,322)
    ax.set(xlim=(-.5,18.5),ylim=(.35,1),yticks=np.arange(.4,1.01,.1),
           ylabel="29 项任务的曲线下面积\n得分分布")
    ax.set_title(f"使用 {n} 个样本进行下游训练",fontsize=11,pad=7)
    categories(ax,order)
    ax.grid(lw=.45,color="#aeaeae")
    for i,(idx,m,top,bottom) in enumerate(zip(order,med,hi,lo)):
        # 分侧带宽刻画下界集中的主体及上侧长尾。
        y=np.linspace(bottom,top,130)
        a,b=np.array([.064,.098,.15])[k]*rng.uniform(.74,1.24,2)
        width=np.exp(-.5*((y-m)/np.where(y<m,a*1.02,b*.88))**2)
        width+=.08*np.exp(-.5*((y-m-.18)/.115)**2)
        width=.022+.378*width/width.max()
        ax.fill_betweenx(y,i-width,i+width,color=cmap((idx-1)/18*.94+.03),
                         ec="#2c2929",lw=1.6)
        ax.plot([i,i],[max(bottom,m-a),min(top,m+b)],color="#2c2929",lw=6,solid_capstyle="butt",zorder=3)
        ax.plot([i-.14,i+.14],[m,m],color="white",lw=1.45,zorder=4)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.025,facecolor="#FFFFFF")
plt.close(fig)

