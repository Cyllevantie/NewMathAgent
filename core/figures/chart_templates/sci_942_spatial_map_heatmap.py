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
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import CubicSpline, interp1d
from scipy.ndimage import gaussian_filter, zoom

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

# Inlined offline 110m global land polygons (standalone, zero external file reads)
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


def _fbm(h: int, w: int, rng: np.random.Generator, sigmas=(26.0, 11.0, 4.5, 1.8, 0.85), weights=(0.30, 0.28, 0.20, 0.14, 0.08)) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float64)
    for sig, wt in zip(sigmas, weights):
        layer = gaussian_filter(rng.standard_normal((h, w)), sigma=sig, mode="mirror")
        std = float(layer.std()) + 1e-12
        acc += wt * (layer / std)
    return acc


def _rasterize_polyline(lons_pts: np.ndarray, lats_pts: np.ndarray, lon_min: float, lon_max: float, lat_min: float, lat_max: float, h: int, w: int, rng: np.random.Generator, wiggle_amp: float = 0.015, n_samples: int = 900) -> np.ndarray:
    t_in = np.linspace(0.0, 1.0, len(lons_pts))
    t_out = np.linspace(0.0, 1.0, n_samples)
    xs = interp1d(t_in, lons_pts, kind="cubic")(t_out)
    ys = interp1d(t_in, lats_pts, kind="cubic")(t_out)
    wx = gaussian_filter(rng.standard_normal(n_samples), sigma=9.0)
    wy = gaussian_filter(rng.standard_normal(n_samples), sigma=9.0)
    wx = wx / (np.std(wx) + 1e-9) * wiggle_amp
    wy = wy / (np.std(wy) + 1e-9) * wiggle_amp
    xs = xs + wx
    ys = ys + wy
    ix = np.clip(np.round((xs - lon_min) / (lon_max - lon_min) * (w - 1)).astype(int), 0, w - 1)
    iy = np.clip(np.round((ys - lat_min) / (lat_max - lat_min) * (h - 1)).astype(int), 0, h - 1)
    mask = np.zeros((h, w), dtype=bool)
    mask[iy, ix] = True
    return mask


def _add_blob(field: np.ndarray, XX: np.ndarray, YY: np.ndarray, cx: float, cy: float, rx: float, ry: float, angle_deg: float, amp: float = 1.0) -> None:
    th = np.deg2rad(angle_deg)
    dx = XX - cx
    dy = YY - cy
    u = dx * np.cos(th) + dy * np.sin(th)
    v = -dx * np.sin(th) + dy * np.cos(th)
    d2 = (u / rx) ** 2 + (v / ry) ** 2
    field += amp * np.exp(-1.55 * d2)


def _blocky_noise(h: int, w: int, rng: np.random.Generator, block: int) -> np.ndarray:
    gh = max(2, int(np.ceil(h / block)))
    gw = max(2, int(np.ceil(w / block)))
    grid = rng.standard_normal((gh, gw))
    up = zoom(grid, (h / gh, w / gw), order=0)
    return up[:h, :w]


def _build_field(lon_min: float, lon_max: float, lat_min: float, lat_max: float, h: int = 212, w: int = 278):
    rng = np.random.default_rng(420942)
    x = np.linspace(lon_min, lon_max, w)
    y = np.linspace(lat_min, lat_max, h)
    XX, YY = np.meshgrid(x, y)

    # Multi-scale anisotropic + blocky satellite-grid mosaic texture
    n_coarse = _fbm(h, w, rng, sigmas=(22.0, 10.0, 4.5), weights=(0.45, 0.35, 0.20))
    n_mid = _fbm(h, w, rng, sigmas=(6.0, 2.8, 1.3), weights=(0.38, 0.36, 0.26))
    n_fine = _fbm(h, w, rng, sigmas=(1.6, 0.85, 0.45), weights=(0.45, 0.35, 0.20))
    n_blk8 = _blocky_noise(h, w, rng, 8)
    n_blk4 = _blocky_noise(h, w, rng, 4)
    n_blk2 = _blocky_noise(h, w, rng, 2)
    n_speck = rng.standard_normal((h, w))

    # Diagonal NE-SW ridged valley/mountain bands in the SE quadrant
    u_rot = (XX - 113.25) * np.cos(np.deg2rad(-34)) + (YY - 29.15) * np.sin(np.deg2rad(-34))
    v_rot = -(XX - 113.25) * np.sin(np.deg2rad(-34)) + (YY - 29.15) * np.cos(np.deg2rad(-34))
    ridge = (
        np.sin(v_rot * 25.0 + 1.5 * n_coarse) * 0.55
        + np.cos(v_rot * 52.0 + 1.2 * n_mid) * 0.38
        + 0.35 * np.sin(u_rot * 20.0 - v_rot * 16.0 + 1.1 * n_mid)
    )
    ridge_sharp = ridge + 0.42 * n_blk4 + 0.25 * n_fine

    # Boundary separating warm basin floor (NW/center/SW) from fragmented blue+black SE uplands
    se_bound = (XX - 112.92) * 0.90 - (YY - 28.65) * 0.95 + 0.14 * n_coarse
    se_mask = 1.0 / (1.0 + np.exp(-6.0 * (se_bound - 0.14)))
    se_boost = np.clip((XX - 113.10) / 1.10, 0.0, 1.0) * np.clip((30.08 - YY) / 1.43, 0.0, 1.0)
    se_zone = np.clip(0.84 * se_mask + 0.44 * se_boost, 0.0, 1.0)

    # Localized vivid blue/violet pockets matching reference layout
    blue_pockets = np.zeros((h, w), dtype=np.float64)
    _add_blob(blue_pockets, XX, YY, 111.79, 30.67, 0.14, 0.10, -15, 1.25)
    _add_blob(blue_pockets, XX, YY, 111.50, 29.96, 0.16, 0.30, 8, 1.15)
    _add_blob(blue_pockets, XX, YY, 111.76, 30.52, 0.24, 0.16, -20, 0.62)
    _add_blob(blue_pockets, XX, YY, 112.06, 30.58, 0.22, 0.15, 20, 0.46)
    _add_blob(blue_pockets, XX, YY, 112.26, 30.52, 0.22, 0.14, -20, 0.48)
    _add_blob(blue_pockets, XX, YY, 112.60, 29.66, 0.09, 0.15, -10, 0.56)
    _add_blob(blue_pockets, XX, YY, 112.65, 29.26, 0.10, 0.16, 15, 0.48)
    _add_blob(blue_pockets, XX, YY, 111.68, 28.70, 0.24, 0.06, 0, 0.78)
    _add_blob(blue_pockets, XX, YY, 113.08, 29.62, 0.13, 0.12, -10, 0.52)
    _add_blob(blue_pockets, XX, YY, 113.48, 29.36, 0.32, 0.26, 30, 0.80)
    _add_blob(blue_pockets, XX, YY, 113.86, 28.94, 0.36, 0.30, 22, 0.92)
    _add_blob(blue_pockets, XX, YY, 113.38, 28.90, 0.26, 0.24, 15, 0.85)
    _add_blob(blue_pockets, XX, YY, 113.94, 29.55, 0.28, 0.20, 32, 0.72)

    # Extra bright warm golden-peach plains (NE, SW, west-central, and diagonal SE corridors!)
    warm_plains = np.zeros((h, w), dtype=np.float64)
    _add_blob(warm_plains, XX, YY, 113.82, 30.60, 0.46, 0.23, -8, 0.95)
    _add_blob(warm_plains, XX, YY, 113.18, 30.62, 0.30, 0.18, 12, 0.70)
    _add_blob(warm_plains, XX, YY, 111.72, 29.02, 0.38, 0.28, 20, 0.85)
    _add_blob(warm_plains, XX, YY, 111.58, 29.52, 0.20, 0.20, -10, 0.65)
    _add_blob(warm_plains, XX, YY, 112.40, 29.88, 0.30, 0.24, -20, 0.55)
    _add_blob(warm_plains, XX, YY, 112.22, 28.94, 0.26, 0.20, 10, 0.60)
    _add_blob(warm_plains, XX, YY, 113.68, 30.18, 0.28, 0.20, 22, 0.68)
    _add_blob(warm_plains, XX, YY, 113.95, 29.88, 0.18, 0.16, 25, 0.58)
    # Prominent warm diagonal corridors cutting right through the SE blue/black ridges
    _add_blob(warm_plains, XX, YY, 113.52, 29.18, 0.32, 0.085, 34, 0.72)
    _add_blob(warm_plains, XX, YY, 113.38, 28.88, 0.20, 0.085, 42, 0.55)
    _add_blob(warm_plains, XX, YY, 113.78, 29.38, 0.28, 0.075, 26, 0.58)
    _add_blob(warm_plains, XX, YY, 114.00, 29.10, 0.22, 0.070, 32, 0.52)

    # Combine into high-contrast continuous index in [0, 1]
    # Strong multi-scale variation yields vibrant golden-peach / coral / magenta / violet / blue mosaic
    val = (
        0.68
        + 0.22 * warm_plains
        - 0.32 * se_zone
        - 0.34 * blue_pockets
        + 0.14 * n_coarse
        + 0.16 * n_mid
        + 0.12 * n_fine
        + 0.09 * n_blk8
        + 0.08 * n_blk4
        + 0.06 * n_blk2
        + 0.055 * n_speck
        + 0.24 * ridge_sharp * se_zone
    )

    val_clip = np.clip(val, 0.0, 1.0)
    # Crisp slight quantization evokes categorical/binned high-density climate raster
    val_mix = 0.52 * val_clip + 0.48 * (np.round(val_clip * 8.0) / 8.0)
    val_final = np.clip(val_mix, 0.0, 1.0)

    # Break up SE blue zone into vivid fractured speckles of electric blue, violet, and peach
    se_blue_speck = (0.70 * se_zone + 0.45 * blue_pockets - 0.32 * warm_plains) + 0.35 * n_fine + 0.24 * n_blk2 + 0.22 * n_speck - 0.28 * ridge
    val_final = np.where((se_blue_speck > 0.72) & (n_speck > -0.15), np.clip(val_final - 0.45, 0.0, 0.18), val_final)
    # Keep bright warm golden-peach valley islands poking through SE uplands
    se_warm_islands = (se_zone > 0.35) & ((ridge + 0.48 * n_mid + 0.35 * n_blk4) > 0.62)
    val_final = np.where(se_warm_islands, np.clip(val_final + 0.42, 0.78, 0.99), val_final)
    # Sprinkle scattered vivid blue flecks on western edge & NW pocket
    nw_blue = (blue_pockets > 0.45) & ((n_fine + 0.6 * n_blk2 + 0.5 * n_speck) > 0.35)
    val_final = np.where(nw_blue, np.clip(val_final - 0.42, 0.0, 0.22), val_final)
    # Sprinkle rich golden-peach flecks across the central/west basin floor
    peach_fleck = (se_zone < 0.45) & (blue_pockets < 0.35) & ((n_blk4 + 0.7 * n_mid + 0.4 * n_coarse) > 0.92)
    val_final = np.where(peach_fleck, np.clip(val_final + 0.26, 0.86, 1.0), val_final)

    # Build pure-black masked water bodies, basins, and SE terrain shadow bands
    m_pot = np.zeros((h, w), dtype=np.float64)

    # 1) Central-bottom primary irregular multi-lobed basin (bolder, wider, jagged!)
    _add_blob(m_pot, XX, YY, 112.88, 29.06, 0.128, 0.235, -8, 1.25)
    _add_blob(m_pot, XX, YY, 112.94, 29.24, 0.115, 0.125, 22, 1.08)
    _add_blob(m_pot, XX, YY, 112.78, 29.36, 0.088, 0.095, 32, 1.05)
    _add_blob(m_pot, XX, YY, 112.84, 28.86, 0.132, 0.135, 16, 1.15)
    _add_blob(m_pot, XX, YY, 112.69, 28.83, 0.082, 0.068, -20, 0.88)
    _add_blob(m_pot, XX, YY, 112.58, 28.78, 0.062, 0.055, 5, 0.78)
    _add_blob(m_pot, XX, YY, 112.46, 28.82, 0.068, 0.082, -18, 0.84)
    _add_blob(m_pot, XX, YY, 113.02, 29.10, 0.068, 0.075, -15, 0.85)
    _add_blob(m_pot, XX, YY, 112.83, 28.74, 0.075, 0.058, 0, 0.90)

    # 2) Mid-right prominent diagonal fractured cluster (bold like reference!)
    _add_blob(m_pot, XX, YY, 113.38, 29.88, 0.145, 0.095, 28, 1.22)
    _add_blob(m_pot, XX, YY, 113.50, 29.97, 0.095, 0.072, 16, 1.05)
    _add_blob(m_pot, XX, YY, 113.26, 29.78, 0.078, 0.058, 35, 0.88)
    _add_blob(m_pot, XX, YY, 113.34, 30.00, 0.068, 0.048, 20, 0.78)

    # 3) Satellite basins & crisp black patches matching original density
    satellites = [
        (112.50, 29.18, 0.068, 0.058, 10, 1.08),
        (112.44, 30.42, 0.092, 0.052, 12, 1.02),
        (112.35, 30.38, 0.062, 0.040, -15, 0.86),
        (112.95, 29.60, 0.048, 0.078, -12, 0.96),
        (113.20, 30.25, 0.062, 0.054, -5, 0.92),
        (113.84, 30.14, 0.074, 0.048, 18, 0.92),
        (113.94, 30.36, 0.048, 0.048, 5, 0.84),
        (113.68, 30.66, 0.044, 0.035, 0, 0.82),
        (112.01, 29.47, 0.050, 0.042, 20, 0.92),
        (112.22, 28.86, 0.056, 0.040, -15, 0.85),
        (112.16, 28.78, 0.048, 0.036, 25, 0.82),
        (112.10, 29.18, 0.040, 0.035, -10, 0.76),
        (111.78, 29.16, 0.038, 0.032, 15, 0.74),
        (111.68, 28.94, 0.035, 0.030, -20, 0.72),
        (113.96, 29.88, 0.060, 0.044, 10, 0.86),
        (114.12, 29.82, 0.058, 0.046, -18, 0.88),
        (114.14, 29.96, 0.048, 0.038, 10, 0.82),
        (113.52, 29.28, 0.046, 0.038, 10, 0.84),
        (113.88, 28.82, 0.068, 0.054, 22, 0.88),
        (113.62, 29.06, 0.058, 0.048, 28, 0.86),
        (113.10, 30.12, 0.044, 0.038, 15, 0.78),
        (113.45, 30.22, 0.042, 0.034, -10, 0.76),
        (113.78, 30.36, 0.048, 0.038, 12, 0.78),
        (113.10, 29.60, 0.042, 0.038, 25, 0.78),
    ]
    for cx, cy, rx, ry, ang, amp in satellites:
        _add_blob(m_pot, XX, YY, cx, cy, rx, ry, ang, amp)

    # 4) Bold SE diagonal ridged black shadow clusters (interleaved with vivid blue & peach!)
    se_ridges = [
        (113.68, 29.52, 0.22, 0.072, 12, 1.05),
        (113.90, 29.60, 0.21, 0.068, 22, 1.02),
        (114.08, 29.56, 0.16, 0.064, 28, 0.96),
        (114.12, 29.26, 0.15, 0.080, 18, 0.94),
        (113.98, 28.76, 0.21, 0.098, 22, 0.98),
        (113.78, 28.90, 0.11, 0.085, 10, 0.94),
        (113.64, 29.40, 0.14, 0.056, 30, 0.92),
        (113.52, 28.74, 0.11, 0.068, 20, 0.88),
        (113.96, 29.36, 0.12, 0.048, 24, 0.84),
        (113.42, 29.24, 0.09, 0.055, 22, 0.82),
        (113.86, 29.10, 0.10, 0.050, 15, 0.82),
    ]
    for cx, cy, rx, ry, ang, amp in se_ridges:
        _add_blob(m_pot, XX, YY, cx, cy, rx, ry, ang, amp)

    # Jagged coastline & rich fractured dark speckling across SE uplands
    mask_basin = (m_pot + 0.22 * n_mid + 0.15 * n_fine + 0.08 * n_blk2 + 0.04 * n_speck) > 0.72
    se_dark_speck = (se_zone > 0.36) & ((ridge_sharp + 0.55 * n_mid + 0.45 * n_fine + 0.30 * n_speck) < -0.92)
    nw_dark_speck = (m_pot < 0.35) & ((n_mid + 0.85 * n_fine + 0.55 * n_blk2 + 0.55 * n_speck) < -2.18)
    mask_all = mask_basin | se_dark_speck | nw_dark_speck

    # Delicate thin meandering main river line (matching original trajectory, single crisp channel)
    riv1_lon = np.array([111.42, 111.58, 111.68, 111.86, 112.10, 112.24, 112.24, 112.38, 112.48, 112.66, 112.86, 112.95, 112.98, 113.10, 113.26, 113.48, 113.78, 114.08, 114.18])
    riv1_lat = np.array([30.40, 30.32, 30.44, 30.42, 30.34, 30.22, 30.06, 30.02, 29.90, 29.88, 29.80, 29.66, 29.46, 29.52, 29.68, 29.90, 30.06, 30.16, 30.32])
    r1 = _rasterize_polyline(riv1_lon, riv1_lat, lon_min, lon_max, lat_min, lat_max, h, w, rng, wiggle_amp=0.011, n_samples=1000)

    # Subtle short southern branch connecting down to central basin
    riv3_lon = np.array([112.95, 112.93, 112.88, 112.90])
    riv3_lat = np.array([29.66, 29.52, 29.38, 29.26])
    r3 = _rasterize_polyline(riv3_lon, riv3_lat, lon_min, lon_max, lat_min, lat_max, h, w, rng, wiggle_amp=0.005, n_samples=260)

    r_raw = r1 | r3
    r_break = rng.random((h, w)) > 0.22
    mask_all = mask_all | (r_raw & r_break)

    # Tiny top-right corner dark tick matching reference
    mask_all[-4:, -5:] = True
    data = val_final.astype(np.float64)
    data[mask_all] = np.nan
    return data, mask_all


def _build_cmap():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap).copy()
        cmap.set_bad("#000000")
        return cmap

    if env_pal or env_custom:
        pal = get_palette("auto")
        colors = list(pal) if len(pal) >= 3 else ["#1F77B4", "#2CA02C", "#FF7F0E", "#D62728"]
        cmap = LinearSegmentedColormap.from_list("nma_recolor", colors, N=256)
        cmap.set_bad("#1A1A1A")
        return cmap

    # Default exact vibrant palette matching the reference Nat Clim Chang pseudocolor figure
    stops = [
        (0.00, "#0556FA"),
        (0.14, "#1562EB"),
        (0.27, "#4769F2"),
        (0.39, "#8963E0"),
        (0.50, "#C767DF"),
        (0.61, "#F16CA8"),
        (0.73, "#FC898E"),
        (0.84, "#FC9F80"),
        (0.93, "#FBC685"),
        (1.00, "#FDD690"),
    ]
    cmap = LinearSegmentedColormap.from_list("nat_clim_ref", stops, N=256)
    cmap.set_bad("#000000")
    return cmap


def _draw_scale_bar(ax, lon_min: float, lon_max: float, lat_min: float, lat_max: float) -> None:
    # Positioned inside bottom-left corner with crisp white background and thick black border
    d_lon = lon_max - lon_min
    d_lat = lat_max - lat_min
    bx0 = lon_min + 0.020 * d_lon
    by0 = lat_min + 0.023 * d_lat
    bw = 0.153 * d_lon
    bh = 0.097 * d_lat

    box = Rectangle(
        (bx0, by0),
        bw,
        bh,
        facecolor="#FFFFFF",
        edgecolor="#000000",
        linewidth=2.3,
        zorder=10,
    )
    ax.add_patch(box)

    # Bar ticks: 0, 25, 50 km
    bar_x0 = bx0 + 0.145 * bw
    bar_x1 = bx0 + 0.675 * bw
    bar_xm = 0.5 * (bar_x0 + bar_x1)
    bar_y = by0 + 0.255 * bh
    tick_h = 0.165 * bh

    ax.plot([bar_x0, bar_x1], [bar_y, bar_y], color="#000000", linewidth=1.35, zorder=11, solid_capstyle="butt")
    for tx in (bar_x0, bar_xm, bar_x1):
        ax.plot([tx, tx], [bar_y, bar_y + tick_h], color="#000000", linewidth=1.25, zorder=11)

    lbl_y = by0 + 0.60 * bh
    ax.text(bar_x0, lbl_y, "0", fontsize=11.5, ha="center", va="center", color="#000000", zorder=11)
    ax.text(bar_xm, lbl_y, "25", fontsize=11.5, ha="center", va="center", color="#000000", zorder=11)
    ax.text(bar_x1 + 0.04 * bw, lbl_y, "50 km", fontsize=11.5, ha="center", va="center", color="#000000", zorder=11)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    lon_min, lon_max = 111.42, 114.20
    lat_min, lat_max = 28.65, 30.77

    # Exact aspect ratio 1060x819 (AR = 1.2943)
    fig = plt.figure(figsize=(10.60, 8.19), facecolor="#FFFFFF")

    # Subtle invisible corner anchors to lock tight bounding box aspect ratio
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], marker=",", linestyle="none", color="#FEFEFE", zorder=0)

    # Map axes rect matching reference proportions closely
    ax = fig.add_axes([0.042, 0.052, 0.805, 0.794])
    ax.set_xlim(lon_min, lon_max)
    ax.set_ylim(lat_min, lat_max)
    ax.set_aspect("equal", adjustable="box")

    # Render optional clipped inlined world land background (reference integrity)
    world = load_world_lonlat()
    for polys in world.values():
        for coords in polys:
            if (
                coords[:, 0].max() >= lon_min
                and coords[:, 0].min() <= lon_max
                and coords[:, 1].max() >= lat_min
                and coords[:, 1].min() <= lat_max
            ):
                ax.fill(coords[:, 0], coords[:, 1], facecolor="#F4ECE2", edgecolor="none", zorder=0)

    # Generate and plot high-density pseudocolor raster field
    field, _ = _build_field(lon_min, lon_max, lat_min, lat_max, h=212, w=278)
    cmap = _build_cmap()

    ax.imshow(
        field,
        origin="lower",
        extent=[lon_min, lon_max, lat_min, lat_max],
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="nearest",
        aspect="equal",
        zorder=2,
    )

    # Crisp thin border frame on all four sides
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#000000")
        spine.set_linewidth(1.0)

    # Top x-axis (longitude)
    ax.xaxis.set_ticks_position("top")
    ax.xaxis.set_label_position("top")
    ax.set_xticks([112.0, 113.0, 114.0])
    ax.set_xticklabels(["112° E", "113° E", "114° E"], fontsize=14.5, color="#000000")
    ax.tick_params(axis="x", which="major", top=True, bottom=False, direction="out", length=7.5, width=1.0, pad=6, colors="#000000")
    ax.set_xlabel("经度", fontsize=18.5, labelpad=12, color="#000000")

    # Right y-axis (latitude)
    ax.yaxis.set_ticks_position("right")
    ax.yaxis.set_label_position("right")
    ax.set_yticks([29.0, 30.0])
    ax.set_yticklabels(["29° N", "30° N"], fontsize=14.5, color="#000000")
    ax.tick_params(axis="y", which="major", right=True, left=False, direction="out", length=7.5, width=1.0, pad=6, colors="#000000")
    ax.set_ylabel("纬度", fontsize=18.5, rotation=270, labelpad=22, va="bottom", color="#000000")

    # Scale bar box in bottom-left corner
    _draw_scale_bar(ax, lon_min, lon_max, lat_min, lat_max)

    # Bold panel label 'd' in top-left corner
    fig.text(0.042, 0.928, "d", fontsize=28, fontweight="bold", ha="left", va="center", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
