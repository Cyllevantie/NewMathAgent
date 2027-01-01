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
import matplotlib.patheffects as mpe
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator
import numpy as np
from PIL import Image, ImageDraw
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

# Inlined offline Natural Earth 110m world polygons (176 regions, 0.2 deg quantized)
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


def _get_cmap_and_markers():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = (os.environ.get("NMA_FIG_PALETTE", "").strip()
               or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        pal = get_palette("auto") if pal_env else None
        primary_col = pal[0] if pal else "#E63946"
        secondary_col = pal[1] if (pal and len(pal) > 1) else "#F4A261"
        return cmap, primary_col, secondary_col
    if pal_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            cmap = LinearSegmentedColormap.from_list(
                "recolor_div", [pal[0], "#F5F5F5", pal[2]], N=256
            )
        else:
            cmap = plt.get_cmap("PuOr")
        primary_col = pal[1] if len(pal) > 1 else "#D62728"
        secondary_col = pal[-1] if len(pal) > 0 else "#9467BD"
        return cmap, primary_col, secondary_col

    # Exact diverging brown-neutral-blue colormap matching reference swatches & tone
    stops = [
        (0.00, "#432501"),
        (0.10, "#4C2B01"),
        (0.24, "#744D06"),
        (0.37, "#A27F47"),
        (0.45, "#C1B3A1"),
        (0.50, "#EAEBEC"),
        (0.56, "#BFD3E3"),
        (0.66, "#72A0C5"),
        (0.79, "#2E7FB4"),
        (0.90, "#196FA3"),
        (1.00, "#0D5285"),
    ]
    cmap = LinearSegmentedColormap.from_list("climate_index", stops, N=512)
    return cmap, "#FF0808", "#E695E6"


def _rasterize_land_mask(world_polys: list[np.ndarray],
                         lon_min: float, lon_max: float,
                         lat_min: float, lat_max: float,
                         nx: int = 540, ny: int = 480) -> np.ndarray:
    img = Image.new("L", (nx, ny), 0)
    draw = ImageDraw.Draw(img)
    sx = (nx - 1) / (lon_max - lon_min)
    sy = (ny - 1) / (lat_max - lat_min)
    for ring in world_polys:
        r_lon_min, r_lon_max = ring[:, 0].min(), ring[:, 0].max()
        r_lat_min, r_lat_max = ring[:, 1].min(), ring[:, 1].max()
        if r_lon_max < lon_min - 2 or r_lon_min > lon_max + 2:
            continue
        if r_lat_max < lat_min - 2 or r_lat_min > lat_max + 2:
            continue
        xs = (ring[:, 0] - lon_min) * sx
        ys = (lat_max - ring[:, 1]) * sy  # row 0 = lat_max
        pts = list(zip(xs.tolist(), ys.tolist()))
        if len(pts) >= 3:
            draw.polygon(pts, fill=255)
    mask = np.asarray(img, dtype=np.float32) > 127
    # Mask strictly above 5°S and below 45°S matching reference clip window
    lats = np.linspace(lat_max, lat_min, ny)[:, None]
    mask &= (lats <= -5.0) & (lats >= -45.0)
    return mask


def _fbm_noise(ny: int, nx: int, seed: int, amp: float = 0.22) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((ny, nx), dtype=np.float64)
    for sigma, weight in ((24.0, 0.48), (11.0, 0.30), (4.5, 0.14), (2.2, 0.08)):
        n = gaussian_filter(rng.standard_normal((ny, nx)), sigma=sigma)
        std = n.std()
        if std > 1e-8:
            acc += weight * (n / std)
    std = acc.std()
    if std > 1e-8:
        acc /= std
    return acc * amp


def _gauss(lon: np.ndarray, lat: np.ndarray,
           lo0: float, la0: float, sx: float, sy: float,
           amp: float, angle_deg: float = 0.0) -> np.ndarray:
    th = np.deg2rad(angle_deg)
    dl = lon - lo0
    da = lat - la0
    u = dl * np.cos(th) + da * np.sin(th)
    v = -dl * np.sin(th) + da * np.cos(th)
    return amp * np.exp(-0.5 * ((u / sx) ** 2 + (v / sy) ** 2))


def _make_field(region: str, season: str,
                lon2d: np.ndarray, lat2d: np.ndarray) -> np.ndarray:
    ny, nx = lon2d.shape
    seed_map = {
        ("r1", "warm"): 101, ("r1", "cold"): 201,
        ("r2", "warm"): 102, ("r2", "cold"): 202,
        ("r3", "warm"): 103, ("r3", "cold"): 203,
    }
    noise = _fbm_noise(ny, nx, seed_map[(region, season)], amp=0.16)

    if region == "r1":  # Southern Africa + Madagascar
        if season == "warm":
            f = np.full_like(lon2d, -0.72)
            # Soft sky-blue wet northern/eastern basin (NOT overly dark navy)
            f += _gauss(lon2d, lat2d, 27.5, -10.5, 11.0, 8.2, 1.05, angle_deg=-15)
            f += _gauss(lon2d, lat2d, 19.5, -7.8, 7.2, 5.2, 0.72, angle_deg=10)
            f += _gauss(lon2d, lat2d, 35.5, -16.8, 5.2, 6.0, 0.68, angle_deg=-25)
            # Subtle pale tan/cream corridor in eastern SA / southern Mozambique
            f += _gauss(lon2d, lat2d, 29.8, -24.5, 5.8, 5.2, 0.56, angle_deg=-10)
            f += _gauss(lon2d, lat2d, 31.8, -29.2, 3.8, 3.6, 0.34, angle_deg=-20)
            # Strong aridity over SW plateau / Namib / Karoo
            f += _gauss(lon2d, lat2d, 19.5, -28.0, 7.2, 7.8, -0.42, angle_deg=15)
            f += _gauss(lon2d, lat2d, 14.0, -16.0, 3.6, 6.5, -0.46, angle_deg=10)
            # Madagascar: west tan-brown, east medium blue
            mad = (lon2d > 41.5) & (lat2d > -26.5) & (lat2d < -11.5)
            if np.any(mad):
                ridge = 46.6 + (lat2d + 18.0) * 0.25
                mad_val = -0.58 + 1.24 / (1.0 + np.exp(-(lon2d - ridge) * 0.90))
                mad_val += _gauss(lon2d, lat2d, 48.0, -15.5, 2.2, 4.8, 0.14)
                f = np.where(mad, mad_val, f)
            f += 1.02 * noise
        else:
            f = np.full_like(lon2d, -0.92)
            # Subtle coastal texture & tiny winter-rain tip on far SW corner
            f += _gauss(lon2d, lat2d, 18.4, -34.1, 1.9, 1.8, 0.62)
            # Madagascar narrow eastern wet strip
            mad = (lon2d > 41.5) & (lat2d > -26.5) & (lat2d < -11.5)
            if np.any(mad):
                ridge = 47.5 + (lat2d + 18.0) * 0.22
                mad_val = -0.92 + 1.38 / (1.0 + np.exp(-(lon2d - ridge) * 1.15))
                f = np.where(mad, mad_val, f)
            f += 0.42 * noise

    elif region == "r2":  # Australia + northern archipelago
        if season == "warm":
            f = np.full_like(lon2d, -0.76)
            # Northern islands & tropics
            f += _gauss(lon2d, lat2d, 134.0, -7.8, 12.0, 4.8, 1.22)
            f += _gauss(lon2d, lat2d, 144.0, -6.5, 8.8, 4.5, 1.48)
            f += _gauss(lon2d, lat2d, 118.5, -7.5, 7.5, 3.6, 1.25)
            f += _gauss(lon2d, lat2d, 135.0, -13.0, 8.8, 3.8, 0.92, angle_deg=-5)
            f += _gauss(lon2d, lat2d, 142.8, -14.0, 4.5, 4.2, 0.72, angle_deg=12)
            # Pale tan-cream NE & east coastal fringe
            f += _gauss(lon2d, lat2d, 149.8, -23.5, 4.5, 7.8, 0.56, angle_deg=18)
            f += _gauss(lon2d, lat2d, 149.2, -33.5, 3.2, 4.8, 0.36, angle_deg=10)
            # Very dry western/central/southern interior
            f += _gauss(lon2d, lat2d, 126.5, -26.5, 11.2, 8.0, -0.28)
            f += _gauss(lon2d, lat2d, 141.0, -31.5, 6.2, 5.2, -0.18)
            # Tasmania soft tan-brown
            tas = (lon2d > 143.5) & (lon2d < 149.5) & (lat2d < -39.8)
            f = np.where(tas, -0.44 + 0.30 * noise, f)
            f += 0.95 * noise
        else:
            f = np.full_like(lon2d, -0.87)
            # SW coastal wet pocket (around site 1)
            f += _gauss(lon2d, lat2d, 115.6, -34.0, 2.6, 2.9, 1.18, angle_deg=-25)
            # SE coastal wet pocket (around site 2)
            f += _gauss(lon2d, lat2d, 145.0, -37.1, 4.8, 2.3, 1.32, angle_deg=18)
            f += _gauss(lon2d, lat2d, 141.3, -37.2, 2.7, 1.9, 0.80)
            # Subtle pale transition along southern rim
            f += _gauss(lon2d, lat2d, 148.5, -35.5, 3.2, 2.8, 0.38)
            # Tasmania wet blue
            tas = (lon2d > 143.5) & (lon2d < 149.5) & (lat2d < -39.8)
            f = np.where(tas, 0.56 + 0.36 * noise, f)
            # Northern islands: east (New Guinea) wet, west dry
            north_isl = lat2d > -10.2
            if np.any(north_isl):
                isl_val = -0.80 + 1.56 / (1.0 + np.exp(-(lon2d - 135.2) * 0.28))
                isl_val += _gauss(lon2d, lat2d, 142.0, -5.5, 5.0, 3.0, 0.26)
                f = np.where(north_isl, isl_val + 0.45 * noise, f)
            f += 0.50 * noise

    else:  # r3: Southern South America
        if season == "warm":
            f = np.full_like(lon2d, -0.74)
            # Vast wet tropical interior (Amazon + Central Plateau + SE flank)
            f += _gauss(lon2d, lat2d, -60.0, -10.8, 11.8, 7.2, 1.55, angle_deg=-15)
            f += _gauss(lon2d, lat2d, -51.5, -16.5, 7.4, 7.8, 1.25, angle_deg=-20)
            f += _gauss(lon2d, lat2d, -46.8, -21.2, 5.5, 5.8, 0.90, angle_deg=-25)
            f += _gauss(lon2d, lat2d, -54.0, -25.8, 5.5, 4.5, 0.62, angle_deg=-10)
            # Subtle pale tan/cream edge along far NW Ecuador/Peru corner
            f += _gauss(lon2d, lat2d, -78.0, -6.0, 4.5, 3.5, -0.36)
            # Northeast dry pocket
            f += _gauss(lon2d, lat2d, -39.5, -9.0, 5.8, 5.5, -0.92)
            # Strong aridity along Andean spine, Atacama & Patagonia
            f += _gauss(lon2d, lat2d, -69.5, -26.0, 4.2, 11.0, -0.60, angle_deg=-8)
            f += _gauss(lon2d, lat2d, -68.5, -39.5, 5.0, 7.5, -0.58, angle_deg=-5)
            # Pampas transitional neutral-tan
            f += _gauss(lon2d, lat2d, -59.5, -31.0, 6.2, 5.2, 0.42, angle_deg=10)
            # Thin blue strip along extreme SW fjord coast
            sw_coast = (lon2d < -72.6) & (lat2d < -38.0)
            f = np.where(sw_coast, 0.08 + 0.30 * noise, f)
            f += 0.95 * noise
        else:
            f = np.full_like(lon2d, -0.87)
            # Prominent SE coastal wet lobe (Uruguay / southern Brazil, around site 8)
            f += _gauss(lon2d, lat2d, -52.2, -31.0, 4.6, 4.9, 1.42, angle_deg=-35)
            f += _gauss(lon2d, lat2d, -49.5, -27.2, 3.1, 3.6, 0.90, angle_deg=-20)
            # Narrow very wet SW coast west of the Andes ridge
            andes_lon = -71.3 - (lat2d + 33.0) * 0.09
            sw_mask = (lon2d < andes_lon) & (lat2d < -31.5)
            sw_grad = 1.0 / (1.0 + np.exp((lon2d - (andes_lon - 0.8)) * 1.4))
            sw_lat_fade = 1.0 / (1.0 + np.exp((lat2d + 34.5) * 0.65))
            f += 1.78 * sw_grad * sw_lat_fade
            # Soft northern equatorial fringe & far NE coast sliver
            f += _gauss(lon2d, lat2d, -65.5, -5.0, 10.5, 1.9, 0.92)
            f += _gauss(lon2d, lat2d, -35.8, -7.2, 2.5, 2.8, 0.65)
            f = np.where(sw_mask, np.maximum(f, 0.14 + 0.64 * sw_lat_fade), f)
            f += 0.50 * noise

    return np.clip(f, -1.0, 1.0)


def build_figure(out_png: Path) -> None:
    cmap, primary_col, secondary_col = _get_cmap_and_markers()
    world = _load_world_lonlat()
    all_rings = [ring for rings in world.values() for ring in rings]

    # Exact aspect ratio 1.795 matching reference 2070x1153
    fig = plt.figure(figsize=(10.77, 6.00), facecolor="#FFFFFF")

    # Invisible diagonal anchors so bbox_inches='tight' preserves exact aspect ratio
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FEFEFE", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FEFEFE", alpha=0.01)

    regions = [
        {
            "id": "r1",
            "xlim": (9.5, 56.0),
            "ylim": (-45.5, -4.5),
            "xticks": [10, 20, 30, 40, 50],
            "xlabels": ["10", "20", "30", "40", "50"],
            "xlabel": "经度 (°E)",
            "box_x": (0.056, 0.228),
            "red": [
                (12.6, -23.3, "3", (-5.5, 0.5), "right", "center", "#111111"),
                (12.8, -25.7, "4", (-5.5, -0.5), "right", "center", "#111111"),
                (17.5, -36.0, "5", (-5.5, -3.5), "right", "top", "#111111"),
                (34.0, -26.0, "6", (0.0, -6.5), "center", "top", "#111111"),
            ],
            "pink": [
                (29.9, -6.5, "12", (-4.5, 0.0), "right", "center", "#FFE820"),
                (34.4, -11.3, "13", (-4.5, 0.0), "right", "center", "#FFE820"),
                (36.3, -21.5, "14", (4.5, 0.0), "left", "center", "#111111"),
                (28.0, -25.3, "9", (-4.5, 0.2), "right", "center", "#111111"),
            ],
            "notes": [],
        },
        {
            "id": "r2",
            "xlim": (109.0, 162.0),
            "ylim": (-45.5, -4.5),
            "xticks": [110, 120, 130, 140, 150, 160],
            "xlabels": ["110", "120", "130", "140", "150", "160"],
            "xlabel": "经度 (°E)",
            "box_x": (0.352, 0.256),
            "red": [
                (115.0, -34.2, "1", (-5.5, 0.0), "right", "center", "#111111"),
                (140.7, -37.0, "2", (-5.5, 0.0), "right", "center", "#111111"),
            ],
            "pink": [
                (120.4, -15.2, "18", (-4.5, 0.0), "right", "center", "#111111"),
                (113.5, -22.2, "17", (-4.5, 0.0), "right", "center", "#111111"),
                (112.9, -27.4, "16", (-4.5, 0.0), "right", "center", "#111111"),
                (137.4, -28.3, "10", (0.0, 5.5), "center", "bottom", "#FFF04A"),
                (150.1, -43.5, "15", (4.5, 0.0), "left", "center", "#111111"),
            ],
            "notes": [
                (116.5, -35.9, "测点群 A", "left", "top", "#111111", 8.5),
                (143.8, -30.2, "测点群 B", "center", "top", "#FFE820", 8.5),
            ],
        },
        {
            "id": "r3",
            "xlim": (-81.0, -34.0),
            "ylim": (-45.5, -4.5),
            "xticks": [-80, -70, -60, -50, -40],
            "xlabels": ["80", "70", "60", "50", "40"],
            "xlabel": "经度 (°W)",
            "box_x": (0.674, 0.228),
            "red": [
                (-71.0, -27.4, "7", (-5.5, 0.0), "right", "center", "#111111"),
                (-49.2, -27.1, "8", (4.8, -3.8), "left", "top", "#111111"),
            ],
            "pink": [
                (-67.6, -20.0, "11", (0.0, -5.5), "center", "top", "#FFF04A"),
            ],
            "notes": [],
        },
    ]

    # Pre-rasterize land masks per region once
    masks = {}
    grids = {}
    for reg in regions:
        nx, ny = 560, 480
        lo0, lo1 = reg["xlim"]
        la0, la1 = reg["ylim"]
        masks[reg["id"]] = _rasterize_land_mask(all_rings, lo0, lo1, la0, la1, nx=nx, ny=ny)
        lons = np.linspace(lo0, lo1, nx)
        lats = np.linspace(la1, la0, ny)  # top to bottom matching image row order
        grids[reg["id"]] = np.meshgrid(lons, lats)

    row_specs = [
        ("warm", 0.562, 0.382, "暖季（12—2月）", 0.960),
        ("cold", 0.088, 0.382, "冷季（6—8月）", 0.486),
    ]

    for season, y0, yh, row_label, label_y in row_specs:
        fig.text(
            0.015, label_y, row_label,
            fontsize=10.5, fontweight="normal", color="#1A1A1A",
            ha="left", va="bottom",
        )
        last_im = None
        for reg in regions:
            x0, xw = reg["box_x"]
            ax = fig.add_axes([x0, y0, xw, yh], facecolor="#FFFFFF")

            lon2d, lat2d = grids[reg["id"]]
            mask = masks[reg["id"]]
            field = _make_field(reg["id"], season, lon2d, lat2d)
            masked_field = np.ma.masked_where(~mask, field)

            lo0, lo1 = reg["xlim"]
            la0, la1 = reg["ylim"]
            last_im = ax.imshow(
                masked_field,
                extent=[lo0, lo1, la0, la1],
                origin="upper",
                cmap=cmap,
                vmin=-1.0,
                vmax=1.0,
                interpolation="bilinear",
                aspect="auto",
                zorder=1,
            )

            # Plot red primary markers
            rx = [p[0] for p in reg["red"]]
            ry = [p[1] for p in reg["red"]]
            ax.scatter(
                rx, ry, s=42, c=primary_col, edgecolors="#2B0000",
                linewidths=0.55, zorder=5, clip_on=False,
            )

            # Plot pink secondary markers
            px = [p[0] for p in reg["pink"]]
            py = [p[1] for p in reg["pink"]]
            ax.scatter(
                px, py, s=16, c=secondary_col, edgecolors="#1F1F1F",
                linewidths=0.55, zorder=5, clip_on=False,
            )

            # Labels only in row 1 (warm / DJF)
            if season == "warm":
                for lo, la, txt, off, ha, va, col in reg["red"]:
                    ax.annotate(
                        txt, xy=(lo, la), xytext=off, textcoords="offset points",
                        fontsize=9.2, color=col, ha=ha, va=va, zorder=6,
                    )
                for lo, la, txt, off, ha, va, col in reg["pink"]:
                    pe = (
                        [mpe.withStroke(linewidth=1.1, foreground="#222222", alpha=0.55)]
                        if col.upper().startswith("#FF")
                        else [mpe.withStroke(linewidth=1.2, foreground="#FFFFFF", alpha=0.75)]
                        if txt == "9"
                        else []
                    )
                    ax.annotate(
                        txt, xy=(lo, la), xytext=off, textcoords="offset points",
                        fontsize=8.6, color=col, ha=ha, va=va, zorder=6,
                        path_effects=pe,
                    )
                for lo, la, txt, ha, va, col, fs in reg["notes"]:
                    pe = (
                        [mpe.withStroke(linewidth=1.1, foreground="#222222", alpha=0.55)]
                        if col.upper().startswith("#FF")
                        else []
                    )
                    ax.text(
                        lo, la, txt, fontsize=fs, color=col,
                        ha=ha, va=va, zorder=6, linespacing=1.18,
                        path_effects=pe,
                    )

            ax.set_xlim(lo0, lo1)
            ax.set_ylim(la0, la1)
            ax.set_xticks(reg["xticks"])
            ax.set_xticklabels(reg["xlabels"], fontsize=8.8, color="#1A1A1A")
            ax.set_yticks([-40, -30, -20, -10])
            ax.set_yticklabels(["40", "30", "20", "10"], fontsize=8.8, color="#1A1A1A")
            ax.set_xlabel(reg["xlabel"], fontsize=9.5, color="#1A1A1A", labelpad=4)
            ax.set_ylabel("纬度 (°S)", fontsize=9.5, color="#1A1A1A", labelpad=4)

            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_color("#222222")
            ax.spines["left"].set_linewidth(0.85)
            ax.spines["bottom"].set_color("#222222")
            ax.spines["bottom"].set_linewidth(0.85)
            ax.tick_params(direction="out", length=3.5, width=0.8, colors="#222222", pad=2.5)

        # Matching colorbar per row (aligned cleanly on right)
        cb_h = yh * 0.72
        cb_y = y0 + (yh - cb_h) * 0.44
        cax = fig.add_axes([0.918, cb_y, 0.0155, cb_h])
        cb = fig.colorbar(last_im, cax=cax, orientation="vertical")
        cb.outline.set_visible(False)
        cb.ax.yaxis.set_major_locator(FixedLocator([-1.0, -0.5, 0.0, 0.5]))
        cb.set_ticklabels(["−1.0", "−0.5", "0", "0.5"])
        cb.ax.tick_params(
            direction="in", length=3.5, width=0.8,
            color="#FFFFFF", labelcolor="#1A1A1A", labelsize=8.8, pad=4,
        )
        # Subtle white ticks on both edges of colorbar (matching Nature style)
        y_trans = cb.ax.get_yaxis_transform()
        for tv in (-0.5, 0.0, 0.5):
            cb.ax.plot([0.0, 0.22], [tv, tv], color="#FFFFFF", linewidth=0.8, transform=y_trans, clip_on=False)
            cb.ax.plot([0.78, 1.0], [tv, tv], color="#FFFFFF", linewidth=0.8, transform=y_trans, clip_on=False)
        cax.set_title("气候指数", fontsize=9.8, color="#1A1A1A", pad=8, loc="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
