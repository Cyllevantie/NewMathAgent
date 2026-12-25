"""1:1 standalone matplotlib replication of d00470 (Nature Fig. 1).

Panels:
  a: 指标丰富度 vs. 绝对纬度 (°) 散点与对数线性拟合及 95% 置信带 (按区域类型分组)
  b: 全球区域分布地图 (等距圆柱投影)，实心圆表征大陆区、空心环表征岛屿区，颜色与面积双编码指标丰富度
"""
from __future__ import annotations

import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon as MplPolygon
import numpy as np
from scipy.interpolate import CubicSpline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.size"] = 10.5

# ---------------------------------------------------------------------------
# Inlined Natural Earth 110m world coastline polygons (zero external deps)
# ---------------------------------------------------------------------------
_WORLD_B85 = (
    'c-n1!*|Ob6uI#^@XELII8c5zZ$(CicWZA93K6Xcc$&LH(msOY&TngLUdsvH$tN{fi5{du&KfnCz!~guB|NQ4FW!ulP-Cyham+UKT'
    'eE&1Qmj7=5Ij{Ry=Xw7;e<OdFcNG01ujl)<`*~gKqVk%u)&Kr?`=4+ByqO<J$Nl@h(Ru&1Z0iNb{KbA>^_bV;t<Ep&JG;RB|Mm0z'
    'o918E|L51SzE*t;`&;I}LtZ|=<@rIht*4`P5A&7wh5gIAp(;-~|FquF=Qzj{u2G@&lU&J0s>q$o5B(mt`>DUa`E@?^-'
    'tH^a(;sC%{juJ%Q;i#x8<@9w=_AOe5^bbIKW}WTf9n08{jS-x=<C;w-'
    '`~w!`035(bqj;;VQXFQ;2!+0k9lot%(^`5As1?M?AGM1k1X>S*Zg~z_q99~)#lK?R=s$)vA*wSKL7n>*L=x2zjPT|d6GH%=QjUBG'
    'LTIludP4a7dh6i?vEVn_jLci%*ndHWuM=^E;ZNY`UqO9g64R%^^WzVdW&`ahSn!EdGlV^RWG?7Z8~SwuDe!dzhB+fyVf%ddHngOI'
    'Wf&{WS>(tmuH)oy>#T|Io6HH8t!sWcFC?IvB&3CUFyv?C$9;dzg!=+K3sQXw{5}p{d$BJmm0b==I?siK11%@Ca|p$xOAp;W5%<sT'
    'O7Jjb)K6%-};W%sNGjSWi6a*qN~p6y8c>ab1=Gp$hqc8KeVhLnvR8TR2#^(^oIPk$-'
    'bQ*C=<JGWR3oaM?7@pR=M};Hl^ufvpj{4pnN^e$gCZ(?8-'
    '7+r%Yzi>D>?eDj(R_iaF;H&ZjtKiP@yE&e>WBy#CtPQoMgtVSdObRqkPpT3Oe+Hk;ca6I<8%vqusGxGty<;?^CktNgpH&7sSKo@>'
    'Y+GwfaQFFLf{zOQbp_2b1Jx*fG$*42u>UJ>qVKBs@P9*S`6bO7Z(*D#QbP8c2eQ9nbUyx8_B%LvEU{^PIy?L68V-'
    'z%5q3a)FL7I^R`FRAzGS4WdQRMb+@daTpW8JRP?{<?Cxhl%Wr(bGkz?S9jG$+)-'
    'B(amxk^3ZZ79I{VXUU%QYdHNg|8|eAa>jme1|Cg>k{g|~QWQgqshQ7MpV|T2V&^oV3j6rcjL1eeWa$3nG%LnSRCpCw<5Dqcjw9Ng'
    'w!_$^8JhtA|npv7_XWmcmw-vca-ma@uHs-l(i@vC@M?7qTbeWfRHm{fPalgJFW?rl8J>K9nZsr8^@GY9HA-'
    '~D)eh`_pBDDd#96WXqu35iqO;#~EvYPs`kGu{i)`7nd%gVz~65Y3IJt+(n$@Z7eQ$wVOd0C$>_t4$>Svyh|>;2h7K9$V*VY9P(Ad'
    '-y*%hug5J9C?#Q~I6G+@)4<-CeiwCplf^VXFHX-Hh#eJykhC)z45{Ag^A}G}Ob|Pjgq)+v_?eybjVi%DTzbBRb>}s=HZL_eS-F-'
    '2Gf(v=XxL)#~eUyKYuJ)_K}>8N;e3SI?RG7n=8bnUQR3W{-'
    'Qm4%*hnxpX(n5QP0zv)<Q6tKwQuC$65f){34hYy8R9L$hy4r)eG$>z%hr;-'
    'jonNw!2ouYhrA)Q?>Ii0^T_4motG`9iR5S7g_T3D7mJcY6Q6RonZgt#ujRaKTxvWcTBt`7xk=saUm9&Si$yj;6Xk&YT8YU~CRfGc'
    '#XxN%H!u{3D*$n(n%uvEKXaxYR*}U}(N+*aFnC6bF0RK9*g0EYDER`(>o&V5z^iA6wVGryhoU;644L%U)35(fp(<&gaXGr;Rr07q'
    'uhygm#3ptVz;^Jk+B+HnX>J8Wfp1eG`$qQ?6tqw3c&~TbEH>uRCN`WM(!!=+u)n>pKs#p)thR)bL-'
    'M8XsAAhpmlnPL{@GGFS7?DMstu4)fC0&Yd!Q?YckfY+Fq+V6(HMTV!^r-'
    '!x)G<Se{@S*iwBX2sbKqf5_ilI=2dQuWMfX3dMP{IxpTW)q?=ik!;*c5TbG4!o|1@pi27EVlZ2`G9MjhDVs|#q%NLi`a0|b!L8;E'
    '>Q6^WdF;lOgI>F%TzGVA9fP&=Am%}<l#3SZW~T>%hr)x%_UI#d-'
    '%go!+ObtH`(Oow^XsCZIeTW<(yChK^~2nVWDM$i>`fj``4J(<6dCZ4m>|*s>U9AP8RcvZo^sIv4JBjx7)=3<*n&|7VgLydGB*>*E'
    '&TGj}mq59(p6UU&yt)8C?KCysUU!y+ZQuU*DvVd_D5=HoJZE{Bro0qBe-'
    'P;^+lw<hZ*XEwWTu9e^;E&HWm6(~G$yML`DrEyXl@$QN#Pj9?Aqg3Pp+73lS4PZ_U829D^lCTC|=19j;=DDJe`Og7n4WH^Vq`_)6'
    'j1U`)L)hv!MZ;b<~(g%aMsDuHrpSydgu<vUGCOT9)7)@3Z!QiSlZNG>c)3}!13o`hr$wMWWDuSeLAJhYZ3rv6m_KL|#C|v^#&A_%'
    '1fgdLT(AE~aOV};WWV`+9;d6;N+a_j2OwllcWC#%<UW9><TWnkW&Yf+YX?XVHA3+fjR<{@W5KZq+U5lotjed~)OYYvp3)x*HcLH{'
    'MpZbU_-'
    'l#Y;j<I;;S|KL3=eOuO;?w2ywzU@sz=>iv?ogGPDcKTTkeJ=wjACF_l@+wiz_e4xG4Y7BA^iy9^i}S>V4O~JVjkzTLJbhgxK43wR'
    '9|}EUKv|p!6aw;am{O7FCo9#9(m1uuawXRb~Cjuf7bg6OPDi?%`9KmWyWoTu3`Zz!$K0DM$hbJ$B%M5GfnPGT&feyYV|$PJyMfp#'
    'IPGyjC94KH3P}MoBLcT5l<Dzal|tl`oc@X6j@`e@ln^&u8!G7BsgRoB#aEpG3=?E28Ye|Pz3-'
    '7kpQ;_01kF@y?g{O2bqQrM^_I<5DAHgs~U^C)v(PJei~RWn3b}ggWOyV5AN0%-'
    '&Gbq%P~<bf~W>JMI50&!Lx9frz3n9b)xI?&B(5+tBM?=JKQLAd4u3EmyQN$yxrx<HWWLMM;VsOj$g;Fi4?Xj29yYHwAOpS0~NaL*'
    '#fjCheY?3&`|TTQV}2D{4<@7cDqa5MnE2Tu&^z)=HZ37i!AuR<9p$38vt>}(WyfdC+xXJA}5UY5fHdp5j%|(&@JNB^v$8yVeq>wg'
    '>#L7-3*<v|C=L)cs9~zDH7RCx_8Y4h{w?a#OZFA?IiNOL}5E@M-'
    '|H|=(`0J(51H$E~id#Gi%KOd$Bq}WDnMD@iqf^){8DnK~;5DFURaXM<I9DC6X~Lc+ELUtWY;a!w>T{0`FphX=r(>|Gb@xhHsP4W!'
    '>E=LE)+AKFf(EITMl}N?@P*Co<=Y7r0Z^G?ai!Sd%eolByr)#pca37l8V@Tfq*ywa9|_IcD2c<Lv6rV|NSb&T!KJrA69h#Siyj{P'
    'Fqy9E^EJ%rUemU;Ulx`NPu>puM@Zwg(-'
    'Xfm&f$3|}NnUz%yswb$Ga>2VU+KFct_zG(&wx79dCU0WmDU3Mgv!8_iYd*6V;%wzPJKq+4-'
    'i(ttx#yzwyTRa6>%yF@!Kr)KxC4(n7Kj@f`akxvQe%DUPNeKT;V1j#gKK%R{XQyarJJEeRl>O<4-'
    'mFf=umw~$a{*6;f%m|~#QJwN7c%sbw|4JwXwu`v%<^fe)2`u>A6Lt~51y;GLB89Airqc1We?_yk2wnh1s9z%_QksWr=Pc-ph(8{K'
    ';Ro}BwZ{HVfR4YIl_nr0JjI(;Wro0RgwXg5{}Bu+v1n7rl=ir%!Bl(m4vS397a19y3qZDAR?&tsk{K7QQLCXB3kLXyw-'
    '&jHqp4H_@edrqxxx8JUUoO;rVtFXjih-4zl*ZSq<#4Ig+K;<ar>A!)Zo&gGuNqji?K#1~SgZx@eY)sQwg1-'
    '8Bz4yIYeINQk&Tr)JZeFSs%%pTs70*!A+}^@_Q9s(!9Vhn5nxJwIRCCqtyMIc+suHXU=?EOcD!v&|RT-'
    'Y9zRT|OO$=X~|Z9X|ivQ+&g-g6z<xEf~q!57=Lw+2IQ}zcppk4!^o)rXj**u??EsHl$49Pdf)$)6T|QI6U9k+>|Z*-'
    '6N>8%llqk=IqUvb=cf{d|rK22t*Ih)3^gw{Ev}Q<e37bP7omUaDE9w<`L_;22VipHVUp4PsDkU)l#Oe2N5Cg{VD@!xiZVpB)HCQt'
    'G+NI{I4E{Xi|*>)bBonp6!JMW!h53v8L+SlVHB$iwDvX=b<_CyTv%9(T36!x<Z>x?Ri9Jr~gI*0o!-'
    '(gPvR0NKIYM?&(p1A%~rkmmfz%M~4IUIz9R)^<10ocXCL)Wk$nXkBb@f>!-'
    'ZL%7R<F9x6d7p^T@HZ@=o%&v2GTv&S$qCID$W7lDlZDmAV7Zc$etYj`f5aqhdXQ=hB4>b1@XT-IX@s(UO5;<m^>j99)SZjrZut{l'
    ';=5FvL24)X`GdP2K~pX6?f?b{s)8+%7K!!VCAxM=G3NS3CHyDBK^^fuJ=Pzh*s$hW)>S$Uf;UUA3Hl}F^rCH57QSTaJ>LqwhmIaW'
    'GyuAtw4UZlQxT(gm90)MgFJ%HJkfLFKN!)-dnE-5kp3}l_+p5e|2*wyU?j&eUd{!)TwP=c4D47Xv>Zgp-'
    ')O~4XCPTI|9ILpp)=}56D=tCMlW;i!FW3K=jR`nm!m_%&V+D!?UlbzZfDYr*rhh2ij5UEw;r7XMQz$WQ$%NA~BF>~ZWSkb!zw{W1'
    'FgK-Q%v-'
    'mA+AV(_}S@QSaR<K!4^=g^~oK20e7+Qr#+f0m9g?ell$`<p=;A)nbya(3ZA>tf{kToN59l@c~Z~RYo(;wfhu!F843E{&*gBdCpJ2'
    '_aVq&Z5fo1-dX5FRMo>2=8JF8*J$6iT-ghMD)F_(ug}|08Rq_HK=~#7lJFbR%ayu%}=G*)T*IfNHX&M)70~$014p$W7qD*hGqj72'
    '$#UU)&=h^y?_hFH&SF7SRzq3v&ZC@qug1wEB+C?!4MFI@dRlC|fL%N{A6`n55tb_FUq_$YC#z{0?sru~Wh!0fAqP>7T^7PRgvHYv'
    'Hk_y%RSP;JriT7M0NxBj=#qc=}8&B&Eb&@GCfAetSK+&5k@#)%_Qy%6Ur-'
    'R=)cuK%5?n3o56OlHn9NisSzf$7#XhbDVzt_Ceg3eh<`z27jlNUPxy|vIMLY6yIV%Oi@}FyJ!Bhm?`<ZviWmUu;Z(4*J6`hoONYK'
    'M%l8hjCm_@zr`m5OzOIcFW<k;n>Z(bs|%h`G&Y^i|3rAXI<Vr{eOCsTQLzSWkg(7dPtO20YHZU3m?pNY4he?TqcdMrslPgfT}?*S'
    ';Vw2_KH7(eF*S&+BQ1gEb_a-W^cXq<vcFAkFiz`Zchn7&aC!0cM0l)0-0NYshk=SjYXw&$H3$uQ7s62!KC(Kg&C%v-'
    'Gc0&sUi_cagGPcQO8sDsMa3TrXa?fl&B3!OX^g!Fj!Y766yrHG1Fn?=Nf!84bBPS3JrqM&dvhJl)!nqiX4080!zgghwx>u{(j_BS'
    '0WBVi69k@1#iJ)O?n@xNHF%iHwTiqq6^TnU-#@&XK+)O?*#-gSmb-nLjf#9>1odlFPI*L9FMCasgZnHz9X(LTX3+TJwWy7#o?sAW'
    'VDU43{o;(^m}0$lqsCC=ErRCHmIm3IM}ueJYnp93g;-'
    '>f468M7?%NmR>ic<jDCQv<#nX79mtFhxT*KU>Z8+K|buDb;6lbebK*>0oN)5YYm?5!8!+A^;lrcRChx-'
    '8CaTI>I+mb@129yb}4RIiQ*)1}+31}oGp$^3f%zByT$DnhN{jfYBhPC>psznoP{|Oyc*4Vio{#b~>r5>)HxH_R$HZX$dr6yz-'
    '`n8c035o)gz9<|o=Q2uWd%ovHiX}M#?$AfKK`UT;4&a1&rGw`ZN8|-'
    'tz{lhfwL$;I%v3XGV1tA@Z!Os9_FQ`u+FXvJ5$yl&5CS<f-Y=1|mX0hG<G59iwu32Tz-lmZ2}%3aF^e9UxGk{isZ5JkEnm|E2&>4'
    '{tXses&by;x5J>nekOZqQvF{O|Uu|Jf6|*MC8^=Z<$ci}*tpqz@&gxFO!rau9*s|?%f{PA*`7pwaZz`em`4m$DSWv5u3<%h(gMrl'
    '|QB7~m5{Fj0m|CZ!yPKn|5zXXSiO(TG^`ubW(HfzD%WBz%qS@mTp0%DhCx#(c08%7NdZr4FRV8uQWk)2wg*hl!ouwg%<Bq|plrbV'
    '<zA(2%N%gV_539PRlw>^|9%~c;R0YYOqePQmcsP%J=t*<fwu`jd{M1=pat|vx!+V)2T09O%g8Y0ozfsFfWJQyQ&|PC@0Sqy_L5E|'
    'lm-$>q(j}oO9rxvUTpQu0=(0eaU2uBhM7<W{-!+8-y3(Z%OG?SWTZ!f(R2=t`s{=AW;=DIKn7XaoDBkmE&8*zv_z#$Zs-'
    '|ooL6%o&o#hB`QYm|XY;Uq<q}Z+4J+BG87Yo-CbtQ~+&EhU@$BI|vR%k>rHp>pJ;Nk7BUnPRM?qAgAm`|*t1=*hW4AdU=JI&3wl#'
    'WaX#y#`q@l=Vd^8B!0K7EuAD|0ORwS47fi2;myj{te+a++`c{QH-'
    'c)SVSS=Ni$&jt|M}2E#uxr3{b=DQLDE`MrrTAa%^wD9?hTiBDev#cGDm>;Di~iNiu^1P^@B*0p2L74j*kt{6@QcGXG96^igWl<rk'
    '6S5c3G{h;Y;{Z@vu8q;L@6SVg0DNj2D#T6e<%405d$eYhO)!Qp6#ZRDal{JK^?)6FCoWE}6ZS(y+&E_R1joQCz=M!11JSX=37s);'
    'Fz5E)PnK>1BUf<Mtj}^&CtSrF81M5>C!K;;w{JPjNywV^Y@M5fU2k%lxx_gS-Jf5QSe|g$s7jWE9nE_LISRLhnv}ExB<-'
    'pP>r!=XnR3mFzrM%^^^6>8NDK+#%bk7Vg6Rlf`#o?(oe`Yy!+oNzz7F01mxY!KK(R<1bYq`x~<S0p8jqUV`_y$=z!ni&0@imWlxx'
    '3yymDs%?y@{JMEX7=vvSi14wSlpO<F)C8%iXg$J6;Wc$<k7b?7XQ3mpbK-c(YoI?kR#5v}$d6(OU9F^<5d-'
    'Z@<hXTxU%^w`y775_H;XhP_%b{<lxd@&?s|6ud7%yGh8j*6Xh~|MO;j;5q-'
    '^EVMUNk!?>{I<m+!TSgJ!!sccDp(zkKjOJlHaCX?Ud2IzQ96TS#QIEiDx-)wyA*4Zsr~$As5G=!u<|i_>Kj2`uk2N!T8OI+k3b-'
    'Ia!9XT60f{CG3vp~MA>##pb7DSy{aw;vYp3?@kpdyCi#Cj{ZPjz6>rnpf-Ty9&*w1^_50N1l2Cf}ehgq$rwrJ>BpmeXoYOq8?vrw'
    'xU&KiM31=bf(n8^@ZX9Yx&d7_s#-'
    '^L1~4PX+I|5rW5Uaj`Yzw41uf)K4fGi~62yrh@{lO|w@lyJB_R3Y%3AWmsm=VCrkcd#+nAJiZXHLC@+Q-'
    'dLm0$E%(j4RTZjO8#TQZFH<VWbg$$-qH&6@TOeSvTA0u@Xv*D8m$zQ(N-'
    'zQ1CXRXc!*60({Ex47mSd=bMXO1JJKIfCq{n!y~fSIx$`%QsFcDnncwve~Uk1q?fw6!bx$-'
    '5`~HOSg|`N=z=hF?<jQ909x4`%Z2_TC0sn_Njt8fJQ(>n=DavfWghBMDr%Kx!2)87%5B47QH&QZA;p9v$`%s-'
    '&Ov3VaV|&l+>&#8%(Iqfp_Wa`volPzIlg_fAd4(%9!9i*$*#aK+C7hQMiEm1@PeG0%Rbobgi%}imRKOQ94wv^!;Kf^_~>T#VuGf='
    'hgW|gf!oO6LYxV<8bNGBVL>SZGS3$^rO5f!E7s2?0!c1Ch$IWgE{_XvBr&Y;tmtifs)-'
    '@j0of)7{SAw;ZLggUiZ!oCgNjl~Z45^&q0(wN@-'
    '0=gA@~v&hrBqxf`&>p0MT>pQHN+$N(cN9emX4bL2VL<ug*+vBDj3Vfll6q6U8rZBov-oJN$QJN6jVMofKiKq-'
    's(jD6qxZpK%UW@T&@(l$0F;*<8Un36e8<)Y)v2CC_cQUWrc!iQB+7_n@I?;;)x=v%BGLJF1nBg4|VgZ5~ZX{_*aM4%f9j@EtG-'
    'tlFkjmswv0X~NF$gd@mKD&EQ0uYh8P#vwBEAQ;ic$)!f(qM48)2-EP)lES84vLI`nP&kPV4kS-nu{w72p#MZJe6LUv)s$A)H>b0c'
    'MOg9lHN?0mkrfPB&=Q}YY{^z#g2fFZfo>F8mbYM0W<^;gM(Tnmm)Ppd`eTmhQAInjcC>9ZrDZt|t_D@Zc1ogG6fA-'
    'khP4>(;l4P#i@8Gz-snQ?>Efp81+q+uu{p_Qcj%=s7>P~524Q!>kQkA2_-'
    '=>~H67K2kHVHD|Mo$$B#dPI{8*b!HQnlY2V;rjW);c##An3ikSDk2;);?SY)Z5MdQ2lQ#qF7k69fvJL`lSnH+&z*aZy|-'
    '>cNI{4u!BUe)=M8j|m#J6R9sA1eB*YUpIO=95En3IukxPelc3q&i-'
    '(~9i%|%y^Ov(*!B6tPkPVi*85{r)5@tBip0D#kcYIq*6DxY4?v+V!%Ip$cAgrB@5@8ii(be?V5Q45Jd<B7GS26p^-'
    ';%m^vCsnI6IU_zWi`uW^?L=MXy8|6lSc>W};MjjSI8-&WG|qa_(b+nJ;-'
    '2xi#Xnh!(Z()1NX3?RNM1!JaDtBs`MU3<e~xT3g)f>hHe^|EP`I{i?CvjNfpCM_=&PjHp+(sL?4N-BTuOLBb->*<-'
    'RY(jvFMyr)n9=n#zUyz(04s118kp6Jyi=KA!NJ)R%%=Q}ll<+kc$Lqpv&qdFuA2pM5vY8#M!1FuPJ)y(z<IiD@~v^#|qN5wk2AI3'
    'u6;o6eyPs{^MUG<NtAVTVVGQ0EV@uYYJZ7Dh$&L0MW0k5HTagGWFp{6LHdXF7_Am<xJVKyMoydf*N<|V&Y^LGo}Ln1R^3e<8XbT*'
    'K4O{jkwNv|0AnnFsMnLRuU4?8j9=j5n##G0ULOi#Uq2Y>x89xxvU8YjrHJa$tJd9Mnvs0VUYqudb@X2GJEf~9LvrTU8@6a8EaA5_'
    'cWM?oWQZRBiHph>1l2jY!0by@G1w8IFQ$zf_)%K<CAYmmpwBOWGmNrU!c-'
    's%oD&6fLMs7_}qnbRzj$!LU{tyCCV=6rb0tZ9`t+3069wfNGW$*p#;Z!+f{3u**6nPdO%r|)8vjw49EPWiw>rUs=@oK=qt9_GANA'
    'lKTqCex8%^<>#=noQ~sDUJ>NK=B{diK_QBUKMN&n!4&5AZw%k>y6T0&vUyV(kGBY0b;FJI4q~_`&;!2X2NZ3k){tr@{nkOj7Guw1'
    'xBE^J`@~6XQjc3A0V8qv|-;dP;f$cVoyaQ5g<4^x3V#Ry<4DvU-`GBR9)c=4}7@>9JO~>YV}%*fj&ib3AW-'
    'X8b4+7&?8HIAn=BIKCGnww|~9yf*lfuqzm6XY{ZXFM7t_IfQV$_tFH!Up}NWfbtB@Q>&DN`Yq>eg%`irX&i*PevQ1Br&$2MDm3D3'
    '>1kq6W2oY4|V>Bp`iKFZc^(<RG&9fVt7{!bRz_nV_(2S8}g<1#%<zR0QS)p{^okHcF=Zbnd=e<Tw5MX3j83akhn!xqysCU6s0X=x'
    '-0btnzx>9K8hlc51TTXBf)AQn|Ge(+{<ofhMlU&>2$DzGrrYJb{=q)dkQUD#D4<l!}rf3ggy&WbT$51m@OcbLyL7^hcGBQG(^}sM'
    'E%UOfsB~$_r!3asO6ArevK7&<4V+ulI$w>P~;YaxK>Mre%NEhR;H6>rZ$?}@umT<>Re*Qqbq{^tSO}pg#72@T^N3RR?D`+iVV(E&'
    'QPXVif8UcIV9`OWL;U)aB<NA=5xNMwOWZhRIs241{AtB%9#x^qHF4!EonUZcF^oeVl?V=|3vjCyTWK}n>XkftNc6448-'
    'yVq}$)Q*PZgatEu8|6pLfR<TxrMSjWX~f9&IzV{>UuyqI2rO6l#Ch(tQYpHMkhf%A_?D+7IaEeNcJ?dv_|Xwo0u$8nRIfCRuh6{@'
    'py;Rn4*vYHBC5pD{*#G_;l5COCI}1fEjXG^g{0<6o<{;cO0VpLwLJ~4~vozgkpRQX-dI#f0N~OKTyj%qix_>r$Cw^PYSw%SXiAyV'
    '-914Q5$FE2NE^S$Y5oAimn-'
    '(l|UB_;ld~o>@EjG5pPBSLQYbN1R$wrWQCp<#Vu~l`^Ca&6Jje_ys#idON`<?d#+$(E3YphwO1W^`E@PUqMty%>4FVPQA&<}sFKM'
    'UhQDF*QHn&HM^h4#UxCT2rSL&vrTYd5ib4@=C9GH@SOS0rN5p;rQZgXx3w~1;nS(R1Xh=%0x&QD+0)q_Gy1VkF%AvmhpdCuCZ5V7'
    '1DbJ+)2OyG{Q@<j+3B)duvd!68K$bXm3FFcG=x4Aas#YMww<C%RGN^<;XM07a>6v0k`!3^)oRZRkOzQG~|5;+JvrgBF0m{4*)|T&'
    '}JS-K1dvBoDqBy-'
    '3aAPXGoG4L*GNA=_TTcE3i951p6;xj978U5Rtr#(DDG~qlPL|3YLw4`QgUcV&tcb8jp(jdCl{EeVsZ`hMefx{TDaY0sO3PVm(khf'
    'olP8CxNE?o>J!ShNRYs{Oy*>f(mhC&6a~=RDR3c}GPa6RJB1h~ofl{b`Z8>klu@{EZ$C1kzbcN`|!A}+4WI8-SS-'
    '{grvJ+HZvSpJsAzIwXvq>^p5&dq6xT#n)t+B6By8GgJ2fo1I)`Y^C)21Yoy3}_rr6NOBVQB0;1cpmirmF$dwd^=l7~JgT66i@FoZ'
    'SuBz~j)}g#tOVX6fbO_!A`B4p1C3G}H?}<%D~)j7T3^{1LRrl4H7tLM;Q8W-'
    'u8U!bDjT!j4WSVRY!2fagD{M{vjq`2O?1*AahiB)($NYCB)Z>nZ;E?X5sFZAnr+^f_v7_ER270%Yb_?<~=rDpQ`YN6CUTF-ikK&e'
    '%D7P{f+lV^Xo{i2v#{Wm29pjfz9ouy`CQXFVRu&mxiI_V|ee(O)6pUn?r7so39!Gt453d4ykkL^_L;CMIL0LV1DYLEWNe4U6WE#D'
    'p~0{rvuq^opBn<Fv+I41NV`w<Gfy0pM%G2ttJe4mc?Fj2jTq*M~GoqJE+t%?mM=vjXpfO$>l`iAgNRTw$xL?rO-AAPuFaP8G};_B'
    'L9t>;Zn37l5Y#RmIuf17$Pyevfs?{w2dd7R|n;g9+*2<>_QDR=jxOW0B&Y{s#Qi?DSsBhxdga;yB%?cMm>P^GI%wEW9z}9KIcv+s'
    'v}!5t$80@)E$z0s5fF<V=m>{!1w2avX*QF2X-'
    'hn;{qHGWq+KI`}=BpMX?`BS2BjB7pACvUR)P3I8au{NS&+A<(t9Lh%n@zsRn;wq*$jh5a>LNi-'
    '2~98R|u$L50f>|7U04yyuBpWc3s&l@k)0Met0lOV}54?nNNnJ4{YJgCeA1U~%f6HTe4k$9McYI4VkrbvlU)*f0<_QgzcaqXK5^H`'
    'MQRa~$L<D{wrlNH(%*fq3{?vJnkE5mgg?S2I5!C^g@yS9Yn``_LIa6GcI4`tE_qMp3*V~o~(efz%VtIf}6FN*T=KYKJ+H;}@Xu?7'
    '0-jJni^4ozr%Qp%kv&@ysX(-'
    'vK_EYe_9T5TS>+{Silg3mVEP=i^$ha{yqc|@5+ccO&JbcoYYRg!B&2nf<(D01l8XS3ZFV_jPojcX5pv0^6$>|a431iYkeFD=va%C'
    'GKFU45j=57Bv;|62*Y-'
    '*vy=hvl%4MbtQZNUpm8c*oHHNwBC6d&r@1+F}za%N4ZEgfubGjT$iFs%v>U?PYfja5Fy7Mj8c!9+TmmpZM=L-'
    '{cc#_pRne9vEB*>xn%2U-FhI7~9K(IGWfDf(xzB`S9i6CjLdk*wLi*-I|XK7;6B@-btN4-'
    '!)t|YhGEA{mY@IobwY+S<G6gDOIHN?tcGmZCF0Wf}*jvASgMR3Pq4!3v|BlsJXoO@HrDwo*a#qd2NsMM}3{oAIY;R%l4GS;Vgcdm'
    'FlxFpRZu^o5B0@`<lbE&Y0lZYB~gFrSCbtnd1z%siHvL+7%yvUD?D=x2Ygg$di_{9iXd_;dCuisIBZzSxG%&zX^cY?>PLRN5Q!J('
    'oX2s?sz4XEKg)Odk01WNCgyafx#LjL^~D>R;W7ID<<GVwRAUMWsh7gc}_f%Hr|wkRQINMYLc_K@*bk*E`}bJfYxa%bp9=|^6Aa;E'
    'c<QT50IK|Cbz8duXWLtebip4L{=eOtaS>&&mj?10JIq)Kf$JG&%kGAuj@69lI9HVb?3hchTqGir{qqo4pWSXiyM?nVWyEhGeBsMd'
    'M<&asH?9QII(Nj9MMNOE4EafIHma5L;4A3>I5ZBboEM{7K+E!{gz?Wl|6e#l#|d6Bwf1~-;q)C+{R$HBshX(<A0V-'
    '%RE6kYmK97P0dVig+1JS)oPnyuf=q>LGht#-nH0D5P}4_6AC+f-'
    '%pSTZwhc6klLwMt#M`XoR$>%mMbNEosSY!&2)EQ(Iw#!D6LE{?VR{UiPY1P^eWVuS|}y@C9-LOn2H&B4S$-'
    'hfg0UdY%vJ!V@=&h@j}K-'
    '|4q&M6c@Sj#lTd=gF(e+BwZnQ7)R$f>DbWfwR)a(6BIk5C0dEP?ZeuUtM}I}M2^O^)yiZjPK54&t`v?J|MQ75Vk0TQ_n=NR3x}Ow'
    '7mMCieJXgBXDZ$Y8OR3lU)YWcq97D4bsg^?0+>`6dn!hr=-'
    '_ZPKcF6RNvdJpOp17}?&TW^6TF?bzuD3;pO3pFP=I>KX1aS~5ZG!y9lC~OLXATy4w<Ar*0$*5n?yYcq|X5i1bTDMxL4y&b&!VbNp'
    '}?CM7Yj@&CINNtwb6h6SOUuCn10~Q1yy{mUKkN`(YfWZlSF5yayEf4-0Jwn(ox_4P*-'
    'xZK~cCmRGgf1|%cF^3I?SH<QRfYC^UCBGKn;uc_5|v?)B0aK&2#jq`#<P@t||03In&q*_g`Ldt>sSZW*eaF$%pds(t$O0*To{}mS'
    '!Lm0N21S&%Q*s9Fj;s({D)wv5UbXV<cE5S$i=9RID33L16T`eQ`_M61zGrX$TRuiIGuxUp3qK6h?x?bh;AFFn3Hv67edDL|=)Crj'
    'XVFkelXrWn0M-DKn12Mb;%Wi1O;g2`#Y+GtW#}QI23B`@(uq`R9*C=AtZ+gh1bV#$+z~8MOh$qg-'
    'UA8N<xKtf)Y-dUslr4<6M&ef-BmhkwTC82Y-%X;agD#4TF*K-'
    'k=hT9yDsa&ul=Wi#6=MIg4!T;W(#c`mC5n$>Bu*8t5lZ|scJX2$3l#T#x~F_<QtJTTDUgeDj2_*Z9&*lgqr^I;C$0d^#(E?o@(a4'
    '8L?v$sq6idS;HstO1-R(}MlnEl&8y2@g!x~xI`1t(=df<b%`6#j5m!r)_(+Jm`HueQ-dWf)DA1>NBWzhv9_a+zmEPio@c2(<RvGD'
    '}Ku<ruU+Df+4Q2}X{IqboS`#teToM%O0m=)V1)2$&pXMbK=!afGGcldl9*JMj&;`gteTi=$MHzm!K`ED78SFrcdcszOdmvAWqMb%'
    '{bj5mrg|KLSX-'
    '<lreV)A<K<|dP0xnWRagg@X+Z4%1&EzT6({0WzP=Y@kv{Cpj;FG{R6Y%T>WHmV0SJeYjYh9B1YH6jeqq4)YiY{bPym1Pn9xmG+Bk'
    'TNaS3QIv>h`W}sbg#;y|kN2OOoybz%BsX35#uO7<cwhXP9YhV=33XK%S30TF*<>#4wvXf8G6k4f0lU?C+E%DL_;UwpsCf4gqz|TL'
    'HM6Wcj_^$~X1%R0p`ID#4pCvJ<AEzZ%LZ)l^6pDG^VV9UJn5cY28FaH?RG;)ZD>uBQ13hf74qL^PAj=7f%OWif{e2FM1#td>cwN_'
    'D~NGgNaa`t?<X(e{vxJhqSljWeF?%{9dS7{6Ut6d{LCGGn)AGm*m%lsE!4l|AhYtU5uSRu2J2h-'
    '4lCb~NXDEpf6mb?&1LEq8a`qRcmr@U9ER1r7D&TH-e!<q7+}&IfI&)nzwV0g|u{m|C6(rl@*4ex#yRl3HO-'
    '0%Woa77CXwpoLs6d_c1<<QREPRSiB}xGSKK0)${|PmJrBa~(EBcF&6Bol=Jq-hR*yoKUF7=>ViiaE-ZZo>XoC5D+S(c=c9sZ33;6'
    '`a=X9i0;8T3Y_f_Qzogh#Mf-7U0+ZcgmbflOgE~bsJ~+=EI|gIle`o?WUQ+8I;;VTcq!?yp7my0-Y7_a-'
    '(4fPeR_h{KPd46A&=|<a?oB0YU81DvZbz;Wg~>K6Q!nv)M_}#tF~Pdpffb&#vuNXRxs!zBPWWHW5iiqpg<<x7lhaA7GU#Ysei~pN'
    'm5*i^mUCZd2THpB|(2_DHQC*UNdWw5`O_H92NV-fZ)XHPx1SAH@bW{rHNnLjYG%!lA1l6rsjhJ$srMfwA`9nJ-'
    'g6R^V2yv78P$M)V;{bSE<D)HgH*Kh;Q;_^?u25ZjWLhPz*0m-'
    '8stjhorQ{P*GKrwm#)gozD9e=K=8nLq#t%?Tbn4>YxW=)$~Z_NRL>k<1#<1diCo!nX`KoX76=(R<T`L%NjAwv(4;Kcu_+z6nJ0R`'
    'FCs74l-'
    'fq8u<=}_Rv}O@fE}7kRC^3dwrHS6B2224MfW|&t@yr5${3c5oG8J5`46EV6=BXq*_cP$Ih!MYtel!y9*&2{v_x4lqhA&HsHWU77j'
    '*Xzat>&_Gi&a+c?=Ix8QJkQkWgv#qYoTB&%?i)D7?RQlbo~MrWU5T|;Tgcb5Y+qV!q4Oz@$N8H7pW=3-'
    'q<Xah!5xg90n5_}pYWNVrb>(whdoGF=$zN~FAdp1Kb04eOBvg{KBz&<zwTi5{}0V1fmso<lOi0m9?EZc1^9h+;k()Jrx&!~)FSLN'
    '-h3fjE=Skr7o5z5YCGH%Ucz8*p79?hveRH*SBWJ1xjBJsW<g%J6EBjAVTAYS-#qM-Xpc)De-mzMKPxJn9gfszhZar7k@hLmJO)`$'
    'K2<xe38Y%6%e4z84{Dfxj$73d|N1&~s`M9sA)Jt>DoyHfAtO9}G@5>^aT4M*MycZ}r_KmGbn`Os`t8T(6%Hso<(F1#SosNmgKGwR'
    'LJ$UQ_Cts><6;-'
    'l63?>*_aqL_}<V=kw5u9)6lb^zxL0Rz{yAR$)c7|~Pu^s_)%+mzod&^nXQo$N?~>L7AKD+M@Y5&og|ud|*+u_cavU5RXpnx-wWS~'
    ';Cvxo3H9yq@s7f|`<hBnB8txx*U2`}&8fOWby-'
    '+j#&>m$6D9T12*uladVDU5qExS=gnJvl(HaL;&M*!zP2LaE>>Lihhce`tQXoqr7j*{f|dk1;3~=E9#{hcj!qN1<JarG|ME7tr_ZN'
    'AF2-4=bt`_nDzu9O4KFgSwhiT@4g5*AgM`OR_t6*O_T>0D>GdN^PEjB+v(yJ9&gD0U$2<AaAAQCLFYMBAvvyjAuM$R^TJRuGhe$-'
    'tG;oTNi%hhH4OjAFr0JVOUY#_Ks;du9(M01VNfeQn)-$6MaPnr7{I+7uL(&Y4eB%0x51LxhUDW#<yzuzbUI7e?xuKpEA-Bjei^4m'
    '?0cHAo^>on&ftdV&hV3`YCl4aZI`_JQRlst7H!Qk-'
    'x!!01%!Yi*;%~8T?TcvxnKNq0;b4=+}+Rt0m?v0$RelgbYuo=oUauX#c+CiP{aZZa8k}58LVB8zzTG9hQoFbP&AHo-'
    'aG<quCN+7swZ-y-'
    'Y;0yriD=fkZqxV<=HI#Xw&FqKU8Z_)=Sb&u95V0YE=!nHH$6X!B;mli*U50Tv>tJk|_v3>g5RuFXZ3t&U3)*QO{LkcAm7TIw{!0m'
    'q2te9I0om1p3$kJb9*|J`hgI;-5QZoIV783W^+#ke%YqHHbmQzHOW!p}N&nU&jx8GWEFNRGz;-'
    '3cVV7M>X{n=Vv{i!+?;da<<BgfH-ztj-n!nyMr$Jq9@ZJ@gF?L$fLUu)YvMJLKRUDGWc@VJ}x++-'
    '40H50uYGm+qyb7>0GbLG4U}M>ebt^U7nk1&JxXb#nMyT{ZX{IYR(s&0=g7MA(#3P)e}r6##$iJfB59X=sUM%V4Tu|gGFQsziurJN'
    '6@h9%1<2%P_#(i_=afSSx4gh6J&i4Z{GM!7w!C{W;Pw6VMALqK&!#PwT!fQS_cx!I)EeVvo35P(^V`(`Uj@kQ-'
    '+2%!*4D+IT)?JBAr}#Nc5=mt(lxyp#dO!z+MdruSsHmK-pbLQnR1-p-t9JV>*D~BkekOth+yb_0dO7j-'
    '*7;5<R`y9SxIWb6xTFYz4x=@q!k4!TEJE#|VyoM<+ghLcRNzby)~zgA9QOQ_35*W{B2(!;4x#ei2O42r#FnrHL%lo+X+ZI>}n(0G'
    'G3c#MnKAfu>EN)?S^j);9zQtC2ao=l>dJb_tv8MzYEQRO=$^#cTGQr_u!eTBd50*~JbP_1=QRY;Ak3;`zfjrQ~n36_o{i-'
    'GZv)!SRL74mD=%L;@v<JIv~cM$~$?2b2KxCTQ*YT4PaxY0J530Ox{ShNH5&b64F#$O?)TQPY5u8{!U7##T25NhN2%l+^=qqe~)1?'
    '5kp%DF~3PrD3kCSd7B&t$d%97d827o`3%QQTX&5AN|qX2(-'
    'b2o?~U?{;VLq1&DEzNNmbyoWM72E)u^mQB}gw05nX#hc8MPUS0CYFpBE!J1ODFQOoAF``!EX1e48FS-'
    'n%HQuK{qINUGn&TxSC4p47zof*!jP*g`eh_ocxQVCYEZEE*YFe;(=ao=|3Xe#d1SZbi7bZ9GHlM|&)I8a4@A|>r;PwUgF5p-'
    '|A`A3S#X4<7((S?a&PvizOjKY-3NzB!;7CyqkVT-Cl_5hsIXHq9(SHq2FmC^*wuZH4IfilZcx0chpRn;<MZ>B@*UQGt*fVGN#WCa'
    '<xJxPl|mfiYgI8BvN8Ok!wzkU*v*`~e}&=Acvp8J7r<5r*_m^TpUDQ2crd9>bn&sJj;1TlH${^a|aj6^0k=1Se_#Q_zi<l7c9%w>'
    'z(n+X&2>%Nmik9zhZL%(@-'
    'P}WoOa&W_bBK5Z9+^wEM&<rZ0nS^?4ss9@2CI&?2IG?+GrxsvEVbZ$A+Xx&`x!qi@tfFG~dK^Ay0h{$gL1x3wa3&Ww=^k0A?&NQO'
    'e-$gcx-b&RMn&*UL23px;YGt7ie0O_3<DN4Xl>ED{XT0!qNuw-'
    '%))44+}>rqyBe8M+PpX|)Om)lqL%fwEi>Gd8qcuDQ0}_8ak2cuTcP9iV{$i;bddyoyqx>%pW>@rD;?2dk3V#-_V$oMFNlj0W-'
    '={UUn<a|sWtlqt_Fpq+$$?m7~u<o`0JV2_|{u|K(P|X!QlzFZZ%R0ym8d^g`gozBzA5}>GB;kq93^IPqq9yN*_HV+WM1*P;mA$J>'
    'ds>S3hDA(1xo2AyZJ2s#Jk?Bzxc`rqCxR)9s0H9{_WebSn5(4HERD;X--Q<$7?G>XS=Vk}Pk{DX1Wvhv>O6S>B2MGo3v96QFb>L#'
    'cdqr(c<!K)S3Cf%KGTN5?efcNjDJ9J0j!`eUuuV;=0+i0Gu_)1_GS(pIMfn-w9lVZ|?1Uk+JFulm$FFLnWjCOxRx3TrNV@~-'
    '~Hu#9Q7gw!$pUY-eiPqYl^U*C1f*JwIV`cYj)_1UUrnjBeU7UPctBq|fi0+DXbrA3m>QaSx~l$A*5NkdhNUPY955Mv9{Tp$0yxm+'
    '($jc<2`c(<Y=>*jU3N&>H*#7=i!oBQu~%IYrL)n)!rc#{%|fuZiLp_D%I1^QD~@7bav>FZYPEfaa*0-'
    'Zk?QfW10GlmP1?u2?sl6mTC;ok^R=r#;fZ@Xh()dp8z-'
    'aT2mZg};R$~s)Bd02&}Uvc9#cNgHy0?vAbfxGsNdg%U}t5ZZ!LYod_JB|Jz<^*lV%LegOs;RV}vQRPSa-asjMXr|W&?IoD2Lq9yL'
    '^s%46v5h0e}6V*t4Uz7GSv=Y*Q*#}NkYkTnLqMnpbreRdMX<<iLW5R_uCtZ8A*6FDcwDinACU{?mBQqx$xC!UXJMz`hq`b-'
    '_w57ly=y^oZB}`|KvT~Rj43p&^$QQxT+gb<29KSOgG|t^W0q5w={ie!!lgMtlz!=TMntVs_{%+X<7dDeGzfKB}R?PSz@S5uFj2)n'
    '0?C{a8RG8#_`zbMb?nAn1ml~hog~0Dqsl{#;JC-D~JEnTX`_<R%S@WQi|H<{90ehg&#l<<^)_14uFcy<?5p|Bp8qmEu<LYDC-TQM'
    '}hXhu3j3a!Dx?onWKoZ2I@gc-'
    ';qE}?$MDC$k^wa?r*<JfPZbRXsh!c)w1nX4;&gf69P_2*!0*?yd`vT7zj`NFdiYk*A;bSSm)KNj|Sl053SFZ!DxQUAaWM!N^P8WL'
    'Yrs7;&gTv`1P;lyUpCnsL1tyDAMth4;fau1c_EoDxsZE54#_rrdP6LrC}L#K=%sph=HLWE})H}bw@46b^or)--'
    'i<B$Ul=GT_TIC0W=T+B@ClS)G~&u5QAPeo@2S__lvf~=nwJrY(V!KdB0GMm-^ceYvIm5Dim28M*T#<jyRWRv`1|~d6M*BMg7--'
    '^6_Vhi+Cm3Qn#V<AXe^KS}JrqiW43wrseCG#b%jRKea&nZm2Y(M0jKDYC(^dZT##xL_dnpl8o7-?_Lgw{N?4TIK4-'
    '>24lT5u<1n+Lb|prxb4}MJqf0Bs@)>wM4;HQ>qq_mRW2+giY19S<GrP(h`GbyOB`6SwcfXHziY>{bL%adwPi8$;+y*CuO@;j{ZJ~'
    'h`?B^i<wPpy*4!03fj2)eBED=Jb}EB5(<KUBig)xNq*oNjVTyfV1)aK`a%@|YDoK{sEy3>s+gVfV*Oml$UDTB{eENU?AF7d=a{'
)

_ROB_LATS = np.arange(0.0, 95.0, 5.0)
_ROB_X = np.array([
    1.0000, 0.9986, 0.9954, 0.9900, 0.9822, 0.9730, 0.9600, 0.9427, 0.9216, 0.8962,
    0.8679, 0.8350, 0.7986, 0.7597, 0.7186, 0.6732, 0.6213, 0.5722, 0.5322,
])
_ROB_Y = np.array([
    0.0000, 0.0620, 0.1240, 0.1860, 0.2480, 0.3100, 0.3720, 0.4340, 0.4958, 0.5571,
    0.6176, 0.6769, 0.7346, 0.7903, 0.8435, 0.8936, 0.9394, 0.9761, 1.0000,
])
_CS_X = CubicSpline(_ROB_LATS, _ROB_X, bc_type="natural")
_CS_Y = CubicSpline(_ROB_LATS, _ROB_Y, bc_type="natural")


def project_robinson(lons: np.ndarray, lats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    al = np.clip(np.abs(lats), 0.0, 90.0)
    return 0.8487 * _CS_X(al) * np.deg2rad(lons), 1.3523 * _CS_Y(al) * np.sign(lats)


def load_world_lonlat() -> dict[str, list[np.ndarray]]:
    raw = zlib.decompress(base64.b85decode(_WORLD_B85.encode("ascii")))
    encoded = json.loads(raw.decode("utf-8"))
    out: dict[str, list[np.ndarray]] = {}
    for code, rings in encoded.items():
        polys = []
        for delta in rings:
            arr = np.asarray(delta, dtype=np.float64).reshape(-1, 2)
            coords = np.cumsum(arr, axis=0) * 0.2
            if np.max(np.abs(np.diff(coords[:, 0]))) > 180.0:
                continue
            polys.append(coords)
        if polys:
            out[code] = polys
    return out


# ---------------------------------------------------------------------------
# Color / theme configuration (supports NMA_FIG_PALETTE / NMA_FIG_CMAP hooks)
# ---------------------------------------------------------------------------
def _resolve_colors() -> tuple[list[str], LinearSegmentedColormap | matplotlib.colors.Colormap, bool]:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolored = bool(pal_env or custom_env or cmap_env)

    if pal_env or custom_env:
        pal = get_palette("auto")
        # Assign distinct vivid colors to the 3 categories (Mainland, Non-oceanic, Oceanic)
        cat_colors = [pal[0], pal[2 % len(pal)], pal[1 % len(pal)]]
    else:
        # Exact reference palette (soft sage green, cool pale grey, muted teal)
        cat_colors = ["#8DC992", "#C7CECC", "#2A8C96"]

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        # Soft Nature blue-teal -> emerald -> chartreuse-yellow ramp
        cmap = LinearSegmentedColormap.from_list(
            "d00470_richness",
            [
                (0.00, "#3D6A92"),
                (0.20, "#32869A"),
                (0.42, "#2FA48F"),
                (0.64, "#61C473"),
                (0.84, "#B0DD56"),
                (1.00, "#EBE944"),
            ],
            N=256,
        )
    return cat_colors, cmap, recolored


# ---------------------------------------------------------------------------
# Statistical curve + 95% CI ribbon (quasi-log-linear IRLS approximation)
# ---------------------------------------------------------------------------
def _fit_exp_ci(x: np.ndarray, y: np.ndarray, x_grid: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Fit log(mu) = b0 + b1*x with Poisson-like weighting and compute 95% Wald CI."""
    y_safe = np.clip(y, 1.0, None)
    X = np.column_stack([np.ones_like(x), x])
    Xg = np.column_stack([np.ones_like(x_grid), x_grid])

    # Initial OLS on log(y)
    beta, *_ = np.linalg.lstsq(X, np.log(y_safe), rcond=None)
    # Few IRLS steps for log-link Poisson quasi-likelihood
    for _ in range(12):
        eta = np.clip(X @ beta, -5.0, 12.0)
        mu = np.exp(eta)
        z = eta + (y_safe - mu) / np.maximum(mu, 1e-3)
        w = mu
        XtW = X.T * w
        try:
            beta_new = np.linalg.solve(XtW @ X, XtW @ z)
        except np.linalg.LinAlgError:
            break
        if np.max(np.abs(beta_new - beta)) < 1e-6:
            beta = beta_new
            break
        beta = beta_new

    eta = np.clip(X @ beta, -5.0, 12.0)
    mu = np.exp(eta)
    df = max(len(x) - 2, 1)
    # Quasi-Poisson dispersion parameter phi
    phi = np.sum(((y_safe - mu) ** 2) / np.maximum(mu, 1e-3)) / df
    XtW = X.T * mu
    cov = phi * np.linalg.inv(XtW @ X)

    eta_g = Xg @ beta
    se_g = np.sqrt(np.maximum(np.sum((Xg @ cov) * Xg, axis=1), 0.0))
    mean_g = np.exp(eta_g)
    lo_g = np.exp(eta_g - 1.96 * se_g)
    hi_g = np.exp(eta_g + 1.96 * se_g)
    return mean_g, lo_g, hi_g


# ---------------------------------------------------------------------------
# Synthetic data closely mirroring Nature Fig. 1a & 1b
# ---------------------------------------------------------------------------
def _generate_panel_a_data(rng: np.random.Generator):
    # Mainland (~480 points): concentrated 10-55 deg, organic spread up to ~5,480 with NO hard flat ceiling
    lat_m = np.concatenate([
        rng.uniform(0.3, 18.0, 115),
        rng.uniform(16.0, 42.0, 210),
        rng.uniform(38.0, 58.0, 120),
        rng.uniform(55.0, 66.5, 35),
    ])
    mu_m = 4720.0 * np.exp(-0.0298 * lat_m)
    y_m = mu_m * np.exp(rng.normal(0.0, 0.50, len(lat_m)))
    # Organic high points scattered without hitting a flat ceiling
    hi_idx = rng.choice(np.where(lat_m < 35.0)[0], size=22, replace=False)
    y_m[hi_idx] = rng.uniform(3100.0, 5350.0, size=22)
    lo_idx = rng.choice(np.where(lat_m < 25.0)[0], size=20, replace=False)
    y_m[lo_idx] = rng.uniform(240.0, 1250.0, size=20)
    # Soft fold-back instead of hard clipping so no horizontal stripe appears
    over_m = y_m > 5480.0
    if np.any(over_m):
        y_m[over_m] = rng.uniform(3200.0, 5420.0, size=int(np.sum(over_m)))
    y_m = np.maximum(y_m, 30.0)

    # Non-oceanic (~210 points): spans 0-81 deg, steeper decay clearly below Mainland at x=0 (~3,750)
    lat_n = np.concatenate([
        rng.uniform(0.5, 22.0, 55),
        rng.uniform(18.0, 48.0, 85),
        rng.uniform(45.0, 68.0, 50),
        rng.uniform(66.0, 81.0, 20),
    ])
    mu_n = 3680.0 * np.exp(-0.0485 * lat_n)
    y_n = mu_n * np.exp(rng.normal(0.0, 0.56, len(lat_n)))
    hi_n = rng.choice(np.where(lat_n < 40.0)[0], size=10, replace=False)
    y_n[hi_n] = rng.uniform(2100.0, 4250.0, size=10)
    over_n = y_n > 4650.0
    if np.any(over_n):
        y_n[over_n] = rng.uniform(2200.0, 4450.0, size=int(np.sum(over_n)))
    # Cluster near 79-81 deg at low richness (Arctic non-oceanic islands)
    lat_n[-8:] = rng.uniform(79.0, 81.2, 8)
    y_n[-8:] = rng.uniform(5.0, 120.0, 8)
    y_n = np.maximum(y_n, 5.0)

    # Oceanic (~230 points): spans 0-81 deg, low richness (10-1050), gentle slope
    lat_o = np.concatenate([
        rng.uniform(0.5, 24.0, 105),
        rng.uniform(22.0, 48.0, 85),
        rng.uniform(46.0, 72.0, 30),
        rng.uniform(72.0, 81.0, 10),
    ])
    mu_o = 515.0 * np.exp(-0.0155 * lat_o)
    y_o = mu_o * np.exp(rng.normal(0.0, 0.72, len(lat_o)))
    low_o = rng.choice(np.where(lat_o < 32.0)[0], size=45, replace=False)
    y_o[low_o] = rng.uniform(8.0, 210.0, size=45)
    over_o = y_o > 1180.0
    if np.any(over_o):
        y_o[over_o] = rng.uniform(420.0, 1120.0, size=int(np.sum(over_o)))
    y_o[-6:] = rng.uniform(8.0, 65.0, 6)
    y_o = np.maximum(y_o, 5.0)

    return (lat_m, y_m), (lat_n, y_n), (lat_o, y_o)


def _generate_panel_b_data(rng: np.random.Generator):
    """Return (mainland_lon, mainland_lat, mainland_val, island_lon, island_lat, island_val)."""
    ml_pts: list[tuple[float, float, float]] = []

    def add_cluster(lon_c, lat_c, lon_sd, lat_sd, n, val_lo, val_hi, lon_clip=(-179, 179), lat_clip=(-56, 72)):
        lons = np.clip(rng.normal(lon_c, lon_sd, n), lon_clip[0], lon_clip[1])
        lats = np.clip(rng.normal(lat_c, lat_sd, n), lat_clip[0], lat_clip[1])
        vals = rng.uniform(val_lo, val_hi, n)
        for lo, la, v in zip(lons, lats, vals):
            ml_pts.append((float(lo), float(la), float(v)))

    # --- North America ---
    add_cluster(-152, 62.5, 9.0, 2.8, 11, 350, 1400, (-168, -136), (57, 69))       # Alaska
    add_cluster(-106, 51.0, 13.0, 4.2, 16, 850, 2150, (-128, -64), (44, 59))       # S Canada
    add_cluster(-102, 39.5, 13.0, 5.2, 38, 1400, 3200, (-123, -72), (30, 48))      # US
    add_cluster(-83, 35.0, 6.0, 4.2, 15, 2000, 3600, (-94, -75), (26, 44))         # E US
    add_cluster(-102, 22.0, 5.5, 3.6, 14, 3800, 6600, (-113, -88), (15, 29))       # Mexico
    add_cluster(-93, 17.5, 4.2, 2.6, 7, 5600, 8400, (-102, -85), (12, 22))         # S Mexico hotspot
    add_cluster(-84, 10.5, 4.0, 2.5, 8, 3800, 6200, (-90, -77), (7, 15))           # Central America

    # --- South America ---
    add_cluster(-72, 3.0, 5.8, 5.0, 18, 3600, 6800, (-79, -58), (-6, 10))          # N Andes / Colombia
    add_cluster(-64, -7.5, 8.2, 5.5, 22, 3600, 6700, (-77, -48), (-18, 3))         # Amazon
    add_cluster(-60, -5.0, 3.5, 2.5, 4, 7200, 8600, (-68, -54), (-10, 0))          # Central Amazon hotspot
    add_cluster(-52, -16.5, 7.8, 6.2, 18, 3400, 6500, (-67, -38), (-27, -5))       # Brazil interior/SE
    add_cluster(-46, -21.0, 4.2, 3.4, 6, 6000, 8400, (-54, -39), (-26, -15))       # SE Brazil hotspot
    add_cluster(-63, -29.0, 5.0, 5.0, 12, 1500, 3400, (-71, -53), (-37, -21))      # S Brazil/N Argentina
    add_cluster(-69, -44.5, 3.2, 6.2, 12, 550, 2050, (-73, -64), (-55, -35))       # Patagonia

    # --- Europe ---
    add_cluster(12, 48.0, 10.5, 4.8, 38, 1200, 3200, (-8, 34), (37, 56))           # W/C/E Europe
    add_cluster(18, 60.5, 8.5, 3.5, 10, 900, 2050, (6, 33), (56, 66))              # Scandinavia
    add_cluster(29, 53.0, 9.0, 4.2, 12, 1100, 2600, (14, 46), (45, 61))            # E Europe / W Russia

    # --- Middle East & Africa ---
    add_cluster(42, 38.0, 8.5, 4.0, 12, 1800, 3800, (28, 56), (31, 44))            # Turkey/Caucasus/Iran
    add_cluster(53, 31.5, 2.8, 2.0, 4, 5600, 7400, (48, 58), (28, 35))             # Iran hotspot (yellow-green)
    add_cluster(3, 32.5, 7.8, 2.6, 10, 1200, 2800, (-9, 20), (26, 36))             # N Africa coast
    add_cluster(-5, 11.5, 8.5, 3.5, 15, 2400, 4600, (-16, 14), (5, 18))            # West Africa
    add_cluster(16, 4.0, 7.2, 5.8, 16, 2800, 5600, (6, 30), (-8, 13))              # Central Africa
    add_cluster(18, -4.5, 2.8, 2.8, 3, 6200, 7800, (13, 23), (-9, 1))              # Congo/Gabon accent
    add_cluster(34, -2.5, 5.5, 7.8, 15, 2200, 4500, (26, 42), (-15, 11))           # East Africa
    add_cluster(24, -24.5, 6.2, 5.8, 18, 2000, 4400, (15, 34), (-33, -14))         # Southern Africa
    add_cluster(20.0, -33.2, 2.0, 1.2, 4, 7800, 9100, (17.5, 24), (-35, -31))      # Cape hotspot (bright yellow)
    add_cluster(47.0, -19.0, 1.5, 3.5, 6, 2900, 4800, (44.5, 49.5), (-24.5, -13))  # Madagascar

    # --- Asia ---
    add_cluster(76, 43.5, 11.0, 5.0, 14, 1000, 2600, (55, 95), (34, 52))           # Central Asia
    add_cluster(79, 21.5, 5.5, 5.5, 16, 3200, 6200, (70, 90), (10, 31))            # India / Nepal
    add_cluster(85, 25.0, 4.0, 2.8, 5, 5800, 7800, (78, 94), (21, 30))             # E Himalayas accent
    add_cluster(106, 24.5, 8.0, 5.5, 18, 3600, 6400, (93, 119), (13, 33))          # SW/S China & Indochina
    add_cluster(111, 23.0, 3.8, 2.8, 5, 6200, 8100, (104, 118), (18, 28))          # S China accent
    add_cluster(116, 40.0, 8.5, 5.8, 15, 1300, 3100, (97, 133), (31, 50))          # N China / Mongolia
    add_cluster(128, 49.0, 9.0, 4.2, 8, 900, 2200, (113, 144), (41, 57))           # NE Asia / Amur
    add_cluster(102, 5.5, 2.0, 4.0, 5, 3600, 5800, (99, 105), (1.5, 12))           # Malay Peninsula

    # --- Australia ---
    add_cluster(121, -28.0, 4.5, 4.5, 10, 1500, 3000, (115, 129), (-34.5, -20))    # W/SW Australia
    add_cluster(136, -19.0, 5.2, 4.0, 10, 1800, 3200, (125, 144), (-25, -12))      # N Australia
    add_cluster(146, -29.0, 5.5, 5.5, 20, 1600, 3500, (134, 152.5), (-38, -16))    # E/SE Australia
    add_cluster(146, -42.0, 1.2, 1.0, 2, 1000, 1900, (144.5, 148.5), (-43.5, -40.5)) # Tasmania

    # --- Curated hollow-ring island locations matching global archipelagos ---
    island_specs = [
        # (lon, lat, richness)
        # Arctic & North Atlantic
        (-19, 65, 600), (-15, 64, 520), (-7, 62, 480), (-9, 71, 220),
        (-28, 38.5, 950), (-25, 37.5, 880), (-17, 32.5, 1200), (-16, 28, 1350),
        (-14, 28.5, 1100), (-24, 16, 980), (-23.5, 15, 850),
        (-5, 55, 1550), (-2, 53, 1650), (-8, 53, 1300),
        # Caribbean
        (-81, 22.5, 2200), (-77, 21.5, 2400), (-74, 20, 2100), (-72, 19, 1950),
        (-69, 18.5, 1850), (-66.5, 18.2, 1750), (-63, 17.5, 1400), (-61.5, 15.5, 1350),
        (-61, 13.5, 1250), (-61, 10.5, 1650), (-78, 18, 1850), (-76, 24.5, 1400),
        (-81, 19.3, 1150), (-64.8, 32.3, 750), (-72, 21.8, 1100),
        # South Atlantic & Sub-Antarctic
        (-59, -51.8, 320), (-36.5, -54.3, 160), (-14, -8, 420), (-5.7, -16, 480),
        (-12.3, -37.1, 310), (-10, -40.3, 280), (-27, -58, 120), (-49, -49, 180),
        # North & Central Pacific
        (-155.5, 19.5, 1650), (-157.8, 21.4, 1550), (-159.5, 22.0, 1400), (-156.3, 20.8, 1480),
        (-178, 28, 420), (-170, 52, 480), (-163, 55, 580), (-157, 57, 650),
        (-140, 59, 820), (-132, 53, 1050), (-118, 33.5, 1100), (-112, 18.5, 780),
        (-109, 23, 1150), (-128, -25, 380), (-109.4, -27.1, 360), (-79, -33.6, 720),
        (-90.5, -0.5, 1300), (-91.2, -0.8, 1180), (-80, -2, 1500),
        # South Pacific / Oceania
        (-178, -13, 1150), (-172, -14, 1050), (-175, -21, 950), (-178, -18, 1500),
        (-179, -29, 480), (-176, -44, 420), (-169, -19, 880), (-160, -21, 920),
        (-150, -17.5, 1180), (-149, -17.8, 1120), (-140, -9, 980), (-145, -15, 780),
        (-146, -23, 620), (-136, -23, 550), (-165, -11, 720), (-171, -9, 680),
        (-168, -15, 1100), (-172, -4, 650), (-160, -4, 580), (-154, -10, 820),
        (-158, 2, 540), (-175, 12, 520), (-172, 1.5, 480), (-168, 7, 560),
        # Western Pacific / Micronesia / Melanesia
        (145.5, 15, 920), (144.8, 13.5, 960), (142, 27, 880), (138, 7, 1020),
        (158, 7, 940), (167, 8, 780), (171, 6, 720), (173, 1, 650),
        (178, -8, 920), (177.5, -18, 1750), (168, -16, 1650), (165.5, -21.5, 3600),
        (166.5, -22.2, 3400), (160, -9.5, 2200), (156, -7, 1950), (151, -5.5, 2400),
        (143, -5, 4200), (139, -3, 3900), (135, -3.5, 3500), (148, -9.5, 3600),
        # Japan, Taiwan, Philippines, Indonesia
        (130, 31.5, 2400), (133, 33.5, 2600), (136, 35, 2900), (139, 36, 3000),
        (141, 38, 2700), (142, 43, 2200), (146, 44, 1500), (149, 46, 1100),
        (153, 49, 900), (156, 51, 820), (178, 52, 520), (121, 23.5, 3600),
        (121, 16, 3400), (123, 12.5, 3200), (125, 7.5, 3500), (118, 9.5, 2800),
        (114, 1, 4600), (116, 4, 4400), (102, -1, 4200), (106, -6.5, 3800),
        (111, -7.5, 3400), (115, -8.5, 3100), (120, -8.5, 2800), (125, -9, 2500),
        (121, -2, 3600), (128, -3, 2700),
        # New Zealand & Sub-Antarctic
        (174, -37, 1750), (175, -40, 1650), (170, -44, 1550), (168, -46, 1250),
        (166.5, -51, 420), (159, -54.5, 240), (178, -50, 280),
        # Indian Ocean
        (53, 12.5, 1150), (43.5, -11.8, 1250), (55.5, -4.6, 1050), (57.5, -20.2, 1300),
        (55.5, -21.1, 1250), (49.5, -19, 1450), (63.4, -19.7, 680), (73.5, 3.2, 720),
        (72.4, -7.3, 580), (92.8, 12, 1650), (93.8, 7.5, 1450), (96.8, -12, 520),
        (105.6, -10.5, 620), (51, -46, 260), (69.5, -49.3, 220), (73.5, -53, 160),
        (77.5, -38, 340), (77.6, -38.8, 310), (80.7, 7.5, 3100),
    ]
    # Add light organic jitter for islands to match natural spread
    isl_lons = np.array([p[0] for p in island_specs], dtype=float)
    isl_lats = np.array([p[1] for p in island_specs], dtype=float)
    isl_vals = np.array([p[2] for p in island_specs], dtype=float)

    # Sort mainland by value ascending so bright high-richness hotspots pop clearly on top
    ml_arr = np.asarray(ml_pts, dtype=float)
    order_m = np.argsort(ml_arr[:, 2])
    ml_arr = ml_arr[order_m]

    order_i = np.argsort(isl_vals)
    return (
        ml_arr[:, 0], ml_arr[:, 1], ml_arr[:, 2],
        isl_lons[order_i], isl_lats[order_i], isl_vals[order_i],
    )


def _format_lon(val: float, _pos: int) -> str:
    v = int(round(val))
    if v == 0:
        return "0°"
    if v < 0:
        return f"{abs(v)}° W"
    return f"{v}° E"


def _format_lat(val: float, _pos: int) -> str:
    v = int(round(val))
    if v == 0:
        return "0°"
    if v < 0:
        return f"{abs(v)}° S"
    return f"{v}° N"


def build_figure(out_png: Path) -> None:
    rng = np.random.default_rng(470)
    cat_colors, cmap, recolored = _resolve_colors()
    c_main, c_non, c_ocean = cat_colors

    # Slightly darker curve shades in default mode for crisp legibility matching Nature Fig. 1a
    if recolored:
        line_colors = [c_main, c_non, c_ocean]
    else:
        line_colors = ["#7BC082", "#B6BEBC", "#1D7F89"]

    fig = plt.figure(figsize=(13.6, 4.84), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel a: Richness vs. Absolute latitude scatter + GLM fits + CI
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.062, 0.180, 0.242, 0.782])
    (lat_m, y_m), (lat_n, y_n), (lat_o, y_o) = _generate_panel_a_data(rng)

    x_grid = np.linspace(0.0, 81.0, 160)
    groups = [
        ("大陆型", lat_m, y_m, c_main, line_colors[0], 0.44, 0.30, 21),
        ("非大洋型", lat_n, y_n, c_non, line_colors[1], 0.48, 0.34, 21),
        ("大洋型", lat_o, y_o, c_ocean, line_colors[2], 0.62, 0.28, 21),
    ]

    # Plot scatter first (low-to-high zorder), then ribbons and curves on top
    for idx, (_label, gx, gy, fc, _lc, sa, _ba, sz) in enumerate(groups):
        ax_a.scatter(gx, gy, s=sz, color=fc, alpha=sa, edgecolors="none", zorder=2 + idx, rasterized=False)

    for idx, (_label, gx, gy, fc, lc, _sa, ba, _sz) in enumerate(groups):
        mean_g, lo_g, hi_g = _fit_exp_ci(gx, gy, x_grid)
        ax_a.fill_between(x_grid, lo_g, hi_g, color=fc, alpha=ba, linewidth=0.0, zorder=5 + idx)
        ax_a.plot(x_grid, mean_g, color=lc, linewidth=1.8, alpha=0.92, zorder=8 + idx)

    ax_a.set_xlim(-3.5, 84.0)
    ax_a.set_ylim(-140.0, 5650.0)
    ax_a.set_xticks([0, 20, 40, 60, 80])
    ax_a.set_yticks([0, 2000, 4000])
    ax_a.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax_a.set_xlabel("绝对纬度 (°)", fontsize=10.5, labelpad=6, color="#111111")
    ax_a.set_ylabel("指标丰富度", fontsize=10.5, labelpad=6, color="#111111")
    ax_a.tick_params(axis="both", which="major", labelsize=10, length=3.8, width=0.9, direction="out", colors="#111111")
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.9)
    ax_a.spines["bottom"].set_linewidth(0.9)

    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c_main, markeredgecolor="none",
               markersize=5.6, alpha=0.72, label="大陆型"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c_non, markeredgecolor="none",
               markersize=5.6, alpha=0.78, label="非大洋型"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c_ocean, markeredgecolor="none",
               markersize=5.6, alpha=0.80, label="大洋型"),
    ]
    leg = ax_a.legend(
        handles=legend_handles,
        title="区域类型",
        loc="upper right",
        bbox_to_anchor=(1.01, 1.00),
        frameon=False,
        fontsize=9.8,
        title_fontsize=10.2,
        handletextpad=0.35,
        labelspacing=0.40,
        borderaxespad=0.25,
    )
    leg._legend_box.align = "left"

    # ------------------------------------------------------------------
    # Panel b: Global distribution map (plate carrée, Antarctica omitted)
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.362, 0.184, 0.618, 0.710])
    ax_b.set_facecolor("#FFFFFF")

    world = load_world_lonlat()
    land_color = "#A6A6A6"
    for iso, polys in world.items():
        if iso == "ATA":
            continue
        for ring in polys:
            if np.max(ring[:, 1]) < -60.0:
                continue
            patch = MplPolygon(
                ring,
                closed=True,
                facecolor=land_color,
                edgecolor=land_color,
                linewidth=0.25,
                zorder=1,
            )
            ax_b.add_patch(patch)

    ml_lon, ml_lat, ml_val, isl_lon, isl_lat, isl_val = _generate_panel_b_data(rng)
    norm = Normalize(vmin=0.0, vmax=9200.0)

    # Mainland: filled proportional circles (balanced so coastlines remain clearly visible)
    ml_sizes = 38.0 + 285.0 * np.clip(ml_val / 9000.0, 0.0, 1.0) ** 1.05
    ax_b.scatter(
        ml_lon, ml_lat,
        s=ml_sizes,
        c=ml_val,
        cmap=cmap,
        norm=norm,
        alpha=0.72,
        linewidths=0.30,
        edgecolors=cmap(norm(ml_val)),
        zorder=3,
    )

    # Islands (oceanic & non-oceanic): crisp thick hollow rings matching Nature Fig. 1b
    isl_sizes = 42.0 + 275.0 * np.clip(isl_val / 9000.0, 0.0, 1.0) ** 1.05
    isl_lw = 2.4 + 0.9 * np.clip(isl_val / 6000.0, 0.0, 1.0)
    isl_rgba = cmap(norm(isl_val))
    isl_rgba[:, 3] = 0.86
    ax_b.scatter(
        isl_lon, isl_lat,
        s=isl_sizes,
        facecolors="none",
        edgecolors=isl_rgba,
        linewidths=isl_lw,
        zorder=4,
    )

    ax_b.set_xlim(-200.0, 200.0)
    ax_b.set_ylim(-63.0, 86.0)
    ax_b.set_xticks([-200, -150, -100, -50, 0, 50, 100, 150, 200])
    ax_b.set_yticks([-60, -40, -20, 0, 20, 40, 60, 80])
    ax_b.xaxis.set_major_formatter(mticker.FuncFormatter(_format_lon))
    ax_b.yaxis.set_major_formatter(mticker.FuncFormatter(_format_lat))
    ax_b.set_xlabel("经度", fontsize=10.5, labelpad=5, color="#111111")
    ax_b.set_ylabel("纬度", fontsize=10.5, labelpad=6, color="#111111")
    ax_b.tick_params(axis="both", which="major", labelsize=10, length=3.8, width=0.9, direction="out", colors="#111111")
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.9)
    ax_b.spines["bottom"].set_linewidth(0.9)

    # Colorbar centered beneath Panel b (no border, no ticks, label on the left)
    cax = fig.add_axes([0.618, 0.042, 0.145, 0.044])
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cax.imshow(
        grad,
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        extent=[0.0, 9200.0, 0.0, 1.0],
        alpha=0.82,
        interpolation="bicubic",
    )
    for sp in cax.spines.values():
        sp.set_visible(False)
    cax.set_yticks([])
    cax.set_xticks([2500, 5000, 7500])
    cax.set_xticklabels(["2,500", "5,000", "7,500"], fontsize=10, color="#111111")
    cax.tick_params(axis="x", length=0, pad=3.5)
    cax.text(
        -0.06, 0.48, "指标丰富度",
        transform=cax.transAxes,
        ha="right", va="center",
        fontsize=10.5, color="#111111",
    )

    # Bold lowercase Nature panel labels
    fig.text(0.008, 0.968, "a", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.320, 0.968, "b", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#000000")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
