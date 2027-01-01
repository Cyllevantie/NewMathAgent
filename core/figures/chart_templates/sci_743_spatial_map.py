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
import matplotlib.colors as mcolors
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path as MplPath
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.lines import Line2D
import numpy as np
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
# Inlined offline world boundary polygons (Natural Earth 110m, 0.2 deg)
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


def _pick_colors_and_cmaps():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_pal = bool(pal_env or cust_env)

    # Default exact reference colors
    stack_colors = ["#2F4852", "#FF8C00", "#FFD41F", "#0D7714", "#0508C9"]
    bar_colors = ["#4B0082", "#C87D32", "#DC3220", "#4575B4", "#1A9850", "#984EA3"]
    band_color = "#D7DB7A"
    band_line_color = "#4A4FD0"
    corridor_red = "#E31A1C"
    corridor_green = "#0B7D1A"

    cmap_seq = LinearSegmentedColormap.from_list(
        "ref_seq",
        ["#0845D0", "#00A8FF", "#18B838", "#F4D408", "#FF8200", "#D61A0C"],
        N=256,
    )
    cmap_div = LinearSegmentedColormap.from_list(
        "ref_div",
        ["#0E7E18", "#6CC238", "#F6F078", "#F8C81C", "#EB4B10", "#A60016"],
        N=256,
    )

    if recolor_pal:
        p = list(get_palette("auto"))
        while len(p) < 6:
            p = p + p
        stack_colors = [p[0], p[1], p[2], p[3], p[4]]
        bar_colors = [p[0], p[1], p[2], p[3], p[4], p[5]]
        band_color = mcolors.to_hex(mcolors.to_rgba(p[2], 1.0)[:3])
        band_line_color = p[0]
        corridor_red = p[1]
        corridor_green = p[3]
        cmap_seq = LinearSegmentedColormap.from_list("pal_seq", [p[0], p[2], p[4], p[1]], N=256)
        cmap_div = LinearSegmentedColormap.from_list("pal_div", [p[3], "#F4F4EE", p[1], p[0]], N=256)

    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        cmap_seq = base_cmap
        cmap_div = base_cmap
        if not recolor_pal:
            stack_colors = [mcolors.to_hex(base_cmap(v)) for v in [0.12, 0.34, 0.56, 0.74, 0.90]]
            bar_colors = [mcolors.to_hex(base_cmap(v)) for v in [0.10, 0.28, 0.85, 0.45, 0.65, 0.95]]

    return stack_colors, bar_colors, band_color, band_line_color, corridor_red, corridor_green, cmap_seq, cmap_div


def _get_region_geometry():
    world = load_world_lonlat()
    rings = world.get("IND", [])
    if not rings:
        raise RuntimeError("Missing IND polygon")
    # Select main peninsula polygon (largest vertex count)
    main_ring = max(rings, key=lambda r: len(r))
    # Close ring if needed
    if not np.allclose(main_ring[0], main_ring[-1]):
        main_ring = np.vstack([main_ring, main_ring[0]])

    # Stepped northern-to-eastern corridor outline inside the region (lon, lat)
    corridor = np.array([
        [74.4, 31.1], [75.8, 31.1], [75.8, 30.0], [77.1, 30.0], [77.1, 28.9],
        [78.5, 28.9], [79.8, 28.3], [81.0, 27.6], [82.9, 27.3], [84.3, 26.8],
        [85.8, 26.4], [87.2, 26.2], [87.2, 25.2], [87.8, 25.2], [87.8, 23.6],
        [87.6, 22.1], [86.8, 22.1], [86.8, 22.9], [85.6, 22.9], [85.6, 23.9],
        [84.1, 23.9], [84.1, 24.5], [82.3, 24.5], [82.3, 25.1], [80.1, 25.1],
        [80.1, 26.0], [77.6, 26.0], [77.6, 27.2], [76.2, 27.2], [76.2, 28.7],
        [74.8, 28.7], [74.8, 29.9], [74.4, 29.9], [74.4, 31.1],
    ])

    # Fixed representative monitoring stations (lon, lat) matching reference scatter
    sites = np.array([
        [75.4, 30.7], [77.2, 28.6], [76.8, 30.3], [75.8, 26.9], [77.4, 23.2],
        [72.6, 23.0], [72.9, 19.1], [73.9, 18.5], [75.9, 17.7], [74.5, 15.8],
        [77.6, 13.0], [76.2, 10.0], [76.9, 8.5],  [78.1, 9.9],  [80.2, 13.1],
        [79.1, 12.9], [78.5, 17.4], [79.1, 19.8], [80.8, 16.5], [83.3, 17.7],
        [81.6, 21.2], [85.8, 20.3], [86.2, 22.8], [85.3, 23.4], [88.3, 22.6],
        [87.9, 22.5], [88.1, 22.9], [85.1, 25.6], [83.0, 25.3], [80.9, 26.8],
        [78.0, 27.2], [79.4, 28.4], [80.3, 26.5], [75.8, 22.7], [79.1, 21.1],
        [82.8, 22.3], [84.0, 21.5], [76.5, 15.3], [74.8, 12.9], [77.2, 11.0],
        [91.7, 26.2], [93.9, 24.8], [74.8, 32.7], [77.1, 31.1], [82.6, 24.2],
        [82.7, 24.1], [82.8, 24.2], [75.1, 20.9], [79.3, 20.0], [86.4, 23.8],
    ])
    return main_ring, corridor, sites


def _sample_region_points(poly_path: MplPath, corridor_path: MplPath, rng: np.random.Generator, n_pts: int = 2400):
    lons = rng.uniform(68.2, 97.4, n_pts * 4)
    lats = rng.uniform(8.0, 35.6, n_pts * 4)
    pts = np.column_stack([lons, lats])
    inside = poly_path.contains_points(pts)
    pts = pts[inside]
    if len(pts) > n_pts:
        pts = pts[:n_pts]
    in_corr = corridor_path.contains_points(pts)
    return pts, in_corr


def _generate_spatial_fields(poly_path: MplPath, corridor_path: MplPath, rng: np.random.Generator):
    # Dense background grid for trend map (ix)
    gx = np.linspace(68.0, 97.6, 155)
    gy = np.linspace(7.8, 36.2, 155)
    GX, GY = np.meshgrid(gx, gy)
    gpts = np.column_stack([GX.ravel(), GY.ravel()])
    gmask = poly_path.contains_points(gpts).reshape(GX.shape)

    # Smooth spatial trend field resembling ref (ix) with richer green-to-crimson contrast
    trend = (
        2.6 * np.exp(-((GX - 76.6) ** 2 / 12.0 + (GY - 20.6) ** 2 / 14.0))
        + 4.4 * np.exp(-((GX - 80.1) ** 2 / 9.5 + (GY - 19.6) ** 2 / 10.5))
        + 3.0 * np.exp(-((GX - 84.8) ** 2 / 10.0 + (GY - 22.9) ** 2 / 8.5))
        - 6.2 * np.exp(-((GX - 82.8) ** 2 / 11.0 + (GY - 26.5) ** 2 / 3.4))
        - 4.4 * np.exp(-((GX - 77.2) ** 2 / 4.8 + (GY - 27.8) ** 2 / 2.8))
        - 3.4 * np.exp(-((GX - 74.2) ** 2 / 5.0 + (GY - 23.8) ** 2 / 4.2))
        + 0.4 * np.exp(-((GX - 77.8) ** 2 / 8.0 + (GY - 13.0) ** 2 / 12.0))
        + 1.8 * np.exp(-((GX - 92.2) ** 2 / 7.5 + (GY - 25.5) ** 2 / 4.0))
        + 0.55 * gaussian_filter(rng.normal(0, 1, GX.shape), sigma=3.0)
    )
    trend = np.clip(trend, -5.9, 5.9)
    trend = np.where(gmask, trend, np.nan)

    # Scattered points for point-cloud maps (sparse like Nature Cities original)
    pts, in_corr = _sample_region_points(poly_path, corridor_path, rng, n_pts=2600)
    lon, lat = pts[:, 0], pts[:, 1]

    # Spatial kernels matching reference hotspots
    corr_hot = np.exp(-((lon - 80.5) ** 2 / 38.0 + (lat - 26.6) ** 2 / 5.2))
    nw_hot = np.exp(-((lon - 75.8) ** 2 / 7.5 + (lat - 30.2) ** 2 / 4.0))
    east_hot = np.exp(-((lon - 86.2) ** 2 / 8.0 + (lat - 23.3) ** 2 / 5.0))
    cent_hot = np.exp(-((lon - 82.6) ** 2 / 7.0 + (lat - 22.8) ** 2 / 6.0))
    south_grad = np.clip((lat - 8.5) / 22.0, 0.0, 1.0)
    west_cool = np.exp(-((lon - 73.5) ** 2 / 9.0 + (lat - 20.5) ** 2 / 18.0))

    # Density thinning matching crisp white-background dot sparsity in original
    keep_i = (in_corr & (rng.random(len(pts)) < 0.72)) | (rng.random(len(pts)) < 0.22)
    keep_ii = (in_corr & (rng.random(len(pts)) < 0.76)) | (rng.random(len(pts)) < 0.24)
    keep_diff = ((lon > 81.8) & (rng.random(len(pts)) < 0.56)) | ((lat < 19.5) & (rng.random(len(pts)) < 0.30)) | (in_corr & (rng.random(len(pts)) < 0.65)) | (rng.random(len(pts)) < 0.14)
    keep_pwr = (in_corr & (rng.random(len(pts)) < 0.70)) | (rng.random(len(pts)) < 0.20)
    keep_urb = ((lon > 82.2) & (rng.random(len(pts)) < 0.55)) | ((lat < 23.5) & (rng.random(len(pts)) < 0.26)) | (rng.random(len(pts)) < 0.10)

    # (i) 2000 Baseline composite
    v_i = 20.0 + 36.0 * corr_hot + 22.0 * nw_hot + 16.0 * south_grad + rng.normal(0, 5.5, len(pts))
    v_i = np.clip(v_i, 8.0, 76.0)

    # (ii) 2020 Composite (stronger NW/East hotspots)
    v_ii = 24.0 + 42.0 * corr_hot + 30.0 * nw_hot + 24.0 * east_hot + 14.0 * south_grad + rng.normal(0, 6.0, len(pts))
    v_ii = np.clip(v_ii, 10.0, 80.0)

    # (iii) Difference
    v_iii = (
        -0.5
        + 10.5 * east_hot
        + 6.5 * cent_hot
        + 3.0 * np.exp(-((lon - 79.0) ** 2 / 12.0 + (lat - 15.0) ** 2 / 18.0))
        - 5.5 * np.exp(-((lon - 77.2) ** 2 / 9.0 + (lat - 28.0) ** 2 / 5.0))
        + 3.8 * np.exp(-((lon - 87.5) ** 2 / 4.0 + (lat - 25.0) ** 2 / 4.5))
        + rng.normal(0, 2.2, len(pts))
    )
    v_iii = np.clip(v_iii, -10.0, 10.5)

    # (iv) Relative difference (%)
    v_iv = (
        1.5
        + 21.0 * east_hot
        + 14.0 * cent_hot
        + 7.0 * np.exp(-((lon - 78.5) ** 2 / 12.0 + (lat - 15.5) ** 2 / 16.0))
        - 13.0 * np.exp(-((lon - 77.2) ** 2 / 8.0 + (lat - 28.5) ** 2 / 4.5))
        - 6.0 * west_cool
        + rng.normal(0, 4.2, len(pts))
    )
    v_iv = np.clip(v_iv, -20.0, 21.5)

    # (v) Power-sector 2000 (mostly low blue values)
    v_v = 1.4 + 2.5 * east_hot + 1.4 * corr_hot + 0.8 * south_grad + rng.normal(0, 0.7, len(pts))
    v_v = np.clip(v_v, 0.4, 8.5)

    # (vi) Power-sector 2020 (strong yellow/red in east & central-east)
    v_vi = 3.2 + 16.5 * east_hot + 10.5 * cent_hot + 6.5 * corr_hot + 2.8 * south_grad + rng.normal(0, 1.5, len(pts))
    v_vi = np.clip(v_vi, 1.0, 20.5)

    # (vii) Power-sector difference
    v_vii = 1.6 + 9.2 * east_hot + 5.8 * cent_hot + 2.4 * np.exp(-((lon - 79.0) ** 2 / 16.0 + (lat - 18.0) ** 2 / 18.0)) - 2.0 * nw_hot + rng.normal(0, 1.8, len(pts))
    v_vii = np.clip(v_vii, -10.0, 10.5)

    # (viii) Power-sector relative difference (%)
    v_viii = 95.0 + 410.0 * east_hot + 280.0 * cent_hot + 110.0 * np.exp(-((lon - 79.0) ** 2 / 16.0 + (lat - 19.0) ** 2 / 18.0)) - 130.0 * nw_hot + rng.normal(0, 65.0, len(pts))
    v_viii = np.clip(v_viii, -480.0, 520.0)

    # (x) Urban trend
    v_x = 1.8 + 4.0 * east_hot + 3.2 * cent_hot + 1.6 * np.exp(-((lon - 76.5) ** 2 / 12.0 + (lat - 16.0) ** 2 / 22.0)) - 1.5 * nw_hot + rng.normal(0, 1.1, len(pts))
    v_x = np.clip(v_x, -5.5, 6.0)

    # Dense small filled dots for trend map (ix) representing strong-trend urban clusters
    n_urb = 240
    ub_idx = rng.choice(np.where(poly_path.contains_points(pts))[0], size=min(n_urb, len(pts)), replace=False)
    trend_dots = pts[ub_idx]
    # Bias slightly more dots toward central/west/east belt
    extra_c = np.column_stack([
        rng.normal(78.5, 4.2, 65),
        rng.normal(22.2, 3.0, 65),
    ])
    extra_c = extra_c[poly_path.contains_points(extra_c)]
    trend_dots = np.vstack([trend_dots[:145], extra_c])

    return (GX, GY, trend, trend_dots, pts,
            (v_i, keep_i), (v_ii, keep_ii), (v_iii, keep_diff), (v_iv, keep_diff),
            (v_v, keep_pwr), (v_vi, keep_pwr), (v_vii, keep_diff), (v_viii, keep_diff),
            (v_x, keep_urb))


def build_figure(out_png: Path):
    rng = np.random.default_rng(42)
    (stack_colors, bar_colors, band_color, band_line_color,
     corridor_red, corridor_green, cmap_seq, cmap_div) = _pick_colors_and_cmaps()

    main_ring, corridor, sites = _get_region_geometry()
    poly_path = MplPath(main_ring)
    corridor_path = MplPath(corridor)
    # Filter monitoring sites cleanly inside the polygon
    sites = sites[poly_path.contains_points(sites)]

    (GX, GY, trend, trend_dots, pts,
     d_i, d_ii, d_iii, d_iv, d_v, d_vi, d_vii, d_viii, d_x) = _generate_spatial_fields(
        poly_path, corridor_path, rng
    )

    # Match reference image aspect ratio: 2159 x 2427 => AR = 0.8896
    fig = plt.figure(figsize=(10.0, 11.24), facecolor="#FFFFFF")

    # Tiny white corner anchors to lock tight-bbox aspect ratio close to 0.89
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=1.0, color="#FEFEFE", zorder=0)

    # =========================================================================
    # Panel a: Stacked area time series (2000-2023)
    # =========================================================================
    ax_a = fig.add_axes([0.312, 0.728, 0.398, 0.228])
    years = np.arange(2000, 2024)
    # Digitized closely from reference stacked area curve
    bc   = np.array([1.7, 1.8, 1.7, 1.8, 1.9, 1.9, 1.9, 1.9, 2.1, 1.9, 1.9, 2.0, 2.1, 2.0, 2.1, 2.0, 2.1, 2.1, 2.2, 2.0, 1.9, 2.0, 2.0, 2.0])
    dust = np.array([16.0, 14.3, 16.9, 15.8, 16.1, 14.0, 13.0, 11.3, 15.1, 13.9, 12.6, 13.6, 17.6, 14.0, 15.0, 14.5, 14.6, 14.9, 19.0, 14.7, 11.6, 15.9, 16.1, 14.8])
    salt = np.array([2.2, 1.9, 2.1, 2.0, 2.1, 1.8, 1.7, 1.6, 1.8, 1.6, 1.7, 1.8, 2.3, 1.9, 2.0, 2.2, 2.2, 2.1, 2.1, 1.8, 1.4, 2.1, 2.0, 1.9])
    org  = np.array([6.5, 7.6, 8.2, 8.1, 8.4, 7.6, 8.0, 9.2, 9.1, 9.0, 9.2, 11.4, 9.6, 9.7, 9.3, 9.3, 9.7, 10.6, 10.2, 8.6, 8.6, 10.2, 9.5, 9.2])
    sulf = np.array([6.2, 8.4, 7.7, 7.7, 8.3, 8.7, 8.8, 10.5, 11.8, 10.6, 10.1, 10.5, 10.4, 10.1, 12.1, 11.0, 12.4, 13.3, 11.0, 11.4, 12.0, 11.5, 11.2, 12.9])

    y_stack = np.vstack([bc, dust, salt, org, sulf])
    total = y_stack.sum(axis=0)

    # Shaded anomaly window (2018-2020) above total curve up to 50
    idx18 = np.where(years == 2018)[0][0]
    idx20 = np.where(years == 2020)[0][0]
    xs_band = years[idx18:idx20 + 1]
    ys_band_low = total[idx18:idx20 + 1]
    ax_a.fill_between(xs_band, ys_band_low, 50.0, color=band_color, alpha=0.88, linewidth=0, zorder=0)

    # Stacked area fill (order bottom->top)
    ax_a.stackplot(
        years, y_stack,
        colors=stack_colors,
        alpha=1.0,
        linewidth=0.0,
        zorder=2,
    )

    # Vertical dashed boundary lines at 2018 and 2020
    ax_a.axvline(2018, color=band_line_color, linestyle="--", linewidth=1.35, zorder=4)
    ax_a.axvline(2020, color=band_line_color, linestyle="--", linewidth=1.35, zorder=4)
    ax_a.text(2019.0, 30.2, "异常扰动期", rotation=90, ha="center", va="center",
              fontsize=9.3, color="#FFFFFF", zorder=5)

    ax_a.set_xlim(2000, 2023)
    ax_a.set_ylim(0, 50)
    ax_a.set_xticks([2000, 2005, 2010, 2015, 2020, 2023])
    ax_a.set_yticks([0, 10, 20, 30, 40, 50])
    ax_a.set_xlabel("年份", fontsize=10.5, labelpad=4)
    ax_a.set_ylabel(r"表层综合指标 ($\mu\mathrm{g\ m^{-3}}$)", fontsize=10.5, labelpad=5)
    ax_a.tick_params(axis="both", labelsize=9.2, width=0.9, length=3.5)
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.9)
        sp.set_color("#222222")

    # Legend above panel a matching original order (2 rows, 3 cols)
    legend_handles = [
        Line2D([0], [0], color=stack_colors[2], lw=2.4, label="盐雾组分"),
        Line2D([0], [0], color=stack_colors[1], lw=2.4, label="粉尘组分"),
        Line2D([0], [0], color=stack_colors[3], lw=2.4, label="有机组分"),
        Line2D([0], [0], color=stack_colors[4], lw=2.4, label="硫化物组分"),
        Line2D([0], [0], color=stack_colors[0], lw=2.4, label="碳质组分"),
    ]
    ax_a.legend(
        handles=legend_handles,
        loc="lower left",
        bbox_to_anchor=(-0.03, 1.03),
        ncol=3,
        frameon=False,
        fontsize=9.6,
        handlelength=1.05,
        handletextpad=0.45,
        columnspacing=1.05,
        labelspacing=0.45,
    )

    fig.text(0.252, 0.992, "a", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    # =========================================================================
    # Panel b: 10 regional map subplots (i)-(x)
    # =========================================================================
    fig.text(0.008, 0.668, "b", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    def _draw_map(rect, title, corr_col, sc_data=None, raster=None, cmap=None,
                  vmin=0, vmax=1, pt_size=2.0, pt_alpha=0.88, trend_dots_pts=None):
        ax = fig.add_axes(rect)
        ax.set_facecolor("none")

        if raster is not None:
            rx, ry, rz = raster
            ax.pcolormesh(rx, ry, rz, cmap=cmap, vmin=vmin, vmax=vmax, shading="auto", zorder=1)

        if sc_data is not None:
            vals, keep = sc_data
            ax.scatter(
                pts[keep, 0], pts[keep, 1],
                c=vals[keep], cmap=cmap, vmin=vmin, vmax=vmax,
                s=pt_size, edgecolors="none", alpha=pt_alpha, zorder=2, rasterized=True,
            )

        # Region outer boundary
        poly_patch = MplPolygon(main_ring, closed=True, facecolor="none", edgecolor="#1A1A1A", linewidth=0.85, zorder=4)
        ax.add_patch(poly_patch)

        # Stepped core corridor outline
        ax.plot(corridor[:, 0], corridor[:, 1], color=corr_col, linewidth=1.0, zorder=5)

        # Representative monitoring site markers
        if trend_dots_pts is not None:
            ax.scatter(trend_dots_pts[:, 0], trend_dots_pts[:, 1], s=4.8,
                       facecolor="#111111", edgecolor="none", zorder=6)
        else:
            ax.scatter(sites[:, 0], sites[:, 1], s=7.0,
                       facecolor="none", edgecolor="#111111", linewidth=0.58, zorder=6)

        ax.set_xlim(67.2, 98.2)
        ax.set_ylim(7.2, 36.2)
        ax.set_aspect(1.06)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(title, fontsize=9.8, pad=4.0, color="#111111")
        return ax

    def _add_cbar(ax_rect, cmap, vmin, vmax, ticks, label, label_rot=270, labelpad=13.5, cb_dx=0.004, cb_w=0.0058):
        x0, y0, w, h = ax_rect
        cax = fig.add_axes([x0 + w + cb_dx, y0 + 0.014, cb_w, h - 0.072])
        norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
        sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
        sm.set_array([])
        cb = fig.colorbar(sm, cax=cax, extend="both", extendfrac=0.07)
        cb.set_ticks(ticks)
        cb.ax.tick_params(labelsize=8.4, length=2.2, width=0.72, pad=2.4)
        cb.outline.set_linewidth(0.7)
        cb.set_label(label, fontsize=8.9, rotation=label_rot, labelpad=labelpad)
        return cb

    # Grid geometry carefully spaced so zero labels/colorbars overlap
    map_w = 0.180
    map_h = 0.184
    col_xs = [0.008, 0.262, 0.514, 0.764]
    row_ys = [0.460, 0.260, 0.058]

    # Row 1: (i)-(iv)
    r1_i   = [col_xs[0], row_ys[0], map_w, map_h]
    r1_ii  = [col_xs[1], row_ys[0], map_w, map_h]
    r1_iii = [col_xs[2], row_ys[0], map_w, map_h]
    r1_iv  = [col_xs[3], row_ys[0], map_w, map_h]

    _draw_map(r1_i,   "(i) 再分析综合指标 (2000)",   corridor_red, sc_data=d_i,   cmap=cmap_seq, vmin=0, vmax=80, pt_size=1.35)
    _add_cbar(r1_i, cmap_seq, 0, 80, [0, 16, 32, 48, 64, 80], "表层指标\n" + r"($\mu\mathrm{g\ m^{-3}}$)", labelpad=20.5, cb_dx=0.003)

    _draw_map(r1_ii,  "(ii) 再分析综合指标 (2020)",  corridor_red, sc_data=d_ii,  cmap=cmap_seq, vmin=0, vmax=80, pt_size=1.35)

    _draw_map(r1_iii, "(iii) 再分析差值",            corridor_red, sc_data=d_iii, cmap=cmap_div, vmin=-10, vmax=10, pt_size=1.25)
    _add_cbar(r1_iii, cmap_div, -10, 10, [-10, -5, 0, 5, 10], "差值", labelpad=11.0, cb_dx=0.004)

    _draw_map(r1_iv,  "(iv) 再分析相对差值 (%)",     corridor_red, sc_data=d_iv,  cmap=cmap_div, vmin=-20, vmax=20, pt_size=1.25)
    _add_cbar(r1_iv, cmap_div, -20, 20, [-20, -10, 0, 10, 20], "相对变化 (%)", labelpad=11.5, cb_dx=0.003)

    # Row 2: (v)-(viii)
    r2_v    = [col_xs[0], row_ys[1], map_w, map_h]
    r2_vi   = [col_xs[1], row_ys[1], map_w, map_h]
    r2_vii  = [col_xs[2], row_ys[1], map_w, map_h]
    r2_viii = [col_xs[3], row_ys[1], map_w, map_h]

    _draw_map(r2_v,    "(v) 能源部门指标 (2000)",   corridor_red, sc_data=d_v,    cmap=cmap_seq, vmin=0, vmax=20, pt_size=1.30)
    _add_cbar(r2_v, cmap_seq, 0, 20, [0, 4, 8, 12, 16, 20], "表层指标\n" + r"($\mu\mathrm{g\ m^{-3}}$)", labelpad=20.5, cb_dx=0.003)

    _draw_map(r2_vi,   "(vi) 能源部门指标 (2020)",  corridor_red, sc_data=d_vi,   cmap=cmap_seq, vmin=0, vmax=20, pt_size=1.30)

    _draw_map(r2_vii,  "(vii) 能源部门差值",        corridor_red, sc_data=d_vii,  cmap=cmap_div, vmin=-10, vmax=10, pt_size=1.20)
    _add_cbar(r2_vii, cmap_div, -10, 10, [-10, -5, 0, 5, 10], "差值", labelpad=11.0, cb_dx=0.004)

    _draw_map(r2_viii, "(viii) 能源部门相对差值 (%)", corridor_red, sc_data=d_viii, cmap=cmap_div, vmin=-500, vmax=500, pt_size=1.20)
    _add_cbar(r2_viii, cmap_div, -500, 500, [-500, -250, 0, 250, 500], "相对变化 (%)", labelpad=11.5, cb_dx=0.003)

    # Row 3 left: (ix)-(x)
    r3_ix = [col_xs[0], row_ys[2], map_w, map_h]
    r3_x  = [col_xs[1], row_ys[2], map_w, map_h]

    _draw_map(r3_ix, "(ix) 再分析指标趋势", corridor_green, raster=(GX, GY, trend), cmap=cmap_div,
              vmin=-6, vmax=6, trend_dots_pts=trend_dots)
    _add_cbar(r3_ix, cmap_div, -6, 6, [-6, -3, 0, 3, 6], "每十年表层变化", labelpad=12.5, cb_dx=0.003)

    _draw_map(r3_x, "(x) 城区再分析指标趋势", corridor_green, sc_data=d_x, cmap=cmap_div,
              vmin=-6, vmax=6, pt_size=1.35)

    # =========================================================================
    # Panel c: Diverging relative difference bar chart (bottom right)
    # =========================================================================
    fig.text(0.625, 0.266, "c", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    ax_c = fig.add_axes([0.678, 0.088, 0.270, 0.162])
    cats = ["再分析A", "模式模拟", "能源部门", "工业部门", "交通部门", "其他部门"]
    vals = [25.0, 16.0, 392.0, 86.0, -42.0, -10.0]
    x_pos = np.arange(len(cats))

    ax_c.bar(x_pos, vals, width=0.60, color=bar_colors, edgecolor="none", zorder=3)
    ax_c.axhline(0, color="#222222", linewidth=0.85, zorder=4)

    ax_c.set_title("相对差值 (%)", fontsize=10.5, pad=6.5, color="#111111")
    ax_c.set_xticks(x_pos)
    ax_c.set_xticklabels(cats, rotation=90, fontsize=9.2, color="#111111")
    ax_c.set_ylim(-100, 425)
    ax_c.set_yticks([-100, 0, 100, 200, 300, 400])
    ax_c.set_ylabel("指标变化 (%)", fontsize=10.0, labelpad=4)
    ax_c.tick_params(axis="y", labelsize=9.0, width=0.85, length=3.2)
    ax_c.tick_params(axis="x", length=3.0, width=0.8, pad=3.5)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.9)
    ax_c.spines["bottom"].set_linewidth(0.9)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
