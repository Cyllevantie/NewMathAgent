# -*- coding: utf-8 -*-
"""分组网络、矩阵分解及模块关联。图中数值按参考图估读。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, Polygon, FancyArrowPatch
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
base=['#ee2024','#ff0000','#0000ff','#ff8727','#67ad37','#304ca5','#00afe6','#8528a0','#cccccc','#555555','#e5fbfc','#d8dff7','#ebd9e5','#ffe0c9']
pal=list(get_palette("auto")) if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS') else base
red,hot,blue,orange,green,navy,cyan,purple,grey,dark,ice,lilac,pink,peach=[pal[i%len(pal)] for i in range(len(base))]
def ramp(colors):
    return plt.get_cmap(os.environ['NMA_FIG_CMAP']) if os.getenv('NMA_FIG_CMAP') else LinearSegmentedColormap.from_list("scale",colors,513)
warm=ramp(['white',hot])
dual=ramp([blue,'white',hot])
fig=plt.figure(figsize=(2166/144,1431/144))
ax=fig.add_axes([0,0,1,1],xlim=(0,2166),ylim=(1431,0))
ax.axis('off')
rng=np.random.default_rng(8545)
def txt(x,y,s,size=20,ha='center',**kw):
    ax.text(x,y,s,ha=ha,va='center',fontsize=size*.5,zorder=10,**kw)
def line(x,y,c='k',w=2,**kw):
    ax.plot(x,y,color=c,lw=w*.5,**kw)
def box(x,y,w,h,c='none',edge='none',lw=2,**kw):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,ec=edge,lw=lw*.5,**kw))
def oval(x,y,w,h,c='white',edge='black',angle=0,lw=2,**kw):
    ax.add_patch(Ellipse((x,y),w,h,angle=angle,fc=c,ec=edge,lw=lw*.5,**kw))
def arrow(x,y,X,Y,c='black',size=13):
    ax.add_patch(FancyArrowPatch((x,y),(X,Y),arrowstyle='Simple,tail_width=1.1,head_width=6,head_length=8',color=c,mutation_scale=size/13,lw=0,shrinkA=0,shrinkB=0,zorder=4))
def mat(x,y,w,h,a,cm):
    ax.pcolormesh(np.linspace(x,x+w,a.shape[1]+1),np.linspace(y,y+h,a.shape[0]+1),a,cmap=cm,vmin=0,vmax=1,shading='flat',zorder=2)
for x,y,s in [(8,17,'a'),(8,527,'b'),(1057,17,'c'),(13,934,'d')]:
    txt(x,y,s,33,'left',weight='bold',family='DejaVu Sans')
# 上游网络
oval(72,76,91,19,grey,'#909090',25)
oval(67,76,16,16,'#aaa','none')
for y,s in zip([71,155,233,315,387],['关注的\n单元类型','变异点','节点','模块','系统风险']):
    txt(171,y,s,21)
for y in [105,180,258,341]: arrow(171,y,171,y+30)
txt(54,155,'01 02',15,color='#999999')
txt(110,155,'04 05',14,color='#999999')
txt(85,146,'3',15,color=navy)
txt(85,162,'A',15,color=green)
line([46,114],[236]*2,w=4)
box(28,288,87,55,'#e8e8e8','k')
box(38,320,68,18,'none','k')
def pointer(x,y,w,h,c,mirror=1):
    p=np.array([[0,-.22],[.54,-.22],[.54,-.5],[1,0],[.54,.5],[.54,.22],[0,.22]])
    ax.add_patch(Polygon(p*[w*mirror,h]+[x,y],fc=c,ec='black',lw=1,zorder=3))
pointer(70,235,29,21,'#5491c7')
for x in [49,81]:
    pointer(x,296,15,10,'#a7d4ef')
    line([x+7]*2,[304,316],w=1)
for x in [40,56,73,89]: pointer(x,329,14,10,'#a7d4ef')
oval(80,389,11,29,dark,'none')
oval(80,373,6,7,dark,'none')
for k in [-1,1]:
    line([80+3*k,80+8*k],[378,394],dark,3)
    line([80+2*k,80+3*k],[397,413],dark,3)
txt(438,123,'与系统风险相关的候选位置',21)
rows=[[269,295,321,347,373,399,425,451,477,503,529,555,581,607],[321,347,373,399,425,451,477,503,529,555],[347,373,399,425,451,477,503,529],[439]]
ys=[155,233,311,397]
links=[[(1,0),(3,0),(3,1),(3,4),(4,3),(5,3),(7,5),(9,8),(13,8)],[(3,4),(4,4),(7,6),(1,3)],[]]
active=[[(2,0),(2,1),(4,1),(8,5),(10,8),(11,8),(12,9)],[(0,1),(1,1),(5,7),(8,7),(9,7)],[(1,0),(7,0)]]
for edges,c,lw in [(links,'grey',3),(active,red,4)]:
    for i,layer in enumerate(edges):
        for p,q in layer:line([rows[i][p],rows[i+1][q]],ys[i:i+2],c,lw)
for i,row in enumerate(rows):
    for j,x in enumerate(row):
        oval(x,ys[i],16,16,red if j in [[2,4,8,10,11,12],[0,1,5,8,9],[1,7],[0]][i] else 'white',zorder=5)
for y,s in [(187,'变异点与节点映射'),(282,'节点与模块映射'),(377,'跨层富集检验')]:txt(785,y,s,19,'right')
line([796,962],[183]*2)
txt(953,155,'模型甲')
txt(825,182,'←',24,color=red)
txt(921,182,'→   →',24,color=red)
txt(857,183,'//',20)
t=np.linspace(0,np.pi,40)
line(907+26*np.cos(t),180-28*np.sin(t),'#ff8989',3)
for x in [827,882]:arrow(x,207,x,190,red)
txt(811,217,'编码区')
txt(909,217,'非编码区')
box(823,238,69,65,'#d0d3d4')
oval(842,256,26,25,'#ff8a96','none')
line([831,847,852,866,874,864,869],[285,283,261,251,260,265,277],dark,3)
u=np.arange(828,885)
line(u,284+2*np.sin(u),'#152a48')
mat(906,251,46,43,rng.random((23,23))*np.linspace(.02,.36,23),warm)
txt(892,320,'靶向扰动与信号测定')
box(828,343,25,18,'#ff6565')
for x,y,h in [(828,363,24),(855,343,6),(855,351,36)]:box(x,y,25,h,'#999999')
line([899,899,959],[380,353,353])
for i,w in enumerate([53,41,14]):box(902,355+7*i,w,6,dark)
txt(967,365,'**',19,rotation=90)
txt(896,403,'确定模块优先级')
# 扰动试验与矩阵分解
txt(234,522,'目标单元的扰动测定',21)
txt(256,577,'306 个关联信号附近的全部节点\n及阳性、阴性对照\n（2,285 个节点）',21)
line([112,414],[662]*2)
line([119,176],[641]*2)
line([281,339],[641]*2)
txt(230,638,'± 500 千单位')
for x,k in [(172,1),(278,-1),(327,-1),(370,1)]:pointer(x,662,31,18,'#151515' if x<370 else '#999999',k)
ax.add_patch(Polygon([[213,700],[223,669],[233,700]],fc=hot))
arrow(170,688,121,725)
for i,(x,y) in enumerate([(57,755),(87,763),(114,757),(61,783),(106,792),(130,779)]):
    a=np.arange(16)*np.pi/8
    r=np.tile([16,12],8)
    ax.add_patch(Polygon(np.c_[x+r*np.cos(a),y+r*np.sin(a)],fc=orange))
    oval(x,y,21,21,'#ffe9a9','none')
    txt(x,y,'ACDBEF'[i],17)
for x in [160,315,503]:arrow(x,770,x+34,770)
for x,y,s,k in [(227,742,'B',-52),(272,742,'A,D',-12),(217,783,'E',-30),(253,783,'C',85),(287,780,'F',-55)]:
    oval(x,y,42 if x!=217 else 36,25 if x!=217 else 29,'#d7d7d7',green,k)
    oval(x,y,24 if k==-12 else 18,16 if k==-12 else 22,'#bbb',navy)
    txt(x,y,s,16)
for i,y in enumerate([732,784]):
    oval(386,y,52,44,'#f2f2f2',navy)
    for j in range(i+1):
        oval(386,y-8+18*j,34,18,grey,green,25 if not i else 0)
        oval(386,y-8+18*j,19,14,grey,navy)
        txt(386,y-8+18*j,['E','C','B'][i+j],14)
    oval(377-9*i,y+9-9*i,10,8,orange if not i else navy,[red,purple][i],lw=4)
    arrow(417,y,432,y)
    for j in range(4):
        u=np.arange(438,482)
        v=y-18+j*11
        line(u,v+3*np.sin(u*.3),cyan,4)
        oval(482,v+2,10,9,orange if not i else navy,[red,purple][i],lw=4)
        if j==0 or (i and j==3):
            box(462,v-7,13,13,'white','k',1)
            txt(468,v,'E' if not i else 'CB'[j//3],13)
for x,s in [(99,'扰动工具库\n每个节点 15 个探针'),(257,'定向抑制\n测试单元'),(430,'单元信号测定')]:
    txt(x,848 if x<300 else 834,s)
for x,y,w,h,n,m,s in [(579,618,130,120,82,83,.48),(770,618,87,120,78,52,.72),(916,641,131,74,50,86,.48)]:
    a=rng.random((n,m))**3
    if x==579:a=(.5*a+.3)*np.repeat([.55,.03,.19,.27,.47,.46,.98,.69,.7],10)[:m]*(np.arange(n)[:,None]/n+.66)
    elif x==770:a*=rng.random(n)[:,None]*(np.arange(n)[:,None]/n+.6)*np.linspace(1.4,.6,m)
    else:a*=rng.random(n)[:,None]*np.repeat([1,.95,.76,.3,.01,.3,.52],8)[:n,None]
    mat(x,y,w,h,a*s,warm)
for x,s in [(644,'节点\n(20,000)'),(818,'分量\n(60)')]:txt(x,587,s)
txt(797,544,'非负矩阵分解')
txt(979,626,'节点')
for x,s in [(559,'单元 (214,000)'),(752,'单元'),(898,'分量')]:txt(x,685,s,20,rotation=90)
txt(729,679,'~')
txt(874,679,'×')
for x,s in [(812,'节点集合富集\n模式富集'),(982,'分量强度\n差异分析\n与比较')]:
    arrow(x,749,x,843)
    txt(x-16,784 if x==812 else 796,s,20,'right')
txt(861,863,'构建模块与调节节点映射图',21)
# 模块目录与淡色背景
oval(1650,361,1000,518,'#f9ffff',ice,lw=18)
for u,v,w,h in [(1598,343,180,155),(1480,251,33,84),(1337,347,80,33),(1414,391,52,60)]:
    oval(u,v,w,h,'#f6f0f5',pink,20,5)
    t=np.linspace(0,12*np.pi,560)
    line(u+w*(.24+.12*np.sin(9*t))*np.cos(t),v+h*(.27+.11*np.sin(8*t))*np.sin(t),pink,3)
for i in range(10):
    t=np.linspace(-1.25,.35,100)
    r=115+16*i+4*np.sin(t*20+i)
    line(1598+r*np.cos(t),344+.77*r*np.sin(t),lilac,9)
for j in range(23):
    if j<7:x,y,X,Y=1165,197+12*j,1630,144+j*24
    elif j<16:x,y,X,Y=1172,310+(j-7)*16,1790,565
    else:x,y,X,Y=1935,297+(j-16)*9,2070,159+(j-16)*11
    line(np.linspace(x,X,200),np.linspace(y,Y,200)+rng.normal(size=200),peach,2)
    if j<16:oval(x,y,42,8,pink,'none',7)
for x,y in [(1819,186),(1857,205),(1888,244),(1902,276)]:oval(x,y,23,28,pink,lilac,32,3)
def group(x,y,items):
    for i,s in enumerate(items.split('|')):
        txt(x,y+i*23.5,s,20,'left')
txt(1100,38,'50 个功能模块',21,'left')
group(1100,82,'单元周期|  3. 准备阶段，数据复制|33. 准备阶段，结构单元|42. 准备阶段|12. 第二过渡期|40. 第二过渡期|54. 分离阶段，连接结构')
group(1100,268,'能量转换与物质交换|19. 基础材料合成|  4. 能量分解与老化|  6. 复合物转换|43. 氧化供能，支撑结构|49. 氧化供能，分解装置|37. 氧化还原平衡|10. 周期节律 1|24. 周期节律 2')
group(1100,503,'信息载体与结构|17. 多组分调节目标|34. 信息加工|16. 非编码与反向信号|51. 信息拼接|38. 位置 03')
group(1100,669,'其他可诱导响应|13. 数据损伤响应，节点 53|56. 热冲击响应|  5. 干扰响应|14. 信号响应|18. 核心通路传导|36. 调节因子响应|46. 内部防御响应|11. 数据损伤')
group(1463,82,'装配单元|59. 装配组件|26. 单元生成|57. 单元生成与末端结构')
group(1463,197,'支撑框架|27. 中间连接结构与管状组件')
group(1877,82,'加工与转运|53. 内部转换|30. 折叠响应 1，节点 04|  1. 折叠响应 2，节点 05|44. 表层与输出 1|20. 表层与输出 2|21. 表层与输出 3')
box(1426,341,739,530,'white','black',2.3,alpha=.94,zorder=5)
txt(1446,372,'目标单元特异性模块',21,'left')
labels=['8. 网络生成与压力调节','48. 单元黏附，节点 02','15. 流动响应，节点 03','28. 末端单元与迁移','41. 骨架重塑','39. 基底结构','29. 损伤修复，节点 07','35. 局部连接，节点 08','47. 网络生成，节点 09','2. 状态转换','25. 纤维分解','50. 调节信号响应','31. 协同响应']
groups=[[7,8,9],[28,29,30,31],[32,33,34,35,36],[23,24,25,26],[37,38,39],[13,14],[27,28,29],[4,5,6,7],[10,11,12,13],[1,2,3,4,5],[22,23,24,25],[19,20,21,22],[15,16,17,18]]
for i,k in enumerate([6,5,8,7,12,4,9,2,3,0,1,11,10]):
    x=1442 if i<7 else 1806
    y=[406,471,535,624,689,753,818][i%7]
    txt(x,y,labels[k],20,'left')
    ids=groups[i]
    for j in range(0,len(ids),4 if len(ids)<5 else 3):
        txt(x+34,y+26+(25 if j else 0),'，'.join(f'节点 {q:02d}' for q in ids[j:j+(4 if len(ids)<5 else 3)]),18,'left',style='italic')
# 关联矩阵，每行按色阶量化
tables=(
[
'fc933501100010011000001222200110021000',
'00084400000000000001000001100001020000',
'30011099600434100000110001000000000000',
'10001001397722211104111200100011410000',
'00000100001133300000010110000012000000',
'01023301000000085500000112200011023000',
'111010210100000000edb21010000027410131',
'00001200202010100100044421000123001000',
'00111200000000000120001166600000003100',
'100000000000001010000000002c5401130310',
'00002100001500000000001011000054330000',
'10001000001110000020001510000000765030',
'10000100000000000004411000101000240e98',
],
[
'9987101331432313704333115',
'0006500000101000002001000',
'fc161ff12124001021025301e',
'2100000011101011214010000',
'1000010554000021111310102',
'3863100000963101203113000',
'1010100571a0ba52264110100',
'0052000852412277124333021',
'2145100230704453775031000',
'1311101002000000314111113',
'0121100220514154119040410',
'0021200101100200111554100',
'1100020111000031101111854',
],
[
'olkjinilmptnmupvviklnlnmnnmsln',
'fggikrkpllsnqqjjqjhoilkjjnommm',
'menadogkfowtvuonxplolnijommlkk',
'knongbddgpqoqnlrtvrlqmihphkdni',
'ngngehehdenohomiohqhnmigmlnemj',
'nljmpymtooggikmjkkjmjjkkjpmqll',
'npnpqsorpmjliceefilljmjgfopijk',
'kmlkmdgfmmdhgoonimhnklhijklhnk',
'jlimotrroiihhklgdefmhnljipnomo',
'mmlnoiqsnmmmilkkmjkhhimjkppnkn',
'nimmmnhjmnnmjmjjnimkklcehmljkk',
'hqnmsgkmqmkhoooukrnpkmidkffgml',
'knmrrpkptqnnlllqnprppmihjkifff',
])
for x,s in [(230,'目标单元特异性模块'),(687,'协同调节节点'),(1295,'增强区域内的调节模式'),(1866,'调节节点')]:txt(x,947 if x==230 else 940,s,21)
txt(452,987,'模块节点\n标准分数（特异性）',20,'left')
txt(1287,977,'−log$_{10}$（错误发现率）',19,'right')
txt(1840,970,'log$_2$（变化倍数）',19,'right')
for x,y,cm,labs,offsets in [(696,970,warm,['0','0.005'],[-20,105]),(1302,971,warm,list('01234'),[0,23,46,69,92]),(1854,964,dual,['−1','0','1'],[2,44,81])]:
    mat(x,y,106,9,np.linspace(0,1,110)[None,:],cm)
    for dx,s in zip(offsets,labs):
        txt(x+dx,994 if x!=1302 else 996,s)
        line([x+dx]*2,[y+7,y+10],'white',1)
stars=[[10,13,15,16,25,27],[0,1,2,5,10,12,13,16],[1,3,4,6,8,10,11,12,13,16],[5,6,7,10,12,15,16,17,18,23,27],[1,3,4,6,8,9,12,17,18,22,23,27],[5,7,10,11,12,27],[5,13,14,15,16,23,24],[5,6,7,10,11,12,18,22,23],[5,6,7,11,12,15,16,17,18,25],[12,19,20,21],[22,23,24],[0,1,4,5,8,15,17,23,25,26],[4,8,15,18,23,27,28,29]]
for p,(x,y,w,h) in enumerate([(365,1023,662,249),(1057,1022,481,250),(1572,1018,590,255)]):
    a=np.array([[int(v,16)/15 if p<2 else (ord(v)-97)/24 for v in row] for row in tables[p]])
    mat(x,y,w,h,a,warm if p<2 else dual)
    line([x,x,x+w+2],[y-3,1273,1273],w=2.4,zorder=4)
    for i in range(13):
        Y=y+(i+.5)*h/13
        line([x-8,x],[Y,Y],w=2.4)
        if not p:txt(350,Y,labels[i],17,'right')
        if p==2:
            for j in stars[i]:txt(x+(j+.5)*w/30,Y+2,'*',21,color='#bcbcbc',weight='bold')
    for j in range(a.shape[1]):
        X=x+(j+.5)*w/a.shape[1]
        line([X,X],[1273,1281],w=2.4)
        label=['关联节点','模式编号','调节节点'][p]+f' {j+1:02d}'
        ax.text(X,1289,label,rotation=90,va='top',ha='center',fontsize=7.5,style='italic')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='white')
plt.close(fig)
