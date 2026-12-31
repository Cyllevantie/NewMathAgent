# -*- coding: utf-8 -*-
import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.patches import ConnectionPatch, Polygon, Rectangle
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

# Inlined offline 110m world coastline polygons (0.2 deg quantized, standalone)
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


def _hex_lum(hex_color: str) -> float:
    r, g, b = mcolors.to_rgb(hex_color)
    return 0.299 * r + 0.587 * g + 0.114 * b


def _resolve_recolor() -> tuple[bool, list[str] | None, object | None]:
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        sampled = [mcolors.to_hex(cmap(t)) for t in np.linspace(0.08, 0.92, 12)]
        return True, sampled, cmap
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * ((8 // max(len(pal), 1)) + 1))[:8]
        return True, pal, None
    return False, None, None


def _recolor_list(orig_colors: list[str], is_recolor: bool, pal: list[str] | None, cmap: object | None) -> list[str]:
    if not is_recolor:
        return orig_colors
    n = len(orig_colors)
    if cmap is not None:
        return [mcolors.to_hex(cmap(t)) for t in np.linspace(0.06, 0.94, n)]
    assert pal is not None
    out = []
    m = len(pal)
    for i in range(n):
        base = mcolors.to_rgb(pal[i % m])
        # Subtle tonal shift across cycles so 34 groups remain distinct
        shift = 0.08 * ((i // m) - 1.5)
        rgb = tuple(np.clip(c + shift, 0.0, 1.0) for c in base)
        out.append(mcolors.to_hex(rgb))
    return out


def _draw_world_base(ax: plt.Axes, world: dict[str, list[np.ndarray]], land_fc: str, edge_c: str, lw: float = 0.45) -> None:
    for polys in world.values():
        for coords in polys:
            poly = Polygon(
                coords,
                closed=True,
                facecolor=land_fc,
                edgecolor=edge_c,
                linewidth=lw,
                zorder=2,
            )
            ax.add_patch(poly)


def main() -> None:
    rng = np.random.default_rng(20260827)
    is_recolor, active_pal, active_cmap = _resolve_recolor()

    # Exact reference palette mapped across 34 generic sample groups
    # Fields: (code, region, mode, marker, lon, lat, color, label_cn)
    # mode: "A" (triangle-down v), "B" (circle o), "C" (square s)
    group_specs = [
        # --- Region 1 (14 groups: 6 A-type, 8 B-type) ---
        ("A01", 1, "A", "v", 78.3, 9.6, "#F1884E", "样本组 A01"),
        ("A02", 1, "A", "v", 120.4, 15.1, "#F43B3E", "样本组 A02"),
        ("A03", 1, "A", "v", 121.9, 17.8, "#943A3A", "样本组 A03"),
        ("A04", 1, "A", "v", 122.4, 11.1, "#8A3C3B", "样本组 A04"),
        ("A05", 1, "A", "v", 139.6, -5.2, "#EE7C3E", "样本组 A05"),
        ("A06", 1, "A", "v", 125.6, 9.3, "#F258B5", "样本组 A06"),
        ("A07", 1, "B", "o", 121.2, 24.3, "#EE3AE0", "样本组 A07"),
        ("A08", 1, "B", "o", 125.1, 7.6, "#FA7EA8", "样本组 A08"),
        ("A09", 1, "B", "o", 99.6, -1.8, "#ED66A8", "样本组 A09"),
        ("A10", 1, "B", "o", 120.8, 22.3, "#D95EC1", "样本组 A10"),
        ("A11", 1, "B", "o", 123.8, 10.3, "#F59C74", "样本组 A11"),
        ("A12", 1, "B", "o", 120.3, -8.5, "#A35249", "样本组 A12"),
        ("A13", 1, "B", "o", 80.5, 7.4, "#946148", "样本组 A13"),
        ("A14", 1, "B", "o", 119.9, -9.8, "#C96D88", "样本组 A14"),
        # --- Region 2 (5 groups: all B-type) ---
        ("B01", 2, "B", "o", 144.2, -5.7, "#806FEB", "样本组 B01"),
        ("B02", 2, "B", "o", 161.2, -10.8, "#5255D8", "样本组 B02"),
        ("B03", 2, "B", "o", 165.8, -10.6, "#3944A5", "样本组 B03"),
        ("B04", 2, "B", "o", 160.1, -8.6, "#4D76B2", "样本组 B04"),
        ("B05", 2, "B", "o", 167.9, -16.4, "#B5DCF0", "样本组 B05"),
        # --- Region 3 (15 groups: 4 A-type, 9 B-type, 2 C-type) ---
        ("C01", 3, "A", "v", 13.4, 2.3, "#65874F", "样本组 C01"),
        ("C02", 3, "A", "v", 35.6, 6.9, "#2B6A42", "样本组 C02"),
        ("C03", 3, "A", "v", 20.8, -26.8, "#39A69E", "样本组 C03"),
        ("C04", 3, "A", "v", 20.2, -1.5, "#19E61E", "样本组 C04"),
        ("C05", 3, "B", "o", 35.5, 7.1, "#72C8C2", "样本组 C05"),
        ("C06", 3, "B", "o", 11.6, 1.3, "#89CF41", "样本组 C06"),
        ("C07", 3, "B", "o", 10.3, -0.7, "#72A06A", "样本组 C07"),
        ("C08", 3, "B", "o", 29.9, -1.2, "#9CE278", "样本组 C08"),
        ("C09", 3, "B", "o", 13.8, 0.9, "#9ED99C", "样本组 C09"),
        ("C10", 3, "B", "o", 13.2, -1.3, "#78CA58", "样本组 C10"),
        ("C11", 3, "B", "o", 35.4, 7.3, "#93B07C", "样本组 C11"),
        ("C12", 3, "B", "o", 14.1, -2.5, "#52CCA0", "样本组 C12"),
        ("C13", 3, "B", "o", 10.9, -1.8, "#9B956B", "样本组 C13"),
        ("C14", 3, "C", "s", 13.8, -18.2, "#A8D98C", "样本组 C14"),
        ("C15", 3, "C", "s", 17.3, -24.4, "#8ACCB7", "样本组 C15"),
    ]

    orig_group_colors = [g[6] for g in group_specs]
    new_group_colors = _recolor_list(orig_group_colors, is_recolor, active_pal, active_cmap)
    gcolor = {g[0]: c for g, c in zip(group_specs, new_group_colors)}
    ginfo = {g[0]: g for g in group_specs}

    # Component colors for Panel d admixture plots
    orig_k1 = ["#7D4632", "#F7343A", "#DC6FCF"]  # Region 1 (K=3)
    orig_k2 = ["#806FEB", "#A8D9EE"]              # Region 2 (K=2)
    orig_k3 = ["#8D7C52", "#1A761D", "#33A8A1", "#18E920"]  # Region 3 (K=4)

    if is_recolor:
        if active_cmap is not None:
            k1_cols = [mcolors.to_hex(active_cmap(t)) for t in (0.15, 0.52, 0.86)]
            k2_cols = [mcolors.to_hex(active_cmap(t)) for t in (0.28, 0.78)]
            k3_cols = [mcolors.to_hex(active_cmap(t)) for t in (0.12, 0.38, 0.65, 0.90)]
            pill_cols = {
                "R2": mcolors.to_hex(active_cmap(0.22)),
                "R1S": mcolors.to_hex(active_cmap(0.75)),
                "R1SE": mcolors.to_hex(active_cmap(0.58)),
                "R1E": mcolors.to_hex(active_cmap(0.45)),
                "R3E": mcolors.to_hex(active_cmap(0.18)),
                "R3EC": mcolors.to_hex(active_cmap(0.35)),
                "R3WC": mcolors.to_hex(active_cmap(0.68)),
                "R3S": mcolors.to_hex(active_cmap(0.88)),
            }
            land_fc = mcolors.to_hex(active_cmap(0.08))
            land_fc = mcolors.to_hex([0.84 + 0.16 * c for c in mcolors.to_rgb(land_fc)])
            inset_pal = [mcolors.to_hex(active_cmap(t)) for t in np.linspace(0.12, 0.90, 9)]
        else:
            assert active_pal is not None
            k1_cols = [active_pal[0], active_pal[1], active_pal[2]]
            k2_cols = [active_pal[3], active_pal[4]]
            k3_cols = [active_pal[5 % len(active_pal)], active_pal[6 % len(active_pal)], active_pal[1], active_pal[0]]
            pill_cols = {
                "R2": active_pal[3],
                "R1S": active_pal[1],
                "R1SE": active_pal[0],
                "R1E": active_pal[5 % len(active_pal)],
                "R3E": active_pal[2],
                "R3EC": active_pal[4],
                "R3WC": active_pal[6 % len(active_pal)],
                "R3S": active_pal[7 % len(active_pal)],
            }
            base_l = mcolors.to_rgb(active_pal[0])
            land_fc = mcolors.to_hex([0.86 + 0.14 * c for c in base_l])
            inset_pal = [active_pal[i % len(active_pal)] for i in range(9)]
    else:
        k1_cols = orig_k1
        k2_cols = orig_k2
        k3_cols = orig_k3
        pill_cols = {
            "R2": "#7E89D4",
            "R1S": "#F58F73",
            "R1SE": "#D91E35",
            "R1E": "#9E1632",
            "R3E": "#0F6D7E",
            "R3EC": "#1B8E8C",
            "R3WC": "#7CC1A9",
            "R3S": "#DDF0DA",
        }
        land_fc = "#FFFFFF"
        inset_pal = [
            "#DCEFD8", "#7CC1A9", "#1B8E8C", "#0F6D7E",
            "#9E1632", "#D91E35", "#F58F73", "#7E89D4", "#B5DCF0",
        ]

    # Exact figure aspect ratio: 2166 / 2029 = 1.0675
    fig = plt.figure(figsize=(10.675, 10.0), facecolor="#FFFFFF")

    # Panel labels helper (Nature bold lowercase)
    panel_label_kw = dict(fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.011, 0.986, "a", **panel_label_kw)
    fig.text(0.583, 0.986, "b", **panel_label_kw)
    fig.text(0.011, 0.625, "c", **panel_label_kw)
    fig.text(0.011, 0.358, "d", **panel_label_kw)

    # =========================================================================
    # PANEL A: World Map with Two Regional Zoom Insets
    # =========================================================================
    world = load_world_lonlat()
    ax_map = fig.add_axes([0.056, 0.686, 0.512, 0.294])
    ax_map.set_facecolor("#FFFFFF")
    ax_map.set_xlim(-28, 186)
    ax_map.set_ylim(-50, 66)
    ax_map.set_aspect("equal", adjustable="box")

    # Subtle graticule behind land
    ax_map.set_xticks([0, 50, 100, 150])
    ax_map.set_xticklabels(["0°", "50°E", "100°E", "150°E"], fontsize=8.5, color="#222222")
    ax_map.set_yticks([-40, -20, 0, 20, 40, 60])
    ax_map.set_yticklabels(["40°S", "20°S", "0°", "20°N", "40°N", "60°N"], fontsize=8.5, color="#222222")
    ax_map.grid(True, linestyle="-", linewidth=0.55, color="#E1E3E6", zorder=0)
    ax_map.set_xlabel("经度", fontsize=9.8, labelpad=4, color="#111111")
    ax_map.set_ylabel("纬度", fontsize=9.8, labelpad=4, color="#111111")
    ax_map.tick_params(axis="both", length=3, width=0.65, color="#333333", pad=2.5)
    for sp in ("top", "right"):
        ax_map.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_map.spines[sp].set_linewidth(0.75)
        ax_map.spines[sp].set_color("#222222")

    _draw_world_base(ax_map, world, land_fc=land_fc, edge_c="#1A1A1A", lw=0.60)

    # Plot main map points (add subtle secondary jittered markers for cluster density like ref)
    for code, reg, mode, marker, lon, lat, _orig, _lbl in group_specs:
        c = gcolor[code]
        ax_map.scatter(
            [lon], [lat],
            s=28 if marker == "v" else 24,
            marker=marker,
            facecolor=c,
            edgecolor="#222222",
            linewidth=0.28,
            alpha=0.95,
            zorder=5,
        )
        # Extra sub-site dots matching dense sampling appearance
        if code in ("A01", "A02", "A05", "B02", "B05", "C03", "C14"):
            offs = rng.normal(0.0, 0.9, size=(2, 2))
            ax_map.scatter(
                lon + offs[:, 0], lat + offs[:, 1],
                s=15, marker=marker, facecolor=c,
                edgecolor="#222222", linewidth=0.22, alpha=0.82, zorder=4,
            )

    # Zoom Box 1: West-Central Africa (Gabon cluster)
    box1_x0, box1_x1, box1_y0, box1_y1 = 8.4, 15.0, -4.1, 2.8
    ax_map.add_patch(Rectangle(
        (box1_x0, box1_y0), box1_x1 - box1_x0, box1_y1 - box1_y0,
        fill=False, edgecolor="#111111", linewidth=0.85, zorder=6,
    ))
    ax_ins1 = fig.add_axes([0.268, 0.728, 0.088, 0.072])
    ax_ins1.set_facecolor("#FFFFFF")
    ax_ins1.set_xlim(box1_x0, box1_x1)
    ax_ins1.set_ylim(box1_y0, box1_y1)
    ax_ins1.set_xticks([])
    ax_ins1.set_yticks([])
    for sp in ax_ins1.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#111111")
    _draw_world_base(ax_ins1, world, land_fc=land_fc, edge_c="#1A1A1A", lw=0.65)
    # Detailed points inside Gabon inset
    gabon_pts = [
        ("C01", 13.4, 2.1), ("C01", 14.0, 1.8), ("C01", 12.6, 1.4),
        ("C06", 11.4, 1.3), ("C06", 11.9, 0.9), ("C07", 10.2, -0.7),
        ("C07", 9.8, -1.2), ("C09", 13.6, 0.8), ("C09", 13.9, 0.2),
        ("C10", 13.2, -1.4), ("C10", 12.7, -1.9), ("C12", 14.1, -2.5),
        ("C12", 13.6, -2.8), ("C13", 10.9, -1.8), ("C13", 11.5, -2.2),
    ]
    for code, lx, ly in gabon_pts:
        m = ginfo[code][3]
        ax_ins1.scatter(
            [lx], [ly], s=22, marker=m, facecolor=gcolor[code],
            edgecolor="#333333", linewidth=0.2, alpha=0.95, zorder=5,
        )
    # Connectors for Inset 1
    for (p_main, p_ins) in [
        ((box1_x1, box1_y1), (box1_x0, box1_y1)),
        ((box1_x1, box1_y0), (box1_x0, box1_y0)),
    ]:
        fig.add_artist(ConnectionPatch(
            xyA=p_main, coordsA=ax_map.transData,
            xyB=p_ins, coordsB=ax_ins1.transData,
            color="#222222", linewidth=0.6, linestyle="-", zorder=4,
        ))

    # Zoom Box 2: SE Asia Archipelago (Philippines cluster)
    box2_x0, box2_x1, box2_y0, box2_y1 = 118.4, 127.4, 5.1, 19.6
    ax_map.add_patch(Rectangle(
        (box2_x0, box2_y0), box2_x1 - box2_x0, box2_y1 - box2_y0,
        fill=False, edgecolor="#111111", linewidth=0.85, zorder=6,
    ))
    ax_ins2 = fig.add_axes([0.456, 0.832, 0.088, 0.130])
    ax_ins2.set_facecolor("#FFFFFF")
    ax_ins2.set_xlim(box2_x0, box2_x1)
    ax_ins2.set_ylim(box2_y0, box2_y1)
    ax_ins2.set_xticks([])
    ax_ins2.set_yticks([])
    for sp in ax_ins2.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#111111")
    _draw_world_base(ax_ins2, world, land_fc=land_fc, edge_c="#1A1A1A", lw=0.65)
    ph_pts = [
        ("A02", 120.4, 15.2), ("A02", 120.9, 14.5), ("A02", 121.3, 13.9),
        ("A03", 122.0, 17.8), ("A03", 121.4, 16.9), ("A03", 122.3, 16.1),
        ("A04", 122.4, 11.1), ("A04", 122.8, 10.6),
        ("A11", 123.8, 10.3), ("A11", 124.2, 9.8),
        ("A06", 125.6, 9.2), ("A06", 125.2, 8.7),
        ("A08", 125.0, 7.6), ("A08", 124.5, 7.2), ("A08", 125.6, 7.9),
    ]
    for code, lx, ly in ph_pts:
        m = ginfo[code][3]
        ax_ins2.scatter(
            [lx], [ly], s=24, marker=m, facecolor=gcolor[code],
            edgecolor="#222222", linewidth=0.22, alpha=0.95, zorder=5,
        )
    # Connectors for Inset 2
    for (p_main, p_ins) in [
        ((box2_x1, box2_y1), (box2_x0, box2_y1)),
        ((box2_x1, box2_y0), (box2_x0, box2_y0)),
    ]:
        fig.add_artist(ConnectionPatch(
            xyA=p_main, coordsA=ax_map.transData,
            xyB=p_ins, coordsB=ax_ins2.transData,
            color="#222222", linewidth=0.6, linestyle="-", zorder=4,
        ))

    # =========================================================================
    # PANEL B: Global PCA + Stacked Horizontal Sample-Count Inset Bar
    # =========================================================================
    ax_b = fig.add_axes([0.630, 0.686, 0.348, 0.294])
    ax_b.set_facecolor("#FFFFFF")
    ax_b.set_xlim(-0.042, 0.060)
    ax_b.set_ylim(-0.036, 0.122)
    ax_b.set_xticks([-0.04, -0.02, 0.0, 0.02, 0.04])
    ax_b.set_xticklabels(["-0.04", "-0.02", "0", "0.02", "0.04"], fontsize=8.5, color="#222222")
    ax_b.set_yticks([0.0, 0.05, 0.10])
    ax_b.set_yticklabels(["0", "0.05", "0.10"], fontsize=8.5, color="#222222")
    ax_b.set_xlabel("主成分1 (44.64%)", fontsize=9.8, labelpad=4, color="#111111")
    ax_b.set_ylabel("主成分2 (13.53%)", fontsize=9.8, labelpad=4, color="#111111")
    ax_b.tick_params(axis="both", length=3, width=0.65, color="#333333", pad=2.5)
    for sp in ("top", "right"):
        ax_b.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_b.spines[sp].set_linewidth(0.75)
        ax_b.spines[sp].set_color("#222222")

    edge_b = "#1E1E1E"
    # Cluster 1: Region 2 (blue/purple circles, far left)
    n_r2 = 70
    r2_x = rng.normal(-0.0345, 0.0014, n_r2)
    r2_y = rng.normal(0.0012, 0.0009, n_r2)
    r2_cols = [gcolor[c] for c in rng.choice(["B01", "B02", "B03", "B04", "B05"], n_r2, p=[0.08, 0.08, 0.12, 0.22, 0.50])]
    ax_b.scatter(r2_x, r2_y, s=20, marker="o", c=r2_cols, edgecolor=edge_b, linewidth=0.55, alpha=0.92, zorder=4)

    # Cluster 2: Region 1 SE & E (reds/pinks, immediately right of R2)
    n_r1se = 75
    r1se_x = rng.normal(-0.0308, 0.0016, n_r1se)
    r1se_y = -0.0005 * (r1se_x + 0.031) / 0.002 + rng.normal(0.0003, 0.0008, n_r1se)
    r1se_c_choices = rng.choice(["A02", "A03", "A04", "A06", "A07", "A08", "A09", "A10", "A11", "A12", "A14"], n_r1se)
    for m_type in ("o", "v"):
        idx = [i for i, cc in enumerate(r1se_c_choices) if ginfo[cc][3] == m_type]
        if idx:
            ax_b.scatter(
                r1se_x[idx], r1se_y[idx], s=20, marker=m_type,
                c=[gcolor[r1se_c_choices[i]] for i in idx],
                edgecolor=edge_b, linewidth=0.5, alpha=0.9, zorder=5,
            )

    # Cluster 3: Region 1 S (coral/orange-brown)
    n_r1s = 28
    r1s_x = rng.normal(-0.0192, 0.0011, n_r1s)
    r1s_y = rng.normal(-0.0002, 0.0008, n_r1s)
    r1s_cc = rng.choice(["A01", "A05", "A13"], n_r1s, p=[0.42, 0.25, 0.33])
    for m_type in ("o", "v"):
        idx = [i for i, cc in enumerate(r1s_cc) if ginfo[cc][3] == m_type]
        if idx:
            ax_b.scatter(
                r1s_x[idx], r1s_y[idx], s=20, marker=m_type,
                c=[gcolor[r1s_cc[i]] for i in idx],
                edgecolor=edge_b, linewidth=0.55, alpha=0.92, zorder=5,
            )

    # Cluster 4: Region 3 East (dark teal/green/aqua)
    n_r3e = 55
    r3e_x = rng.normal(0.0168, 0.0018, n_r3e)
    r3e_y = -0.25 * (r3e_x - 0.017) + rng.normal(-0.0055, 0.0013, n_r3e)
    r3e_cc = rng.choice(["C02", "C05", "C11"], n_r3e, p=[0.3, 0.4, 0.3])
    for m_type in ("o", "v"):
        idx = [i for i, cc in enumerate(r3e_cc) if ginfo[cc][3] == m_type]
        if idx:
            ax_b.scatter(
                r3e_x[idx], r3e_y[idx], s=20, marker=m_type,
                c=[gcolor[r3e_cc[i]] for i in idx],
                edgecolor=edge_b, linewidth=0.55, alpha=0.92, zorder=4,
            )

    # Cluster 5: Region 3 WC & EC (curved U-bottom cluster)
    t_wc = rng.uniform(0.0, 1.0, 120)
    r3wc_x = 0.0305 + 0.009 * t_wc + rng.normal(0.0, 0.001, 120)
    r3wc_y = -0.0225 - 0.0075 * np.sin(np.pi * t_wc) + 0.008 * (t_wc ** 2.6) + rng.normal(0.0, 0.0013, 120)
    r3wc_cc = rng.choice(["C06", "C07", "C08", "C09", "C10", "C12", "C13"], 120)
    ax_b.scatter(
        r3wc_x, r3wc_y, s=20, marker="o",
        c=[gcolor[cc] for cc in r3wc_cc],
        edgecolor=edge_b, linewidth=0.52, alpha=0.9, zorder=4,
    )
    # EC triangles (C01, C04)
    n_r3ec = 38
    r3ec_x = np.concatenate([rng.normal(0.0268, 0.0009, 14), rng.normal(0.0382, 0.0011, 24)])
    r3ec_y = np.concatenate([rng.normal(-0.0155, 0.0008, 14), rng.normal(-0.0165, 0.0020, 24)])
    r3ec_c = [gcolor["C01"]] * 14 + [gcolor["C04"]] * 24
    ax_b.scatter(r3ec_x, r3ec_y, s=21, marker="v", c=r3ec_c, edgecolor=edge_b, linewidth=0.55, alpha=0.92, zorder=5)

    # Cluster 6: Region 3 South (squares + triangles, top-right + sparse vertical bridge)
    n_s_top = 65
    rs_x = rng.normal(0.0355, 0.0062, n_s_top)
    rs_y = rng.normal(0.086, 0.011, n_s_top) + 0.45 * (rs_x - 0.035)
    # Sparse trail leading down to the central cluster
    n_br = 18
    br_x = rng.normal(0.0372, 0.0020, n_br)
    br_y = rng.uniform(0.008, 0.072, n_br)
    # Split into C03 triangles (right/top) and C14/C15 squares
    ax_b.scatter(
        rs_x[:38], rs_y[:38], s=22, marker="v",
        facecolor=pill_cols["R3S"] if not is_recolor else gcolor["C03"],
        edgecolor=edge_b, linewidth=0.65, alpha=0.92, zorder=5,
    )
    ax_b.scatter(
        np.concatenate([rs_x[38:], br_x]), np.concatenate([rs_y[38:], br_y]),
        s=15, marker="s",
        facecolor=pill_cols["R3S"] if not is_recolor else gcolor["C15"],
        edgecolor=edge_b, linewidth=0.65, alpha=0.92, zorder=4,
    )

    # Rounded region label pills (placed with generous clearance from dots)
    def _pill(x: float, y: float, text: str, bg: str, fs: float = 7.4) -> None:
        tc = "#FFFFFF" if _hex_lum(bg) < 0.56 else "#1A1A1A"
        ax_b.text(
            x, y, text, fontsize=fs, color=tc, ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.26,rounding_size=0.14", facecolor=bg, edgecolor="none", alpha=0.96),
            zorder=8,
        )

    _pill(-0.0340, 0.0098, "区域二", pill_cols["R2"])
    _pill(-0.0190, 0.0098, "南侧子区", pill_cols["R1S"])
    _pill(-0.0298, -0.0085, "东南子区", pill_cols["R1SE"])
    _pill(-0.0298, -0.0212, "东侧子区", pill_cols["R1E"])
    _pill(0.0172, 0.0022, "东侧区", pill_cols["R3E"])
    _pill(0.0505, -0.0155, "中东子区", pill_cols["R3EC"], fs=7.0)
    _pill(0.0505, -0.0292, "中西子区", pill_cols["R3WC"], fs=7.0)
    _pill(0.0245, 0.1105, "南侧区", pill_cols["R3S"])

    # Inset horizontal stacked bar chart in upper-left of Panel b
    ax_b_in = fig.add_axes([0.742, 0.875, 0.095, 0.082])
    ax_b_in.set_facecolor("#FFFFFF")
    # Stacked segments for C型 (PST), A型 (HG), B型 (AGR)
    bar_rows = [
        ("C型", [55], [inset_pal[0]]),
        ("A型", [26, 22, 30, 32, 18, 95], [inset_pal[0], inset_pal[1], inset_pal[2], inset_pal[3], inset_pal[4], inset_pal[5]]),
        ("B型", [45, 78, 25, 22, 35, 95, 45, 195], [inset_pal[0], inset_pal[1], inset_pal[2], inset_pal[3], inset_pal[4], inset_pal[5], inset_pal[6], inset_pal[7]]),
    ]
    for yi, (lbl, segs, cols) in enumerate(bar_rows):
        left = 0.0
        for s_val, col in zip(segs, cols):
            ax_b_in.barh(yi, s_val, left=left, height=0.68, color=col, edgecolor="#FFFFFF", linewidth=0.3)
            left += s_val
    ax_b_in.set_yticks([0, 1, 2])
    ax_b_in.set_yticklabels(["C型", "A型", "B型"], fontsize=8.0, color="#111111")
    ax_b_in.set_xlim(0, 620)
    ax_b_in.set_xticks([0, 200, 400, 600])
    ax_b_in.set_xticklabels(["0", "200", "400", "600"], fontsize=7.6, color="#222222")
    ax_b_in.set_xlabel("样本数量", fontsize=8.4, labelpad=2.5, color="#111111")
    ax_b_in.tick_params(axis="x", length=2.2, width=0.55, pad=1.5)
    ax_b_in.tick_params(axis="y", length=0, pad=3)
    for sp in ("top", "right"):
        ax_b_in.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_b_in.spines[sp].set_linewidth(0.65)
        ax_b_in.spines[sp].set_color("#222222")

    # =========================================================================
    # PANEL C: Three Regional PCA Scatter Subplots
    # =========================================================================
    c_positions = [
        [0.056, 0.402, 0.252, 0.198],
        [0.390, 0.402, 0.252, 0.198],
        [0.726, 0.402, 0.252, 0.198],
    ]

    # --- Panel c1: Region 1 (Asia-like boomerang) ---
    ax_c1 = fig.add_axes(c_positions[0])
    ax_c1.set_title("区域一", fontsize=10.5, pad=6, color="#111111")
    ax_c1.set_xlim(-0.215, 0.088)
    ax_c1.set_ylim(-0.125, 0.205)
    ax_c1.set_xticks([-0.2, -0.1, 0.0])
    ax_c1.set_xticklabels(["-0.2", "-0.1", "0"], fontsize=8.3)
    ax_c1.set_yticks([-0.1, 0.0, 0.1, 0.2])
    ax_c1.set_yticklabels(["-0.1", "0", "0.1", "0.2"], fontsize=8.3)
    ax_c1.set_xlabel("主成分1 (8.21%)", fontsize=9.5, labelpad=3.5)
    ax_c1.set_ylabel("主成分2 (7.18%)", fontsize=9.5, labelpad=3.5)

    # Orange lower-left clusters (A01, A05)
    ax_c1.scatter(rng.normal(-0.198, 0.006, 12), rng.normal(-0.100, 0.004, 12), s=22, marker="v", c=gcolor["A01"], edgecolor="none", alpha=0.88)
    ax_c1.scatter(rng.normal(-0.085, 0.007, 11), rng.normal(-0.036, 0.003, 11), s=22, marker="v", c=gcolor["A05"], edgecolor="none", alpha=0.88)
    # Bright red diagonal arm (A02)
    t_a02 = rng.uniform(0.0, 1.0, 26)
    ax_c1.scatter(-0.052 + 0.034 * t_a02 + rng.normal(0, 0.003, 26), 0.188 - 0.085 * t_a02 + rng.normal(0, 0.004, 26), s=22, marker="v", c=gcolor["A02"], edgecolor="none", alpha=0.88)
    # Dark maroon mid-upper clusters (A03, A04)
    ax_c1.scatter(rng.normal(-0.022, 0.004, 14), rng.normal(0.074, 0.004, 14), s=22, marker="v", c=gcolor["A03"], edgecolor="none", alpha=0.88)
    ax_c1.scatter(rng.normal(0.001, 0.006, 14), rng.normal(0.051, 0.004, 14), s=22, marker="v", c=gcolor["A04"], edgecolor="none", alpha=0.88)
    # Brownish circle cluster (A12, A13, A14)
    ax_c1.scatter(rng.normal(-0.011, 0.004, 14), rng.normal(-0.036, 0.003, 14), s=20, marker="o", c=gcolor["A13"], edgecolor="none", alpha=0.88)
    ax_c1.scatter(rng.normal(0.016, 0.005, 10), rng.normal(-0.026, 0.003, 10), s=20, marker="o", c=gcolor["A12"], edgecolor="none", alpha=0.88)
    ax_c1.scatter(rng.normal(0.029, 0.005, 12), rng.normal(-0.022, 0.003, 12), s=20, marker="o", c=gcolor["A14"], edgecolor="none", alpha=0.88)
    # Magenta/pink right arm (A06, A07, A08, A09, A10, A11)
    t_pk = rng.uniform(0.0, 1.0, 52)
    pk_x = 0.010 + 0.055 * t_pk + rng.normal(0, 0.003, 52)
    pk_y = -0.002 - 0.022 * t_pk + rng.normal(0, 0.003, 52)
    pk_cc = rng.choice(["A06", "A07", "A08", "A09", "A10", "A11"], 52)
    for m_type in ("o", "v"):
        idx = [i for i, cc in enumerate(pk_cc) if ginfo[cc][3] == m_type]
        if idx:
            ax_c1.scatter(pk_x[idx], pk_y[idx], s=21, marker=m_type, c=[gcolor[pk_cc[i]] for i in idx], edgecolor="none", alpha=0.88)

    # --- Panel c2: Region 2 (Oceania-like triangle arc) ---
    ax_c2 = fig.add_axes(c_positions[1])
    ax_c2.set_title("区域二", fontsize=10.5, pad=6, color="#111111")
    ax_c2.set_xlim(-0.220, 0.095)
    ax_c2.set_ylim(-0.215, 0.215)
    ax_c2.set_xticks([-0.2, -0.1, 0.0])
    ax_c2.set_xticklabels(["-0.2", "-0.1", "0"], fontsize=8.3)
    ax_c2.set_yticks([-0.2, -0.1, 0.0, 0.1, 0.2])
    ax_c2.set_yticklabels(["-0.2", "-0.1", "0", "0.1", "0.2"], fontsize=8.3)
    ax_c2.set_xlabel("主成分1 (6.92%)", fontsize=9.5, labelpad=3.5)
    ax_c2.set_ylabel("主成分2 (3.01%)", fontsize=9.5, labelpad=3.5)

    # Royal blue bottom-left (B02)
    t_b02 = rng.uniform(0.0, 1.0, 22)
    ax_c2.scatter(-0.210 + 0.048 * t_b02 + rng.normal(0, 0.004, 22), -0.195 + 0.145 * t_b02 + rng.normal(0, 0.009, 22), s=21, marker="o", c=gcolor["B02"], edgecolor="none", alpha=0.88)
    # Deep indigo top-center (B03)
    ax_c2.scatter(rng.normal(-0.072, 0.011, 24), rng.normal(0.145, 0.032, 24), s=21, marker="o", c=gcolor["B03"], edgecolor="none", alpha=0.88)
    # Small violet bridge (B01)
    ax_c2.scatter(rng.normal(-0.022, 0.012, 8), rng.normal(0.018, 0.018, 8), s=21, marker="o", c=gcolor["B01"], edgecolor="none", alpha=0.82)
    # Slate blue small upper-right cluster (B04)
    ax_c2.scatter(rng.normal(0.035, 0.011, 14), rng.normal(0.010, 0.006, 14), s=21, marker="o", c=gcolor["B04"], edgecolor="none", alpha=0.88)
    # Pale sky blue dense right cloud (B05)
    ax_c2.scatter(rng.normal(0.026, 0.024, 92), rng.normal(-0.006, 0.008, 92), s=21, marker="o", c=gcolor["B05"], edgecolor="none", alpha=0.90)

    # --- Panel c3: Region 3 (Africa-like 3-corner triangle) ---
    ax_c3 = fig.add_axes(c_positions[2])
    ax_c3.set_title("区域三", fontsize=10.5, pad=6, color="#111111")
    ax_c3.set_xlim(-0.052, 0.142)
    ax_c3.set_ylim(-0.112, 0.055)
    ax_c3.set_xticks([0.0, 0.05, 0.10])
    ax_c3.set_xticklabels(["0", "0.05", "0.10"], fontsize=8.3)
    ax_c3.set_yticks([-0.10, -0.05, 0.0, 0.05])
    ax_c3.set_yticklabels(["-0.10", "-0.05", "0", "0.05"], fontsize=8.3)
    ax_c3.set_xlabel("主成分1 (16.85%)", fontsize=9.5, labelpad=3.5)
    ax_c3.set_ylabel("主成分2 (9.41%)", fontsize=9.5, labelpad=3.5)

    # Top-left cluster (greens/olives/limes)
    tl_specs = [
        ("C13", -0.027, 0.018, 0.0025, 0.005, 16, "o"),
        ("C01", -0.029, 0.028, 0.003, 0.003, 14, "v"),
        ("C06", -0.028, 0.032, 0.003, 0.004, 16, "o"),
        ("C07", -0.024, 0.030, 0.003, 0.004, 12, "o"),
        ("C09", -0.020, 0.035, 0.003, 0.004, 12, "o"),
        ("C10", -0.022, 0.033, 0.003, 0.004, 12, "o"),
        ("C12", -0.025, 0.029, 0.002, 0.003, 10, "o"),
        ("C08", -0.020, 0.041, 0.003, 0.003, 12, "o"),
        ("C04", -0.017, 0.041, 0.003, 0.005, 24, "v"),
    ]
    for code, mx, my, sx, sy, cnt, mkr in tl_specs:
        ax_c3.scatter(rng.normal(mx, sx, cnt), rng.normal(my, sy, cnt), s=20, marker=mkr, c=gcolor[code], edgecolor="none", alpha=0.88)

    # Bottom-left vertical spike (C02, C05, C11)
    ax_c3.scatter(rng.normal(-0.017, 0.0012, 22), rng.normal(-0.078, 0.008, 22), s=20, marker="v", c=gcolor["C02"], edgecolor="none", alpha=0.90)
    ax_c3.scatter(rng.normal(-0.008, 0.0011, 14), rng.normal(-0.091, 0.004, 14), s=20, marker="o", c=gcolor["C05"], edgecolor="none", alpha=0.90)
    ax_c3.scatter(rng.normal(-0.014, 0.0015, 10), rng.normal(-0.076, 0.006, 10), s=20, marker="o", c=gcolor["C11"], edgecolor="none", alpha=0.82)

    # Right wing (C03 teal triangles, C14/C15 squares + bridge)
    t_rw = rng.uniform(0.0, 1.0, 42)
    ax_c3.scatter(0.075 + 0.052 * t_rw + rng.normal(0, 0.008, 42), 0.018 + 0.025 * t_rw + rng.normal(0, 0.009, 42), s=21, marker="v", c=gcolor["C03"], edgecolor="none", alpha=0.82)
    ax_c3.scatter(rng.normal(0.088, 0.012, 30), rng.normal(0.005, 0.011, 30), s=17, marker="s", c=gcolor["C15"], edgecolor="none", alpha=0.80)
    ax_c3.scatter(rng.normal(0.082, 0.008, 18), rng.normal(-0.003, 0.008, 18), s=17, marker="s", c=gcolor["C14"], edgecolor="none", alpha=0.78)
    # Sparse bridge of squares back to left cluster
    ax_c3.scatter(rng.uniform(-0.005, 0.068, 10), rng.normal(0.025, 0.004, 10), s=15, marker="s", c=gcolor["C15"], edgecolor="none", alpha=0.78)

    for ax_c in (ax_c1, ax_c2, ax_c3):
        ax_c.tick_params(axis="both", length=2.8, width=0.65, color="#333333", pad=2.5)
        for sp in ("top", "right"):
            ax_c.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax_c.spines[sp].set_linewidth(0.72)
            ax_c.spines[sp].set_color("#222222")

    # =========================================================================
    # PANEL D: Three Admixture Stacked Bar Plots
    # =========================================================================
    def _draw_admixture(ax: plt.Axes, blocks: list[tuple[str, int, np.ndarray]], cols: list[str], show_ylabel: bool = False) -> None:
        gap = 1.6
        x_cursor = 0.0
        xticks = []
        xlbls = []
        for code, n_ind, props in blocks:
            # props shape: (n_ind, K)
            xs = x_cursor + np.arange(n_ind, dtype=float)
            bottom = np.zeros(n_ind, dtype=float)
            for k in range(props.shape[1]):
                ax.bar(xs, props[:, k], bottom=bottom, width=1.02, color=cols[k], edgecolor="none", align="edge", zorder=3)
                bottom += props[:, k]
            xticks.append(x_cursor + n_ind * 0.5)
            xlbls.append(code)
            x_cursor += n_ind + gap
        ax.set_xlim(-0.3, x_cursor - gap + 0.3)
        ax.set_ylim(0.0, 1.02)
        ax.set_xticks(xticks)
        ax.set_xticklabels(xlbls, rotation=90, fontsize=7.6, color="#111111")
        ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
        ax.set_yticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"], fontsize=8.0, color="#222222")
        ax.tick_params(axis="x", length=0, pad=2.5)
        ax.tick_params(axis="y", length=2.8, width=0.6, pad=2.5)
        if show_ylabel:
            ax.set_ylabel("组分占比", fontsize=9.8, labelpad=4, color="#111111")
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_linewidth(0.72)
            ax.spines[sp].set_color("#222222")

    def _mk_props(n: int, base_p: list[float], ramp_to: list[float] | None = None, jitter: float = 0.008) -> np.ndarray:
        arr = np.zeros((n, len(base_p)), dtype=float)
        bp = np.asarray(base_p, dtype=float)
        rt = np.asarray(ramp_to if ramp_to is not None else base_p, dtype=float)
        for i in range(n):
            t = i / max(n - 1, 1)
            row = (1 - t) * bp + t * rt + rng.normal(0, jitter, len(base_p))
            row = np.clip(row, 0.0, 1.0)
            s = row.sum()
            arr[i] = row / s if s > 0 else bp / bp.sum()
        return arr

    # Region 1 (K=3: [brown, red, pink])
    r1_blocks = [
        ("A01", 7, _mk_props(7, [0.99, 0.01, 0.00], jitter=0.004)),
        ("A02", 14, _mk_props(14, [0.00, 0.99, 0.01], [0.00, 0.96, 0.04], jitter=0.006)),
        ("A03", 10, _mk_props(10, [0.00, 0.98, 0.02], [0.00, 0.90, 0.10], jitter=0.006)),
        ("A04", 9, _mk_props(9, [0.24, 0.00, 0.76], [0.16, 0.00, 0.84], jitter=0.008)),
        ("A07", 5, _mk_props(5, [0.00, 0.00, 1.00], jitter=0.002)),
        ("A05", 6, _mk_props(6, [0.99, 0.01, 0.00], jitter=0.003)),
        ("A08", 9, _mk_props(9, [0.00, 0.00, 1.00], jitter=0.002)),
        ("A09", 14, _mk_props(14, [0.00, 0.00, 1.00], jitter=0.002)),
        ("A06", 7, _mk_props(7, [0.08, 0.00, 0.92], [0.02, 0.00, 0.98], jitter=0.005)),
        ("A10", 5, _mk_props(5, [0.00, 0.00, 1.00], jitter=0.002)),
        ("A11", 7, _mk_props(7, [0.00, 0.00, 1.00], jitter=0.002)),
        ("A12", 10, _mk_props(10, [0.51, 0.00, 0.49], [0.44, 0.00, 0.56], jitter=0.008)),
        ("A13", 6, _mk_props(6, [0.99, 0.01, 0.00], jitter=0.003)),
        ("A14", 15, _mk_props(15, [0.41, 0.00, 0.59], [0.35, 0.00, 0.65], jitter=0.008)),
    ]

    # Region 2 (K=2: [violet, pale_blue])
    r2_blocks = [
        ("B01", 4, _mk_props(4, [0.94, 0.06], [0.99, 0.01], jitter=0.005)),
        ("B02", 4, _mk_props(4, [0.68, 0.32], [0.96, 0.04], jitter=0.008)),
        ("B03", 7, _mk_props(7, [0.80, 0.20], [0.99, 0.01], jitter=0.006)),
        ("B04", 17, _mk_props(17, [0.32, 0.68], [0.02, 0.98], jitter=0.012)),
        ("B05", 52, _mk_props(52, [0.75, 0.25], [0.97, 0.03], jitter=0.010)),
    ]

    # Region 3 (K=4: [olive, dark_green, teal, vivid_lime])
    r3_blocks = [
        ("C01", 11, _mk_props(11, [0.88, 0.00, 0.00, 0.12], [0.96, 0.00, 0.00, 0.04], jitter=0.006)),
        ("C05", 16, _mk_props(16, [0.01, 0.99, 0.00, 0.00], jitter=0.003)),
        ("C02", 11, _mk_props(11, [0.00, 0.99, 0.01, 0.00], jitter=0.003)),
        ("C06", 11, _mk_props(11, [0.99, 0.01, 0.00, 0.00], jitter=0.003)),
        ("C07", 11, _mk_props(11, [0.99, 0.01, 0.00, 0.00], jitter=0.003)),
        ("C14", 10, _mk_props(10, [0.96, 0.02, 0.02, 0.00], jitter=0.004)),
        ("C08", 8, _mk_props(8, [0.03, 0.97, 0.00, 0.00], jitter=0.004)),
        ("C09", 8, _mk_props(8, [0.99, 0.01, 0.00, 0.00], jitter=0.003)),
        ("C15", 14, _mk_props(14, [0.04, 0.00, 0.96, 0.00], [0.01, 0.00, 0.99, 0.00], jitter=0.005)),
        ("C10", 12, _mk_props(12, [0.99, 0.01, 0.00, 0.00], jitter=0.003)),
        ("C03", 23, _mk_props(23, [0.14, 0.00, 0.86, 0.00], [0.01, 0.00, 0.99, 0.00], jitter=0.008)),
        ("C11", 15, _mk_props(15, [0.03, 0.97, 0.00, 0.00], jitter=0.004)),
        ("C12", 8, _mk_props(8, [0.99, 0.01, 0.00, 0.00], jitter=0.003)),
        ("C13", 7, _mk_props(7, [0.99, 0.01, 0.00, 0.00], jitter=0.003)),
        ("C04", 17, _mk_props(17, [0.00, 0.01, 0.00, 0.99], jitter=0.003)),
    ]

    ax_d1 = fig.add_axes([0.056, 0.228, 0.278, 0.122])
    ax_d2 = fig.add_axes([0.376, 0.228, 0.174, 0.122])
    ax_d3 = fig.add_axes([0.592, 0.228, 0.386, 0.122])

    _draw_admixture(ax_d1, r1_blocks, k1_cols, show_ylabel=True)
    _draw_admixture(ax_d2, r2_blocks, k2_cols, show_ylabel=False)
    _draw_admixture(ax_d3, r3_blocks, k3_cols, show_ylabel=False)

    # =========================================================================
    # BOTTOM 6-COLUMN LEGEND
    # =========================================================================
    legend_cols = [
        (0.088, "A型", ["A01", "A02", "A03", "A04", "A05", "A06"]),
        (0.228, "B型", ["A07", "A08", "A09", "A10", "A11", "A12", "A13", "A14"]),
        (0.405, "B型", ["B01", "B02", "B03", "B04", "B05"]),
        (0.588, "A型", ["C01", "C02", "C03", "C04"]),
        (0.722, "B型", ["C05", "C06", "C07", "C08", "C09", "C10", "C11", "C12", "C13"]),
        (0.862, "C型", ["C14", "C15"]),
    ]

    ax_leg = fig.add_axes([0.0, 0.005, 1.0, 0.175])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    top_y = 0.86
    header_y = 0.96
    dy = 0.098
    for x0, header, codes in legend_cols:
        ax_leg.text(x0, header_y, header, fontsize=9.8, fontweight="normal", color="#111111", ha="left", va="center")
        for idx, code in enumerate(codes):
            yc = top_y - idx * dy
            m = ginfo[code][3]
            c = gcolor[code]
            lbl = ginfo[code][7]
            ax_leg.scatter(
                [x0 + 0.006], [yc], s=42, marker=m,
                facecolor=c, edgecolor="none", zorder=3,
            )
            ax_leg.text(
                x0 + 0.018, yc, lbl,
                fontsize=8.3, color="#1A1A1A", ha="left", va="center",
            )

    # Invisible corner anchors to lock exact figure aspect ratio (1.0675)
    fig.text(0.001, 0.999, ".", fontsize=0.5, color="#FFFFFF", alpha=0.0)
    fig.text(0.999, 0.001, ".", fontsize=0.5, color="#FFFFFF", alpha=0.0)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
