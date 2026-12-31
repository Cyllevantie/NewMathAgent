import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Ellipse, Polygon, FancyArrowPatch, Rectangle
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Inlined Natural Earth 110m world polygons (standalone, zero external deps)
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


# Great Lakes approximate polygons (lon, lat) for crisp continental US map fidelity
GREAT_LAKES = [
    # Lake Superior
    [(-92.1, 46.7), (-90.9, 46.9), (-89.9, 46.7), (-88.4, 47.0), (-88.0, 47.4),
     (-87.4, 46.6), (-86.1, 46.5), (-84.6, 46.5), (-84.9, 47.1), (-85.8, 47.9),
     (-86.9, 48.8), (-88.3, 48.9), (-89.5, 48.0), (-90.6, 47.6), (-91.7, 47.1)],
    # Lake Michigan
    [(-87.6, 41.7), (-86.9, 41.8), (-86.3, 42.6), (-86.3, 43.8), (-86.0, 44.6),
     (-85.5, 45.3), (-84.8, 45.8), (-85.6, 45.9), (-86.7, 45.8), (-87.5, 45.1),
     (-87.8, 44.5), (-87.6, 43.5), (-87.9, 42.5)],
    # Lake Huron
    [(-84.7, 45.8), (-83.5, 45.4), (-83.2, 44.6), (-83.6, 43.7), (-82.6, 43.9),
     (-82.4, 43.0), (-81.7, 43.6), (-81.4, 44.7), (-80.1, 44.9), (-80.0, 45.5),
     (-80.9, 46.0), (-82.1, 46.1), (-83.6, 46.2), (-84.4, 46.0)],
    # Lake Erie
    [(-83.4, 41.7), (-82.4, 41.4), (-81.5, 41.6), (-80.4, 42.0), (-78.9, 42.8),
     (-79.6, 42.9), (-80.6, 42.7), (-81.6, 42.5), (-82.6, 42.1), (-83.1, 42.0)],
    # Lake Ontario
    [(-79.8, 43.3), (-78.5, 43.3), (-77.2, 43.3), (-76.2, 43.6), (-76.1, 44.1),
     (-76.9, 44.2), (-77.8, 43.9), (-78.8, 43.8), (-79.8, 43.5)],
]

# Simplified continental US state boundaries (lon, lat polylines) for subtle context
STATE_LINES = [
    # WA / OR
    [(-124.0, 46.2), (-119.0, 46.0), (-116.9, 46.0)],
    # OR / CA
    [(-124.2, 42.0), (-120.0, 42.0)],
    # CA / NV
    [(-120.0, 42.0), (-120.0, 39.0), (-114.6, 35.0)],
    # ID / MT / WY
    [(-117.0, 49.0), (-116.0, 49.0), (-116.0, 47.0), (-114.5, 45.6), (-111.0, 44.5), (-111.0, 42.0)],
    # NV / UT
    [(-114.0, 42.0), (-114.0, 37.0)],
    # AZ / NM
    [(-109.0, 37.0), (-109.0, 31.3)],
    # UT / CO
    [(-109.0, 41.0), (-109.0, 37.0)],
    # MT / WY
    [(-111.0, 45.0), (-104.0, 45.0)],
    # WY / CO
    [(-111.0, 41.0), (-104.0, 41.0), (-102.0, 41.0)],
    # CO / NM
    [(-109.0, 37.0), (-103.0, 37.0)],
    # NM / TX
    [(-106.5, 32.0), (-103.0, 32.0), (-103.0, 36.5)],
    # TX panhandle / OK
    [(-103.0, 36.5), (-100.0, 36.5), (-100.0, 34.5), (-96.5, 33.8), (-94.0, 33.6)],
    # ND / SD / NE / KS
    [(-104.0, 46.0), (-96.5, 46.0)],
    [(-104.0, 43.0), (-96.5, 43.0)],
    [(-102.0, 40.0), (-95.3, 40.0)],
    [(-102.0, 37.0), (-94.6, 37.0)],
    # East of Rockies vertical meridian lines
    [(-104.0, 49.0), (-104.0, 41.0)],
    [(-102.0, 41.0), (-102.0, 37.0)],
    # PA borders
    [(-80.52, 42.26), (-80.52, 39.72), (-75.78, 39.72), (-74.75, 41.36), (-75.36, 42.0), (-79.76, 42.0)],
    # NY / OH / WV / VA subtle
    [(-84.8, 41.7), (-80.5, 42.0)],
    [(-82.5, 38.4), (-80.5, 39.7)],
]


def _mix_hex(hex_a: str, hex_b: str, t: float) -> str:
    a = np.array([int(hex_a.lstrip("#")[i:i+2], 16) for i in (0, 2, 4)], dtype=float)
    b = np.array([int(hex_b.lstrip("#")[i:i+2], 16) for i in (0, 2, 4)], dtype=float)
    c = np.clip(np.round((1.0 - t) * a + t * b), 0, 255).astype(int)
    return "#{:02X}{:02X}{:02X}".format(c[0], c[1], c[2])


def _get_colors() -> dict:
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        while len(pal) < 8:
            pal = list(pal) + list(pal)
        return {
            "recolored": True,
            "ocean": pal[0],
            "land": _mix_hex("#F9EFE6", pal[2], 0.14),
            "neighbor": _mix_hex("#EDE5E4", pal[3], 0.16),
            "neighbor_alt": _mix_hex("#E5E5E5", pal[4], 0.16),
            "neighbor_blue": _mix_hex("#E8F3FF", pal[0], 0.22),
            "border_soft": "#B9B4B4",
            "site_black": _mix_hex("#111111", pal[5], 0.35),
            "dot_well": pal[0],
            "dot_mid": pal[1],
            "clusters": {
                "uinta": pal[1],
                "dj": pal[2],
                "sj": pal[0],
                "permian": pal[3],
                "fw": pal[4],
                "pa": pal[5],
            },
        }
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        def _ch(v):
            r, g, b, _ = cm(v)
            return "#{:02X}{:02X}{:02X}".format(int(r * 255), int(g * 255), int(b * 255))
        return {
            "recolored": True,
            "ocean": _ch(0.18),
            "land": _mix_hex("#F9EFE6", _ch(0.88), 0.15),
            "neighbor": _mix_hex("#EDE5E4", _ch(0.72), 0.16),
            "neighbor_alt": _mix_hex("#E5E5E5", _ch(0.62), 0.16),
            "neighbor_blue": _mix_hex("#E8F3FF", _ch(0.28), 0.22),
            "border_soft": "#B9B4B4",
            "site_black": _ch(0.05),
            "dot_well": _ch(0.32),
            "dot_mid": _ch(0.82),
            "clusters": {
                "uinta": _ch(0.78),
                "dj": _ch(0.35),
                "sj": _ch(0.22),
                "permian": _ch(0.62),
                "fw": _ch(0.48),
                "pa": _ch(0.88),
            },
        }
    return {
        "recolored": False,
        "ocean": "#2078B3",
        "land": "#F9EFE6",
        "neighbor": "#F2E9E8",
        "neighbor_alt": "#E5E5E5",
        "neighbor_blue": "#E8F3FF",
        "border_soft": "#C2BCBC",
        "site_black": "#080808",
        "dot_well": "#298DF4",
        "dot_mid": "#C94F3B",
        "clusters": {
            "uinta": "#B83A28",
            "dj": "#006F86",
            "sj": "#2084EF",
            "permian": "#C45805",
            "fw": "#663868",
            "pa": "#B97844",
        },
    }


def _gen_gaussian_blobs(rng: np.random.Generator, centers, n_total: int):
    pts = []
    weights = np.array([c[4] for c in centers], dtype=float)
    weights /= weights.sum()
    counts = np.maximum(1, np.round(weights * n_total).astype(int))
    for (cx, cy, sx, sy, _, angle), cnt in zip(centers, counts):
        dx = rng.normal(0.0, sx, cnt)
        dy = rng.normal(0.0, sy, cnt)
        th = np.deg2rad(angle)
        xr = cx + dx * np.cos(th) - dy * np.sin(th)
        yr = cy + dx * np.sin(th) + dy * np.cos(th)
        pts.append(np.column_stack([xr, yr]))
    return np.vstack(pts)


def _draw_us_background_sites(ax, rng, color_black):
    # Realistic US oil/gas basin clusters (lon, lat, sx, sy, weight, angle_deg)
    basins = [
        # Permian (TX/NM)
        (-103.6, 32.1, 0.55, 0.65, 18, -15),
        (-102.0, 32.0, 0.58, 0.72, 16, 10),
        (-103.2, 31.3, 0.45, 0.40, 8, 25),
        # Eagle Ford / South TX
        (-98.8, 28.4, 1.10, 0.42, 12, 32),
        (-97.5, 29.2, 0.75, 0.48, 8, 35),
        (-98.6, 26.8, 0.45, 0.62, 6, 0),
        # Barnett / Fort Worth & North TX
        (-97.8, 32.9, 0.58, 0.58, 12, 10),
        (-99.5, 33.4, 0.85, 0.65, 7, 15),
        (-96.2, 31.2, 0.75, 0.55, 6, 20),
        # Haynesville / East TX / LA
        (-93.9, 32.2, 0.75, 0.55, 10, -25),
        (-92.0, 30.2, 1.25, 0.45, 6, -5),
        (-90.6, 29.6, 0.85, 0.30, 4, 0),
        # Anadarko / OK / KS / Panhandle
        (-98.2, 35.4, 1.10, 0.85, 18, -10),
        (-97.2, 36.6, 0.90, 0.68, 15, 5),
        (-99.0, 37.6, 1.05, 0.65, 10, 0),
        (-101.2, 36.0, 0.75, 0.55, 9, -20),
        (-100.2, 38.4, 0.95, 0.58, 8, 10),
        (-95.8, 35.2, 0.70, 0.48, 7, 25),
        (-96.0, 37.2, 0.60, 0.55, 6, 15),
        # Appalachian (PA / WV / OH / NY)
        (-80.2, 40.3, 0.95, 1.15, 22, 32),
        (-81.3, 39.2, 0.85, 0.90, 16, 38),
        (-82.5, 38.0, 0.85, 0.75, 10, 35),
        (-78.5, 41.2, 0.85, 0.55, 9, 25),
        (-76.8, 41.7, 0.65, 0.32, 6, 12),
        # Bakken (ND / MT)
        (-103.3, 47.9, 1.15, 0.65, 14, -12),
        (-101.5, 48.0, 0.65, 0.50, 6, 10),
        # Powder River / WY
        (-106.0, 44.0, 0.95, 0.85, 10, -25),
        (-109.2, 42.3, 0.80, 0.45, 7, -15),
        # Denver-Julesburg (CO)
        (-104.7, 40.4, 0.35, 0.38, 10, 15),
        (-103.2, 40.1, 0.55, 0.30, 5, 0),
        # Uinta / Piceance (UT/CO)
        (-109.7, 40.1, 0.48, 0.25, 7, -5),
        (-108.0, 39.6, 0.45, 0.32, 5, -20),
        # San Juan (NM/CO)
        (-107.8, 36.7, 0.55, 0.42, 9, -20),
        # California (San Joaquin + LA)
        (-119.3, 35.4, 0.45, 0.55, 11, -35),
        (-120.4, 36.2, 0.28, 0.38, 4, -30),
        (-118.2, 33.9, 0.28, 0.18, 3, -10),
        # Illinois / Michigan / Mississippi
        (-88.2, 38.6, 0.75, 0.65, 5, 10),
        (-84.5, 43.8, 0.75, 0.55, 4, -15),
        (-89.3, 31.6, 0.55, 0.45, 4, 20),
        # Arkansas / Fayetteville
        (-92.8, 35.3, 0.85, 0.28, 5, 5),
        # Scattered sparse sites along mid-continent/Texas coast
        (-95.2, 29.8, 0.65, 0.55, 6, 15),
        (-96.8, 30.2, 0.85, 0.55, 5, 25),
        (-93.2, 31.1, 0.70, 0.45, 4, 0),
        (-104.2, 38.0, 0.85, 0.55, 3, 10),
        (-100.8, 32.8, 0.65, 0.55, 6, -10),
        (-102.6, 33.6, 0.75, 0.55, 7, 5),
        (-103.5, 34.4, 0.45, 0.35, 3, 0),
        (-99.8, 31.5, 0.75, 0.55, 5, -15),
        (-98.2, 30.5, 0.75, 0.45, 4, 15),
        (-86.8, 33.5, 0.45, 0.35, 3, 25),
        (-85.0, 39.2, 0.60, 0.45, 3, 30),
        (-105.0, 37.3, 0.45, 0.25, 3, -10),
        (-101.6, 44.5, 0.60, 0.35, 2, 0),
        (-91.5, 33.5, 0.55, 0.40, 2, 10),
    ]
    pts = _gen_gaussian_blobs(rng, basins, 15500)
    # Keep roughly inside continental US bounds
    mask = (pts[:, 0] > -124.2) & (pts[:, 0] < -74.0) & (pts[:, 1] > 26.2) & (pts[:, 1] < 48.9)
    # Clip off points that fall into Gulf/Atlantic/Mexico roughly
    mask &= ~((pts[:, 0] < -118.0) & (pts[:, 1] < 33.2))
    mask &= ~((pts[:, 0] < -105.0) & (pts[:, 1] < 31.8))
    mask &= ~((pts[:, 0] > -104.0) & (pts[:, 0] < -99.0) & (pts[:, 1] < 28.5))
    mask &= ~((pts[:, 0] > -97.0) & (pts[:, 1] < 28.2))
    mask &= ~((pts[:, 0] > -94.0) & (pts[:, 1] < 29.0))
    pts = pts[mask]
    # Hollow tiny black circles for authentic Nature point cloud texture
    ax.scatter(
        pts[:, 0], pts[:, 1],
        s=1.8, facecolors="none", edgecolors=color_black,
        linewidths=0.32, alpha=0.45, zorder=5, rasterized=False,
    )
    # Slightly denser inner core
    idx = rng.choice(len(pts), size=min(4200, len(pts)), replace=False)
    ax.scatter(
        pts[idx, 0], pts[idx, 1],
        s=1.2, c=color_black, linewidths=0, alpha=0.38, zorder=6, rasterized=False,
    )


def _draw_panel_a_clusters(ax, rng, colors):
    cc = colors["clusters"]
    # (key, center/blob list, marker_size)
    specs = [
        ("uinta", [(-109.7, 40.05, 0.30, 0.14, 1.0, -5), (-109.25, 40.02, 0.18, 0.10, 0.6, 8)], 2.2),
        ("dj", [(-104.70, 40.38, 0.20, 0.22, 1.0, 20), (-104.92, 40.15, 0.14, 0.14, 0.5, -10)], 2.2),
        ("sj", [(-119.32, 35.35, 0.22, 0.28, 1.0, -35), (-119.85, 35.85, 0.12, 0.18, 0.45, -30), (-118.92, 35.10, 0.12, 0.14, 0.4, -20)], 2.0),
        ("permian", [
            (-103.50, 32.15, 0.42, 0.55, 1.0, -18),
            (-102.95, 31.80, 0.45, 0.48, 0.9, 10),
            (-102.05, 31.95, 0.45, 0.52, 0.95, 12),
            (-103.30, 32.65, 0.38, 0.25, 0.6, 0),
        ], 2.8),
        ("fw", [(-97.78, 32.85, 0.36, 0.42, 1.0, 10), (-97.45, 32.55, 0.22, 0.25, 0.55, -15)], 2.4),
        ("pa", [
            (-76.60, 41.78, 0.52, 0.22, 1.0, 8),
            (-75.85, 41.82, 0.32, 0.18, 0.7, 15),
            (-79.65, 40.72, 0.36, 0.42, 0.85, 30),
            (-80.22, 40.02, 0.32, 0.32, 0.75, 22),
        ], 2.5),
    ]
    for key, blobs, sz in specs:
        n_pts = 950 if key == "permian" else (650 if key == "pa" else 340)
        pts = _gen_gaussian_blobs(rng, blobs, n_pts)
        ax.scatter(
            pts[:, 0], pts[:, 1],
            s=sz, c=cc[key], linewidths=0, alpha=0.88, zorder=8, rasterized=False,
        )

    # Callout labels with crisp leader lines (no overlaps!)
    labels = [
        ("尤因塔区", (-109.75, 40.06), (-113.5, 40.06), "right", "center"),
        ("丹佛-\n朱尔斯堡区", (-104.72, 40.58), (-104.72, 43.30), "center", "bottom"),
        ("圣华金区", (-119.15, 35.35), (-115.6, 35.35), "left", "center"),
        ("二叠纪区", (-103.85, 32.65), (-107.2, 32.65), "right", "center"),
        ("沃斯堡区", (-97.25, 33.15), (-94.2, 33.15), "left", "center"),
        ("宾夕法尼亚区", (-76.10, 41.78), (-74.3, 41.78), "left", "center"),
    ]
    for txt, xy, xytext, ha, va in labels:
        ax.annotate(
            txt, xy=xy, xytext=xytext,
            ha=ha, va=va, fontsize=7.6, color="#111111", zorder=12,
            linespacing=1.1,
            arrowprops=dict(arrowstyle="-", color="#111111", lw=0.75, shrinkA=1.5, shrinkB=1.5),
            bbox=dict(boxstyle="square,pad=0.10", facecolor=colors["land"], edgecolor="none", alpha=0.65),
        )


def _format_lon_ticks(ax, vals):
    ax.set_xticks(vals)
    ax.set_xticklabels([f"{abs(int(v))}" for v in vals], fontsize=7.4)


def _format_lat_ticks(ax, vals):
    ax.set_yticks(vals)
    ax.set_yticklabels([f"{int(v)}" for v in vals], fontsize=7.4)


def _style_map_axis(ax, lw=0.75):
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(lw)
    ax.tick_params(direction="out", length=2.8, width=0.65, color="#111111", pad=2.0)


def _draw_panel_b_permian(ax, rng, colors):
    ax.set_facecolor(colors["land"])
    # Subtle NM state shading (left of -103, north of 32)
    ax.add_patch(Rectangle((-105.0, 32.0), 2.0, 2.0, facecolor=colors["neighbor"], edgecolor="none", zorder=0))
    # Subtle state border lines
    ax.plot([-105.0, -103.0, -103.0], [32.0, 32.0, 34.0], color=colors["border_soft"], lw=0.8, zorder=1)
    # Small blue lake/border artifact at bottom-left matching reference
    ax.plot([-105.0, -104.88, -104.82, -104.68], [30.62, 30.48, 30.28, 30.0], color=colors["ocean"], lw=1.6, zorder=2)

    # Dense grey background well-site clouds (Delaware & Midland basins + ring-like halo in TX)
    grey_blobs = [
        (-103.75, 32.15, 0.36, 0.42, 22, -18),
        (-103.15, 31.82, 0.25, 0.45, 16, -8),
        (-102.05, 32.05, 0.34, 0.48, 18, 12),
        (-101.65, 31.65, 0.38, 0.35, 10, -25),
        (-104.30, 33.40, 0.22, 0.22, 4, 10),
        (-100.85, 30.85, 0.35, 0.32, 6, 30),
        (-101.30, 31.10, 0.32, 0.22, 5, -10),
        (-102.85, 31.45, 0.25, 0.32, 8, 25),
        (-103.55, 31.18, 0.32, 0.20, 7, 15),
        (-101.85, 33.15, 0.42, 0.28, 7, -15),
        (-100.90, 32.45, 0.28, 0.42, 6, 20),
    ]
    gpts = _gen_gaussian_blobs(rng, grey_blobs, 9000)
    # Add distinctive curved Permian Midland outer ridge / arc dots seen in the reference
    ang = rng.uniform(-0.3, 4.1, 2200)
    rad = rng.normal(1.02, 0.06, 2200)
    arc_x = -101.95 + rad * np.cos(ang) * 0.88
    arc_y = 32.55 + rad * np.sin(ang) * 0.92
    gpts = np.vstack([gpts, np.column_stack([arc_x, arc_y])])
    ax.scatter(gpts[:, 0], gpts[:, 1], s=0.9, c="#4A4A4A", alpha=0.22, linewidths=0, zorder=2, rasterized=False)

    # Blue well-site emissions & red midstream emissions
    em_blobs_w = [
        (-103.85, 32.12, 0.30, 0.36, 1.0, -15),
        (-103.55, 31.65, 0.26, 0.28, 0.8, 12),
        (-103.85, 32.68, 0.28, 0.14, 0.55, 5),
        (-102.05, 31.95, 0.26, 0.34, 0.85, 10),
    ]
    em_blobs_m = [
        (-103.75, 32.20, 0.34, 0.38, 1.0, -18),
        (-103.22, 32.10, 0.18, 0.38, 0.75, -10),
        (-103.48, 31.55, 0.24, 0.25, 0.65, 20),
        (-101.98, 31.98, 0.28, 0.36, 0.85, 12),
    ]
    pw = _gen_gaussian_blobs(rng, em_blobs_w, 1250)
    pm = _gen_gaussian_blobs(rng, em_blobs_m, 950)
    ax.scatter(pm[:, 0], pm[:, 1], s=1.8, c=colors["dot_mid"], alpha=0.72, linewidths=0, zorder=4, rasterized=False)
    ax.scatter(pw[:, 0], pw[:, 1], s=1.8, c=colors["dot_well"], alpha=0.72, linewidths=0, zorder=5, rasterized=False)

    ax.set_xlim(-105.0, -100.0)
    ax.set_ylim(30.0, 34.0)
    _format_lon_ticks(ax, [-105, -104, -103, -102, -101, -100])
    _format_lat_ticks(ax, [30, 31, 32, 33, 34])
    ax.set_xlabel("经度 (°W)", fontsize=7.6, labelpad=2.5)
    ax.set_ylabel("纬度 (°N)", fontsize=7.6, labelpad=2.5)
    ax.set_title("二叠纪区（新墨西哥州、得克萨斯州）", fontsize=8.0, loc="left", pad=4.0, color="#111111")
    _style_map_axis(ax)


def _draw_panel_b_sj(ax, rng, colors):
    ax.set_facecolor(colors["land"])
    # Pacific ocean corner (bottom-left of San Joaquin zoom)
    coast = [(-121.0, 35.0), (-120.62, 35.0), (-120.68, 35.18), (-120.85, 35.22),
             (-120.88, 35.38), (-121.0, 35.48)]
    ax.add_patch(Polygon(coast, closed=True, facecolor=colors["ocean"], edgecolor="#1E5F8A", lw=0.6, zorder=1))

    # Elongated NW-SE San Joaquin oilfields
    gpts = _gen_gaussian_blobs(rng, [
        (-119.60, 35.55, 0.14, 0.25, 1.0, -35),
        (-119.35, 35.22, 0.18, 0.20, 1.2, -32),
        (-118.92, 35.42, 0.08, 0.12, 0.7, -25),
        (-120.38, 36.22, 0.06, 0.10, 0.35, -30),
    ], 1100)
    ax.scatter(gpts[:, 0], gpts[:, 1], s=0.9, c="#555555", alpha=0.22, linewidths=0, zorder=2, rasterized=False)

    pw = _gen_gaussian_blobs(rng, [
        (-119.62, 35.54, 0.08, 0.18, 0.9, -35),
        (-119.42, 35.25, 0.14, 0.12, 1.2, -28),
        (-118.98, 35.41, 0.06, 0.08, 0.7, -25),
        (-120.38, 36.24, 0.03, 0.06, 0.25, -25),
    ], 220)
    pm = _gen_gaussian_blobs(rng, [
        (-119.60, 35.52, 0.09, 0.17, 0.85, -35),
        (-119.40, 35.23, 0.15, 0.11, 1.15, -25),
        (-118.96, 35.39, 0.06, 0.07, 0.55, -20),
        (-120.38, 36.22, 0.03, 0.05, 0.25, -25),
    ], 190)
    ax.scatter(pm[:, 0], pm[:, 1], s=1.9, c=colors["dot_mid"], alpha=0.80, linewidths=0, zorder=4, rasterized=False)
    ax.scatter(pw[:, 0], pw[:, 1], s=1.9, c=colors["dot_well"], alpha=0.80, linewidths=0, zorder=5, rasterized=False)

    ax.set_xlim(-121.0, -118.5)
    ax.set_ylim(35.0, 36.65)
    _format_lon_ticks(ax, [-121, -120, -119])
    _format_lat_ticks(ax, [35, 36])
    ax.set_xlabel("经度 (°W)", fontsize=7.6, labelpad=2.0)
    ax.set_ylabel("纬度 (°N)", fontsize=7.6, labelpad=2.0)
    ax.set_title("圣华金区（加利福尼亚州）", fontsize=7.9, loc="left", pad=4.0, color="#111111")
    _style_map_axis(ax)


def _draw_panel_b_dj(ax, rng, colors):
    ax.set_facecolor(colors["land"])
    # Neighboring states around CO corner: WY (top-left), NE (top-right), KS (bottom-right)
    ax.add_patch(Rectangle((-106.0, 41.0), 1.95, 1.0, facecolor=colors["neighbor"], edgecolor=colors["border_soft"], lw=0.6, zorder=0))
    ax.add_patch(Rectangle((-104.05, 41.0), 2.05, 1.0, facecolor=colors["neighbor_alt"], edgecolor=colors["border_soft"], lw=0.6, zorder=0))
    ax.add_patch(Rectangle((-102.05, 39.0), 0.15, 2.0, facecolor=colors["neighbor_blue"], edgecolor=colors["border_soft"], lw=0.6, zorder=0))
    ax.plot([-106.0, -102.05, -102.05], [41.0, 41.0, 39.0], color=colors["border_soft"], lw=0.7, zorder=1)

    gpts = _gen_gaussian_blobs(rng, [
        (-104.70, 40.38, 0.22, 0.22, 1.5, 20),
        (-104.95, 40.15, 0.14, 0.12, 0.6, -15),
        (-104.25, 40.72, 0.16, 0.14, 0.45, 5),
        (-102.45, 40.15, 0.12, 0.15, 0.25, 0),
    ], 1500)
    ax.scatter(gpts[:, 0], gpts[:, 1], s=0.9, c="#555555", alpha=0.25, linewidths=0, zorder=2, rasterized=False)

    pw = _gen_gaussian_blobs(rng, [(-104.72, 40.35, 0.16, 0.18, 1.0, 18)], 74)
    pm = _gen_gaussian_blobs(rng, [(-104.70, 40.34, 0.18, 0.18, 1.0, 15)], 53)
    ax.scatter(pm[:, 0], pm[:, 1], s=2.0, c=colors["dot_mid"], alpha=0.82, linewidths=0, zorder=4, rasterized=False)
    ax.scatter(pw[:, 0], pw[:, 1], s=2.0, c=colors["dot_well"], alpha=0.82, linewidths=0, zorder=5, rasterized=False)

    ax.set_xlim(-106.0, -102.0)
    ax.set_ylim(39.0, 42.0)
    _format_lon_ticks(ax, [-106, -105, -104, -103, -102])
    _format_lat_ticks(ax, [39, 40, 41, 42])
    ax.set_xlabel("经度 (°W)", fontsize=7.6, labelpad=2.0)
    ax.set_ylabel("纬度 (°N)", fontsize=7.6, labelpad=2.0)
    ax.set_title("丹佛-朱尔斯堡区（科罗拉多州）", fontsize=7.9, loc="left", pad=4.0, color="#111111")
    _style_map_axis(ax)


def _draw_panel_b_uinta(ax, rng, colors):
    ax.set_facecolor(colors["land"])
    # CO strip on right edge (east of -109.05)
    ax.add_patch(Rectangle((-109.05, 39.0), 0.20, 2.0, facecolor=colors["neighbor_blue"], edgecolor=colors["border_soft"], lw=0.6, zorder=0))

    gpts = _gen_gaussian_blobs(rng, [
        (-109.65, 40.08, 0.30, 0.14, 1.2, 5),
        (-110.25, 40.15, 0.22, 0.12, 0.6, -10),
        (-110.75, 39.65, 0.14, 0.10, 0.25, 0),
        (-109.95, 40.42, 0.15, 0.08, 0.3, 10),
    ], 1100)
    ax.scatter(gpts[:, 0], gpts[:, 1], s=0.9, c="#808080", alpha=0.18, linewidths=0, zorder=2, rasterized=False)

    pw = _gen_gaussian_blobs(rng, [(-109.52, 40.08, 0.22, 0.11, 1.0, 8)], 56)
    pm = _gen_gaussian_blobs(rng, [(-109.48, 40.05, 0.20, 0.10, 1.0, 5)], 52)
    ax.scatter(pm[:, 0], pm[:, 1], s=2.2, c=colors["dot_mid"], alpha=0.82, linewidths=0, zorder=4, rasterized=False)
    ax.scatter(pw[:, 0], pw[:, 1], s=2.2, c=colors["dot_well"], alpha=0.82, linewidths=0, zorder=5, rasterized=False)

    ax.set_xlim(-111.5, -108.9)
    ax.set_ylim(39.0, 41.0)
    _format_lon_ticks(ax, [-111, -110, -109])
    _format_lat_ticks(ax, [39, 40, 41])
    ax.set_xlabel("经度 (°W)", fontsize=7.6, labelpad=2.0)
    ax.set_ylabel("纬度 (°N)", fontsize=7.6, labelpad=2.0)
    ax.set_title("尤因塔区（犹他州）", fontsize=7.9, loc="left", pad=4.0, color="#111111")
    _style_map_axis(ax)


def _draw_panel_b_pa(ax, rng, colors):
    ax.set_facecolor(colors["neighbor_blue"])
    # PA polygon
    pa_poly = [
        (-80.52, 42.26), (-80.52, 39.72), (-75.78, 39.72),
        (-75.20, 39.88), (-74.75, 40.15), (-75.15, 40.75),
        (-74.78, 41.36), (-75.36, 42.00), (-79.76, 42.00),
    ]
    # OH/WV border left
    ax.add_patch(Rectangle((-80.85, 39.45), 0.35, 2.85, facecolor=colors["neighbor"], edgecolor="none", zorder=0))
    # MD/DE bottom
    ax.add_patch(Rectangle((-80.52, 39.45), 5.0, 0.27, facecolor=colors["neighbor"], edgecolor="none", zorder=0))
    ax.add_patch(Polygon(pa_poly, closed=True, facecolor=colors["land"], edgecolor=colors["border_soft"], lw=0.75, zorder=1))
    # Tiny Erie corner water
    erie = [(-80.55, 42.05), (-80.12, 42.20), (-79.75, 42.32), (-80.55, 42.32)]
    ax.add_patch(Polygon(erie, closed=True, facecolor=colors["ocean"], edgecolor="none", alpha=0.85, zorder=2))

    # Marcellus/Utica diagonal bands
    gpts = _gen_gaussian_blobs(rng, [
        (-79.65, 40.55, 0.42, 0.58, 1.5, -28),
        (-79.05, 41.45, 0.38, 0.32, 0.9, -20),
        (-80.15, 39.98, 0.28, 0.28, 0.95, -18),
        (-76.35, 41.72, 0.55, 0.22, 0.45, 5),
        (-78.05, 41.32, 0.38, 0.22, 0.35, -10),
    ], 3400)
    # Keep roughly inside PA box
    m_pa = (gpts[:, 0] > -80.48) & (gpts[:, 0] < -75.25) & (gpts[:, 1] > 39.75) & (gpts[:, 1] < 41.98)
    gpts = gpts[m_pa]
    ax.scatter(gpts[:, 0], gpts[:, 1], s=0.9, c="#555555", alpha=0.28, linewidths=0, zorder=2, rasterized=False)

    # Dark black cluster in NW PA near Warren/McKean matching reference
    nw = _gen_gaussian_blobs(rng, [(-79.10, 41.72, 0.22, 0.14, 1.0, 20)], 220)
    ax.scatter(nw[:, 0], nw[:, 1], s=1.3, c="#1A1A1A", alpha=0.65, linewidths=0, zorder=3, rasterized=False)

    # SW & NE colored dots
    pw = _gen_gaussian_blobs(rng, [(-80.22, 39.95, 0.20, 0.18, 0.75, 10), (-76.15, 41.78, 0.35, 0.10, 0.35, 5)], 64)
    pm = _gen_gaussian_blobs(rng, [(-80.28, 40.02, 0.18, 0.18, 0.65, 10), (-76.25, 41.76, 0.32, 0.10, 0.35, 5)], 23)
    ax.scatter(pm[:, 0], pm[:, 1], s=2.2, c=colors["dot_mid"], alpha=0.82, linewidths=0, zorder=4, rasterized=False)
    ax.scatter(pw[:, 0], pw[:, 1], s=2.2, c=colors["dot_well"], alpha=0.82, linewidths=0, zorder=5, rasterized=False)

    ax.set_xlim(-80.75, -74.75)
    ax.set_ylim(39.48, 42.28)
    _format_lon_ticks(ax, [-80, -79, -78, -77, -76, -75])
    _format_lat_ticks(ax, [40, 41, 42])
    ax.set_xlabel("经度 (°W)", fontsize=7.6, labelpad=2.0)
    ax.set_ylabel("纬度 (°N)", fontsize=7.6, labelpad=2.0)
    ax.set_title("宾夕法尼亚州", fontsize=7.9, loc="left", pad=4.0, color="#111111")
    _style_map_axis(ax)


def _draw_dot_stats_line(fig, x_center, y_pos, n_blue, n_red, visits_str, colors, fontsize=7.0):
    """Draw compact single-line colored-dot statistics caption below each zoom map."""
    # Measure using simple spaced artists via transFigure
    txt_items = [
        (colors["dot_well"], f"n = {n_blue}"),
        (colors["dot_mid"], f"n = {n_red}"),
        (colors["site_black"], f"访问次数 {visits_str}"),
    ]
    # Approximate horizontal span in figure fraction
    char_w = fontsize * 0.00095
    widths = []
    for _, label in txt_items:
        # CJK chars roughly 1.7x ascii width
        w = sum(0.0086 if ord(ch) > 127 else 0.0046 for ch in label) * (fontsize / 7.0) + 0.014
        widths.append(w)
    gap = 0.011
    total_w = sum(widths) + gap * (len(widths) - 1)
    x = x_center - total_w / 2.0
    for (col, label), w in zip(txt_items, widths):
        fig.patches.append(
            Ellipse(
                (x + 0.004, y_pos + 0.001),
                width=0.0072, height=0.0055,
                facecolor=col, edgecolor="none",
                transform=fig.transFigure, zorder=10,
            )
        )
        fig.text(
            x + 0.010, y_pos, label,
            ha="left", va="center", fontsize=fontsize, color="#111111",
        )
        x += w + gap


def _draw_flowchart(ax, colors):
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 30)
    ax.axis("off")

    box_lw = 0.95
    box_fc = "#FFFFFF"
    box_ec = "#111111"

    def add_box(x, y, w, h, text, fontsize=8.0):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=box_fc, edgecolor=box_ec, lw=box_lw, zorder=3))
        ax.text(
            x + w / 2.0, y + h / 2.0, text,
            ha="center", va="center", fontsize=fontsize, color="#111111",
            linespacing=1.35, zorder=4,
        )

    # Top row boxes
    add_box(8.0, 18.6, 20.8, 9.6, "巡检飞行器\n在站点上方\n开展测量")
    add_box(32.8, 18.6, 15.8, 9.6, "检测到\n排放信号")
    add_box(52.4, 18.6, 16.4, 9.6, "计入\n不确定性")
    add_box(72.6, 18.6, 19.2, 9.6, "估算受测站点\n排放总量")

    # Bottom row boxes
    add_box(32.8, 3.6, 15.8, 9.6, "未检出排放/\n低于转换阈值")
    add_box(52.4, 3.6, 16.4, 9.6, "模拟\n排放量")
    add_box(72.6, 3.6, 19.2, 9.6, "汇总所有受访\n站点估算值")

    # Arrows
    arrow_kw = dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=0.95, mutation_scale=11)
    # 1 -> 2 (top)
    ax.add_patch(FancyArrowPatch((29.2, 23.4), (32.4, 23.4), **arrow_kw))
    # 1 -> bottom-left (diagonal)
    ax.add_patch(FancyArrowPatch((29.0, 18.4), (32.5, 13.5), **arrow_kw))
    # 2 -> 3 (top)
    ax.add_patch(FancyArrowPatch((49.0, 23.4), (52.0, 23.4), **arrow_kw))
    # 3 -> 4 (top)
    ax.add_patch(FancyArrowPatch((69.2, 23.4), (72.2, 23.4), **arrow_kw))
    # bottom 1 -> bottom 2
    ax.add_patch(FancyArrowPatch((49.0, 8.4), (52.0, 8.4), **arrow_kw))
    # bottom 2 -> top 4 (diagonal)
    ax.add_patch(FancyArrowPatch((69.1, 13.5), (72.3, 18.3), **arrow_kw))
    # top 4 -> bottom 3 (vertical down)
    ax.add_patch(FancyArrowPatch((82.2, 18.2), (82.2, 13.6), **arrow_kw))

    # Right bracket + rotated label
    bx = 93.0
    ax.plot([bx, bx + 1.0, bx + 1.0, bx], [28.2, 28.2, 3.6, 3.6], color="#111111", lw=0.9)
    ax.text(
        96.4, 15.9, "重复分析 1,000 次",
        rotation=90, ha="center", va="center", fontsize=8.0, color="#111111",
    )

    # --- Minimalist isometric aircraft + well site illustration (bottom-left) ---
    # Isometric pad diamond
    pad = np.array([[1.6, 6.4], [12.5, 12.2], [23.4, 6.4], [12.5, 0.2]])
    ax.add_patch(Polygon(pad, closed=True, facecolor="#FFFFFF", edgecolor="#111111", lw=1.0, zorder=2))

    # Cylindrical tank on pad
    tank_x, tank_y, tank_rx, tank_ry, tank_h = 15.2, 8.2, 4.3, 1.35, 3.3
    # Tank side body
    body_pts = [
        (tank_x - tank_rx, tank_y),
        (tank_x - tank_rx, tank_y + tank_h),
        (tank_x + tank_rx, tank_y + tank_h),
        (tank_x + tank_rx, tank_y),
    ]
    ax.add_patch(Polygon(body_pts, closed=True, facecolor="#555555", edgecolor="#222222", lw=0.6, zorder=3))
    ax.add_patch(Ellipse((tank_x, tank_y), width=2 * tank_rx, height=2 * tank_ry, facecolor="#555555", edgecolor="#222222", lw=0.6, zorder=3))
    ax.add_patch(Ellipse((tank_x, tank_y + tank_h), width=2 * tank_rx, height=2 * tank_ry, facecolor="#6E6E6E", edgecolor="#222222", lw=0.65, zorder=4))

    # Two miniature pumpjack icons
    for px, py in [(7.8, 5.5), (12.8, 4.3)]:
        # Base skid
        ax.plot([px - 1.3, px + 1.4], [py, py + 0.1], color="#111111", lw=1.1, zorder=5)
        # A-frame legs
        ax.plot([px - 0.8, px], [py, py + 3.0], color="#111111", lw=1.0, zorder=5)
        ax.plot([px + 0.8, px], [py, py + 3.0], color="#111111", lw=1.0, zorder=5)
        # Walking beam
        ax.plot([px - 1.8, px + 1.6], [py + 3.55, py + 2.55], color="#111111", lw=1.35, zorder=6)
        # Horsehead arc/block
        ax.plot([px - 1.9, px - 1.75], [py + 3.9, py + 2.95], color="#111111", lw=1.6, zorder=6)
        ax.plot([px - 1.82, px - 1.82], [py + 2.95, py + 0.15], color="#111111", lw=0.7, zorder=5)
        # Counterweight
        ax.add_patch(Rectangle((px + 1.2, py + 1.65), 0.7, 0.85, facecolor="#111111", edgecolor="#111111", lw=0.4, zorder=6))

    # Leader line & label for site
    ax.plot([14.4, 22.8], [3.6, 3.6], color="#111111", lw=0.85, zorder=6)
    ax.text(23.5, 3.6, "监测站点", ha="left", va="center", fontsize=8.0, color="#111111")

    # Crisp black silhouette of survey aircraft above the pad
    # Fuselage
    fuse = [
        (10.5, 16.0), (14.2, 16.0), (18.5, 15.65), (21.5, 15.15),
        (22.6, 14.55), (22.3, 14.20), (20.4, 14.08), (15.0, 14.20),
        (10.8, 14.55), (9.9, 15.05),
    ]
    ax.add_patch(Polygon(fuse, closed=True, facecolor="#080808", edgecolor="none", zorder=7))
    # Tail vertical fin
    fin = [(11.0, 15.8), (12.0, 17.75), (13.3, 17.75), (13.6, 15.9)]
    ax.add_patch(Polygon(fin, closed=True, facecolor="#080808", edgecolor="none", zorder=7))
    # Tail horizontal stabilizer
    stab = [(10.3, 15.85), (11.6, 16.45), (12.4, 16.25), (11.2, 15.6)]
    ax.add_patch(Polygon(stab, closed=True, facecolor="#080808", edgecolor="none", zorder=7))
    # Near wing (swept downward toward front-left)
    w_near = [(15.2, 14.65), (18.0, 14.60), (16.4, 12.60), (14.8, 12.85)]
    ax.add_patch(Polygon(w_near, closed=True, facecolor="#080808", edgecolor="none", zorder=8))
    # Far wing (angled up-right)
    w_far = [(16.5, 15.70), (18.3, 15.65), (19.9, 16.95), (18.8, 17.05)]
    ax.add_patch(Polygon(w_far, closed=True, facecolor="#080808", edgecolor="none", zorder=6))
    # Wing struts / tiny nose prop highlight
    ax.plot([22.55, 22.8], [15.15, 13.75], color="#080808", lw=0.75, zorder=7)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _get_colors()
    rng = np.random.default_rng(20260401)
    world = load_world_lonlat()

    # Exact aspect ratio of reference (1473 x 1934 -> AR = 0.7616)
    fig = plt.figure(figsize=(8.0, 10.504), facecolor="#FFFFFF")

    # ================= PANEL A: Continental US Map =================
    ax_a = fig.add_axes([0.098, 0.702, 0.874, 0.270])
    ax_a.set_facecolor(colors["ocean"])

    # Draw North America background countries (CAN, MEX slightly tinted, USA cream)
    for code, fc, z in [("CAN", colors["neighbor"], 1), ("MEX", colors["neighbor"], 1), ("USA", colors["land"], 2)]:
        for ring in world.get(code, []):
            ax_a.add_patch(Polygon(
                ring, closed=True,
                facecolor=fc, edgecolor=colors["border_soft"], lw=0.75, zorder=z,
            ))

    # Draw Great Lakes cutouts in ocean blue
    for gl in GREAT_LAKES:
        ax_a.add_patch(Polygon(
            gl, closed=True, facecolor=colors["ocean"],
            edgecolor=colors["border_soft"], lw=0.45, zorder=3,
        ))

    # Draw subtle continental US state borders
    for seg in STATE_LINES:
        xs, ys = zip(*seg)
        ax_a.plot(xs, ys, color=colors["border_soft"], lw=0.45, alpha=0.12, zorder=4)

    # Dense site cloud + 6 highlighted basin clusters
    _draw_us_background_sites(ax_a, rng, colors["site_black"])
    _draw_panel_a_clusters(ax_a, rng, colors)

    ax_a.set_xlim(-130.0, -65.0)
    ax_a.set_ylim(25.0, 50.0)
    _format_lon_ticks(ax_a, [-130, -120, -110, -100, -90, -80, -70])
    _format_lat_ticks(ax_a, [25, 30, 35, 40, 45, 50])
    ax_a.set_xlabel("经度 (°W)", fontsize=8.2, labelpad=3.0)
    ax_a.set_ylabel("纬度 (°N)", fontsize=8.2, labelpad=4.0)
    _style_map_axis(ax_a, lw=0.8)

    fig.text(0.014, 0.978, "a", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    # ================= PANEL B: Legend + 5 Zoom Maps =================
    fig.text(0.014, 0.656, "b", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    # Shared legend row
    leg_y = 0.635
    leg_items = [
        (0.056, colors["site_black"], "监测站点"),
        (0.168, colors["dot_well"], "站点排放"),
        (0.285, colors["dot_mid"], "中游排放"),
    ]
    for lx, lcol, ltxt in leg_items:
        fig.patches.append(
            Ellipse(
                (lx, leg_y), width=0.0108, height=0.0082,
                facecolor=lcol, edgecolor="none", transform=fig.transFigure, zorder=10,
            )
        )
        fig.text(lx + 0.011, leg_y, ltxt, ha="left", va="center", fontsize=8.2, color="#111111")

    # Left large panel: Permian
    ax_perm = fig.add_axes([0.058, 0.340, 0.368, 0.254])
    _draw_panel_b_permian(ax_perm, rng, colors)
    _draw_dot_stats_line(fig, 0.242, 0.286, "4,062", "3,139", "375,906", colors, fontsize=7.0)

    # Top-mid panel: San Joaquin
    ax_sj = fig.add_axes([0.498, 0.472, 0.218, 0.122])
    _draw_panel_b_sj(ax_sj, rng, colors)
    _draw_dot_stats_line(fig, 0.607, 0.427, "352", "423", "481,430", colors, fontsize=6.8)

    # Top-right panel: Denver-Julesburg
    ax_dj = fig.add_axes([0.788, 0.472, 0.184, 0.122])
    _draw_panel_b_dj(ax_dj, rng, colors)
    _draw_dot_stats_line(fig, 0.878, 0.427, "74", "53", "79,043", colors, fontsize=6.8)

    # Bottom-mid panel: Uinta
    ax_ui = fig.add_axes([0.498, 0.286, 0.158, 0.112])
    _draw_panel_b_uinta(ax_ui, rng, colors)
    _draw_dot_stats_line(fig, 0.577, 0.240, "56", "52", "18,912", colors, fontsize=6.8)

    # Bottom-right panel: Pennsylvania
    ax_pa = fig.add_axes([0.715, 0.286, 0.258, 0.112])
    _draw_panel_b_pa(ax_pa, rng, colors)
    _draw_dot_stats_line(fig, 0.844, 0.240, "64", "23", "22,095", colors, fontsize=6.8)

    # ================= PANEL C: Measurement Flowchart =================
    fig.text(0.014, 0.220, "c", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")
    ax_c = fig.add_axes([0.012, 0.008, 0.976, 0.214])
    _draw_flowchart(ax_c, colors)

    # Save with exact fixed figure geometry (tight pad=0.08 keeps AR ~0.762)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
