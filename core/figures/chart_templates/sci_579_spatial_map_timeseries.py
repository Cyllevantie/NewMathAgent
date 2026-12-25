# -*- coding: utf-8 -*-
"""
d00579 — 非洲采样流行率地图与多区域时序图（中文脱敏 1:1 复刻版）
Standalone pure-code matplotlib script (zero external data dependencies).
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
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap, LogNorm, Normalize
from matplotlib.patches import PathPatch, Polygon
from matplotlib.path import Path as MplPath
from scipy.interpolate import make_interp_spline
from scipy.spatial import Voronoi

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Inlined Natural Earth 110m country polygons (base85 + zlib + json)
_WORLD_B85 = 'c-n1!*|Ob6uI#^@XELII8c5zZ$(CicWZA93K6Xcc$&LH(msOY&TngLUdsvH$tN{fi5{du&KfnCz!~guB|NQ4FW!ulP-Cyham+UKTeE&1Qmj7=5Ij{Ry=Xw7;e<OdFcNG01ujl)<`*~gKqVk%u)&Kr?`=4+ByqO<J$Nl@h(Ru&1Z0iNb{KbA>^_bV;t<Ep&JG;RB|Mm0zo918E|L51SzE*t;`&;I}LtZ|=<@rIht*4`P5A&7wh5gIAp(;-~|FquF=Qzj{u2G@&lU&J0s>q$o5B(mt`>DUa`E@?^-tH^a(;sC%{juJ%Q;i#x8<@9w=_AOe5^bbIKW}WTf9n08{jS-x=<C;w-`~w!`035(bqj;;VQXFQ;2!+0k9lot%(^`5As1?M?AGM1k1X>S*Zg~z_q99~)#lK?R=s$)vA*wSKL7n>*L=x2zjPT|d6GH%=QjUBGLTIludP4a7dh6i?vEVn_jLci%*ndHWuM=^E;ZNY`UqO9g64R%^^WzVdW&`ahSn!EdGlV^RWG?7Z8~SwuDe!dzhB+fyVf%ddHngOIWf&{WS>(tmuH)oy>#T|Io6HH8t!sWcFC?IvB&3CUFyv?C$9;dzg!=+K3sQXw{5}p{d$BJmm0b==I?siK11%@Ca|p$xOAp;W5%<sTO7Jjb)K6%-};W%sNGjSWi6a*qN~p6y8c>ab1=Gp$hqc8KeVhLnvR8TR2#^(^oIPk$-bQ*C=<JGWR3oaM?7@pR=M};Hl^ufvpj{4pnN^e$gCZ(?8-7+r%Yzi>D>?eDj(R_iaF;H&ZjtKiP@yE&e>WBy#CtPQoMgtVSdObRqkPpT3Oe+Hk;ca6I<8%vqusGxGty<;?^CktNgpH&7sSKo@>Y+GwfaQFFLf{zOQbp_2b1Jx*fG$*42u>UJ>qVKBs@P9*S`6bO7Z(*D#QbP8c2eQ9nbUyx8_B%LvEU{^PIy?L68V-z%5q3a)FL7I^R`FRAzGS4WdQRMb+@daTpW8JRP?{<?Cxhl%Wr(bGkz?S9jG$+)-B(amxk^3ZZ79I{VXUU%QYdHNg|8|eAa>jme1|Cg>k{g|~QWQgqshQ7MpV|T2V&^oV3j6rcjL1eeWa$3nG%LnSRCpCw<5Dqcjw9Ngw!_$^8JhtA|npv7_XWmcmw-vca-ma@uHs-l(i@vC@M?7qTbeWfRHm{fPalgJFW?rl8J>K9nZsr8^@GY9HA-~D)eh`_pBDDd#96WXqu35iqO;#~EvYPs`kGu{i)`7nd%gVz~65Y3IJt+(n$@Z7eQ$wVOd0C$>_t4$>Svyh|>;2h7K9$V*VY9P(Ad-y*%hug5J9C?#Q~I6G+@)4<-CeiwCplf^VXFHX-Hh#eJykhC)z45{Ag^A}G}Ob|Pjgq)+v_?eybjVi%DTzbBRb>}s=HZL_eS-F-2Gf(v=XxL)#~eUyKYuJ)_K}>8N;e3SI?RG7n=8bnUQR3W{-Qm4%*hnxpX(n5QP0zv)<Q6tKwQuC$65f){34hYy8R9L$hy4r)eG$>z%hr;-jonNw!2ouYhrA)Q?>Ii0^T_4motG`9iR5S7g_T3D7mJcY6Q6RonZgt#ujRaKTxvWcTBt`7xk=saUm9&Si$yj;6Xk&YT8YU~CRfGc#XxN%H!u{3D*$n(n%uvEKXaxYR*}U}(N+*aFnC6bF0RK9*g0EYDER`(>o&V5z^iA6wVGryhoU;644L%U)35(fp(<&gaXGr;Rr07quhygm#3ptVz;^Jk+B+HnX>J8Wfp1eG`$qQ?6tqw3c&~TbEH>uRCN`WM(!!=+u)n>pKs#p)thR)bL-M8XsAAhpmlnPL{@GGFS7?DMstu4)fC0&Yd!Q?YckfY+Fq+V6(HMTV!^r-!x)G<Se{@S*iwBX2sbKqf5_ilI=2dQuWMfX3dMP{IxpTW)q?=ik!;*c5TbG4!o|1@pi27EVlZ2`G9MjhDVs|#q%NLi`a0|b!L8;E>Q6^WdF;lOgI>F%TzGVA9fP&=Am%}<l#3SZW~T>%hr)x%_UI#d-%go!+ObtH`(Oow^XsCZIeTW<(yChK^~2nVWDM$i>`fj``4J(<6dCZ4m>|*s>U9AP8RcvZo^sIv4JBjx7)=3<*n&|7VgLydGB*>*E&TGj}mq59(p6UU&yt)8C?KCysUU!y+ZQuU*DvVd_D5=HoJZE{Bro0qBe-P;^+lw<hZ*XEwWTu9e^;E&HWm6(~G$yML`DrEyXl@$QN#Pj9?Aqg3Pp+73lS4PZ_U829D^lCTC|=19j;=DDJe`Og7n4WH^Vq`_)6j1U`)L)hv!MZ;b<~(g%aMsDuHrpSydgu<vUGCOT9)7)@3Z!QiSlZNG>c)3}!13o`hr$wMWWDuSeLAJhYZ3rv6m_KL|#C|v^#&A_%1fgdLT(AE~aOV};WWV`+9;d6;N+a_j2OwllcWC#%<UW9><TWnkW&Yf+YX?XVHA3+fjR<{@W5KZq+U5lotjed~)OYYvp3)x*HcLH{MpZbU_-l#Y;j<I;;S|KL3=eOuO;?w2ywzU@sz=>iv?ogGPDcKTTkeJ=wjACF_l@+wiz_e4xG4Y7BA^iy9^i}S>V4O~JVjkzTLJbhgxK43wR9|}EUKv|p!6aw;am{O7FCo9#9(m1uuawXRb~Cjuf7bg6OPDi?%`9KmWyWoTu3`Zz!$K0DM$hbJ$B%M5GfnPGT&feyYV|$PJyMfp#IPGyjC94KH3P}MoBLcT5l<Dzal|tl`oc@X6j@`e@ln^&u8!G7BsgRoB#aEpG3=?E28Ye|Pz3-7kpQ;_01kF@y?g{O2bqQrM^_I<5DAHgs~U^C)v(PJei~RWn3b}ggWOyV5AN0%-&Gbq%P~<bf~W>JMI50&!Lx9frz3n9b)xI?&B(5+tBM?=JKQLAd4u3EmyQN$yxrx<HWWLMM;VsOj$g;Fi4?Xj29yYHwAOpS0~NaL*#fjCheY?3&`|TTQV}2D{4<@7cDqa5MnE2Tu&^z)=HZ37i!AuR<9p$38vt>}(WyfdC+xXJA}5UY5fHdp5j%|(&@JNB^v$8yVeq>wg>#L7-3*<v|C=L)cs9~zDH7RCx_8Y4h{w?a#OZFA?IiNOL}5E@M-|H|=(`0J(51H$E~id#Gi%KOd$Bq}WDnMD@iqf^){8DnK~;5DFURaXM<I9DC6X~Lc+ELUtWY;a!w>T{0`FphX=r(>|Gb@xhHsP4W!>E=LE)+AKFf(EITMl}N?@P*Co<=Y7r0Z^G?ai!Sd%eolByr)#pca37l8V@Tfq*ywa9|_IcD2c<Lv6rV|NSb&T!KJrA69h#Siyj{PFqy9E^EJ%rUemU;Ulx`NPu>puM@Zwg(-Xfm&f$3|}NnUz%yswb$Ga>2VU+KFct_zG(&wx79dCU0WmDU3Mgv!8_iYd*6V;%wzPJKq+4-i(ttx#yzwyTRa6>%yF@!Kr)KxC4(n7Kj@f`akxvQe%DUPNeKT;V1j#gKK%R{XQyarJJEeRl>O<4-mFf=umw~$a{*6;f%m|~#QJwN7c%sbw|4JwXwu`v%<^fe)2`u>A6Lt~51y;GLB89Airqc1We?_yk2wnh1s9z%_QksWr=Pc-ph(8{K;Ro}BwZ{HVfR4YIl_nr0JjI(;Wro0RgwXg5{}Bu+v1n7rl=ir%!Bl(m4vS397a19y3qZDAR?&tsk{K7QQLCXB3kLXyw-&jHqp4H_@edrqxxx8JUUoO;rVtFXjih-4zl*ZSq<#4Ig+K;<ar>A!)Zo&gGuNqji?K#1~SgZx@eY)sQwg1-8Bz4yIYeINQk&Tr)JZeFSs%%pTs70*!A+}^@_Q9s(!9Vhn5nxJwIRCCqtyMIc+suHXU=?EOcD!v&|RT-Y9zRT|OO$=X~|Z9X|ivQ+&g-g6z<xEf~q!57=Lw+2IQ}zcppk4!^o)rXj**u??EsHl$49Pdf)$)6T|QI6U9k+>|Z*-6N>8%llqk=IqUvb=cf{d|rK22t*Ih)3^gw{Ev}Q<e37bP7omUaDE9w<`L_;22VipHVUp4PsDkU)l#Oe2N5Cg{VD@!xiZVpB)HCQtG+NI{I4E{Xi|*>)bBonp6!JMW!h53v8L+SlVHB$iwDvX=b<_CyTv%9(T36!x<Z>x?Ri9Jr~gI*0o!-(gPvR0NKIYM?&(p1A%~rkmmfz%M~4IUIz9R)^<10ocXCL)Wk$nXkBb@f>!-ZL%7R<F9x6d7p^T@HZ@=o%&v2GTv&S$qCID$W7lDlZDmAV7Zc$etYj`f5aqhdXQ=hB4>b1@XT-IX@s(UO5;<m^>j99)SZjrZut{l;=5FvL24)X`GdP2K~pX6?f?b{s)8+%7K!!VCAxM=G3NS3CHyDBK^^fuJ=Pzh*s$hW)>S$Uf;UUA3Hl}F^rCH57QSTaJ>LqwhmIaWGyuAtw4UZlQxT(gm90)MgFJ%HJkfLFKN!)-dnE-5kp3}l_+p5e|2*wyU?j&eUd{!)TwP=c4D47Xv>Zgp-)O~4XCPTI|9ILpp)=}56D=tCMlW;i!FW3K=jR`nm!m_%&V+D!?UlbzZfDYr*rhh2ij5UEw;r7XMQz$WQ$%NA~BF>~ZWSkb!zw{W1FgK-Q%v-mA+AV(_}S@QSaR<K!4^=g^~oK20e7+Qr#+f0m9g?ell$`<p=;A)nbya(3ZA>tf{kToN59l@c~Z~RYo(;wfhu!F843E{&*gBdCpJ2_aVq&Z5fo1-dX5FRMo>2=8JF8*J$6iT-ghMD)F_(ug}|08Rq_HK=~#7lJFbR%ayu%}=G*)T*IfNHX&M)70~$014p$W7qD*hGqj72$#UU)&=h^y?_hFH&SF7SRzq3v&ZC@qug1wEB+C?!4MFI@dRlC|fL%N{A6`n55tb_FUq_$YC#z{0?sru~Wh!0fAqP>7T^7PRgvHYvHk_y%RSP;JriT7M0NxBj=#qc=}8&B&Eb&@GCfAetSK+&5k@#)%_Qy%6Ur-R=)cuK%5?n3o56OlHn9NisSzf$7#XhbDVzt_Ceg3eh<`z27jlNUPxy|vIMLY6yIV%Oi@}FyJ!Bhm?`<ZviWmUu;Z(4*J6`hoONYKM%l8hjCm_@zr`m5OzOIcFW<k;n>Z(bs|%h`G&Y^i|3rAXI<Vr{eOCsTQLzSWkg(7dPtO20YHZU3m?pNY4he?TqcdMrslPgfT}?*S;Vw2_KH7(eF*S&+BQ1gEb_a-W^cXq<vcFAkFiz`Zchn7&aC!0cM0l)0-0NYshk=SjYXw&$H3$uQ7s62!KC(Kg&C%v-Gc0&sUi_cagGPcQO8sDsMa3TrXa?fl&B3!OX^g!Fj!Y766yrHG1Fn?=Nf!84bBPS3JrqM&dvhJl)!nqiX4080!zgghwx>u{(j_BS0WBVi69k@1#iJ)O?n@xNHF%iHwTiqq6^TnU-#@&XK+)O?*#-gSmb-nLjf#9>1odlFPI*L9FMCasgZnHz9X(LTX3+TJwWy7#o?sAWVDU43{o;(^m}0$lqsCC=ErRCHmIm3IM}ueJYnp93g;->f468M7?%NmR>ic<jDCQv<#nX79mtFhxT*KU>Z8+K|buDb;6lbebK*>0oN)5YYm?5!8!+A^;lrcRChx-8CaTI>I+mb@129yb}4RIiQ*)1}+31}oGp$^3f%zByT$DnhN{jfYBhPC>psznoP{|Oyc*4Vio{#b~>r5>)HxH_R$HZX$dr6yz-`n8c035o)gz9<|o=Q2uWd%ovHiX}M#?$AfKK`UT;4&a1&rGw`ZN8|-tz{lhfwL$;I%v3XGV1tA@Z!Os9_FQ`u+FXvJ5$yl&5CS<f-Y=1|mX0hG<G59iwu32Tz-lmZ2}%3aF^e9UxGk{isZ5JkEnm|E2&>4{tXses&by;x5J>nekOZqQvF{O|Uu|Jf6|*MC8^=Z<$ci}*tpqz@&gxFO!rau9*s|?%f{PA*`7pwaZz`em`4m$DSWv5u3<%h(gMrl|QB7~m5{Fj0m|CZ!yPKn|5zXXSiO(TG^`ubW(HfzD%WBz%qS@mTp0%DhCx#(c08%7NdZr4FRV8uQWk)2wg*hl!ouwg%<Bq|plrbV<zA(2%N%gV_539PRlw>^|9%~c;R0YYOqePQmcsP%J=t*<fwu`jd{M1=pat|vx!+V)2T09O%g8Y0ozfsFfWJQyQ&|PC@0Sqy_L5E|lm-$>q(j}oO9rxvUTpQu0=(0eaU2uBhM7<W{-!+8-y3(Z%OG?SWTZ!f(R2=t`s{=AW;=DIKn7XaoDBkmE&8*zv_z#$Zs-|ooL6%o&o#hB`QYm|XY;Uq<q}Z+4J+BG87Yo-CbtQ~+&EhU@$BI|vR%k>rHp>pJ;Nk7BUnPRM?qAgAm`|*t1=*hW4AdU=JI&3wl#WaX#y#`q@l=Vd^8B!0K7EuAD|0ORwS47fi2;myj{te+a++`c{QH-c)SVSS=Ni$&jt|M}2E#uxr3{b=DQLDE`MrrTAa%^wD9?hTiBDev#cGDm>;Di~iNiu^1P^@B*0p2L74j*kt{6@QcGXG96^igWl<rk6S5c3G{h;Y;{Z@vu8q;L@6SVg0DNj2D#T6e<%405d$eYhO)!Qp6#ZRDal{JK^?)6FCoWE}6ZS(y+&E_R1joQCz=M!11JSX=37s);Fz5E)PnK>1BUf<Mtj}^&CtSrF81M5>C!K;;w{JPjNywV^Y@M5fU2k%lxx_gS-Jf5QSe|g$s7jWE9nE_LISRLhnv}ExB<-pP>r!=XnR3mFzrM%^^^6>8NDK+#%bk7Vg6Rlf`#o?(oe`Yy!+oNzz7F01mxY!KK(R<1bYq`x~<S0p8jqUV`_y$=z!ni&0@imWlxx3yymDs%?y@{JMEX7=vvSi14wSlpO<F)C8%iXg$J6;Wc$<k7b?7XQ3mpbK-c(YoI?kR#5v}$d6(OU9F^<5d-Z@<hXTxU%^w`y775_H;XhP_%b{<lxd@&?s|6ud7%yGh8j*6Xh~|MO;j;5q-^EVMUNk!?>{I<m+!TSgJ!!sccDp(zkKjOJlHaCX?Ud2IzQ96TS#QIEiDx-)wyA*4Zsr~$As5G=!u<|i_>Kj2`uk2N!T8OI+k3b-Ia!9XT60f{CG3vp~MA>##pb7DSy{aw;vYp3?@kpdyCi#Cj{ZPjz6>rnpf-Ty9&*w1^_50N1l2Cf}ehgq$rwrJ>BpmeXoYOq8?vrwxU&KiM31=bf(n8^@ZX9Yx&d7_s#-^L1~4PX+I|5rW5Uaj`Yzw41uf)K4fGi~62yrh@{lO|w@lyJB_R3Y%3AWmsm=VCrkcd#+nAJiZXHLC@+Q-dLm0$E%(j4RTZjO8#TQZFH<VWbg$$-qH&6@TOeSvTA0u@Xv*D8m$zQ(N-zQ1CXRXc!*60({Ex47mSd=bMXO1JJKIfCq{n!y~fSIx$`%QsFcDnncwve~Uk1q?fw6!bx$-5`~HOSg|`N=z=hF?<jQ909x4`%Z2_TC0sn_Njt8fJQ(>n=DavfWghBMDr%Kx!2)87%5B47QH&QZA;p9v$`%s-&Ov3VaV|&l+>&#8%(Iqfp_Wa`volPzIlg_fAd4(%9!9i*$*#aK+C7hQMiEm1@PeG0%Rbobgi%}imRKOQ94wv^!;Kf^_~>T#VuGf=hgW|gf!oO6LYxV<8bNGBVL>SZGS3$^rO5f!E7s2?0!c1Ch$IWgE{_XvBr&Y;tmtifs)-@j0of)7{SAw;ZLggUiZ!oCgNjl~Z45^&q0(wN@-0=gA@~v&hrBqxf`&>p0MT>pQHN+$N(cN9emX4bL2VL<ug*+vBDj3Vfll6q6U8rZBov-oJN$QJN6jVMofKiKq-s(jD6qxZpK%UW@T&@(l$0F;*<8Un36e8<)Y)v2CC_cQUWrc!iQB+7_n@I?;;)x=v%BGLJF1nBg4|VgZ5~ZX{_*aM4%f9j@EtG-tlFkjmswv0X~NF$gd@mKD&EQ0uYh8P#vwBEAQ;ic$)!f(qM48)2-EP)lES84vLI`nP&kPV4kS-nu{w72p#MZJe6LUv)s$A)H>b0cMOg9lHN?0mkrfPB&=Q}YY{^z#g2fFZfo>F8mbYM0W<^;gM(Tnmm)Ppd`eTmhQAInjcC>9ZrDZt|t_D@Zc1ogG6fA-khP4>(;l4P#i@8Gz-snQ?>Efp81+q+uu{p_Qcj%=s7>P~524Q!>kQkA2_-=>~H67K2kHVHD|Mo$$B#dPI{8*b!HQnlY2V;rjW);c##An3ikSDk2;);?SY)Z5MdQ2lQ#qF7k69fvJL`lSnH+&z*aZy|->cNI{4u!BUe)=M8j|m#J6R9sA1eB*YUpIO=95En3IukxPelc3q&i-(~9i%|%y^Ov(*!B6tPkPVi*85{r)5@tBip0D#kcYIq*6DxY4?v+V!%Ip$cAgrB@5@8ii(be?V5Q45Jd<B7GS26p^-;%m^vCsnI6IU_zWi`uW^?L=MXy8|6lSc>W};MjjSI8-&WG|qa_(b+nJ;-2xi#Xnh!(Z()1NX3?RNM1!JaDtBs`MU3<e~xT3g)f>hHe^|EP`I{i?CvjNfpCM_=&PjHp+(sL?4N-BTuOLBb->*<-RY(jvFMyr)n9=n#zUyz(04s118kp6Jyi=KA!NJ)R%%=Q}ll<+kc$Lqpv&qdFuA2pM5vY8#M!1FuPJ)y(z<IiD@~v^#|qN5wk2AI3u6;o6eyPs{^MUG<NtAVTVVGQ0EV@uYYJZ7Dh$&L0MW0k5HTagGWFp{6LHdXF7_Am<xJVKyMoydf*N<|V&Y^LGo}Ln1R^3e<8XbT*K4O{jkwNv|0AnnFsMnLRuU4?8j9=j5n##G0ULOi#Uq2Y>x89xxvU8YjrHJa$tJd9Mnvs0VUYqudb@X2GJEf~9LvrTU8@6a8EaA5_cWM?oWQZRBiHph>1l2jY!0by@G1w8IFQ$zf_)%K<CAYmmpwBOWGmNrU!c-s%oD&6fLMs7_}qnbRzj$!LU{tyCCV=6rb0tZ9`t+3069wfNGW$*p#;Z!+f{3u**6nPdO%r|)8vjw49EPWiw>rUs=@oK=qt9_GANAlKTqCex8%^<>#=noQ~sDUJ>NK=B{diK_QBUKMN&n!4&5AZw%k>y6T0&vUyV(kGBY0b;FJI4q~_`&;!2X2NZ3k){tr@{nkOj7Guw1xBE^J`@~6XQjc3A0V8qv|-;dP;f$cVoyaQ5g<4^x3V#Ry<4DvU-`GBR9)c=4}7@>9JO~>YV}%*fj&ib3AW-X8b4+7&?8HIAn=BIKCGnww|~9yf*lfuqzm6XY{ZXFM7t_IfQV$_tFH!Up}NWfbtB@Q>&DN`Yq>eg%`irX&i*PevQ1Br&$2MDm3D3>1kq6W2oY4|V>Bp`iKFZc^(<RG&9fVt7{!bRz_nV_(2S8}g<1#%<zR0QS)p{^okHcF=Zbnd=e<Tw5MX3j83akhn!xqysCU6s0X=x-0btnzx>9K8hlc51TTXBf)AQn|Ge(+{<ofhMlU&>2$DzGrrYJb{=q)dkQUD#D4<l!}rf3ggy&WbT$51m@OcbLyL7^hcGBQG(^}sME%UOfsB~$_r!3asO6ArevK7&<4V+ulI$w>P~;YaxK>Mre%NEhR;H6>rZ$?}@umT<>Re*Qqbq{^tSO}pg#72@T^N3RR?D`+iVV(E&QPXVif8UcIV9`OWL;U)aB<NA=5xNMwOWZhRIs241{AtB%9#x^qHF4!EonUZcF^oeVl?V=|3vjCyTWK}n>XkftNc6448-yVq}$)Q*PZgatEu8|6pLfR<TxrMSjWX~f9&IzV{>UuyqI2rO6l#Ch(tQYpHMkhf%A_?D+7IaEeNcJ?dv_|Xwo0u$8nRIfCRuh6{@py;Rn4*vYHBC5pD{*#G_;l5COCI}1fEjXG^g{0<6o<{;cO0VpLwLJ~4~vozgkpRQX-dI#f0N~OKTyj%qix_>r$Cw^PYSw%SXiAyV-914Q5$FE2NE^S$Y5oAimn-(l|UB_;ld~o>@EjG5pPBSLQYbN1R$wrWQCp<#Vu~l`^Ca&6Jje_ys#idON`<?d#+$(E3YphwO1W^`E@PUqMty%>4FVPQA&<}sFKMUhQDF*QHn&HM^h4#UxCT2rSL&vrTYd5ib4@=C9GH@SOS0rN5p;rQZgXx3w~1;nS(R1Xh=%0x&QD+0)q_Gy1VkF%AvmhpdCuCZ5V71DbJ+)2OyG{Q@<j+3B)duvd!68K$bXm3FFcG=x4Aas#YMww<C%RGN^<;XM07a>6v0k`!3^)oRZRkOzQG~|5;+JvrgBF0m{4*)|T&}JS-K1dvBoDqBy-3aAPXGoG4L*GNA=_TTcE3i951p6;xj978U5Rtr#(DDG~qlPL|3YLw4`QgUcV&tcb8jp(jdCl{EeVsZ`hMefx{TDaY0sO3PVm(khfolP8CxNE?o>J!ShNRYs{Oy*>f(mhC&6a~=RDR3c}GPa6RJB1h~ofl{b`Z8>klu@{EZ$C1kzbcN`|!A}+4WI8-SS-{grvJ+HZvSpJsAzIwXvq>^p5&dq6xT#n)t+B6By8GgJ2fo1I)`Y^C)21Yoy3}_rr6NOBVQB0;1cpmirmF$dwd^=l7~JgT66i@FoZSuBz~j)}g#tOVX6fbO_!A`B4p1C3G}H?}<%D~)j7T3^{1LRrl4H7tLM;Q8W-u8U!bDjT!j4WSVRY!2fagD{M{vjq`2O?1*AahiB)($NYCB)Z>nZ;E?X5sFZAnr+^f_v7_ER270%Yb_?<~=rDpQ`YN6CUTF-ikK&e%D7P{f+lV^Xo{i2v#{Wm29pjfz9ouy`CQXFVRu&mxiI_V|ee(O)6pUn?r7so39!Gt453d4ykkL^_L;CMIL0LV1DYLEWNe4U6WE#Dp~0{rvuq^opBn<Fv+I41NV`w<Gfy0pM%G2ttJe4mc?Fj2jTq*M~GoqJE+t%?mM=vjXpfO$>l`iAgNRTw$xL?rO-AAPuFaP8G};_BL9t>;Zn37l5Y#RmIuf17$Pyevfs?{w2dd7R|n;g9+*2<>_QDR=jxOW0B&Y{s#Qi?DSsBhxdga;yB%?cMm>P^GI%wEW9z}9KIcv+sv}!5t$80@)E$z0s5fF<V=m>{!1w2avX*QF2X-hn;{qHGWq+KI`}=BpMX?`BS2BjB7pACvUR)P3I8au{NS&+A<(t9Lh%n@zsRn;wq*$jh5a>LNi-2~98R|u$L50f>|7U04yyuBpWc3s&l@k)0Met0lOV}54?nNNnJ4{YJgCeA1U~%f6HTe4k$9McYI4VkrbvlU)*f0<_QgzcaqXK5^H`MQRa~$L<D{wrlNH(%*fq3{?vJnkE5mgg?S2I5!C^g@yS9Yn``_LIa6GcI4`tE_qMp3*V~o~(efz%VtIf}6FN*T=KYKJ+H;}@Xu?70-jJni^4ozr%Qp%kv&@ysX(-vK_EYe_9T5TS>+{Silg3mVEP=i^$ha{yqc|@5+ccO&JbcoYYRg!B&2nf<(D01l8XS3ZFV_jPojcX5pv0^6$>|a431iYkeFD=va%CGKFU45j=57Bv;|62*Y-*vy=hvl%4MbtQZNUpm8c*oHHNwBC6d&r@1+F}za%N4ZEgfubGjT$iFs%v>U?PYfja5Fy7Mj8c!9+TmmpZM=L-{cc#_pRne9vEB*>xn%2U-FhI7~9K(IGWfDf(xzB`S9i6CjLdk*wLi*-I|XK7;6B@-btN4-!)t|YhGEA{mY@IobwY+S<G6gDOIHN?tcGmZCF0Wf}*jvASgMR3Pq4!3v|BlsJXoO@HrDwo*a#qd2NsMM}3{oAIY;R%l4GS;VgcdmFlxFpRZu^o5B0@`<lbE&Y0lZYB~gFrSCbtnd1z%siHvL+7%yvUD?D=x2Ygg$di_{9iXd_;dCuisIBZzSxG%&zX^cY?>PLRN5Q!J(oX2s?sz4XEKg)Odk01WNCgyafx#LjL^~D>R;W7ID<<GVwRAUMWsh7gc}_f%Hr|wkRQINMYLc_K@*bk*E`}bJfYxa%bp9=|^6Aa;Ec<QT50IK|Cbz8duXWLtebip4L{=eOtaS>&&mj?10JIq)Kf$JG&%kGAuj@69lI9HVb?3hchTqGir{qqo4pWSXiyM?nVWyEhGeBsMdM<&asH?9QII(Nj9MMNOE4EafIHma5L;4A3>I5ZBboEM{7K+E!{gz?Wl|6e#l#|d6Bwf1~-;q)C+{R$HBshX(<A0V-%RE6kYmK97P0dVig+1JS)oPnyuf=q>LGht#-nH0D5P}4_6AC+f-%pSTZwhc6klLwMt#M`XoR$>%mMbNEosSY!&2)EQ(Iw#!D6LE{?VR{UiPY1P^eWVuS|}y@C9-LOn2H&B4S$-hfg0UdY%vJ!V@=&h@j}K-|4q&M6c@Sj#lTd=gF(e+BwZnQ7)R$f>DbWfwR)a(6BIk5C0dEP?ZeuUtM}I}M2^O^)yiZjPK54&t`v?J|MQ75Vk0TQ_n=NR3x}Ow7mMCieJXgBXDZ$Y8OR3lU)YWcq97D4bsg^?0+>`6dn!hr=-_ZPKcF6RNvdJpOp17}?&TW^6TF?bzuD3;pO3pFP=I>KX1aS~5ZG!y9lC~OLXATy4w<Ar*0$*5n?yYcq|X5i1bTDMxL4y&b&!VbNp}?CM7Yj@&CINNtwb6h6SOUuCn10~Q1yy{mUKkN`(YfWZlSF5yayEf4-0Jwn(ox_4P*-xZK~cCmRGgf1|%cF^3I?SH<QRfYC^UCBGKn;uc_5|v?)B0aK&2#jq`#<P@t||03In&q*_g`Ldt>sSZW*eaF$%pds(t$O0*To{}mS!Lm0N21S&%Q*s9Fj;s({D)wv5UbXV<cE5S$i=9RID33L16T`eQ`_M61zGrX$TRuiIGuxUp3qK6h?x?bh;AFFn3Hv67edDL|=)CrjXVFkelXrWn0M-DKn12Mb;%Wi1O;g2`#Y+GtW#}QI23B`@(uq`R9*C=AtZ+gh1bV#$+z~8MOh$qg-UA8N<xKtf)Y-dUslr4<6M&ef-BmhkwTC82Y-%X;agD#4TF*K-k=hT9yDsa&ul=Wi#6=MIg4!T;W(#c`mC5n$>Bu*8t5lZ|scJX2$3l#T#x~F_<QtJTTDUgeDj2_*Z9&*lgqr^I;C$0d^#(E?o@(a48L?v$sq6idS;HstO1-R(}MlnEl&8y2@g!x~xI`1t(=df<b%`6#j5m!r)_(+Jm`HueQ-dWf)DA1>NBWzhv9_a+zmEPio@c2(<RvGD}Ku<ruU+Df+4Q2}X{IqboS`#teToM%O0m=)V1)2$&pXMbK=!afGGcldl9*JMj&;`gteTi=$MHzm!K`ED78SFrcdcszOdmvAWqMb%{bj5mrg|KLSX-<lreV)A<K<|dP0xnWRagg@X+Z4%1&EzT6({0WzP=Y@kv{Cpj;FG{R6Y%T>WHmV0SJeYjYh9B1YH6jeqq4)YiY{bPym1Pn9xmG+BkTNaS3QIv>h`W}sbg#;y|kN2OOoybz%BsX35#uO7<cwhXP9YhV=33XK%S30TF*<>#4wvXf8G6k4f0lU?C+E%DL_;UwpsCf4gqz|TLHM6Wcj_^$~X1%R0p`ID#4pCvJ<AEzZ%LZ)l^6pDG^VV9UJn5cY28FaH?RG;)ZD>uBQ13hf74qL^PAj=7f%OWif{e2FM1#td>cwN_D~NGgNaa`t?<X(e{vxJhqSljWeF?%{9dS7{6Ut6d{LCGGn)AGm*m%lsE!4l|AhYtU5uSRu2J2h-4lCb~NXDEpf6mb?&1LEq8a`qRcmr@U9ER1r7D&TH-e!<q7+}&IfI&)nzwV0g|u{m|C6(rl@*4ex#yRl3HO-0%Woa77CXwpoLs6d_c1<<QREPRSiB}xGSKK0)${|PmJrBa~(EBcF&6Bol=Jq-hR*yoKUF7=>ViiaE-ZZo>XoC5D+S(c=c9sZ33;6`a=X9i0;8T3Y_f_Qzogh#Mf-7U0+ZcgmbflOgE~bsJ~+=EI|gIle`o?WUQ+8I;;VTcq!?yp7my0-Y7_a-(4fPeR_h{KPd46A&=|<a?oB0YU81DvZbz;Wg~>K6Q!nv)M_}#tF~Pdpffb&#vuNXRxs!zBPWWHW5iiqpg<<x7lhaA7GU#Ysei~pNm5*i^mUCZd2THpB|(2_DHQC*UNdWw5`O_H92NV-fZ)XHPx1SAH@bW{rHNnLjYG%!lA1l6rsjhJ$srMfwA`9nJ-g6R^V2yv78P$M)V;{bSE<D)HgH*Kh;Q;_^?u25ZjWLhPz*0m-8stjhorQ{P*GKrwm#)gozD9e=K=8nLq#t%?Tbn4>YxW=)$~Z_NRL>k<1#<1diCo!nX`KoX76=(R<T`L%NjAwv(4;Kcu_+z6nJ0R`FCs74l-fq8u<=}_Rv}O@fE}7kRC^3dwrHS6B2224MfW|&t@yr5${3c5oG8J5`46EV6=BXq*_cP$Ih!MYtel!y9*&2{v_x4lqhA&HsHWU77j*Xzat>&_Gi&a+c?=Ix8QJkQkWgv#qYoTB&%?i)D7?RQlbo~MrWU5T|;Tgcb5Y+qV!q4Oz@$N8H7pW=3-q<Xah!5xg90n5_}pYWNVrb>(whdoGF=$zN~FAdp1Kb04eOBvg{KBz&<zwTi5{}0V1fmso<lOi0m9?EZc1^9h+;k()Jrx&!~)FSLN-h3fjE=Skr7o5z5YCGH%Ucz8*p79?hveRH*SBWJ1xjBJsW<g%J6EBjAVTAYS-#qM-Xpc)De-mzMKPxJn9gfszhZar7k@hLmJO)`$K2<xe38Y%6%e4z84{Dfxj$73d|N1&~s`M9sA)Jt>DoyHfAtO9}G@5>^aT4M*MycZ}r_KmGbn`Os`t8T(6%Hso<(F1#SosNmgKGwRLJ$UQ_Cts><6;-l63?>*_aqL_}<V=kw5u9)6lb^zxL0Rz{yAR$)c7|~Pu^s_)%+mzod&^nXQo$N?~>L7AKD+M@Y5&og|ud|*+u_cavU5RXpnx-wWS~;Cvxo3H9yq@s7f|`<hBnB8txx*U2`}&8fOWby-+j#&>m$6D9T12*uladVDU5qExS=gnJvl(HaL;&M*!zP2LaE>>Lihhce`tQXoqr7j*{f|dk1;3~=E9#{hcj!qN1<JarG|ME7tr_ZNAF2-4=bt`_nDzu9O4KFgSwhiT@4g5*AgM`OR_t6*O_T>0D>GdN^PEjB+v(yJ9&gD0U$2<AaAAQCLFYMBAvvyjAuM$R^TJRuGhe$-tG;oTNi%hhH4OjAFr0JVOUY#_Ks;du9(M01VNfeQn)-$6MaPnr7{I+7uL(&Y4eB%0x51LxhUDW#<yzuzbUI7e?xuKpEA-Bjei^4m?0cHAo^>on&ftdV&hV3`YCl4aZI`_JQRlst7H!Qk-x!!01%!Yi*;%~8T?TcvxnKNq0;b4=+}+Rt0m?v0$RelgbYuo=oUauX#c+CiP{aZZa8k}58LVB8zzTG9hQoFbP&AHo-aG<quCN+7swZ-y-Y;0yriD=fkZqxV<=HI#Xw&FqKU8Z_)=Sb&u95V0YE=!nHH$6X!B;mli*U50Tv>tJk|_v3>g5RuFXZ3t&U3)*QO{LkcAm7TIw{!0mq2te9I0om1p3$kJb9*|J`hgI;-5QZoIV783W^+#ke%YqHHbmQzHOW!p}N&nU&jx8GWEFNRGz;-3cVV7M>X{n=Vv{i!+?;da<<BgfH-ztj-n!nyMr$Jq9@ZJ@gF?L$fLUu)YvMJLKRUDGWc@VJ}x++-40H50uYGm+qyb7>0GbLG4U}M>ebt^U7nk1&JxXb#nMyT{ZX{IYR(s&0=g7MA(#3P)e}r6##$iJfB59X=sUM%V4Tu|gGFQsziurJN6@h9%1<2%P_#(i_=afSSx4gh6J&i4Z{GM!7w!C{W;Pw6VMALqK&!#PwT!fQS_cx!I)EeVvo35P(^V`(`Uj@kQ-+2%!*4D+IT)?JBAr}#Nc5=mt(lxyp#dO!z+MdruSsHmK-pbLQnR1-p-t9JV>*D~BkekOth+yb_0dO7j-*7;5<R`y9SxIWb6xTFYz4x=@q!k4!TEJE#|VyoM<+ghLcRNzby)~zgA9QOQ_35*W{B2(!;4x#ei2O42r#FnrHL%lo+X+ZI>}n(0GG3c#MnKAfu>EN)?S^j);9zQtC2ao=l>dJb_tv8MzYEQRO=$^#cTGQr_u!eTBd50*~JbP_1=QRY;Ak3;`zfjrQ~n36_o{i-GZv)!SRL74mD=%L;@v<JIv~cM$~$?2b2KxCTQ*YT4PaxY0J530Ox{ShNH5&b64F#$O?)TQPY5u8{!U7##T25NhN2%l+^=qqe~)1?5kp%DF~3PrD3kCSd7B&t$d%97d827o`3%QQTX&5AN|qX2(-b2o?~U?{;VLq1&DEzNNmbyoWM72E)u^mQB}gw05nX#hc8MPUS0CYFpBE!J1ODFQOoAF``!EX1e48FS-n%HQuK{qINUGn&TxSC4p47zof*!jP*g`eh_ocxQVCYEZEE*YFe;(=ao=|3Xe#d1SZbi7bZ9GHlM|&)I8a4@A|>r;PwUgF5p-|A`A3S#X4<7((S?a&PvizOjKY-3NzB!;7CyqkVT-Cl_5hsIXHq9(SHq2FmC^*wuZH4IfilZcx0chpRn;<MZ>B@*UQGt*fVGN#WCa<xJxPl|mfiYgI8BvN8Ok!wzkU*v*`~e}&=Acvp8J7r<5r*_m^TpUDQ2crd9>bn&sJj;1TlH${^a|aj6^0k=1Se_#Q_zi<l7c9%w>z(n+X&2>%Nmik9zhZL%(@-P}WoOa&W_bBK5Z9+^wEM&<rZ0nS^?4ss9@2CI&?2IG?+GrxsvEVbZ$A+Xx&`x!qi@tfFG~dK^Ay0h{$gL1x3wa3&Ww=^k0A?&NQOe-$gcx-b&RMn&*UL23px;YGt7ie0O_3<DN4Xl>ED{XT0!qNuw-%))44+}>rqyBe8M+PpX|)Om)lqL%fwEi>Gd8qcuDQ0}_8ak2cuTcP9iV{$i;bddyoyqx>%pW>@rD;?2dk3V#-_V$oMFNlj0W-={UUn<a|sWtlqt_Fpq+$$?m7~u<o`0JV2_|{u|K(P|X!QlzFZZ%R0ym8d^g`gozBzA5}>GB;kq93^IPqq9yN*_HV+WM1*P;mA$J>ds>S3hDA(1xo2AyZJ2s#Jk?Bzxc`rqCxR)9s0H9{_WebSn5(4HERD;X--Q<$7?G>XS=Vk}Pk{DX1Wvhv>O6S>B2MGo3v96QFb>L#cdqr(c<!K)S3Cf%KGTN5?efcNjDJ9J0j!`eUuuV;=0+i0Gu_)1_GS(pIMfn-w9lVZ|?1Uk+JFulm$FFLnWjCOxRx3TrNV@~-~Hu#9Q7gw!$pUY-eiPqYl^U*C1f*JwIV`cYj)_1UUrnjBeU7UPctBq|fi0+DXbrA3m>QaSx~l$A*5NkdhNUPY955Mv9{Tp$0yxm+($jc<2`c(<Y=>*jU3N&>H*#7=i!oBQu~%IYrL)n)!rc#{%|fuZiLp_D%I1^QD~@7bav>FZYPEfaa*0-Zk?QfW10GlmP1?u2?sl6mTC;ok^R=r#;fZ@Xh()dp8z-aT2mZg};R$~s)Bd02&}Uvc9#cNgHy0?vAbfxGsNdg%U}t5ZZ!LYod_JB|Jz<^*lV%LegOs;RV}vQRPSa-asjMXr|W&?IoD2Lq9yL^s%46v5h0e}6V*t4Uz7GSv=Y*Q*#}NkYkTnLqMnpbreRdMX<<iLW5R_uCtZ8A*6FDcwDinACU{?mBQqx$xC!UXJMz`hq`b-_w57ly=y^oZB}`|KvT~Rj43p&^$QQxT+gb<29KSOgG|t^W0q5w={ie!!lgMtlz!=TMntVs_{%+X<7dDeGzfKB}R?PSz@S5uFj2)n0?C{a8RG8#_`zbMb?nAn1ml~hog~0Dqsl{#;JC-D~JEnTX`_<R%S@WQi|H<{90ehg&#l<<^)_14uFcy<?5p|Bp8qmEu<LYDC-TQM}hXhu3j3a!Dx?onWKoZ2I@gc-;qE}?$MDC$k^wa?r*<JfPZbRXsh!c)w1nX4;&gf69P_2*!0*?yd`vT7zj`NFdiYk*A;bSSm)KNj|Sl053SFZ!DxQUAaWM!N^P8WLYrs7;&gTv`1P;lyUpCnsL1tyDAMth4;fau1c_EoDxsZE54#_rrdP6LrC}L#K=%sph=HLWE})H}bw@46b^or)--i<B$Ul=GT_TIC0W=T+B@ClS)G~&u5QAPeo@2S__lvf~=nwJrY(V!KdB0GMm-^ceYvIm5Dim28M*T#<jyRWRv`1|~d6M*BMg7--^6_Vhi+Cm3Qn#V<AXe^KS}JrqiW43wrseCG#b%jRKea&nZm2Y(M0jKDYC(^dZT##xL_dnpl8o7-?_Lgw{N?4TIK4->24lT5u<1n+Lb|prxb4}MJqf0Bs@)>wM4;HQ>qq_mRW2+giY19S<GrP(h`GbyOB`6SwcfXHziY>{bL%adwPi8$;+y*CuO@;j{ZJ~h`?B^i<wPpy*4!03fj2)eBED=Jb}EB5(<KUBig)xNq*oNjVTyfV1)aK`a%@|YDoK{sEy3>s+gVfV*Oml$UDTB{eENU?AF7d=a{'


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


# ---------------------------------------------------------------------------
# Color theme (exact reference palette by default + env recolor hooks)
# ---------------------------------------------------------------------------
_REF_MAKO_STOPS = [
    "#12080D",
    "#2E1E3B",
    "#3F376F",
    "#3B589A",
    "#357BA3",
    "#359DAB",
    "#47C0AD",
    "#8EDAB3",
    "#D5F1DC",
]
_REF_LINE_BLUE = "#287DAB"
_REF_DOT_BLUE = "#214F6B"
_REF_CI_GRAY = "#90959B"
_REF_BAND_PINK = "#FFC9D4"


def _resolve_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom or env_cmap)

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        line_color = pal[0]
        dot_color = pal[1] if len(pal) > 1 else pal[0]
        band_color = pal[2] if len(pal) > 2 else pal[0]
        band_alpha = 0.28
        ci_color = "#8A8F99"
    else:
        pal = None
        line_color = _REF_LINE_BLUE
        dot_color = _REF_DOT_BLUE
        band_color = _REF_BAND_PINK
        band_alpha = 0.88
        ci_color = _REF_CI_GRAY

    if env_cmap:
        map_cmap = plt.get_cmap(env_cmap)
    elif pal is not None:
        # Distinct sequential blend when palette is switched without cmap
        base_c = pal[: min(5, len(pal))]
        map_cmap = LinearSegmentedColormap.from_list("custom_seq", base_c, N=256)
    else:
        map_cmap = LinearSegmentedColormap.from_list(
            "ref_africa_mako", _REF_MAKO_STOPS, N=256
        )

    return {
        "recolor": recolor,
        "map_cmap": map_cmap,
        "line_color": line_color,
        "dot_color": dot_color,
        "band_color": band_color,
        "band_alpha": band_alpha,
        "ci_color": ci_color,
    }


# ---------------------------------------------------------------------------
# African country groups & geometry helpers
# ---------------------------------------------------------------------------
_EXCLUDED_WHITE = {"MAR", "DZA", "TUN", "LBY", "EGY", "SAH", "ZAF", "LSO", "SWZ"}

_ACTIVE_COUNTRIES = [
    "AGO", "BDI", "BEN", "BFA", "BWA", "CAF", "CIV", "CMR", "COD", "COG",
    "DJI", "ERI", "ETH", "GAB", "GHA", "GIN", "GMB", "GNB", "GNQ", "KEN",
    "LBR", "MDG", "MLI", "MOZ", "MRT", "MWI", "NAM", "NER", "NGA", "RWA",
    "SDN", "SDS", "SEN", "SLE", "SOL", "SOM", "TCD", "TGO", "TZA", "UGA",
    "ZMB", "ZWE",
]

# Approximate target number of sub-national cells per country (admin-1 scale)
_COUNTRY_NCELLS = {
    "COD": 28, "ETH": 24, "TZA": 22, "NGA": 24, "MOZ": 18, "MDG": 16,
    "AGO": 16, "ZMB": 14, "KEN": 20, "SDN": 12, "SDS": 10, "CMR": 13,
    "MLI": 12, "NER": 11, "TCD": 11, "MRT": 8, "NAM": 10, "BWA": 9,
    "ZWE": 10, "SOM": 12, "SOL": 4, "GHA": 12, "CIV": 12, "GIN": 10,
    "BFA": 12, "SEN": 10, "BEN": 7, "TGO": 6, "LBR": 7, "SLE": 7,
    "GNB": 4, "GMB": 2, "COG": 9, "GAB": 6, "GNQ": 3, "CAF": 10,
    "UGA": 14, "RWA": 4, "BDI": 4, "MWI": 8, "ERI": 5, "DJI": 2,
}

# Major inland lakes (white cutouts for authentic geography)
_LAKES = [
    # Lake Victoria
    np.array([
        [31.7, -1.0], [32.3, 0.0], [33.4, 0.3], [34.2, 0.1], [34.7, -0.3],
        [34.1, -1.3], [33.8, -2.1], [33.0, -2.9], [31.9, -2.6], [31.6, -1.8],
    ]),
    # Lake Tanganyika
    np.array([
        [29.1, -3.3], [29.6, -3.5], [29.7, -5.0], [30.4, -6.5], [30.9, -8.2],
        [30.5, -8.8], [30.1, -7.8], [29.4, -6.2], [29.0, -4.5],
    ]),
    # Lake Malawi
    np.array([
        [34.0, -9.6], [34.5, -10.0], [34.8, -11.5], [34.9, -13.1], [35.2, -14.2],
        [34.7, -14.4], [34.2, -13.0], [34.0, -11.2], [33.8, -10.1],
    ]),
    # Lake Turkana
    np.array([
        [35.9, 4.5], [36.3, 4.5], [36.6, 3.3], [36.2, 2.5], [35.8, 3.1],
    ]),
]


def _poly_area(pts: np.ndarray) -> float:
    x, y = pts[:, 0], pts[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))


def _sample_points_in_poly(
    pts: np.ndarray, n: int, rng: np.random.Generator
) -> np.ndarray:
    """Jittered grid / rejection sampling inside a polygon for balanced Voronoi cells."""
    path = MplPath(pts)
    xmin, ymin = pts.min(axis=0)
    xmax, ymax = pts.max(axis=0)
    cx, cy = pts.mean(axis=0)
    if n <= 1:
        if path.contains_point((cx, cy)):
            return np.array([[cx, cy]])
        return np.array([pts[len(pts) // 2]])

    # Collect interior candidates
    cand = []
    aspect = max(0.3, (xmax - xmin) / max(ymax - ymin, 1e-3))
    nx = max(2, int(np.ceil(np.sqrt(n * aspect * 2.2))))
    ny = max(2, int(np.ceil(np.sqrt(n / aspect * 2.2))))
    xs = np.linspace(xmin, xmax, nx + 2)[1:-1]
    ys = np.linspace(ymin, ymax, ny + 2)[1:-1]
    gx, gy = np.meshgrid(xs, ys)
    dx = (xmax - xmin) / (nx + 1)
    dy = (ymax - ymin) / (ny + 1)
    jx = gx.ravel() + rng.uniform(-0.36 * dx, 0.36 * dx, gx.size)
    jy = gy.ravel() + rng.uniform(-0.36 * dy, 0.36 * dy, gy.size)
    grid = np.column_stack([jx, jy])
    mask = path.contains_points(grid)
    if mask.any():
        cand.append(grid[mask])

    # Rejection top-up
    tries = 0
    while (sum(len(c) for c in cand) < n) and tries < 8:
        rx = rng.uniform(xmin, xmax, n * 10)
        ry = rng.uniform(ymin, ymax, n * 10)
        rpts = np.column_stack([rx, ry])
        rm = path.contains_points(rpts)
        if rm.any():
            cand.append(rpts[rm])
        tries += 1

    if not cand:
        return np.array([[cx, cy]])
    all_pts = np.vstack(cand)
    if len(all_pts) >= n:
        idx = rng.choice(len(all_pts), size=n, replace=False)
        return all_pts[idx]
    return all_pts


def _voronoi_cells_for_poly(
    pts: np.ndarray, n: int, rng: np.random.Generator
) -> tuple[list[np.ndarray], list[tuple[float, float]]]:
    """Return clipped-ready Voronoi polygon vertices and centroids for a country ring."""
    seeds = _sample_points_in_poly(pts, n, rng)
    if len(seeds) < 3:
        return [pts], [(float(pts[:, 0].mean()), float(pts[:, 1].mean()))]

    xmin, ymin = pts.min(axis=0)
    xmax, ymax = pts.max(axis=0)
    pad = max(xmax - xmin, ymax - ymin) * 2.5 + 8.0
    cx, cy = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax)
    ang = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    ghost = np.column_stack([cx + pad * np.cos(ang), cy + pad * np.sin(ang)])
    vor = Voronoi(np.vstack([seeds, ghost]))

    cells = []
    centroids = []
    for i in range(len(seeds)):
        reg_idx = vor.point_region[i]
        verts_idx = vor.regions[reg_idx]
        if not verts_idx or -1 in verts_idx:
            continue
        poly = vor.vertices[verts_idx]
        cells.append(poly)
        centroids.append((float(seeds[i, 0]), float(seeds[i, 1])))
    if not cells:
        return [pts], [(float(cx), float(cy))]
    return cells, centroids


def _is_desert_white(code: str, lon: float, lat: float) -> bool:
    """Replicate northern Sahara & arid southwestern Namibia blank regions."""
    if code == "MRT" and lat > 18.0:
        return True
    if code == "MLI":
        # North of ~16.8°N blank except a central-western angled wedge
        if lat > 20.2:
            return True
        if lat > 16.5 and lon > -2.5:
            return True
        if lat > 17.5 and lon < -7.0:
            return True
    if code == "NER" and (lat > 16.2 or (lat > 15.1 and lon > 11.2)):
        return True
    if code == "TCD" and lat > 15.3:
        return True
    if code == "NAM" and (lat < -23.0 and lon < 17.8):
        return True
    if code == "BWA" and lat < -26.2:
        return True
    return False


def _smooth_field(
    lon: float,
    lat: float,
    blobs: list[tuple[float, float, float, float, float]],
    base: float,
) -> float:
    val = base
    for bx, by, sx, sy, amp in blobs:
        val += amp * np.exp(-0.5 * (((lon - bx) / sx) ** 2 + ((lat - by) / sy) ** 2))
    return val


def _sample_count_value(
    code: str, lon: float, lat: float, rng: np.random.Generator
) -> float:
    """Log-scale sample count (1 .. 1500+) spatially matched to panel a."""
    # (lon, lat, sigma_lon, sigma_lat, amplitude in log10 space)
    blobs = [
        (33.5, 19.0, 5.5, 4.0, 1.05),   # Sudan NE high (pale mint block)
        (23.5, 15.8, 4.0, 3.6, -1.05),  # Darfur/Chad dark block
        (16.0, 13.0, 4.2, 3.2, -0.45),  # Chad mid-dark
        (37.8, 7.2, 3.8, 3.8, 0.72),    # Ethiopia S/central mint-teal
        (38.0, 0.8, 3.6, 3.6, 0.58),    # Kenya teal
        (34.5, -6.5, 5.2, 5.0, 0.62),   # Tanzania teal
        (31.5, 1.2, 2.8, 2.5, 0.55),    # Uganda teal
        (46.8, -18.5, 3.2, 5.2, 0.75),  # Madagascar bright teal
        (35.0, -16.0, 3.5, 5.0, 0.52),  # Mozambique / Malawi
        (24.5, -7.0, 5.5, 5.5, 0.72),   # Central/S DRC bright teal-mint
        (21.0, 2.5, 4.0, 3.5, -0.45),   # N DRC border darker
        (-4.5, 10.5, 7.5, 4.2, 0.45),   # West Africa humid belt
        (-13.5, 13.0, 4.0, 3.2, 0.42),  # Senegal/Guinea
        (8.0, 9.0, 4.2, 3.8, 0.42),     # Nigeria
        (15.5, -18.5, 4.0, 4.0, -0.45), # SW Angola / Namibia edge dark
        (24.0, -22.5, 4.2, 3.2, -0.35), # Botswana low
        (29.0, -19.0, 3.2, 2.8, 0.35),  # Zimbabwe mid-high
        (43.0, 5.5, 4.5, 4.5, 0.30),    # Somalia coast
        (28.5, 10.0, 3.5, 3.5, -0.45),  # S Sudan dark-indigo
    ]
    log_n = _smooth_field(lon, lat, blobs, base=1.40)

    offsets = {
        "SDN": 0.48 if lon > 29.8 else -0.82,
        "SDS": -0.25 if lon < 29.0 else 0.08,
        "ETH": 0.18 if lat < 9.5 else -0.18,
        "MDG": 0.25,
        "TZA": 0.16,
        "KEN": 0.14,
        "UGA": 0.10,
        "MLI": -0.28 if lat > 14.0 else 0.18,
        "NER": -0.22 if lat > 14.0 else 0.10,
        "TCD": -0.28,
        "COD": -0.28 if lat > -0.5 else 0.22,
        "NAM": -0.38 if lat < -19.5 else -0.05,
        "BWA": -0.22 if lat < -21.0 else 0.12,
        "GHA": 0.18,
        "SEN": 0.14,
        "GMB": 0.30,
        "MOZ": 0.16,
        "ZMB": 0.14,
        "MWI": 0.22,
        "RWA": 0.20,
        "BDI": 0.16,
        "SOM": -0.10,
        "SOL": 0.08,
        "ERI": -0.08,
        "DJI": 0.45,
    }
    log_n += offsets.get(code, 0.0)
    log_n += rng.normal(0.0, 0.24)
    u = rng.random()
    if u < 0.045:
        log_n -= rng.uniform(0.45, 0.95)
    elif u > 0.955:
        log_n += rng.uniform(0.35, 0.70)
    return float(np.clip(10 ** log_n, 1.0, 1450.0))


def _prevalence_value(
    code: str, lon: float, lat: float, rng: np.random.Generator
) -> float:
    """Linear prevalence (0 .. 85%) spatially matched to panel b."""
    blobs = [
        # Very low: Horn of Africa + Sudan + Ethiopia + Somalia + N Kenya
        (36.0, 13.0, 9.0, 7.5, -34.0),
        (44.5, 7.0, 7.0, 6.5, -36.0),
        # Very low: Southern Africa (Namibia, Botswana, Zimbabwe, S Mozambique)
        (22.5, -22.5, 9.5, 6.5, -32.0),
        (30.5, -21.0, 5.5, 5.5, -22.0),
        # High: West Africa humid belt (moderate-teal, not washed out)
        (-6.0, 8.8, 7.5, 4.5, 22.0),
        (1.5, 10.2, 6.2, 4.0, 20.0),
        (8.5, 8.8, 4.8, 4.2, 16.0),
        # High: Central Africa (DRC, Congo, Gabon, CAR)
        (21.5, -1.5, 7.5, 6.5, 18.0),
        (15.5, 2.5, 5.5, 4.5, 14.0),
        # High: Mozambique coast / Malawi / SE Tanzania
        (36.5, -12.5, 4.8, 6.0, 20.0),
        # Moderate-high: Uganda / W Kenya
        (32.5, 0.8, 3.8, 3.2, 13.0),
        # Low-moderate: Northern arid Sahel edge
        (0.0, 17.5, 15.0, 3.5, -20.0),
    ]
    prev = _smooth_field(lon, lat, blobs, base=23.0)

    offsets = {
        "SDN": -28.0, "ERI": -28.0, "ETH": -24.0, "SOM": -30.0, "SOL": -28.0,
        "DJI": -28.0, "KEN": -14.0 if lon > 37.0 else 4.0,
        "NAM": -21.0, "BWA": -19.0, "ZWE": -16.0,
        "MLI": -14.0 if lat > 14.5 else 9.0,
        "NER": -12.0 if lat > 14.0 else 6.0,
        "TCD": -14.0 if lat > 13.0 else 3.0,
        "MRT": -18.0 if lat > 16.5 else -5.0,
        "SLE": 8.0, "LBR": 10.0, "CIV": 7.0, "GHA": 8.0, "GIN": 9.0,
        "BFA": 10.0, "BEN": 7.0, "TGO": 6.0, "NGA": 2.0,
        "CAF": 5.0, "COG": 7.0, "GAB": 5.0, "COD": 4.0,
        "MOZ": 8.0 if lat > -21.0 else -14.0,
        "MWI": 6.0, "UGA": 5.0, "TZA": -4.0 if lon > 36.5 else 4.0,
        "AGO": -10.0 if lat < -13.5 else 2.0,
        "ZMB": -3.0 if lat < -14.5 else 7.0,
        "SDS": -10.0,
    }
    if code == "MDG":
        prev = 39.0 if (lon > 47.4 and -22.0 < lat < -14.0) else 10.0
        prev += rng.normal(0.0, 4.8)
    else:
        prev += offsets.get(code, 0.0)
        prev += rng.normal(0.0, 7.2)
    return float(np.clip(prev, 2.5, 76.0))


def _draw_africa_map(
    ax: plt.Axes,
    world: dict[str, list[np.ndarray]],
    mode: str,
    cmap,
    rng: np.random.Generator,
):
    """Draw panel a (sample count, log) or panel b (prevalence %, linear)."""
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(-18.8, 52.8)
    ax.set_ylim(-36.2, 38.2)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    norm = LogNorm(vmin=1.0, vmax=1500.0) if mode == "count" else Normalize(vmin=0.0, vmax=85.0)

    # 1. White excluded countries with faint gray internal subdivisions & outer borders
    for code in sorted(_EXCLUDED_WHITE):
        if code not in world:
            continue
        for ring in world[code]:
            if _poly_area(ring) < 0.05:
                continue
            cpath = PathPatch(MplPath(ring), facecolor="none", edgecolor="none")
            ax.add_patch(cpath)
            n_sub = max(3, int(round(_poly_area(ring) / 14.0)))
            n_sub = min(n_sub, 16)
            cells, _ = _voronoi_cells_for_poly(ring, n_sub, rng)
            if cells:
                pc = PatchCollection(
                    [Polygon(c, closed=True) for c in cells],
                    facecolor="#FFFFFF",
                    edgecolor="#CBCDD2",
                    linewidth=0.18,
                    zorder=1,
                )
                ax.add_collection(pc)
                pc.set_clip_path(cpath)
            ax.add_patch(
                Polygon(
                    ring,
                    closed=True,
                    facecolor="none",
                    edgecolor="#9A9DA3",
                    linewidth=0.32,
                    zorder=2,
                )
            )

    # 2. Active sub-Saharan countries with dense sub-national cells
    for code in _ACTIVE_COUNTRIES:
        if code not in world:
            continue
        target_n = _COUNTRY_NCELLS.get(code, 10)
        rings = sorted(world[code], key=_poly_area, reverse=True)
        total_area = sum(_poly_area(r) for r in rings) or 1.0
        for r_idx, ring in enumerate(rings):
            area = _poly_area(ring)
            if area < 0.03:
                continue
            n_cells = max(1, int(round(target_n * area / total_area)))
            if r_idx > 0 and n_cells > 4:
                n_cells = 4
            cpath = PathPatch(MplPath(ring), facecolor="none", edgecolor="none")
            ax.add_patch(cpath)

            cells, centroids = _voronoi_cells_for_poly(ring, n_cells, rng)
            patches = []
            fcolors = []
            ecolors = []
            lws = []
            for poly, (lon, lat) in zip(cells, centroids):
                patches.append(Polygon(poly, closed=True))
                if _is_desert_white(code, lon, lat):
                    fcolors.append((1.0, 1.0, 1.0, 1.0))
                    ecolors.append("#CBCDD2")
                    lws.append(0.16)
                else:
                    if mode == "count":
                        v = _sample_count_value(code, lon, lat, rng)
                    else:
                        v = _prevalence_value(code, lon, lat, rng)
                    fcolors.append(cmap(norm(v)))
                    ecolors.append("#2B2B32")
                    lws.append(0.09)

            pc = PatchCollection(
                patches,
                facecolors=fcolors,
                edgecolors=ecolors,
                linewidths=lws,
                zorder=3,
            )
            ax.add_collection(pc)
            pc.set_clip_path(cpath)

            ax.add_patch(
                Polygon(
                    ring,
                    closed=True,
                    facecolor="none",
                    edgecolor="#4A4D55",
                    linewidth=0.30,
                    alpha=0.55,
                    zorder=4,
                )
            )

    # 3. White inland lakes for geographic realism
    for lake in _LAKES:
        ax.add_patch(
            Polygon(
                lake,
                closed=True,
                facecolor="#FFFFFF",
                edgecolor="#7A7F86",
                linewidth=0.22,
                zorder=5,
            )
        )

    return norm


def _draw_colorbar(
    fig: plt.Figure,
    rect: list[float],
    cmap,
    norm,
    title: str,
    ticks: list[float],
    ticklabels: list[str],
):
    cax = fig.add_axes(rect)
    grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    if isinstance(norm, LogNorm):
        vals = np.logspace(np.log10(norm.vmin), np.log10(norm.vmax), 256).reshape(-1, 1)
        cax.imshow(
            vals,
            aspect="auto",
            origin="lower",
            cmap=cmap,
            norm=norm,
            extent=[0, 1, np.log10(norm.vmin), np.log10(norm.vmax)],
        )
        cax.set_yticks([np.log10(t) for t in ticks])
    else:
        cax.imshow(
            grad * (norm.vmax - norm.vmin) + norm.vmin,
            aspect="auto",
            origin="lower",
            cmap=cmap,
            norm=norm,
            extent=[0, 1, norm.vmin, norm.vmax],
        )
        cax.set_yticks(ticks)

    cax.set_xticks([])
    cax.set_yticklabels(ticklabels, fontsize=8.8, color="#222222")
    cax.yaxis.tick_right()
    cax.tick_params(axis="y", length=3.0, width=0.7, pad=3.5, color="#333333")
    for sp in cax.spines.values():
        sp.set_visible(False)

    # Title aligned directly above colorbar
    cax.text(
        0.5,
        1.07,
        title,
        transform=cax.transAxes,
        ha="center",
        va="bottom",
        fontsize=9.4,
        color="#1A1A1A",
    )


# ---------------------------------------------------------------------------
# Panel c: regional time series data & plotting
# ---------------------------------------------------------------------------
def _make_smooth_curve(knots_x, knots_y, n_out=240):
    kx = np.asarray(knots_x, dtype=float)
    ky = np.asarray(knots_y, dtype=float)
    spl = make_interp_spline(kx, ky, k=3)
    xs = np.linspace(kx[0], kx[-1], n_out)
    ys = np.clip(spl(xs), 0.5, 99.5)
    return xs, ys


def _synth_region_points(
    knots_x,
    knots_y,
    n_plot: int,
    spread: float,
    early_year: float,
    recent_boost: float,
    mid_boost: float,
    zero_mass: float,
    hundred_mass: float,
    rng: np.random.Generator,
    extra_clusters=None,
):
    xs_c, ys_c = _make_smooth_curve(knots_x, knots_y, 200)

    # Survey year distribution: heavy in 1955–1969 and 2000–2015, striped in between
    w_years = []
    p_years = []
    for y in range(int(early_year), 2016):
        if y < 1925:
            w = 0.08
        elif y < 1950:
            w = 0.25 if (y % 3 == 0) else 0.14
        elif y < 1955:
            w = 0.45
        elif y <= 1968:
            w = mid_boost
        elif y < 1999:
            # Periodic vertical survey stripes like real historical reports
            w = 0.72 if (y % 4 in (0, 2)) else 0.30
        elif y <= 2015:
            w = recent_boost * (0.65 + 0.07 * (y - 1999))
        else:
            w = 0.2
        w_years.append(y)
        p_years.append(w)

    if extra_clusters:
        for y0, y1, mult in extra_clusters:
            for i, y in enumerate(w_years):
                if y0 <= y <= y1:
                    p_years[i] *= mult

    probs = np.array(p_years, dtype=float)
    probs /= probs.sum()
    years = rng.choice(w_years, size=n_plot, p=probs).astype(float)
    years += rng.uniform(-0.35, 0.35, size=n_plot)

    mu = np.interp(years, xs_c, ys_c)
    vals = mu + rng.normal(0.0, spread, size=n_plot)

    # Some vertical survey tails across full 0–100% range
    tail_mask = rng.random(n_plot) < 0.14
    vals[tail_mask] = rng.uniform(0.0, 100.0, size=tail_mask.sum())

    # Realistic boundary masses near 0% and 100%
    u = rng.random(n_plot)
    vals[u < zero_mass] = rng.uniform(0.0, 1.8, size=(u < zero_mass).sum())
    vals[(u >= zero_mass) & (u < zero_mass + hundred_mass)] = rng.uniform(
        98.2, 100.0, size=((u >= zero_mass) & (u < zero_mass + hundred_mass)).sum()
    )
    vals = np.clip(vals, 0.0, 100.0)
    return years, vals


def _build_panel_c_specs():
    return [
        {
            "title": "全域汇总",
            "n_label": "$n$ = 50,425",
            "n_plot": 13500,
            "alpha": 0.088,
            "knots_x": [1901, 1918, 1936, 1953, 1966, 1978, 1986, 1995, 2006, 2015],
            "knots_y": [40.0, 49.0, 44.0, 36.0, 27.5, 24.5, 17.0, 28.5, 20.5, 23.5],
            "ci_base": 2.4,
            "ci_early": 5.2,
            "early_year": 1901,
            "spread": 24.0,
            "mid_boost": 2.0,
            "recent_boost": 3.4,
            "zero_mass": 0.14,
            "hundred_mass": 0.04,
            "extra": None,
        },
        {
            "title": "中部区域",
            "n_label": "$n$ = 3,331",
            "n_plot": 3331,
            "alpha": 0.075,
            "knots_x": [1905, 1919, 1930, 1945, 1960, 1977, 1987, 1997, 2007, 2015],
            "knots_y": [21.0, 52.0, 63.0, 50.0, 41.0, 36.5, 39.0, 46.5, 38.5, 23.0],
            "ci_base": 3.8,
            "ci_early": 13.0,
            "early_year": 1905,
            "spread": 25.0,
            "mid_boost": 1.6,
            "recent_boost": 2.6,
            "zero_mass": 0.05,
            "hundred_mass": 0.03,
            "extra": [(1938, 1941, 2.2)],
        },
        {
            "title": "东部区域",
            "n_label": "$n$ = 28,910",
            "n_plot": 9500,
            "alpha": 0.082,
            "knots_x": [1903, 1922, 1937, 1948, 1958, 1966, 1976, 1988, 1999, 2008, 2015],
            "knots_y": [50.0, 37.5, 36.0, 38.5, 20.0, 21.5, 33.5, 30.5, 24.0, 16.5, 16.0],
            "ci_base": 2.0,
            "ci_early": 7.5,
            "early_year": 1903,
            "spread": 23.0,
            "mid_boost": 2.0,
            "recent_boost": 3.8,
            "zero_mass": 0.19,
            "hundred_mass": 0.03,
            "extra": [(1974, 1978, 1.8)],
        },
        {
            "title": "南部区域",
            "n_label": "$n$ = 5,427",
            "n_plot": 4600,
            "alpha": 0.068,
            "knots_x": [1932, 1942, 1951, 1961, 1971, 1978, 1984, 1992, 2002, 2010, 2015],
            "knots_y": [12.0, 23.5, 21.5, 8.5, 11.0, 9.0, 4.0, 10.5, 3.0, 1.0, 0.8],
            "ci_base": 1.8,
            "ci_early": 6.5,
            "early_year": 1932,
            "spread": 14.0,
            "mid_boost": 0.8,
            "recent_boost": 0.35,
            "zero_mass": 0.35,
            "hundred_mass": 0.005,
            "extra": [(1970, 1992, 4.5)],
        },
        {
            "title": "西部区域",
            "n_label": "$n$ = 12,708",
            "n_plot": 7200,
            "alpha": 0.085,
            "knots_x": [1901, 1922, 1940, 1954, 1966, 1977, 1988, 1999, 2006, 2012, 2015],
            "knots_y": [51.0, 42.5, 42.5, 49.5, 44.0, 41.0, 39.0, 53.0, 37.0, 33.5, 35.0],
            "ci_base": 2.3,
            "ci_early": 7.8,
            "early_year": 1901,
            "spread": 25.0,
            "mid_boost": 2.4,
            "recent_boost": 3.4,
            "zero_mass": 0.04,
            "hundred_mass": 0.06,
            "extra": None,
        },
    ]


def _draw_panel_c(fig: plt.Figure, theme: dict, rng: np.random.Generator):
    specs = _build_panel_c_specs()
    # Exact bottom-to-top alignment matched to reference horizontal spines
    bottoms = [0.840, 0.640, 0.439, 0.239, 0.039]
    ax_left = 0.662
    ax_width = 0.320
    ax_height = 0.132

    line_color = theme["line_color"]
    dot_color = theme["dot_color"]
    band_color = theme["band_color"]
    band_alpha = theme["band_alpha"]
    ci_color = theme["ci_color"]

    for sp, by in zip(specs, bottoms):
        ax = fig.add_axes([ax_left, by, ax_width, ax_height])
        ax.set_facecolor("#FFFFFF")

        # Pink shaded historical intervention windows (1955–1969, 2000–2015)
        ax.axvspan(1955.0, 1969.0, color=band_color, alpha=band_alpha, lw=0, zorder=0)
        ax.axvspan(2000.0, 2015.0, color=band_color, alpha=band_alpha, lw=0, zorder=0)

        # Translucent observation cloud
        px, py = _synth_region_points(
            sp["knots_x"],
            sp["knots_y"],
            sp["n_plot"],
            sp["spread"],
            sp["early_year"],
            sp["recent_boost"],
            sp["mid_boost"],
            sp["zero_mass"],
            sp["hundred_mass"],
            rng,
            extra_clusters=sp["extra"],
        )
        ax.scatter(
            px,
            py,
            s=8.5,
            c=dot_color,
            alpha=sp["alpha"],
            edgecolors="none",
            rasterized=True,
            zorder=1,
        )

        # Smooth trend line & gray uncertainty ribbon
        xs, ys = _make_smooth_curve(sp["knots_x"], sp["knots_y"], 240)
        t_norm = np.clip((xs - xs[0]) / max(1.0, 1955.0 - xs[0]), 0.0, 1.0)
        ci = sp["ci_base"] + sp["ci_early"] * ((1.0 - t_norm) ** 2.6)
        # Slightly wider CI around sparse gaps
        if sp["title"] == "中部区域":
            ci += 3.5 * np.exp(-0.5 * ((xs - 1998) / 8.0) ** 2)
        if sp["title"] == "南部区域":
            ci = np.where(xs > 2000, np.minimum(ci, 1.4), ci)
        lo = np.clip(ys - ci, 0.0, 100.0)
        hi = np.clip(ys + ci, 0.0, 100.0)

        ax.fill_between(xs, lo, hi, color=ci_color, alpha=0.38, lw=0, zorder=3)
        ax.plot(xs, ys, color=line_color, lw=2.0, solid_capstyle="round", zorder=4)

        # Sample count annotation
        ax.text(
            0.032,
            0.90,
            sp["n_label"],
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=8.6,
            color="#1F1F1F",
            path_effects=[pe.withStroke(linewidth=1.5, foreground="#FFFFFF")],
            zorder=5,
        )

        ax.set_title(sp["title"], fontsize=9.6, color="#1A1A1A", pad=5.0)
        ax.set_xlim(1894, 2017)
        ax.set_ylim(-1.5, 102.5)
        ax.set_xticks([1900, 1950, 2000])
        ax.set_xticklabels(["1900", "1950", "2000"], fontsize=8.4, color="#222222")
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=8.4, color="#222222")
        ax.set_xlabel("年份", fontsize=8.9, color="#1A1A1A", labelpad=2.5)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["left"].set_color("#2A2A2A")
        ax.spines["bottom"].set_linewidth(0.75)
        ax.spines["bottom"].set_color("#2A2A2A")
        ax.tick_params(axis="both", length=3.0, width=0.7, color="#2A2A2A", pad=3.0)

    # Shared vertical axis label centered across all 5 subplots
    mid_y = 0.5 * (bottoms[-1] + bottoms[0] + ax_height)
    fig.text(
        0.598,
        mid_y,
        "典型分区（2–10 级）目标状态占比 (%)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=9.6,
        color="#1A1A1A",
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _resolve_theme()
    world = load_world_lonlat()

    # Exact aspect ratio matched to reference 1666x2109 (AR=0.790)
    fig = plt.figure(figsize=(8.0, 10.12), facecolor="#FFFFFF")

    # Panel a: Sample counts map
    ax_a = fig.add_axes([-0.008, 0.506, 0.585, 0.486])
    norm_a = _draw_africa_map(ax_a, world, "count", theme["map_cmap"], np.random.default_rng(202501))
    _draw_colorbar(
        fig,
        [0.065, 0.578, 0.031, 0.124],
        theme["map_cmap"],
        norm_a,
        "样本量",
        [1, 10, 100, 1000],
        ["1", "10", "100", "1,000"],
    )

    # Panel b: State proportion map
    ax_b = fig.add_axes([-0.008, 0.012, 0.585, 0.486])
    norm_b = _draw_africa_map(ax_b, world, "prev", theme["map_cmap"], np.random.default_rng(202501))
    _draw_colorbar(
        fig,
        [0.065, 0.086, 0.031, 0.116],
        theme["map_cmap"],
        norm_b,
        "状态占比 (%)",
        [0, 20, 40, 60, 80],
        ["0", "20", "40", "60", "80"],
    )

    # Panel c: 5 stacked regional time series
    _draw_panel_c(fig, theme, np.random.default_rng(202502))

    # Bold lowercase Nature panel labels (a, b, c)
    fig.text(0.008, 0.985, "a", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.008, 0.495, "b", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.588, 0.985, "c", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(
        out_png,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.04,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
