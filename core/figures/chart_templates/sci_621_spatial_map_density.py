# -*- coding: utf-8 -*-
"""1:1 replication of d00621 (Nature Water Fig. 1):
Global hydrological trend maps with IPCC-style region outlines, inset pie charts,
shared diverging colorbar, and lower multi-series trend plots with uncertainty bands.
Fully standalone pure-code matplotlib script (Chinese-localized & domain-desensitized).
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
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.path as mpath
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d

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


# ---------------------------------------------------------------------------
# IPCC AR6-inspired simplified continental reference region polygons (lon, lat)
# ---------------------------------------------------------------------------
def _region_polygons() -> list[list[tuple[float, float]]]:
    return [
        # North America
        [(-168, 52), (-168, 72), (-132, 72), (-132, 60), (-141, 56), (-168, 52)],
        [(-132, 60), (-132, 72), (-102, 72), (-96, 62), (-106, 56), (-125, 56), (-132, 60)],
        [(-102, 72), (-52, 72), (-52, 50), (-78, 50), (-96, 62), (-102, 72)],
        [(-132, 60), (-125, 56), (-106, 56), (-106, 33), (-118, 33), (-127, 47), (-132, 60)],
        [(-106, 56), (-88, 56), (-88, 33), (-106, 33), (-106, 56)],
        [(-88, 50), (-52, 50), (-64, 38), (-78, 25), (-88, 33), (-88, 50)],
        [(-118, 33), (-106, 33), (-96, 20), (-108, 18), (-118, 33)],
        [(-106, 33), (-88, 33), (-82, 20), (-96, 20), (-106, 33)],
        [(-96, 20), (-82, 20), (-77, 8), (-88, 8), (-96, 20)],
        [(-85, 27), (-60, 27), (-60, 12), (-82, 12), (-85, 27)],
        # Greenland edge
        [(-74, 83), (-12, 83), (-18, 59), (-52, 59), (-74, 83)],
        # South America
        [(-82, 12), (-68, 12), (-68, -6), (-82, -6), (-82, 12)],
        [(-68, 12), (-50, 12), (-50, -5), (-68, -5), (-68, 12)],
        [(-50, 2), (-33, 2), (-33, -18), (-48, -18), (-50, 2)],
        [(-70, -5), (-48, -5), (-48, -22), (-68, -22), (-70, -5)],
        [(-82, -6), (-68, -6), (-68, -36), (-76, -36), (-82, -6)],
        [(-68, -22), (-46, -22), (-54, -40), (-68, -36), (-68, -22)],
        [(-76, -36), (-64, -36), (-65, -56), (-76, -56), (-76, -36)],
        # Europe
        [(-12, 72), (38, 72), (38, 56), (6, 54), (-12, 58), (-12, 72)],
        [(-12, 58), (6, 54), (16, 44), (-10, 44), (-12, 58)],
        [(16, 56), (44, 56), (44, 44), (16, 44), (16, 56)],
        [(-10, 44), (42, 44), (42, 31), (-10, 31), (-10, 44)],
        # Africa
        [(-18, 31), (12, 31), (12, 16), (-18, 16), (-18, 31)],
        [(12, 31), (36, 31), (36, 16), (12, 16), (12, 31)],
        [(-18, 16), (12, 16), (12, 4), (-18, 4), (-18, 16)],
        [(12, 16), (34, 16), (34, -8), (12, -8), (12, 16)],
        [(34, 16), (52, 16), (52, 2), (34, 2), (34, 16)],
        [(34, 2), (50, 2), (50, -14), (34, -14), (34, 2)],
        [(10, -8), (28, -8), (28, -25), (10, -25), (10, -8)],
        [(28, -8), (42, -8), (42, -25), (28, -25), (28, -8)],
        [(14, -25), (34, -25), (34, -36), (14, -36), (14, -25)],
        [(43, -12), (51, -12), (51, -26), (43, -26), (43, -12)],
        # Asia
        [(38, 72), (82, 72), (82, 54), (38, 54), (38, 72)],
        [(82, 72), (128, 72), (128, 54), (82, 54), (82, 72)],
        [(128, 72), (179, 72), (179, 50), (128, 50), (128, 72)],
        [(36, 31), (62, 31), (62, 12), (36, 12), (36, 31)],
        [(44, 54), (72, 54), (72, 35), (44, 35), (44, 54)],
        [(72, 54), (108, 54), (108, 37), (72, 37), (72, 54)],
        [(72, 37), (104, 37), (104, 26), (72, 26), (72, 37)],
        [(104, 50), (146, 50), (146, 20), (104, 20), (104, 50)],
        [(62, 35), (96, 35), (96, 6), (62, 6), (62, 35)],
        [(96, 26), (132, 26), (132, -8), (96, -8), (96, 26)],
        # Australia & NZ
        [(112, -10), (146, -10), (146, -21), (112, -21), (112, -10)],
        [(112, -21), (140, -21), (140, -32), (112, -32), (112, -21)],
        [(140, -21), (155, -21), (155, -39), (140, -39), (140, -21)],
        [(114, -32), (140, -32), (140, -40), (114, -40), (114, -32)],
        [(165, -33), (179, -33), (179, -48), (165, -48), (165, -33)],
    ]


def _split_dateline(arr: np.ndarray) -> list[np.ndarray]:
    """Split a polygon ring wherever consecutive longitudes jump across +-180."""
    if len(arr) < 2:
        return []
    jumps = np.where(np.abs(np.diff(arr[:, 0])) > 180.0)[0] + 1
    if len(jumps) == 0:
        return [arr]
    return [seg for seg in np.split(arr, jumps) if len(seg) >= 2]


def _build_land_paths(world: dict[str, list[np.ndarray]]) -> list[tuple[np.ndarray, mpath.Path]]:
    """Precompute (bbox, Path) tuples for fast land-masking of scatter points."""
    out: list[tuple[np.ndarray, mpath.Path]] = []
    for iso, polys in world.items():
        if iso == "ATA":
            continue
        for p in polys:
            if len(p) < 4 or np.ptp(p[:, 0]) > 180.0:
                continue
            bbox = np.array([p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()])
            if bbox[3] < -57.0:
                continue
            out.append((bbox, mpath.Path(p)))
    return out


def _filter_on_land(
    lons: np.ndarray,
    lats: np.ndarray,
    land_paths: list[tuple[np.ndarray, mpath.Path]],
) -> np.ndarray:
    pts = np.column_stack([lons, lats])
    mask = np.zeros(len(pts), dtype=bool)
    for bbox, path in land_paths:
        cand = np.where(
            (~mask)
            & (lons >= bbox[0])
            & (lons <= bbox[2])
            & (lats >= bbox[1])
            & (lats <= bbox[3])
        )[0]
        if cand.size:
            mask[cand] = path.contains_points(pts[cand])
    return mask


def _sample_station_points(
    rng: np.random.Generator,
    land_paths: list[tuple[np.ndarray, mpath.Path]],
) -> tuple[np.ndarray, np.ndarray]:
    """Generate realistic global hydrological station/basin coordinates strictly on land."""
    # (lon_mu, lat_mu, lon_sd, lat_sd, count)
    hubs = [
        # North America (dense)
        (-114.0, 46.0, 9.0, 6.0, 220),
        (-97.0, 42.0, 10.5, 6.5, 310),
        (-82.0, 40.0, 7.5, 5.5, 220),
        (-105.0, 27.0, 6.0, 5.0, 120),
        (-102.0, 55.0, 12.0, 4.5, 130),
        (-148.0, 64.0, 7.0, 3.0, 55),
        (-88.0, 15.0, 5.0, 3.0, 35),
        # Europe (very dense)
        (8.0, 49.0, 8.5, 4.5, 280),
        (18.0, 53.0, 8.5, 4.5, 180),
        (15.0, 62.0, 7.5, 4.5, 110),
        (-2.5, 41.5, 5.0, 3.0, 90),
        (26.0, 47.0, 7.0, 4.0, 95),
        (-2.0, 54.0, 3.0, 2.5, 60),
        # South America
        (-46.0, -14.0, 6.5, 6.0, 195),
        (-52.0, -25.0, 6.0, 6.0, 155),
        (-61.0, -11.0, 6.5, 6.5, 120),
        (-70.0, -29.0, 4.0, 9.5, 95),
        (-72.0, 3.0, 5.0, 5.0, 70),
        (-69.0, -45.0, 3.0, 5.5, 40),
        # Africa
        (-2.0, 10.5, 7.5, 3.5, 95),
        (22.0, 2.0, 8.0, 6.5, 100),
        (37.0, 6.0, 4.5, 5.5, 65),
        (26.0, -24.0, 5.5, 5.5, 105),
        (35.0, -16.0, 4.0, 4.5, 50),
        (46.5, -19.5, 1.8, 3.5, 28),
        (2.0, 33.0, 6.5, 2.5, 35),
        # Asia
        (60.0, 54.0, 14.0, 5.5, 130),
        (98.0, 55.0, 16.0, 5.0, 130),
        (135.0, 58.0, 14.0, 5.0, 85),
        (78.0, 22.0, 6.5, 6.0, 130),
        (102.0, 16.0, 6.5, 5.5, 100),
        (114.0, 32.0, 8.5, 6.5, 135),
        (115.0, -1.5, 9.5, 4.0, 65),
        (136.0, 37.0, 3.0, 3.0, 45),
        (70.0, 44.0, 8.5, 4.5, 75),
        (42.0, 39.0, 5.5, 2.5, 45),
        # Australia & NZ
        (145.0, -33.0, 5.5, 4.5, 105),
        (120.0, -31.0, 4.0, 3.5, 45),
        (134.0, -17.0, 8.5, 4.0, 45),
        (145.0, -22.0, 4.5, 4.5, 50),
        (172.0, -42.0, 2.5, 3.5, 35),
    ]
    lons_list, lats_list = [], []
    for lon_mu, lat_mu, lon_sd, lat_sd, n in hubs:
        # oversample slightly before masking onto land
        m = int(n * 1.9)
        lo = rng.normal(lon_mu, lon_sd, m)
        la = rng.normal(lat_mu, lat_sd, m)
        valid = (lo > -178.0) & (lo < 178.0) & (la > -55.0) & (la < 74.0)
        lo, la = lo[valid], la[valid]
        on_land = _filter_on_land(lo, la, land_paths)
        lo, la = lo[on_land][:n], la[on_land][:n]
        lons_list.append(lo)
        lats_list.append(la)
    return np.concatenate(lons_list), np.concatenate(lats_list)


def _compute_spatial_trends(
    lons: np.ndarray,
    lats: np.ndarray,
    rng: np.random.Generator,
    kind: str,
) -> np.ndarray:
    """Create spatially coherent trend values calibrated to the reference pie proportions."""
    def blob(c_lon: float, c_lat: float, s_lon: float, s_lat: float, amp: float) -> np.ndarray:
        return amp * np.exp(-0.5 * (((lons - c_lon) / s_lon) ** 2 + ((lats - c_lat) / s_lat) ** 2))

    if kind == "ssi":
        raw = (
            blob(-105, 50, 22, 10, 0.026)     # Northern US / Canada wet
            + blob(-110, 31, 10, 7, -0.036)   # US SW / Mexico dry
            + blob(10, 58, 18, 8, 0.022)      # Northern Europe wet
            + blob(10, 44, 15, 6, -0.026)     # Southern/Central Europe dry
            + blob(-44, -14, 9, 9, -0.038)    # Eastern Brazil strongly dry
            + blob(-58, -16, 8, 7, 0.024)     # Central SA wet pockets
            + blob(10, 9, 20, 9, 0.024)       # West/Central Africa wet
            + blob(28, -24, 10, 8, -0.014)    # Southern Africa mixed
            + blob(92, 56, 26, 9, 0.021)      # Siberia wet
            + blob(102, 22, 12, 8, -0.020)    # SE Asia dry pocket
            + blob(147, -34, 7, 6, -0.028)    # SE Australia dry
            + blob(122, -30, 7, 5, 0.016)     # SW Australia wet
            + rng.normal(0.0, 0.013, len(lons))
        )
        # Quantile-align strictly to reference pie: < -0.02: 13%, [-0.02,0): 38%, [0,0.02]: 39%, > 0.02: 10%
        target_edges = [0.13, 0.51, 0.90]
    else:
        raw = (
            blob(-108, 32, 14, 9, -0.038)     # US SW / Mexico strongly dry
            + blob(-82, 43, 14, 8, 0.015)     # Eastern US slightly wet
            + blob(12, 48, 22, 9, -0.027)     # Europe broadly dry
            + blob(-47, -15, 13, 12, -0.032)  # Amazon / Eastern Brazil dry
            + blob(-66, -24, 7, 10, 0.014)    # Andes pockets
            + blob(24, 2, 14, 10, -0.025)     # Central Africa dry
            + blob(24, -26, 10, 8, -0.022)    # Southern Africa dry
            + blob(96, 48, 16, 10, -0.026)    # Central/East Asia dry
            + blob(82, 18, 10, 8, 0.018)      # India wet
            + blob(104, 14, 10, 8, 0.015)     # SE Asia wet
            + blob(146, -33, 9, 7, -0.028)    # SE Australia dry
            + blob(120, -30, 7, 6, 0.012)     # SW Australia
            + rng.normal(0.0, 0.012, len(lons))
        )
        # Quantile-align strictly to reference pie: < -0.02: 26%, [-0.02,0): 42%, [0,0.02]: 27%, > 0.02: 5%
        target_edges = [0.26, 0.68, 0.95]

    order = np.argsort(raw)
    n = len(raw)
    i1 = int(round(target_edges[0] * n))
    i2 = int(round(target_edges[1] * n))
    i3 = int(round(target_edges[2] * n))
    vals = np.empty(n, dtype=float)
    vals[order[:i1]] = np.linspace(-0.049, -0.0205, i1)
    vals[order[i1:i2]] = np.linspace(-0.0195, -0.0005, i2 - i1)
    vals[order[i2:i3]] = np.linspace(0.0005, 0.0195, i3 - i2)
    vals[order[i3:]] = np.linspace(0.0205, 0.049, n - i3)
    return vals


def _draw_pie_inset(
    fig: plt.Figure,
    rect: list[float],
    sizes: list[int],
    colors: list[str],
    leader_specs: dict[int, tuple[float, float, str]],
    inside_labels: dict[int, tuple[float, str]],
) -> None:
    """Draw a perfectly circular pie chart with crisp white borders and leader lines."""
    ax_p = fig.add_axes(rect)
    ax_p.set_facecolor("none")
    wedges, _ = ax_p.pie(
        sizes,
        colors=colors,
        startangle=90,
        counterclock=False,
        radius=0.88,
        wedgeprops={"edgecolor": "#FFFFFF", "linewidth": 0.95},
    )
    ax_p.set_aspect("equal")
    ax_p.set_xlim(-1.42, 1.50)
    ax_p.set_ylim(-1.26, 1.52)
    ax_p.axis("off")

    for idx, (r_frac, txt_color) in inside_labels.items():
        w = wedges[idx]
        ang = np.deg2rad(0.5 * (w.theta1 + w.theta2))
        x = r_frac * 0.86 * np.cos(ang)
        y = r_frac * 0.86 * np.sin(ang)
        ax_p.text(
            x,
            y,
            f"{sizes[idx]}%",
            ha="center",
            va="center",
            fontsize=8.3,
            color=txt_color,
            fontweight="normal",
        )

    for idx, (tx, ty, ha) in leader_specs.items():
        w = wedges[idx]
        ang = np.deg2rad(0.5 * (w.theta1 + w.theta2))
        x0 = 0.84 * np.cos(ang)
        y0 = 0.84 * np.sin(ang)
        ax_p.annotate(
            f"{sizes[idx]}%",
            xy=(x0, y0),
            xytext=(tx, ty),
            ha=ha,
            va="center",
            fontsize=8.6,
            color="#111111",
            arrowprops={
                "arrowstyle": "-",
                "color": "#222222",
                "lw": 0.72,
                "shrinkA": 2,
                "shrinkB": 0,
            },
        )


def _generate_time_series(
    t: np.ndarray,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[np.ndarray], list[np.ndarray], list[np.ndarray]]:
    """Synthesize realistic monthly hydrological series matching exact visual slopes & envelopes."""
    t0 = t - t.mean()

    # Panel b: SSI single series, slope = -0.002 yr^-1
    common_b = (
        0.13 * np.sin(2 * np.pi * (t - 1981.6) / 6.8)
        + 0.09 * np.sin(2 * np.pi * (t - 1982.3) / 3.4)
        + 0.08 * np.cos(2 * np.pi * (t - 1980.8) / 1.9)
    )
    noise_b = gaussian_filter1d(rng.normal(0.0, 0.34, len(t)), sigma=1.7)
    y_b = common_b + noise_b
    # Detrend then enforce exact slope = -0.002 yr^-1
    slope_cur = np.polyfit(t0, y_b, 1)[0]
    y_b = y_b - slope_cur * t0 - 0.002 * t0
    y_b = y_b - np.mean(y_b) + 0.005

    # Realistic jagged monthly spread band (IQR / ±1SD style)
    hw_b_hi = 0.68 + 0.16 * np.sin(2 * np.pi * (t - 1983.0) / 8.5) + np.abs(gaussian_filter1d(rng.normal(0.0, 0.19, len(t)), sigma=1.1))
    hw_b_lo = 0.66 + 0.14 * np.cos(2 * np.pi * (t - 1984.5) / 7.8) + np.abs(gaussian_filter1d(rng.normal(0.0, 0.19, len(t)), sigma=1.1))
    b_hi = np.clip(y_b + hw_b_hi, -1.55, 1.38)
    b_lo = np.clip(y_b - hw_b_lo, -1.30, 1.55)

    # Panel d: SPEI 4 correlated series, mean slope = -0.007 yr^-1
    macro_d = (
        0.15 * np.sin(2 * np.pi * (t - 1981.2) / 5.4)
        + 0.11 * np.cos(2 * np.pi * (t - 1982.5) / 2.9)
        + 0.08 * np.sin(2 * np.pi * (t - 1980.4) / 1.5)
    )
    shared_n = gaussian_filter1d(rng.normal(0.0, 0.31, len(t)), sigma=1.4)
    base_d = macro_d + shared_n
    slope_d = np.polyfit(t0, base_d, 1)[0]
    base_d = base_d - slope_d * t0 - 0.007 * t0
    base_d = base_d - np.mean(base_d) + 0.01

    offsets = [0.015, -0.010, -0.018, 0.012]
    d_lines, d_los, d_his = [], [], []
    for k in range(4):
        indiv = gaussian_filter1d(rng.normal(0.0, 0.11, len(t)), sigma=1.35)
        yk = base_d + offsets[k] + indiv
        # Keep exact visual slope close to -0.007
        sk = np.polyfit(t0, yk, 1)[0]
        yk = yk - sk * t0 - (0.007 + 0.0002 * (k - 1.5)) * t0
        # Spread envelope roughly ±0.8 to ±1.25 with realistic spikes
        sp_hi = 0.78 + 0.20 * np.sin(2 * np.pi * (t - 1981.5 - k * 0.4) / 4.2) + np.abs(gaussian_filter1d(rng.normal(0.0, 0.22, len(t)), sigma=0.9))
        sp_lo = 0.76 + 0.19 * np.cos(2 * np.pi * (t - 1982.1 + k * 0.3) / 4.5) + np.abs(gaussian_filter1d(rng.normal(0.0, 0.22, len(t)), sigma=0.9))
        d_lines.append(yk)
        d_his.append(np.clip(yk + sp_hi, -1.55, 1.52))
        d_los.append(np.clip(yk - sp_lo, -1.48, 1.55))

    return y_b, b_lo, b_hi, d_lines, d_los, d_his


def _blend_white(hex_color: str, alpha: float) -> str:
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = (1.0 - alpha) * np.ones(3) + alpha * rgb
    return mcolors.to_hex(mixed)


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Recolor hook check
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_recolor = bool(pal_env or custom_env)

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = plt.get_cmap("RdBu")

    if use_recolor:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]
        b_line_col = pal[0]
        b_band_col = _blend_white(pal[0], 0.34)
        d_line_cols = [pal[1], pal[2], pal[3], pal[4]]
        d_band_cols = [
            _blend_white(pal[1], 0.36),
            _blend_white(pal[2], 0.30),
            _blend_white(pal[3], 0.38),
            _blend_white(pal[4], 0.42),
        ]
        # Distinct pie wedge colors tied to active cmap
        pie_cols = [
            mcolors.to_hex(cmap(0.92)),
            mcolors.to_hex(cmap(0.12)),
            mcolors.to_hex(cmap(0.36)),
            mcolors.to_hex(cmap(0.68)),
        ]
        inside_txt_a = {2: (0.58, "#111111"), 3: (0.58, "#FFFFFF")}
        inside_txt_c = {1: (0.61, "#FFFFFF"), 2: (0.58, "#111111"), 3: (0.58, "#FFFFFF")}
        land_face = _blend_white(pal[2], 0.08)
    else:
        # Exact reference palette (Nature Water Fig. 1)
        b_line_col = "#067BB0"
        b_band_col = "#CBE3F0"
        d_line_cols = ["#F97E70", "#4D6F85", "#E6B91E", "#F28412"]
        d_band_cols = ["#E9BEB6", "#C8CFD8", "#ECD7A3", "#E0C49B"]
        pie_cols = ["#084594", "#A50F24", "#F6A683", "#92C5DE"]
        inside_txt_a = {2: (0.58, "#111111"), 3: (0.58, "#111111")}
        inside_txt_c = {1: (0.61, "#FFFFFF"), 2: (0.58, "#111111"), 3: (0.58, "#111111")}
        land_face = "#FFFFFF"

    rng = np.random.default_rng(20240621)
    world = load_world_lonlat()
    land_paths = _build_land_paths(world)
    reg_polys = _region_polygons()

    lons, lats = _sample_station_points(rng, land_paths)
    vals_ssi = _compute_spatial_trends(lons, lats, rng, "ssi")
    vals_spei = _compute_spatial_trends(lons, lats, rng, "spei")

    t = np.linspace(1981.3, 2020.0, 465)
    y_b, b_lo, b_hi, d_lines, d_los, d_his = _generate_time_series(t, rng)

    # Exact reference aspect ratio: 1505 / 1009 = 1.4916
    fig = plt.figure(figsize=(11.2, 7.5), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panels a & c: World maps with coastlines, region outlines & points
    # ------------------------------------------------------------------
    map_specs = [
        ("a", [0.056, 0.566, 0.422, 0.348], "径流指数趋势", vals_ssi, [10, 13, 38, 39], True),
        ("c", [0.556, 0.566, 0.422, 0.348], "干湿指数趋势", vals_spei, [5, 26, 42, 27], False),
    ]
    norm = mcolors.Normalize(vmin=-0.05, vmax=0.05)

    for tag, rect, title, vals, pie_sizes, is_a in map_specs:
        ax = fig.add_axes(rect)
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(-180, 180)
        ax.set_ylim(-56, 84)
        ax.set_aspect("auto")

        # Draw world countries / coastlines
        for iso, polys in world.items():
            if iso == "ATA":
                continue
            for p in polys:
                if len(p) < 3 or p[:, 1].max() < -57.0:
                    continue
                for seg in _split_dateline(p):
                    patch = mpatches.Polygon(
                        seg,
                        closed=True,
                        facecolor=land_face,
                        edgecolor="#6E6E6E",
                        linewidth=0.58,
                        zorder=1,
                    )
                    ax.add_patch(patch)

        # Draw IPCC AR6-inspired reference region outlines
        for poly in reg_polys:
            arr = np.asarray(poly, dtype=float)
            ax.plot(
                arr[:, 0],
                arr[:, 1],
                color="#8E8E8E",
                linewidth=0.80,
                solid_capstyle="round",
                zorder=3.0,
            )

        # Plot station/grid trend scatter (small squares/dots like reference)
        ax.scatter(
            lons,
            lats,
            c=vals,
            cmap=cmap,
            norm=norm,
            s=6.0,
            marker="s",
            edgecolors="none",
            alpha=0.95,
            zorder=2.4,
            rasterized=True,
        )

        # Axes ticks & styling
        ax.set_xticks([-180, -120, -60, 0, 60, 120, 180])
        ax.set_xticklabels(
            ["180°", "120° W", "60° W", "0°", "60° E", "120° E", "180°"],
            fontsize=8.8,
            color="#111111",
        )
        ax.set_yticks([-40, -20, 0, 20, 40, 60, 80])
        ax.set_yticklabels(
            ["40° S", "20° S", "0°", "20° N", "40° N", "60° N", "80° N"],
            fontsize=8.8,
            color="#111111",
        )
        ax.tick_params(axis="both", which="major", direction="out", length=2.8, width=0.65, pad=3.5, color="#333333")
        for spine in ax.spines.values():
            spine.set_color("#333333")
            spine.set_linewidth(0.75)

        ax.set_title(title, fontsize=12.0, color="#111111", pad=10)

        # Circular pie chart inset in bottom-left South Pacific
        pie_left = rect[0] + 0.025
        pie_bottom = rect[1] + 0.012
        pie_w = 0.094
        pie_h = pie_w * (11.2 / 7.5)
        if is_a:
            leaders = {
                0: (-0.20, 1.25, "center"),
                1: (1.06, 1.05, "left"),
            }
            inside = inside_txt_a
        else:
            leaders = {
                0: (-0.10, 1.26, "center"),
            }
            inside = inside_txt_c
        _draw_pie_inset(fig, [pie_left, pie_bottom, pie_w, pie_h], pie_sizes, pie_cols, leaders, inside)

    # ------------------------------------------------------------------
    # Shared horizontal colorbar centered below panels a & c
    # ------------------------------------------------------------------
    cax = fig.add_axes([0.228, 0.498, 0.576, 0.024])
    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_ticks([-0.04, -0.02, 0.0, 0.02, 0.04])
    cb.set_ticklabels([r"$-$0.04", r"$-$0.02", "0", "0.02", "0.04"])
    cb.ax.tick_params(labelsize=9.4, length=3.0, width=0.65, pad=3.5, color="#222222", direction="out")
    cb.outline.set_edgecolor("#222222")
    cb.outline.set_linewidth(0.75)
    cb.set_label("趋势（z 单位/年）", fontsize=10.6, labelpad=4, color="#111111")

    # ------------------------------------------------------------------
    # Panel b: Single time series with uncertainty band (SSI)
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.056, 0.145, 0.422, 0.256])
    ax_b.fill_between(t, b_lo, b_hi, color=b_band_col, alpha=0.88, linewidth=0, zorder=1)
    ax_b.axhline(0.0, color="#666666", linestyle="--", linewidth=0.90, zorder=2)
    ax_b.plot(t, y_b, color=b_line_col, linewidth=1.85, zorder=3)
    sb, ib = np.polyfit(t, y_b, 1)
    ax_b.plot([t[0], t[-1]], [sb * t[0] + ib, sb * t[-1] + ib], color="#111111", linestyle="--", linewidth=1.35, zorder=4)
    ax_b.text(
        2001.5,
        1.30,
        r"斜率 = $-$0.002 年$^{-1}$ ($P$ > 0.05)",
        ha="center",
        va="center",
        fontsize=10.8,
        color="#111111",
        zorder=5,
    )
    ax_b.set_xlim(1980, 2020)
    ax_b.set_ylim(-1.62, 1.66)
    ax_b.set_xticks([1980, 1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020])
    ax_b.set_yticks([-1, 0, 1])
    ax_b.set_xlabel("年份", fontsize=10.6, labelpad=6, color="#111111")
    ax_b.set_ylabel("径流指数", fontsize=10.6, labelpad=5, color="#111111")
    ax_b.tick_params(axis="both", which="major", direction="in", length=3.5, width=0.70, pad=4.5, labelsize=9.5, color="#222222")
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.75)
    ax_b.spines["bottom"].set_linewidth(0.75)
    ax_b.spines["left"].set_color("#222222")
    ax_b.spines["bottom"].set_color("#222222")

    # ------------------------------------------------------------------
    # Panel d: Multi-series time series with layered uncertainty bands (SPEI)
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([0.556, 0.145, 0.422, 0.256])
    labels_d = ["方案 C-G", "方案 C-H", "方案 M-G", "方案 M-H"]
    band_alphas = [0.42, 0.42, 0.50, 0.62]
    for k in range(4):
        ax_d.fill_between(
            t,
            d_los[k],
            d_his[k],
            color=d_band_cols[k],
            alpha=band_alphas[k],
            linewidth=0,
            zorder=1 + k * 0.1,
        )
    ax_d.axhline(0.0, color="#666666", linestyle="--", linewidth=0.90, zorder=2.2)
    for k in range(4):
        ax_d.plot(
            t,
            d_lines[k],
            color=d_line_cols[k],
            linewidth=1.65,
            label=labels_d[k],
            zorder=3.0 + k * 0.15,
        )
    mean_d = np.mean(d_lines, axis=0)
    sd, id_ = np.polyfit(t, mean_d, 1)
    ax_d.plot([t[0], t[-1]], [sd * t[0] + id_, sd * t[-1] + id_], color="#111111", linestyle="--", linewidth=1.35, zorder=4.5)
    ax_d.text(
        2001.5,
        1.30,
        r"斜率 = $-$0.007 年$^{-1}$ ($P$ < 0.01)",
        ha="center",
        va="center",
        fontsize=10.8,
        color="#111111",
        zorder=5,
    )
    ax_d.set_xlim(1980, 2020)
    ax_d.set_ylim(-1.62, 1.66)
    ax_d.set_xticks([1980, 1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020])
    ax_d.set_yticks([-1, 0, 1])
    ax_d.set_xlabel("年份", fontsize=10.6, labelpad=6, color="#111111")
    ax_d.set_ylabel("干湿指数", fontsize=10.6, labelpad=5, color="#111111")
    ax_d.tick_params(axis="both", which="major", direction="in", length=3.5, width=0.70, pad=4.5, labelsize=9.5, color="#222222")
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.75)
    ax_d.spines["bottom"].set_linewidth(0.75)
    ax_d.spines["left"].set_color("#222222")
    ax_d.spines["bottom"].set_color("#222222")

    # 2x2 legend centered neatly below x-axis label
    handles, labels = ax_d.get_legend_handles_labels()
    # Arrange row-major so C-G / M-G are on row 1 and C-H / M-H on row 2
    order = [0, 1, 2, 3]
    fig.legend(
        [handles[i] for i in order],
        [labels[i] for i in order],
        loc="lower center",
        bbox_to_anchor=(0.767, 0.008),
        ncol=2,
        frameon=False,
        fontsize=9.8,
        handlelength=1.45,
        handletextpad=0.6,
        columnspacing=2.2,
        labelspacing=0.45,
    )

    # ------------------------------------------------------------------
    # Bold lowercase panel tags (a, b, c, d)
    # ------------------------------------------------------------------
    fig.text(0.008, 0.962, "a", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.504, 0.962, "c", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.008, 0.415, "b", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.504, 0.415, "d", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
