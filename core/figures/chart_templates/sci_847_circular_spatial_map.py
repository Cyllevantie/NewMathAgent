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
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.gridspec import GridSpec
from matplotlib.lines import Line2D
from matplotlib.patches import Arc, Circle, Polygon, Wedge
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.stats import gaussian_kde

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

# Inline Natural Earth 110m world polygons (standalone, zero external deps)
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


def lat_to_merc(lat: np.ndarray | float) -> np.ndarray | float:
    lat_c = np.clip(lat, -82.0, 82.0)
    return np.degrees(np.log(np.tan(np.pi / 4.0 + np.radians(lat_c) / 2.0)))


def merc_to_lat(y: np.ndarray | float) -> np.ndarray | float:
    return np.degrees(2.0 * np.arctan(np.exp(np.radians(y))) - np.pi / 2.0)


def _is_recolor_mode() -> bool:
    return bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))


def _resolve_colors() -> dict[str, str]:
    default_c1 = "#6677DE"
    default_c2 = "#E39A38"
    default_both = "#B84FD4"
    default_ocean = "#9BB3CC"
    default_land_lo = "#DADDB8"
    default_land_mid = "#B1BE9B"
    default_land_hi = "#819A72"
    default_line = "#1B1E2E"

    if _is_recolor_mode():
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            c1, c2, c3 = pal[0], pal[1], pal[2]
        elif len(pal) == 2:
            c1, c2, c3 = pal[0], pal[1], "#B84FD4"
        else:
            c1, c2, c3 = default_c1, default_c2, default_both
        return {
            "c1": c1,
            "c2": c2,
            "both": c3,
            "ocean": "#B8C4CF",
            "land_lo": "#E5E6DC",
            "land_mid": "#C7CEBF",
            "land_hi": "#96A593",
            "line": "#1E2230",
        }
    return {
        "c1": default_c1,
        "c2": default_c2,
        "both": default_both,
        "ocean": default_ocean,
        "land_lo": default_land_lo,
        "land_mid": default_land_mid,
        "land_hi": default_land_hi,
        "line": default_line,
    }


def _build_terrain_image(
    world: dict[str, list[np.ndarray]],
    lon_min: float,
    lon_max: float,
    y_min: float,
    y_max: float,
    colors: dict[str, str],
    rng: np.random.Generator,
) -> np.ndarray:
    nx, ny = 660, 350
    ss = 2  # supersampling for smooth coastlines
    w_ss, h_ss = nx * ss, ny * ss

    def _to_px(coords: np.ndarray) -> list[tuple[float, float]]:
        xs = (coords[:, 0] - lon_min) / (lon_max - lon_min) * (w_ss - 1)
        ys_m = lat_to_merc(coords[:, 1])
        # row 0 is top (y_max)
        ys = (y_max - ys_m) / (y_max - y_min) * (h_ss - 1)
        return list(zip(xs.tolist(), ys.tolist()))

    mask_img = Image.new("L", (w_ss, h_ss), 0)
    draw = ImageDraw.Draw(mask_img)
    for rings in world.values():
        for poly in rings:
            if (
                poly[:, 0].max() < lon_min - 2
                or poly[:, 0].min() > lon_max + 2
                or poly[:, 1].max() < 30.0
                or poly[:, 1].min() > 75.0
            ):
                continue
            pts = _to_px(poly)
            if len(pts) >= 3:
                draw.polygon(pts, fill=255)

    # Carve out Caspian Sea (often omitted or closed in 110m data)
    caspian = np.array([
        [47.0, 46.9], [48.8, 47.0], [50.8, 46.8], [52.6, 46.4], [53.2, 45.2],
        [51.4, 44.6], [51.0, 43.2], [52.8, 42.3], [53.6, 41.2], [52.8, 40.3],
        [53.7, 39.2], [54.0, 37.6], [53.2, 36.8], [51.3, 36.6], [49.4, 37.3],
        [48.8, 38.6], [49.4, 40.1], [50.2, 40.4], [49.2, 41.1], [48.2, 42.2],
        [47.5, 43.2], [47.4, 44.4], [46.7, 45.4], [47.0, 46.9],
    ])
    draw.polygon(_to_px(caspian), fill=0)

    # Subtle large northern lakes (Ladoga & Onega)
    ladoga = np.array([
        [29.8, 60.8], [30.7, 61.6], [31.9, 61.6], [32.7, 60.9], [32.6, 60.1],
        [31.4, 59.9], [30.4, 60.2], [29.8, 60.8],
    ])
    onega = np.array([
        [34.3, 62.6], [35.4, 62.8], [36.2, 62.1], [36.0, 61.1], [34.8, 61.0],
        [34.2, 61.8], [34.3, 62.6],
    ])
    draw.polygon(_to_px(ladoga), fill=0)
    draw.polygon(_to_px(onega), fill=0)

    mask = np.asarray(mask_img.resize((nx, ny), Image.BILINEAR), dtype=np.float64) / 255.0

    # Build multi-scale terrain/vegetation density field
    lons = np.linspace(lon_min, lon_max, nx)[None, :]
    ys_m = np.linspace(y_max, y_min, ny)[:, None]
    lats = merc_to_lat(ys_m)

    n1 = gaussian_filter(rng.standard_normal((ny, nx)), sigma=20.0)
    n2 = gaussian_filter(rng.standard_normal((ny, nx)), sigma=8.5)
    n3 = gaussian_filter(rng.standard_normal((ny, nx)), sigma=3.5)
    n4 = gaussian_filter(rng.standard_normal((ny, nx)), sigma=1.6)

    def _norm(a: np.ndarray) -> np.ndarray:
        return (a - a.mean()) / (a.std() + 1e-9)

    veg = 0.44 * _norm(n1) + 0.36 * _norm(n2) + 0.22 * _norm(n3) + 0.08 * _norm(n4)

    # Macro geographic vegetation / upland belts matching Europe reference
    macro = np.zeros((ny, nx), dtype=np.float64)
    # Dense boreal forest belt in eastern Europe / Russia
    macro += 1.05 * np.exp(-((lons - 48.0) / 22.0) ** 2 - ((lats - 58.0) / 6.5) ** 2)
    macro += 0.65 * np.exp(-((lons - 33.0) / 14.0) ** 2 - ((lats - 56.5) / 6.0) ** 2)
    # Scandinavia forest
    macro += 0.70 * np.exp(-((lons - 17.0) / 7.5) ** 2 - ((lats - 61.5) / 5.0) ** 2)
    # Alps & Central Europe uplands
    macro += 0.85 * np.exp(-((lons - 10.5) / 5.2) ** 2 - ((lats - 46.8) / 1.5) ** 2)
    macro += 0.55 * np.exp(-((lons - 11.5) / 6.0) ** 2 - ((lats - 49.5) / 2.2) ** 2)
    # Carpathians & Balkans
    macro += 0.75 * np.exp(-((lons - 24.0) / 3.8) ** 2 - ((lats - 46.2) / 2.5) ** 2)
    macro += 0.50 * np.exp(-((lons - 19.0) / 3.6) ** 2 - ((lats - 43.2) / 2.3) ** 2)
    # Pyrenees & Cantabria
    macro += 0.60 * np.exp(-((lons - 0.5) / 3.5) ** 2 - ((lats - 42.8) / 1.1) ** 2)
    # Caucasus & northern Anatolia
    macro += 0.65 * np.exp(-((lons - 44.5) / 5.0) ** 2 - ((lats - 42.5) / 1.5) ** 2)
    # Drier plains / steppes (Iberia, France lowlands, Ukraine/Black Sea steppe, Caspian depression)
    macro -= 0.70 * np.exp(-((lons - -3.5) / 5.5) ** 2 - ((lats - 39.8) / 3.2) ** 2)
    macro -= 0.50 * np.exp(-((lons - 1.8) / 4.2) ** 2 - ((lats - 47.0) / 2.8) ** 2)
    macro -= 0.75 * np.exp(-((lons - 36.0) / 10.0) ** 2 - ((lats - 48.0) / 3.5) ** 2)
    macro -= 0.90 * np.exp(-((lons - 52.0) / 10.0) ** 2 - ((lats - 46.5) / 4.5) ** 2)
    macro -= 0.45 * np.exp(-((lons - 64.0) / 9.0) ** 2 - ((lats - 47.0) / 4.2) ** 2)
    macro -= 0.40 * np.exp(-((lons - 1.0) / 2.5) ** 2 - ((lats - 52.0) / 2.2) ** 2)

    field = veg + macro
    # Convert to 0..1 with crisp woodland patchwork feel (smooth organic masses, not speckled grain)
    t = 1.0 / (1.0 + np.exp(-2.15 * (field + 0.14)))
    t = gaussian_filter(t, sigma=0.7)
    t = np.clip(t, 0.0, 1.0)

    c_lo = np.array(to_rgb(colors["land_lo"]))
    c_mid = np.array(to_rgb(colors["land_mid"]))
    c_hi = np.array(to_rgb(colors["land_hi"]))
    c_cream = np.array(to_rgb("#E5E5D6")) if not _is_recolor_mode() else np.array(to_rgb("#ECECE5"))
    c_deep = np.array(to_rgb("#6E8861")) if not _is_recolor_mode() else np.array(to_rgb("#7C8C78"))
    c_ocean = np.array(to_rgb(colors["ocean"]))

    cmap_land = LinearSegmentedColormap.from_list(
        "terrain_soft",
        [c_cream, c_lo, c_mid, c_hi, c_deep],
    )
    land_rgb = cmap_land(t)[..., :3]

    # Gentle coastal brightening along edges
    coast_blur = gaussian_filter(mask, sigma=1.0)
    edge = np.clip(1.0 - np.abs(coast_blur - 0.5) * 2.0, 0.0, 1.0)
    rgb = mask[..., None] * land_rgb + (1.0 - mask[..., None]) * c_ocean
    # Very subtle coastline halo
    rgb = np.clip(rgb * (1.0 - 0.06 * edge[..., None]), 0.0, 1.0)
    return rgb


def _generate_map_points(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    # Cluster 1 (blue circles): dense across France, Germany, Central Europe, Balkans, Baltics/Nordics
    c1_centers = [
        (-2.2, 47.6, 1.0, 0.5, 4),
        (1.0, 47.4, 1.5, 0.9, 9),
        (3.5, 45.2, 1.2, 1.3, 8),
        (7.2, 49.0, 2.0, 1.4, 18),
        (9.2, 51.4, 2.2, 1.2, 15),
        (13.5, 53.0, 1.4, 1.0, 16),
        (13.8, 49.8, 2.0, 1.3, 18),
        (16.8, 48.0, 2.2, 1.2, 14),
        (19.0, 46.8, 1.5, 1.1, 6),
        (23.5, 48.2, 2.5, 1.3, 10),
        (26.5, 48.5, 1.0, 0.8, 7),
        (24.8, 42.6, 1.1, 0.9, 7),
        (22.8, 53.8, 1.0, 0.8, 6),
        (15.2, 57.4, 1.4, 0.7, 3),
        (25.8, 59.5, 2.0, 1.0, 5),
        (30.8, 62.1, 0.6, 0.5, 2),
        (11.6, 44.4, 0.6, 0.4, 1),
    ]
    c1_pts = []
    for lon0, lat0, sx, sy, n in c1_centers:
        lons = rng.normal(lon0, sx, n)
        lats = rng.normal(lat0, sy, n)
        c1_pts.append(np.column_stack([lons, lats]))
    # Specific landmark points resembling reference
    c1_extra = np.array([
        [-2.8, 47.6], [-1.7, 47.5], [1.4, 49.9], [4.5, 51.9], [10.4, 53.8],
        [15.6, 52.3], [20.8, 52.4], [25.6, 57.2], [27.9, 60.6], [30.7, 62.2],
        [24.9, 41.6], [25.2, 41.7], [25.2, 43.2], [17.8, 45.5], [22.6, 46.7],
    ])
    c1_all = np.vstack(c1_pts + [c1_extra])

    # Cluster 2 (orange squares): sparser, wider north/west/east distribution
    c2_all = np.array([
        [-5.0, 36.9], [2.4, 42.7], [3.0, 48.3], [7.2, 48.3], [1.3, 52.6],
        [0.4, 51.4], [7.4, 51.0], [10.4, 52.2], [10.0, 59.9], [18.5, 59.3],
        [22.4, 60.5], [32.3, 62.0], [24.2, 57.0], [26.6, 55.8], [18.0, 50.2],
        [19.9, 49.2], [20.9, 48.5], [14.6, 48.7], [13.1, 49.7], [12.9, 51.4],
        [13.4, 53.5], [13.0, 54.0], [10.1, 56.8], [8.1, 50.3], [7.5, 49.8],
    ])

    # Both clusters (purple triangles)
    both_all = np.array([
        [4.2, 43.9], [3.7, 47.6], [5.8, 49.9], [6.4, 49.8], [7.3, 48.1],
        [7.7, 49.3], [8.1, 51.0], [9.1, 56.5], [13.4, 53.4], [13.7, 53.7],
        [13.7, 54.0], [14.1, 53.5], [13.9, 50.1], [15.9, 50.7], [16.5, 50.3],
        [16.8, 50.1], [17.4, 49.9], [23.3, 43.1], [61.9, 56.5],
    ])
    return c1_all, c2_all, both_all


def _draw_phylogenetic_sector(
    ax: plt.Axes,
    theta_start_deg: float,
    theta_end_deg: float,
    r_inner: float,
    r_outer: float,
    n_leaves: int,
    sector_color: str,
    line_color: str,
    rng: np.random.Generator,
    dense_sub_frac: float = 0.0,
    lw_base: float = 0.55,
    sub_weights: list[float] | None = None,
) -> None:
    """Draw a colored wedge sector populated with a recursive cladogram tree."""
    wedge = Wedge(
        (0.0, 0.0),
        r_outer,
        theta_start_deg,
        theta_end_deg,
        width=r_outer - r_inner,
        facecolor=sector_color,
        edgecolor="none",
        zorder=1,
    )
    ax.add_patch(wedge)

    # Outer rim crisp border
    rim_arc = Arc(
        (0.0, 0.0),
        2.0 * r_outer,
        2.0 * r_outer,
        angle=0.0,
        theta1=theta_start_deg,
        theta2=theta_end_deg,
        color=line_color,
        linewidth=0.55,
        zorder=3,
    )
    ax.add_patch(rim_arc)

    # Generate leaf angles with optional dense fan sub-sector
    if dense_sub_frac > 0.0:
        n_dense = int(n_leaves * 0.62)
        n_sparse = n_leaves - n_dense
        t_split = theta_start_deg + (theta_end_deg - theta_start_deg) * (1.0 - dense_sub_frac)
        th_sparse = np.linspace(theta_start_deg + 0.6, t_split - 0.5, n_sparse)
        th_dense = np.linspace(t_split, theta_end_deg - 0.4, n_dense)
        thetas = np.concatenate([th_sparse, th_dense])
    else:
        thetas = np.linspace(theta_start_deg + 1.0, theta_end_deg - 1.0, n_leaves)

    # Build a realistic hierarchical tree recursively via randomized balanced/unbalanced splits
    segments_r: list[tuple[float, float, float]] = []
    arcs: list[tuple[float, float, float]] = []

    def _build(idx0: int, idx1: int, depth: int, r_parent: float) -> float:
        count = idx1 - idx0
        if count <= 1:
            th = float(thetas[idx0])
            segments_r.append((th, r_parent, r_outer - 0.002))
            return th
        # Choose split point slightly unbalanced for authentic phylogeny look
        if count <= 4:
            split = idx0 + count // 2
        else:
            frac = float(np.clip(rng.beta(2.2, 2.2), 0.22, 0.78))
            split = idx0 + max(1, min(count - 1, int(round(count * frac))))
        # Branch length: deeper clades branch further out
        rem = r_outer - r_parent
        if count > n_leaves * 0.35:
            dr = rem * rng.uniform(0.14, 0.28)
        elif count > 18:
            dr = rem * rng.uniform(0.10, 0.24)
        elif count > 4:
            dr = rem * rng.uniform(0.16, 0.34)
        else:
            dr = rem * rng.uniform(0.28, 0.55)
        r_node = min(r_outer - 0.015, r_parent + max(0.014, dr))

        t1 = _build(idx0, split, depth + 1, r_node)
        t2 = _build(split, idx1, depth + 1, r_node)
        arcs.append((r_node, min(t1, t2), max(t1, t2)))
        t_mid = 0.5 * (t1 + t2)
        if depth > 0:
            segments_r.append((t_mid, r_parent, r_node))
        return t_mid

    # Partition top-level into sub-clades matching natural major branches
    if sub_weights is None:
        _build(0, n_leaves, 0, r_inner + 0.03)
    else:
        counts = np.maximum(2, np.round(np.array(sub_weights) / sum(sub_weights) * n_leaves).astype(int))
        counts[-1] += n_leaves - int(counts.sum())
        starts = np.concatenate([[0], np.cumsum(counts)])
        mids = []
        r_trunk = r_inner + 0.08
        for k in range(len(counts)):
            i0, i1 = int(starts[k]), int(starts[k + 1])
            if i1 - i0 <= 0:
                continue
            r_k = r_trunk + float(rng.uniform(0.02, 0.14))
            tm = _build(i0, i1, 1, r_k)
            segments_r.append((tm, r_inner, r_k))
            mids.append(tm)
        if len(mids) >= 2:
            arcs.append((r_inner + 0.002, min(mids), max(mids)))

    # Draw radial branches efficiently as NaN-separated polyline
    xs_all = []
    ys_all = []
    for th_deg, r0, r1 in segments_r:
        rad = np.radians(th_deg)
        c, s = np.cos(rad), np.sin(rad)
        xs_all.extend([r0 * c, r1 * c, np.nan])
        ys_all.extend([r0 * s, r1 * s, np.nan])
    # Draw circular connector arcs efficiently
    for r_val, ta, tb in arcs:
        if tb - ta < 0.02:
            continue
        n_seg = max(3, int((tb - ta) * 0.9))
        ang = np.radians(np.linspace(ta, tb, n_seg))
        xs_all.extend((r_val * np.cos(ang)).tolist() + [np.nan])
        ys_all.extend((r_val * np.sin(ang)).tolist() + [np.nan])

    ax.plot(xs_all, ys_all, color=line_color, linewidth=lw_base, solid_capstyle="butt", zorder=2)


def _generate_pca_data(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    # Cluster 1 (blue): elongated vertically, skewed PC1 matching KDE bumps at -1.75, -1.35, -1.05
    n1_a = 30
    n1_b = 62
    n1_c = 112
    pc1_a = rng.normal(-1.74, 0.14, n1_a)
    pc2_a = rng.normal(1.02, 0.30, n1_a)

    pc1_b = rng.normal(-1.35, 0.14, n1_b)
    pc2_b = rng.normal(0.68, 0.52, n1_b)

    pc1_c = rng.normal(-0.98, 0.17, n1_c)
    pc2_c = rng.normal(-0.75, 0.72, n1_c)

    # Extra tail extending down toward (-1.2, -1.8) and (-0.3, -1.2)
    pc1_d = rng.normal(-0.68, 0.26, 30)
    pc2_d = rng.uniform(-2.15, -0.80, 30)

    pc1_c1 = np.clip(np.concatenate([pc1_a, pc1_b, pc1_c, pc1_d]), -2.10, -0.05)
    pc2_c1 = np.clip(np.concatenate([pc2_a, pc2_b, pc2_c, pc2_d]), -2.20, 1.78)
    # Remove any accidental overlap into upper-right quadrant beyond slight touch
    keep1 = pc1_c1 <= -0.02
    pc1_c1 = pc1_c1[keep1]
    pc2_c1 = pc2_c1[keep1]

    # Add realistic slight tilt in top half of blue cloud
    top_mask = pc2_c1 > 0.2
    pc1_c1[top_mask] = np.clip(pc1_c1[top_mask] - 0.16 * (pc2_c1[top_mask] - 0.2), -2.06, -0.10)

    # Cluster 2 (orange): compact right cluster with twin peaks in PC1 around 2.0 and 2.55
    o1 = rng.normal(2.00, 0.14, 26)
    o2 = rng.normal(2.53, 0.10, 34)
    o3 = rng.uniform(0.76, 1.45, 5)
    pc1_c2 = np.concatenate([o1, o2, o3])
    pc2_c2 = np.concatenate([
        rng.normal(0.02, 0.22, 26),
        rng.normal(0.28, 0.22, 34),
        rng.normal(0.15, 0.20, 5),
    ])
    pc1_c2 = np.clip(pc1_c2, 0.72, 2.86)
    pc2_c2 = np.clip(pc2_c2, -0.60, 0.68)

    # 3 highlighted external reference samples inside black circle near (-0.50, -0.42)
    ref_pts = np.array([
        [-0.58, -0.36],
        [-0.45, -0.48],
        [-0.41, -0.46],
    ])
    return pc1_c1, pc2_c1, pc1_c2, pc2_c2, ref_pts


def main() -> None:
    rng = np.random.default_rng(20260847)
    colors = _resolve_colors()
    world = load_world_lonlat()

    # Exact aspect ratio matching reference image (1816 x 1921 -> AR = 0.9453)
    fig = plt.figure(figsize=(9.45, 10.0), facecolor="#FFFFFF")

    # Subtle invisible corner anchors to lock tight bbox aspect ratio to exact canvas ratio
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], color="#FFFFFF", alpha=0.01, linewidth=0.5)

    # ------------------------------------------------------------------
    # Panel a: European Terrain Map (top full width)
    # ------------------------------------------------------------------
    lon_min, lon_max = -11.5, 70.5
    lat_min, lat_max = 35.8, 63.3
    y_min, y_max = float(lat_to_merc(lat_min)), float(lat_to_merc(lat_max))

    ax_map = fig.add_axes([0.078, 0.528, 0.900, 0.448])
    terrain_rgb = _build_terrain_image(world, lon_min, lon_max, y_min, y_max, colors, rng)
    ax_map.imshow(
        terrain_rgb,
        extent=[lon_min, lon_max, y_min, y_max],
        origin="upper",
        aspect="auto",
        interpolation="bilinear",
        zorder=0,
    )

    # Faint thin administrative outlines over land
    for rings in world.values():
        for poly in rings:
            if (
                poly[:, 0].max() < lon_min - 2
                or poly[:, 0].min() > lon_max + 2
                or poly[:, 1].max() < lat_min - 2
                or poly[:, 1].min() > lat_max + 2
            ):
                continue
            ys_p = lat_to_merc(poly[:, 1])
            ax_map.plot(poly[:, 0], ys_p, color="#5C6654", linewidth=0.35, alpha=0.26, zorder=1)

    c1_map, c2_map, both_map = _generate_map_points(rng)
    ax_map.scatter(
        c1_map[:, 0],
        lat_to_merc(c1_map[:, 1]),
        s=58,
        c=colors["c1"],
        marker="o",
        edgecolors="#1B1E2E",
        linewidths=0.72,
        zorder=3,
    )
    ax_map.scatter(
        c2_map[:, 0],
        lat_to_merc(c2_map[:, 1]),
        s=52,
        c=colors["c2"],
        marker="s",
        edgecolors="#1B1E2E",
        linewidths=0.72,
        zorder=4,
    )
    ax_map.scatter(
        both_map[:, 0],
        lat_to_merc(both_map[:, 1]),
        s=88,
        c=colors["both"],
        marker="^",
        edgecolors="#1B1E2E",
        linewidths=0.75,
        zorder=5,
    )

    ax_map.set_xlim(lon_min, lon_max)
    ax_map.set_ylim(y_min, y_max)
    ax_map.set_xticks([0, 20, 40, 60])
    ax_map.set_xticklabels(["0°", "20° E", "40° E", "60° E"], fontsize=10.5, color="#1A1D2B")
    yt_lats = [40, 45, 50, 55, 60]
    ax_map.set_yticks([lat_to_merc(v) for v in yt_lats])
    ax_map.set_yticklabels([f"{v}° N" for v in yt_lats], fontsize=10.5, color="#1A1D2B")
    ax_map.tick_params(axis="both", length=4.5, width=0.8, color="#23273F", pad=5)
    ax_map.set_xlabel("经度", fontsize=11.5, color="#1A1D2B", labelpad=8)
    ax_map.set_ylabel("纬度", fontsize=11.5, color="#1A1D2B", labelpad=8)
    for sp in ax_map.spines.values():
        sp.set_visible(False)

    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["c1"],
               markeredgecolor="#1B1E2E", markeredgewidth=0.7, markersize=7.8, label="簇群 C-1"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=colors["c2"],
               markeredgecolor="#1B1E2E", markeredgewidth=0.7, markersize=7.3, label="簇群 C-2"),
        Line2D([0], [0], marker="^", color="none", markerfacecolor=colors["both"],
               markeredgecolor="#1B1E2E", markeredgewidth=0.7, markersize=8.5, label="双簇共存"),
    ]
    leg = ax_map.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.014, 0.985),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#C8CCD4",
        framealpha=0.94,
        borderpad=0.6,
        handletextpad=0.55,
        labelspacing=0.45,
        fontsize=10.5,
    )
    leg.get_frame().set_linewidth(0.6)

    # Panel label a
    fig.text(0.012, 0.982, "a", fontsize=15.5, fontweight="bold", color="#111111", va="top", ha="left")

    # ------------------------------------------------------------------
    # Panel b: Circular Phylogenetic Tree (bottom-left)
    # ------------------------------------------------------------------
    ax_tree = fig.add_axes([0.008, 0.032, 0.422, 0.415])
    ax_tree.set_aspect("equal")
    ax_tree.set_xlim(-1.08, 1.08)
    ax_tree.set_ylim(-1.08, 1.08)
    ax_tree.axis("off")

    r_inner = 0.145
    r_outer = 1.00

    # Blue clade: 72° CCW to 265° (dense dark outer fan near bottom-left ~205°-265°)
    _draw_phylogenetic_sector(
        ax_tree,
        theta_start_deg=72.0,
        theta_end_deg=265.0,
        r_inner=r_inner,
        r_outer=r_outer,
        n_leaves=460,
        sector_color=colors["c1"],
        line_color="#0E101A",
        rng=rng,
        dense_sub_frac=0.31,
        lw_base=0.48,
        sub_weights=[0.18, 0.14, 0.16, 0.52],
    )
    # Orange clade: 277° (-83°) CCW to 72°
    _draw_phylogenetic_sector(
        ax_tree,
        theta_start_deg=277.0,
        theta_end_deg=432.0,
        r_inner=r_inner,
        r_outer=r_outer,
        n_leaves=68,
        sector_color=colors["c2"],
        line_color="#1A1D2B",
        rng=rng,
        dense_sub_frac=0.0,
        lw_base=0.58,
        sub_weights=[0.28, 0.24, 0.26, 0.22],
    )

    # Extra crisp dark dense fan accent near bottom-left (205°–265°) matching reference
    th_fan = np.linspace(208.0, 264.5, 220)
    xf, yf = [], []
    for td in th_fan:
        rad = np.radians(td)
        r0 = float(rng.uniform(0.55, 0.78))
        xf.extend([r0 * np.cos(rad), 0.996 * np.cos(rad), np.nan])
        yf.extend([r0 * np.sin(rad), 0.996 * np.sin(rad), np.nan])
    ax_tree.plot(xf, yf, color="#0A0B12", linewidth=0.55, alpha=0.82, zorder=2.5)

    # Inner white circle + subtle central root line connecting both main clades
    ax_tree.add_patch(Circle((0.0, 0.0), r_inner - 0.002, facecolor="#FFFFFF", edgecolor="none", zorder=4))
    ax_tree.add_patch(Arc((0.0, 0.0), 0.165, 0.165, angle=0.0, theta1=18.0, theta2=235.0,
                          color="#1A1D2B", linewidth=0.65, zorder=5))
    ax_tree.plot([0.0, -0.052], [0.0, -0.058], color="#1A1D2B", linewidth=0.65, zorder=5)
    ax_tree.plot([-0.052, -0.095], [-0.058, -0.105], color="#1A1D2B", linewidth=0.65, zorder=5)
    ax_tree.plot([0.0, 0.068], [0.0, 0.048], color="#1A1D2B", linewidth=0.65, zorder=5)

    # Asterisk marking the dense outer fan
    th_star = np.radians(240.5)
    ax_tree.text(
        1.052 * np.cos(th_star),
        1.052 * np.sin(th_star),
        "*",
        fontsize=15.0,
        fontweight="bold",
        color="#111111",
        ha="center",
        va="center",
    )

    fig.text(0.012, 0.455, "b", fontsize=15.5, fontweight="bold", color="#111111", va="top", ha="left")

    # ------------------------------------------------------------------
    # Panel c: Marginal Density Plot (top) + PCA Scatter Plot (bottom)
    # ------------------------------------------------------------------
    pc1_c1, pc2_c1, pc1_c2, pc2_c2, ref_pts = _generate_pca_data(rng)

    ax_kde = fig.add_axes([0.492, 0.354, 0.486, 0.094])
    ax_pca = fig.add_axes([0.492, 0.052, 0.486, 0.242])

    xlim = (-3.0, 3.50)
    # KDE curves computed strictly on simulated PC1 points
    x1 = np.linspace(-2.10, -0.35, 240)
    kde1 = gaussian_kde(pc1_c1[pc1_c1 <= -0.35], bw_method=0.22)
    y1 = kde1(x1)
    y1 = y1 * (1.16 / y1.max())

    x2 = np.linspace(0.72, 2.68, 240)
    kde2 = gaussian_kde(pc1_c2, bw_method=0.20)
    y2 = kde2(x2)
    y2 = y2 * (1.22 / y2.max())

    ax_kde.fill_between(x1, 0.0, y1, color=colors["c1"], alpha=0.95, zorder=2)
    ax_kde.plot(x1, y1, color="#111111", linewidth=1.1, zorder=3)

    ax_kde.fill_between(x2, 0.0, y2, color=colors["c2"], alpha=0.95, zorder=2)
    ax_kde.plot(x2, y2, color="#111111", linewidth=1.1, zorder=3)

    # Vertical dotted boundary lines matching reference
    for xv, col in [(-2.10, colors["c1"]), (0.00, colors["c1"]), (0.72, colors["c2"]), (2.86, colors["c2"])]:
        ax_kde.axvline(xv, color=col, linestyle=(0, (1.4, 3.2)), linewidth=1.3, zorder=1)

    ax_kde.set_xlim(xlim)
    ax_kde.set_ylim(0.0, 1.38)
    ax_kde.set_xticks([-3, -2, -1, 0, 1, 2, 3])
    ax_kde.set_yticks([0.5, 1.0])
    ax_kde.set_xlabel("PC1 (16.76%)", fontsize=11.0, color="#1A1D2B", labelpad=5)
    ax_kde.set_ylabel("密度", fontsize=11.0, color="#1A1D2B", labelpad=7)
    ax_kde.tick_params(axis="both", labelsize=10.0, length=4.0, width=0.8, color="#23273F")
    ax_kde.spines["top"].set_visible(False)
    ax_kde.spines["right"].set_visible(False)
    ax_kde.spines["left"].set_linewidth(0.8)
    ax_kde.spines["bottom"].set_linewidth(0.8)

    # Bottom PCA scatter plot
    ax_pca.axhline(0.0, color="#111111", linewidth=0.85, zorder=1)
    ax_pca.axvline(0.0, color="#111111", linewidth=0.85, zorder=1)

    ax_pca.scatter(
        pc1_c1,
        pc2_c1,
        s=22,
        c=colors["c1"],
        alpha=0.88,
        edgecolors="none",
        zorder=2,
    )
    ax_pca.scatter(
        pc1_c2,
        pc2_c2,
        s=22,
        c=colors["c2"],
        alpha=0.88,
        edgecolors="none",
        zorder=2,
    )

    # Highlighted external reference samples + circle + callout
    ax_pca.scatter(
        ref_pts[:, 0],
        ref_pts[:, 1],
        s=22,
        c="#111111",
        edgecolors="none",
        zorder=4,
    )
    circ = Circle((-0.50, -0.43), radius=0.185, facecolor="none", edgecolor="#111111", linewidth=1.35, zorder=5)
    ax_pca.add_patch(circ)
    ax_pca.annotate(
        "外部参考样本",
        xy=(-0.34, -0.52),
        xytext=(0.18, -0.96),
        fontsize=10.5,
        color="#1A1D2B",
        va="center",
        ha="left",
        arrowprops=dict(arrowstyle="-", color="#111111", lw=1.15, shrinkA=2, shrinkB=0),
        zorder=6,
    )

    ax_pca.set_xlim(xlim)
    ax_pca.set_ylim(-2.35, 1.98)
    ax_pca.set_xticks([-3, -2, -1, 0, 1, 2, 3])
    ax_pca.set_yticks([-2, -1, 0, 1])
    ax_pca.set_xlabel("PC1 (16.76%)", fontsize=11.0, color="#1A1D2B", labelpad=5)
    ax_pca.set_ylabel("PC2 (5.95%)", fontsize=11.0, color="#1A1D2B", labelpad=6)
    ax_pca.tick_params(axis="both", labelsize=10.0, length=4.0, width=0.8, color="#23273F")
    ax_pca.spines["top"].set_visible(False)
    ax_pca.spines["right"].set_visible(False)
    ax_pca.spines["left"].set_linewidth(0.8)
    ax_pca.spines["bottom"].set_linewidth(0.8)

    fig.text(0.438, 0.455, "c", fontsize=15.5, fontweight="bold", color="#111111", va="top", ha="left")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
