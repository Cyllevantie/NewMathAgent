# -*- coding: utf-8 -*-
import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyArrow,
    FancyBboxPatch,
    PathPatch,
    Polygon,
    Rectangle,
    Wedge,
)
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# ---------------------------------------------------------------------------
# Inlined Natural Earth 110m world polygons (standalone, zero external deps)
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
_ROB_X = np.array([1.0000, 0.9986, 0.9954, 0.9900, 0.9822, 0.9730, 0.9600, 0.9427, 0.9216, 0.8962, 0.8679, 0.8350, 0.7986, 0.7597, 0.7186, 0.6732, 0.6213, 0.5722, 0.5322])
_ROB_Y = np.array([0.0000, 0.0620, 0.1240, 0.1860, 0.2480, 0.3100, 0.3720, 0.4340, 0.4958, 0.5571, 0.6176, 0.6769, 0.7346, 0.7903, 0.8435, 0.8936, 0.9394, 0.9761, 1.0000])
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
# Color / theme helpers (strict reference colors + dynamic recolor support)
# ---------------------------------------------------------------------------
def _build_theme():
    recolor_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_pal:
        pal = list(get_palette("auto"))
        c_neg = pal[0]
        c_pos = pal[1] if len(pal) > 1 else "#D62728"
        accent = pal[2] if len(pal) > 2 else pal[0]
        accent_dark = pal[2] if len(pal) > 2 else pal[0]
        contour_col = pal[3] if len(pal) > 3 else "#E69F00"
        if recolor_cmap:
            cmap = plt.get_cmap(recolor_cmap)
        else:
            cmap = LinearSegmentedColormap.from_list(
                "recolor_div", [c_neg, "#F5F5F5", c_pos], N=256
            )
    else:
        accent = "#3B77A6"
        accent_dark = "#2D6896"
        contour_col = "#F2992E"
        if recolor_cmap:
            cmap = plt.get_cmap(recolor_cmap)
        else:
            cmap = LinearSegmentedColormap.from_list(
                "aod_div",
                [
                    (0.00, "#2FA46A"),
                    (0.18, "#6DC296"),
                    (0.35, "#B7DDCD"),
                    (0.50, "#F8F6F5"),
                    (0.62, "#EFEAE9"),
                    (0.76, "#D8A6A9"),
                    (0.90, "#C16B71"),
                    (1.00, "#A94A52"),
                ],
                N=256,
            )

    return {
        "cmap": cmap,
        "accent": accent,
        "accent_dark": accent_dark,
        "contour": contour_col,
        "land_inset": "#C2C4C5",
        "ocean_inset": "#F1F2F1",
        "border_main": "#2E3A37",
        "border_inset": "#FFFFFF",
        "frame_inset": "#9B9C9C",
        "text": "#171717",
    }


# ---------------------------------------------------------------------------
# Synthetic global AOD change field (1:1 spatial distribution with reference)
# ---------------------------------------------------------------------------
def _gauss2d(lon_g, lat_g, lon0, lat0, sx, sy, amp, angle_deg=0.0):
    dl = ((lon_g - lon0 + 180.0) % 360.0) - 180.0
    da = lat_g - lat0
    th = np.deg2rad(angle_deg)
    ct, st = np.cos(th), np.sin(th)
    xr = dl * ct + da * st
    yr = -dl * st + da * ct
    return amp * np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def _make_aod_field(lon_vec, lat_vec):
    rng = np.random.default_rng(6802025)
    lon_g, lat_g = np.meshgrid(lon_vec, lat_vec)
    field = np.zeros_like(lon_g, dtype=np.float64)

    # Multi-scale FBM-like noise for authentic atmospheric texture
    n1 = gaussian_filter(rng.standard_normal(lon_g.shape), sigma=(5.0, 9.0), mode=("nearest", "wrap"))
    n2 = gaussian_filter(rng.standard_normal(lon_g.shape), sigma=(2.2, 3.8), mode=("nearest", "wrap"))
    n3 = gaussian_filter(rng.standard_normal(lon_g.shape), sigma=(1.0, 1.5), mode=("nearest", "wrap"))
    n1 = n1 / (np.std(n1) + 1e-9)
    n2 = n2 / (np.std(n2) + 1e-9)
    n3 = n3 / (np.std(n3) + 1e-9)

    # Southern hemisphere subtle widespread positive wash (+0.01 to +0.025)
    sh_mask = 1.0 / (1.0 + np.exp((lat_g + 4.0) / 10.0))
    field += sh_mask * (0.015 + 0.008 * n1 + 0.005 * n2)

    # Clear subtle ocean wash around the South Pacific colorbar legend region for razor-sharp text
    cb_clear = np.exp(-0.5 * (((lon_g + 126.0) / 36.0) ** 2 + ((lat_g + 26.0) / 19.0) ** 2))
    field *= (1.0 - 0.88 * cb_clear)

    # Arctic/sub-Arctic mild positive drift
    nh_high = 1.0 / (1.0 + np.exp(-(lat_g - 56.0) / 8.0))
    field += nh_high * (0.011 + 0.008 * n1)

    # ----- Positive (red/maroon) hotspots -----
    pos_plumes = [
        # Canada / Alaska boreal wildfires
        (-125.0, 62.0, 14.0, 6.2, 0.068, -12),
        (-107.0, 56.0, 15.0, 6.8, 0.068, -18),
        (-86.0, 53.0, 11.0, 5.5, 0.048, -8),
        (-112.0, 60.0, 5.5, 3.0, 0.042, 10),
        (-138.0, 65.0, 7.0, 3.2, 0.036, 8),
        (-74.0, 57.0, 7.0, 4.0, 0.030, 0),
        # Siberia boreal wildfires (textured rose band, not solid maroon)
        (100.0, 62.0, 18.0, 6.8, 0.062, 12),
        (124.0, 65.0, 15.0, 6.2, 0.072, 15),
        (146.0, 67.0, 13.0, 5.0, 0.064, 5),
        (80.0, 65.0, 9.0, 4.5, 0.038, 10),
        (114.0, 60.0, 9.0, 4.0, 0.042, 20),
        (165.0, 66.0, 9.0, 3.8, 0.036, -10),
        (118.0, 54.0, 10.0, 4.2, 0.030, 12),
        # South Asia / India & Bay of Bengal (intense focal peak)
        (79.0, 21.0, 5.8, 5.8, 0.135, 8),
        (86.0, 22.0, 4.5, 4.2, 0.068, -15),
        (76.0, 14.0, 3.5, 4.2, 0.056, 5),
        (80.0, 25.0, 5.0, 3.0, 0.058, -10),
        (93.0, 16.0, 4.5, 4.0, 0.025, 0),
        # Small Central Asia & Aral/Kazakh pockets
        (60.0, 44.0, 3.2, 2.3, 0.072, -20),
        (71.0, 42.0, 2.5, 1.8, 0.065, 15),
        # Sahara / Mediterranean faint blush
        (6.0, 30.0, 12.0, 5.5, 0.024, 10),
        (26.0, 28.0, 7.0, 4.5, 0.020, 0),
        # Northern Greenland / Svalbard tiny specks
        (-36.0, 73.0, 9.0, 3.5, 0.022, 0),
    ]
    for lo, la, sx, sy, amp, ang in pos_plumes:
        field += _gauss2d(lon_g, lat_g, lo, la, sx, sy, amp, ang)

    # Sharp tiny orange-ring hotspots (matching boreal / Central Asia dots)
    tiny_pos = [
        (-118.5, 59.5, 1.4, 1.1, 0.115),
        (-107.0, 62.5, 1.2, 1.0, 0.095),
        (61.5, 43.2, 1.5, 1.1, 0.115),
        (72.5, 41.8, 1.2, 0.9, 0.105),
        (132.0, 66.8, 1.3, 1.0, 0.085),
        (120.5, 62.5, 1.4, 1.0, 0.075),
    ]
    for lo, la, sx, sy, amp in tiny_pos:
        field += _gauss2d(lon_g, lat_g, lo, la, sx, sy, amp)

    # ----- Negative (green) hotspots -----
    neg_plumes = [
        # East Asia / Eastern China (strong focal core + outflow)
        (114.0, 32.0, 7.5, 6.8, -0.205, 12),
        (106.0, 28.0, 6.5, 5.6, -0.072, 5),
        (122.0, 36.0, 8.5, 5.2, -0.068, 22),
        (136.0, 34.0, 11.0, 6.0, -0.052, 20),
        (152.0, 36.0, 14.0, 6.5, -0.028, 12),
        (118.0, 44.0, 9.0, 5.2, -0.038, 15),
        (104.0, 16.0, 8.5, 6.5, -0.032, 0),
        (130.0, 22.0, 11.0, 6.0, -0.026, 10),
        # Europe & western Eurasia
        (6.0, 49.0, 12.5, 6.8, -0.048, 12),
        (22.0, 50.0, 12.0, 6.5, -0.036, 8),
        (42.0, 50.0, 14.0, 7.0, -0.028, 10),
        (62.0, 52.0, 12.0, 6.0, -0.024, 0),
        (-10.0, 47.0, 8.5, 5.5, -0.024, 15),
        (14.0, 60.0, 10.0, 5.0, -0.022, 18),
        # Eastern North America & US
        (-81.0, 39.0, 12.0, 6.4, -0.048, 15),
        (-95.0, 34.0, 9.0, 5.2, -0.026, 10),
        (-62.0, 42.0, 10.5, 5.2, -0.020, 18),
        # South America (Amazon & Andes, softer and tighter)
        (-61.0, -6.5, 8.2, 5.4, -0.056, -18),
        (-52.0, -9.5, 6.0, 4.4, -0.032, -10),
        (-71.0, -28.0, 3.2, 10.5, -0.024, 8),
        # Central / West Africa (softer mint)
        (16.0, 13.0, 15.0, 7.2, -0.040, -8),
        (-6.0, 11.0, 9.5, 5.8, -0.032, 0),
        (26.0, -1.0, 10.0, 6.0, -0.034, -10),
        (14.0, -14.0, 8.5, 5.8, -0.022, 0),
        (46.0, 15.0, 7.5, 5.5, -0.018, 15),
        # Northern Australia / Maritime continent faint patches
        (134.0, -18.0, 10.0, 5.5, -0.014, 0),
        (114.0, 0.0, 9.5, 4.8, -0.018, 0),
    ]
    for lo, la, sx, sy, amp, ang in neg_plumes:
        field += _gauss2d(lon_g, lat_g, lo, la, sx, sy, amp, ang)

    # Tiny green specks near northern boreal borders
    tiny_neg = [
        (-112.0, 59.0, 1.1, 0.9, -0.085),
        (-98.0, 64.0, 1.0, 0.9, -0.068),
        (24.0, 10.0, 1.5, 1.2, -0.048),
    ]
    for lo, la, sx, sy, amp in tiny_neg:
        field += _gauss2d(lon_g, lat_g, lo, la, sx, sy, amp)

    # Modulate amplitude with realistic organic turbulence (finer mottled look)
    amp_env = np.clip(np.abs(field) / 0.045, 0.18, 1.35)
    field += amp_env * (0.013 * n1 + 0.010 * n2 + 0.005 * n3)
    # Re-apply gentle mask over colorbar text area so text stays crisp
    field *= (1.0 - 0.85 * cb_clear)
    return field


# ---------------------------------------------------------------------------
# Crisp custom vector icons (in axes-data or normalized badge coordinates)
# ---------------------------------------------------------------------------
def _badge_coords(ax, cx, cy, r_x, r_y):
    def tx(x):
        return cx + x * r_x
    def ty(y):
        return cy + y * r_y
    return tx, ty


def draw_source_icon(ax, kind, cx, cy, r_x, r_y=None, zorder=12, edge_lw=0.95):
    if r_y is None:
        r_y = r_x
    # White circular badge with crisp black ring
    bg = Ellipse((cx, cy), width=2.0 * r_x, height=2.0 * r_y,
                 facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=edge_lw, zorder=zorder)
    ax.add_patch(bg)
    tx, ty = _badge_coords(ax, cx, cy, r_x, r_y)
    col = "#0E0E0E"
    z = zorder + 1

    if kind == "factory":
        # Base building with saw-tooth roof + 2 smokestacks
        pts = [
            (-0.56, -0.46), (0.52, -0.46), (0.52, 0.00), (0.36, 0.00),
            (0.32, 0.44), (0.19, 0.44), (0.15, 0.00), (0.04, 0.00),
            (0.00, 0.38), (-0.11, 0.38), (-0.15, 0.00),
            (-0.15, 0.08), (-0.36, -0.09), (-0.36, 0.08), (-0.56, -0.09),
        ]
        ax.add_patch(Polygon([(tx(x), ty(y)) for x, y in pts], closed=True, facecolor=col, edgecolor="none", zorder=z))
        # White windows
        for wx in (-0.42, -0.22, -0.02, 0.18, 0.36):
            ax.add_patch(Rectangle((tx(wx - 0.045), ty(-0.30)), 0.09 * r_x, 0.12 * r_y,
                                   facecolor="#FFFFFF", edgecolor="none", zorder=z + 0.5))
        # Smoke puffs
        for sx, sy, sr in ((0.27, 0.56, 0.085), (0.40, 0.62, 0.10), (0.53, 0.60, 0.075),
                           (-0.04, 0.51, 0.075), (0.08, 0.56, 0.085)):
            ax.add_patch(Ellipse((tx(sx), ty(sy)), 2.0 * sr * r_x, 1.7 * sr * r_y,
                                 facecolor=col, edgecolor="none", zorder=z))

    elif kind == "fire":
        # Stylized forest flames
        outer = [
            (0.00, -0.52), (-0.30, -0.45), (-0.48, -0.18), (-0.42, 0.16),
            (-0.28, 0.04), (-0.25, 0.36), (-0.08, 0.24), (0.02, 0.60),
            (0.16, 0.26), (0.28, 0.42), (0.34, 0.10), (0.48, 0.02),
            (0.45, -0.26), (0.28, -0.46),
        ]
        ax.add_patch(Polygon([(tx(x), ty(y)) for x, y in outer], closed=True, facecolor=col, edgecolor="none", zorder=z))
        # White inner flame cutout
        inner = [
            (0.00, -0.46), (-0.16, -0.34), (-0.14, -0.08), (-0.02, 0.14),
            (0.08, -0.06), (0.16, -0.32),
        ]
        ax.add_patch(Polygon([(tx(x), ty(y)) for x, y in inner], closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=z + 0.5))
        # Tiny dark pine silhouette inside flame base
        tree_l = [(-0.07, -0.42), (-0.07, -0.20), (-0.17, -0.20), (-0.07, -0.02), (-0.14, -0.02), (-0.04, 0.14), (0.04, -0.02), (-0.01, -0.02), (0.07, -0.20), (-0.01, -0.20), (-0.01, -0.42)]
        ax.add_patch(Polygon([(tx(x), ty(y)) for x, y in tree_l], closed=True, facecolor=col, edgecolor="none", zorder=z + 1))

    elif kind == "ship":
        # Cargo ship hull + bridge + smoke trail
        hull = [(-0.62, -0.14), (0.60, -0.14), (0.46, -0.40), (-0.48, -0.40)]
        ax.add_patch(Polygon([(tx(x), ty(y)) for x, y in hull], closed=True, facecolor=col, edgecolor="none", zorder=z))
        # Containers
        for bx in (-0.34, -0.12, 0.10):
            ax.add_patch(Rectangle((tx(bx), ty(-0.12)), 0.19 * r_x, 0.16 * r_y, facecolor=col, edgecolor="none", zorder=z))
        # Bridge & funnel
        ax.add_patch(Rectangle((tx(0.32), ty(-0.12)), 0.22 * r_x, 0.28 * r_y, facecolor=col, edgecolor="none", zorder=z))
        ax.add_patch(Rectangle((tx(0.06), ty(0.06)), 0.10 * r_x, 0.20 * r_y, facecolor=col, edgecolor="none", zorder=z))
        ax.add_patch(Rectangle((tx(0.36), ty(0.16)), 0.11 * r_x, 0.20 * r_y, facecolor=col, edgecolor="none", zorder=z))
        # Smoke plume curving left
        for sx, sy, sr in ((0.30, 0.42, 0.08), (0.14, 0.47, 0.10), (-0.06, 0.47, 0.11),
                           (-0.26, 0.44, 0.10), (-0.44, 0.37, 0.085), (-0.58, 0.29, 0.065)):
            ax.add_patch(Ellipse((tx(sx), ty(sy)), 2.1 * sr * r_x, 1.55 * sr * r_y,
                                 facecolor=col, edgecolor="none", zorder=z))

    elif kind == "deforest":
        # Falling tree + stump
        stump = [(-0.08, -0.46), (0.30, -0.46), (0.24, -0.16), (0.28, 0.04), (0.00, -0.05), (-0.02, -0.22)]
        ax.add_patch(Polygon([(tx(x), ty(y)) for x, y in stump], closed=True, facecolor=col, edgecolor="none", zorder=z))
        # Cut notch white stripe
        ax.add_patch(Polygon([(tx(0.00), ty(-0.05)), (tx(0.28), ty(0.04)), (tx(0.26), ty(0.08)), (tx(-0.01), ty(-0.01))],
                             closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=z + 0.5))
        # Falling upper trunk + branches
        trunk = [(-0.04, 0.05), (0.20, 0.12), (-0.18, 0.52), (-0.30, 0.42)]
        ax.add_patch(Polygon([(tx(x), ty(y)) for x, y in trunk], closed=True, facecolor=col, edgecolor="none", zorder=z))
        # Leafy crown silhouette tilted left
        for sx, sy, sr in ((-0.32, 0.46, 0.16), (-0.46, 0.32, 0.14), (-0.16, 0.54, 0.13), (-0.42, 0.48, 0.12)):
            ax.add_patch(Ellipse((tx(sx), ty(sy)), 1.9 * sr * r_x, 1.7 * sr * r_y,
                                 facecolor=col, edgecolor="none", zorder=z))
        # Small axe wedge
        ax.add_patch(Polygon([(tx(-0.56), ty(-0.46)), (tx(-0.14), ty(-0.46)), (tx(-0.16), ty(-0.40)), (tx(-0.54), ty(-0.40))],
                             closed=True, facecolor=col, edgecolor="none", zorder=z))

    elif kind == "natural":
        # Cluster of natural aerosol particles (varied dot sizes)
        dots = [
            (0.00, 0.02, 0.095), (-0.28, 0.16, 0.070), (0.26, 0.20, 0.065),
            (-0.18, -0.26, 0.075), (0.24, -0.24, 0.082), (0.04, 0.38, 0.058),
            (-0.44, -0.08, 0.055), (0.44, -0.02, 0.060), (-0.02, -0.44, 0.052),
            (-0.34, 0.40, 0.048), (0.38, 0.38, 0.048), (-0.42, -0.34, 0.045),
            (0.42, -0.36, 0.045), (0.06, 0.19, 0.042), (-0.18, -0.02, 0.046),
            (0.18, 0.02, 0.044), (-0.26, -0.44, 0.038), (0.22, -0.48, 0.040),
            (-0.56, 0.14, 0.038), (0.56, 0.14, 0.038), (0.02, 0.56, 0.042),
            (-0.18, 0.50, 0.036), (0.20, 0.50, 0.036),
        ]
        for dx, dy, dr in dots:
            ax.add_patch(Ellipse((tx(dx), ty(dy)), 2.0 * dr * r_x, 2.0 * dr * r_y,
                                 facecolor=col, edgecolor="none", zorder=z))


def draw_thermometer(ax, cx, cy, rx, ry, color="#3B77A6", zorder=15):
    tx, ty = _badge_coords(ax, cx, cy, rx, ry)
    # Outer white halo outline for readability on grey land
    lw_bg = 0.0
    stem_o = FancyBboxPatch((tx(-0.22), ty(-0.30)), 0.44 * rx, 1.15 * ry,
                            boxstyle=f"round,pad=0,rounding_size={0.22*rx}",
                            facecolor="#FFFFFF", edgecolor="#FFFFFF", linewidth=lw_bg, zorder=zorder)
    bulb_o = Ellipse((tx(0.0), ty(-0.48)), 0.86 * rx, 0.86 * ry,
                     facecolor="#FFFFFF", edgecolor="#FFFFFF", linewidth=lw_bg, zorder=zorder)
    ax.add_patch(stem_o)
    ax.add_patch(bulb_o)
    # Blue outline + fill
    stem = FancyBboxPatch((tx(-0.16), ty(-0.28)), 0.32 * rx, 1.06 * ry,
                          boxstyle=f"round,pad=0,rounding_size={0.16*rx}",
                          facecolor="#FFFFFF", edgecolor=color, linewidth=1.35, zorder=zorder + 1)
    bulb = Ellipse((tx(0.0), ty(-0.48)), 0.66 * rx, 0.66 * ry,
                   facecolor=color, edgecolor=color, linewidth=0.8, zorder=zorder + 2)
    mercury = Rectangle((tx(-0.07), ty(-0.32)), 0.14 * rx, 0.82 * ry,
                        facecolor=color, edgecolor="none", zorder=zorder + 2)
    ax.add_patch(stem)
    ax.add_patch(bulb)
    ax.add_patch(mercury)
    # Tick lines on side of stem
    for ty_v in (0.05, 0.25, 0.45):
        ax.plot([tx(0.16), tx(0.28)], [ty(ty_v), ty(ty_v)], color=color, linewidth=0.85, zorder=zorder + 2)


def draw_raincloud(ax, cx, cy, rx, ry, color="#3B77A6", zorder=15):
    tx, ty = _badge_coords(ax, cx, cy, rx, ry)
    # Cloud composed of overlapping ellipses + flat base rectangle
    puffs = [
        (-0.40, 0.08, 0.32, 0.28),
        (-0.12, 0.28, 0.36, 0.34),
        (0.24, 0.22, 0.32, 0.30),
        (0.46, 0.06, 0.26, 0.24),
    ]
    # Crisp white halo behind cloud
    for px, py, pw, ph in puffs:
        ax.add_patch(Ellipse((tx(px), ty(py)), 2.25 * pw * rx, 2.25 * ph * ry,
                             facecolor="#FFFFFF", edgecolor="none", zorder=zorder))
    ax.add_patch(Rectangle((tx(-0.56), ty(-0.16)), 1.12 * rx, 0.30 * ry,
                           facecolor="#FFFFFF", edgecolor="none", zorder=zorder))
    # Main blue cloud
    for px, py, pw, ph in puffs:
        ax.add_patch(Ellipse((tx(px), ty(py)), 2.0 * pw * rx, 2.0 * ph * ry,
                             facecolor=color, edgecolor="none", zorder=zorder + 1))
    ax.add_patch(Rectangle((tx(-0.48), ty(-0.14)), 0.96 * rx, 0.28 * ry,
                           facecolor=color, edgecolor="none", zorder=zorder + 1))
    # White raindrop/chevron highlights + blue droplets underneath
    for dx, dy in ((-0.36, -0.34), (-0.12, -0.34), (0.12, -0.34), (0.36, -0.34),
                   (-0.24, -0.58), (0.00, -0.58), (0.24, -0.58),
                   (-0.12, -0.80), (0.12, -0.80)):
        drop = [(tx(dx), ty(dy + 0.13)), (tx(dx - 0.08), ty(dy - 0.06)), (tx(dx), ty(dy - 0.12)), (tx(dx + 0.08), ty(dy - 0.06))]
        ax.add_patch(Polygon(drop, closed=True, facecolor=color, edgecolor="none", zorder=zorder + 1))
    # Crisp vertical white split-line inside cloud (matches reference styling)
    ax.plot([tx(0.0), tx(0.0)], [ty(-0.14), ty(0.84)], color="#FFFFFF", linewidth=1.15, zorder=zorder + 2)
    ax.add_patch(Ellipse((tx(0.0), ty(0.84)), 0.14 * rx, 0.12 * ry, facecolor="#FFFFFF", edgecolor="none", zorder=zorder + 2))


# ---------------------------------------------------------------------------
# Curved tapering arrow ribbon (for teleconnection arrows in top insets)
# ---------------------------------------------------------------------------
def draw_tapered_curve_arrow(ax, ctrl_pts, w_start, w_end, head_len, head_w, color, zorder=10, n=120):
    pts = np.asarray(ctrl_pts, dtype=np.float64)
    # Bezier or cubic spline through control points
    t_ctrl = np.linspace(0.0, 1.0, len(pts))
    cs_x = CubicSpline(t_ctrl, pts[:, 0])
    cs_y = CubicSpline(t_ctrl, pts[:, 1])
    t = np.linspace(0.0, 1.0, n)
    x = cs_x(t)
    y = cs_y(t)

    # Normalize tangent in display-scaled coordinates to avoid aspect distortion
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    bbox = ax.get_position()
    fig = ax.figure
    fw, fh = fig.get_size_inches()
    sx = (bbox.width * fw) / (xlim[1] - xlim[0])
    sy = (bbox.height * fh) / (ylim[1] - ylim[0])

    # Work in inches for uniform perpendicular thickness
    xi = (x - xlim[0]) * sx
    yi = (y - ylim[0]) * sy
    ds = np.hypot(np.diff(xi), np.diff(yi))
    s = np.concatenate([[0.0], np.cumsum(ds)])
    total_s = s[-1]
    body_end_s = max(total_s - head_len, total_s * 0.65)
    mask = s <= body_end_s
    xb, yb, sb = xi[mask], yi[mask], s[mask]
    # Append exact point at body_end_s
    xb = np.append(xb, np.interp(body_end_s, s, xi))
    yb = np.append(yb, np.interp(body_end_s, s, yi))
    sb = np.append(sb, body_end_s)

    dx = np.gradient(xb)
    dy = np.gradient(yb)
    norm = np.hypot(dx, dy) + 1e-12
    nx = -dy / norm
    ny = dx / norm

    frac = sb / (body_end_s + 1e-12)
    half_w = 0.5 * (w_start * (1.0 - frac) + w_end * frac)

    left_x = xb + nx * half_w
    left_y = yb + ny * half_w
    right_x = xb - nx * half_w
    right_y = yb - ny * half_w

    # Arrowhead
    hx0, hy0 = xb[-1], yb[-1]
    hx1, hy1 = xi[-1], yi[-1]
    hnx, hny = nx[-1], ny[-1]
    head_l = (hx0 + hnx * head_w * 0.5, hy0 + hny * head_w * 0.5)
    head_r = (hx0 - hnx * head_w * 0.5, hy0 - hny * head_w * 0.5)

    poly_i = np.vstack([
        np.column_stack([left_x, left_y]),
        [head_l],
        [(hx1, hy1)],
        [head_r],
        np.column_stack([right_x[::-1], right_y[::-1]]),
    ])
    # Convert back to data coords
    poly_d = np.column_stack([
        poly_i[:, 0] / sx + xlim[0],
        poly_i[:, 1] / sy + ylim[0],
    ])
    patch = Polygon(poly_d, closed=True, facecolor=color, edgecolor="none", zorder=zorder)
    ax.add_patch(patch)


def draw_straight_arrow(ax, x0, y0, x1, y1, color, lw_inches=0.055, head_w=0.14, head_l=0.14, zorder=10):
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    bbox = ax.get_position()
    fw, fh = ax.figure.get_size_inches()
    sx = (bbox.width * fw) / (xlim[1] - xlim[0])
    sy = (bbox.height * fh) / (ylim[1] - ylim[0])

    ax0, ay0 = (x0 - xlim[0]) * sx, (y0 - ylim[0]) * sy
    ax1, ay1 = (x1 - xlim[0]) * sx, (y1 - ylim[0]) * sy
    vx, vy = ax1 - ax0, ay1 - ay0
    L = np.hypot(vx, vy)
    if L < 1e-6:
        return
    ux, uy = vx / L, vy / L
    nx, ny = -uy, ux
    bl = max(L - head_l, 0.0)
    hw = lw_inches * 0.5
    hhw = head_w * 0.5
    pts_i = np.array([
        [ax0 + nx * hw, ay0 + ny * hw],
        [ax0 + ux * bl + nx * hw, ay0 + uy * bl + ny * hw],
        [ax0 + ux * bl + nx * hhw, ay0 + uy * bl + ny * hhw],
        [ax1, ay1],
        [ax0 + ux * bl - nx * hhw, ay0 + uy * bl - ny * hhw],
        [ax0 + ux * bl - nx * hw, ay0 + uy * bl - ny * hw],
        [ax0 - nx * hw, ay0 - ny * hw],
    ])
    pts_d = np.column_stack([pts_i[:, 0] / sx + xlim[0], pts_i[:, 1] / sy + ylim[0]])
    ax.add_patch(Polygon(pts_d, closed=True, facecolor=color, edgecolor="none", zorder=zorder))


def draw_world_polygons(ax, world, facecolor="none", edgecolor="#2E3A37", lw=0.45,
                        wrap_360=False, zorder=4):
    for rings in world.values():
        for coords in rings:
            lons = coords[:, 0].copy()
            lats = coords[:, 1]
            if wrap_360:
                lons_w = np.where(lons < 0.0, lons + 360.0, lons)
                # Skip polygons that jump across the antimeridian/prime meridian seam
                if np.max(np.abs(np.diff(lons_w))) > 180.0:
                    # Draw both unshifted and +360 shifted parts safely
                    for shift in (0.0, 360.0):
                        ls = lons + shift
                        ax.add_patch(Polygon(np.column_stack([ls, lats]), closed=True,
                                             facecolor=facecolor, edgecolor=edgecolor,
                                             linewidth=lw, zorder=zorder))
                    continue
                ax.add_patch(Polygon(np.column_stack([lons_w, lats]), closed=True,
                                     facecolor=facecolor, edgecolor=edgecolor,
                                     linewidth=lw, zorder=zorder))
            else:
                ax.add_patch(Polygon(np.column_stack([lons, lats]), closed=True,
                                     facecolor=facecolor, edgecolor=edgecolor,
                                     linewidth=lw, zorder=zorder))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    theme = _build_theme()
    world = load_world_lonlat()

    # Exact target aspect ratio: 3371 / 2687 = 1.25456
    fig_w, fig_h = 12.55, 10.00
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible full-figure overlay axes for connector lines, legends, and AR-locking corner dots
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.set_xticks([])
    ax_ov.set_yticks([])
    ax_ov.set_zorder(20)
    ax_ov.patch.set_alpha(0.0)
    # Tiny white-tinted corner anchor dots to lock exact aspect ratio under bbox_inches="tight"
    ax_ov.scatter([0.001, 0.999], [0.001, 0.999], s=0.5, c="#FFFFFF", alpha=0.01, zorder=0)

    # =========================================================================
    # 1. MAIN GLOBAL MAP (middle band, full width)
    # =========================================================================
    m_rect = [0.002, 0.224, 0.996, 0.556]
    ax_m = fig.add_axes(m_rect, frameon=False)
    ax_m.set_xlim(-171.0, 176.0)
    ax_m.set_ylim(-56.0, 77.5)
    ax_m.set_xticks([])
    ax_m.set_yticks([])
    ax_m.set_aspect("auto")

    # Synthetic AOD raster heatmap
    lon_vec = np.linspace(-172.0, 177.0, 920)
    lat_vec = np.linspace(-57.0, 78.5, 420)
    aod = _make_aod_field(lon_vec, lat_vec)

    norm = Normalize(vmin=-0.10, vmax=0.10)
    ax_m.imshow(
        aod,
        extent=[lon_vec[0], lon_vec[-1], lat_vec[0], lat_vec[-1]],
        origin="lower",
        cmap=theme["cmap"],
        norm=norm,
        aspect="auto",
        interpolation="bilinear",
        zorder=1,
    )

    # Country borders on top of heatmap
    draw_world_polygons(ax_m, world, facecolor="none", edgecolor=theme["border_main"], lw=0.45, zorder=4)

    # Threshold contours (±0.1 dotted, ±0.2 solid)
    aod_smooth = gaussian_filter(aod, sigma=(0.9, 1.1))
    ax_m.contour(
        lon_vec, lat_vec, aod_smooth,
        levels=[-0.10, 0.10],
        colors=[theme["contour"]],
        linewidths=0.95,
        linestyles="dotted",
        zorder=5,
    )
    ax_m.contour(
        lon_vec, lat_vec, aod_smooth,
        levels=[-0.20, 0.20],
        colors=[theme["contour"]],
        linewidths=1.15,
        linestyles="solid",
        zorder=6,
    )

    # Scale for circular icon badges on main map (compensate data-unit aspect ratio)
    m_w_in = m_rect[2] * fig_w
    m_h_in = m_rect[3] * fig_h
    m_dx = 176.0 - (-171.0)
    m_dy = 77.5 - (-56.0)
    m_ux_per_in = m_dx / m_w_in
    m_uy_per_in = m_dy / m_h_in

    badge_r_in = 0.275  # radius in inches for main map source icons
    rx_m = badge_r_in * m_ux_per_in
    ry_m = badge_r_in * m_uy_per_in

    map_icons = [
        ("ship", -148.0, 44.5),
        ("ship", -27.0, 49.0),
        ("fire", -101.0, 56.5),
        ("fire", 98.0, 59.5),
        ("factory", -71.0, 38.0),
        ("factory", 29.0, 50.0),
        ("factory", 92.0, 38.0),
        ("deforest", -45.0, -15.5),
        ("natural", -159.0, 14.0),
        ("natural", 10.0, 15.5),
        ("natural", -132.0, -45.0),
        ("natural", 94.0, -44.5),
    ]
    for kind, lo, la in map_icons:
        draw_source_icon(ax_m, kind, lo, la, rx_m, ry_m, zorder=10, edge_lw=0.95)

    # 3 Focal ringed regions on main map (white halo + blue ring)
    focal_regions = [
        ("eu", 4.0, 49.5, 0.34),
        ("in", 79.0, 19.5, 0.31),
        ("cn", 113.5, 31.0, 0.31),
    ]
    focal_fig_pts = {}
    for key, lo, la, r_in in focal_regions:
        rx_f = r_in * m_ux_per_in
        ry_f = r_in * m_uy_per_in
        ax_m.add_patch(Ellipse((lo, la), 2.0 * rx_f, 2.0 * ry_f,
                               facecolor="none", edgecolor="#FFFFFF", linewidth=3.4, zorder=8))
        ax_m.add_patch(Ellipse((lo, la), 2.0 * rx_f, 2.0 * ry_f,
                               facecolor="none", edgecolor=theme["accent_dark"], linewidth=1.65, zorder=9))
        # Compute figure coordinates of center
        fx = m_rect[0] + ((lo - (-171.0)) / m_dx) * m_rect[2]
        fy = m_rect[1] + ((la - (-56.0)) / m_dy) * m_rect[3]
        focal_fig_pts[key] = (fx, fy, r_in / fig_w, r_in / fig_h)

    # Embedded colorbar legend on South Pacific (left side of main map)
    ax_cb_title = fig.add_axes([0.025, 0.366, 0.235, 0.024])
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    ax_cb_title.imshow(grad, aspect="auto", cmap=theme["cmap"], extent=[-0.10, 0.10, 0.0, 1.0])
    ax_cb_title.set_yticks([])
    ax_cb_title.set_xticks([-0.10, -0.05, 0.00, 0.05, 0.10])
    ax_cb_title.set_xticklabels(["−0.10", "−0.05", "0.00", "0.05", "0.10"], fontsize=10.2, color=theme["text"])
    ax_cb_title.tick_params(axis="x", length=0, pad=4)
    for sp in ax_cb_title.spines.values():
        sp.set_visible(False)
    ax_cb_title.set_zorder(18)

    ax_ov.text(0.1425, 0.428, "气溶胶变化量\n(光学厚度 [无量纲])",
               ha="center", va="center", fontsize=11.4, fontweight="bold",
               color=theme["text"], linespacing=1.22, zorder=22)
    ax_ov.text(0.130, 0.312, "变化幅度超过 ±0.1", ha="center", va="center",
               fontsize=9.6, color=theme["text"], zorder=22)
    ax_ov.plot([0.204, 0.235], [0.312, 0.312], color=theme["contour"],
               linestyle="dotted", linewidth=1.8, zorder=22)
    ax_ov.text(0.130, 0.288, "变化幅度超过 ±0.2", ha="center", va="center",
               fontsize=9.6, color=theme["text"], zorder=22)
    ax_ov.plot([0.204, 0.235], [0.288, 0.288], color=theme["contour"],
               linestyle="solid", linewidth=1.8, zorder=22)

    # =========================================================================
    # 2. TOP-LEFT INSET (Europe → Arctic / Africa / East Asia)
    # =========================================================================
    tl_rect = [0.116, 0.798, 0.258, 0.194]
    ax_tl = fig.add_axes(tl_rect)
    ax_tl.set_facecolor(theme["ocean_inset"])
    ax_tl.set_xlim(-12.0, 128.0)
    ax_tl.set_ylim(11.0, 74.0)
    ax_tl.set_xticks([])
    ax_tl.set_yticks([])
    for sp in ax_tl.spines.values():
        sp.set_edgecolor(theme["frame_inset"])
        sp.set_linewidth(0.85)
    draw_world_polygons(ax_tl, world, facecolor=theme["land_inset"], edgecolor=theme["border_inset"], lw=0.45, zorder=2)

    # Source dot in Western Europe
    tl_dot = (4.5, 49.0)
    tl_w_in, tl_h_in = tl_rect[2] * fig_w, tl_rect[3] * fig_h
    tl_rx_in, tl_ry_in = 140.0 / tl_w_in, 63.0 / tl_h_in
    ax_tl.add_patch(Ellipse(tl_dot, 2.0 * 0.145 * tl_rx_in, 2.0 * 0.145 * tl_ry_in,
                            facecolor=theme["accent_dark"], edgecolor="#FFFFFF", linewidth=1.4, zorder=14))

    # 3 curved tapering blue arrows (bolder ribbon match)
    draw_tapered_curve_arrow(ax_tl, [(4.5, 49.0), (13.0, 58.0), (24.0, 70.5)],
                             w_start=0.175, w_end=0.068, head_len=0.18, head_w=0.19,
                             color=theme["accent_dark"], zorder=11)
    draw_tapered_curve_arrow(ax_tl, [(4.5, 49.0), (-0.5, 38.0), (-1.5, 22.5)],
                             w_start=0.155, w_end=0.062, head_len=0.18, head_w=0.19,
                             color=theme["accent_dark"], zorder=11)
    draw_tapered_curve_arrow(ax_tl, [(4.5, 49.0), (42.0, 45.0), (74.0, 40.0), (96.0, 35.0)],
                             w_start=0.175, w_end=0.072, head_len=0.20, head_w=0.20,
                             color=theme["accent_dark"], zorder=11)

    # Inset icons (thermometers + rainclouds)
    draw_thermometer(ax_tl, 35.0, 63.0, 0.145 * tl_rx_in, 0.145 * tl_ry_in, color=theme["accent"], zorder=15)
    draw_raincloud(ax_tl, 2.5, 21.5, 0.185 * tl_rx_in, 0.185 * tl_ry_in, color=theme["accent"], zorder=15)
    draw_thermometer(ax_tl, 102.0, 43.0, 0.145 * tl_rx_in, 0.145 * tl_ry_in, color=theme["accent"], zorder=15)
    draw_raincloud(ax_tl, 101.0, 23.0, 0.185 * tl_rx_in, 0.185 * tl_ry_in, color=theme["accent"], zorder=15)

    # =========================================================================
    # 3. TOP-RIGHT INSET (East Asia → North Pacific → North America → Europe)
    # =========================================================================
    tr_rect = [0.440, 0.798, 0.474, 0.194]
    ax_tr = fig.add_axes(tr_rect)
    ax_tr.set_facecolor(theme["ocean_inset"])
    ax_tr.set_xlim(98.0, 376.0)
    ax_tr.set_ylim(10.0, 73.0)
    ax_tr.set_xticks([])
    ax_tr.set_yticks([])
    for sp in ax_tr.spines.values():
        sp.set_edgecolor(theme["frame_inset"])
        sp.set_linewidth(0.85)
    draw_world_polygons(ax_tr, world, facecolor=theme["land_inset"], edgecolor=theme["border_inset"],
                        lw=0.45, wrap_360=True, zorder=2)

    tr_dot = (114.0, 34.5)
    tr_w_in, tr_h_in = tr_rect[2] * fig_w, tr_rect[3] * fig_h
    tr_rx_in, tr_ry_in = 278.0 / tr_w_in, 63.0 / tr_h_in
    ax_tr.add_patch(Ellipse(tr_dot, 2.0 * 0.145 * tr_rx_in, 2.0 * 0.145 * tr_ry_in,
                            facecolor=theme["accent_dark"], edgecolor="#FFFFFF", linewidth=1.4, zorder=14))

    # Long sinuous Rossby-like wave arrow spanning East Asia to Europe
    draw_tapered_curve_arrow(
        ax_tr,
        [(114.0, 34.5), (156.0, 52.0), (206.0, 51.0), (264.0, 38.0), (308.0, 34.5), (350.0, 44.5)],
        w_start=0.220, w_end=0.075, head_len=0.24, head_w=0.22,
        color=theme["accent_dark"], zorder=11,
    )

    draw_raincloud(ax_tr, 180.0, 62.5, 0.19 * tr_rx_in, 0.19 * tr_ry_in, color=theme["accent"], zorder=15)
    draw_thermometer(ax_tr, 250.0, 33.5, 0.15 * tr_rx_in, 0.15 * tr_ry_in, color=theme["accent"], zorder=15)
    draw_thermometer(ax_tr, 358.0, 48.0, 0.15 * tr_rx_in, 0.15 * tr_ry_in, color=theme["accent"], zorder=15)

    # =========================================================================
    # 4. BOTTOM-RIGHT INSET (Walker Circulation Loops across Indo-Pacific)
    # =========================================================================
    br_rect = [0.517, 0.004, 0.480, 0.200]
    ax_br = fig.add_axes(br_rect)
    ax_br.set_facecolor(theme["ocean_inset"])
    ax_br.set_xlim(32.0, 294.0)
    ax_br.set_ylim(-36.0, 34.0)
    ax_br.set_xticks([])
    ax_br.set_yticks([])
    for sp in ax_br.spines.values():
        sp.set_edgecolor(theme["frame_inset"])
        sp.set_linewidth(0.85)
    draw_world_polygons(ax_br, world, facecolor=theme["land_inset"], edgecolor=theme["border_inset"],
                        lw=0.45, wrap_360=True, zorder=2)

    br_w_in, br_h_in = br_rect[2] * fig_w, br_rect[3] * fig_h
    br_rx_in, br_ry_in = 262.0 / br_w_in, 70.0 / br_h_in

    br_dot_in = (89.5, 19.0)
    br_dot_cn = (118.0, 22.0)
    for d in (br_dot_in, br_dot_cn):
        ax_br.add_patch(Ellipse(d, 2.0 * 0.115 * br_rx_in, 2.0 * 0.115 * br_ry_in,
                                facecolor=theme["accent_dark"], edgecolor="#FFFFFF", linewidth=1.3, zorder=14))

    # Left circulation loop (Indian Ocean / Maritime Continent)
    y_top, y_bot = 8.0, -15.5
    # Top (pointing left)
    draw_straight_arrow(ax_br, 106.0, y_top, 78.0, y_top, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    draw_straight_arrow(ax_br, 72.0, y_top, 45.0, y_top, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    # Left (pointing down)
    draw_straight_arrow(ax_br, 44.0, y_top - 3.5, 44.0, y_bot + 3.0, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    # Bottom (pointing right)
    draw_straight_arrow(ax_br, 45.0, y_bot, 77.0, y_bot, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    draw_straight_arrow(ax_br, 83.0, y_bot, 108.0, y_bot, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    # Right (pointing up)
    draw_straight_arrow(ax_br, 108.0, y_bot + 2.5, 108.0, y_top - 2.5, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)

    # Right circulation loop (Pacific Walker cell)
    # Top (pointing right)
    draw_straight_arrow(ax_br, 127.0, y_top, 165.0, y_top, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    draw_straight_arrow(ax_br, 171.0, y_top, 210.0, y_top, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    draw_straight_arrow(ax_br, 216.0, y_top, 256.0, y_top, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    # Right (pointing down)
    draw_straight_arrow(ax_br, 257.0, y_top - 3.0, 257.0, y_bot + 3.0, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    # Bottom (pointing left)
    draw_straight_arrow(ax_br, 256.0, y_bot, 216.0, y_bot, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    draw_straight_arrow(ax_br, 210.0, y_bot, 171.0, y_bot, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    draw_straight_arrow(ax_br, 165.0, y_bot, 129.0, y_bot, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)
    # Left (pointing up)
    draw_straight_arrow(ax_br, 127.5, y_bot + 2.5, 127.5, y_top - 2.5, theme["accent_dark"], lw_inches=0.072, head_w=0.17, head_l=0.15)

    # Icons inside bottom-right inset (generous spacing & bolder rainclouds)
    draw_raincloud(ax_br, 58.0, -3.5, 0.19 * br_rx_in, 0.19 * br_ry_in, color=theme["accent"], zorder=15)
    draw_thermometer(ax_br, 117.7, 7.5, 0.145 * br_rx_in, 0.145 * br_ry_in, color=theme["accent"], zorder=15)
    draw_raincloud(ax_br, 143.5, -3.5, 0.19 * br_rx_in, 0.19 * br_ry_in, color=theme["accent"], zorder=15)
    draw_thermometer(ax_br, 241.0, 18.0, 0.145 * br_rx_in, 0.145 * br_ry_in, color=theme["accent"], zorder=15)
    draw_raincloud(ax_br, 271.5, -3.5, 0.19 * br_rx_in, 0.19 * br_ry_in, color=theme["accent"], zorder=15)

    # =========================================================================
    # 5. CONNECTOR LINES (focal map rings ↔ inset source dots)
    # =========================================================================
    def _to_fig(rect, xlim, ylim, x, y):
        fx = rect[0] + ((x - xlim[0]) / (xlim[1] - xlim[0])) * rect[2]
        fy = rect[1] + ((y - ylim[0]) / (ylim[1] - ylim[0])) * rect[3]
        return fx, fy

    tl_dot_fig = _to_fig(tl_rect, (-12.0, 128.0), (11.0, 74.0), *tl_dot)
    tr_dot_fig = _to_fig(tr_rect, (98.0, 376.0), (10.0, 73.0), *tr_dot)
    br_in_fig = _to_fig(br_rect, (32.0, 294.0), (-36.0, 34.0), *br_dot_in)
    br_cn_fig = _to_fig(br_rect, (32.0, 294.0), (-36.0, 34.0), *br_dot_cn)

    def _edge_pt(center_info, target_xy):
        cx, cy, rfx, rfy = center_info
        vx = (target_xy[0] - cx) * fig_w
        vy = (target_xy[1] - cy) * fig_h
        ang = np.arctan2(vy, vx)
        return cx + rfx * np.cos(ang), cy + rfy * np.sin(ang)

    conns = [
        (_edge_pt(focal_fig_pts["eu"], tl_dot_fig), tl_dot_fig),
        (_edge_pt(focal_fig_pts["cn"], tr_dot_fig), tr_dot_fig),
        (_edge_pt(focal_fig_pts["in"], br_in_fig), br_in_fig),
        (_edge_pt(focal_fig_pts["cn"], br_cn_fig), br_cn_fig),
    ]
    for p0, p1 in conns:
        ax_ov.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#FFFFFF", linewidth=3.0, zorder=19)
        ax_ov.plot([p0[0], p1[0]], [p0[1], p1[1]], color=theme["accent_dark"], linewidth=1.65, zorder=21)

    # =========================================================================
    # 6. BOTTOM-LEFT LEGEND (Sources + Local/Remote Impacts)
    # =========================================================================
    # Row 1: Sources of aerosol emissions
    ax_ov.text(0.004, 0.163, "气溶胶\n排放来源", ha="left", va="center",
               fontsize=11.0, fontweight="bold", color=theme["text"], linespacing=1.28, zorder=22)

    leg_r_in = 0.285
    lrx = leg_r_in / fig_w
    lry = leg_r_in / fig_h
    src_items = [
        ("factory", 0.128, "工业排放"),
        ("fire", 0.203, "林火排放"),
        ("ship", 0.278, "航运排放"),
        ("deforest", 0.353, "毁林排放"),
        ("natural", 0.428, "自然源"),
    ]
    for kind, lx, label in src_items:
        draw_source_icon(ax_ov, kind, lx, 0.175, lrx, lry, zorder=22, edge_lw=1.0)
        ax_ov.text(lx, 0.126, label, ha="center", va="center",
                   fontsize=9.6, color=theme["text"], zorder=22)

    # Thin horizontal divider line
    ax_ov.plot([0.004, 0.478], [0.100, 0.100], color="#A6A6A6", linewidth=0.9, zorder=22)

    # Row 2: Local & remote impacts
    ax_ov.text(0.004, 0.052, "气溶胶变化\n影响(局地\n与远程)", ha="left", va="center",
               fontsize=10.6, fontweight="bold", color=theme["text"], linespacing=1.26, zorder=22)

    draw_thermometer(ax_ov, 0.246, 0.062, 0.215 / fig_w, 0.215 / fig_h, color=theme["accent"], zorder=22)
    ax_ov.text(0.246, 0.022, "温度变化", ha="center", va="center",
               fontsize=9.6, color=theme["text"], zorder=22)

    draw_raincloud(ax_ov, 0.368, 0.062, 0.225 / fig_w, 0.225 / fig_h, color=theme["accent"], zorder=22)
    ax_ov.text(0.368, 0.022, "降水格局变化", ha="center", va="center",
               fontsize=9.6, color=theme["text"], zorder=22)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
