# -*- coding: utf-8 -*-
"""各地区综合服务设施可达性。按图估读数据，缺失的第三近设施以 NaN 表示。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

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
districts = """加南市辖区 沙伊奥苏多库区 宁戈普兰普兰区 加西市辖区 拉恩宽塔南马迪纳市辖区 加北市辖区 克波内卡塔曼索区 韦贾格巴韦市辖区 加中市辖区 阿达东区 加东区 阿登塔市辖区 阿达西区 特马西市辖区 克罗沃尔市辖区 阿布莱库马北市辖区 拉达德科托蓬区 阿布莱库马中市辖区 莱佐库库市辖区 阿亚瓦索北市辖区 阿亚瓦索中市辖区 特马都会区 阿沙伊曼市辖区 奥凯奎北市辖区 阿亚瓦索西区 阿布莱库马西市辖区 阿克拉都会区 科尔克洛泰市辖区 阿亚瓦索东市辖区""".split()
# 每行对应一个地区。左列为最近三处的行程时间，中、右列对应 15/30/60 分钟。
minutes = np.array([
[[57,72.3,76.7],[45.2,71,84],[43.7,56.1,69],[35,50.8,53.6],[30.2,35.4,38.1],
 [29.5,40.3,43.4],[26.9,35.4,39.7],[25.5,45,47],[22.3,28.2,31.3],[19.5,37,np.nan],
 [18.4,22.1,29.6],[18.3,24.4,28.2],[17.2,31.9,98.2],[16.9,22.5,26.6],[16.2,24.7,27.2],
 [14.7,18.9,21.4],[11.5,13.4,15.1],[11.4,14.2,16.6],[10,22.9,23.3],[9.9,12.7,16],
 [9.9,11.6,12.3],[9.8,13.8,20.7],[9.5,15.5,20.9],[9.3,14.4,18.9],[9.2,13,17.7],
 [9.1,15.4,19.9],[7.8,11.5,14.4],[7.3,9.9,10.4],[6.9,10.4,13.7]],
[[57,71.4,73.8],[28.3,42.2,51.8],[20.7,36.4,48.5],[34.4,48.6,50.8],[17.1,31.5,35],
 [27.3,36.6,39],[20.9,27.4,33.2],[24.9,36.6,40.9],[17.7,20.9,23.2],[19.5,37,98.4],
 [13.4,18,20.4],[14,18.4,22.5],[17.2,31.9,66.9],[10.2,14.5,18.3],[10.6,13.7,15.8],
 [11.7,14.4,16.8],[8,11.3,13],[7.8,10.8,13.2],[7.9,11.3,14.1],[7.8,10.8,13.2],
 [8.1,10.6,11.8],[7.5,11.7,14.7],[7.8,13.7,16.5],[7.3,10.8,13.5],[7.1,10.3,13],
 [8.8,12,13.3],[7.8,11.5,13.1],[7.3,9.9,10.4],[6.1,9,11]]])
reach = np.array([
[[0,.005,.741],[.143,.242,.794],[.031,.166,.931],[.251,.7,.982],[.276,.693,1],
 [.473,.822,1],[.091,.796,1],[.324,.785,.99],[.261,.83,1],[.424,.783,.991],
 [.542,.846,1],[.504,.899,1],[.585,.915,1],[.312,1,1],[.371,1,1],
 [.529,1,1],[.854,1,1],[.841,1,1],[.908,1,1],[.997,1,1],[.998,1,1],
 [.789,1,1],[.927,1,1],[.826,1,1],[.922,1,1],[.92,1,1],[1,1,1],[1,1,1],[1,1,1]],
[[0,.005,.741],[.266,.626,.871],[.456,.95,1],[.389,.728,.982],[.438,.933,1],
 [.559,.837,1],[.296,.969,1],[.389,.794,.99],[.576,.952,1],[.424,.783,.991],
 [.729,.898,1],[.652,.993,1],[.585,.915,1],[.888,1,1],[.821,1,1],
 [.89,1,1],[.993,1,1],[.985,1,1],[.999,1,1],[1,1,1],[1,1,1],
 [.852,1,1],[.998,1,1],[.979,1,1],[1,1,1],[.936,1,1],[1,1,1],[1,1,1],[1,1,1]]])
counts = np.array([
[[0,0,1],[0,0,1],[0,0,2],[0,1,7],[0,2,14],[0,2,10],[0,1,8],[0,1,10],[0,2,16],
 [0,1,2],[1,3,16],[0,3,19],[0,1,2],[0,4,18],[0,4,18],[1,8,19],[2,8,21],[2,9,18],
 [1,5,20],[3,10,23],[4,10,21],[1,3,13],[1,4,15],[2,9,23],[2,9,24],[2,6,16],[3,8,18],[4,8,19],[4,10,23]],
[[0,0,2],[0,1,3],[0,1,5],[0,2,14],[1,4,28],[1,4,20],[0,3,18],[0,2,20],[1,6,31],
 [0,1,2],[1,7,33],[1,7,40],[0,1,2],[2,9,37],[2,10,35],[2,15,39],[4,15,43],[4,13,38],
 [3,12,39],[4,17,46],[6,16,44],[2,6,27],[2,6,32],[3,18,47],[4,17,50],[3,9,33],[3,13,37],[5,14,41],[5,16,47]]])

colors = ["#80bc3e","#c71a79","#92004d"]
ink = ["black"]*3
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = ink = [pal[i % len(pal)] for i in range(3)]
elif os.getenv("NMA_FIG_CMAP"):
    colors = ink = plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.15,.5,.8])
W,H = 2158,1719
s = 72/180
fig = plt.figure(figsize=(W/180,H/180))
def label(x,y,t,size,ha="center",**kwargs):
    fig.text(x/W,1-y/H,t,ha=ha,va="center",fontsize=size*s,linespacing=1.06,**kwargs)

def mark(ax,x,y,col,i,clip=True):
    if col == 0:
        ax.plot(x,y,"o",color=colors[i],ms=12*s,mew=0,clip_on=clip,zorder=4+i)
    else:
        ax.plot(x,y,ls="none",marker=["o","^","+"][i],ms=[10,14,15][i]*s,
                mew=3.8*s,mfc="none",mec=ink[i],clip_on=clip,zorder=4+i)

for row in range(2):
    dy = 887*row
    label(1218,10+dy+5*row,["仅含公立综合服务设施","全部公立和私立综合服务设施"][row],23-4*row)
    for col,(x0,data,limit,step) in enumerate(zip([307.6,1025.4,1760.6],[minutes,reach,counts],[100,1,50],[15,.1,5])):
        top=36.7+dy
        width,height=386.4,631.4
        ax=fig.add_axes([x0/W,1-(top+height)/H,width/W,height/H])
        ax.set(xlim=(0,limit),ylim=(29.4,-1.4),yticks=np.arange(29),yticklabels=districts)
        ticks=np.arange(0,limit+.0001,step)
        ax.set_xticks(ticks,[f"{v:.1f}" if col==1 and v else f"{v:g}" for v in ticks])
        ax.tick_params(length=10*s,width=1.15*s,labelsize=18*s,pad=10*s)
        ax.tick_params(axis="x",labelsize=19*s)
        for spine in ax.spines.values():
            spine.set_linewidth(1.1*s)
        label(x0-298,top+height/2,"地　区",22,rotation=90)
        vals=data[row]
        if col==0:
            for cutoff in (15,30,60):
                ax.axvline(cutoff,color="black",ls=(0,(3.8,3.5)),lw=2.45*s)
        ax.hlines(np.arange(29),vals[:,0],vals[:,2],lw=2.45*s,color="black")
        label(x0+width/2,dy+747,["行程时间中位数\n（分钟）","15 至 49 岁人群\n可达比例（%）","可达设施\n数量"][col],22)
        for i in range(3):
            mark(ax,vals[:,i],np.arange(29),col,i)
            xx = [348,1061,1796][col]+i*124
            yy = 814+dy
            if not row:
                fig.add_artist(Rectangle(((xx-18)/W,1-(yy+18)/H),36/W,36/H,transform=fig.transFigure,fc="#ecebeb",ec="none",zorder=-1))
            mark(ax,(xx-x0)*limit/width,(yy-top)*30.8/height-1.4,col,i,False)
            label(xx+23,yy,["最近","第二近","第三近"][i] if not col else f"{[15,30,60][i]} 分钟",18,"left")
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.018,facecolor="#FFFFFF")
plt.close(fig)
