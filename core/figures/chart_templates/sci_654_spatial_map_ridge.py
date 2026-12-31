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
from matplotlib.lines import Line2D
from matplotlib.patches import PathPatch, Polygon
from matplotlib.path import Path as MplPath
import numpy as np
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

# --- Inlined Natural Earth 110m world polygons (standalone, zero external deps) ---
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


def load_world_lonlat():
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


# --- Projections ---
def albers_proj(lon, lat, lon0=-96.0, lat0=37.5, lat1=29.5, lat2=45.5):
    lon = np.asarray(lon, dtype=float)
    lat = np.asarray(lat, dtype=float)
    l0 = np.deg2rad(lon0)
    p0 = np.deg2rad(lat0)
    p1 = np.deg2rad(lat1)
    p2 = np.deg2rad(lat2)
    n = 0.5 * (np.sin(p1) + np.sin(p2))
    c = np.cos(p1) ** 2 + 2.0 * n * np.sin(p1)
    rho0 = np.sqrt(c - 2.0 * n * np.sin(p0)) / n
    theta = n * (np.deg2rad(lon) - l0)
    rho = np.sqrt(np.maximum(1e-9, c - 2.0 * n * np.sin(np.deg2rad(lat)))) / n
    return rho * np.sin(theta), rho0 - rho * np.cos(theta)


def region_a_proj(lon, lat):
    return albers_proj(lon, lat, lon0=-96.0, lat0=37.5, lat1=29.5, lat2=45.5)


def region_b_proj(lon, lat):
    return albers_proj(lon, lat, lon0=13.5, lat0=47.7, lat1=46.3, lat2=49.0)


# --- Color palettes with full theme-recolor support ---
def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _rgb_to_hex(rgb):
    rgb = np.clip(rgb, 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(*(int(round(v * 255)) for v in rgb))


def _make_ramp(base_hex, n=4):
    base = _hex_to_rgb(base_hex)
    white = np.array([0.92, 0.93, 0.94])
    dark = base * 0.42
    t_vals = np.linspace(0.0, 1.0, n)
    out = []
    for t in t_vals:
        if t < 0.6:
            u = t / 0.6
            c = white * (1.0 - u) + base * u
        else:
            u = (t - 0.6) / 0.4
            c = base * (1.0 - u) + dark * u
        out.append(_rgb_to_hex(c))
    return out


def get_two_ramps():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        blue_ramp = [_rgb_to_hex(cm(v)[:3]) for v in (0.18, 0.42, 0.68, 0.90)]
        teal_ramp = [_rgb_to_hex(cm(v)[:3]) for v in (0.85, 0.62, 0.36, 0.14)]
        ridge_wt = [_rgb_to_hex(cm(v)[:3]) for v in (0.20, 0.52, 0.86)]
        ridge_do = [_rgb_to_hex(cm(v)[:3]) for v in (0.22, 0.55, 0.84)]
        return blue_ramp, teal_ramp, ridge_wt, ridge_do

    if pal_env or cust_env:
        pal = get_palette("auto")
        c1 = pal[0]
        c2 = pal[1] if len(pal) > 1 else pal[0]
        c3 = pal[2] if len(pal) > 2 else c1
        c4 = pal[3] if len(pal) > 3 else c2
        blue_ramp = _make_ramp(c1, 4)
        teal_ramp = _make_ramp(c2, 4)
        ridge_wt = [blue_ramp[0], c3 if c3 != c1 else blue_ramp[1], blue_ramp[3]]
        ridge_do = [teal_ramp[0], c4 if c4 != c2 else teal_ramp[1], teal_ramp[3]]
        return blue_ramp, teal_ramp, ridge_wt, ridge_do

    # Exact Nature Geoscience Fig 4 original colors
    blue_ramp = ["#D4E2F0", "#6EA9D3", "#2B78B7", "#0A4A8A"]
    teal_ramp = ["#A7CBC5", "#5EA89B", "#1F8070", "#0C574B"]
    ridge_wt = ["#C6DAEE", "#4F96CF", "#0B5FA3"]
    ridge_do = ["#A3C9C2", "#5DA699", "#1B7D6E"]
    return blue_ramp, teal_ramp, ridge_wt, ridge_do


# --- Simplified internal boundary segments for Region A (continental grid) ---
_INTERNAL_LINES_A = [
    # West coast states
    [(-124.5, 46.2), (-117.0, 46.0)],
    [(-124.3, 42.0), (-114.0, 42.0)],
    [(-120.0, 42.0), (-120.0, 39.0), (-114.6, 35.0)],
    [(-117.0, 49.0), (-117.0, 46.0), (-116.5, 44.5), (-117.0, 42.0)],
    [(-116.0, 49.0), (-114.5, 46.8), (-113.0, 44.6), (-111.0, 44.5)],
    [(-114.0, 42.0), (-114.0, 37.0), (-114.7, 35.0)],
    [(-114.0, 37.0), (-109.0, 37.0), (-109.0, 31.3)],
    [(-111.0, 45.0), (-111.0, 41.0), (-109.0, 41.0), (-109.0, 37.0)],
    [(-111.0, 45.0), (-104.0, 45.0)],
    # Plains & Rockies
    [(-104.0, 49.0), (-104.0, 41.0)],
    [(-109.0, 41.0), (-102.0, 41.0)],
    [(-109.0, 37.0), (-102.0, 37.0)],
    [(-103.0, 37.0), (-103.0, 32.0), (-106.5, 32.0)],
    [(-103.0, 36.5), (-100.0, 36.5), (-100.0, 34.5), (-94.5, 33.6), (-93.8, 30.0)],
    [(-104.0, 46.0), (-96.6, 46.0)],
    [(-104.0, 43.0), (-96.5, 43.0)],
    [(-102.0, 40.0), (-95.3, 40.0)],
    [(-102.0, 37.0), (-94.6, 37.0)],
    [(-96.6, 49.0), (-96.5, 43.5), (-95.3, 40.0), (-94.6, 37.0), (-94.5, 33.6)],
    # Midwest
    [(-96.5, 43.5), (-91.2, 43.5), (-90.2, 40.5), (-89.2, 37.0)],
    [(-94.6, 36.5), (-90.1, 36.5), (-89.5, 33.0), (-91.6, 31.0), (-89.6, 30.3)],
    [(-94.5, 33.0), (-91.0, 33.0)],
    [(-92.0, 46.8), (-92.8, 44.5), (-91.2, 43.5)],
    [(-91.2, 42.5), (-87.5, 42.5)],
    [(-87.5, 41.7), (-87.5, 37.8)],
    [(-87.5, 41.7), (-84.8, 41.7), (-84.8, 39.1)],
    [(-84.8, 41.7), (-80.5, 42.0), (-80.5, 39.7)],
    # South & Appalachians
    [(-89.5, 36.5), (-81.6, 36.6)],
    [(-89.5, 35.0), (-84.3, 35.0), (-82.9, 34.4), (-81.0, 32.1)],
    [(-88.1, 35.0), (-88.1, 31.0), (-87.5, 30.3)],
    [(-85.0, 35.0), (-85.0, 31.0), (-81.4, 30.7)],
    [(-87.5, 31.0), (-81.4, 30.7)],
    [(-89.2, 37.0), (-84.8, 39.1), (-82.6, 38.4), (-82.0, 37.2), (-81.6, 36.6)],
    [(-84.3, 35.0), (-83.1, 35.0), (-81.0, 34.0), (-78.5, 33.9)],
    [(-81.6, 36.6), (-75.8, 36.6)],
    [(-80.5, 39.7), (-75.7, 39.7)],
    [(-80.5, 39.7), (-79.5, 39.7), (-77.7, 39.2), (-76.0, 38.0)],
    # Northeast
    [(-79.8, 42.3), (-75.1, 42.0), (-74.0, 41.0)],
    [(-75.1, 42.0), (-73.5, 45.0)],
    [(-73.5, 45.0), (-73.3, 42.7), (-71.8, 42.0)],
    [(-72.5, 45.0), (-71.5, 43.0), (-70.9, 42.9)],
    [(-71.5, 45.0), (-70.9, 42.9)],
    [(-73.7, 42.0), (-71.8, 42.0), (-71.1, 41.5)],
    [(-75.1, 41.4), (-74.7, 39.0)],
]


def _clip_polyline_to_path(pts_xy, poly_path, samples_per_seg=18):
    out_x, out_y = [], []
    for i in range(len(pts_xy) - 1):
        p0 = np.asarray(pts_xy[i], dtype=float)
        p1 = np.asarray(pts_xy[i + 1], dtype=float)
        ts = np.linspace(0.0, 1.0, samples_per_seg)
        seg = p0[None, :] * (1.0 - ts[:, None]) + p1[None, :] * ts[:, None]
        inside = poly_path.contains_points(seg)
        if not np.any(inside):
            continue
        prev = False
        for k, ok in enumerate(inside):
            if ok:
                out_x.append(seg[k, 0])
                out_y.append(seg[k, 1])
                prev = True
            elif prev:
                out_x.append(np.nan)
                out_y.append(np.nan)
                prev = False
        out_x.append(np.nan)
        out_y.append(np.nan)
    return np.asarray(out_x), np.asarray(out_y)


def _sample_points_in_poly(rng, centers, weights, n_total, poly_path, lon_bounds, lat_bounds):
    pts = []
    weights = np.asarray(weights, dtype=float)
    weights /= weights.sum()
    tries = 0
    while len(pts) < n_total and tries < n_total * 40:
        tries += 1
        idx = rng.choice(len(centers), p=weights)
        clon, clat, slon, slat, elev_mu, elev_sd, wt_mu, wt_sd, do_mu, do_sd = centers[idx]
        lon = rng.normal(clon, slon)
        lat = rng.normal(clat, slat)
        if not (lon_bounds[0] <= lon <= lon_bounds[1] and lat_bounds[0] <= lat <= lat_bounds[1]):
            continue
        if not poly_path.contains_point((lon, lat)):
            continue
        elev = float(np.clip(rng.normal(elev_mu, elev_sd), 50.0, 4000.0))
        dwt = float(rng.normal(wt_mu, wt_sd))
        ddo = float(rng.normal(do_mu, do_sd))
        pts.append((lon, lat, elev, dwt, ddo))
    return pts


def _elev_bin(elev):
    if elev < 1000:
        return 0
    if elev < 2000:
        return 1
    if elev < 3000:
        return 2
    return 3


def _wt_bin(dwt):
    if dwt < 3.0:
        return 0
    if dwt < 4.0:
        return 1
    if dwt < 5.0:
        return 2
    return 3


def _do_bin(ddo):
    if ddo < 0.0:
        return 0
    if ddo < 0.7:
        return 1
    if ddo < 1.0:
        return 2
    return 3


def _build_basin_polygons(world):
    """Build organic Alpine river-basin outer catchment (light gray) + inner main basin (outlined)."""
    # Inner main basin shaped around the Alpine/Danube corridor (lon ~8.6..17.2, lat ~46.1..49.2)
    inner_lonlat = np.array([
        [8.55, 47.00], [8.85, 47.18], [9.15, 47.10], [9.45, 47.35], [9.95, 47.55],
        [10.28, 47.62], [10.45, 47.92], [10.82, 48.05], [11.20, 47.92], [11.45, 48.10],
        [11.78, 48.45], [11.90, 48.95], [12.18, 49.05], [12.35, 48.72], [12.75, 48.62],
        [13.10, 48.32], [13.52, 48.45], [13.95, 48.42], [14.22, 48.20], [14.55, 48.35],
        [14.70, 48.72], [15.10, 48.88], [15.48, 48.70], [15.85, 48.80], [16.18, 48.72],
        [16.58, 48.48], [16.95, 48.22], [17.15, 48.02], [17.28, 47.70], [16.95, 47.42],
        [16.72, 47.20], [16.38, 46.92], [16.12, 46.62], [15.72, 46.42], [15.20, 46.48],
        [14.75, 46.28], [14.20, 46.30], [13.78, 46.42], [13.38, 46.48], [12.88, 46.50],
        [12.38, 46.52], [11.92, 46.48], [11.45, 46.25], [11.02, 46.15], [10.62, 46.22],
        [10.20, 46.18], [9.82, 46.42], [9.45, 46.58], [9.05, 46.72], [8.72, 46.82],
        [8.55, 47.00],
    ])
    # Exact basin perimeter matching reference silhouette (wider waist, gentle Alpine arcs)
    outer_lonlat = np.array([
        [8.75, 46.85], [9.10, 47.20], [9.65, 47.55], [10.35, 47.80], [10.95, 48.10],
        [11.45, 48.55], [11.90, 49.30], [12.35, 49.65], [12.95, 49.70], [13.55, 49.50],
        [14.20, 49.72], [14.85, 49.95], [15.50, 49.85], [16.30, 49.90], [16.95, 49.55],
        [17.32, 48.95], [17.28, 48.35], [17.40, 47.70], [17.05, 47.22], [16.58, 46.82],
        [16.05, 46.45], [15.35, 46.30], [14.55, 46.22], [13.65, 46.28], [12.60, 46.30],
        [11.55, 46.15], [10.65, 46.02], [9.85, 45.98], [9.12, 46.32], [8.75, 46.85],
    ])

    # Add subtle organic perturbation to inner basin for realistic drainage perimeter
    rng = np.random.default_rng(7)
    n_in = len(inner_lonlat) - 1
    fine_pts = []
    for i in range(n_in):
        p0, p1 = inner_lonlat[i], inner_lonlat[i + 1]
        for s in (0.0, 0.33, 0.67):
            q = p0 * (1 - s) + p1 * s
            if s > 0:
                q = q + rng.normal(0.0, 0.045, size=2)
            fine_pts.append(q)
    fine_pts.append(fine_pts[0])
    inner_lonlat = np.asarray(fine_pts)

    # Collect country boundary lines (AUT + neighbors) to clip inside inner basin
    sub_lines = []
    for code in ("AUT", "CHE", "DEU", "CZE", "SVK", "HUN", "SVN", "ITA"):
        for ring in world.get(code, []):
            sub_lines.append(ring)

    # Add subtle extra watershed dividers across the Alpine corridor
    extra_dividers = [
        [(10.4, 47.8), (10.7, 47.3), (10.9, 46.8), (11.1, 46.2)],
        [(11.5, 48.0), (11.8, 47.4), (12.1, 46.9), (12.2, 46.5)],
        [(12.6, 48.5), (12.9, 47.9), (13.3, 47.3), (13.6, 46.5)],
        [(13.8, 48.4), (14.1, 47.8), (14.5, 47.2), (14.8, 46.3)],
        [(14.9, 48.7), (15.1, 48.0), (15.4, 47.4), (15.8, 46.5)],
        [(15.8, 48.7), (16.0, 48.0), (16.4, 47.5), (16.8, 47.2)],
        [(9.2, 47.1), (10.5, 47.0), (11.8, 47.05), (13.1, 47.2), (14.5, 47.4), (16.2, 47.6), (17.1, 47.7)],
        [(11.9, 48.1), (13.2, 47.9), (14.6, 48.0), (16.1, 48.1)],
    ]
    sub_lines.extend([np.asarray(seg) for seg in extra_dividers])
    return inner_lonlat, outer_lonlat, sub_lines


def _draw_map_panel(ax, mode, region, world, usa_poly, basin_data, pts, color_ramp,
                    show_elev_legend=False):
    ax.set_facecolor("none")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)

    sizes = [18.0, 52.0, 110.0, 196.0] if region == "A" else [22.0, 62.0, 128.0, 218.0]

    if region == "A":
        proj = region_a_proj
        ux, uy = proj(usa_poly[:, 0], usa_poly[:, 1])
        ax.add_patch(Polygon(np.column_stack([ux, uy]), closed=True,
                             facecolor="#EDEDEC", edgecolor="#1E1E1E", linewidth=0.72, zorder=1))

        # Graticule lines (behind land edges, extending slightly past border)
        for lat_g in (30.0, 45.0):
            lons = np.linspace(-130.0, -64.0, 120)
            gx, gy = proj(lons, np.full_like(lons, lat_g))
            ax.plot(gx, gy, ls="--", color="#A0A0A0", lw=0.62, dashes=(4.0, 3.0), zorder=0)
        for lon_g in (-120.0, -80.0):
            lats = np.linspace(23.5, 51.2, 80)
            gx, gy = proj(np.full_like(lats, lon_g), lats)
            ax.plot(gx, gy, ls="--", color="#A0A0A0", lw=0.62, dashes=(4.0, 3.0), zorder=0)

        # Clipped internal sub-region borders
        usa_path = MplPath(usa_poly)
        for seg in _INTERNAL_LINES_A:
            clon, clat = _clip_polyline_to_path(seg, usa_path, samples_per_seg=18)
            if len(clon) > 0:
                valid = np.isfinite(clon)
                sx = np.full_like(clon, np.nan)
                sy = np.full_like(clat, np.nan)
                sx[valid], sy[valid] = proj(clon[valid], clat[valid])
                ax.plot(sx, sy, color="#3A3A3A", lw=0.42, zorder=2)

        # Re-draw crisp outer border on top of clipped inner segments
        ax.plot(ux, uy, color="#1E1E1E", lw=0.72, zorder=3)

        # Coordinate labels
        tx, ty = proj(-127.8, 45.0)
        ax.text(tx, ty + 0.004, "45° N", fontsize=8.0, color="#222222", ha="right", va="center")
        tx, ty = proj(-122.2, 30.0)
        ax.text(tx, ty, "30° N", fontsize=8.0, color="#222222", ha="right", va="center")
        tx, ty = proj(-120.0, 22.8)
        ax.text(tx - 0.006, ty - 0.006, "120° W", fontsize=8.0, color="#222222", ha="center", va="top")
        tx, ty = proj(-80.0, 22.8)
        ax.text(tx + 0.004, ty - 0.006, "80° W", fontsize=8.0, color="#222222", ha="center", va="top")

        ax.set_xlim(ux.min() - 0.088, ux.max() + 0.024)
        ax.set_ylim(uy.min() - 0.052, uy.max() + 0.026)
        ax.set_aspect("equal", adjustable="box")

    else:
        proj = region_b_proj
        inner_ll, outer_ll, sub_lines = basin_data

        # Upper light-gray outer catchment (no border, matches reference)
        ox, oy = proj(outer_ll[:, 0], outer_ll[:, 1])
        ax.add_patch(Polygon(np.column_stack([ox, oy]), closed=True,
                             facecolor="#ECECEB", edgecolor="none", zorder=0.5))

        # Main inner basin outline
        ix, iy = proj(inner_ll[:, 0], inner_ll[:, 1])
        ax.add_patch(Polygon(np.column_stack([ix, iy]), closed=True,
                             facecolor="#E7E8E7", edgecolor="#1E1E1E", linewidth=0.72, zorder=1))

        # Subtle northern gray river-subbasin fill accent inside outer catchment
        inner_path = MplPath(inner_ll)
        for seg in sub_lines:
            clon, clat = _clip_polyline_to_path(seg, inner_path, samples_per_seg=12)
            if len(clon) > 0:
                valid = np.isfinite(clon)
                sx = np.full_like(clon, np.nan)
                sy = np.full_like(clat, np.nan)
                sx[valid], sy[valid] = proj(clon[valid], clat[valid])
                ax.plot(sx, sy, color="#4A4A4A", lw=0.38, zorder=2)

        ax.plot(ix, iy, color="#1E1E1E", lw=0.68, zorder=3)

        # Curved dashed graticule
        for lat_g in (47.0, 50.0):
            lons = np.linspace(8.2, 18.2, 80)
            gx, gy = proj(lons, np.full_like(lons, lat_g))
            ax.plot(gx, gy, ls="--", color="#A0A0A0", lw=0.62, dashes=(4.0, 3.0), zorder=0.8)
        for lon_g in (10.0, 14.0, 18.0):
            lats = np.linspace(45.5, 50.2, 60)
            gx, gy = proj(np.full_like(lats, lon_g), lats)
            ax.plot(gx, gy, ls="--", color="#A0A0A0", lw=0.62, dashes=(4.0, 3.0), zorder=0.8)

        # Coordinate labels
        tx, ty = proj(17.9, 50.0)
        ax.text(tx + 0.002, ty, "50° N", fontsize=8.0, color="#222222", ha="left", va="center")
        tx, ty = proj(17.9, 47.0)
        ax.text(tx + 0.002, ty, "47° N", fontsize=8.0, color="#222222", ha="left", va="center")
        for lon_g in (10.0, 14.0, 18.0):
            tx, ty = proj(lon_g, 45.75)
            ax.text(tx, ty - 0.003, f"{int(lon_g)}° E", fontsize=8.0, color="#222222", ha="center", va="top")

        ax.set_xlim(ox.min() - 0.015, ox.max() + 0.032)
        ax.set_ylim(oy.min() - 0.014, oy.max() + 0.014)
        ax.set_aspect("equal", adjustable="box")

        if show_elev_legend:
            handles = [
                Line2D([0], [0], marker="o", color="none", markerfacecolor="#FFFFFF",
                       markeredgecolor="#222222", markeredgewidth=0.55,
                       markersize=ms, label=lbl)
                for ms, lbl in zip((4.4, 7.0, 10.0, 13.4),
                                   ("0–1,000", "1,000–2,000", "2,000–3,000", ">3,000"))
            ]
            leg = ax.legend(
                handles=handles, title="海拔 (m)", frameon=False,
                loc="upper left", bbox_to_anchor=(-0.05, 1.12),
                handletextpad=0.35, labelspacing=0.44, borderpad=0.2,
                fontsize=7.6, title_fontsize=8.2,
            )
            leg._legend_box.align = "left"

    # Sort points: large pale circles drawn slightly underneath smaller dark circles
    lons = np.array([p[0] for p in pts])
    lats = np.array([p[1] for p in pts])
    elevs = np.array([p[2] for p in pts])
    vals = np.array([p[3] if mode == "wt" else p[4] for p in pts])
    px, py = proj(lons, lats)

    c_idx = np.array([_wt_bin(v) if mode == "wt" else _do_bin(v) for v in vals])
    e_idx = np.array([_elev_bin(e) for e in elevs])
    # Draw larger first, then lighter first inside same size class
    order = np.lexsort((c_idx, -e_idx))
    ax.scatter(
        px[order], py[order],
        s=[sizes[i] for i in e_idx[order]],
        c=[color_ramp[i] for i in c_idx[order]],
        edgecolors="#1F1F1F", linewidths=0.42, alpha=0.97, zorder=4,
    )


def _draw_boxplot_panel(ax, data_groups, colors, ylabel, yticks, ylim, xlabels, n_text="$n$ = 796"):
    positions = np.array([1.0, 2.0, 3.0])
    box_w = 0.68
    for i, (arr, col) in enumerate(zip(data_groups, colors)):
        q1, med, q3 = np.percentile(arr, [25, 50, 75])
        iqr = q3 - q1
        wlo = np.min(arr[arr >= q1 - 1.5 * iqr])
        whi = np.max(arr[arr <= q3 + 1.5 * iqr])
        outs = arr[(arr < q1 - 1.5 * iqr) | (arr > q3 + 1.5 * iqr)]
        pos = positions[i]

        # Whiskers (thin black, no caps)
        ax.plot([pos, pos], [wlo, q1], color="#222222", lw=0.85, zorder=1)
        ax.plot([pos, pos], [q3, whi], color="#222222", lw=0.85, zorder=1)

        # Borderless filled box
        rect = Polygon(
            [[pos - box_w / 2, q1], [pos + box_w / 2, q1],
             [pos + box_w / 2, q3], [pos - box_w / 2, q3]],
            closed=True, facecolor=col, edgecolor="none", zorder=2,
        )
        ax.add_patch(rect)

        # Median line
        ax.plot([pos - box_w / 2, pos + box_w / 2], [med, med], color="#1D1D1D", lw=1.05, zorder=3)

        # Outliers
        if len(outs) > 0:
            ax.scatter(np.full_like(outs, pos), outs, s=2.2, color="#222222", linewidths=0, zorder=2.5)

    ax.set_xticks(positions)
    ax.set_xticklabels(xlabels, fontsize=8.0, color="#222222")
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{y:g}" for y in yticks], fontsize=7.8, color="#222222")
    ax.set_xlim(0.42, 3.58)
    ax.set_ylim(ylim)
    ax.set_ylabel(ylabel, fontsize=8.2, color="#222222", labelpad=3.0)
    ax.tick_params(axis="both", length=2.8, width=0.65, color="#333333", pad=2.5)
    for sp in ax.spines.values():
        sp.set_color("#333333")
        sp.set_linewidth(0.68)

    ax.text(0.06, 0.055, n_text, transform=ax.transAxes, fontsize=7.8, color="#222222",
            ha="left", va="bottom")


def _draw_legend_2x2(fig, x0, y0, title, items, colors):
    # items: list of 4 labels in order [bin0, bin1, bin2, bin3]
    # reference layout: top row (bin0, bin2), bottom row (bin1, bin3)
    fig.text(x0, y0 + 0.044, title, fontsize=8.0, color="#1F1F1F",
             ha="left", va="bottom", linespacing=1.22)
    coords = [
        (x0 + 0.008, y0 + 0.025, 0),
        (x0 + 0.008, y0 + 0.005, 1),
        (x0 + 0.068, y0 + 0.025, 2),
        (x0 + 0.068, y0 + 0.005, 3),
    ]
    ax_ov = fig.axes[0]
    for cx, cy, idx in coords:
        ax_ov.scatter([cx], [cy], s=26, color=colors[idx],
                      edgecolors="#1F1F1F", linewidths=0.45,
                      transform=fig.transFigure, clip_on=False, zorder=20)
        fig.text(cx + 0.0085, cy, items[idx], fontsize=7.6, color="#222222",
                 ha="left", va="center")


def _mixture_samples(rng, specs, n=3200):
    weights = np.array([s[2] for s in specs], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n, weights)
    parts = [rng.normal(mu, sd, c) for (mu, sd, _), c in zip(specs, counts) if c > 0]
    return np.concatenate(parts)


def _draw_ridgeline_panel(ax, periods_data, colors, xgrid, xticks, xlim, xlabel, legend_labels,
                          legend_anchor):
    ax.set_facecolor("none")
    for sp_name in ("top", "right", "left"):
        ax.spines[sp_name].set_visible(False)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(0.7)
    ax.set_yticks([])

    n_per = len(periods_data)
    y_bases = np.arange(n_per, dtype=float) * 1.0

    # For each period: draw from back (compound, index 2) to front (baseline, index 0)
    # Earlier (lower) periods sit visually IN FRONT of higher periods (higher zorder for lower rows)
    for row_idx, (samples_list, scales) in enumerate(periods_data):
        base_y = y_bases[row_idx]
        row_z_base = (n_per - row_idx) * 10
        # Draw compound (2), single (1), baseline (0)
        for cls_idx in (2, 1, 0):
            s = samples_list[cls_idx]
            kde = gaussian_kde(s, bw_method=0.28)
            y = kde(xgrid)
            y = y / max(y.max(), 1e-9) * scales[cls_idx]
            # Clip ultra-tiny tails so lines meet baseline cleanly
            mask = y > 0.008
            if not np.any(mask):
                continue
            i0 = max(0, int(np.argmax(mask)) - 2)
            i1 = min(len(xgrid), len(mask) - int(np.argmax(mask[::-1])) + 2)
            xs = xgrid[i0:i1]
            ys = y[i0:i1].copy()
            ys[0] = 0.0
            ys[-1] = 0.0
            z = row_z_base + (3 - cls_idx)
            ax.fill_between(xs, base_y, base_y + ys, color=colors[cls_idx], edgecolor="none",
                            alpha=1.0, zorder=z)
            ax.plot(xs, base_y + ys, color="#232323", lw=0.62, zorder=z + 0.1)
        ax.plot([xgrid[0], xgrid[-1]], [base_y, base_y], color="#232323", lw=0.52,
                zorder=row_z_base + 0.2)

    ax.set_xlim(xlim)
    ax.set_ylim(-0.08, y_bases[-1] + 2.02)
    ax.set_xticks(xticks)
    ax.set_xticklabels([f"{x:g}" for x in xticks], fontsize=8.0, color="#222222")
    ax.set_xlabel(xlabel, fontsize=8.4, color="#222222", labelpad=4.0)
    ax.tick_params(axis="x", length=3.0, width=0.65, color="#333333", pad=2.5)

    handles = [
        matplotlib.patches.Patch(facecolor=colors[i], edgecolor="#232323", linewidth=0.55,
                                 label=legend_labels[i])
        for i in range(3)
    ]
    ax.legend(
        handles=handles, frameon=False, loc="lower center",
        bbox_to_anchor=legend_anchor,
        handlelength=0.95, handleheight=0.95, handletextpad=0.45,
        labelspacing=0.34, fontsize=8.0,
    )
    return y_bases


def build_figure():
    world = load_world_lonlat()
    usa_poly = max(
        [r for r in world["USA"] if r[:, 0].min() > -130.0 and r[:, 1].max() < 52.0 and r[:, 1].min() > 23.0],
        key=len,
    )
    basin_data = _build_basin_polygons(world)

    blue_ramp, teal_ramp, ridge_wt_cols, ridge_do_cols = get_two_ramps()

    # Exact aspect ratio of reference image: 2170 / 1651 = 1.314355
    fig_w = 10.5
    fig_h = fig_w * (1651.0 / 2170.0)
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Full-canvas transparent anchor axis (locks aspect ratio strictly under bbox_inches="tight")
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.axis("off")
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], color="#FFFFFF", alpha=0.01, lw=0.1)

    # --- Synthetic station datasets matching geographic clustering & color gradients ---
    rng = np.random.default_rng(42)

    # (clon, clat, slon, slat, elev_mu, elev_sd, wt_mu, wt_sd, do_mu, do_sd)
    centers_a = [
        # Rockies & Intermountain West (high elevation, big pale/medium bubbles)
        (-107.0, 39.5, 2.2, 2.4, 2450, 720, 2.6, 0.95, 0.25, 0.48),
        (-110.2, 43.2, 2.0, 2.2, 2180, 620, 2.9, 0.95, 0.35, 0.45),
        (-112.5, 45.8, 2.0, 1.5, 1950, 560, 3.3, 0.95, 0.45, 0.48),
        (-105.5, 36.2, 2.0, 1.8, 1900, 550, 3.1, 1.05, 0.50, 0.50),
        (-111.5, 34.5, 2.0, 1.6, 1550, 500, 2.8, 0.95, 0.20, 0.45),
        # Pacific Northwest & California
        (-121.0, 46.5, 1.6, 1.4, 980, 520, 3.4, 0.95, 0.68, 0.42),
        (-121.5, 42.2, 1.5, 1.8, 1180, 480, 3.1, 0.90, 0.52, 0.42),
        (-120.2, 37.5, 1.4, 1.8, 860, 540, 2.6, 1.15, 0.62, 0.50),
        # Texas / South Plains / Ozarks
        (-98.0, 31.8, 3.5, 2.2, 420, 240, 4.1, 1.15, 0.78, 0.45),
        (-93.2, 35.8, 2.2, 1.8, 460, 210, 4.8, 0.90, 0.95, 0.35),
        # Midwest / Great Lakes / Upper Mississippi (dense, dark blue & dark teal)
        (-91.0, 42.8, 2.6, 2.1, 320, 130, 5.1, 0.85, 1.08, 0.34),
        (-86.5, 40.5, 2.2, 2.1, 290, 110, 5.2, 0.82, 1.10, 0.35),
        (-84.5, 37.2, 2.2, 1.8, 380, 170, 4.9, 0.92, 1.02, 0.38),
        # Southeast & Gulf / Florida
        (-84.0, 33.4, 2.4, 1.7, 310, 170, 4.1, 1.15, 0.84, 0.46),
        (-81.6, 28.5, 1.2, 1.6, 90, 60, 2.8, 0.90, 0.38, 0.45),
        # Appalachians / Mid-Atlantic / Northeast (very dense, small/medium dark)
        (-79.2, 39.2, 1.8, 1.7, 560, 260, 5.1, 0.85, 1.05, 0.34),
        (-75.8, 41.2, 1.7, 1.4, 420, 210, 5.3, 0.78, 1.12, 0.32),
        (-72.8, 43.2, 1.6, 1.6, 480, 230, 5.0, 0.85, 1.05, 0.34),
    ]
    weights_a = [
        1.5, 1.4, 0.9, 0.7, 0.55,
        0.6, 0.6, 0.75,
        0.75, 0.65,
        1.45, 1.35, 1.1,
        0.85, 0.4,
        1.3, 1.45, 1.15,
    ]
    usa_path = MplPath(usa_poly)
    pts_a = _sample_points_in_poly(
        rng, centers_a, weights_a, 445, usa_path,
        (usa_poly[:, 0].min(), usa_poly[:, 0].max()),
        (usa_poly[:, 1].min(), usa_poly[:, 1].max()),
    )

    centers_b = [
        # Western high Alps (large, pale/medium)
        (10.6, 46.9, 0.95, 0.35, 2250, 680, 2.7, 0.95, 0.52, 0.45),
        (11.6, 46.8, 0.85, 0.35, 2350, 640, 2.6, 0.92, 0.48, 0.45),
        (12.7, 47.0, 0.85, 0.35, 1980, 620, 3.1, 0.95, 0.58, 0.46),
        # Northern Alpine corridor (medium/dark blue, moderate elevation)
        (10.3, 47.6, 0.95, 0.25, 920, 360, 4.3, 0.95, 0.88, 0.36),
        (12.2, 47.9, 1.05, 0.35, 680, 320, 4.6, 0.92, 0.95, 0.35),
        (13.8, 48.0, 0.90, 0.32, 620, 280, 4.8, 0.88, 0.98, 0.34),
        # Central-south mountains
        (13.9, 46.9, 0.85, 0.35, 1650, 560, 3.2, 0.95, 0.65, 0.42),
        (15.0, 47.0, 0.80, 0.35, 1280, 490, 3.8, 0.98, 0.78, 0.38),
        # Eastern basin / Danube lowlands (smaller, dark blue & dark teal)
        (15.6, 48.0, 0.85, 0.36, 440, 220, 4.6, 0.92, 0.98, 0.36),
        (16.4, 47.3, 0.58, 0.42, 340, 180, 5.1, 0.85, 1.08, 0.34),
        (14.8, 46.6, 0.65, 0.26, 980, 390, 4.3, 0.95, 0.86, 0.36),
    ]
    weights_b = [1.0, 1.15, 1.0, 0.85, 1.15, 1.1, 1.15, 1.05, 1.25, 1.0, 0.75]
    inner_path = MplPath(basin_data[0])
    pts_b = _sample_points_in_poly(
        rng, centers_b, weights_b, 225, inner_path,
        (basin_data[0][:, 0].min(), basin_data[0][:, 0].max()),
        (basin_data[0][:, 1].min(), basin_data[0][:, 1].max()),
    )

    # --- Row 1: Panel a (two maps) & Panel b (boxplot) ---
    ax_a1 = fig.add_axes([0.015, 0.675, 0.398, 0.298])
    ax_a2 = fig.add_axes([0.418, 0.670, 0.380, 0.296])
    _draw_map_panel(ax_a1, "wt", "A", world, usa_poly, basin_data, pts_a, blue_ramp, show_elev_legend=False)
    _draw_map_panel(ax_a2, "wt", "B", world, usa_poly, basin_data, pts_b, blue_ramp, show_elev_legend=True)

    # Boxplot b data (n=796)
    n_box = 796
    wt_norm = np.clip(rng.normal(11.9, 3.8, n_box), 3.0, 21.0)
    wt_srhw = np.clip(rng.normal(15.2, 4.9, n_box), 3.8, 26.8)
    wt_arch = np.clip(rng.normal(16.9, 4.6, n_box), 4.0, 28.0)

    ax_b = fig.add_axes([0.854, 0.692, 0.132, 0.168])
    _draw_boxplot_panel(
        ax_b,
        [wt_norm, wt_srhw, wt_arch],
        [blue_ramp[0], blue_ramp[1], blue_ramp[3]],
        ylabel="平均水温 (°C)",
        yticks=[10, 20],
        ylim=(1.5, 29.2),
        xlabels=["常态", "单扰", "复合"],
    )
    _draw_legend_2x2(
        fig, 0.842, 0.888,
        "均值 (复合 − 常态)\n水温 (°C)",
        ["0–3", "3–4", "4–5", ">5"],
        blue_ramp,
    )

    # --- Row 2: Panel c (two maps) & Panel d (boxplot) ---
    ax_c1 = fig.add_axes([0.015, 0.344, 0.398, 0.298])
    ax_c2 = fig.add_axes([0.418, 0.339, 0.380, 0.296])
    _draw_map_panel(ax_c1, "do", "A", world, usa_poly, basin_data, pts_a, teal_ramp, show_elev_legend=False)
    _draw_map_panel(ax_c2, "do", "B", world, usa_poly, basin_data, pts_b, teal_ramp, show_elev_legend=True)

    # Boxplot d data (n=796, with realistic lower outliers)
    def _make_do_series(med, sd, n_out, out_lo, out_hi):
        main = np.clip(rng.normal(med, sd, n_box - n_out), out_hi + 0.3, 12.6)
        outs = rng.uniform(out_lo, out_hi, n_out)
        return np.concatenate([main, outs])

    do_norm = _make_do_series(10.3, 1.05, 38, 3.6, 7.1)
    do_srhw = _make_do_series(9.6, 1.10, 32, 3.2, 6.2)
    do_arch = _make_do_series(9.5, 1.08, 30, 3.1, 6.1)

    ax_d = fig.add_axes([0.854, 0.358, 0.132, 0.168])
    _draw_boxplot_panel(
        ax_d,
        [do_norm, do_srhw, do_arch],
        [teal_ramp[2], teal_ramp[1], teal_ramp[0]],
        ylabel="平均溶解氧 (mg l$^{-1}$)",
        yticks=[2.5, 5.0, 7.5, 10.0, 12.5],
        ylim=(2.0, 13.3),
        xlabels=["常态", "单扰", "复合"],
    )
    _draw_legend_2x2(
        fig, 0.842, 0.556,
        "均值 (常态 − 复合)\n溶解氧 (mg l$^{-1}$)",
        ["<0", "0–0.7", "0.7–1.0", ">1.0"],
        teal_ramp,
    )

    # --- Row 3: Panel e & Panel f (ridgeline densities) ---
    # 4 periods bottom to top: 1981-1990, 1991-2000, 2001-2010, 2011-2019
    period_labels = ["1981–1990", "1991–2000", "2001–2010", "2011–2019"]

    wt_periods = [
        # 1981-1990
        ([
            _mixture_samples(rng, [(11.85, 0.72, 1.0)]),
            _mixture_samples(rng, [(9.2, 0.55, 0.05), (15.1, 0.95, 0.65), (17.0, 1.0, 0.30)]),
            _mixture_samples(rng, [(15.2, 0.85, 0.25), (18.2, 0.85, 0.62), (22.1, 0.65, 0.13)]),
        ], (1.55, 0.56, 0.56)),
        # 1991-2000
        ([
            _mixture_samples(rng, [(11.95, 0.76, 1.0)]),
            _mixture_samples(rng, [(10.1, 0.65, 0.06), (15.3, 1.05, 0.62), (17.2, 1.1, 0.32)]),
            _mixture_samples(rng, [(15.9, 0.90, 0.38), (17.8, 0.95, 0.48), (22.2, 0.65, 0.14)]),
        ], (1.50, 0.58, 0.72)),
        # 2001-2010
        ([
            _mixture_samples(rng, [(12.10, 0.78, 1.0)]),
            _mixture_samples(rng, [(10.2, 0.62, 0.05), (14.8, 1.0, 0.58), (17.2, 1.05, 0.37)]),
            _mixture_samples(rng, [(16.9, 0.82, 0.52), (18.4, 0.80, 0.33), (21.6, 0.68, 0.15)]),
        ], (1.48, 0.72, 0.62)),
        # 2011-2019
        ([
            _mixture_samples(rng, [(12.22, 0.80, 1.0)]),
            _mixture_samples(rng, [(9.8, 0.58, 0.04), (15.8, 0.95, 0.64), (17.8, 0.95, 0.32)]),
            _mixture_samples(rng, [(15.8, 0.88, 0.25), (19.2, 0.88, 0.60), (20.9, 0.62, 0.15)]),
        ], (1.45, 0.84, 0.56)),
    ]

    do_periods = [
        # 1981-1990
        ([
            _mixture_samples(rng, [(10.12, 0.20, 1.0)]),
            _mixture_samples(rng, [(8.55, 0.28, 0.22), (9.28, 0.25, 0.66), (11.00, 0.18, 0.12)]),
            _mixture_samples(rng, [(8.42, 0.26, 0.34), (9.18, 0.26, 0.56), (11.05, 0.15, 0.10)]),
        ], (1.52, 0.60, 0.42)),
        # 1991-2000
        ([
            _mixture_samples(rng, [(10.10, 0.21, 1.0)]),
            _mixture_samples(rng, [(8.45, 0.32, 0.14), (9.46, 0.28, 0.86)]),
            _mixture_samples(rng, [(8.95, 0.30, 0.40), (9.50, 0.26, 0.60)]),
        ], (1.46, 0.62, 0.72)),
        # 2001-2010
        ([
            _mixture_samples(rng, [(10.14, 0.20, 1.0)]),
            _mixture_samples(rng, [(8.68, 0.30, 0.16), (9.45, 0.28, 0.84)]),
            _mixture_samples(rng, [(8.85, 0.28, 0.36), (9.24, 0.24, 0.64)]),
        ], (1.46, 0.60, 0.78)),
        # 2011-2019
        ([
            _mixture_samples(rng, [(10.08, 0.20, 1.0)]),
            _mixture_samples(rng, [(8.60, 0.24, 0.24), (9.26, 0.26, 0.76)]),
            _mixture_samples(rng, [(8.52, 0.28, 0.50), (9.12, 0.24, 0.50)]),
        ], (1.44, 0.82, 0.62)),
    ]

    ax_e = fig.add_axes([0.028, 0.056, 0.426, 0.214])
    y_bases_e = _draw_ridgeline_panel(
        ax_e, wt_periods, ridge_wt_cols,
        xgrid=np.linspace(7.9, 23.2, 500),
        xticks=[8, 12, 16, 20],
        xlim=(7.9, 23.2),
        xlabel="水温 (°C)",
        legend_labels=["常态 水温", "单扰 水温", "复合 水温"],
        legend_anchor=(0.51, 0.96),
    )

    ax_f = fig.add_axes([0.562, 0.056, 0.402, 0.214])
    _draw_ridgeline_panel(
        ax_f, do_periods, ridge_do_cols,
        xgrid=np.linspace(7.68, 11.42, 500),
        xticks=[8, 9, 10, 11],
        xlim=(7.68, 11.42),
        xlabel="溶解氧浓度 (mg l$^{-1}$)",
        legend_labels=["常态 溶氧", "单扰 溶氧", "复合 溶氧"],
        legend_anchor=(0.25, 0.96),
    )

    # Shared period labels centered cleanly between panels e and f
    for row_idx, lbl in enumerate(period_labels):
        _, y_fig = fig.transFigure.inverted().transform(
            ax_e.transData.transform((0.0, y_bases_e[row_idx]))
        )
        fig.text(0.508, y_fig + 0.002, lbl, fontsize=8.1, color="#1F1F1F",
                 ha="center", va="center")

    # --- Panel labels (a, b, c, d, e, f) ---
    fig.text(0.008, 0.974, "a", fontsize=13.0, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.805, 0.876, "b", fontsize=13.0, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.008, 0.642, "c", fontsize=13.0, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.805, 0.543, "d", fontsize=13.0, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.008, 0.264, "e", fontsize=13.0, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.556, 0.264, "f", fontsize=13.0, fontweight="bold", color="#111111", va="top", ha="left")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
