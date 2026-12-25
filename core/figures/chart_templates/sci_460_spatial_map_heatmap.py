# -*- coding: utf-8 -*-
"""d00460: 全球航运密度热图与区域横向柱图 (Nature Fig.1 1:1 复刻，纯代码独立版)"""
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
from matplotlib.patches import Patch, Rectangle
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt, gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# --- Inlined Natural Earth 110m world polygons (standalone, zero external deps) ---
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


def _resolve_colors():
    default_bins = ["#C90020", "#F3A481", "#91C4DD", "#0571AF"]
    default_bars = ("#DF4749", "#5695C5")
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        bins = [matplotlib.colors.to_hex(cmap(v)) for v in (0.12, 0.37, 0.63, 0.88)]
        if env_pal or env_custom:
            pal = get_palette("auto")
            bars = (pal[0], pal[1] if len(pal) > 1 else bins[-1])
        else:
            bars = (bins[0], bins[-1])
        return bins, bars
    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 4:
            bins = [pal[0], pal[2], pal[3], pal[1]]
        else:
            bins = [pal[i % len(pal)] for i in range(4)]
        bars = (pal[0], pal[1] if len(pal) > 1 else pal[0])
        return bins, bars
    return default_bins, default_bars


def _build_map_grid(world: dict[str, list[np.ndarray]], W: int = 1600, H: int = 780):
    lon_min, lon_max = -128.0, 158.0
    lat_min, lat_max = -56.5, 71.0
    x_min, _ = project_robinson(np.array([lon_min]), np.array([0.0]))
    x_max, _ = project_robinson(np.array([lon_max]), np.array([0.0]))
    _, y_min = project_robinson(np.array([0.0]), np.array([lat_min]))
    _, y_max = project_robinson(np.array([0.0]), np.array([lat_max]))
    xlim = (float(x_min[0]), float(x_max[0]))
    ylim = (float(y_min[0]), float(y_max[0]))

    ss = 2
    img = Image.new("L", (W * ss, H * ss), 0)
    draw = ImageDraw.Draw(img)

    for code, polys in world.items():
        if code == "ATA":
            continue
        for poly in polys:
            px, py = project_robinson(poly[:, 0], poly[:, 1])
            ix = (px - xlim[0]) / (xlim[1] - xlim[0]) * (W * ss - 1)
            iy = (ylim[1] - py) / (ylim[1] - ylim[0]) * (H * ss - 1)
            pts = list(zip(ix.tolist(), iy.tolist()))
            if len(pts) >= 3:
                draw.polygon(pts, fill=255)

    mask_ss = np.asarray(img, dtype=np.float32) / 255.0
    mask = mask_ss.reshape(H, ss, W, ss).mean(axis=(1, 3))
    land_mask = mask > 0.35

    xs = np.linspace(xlim[0], xlim[1], W)
    ys = np.linspace(ylim[1], ylim[0], H)
    X, Y = np.meshgrid(xs, ys)

    lats_tbl = np.linspace(-88.0, 88.0, 705)
    _, y_tbl = project_robinson(np.zeros_like(lats_tbl), lats_tbl)
    lat_grid = np.interp(Y, y_tbl, lats_tbl)
    al = np.clip(np.abs(lat_grid), 0.0, 90.0)
    cx = 0.8487 * _CS_X(al)
    lon_grid = np.rad2deg(X / np.maximum(cx, 1e-6))

    ocean = ~land_mask
    dist_px = distance_transform_edt(ocean)
    return xlim, ylim, ocean, dist_px, lon_grid, lat_grid


def _gauss2d(lon_g: np.ndarray, lat_g: np.ndarray, lon0: float, lat0: float, slon: float, slat: float, amp: float = 1.0):
    return amp * np.exp(-0.5 * (((lon_g - lon0) / slon) ** 2 + ((lat_g - lat0) / slat) ** 2))


def _rasterize_routes(routes, xlim, ylim, W, H, rng, n_pts=240):
    acc = np.zeros((H, W), dtype=np.float32)
    for route, weight, bundle, jit in routes:
        pts = np.asarray(route, dtype=np.float64)
        t_wp = np.zeros(len(pts))
        d = np.sqrt(np.diff(pts[:, 0]) ** 2 + np.diff(pts[:, 1]) ** 2)
        t_wp[1:] = np.cumsum(np.maximum(d, 1e-3))
        t_wp /= t_wp[-1]
        t_s = np.linspace(0.0, 1.0, n_pts)
        if len(pts) >= 4:
            lon_s = CubicSpline(t_wp, pts[:, 0])(t_s)
            lat_s = CubicSpline(t_wp, pts[:, 1])(t_s)
        else:
            lon_s = np.interp(t_s, t_wp, pts[:, 0])
            lat_s = np.interp(t_s, t_wp, pts[:, 1])

        dlon = np.gradient(lon_s)
        dlat = np.gradient(lat_s)
        norm = np.sqrt(dlon ** 2 + dlat ** 2) + 1e-6
        nx_v = -dlat / norm
        ny_v = dlon / norm

        for _ in range(int(bundle)):
            off = rng.normal(0.0, jit) * (0.28 + 0.72 * np.sin(np.pi * t_s))
            wiggle = gaussian_filter(rng.normal(0.0, jit * 0.42, size=n_pts), sigma=8.0)
            keep = rng.random(n_pts) < 0.62
            lo = lon_s + nx_v * (off + wiggle)
            la = lat_s + ny_v * (off + wiggle)
            px, py = project_robinson(lo, la)
            ix = np.round((px - xlim[0]) / (xlim[1] - xlim[0]) * (W - 1)).astype(np.int32)
            iy = np.round((ylim[1] - py) / (ylim[1] - ylim[0]) * (H - 1)).astype(np.int32)
            ok = keep & (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
            np.add.at(acc, (iy[ok], ix[ok]), float(weight) / max(bundle, 1))
    return acc


def _compose_rgba(density: np.ndarray, frac: np.ndarray, ocean: np.ndarray, bin_hexes: list[str], gamma: float = 0.92, cutoff: float = 0.08):
    H, W = density.shape
    rgba = np.zeros((H, W, 4), dtype=np.float32)
    colors = np.array([matplotlib.colors.to_rgb(c) for c in bin_hexes], dtype=np.float32)
    idx = np.clip(np.floor(np.clip(frac, 0.0, 0.9999) * 4.0).astype(np.int32), 0, 3)
    rgb = colors[idx]
    alpha = np.clip(density, 0.0, 1.0) ** gamma
    alpha[~ocean] = 0.0
    alpha[alpha < cutoff] = 0.0
    rgba[:, :, :3] = rgb
    rgba[:, :, 3] = alpha
    return rgba


def _regional_active_mask(ocean, lon_g, lat_g):
    H, W = ocean.shape
    active = np.ones((H, W), dtype=np.float32)
    # Suppress high-Arctic / Greenland / northern Canada & Siberia cleanly
    active *= np.clip((69.0 - lat_g) / 5.0, 0.0, 1.0)
    greenland = _gauss2d(lon_g, lat_g, -42, 72, 24, 17, 1.0)
    hudson = _gauss2d(lon_g, lat_g, -88, 63, 30, 13, 1.0)
    siberia_n = _gauss2d(lon_g, lat_g, 92, 68, 62, 14, 1.0)
    barents_e = _gauss2d(lon_g, lat_g, 42, 69, 20, 8, 1.0)
    active *= np.clip(1.0 - 1.2 * np.maximum.reduce([greenland, hudson, siberia_n, barents_e]), 0.0, 1.0)
    # Keep Norway coast active up to ~68N
    norway = _gauss2d(lon_g, lat_g, 11, 63, 11, 7, 1.0)
    active = np.maximum(active, norway * np.clip((70.0 - lat_g) / 3.0, 0.0, 1.0) * 0.85)
    # Suppress stray tiny sub-Antarctic islands in open Southern Ocean
    subant = (lat_g < -45.0) & (lon_g > -52.0) & (lon_g < 140.0)
    active[subant] = 0.0
    # Softly fade far western Pacific above BC/Alaska
    active *= np.clip((lon_g - (-126.0)) / 5.0, 0.0, 1.0)
    active *= np.clip((lat_g - (-55.5)) / 2.5, 0.0, 1.0)
    return active


def _synth_fishing_panel(ocean, dist_px, lon_g, lat_g, xlim, ylim, rng):
    H, W = ocean.shape
    active = _regional_active_mask(ocean, lon_g, lat_g)
    # Also suppress western Pacific open edge north of 55N and keep Hudson/Labrador quiet
    active *= np.clip(1.0 - 0.9 * _gauss2d(lon_g, lat_g, -55, 58, 14, 8, 1.0), 0.0, 1.0)

    # Razor-crisp thin coastal ribbons (NO smooth wide airbrushed halos!)
    shelf_edge = np.exp(-dist_px / 1.15)
    shelf_near = np.exp(-dist_px / 3.6)
    shelf_far = np.exp(-dist_px / 9.5)

    # Fine multi-scale grain matching high-resolution satellite vessel pings
    fine = rng.random((H, W)).astype(np.float32)
    fine2 = rng.random((H, W)).astype(np.float32)
    mid_noise = gaussian_filter(rng.normal(0.0, 1.0, (H, W)).astype(np.float32), sigma=1.4)
    mid_noise = (mid_noise - mid_noise.min()) / (mid_noise.max() - mid_noise.min() + 1e-6)
    coarse_noise = gaussian_filter(rng.normal(0.0, 1.0, (H, W)).astype(np.float32), sigma=4.5)
    coarse_noise = (coarse_noise - coarse_noise.min()) / (coarse_noise.max() - coarse_noise.min() + 1e-6)

    # Regional intensity weighting
    hot = (
        0.58
        + _gauss2d(lon_g, lat_g, 118, 30, 13, 13, 1.05)  # East/South China Sea, Yellow Sea
        + _gauss2d(lon_g, lat_g, 114, -1, 16, 12, 1.15)  # Indonesia / Java Sea / Gulf of Thailand
        + _gauss2d(lon_g, lat_g, 134, 34, 9, 8, 0.72)    # Korea / Japan
        + _gauss2d(lon_g, lat_g, 78, 13, 10, 9, 0.55)    # India / Sri Lanka
        + _gauss2d(lon_g, lat_g, 4, 55, 11, 8, 0.65)     # North Sea / UK / Norway
        + _gauss2d(lon_g, lat_g, 14, 39, 14, 6, 0.25)    # Mediterranean (delicate!)
        + _gauss2d(lon_g, lat_g, -14, 15, 9, 15, 0.45)   # West Africa
        + _gauss2d(lon_g, lat_g, -89, 25, 12, 8, 0.40)   # Gulf of Mexico
        + _gauss2d(lon_g, lat_g, -65, -44, 7, 10, 0.35)  # Patagonia
        + _gauss2d(lon_g, lat_g, 134, -25, 22, 16, -0.22) # Australia thinner
    )
    hot = np.clip(hot, 0.28, 2.2)

    # Stippled shallow-sea activity patches (Indonesia, Java Sea, Gulf of Thailand, Yellow Sea, North Sea)
    shallow_mask = (
        _gauss2d(lon_g, lat_g, 112, -3, 12, 7, 0.95)
        + _gauss2d(lon_g, lat_g, 121, 32, 6, 6, 0.85)
        + _gauss2d(lon_g, lat_g, 102, 10, 4.5, 5.5, 0.82)
        + _gauss2d(lon_g, lat_g, 2, 54, 6.5, 5.5, 0.65)
        + _gauss2d(lon_g, lat_g, 15, 38, 12, 4.5, 0.26)
        + _gauss2d(lon_g, lat_g, 122, 10, 6, 7, 0.52)
    ) * np.exp(-dist_px / 18.0)

    # Break smooth exponential tails into discrete lacy vessel clusters
    near_break = np.clip((mid_noise * 0.65 + fine * 0.35 - 0.36) * 2.4, 0.0, 1.0)
    far_break = np.clip((mid_noise * 0.5 + fine2 * 0.5 - 0.56) * 2.9, 0.0, 1.0)
    shallow_stipple = np.clip((fine * 0.55 + mid_noise * 0.45 - 0.28) * 2.1, 0.0, 1.0)

    edge_stipple = 0.25 + 0.95 * (fine > 0.28).astype(np.float32) * (0.45 + 0.75 * fine2)
    base = (
        0.95 * shelf_edge * edge_stipple
        + 0.62 * shelf_near * near_break
        + 0.28 * shelf_far * far_break
        + 0.88 * shallow_mask * shallow_stipple
    )
    density = base * active * hot

    local_tracks = [
        ([(-124, 48), (-123, 38), (-118, 32), (-111, 23)], 1.0, 7, 0.8),
        ([(-96, 28), (-90, 27), (-84, 25), (-81, 24)], 1.1, 8, 1.0),
        ([(-79, 25), (-72, 34), (-64, 42), (-58, 46)], 1.0, 9, 0.9),
        ([(-81, -4), (-78, -14), (-74, -26), (-74, -42)], 0.9, 6, 0.8),
        ([(-66, -40), (-62, -48), (-58, -51)], 1.1, 8, 0.9),
        ([(-10, 35), (-16, 24), (-18, 13), (-8, 3), (8, -2), (13, -18), (16, -32)], 1.1, 8, 0.8),
        ([(114, 20), (120, 24), (123, 31), (125, 36), (130, 35)], 2.1, 16, 0.7),
        ([(103, 12), (109, 6), (114, -4), (121, -7), (127, -5)], 1.9, 15, 1.2),
        ([(0, 52), (4, 56), (6, 61), (14, 67)], 1.4, 12, 1.0),
        ([(-6, 51), (-4, 57), (2, 59)], 1.2, 10, 0.9),
        ([(68, 22), (72, 14), (77, 7), (81, 10), (88, 19)], 1.3, 10, 0.8),
    ]
    tr = _rasterize_routes(local_tracks, xlim, ylim, W, H, rng, n_pts=190)
    tr = gaussian_filter(tr, sigma=0.32)
    density = np.clip(density + 0.65 * tr * (0.35 + 0.9 * (fine > 0.35)), 0.0, 1.25)

    frac = 0.07 + 0.12 * coarse_noise + 0.08 * (fine - 0.5)
    frac += _gauss2d(lon_g, lat_g, 1, 56, 12, 9, 0.76)
    frac += _gauss2d(lon_g, lat_g, -5, 46, 8, 6.5, 0.58)
    frac += _gauss2d(lon_g, lat_g, 14, 62, 10, 7, 0.44)
    frac += _gauss2d(lon_g, lat_g, 6, 40, 10, 5, 0.36)
    frac += _gauss2d(lon_g, lat_g, -68, 41, 10, 6.5, 0.56)
    frac += _gauss2d(lon_g, lat_g, 129, 36, 4.0, 5.2, 0.65)
    frac += _gauss2d(lon_g, lat_g, 141, 36, 4.2, 5.8, 0.46)
    frac += _gauss2d(lon_g, lat_g, -63, -49, 6.5, 5.5, 0.66)
    frac += _gauss2d(lon_g, lat_g, 17, -34, 3.8, 3.2, 0.60)
    frac += _gauss2d(lon_g, lat_g, 148, -38, 5.5, 5.5, 0.38)
    frac -= _gauss2d(lon_g, lat_g, 20, 34, 12, 6, 0.28)
    frac -= _gauss2d(lon_g, lat_g, 12, 43, 5, 4, 0.26)
    frac -= _gauss2d(lon_g, lat_g, 114, 18, 12, 12, 0.24)
    frac -= _gauss2d(lon_g, lat_g, 113, -3, 14, 9, 0.22)
    frac += 0.16 * (mid_noise - 0.5)
    frac = np.clip(frac, 0.0, 1.0)
    return density, frac


def _synth_transport_panel(ocean, dist_px, lon_g, lat_g, xlim, ylim, rng):
    H, W = ocean.shape
    active = _regional_active_mask(ocean, lon_g, lat_g)

    fine = rng.random((H, W)).astype(np.float32)
    fine2 = rng.random((H, W)).astype(np.float32)
    mid_noise = gaussian_filter(rng.normal(0.0, 1.0, (H, W)).astype(np.float32), sigma=1.4)
    mid_noise = (mid_noise - mid_noise.min()) / (mid_noise.max() - mid_noise.min() + 1e-6)
    coarse_noise = gaussian_filter(rng.normal(0.0, 1.0, (H, W)).astype(np.float32), sigma=4.5)
    coarse_noise = (coarse_noise - coarse_noise.min()) / (coarse_noise.max() - coarse_noise.min() + 1e-6)

    # Razor-thin stippled coastal shelf (NO wide smooth aura!)
    shelf_stipple = 0.25 + 0.90 * (fine > 0.32).astype(np.float32) * (0.4 + 0.8 * fine2)
    shelf = 0.52 * np.exp(-dist_px / 1.1) * shelf_stipple + 0.22 * np.exp(-dist_px / 3.2) * np.clip((mid_noise - 0.38) * 2.2, 0.0, 1.0)

    routes = [
        ([(-5, 50), (-10, 42), (-9, 36), (-5, 36)], 3.8, 32, 0.65),
        ([(-5, 36), (4, 37), (14, 36), (22, 34), (32.5, 31.3)], 2.6, 26, 1.2),
        ([(32.5, 30), (36, 24), (40, 17), (43.5, 12.6), (52, 13)], 2.5, 20, 0.48),
        ([(52, 13), (62, 17), (71, 16), (76, 8), (80, 5.5)], 2.3, 20, 0.85),
        ([(50, 29), (56.5, 26.5), (62, 22), (71, 16)], 2.0, 15, 0.6),
        ([(80, 5.5), (92, 6), (100, 3.5), (103.8, 1.2)], 2.8, 24, 0.6),
        ([(103.8, 1.2), (108, 6), (112, 14), (115, 21), (120, 25), (122.5, 31)], 3.3, 28, 0.78),
        ([(122.5, 31), (126, 33), (129.5, 35.2), (135, 33.8), (140, 35.2)], 3.0, 24, 0.7),
        ([(122.5, 31), (123, 36), (120, 39)], 2.1, 18, 0.7),
        ([(-2, 51), (3, 53.5), (7, 56), (10, 58), (14, 56), (20, 58), (24, 60)], 3.3, 28, 1.0),
        ([(-6, 50), (-6, 56), (-1, 59), (5, 62), (14, 67)], 2.2, 20, 0.9),
        ([(-10, 51), (-4, 48), (1, 51), (5, 54), (8, 59)], 2.4, 22, 1.0),
        ([(-9, 38), (-16, 28), (-18, 16), (-14, 5), (-4, -3), (7, -14), (14, -27), (18.5, -34.5)], 2.4, 26, 1.45),
        ([(-10, 40), (-15, 24), (-11, 8), (3, 2), (9, -8), (14, -23), (18.5, -34.5)], 1.9, 20, 1.85),
        ([(18.5, -34.5), (27, -33.5), (34, -27), (41, -18), (47, -8), (52, 8), (60, 17)], 1.8, 16, 1.6),
        ([(18.5, -34.5), (30, -35), (42, -32), (56, -28), (82, -26), (112, -32), (116, -34)], 1.3, 12, 2.2),
        ([(-5, 50), (-18, 49), (-38, 46), (-58, 43), (-71, 40.5)], 1.2, 14, 2.2),
        ([(-9, 36), (-22, 34), (-40, 31), (-62, 27), (-79, 25)], 1.0, 12, 2.3),
        ([(-60, 45), (-68, 42), (-73, 39), (-76, 33), (-80, 25.5)], 2.8, 22, 0.9),
        ([(-80, 25.5), (-85, 24), (-90, 27), (-95, 29)], 2.7, 22, 1.15),
        ([(-80, 25.5), (-82, 21), (-86, 22), (-93, 22), (-96.5, 19.5)], 2.0, 18, 1.2),
        ([(-80, 25.5), (-74, 20), (-71, 16), (-76, 11), (-80, 9.5)], 2.2, 18, 1.3),
        ([(-79.5, 9.5), (-70, 13), (-62, 11), (-50, 2), (-38, -5), (-35, -10)], 1.7, 16, 1.4),
        ([(-35, -10), (-40, -21), (-46, -25), (-52, -32), (-57, -36)], 2.1, 18, 1.1),
        ([(-57, -36), (-63, -44), (-67, -53), (-73, -53), (-75, -42), (-73, -30)], 1.6, 13, 1.0),
        ([(-80, 8.8), (-82, 1), (-81, -8), (-76, -18), (-72, -31)], 2.0, 18, 1.1),
        ([(-80, 8.8), (-88, 13), (-98, 16), (-109, 22), (-118, 32), (-123, 38), (-125, 48)], 2.2, 20, 1.1),
        ([(-94, 26), (-86, 24), (-78, 20), (-67, 18), (-62, 12)], 1.8, 16, 1.85),
        ([(-85, 18), (-75, 16), (-68, 12), (-61, 10)], 1.6, 14, 1.7),
        ([(103.8, 1.2), (109, -4), (114, -7), (120, -6), (126, -5), (132, -9)], 2.2, 18, 1.3),
        ([(103.8, 1.2), (105, -6), (112, -16), (114, -27), (115, -34)], 1.7, 14, 1.2),
        ([(115, -34), (128, -34), (140, -38), (150, -36), (153, -27), (146, -16), (139, -11)], 1.9, 15, 0.8),
        ([(153, -27), (152, -12), (146, 8), (139, 28), (140, 35.2)], 1.5, 12, 1.4),
        ([(106, 10), (114, 14), (120, 17), (123, 25)], 2.0, 16, 1.2),
        ([(4, 38), (11, 39), (16, 36), (25, 35), (34, 33)], 1.8, 15, 1.4),
        ([(8, 43), (12, 41), (16, 40), (18, 44)], 1.8, 14, 1.1),
        ([(15, 38), (20, 38), (24, 37), (28, 40)], 1.7, 13, 1.2),
    ]
    tr = _rasterize_routes(routes, xlim, ylim, W, H, rng, n_pts=260)
    tr_sharp = gaussian_filter(tr, sigma=0.28)
    tr_glow = gaussian_filter(tr, sigma=1.15)

    # Crisp mottled basin texture (NOT smooth airbrush blobs!)
    basin_mask = (
        _gauss2d(lon_g, lat_g, 14, 37, 13, 4.5, 0.36)
        + _gauss2d(lon_g, lat_g, 3, 55, 7, 5.5, 0.45)
        + _gauss2d(lon_g, lat_g, -78, 18, 11, 6.5, 0.25)
        + _gauss2d(lon_g, lat_g, -90, 25, 7.5, 4.5, 0.24)
        + _gauss2d(lon_g, lat_g, 113, -2, 12, 8.5, 0.78)
        + _gauss2d(lon_g, lat_g, 102, 10, 4.5, 5.5, 0.62)
        + _gauss2d(lon_g, lat_g, 121, 31, 7.5, 7, 0.42)
        + _gauss2d(lon_g, lat_g, -2, -2, 9, 6.5, 0.16)
    ) * np.exp(-dist_px / 22.0)
    basin_stipple = np.clip((fine * 0.58 + mid_noise * 0.42 - 0.36) * 2.4, 0.0, 1.0)

    density = active * (shelf + 0.92 * tr_sharp + 0.08 * tr_glow + 0.72 * basin_mask * basin_stipple)

    frac = 0.76 + 0.18 * coarse_noise + 0.10 * (fine - 0.5)
    frac += _gauss2d(lon_g, lat_g, 4, 52, 18, 14, 0.20)
    frac += _gauss2d(lon_g, lat_g, -65, 25, 30, 25, 0.16)
    frac += _gauss2d(lon_g, lat_g, 18, -28, 18, 16, 0.15)
    frac += _gauss2d(lon_g, lat_g, 136, -26, 26, 18, 0.14)
    # Sharp mottled red pockets in Indonesia / Gulf of Thailand / Philippines / India / Red Sea
    frac -= _gauss2d(lon_g, lat_g, 112, -1, 11, 8.5, 0.88)
    frac -= _gauss2d(lon_g, lat_g, 102, 10, 5, 6, 0.82)
    frac -= _gauss2d(lon_g, lat_g, 119, 12, 5.5, 7, 0.62)
    frac -= _gauss2d(lon_g, lat_g, 107, 4, 6, 5, 0.68)
    frac -= _gauss2d(lon_g, lat_g, 79, 13, 7, 6.5, 0.45) * np.exp(-dist_px / 10.0)
    frac -= _gauss2d(lon_g, lat_g, 41, 19, 5.5, 8, 0.42) * np.exp(-dist_px / 10.0)
    frac -= _gauss2d(lon_g, lat_g, 53, 27, 5, 4, 0.36) * np.exp(-dist_px / 10.0)
    frac -= _gauss2d(lon_g, lat_g, 120, 34, 4.5, 5, 0.28)
    # Keep Singapore-HK-Shanghai-Korea-Japan trunk line crisply blue through SE Asia
    frac += _gauss2d(lon_g, lat_g, 115, 20, 5.5, 3.8, 0.48)
    frac += _gauss2d(lon_g, lat_g, 124, 30, 5.5, 4.5, 0.50)
    frac += _gauss2d(lon_g, lat_g, 134, 35, 8.5, 5.5, 0.45)
    frac += _gauss2d(lon_g, lat_g, 104, 1.5, 2.0, 1.8, 0.58)
    frac += 0.14 * (mid_noise - 0.5)
    frac = np.clip(frac, 0.0, 1.0)
    return density, frac


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    bin_hexes, (bar_red, bar_blue) = _resolve_colors()
    world = load_world_lonlat()
    xlim, ylim, ocean, dist_px, lon_g, lat_g = _build_map_grid(world, W=1600, H=780)

    rng = np.random.default_rng(20250460)
    dens_a, frac_a = _synth_fishing_panel(ocean, dist_px, lon_g, lat_g, xlim, ylim, rng)
    dens_b, frac_b = _synth_transport_panel(ocean, dist_px, lon_g, lat_g, xlim, ylim, rng)

    rgba_a = _compose_rgba(dens_a, frac_a, ocean, bin_hexes, gamma=0.92, cutoff=0.09)
    rgba_b = _compose_rgba(dens_b, frac_b, ocean, bin_hexes, gamma=0.92, cutoff=0.09)

    fig = plt.figure(figsize=(7.431, 10.0), facecolor="#FFFFFF")

    ax_a = fig.add_axes([0.004, 0.620, 0.992, 0.352])
    ax_a.imshow(rgba_a, extent=[xlim[0], xlim[1], ylim[0], ylim[1]], origin="upper", interpolation="bilinear", aspect="equal")
    ax_a.set_xlim(xlim)
    ax_a.set_ylim(ylim)
    ax_a.axis("off")

    ax_b = fig.add_axes([0.004, 0.175, 0.992, 0.352])
    ax_b.imshow(rgba_b, extent=[xlim[0], xlim[1], ylim[0], ylim[1]], origin="upper", interpolation="bilinear", aspect="equal")
    ax_b.set_xlim(xlim)
    ax_b.set_ylim(ylim)
    ax_b.axis("off")

    fig.text(0.008, 0.984, "a", fontsize=11.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.029, 0.984, "工业作业船只", fontsize=10.2, color="#111111", va="top", ha="left")

    fig.text(0.008, 0.546, "b", fontsize=11.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.029, 0.546, "运输与能源船只", fontsize=10.2, color="#111111", va="top", ha="left")

    labels_a = [
        (-102.0, 44.0, "17%\n公开追踪"),
        (-59.0, -14.0, "23%"),
        (30.5, 55.5, "61%"),
        (19.0, 9.5, "22%"),
        (87.0, 40.5, "22%"),
        (134.0, -25.0, "25%"),
    ]
    labels_b = [
        (-102.0, 44.0, "81%\n公开追踪"),
        (-59.0, -14.0, "82%"),
        (30.5, 55.5, "93%"),
        (19.0, 9.5, "85%"),
        (87.0, 40.5, "69%"),
        (134.0, -25.0, "83%"),
    ]
    for ax, lab_list in ((ax_a, labels_a), (ax_b, labels_b)):
        for lo, la, txt in lab_list:
            px, py = project_robinson(np.array([lo]), np.array([la]))
            ax.text(float(px[0]), float(py[0]), txt, fontsize=8.8, color="#111111",
                    ha="center", va="center", linespacing=1.22, fontweight="normal")

    cb_x0, cb_w, cb_y0, cb_h = 0.318, 0.451, 0.591, 0.0082
    ax_cb = fig.add_axes([cb_x0, cb_y0, cb_w, cb_h])
    for i, c in enumerate(bin_hexes):
        ax_cb.add_patch(Rectangle((i * 0.25, 0.0), 0.25, 1.0, facecolor=c, edgecolor="none"))
    ax_cb.set_xlim(0.0, 1.0)
    ax_cb.set_ylim(0.0, 1.0)
    ax_cb.set_xticks([0.0, 0.25, 0.50, 0.75, 1.0])
    ax_cb.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=8.4, color="#111111")
    ax_cb.tick_params(axis="x", which="major", length=3.8, width=0.75, pad=2.6, color="#111111", direction="out")
    ax_cb.set_yticks([])
    for sp in ("top", "left", "right"):
        ax_cb.spines[sp].set_visible(False)
    ax_cb.spines["bottom"].set_linewidth(0.7)
    ax_cb.spines["bottom"].set_color("#111111")
    fig.text(cb_x0 + cb_w * 0.5, cb_y0 + cb_h + 0.0065, "每平方千米公开追踪船只占比",
             fontsize=9.1, color="#111111", ha="center", va="bottom")

    fig.text(0.008, 0.156, "c", fontsize=11.5, fontweight="bold", color="#111111", va="top", ha="left")

    cats = ["亚洲", "欧洲", "北美洲", "非洲", "南美洲", "大洋洲"]
    y_pos = np.arange(len(cats))[::-1]

    fish_total = np.array([19900, 2700, 2000, 1800, 1000, 500], dtype=np.float64)
    fish_pct = np.array([0.22, 0.61, 0.17, 0.22, 0.23, 0.25])
    fish_not = fish_total * (1.0 - fish_pct)
    fish_pub = fish_total * fish_pct

    tran_total = np.array([22000, 4800, 2600, 2500, 1400, 800], dtype=np.float64)
    tran_pct = np.array([0.69, 0.93, 0.81, 0.85, 0.82, 0.83])
    tran_not = tran_total * (1.0 - tran_pct)
    tran_pub = tran_total * tran_pct

    bar_h = 0.45
    ax_c1 = fig.add_axes([0.109, 0.009, 0.375, 0.123])
    ax_c2 = fig.add_axes([0.606, 0.009, 0.375, 0.123])

    for ax, tot, not_tr, pub_tr, title, xmax in (
        (ax_c1, fish_total, fish_not, fish_pub, "工业作业（船只数量）", 23200.0),
        (ax_c2, tran_total, tran_not, tran_pub, "运输与能源（船只数量）", 25650.0),
    ):
        ax.barh(y_pos, not_tr, height=bar_h, color=bar_red, edgecolor="none", label="未公开追踪")
        ax.barh(y_pos, pub_tr, left=not_tr, height=bar_h, color=bar_blue, edgecolor="none", label="公开追踪")
        ax.set_yticks(y_pos)
        ax.set_yticklabels(cats, fontsize=8.8, color="#111111")
        ax.set_xlim(0.0, xmax)
        ax.set_ylim(-0.55, 5.55)
        ax.set_xticks([])
        ax.tick_params(axis="y", length=0, pad=5.0)
        for sp in ("top", "right", "bottom"):
            ax.spines[sp].set_visible(False)
        ax.spines["left"].set_linewidth(0.6)
        ax.spines["left"].set_color("#D8DCE0")
        ax.set_title(title, fontsize=9.6, color="#111111", pad=6.5, fontweight="normal", loc="center", x=0.43)
        for yp, v in zip(y_pos, tot):
            ax.text(v + xmax * 0.022, yp, f"{int(v):,}", fontsize=8.4, color="#111111", va="center", ha="left")

    handles = [
        Patch(facecolor=bar_red, edgecolor="none", label="未公开追踪"),
        Patch(facecolor=bar_blue, edgecolor="none", label="公开追踪"),
    ]
    leg = ax_c2.legend(
        handles=handles,
        title="2017–2021",
        loc="lower right",
        bbox_to_anchor=(0.95, 0.00),
        frameon=False,
        fontsize=8.6,
        title_fontsize=9.0,
        handlelength=1.05,
        handleheight=1.05,
        handletextpad=0.55,
        labelspacing=0.48,
    )
    leg._legend_box.align = "left"

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
