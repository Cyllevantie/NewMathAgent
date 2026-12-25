"""d00527 — 全球系统暴露双变量空间分布与纬度剖面（1:1 出版级复刻）
参考图: 05749_nature-climate-chang_Fig1.png (1827x1076, AR=1.698)
"""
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
import matplotlib.patches as mpatches
from matplotlib.colors import ListedColormap, to_rgb
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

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


# ---------------------------------------------------------------------------
# Color palette & theme recolor hook
# ---------------------------------------------------------------------------
# Default 4x4 bivariate matrix [mag_bin (0..3, bottom->top)][int_bin (0..3, left->right)]
# Strictly sampled from reference figure (Nature Climate Change Fig. 1)
_DEFAULT_BIVAR = np.array([
    # mag 0-25%  (bottom row)
    [[182, 182, 182], [220, 200, 128], [244, 214,  52], [244, 232,  36]],
    # mag 25-50%
    [[116, 174, 198], [134, 162, 160], [212, 168,  92], [244, 178,  42]],
    # mag 50-75%
    [[  0, 158, 224], [ 46, 122, 172], [172,  98, 102], [194,  52,  76]],
    # mag 75-100% (top row)
    [[  0, 146, 232], [ 14, 112, 198], [116,  52, 142], [170,  16,  98]],
], dtype=np.float64) / 255.0

_DEFAULT_LINE_MAG = "#4599A7"
_DEFAULT_LINE_INT = "#F5D322"


def _build_colors() -> tuple[np.ndarray, str, str, str]:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env or cmap_env:
        pal = get_palette("auto")
        c_mag = pal[0]
        c_int = pal[1] if len(pal) > 1 else "#E69F00"
        if cmap_env:
            cm = plt.get_cmap(cmap_env)
            grid = np.zeros((4, 4, 3), dtype=np.float64)
            for j in range(4):
                for i in range(4):
                    t = np.clip(0.50 * (j / 3.0) + 0.50 * (i / 3.0), 0.0, 1.0)
                    r, g, b = cm(t)[:3]
                    # Subtle cross-axis tint for bivariate distinguishability
                    if i > j:
                        r = min(1.0, r * 0.95 + 0.05)
                    elif j > i:
                        b = min(1.0, b * 0.95 + 0.05)
                    grid[j, i] = [r, g, b]
            # Guarantee strong hue separation from default
            c_mag = pal[0]
            c_int = pal[2] if len(pal) > 2 else pal[1]
        else:
            c00 = np.array(to_rgb("#DDE3EA"))
            c10 = np.array(to_rgb(pal[1] if len(pal) > 1 else "#E64B35"))
            c01 = np.array(to_rgb(pal[0]))
            c11 = np.array(to_rgb(pal[2] if len(pal) > 2 else "#3C5488"))
            grid = np.zeros((4, 4, 3), dtype=np.float64)
            for j in range(4):
                v = j / 3.0
                for i in range(4):
                    u = i / 3.0
                    grid[j, i] = (
                        (1 - u) * (1 - v) * c00
                        + u * (1 - v) * c10
                        + (1 - u) * v * c01
                        + u * v * c11
                    )
        return grid, c_mag, c_int, "#ECEEF0"

    return _DEFAULT_BIVAR.copy(), _DEFAULT_LINE_MAG, _DEFAULT_LINE_INT, "#F1F1EE"


# ---------------------------------------------------------------------------
# High-resolution rasterized land mask & coherent bivariate fields
# ---------------------------------------------------------------------------
LON_MIN, LON_MAX = -180.0, 180.0
LAT_MIN, LAT_MAX = -60.0, 90.0
NX, NY = 1080, 450  # 0.333 deg resolution


def _rasterize_land(world: dict[str, list[np.ndarray]]) -> np.ndarray:
    img = Image.new("L", (NX, NY), 0)
    draw = ImageDraw.Draw(img)
    for rings in world.values():
        for coords in rings:
            if len(coords) < 3:
                continue
            xs = (coords[:, 0] - LON_MIN) / (LON_MAX - LON_MIN) * (NX - 1)
            ys = (LAT_MAX - coords[:, 1]) / (LAT_MAX - LAT_MIN) * (NY - 1)
            pts = list(zip(xs.tolist(), ys.tolist()))
            draw.polygon(pts, fill=1)
    return np.asarray(img, dtype=bool)


def _fbm_field(rng: np.random.Generator, sigmas: list[float], weights: list[float]) -> np.ndarray:
    acc = np.zeros((NY, NX), dtype=np.float64)
    for s, w in zip(sigmas, weights):
        n = rng.standard_normal((NY, NX))
        sm = gaussian_filter(n, sigma=s, mode="nearest")
        std = sm.std()
        if std > 1e-8:
            sm /= std
        acc += w * sm
    std = acc.std()
    if std > 1e-8:
        acc /= std
    return acc


def _gauss_blob(lon2d: np.ndarray, lat2d: np.ndarray, lon0: float, lat0: float,
                slon: float, slat: float, amp: float = 1.0) -> np.ndarray:
    return amp * np.exp(-0.5 * (((lon2d - lon0) / slon) ** 2 + ((lat2d - lat0) / slat) ** 2))


def _generate_base_fields(land: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate coherent, lacy satellite-style (intensity, magnitude, valid_mask) fields matching Fig. 1a."""
    rng = np.random.default_rng(20250527)
    lons = np.linspace(LON_MIN, LON_MAX, NX, endpoint=False) + 0.5 * (LON_MAX - LON_MIN) / NX
    lats = np.linspace(LAT_MAX, LAT_MIN, NY, endpoint=False) - 0.5 * (LAT_MAX - LAT_MIN) / NY
    lon2d, lat2d = np.meshgrid(lons, lats)

    n_macro = _fbm_field(rng, [15.0, 6.0], [0.60, 0.40])
    n_meso = _fbm_field(rng, [2.6, 1.0], [0.55, 0.45])
    n_fine = _fbm_field(rng, [0.42], [1.0])
    n_speck = rng.standard_normal((NY, NX))
    n_mask = _fbm_field(rng, [8.5, 3.2, 1.1, 0.42], [0.30, 0.28, 0.24, 0.18])

    # ---- Sparse lacy "active exposure grid" mask (leaves deserts, boreal north, interiors crisp white/gray) ----
    active = np.ones((NY, NX), dtype=np.float64) * 0.40
    barren_blobs = [
        # Greenland & Arctic islands
        (-42, 72, 19, 9.5, 1.9), (-95, 72, 30, 8.5, 1.4), (-118, 64, 18, 6.5, 0.90),
        # Sahara & Sahel desert belt
        (4, 24, 22, 7.5, 1.55), (24, 23, 14, 7.5, 1.40), (-7, 23, 11, 6.5, 1.25),
        # Arabian desert
        (47, 21, 10, 6.0, 1.35),
        # Tibetan plateau / Taklamakan / Gobi / NW China
        (86, 35, 11, 5.2, 1.20), (102, 41, 10, 4.5, 0.85),
        # Australian outback (keep very clean white interior)
        (132, -25, 16.5, 8.5, 1.85),
        # Boreal/Arctic Russia & Canada sparseness
        (72, 68, 22, 5.5, 1.05), (112, 67, 28, 6.5, 0.95), (155, 67, 22, 6.5, 0.95),
        (-95, 58, 22, 7.0, 0.80), (-65, 56, 12, 6.0, 0.75),
        # Kalahari / Namib / Patagonia
        (18, -24, 7.0, 6.0, 0.90), (-70, -47, 3.5, 7.0, 0.65),
        # Sparse SE Asia islands & Central Brazil cerrado
        (114, 1.5, 4.5, 3.5, 0.75), (141, -5.0, 6.5, 3.0, 0.80),
        (104, 2.5, 4.0, 5.5, 0.55), (121, -2.0, 4.0, 3.5, 0.55),
        # Eastern Russia / Manchuria gaps
        (132, 53, 12, 6.5, 0.55),
        # Western US Rockies / Great Basin
        (-110, 41, 6.5, 7.5, 0.60),
    ]
    for lo, la, slo, sla, a in barren_blobs:
        active -= _gauss_blob(lon2d, lat2d, lo, la, slo, sla, a)

    hub_blobs = [
        (-86, 38, 13, 8.5, 0.62), (-118, 36, 5.5, 6.5, 0.35), (-99, 21, 7.5, 5.0, 0.48),
        (-59, -6, 13, 11, 0.55), (-61, -28, 8.0, 9.0, 0.42), (-44, -14, 7.5, 8.5, 0.35),
        (12, 49, 19, 7.0, 0.72), (42, 50, 17, 7.0, 0.60),
        (11, 6, 17, 7.0, 0.52), (22, -6, 11, 8.5, 0.48), (27, -28, 6.5, 5.5, 0.45),
        (78, 22, 9.5, 9.0, 0.68), (112, 31, 13, 10, 0.65), (103, 17, 8.0, 7.5, 0.45),
        (138, 36, 4.5, 4.5, 0.42), (146, -34, 5.5, 4.5, 0.40), (116, -32, 3.5, 2.5, 0.35),
    ]
    for lo, la, slo, sla, a in hub_blobs:
        active += _gauss_blob(lon2d, lat2d, lo, la, slo, sla, a)

    # Strong lacy perforation matching reference satellite texture
    tex = active + 0.36 * n_mask + 0.16 * n_fine + 0.08 * n_speck
    valid = land & (tex > 0.46)
    # Keep high-latitude (>73 N) sparse speckles for realistic polar profile spikes
    polar_keep = (lat2d > 72.5) & land & (n_fine > 0.85) & (n_speck > 0.4)
    valid = (valid & (lat2d <= 73.0)) | polar_keep

    # ---- Intensity field (X-axis: gray -> yellow -> orange -> red -> magenta) ----
    int_base = (
        0.50
        + 0.22 * np.tanh((lat2d - 24.0) / 18.0)
        - 0.28 * np.exp(-0.5 * ((lat2d - 1.0) / 16.0) ** 2)
    )
    int_blobs = [
        # Eastern US hotspot (orange -> crimson -> magenta)
        (-86, 37, 10, 7.5, 0.32), (-97, 34, 7, 5.5, 0.18),
        # Western US / Mexico
        (-119, 36, 4.5, 5.5, 0.22), (-101, 21, 6.5, 4.5, 0.28),
        # Europe: bright yellow north, red-crimson south
        (14, 52, 18, 6.5, 0.24), (20, 44, 17, 5.5, 0.28), (-4, 40, 5.5, 3.8, 0.32),
        # Siberia / Northern Eurasia yellow filaments
        (78, 58, 35, 9.0, 0.24), (140, 62, 24, 7.0, 0.22), (28, 61, 14, 6.0, 0.16),
        # Middle East / Central Asia / Mongolia / China / India magenta-red belt
        (46, 37, 12, 6.0, 0.32), (66, 41, 14, 7.0, 0.34), (92, 42, 13, 6.5, 0.28),
        (110, 32, 12, 8.0, 0.24), (78, 22, 9.0, 8.0, 0.24), (103, 19, 7.0, 5.5, 0.20),
        # Amazon dramatic magenta-crimson HEART along equatorial/central basin
        (-61, -4, 10.5, 5.5, 0.50), (-67, -20, 6.5, 9.0, 0.34), (-47, -22, 6.5, 6.5, 0.20),
        # Africa: low-moderate in Congo/West (sky-blue/sage/gray), high in Maghreb/Horn/South Africa
        (12, 3, 17, 11, -0.32), (21, -7, 10, 8.5, -0.26),
        (4, 32, 11, 4.5, 0.32), (38, 17, 11, 7.0, 0.34), (26, -27, 6.5, 6.5, 0.32),
        # Australia coastal magenta/red speckles
        (146, -24, 6.0, 7.0, 0.22), (144, -34, 7.0, 4.5, 0.18),
        # Northern Canada/Alaska yellow
        (-136, 62, 17, 5.5, 0.18), (-102, 54, 16, 7.0, 0.12),
    ]
    for lo, la, slo, sla, a in int_blobs:
        int_base += _gauss_blob(lon2d, lat2d, lo, la, slo, sla, a)
    intensity = np.clip(int_base + 0.17 * n_macro + 0.16 * n_meso + 0.11 * n_fine + 0.05 * n_speck, 0.0, 1.0)

    # ---- Magnitude field (Y-axis: gray/yellow -> blue/cobalt/purple/magenta) ----
    mag_base = (
        0.34
        + 0.30 * np.exp(-0.5 * ((lat2d - 1.0) / 22.0) ** 2)
        - 0.20 * np.tanh((lat2d - 42.0) / 14.0)
    )
    mag_blobs = [
        # Amazon vivid magenta core + cobalt surround
        (-61, -3, 14, 10, 0.42), (-50, -7, 9, 7, 0.26), (-67, -18, 6.5, 11, 0.34),
        # Sub-Saharan Africa: mix of sky-blue, sage-gray, cobalt (NOT flat solid blue!)
        (10, 4, 18, 9, 0.18), (22, -7, 11, 10, 0.26), (27, -27, 6.5, 6.5, 0.38),
        # Sahel/Sahara/Horn dramatic magenta fringe
        (4, 29, 10, 4.5, 0.42), (39, 17, 12, 7.5, 0.44),
        # Middle East -> Iran -> Central Asia -> Mongolia/N.China magenta belt
        (49, 36, 12, 6.0, 0.40), (69, 41, 14, 7.5, 0.38), (92, 42, 13, 6.5, 0.34),
        # India / SE Asia
        (78, 22, 9.5, 9.0, 0.30), (102, 18, 7.0, 5.5, 0.24),
        # Southern Europe crimson/magenta rim
        (18, 43, 15, 5.0, 0.30), (-4, 39, 5.5, 3.8, 0.30),
        # Eastern US hotspot
        (-86, 36, 10, 7.0, 0.26), (-118, 35, 5.0, 5.0, 0.24), (-99, 21, 6.5, 4.5, 0.30),
        # Australia coastal rim
        (145, -24, 5.5, 5.5, 0.28), (117, -32, 3.5, 2.5, 0.22),
        # Suppress magnitude in northern Europe / Siberia / Canada so they stay crisp yellow
        (14, 56, 20, 8.0, -0.26), (82, 60, 44, 11, -0.32), (-106, 58, 26, 10, -0.26),
        (-54, -29, 8.0, 8.0, -0.14),
    ]
    for lo, la, slo, sla, a in mag_blobs:
        mag_base += _gauss_blob(lon2d, lat2d, lo, la, slo, sla, a)
    magnitude = np.clip(mag_base + 0.18 * n_macro + 0.17 * n_meso + 0.12 * n_fine + 0.05 * n_speck, 0.0, 1.0)

    return intensity, magnitude, valid


def _scale_scenario(intensity: np.ndarray, magnitude: np.ndarray, valid: np.ndarray,
                    int_scale: float, mag_scale: float, int_pow: float, mag_pow: float,
                    rng_seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(rng_seed)
    jitter_i = gaussian_filter(rng.standard_normal(intensity.shape), sigma=0.6) * 0.035
    jitter_m = gaussian_filter(rng.standard_normal(magnitude.shape), sigma=0.6) * 0.035
    ii = np.clip((intensity ** int_pow) * int_scale + jitter_i, 0.0, 1.0)
    mm = np.clip((magnitude ** mag_pow) * mag_scale + jitter_m, 0.0, 1.0)
    return ii, mm, valid


def _render_bivar_rgba(intensity: np.ndarray, magnitude: np.ndarray, valid: np.ndarray,
                       land: np.ndarray, bivar: np.ndarray,
                       land_base_hex: str, low_pale: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Map (intensity, magnitude) -> RGBA image + 4x4 cell fraction matrix."""
    ii_bin = np.clip((intensity * 4.0).astype(np.int32), 0, 3)
    mm_bin = np.clip((magnitude * 4.0).astype(np.int32), 0, 3)

    rgba = np.ones((NY, NX, 4), dtype=np.float64)
    rgba[:, :, :3] = 1.0
    base_rgb = np.array(to_rgb(land_base_hex))
    land_only = land & (~valid)
    rgba[land_only, :3] = base_rgb
    cols = bivar[mm_bin[valid], ii_bin[valid]].copy()
    if low_pale:
        # In lower-exposure scenarios (c, e), (0,0) bin visually blends softly into light gray land
        is_00 = (ii_bin[valid] == 0) & (mm_bin[valid] == 0)
        cols[is_00] = 0.35 * cols[is_00] + 0.65 * np.array([0.92, 0.92, 0.91])
    rgba[valid, :3] = cols

    counts = np.zeros((4, 4), dtype=np.float64)
    for j in range(4):
        mj = valid & (mm_bin == j)
        for i in range(4):
            counts[j, i] = np.count_nonzero(mj & (ii_bin == i))
    total = counts.sum()
    fracs = counts / total if total > 0 else counts
    return rgba, fracs


def _zonal_profiles(intensity: np.ndarray, magnitude: np.ndarray, valid: np.ndarray
                    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute crisp jagged latitude profiles directly from raster arrays."""
    lats = np.linspace(LAT_MAX, LAT_MIN, NY)
    prof_int = np.full(NY, np.nan, dtype=np.float64)
    prof_mag = np.full(NY, np.nan, dtype=np.float64)
    for r in range(NY):
        m = valid[r]
        if np.count_nonzero(m) >= 2:
            prof_int[r] = intensity[r, m].mean()
            prof_mag[r] = magnitude[r, m].mean()
    ok = ~np.isnan(prof_int)
    if ok.sum() > 10:
        idx = np.where(ok)[0]
        sm_int = gaussian_filter(prof_int[ok], sigma=0.45)
        sm_mag = gaussian_filter(prof_mag[ok], sigma=0.45)
        prof_int[idx] = np.clip(0.35 * sm_int + 0.65 * prof_int[idx], 0.0, 1.0)
        prof_mag[idx] = np.clip(0.35 * sm_mag + 0.65 * prof_mag[idx], 0.0, 1.0)
    return lats, prof_int, prof_mag


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------
def _draw_coastlines(ax: plt.Axes, world: dict[str, list[np.ndarray]], lw: float) -> None:
    segs_x: list[np.ndarray] = []
    segs_y: list[np.ndarray] = []
    nan_arr = np.array([np.nan])
    for rings in world.values():
        for coords in rings:
            if len(coords) < 2:
                continue
            # Filter out Antarctica south of -60
            if np.max(coords[:, 1]) < LAT_MIN:
                continue
            segs_x.append(coords[:, 0])
            segs_x.append(nan_arr)
            segs_y.append(coords[:, 1])
            segs_y.append(nan_arr)
    if segs_x:
        ax.plot(
            np.concatenate(segs_x),
            np.concatenate(segs_y),
            color="#262626",
            linewidth=lw,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=4,
        )


def _add_bivar_inset(fig: plt.Figure, rect: list[float], bivar: np.ndarray,
                     fracs: np.ndarray, tick_fs: float, label_fs: float,
                     edge_lw: float, circ_lw: float, label_pad: float,
                     tick_pad: float) -> plt.Axes:
    ax = fig.add_axes(rect)
    ax.imshow(
        bivar,
        origin="lower",
        extent=[0, 100, 0, 100],
        interpolation="nearest",
        aspect="auto",
        zorder=1,
    )
    # White circle outlines scaled by sqrt(fraction) for true proportional area
    max_f = max(float(fracs.max()), 1e-6)
    for j in range(4):
        for i in range(4):
            f = fracs[j, i]
            if f <= 0.0005:
                continue
            # Radius in data units (cell is 25x25, max radius ~9.2)
            rad = 1.6 + 7.6 * np.sqrt(f / max_f)
            circ = mpatches.Circle(
                (i * 25.0 + 12.5, j * 25.0 + 12.5),
                radius=rad,
                facecolor="none",
                edgecolor="#FFFFFF",
                linewidth=circ_lw,
                zorder=3,
            )
            ax.add_patch(circ)

    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0", "25", "50", "75", "100"], fontsize=tick_fs)
    ax.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=tick_fs)
    ax.tick_params(axis="both", which="major", length=1.8, width=0.5, pad=tick_pad, colors="#111111")
    ax.set_xlabel("暴露强度 (%)", fontsize=label_fs, labelpad=label_pad, color="#111111")
    ax.set_ylabel("暴露幅度 (%)", fontsize=label_fs, labelpad=label_pad, color="#111111")
    for sp in ax.spines.values():
        sp.set_linewidth(edge_lw)
        sp.set_color("#111111")
    return ax


def _setup_profile_ax(ax: plt.Axes, lats: np.ndarray, prof_int: np.ndarray,
                      prof_mag: np.ndarray, c_mag: str, c_int: str,
                      line_lw: float, tick_fs: float, show_y_labels: bool = True,
                      x_tick_fs: float | None = None) -> None:
    ax.axvline(0.5, color="#111111", linestyle=(0, (4.5, 3.5)), linewidth=0.9, zorder=1)
    ok = ~np.isnan(prof_mag)
    ax.plot(prof_mag[ok], lats[ok], color=c_mag, linewidth=line_lw, zorder=3)
    ax.plot(prof_int[ok], lats[ok], color=c_int, linewidth=line_lw, zorder=2)

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(LAT_MIN, LAT_MAX)
    ax.set_xticks([0.0, 0.5, 1.0])
    xfs = tick_fs if x_tick_fs is None else x_tick_fs
    ax.set_xticklabels(["0", "0.5", "1.0"], fontsize=xfs)
    ax.set_yticks([-60, -30, 0, 30, 60, 90])
    if show_y_labels:
        ax.set_yticklabels(["60° S", "30° S", "0°", "30° N", "60° N", "90° N"], fontsize=tick_fs)
    else:
        ax.set_yticklabels([])
    ax.tick_params(axis="both", which="major", length=3.2, width=0.65, pad=3.0, colors="#111111")
    for sp in ax.spines.values():
        sp.set_linewidth(0.65)
        sp.set_color("#111111")


def main() -> None:
    world = load_world_lonlat()
    land = _rasterize_land(world)
    bivar, c_mag, c_int, land_base_hex = _build_colors()

    int_a, mag_a, val_a = _generate_base_fields(land)
    int_c, mag_c, val_c = _scale_scenario(int_a, mag_a, val_a, 0.50, 0.52, 1.38, 1.35, 101)
    int_e, mag_e, val_e = _scale_scenario(int_a, mag_a, val_a, 0.34, 0.36, 1.55, 1.50, 202)

    rgba_a, fracs_a = _render_bivar_rgba(int_a, mag_a, val_a, land, bivar, land_base_hex, low_pale=False)
    rgba_c, fracs_c = _render_bivar_rgba(int_c, mag_c, val_c, land, bivar, land_base_hex, low_pale=True)
    rgba_e, fracs_e = _render_bivar_rgba(int_e, mag_e, val_e, land, bivar, land_base_hex, low_pale=True)

    lats_a, pi_a, pm_a = _zonal_profiles(int_a, mag_a, val_a)
    lats_c, pi_c, pm_c = _zonal_profiles(int_c, mag_c, val_c)
    lats_e, pi_e, pm_e = _zonal_profiles(int_e, mag_e, val_e)

    # Exact figure proportions matching 1827x1076 (AR = 1.6980)
    fig = plt.figure(figsize=(10.50, 6.185), facecolor="#FFFFFF")

    # ---------------- Panel a (top-left world map) ----------------
    # Plate Carrée AR = 360 / 150 = 2.400
    a_rect = [0.052, 0.402, 0.742, 0.525]  # pix AR = 2.399
    ax_a = fig.add_axes(a_rect)
    ax_a.imshow(
        rgba_a,
        origin="upper",
        extent=[LON_MIN, LON_MAX, LAT_MIN, LAT_MAX],
        interpolation="nearest",
        aspect="auto",
        zorder=1,
    )
    _draw_coastlines(ax_a, world, lw=0.22)

    # 5 dashed focus regions matching original layout
    focus_boxes = [
        (-100.0, 25.0, 32.0, 26.0),  # Eastern North America
        (-75.0, -12.0, 28.0, 22.0),  # Amazon
        (-3.0,   41.0, 59.0, 15.0),  # Europe
        (-18.0, -17.0, 48.0, 32.0),  # Central Africa
        (80.0,  -10.0, 50.0, 35.0),  # Southeast Asia
    ]
    for x0, y0, w, h in focus_boxes:
        ax_a.add_patch(
            mpatches.Rectangle(
                (x0, y0), w, h,
                fill=False, edgecolor="#111111",
                linewidth=0.92, linestyle=(0, (4.5, 3.2)),
                zorder=5,
            )
        )

    ax_a.set_xlim(LON_MIN, LON_MAX)
    ax_a.set_ylim(LAT_MIN, LAT_MAX)
    ax_a.set_xticks([-120, -60, 0, 60, 120, 180])
    ax_a.set_xticklabels(["120° W", "60° W", "0°", "60° E", "120° E", "180°"], fontsize=8.8)
    ax_a.set_yticks([-60, -30, 0, 30, 60, 90])
    ax_a.set_yticklabels(["60° S", "30° S", "0°", "30° N", "60° N", "90° N"], fontsize=8.8)
    ax_a.tick_params(axis="both", which="major", length=3.8, width=0.65, pad=3.5, colors="#111111")
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.65)
        sp.set_color("#111111")

    # Line legend inside clean open white Indian Ocean / south of Australia
    leg_handles = [
        plt.Line2D([0], [0], color=c_mag, lw=2.3, solid_capstyle="round"),
        plt.Line2D([0], [0], color=c_int, lw=2.3, solid_capstyle="round"),
    ]
    ax_a.legend(
        leg_handles,
        ["暴露幅度", "暴露强度"],
        loc="lower right",
        bbox_to_anchor=(0.815, 0.042),
        frameon=False,
        handlelength=1.15,
        handletextpad=0.55,
        labelspacing=0.65,
        fontsize=9.2,
    )

    # 4x4 bivariate inset inside bottom-left of panel a
    _add_bivar_inset(
        fig,
        rect=[0.090, 0.455, 0.128, 0.217],
        bivar=bivar,
        fracs=fracs_a,
        tick_fs=6.8,
        label_fs=8.0,
        edge_lw=0.6,
        circ_lw=0.85,
        label_pad=2.5,
        tick_pad=1.8,
    )

    # ---------------- Panel b (top-right latitude profile) ----------------
    ax_b = fig.add_axes([0.896, 0.402, 0.090, 0.525])
    _setup_profile_ax(ax_b, lats_a, pi_a, pm_a, c_mag, c_int, line_lw=0.72, tick_fs=8.6)

    # ---------------- Bottom Row: Panels c, d, e, f ----------------
    bot_y = 0.042
    bot_h = 0.255
    map_w = 0.360  # pix AR = 2.397
    prof_w = 0.044

    # Panel c (bottom-left world map)
    ax_c = fig.add_axes([0.050, bot_y, map_w, bot_h])
    ax_c.imshow(
        rgba_c,
        origin="upper",
        extent=[LON_MIN, LON_MAX, LAT_MIN, LAT_MAX],
        interpolation="nearest",
        aspect="auto",
        zorder=1,
    )
    _draw_coastlines(ax_c, world, lw=0.14)
    ax_c.set_xlim(LON_MIN, LON_MAX)
    ax_c.set_ylim(LAT_MIN, LAT_MAX)
    ax_c.set_xticks([])
    ax_c.set_yticks([])
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.55)
        sp.set_color("#111111")

    _add_bivar_inset(
        fig,
        rect=[0.076, bot_y + 0.029, 0.048, 0.081],
        bivar=bivar,
        fracs=fracs_c,
        tick_fs=4.0,
        label_fs=4.8,
        edge_lw=0.45,
        circ_lw=0.55,
        label_pad=1.2,
        tick_pad=1.0,
    )

    # Panel d (latitude profile for c)
    ax_d = fig.add_axes([0.466, bot_y, prof_w, bot_h])
    _setup_profile_ax(ax_d, lats_c, pi_c, pm_c, c_mag, c_int, line_lw=0.55,
                      tick_fs=7.8, x_tick_fs=6.4)

    # Panel e (bottom-right world map)
    ax_e = fig.add_axes([0.526, bot_y, map_w, bot_h])
    ax_e.imshow(
        rgba_e,
        origin="upper",
        extent=[LON_MIN, LON_MAX, LAT_MIN, LAT_MAX],
        interpolation="nearest",
        aspect="auto",
        zorder=1,
    )
    _draw_coastlines(ax_e, world, lw=0.14)
    ax_e.set_xlim(LON_MIN, LON_MAX)
    ax_e.set_ylim(LAT_MIN, LAT_MAX)
    ax_e.set_xticks([])
    ax_e.set_yticks([])
    for sp in ax_e.spines.values():
        sp.set_linewidth(0.55)
        sp.set_color("#111111")

    _add_bivar_inset(
        fig,
        rect=[0.552, bot_y + 0.029, 0.048, 0.081],
        bivar=bivar,
        fracs=fracs_e,
        tick_fs=4.0,
        label_fs=4.8,
        edge_lw=0.45,
        circ_lw=0.55,
        label_pad=1.2,
        tick_pad=1.0,
    )

    # Panel f (latitude profile for e)
    ax_f = fig.add_axes([0.942, bot_y, prof_w, bot_h])
    _setup_profile_ax(ax_f, lats_e, pi_e, pm_e, c_mag, c_int, line_lw=0.55,
                      tick_fs=7.8, x_tick_fs=6.4)

    # ---------------- Panel labels (a, b, c, d, e, f) ----------------
    panel_labels = [
        (0.006, 0.985, "a"),
        (0.848, 0.985, "b"),
        (0.006, 0.340, "c"),
        (0.422, 0.340, "d"),
        (0.514, 0.340, "e"),
        (0.898, 0.340, "f"),
    ]
    for lx, ly, txt in panel_labels:
        fig.text(
            lx, ly, txt,
            fontsize=13.5, fontweight="bold",
            va="top", ha="left", color="#000000",
        )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
