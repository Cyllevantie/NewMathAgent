# -*- coding: utf-8 -*-
"""
d09167: 南美亚马逊区域指数异常分布图与核密度对比（Nature 风格 1:1 复刻，全中文脱敏版）
独立纯代码实现，零外部运行依赖（内联 Natural Earth 110m 简化陆地底图）。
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
from matplotlib import patheffects
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Circle, Ellipse, Polygon as MplPolygon, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.stats import gaussian_kde

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# ---------------------------------------------------------------------------
# 内联离线 Natural Earth 110m 世界国家多边形（零外部依赖）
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
# 配色策略：默认严格复刻原图；支持环境变量切换离散/连续色板
# ---------------------------------------------------------------------------
def _resolve_colors() -> tuple[list[str], str, str, str]:
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        disc = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.06, 0.94, 6)]
        c_red = matplotlib.colors.to_hex(cm(0.12))
        c_blue = matplotlib.colors.to_hex(cm(0.55))
        c_green = matplotlib.colors.to_hex(cm(0.88))
        return disc, c_red, c_blue, c_green

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 6:
            # 将任意长度离散色板扩展/插值至 6 阶
            rgbs = np.array([matplotlib.colors.to_rgb(c) for c in pal])
            xs = np.linspace(0, 1, len(rgbs))
            xq = np.linspace(0, 1, 6)
            disc = [
                matplotlib.colors.to_hex(
                    (np.interp(t, xs, rgbs[:, 0]),
                     np.interp(t, xs, rgbs[:, 1]),
                     np.interp(t, xs, rgbs[:, 2]))
                )
                for t in xq
            ]
        else:
            idx = np.round(np.linspace(0, len(pal) - 1, 6)).astype(int)
            disc = [matplotlib.colors.to_hex(pal[i]) for i in idx]
        c_red = matplotlib.colors.to_hex(pal[0])
        c_blue = matplotlib.colors.to_hex(pal[min(1, len(pal) - 1)])
        c_green = matplotlib.colors.to_hex(pal[min(2, len(pal) - 1)])
        return disc, c_red, c_blue, c_green

    # 默认严格复刻原图 6 阶异常值离散色阶与 3 大子区边界色
    disc = ["#D94E1F", "#E89B42", "#F7E98A", "#A8DF93", "#008B5A", "#3F6B57"]
    return disc, "#D53E4F", "#3288BD", "#238B45"


# ---------------------------------------------------------------------------
# 构造三大亚马逊子区域边界（平滑后叠加微尺度自然抖动，贴合原图走向）
# ---------------------------------------------------------------------------
def _subdivide_organic(pts: list[tuple[float, float]], jitter: float, seed: int, steps: int = 8) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    rng = np.random.default_rng(seed)
    segs = []
    for i in range(len(arr) - 1):
        p0, p1 = arr[i], arr[i + 1]
        t = np.linspace(0.0, 1.0, steps, endpoint=False)
        line = p0[None, :] + (p1 - p0)[None, :] * t[:, None]
        d = p1 - p0
        norm = np.hypot(d[0], d[1])
        if norm > 1e-6:
            perp = np.array([-d[1] / norm, d[0] / norm])
            env = np.sin(np.pi * t)
            noise = rng.normal(0.0, jitter, size=steps)
            noise = np.convolve(np.pad(noise, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
            line = line + (noise * env)[:, None] * perp[None, :]
        segs.append(line)
    segs.append(arr[-1:])
    out = np.vstack(segs)
    # 轻微高斯平滑保持地貌弧线质感
    if len(out) > 10:
        out[1:-1, 0] = gaussian_filter(out[:, 0], sigma=1.1, mode="wrap")[1:-1]
        out[1:-1, 1] = gaussian_filter(out[:, 1], sigma=1.1, mode="wrap")[1:-1]
    return out


def _build_region_polygons() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    # 圭亚那高地（红色，紧贴海岸线内侧）
    guiana_ctrl = [
        (-67.1, 4.4), (-66.2, 5.7), (-64.8, 7.1), (-63.2, 7.7), (-61.2, 8.1),
        (-59.6, 8.0), (-58.4, 7.0), (-57.0, 5.6), (-55.4, 5.3), (-53.8, 4.8),
        (-52.4, 3.8), (-51.6, 2.9), (-51.2, 1.9), (-51.0, 0.9), (-51.6, -0.2),
        (-52.7, -1.0), (-54.2, -1.6), (-55.8, -1.8), (-57.2, -1.5), (-58.1, -2.5),
        (-59.3, -2.2), (-60.3, -1.4), (-61.0, -0.5), (-61.9, -0.2), (-62.6, 0.9),
        (-63.6, 1.6), (-64.8, 2.1), (-65.8, 2.9), (-66.5, 3.7), (-67.1, 4.4),
    ]
    # 常湿亚马逊主区（蓝色）
    everwet_ctrl = [
        (-67.1, 4.4), (-68.2, 4.0), (-69.6, 3.3), (-71.2, 2.8), (-72.6, 2.4),
        (-73.8, 1.8), (-74.8, 0.9), (-75.8, 0.1), (-76.8, -0.7), (-77.7, -1.8),
        (-78.5, -3.2), (-79.0, -4.5), (-78.0, -5.2), (-76.6, -5.6), (-75.0, -5.8),
        (-73.4, -5.4), (-71.8, -4.8), (-70.2, -4.6), (-68.6, -4.4), (-67.0, -4.1),
        (-65.5, -3.6), (-64.1, -2.9), (-62.8, -2.4), (-61.8, -1.9), (-62.1, -0.7),
        (-63.0, -0.4), (-64.2, -0.9), (-65.4, -0.4), (-66.4, 0.7), (-66.9, 2.0),
        (-67.2, 3.3), (-67.1, 4.4),
    ]
    # 南部亚马逊（绿色）
    southern_ctrl = [
        (-79.0, -4.5), (-78.0, -5.3), (-76.6, -5.7), (-75.0, -5.9), (-73.4, -5.5),
        (-71.8, -4.9), (-70.2, -4.7), (-68.6, -4.5), (-67.0, -4.2), (-65.5, -3.7),
        (-64.1, -3.0), (-62.8, -2.5), (-61.6, -2.0), (-60.3, -1.6), (-59.3, -2.4),
        (-58.1, -2.7), (-57.1, -1.7), (-55.8, -2.0), (-54.1, -1.7), (-52.5, -1.0),
        (-51.3, -0.1), (-50.5, 0.9), (-49.6, 0.5), (-48.9, -0.4), (-47.6, -1.2),
        (-46.3, -2.0), (-45.1, -3.0), (-44.8, -4.2), (-45.4, -5.6), (-46.2, -7.0),
        (-47.1, -8.5), (-48.2, -10.2), (-49.6, -11.6), (-51.4, -12.3), (-53.0, -13.0),
        (-54.6, -14.1), (-56.0, -15.3), (-57.4, -16.2), (-58.8, -17.0), (-60.0, -18.2),
        (-61.1, -19.5), (-62.6, -20.0), (-64.0, -19.4), (-65.2, -18.2), (-66.4, -16.9),
        (-67.8, -15.5), (-69.3, -14.1), (-70.8, -12.9), (-72.4, -11.9), (-73.9, -10.7),
        (-75.4, -9.3), (-76.8, -8.0), (-78.0, -6.7), (-79.0, -5.5), (-79.0, -4.5),
    ]
    # 共享边界采用同一种子扰动保证严丝合缝
    g_poly = _subdivide_organic(guiana_ctrl, jitter=0.19, seed=101, steps=6)
    e_poly = _subdivide_organic(everwet_ctrl, jitter=0.18, seed=202, steps=6)
    s_poly = _subdivide_organic(southern_ctrl, jitter=0.18, seed=303, steps=6)
    return g_poly, e_poly, s_poly


# ---------------------------------------------------------------------------
# 生成逼真高分辨率离散斑块异常场（与各子图核密度分布统计一致）
# ---------------------------------------------------------------------------
def _make_grid_masks(
    lons: np.ndarray,
    lats: np.ndarray,
    g_poly: np.ndarray,
    e_poly: np.ndarray,
    s_poly: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    xx, yy = np.meshgrid(lons, lats)
    pts = np.column_stack([xx.ravel(), yy.ravel()])
    m_g = MplPath(g_poly).contains_points(pts).reshape(xx.shape)
    m_e = MplPath(e_poly).contains_points(pts).reshape(xx.shape)
    m_s = MplPath(s_poly).contains_points(pts).reshape(xx.shape)
    return xx, yy, m_g, (m_e, m_s)


def _gauss_blob(xx: np.ndarray, yy: np.ndarray, cx: float, cy: float, sx: float, sy: float, angle_deg: float = 0.0) -> np.ndarray:
    th = np.deg2rad(angle_deg)
    dx = xx - cx
    dy = yy - cy
    xr = dx * np.cos(th) + dy * np.sin(th)
    yr = -dx * np.sin(th) + dy * np.cos(th)
    return np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def _generate_anomaly_fields(
    xx: np.ndarray,
    yy: np.ndarray,
    m_g: np.ndarray,
    m_e: np.ndarray,
    m_s: np.ndarray,
) -> list[np.ndarray]:
    rng = np.random.default_rng(202612)

    def fbm_noise(sigma_list: list[float], weights: list[float]) -> np.ndarray:
        raw = rng.normal(0.0, 1.0, size=xx.shape)
        acc = np.zeros_like(xx)
        for s, w in zip(sigma_list, weights):
            layer = gaussian_filter(raw, sigma=s)
            layer = layer / (np.std(layer) + 1e-9)
            acc += w * layer
        return acc / (np.std(acc) + 1e-9)

    # Panel a：南部亚马逊椭圆区集中出现正异常（深绿/浅绿）+ 少量黄橙碎斑
    n1 = fbm_noise([0.5, 1.4, 3.2], [0.45, 0.35, 0.20])
    n2 = fbm_noise([0.4, 1.1, 2.5], [0.55, 0.30, 0.15])
    prob_a = (
        0.95 * _gauss_blob(xx, yy, -66.5, -7.2, 4.3, 2.0, angle_deg=42.0)
        + 0.62 * _gauss_blob(xx, yy, -69.5, -9.8, 3.0, 1.8, angle_deg=25.0)
        + 0.50 * _gauss_blob(xx, yy, -57.5, -3.5, 3.6, 1.7, angle_deg=10.0)
        + 0.42 * _gauss_blob(xx, yy, -62.5, -12.8, 2.6, 1.8, angle_deg=-20.0)
        + 0.32 * _gauss_blob(xx, yy, -59.5, 5.2, 1.5, 1.2, angle_deg=0.0)
        + 0.30 * _gauss_blob(xx, yy, -72.8, -5.8, 2.2, 1.4, angle_deg=15.0)
        + 0.25 * _gauss_blob(xx, yy, -51.2, -3.2, 2.2, 1.5, angle_deg=0.0)
    )
    mask_a = ((prob_a + 0.30 * n1) > 0.56) & (m_s | m_e | m_g)
    # 稀疏化模拟真实森林像元覆盖
    mask_a &= (rng.random(xx.shape) < np.clip(0.35 + 0.65 * prob_a, 0.15, 0.94))
    val_a = (
        1.75 * _gauss_blob(xx, yy, -66.2, -6.5, 3.5, 1.7, angle_deg=42.0)
        - 0.70 * _gauss_blob(xx, yy, -69.0, -10.5, 2.5, 1.5, angle_deg=25.0)
        - 0.55 * _gauss_blob(xx, yy, -63.0, -13.0, 2.0, 1.4, angle_deg=-15.0)
        - 0.35 * _gauss_blob(xx, yy, -55.0, -3.5, 2.8, 1.5, angle_deg=5.0)
        + 0.68 * n2
    )
    val_a[~mask_a] = np.nan

    # Panel b：南部亚马逊大面积负异常（红橙/明黄）+ 东南部（近插图左缘）强负异常斑块
    n3 = fbm_noise([0.5, 1.5, 3.5], [0.42, 0.35, 0.23])
    n4 = fbm_noise([0.4, 1.2, 2.8], [0.55, 0.30, 0.15])
    prob_b = (
        1.05 * _gauss_blob(xx, yy, -52.2, -9.2, 4.0, 3.1, angle_deg=18.0)
        + 0.80 * _gauss_blob(xx, yy, -62.2, -7.8, 5.6, 2.7, angle_deg=-8.0)
        + 0.82 * _gauss_blob(xx, yy, -69.5, -8.8, 3.8, 2.4, angle_deg=18.0)
        + 0.68 * _gauss_blob(xx, yy, -57.2, -12.6, 3.2, 2.2, angle_deg=-20.0)
        + 0.58 * _gauss_blob(xx, yy, -74.8, -3.5, 3.0, 1.7, angle_deg=10.0)
        + 0.48 * _gauss_blob(xx, yy, -66.5, -3.2, 3.2, 1.5, angle_deg=0.0)
    )
    mask_b = ((prob_b + 0.32 * n3) > 0.56) & (m_s | m_e)
    mask_b &= (rng.random(xx.shape) < np.clip(0.28 + 0.72 * prob_b, 0.14, 0.92))
    val_b = (
        -2.60 * _gauss_blob(xx, yy, -51.8, -9.0, 3.6, 2.5, angle_deg=12.0)
        - 1.45 * _gauss_blob(xx, yy, -70.0, -8.8, 3.4, 2.0, angle_deg=15.0)
        - 0.85 * _gauss_blob(xx, yy, -63.0, -7.5, 4.6, 2.4, angle_deg=0.0)
        - 1.15 * _gauss_blob(xx, yy, -74.5, -3.6, 2.4, 1.4, angle_deg=0.0)
        + 0.78 * _gauss_blob(xx, yy, -60.0, -12.8, 2.3, 1.6, angle_deg=0.0)
        + 0.72 * n4
    )
    val_b[~mask_b] = np.nan

    # Panel c：三大子区全面出现异常（含圭亚那高地、RN 圆区与 AP 椭圆区）
    n5 = fbm_noise([0.5, 1.4, 3.4], [0.42, 0.35, 0.23])
    n6 = fbm_noise([0.4, 1.2, 2.6], [0.55, 0.30, 0.15])
    prob_c = (
        0.92 * _gauss_blob(xx, yy, -57.5, -5.0, 4.8, 2.6, angle_deg=12.0)
        + 0.86 * _gauss_blob(xx, yy, -61.5, -1.1, 3.2, 2.4, angle_deg=0.0)
        + 0.82 * _gauss_blob(xx, yy, -70.8, -1.5, 4.2, 2.2, angle_deg=15.0)
        + 0.78 * _gauss_blob(xx, yy, -57.8, 3.6, 3.6, 2.2, angle_deg=20.0)
        + 0.72 * _gauss_blob(xx, yy, -52.4, 0.6, 2.6, 1.8, angle_deg=25.0)
        + 0.72 * _gauss_blob(xx, yy, -66.5, -8.5, 4.2, 2.6, angle_deg=25.0)
        + 0.56 * _gauss_blob(xx, yy, -51.5, -6.8, 3.2, 2.0, angle_deg=-15.0)
    )
    mask_c = ((prob_c + 0.28 * n5) > 0.50) & (m_s | m_e | m_g)
    mask_c &= (rng.random(xx.shape) < np.clip(0.32 + 0.68 * prob_c, 0.18, 0.93))
    val_c = (
        -1.35 * _gauss_blob(xx, yy, -61.6, 0.0, 2.8, 1.8, angle_deg=0.0)
        - 1.45 * _gauss_blob(xx, yy, -55.0, -5.6, 3.4, 1.9, angle_deg=15.0)
        - 1.20 * _gauss_blob(xx, yy, -70.8, -1.0, 3.4, 1.7, angle_deg=10.0)
        - 0.75 * _gauss_blob(xx, yy, -58.2, 3.8, 2.8, 1.8, angle_deg=15.0)
        + 0.65 * _gauss_blob(xx, yy, -64.5, -10.5, 3.2, 1.9, angle_deg=0.0)
        + 0.62 * _gauss_blob(xx, yy, -52.4, 0.6, 2.0, 1.2, angle_deg=25.0)
        + 0.72 * n6
    )
    val_c[~mask_c] = np.nan

    return [val_a, val_b, val_c]


# ---------------------------------------------------------------------------
# 绘制右下角核密度分布插图（与地图共享完全一致的 6 阶离散配色）
# ---------------------------------------------------------------------------
def _draw_kde_inset(
    parent_ax: plt.Axes,
    values: np.ndarray,
    disc_colors: list[str],
    target_mean: float,
    target_std: float,
    skew_seed: int,
) -> None:
    # 外层白色底框（紧贴主图右下角，与原图比例 1:1 对齐）
    outer_bg = Rectangle(
        (0.626, 0.000),
        0.374,
        0.392,
        transform=parent_ax.transAxes,
        facecolor="#FFFFFF",
        edgecolor="#222222",
        linewidth=0.75,
        zorder=10,
    )
    parent_ax.add_patch(outer_bg)

    # 内嵌坐标轴：上移并留足底部“标准差”间距，避免与外框底边相触
    inset = parent_ax.inset_axes([0.716, 0.122, 0.270, 0.252], zorder=11)
    inset.set_facecolor("#EFEFEF")

    # 结合地图有效像元分布并精确标定均值与标准差（保证峰值 ≈ 0.40/0.36/0.39 且尾部舒展）
    rng = np.random.default_rng(skew_seed)
    valid = values[np.isfinite(values)]
    if len(valid) > 100:
        emp = (valid - np.mean(valid)) / (np.std(valid) + 1e-9)
        base = 0.75 * rng.normal(0.0, 1.0, len(emp)) + 0.25 * emp
        base = (base - np.mean(base)) / (np.std(base) + 1e-9)
        sample = target_mean + target_std * base
    else:
        sample = rng.normal(target_mean, target_std, size=2500)

    if skew_seed == 22:  # panel b: 左尾略厚、右坡略陡
        sample = sample - 0.14 * np.maximum(0.0, -sample - 1.2) ** 1.3
        sample = target_mean + target_std * (sample - np.mean(sample)) / (np.std(sample) + 1e-9)

    kde = gaussian_kde(sample, bw_method=0.34)
    x = np.linspace(-4.0, 4.0, 400)
    y = kde(x)

    # 6 阶分箱填色（边界 -4, -2, -1, 0, 1, 2, 4）
    edges = [-4.0, -2.0, -1.0, 0.0, 1.0, 2.0, 4.0]
    for i in range(6):
        mask = (x >= edges[i]) & (x <= edges[i + 1])
        inset.fill_between(
            x[mask],
            0.0,
            y[mask],
            color=disc_colors[i],
            edgecolor="#FFFFFF",
            linewidth=0.35,
            zorder=2,
        )

    # 黑色密度外轮廓线
    inset.plot(x, y, color="#111111", linewidth=1.25, zorder=4)

    # 零点实线与均值虚线
    inset.axvline(0.0, color="#222222", linewidth=0.75, linestyle="-", zorder=5)
    mu = float(np.mean(sample))
    inset.axvline(mu, color="#222222", linewidth=0.85, linestyle="--", dashes=(3.0, 2.2), zorder=5)

    inset.set_xlim(-4.35, 4.35)
    inset.set_ylim(0.0, 0.445)
    inset.set_xticks([-4, -2, 0, 2, 4])
    inset.set_xticklabels(["-4", "-2", "0", "2", "4"], fontsize=6.4)
    inset.set_yticks([0.0, 0.2, 0.4])
    inset.set_yticklabels(["0", "0.2", "0.4"], fontsize=6.4)
    inset.tick_params(axis="both", which="major", length=2.0, width=0.6, pad=1.6, color="#222222")
    inset.set_xlabel("标准差", fontsize=6.8, labelpad=1.6, color="#111111")

    for spine in inset.spines.values():
        spine.set_color("#222222")
        spine.set_linewidth(0.7)


# ---------------------------------------------------------------------------
# 绘制面板 a 左下角离散色标
# ---------------------------------------------------------------------------
def _draw_colorbar(ax: plt.Axes, disc_colors: list[str]) -> None:
    x0, y0 = 0.036, 0.088
    total_w, h = 0.295, 0.042
    seg_w = total_w / 6.0

    for i, col in enumerate(disc_colors):
        rect = Rectangle(
            (x0 + i * seg_w, y0),
            seg_w,
            h,
            transform=ax.transAxes,
            facecolor=col,
            edgecolor="#222222",
            linewidth=0.75,
            zorder=12,
        )
        ax.add_patch(rect)

    # 标题“指数异常值”
    ax.text(
        x0 + total_w * 0.5,
        y0 + h + 0.018,
        "指数异常值",
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=8.6,
        color="#111111",
        zorder=13,
    )

    # 刻度标签 -2, -1, 0, 1, 2 对齐 5 条内部垂直分界线
    labels = ["-2", "-1", "0", "1", "2"]
    for i, lab in enumerate(labels, start=1):
        ax.text(
            x0 + i * seg_w,
            y0 - 0.016,
            lab,
            transform=ax.transAxes,
            ha="center",
            va="top",
            fontsize=7.6,
            color="#111111",
            zorder=13,
        )


# ---------------------------------------------------------------------------
# 主绘图流程
# ---------------------------------------------------------------------------
def main() -> None:
    disc_colors, col_red, col_blue, col_green = _resolve_colors()
    world = load_world_lonlat()
    g_poly, e_poly, s_poly = _build_region_polygons()

    # 经纬度范围与原图 1:1 对齐（AR = 39.825 / 31.837 = 1.2509，Plate Carrée）
    xlim = (-80.05, -40.20)
    ylim = (-22.30, 9.54)

    # 异常场网格（~0.14 度像元粒度，视觉质感贴合原图遥感像元）
    lons = np.linspace(-79.6, -44.2, 252)
    lats = np.linspace(-20.6, 8.6, 208)
    xx, yy, m_g, (m_e, m_s) = _make_grid_masks(lons, lats, g_poly, e_poly, s_poly)
    fields = _generate_anomaly_fields(xx, yy, m_g, m_e, m_s)

    cmap = ListedColormap(disc_colors)
    norm = BoundaryNorm([-10.0, -2.0, -1.0, 0.0, 1.0, 2.0, 10.0], cmap.N)

    # 3 幅无间距横向拼接子图（贴合原图 AR=3.281）
    fig, axes = plt.subplots(1, 3, figsize=(10.25, 2.90), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.044, right=0.956, bottom=0.075, top=0.865, wspace=0.0)

    # 南美及其周边国家（Natural Earth 110m ISO-3）
    keep_iso = {
        "BRA", "COL", "VEN", "GUY", "SUR", "FRA", "ECU", "PER", "BOL",
        "PRY", "CHL", "ARG", "URY", "PAN", "CRI", "NIC", "TTO",
    }

    panel_letters = ["a", "b", "c"]
    kde_specs = [
        (0.32, 0.94, 11),
        (-1.05, 1.07, 22),
        (-0.56, 0.96, 33),
    ]

    for idx, ax in enumerate(axes):
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect("equal", adjustable="box")

        # 1) 灰色陆地底图 + 细灰国界线
        for iso in keep_iso:
            if iso not in world:
                continue
            for ring in world[iso]:
                # 仅保留西半球南美周边多边形（过滤法国本土等）
                if iso == "FRA" and np.mean(ring[:, 0]) > -40.0:
                    continue
                if np.max(ring[:, 0]) < xlim[0] - 5 or np.min(ring[:, 0]) > xlim[1] + 5:
                    continue
                if np.max(ring[:, 1]) < ylim[0] - 5 or np.min(ring[:, 1]) > ylim[1] + 5:
                    continue
                poly = MplPolygon(
                    ring,
                    closed=True,
                    facecolor="#CCCCCC",
                    edgecolor="#9E9E9E",
                    linewidth=0.45,
                    zorder=1,
                )
                ax.add_patch(poly)

        # 2) 离散像元异常热图（保留大量灰色背景凸显斑块空间格局）
        ax.imshow(
            fields[idx],
            origin="lower",
            extent=[lons[0], lons[-1], lats[0], lats[-1]],
            cmap=cmap,
            norm=norm,
            interpolation="nearest",
            zorder=3,
        )

        # 3) 三大子区边界线（绿色在底略粗，蓝红叠加在顶清晰区分）
        ax.plot(s_poly[:, 0], s_poly[:, 1], color=col_green, linewidth=1.65, solid_joinstyle="round", zorder=5)
        ax.plot(e_poly[:, 0], e_poly[:, 1], color=col_blue, linewidth=1.45, solid_joinstyle="round", zorder=6)
        ax.plot(g_poly[:, 0], g_poly[:, 1], color=col_red, linewidth=1.55, solid_joinstyle="round", zorder=7)

        # 4) 子图特有标注
        if idx == 0:
            # 倾斜黑色椭圆圈定南部亚马逊核心正异常带
            ell_a = Ellipse(
                (-66.4, -7.2),
                width=11.4,
                height=4.7,
                angle=41.0,
                fill=False,
                edgecolor="#111111",
                linewidth=1.15,
                zorder=9,
            )
            ax.add_patch(ell_a)
            ax.text(-59.2, 4.4, "圭亚那高地", fontsize=8.8, ha="center", va="center", color="#111111", zorder=10)
            ax.text(-71.2, -1.6, "常湿亚马逊", fontsize=8.8, ha="center", va="center", color="#111111", zorder=10)
            ax.text(-54.8, -7.8, "南部亚马逊", fontsize=8.8, ha="center", va="center", color="#111111", zorder=10)
            _draw_colorbar(ax, disc_colors)

        elif idx == 2:
            halo = [patheffects.withStroke(linewidth=2.0, foreground="#EAEAEA", alpha=0.88)]
            # 内格罗（RN）圆环 + 短水平引导线
            circ_rn = Circle(
                (-61.5, -1.1),
                radius=2.05,
                fill=False,
                edgecolor="#111111",
                linewidth=1.15,
                zorder=9,
            )
            ax.add_patch(circ_rn)
            ax.plot([-64.8, -63.55], [-1.1, -1.1], color="#111111", linewidth=0.95, zorder=9)
            ax.text(
                -65.1, -1.1, "内格罗",
                fontsize=8.4, ha="right", va="center", color="#111111",
                path_effects=halo, zorder=10,
            )

            # 阿马帕（AP）倾斜椭圆
            ell_ap = Ellipse(
                (-52.4, 0.55),
                width=3.6,
                height=1.75,
                angle=30.0,
                fill=False,
                edgecolor="#111111",
                linewidth=1.15,
                zorder=9,
            )
            ax.add_patch(ell_ap)
            ax.text(
                -52.2, 2.7, "阿马帕",
                fontsize=8.4, ha="center", va="bottom", color="#111111",
                path_effects=halo, zorder=10,
            )

        # 5) 右下角核密度插图
        t_mean, t_std, s_seed = kde_specs[idx]
        _draw_kde_inset(ax, fields[idx], disc_colors, t_mean, t_std, s_seed)

        # 6) 经纬度刻度（上下均标 80°W~50°W；左图左标，右图右标）
        ax.set_xticks([-80, -70, -60, -50])
        ax.set_xticklabels(["80°W", "70°W", "60°W", "50°W"], fontsize=8.8, color="#111111")
        ax.tick_params(
            axis="x",
            which="major",
            top=True,
            bottom=True,
            labeltop=True,
            labelbottom=True,
            direction="out",
            length=3.2,
            width=0.75,
            pad=2.5,
        )

        ax.set_yticks([-20, -10, 0])
        if idx == 0:
            ax.set_yticklabels(["20°S", "10°S", "0°"], fontsize=8.8, color="#111111")
            ax.tick_params(axis="y", which="major", left=True, right=False, labelleft=True, labelright=False, direction="out", length=3.2, width=0.75, pad=2.5)
        elif idx == 2:
            ax.set_yticklabels(["20°S", "10°S", "0°"], fontsize=8.8, color="#111111")
            ax.tick_params(axis="y", which="major", left=False, right=True, labelleft=False, labelright=True, direction="out", length=3.2, width=0.75, pad=2.5)
        else:
            ax.set_yticklabels([])
            ax.tick_params(axis="y", which="major", left=False, right=False, labelleft=False, labelright=False)

        for spine in ax.spines.values():
            spine.set_color("#111111")
            spine.set_linewidth(0.85)

        # 7) 左上角面板字母 a, b, c（拉足纵向间距避免与 80°W 重叠，同时紧凑贴合原图比例）
        ax.text(
            -0.012,
            1.092,
            panel_letters[idx],
            transform=ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=11.5,
            fontweight="bold",
            color="#111111",
        )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
