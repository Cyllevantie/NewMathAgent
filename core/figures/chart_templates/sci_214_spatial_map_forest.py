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
from matplotlib.patches import FancyArrowPatch
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# =============================================================================
# Offline Natural Earth 110m world polygons (inlined for 100% standalone use)
# =============================================================================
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
    1.0000, 0.9986, 0.9954, 0.9900, 0.9822, 0.9730, 0.9600, 0.9427, 0.9216,
    0.8962, 0.8679, 0.8350, 0.7986, 0.7597, 0.7186, 0.6732, 0.6213, 0.5722, 0.5322,
])
_ROB_Y = np.array([
    0.0000, 0.0620, 0.1240, 0.1860, 0.2480, 0.3100, 0.3720, 0.4340, 0.4958,
    0.5571, 0.6176, 0.6769, 0.7346, 0.7903, 0.8435, 0.8936, 0.9394, 0.9761, 1.0000,
])
_CS_X = CubicSpline(_ROB_LATS, _ROB_X, bc_type="natural")
_CS_Y = CubicSpline(_ROB_LATS, _ROB_Y, bc_type="natural")


def project_robinson(lons: np.ndarray, lats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    al = np.clip(np.abs(lats), 0.0, 90.0)
    return 0.8487 * _CS_X(al) * np.deg2rad(lons), 1.3523 * _CS_Y(al) * np.sign(lats)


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


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.uint8)


def _ellipse_mask(lon: np.ndarray, lat: np.ndarray, c_lon: float, c_lat: float, rx: float, ry: float, angle: float = 0.0) -> np.ndarray:
    dx = lon - c_lon
    dy = lat - c_lat
    ca, sa = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
    xr = dx * ca + dy * sa
    yr = -dx * sa + dy * ca
    return (xr / rx) ** 2 + (yr / ry) ** 2 <= 1.0


def _build_map_rgba(
    world: dict[str, list[np.ndarray]],
    c_nm: str,
    c_myc: str,
    c_ns: str,
    c_ni: str,
) -> tuple[np.ndarray, list[float]]:
    """Build a crisp Natural Earth 110m world map raster in Robinson projection."""
    xmax = float(project_robinson(np.array([180.0]), np.array([0.0]))[0][0])
    ymax = float(project_robinson(np.array([0.0]), np.array([90.0]))[1][0])
    extent = [-xmax, xmax, -ymax, ymax]

    # High-resolution raster canvas matching Robinson aspect
    W, H = 1600, int(round(1600 * (2 * ymax) / (2 * xmax)))

    def _to_px(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        px = (x - extent[0]) / (extent[1] - extent[0]) * (W - 1)
        py = (extent[3] - y) / (extent[3] - extent[2]) * (H - 1)
        return np.column_stack([px, py])

    # Build land mask & country-level masks via PIL
    land_img = Image.new("L", (W, H), 0)
    land_draw = ImageDraw.Draw(land_img)
    greenland_img = Image.new("L", (W, H), 0)
    gl_draw = ImageDraw.Draw(greenland_img)

    # Geographic lon/lat grid mapped from Robinson inverse via dense lookup
    # Even simpler and exact: rasterize a lon-lat plate (1440 x 720) for class/hatch masks,
    # then sample into Robinson pixels using exact vectorized Robinson inverse (Newton)!
    rx_grid = np.linspace(extent[0], extent[1], W)[None, :]
    ry_grid = np.linspace(extent[3], extent[2], H)[:, None]

    # Exact fast inverse Robinson: interpolate latitude from Y, then divide by X factor
    _fine_lat = np.linspace(-90.0, 90.0, 1801)
    _, _fine_ry = project_robinson(np.zeros_like(_fine_lat), _fine_lat)
    _fine_rx_scale = 0.8487 * _CS_X(np.abs(_fine_lat)) * (np.pi / 180.0)
    lat_map = np.interp(ry_grid[:, 0], _fine_ry, _fine_lat)[:, None]
    rx_scale = np.interp(lat_map[:, 0], _fine_lat, _fine_rx_scale)[:, None]
    lon_map = np.where(np.abs(rx_scale) > 1e-6, rx_grid / np.maximum(rx_scale, 1e-6), 999.0)
    inside_globe = np.abs(lon_map) <= 180.0
    lat_full = np.broadcast_to(lat_map, (H, W))
    lon_full = np.where(inside_globe, lon_map, 0.0)

    # Country code masks for exact coastlines/borders
    def _mask_codes(codes: set[str]) -> np.ndarray:
        img = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(img)
        for code in codes:
            for ring in world.get(code, []):
                px, py = project_robinson(ring[:, 0], ring[:, 1])
                pts = [tuple(p) for p in _to_px(px, py)]
                if len(pts) >= 3:
                    d.polygon(pts, fill=255)
        return np.array(img) > 127

    for code, rings in world.items():
        if code == "ATA":
            continue
        for ring in rings:
            px, py = project_robinson(ring[:, 0], ring[:, 1])
            pts = [tuple(p) for p in _to_px(px, py)]
            if len(pts) >= 3:
                if code == "GRL":
                    gl_draw.polygon(pts, fill=255)
                else:
                    land_draw.polygon(pts, fill=255)

    land = np.array(land_img) > 127
    greenland = np.array(greenland_img) > 127

    # Deterministic smooth perturbation for realistic natural biome borders
    rng_noise = (
        0.9 * np.sin(lon_full * 0.19) * np.cos(lat_full * 0.27)
        + 0.6 * np.sin(lon_full * 0.43 + 1.2) * np.sin(lat_full * 0.38 - 0.5)
        + 0.35 * np.cos(lon_full * 0.87 - lat_full * 0.65)
    )
    ln = lon_full + rng_noise * 2.2
    lt = lat_full + rng_noise * 1.4

    # Initialize class map: 0=ocean/white, 1=NM(navy), 2=Myc(pink), 3=NS(gray), 4=Not included(light gray)
    cls = np.zeros((H, W), dtype=np.uint8)
    cls[land] = 4  # default light gray

    # --- North America ---
    m_can = _mask_codes({"CAN"})
    m_usa = _mask_codes({"USA"})
    m_mex = _mask_codes({"MEX", "GTM", "BLZ", "HND", "SLV", "NIC", "CRI", "PAN"})
    cls[m_can] = 2  # boreal/temperate Myc
    cls[m_usa] = 2  # eastern US Myc
    # Western/Central US plains + Rockies + SW US = NM
    nm_us = m_usa & (
        _ellipse_mask(ln, lt, -104, 41, 16, 12.5, -18)
        | _ellipse_mask(ln, lt, -112, 37, 10, 9.0, 12)
        | _ellipse_mask(ln, lt, -99, 34, 8, 7.0, 5)
    ) & (ln < -92 + rng_noise * 1.8)
    cls[nm_us] = 1
    # Alaska = mostly pink
    cls[m_usa & (ln < -130)] = 2
    # Mexico & Central America: northern NM, central/south NS
    cls[m_mex] = 3
    cls[m_mex & (lt > 25 + rng_noise * 1.5)] = 1
    cls[m_mex & _ellipse_mask(ln, lt, -101, 20, 4.5, 3.5)] = 3
    cls[m_mex & (lt < 14)] = 3
    # Caribbean
    m_carib = _mask_codes({"CUB", "HTI", "DOM", "JAM", "PRI", "BHS"})
    cls[m_carib] = 3

    # --- South America ---
    m_sa = _mask_codes({"BRA", "ARG", "CHL", "PER", "COL", "VEN", "ECU", "BOL", "PRY", "URY", "GUY", "SUR", "GUF"})
    cls[m_sa] = 3  # Amazonia/Brazil default NS gray
    # Dry Chaco / Cerrado / Andes / Patagonia = NM
    nm_sa = m_sa & (
        _ellipse_mask(ln, lt, -67, -38, 10, 19, 10)
        | _ellipse_mask(ln, lt, -63, -24, 9, 11, 18)
        | _ellipse_mask(ln, lt, -71, -18, 5, 11, -22)
        | _ellipse_mask(ln, lt, -43, -12, 6, 8, 25)
    )
    cls[nm_sa] = 1
    # Small Myc strip along southern Brazil coast & southern Andes tip
    cls[m_sa & _ellipse_mask(ln, lt, -47, -23, 5.5, 6.0, -35)] = 2
    cls[m_sa & _ellipse_mask(ln, lt, -72, -46, 3.2, 6.5, 0)] = 2
    # Eastern tip Brazil slightly light gray / not included patches
    cls[m_sa & _ellipse_mask(ln, lt, -45, -6, 6, 5)] = 4

    # --- Europe ---
    m_eur = _mask_codes({
        "GBR", "IRL", "FRA", "ESP", "PRT", "DEU", "POL", "ITA", "CHE", "AUT", "NLD", "BEL", "LUX",
        "DNK", "NOR", "SWE", "FIN", "ISL", "CZE", "SVK", "HUN", "ROU", "BGR", "GRC", "HRV", "SVN",
        "SRB", "BIH", "MNE", "ALB", "MKD", "UKR", "BLR", "LTU", "LVA", "EST", "MDA",
    })
    cls[m_eur] = 2  # Europe mostly Myc pink
    # Mediterranean dry pockets slightly NM/NS
    cls[m_eur & _ellipse_mask(ln, lt, -4, 39.5, 4.5, 3.0)] = 1
    cls[m_eur & _ellipse_mask(ln, lt, 16, 40.5, 2.2, 2.2)] = 2
    cls[m_eur & _ellipse_mask(ln, lt, 35, 47.0, 9.0, 3.8, -5)] = 1  # Ukrainian steppe

    # --- Russia & Central Asia & Middle East ---
    m_rus = _mask_codes({"RUS"})
    cls[m_rus] = 2  # Boreal/Taiga Russia = pink
    # Southern Siberian steppe / Caspian / Caucasus = NM
    nm_rus = m_rus & (
        _ellipse_mask(ln, lt, 62, 51, 22, 7.5, -5)
        | _ellipse_mask(ln, lt, 95, 53, 18, 8.0, 8)
        | _ellipse_mask(ln, lt, 45, 47, 10, 5.5, 0)
    )
    cls[nm_rus] = 1

    m_ca = _mask_codes({"KAZ", "UZB", "TKM", "KGZ", "TJK", "MNG", "AFG", "PAK", "IRN", "IRQ", "SAU", "YEM", "OMN", "ARE", "QAT", "KWT", "JOR", "SYR", "ISR", "PSE", "LBN", "TUR", "ARM", "GEO", "AZE"})
    cls[m_ca] = 1  # Drylands/steppes/deserts = NM navy
    # Anatolian/Black Sea coast strip pink
    cls[m_ca & _ellipse_mask(ln, lt, 33, 41, 8, 2.2)] = 2

    # --- Africa ---
    m_afr = _mask_codes({
        "MAR", "DZA", "TUN", "LBY", "EGY", "ESH", "MRT", "MLI", "NER", "TCD", "SDN", "SSD",
        "ERI", "ETH", "DJI", "SOM", "SEN", "GMB", "GNB", "GIN", "SLE", "LBR", "CIV", "GHA",
        "TGO", "BEN", "NGA", "CMR", "CAF", "GNQ", "GAB", "COG", "COD", "UGA", "KEN", "TZA",
        "RWA", "BDI", "AGO", "ZMB", "MWI", "MOZ", "ZWE", "BWA", "NAM", "ZAF", "LSO", "SWZ", "MDG",
    })
    cls[m_afr] = 1  # Majority of Africa = NM navy
    # Central/West Africa tropical moist forests = NS gray
    ns_afr = m_afr & (
        _ellipse_mask(ln, lt, 16, 2.5, 11.5, 7.0, 0)
        | _ellipse_mask(ln, lt, -6, 7.5, 7.5, 3.8, -10)
        | _ellipse_mask(ln, lt, 22, -2, 8.5, 6.5, 15)
    )
    cls[ns_afr] = 3
    # Madagascar: mostly NS gray with eastern edge pink
    m_mdg = _mask_codes({"MDG"})
    cls[m_mdg] = 3
    cls[m_mdg & (ln > 47.0)] = 2
    # South Africa cape coast tiny pink sliver
    cls[m_afr & _ellipse_mask(ln, lt, 19.5, -34.2, 3.2, 1.5)] = 2
    # Equatorial Guinea/coast small pink speck
    cls[m_afr & _ellipse_mask(ln, lt, 32, 0.5, 3.0, 3.0)] = 3

    # --- South, East & Southeast Asia ---
    m_ind = _mask_codes({"IND", "NPL", "BTN", "BGD", "LKA"})
    cls[m_ind] = 3
    cls[m_ind & _ellipse_mask(ln, lt, 76, 27, 6.5, 5.5)] = 1  # NW India arid
    cls[m_ind & _ellipse_mask(ln, lt, 79, 21, 5.5, 5.0)] = 4  # Central India light gray
    cls[m_ind & (lt < 11)] = 3

    m_chn = _mask_codes({"CHN", "TWN", "PRK", "KOR", "JPN"})
    cls[m_chn] = 1  # Western/Northern China, Tibet, Xinjiang = NM
    # Eastern/Southern China, Korea, Japan = Myc pink or NS
    cls[m_chn & (ln > 113 + rng_noise * 2.0) & (lt > 27)] = 2
    cls[m_chn & (ln > 106 + rng_noise * 2.0) & (lt <= 27)] = 3
    cls[m_chn & _ellipse_mask(ln, lt, 127, 39, 7, 6)] = 2  # Korea/NE China
    cls[_mask_codes({"JPN", "PRK", "KOR"})] = 2
    cls[_mask_codes({"TWN"})] = 3

    m_sea = _mask_codes({"MMR", "THA", "LAO", "VNM", "KHM", "MYS", "IDN", "PHL", "BRN", "PNG", "TLS"})
    cls[m_sea] = 3  # SE Asia tropical forests = NS gray
    cls[m_sea & _ellipse_mask(ln, lt, 114, 1, 5, 4)] = 3
    cls[m_sea & _ellipse_mask(ln, lt, 122, -4, 4, 3)] = 4

    # --- Australia & New Zealand ---
    m_aus = _mask_codes({"AUS"})
    cls[m_aus] = 1  # Outback/interior = NM navy
    # SW, SE coastal belts & Tasmania = Myc pink
    cls[m_aus & _ellipse_mask(ln, lt, 116, -33.5, 5.2, 3.2, -25)] = 2
    cls[m_aus & _ellipse_mask(ln, lt, 148, -35.5, 5.5, 4.2, 25)] = 2
    cls[m_aus & _ellipse_mask(ln, lt, 152, -26.5, 3.0, 5.0, -10)] = 2
    cls[m_aus & _ellipse_mask(ln, lt, 146, -42.2, 3.5, 2.5)] = 2
    # Northern tropical tip NS
    cls[m_aus & _ellipse_mask(ln, lt, 134, -12.5, 6.5, 2.8)] = 3
    cls[m_aus & _ellipse_mask(ln, lt, 144, -14.5, 3.0, 3.5)] = 3

    m_nzl = _mask_codes({"NZL"})
    cls[m_nzl] = 2

    # Build RGB image from class map
    rgb = np.full((H, W, 3), 255, dtype=np.uint8)
    col_map = {
        1: _hex_to_rgb(c_nm),
        2: _hex_to_rgb(c_myc),
        3: _hex_to_rgb(c_ns),
        4: _hex_to_rgb(c_ni),
    }
    for k, col in col_map.items():
        rgb[cls == k] = col

    # Subtle Greenland outline fill (very faint pink/white stipple like reference)
    yy, xx = np.indices((H, W))
    gl_hatch = ((xx + yy) % 6) < 2
    rgb[greenland & gl_hatch] = (0.28 * col_map[2] + 0.72 * 255).astype(np.uint8)

    # Characteristic diagonal white hatching over uncertain/mixed zones matching Fig 2a:
    # - Sahara & Arabian peninsula, Sahel, NE Africa
    # - Amazonia & Brazil interior
    # - Far northern Canada & northern Siberia (pink/white subtle hatching)
    # - Patches of SE Asia (Borneo/Sumatra), India, NW Australia
    hatch_pattern = ((xx + yy) % 6) < 2
    hatch_region = land & (
        # Sahara / North Africa / Arabia / Iran / Iraq
        _ellipse_mask(ln, lt, 12, 23, 25, 11, -3)
        | _ellipse_mask(ln, lt, 45, 22, 16, 11, -18)
        | _ellipse_mask(ln, lt, 24, 10, 12, 7, 10)
        # Central/East Africa border hatch
        | _ellipse_mask(ln, lt, 28, -9, 10, 8, -12)
        # Amazonia & central South America
        | _ellipse_mask(ln, lt, -58, -10, 16, 13, 18)
        | _ellipse_mask(ln, lt, -56, -24, 11, 8, -10)
        # Northern Canada / Hudson Bay / far north Siberia
        | (m_can & (lt > 57 + rng_noise * 2.0))
        | (m_rus & (lt > 64 + rng_noise * 2.0))
        # Central India / SE Asia Borneo
        | (m_ind & _ellipse_mask(ln, lt, 80, 22, 7, 5))
        | (m_sea & _ellipse_mask(ln, lt, 114, 1, 7, 5))
        # Southern Australia interior band
        | (m_aus & _ellipse_mask(ln, lt, 134, -29, 10, 5, 25))
    )
    hatch_apply = hatch_region & hatch_pattern
    # Blend hatch toward pale white-gray depending on underlying color
    rgb_f = rgb.astype(np.float32)
    rgb_f[hatch_apply] = rgb_f[hatch_apply] * 0.25 + 255.0 * 0.75
    rgb = np.clip(rgb_f, 0, 255).astype(np.uint8)

    # Combine into RGBA (transparent outside land so graticules stay clean behind oceans)
    alpha = np.where(land | greenland, 255, 0).astype(np.uint8)
    rgba = np.dstack([rgb, alpha])
    return rgba, extent


def _resolve_colors() -> dict[str, str]:
    recolor_on = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )
    if recolor_on:
        cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
        pal = get_palette("auto")
        if cmap_name:
            cm = plt.get_cmap(cmap_name)
            return {
                "nm": matplotlib.colors.to_hex(cm(0.18)),
                "myc": matplotlib.colors.to_hex(cm(0.82)),
                "am": matplotlib.colors.to_hex(cm(0.56)),
                "em": matplotlib.colors.to_hex(cm(0.42)),
                "ns": matplotlib.colors.to_hex(cm(0.68)),
                "ni": "#D8DEE6",
                "native": matplotlib.colors.to_hex(cm(0.12)),
                "nonnative": matplotlib.colors.to_hex(cm(0.75)),
            }
        # Discrete palette recolor (e.g. NMA_FIG_PALETTE=npg)
        while len(pal) < 6:
            pal = list(pal) + ["#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#E64B35"]
        return {
            "nm": pal[1] if len(pal) > 1 else pal[0],
            "myc": pal[0],
            "am": pal[2] if len(pal) > 2 else pal[0],
            "em": pal[3] if len(pal) > 3 else pal[2],
            "ns": pal[4] if len(pal) > 4 else "#7F7F7F",
            "ni": "#DCE0E5",
            "native": pal[1] if len(pal) > 1 else "#2B2B2B",
            "nonnative": pal[0],
        }
    return {
        "nm": "#0B2D5C",
        "myc": "#F7C3E0",
        "am": "#CC8B14",
        "em": "#8C8420",
        "ns": "#7F7F7F",
        "ni": "#D8D8D8",
        "native": "#2B2B2B",
        "nonnative": "#B8B8B8",
    }


def _draw_top_arrows(
    ax: plt.Axes,
    left_label: str,
    right_label: str,
    left_color: str,
    right_color: str,
    x_zero: float,
    x_min: float,
    x_max: float,
) -> None:
    """Draw the bidirectional comparison arrows sitting neatly above panels c/d/e."""
    y_arrow = 1.035
    x0_frac = (x_zero - x_min) / (x_max - x_min)
    span_l = max(x0_frac - 0.01, 0.12)
    span_r = max(0.99 - x0_frac, 0.12)

    # Left arrow (points left from zero)
    arr_l = FancyArrowPatch(
        (x0_frac, y_arrow),
        (0.01, y_arrow),
        transform=ax.transAxes,
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color=left_color,
        lw=2.1,
        clip_on=False,
        mutation_scale=1.0,
    )
    ax.add_patch(arr_l)
    ax.text(
        0.01 + span_l * 0.5,
        y_arrow + 0.025,
        left_label,
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=8.2,
        color="#1A1A1A",
        clip_on=False,
    )

    # Right arrow (points right from zero)
    arr_r = FancyArrowPatch(
        (x0_frac, y_arrow),
        (0.99, y_arrow),
        transform=ax.transAxes,
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color=right_color,
        lw=2.1,
        clip_on=False,
        mutation_scale=1.0,
    )
    ax.add_patch(arr_r)
    ax.text(
        x0_frac + span_r * 0.5,
        y_arrow + 0.025,
        right_label,
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=8.2,
        color="#1A1A1A",
        clip_on=False,
    )


def _style_forest_axes(
    ax: plt.Axes,
    labels: list[str],
    x_ticks: list[float],
    x_tick_labels: list[str],
    x_lim: tuple[float, float],
    show_zero: bool = True,
) -> None:
    y_pos = np.arange(len(labels))[::-1]
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=7.8, color="#1A1A1A", linespacing=1.12)
    ax.set_xticks(x_ticks)
    ax.set_xticklabels(x_tick_labels, fontsize=7.8, color="#1A1A1A")
    ax.set_xlim(*x_lim)
    ax.set_ylim(-0.62, len(labels) - 0.38)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.tick_params(axis="both", which="major", length=3.0, width=0.75, pad=3.5, color="#222222")
    if show_zero:
        ax.axvline(0.0, color="#9C9C9C", linestyle=(0, (3.2, 2.8)), lw=0.85, zorder=1)


def _legend_handle(color: str, label: str) -> Line2D:
    return Line2D(
        [0], [0],
        marker="o",
        color=color,
        markerfacecolor=color,
        markeredgecolor=color,
        markersize=5.6,
        lw=1.3,
        label=label,
    )


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    world = load_world_lonlat()

    # Exact aspect ratio matching 2171x2392 (ar=0.908)
    fig = plt.figure(figsize=(9.0, 9.92), facecolor="#FFFFFF")

    # =========================================================================
    # Panel a: Global Robinson Map
    # =========================================================================
    ax_map = fig.add_axes([0.032, 0.620, 0.942, 0.362])
    ax_map.set_facecolor("#FFFFFF")
    ax_map.set_axis_off()

    xmax = float(project_robinson(np.array([180.0]), np.array([0.0]))[0][0])
    ymax = float(project_robinson(np.array([0.0]), np.array([90.0]))[1][0])

    # Graticule lines (behind land)
    lon_vals = np.linspace(-180.0, 180.0, 361)
    lat_vals = np.linspace(-62.0, 90.0, 305)
    for lat_g in [-60.0, -30.0, 0.0, 30.0, 60.0]:
        gx, gy = project_robinson(lon_vals, np.full_like(lon_vals, lat_g))
        ax_map.plot(gx, gy, color="#DCDCDC", lw=0.55, zorder=1)
    for lon_g in [-180.0, -120.0, -60.0, 0.0, 60.0, 120.0, 180.0]:
        gx, gy = project_robinson(np.full_like(lat_vals, lon_g), lat_vals)
        ax_map.plot(gx, gy, color="#DCDCDC", lw=0.55, zorder=1)

    # Robinson outer boundary ellipse
    top_x, top_y = project_robinson(lon_vals, np.full_like(lon_vals, 90.0))
    bot_x, bot_y = project_robinson(lon_vals[::-1], np.full_like(lon_vals, -62.0))
    east_x, east_y = project_robinson(np.full(120, 180.0), np.linspace(-62.0, 90.0, 120))
    west_x, west_y = project_robinson(np.full(120, -180.0), np.linspace(90.0, -62.0, 120))
    bx = np.concatenate([top_x, east_x, bot_x, west_x])
    by = np.concatenate([top_y, east_y, bot_y, west_y])
    ax_map.plot(bx, by, color="#C8C8C8", lw=0.8, zorder=1)

    # Map raster clipped to land polygons
    rgba, extent = _build_map_rgba(world, colors["nm"], colors["myc"], colors["ns"], colors["ni"])
    ax_map.imshow(rgba, extent=extent, origin="upper", interpolation="bilinear", zorder=2)

    # Thin subtle coastline outline for razor-sharp Natural Earth fidelity
    for code, rings in world.items():
        if code == "ATA":
            continue
        for ring in rings:
            px, py = project_robinson(ring[:, 0], ring[:, 1])
            lw = 0.28 if code != "GRL" else 0.22
            ec = "#B8B8B8" if code != "GRL" else "#E2C9D7"
            ax_map.plot(px, py, color=ec, lw=lw, zorder=3, alpha=0.55)

    ax_map.set_xlim(-xmax * 1.005, xmax * 1.005)
    ax_map.set_ylim(-ymax * 0.85, ymax * 1.015)
    ax_map.set_aspect("equal")

    # Panel a legend (2 columns x 2 rows, bottom-left ocean area)
    leg_a = ax_map.legend(
        handles=[
            Line2D([0], [0], marker="o", linestyle="None", markersize=6.8, markerfacecolor=colors["nm"], markeredgecolor=colors["nm"], label="偏 N 型"),
            Line2D([0], [0], marker="o", linestyle="None", markersize=6.8, markerfacecolor=colors["myc"], markeredgecolor=colors["myc"], label="偏 M 型"),
            Line2D([0], [0], marker="o", linestyle="None", markersize=6.8, markerfacecolor=colors["ns"], markeredgecolor=colors["ns"], label="无显著差异"),
            Line2D([0], [0], marker="o", linestyle="None", markersize=6.8, markerfacecolor=colors["ni"], markeredgecolor=colors["ni"], label="未纳入"),
        ],
        loc="lower left",
        bbox_to_anchor=(0.06, -0.01),
        ncol=2,
        frameon=False,
        handletextpad=0.35,
        columnspacing=1.35,
        labelspacing=0.45,
        fontsize=8.3,
    )
    for t in leg_a.get_texts():
        t.set_color("#222222")

    # =========================================================================
    # Shared Zone Labels (11 rows, top to bottom)
    # =========================================================================
    labels = [
        "全局汇总 (440,788)",
        "低纬草灌带 (8,596)",
        "高海拔草灌区 (1,958)",
        "中纬草灌带 (11,790)",
        "干旱荒漠区 (9,055)",
        "低纬湿润阔叶区 (3,446)",
        "夏干硬叶林区 (25,817)",
        "高纬寒带林区 (1,359)",
        "中纬针叶林区 (211,188)",
        "极地冻原带 (553)",
        "中纬阔叶混交区 (344,318)",
    ]
    y_pos = np.arange(len(labels))[::-1]

    # =========================================================================
    # Panel b: Native vs Non-native Proportion Forest Plot
    # =========================================================================
    ax_b = fig.add_axes([0.252, 0.390, 0.228, 0.190])
    nat_m = np.array([0.125, 0.090, 0.064, 0.068, 0.078, 0.079, 0.171, 0.084, 0.130, 0.110, 0.126])
    nat_e = np.array([0.001, 0.002, 0.002, 0.001, 0.002, 0.002, 0.002, 0.003, 0.001, 0.004, 0.001])
    non_m = np.array([0.056, 0.178, 0.135, 0.094, 0.088, 0.086, 0.140, 0.046, 0.074, 0.030, 0.045])
    non_e = np.array([0.001, 0.004, 0.005, 0.002, 0.003, 0.005, 0.002, 0.004, 0.001, 0.004, 0.001])

    ax_b.errorbar(
        nat_m, y_pos, xerr=nat_e, fmt="o",
        color=colors["native"], ecolor=colors["native"],
        markersize=4.1, elinewidth=1.25, capsize=3.8, capthick=1.1, zorder=3,
    )
    ax_b.errorbar(
        non_m, y_pos, xerr=non_e, fmt="o",
        color=colors["nonnative"], ecolor=colors["nonnative"],
        markersize=4.1, elinewidth=1.25, capsize=3.8, capthick=1.1, zorder=3,
    )
    _style_forest_axes(
        ax_b, labels,
        x_ticks=[0.05, 0.10, 0.15],
        x_tick_labels=["0.05", "0.10", "0.15"],
        x_lim=(0.018, 0.188),
        show_zero=False,
    )
    leg_b = ax_b.legend(
        handles=[
            _legend_handle(colors["native"], "基准组"),
            _legend_handle(colors["nonnative"], "外部组"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.48, -0.14),
        ncol=2,
        frameon=False,
        handlelength=1.8,
        handletextpad=0.45,
        columnspacing=1.2,
        fontsize=8.2,
    )
    for t in leg_b.get_texts():
        t.set_color("#1A1A1A")

    # =========================================================================
    # Panel c: More Myc vs More NM
    # =========================================================================
    ax_c = fig.add_axes([0.742, 0.390, 0.228, 0.190])
    c_m = np.array([-0.069, 0.088, 0.071, 0.025, 0.009, 0.006, -0.031, -0.038, -0.056, -0.080, -0.081])
    c_e = np.array([0.001, 0.004, 0.006, 0.002, 0.003, 0.006, 0.003, 0.005, 0.002, 0.005, 0.001])
    c_cls = ["myc", "nm", "nm", "nm", "nm", "ns", "myc", "myc", "myc", "myc", "myc"]

    for yi, xm, xe, cl in zip(y_pos, c_m, c_e, c_cls):
        col = colors[cl]
        ax_c.errorbar(
            xm, yi, xerr=xe, fmt="o",
            color=col, ecolor=col,
            markersize=4.1, elinewidth=1.25, capsize=3.8, capthick=1.1, zorder=3,
        )
    _style_forest_axes(
        ax_c, labels,
        x_ticks=[-0.05, 0.0, 0.05, 0.10],
        x_tick_labels=["-0.05", "0", "0.05", "0.10"],
        x_lim=(-0.095, 0.101),
        show_zero=True,
    )
    _draw_top_arrows(ax_c, "偏 M 型", "偏 N 型", colors["myc"], colors["nm"], 0.0, -0.095, 0.101)
    leg_c = ax_c.legend(
        handles=[
            _legend_handle(colors["myc"], "偏 M 型"),
            _legend_handle(colors["ns"], "无显著差异"),
            _legend_handle(colors["nm"], "偏 N 型"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.50, -0.145),
        ncol=2,
        frameon=False,
        handlelength=1.8,
        handletextpad=0.45,
        columnspacing=1.35,
        labelspacing=0.45,
        fontsize=8.2,
    )
    for t in leg_c.get_texts():
        t.set_color("#1A1A1A")

    # =========================================================================
    # Panel d: More AM vs More NM
    # =========================================================================
    ax_d = fig.add_axes([0.252, 0.068, 0.228, 0.190])
    d_m = np.array([-0.076, 0.071, 0.062, 0.022, -0.004, -0.002, -0.051, -0.045, -0.071, -0.115, -0.086])
    d_e = np.array([0.001, 0.004, 0.007, 0.002, 0.003, 0.006, 0.003, 0.005, 0.002, 0.006, 0.002])
    d_cls = ["am", "nm", "nm", "nm", "am", "ns", "am", "am", "am", "am", "am"]

    for yi, xm, xe, cl in zip(y_pos, d_m, d_e, d_cls):
        col = colors[cl]
        ax_d.errorbar(
            xm, yi, xerr=xe, fmt="o",
            color=col, ecolor=col,
            markersize=4.1, elinewidth=1.25, capsize=3.8, capthick=1.1, zorder=3,
        )
    _style_forest_axes(
        ax_d, labels,
        x_ticks=[-0.10, -0.05, 0.0, 0.05],
        x_tick_labels=["-0.10", "-0.05", "0", "0.05"],
        x_lim=(-0.130, 0.082),
        show_zero=True,
    )
    _draw_top_arrows(ax_d, "偏 A 型", "偏 N 型", colors["am"], colors["nm"], 0.0, -0.130, 0.082)
    leg_d = ax_d.legend(
        handles=[
            _legend_handle(colors["am"], "偏 A 型"),
            _legend_handle(colors["ns"], "无显著差异"),
            _legend_handle(colors["nm"], "偏 N 型"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.50, -0.145),
        ncol=2,
        frameon=False,
        handlelength=1.8,
        handletextpad=0.45,
        columnspacing=1.35,
        labelspacing=0.45,
        fontsize=8.2,
    )
    for t in leg_d.get_texts():
        t.set_color("#1A1A1A")

    # =========================================================================
    # Panel e: More EM vs More NM
    # =========================================================================
    ax_e = fig.add_axes([0.742, 0.068, 0.228, 0.190])
    e_m = np.array([-0.256, 0.095, 0.362, 0.254, 0.474, -0.052, 0.062, 0.118, 0.150, 0.415, -0.343])
    e_e = np.array([0.003, 0.005, 0.017, 0.007, 0.012, 0.014, 0.009, 0.009, 0.006, 0.024, 0.004])
    e_cls = ["em", "nm", "nm", "nm", "nm", "em", "nm", "nm", "nm", "nm", "em"]

    for yi, xm, xe, cl in zip(y_pos, e_m, e_e, e_cls):
        col = colors[cl]
        ax_e.errorbar(
            xm, yi, xerr=xe, fmt="o",
            color=col, ecolor=col,
            markersize=4.1, elinewidth=1.25, capsize=3.8, capthick=1.1, zorder=3,
        )
    _style_forest_axes(
        ax_e, labels,
        x_ticks=[-0.2, 0.0, 0.2, 0.4],
        x_tick_labels=["-0.2", "0", "0.2", "0.4"],
        x_lim=(-0.390, 0.515),
        show_zero=True,
    )
    _draw_top_arrows(ax_e, "偏 E 型", "偏 N 型", colors["em"], colors["nm"], 0.0, -0.390, 0.515)
    leg_e = ax_e.legend(
        handles=[
            _legend_handle(colors["em"], "偏 E 型"),
            _legend_handle(colors["nm"], "偏 N 型"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.48, -0.14),
        ncol=2,
        frameon=False,
        handlelength=1.8,
        handletextpad=0.45,
        columnspacing=1.2,
        fontsize=8.2,
    )
    for t in leg_e.get_texts():
        t.set_color("#1A1A1A")

    # =========================================================================
    # Panel Letters (a, b, c, d, e)
    # =========================================================================
    panel_labels = [
        ("a", 0.015, 0.916),
        ("b", 0.015, 0.594),
        ("c", 0.500, 0.594),
        ("d", 0.015, 0.278),
        ("e", 0.500, 0.278),
    ]
    for txt, xp, yp in panel_labels:
        fig.text(xp, yp, txt, fontsize=13.0, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
