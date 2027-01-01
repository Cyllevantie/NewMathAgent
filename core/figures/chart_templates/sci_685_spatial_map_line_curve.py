# -*- coding: utf-8 -*-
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
import numpy as np
from matplotlib.path import Path as MplPath
from PIL import Image, ImageDraw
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

# =====================================================================
# Inlined Natural Earth 110m world polygons (standalone, zero deps)
# =====================================================================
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


def project_robinson(lons: np.ndarray, lats: np.ndarray, x_stretch: float = 1.0):
    al = np.clip(np.abs(lats), 0.0, 90.0)
    return 0.8487 * x_stretch * _CS_X(al) * np.deg2rad(lons), 1.3523 * _CS_Y(al) * np.sign(lats)


def load_world_lonlat() -> dict:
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


# =====================================================================
# Palette & discrete heat levels (with full recolor mode support)
# =====================================================================
_LEVELS = np.array([0, 3, 8, 24, 56, 112, 168, 240, 480, 720], dtype=np.float64)
_TICK_LABELS = ["0", "3", "8", "24", "56", "112", "168", "240", "480", "720"]

_ORIG_BIN_COLORS = [
    "#E0E2E1",  # 0 - 3 (neutral light land)
    "#F6F4E2",  # 3 - 8
    "#F2E5A3",  # 8 - 24
    "#F4D94E",  # 24 - 56
    "#F3B31C",  # 56 - 112
    "#EF8C17",  # 112 - 168
    "#E76616",  # 168 - 240
    "#DD4C1B",  # 240 - 480
    "#C42217",  # 480 - 720
    "#A60A13",  # > 720 (over triangle)
]
_ORIG_LINE_COLORS = ["#101010", "#296A9B", "#39AA6B"]


def _resolve_colors():
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        bin_colors = ["#DFE1E0"] + [mcolors.to_hex(cmap(t)) for t in np.linspace(0.14, 0.96, 9)]
        line_colors = [mcolors.to_hex(cmap(t)) for t in (0.18, 0.55, 0.85)]
    elif has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        ramp = mcolors.LinearSegmentedColormap.from_list("custom_heat", pal[: max(3, min(len(pal), 6))])
        bin_colors = ["#DFE1E0"] + [mcolors.to_hex(ramp(t)) for t in np.linspace(0.08, 0.98, 9)]
        line_colors = pal[:3]
    else:
        bin_colors = list(_ORIG_BIN_COLORS)
        line_colors = list(_ORIG_LINE_COLORS)
    return bin_colors, line_colors


# =====================================================================
# Synthetic spatially coherent heat-hour fields (generic climate data)
# =====================================================================
def _gauss2d(lon, lat, lon0, lat0, sx, sy, amp, angle_deg=0.0):
    th = np.deg2rad(angle_deg)
    dx = lon - lon0
    dy = lat - lat0
    xr = dx * np.cos(th) + dy * np.sin(th)
    yr = -dx * np.sin(th) + dy * np.cos(th)
    return amp * np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def _make_noise(shape, seed, sigma=2.2):
    rng = np.random.default_rng(seed)
    n = rng.standard_normal(shape)
    n = gaussian_filter(n, sigma=sigma)
    n = n / (np.std(n) + 1e-8)
    return n


def _field_west_africa(lon2d, lat2d, warming_c, noise_fine, noise_coarse):
    # Carefully calibrated to match One Earth Fig 3 (+1.5 to +4.0 C) intensity & coverage
    s_map = {1.5: 0.145, 2.0: 0.255, 3.0: 0.485, 4.0: 0.78}
    s = s_map.get(warming_c, 0.145)
    # Sahel zonal belt from Senegal/Mauritania across Mali/Niger/Chad to Sudan
    base = (
        _gauss2d(lon2d, lat2d, 5.2, 13.0, 9.2, 2.15, 440.0, angle_deg=-5.0)
        + _gauss2d(lon2d, lat2d, 15.2, 12.6, 5.8, 2.35, 340.0, angle_deg=6.0)
        + _gauss2d(lon2d, lat2d, -5.2, 14.3, 6.8, 1.9, 240.0, angle_deg=-4.0)
        + _gauss2d(lon2d, lat2d, -12.5, 14.6, 3.0, 1.6, 110.0, angle_deg=0.0)
        + _gauss2d(lon2d, lat2d, 2.2, 8.2, 4.8, 2.2, 125.0, angle_deg=4.0)
        + _gauss2d(lon2d, lat2d, 29.0, 15.6, 4.6, 2.9, 175.0, angle_deg=8.0)
        + _gauss2d(lon2d, lat2d, 35.0, 13.0, 3.2, 3.0, 130.0, angle_deg=0.0)
    )
    # Gradual southern/eastern expansion noticeable at +3 and +4 C
    if warming_c >= 3.0:
        f34 = 0.36 if warming_c == 3.0 else 0.92
        base += f34 * (
            _gauss2d(lon2d, lat2d, -1.5, 7.6, 5.8, 2.8, 120.0)
            + _gauss2d(lon2d, lat2d, 10.5, 8.8, 5.2, 2.6, 130.0)
            + _gauss2d(lon2d, lat2d, 24.5, 2.0, 5.2, 2.5, 115.0, angle_deg=8.0)
            + _gauss2d(lon2d, lat2d, 28.8, 16.2, 5.2, 2.8, 125.0)
            + _gauss2d(lon2d, lat2d, 17.5, 13.0, 7.5, 3.8, 155.0)
        )
    # Dampen deep Sahara northern band and southern Atlantic edge
    north_damp = np.clip((21.8 - lat2d) / 5.2, 0.0, 1.0)
    field = base * north_damp * (s ** 1.18)
    # Multi-scale variability for natural climate-model texture
    mod = 1.0 + 0.30 * noise_coarse + 0.18 * noise_fine
    field = field * np.clip(mod, 0.32, 1.68)
    # Sparse threshold so +1.5 C shows only a delicate pale-yellow Sahel stripe
    thr = {1.5: 19.0, 2.0: 21.0, 3.0: 20.0, 4.0: 15.0}.get(warming_c, 19.0)
    field = np.where(field > thr, field - thr * 0.78, 0.0)
    if warming_c >= 3.0:
        extra = _gauss2d(lon2d, lat2d, 25.8, 1.8, 4.2, 2.0, 38.0 if warming_c == 3.0 else 95.0)
        extra *= np.clip(1.0 + 0.38 * noise_fine, 0.2, 1.6)
        field = np.maximum(field, extra)
    if warming_c == 1.5:
        field *= np.clip((lon2d + 13.5) / 5.5, 0.0, 1.0)
    return field


def _field_south_asia(lon2d, lat2d, warming_c, noise_fine, noise_coarse):
    # Calibrated so +1.5 C stays strictly on Indus-Ganges plain while +4 C reaches rich red-orange
    s_map = {1.5: 0.20, 2.0: 0.33, 3.0: 0.56, 4.0: 0.86}
    s = s_map.get(warming_c, 0.20)
    # Narrow Indus-Ganges alluvial plain arc + NW desert fringe + eastern delta
    indus = _gauss2d(lon2d, lat2d, 72.2, 29.8, 2.5, 3.3, 470.0, angle_deg=-24.0)
    ganges_u = _gauss2d(lon2d, lat2d, 78.8, 26.8, 4.0, 1.65, 290.0, angle_deg=26.0)
    ganges_l = _gauss2d(lon2d, lat2d, 86.2, 24.4, 3.5, 1.55, 220.0, angle_deg=14.0)
    sindh = _gauss2d(lon2d, lat2d, 69.5, 26.6, 2.2, 2.1, 270.0, angle_deg=10.0)
    makran = _gauss2d(lon2d, lat2d, 64.0, 25.6, 3.4, 1.0, 170.0, angle_deg=-6.0)
    gujarat = _gauss2d(lon2d, lat2d, 72.8, 22.0, 2.2, 1.8, 125.0, angle_deg=0.0)
    base = indus + ganges_u + ganges_l + 0.85 * sindh + 0.45 * makran + 0.35 * gujarat

    if warming_c >= 2.0:
        f = {2.0: 0.22, 3.0: 0.52, 4.0: 0.92}[warming_c]
        base += f * (
            _gauss2d(lon2d, lat2d, 76.2, 20.0, 3.8, 3.8, 145.0)
            + _gauss2d(lon2d, lat2d, 80.2, 14.5, 2.3, 4.2, 120.0, angle_deg=-15.0)
            + _gauss2d(lon2d, lat2d, 86.0, 21.6, 3.0, 2.6, 175.0)
            + _gauss2d(lon2d, lat2d, 90.8, 24.8, 2.8, 2.2, 210.0)
            + _gauss2d(lon2d, lat2d, 74.2, 28.4, 3.6, 2.6, 200.0)
            + _gauss2d(lon2d, lat2d, 71.2, 23.6, 3.0, 2.2, 155.0)
        )
    if warming_c >= 3.0:
        f34 = 0.38 if warming_c == 3.0 else 0.90
        base += f34 * (
            _gauss2d(lon2d, lat2d, 81.5, 22.8, 4.5, 3.2, 165.0)
            + _gauss2d(lon2d, lat2d, 78.2, 11.4, 2.1, 3.0, 95.0)
            + _gauss2d(lon2d, lat2d, 80.5, 8.2, 1.2, 1.6, 48.0)
            + _gauss2d(lon2d, lat2d, 66.2, 25.4, 3.5, 1.25, 150.0)
            + _gauss2d(lon2d, lat2d, 92.2, 26.2, 2.4, 1.4, 125.0)
            # Keep western coast / Deccan contrast rich at +4 C
            + _gauss2d(lon2d, lat2d, 75.5, 18.2, 2.5, 3.0, 90.0)
        )
    # Sharp northern barrier mimicking Himalayan foothills
    himalaya_line = 31.8 - 0.34 * np.clip(lon2d - 73.0, 0.0, 18.0)
    him_mask = np.clip((himalaya_line + 1.6 - lat2d) / 2.0, 0.0, 1.0)
    field = base * him_mask * (s ** 1.08)
    mod = 1.0 + 0.28 * noise_coarse + 0.18 * noise_fine
    field = field * np.clip(mod, 0.38, 1.64)
    thr = {1.5: 20.0, 2.0: 21.0, 3.0: 19.0, 4.0: 14.0}.get(warming_c, 20.0)
    field = np.where(field > thr, field - thr * 0.72, 0.0)
    return field


def _make_land_ocean_masks(world, lon_min, lon_max, lat_min, lat_max, width_px, height_px):
    img = Image.new("L", (width_px, height_px), 0)
    draw = ImageDraw.Draw(img)
    for code, polys in world.items():
        if code == "ATA":
            continue
        for poly in polys:
            if (
                poly[:, 0].max() < lon_min - 2
                or poly[:, 0].min() > lon_max + 2
                or poly[:, 1].max() < lat_min - 2
                or poly[:, 1].min() > lat_max + 2
            ):
                continue
            xs = (poly[:, 0] - lon_min) / (lon_max - lon_min) * (width_px - 1)
            ys = (lat_max - poly[:, 1]) / (lat_max - lat_min) * (height_px - 1)
            pts = list(zip(xs.tolist(), ys.tolist()))
            if len(pts) >= 3:
                draw.polygon(pts, fill=255)
    land_mask = np.asarray(img, dtype=np.uint8) > 127
    # RGBA ocean overlay (white on ocean, transparent on land)
    ocean_rgba = np.zeros((height_px, width_px, 4), dtype=np.uint8)
    ocean_rgba[~land_mask, 0] = 255
    ocean_rgba[~land_mask, 1] = 255
    ocean_rgba[~land_mask, 2] = 255
    ocean_rgba[~land_mask, 3] = 255
    return land_mask, ocean_rgba


def _field_to_rgba(field, bin_colors):
    # Map scalar field to discrete bin colors; values < 3 are transparent so base land shows cleanly
    rgb_bins = np.array([mcolors.to_rgb(c) for c in bin_colors], dtype=np.float32)
    idx = np.digitize(field, _LEVELS) - 1
    idx = np.clip(idx, 0, len(rgb_bins) - 1)
    rgba = np.zeros((field.shape[0], field.shape[1], 4), dtype=np.float32)
    rgba[..., :3] = rgb_bins[idx]
    rgba[..., 3] = np.where(field >= 3.0, 1.0, 0.0)
    return rgba


def _draw_region_borders(ax, world, lon_min, lon_max, lat_min, lat_max, land_color="#E1E3E2", border_color="#6F7675", lw=0.40):
    for code, polys in world.items():
        if code == "ATA":
            continue
        for poly in polys:
            if (
                poly[:, 0].max() < lon_min - 2
                or poly[:, 0].min() > lon_max + 2
                or poly[:, 1].max() < lat_min - 2
                or poly[:, 1].min() > lat_max + 2
            ):
                continue
            patch = mpatches.Polygon(
                poly, closed=True, facecolor=land_color, edgecolor="none", zorder=1.0
            )
            ax.add_patch(patch)
            ax.plot(poly[:, 0], poly[:, 1], color=border_color, lw=lw, zorder=4.0, solid_joinstyle="round")


def _draw_region_rivers(ax, rivers, color="#AEC3D1", lw=0.42):
    for r in rivers:
        arr = np.asarray(r, dtype=np.float64)
        ax.plot(arr[:, 0], arr[:, 1], color=color, lw=lw, zorder=3.5, alpha=0.85, solid_capstyle="round")


def _build_regional_rivers():
    wa_rivers = [
        # Upper-middle-lower main western arc
        [(-10.5, 10.2), (-8.5, 12.6), (-5.0, 14.5), (-3.0, 16.5), (0.0, 15.8), (2.2, 13.6), (4.5, 11.2), (6.5, 8.2), (6.2, 4.7)],
        # Eastern tributary
        [(6.5, 7.8), (9.0, 8.6), (11.5, 9.5), (13.4, 9.2)],
        # Far-west channel
        [(-15.5, 16.0), (-13.0, 15.6), (-11.0, 14.2)],
        # Southern delta channels
        [(-3.2, 10.8), (-2.0, 8.2), (-1.4, 5.8)],
        [(16.2, 9.2), (14.5, 11.8), (13.8, 13.2)],
        [(21.0, 3.0), (19.0, 1.5), (17.5, -0.5)],
        [(31.5, 9.5), (32.2, 13.0), (32.5, 15.6), (33.5, 19.2), (31.5, 22.0)],
    ]
    sa_rivers = [
        # Western alluvial river network
        [(77.2, 34.2), (74.5, 33.4), (72.0, 31.8), (70.0, 29.2), (68.4, 26.8), (67.4, 24.4)],
        [(75.0, 31.2), (72.8, 30.2), (71.0, 29.6)],
        [(76.2, 31.8), (74.0, 31.2), (72.2, 30.6)],
        # Central-eastern alluvial river network
        [(78.2, 30.4), (79.5, 28.0), (81.8, 26.4), (84.8, 25.6), (87.8, 25.2), (89.5, 23.8), (90.6, 22.2)],
        [(77.2, 29.5), (78.0, 27.6), (80.2, 26.1), (82.0, 25.3)],
        [(94.8, 27.8), (92.2, 26.4), (89.8, 25.8), (89.6, 23.6)],
        # Southern peninsula channels
        [(73.8, 21.8), (76.2, 21.6), (78.5, 22.2)],
        [(74.0, 19.8), (77.5, 18.8), (80.2, 17.6), (82.2, 16.8)],
        [(74.2, 17.2), (77.0, 16.2), (79.8, 16.0), (80.9, 15.8)],
    ]
    return wa_rivers, sa_rivers


def _build_station_dots():
    wa_dots = [
        (-16.2, 14.7), (-8.0, 12.6), (-4.0, 5.4), (-0.2, 5.6),
        (3.4, 6.4), (8.5, 11.9), (12.0, 12.2), (32.5, 15.6),
    ]
    sa_dots = [
        (67.0, 24.9), (74.3, 31.5), (77.2, 28.6), (72.6, 23.0),
        (72.9, 19.1), (72.9, 18.0), (80.9, 26.8), (85.1, 25.6),
        (88.4, 22.6), (90.4, 23.8), (69.6, 29.8), (75.8, 30.8),
    ]
    return wa_dots, sa_dots


def _draw_callout_cone(fig, p_top_l, p_top_r, p_bot_r, p_bot_l, bend=0.45, color="#8D9291", alpha=0.72):
    # Flared concave polygon in figure coordinates
    t = np.linspace(0.0, 1.0, 40)
    # Left edge curve from top_l down to bot_l
    left_y = (1 - t) * p_top_l[1] + t * p_bot_l[1]
    left_x = (1 - t) ** (1 + bend * 2.2) * (p_top_l[0] - p_bot_l[0]) + p_bot_l[0]
    # Right edge curve from bot_r up to top_r
    right_y = (1 - t) * p_top_r[1] + t * p_bot_r[1]
    right_x = (1 - t) ** (1 + bend * 2.2) * (p_top_r[0] - p_bot_r[0]) + p_bot_r[0]
    verts = np.vstack([
        np.column_stack([left_x, left_y]),
        np.column_stack([right_x[::-1], right_y[::-1]]),
    ])
    poly = mpatches.Polygon(
        verts, closed=True, transform=fig.transFigure,
        facecolor=color, edgecolor="none", alpha=alpha, zorder=0.8,
    )
    fig.add_artist(poly)


def _draw_bottom_cone(fig, p_top_l, p_top_r, p_bot_r, p_bot_l, color="#929695", alpha=0.68):
    t = np.linspace(0.0, 1.0, 40)
    left_y = (1 - t) * p_top_l[1] + t * p_bot_l[1]
    left_x = p_top_l[0] + (p_bot_l[0] - p_top_l[0]) * (t ** 2.15)
    right_y = (1 - t) * p_top_r[1] + t * p_bot_r[1]
    right_x = p_top_r[0] + (p_bot_r[0] - p_top_r[0]) * (t ** 2.15)
    verts = np.vstack([
        np.column_stack([left_x, left_y]),
        np.column_stack([right_x[::-1], right_y[::-1]]),
    ])
    poly = mpatches.Polygon(
        verts, closed=True, transform=fig.transFigure,
        facecolor=color, edgecolor="none", alpha=alpha, zorder=0.8,
    )
    fig.add_artist(poly)


def _draw_world_map(ax_w, world, bin_colors, wa_box, sa_box, x_stretch=1.14):
    lon_min_w, lon_max_w = -170.0, 180.0
    lat_min_w, lat_max_w = -56.0, 84.0
    xmin, _ = project_robinson(np.array([lon_min_w]), np.array([0.0]), x_stretch=x_stretch)
    xmax, _ = project_robinson(np.array([lon_max_w]), np.array([0.0]), x_stretch=x_stretch)
    _, ymin = project_robinson(np.array([0.0]), np.array([lat_min_w]), x_stretch=x_stretch)
    _, ymax = project_robinson(np.array([0.0]), np.array([lat_max_w]), x_stretch=x_stretch)

    ax_w.set_xlim(xmin[0] * 1.01, xmax[0] * 1.01)
    ax_w.set_ylim(ymin[0] * 1.03, ymax[0] * 1.02)
    ax_w.set_aspect("equal", adjustable="box")
    ax_w.axis("off")

    # Draw land polygons in Robinson projection
    land_color = "#DCDEE0"
    border_color = "#9BA09E"
    for code, polys in world.items():
        if code == "ATA":
            continue
        for poly in polys:
            px, py = project_robinson(poly[:, 0], poly[:, 1], x_stretch=x_stretch)
            patch = mpatches.Polygon(
                np.column_stack([px, py]), closed=True,
                facecolor=land_color, edgecolor=border_color, lw=0.30, zorder=1.0,
            )
            ax_w.add_patch(patch)

    # Render global +1.5 C heat hotspots masked cleanly by land polygons
    glon = np.linspace(-170.0, 180.0, 520)
    glat = np.linspace(-56.0, 84.0, 220)
    LON, LAT = np.meshgrid(glon, glat)
    n_c = _make_noise(LON.shape, seed=101, sigma=3.0)
    n_f = _make_noise(LON.shape, seed=102, sigma=1.1)
    gfield = (
        0.55 * _gauss2d(LON, LAT, 6.0, 13.0, 9.0, 2.8, 220.0, angle_deg=-4.0)
        + 0.72 * _gauss2d(LON, LAT, 72.5, 29.5, 3.6, 4.2, 300.0, angle_deg=-22.0)
        + 0.65 * _gauss2d(LON, LAT, 80.5, 26.2, 5.2, 2.5, 210.0, angle_deg=24.0)
        + 0.45 * _gauss2d(LON, LAT, 114.5, 34.5, 5.5, 3.8, 125.0, angle_deg=10.0)
        + 0.35 * _gauss2d(LON, LAT, 108.0, 23.0, 4.2, 2.6, 75.0)
        + 0.30 * _gauss2d(LON, LAT, 52.0, 25.0, 5.0, 2.8, 70.0)
        + 0.28 * _gauss2d(LON, LAT, 131.0, -21.0, 5.5, 3.0, 48.0)
        + 0.22 * _gauss2d(LON, LAT, -100.0, 23.5, 3.8, 2.5, 32.0)
    )
    gfield = gfield * np.clip(1.0 + 0.24 * n_c + 0.14 * n_f, 0.4, 1.55)
    gfield = np.where(gfield > 14.0, gfield - 10.0, 0.0)

    # Rasterize land mask in projected coordinates for crisp world clipping
    mw, mh = 520, 220
    img = Image.new("L", (mw, mh), 0)
    draw = ImageDraw.Draw(img)
    x0, x1 = xmin[0] * 1.01, xmax[0] * 1.01
    y0, y1 = ymin[0] * 1.03, ymax[0] * 1.02
    for code, polys in world.items():
        if code == "ATA":
            continue
        for poly in polys:
            px, py = project_robinson(poly[:, 0], poly[:, 1], x_stretch=x_stretch)
            xs = (px - x0) / (x1 - x0) * (mw - 1)
            ys = (y1 - py) / (y1 - y0) * (mh - 1)
            pts = list(zip(xs.tolist(), ys.tolist()))
            if len(pts) >= 3:
                draw.polygon(pts, fill=255)
    land_mask_proj = np.asarray(img, dtype=np.uint8) > 127

    # Map lon/lat field directly onto projected pixels
    py_grid = np.linspace(y1, y0, mh)
    px_grid = np.linspace(x0, x1, mw)
    PX, PY = np.meshgrid(px_grid, py_grid)
    # Approximate inverse Robinson using precomputed spline lookup
    lat_samp = np.linspace(-88.0, 88.0, 720)
    _, py_samp = project_robinson(np.zeros_like(lat_samp), lat_samp, x_stretch=x_stretch)
    lat_inv = np.interp(PY, py_samp, lat_samp)
    al = np.clip(np.abs(lat_inv), 0.0, 90.0)
    lon_inv = np.rad2deg(PX / (0.8487 * x_stretch * _CS_X(al) + 1e-9))

    # Evaluate global +1.5 C field directly on projected grid (subtle yellow-amber accents)
    g_proj = (
        0.38 * _gauss2d(lon_inv, lat_inv, 6.0, 13.0, 8.5, 2.2, 150.0, angle_deg=-4.0)
        + 0.48 * _gauss2d(lon_inv, lat_inv, 72.5, 29.8, 3.2, 3.6, 190.0, angle_deg=-22.0)
        + 0.45 * _gauss2d(lon_inv, lat_inv, 80.5, 26.5, 4.8, 2.0, 155.0, angle_deg=24.0)
        + 0.32 * _gauss2d(lon_inv, lat_inv, 114.5, 34.5, 4.8, 3.4, 95.0, angle_deg=10.0)
        + 0.26 * _gauss2d(lon_inv, lat_inv, 108.5, 22.8, 3.8, 2.2, 56.0)
        + 0.24 * _gauss2d(lon_inv, lat_inv, 52.0, 25.0, 4.6, 2.4, 52.0)
        + 0.20 * _gauss2d(lon_inv, lat_inv, 131.0, -21.0, 4.8, 2.6, 36.0)
    )
    g_proj = g_proj * np.clip(1.0 + 0.22 * n_c + 0.14 * n_f, 0.38, 1.50)
    g_proj = np.where((g_proj > 12.0) & land_mask_proj & (np.abs(lon_inv) < 179.0), g_proj - 8.5, 0.0)
    rgba_w = _field_to_rgba(g_proj, bin_colors)
    ax_w.imshow(rgba_w, extent=[x0, x1, y0, y1], origin="upper", interpolation="nearest", zorder=2.0)

    # Re-stroke delicate borders on top of heat field
    for code, polys in world.items():
        if code == "ATA":
            continue
        for poly in polys:
            px, py = project_robinson(poly[:, 0], poly[:, 1], x_stretch=x_stretch)
            ax_w.plot(px, py, color="#9BA09E", lw=0.22, zorder=2.6)

    # Draw shaded zoom indicator boxes on world map and return figure-space corners
    box_corners_fig = {}
    for name, (l0, l1, b0, b1) in (("wa", wa_box), ("sa", sa_box)):
        lons_edge = np.concatenate([
            np.linspace(l0, l1, 20), np.full(20, l1),
            np.linspace(l1, l0, 20), np.full(20, l0),
        ])
        lats_edge = np.concatenate([
            np.full(20, b0), np.linspace(b0, b1, 20),
            np.full(20, b1), np.linspace(b1, b0, 20),
        ])
        bx, by = project_robinson(lons_edge, lats_edge, x_stretch=x_stretch)
        rect_patch = mpatches.Polygon(
            np.column_stack([bx, by]), closed=True,
            facecolor="#8C9190", edgecolor="#6F7473", lw=0.65,
            alpha=0.28, zorder=3.5,
        )
        ax_w.add_patch(rect_patch)
        ax_w.plot(
            np.append(bx, bx[0]), np.append(by, by[0]),
            color="#6F7473", lw=0.65, zorder=3.6,
        )
        # Store data-coordinate bounding box
        box_corners_fig[name] = (bx.min(), bx.max(), by.min(), by.max())

    return box_corners_fig


def _draw_colorbar(fig, bin_colors, x0=0.160, w=0.015, y0=0.638, h=0.180):
    ax_cb = fig.add_axes([x0, y0, w, h])
    n_bins = len(_LEVELS) - 1  # 9 solid bins (0..720)
    bar_h = h * 0.89
    ax_cb.set_position([x0, y0, w, bar_h])
    for i in range(n_bins):
        rect = mpatches.Rectangle(
            (0.0, i), 1.0, 1.0, facecolor=bin_colors[i], edgecolor="none"
        )
        ax_cb.add_patch(rect)
        # Thin white/gray horizontal separator tick line across edge
        if i > 0:
            ax_cb.plot([0.0, 1.0], [i, i], color="#7C807F", lw=0.45)

    ax_cb.set_xlim(0.0, 1.0)
    ax_cb.set_ylim(0.0, n_bins)
    ax_cb.set_xticks([])
    ax_cb.set_yticks(np.arange(len(_LEVELS)))
    ax_cb.set_yticklabels(_TICK_LABELS, fontsize=10.2, color="#1F1F1F")
    ax_cb.yaxis.tick_right()
    ax_cb.tick_params(axis="y", which="major", length=3.2, width=0.65, pad=3.5, color="#555555")
    for side in ("top", "left"):
        ax_cb.spines[side].set_visible(False)
    ax_cb.spines["right"].set_visible(True)
    ax_cb.spines["right"].set_color("#707473")
    ax_cb.spines["right"].set_linewidth(0.55)
    ax_cb.spines["bottom"].set_visible(True)
    ax_cb.spines["bottom"].set_color("#707473")
    ax_cb.spines["bottom"].set_linewidth(0.55)

    # Top triangular cap for "> 720"
    tri_y0 = y0 + bar_h
    tri_h = h * 0.145
    tri = mpatches.Polygon(
        [[x0, tri_y0], [x0 + w, tri_y0], [x0 + 0.5 * w, tri_y0 + tri_h]],
        closed=True, transform=fig.transFigure,
        facecolor=bin_colors[-1], edgecolor="#707473", lw=0.40, zorder=5.0,
    )
    fig.add_artist(tri)
    # Thin line separating cap from 480-720 bin
    fig.lines.append(matplotlib.lines.Line2D(
        [x0, x0 + w], [tri_y0, tri_y0], transform=fig.transFigure, color="#7C807F", lw=0.45, zorder=5.1
    ))

    # Title directly below colorbar
    fig.text(
        x0 + w * 1.15, y0 - 0.017, "年高温小时数",
        ha="center", va="top", fontsize=10.2, fontweight="bold", color="#1A1A1A",
    )


def _draw_bottom_curve(fig, line_colors):
    ax = fig.add_axes([0.088, 0.056, 0.770, 0.254])
    ax.set_facecolor("#FFFFFF")

    x = np.linspace(1.0, 5.0, 260)

    def _curve(x_arr, x_start, y_end, power, hw_start, hw_end):
        u = np.clip((x_arr - x_start) / (5.0 - x_start), 0.0, 1.0)
        y = y_end * (u ** power)
        hw = hw_start + (hw_end - hw_start) * (u ** 0.90)
        # Keep band gently tapered near zero before x_start
        lo = np.maximum(0.0, y - hw)
        hi = y + hw * np.where(x_arr >= x_start - 0.18, 1.0, 0.0)
        # Soft ramp right at onset
        ramp = np.clip((x_arr - (x_start - 0.15)) / 0.22, 0.0, 1.0)
        hi = np.where(x_arr < x_start, np.maximum(0.0, (x_arr - (x_start - 0.14)) * 11.0 * ramp), hi)
        return y, lo, hi

    specs = [
        (1.18, 66.2, 1.06, 1.8, 4.9, "111 亿", 0.16),
        (1.22, 52.8, 1.07, 1.4, 4.1, "95 亿", 0.20),
        (1.26, 44.5, 1.08, 1.2, 3.6, "69 亿", 0.22),
    ]
    for (xs, ye, pw, hs, he, lbl, alp), col in zip(specs, line_colors):
        y, lo, hi = _curve(x, xs, ye, pw, hs, he)
        ax.fill_between(x, lo, hi, color=col, alpha=alp, lw=0, zorder=2)
        ax.plot(x, y, color=col, lw=2.3, solid_capstyle="round", zorder=3)
        ax.text(
            5.06, ye, lbl,
            ha="left", va="center", fontsize=11.4, color="#1F1F1F",
            clip_on=False,
        )

    ax.set_xlim(0.0, 5.15)
    ax.set_ylim(0.0, 71.0)
    ax.set_xticks([0, 1, 2, 3, 4, 5])
    ax.set_xticklabels(["0", "1", "2", "3", "4", "5"], fontsize=10.2, color="#1F1F1F")
    ax.set_yticks([0, 20, 40, 60])
    ax.set_yticklabels(["0", "20", "40", "60"], fontsize=10.2, color="#1F1F1F")
    ax.tick_params(axis="both", which="major", length=4.2, width=0.9, color="#1A1A1A", pad=5.0)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")

    # Arrowheads at ends of x and y axes
    ax.plot(
        5.15, 0.0, marker=(3, 0, -90), markersize=8.5,
        color="#1A1A1A", clip_on=False, zorder=5, linestyle="none",
    )
    ax.plot(
        0.0, 71.0, marker=(3, 0, 0), markersize=8.5,
        color="#1A1A1A", clip_on=False, zorder=5, linestyle="none",
    )

    ax.set_xlabel("全球升温 (°C)", fontsize=11.0, color="#1A1A1A", labelpad=6.0)
    ax.set_ylabel("受影响人口比例 (%)", fontsize=11.0, color="#1A1A1A", labelpad=8.0)

    ax.text(
        0.22, 69.5, "极端温度暴露",
        ha="left", va="top", fontsize=13.2, fontweight="bold", color="#111111",
    )
    ax.text(
        3.72, 58.5, "人口分布\n情景",
        ha="center", va="center", fontsize=11.2, color="#1A1A1A", linespacing=1.24,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    world = load_world_lonlat()
    bin_colors, line_colors = _resolve_colors()
    wa_rivers, sa_rivers = _build_regional_rivers()
    wa_dots, sa_dots = _build_station_dots()

    # Exact aspect ratio matching reference 2906x2936 (AR = 0.990)
    fig = plt.figure(figsize=(10.0, 10.1), facecolor="#FFFFFF")

    # Invisible diagonal anchors to lock tight bounding box aspect ratio to exactly 10.0 x 10.1
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    scenarios = [1.5, 2.0, 3.0, 4.0]
    scen_labels = ["+1.5°C", "+2°C", "+3°C", "+4°C"]

    margin_x = 0.012
    gap_x = 0.008
    panel_w = (1.0 - 2 * margin_x - 3 * gap_x) / 4.0  # 0.238

    # ------------------------------------------------------------------
    # Top row: West Africa / Sahel zoom panels (4 scenarios)
    # ------------------------------------------------------------------
    wa_lon = (-19.5, 35.5)
    wa_lat = (-2.0, 27.5)
    wa_h = 0.136
    wa_y0 = 0.858
    wa_land_mask, wa_ocean_rgba = _make_land_ocean_masks(
        world, wa_lon[0], wa_lon[1], wa_lat[0], wa_lat[1], 660, 360
    )
    wa_nx, wa_ny = 110, 58
    wlon_g = np.linspace(wa_lon[0], wa_lon[1], wa_nx)
    wlat_g = np.linspace(wa_lat[0], wa_lat[1], wa_ny)
    WLON, WLAT = np.meshgrid(wlon_g, wlat_g)
    wa_nc = _make_noise(WLON.shape, seed=21, sigma=3.0)
    wa_nf = _make_noise(WLON.shape, seed=22, sigma=1.15)

    for i, (sc, lbl) in enumerate(zip(scenarios, scen_labels)):
        px = margin_x + i * (panel_w + gap_x)
        ax = fig.add_axes([px, wa_y0, panel_w, wa_h])
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(wa_lon[0], wa_lon[1])
        ax.set_ylim(wa_lat[0], wa_lat[1])
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#2A2A2A")
            sp.set_linewidth(0.75)

        _draw_region_borders(ax, world, wa_lon[0], wa_lon[1], wa_lat[0], wa_lat[1], land_color="#E1E3E2", border_color="#6E7574", lw=0.38)
        fld = _field_west_africa(WLON, WLAT, sc, wa_nf, wa_nc)
        rgba = _field_to_rgba(fld, bin_colors)
        ax.imshow(rgba, extent=[wa_lon[0], wa_lon[1], wa_lat[0], wa_lat[1]], origin="lower", interpolation="nearest", zorder=2.0, aspect="auto")
        ax.imshow(wa_ocean_rgba, extent=[wa_lon[0], wa_lon[1], wa_lat[0], wa_lat[1]], origin="upper", interpolation="bilinear", zorder=3.0, aspect="auto")
        _draw_region_rivers(ax, wa_rivers)
        dx, dy = zip(*wa_dots)
        ax.scatter(dx, dy, s=6.5, c="#1A1A1A", edgecolors="none", zorder=5.0)
        ax.text(
            0.032, 0.048, lbl, transform=ax.transAxes,
            ha="left", va="bottom", fontsize=10.6, color="#1A1A1A", zorder=6.0,
        )

    # Top horizontal bracket directly below top 4 panels
    br_y_top = wa_y0 - 0.008
    fig.lines.append(matplotlib.lines.Line2D([0.003, 0.997], [br_y_top, br_y_top], transform=fig.transFigure, color="#2E2E2E", lw=0.75))
    fig.lines.append(matplotlib.lines.Line2D([0.003, 0.003], [br_y_top, br_y_top + 0.008], transform=fig.transFigure, color="#2E2E2E", lw=0.75))
    fig.lines.append(matplotlib.lines.Line2D([0.997, 0.997], [br_y_top, br_y_top + 0.008], transform=fig.transFigure, color="#2E2E2E", lw=0.75))

    # ------------------------------------------------------------------
    # Lower-middle row: South Asia zoom panels (4 scenarios)
    # ------------------------------------------------------------------
    sa_lon = (60.0, 95.2)
    sa_lat = (5.0, 37.5)
    sa_h = 0.224
    sa_y0 = 0.360
    sa_land_mask, sa_ocean_rgba = _make_land_ocean_masks(
        world, sa_lon[0], sa_lon[1], sa_lat[0], sa_lat[1], 600, 560
    )
    sa_nx, sa_ny = 76, 70
    slon_g = np.linspace(sa_lon[0], sa_lon[1], sa_nx)
    slat_g = np.linspace(sa_lat[0], sa_lat[1], sa_ny)
    SLON, SLAT = np.meshgrid(slon_g, slat_g)
    sa_nc = _make_noise(SLON.shape, seed=31, sigma=2.8)
    sa_nf = _make_noise(SLON.shape, seed=32, sigma=1.15)

    for i, (sc, lbl) in enumerate(zip(scenarios, scen_labels)):
        px = margin_x + i * (panel_w + gap_x)
        ax = fig.add_axes([px, sa_y0, panel_w, sa_h])
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(sa_lon[0], sa_lon[1])
        ax.set_ylim(sa_lat[0], sa_lat[1])
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#2A2A2A")
            sp.set_linewidth(0.75)

        _draw_region_borders(ax, world, sa_lon[0], sa_lon[1], sa_lat[0], sa_lat[1], land_color="#E1E3E2", border_color="#6E7574", lw=0.38)
        fld = _field_south_asia(SLON, SLAT, sc, sa_nf, sa_nc)
        rgba = _field_to_rgba(fld, bin_colors)
        ax.imshow(rgba, extent=[sa_lon[0], sa_lon[1], sa_lat[0], sa_lat[1]], origin="lower", interpolation="nearest", zorder=2.0, aspect="auto")
        ax.imshow(sa_ocean_rgba, extent=[sa_lon[0], sa_lon[1], sa_lat[0], sa_lat[1]], origin="upper", interpolation="bilinear", zorder=3.0, aspect="auto")
        _draw_region_rivers(ax, sa_rivers)
        dx, dy = zip(*sa_dots)
        ax.scatter(dx, dy, s=6.5, c="#1A1A1A", edgecolors="none", zorder=5.0)
        ax.text(
            0.032, 0.034, lbl, transform=ax.transAxes,
            ha="left", va="bottom", fontsize=10.6, color="#1A1A1A", zorder=6.0,
        )

    # Bottom horizontal bracket directly above South Asia 4 panels
    br_y_bot = sa_y0 + sa_h + 0.008
    fig.lines.append(matplotlib.lines.Line2D([0.003, 0.997], [br_y_bot, br_y_bot], transform=fig.transFigure, color="#2E2E2E", lw=0.75))
    fig.lines.append(matplotlib.lines.Line2D([0.003, 0.003], [br_y_bot, br_y_bot - 0.008], transform=fig.transFigure, color="#2E2E2E", lw=0.75))
    fig.lines.append(matplotlib.lines.Line2D([0.997, 0.997], [br_y_bot, br_y_bot - 0.008], transform=fig.transFigure, color="#2E2E2E", lw=0.75))

    # ------------------------------------------------------------------
    # Middle row: World map + Colorbar + Callout cones
    # ------------------------------------------------------------------
    ax_w = fig.add_axes([0.195, 0.598, 0.720, 0.256])
    wa_box_ll = (-20.0, 35.0, -5.0, 27.5)
    sa_box_ll = (59.5, 95.5, 5.0, 37.5)
    box_data = _draw_world_map(ax_w, world, bin_colors, wa_box_ll, sa_box_ll, x_stretch=1.08)

    # Force layout calculation so transData -> transFigure coordinates are exact
    fig.canvas.draw()

    def _d2f(xd, yd):
        disp = ax_w.transData.transform((xd, yd))
        return tuple(fig.transFigure.inverted().transform(disp))

    # West Africa top callout cone
    wx0, wx1, wy0, wy1 = box_data["wa"]
    w_top_mid = _d2f(0.5 * (wx0 + wx1), wy1)
    _draw_callout_cone(
        fig,
        p_top_l=(0.476, br_y_top),
        p_top_r=(0.542, br_y_top),
        p_bot_r=(w_top_mid[0] + 0.002, w_top_mid[1]),
        p_bot_l=(w_top_mid[0] - 0.002, w_top_mid[1]),
        bend=0.45, color="#8A8F8E", alpha=0.72,
    )

    # South Asia bottom callout cone
    sx0, sx1, sy0, sy1 = box_data["sa"]
    s_bot_mid = _d2f(0.5 * (sx0 + sx1), sy0)
    _draw_bottom_cone(
        fig,
        p_top_l=(s_bot_mid[0] - 0.002, s_bot_mid[1]),
        p_top_r=(s_bot_mid[0] + 0.002, s_bot_mid[1]),
        p_bot_r=(0.690, br_y_bot),
        p_bot_l=(0.608, br_y_bot),
        color="#909594", alpha=0.68,
    )

    # Left vertical colorbar
    _draw_colorbar(fig, bin_colors, x0=0.155, w=0.016, y0=0.630, h=0.205)

    # ------------------------------------------------------------------
    # Bottom row: Population exposure curves
    # ------------------------------------------------------------------
    _draw_bottom_curve(fig, line_colors)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
