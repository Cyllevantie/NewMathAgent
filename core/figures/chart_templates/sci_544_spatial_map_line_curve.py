# -*- coding: utf-8 -*-
"""d00544: 欧亚冰川演化地图与谱系发育树复合面板 (1:1 纯代码独立复刻).

完全独立运行，内联 Natural Earth 110m 世界国界多边形数据。
支持环境变量换色钩子: NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP。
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
import matplotlib.path as mpath
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.collections import LineCollection
from matplotlib.gridspec import GridSpec
import numpy as np
from scipy.interpolate import make_interp_spline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# --- 内联 Natural Earth 110m 世界矢量数据 (ISO-3, 0.2° 量化) ---
_WORLD_B85 = 'c-n1!*|Ob6uI#^@XELII8c5zZ$(CicWZA93K6Xcc$&LH(msOY&TngLUdsvH$tN{fi5{du&KfnCz!~guB|NQ4FW!ulP-Cyham+UKTeE&1Qmj7=5Ij{Ry=Xw7;e<OdFcNG01ujl)<`*~gKqVk%u)&Kr?`=4+ByqO<J$Nl@h(Ru&1Z0iNb{KbA>^_bV;t<Ep&JG;RB|Mm0zo918E|L51SzE*t;`&;I}LtZ|=<@rIht*4`P5A&7wh5gIAp(;-~|FquF=Qzj{u2G@&lU&J0s>q$o5B(mt`>DUa`E@?^-tH^a(;sC%{juJ%Q;i#x8<@9w=_AOe5^bbIKW}WTf9n08{jS-x=<C;w-`~w!`035(bqj;;VQXFQ;2!+0k9lot%(^`5As1?M?AGM1k1X>S*Zg~z_q99~)#lK?R=s$)vA*wSKL7n>*L=x2zjPT|d6GH%=QjUBGLTIludP4a7dh6i?vEVn_jLci%*ndHWuM=^E;ZNY`UqO9g64R%^^WzVdW&`ahSn!EdGlV^RWG?7Z8~SwuDe!dzhB+fyVf%ddHngOIWf&{WS>(tmuH)oy>#T|Io6HH8t!sWcFC?IvB&3CUFyv?C$9;dzg!=+K3sQXw{5}p{d$BJmm0b==I?siK11%@Ca|p$xOAp;W5%<sTO7Jjb)K6%-};W%sNGjSWi6a*qN~p6y8c>ab1=Gp$hqc8KeVhLnvR8TR2#^(^oIPk$-bQ*C=<JGWR3oaM?7@pR=M};Hl^ufvpj{4pnN^e$gCZ(?8-7+r%Yzi>D>?eDj(R_iaF;H&ZjtKiP@yE&e>WBy#CtPQoMgtVSdObRqkPpT3Oe+Hk;ca6I<8%vqusGxGty<;?^CktNgpH&7sSKo@>Y+GwfaQFFLf{zOQbp_2b1Jx*fG$*42u>UJ>qVKBs@P9*S`6bO7Z(*D#QbP8c2eQ9nbUyx8_B%LvEU{^PIy?L68V-z%5q3a)FL7I^R`FRAzGS4WdQRMb+@daTpW8JRP?{<?Cxhl%Wr(bGkz?S9jG$+)-B(amxk^3ZZ79I{VXUU%QYdHNg|8|eAa>jme1|Cg>k{g|~QWQgqshQ7MpV|T2V&^oV3j6rcjL1eeWa$3nG%LnSRCpCw<5Dqcjw9Ngw!_$^8JhtA|npv7_XWmcmw-vca-ma@uHs-l(i@vC@M?7qTbeWfRHm{fPalgJFW?rl8J>K9nZsr8^@GY9HA-~D)eh`_pBDDd#96WXqu35iqO;#~EvYPs`kGu{i)`7nd%gVz~65Y3IJt+(n$@Z7eQ$wVOd0C$>_t4$>Svyh|>;2h7K9$V*VY9P(Ad-y*%hug5J9C?#Q~I6G+@)4<-CeiwCplf^VXFHX-Hh#eJykhC)z45{Ag^A}G}Ob|Pjgq)+v_?eybjVi%DTzbBRb>}s=HZL_eS-F-2Gf(v=XxL)#~eUyKYuJ)_K}>8N;e3SI?RG7n=8bnUQR3W{-Qm4%*hnxpX(n5QP0zv)<Q6tKwQuC$65f){34hYy8R9L$hy4r)eG$>z%hr;-jonNw!2ouYhrA)Q?>Ii0^T_4motG`9iR5S7g_T3D7mJcY6Q6RonZgt#ujRaKTxvWcTBt`7xk=saUm9&Si$yj;6Xk&YT8YU~CRfGc#XxN%H!u{3D*$n(n%uvEKXaxYR*}U}(N+*aFnC6bF0RK9*g0EYDER`(>o&V5z^iA6wVGryhoU;644L%U)35(fp(<&gaXGr;Rr07quhygm#3ptVz;^Jk+B+HnX>J8Wfp1eG`$qQ?6tqw3c&~TbEH>uRCN`WM(!!=+u)n>pKs#p)thR)bL-M8XsAAhpmlnPL{@GGFS7?DMstu4)fC0&Yd!Q?YckfY+Fq+V6(HMTV!^r-!x)G<Se{@S*iwBX2sbKqf5_ilI=2dQuWMfX3dMP{IxpTW)q?=ik!;*c5TbG4!o|1@pi27EVlZ2`G9MjhDVs|#q%NLi`a0|b!L8;E>Q6^WdF;lOgI>F%TzGVA9fP&=Am%}<l#3SZW~T>%hr)x%_UI#d-%go!+ObtH`(Oow^XsCZIeTW<(yChK^~2nVWDM$i>`fj``4J(<6dCZ4m>|*s>U9AP8RcvZo^sIv4JBjx7)=3<*n&|7VgLydGB*>*E&TGj}mq59(p6UU&yt)8C?KCysUU!y+ZQuU*DvVd_D5=HoJZE{Bro0qBe-P;^+lw<hZ*XEwWTu9e^;E&HWm6(~G$yML`DrEyXl@$QN#Pj9?Aqg3Pp+73lS4PZ_U829D^lCTC|=19j;=DDJe`Og7n4WH^Vq`_)6j1U`)L)hv!MZ;b<~(g%aMsDuHrpSydgu<vUGCOT9)7)@3Z!QiSlZNG>c)3}!13o`hr$wMWWDuSeLAJhYZ3rv6m_KL|#C|v^#&A_%1fgdLT(AE~aOV};WWV`+9;d6;N+a_j2OwllcWC#%<UW9><TWnkW&Yf+YX?XVHA3+fjR<{@W5KZq+U5lotjed~)OYYvp3)x*HcLH{MpZbU_-l#Y;j<I;;S|KL3=eOuO;?w2ywzU@sz=>iv?ogGPDcKTTkeJ=wjACF_l@+wiz_e4xG4Y7BA^iy9^i}S>V4O~JVjkzTLJbhgxK43wR9|}EUKv|p!6aw;am{O7FCo9#9(m1uuawXRb~Cjuf7bg6OPDi?%`9KmWyWoTu3`Zz!$K0DM$hbJ$B%M5GfnPGT&feyYV|$PJyMfp#IPGyjC94KH3P}MoBLcT5l<Dzal|tl`oc@X6j@`e@ln^&u8!G7BsgRoB#aEpG3=?E28Ye|Pz3-7kpQ;_01kF@y?g{O2bqQrM^_I<5DAHgs~U^C)v(PJei~RWn3b}ggWOyV5AN0%-&Gbq%P~<bf~W>JMI50&!Lx9frz3n9b)xI?&B(5+tBM?=JKQLAd4u3EmyQN$yxrx<HWWLMM;VsOj$g;Fi4?Xj29yYHwAOpS0~NaL*#fjCheY?3&`|TTQV}2D{4<@7cDqa5MnE2Tu&^z)=HZ37i!AuR<9p$38vt>}(WyfdC+xXJA}5UY5fHdp5j%|(&@JNB^v$8yVeq>wg>#L7-3*<v|C=L)cs9~zDH7RCx_8Y4h{w?a#OZFA?IiNOL}5E@M-|H|=(`0J(51H$E~id#Gi%KOd$Bq}WDnMD@iqf^){8DnK~;5DFURaXM<I9DC6X~Lc+ELUtWY;a!w>T{0`FphX=r(>|Gb@xhHsP4W!>E=LE)+AKFf(EITMl}N?@P*Co<=Y7r0Z^G?ai!Sd%eolByr)#pca37l8V@Tfq*ywa9|_IcD2c<Lv6rV|NSb&T!KJrA69h#Siyj{PFqy9E^EJ%rUemU;Ulx`NPu>puM@Zwg(-Xfm&f$3|}NnUz%yswb$Ga>2VU+KFct_zG(&wx79dCU0WmDU3Mgv!8_iYd*6V;%wzPJKq+4-i(ttx#yzwyTRa6>%yF@!Kr)KxC4(n7Kj@f`akxvQe%DUPNeKT;V1j#gKK%R{XQyarJJEeRl>O<4-mFf=umw~$a{*6;f%m|~#QJwN7c%sbw|4JwXwu`v%<^fe)2`u>A6Lt~51y;GLB89Airqc1We?_yk2wnh1s9z%_QksWr=Pc-ph(8{K;Ro}BwZ{HVfR4YIl_nr0JjI(;Wro0RgwXg5{}Bu+v1n7rl=ir%!Bl(m4vS397a19y3qZDAR?&tsk{K7QQLCXB3kLXyw-&jHqp4H_@edrqxxx8JUUoO;rVtFXjih-4zl*ZSq<#4Ig+K;<ar>A!)Zo&gGuNqji?K#1~SgZx@eY)sQwg1-8Bz4yIYeINQk&Tr)JZeFSs%%pTs70*!A+}^@_Q9s(!9Vhn5nxJwIRCCqtyMIc+suHXU=?EOcD!v&|RT-Y9zRT|OO$=X~|Z9X|ivQ+&g-g6z<xEf~q!57=Lw+2IQ}zcppk4!^o)rXj**u??EsHl$49Pdf)$)6T|QI6U9k+>|Z*-6N>8%llqk=IqUvb=cf{d|rK22t*Ih)3^gw{Ev}Q<e37bP7omUaDE9w<`L_;22VipHVUp4PsDkU)l#Oe2N5Cg{VD@!xiZVpB)HCQtG+NI{I4E{Xi|*>)bBonp6!JMW!h53v8L+SlVHB$iwDvX=b<_CyTv%9(T36!x<Z>x?Ri9Jr~gI*0o!-(gPvR0NKIYM?&(p1A%~rkmmfz%M~4IUIz9R)^<10ocXCL)Wk$nXkBb@f>!-ZL%7R<F9x6d7p^T@HZ@=o%&v2GTv&S$qCID$W7lDlZDmAV7Zc$etYj`f5aqhdXQ=hB4>b1@XT-IX@s(UO5;<m^>j99)SZjrZut{l;=5FvL24)X`GdP2K~pX6?f?b{s)8+%7K!!VCAxM=G3NS3CHyDBK^^fuJ=Pzh*s$hW)>S$Uf;UUA3Hl}F^rCH57QSTaJ>LqwhmIaWGyuAtw4UZlQxT(gm90)MgFJ%HJkfLFKN!)-dnE-5kp3}l_+p5e|2*wyU?j&eUd{!)TwP=c4D47Xv>Zgp-)O~4XCPTI|9ILpp)=}56D=tCMlW;i!FW3K=jR`nm!m_%&V+D!?UlbzZfDYr*rhh2ij5UEw;r7XMQz$WQ$%NA~BF>~ZWSkb!zw{W1FgK-Q%v-mA+AV(_}S@QSaR<K!4^=g^~oK20e7+Qr#+f0m9g?ell$`<p=;A)nbya(3ZA>tf{kToN59l@c~Z~RYo(;wfhu!F843E{&*gBdCpJ2_aVq&Z5fo1-dX5FRMo>2=8JF8*J$6iT-ghMD)F_(ug}|08Rq_HK=~#7lJFbR%ayu%}=G*)T*IfNHX&M)70~$014p$W7qD*hGqj72$#UU)&=h^y?_hFH&SF7SRzq3v&ZC@qug1wEB+C?!4MFI@dRlC|fL%N{A6`n55tb_FUq_$YC#z{0?sru~Wh!0fAqP>7T^7PRgvHYvHk_y%RSP;JriT7M0NxBj=#qc=}8&B&Eb&@GCfAetSK+&5k@#)%_Qy%6Ur-R=)cuK%5?n3o56OlHn9NisSzf$7#XhbDVzt_Ceg3eh<`z27jlNUPxy|vIMLY6yIV%Oi@}FyJ!Bhm?`<ZviWmUu;Z(4*J6`hoONYKM%l8hjCm_@zr`m5OzOIcFW<k;n>Z(bs|%h`G&Y^i|3rAXI<Vr{eOCsTQLzSWkg(7dPtO20YHZU3m?pNY4he?TqcdMrslPgfT}?*S;Vw2_KH7(eF*S&+BQ1gEb_a-W^cXq<vcFAkFiz`Zchn7&aC!0cM0l)0-0NYshk=SjYXw&$H3$uQ7s62!KC(Kg&C%v-Gc0&sUi_cagGPcQO8sDsMa3TrXa?fl&B3!OX^g!Fj!Y766yrHG1Fn?=Nf!84bBPS3JrqM&dvhJl)!nqiX4080!zgghwx>u{(j_BS0WBVi69k@1#iJ)O?n@xNHF%iHwTiqq6^TnU-#@&XK+)O?*#-gSmb-nLjf#9>1odlFPI*L9FMCasgZnHz9X(LTX3+TJwWy7#o?sAWVDU43{o;(^m}0$lqsCC=ErRCHmIm3IM}ueJYnp93g;->f468M7?%NmR>ic<jDCQv<#nX79mtFhxT*KU>Z8+K|buDb;6lbebK*>0oN)5YYm?5!8!+A^;lrcRChx-8CaTI>I+mb@129yb}4RIiQ*)1}+31}oGp$^3f%zByT$DnhN{jfYBhPC>psznoP{|Oyc*4Vio{#b~>r5>)HxH_R$HZX$dr6yz-`n8c035o)gz9<|o=Q2uWd%ovHiX}M#?$AfKK`UT;4&a1&rGw`ZN8|-tz{lhfwL$;I%v3XGV1tA@Z!Os9_FQ`u+FXvJ5$yl&5CS<f-Y=1|mX0hG<G59iwu32Tz-lmZ2}%3aF^e9UxGk{isZ5JkEnm|E2&>4{tXses&by;x5J>nekOZqQvF{O|Uu|Jf6|*MC8^=Z<$ci}*tpqz@&gxFO!rau9*s|?%f{PA*`7pwaZz`em`4m$DSWv5u3<%h(gMrl|QB7~m5{Fj0m|CZ!yPKn|5zXXSiO(TG^`ubW(HfzD%WBz%qS@mTp0%DhCx#(c08%7NdZr4FRV8uQWk)2wg*hl!ouwg%<Bq|plrbV<zA(2%N%gV_539PRlw>^|9%~c;R0YYOqePQmcsP%J=t*<fwu`jd{M1=pat|vx!+V)2T09O%g8Y0ozfsFfWJQyQ&|PC@0Sqy_L5E|lm-$>q(j}oO9rxvUTpQu0=(0eaU2uBhM7<W{-!+8-y3(Z%OG?SWTZ!f(R2=t`s{=AW;=DIKn7XaoDBkmE&8*zv_z#$Zs-|ooL6%o&o#hB`QYm|XY;Uq<q}Z+4J+BG87Yo-CbtQ~+&EhU@$BI|vR%k>rHp>pJ;Nk7BUnPRM?qAgAm`|*t1=*hW4AdU=JI&3wl#WaX#y#`q@l=Vd^8B!0K7EuAD|0ORwS47fi2;myj{te+a++`c{QH-c)SVSS=Ni$&jt|M}2E#uxr3{b=DQLDE`MrrTAa%^wD9?hTiBDev#cGDm>;Di~iNiu^1P^@B*0p2L74j*kt{6@QcGXG96^igWl<rk6S5c3G{h;Y;{Z@vu8q;L@6SVg0DNj2D#T6e<%405d$eYhO)!Qp6#ZRDal{JK^?)6FCoWE}6ZS(y+&E_R1joQCz=M!11JSX=37s);Fz5E)PnK>1BUf<Mtj}^&CtSrF81M5>C!K;;w{JPjNywV^Y@M5fU2k%lxx_gS-Jf5QSe|g$s7jWE9nE_LISRLhnv}ExB<-pP>r!=XnR3mFzrM%^^^6>8NDK+#%bk7Vg6Rlf`#o?(oe`Yy!+oNzz7F01mxY!KK(R<1bYq`x~<S0p8jqUV`_y$=z!ni&0@imWlxx3yymDs%?y@{JMEX7=vvSi14wSlpO<F)C8%iXg$J6;Wc$<k7b?7XQ3mpbK-c(YoI?kR#5v}$d6(OU9F^<5d-Z@<hXTxU%^w`y775_H;XhP_%b{<lxd@&?s|6ud7%yGh8j*6Xh~|MO;j;5q-^EVMUNk!?>{I<m+!TSgJ!!sccDp(zkKjOJlHaCX?Ud2IzQ96TS#QIEiDx-)wyA*4Zsr~$As5G=!u<|i_>Kj2`uk2N!T8OI+k3b-Ia!9XT60f{CG3vp~MA>##pb7DSy{aw;vYp3?@kpdyCi#Cj{ZPjz6>rnpf-Ty9&*w1^_50N1l2Cf}ehgq$rwrJ>BpmeXoYOq8?vrwxU&KiM31=bf(n8^@ZX9Yx&d7_s#-^L1~4PX+I|5rW5Uaj`Yzw41uf)K4fGi~62yrh@{lO|w@lyJB_R3Y%3AWmsm=VCrkcd#+nAJiZXHLC@+Q-dLm0$E%(j4RTZjO8#TQZFH<VWbg$$-qH&6@TOeSvTA0u@Xv*D8m$zQ(N-zQ1CXRXc!*60({Ex47mSd=bMXO1JJKIfCq{n!y~fSIx$`%QsFcDnncwve~Uk1q?fw6!bx$-5`~HOSg|`N=z=hF?<jQ909x4`%Z2_TC0sn_Njt8fJQ(>n=DavfWghBMDr%Kx!2)87%5B47QH&QZA;p9v$`%s-&Ov3VaV|&l+>&#8%(Iqfp_Wa`volPzIlg_fAd4(%9!9i*$*#aK+C7hQMiEm1@PeG0%Rbobgi%}imRKOQ94wv^!;Kf^_~>T#VuGf=hgW|gf!oO6LYxV<8bNGBVL>SZGS3$^rO5f!E7s2?0!c1Ch$IWgE{_XvBr&Y;tmtifs)-@j0of)7{SAw;ZLggUiZ!oCgNjl~Z45^&q0(wN@-0=gA@~v&hrBqxf`&>p0MT>pQHN+$N(cN9emX4bL2VL<ug*+vBDj3Vfll6q6U8rZBov-oJN$QJN6jVMofKiKq-s(jD6qxZpK%UW@T&@(l$0F;*<8Un36e8<)Y)v2CC_cQUWrc!iQB+7_n@I?;;)x=v%BGLJF1nBg4|VgZ5~ZX{_*aM4%f9j@EtG-tlFkjmswv0X~NF$gd@mKD&EQ0uYh8P#vwBEAQ;ic$)!f(qM48)2-EP)lES84vLI`nP&kPV4kS-nu{w72p#MZJe6LUv)s$A)H>b0cMOg9lHN?0mkrfPB&=Q}YY{^z#g2fFZfo>F8mbYM0W<^;gM(Tnmm)Ppd`eTmhQAInjcC>9ZrDZt|t_D@Zc1ogG6fA-khP4>(;l4P#i@8Gz-snQ?>Efp81+q+uu{p_Qcj%=s7>P~524Q!>kQkA2_-=>~H67K2kHVHD|Mo$$B#dPI{8*b!HQnlY2V;rjW);c##An3ikSDk2;);?SY)Z5MdQ2lQ#qF7k69fvJL`lSnH+&z*aZy|->cNI{4u!BUe)=M8j|m#J6R9sA1eB*YUpIO=95En3IukxPelc3q&i-(~9i%|%y^Ov(*!B6tPkPVi*85{r)5@tBip0D#kcYIq*6DxY4?v+V!%Ip$cAgrB@5@8ii(be?V5Q45Jd<B7GS26p^-;%m^vCsnI6IU_zWi`uW^?L=MXy8|6lSc>W};MjjSI8-&WG|qa_(b+nJ;-2xi#Xnh!(Z()1NX3?RNM1!JaDtBs`MU3<e~xT3g)f>hHe^|EP`I{i?CvjNfpCM_=&PjHp+(sL?4N-BTuOLBb->*<-RY(jvFMyr)n9=n#zUyz(04s118kp6Jyi=KA!NJ)R%%=Q}ll<+kc$Lqpv&qdFuA2pM5vY8#M!1FuPJ)y(z<IiD@~v^#|qN5wk2AI3u6;o6eyPs{^MUG<NtAVTVVGQ0EV@uYYJZ7Dh$&L0MW0k5HTagGWFp{6LHdXF7_Am<xJVKyMoydf*N<|V&Y^LGo}Ln1R^3e<8XbT*K4O{jkwNv|0AnnFsMnLRuU4?8j9=j5n##G0ULOi#Uq2Y>x89xxvU8YjrHJa$tJd9Mnvs0VUYqudb@X2GJEf~9LvrTU8@6a8EaA5_cWM?oWQZRBiHph>1l2jY!0by@G1w8IFQ$zf_)%K<CAYmmpwBOWGmNrU!c-s%oD&6fLMs7_}qnbRzj$!LU{tyCCV=6rb0tZ9`t+3069wfNGW$*p#;Z!+f{3u**6nPdO%r|)8vjw49EPWiw>rUs=@oK=qt9_GANAlKTqCex8%^<>#=noQ~sDUJ>NK=B{diK_QBUKMN&n!4&5AZw%k>y6T0&vUyV(kGBY0b;FJI4q~_`&;!2X2NZ3k){tr@{nkOj7Guw1xBE^J`@~6XQjc3A0V8qv|-;dP;f$cVoyaQ5g<4^x3V#Ry<4DvU-`GBR9)c=4}7@>9JO~>YV}%*fj&ib3AW-X8b4+7&?8HIAn=BIKCGnww|~9yf*lfuqzm6XY{ZXFM7t_IfQV$_tFH!Up}NWfbtB@Q>&DN`Yq>eg%`irX&i*PevQ1Br&$2MDm3D3>1kq6W2oY4|V>Bp`iKFZc^(<RG&9fVt7{!bRz_nV_(2S8}g<1#%<zR0QS)p{^okHcF=Zbnd=e<Tw5MX3j83akhn!xqysCU6s0X=x-0btnzx>9K8hlc51TTXBf)AQn|Ge(+{<ofhMlU&>2$DzGrrYJb{=q)dkQUD#D4<l!}rf3ggy&WbT$51m@OcbLyL7^hcGBQG(^}sME%UOfsB~$_r!3asO6ArevK7&<4V+ulI$w>P~;YaxK>Mre%NEhR;H6>rZ$?}@umT<>Re*Qqbq{^tSO}pg#72@T^N3RR?D`+iVV(E&QPXVif8UcIV9`OWL;U)aB<NA=5xNMwOWZhRIs241{AtB%9#x^qHF4!EonUZcF^oeVl?V=|3vjCyTWK}n>XkftNc6448-yVq}$)Q*PZgatEu8|6pLfR<TxrMSjWX~f9&IzV{>UuyqI2rO6l#Ch(tQYpHMkhf%A_?D+7IaEeNcJ?dv_|Xwo0u$8nRIfCRuh6{@py;Rn4*vYHBC5pD{*#G_;l5COCI}1fEjXG^g{0<6o<{;cO0VpLwLJ~4~vozgkpRQX-dI#f0N~OKTyj%qix_>r$Cw^PYSw%SXiAyV-914Q5$FE2NE^S$Y5oAimn-(l|UB_;ld~o>@EjG5pPBSLQYbN1R$wrWQCp<#Vu~l`^Ca&6Jje_ys#idON`<?d#+$(E3YphwO1W^`E@PUqMty%>4FVPQA&<}sFKMUhQDF*QHn&HM^h4#UxCT2rSL&vrTYd5ib4@=C9GH@SOS0rN5p;rQZgXx3w~1;nS(R1Xh=%0x&QD+0)q_Gy1VkF%AvmhpdCuCZ5V71DbJ+)2OyG{Q@<j+3B)duvd!68K$bXm3FFcG=x4Aas#YMww<C%RGN^<;XM07a>6v0k`!3^)oRZRkOzQG~|5;+JvrgBF0m{4*)|T&}JS-K1dvBoDqBy-3aAPXGoG4L*GNA=_TTcE3i951p6;xj978U5Rtr#(DDG~qlPL|3YLw4`QgUcV&tcb8jp(jdCl{EeVsZ`hMefx{TDaY0sO3PVm(khfolP8CxNE?o>J!ShNRYs{Oy*>f(mhC&6a~=RDR3c}GPa6RJB1h~ofl{b`Z8>klu@{EZ$C1kzbcN`|!A}+4WI8-SS-{grvJ+HZvSpJsAzIwXvq>^p5&dq6xT#n)t+B6By8GgJ2fo1I)`Y^C)21Yoy3}_rr6NOBVQB0;1cpmirmF$dwd^=l7~JgT66i@FoZSuBz~j)}g#tOVX6fbO_!A`B4p1C3G}H?}<%D~)j7T3^{1LRrl4H7tLM;Q8W-u8U!bDjT!j4WSVRY!2fagD{M{vjq`2O?1*AahiB)($NYCB)Z>nZ;E?X5sFZAnr+^f_v7_ER270%Yb_?<~=rDpQ`YN6CUTF-ikK&e%D7P{f+lV^Xo{i2v#{Wm29pjfz9ouy`CQXFVRu&mxiI_V|ee(O)6pUn?r7so39!Gt453d4ykkL^_L;CMIL0LV1DYLEWNe4U6WE#Dp~0{rvuq^opBn<Fv+I41NV`w<Gfy0pM%G2ttJe4mc?Fj2jTq*M~GoqJE+t%?mM=vjXpfO$>l`iAgNRTw$xL?rO-AAPuFaP8G};_BL9t>;Zn37l5Y#RmIuf17$Pyevfs?{w2dd7R|n;g9+*2<>_QDR=jxOW0B&Y{s#Qi?DSsBhxdga;yB%?cMm>P^GI%wEW9z}9KIcv+sv}!5t$80@)E$z0s5fF<V=m>{!1w2avX*QF2X-hn;{qHGWq+KI`}=BpMX?`BS2BjB7pACvUR)P3I8au{NS&+A<(t9Lh%n@zsRn;wq*$jh5a>LNi-2~98R|u$L50f>|7U04yyuBpWc3s&l@k)0Met0lOV}54?nNNnJ4{YJgCeA1U~%f6HTe4k$9McYI4VkrbvlU)*f0<_QgzcaqXK5^H`MQRa~$L<D{wrlNH(%*fq3{?vJnkE5mgg?S2I5!C^g@yS9Yn``_LIa6GcI4`tE_qMp3*V~o~(efz%VtIf}6FN*T=KYKJ+H;}@Xu?70-jJni^4ozr%Qp%kv&@ysX(-vK_EYe_9T5TS>+{Silg3mVEP=i^$ha{yqc|@5+ccO&JbcoYYRg!B&2nf<(D01l8XS3ZFV_jPojcX5pv0^6$>|a431iYkeFD=va%CGKFU45j=57Bv;|62*Y-*vy=hvl%4MbtQZNUpm8c*oHHNwBC6d&r@1+F}za%N4ZEgfubGjT$iFs%v>U?PYfja5Fy7Mj8c!9+TmmpZM=L-{cc#_pRne9vEB*>xn%2U-FhI7~9K(IGWfDf(xzB`S9i6CjLdk*wLi*-I|XK7;6B@-btN4-!)t|YhGEA{mY@IobwY+S<G6gDOIHN?tcGmZCF0Wf}*jvASgMR3Pq4!3v|BlsJXoO@HrDwo*a#qd2NsMM}3{oAIY;R%l4GS;VgcdmFlxFpRZu^o5B0@`<lbE&Y0lZYB~gFrSCbtnd1z%siHvL+7%yvUD?D=x2Ygg$di_{9iXd_;dCuisIBZzSxG%&zX^cY?>PLRN5Q!J(oX2s?sz4XEKg)Odk01WNCgyafx#LjL^~D>R;W7ID<<GVwRAUMWsh7gc}_f%Hr|wkRQINMYLc_K@*bk*E`}bJfYxa%bp9=|^6Aa;Ec<QT50IK|Cbz8duXWLtebip4L{=eOtaS>&&mj?10JIq)Kf$JG&%kGAuj@69lI9HVb?3hchTqGir{qqo4pWSXiyM?nVWyEhGeBsMdM<&asH?9QII(Nj9MMNOE4EafIHma5L;4A3>I5ZBboEM{7K+E!{gz?Wl|6e#l#|d6Bwf1~-;q)C+{R$HBshX(<A0V-%RE6kYmK97P0dVig+1JS)oPnyuf=q>LGht#-nH0D5P}4_6AC+f-%pSTZwhc6klLwMt#M`XoR$>%mMbNEosSY!&2)EQ(Iw#!D6LE{?VR{UiPY1P^eWVuS|}y@C9-LOn2H&B4S$-hfg0UdY%vJ!V@=&h@j}K-|4q&M6c@Sj#lTd=gF(e+BwZnQ7)R$f>DbWfwR)a(6BIk5C0dEP?ZeuUtM}I}M2^O^)yiZjPK54&t`v?J|MQ75Vk0TQ_n=NR3x}Ow7mMCieJXgBXDZ$Y8OR3lU)YWcq97D4bsg^?0+>`6dn!hr=-_ZPKcF6RNvdJpOp17}?&TW^6TF?bzuD3;pO3pFP=I>KX1aS~5ZG!y9lC~OLXATy4w<Ar*0$*5n?yYcq|X5i1bTDMxL4y&b&!VbNp}?CM7Yj@&CINNtwb6h6SOUuCn10~Q1yy{mUKkN`(YfWZlSF5yayEf4-0Jwn(ox_4P*-xZK~cCmRGgf1|%cF^3I?SH<QRfYC^UCBGKn;uc_5|v?)B0aK&2#jq`#<P@t||03In&q*_g`Ldt>sSZW*eaF$%pds(t$O0*To{}mS!Lm0N21S&%Q*s9Fj;s({D)wv5UbXV<cE5S$i=9RID33L16T`eQ`_M61zGrX$TRuiIGuxUp3qK6h?x?bh;AFFn3Hv67edDL|=)CrjXVFkelXrWn0M-DKn12Mb;%Wi1O;g2`#Y+GtW#}QI23B`@(uq`R9*C=AtZ+gh1bV#$+z~8MOh$qg-UA8N<xKtf)Y-dUslr4<6M&ef-BmhkwTC82Y-%X;agD#4TF*K-k=hT9yDsa&ul=Wi#6=MIg4!T;W(#c`mC5n$>Bu*8t5lZ|scJX2$3l#T#x~F_<QtJTTDUgeDj2_*Z9&*lgqr^I;C$0d^#(E?o@(a48L?v$sq6idS;HstO1-R(}MlnEl&8y2@g!x~xI`1t(=df<b%`6#j5m!r)_(+Jm`HueQ-dWf)DA1>NBWzhv9_a+zmEPio@c2(<RvGD}Ku<ruU+Df+4Q2}X{IqboS`#teToM%O0m=)V1)2$&pXMbK=!afGGcldl9*JMj&;`gteTi=$MHzm!K`ED78SFrcdcszOdmvAWqMb%{bj5mrg|KLSX-<lreV)A<K<|dP0xnWRagg@X+Z4%1&EzT6({0WzP=Y@kv{Cpj;FG{R6Y%T>WHmV0SJeYjYh9B1YH6jeqq4)YiY{bPym1Pn9xmG+BkTNaS3QIv>h`W}sbg#;y|kN2OOoybz%BsX35#uO7<cwhXP9YhV=33XK%S30TF*<>#4wvXf8G6k4f0lU?C+E%DL_;UwpsCf4gqz|TLHM6Wcj_^$~X1%R0p`ID#4pCvJ<AEzZ%LZ)l^6pDG^VV9UJn5cY28FaH?RG;)ZD>uBQ13hf74qL^PAj=7f%OWif{e2FM1#td>cwN_D~NGgNaa`t?<X(e{vxJhqSljWeF?%{9dS7{6Ut6d{LCGGn)AGm*m%lsE!4l|AhYtU5uSRu2J2h-4lCb~NXDEpf6mb?&1LEq8a`qRcmr@U9ER1r7D&TH-e!<q7+}&IfI&)nzwV0g|u{m|C6(rl@*4ex#yRl3HO-0%Woa77CXwpoLs6d_c1<<QREPRSiB}xGSKK0)${|PmJrBa~(EBcF&6Bol=Jq-hR*yoKUF7=>ViiaE-ZZo>XoC5D+S(c=c9sZ33;6`a=X9i0;8T3Y_f_Qzogh#Mf-7U0+ZcgmbflOgE~bsJ~+=EI|gIle`o?WUQ+8I;;VTcq!?yp7my0-Y7_a-(4fPeR_h{KPd46A&=|<a?oB0YU81DvZbz;Wg~>K6Q!nv)M_}#tF~Pdpffb&#vuNXRxs!zBPWWHW5iiqpg<<x7lhaA7GU#Ysei~pNm5*i^mUCZd2THpB|(2_DHQC*UNdWw5`O_H92NV-fZ)XHPx1SAH@bW{rHNnLjYG%!lA1l6rsjhJ$srMfwA`9nJ-g6R^V2yv78P$M)V;{bSE<D)HgH*Kh;Q;_^?u25ZjWLhPz*0m-8stjhorQ{P*GKrwm#)gozD9e=K=8nLq#t%?Tbn4>YxW=)$~Z_NRL>k<1#<1diCo!nX`KoX76=(R<T`L%NjAwv(4;Kcu_+z6nJ0R`FCs74l-fq8u<=}_Rv}O@fE}7kRC^3dwrHS6B2224MfW|&t@yr5${3c5oG8J5`46EV6=BXq*_cP$Ih!MYtel!y9*&2{v_x4lqhA&HsHWU77j*Xzat>&_Gi&a+c?=Ix8QJkQkWgv#qYoTB&%?i)D7?RQlbo~MrWU5T|;Tgcb5Y+qV!q4Oz@$N8H7pW=3-q<Xah!5xg90n5_}pYWNVrb>(whdoGF=$zN~FAdp1Kb04eOBvg{KBz&<zwTi5{}0V1fmso<lOi0m9?EZc1^9h+;k()Jrx&!~)FSLN-h3fjE=Skr7o5z5YCGH%Ucz8*p79?hveRH*SBWJ1xjBJsW<g%J6EBjAVTAYS-#qM-Xpc)De-mzMKPxJn9gfszhZar7k@hLmJO)`$K2<xe38Y%6%e4z84{Dfxj$73d|N1&~s`M9sA)Jt>DoyHfAtO9}G@5>^aT4M*MycZ}r_KmGbn`Os`t8T(6%Hso<(F1#SosNmgKGwRLJ$UQ_Cts><6;-l63?>*_aqL_}<V=kw5u9)6lb^zxL0Rz{yAR$)c7|~Pu^s_)%+mzod&^nXQo$N?~>L7AKD+M@Y5&og|ud|*+u_cavU5RXpnx-wWS~;Cvxo3H9yq@s7f|`<hBnB8txx*U2`}&8fOWby-+j#&>m$6D9T12*uladVDU5qExS=gnJvl(HaL;&M*!zP2LaE>>Lihhce`tQXoqr7j*{f|dk1;3~=E9#{hcj!qN1<JarG|ME7tr_ZNAF2-4=bt`_nDzu9O4KFgSwhiT@4g5*AgM`OR_t6*O_T>0D>GdN^PEjB+v(yJ9&gD0U$2<AaAAQCLFYMBAvvyjAuM$R^TJRuGhe$-tG;oTNi%hhH4OjAFr0JVOUY#_Ks;du9(M01VNfeQn)-$6MaPnr7{I+7uL(&Y4eB%0x51LxhUDW#<yzuzbUI7e?xuKpEA-Bjei^4m?0cHAo^>on&ftdV&hV3`YCl4aZI`_JQRlst7H!Qk-x!!01%!Yi*;%~8T?TcvxnKNq0;b4=+}+Rt0m?v0$RelgbYuo=oUauX#c+CiP{aZZa8k}58LVB8zzTG9hQoFbP&AHo-aG<quCN+7swZ-y-Y;0yriD=fkZqxV<=HI#Xw&FqKU8Z_)=Sb&u95V0YE=!nHH$6X!B;mli*U50Tv>tJk|_v3>g5RuFXZ3t&U3)*QO{LkcAm7TIw{!0mq2te9I0om1p3$kJb9*|J`hgI;-5QZoIV783W^+#ke%YqHHbmQzHOW!p}N&nU&jx8GWEFNRGz;-3cVV7M>X{n=Vv{i!+?;da<<BgfH-ztj-n!nyMr$Jq9@ZJ@gF?L$fLUu)YvMJLKRUDGWc@VJ}x++-40H50uYGm+qyb7>0GbLG4U}M>ebt^U7nk1&JxXb#nMyT{ZX{IYR(s&0=g7MA(#3P)e}r6##$iJfB59X=sUM%V4Tu|gGFQsziurJN6@h9%1<2%P_#(i_=afSSx4gh6J&i4Z{GM!7w!C{W;Pw6VMALqK&!#PwT!fQS_cx!I)EeVvo35P(^V`(`Uj@kQ-+2%!*4D+IT)?JBAr}#Nc5=mt(lxyp#dO!z+MdruSsHmK-pbLQnR1-p-t9JV>*D~BkekOth+yb_0dO7j-*7;5<R`y9SxIWb6xTFYz4x=@q!k4!TEJE#|VyoM<+ghLcRNzby)~zgA9QOQ_35*W{B2(!;4x#ei2O42r#FnrHL%lo+X+ZI>}n(0GG3c#MnKAfu>EN)?S^j);9zQtC2ao=l>dJb_tv8MzYEQRO=$^#cTGQr_u!eTBd50*~JbP_1=QRY;Ak3;`zfjrQ~n36_o{i-GZv)!SRL74mD=%L;@v<JIv~cM$~$?2b2KxCTQ*YT4PaxY0J530Ox{ShNH5&b64F#$O?)TQPY5u8{!U7##T25NhN2%l+^=qqe~)1?5kp%DF~3PrD3kCSd7B&t$d%97d827o`3%QQTX&5AN|qX2(-b2o?~U?{;VLq1&DEzNNmbyoWM72E)u^mQB}gw05nX#hc8MPUS0CYFpBE!J1ODFQOoAF``!EX1e48FS-n%HQuK{qINUGn&TxSC4p47zof*!jP*g`eh_ocxQVCYEZEE*YFe;(=ao=|3Xe#d1SZbi7bZ9GHlM|&)I8a4@A|>r;PwUgF5p-|A`A3S#X4<7((S?a&PvizOjKY-3NzB!;7CyqkVT-Cl_5hsIXHq9(SHq2FmC^*wuZH4IfilZcx0chpRn;<MZ>B@*UQGt*fVGN#WCa<xJxPl|mfiYgI8BvN8Ok!wzkU*v*`~e}&=Acvp8J7r<5r*_m^TpUDQ2crd9>bn&sJj;1TlH${^a|aj6^0k=1Se_#Q_zi<l7c9%w>z(n+X&2>%Nmik9zhZL%(@-P}WoOa&W_bBK5Z9+^wEM&<rZ0nS^?4ss9@2CI&?2IG?+GrxsvEVbZ$A+Xx&`x!qi@tfFG~dK^Ay0h{$gL1x3wa3&Ww=^k0A?&NQOe-$gcx-b&RMn&*UL23px;YGt7ie0O_3<DN4Xl>ED{XT0!qNuw-%))44+}>rqyBe8M+PpX|)Om)lqL%fwEi>Gd8qcuDQ0}_8ak2cuTcP9iV{$i;bddyoyqx>%pW>@rD;?2dk3V#-_V$oMFNlj0W-={UUn<a|sWtlqt_Fpq+$$?m7~u<o`0JV2_|{u|K(P|X!QlzFZZ%R0ym8d^g`gozBzA5}>GB;kq93^IPqq9yN*_HV+WM1*P;mA$J>ds>S3hDA(1xo2AyZJ2s#Jk?Bzxc`rqCxR)9s0H9{_WebSn5(4HERD;X--Q<$7?G>XS=Vk}Pk{DX1Wvhv>O6S>B2MGo3v96QFb>L#cdqr(c<!K)S3Cf%KGTN5?efcNjDJ9J0j!`eUuuV;=0+i0Gu_)1_GS(pIMfn-w9lVZ|?1Uk+JFulm$FFLnWjCOxRx3TrNV@~-~Hu#9Q7gw!$pUY-eiPqYl^U*C1f*JwIV`cYj)_1UUrnjBeU7UPctBq|fi0+DXbrA3m>QaSx~l$A*5NkdhNUPY955Mv9{Tp$0yxm+($jc<2`c(<Y=>*jU3N&>H*#7=i!oBQu~%IYrL)n)!rc#{%|fuZiLp_D%I1^QD~@7bav>FZYPEfaa*0-Zk?QfW10GlmP1?u2?sl6mTC;ok^R=r#;fZ@Xh()dp8z-aT2mZg};R$~s)Bd02&}Uvc9#cNgHy0?vAbfxGsNdg%U}t5ZZ!LYod_JB|Jz<^*lV%LegOs;RV}vQRPSa-asjMXr|W&?IoD2Lq9yL^s%46v5h0e}6V*t4Uz7GSv=Y*Q*#}NkYkTnLqMnpbreRdMX<<iLW5R_uCtZ8A*6FDcwDinACU{?mBQqx$xC!UXJMz`hq`b-_w57ly=y^oZB}`|KvT~Rj43p&^$QQxT+gb<29KSOgG|t^W0q5w={ie!!lgMtlz!=TMntVs_{%+X<7dDeGzfKB}R?PSz@S5uFj2)n0?C{a8RG8#_`zbMb?nAn1ml~hog~0Dqsl{#;JC-D~JEnTX`_<R%S@WQi|H<{90ehg&#l<<^)_14uFcy<?5p|Bp8qmEu<LYDC-TQM}hXhu3j3a!Dx?onWKoZ2I@gc-;qE}?$MDC$k^wa?r*<JfPZbRXsh!c)w1nX4;&gf69P_2*!0*?yd`vT7zj`NFdiYk*A;bSSm)KNj|Sl053SFZ!DxQUAaWM!N^P8WLYrs7;&gTv`1P;lyUpCnsL1tyDAMth4;fau1c_EoDxsZE54#_rrdP6LrC}L#K=%sph=HLWE})H}bw@46b^or)--i<B$Ul=GT_TIC0W=T+B@ClS)G~&u5QAPeo@2S__lvf~=nwJrY(V!KdB0GMm-^ceYvIm5Dim28M*T#<jyRWRv`1|~d6M*BMg7--^6_Vhi+Cm3Qn#V<AXe^KS}JrqiW43wrseCG#b%jRKea&nZm2Y(M0jKDYC(^dZT##xL_dnpl8o7-?_Lgw{N?4TIK4->24lT5u<1n+Lb|prxb4}MJqf0Bs@)>wM4;HQ>qq_mRW2+giY19S<GrP(h`GbyOB`6SwcfXHziY>{bL%adwPi8$;+y*CuO@;j{ZJ~h`?B^i<wPpy*4!03fj2)eBED=Jb}EB5(<KUBig)xNq*oNjVTyfV1)aK`a%@|YDoK{sEy3>s+gVfV*Oml$UDTB{eENU?AF7d=a{'


def load_world_lonlat() -> dict[str, list[np.ndarray]]:
    """解码内联世界国界多边形 (lon, lat)."""
    raw = zlib.decompress(base64.b85decode(_WORLD_B85))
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


def _is_recolor_mode() -> tuple[bool, bool]:
    pal_on = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_on = bool(os.environ.get("NMA_FIG_CMAP", "").strip())
    return pal_on, cmap_on


def _get_colors():
    pal_on, cmap_on = _is_recolor_mode()
    if pal_on:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal = pal + pal
        ocean = "#EDF1F5"
        land = _blend_hex(pal[3], "#FFFFFF", 0.50)
        ice65 = _blend_hex(pal[1], "#FFFFFF", 0.35)
        ice50 = _blend_hex(pal[2], "#FFFFFF", 0.45)
        ice23 = _blend_hex(pal[4], "#FFFFFF", 0.72)
        coast = pal[1]
        river = _blend_hex(pal[1], "#000000", 0.15)
        tree_red = pal[0]
        blue_clade = pal[1]
        orange_clade = pal[2]
        c_range_gray = _blend_hex(pal[5], "#FFFFFF", 0.38)
    else:
        ocean = "#EBEBEB"
        land = "#90EE90"
        ice65 = "#C9E0EB"
        ice50 = "#BFC6C4"
        ice23 = "#F4F6F6"
        coast = "#1E3BF0"
        river = "#2342EC"
        tree_red = "#F02116"
        blue_clade = "#1600FF"
        orange_clade = "#FBA600"
        c_range_gray = "#AEB2B2"

    if cmap_on:
        age_cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
    else:
        age_cmap = LinearSegmentedColormap.from_list(
            "age_gray", ["#FFFFFF", "#CCCCCC", "#777777", "#2A2A2A", "#050505"]
        )

    return dict(
        ocean=ocean,
        land=land,
        ice65=ice65,
        ice50=ice50,
        ice23=ice23,
        coast=coast,
        river=river,
        tree_red=tree_red,
        blue_clade=blue_clade,
        orange_clade=orange_clade,
        c_range_gray=c_range_gray,
        age_cmap=age_cmap,
        recolor=pal_on or cmap_on,
    )


def _blend_hex(c1: str, c2: str, t: float) -> str:
    h1 = c1.lstrip("#")
    h2 = c2.lstrip("#")
    if len(h1) == 3:
        h1 = "".join(ch * 2 for ch in h1)
    if len(h2) == 3:
        h2 = "".join(ch * 2 for ch in h2)
    r1, g1, b1 = int(h1[0:2], 16), int(h1[2:4], 16), int(h1[4:6], 16)
    r2, g2, b2 = int(h2[0:2], 16), int(h2[2:4], 16), int(h2[4:6], 16)
    r = int(round(r1 * (1 - t) + r2 * t))
    g = int(round(g1 * (1 - t) + g2 * t))
    b = int(round(b1 * (1 - t) + b2 * t))
    return f"#{r:02X}{g:02X}{b:02X}"


def _smooth_closed_poly(pts: np.ndarray, n_samples: int = 160) -> np.ndarray:
    """用周期 B 样条平滑闭合多边形."""
    arr = np.asarray(pts, dtype=np.float64)
    if np.allclose(arr[0], arr[-1]):
        arr = arr[:-1]
    closed = np.vstack([arr, arr[0]])
    t = np.linspace(0, 1, len(closed))
    t_new = np.linspace(0, 1, n_samples, endpoint=False)
    spl = make_interp_spline(t, closed, k=3, bc_type="periodic")
    out = spl(t_new)
    return np.vstack([out, out[0]])


def _smooth_open_curve(pts: np.ndarray, n_samples: int = 120) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    d = np.sqrt(np.sum(np.diff(arr, axis=0) ** 2, axis=1))
    s = np.concatenate([[0.0], np.cumsum(d)])
    s /= s[-1]
    s_new = np.linspace(0, 1, n_samples)
    k = min(3, len(arr) - 1)
    spl = make_interp_spline(s, arr, k=k)
    return spl(s_new)


def _draw_world_polygons(
    ax: plt.Axes,
    world: dict[str, list[np.ndarray]],
    xlim: tuple[float, float],
    ylim: tuple[float, float],
    facecolor: str,
    edgecolor: str,
    lw: float = 0.65,
    zorder: float = 2,
    wrap_shift: float = 0.0,
) -> list[mpath.Path]:
    """绘制裁剪到视图范围内的世界多边形，并返回 matplotlib Path 列表供后续裁剪."""
    xmin, xmax = xlim
    ymin, ymax = ylim
    paths: list[mpath.Path] = []
    for polys in world.values():
        for coords in polys:
            c = coords.copy()
            if wrap_shift != 0.0:
                c[:, 0] += wrap_shift
            if (
                c[:, 0].max() < xmin - 5
                or c[:, 0].min() > xmax + 5
                or c[:, 1].max() < ymin - 5
                or c[:, 1].min() > ymax + 5
            ):
                continue
            patch = mpatches.Polygon(
                c,
                closed=True,
                facecolor=facecolor,
                edgecolor=edgecolor,
                linewidth=lw,
                zorder=zorder,
                joinstyle="round",
            )
            ax.add_patch(patch)
            paths.append(patch.get_path())
    return paths


def _compound_path(paths: list[mpath.Path]) -> mpath.Path:
    verts = []
    codes = []
    for p in paths:
        if len(p.vertices) < 3:
            continue
        verts.append(p.vertices)
        c = np.full(len(p.vertices), mpath.Path.LINETO, dtype=np.uint8)
        c[0] = mpath.Path.MOVETO
        c[-1] = mpath.Path.CLOSEPOLY
        codes.append(c)
    return mpath.Path(np.vstack(verts), np.concatenate(codes))


def _plot_rivers(ax: plt.Axes, rivers: list[np.ndarray], color: str, lw: float = 0.65, zorder: float = 2.6):
    for rv in rivers:
        if len(rv) >= 3:
            pts = _smooth_open_curve(rv, 60)
        else:
            pts = rv
        ax.plot(pts[:, 0], pts[:, 1], color=color, lw=lw, alpha=0.88, zorder=zorder, solid_capstyle="round")


def _eurasia_rivers() -> list[np.ndarray]:
    return [
        # Rhine / Elbe / Danube
        np.array([[7.5, 47.5], [7.8, 49.5], [6.5, 51.3], [4.5, 51.9]]),
        np.array([[14.5, 50.0], [13.5, 51.2], [11.8, 52.2], [9.5, 53.6]]),
        np.array([[9.0, 48.0], [13.5, 48.5], [17.5, 48.0], [19.5, 46.2], [22.5, 44.5], [27.5, 44.8], [29.5, 45.2]]),
        # Dnieper / Don / Volga
        np.array([[33.0, 55.2], [30.8, 53.0], [30.5, 50.5], [33.5, 48.8], [34.8, 47.5], [32.3, 46.6]]),
        np.array([[38.0, 53.5], [39.5, 51.2], [41.5, 49.5], [43.2, 48.2], [39.3, 47.2]]),
        np.array([[33.0, 57.2], [38.0, 57.8], [44.0, 56.3], [48.5, 55.8], [49.0, 52.5], [45.0, 49.0], [47.8, 46.2]]),
        np.array([[56.5, 60.5], [56.0, 58.0], [52.5, 55.8], [49.0, 55.5]]),
        # Pechora
        np.array([[59.0, 62.0], [57.0, 65.0], [52.8, 66.2], [53.8, 68.2]]),
        # Ob - Irtysh
        np.array([[86.0, 51.5], [83.5, 54.0], [78.0, 58.0], [72.5, 60.8], [67.0, 61.5], [65.5, 65.5], [69.0, 66.8]]),
        np.array([[85.0, 48.5], [79.0, 51.5], [74.5, 54.5], [70.0, 58.0], [68.8, 61.0]]),
        # Yenisey - Angara
        np.array([[94.0, 51.5], [91.5, 54.5], [93.0, 58.0], [90.2, 62.0], [87.5, 66.5], [84.5, 69.5], [81.0, 71.5]]),
        np.array([[104.5, 52.2], [101.8, 56.0], [99.0, 58.5], [93.2, 58.2]]),
        np.array([[104.0, 59.0], [100.0, 61.8], [94.0, 61.5], [90.2, 61.7]]),
        np.array([[107.0, 63.0], [101.0, 64.5], [94.0, 65.2], [88.0, 65.8]]),
        # Khatanga / Olenyok
        np.array([[98.0, 69.5], [102.5, 71.8], [107.0, 73.2]]),
        np.array([[112.0, 68.5], [118.0, 70.2], [122.0, 72.5]]),
        # Lena - Aldan - Vilyuy
        np.array([[108.0, 54.5], [112.0, 59.5], [120.0, 60.5], [129.8, 62.0], [126.5, 66.0], [123.5, 70.2], [127.0, 72.8]]),
        np.array([[128.0, 57.5], [133.5, 60.2], [134.5, 62.8], [129.6, 63.3]]),
        np.array([[109.0, 63.2], [116.5, 63.5], [123.5, 64.2], [126.5, 64.5]]),
        # Yana / Indigirka / Kolyma
        np.array([[133.5, 66.5], [135.5, 69.5], [136.5, 71.4]]),
        np.array([[143.0, 63.8], [146.5, 67.5], [148.5, 70.8]]),
        np.array([[151.0, 62.5], [154.0, 65.8], [159.0, 68.0], [161.2, 69.5]]),
        # Amur
        np.array([[119.0, 52.8], [125.0, 53.5], [128.0, 50.0], [132.5, 48.0], [136.5, 49.0], [140.5, 53.0]]),
        # Baikal
        np.array([[104.2, 51.6], [106.5, 52.8], [108.8, 54.5], [109.5, 55.6]]),
    ]


def _africa_rivers() -> list[np.ndarray]:
    return [
        # Nile
        np.array([[32.5, 1.5], [31.5, 5.0], [31.6, 10.5], [32.5, 15.6], [33.8, 19.0], [31.8, 22.0], [32.8, 25.5], [31.2, 30.1]]),
        np.array([[37.4, 11.8], [35.5, 11.2], [33.6, 13.8], [32.5, 15.6]]),
        # Congo
        np.array([[27.0, -10.5], [26.0, -4.5], [25.2, 0.5], [22.0, 2.0], [18.5, 0.5], [15.5, -4.0], [12.3, -6.0]]),
        np.array([[24.5, 3.0], [20.5, 4.2], [18.5, 2.5], [17.7, -0.5]]),
        # Niger
        np.array([[-10.0, 10.5], [-6.5, 13.5], [-3.0, 16.5], [1.5, 14.5], [4.5, 11.0], [6.8, 7.8], [6.2, 4.8]]),
        # Benue
        np.array([[13.5, 9.2], [10.5, 8.8], [6.8, 7.8]]),
        # Zambezi
        np.array([[22.8, -12.0], [23.5, -15.5], [25.8, -17.9], [28.8, -16.8], [33.0, -16.0], [36.2, -18.8]]),
        # Limpopo & Orange
        np.array([[25.5, -24.5], [29.0, -22.3], [32.2, -23.0], [33.6, -25.1]]),
        np.array([[28.5, -29.5], [25.5, -29.2], [22.0, -28.6], [19.0, -28.8], [16.5, -28.6]]),
        # Tigris / Euphrates
        np.array([[39.0, 38.0], [38.8, 35.5], [42.5, 33.5], [45.5, 31.5], [48.2, 30.0]]),
        np.array([[42.5, 37.5], [43.8, 35.2], [44.5, 33.3], [46.5, 31.4], [48.2, 30.0]]),
    ]


def _draw_panel_a(ax: plt.Axes, fig: plt.Figure, world: dict[str, list[np.ndarray]], col: dict):
    xlim = (-11.0, 178.0)
    ylim = (45.0, 82.8)
    ax.set_facecolor(col["ocean"])
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("auto")

    # 绘制欧亚大陆陆地
    _draw_world_polygons(ax, world, xlim, ylim, facecolor=col["land"], edgecolor=col["coast"], lw=0.48, zorder=2.0)
    _plot_rivers(ax, _eurasia_rivers(), color=col["river"], lw=0.52, zorder=2.4)

    # 冰川覆盖范围 (65 千年前 -> 23 千年前 -> 50 千年前)
    ice65_pts = np.array([
        [10.0, 80.5], [22.0, 81.8], [38.0, 81.4], [58.0, 80.5], [75.0, 79.4],
        [93.0, 78.2], [104.5, 76.2], [102.5, 74.2], [90.0, 72.8], [76.0, 71.5],
        [63.0, 70.0], [52.0, 68.2], [43.0, 65.5], [36.0, 62.0], [29.5, 58.2],
        [22.0, 55.4], [14.5, 54.6], [8.5, 56.2], [2.5, 58.2], [-1.5, 60.5],
        [-2.8, 63.8], [0.5, 67.5], [3.0, 71.5], [5.8, 76.2],
    ])
    ice65 = _smooth_closed_poly(ice65_pts, 200)
    ax.add_patch(mpatches.Polygon(
        ice65, closed=True, facecolor=col["ice65"], edgecolor="#6F90A2",
        lw=0.68, alpha=0.72, zorder=3.0, joinstyle="round"
    ))

    # 23 千年前 (LGM) - 北欧、不列颠及巴伦支海陆棚 (紧凑贴合海岸)
    ice23_main = _smooth_closed_poly(np.array([
        [12.0, 80.4], [25.0, 81.1], [40.0, 80.5], [55.0, 79.5], [64.0, 77.2],
        [60.5, 73.2], [52.0, 70.8], [43.0, 69.0], [35.5, 66.0], [30.5, 61.5],
        [25.5, 57.2], [19.5, 54.8], [13.0, 54.5], [7.5, 55.6], [3.0, 57.2],
        [0.0, 59.5], [-0.8, 62.8], [2.5, 66.0], [5.2, 70.2], [7.2, 75.0],
    ]), 200)
    ax.add_patch(mpatches.Polygon(
        ice23_main, closed=True, facecolor=col["ice23"], edgecolor="#2B2B2B",
        lw=0.72, alpha=0.45, zorder=3.2, joinstyle="round"
    ))

    # 23 千年前 - 不列颠群岛独立冰盖
    ice23_uk = _smooth_closed_poly(np.array([
        [-7.5, 52.8], [-2.5, 53.0], [-0.8, 55.6], [-2.2, 58.6], [-6.8, 58.5], [-8.8, 55.4]
    ]), 100)
    ax.add_patch(mpatches.Polygon(
        ice23_uk, closed=True, facecolor=col["ice23"], edgecolor="#2B2B2B",
        lw=0.65, alpha=0.44, zorder=3.2
    ))

    # 50 千年前 - 斯堪的纳维亚高纬穹顶及新地岛小帽
    ice50_scand = _smooth_closed_poly(np.array([
        [15.8, 62.6], [20.2, 63.2], [24.5, 66.0], [26.2, 68.5], [22.2, 69.4],
        [17.5, 67.4], [14.0, 64.6]
    ]), 120)
    ax.add_patch(mpatches.Polygon(
        ice50_scand, closed=True, facecolor=col["ice50"], edgecolor="#2B2B2B",
        lw=0.76, alpha=0.72, zorder=3.5
    ))

    ice50_nz = _smooth_closed_poly(np.array([
        [53.5, 71.5], [56.5, 73.2], [61.5, 75.8], [66.5, 76.8], [64.0, 74.8],
        [58.5, 72.6], [55.0, 70.8]
    ]), 100)
    ax.add_patch(mpatches.Polygon(
        ice50_nz, closed=True, facecolor=col["ice50"], edgecolor="#2B2B2B",
        lw=0.66, alpha=0.64, zorder=3.5
    ))

    # 冰盖上方细轮廓重描海岸线以保持地理可辨识度
    for code in ("NOR", "SWE", "FIN", "GBR", "IRL", "DNK", "EST", "LVA", "LTU", "RUS"):
        for coords in world.get(code, []):
            if coords[:, 1].max() < 54:
                continue
            ax.plot(coords[:, 0], coords[:, 1], color=col["coast"], lw=0.40, alpha=0.45, zorder=3.6)

    # 三条虚线演化扩散路径
    paths_arrow = [
        # 52 千年前
        (
            np.array([
                [150.0, 61.5], [139.0, 67.5], [122.0, 70.2], [104.0, 69.4],
                [85.0, 66.8], [62.0, 64.5], [38.0, 63.8], [22.0, 63.2], [8.5, 59.8]
            ]),
            "52 千年前", (84.0, 68.3), 18,
        ),
        # 64 千年前
        (
            np.array([
                [146.5, 58.2], [135.0, 64.8], [118.0, 67.5], [98.0, 66.6],
                [78.0, 64.2], [54.0, 62.9], [33.0, 63.6], [19.0, 61.6], [7.0, 58.0]
            ]),
            "64 千年前", (84.0, 64.6), 12,
        ),
        # 20 千年前
        (
            np.array([
                [137.5, 52.0], [124.0, 58.2], [105.0, 62.4], [82.0, 63.2],
                [56.0, 62.4], [32.0, 63.4], [18.0, 60.4], [10.0, 56.2]
            ]),
            "20 千年前", (84.0, 60.8), 6,
        ),
    ]
    for pts, label, (lx, ly), rot in paths_arrow:
        sm = _smooth_open_curve(pts, 140)
        ax.plot(sm[:, 0], sm[:, 1], color="#111111", lw=1.65, linestyle=(0, (6.0, 3.8)), zorder=4.2)
        # 箭头尖端 (指向西侧)
        p_tip = sm[-1]
        p_prev = sm[-6]
        ax.annotate(
            "",
            xy=tuple(p_tip),
            xytext=tuple(p_prev),
            arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=8.5),
            zorder=4.3,
        )
        ax.text(
            lx, ly, label,
            fontsize=9.2, fontweight="bold", color="#111111",
            ha="center", va="center", rotation=rot,
            zorder=4.6,
            bbox=dict(boxstyle="round,pad=0.12", facecolor=col["land"], edgecolor="none", alpha=0.72),
        )

    # 采样点数据 (lon, lat, age_kya, coverage, published)
    samples = [
        (10.5, 47.4, 48.0, 4.5, False),     # 欧洲
        (114.5, 51.0, 28.0, 15.5, False),   # 中东亚
        (141.0, 73.6, 52.0, 5.2, False),    # 新西伯利亚群岛
        (133.5, 68.7, 62.0, 5.8, False),    # 雅库特 1
        (141.0, 70.1, 35.0, 6.2, False),    # 雅库特 2
        (145.0, 69.8, 38.0, 5.2, False),    # 雅库特 3
        (146.2, 68.8, 42.0, 5.8, False),    # 雅库特 4
        (146.0, 68.1, 50.0, 5.4, False),    # 雅库特 5
        (151.8, 70.2, 146.0, 7.6, False),   # 西伯利亚古老点 (深黑)
        (165.0, 68.6, 52.0, 5.5, True),     # 楚科奇菱形 (已发表)
    ]
    norm = Normalize(vmin=0.0, vmax=150.0)
    for lon, lat, age, cov, pub in samples:
        marker = "D" if pub else "o"
        ms = 32.0 + cov * 13.5
        ax.scatter(
            [lon], [lat],
            s=ms, marker=marker,
            facecolor=col["age_cmap"](norm(age)),
            edgecolor="#111111", linewidths=1.8,
            zorder=5.2,
        )

    # 区域地理标注 (中文化, 粗斜体)
    geo_labels = [
        (17.5, 50.0, "欧洲", 10.4),
        (114.5, 48.0, "中东亚", 10.2),
        (115.5, 75.6, "新西伯利亚\n群岛", 9.2),
        (152.0, 65.5, "西伯利亚", 10.2),
    ]
    for gx, gy, txt, fs in geo_labels:
        ax.text(
            gx, gy, txt,
            fontsize=fs, fontweight="bold", fontstyle="italic",
            color="#111111", ha="center", va="center", zorder=5.0,
            linespacing=1.18,
        )

    # 左上角图例: 冰川范围 (左移避免贴近西侧冰缘)
    ax.text(-9.2, 75.9, "冰川范围", fontsize=10.2, fontweight="bold", color="#111111", ha="left", va="bottom", zorder=6.0)
    leg_ice = [
        (col["ice65"], "65 千年前", 72.3),
        (col["ice50"], "50 千年前", 67.5),
        (col["ice23"], "23 千年前", 62.7),
    ]
    for fc, lbl, y0 in leg_ice:
        rect = mpatches.Rectangle(
            (-9.2, y0), 8.2, 2.9,
            facecolor=fc, edgecolor="#222222", linewidth=1.05, zorder=6.0,
        )
        ax.add_patch(rect)
        ax.text(
            0.3, y0 + 1.45, lbl, fontsize=8.8, color="#111111", ha="left", va="center", zorder=6.0,
            bbox=dict(boxstyle="round,pad=0.08", facecolor=col["ocean"], edgecolor="none", alpha=0.72),
        )

    # 右上角复合图例背景留白板 (无框, 避开新西伯利亚群岛标注与下方海岸线)
    ax.add_patch(mpatches.Rectangle(
        (127.8, 71.4), 49.6, 11.2,
        facecolor=col["ocean"], edgecolor="none", alpha=0.90, zorder=5.6,
    ))

    # 图例 1: 是否已发表
    ax.text(135.8, 80.7, "已发表记录?", fontsize=9.0, fontweight="bold", color="#111111", ha="center", va="center", zorder=6.0)
    ax.scatter([132.4], [77.6], s=76, marker="o", facecolor="#FFFFFF", edgecolor="#111111", lw=1.75, zorder=6.0)
    ax.text(136.0, 77.6, "否", fontsize=8.9, color="#111111", ha="left", va="center", zorder=6.0)
    ax.scatter([132.4], [74.6], s=66, marker="D", facecolor="#FFFFFF", edgecolor="#111111", lw=1.75, zorder=6.0)
    ax.text(136.0, 74.6, "是", fontsize=8.9, color="#111111", ha="left", va="center", zorder=6.0)

    # 图例 2: 覆盖度
    ax.text(151.2, 80.7, "覆盖度", fontsize=9.0, fontweight="bold", color="#111111", ha="center", va="center", zorder=6.0)
    for y_c, val, sz in [(78.0, "5", 50), (75.5, "10", 96), (73.0, "15", 150)]:
        ax.scatter([148.8], [y_c], s=sz, marker="o", facecolor="#FFFFFF", edgecolor="#111111", lw=1.75, zorder=6.0)
        ax.text(152.6, y_c, val, fontsize=8.9, color="#111111", ha="left", va="center", zorder=6.0)

    # 图例 3: 年代色标 (千年前) - 拉开标题与顶部刻度 150 的垂直间距
    ax.text(166.6, 80.7, "年代 (千年前)", fontsize=9.0, fontweight="bold", color="#111111", ha="center", va="center", zorder=6.0)
    cax = fig.add_axes([0.902, 0.842, 0.019, 0.088])
    grad = np.linspace(0, 1, 256).reshape(-1, 1)
    cax.imshow(grad, aspect="auto", cmap=col["age_cmap"], origin="lower", extent=[0, 1, 0, 150])
    cax.set_xticks([])
    cax.yaxis.tick_right()
    cax.set_yticks([0, 50, 100, 150])
    cax.set_yticklabels(["0", "50", "100", "150"], fontsize=8.5, color="#111111")
    cax.tick_params(axis="y", length=2.5, pad=3, width=0.8)
    for sp in cax.spines.values():
        sp.set_visible(False)

    # 坐标刻度与网格
    ax.set_xticks([0, 50, 100, 150])
    ax.set_xticklabels(["0°", "50°E", "100°E", "150°E"], fontsize=9.0, color="#222222")
    ax.set_yticks([45, 50, 55, 60, 65, 70, 75, 80])
    ax.set_yticklabels(["45°N", "50°N", "55°N", "60°N", "65°N", "70°N", "75°N", "80°N"], fontsize=8.8, color="#222222")
    ax.tick_params(axis="both", length=3.5, width=0.8, color="#333333", pad=3)
    ax.grid(True, linestyle="-", linewidth=0.45, color="#FFFFFF", alpha=0.55, zorder=1.5)

    for sp_name, sp in ax.spines.items():
        sp.set_visible(True)
        sp.set_color("#888888")
        sp.set_linewidth(0.6)

    # 右下角北美阿拉斯加插图
    iax = ax.inset_axes([0.788, 0.012, 0.208, 0.452])
    iax.set_facecolor(col["ocean"])
    ixlim = (-170.0, -121.0)
    iylim = (52.5, 72.0)
    iax.set_xlim(*ixlim)
    iax.set_ylim(*iylim)
    ak_paths = _draw_world_polygons(iax, world, ixlim, iylim, facecolor=col["land"], edgecolor=col["coast"], lw=0.52, zorder=2.0)
    ak_clip = mpatches.PathPatch(_compound_path(ak_paths), transform=iax.transData, visible=False)
    iax.add_patch(ak_clip)

    # 育空-科迪勒拉冰川示意 (严格裁剪至插图视窗与北美陆地交集，防止溢出边框)
    ak_ice65 = _smooth_closed_poly(np.array([
        [-161.0, 55.2], [-152.5, 59.8], [-144.0, 61.8], [-134.0, 62.2],
        [-125.0, 59.8], [-121.0, 56.0], [-121.0, 52.5], [-138.0, 52.5], [-152.0, 56.0]
    ]), 100)
    ak_ice65[:, 0] = np.clip(ak_ice65[:, 0], ixlim[0], ixlim[1])
    ak_ice65[:, 1] = np.clip(ak_ice65[:, 1], iylim[0], iylim[1])
    p65 = mpatches.Polygon(ak_ice65, closed=True, facecolor=col["ice65"], edgecolor="#6F90A2", lw=0.55, alpha=0.72, zorder=3.0)
    p65.set_clip_path(ak_clip)
    iax.add_patch(p65)

    ak_ice23 = _smooth_closed_poly(np.array([
        [-152.0, 59.0], [-144.0, 61.0], [-136.0, 60.2], [-128.0, 56.0],
        [-122.0, 52.5], [-136.0, 52.5], [-146.0, 56.8]
    ]), 100)
    ak_ice23[:, 0] = np.clip(ak_ice23[:, 0], ixlim[0], ixlim[1])
    ak_ice23[:, 1] = np.clip(ak_ice23[:, 1], iylim[0], iylim[1])
    p23 = mpatches.Polygon(ak_ice23, closed=True, facecolor=col["ice23"], edgecolor="#2B2B2B", lw=0.58, alpha=0.52, zorder=3.2)
    p23.set_clip_path(ak_clip)
    iax.add_patch(p23)

    # 细描边恢复阿拉斯加峡湾海岸线
    for code in ("USA", "CAN"):
        for coords in world.get(code, []):
            if coords[:, 0].max() < ixlim[0] - 5 or coords[:, 0].min() > ixlim[1] + 5 or coords[:, 1].min() > iylim[1] + 5:
                continue
            iax.plot(coords[:, 0], coords[:, 1], color=col["coast"], lw=0.45, alpha=0.65, zorder=3.6)

    # 育空采样菱形
    iax.scatter([-139.2], [63.3], s=50, marker="D", facecolor=col["age_cmap"](norm(35.0)), edgecolor="#111111", lw=1.45, zorder=5.0)
    iax.text(-134.5, 69.6, "北美", fontsize=9.8, fontweight="bold", fontstyle="italic", color="#111111", ha="center", va="center", zorder=6.0)
    iax.set_xticks([])
    iax.set_yticks([])
    for sp in iax.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(1.5)


def _draw_panel_b(ax: plt.Axes, col: dict):
    """复刻 DensiTree 后验演化树云及三大支系渐变/描边底框."""
    rng = np.random.default_rng(20260544)
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.02)
    ax.axis("off")

    # 三个簇群的叶子水平位置
    tips_a = np.linspace(0.025, 0.355, 12)
    tips_b = np.linspace(0.415, 0.722, 16)
    tips_c = np.linspace(0.775, 0.968, 6)

    y_base = 0.068
    segs = []

    n_trees = 180
    for i in range(n_trees):
        # 顶部根结点呈现微微向右下方倾斜的锋利红脊
        rx_left = rng.normal(0.140, 0.015)
        ry_left = rng.uniform(0.985, 0.996)
        rx_right = rng.normal(0.350, 0.020)
        ry_right = rng.uniform(0.965, 0.976)

        # Clade A (古系支系) - 丝滑宽散平台 + 左侧强主干斜升至根部
        t0 = tips_a[0] + rng.normal(0, 0.004)
        t1 = tips_a[1] + rng.normal(0, 0.004)
        segs.append([(t0, y_base), (t0 + 0.048, 0.34), (rx_left, ry_left)])
        segs.append([(t1, y_base), (t1 + 0.045, 0.34), (rx_left + 0.012, ry_left - 0.002)])

        # 内部两层分叉，横向摊开成薄纱三角云
        a_plat_y = rng.uniform(0.31, 0.37)
        a_nodes = []
        for k in range(3):
            sl = tips_a[2 + k * 3 : 5 + k * 3]
            if len(sl) == 0:
                continue
            cx = rng.uniform(sl[0], sl[-1])
            cy = rng.uniform(0.10, 0.16)
            for tx in sl:
                jx = tx + rng.normal(0, 0.005)
                segs.append([(jx, y_base), (cx, cy)])
            px = rng.uniform(0.10, 0.27)
            segs.append([(cx, cy), (px, a_plat_y)])
            a_nodes.append((px, a_plat_y))
        for px, py in a_nodes:
            segs.append([(px, py), (rx_left + rng.uniform(0.0, 0.04), ry_left - rng.uniform(0.0, 0.006))])

        # Clade B (南区支系) - 多级宽平分叉，避免聚成过深实心红柱
        b_plat_y = rng.uniform(0.31, 0.38)
        bc_y = rng.uniform(0.63, 0.68)
        bc_x = rng.uniform(0.55, 0.78)
        b_subs = []
        for k in range(4):
            sl = tips_b[k * 4 : (k + 1) * 4]
            cx = rng.uniform(sl[0] - 0.01, sl[-1] + 0.01)
            cy = rng.uniform(0.09, 0.15)
            for tx in sl:
                jx = tx + rng.normal(0, 0.006)
                segs.append([(jx, y_base), (cx, cy)])
            px = rng.uniform(0.45, 0.68)
            segs.append([(cx, cy), (px, b_plat_y)])
            b_subs.append((px, b_plat_y))
        for px, py in b_subs:
            segs.append([(px, py), (bc_x + rng.normal(0, 0.045), bc_y)])
        segs.append([(bc_x, bc_y), (rx_right, ry_right)])

        # 少量 B-A 交叉拓扑丝线增加真实感
        if i % 6 == 0:
            segs.append([(b_subs[0][0], b_subs[0][1]), (rng.uniform(0.14, 0.25), a_plat_y)])

        # Clade C (北区支系) - 三组清晰纤细 V 形配对支，斜向右中汇入平台
        c_pair_xs = []
        for p in range(3):
            x1 = tips_c[2 * p] + rng.normal(0, 0.0025)
            x2 = tips_c[2 * p + 1] + rng.normal(0, 0.0025)
            px = 0.5 * (x1 + x2) + rng.normal(0, 0.004)
            py = rng.uniform(0.165, 0.215) if p != 1 else rng.uniform(0.185, 0.235)
            segs.append([(x1, y_base), (px, py)])
            segs.append([(x2, y_base), (px, py)])
            c_pair_xs.append((px, py))

        segs.append([c_pair_xs[0], (bc_x + rng.uniform(-0.02, 0.04), bc_y)])
        segs.append([c_pair_xs[1], (bc_x + rng.uniform(0.0, 0.05), bc_y)])
        segs.append([c_pair_xs[2], (bc_x + rng.uniform(0.01, 0.06), bc_y)])

    lc = LineCollection(segs, colors=col["tree_red"], linewidths=0.58, alpha=0.028, zorder=2.0)
    ax.add_collection(lc)

    # 强调主共识骨架线 (细且清透，复刻原图清晰边缘)
    cons_segs = [
        # A 强主干 + 顶部锐利横脊
        [(tips_a[0], y_base), (0.078, 0.35), (0.140, 0.992)],
        [(tips_a[1], y_base), (0.095, 0.35), (0.155, 0.990)],
        [(0.140, 0.992), (0.350, 0.970)],
        [(0.350, 0.970), (0.68, 0.655)],
        # C 三组鲜明红色倒 V 支
        [(tips_c[0], y_base), (0.793, 0.178), (tips_c[1], y_base)],
        [(tips_c[2], y_base), (0.870, 0.188), (tips_c[3], y_base)],
        [(tips_c[4], y_base), (0.948, 0.182), (tips_c[5], y_base)],
    ]
    for path in cons_segs:
        arr = np.asarray(path)
        ax.plot(arr[:, 0], arr[:, 1], color=col["tree_red"], lw=1.45, alpha=0.68, zorder=3.0)

    # 底部三个分组标注框
    box_y = 0.008
    box_h = 0.052

    # 1. 古系支系 (横向渐变填充 + 黑框)
    grad_a = np.linspace(0.76, 0.04, 256).reshape(1, -1)
    ax.imshow(
        grad_a,
        cmap=col["age_cmap"],
        vmin=0.0, vmax=1.0,
        extent=[0.015, 0.375, box_y, box_y + box_h],
        aspect="auto",
        zorder=4.0,
    )
    ax.add_patch(mpatches.Rectangle(
        (0.015, box_y), 0.360, box_h,
        facecolor="none", edgecolor="#111111", linewidth=2.1, zorder=5.0,
    ))
    ax.text(0.195, box_y + box_h * 0.5, "古系支系", fontsize=11.0, fontweight="bold", color="#111111", ha="center", va="center", zorder=6.0)

    # 2. 南区支系 (白底 + 蓝色粗框)
    ax.add_patch(mpatches.Rectangle(
        (0.405, box_y), 0.335, box_h,
        facecolor="#FFFFFF", edgecolor=col["blue_clade"], linewidth=2.6, zorder=4.0,
    ))
    ax.text(0.5725, box_y + box_h * 0.5, "南区支系", fontsize=11.0, fontweight="bold", color="#111111", ha="center", va="center", zorder=6.0)

    # 3. 北区支系 (白底 + 橙色粗框)
    ax.add_patch(mpatches.Rectangle(
        (0.770, box_y), 0.215, box_h,
        facecolor="#FFFFFF", edgecolor=col["orange_clade"], linewidth=2.6, zorder=4.0,
    ))
    ax.text(0.8775, box_y + box_h * 0.5, "北区支系", fontsize=11.0, fontweight="bold", color="#111111", ha="center", va="center", zorder=6.0)


def _draw_panel_c(ax: plt.Axes, world: dict[str, list[np.ndarray]], col: dict):
    """复刻非洲-西南亚-南亚历史分布灰色阴影与两类时期采样点."""
    xlim = (-19.0, 76.0)
    ylim = (-36.0, 39.0)
    ax.set_facecolor(col["ocean"])
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("auto")

    # 绘制底层绿色陆地，收集路径用作历史范围裁剪掩膜
    land_paths = _draw_world_polygons(ax, world, xlim, ylim, facecolor=col["land"], edgecolor=col["coast"], lw=0.48, zorder=2.0)
    clip_land = _compound_path(land_paths)
    clip_patch = mpatches.PathPatch(clip_land, transform=ax.transData, visible=False)
    ax.add_patch(clip_patch)

    # 历史灰色分布区 (精确裁剪至陆地边界内，不会溢出到海洋)
    range_polys = [
        # 撒哈拉以南大片核心分布区
        np.array([
            [-17.5, 16.5], [-12.0, 18.0], [-4.0, 16.8], [3.5, 19.5], [14.0, 18.5],
            [24.0, 17.5], [32.0, 17.5], [39.5, 15.0], [43.5, 12.0], [50.0, 10.5],
            [47.0, 3.0], [42.0, -3.5], [40.5, -11.5], [37.5, -18.5], [34.5, -24.5],
            [31.0, -30.5], [26.0, -34.0], [18.2, -34.8], [15.0, -25.0], [12.0, -16.0],
            [11.8, -6.5], [12.8, -1.5], [16.8, 3.5], [12.5, 6.5], [4.5, 6.8],
            [-4.0, 8.2], [-10.5, 10.2], [-15.5, 12.8]
        ]),
        # 北非地中海沿岸带
        np.array([
            [-10.5, 30.0], [-6.5, 35.8], [2.5, 37.2], [11.5, 36.8], [16.0, 32.5],
            [22.5, 32.5], [26.5, 31.2], [22.0, 29.5], [11.0, 31.5], [0.0, 31.8], [-7.5, 29.0]
        ]),
        # 西南亚 - 阿拉伯半岛 - 伊朗 - 印度西北走廊
        np.array([
            [34.5, 31.5], [36.0, 37.5], [44.0, 37.5], [53.5, 35.0], [64.0, 31.0],
            [74.5, 28.5], [76.0, 20.0], [69.0, 20.2], [62.0, 24.5], [57.5, 21.0],
            [50.0, 14.0], [42.5, 13.5], [37.5, 23.0]
        ]),
    ]
    for poly_pts in range_polys:
        sm = _smooth_closed_poly(poly_pts, 120)
        rp = mpatches.Polygon(
            sm, closed=True, facecolor=col["c_range_gray"], edgecolor="none", alpha=0.95, zorder=2.3
        )
        rp.set_clip_path(clip_patch)
        ax.add_patch(rp)

    # 在灰色范围上保留少量绿色内陆洼地/绿洲斑块以贴近原图细节
    green_pockets = [
        np.array([[15.5, 4.0], [22.5, 4.2], [25.5, 0.5], [23.8, -5.0], [18.0, -5.2], [14.5, -1.5]]),
        np.array([[-7.5, 16.0], [0.5, 16.2], [1.5, 13.5], [-4.5, 12.8], [-8.5, 14.2]]),
        np.array([[37.0, -1.0], [41.0, -1.5], [41.8, -5.5], [38.2, -5.8]]),
        np.array([[27.5, -15.5], [32.5, -15.8], [32.0, -19.5], [27.0, -19.0]]),
        np.array([[19.5, -24.5], [23.5, -24.0], [23.0, -28.0], [18.8, -27.5]]),
    ]
    for gp in green_pockets:
        sm = _smooth_closed_poly(gp, 70)
        patch = mpatches.Polygon(sm, closed=True, facecolor=col["land"], edgecolor="none", alpha=0.68, zorder=2.45)
        patch.set_clip_path(clip_patch)
        ax.add_patch(patch)

    # 重描蓝色国界/海岸线与主要河流
    for polys in world.values():
        for coords in polys:
            if (
                coords[:, 0].max() < xlim[0] - 2
                or coords[:, 0].min() > xlim[1] + 2
                or coords[:, 1].max() < ylim[0] - 2
                or coords[:, 1].min() > ylim[1] + 2
            ):
                continue
            ax.plot(coords[:, 0], coords[:, 1], color=col["coast"], lw=0.45, alpha=0.72, zorder=2.7)
    _plot_rivers(ax, _africa_rivers(), color=col["river"], lw=0.58, zorder=2.8)

    # 采样点 (历史=方形, 近期=三角形; 北区支系=橙色, 南区支系=蓝色)
    orange_hist = [(-5.8, 34.0), (-3.1, 34.4), (-16.8, 15.2), (-15.5, 15.3), (36.8, 34.2), (40.2, 33.4), (43.8, 32.1)]
    orange_mod = [(70.8, 21.1)]
    blue_hist = [(26.2, 7.6), (9.6, -1.6), (18.6, -34.0), (22.9, -31.7)]
    blue_mod = [(27.8, -5.0), (29.4, -5.5), (22.0, -26.4)]

    for lon, lat in orange_hist:
        ax.scatter([lon], [lat], s=145, marker="s", facecolor="#FFFFFF", edgecolor=col["orange_clade"], linewidths=2.5, zorder=5.0)
    for lon, lat in orange_mod:
        ax.scatter([lon], [lat], s=195, marker="^", facecolor="#FFFFFF", edgecolor=col["orange_clade"], linewidths=2.5, zorder=5.2)
    for lon, lat in blue_hist:
        ax.scatter([lon], [lat], s=145, marker="s", facecolor="#FFFFFF", edgecolor=col["blue_clade"], linewidths=2.5, zorder=5.0)
    for lon, lat in blue_mod:
        ax.scatter([lon], [lat], s=195, marker="^", facecolor="#FFFFFF", edgecolor=col["blue_clade"], linewidths=2.5, zorder=5.2)

    # 区域标注 (中文化, 避开采样点)
    c_labels = [
        (5.5, 29.0, "北非"),
        (-10.5, 11.2, "西非"),
        (33.5, 1.5, "中非"),
        (36.8, -8.5, "东非"),
        (20.5, -20.5, "南非"),
        (51.5, 31.8, "西南亚"),
        (69.5, 14.5, "南亚"),
    ]
    for gx, gy, txt in c_labels:
        ax.text(
            gx, gy, txt,
            fontsize=10.2, fontweight="bold", fontstyle="italic",
            color="#111111", ha="center", va="center", zorder=6.0,
        )

    # 右下角图例: 历史观测 / 近期观测
    ax.text(64.0, -28.0, "历史观测", fontsize=10.2, fontweight="bold", color="#111111", ha="right", va="center", zorder=6.0)
    ax.scatter([68.0], [-28.0], s=140, marker="s", facecolor="#FFFFFF", edgecolor="#111111", linewidths=2.4, zorder=6.0)

    ax.text(64.0, -32.8, "近期观测", fontsize=10.2, fontweight="bold", color="#111111", ha="right", va="center", zorder=6.0)
    ax.scatter([68.0], [-32.8], s=180, marker="^", facecolor="#FFFFFF", edgecolor="#111111", linewidths=2.4, zorder=6.0)

    # 淡白色底网格
    ax.set_xticks([-10, 10, 30, 50, 70])
    ax.set_yticks([-30, -15, 0, 15, 30])
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.tick_params(axis="both", length=0)
    ax.grid(True, linestyle="-", linewidth=0.45, color="#FFFFFF", alpha=0.55, zorder=1.5)
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#888888")
        sp.set_linewidth(0.6)


def build_figure(out_png: Path):
    col = _get_colors()
    world = load_world_lonlat()

    # 参考图 2244x1979 (AR = 1.134)
    fig = plt.figure(figsize=(11.34, 10.0), facecolor="#FFFFFF")

    # 精确面板布局 (预留顶部/左侧纬度标签与 A/B/C 间距)
    ax_a = fig.add_axes([0.044, 0.480, 0.946, 0.506])
    ax_b = fig.add_axes([0.006, 0.008, 0.482, 0.440])
    ax_c = fig.add_axes([0.508, 0.008, 0.482, 0.440])

    _draw_panel_a(ax_a, fig, world, col)
    _draw_panel_b(ax_b, col)
    _draw_panel_c(ax_c, world, col)

    # 面板编号 A / B / C
    fig.text(0.006, 0.986, "A", fontsize=22, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.006, 0.454, "B", fontsize=22, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.514, 0.454, "C", fontsize=22, fontweight="bold", color="#111111", ha="left", va="top")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.05)
    plt.close(fig)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out)
