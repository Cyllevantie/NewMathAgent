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
import matplotlib.path as mpath
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PatchCollection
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

# Inline offline Natural Earth 110m world polygons (176 ISO-3 countries, 0.2 deg quantized)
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


def _chaikin(poly: np.ndarray, iters: int = 2) -> np.ndarray:
    pts = poly.copy()
    closed = np.allclose(pts[0], pts[-1])
    if closed:
        pts = pts[:-1]
    for _ in range(iters):
        new_pts = []
        n = len(pts)
        for i in range(n):
            p0 = pts[i]
            p1 = pts[(i + 1) % n]
            new_pts.append(0.75 * p0 + 0.25 * p1)
            new_pts.append(0.25 * p0 + 0.75 * p1)
        pts = np.asarray(new_pts)
    return np.vstack([pts, pts[0]])


def _subdivide_detail(poly: np.ndarray, seed: int = 7, amp: float = 0.025) -> np.ndarray:
    rng = np.random.default_rng(seed)
    pts = _chaikin(poly, iters=2)[:-1]
    n = len(pts)
    out = []
    for i in range(n):
        p0 = pts[i]
        p1 = pts[(i + 1) % n]
        out.append(p0)
        d = p1 - p0
        seg_len = float(np.hypot(d[0], d[1]))
        if seg_len > 0.05:
            normal = np.array([-d[1], d[0]]) / seg_len
            for t in (0.33, 0.67):
                jitter = rng.uniform(-1.0, 1.0) * min(amp, seg_len * 0.16)
                out.append(p0 + t * d + jitter * normal)
    arr = np.asarray(out)
    return np.vstack([arr, arr[0]])


def _build_europe_dem(lon_grid: np.ndarray, lat_grid: np.ndarray) -> np.ndarray:
    """Analytical multi-ridge topographic field (grayscale) mimicking Alpine relief."""
    rng = np.random.default_rng(42)
    z = np.zeros_like(lon_grid, dtype=np.float64)

    # Major ridges: (lon0, lat0, sx, sy, angle_deg, height)
    ridges = [
        # Main Alpine arc
        (7.4, 46.1, 1.5, 0.62, 22, 0.88),
        (9.2, 46.5, 1.9, 0.68, 12, 0.96),
        (11.6, 46.9, 1.8, 0.65, 8, 0.82),
        (13.8, 47.2, 1.5, 0.55, 5, 0.66),
        (6.4, 44.8, 0.62, 1.15, -20, 0.72),
        # Pyrenees
        (0.5, 42.65, 2.3, 0.42, -10, 0.72),
        # Apennines
        (10.8, 44.2, 1.3, 0.45, -32, 0.54),
        (13.2, 42.4, 0.65, 1.85, -35, 0.56),
        (15.6, 40.3, 0.55, 1.45, -30, 0.48),
        # Massif Central & Vosges & Jura
        (3.2, 45.2, 1.4, 1.3, 15, 0.45),
        (6.4, 47.0, 0.8, 0.45, 38, 0.42),
        (8.1, 48.2, 0.65, 0.85, 15, 0.38),
        # Iberian plateau & sierras
        (-3.6, 40.4, 3.8, 2.6, 5, 0.38),
        (-3.4, 37.1, 2.0, 0.45, 5, 0.52),
        (-6.2, 42.9, 1.8, 0.55, 5, 0.46),
        # Dinaric / Balkan / Carpathian edges
        (16.2, 44.2, 1.2, 2.0, -32, 0.55),
        (14.8, 49.4, 2.2, 0.9, -15, 0.36),
        (18.0, 49.3, 2.2, 0.65, 10, 0.48),
        # British & Scandinavian highlands
        (-4.5, 57.1, 1.3, 1.4, 20, 0.48),
        (-2.8, 53.8, 0.75, 1.3, 5, 0.32),
        (-3.8, 52.3, 0.75, 0.85, 10, 0.34),
        (7.8, 60.2, 1.8, 2.4, 25, 0.55),
        (12.2, 58.6, 1.5, 1.2, 30, 0.36),
        # Central German uplands
        (10.6, 50.8, 1.8, 1.2, 10, 0.28),
        (13.2, 50.5, 1.4, 0.55, 25, 0.34),
    ]
    for l0, p0, sx, sy, ang, h in ridges:
        th = np.deg2rad(ang)
        dx = lon_grid - l0
        dy = lat_grid - p0
        xr = dx * np.cos(th) + dy * np.sin(th)
        yr = -dx * np.sin(th) + dy * np.cos(th)
        z += h * np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))

    # Multi-scale rugged DEM texture mimicking real SRTM shaded relief
    ny, nx = lon_grid.shape
    noise = np.zeros_like(z)
    for sigma, weight in ((9.0, 0.20), (3.8, 0.16), (1.6, 0.12), (0.65, 0.08)):
        n = rng.normal(0.0, 1.0, size=(ny, nx))
        n = gaussian_filter(n, sigma=sigma)
        n = (n - n.min()) / (n.max() - n.min() + 1e-12)
        noise += weight * (n - 0.42)

    # Subtle NW directional hillshade from the elevation field
    z_smooth = 0.20 + z * 0.54 + noise * (0.75 + 0.55 * np.clip(z, 0.0, 1.0))
    dy, dx = np.gradient(z_smooth)
    shade = np.clip(0.06 * (-dx - dy) * 8.0, -0.10, 0.10)
    z_out = z_smooth + shade
    return np.clip(z_out, 0.12, 0.88)


def _assign_zone(lon: float, lat: float, rng: np.random.Generator) -> int:
    """Assign each grid cell inside the focal region into 6 geographic zones (0..5)."""
    # Slight organic jitter for natural boundary transitions
    jl = lon + rng.uniform(-0.045, 0.045)
    jt = lat + rng.uniform(-0.025, 0.025)

    # 4: Southern slope (Ticino lobe in south)
    if (jt < 46.28 and 8.42 <= jl <= 9.25) or (jt < 46.12 and 8.35 <= jl <= 9.35):
        return 4
    if jt < 46.40 and 8.65 <= jl <= 9.10 and (jt - 46.05) < 0.32 * (jl - 8.45) + 0.22:
        return 4

    # 0: Outer NW ridge arc (Jura)
    jura_dist = (jt - 46.15) - 0.61 * (jl - 6.08)
    if jl < 8.45 and jt < 47.62 and jura_dist > 0.34:
        return 0
    if 6.02 <= jl <= 7.05 and 46.18 <= jt <= 47.18 and jura_dist > 0.27:
        return 0
    if 7.05 <= jl <= 7.82 and 47.10 <= jt <= 47.52 and jt > 47.16 + 0.28 * (jl - 7.0):
        return 0

    # Diagonal coordinate relative to the plateau-ridge axis (SW -> NE)
    axis = (jt - 46.25) - 0.44 * (jl - 6.30)

    # 1: Central Plateau belt
    if axis > 0.14:
        return 1
    if jl > 8.65 and jt > 47.34 and axis > 0.02:
        return 1
    if jl < 6.45 and jt < 46.32:
        return 1

    # 2: Northern slope transition band
    if -0.22 < axis <= 0.14:
        # Irregular tongue extending slightly southward near 7.0-7.7 and 9.0-9.6
        if jl > 9.48 and jt < 47.15:
            return 5
        return 2
    if 6.72 <= jl <= 7.55 and 46.38 <= jt <= 46.78 and axis > -0.35:
        return 2
    if 8.95 <= jl <= 9.52 and 46.85 <= jt <= 47.18 and axis > -0.32:
        return 2

    # 3: Inner valley patches (green pockets inside the high core)
    # Western inner valley strip (Valais)
    if 6.82 <= jl <= 7.85 and 46.08 <= jt <= 46.32:
        val_line = 46.14 + 0.22 * (jl - 6.85)
        if abs(jt - val_line) < 0.095:
            return 3
    # Eastern inner valley pockets (Graubünden / Engadin)
    if 9.05 <= jl <= 9.95 and 46.46 <= jt <= 46.96:
        eng_line = 46.58 + 0.34 * (jl - 9.05)
        if abs(jt - eng_line) < 0.105 and (jl < 9.75 or jt < 46.88):
            return 3
    if 8.88 <= jl <= 9.32 and 46.72 <= jt <= 46.92:
        return 3

    # 5: High Alpine core ridge
    return 5


def _build_heatmap_data() -> list[tuple[np.ndarray, np.ndarray]]:
    """
    Return list of 6 panels, each (values[11, 15], binary_mask[11, 15]).
    Values are standardized scores in approx [-1.7, 2.5]; binary_mask==1 renders amber.
    Order: [OuterRidge, Plateau, NorthSlope, InnerValley, SouthSlope, HighCore].
    """
    # Base shared rows (slightly varied per zone)
    temp_abs = np.array([-0.05, 0.05, 0.12, 0.22, 0.28, 0.32, 0.35, 0.42, 0.55, 0.65, 0.72, 0.85, 0.92, 0.98, 1.05])
    temp_chg = np.array([0.08, 0.02, 0.25, -0.78, -0.58, 0.05, 0.12, -0.05, -0.02, 0.48, 0.18, 0.65, 0.15, 0.12, -0.08])

    data: list[tuple[np.ndarray, np.ndarray]] = []

    def make_panel(
        pop_chg,
        mech_abs,
        mech_per_cols,
        grass_abs,
        grass_chg,
        harvest_chg,
        storm_cols,
        forest_abs,
        forest_chg,
        t_shift=0.0,
        tc_shift=0.0,
    ):
        v = np.zeros((11, 15), dtype=np.float64)
        m = np.zeros((11, 15), dtype=bool)
        v[0] = temp_abs + t_shift
        v[1] = temp_chg + tc_shift
        v[2] = pop_chg
        v[3] = mech_abs
        for c in mech_per_cols:
            m[4, c] = True
        v[5] = grass_abs
        v[6] = grass_chg
        v[7] = harvest_chg
        for c in storm_cols:
            m[8, c] = True
        v[9] = forest_abs
        v[10] = forest_chg
        return v, m

    # 0: 外缘脊带 (Jura)
    data.append(
        make_panel(
            pop_chg=[0.18, 0.12, 0.45, 0.38, 0.62, 0.32, 0.48, 0.30, 0.42, 0.52, 0.45, 0.55, 0.65, 0.72, 0.55],
            mech_abs=[0.02, 0.05, 0.08, 0.14, 0.18, 0.22, 0.26, 0.30, 0.34, 0.38, 0.42, 0.46, 0.52, 0.58, 0.62],
            mech_per_cols=range(3, 10),
            grass_abs=[1.48, 1.42, 1.38, 1.35, 1.30, 1.25, 1.22, 1.20, 1.18, 1.16, 1.15, 1.12, 1.08, 1.05, 1.02],
            grass_chg=[-0.12, -0.78, -0.82, -0.68, -0.45, -0.25, -0.35, -0.52, -0.72, -1.05, -0.35, 0.55, 0.08, 0.12, 0.10],
            harvest_chg=[-0.15, -1.52, -0.88, -0.18, -0.05, 0.02, 0.05, 0.08, 0.02, 0.06, 0.10, -0.02, -0.05, 0.02, 0.05],
            storm_cols=[12],
            forest_abs=[0.78, 0.80, 0.82, 0.85, 0.88, 0.90, 0.92, 0.95, 0.98, 1.00, 1.02, 1.05, 1.08, 1.10, 1.12],
            forest_chg=[0.22, 0.25, 0.28, 0.30, 0.32, 0.28, 0.35, 0.30, 0.42, 0.38, 0.25, 0.18, 0.28, 0.45, 0.32],
            t_shift=0.05,
        )
    )
    # 1: 中部台地 (Plateau)
    data.append(
        make_panel(
            pop_chg=[0.28, 0.35, 0.85, 0.72, 1.25, 1.58, 0.65, 0.55, 0.68, 0.82, 1.05, 1.28, 1.42, 2.15, 2.08],
            mech_abs=[0.04, 0.08, 0.14, 0.20, 0.28, 0.35, 0.42, 0.48, 0.55, 0.65, 0.72, 0.82, 0.92, 1.15, 1.32],
            mech_per_cols=range(3, 10),
            grass_abs=[1.42, 1.38, 1.35, 1.32, 1.28, 1.25, 1.22, 1.18, 1.15, 1.12, 1.10, 1.08, 1.05, 1.02, 0.98],
            grass_chg=[-0.08, -0.52, -0.95, -0.65, -0.82, -0.88, -0.78, -0.72, -0.80, -0.98, -0.18, 0.02, 0.05, -0.22, -0.35],
            harvest_chg=[-0.05, -0.58, -0.65, -0.15, -0.02, 0.05, 0.08, 0.10, 0.05, 0.08, 0.05, 0.42, 0.02, -0.18, -0.32],
            storm_cols=[10, 12],
            forest_abs=[0.72, 0.75, 0.78, 0.80, 0.82, 0.85, 0.88, 0.90, 0.92, 0.95, 0.98, 1.00, 1.02, 1.04, 1.05],
            forest_chg=[0.18, 0.12, -0.28, 0.22, 0.25, 0.28, 0.30, 0.32, 0.25, 0.20, 0.18, 0.15, 0.22, 0.28, 0.24],
            t_shift=0.08,
        )
    )
    # 2: 北麓坡带 (Northern Alps)
    data.append(
        make_panel(
            pop_chg=[0.12, 0.15, 0.38, 0.35, 0.52, 0.45, 0.25, 0.28, 0.35, 0.42, 0.38, 0.45, 0.42, 0.48, 0.38],
            mech_abs=[0.02, 0.05, 0.08, 0.12, 0.18, 0.22, 0.28, 0.32, 0.35, 0.38, 0.42, 0.45, 0.48, 0.52, 0.56],
            mech_per_cols=range(3, 10),
            grass_abs=[1.46, 1.44, 1.42, 1.40, 1.38, 1.36, 1.34, 1.32, 1.30, 1.28, 1.26, 1.24, 1.22, 1.20, 1.18],
            grass_chg=[-0.05, -0.58, -0.68, -0.52, -0.20, -0.10, -0.12, -0.15, -0.22, -0.35, -0.28, -0.32, -0.45, -0.35, -0.25],
            harvest_chg=[-0.12, -1.22, -0.58, -0.15, 0.02, 0.05, 0.08, 0.12, 0.15, 0.28, 0.15, 0.12, 0.05, -0.25, -0.15],
            storm_cols=[10, 12],
            forest_abs=[0.65, 0.68, 0.72, 0.75, 0.78, 0.82, 0.85, 0.88, 0.92, 0.95, 0.98, 1.00, 1.02, 1.05, 1.08],
            forest_chg=[0.18, 0.22, 0.25, 0.28, 0.30, 0.32, 0.35, 0.38, 0.35, 0.32, 0.28, 0.30, 0.32, 0.38, 0.35],
            t_shift=-0.02,
            tc_shift=-0.05,
        )
    )
    # 3: 中脊谷带 (Central Alps)
    data.append(
        make_panel(
            pop_chg=[0.15, 0.18, 0.35, 0.42, 0.55, 0.38, 0.42, 0.32, 0.45, 0.58, 0.78, 0.48, 0.42, 0.45, 0.38],
            mech_abs=[0.02, 0.04, 0.08, 0.10, 0.14, 0.16, 0.18, 0.22, 0.24, 0.28, 0.30, 0.34, 0.38, 0.42, 0.45],
            mech_per_cols=[],
            grass_abs=[1.12, 1.15, 1.18, 1.15, 1.12, 1.15, 1.18, 1.15, 1.12, 1.10, 1.12, 1.15, 1.18, 1.15, 1.12],
            grass_chg=[-1.58, -1.05, -0.78, -0.58, -0.45, -0.25, -0.18, -0.12, -0.25, -0.32, -0.12, 0.02, 0.05, -0.18, -0.15],
            harvest_chg=[-0.05, -0.82, -0.18, -0.25, -0.12, 0.02, 0.05, 0.08, -0.02, 0.05, 0.12, 0.08, 0.02, 0.00, 0.02],
            storm_cols=[10],
            forest_abs=[0.95, 0.98, 1.02, 1.05, 1.08, 1.12, 1.15, 1.18, 1.22, 1.25, 1.28, 1.32, 1.35, 1.38, 1.40],
            forest_chg=[0.32, 0.38, 0.42, 0.48, 0.52, 0.45, 0.58, 0.52, 0.65, 0.55, 0.48, 0.42, 0.52, 0.62, 0.48],
            t_shift=-0.05,
        )
    )
    # 4: 南麓坡带 (Southern Alps)
    data.append(
        make_panel(
            pop_chg=[0.22, 0.18, 0.42, 0.38, 0.58, 0.68, 0.38, 0.45, 0.32, 0.25, 0.38, 0.42, 0.48, 0.52, 0.35],
            mech_abs=[0.02, 0.04, 0.06, 0.08, 0.10, 0.14, 0.16, 0.18, 0.22, 0.24, 0.26, 0.28, 0.30, 0.32, 0.34],
            mech_per_cols=[],
            grass_abs=[0.08, 0.06, 0.05, 0.05, 0.04, 0.04, 0.05, 0.04, 0.05, 0.04, 0.03, 0.04, 0.03, 0.04, 0.03],
            grass_chg=[-0.05, -0.18, -0.35, -0.15, -0.10, -0.35, -0.22, -0.08, -0.05, -0.42, -0.08, -0.02, 0.02, -0.25, -0.22],
            harvest_chg=[-0.02, -0.05, -0.08, -0.12, -0.05, 0.02, 0.05, 0.02, 0.04, 0.02, 0.00, 0.02, 0.04, 0.00, -0.02],
            storm_cols=[],
            forest_abs=[0.78, 0.85, 0.92, 1.02, 1.08, 1.15, 1.25, 1.32, 1.48, 1.62, 1.75, 1.82, 1.88, 1.92, 1.95],
            forest_chg=[0.35, 0.42, 0.48, 0.52, 0.48, 0.55, 0.62, 0.85, 2.38, 0.72, 0.55, 0.48, 0.42, 0.45, 0.38],
            t_shift=0.05,
        )
    )
    # 5: 核心高带 (High Alps)
    data.append(
        make_panel(
            pop_chg=[0.10, 0.12, 0.22, 0.25, 0.32, 0.28, 0.18, 0.20, 0.22, 0.25, 0.28, 0.30, 0.32, 0.35, 0.28],
            mech_abs=[0.01, 0.02, 0.04, 0.05, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20, 0.22, 0.24, 0.26, 0.28],
            mech_per_cols=[],
            grass_abs=[0.95, 0.96, 0.98, 0.95, 0.94, 0.92, 0.94, 0.96, 0.95, 0.92, 0.94, 0.95, 0.96, 0.94, 0.92],
            grass_chg=[-0.05, -0.18, -0.25, -0.20, -0.12, -0.05, -0.02, -0.05, -0.08, -0.12, -0.05, 0.02, 0.04, -0.08, -0.05],
            harvest_chg=[0.02, 0.72, -0.45, -0.08, 0.02, 0.00, 0.04, 0.02, 0.05, 0.02, 0.04, 0.02, 0.00, 0.02, 0.00],
            storm_cols=[10, 12],
            forest_abs=[0.06, 0.08, 0.07, 0.08, 0.09, 0.10, 0.09, 0.10, 0.11, 0.10, 0.12, 0.11, 0.12, 0.11, 0.12],
            forest_chg=[0.18, 0.20, 0.22, 0.18, 0.25, -0.28, 0.22, 0.20, 0.24, 0.22, 0.26, 0.28, 0.24, 0.22, 0.25],
            t_shift=-0.10,
            tc_shift=-0.04,
        )
    )
    return data


def _resolve_colors():
    """Return (zone_colors[6], binary_color, div_cmap, vmin, vmax)."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    vmin, vmax = -1.65, 2.45

    if pal_env or cust_env:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = (pal * 3)[:8]
        zone_colors = [pal[i % len(pal)] for i in range(6)]
        binary_color = pal[6 % len(pal)] if len(pal) > 6 else pal[0]
        if cmap_env:
            div_cmap = plt.get_cmap(cmap_env)
        else:
            low_c = pal[2 % len(pal)]
            high_c = pal[0]
            div_cmap = mcolors.LinearSegmentedColormap.from_list(
                "recolor_div", [low_c, "#FAF8F6", high_c], N=256
            )
    else:
        zone_colors = [
            "#FFFFBC",  # 外缘脊带
            "#D4CAE3",  # 中部台地
            "#FED5AF",  # 北麓坡带
            "#ABDBAB",  # 中脊谷带
            "#7C9ECB",  # 南麓坡带
            "#F558AB",  # 核心高带
        ]
        binary_color = "#CD950C"
        if cmap_env:
            div_cmap = plt.get_cmap(cmap_env)
        else:
            # Asymmetric diverging colormap: teal-slate (-1.65) -> off-white (0) -> warm brown (2.45)
            zero_pos = (0.0 - vmin) / (vmax - vmin)
            stops = [
                (0.0, "#4F6F66"),
                (zero_pos * 0.48, "#93AAA3"),
                (zero_pos, "#FAF8F6"),
                (zero_pos + (1.0 - zero_pos) * 0.36, "#BCA490"),
                (zero_pos + (1.0 - zero_pos) * 0.72, "#7C542D"),
                (1.0, "#4E2B0A"),
            ]
            div_cmap = mcolors.LinearSegmentedColormap.from_list("ref_div", stops, N=256)

    return zone_colors, binary_color, div_cmap, vmin, vmax


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    zone_names = [
        "外缘脊带",
        "中部台地",
        "北麓坡带",
        "中脊谷带",
        "南麓坡带",
        "核心高带",
    ]
    row_labels = [
        "温态绝对值",
        "温态变化量",
        "负荷密度变化",
        "装备化绝对值",
        "装备化阶段",
        "表层A绝对值",
        "表层A变化量",
        "采出强度变化",
        "扰动事件后续",
        "表层B绝对值",
        "表层B变化量",
    ]

    zone_colors, binary_color, div_cmap, vmin, vmax = _resolve_colors()
    world = load_world_lonlat()

    # Fixed aspect ratio matching reference image (2158 x 1679 -> AR=1.2853)
    fig = plt.figure(figsize=(10.28, 8.00), facecolor="#FFFFFF")

    # Invisible full-figure frame anchor so bbox_inches="tight" preserves exact aspect ratio
    fig.add_artist(
        mpatches.Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=0.5,
            zorder=0,
        )
    )

    # Panel letters
    fig.text(0.010, 0.972, "a", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.010, 0.568, "b", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    # ------------------------------------------------------------------
    # Panel a (left): European elevation inset map with focal outline
    # ------------------------------------------------------------------
    ax_eu = fig.add_axes([0.116, 0.676, 0.194, 0.296])
    ax_eu.set_facecolor("#FFFFFF")
    eu_lon_min, eu_lon_max = -10.6, 18.6
    eu_lat_min, eu_lat_max = 35.6, 59.2

    eu_codes = [
        "FRA", "DEU", "ITA", "AUT", "CHE", "ESP", "PRT", "GBR", "IRL",
        "BEL", "NLD", "LUX", "DNK", "CZE", "POL", "SVK", "HUN", "SVN",
        "HRV", "BIH", "SRB", "MNE", "ALB", "NOR", "SWE", "DZA", "MAR", "TUN",
    ]
    land_paths = []
    for code in eu_codes:
        for ring in world.get(code, []):
            if code == "FRA" and ring[:, 0].min() < -15:
                continue  # skip overseas territory
            if code == "NOR" and ring[:, 1].min() > 72:
                continue
            land_paths.append(mpath.Path(ring))

    # Build combined clip path for DEM raster
    dem_nx, dem_ny = 320, 280
    lons = np.linspace(eu_lon_min, eu_lon_max, dem_nx)
    lats = np.linspace(eu_lat_min, eu_lat_max, dem_ny)
    lon_g, lat_g = np.meshgrid(lons, lats)
    dem = _build_europe_dem(lon_g, lat_g)

    # Mask outside land polygons using vectorized Path.contains_points
    pts_flat = np.column_stack([lon_g.ravel(), lat_g.ravel()])
    land_mask = np.zeros(pts_flat.shape[0], dtype=bool)
    for lp in land_paths:
        # Quick bounding-box reject
        v = lp.vertices
        bx0, by0 = v.min(axis=0)
        bx1, by1 = v.max(axis=0)
        if bx1 < eu_lon_min or bx0 > eu_lon_max or by1 < eu_lat_min or by0 > eu_lat_max:
            continue
        in_box = (
            (pts_flat[:, 0] >= bx0)
            & (pts_flat[:, 0] <= bx1)
            & (pts_flat[:, 1] >= by0)
            & (pts_flat[:, 1] <= by1)
        )
        if np.any(in_box):
            land_mask[in_box] |= lp.contains_points(pts_flat[in_box])

    dem_masked = np.ma.masked_where(~land_mask.reshape(dem_ny, dem_nx), dem)
    eu_cmap = mcolors.LinearSegmentedColormap.from_list(
        "eu_gray", ["#E8E8E6", "#CFCFCC", "#B2B2AE", "#858582", "#3C3C3A"], N=256
    )
    ax_eu.imshow(
        dem_masked,
        origin="lower",
        extent=[eu_lon_min, eu_lon_max, eu_lat_min, eu_lat_max],
        cmap=eu_cmap,
        vmin=0.10,
        vmax=0.82,
        aspect="auto",
        interpolation="bilinear",
        zorder=2,
    )

    # Country borders
    for code in eu_codes:
        for ring in world.get(code, []):
            if code == "FRA" and ring[:, 0].min() < -15:
                continue
            ax_eu.plot(ring[:, 0], ring[:, 1], color="#3A3A3A", linewidth=0.45, zorder=3)

    # Highlight focal region in red
    for ring in world.get("CHE", []):
        che_smooth = _chaikin(ring, iters=1)
        ax_eu.plot(che_smooth[:, 0], che_smooth[:, 1], color="#E31A1C", linewidth=1.35, zorder=5)

    ax_eu.set_xlim(eu_lon_min, eu_lon_max)
    ax_eu.set_ylim(eu_lat_min, eu_lat_max)
    ax_eu.set_xticks([])
    ax_eu.set_yticks([])
    for sp in ax_eu.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.75)

    # ------------------------------------------------------------------
    # Panel a (right): Gridded focal region map + scale bar + zone legend
    # ------------------------------------------------------------------
    ax_map = fig.add_axes([0.398, 0.600, 0.456, 0.368])
    ax_map.set_facecolor("#FFFFFF")

    che_raw = world["CHE"][0]
    che_detail = _subdivide_detail(che_raw, seed=19, amp=0.042)
    che_path = mpath.Path(che_detail)

    # Build geographic grid spanning focal region bounding box
    gx0, gy0 = che_detail.min(axis=0)
    gx1, gy1 = che_detail.max(axis=0)
    cos_lat = np.cos(np.deg2rad(46.8))
    # True square cells in ground distance: dlat = dlon * cos_lat
    nx_cells = 54
    dlon = (gx1 - gx0) / nx_cells
    dlat = dlon * cos_lat
    x_edges = np.arange(gx0 - dlon, gx1 + 1.5 * dlon, dlon)
    y_edges = np.arange(gy0 - dlat, gy1 + 1.5 * dlat, dlat)

    rng_z = np.random.default_rng(101)
    cell_patches = []
    cell_colors = []
    for ix in range(len(x_edges) - 1):
        cx = 0.5 * (x_edges[ix] + x_edges[ix + 1])
        for iy in range(len(y_edges) - 1):
            cy = 0.5 * (y_edges[iy] + y_edges[iy + 1])
            # Include cell if center or at least 2 corners fall inside the border
            inside = che_path.contains_point((cx, cy))
            if not inside:
                corners = [
                    (x_edges[ix] + 0.15 * dlon, y_edges[iy] + 0.15 * dlat),
                    (x_edges[ix + 1] - 0.15 * dlon, y_edges[iy] + 0.15 * dlat),
                    (x_edges[ix] + 0.15 * dlon, y_edges[iy + 1] - 0.15 * dlat),
                    (x_edges[ix + 1] - 0.15 * dlon, y_edges[iy + 1] - 0.15 * dlat),
                ]
                if sum(che_path.contains_point(pt) for pt in corners) >= 2:
                    inside = True
            if inside:
                z_idx = _assign_zone(cx, cy, rng_z)
                cell_patches.append(
                    mpatches.Rectangle((x_edges[ix], y_edges[iy]), dlon, dlat)
                )
                cell_colors.append(zone_colors[z_idx])

    pc = PatchCollection(
        cell_patches,
        facecolors=cell_colors,
        edgecolors="#2A2A2A",
        linewidths=0.38,
        zorder=2,
    )
    ax_map.add_collection(pc)

    # Outer border contour
    ax_map.plot(
        che_detail[:, 0],
        che_detail[:, 1],
        color="#000000",
        linewidth=1.35,
        solid_joinstyle="round",
        zorder=4,
    )

    # Alternating black/white 100 km scale bar at bottom-left (clearly below border)
    # At lat 46.8 deg, 1 deg lon = 111.32 * cos(46.8) = 76.2 km -> 100 km = 1.312 deg
    sb_x0 = gx0 - 0.14
    sb_y0 = gy0 - 0.165
    sb_total_w = 1.312
    sb_h = 0.078
    n_seg = 5
    seg_w = sb_total_w / n_seg
    for i in range(n_seg):
        fc = "#000000" if i % 2 == 0 else "#FFFFFF"
        ax_map.add_patch(
            mpatches.Rectangle(
                (sb_x0 + i * seg_w, sb_y0),
                seg_w,
                sb_h,
                facecolor=fc,
                edgecolor="#000000",
                linewidth=0.75,
                zorder=5,
            )
        )
    ax_map.text(
        sb_x0 + sb_total_w + 0.09,
        sb_y0 + 0.5 * sb_h,
        "100 km",
        fontsize=8.2,
        va="center",
        ha="left",
        color="#111111",
    )

    ax_map.set_xlim(gx0 - 0.25, gx1 + 0.20)
    ax_map.set_ylim(gy0 - 0.24, gy1 + 0.12)
    ax_map.set_aspect(1.0 / cos_lat, adjustable="box")
    ax_map.axis("off")

    # Zone legend (right of panel a)
    leg_x = 0.880
    leg_top_y = 0.842
    leg_step = 0.0255
    fig.text(leg_x, leg_top_y + 0.032, "分区", fontsize=9.2, color="#111111", ha="left", va="center")
    for idx, (zname, zcol) in enumerate(zip(zone_names, zone_colors)):
        yc = leg_top_y - idx * leg_step
        sw = mpatches.Rectangle(
            (leg_x, yc - 0.0082),
            0.013,
            0.0167,
            transform=fig.transFigure,
            facecolor=zcol,
            edgecolor="#333333",
            linewidth=0.55,
        )
        fig.add_artist(sw)
        fig.text(
            leg_x + 0.019,
            yc,
            zname,
            fontsize=8.0,
            color="#222222",
            ha="left",
            va="center",
        )

    # ------------------------------------------------------------------
    # Panel b: 2 x 3 time-series heatmap matrices
    # ------------------------------------------------------------------
    hm_data = _build_heatmap_data()
    col_w = 0.228
    col_xs = [0.198, 0.440, 0.682]
    hm_h = 0.205
    banner_h = 0.035
    row_bots = [0.320, 0.058]  # top row, bottom row

    # 15 columns spanning 1930..2020 (6 yrs/bin) -> tick locations for 1950, 1975, 2000
    x_tick_pos = [(1950 - 1930) / 6.0, (1975 - 1930) / 6.0, (2000 - 1930) / 6.0]
    x_tick_lbl = ["1950", "1975", "2000"]

    norm = mcolors.Normalize(vmin=vmin, vmax=vmax)

    for z_idx in range(6):
        r = z_idx // 3
        c = z_idx % 3
        x0 = col_xs[c]
        y0 = row_bots[r]
        vals, bmask = hm_data[z_idx]

        # Colored banner above matrix
        banner = mpatches.Rectangle(
            (x0, y0 + hm_h),
            col_w,
            banner_h,
            transform=fig.transFigure,
            facecolor=zone_colors[z_idx],
            edgecolor="#222222",
            linewidth=0.75,
            zorder=4,
        )
        fig.add_artist(banner)
        fig.text(
            x0 + 0.5 * col_w,
            y0 + hm_h + 0.5 * banner_h,
            zone_names[z_idx],
            fontsize=8.6,
            color="#111111",
            ha="center",
            va="center",
            zorder=5,
        )

        ax_hm = fig.add_axes([x0, y0, col_w, hm_h])
        # Build explicit RGBA grid so binary cells and continuous cells share exact borders
        rgba = div_cmap(norm(np.clip(vals, vmin, vmax)))
        # Pure white for binary rows where factor is absent
        for br in (4, 8):
            rgba[br, :, :] = [1.0, 1.0, 1.0, 1.0]
        b_rgba = mcolors.to_rgba(binary_color)
        rgba[bmask] = b_rgba

        ax_hm.imshow(
            rgba,
            origin="upper",
            extent=[0, 15, 11, 0],
            aspect="auto",
            interpolation="nearest",
            zorder=1,
        )

        # Crisp cell grid lines
        for ix in range(16):
            ax_hm.plot([ix, ix], [0, 11], color="#303030", linewidth=0.55, zorder=2)
        for iy in range(12):
            ax_hm.plot([0, 15], [iy, iy], color="#303030", linewidth=0.55, zorder=2)

        ax_hm.set_xlim(0, 15)
        ax_hm.set_ylim(11, 0)

        # Y ticks & labels (labels only on leftmost column)
        ax_hm.set_yticks(np.arange(11) + 0.5)
        if c == 0:
            ax_hm.set_yticklabels(row_labels, fontsize=7.6, color="#1F1F1F")
        else:
            ax_hm.set_yticklabels([])
        ax_hm.tick_params(axis="y", length=3.0, width=0.65, color="#333333", pad=4.0)

        # X ticks & labels (labels only on bottom row)
        ax_hm.set_xticks(x_tick_pos)
        if r == 1:
            ax_hm.set_xticklabels(x_tick_lbl, fontsize=7.8, color="#1F1F1F")
            ax_hm.tick_params(axis="x", length=3.0, width=0.65, color="#333333", pad=3.5)
        else:
            ax_hm.set_xticklabels([])
            ax_hm.tick_params(axis="x", length=3.0, width=0.65, color="#333333")

        for sp in ax_hm.spines.values():
            sp.set_visible(True)
            sp.set_color("#222222")
            sp.set_linewidth(0.75)

    # Shared X-axis label under middle bottom panel
    fig.text(
        col_xs[1] + 0.5 * col_w,
        0.017,
        "年份",
        fontsize=9.0,
        color="#111111",
        ha="center",
        va="center",
    )

    # ------------------------------------------------------------------
    # Panel b right legends: Binary presence square + Continuous colorbar
    # ------------------------------------------------------------------
    cb_x = 0.934
    cb_w = 0.032
    sq_h = cb_w * (10.28 / 8.00)  # true square in inches

    fig.text(
        cb_x + 0.5 * cb_w,
        0.492,
        "因素\n存在",
        fontsize=8.2,
        color="#111111",
        ha="center",
        va="center",
        linespacing=1.18,
    )
    sq = mpatches.Rectangle(
        (cb_x, 0.422),
        cb_w,
        sq_h,
        transform=fig.transFigure,
        facecolor=binary_color,
        edgecolor="#222222",
        linewidth=0.70,
    )
    fig.add_artist(sq)

    fig.text(
        cb_x + 0.5 * cb_w,
        0.330,
        "标准化\n数值",
        fontsize=8.2,
        color="#111111",
        ha="center",
        va="center",
        linespacing=1.18,
    )
    ax_cb = fig.add_axes([cb_x, 0.095, cb_w, 0.205])
    sm = plt.cm.ScalarMappable(norm=norm, cmap=div_cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=ax_cb, orientation="vertical")
    cb.set_ticks([-1, 0, 1, 2])
    cb.ax.set_yticklabels(["−1", "0", "1", "2"], fontsize=7.8, color="#1F1F1F")
    cb.ax.tick_params(length=2.8, width=0.65, color="#333333", pad=3.0)
    cb.outline.set_linewidth(0.0)
    cb.outline.set_visible(False)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.02)
    plt.close(fig)


if __name__ == "__main__":
    main()
