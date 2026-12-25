# -*- coding: utf-8 -*-
"""d00312: 1:1 standalone replication of Nature Climate Change Fig. 1 (4 global exposure maps)."""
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
from matplotlib.collections import LineCollection
from matplotlib.colors import BoundaryNorm, ListedColormap, LinearSegmentedColormap, to_rgb
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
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


def load_world_lonlat() -> dict[str, list[np.ndarray]]:
    raw = zlib.decompress(base64.b85decode(_WORLD_B85.encode("ascii")))
    encoded = json.loads(raw.decode("utf-8"))
    out: dict[str, list[np.ndarray]] = {}
    for code, rings in encoded.items():
        if code == "ATA":
            continue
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


# Map domain (Equirectangular / Plate Carree, excluding Antarctica)
LON_MIN, LON_MAX = -180.0, 180.0
LAT_MIN, LAT_MAX = -56.0, 84.0
NX, NY = 720, 280  # 0.5 degree grid


def rasterize_world(world: dict[str, list[np.ndarray]]):
    """Rasterize world polygons into country ID mask (NY, NX) with lat ascending (south->north)."""
    img = Image.new("I", (NX, NY), 0)
    draw = ImageDraw.Draw(img)
    iso_to_id: dict[str, int] = {}
    codes = sorted(world.keys())
    for idx, code in enumerate(codes, start=1):
        iso_to_id[code] = idx
        for ring in world[code]:
            if len(ring) < 3:
                continue
            xs = (ring[:, 0] - LON_MIN) / (LON_MAX - LON_MIN) * (NX - 1)
            ys = (LAT_MAX - ring[:, 1]) / (LAT_MAX - LAT_MIN) * (NY - 1)
            pts = list(zip(xs.tolist(), ys.tolist()))
            draw.polygon(pts, fill=idx)
    cid = np.asarray(img, dtype=np.int32)[::-1, :]  # row 0 = LAT_MIN, row NY-1 = LAT_MAX
    lons = np.linspace(LON_MIN + 0.25, LON_MAX - 0.25, NX)
    lats = np.linspace(LAT_MIN + 0.25, LAT_MAX - 0.25, NY)
    LON, LAT = np.meshgrid(lons, lats)
    return cid, iso_to_id, LON, LAT


def make_mask(cid: np.ndarray, iso_to_id: dict[str, int], codes: list[str]) -> np.ndarray:
    ids = [iso_to_id[c] for c in codes if c in iso_to_id]
    if not ids:
        return np.zeros_like(cid, dtype=bool)
    return np.isin(cid, ids)


def gauss_blob(LON: np.ndarray, LAT: np.ndarray, lon0: float, lat0: float, sx: float, sy: float, amp: float = 1.0) -> np.ndarray:
    return amp * np.exp(-0.5 * (((LON - lon0) / sx) ** 2 + ((LAT - lat0) / sy) ** 2))


def fbm_noise(rng: np.random.Generator, sigmas=(0.8, 2.2, 5.5), weights=(0.35, 0.40, 0.25)) -> np.ndarray:
    acc = np.zeros((NY, NX), dtype=np.float64)
    for s, w in zip(sigmas, weights):
        raw = rng.standard_normal((NY, NX))
        sm = gaussian_filter(raw, sigma=s, mode="wrap")
        sm = (sm - sm.mean()) / (sm.std() + 1e-12)
        acc += w * sm
    acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-12)
    return acc


def voronoi_blocks(rng: np.random.Generator, n_pts: int, LON: np.ndarray, LAT: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Generate angular sub-national / basin-like Voronoi cell IDs and random cell values."""
    px = rng.uniform(LON_MIN, LON_MAX, n_pts)
    py = rng.uniform(LAT_MIN, LAT_MAX, n_pts)
    tree = cKDTree(np.column_stack([px, py]))
    query = np.column_stack([LON.ravel(), LAT.ravel()])
    _, labels = tree.query(query, k=1)
    cell_vals = rng.random(n_pts)
    return labels.reshape(NY, NX), cell_vals[labels].reshape(NY, NX)


def upsample_grid(rng: np.random.Generator, cy: int, cx: int) -> np.ndarray:
    small = rng.random((cy, cx))
    im = Image.fromarray((small * 255).astype(np.uint8), mode="L").resize((NX, NY), resample=Image.NEAREST)
    return np.asarray(im, dtype=np.float64) / 255.0


def build_distance_to_ocean(land: np.ndarray) -> np.ndarray:
    """Fast Euclidean distance (in grid cells = 0.5 deg) from ocean inside land."""
    from scipy.ndimage import distance_transform_edt
    return distance_transform_edt(land)


def _ramp_from_hex(base_hex: str, n_bins: int, light_mix: float = 0.88, dark_scale: float = 0.42) -> list[str]:
    r, g, b = to_rgb(base_hex)
    c_light = (r + (1.0 - r) * light_mix, g + (1.0 - g) * light_mix, b + (1.0 - b) * light_mix)
    c_dark = (r * dark_scale, g * dark_scale, b * dark_scale)
    cmap = LinearSegmentedColormap.from_list("tmp", [c_light, (r, g, b), c_dark])
    return [matplotlib.colors.to_hex(cmap(t)) for t in np.linspace(0.0, 1.0, n_bins)]


def resolve_palettes():
    """Return 4 discrete hex palettes matching reference by default, or theme-aware when env hooks set."""
    orig = [
        ["#F2E6FF", "#D9B3FF", "#BF80FF", "#A64DFF", "#8C1AFF", "#6600CC", "#4D0099", "#330066", "#1A0033"],  # a (9)
        ["#E6F0FF", "#B3D1FF", "#80B3FF", "#4D94FF", "#1A75FF", "#0055E6", "#0044CC", "#0033AA", "#002288"],  # b (9)
        ["#FFFFCC", "#FFEB99", "#FFD966", "#FFB366", "#FFA366", "#FF8C66", "#FF751A", "#FF6600", "#CC5200"],  # c (9)
        ["#FFE6F0", "#FFB3D9", "#FF80C2", "#FF4DAB", "#FF1A94", "#E6006E", "#CC0059", "#B3004D", "#990040", "#800033"],  # d (10)
    ]
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_cmap:
        cm = plt.get_cmap(env_cmap)
        return [
            [matplotlib.colors.to_hex(cm(t)) for t in np.linspace(0.08, 0.98, 9)],
            [matplotlib.colors.to_hex(cm(t)) for t in np.linspace(0.12, 0.95, 9)],
            [matplotlib.colors.to_hex(cm(t)) for t in np.linspace(0.04, 0.94, 9)],
            [matplotlib.colors.to_hex(cm(t)) for t in np.linspace(0.10, 0.99, 10)],
        ]
    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        return [
            _ramp_from_hex(pal[0], 9),
            _ramp_from_hex(pal[1], 9),
            _ramp_from_hex(pal[2], 9),
            _ramp_from_hex(pal[3], 10),
        ]
    return orig


def generate_panel_data(cid: np.ndarray, iso_to_id: dict[str, int], LON: np.ndarray, LAT: np.ndarray):
    rng = np.random.default_rng(31201)
    land = cid > 0
    dist_coast = build_distance_to_ocean(land)
    n1 = fbm_noise(rng, sigmas=(0.7, 1.8, 4.0), weights=(0.35, 0.40, 0.25))
    n2 = fbm_noise(rng, sigmas=(1.1, 3.0, 7.0), weights=(0.30, 0.40, 0.30))
    n_fine = upsample_grid(rng, 140, 360)
    n_med = upsample_grid(rng, 70, 180)
    _, vor_coarse = voronoi_blocks(rng, 950, LON, LAT)
    _, vor_med = voronoi_blocks(rng, 2600, LON, LAT)
    _, vor_fine = voronoi_blocks(rng, 6800, LON, LAT)

    # ------------------------------------------------------------------
    # Panel a: Tropical cyclone / coastal flood exposure (Purple, bins 0..8)
    # ------------------------------------------------------------------
    a = np.full((NY, NX), np.nan, dtype=np.float64)
    coast_fade = np.exp(-dist_coast / 5.5)

    # Regional envelopes matching Fig. 1a
    reg_a = np.zeros((NY, NX), dtype=np.float64)
    # US Gulf & East coast + Mexico Gulf + Caribbean
    us_east = make_mask(cid, iso_to_id, ["USA", "MEX", "CUB", "HTI", "DOM", "JAM", "BHS", "PRI", "BLZ", "GTM", "HND", "NIC", "CRI"])
    gulf_atl = (
        gauss_blob(LON, LAT, -95.0, 26.5, 9.0, 6.5, 1.0)
        + gauss_blob(LON, LAT, -82.5, 29.0, 8.5, 8.5, 1.0)
        + gauss_blob(LON, LAT, -74.5, 38.5, 8.0, 7.0, 0.92)
        + gauss_blob(LON, LAT, -75.0, 20.5, 11.0, 5.0, 0.85)
    )
    reg_a = np.maximum(reg_a, us_east * np.clip(gulf_atl, 0, 1.0) * (0.28 + 0.72 * np.exp(-dist_coast / 4.2)))
    # Narrow sharp coastal core along US Gulf/FL/Carolinas/Mid-Atlantic
    us_core = make_mask(cid, iso_to_id, ["USA", "MEX"]) * np.exp(-dist_coast / 2.2) * np.clip(
        gauss_blob(LON, LAT, -90.0, 28.5, 11.0, 4.5, 1.15)
        + gauss_blob(LON, LAT, -79.0, 32.5, 6.5, 7.0, 1.05)
        + gauss_blob(LON, LAT, -71.5, 41.0, 5.0, 4.0, 0.95),
        0, 1.0,
    )
    reg_a = np.maximum(reg_a, us_core)
    # Caribbean / Yucatan
    carib = make_mask(cid, iso_to_id, ["CUB", "HTI", "DOM", "JAM", "BHS", "PRI", "BLZ"])
    reg_a = np.maximum(reg_a, carib * (0.48 + 0.35 * n1))
    # Faint inland tail across eastern North America / SE Greenland / UK
    na_faint = make_mask(cid, iso_to_id, ["USA", "CAN"]) * (
        gauss_blob(LON, LAT, -79.0, 36.0, 14.0, 10.0, 0.24)
        + gauss_blob(LON, LAT, -66.0, 45.0, 8.0, 5.0, 0.28)
    )
    reg_a = np.maximum(reg_a, na_faint * (0.55 + 0.45 * n2))
    grl_tip = make_mask(cid, iso_to_id, ["GRL"]) * gauss_blob(LON, LAT, -44.0, 64.5, 12.0, 8.0, 0.22)
    reg_a = np.maximum(reg_a, grl_tip)
    uk_irl = make_mask(cid, iso_to_id, ["GBR", "IRL"]) * (0.28 + 0.38 * coast_fade + 0.16 * n1)
    reg_a = np.maximum(reg_a, uk_irl)

    # South Asia — HUGE iconic purple patch across Bangladesh, India, Myanmar, Nepal
    sa_bgd = make_mask(cid, iso_to_id, ["BGD"])
    sa_ind = make_mask(cid, iso_to_id, ["IND"])
    sa_mmr = make_mask(cid, iso_to_id, ["MMR"])
    sa_oth = make_mask(cid, iso_to_id, ["LKA", "NPL", "BTN", "PAK"])
    sa_core = (
        gauss_blob(LON, LAT, 88.5, 22.8, 10.5, 6.2, 1.05)
        + gauss_blob(LON, LAT, 94.0, 19.5, 5.5, 6.0, 0.85)
        + gauss_blob(LON, LAT, 80.5, 14.5, 6.0, 7.0, 0.72)
        + gauss_blob(LON, LAT, 73.0, 22.0, 5.0, 4.5, 0.48)
    )
    reg_a = np.maximum(reg_a, sa_bgd * (0.68 + 0.24 * n1))
    reg_a = np.maximum(reg_a, sa_ind * np.clip(sa_core * 0.76 + 0.12 * n2, 0, 0.86))
    reg_a = np.maximum(reg_a, sa_mmr * np.clip(0.45 * coast_fade + 0.48 * sa_core, 0, 0.78))
    reg_a = np.maximum(reg_a, sa_oth * np.clip(sa_core * 0.65, 0, 0.58))

    # East & SE Asia: Eastern China coast, Taiwan, Korea, Japan, Philippines, Vietnam
    ea_chn = make_mask(cid, iso_to_id, ["CHN"])
    ea_coast_chn = ea_chn * np.exp(-dist_coast / 3.8) * (
        gauss_blob(LON, LAT, 118.5, 29.0, 11.0, 9.5, 1.08)
        + gauss_blob(LON, LAT, 113.0, 22.5, 7.5, 4.2, 0.96)
        + gauss_blob(LON, LAT, 121.0, 38.0, 6.0, 5.5, 0.62)
    )
    ea_chn_inland = ea_chn * gauss_blob(LON, LAT, 116.0, 28.0, 13.0, 9.0, 0.30) * (0.45 + 0.55 * n2)
    reg_a = np.maximum(reg_a, np.maximum(ea_coast_chn, ea_chn_inland))
    reg_a = np.maximum(reg_a, make_mask(cid, iso_to_id, ["TWN"]) * (0.72 + 0.22 * n1))
    reg_a = np.maximum(reg_a, make_mask(cid, iso_to_id, ["JPN"]) * (0.42 + 0.44 * coast_fade + 0.16 * n1))
    reg_a = np.maximum(reg_a, make_mask(cid, iso_to_id, ["KOR"]) * (0.30 + 0.38 * coast_fade + 0.14 * n1))
    reg_a = np.maximum(reg_a, make_mask(cid, iso_to_id, ["PHL"]) * (0.58 + 0.36 * n1))
    reg_a = np.maximum(reg_a, make_mask(cid, iso_to_id, ["VNM", "KHM"]) * np.clip(0.55 * coast_fade + 0.28 * n2, 0, 0.72) * (LAT > 10.5))

    # Madagascar & Mozambique coast
    reg_a = np.maximum(reg_a, make_mask(cid, iso_to_id, ["MDG"]) * (0.42 + 0.35 * gauss_blob(LON, LAT, 47.8, -18.5, 4.0, 7.5, 1.0) + 0.15 * n1))
    reg_a = np.maximum(reg_a, make_mask(cid, iso_to_id, ["MOZ"]) * np.exp(-dist_coast / 3.2) * gauss_blob(LON, LAT, 36.0, -18.5, 5.5, 7.5, 0.78))

    # Northern / NW / NE Australia (faint lilac + coastal hints)
    aus_n = make_mask(cid, iso_to_id, ["AUS"]) * (
        gauss_blob(LON, LAT, 126.0, -19.5, 9.5, 6.5, 0.46)
        + gauss_blob(LON, LAT, 138.0, -17.5, 8.5, 6.0, 0.38)
        + gauss_blob(LON, LAT, 148.5, -22.5, 5.5, 8.0, 0.44)
    )
    reg_a = np.maximum(reg_a, aus_n * (0.45 + 0.55 * vor_med))

    # Faint northern Russia / Western Europe coastal wisps seen in original
    eur_faint = make_mask(cid, iso_to_id, ["FRA", "ESP", "PRT", "NOR", "SWE", "RUS", "ISL"]) * (
        gauss_blob(LON, LAT, -4.0, 46.5, 9.0, 7.5, 0.18)
        + gauss_blob(LON, LAT, 135.0, 48.0, 12.0, 8.0, 0.16)
        + gauss_blob(LON, LAT, 102.0, 72.0, 28.0, 6.0, 0.14)
    )
    reg_a = np.maximum(reg_a, eur_faint * (0.4 + 0.6 * n2))

    # Subtle coastal grid modulation so edges look organic & crisp
    reg_a = reg_a * (0.80 + 0.24 * n_fine + 0.14 * vor_fine)
    mask_a = land & (reg_a > 0.12)
    # Map mostly into bright lilac–violet bins 0..5, only rarest coastal cores hitting bin 6
    vals_a = np.clip((reg_a[mask_a] - 0.12) / 1.05, 0.0, 0.999)
    a[mask_a] = np.floor((vals_a ** 1.18) * 7.2)
    # Soften Australia further to match sparse pale lilac in Fig. 1a
    aus_a = make_mask(cid, iso_to_id, ["AUS"]) & (~np.isnan(a))
    a[aus_a] = np.where(vor_med[aus_a] > 0.34, np.minimum(a[aus_a], 2.0), np.nan)
    # Keep tiny coastal maxima crisp in Bangladesh/East China/Philippines/US Gulf
    a = np.clip(a, 0, 6)

    # ------------------------------------------------------------------
    # Panel b: River flood / hydrological exposure (Blue, bins 0..8)
    # ------------------------------------------------------------------
    b = np.full((NY, NX), np.nan, dtype=np.float64)
    # Almost all land gets clean pale ice-blue bin 0 (leave Greenland unshaded)
    b[land] = 0.0
    grl_m = make_mask(cid, iso_to_id, ["GRL"])
    b[grl_m] = np.nan

    # Fine river-basin mosaic (sharper smaller basins, NO big polygonal Voronoi blobs!)
    basin_field = 0.35 * vor_med + 0.65 * vor_fine
    river_tex = 0.55 * n1 + 0.45 * n_fine

    # Regional intensity weights matching Fig. 1b
    hot_b = np.zeros((NY, NX), dtype=np.float64)
    # West Africa (strong!)
    hot_b += gauss_blob(LON, LAT, -12.0, 12.5, 5.2, 4.8, 0.95)
    hot_b += gauss_blob(LON, LAT, 2.5, 11.0, 9.0, 5.0, 0.88)
    hot_b += gauss_blob(LON, LAT, 14.5, 11.5, 6.0, 4.6, 0.85)
    # Central & East Africa
    hot_b += gauss_blob(LON, LAT, 22.5, -1.5, 6.8, 6.5, 0.82)
    hot_b += gauss_blob(LON, LAT, 33.5, 6.5, 5.5, 7.0, 0.78)
    hot_b += gauss_blob(LON, LAT, 34.0, -13.5, 5.5, 6.0, 0.72)
    # Central Asia (distinctive crisp patches!)
    hot_b += gauss_blob(LON, LAT, 63.0, 44.5, 9.5, 5.0, 0.98)
    hot_b += gauss_blob(LON, LAT, 73.0, 41.0, 6.0, 4.2, 0.92)
    hot_b += gauss_blob(LON, LAT, 52.0, 35.0, 7.5, 5.0, 0.68)
    # South & SE Asia
    hot_b += gauss_blob(LON, LAT, 71.5, 29.0, 4.8, 5.2, 0.82)
    hot_b += gauss_blob(LON, LAT, 88.0, 24.5, 6.0, 4.2, 0.72)
    hot_b += gauss_blob(LON, LAT, 103.5, 15.5, 7.0, 6.5, 0.88)
    hot_b += gauss_blob(LON, LAT, 113.0, 26.0, 7.5, 6.8, 0.56)
    hot_b += gauss_blob(LON, LAT, 109.0, -1.5, 8.5, 6.0, 0.68)
    # South America (Amazon/Orinoco/Parana) & Central America
    hot_b += gauss_blob(LON, LAT, -74.5, 4.5, 6.0, 6.0, 0.80)
    hot_b += gauss_blob(LON, LAT, -63.0, -15.5, 7.0, 7.0, 0.78)
    hot_b += gauss_blob(LON, LAT, -88.5, 14.5, 6.0, 3.8, 0.84)
    # Tiny pockets in Europe, North America, Australia
    hot_b += gauss_blob(LON, LAT, -91.0, 33.5, 6.0, 4.8, 0.44)
    hot_b += gauss_blob(LON, LAT, 8.0, 51.0, 8.0, 4.5, 0.38)
    hot_b += gauss_blob(LON, LAT, 142.0, -24.5, 6.5, 5.5, 0.38)
    hot_b = np.clip(hot_b, 0.0, 1.15)

    # Crisp localized watershed clusters on clean pale ice-blue land
    score_b = hot_b * (0.28 + 0.96 * basin_field) * (0.42 + 0.72 * river_tex)
    active_b = land & (~grl_m) & (score_b > 0.44)
    vb = np.clip((score_b[active_b] - 0.44) / 0.74, 0.0, 0.999)
    b[active_b] = 1.0 + np.floor((vb ** 1.08) * 8.0)

    # Very subtle soft sky-blue wisps (bin 1) using organic smooth noise (NO polygonal Voronoi!)
    soft_b = land & (~grl_m) & (b == 0.0) & (
        ((LAT < 30) & (LAT > -35) & (n2 > 0.58))
        | ((LAT >= 30) & (LAT < 68) & (n2 > 0.68))
    )
    b[soft_b] = 1.0
    # Crisp dark-blue core flecks
    speck_b = active_b & (hot_b > 0.65) & (vor_fine > 0.80)
    b[speck_b] = np.clip(b[speck_b] + 2.0, 0, 8)
    b = np.where(np.isnan(b), np.nan, np.clip(b, 0, 8))

    # ------------------------------------------------------------------
    # Panel c: Heatwave / multi-hazard exposure (Bright luminous cream-yellow + fine amber speckles!)
    # ------------------------------------------------------------------
    c = np.full((NY, NX), np.nan, dtype=np.float64)
    c_land = land & (~grl_m)  # Greenland stays pure white in Fig. 1c!
    # Fine multi-scale grain matching Fig. 1c
    tex_c = 0.52 * n_fine + 0.28 * vor_fine + 0.14 * vor_med + 0.06 * n2
    lat_wt = 0.50 + 0.22 * np.cos(np.deg2rad(LAT * 1.15))
    sahara_pale = gauss_blob(LON, LAT, 14.0, 23.0, 19.0, 8.8, 0.26)
    aus_pale = make_mask(cid, iso_to_id, ["AUS"]) * gauss_blob(LON, LAT, 134.0, -25.0, 13.5, 8.5, 0.30)
    can_n_pale = make_mask(cid, iso_to_id, ["CAN"]) * (LAT > 58.0) * 0.24
    rus_n_pale = make_mask(cid, iso_to_id, ["RUS"]) * (LAT > 60.0) * 0.16
    rich_c = (
        gauss_blob(LON, LAT, -58.0, -14.0, 16.0, 18.0, 0.18)
        + gauss_blob(LON, LAT, 18.0, 4.0, 20.0, 14.0, 0.14)
        + gauss_blob(LON, LAT, 22.0, 52.0, 20.0, 10.0, 0.16)
        + gauss_blob(LON, LAT, 108.0, 32.0, 18.0, 14.0, 0.14)
        + gauss_blob(LON, LAT, -108.0, 42.0, 18.0, 14.0, 0.12)
        + gauss_blob(LON, LAT, -152.0, 64.0, 10.0, 5.5, 0.18)
    )
    score_c = np.clip(0.58 * tex_c + 0.22 * lat_wt + rich_c - sahara_pale - aus_pale - can_n_pale - rus_n_pale, 0.0, 1.0)
    # Power 2.05 shifts most landmass to airy pale cream-yellow (#FFFFCC/#FFEB99/#FFD966) with crisp orange speckles!
    bins_c = np.floor((score_c ** 2.05) * 9.0)
    pale_blocks = c_land & (vor_coarse < 0.30) & (n_fine < 0.62)
    bins_c[pale_blocks] = np.minimum(bins_c[pale_blocks], 0.0)
    # Occasional crisp amber-orange accent specks (bins 5..7)
    accent_c = c_land & (score_c > 0.72) & (n_fine > 0.84)
    bins_c[accent_c] = np.maximum(bins_c[accent_c], 5.0 + np.floor((n_fine[accent_c] - 0.84) / 0.16 * 3.0))
    c[c_land] = np.clip(bins_c[c_land], 0, 8)

    # ------------------------------------------------------------------
    # Panel d: Negative deviation of output/crop yield (Pink–Magenta–Maroon)
    # ------------------------------------------------------------------
    d = np.full((NY, NX), np.nan, dtype=np.float64)
    # Crisp angular block texture (characteristic sub-national patches!)
    blk_d = 0.55 * vor_coarse + 0.30 * vor_med + 0.15 * n1
    # Helper to paint region blobs
    hot_d = np.zeros((NY, NX), dtype=np.float64)

    # 1. Canada: iconic vivid magenta patch west of Hudson Bay + Alberta/PNW
    can_m = make_mask(cid, iso_to_id, ["CAN"])
    hot_d = np.maximum(hot_d, can_m * gauss_blob(LON, LAT, -95.0, 57.5, 7.5, 5.2, 1.05))
    hot_d = np.maximum(hot_d, can_m * gauss_blob(LON, LAT, -118.0, 53.5, 6.5, 5.0, 0.72))
    # 2. Western USA & Mexico
    usamex = make_mask(cid, iso_to_id, ["USA", "MEX"])
    hot_d = np.maximum(hot_d, usamex * (
        gauss_blob(LON, LAT, -116.5, 38.5, 6.5, 6.0, 0.66)
        + gauss_blob(LON, LAT, -106.0, 29.0, 6.0, 6.5, 0.68)
        + gauss_blob(LON, LAT, -97.5, 22.0, 5.5, 4.5, 0.58)
    ))
    # 3. South America: sharp Andes strip (Peru/Chile/Argentina) + NE Brazil specks
    sa_m = make_mask(cid, iso_to_id, ["PER", "CHL", "ARG", "BOL"])
    andes_axis = np.exp(-0.5 * ((LON - (-70.0 + 0.08 * (LAT + 25.0))) / 3.4) ** 2) * ((LAT > -54) & (LAT < -6))
    hot_d = np.maximum(hot_d, sa_m * andes_axis * (0.62 + 0.42 * np.exp(-0.5 * ((LAT + 30.0) / 14.0) ** 2)))
    hot_d = np.maximum(hot_d, make_mask(cid, iso_to_id, ["BRA"]) * gauss_blob(LON, LAT, -42.0, -9.0, 5.5, 4.5, 0.48))

    # 4. Scandinavia (Norway/Sweden) + faint southern Europe
    scand = make_mask(cid, iso_to_id, ["NOR", "SWE", "FIN"])
    hot_d = np.maximum(hot_d, scand * gauss_blob(LON, LAT, 17.0, 66.5, 9.0, 4.5, 0.85))
    hot_d = np.maximum(hot_d, make_mask(cid, iso_to_id, ["ESP", "PRT", "ITA", "GRC"]) * gauss_blob(LON, LAT, 4.0, 40.0, 12.0, 4.0, 0.42))

    # 5. Africa: HUGE Sahel belt + Horn of Africa + Southern Africa
    sahel_codes = ["MRT", "SEN", "GMB", "GNB", "MLI", "BFA", "NER", "NGA", "TCD", "SDN", "SSD", "CMR", "ERI", "ETH", "SOM", "KEN", "DJI"]
    sahel_m = make_mask(cid, iso_to_id, sahel_codes)
    sahel_env = (
        gauss_blob(LON, LAT, -4.0, 14.5, 13.5, 5.5, 1.05)
        + gauss_blob(LON, LAT, 16.0, 13.5, 12.0, 5.8, 1.02)
        + gauss_blob(LON, LAT, 36.5, 12.0, 9.5, 7.0, 0.94)
        + gauss_blob(LON, LAT, 42.0, 4.5, 6.5, 5.5, 0.72)
    )
    hot_d = np.maximum(hot_d, sahel_m * np.clip(sahel_env, 0, 1.15))

    s_afr_m = make_mask(cid, iso_to_id, ["ZAF", "NAM", "BWA", "ZWE", "MOZ", "AGO", "LSO"])
    s_afr_env = (
        gauss_blob(LON, LAT, 22.5, -28.0, 8.5, 7.5, 0.82)
        + gauss_blob(LON, LAT, 15.5, -21.0, 5.0, 5.5, 0.70)
        + gauss_blob(LON, LAT, 34.5, -20.5, 5.0, 5.5, 0.62)
    )
    hot_d = np.maximum(hot_d, s_afr_m * np.clip(s_afr_env, 0, 1.0))

    # 6. Middle East & Central Asia
    meca_codes = ["TUR", "SYR", "IRQ", "IRN", "AFG", "PAK", "TKM", "UZB", "KAZ", "KGZ", "TJK", "SAU", "YEM", "OMN"]
    meca_m = make_mask(cid, iso_to_id, meca_codes)
    meca_env = (
        gauss_blob(LON, LAT, 48.0, 34.5, 11.5, 6.5, 0.94)
        + gauss_blob(LON, LAT, 63.5, 34.5, 10.0, 6.5, 0.96)
        + gauss_blob(LON, LAT, 70.0, 43.0, 12.0, 6.0, 0.78)
        + gauss_blob(LON, LAT, 44.0, 20.0, 8.0, 6.5, 0.62)
    )
    hot_d = np.maximum(hot_d, meca_m * np.clip(meca_env, 0, 1.10))

    # 7. HUGE centerpiece in China / Mongolia / Northern India / SE Asia
    asia_codes = ["CHN", "MNG", "IND", "NPL", "BTN", "MMR", "THA", "LAO", "VNM"]
    asia_m = make_mask(cid, iso_to_id, asia_codes)
    chn_outer = gauss_blob(LON, LAT, 103.5, 37.5, 22.0, 12.5, 0.56)
    chn_core = (
        gauss_blob(LON, LAT, 101.5, 35.5, 11.5, 6.5, 1.15)
        + gauss_blob(LON, LAT, 112.0, 37.5, 8.5, 5.5, 0.98)
        + gauss_blob(LON, LAT, 88.5, 33.5, 9.5, 5.5, 0.78)
        + gauss_blob(LON, LAT, 102.5, 27.5, 7.5, 5.0, 0.76)
        + gauss_blob(LON, LAT, 78.5, 30.0, 7.5, 5.0, 0.78)
    )
    hot_d = np.maximum(hot_d, asia_m * np.clip(np.maximum(chn_outer, chn_core), 0, 1.15))

    # 8. Australia (SW wheatbelt + SE NSW/VIC/SA + Queensland)
    aus_m = make_mask(cid, iso_to_id, ["AUS"])
    aus_env = (
        gauss_blob(LON, LAT, 119.0, -31.0, 6.0, 4.0, 0.85)
        + gauss_blob(LON, LAT, 144.0, -33.0, 7.0, 5.0, 0.82)
        + gauss_blob(LON, LAT, 147.0, -24.0, 4.5, 4.5, 0.60)
    )
    hot_d = np.maximum(hot_d, aus_m * np.clip(aus_env, 0, 1.0))

    # Combine with sharp angular Voronoi sub-national block texture (ZERO soft oval look!)
    blk_hard = 0.50 * vor_med + 0.35 * vor_coarse + 0.15 * vor_fine
    score_d = hot_d * (0.35 + 0.90 * blk_hard)
    # Hard blocky cutouts break ovals into authentic crisp agricultural districts
    keep_d = (vor_med > 0.26) & (vor_coarse > 0.16)
    active_d = land & (hot_d > 0.30) & (score_d > 0.34) & keep_d
    vd = np.clip((score_d[active_d] - 0.34) / 0.82, 0.0, 0.999)
    # Quantize strictly into 10 discrete bins, heavily modulated by vor_med for crisp flat district facets
    facet = np.clip(0.55 * vd + 0.45 * vor_med[active_d], 0.0, 0.999)
    d[active_d] = np.floor((facet ** 1.02) * 10.0)
    # Emphasize pale outer pink envelope across China/Mongolia/NE China
    chn_pale = make_mask(cid, iso_to_id, ["CHN", "MNG"]) & (chn_outer > 0.22) & np.isnan(d) & (vor_coarse > 0.24)
    d[chn_pale] = np.where(vor_med[chn_pale] > 0.62, 2.0, 1.0)
    # Also crisp pale pink outer fringe around Sahel/Middle East
    sahel_pale = (sahel_m | meca_m) & (hot_d > 0.22) & np.isnan(d) & (vor_med > 0.64)
    d[sahel_pale] = 1.0
    d = np.where(np.isnan(d), np.nan, np.clip(d, 0, 9))

    return a, b, c, d


def build_border_segments(world: dict[str, list[np.ndarray]]) -> list[np.ndarray]:
    segs: list[np.ndarray] = []
    for rings in world.values():
        for ring in rings:
            segs.append(ring)
    return segs


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    world = load_world_lonlat()
    cid, iso_to_id, LON, LAT = rasterize_world(world)
    borders = build_border_segments(world)
    data_a, data_b, data_c, data_d = generate_panel_data(cid, iso_to_id, LON, LAT)
    pal_a, pal_b, pal_c, pal_d = resolve_palettes()

    # Exact 1727x970 aspect ratio (1.7804)
    fig = plt.figure(figsize=(12.0, 6.74), facecolor="#FFFFFF")

    panels = [
        {
            "letter": "a",
            "data": data_a,
            "colors": pal_a,
            "n_bins": 9,
            "tick_pos": np.arange(10),
            "tick_labels": ["0", "0.01", "0.02", "0.05", "0.1", "0.2", "0.4", "0.6", "0.8", "1.0"],
            "xlabel": "平均暴露占比 (2000–2019)",
            "map_rect": [0.010, 0.658, 0.460, 0.320],
            "cbar_rect": [0.044, 0.618, 0.402, 0.012],
            "let_xy": (0.014, 0.984),
        },
        {
            "letter": "b",
            "data": data_b,
            "colors": pal_b,
            "n_bins": 9,
            "tick_pos": np.arange(10),
            "tick_labels": ["0", "0.01", "0.02", "0.03", "0.04", "0.05", "0.10", "0.25", "0.50", "1.00"],
            "xlabel": "平均暴露占比 (2000–2019)",
            "map_rect": [0.518, 0.658, 0.460, 0.320],
            "cbar_rect": [0.546, 0.618, 0.402, 0.012],
            "let_xy": (0.522, 0.984),
        },
        {
            "letter": "c",
            "data": data_c,
            "colors": pal_c,
            "n_bins": 9,
            "tick_pos": np.arange(10),
            "tick_labels": ["0", "0.10", "0.20", "0.30", "0.40", "0.50", "0.60", "0.70", "0.80", "1.00"],
            "xlabel": "平均暴露占比 (2000–2019)",
            "map_rect": [0.010, 0.138, 0.460, 0.320],
            "cbar_rect": [0.044, 0.098, 0.402, 0.012],
            "let_xy": (0.014, 0.464),
        },
        {
            "letter": "d",
            "data": data_d,
            "colors": pal_d,
            "n_bins": 10,
            "tick_pos": np.array([0, 2, 4, 6, 8, 10]),
            "tick_labels": ["0", "0.2", "0.4", "0.6", "0.8", "1.0"],
            "xlabel": "相对十年均值的平均产出负偏差 (2000–2016)",
            "map_rect": [0.518, 0.138, 0.460, 0.320],
            "cbar_rect": [0.546, 0.098, 0.402, 0.012],
            "let_xy": (0.522, 0.464),
        },
    ]

    for p in panels:
        ax = fig.add_axes(p["map_rect"], facecolor="#FFFFFF")
        cmap = ListedColormap(p["colors"])
        cmap.set_bad("#FFFFFF", alpha=0.0)
        bounds = np.arange(-0.5, p["n_bins"] + 0.5, 1.0)
        norm = BoundaryNorm(bounds, cmap.N)

        ax.imshow(
            p["data"],
            origin="lower",
            extent=[LON_MIN, LON_MAX, LAT_MIN, LAT_MAX],
            cmap=cmap,
            norm=norm,
            interpolation="nearest",
            aspect="auto",
            zorder=2,
        )
        # Subtle crisp country boundaries on top
        lc = LineCollection(borders, colors="#C8C8C8", linewidths=0.28, zorder=3, antialiased=True)
        ax.add_collection(lc)

        ax.set_xlim(LON_MIN, LON_MAX)
        ax.set_ylim(LAT_MIN, LAT_MAX)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

        # Panel letter (a, b, c, d) in figure coords matching Nature style
        fig.text(
            p["let_xy"][0],
            p["let_xy"][1],
            p["letter"],
            fontsize=16.5,
            fontweight="bold",
            color="#111111",
            ha="left",
            va="top",
            family="DejaVu Sans",
        )

        # Discrete horizontal colorbar
        cax = fig.add_axes(p["cbar_rect"])
        cbar_img = np.arange(p["n_bins"], dtype=np.float64)[None, :]
        cax.imshow(
            cbar_img,
            origin="lower",
            extent=[0.0, float(p["n_bins"]), 0.0, 1.0],
            cmap=cmap,
            norm=norm,
            interpolation="nearest",
            aspect="auto",
        )
        cax.set_xlim(0.0, float(p["n_bins"]))
        cax.set_ylim(0.0, 1.0)
        cax.set_yticks([])
        cax.set_xticks(p["tick_pos"])
        cax.set_xticklabels(p["tick_labels"], fontsize=9.2, color="#1A1A1A")
        cax.tick_params(axis="x", which="major", direction="out", length=4.5, width=0.75, pad=4.0, color="#1A1A1A")
        for sp in cax.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.75)
            sp.set_edgecolor("#1A1A1A")
        cax.set_xlabel(p["xlabel"], fontsize=10.5, labelpad=6.8, color="#111111")

    # Save with exact framing preserving 1.78 AR
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
