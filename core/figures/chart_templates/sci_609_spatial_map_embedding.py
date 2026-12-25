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
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, PathPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Inlined Natural Earth 110m world polygons (176 ISO-3 countries, standalone, zero external deps)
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


def _mercator_y(lat: np.ndarray | float) -> np.ndarray | float:
    lat_r = np.deg2rad(np.clip(lat, -85.0, 85.0))
    return np.rad2deg(np.log(np.tan(np.pi / 4.0 + lat_r / 2.0)))


def _project_ll(pts: np.ndarray | list[tuple[float, float]]) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    out = np.empty_like(arr)
    out[:, 0] = arr[:, 0]
    out[:, 1] = _mercator_y(arr[:, 1])
    return out


def _smooth_closed(pts: list[tuple[float, float]], n_sub: int = 3) -> np.ndarray:
    """Chaikin corner-cutting smoothing for natural organic coastlines."""
    arr = np.asarray(pts, dtype=np.float64)
    for _ in range(n_sub):
        n = len(arr)
        nxt = np.roll(arr, -1, axis=0)
        q = 0.75 * arr + 0.25 * nxt
        r = 0.25 * arr + 0.75 * nxt
        out = np.empty((2 * n, 2), dtype=np.float64)
        out[0::2] = q
        out[1::2] = r
        arr = out
    return arr


def _regional_land_polygons() -> tuple[list[np.ndarray], list[np.ndarray]]:
    """High-resolution regional coastlines (lon, lat) matching Denmark & Kattegat/Baltic margins."""
    # Jutland + Schleswig-Holstein + Mecklenburg (mainland west/south)
    jutland_main = [
        (7.50, 53.70), (14.60, 53.70), (14.55, 54.08), (14.10, 53.95),
        (13.68, 54.15), (13.38, 54.10), (12.95, 54.36), (12.40, 54.44),
        (11.98, 54.18), (11.55, 54.06), (10.95, 53.98), (10.78, 54.08),
        (11.02, 54.30), (10.92, 54.37), (10.56, 54.32), (10.18, 54.34),
        (10.16, 54.48), (9.92, 54.49), (10.02, 54.68), (9.78, 54.78),
        (9.45, 54.82), (9.52, 54.96), (9.46, 55.08), (9.52, 55.26),
        (9.66, 55.46), (9.48, 55.52), (9.78, 55.66), (9.86, 55.72),
        (10.02, 55.82), (10.18, 55.88), (10.22, 56.06), (10.22, 56.18),
        (10.52, 56.20), (10.88, 56.18), (10.95, 56.38), (10.80, 56.52),
        (10.38, 56.61), (10.28, 56.72), (10.32, 56.98), (10.30, 57.14),
        (10.48, 57.28), (10.54, 57.45), (10.46, 57.62), (10.64, 57.76),
        (10.46, 57.70), (10.14, 57.58), (9.82, 57.46), (9.70, 57.25),
        (9.38, 57.15), (9.02, 57.12), (8.62, 57.12), (8.42, 56.92),
        (8.22, 56.72), (8.12, 56.40), (8.10, 56.10), (8.12, 55.80),
        (8.08, 55.56), (8.34, 55.44), (8.45, 55.25), (8.62, 55.08),
        (8.68, 54.82), (8.78, 54.60), (8.86, 54.38), (8.65, 54.30),
        (8.98, 54.15), (8.85, 53.95), (8.30, 53.90), (7.50, 53.85),
    ]
    # North Frisian / Rømø / Fanø / Sylt barrier islands
    sylt = [(8.31, 54.78), (8.42, 54.86), (8.41, 54.96), (8.35, 55.04), (8.29, 54.93)]
    fohr = [(8.40, 54.68), (8.57, 54.69), (8.56, 54.75), (8.42, 54.75)]
    romo = [(8.49, 55.08), (8.58, 55.10), (8.58, 55.19), (8.52, 55.20)]
    fano = [(8.36, 55.34), (8.45, 55.36), (8.44, 55.46), (8.38, 55.46)]

    # Funen (Fyn)
    funen = [
        (9.72, 55.42), (9.88, 55.54), (10.16, 55.53), (10.35, 55.60),
        (10.56, 55.55), (10.68, 55.46), (10.80, 55.32), (10.78, 55.18),
        (10.58, 55.06), (10.32, 55.08), (10.10, 55.10), (9.92, 55.24),
        (9.82, 55.35),
    ]
    als = [(9.66, 54.88), (9.96, 54.88), (10.05, 54.96), (9.85, 55.06), (9.70, 55.02)]
    aero = [(10.22, 54.91), (10.48, 54.84), (10.52, 54.89), (10.26, 54.95)]
    langeland = [(10.69, 54.73), (10.82, 54.78), (10.92, 55.02), (10.96, 55.16), (10.86, 55.17), (10.78, 54.96)]
    tasinge = [(10.55, 54.96), (10.68, 54.98), (10.67, 55.05), (10.54, 55.04)]
    samso = [(10.54, 55.76), (10.66, 55.79), (10.67, 55.94), (10.56, 55.95), (10.53, 55.86)]

    # Zealand (Sjælland)
    zealand = [
        (11.08, 55.74), (11.22, 55.72), (11.42, 55.79), (11.54, 55.89),
        (11.66, 55.96), (11.78, 55.88), (11.94, 55.87), (12.06, 56.00),
        (12.28, 56.13), (12.48, 56.13), (12.68, 56.03), (12.60, 55.86),
        (12.66, 55.66), (12.48, 55.54), (12.32, 55.46), (12.50, 55.34),
        (12.40, 55.20), (12.18, 55.10), (12.06, 54.99), (11.82, 55.09),
        (11.60, 55.19), (11.30, 55.18), (11.12, 55.34), (11.04, 55.55),
        (10.92, 55.72),
    ]
    amager = [(12.55, 55.54), (12.68, 55.56), (12.68, 55.66), (12.57, 55.67)]
    lolland = [
        (11.02, 54.82), (11.24, 54.92), (11.56, 54.92), (11.82, 54.86),
        (11.86, 54.72), (11.66, 54.64), (11.34, 54.66), (11.04, 54.72),
    ]
    falster = [
        (11.82, 54.88), (12.02, 54.96), (12.14, 54.82), (12.06, 54.62),
        (11.96, 54.56), (11.86, 54.68),
    ]
    mon = [(12.18, 54.95), (12.52, 54.96), (12.56, 55.03), (12.36, 55.05), (12.20, 55.01)]
    bornholm = [(14.74, 55.08), (14.90, 55.02), (15.10, 55.09), (15.05, 55.20), (14.84, 55.26), (14.74, 55.17)]

    # Kattegat islands
    laeso = [(10.88, 57.24), (11.18, 57.28), (11.16, 57.33), (10.92, 57.30)]
    anholt = [(11.50, 56.68), (11.66, 56.71), (11.62, 56.74), (11.50, 56.72)]

    # German Baltic islands: Fehmarn & Rügen & Usedom
    fehmarn = [(11.02, 54.44), (11.20, 54.42), (11.28, 54.47), (11.14, 54.52), (11.02, 54.49)]
    rugen = [
        (13.18, 54.22), (13.48, 54.18), (13.70, 54.25), (13.66, 54.40),
        (13.54, 54.48), (13.36, 54.56), (13.16, 54.42), (13.10, 54.34),
    ]
    usedom = [(13.80, 53.98), (14.22, 53.92), (14.12, 54.08), (13.78, 54.10)]

    # Southern Sweden (Skåne, Halland, Blekinge)
    sweden = [
        (11.98, 58.15), (15.80, 58.15), (15.80, 56.10), (15.10, 56.14),
        (14.62, 56.08), (14.32, 55.88), (14.34, 55.62), (14.22, 55.44),
        (13.82, 55.38), (13.35, 55.34), (12.92, 55.40), (12.94, 55.58),
        (13.00, 55.72), (12.84, 55.90), (12.68, 56.06), (12.56, 56.24),
        (12.88, 56.34), (12.80, 56.52), (12.78, 56.72), (12.50, 56.92),
        (12.30, 57.16), (12.14, 57.40), (11.98, 57.64), (11.86, 57.90),
    ]

    # Inland water cutouts (Limfjord, Roskilde Fjord) drawn in sea color
    limfjord = [
        (8.22, 56.70), (8.48, 56.74), (8.62, 56.90), (8.88, 56.98),
        (9.18, 57.02), (9.48, 57.05), (9.88, 57.06), (10.30, 57.01),
        (10.30, 56.96), (9.90, 57.00), (9.52, 56.98), (9.24, 56.86),
        (9.05, 56.66), (8.86, 56.58), (8.66, 56.66), (8.45, 56.60),
        (8.22, 56.66),
    ]
    roskilde = [
        (11.96, 55.94), (12.04, 55.82), (12.08, 55.66), (12.03, 55.65),
        (11.98, 55.80), (11.90, 55.92),
    ]
    isefjord = [
        (11.74, 55.90), (11.82, 55.76), (11.82, 55.66), (11.72, 55.68),
        (11.68, 55.84),
    ]
    ringkobing = [
        (8.12, 55.94), (8.24, 55.92), (8.24, 56.08), (8.12, 56.06),
    ]

    raw_lands = [
        jutland_main, sylt, fohr, romo, fano, funen, als, aero, langeland,
        tasinge, samso, zealand, amager, lolland, falster, mon, bornholm,
        laeso, anholt, fehmarn, rugen, usedom, sweden,
    ]
    raw_waters = [limfjord, roskilde, isefjord, ringkobing]
    lands = [_project_ll(_smooth_closed(p, 2)) for p in raw_lands]
    waters = [_project_ll(_smooth_closed(p, 2)) for p in raw_waters]
    return lands, waters


def _build_hillshade(
    lon_lim: tuple[float, float],
    lat_lim: tuple[float, float],
    nx: int = 560,
    ny: int = 560,
) -> tuple[np.ndarray, list[float]]:
    """Synthetic multi-octave NW-lit terrain relief clipped cleanly in panel a."""
    rng = np.random.default_rng(202401)
    y0, y1 = float(_mercator_y(lat_lim[0])), float(_mercator_y(lat_lim[1]))
    xs = np.linspace(lon_lim[0], lon_lim[1], nx)
    ys = np.linspace(y0, y1, ny)
    Xg, Yg = np.meshgrid(xs, ys)

    # Multi-scale glacial moraine relief matching Denmark/Skåne/N. Germany texture (velvety smooth Nature DEM)
    z = np.zeros((ny, nx), dtype=np.float64)
    for sigma, amp in [(34.0, 0.50), (16.0, 0.30), (8.0, 0.14), (3.8, 0.06)]:
        noise = rng.standard_normal((ny, nx))
        z += amp * gaussian_filter(noise, sigma=sigma)

    # Macro topographic bias (higher in Skåne/Halland ridge, east Jutland hills, central Zealand)
    z += 0.62 * np.exp(-((Xg - 13.4) ** 2 / 1.5 + (Yg - _mercator_y(56.5)) ** 2 / 1.5))
    z += 0.50 * np.exp(-((Xg - 13.0) ** 2 / 0.9 + (Yg - _mercator_y(57.4)) ** 2 / 1.1))
    z += 0.38 * np.exp(-((Xg - 9.4) ** 2 / 0.7 + (Yg - _mercator_y(56.0)) ** 2 / 1.3))
    z += 0.30 * np.exp(-((Xg - 11.7) ** 2 / 0.5 + (Yg - _mercator_y(55.5)) ** 2 / 0.45))
    z += 0.35 * np.exp(-((Xg - 10.6) ** 2 / 2.2 + (Yg - _mercator_y(54.1)) ** 2 / 0.55))

    # Normalize elevation and compute soft NW hillshade
    z = (z - z.min()) / (z.max() - z.min() + 1e-12)
    gy, gx = np.gradient(z)
    az = np.deg2rad(315.0)
    alt = np.deg2rad(48.0)
    slope = np.arctan(4.2 * np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    hs = (
        np.sin(alt) * np.cos(slope)
        + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    )
    hs = 0.42 * hs + 0.58 * (1.0 - 0.62 * z)
    hs = np.clip((hs - np.percentile(hs, 2)) / (np.percentile(hs, 98) - np.percentile(hs, 2) + 1e-12), 0.0, 1.0)
    return hs, [lon_lim[0], lon_lim[1], y0, y1]


def _make_clip_path(lands: list[np.ndarray]) -> MplPath:
    verts = []
    codes = []
    for poly in lands:
        closed = np.vstack([poly, poly[0]])
        verts.append(closed)
        c = np.full(len(closed), MplPath.LINETO, dtype=np.uint8)
        c[0] = MplPath.MOVETO
        c[-1] = MplPath.CLOSEPOLY
        codes.append(c)
    return MplPath(np.vstack(verts), np.concatenate(codes))


def _generate_map_samples(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate realistic clustered sample sites across Denmark (lon, lat, phase_idx 0..4)."""
    # Anchor clusters faithfully reflecting Jutland, Funen, Zealand, Lolland, Bornholm density
    pts: list[tuple[float, float, int]] = [
        # Northern Jutland / Limfjord
        (9.58, 57.58, 2), (9.92, 57.50, 4), (8.98, 57.08, 0), (9.08, 57.07, 0),
        (9.05, 57.02, 0), (9.16, 57.04, 0), (9.46, 57.09, 0), (9.68, 56.68, 2),
        # East Jutland / Djursland
        (10.34, 56.56, 0), (10.42, 56.58, 4), (10.50, 56.60, 0), (10.58, 56.61, 0),
        (10.74, 56.62, 0), (10.82, 56.58, 0), (10.46, 56.48, 0), (10.35, 56.44, 4),
        (10.52, 56.46, 0), (10.66, 56.48, 0), (10.28, 56.34, 4), (10.44, 56.28, 0),
        (10.02, 56.14, 0), (10.12, 56.08, 2),
        # Little Belt / South Jutland
        (9.92, 56.00, 4), (9.80, 55.94, 0), (9.74, 55.90, 4), (9.68, 55.86, 4),
        (9.62, 55.82, 4), (9.58, 55.76, 4), (9.65, 55.72, 2), (9.78, 55.74, 0),
        (9.86, 55.66, 0), (9.90, 55.56, 2), (9.52, 55.44, 0), (9.46, 55.38, 0),
        (9.62, 55.34, 0), (9.92, 55.32, 0), (9.86, 55.24, 0), (9.82, 55.02, 3),
        # Funen & surrounding islands
        (10.18, 55.42, 0), (10.34, 55.48, 0), (10.42, 55.38, 0), (10.36, 55.24, 0),
        (10.58, 55.18, 4), (10.74, 55.12, 2), (10.82, 54.96, 2), (10.76, 54.78, 4),
        # West & Central Zealand
        (11.12, 55.70, 0), (11.24, 55.68, 2), (11.30, 55.78, 0), (11.42, 55.64, 2),
        (11.50, 55.58, 0), (11.48, 55.48, 2), (11.42, 55.40, 2), (11.32, 55.36, 2),
        (11.20, 55.28, 0), (11.34, 55.22, 0), (11.44, 55.20, 4), (11.28, 55.14, 0),
        (11.18, 55.12, 0), (11.52, 55.28, 2), (11.68, 55.26, 0), (11.78, 55.34, 2),
        (11.70, 55.46, 0), (11.84, 55.54, 4), (11.90, 55.64, 4),
        # North & East Zealand (Copenhagen / Roskilde / Helsingør)
        (11.76, 55.82, 2), (11.62, 55.88, 1), (11.82, 55.90, 2), (11.94, 55.94, 0),
        (12.06, 55.98, 2), (12.18, 55.92, 0), (12.28, 55.98, 0), (12.38, 56.02, 0),
        (12.48, 56.04, 0), (12.56, 56.02, 0), (12.44, 55.92, 0), (12.54, 55.92, 0),
        (12.32, 55.84, 0), (12.44, 55.84, 2), (12.52, 55.82, 0), (12.22, 55.76, 4),
        (12.32, 55.74, 0), (12.42, 55.74, 0), (12.12, 55.68, 0), (12.22, 55.68, 2),
        (12.32, 55.64, 2), (12.42, 55.62, 0), (12.28, 55.54, 4), (12.38, 55.52, 0),
        (12.14, 55.44, 0), (12.26, 55.40, 2), (12.36, 55.34, 4), (12.28, 55.28, 0),
        (12.02, 55.48, 2), (11.98, 55.34, 0), (12.08, 55.22, 2),
        # Lolland / Falster / Møn
        (11.68, 54.82, 0), (11.82, 54.82, 2), (11.94, 54.82, 0), (12.04, 54.78, 0),
        (11.88, 54.70, 0), (12.08, 54.68, 4), (12.18, 54.74, 4), (12.42, 54.96, 2),
        (12.48, 54.82, 2), (12.10, 54.90, 4), (11.98, 54.92, 0),
        # Bornholm
        (14.94, 55.12, 4),
        # Minor extra inland dots mirroring dense Zealand/Funen/Jutland map
        (10.06, 55.60, 0), (11.38, 55.70, 0), (11.46, 55.68, 1), (11.58, 55.72, 2),
        (11.54, 55.52, 2), (11.62, 55.40, 0), (11.96, 55.58, 2), (12.18, 55.82, 2),
        (12.28, 55.90, 0), (12.36, 55.68, 2), (12.18, 55.60, 4), (12.06, 55.38, 2),
        (11.52, 54.86, 2),
    ]
    arr = np.asarray(pts, dtype=np.float64)
    # Tiny jitter so co-located grid sites look organic but stay tightly clustered
    lon = arr[:, 0] + rng.normal(0.0, 0.015, size=len(arr))
    lat = arr[:, 1] + rng.normal(0.0, 0.010, size=len(arr))
    phase = arr[:, 2].astype(int)
    return lon, lat, phase


def _generate_pca_data(rng: np.random.Generator) -> dict[str, np.ndarray]:
    """Generate background reference PCA cloud + hollow bridge + 6 foreground phase clusters."""
    # Gray solid background reference cloud
    bg_parts = [
        # West HG cluster
        rng.multivariate_normal([-0.065, -0.036], [[2.8e-5, 1.8e-5], [1.8e-5, 2.2e-5]], 48),
        rng.multivariate_normal([-0.069, -0.048], [[2.2e-5, 1.2e-5], [1.2e-5, 1.8e-5]], 18),
        [[-0.077, -0.061], [-0.071, -0.052]],
        # HG cline (SW -> NE)
        np.column_stack([
            np.linspace(-0.060, -0.043, 55) + rng.normal(0, 0.0038, 55),
            np.linspace(-0.028, 0.046, 55) + rng.normal(0, 0.0045, 55),
        ]),
        # East HG dense head
        rng.multivariate_normal([-0.044, 0.040], [[2.0e-5, 8e-6], [8e-6, 5.5e-5]], 65),
        # Steppe cluster
        rng.multivariate_normal([-0.011, 0.037], [[2.8e-5, -1.0e-5], [-1.0e-5, 4.8e-5]], 60),
        rng.multivariate_normal([-0.004, 0.025], [[1.6e-5, -5e-6], [-5e-6, 2.0e-5]], 35),
        # Center post-Neolithic cloud
        rng.multivariate_normal([-0.011, 0.008], [[2.6e-5, 4e-6], [4e-6, 3.8e-5]], 160),
        rng.multivariate_normal([-0.003, -0.001], [[3.0e-5, -8e-6], [-8e-6, 2.5e-5]], 130),
        # Farmer cline (Late -> Early sweeping right & up)
        rng.multivariate_normal([0.002, -0.035], [[2.5e-5, -3e-6], [-3e-6, 2.2e-5]], 110),
        rng.multivariate_normal([0.015, -0.034], [[3.2e-5, 6e-6], [6e-6, 1.8e-5]], 95),
        rng.multivariate_normal([0.026, -0.028], [[2.2e-5, 1.0e-5], [1.0e-5, 2.2e-5]], 55),
        # Caucasus / Iran / Levant right wings
        rng.multivariate_normal([0.018, 0.000], [[4.0e-5, 4e-6], [4e-6, 3.2e-5]], 140),
        rng.multivariate_normal([0.020, 0.018], [[2.8e-5, -1.2e-5], [-1.2e-5, 3.0e-5]], 95),
        rng.multivariate_normal([0.016, 0.036], [[2.2e-5, 0], [0, 1.2e-5]], 28),
        rng.multivariate_normal([0.030, -0.002], [[1.6e-5, 2e-6], [2e-6, 2.2e-5]], 32),
        # Scattered bridge dots in middle
        rng.uniform([-0.048, -0.046], [-0.018, 0.015], size=(28, 2)),
    ]
    bg_solid = np.vstack([np.asarray(p, dtype=np.float64) for p in bg_parts])

    # Hollow gray circles (right bridge / Near East cloud)
    bg_hollow = np.vstack([
        rng.multivariate_normal([0.013, 0.019], [[2.0e-5, -6e-6], [-6e-6, 2.2e-5]], 65),
        rng.multivariate_normal([0.007, -0.008], [[2.5e-5, 4e-6], [4e-6, 2.5e-5]], 55),
        rng.multivariate_normal([0.022, 0.004], [[2.2e-5, -6e-6], [-6e-6, 2.4e-5]], 42),
        rng.multivariate_normal([0.013, -0.026], [[1.6e-5, 2e-6], [2e-6, 1.8e-5]], 25),
    ])

    # Foreground phase clusters (matching exact density & outliers of Fig 1b)
    p0_purple = np.vstack([
        rng.multivariate_normal([-0.065, -0.036], [[1.4e-5, 9e-6], [9e-6, 1.1e-5]], 40),
        np.array([[-0.074, -0.044], [-0.072, -0.042], [-0.054, -0.021], [-0.059, -0.031]]),
    ])
    p1_blue = np.array([
        [-0.0655, -0.0355], [-0.0638, -0.0368], [-0.0642, -0.0342],
        [0.0052, -0.0392],
    ])
    p2_lilac = np.vstack([
        rng.multivariate_normal([0.0018, -0.0352], [[1.8e-5, -2e-6], [-2e-6, 1.0e-5]], 42),
        np.array([[-0.011, -0.033], [-0.009, -0.036], [-0.050, 0.001]]),
    ])
    p3_orange = np.array([
        [-0.0545, 0.0068], [-0.0022, -0.0290], [-0.0050, -0.0362],
    ])
    p4_yellow = np.vstack([
        rng.multivariate_normal([-0.0098, 0.0050], [[6.5e-6, 2.0e-6], [2.0e-6, 1.0e-5]], 34),
        np.array([[-0.0110, 0.0242], [-0.0112, 0.0220]]),
    ])
    p5_white = rng.multivariate_normal([-0.0032, -0.0012], [[8.0e-6, -2.5e-6], [-2.5e-6, 8.0e-6]], 28)

    return {
        "bg_solid": bg_solid,
        "bg_hollow": bg_hollow,
        "p0": p0_purple,
        "p1": p1_blue,
        "p2": p2_lilac,
        "p3": p3_orange,
        "p4": p4_yellow,
        "p5": p5_white,
    }


def _generate_admixture_groups(rng: np.random.Generator) -> list[dict]:
    """Generate 12 stacked-component bar groups matching exact widths & profiles of Panel c.
    Component order bottom -> top: [dark_green, peach, mint_green, magenta]
    """
    def _bars(n: int, mean: tuple[float, float, float, float], noise: tuple[float, float, float, float]) -> np.ndarray:
        vals = rng.normal(loc=mean, scale=noise, size=(n, 4))
        vals = np.clip(vals, 0.0, 1.0)
        # Ensure rows sum strictly to 1.0
        vals /= vals.sum(axis=1, keepdims=True)
        return vals

    groups = []

    # 1. Ref A (Italy): ~6 bars, mostly mint green
    g1 = _bars(6, (0.01, 0.00, 0.96, 0.03), (0.01, 0.00, 0.02, 0.01))
    groups.append({"key": "ref_a", "label": "参考A", "super": None, "marker": None, "bars": g1, "x_idx": []})

    # 2. Ref 1 (Sweden under 基准组): ~12 bars, 60% mint green, 38% magenta
    g2 = _bars(12, (0.01, 0.00, 0.60, 0.39), (0.01, 0.00, 0.03, 0.03))
    groups.append({"key": "ref_s", "label": "区域1", "super": "基准组", "marker": None, "bars": g2, "x_idx": []})

    # 3. Ref 2 (Russia under 基准组): ~12 bars, 24% mint green, 74% magenta
    g3 = _bars(12, (0.02, 0.00, 0.24, 0.74), (0.02, 0.00, 0.03, 0.04))
    groups.append({"key": "ref_r", "label": "区域2", "super": "基准组", "marker": None, "bars": g3, "x_idx": []})

    # 4. Ref B (Anatolia Neolithic): ~7 bars, 84% peach, 15% magenta
    g4 = _bars(7, (0.00, 0.84, 0.01, 0.15), (0.00, 0.04, 0.01, 0.04))
    g4[-1, 3] = 0.04; g4[-1, 1] = 0.96
    groups.append({"key": "ref_b", "label": "参考组\nB型", "super": None, "marker": None, "bars": g4, "x_idx": []})

    # 5. Ref C (Steppe BA): ~9 bars, 53% dark green, 23% peach, 24% magenta
    g5 = _bars(9, (0.53, 0.23, 0.00, 0.24), (0.04, 0.04, 0.00, 0.04))
    groups.append({"key": "ref_c", "label": "参考组\nC型", "super": None, "marker": None, "bars": g5, "x_idx": [], "wide_gap_after": True})

    # 6. Phase 0 (早期阶段, purple dot): ~45 bars, ~95% mint green
    g6 = np.zeros((45, 4))
    g6[:, 2] = rng.uniform(0.92, 0.99, 45)
    g6[:, 3] = rng.uniform(0.00, 0.06, 45)
    g6[:, 0] = 1.0 - g6[:, 2] - g6[:, 3]
    g6[:, 0] = np.clip(g6[:, 0], 0.0, 0.05)
    g6[12:15, 2] = [0.76, 0.72, 0.80]; g6[12:15, 3] = [0.22, 0.26, 0.18]; g6[12:15, 0] = 0.02
    g6[18, 2] = 0.86; g6[18, 3] = 0.12; g6[18, 0] = 0.02
    g6 /= g6.sum(axis=1, keepdims=True)
    groups.append({"key": "p0", "label": "早期阶段", "super": None, "marker": 0, "bars": g6, "x_idx": [2, 10, 16, 17, 24, 27]})

    # 7. Phase 1 (过渡期 I, blue dot): ~5 bars, almost pure mint green
    g7 = _bars(5, (0.01, 0.00, 0.96, 0.03), (0.01, 0.00, 0.02, 0.01))
    groups.append({"key": "p1", "label": "过渡期 I", "super": None, "marker": 1, "bars": g7, "x_idx": [1]})

    # 8. Phase 2 (中期阶段, soft purple dot): ~48 bars, dominant peach + upper mint green
    g8 = _bars(48, (0.04, 0.72, 0.22, 0.02), (0.03, 0.06, 0.05, 0.015))
    g8[0:4, :] = [[0.01, 0.56, 0.42, 0.01], [0.02, 0.72, 0.25, 0.01], [0.01, 0.74, 0.24, 0.01], [0.03, 0.78, 0.18, 0.01]]
    g8[38:44, 0] = rng.uniform(0.05, 0.14, 6)
    g8[45:47, 3] = [0.34, 0.28]
    g8[45:47, 2] = [0.46, 0.52]
    g8[45:47, 1] = [0.10, 0.12]
    g8[45:47, 0] = [0.10, 0.08]
    g8 /= g8.sum(axis=1, keepdims=True)
    groups.append({
        "key": "p2", "label": "中期阶段", "super": None, "marker": 2, "bars": g8,
        "x_idx": [4, 7, 10, 12, 16, 17, 23, 27, 32, 35, 38, 42, 46],
    })

    # 9. Phase 3 (过渡期 II, orange dot): ~5 bars, mixed transitional
    g9 = np.array([
        [0.02, 0.46, 0.48, 0.04],
        [0.05, 0.40, 0.26, 0.29],
        [0.03, 0.62, 0.28, 0.07],
        [0.04, 0.74, 0.18, 0.04],
        [0.02, 0.70, 0.24, 0.04],
    ])
    groups.append({"key": "p3", "label": "过渡期 II", "super": None, "marker": 3, "bars": g9, "x_idx": [1, 3]})

    # 10. Phase 4 (后期阶段\n延伸期, yellow dot): ~36 bars, dark green base + peach + mint + magenta
    g10 = _bars(36, (0.50, 0.26, 0.10, 0.14), (0.06, 0.05, 0.03, 0.04))
    g10[0:2, :] = [[0.62, 0.12, 0.08, 0.18], [0.58, 0.14, 0.10, 0.18]]
    g10[5:10, 3] = rng.uniform(0.18, 0.24, 5)
    g10 /= g10.sum(axis=1, keepdims=True)
    groups.append({"key": "p4", "label": "后期阶段\n延伸期", "super": None, "marker": 4, "bars": g10, "x_idx": [1, 4, 21, 26, 31]})

    # 11. Phase 5 (扩展期 I, gray dot): ~6 bars
    g11 = _bars(6, (0.54, 0.28, 0.10, 0.08), (0.05, 0.04, 0.03, 0.03))
    groups.append({"key": "p5", "label": "扩展期 I", "super": None, "marker": 5, "bars": g11, "x_idx": []})

    # 12. Phase 6 (扩展期 II, white dot): ~98 bars
    g12 = _bars(98, (0.54, 0.28, 0.09, 0.09), (0.06, 0.05, 0.03, 0.035))
    # Subtle natural undulations matching the Viking Age tail
    wave = 0.04 * np.sin(np.linspace(0, 6.0 * np.pi, 98))
    g12[:, 0] = np.clip(g12[:, 0] + wave, 0.34, 0.72)
    g12[:, 1] = np.clip(g12[:, 1] - 0.6 * wave, 0.15, 0.44)
    # Occasional taller magenta dips
    for idx in [14, 15, 22, 23, 35, 36, 48, 62, 63, 74, 75, 88]:
        g12[idx, 3] += 0.09
    g12 /= g12.sum(axis=1, keepdims=True)
    groups.append({"key": "p6", "label": "扩展期 II", "super": None, "marker": 6, "bars": g12, "x_idx": []})

    return groups


def _resolve_colors() -> tuple[list[str], list[str], str, str]:
    """Return (phase_colors[7], bar_colors[4], ocean_hex, cmap_name_or_empty)."""
    recolor_on = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_on:
        pal = list(get_palette("auto"))
        while len(pal) < 7:
            pal = pal + pal
        phase_colors = [pal[0], pal[1], pal[2], pal[3], pal[4], "#CFCFCF", "#FFFFFF"]
        bar_colors = [pal[0], pal[3], pal[2], pal[1]]
        ocean_hex = "#D9E7F2"
    else:
        phase_colors = [
            "#440154",  # 早期阶段 (deep purple)
            "#557FC0",  # 过渡期 I (medium blue)
            "#86569E",  # 中期阶段 (soft purple)
            "#F18B6A",  # 过渡期 II (salmon orange)
            "#FDC225",  # 后期阶段 (golden yellow)
            "#CFCFCF",  # 扩展期 I (light gray)
            "#FFFFFF",  # 扩展期 II (white)
        ]
        # Panel c stacked bars: bottom -> top
        bar_colors = ["#2E8B57", "#FFD39B", "#74C978", "#8B0A50"]
        ocean_hex = "#E2E6E8"

    return phase_colors, bar_colors, ocean_hex, cmap_name


def build_figure() -> plt.Figure:
    rng = np.random.default_rng(42)

    # Invoke inlined Natural Earth 110m decoder (standalone verification)
    _world = load_world_lonlat()
    _regional_codes = [c for c in ("DNK", "SWE", "DEU") if c in _world]

    phase_colors, bar_colors, ocean_hex, cmap_name = _resolve_colors()

    fig = plt.figure(figsize=(17.245, 10.0), facecolor="#FFFFFF")

    # Exact 1:1 axes positions calibrated to reference 2147x1245
    ax_a = fig.add_axes([0.054, 0.270, 0.397, 0.716])
    ax_b = fig.add_axes([0.555, 0.282, 0.432, 0.702])
    ax_c = fig.add_axes([0.004, 0.020, 0.992, 0.140])

    # =========================================================================
    # PANEL A: Geographic Distribution Map (Denmark & Kattegat/Baltic region)
    # =========================================================================
    lon_lim = (7.95, 15.32)
    lat_lim = (53.86, 57.92)
    y_lim = (float(_mercator_y(lat_lim[0])), float(_mercator_y(lat_lim[1])))

    ax_a.set_facecolor(ocean_hex)
    lands, waters = _regional_land_polygons()

    # Subtle Natural Earth 110m context underlay (very faint) if requested
    for code in _regional_codes:
        for ring in _world[code]:
            if np.any((ring[:, 0] >= lon_lim[0] - 1) & (ring[:, 0] <= lon_lim[1] + 1)
                      & (ring[:, 1] >= lat_lim[0] - 1) & (ring[:, 1] <= lat_lim[1] + 1)):
                rp = _project_ll(ring)
                ax_a.add_patch(Polygon(rp, closed=True, facecolor="none", edgecolor="none", zorder=0))

    # Build terrain hillshade clipped strictly to regional land polygons
    hs, extent = _build_hillshade(lon_lim, lat_lim)
    clip_path = _make_clip_path(lands)
    clip_patch = PathPatch(clip_path, transform=ax_a.transData, facecolor="none", edgecolor="none")
    ax_a.add_patch(clip_patch)

    if cmap_name:
        map_cmap = plt.get_cmap(cmap_name)
        im_hs = ax_a.imshow(
            hs, origin="lower", extent=extent, aspect="auto",
            cmap=map_cmap, vmin=0.0, vmax=1.0, zorder=1,
        )
    else:
        im_hs = ax_a.imshow(
            hs, origin="lower", extent=extent, aspect="auto",
            cmap="gray", vmin=-0.95, vmax=1.22, zorder=1,
        )
    im_hs.set_clip_path(clip_patch)

    # Crisp thin dark coastlines
    for poly in lands:
        ax_a.add_patch(Polygon(poly, closed=True, facecolor="none", edgecolor="#505050", linewidth=0.55, zorder=2))
    # Inland fjord cutouts in sea color
    for wpoly in waters:
        ax_a.add_patch(Polygon(wpoly, closed=True, facecolor=ocean_hex, edgecolor="#5A5A5A", linewidth=0.40, zorder=3))

    # Sample site markers
    s_lon, s_lat, s_phase = _generate_map_samples(rng)
    s_y = _mercator_y(s_lat)
    for idx in range(len(s_lon)):
        ax_a.scatter(
            [s_lon[idx]], [s_y[idx]],
            s=40, c=phase_colors[s_phase[idx]],
            edgecolors="#111111", linewidths=0.75, zorder=5,
        )

    # North arrow (top-left inside map)
    ax_a.annotate(
        "", xy=(0.025, 0.985), xytext=(0.025, 0.895),
        xycoords="axes fraction",
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.22", lw=1.35, color="#111111"),
        zorder=7,
    )
    ax_a.text(0.025, 0.870, "北", transform=ax_a.transAxes, ha="center", va="top",
              fontsize=12.5, fontweight="bold", color="#111111", zorder=7)

    # Scale bar (bottom-left inside map): 100 km at ~55.5°N ≈ 1.58 deg lon
    bar_lon0, bar_lon1 = 8.18, 9.76
    bar_y = float(_mercator_y(54.02))
    ax_a.add_patch(Rectangle(
        (bar_lon0 - 0.14, bar_y - 0.13), (bar_lon1 - bar_lon0) + 0.28, 0.56,
        facecolor="#F4F5F6", edgecolor="#999999", linewidth=0.6, alpha=0.88, zorder=6,
    ))
    ax_a.plot([bar_lon0, bar_lon1], [bar_y, bar_y], color="#111111", lw=3.0, solid_capstyle="butt", zorder=7)
    ax_a.text(0.5 * (bar_lon0 + bar_lon1), bar_y + 0.14, "100 km", ha="center", va="bottom",
              fontsize=11.5, color="#111111", zorder=7)

    # Translucent 2-column legend box (top-right inside map, generous row spacing)
    leg_box = Rectangle(
        (0.468, 0.705), 0.532, 0.295,
        transform=ax_a.transAxes, facecolor="#EBEBEB", edgecolor="#B8B8B8",
        linewidth=0.6, alpha=0.92, zorder=8,
    )
    ax_a.add_patch(leg_box)
    ax_a.text(0.490, 0.974, "校准时间 (年)", transform=ax_a.transAxes, fontsize=11.0,
              fontweight="normal", color="#111111", va="top", ha="left", zorder=9)
    ax_a.text(0.750, 0.974, "时期阶段", transform=ax_a.transAxes, fontsize=11.0,
              fontweight="normal", color="#111111", va="top", ha="left", zorder=9)

    leg_rows = [
        ("11,700–5,900", "早期阶段", 0),
        ("5,900–5,800", "过渡期 I", 1),
        ("5,800–4,800", "中期阶段", 2),
        ("4,800–4,600", "过渡期 II", 3),
        ("4,600–3,000", "后期至末期\n延伸阶段", 4),
    ]
    row_ys = [0.916, 0.876, 0.836, 0.796, 0.752]
    for (age_txt, phase_txt, c_idx), ry in zip(leg_rows, row_ys):
        is_two = "\n" in phase_txt
        ax_a.scatter(
            [0.503], [ry], transform=ax_a.transAxes, s=110,
            c=phase_colors[c_idx], edgecolors="#111111", linewidths=1.0, zorder=9,
        )
        ax_a.text(0.545, ry, age_txt, transform=ax_a.transAxes, fontsize=10.3,
                  color="#111111", va="center", ha="left", zorder=9)
        ax_a.text(0.750, ry + (0.012 if is_two else 0.0), phase_txt,
                  transform=ax_a.transAxes, fontsize=10.0, color="#111111",
                  va=("top" if is_two else "center"), ha="left", linespacing=1.22, zorder=9)

    ax_a.set_xlim(lon_lim)
    ax_a.set_ylim(y_lim)
    ax_a.set_xticks([])
    ax_a.set_yticks([])
    for sp in ax_a.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(1.1)

    # =========================================================================
    # PANEL B: PCA Scatter Plot
    # =========================================================================
    pca = _generate_pca_data(rng)

    ax_b.set_facecolor("#FFFFFF")
    ax_b.grid(True, linestyle=":", linewidth=0.8, color="#E0E0E0", zorder=0)

    # Background solid gray cloud
    ax_b.scatter(
        pca["bg_solid"][:, 0], pca["bg_solid"][:, 1],
        s=38, c="#BEBEBE", edgecolors="none", alpha=0.80, zorder=1,
    )
    # Background hollow gray circles
    ax_b.scatter(
        pca["bg_hollow"][:, 0], pca["bg_hollow"][:, 1],
        s=32, facecolors="none", edgecolors="#C2C2C2", linewidths=0.65, alpha=0.88, zorder=2,
    )

    # Foreground phase clusters (crisp black borders)
    fg_specs = [
        ("p0", phase_colors[0], 72, 3),
        ("p1", phase_colors[1], 72, 4),
        ("p2", phase_colors[2], 74, 4),
        ("p3", phase_colors[3], 76, 5),
        ("p4", phase_colors[4], 76, 5),
        ("p5", phase_colors[6], 74, 6),
    ]
    for key, color, sz, zo in fg_specs:
        pts = pca[key]
        ax_b.scatter(
            pts[:, 0], pts[:, 1],
            s=sz, c=color, edgecolors="#111111", linewidths=1.15, zorder=zo,
        )

    # Desensitized Chinese annotations positioned in clear open space
    ax_b.text(-0.052, 0.055, "东部簇", fontsize=11.0, color="#1A1A1A", ha="center", va="bottom")
    ax_b.text(-0.075, -0.054, "西部簇", fontsize=11.0, color="#1A1A1A", ha="center", va="top")
    ax_b.text(-0.019, 0.044, "北部参考簇", fontsize=11.0, color="#1A1A1A", ha="center", va="bottom")
    ax_b.text(0.025, 0.047, "东北边界簇", fontsize=11.0, color="#1A1A1A", ha="center", va="bottom")
    ax_b.text(0.032, -0.014, "东南参考簇", fontsize=11.0, color="#1A1A1A", ha="center", va="top")
    ax_b.text(-0.024, -0.004, "核心区域\n后期簇群", fontsize=11.0, color="#1A1A1A", ha="center", va="center", linespacing=1.2)
    ax_b.text(-0.002, -0.046, "晚期", fontsize=11.0, color="#1A1A1A", ha="center", va="top")
    ax_b.text(0.031, -0.034, "早期", fontsize=11.0, color="#1A1A1A", ha="left", va="center")
    ax_b.text(-0.068, 0.006, "基础状态梯度带", fontsize=10.8, color="#1A1A1A", ha="center", va="center", rotation=78)
    ax_b.text(0.020, -0.047, "演化状态梯度带", fontsize=10.8, color="#1A1A1A", ha="center", va="center", rotation=28)

    ax_b.set_xlim(-0.083, 0.045)
    ax_b.set_ylim(-0.068, 0.066)
    ax_b.set_xticks([-0.06, -0.03, 0.0, 0.03])
    ax_b.set_xticklabels(["−0.06", "−0.03", "0", "0.03"], fontsize=10.8, color="#111111")
    ax_b.set_yticks([-0.06, -0.03, 0.0, 0.03, 0.06])
    ax_b.set_yticklabels(["−0.06", "−0.03", "0", "0.03", "0.06"], fontsize=10.8, color="#111111")
    ax_b.set_xlabel("主成分 1 (1.37%)", fontsize=12.0, labelpad=6, color="#111111")
    ax_b.set_ylabel("主成分 2 (0.65%)", fontsize=12.0, labelpad=6, color="#111111")

    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_color("#333333")
    ax_b.spines["bottom"].set_color("#333333")
    ax_b.spines["left"].set_linewidth(0.95)
    ax_b.spines["bottom"].set_linewidth(0.95)
    ax_b.tick_params(axis="both", length=4, width=0.9, color="#333333")

    # =========================================================================
    # PANEL C: Stacked Component Bar Plot
    # =========================================================================
    groups = _generate_admixture_groups(rng)
    bar_w = 1.0
    gap_std = 0.85
    gap_wide = 2.6

    x_cursor = 0.0
    super_spans: dict[str, list[float]] = {}
    group_centers: list[dict] = []
    x_mark_xs: list[float] = []

    for g in groups:
        bars = g["bars"]
        n = len(bars)
        xs = x_cursor + np.arange(n, dtype=np.float64)
        bottom = np.zeros(n, dtype=np.float64)
        for comp_i in range(4):
            ax_c.bar(
                xs, bars[:, comp_i], bottom=bottom, width=bar_w,
                color=bar_colors[comp_i], edgecolor="none", linewidth=0.0, align="edge",
            )
            bottom += bars[:, comp_i]

        # Thin crisp black bottom/top rule per group block
        ax_c.plot([x_cursor, x_cursor + n], [0.0, 0.0], color="#111111", lw=1.05, zorder=5, clip_on=False)
        ax_c.plot([x_cursor, x_cursor + n], [1.0, 1.0], color="#555555", lw=0.25, zorder=5)

        center = x_cursor + 0.5 * n
        group_centers.append({
            "x0": x_cursor, "x1": x_cursor + n, "cx": center,
            "label": g["label"], "marker": g["marker"], "super": g["super"],
        })
        if g["super"]:
            super_spans.setdefault(g["super"], []).extend([x_cursor, x_cursor + n])

        for xi in g["x_idx"]:
            x_mark_xs.append(x_cursor + xi + 0.5)

        x_cursor += n + (gap_wide if g.get("wide_gap_after") else gap_std)

    total_w = x_cursor - gap_std
    ax_c.set_xlim(0.0, total_w)
    ax_c.set_ylim(0.0, 1.0)
    ax_c.set_xticks([])
    ax_c.set_yticks([])
    for sp in ax_c.spines.values():
        sp.set_visible(False)

    # Small '×' marks under selected bars
    for xm in x_mark_xs:
        ax_c.text(xm, -0.060, "×", ha="center", va="top", fontsize=8.2,
                  fontweight="bold", color="#111111", clip_on=False)

    # Group labels & colored circles placed directly in figure coordinates above ax_c
    c_pos = ax_c.get_position()
    def _cx_to_fig(xdata: float) -> float:
        return c_pos.x0 + (xdata / total_w) * c_pos.width

    y_label_base = c_pos.y1 + 0.011
    y_dot_base = c_pos.y1 + 0.043
    y_super_base = c_pos.y1 + 0.036

    for info in group_centers:
        fx = _cx_to_fig(info["cx"])
        lbl = info["label"]
        if info["marker"] is None:
            fig.text(fx, y_label_base, lbl, ha="center", va="bottom",
                     fontsize=10.3, color="#111111", linespacing=1.18)
        else:
            is_two = "\n" in lbl
            fig.text(fx, y_label_base, lbl, ha="center", va="bottom",
                     fontsize=10.6, color="#111111", linespacing=1.15)
            dot_y = y_dot_base + (0.018 if is_two else 0.000)
            m_color = phase_colors[info["marker"]]
            fig.add_artist(Line2D(
                [fx], [dot_y], transform=fig.transFigure,
                marker="o", markersize=11.0,
                markerfacecolor=m_color, markeredgecolor="#111111",
                markeredgewidth=1.05, linestyle="none", zorder=10,
            ))

    for super_lbl, span in super_spans.items():
        fx_mid = _cx_to_fig(0.5 * (min(span) + max(span)))
        fig.text(fx_mid, y_super_base, super_lbl, ha="center", va="bottom",
                 fontsize=10.6, color="#111111")

    # Panel labels a, b, c
    fig.text(0.022, 0.986, "a", fontsize=17.0, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.506, 0.986, "b", fontsize=17.0, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.012, 0.228, "c", fontsize=17.0, fontweight="bold", color="#111111", ha="left", va="top")

    return fig


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
