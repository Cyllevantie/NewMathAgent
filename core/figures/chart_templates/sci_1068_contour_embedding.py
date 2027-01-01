# -*- coding: utf-8 -*-
"""双组降维分布。控制点为目测的等密度线位置，散点为模拟样本。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as MplPath
from scipy.interpolate import CubicSpline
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

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return p[0], p[1 % len(p)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.16), cmap(.78)
    return "#f12220", "#5d665b"

def smooth(nodes, closed=True):
    points = np.array(nodes + nodes[:1] if closed else nodes)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    return CubicSpline(t, points, bc_type="periodic" if closed else "natural")(np.linspace(0,t[-1],500))

# 坐标按设计画布从左上角起算，分别描述主簇、孤立簇及低密度空隙。
cloud = [(493,352),(484,317),(500,232),(522,166),(568,123),(636,106),(698,115),(763,150),(816,188),(869,194),(904,225),(919,294),(914,408),(895,514),(834,535),(781,552),(705,588),(654,594),(586,579),(502,558),(496,528),(509,463),(502,405)]
island = [(166,365),(193,313),(224,304),(276,321),(313,335),(352,360),(363,397),(333,422),(332,469),(301,507),(266,511),(220,479),(183,438)]
hole = [(780,317),(797,324),(811,363),(803,388),(779,380),(770,351)]
# 两组同一平面上的嵌套密度边界，由外至内排列
neutral = [
[(536,242),(540,192),(564,168),(603,144),(657,142),(671,159),(649,183),(603,208),(590,247),(602,279),(645,275),(665,301),(672,342),(728,363),(769,403),(803,435),(837,407),(865,392),(884,431),(880,494),(851,518),(815,513),(797,509),(757,537),(716,573),(670,585),(598,556),(579,534),(587,471),(582,407),(547,366),(531,325)],
[(614,485),(631,434),(657,410),(701,389),(747,393),(775,425),(787,467),(765,504),(725,544),(680,563),(631,552),(612,531)],
[(629,512),(644,466),(679,427),(703,415),(747,432),(759,460),(741,488),(711,504),(679,540),(650,541)],
[(826,469),(838,450),(855,447),(864,466),(857,488),(841,493)],
[(801,250),(820,226),(858,217),(887,237),(898,292),(896,348),(878,376),(868,380),(850,353),(838,322),(815,282)],
[(769,355),(776,324),(784,312),(798,322),(812,352),(813,377),(800,391),(782,386)],
[(194,376),(201,363),(217,366),(229,384),(224,400),(208,396)],
[(221,441),(236,406),(265,404),(296,424),(307,469),(290,495),(259,494),(235,472)]]
accent = [
[(497,317),(504,253),(522,177),(567,126),(611,109),(652,100),(710,114),(748,151),(773,185),(773,231),(780,267),(769,311),(768,367),(791,416),(815,445),(842,428),(866,435),(877,469),(865,497),(842,493),(815,471),(794,503),(756,550),(703,596),(638,592),(565,558),(552,537),(549,487),(524,438),(528,401)],
[(520,292),(530,230),(547,171),(574,151),(606,146),(644,131),(687,155),(673,177),(625,197),(596,226),(593,267),(610,290),(660,279),(677,337),(724,356),(748,383),(777,426),(784,472),(766,505),(715,568),(673,582),(609,557),(590,517),(599,453),(604,409),(578,391),(538,355)],
[(615,511),(627,468),(648,438),(668,399),(695,386),(743,405),(767,442),(765,483),(730,519),(694,560),(650,563),(620,537)],
[(634,511),(644,479),(667,454),(688,420),(713,414),(745,434),(748,467),(718,493),(698,516),(674,546),(651,541)],
[(732,270),(740,254),(748,257),(753,271),(746,288),(737,287)],
[(198,399),(204,354),(220,335),(247,342),(277,367),(308,399),(321,449),(303,481),(260,486),(233,469),(201,431)]]

def draw():
    red, green = colors()
    fig = plt.figure(figsize=(9.83,7.59), dpi=100)
    ax = fig.add_axes([0,0,1,1],xlim=(0,983),ylim=(759,0))
    ax.axis("off")
    rng = np.random.default_rng(8596)
    for region,n in [(cloud,8400),(island,1080)]:
        path = smooth(region)
        samples = rng.uniform(path.min(0),path.max(0),(n,2))
        samples = samples[MplPath(path).contains_points(samples) & ~MplPath(smooth(hole)).contains_points(samples)]
        samples += rng.normal(0,4,samples.shape)
        samples = samples[samples[:,0] > 168]
        ax.scatter(*samples.T,s=83,c="#939393",alpha=.075,linewidths=0,zorder=1)
    def outline(nodes,color,alpha=0,closed=True):
        xy = smooth(nodes,closed).T
        if alpha:
            ax.fill(*xy,color=color,alpha=alpha,lw=0,zorder=2)
        ax.plot(*xy,color=color,lw=1.76,zorder=3)
    for edge in [[(656,600),(596,582),(539,546),(544,499),(529,447),(520,396),(502,341),(504,248),(521,173),(579,122),(658,102),(711,121),(770,163),(794,192),(835,190),(888,204),(916,246),(922,307)],[(922,335),(910,393),(905,469),(887,515),(850,538),(786,544),(737,581),(700,600)]]:
        outline(edge,green,closed=False)
    for p,a in zip(neutral,[.23,.36,.49,.49,.24,0,0,.16]):
        outline(p,green,a)
    for p,a in zip(accent,[0,.27,.22,.08,.29,0]):
        outline(p,red,a)
    ax.add_patch(plt.Rectangle((155,79),782,540,fill=False,lw=2.55,zorder=4))
    def label(x,y,s,size,**kw):
        ax.text(x,y,s,ha="center",va="center",fontsize=size*.72,zorder=6,**kw)
    for x,val in zip([253,451,641,844],["−10","−5","0","5"]):
        ax.plot([x,x],[619,628],lw=1.7,color="black")
        label(x-1 if x>300 else x-17,650,val,41,fontname="Arial",color="#474747")
    for y,val in zip([118,243,376,510],["6","3","0","−3"]):
        ax.plot([148,155],[y,y],lw=1.7,color="black")
        label(131 if y<510 else 119,y,val,41,fontname="Arial",color="#474747")
    label(539,687,"降维坐标_1",39)
    label(66,355,"降维坐标_2",39,rotation=90)
    label(64,66,"A",63,fontname="Arial",weight="bold")
    for y,c,txt in [(122,red,"指标甲标记组"),(176,green,"指标甲对照组")]:
        ax.add_patch(plt.Circle((205.5,y),16.7,color=c,lw=0,zorder=5))
        label(333,y,txt,31,color="#221e20")
    for k,(x,y) in enumerate([(682,479),(554,434),(561,247),(701,176),(854,273),(844,469),(518,532),(264,446)],1):
        label(x,y,str(k),51,fontname="Arial",weight="bold",color="#231f20")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    draw()

