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
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.spatial import Voronoi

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

# Inlined Natural Earth 110m world coastline polygons (0.2 deg quantized, standalone)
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


def project_albers(lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Albers Equal-Area Conic projection (centered on lon=-96, lat=37.5)."""
    phi1 = np.deg2rad(29.5)
    phi2 = np.deg2rad(45.5)
    phi0 = np.deg2rad(37.5)
    lam0 = np.deg2rad(-96.0)
    phi = np.deg2rad(lat)
    lam = np.deg2rad(lon)
    n = 0.5 * (np.sin(phi1) + np.sin(phi2))
    c = np.cos(phi1) ** 2 + 2.0 * n * np.sin(phi1)
    rho0 = np.sqrt(c - 2.0 * n * np.sin(phi0)) / n
    rho = np.sqrt(np.maximum(c - 2.0 * n * np.sin(phi), 1e-12)) / n
    theta = n * (lam - lam0)
    x = rho * np.sin(theta)
    y = rho0 - rho * np.cos(theta)
    return x, y


# Simplified internal state/province grid borders in (lon, lat) clipped to main land polygon
_STATE_LINES_LONLAT = [
    # West coast / intermountain
    [(-124.8, 46.2), (-123.0, 46.2), (-121.0, 45.6), (-117.0, 46.0)],  # WA/OR
    [(-124.5, 42.0), (-114.0, 42.0), (-111.0, 42.0)],  # OR-ID/CA-NV-UT north
    [(-117.0, 49.0), (-117.0, 46.0), (-116.5, 44.5), (-117.0, 43.8), (-117.0, 42.0)],  # WA/OR-ID
    [(-116.05, 49.0), (-116.05, 48.0), (-115.6, 47.2), (-114.2, 46.6), (-114.5, 45.5), (-113.0, 44.5), (-111.05, 44.5)],  # ID-MT
    [(-120.0, 42.0), (-120.0, 39.0), (-114.6, 35.0)],  # CA-NV
    [(-114.05, 42.0), (-114.05, 37.0)],  # NV-UT
    [(-114.6, 35.0), (-114.6, 36.2), (-114.05, 36.2), (-114.05, 37.0)],  # AZ-NV-CA
    [(-114.05, 37.0), (-109.05, 37.0)],  # UT/AZ
    [(-109.05, 37.0), (-103.0, 37.0), (-94.6, 37.0)],  # CO/NM, KS/OK
    [(-109.05, 41.0), (-102.05, 41.0)],  # CO/WY
    [(-111.05, 45.0), (-111.05, 41.0)],  # WY-ID/UT
    [(-104.05, 49.0), (-104.05, 41.0)],  # MT/WY - ND/SD/NE
    [(-109.05, 41.0), (-109.05, 31.3)],  # UT/AZ - CO/NM
    [(-111.05, 42.0), (-109.05, 41.0)],
    [(-102.05, 41.0), (-102.05, 37.0)],  # CO-NE/KS
    [(-103.0, 37.0), (-103.0, 32.0), (-106.6, 32.0)],  # NM-TX
    [(-103.0, 36.5), (-100.0, 36.5), (-100.0, 34.5), (-94.5, 33.6)],  # OK-TX panhandle + Red River
    [(-104.05, 45.0), (-111.05, 45.0)],  # MT/WY
    [(-104.05, 43.0), (-96.4, 43.0), (-95.3, 40.6), (-89.1, 37.0)],  # SD/NE + Missouri River approx
    [(-104.05, 45.95), (-96.6, 45.95)],  # ND/SD
    [(-102.05, 40.0), (-95.3, 40.0)],  # NE/KS
    [(-96.6, 49.0), (-96.6, 45.3), (-96.4, 43.5)],  # ND/SD-MN
    [(-96.4, 43.5), (-91.2, 43.5)],  # MN/IA
    [(-95.8, 40.6), (-91.4, 40.6)],  # IA/MO
    [(-94.6, 39.1), (-94.6, 36.5)],  # KS/OK-MO/AR
    [(-94.6, 36.5), (-90.1, 36.5), (-89.5, 36.0)],  # MO/AR
    [(-94.05, 33.6), (-94.05, 33.0), (-91.2, 33.0)],  # AR/LA
    [(-94.05, 33.0), (-93.7, 31.0), (-93.85, 29.7)],  # TX/LA Sabine
    # Mississippi River & Great Lakes / Midwest
    [(-92.8, 46.8), (-92.2, 44.5), (-91.2, 43.5), (-90.6, 42.5), (-91.4, 40.6), (-90.2, 38.8), (-89.1, 37.0), (-90.1, 35.1), (-91.2, 33.0), (-91.6, 31.0), (-89.5, 31.0)],
    [(-92.3, 46.7), (-90.0, 46.2), (-88.0, 45.9), (-87.7, 45.1)],  # WI/MI UP
    [(-90.6, 42.5), (-87.8, 42.5)],  # WI/IL
    [(-87.52, 41.7), (-87.52, 38.5), (-88.0, 37.8)],  # IL/IN
    [(-84.8, 41.7), (-87.52, 41.7)],  # MI/IN-OH
    [(-84.8, 41.7), (-84.8, 39.1)],  # IN/OH
    [(-80.52, 42.0), (-80.52, 39.9), (-82.6, 38.4), (-84.8, 39.1)],  # OH-PA/WV/KY
    [(-88.0, 37.8), (-85.8, 38.0), (-84.8, 39.1), (-82.6, 38.4), (-81.9, 37.5)],  # KY north
    [(-89.2, 36.5), (-81.7, 36.5)],  # KY/TN
    [(-90.3, 35.0), (-83.1, 35.0), (-75.5, 36.55)],  # MS/AL/GA/NC/TN
    [(-88.47, 35.0), (-88.47, 30.2)],  # MS/AL
    [(-85.6, 35.0), (-85.0, 32.0), (-84.9, 30.7)],  # AL/GA
    [(-87.5, 31.0), (-84.9, 31.0), (-82.0, 30.7), (-81.4, 30.7)],  # FL north
    [(-83.4, 35.0), (-81.0, 32.0)],  # GA/SC
    [(-84.3, 35.0), (-80.8, 35.2), (-78.5, 33.85)],  # NC/SC
    [(-83.7, 36.55), (-75.5, 36.55)],  # VA/NC
    [(-82.0, 37.5), (-80.5, 37.2), (-79.0, 38.9), (-77.7, 39.3)],  # VA/WV
    [(-80.52, 39.72), (-75.5, 39.72)],  # PA/MD-WV
    [(-79.5, 39.72), (-79.5, 39.2), (-77.7, 39.3), (-76.0, 38.0)],  # MD/WV/VA
    [(-75.79, 39.72), (-75.79, 38.45)],  # MD/DE
    [(-80.52, 42.0), (-75.3, 42.0), (-74.7, 41.3), (-75.5, 39.72)],  # NY/PA + PA/NJ
    [(-74.7, 41.3), (-73.9, 41.0), (-74.1, 40.5)],  # NY/NJ
    [(-73.5, 45.0), (-73.5, 41.0)],  # NY-VT/MA/CT
    [(-73.3, 42.05), (-71.8, 42.05)],  # CT/MA
    [(-71.8, 42.05), (-71.8, 41.3)],  # CT/RI
    [(-72.5, 42.73), (-70.8, 42.85)],  # VT-NH/MA
    [(-71.5, 45.0), (-72.5, 42.73)],  # VT/NH
    [(-71.05, 45.3), (-70.7, 43.07)],  # NH/ME
    [(-79.8, 43.2), (-79.0, 42.8)],  # NY/ON
    [(-89.5, 46.8), (-89.5, 45.8)],  # slight MI detail
    [(-84.5, 45.8), (-84.2, 45.3)],
]


def _resolve_bin_colors() -> list[str]:
    """Return 9 discrete hex colors matching the source, or recolor under env hooks."""
    default_bins = [
        "#FFFFE5", "#FFF7BC", "#FEE391", "#FEC44F",
        "#FE9929", "#EC7014", "#CC4C02", "#993404", "#662506",
    ]
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        vals = np.linspace(0.06, 0.96, 9)
        return [matplotlib.colors.to_hex(cmap(v)) for v in vals]

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cus = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_pal or env_cus:
        pal = get_palette("auto")
        if len(pal) >= 2:
            # Build a smooth high-contrast sequential ramp from light tint to deep palette color
            c_low = "#F2F7F4"
            stops = [c_low] + list(pal[:min(len(pal), 5)])
            cmap = LinearSegmentedColormap.from_list("nma_recolor", stops, N=256)
            vals = np.linspace(0.06, 0.97, 9)
            return [matplotlib.colors.to_hex(cmap(v)) for v in vals]
    return default_bins


def _gauss_blob(lon: np.ndarray, lat: np.ndarray, lon0: float, lat0: float,
                slon: float, slat: float, amp: float, angle_deg: float = 0.0) -> np.ndarray:
    th = np.deg2rad(angle_deg)
    dx = lon - lon0
    dy = lat - lat0
    u = dx * np.cos(th) + dy * np.sin(th)
    v = -dx * np.sin(th) + dy * np.cos(th)
    return amp * np.exp(-0.5 * ((u / slon) ** 2 + (v / slat) ** 2))


def _evaluate_panel_field(panel_key: str, lon: np.ndarray, lat: np.ndarray, seed_noise: np.ndarray) -> np.ndarray:
    """Evaluate smooth continuous risk score in [0, 9] matching each panel's spatial pattern."""
    z = np.zeros_like(lon, dtype=np.float64)

    if panel_key == "a":
        # Wildfire - Historical rates only (10% mean)
        z += _gauss_blob(lon, lat, -115.2, 45.1, 1.15, 1.1, 8.6, -15)   # Central ID dark hotspot
        z += _gauss_blob(lon, lat, -111.0, 47.0, 3.6, 1.9, 2.7, 0)      # MT
        z += _gauss_blob(lon, lat, -106.0, 45.8, 3.2, 2.5, 3.2, -10)    # WY/MT/SD
        z += _gauss_blob(lon, lat, -101.8, 41.2, 2.5, 4.8, 2.8, 4)      # Western Plains strip
        z += _gauss_blob(lon, lat, -100.5, 36.2, 2.4, 2.6, 2.2, -5)     # KS/OK/TX panhandle
        z += _gauss_blob(lon, lat, -108.6, 33.6, 2.2, 1.8, 4.4, -20)    # SW NM/SE AZ
        z += _gauss_blob(lon, lat, -110.8, 37.6, 2.4, 2.0, 1.6, 15)     # UT/AZ
        z += _gauss_blob(lon, lat, -120.8, 40.5, 1.6, 2.5, 3.0, 20)     # N CA / OR
        z += _gauss_blob(lon, lat, -119.0, 35.6, 1.6, 2.3, 3.5, 32)     # Sierra / S CA
        z += _gauss_blob(lon, lat, -122.4, 43.2, 1.5, 1.9, 1.3, 10)     # OR Cascades
        z += _gauss_blob(lon, lat, -91.5, 36.5, 3.0, 2.4, 0.9, 15)      # Ozarks light
        z += _gauss_blob(lon, lat, -80.5, 35.0, 4.5, 2.5, 0.6, 30)      # SE slight
        z += _gauss_blob(lon, lat, -98.0, 31.0, 3.5, 2.5, -1.2, 0)      # S TX low
        z += _gauss_blob(lon, lat, -90.0, 42.5, 6.0, 4.0, -1.2, 0)      # Midwest very low
        z += _gauss_blob(lon, lat, -76.0, 42.0, 6.0, 4.5, -1.3, 0)      # Northeast very low

    elif panel_key == "b":
        # Wildfire - With climate change (33% mean)
        z += _gauss_blob(lon, lat, -115.2, 45.2, 1.4, 1.3, 8.9, -15)    # Central ID dark
        z += _gauss_blob(lon, lat, -108.0, 46.8, 4.5, 2.4, 7.8, -5)     # N Plains/MT/ND dark brown
        z += _gauss_blob(lon, lat, -102.2, 46.2, 2.6, 3.0, 7.5, 5)      # ND/SD dark
        z += _gauss_blob(lon, lat, -101.6, 40.0, 2.5, 5.2, 7.2, 8)      # NE/KS dark spine
        z += _gauss_blob(lon, lat, -101.2, 33.8, 3.0, 3.8, 8.4, -10)    # W TX / OK dark brown
        z += _gauss_blob(lon, lat, -108.5, 33.3, 3.2, 2.0, 7.8, -15)    # S AZ / S NM dark brown
        z += _gauss_blob(lon, lat, -104.2, 31.8, 2.3, 2.1, 6.8, -20)    # W TX trans-pecos
        z += _gauss_blob(lon, lat, -95.0, 35.4, 2.2, 2.0, 6.4, 20)      # E OK / AR Ouachita
        z += _gauss_blob(lon, lat, -121.0, 43.4, 1.9, 4.0, 5.6, 12)     # OR / N CA
        z += _gauss_blob(lon, lat, -119.8, 36.8, 1.9, 3.8, 6.3, 28)     # CA Sierra / Central
        z += _gauss_blob(lon, lat, -116.8, 33.6, 1.8, 1.6, 4.4, 20)     # S CA
        z += _gauss_blob(lon, lat, -111.5, 39.2, 2.5, 2.4, 4.2, 15)     # UT
        z += _gauss_blob(lon, lat, -116.5, 40.0, 2.3, 2.4, 3.2, -5)     # NV milder
        z += _gauss_blob(lon, lat, -85.8, 30.8, 4.8, 1.6, 5.0, 10)      # Gulf Coast AL/FL/GA
        z += _gauss_blob(lon, lat, -81.0, 27.6, 1.3, 2.6, 5.2, 15)      # FL peninsula / Everglades
        z += _gauss_blob(lon, lat, -78.2, 36.8, 3.2, 1.8, 5.8, 36)      # VA/NC/MD corridor
        z += _gauss_blob(lon, lat, -81.2, 33.2, 3.4, 1.6, 4.5, 25)      # GA/SC coastal
        z += _gauss_blob(lon, lat, -87.0, 41.5, 5.5, 4.0, -1.8, 0)      # Midwest low
        z += _gauss_blob(lon, lat, -74.5, 43.5, 4.5, 3.5, -1.9, 0)      # Northeast low
        z += _gauss_blob(lon, lat, -96.5, 38.0, 2.2, 3.0, -1.4, 0)      # E KS/W MO dip
        z += _gauss_blob(lon, lat, -106.5, 40.5, 2.0, 2.2, -2.0, 0)     # CO Rockies dip

    elif panel_key == "c":
        # Drought - Historical rates only (19% mean)
        z += _gauss_blob(lon, lat, -89.8, 39.8, 2.8, 3.2, 4.6, -12)     # IL/IN/MO Midwest orange
        z += _gauss_blob(lon, lat, -86.8, 44.8, 2.4, 2.2, 4.9, 10)      # N WI / MI UP
        z += _gauss_blob(lon, lat, -91.6, 43.4, 2.4, 2.8, 3.8, 10)      # IA / MN / WI
        z += _gauss_blob(lon, lat, -91.8, 32.8, 2.5, 2.9, 4.2, -20)     # AR / LA / MS
        z += _gauss_blob(lon, lat, -84.2, 36.2, 3.8, 2.6, 2.8, 25)      # KY/TN/AL/GA
        z += _gauss_blob(lon, lat, -81.8, 31.8, 3.2, 2.2, 2.8, 15)      # GA/SC/FL
        z += _gauss_blob(lon, lat, -98.8, 32.2, 3.4, 3.0, 2.4, -10)     # TX central
        z += _gauss_blob(lon, lat, -105.5, 35.0, 2.8, 2.6, 2.6, -10)    # NM / CO
        z += _gauss_blob(lon, lat, -110.5, 38.0, 2.6, 2.4, 1.5, 0)      # UT
        z += _gauss_blob(lon, lat, -119.8, 37.5, 1.4, 3.2, 3.2, 28)     # CA Sierra
        z += _gauss_blob(lon, lat, -117.2, 33.8, 1.5, 1.4, 2.5, 20)     # S CA
        z += _gauss_blob(lon, lat, -114.5, 43.8, 2.4, 2.1, 1.5, 0)      # ID
        z += _gauss_blob(lon, lat, -111.5, 46.5, 5.0, 2.5, -1.4, 0)     # MT low
        z += _gauss_blob(lon, lat, -75.0, 42.5, 5.0, 3.5, -1.2, 0)      # NE low

    elif panel_key == "d":
        # Drought - With climate change (21% mean)
        z += _gauss_blob(lon, lat, -99.8, 29.8, 2.5, 2.4, 7.8, -18)     # S TX dark brown hotspot
        z += _gauss_blob(lon, lat, -104.2, 31.8, 2.4, 2.2, 6.0, -15)    # W TX / SE NM
        z += _gauss_blob(lon, lat, -95.2, 31.5, 2.4, 2.4, 5.2, 10)      # E TX / W LA
        z += _gauss_blob(lon, lat, -89.8, 39.4, 2.8, 3.2, 4.7, -12)     # IL/IN/MO
        z += _gauss_blob(lon, lat, -87.2, 44.6, 2.2, 2.0, 4.3, 10)      # N WI / MI UP
        z += _gauss_blob(lon, lat, -91.8, 34.2, 2.4, 2.2, 3.6, -15)     # AR/MS
        z += _gauss_blob(lon, lat, -106.5, 34.8, 2.6, 2.4, 3.4, -10)    # NM / AZ
        z += _gauss_blob(lon, lat, -120.2, 37.5, 1.3, 3.2, 3.8, 28)     # CA Sierra
        z += _gauss_blob(lon, lat, -117.2, 33.8, 1.4, 1.4, 3.1, 20)     # S CA
        z += _gauss_blob(lon, lat, -101.8, 40.5, 3.0, 4.0, 2.0, 0)      # Plains mild
        z += _gauss_blob(lon, lat, -82.5, 32.5, 3.4, 2.4, 2.3, 15)      # GA/SC
        z += _gauss_blob(lon, lat, -113.0, 45.8, 5.5, 3.0, -1.7, 0)     # N Rockies low
        z += _gauss_blob(lon, lat, -75.0, 42.5, 5.0, 3.5, -1.5, 0)      # NE low

    elif panel_key == "e":
        # Insects - Historical rates only (23% mean)
        z += _gauss_blob(lon, lat, -114.8, 45.4, 2.0, 1.7, 8.8, -15)    # Central ID / MT dark brown
        z += _gauss_blob(lon, lat, -110.8, 44.6, 1.7, 1.5, 7.6, -10)    # Yellowstone / WY dark
        z += _gauss_blob(lon, lat, -106.2, 39.2, 1.5, 2.7, 7.5, -10)    # CO Rockies dark spine
        z += _gauss_blob(lon, lat, -106.5, 35.8, 1.7, 2.0, 5.9, -10)    # N NM / S CO
        z += _gauss_blob(lon, lat, -104.5, 43.2, 2.8, 2.0, 4.2, 5)      # E WY / Black Hills SD
        z += _gauss_blob(lon, lat, -111.5, 40.2, 1.9, 2.3, 3.8, 10)     # UT Wasatch
        z += _gauss_blob(lon, lat, -119.5, 45.2, 2.1, 2.8, 3.4, 15)     # OR / WA Cascades
        z += _gauss_blob(lon, lat, -119.8, 37.6, 1.5, 3.0, 4.2, 25)     # CA Sierra
        z += _gauss_blob(lon, lat, -110.8, 34.0, 1.9, 1.5, 3.4, -15)    # AZ Mogollon
        z += _gauss_blob(lon, lat, -81.8, 36.8, 2.8, 1.5, 5.2, 34)      # Central Appalachians
        z += _gauss_blob(lon, lat, -88.2, 44.2, 2.2, 1.8, 3.4, 10)      # WI / MI patch
        z += _gauss_blob(lon, lat, -75.0, 44.0, 2.2, 1.8, 2.9, 20)      # Adirondacks / VT
        z += _gauss_blob(lon, lat, -95.0, 37.0, 5.0, 4.5, -1.7, 0)      # Plains low
        z += _gauss_blob(lon, lat, -85.0, 31.0, 5.5, 3.0, -1.5, 0)      # Deep South low

    elif panel_key == "f":
        # Insects - With climate change (25% mean)
        z += _gauss_blob(lon, lat, -113.8, 45.6, 2.1, 1.8, 8.9, -10)    # ID/MT dark brown
        z += _gauss_blob(lon, lat, -110.2, 44.2, 1.7, 1.7, 6.9, -10)    # WY dark
        z += _gauss_blob(lon, lat, -106.4, 39.2, 1.6, 2.8, 8.4, -10)    # CO Rockies dark
        z += _gauss_blob(lon, lat, -106.4, 35.4, 1.8, 2.2, 6.6, -10)    # NM dark orange
        z += _gauss_blob(lon, lat, -104.2, 42.8, 3.0, 2.1, 4.9, 5)      # WY/SD/NE
        z += _gauss_blob(lon, lat, -111.5, 40.0, 2.0, 2.3, 4.5, 10)     # UT
        z += _gauss_blob(lon, lat, -119.8, 37.8, 1.6, 3.4, 5.8, 25)     # CA Sierra stronger
        z += _gauss_blob(lon, lat, -117.2, 34.0, 1.5, 1.5, 3.9, 20)     # S CA
        z += _gauss_blob(lon, lat, -110.6, 34.2, 2.0, 1.5, 4.3, -15)    # AZ
        z += _gauss_blob(lon, lat, -81.8, 36.8, 2.9, 1.6, 5.8, 34)      # Appalachians
        z += _gauss_blob(lon, lat, -88.2, 44.2, 2.0, 1.6, 2.9, 10)      # WI/MI
        z += _gauss_blob(lon, lat, -71.5, 44.5, 2.0, 1.8, 3.1, 15)      # ME/NH/VT
        z += _gauss_blob(lon, lat, -95.0, 37.5, 5.0, 4.5, -1.6, 0)      # Plains low
        z += _gauss_blob(lon, lat, -84.0, 31.0, 5.5, 3.0, -1.4, 0)      # Deep South low

    # Add moderate deterministic organic regional variation so neighboring polygons step naturally
    z = z + 1.25 * seed_noise
    return np.clip(z, 0.0, 8.999)


def _subdivide_organic_edge(p0: np.ndarray, p1: np.ndarray, key_seed: int) -> list[np.ndarray]:
    """Subdivide a Voronoi edge deterministically with gentle organic meanders."""
    d = p1 - p0
    length = float(np.hypot(d[0], d[1]))
    if length < 1e-5:
        return [p0, p1]
    n_seg = max(4, min(11, int(length / 0.010)))
    t = np.linspace(0.0, 1.0, n_seg + 1)
    perp = np.array([-d[1] / length, d[0] / length])
    rng = np.random.default_rng(key_seed)
    env = np.sin(np.pi * t)
    # Smooth three-harmonic wiggle shared identically by both adjacent polygons
    ph1 = rng.uniform(0, 2 * np.pi)
    ph2 = rng.uniform(0, 2 * np.pi)
    ph3 = rng.uniform(0, 2 * np.pi)
    amp = 0.145 * length * env
    offset = amp * (
        0.55 * np.sin(2.0 * np.pi * t + ph1)
        + 0.30 * np.sin(4.0 * np.pi * t + ph2)
        + 0.15 * np.sin(6.0 * np.pi * t + ph3)
    )
    pts = p0[None, :] + t[:, None] * d[None, :] + offset[:, None] * perp[None, :]
    return [pts[i] for i in range(len(pts))]


def _build_ecoregion_polygons(conus_xy: np.ndarray) -> tuple[list[np.ndarray], np.ndarray, np.ndarray]:
    """Build ~260 organic ecoregion-like Voronoi cells covering the CONUS bounding box."""
    rng = np.random.default_rng(20250915)
    xmin, xmax = float(conus_xy[:, 0].min()), float(conus_xy[:, 0].max())
    ymin, ymax = float(conus_xy[:, 1].min()), float(conus_xy[:, 1].max())
    pad_x = 0.12 * (xmax - xmin)
    pad_y = 0.16 * (ymax - ymin)

    # Finer stratified jittered seeds across a 28 x 16 grid inside padded extent
    gx = np.linspace(xmin - pad_x, xmax + pad_x, 29)
    gy = np.linspace(ymin - pad_y, ymax + pad_y, 17)
    seeds = []
    for i in range(len(gx) - 1):
        for j in range(len(gy) - 1):
            sx = rng.uniform(gx[i] + 0.12 * (gx[i + 1] - gx[i]), gx[i + 1] - 0.12 * (gx[i + 1] - gx[i]))
            sy = rng.uniform(gy[j] + 0.12 * (gy[j + 1] - gy[j]), gy[j + 1] - 0.12 * (gy[j + 1] - gy[j]))
            seeds.append((sx, sy))
    # Extra far outer ring so every interior cell is bounded
    for ang in np.linspace(0, 2 * np.pi, 24, endpoint=False):
        seeds.append((0.5 * (xmin + xmax) + 1.8 * (xmax - xmin) * np.cos(ang),
                      0.5 * (ymin + ymax) + 1.8 * (ymax - ymin) * np.sin(ang)))
    pts = np.asarray(seeds, dtype=np.float64)
    vor = Voronoi(pts)

    # Inverse Albers approx via pre-evaluated grid lookup for fast accurate lon/lat centroids
    glon, glat = np.meshgrid(np.linspace(-126.0, -65.0, 62), np.linspace(23.0, 51.0, 30))
    gx_al, gy_al = project_albers(glon.ravel(), glat.ravel())

    polys: list[np.ndarray] = []
    c_lon: list[float] = []
    c_lat: list[float] = []

    edge_cache: dict[tuple[int, int], list[np.ndarray]] = {}
    for idx, region_idx in enumerate(vor.point_region):
        reg = vor.regions[region_idx]
        if not reg or -1 in reg:
            continue
        # Only keep cells intersecting the CONUS extent
        cx, cy = pts[idx]
        if cx < xmin - 0.08 * (xmax - xmin) or cx > xmax + 0.08 * (xmax - xmin):
            continue
        if cy < ymin - 0.10 * (ymax - ymin) or cy > ymax + 0.10 * (ymax - ymin):
            continue

        verts_org: list[np.ndarray] = []
        m = len(reg)
        for k in range(m):
            v0, v1 = reg[k], reg[(k + 1) % m]
            key = (v0, v1) if v0 < v1 else (v1, v0)
            if key not in edge_cache:
                seed_k = (key[0] * 73856093 ^ key[1] * 19349663) & 0x7FFFFFFF
                edge_cache[key] = _subdivide_organic_edge(vor.vertices[key[0]], vor.vertices[key[1]], seed_k)
            seg = edge_cache[key] if v0 < v1 else list(reversed(edge_cache[key]))
            verts_org.extend(seg[:-1])
        poly = np.asarray(verts_org, dtype=np.float64)
        polys.append(poly)

        # Map centroid (cx, cy) back to nearest (lon, lat)
        nn = int(np.argmin((gx_al - cx) ** 2 + (gy_al - cy) ** 2))
        c_lon.append(float(glon.ravel()[nn]))
        c_lat.append(float(glat.ravel()[nn]))

    return polys, np.asarray(c_lon), np.asarray(c_lat)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    world = load_world_lonlat()
    usa_rings = world["USA"]
    # Largest lon-spanning ring in [-125, -66], [24, 50] is the contiguous US mainland
    conus_lonlat = max(
        (r for r in usa_rings if r[:, 0].min() > -130.0 and r[:, 1].max() < 52.0),
        key=len,
    )
    cx_raw, cy_raw = project_albers(conus_lonlat[:, 0], conus_lonlat[:, 1])
    conus_xy = np.column_stack([cx_raw, cy_raw])

    # Neighboring Canada / Mexico faint context coastlines (as in original corners)
    neighbor_lines: list[np.ndarray] = []
    for code in ("CAN", "MEX"):
        for ring in world.get(code, []):
            mask = (ring[:, 0] > -132.0) & (ring[:, 0] < -60.0) & (ring[:, 1] > 20.0) & (ring[:, 1] < 54.0)
            if mask.sum() < 2:
                continue
            # Split into contiguous segments
            idx_true = np.where(mask)[0]
            splits = np.where(np.diff(idx_true) > 1)[0] + 1
            for grp in np.split(idx_true, splits):
                if len(grp) >= 2:
                    px, py = project_albers(ring[grp, 0], ring[grp, 1])
                    neighbor_lines.append(np.column_stack([px, py]))

    # State border polylines in Albers space
    state_lines_xy: list[np.ndarray] = []
    for seg in _STATE_LINES_LONLAT:
        arr = np.asarray(seg, dtype=np.float64)
        # Densify lines so Albers curvature is exact
        dense = []
        for i in range(len(arr) - 1):
            t = np.linspace(0.0, 1.0, 10, endpoint=(i == len(arr) - 2))
            dense.append(arr[i][None, :] * (1.0 - t[:, None]) + arr[i + 1][None, :] * t[:, None])
        d_arr = np.vstack(dense)
        px, py = project_albers(d_arr[:, 0], d_arr[:, 1])
        state_lines_xy.append(np.column_stack([px, py]))

    # Build shared organic ecoregion polygons across CONUS
    polys, c_lon, c_lat = _build_ecoregion_polygons(conus_xy)
    rng_noise = np.random.default_rng(7711)
    shared_noise = rng_noise.normal(0.0, 0.55, size=len(polys))

    bin_colors = _resolve_bin_colors()
    cmap = ListedColormap(bin_colors)
    norm = BoundaryNorm(np.arange(0, 10, 1), cmap.N)

    # Panel limits tightly padded around CONUS Albers extent so maps fill full column width
    xmin, xmax = float(conus_xy[:, 0].min()), float(conus_xy[:, 0].max())
    ymin, ymax = float(conus_xy[:, 1].min()), float(conus_xy[:, 1].max())
    dx = xmax - xmin
    dy = ymax - ymin
    xlim = (xmin - 0.020 * dx, xmax + 0.020 * dx)
    ylim = (ymin - 0.022 * dy, ymax + 0.022 * dy)

    # Exact target aspect ratio matching source 1515x1480 (AR=1.024)
    fig = plt.figure(figsize=(10.2, 9.96), facecolor="#FFFFFF")

    # Invisible full-figure frame anchor locks bbox_inches="tight" to exact source aspect ratio
    fig.add_artist(plt.Rectangle(
        (0.0005, 0.0005), 0.999, 0.999,
        transform=fig.transFigure, fill=False, edgecolor="#FFFFFF", linewidth=0.2, zorder=0,
    ))

    # Column headers (normal weight avoids Microsoft YaHei medium fallback warning)
    fig.text(0.252, 0.977, "仅历史基准速率", ha="center", va="center", fontsize=12.6, fontweight="normal", color="#111111")
    fig.text(0.748, 0.977, "叠加环境变化情景", ha="center", va="center", fontsize=12.6, fontweight="normal", color="#111111")

    panel_specs = [
        ("a", 0, 0, "野火扰动", "10%"),
        ("b", 0, 1, "野火扰动", "33%"),
        ("c", 1, 0, "干旱胁迫", "19%"),
        ("d", 1, 1, "干旱胁迫", "21%"),
        ("e", 2, 0, "虫害侵扰", "23%"),
        ("f", 2, 1, "虫害侵扰", "25%"),
    ]

    row_bottoms = [0.668, 0.376, 0.084]
    row_h = 0.268
    col_lefts = [0.009, 0.505]
    col_w = 0.486

    for pkey, r_idx, c_idx, ptitle, pmean in panel_specs:
        left = col_lefts[c_idx]
        bottom = row_bottoms[r_idx]
        ax = fig.add_axes([left, bottom, col_w, row_h])
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect("equal", adjustable="box")
        ax.axis("off")

        # Faint neighboring coastline context (CAN / MEX) outside CONUS
        if neighbor_lines:
            nc = LineCollection(neighbor_lines, colors="#D2D2D2", linewidths=0.55, zorder=1)
            ax.add_collection(nc)

        # Clip patch from CONUS outline
        clip_path = MplPath(conus_xy)
        clip_patch = PathPatch(clip_path, transform=ax.transData, facecolor="none", edgecolor="none")
        ax.add_patch(clip_patch)

        # Evaluate panel-specific field & bin into 0..8
        p_noise = shared_noise + np.random.default_rng(ord(pkey) * 97).normal(0.0, 0.35, size=len(polys))
        vals = _evaluate_panel_field(pkey, c_lon, c_lat, p_noise)
        bin_idx = np.clip(np.floor(vals).astype(int), 0, 8)
        face_colors = [bin_colors[b] for b in bin_idx]

        # Draw organic ecoregions clipped cleanly inside CONUS
        pc = PolyCollection(
            polys,
            facecolors=face_colors,
            edgecolors="#C8C5B6",
            linewidths=0.28,
            zorder=2,
        )
        pc.set_clip_path(clip_patch)
        ax.add_collection(pc)

        # Draw internal state lines clipped to CONUS
        sc = LineCollection(state_lines_xy, colors="#1F1F1F", linewidths=0.60, zorder=3)
        sc.set_clip_path(clip_patch)
        ax.add_collection(sc)

        # Crisp outer CONUS shoreline outline
        ax.plot(conus_xy[:, 0], conus_xy[:, 1], color="#1A1A1A", linewidth=0.76, zorder=4)

        # Panel title centered just above map
        title_y = bottom + row_h + 0.008
        if r_idx == 0:
            title_y = bottom + row_h + 0.010
        fig.text(left + col_w * 0.50, title_y, ptitle, ha="center", va="center", fontsize=11.8, color="#111111")

        # Bold panel letter (a..f) at top-left
        letter_y = 0.978 if r_idx == 0 else (bottom + row_h + 0.018)
        fig.text(left + 0.002, letter_y, pkey, ha="left", va="center", fontsize=15.0, fontweight="bold", color="#111111")

        # Bottom-left mean summary inside panel area
        ax.text(
            0.032, 0.048, f"{pmean}\n全域均值",
            transform=ax.transAxes,
            ha="left", va="bottom",
            fontsize=11.2,
            linespacing=1.22,
            color="#111111",
            zorder=6,
        )

    # Bottom discrete horizontal colorbar (9 bins, 10 evenly spaced ticks: 0,10,20,30,40,50,60,70,80,100)
    cax = fig.add_axes([0.252, 0.030, 0.525, 0.0115])
    cb_img = np.arange(9, dtype=float).reshape(1, 9)
    cax.imshow(cb_img, aspect="auto", cmap=cmap, norm=norm, extent=[0, 9, 0, 1], interpolation="nearest")
    cax.set_yticks([])
    cax.set_xticks(np.arange(10))
    cax.set_xticklabels(["0", "10", "20", "30", "40", "50", "60", "70", "80", "100"], fontsize=10.8, color="#111111")
    cax.tick_params(axis="x", which="major", length=5.0, width=0.8, pad=5.0, color="#222222", direction="out")
    for spine in cax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.75)
        spine.set_edgecolor("#222222")
    fig.text(0.5145, 0.056, "逆转概率 (%)", ha="center", va="center", fontsize=11.8, color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
