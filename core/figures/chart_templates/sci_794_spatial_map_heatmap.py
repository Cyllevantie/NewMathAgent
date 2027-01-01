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

# Offline Natural Earth 110m land polygons (inlined for standalone execution)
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


# Simplified geometric cutouts for the five major inland lakes inside the zoomed window
_INLAND_LAKES = [
    # Lake Superior
    np.array([[-92.1, 46.8], [-91.2, 47.7], [-89.6, 48.0], [-88.3, 48.8], [-86.2, 48.5],
              [-84.7, 47.3], [-84.5, 46.5], [-85.9, 46.7], [-87.5, 46.6], [-88.9, 46.9],
              [-90.5, 46.8], [-92.1, 46.8]]),
    # Lake Michigan
    np.array([[-87.9, 45.7], [-87.2, 45.9], [-86.2, 45.8], [-85.5, 45.6], [-86.0, 44.3],
              [-86.4, 42.9], [-86.7, 41.7], [-87.5, 41.8], [-87.9, 43.0], [-87.6, 44.6],
              [-87.9, 45.7]]),
    # Lake Erie
    np.array([[-83.5, 41.7], [-82.8, 42.1], [-81.0, 42.7], [-78.8, 42.9], [-79.1, 42.3],
              [-80.6, 41.9], [-82.5, 41.4], [-83.5, 41.7]]),
    # Lake Ontario
    np.array([[-79.9, 43.3], [-79.4, 43.9], [-77.3, 44.1], [-76.1, 44.2], [-76.1, 43.5],
              [-77.8, 43.2], [-79.9, 43.3]]),
    # Lake Huron (full carve matching eastern shore)
    np.array([[-84.6, 46.1], [-83.4, 46.2], [-81.1, 46.0], [-79.7, 45.0], [-80.5, 44.3],
              [-81.8, 43.8], [-82.5, 42.9], [-83.0, 43.9], [-83.9, 43.6], [-83.5, 44.5],
              [-84.0, 45.4], [-84.6, 46.1]]),
]

# Simplified internal sub-region grid lines (unlabeled geometric boundaries)
_SUBREGION_LINES = [
    # Western & plains vertical/horizontal grid
    [(-124.2, 46.2), (-117.0, 46.0), (-116.9, 49.0)],
    [(-124.5, 42.0), (-117.0, 42.0), (-111.0, 42.0), (-104.0, 41.0), (-95.8, 40.6)],
    [(-117.0, 46.0), (-116.5, 44.2), (-117.0, 42.0)],
    [(-120.0, 42.0), (-120.0, 39.0), (-114.6, 35.0)],
    [(-114.1, 42.0), (-114.1, 37.0), (-114.6, 35.0), (-114.8, 32.7)],
    [(-116.0, 49.0), (-115.0, 45.6), (-113.0, 44.5), (-111.0, 44.5), (-111.0, 42.0)],
    [(-111.0, 49.0), (-111.0, 45.0), (-104.0, 45.0), (-104.0, 49.0)],
    [(-111.0, 45.0), (-104.0, 45.0), (-104.0, 43.0), (-96.4, 42.5)],
    [(-104.0, 43.0), (-104.0, 41.0), (-102.0, 41.0), (-102.0, 37.0), (-94.6, 37.0)],
    [(-109.0, 41.0), (-109.0, 37.0), (-109.0, 31.3)],
    [(-114.1, 37.0), (-109.0, 37.0), (-102.0, 37.0), (-103.0, 37.0)],
    [(-109.0, 37.0), (-103.0, 37.0), (-103.0, 32.0), (-106.6, 32.0)],
    [(-103.0, 36.5), (-100.0, 36.5), (-100.0, 34.5), (-94.4, 33.6)],
    [(-100.0, 36.5), (-94.6, 36.5), (-94.6, 33.0), (-94.0, 29.7)],
    # Central plains & Mississippi corridor
    [(-104.0, 45.9), (-96.6, 45.9), (-96.5, 43.5), (-96.4, 42.5)],
    [(-96.5, 49.0), (-96.6, 45.9), (-96.5, 43.5), (-91.2, 43.5)],
    [(-95.8, 40.6), (-91.4, 40.4), (-90.1, 38.6), (-89.1, 37.0), (-89.5, 35.0), (-91.0, 33.0), (-91.6, 31.0), (-89.8, 30.2)],
    [(-96.4, 42.5), (-95.8, 40.6), (-94.6, 39.1), (-94.6, 37.0)],
    [(-94.6, 36.5), (-90.3, 36.5), (-89.5, 35.0)],
    [(-94.0, 33.0), (-91.0, 33.0)],
    # Great Lakes & Midwest
    [(-92.1, 46.8), (-92.8, 45.0), (-91.2, 43.5)],
    [(-91.2, 43.5), (-90.6, 42.5), (-87.8, 42.5)],
    [(-87.5, 41.8), (-87.5, 38.0), (-89.1, 37.0)],
    [(-87.5, 41.8), (-84.8, 41.7), (-84.8, 39.1), (-86.0, 38.2), (-87.5, 38.0)],
    [(-84.8, 41.7), (-83.5, 41.7)],
    [(-84.8, 41.7), (-80.5, 41.9), (-80.5, 39.7), (-82.6, 38.5), (-84.8, 39.1)],
    # South & Southeast
    [(-89.5, 35.0), (-84.3, 35.0), (-83.5, 35.5), (-81.7, 36.6), (-89.1, 36.5)],
    [(-88.1, 35.0), (-88.5, 31.9), (-88.4, 30.3)],
    [(-85.1, 35.0), (-85.1, 32.8), (-84.9, 30.7), (-87.5, 31.0), (-88.5, 31.0)],
    [(-84.9, 30.7), (-82.2, 30.7), (-81.5, 30.7)],
    [(-83.5, 35.5), (-82.3, 34.9), (-80.9, 32.0)],
    [(-84.3, 35.0), (-80.5, 35.2), (-78.5, 33.9)],
    [(-81.7, 36.6), (-75.9, 36.5)],
    # Appalachia, Mid-Atlantic & Northeast
    [(-82.6, 38.5), (-81.7, 36.6)],
    [(-82.6, 38.5), (-80.5, 39.7), (-77.7, 39.3), (-79.5, 37.5), (-81.7, 36.6)],
    [(-80.5, 42.0), (-75.2, 42.0), (-74.7, 41.3), (-75.8, 39.7), (-80.5, 39.7)],
    [(-79.5, 39.7), (-75.7, 39.7), (-75.1, 38.4), (-76.0, 38.0), (-77.7, 39.3)],
    [(-75.2, 42.0), (-73.5, 42.0), (-73.5, 45.0), (-71.5, 45.0)],
    [(-74.7, 41.3), (-73.9, 40.9), (-74.0, 39.6), (-75.5, 39.5)],
    [(-73.5, 42.0), (-71.8, 42.0), (-71.8, 41.3)],
    [(-73.5, 42.0), (-70.9, 42.0), (-70.9, 42.9), (-72.5, 42.9)],
    [(-72.5, 42.9), (-71.5, 45.0), (-71.0, 44.5), (-70.7, 43.1)],
    [(-71.0, 44.5), (-69.2, 47.4), (-67.1, 45.2)],
    # Subtle context lines (keep clipped to land via low alpha)
    [(-110.0, 49.0), (-110.0, 50.0)],
    [(-101.5, 49.0), (-101.5, 50.0)],
    [(-95.1, 49.0), (-95.1, 50.0)],
]

# Simplified sub-region lines visible at global scale
_GLOBAL_SUB_LINES = [
    # Major continent interior grid hints matching reference
    [(-124.2, 42.0), (-104.0, 41.0), (-95.8, 40.6)],
    [(-111.0, 49.0), (-111.0, 42.0), (-104.0, 42.0), (-104.0, 49.0)],
    [(-102.0, 41.0), (-102.0, 37.0), (-94.6, 37.0)],
    [(-109.0, 41.0), (-109.0, 31.3)],
    [(-114.1, 42.0), (-114.1, 35.0)],
    [(-100.0, 36.5), (-100.0, 31.0)],
    [(-94.6, 37.0), (-94.6, 31.0)],
    [(-89.1, 37.0), (-84.3, 35.0), (-81.5, 30.7)],
    [(-110.0, 49.0), (-110.0, 60.0)],
    [(-102.0, 49.0), (-102.0, 60.0)],
    [(-95.1, 49.0), (-95.1, 60.0)],
    [(-120.0, 49.0), (-120.0, 60.0)],
    [(-141.0, 60.3), (-141.0, 69.6)],
    [(129.0, -15.0), (129.0, -32.0)],
    [(138.0, -16.5), (138.0, -26.0), (141.0, -26.0), (141.0, -38.0)],
    [(138.0, -26.0), (153.0, -28.0)],
    [(141.0, -34.0), (149.8, -37.5)],
    [(-60.0, -20.0), (-50.0, -20.0), (-42.0, -15.0)],
    [(-55.0, -10.0), (-45.0, -10.0)],
    [(-65.0, -12.0), (-55.0, -12.0)],
    [(-50.0, -5.0), (-42.0, -10.0)],
    [(98.0, 36.0), (108.0, 34.0), (118.0, 32.0)],
    [(105.0, 28.0), (115.0, 28.0), (120.0, 29.0)],
    [(110.0, 40.0), (118.0, 40.0), (124.0, 43.0)],
    [(90.0, 42.0), (102.0, 41.0), (106.0, 37.0)],
    [(102.0, 30.0), (106.0, 23.0)],
    [(114.0, 35.0), (114.0, 22.5)],
    [(74.0, 24.0), (80.0, 22.0), (86.0, 21.0)],
    [(76.0, 15.0), (80.0, 16.0)],
]


def _make_reference_cmap():
    custom_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if custom_cmap:
        return plt.get_cmap(custom_cmap)
    if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
        pal = get_palette("auto")
        return LinearSegmentedColormap.from_list("custom_interface_cmap", pal, N=256)
    stops = [
        (0.00, "#0D0887"),
        (0.14, "#3B049A"),
        (0.28, "#6A00A8"),
        (0.42, "#9714A0"),
        (0.56, "#BE3885"),
        (0.70, "#DC5D67"),
        (0.82, "#F2844B"),
        (0.92, "#FDB32F"),
        (1.00, "#F5F424"),
    ]
    return LinearSegmentedColormap.from_list("ref_plasma", stops, N=256)


def _rasterize_land(
    world: dict[str, list[np.ndarray]],
    lon_lim: tuple[float, float],
    lat_lim: tuple[float, float],
    width: int,
    height: int,
    carve_lakes: bool = False,
) -> np.ndarray:
    lon0, lon1 = lon_lim
    lat0, lat1 = lat_lim
    img = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(img)

    def to_px(coords: np.ndarray) -> list[tuple[float, float]]:
        xs = (coords[:, 0] - lon0) / (lon1 - lon0) * (width - 1)
        ys = (lat1 - coords[:, 1]) / (lat1 - lat0) * (height - 1)
        return list(zip(xs.tolist(), ys.tolist()))

    for code, polys in world.items():
        if code == "ATA":
            continue
        for poly in polys:
            if poly[:, 0].max() < lon0 - 1 or poly[:, 0].min() > lon1 + 1:
                continue
            if poly[:, 1].max() < lat0 - 1 or poly[:, 1].min() > lat1 + 1:
                continue
            pts = to_px(poly)
            if len(pts) >= 3:
                draw.polygon(pts, fill=255)

    if carve_lakes:
        for lake in _INLAND_LAKES:
            draw.polygon(to_px(lake), fill=0)

    return np.asarray(img, dtype=np.uint8) > 127


def _add_gaussians(
    field: np.ndarray,
    lons: np.ndarray,
    lats: np.ndarray,
    centers: list[tuple[float, float, float, float, float]],
) -> None:
    """centers: (lon, lat, sigma_lon, sigma_lat, amplitude)"""
    for cx, cy, sx, sy, amp in centers:
        dx = (lons - cx) / sx
        dy = (lats - cy) / sy
        field += amp * np.exp(-0.5 * (dx * dx + dy * dy))


def _build_global_field(lons_1d: np.ndarray, lats_1d: np.ndarray, mask: np.ndarray) -> np.ndarray:
    rng = np.random.default_rng(794)
    lon, lat = np.meshgrid(lons_1d, lats_1d)
    f = np.zeros_like(lon, dtype=np.float64)

    hotspots = [
        # Eastern North America
        (-77.5, 39.2, 5.5, 4.2, 38.0),
        (-82.5, 35.8, 5.5, 4.0, 30.0),
        (-73.0, 41.8, 4.2, 3.0, 35.0),
        (-86.5, 42.2, 5.2, 3.2, 21.0),
        (-95.5, 31.8, 4.0, 3.2, 18.0),
        (-82.0, 28.0, 2.5, 3.0, 20.0),
        (-121.0, 36.5, 2.5, 4.5, 19.0),
        (-105.0, 39.5, 2.8, 2.8, 11.0),
        (-112.0, 41.0, 4.0, 3.8, 8.0),
        # Europe & western Eurasia
        (-1.2, 52.6, 3.8, 2.8, 38.0),
        (2.8, 48.8, 5.8, 4.0, 36.0),
        (9.5, 50.2, 6.5, 4.2, 34.0),
        (13.0, 44.0, 4.5, 3.5, 28.0),
        (-3.5, 40.5, 5.0, 3.5, 20.0),
        (20.0, 50.8, 6.0, 4.0, 28.0),
        (28.0, 48.0, 6.5, 4.2, 18.0),
        (37.0, 55.2, 6.0, 4.0, 14.0),
        (15.0, 59.0, 5.0, 3.2, 15.0),
        (30.0, 40.0, 6.0, 3.5, 15.0),
        (60.0, 51.0, 16.0, 6.5, 7.0),
        (85.0, 52.0, 18.0, 5.5, 6.0),
        # East Asia
        (117.5, 35.5, 6.8, 5.8, 28.0),
        (113.5, 24.5, 5.5, 4.2, 24.0),
        (120.5, 31.2, 4.5, 3.8, 30.0),
        (127.5, 36.8, 2.8, 3.2, 26.0),
        (138.0, 36.0, 3.5, 3.5, 34.0),
        (106.0, 30.0, 6.0, 4.5, 16.0),
        (124.0, 43.0, 5.5, 4.0, 13.0),
        # South & Southeast Asia
        (77.5, 27.0, 6.5, 4.5, 17.0),
        (76.5, 15.0, 4.5, 5.0, 20.0),
        (88.0, 23.5, 4.8, 3.8, 19.0),
        (105.0, 15.5, 5.0, 5.5, 16.0),
        (110.0, -7.2, 5.5, 1.8, 34.0),
        (121.0, 14.5, 2.8, 4.2, 20.0),
        (101.5, 3.5, 3.0, 4.0, 16.0),
        # Africa
        (36.8, -0.5, 4.2, 4.2, 28.0),
        (38.5, 8.5, 4.2, 3.5, 15.0),
        (28.5, -26.5, 5.0, 4.5, 23.0),
        (23.0, -32.5, 4.5, 2.5, 14.0),
        (4.5, 7.5, 6.0, 3.5, 15.0),
        (25.0, -10.0, 8.0, 6.0, 9.0),
        (2.0, 35.5, 6.5, 2.0, 13.0),
        (31.2, 30.0, 2.5, 2.5, 13.0),
        # South America
        (-46.5, -22.5, 5.5, 4.5, 22.0),
        (-40.5, -11.5, 4.8, 5.5, 17.0),
        (-52.5, -29.0, 5.2, 4.5, 18.0),
        (-60.0, -34.0, 5.0, 4.0, 15.0),
        (-74.5, 4.5, 4.5, 5.0, 14.0),
        (-71.0, -33.5, 2.5, 4.5, 16.0),
        (-66.0, -16.0, 5.5, 6.5, 11.0),
        # Australia & Oceania
        (150.5, -33.5, 3.5, 4.2, 19.0),
        (145.5, -37.2, 3.0, 2.2, 16.0),
        (116.5, -32.2, 2.5, 2.5, 14.0),
        (174.5, -38.5, 2.5, 3.5, 18.0),
        # Central America & Caribbean
        (-99.5, 19.5, 5.0, 3.2, 18.0),
        (-79.0, 21.5, 4.5, 2.0, 16.0),
    ]
    _add_gaussians(f, lon, lat, hotspots)

    # Multi-scale cellular/filamentary texture for authentic 1-km raster feel
    n1 = gaussian_filter(rng.standard_normal(lon.shape), sigma=1.1)
    n2 = gaussian_filter(rng.standard_normal(lon.shape), sigma=2.8)
    n3 = gaussian_filter(rng.standard_normal(lon.shape), sigma=0.55)
    n1 = (n1 - n1.mean()) / (n1.std() + 1e-9)
    n2 = (n2 - n2.mean()) / (n2.std() + 1e-9)
    n3 = (n3 - n3.mean()) / (n3.std() + 1e-9)

    mod = np.clip(1.0 + 0.36 * n2 + 0.30 * n1 + 0.18 * n3, 0.22, 1.95)
    specks = np.power(np.clip(rng.uniform(0.0, 1.0, size=lon.shape), 0.0, 1.0), 16.0)
    specks = gaussian_filter(specks, sigma=0.65) * 4.5

    # Faint background variation on dry/high-lat regions
    bg = np.clip(1.6 + 1.4 * n2 + 0.8 * n1, 0.2, 5.2)
    vals = bg + f * mod + specks * np.clip(f / 18.0, 0.15, 2.2)

    # Subtle coastal uplift for SE/E Asia and Europe
    vals = np.clip(vals, 0.0, 80.0)
    vals = np.where(mask, vals, np.nan)
    return vals


def _build_regional_field(lons_1d: np.ndarray, lats_1d: np.ndarray, mask: np.ndarray) -> np.ndarray:
    rng = np.random.default_rng(20794)
    lon, lat = np.meshgrid(lons_1d, lats_1d)
    f = np.zeros_like(lon, dtype=np.float64)

    # Major regional hotspot clusters (east coast, Appalachia, Great Lakes, Gulf/SE, West coast)
    clusters = [
        # Northeast & Mid-Atlantic corridor
        (-71.5, 42.3, 2.0, 1.4, 58.0),
        (-73.9, 40.9, 1.9, 1.5, 62.0),
        (-75.6, 40.0, 2.1, 1.5, 58.0),
        (-77.2, 38.9, 2.0, 1.6, 56.0),
        (-79.8, 40.5, 2.2, 1.6, 54.0),
        (-74.8, 43.2, 2.4, 1.3, 26.0),
        (-70.2, 43.8, 1.4, 1.2, 30.0),
        (-67.8, 46.2, 1.8, 1.4, 8.0),
        # Appalachians, Piedmont & Southeast
        (-81.2, 35.6, 2.3, 1.9, 64.0),
        (-78.8, 35.9, 2.1, 1.6, 54.0),
        (-84.2, 34.0, 2.2, 1.8, 60.0),
        (-86.5, 33.4, 1.9, 1.7, 50.0),
        (-82.5, 32.8, 2.2, 1.8, 42.0),
        (-84.5, 36.2, 2.6, 1.7, 50.0),
        (-81.5, 37.8, 2.0, 1.6, 48.0),
        (-87.0, 36.2, 2.1, 1.5, 44.0),
        (-90.0, 35.0, 1.8, 1.6, 30.0),
        (-89.8, 30.8, 2.2, 1.3, 30.0),
        (-92.2, 34.7, 1.8, 1.5, 30.0),
        # Peninsula
        (-81.6, 28.4, 1.2, 1.9, 44.0),
        (-80.3, 26.2, 0.8, 1.4, 34.0),
        (-81.8, 30.2, 1.2, 1.0, 36.0),
        (-82.5, 27.6, 0.9, 1.1, 38.0),
        # Great Lakes rim
        (-83.6, 42.8, 1.6, 1.2, 52.0),
        (-85.6, 43.2, 1.5, 1.3, 46.0),
        (-87.9, 42.5, 1.4, 1.6, 50.0),
        (-89.2, 43.8, 1.8, 1.5, 38.0),
        (-93.2, 45.0, 1.5, 1.3, 46.0),
        (-86.2, 39.8, 2.0, 1.6, 36.0),
        (-83.2, 39.9, 2.0, 1.5, 44.0),
        (-81.6, 41.3, 1.6, 1.1, 50.0),
        (-90.3, 38.6, 1.8, 1.4, 36.0),
        (-94.6, 39.0, 1.3, 1.2, 24.0),
        (-78.5, 43.0, 2.4, 1.0, 34.0),
        # Southern plains triangle
        (-97.0, 32.8, 1.7, 1.3, 42.0),
        (-95.4, 29.8, 1.5, 1.1, 40.0),
        (-98.2, 30.0, 1.6, 1.3, 34.0),
        (-97.5, 35.4, 1.4, 1.2, 26.0),
        (-96.0, 36.0, 1.3, 1.1, 26.0),
        (-94.2, 36.2, 1.5, 1.1, 30.0),
        # Mountain & interior nodes
        (-105.1, 39.7, 1.1, 1.8, 28.0),
        (-111.9, 40.8, 0.9, 1.5, 22.0),
        (-112.1, 33.4, 1.1, 0.9, 20.0),
        (-106.5, 35.1, 0.9, 1.1, 15.0),
        (-116.2, 43.6, 0.8, 0.8, 14.0),
        (-114.2, 46.8, 1.0, 1.2, 16.0),
        (-117.4, 47.7, 1.0, 0.9, 20.0),
        # Pacific coastal strip
        (-122.4, 47.5, 1.1, 1.8, 42.0),
        (-122.7, 45.4, 1.1, 1.6, 36.0),
        (-122.2, 41.2, 1.2, 2.0, 26.0),
        (-121.8, 38.2, 1.4, 1.9, 42.0),
        (-119.5, 36.2, 1.5, 1.6, 28.0),
        (-118.2, 34.1, 1.6, 1.1, 46.0),
        (-117.1, 32.8, 1.0, 0.9, 36.0),
        # Eastern dry-wet transition fade (gentle tail)
        (-89.0, 39.0, 7.5, 6.5, 14.0),
        (-82.5, 36.5, 6.5, 6.0, 18.0),
        (-77.0, 41.0, 5.0, 4.5, 18.0),
        # Southern border context
        (-100.3, 25.7, 1.1, 0.9, 18.0),
        (-103.5, 24.2, 1.6, 1.4, 14.0),
        (-109.5, 25.8, 1.3, 1.5, 10.0),
        (-116.5, 31.8, 1.2, 1.0, 16.0),
    ]
    _add_gaussians(f, lon, lat, clusters)

    # Sharp longitudinal transition near -97 deg matching observed eastern density contrast
    east_weight = 1.0 / (1.0 + np.exp(-(lon + 95.5) / 3.8))

    # Multi-scale isotropic + filamentary texture
    n_coarse = gaussian_filter(rng.standard_normal(lon.shape), sigma=4.0)
    n_med = gaussian_filter(rng.standard_normal(lon.shape), sigma=1.7)
    n_fine = gaussian_filter(rng.standard_normal(lon.shape), sigma=0.7)
    n_ridge = gaussian_filter(rng.standard_normal(lon.shape), sigma=(1.2, 2.5))
    for arr in (n_coarse, n_med, n_fine, n_ridge):
        arr -= arr.mean()
        arr /= (arr.std() + 1e-9)

    # Filamentary web (stronger in eastern half) — balanced coral/magenta/amber mosaic
    web = np.exp(-np.abs(n_ridge) * 1.45)
    web = gaussian_filter(web, sigma=0.6)
    texture = np.clip(0.46 + 0.34 * n_coarse + 0.34 * n_med + 0.24 * n_fine, 0.08, 1.80)
    vals = (f * 0.80) * texture + 12.5 * east_weight * np.clip(web - 0.38, 0.0, 1.0) * (0.45 + 0.55 * (f > 6.0))

    # Scattered sharp bright hotspot nuclei (like dense towns/ridge corridors)
    nuclei = rng.uniform(0.0, 1.0, size=lon.shape)
    nuc_hot = np.where(nuclei > 0.9905, (nuclei - 0.9905) / 0.0095, 0.0)
    nuc_hot = gaussian_filter(nuc_hot, sigma=0.88) * 62.0
    nuc_prob = np.clip((f / 34.0) + 0.24 * east_weight, 0.03, 1.35)
    vals += nuc_hot * nuc_prob

    # Subtle lower-end specks in western basins/mountains
    west_speck = np.where(rng.uniform(0.0, 1.0, size=lon.shape) > 0.9955, 1.0, 0.0)
    west_speck = gaussian_filter(west_speck, sigma=0.75) * 36.0
    vals += west_speck * (1.0 - east_weight)

    # Quiet dark indigo baseline inside low-density zones
    baseline = np.clip(1.0 + 1.2 * n_coarse + 0.6 * n_med, 0.0, 4.5)
    vals = vals + baseline
    vals = np.clip(vals, 0.0, 80.0)
    vals = np.where(mask, vals, np.nan)
    return vals


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    world = load_world_lonlat()
    cmap = _make_reference_cmap()
    cmap = cmap.copy()
    cmap.set_bad(color="#FFFFFF")

    # Rasterize global and regional masks
    g_lon_lim, g_lat_lim = (-180.0, 180.0), (-60.0, 80.0)
    g_w, g_h = 900, 390
    g_mask = _rasterize_land(world, g_lon_lim, g_lat_lim, g_w, g_h, carve_lakes=False)
    g_lons = np.linspace(g_lon_lim[0], g_lon_lim[1], g_w)
    g_lats = np.linspace(g_lat_lim[1], g_lat_lim[0], g_h)
    g_field = _build_global_field(g_lons, g_lats, g_mask)

    r_lon_lim, r_lat_lim = (-128.5, -65.0), (23.0, 50.0)
    r_w, r_h = 880, 420
    r_mask = _rasterize_land(world, r_lon_lim, r_lat_lim, r_w, r_h, carve_lakes=True)
    r_lons = np.linspace(r_lon_lim[0], r_lon_lim[1], r_w)
    r_lats = np.linspace(r_lat_lim[1], r_lat_lim[0], r_h)
    r_field = _build_regional_field(r_lons, r_lats, r_mask)

    # Exact aspect ratio matching reference image (326 x 442, AR = 0.7376)
    fig = plt.figure(figsize=(4.40, 5.96), facecolor="#FFFFFF")

    # Subtle invisible corner anchors to lock exact AR under bbox_inches='tight'
    fig.text(0.004, 0.004, ".", color="#FEFEFE", fontsize=1)
    fig.text(0.996, 0.996, ".", color="#FEFEFE", fontsize=1)

    ax1 = fig.add_axes([0.180, 0.560, 0.625, 0.320])
    cax1 = fig.add_axes([0.822, 0.560, 0.035, 0.320])

    ax2 = fig.add_axes([0.180, 0.142, 0.625, 0.320])
    cax2 = fig.add_axes([0.822, 0.142, 0.035, 0.320])

    # --- Top Panel: Global Map ---
    im1 = ax1.imshow(
        g_field,
        extent=[g_lon_lim[0], g_lon_lim[1], g_lat_lim[0], g_lat_lim[1]],
        origin="upper",
        cmap=cmap,
        vmin=0.0,
        vmax=80.0,
        aspect="auto",
        interpolation="bilinear",
        zorder=1,
    )
    for code, polys in world.items():
        if code == "ATA":
            continue
        for poly in polys:
            if poly[:, 1].max() < -60.0:
                continue
            ax1.plot(poly[:, 0], poly[:, 1], color="#E5E4F0", linewidth=0.34, alpha=0.88, zorder=2)
    for seg in _GLOBAL_SUB_LINES:
        arr = np.asarray(seg, dtype=np.float64)
        ax1.plot(arr[:, 0], arr[:, 1], color="#E2E1EE", linewidth=0.28, alpha=0.68, zorder=2)

    ax1.set_xlim(g_lon_lim)
    ax1.set_ylim(g_lat_lim)
    ax1.set_xticks([-150, -100, -50, 0, 50, 100, 150])
    ax1.set_yticks([-60, -40, -20, 0, 20, 40, 60, 80])
    ax1.tick_params(axis="both", which="major", labelsize=8.0, length=2.4, width=0.55, color="#444444", pad=2.5)
    for sp in ax1.spines.values():
        sp.set_color("#555555")
        sp.set_linewidth(0.55)
    ax1.set_title("C 交界带占比 (%)", fontsize=9.8, fontweight="bold", color="#111111", pad=5.5)

    cb1 = fig.colorbar(im1, cax=cax1, orientation="vertical")
    cb1.set_ticks([0, 10, 20, 30, 40, 50, 60, 70, 80])
    cb1.ax.tick_params(labelsize=7.4, length=1.8, width=0.5, color="#444444", pad=2.0)
    cb1.outline.set_edgecolor("#666666")
    cb1.outline.set_linewidth(0.5)

    # --- Bottom Panel: Regional Zoom Map ---
    im2 = ax2.imshow(
        r_field,
        extent=[r_lon_lim[0], r_lon_lim[1], r_lat_lim[0], r_lat_lim[1]],
        origin="upper",
        cmap=cmap,
        vmin=0.0,
        vmax=80.0,
        aspect="auto",
        interpolation="bilinear",
        zorder=1,
    )
    for code, polys in world.items():
        if code == "ATA":
            continue
        for poly in polys:
            if poly[:, 0].max() < r_lon_lim[0] - 1 or poly[:, 0].min() > r_lon_lim[1] + 1:
                continue
            if poly[:, 1].max() < r_lat_lim[0] - 1 or poly[:, 1].min() > r_lat_lim[1] + 1:
                continue
            ax2.plot(poly[:, 0], poly[:, 1], color="#E5E4F0", linewidth=0.55, alpha=0.88, zorder=2)
    for seg in _SUBREGION_LINES:
        arr = np.asarray(seg, dtype=np.float64)
        ax2.plot(arr[:, 0], arr[:, 1], color="#DCDCE8", linewidth=0.38, alpha=0.72, zorder=2)
    for lake in _INLAND_LAKES:
        ax2.plot(lake[:, 0], lake[:, 1], color="#E5E4F0", linewidth=0.28, alpha=0.55, zorder=2)

    ax2.set_xlim(r_lon_lim)
    ax2.set_ylim(r_lat_lim)
    ax2.set_xticks([-120, -110, -100, -90, -80, -70])
    ax2.set_yticks([25, 30, 35, 40, 45, 50])
    ax2.tick_params(axis="both", which="major", labelsize=8.0, length=2.4, width=0.55, color="#444444", pad=2.5)
    for sp in ax2.spines.values():
        sp.set_color("#555555")
        sp.set_linewidth(0.55)
    ax2.set_title("F 交界带占比 (%)", fontsize=9.8, fontweight="bold", color="#111111", pad=5.5)
    ax2.set_xlabel("经度 (°)", fontsize=8.8, color="#222222", labelpad=4.0)

    cb2 = fig.colorbar(im2, cax=cax2, orientation="vertical")
    cb2.set_ticks([0, 10, 20, 30, 40, 50, 60, 70, 80])
    cb2.ax.tick_params(labelsize=7.4, length=1.8, width=0.5, color="#444444", pad=2.0)
    cb2.outline.set_edgecolor("#666666")
    cb2.outline.set_linewidth(0.5)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
