# -*- coding: utf-8 -*-
"""d00926: 三区域极端风暴损毁空间分布地图 (1:1 Nature 风格纯 Matplotlib 复刻)."""
import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize, to_rgba
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch, Polygon, Rectangle
import matplotlib.colorbar as mcolorbar
import numpy as np
from scipy.spatial import Voronoi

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

# --- Inlined offline Natural Earth 110m world polygons (zero external deps) ---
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


def _resolve_theme():
    """Return (cmap, water_color, land_color, road_color, border_color)."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    default_stops = [
        "#FCF6F4",
        "#FADCD3",
        "#F5B0A0",
        "#F06A57",
        "#D93529",
        "#B92A2A",
        "#7F1117",
        "#4E0409",
    ]
    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        cols = [base_cmap(t) for t in np.linspace(0.08, 0.96, 7)]
        cmap = LinearSegmentedColormap.from_list("override_cmap", cols)
        c0 = np.array(to_rgba(base_cmap(0.28))[:3])
        water_rgb = tuple(np.clip(0.55 * np.array([0.831, 0.855, 0.859]) + 0.45 * c0, 0, 1))
        land_rgb = tuple(np.clip(0.92 * np.array([0.976, 0.976, 0.973]) + 0.08 * c0, 0, 1))
        return cmap, water_rgb, land_rgb, "#E0E2E2", "#9A9A9A"

    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = ["#2E86AB", "#F6AE2D", "#D1495B"]
        c_mid = np.array(to_rgba(pal[1])[:3])
        c_hi = np.array(to_rgba(pal[0])[:3])
        c_dark = tuple(np.clip(0.45 * c_hi, 0, 1))
        stops = ["#F7F7F7", tuple(0.35 * c_mid + 0.65), tuple(c_mid), tuple(c_hi), c_dark]
        cmap = LinearSegmentedColormap.from_list("override_pal", stops)
        c0 = np.array(to_rgba(pal[0])[:3])
        water_rgb = tuple(np.clip(0.55 * np.array([0.831, 0.855, 0.859]) + 0.45 * c0, 0, 1))
        land_rgb = tuple(np.clip(0.93 * np.array([0.976, 0.976, 0.973]) + 0.07 * c0, 0, 1))
        return cmap, water_rgb, land_rgb, "#E0E2E2", "#9A9A9A"

    cmap = LinearSegmentedColormap.from_list("damage_seq", default_stops)
    return cmap, "#D4DADB", "#FAF9F8", "#E6E6E5", "#9B9B9B"


def _make_clip_path(polys: list[np.ndarray]) -> MplPath:
    verts = []
    codes = []
    for p in polys:
        pts = np.asarray(p, dtype=np.float64)
        if not np.allclose(pts[0], pts[-1]):
            pts = np.vstack([pts, pts[0]])
        verts.append(pts)
        c = np.full(len(pts), MplPath.LINETO, dtype=np.uint8)
        c[0] = MplPath.MOVETO
        c[-1] = MplPath.CLOSEPOLY
        codes.append(c)
    return MplPath(np.vstack(verts), np.concatenate(codes))


def _voronoi_cells_in_box(seeds: np.ndarray, bbox: tuple[float, float, float, float]):
    """Return finite Voronoi polygon vertices for each seed inside bbox using mirror reflections."""
    xmin, xmax, ymin, ymax = bbox
    dx = xmax - xmin
    dy = ymax - ymin
    # Mirror padding ensures all original seeds have bounded Voronoi cells
    pad = np.vstack([
        seeds,
        np.column_stack([2 * xmin - seeds[:, 0] - 0.1 * dx, seeds[:, 1]]),
        np.column_stack([2 * xmax - seeds[:, 0] + 0.1 * dx, seeds[:, 1]]),
        np.column_stack([seeds[:, 0], 2 * ymin - seeds[:, 1] - 0.1 * dy]),
        np.column_stack([seeds[:, 0], 2 * ymax - seeds[:, 1] + 0.1 * dy]),
    ])
    vor = Voronoi(pad)
    cells = []
    for idx in range(len(seeds)):
        reg_idx = vor.point_region[idx]
        region = vor.regions[reg_idx]
        if not region or -1 in region:
            cells.append(None)
            continue
        poly = vor.vertices[region]
        cells.append(poly)
    return cells


def _build_panel1_macro_coast():
    """High-clarity US East & Gulf Coast polygon combined with NE 110m macro outline."""
    # Starts in TX Gulf Coast, goes clockwise around inland frame, then down East Coast & Florida
    gulf_east_coast = np.array([
        # Inland frame left -> top -> right (so land encloses whole north/west area)
        [-99.0, 23.0], [-99.0, 44.0], [-69.0, 44.0],
        # New England / MA / RI / CT coast
        [-69.8, 41.9], [-70.2, 41.6], [-70.6, 41.5], [-71.0, 41.45],
        [-71.4, 41.32], [-71.85, 41.33], [-72.1, 41.28], [-72.55, 41.26],
        [-72.92, 41.26], [-73.25, 41.15], [-73.58, 41.00], [-73.76, 40.91],
        # Long Island north & east tip & south shore
        [-73.92, 40.78], [-73.60, 40.89], [-73.12, 40.95], [-72.60, 40.97],
        [-72.25, 41.15], [-72.42, 41.00], [-71.86, 41.07], [-72.28, 40.88],
        [-72.78, 40.75], [-73.32, 40.63], [-73.74, 40.58], [-73.98, 40.57],
        # NY Harbor / NJ coast
        [-74.16, 40.51], [-74.00, 40.42], [-73.98, 40.15], [-74.08, 39.85],
        [-74.26, 39.55], [-74.46, 39.28], [-74.75, 39.00], [-74.96, 38.94],
        # Delaware Bay / Delmarva
        [-75.38, 39.42], [-75.56, 39.55], [-75.52, 39.18], [-75.15, 38.78],
        [-75.08, 38.45], [-75.28, 38.05], [-75.56, 37.65], [-75.95, 37.14],
        # Chesapeake Bay & VA/NC
        [-76.26, 37.35], [-76.28, 38.00], [-76.48, 38.62], [-76.38, 39.32],
        [-76.10, 39.46], [-76.02, 39.05], [-76.22, 38.65], [-76.10, 38.15],
        [-76.38, 37.60], [-76.28, 37.05], [-75.98, 36.88], [-75.88, 36.55],
        # Outer Banks / Pamlico / NC coast
        [-75.50, 35.22], [-76.05, 34.86], [-76.62, 34.68], [-77.38, 34.36],
        [-77.96, 33.86], [-78.56, 33.85],
        # SC / GA coast
        [-79.16, 33.32], [-79.88, 32.78], [-80.42, 32.42], [-80.84, 32.04],
        [-81.14, 31.62], [-81.36, 31.18], [-81.46, 30.72],
        # Florida East Coast
        [-81.34, 30.25], [-81.16, 29.60], [-80.92, 29.02], [-80.58, 28.45],
        [-80.45, 28.05], [-80.18, 27.32], [-80.06, 26.75], [-80.13, 25.95],
        [-80.28, 25.45], [-80.52, 25.12], [-80.98, 25.14],
        # Florida West / Gulf Coast
        [-81.38, 25.60], [-81.78, 26.12], [-82.12, 26.62], [-82.48, 27.22],
        [-82.78, 27.78], [-82.65, 28.35], [-82.82, 28.98], [-83.22, 29.40],
        [-83.82, 29.88], [-84.38, 29.96], [-84.95, 29.72], [-85.45, 29.95],
        [-85.92, 30.26], [-86.62, 30.40], [-87.32, 30.32], [-87.98, 30.25],
        # AL / MS / LA / Delta
        [-88.08, 30.65], [-88.24, 30.36], [-88.88, 30.38], [-89.40, 30.24],
        [-89.68, 30.08], [-89.38, 29.82], [-89.18, 29.28], [-89.38, 28.96],
        [-89.76, 29.25], [-90.22, 29.15], [-90.62, 29.08], [-91.14, 29.26],
        [-91.68, 29.54], [-92.22, 29.58], [-92.85, 29.68], [-93.45, 29.76],
        [-93.86, 29.72],
        # TX Gulf Coast
        [-94.45, 29.55], [-94.82, 29.30], [-95.22, 29.02], [-95.72, 28.68],
        [-96.26, 28.40], [-96.82, 28.05], [-97.18, 27.58], [-97.38, 26.85],
        [-97.25, 25.95], [-97.70, 24.40], [-98.20, 23.00], [-99.0, 23.0],
    ])
    # Minor coastal islands (Long Island / Florida Keys / barrier touches)
    fl_keys = np.array([
        [-80.42, 25.02], [-80.78, 24.82], [-81.32, 24.64], [-81.78, 24.56],
        [-81.75, 24.62], [-81.24, 24.72], [-80.70, 24.90], [-80.38, 25.08],
    ])
    # Small water cutouts inside land (Lake Okeechobee, Lake Pontchartrain, Pamlico/Chesapeake feel)
    okeechobee = np.array([
        [-80.82, 27.18], [-80.65, 27.08], [-80.63, 26.82], [-80.80, 26.72],
        [-81.02, 26.84], [-81.06, 27.04],
    ])
    pontchartrain = np.array([
        [-90.38, 30.28], [-90.02, 30.36], [-89.76, 30.24], [-89.84, 30.08],
        [-90.18, 30.03], [-90.42, 30.14],
    ])
    return gulf_east_coast, [fl_keys], [okeechobee, pontchartrain]


def _build_panel1_state_lines():
    """Faint internal state borders and river traces for Panel 1."""
    lines = [
        # TX-LA / Sabine
        [(-94.04, 33.0), (-94.04, 31.95), (-93.82, 31.40), (-93.56, 30.90), (-93.75, 30.35), (-93.86, 29.72)],
        # LA-MS / Pearl + 31N
        [(-91.64, 31.0), (-89.74, 31.0), (-89.78, 30.65), (-89.56, 30.20)],
        # LA-AR
        [(-94.04, 33.0), (-91.16, 33.0)],
        # AR-MO / MS-TN / AL-TN
        [(-94.60, 36.5), (-90.15, 36.5), (-89.50, 36.0), (-88.20, 35.0), (-84.30, 35.0)],
        # MS River winding line
        [(-89.30, 38.2), (-89.18, 37.0), (-89.72, 36.0), (-90.08, 35.15), (-90.88, 34.05),
         (-91.05, 32.85), (-91.42, 31.65), (-91.32, 30.95), (-90.98, 30.25), (-90.08, 29.96), (-89.30, 29.35)],
        # MS-AL
        [(-88.20, 35.0), (-88.48, 31.95), (-88.38, 30.35)],
        # AL-GA
        [(-85.60, 34.98), (-85.18, 32.86), (-84.98, 32.15), (-85.00, 31.00)],
        # GA-FL / AL-FL
        [(-87.58, 31.0), (-85.00, 31.0), (-84.88, 30.72), (-82.02, 30.40), (-81.55, 30.72)],
        # GA-SC
        [(-83.35, 34.98), (-82.58, 34.10), (-81.88, 33.32), (-81.14, 32.04)],
        # SC-NC
        [(-83.35, 35.0), (-82.22, 35.18), (-80.84, 35.12), (-80.02, 34.82), (-78.56, 33.85)],
        # NC-VA
        [(-81.68, 36.55), (-76.0, 36.55)],
        # VA-WV / KY / OH
        [(-83.68, 36.60), (-82.00, 37.50), (-80.50, 37.18), (-78.30, 39.28), (-77.52, 39.32)],
        # PA-MD-DE-NJ-NY
        [(-80.52, 39.72), (-75.78, 39.72), (-75.14, 39.50)],
        [(-80.52, 42.0), (-75.36, 42.0), (-74.69, 41.35), (-73.92, 40.98)],
        # KY-IN-OH / Ohio River
        [(-89.18, 37.0), (-87.55, 37.90), (-85.76, 38.26), (-84.50, 39.10), (-82.60, 38.45),
         (-81.45, 39.36), (-80.52, 40.62)],
        # TX-OK-AR
        [(-97.9, 33.8), (-94.43, 33.62), (-94.60, 36.5)],
        # Extra faint rivers for authentic cartographic feel
        [(-96.2, 32.6), (-95.4, 30.8), (-95.0, 29.7), (-95.5, 29.0)],
        [(-92.8, 34.6), (-91.7, 33.8), (-91.2, 32.6)],
        [(-86.8, 33.2), (-87.4, 31.8), (-88.0, 30.7)],
        [(-84.5, 34.0), (-83.5, 32.8), (-82.3, 31.8), (-81.5, 31.2)],
        [(-80.5, 35.8), (-79.0, 35.0), (-77.9, 34.0)],
        [(-78.8, 38.2), (-77.4, 37.5), (-76.3, 37.1)],
        [(-76.8, 41.5), (-76.7, 40.2), (-76.1, 39.5)],
    ]
    return [np.asarray(l, dtype=np.float64) for l in lines]


def _build_panel2_nynj_land():
    """Detailed NY Harbor, NJ, Manhattan, Staten Island, and Long Island polygons."""
    # Mainland NJ / NY / Westchester / CT
    mainland = np.array([
        [-74.85, 41.30], [-72.30, 41.30],
        # CT shoreline along Long Island Sound
        [-72.42, 41.27], [-72.70, 41.26], [-72.92, 41.27], [-73.14, 41.18],
        [-73.36, 41.10], [-73.54, 41.03], [-73.68, 40.98], [-73.79, 40.90],
        [-73.84, 40.82], [-73.92, 40.80],
        # Harlem / Hudson East bank down to Spuyten Duyvil -> Bronx
        [-73.93, 40.87], [-73.90, 40.94], [-73.88, 41.05], [-73.86, 41.20],
        [-73.93, 41.20],
        # Hudson West bank (NJ / Palisades / Hoboken / Jersey City / Bayonne)
        [-73.97, 41.02], [-73.99, 40.88], [-74.02, 40.78], [-74.035, 40.72],
        [-74.065, 40.69], [-74.09, 40.66], [-74.14, 40.645],
        # Newark Bay / Arthur Kill / Raritan Bay
        [-74.155, 40.71], [-74.14, 40.75], [-74.17, 40.72], [-74.19, 40.65],
        [-74.22, 40.58], [-74.27, 40.52], [-74.26, 40.48],
        # NJ Monmouth / Sandy Hook
        [-74.15, 40.46], [-74.05, 40.43], [-74.00, 40.48], [-73.98, 40.42],
        [-73.98, 40.25], [-74.85, 40.25],
    ])
    manhattan = np.array([
        [-74.018, 40.702], [-73.998, 40.709], [-73.973, 40.726], [-73.963, 40.748],
        [-73.943, 40.779], [-73.932, 40.800], [-73.938, 40.818], [-73.927, 40.848],
        [-73.914, 40.873], [-73.929, 40.878], [-73.948, 40.842], [-73.972, 40.802],
        [-73.996, 40.766], [-74.014, 40.728],
    ])
    staten_island = np.array([
        [-74.252, 40.502], [-74.205, 40.508], [-74.140, 40.538], [-74.072, 40.578],
        [-74.058, 40.610], [-74.076, 40.642], [-74.122, 40.640], [-74.185, 40.630],
        [-74.210, 40.585], [-74.242, 40.535],
    ])
    long_island = np.array([
        # Brooklyn / Queens west & north shore (slightly taller vertically like original)
        [-74.036, 40.610], [-74.022, 40.654], [-74.000, 40.684], [-73.968, 40.702],
        [-73.958, 40.735], [-73.925, 40.774], [-73.875, 40.796], [-73.835, 40.790],
        [-73.785, 40.812], [-73.750, 40.835], [-73.705, 40.865], [-73.640, 40.915],
        [-73.560, 40.942], [-73.475, 40.955], [-73.395, 40.942], [-73.305, 40.958],
        [-73.205, 40.962], [-73.095, 40.985], [-72.975, 40.998], [-72.835, 41.005],
        [-72.685, 41.012], [-72.535, 41.018], [-72.375, 41.022], [-72.260, 41.005],
        # South shore east -> west (with Great South Bay / Jamaica Bay indentations)
        [-72.260, 40.840], [-72.465, 40.818], [-72.645, 40.782], [-72.825, 40.762],
        [-72.985, 40.752], [-73.145, 40.728], [-73.265, 40.695], [-73.365, 40.678],
        [-73.475, 40.664], [-73.575, 40.652], [-73.675, 40.648], [-73.742, 40.648],
        [-73.775, 40.622], [-73.815, 40.642], [-73.875, 40.635], [-73.920, 40.594],
        [-73.968, 40.578], [-74.018, 40.588],
    ])
    # Barrier islands (Rockaway, Long Beach, Jones Beach, Fire Island)
    rockaway = np.array([
        [-73.938, 40.556], [-73.855, 40.572], [-73.748, 40.598], [-73.752, 40.612],
        [-73.860, 40.586], [-73.942, 40.568],
    ])
    long_beach = np.array([
        [-73.715, 40.585], [-73.622, 40.585], [-73.568, 40.592], [-73.570, 40.606],
        [-73.635, 40.600], [-73.718, 40.598],
    ])
    jones_fire = np.array([
        [-73.550, 40.594], [-73.400, 40.616], [-73.245, 40.635], [-73.055, 40.662],
        [-72.885, 40.706], [-72.735, 40.752], [-72.742, 40.764], [-72.898, 40.718],
        [-73.065, 40.674], [-73.255, 40.648], [-73.410, 40.629], [-73.555, 40.607],
    ])
    return [mainland, manhattan, staten_island, long_island, rockaway, long_beach, jones_fire]


def _build_panel3_gulf_land():
    """Detailed TX, LA, MS Gulf Coast polygons + internal lakes."""
    mainland = np.array([
        [-97.0, 32.2], [-87.5, 32.2], [-87.5, 30.36],
        # MS / AL coast
        [-88.08, 30.38], [-88.35, 30.36], [-88.68, 30.39], [-88.95, 30.38],
        [-89.18, 30.31], [-89.42, 30.22], [-89.58, 30.16],
        # SE LA Lake Borgne / St Bernard marsh
        [-89.42, 30.02], [-89.26, 29.88], [-89.22, 29.68], [-89.38, 29.52],
        [-89.24, 29.32], [-89.08, 29.18], [-89.18, 28.95], [-89.42, 28.92],
        [-89.56, 29.12], [-89.72, 29.26],
        # Barataria / Plaquemines / Lafourche / Terrebonne
        [-89.94, 29.26], [-90.18, 29.12], [-90.42, 29.06], [-90.64, 29.02],
        [-90.88, 29.12], [-91.05, 29.22], [-91.28, 29.26], [-91.42, 29.38],
        [-91.52, 29.54], [-91.74, 29.58], [-91.96, 29.56], [-92.18, 29.54],
        [-92.42, 29.58], [-92.76, 29.68], [-93.12, 29.75], [-93.48, 29.76],
        [-93.84, 29.72],
        # TX coast: Sabine -> Bolivar -> Galveston Bay -> Freeport -> Matagorda
        [-94.22, 29.64], [-94.56, 29.48], [-94.75, 29.35], [-94.68, 29.52],
        [-94.82, 29.66], [-94.96, 29.62], [-94.92, 29.42], [-94.85, 29.28],
        [-95.08, 29.12], [-95.36, 28.94], [-95.72, 28.74], [-96.18, 28.48],
        [-96.65, 28.20], [-97.0, 28.0],
    ])
    # Barrier/delta islands
    delta_isle = np.array([
        [-89.26, 29.06], [-89.14, 29.00], [-89.18, 28.88], [-89.30, 28.94],
    ])
    galveston_isle = np.array([
        [-95.12, 29.10], [-94.84, 29.27], [-94.78, 29.31], [-94.84, 29.34],
        [-95.15, 29.15],
    ])
    # Inland lakes (painted water color over land)
    pontchartrain = np.array([
        [-90.38, 30.29], [-90.12, 30.39], [-89.84, 30.32], [-89.76, 30.18],
        [-89.92, 30.04], [-90.22, 30.04], [-90.40, 30.15],
    ])
    maurepas = np.array([
        [-90.58, 30.32], [-90.42, 30.30], [-90.40, 30.18], [-90.56, 30.17],
    ])
    borgne = np.array([
        [-89.74, 30.14], [-89.56, 30.15], [-89.48, 30.00], [-89.66, 29.93],
        [-89.76, 30.02],
    ])
    sabine_lake = np.array([
        [-93.92, 29.98], [-93.78, 29.98], [-93.76, 29.78], [-93.88, 29.78],
    ])
    calcasieu_lake = np.array([
        [-93.34, 30.04], [-93.26, 30.03], [-93.26, 29.83], [-93.34, 29.84],
    ])
    white_grand_lakes = [
        np.array([[-92.90, 29.94], [-92.64, 29.94], [-92.64, 29.78], [-92.88, 29.78]]),
        np.array([[-92.54, 29.88], [-92.34, 29.88], [-92.34, 29.74], [-92.54, 29.74]]),
    ]
    return [mainland, delta_isle, galveston_isle], [
        pontchartrain, maurepas, borgne, sabine_lake, calcasieu_lake, *white_grand_lakes
    ]


def _draw_organic_roads(ax, rng, bbox, clip_patch, highways, n_branches=75, color="#E7E8E8", alpha=0.88):
    """Draw realistic curved regional highways + short local arterial branches clipped to land."""
    xmin, xmax, ymin, ymax = bbox
    dx, dy = xmax - xmin, ymax - ymin
    # Primary highway corridors with gentle smooth random walk curvature
    for pts, lw in highways:
        arr = np.asarray(pts, dtype=np.float64)
        # Subdivide with gentle organic midpoint jitter
        xs_fine, ys_fine = [arr[0, 0]], [arr[0, 1]]
        for k in range(len(arr) - 1):
            x0, y0 = arr[k]
            x1, y1 = arr[k + 1]
            t = np.linspace(0.0, 1.0, 10)[1:]
            seg_len = np.hypot(x1 - x0, y1 - y0)
            nx_, ny_ = -(y1 - y0) / (seg_len + 1e-9), (x1 - x0) / (seg_len + 1e-9)
            wiggle = rng.normal(0.0, 0.045 * seg_len) * np.sin(t * np.pi)
            xs_fine.extend((x0 + (x1 - x0) * t + nx_ * wiggle).tolist())
            ys_fine.extend((y0 + (y1 - y0) * t + ny_ * wiggle).tolist())
        ln, = ax.plot(xs_fine, ys_fine, color=color, lw=lw, alpha=alpha, zorder=2.2, solid_capstyle="round")
        ln.set_clip_path(clip_patch)

    # Short curving local feeder roads / filaments (avoid long straight crisscross sticks)
    for _ in range(n_branches):
        cx = rng.uniform(xmin, xmax)
        cy = rng.uniform(ymin, ymax)
        ang = rng.uniform(0, 2 * np.pi)
        L = rng.uniform(0.025, 0.095) * max(dx, dy)
        t = np.linspace(-0.5, 0.5, 6)
        bend = rng.normal(0.0, 0.14) * L * np.sin(t * np.pi * 1.4)
        xs = cx + t * L * np.cos(ang) - bend * np.sin(ang)
        ys = cy + t * L * np.sin(ang) + bend * np.cos(ang)
        ln, = ax.plot(xs, ys, color=color, lw=rng.uniform(0.32, 0.62), alpha=alpha * 0.72, zorder=2.1, solid_capstyle="round")
        ln.set_clip_path(clip_patch)


def _draw_voronoi_damage_cluster(ax, centers_vals, bg_seeds, bbox, clip_patch, cmap, norm, edgecolor="white", lw=0.22, zorder=3.5):
    """Draw clipped Voronoi polygons where only centers_vals are filled with damage colors."""
    all_pts = np.vstack([np.array([[c[0], c[1]] for c in centers_vals]), bg_seeds])
    cells = _voronoi_cells_in_box(all_pts, bbox)
    n_fg = len(centers_vals)
    for i in range(n_fg):
        poly = cells[i]
        if poly is None or len(poly) < 3:
            continue
        val = centers_vals[i][2]
        color = cmap(norm(val))
        p = Polygon(poly, closed=True, facecolor=color, edgecolor=edgecolor, linewidth=lw, zorder=zorder)
        p.set_clip_path(clip_patch)
        ax.add_patch(p)


def _draw_dense_mosaic_block(ax, mask_poly, seed_pts, vals, bbox, clip_patch, cmap, norm, edgecolor="#FFFFFF", lw=0.22, zorder=3.4):
    """Draw a tightly packed contiguous Voronoi mosaic clipped to mask_poly AND land clip_patch."""
    mask_path = MplPath(mask_poly)
    mask_patch = PathPatch(mask_path, transform=ax.transData, facecolor="none", edgecolor="none")
    ax.add_patch(mask_patch)
    # Use only seed_pts so every cell touches neighbors with zero gaps inside mask_poly
    cells = _voronoi_cells_in_box(seed_pts, bbox)
    for poly, val in zip(cells, vals):
        if poly is None or len(poly) < 3:
            continue
        p = Polygon(poly, closed=True, facecolor=cmap(norm(val)), edgecolor=edgecolor, linewidth=lw, zorder=zorder)
        # First clip to block polygon, then draw inside land silhouette
        p.set_clip_path(mask_patch)
        ax.add_patch(p)
    # Note: land clipping is handled by re-drawing water polygons cleanly above zorder=3.4 when needed


def main() -> None:
    # Retain offline world polygon loader for full macro-geometry compatibility
    _ = load_world_lonlat()

    cmap, water_c, land_c, road_c, border_c = _resolve_theme()
    norm = Normalize(vmin=0.0, vmax=1.0)
    rng = np.random.default_rng(20121029)

    # Exact aspect ratio of source image: 968 x 1737 (AR = 0.55728)
    fig = plt.figure(figsize=(6.0, 10.766), facecolor="#FFFFFF")

    # Invisible full-canvas corner anchors so bbox_inches="tight" locks exact AR=0.5573
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=-10)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], marker=".", markersize=0.5, linestyle="none", color="#FFFFFF")

    # Title & panel label 'c'
    fig.text(0.648, 0.952, "2012年极端风暴损毁分布", ha="center", va="center",
             fontsize=12.4, fontweight="normal", color="#111111")
    fig.text(0.073, 0.935, "c", ha="left", va="center",
             fontsize=14.0, fontweight="bold", color="#000000")

    # ------------------------------------------------------------------
    # PANEL 1: Regional Overview Map (East & Gulf Coast)
    # ------------------------------------------------------------------
    ax1 = fig.add_axes([0.08, 0.566, 0.84, 0.358])
    ax1.set_facecolor(water_c)
    # Exact lon/lat span matching physical AR = (0.84*6.0)/(0.358*10.766) = 1.3075 at cos(33 deg)
    ax1.set_xlim(-97.8, -70.6)
    ax1.set_ylim(24.3, 41.75)
    ax1.set_aspect("auto")
    ax1.set_xticks([])
    ax1.set_yticks([])
    for sp in ax1.spines.values():
        sp.set_edgecolor(border_c)
        sp.set_linewidth(0.85)

    p1_main, p1_islands, p1_lakes = _build_panel1_macro_coast()
    land_polys_1 = [p1_main] + p1_islands
    for lp in land_polys_1:
        ax1.add_patch(Polygon(lp, closed=True, facecolor=land_c, edgecolor="#CBCBC9", lw=0.42, zorder=1.0))
    for lk in p1_lakes:
        ax1.add_patch(Polygon(lk, closed=True, facecolor=water_c, edgecolor="#CBCBC9", lw=0.32, zorder=1.5))

    clip1_path = _make_clip_path(land_polys_1)
    clip1_patch = PathPatch(clip1_path, transform=ax1.transData, facecolor="none", edgecolor="none")
    ax1.add_patch(clip1_patch)

    # State borders & subtle rivers
    for ln_pts in _build_panel1_state_lines():
        ln, = ax1.plot(ln_pts[:, 0], ln_pts[:, 1], color="#EAE8E5", lw=0.72, zorder=1.8)
        ln.set_clip_path(clip1_patch)

    # Subtle coastal shoreline outline on top
    ax1.add_patch(Polygon(p1_main, closed=True, facecolor="none", edgecolor="#D2D4D4", lw=0.50, zorder=2.0))

    # Cohesive clustered county-level damage patches matching source Panel 1
    p1_centers = [
        # Long Island / NY / NJ cluster
        (-74.08, 40.72, 0.90), (-73.92, 40.66, 0.65), (-73.72, 40.62, 0.42),
        (-73.42, 40.64, 0.24), (-73.06, 40.70, 0.18), (-72.62, 40.82, 0.14),
        (-74.22, 40.42, 0.78), (-74.16, 40.08, 0.56), (-74.30, 39.68, 0.42),
        # NJ / Delmarva / VA dark coastal slivers
        (-74.66, 39.18, 0.22), (-75.20, 38.68, 0.88), (-75.34, 38.28, 0.30),
        (-75.78, 37.48, 0.95), (-76.12, 36.98, 0.16),
        # NC / SC coastal & interior clusters
        (-76.50, 35.12, 0.42), (-77.32, 34.48, 0.22), (-77.78, 34.08, 0.35),
        (-78.52, 34.28, 0.66), (-78.28, 34.42, 0.58), (-78.88, 34.02, 0.44),
        (-79.58, 33.42, 0.25), (-80.22, 33.16, 0.58), (-80.42, 33.04, 0.48),
        (-80.65, 32.88, 0.62), (-81.05, 32.55, 0.35), (-81.35, 32.02, 0.26),
        (-80.95, 33.58, 0.18), (-79.82, 32.98, 0.32), (-80.12, 32.58, 0.16),
        # FL East & West coast continuous light peach ribbon
        (-81.48, 30.22, 0.44), (-81.35, 29.88, 0.34), (-81.25, 29.52, 0.24),
        (-81.12, 29.10, 0.30), (-80.95, 28.72, 0.20), (-80.78, 28.34, 0.22),
        (-80.52, 27.86, 0.28), (-80.38, 27.46, 0.34), (-80.26, 26.95, 0.26),
        (-80.22, 26.38, 0.32), (-80.36, 25.75, 0.28),
        (-81.58, 26.05, 0.30), (-81.82, 26.42, 0.24), (-82.06, 26.82, 0.22),
        (-82.34, 27.32, 0.36), (-82.58, 27.85, 0.28), (-82.72, 28.35, 0.24),
        (-82.86, 28.82, 0.20),
        # FL Panhandle & Big Bend dense cluster
        (-84.55, 30.20, 0.68), (-84.22, 30.15, 0.56), (-83.92, 30.08, 0.64),
        (-84.72, 29.92, 0.85), (-84.38, 29.94, 0.92), (-85.08, 30.06, 0.48),
        (-85.42, 30.18, 0.42), (-85.76, 30.28, 0.34), (-86.18, 30.42, 0.24),
        (-86.68, 30.48, 0.28), (-87.18, 30.50, 0.34), (-87.62, 30.48, 0.38),
        # Inland AL/MS dark-red pair + AR/MO 2x2 square pair
        (-86.78, 32.95, 0.78), (-87.05, 32.86, 0.66), (-86.52, 33.12, 0.72),
        (-86.15, 35.15, 0.24), (-89.95, 34.82, 0.58),
        (-93.82, 36.18, 0.58), (-93.48, 36.18, 0.52), (-93.48, 35.86, 0.46),
        # Gulf Coast TX/LA/MS dense corridor (tight adjacent patches)
        (-88.32, 30.65, 0.28), (-88.68, 30.62, 0.36), (-89.04, 30.64, 0.45),
        (-89.38, 30.64, 0.40), (-89.72, 30.45, 0.72), (-90.02, 30.30, 0.52),
        (-90.35, 30.12, 0.48), (-90.68, 29.95, 0.56), (-91.05, 29.88, 0.42),
        (-91.42, 30.08, 0.66), (-91.78, 30.02, 0.44), (-92.18, 30.12, 0.78),
        (-92.54, 29.94, 0.68), (-92.88, 29.86, 0.58), (-93.26, 29.96, 0.65),
        (-93.62, 30.04, 0.88), (-93.48, 30.38, 0.76), (-93.82, 30.72, 0.52),
        (-94.18, 29.98, 0.45), (-94.52, 29.68, 0.36), (-94.96, 29.46, 0.50),
        (-95.28, 29.06, 0.68), (-95.62, 28.92, 0.62), (-95.98, 28.72, 0.52),
        (-96.26, 28.56, 0.44),
        (-92.95, 31.12, 0.72), (-92.58, 31.26, 0.64), (-93.30, 31.38, 0.46),
        (-89.95, 31.18, 0.78),
        # Inland isolated small patches
        (-97.02, 32.85, 0.22), (-96.15, 29.68, 0.16),
    ]
    gx, gy = np.meshgrid(np.linspace(-98.0, -71.0, 62), np.linspace(24.5, 42.0, 42))
    bg1 = np.column_stack([
        gx.ravel() + rng.uniform(-0.11, 0.11, gx.size),
        gy.ravel() + rng.uniform(-0.11, 0.11, gy.size),
    ])
    _draw_voronoi_damage_cluster(
        ax1, p1_centers, bg1, (-98.5, -70.0, 24.0, 42.5), clip1_patch, cmap, norm,
        edgecolor="#FFFFFF", lw=0.18, zorder=3.0
    )

    # Inset boxes on Panel 1
    rect_ny = Rectangle((-74.75, 40.20), 3.45, 1.50, fill=False, edgecolor="#888888", lw=1.0, zorder=5.0)
    rect_gulf = Rectangle((-95.95, 28.25), 7.45, 3.70, fill=False, edgecolor="#888888", lw=1.0, zorder=5.0)
    ax1.add_patch(rect_ny)
    ax1.add_patch(rect_gulf)

    # ------------------------------------------------------------------
    # PANEL 2: Zoom — 东北沿岸区 (NY, NJ)
    # ------------------------------------------------------------------
    ax2 = fig.add_axes([0.08, 0.326, 0.84, 0.226])
    ax2.set_facecolor(water_c)
    bbox2 = (-74.60, -72.60, 40.40, 41.132)
    ax2.set_xlim(bbox2[0], bbox2[1])
    ax2.set_ylim(bbox2[2], bbox2[3])
    ax2.set_aspect("auto")
    ax2.set_xticks([])
    ax2.set_yticks([])
    for sp in ax2.spines.values():
        sp.set_edgecolor(border_c)
        sp.set_linewidth(0.85)

    p2_polys = _build_panel2_nynj_land()
    for lp in p2_polys:
        ax2.add_patch(Polygon(lp, closed=True, facecolor=land_c, edgecolor="#DCDCDC", lw=0.45, zorder=1.0))

    clip2_path = _make_clip_path(p2_polys)
    clip2_patch = PathPatch(clip2_path, transform=ax2.transData, facecolor="none", edgecolor="none")
    ax2.add_patch(clip2_patch)

    # Realistic organic NY/NJ/Long Island arterial highways
    p2_highways = [
        # Long Island I-495 (LIE) east-west spine
        ([(-73.96, 40.74), (-73.76, 40.76), (-73.50, 40.79), (-73.24, 40.82), (-72.92, 40.84), (-72.60, 40.87)], 1.25),
        # Southern State / Sunrise Hwy
        ([(-73.78, 40.66), (-73.56, 40.67), (-73.32, 40.70), (-73.06, 40.76), (-72.72, 40.81)], 1.10),
        # Northern State / Grand Central Pkwy
        ([(-73.90, 40.76), (-73.68, 40.80), (-73.42, 40.83), (-73.18, 40.87)], 0.95),
        # Cross-island N-S connectors
        ([(-73.58, 40.64), (-73.57, 40.78), (-73.56, 40.91)], 0.85),
        ([(-73.40, 40.67), (-73.40, 40.81), (-73.42, 40.94)], 0.85),
        ([(-73.18, 40.72), (-73.16, 40.84), (-73.12, 40.96)], 0.80),
        ([(-72.88, 40.76), (-72.86, 40.88), (-72.82, 40.99)], 0.80),
        # I-95 CT/Westchester -> Bronx -> NJ
        ([(-72.68, 41.25), (-73.16, 41.15), (-73.52, 41.04), (-73.74, 40.93), (-73.88, 40.84), (-74.02, 40.83), (-74.20, 40.68), (-74.38, 40.52)], 1.35),
        # NJ Turnpike / Garden State Pkwy / I-287 / I-80 / I-78
        ([(-74.60, 40.89), (-74.34, 40.88), (-74.12, 40.86), (-73.98, 40.85)], 1.15),
        ([(-74.60, 40.66), (-74.36, 40.69), (-74.16, 40.70)], 1.10),
        ([(-74.32, 41.12), (-74.28, 40.88), (-74.25, 40.66), (-74.28, 40.42)], 1.05),
        ([(-74.54, 41.08), (-74.42, 40.82), (-74.40, 40.56), (-74.18, 40.40)], 0.90),
        ([(-73.92, 40.86), (-73.84, 41.02), (-73.72, 41.13)], 1.05),
        ([(-73.86, 40.84), (-73.70, 41.02), (-73.52, 41.14)], 0.90),
        # Staten Island / Belt Pkwy
        ([(-74.25, 40.51), (-74.15, 40.58), (-74.06, 40.61)], 0.90),
        ([(-74.03, 40.62), (-73.94, 40.59), (-73.82, 40.66), (-73.75, 40.66)], 0.95),
    ]
    _draw_organic_roads(ax2, rng, bbox2, clip2_patch, p2_highways, n_branches=95, color=road_c, alpha=0.88)

    # Subtle dashed administrative boundary lines (like NY/CT & Nassau/Suffolk in original)
    for bx, by in [
        ([-73.68, -73.60, -73.50], [41.13, 41.00, 40.91]),
        ([-73.44, -73.42, -73.43], [40.95, 40.76, 40.63]),
        ([-73.73, -73.70, -73.74], [40.84, 40.70, 40.60]),
    ]:
        ln, = ax2.plot(bx, by, ls="--", color="#E2D6D4", lw=0.72, zorder=2.6)
        ln.set_clip_path(clip2_patch)

    # Iconic wide continuous pale-blush swath strictly inside Long Island South Shore
    li_swath_poly = np.array([
        [-73.76, 40.648], [-73.58, 40.654], [-73.38, 40.678], [-73.18, 40.720],
        [-72.98, 40.752], [-72.88, 40.768], [-72.88, 40.815], [-73.06, 40.790],
        [-73.24, 40.755], [-73.42, 40.735], [-73.58, 40.728], [-73.74, 40.710],
    ])
    swath_seeds = np.vstack([
        np.column_stack([np.linspace(-73.74, -72.92, 18), rng.uniform(40.66, 40.75, 18)]),
        np.column_stack([np.linspace(-73.70, -72.96, 14), rng.uniform(40.71, 40.79, 14)]),
    ])
    swath_vals = np.clip(0.06 + 0.09 * np.sin(np.linspace(0.2, 2.9, len(swath_seeds))) + rng.uniform(-0.02, 0.03, len(swath_seeds)), 0.04, 0.18)
    _draw_dense_mosaic_block(ax2, li_swath_poly, swath_seeds, swath_vals, (-74.0, -72.7, 40.55, 40.85), clip2_patch, cmap, norm, edgecolor="#F9EFEA", lw=0.12, zorder=3.1)

    # Prominent coral-orange block on Nassau South Shore (Long Beach / Freeport)
    lb_poly = np.array([
        [-73.68, 40.652], [-73.605, 40.650], [-73.580, 40.676], [-73.628, 40.692],
        [-73.685, 40.676],
    ])
    lb_p = Polygon(lb_poly, closed=True, facecolor=cmap(norm(0.56)), edgecolor="#FFFFFF", lw=0.22, zorder=3.5)
    lb_p.set_clip_path(clip2_patch)
    ax2.add_patch(lb_p)

    # Delicate coastal dark-red waterfront marks (Manhattan, Brooklyn, Staten Island, NJ, inland north)
    p2_tiny = [
        # Manhattan / East River / Hudson waterfront tiny slivers
        ((-73.98, 40.73), 0.020, 0.014, 0.85), ((-73.95, 40.77), 0.016, 0.012, 0.72),
        ((-73.94, 40.81), 0.015, 0.012, 0.90), ((-73.93, 40.85), 0.018, 0.012, 0.65),
        ((-74.00, 40.74), 0.015, 0.013, 0.78), ((-74.01, 40.78), 0.014, 0.011, 0.60),
        ((-73.96, 40.70), 0.018, 0.011, 0.88), ((-73.99, 40.66), 0.020, 0.012, 0.70),
        # Brooklyn / Jamaica Bay / Rockaway specks
        ((-73.94, 40.58), 0.028, 0.011, 0.42), ((-73.88, 40.59), 0.024, 0.012, 0.76),
        ((-73.82, 40.61), 0.022, 0.012, 0.35),
        # NJ / Staten Island / Raritan Bay coast slivers
        ((-74.12, 40.55), 0.032, 0.016, 0.66), ((-74.18, 40.51), 0.034, 0.016, 0.52),
        ((-74.24, 40.48), 0.030, 0.015, 0.60), ((-74.16, 40.60), 0.020, 0.014, 0.82),
        # Inland upper-center dark-red patch (exact match to source!)
        ((-73.52, 40.98), 0.044, 0.028, 0.84), ((-73.49, 40.96), 0.026, 0.018, 0.52),
    ]
    for (cx, cy), w, h, val in p2_tiny:
        ang = rng.uniform(0, 2 * np.pi)
        th = np.linspace(0, 2 * np.pi, 7, endpoint=False) + ang
        rr = rng.uniform(0.75, 1.15, 7)
        pts = np.column_stack([cx + 0.5 * w * rr * np.cos(th), cy + 0.5 * h * rr * np.sin(th)])
        tp_ = Polygon(pts, closed=True, facecolor=cmap(norm(val)), edgecolor="#FFFFFF", lw=0.18, zorder=3.6)
        tp_.set_clip_path(clip2_patch)
        ax2.add_patch(tp_)

    # Re-paint clean coastline rim softly so tiny slivers stay crisp
    for lp in p2_polys:
        ax2.add_patch(Polygon(lp, closed=True, facecolor="none", edgecolor="#D2D4D4", lw=0.42, zorder=4.0))

    ax2.text(0.955, 0.925, "东北沿岸区", transform=ax2.transAxes, ha="right", va="top",
             fontsize=12.2, color="#141414", fontweight="normal", zorder=6.0)

    # ------------------------------------------------------------------
    # PANEL 3: Zoom — 南部湾沿岸区 (TX, LA, MS)
    # ------------------------------------------------------------------
    ax3 = fig.add_axes([0.08, 0.095, 0.84, 0.218])
    ax3.set_facecolor(water_c)
    bbox3 = (-96.20, -88.45, 28.45, 31.652)
    ax3.set_xlim(bbox3[0], bbox3[1])
    ax3.set_ylim(bbox3[2], bbox3[3])
    ax3.set_aspect("auto")
    ax3.set_xticks([])
    ax3.set_yticks([])
    for sp in ax3.spines.values():
        sp.set_edgecolor(border_c)
        sp.set_linewidth(0.85)

    p3_main_list, p3_lakes = _build_panel3_gulf_land()
    for lp in p3_main_list:
        ax3.add_patch(Polygon(lp, closed=True, facecolor=land_c, edgecolor="#DCDCDC", lw=0.45, zorder=1.0))

    clip3_path = _make_clip_path(p3_main_list)
    clip3_patch = PathPatch(clip3_path, transform=ax3.transData, facecolor="none", edgecolor="none")
    ax3.add_patch(clip3_patch)

    # Realistic curved Gulf Coast highways (I-10, I-12, I-45, I-55, US-90)
    p3_highways = [
        # I-10 east-west corridor
        ([(-96.20, 29.76), (-95.36, 29.76), (-94.14, 30.08), (-93.22, 30.22), (-92.02, 30.24),
          (-91.15, 30.44), (-90.12, 30.02), (-89.10, 30.42), (-88.45, 30.48)], 1.20),
        # I-12 north of Lake Pontchartrain
        ([(-91.12, 30.44), (-90.46, 30.50), (-89.82, 30.28)], 1.05),
        # US-90 southern coastal corridor
        ([(-92.02, 30.18), (-91.78, 29.96), (-91.20, 29.70), (-90.72, 29.60), (-90.12, 29.92)], 0.90),
        # I-45 Houston -> Galveston
        ([(-95.62, 30.40), (-95.36, 29.76), (-95.06, 29.46), (-94.82, 29.30)], 1.05),
        # I-55 / I-59 north-south
        ([(-90.46, 30.28), (-90.48, 30.92), (-90.46, 31.65)], 1.00),
        ([(-89.76, 30.28), (-89.58, 30.86), (-89.38, 31.65)], 0.95),
        # I-49 Lafayette north
        ([(-92.02, 30.24), (-92.08, 30.88), (-92.28, 31.65)], 0.95),
        # US-59 TX
        ([(-96.20, 29.22), (-95.52, 29.62), (-94.96, 30.42), (-94.74, 31.65)], 0.90),
        # US-171 / LA-27
        ([(-93.22, 29.82), (-93.26, 30.65), (-93.28, 31.65)], 0.80),
        # TX coast US-35 / TX-288
        ([(-96.10, 28.60), (-95.44, 29.04), (-95.36, 29.76)], 0.85),
    ]
    _draw_organic_roads(ax3, rng, bbox3, clip3_patch, p3_highways, n_branches=85, color=road_c, alpha=0.86)

    # Subtle state borders inside Panel 3
    for bx, by in [
        ([-93.86, -93.75, -93.58, -93.82], [29.72, 30.25, 30.90, 31.65]),
        ([-91.64, -89.74, -89.78, -89.58], [31.00, 31.00, 30.65, 30.16]),
    ]:
        ln, = ax3.plot(bx, by, ls="--", color="#DCD9D8", lw=0.70, zorder=3.0)
        ln.set_clip_path(clip3_patch)

    # Iconic Gulf Coast damage polygons matching source Panel 3
    # 1. Large Cameron Parish red block (zorder above bg Voronoi so silhouette stays crisp)
    cameron_poly = np.array([
        [-93.78, 29.73], [-93.74, 30.04], [-93.12, 30.04], [-92.74, 30.04],
        [-92.58, 29.72], [-92.95, 29.66], [-93.45, 29.73],
    ])
    cp = Polygon(cameron_poly, closed=True, facecolor=cmap(norm(0.68)), edgecolor="#FFFFFF", lw=0.28, zorder=3.65)
    cp.set_clip_path(clip3_patch)
    ax3.add_patch(cp)

    # 2. Far lower-left TX coastal orange-red polygon (Matagorda/Brazoria)
    tx_sw_poly = np.array([
        [-96.22, 28.44], [-95.74, 28.72], [-95.52, 28.92], [-95.88, 29.02],
        [-96.22, 28.78],
    ])
    tp = Polygon(tx_sw_poly, closed=True, facecolor=cmap(norm(0.56)), edgecolor="#FFFFFF", lw=0.28, zorder=3.5)
    tp.set_clip_path(clip3_patch)
    ax3.add_patch(tp)

    # 3. Birdfoot Delta dark-maroon blob (far lower right Plaquemines)
    delta_blob = np.array([
        [-89.55, 29.36], [-89.38, 29.30], [-89.26, 29.10], [-89.36, 28.98],
        [-89.52, 29.10],
    ])
    dp = Polygon(delta_blob, closed=True, facecolor=cmap(norm(0.95)), edgecolor="#FFFFFF", lw=0.28, zorder=3.6)
    dp.set_clip_path(clip3_patch)
    ax3.add_patch(dp)

    # 4. Tight contiguous mosaic cluster north/west of Lake Pontchartrain (irregular county-style boundary)
    pc_mask = np.array([
        [-90.96, 30.40], [-90.76, 30.42], [-90.66, 30.33], [-90.40, 30.34],
        [-90.26, 30.28], [-90.02, 30.34], [-89.84, 30.48], [-89.94, 30.66],
        [-89.92, 30.88], [-90.12, 30.88], [-90.16, 30.98], [-90.46, 30.96],
        [-90.58, 30.86], [-90.80, 30.88], [-90.82, 30.72], [-90.96, 30.62],
    ])
    pc_x, pc_y = np.meshgrid(np.linspace(-90.88, -89.94, 7), np.linspace(30.34, 30.90, 5))
    pc_seeds = np.column_stack([
        pc_x.ravel() + rng.uniform(-0.04, 0.04, pc_x.size),
        pc_y.ravel() + rng.uniform(-0.04, 0.04, pc_y.size),
    ])
    pc_vals = np.clip(0.50 + 0.16 * rng.standard_normal(len(pc_seeds)), 0.22, 0.88)
    _draw_dense_mosaic_block(ax3, pc_mask, pc_seeds, pc_vals, (-91.1, -89.7, 30.1, 31.1), clip3_patch, cmap, norm, edgecolor="#FFFFFF", lw=0.22, zorder=3.3)
    # Tall narrow vertical red bar on right edge of the upper-right cluster (exact match to original!)
    vbar = np.array([[-90.02, 30.84], [-89.93, 30.84], [-89.93, 31.26], [-90.02, 31.26]])
    vb = Polygon(vbar, closed=True, facecolor=cmap(norm(0.76)), edgecolor="#FFFFFF", lw=0.22, zorder=3.5)
    vb.set_clip_path(clip3_patch)
    ax3.add_patch(vb)

    # 5. Tight SW LA contiguous cluster immediately east/north of Cameron
    sw_mask = np.array([
        [-92.76, 30.02], [-92.42, 30.00], [-91.96, 29.88], [-91.88, 30.18],
        [-92.22, 30.36], [-92.62, 30.32], [-92.80, 30.20],
    ])
    sw_x, sw_y = np.meshgrid(np.linspace(-92.72, -91.96, 6), np.linspace(29.96, 30.30, 3))
    sw_seeds = np.column_stack([
        sw_x.ravel() + rng.uniform(-0.04, 0.04, sw_x.size),
        sw_y.ravel() + rng.uniform(-0.03, 0.03, sw_y.size),
    ])
    sw_vals = np.clip(0.68 + 0.18 * rng.standard_normal(len(sw_seeds)), 0.34, 0.96)
    _draw_dense_mosaic_block(ax3, sw_mask, sw_seeds, sw_vals, (-92.9, -91.8, 29.8, 30.5), clip3_patch, cmap, norm, edgecolor="#FFFFFF", lw=0.22, zorder=3.3)

    # Supporting scattered dark-red & TX Galveston Bay blocks
    p3_centers = [
        # TX Houston / Galveston scattered dark & peach cluster
        (-95.62, 29.22, 0.30), (-95.36, 29.36, 0.42), (-95.14, 29.52, 0.52),
        (-95.02, 29.68, 0.72), (-94.88, 29.48, 0.85), (-94.74, 29.35, 0.64),
        (-95.44, 29.58, 0.22), (-95.22, 29.78, 0.60), (-95.84, 29.10, 0.44),
        (-95.48, 29.38, 0.28), (-95.08, 29.28, 0.54),
        # SW LA dark maroon patches just north/west of Cameron & Terrebonne
        (-93.92, 30.12, 0.92), (-93.64, 30.22, 0.86), (-93.36, 30.24, 0.78),
        (-92.94, 30.36, 0.96), (-91.96, 29.66, 0.90), (-91.82, 29.86, 0.78),
        # MS coast & small eastern patches
        (-89.42, 30.38, 0.42), (-89.18, 30.42, 0.56), (-90.52, 29.82, 0.48), (-89.95, 29.55, 0.52),
    ]
    gx3, gy3 = np.meshgrid(np.linspace(-96.2, -88.5, 48), np.linspace(28.5, 31.6, 22))
    bg3 = np.column_stack([
        gx3.ravel() + rng.uniform(-0.04, 0.04, gx3.size),
        gy3.ravel() + rng.uniform(-0.04, 0.04, gy3.size),
    ])
    _draw_voronoi_damage_cluster(
        ax3, p3_centers, bg3, (-96.4, -88.3, 28.3, 31.8), clip3_patch, cmap, norm,
        edgecolor="#FFFFFF", lw=0.20, zorder=3.4
    )

    # Re-paint inland lakes cleanly above roads & mosaic blocks
    for lk in p3_lakes:
        ax3.add_patch(Polygon(lk, closed=True, facecolor=water_c, edgecolor="#C8C8C7", lw=0.38, zorder=4.2))
    for lp in p3_main_list:
        ax3.add_patch(Polygon(lp, closed=True, facecolor="none", edgecolor="#D2D4D4", lw=0.40, zorder=4.3))

    ax3.text(0.955, 0.925, "南部湾沿岸区", transform=ax3.transAxes, ha="right", va="top",
             fontsize=12.2, color="#141414", fontweight="normal", zorder=6.0)

    # ------------------------------------------------------------------
    # BOTTOM HORIZONTAL COLORBAR
    # ------------------------------------------------------------------
    cax = fig.add_axes([0.278, 0.062, 0.415, 0.0155])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = mcolorbar.Colorbar(cax, mappable=sm, orientation="horizontal")
    cb.set_ticks([])
    cb.outline.set_edgecolor("#444444")
    cb.outline.set_linewidth(0.75)

    fig.text(0.268, 0.070, "0%", ha="right", va="center", fontsize=12.0, color="#111111")
    fig.text(0.703, 0.070, "100%", ha="left", va="center", fontsize=12.0, color="#111111")
    fig.text(0.486, 0.044, "损毁建筑转为空地比例 (%)", ha="center", va="top",
             fontsize=11.6, color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
