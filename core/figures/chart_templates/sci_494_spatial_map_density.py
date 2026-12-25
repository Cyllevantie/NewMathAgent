# -*- coding: utf-8 -*-
"""d00494: 全球时空异常事件分布与演变时序图（Nature 风格 1:1 复刻，已中文化并脱敏）"""

from __future__ import annotations

import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.path import Path as MplPath
from scipy.interpolate import CubicSpline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

"""Reusable offline Natural Earth 110m world polygons (176 ISO-3 countries, 0.2 deg quantized, ~18 KB).
NOTE: Final replicated templates MUST remain 100% standalone (copy/inline _WORLD_B85 + decoder into the template .py, do NOT import from _lib at runtime).
"""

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

if __name__ == "__main__":
    w = load_world_lonlat()
    print(f"Loaded {len(w)} countries, {sum(len(v) for v in w.values())} rings, b85_len={len(_WORLD_B85)}")


# ── 配色与换色钩子 ─────────────────────────────────────────────────────────────
_DEFAULT_TRANS_COLORS = [
    "#2093D9",  # 0: 环境驱动
    "#F7DC2E",  # 1: 介质传播
    "#3B2D7A",  # 2: 跨源耦合
    "#68BF7B",  # 3: 跨源+介质
]

_TRANS_LABELS = [
    "环境驱动",
    "介质传播",
    "跨源耦合",
    "跨源+介质",
]

# 8 列 × 4 行 = 32 类系统异常事件（列主序，完全脱敏）
# 字段: (标签, 默认色, 传播模式索引 0..3, 面板c事件总数)
EVENT_TYPES: list[tuple[str, str, int, int]] = [
    # Col 1 (reds / coral)
    ("南缘异常", "#DF3B36", 2, 430),
    ("沉积脉冲", "#E4523E", 2, 120),
    ("离散尖峰", "#E86847", 3, 1650),
    ("弧段跃迁", "#EA7C4E", 3, 1800),
    # Col 2 (oranges / amber)
    ("瞬态过载", "#ED8F52", 3, 1820),
    ("快变共振", "#EEA156", 1, 1050),
    ("周期谐波", "#EBAE57", 1, 12800),
    ("强阻尼峰", "#E6B859", 2, 37),
    # Col 3 (gold / olive)
    ("东翼跳变", "#DFC05B", 3, 148),
    ("节点失稳", "#D6C55E", 2, 1380),
    ("孤立奇点", "#CCC862", 2, 11),
    ("跨区突波", "#C1C967", 2, 265),
    # Col 4 (yellow-green / lime)
    ("次级谐振", "#B4CA6E", 3, 178),
    ("季相振荡", "#A6C976", 3, 3400),
    ("回波扰动", "#98C67F", 2, 460),
    ("局部滞后", "#8BC388", 3, 900),
    # Col 5 (greens / teal)
    ("边界漂移", "#78BD86", 3, 18200),
    ("偶发断层", "#72B89A", 2, 26),
    ("慢变漂移", "#68B3A8", 3, 170),
    ("基底偏移", "#5EAAB4", 0, 690),
    # Col 6 (teal / sky blue)
    ("低频耦合", "#56A0C0", 2, 198),
    ("多态分叉", "#5096CA", 2, 510),
    ("窄带突变", "#4C8BCD", 2, 72),
    ("边缘弱波", "#4B7FC9", 3, 90),
    # Col 7 (blue / indigo)
    ("簇群扩散", "#4A72C2", 3, 1200),
    ("微尺振荡", "#4B64B9", 3, 184),
    ("周期畸变", "#4D55AE", 3, 490),
    ("稳态逸出", "#5148A3", 3, 155),
    # Col 8 (indigo / purple / magenta)
    ("广域脉冲", "#543B98", 3, 9100),
    ("热区聚集", "#613592", 3, 1150),
    ("级联波纹", "#733390", 1, 330),
    ("域缘杂波", "#8E3392", 3, 190),
]

NAME_TO_IDX = {item[0]: i for i, item in enumerate(EVENT_TYPES)}


def _resolve_colors() -> tuple[list[str], list[str], str, str, str]:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cust_env or cmap_env:
        base_pal = list(get_palette("auto")) if (pal_env or cust_env) else []
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
            cat_colors = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.05, 0.95, 32)]
            if len(base_pal) >= 4:
                trans_colors = [mcolors.to_hex(c) for c in base_pal[:4]]
            else:
                trans_colors = [mcolors.to_hex(cmap(v)) for v in [0.12, 0.88, 0.34, 0.62]]
        else:
            cmap_p = mcolors.LinearSegmentedColormap.from_list("nma_theme", base_pal, N=256)
            cat_colors = [mcolors.to_hex(cmap_p(v)) for v in np.linspace(0.02, 0.98, 32)]
            trans_colors = [
                mcolors.to_hex(base_pal[i % len(base_pal)]) for i in range(4)
            ]
        land_fc = "#E8EEF2"
        land_ec = "#B3BEC7"
        edge_col = "#1E293B"
    else:
        cat_colors = [item[1] for item in EVENT_TYPES]
        trans_colors = list(_DEFAULT_TRANS_COLORS)
        land_fc = "#EFEFEF"
        land_ec = "#BDBDBD"
        edge_col = "#1F1F1F"

    return cat_colors, trans_colors, land_fc, land_ec, edge_col


# ── 几何与地理采样工具 ────────────────────────────────────────────────────────
def _split_antimeridian(ring: np.ndarray) -> list[np.ndarray]:
    if len(ring) < 3:
        return []
    lons = ring[:, 0]
    jumps = np.where(np.abs(np.diff(lons)) > 180.0)[0]
    if len(jumps) == 0:
        return [ring]
    parts: list[np.ndarray] = []
    start = 0
    for j in jumps:
        seg = ring[start : j + 1]
        if len(seg) >= 3:
            parts.append(seg)
        start = j + 1
    tail = ring[start:]
    if len(tail) >= 3:
        parts.append(tail)
    return parts


def _country_paths(world: dict[str, list[np.ndarray]], iso: str) -> list[tuple[MplPath, np.ndarray]]:
    rings = world.get(iso, [])
    out: list[tuple[MplPath, np.ndarray]] = []
    for r in rings:
        arr = np.asarray(r, dtype=float)
        if arr.ndim != 2 or arr.shape[0] < 3:
            continue
        for seg in _split_antimeridian(arr):
            bbox = np.array([seg[:, 0].min(), seg[:, 0].max(), seg[:, 1].min(), seg[:, 1].max()])
            out.append((MplPath(seg), bbox))
    return out


def _sample_in_country(
    rng: np.random.Generator,
    paths: list[tuple[MplPath, np.ndarray]],
    n: int,
    lon_lim: tuple[float, float] | None = None,
    lat_lim: tuple[float, float] | None = None,
    centers: list[tuple[float, float, float, float, float]] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """在真实国家多边形内部采样 (lon, lat)，可选高斯枢纽偏置。
    centers 元素: (clon, clat, slon, slat, weight)
    """
    if not paths or n <= 0:
        return np.empty(0), np.empty(0)

    # 全局边界框（与可选裁剪求交）
    all_bb = np.array([bb for _, bb in paths])
    g_x0 = float(all_bb[:, 0].min())
    g_x1 = float(all_bb[:, 1].max())
    g_y0 = float(all_bb[:, 2].min())
    g_y1 = float(all_bb[:, 3].max())
    if lon_lim is not None:
        g_x0 = max(g_x0, lon_lim[0])
        g_x1 = min(g_x1, lon_lim[1])
    if lat_lim is not None:
        g_y0 = max(g_y0, lat_lim[0])
        g_y1 = min(g_y1, lat_lim[1])
    if g_x1 <= g_x0 or g_y1 <= g_y0:
        return np.empty(0), np.empty(0)

    if centers is not None:
        ws = np.array([c[4] for c in centers], dtype=float)
        ws /= ws.sum()
    else:
        ws = None

    got_lon: list[np.ndarray] = []
    got_lat: list[np.ndarray] = []
    total = 0
    for _ in range(18):
        need = n - total
        if need <= 0:
            break
        batch = max(need * 6, 80)
        if centers is not None and ws is not None:
            ci = rng.choice(len(centers), size=batch, p=ws)
            xs = np.array([centers[k][0] for k in ci]) + rng.normal(0.0, [centers[k][2] for k in ci])
            ys = np.array([centers[k][1] for k in ci]) + rng.normal(0.0, [centers[k][3] for k in ci])
            keep_b = (xs >= g_x0) & (xs <= g_x1) & (ys >= g_y0) & (ys <= g_y1)
            xs, ys = xs[keep_b], ys[keep_b]
        else:
            xs = rng.uniform(g_x0, g_x1, size=batch)
            ys = rng.uniform(g_y0, g_y1, size=batch)
        if len(xs) == 0:
            continue
        pts = np.column_stack([xs, ys])
        inside = np.zeros(len(xs), dtype=bool)
        for p, bb in paths:
            cand = (xs >= bb[0]) & (xs <= bb[1]) & (ys >= bb[2]) & (ys <= bb[3]) & (~inside)
            if np.any(cand):
                inside[cand] = p.contains_points(pts[cand])
        if np.any(inside):
            ix, iy = xs[inside], ys[inside]
            take = min(need, len(ix))
            got_lon.append(ix[:take])
            got_lat.append(iy[:take])
            total += take

    if not got_lon:
        return np.empty(0), np.empty(0)
    return np.concatenate(got_lon), np.concatenate(got_lat)


def _generate_global_events(
    world: dict[str, list[np.ndarray]], seed: int = 20240494
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """按原图空间分布特征，在真实国家陆地与典型群岛位置合成高密事件点。"""
    rng = np.random.default_rng(seed)
    c_cache = {iso: _country_paths(world, iso) for iso in world}

    xs_all: list[np.ndarray] = []
    ys_all: list[np.ndarray] = []
    ids_all: list[np.ndarray] = []

    def add_pts(lons: np.ndarray, lats: np.ndarray, label: str) -> None:
        if len(lons) == 0:
            return
        idx = NAME_TO_IDX[label]
        xs_all.append(lons)
        ys_all.append(lats)
        ids_all.append(np.full(len(lons), idx, dtype=int))

    def add_country(
        iso: str,
        label: str,
        n: int,
        lon_lim: tuple[float, float] | None = None,
        lat_lim: tuple[float, float] | None = None,
        centers: list[tuple[float, float, float, float, float]] | None = None,
    ) -> None:
        if iso not in c_cache:
            return
        lx, ly = _sample_in_country(rng, c_cache[iso], n, lon_lim, lat_lim, centers)
        add_pts(lx, ly, label)

    def add_cluster(clon: float, clat: float, slon: float, slat: float, n: int, label: str) -> None:
        lx = rng.normal(clon, slon, size=n)
        ly = rng.normal(clat, slat, size=n)
        lx = np.clip(lx, -177.5, 177.5)
        ly = np.clip(ly, -55.0, 81.0)
        add_pts(lx, ly, label)

    # ── 北美洲：高密广域脉冲（紫）+ 东北部/五大湖边界漂移（绿）+ 离散尖峰（红橙）──
    add_country(
        "USA",
        "广域脉冲",
        2200,
        lon_lim=(-124.8, -66.9),
        lat_lim=(24.8, 49.0),
        centers=[
            (-89.0, 41.0, 9.5, 4.2, 0.28),   # 中西部
            (-78.5, 38.5, 5.8, 4.6, 0.25),   # 东岸/中大西洋
            (-98.0, 34.5, 8.2, 4.5, 0.16),   # 南中部/德州
            (-116.5, 37.5, 6.2, 4.5, 0.16),  # 西部/加州
            (-104.5, 42.5, 7.5, 4.2, 0.15),  # 平原/落基山
        ],
    )
    add_country(
        "USA",
        "广域脉冲",
        480,
        lon_lim=(-124.8, -66.9),
        lat_lim=(24.8, 49.0),
    )
    add_country(
        "USA",
        "边界漂移",
        760,
        lon_lim=(-124.8, -66.9),
        lat_lim=(34.0, 48.0),
        centers=[
            (-73.5, 41.8, 3.6, 2.2, 0.56),   # 东北新英格兰/纽约/宾州
            (-91.5, 45.2, 3.4, 1.8, 0.26),   # 明尼苏达/威斯康星
            (-79.0, 37.5, 2.8, 1.8, 0.12),   # 弗吉尼亚/马里兰
            (-122.8, 41.2, 1.5, 2.4, 0.06),  # 太平洋西北岸
        ],
    )
    add_country(
        "USA",
        "微尺振荡",
        45,
        lon_lim=(-96.0, -69.0),
        lat_lim=(40.0, 47.0),
        centers=[(-73.5, 42.5, 2.8, 1.6, 0.65), (-92.0, 45.5, 2.5, 1.2, 0.35)],
    )
    add_country(
        "USA",
        "离散尖峰",
        115,
        lon_lim=(-102.0, -75.0),
        lat_lim=(30.0, 41.0),
        centers=[(-85.0, 35.5, 6.2, 2.8, 0.72), (-95.0, 35.0, 4.5, 2.5, 0.28)],
    )
    add_country(
        "USA",
        "节点失稳",
        65,
        lon_lim=(-122.0, -98.0),
        lat_lim=(31.5, 48.0),
        centers=[(-109.5, 36.8, 5.2, 3.2, 0.65), (-118.5, 43.0, 3.5, 3.5, 0.35)],
    )
    add_country(
        "USA",
        "簇群扩散",
        42,
        lon_lim=(-122.5, -101.0),
        lat_lim=(32.0, 45.5),
    )
    add_country(
        "USA",
        "东翼跳变",
        38,
        lon_lim=(-88.0, -69.5),
        lat_lim=(26.0, 45.0),
    )
    add_country(
        "USA",
        "稳态逸出",
        42,
        lon_lim=(-118.0, -75.0),
        lat_lim=(28.0, 44.0),
    )
    add_country(
        "USA",
        "周期谐波",
        30,
        lon_lim=(-98.0, -79.5),
        lat_lim=(25.0, 32.0),
    )
    add_country(
        "USA",
        "边界漂移",
        24,
        lon_lim=(-162.0, -140.0),
        lat_lim=(58.0, 68.0),
    )
    add_country(
        "CAN",
        "广域脉冲",
        52,
        lon_lim=(-124.0, -63.0),
        lat_lim=(42.5, 55.0),
        centers=[(-113.5, 51.0, 5.5, 2.2, 0.38), (-79.5, 44.2, 4.5, 1.6, 0.42), (-98.0, 49.8, 4.0, 1.6, 0.20)],
    )
    add_country(
        "CAN",
        "边界漂移",
        28,
        lon_lim=(-126.0, -62.0),
        lat_lim=(43.0, 52.0),
        centers=[(-72.0, 45.6, 6.0, 1.4, 0.65), (-121.0, 49.4, 3.5, 1.2, 0.35)],
    )
    add_country(
        "CAN",
        "广域脉冲",
        8,
        lon_lim=(-139.0, -112.0),
        lat_lim=(58.0, 66.0),
    )

    # ── 墨西哥、中美洲与加勒比海 ──
    add_country(
        "MEX",
        "周期谐波",
        240,
        centers=[(-99.5, 19.5, 6.0, 2.6, 0.52), (-105.0, 24.0, 4.5, 3.2, 0.26), (-89.5, 19.8, 3.2, 2.0, 0.22)],
    )
    add_country("MEX", "快变共振", 55, centers=[(-96.0, 19.0, 5.5, 2.5, 1.0)])
    add_country("MEX", "瞬态过载", 35, centers=[(-95.0, 18.5, 4.5, 2.2, 1.0)])
    add_country("MEX", "级联波纹", 28, centers=[(-95.0, 18.5, 4.5, 2.2, 1.0)])
    add_country("MEX", "广域脉冲", 58, lat_lim=(22.0, 32.5))
    add_country("MEX", "局部滞后", 18)

    for iso, nd, nc in [
        ("GTM", 42, 12), ("HND", 38, 12), ("NIC", 36, 10),
        ("CRI", 42, 10), ("PAN", 36, 10), ("BLZ", 12, 4), ("SLV", 22, 6),
        ("CUB", 26, 8), ("HTI", 22, 8), ("DOM", 28, 10), ("PRI", 24, 8), ("JAM", 18, 6),
    ]:
        add_country(iso, "周期谐波", nd)
        add_country(iso, "快变共振", nc)
        add_country(iso, "级联波纹", max(3, nc // 2))
        add_country(iso, "瞬态过载", max(2, nc // 3))

    # ── 南美洲：阿根廷红簇 + 巴西东南/东北高密混合 + 安第斯带 ──
    add_country(
        "ARG",
        "南缘异常",
        245,
        lon_lim=(-66.5, -57.5),
        lat_lim=(-39.5, -30.5),
        centers=[(-61.2, -34.8, 1.6, 1.3, 0.72), (-60.0, -33.2, 1.8, 1.8, 0.28)],
    )
    add_country(
        "ARG",
        "瞬态过载",
        115,
        centers=[(-64.5, -27.5, 3.2, 3.5, 0.60), (-60.5, -32.5, 3.5, 3.2, 0.40)],
    )
    add_country("ARG", "节点失稳", 42, centers=[(-64.0, -30.0, 4.0, 6.0, 1.0)])
    add_country("ARG", "周期谐波", 68, lat_lim=(-34.0, -22.0))
    add_country("ARG", "局部滞后", 18, lat_lim=(-37.0, -24.0))

    add_country(
        "BRA",
        "周期谐波",
        380,
        centers=[
            (-45.5, -22.0, 4.2, 3.2, 0.36),
            (-38.5, -10.0, 3.5, 3.8, 0.30),
            (-49.0, -16.0, 4.8, 3.6, 0.18),
            (-59.5, -4.0, 6.2, 3.8, 0.16),
        ],
    )
    add_country(
        "BRA",
        "热区聚集",
        265,
        centers=[
            (-45.0, -21.5, 3.8, 2.8, 0.50),
            (-48.0, -16.0, 5.2, 4.0, 0.28),
            (-57.0, -5.0, 5.5, 3.8, 0.22),
        ],
    )
    add_country(
        "BRA",
        "离散尖峰",
        155,
        centers=[(-45.8, -22.5, 3.2, 2.4, 0.72), (-40.0, -14.5, 3.5, 3.2, 0.28)],
    )
    add_country(
        "BRA",
        "瞬态过载",
        175,
        centers=[(-44.0, -19.5, 5.2, 5.2, 0.52), (-52.0, -6.5, 7.5, 4.8, 0.48)],
    )
    add_country(
        "BRA",
        "南缘异常",
        110,
        centers=[(-46.5, -22.5, 2.8, 2.0, 0.65), (-39.5, -11.5, 3.2, 3.2, 0.35)],
    )
    add_country("BRA", "快变共振", 110, centers=[(-43.0, -19.0, 5.0, 5.5, 0.55), (-39.0, -9.5, 3.5, 3.0, 0.45)])
    add_country("BRA", "级联波纹", 68, centers=[(-41.5, -14.5, 5.2, 6.2, 1.0)])
    add_country("BRA", "慢变漂移", 32, centers=[(-56.0, -5.0, 6.5, 4.0, 1.0)])
    add_country("BRA", "边缘弱波", 22, centers=[(-53.0, -3.5, 5.5, 3.0, 1.0)])
    add_country("BRA", "广域脉冲", 58, centers=[(-47.0, -17.0, 6.0, 6.0, 1.0)])

    for iso, nd, nt, ny, npu in [
        ("COL", 95, 48, 30, 35), ("VEN", 78, 35, 22, 22), ("ECU", 48, 22, 12, 18),
        ("PER", 82, 38, 24, 24), ("BOL", 38, 42, 16, 12), ("PRY", 36, 26, 14, 10),
        ("URY", 8, 12, 4, 8), ("GUY", 18, 10, 8, 6), ("SUR", 16, 8, 6, 6),
        ("CHL", 6, 10, 0, 10),
    ]:
        add_country(iso, "周期谐波", nd)
        add_country(iso, "瞬态过载", nt)
        add_country(iso, "热区聚集", ny)
        add_country(iso, "广域脉冲", npu)
        if iso in ("COL", "VEN", "PER"):
            add_country(iso, "快变共振", 22)
            add_country(iso, "级联波纹", 14)

    # ── 欧洲、巴尔干、中东与中亚：标志性弧段跃迁（橙红弧）──
    arc_countries = [
        ("GRC", 38), ("BGR", 34), ("ROU", 30), ("SRB", 24), ("MKD", 14),
        ("ALB", 14), ("MNE", 8), ("BIH", 8), ("TUR", 145), ("GEO", 18),
        ("ARM", 16), ("AZE", 18), ("IRN", 95), ("AFG", 52), ("PAK", 68),
        ("UZB", 38), ("TJK", 22), ("KGZ", 16), ("TKM", 18), ("KAZ", 46),
        ("IRQ", 18), ("SYR", 10),
    ]
    for iso, n_arc in arc_countries:
        add_country(iso, "弧段跃迁", n_arc)
    add_country("CHN", "弧段跃迁", 52, lon_lim=(74.0, 96.0), lat_lim=(35.0, 48.0))
    add_country("RUS", "弧段跃迁", 42, lon_lim=(38.0, 62.0), lat_lim=(42.0, 56.0))
    add_country("IND", "弧段跃迁", 22, lon_lim=(68.0, 76.0), lat_lim=(20.0, 32.0))

    # 欧洲散点（边界漂移 + 广域脉冲 + 低频/离散）
    for iso, n_g, n_p in [
        ("FRA", 38, 16), ("DEU", 42, 10), ("GBR", 22, 6), ("ITA", 28, 30),
        ("ESP", 24, 18), ("PRT", 10, 6), ("POL", 24, 6), ("SWE", 22, 2),
        ("NOR", 12, 2), ("FIN", 14, 2), ("UKR", 20, 12), ("RUS", 48, 22),
        ("AUT", 14, 4), ("CHE", 10, 2), ("CZE", 14, 4), ("HUN", 14, 10),
        ("BLR", 10, 4), ("NLD", 10, 2),
    ]:
        add_country(iso, "边界漂移", n_g)
        add_country(iso, "广域脉冲", n_p)
    add_country("RUS", "沉积脉冲", 22, lon_lim=(30.0, 140.0), lat_lim=(46.0, 64.0))
    add_country("RUS", "微尺振荡", 14, lon_lim=(28.0, 138.0), lat_lim=(44.0, 62.0))

    # 中东（低频耦合青蓝 + 弧段跃迁）
    for iso, nm in [("SAU", 46), ("ARE", 14), ("OMN", 12), ("QAT", 8), ("JOR", 10), ("YEM", 14), ("IRQ", 8), ("IRN", 12)]:
        add_country(iso, "低频耦合", nm)
    add_country("SAU", "周期畸变", 12)
    add_country("YEM", "周期畸变", 14)

    # ── 非洲：西非紫/绿簇 + 中东非蓝青/紫簇 + 南非/马达加斯加橙簇 ──
    west_af = [
        ("SEN", 42, 10, 8), ("GMB", 10, 4, 4), ("GNB", 12, 4, 4), ("GIN", 24, 16, 12),
        ("SLE", 18, 28, 10), ("LBR", 14, 18, 8), ("CIV", 32, 16, 14), ("GHA", 26, 16, 14),
        ("TGO", 12, 8, 6), ("BEN", 14, 8, 6), ("NGA", 56, 36, 26), ("BFA", 16, 6, 8),
        ("MLI", 18, 6, 6), ("NER", 12, 4, 4), ("CMR", 24, 10, 12),
    ]
    for iso, npu, nla, nyg in west_af:
        add_country(iso, "广域脉冲", npu)
        add_country(iso, "回波扰动", nla)
        add_country(iso, "热区聚集", nyg)
        add_country(iso, "周期谐波", max(4, nyg // 2))
        if iso in ("GIN", "SLE", "LBR", "CIV"):
            add_country(iso, "强阻尼峰", 8)

    central_east_af = [
        ("GAB", 16, 14), ("COG", 22, 18), ("COD", 78, 56), ("CAF", 18, 12),
        ("UGA", 44, 30), ("RWA", 10, 6), ("BDI", 8, 6), ("KEN", 48, 26),
        ("TZA", 36, 22), ("ETH", 34, 14), ("SOM", 12, 6), ("SSD", 14, 8), ("SDN", 20, 8),
    ]
    for iso, nmp, ngn in central_east_af:
        add_country(iso, "多态分叉", nmp)
        add_country(iso, "周期畸变", ngn)
        add_country(iso, "偶发断层", max(2, ngn // 6))
        add_country(iso, "广域脉冲", max(8, ngn // 2))
        add_country(iso, "沉积脉冲", max(4, ngn // 5))
    add_country("COD", "季相振荡", 10)
    add_country("KEN", "快变共振", 18)
    add_country("TZA", "周期谐波", 20)

    for iso, nd, nr, npu in [
        ("ZAF", 24, 32, 34), ("MOZ", 26, 14, 16), ("ZWE", 12, 10, 10),
        ("BWA", 8, 6, 8), ("NAM", 6, 8, 8), ("ZMB", 10, 8, 10),
        ("MWI", 10, 6, 8), ("AGO", 16, 10, 12), ("MDG", 28, 18, 16),
    ]:
        add_country(iso, "周期谐波", nd)
        add_country(iso, "弧段跃迁", nr)
        add_country(iso, "广域脉冲", npu)
        if iso == "ZAF":
            add_country(iso, "周期畸变", 22)
        if iso == "MDG":
            add_country(iso, "簇群扩散", 24)
            add_country(iso, "快变共振", 12)

    for iso, n_p, n_a in [("MAR", 18, 8), ("DZA", 16, 8), ("TUN", 12, 6), ("LBY", 6, 4), ("EGY", 18, 12)]:
        add_country(iso, "广域脉冲", n_p, lat_lim=(23.0, 37.5))
        add_country(iso, "弧段跃迁", n_a, lat_lim=(24.0, 37.5))

    # ── 南亚（印度超高密橙/黄 + 北部/东部季相绿）──
    add_country(
        "IND",
        "周期谐波",
        380,
        centers=[
            (77.5, 22.5, 4.8, 5.2, 0.55),
            (76.5, 13.0, 3.2, 3.8, 0.25),
            (86.5, 23.0, 3.2, 3.2, 0.20),
        ],
    )
    add_country(
        "IND",
        "季相振荡",
        240,
        centers=[
            (82.5, 26.2, 4.2, 2.2, 0.58),
            (91.5, 26.2, 2.5, 1.5, 0.20),
            (79.5, 16.5, 3.0, 3.2, 0.22),
        ],
    )
    add_country("IND", "快变共振", 130, centers=[(77.5, 18.0, 4.5, 5.8, 1.0)])
    add_country("IND", "基底偏移", 42, centers=[(77.0, 14.5, 3.5, 4.5, 1.0)])
    add_country("IND", "跨区突波", 24)
    add_country("PAK", "周期谐波", 85, centers=[(71.5, 29.5, 3.2, 4.2, 1.0)])
    add_country("PAK", "快变共振", 24)
    add_country("BGD", "周期谐波", 55)
    add_country("BGD", "季相振荡", 32)
    add_country("NPL", "季相振荡", 36)
    add_country("NPL", "周期谐波", 18)
    add_country("LKA", "周期谐波", 38)
    add_country("LKA", "季相振荡", 14)

    # ── 东亚与东南亚（中国/日韩季相绿 + 东南亚橙/紫红域缘杂波）──
    add_country(
        "CHN",
        "季相振荡",
        215,
        lon_lim=(98.0, 123.0),
        lat_lim=(20.0, 44.0),
        centers=[
            (113.5, 29.5, 6.5, 5.8, 0.62),
            (106.5, 28.0, 4.2, 4.2, 0.22),
            (118.0, 36.5, 4.2, 3.5, 0.16),
        ],
    )
    add_country("CHN", "周期谐波", 95, lon_lim=(105.0, 121.0), lat_lim=(20.0, 26.5))
    add_country("CHN", "跨区突波", 58, lon_lim=(103.0, 122.0), lat_lim=(22.0, 43.0))
    add_country("CHN", "簇群扩散", 28, lon_lim=(92.0, 118.0), lat_lim=(26.0, 45.0))
    add_country("CHN", "边界漂移", 16, lon_lim=(116.0, 130.0), lat_lim=(40.0, 50.0))
    add_country("TWN", "周期谐波", 32)
    add_country("TWN", "季相振荡", 14)
    add_country("JPN", "季相振荡", 110, centers=[(137.0, 35.5, 3.5, 2.5, 0.72), (131.5, 32.8, 1.5, 1.6, 0.28)])
    add_country("JPN", "边界漂移", 24, centers=[(141.5, 42.5, 2.0, 2.2, 1.0)])
    add_country("KOR", "季相振荡", 48)
    add_country("KOR", "边界漂移", 10)
    add_country("PRK", "季相振荡", 14)

    for iso, nd, nj, nc, nm in [
        ("THA", 125, 45, 32, 32), ("VNM", 130, 52, 24, 30), ("LAO", 34, 16, 10, 8),
        ("KHM", 38, 18, 12, 10), ("MMR", 56, 26, 14, 12), ("MYS", 88, 14, 24, 18),
        ("IDN", 165, 24, 36, 26), ("PHL", 135, 26, 28, 18), ("BRN", 8, 2, 2, 2),
        ("PNG", 22, 6, 8, 4),
    ]:
        add_country(iso, "周期谐波", nd)
        add_country(iso, "季相振荡", nj)
        add_country(iso, "快变共振", nc)
        add_country(iso, "基底偏移", nm)
    # 婆罗洲与马来半岛标志性域缘杂波（紫红）
    add_country("MYS", "域缘杂波", 72, lon_lim=(109.0, 119.5), lat_lim=(0.8, 7.2))
    add_country("MYS", "域缘杂波", 26, lon_lim=(99.5, 104.5), lat_lim=(1.2, 6.8))
    add_country("IDN", "域缘杂波", 26, lon_lim=(108.5, 118.5), lat_lim=(-3.0, 4.0))
    add_country("PHL", "域缘杂波", 12, lon_lim=(117.0, 122.0), lat_lim=(7.0, 12.0))
    add_country("BGD", "窄带突变", 14)
    add_country("MYS", "窄带突变", 14, lon_lim=(100.0, 104.0), lat_lim=(1.5, 6.2))
    add_country("IND", "窄带突变", 12, lon_lim=(74.0, 77.5), lat_lim=(9.5, 14.5))

    # ── 澳大利亚（北缘与东岸稀疏绿/青/橙）──
    add_country(
        "AUS",
        "基底偏移",
        36,
        centers=[(131.5, -13.2, 2.5, 1.5, 0.55), (145.5, -17.5, 2.2, 2.5, 0.45)],
    )
    add_country("AUS", "周期谐波", 32, centers=[(146.5, -19.0, 2.8, 5.2, 0.72), (132.0, -13.5, 2.0, 1.4, 0.28)])
    add_country("AUS", "季相振荡", 14, centers=[(145.0, -17.5, 3.0, 4.5, 1.0)])
    add_country("AUS", "孤立奇点", 8, centers=[(151.0, -26.5, 2.2, 3.2, 1.0)])

    # ── 太平洋与印度洋典型群岛离散点 ──
    islands = [
        (-157.5, 20.8, 0.9, 0.6, 12, "周期谐波"),   # 夏威夷群岛
        (-149.5, -17.5, 1.6, 0.8, 10, "周期谐波"),  # 法属波利尼西亚
        (-171.8, -13.9, 1.2, 0.7, 8, "周期谐波"),   # 萨摩亚
        (178.0, -18.0, 1.1, 0.8, 10, "周期谐波"),   # 斐济
        (166.5, -21.5, 0.9, 0.7, 7, "周期谐波"),    # 新喀里多尼亚
        (167.0, -16.0, 0.8, 1.1, 7, "周期谐波"),    # 瓦努阿图
        (144.8, 13.5, 0.8, 0.9, 6, "周期谐波"),     # 关岛/马里亚纳
        (158.0, 6.9, 2.2, 0.9, 6, "周期谐波"),      # 密克罗尼西亚
        (171.0, 7.2, 1.2, 1.0, 5, "周期谐波"),      # 马绍尔群岛
        (-175.0, -21.1, 0.8, 0.6, 5, "快变共振"),   # 汤加
        (159.9, -9.4, 1.4, 0.8, 6, "周期谐波"),     # 所罗门群岛
        (55.5, -21.1, 0.5, 0.4, 8, "快变共振"),     # 留尼汪
        (57.5, -20.2, 0.5, 0.4, 6, "周期谐波"),     # 毛里求斯
        (73.5, 3.2, 0.5, 1.5, 5, "周期谐波"),       # 马尔代夫
    ]
    for clon, clat, slon, slat, cnt, lbl in islands:
        add_cluster(clon, clat, slon, slat, cnt, lbl)

    lons_all = np.concatenate(xs_all)
    lats_all = np.concatenate(ys_all)
    cids_all = np.concatenate(ids_all)

    # 随机打乱绘制顺序，避免单一色层完全遮盖混合簇
    order = rng.permutation(len(lons_all))
    return lons_all[order], lats_all[order], cids_all[order]


# ── 面板 b 年度堆叠时序数据 (1950–2020) ───────────────────────────────────────
def _timeseries_data() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    years = np.arange(1950, 2021, dtype=int)
    # 与原图 1950–2020 堆叠轮廓 1:1 对应的节点数据
    # (year, 环境驱动_蓝, 介质传播_黄, 跨源耦合_紫, 跨源+介质_绿)
    knots = [
        (1950, 0, 0, 0, 2),
        (1955, 0, 0, 2, 4),
        (1960, 0, 0, 2, 6),
        (1964, 0, 0, 4, 18),
        (1966, 0, 0, 6, 30),
        (1967, 0, 0, 8, 55),
        (1968, 0, 0, 8, 240),
        (1969, 0, 0, 8, 232),
        (1970, 0, 0, 10, 260),
        (1971, 0, 0, 10, 130),
        (1972, 0, 0, 8, 28),
        (1973, 0, 0, 12, 48),
        (1974, 0, 0, 12, 42),
        (1975, 0, 0, 16, 62),
        (1976, 0, 0, 18, 30),
        (1977, 0, 0, 20, 42),
        (1978, 0, 5, 22, 46),
        (1979, 0, 4, 24, 38),
        (1980, 0, 8, 25, 45),
        (1981, 0, 6, 20, 32),
        (1982, 0, 8, 26, 40),
        (1983, 0, 12, 24, 38),
        (1984, 0, 18, 22, 42),
        (1985, 0, 32, 24, 48),
        (1986, 0, 68, 22, 46),
        (1987, 0, 96, 24, 65),
        (1988, 0, 62, 18, 32),
        (1989, 0, 54, 18, 42),
        (1990, 2, 126, 24, 68),
        (1991, 2, 92, 20, 52),
        (1992, 2, 74, 18, 46),
        (1993, 4, 96, 22, 54),
        (1994, 6, 178, 28, 125),
        (1995, 8, 215, 32, 210),
        (1996, 10, 275, 36, 365),
        (1997, 8, 308, 34, 205),
        (1998, 10, 345, 38, 195),
        (1999, 10, 298, 42, 205),
        (2000, 12, 315, 68, 968),
        (2001, 14, 575, 132, 905),
        (2002, 18, 392, 125, 1735),
        (2003, 20, 425, 135, 2365),
        (2004, 18, 220, 118, 1865),
        (2005, 22, 550, 210, 1850),
        (2006, 26, 355, 240, 2970),
        (2007, 22, 365, 145, 2050),
        (2008, 24, 575, 170, 1855),
        (2009, 26, 560, 165, 1735),
        (2010, 30, 950, 165, 1680),
        (2011, 28, 570, 172, 1610),
        (2012, 32, 730, 175, 2350),
        (2013, 36, 1150, 195, 2080),
        (2014, 38, 1210, 220, 1755),
        (2015, 32, 535, 220, 1865),
        (2016, 24, 58, 205, 1900),
        (2017, 22, 28, 330, 1975),
        (2018, 20, 16, 245, 2080),
        (2019, 14, 10, 260, 1765),
        (2020, 6, 4, 62, 480),
    ]
    ky = np.array([k[0] for k in knots], dtype=float)
    env = np.interp(years, ky, [k[1] for k in knots])
    vec = np.interp(years, ky, [k[2] for k in knots])
    zoo = np.interp(years, ky, [k[3] for k in knots])
    zv = np.interp(years, ky, [k[4] for k in knots])
    return years, env, vec, zoo, zv


def build_figure(out_png: Path) -> None:
    cat_colors, trans_colors, land_fc, land_ec, edge_col = _resolve_colors()
    world = load_world_lonlat()

    # 目标参考图尺寸 2168 x 2134 (AR = 1.0159)
    fig = plt.figure(figsize=(10.16, 10.00), facecolor="#FFFFFF")

    # ── 面板 a：全球分布地图（Robinson 投影，去除南极）────────────────────────
    ax_map = fig.add_axes([0.004, 0.562, 0.992, 0.432], facecolor="#FFFFFF")
    for iso, rings in world.items():
        if iso in ("ATA", "ATF"):
            continue
        for r in rings:
            arr = np.asarray(r, dtype=float)
            if arr.ndim != 2 or arr.shape[0] < 3:
                continue
            for seg in _split_antimeridian(arr):
                lons = np.clip(seg[:, 0], -180.0, 180.0)
                lats = np.clip(seg[:, 1], -56.0, 84.5)
                px, py = project_robinson(lons, lats)
                poly = mpatches.Polygon(
                    np.column_stack([px, py]),
                    closed=True,
                    facecolor=land_fc,
                    edgecolor=land_ec,
                    linewidth=0.38,
                    zorder=1,
                )
                ax_map.add_patch(poly)

    # 散点层
    ev_lons, ev_lats, ev_cids = _generate_global_events(world)
    ev_x, ev_y = project_robinson(ev_lons, ev_lats)
    ev_colors = np.array(cat_colors, dtype=object)[ev_cids]
    ax_map.scatter(
        ev_x,
        ev_y,
        s=1.7,
        c=ev_colors,
        alpha=0.88,
        linewidths=0.0,
        rasterized=True,
        zorder=3,
    )

    x_min, _ = project_robinson(np.array([-176.0]), np.array([0.0]))
    x_max, _ = project_robinson(np.array([180.0]), np.array([0.0]))
    _, y_min = project_robinson(np.array([0.0]), np.array([-56.0]))
    _, y_max = project_robinson(np.array([0.0]), np.array([84.5]))
    ax_map.set_xlim(float(x_min[0]) - 0.02, float(x_max[0]) + 0.02)
    ax_map.set_ylim(float(y_min[0]) - 0.015, float(y_max[0]) + 0.015)
    ax_map.set_aspect("equal", adjustable="box")
    ax_map.axis("off")

    # ── 中部 8 × 4 分类图例条 ────────────────────────────────────────────────
    ax_leg = fig.add_axes([0.030, 0.456, 0.940, 0.098], facecolor="#FFFFFF")
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    n_cols, n_rows = 8, 4
    xs_col = np.linspace(0.028, 0.902, n_cols)
    ys_row = [0.84, 0.59, 0.34, 0.09]
    for ci in range(n_cols):
        for ri in range(n_rows):
            idx = ci * n_rows + ri
            label = EVENT_TYPES[idx][0]
            col = cat_colors[idx]
            ax_leg.scatter(
                [xs_col[ci]],
                [ys_row[ri]],
                s=112,
                color=col,
                edgecolors="none",
                clip_on=False,
                zorder=3,
            )
            ax_leg.text(
                xs_col[ci] + 0.017,
                ys_row[ri],
                label,
                ha="left",
                va="center",
                fontsize=8.3,
                color="#1F1F1F",
            )

    # ── 面板 b：年度异常事件堆叠面积图 ───────────────────────────────────────
    ax_b = fig.add_axes([0.072, 0.056, 0.376, 0.372], facecolor="#FFFFFF")
    years, env, vec, zoo, zv = _timeseries_data()
    # 自下而上: 跨源+介质(绿) -> 跨源耦合(紫) -> 介质传播(黄) -> 环境驱动(蓝)
    stack_vals = [zv, zoo, vec, env]
    stack_cols = [trans_colors[3], trans_colors[2], trans_colors[1], trans_colors[0]]
    ax_b.stackplot(
        years,
        *stack_vals,
        colors=stack_cols,
        edgecolor="#2B2B2B",
        linewidth=0.35,
        zorder=2,
    )
    total_y = zv + zoo + vec + env
    ax_b.plot(years, total_y, color="#1F1F1F", linewidth=0.65, zorder=3)

    ax_b.set_xlim(1946.5, 2021.0)
    ax_b.set_ylim(-40, 3820)
    ax_b.set_xticks([1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020])
    ax_b.set_yticks([0, 1000, 2000, 3000])
    ax_b.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_b.set_xlabel("年份", fontsize=9.8, labelpad=6, color="#1A1A1A")
    ax_b.set_ylabel("异常事件数量", fontsize=9.8, labelpad=6, color="#1A1A1A")
    ax_b.tick_params(axis="both", labelsize=8.6, length=3.5, width=0.75, color=edge_col, colors="#1F1F1F")
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.75)
    ax_b.spines["bottom"].set_linewidth(0.75)
    ax_b.spines["left"].set_color(edge_col)
    ax_b.spines["bottom"].set_color(edge_col)

    # 面板 b 内部图例（自上而下: 环境驱动, 介质传播, 跨源耦合, 跨源+介质）
    leg_handles = [
        mpatches.Patch(facecolor=trans_colors[i], edgecolor="none", label=_TRANS_LABELS[i])
        for i in range(4)
    ]
    leg_b = ax_b.legend(
        handles=leg_handles,
        title="传播方式",
        loc="upper left",
        bbox_to_anchor=(0.015, 0.965),
        frameon=False,
        fontsize=8.6,
        title_fontsize=9.1,
        handlelength=1.45,
        handleheight=1.25,
        handletextpad=0.65,
        labelspacing=0.65,
        borderaxespad=0.2,
    )
    leg_b._legend_box.align = "left"

    # ── 面板 c：32 类异常事件总数对数棒棒糖图 ────────────────────────────────
    ax_c = fig.add_axes([0.618, 0.056, 0.362, 0.372], facecolor="#FFFFFF")
    sorted_items = sorted(EVENT_TYPES, key=lambda t: t[3])  # 升序 → 顶部最大
    y_pos = np.arange(len(sorted_items))
    counts = np.array([t[3] for t in sorted_items], dtype=float)
    labels_c = [t[0] for t in sorted_items]
    cols_c = [trans_colors[t[2]] for t in sorted_items]

    x_base = 7.5
    for yp, cnt, tc in zip(y_pos, counts, cols_c):
        ax_c.plot([x_base, cnt], [yp, yp], color=tc, linewidth=1.35, zorder=2)
    ax_c.scatter(
        counts,
        y_pos,
        s=34,
        marker="D",
        c=cols_c,
        edgecolors="#222222",
        linewidths=0.55,
        zorder=4,
    )

    ax_c.set_xscale("log")
    ax_c.set_xlim(x_base, 26000)
    ax_c.set_ylim(-0.85, len(sorted_items) - 0.15)
    ax_c.set_xticks([10, 100, 1000, 10000])
    ax_c.set_xticklabels(["10", "100", "1,000", "10,000"])
    ax_c.xaxis.set_minor_locator(mticker.NullLocator())
    ax_c.set_yticks(y_pos)
    ax_c.set_yticklabels(labels_c, fontsize=7.0, color="#1F1F1F")
    ax_c.set_xlabel("异常事件总数", fontsize=9.8, labelpad=6, color="#1A1A1A")
    ax_c.set_ylabel("事件类型", fontsize=9.8, labelpad=8, color="#1A1A1A")
    ax_c.tick_params(axis="x", labelsize=8.6, length=3.5, width=0.75, color=edge_col, colors="#1F1F1F")
    ax_c.tick_params(axis="y", length=3.0, width=0.65, color=edge_col, pad=4.0)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.75)
    ax_c.spines["bottom"].set_linewidth(0.75)
    ax_c.spines["left"].set_color(edge_col)
    ax_c.spines["bottom"].set_color(edge_col)

    # ── 子图标签 a / b / c ───────────────────────────────────────────────────
    fig.text(0.010, 0.985, "a", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.010, 0.440, "b", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.510, 0.440, "c", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
