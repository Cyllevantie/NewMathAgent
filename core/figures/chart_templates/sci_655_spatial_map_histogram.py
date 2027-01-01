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
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon, Rectangle, RegularPolygon
from matplotlib.path import Path as MplPath
import numpy as np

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

# Inlined offline world coastline/border polygons (Natural Earth 110m, 0.2 deg quantized)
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


def _load_world_lonlat() -> dict[str, list[np.ndarray]]:
    raw = zlib.decompress(base64.b85decode(_WORLD_B85.encode("ascii")))
    encoded = json.loads(raw.decode("utf-8"))
    out: dict[str, list[np.ndarray]] = {}
    for code, rings in encoded.items():
        polys: list[np.ndarray] = []
        for delta in rings:
            arr = np.asarray(delta, dtype=np.float64).reshape(-1, 2)
            coords = np.cumsum(arr, axis=0) * 0.2
            if np.max(np.abs(np.diff(coords[:, 0]))) > 180.0:
                continue
            polys.append(coords)
        if polys:
            out[code] = polys
    return out


def _resolve_colors() -> list:
    # Default exact Nature Fig 1 discrete reversed-viridis height palette (5..35 m)
    default_colors = [
        "#F5E22E",  # 5 m
        "#84D04D",  # 10 m
        "#29AD7B",  # 15 m
        "#1D8A82",  # 20 m
        "#2B6988",  # 25 m
        "#3F3D82",  # 30 m
        "#43125D",  # 35 m
    ]
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        return [cmap(v) for v in np.linspace(0.06, 0.94, 7)]
    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 7:
            return pal[:7]
        if len(pal) >= 2:
            # Interpolate or cycle cleanly across 7 bins using a Listed/Linear cmap
            from matplotlib.colors import LinearSegmentedColormap
            cmap = LinearSegmentedColormap.from_list("nma_dyn", pal)
            return [cmap(v) for v in np.linspace(0.0, 1.0, 7)]
    return default_colors


def _build_hex_grid(lon_min: float, lon_max: float, lat_min: float, lat_max: float, radius: float) -> np.ndarray:
    """Return hex cell centers (N, 2) in (lon, lat) covering the tropical window."""
    dx = radius * 1.7320508
    dy = radius * 1.5
    ys = np.arange(lat_min, lat_max + dy, dy)
    pts = []
    for row, y in enumerate(ys):
        offset = 0.5 * dx if (row % 2 == 1) else 0.0
        xs = np.arange(lon_min + offset, lon_max + dx, dx)
        for x in xs:
            pts.append((x, y))
    return np.asarray(pts, dtype=np.float64)


def _land_mask_for_polys(pts: np.ndarray, polys: list[np.ndarray]) -> np.ndarray:
    """Fast vectorized point-in-polygon mask over selected land rings."""
    mask = np.zeros(len(pts), dtype=bool)
    px = pts[:, 0]
    py = pts[:, 1]
    for poly in polys:
        xmin, ymin = poly.min(axis=0)
        xmax, ymax = poly.max(axis=0)
        if xmax < -112 or xmin > 162 or ymax < -35 or ymin > 35:
            continue
        cand = np.where((~mask) & (px >= xmin) & (px <= xmax) & (py >= ymin) & (py <= ymax))[0]
        if cand.size == 0:
            continue
        path = MplPath(poly)
        inside = path.contains_points(pts[cand])
        mask[cand[inside]] = True
    return mask


def _compute_basin_distance_fields(pts: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute smooth normalized core membership fields for the three main tropical belts."""
    lon = pts[:, 0]
    lat = pts[:, 1]

    # Basin 1: South & Central America (Amazon core, Guiana Shield, Central America, Atlantic patch)
    d_amz_core = np.sqrt(((lon + 64.5) / 11.2) ** 2 + ((lat + 3.8) / 8.8) ** 2)
    d_amz_west = np.sqrt(((lon + 72.5) / 6.2) ** 2 + ((lat + 3.0) / 8.5) ** 2)
    d_amz_south = np.sqrt(((lon + 59.0) / 9.0) ** 2 + ((lat + 9.2) / 5.4) ** 2)
    d_amz_east = np.sqrt(((lon + 53.5) / 6.8) ** 2 + ((lat - 0.5) / 5.2) ** 2)
    d_ca = np.sqrt(((lon + 85.0) / 7.5) ** 2 + ((lat - 11.5) / 5.0) ** 2)
    d_ca_n = np.sqrt(((lon + 93.0) / 5.5) ** 2 + ((lat - 16.5) / 3.5) ** 2)
    d_atl = np.sqrt(((lon + 43.0) / 3.0) ** 2 + ((lat + 22.0) / 3.0) ** 2)
    d_sa_env = np.minimum.reduce([d_amz_core, d_amz_west, d_amz_south, d_amz_east, d_ca * 1.15, d_ca_n * 1.25])

    # Basin 2: Equatorial Africa (Congo core + West Africa coastal arc + East Madagascar)
    d_congo = np.sqrt(((lon - 18.8) / 8.8) ** 2 + ((lat - 0.4) / 4.8) ** 2)
    d_congo_w = np.sqrt(((lon - 12.2) / 4.8) ** 2 + ((lat - 1.2) / 4.2) ** 2)
    d_wafr = np.sqrt(((lon + 5.8) / 7.0) ** 2 + ((lat - 6.6) / 2.2) ** 2)
    d_maga = np.sqrt(((lon - 48.2) / 2.2) ** 2 + ((lat + 17.5) / 5.2) ** 2)
    d_af_env = np.minimum.reduce([d_congo, d_congo_w])

    # Basin 3: Maritime Continent & Mainland SE Asia
    d_sumatra = np.sqrt(((lon - 101.5) / 4.2 + (lat + 0.5) * 0.42) ** 2 + ((lat + 0.4) / 5.6) ** 2)
    d_borneo = np.sqrt(((lon - 114.2) / 4.8) ** 2 + ((lat - 1.2) / 4.5) ** 2)
    d_sulawesi = np.sqrt(((lon - 121.0) / 3.6) ** 2 + ((lat + 1.5) / 3.6) ** 2)
    d_png = np.sqrt(((lon - 140.5) / 10.5) ** 2 + ((lat + 4.8) / 3.6) ** 2)
    d_sol = np.sqrt(((lon - 151.0) / 5.8) ** 2 + ((lat + 6.5) / 3.0) ** 2)
    d_phl = np.sqrt(((lon - 123.5) / 3.5) ** 2 + ((lat - 11.5) / 5.8) ** 2)
    d_mmr = np.sqrt(((lon - 99.0) / 4.8) ** 2 + ((lat - 19.5) / 5.5) ** 2)
    d_asia_env = np.minimum.reduce([d_sumatra, d_borneo, d_sulawesi, d_png, d_sol, d_phl, d_mmr])

    # Keep track of Atlantic dot separately for sparse edge markers
    _ = d_atl
    d_all_tropical = np.minimum.reduce([d_sa_env, d_af_env, d_wafr * 1.12, d_maga * 1.18, d_asia_env])
    return d_sa_env, d_af_env, d_all_tropical


def _generate_panel_hexes(
    panel_id: str,
    pts: np.ndarray,
    land_mask: np.ndarray,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    """Select active hex centers and assign discrete height bin indices 0..6 (for 5..35 m)."""
    lon = pts[:, 0]
    lat = pts[:, 1]
    noise = rng.normal(0.0, 1.0, len(pts))
    noise2 = rng.normal(0.0, 1.0, len(pts))

    # Tight geographic masks matching the 3 tropical belts in Nature Fig 1
    in_amz = (lon > -82) & (lon < -46) & (lat > -16) & (lat < 11)
    in_ca = (lon > -101) & (lon < -75) & (lat >= 7) & (lat < 20)
    in_atl = (lon > -46) & (lon < -37) & (lat > -26) & (lat < -14)
    in_congo = (lon > 8) & (lon < 31) & (lat > -7) & (lat < 6.5)
    in_wafr = (lon > -13) & (lon < 11) & (lat > 3.5) & (lat < 10.5)
    in_maga = (lon > 45.5) & (lon < 51.0) & (lat > -24) & (lat < -12)
    in_sea_core = (lon > 94) & (lon < 157) & (lat > -10.5) & (lat < 8.5)
    in_phl = (lon > 119) & (lon < 127) & (lat >= 6) & (lat < 19)
    in_indochina = (lon > 95) & (lon < 109) & (lat >= 8.5) & (lat < 24.5)
    in_queensland = (lon > 144) & (lon < 147.5) & (lat > -18.5) & (lat < -13.0)

    # Exclude Sahara/dry Sahel/savanna/Australian desert regions explicitly
    in_sa_core_poly = (
        (lon > -78)
        & (lon < -49)
        & (lat > -14)
        & (lat < 8.5)
        & ~((lon > -57) & (lat < -8.0))
        & ~((lon > -52) & (lat > 4.0))
        & ~((lon < -72) & (lat > 5.0))
    )
    in_amz_deep = (
        ((lon + 65.5) / 8.8) ** 2 + ((lat + 3.2) / 6.2) ** 2 < 1.0
    ) | (
        ((lon + 59.5) / 6.5) ** 2 + ((lat + 1.5) / 4.2) ** 2 < 1.0
    )
    # Smooth angular irregularity so rings look organic rather than geometric ellipses
    ang_amz = np.arctan2(lat + 3.5, lon + 64.0)
    ang_congo = np.arctan2(lat - 0.1, lon - 19.8)
    amz_rad = np.sqrt(((lon + 64.0) / 10.8) ** 2 + ((lat + 3.5) / 7.8) ** 2) + 0.09 * np.sin(3.0 * ang_amz) + 0.06 * np.cos(2.0 * ang_amz)
    congo_rad = np.sqrt(((lon - 19.8) / 7.4) ** 2 + ((lat - 0.1) / 3.9) ** 2) + 0.08 * np.sin(3.0 * ang_congo) + 0.05 * np.cos(2.0 * ang_congo)

    valid_sea = (
        in_sea_core
        & ~((lon > 119.5) & (lon < 127) & (lat < -7.5))
        & ~((lon > 105.5) & (lon < 116) & (lat < -5.8))
    )
    # Filter Australian mainland out of sea_core
    in_aus = (lon > 112) & (lon < 155) & (lat < -11.0)
    valid_sea = valid_sea & (~in_aus)

    # Smooth spatial height field using sinusoidal waves + basin offset
    spatial_wave = (
        0.55 * np.sin(lon * 0.22 + lat * 0.18)
        + 0.45 * np.cos(lon * 0.17 - lat * 0.26)
        + 0.35 * np.sin((lon + lat) * 0.33)
    )

    if panel_id == "a":
        # Intact core: dense interior Amazon, Congo, Maritime Continent, northern Myanmar patch
        amz_sel = in_sa_core_poly & (amz_rad < 1.12 + 0.08 * noise) & ~((lon > -51.5) & (lat < -5.0))
        amz_sel |= (lon > -77) & (lon < -66) & (lat > -12.5) & (lat < 3.0) & (noise > -0.95)
        amz_sel |= (lon > -71) & (lon < -58) & (lat > 1.5) & (lat < 6.8) & (noise > -0.55)
        ca_sel = in_ca & (np.abs(lat - (12.0 - 0.58 * (lon + 85.0))) < 2.2) & (lon > -93) & (lon < -76.5) & (noise > -0.3)
        ca_sel |= (lon > -82.5) & (lon < -77.0) & (lat > 6.5) & (lat < 9.5) & (noise > -0.6)
        atl_sel = in_atl & (lon > -42.5) & (lon < -39.0) & (lat > -24.0) & (lat < -20.5) & (noise > 1.15)
        congo_sel = in_congo & (congo_rad < 0.96 + 0.09 * noise) & (lon > 9.0) & (lon < 29.0)
        wafr_sel = in_wafr & (lat < 7.2) & (lon > -10.5) & (lon < -4.0) & (noise > 0.75)
        maga_sel = in_maga & (lon > 48.0) & (lat > -20.5) & (lat < -13.5) & (noise > 0.45)
        sea_sel = valid_sea & (noise > -1.05)
        phl_sel = in_phl & (noise > 0.12)
        indo_sel = in_indochina & (
            ((lon > 96.5) & (lon < 101.0) & (lat > 18.0) & (lat < 23.0) & (noise > -0.25))
            | ((lon > 100.5) & (lon < 107.5) & (lat > 9.5) & (lat < 17.5) & (noise > 0.55))
        )
        sel = land_mask & (amz_sel | ca_sel | atl_sel | congo_sel | wafr_sel | maga_sel | sea_sel | phl_sel | indo_sel)

        # Colors heavily skewed to 30 (5) & 35 (6), matching intact core
        raw_bin = np.full(len(pts), 5.05) + 0.55 * spatial_wave + 0.55 * noise2
        # Maritime Continent & Guiana/west Amazon slightly taller (more dark purple 35)
        raw_bin += np.where(valid_sea | in_phl, 0.85, 0.0)
        raw_bin += np.where((lon > -66) & (lon < -53) & (lat > -4) & (lat < 6), 0.32, 0.0)
        raw_bin += np.where((lon > 10) & (lon < 21) & (lat > -2) & (lat < 4), 0.35, 0.0)
        raw_bin += np.where((lon > -69) & (lon < -62) & (lat > -14) & (lat < -8), 0.35, 0.0)
        raw_bin -= np.where(amz_rad > 0.90, 0.52, 0.0)
        raw_bin -= np.where(in_ca, 0.45, 0.0)
        bins = np.clip(np.rint(raw_bin), 3, 6).astype(int)

    elif panel_id == "b":
        # Disturbed/degraded zone: full Amazon + Congo + West Africa + Madagascar + SE Asia
        amz_sel = in_sa_core_poly & (amz_rad < 1.18 + 0.12 * noise) & ~((lon > -49.5) & (lat < -5.5))
        amz_sel |= (lon > -76.5) & (lon < -50.0) & (lat > -14.0) & (lat < 6.5) & (amz_rad < 1.05) & (noise > -0.35)
        amz_sel |= (lon > -64.0) & (lon < -49.0) & (lat > -14.0) & (lat < 1.0) & (noise > 0.35)
        ca_sel = in_ca & (np.abs(lat - (12.0 - 0.56 * (lon + 85.0))) < 2.2) & (lon > -93) & (lon < -77) & (noise > 0.0)
        atl_sel = in_atl & (lon > -44.0) & (lon < -39.0) & (lat > -24.5) & (lat < -15.5) & (noise > 0.9)
        congo_sel = in_congo & (congo_rad < 1.02 + 0.10 * noise) & (lon > 8.5) & (lon < 29.0)
        wafr_sel = in_wafr & (lat < 7.6) & (lon > -12.0) & (lon < 4.5) & (noise > 0.15)
        maga_sel = in_maga & (lon > 47.2) & (lat > -22.5) & (lat < -13.0) & (noise > 0.3)
        sea_sel = valid_sea & (noise > -0.60)
        phl_sel = in_phl & (noise > 0.15)
        indo_sel = in_indochina & (
            ((lon > 96.5) & (lon < 101.0) & (lat > 17.5) & (lat < 23.0) & (noise > 0.1))
            | ((lon > 100.5) & (lon < 108.0) & (lat > 9.0) & (lat < 19.0) & (noise > 0.35))
        )
        qld_sel = in_queensland & (noise > 0.65)
        sel = land_mask & (amz_sel | ca_sel | atl_sel | congo_sel | wafr_sel | maga_sel | sea_sel | phl_sel | indo_sel | qld_sel)

        # Peak strongly at 20 (bin 3), secondary 15 (2) & 25 (4)
        raw_bin = np.full(len(pts), 2.98) + 0.42 * spatial_wave + 0.48 * noise2
        raw_bin += np.where((lon > 96) & (lon < 101) & (lat > 18), 0.75, 0.0)
        raw_bin += np.where((lon > 110) & (lon < 120) & (lat > -3) & (lat < 4), 0.25, 0.0)
        bins = np.clip(np.rint(raw_bin), 1, 5).astype(int)

    elif panel_id == "c":
        # Edge/buffer zone: hollow interior in Amazon and Congo, patchy coastal SE Asia
        amz_ring = (amz_rad > 0.56 + 0.14 * noise) & (amz_rad < 1.24 + 0.10 * noise) & in_amz
        amz_spur = ((lon > -66) & (lon < -50) & (lat > -14) & (lat < -6.5) & (noise > -0.35))
        amz_n = ((lon > -74) & (lon < -54) & (lat > 0.5) & (lat < 8.5) & (noise > 0.05))
        ca_sel = in_ca & (np.abs(lat - (12.5 - 0.55 * (lon + 85.0))) < 2.6) & (lon > -95) & (lon < -77) & (noise > -0.15)
        atl_sel = in_atl & (lon > -44.5) & (lon < -39.0) & (lat > -24.5) & (lat < -15.0) & (noise > 0.65)
        congo_ring = in_congo & (congo_rad > 0.48 + 0.12 * noise) & (congo_rad < 1.04 + 0.08 * noise)
        wafr_sel = in_wafr & (lat < 8.2) & (lon > -12.5) & (lon < 6.5) & (noise > -0.05)
        maga_sel = in_maga & (lon > 47.0) & (lat > -23.0) & (lat < -13.0) & (noise > 0.15)
        sea_sel = valid_sea & (noise > -0.05)
        # Keep PNG slightly sparser on edges like reference
        sea_sel &= ~((lon > 136) & (lon < 149) & (lat > -7.5) & (lat < -2.5) & (noise < 0.75))
        phl_sel = in_phl & (noise > 0.05)
        indo_sel = in_indochina & (
            ((lon > 96.5) & (lon < 101.0) & (lat > 17.5) & (lat < 23.0) & (noise > 0.15))
            | ((lon > 100.5) & (lon < 108.0) & (lat > 9.0) & (lat < 19.0) & (noise > 0.25))
        )
        qld_sel = in_queensland & (noise > 0.55)
        sel = land_mask & (amz_ring | amz_spur | amz_n | ca_sel | atl_sel | congo_ring | wafr_sel | maga_sel | sea_sel | phl_sel | indo_sel | qld_sel)
        # Keep core of Amazon noticeably open
        sel &= ~(in_amz_deep & (amz_rad < 0.48))

        raw_bin = np.full(len(pts), 3.04) + 0.46 * spatial_wave + 0.50 * noise2
        raw_bin += np.where((lon > 96) & (lon < 101) & (lat > 18), 0.72, 0.0)
        bins = np.clip(np.rint(raw_bin), 1, 5).astype(int)

    else:
        # Panel d: Regrowth/succession zone: pronounced thin frontier ring & yellow-green shift
        amz_ring = (amz_rad > 0.66 + 0.14 * noise) & (amz_rad < 1.24 + 0.10 * noise) & in_amz
        amz_east = (lon > -56) & (lon < -46) & (lat > -9.5) & (lat < 2.0) & (noise > -0.2)
        amz_south = (lon > -68) & (lon < -48) & (lat > -16.0) & (lat < -8.0) & (noise > -0.25)
        ca_sel = in_ca & (np.abs(lat - (12.5 - 0.55 * (lon + 85.0))) < 2.6) & (lon > -95) & (lon < -77) & (noise > -0.05)
        atl_sel = in_atl & (lon > -45.0) & (lon < -39.0) & (lat > -24.5) & (lat < -15.0) & (noise > 0.6)
        congo_ring = in_congo & (congo_rad > 0.58 + 0.10 * noise) & (congo_rad < 1.04 + 0.08 * noise)
        wafr_sel = in_wafr & (lat < 8.6) & (lon > -12.5) & (lon < 7.0) & (noise > -0.10)
        maga_sel = in_maga & (lon > 46.8) & (lat > -23.0) & (lat < -13.0) & (noise > 0.05)
        sea_sel = valid_sea & (noise > 0.08)
        sea_sel &= ~((lon > 135) & (lon < 146) & (lat > -6.5) & (lat < -2.8) & (noise < 0.72))
        phl_sel = in_phl & (noise > 0.0)
        indo_sel = in_indochina & (
            ((lon > 96.5) & (lon < 101.0) & (lat > 17.5) & (lat < 23.0) & (noise > 0.2))
            | ((lon > 100.5) & (lon < 108.0) & (lat > 9.0) & (lat < 19.0) & (noise > 0.22))
        )
        sel = land_mask & (amz_ring | amz_east | amz_south | ca_sel | atl_sel | congo_ring | wafr_sel | maga_sel | sea_sel | phl_sel | indo_sel)
        sel &= ~(in_amz_deep & (amz_rad < 0.58))

        # Strongly emerald (15, bin 2) with lime (10, bin 1), teal (20, bin 3), sparse yellow (5, bin 0)
        raw_bin = np.full(len(pts), 2.02) + 0.55 * spatial_wave + 0.52 * noise2
        # Add yellow/lime spots along northern SA, eastern Brazil, West Africa, and Sumatra/Borneo
        raw_bin -= np.where((lon > -66) & (lon < -56) & (lat > 3.5) & (lat < 9.5), 0.85, 0.0)
        raw_bin -= np.where((lon > -54) & (lon < -46) & (lat > -5.5) & (lat < -0.5), 0.55, 0.0)
        raw_bin -= np.where((lon > 97) & (lon < 118) & (lat > -5) & (lat < 5), 0.35, 0.0)
        raw_bin -= np.where(in_wafr, 0.30, 0.0)
        bins = np.clip(np.rint(raw_bin), 0, 4).astype(int)

    return pts[sel], bins[sel]


def build_figure(out_png: Path) -> None:
    colors = _resolve_colors()
    world = _load_world_lonlat()

    # Collect visible basemap polygons intersecting window (-112..162, -37..37)
    visible_polys: list[np.ndarray] = []
    for polys in world.values():
        for poly in polys:
            xmin, ymin = poly.min(axis=0)
            xmax, ymax = poly.max(axis=0)
            if xmax >= -112.0 and xmin <= 162.0 and ymax >= -37.0 and ymin <= 37.0:
                visible_polys.append(poly)

    # Generate regular hex grid covering the tropical belt and mask to actual land polygons
    hex_radius = 1.38
    grid_pts = _build_hex_grid(-105.0, 157.0, -27.0, 25.0, hex_radius)
    land_mask = _land_mask_for_polys(grid_pts, visible_polys)

    # Panels matching Nature Fig 1 structure & proportions (domain-desensitized Chinese labels)
    panels = [
        {
            "id": "a",
            "title": "核心稳态区",
            "n_text": r"$n$ = 23,498,753",
            "hist": [0.000, 0.000, 0.003, 0.085, 0.445, 1.000, 0.605],
        },
        {
            "id": "b",
            "title": "扰动退化区",
            "n_text": r"$n$ = 4,463,879",
            "hist": [0.000, 0.038, 0.320, 1.000, 0.375, 0.032, 0.000],
        },
        {
            "id": "c",
            "title": "边缘缓冲区",
            "n_text": r"$n$ = 8,534,721",
            "hist": [0.000, 0.032, 0.305, 1.000, 0.425, 0.032, 0.000],
        },
        {
            "id": "d",
            "title": "再生演替区",
            "n_text": r"$n$ = 1,079,250",
            "hist": [0.014, 0.255, 1.000, 0.455, 0.024, 0.000, 0.000],
        },
    ]

    # Exact aspect ratio of reference (1861 x 1896 -> AR = 0.9815)
    fig_w, fig_h = 10.0, 10.188
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible full-canvas corner anchor axis so bbox_inches='tight' preserves exact aspect ratio
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=0.1, color="#FEFEFE", zorder=0)

    # Top discrete horizontal legend (tight top-left alignment matching reference)
    ax_leg = fig.add_axes([0.042, 0.968, 0.435, 0.026], frameon=False)
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.set_xticks([])
    ax_leg.set_yticks([])
    ax_leg.text(0.0, 0.50, "高度指标 (m)", va="center", ha="left", fontsize=9.8, color="#111111")
    bin_labels = ["5", "10", "15", "20", "25", "30", "35"]
    x_start = 0.240
    step = 0.106
    for i, (lbl, col) in enumerate(zip(bin_labels, colors)):
        xc = x_start + i * step
        rect = Rectangle((xc, 0.22), 0.036, 0.56, facecolor=col, edgecolor="none")
        ax_leg.add_patch(rect)
        ax_leg.text(xc + 0.045, 0.50, lbl, va="center", ha="left", fontsize=9.5, color="#111111")

    # Geometry matching reference layout (fuller map width & height)
    map_left = 0.042
    map_width = 0.728
    map_height = 0.186
    row_bottoms = [0.742, 0.511, 0.280, 0.049]  # a, b, c, d

    hist_left = 0.795
    hist_width = 0.194
    hist_height = 0.174

    rng = np.random.default_rng(20250655)
    lat_ticks = [-30, -20, -10, 0, 10, 20, 30]
    lat_labels = ["30° S", "20° S", "10° S", "0°", "10° N", "20° N", "30° N"]

    # Pre-build polygon patch list for fast reuse
    for pinfo, y0 in zip(panels, row_bottoms):
        pid = pinfo["id"]

        # Row title & bold panel letter aligned tightly above the map left edge
        fig.text(0.006, y0 + map_height + 0.011, pid, fontsize=12.8, fontweight="bold", ha="left", va="bottom", color="#111111")
        fig.text(0.046, y0 + map_height + 0.012, pinfo["title"], fontsize=10.4, ha="left", va="bottom", color="#111111")

        # Map axis
        ax_m = fig.add_axes([map_left, y0, map_width, map_height], facecolor="#FFFFFF")
        ax_m.set_xlim(-109.0, 156.0)
        ax_m.set_ylim(-34.5, 34.0)
        ax_m.set_aspect("equal", adjustable="box")

        # Draw world basemap polygons (thin grey borders, clean white land)
        border_patches = [Polygon(poly, closed=True) for poly in visible_polys]
        pc_land = PatchCollection(
            border_patches,
            facecolor="#FFFFFF",
            edgecolor="#525658",
            linewidth=0.45,
            zorder=1,
        )
        ax_m.add_collection(pc_land)

        # Draw hexbin data cells
        pts_p, bins_p = _generate_panel_hexes(pid, grid_pts, land_mask, rng)
        hex_patches = [
            RegularPolygon((x, y), numVertices=6, radius=hex_radius * 1.00, orientation=0.0)
            for x, y in pts_p
        ]
        hex_colors = [colors[b] for b in bins_p]
        pc_hex = PatchCollection(
            hex_patches,
            facecolors=hex_colors,
            edgecolors="none",
            linewidths=0.0,
            zorder=2,
        )
        ax_m.add_collection(pc_hex)

        # Re-stroke country borders very lightly on top so coastlines/borders remain readable
        pc_border_top = PatchCollection(
            border_patches,
            facecolor="none",
            edgecolor="#4C5052",
            linewidth=0.28,
            alpha=0.55,
            zorder=3,
        )
        ax_m.add_collection(pc_border_top)

        # Sample count annotation in open ocean north-east of Central America
        ax_m.text(
            -55.0,
            23.8,
            pinfo["n_text"],
            fontsize=9.4,
            color="#111111",
            ha="center",
            va="center",
            zorder=5,
        )

        # Clean frameless map axes with only latitude labels
        for sp in ax_m.spines.values():
            sp.set_visible(False)
        ax_m.set_xticks([])
        ax_m.set_yticks(lat_ticks)
        ax_m.set_yticklabels(lat_labels, fontsize=8.8, color="#1A1A1A")
        ax_m.tick_params(axis="y", length=0, pad=5)

        # Histogram axis on the right
        ax_h = fig.add_axes([hist_left, y0 + 0.005, hist_width, hist_height], facecolor="#FFFFFF")
        xs = np.arange(7)
        vals = np.asarray(pinfo["hist"], dtype=np.float64)
        ax_h.bar(
            xs,
            vals,
            width=0.88,
            color=colors,
            edgecolor="none",
            align="center",
            zorder=2,
        )
        ax_h.set_xlim(-0.62, 6.62)
        ax_h.set_ylim(0.0, 1.07)
        ax_h.set_xticks(xs)
        ax_h.set_xticklabels(bin_labels, fontsize=8.8, color="#1A1A1A")
        ax_h.set_yticks([])
        ax_h.set_xlabel("高度指标 (m)", fontsize=9.0, labelpad=4, color="#111111")
        ax_h.set_ylabel("频数", fontsize=9.0, labelpad=6, color="#111111")
        ax_h.tick_params(axis="x", length=3.0, width=0.8, pad=2.5, color="#1A1A1A")
        ax_h.spines["top"].set_visible(False)
        ax_h.spines["right"].set_visible(False)
        ax_h.spines["left"].set_linewidth(0.85)
        ax_h.spines["left"].set_color("#1A1A1A")
        ax_h.spines["bottom"].set_linewidth(0.85)
        ax_h.spines["bottom"].set_color("#1A1A1A")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
