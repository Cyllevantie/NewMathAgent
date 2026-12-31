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
import matplotlib.patches as mpatches
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap, LogNorm, to_rgb
from matplotlib.gridspec import GridSpec
import numpy as np
from scipy.interpolate import CubicSpline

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

# --- Inlined offline Natural Earth 110m world polygons (standalone) ---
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
_ROB_X = np.array([1.0000,0.9986,0.9954,0.9900,0.9822,0.9730,0.9600,0.9427,0.9216,0.8962,0.8679,0.8350,0.7986,0.7597,0.7186,0.6732,0.6213,0.5722,0.5322])
_ROB_Y = np.array([0.0000,0.0620,0.1240,0.1860,0.2480,0.3100,0.3720,0.4340,0.4958,0.5571,0.6176,0.6769,0.7346,0.7903,0.8435,0.8936,0.9394,0.9761,1.0000])
_CS_X = CubicSpline(_ROB_LATS, _ROB_X, bc_type="natural")
_CS_Y = CubicSpline(_ROB_LATS, _ROB_Y, bc_type="natural")


def project_robinson(lons: np.ndarray, lats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    al = np.clip(np.abs(lats), 0.0, 90.0)
    return 0.8487 * _CS_X(al) * np.deg2rad(lons), 1.3523 * _CS_Y(al) * np.sign(lats)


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


def _clip_poly_lat(poly: np.ndarray, lat_cut: float, keep_above: bool) -> list[np.ndarray]:
    """Sutherland-Hodgman clip against horizontal latitude line."""
    def inside(p):
        return p[1] >= lat_cut if keep_above else p[1] <= lat_cut

    pts = poly[:-1] if np.allclose(poly[0], poly[-1]) else poly
    if len(pts) < 3:
        return []
    out = []
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        ia, ib = inside(a), inside(b)
        if ib:
            if not ia:
                t = (lat_cut - a[1]) / (b[1] - a[1] + 1e-12)
                out.append(np.array([a[0] + t * (b[0] - a[0]), lat_cut]))
            out.append(b)
        elif ia:
            t = (lat_cut - a[1]) / (b[1] - a[1] + 1e-12)
            out.append(np.array([a[0] + t * (b[0] - a[0]), lat_cut]))
    if len(out) < 3:
        return []
    arr = np.vstack(out + [out[0]])
    return [arr]


def _classify_zone(code: str, poly: np.ndarray) -> str:
    """Map ISO-3 polygons into 7 generic global zones matching reference layout."""
    clon = float(np.mean(poly[:, 0]))
    clat = float(np.mean(poly[:, 1]))

    if code in {"CAN", "USA", "GRL", "BMU", "SPM"}:
        return "nearctic"
    if code == "MEX":
        return "nearctic" if clat >= 22.0 else "neotropic"
    if code in {
        "BRA", "ARG", "CHL", "PER", "COL", "VEN", "ECU", "BOL", "PRY", "URY",
        "GUY", "SUR", "GUF", "FLK", "GTM", "BLZ", "HND", "SLV", "NIC", "CRI",
        "PAN", "CUB", "JAM", "HTI", "DOM", "PRI", "BHS", "TTO", "BRB", "DMA",
        "GRD", "KNA", "LCA", "VCT", "ATG",
    }:
        return "neotropic"
    if code in {"AUS", "NZL", "PNG", "SLB", "VUT", "NCL", "TLS"}:
        return "australasia"
    if code in {"FJI", "WSM", "TON", "PYF", "GUM", "FSM", "MHL", "PLW", "KIR", "NRU", "TUV"}:
        return "oceania"
    if code == "IDN":
        return "australasia" if clon >= 119.5 else "indomalayan"
    if code in {
        "IND", "PAK", "LKA", "BGD", "NPL", "BTN", "MMR", "THA", "LAO", "VNM",
        "KHM", "MYS", "BRN", "SGP", "PHL", "TWN",
    }:
        return "indomalayan"
    if code in {
        "MAR", "DZA", "TUN", "LBY", "EGY", "ESH",
        "PRT", "ESP", "FRA", "GBR", "IRL", "ISL", "NOR", "SWE", "FIN", "DNK",
        "NLD", "BEL", "LUX", "DEU", "CHE", "AUT", "ITA", "POL", "CZE", "SVK",
        "HUN", "ROU", "BGR", "GRC", "HRV", "SVN", "BIH", "SRB", "MNE", "MKD",
        "ALB", "UKR", "BLR", "MDA", "EST", "LVA", "LTU", "RUS", "TUR", "CYP",
        "GEO", "ARM", "AZE", "KAZ", "UZB", "TKM", "KGZ", "TJK", "AFG", "IRN",
        "IRQ", "SYR", "LBN", "ISR", "PSE", "JOR", "SAU", "KWT", "QAT", "ARE",
        "OMN", "YEM", "MNG", "CHN", "PRK", "KOR", "JPN", "KOS", "CYN",
    }:
        return "palaearctic"
    if code in {
        "MRT", "MLI", "NER", "TCD", "SDN", "SSD", "ERI", "DJI", "SOM", "SOL",
        "ETH", "SEN", "GMB", "GNB", "GIN", "SLE", "LBR", "CIV", "GHA", "TGO",
        "BEN", "BFA", "NGA", "CMR", "CAF", "GNQ", "GAB", "COG", "COD", "AGO",
        "UGA", "RWA", "BDI", "KEN", "TZA", "ZMB", "MWI", "MOZ", "ZWE", "BWA",
        "NAM", "ZAF", "LSO", "SWZ", "MDG",
    }:
        return "afrotropic"
    # Fallback by geography
    if clon < -30:
        return "nearctic" if clat >= 22 else "neotropic"
    if clat >= 20 and clon >= -20:
        return "palaearctic"
    if clon >= 100 and clat < 10:
        return "australasia"
    if clon >= 65 and clat >= 5:
        return "indomalayan"
    return "afrotropic"


def _blend_hex(c1: str, c2: str, t: float) -> tuple[float, float, float]:
    a = np.array(to_rgb(c1))
    b = np.array(to_rgb(c2))
    return tuple((1.0 - t) * a + t * b)


def _generate_nodes(seed: int = 42):
    """Create geographically faithful node locations with (lon, lat, endemic, native)."""
    rng = np.random.default_rng(seed)

    # Major anchor nodes matching the reference visual prominence
    anchors = [
        # (lon, lat, endemic, native)
        (47.0, -19.0, 210, 460),   # Madagascar
        (143.0, -5.5, 165, 500),   # New Guinea
        (114.8, 0.5, 82, 300),     # Borneo
        (101.2, -0.5, 22, 230),    # Sumatra
        (110.2, -7.4, 24, 250),    # Java
        (121.0, 15.8, 22, 185),    # Luzon
        (125.0, 7.6, 18, 130),     # Mindanao
        (121.0, 23.6, 46, 260),    # Taiwan
        (138.8, 36.2, 42, 320),    # Honshu
        (131.0, 32.5, 20, 260),    # Kyushu
        (133.5, 33.8, 14, 210),    # Shikoku
        (142.8, 43.3, 8, 110),     # Hokkaido
        (80.7, 7.7, 45, 225),      # Sri Lanka
        (-2.0, 54.0, 18, 210),     # Great Britain
        (-8.0, 53.2, 10, 110),     # Ireland
        (14.2, 37.5, 22, 270),     # Sicily
        (9.0, 40.0, 20, 180),      # Sardinia
        (9.1, 42.1, 14, 150),      # Corsica
        (24.9, 35.2, 20, 200),     # Crete
        (33.3, 35.1, 14, 340),     # Cyprus
        (2.8, 39.6, 12, 135),      # Mallorca
        (-79.5, 22.0, 40, 215),    # Cuba
        (-70.5, 19.0, 46, 205),    # Hispaniola
        (-77.3, 18.1, 18, 120),    # Jamaica
        (-66.5, 18.2, 16, 130),    # Puerto Rico
        (146.5, -42.0, 20, 205),   # Tasmania
        (175.4, -38.8, 18, 70),    # NZ North
        (170.5, -43.5, 15, 55),    # NZ South
        (165.4, -21.4, 24, 95),    # New Caledonia
        (178.0, -18.0, 12, 48),    # Fiji
        (-155.5, 19.6, 20, 62),    # Hawaii
        (-157.8, 21.4, 16, 48),    # Oahu
        (-159.5, 22.0, 10, 35),    # Kauai
        (-90.6, -0.4, 18, 4),      # Galapagos
        (54.0, 12.5, 12, 32),      # Socotra
        (57.5, -20.2, 10, 26),     # Mauritius
        (55.5, -21.1, 8, 24),      # Reunion
        (43.8, -11.8, 8, 22),      # Comoros
        (55.5, -4.6, 6, 18),       # Seychelles
        (-15.5, 28.0, 16, 135),    # Canary
        (-25.5, 37.8, 10, 40),     # Azores
        (-17.0, 32.7, 10, 60),     # Madeira
        (-23.8, 15.8, 8, 26),      # Cape Verde
        (-55.5, 48.6, 4, 22),      # Newfoundland
        (-68.0, -54.5, 4, 6),      # Tierra del Fuego
        (-59.0, -51.7, 2, 4),      # Falklands
        (-78.8, -33.7, 5, 6),      # Juan Fernandez
        (-109.3, -27.1, 1, 2),     # Easter
        (-149.4, -17.6, 8, 22),    # Tahiti
        (-172.0, -13.9, 6, 18),    # Samoa
        (167.0, -16.0, 10, 38),    # Vanuatu
        (160.0, -9.5, 14, 52),     # Solomons
        (120.5, -8.5, 16, 95),     # Flores/Lesser Sunda
        (121.5, -2.5, 22, 115),    # Sulawesi
        (128.0, 26.5, 10, 95),     # Ryukyu
        (126.5, 33.4, 5, 85),      # Jeju
        (110.0, 19.2, 12, 125),    # Hainan
        (92.7, 12.2, 10, 75),      # Andaman
        (93.8, 7.6, 8, 45),        # Nicobar
        (73.2, 3.0, 2, 16),        # Maldives
        (16.0, 68.0, 1, 18),       # Lofoten
        (10.5, 59.5, 2, 28),       # Skagerrak
        (18.5, 57.5, 2, 32),       # Baltic
        (-19.0, 64.8, 1, 4),       # Iceland
        (-50.0, 69.0, 0, 2),       # W Greenland
        (-36.0, 66.5, 0, 1),       # E Greenland
    ]

    # Regional cluster definitions: (lon_c, lat_c, lon_sd, lat_sd, n, end_range, nat_range)
    clusters = [
        # Caribbean & Gulf
        (-74.0, 20.5, 6.5, 3.8, 24, (0, 22), (4, 115)),
        (-63.0, 14.5, 2.5, 3.2, 14, (0, 10), (3, 45)),
        # Mediterranean & Europe
        (14.0, 39.5, 11.0, 3.8, 28, (0, 18), (12, 190)),
        (-4.5, 53.5, 4.5, 4.0, 12, (0, 8), (15, 110)),
        (16.0, 60.5, 6.5, 4.5, 10, (0, 3), (8, 55)),
        # East Asia / Japan / Taiwan / Korea
        (134.0, 34.5, 7.0, 6.0, 26, (0, 18), (18, 240)),
        (124.5, 25.0, 4.0, 3.5, 12, (0, 12), (10, 130)),
        # SE Asia / Indonesia / Philippines / Melanesia
        (114.0, -2.5, 11.0, 6.5, 34, (0, 24), (10, 165)),
        (123.5, 11.5, 3.8, 5.2, 18, (0, 18), (10, 120)),
        (142.0, -5.0, 10.0, 5.5, 16, (0, 22), (8, 125)),
        (158.0, -10.5, 8.0, 6.0, 14, (0, 12), (5, 42)),
        # Atlantic islands (Macaronesia / St Helena / Gulf of Guinea)
        (-21.0, 28.0, 6.0, 7.5, 14, (0, 10), (4, 68)),
        (-13.5, 14.0, 3.0, 3.5, 8, (0, 5), (2, 16)),
        (6.5, 1.5, 2.5, 2.2, 4, (1, 6), (6, 20)),
        # Indian Ocean (East Africa / Madagascar / Mascarene)
        (48.0, -16.0, 6.5, 7.0, 14, (0, 14), (4, 48)),
        (62.0, -12.0, 8.0, 6.5, 8, (0, 6), (2, 22)),
        # Central & South Pacific
        (-157.0, 20.5, 4.0, 2.5, 10, (0, 12), (4, 38)),
        (-168.0, -15.0, 10.0, 6.0, 14, (0, 8), (1, 14)),
        (-145.0, -15.0, 8.0, 6.0, 8, (0, 5), (1, 10)),
        # Australia / NZ / South Pacific
        (173.0, -40.5, 5.0, 4.5, 10, (0, 10), (4, 42)),
        (152.0, -25.0, 9.0, 8.5, 8, (0, 8), (3, 30)),
        # North America coasts & Arctic
        (-66.0, 45.0, 5.0, 4.5, 8, (0, 4), (4, 40)),
        (-125.0, 38.0, 5.0, 10.0, 10, (0, 8), (8, 95)),
        (-52.0, 68.0, 12.0, 6.0, 8, (0, 2), (1, 5)),
        # Scattered southern/global ocean islands
        (-91.0, -0.5, 2.0, 2.0, 5, (0, 8), (1, 6)),
        (-102.0, 18.0, 5.0, 4.0, 4, (0, 4), (2, 16)),
        (140.0, 12.0, 6.0, 5.5, 8, (0, 4), (2, 16)),
        (165.0, -21.0, 5.0, 4.5, 6, (0, 8), (3, 28)),
        (100.0, -12.0, 6.0, 4.5, 5, (0, 4), (1, 12)),
    ]

    lons, lats, endemics, natives = [], [], [], []
    for lo, la, en, na in anchors:
        lons.append(lo)
        lats.append(la)
        endemics.append(en)
        natives.append(na)

    for lo_c, la_c, lo_s, la_s, n, er, nr in clusters:
        c_lo = np.clip(rng.normal(lo_c, lo_s, size=n), -178.0, 178.0)
        c_la = np.clip(rng.normal(la_c, la_s, size=n), -56.0, 74.0)
        # Keep endemic skewed toward smaller sizes with occasional medium values
        u = rng.random(n) ** 1.8
        c_en = er[0] + u * (er[1] - er[0])
        v = rng.random(n) ** 1.15
        c_na = np.exp(np.log(max(1.0, nr[0])) + v * (np.log(nr[1]) - np.log(max(1.0, nr[0]))))
        lons.extend(c_lo)
        lats.extend(c_la)
        endemics.extend(c_en)
        natives.extend(c_na)

    # Extra sparse x-marker positions (zero / unrecorded)
    x_pts = [
        (-14.5, 65.5),
        (-79.2, 23.4),
        (-61.8, 14.3),
        (-174.5, -14.2),
        (-126.0, -24.5),
        (168.5, 0.5),
    ]
    return (
        np.asarray(lons, dtype=float),
        np.asarray(lats, dtype=float),
        np.asarray(endemics, dtype=float),
        np.asarray(natives, dtype=float),
        np.asarray(x_pts, dtype=float),
    )


def _endemic_size(val: np.ndarray) -> np.ndarray:
    """Perceptually match reference bubble sizes for endemic richness 0..210."""
    return 14.0 + 3.65 * np.power(np.maximum(val, 0.0), 0.90)


def _make_ref_cmap() -> LinearSegmentedColormap:
    """Exact blue -> pale blue-white -> terracotta -> dark maroon colormap of panel a."""
    stops = [
        (0.00, "#001C6B"),
        (0.18, "#0A3E82"),
        (0.36, "#4C87B9"),
        (0.49, "#EAF0F4"),
        (0.58, "#E8B89D"),
        (0.73, "#C66434"),
        (0.88, "#8A2804"),
        (1.00, "#541200"),
    ]
    return LinearSegmentedColormap.from_list("ref_native_richness", stops, N=256)


def _draw_world_base(ax, world, facecolor="#D2D2D0", edgecolor="#282828", lw=0.45,
                     zone_colors=None, alpha=1.0, zorder_poly=2, split_sahara=False):
    """Draw Robinson-projected world polygons excluding Antarctica."""
    # Optional graticule for panel a
    if zone_colors is None:
        lats_grid = np.linspace(-60, 82, 160)
        for lon in [-180, -120, -60, 0, 60, 120, 180]:
            gx, gy = project_robinson(np.full_like(lats_grid, lon), lats_grid)
            ax.plot(gx, gy, color="#E4E4E4", lw=0.55 if abs(lon) < 180 else 0.7, zorder=0)
        lons_grid = np.linspace(-180, 180, 220)
        for lat in [-60, -30, 0, 30, 60]:
            gx, gy = project_robinson(lons_grid, np.full_like(lons_grid, lat))
            ax.plot(gx, gy, color="#E4E4E4", lw=0.55, zorder=0)

    patches_list = []
    face_list = []
    for code, rings in world.items():
        if code == "ATA":
            continue
        for poly in rings:
            if np.max(poly[:, 1]) < -59.0:
                continue
            sub_items = []
            if zone_colors is not None and code == "MEX":
                for sp in _clip_poly_lat(poly, 22.5, True):
                    sub_items.append((sp, "nearctic"))
                for sp in _clip_poly_lat(poly, 22.5, False):
                    sub_items.append((sp, "neotropic"))
            elif zone_colors is not None and split_sahara and code in {"DZA", "LBY", "EGY", "ESH"}:
                for sp in _clip_poly_lat(poly, 21.0, True):
                    sub_items.append((sp, "palaearctic"))
                for sp in _clip_poly_lat(poly, 21.0, False):
                    sub_items.append((sp, "afrotropic"))
            elif zone_colors is not None and split_sahara and code in {"MRT", "MLI", "NER", "TCD", "SDN"}:
                for sp in _clip_poly_lat(poly, 21.0, True):
                    sub_items.append((sp, "palaearctic"))
                for sp in _clip_poly_lat(poly, 21.0, False):
                    sub_items.append((sp, "afrotropic"))
            elif zone_colors is not None and code == "CHN":
                for sp in _clip_poly_lat(poly, 23.0, True):
                    sub_items.append((sp, "palaearctic"))
                for sp in _clip_poly_lat(poly, 23.0, False):
                    sub_items.append((sp, "indomalayan"))
            else:
                z = _classify_zone(code, poly) if zone_colors is not None else None
                sub_items.append((poly, z))

            for sp, z in sub_items:
                px, py = project_robinson(sp[:, 0], sp[:, 1])
                xy = np.column_stack([px, py])
                patches_list.append(mpatches.Polygon(xy, closed=True))
                face_list.append(zone_colors[z] if (zone_colors is not None and z is not None) else facecolor)

    pc = PatchCollection(
        patches_list,
        facecolors=face_list,
        edgecolors=edgecolor,
        linewidths=lw,
        alpha=alpha,
        zorder=zorder_poly,
    )
    ax.add_collection(pc)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference zone palette
    ref_zone_colors = {
        "mainland": "#595A5A",
        "palaearctic": "#0A4B61",
        "indomalayan": "#FFA34D",
        "australasia": "#FC7E5B",
        "neotropic": "#FFD166",
        "afrotropic": "#F52D0B",
        "nearctic": "#093D0B",
        "oceania": "#0A8E7A",
    }

    if has_pal:
        pal = get_palette("auto")
        pal_cycle = [pal[i % len(pal)] for i in range(8)]
        zone_colors = {
            "mainland": pal_cycle[7],
            "palaearctic": pal_cycle[0],
            "indomalayan": pal_cycle[1],
            "australasia": pal_cycle[2],
            "neotropic": pal_cycle[3],
            "afrotropic": pal_cycle[4],
            "nearctic": pal_cycle[5],
            "oceania": pal_cycle[6],
        }
        land_color = _blend_hex("#DCE0E4", pal_cycle[0], 0.22)
        hist_color = pal_cycle[0]
        curve_color = pal_cycle[1]
        bar_main_color = pal_cycle[7]
    else:
        zone_colors = ref_zone_colors
        land_color = "#D1D1CF"
        hist_color = "#080808"
        curve_color = "#2040FF"
        bar_main_color = "#595A5A"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    elif has_pal:
        cmap = LinearSegmentedColormap.from_list("pal_cmap", [pal_cycle[0], "#F0F2F4", pal_cycle[1], pal_cycle[4]], N=256)
    else:
        cmap = _make_ref_cmap()

    world = load_world_lonlat()
    lons, lats, endemics, natives, x_pts = _generate_nodes(seed=42)

    # Exact aspect ratio 2167 / 1953 = 1.1096
    fig = plt.figure(figsize=(11.1, 10.0), facecolor="#FFFFFF")

    # Invisible corner anchors to lock tight aspect ratio
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # --- Panel a: Global map + marginal latitudinal histograms ---
    ax_map = fig.add_axes([0.044, 0.492, 0.912, 0.502])
    ax_map.set_facecolor("#FFFFFF")

    _draw_world_base(ax_map, world, facecolor=land_color, edgecolor="#242424", lw=0.45, zorder_poly=2)

    px, py = project_robinson(lons, lats)
    sizes = _endemic_size(endemics)
    # Sort so smaller points sit on top of huge ones for crisp visibility
    order = np.argsort(sizes)[::-1]
    norm = LogNorm(vmin=1.0, vmax=500.0)
    sc = ax_map.scatter(
        px[order], py[order],
        s=sizes[order],
        c=np.clip(natives[order], 1.0, 500.0),
        cmap=cmap,
        norm=norm,
        edgecolors="#FFFFFF",
        linewidths=0.18,
        alpha=0.95,
        zorder=5,
    )

    # Small black x markers (zero/unrecorded)
    xx, xy = project_robinson(x_pts[:, 0], x_pts[:, 1])
    ax_map.scatter(xx, xy, marker="x", s=28, color="#0A0A0A", linewidths=1.4, zorder=6)

    xmin, _ = project_robinson(np.array([-180.0]), np.array([0.0]))
    xmax, _ = project_robinson(np.array([180.0]), np.array([0.0]))
    _, ymin = project_robinson(np.array([0.0]), np.array([-59.0]))
    _, ymax = project_robinson(np.array([0.0]), np.array([82.5]))
    ax_map.set_xlim(xmin[0] * 1.005, xmax[0] * 1.005)
    ax_map.set_ylim(ymin[0] * 1.015, ymax[0] * 1.01)
    ax_map.set_aspect("equal", adjustable="box")
    ax_map.axis("off")

    # Left & Right latitudinal histograms aligned directly with ax_map y-range
    map_pos = ax_map.get_position()
    bins = np.linspace(-58.0, 78.0, 32)
    bin_centers = 0.5 * (bins[:-1] + bins[1:])

    # Left histogram: Endemic richness distribution (bars pointing LEFT)
    h_left, _ = np.histogram(lats, bins=bins, weights=endemics + 0.6)
    h_left = h_left / (h_left.max() + 1e-9)
    h_left_scaled = h_left ** 1.05
    ax_hl = fig.add_axes([0.000, map_pos.y0, 0.048, map_pos.height])
    ax_hl.barh(bin_centers, h_left_scaled, height=(bins[1] - bins[0]) * 0.94,
               color=hist_color, edgecolor="none", align="center", zorder=3)
    # Dashed blue trend curve curving gently outward toward bottom
    yl_c = np.linspace(-58.0, 78.0, 200)
    t_norm = (78.0 - yl_c) / (78.0 + 58.0)
    xl_c = 0.14 - 0.18 * (t_norm ** 1.65)
    ax_hl.plot(xl_c, yl_c, color=curve_color, ls="--", lw=1.45, zorder=4, clip_on=False)
    ax_hl.set_xlim(1.02, 0.0)  # reversed so bars point left from right baseline
    ax_hl.set_ylim(-59.0, 82.5)
    ax_hl.axis("off")

    # Right histogram: Native richness distribution (bars pointing RIGHT)
    h_right, _ = np.histogram(lats, bins=bins, weights=natives)
    h_right = h_right / (h_right.max() + 1e-9)
    h_right_scaled = h_right ** 1.15
    ax_hr = fig.add_axes([0.952, map_pos.y0, 0.048, map_pos.height])
    ax_hr.barh(bin_centers, h_right_scaled, height=(bins[1] - bins[0]) * 0.94,
               color=hist_color, edgecolor="none", align="center", zorder=3)
    yr_c = np.linspace(-58.0, 78.0, 200)
    tr_norm = (78.0 - yr_c) / (78.0 + 58.0)
    xr_c = 0.04 - 0.085 * (tr_norm ** 1.65)
    ax_hr.plot(xr_c, yr_c, color=curve_color, ls="--", lw=1.45, zorder=4, clip_on=False)
    ax_hr.set_xlim(0.0, 1.02)
    ax_hr.set_ylim(-59.0, 82.5)
    ax_hr.axis("off")

    # Top-left bubble size legend inside panel a
    leg_vals = [0, 6, 23, 43, 75, 210]
    leg_handles = [
        ax_map.scatter([], [], s=_endemic_size(np.array([v]))[0], color="#080808", edgecolors="none", label=str(v))
        for v in leg_vals
    ]
    fig.text(0.062, 0.985, "专有指标量", fontsize=10.2, fontweight="medium", va="top", ha="left", color="#111111", zorder=10)
    leg = fig.legend(
        handles=leg_handles,
        loc="upper left",
        bbox_to_anchor=(0.052, 0.960),
        frameon=False,
        labelspacing=0.66,
        handletextpad=0.60,
        borderpad=0.2,
        fontsize=9.0,
    )
    for txt in leg.get_texts():
        txt.set_color("#111111")

    # Top-right vertical colorbar inside panel a
    cax = fig.add_axes([0.878, 0.798, 0.023, 0.145])
    cb = fig.colorbar(sc, cax=cax, orientation="vertical")
    cb.outline.set_visible(False)
    cb_ticks = [1, 10, 50, 100, 250, 500]
    cb.set_ticks(cb_ticks)
    cb.set_ticklabels([str(t) for t in cb_ticks])
    cb.ax.tick_params(labelsize=8.8, length=3, width=0.75, pad=3, color="#222222")
    fig.text(0.890, 0.952, "基准指标量", ha="center", va="bottom", fontsize=10.2, fontweight="medium", color="#111111")

    # Panel label 'a'
    fig.text(0.005, 0.990, "a", fontsize=14.0, fontweight="bold", va="top", ha="left", color="#000000")

    # --- Panel b: UpSet intersection plot + inset realm map ---
    fig.text(0.008, 0.482, "b", fontsize=13.5, fontweight="bold", va="top", ha="left", color="#000000")

    # Rows: 0=Mainland, 1=Palaearctic, 2=Indomalayan, 3=Australasia, 4=Neotropic, 5=Afrotropic, 6=Nearctic, 7=Oceania
    row_keys = ["mainland", "palaearctic", "indomalayan", "australasia", "neotropic", "afrotropic", "nearctic", "oceania"]
    row_labels = ["主体区", "北域区", "东南域", "南澳域", "新南域", "非域区", "新北域", "大洋域"]

    # Exact 25 intersections: (count, active_row_indices, bar_color_key, dot_colored_flag)
    intersections = [
        (16720, [0], "mainland", False),
        (1395,  [0, 1], "mainland", False),
        (466,   [2], "indomalayan", True),
        (443,   [3], "australasia", True),
        (256,   [5], "afrotropic", True),
        (233,   [0, 2], "mainland", False),
        (217,   [4], "neotropic", True),
        (195,   [0, 6], "mainland", False),
        (192,   [1], "palaearctic", True),
        (178,   [0, 3], "mainland", False),
        (129,   [0, 4], "mainland", False),
        (122,   [7], "oceania", True),
        (74,    [0, 5], "mainland", False),
        (63,    [0, 1, 2], "mainland", False),
        (55,    [0, 1, 2, 3], "mainland", False),
        (17,    [2, 3], "mainland", True),
        (14,    [1, 2], "mainland", True),
        (13,    [0, 1, 4], "mainland", False),
        (9,     [6], "nearctic", True),
        (9,     [0, 1, 2, 5], "mainland", False),
        (6,     [0, 2, 7], "mainland", False),
        (4,     [0, 4, 6, 7], "mainland", False),
        (4,     [4, 7], "mainland", True),
        (4,     [0, 1, 4, 6], "mainland", False),
        (3,     [0, 2, 5], "mainland", False),
    ]

    n_bars = len(intersections)
    xs = np.arange(n_bars)
    counts = np.array([it[0] for it in intersections], dtype=float)
    bar_cols = [zone_colors[it[2]] if it[2] != "mainland" else bar_main_color for it in intersections]

    ax_bar = fig.add_axes([0.112, 0.175, 0.878, 0.295])
    ax_bar.bar(xs, counts, width=0.87, color=bar_cols, edgecolor="none", zorder=3)
    ax_bar.set_yscale("log")
    ax_bar.set_ylim(0.85, 25500.0)
    ax_bar.set_xlim(-0.62, n_bars - 0.38)
    ax_bar.set_yticks([1, 10, 100, 1000, 10000])
    ax_bar.set_yticklabels(["1", "10", "100", "1,000", "10,000"], fontsize=8.8, color="#111111")
    ax_bar.set_ylabel("交集规模", fontsize=9.8, fontweight="medium", color="#111111", labelpad=6)
    ax_bar.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
    ax_bar.tick_params(axis="y", which="minor", left=False)
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["bottom"].set_visible(False)
    ax_bar.spines["left"].set_color("#222222")
    ax_bar.spines["left"].set_linewidth(0.8)

    # Bar value labels directly above bars
    for i, c in enumerate(counts):
        lbl = f"{int(c):,}"
        ax_bar.text(i, c * 1.16, lbl, ha="center", va="bottom",
                    fontsize=7.3 if n_bars > 20 else 8.0, color="#6A513B" if not has_pal else "#222222")

    # Dot matrix below bars
    ax_mat = fig.add_axes([0.112, 0.012, 0.878, 0.156])
    ax_mat.set_xlim(-0.62, n_bars - 0.38)
    ax_mat.set_ylim(7.55, -0.55)  # row 0 at top, row 7 at bottom
    ax_mat.axis("off")

    # Inactive gray background dots
    for r in range(8):
        ax_mat.scatter(xs, np.full(n_bars, r), s=52, color="#D8D8D8",
                       edgecolors="#8A8A8A", linewidths=0.45, zorder=1)

    # Active dots & connecting vertical segments
    for i, (_, active_rows, bar_key, dot_colored) in enumerate(intersections):
        if len(active_rows) > 1:
            ax_mat.plot([i, i], [min(active_rows), max(active_rows)],
                        color="#0A0A0A", lw=1.55, zorder=2)
        for r in active_rows:
            if dot_colored:
                dc = zone_colors[row_keys[r]]
            else:
                dc = "#0A0A0A"
            ax_mat.scatter([i], [r], s=54, color=dc, edgecolors="#1A1A1A", linewidths=0.55, zorder=3)

    # Colored row labels on the left of the matrix
    for r, (rk, rl) in enumerate(zip(row_keys, row_labels)):
        lbl_col = zone_colors[rk] if r > 0 else "#4F4F4F"
        ax_mat.text(-0.85, r, rl, ha="right", va="center", fontsize=8.8, color=lbl_col, fontweight="medium")

    # Vertical bracket + rotated label for "仅离散区 (4,128 项)" covering rows 1..7
    fig.lines.append(
        matplotlib.lines.Line2D([0.036, 0.036], [0.016, 0.138],
                                transform=fig.transFigure, color="#7A5218", lw=1.35)
    )
    fig.text(0.023, 0.077, "仅离散区 (4,128 项)", ha="center", va="center",
             rotation=90, fontsize=8.6, color="#7A5218", fontweight="medium")

    # --- Inset biogeographic realm world map at upper-right of panel b ---
    ax_inset = fig.add_axes([0.592, 0.278, 0.392, 0.206])
    ax_inset.set_facecolor("none")
    _draw_world_base(ax_inset, world, edgecolor="#FFFFFF", lw=0.12,
                     zone_colors=zone_colors, alpha=1.0, zorder_poly=2, split_sahara=True)
    ix_min, _ = project_robinson(np.array([-175.0]), np.array([0.0]))
    ix_max, _ = project_robinson(np.array([180.0]), np.array([0.0]))
    _, iy_min = project_robinson(np.array([0.0]), np.array([-58.0]))
    _, iy_max = project_robinson(np.array([0.0]), np.array([84.0]))
    ax_inset.set_xlim(ix_min[0] * 1.02, ix_max[0] * 1.02)
    ax_inset.set_ylim(iy_min[0] * 1.02, iy_max[0] * 1.02)
    ax_inset.set_aspect("equal")
    ax_inset.axis("off")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
