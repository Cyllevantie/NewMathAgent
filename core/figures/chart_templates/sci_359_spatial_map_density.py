# -*- coding: utf-8 -*-
"""1:1 standalone matplotlib replication of template d00359 (Nat Sustain Fig. 1).
Sub-Saharan Africa restoration map, cumulative restored area curves, and stacked country shares.
All text localized to Chinese with zero external data file dependencies.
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
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon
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

# --- Inlined offline Natural Earth 110m world polygons (176 ISO-3 countries, 0.2 deg quantized) ---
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


def _resolve_colors() -> dict[str, str]:
    """Resolve default exact reference colors, switching cleanly on NMA_FIG_PALETTE / CMAP."""
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_palette:
        pal = get_palette("auto")
        # Ensure 3 strongly distinct colors for the 3 categories + neutral dark for Total
        c_nat = pal[2] if len(pal) > 2 else pal[0]
        c_act = pal[1] if len(pal) > 1 else pal[0]
        c_agr = pal[0]
        # Slightly lighten bubble edge if needed
        c_total = "#111111"
    else:
        c_nat = "#008A08"  # Natural regeneration (vivid green matching ref)
        c_act = "#4783B5"  # Active restoration (exact sampled steel blue)
        c_agr = "#EDAD0F"  # Agroforestry (exact sampled amber gold)
        c_total = "#0D0D0D"

    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        bg_no_data = mcolors.to_hex(cm(0.18))
        bg_active = mcolors.to_hex(cm(0.45))
        if not use_palette:
            c_nat = mcolors.to_hex(cm(0.82))
            c_act = mcolors.to_hex(cm(0.55))
            c_agr = mcolors.to_hex(cm(0.95))
    else:
        bg_no_data = "#F2F2F2"
        bg_active = "#DEDEDE"

    return {
        "nat": c_nat,
        "act": c_act,
        "agr": c_agr,
        "total": c_total,
        "bg_no_data": bg_no_data,
        "bg_active": bg_active,
        "bubble_edge": "#6D6D6D",
        "border": "#FFFFFF",
    }


def _build_bubble_data() -> list[tuple[float, float, float, str]]:
    """Curated Sub-Saharan Africa site bubbles: (lon, lat, area_Mha, kind)."""
    rng = np.random.default_rng(20250359)
    pts: list[tuple[float, float, float, str]] = []

    def add_cluster(
        lon0: float,
        lat0: float,
        sx: float,
        sy: float,
        n: int,
        size_range: tuple[float, float],
        kind: str,
        power: float = 1.6,
    ) -> None:
        for _ in range(n):
            u = rng.random() ** power
            sz = size_range[0] + u * (size_range[1] - size_range[0])
            lon = float(lon0 + rng.normal(0.0, sx))
            lat = float(lat0 + rng.normal(0.0, sy))
            pts.append((lon, lat, sz, kind))

    # --- Ethiopia & Eritrea (dense green central/west/south + dense blue east/north) ---
    add_cluster(37.4, 9.8, 1.4, 1.8, 52, (0.04, 0.24), "nat", 1.7)
    add_cluster(38.0, 7.6, 1.0, 1.2, 24, (0.04, 0.20), "nat", 1.6)
    add_cluster(39.0, 12.2, 0.9, 1.2, 24, (0.04, 0.18), "act", 1.7)
    add_cluster(41.2, 9.4, 1.0, 0.65, 20, (0.05, 0.22), "act", 1.5)
    add_cluster(37.8, 11.4, 0.7, 0.6, 6, (0.04, 0.15), "act", 1.5)
    add_cluster(38.2, 6.9, 0.8, 0.8, 10, (0.03, 0.11), "agr", 1.8)
    # Key larger Ethiopian highlands markers
    pts.extend([
        (36.7, 8.8, 0.34, "nat"),
        (38.2, 10.6, 0.30, "nat"),
        (39.3, 11.7, 0.26, "nat"),
        (37.8, 7.1, 0.36, "nat"),
        (38.8, 13.7, 0.28, "act"),
        (39.4, 13.2, 0.24, "act"),
        (41.1, 9.5, 0.26, "act"),
        (42.4, 9.1, 0.24, "act"),
        (38.3, 14.3, 0.20, "act"),
        (37.2, 13.5, 0.16, "act"),
    ])

    # --- Kenya / Uganda / Rwanda / Burundi / Tanzania (dense gold + green + blue) ---
    # Uganda / NW Kenya / Rwanda / Burundi agroforestry belt
    add_cluster(32.5, 1.2, 1.2, 1.5, 36, (0.05, 0.30), "agr", 1.5)
    add_cluster(30.4, -0.6, 0.75, 1.2, 22, (0.05, 0.24), "agr", 1.5)
    add_cluster(29.8, -1.6, 0.5, 0.75, 14, (0.04, 0.17), "act", 1.5)
    # Central/Western Kenya mixed belt
    add_cluster(36.5, 0.3, 0.9, 1.8, 30, (0.05, 0.28), "agr", 1.5)
    add_cluster(36.3, 0.0, 0.85, 1.5, 24, (0.05, 0.24), "act", 1.6)
    add_cluster(36.8, 1.5, 0.75, 1.0, 16, (0.05, 0.34), "nat", 1.4)
    # Prominent Kenya/Uganda/Tanzania circles
    pts.extend([
        (36.5, 1.7, 0.56, "nat"),
        (36.9, 0.9, 0.42, "nat"),
        (35.8, -0.5, 0.40, "act"),
        (37.5, -0.3, 0.38, "act"),
        (37.9, 0.4, 0.34, "act"),
        (33.2, 2.3, 0.40, "agr"),
        (32.7, 1.4, 0.44, "agr"),
        (31.8, 0.3, 0.36, "agr"),
        (34.6, 0.9, 0.30, "agr"),
        (37.0, -0.7, 0.36, "agr"),
        (37.6, -1.2, 0.32, "agr"),
        (34.2, -0.8, 0.28, "agr"),
        (35.4, -0.1, 0.26, "agr"),
        (31.3, -1.2, 0.24, "act"),
        (29.3, -2.5, 0.20, "act"),
        (29.0, -3.2, 0.16, "act"),
        (30.4, -4.9, 0.11, "agr"),
        # Coastal Kenya / NE Tanzania
        (38.9, -3.3, 0.18, "act"),
        (39.7, -3.0, 0.24, "act"),
        (39.3, -3.9, 0.16, "nat"),
        (38.4, -4.6, 0.22, "act"),
        (37.7, -3.5, 0.18, "act"),
        (38.9, -5.0, 0.12, "nat"),
        (39.5, -6.4, 0.12, "nat"),
        (39.0, -6.8, 0.10, "agr"),
        # Central-south Tanzania
        (36.8, -5.3, 0.18, "agr"),
        (36.6, -5.8, 0.15, "agr"),
        (36.9, -6.1, 0.17, "act"),
        (36.3, -6.4, 0.12, "agr"),
        (36.1, -6.9, 0.10, "nat"),
        (36.5, -7.8, 0.12, "nat"),
    ])

    # --- Cameroon (signature large blue circle + companions) ---
    pts.extend([
        (10.8, 5.8, 1.15, "act"),
        (10.2, 5.2, 0.42, "act"),
        (9.7, 5.4, 0.22, "nat"),
        (9.9, 6.2, 0.18, "nat"),
        (10.0, 4.4, 0.16, "nat"),
        (9.5, 4.0, 0.12, "agr"),
        (11.1, 4.9, 0.10, "agr"),
        (10.5, 4.0, 0.14, "act"),
    ])

    # --- Nigeria (NE edge marker matching reference) ---
    pts.append((13.9, 9.6, 0.15, "act"))

    # --- West Africa (Burkina Faso, Ghana, Togo, Benin, CI, Guinea, Mali, Senegal) ---
    pts.extend([
        # Burkina Faso green cluster
        (-1.8, 12.1, 0.18, "nat"),
        (-1.2, 12.6, 0.16, "nat"),
        (-0.8, 12.4, 0.14, "nat"),
        (-2.2, 11.7, 0.15, "nat"),
        (-0.9, 11.5, 0.18, "nat"),
        (-0.1, 11.1, 0.17, "nat"),
        (0.7, 11.2, 0.14, "nat"),
        (-0.2, 10.1, 0.12, "nat"),
        (-0.5, 9.5, 0.11, "nat"),
        (-0.1, 8.9, 0.13, "nat"),
        # Ghana & Togo (gold + blue)
        (0.4, 7.6, 0.14, "agr"),
        (-0.5, 7.1, 0.13, "act"),
        (0.7, 6.3, 0.11, "agr"),
        (1.6, 6.5, 0.12, "agr"),
        (-0.7, 6.1, 0.16, "agr"),
        (-1.4, 6.3, 0.10, "act"),
        (-1.7, 7.4, 0.11, "act"),
        (-1.9, 7.0, 0.09, "act"),
        (-0.8, 5.2, 0.11, "agr"),
        (-1.0, 5.0, 0.09, "act"),
        # Côte d'Ivoire
        (-4.5, 5.6, 0.14, "agr"),
        (-4.9, 6.4, 0.12, "act"),
        (-4.0, 5.4, 0.10, "agr"),
        (-3.5, 6.8, 0.08, "nat"),
        # Guinea
        (-13.8, 9.5, 0.12, "act"),
        (-13.0, 8.9, 0.11, "act"),
        (-14.2, 10.1, 0.09, "agr"),
        # Mali & Senegal
        (-9.1, 12.1, 0.13, "agr"),
        (-16.5, 14.1, 0.14, "agr"),
        # São Tomé and Príncipe
        (6.6, 0.1, 0.14, "agr"),
    ])

    # --- Congo / DRC border (small gold cluster) ---
    pts.extend([
        (15.3, -3.5, 0.14, "agr"),
        (15.6, -3.9, 0.12, "agr"),
        (15.8, -4.3, 0.10, "agr"),
    ])

    # --- Angola coast ---
    pts.append((13.3, -11.9, 0.10, "nat"))

    # --- Zambia & Malawi / Mozambique ---
    pts.extend([
        (28.9, -12.6, 0.13, "nat"),
        (28.3, -13.2, 0.11, "nat"),
        (33.1, -9.2, 0.12, "nat"),
        (34.2, -10.4, 0.11, "act"),
        (33.7, -11.0, 0.10, "act"),
        (33.6, -11.4, 0.12, "nat"),
    ])

    # --- Zimbabwe ---
    pts.extend([
        (30.0, -17.9, 0.13, "nat"),
        (30.6, -17.7, 0.12, "nat"),
        (30.3, -18.3, 0.11, "act"),
        (29.8, -18.8, 0.10, "nat"),
        (33.8, -17.1, 0.11, "act"),
        (33.5, -17.8, 0.12, "act"),
    ])

    # --- South Africa (eastern escarpment + southern Cape coast matching ref) ---
    pts.extend([
        (31.2, -25.1, 0.11, "act"),
        (30.7, -25.6, 0.12, "nat"),
        (28.3, -25.9, 0.13, "nat"),
        (30.3, -26.2, 0.10, "act"),
        (32.1, -26.7, 0.11, "act"),
        (25.2, -29.8, 0.12, "act"),
        (30.8, -29.7, 0.14, "nat"),
        (30.2, -31.1, 0.12, "act"),
        (25.8, -33.7, 0.13, "nat"),
        (23.2, -33.9, 0.12, "nat"),
        (20.6, -34.2, 0.11, "nat"),
        (19.6, -34.1, 0.10, "act"),
        (18.8, -33.8, 0.12, "act"),
        (18.5, -33.5, 0.10, "nat"),
        (26.7, -33.3, 0.11, "nat"),
        (27.2, -32.8, 0.10, "nat"),
    ])

    # --- Madagascar (shifted squarely inside coastline & ridge) ---
    pts.extend([
        (48.6, -13.6, 0.14, "act"),
        (48.9, -14.3, 0.13, "act"),
        (49.2, -15.0, 0.15, "act"),
        (49.3, -15.6, 0.12, "act"),
        (48.9, -16.1, 0.11, "act"),
        (46.7, -16.2, 0.14, "nat"),
        (47.4, -16.1, 0.12, "nat"),
        (47.1, -16.5, 0.13, "agr"),
        (47.8, -18.7, 0.12, "act"),
        (47.2, -19.2, 0.14, "agr"),
        (46.7, -19.7, 0.13, "agr"),
        (48.0, -20.8, 0.11, "agr"),
        (47.3, -22.0, 0.12, "act"),
        (46.4, -23.7, 0.11, "act"),
    ])

    # Sort descending by area so smaller dots render on top of larger ones (matching ref)
    pts.sort(key=lambda item: item[2], reverse=True)
    return pts


def _area_to_pts2(area_mha: float) -> float:
    """Convert restoration area (Mha) to scatter marker size (pt^2)."""
    return float(area_mha * 245.0)


def build_figure() -> plt.Figure:
    colors = _resolve_colors()
    world = load_world_lonlat()

    # Sub-Saharan Africa countries split into active (darker gray) vs baseline (lighter gray)
    active_iso = {
        "KEN", "ETH", "CMR", "COD", "ZWE", "UGA", "TZA", "ZAF", "BFA", "ZMB",
        "MDG", "GHA", "MWI", "COG", "RWA", "ERI", "AGO", "MOZ", "CIV", "GIN",
        "NGA", "SOM", "SOL", "BDI", "TGO", "MLI", "SEN",
    }
    baseline_iso = {
        "MRT", "NER", "TCD", "SDN", "SDS", "CAF", "GAB", "GNQ", "BEN",
        "LBR", "SLE", "GNB", "GMB", "NAM", "BWA", "LSO", "SWZ", "DJI",
    }

    # Exact aspect ratio 2170 / 1436 = 1.5111
    fig = plt.figure(figsize=(12.09, 8.00), facecolor="#FFFFFF")

    # Panel positions tuned so bbox_inches='tight' retains exact 1.51 aspect & zero overlap
    ax_map = fig.add_axes([0.036, 0.090, 0.535, 0.880])
    ax_line = fig.add_axes([0.620, 0.628, 0.362, 0.312])
    ax_bar = fig.add_axes([0.620, 0.200, 0.362, 0.295])

    # ================= PANEL a: Sub-Saharan Africa Map =================
    ax_map.set_facecolor("#FFFFFF")
    for iso in sorted(baseline_iso | active_iso):
        if iso not in world:
            continue
        fc = colors["bg_active"] if iso in active_iso else colors["bg_no_data"]
        ec = fc if iso == "SOL" else colors["border"]
        lw = 0.0 if iso == "SOL" else 0.85
        for coords in world[iso]:
            poly = Polygon(
                coords,
                closed=True,
                facecolor=fc,
                edgecolor=ec,
                linewidth=lw,
                zorder=1,
            )
            ax_map.add_patch(poly)
    # Re-stroke Somalia/Somaliland subtle outer edge cleanly (no seam inside)
    if "SOM" in world:
        for coords in world["SOM"]:
            ax_map.add_patch(
                Polygon(coords, closed=True, facecolor=colors["bg_active"], edgecolor=colors["border"], linewidth=0.85, zorder=1.1)
            )
    if "SOL" in world:
        for coords in world["SOL"]:
            ax_map.add_patch(
                Polygon(coords, closed=True, facecolor=colors["bg_active"], edgecolor=colors["bg_active"], linewidth=0.6, zorder=1.2)
            )

    bubbles = _build_bubble_data()
    kind_color = {"nat": colors["nat"], "act": colors["act"], "agr": colors["agr"]}
    lons = np.array([b[0] for b in bubbles])
    lats = np.array([b[1] for b in bubbles])
    sizes = np.array([_area_to_pts2(b[2]) for b in bubbles])
    fcolors = [kind_color[b[3]] for b in bubbles]
    ax_map.scatter(
        lons,
        lats,
        s=sizes,
        c=fcolors,
        alpha=0.80,
        edgecolors=colors["bubble_edge"],
        linewidths=0.55,
        zorder=3,
    )

    ax_map.set_xlim(-18.5, 52.5)
    ax_map.set_ylim(-37.0, 29.0)
    ax_map.set_aspect("equal")
    ax_map.set_xticks([0, 20, 40])
    ax_map.set_xticklabels(["0°", "20° E", "40° E"], fontsize=10.5, color="#1A1A1A")
    ax_map.set_yticks([-20, 0, 20])
    ax_map.set_yticklabels(["20° S", "0°", "20° N"], fontsize=10.5, color="#1A1A1A")
    ax_map.tick_params(axis="both", direction="out", length=3.8, width=0.85, color="#222222", pad=6)
    for spine in ax_map.spines.values():
        spine.set_visible(False)

    # Bottom legend for Panel a: category circles + proportional size circles
    map_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["nat"], markeredgecolor=colors["bubble_edge"], markeredgewidth=0.55, markersize=8.5, alpha=0.88, label="自然恢复"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["act"], markeredgecolor=colors["bubble_edge"], markeredgewidth=0.55, markersize=8.5, alpha=0.88, label="主动修复"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["agr"], markeredgecolor=colors["bubble_edge"], markeredgewidth=0.55, markersize=8.5, alpha=0.88, label="农林复合"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="none", markeredgecolor="#8E8E8E", markeredgewidth=0.85, markersize=np.sqrt(_area_to_pts2(0.5)), label="0.5"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="none", markeredgecolor="#8E8E8E", markeredgewidth=0.85, markersize=np.sqrt(_area_to_pts2(1.0)), label="1.0"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="none", markeredgecolor="#8E8E8E", markeredgewidth=0.85, markersize=np.sqrt(_area_to_pts2(1.5)), label="1.5 (Mha)"),
    ]
    fig.legend(
        handles=map_handles,
        loc="lower center",
        bbox_to_anchor=(0.300, 0.015),
        ncol=6,
        frameon=False,
        fontsize=9.8,
        handletextpad=0.35,
        columnspacing=1.25,
        borderpad=0.2,
    )

    # ================= PANEL b: Cumulative Restored Area =================
    years = np.arange(1996, 2024)
    nat_area = np.array([
        0.00, 0.00, 0.00, 0.00, 0.03, 0.03, 0.03, 0.04, 0.04, 0.04, 0.05, 0.05,
        0.35, 0.36, 0.38, 0.42, 0.46, 0.55, 1.12, 1.15, 1.15, 1.16, 1.35, 3.76,
        3.77, 3.78, 3.79, 3.80,
    ])
    act_area = np.array([
        0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00,
        0.01, 0.01, 0.01, 0.01, 0.01, 1.56, 1.56, 1.56, 1.57, 1.57, 2.35, 2.42,
        2.73, 2.73, 2.74, 2.74,
    ])
    agr_area = np.array([
        0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.01, 0.01, 0.01, 0.01, 0.01,
        0.02, 0.02, 0.03, 0.04, 0.08, 0.10, 0.11, 0.11, 0.12, 0.13, 0.14, 0.21,
        0.23, 0.24, 0.24, 0.25,
    ])
    tot_area = nat_area + act_area + agr_area

    ax_line.plot(years, nat_area, color=colors["nat"], linewidth=2.0, solid_joinstyle="round", zorder=3)
    ax_line.plot(years, act_area, color=colors["act"], linewidth=2.0, solid_joinstyle="round", zorder=3)
    ax_line.plot(years, agr_area, color=colors["agr"], linewidth=2.0, solid_joinstyle="round", zorder=3)
    ax_line.plot(years, tot_area, color=colors["total"], linewidth=2.1, solid_joinstyle="round", zorder=4)

    ax_line.set_xlim(1995.0, 2024.0)
    ax_line.set_ylim(-0.22, 7.15)
    ax_line.set_xticks([1995, 2000, 2005, 2010, 2015, 2020])
    ax_line.set_xticklabels(["1995", "2000", "2005", "2010", "2015", "2020"], fontsize=9.8)
    ax_line.set_yticks([0, 1, 2, 3, 4, 5, 6, 7])
    ax_line.set_yticklabels(["0", "1.0", "2.0", "3.0", "4.0", "5.0", "6.0", "7.0"], fontsize=9.8)
    ax_line.set_xlabel("年份", fontsize=10.5, labelpad=5, color="#1A1A1A")
    ax_line.set_ylabel("累计恢复面积 (Mha)", fontsize=10.5, labelpad=6, color="#1A1A1A")
    ax_line.tick_params(axis="both", direction="out", length=3.2, width=0.8, color="#222222")
    for spine in ax_line.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.85)
        spine.set_color("#222222")

    line_handles = [
        Line2D([0], [0], color=colors["nat"], linewidth=2.1, label="自然恢复"),
        Line2D([0], [0], color=colors["act"], linewidth=2.1, label="主动修复"),
        Line2D([0], [0], color=colors["agr"], linewidth=2.1, label="农林复合"),
        Line2D([0], [0], color=colors["total"], linewidth=2.1, label="总计"),
    ]
    ax_line.legend(
        handles=line_handles,
        loc="lower center",
        bbox_to_anchor=(0.49, 1.022),
        ncol=4,
        frameon=False,
        fontsize=9.6,
        handlelength=1.15,
        handletextpad=0.45,
        columnspacing=1.65,
    )

    # ================= PANEL c: Country Stacked Proportions =================
    countries = [
        ("肯尼亚", 2, 12, 86),
        ("埃塞俄比亚", 0, 27, 73),
        ("喀麦隆", 2, 98, 0),
        ("刚果(金)", 19, 81, 0),
        ("津巴布韦", 2, 0, 98),
        ("乌干达", 22, 60, 18),
        ("坦桑尼亚", 50, 2, 48),
        ("南非", 0, 82, 18),
        ("布基纳法索", 0, 0, 100),
        ("赞比亚", 0, 0, 100),
        ("马达加斯加", 42, 57, 1),
        ("加纳", 88, 12, 0),
        ("马拉维", 59, 41, 0),
        ("刚果(布)", 100, 0, 0),
        ("卢旺达", 0, 100, 0),
        ("厄立特里亚", 0, 100, 0),
        ("安哥拉", 0, 100, 0),
        ("莫桑比克", 0, 100, 0),
        ("科特迪瓦", 97, 3, 0),
        ("几内亚", 40, 60, 0),
        ("尼日利亚", 0, 0, 100),
        ("索马里", 0, 100, 0),
        ("布隆迪", 100, 0, 0),
        ("圣多美和普林西比", 100, 0, 0),
        ("多哥", 100, 0, 0),
        ("马里", 100, 0, 0),
        ("塞内加尔", 100, 0, 0),
    ]
    labels_c = [c[0] for c in countries]
    v_agr = np.array([c[1] for c in countries], dtype=float)
    v_act = np.array([c[2] for c in countries], dtype=float)
    v_nat = np.array([c[3] for c in countries], dtype=float)
    x_idx = np.arange(len(countries))
    bar_w = 0.78

    ax_bar.bar(x_idx, v_agr, width=bar_w, color=colors["agr"], edgecolor="none", zorder=2)
    ax_bar.bar(x_idx, v_act, bottom=v_agr, width=bar_w, color=colors["act"], edgecolor="none", zorder=2)
    ax_bar.bar(x_idx, v_nat, bottom=v_agr + v_act, width=bar_w, color=colors["nat"], edgecolor="none", zorder=2)

    ax_bar.set_xlim(-0.65, len(countries) - 0.35)
    ax_bar.set_ylim(0, 102)
    ax_bar.set_xticks(x_idx)
    ax_bar.set_xticklabels(labels_c, rotation=90, ha="center", va="top", fontsize=8.6, color="#1A1A1A")
    ax_bar.set_yticks([0, 25, 50, 75, 100])
    ax_bar.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=9.8)
    ax_bar.set_ylabel("恢复面积占比 (%)", fontsize=10.5, labelpad=6, color="#1A1A1A")
    ax_bar.tick_params(axis="x", length=2.8, width=0.7, color="#333333", pad=3)
    ax_bar.tick_params(axis="y", length=3.2, width=0.8, color="#222222")
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_visible(False)
    ax_bar.spines["bottom"].set_linewidth(0.75)
    ax_bar.spines["bottom"].set_color("#444444")

    bar_handles = [
        Patch(facecolor=colors["nat"], edgecolor="none", label="自然恢复"),
        Patch(facecolor=colors["act"], edgecolor="none", label="主动修复"),
        Patch(facecolor=colors["agr"], edgecolor="none", label="农林复合"),
    ]
    ax_bar.legend(
        handles=bar_handles,
        loc="lower left",
        bbox_to_anchor=(-0.01, 1.022),
        ncol=3,
        frameon=False,
        fontsize=9.6,
        handlelength=0.95,
        handleheight=0.95,
        handletextpad=0.45,
        columnspacing=1.55,
    )

    # ================= Panel labels a, b, c =================
    fig.text(0.008, 0.985, "a", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.576, 0.985, "b", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.576, 0.542, "c", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")

    return fig


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
