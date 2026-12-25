# -*- coding: utf-8 -*-
"""d00437: 全球空间覆盖面积地图与纬度分布 (1:1 standalone matplotlib replication).

Layout mirrors Nature Food style:
- Panel a: Global Robinson-projected map of spatial coverage intensity (no Antarctica)
- Panel b: Latitudinal stacked area profile of coverage by 10 component categories
- Panel c: Global Robinson-projected map of normalized composite index (% 综合指标)
- Panel d: Latitudinal stacked area profile of composite index + 2-column legend
- Panel e: 5 regional zoom inset maps (组分 H, 组分 A, 组分 F, 组分 I, 组分 D)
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
import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.patches as mpatches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from scipy.interpolate import CubicSpline  # noqa: E402
from scipy.ndimage import gaussian_filter  # noqa: E402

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

# ---------------------------------------------------------------------------
# Color & theme helpers
# ---------------------------------------------------------------------------
_CAT_LABELS = [
    "组分 A",
    "组分 B",
    "组分 C",
    "组分 D",
    "组分 E",
    "组分 F",
    "组分 G",
    "组分 H",
    "组分 I",
    "其他",
]

_REF_CAT_COLORS = [
    "#F2B649",  # 组分 A (amber gold)
    "#6CD4F0",  # 组分 B (sky blue)
    "#ED4752",  # 组分 C (coral red)
    "#1EC773",  # 组分 D (emerald green)
    "#F5EC2B",  # 组分 E (lemon yellow)
    "#BA389C",  # 组分 F (magenta)
    "#14DBB5",  # 组分 G (turquoise)
    "#F58D54",  # 组分 H (warm orange)
    "#936DE0",  # 组分 I (soft violet)
    "#CFCFEC",  # 其他   (pale lavender)
]

_REF_CMAP_STOPS = [
    (0.00, "#4E92AC"),
    (0.22, "#74C0B5"),
    (0.45, "#DCE8A8"),
    (0.65, "#F2CF72"),
    (0.82, "#EC7D48"),
    (1.00, "#DF1F1B"),
]


def _resolve_theme():
    pal_env = (os.environ.get("NMA_FIG_PALETTE", "") or "").strip()
    cus_env = (os.environ.get("NMA_FIG_CUSTOM_COLORS", "") or "").strip()
    cmap_env = (os.environ.get("NMA_FIG_CMAP", "") or "").strip()

    if pal_env or cus_env:
        base = list(get_palette("auto"))
        if len(base) < 10:
            # Extend deterministically with slightly shifted hues/tints
            extra = []
            for i in range(10 - len(base)):
                rgb = np.array(mcolors.to_rgb(base[i % len(base)]))
                shifted = np.clip(rgb * 0.72 + 0.28 * np.array([0.85, 0.90, 0.95]), 0, 1)
                extra.append(mcolors.to_hex(shifted))
            cat_colors = (base + extra)[:10]
        else:
            cat_colors = base[:10]
        land_hex = "#CFD5DA"
    else:
        cat_colors = list(_REF_CAT_COLORS)
        land_hex = "#D4D5D4"

    if cmap_env:
        intensity_cmap = plt.get_cmap(cmap_env)
    else:
        intensity_cmap = mcolors.LinearSegmentedColormap.from_list(
            "ref_intensity", _REF_CMAP_STOPS, N=256
        )

    return cat_colors, land_hex, intensity_cmap


# ---------------------------------------------------------------------------
# Spatial hotspot definitions for 10 categories (lon, lat, sx, sy, w_area, w_idx)
# ---------------------------------------------------------------------------
_HOTSPOTS: list[list[tuple[float, float, float, float, float, float]]] = [
    # 0: 组分 A (Americas core, NE Asia, Central India)
    [
        (-52.5, -14.5, 4.5, 4.5, 0.95, 1.35),
        (-50.5, -22.5, 3.8, 3.8, 1.00, 1.45),
        (-54.5, -28.0, 3.2, 3.0, 0.95, 1.25),
        (-61.5, -32.5, 3.5, 3.2, 0.95, 0.85),
        (-60.5, -25.5, 2.8, 2.5, 0.75, 1.10),
        (-46.5, -12.0, 2.6, 2.6, 0.72, 1.20),
        (-56.5, -17.0, 2.8, 2.6, 0.72, 1.25),
        (-92.0, 41.5, 5.8, 3.0, 0.95, 0.35),
        (-86.5, 39.5, 4.2, 2.6, 0.85, 0.32),
        (-96.0, 44.0, 3.5, 2.5, 0.78, 0.25),
        (-90.5, 34.0, 2.2, 2.5, 0.65, 0.35),
        (125.5, 46.0, 3.6, 2.5, 0.72, 0.38),
        (77.0, 22.8, 3.2, 2.2, 0.82, 0.88),
        (117.5, 34.5, 2.5, 2.0, 0.45, 0.40),
        (27.5, -27.5, 2.6, 2.0, 0.38, 0.55),
    ],
    # 1: 组分 B (West Africa Sahel belt, India, E China, Sudan)
    [
        (-13.5, 14.0, 3.0, 1.8, 0.75, 0.65),
        (7.5, 12.2, 5.5, 1.9, 0.88, 0.75),
        (-2.5, 12.5, 3.8, 1.8, 0.72, 0.60),
        (28.0, 12.5, 4.5, 2.2, 0.70, 0.62),
        (71.5, 22.0, 2.4, 1.8, 0.72, 0.85),
        (78.5, 15.8, 2.6, 2.0, 0.68, 0.85),
        (116.8, 35.5, 3.2, 2.2, 0.65, 0.48),
        (113.5, 23.0, 2.5, 1.8, 0.40, 0.65),
        (96.0, 20.5, 1.8, 1.6, 0.42, 0.72),
        (-63.5, -33.0, 2.0, 1.8, 0.38, 0.38),
        (-84.5, 31.8, 2.6, 1.5, 0.38, 0.35),
    ],
    # 2: 组分 C (Black Sea / Steppe belt, S America, Balkans)
    [
        (33.5, 48.0, 5.5, 2.4, 1.00, 0.38),
        (41.5, 46.5, 4.5, 2.4, 0.90, 0.36),
        (27.5, 44.5, 3.4, 2.2, 0.72, 0.35),
        (51.0, 51.0, 5.0, 2.2, 0.68, 0.30),
        (20.5, 46.5, 2.6, 1.8, 0.60, 0.32),
        (-62.5, -34.5, 2.8, 2.5, 0.58, 0.40),
        (2.0, 44.5, 2.8, 2.0, 0.52, 0.35),
        (-4.5, 39.5, 2.5, 1.8, 0.48, 0.58),
        (28.0, 40.5, 2.5, 1.6, 0.48, 0.48),
        (115.0, 43.0, 4.0, 1.8, 0.45, 0.35),
        (27.5, -26.5, 2.4, 1.8, 0.40, 0.45),
    ],
    # 3: 组分 D (Yangtze / Central China, Europe, Canada, N India, Australia)
    [
        (112.5, 30.8, 4.2, 2.4, 0.88, 0.72),
        (106.5, 30.2, 3.2, 2.2, 0.85, 0.75),
        (117.5, 31.2, 3.2, 2.2, 0.80, 0.65),
        (114.0, 27.8, 2.8, 1.8, 0.65, 0.65),
        (102.5, 25.8, 2.6, 1.8, 0.60, 0.78),
        (76.5, 27.2, 3.5, 2.0, 0.75, 0.80),
        (83.5, 26.2, 3.0, 1.8, 0.68, 0.82),
        (10.5, 51.8, 4.8, 2.4, 0.72, 0.34),
        (2.5, 48.2, 3.5, 2.2, 0.65, 0.32),
        (19.0, 52.0, 3.5, 2.0, 0.62, 0.32),
        (-107.0, 52.5, 5.5, 2.2, 0.78, 0.25),
        (117.8, -32.8, 2.2, 1.8, 0.52, 0.68),
        (145.5, -35.2, 2.6, 1.8, 0.48, 0.52),
    ],
    # 4: 组分 E (NW India, Indus, Xinjiang, Texas, Central Asia, W Africa)
    [
        (71.5, 22.8, 2.6, 2.0, 0.85, 0.80),
        (76.5, 19.8, 2.8, 2.4, 0.85, 0.82),
        (72.0, 29.0, 3.0, 2.2, 0.82, 0.75),
        (79.5, 16.5, 2.4, 2.0, 0.68, 0.80),
        (82.5, 41.2, 4.0, 1.8, 0.82, 0.45),
        (-101.0, 33.2, 3.0, 1.9, 0.75, 0.35),
        (-90.5, 33.0, 1.9, 2.2, 0.58, 0.35),
        (65.5, 40.5, 3.5, 1.8, 0.72, 0.42),
        (-5.0, 12.2, 3.2, 1.8, 0.62, 0.65),
        (3.5, 10.5, 3.0, 1.8, 0.58, 0.65),
        (-45.0, -13.0, 2.2, 2.0, 0.52, 0.78),
        (148.0, -29.5, 2.4, 2.2, 0.48, 0.45),
    ],
    # 5: 组分 F (Philippines, Maritime archipelagos, S India, Sri Lanka)
    [
        (123.5, 13.0, 2.0, 2.8, 0.98, 1.65),
        (125.0, 7.8, 2.2, 2.2, 0.95, 1.68),
        (121.0, 14.5, 1.8, 2.4, 0.88, 1.55),
        (122.8, 10.6, 2.0, 1.8, 0.92, 1.60),
        (119.5, 9.8, 1.4, 1.8, 0.72, 1.45),
        (124.2, 1.0, 2.0, 1.6, 0.82, 1.55),
        (120.2, -3.5, 2.2, 2.4, 0.78, 1.45),
        (116.5, -8.3, 3.0, 1.3, 0.72, 1.45),
        (129.0, -3.5, 2.0, 1.6, 0.68, 1.48),
        (76.2, 10.2, 1.8, 2.2, 0.85, 1.35),
        (80.6, 7.6, 1.4, 1.6, 0.78, 1.45),
        (106.8, -6.9, 3.4, 1.4, 0.78, 1.35),
        (106.0, 10.2, 1.8, 1.4, 0.62, 1.20),
        (145.0, -5.5, 2.8, 1.8, 0.58, 1.35),
        (-36.5, -8.5, 1.8, 2.2, 0.48, 0.95),
        (39.0, -7.2, 1.8, 2.5, 0.52, 0.95),
        (-102.0, 18.0, 2.0, 1.4, 0.45, 0.90),
    ],
    # 6: 组分 G (Sudan, Myanmar, Gujarat/MP, Nigeria, Tanzania)
    [
        (31.5, 12.8, 3.6, 2.0, 0.88, 0.72),
        (25.5, 12.0, 2.8, 1.8, 0.72, 0.65),
        (95.5, 20.5, 1.9, 2.2, 0.82, 0.88),
        (72.5, 22.8, 2.4, 1.8, 0.68, 0.78),
        (77.5, 24.5, 2.4, 1.8, 0.62, 0.75),
        (8.0, 9.5, 3.0, 2.0, 0.62, 0.72),
        (37.5, -8.5, 2.4, 2.2, 0.55, 0.75),
        (36.5, 11.8, 2.2, 2.0, 0.52, 0.68),
    ],
    # 7: 组分 H (Sumatra, Malay Peninsula, Borneo, Papua, W Africa Gulf)
    [
        (99.8, 2.4, 2.2, 2.6, 1.00, 1.75),
        (102.2, -0.8, 2.4, 2.4, 0.98, 1.75),
        (104.0, -3.2, 2.0, 2.0, 0.92, 1.65),
        (96.8, 4.2, 1.8, 1.8, 0.82, 1.60),
        (102.0, 3.5, 1.8, 2.2, 0.95, 1.72),
        (111.5, 0.5, 2.4, 2.2, 0.92, 1.70),
        (114.2, 2.2, 2.2, 2.0, 0.92, 1.72),
        (116.5, 4.8, 2.0, 1.8, 0.90, 1.70),
        (114.5, -2.5, 2.8, 1.8, 0.88, 1.65),
        (117.5, 0.8, 2.0, 1.8, 0.85, 1.65),
        (99.2, 8.8, 1.5, 1.8, 0.68, 1.25),
        (135.5, -3.2, 2.4, 1.6, 0.65, 1.52),
        (147.0, -6.8, 2.2, 1.5, 0.60, 1.48),
        (6.5, 5.5, 3.0, 1.8, 0.72, 1.20),
        (-3.5, 5.8, 2.6, 1.6, 0.65, 1.18),
        (-76.5, 4.0, 2.0, 2.2, 0.58, 1.25),
        (-83.5, 9.2, 1.5, 1.3, 0.48, 1.15),
    ],
    # 8: 组分 I (Iberia, Italy, Greece, Maghreb, Aegean/Levant)
    [
        (-4.8, 37.8, 2.6, 1.4, 1.00, 1.75),
        (-3.5, 39.2, 2.4, 1.5, 0.95, 1.72),
        (-1.2, 38.6, 2.2, 1.4, 0.90, 1.68),
        (-6.8, 39.0, 1.8, 1.5, 0.88, 1.65),
        (-7.8, 38.2, 1.6, 1.8, 0.82, 1.58),
        (-2.2, 41.0, 2.0, 1.3, 0.72, 1.40),
        (16.2, 41.0, 1.8, 1.4, 0.95, 1.68),
        (14.5, 37.5, 1.8, 1.2, 0.90, 1.65),
        (16.2, 39.2, 1.4, 1.4, 0.85, 1.60),
        (11.2, 43.2, 1.5, 1.2, 0.75, 1.35),
        (9.2, 40.0, 1.2, 1.2, 0.78, 1.42),
        (22.5, 37.5, 1.8, 1.4, 0.88, 1.55),
        (24.8, 35.3, 1.4, 0.8, 0.78, 1.50),
        (10.2, 35.2, 1.8, 1.6, 0.92, 1.65),
        (4.5, 36.2, 2.2, 1.2, 0.72, 1.15),
        (-5.5, 32.8, 2.4, 1.4, 0.75, 1.10),
        (27.5, 38.6, 1.8, 1.4, 0.78, 1.22),
        (36.0, 36.8, 1.8, 1.2, 0.72, 1.18),
        (35.8, 33.0, 1.2, 1.4, 0.65, 1.15),
    ],
    # 9: 其他 (diverse secondary belts)
    [
        (16.5, 48.0, 4.5, 2.2, 0.62, 0.35),
        (115.0, 36.5, 4.2, 2.8, 0.58, 0.45),
        (78.0, 21.0, 3.8, 3.0, 0.58, 0.65),
        (10.0, 10.5, 6.0, 2.5, 0.55, 0.60),
        (-89.0, 38.0, 5.5, 3.0, 0.48, 0.25),
        (-53.0, -20.0, 4.5, 3.5, 0.50, 0.70),
        (103.5, 13.5, 3.2, 2.5, 0.52, 0.88),
        (101.0, 1.5, 3.0, 2.5, 0.48, 0.92),
        (35.0, 49.0, 5.0, 2.2, 0.55, 0.32),
        (46.5, -19.5, 1.8, 3.0, 0.42, 1.15),
        (-88.0, 14.5, 3.5, 2.0, 0.45, 1.10),
        (35.0, 0.0, 3.2, 3.2, 0.48, 0.78),
        (119.0, -32.0, 2.5, 2.0, 0.40, 0.55),
    ],
]


def _make_fbm_noise(ny: int, nx: int, rng: np.random.Generator) -> np.ndarray:
    """Multi-scale smooth-plus-speckled agricultural texture in [0, 1]."""
    coarse = gaussian_filter(rng.standard_normal((ny, nx)), sigma=max(3.0, nx / 90.0))
    mid = gaussian_filter(rng.standard_normal((ny, nx)), sigma=max(1.4, nx / 210.0))
    fine = gaussian_filter(rng.standard_normal((ny, nx)), sigma=max(0.65, nx / 520.0))
    micro = rng.standard_normal((ny, nx))
    for arr in (coarse, mid, fine):
        s = arr.std()
        if s > 1e-8:
            arr /= s
    f = 0.34 * coarse + 0.30 * mid + 0.22 * fine + 0.14 * micro
    f = (f - f.min()) / (f.max() - f.min() + 1e-8)
    return f


def _make_warped_mask_field(ny: int, nx: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return (dx_norm, dy_norm, patch_field, grain_field) for natural non-circular clusters."""
    # Smooth domain warp in pixel space breaks every Gaussian ellipse into organic river/basin shapes
    wx = gaussian_filter(rng.standard_normal((ny, nx)), sigma=max(4.5, nx / 55.0))
    wy = gaussian_filter(rng.standard_normal((ny, nx)), sigma=max(4.5, nx / 55.0))
    wx /= max(wx.std(), 1e-8)
    wy /= max(wy.std(), 1e-8)
    # Fine ridge/fragmentation noise creates realistic parcel gaps and speckled edges
    patch = _make_fbm_noise(ny, nx, rng)
    grain_c = gaussian_filter(rng.standard_normal((ny, nx)), sigma=max(0.75, nx / 480.0))
    grain_c = (grain_c - grain_c.min()) / (grain_c.max() - grain_c.min() + 1e-8)
    grain = np.clip(0.55 * grain_c + 0.45 * rng.random((ny, nx)), 0.0, 1.0)
    return wx, wy, patch, grain


def _rasterize_land_mask(
    world: dict[str, list[np.ndarray]],
    lon_min: float,
    lon_max: float,
    lat_min: float,
    lat_max: float,
    nx: int,
    ny: int,
) -> np.ndarray:
    """Rasterize Natural Earth 110m polygons (excluding Antarctica) to a bool mask."""
    img = Image.new("L", (nx, ny), 0)
    draw = ImageDraw.Draw(img)
    sx = (nx - 1) / (lon_max - lon_min)
    sy = (ny - 1) / (lat_max - lat_min)
    for code, polys in world.items():
        if code == "ATA":
            continue
        for poly in polys:
            if (
                poly[:, 0].max() < lon_min
                or poly[:, 0].min() > lon_max
                or poly[:, 1].max() < lat_min
                or poly[:, 1].min() > lat_max
            ):
                continue
            pts = [
                (float((x - lon_min) * sx), float((lat_max - y) * sy))
                for x, y in poly
            ]
            if len(pts) >= 3:
                draw.polygon(pts, fill=255)
    return np.asarray(img) > 127


def _eval_fields(
    lon_grid: np.ndarray,
    lat_grid: np.ndarray,
    land_mask: np.ndarray,
    seed: int = 42,
    cats: list[int] | None = None,
    sharpness: float = 1.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Evaluate organic, non-circular agricultural area & composite-index fields."""
    rng = np.random.default_rng(seed)
    ny, nx = lon_grid.shape
    wx, wy, patch, grain = _make_warped_mask_field(ny, nx, rng)
    patch2 = _make_fbm_noise(ny, nx, rng)
    speckle = rng.random((ny, nx))

    # Domain-warped lon/lat coordinates eliminate circular blob symmetry
    lg_w = lon_grid + wx * 3.2
    tg_w = lat_grid + wy * 2.1

    cat_list = list(range(len(_HOTSPOTS))) if cats is None else cats
    area_tot = np.zeros((ny, nx), dtype=np.float32)
    idx_tot = np.zeros((ny, nx), dtype=np.float32)

    for ci in cat_list:
        blobs = _HOTSPOTS[ci]
        layer_a = np.zeros((ny, nx), dtype=np.float32)
        layer_i = np.zeros((ny, nx), dtype=np.float32)
        for lon0, lat0, sx, sy, wa, wi in blobs:
            d2 = ((lg_w - lon0) / (sx * sharpness)) ** 2 + (
                (tg_w - lat0) / (sy * sharpness)
            ) ** 2
            m = d2 < 8.5
            if not np.any(m):
                continue
            g = np.exp(-0.55 * d2[m]).astype(np.float32)
            layer_a[m] = np.maximum(layer_a[m], g * wa)
            layer_i[m] = np.maximum(layer_i[m], g * wi)
        area_tot += layer_a
        idx_tot += layer_i

    # Add realistic sparse temperate/tropical background belts (steppe, E China, US, Africa)
    if cats is None:
        desert = (
            ((lat_grid > 17) & (lat_grid < 33) & (lon_grid > -16) & (lon_grid < 58))
            | ((lat_grid > -30) & (lat_grid < -18) & (lon_grid > 116) & (lon_grid < 145))
            | ((lat_grid > 29) & (lat_grid < 44) & (lon_grid > 79) & (lon_grid < 99))
            | ((lat_grid > 59))
            | ((lat_grid < -40))
        )
        # Steppe belt across Ukraine / Russia / Kazakhstan / N China
        steppe = (
            np.exp(-0.5 * ((tg_w - 50.5) / 4.2) ** 2)
            * np.exp(-0.5 * ((lg_w - 42.0) / 28.0) ** 2)
            * 0.34
        )
        # Broad E/SE China farming belt (important for both panel a and panel c)
        china_bg = (
            np.exp(-0.5 * ((lg_w - 111.0) / 9.5) ** 2)
            * np.exp(-0.5 * ((tg_w - 29.5) / 7.5) ** 2)
            * 0.38
        )
        # Broad Europe & E US background
        eur_bg = (
            np.exp(-0.5 * ((lg_w - 14.0) / 14.0) ** 2)
            * np.exp(-0.5 * ((tg_w - 48.0) / 5.5) ** 2)
            * 0.28
        )
        us_bg = (
            np.exp(-0.5 * ((lg_w - (-93.0)) / 10.0) ** 2)
            * np.exp(-0.5 * ((tg_w - 39.0) / 6.5) ** 2)
            * 0.25
        )
        # Broad India & SE Asia mainland background
        ind_bg = (
            np.exp(-0.5 * ((lg_w - 79.0) / 6.5) ** 2)
            * np.exp(-0.5 * ((tg_w - 21.0) / 7.0) ** 2)
            * 0.32
        )
        # Sub-Saharan Africa background
        afr_bg = (
            np.exp(-0.5 * ((lg_w - 18.0) / 16.0) ** 2)
            * np.exp(-0.5 * ((tg_w - 6.0) / 10.0) ** 2)
            * 0.22
        )
        bg = np.where(~desert, (steppe + china_bg + eur_bg + us_bg + ind_bg + afr_bg) * np.clip(patch2 - 0.12, 0.0, 1.0), 0.0)
        area_tot += bg.astype(np.float32) * 0.95
        idx_tot += (bg * 0.68).astype(np.float32)
        # Extra biodiversity weight boost in SE/SW China & W Africa & India so panel c matches reference
        china_idx_boost = (
            np.exp(-0.5 * ((lg_w - 110.5) / 7.0) ** 2)
            * np.exp(-0.5 * ((tg_w - 27.5) / 5.5) ** 2)
            * 0.55
        )
        ind_idx_boost = (
            np.exp(-0.5 * ((lg_w - 77.5) / 4.2) ** 2)
            * np.exp(-0.5 * ((tg_w - 17.5) / 6.0) ** 2)
            * 0.45
        )
        idx_tot += np.where(~desert, (china_idx_boost + ind_idx_boost) * np.clip(patch - 0.15, 0.0, 1.0), 0.0).astype(np.float32)

    # Strong multi-scale fragmentation breaks every shape into crisp, natural raster pixels
    frag_a = np.clip((patch - 0.26) * 2.15, 0.0, 1.35) * (0.45 + 0.95 * grain)
    frag_i = np.clip((patch - 0.24) * 2.25, 0.0, 1.40) * (0.48 + 0.92 * grain)

    env_a = area_tot * (0.58 + 0.85 * patch2)
    env_i = idx_tot * (0.60 + 0.85 * patch2)

    # Crisp sparse pixel occupancy (creates authentic gray land gaps inside every hotspot)
    keep_a = np.clip((env_a - 0.14) * 1.45, 0.0, 0.96) * (0.35 + 0.85 * (patch > 0.36))
    mask_a = land_mask & (env_a > 0.16) & (patch > 0.30) & (speckle < keep_a)

    keep_i = np.clip((env_i - 0.14) * 1.55, 0.0, 0.97) * (0.38 + 0.85 * (patch > 0.34))
    mask_i = land_mask & (env_i > 0.16) & (patch > 0.28) & (speckle < keep_i)

    val_a = np.full((ny, nx), np.nan, dtype=np.float32)
    val_i = np.full((ny, nx), np.nan, dtype=np.float32)

    # Calibrate color ramp: broad muted blue/teal, vivid orange/red cores in panel a;
    # rich tropical/Mediterranean/China red clusters in panel c.
    if np.any(mask_a):
        raw_a = env_a[mask_a] * frag_a[mask_a] * 1.18
        val_a[mask_a] = np.clip((raw_a - 0.08) / 1.02, 0.0, 1.0) ** 0.90
        lat_m = lat_grid[mask_a]
        lon_m = lon_grid[mask_a]
        temperate_cool = (
            ((lat_m > 34) & (lon_m > -15) & (lon_m < 90))  # Europe/steppe
            | ((lat_m > 28) & (lon_m > 100) & (lon_m < 140))  # E China
            | ((lat_m > 32) & (lon_m < -65))  # N America
        )
        v_a = val_a[mask_a]
        v_a[temperate_cool] = np.clip(v_a[temperate_cool] * 0.80, 0.0, 1.0)
        val_a[mask_a] = v_a

    if np.any(mask_i):
        raw_i = env_i[mask_i] * frag_i[mask_i] * 1.32
        val_i[mask_i] = np.clip((raw_i - 0.06) / 0.82, 0.0, 1.0) ** 0.72
        lat_m = lat_grid[mask_i]
        lon_m = lon_grid[mask_i]
        # Keep temperate N America & N Europe cool (blue/teal/pale yellow)
        cool_i = ((lat_m > 42.5) & (lon_m > -15) & (lon_m < 90)) | ((lat_m > 31) & (lon_m < -60))
        v_i = val_i[mask_i]
        v_i[cool_i] = np.clip(v_i[cool_i] * 0.42, 0.0, 1.0)
        val_i[mask_i] = v_i

    return val_a, val_i


def _render_robinson_raster(
    world: dict[str, list[np.ndarray]],
    field: np.ndarray,
    lon_min: float,
    lon_max: float,
    lat_min: float,
    lat_max: float,
    cmap,
    land_hex: str,
    out_w: int = 1280,
    out_h: int = 600,
) -> tuple[np.ndarray, list[float]]:
    """Project a global lon-lat intensity raster directly into Robinson RGBA image."""
    # Precompute Robinson bounding box
    x_left, _ = project_robinson(np.array([-180.0]), np.array([0.0]))
    x_right, _ = project_robinson(np.array([180.0]), np.array([0.0]))
    _, y_bot = project_robinson(np.array([0.0]), np.array([lat_min]))
    _, y_top = project_robinson(np.array([0.0]), np.array([lat_max]))
    xmin, xmax = float(x_left[0]), float(x_right[0])
    ymin, ymax = float(y_bot[0]), float(y_top[0])

    # Render smooth solid land polygons into output pixel buffer via PIL
    land_rgb = tuple(int(round(c * 255)) for c in mcolors.to_rgb(land_hex))
    land_img = Image.new("RGBA", (out_w, out_h), (255, 255, 255, 0))
    draw = ImageDraw.Draw(land_img)
    sx = (out_w - 1) / (xmax - xmin)
    sy = (out_h - 1) / (ymax - ymin)
    for code, polys in world.items():
        if code == "ATA":
            continue
        for poly in polys:
            if poly[:, 1].max() < lat_min - 5:
                continue
            px, py = project_robinson(poly[:, 0], np.clip(poly[:, 1], lat_min, lat_max))
            pts = [(float((x - xmin) * sx), float((ymax - y) * sy)) for x, y in zip(px, py)]
            if len(pts) >= 3:
                draw.polygon(pts, fill=land_rgb + (255,))
    rgba = np.array(land_img, dtype=np.uint8)

    # Inverse-map output pixels inside land mask to lon-lat via exact CubicSpline lookup
    ys = np.linspace(ymax, ymin, out_h)
    xs = np.linspace(xmin, xmax, out_w)
    # Build monotone lookup for |lat| -> robinson y
    lut_lats = np.linspace(-88.0, 88.0, 2001)
    _, lut_ys = project_robinson(np.zeros_like(lut_lats), lut_lats)
    row_lats = np.interp(ys, lut_ys, lut_lats)
    row_cx = 0.8487 * _CS_X(np.clip(np.abs(row_lats), 0.0, 90.0))

    # Map every row's pixels to lon
    ny_f, nx_f = field.shape
    land_alpha = rgba[:, :, 3] > 0
    for r in range(out_h):
        cols = np.where(land_alpha[r])[0]
        if cols.size == 0:
            continue
        lon_r = np.rad2deg(xs[cols] / max(row_cx[r], 1e-6))
        valid = (lon_r >= lon_min) & (lon_r <= lon_max)
        if not np.any(valid):
            continue
        cols = cols[valid]
        lon_r = lon_r[valid]
        lat_v = row_lats[r]
        if lat_v < lat_min or lat_v > lat_max:
            continue
        ri = int(np.clip(round((lat_max - lat_v) / (lat_max - lat_min) * (ny_f - 1)), 0, ny_f - 1))
        ci = np.clip(
            np.rint((lon_r - lon_min) / (lon_max - lon_min) * (nx_f - 1)).astype(np.int32),
            0,
            nx_f - 1,
        )
        vals = field[ri, ci]
        hit = np.isfinite(vals)
        if not np.any(hit):
            continue
        cols_h = cols[hit]
        c_rgba = (cmap(np.clip(vals[hit], 0.0, 1.0)) * 255.0).astype(np.uint8)
        rgba[r, cols_h, :] = c_rgba

    return rgba, [xmin, xmax, ymin, ymax]


def _render_plate_carree_inset(
    world: dict[str, list[np.ndarray]],
    lon_min: float,
    lon_max: float,
    lat_min: float,
    lat_max: float,
    cat_idx: int,
    cmap,
    land_hex: str,
    boost: float = 1.0,
    seed: int = 100,
    nx: int = 560,
    ny: int = 440,
    use_index_mode: bool = True,
) -> np.ndarray:
    """High-res regional PlateCarree zoom map with organic fragmented raster parcels."""
    land_mask = _rasterize_land_mask(world, lon_min, lon_max, lat_min, lat_max, nx, ny)
    lons = np.linspace(lon_min, lon_max, nx)
    lats = np.linspace(lat_max, lat_min, ny)
    lg, tg = np.meshgrid(lons, lats)

    rng = np.random.default_rng(seed)
    wx, wy, patch, grain = _make_warped_mask_field(ny, nx, rng)
    patch_hi = _make_fbm_noise(ny, nx, rng)
    sp = rng.random((ny, nx))

    dlon = (lon_max - lon_min) * 0.085
    dlat = (lat_max - lat_min) * 0.085
    lg_w = lg + wx * dlon
    tg_w = tg + wy * dlat

    # Crisp land polygon base
    land_rgb = tuple(int(round(c * 255)) for c in mcolors.to_rgb(land_hex))
    rgba = np.full((ny, nx, 4), 255, dtype=np.uint8)
    rgba[land_mask, 0] = land_rgb[0]
    rgba[land_mask, 1] = land_rgb[1]
    rgba[land_mask, 2] = land_rgb[2]

    # Regional envelope (domain-warped, irregular)
    layer = np.zeros((ny, nx), dtype=np.float32)
    for lon0, lat0, sx, sy, wa, wi in _HOTSPOTS[cat_idx]:
        if (
            lon0 < lon_min - 9
            or lon0 > lon_max + 9
            or lat0 < lat_min - 9
            or lat0 > lat_max + 9
        ):
            continue
        w = wi if use_index_mode else wa
        d2 = ((lg_w - lon0) / (sx * 0.88)) ** 2 + ((tg_w - lat0) / (sy * 0.88)) ** 2
        g = np.exp(-0.55 * d2).astype(np.float32)
        layer = np.maximum(layer, g * w)

    # Fragmented agricultural pixel texture (exposes realistic gray highlands/forest gaps!)
    parcel = np.clip((patch - 0.30) * 2.1, 0.0, 1.3) * (0.40 + 0.90 * patch_hi) * (0.55 + 0.80 * grain)
    raw = layer * parcel * boost

    if cat_idx == 3:  # 组分 D (China): broad blue-teal Yangtze/N China + jagged yellow/red basins
        # Add broad eastern China plain footprint so blue-teal fills naturally (no circular halos!)
        plain = (
            np.exp(-0.5 * ((lg_w - 113.5) / 7.8) ** 2)
            * np.exp(-0.5 * ((tg_w - 30.8) / 5.8) ** 2)
            * 0.55
        )
        env_d = np.maximum(layer, plain)
        # Fine fragmented occupancy
        show = land_mask & (env_d > 0.22) & (patch > 0.32) & (sp < np.clip((env_d - 0.14) * 1.55, 0.0, 0.88))
        raw_d = env_d[show] * (0.35 + 1.25 * patch_hi[show]) * (0.58 + 0.85 * grain[show])
        norm = np.clip((raw_d - 0.18) / 0.68, 0.0, 1.0) ** 0.85
    elif cat_idx == 0:  # 组分 A (Brazil): crisp fragmented crimson belt NE-SW with gray Cerrado gaps
        show = land_mask & (layer > 0.30) & (patch > 0.37) & (grain > 0.26) & (sp < np.clip((layer - 0.18) * 1.65, 0.0, 0.84))
        raw_b = layer[show] * (0.45 + 0.95 * patch_hi[show]) * (0.60 + 0.75 * grain[show])
        norm = np.clip((raw_b - 0.05) / 0.62, 0.0, 1.0) ** 0.62
        # Sprinkle sparse blue/yellow pioneer frontier pixels outside main red belt
        fringe = land_mask & (~show) & (layer > 0.18) & (patch > 0.44) & (sp < 0.26)
        if np.any(fringe):
            rgba[fringe, :] = (cmap(np.clip(0.08 + 0.36 * patch_hi[fringe], 0.0, 0.55)) * 255).astype(np.uint8)
    elif cat_idx == 8:  # 组分 I (Mediterranean): vivid Iberia/Italy/Tunisia, cooler Maghreb speckles
        # Boost Spain/Italy/Tunisia core vs Morocco/Algeria
        north_shore = (lg > -9.5) & (lg < 19.5) & (tg > 36.2)
        tunisia = (lg > 8.5) & (lg < 11.8) & (tg > 33.0) & (tg < 37.3)
        maghreb = (lg > -9.0) & (lg < 8.5) & (tg < 36.6)
        core_mask = (north_shore | tunisia)
        show_core = land_mask & core_mask & (layer > 0.38) & (patch > 0.34) & (sp < np.clip((layer - 0.22) * 1.95, 0.0, 0.90))
        show_mag = land_mask & maghreb & (layer > 0.26) & (patch > 0.39) & (sp < 0.58)
        show = show_core | show_mag
        norm = np.zeros(int(show.sum()), dtype=np.float32)
        is_mag_sub = maghreb[show]
        vals_sub = layer[show] * (0.52 + 0.88 * patch_hi[show])
        norm[~is_mag_sub] = np.clip((vals_sub[~is_mag_sub] - 0.02) / 0.52, 0.0, 1.0) ** 0.50
        norm[is_mag_sub] = np.clip((vals_sub[is_mag_sub] - 0.08) / 0.95, 0.0, 0.82) ** 1.05
    elif cat_idx == 7:  # 组分 H (SE Asia): sharp fragmented crimson coastal/lowland strips, gray mountain spines
        # Reduce interior mountain coverage in Borneo/Papua/Sumatra with high-freq patch cutout
        show = land_mask & (layer > 0.42) & (patch > 0.43) & (grain > 0.28) & (sp < np.clip((layer - 0.28) * 1.75, 0.0, 0.82))
        norm = np.clip((layer[show] * (0.55 + 0.85 * patch_hi[show]) - 0.05) / 0.50, 0.0, 1.0) ** 0.50
    else:  # 组分 F (Philippines): sharp fragmented red coastal archipelago clusters
        show = land_mask & (layer > 0.38) & (patch > 0.40) & (grain > 0.26) & (sp < np.clip((layer - 0.22) * 1.75, 0.0, 0.82))
        norm = np.clip((layer[show] * (0.50 + 0.85 * patch_hi[show]) - 0.05) / 0.55, 0.0, 1.0) ** 0.55

    if np.any(show):
        c_rgba = (cmap(norm) * 255.0).astype(np.uint8)
        rgba[show, :] = c_rgba

    return rgba


# ---------------------------------------------------------------------------
# Latitudinal stacked area profiles (panels b & d) — realistic spiky silhouettes
# ---------------------------------------------------------------------------
def _gauss(lat: np.ndarray, mu: float, sig: float, amp: float) -> np.ndarray:
    return amp * np.exp(-0.5 * ((lat - mu) / sig) ** 2)


def _build_latitude_profiles(seed: int = 7) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (lats, stacks_area[10, n], stacks_idx[10, n])."""
    rng = np.random.default_rng(seed)
    lats = np.linspace(-42.0, 61.0, 220)
    # Jagged multiplicative micro-modulation emulating 5-arc-min latitude bands
    jig_base = 1.0 + 0.14 * rng.standard_normal((10, len(lats)))
    jig = np.clip(gaussian_filter(jig_base, sigma=(0, 0.55)), 0.72, 1.32)

    # Panel b: 分布面积 (ha), total peaks ~6.8e6 around 48N and ~6.0e6 around 40N/12N
    a = np.zeros((10, len(lats)))
    # 0: 组分 A (dominant amber-gold spine from 38S to 54N)
    a[0] = (
        _gauss(lats, -33.0, 4.2, 2.3e6)
        + _gauss(lats, -25.0, 3.2, 1.7e6)
        + _gauss(lats, -15.5, 4.5, 2.2e6)
        + _gauss(lats, 1.0, 4.5, 0.45e6)
        + _gauss(lats, 13.5, 4.2, 0.40e6)
        + _gauss(lats, 22.0, 3.2, 1.55e6)
        + _gauss(lats, 33.5, 3.5, 1.10e6)
        + _gauss(lats, 41.5, 4.2, 2.55e6)
        + _gauss(lats, 47.0, 3.0, 2.25e6)
    )
    # 1: 组分 B (sky blue band mainly 10-20N, minor 30N)
    a[1] = (
        _gauss(lats, 13.2, 3.5, 1.45e6)
        + _gauss(lats, 22.5, 2.2, 0.48e6)
        + _gauss(lats, 35.5, 2.0, 0.25e6)
        + _gauss(lats, -12.0, 2.5, 0.18e6)
    )
    # 2: 组分 C (coral red big peak 45-51N, small S peaks)
    a[2] = (
        _gauss(lats, 48.0, 2.8, 2.65e6)
        + _gauss(lats, 43.0, 2.2, 0.85e6)
        + _gauss(lats, -33.0, 2.5, 0.45e6)
        + _gauss(lats, -20.0, 2.2, 0.20e6)
        + _gauss(lats, 20.5, 2.2, 0.22e6)
    )
    # 3: 组分 D (emerald green peaks at 28-33N and 49-54N)
    a[3] = (
        _gauss(lats, 29.8, 2.6, 1.65e6)
        + _gauss(lats, 51.0, 2.6, 1.95e6)
        + _gauss(lats, 46.5, 1.8, 0.55e6)
        + _gauss(lats, -33.5, 2.0, 0.35e6)
    )
    # 4: 组分 E (lemon yellow bands around 19-24N, 36-41N, 12-16N)
    a[4] = (
        _gauss(lats, 12.5, 2.0, 0.65e6)
        + _gauss(lats, 21.5, 2.8, 1.35e6)
        + _gauss(lats, 32.5, 2.2, 0.60e6)
        + _gauss(lats, 40.5, 2.2, 0.65e6)
        + _gauss(lats, -13.0, 2.2, 0.28e6)
    )
    # 5: 组分 F (magenta band 12S-16N)
    a[5] = (
        _gauss(lats, -7.5, 2.2, 0.65e6)
        + _gauss(lats, 8.2, 2.8, 1.05e6)
        + _gauss(lats, 13.5, 2.0, 0.68e6)
        + _gauss(lats, 1.5, 2.5, 0.38e6)
    )
    # 6: 组分 G (turquoise spike around 12N)
    a[6] = _gauss(lats, 12.2, 1.8, 1.95e6) + _gauss(lats, 21.8, 1.8, 0.55e6)
    # 7: 组分 H (orange Equatorial peak 7S-7N, slightly slimmer matching original)
    a[7] = (
        _gauss(lats, 1.8, 2.5, 2.25e6)
        + _gauss(lats, -2.5, 2.0, 1.45e6)
        + _gauss(lats, 6.2, 1.6, 0.65e6)
    )
    # 8: 组分 I (violet sharp spike 36-42N)
    a[8] = _gauss(lats, 38.8, 2.2, 2.65e6) + _gauss(lats, 34.5, 1.5, 0.55e6)
    # 9: 其他 (thin cap)
    a[9] = (
        _gauss(lats, 12.5, 2.5, 0.48e6)
        + _gauss(lats, 48.0, 3.5, 0.62e6)
        + _gauss(lats, 39.5, 2.0, 0.42e6)
        + _gauss(lats, -15.0, 3.5, 0.18e6)
    )
    a *= jig
    # Sharp taper at extreme latitudes matching reference (-39S to +58N)
    env = np.clip((lats + 40.5) / 3.5, 0, 1) * np.clip((58.5 - lats) / 3.5, 0, 1)
    a *= env

    # Panel d: % 综合指标, huge equatorial Oil palm + Coconuts spike (~6.8e-4 at 1N)
    d = np.zeros((10, len(lats)))
    # 0: 组分 A (still strong in S America & India)
    d[0] = (
        _gauss(lats, -26.5, 3.2, 1.25e-4)
        + _gauss(lats, -15.0, 4.0, 1.15e-4)
        + _gauss(lats, -33.5, 2.8, 0.68e-4)
        + _gauss(lats, 1.5, 4.0, 0.35e-4)
        + _gauss(lats, 13.0, 3.5, 0.42e-4)
        + _gauss(lats, 22.0, 3.2, 0.65e-4)
        + _gauss(lats, 35.0, 3.2, 0.32e-4)
        + _gauss(lats, 43.0, 4.5, 0.28e-4)
    )
    # 1: 组分 B
    d[1] = _gauss(lats, 13.0, 2.8, 0.32e-4) + _gauss(lats, 21.5, 2.2, 0.12e-4)
    # 2: 组分 C
    d[2] = _gauss(lats, 46.5, 2.5, 0.15e-4) + _gauss(lats, -33.0, 2.5, 0.08e-4)
    # 3: 组分 D
    d[3] = (
        _gauss(lats, 29.5, 2.5, 0.25e-4)
        + _gauss(lats, 50.0, 2.8, 0.18e-4)
        + _gauss(lats, -33.8, 1.8, 0.35e-4)
    )
    # 4: 组分 E
    d[4] = _gauss(lats, 21.0, 2.4, 0.18e-4) + _gauss(lats, 12.5, 2.0, 0.14e-4)
    # 5: 组分 F (very prominent magenta spike around 0-15N)
    d[5] = (
        _gauss(lats, 8.2, 2.8, 1.95e-4)
        + _gauss(lats, 12.8, 2.2, 1.65e-4)
        + _gauss(lats, 1.0, 2.8, 1.45e-4)
        + _gauss(lats, -7.2, 2.2, 0.85e-4)
    )
    # 6: 组分 G
    d[6] = _gauss(lats, 12.5, 1.8, 0.32e-4) + _gauss(lats, 21.5, 1.8, 0.12e-4)
    # 7: 组分 H (massive vivid orange spike right at 0-3N reaching ~6.8e-4!)
    d[7] = (
        _gauss(lats, 1.2, 2.3, 4.35e-4)
        + _gauss(lats, -2.5, 2.0, 2.25e-4)
        + _gauss(lats, 5.2, 1.8, 1.15e-4)
    )
    # 8: 组分 I (distinct violet spike at 38-41N)
    d[8] = _gauss(lats, 38.8, 2.1, 0.92e-4) + _gauss(lats, 34.5, 1.4, 0.20e-4)
    # 9: 其他
    d[9] = (
        _gauss(lats, 10.5, 3.0, 0.22e-4)
        + _gauss(lats, 38.8, 2.5, 0.14e-4)
        + _gauss(lats, -15.0, 3.5, 0.10e-4)
    )
    jig_d = np.clip(gaussian_filter(1.0 + 0.18 * rng.standard_normal((10, len(lats))), sigma=(0, 0.5)), 0.68, 1.38)
    d *= jig_d * env

    return lats, a, d


def _add_map_colorbar(
    fig: plt.Figure,
    rect: list[float],
    cmap,
    title: str,
    top_label: str,
    bottom_label: str = "0",
) -> None:
    cax = fig.add_axes(rect)
    grad = np.linspace(1.0, 0.0, 256).reshape(-1, 1)
    cax.imshow(grad, aspect="auto", cmap=cmap, extent=[0, 1, 0, 1], interpolation="bicubic")
    cax.set_xticks([])
    cax.set_yticks([0.0, 1.0])
    cax.set_yticklabels([bottom_label, top_label], fontsize=8.2, color="#222222")
    cax.yaxis.tick_right()
    cax.tick_params(axis="y", length=3.0, width=0.7, pad=2.5, color="#333333")
    for spine in cax.spines.values():
        spine.set_visible(False)
    # Center title right above the bar (slightly offset right to match bar+ticks optical center)
    cax.text(
        0.55,
        1.14,
        title,
        transform=cax.transAxes,
        ha="center",
        va="bottom",
        fontsize=8.6,
        color="#111111",
        linespacing=1.18,
    )


def _draw_lat_stack(
    ax: plt.Axes,
    lats: np.ndarray,
    stacks: np.ndarray,
    cat_colors: list[str],
    xlim: tuple[float, float],
    xticks: list[float],
    xticklabels: list[str],
    xlabel: str,
) -> None:
    cum = np.zeros_like(lats)
    for i in range(stacks.shape[0]):
        nxt = cum + stacks[i]
        ax.fill_betweenx(lats, cum, nxt, color=cat_colors[i], lw=0.0, alpha=0.98)
        cum = nxt
    ax.set_ylim(-48, 63)
    ax.set_xlim(*xlim)
    ax.set_yticks([-30, 0, 30, 60])
    ax.set_yticklabels(["30° S", "0°", "30° N", "60° N"], fontsize=8.0, color="#222222")
    ax.set_xticks(xticks)
    ax.set_xticklabels(xticklabels, fontsize=8.0, color="#222222")
    ax.set_ylabel("纬度", fontsize=9.0, color="#111111", labelpad=3)
    ax.set_xlabel(xlabel, fontsize=9.0, color="#111111", labelpad=5)
    ax.tick_params(axis="both", length=3.0, width=0.75, color="#333333", pad=2.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.set_facecolor("none")


def build_figure() -> plt.Figure:
    cat_colors, land_hex, intensity_cmap = _resolve_theme()
    world = load_world_lonlat()

    # Global lon-lat grid for panels a & c
    lon_min, lon_max = -180.0, 180.0
    lat_min, lat_max = -56.0, 84.0
    gx, gy = 960, 420
    land_mask = _rasterize_land_mask(world, lon_min, lon_max, lat_min, lat_max, gx, gy)
    lons = np.linspace(lon_min, lon_max, gx)
    lats_g = np.linspace(lat_max, lat_min, gy)
    lg, tg = np.meshgrid(lons, lats_g)
    field_area, field_idx = _eval_fields(lg, tg, land_mask, seed=42)

    img_a, ext_a = _render_robinson_raster(
        world, field_area, lon_min, lon_max, lat_min, lat_max,
        intensity_cmap, land_hex, out_w=1320, out_h=640,
    )
    img_c, ext_c = _render_robinson_raster(
        world, field_idx, lon_min, lon_max, lat_min, lat_max,
        intensity_cmap, land_hex, out_w=1320, out_h=640,
    )

    lats_p, stacks_a, stacks_d = _build_latitude_profiles(seed=7)

    # Exact target aspect ratio 2166 / 1853 = 1.1689
    fig = plt.figure(figsize=(11.69, 10.00), facecolor="#FFFFFF")

    # ---- Panel a: Global coverage area map ----
    ax_a = fig.add_axes([0.008, 0.592, 0.678, 0.386])
    ax_a.imshow(img_a, extent=ext_a, origin="upper", interpolation="nearest", aspect="auto")
    ax_a.set_xlim(ext_a[0], ext_a[1])
    ax_a.set_ylim(ext_a[2], ext_a[3])
    ax_a.axis("off")

    _add_map_colorbar(
        fig,
        rect=[0.056, 0.672, 0.017, 0.051],
        cmap=intensity_cmap,
        title="分布面积\n(ha)",
        top_label="1,000",
        bottom_label="0",
    )

    # ---- Panel b: Latitudinal area stack ----
    ax_b = fig.add_axes([0.764, 0.652, 0.165, 0.296])
    _draw_lat_stack(
        ax_b,
        lats_p,
        stacks_a,
        cat_colors,
        xlim=(0.0, 7.6e6),
        xticks=[0.0, 2e6, 4e6, 6e6],
        xticklabels=["0", r"$2\times10^{6}$", r"$4\times10^{6}$", r"$6\times10^{6}$"],
        xlabel="分布面积 (ha)",
    )

    # ---- Panel c: Global composite index map ----
    ax_c = fig.add_axes([0.008, 0.214, 0.678, 0.386])
    ax_c.imshow(img_c, extent=ext_c, origin="upper", interpolation="nearest", aspect="auto")
    ax_c.set_xlim(ext_c[0], ext_c[1])
    ax_c.set_ylim(ext_c[2], ext_c[3])
    ax_c.axis("off")

    _add_map_colorbar(
        fig,
        rect=[0.056, 0.294, 0.017, 0.051],
        cmap=intensity_cmap,
        title="% 综合指标",
        top_label=r"$10^{-6}$",
        bottom_label="0",
    )

    # ---- Panel d: Latitudinal composite index stack + legend ----
    ax_d = fig.add_axes([0.764, 0.272, 0.165, 0.296])
    _draw_lat_stack(
        ax_d,
        lats_p,
        stacks_d,
        cat_colors,
        xlim=(0.0, 7.2e-4),
        xticks=[0.0, 2e-4, 4e-4, 6e-4],
        xticklabels=["0", r"$2\times10^{-4}$", r"$4\times10^{-4}$", r"$6\times10^{-4}$"],
        xlabel="% 综合指标",
    )

    handles = [
        mpatches.Patch(facecolor=cat_colors[i], edgecolor="none", label=_CAT_LABELS[i])
        for i in range(len(_CAT_LABELS))
    ]
    # Place 2-column legend cleanly in the open upper space of panel d
    leg = fig.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(0.790, 0.562),
        ncol=2,
        frameon=False,
        fontsize=8.3,
        handlelength=1.15,
        handleheight=1.15,
        handletextpad=0.55,
        columnspacing=1.55,
        labelspacing=0.62,
    )
    for txt in leg.get_texts():
        txt.set_color("#181818")

    # ---- Panel e: 5 regional zoom inset boxes ----
    insets = [
        # (left, width, lon_min, lon_max, lat_min, lat_max, cat_idx, label, boost, seed)
        (0.010, 0.255, 92.0, 142.0, -11.0, 16.0, 7, "组分 H", 1.12, 101),
        (0.276, 0.148, -73.0, -34.0, -36.0, 3.0, 0, "组分 A", 1.05, 102),
        (0.435, 0.146, 112.5, 135.5, -3.0, 20.0, 5, "组分 F", 1.12, 103),
        (0.593, 0.219, -10.0, 22.0, 30.0, 47.0, 8, "组分 I", 1.15, 104),
        (0.825, 0.167, 96.0, 126.0, 20.0, 43.0, 3, "组分 D", 1.08, 105),
    ]
    for left, width, l0, l1, b0, b1, ci, label, boost, seed in insets:
        ax_e = fig.add_axes([left, 0.010, width, 0.166])
        img_e = _render_plate_carree_inset(
            world,
            l0,
            l1,
            b0,
            b1,
            cat_idx=ci,
            cmap=intensity_cmap,
            land_hex=land_hex,
            boost=boost,
            seed=seed,
            nx=520,
            ny=400,
            use_index_mode=True,
        )
        ax_e.imshow(img_e, origin="upper", interpolation="nearest", aspect="auto")
        ax_e.set_xticks([])
        ax_e.set_yticks([])
        for spine in ax_e.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(0.75)
            spine.set_color("#333333")
        ax_e.text(
            0.032,
            0.055,
            label,
            transform=ax_e.transAxes,
            ha="left",
            va="bottom",
            fontsize=8.6,
            color="#222222",
            bbox=dict(boxstyle="square,pad=0.12", facecolor="#FFFFFF", edgecolor="none", alpha=0.80),
        )

    # ---- Panel labels (a, b, c, d, e) ----
    label_kw = dict(fontsize=13.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.010, 0.986, "a", **label_kw)
    fig.text(0.728, 0.986, "b", **label_kw)
    fig.text(0.010, 0.606, "c", **label_kw)
    fig.text(0.728, 0.606, "d", **label_kw)
    fig.text(0.010, 0.204, "e", **label_kw)

    return fig


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
