# -*- coding: utf-8 -*-
"""
d00486: 海冰轨迹地图与多变量时序曲线（Nature Geoscience 风格 1:1 复刻）
完全独立纯代码实现，内联 Natural Earth 110m 简化陆地轮廓数据。
"""
from __future__ import annotations

import base64
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, LogNorm, Normalize
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter
from scipy.ndimage import gaussian_filter, gaussian_filter1d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# ---------------------------------------------------------------------------
# 内联全球 110m 岸线数据（零外部依赖）
# ---------------------------------------------------------------------------
import base64, json, zlib
import numpy as np
from scipy.interpolate import CubicSpline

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
_ROB_X = np.array([1.0000,0.9986,0.9954,0.9900,0.9822,0.9730,0.9600,0.9427,0.9216,0.8962,0.8679,0.8350,0.7986,0.7597,0.7186,0.6732,0.6213,0.5722,0.5322])
_ROB_Y = np.array([0.0000,0.0620,0.1240,0.1860,0.2480,0.3100,0.3720,0.4340,0.4958,0.5571,0.6176,0.6769,0.7346,0.7903,0.8435,0.8936,0.9394,0.9761,1.0000])
_CS_X = CubicSpline(_ROB_LATS, _ROB_X, bc_type="natural")
_CS_Y = CubicSpline(_ROB_LATS, _ROB_Y, bc_type="natural")

def project_robinson(lons: np.ndarray, lats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    al = np.clip(np.abs(lats), 0.0, 90.0)
    return 0.8487 * _CS_X(al) * np.deg2rad(lons), 1.3523 * _CS_Y(al) * np.sign(lats)

def load_world_lonlat() -> dict[str, list[np.ndarray]]:
    raw = zlib.decompress(base64.b85decode(_WORLD_B85.encode("ascii")))
    encoded = json.loads(raw.decode("utf-8"))
    out = {}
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
# 地图投影：正轴兰伯特等角圆锥投影（中心经线 -42.5°W，标准纬线 66°N, 71°N）
# ---------------------------------------------------------------------------
class _LambertCC:
    def __init__(self, lon0: float = -42.5, lat0: float = 68.4, lat1: float = 66.0, lat2: float = 71.0):
        self.lon0 = np.deg2rad(lon0)
        self.lat0 = np.deg2rad(lat0)
        p1, p2 = np.deg2rad(lat1), np.deg2rad(lat2)
        if abs(p1 - p2) < 1e-9:
            self.n = np.sin(p1)
        else:
            self.n = np.log(np.cos(p1) / np.cos(p2)) / np.log(
                np.tan(np.pi / 4.0 + p2 / 2.0) / np.tan(np.pi / 4.0 + p1 / 2.0)
            )
        self.F = np.cos(p1) * (np.tan(np.pi / 4.0 + p1 / 2.0) ** self.n) / self.n
        self.rho0 = self.F / (np.tan(np.pi / 4.0 + self.lat0 / 2.0) ** self.n)
        self.R = 6371.0  # km

    def forward(self, lon, lat):
        lon_a = np.deg2rad(np.asarray(lon, dtype=float))
        lat_a = np.deg2rad(np.clip(np.asarray(lat, dtype=float), -85.0, 85.0))
        rho = self.F / (np.tan(np.pi / 4.0 + lat_a / 2.0) ** self.n)
        theta = self.n * (lon_a - self.lon0)
        x = self.R * rho * np.sin(theta)
        y = self.R * (self.rho0 - rho * np.cos(theta))
        return x, y


def _subdivide_coast(ring: np.ndarray, seed: int = 0, passes: int = 3, rough: float = 0.09) -> np.ndarray:
    """在保留真实地理轮廓的前提下，为 110m 粗略多边形补充自然的峡湾与岬角细节。"""
    rng = np.random.default_rng(seed)
    pts = np.asarray(ring, dtype=float).copy()
    for p in range(passes):
        new_pts = [pts[0]]
        amp = rough * (0.58 ** p)
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if not ((-78.0 <= a[0] <= -35.0 and 58.0 <= a[1] <= 82.0) or
                    (-78.0 <= b[0] <= -35.0 and 58.0 <= b[1] <= 82.0)):
                new_pts.append(b)
                continue
            d = b - a
            seg_len = float(np.hypot(d[0] * np.cos(np.deg2rad(0.5 * (a[1] + b[1]))), d[1]))
            if seg_len < 0.08:
                new_pts.append(b)
                continue
            nx, ny = -d[1], d[0]
            norm = float(np.hypot(nx, ny)) + 1e-12
            nx, ny = nx / norm, ny / norm
            mid = 0.5 * (a + b)
            disp = rng.normal(0.0, amp * min(seg_len, 1.4))
            mid_disp = mid + np.array([nx * disp, ny * disp * 0.55])
            new_pts.append(mid_disp)
            new_pts.append(b)
        pts = np.asarray(new_pts, dtype=float)
    return pts


def _build_baffin_detail_islands(rng: np.random.Generator):
    """补充格陵兰西岸迪斯科岛及近岸小岛屿（不越界遮挡巴芬湾轨迹区）。"""
    ang = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    r_d = 1.0 + 0.14 * np.sin(3 * ang + 0.5) + 0.08 * np.cos(5 * ang - 0.8) + 0.04 * rng.normal(0, 1, len(ang))
    # 让迪斯科岛位于格陵兰西岸近海，避免压在蓝色轨迹上；收窄右侧白色经纬网对齐
    disko = np.column_stack([-52.85 + 0.88 * r_d * np.cos(ang), 69.75 + 0.44 * r_d * np.sin(ang)])
    disko = np.vstack([disko, disko[0]])
    small_islands = [disko]
    specs = [
        (-53.5, 70.60, 0.32, 0.14, 0.2),
        (-61.1, 67.35, 0.48, 0.22, 0.4),
        (-61.4, 66.15, 0.55, 0.24, -0.5),
    ]
    for k, (clon, clat, rx, ry, rot) in enumerate(specs):
        a = np.linspace(0, 2 * np.pi, 32, endpoint=False)
        rr = 1.0 + 0.18 * np.sin(2 * a + k) + 0.10 * np.cos(4 * a - k * 0.7)
        x0 = rx * rr * np.cos(a)
        y0 = ry * rr * np.sin(a)
        xr = x0 * np.cos(rot) - y0 * np.sin(rot)
        yr = x0 * np.sin(rot) + y0 * np.cos(rot)
        poly = np.column_stack([clon + xr, clat + yr])
        small_islands.append(np.vstack([poly, poly[0]]))
    return small_islands


def _generate_sea_ice_field(lon_g, lat_g, rng: np.random.Generator):
    """构造巴芬湾—戴维斯海峡海冰密集度场 (0–100%)。"""
    edge_lon = -59.0 + 5.8 * (np.clip(lat_g - 63.5, 0.0, 20.0) / 10.5) ** 0.72 + 0.75 * np.sin((lat_g - 64.0) * 0.68)
    edge_lon += np.where(lat_g > 71.5, (lat_g - 71.5) * 1.8, 0.0)
    dist_west = edge_lon - lon_g

    base = 100.0 / (1.0 + np.exp(-dist_west / 0.72))
    patch1 = 22.0 * np.sin(lon_g * 1.65 + lat_g * 1.1) * np.cos(lat_g * 1.9 - lon_g * 0.8)
    patch2 = 16.0 * gaussian_filter(rng.normal(0.0, 1.0, lon_g.shape), sigma=1.4)
    patch3 = 10.0 * gaussian_filter(rng.normal(0.0, 1.0, lon_g.shape), sigma=0.6)
    sic = base + (patch1 + patch2 + patch3) * np.clip(base / 50.0, 0.0, 1.0)

    tongue = 68.0 * np.exp(-((lat_g - 67.5) / 1.65) ** 2 - ((lon_g + 56.8) / 2.6) ** 2)
    sic = np.maximum(sic, tongue)

    north_ice = 64.0 * np.exp(-((lat_g - 72.3) / 1.4) ** 2 - ((lon_g + 55.2) / 3.8) ** 2)
    sic = np.maximum(sic, north_ice)

    open_mask = (lon_g > -53.8) & (lat_g < 68.3)
    sic = np.where(open_mask, sic * 0.03, sic)
    return np.clip(sic, 0.0, 100.0)


def _generate_trajectories(rng: np.random.Generator):
    """构造 24 条抵达采样站点 (67.62°N, 53.68°W) 的后向气团轨迹。"""
    lon_ship, lat_ship = -53.68, 67.62
    n_traj = 24
    arrival_t = np.linspace(0.0, 1.0, n_traj)
    trajs = []

    for i, tau in enumerate(arrival_t):
        n_pts = 46 if tau < 0.78 else 38
        s = np.linspace(0.0, 1.0, n_pts)
        if tau < 0.20:
            f = tau / 0.20
            lat = lat_ship + 5.7 * s ** 0.88 - 0.25 * np.sin(np.pi * s) * f
            lon = lon_ship - (1.8 + 4.4 * f) * np.sin(0.85 * np.pi * s) + (2.0 * (1.0 - f) - 0.6 * f) * s ** 1.6
            if i == 0:
                lon = lon_ship + 2.6 * s ** 1.35 - 1.6 * np.sin(np.pi * s)
                lat = lat_ship + 5.7 * s ** 0.86
            elif i == 1:
                lon = lon_ship - 0.6 * s ** 1.2 - 1.4 * np.sin(np.pi * s)
                lat = lat_ship + 5.65 * s ** 0.88
            elif i == 2:
                lon = lon_ship - 2.8 * np.sin(0.75 * np.pi * s) - 0.5 * s
                lat = lat_ship + 5.7 * s ** 0.88
        elif tau < 0.60:
            f = (tau - 0.20) / 0.40
            lon_peak = -56.4 - 3.9 * f
            lat = lat_ship + (5.2 - 3.8 * f) * s ** 0.86 - (0.5 + 2.0 * f) * np.sin(np.pi * s) ** 1.15
            lon = lon_ship + (lon_peak - lon_ship) * (1.0 - np.exp(-2.8 * s)) - 1.2 * f * np.sin(1.1 * np.pi * s)
        else:
            f = (tau - 0.60) / 0.40
            if f < 0.55:
                ff = f / 0.55
                lon = lon_ship - (1.1 + 4.2 * ff) * np.sin(0.82 * np.pi * s) - 3.4 * s ** 1.45
                lat = lat_ship - (2.1 - 1.1 * ff) * np.sin(0.95 * np.pi * s) + (0.5 - 1.0 * ff) * s
            else:
                ff = (f - 0.55) / 0.45
                lon = lon_ship - 7.8 * s ** 0.92
                lat = lat_ship - 0.85 * (1.0 - ff) * np.sin(np.pi * s) + 0.12 * np.sin(2.0 * np.pi * s)

        jitter = gaussian_filter1d(rng.normal(0.0, 0.06, n_pts), sigma=2.2)
        lon = lon + jitter * (s ** 0.7)
        lat = lat + 0.4 * jitter * (s ** 0.7)
        lon[0], lat[0] = lon_ship, lat_ship

        color_val = np.clip(tau - 0.30 * s * (0.65 + 0.35 * (1.0 - tau)), 0.0, 1.0)
        trajs.append((lon, lat, color_val))
    return trajs


def _generate_ship_track():
    """构造沿西格陵兰近岸北上并绕站采样的航迹线。"""
    waypoints = np.array([
        [-55.15, 63.10],
        [-54.45, 63.80],
        [-53.65, 64.45],
        [-52.60, 64.60],
        [-52.40, 64.25],
        [-52.95, 63.80],
        [-53.20, 63.30],
        [-53.25, 64.10],
        [-53.05, 64.85],
        [-52.90, 65.50],
        [-53.30, 66.20],
        [-52.65, 66.85],
        [-52.35, 67.15],
        [-53.40, 67.55],
        [-53.72, 67.68],
        [-53.55, 67.74],
        [-53.68, 67.60],
        [-53.95, 67.40],
        [-54.15, 67.22],
        [-53.85, 66.65],
        [-53.30, 65.95],
        [-53.60, 65.15],
        [-53.85, 64.30],
        [-54.70, 63.55],
        [-55.20, 63.10],
    ])
    t_orig = np.linspace(0, 1, len(waypoints))
    t_fine = np.linspace(0, 1, 240)
    lon = np.interp(t_fine, t_orig, waypoints[:, 0])
    lat = np.interp(t_fine, t_orig, waypoints[:, 1])
    lon = gaussian_filter1d(lon, sigma=1.2)
    lat = gaussian_filter1d(lat, sigma=1.2)
    return lon, lat


def _generate_timeseries(rng: np.random.Generator):
    """构造 72 小时 (07 Jun 00:00 – 10 Jun 00:00) 全套观测与模拟序列。"""
    t = np.linspace(0.0, 68.5, 280)

    # Panel b: 风速 (m/s) 与风向 (°)
    ws_base = np.interp(
        t,
        [0, 3, 7, 11, 16, 20, 26, 30, 35, 42, 48, 54, 58, 63, 68.5],
        [15.0, 13.8, 7.2, 6.2, 6.0, 5.2, 3.6, 2.3, 3.2, 4.1, 3.4, 2.0, 4.2, 5.2, 5.5],
    )
    ws = np.clip(ws_base + gaussian_filter1d(rng.normal(0.0, 0.9, len(t)), sigma=0.8), 0.8, 17.5)
    ws[:6] = np.array([15.2, 13.4, 14.8, 12.1, 14.5, 13.9])

    t_wd = np.linspace(0.0, 68.5, 185)
    wd = np.zeros_like(t_wd)
    for k, tk in enumerate(t_wd):
        if tk < 26.5:
            wd[k] = 315.0 + 10.0 * np.sin(tk * 0.25) + rng.normal(0.0, 10.0)
        elif tk < 30.0:
            f = (tk - 26.5) / 3.5
            wd[k] = 315.0 - 270.0 * f + rng.normal(0.0, 22.0)
        elif tk < 54.0:
            f = (tk - 30.0) / 24.0
            wd[k] = 152.0 - 42.0 * f + 12.0 * np.sin(tk * 0.45) + rng.normal(0.0, 12.0)
        elif tk < 59.5:
            f = (tk - 54.0) / 5.5
            wd[k] = 100.0 + 225.0 * f + rng.normal(0.0, 25.0)
        else:
            wd[k] = 305.0 - 15.0 * np.sin(tk * 0.3) + rng.normal(0.0, 12.0)
    wd_mask = ~((t_wd > 53.5) & (t_wd < 55.2))
    t_wd = t_wd[wd_mask]
    wd = np.clip(wd[wd_mask], 8.0, 358.0)

    # Panel c: 粒径谱矩阵 dN/dlogDp (cm^-3) + 海冰边缘停留时间（抬高基线复刻明亮蓝绿翠黄谱带）
    t_psd = np.linspace(0.0, 70.0, 290)
    dp_psd = np.geomspace(3.0, 380.0, 128)
    TT, DD = np.meshgrid(t_psd, dp_psd)
    logD = np.log10(DD)

    dp_mode = np.interp(
        t_psd,
        [0, 6, 10, 15, 22, 28, 32, 37, 43, 49, 55, 60, 64, 70],
        [18, 13, 8.5, 17, 29, 36, 44, 64, 102, 118, 106, 84, 58, 44],
    )
    log_mode = np.log10(dp_mode)[None, :]
    width = np.interp(t_psd, [0, 10, 22, 35, 48, 60, 70], [0.28, 0.34, 0.32, 0.27, 0.24, 0.26, 0.34])[None, :]
    amp = np.interp(
        t_psd,
        [0, 6, 9, 14, 24, 31, 35, 43, 51, 58, 63, 70],
        [45, 70, 320, 3800, 3000, 820, 2400, 4600, 3600, 1250, 320, 90],
    )[None, :]
    psd = amp * np.exp(-0.5 * ((logD - log_mode) / width) ** 2)
    nuc_tail = 1900.0 * np.exp(-((TT - 14.5) / 6.5) ** 2 - ((logD - 0.85) / 0.28) ** 2)
    accum = 420.0 * np.exp(-0.5 * ((logD - 2.02) / 0.32) ** 2) * (0.45 + 0.55 * np.clip((TT - 16) / 20, 0, 1))
    # 细粒径下层抬升为蓝绿背景（复刻原图 3–20 nm 竖条纹青绿带）
    lower_bg = 150.0 * np.exp(-((logD - 0.88) / 0.42) ** 2) * (0.45 + 0.55 * np.exp(-((TT - 32.0) / 24.0) ** 2))
    dip1 = 1.0 - 0.58 * np.exp(-((TT - 32.0) / 1.1) ** 2)
    dip2 = 1.0 - 0.68 * np.exp(-((TT - 58.6) / 0.85) ** 2)
    psd = (psd + nuc_tail + accum + lower_bg) * dip1 * dip2
    col_noise = np.exp(0.32 * rng.normal(0.0, 1.0, (1, len(t_psd))))
    pix_noise = np.exp(0.38 * rng.normal(0.0, 1.0, psd.shape))
    psd = psd * col_noise * pix_noise + 28.0 * np.exp(0.45 * rng.normal(0.0, 1.0, psd.shape))
    top_fade = np.clip((logD - 2.24) / 0.30, 0.0, 1.0)
    psd_masked = np.where((top_fade > 0.22) & (rng.random(psd.shape) < top_fade * 0.90), np.nan, psd)
    psd_masked = np.clip(psd_masked, 10.0, 6500.0)

    t_ice = np.linspace(0.0, 68.5, 190)
    ice_h_base = np.interp(
        t_ice,
        [0, 5, 9, 13, 18, 22, 26, 30, 32, 36, 40, 44, 48, 53, 57, 61, 65, 68.5],
        [8.5, 8.7, 10.6, 11.4, 14.5, 16.0, 14.2, 16.8, 12.2, 15.8, 19.2, 21.8, 21.6, 22.8, 19.5, 12.5, 8.6, 9.0],
    )
    ice_h = np.clip(ice_h_base + gaussian_filter1d(rng.normal(0.0, 0.75, len(t_ice)), sigma=0.7), 8.2, 23.6)

    # Panel d: 观测粒径与分组分模拟增长 (10–48 h)
    t_d = np.linspace(9.5, 48.0, 120)
    dp_meas = np.interp(
        t_d,
        [9.5, 12, 16, 20, 24, 29, 34, 38, 42, 45, 48.0],
        [2.5, 9.5, 22.0, 30.5, 31.0, 35.0, 46.5, 68.0, 96.0, 112.0, 112.5],
    )
    dp_meas = gaussian_filter1d(dp_meas, sigma=1.1)
    c_acids = np.interp(t_d, [9.5, 16, 24, 34, 42, 48], [0.4, 1.0, 1.5, 2.2, 3.0, 3.3])
    c_elvoc = np.interp(t_d, [9.5, 16, 24, 34, 42, 48], [0.2, 2.0, 4.5, 9.0, 22.0, 29.0])
    c_lvoc = np.interp(t_d, [9.5, 16, 24, 34, 42, 48], [0.1, 3.0, 7.5, 16.0, 38.0, 46.0])
    c_svoc = np.interp(t_d, [9.5, 16, 24, 34, 42, 48], [0.05, 0.4, 1.0, 2.4, 4.2, 5.2])
    c_ioom = np.interp(t_d, [9.5, 16, 24, 34, 42, 48], [0.05, 0.6, 1.6, 3.8, 7.2, 8.8])

    # Panel e: 气体混合比 (ppb)
    t_e = np.linspace(0.0, 68.0, 240)
    g1_base = np.interp(
        t_e,
        [0, 10, 18, 24, 29, 32, 36, 39, 43, 45.5, 48, 51.5, 55, 58, 61, 64, 68],
        [4, 10, 24, 48, 62, 128, 70, 82, 232, 162, 236, 195, 86, 185, 55, 25, 15],
    )
    g1 = np.clip(g1_base + gaussian_filter1d(rng.normal(0.0, 9.0, len(t_e)), sigma=0.6) * (g1_base / 120.0 + 0.08), 1.5, 265.0)
    g2 = np.clip(g1 * (0.76 + 0.08 * np.sin(t_e * 0.3)) + rng.normal(0.0, 2.5, len(t_e)), 1.0, 235.0)
    g3_base = np.interp(
        t_e,
        [0, 25, 36, 40, 44, 48, 53, 58, 62, 68],
        [0.5, 1.2, 4.0, 10.5, 28.0, 25.0, 22.0, 18.0, 5.5, 2.0],
    )
    g3 = np.clip(g3_base + gaussian_filter1d(rng.normal(0.0, 1.4, len(t_e)), sigma=0.9), 0.2, 36.0)

    # Panel f: 颗粒物质量浓度 (μg m^-3) + 碘氧酸
    t_f = np.linspace(0.0, 70.0, 260)
    no3 = np.interp(t_f, [0, 30, 42, 48, 56, 62, 70], [0.04, 0.06, 0.14, 0.12, 0.08, 0.08, 0.04])
    nh4 = np.interp(t_f, [0, 30, 42, 48, 56, 62, 70], [0.03, 0.05, 0.10, 0.09, 0.06, 0.06, 0.03])
    so4 = np.interp(t_f, [0, 28, 36, 44, 52, 58, 61, 65, 70], [0.04, 0.09, 0.24, 0.42, 0.38, 0.26, 0.48, 0.14, 0.06])
    chl = np.interp(t_f, [0, 30, 46, 70], [0.01, 0.02, 0.03, 0.01])
    org_base = np.interp(
        t_f,
        [0, 15, 28, 33, 38, 41, 45, 48, 52, 56, 59, 61, 63, 66, 70],
        [0.08, 0.12, 0.28, 0.58, 1.65, 2.35, 4.45, 3.85, 2.15, 1.15, 0.85, 3.35, 1.10, 0.25, 0.12],
    )
    org_noise = np.abs(gaussian_filter1d(rng.normal(0.0, 0.42, len(t_f)), sigma=0.55)) * np.clip(org_base / 2.2, 0.1, 1.2)
    org = np.clip(org_base + org_noise - 0.18 * (org_base > 0.5), 0.02, 4.95)
    gap_mask = (t_f > 59.0) & (t_f < 60.25)
    for arr in (no3, nh4, so4, chl, org):
        arr[gap_mask] = np.nan

    ioa_base = np.interp(
        t_f,
        [0, 10, 20, 30, 36, 42, 47, 51, 55, 58, 61, 64, 68, 70],
        [0.12, 0.22, 0.35, 0.38, 0.72, 1.45, 2.65, 2.85, 1.85, 2.35, 2.80, 1.55, 0.65, 1.05],
    )
    ioa = np.clip(ioa_base + rng.normal(0.0, 0.28, len(t_f)) * (0.35 + 0.65 * ioa_base / 2.5), 0.05, 3.45)

    # Panel g: 数浓度与活化浓度 (cm^-3)
    t_g = np.linspace(0.0, 69.0, 210)
    n_small = np.interp(
        t_g,
        [0, 8.5, 11.5, 14.5, 18.0, 22.0, 27.0, 31.5, 36.0, 44.0, 49.0, 54.0, 58.0, 63.0, 69.0],
        [180, 260, 2500, 2680, 2150, 1980, 1450, 240, 180, 160, 520, 820, 220, 140, 120],
    )
    n_small = np.clip(n_small + gaussian_filter1d(rng.normal(0.0, 150.0, len(t_g)), sigma=0.7), 60, 3200)

    n_large = np.interp(
        t_g,
        [0, 15, 29, 32.5, 36.5, 40.0, 45.0, 51.0, 54.5, 59.0, 62.5, 69.0],
        [80, 180, 240, 1300, 2820, 2750, 2550, 2480, 2050, 1850, 280, 160],
    )
    n_large = np.clip(n_large + gaussian_filter1d(rng.normal(0.0, 110.0, len(t_g)), sigma=0.8), 40, 3150)

    ccn02 = np.interp(
        t_g,
        [0, 31, 35, 38.5, 41.5, 44.5, 48.5, 51.5, 54.5, 58.5, 62.0, 69.0],
        [60, 110, 220, 740, 680, 1480, 1560, 960, 1020, 880, 220, 120],
    )
    ccn02 = np.clip(ccn02 + gaussian_filter1d(rng.normal(0.0, 65.0, len(t_g)), sigma=0.9), 20, 1950)

    ccn05 = np.interp(
        t_g,
        [0, 30, 33.5, 37.5, 40.5, 45.0, 51.0, 55.0, 59.5, 63.0, 69.0],
        [70, 140, 780, 2320, 2280, 2060, 2040, 1780, 1650, 240, 150],
    )
    ccn05 = np.clip(ccn05 + gaussian_filter1d(rng.normal(0.0, 75.0, len(t_g)), sigma=0.9), 30, 2600)

    return {
        "t": t, "ws": ws, "t_wd": t_wd, "wd": wd,
        "t_psd": t_psd, "dp_psd": dp_psd, "psd": psd_masked,
        "t_ice": t_ice, "ice_h": ice_h,
        "t_d": t_d, "dp_meas": dp_meas,
        "c_acids": c_acids, "c_elvoc": c_elvoc, "c_lvoc": c_lvoc, "c_svoc": c_svoc, "c_ioom": c_ioom,
        "t_e": t_e, "g1": g1, "g2": g2, "g3": g3,
        "t_f": t_f, "no3": no3, "nh4": nh4, "so4": so4, "chl": chl, "org": org, "ioa": ioa,
        "t_g": t_g, "n_small": n_small, "n_large": n_large, "ccn02": ccn02, "ccn05": ccn05,
    }


def _find_border_tick(proj: _LambertCC, fixed_val: float, is_lat: bool, xlim, ylim, side: str):
    """求经纬线与地图边框的交点位置，用于在边框外放置准确倾斜标注的刻度。"""
    if is_lat:
        lons = np.linspace(-68.0, -42.0, 600)
        xs, ys = proj.forward(lons, np.full_like(lons, fixed_val))
        if side == "left":
            idx = int(np.argmin(np.abs(xs - xlim[0])))
            if ylim[0] <= ys[idx] <= ylim[1]:
                return float(ys[idx])
    else:
        lats = np.linspace(61.0, 77.0, 600)
        xs, ys = proj.forward(np.full_like(lats, fixed_val), lats)
        if side == "bottom":
            idx = int(np.argmin(np.abs(ys - ylim[0])))
            if xlim[0] <= xs[idx] <= xlim[1]:
                return float(xs[idx])
    return None


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00486.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20240486)

    # 主题换色钩子（默认严格复刻原图配色；环境变量非空时动态切换）
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_palette:
        pal = list(get_palette("auto"))
        while len(pal) < 10:
            pal = pal + pal
        ocean_color = pal[0]
        ship_color = pal[1]
        ws_color = pal[0]
        wd_color = pal[2]
        ice_edge_color = pal[3]
        col_acids, col_elvoc, col_lvoc, col_svoc, col_ioom = pal[3], pal[2], pal[4], pal[0], pal[5]
        col_g1, col_g2, col_g3 = pal[3], pal[1], pal[2]
        col_org, col_so4, col_no3, col_nh4, col_chl, col_ioa = pal[2], pal[3], pal[0], pal[4], "#7A7D80", pal[5]
        col_ccn02, col_ccn05 = pal[4], pal[0]
    else:
        ocean_color = "#468FAF"
        ship_color = "#001AE6"
        ws_color = "#2493F2"
        wd_color = "#880D0D"
        ice_edge_color = "#EB1C1C"
        col_acids, col_elvoc, col_lvoc, col_svoc, col_ioom = "#EC1A1A", "#258E25", "#8BE08B", "#4A78EA", "#42D5C5"
        col_g1, col_g2, col_g3 = "#D91E1E", "#851111", "#218821"
        col_org, col_so4, col_no3, col_nh4, col_chl, col_ioa = "#298E29", "#ED1C1C", "#0B32E8", "#F28218", "#808080", "#800080"
        col_ccn02, col_ccn05 = "#F48C18", "#3C84C4"

    if cmap_env:
        cmap_traj = plt.get_cmap(cmap_env)
        cmap_psd = plt.get_cmap(cmap_env)
        cmap_ice = plt.get_cmap(cmap_env)
    else:
        cmap_ice = LinearSegmentedColormap.from_list(
            "ice_conc",
            [(0.0, ocean_color), (0.35, "#78A9D0"), (0.70, "#C7DBEC"), (1.0, "#F7FAFC")],
        )
        cmap_traj = LinearSegmentedColormap.from_list(
            "traj_time",
            [(0.0, "#3D0E9C"), (0.28, "#8E24AA"), (0.55, "#D55E7B"), (0.80, "#F59C5A"), (1.0, "#F8E55C")],
        )
        cmap_psd = LinearSegmentedColormap.from_list(
            "psd_spec",
            [(0.0, "#2E0C47"), (0.14, "#45337A"), (0.34, "#2B7A8B"), (0.56, "#2EBA7D"), (0.78, "#9AD83A"), (1.0, "#FCE81B")],
        )
    cmap_psd.set_bad(color="#F7F7F9", alpha=0.35)

    # 画布与精确子图布局（严格对齐原图 2166x1453, AR=1.491）
    fig = plt.figure(figsize=(13.5, 9.055), facecolor="#FFFFFF")

    ax_map = fig.add_axes([0.145, 0.056, 0.361, 0.908], facecolor=ocean_color)
    ax_cb_ice = fig.add_axes([0.008, 0.535, 0.025, 0.115])
    ax_cb_time = fig.add_axes([0.008, 0.345, 0.025, 0.105])

    rx, rw = 0.599, 0.350
    panel_specs = [
        ("b", [rx, 0.8844, rw, 0.1028]),
        ("c", [rx, 0.7233, rw, 0.1470]),
        ("d", [rx, 0.5626, rw, 0.1470]),
        ("e", [rx, 0.4012, rw, 0.1473]),
        ("f", [rx, 0.2402, rw, 0.1473]),
        ("g", [rx, 0.0791, rw, 0.1473]),
    ]
    axes_r = {name: fig.add_axes(rect) for name, rect in panel_specs}

    # ==================================================================
    # Panel a: 巴芬湾—西格陵兰海冰密集度、后向气团轨迹与航迹图
    # ==================================================================
    proj = _LambertCC(lon0=-42.5, lat0=68.4, lat1=66.0, lat2=71.0)
    # 轨迹与海冰：修正格陵兰东移偏移并优化最北两条早期轨迹的西偏曲率；加宽 0.04 图例高度对齐
    cx, cy = proj.forward(-54.6, 68.45)
    half_w = 345.0
    half_h = half_w / ((0.361 * 13.5) / (0.908 * 9.055))
    xlim = (cx - half_w, cx + half_w)
    ylim = (cy - half_h, cy + half_h)

    lons_1d = np.linspace(-65.0, -47.0, 96)
    lats_1d = np.linspace(62.5, 75.0, 96)
    LG, LAG = np.meshgrid(lons_1d, lats_1d)
    sic = _generate_sea_ice_field(LG, LAG, rng)
    xg, yg = proj.forward(LG, LAG)
    in_box = (xg >= xlim[0] - 20) & (xg <= xlim[1] + 20) & (yg >= ylim[0] - 20) & (yg <= ylim[1] + 20)
    vis_ice = in_box & (sic > 8.0)
    sic_norm = np.clip(sic / 100.0, 0.0, 1.0)
    ax_map.pcolormesh(xg, yg, sic_norm, cmap=cmap_ice, vmin=0.0, vmax=1.0, shading="auto", alpha=0.52, zorder=1)
    ax_map.scatter(
        xg[vis_ice], yg[vis_ice],
        c=sic_norm[vis_ice], cmap=cmap_ice, vmin=0.0, vmax=1.0,
        s=15, marker="s", linewidths=0.0, alpha=0.78, zorder=2,
    )

    for lat_v in (64.0, 66.0, 68.0, 70.0, 72.0):
        ls = np.linspace(-68.0, -43.0, 200)
        gx, gy = proj.forward(ls, np.full_like(ls, lat_v))
        ax_map.plot(gx, gy, color="#FFFFFF", lw=1.45, alpha=0.92, zorder=3)
    for lon_v in (-60.0, -55.0, -50.0):
        las = np.linspace(61.0, 77.0, 200)
        gx, gy = proj.forward(np.full_like(las, lon_v), las)
        ax_map.plot(gx, gy, color="#FFFFFF", lw=1.45, alpha=0.92, zorder=3)

    world = load_world_lonlat()
    land_patches = []
    for idx_c, iso in enumerate(("GRL", "CAN")):
        for idx_r, ring in enumerate(world.get(iso, [])):
            if ring[:, 0].max() < -80.0 or ring[:, 0].min() > -32.0 or ring[:, 1].max() < 58.0 or ring[:, 1].min() > 82.0:
                continue
            fine_ring = _subdivide_coast(ring, seed=100 * idx_c + idx_r + 7, passes=3, rough=0.09)
            if iso == "CAN":
                fine_ring[:, 0] = fine_ring[:, 0] - 2.2
            px, py = proj.forward(fine_ring[:, 0], fine_ring[:, 1])
            land_patches.append(np.column_stack([px, py]))
    for isl in _build_baffin_detail_islands(rng):
        px, py = proj.forward(isl[:, 0], isl[:, 1])
        land_patches.append(np.column_stack([px, py]))

    for xy in land_patches:
        poly = MplPolygon(xy, closed=True, facecolor="#D3D3D3", edgecolor="#4D5054", linewidth=0.85, zorder=4)
        ax_map.add_patch(poly)

    trajs = _generate_trajectories(rng)
    for lon_t, lat_t, cval in trajs:
        tx, ty = proj.forward(lon_t, lat_t)
        ax_map.scatter(
            tx, ty, c=cval, cmap=cmap_traj, vmin=0.0, vmax=1.0,
            s=8.5, linewidths=0.0, alpha=0.90, zorder=5,
        )

    slon, slat = _generate_ship_track()
    sx, sy = proj.forward(slon, slat)
    ax_map.plot(sx, sy, color=ship_color, lw=1.15, alpha=0.92, zorder=6)
    ax_map.scatter(sx[::2], sy[::2], color=ship_color, s=3.2, linewidths=0.0, zorder=6)

    gx_lbl, gy_lbl = proj.forward(-49.2, 71.9)
    ax_map.text(gx_lbl, gy_lbl, "格陵兰岛", fontsize=10.5, color="#787B7F", ha="center", va="center", zorder=7)

    ax_map.set_xlim(xlim)
    ax_map.set_ylim(ylim)
    ax_map.set_aspect("equal")

    yticks, ylabels = [], []
    for lat_v in (64.0, 66.0, 68.0, 70.0, 72.0):
        pos = _find_border_tick(proj, lat_v, True, xlim, ylim, "left")
        if pos is not None:
            yticks.append(pos)
            ylabels.append(f"{int(lat_v)}° N")
    xticks, xlabels = [], []
    for lon_v in (-60.0, -55.0, -50.0):
        pos = _find_border_tick(proj, lon_v, False, xlim, ylim, "bottom")
        if pos is not None:
            xticks.append(pos)
            xlabels.append(f"{int(abs(lon_v))}° W")

    ax_map.set_yticks(yticks)
    ax_map.set_yticklabels(ylabels, fontsize=9.2, color="#222222")
    ax_map.set_xticks(xticks)
    ax_map.set_xticklabels(xlabels, fontsize=9.2, color="#222222")
    ax_map.tick_params(direction="out", length=4, width=0.8, color="#222222")
    for sp in ax_map.spines.values():
        sp.set_color("#222222")
        sp.set_linewidth(0.85)

    sm_ice = plt.cm.ScalarMappable(norm=Normalize(0, 100), cmap=cmap_ice)
    cb_ice = fig.colorbar(sm_ice, cax=ax_cb_ice, orientation="vertical")
    cb_ice.set_ticks([0, 25, 50, 75, 100])
    cb_ice.ax.tick_params(labelsize=9.0, length=0, pad=5, color="#222222")
    cb_ice.outline.set_linewidth(0.75)
    cb_ice.outline.set_edgecolor("#333333")
    ax_cb_ice.set_title("海冰密集度", loc="left", fontsize=9.5, pad=8, color="#111111")

    sm_time = plt.cm.ScalarMappable(norm=Normalize(0, 1), cmap=cmap_traj.reversed())
    cb_time = fig.colorbar(sm_time, cax=ax_cb_time, orientation="vertical")
    cb_time.set_ticks(np.linspace(0.0, 1.0, 6))
    cb_time.set_ticklabels([
        "06-10 00:00",
        "06-09 12:00",
        "06-09 00:00",
        "06-08 12:00",
        "06-08 00:00",
        "06-07 12:00",
    ])
    cb_time.ax.tick_params(labelsize=8.4, length=3.5, width=0.7, pad=4, color="#222222")
    cb_time.outline.set_linewidth(0.75)
    cb_time.outline.set_edgecolor("#333333")

    # ==================================================================
    # 右侧时序数据与共用时间轴设定
    # ==================================================================
    D = _generate_timeseries(rng)
    t_lim = (0.0, 72.0)
    major_t = np.arange(0, 73, 6)
    major_lbl = []
    for h in major_t:
        hr = int(h % 24)
        day = 7 + int(h // 24)
        if hr == 0:
            major_lbl.append(f"00\n6月{day}日")
        else:
            major_lbl.append(f"{hr:02d}")

    def _style_time_ax(ax, show_xlabel: bool = False):
        ax.set_xlim(t_lim)
        ax.set_xticks(major_t)
        ax.tick_params(axis="x", which="major", direction="out", length=3.2, width=0.8, color="#222222")
        ax.tick_params(axis="y", which="major", direction="out", length=3.2, width=0.8, color="#222222", labelsize=9.0)
        if show_xlabel:
            ax.set_xticklabels(major_lbl, fontsize=9.0, color="#222222")
            ax.set_xlabel("当地时间 (UTC − 2 h)", fontsize=10.5, labelpad=5, color="#111111")
        else:
            ax.set_xticklabels([])
        for sp in ax.spines.values():
            sp.set_color("#222222")
            sp.set_linewidth(0.85)

    # Panel b: 风速与风向
    ax_b = axes_r["b"]
    l_ws, = ax_b.plot(D["t"], D["ws"], color=ws_color, lw=1.45, label="风速")
    ax_b.set_ylim(0, 21.5)
    ax_b.set_yticks([0, 5, 10, 15, 20])
    ax_b.set_ylabel("风速 (m s$^{-1}$)", fontsize=10.0, color="#111111")
    _style_time_ax(ax_b)

    ax_b2 = ax_b.twinx()
    s_wd = ax_b2.scatter(D["t_wd"], D["wd"], color=wd_color, s=7.5, linewidths=0.0, label="风向", zorder=3)
    ax_b2.set_ylim(0, 440)
    ax_b2.set_yticks([0, 180, 360])
    ax_b2.set_ylabel("风向 (°)", fontsize=10.0, color=wd_color, rotation=270, labelpad=13)
    ax_b2.tick_params(axis="y", colors=wd_color, labelsize=9.0, length=3.2, width=0.8)
    for sp in ax_b2.spines.values():
        sp.set_color("#222222")
        sp.set_linewidth(0.85)
    ax_b.legend(
        handles=[l_ws, s_wd], labels=["风速", "风向"],
        loc="upper center", bbox_to_anchor=(0.48, 1.03),
        ncol=2, frameon=False, fontsize=9.0, handlelength=1.1, columnspacing=1.2, handletextpad=0.45,
    )

    # Panel c: 粒径谱热图 + 海冰边缘停留时间
    ax_c = axes_r["c"]
    ax_c.pcolormesh(
        D["t_psd"], D["dp_psd"], D["psd"],
        cmap=cmap_psd, norm=LogNorm(vmin=12.0, vmax=3800.0),
        shading="auto", rasterized=True, zorder=1,
    )
    ax_c.set_yscale("log")
    ax_c.set_ylim(3.2, 360.0)
    ax_c.set_yticks([10.0, 100.0])
    ax_c.set_yticklabels(["10$^1$", "10$^2$"], fontsize=9.0)
    ax_c.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=10))
    ax_c.yaxis.set_minor_formatter(NullFormatter())
    ax_c.set_ylabel("粒径 $D_p$ (nm)", fontsize=10.0, color="#111111")
    _style_time_ax(ax_c)

    ax_c2 = ax_c.twinx()
    l_ice, = ax_c2.plot(D["t_ice"], D["ice_h"], color=ice_edge_color, lw=1.75, label="海冰边缘停留时间", zorder=4)
    ax_c2.set_ylim(7.8, 25.0)
    ax_c2.set_yticks([8, 16, 24])
    ax_c2.set_ylabel("时间 (h)", fontsize=10.0, color=ice_edge_color, rotation=270, labelpad=13)
    ax_c2.tick_params(axis="y", colors=ice_edge_color, labelsize=9.0, length=3.2, width=0.8)
    for sp in ax_c2.spines.values():
        sp.set_color("#222222")
        sp.set_linewidth(0.85)

    bg_cb = mpatches.FancyBboxPatch(
        (0.025, 0.42), 0.31, 0.54, transform=ax_c.transAxes,
        boxstyle="round,pad=0.015,rounding_size=0.01",
        facecolor="#FFFFFF", edgecolor="none", alpha=0.82, zorder=5,
    )
    ax_c.add_patch(bg_cb)
    ax_cb_psd = fig.add_axes([rx + rw * 0.08, 0.7233 + 0.1470 * 0.80, rw * 0.20, 0.011])
    sm_psd = plt.cm.ScalarMappable(norm=LogNorm(vmin=12.0, vmax=3800.0), cmap=cmap_psd)
    cb_psd = fig.colorbar(sm_psd, cax=ax_cb_psd, orientation="horizontal")
    cb_psd.set_ticks([10, 100, 1000])
    cb_psd.set_ticklabels(["10$^1$", "10$^2$", "10$^3$"])
    cb_psd.ax.tick_params(labelsize=7.8, length=2.2, width=0.7, pad=2, color="#222222")
    cb_psd.outline.set_linewidth(0.65)
    cb_psd.set_label(r"$\mathrm{d}N/\mathrm{d}\log D_p$ (cm$^{-3}$)", fontsize=8.0, labelpad=2, color="#111111")

    leg_c = ax_c2.legend(
        handles=[l_ice], labels=["海冰边缘停留时间"],
        loc="upper right", bbox_to_anchor=(0.94, 0.96),
        frameon=True, facecolor="#FFFFFF", edgecolor="none", framealpha=0.88,
        fontsize=8.8, handlelength=1.2, handletextpad=0.45, borderpad=0.32,
    )
    leg_c.set_zorder(6)

    # Panel d: 观测粒径与分组分模拟增长堆叠面积图
    ax_d = axes_r["d"]
    td = D["t_d"]
    y1 = D["c_acids"]
    y2 = y1 + D["c_elvoc"]
    y3 = y2 + D["c_lvoc"]
    y4 = y3 + D["c_svoc"]
    y5 = y4 + D["c_ioom"]

    ax_d.fill_between(td, 0, y1, color=col_acids, lw=0, zorder=2)
    ax_d.fill_between(td, y1, y2, color=col_elvoc, lw=0, zorder=2)
    ax_d.fill_between(td, y2, y3, color=col_lvoc, lw=0, zorder=2)
    ax_d.fill_between(td, y3, y4, color=col_svoc, lw=0, zorder=2)
    ax_d.fill_between(td, y4, y5, color=col_ioom, lw=0, zorder=2)
    l_meas, = ax_d.plot(td, D["dp_meas"], color="#111111", lw=2.0, label="实测值", zorder=4)

    ax_d.set_ylim(0, 155)
    ax_d.set_yticks([0, 50, 100, 150])
    ax_d.set_ylabel("粒径 $D_p$ (nm)", fontsize=10.0, color="#111111")
    _style_time_ax(ax_d)

    h_ioom = mpatches.Patch(color=col_ioom, label="含氧中间组分")
    h_svoc = mpatches.Patch(color=col_svoc, label="半挥发组分")
    h_lvoc = mpatches.Patch(color=col_lvoc, label="低挥发组分")
    h_elvoc = mpatches.Patch(color=col_elvoc, label="极低挥发组分")
    h_acids = mpatches.Patch(color=col_acids, label="酸性组分")
    ax_d.legend(
        handles=[l_meas, h_ioom, h_svoc, h_lvoc, h_elvoc, h_acids],
        loc="upper left", bbox_to_anchor=(0.015, 0.96),
        ncol=2, frameon=False, fontsize=8.4, handlelength=1.45, columnspacing=1.3,
        handletextpad=0.5, labelspacing=0.35,
    )

    # Panel e: 前体气体混合比
    ax_e = axes_r["e"]
    ax_e.plot(D["t_e"], D["g1"], color=col_g1, lw=1.45, label=r"$\mathrm{C}_n\mathrm{H}_{2n-2\,(n=5-9)}$")
    ax_e.plot(D["t_e"], D["g2"], color=col_g2, lw=1.30, label=r"$\mathrm{C}_n\mathrm{H}_{2n}\mathrm{O}_{(n=7,9,11)}$")
    ax_e.plot(D["t_e"], D["g3"], color=col_g3, lw=1.35, label=r"$\mathrm{C}_{10}\mathrm{H}_{16}\times 10$")
    ax_e.set_ylim(0, 305)
    ax_e.set_yticks([0, 100, 200, 300])
    ax_e.set_ylabel("混合比 (ppb)", fontsize=10.0, color="#111111")
    _style_time_ax(ax_e)
    ax_e.legend(
        loc="upper left", bbox_to_anchor=(0.04, 0.96),
        frameon=False, fontsize=8.6, handlelength=1.2, handletextpad=0.5, labelspacing=0.32,
    )

    # Panel f: 颗粒物质量浓度堆叠图与碘氧酸曲线
    ax_f = axes_r["f"]
    tf = D["t_f"]
    b1 = D["no3"]
    b2 = b1 + D["nh4"]
    b3 = b2 + D["so4"]
    b4 = b3 + D["chl"]
    b5 = b4 + D["org"]
    valid_f = np.isfinite(b5)

    ax_f.fill_between(tf, 0, b1, where=valid_f, color=col_no3, lw=0, zorder=2)
    ax_f.fill_between(tf, b1, b2, where=valid_f, color=col_nh4, lw=0, zorder=2)
    ax_f.fill_between(tf, b2, b3, where=valid_f, color=col_so4, lw=0, zorder=2)
    ax_f.fill_between(tf, b3, b4, where=valid_f, color=col_chl, lw=0, zorder=2)
    ax_f.fill_between(tf, b4, b5, where=valid_f, color=col_org, lw=0, zorder=2)
    l_ioa, = ax_f.plot(tf, D["ioa"], color=col_ioa, lw=1.45, label=r"碘氧酸 $\times 1\times 10^4$", zorder=4)

    ax_f.set_ylim(0, 5.45)
    ax_f.set_yticks([0, 2, 4])
    ax_f.set_ylabel(r"浓度 ($\mu$g m$^{-3}$)", fontsize=10.0, color="#111111")
    _style_time_ax(ax_f)

    h_org = mpatches.Patch(color=col_org, label="有机物")
    h_so4 = mpatches.Patch(color=col_so4, label="硫酸盐")
    h_no3 = mpatches.Patch(color=col_no3, label="硝酸盐")
    h_nh4 = mpatches.Patch(color=col_nh4, label="铵盐")
    h_chl = mpatches.Patch(color=col_chl, label="氯化物")
    ax_f.legend(
        handles=[h_org, h_so4, h_no3, h_nh4, h_chl, l_ioa],
        loc="upper left", bbox_to_anchor=(0.015, 0.96),
        ncol=2, frameon=False, fontsize=8.4, handlelength=1.4, columnspacing=1.2,
        handletextpad=0.5, labelspacing=0.32,
    )

    # Panel g: 颗粒物数浓度与过饱和度活化浓度
    ax_g = axes_r["g"]
    l_ns, = ax_g.plot(D["t_g"], D["n_small"], color="#111111", lw=1.75, linestyle=":", label=r"$N_{\mathrm{total}/3:\,4-50\,\mathrm{nm}}$")
    l_nl, = ax_g.plot(D["t_g"], D["n_large"], color="#111111", lw=1.65, linestyle="--", label=r"$N_{\mathrm{total}:\,>50\,\mathrm{nm}}$")
    l_c2, = ax_g.plot(D["t_g"], D["ccn02"], color=col_ccn02, lw=1.55, label="过饱和度 0.2%")
    l_c5, = ax_g.plot(D["t_g"], D["ccn05"], color=col_ccn05, lw=1.55, label="过饱和度 0.5%")

    ax_g.set_ylim(0, 4150)
    ax_g.set_yticks([0, 2000, 4000])
    ax_g.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_g.set_ylabel("浓度 (cm$^{-3}$)", fontsize=10.0, color="#111111")
    _style_time_ax(ax_g, show_xlabel=True)
    ax_g.legend(
        handles=[l_ns, l_nl, l_c2, l_c5],
        loc="upper left", bbox_to_anchor=(0.025, 0.98),
        ncol=2, frameon=False, fontsize=8.3, handlelength=2.1, columnspacing=1.2,
        handletextpad=0.5, labelspacing=0.28,
    )

    # 子图粗体字母标签 a–g
    fig.text(0.008, 0.976, "a", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#111111")
    label_y = {
        "b": 0.990,
        "c": 0.876,
        "d": 0.715,
        "e": 0.554,
        "f": 0.393,
        "g": 0.232,
    }
    for k, yv in label_y.items():
        fig.text(0.525, yv, k, fontsize=14.5, fontweight="bold", va="top", ha="left", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
