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
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
import numpy as np
from scipy.interpolate import CubicSpline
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
_ROB_X = np.array([
    1.0000, 0.9986, 0.9954, 0.9900, 0.9822, 0.9730, 0.9600, 0.9427, 0.9216, 0.8962,
    0.8679, 0.8350, 0.7986, 0.7597, 0.7186, 0.6732, 0.6213, 0.5722, 0.5322,
])
_ROB_Y = np.array([
    0.0000, 0.0620, 0.1240, 0.1860, 0.2480, 0.3100, 0.3720, 0.4340, 0.4958, 0.5571,
    0.6176, 0.6769, 0.7346, 0.7903, 0.8435, 0.8936, 0.9394, 0.9761, 1.0000,
])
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


def _build_colors():
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        return {
            "regions": {
                "域A": pal[0],
                "域B": pal[1],
                "域C": pal[2],
                "域D": pal[3],
                "域E": pal[4],
            },
            "map_land": "#B8BCBF",
            "edge_dark": "#1D2D44",
            "violin_cov": pal[0],
            "violin_len": pal[3],
            "read_blue": pal[0],
            "ref_grey": "#7E8285",
            "feat_blue": pal[1],
            "feat_yellow": pal[4],
            "added_green": pal[2],
            "geno_fill": matplotlib.colors.to_hex(
                0.55 * np.array(matplotlib.colors.to_rgb(pal[2])) + 0.45 * np.array([1.0, 1.0, 1.0])
            ),
            "badge_bg": "#C3C6CA",
            "header_bg": "#EFEFEF",
        }
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        vals = [matplotlib.colors.to_hex(cm(v)) for v in (0.12, 0.30, 0.50, 0.72, 0.90)]
        return {
            "regions": {
                "域A": vals[0],
                "域B": vals[1],
                "域C": vals[2],
                "域D": vals[3],
                "域E": vals[4],
            },
            "map_land": "#B8BCBF",
            "edge_dark": "#1D2D44",
            "violin_cov": vals[0],
            "violin_len": vals[3],
            "read_blue": vals[0],
            "ref_grey": "#7E8285",
            "feat_blue": vals[1],
            "feat_yellow": vals[4],
            "added_green": vals[2],
            "geno_fill": matplotlib.colors.to_hex(
                0.55 * np.array(matplotlib.colors.to_rgb(vals[2])) + 0.45 * np.array([1.0, 1.0, 1.0])
            ),
            "badge_bg": "#C3C6CA",
            "header_bg": "#EFEFEF",
        }
    return {
        "regions": {
            "域A": "#FFC92C",
            "域B": "#FF4542",
            "域C": "#99F428",
            "域D": "#4BE0F7",
            "域E": "#FF2BF8",
        },
        "map_land": "#B2B4B5",
        "edge_dark": "#1C2E4A",
        "violin_cov": "#3384BE",
        "violin_len": "#41AC42",
        "read_blue": "#1B2E94",
        "ref_grey": "#7E8182",
        "feat_blue": "#72B5E0",
        "feat_yellow": "#FDE147",
        "added_green": "#2C9E37",
        "geno_fill": "#A8E5A2",
        "badge_bg": "#C2C4C6",
        "header_bg": "#ECECEE",
    }


def _draw_graph_backbone(ax, ox, oy, sx, sy, color="#7E8182", lw_thick=6.2, lw_thin=2.6, zorder=2):
    """Draw the signature bubble-and-arch benchmark graph motif."""
    # Main trunks and lower/upper bubble branches
    left_trunk = np.array([[0.00, 0.46], [0.11, 0.46]])
    upper_arm = np.array([[0.11, 0.46], [0.22, 0.72], [0.69, 0.72], [0.80, 0.46]])
    lower_arm = np.array([[0.11, 0.46], [0.23, 0.14], [0.67, 0.14], [0.80, 0.46]])
    right_trunk = np.array([[0.80, 0.46], [1.00, 0.46]])
    arch = np.array([[0.36, 0.72], [0.40, 0.89], [0.51, 0.89], [0.55, 0.72]])

    def _p(arr):
        return ox + arr[:, 0] * sx, oy + arr[:, 1] * sy

    ax.plot(*_p(left_trunk), color=color, lw=lw_thick, solid_capstyle="butt", zorder=zorder)
    ax.plot(*_p(right_trunk), color=color, lw=lw_thick, solid_capstyle="butt", zorder=zorder)
    ax.plot(*_p(lower_arm), color=color, lw=lw_thick, solid_capstyle="round", solid_joinstyle="round", zorder=zorder)
    ax.plot(*_p(upper_arm), color=color, lw=lw_thin, solid_capstyle="round", solid_joinstyle="round", zorder=zorder)
    ax.plot(*_p(arch), color=color, lw=lw_thin * 0.88, solid_capstyle="round", solid_joinstyle="round", zorder=zorder)


def _draw_feature_box(ax, x, y, w, h, label, facecolor, fontsize=6.6, zorder=6):
    rect = Rectangle((x, y), w, h, facecolor=facecolor, edgecolor="#222222", linewidth=0.75, zorder=zorder)
    ax.add_patch(rect)
    ax.text(x + w * 0.5, y + h * 0.49, label, ha="center", va="center",
            fontsize=fontsize, color="#111111", zorder=zorder + 1)


def _draw_node_icon(ax, cx, cy, scale=1.0, color="#32363A"):
    """Clean domain-neutral dual-slot node glyph replacing biological silhouettes."""
    w = 0.0082 * scale
    # Top indicator circle
    ax.add_patch(Circle((cx, cy + 0.032 * scale), radius=0.0046 * scale, facecolor=color, edgecolor="none", zorder=5))
    # Main rounded chassis
    ax.add_patch(FancyBboxPatch(
        (cx - w * 0.55, cy - 0.004 * scale), w * 1.1, 0.029 * scale,
        boxstyle="round,pad=0.001,rounding_size=0.002", facecolor=color, edgecolor="none", zorder=5
    ))
    # Dual bottom pins
    ax.add_patch(Rectangle((cx - w * 0.42, cy - 0.032 * scale), w * 0.30, 0.027 * scale,
                           facecolor=color, edgecolor="none", zorder=5))
    ax.add_patch(Rectangle((cx + w * 0.12, cy - 0.032 * scale), w * 0.30, 0.027 * scale,
                           facecolor=color, edgecolor="none", zorder=5))


def _draw_step_badge(ax, cx, cy, num_str, bg="#C2C4C6", r=0.0145):
    circ = matplotlib.patches.Ellipse(
        (cx, cy), width=r * 2.0, height=r * 2.0 * (12.0 / (6.53 * 0.49)),
        facecolor=bg, edgecolor="#929599", linewidth=0.6, zorder=5
    )
    ax.add_patch(circ)
    ax.text(cx, cy - 0.002, num_str, ha="center", va="center", fontsize=10.5, color="#1A1A1A", zorder=6)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _build_colors()
    rng = np.random.default_rng(202604)

    fig_w, fig_h = 12.0, 6.53
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact AR under bbox_inches="tight"
    fig.text(0.0, 0.0, ".", fontsize=0.5, color="#FFFFFF", alpha=0.004)
    fig.text(1.0, 1.0, ".", fontsize=0.5, color="#FFFFFF", alpha=0.004)

    # Panel letters
    fig.text(0.005, 0.978, "a", fontsize=13.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.654, 0.978, "b", fontsize=13.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.005, 0.492, "c", fontsize=13.5, fontweight="bold", va="top", ha="left", color="#111111")

    # =========================================================================
    # PANEL A: World Map + Node Count Circles + Stacked Region Summary Column
    # =========================================================================
    ax_map = fig.add_axes([0.006, 0.514, 0.568, 0.470])
    ax_map.set_facecolor("#FFFFFF")
    for sp in ax_map.spines.values():
        sp.set_visible(False)
    ax_map.set_xticks([])
    ax_map.set_yticks([])

    world = load_world_lonlat()
    for code, rings in world.items():
        if code == "ATA":
            continue
        for ring in rings:
            px, py = project_robinson(ring[:, 0], ring[:, 1])
            poly = Polygon(
                np.column_stack([px, py]),
                closed=True, facecolor=colors["map_land"], edgecolor=colors["map_land"],
                linewidth=0.35, zorder=1
            )
            ax_map.add_patch(poly)

    ax_map.set_xlim(-1.80, 2.16)
    ax_map.set_ylim(-0.66, 1.20)
    ax_map.set_aspect("equal", adjustable="box")

    # 26 nodes matching exact original cluster counts and non-overlapping geographic layout
    nodes = [
        # (region_key, code, count, lon, lat)
        ("域B", "B01", 34, -103.5, 22.0),
        ("域A", "A01", 36, -85.5, 26.5),
        ("域B", "B02", 42, -65.0, 18.0),
        ("域B", "B03", 44, -77.5, 4.5),
        ("域A", "A02", 46, -59.5, 4.0),
        ("域B", "B04", 44, -74.0, -11.5),
        ("域D", "D01", 36, 20.0, 62.5),
        ("域D", "D02", 41, -8.0, 50.5),
        ("域D", "D03", 37, 13.0, 46.5),
        ("域D", "D04", 40, -6.5, 35.5),
        ("域D", "D05", 35, 16.5, 32.5),
        ("域A", "A03", 33, -17.0, 16.0),
        ("域A", "A04", 39, -3.5, 5.5),
        ("域A", "A05", 48, 15.0, 7.0),
        ("域A", "A06", 37, 12.0, -8.0),
        ("域A", "A07", 36, 30.5, 0.5),
        ("域E", "E01", 40, 60.5, 22.5),
        ("域E", "E02", 39, 80.5, 27.0),
        ("域E", "E03", 37, 68.0, 9.0),
        ("域E", "E04", 43, 84.5, 13.0),
        ("域E", "E05", 40, 79.5, -3.0),
        ("域C", "C01", 37, 117.0, 38.5),
        ("域C", "C02", 32, 139.0, 33.5),
        ("域C", "C03", 39, 103.0, 21.0),
        ("域C", "C04", 41, 118.5, 22.0),
        ("域C", "C05", 43, 108.5, 6.0),
    ]

    r_node = 0.132
    for reg, code, cnt, lon, lat in nodes:
        cx, cy = project_robinson(np.array([lon]), np.array([lat]))
        cx, cy = float(cx[0]), float(cy[0])
        circ = Circle((cx, cy), radius=r_node, facecolor=colors["regions"][reg],
                      edgecolor=colors["edge_dark"], linewidth=1.35, zorder=4)
        ax_map.add_patch(circ)
        txt_col = "#FFFFFF" if reg == "域B" else "#111111"
        ax_map.text(cx, cy + 0.036, code, ha="center", va="center",
                    fontsize=7.9, color=txt_col, zorder=5)
        ax_map.text(cx, cy - 0.044, str(cnt), ha="center", va="center",
                    fontsize=7.7, color=txt_col, zorder=5)

    # Stacked legend summary column right next to map
    ax_leg = fig.add_axes([0.580, 0.514, 0.062, 0.470])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    summary_rows = [
        ("域A", 275),
        ("域B", 164),
        ("域C", 192),
        ("域D", 189),
        ("域E", 199),
    ]
    row_h = 0.160
    gap = 0.038
    y_top = 0.960
    for idx, (reg, total) in enumerate(summary_rows):
        y0 = y_top - (idx + 1) * row_h - idx * gap
        hdr_h = row_h * 0.40
        body_h = row_h * 0.60
        ax_leg.add_patch(Rectangle((0.02, y0 + body_h), 0.96, hdr_h,
                                   facecolor=colors["header_bg"], edgecolor="none", zorder=2))
        ax_leg.add_patch(Rectangle((0.02, y0), 0.96, body_h,
                                   facecolor=colors["regions"][reg], edgecolor="none", zorder=2))
        ax_leg.text(0.50, y0 + body_h + hdr_h * 0.48, reg, ha="center", va="center",
                    fontsize=9.2, color="#111111", zorder=3)
        cnt_col = "#FFFFFF" if reg == "域B" else "#111111"
        ax_leg.text(0.50, y0 + body_h * 0.49, str(total), ha="center", va="center",
                    fontsize=9.4, color=cnt_col, zorder=3)

    # =========================================================================
    # PANEL B: Two Violin Plots (Coverage Multiplier & Sequence Length)
    # =========================================================================
    # Left violin: Coverage multiplier
    cov_main = rng.lognormal(mean=2.76, sigma=0.33, size=800)
    cov_main = np.clip(cov_main, 2.0, 44.0)
    cov_tail = np.concatenate([
        rng.uniform(42.0, 62.0, size=24),
        np.array([109.5, 111.0, 141.5, 142.8]),
    ])
    cov_data = np.concatenate([cov_main, cov_tail])

    ax_v1 = fig.add_axes([0.706, 0.553, 0.120, 0.402])
    ax_v1.set_facecolor("#FFFFFF")
    kde1 = gaussian_kde(cov_data, bw_method=0.14)
    y1_grid = np.linspace(1.0, 146.0, 600)
    d1 = kde1(y1_grid)
    d1 = d1 / d1.max() * 0.36
    # Mask near-zero density segments to recreate authentic discrete upper slivers
    mask1 = d1 > 0.0028
    # Find contiguous runs
    edges1 = np.diff(mask1.astype(int), prepend=0, append=0)
    starts1 = np.where(edges1 == 1)[0]
    ends1 = np.where(edges1 == -1)[0]
    for s, e in zip(starts1, ends1):
        if e - s < 2:
            continue
        ax_v1.fill_betweenx(
            y1_grid[s:e], 1.0 - d1[s:e], 1.0 + d1[s:e],
            facecolor=colors["violin_cov"], edgecolor="#202020", linewidth=0.65, zorder=3
        )
    ax_v1.set_xlim(0.28, 1.72)
    ax_v1.set_ylim(0.0, 151.0)
    ax_v1.set_yticks([0, 50, 100, 150])
    ax_v1.set_yticklabels(["0×", "50×", "100×", "150×"], fontsize=8.8, color="#111111")
    ax_v1.set_xticks([1.0])
    ax_v1.set_xticklabels(["覆盖倍率"], fontsize=9.8, color="#111111")
    ax_v1.set_ylabel("采样覆盖倍率", fontsize=9.8, color="#111111", labelpad=5)
    ax_v1.spines["top"].set_visible(False)
    ax_v1.spines["right"].set_visible(False)
    ax_v1.spines["left"].set_linewidth(0.75)
    ax_v1.spines["bottom"].set_linewidth(0.75)
    ax_v1.tick_params(axis="x", length=0, pad=5)
    ax_v1.tick_params(axis="y", length=3.0, width=0.75)

    # Right violin: Sequence length (N50-like bumpy profile)
    len_parts = [
        rng.normal(12500, 2600, 220),
        rng.normal(17200, 2100, 240),
        rng.normal(21600, 2200, 320),
        rng.normal(26500, 2400, 180),
        rng.normal(31800, 2100, 110),
        rng.normal(37000, 1900, 65),
        rng.normal(42200, 1800, 30),
        np.array([46500, 47200, 50800, 51300, 53600, 54100]),
    ]
    len_data = np.clip(np.concatenate(len_parts), 5500, 55000)

    ax_v2 = fig.add_axes([0.873, 0.553, 0.120, 0.402])
    ax_v2.set_facecolor("#FFFFFF")
    kde2 = gaussian_kde(len_data, bw_method=0.078)
    y2_grid = np.linspace(4500.0, 55200.0, 600)
    d2 = kde2(y2_grid)
    d2 = d2 / d2.max() * 0.36
    mask2 = d2 > 0.0042
    edges2 = np.diff(mask2.astype(int), prepend=0, append=0)
    starts2 = np.where(edges2 == 1)[0]
    ends2 = np.where(edges2 == -1)[0]
    for s, e in zip(starts2, ends2):
        if e - s < 2:
            continue
        ax_v2.fill_betweenx(
            y2_grid[s:e], 1.0 - d2[s:e], 1.0 + d2[s:e],
            facecolor=colors["violin_len"], edgecolor="#202020", linewidth=0.65, zorder=3
        )
    ax_v2.set_xlim(0.28, 1.72)
    ax_v2.set_ylim(0.0, 56500.0)
    ax_v2.set_yticks([0, 10000, 20000, 30000, 40000, 50000])
    ax_v2.set_yticklabels(["0k", "10k", "20k", "30k", "40k", "50k"], fontsize=8.8, color="#111111")
    ax_v2.set_xticks([1.0])
    ax_v2.set_xticklabels(["中位长度"], fontsize=9.8, color="#111111")
    ax_v2.set_ylabel("序列长度 (单位)", fontsize=9.8, color="#111111", labelpad=5)
    ax_v2.spines["top"].set_visible(False)
    ax_v2.spines["right"].set_visible(False)
    ax_v2.spines["left"].set_linewidth(0.75)
    ax_v2.spines["bottom"].set_linewidth(0.75)
    ax_v2.tick_params(axis="x", length=0, pad=5)
    ax_v2.tick_params(axis="y", length=3.0, width=0.75)

    # =========================================================================
    # PANEL C: 5-Step Benchmark Graph Fusion & Joint Typing Pipeline
    # =========================================================================
    ax_c = fig.add_axes([0.00, 0.00, 1.00, 0.490])
    ax_c.set_xlim(0.0, 1.0)
    ax_c.set_ylim(0.0, 1.0)
    ax_c.axis("off")

    rb = colors["read_blue"]
    rg = colors["ref_grey"]
    fb = colors["feat_blue"]
    fy = colors["feat_yellow"]
    ag = colors["added_green"]
    gf = colors["geno_fill"]
    bb = colors["badge_bg"]

    # --- STEP 1: Map to linear references and benchmark graph ---
    _draw_step_badge(ax_c, 0.017, 0.870, "1", bg=bb)
    ax_c.text(0.041, 0.872, "映射至线性基准与\n多源基准图谱", fontsize=9.2, va="center", ha="left",
              color="#111111", linespacing=1.22)

    ax_c.text(0.006, 0.742, "线性基准 A 与 B", fontsize=8.4, color="#111111", va="center", ha="left")
    ax_c.add_patch(Rectangle((0.006, 0.678), 0.214, 0.030, facecolor=rg, edgecolor="none", zorder=2))

    read_segs = [
        (0.009, 0.642, 0.048), (0.064, 0.642, 0.062), (0.132, 0.642, 0.061),
        (0.025, 0.617, 0.061), (0.092, 0.617, 0.056), (0.154, 0.617, 0.061),
        (0.010, 0.592, 0.064), (0.080, 0.592, 0.058), (0.144, 0.592, 0.070),
        (0.026, 0.567, 0.058), (0.090, 0.567, 0.060), (0.156, 0.567, 0.056),
    ]
    for rx, ry, rw in read_segs:
        ax_c.plot([rx, rx + rw], [ry, ry], color=rb, lw=2.0, solid_capstyle="butt", zorder=3)

    ax_c.text(0.006, 0.452, "基准图谱 G0", fontsize=8.4, color="#111111", va="center", ha="left")
    _draw_graph_backbone(ax_c, 0.006, 0.145, 0.223, 0.295, color=rg, lw_thick=6.2, lw_thin=2.6)

    # Reads mapped along the graph contours in Step 1
    g1_reads = [
        [[0.028, 0.345], [0.058, 0.380], [0.082, 0.380]],
        [[0.082, 0.400], [0.096, 0.422], [0.119, 0.422], [0.134, 0.385]],
        [[0.078, 0.365], [0.140, 0.365]],
        [[0.172, 0.348], [0.184, 0.298], [0.214, 0.298]],
        [[0.016, 0.242], [0.044, 0.168], [0.105, 0.168]],
        [[0.085, 0.154], [0.152, 0.154], [0.181, 0.228]],
        [[0.182, 0.248], [0.206, 0.248]],
        [[0.176, 0.218], [0.194, 0.218]],
    ]
    for pts in g1_reads:
        arr = np.asarray(pts)
        ax_c.plot(arr[:, 0], arr[:, 1], color=rb, lw=1.7, solid_capstyle="round", solid_joinstyle="round", zorder=4)

    # Legend items under Step 1
    ax_c.plot([0.008, 0.032], [0.033, 0.033], color=rb, lw=2.3, zorder=3)
    ax_c.text(0.038, 0.033, "观测片段", fontsize=8.4, va="center", ha="left", color="#111111")
    ax_c.add_patch(Rectangle((0.084, 0.023), 0.028, 0.020, facecolor=rg, edgecolor="none", zorder=3))
    ax_c.text(0.119, 0.033, "基准（线性或图结构）", fontsize=8.4, va="center", ha="left", color="#111111")

    # --- STEP 2: Identify structural variation features ---
    _draw_step_badge(ax_c, 0.264, 0.870, "2", bg=bb)
    ax_c.text(0.287, 0.872, "识别结构差异特征", fontsize=9.2, va="center", ha="left", color="#111111")

    ax_c.text(0.300, 0.742, "线性基准 A 与 B", fontsize=8.4, color="#111111", va="center", ha="left")
    ax_c.add_patch(Rectangle((0.300, 0.678), 0.214, 0.030, facecolor=rg, edgecolor="none", zorder=2))

    # Algorithm A & B labels + small blue triangles
    ax_c.text(0.286, 0.642, "算法A", fontsize=7.6, va="center", ha="right", color="#111111")
    ax_c.add_patch(Polygon([[0.288, 0.660], [0.298, 0.642], [0.288, 0.624]], closed=True, facecolor=fb, edgecolor="none"))
    ax_c.text(0.286, 0.568, "算法B", fontsize=7.6, va="center", ha="right", color="#111111")
    ax_c.add_patch(Polygon([[0.288, 0.586], [0.298, 0.568], [0.288, 0.550]], closed=True, facecolor=fb, edgecolor="none"))

    bw, bh = 0.022, 0.038
    for bx, lab in [(0.305, "f1"), (0.338, "f2"), (0.427, "f3"), (0.460, "f4"), (0.491, "f5")]:
        _draw_feature_box(ax_c, bx, 0.623, bw, bh, lab, fb)
    for bx, lab in [(0.305, "f1"), (0.338, "f2"), (0.382, "f6"), (0.460, "f4"), (0.491, "f5")]:
        _draw_feature_box(ax_c, bx, 0.549, bw, bh, lab, fb)

    ax_c.text(0.300, 0.452, "基准图谱 G0", fontsize=8.4, color="#111111", va="center", ha="left")
    _draw_graph_backbone(ax_c, 0.294, 0.145, 0.223, 0.295, color=rg, lw_thick=6.2, lw_thin=2.6)

    # Algorithm C label + yellow triangle + yellow feature boxes
    ax_c.text(0.286, 0.220, "算法C", fontsize=7.6, va="center", ha="right", color="#111111")
    ax_c.add_patch(Polygon([[0.288, 0.238], [0.298, 0.220], [0.288, 0.202]], closed=True, facecolor=fy, edgecolor="none"))
    for bx, by, lab in [
        (0.300, 0.201, "f1"),
        (0.391, 0.302, "f6"),
        (0.357, 0.118, "f2"),
        (0.436, 0.118, "f3"),
        (0.480, 0.203, "f4"),
        (0.506, 0.203, "f5"),
    ]:
        _draw_feature_box(ax_c, bx, by, bw, bh, lab, fy)

    # Legend under Step 2
    _draw_feature_box(ax_c, 0.335, 0.015, 0.018, 0.035, "f#", "#F2F2F2", fontsize=6.4)
    ax_c.text(0.360, 0.033, "结构差异特征", fontsize=8.4, va="center", ha="left", color="#111111")

    # --- STEP 3: Create pseudo-haplotypes ---
    _draw_step_badge(ax_c, 0.556, 0.870, "3", bg=bb)
    ax_c.text(0.580, 0.872, "构建伪分型基准", fontsize=9.2, va="center", ha="left", color="#111111")
    ax_c.text(0.543, 0.742, "线性基准 B", fontsize=8.4, color="#111111", va="center", ha="left")

    ax_c.add_patch(Rectangle((0.543, 0.678), 0.138, 0.025, facecolor=rg, edgecolor="none", zorder=2))
    _draw_feature_box(ax_c, 0.551, 0.671, 0.020, 0.039, "f1", fb)
    _draw_feature_box(ax_c, 0.638, 0.671, 0.020, 0.039, "f6", fb)

    ax_c.add_patch(Rectangle((0.543, 0.598), 0.194, 0.025, facecolor=rg, edgecolor="none", zorder=2))
    _draw_feature_box(ax_c, 0.560, 0.591, 0.020, 0.039, "f2", fy)
    _draw_feature_box(ax_c, 0.642, 0.591, 0.020, 0.039, "f3", fb)
    _draw_feature_box(ax_c, 0.674, 0.591, 0.020, 0.039, "f4", fb)
    _draw_feature_box(ax_c, 0.699, 0.591, 0.020, 0.039, "f5", fy)

    # --- STEP 4: Construct augmented graph ---
    _draw_step_badge(ax_c, 0.556, 0.514, "4", bg=bb)
    ax_c.text(0.580, 0.516, "构建增强型图谱", fontsize=9.2, va="center", ha="left", color="#111111")
    ax_c.text(0.543, 0.422, "增强图谱 G0+966", fontsize=8.4, color="#111111", va="center", ha="left")

    gx4, gy4, gs4x, gs4y = 0.538, 0.125, 0.221, 0.285
    _draw_graph_backbone(ax_c, gx4, gy4, gs4x, gs4y, color=rg, lw_thick=5.8, lw_thin=2.4)
    # Green added sequences on Step 4
    green_paths_rel = [
        np.array([[0.045, 0.46], [0.068, 0.36], [0.095, 0.36], [0.112, 0.46]]),
        np.array([[0.52, 0.72], [0.54, 0.80], [0.60, 0.80], [0.62, 0.72]]),
        np.array([[0.61, 0.14], [0.64, 0.24], [0.68, 0.24], [0.71, 0.19]]),
        np.array([[0.77, 0.51], [0.80, 0.59], [0.97, 0.59]]),
    ]
    for gp in green_paths_rel:
        ax_c.plot(gx4 + gp[:, 0] * gs4x, gy4 + gp[:, 1] * gs4y, color=ag, lw=2.3,
                  solid_capstyle="round", solid_joinstyle="round", zorder=4)

    # Legend under Step 4
    ax_c.plot([0.542, 0.547, 0.556, 0.561], [0.043, 0.021, 0.021, 0.043],
              color=ag, lw=2.3, solid_capstyle="round", solid_joinstyle="round", zorder=3)
    ax_c.text(0.568, 0.033, "新增路径片段", fontsize=8.4, va="center", ha="left", color="#111111")

    # --- STEP 5: Augmented graph-based joint typing ---
    _draw_step_badge(ax_c, 0.784, 0.870, "5", bg=bb)
    ax_c.text(0.807, 0.872, "基于增强图谱的\n联合分型解析", fontsize=9.2, va="center", ha="left",
              color="#111111", linespacing=1.22)
    ax_c.text(0.774, 0.742, "增强图谱 G0+966", fontsize=8.4, color="#111111", va="center", ha="left")

    gx5, gy5, gs5x, gs5y = 0.770, 0.440, 0.223, 0.285
    _draw_graph_backbone(ax_c, gx5, gy5, gs5x, gs5y, color=rg, lw_thick=5.8, lw_thin=2.4)
    for gp in green_paths_rel:
        ax_c.plot(gx5 + gp[:, 0] * gs5x, gy5 + gp[:, 1] * gs5y, color=ag, lw=2.2,
                  solid_capstyle="round", solid_joinstyle="round", zorder=4)
    # Blue reads overlaid on Step 5 augmented graph
    g5_reads = [
        [[0.04, 0.32], [0.12, 0.32], [0.17, 0.46]],
        [[0.08, 0.54], [0.14, 0.54], [0.22, 0.78], [0.32, 0.78]],
        [[0.40, 0.81], [0.47, 0.96], [0.55, 0.96], [0.61, 0.80]],
        [[0.55, 0.84], [0.64, 0.84], [0.71, 0.67]],
        [[0.31, 0.19], [0.34, 0.28], [0.43, 0.28], [0.46, 0.19]],
        [[0.75, 0.63], [0.94, 0.63]],
        [[0.72, 0.27], [0.80, 0.37], [0.96, 0.37]],
        [[0.80, 0.31], [0.95, 0.31]],
    ]
    for pts in g5_reads:
        arr = np.asarray(pts)
        ax_c.plot(gx5 + arr[:, 0] * gs5x, gy5 + arr[:, 1] * gs5y, color=rb, lw=1.45,
                  solid_capstyle="round", solid_joinstyle="round", zorder=5)

    # Downward triangle + phasing text
    ax_c.add_patch(Polygon([[0.847, 0.415], [0.867, 0.415], [0.857, 0.388]],
                           closed=True, facecolor=gf, edgecolor="#75AA70", linewidth=0.5))
    ax_c.text(0.873, 0.402, "联合分型与定相", fontsize=8.4, va="center", ha="left", color="#111111")

    # 3 node typing rows (c1 / c2)
    rows_data = [
        (0.328, ["f1", "f2", None, "f3", "f4", None], [None, "f2", None, None, "f4", "f5"]),
        (0.226, ["f1", None, None, None, "f4", None], ["f1", "f2", "f6", None, "f4", "f5"]),
        (0.124, [None, "f2", None, "f3", "f4", "f5"], [None, "f2", "f6", None, "f4", "f5"]),
    ]
    col_xs = [0.821, 0.846, 0.871, 0.896, 0.922, 0.947]
    for y_mid, c1_vals, c2_vals in rows_data:
        _draw_node_icon(ax_c, 0.788, y_mid, scale=1.05, color="#303438")
        ax_c.text(0.808, y_mid + 0.022, "c1", fontsize=7.6, va="center", ha="center", color="#111111")
        ax_c.text(0.808, y_mid - 0.022, "c2", fontsize=7.6, va="center", ha="center", color="#111111")
        for cx, lab in zip(col_xs, c1_vals):
            if lab is not None:
                _draw_feature_box(ax_c, cx, y_mid + 0.004, 0.020, 0.036, lab, gf, fontsize=6.4)
        for cx, lab in zip(col_xs, c2_vals):
            if lab is not None:
                _draw_feature_box(ax_c, cx, y_mid - 0.040, 0.020, 0.036, lab, gf, fontsize=6.4)

    # Legend under Step 5
    ax_c.text(0.772, 0.033, "c1/2", fontsize=8.4, va="center", ha="left", color="#111111", fontweight="bold")
    ax_c.text(0.804, 0.033, "分型通道", fontsize=8.4, va="center", ha="left", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
