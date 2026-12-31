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
import matplotlib.patheffects as pe
import matplotlib.path as mpath
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, LogNorm, Normalize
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

# Inlined offline Natural Earth 110m world polygons (176 countries, 0.2 deg quantized)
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

LAT_EDGE = -32.0
_TAN_EDGE = np.tan(np.deg2rad((90.0 + LAT_EDGE) * 0.5))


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


def project_polar(lon_deg: np.ndarray, lat_deg: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """South-polar stereographic projection: 0 deg top, 90E right, 180 bottom, 90W left."""
    r = np.tan(np.deg2rad(np.clip(90.0 + lat_deg, 0.0, 90.0) * 0.5)) / _TAN_EDGE
    ang = np.deg2rad(lon_deg)
    return r * np.sin(ang), r * np.cos(ang)


def inv_polar(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    r = np.hypot(x, y)
    lat = 2.0 * np.rad2deg(np.arctan(r * _TAN_EDGE)) - 90.0
    lon = np.rad2deg(np.arctan2(x, y))
    return lon, lat


def _subdivide_and_jagged(pts: np.ndarray, n_sub: int = 5, amp: float = 0.26, seed: int = 7) -> np.ndarray:
    """Densify coastline vertices and apply deterministic fine coastal roughness."""
    rng = np.random.default_rng(seed)
    closed = np.vstack([pts, pts[0]])
    out = []
    for i in range(len(closed) - 1):
        p0, p1 = closed[i], closed[i + 1]
        # Handle antimeridian wrap smoothly
        dlon = p1[0] - p0[0]
        if dlon > 180.0:
            dlon -= 360.0
        elif dlon < -180.0:
            dlon += 360.0
        dlat = p1[1] - p0[1]
        ts = np.linspace(0.0, 1.0, n_sub, endpoint=False)
        for t in ts:
            lon = p0[0] + t * dlon
            lat = p0[1] + t * dlat
            out.append([lon, lat])
    arr = np.asarray(out, dtype=np.float64)
    # Apply subtle radial/latitudinal wobble in polar plane so roughness is isotropic
    px, py = project_polar(arr[:, 0], arr[:, 1])
    w = np.linspace(0, 2 * np.pi, len(arr), endpoint=False)
    noise = (
        0.45 * np.sin(13 * w + rng.uniform(0, 6.28))
        + 0.30 * np.sin(29 * w + rng.uniform(0, 6.28))
        + 0.16 * np.sin(53 * w + rng.uniform(0, 6.28))
        + 0.09 * np.sin(97 * w + rng.uniform(0, 6.28))
    )
    # Convert amp in deg roughly to projected units (~0.015 per deg)
    dr = noise * amp * 0.015
    ang = np.arctan2(px, py)
    px2 = px + dr * np.sin(ang)
    py2 = py + dr * np.cos(ang)
    return np.column_stack([px2, py2])


def build_antarctica_poly_xy() -> np.ndarray:
    """High-fidelity Antarctic continent coastline in South-polar projected coordinates."""
    pts = np.array([
        # Queen Maud Land (0E -> 40E)
        [0.0, -70.6], [3.5, -70.2], [7.5, -70.0], [11.5, -70.2], [15.5, -69.9],
        [19.5, -70.1], [23.5, -70.5], [27.5, -70.2], [31.5, -69.6], [35.5, -69.2],
        [39.5, -68.9],
        # Enderby Land -> Prydz Bay / Amery Ice Shelf (40E -> 80E)
        [43.5, -67.8], [47.0, -67.0], [50.5, -66.1], [54.5, -66.1], [58.5, -66.8],
        [62.0, -67.4], [65.5, -67.6], [68.2, -68.5], [69.0, -70.3], [70.5, -71.5],
        [72.6, -71.2], [73.6, -69.4], [76.5, -68.7], [79.5, -67.4],
        # Queen Mary / Wilkes / Adelie Land (80E -> 150E)
        [83.0, -66.9], [87.0, -66.5], [91.5, -66.4], [96.0, -66.1], [100.5, -66.3],
        [105.0, -66.5], [109.5, -66.1], [114.0, -66.4], [118.5, -66.7], [123.0, -66.6],
        [127.5, -66.6], [132.0, -66.4], [136.5, -66.2], [140.5, -66.6], [144.5, -66.8],
        [148.5, -67.4],
        # Oates Land -> Victoria Land -> West Ross Sea (150E -> 165E)
        [153.0, -68.2], [157.5, -69.0], [161.5, -69.9], [165.5, -70.7], [169.5, -71.0],
        [171.2, -71.8], [170.0, -73.4], [167.2, -74.8], [164.6, -76.0], [163.8, -77.3],
        [165.5, -77.8],
        # Ross Ice Shelf front (166E -> 156W)
        [170.5, -77.8], [175.0, -78.1], [179.5, -78.4], [-175.5, -78.6], [-170.0, -78.5],
        [-164.5, -78.2], [-159.5, -77.7], [-156.0, -77.0],
        # Marie Byrd Land & Amundsen Sea (155W -> 100W)
        [-152.0, -76.4], [-147.0, -75.9], [-141.5, -75.3], [-136.0, -74.7], [-130.5, -74.3],
        [-125.0, -74.0], [-119.5, -74.2], [-114.5, -74.4], [-110.0, -74.7], [-105.5, -74.9],
        [-102.0, -74.6], [-100.8, -73.0], [-98.0, -72.4], [-94.0, -72.7], [-90.5, -73.3],
        [-86.5, -73.3], [-82.5, -73.2], [-78.5, -73.4], [-74.5, -73.1], [-71.5, -72.5],
        # Antarctic Peninsula west coast sweeping NE (70W -> 56.5W)
        [-69.2, -71.3], [-68.0, -69.9], [-66.8, -68.5], [-65.2, -67.2], [-63.6, -65.9],
        [-61.8, -64.8], [-60.0, -63.9], [-58.2, -63.3], [-56.6, -63.2], [-55.8, -63.5],
        [-57.0, -64.3], [-58.4, -64.9], [-60.1, -65.5], [-61.8, -66.3], [-63.0, -67.4],
        [-63.7, -68.8], [-63.0, -70.3], [-61.7, -71.6], [-60.8, -73.0], [-61.2, -74.5],
        # Ronne-Filchner Ice Shelf / deep Weddell Sea bay (60W -> 0)
        [-59.5, -76.0], [-55.0, -77.1], [-49.5, -77.6], [-44.0, -78.1], [-39.0, -77.9],
        [-35.0, -77.7], [-31.0, -76.9], [-27.5, -75.8], [-24.0, -74.5], [-20.0, -73.4],
        [-16.0, -72.4], [-12.0, -71.7], [-8.0, -71.2], [-4.0, -70.9],
    ], dtype=np.float64)
    return _subdivide_and_jagged(pts, n_sub=4, amp=0.45, seed=19)


def build_extra_islands_xy() -> list[np.ndarray]:
    """Small sub-Antarctic islands (Alexander I., South Shetland, South Orkney, Kerguelen)."""
    islands = [
        np.array([[-72.2, -69.2], [-70.2, -68.9], [-69.6, -70.5], [-70.5, -72.0], [-72.0, -71.5]]),
        np.array([[68.8, -48.9], [70.4, -49.1], [70.1, -49.8], [68.9, -49.6]]),
        np.array([[-61.0, -62.5], [-58.0, -62.0], [-58.5, -62.3], [-61.2, -62.8]]),
        np.array([[-46.5, -60.5], [-44.5, -60.7], [-44.8, -60.9], [-46.7, -60.7]]),
        np.array([[-37.8, -54.0], [-36.0, -54.5], [-36.3, -54.8], [-38.1, -54.3]]),
    ]
    return [_subdivide_and_jagged(p, n_sub=2, amp=0.14, seed=41 + i) for i, p in enumerate(islands)]


def make_smooth_fbm(X: np.ndarray, Y: np.ndarray, seed: int = 101, sigma_px: float = 10.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n1 = gaussian_filter(rng.standard_normal(X.shape), sigma=sigma_px)
    n2 = gaussian_filter(rng.standard_normal(X.shape), sigma=sigma_px * 0.45)
    n3 = gaussian_filter(rng.standard_normal(X.shape), sigma=sigma_px * 0.2)
    f = 0.55 * n1 / (n1.std() + 1e-9) + 0.30 * n2 / (n2.std() + 1e-9) + 0.15 * n3 / (n3.std() + 1e-9)
    return f / (f.std() + 1e-9)


def compute_no3_field(lon: np.ndarray, lat: np.ndarray, X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """Synthetic Southern Ocean surface NO3 field (0-30 uM) matching polar front asymmetry."""
    lr = np.deg2rad(lon)
    # Polar front shifts slightly north in Atlantic/Indian (0-60E), south in Pacific (150W-170E)
    pf_lat = (
        -52.0
        + 4.5 * np.cos(lr - np.deg2rad(22.0))
        - 3.2 * np.cos(lr - np.deg2rad(-155.0))
        + 1.8 * np.sin(2.0 * lr + 0.5)
        + 1.2 * np.cos(3.0 * lr - 0.8)
    )
    # Steeper transition across the Antarctic Polar Front / Subantarctic Front
    base = 30.0 / (1.0 + np.exp((lat - pf_lat) / 5.2))
    # Enhance high NO3 inside the Antarctic Divergence & Weddell/Ross gyres
    gyre = 4.2 * np.exp(-((lat + 67.0) / 8.0) ** 2) * (0.75 + 0.25 * np.cos(lr + 0.4))
    # Patagonian shelf / Malvinas current plume extending northeastward along South America
    d_malv = ((lon + 60.0) / 14.0) ** 2 + ((lat + 49.0) / 8.0) ** 2
    malv = 7.0 * np.exp(-d_malv)
    # Ross Sea & Amundsen slightly higher near coast
    d_ross = ((lon + 175.0) / 28.0) ** 2 + ((lat + 72.0) / 6.5) ** 2
    # East Indian/Australia low-latitude drop
    ind_dip = -2.2 * np.exp(-((lon - 125.0) / 38.0) ** 2 - ((lat + 43.0) / 9.0) ** 2)
    # Mesoscale eddy wobble
    eddy = 1.65 * make_smooth_fbm(X, Y, seed=23, sigma_px=11.0)
    fine = 0.75 * make_smooth_fbm(X, Y, seed=57, sigma_px=4.2)
    field = base + gyre + malv + 2.0 * np.exp(-d_ross) + ind_dip + eddy + fine
    return np.clip(field, 0.2, 30.0)


def compute_sea_ice_lat(lon_deg: np.ndarray) -> np.ndarray:
    """Approximate winter sea-ice zone outer edge latitude (deg S)."""
    lr = np.deg2rad(lon_deg)
    return (
        -61.6
        + 4.9 * np.cos(lr - np.deg2rad(-4.0))       # Weddell/Atlantic tongue reaches ~56.7S
        - 2.4 * np.cos(lr - np.deg2rad(118.0))      # narrower off East Antarctica ~64.0S
        - 2.0 * np.cos(lr - np.deg2rad(-135.0))     # Amundsen/Bellingshausen
        + 1.6 * np.sin(2.0 * lr + 0.5)
        + 0.9 * np.cos(4.0 * lr - 0.3)
        + 0.55 * np.sin(7.0 * lr + 1.1)
    )


def compute_fe_boundary_lat(lon_deg: np.ndarray) -> np.ndarray:
    """Outer dotted boundary separating Fe-limited (south) and NO3-limited (north) regimes."""
    lr = np.deg2rad(lon_deg)
    return (
        -49.2
        + 5.0 * np.cos(lr - np.deg2rad(12.0))       # sits ~44S in Atlantic (leaves blue band outside!)
        - 3.8 * np.cos(lr - np.deg2rad(-165.0))     # dips to ~53S near S Pacific / NZ
        + 2.2 * np.cos(2.0 * lr - 1.1)
        + 1.5 * np.sin(3.0 * lr + 0.5)
        + 0.85 * np.cos(6.0 * lr - 0.8)
    )


def compute_dust_field(lon: np.ndarray, lat: np.ndarray, X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """Synthetic Southern Ocean dust deposition flux (mg m^-2 d^-1), log-distributed 0.1-20."""
    def _dlon(a: np.ndarray, b: float) -> np.ndarray:
        return (a - b + 180.0) % 360.0 - 180.0

    # Gentle base meridional gradient so outer rim stays warm apricot/salmon away from major plumes
    log_d = -0.96 + 0.0255 * np.clip(lat + 67.0, 0.0, 40.0)
    # 1. Patagonia / South America outflow jet (dominant crimson-plum plume into SW Atlantic)
    p1 = 1.18 * np.exp(-(_dlon(lon, -50.0) / 24.0) ** 2 - ((lat + 39.5) / 8.5) ** 2)
    p1_tail = 0.68 * np.exp(-(_dlon(lon, -20.0) / 28.0) ** 2 - ((lat + 41.0) / 9.2) ** 2)
    p1_south = 0.34 * np.exp(-(_dlon(lon, -38.0) / 30.0) ** 2 - ((lat + 50.0) / 7.5) ** 2)
    # 2. Southern Africa dust plume extending eastward across top-right rim
    p2 = 0.56 * np.exp(-(_dlon(lon, 28.0) / 22.0) ** 2 - ((lat + 34.5) / 6.2) ** 2)
    # 3. Australian outflow sweeping SE across the Tasman Sea toward New Zealand
    p3 = 1.24 * np.exp(-(_dlon(lon, 142.0) / 22.0) ** 2 - ((lat + 36.5) / 8.0) ** 2)
    p3_tail = 0.88 * np.exp(-(_dlon(lon, 166.0) / 18.0) ** 2 - ((lat + 44.5) / 8.8) ** 2)
    p3_far = 0.42 * np.exp(-(_dlon(lon, 178.0) / 16.0) ** 2 - ((lat + 50.0) / 7.5) ** 2)
    # 4. Indian sector stays moderate warm orange-coral (suppress excess plum around 65E-115E)
    ind_mod = -0.22 * np.exp(-(_dlon(lon, 88.0) / 28.0) ** 2 - ((lat + 36.0) / 9.0) ** 2)
    # 5. Broad clean cream-yellow Pacific / Ross / Amundsen basin (matches reference b!)
    clean = -0.44 * np.exp(-(_dlon(lon, -132.0) / 56.0) ** 2 - ((lat + 64.0) / 14.0) ** 2)
    clean_pac = -0.24 * np.exp(-(_dlon(lon, -118.0) / 42.0) ** 2 - ((lat + 44.0) / 11.0) ** 2)
    # 6. Subtle East Antarctica coastal minimum
    coast_min = -0.18 * np.exp(-((lat + 71.0) / 8.0) ** 2)
    # 7. Smooth synoptic atmospheric waves
    wave = 0.08 * make_smooth_fbm(X, Y, seed=71, sigma_px=12.0) + 0.03 * make_smooth_fbm(X, Y, seed=93, sigma_px=5.0)

    val = np.power(10.0, log_d + p1 + p1_tail + p1_south + p2 + p3 + p3_tail + p3_far + ind_mod + clean + clean_pac + coast_min + wave)
    return np.clip(val, 0.095, 20.5)


def _get_cmaps() -> tuple[mcolors.Colormap, mcolors.Colormap]:
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return cm, cm

    if pal_env or custom_env:
        cols = get_palette("auto")
        if len(cols) >= 4:
            cm_a = LinearSegmentedColormap.from_list("custom_no3", cols[:min(6, len(cols))])
            cm_b = LinearSegmentedColormap.from_list("custom_dust", cols[::-1][:min(6, len(cols))])
        else:
            cm_a = LinearSegmentedColormap.from_list("custom_no3", [cols[0], "#F5F5F0", cols[-1]])
            cm_b = LinearSegmentedColormap.from_list("custom_dust", [cols[-1], "#FFFFFF", cols[0]])
        return cm_a, cm_b

    # Exact reference colormaps
    cm_no3 = LinearSegmentedColormap.from_list(
        "ref_no3",
        [
            (0.00, "#2E2564"),
            (0.14, "#293F80"),
            (0.28, "#255794"),
            (0.42, "#1E7890"),
            (0.56, "#2D9A76"),
            (0.70, "#5EB45D"),
            (0.84, "#A0CE64"),
            (0.94, "#DCE592"),
            (1.00, "#F5F0B5"),
        ],
    )
    cm_dust = LinearSegmentedColormap.from_list(
        "ref_dust",
        [
            (0.00, "#FDF6CD"),
            (0.15, "#F9DFA8"),
            (0.30, "#F4B47B"),
            (0.45, "#EA8D67"),
            (0.60, "#D9605A"),
            (0.75, "#B33B62"),
            (0.88, "#88295E"),
            (1.00, "#5A1C4C"),
        ],
    )
    return cm_no3, cm_dust


def _draw_land(
    ax: plt.Axes,
    world: dict[str, list[np.ndarray]],
    ant_xy: np.ndarray,
    extra_islands: list[np.ndarray],
    clip_patch: mpatches.Circle,
    facecolor: str,
    edgecolor: str,
    lw: float = 0.65,
    zorder: int = 8,
) -> None:
    # Draw Antarctica first
    p_ant = mpatches.Polygon(ant_xy, closed=True, facecolor=facecolor, edgecolor=edgecolor, linewidth=lw, zorder=zorder)
    p_ant.set_clip_path(clip_patch)
    ax.add_patch(p_ant)

    # Extra small sub-Antarctic islands
    for isl in extra_islands:
        p = mpatches.Polygon(isl, closed=True, facecolor=facecolor, edgecolor=edgecolor, linewidth=lw * 0.8, zorder=zorder)
        p.set_clip_path(clip_patch)
        ax.add_patch(p)

    # World continents from inlined Natural Earth 110m (South America, Africa, Australia, NZ, etc.)
    for code, polys in world.items():
        if code == "ATA":
            continue
        for ring in polys:
            if np.all(ring[:, 1] > LAT_EDGE + 5.0):
                continue
            px, py = project_polar(ring[:, 0], ring[:, 1])
            if np.min(np.hypot(px, py)) > 1.15:
                continue
            p = mpatches.Polygon(
                np.column_stack([px, py]),
                closed=True,
                facecolor=facecolor,
                edgecolor=edgecolor,
                linewidth=lw,
                zorder=zorder,
            )
            p.set_clip_path(clip_patch)
            ax.add_patch(p)


def _draw_lon_labels(ax: plt.Axes, r_tick: float = 1.0, r_label: float = 1.045) -> None:
    lons = [0, 30, 60, 90, 120, 150, 180, -150, -120, -90, -60, -30]
    labels = [
        "0°", "30° E", "60° E", "90° E", "120° E", "150° E",
        "180°", "150° W", "120° W", "90° W", "60° W", "30° W",
    ]
    for lon_d, lab in zip(lons, labels):
        ang = np.deg2rad(lon_d)
        # Small outer tick
        x0, y0 = r_tick * np.sin(ang), r_tick * np.cos(ang)
        x1, y1 = (r_tick + 0.015) * np.sin(ang), (r_tick + 0.015) * np.cos(ang)
        ax.plot([x0, x1], [y0, y1], color="#1A1A1A", lw=0.6, clip_on=False, zorder=15)

        xl, yl = r_label * np.sin(ang), r_label * np.cos(ang)
        # Slight radial rotation matching Nature polar maps
        if lon_d == 0:
            rot, ha, va = 0, "center", "bottom"
        elif lon_d == 180:
            rot, ha, va = 0, "center", "top"
        elif 0 < lon_d < 180:
            rot = 90 - lon_d
            ha, va = "left", "center"
        else:
            rot = -90 - lon_d
            ha, va = "right", "center"
        # Better match reference: label tangentially around the circle
        if lon_d in (0, 180):
            rot = 0
            ha = "center"
            va = "bottom" if lon_d == 0 else "top"
            xl, yl = (1.028 if lon_d == 0 else 1.032) * np.sin(ang), (1.028 if lon_d == 0 else 1.032) * np.cos(ang)
        elif lon_d in (90, -90):
            rot = -90 if lon_d == 90 else 90
            ha, va = "center", "center"
            xl, yl = 1.062 * np.sin(ang), 1.062 * np.cos(ang)
        elif 0 < lon_d < 90:
            rot = -lon_d
            ha, va = "center", "center"
            xl, yl = 1.062 * np.sin(ang), 1.062 * np.cos(ang)
        elif 90 < lon_d < 180:
            rot = 180 - lon_d
            ha, va = "center", "center"
            xl, yl = 1.065 * np.sin(ang), 1.065 * np.cos(ang)
        elif -90 < lon_d < 0:
            rot = -lon_d
            ha, va = "center", "center"
            xl, yl = 1.062 * np.sin(ang), 1.062 * np.cos(ang)
        else:  # -180 < lon_d < -90
            rot = -180 - lon_d
            ha, va = "center", "center"
            xl, yl = 1.065 * np.sin(ang), 1.065 * np.cos(ang)

        ax.text(
            xl, yl, lab,
            fontsize=9.2, color="#181818",
            ha=ha, va=va, rotation=rot, rotation_mode="anchor",
            clip_on=False, zorder=16,
        )


def _generate_tracks_dots(
    no3_grid: np.ndarray,
    gx: np.ndarray,
    gy: np.ndarray,
    ice_lat_fn,
    clip_radius: float = 0.995,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate authentic dense winding cruise/isobath stippling dots in 3 regimes."""
    rng = np.random.default_rng(202504)
    gray_out, blk_mid, pale_ice = [], [], []

    # 1. Pale-gray winding tracks inside the sea ice zone
    for _ in range(180):
        lon0 = rng.uniform(-180, 180)
        ice_e = ice_lat_fn(np.array([lon0]))[0]
        lat0 = rng.uniform(-76.5, ice_e - 0.3)
        n_steps = rng.integers(32, 85)
        dlon_dir = rng.choice([-1.0, 1.0]) * rng.uniform(0.28, 0.90)
        dlat_dir = rng.uniform(-0.22, 0.22)
        lon_c, lat_c = lon0, lat0
        for _s in range(n_steps):
            lon_c += dlon_dir + rng.normal(0, 0.45)
            lat_c += dlat_dir + rng.normal(0, 0.22)
            ice_lim = ice_lat_fn(np.array([lon_c]))[0]
            if lat_c > ice_lim + 0.6 or lat_c < -77.8:
                break
            x, y = project_polar(np.array([lon_c]), np.array([lat_c]))
            pale_ice.append([x[0], y[0]])

    # 2. Dense crisp black dots/tracks across the high-NO3 ice-free Southern Ocean band
    for _ in range(520):
        lon0 = rng.uniform(-180, 180)
        ice_e = ice_lat_fn(np.array([lon0]))[0]
        lat0 = rng.uniform(ice_e - 0.8, min(-46.5, ice_e + 14.5))
        n_steps = rng.integers(25, 78)
        dlon_dir = rng.choice([-1.0, 1.0]) * rng.uniform(0.22, 0.85)
        dlat_dir = rng.uniform(-0.22, 0.22)
        lon_c, lat_c = lon0, lat0
        for _s in range(n_steps):
            lon_c += dlon_dir + rng.normal(0, 0.46)
            lat_c += dlat_dir + rng.normal(0, 0.21)
            ice_lim = ice_lat_fn(np.array([lon_c]))[0]
            if lat_c < ice_lim - 1.2 or lat_c > -44.5:
                break
            if lat_c > ice_lim + 15.5 and rng.random() < 0.30:
                break
            x, y = project_polar(np.array([lon_c]), np.array([lat_c]))
            if np.hypot(x[0], y[0]) < clip_radius:
                blk_mid.append([x[0], y[0]])

    # 3. Medium-gray tracks farther north (blue/indigo outer band, shelf edges & fracture zones)
    for _ in range(320):
        lon0 = rng.uniform(-180, 180)
        lat0 = rng.uniform(-54.5, -33.0)
        if not ((-45 < lon0 < 80) or (152 < lon0 <= 180) or (-180 <= lon0 < -110)):
            if rng.random() < 0.40:
                continue
        n_steps = rng.integers(24, 68)
        dlon_dir = rng.choice([-1.0, 1.0]) * rng.uniform(0.24, 0.78)
        dlat_dir = rng.uniform(-0.20, 0.20)
        lon_c, lat_c = lon0, lat0
        for _s in range(n_steps):
            lon_c += dlon_dir + rng.normal(0, 0.40)
            lat_c += dlat_dir + rng.normal(0, 0.19)
            if lat_c > LAT_EDGE - 0.4 or lat_c < -56.5:
                break
            x, y = project_polar(np.array([lon_c]), np.array([lat_c]))
            if np.hypot(x[0], y[0]) < clip_radius:
                gray_out.append([x[0], y[0]])

    return (
        np.asarray(gray_out, dtype=np.float64),
        np.asarray(blk_mid, dtype=np.float64),
        np.asarray(pale_ice, dtype=np.float64),
    )


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact figure aspect ratio matching 2090x1166 (AR = 1.79245)
    fig_w, fig_h = 10.45, 5.83
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")

    # Invisible full-figure anchor axis to lock exact aspect ratio under bbox_inches="tight"
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0, 1)
    ax_bg.axis("off")
    ax_bg.plot([0.001, 0.999], [0.001, 0.999], color="#FFFFFF", alpha=0.01, lw=0.1)

    # Compute exact circular axes boxes in figure coordinates
    # Reference circle vertical span ~0.8096 of height (center y=0.5557, radius=0.4048)
    r_fig_h = 0.4048
    r_fig_w = r_fig_h * (fig_h / fig_w)
    cy = 0.552
    cx_l = 0.248
    cx_r = 0.746

    ax_a = fig.add_axes([cx_l - r_fig_w, cy - r_fig_h, 2 * r_fig_w, 2 * r_fig_h], frameon=False)
    ax_b = fig.add_axes([cx_r - r_fig_w, cy - r_fig_h, 2 * r_fig_w, 2 * r_fig_h], frameon=False)
    for ax in (ax_a, ax_b):
        ax.set_xlim(-1.0, 1.0)
        ax.set_ylim(-1.0, 1.0)
        ax.set_aspect("equal", adjustable="box")
        ax.axis("off")

    # Load offline Natural Earth polygons + Antarctica + islands
    world = load_world_lonlat()
    ant_xy = build_antarctica_poly_xy()
    extra_islands = build_extra_islands_xy()

    # Build dense polar grid
    n_grid = 360
    gx_1d = np.linspace(-1.01, 1.01, n_grid)
    gy_1d = np.linspace(-1.01, 1.01, n_grid)
    GX, GY = np.meshgrid(gx_1d, gy_1d)
    GR = np.hypot(GX, GY)
    LON, LAT = inv_polar(GX, GY)

    no3 = compute_no3_field(LON, LAT, GX, GY)
    dust = compute_dust_field(LON, LAT, GX, GY)
    no3 = np.where(GR <= 1.015, no3, np.nan)
    dust = np.where(GR <= 1.015, dust, np.nan)

    cm_no3, cm_dust = _get_cmaps()

    # ==================== PANEL A: Surface NO3 ====================
    clip_a = mpatches.Circle((0, 0), radius=1.0, transform=ax_a.transData)
    im_a = ax_a.pcolormesh(
        GX, GY, no3,
        cmap=cm_no3, vmin=0.0, vmax=30.0,
        shading="gouraud", rasterized=True, zorder=1,
    )
    im_a.set_clip_path(clip_a)

    # Sea-ice zone semi-transparent white veil + thin border
    lon_ring = np.linspace(-180.0, 180.0, 720, endpoint=False)
    ice_lat = compute_sea_ice_lat(lon_ring)
    ix, iy = project_polar(lon_ring, ice_lat)
    ice_poly = mpatches.Polygon(
        np.column_stack([ix, iy]), closed=True,
        facecolor=(0.97, 0.97, 0.90, 0.44), edgecolor="#FFFFFF",
        linewidth=1.35, zorder=3,
    )
    ice_poly.set_clip_path(clip_a)
    ax_a.add_patch(ice_poly)

    # Inner sea-ice shelf contour (organic wiggly white solid line near Antarctica)
    lr_in = np.deg2rad(lon_ring)
    inner_ice_lat = (
        ice_lat - 6.6
        + 1.6 * np.sin(3.0 * lr_in + 0.4)
        + 1.1 * np.cos(5.0 * lr_in - 0.8)
        + 0.7 * np.sin(9.0 * lr_in + 1.3)
    )
    iix, iiy = project_polar(lon_ring, np.clip(inner_ice_lat, -77.2, -60.0))
    ax_a.plot(iix, iiy, color="#FFFFFF", lw=1.25, alpha=0.88, zorder=4, clip_path=clip_a)

    # Dense cruise/isobath stippling dots
    gray_dots, blk_dots, pale_dots = _generate_tracks_dots(no3, GX, GY, compute_sea_ice_lat)
    if len(pale_dots):
        ax_a.scatter(pale_dots[:, 0], pale_dots[:, 1], s=1.45, c="#C4C8BE", marker=".", linewidths=0, alpha=0.88, zorder=5, clip_path=clip_a)
    if len(gray_dots):
        ax_a.scatter(gray_dots[:, 0], gray_dots[:, 1], s=1.45, c="#858B92", marker=".", linewidths=0, alpha=0.80, zorder=5, clip_path=clip_a)
    if len(blk_dots):
        ax_a.scatter(blk_dots[:, 0], blk_dots[:, 1], s=1.65, c="#0B0E11", marker=".", linewidths=0, alpha=0.92, zorder=6, clip_path=clip_a)

    # Solid white continental shelf contours (Patagonia, NZ/Campbell, Kerguelen, Antarctic Peninsula/Weddell)
    shelf_polys = [
        # Patagonia / South America shelf loop
        np.array([[-68.5, -56.5], [-66.0, -56.8], [-62.5, -56.2], [-58.0, -54.8], [-56.0, -52.5], [-58.5, -50.2], [-61.5, -47.2], [-63.0, -43.0], [-62.0, -39.0]]),
        # Campbell Plateau / New Zealand shelf
        np.array([[166.0, -47.5], [168.5, -51.5], [172.0, -53.2], [176.0, -51.5], [179.0, -48.5], [179.5, -45.5], [177.0, -43.0]]),
        # South Atlantic / Indian small plateau contours
        np.array([[37.0, -47.0], [41.5, -47.2], [43.0, -45.5], [40.0, -44.2], [36.5, -45.2]]),
        np.array([[66.5, -48.0], [71.5, -48.3], [73.0, -50.8], [69.0, -52.2], [65.5, -50.2]]),
        np.array([[74.0, -56.5], [77.5, -57.2], [78.8, -58.8], [75.2, -59.5], [73.2, -57.8]]),
        np.array([[93.0, -48.0], [95.8, -48.2], [96.2, -49.8], [93.5, -50.0]]),
    ]
    for i, sp in enumerate(shelf_polys):
        sx, sy = project_polar(sp[:, 0], sp[:, 1])
        is_closed = i >= 2
        if is_closed:
            sx = np.append(sx, sx[0])
            sy = np.append(sy, sy[0])
        ax_a.plot(sx, sy, color="#FFFFFF", lw=1.35, solid_capstyle="round", zorder=7, clip_path=clip_a)

    # Outer dotted white boundary (Fe-limited vs NO3-limited transition)
    fe_lat = compute_fe_boundary_lat(lon_ring)
    fx, fy = project_polar(lon_ring, fe_lat)
    fx_c = np.append(fx, fx[0])
    fy_c = np.append(fy, fy[0])
    ax_a.plot(fx_c, fy_c, color="#FFFFFF", lw=1.8, ls=(0, (1.4, 1.8)), zorder=7, clip_path=clip_a)

    # Extra small dotted pocket near 15E, 36S
    pk_lon = np.array([6.0, 12.0, 16.5, 13.0, 7.5, 6.0])
    pk_lat = np.array([-39.0, -37.5, -39.5, -41.5, -41.2, -39.0])
    pkx, pky = project_polar(pk_lon, pk_lat)
    ax_a.plot(pkx, pky, color="#FFFFFF", lw=1.3, ls=(0, (1.2, 1.4)), zorder=7, clip_path=clip_a)

    # Solid white landmass (black interior + thin crisp border)
    _draw_land(ax_a, world, ant_xy, extra_islands, clip_a, facecolor="#050608", edgecolor="#C9CDD0", lw=0.65, zorder=9)

    # Panel A circular outer border + longitude ticks
    border_a = mpatches.Circle((0, 0), radius=1.0, facecolor="none", edgecolor="#1A1A1A", linewidth=0.95, zorder=14)
    ax_a.add_patch(border_a)
    _draw_lon_labels(ax_a)

    # Chinese-localized annotations on panel A
    halo_dark = [pe.withStroke(linewidth=2.0, foreground="#1A2648", alpha=0.72)]
    halo_light = [pe.withStroke(linewidth=2.2, foreground="#F3F3E4", alpha=0.65)]
    # 1. Continental shelf -> 大陆架 (upper-left near South America)
    ax_a.annotate(
        "大陆架",
        xy=(-0.67, 0.36), xytext=(-0.56, 0.72),
        color="#FFFFFF", fontsize=9.8, fontweight="bold", ha="center", va="center",
        path_effects=halo_dark,
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.55,head_width=0.32",
            color="#FFFFFF", lw=1.35, connectionstyle="arc3,rad=0.22",
        ),
        zorder=15,
    )
    # 2. Sea ice zone -> 海冰区 (inside top of light sea-ice zone)
    ax_a.text(
        -0.08, 0.455, "海冰区",
        color="#1A1E22", fontsize=11.0, fontweight="bold", ha="center", va="center",
        rotation=12, path_effects=halo_light, zorder=15,
    )
    # 3. Fe-limited / NO3-limited across dotted line at ~134W (clear dark-blue backdrop, generous spacing)
    ang_fe = np.deg2rad(-134.0)
    b_lat = compute_fe_boundary_lat(np.array([-134.0]))[0]
    bx, by = project_polar(np.array([-134.0]), np.array([b_lat]))
    ux, uy = np.sin(ang_fe), np.cos(ang_fe)
    tx, ty = -uy, ux  # tangential direction (down-right / up-left)
    # Poleward arrow (Fe-limited, pointing NE)
    ax_a.annotate(
        "", xy=(bx[0] - 0.16 * ux, by[0] - 0.16 * uy), xytext=(bx[0], by[0]),
        arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.28", color="#FFFFFF", lw=1.35),
        zorder=15,
    )
    # Equatorward arrow (NO3-limited, pointing SW)
    ax_a.annotate(
        "", xy=(bx[0] + 0.16 * ux, by[0] + 0.16 * uy), xytext=(bx[0], by[0]),
        arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.28", color="#FFFFFF", lw=1.35),
        zorder=15,
    )
    ax_a.text(
        bx[0] - 0.11 * ux + 0.11 * tx, by[0] - 0.11 * uy + 0.11 * ty, "铁受限区",
        color="#FFFFFF", fontsize=8.8, fontweight="bold", ha="center", va="center",
        rotation=-44, path_effects=halo_dark, zorder=16,
    )
    ax_a.text(
        bx[0] + 0.12 * ux + 0.11 * tx, by[0] + 0.12 * uy + 0.11 * ty, "NO$_3$受限区",
        color="#FFFFFF", fontsize=8.8, fontweight="bold", ha="center", va="center",
        rotation=-44, path_effects=halo_dark, zorder=16,
    )

    # ==================== PANEL B: Dust Deposition Flux ====================
    clip_b = mpatches.Circle((0, 0), radius=1.0, transform=ax_b.transData)
    levels_dust = np.geomspace(0.1, 20.0, 17)
    cf_b = ax_b.contourf(
        GX, GY, np.clip(dust, 0.1001, 19.99),
        levels=levels_dust, cmap=cm_dust, norm=LogNorm(vmin=0.1, vmax=20.0),
        extend="both", zorder=1,
    )
    for coll in getattr(cf_b, "collections", []):
        coll.set_clip_path(clip_b)
    # Ensure clipping works on matplotlib >= 3.8 QuadContourSet too
    try:
        cf_b.set_clip_path(clip_b)
    except Exception:
        pass

    # Subtle radial longitude lines every 30 deg & latitude circles at 70S and 50S
    for lon_d in range(0, 360, 30):
        ang = np.deg2rad(lon_d)
        ax_b.plot([0.0, np.sin(ang)], [0.0, np.cos(ang)], color="#8E8D8A", lw=0.45, alpha=0.50, zorder=4, clip_path=clip_b)
    theta_c = np.linspace(0, 2 * np.pi, 360)
    for lat_c in (-70.0, -50.0):
        rc = np.tan(np.deg2rad((90.0 + lat_c) * 0.5)) / _TAN_EDGE
        ax_b.plot(rc * np.sin(theta_c), rc * np.cos(theta_c), color="#7D7D7A", lw=0.50, alpha=0.55, zorder=4, clip_path=clip_b)
        # Small horizontal tick & label slightly left of 180 deg meridian (matching reference)
        ax_b.plot([-0.015, 0.0], [-rc, -rc], color="#181818", lw=0.75, zorder=12)
        ax_b.text(-0.032, -rc, f"{abs(int(lat_c))}° S", fontsize=8.8, color="#181818", ha="right", va="center", zorder=13)

    # Landmasses on panel B (charcoal gray #222325 matching reference)
    _draw_land(ax_b, world, ant_xy, extra_islands, clip_b, facecolor="#222325", edgecolor="#B4B8BC", lw=0.65, zorder=9)

    # Panel B outer border + longitude labels
    border_b = mpatches.Circle((0, 0), radius=1.0, facecolor="none", edgecolor="#1A1A1A", linewidth=0.95, zorder=14)
    ax_b.add_patch(border_b)
    _draw_lon_labels(ax_b)

    # ==================== PANEL LABELS (a, b) ====================
    fig.text(0.014, 0.968, "a", fontsize=14.5, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.512, 0.968, "b", fontsize=14.5, fontweight="bold", color="#111111", ha="left", va="top")

    # ==================== COLORBARS ====================
    cb_w = 0.344
    cb_h = 0.021
    cb_y = 0.044

    # Colorbar A
    cax_a = fig.add_axes([cx_l - cb_w / 2.0, cb_y, cb_w, cb_h])
    sm_a = plt.cm.ScalarMappable(cmap=cm_no3, norm=Normalize(vmin=0.0, vmax=30.0))
    sm_a.set_array([])
    cb_a = fig.colorbar(sm_a, cax=cax_a, orientation="horizontal")
    cb_a.set_ticks([0, 10, 20, 30])
    cb_a.set_ticklabels(["0", "10", "20", "30"])
    cb_a.ax.tick_params(labelsize=9.4, length=3.0, width=0.6, pad=3.5, color="#333333")
    cb_a.outline.set_linewidth(0.55)
    cb_a.outline.set_edgecolor("#444444")
    cax_a.set_title("表层 NO$_3$ 浓度 (μM)", fontsize=10.2, pad=7.5, color="#1A1A1A")

    # Colorbar B (log-scaled dust flux)
    cax_b = fig.add_axes([cx_r - cb_w / 2.0, cb_y, cb_w, cb_h])
    sm_b = plt.cm.ScalarMappable(cmap=cm_dust, norm=LogNorm(vmin=0.1, vmax=20.0))
    sm_b.set_array([])
    cb_b = fig.colorbar(sm_b, cax=cax_b, orientation="horizontal")
    ticks_b = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20]
    cb_b.set_ticks(ticks_b)
    cb_b.set_ticklabels(["0.1", "0.2", "0.5", "1", "2", "5", "10", "20"])
    cb_b.ax.minorticks_off()
    cb_b.ax.tick_params(labelsize=9.4, length=3.0, width=0.6, pad=3.5, color="#333333")
    cb_b.outline.set_linewidth(0.55)
    cb_b.outline.set_edgecolor("#444444")
    cax_b.set_title("沙尘沉降通量 (mg m$^{-2}$ d$^{-1}$)", fontsize=10.2, pad=7.5, color="#1A1A1A")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
