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
from matplotlib.patches import Circle, Patch, Polygon, Rectangle, Wedge
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# ---------------------------------------------------------------------------
# Inline offline Natural Earth 110m world polygons (zero external deps)
# ---------------------------------------------------------------------------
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


def _project_laea(
    lons: np.ndarray,
    lats: np.ndarray,
    lon0: float = 10.5,
    lat0: float = 52.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Lambert Azimuthal Equal-Area projection centered on Europe."""
    lam = np.deg2rad(lons)
    phi = np.deg2rad(lats)
    lam0 = np.deg2rad(lon0)
    phi0 = np.deg2rad(lat0)
    cos_c = np.sin(phi0) * np.sin(phi) + np.cos(phi0) * np.cos(phi) * np.cos(lam - lam0)
    k = np.sqrt(2.0 / np.clip(1.0 + cos_c, 1e-6, None))
    x = k * np.cos(phi) * np.sin(lam - lam0)
    y = k * (np.cos(phi0) * np.sin(phi) - np.sin(phi0) * np.cos(phi) * np.cos(lam - lam0))
    return x, y


def _resolve_colors() -> tuple[list[str], list[str], str, str]:
    """Return (choropleth_5_colors, category_4_colors, mean_swatch, range_color)."""
    default_choro = ["#EDF8FB", "#B2E2E2", "#66C2A4", "#2CA25F", "#006D2C"]
    default_cats = ["#1E8C12", "#6A3602", "#222ABE", "#97A100"]  # green, brown, blue, olive

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    choro = default_choro
    cats = default_cats
    mean_swatch = "#635D58"
    range_color = "#8E8E8E"

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        vals = np.linspace(0.10, 0.92, 5)
        choro = [matplotlib.colors.to_hex(cmap(v)) for v in vals]

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 4:
            cats = [pal[0], pal[1], pal[2], pal[3]]
        if not env_cmap and len(pal) >= 5:
            choro = [pal[i] for i in range(5)]
        mean_swatch = pal[1] if len(pal) > 1 else mean_swatch

    return choro, cats, mean_swatch, range_color


def _bin_index(val: float) -> int:
    if val < 50:
        return 0
    if val < 100:
        return 1
    if val < 250:
        return 2
    if val < 500:
        return 3
    return 4


def _draw_pie(
    ax: plt.Axes,
    cx: float,
    cy: float,
    radius: float,
    props: list[float],
    colors: list[str],
    zorder: int = 6,
) -> None:
    """Draw a crisp pie chart centered at (cx, cy) in data coordinates."""
    total = float(sum(props))
    if total <= 0:
        return
    # Clockwise from 12 o'clock: blue, green, olive, brown (matches Nature fig)
    order = [2, 0, 3, 1]
    theta = 90.0
    for idx in order:
        frac = props[idx] / total
        if frac <= 0.001:
            continue
        theta_next = theta - frac * 360.0
        w = Wedge(
            (cx, cy),
            radius,
            theta_next,
            theta,
            facecolor=colors[idx],
            edgecolor="none",
            linewidth=0.0,
            zorder=zorder,
        )
        ax.add_patch(w)
        theta = theta_next
    ring = Circle(
        (cx, cy),
        radius,
        facecolor="none",
        edgecolor="#333333",
        linewidth=0.14,
        alpha=0.22,
        zorder=zorder + 0.1,
    )
    ax.add_patch(ring)


def _format_num(n: int) -> str:
    return f"{n:,}"


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    choro_colors, cat_colors, mean_swatch, range_color = _resolve_colors()
    cat_labels = ["内陆缓冲单元", "高密沉积单元", "边缘盐渍单元", "高地灌丛单元"]
    bin_labels = ["0–50", "50–100", "100–250", "250–500", "500–1,200"]

    # ISO-2 -> (ISO-3, total_Mt, [green, brown, blue, olive], rng_low, rng_high)
    DATA: dict[str, tuple[str, int, list[float], float, float]] = {
        "NO": ("NOR", 1191, [0.04, 0.42, 0.02, 0.52], 100.0, 3250.0),
        "UK": ("GBR", 1119, [0.03, 0.85, 0.02, 0.10], 100.0, 4280.0),
        "SE": ("SWE", 800,  [0.05, 0.88, 0.01, 0.06], 70.0,  3050.0),
        "IS": ("ISL", 524,  [0.06, 0.25, 0.04, 0.65], 40.0,  1280.0),
        "IE": ("IRL", 502,  [0.05, 0.90, 0.02, 0.03], 40.0,  2100.0),
        "FI": ("FIN", 447,  [0.18, 0.68, 0.08, 0.06], 40.0,  1620.0),
        "TR": ("TUR", 302,  [0.80, 0.02, 0.17, 0.01], 30.0,  745.0),
        "RO": ("ROU", 183,  [0.74, 0.10, 0.02, 0.14], 20.0,  590.0),
        "DK": ("DNK", 178,  [0.10, 0.55, 0.25, 0.10], 20.0,  675.0),
        "ES": ("ESP", 160,  [0.60, 0.04, 0.10, 0.26], 15.0,  480.0),
        "DE": ("DEU", 145,  [0.20, 0.50, 0.22, 0.08], 15.0,  360.0),
        "FR": ("FRA", 128,  [0.25, 0.35, 0.15, 0.25], 15.0,  590.0),
        "PL": ("POL", 105,  [0.70, 0.20, 0.02, 0.08], 10.0,  235.0),
        "IT": ("ITA", 98,   [0.25, 0.05, 0.25, 0.45], 10.0,  380.0),
        "HU": ("HUN", 89,   [0.88, 0.08, 0.00, 0.04], 10.0,  145.0),
        "EE": ("EST", 72,   [0.22, 0.72, 0.04, 0.02], 10.0,  345.0),
        "LV": ("LVA", 66,   [0.24, 0.70, 0.03, 0.03], 10.0,  345.0),
        "AT": ("AUT", 64,   [0.10, 0.05, 0.00, 0.85], 10.0,  195.0),
        "NL": ("NLD", 48,   [0.28, 0.55, 0.15, 0.02], 5.0,   290.0),
        "LT": ("LTU", 40,   [0.20, 0.58, 0.14, 0.08], 5.0,   195.0),
        "CH": ("CHE", 33,   [0.04, 0.12, 0.00, 0.84], 4.0,   113.0),
        "EL": ("GRC", 31,   [0.10, 0.05, 0.52, 0.33], 4.0,   134.0),
        "CZ": ("CZE", 28,   [0.18, 0.74, 0.00, 0.08], 3.0,   212.0),
        "PT": ("PRT", 26,   [0.04, 0.08, 0.22, 0.66], 3.0,   150.0),
        "BE": ("BEL", 20,   [0.30, 0.60, 0.05, 0.05], 2.0,   83.0),
        "HR": ("HRV", 18,   [0.50, 0.02, 0.02, 0.46], 2.0,   81.0),
        "BG": ("BGR", 17,   [0.78, 0.06, 0.04, 0.12], 2.0,   76.0),
        "RS": ("SRB", 16,   [0.84, 0.06, 0.00, 0.10], 2.0,   62.0),
        "SK": ("SVK", 10,   [0.05, 0.25, 0.00, 0.70], 1.0,   45.0),
        "AL": ("ALB", 5,    [0.52, 0.02, 0.42, 0.04], 0.5,   32.0),
        "BA": ("BIH", 5,    [0.78, 0.18, 0.00, 0.04], 0.5,   30.0),
        "SI": ("SVN", 4,    [0.20, 0.60, 0.12, 0.08], 0.5,   22.0),
        "LU": ("LUX", 3,    [0.15, 0.80, 0.00, 0.05], 0.3,   14.0),
        "MK": ("MKD", 3,    [0.48, 0.02, 0.30, 0.20], 0.3,   15.0),
        "CY": ("CYP", 2,    [0.82, 0.06, 0.10, 0.02], 0.2,   8.0),
        "ME": ("MNE", 2,    [0.80, 0.16, 0.00, 0.04], 0.2,   9.0),
        "AD": ("AND", 1,    [0.05, 0.90, 0.00, 0.05], 0.1,   6.0),
        "LI": ("LIE", 0,    [0.70, 0.10, 0.00, 0.20], 0.0,   1.0),
    }

    # Explicit (pie_lon, pie_lat, label_lon, label_lat, use_leader)
    PLACEMENT: dict[str, tuple[float, float, float, float, bool]] = {
        "IS": (-15.5, 64.0, -19.5, 64.6, False),
        "IE": (-9.8,  52.3, -7.8,  53.5, False),
        "UK": (-1.6,  54.4, -2.5,  52.5, False),
        "NO": (8.3,   61.7, 7.8,   59.3, False),
        "SE": (14.6,  58.6, 16.0,  63.4, False),
        "FI": (26.4,  62.6, 26.2,  65.6, False),
        "DK": (9.6,   56.3, 12.2,  56.3, False),
        "EE": (26.0,  58.9, 22.6,  59.0, True),
        "LV": (24.8,  56.8, 28.3,  57.3, True),
        "LT": (24.5,  55.0, 21.2,  54.9, True),
        "NL": (4.8,   52.7, 7.1,   53.3, True),
        "BE": (3.9,   51.0, 6.2,   51.4, True),
        "LU": (5.4,   49.5, 7.3,   50.0, True),
        "DE": (9.6,   50.7, 11.4,  51.8, False),
        "PL": (19.6,  51.8, 17.6,  52.4, False),
        "CZ": (14.1,  49.6, 16.2,  49.9, False),
        "SK": (19.7,  49.0, 23.1,  49.4, True),
        "AT": (16.4,  47.8, 13.7,  47.5, False),
        "HU": (19.5,  47.1, 22.9,  47.7, True),
        "RO": (25.2,  45.9, 22.7,  46.2, False),
        "FR": (2.3,   47.0, 2.3,   48.9, False),
        "CH": (7.7,   46.8, 5.0,   46.7, True),
        "LI": (9.5,   47.1, 10.7,  46.7, True),
        "IT": (11.1,  44.3, 12.6,  42.0, False),
        "SI": (14.4,  45.6, 16.4,  46.3, True),
        "HR": (16.6,  44.9, 14.2,  44.8, True),
        "BA": (17.3,  43.3, 16.3,  42.1, True),
        "ME": (19.1,  42.1, 17.8,  40.9, True),
        "RS": (20.5,  44.7, 22.7,  44.2, True),
        "BG": (25.6,  42.4, 23.7,  42.8, False),
        "MK": (21.6,  41.1, 23.6,  41.4, True),
        "AL": (20.1,  39.6, 18.3,  40.2, True),
        "EL": (23.5,  37.4, 21.8,  39.0, False),
        "PT": (-8.4,  39.9, -7.8,  41.5, False),
        "ES": (-5.0,  39.9, -3.1,  39.6, False),
        "AD": (1.5,   42.5, 3.3,   42.5, False),
        "TR": (35.0,  39.3, 31.8,  39.2, False),
        "CY": (33.3,  35.0, 31.1,  35.0, True),
    }

    world = _load_world_lonlat()

    # Figure AR = 0.900 (reference 2169x2413 -> AR = 0.8989)
    fig = plt.figure(figsize=(9.0, 10.0), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel a: Europe Choropleth Map + Pie Charts
    # ------------------------------------------------------------------
    ax_map = fig.add_axes([0.012, 0.242, 0.976, 0.745], facecolor="#FFFFFF")
    ax_map.set_aspect("equal")
    ax_map.set_axis_off()

    iso3_to_iso2 = {v[0]: k for k, v in DATA.items()}

    def _shift_lonlat(iso3: str, lons: np.ndarray, lats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        if iso3 == "ISL":
            return lons + 2.8, lats + 0.6
        return lons, lats

    for iso3, iso2 in iso3_to_iso2.items():
        if iso3 not in world:
            continue
        _, total_val, _, _, _ = DATA[iso2]
        fc = choro_colors[_bin_index(total_val)]
        for ring in world[iso3]:
            lons, lats = _shift_lonlat(iso3, ring[:, 0], ring[:, 1])
            px, py = _project_laea(lons, lats)
            poly = Polygon(
                np.column_stack([px, py]),
                closed=True,
                facecolor=fc,
                edgecolor="#FFFFFF",
                linewidth=0.72,
                zorder=2,
            )
            ax_map.add_patch(poly)

    bound_lons = np.array([-13.0, 44.0, -17.5, 34.0])
    bound_lats = np.array([34.6, 36.0, 65.0, 70.6])
    bx, by = _project_laea(bound_lons, bound_lats)
    ax_map.set_xlim(bx.min() - 0.008, bx.max() + 0.008)
    ax_map.set_ylim(by.min() - 0.018, by.max() + 0.012)

    pie_r = 0.0128

    for iso2, (iso3, total_val, props, _, _) in DATA.items():
        p_lon, p_lat, l_lon, l_lat, use_leader = PLACEMENT[iso2]
        if iso3 == "ISL":
            p_lon, p_lat = p_lon + 2.8, p_lat + 0.6
            l_lon, l_lat = l_lon + 2.8, l_lat + 0.6
        px, py = _project_laea(np.array([p_lon]), np.array([p_lat]))
        lx, ly = _project_laea(np.array([l_lon]), np.array([l_lat]))
        cx, cy = float(px[0]), float(py[0])
        tx, ty = float(lx[0]), float(ly[0])

        if use_leader:
            ax_map.plot(
                [cx, tx],
                [cy, ty],
                color="#4A4A4A",
                linewidth=0.65,
                solid_capstyle="round",
                zorder=4,
            )

        _draw_pie(ax_map, cx, cy, pie_r, props, cat_colors, zorder=6)

        ax_map.text(
            tx,
            ty,
            iso2,
            fontsize=6.8,
            color="#222222",
            ha="center",
            va="center",
            bbox=dict(
                boxstyle="square,pad=0.16",
                facecolor="#E6EAE8",
                edgecolor="none",
                alpha=0.82,
            ),
            zorder=8,
        )

    # ------------------------------------------------------------------
    # Top-right Legend (inside ax_map axes coords)
    # ------------------------------------------------------------------
    leg_x0 = 0.635
    ax_map.text(
        leg_x0, 0.968,
        "区域开放单元总存量\n（2018 年均值估计）",
        transform=ax_map.transAxes,
        fontsize=8.2,
        color="#1A1A1A",
        ha="left",
        va="top",
        linespacing=1.35,
        zorder=10,
    )
    ax_map.text(
        leg_x0, 0.892,
        "存量 (Mt)",
        transform=ax_map.transAxes,
        fontsize=7.6,
        color="#222222",
        ha="left",
        va="center",
        zorder=10,
    )
    for i, (fc, lab) in enumerate(zip(choro_colors, bin_labels)):
        yy = 0.848 - i * 0.044
        rect = Rectangle(
            (leg_x0, yy - 0.013),
            0.036,
            0.026,
            transform=ax_map.transAxes,
            facecolor=fc,
            edgecolor="#CCCCCC" if i == 0 else "none",
            linewidth=0.45,
            zorder=10,
        )
        ax_map.add_patch(rect)
        ax_map.text(
            leg_x0 + 0.046,
            yy,
            lab,
            transform=ax_map.transAxes,
            fontsize=7.4,
            color="#222222",
            ha="left",
            va="center",
            zorder=10,
        )

    cat_x0 = 0.785
    ax_map.text(
        cat_x0, 0.892,
        "单元类别 (分区)",
        transform=ax_map.transAxes,
        fontsize=7.6,
        color="#222222",
        ha="left",
        va="center",
        zorder=10,
    )
    for i, (cc, lab) in enumerate(zip(cat_colors, cat_labels)):
        yy = 0.848 - i * 0.044
        rect = Rectangle(
            (cat_x0, yy - 0.008),
            0.012,
            0.016,
            transform=ax_map.transAxes,
            facecolor=cc,
            edgecolor="none",
            zorder=10,
        )
        ax_map.add_patch(rect)
        ax_map.text(
            cat_x0 + 0.021,
            yy,
            lab,
            transform=ax_map.transAxes,
            fontsize=7.4,
            color="#222222",
            ha="left",
            va="center",
            zorder=10,
        )

    # ------------------------------------------------------------------
    # Panel b: Overall Composition Pie Chart
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.675, 0.455, 0.305, 0.270], facecolor="none")
    ax_b.set_aspect("equal")
    pie_vals = [312, 883, 1795, 3306]  # blue, green, olive, brown
    pie_cols = [cat_colors[2], cat_colors[0], cat_colors[3], cat_colors[1]]
    ax_b.pie(
        pie_vals,
        colors=pie_cols,
        startangle=90,
        counterclock=False,
        radius=0.80,
        wedgeprops=dict(edgecolor="none", linewidth=0.0),
    )
    ax_b.text(0.10, 0.99, "5%\n312 Mt\n(±1.5%)", fontsize=7.6, color="#1A1A1A", ha="center", va="center", linespacing=1.22)
    ax_b.text(0.92, 0.66, "14%\n883 Mt\n(±2.5%)", fontsize=7.6, color="#1A1A1A", ha="center", va="center", linespacing=1.22)
    ax_b.text(1.00, -0.56, "29%\n1,795 Mt\n(±1.5%)", fontsize=7.6, color="#1A1A1A", ha="center", va="center", linespacing=1.22)
    ax_b.text(-1.05, 0.02, "53%\n3,306 Mt\n(±4.2%)", fontsize=7.6, color="#1A1A1A", ha="center", va="center", linespacing=1.22)
    ax_b.set_xlim(-1.35, 1.35)
    ax_b.set_ylim(-1.12, 1.25)

    # ------------------------------------------------------------------
    # Panel c: 3 Stacked Bar Charts with Uncertainty Whiskers
    # ------------------------------------------------------------------
    c_groups = [
        (
            [0.074, 0.042, 0.156, 0.175],
            ["NO", "UK", "SE", "IS", "IE", "FI"],
            4650,
            [0, 1000, 2000, 3000, 4000],
            ["0", "1,000", "2,000", "3,000", "4,000"],
            0.76,
            False,
        ),
        (
            [0.318, 0.042, 0.296, 0.175],
            ["TR", "RO", "DK", "ES", "DE", "FR", "PL", "IT", "HU", "EE", "LV", "AT", "NL", "LT"],
            785,
            [0, 200, 400, 600],
            ["0", "200", "400", "600"],
            0.78,
            False,
        ),
        (
            [0.695, 0.042, 0.286, 0.175],
            ["CH", "EL", "CZ", "PT", "BE", "HR", "BG", "RS", "SK", "AL", "BA", "SI", "LU", "MK", "CY", "ME", "AD", "LI"],
            224,
            [0, 50, 100, 150, 200],
            ["0", "50", "100", "150", "200"],
            0.78,
            True,
        ),
    ]

    stack_order = [0, 1, 2, 3]

    for rect, codes, ymax, yticks, yticklabels, bw, show_leg in c_groups:
        ax_c = fig.add_axes(rect, facecolor="#FFFFFF")
        xs = np.arange(len(codes))
        for i, code in enumerate(codes):
            _, total_val, props, rng_lo, rng_hi = DATA[code]
            bottom = 0.0
            for idx in stack_order:
                h = total_val * props[idx]
                if h > 0:
                    ax_c.bar(
                        xs[i],
                        h,
                        width=bw,
                        bottom=bottom,
                        color=cat_colors[idx],
                        edgecolor="none",
                        zorder=3,
                    )
                    bottom += h
            ax_c.plot(
                [xs[i], xs[i]],
                [rng_lo, rng_hi],
                color=range_color,
                linewidth=0.85,
                solid_capstyle="butt",
                zorder=4,
            )
            x_off = 0.24 if len(codes) <= 14 else 0.15
            y_off = ymax * 0.022
            ax_c.text(
                xs[i] + x_off,
                total_val + y_off,
                _format_num(total_val),
                fontsize=6.5 if len(codes) <= 14 else 6.0,
                color="#1A1A1A",
                rotation=90,
                ha="center",
                va="bottom",
                zorder=6,
            )

        ax_c.set_ylim(0, ymax)
        ax_c.set_xlim(-0.7, len(codes) - 0.3)
        ax_c.set_yticks(yticks)
        ax_c.set_yticklabels(yticklabels, fontsize=7.0, color="#222222")
        ax_c.set_xticks(xs)
        ax_c.set_xticklabels(codes, fontsize=6.5, color="#222222", rotation=90, ha="center", va="top")
        ax_c.set_ylabel("总存量 (Mt)", fontsize=7.4, color="#1A1A1A", labelpad=4)
        ax_c.tick_params(axis="both", which="major", length=2.8, width=0.65, color="#333333", pad=2.2)
        ax_c.spines["top"].set_visible(False)
        ax_c.spines["right"].set_visible(False)
        ax_c.spines["left"].set_linewidth(0.7)
        ax_c.spines["bottom"].set_linewidth(0.7)
        ax_c.spines["left"].set_color("#333333")
        ax_c.spines["bottom"].set_color("#333333")

        if show_leg:
            handles = [
                Patch(facecolor=mean_swatch, edgecolor="none", label="均值估计"),
                Line2D([0], [0], color=range_color, linewidth=1.05, label="估计区间"),
            ]
            ax_c.legend(
                handles=handles,
                loc="upper right",
                bbox_to_anchor=(0.99, 0.99),
                frameon=False,
                fontsize=7.3,
                handlelength=2.1,
                handletextpad=0.6,
                labelspacing=0.45,
            )

    # ------------------------------------------------------------------
    # Panel letters a, b, c
    # ------------------------------------------------------------------
    fig.text(0.012, 0.980, "a", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.676, 0.708, "b", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.012, 0.228, "c", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
