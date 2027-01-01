# -*- coding: utf-8 -*-
import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.path import Path as MplPath
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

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

# Inlined Natural Earth 110m world boundary polygons (standalone, zero external deps)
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


def _resolve_colors() -> dict:
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor = bool(cmap_env or pal_env or custom_env)

    # Default colors matched directly to reference image
    choro = ["#FFFFFF", "#DCE8F4", "#84B9DA", "#347FB8", "#1F3F6B"]
    pie_colors = ["#B8AF46", "#D16BEE", "#6AC8C2"]
    hl_colors = ["#F3FA5E", "#F5AE6C", "#E58E8C", "#BE5AA8", "#7D3AB8", "#4A4FA6"]
    lake_color = "#9CEBE8"
    lake_text = "#2DA59D"
    river_color = "#4C8AD8"
    river_text = "#3A74BC"

    if recolor:
        if cmap_env:
            cm = plt.get_cmap(cmap_env)
            choro = [matplotlib.colors.to_hex(cm(v)) for v in [0.06, 0.28, 0.52, 0.74, 0.94]]
            pie_colors = [matplotlib.colors.to_hex(cm(v)) for v in [0.85, 0.45, 0.20]]
            hl_colors = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.18, 0.95, 6)]
            lake_color = matplotlib.colors.to_hex(cm(0.25))
            lake_text = matplotlib.colors.to_hex(cm(0.65))
            river_color = matplotlib.colors.to_hex(cm(0.70))
            river_text = matplotlib.colors.to_hex(cm(0.85))
        else:
            pal = get_palette("auto")
            if len(pal) < 6:
                pal = (list(pal) * 3)[:6]
            ramp_cm = LinearSegmentedColormap.from_list(
                "custom_ramp", ["#FFFFFF", pal[0], pal[1], pal[2]]
            )
            choro = [matplotlib.colors.to_hex(ramp_cm(v)) for v in [0.08, 0.32, 0.56, 0.78, 0.98]]
            pie_colors = [pal[1], pal[2], pal[0]]
            hl_cm = LinearSegmentedColormap.from_list(
                "hl_ramp", [pal[3], pal[0], pal[1], pal[2]]
            )
            hl_colors = [matplotlib.colors.to_hex(hl_cm(v)) for v in np.linspace(0.05, 0.95, 6)]
            lake_color = matplotlib.colors.to_hex(
                LinearSegmentedColormap.from_list("lk", ["#FFFFFF", pal[4]])(0.55)
            )
            lake_text = pal[4]
            river_color = pal[5 % len(pal)]
            river_text = pal[5 % len(pal)]

    return {
        "choro": choro,
        "pie": pie_colors,
        "hl": hl_colors,
        "lake": lake_color,
        "lake_text": lake_text,
        "river": river_color,
        "river_text": river_text,
    }


def _smooth_closed(poly: np.ndarray, n_sub: int = 2) -> np.ndarray:
    """Gentle subdivision so the 110m boundary looks crisp without harsh kinks."""
    p = poly.copy()
    if np.allclose(p[0], p[-1]):
        p = p[:-1]
    for _ in range(n_sub):
        new_p = np.zeros((len(p) * 2, 2))
        for i in range(len(p)):
            a = p[i]
            b = p[(i + 1) % len(p)]
            new_p[2 * i] = 0.75 * a + 0.25 * b
            new_p[2 * i + 1] = 0.25 * a + 0.75 * b
        p = new_p
    return np.vstack([p, p[0]])


def _draw_scale_bar(ax, lon0: float, lat0: float):
    """Draw alternating black-and-white 0 - 250 - 500 km scale bar."""
    # ~111 km per degree longitude near equator
    seg = 250.0 / 111.0
    h = 0.28
    ax.add_patch(
        mpatches.Rectangle((lon0, lat0), seg, h, facecolor="#1A1A1A", edgecolor="#1A1A1A", lw=0.8, zorder=20)
    )
    ax.add_patch(
        mpatches.Rectangle((lon0 + seg, lat0), seg, h, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.8, zorder=20)
    )
    for x, lbl in [(lon0, "0"), (lon0 + seg, "250"), (lon0 + 2 * seg, "500 km")]:
        ax.text(
            x, lat0 + h + 0.22, lbl, fontsize=7.6, color="#1F2429",
            ha="center", va="bottom", fontweight="normal", zorder=21,
        )


def _draw_compass(ax, cx: float, cy: float, r: float = 0.86):
    """Crisp 8-point nautical compass rose with North label."""
    circ_out = mpatches.Circle((cx, cy), r, facecolor="none", edgecolor="#1E2226", lw=1.0, zorder=20)
    circ_in = mpatches.Circle((cx, cy), r * 0.82, facecolor="none", edgecolor="#1E2226", lw=0.6, zorder=20)
    ax.add_patch(circ_out)
    ax.add_patch(circ_in)
    # Cardinal points
    angles_deg = [90, 0, -90, 180]
    for a_deg in angles_deg:
        a = np.deg2rad(a_deg)
        tip = np.array([cx + r * 1.18 * np.cos(a), cy + r * 1.18 * np.sin(a)])
        left = np.array([cx + r * 0.26 * np.cos(a + np.pi / 2), cy + r * 0.26 * np.sin(a + np.pi / 2)])
        right = np.array([cx + r * 0.26 * np.cos(a - np.pi / 2), cy + r * 0.26 * np.sin(a - np.pi / 2)])
        mid = np.array([cx, cy])
        ax.add_patch(mpatches.Polygon([mid, left, tip], facecolor="#1E2226", edgecolor="#1E2226", lw=0.4, zorder=21))
        ax.add_patch(mpatches.Polygon([mid, tip, right], facecolor="#FFFFFF", edgecolor="#1E2226", lw=0.4, zorder=21))
    # Intercardinal points
    for a_deg in [45, -45, -135, 135]:
        a = np.deg2rad(a_deg)
        tip = np.array([cx + r * 0.72 * np.cos(a), cy + r * 0.72 * np.sin(a)])
        left = np.array([cx + r * 0.16 * np.cos(a + np.pi / 2), cy + r * 0.16 * np.sin(a + np.pi / 2)])
        right = np.array([cx + r * 0.16 * np.cos(a - np.pi / 2), cy + r * 0.16 * np.sin(a - np.pi / 2)])
        mid = np.array([cx, cy])
        ax.add_patch(mpatches.Polygon([mid, left, tip], facecolor="#1E2226", edgecolor="#1E2226", lw=0.35, zorder=20.5))
        ax.add_patch(mpatches.Polygon([mid, tip, right], facecolor="#FFFFFF", edgecolor="#1E2226", lw=0.35, zorder=20.5))
    ax.text(
        cx, cy + r * 1.32, "N", fontsize=9.2, fontweight="bold", color="#1E2226",
        ha="center", va="bottom", zorder=22,
    )


def _draw_pie(ax, cx: float, cy: float, radius: float, fracs: tuple[float, float, float], colors: list[str]):
    """Draw a compact proportional pie chart directly in data coordinates."""
    total = sum(fracs)
    if total <= 0:
        return
    ang = 90.0
    for f, col in zip(fracs, colors):
        if f <= 0:
            continue
        sweep = 360.0 * (f / total)
        wedge = mpatches.Wedge(
            (cx, cy), radius, ang - sweep, ang,
            facecolor=col, edgecolor="#3F4750", linewidth=0.32, zorder=15,
        )
        ax.add_patch(wedge)
        ang -= sweep


def _build_lakes() -> list[tuple[str, np.ndarray, tuple[float, float], str]]:
    """Generic inland water bodies positioned along the east/south/west borders."""
    def _ell(cx, cy, rx, ry, rot_deg, n=48, wob=0.08, seed=0):
        rng = np.random.default_rng(seed)
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        rr = 1.0 + wob * np.sin(3 * th + rng.uniform(0, 6)) + 0.05 * np.cos(5 * th)
        x = rx * rr * np.cos(th)
        y = ry * rr * np.sin(th)
        a = np.deg2rad(rot_deg)
        xr = x * np.cos(a) - y * np.sin(a) + cx
        yr = x * np.sin(a) + y * np.cos(a) + cy
        return np.column_stack([xr, yr])

    tanganyika = np.array([
        [29.10, -3.32], [29.38, -3.50], [29.55, -4.45], [29.75, -5.25],
        [30.00, -6.05], [30.35, -6.85], [30.72, -7.70], [31.12, -8.52],
        [31.02, -8.82], [30.62, -8.62], [30.38, -7.90], [29.85, -7.05],
        [29.40, -6.25], [29.12, -5.40], [29.02, -4.55], [29.05, -3.85],
    ])
    return [
        ("水域 L1", _ell(30.92, 1.65, 0.34, 0.72, -28, seed=1), (31.38, 1.62), "left"),
        ("水域 L2", _ell(29.58, -0.35, 0.24, 0.32, -22, seed=2), (30.00, -0.45), "left"),
        ("水域 L3", _ell(29.10, -2.05, 0.24, 0.44, -12, seed=3), (29.52, -1.92), "left"),
        ("水域 L4", tanganyika, (30.22, -6.30), "left"),
        ("水域 L5", _ell(28.78, -9.05, 0.36, 0.54, -22, seed=5), (27.62, -9.35), "center"),
        ("水域 L6", _ell(18.33, -2.05, 0.20, 0.44, 15, wob=0.14, seed=6), (17.52, -2.42), "center"),
    ]


def _build_rivers() -> list[tuple[np.ndarray, float, tuple[float, float, str, float] | None]]:
    """Curved river network spanning the interior basin (smooth spline segments)."""
    raw_rivers = [
        # Main arc river (heavy)
        (np.array([[26.9, -10.2], [26.4, -7.8], [26.0, -5.2], [26.0, -2.5], [25.6, -0.2],
                   [24.9, 0.9], [23.2, 1.6], [21.3, 2.1], [19.8, 1.7], [18.5, 0.6],
                   [17.5, -1.1], [16.5, -2.9], [15.4, -4.1], [14.1, -5.2], [12.5, -5.9]]),
         1.65, (23.3, 1.85, "主干河道", 8)),
        # NW border river
        (np.array([[22.8, 4.15], [21.0, 4.35], [19.5, 4.05], [18.5, 3.10], [18.3, 1.65], [17.7, 0.2]]),
         1.10, (18.65, 3.35, "北西支流", 72)),
        # N tributary
        (np.array([[28.6, 3.4], [26.8, 3.65], [25.1, 3.9], [23.6, 4.0], [22.8, 4.15]]),
         0.95, (26.3, 3.85, "北支", 12)),
        # NE tributary into main river
        (np.array([[29.2, 1.4], [27.9, 1.2], [26.6, 0.95], [25.1, 0.65]]),
         0.85, (27.4, 1.35, "东支 A", -10)),
        # Central-south parallel river (Lomami-like)
        (np.array([[24.9, -7.4], [24.7, -5.2], [24.5, -3.1], [24.3, -1.1], [24.1, 0.55]]),
         0.95, (24.65, -2.7, "中支 B", -78)),
        # Mid-west tributary
        (np.array([[22.4, -2.1], [21.1, -1.3], [19.7, -0.5], [18.3, -0.2]]),
         0.90, (20.1, -0.95, "西支 A", -28)),
        # Southern mid tributary
        (np.array([[23.2, -3.3], [21.8, -2.7], [20.5, -2.0], [19.1, -1.0]]),
         0.78, (21.55, -2.08, "中支 C", -26)),
        # SW river 1 (Lukenie-like)
        (np.array([[23.3, -4.1], [21.6, -3.7], [20.0, -3.4], [18.5, -3.2], [17.3, -3.0]]),
         0.85, (19.9, -3.75, "西支 B", -8)),
        # SW river 2 (Kasai-like)
        (np.array([[21.5, -7.6], [20.4, -6.2], [19.2, -4.9], [17.9, -3.9], [16.5, -3.0]]),
         1.05, (20.2, -6.5, "南西支流", -52)),
        # Southern tributary into Kasai
        (np.array([[24.2, -6.0], [22.9, -5.2], [21.5, -4.6], [20.1, -4.5]]),
         0.82, (22.6, -5.55, "南支 A", -22)),
        # South-central tributary
        (np.array([[22.6, -7.2], [22.2, -6.1], [21.6, -5.0]]),
         0.72, None),
        # Lower SW tributary
        (np.array([[18.9, -6.9], [18.2, -5.6], [17.6, -4.2]]),
         0.76, (17.75, -5.25, "西支 C", -68)),
        # SE tributary (Luvua-like)
        (np.array([[28.6, -8.5], [28.0, -7.6], [27.3, -7.1], [26.3, -6.8]]),
         0.82, (27.4, -7.55, "东南支流", 22)),
        # East tributary (Elila-like)
        (np.array([[28.6, -3.1], [27.4, -2.9], [26.2, -2.7]]),
         0.72, (27.4, -3.28, "东支 B", -6)),
    ]
    out = []
    for pts, lw, lbl in raw_rivers:
        t = np.linspace(0, 1, len(pts))
        t_fine = np.linspace(0, 1, 60)
        x_f = np.interp(t_fine, t, pts[:, 0])
        y_f = np.interp(t_fine, t, pts[:, 1])
        # Smooth gently with Gaussian kernel keeping endpoints
        xs = ndimage.gaussian_filter1d(x_f, sigma=3.0, mode="nearest")
        ys = ndimage.gaussian_filter1d(y_f, sigma=3.0, mode="nearest")
        xs[0], ys[0] = pts[0, 0], pts[0, 1]
        xs[-1], ys[-1] = pts[-1, 0], pts[-1, 1]
        out.append((np.column_stack([xs, ys]), lw, lbl))
    return out


def _generate_subregions(cod_poly: np.ndarray, lon_lim, lat_lim, n_res: int = 920):
    """Build exact rasterized 26 subregions & ~340 fine monitoring cells masked to COD."""
    xs = np.linspace(lon_lim[0], lon_lim[1], n_res)
    ys = np.linspace(lat_lim[0], lat_lim[1], n_res)
    gx, gy = np.meshgrid(xs, ys)

    # Outer polygon mask
    pts_flat = np.column_stack([gx.ravel(), gy.ravel()])
    inside = MplPath(cod_poly).contains_points(pts_flat).reshape(n_res, n_res)

    # Smooth low-frequency organic warping so internal borders look hand-drawn / natural
    rng = np.random.default_rng(42)
    wx = ndimage.gaussian_filter(rng.normal(0, 1, (160, 160)), sigma=6.5)
    wy = ndimage.gaussian_filter(rng.normal(0, 1, (160, 160)), sigma=6.5)
    wx_hi = ndimage.zoom(wx, n_res / 160.0, order=1)[:n_res, :n_res]
    wy_hi = ndimage.zoom(wy, n_res / 160.0, order=1)[:n_res, :n_res]
    wx_hi = wx_hi / (wx_hi.std() + 1e-9) * 0.24
    wy_hi = wy_hi / (wy_hi.std() + 1e-9) * 0.24

    wx_fine = ndimage.gaussian_filter(rng.normal(0, 1, (220, 220)), sigma=3.5)
    wy_fine = ndimage.gaussian_filter(rng.normal(0, 1, (220, 220)), sigma=3.5)
    wxf = ndimage.zoom(wx_fine, n_res / 220.0, order=1)[:n_res, :n_res]
    wyf = ndimage.zoom(wy_fine, n_res / 220.0, order=1)[:n_res, :n_res]
    wxf = wxf / (wxf.std() + 1e-9) * 0.11
    wyf = wyf / (wyf.std() + 1e-9) * 0.11

    # 26 subregions: (label, case_tier[0..4], label_xy, seeds_list, pie_xy, pie_fracs, pie_size)
    # case_tier: 0:<10, 1:10-99, 2:100-999, 3:1000-9999, 4:>=10000
    subregions = [
        ("西北一区", 3, (18.9, 4.35), [(18.6, 3.8), (19.6, 3.2), (18.9, 2.3)], (19.4, 3.1), (0.62, 0.26, 0.12), 0.72),
        ("西北二区", 3, (21.6, 3.90), [(20.9, 3.8), (22.0, 3.7)], (20.9, 3.35), (0.86, 0.08, 0.06), 0.34),
        ("北中区",   3, (24.9, 4.15), [(23.7, 3.9), (25.1, 3.8), (26.3, 3.8)], (24.9, 3.45), (0.88, 0.06, 0.06), 0.26),
        ("东北区",   1, (28.1, 3.25), [(27.8, 3.3), (28.9, 3.2), (28.8, 2.5)], (28.1, 3.60), (0.78, 0.04, 0.18), 0.30),
        ("北内区",   3, (21.6, 2.55), [(20.8, 2.4), (21.8, 2.3), (22.5, 2.2)], (21.25, 2.20), (0.74, 0.14, 0.12), 0.40),
        ("东缘北",   0, (29.5, 2.00), [(29.8, 2.1), (30.1, 1.3), (29.3, 1.3)], (30.35, 1.55), (0.80, 0.08, 0.12), 0.28),
        ("西中一区", 4, (18.2, -0.05), [(18.4, 1.2), (18.3, 0.3), (17.7, -0.2), (19.3, 0.5)], (18.45, 1.25), (0.58, 0.16, 0.26), 0.90),
        ("中北一区", 3, (21.5, 0.20), [(21.0, 0.8), (21.8, -0.3), (22.7, 0.3)], (21.6, 0.65), (0.80, 0.08, 0.12), 0.28),
        ("中枢区",   3, (25.0, 0.80), [(23.9, 1.2), (24.9, 0.7), (26.2, 0.6), (27.3, 0.8), (25.4, -0.2)], (25.85, 0.78), (0.72, 0.04, 0.24), 1.05),
        ("东缘中",   1, (28.9, 0.10), [(28.6, 0.2), (28.6, -0.6)], (28.85, -0.25), (0.85, 0.08, 0.07), 0.42),
        ("西中二区", 3, (17.3, -1.85), [(17.4, -1.4), (17.9, -2.5), (16.8, -2.8), (19.0, -2.1)], (18.85, -2.15), (0.78, 0.06, 0.16), 0.60),
        ("中枢南",   3, (23.3, -2.45), [(22.7, -2.1), (23.8, -2.6), (24.2, -3.5)], (23.8, -3.35), (0.48, 0.42, 0.10), 0.56),
        ("东中区",   3, (26.1, -2.65), [(25.8, -2.0), (26.7, -2.4), (26.2, -3.5)], (26.2, -2.45), (0.82, 0.06, 0.12), 0.44),
        ("东缘南",   3, (28.7, -2.05), [(28.1, -2.0), (28.4, -2.8)], (28.1, -2.45), (0.45, 0.35, 0.20), 0.62),
        ("西端区",   3, (15.0, -3.65), [(15.6, -4.1)], (16.25, -3.75), (0.82, 0.06, 0.12), 0.48),
        ("西岸区",   1, (14.4, -5.25), [(13.1, -5.6), (14.2, -5.3), (15.1, -5.0)], (14.4, -5.25), (0.72, 0.12, 0.16), 0.22),
        ("西内一区", 2, (18.5, -4.60), [(17.4, -4.7), (18.5, -4.5), (19.6, -4.6)], (18.75, -5.05), (0.76, 0.10, 0.14), 0.40),
        ("中偏西",   2, (21.0, -4.25), [(20.9, -4.2), (21.8, -4.4)], (21.85, -4.25), (0.82, 0.08, 0.10), 0.52),
        ("中南东",   1, (22.9, -5.85), [(23.2, -5.9)], (23.3, -5.45), (0.84, 0.06, 0.10), 0.22),
        ("中南一区", 1, (21.2, -6.35), [(21.5, -6.2), (22.3, -6.8)], (22.25, -6.25), (0.76, 0.10, 0.14), 0.24),
        ("西南区",   2, (17.5, -6.60), [(17.3, -6.2), (17.8, -7.2)], (17.55, -6.45), (0.75, 0.10, 0.15), 0.30),
        ("中南二区", 1, (24.5, -5.50), [(24.4, -5.3), (24.5, -6.9)], (24.4, -6.15), (0.80, 0.05, 0.15), 0.22),
        ("东南北",   0, (27.4, -5.80), [(26.3, -5.4), (27.9, -5.7), (28.9, -6.7), (27.4, -7.5)], (28.95, -5.45), (0.80, 0.08, 0.12), 0.24),
        ("南中区",   1, (25.2, -8.30), [(24.6, -8.4), (25.9, -8.5), (26.9, -8.9)], (25.5, -8.55), (0.85, 0.05, 0.10), 0.20),
        ("南西区",   1, (23.4, -9.90), [(22.7, -9.5), (24.1, -10.3), (25.1, -10.1)], (23.4, -10.0), (0.80, 0.08, 0.12), 0.18),
        ("东南角",   0, (27.6, -11.30), [(26.7, -10.5), (27.9, -11.3), (28.9, -12.3)], (27.6, -11.3), (0.82, 0.06, 0.12), 0.18),
    ]

    # Multi-seed Voronoi assignment for subregions
    all_seeds = []
    all_pid = []
    for pid, sr in enumerate(subregions):
        for sx, sy in sr[3]:
            all_seeds.append((sx, sy))
            all_pid.append(pid)
    all_seeds = np.asarray(all_seeds)
    all_pid = np.asarray(all_pid)

    tree_prov = cKDTree(all_seeds)
    q_prov = np.column_stack([(gx + wx_hi).ravel(), (gy + wy_hi).ravel()])
    _, nn_prov = tree_prov.query(q_prov)
    prov_id = all_pid[nn_prov].reshape(n_res, n_res)
    prov_id[~inside] = -1

    # Also build ~330 fine monitoring cells strictly respecting province boundaries
    # Sample ~420 random seeds inside COD polygon, assign to local Voronoi
    in_ys, in_xs = np.where(inside[::4, ::4])
    idx_choice = rng.choice(len(in_ys), size=min(360, len(in_ys)), replace=False)
    z_seeds = np.column_stack([
        xs[in_xs[idx_choice] * 4] + rng.uniform(-0.15, 0.15, len(idx_choice)),
        ys[in_ys[idx_choice] * 4] + rng.uniform(-0.15, 0.15, len(idx_choice)),
    ])
    tree_zone = cKDTree(z_seeds)
    q_zone = np.column_stack([(gx + wxf).ravel(), (gy + wyf).ravel()])
    _, nn_zone = tree_zone.query(q_zone)
    # Combine (prov_id, zone_id) so zones never bleed across province borders
    zone_id = (prov_id * 1000 + nn_zone.reshape(n_res, n_res))
    zone_id[~inside] = -1

    # Compute pixel border masks
    def _border_mask(arr: np.ndarray) -> np.ndarray:
        b = np.zeros_like(arr, dtype=bool)
        b[:, :-1] |= (arr[:, :-1] != arr[:, 1:]) & (arr[:, :-1] >= 0) & (arr[:, 1:] >= 0)
        b[:-1, :] |= (arr[:-1, :] != arr[1:, :]) & (arr[:-1, :] >= 0) & (arr[1:, :] >= 0)
        return b

    prov_border = _border_mask(prov_id)
    zone_border = _border_mask(zone_id) & (~prov_border)

    # Assign realistic clustered Panel B highlight tiers (0=none/white, 1..6 = tiers <10 .. >50)
    # Hotspot centers mimic reference map: central-north, west-central, SW, NW, east-central
    hotspots = [
        (24.0, 0.9, 1.3, 5),   # deep purple/indigo corridor
        (25.2, 0.7, 1.5, 2),   # yellow/orange cluster
        (24.2, -0.8, 0.9, 6),  # indigo dot cluster
        (18.5, 1.0, 1.6, 2),   # west-central cluster
        (18.8, -1.8, 1.2, 2),  # mid-west orange/yellow
        (17.9, -2.9, 1.0, 2),
        (19.3, 3.2, 1.2, 1),   # NW yellow
        (21.4, 2.3, 0.9, 1),
        (28.3, 1.9, 0.9, 1),
        (28.1, -2.3, 0.8, 3),  # east-central salmon/magenta
        (24.5, -3.1, 1.1, 2),  # central-south yellow/orange
        (21.8, -4.3, 1.1, 1),
        (17.8, -4.9, 1.0, 1),
        (16.2, -3.6, 0.8, 1),
        (19.8, -4.1, 0.8, 1),
        (26.1, -2.4, 0.9, 1),
        (28.9, -5.5, 0.7, 1),
    ]
    unique_zones = np.unique(zone_id[inside])
    # Compute centroid of each unique zone using quick lookup on strided grid
    sub_z = zone_id[::4, ::4]
    sub_gx = gx[::4, ::4]
    sub_gy = gy[::4, ::4]
    zone_tier_map: dict[int, int] = {}
    for uz in unique_zones:
        m = sub_z == uz
        if not np.any(m):
            continue
        cx, cy = float(sub_gx[m].mean()), float(sub_gy[m].mean())
        # Compute influence score from hotspots
        best = 0.0
        peak_tier = 1
        for hx, hy, rad, pt in hotspots:
            d = np.hypot(cx - hx, cy - hy)
            if d < rad:
                sc = (1.0 - d / rad) * (0.65 + 0.55 * rng.random())
                if sc > best:
                    best = sc
                    peak_tier = pt
        if best > 0.28:
            if peak_tier >= 5 and best > 0.58:
                tier = peak_tier
            elif peak_tier == 3 and best > 0.50:
                tier = 3 if rng.random() > 0.28 else 4
            elif best > 0.62:
                tier = min(2, max(1, peak_tier))
            else:
                tier = 1
            zone_tier_map[int(uz)] = tier
        elif rng.random() < 0.085 and -6.2 < cy < 4.2:
            zone_tier_map[int(uz)] = 1

    # Also add a few small vivid purple/indigo clusters along the central corridor
    zone_grid_tier = np.zeros_like(prov_id, dtype=np.int32)
    for uz, tr in zone_tier_map.items():
        zone_grid_tier[zone_id == uz] = tr
    # Paint 2 extra crisp indigo/violet polygons near (24.3, 0.3) and (25.1, 0.5)
    for (px, py, rad, tr) in [(24.1, 0.5, 0.42, 5), (24.9, 0.9, 0.25, 6), (28.3, -2.5, 0.22, 3)]:
        dist = np.hypot(gx - px, gy - py)
        m = (dist < rad) & inside
        if np.any(m):
            uz_near = np.unique(zone_id[m])
            for uz in uz_near[:2]:
                zone_grid_tier[zone_id == uz] = tr

    return {
        "inside": inside,
        "prov_id": prov_id,
        "prov_border": prov_border,
        "zone_border": zone_border,
        "zone_tier": zone_grid_tier,
        "subregions": subregions,
    }


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    world = load_world_lonlat()
    cod_raw = world["COD"][0]
    cod_poly = _smooth_closed(cod_raw, n_sub=1)

    lon_lim = (11.6, 32.8)
    lat_lim = (-13.8, 5.7)

    geo = _generate_subregions(cod_poly, lon_lim, lat_lim, n_res=920)
    inside = geo["inside"]
    prov_id = geo["prov_id"]
    prov_border = geo["prov_border"]
    zone_border = geo["zone_border"]
    zone_tier = geo["zone_tier"]
    subregions = geo["subregions"]

    lakes = _build_lakes()
    rivers = _build_rivers()

    # Exact aspect ratio matched to reference image (2973 x 3820, AR=0.7783)
    fig = plt.figure(figsize=(9.0, 11.56), facecolor="#FFFFFF")

    # Invisible corner anchors to stabilize bbox_inches='tight' aspect ratio
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.set_xticks([])
    bg_ax.set_yticks([])
    bg_ax.scatter([0.002, 0.998], [0.002, 0.998], s=0.4, c="#FEFEFE", marker=".", linewidths=0, zorder=0)

    # Panel A & Panel B axes
    axA = fig.add_axes([0.010, 0.508, 0.692, 0.482], frameon=False)
    axB = fig.add_axes([0.010, 0.012, 0.692, 0.482], frameon=False)

    for ax in (axA, axB):
        ax.set_xlim(lon_lim)
        ax.set_ylim(lat_lim)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xticks([])
        ax.set_yticks([])

    extent = [lon_lim[0], lon_lim[1], lat_lim[0], lat_lim[1]]

    # -------------------- PANEL A --------------------
    choro_rgba = np.zeros((*prov_id.shape, 4), dtype=np.float32)
    choro_rgb = [matplotlib.colors.to_rgb(c) for c in colors["choro"]]
    for pid, sr in enumerate(subregions):
        tier = sr[1]
        m = prov_id == pid
        choro_rgba[m, :3] = choro_rgb[tier]
        choro_rgba[m, 3] = 1.0
    # Crisp thin dark province borders
    pb_a = ndimage.binary_dilation(prov_border, iterations=1)
    choro_rgba[pb_a, :3] = (0.14, 0.18, 0.22)
    choro_rgba[pb_a, 3] = 1.0
    axA.imshow(choro_rgba, origin="lower", extent=extent, interpolation="nearest", zorder=2)

    # Lakes
    for lk_name, lk_poly, lk_lxy, lk_ha in lakes:
        axA.add_patch(
            mpatches.Polygon(lk_poly, facecolor=colors["lake"], edgecolor="none", zorder=4)
        )
        axA.text(
            lk_lxy[0], lk_lxy[1], lk_name, fontsize=6.4, fontstyle="italic",
            color=colors["lake_text"], ha=lk_ha, va="center", zorder=18,
            path_effects=[pe.withStroke(linewidth=1.5, foreground="#FFFFFF", alpha=0.85)],
        )

    # Thick black country border on Panel A
    axA.plot(cod_poly[:, 0], cod_poly[:, 1], color="#14171A", linewidth=2.6, solid_joinstyle="round", zorder=6)

    # Proportional pie charts inside subregions (show main ~18 prominent pies + small ones)
    # Match Panel A visual density cleanly
    visible_pies = [
        # (lon, lat, radius, (gold, mag, teal))
        (25.85, 0.78, 1.08, (0.72, 0.04, 0.24)),  # Tshopo huge
        (18.75, 1.25, 0.86, (0.58, 0.14, 0.28)),  # Equateur large
        (19.48, 3.12, 0.60, (0.56, 0.30, 0.14)),  # Sud-Ubangi
        (18.92, -2.12, 0.60, (0.80, 0.04, 0.16)), # Maindombe
        (21.85, -4.18, 0.54, (0.86, 0.06, 0.08)), # Kasai
        (23.72, -3.28, 0.60, (0.42, 0.44, 0.14)), # Sankuru
        (27.95, -2.35, 0.58, (0.40, 0.36, 0.24)), # Sud-Kivu
        (16.25, -3.72, 0.48, (0.80, 0.05, 0.15)), # Kinshasa
        (26.18, -2.42, 0.44, (0.80, 0.06, 0.14)), # Maniema
        (21.25, 2.18, 0.40, (0.72, 0.14, 0.14)),  # Mongala
        (20.85, 3.38, 0.34, (0.88, 0.04, 0.08)),  # Nord-Ubangi
        (24.92, 3.50, 0.28, (0.90, 0.04, 0.06)),  # Bas-Uele
        (28.12, 3.58, 0.30, (0.76, 0.04, 0.20)),  # Haut-Uele
        (30.08, 1.55, 0.26, (0.82, 0.08, 0.10)),  # Ituri
        (28.92, -0.25, 0.44, (0.84, 0.08, 0.08)), # Nord-Kivu
        (18.75, -5.05, 0.40, (0.76, 0.10, 0.14)), # Kwilu
        (17.55, -6.45, 0.30, (0.75, 0.10, 0.15)), # Kwango
        (19.95, -4.15, 0.38, (0.82, 0.08, 0.10)), # Kwilu east
        (22.25, -5.85, 0.30, (0.74, 0.12, 0.14)), # Kasai-Central
        (23.15, -4.85, 0.22, (0.84, 0.06, 0.10)), # Kasai-Oriental
        (14.70, -4.95, 0.20, (0.72, 0.10, 0.18)), # Kongo-Central
        (28.85, -5.55, 0.24, (0.78, 0.08, 0.14)), # Tanganyika
        (21.45, 0.65, 0.24, (0.80, 0.08, 0.12)),  # Tshuapa
        (25.35, -8.40, 0.18, (0.86, 0.06, 0.08)), # Haut-Lomami
    ]
    for px, py, pr, fr in visible_pies:
        _draw_pie(axA, px, py, pr, fr, colors["pie"])

    # Clean non-overlapping Chinese subregion labels for Panel A (white halo for contrast over dark blues)
    label_positions_A = [
        ("西北一区", 18.0, 4.95), ("西北二区", 21.8, 4.65), ("北中区", 25.0, 4.25), ("东北区", 27.6, 2.75),
        ("北内区", 21.6, 2.98), ("东缘北", 28.9, 1.85),
        ("西中一区", 17.55, -0.05), ("中北一区", 21.55, -0.08), ("中枢区", 24.3, 1.38), ("东缘中", 28.65, 0.58),
        ("西中二区", 16.55, -1.65), ("中枢南", 23.2, -1.95), ("东中区", 26.2, -3.35), ("东缘南", 29.85, -2.85),
        ("西端区", 14.3, -3.45), ("西岸区", 13.7, -6.05), ("西内一区", 18.6, -3.92), ("中偏西", 21.15, -3.45),
        ("西南区", 17.6, -7.25), ("中南一区", 21.0, -5.60), ("中南东", 23.3, -6.48), ("中南二区", 24.6, -4.75),
        ("东南北", 27.4, -5.25), ("南中区", 25.2, -7.85), ("南西区", 23.1, -9.85), ("东南角", 28.1, -11.35),
    ]
    for txt, lx, ly in label_positions_A:
        axA.text(
            lx, ly, txt, fontsize=6.6, fontweight="bold", color="#1A1E24",
            ha="center", va="center", zorder=19,
            path_effects=[pe.withStroke(linewidth=2.0, foreground="#FFFFFF", alpha=0.92)],
        )

    _draw_compass(axA, 15.1, -9.05, r=0.82)
    _draw_scale_bar(axA, 12.8, -11.25)

    # -------------------- PANEL B --------------------
    b_rgba = np.zeros((*prov_id.shape, 4), dtype=np.float32)
    b_rgba[inside, :3] = (1.0, 1.0, 1.0)
    b_rgba[inside, 3] = 1.0
    hl_rgb = [matplotlib.colors.to_rgb(c) for c in colors["hl"]]
    for tier in range(1, 7):
        m = (zone_tier == tier) & inside
        if np.any(m):
            b_rgba[m, :3] = hl_rgb[tier - 1]
            b_rgba[m, 3] = 1.0

    # Thin gray monitoring sub-unit borders
    b_rgba[zone_border, :3] = (0.62, 0.65, 0.69)
    b_rgba[zone_border, 3] = 0.78
    # Medium gray province borders
    pb_b = ndimage.binary_dilation(prov_border, iterations=1)
    b_rgba[pb_b, :3] = (0.44, 0.47, 0.51)
    b_rgba[pb_b, 3] = 1.0
    axB.imshow(b_rgba, origin="lower", extent=extent, interpolation="nearest", zorder=2)

    # Lakes on Panel B
    for lk_name, lk_poly, lk_lxy, lk_ha in lakes:
        axB.add_patch(
            mpatches.Polygon(lk_poly, facecolor=colors["lake"], edgecolor="none", zorder=4)
        )
        axB.text(
            lk_lxy[0], lk_lxy[1], lk_name, fontsize=6.4, fontstyle="italic",
            color=colors["lake_text"], ha=lk_ha, va="center", zorder=18,
            path_effects=[pe.withStroke(linewidth=1.5, foreground="#FFFFFF", alpha=0.85)],
        )

    # River network on Panel B
    for rpts, rlw, rlbl in rivers:
        axB.plot(rpts[:, 0], rpts[:, 1], color=colors["river"], linewidth=rlw, solid_capstyle="round", zorder=5, alpha=0.92)
        if rlbl is not None:
            rx, ry, rtxt, rrot = rlbl
            axB.text(
                rx, ry, rtxt, fontsize=5.8, fontstyle="italic", color=colors["river_text"],
                rotation=rrot, ha="center", va="center", zorder=17,
                path_effects=[pe.withStroke(linewidth=1.3, foreground="#FFFFFF", alpha=0.80)],
            )

    # Medium-thick gray outer country border on Panel B
    axB.plot(cod_poly[:, 0], cod_poly[:, 1], color="#8E949A", linewidth=2.5, solid_joinstyle="round", zorder=6)

    # Subregion labels on Panel B (slightly shifted only if needed; crisp white halo)
    for txt, lx, ly in label_positions_A:
        axB.text(
            lx, ly, txt, fontsize=6.5, fontweight="bold", color="#22272E",
            ha="center", va="center", zorder=19,
            path_effects=[pe.withStroke(linewidth=2.0, foreground="#FFFFFF", alpha=0.94)],
        )

    _draw_compass(axB, 15.1, -9.05, r=0.82)
    _draw_scale_bar(axB, 12.8, -11.25)

    # Panel letters A and B
    fig.text(0.016, 0.976, "A", fontsize=16, fontweight="bold", color="#1A1D21", va="top", ha="left")
    fig.text(0.016, 0.484, "B", fontsize=16, fontweight="bold", color="#1A1D21", va="top", ha="left")

    # -------------------- LEGEND A --------------------
    legA_w, legA_h = 0.285, 0.340
    legA = fig.add_axes([0.706, 0.568, legA_w, legA_h], frameon=False)
    legA.set_xlim(0, 1)
    legA.set_ylim(0, 1)
    legA.set_xticks([])
    legA.set_yticks([])
    # Physical aspect factor so ellipses render as true circles
    fig_w_in, fig_h_in = fig.get_size_inches()
    legA_asp = (legA_w * fig_w_in) / (legA_h * fig_h_in)

    y = 0.95
    # Border & Lakes
    legA.add_patch(mpatches.Rectangle((0.02, y - 0.032), 0.11, 0.045, facecolor="#FFFFFF", edgecolor="#14171A", lw=3.0))
    legA.text(0.16, y - 0.010, "主边界", fontsize=8.8, color="#1F2429", va="center")
    y -= 0.072
    legA.add_patch(mpatches.Rectangle((0.02, y - 0.032), 0.11, 0.045, facecolor=colors["lake"], edgecolor="none"))
    legA.text(0.16, y - 0.010, "内陆水域", fontsize=8.8, color="#1F2429", va="center")

    y -= 0.095
    legA.text(0.02, y, "2017—2024 年累计观测值", fontsize=8.9, fontweight="bold", color="#1F2429", va="center")
    choro_labels = ["<10", "10–99", "100–999", "1000–9999", "≥10000"]
    for col, lbl in zip(colors["choro"], choro_labels):
        y -= 0.058
        legA.add_patch(mpatches.Rectangle((0.02, y - 0.022), 0.085, 0.040, facecolor=col, edgecolor="#353B42", lw=0.7))
        legA.text(0.135, y - 0.002, lbl, fontsize=8.2, color="#1F2429", va="center")

    y -= 0.072
    pie_labels = ["高完整度样本 (>90%)", "历史归档样本", "中等覆盖样本 (70–90%)"]
    for col, lbl in zip(colors["pie"], pie_labels):
        legA.add_patch(mpatches.Rectangle((0.02, y - 0.020), 0.055, 0.036, facecolor=col, edgecolor="#4D545C", lw=0.4))
        legA.text(0.105, y - 0.002, lbl, fontsize=8.0, color="#1F2429", va="center")
        y -= 0.058

    # Nested TRUE circles legend (Overall generated sequences), tangent at bottom
    y -= 0.032
    legA.text(0.02, y, "累计生成样本量", fontsize=8.6, fontweight="bold", color="#1F2429", va="center")
    cx_leg = 0.165
    cy_base = y - 0.210
    circle_specs = [(200, 0.095, 0.030), (150, 0.076, -0.008), (100, 0.058, -0.046), (50, 0.039, -0.084)]
    for val, rad_y, y_off in circle_specs:
        rad_x = rad_y / legA_asp
        ell = mpatches.Ellipse(
            (cx_leg, cy_base + rad_y), width=2.0 * rad_x, height=2.0 * rad_y,
            facecolor="none", edgecolor="#23282E", lw=0.95, zorder=5,
        )
        legA.add_patch(ell)
        top_y = cy_base + 2.0 * rad_y
        lbl_y = cy_base + 0.125 + y_off
        legA.plot([cx_leg, cx_leg + 0.155], [top_y, lbl_y], color="#23282E", lw=0.75)
        legA.text(cx_leg + 0.172, lbl_y, str(val), fontsize=8.0, color="#1F2429", va="center")

    # -------------------- LEGEND B --------------------
    legB = fig.add_axes([0.725, 0.155, 0.265, 0.285], frameon=False)
    legB.set_xlim(0, 1)
    legB.set_ylim(0, 1)
    legB.set_xticks([])
    legB.set_yticks([])

    yb = 0.94
    legB.text(0.02, yb, "图例", fontsize=11.0, fontweight="bold", color="#1F2429", va="center")
    yb -= 0.095
    legB.add_patch(mpatches.Rectangle((0.02, yb - 0.026), 0.11, 0.050, facecolor="none", edgecolor=colors["river"], lw=1.4))
    legB.text(0.165, yb, "主干河网", fontsize=8.6, color="#1F2429", va="center")
    yb -= 0.080
    legB.add_patch(mpatches.Rectangle((0.02, yb - 0.026), 0.11, 0.050, facecolor="none", edgecolor="#9AA0A6", lw=2.3))
    legB.text(0.165, yb, "主边界", fontsize=8.6, color="#1F2429", va="center")
    yb -= 0.080
    legB.add_patch(mpatches.Rectangle((0.02, yb - 0.026), 0.11, 0.050, facecolor="none", edgecolor="#7A8086", lw=1.2))
    legB.text(0.165, yb, "分区边界", fontsize=8.6, color="#1F2429", va="center")

    yb -= 0.105
    legB.text(0.02, yb, "高覆盖样本数 (>70%)", fontsize=8.8, fontweight="bold", color="#1F2429", va="center")
    hl_labels = ["< 10", "10 – 20", "20 – 30", "30 – 40", "40 – 50", "> 50"]
    for col, lbl in zip(colors["hl"], hl_labels):
        yb -= 0.068
        legB.add_patch(mpatches.Rectangle((0.02, yb - 0.022), 0.095, 0.045, facecolor=col, edgecolor="none"))
        legB.text(0.155, yb, lbl, fontsize=8.2, color="#1F2429", va="center")

    yb -= 0.082
    legB.add_patch(mpatches.Rectangle((0.02, yb - 0.026), 0.11, 0.048, facecolor="#FFFFFF", edgecolor="#C4C9CE", lw=1.0))
    legB.text(0.165, yb, "子单元边界", fontsize=8.6, color="#1F2429", va="center")
    yb -= 0.080
    legB.add_patch(mpatches.Rectangle((0.02, yb - 0.026), 0.11, 0.048, facecolor=colors["lake"], edgecolor="none"))
    legB.text(0.165, yb, "内陆水域", fontsize=8.6, color="#1F2429", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
