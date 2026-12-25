# -*- coding: utf-8 -*-
"""1:1 standalone Nature-style composite figure replication (d00364).

Layout:
  a: Continental choropleth map with sub-national polygons & bivariate 60-deg fan legend
  b: Forest/caterpillar plot of response shift (%) vs mean baseline temperature (°C)
  c: Forest/caterpillar plot of response shift (%) vs elevation (m)
  d: Four-region historical time series (1901-2014) comparing counterfactual vs observed
"""
import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch, Polygon, Wedge
from matplotlib.path import Path as MplPath
from matplotlib.ticker import StrMethodFormatter
import numpy as np
from scipy.spatial import Voronoi

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Inlined Natural Earth 110m world polygons (standalone, zero external GIS deps)
_WORLD_B85 = 'c-n1!*|Ob6uI#^@XELII8c5zZ$(CicWZA93K6Xcc$&LH(msOY&TngLUdsvH$tN{fi5{du&KfnCz!~guB|NQ4FW!ulP-Cyham+UKTeE&1Qmj7=5Ij{Ry=Xw7;e<OdFcNG01ujl)<`*~gKqVk%u)&Kr?`=4+ByqO<J$Nl@h(Ru&1Z0iNb{KbA>^_bV;t<Ep&JG;RB|Mm0zo918E|L51SzE*t;`&;I}LtZ|=<@rIht*4`P5A&7wh5gIAp(;-~|FquF=Qzj{u2G@&lU&J0s>q$o5B(mt`>DUa`E@?^-tH^a(;sC%{juJ%Q;i#x8<@9w=_AOe5^bbIKW}WTf9n08{jS-x=<C;w-`~w!`035(bqj;;VQXFQ;2!+0k9lot%(^`5As1?M?AGM1k1X>S*Zg~z_q99~)#lK?R=s$)vA*wSKL7n>*L=x2zjPT|d6GH%=QjUBGLTIludP4a7dh6i?vEVn_jLci%*ndHWuM=^E;ZNY`UqO9g64R%^^WzVdW&`ahSn!EdGlV^RWG?7Z8~SwuDe!dzhB+fyVf%ddHngOIWf&{WS>(tmuH)oy>#T|Io6HH8t!sWcFC?IvB&3CUFyv?C$9;dzg!=+K3sQXw{5}p{d$BJmm0b==I?siK11%@Ca|p$xOAp;W5%<sTO7Jjb)K6%-};W%sNGjSWi6a*qN~p6y8c>ab1=Gp$hqc8KeVhLnvR8TR2#^(^oIPk$-bQ*C=<JGWR3oaM?7@pR=M};Hl^ufvpj{4pnN^e$gCZ(?8-7+r%Yzi>D>?eDj(R_iaF;H&ZjtKiP@yE&e>WBy#CtPQoMgtVSdObRqkPpT3Oe+Hk;ca6I<8%vqusGxGty<;?^CktNgpH&7sSKo@>Y+GwfaQFFLf{zOQbp_2b1Jx*fG$*42u>UJ>qVKBs@P9*S`6bO7Z(*D#QbP8c2eQ9nbUyx8_B%LvEU{^PIy?L68V-z%5q3a)FL7I^R`FRAzGS4WdQRMb+@daTpW8JRP?{<?Cxhl%Wr(bGkz?S9jG$+)-B(amxk^3ZZ79I{VXUU%QYdHNg|8|eAa>jme1|Cg>k{g|~QWQgqshQ7MpV|T2V&^oV3j6rcjL1eeWa$3nG%LnSRCpCw<5Dqcjw9Ngw!_$^8JhtA|npv7_XWmcmw-vca-ma@uHs-l(i@vC@M?7qTbeWfRHm{fPalgJFW?rl8J>K9nZsr8^@GY9HA-~D)eh`_pBDDd#96WXqu35iqO;#~EvYPs`kGu{i)`7nd%gVz~65Y3IJt+(n$@Z7eQ$wVOd0C$>_t4$>Svyh|>;2h7K9$V*VY9P(Ad-y*%hug5J9C?#Q~I6G+@)4<-CeiwCplf^VXFHX-Hh#eJykhC)z45{Ag^A}G}Ob|Pjgq)+v_?eybjVi%DTzbBRb>}s=HZL_eS-F-2Gf(v=XxL)#~eUyKYuJ)_K}>8N;e3SI?RG7n=8bnUQR3W{-Qm4%*hnxpX(n5QP0zv)<Q6tKwQuC$65f){34hYy8R9L$hy4r)eG$>z%hr;-jonNw!2ouYhrA)Q?>Ii0^T_4motG`9iR5S7g_T3D7mJcY6Q6RonZgt#ujRaKTxvWcTBt`7xk=saUm9&Si$yj;6Xk&YT8YU~CRfGc#XxN%H!u{3D*$n(n%uvEKXaxYR*}U}(N+*aFnC6bF0RK9*g0EYDER`(>o&V5z^iA6wVGryhoU;644L%U)35(fp(<&gaXGr;Rr07quhygm#3ptVz;^Jk+B+HnX>J8Wfp1eG`$qQ?6tqw3c&~TbEH>uRCN`WM(!!=+u)n>pKs#p)thR)bL-M8XsAAhpmlnPL{@GGFS7?DMstu4)fC0&Yd!Q?YckfY+Fq+V6(HMTV!^r-!x)G<Se{@S*iwBX2sbKqf5_ilI=2dQuWMfX3dMP{IxpTW)q?=ik!;*c5TbG4!o|1@pi27EVlZ2`G9MjhDVs|#q%NLi`a0|b!L8;E>Q6^WdF;lOgI>F%TzGVA9fP&=Am%}<l#3SZW~T>%hr)x%_UI#d-%go!+ObtH`(Oow^XsCZIeTW<(yChK^~2nVWDM$i>`fj``4J(<6dCZ4m>|*s>U9AP8RcvZo^sIv4JBjx7)=3<*n&|7VgLydGB*>*E&TGj}mq59(p6UU&yt)8C?KCysUU!y+ZQuU*DvVd_D5=HoJZE{Bro0qBe-P;^+lw<hZ*XEwWTu9e^;E&HWm6(~G$yML`DrEyXl@$QN#Pj9?Aqg3Pp+73lS4PZ_U829D^lCTC|=19j;=DDJe`Og7n4WH^Vq`_)6j1U`)L)hv!MZ;b<~(g%aMsDuHrpSydgu<vUGCOT9)7)@3Z!QiSlZNG>c)3}!13o`hr$wMWWDuSeLAJhYZ3rv6m_KL|#C|v^#&A_%1fgdLT(AE~aOV};WWV`+9;d6;N+a_j2OwllcWC#%<UW9><TWnkW&Yf+YX?XVHA3+fjR<{@W5KZq+U5lotjed~)OYYvp3)x*HcLH{MpZbU_-l#Y;j<I;;S|KL3=eOuO;?w2ywzU@sz=>iv?ogGPDcKTTkeJ=wjACF_l@+wiz_e4xG4Y7BA^iy9^i}S>V4O~JVjkzTLJbhgxK43wR9|}EUKv|p!6aw;am{O7FCo9#9(m1uuawXRb~Cjuf7bg6OPDi?%`9KmWyWoTu3`Zz!$K0DM$hbJ$B%M5GfnPGT&feyYV|$PJyMfp#IPGyjC94KH3P}MoBLcT5l<Dzal|tl`oc@X6j@`e@ln^&u8!G7BsgRoB#aEpG3=?E28Ye|Pz3-7kpQ;_01kF@y?g{O2bqQrM^_I<5DAHgs~U^C)v(PJei~RWn3b}ggWOyV5AN0%-&Gbq%P~<bf~W>JMI50&!Lx9frz3n9b)xI?&B(5+tBM?=JKQLAd4u3EmyQN$yxrx<HWWLMM;VsOj$g;Fi4?Xj29yYHwAOpS0~NaL*#fjCheY?3&`|TTQV}2D{4<@7cDqa5MnE2Tu&^z)=HZ37i!AuR<9p$38vt>}(WyfdC+xXJA}5UY5fHdp5j%|(&@JNB^v$8yVeq>wg>#L7-3*<v|C=L)cs9~zDH7RCx_8Y4h{w?a#OZFA?IiNOL}5E@M-|H|=(`0J(51H$E~id#Gi%KOd$Bq}WDnMD@iqf^){8DnK~;5DFURaXM<I9DC6X~Lc+ELUtWY;a!w>T{0`FphX=r(>|Gb@xhHsP4W!>E=LE)+AKFf(EITMl}N?@P*Co<=Y7r0Z^G?ai!Sd%eolByr)#pca37l8V@Tfq*ywa9|_IcD2c<Lv6rV|NSb&T!KJrA69h#Siyj{PFqy9E^EJ%rUemU;Ulx`NPu>puM@Zwg(-Xfm&f$3|}NnUz%yswb$Ga>2VU+KFct_zG(&wx79dCU0WmDU3Mgv!8_iYd*6V;%wzPJKq+4-i(ttx#yzwyTRa6>%yF@!Kr)KxC4(n7Kj@f`akxvQe%DUPNeKT;V1j#gKK%R{XQyarJJEeRl>O<4-mFf=umw~$a{*6;f%m|~#QJwN7c%sbw|4JwXwu`v%<^fe)2`u>A6Lt~51y;GLB89Airqc1We?_yk2wnh1s9z%_QksWr=Pc-ph(8{K;Ro}BwZ{HVfR4YIl_nr0JjI(;Wro0RgwXg5{}Bu+v1n7rl=ir%!Bl(m4vS397a19y3qZDAR?&tsk{K7QQLCXB3kLXyw-&jHqp4H_@edrqxxx8JUUoO;rVtFXjih-4zl*ZSq<#4Ig+K;<ar>A!)Zo&gGuNqji?K#1~SgZx@eY)sQwg1-8Bz4yIYeINQk&Tr)JZeFSs%%pTs70*!A+}^@_Q9s(!9Vhn5nxJwIRCCqtyMIc+suHXU=?EOcD!v&|RT-Y9zRT|OO$=X~|Z9X|ivQ+&g-g6z<xEf~q!57=Lw+2IQ}zcppk4!^o)rXj**u??EsHl$49Pdf)$)6T|QI6U9k+>|Z*-6N>8%llqk=IqUvb=cf{d|rK22t*Ih)3^gw{Ev}Q<e37bP7omUaDE9w<`L_;22VipHVUp4PsDkU)l#Oe2N5Cg{VD@!xiZVpB)HCQtG+NI{I4E{Xi|*>)bBonp6!JMW!h53v8L+SlVHB$iwDvX=b<_CyTv%9(T36!x<Z>x?Ri9Jr~gI*0o!-(gPvR0NKIYM?&(p1A%~rkmmfz%M~4IUIz9R)^<10ocXCL)Wk$nXkBb@f>!-ZL%7R<F9x6d7p^T@HZ@=o%&v2GTv&S$qCID$W7lDlZDmAV7Zc$etYj`f5aqhdXQ=hB4>b1@XT-IX@s(UO5;<m^>j99)SZjrZut{l;=5FvL24)X`GdP2K~pX6?f?b{s)8+%7K!!VCAxM=G3NS3CHyDBK^^fuJ=Pzh*s$hW)>S$Uf;UUA3Hl}F^rCH57QSTaJ>LqwhmIaWGyuAtw4UZlQxT(gm90)MgFJ%HJkfLFKN!)-dnE-5kp3}l_+p5e|2*wyU?j&eUd{!)TwP=c4D47Xv>Zgp-)O~4XCPTI|9ILpp)=}56D=tCMlW;i!FW3K=jR`nm!m_%&V+D!?UlbzZfDYr*rhh2ij5UEw;r7XMQz$WQ$%NA~BF>~ZWSkb!zw{W1FgK-Q%v-mA+AV(_}S@QSaR<K!4^=g^~oK20e7+Qr#+f0m9g?ell$`<p=;A)nbya(3ZA>tf{kToN59l@c~Z~RYo(;wfhu!F843E{&*gBdCpJ2_aVq&Z5fo1-dX5FRMo>2=8JF8*J$6iT-ghMD)F_(ug}|08Rq_HK=~#7lJFbR%ayu%}=G*)T*IfNHX&M)70~$014p$W7qD*hGqj72$#UU)&=h^y?_hFH&SF7SRzq3v&ZC@qug1wEB+C?!4MFI@dRlC|fL%N{A6`n55tb_FUq_$YC#z{0?sru~Wh!0fAqP>7T^7PRgvHYvHk_y%RSP;JriT7M0NxBj=#qc=}8&B&Eb&@GCfAetSK+&5k@#)%_Qy%6Ur-R=)cuK%5?n3o56OlHn9NisSzf$7#XhbDVzt_Ceg3eh<`z27jlNUPxy|vIMLY6yIV%Oi@}FyJ!Bhm?`<ZviWmUu;Z(4*J6`hoONYKM%l8hjCm_@zr`m5OzOIcFW<k;n>Z(bs|%h`G&Y^i|3rAXI<Vr{eOCsTQLzSWkg(7dPtO20YHZU3m?pNY4he?TqcdMrslPgfT}?*S;Vw2_KH7(eF*S&+BQ1gEb_a-W^cXq<vcFAkFiz`Zchn7&aC!0cM0l)0-0NYshk=SjYXw&$H3$uQ7s62!KC(Kg&C%v-Gc0&sUi_cagGPcQO8sDsMa3TrXa?fl&B3!OX^g!Fj!Y766yrHG1Fn?=Nf!84bBPS3JrqM&dvhJl)!nqiX4080!zgghwx>u{(j_BS0WBVi69k@1#iJ)O?n@xNHF%iHwTiqq6^TnU-#@&XK+)O?*#-gSmb-nLjf#9>1odlFPI*L9FMCasgZnHz9X(LTX3+TJwWy7#o?sAWVDU43{o;(^m}0$lqsCC=ErRCHmIm3IM}ueJYnp93g;->f468M7?%NmR>ic<jDCQv<#nX79mtFhxT*KU>Z8+K|buDb;6lbebK*>0oN)5YYm?5!8!+A^;lrcRChx-8CaTI>I+mb@129yb}4RIiQ*)1}+31}oGp$^3f%zByT$DnhN{jfYBhPC>psznoP{|Oyc*4Vio{#b~>r5>)HxH_R$HZX$dr6yz-`n8c035o)gz9<|o=Q2uWd%ovHiX}M#?$AfKK`UT;4&a1&rGw`ZN8|-tz{lhfwL$;I%v3XGV1tA@Z!Os9_FQ`u+FXvJ5$yl&5CS<f-Y=1|mX0hG<G59iwu32Tz-lmZ2}%3aF^e9UxGk{isZ5JkEnm|E2&>4{tXses&by;x5J>nekOZqQvF{O|Uu|Jf6|*MC8^=Z<$ci}*tpqz@&gxFO!rau9*s|?%f{PA*`7pwaZz`em`4m$DSWv5u3<%h(gMrl|QB7~m5{Fj0m|CZ!yPKn|5zXXSiO(TG^`ubW(HfzD%WBz%qS@mTp0%DhCx#(c08%7NdZr4FRV8uQWk)2wg*hl!ouwg%<Bq|plrbV<zA(2%N%gV_539PRlw>^|9%~c;R0YYOqePQmcsP%J=t*<fwu`jd{M1=pat|vx!+V)2T09O%g8Y0ozfsFfWJQyQ&|PC@0Sqy_L5E|lm-$>q(j}oO9rxvUTpQu0=(0eaU2uBhM7<W{-!+8-y3(Z%OG?SWTZ!f(R2=t`s{=AW;=DIKn7XaoDBkmE&8*zv_z#$Zs-|ooL6%o&o#hB`QYm|XY;Uq<q}Z+4J+BG87Yo-CbtQ~+&EhU@$BI|vR%k>rHp>pJ;Nk7BUnPRM?qAgAm`|*t1=*hW4AdU=JI&3wl#WaX#y#`q@l=Vd^8B!0K7EuAD|0ORwS47fi2;myj{te+a++`c{QH-c)SVSS=Ni$&jt|M}2E#uxr3{b=DQLDE`MrrTAa%^wD9?hTiBDev#cGDm>;Di~iNiu^1P^@B*0p2L74j*kt{6@QcGXG96^igWl<rk6S5c3G{h;Y;{Z@vu8q;L@6SVg0DNj2D#T6e<%405d$eYhO)!Qp6#ZRDal{JK^?)6FCoWE}6ZS(y+&E_R1joQCz=M!11JSX=37s);Fz5E)PnK>1BUf<Mtj}^&CtSrF81M5>C!K;;w{JPjNywV^Y@M5fU2k%lxx_gS-Jf5QSe|g$s7jWE9nE_LISRLhnv}ExB<-pP>r!=XnR3mFzrM%^^^6>8NDK+#%bk7Vg6Rlf`#o?(oe`Yy!+oNzz7F01mxY!KK(R<1bYq`x~<S0p8jqUV`_y$=z!ni&0@imWlxx3yymDs%?y@{JMEX7=vvSi14wSlpO<F)C8%iXg$J6;Wc$<k7b?7XQ3mpbK-c(YoI?kR#5v}$d6(OU9F^<5d-Z@<hXTxU%^w`y775_H;XhP_%b{<lxd@&?s|6ud7%yGh8j*6Xh~|MO;j;5q-^EVMUNk!?>{I<m+!TSgJ!!sccDp(zkKjOJlHaCX?Ud2IzQ96TS#QIEiDx-)wyA*4Zsr~$As5G=!u<|i_>Kj2`uk2N!T8OI+k3b-Ia!9XT60f{CG3vp~MA>##pb7DSy{aw;vYp3?@kpdyCi#Cj{ZPjz6>rnpf-Ty9&*w1^_50N1l2Cf}ehgq$rwrJ>BpmeXoYOq8?vrwxU&KiM31=bf(n8^@ZX9Yx&d7_s#-^L1~4PX+I|5rW5Uaj`Yzw41uf)K4fGi~62yrh@{lO|w@lyJB_R3Y%3AWmsm=VCrkcd#+nAJiZXHLC@+Q-dLm0$E%(j4RTZjO8#TQZFH<VWbg$$-qH&6@TOeSvTA0u@Xv*D8m$zQ(N-zQ1CXRXc!*60({Ex47mSd=bMXO1JJKIfCq{n!y~fSIx$`%QsFcDnncwve~Uk1q?fw6!bx$-5`~HOSg|`N=z=hF?<jQ909x4`%Z2_TC0sn_Njt8fJQ(>n=DavfWghBMDr%Kx!2)87%5B47QH&QZA;p9v$`%s-&Ov3VaV|&l+>&#8%(Iqfp_Wa`volPzIlg_fAd4(%9!9i*$*#aK+C7hQMiEm1@PeG0%Rbobgi%}imRKOQ94wv^!;Kf^_~>T#VuGf=hgW|gf!oO6LYxV<8bNGBVL>SZGS3$^rO5f!E7s2?0!c1Ch$IWgE{_XvBr&Y;tmtifs)-@j0of)7{SAw;ZLggUiZ!oCgNjl~Z45^&q0(wN@-0=gA@~v&hrBqxf`&>p0MT>pQHN+$N(cN9emX4bL2VL<ug*+vBDj3Vfll6q6U8rZBov-oJN$QJN6jVMofKiKq-s(jD6qxZpK%UW@T&@(l$0F;*<8Un36e8<)Y)v2CC_cQUWrc!iQB+7_n@I?;;)x=v%BGLJF1nBg4|VgZ5~ZX{_*aM4%f9j@EtG-tlFkjmswv0X~NF$gd@mKD&EQ0uYh8P#vwBEAQ;ic$)!f(qM48)2-EP)lES84vLI`nP&kPV4kS-nu{w72p#MZJe6LUv)s$A)H>b0cMOg9lHN?0mkrfPB&=Q}YY{^z#g2fFZfo>F8mbYM0W<^;gM(Tnmm)Ppd`eTmhQAInjcC>9ZrDZt|t_D@Zc1ogG6fA-khP4>(;l4P#i@8Gz-snQ?>Efp81+q+uu{p_Qcj%=s7>P~524Q!>kQkA2_-=>~H67K2kHVHD|Mo$$B#dPI{8*b!HQnlY2V;rjW);c##An3ikSDk2;);?SY)Z5MdQ2lQ#qF7k69fvJL`lSnH+&z*aZy|->cNI{4u!BUe)=M8j|m#J6R9sA1eB*YUpIO=95En3IukxPelc3q&i-(~9i%|%y^Ov(*!B6tPkPVi*85{r)5@tBip0D#kcYIq*6DxY4?v+V!%Ip$cAgrB@5@8ii(be?V5Q45Jd<B7GS26p^-;%m^vCsnI6IU_zWi`uW^?L=MXy8|6lSc>W};MjjSI8-&WG|qa_(b+nJ;-2xi#Xnh!(Z()1NX3?RNM1!JaDtBs`MU3<e~xT3g)f>hHe^|EP`I{i?CvjNfpCM_=&PjHp+(sL?4N-BTuOLBb->*<-RY(jvFMyr)n9=n#zUyz(04s118kp6Jyi=KA!NJ)R%%=Q}ll<+kc$Lqpv&qdFuA2pM5vY8#M!1FuPJ)y(z<IiD@~v^#|qN5wk2AI3u6;o6eyPs{^MUG<NtAVTVVGQ0EV@uYYJZ7Dh$&L0MW0k5HTagGWFp{6LHdXF7_Am<xJVKyMoydf*N<|V&Y^LGo}Ln1R^3e<8XbT*K4O{jkwNv|0AnnFsMnLRuU4?8j9=j5n##G0ULOi#Uq2Y>x89xxvU8YjrHJa$tJd9Mnvs0VUYqudb@X2GJEf~9LvrTU8@6a8EaA5_cWM?oWQZRBiHph>1l2jY!0by@G1w8IFQ$zf_)%K<CAYmmpwBOWGmNrU!c-s%oD&6fLMs7_}qnbRzj$!LU{tyCCV=6rb0tZ9`t+3069wfNGW$*p#;Z!+f{3u**6nPdO%r|)8vjw49EPWiw>rUs=@oK=qt9_GANAlKTqCex8%^<>#=noQ~sDUJ>NK=B{diK_QBUKMN&n!4&5AZw%k>y6T0&vUyV(kGBY0b;FJI4q~_`&;!2X2NZ3k){tr@{nkOj7Guw1xBE^J`@~6XQjc3A0V8qv|-;dP;f$cVoyaQ5g<4^x3V#Ry<4DvU-`GBR9)c=4}7@>9JO~>YV}%*fj&ib3AW-X8b4+7&?8HIAn=BIKCGnww|~9yf*lfuqzm6XY{ZXFM7t_IfQV$_tFH!Up}NWfbtB@Q>&DN`Yq>eg%`irX&i*PevQ1Br&$2MDm3D3>1kq6W2oY4|V>Bp`iKFZc^(<RG&9fVt7{!bRz_nV_(2S8}g<1#%<zR0QS)p{^okHcF=Zbnd=e<Tw5MX3j83akhn!xqysCU6s0X=x-0btnzx>9K8hlc51TTXBf)AQn|Ge(+{<ofhMlU&>2$DzGrrYJb{=q)dkQUD#D4<l!}rf3ggy&WbT$51m@OcbLyL7^hcGBQG(^}sME%UOfsB~$_r!3asO6ArevK7&<4V+ulI$w>P~;YaxK>Mre%NEhR;H6>rZ$?}@umT<>Re*Qqbq{^tSO}pg#72@T^N3RR?D`+iVV(E&QPXVif8UcIV9`OWL;U)aB<NA=5xNMwOWZhRIs241{AtB%9#x^qHF4!EonUZcF^oeVl?V=|3vjCyTWK}n>XkftNc6448-yVq}$)Q*PZgatEu8|6pLfR<TxrMSjWX~f9&IzV{>UuyqI2rO6l#Ch(tQYpHMkhf%A_?D+7IaEeNcJ?dv_|Xwo0u$8nRIfCRuh6{@py;Rn4*vYHBC5pD{*#G_;l5COCI}1fEjXG^g{0<6o<{;cO0VpLwLJ~4~vozgkpRQX-dI#f0N~OKTyj%qix_>r$Cw^PYSw%SXiAyV-914Q5$FE2NE^S$Y5oAimn-(l|UB_;ld~o>@EjG5pPBSLQYbN1R$wrWQCp<#Vu~l`^Ca&6Jje_ys#idON`<?d#+$(E3YphwO1W^`E@PUqMty%>4FVPQA&<}sFKMUhQDF*QHn&HM^h4#UxCT2rSL&vrTYd5ib4@=C9GH@SOS0rN5p;rQZgXx3w~1;nS(R1Xh=%0x&QD+0)q_Gy1VkF%AvmhpdCuCZ5V71DbJ+)2OyG{Q@<j+3B)duvd!68K$bXm3FFcG=x4Aas#YMww<C%RGN^<;XM07a>6v0k`!3^)oRZRkOzQG~|5;+JvrgBF0m{4*)|T&}JS-K1dvBoDqBy-3aAPXGoG4L*GNA=_TTcE3i951p6;xj978U5Rtr#(DDG~qlPL|3YLw4`QgUcV&tcb8jp(jdCl{EeVsZ`hMefx{TDaY0sO3PVm(khfolP8CxNE?o>J!ShNRYs{Oy*>f(mhC&6a~=RDR3c}GPa6RJB1h~ofl{b`Z8>klu@{EZ$C1kzbcN`|!A}+4WI8-SS-{grvJ+HZvSpJsAzIwXvq>^p5&dq6xT#n)t+B6By8GgJ2fo1I)`Y^C)21Yoy3}_rr6NOBVQB0;1cpmirmF$dwd^=l7~JgT66i@FoZSuBz~j)}g#tOVX6fbO_!A`B4p1C3G}H?}<%D~)j7T3^{1LRrl4H7tLM;Q8W-u8U!bDjT!j4WSVRY!2fagD{M{vjq`2O?1*AahiB)($NYCB)Z>nZ;E?X5sFZAnr+^f_v7_ER270%Yb_?<~=rDpQ`YN6CUTF-ikK&e%D7P{f+lV^Xo{i2v#{Wm29pjfz9ouy`CQXFVRu&mxiI_V|ee(O)6pUn?r7so39!Gt453d4ykkL^_L;CMIL0LV1DYLEWNe4U6WE#Dp~0{rvuq^opBn<Fv+I41NV`w<Gfy0pM%G2ttJe4mc?Fj2jTq*M~GoqJE+t%?mM=vjXpfO$>l`iAgNRTw$xL?rO-AAPuFaP8G};_BL9t>;Zn37l5Y#RmIuf17$Pyevfs?{w2dd7R|n;g9+*2<>_QDR=jxOW0B&Y{s#Qi?DSsBhxdga;yB%?cMm>P^GI%wEW9z}9KIcv+sv}!5t$80@)E$z0s5fF<V=m>{!1w2avX*QF2X-hn;{qHGWq+KI`}=BpMX?`BS2BjB7pACvUR)P3I8au{NS&+A<(t9Lh%n@zsRn;wq*$jh5a>LNi-2~98R|u$L50f>|7U04yyuBpWc3s&l@k)0Met0lOV}54?nNNnJ4{YJgCeA1U~%f6HTe4k$9McYI4VkrbvlU)*f0<_QgzcaqXK5^H`MQRa~$L<D{wrlNH(%*fq3{?vJnkE5mgg?S2I5!C^g@yS9Yn``_LIa6GcI4`tE_qMp3*V~o~(efz%VtIf}6FN*T=KYKJ+H;}@Xu?70-jJni^4ozr%Qp%kv&@ysX(-vK_EYe_9T5TS>+{Silg3mVEP=i^$ha{yqc|@5+ccO&JbcoYYRg!B&2nf<(D01l8XS3ZFV_jPojcX5pv0^6$>|a431iYkeFD=va%CGKFU45j=57Bv;|62*Y-*vy=hvl%4MbtQZNUpm8c*oHHNwBC6d&r@1+F}za%N4ZEgfubGjT$iFs%v>U?PYfja5Fy7Mj8c!9+TmmpZM=L-{cc#_pRne9vEB*>xn%2U-FhI7~9K(IGWfDf(xzB`S9i6CjLdk*wLi*-I|XK7;6B@-btN4-!)t|YhGEA{mY@IobwY+S<G6gDOIHN?tcGmZCF0Wf}*jvASgMR3Pq4!3v|BlsJXoO@HrDwo*a#qd2NsMM}3{oAIY;R%l4GS;VgcdmFlxFpRZu^o5B0@`<lbE&Y0lZYB~gFrSCbtnd1z%siHvL+7%yvUD?D=x2Ygg$di_{9iXd_;dCuisIBZzSxG%&zX^cY?>PLRN5Q!J(oX2s?sz4XEKg)Odk01WNCgyafx#LjL^~D>R;W7ID<<GVwRAUMWsh7gc}_f%Hr|wkRQINMYLc_K@*bk*E`}bJfYxa%bp9=|^6Aa;Ec<QT50IK|Cbz8duXWLtebip4L{=eOtaS>&&mj?10JIq)Kf$JG&%kGAuj@69lI9HVb?3hchTqGir{qqo4pWSXiyM?nVWyEhGeBsMdM<&asH?9QII(Nj9MMNOE4EafIHma5L;4A3>I5ZBboEM{7K+E!{gz?Wl|6e#l#|d6Bwf1~-;q)C+{R$HBshX(<A0V-%RE6kYmK97P0dVig+1JS)oPnyuf=q>LGht#-nH0D5P}4_6AC+f-%pSTZwhc6klLwMt#M`XoR$>%mMbNEosSY!&2)EQ(Iw#!D6LE{?VR{UiPY1P^eWVuS|}y@C9-LOn2H&B4S$-hfg0UdY%vJ!V@=&h@j}K-|4q&M6c@Sj#lTd=gF(e+BwZnQ7)R$f>DbWfwR)a(6BIk5C0dEP?ZeuUtM}I}M2^O^)yiZjPK54&t`v?J|MQ75Vk0TQ_n=NR3x}Ow7mMCieJXgBXDZ$Y8OR3lU)YWcq97D4bsg^?0+>`6dn!hr=-_ZPKcF6RNvdJpOp17}?&TW^6TF?bzuD3;pO3pFP=I>KX1aS~5ZG!y9lC~OLXATy4w<Ar*0$*5n?yYcq|X5i1bTDMxL4y&b&!VbNp}?CM7Yj@&CINNtwb6h6SOUuCn10~Q1yy{mUKkN`(YfWZlSF5yayEf4-0Jwn(ox_4P*-xZK~cCmRGgf1|%cF^3I?SH<QRfYC^UCBGKn;uc_5|v?)B0aK&2#jq`#<P@t||03In&q*_g`Ldt>sSZW*eaF$%pds(t$O0*To{}mS!Lm0N21S&%Q*s9Fj;s({D)wv5UbXV<cE5S$i=9RID33L16T`eQ`_M61zGrX$TRuiIGuxUp3qK6h?x?bh;AFFn3Hv67edDL|=)CrjXVFkelXrWn0M-DKn12Mb;%Wi1O;g2`#Y+GtW#}QI23B`@(uq`R9*C=AtZ+gh1bV#$+z~8MOh$qg-UA8N<xKtf)Y-dUslr4<6M&ef-BmhkwTC82Y-%X;agD#4TF*K-k=hT9yDsa&ul=Wi#6=MIg4!T;W(#c`mC5n$>Bu*8t5lZ|scJX2$3l#T#x~F_<QtJTTDUgeDj2_*Z9&*lgqr^I;C$0d^#(E?o@(a48L?v$sq6idS;HstO1-R(}MlnEl&8y2@g!x~xI`1t(=df<b%`6#j5m!r)_(+Jm`HueQ-dWf)DA1>NBWzhv9_a+zmEPio@c2(<RvGD}Ku<ruU+Df+4Q2}X{IqboS`#teToM%O0m=)V1)2$&pXMbK=!afGGcldl9*JMj&;`gteTi=$MHzm!K`ED78SFrcdcszOdmvAWqMb%{bj5mrg|KLSX-<lreV)A<K<|dP0xnWRagg@X+Z4%1&EzT6({0WzP=Y@kv{Cpj;FG{R6Y%T>WHmV0SJeYjYh9B1YH6jeqq4)YiY{bPym1Pn9xmG+BkTNaS3QIv>h`W}sbg#;y|kN2OOoybz%BsX35#uO7<cwhXP9YhV=33XK%S30TF*<>#4wvXf8G6k4f0lU?C+E%DL_;UwpsCf4gqz|TLHM6Wcj_^$~X1%R0p`ID#4pCvJ<AEzZ%LZ)l^6pDG^VV9UJn5cY28FaH?RG;)ZD>uBQ13hf74qL^PAj=7f%OWif{e2FM1#td>cwN_D~NGgNaa`t?<X(e{vxJhqSljWeF?%{9dS7{6Ut6d{LCGGn)AGm*m%lsE!4l|AhYtU5uSRu2J2h-4lCb~NXDEpf6mb?&1LEq8a`qRcmr@U9ER1r7D&TH-e!<q7+}&IfI&)nzwV0g|u{m|C6(rl@*4ex#yRl3HO-0%Woa77CXwpoLs6d_c1<<QREPRSiB}xGSKK0)${|PmJrBa~(EBcF&6Bol=Jq-hR*yoKUF7=>ViiaE-ZZo>XoC5D+S(c=c9sZ33;6`a=X9i0;8T3Y_f_Qzogh#Mf-7U0+ZcgmbflOgE~bsJ~+=EI|gIle`o?WUQ+8I;;VTcq!?yp7my0-Y7_a-(4fPeR_h{KPd46A&=|<a?oB0YU81DvZbz;Wg~>K6Q!nv)M_}#tF~Pdpffb&#vuNXRxs!zBPWWHW5iiqpg<<x7lhaA7GU#Ysei~pNm5*i^mUCZd2THpB|(2_DHQC*UNdWw5`O_H92NV-fZ)XHPx1SAH@bW{rHNnLjYG%!lA1l6rsjhJ$srMfwA`9nJ-g6R^V2yv78P$M)V;{bSE<D)HgH*Kh;Q;_^?u25ZjWLhPz*0m-8stjhorQ{P*GKrwm#)gozD9e=K=8nLq#t%?Tbn4>YxW=)$~Z_NRL>k<1#<1diCo!nX`KoX76=(R<T`L%NjAwv(4;Kcu_+z6nJ0R`FCs74l-fq8u<=}_Rv}O@fE}7kRC^3dwrHS6B2224MfW|&t@yr5${3c5oG8J5`46EV6=BXq*_cP$Ih!MYtel!y9*&2{v_x4lqhA&HsHWU77j*Xzat>&_Gi&a+c?=Ix8QJkQkWgv#qYoTB&%?i)D7?RQlbo~MrWU5T|;Tgcb5Y+qV!q4Oz@$N8H7pW=3-q<Xah!5xg90n5_}pYWNVrb>(whdoGF=$zN~FAdp1Kb04eOBvg{KBz&<zwTi5{}0V1fmso<lOi0m9?EZc1^9h+;k()Jrx&!~)FSLN-h3fjE=Skr7o5z5YCGH%Ucz8*p79?hveRH*SBWJ1xjBJsW<g%J6EBjAVTAYS-#qM-Xpc)De-mzMKPxJn9gfszhZar7k@hLmJO)`$K2<xe38Y%6%e4z84{Dfxj$73d|N1&~s`M9sA)Jt>DoyHfAtO9}G@5>^aT4M*MycZ}r_KmGbn`Os`t8T(6%Hso<(F1#SosNmgKGwRLJ$UQ_Cts><6;-l63?>*_aqL_}<V=kw5u9)6lb^zxL0Rz{yAR$)c7|~Pu^s_)%+mzod&^nXQo$N?~>L7AKD+M@Y5&og|ud|*+u_cavU5RXpnx-wWS~;Cvxo3H9yq@s7f|`<hBnB8txx*U2`}&8fOWby-+j#&>m$6D9T12*uladVDU5qExS=gnJvl(HaL;&M*!zP2LaE>>Lihhce`tQXoqr7j*{f|dk1;3~=E9#{hcj!qN1<JarG|ME7tr_ZNAF2-4=bt`_nDzu9O4KFgSwhiT@4g5*AgM`OR_t6*O_T>0D>GdN^PEjB+v(yJ9&gD0U$2<AaAAQCLFYMBAvvyjAuM$R^TJRuGhe$-tG;oTNi%hhH4OjAFr0JVOUY#_Ks;du9(M01VNfeQn)-$6MaPnr7{I+7uL(&Y4eB%0x51LxhUDW#<yzuzbUI7e?xuKpEA-Bjei^4m?0cHAo^>on&ftdV&hV3`YCl4aZI`_JQRlst7H!Qk-x!!01%!Yi*;%~8T?TcvxnKNq0;b4=+}+Rt0m?v0$RelgbYuo=oUauX#c+CiP{aZZa8k}58LVB8zzTG9hQoFbP&AHo-aG<quCN+7swZ-y-Y;0yriD=fkZqxV<=HI#Xw&FqKU8Z_)=Sb&u95V0YE=!nHH$6X!B;mli*U50Tv>tJk|_v3>g5RuFXZ3t&U3)*QO{LkcAm7TIw{!0mq2te9I0om1p3$kJb9*|J`hgI;-5QZoIV783W^+#ke%YqHHbmQzHOW!p}N&nU&jx8GWEFNRGz;-3cVV7M>X{n=Vv{i!+?;da<<BgfH-ztj-n!nyMr$Jq9@ZJ@gF?L$fLUu)YvMJLKRUDGWc@VJ}x++-40H50uYGm+qyb7>0GbLG4U}M>ebt^U7nk1&JxXb#nMyT{ZX{IYR(s&0=g7MA(#3P)e}r6##$iJfB59X=sUM%V4Tu|gGFQsziurJN6@h9%1<2%P_#(i_=afSSx4gh6J&i4Z{GM!7w!C{W;Pw6VMALqK&!#PwT!fQS_cx!I)EeVvo35P(^V`(`Uj@kQ-+2%!*4D+IT)?JBAr}#Nc5=mt(lxyp#dO!z+MdruSsHmK-pbLQnR1-p-t9JV>*D~BkekOth+yb_0dO7j-*7;5<R`y9SxIWb6xTFYz4x=@q!k4!TEJE#|VyoM<+ghLcRNzby)~zgA9QOQ_35*W{B2(!;4x#ei2O42r#FnrHL%lo+X+ZI>}n(0GG3c#MnKAfu>EN)?S^j);9zQtC2ao=l>dJb_tv8MzYEQRO=$^#cTGQr_u!eTBd50*~JbP_1=QRY;Ak3;`zfjrQ~n36_o{i-GZv)!SRL74mD=%L;@v<JIv~cM$~$?2b2KxCTQ*YT4PaxY0J530Ox{ShNH5&b64F#$O?)TQPY5u8{!U7##T25NhN2%l+^=qqe~)1?5kp%DF~3PrD3kCSd7B&t$d%97d827o`3%QQTX&5AN|qX2(-b2o?~U?{;VLq1&DEzNNmbyoWM72E)u^mQB}gw05nX#hc8MPUS0CYFpBE!J1ODFQOoAF``!EX1e48FS-n%HQuK{qINUGn&TxSC4p47zof*!jP*g`eh_ocxQVCYEZEE*YFe;(=ao=|3Xe#d1SZbi7bZ9GHlM|&)I8a4@A|>r;PwUgF5p-|A`A3S#X4<7((S?a&PvizOjKY-3NzB!;7CyqkVT-Cl_5hsIXHq9(SHq2FmC^*wuZH4IfilZcx0chpRn;<MZ>B@*UQGt*fVGN#WCa<xJxPl|mfiYgI8BvN8Ok!wzkU*v*`~e}&=Acvp8J7r<5r*_m^TpUDQ2crd9>bn&sJj;1TlH${^a|aj6^0k=1Se_#Q_zi<l7c9%w>z(n+X&2>%Nmik9zhZL%(@-P}WoOa&W_bBK5Z9+^wEM&<rZ0nS^?4ss9@2CI&?2IG?+GrxsvEVbZ$A+Xx&`x!qi@tfFG~dK^Ay0h{$gL1x3wa3&Ww=^k0A?&NQOe-$gcx-b&RMn&*UL23px;YGt7ie0O_3<DN4Xl>ED{XT0!qNuw-%))44+}>rqyBe8M+PpX|)Om)lqL%fwEi>Gd8qcuDQ0}_8ak2cuTcP9iV{$i;bddyoyqx>%pW>@rD;?2dk3V#-_V$oMFNlj0W-={UUn<a|sWtlqt_Fpq+$$?m7~u<o`0JV2_|{u|K(P|X!QlzFZZ%R0ym8d^g`gozBzA5}>GB;kq93^IPqq9yN*_HV+WM1*P;mA$J>ds>S3hDA(1xo2AyZJ2s#Jk?Bzxc`rqCxR)9s0H9{_WebSn5(4HERD;X--Q<$7?G>XS=Vk}Pk{DX1Wvhv>O6S>B2MGo3v96QFb>L#cdqr(c<!K)S3Cf%KGTN5?efcNjDJ9J0j!`eUuuV;=0+i0Gu_)1_GS(pIMfn-w9lVZ|?1Uk+JFulm$FFLnWjCOxRx3TrNV@~-~Hu#9Q7gw!$pUY-eiPqYl^U*C1f*JwIV`cYj)_1UUrnjBeU7UPctBq|fi0+DXbrA3m>QaSx~l$A*5NkdhNUPY955Mv9{Tp$0yxm+($jc<2`c(<Y=>*jU3N&>H*#7=i!oBQu~%IYrL)n)!rc#{%|fuZiLp_D%I1^QD~@7bav>FZYPEfaa*0-Zk?QfW10GlmP1?u2?sl6mTC;ok^R=r#;fZ@Xh()dp8z-aT2mZg};R$~s)Bd02&}Uvc9#cNgHy0?vAbfxGsNdg%U}t5ZZ!LYod_JB|Jz<^*lV%LegOs;RV}vQRPSa-asjMXr|W&?IoD2Lq9yL^s%46v5h0e}6V*t4Uz7GSv=Y*Q*#}NkYkTnLqMnpbreRdMX<<iLW5R_uCtZ8A*6FDcwDinACU{?mBQqx$xC!UXJMz`hq`b-_w57ly=y^oZB}`|KvT~Rj43p&^$QQxT+gb<29KSOgG|t^W0q5w={ie!!lgMtlz!=TMntVs_{%+X<7dDeGzfKB}R?PSz@S5uFj2)n0?C{a8RG8#_`zbMb?nAn1ml~hog~0Dqsl{#;JC-D~JEnTX`_<R%S@WQi|H<{90ehg&#l<<^)_14uFcy<?5p|Bp8qmEu<LYDC-TQM}hXhu3j3a!Dx?onWKoZ2I@gc-;qE}?$MDC$k^wa?r*<JfPZbRXsh!c)w1nX4;&gf69P_2*!0*?yd`vT7zj`NFdiYk*A;bSSm)KNj|Sl053SFZ!DxQUAaWM!N^P8WLYrs7;&gTv`1P;lyUpCnsL1tyDAMth4;fau1c_EoDxsZE54#_rrdP6LrC}L#K=%sph=HLWE})H}bw@46b^or)--i<B$Ul=GT_TIC0W=T+B@ClS)G~&u5QAPeo@2S__lvf~=nwJrY(V!KdB0GMm-^ceYvIm5Dim28M*T#<jyRWRv`1|~d6M*BMg7--^6_Vhi+Cm3Qn#V<AXe^KS}JrqiW43wrseCG#b%jRKea&nZm2Y(M0jKDYC(^dZT##xL_dnpl8o7-?_Lgw{N?4TIK4->24lT5u<1n+Lb|prxb4}MJqf0Bs@)>wM4;HQ>qq_mRW2+giY19S<GrP(h`GbyOB`6SwcfXHziY>{bL%adwPi8$;+y*CuO@;j{ZJ~h`?B^i<wPpy*4!03fj2)eBED=Jb}EB5(<KUBig)xNq*oNjVTyfV1)aK`a%@|YDoK{sEy3>s+gVfV*Oml$UDTB{eENU?AF7d=a{'


def _load_world_lonlat() -> dict[str, list[np.ndarray]]:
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


# 51 continental + Madagascar ISO-3 territories from Natural Earth 110m
_AFRICA_ISO = {
    "AGO", "BDI", "BEN", "BFA", "BWA", "CAF", "CIV", "CMR", "COD", "COG",
    "DJI", "DZA", "EGY", "ERI", "ETH", "GAB", "GHA", "GIN", "GMB", "GNB",
    "GNQ", "KEN", "LBR", "LBY", "LSO", "MAR", "MDG", "MLI", "MOZ", "MRT",
    "MWI", "NAM", "NER", "NGA", "RWA", "SAH", "SDN", "SDS", "SEN", "SLE",
    "SOL", "SOM", "SWZ", "TCD", "TGO", "TUN", "TZA", "UGA", "ZAF", "ZMB", "ZWE",
}
_NORTH_WHITE_ISO = {"MAR", "SAH", "DZA", "TUN", "LBY", "EGY"}
_SOUTH_WHITE_ISO = {"ZAF", "LSO"}

# Native outer-ring bivariate colors (uncertainty 0-25%, prevalence -2% .. +2%, 8 columns)
_DEFAULT_FAN_COLS_HEX = [
    "#1C5E96",  # -2.0 .. -1.5 dark cerulean-blue
    "#285A99",  # -1.5 .. -1.0 steel blue
    "#474191",  # -1.0 .. -0.5 blue-violet
    "#5E3789",  # -0.5 ..  0.0 indigo-purple
    "#7A1D6C",  #  0.0 .. +0.5 plum-magenta
    "#92184E",  # +0.5 .. +1.0 crimson-magenta
    "#AA1933",  # +1.0 .. +1.5 dark crimson
    "#BD212D",  # +1.5 .. +2.0 bright crimson-red
]

# Radial bands from inner vertex (75-100%) to outer arc (0-25%)
_BAND_MIX = [0.80, 0.56, 0.30, 0.00]
_NEUTRAL_GRAY = np.array([0xDE, 0xDB, 0xE0], dtype=float) / 255.0


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _get_color_config():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom or env_cmap)

    if recolor:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#1F78B4", "#E31A1C", "#33A02C", "#FF7F00"]
        cmap_name = env_cmap if env_cmap else "viridis"
        cmap = plt.get_cmap(cmap_name)
        fan_outer = [np.array(cmap(t)[:3], dtype=float) for t in np.linspace(0.06, 0.94, 8)]
        # Strongly contrasting recolor theme for panels b, c, d
        c_neg = _hex_to_rgb(pal[1]) if env_pal else np.array(cmap(0.22)[:3])
        c_pos = _hex_to_rgb(pal[0]) if env_pal else np.array(cmap(0.82)[:3])
        c_ts_obs = _hex_to_rgb(pal[0])
        c_ts_cf = _hex_to_rgb(pal[2]) if len(pal) > 2 else np.array([0.45, 0.48, 0.52])
        c_ts_obs_fill = np.clip(c_ts_obs * 0.35 + 0.65, 0, 1)
        c_ts_cf_fill = np.clip(c_ts_cf * 0.25 + 0.75, 0, 1)
        c_gray_bar = _hex_to_rgb("#BFC4CA")
    else:
        fan_outer = [_hex_to_rgb(c) for c in _DEFAULT_FAN_COLS_HEX]
        c_neg = _hex_to_rgb("#1F68A3")
        c_pos = _hex_to_rgb("#B5232E")
        c_ts_obs = _hex_to_rgb("#1F78B4")
        c_ts_cf = _hex_to_rgb("#7F8387")
        c_ts_obs_fill = _hex_to_rgb("#C8DFEE")
        c_ts_cf_fill = _hex_to_rgb("#E8EAED")
        c_gray_bar = _hex_to_rgb("#CBCFD4")

    # Build 4 (uncertainty band: inner 0..outer 3) x 8 (prevalence bin) RGB grid
    fan_grid = np.zeros((4, 8, 3), dtype=float)
    for b_idx, mix in enumerate(_BAND_MIX):
        for c_idx in range(8):
            base = fan_outer[c_idx]
            if b_idx == 0:
                # 75-100% uncertainty: nearly uniform pale lavender-gray
                fan_grid[b_idx, c_idx] = base * 0.14 + _NEUTRAL_GRAY * 0.86
            elif b_idx == 1:
                fan_grid[b_idx, c_idx] = base * 0.40 + np.array([0.74, 0.73, 0.76]) * 0.60
            elif b_idx == 2:
                fan_grid[b_idx, c_idx] = base * 0.70 + np.array([0.76, 0.74, 0.78]) * 0.30
            else:
                fan_grid[b_idx, c_idx] = base

    return {
        "recolor": recolor,
        "fan_grid": fan_grid,
        "c_neg": c_neg,
        "c_pos": c_pos,
        "c_ts_obs": c_ts_obs,
        "c_ts_cf": c_ts_cf,
        "c_ts_obs_fill": c_ts_obs_fill,
        "c_ts_cf_fill": c_ts_cf_fill,
        "c_gray_bar": c_gray_bar,
    }


def _sahel_lat_limit(lon: float) -> float:
    """Approximate northern limit of colored Sahelian sub-national units."""
    pts_x = np.array([-18.0, -13.0, -6.0, 2.0, 10.0, 18.0, 24.0, 32.0, 39.0, 44.0])
    pts_y = np.array([17.5,  21.5,  20.0, 21.0, 18.5, 20.5, 19.5, 20.0, 17.5, 12.5])
    return float(np.interp(lon, pts_x, pts_y))


def _compound_path(polys: list[np.ndarray]) -> MplPath:
    verts = []
    codes = []
    for poly in polys:
        p = np.asarray(poly, dtype=float)
        if len(p) < 3:
            continue
        if not np.allclose(p[0], p[-1]):
            p = np.vstack([p, p[0]])
        verts.append(p)
        c = np.full(len(p), MplPath.LINETO, dtype=np.uint8)
        c[0] = MplPath.MOVETO
        c[-1] = MplPath.CLOSEPOLY
        codes.append(c)
    return MplPath(np.vstack(verts), np.concatenate(codes))


def _voronoi_cells_for_country(
    polys: list[np.ndarray],
    target_step: float,
    rng: np.random.Generator,
) -> list[tuple[np.ndarray, float, float]]:
    """Generate finite Voronoi polygons spanning the country bbox and return (poly, cx, cy)."""
    all_pts = np.vstack(polys)
    xmin, ymin = all_pts.min(axis=0)
    xmax, ymax = all_pts.max(axis=0)
    w = max(xmax - xmin, 0.5)
    h = max(ymax - ymin, 0.5)

    # Regular jittered seed lattice padded beyond bbox for bounded Voronoi cells
    pad = target_step * 1.4
    nx = max(3, int(np.ceil((w + 2 * pad) / target_step)))
    ny = max(3, int(np.ceil((h + 2 * pad) / target_step)))
    xs = np.linspace(xmin - pad, xmax + pad, nx)
    ys = np.linspace(ymin - pad, ymax + pad, ny)
    gx, gy = np.meshgrid(xs, ys)
    seeds = np.column_stack([gx.ravel(), gy.ravel()])
    jitter = target_step * 0.36
    seeds += rng.uniform(-jitter, jitter, size=seeds.shape)

    # Add distant sentinel ring so interior Voronoi regions are always finite
    cx0, cy0 = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax)
    rad = max(w, h) * 8.0 + 40.0
    ang = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    sentinels = np.column_stack([cx0 + rad * np.cos(ang), cy0 + rad * np.sin(ang)])
    all_seeds = np.vstack([seeds, sentinels])

    vor = Voronoi(all_seeds)
    cpath = _compound_path(polys)
    # Use small bounding box check to filter regions touching the country
    cells = []
    for i in range(len(seeds)):
        reg_idx = vor.point_region[i]
        reg = vor.regions[reg_idx]
        if not reg or -1 in reg:
            continue
        poly = vor.vertices[reg]
        # Keep if cell overlaps country bbox
        if (poly[:, 0].max() < xmin - 0.1 or poly[:, 0].min() > xmax + 0.1 or
                poly[:, 1].max() < ymin - 0.1 or poly[:, 1].min() > ymax + 0.1):
            continue
        sx, sy = seeds[i]
        # Check either seed or any vertex/midpoint inside country path
        if not (cpath.contains_point((sx, sy)) or np.any(cpath.contains_points(poly))):
            continue
        cells.append((poly, float(sx), float(sy)))
    if not cells:
        cells.append((all_pts, float(cx0), float(cy0)))
    return cells


def _sample_region_bivariate(iso: str, lon: float, lat: float, rng: np.random.Generator) -> tuple[float, float]:
    """Return realistic (prevalence_pct, sign_uncertainty_pct) matching the reference spatial pattern."""
    # Spatial baselines mirroring elevation & temperature gradients across Africa
    if iso in ("ETH",):
        prev = 1.25 + 0.50 * np.exp(-((lon - 38.8) ** 2 + (lat - 9.2) ** 2) / 16.0) + rng.normal(0, 0.36)
        unc = rng.uniform(2, 24) if prev > 0.75 else rng.uniform(22, 46)
    elif iso in ("KEN", "UGA", "RWA", "BDI", "TZA"):
        prev = 0.72 + 0.52 * np.exp(-((lon - 35.8) ** 2 + (lat + 2.5) ** 2) / 28.0) + rng.normal(0, 0.38)
        unc = rng.uniform(3, 28) if prev > 0.55 else rng.uniform(28, 60)
    elif iso in ("MWI", "ZMB", "ZWE", "MOZ"):
        # Strong positive magenta-red inland/highlands, muted along far coastal plain
        prev = 0.78 + 0.42 * np.exp(-((lon - 33.5) ** 2 + (lat + 14.0) ** 2) / 38.0) + rng.normal(0, 0.38)
        if lon > 38.5 and lat > -19.0:
            prev -= 0.72
        unc = rng.uniform(4, 30) if abs(prev) > 0.5 else rng.uniform(26, 62)
    elif iso in ("MDG",):
        prev = 1.00 if lon > 45.8 and lat < -16.0 else 0.42
        prev += rng.normal(0, 0.32)
        unc = rng.uniform(5, 28) if prev > 0.6 else rng.uniform(28, 64)
    elif iso in ("BWA", "NAM", "SWZ"):
        prev = 0.62 + rng.normal(0, 0.32)
        unc = rng.uniform(6, 30) if lat < -20.0 else rng.uniform(24, 52)
    elif iso in ("AGO",):
        if lat < -12.0:
            prev = 0.48 + rng.normal(0, 0.34)
            unc = rng.uniform(14, 46)
        else:
            prev = 0.08 + rng.normal(0, 0.28)
            unc = rng.uniform(50, 86)
    elif iso in ("COD", "COG", "GAB", "GNQ", "CAF"):
        # Distinctive pale muted lavender/mauve high-uncertainty Congo basin
        prev = rng.normal(0.05, 0.28)
        unc = rng.uniform(54, 92)
        if iso == "COD" and lon > 26.5 and lat < -3.0:
            prev += 0.52
            unc = rng.uniform(18, 44)
    elif iso in ("SOM", "SOL", "DJI", "ERI"):
        prev = -0.32 + rng.normal(0, 0.35)
        unc = rng.uniform(32, 74)
        if lat > 9.0 and lon < 44.0:
            prev = 0.58 + rng.normal(0, 0.28)
            unc = rng.uniform(12, 36)
    elif iso in ("MRT", "MLI", "NER", "TCD", "SDN", "SDS", "SEN", "GMB", "GNB", "BFA", "NGA"):
        # West Africa / Sahel: rich deep indigo-purple / royal violet with low uncertainty
        prev = -0.38 - 0.26 * np.exp(-((lat - 13.0) ** 2) / 36.0) + rng.normal(0, 0.30)
        if iso == "NGA" and lat < 8.5:
            prev += 0.38
        if iso == "SDS":
            prev = -0.45 + rng.normal(0, 0.30)
        unc = rng.uniform(2, 24) if prev < -0.25 else rng.uniform(24, 58)
    else:
        # West/coastal Guinea countries (GIN, SLE, LBR, CIV, GHA, TGO, BEN, CMR)
        prev = -0.28 + rng.normal(0, 0.32)
        unc = rng.uniform(14, 58)
        if iso == "CMR" and lat < 7.0:
            prev = 0.04 + rng.normal(0, 0.26)
            unc = rng.uniform(44, 80)

    return float(np.clip(prev, -1.98, 1.98)), float(np.clip(unc, 0.0, 99.9))


def _bivariate_color(prev: float, unc: float, fan_grid: np.ndarray) -> np.ndarray:
    c_idx = int(np.clip(np.floor((prev + 2.0) / 0.5), 0, 7))
    # unc 0..25 -> band 3 (outer saturated), 75..100 -> band 0 (inner pale)
    b_idx = int(np.clip(3 - np.floor(unc / 25.0), 0, 3))
    return fan_grid[b_idx, c_idx]


def _draw_fan_legend(fig: plt.Figure, fan_grid: np.ndarray) -> None:
    """Draw the iconic 60-deg bivariate semicircular fan legend in lower-left of Panel a."""
    ax_leg = fig.add_axes([0.042, 0.380, 0.210, 0.212])
    ax_leg.set_xlim(-0.70, 1.06)
    ax_leg.set_ylim(-0.10, 1.28)
    ax_leg.set_aspect("equal")
    ax_leg.axis("off")

    n_cols = 8
    n_bands = 4
    th0, th1 = 60.0, 120.0
    d_th = (th1 - th0) / n_cols

    # Draw from outer band inward with crisp hairline edges between cells
    for b_idx in range(n_bands):
        r_in = b_idx * 0.25
        r_out = (b_idx + 1) * 0.25
        for c_idx in range(n_cols):
            # Left (-2) is th1=120°, right (+2) is th0=60°
            t_start = th1 - (c_idx + 1) * d_th
            t_end = th1 - c_idx * d_th
            col = fan_grid[b_idx, c_idx]
            w = Wedge(
                (0.0, 0.0), r_out, t_start, t_end, width=(r_out - r_in),
                facecolor=col, edgecolor=col,
                linewidth=0.25, antialiased=True,
            )
            ax_leg.add_patch(w)

    # Subtle outer arc + radial side borders
    arc_th = np.linspace(np.deg2rad(th0), np.deg2rad(th1), 120)
    ax_leg.plot(np.cos(arc_th), np.sin(arc_th), color="#444444", lw=0.35, zorder=5)
    for t_deg in (th0, th1):
        tr = np.deg2rad(t_deg)
        ax_leg.plot([0.0, np.cos(tr)], [0.0, np.sin(tr)], color="#444444", lw=0.30, zorder=5)

    # Prevalence tick labels along top arc: -2, -1, 0, 1, 2
    prev_labels = [(-2, 120.0), (-1, 105.0), (0, 90.0), (1, 75.0), (2, 60.0)]
    for val, t_deg in prev_labels:
        tr = np.deg2rad(t_deg)
        r_txt = 1.095
        ax_leg.text(
            r_txt * np.cos(tr), r_txt * np.sin(tr),
            f"−{abs(val)}" if val < 0 else f"{val}",
            ha="center", va="center", fontsize=7.8, color="#1A1A1A",
            rotation=t_deg - 90.0,
        )
    ax_leg.text(0.0, 1.23, "异常率 (%)", ha="center", va="center", fontsize=8.3, color="#1A1A1A")

    # Sign uncertainty labels along right edge (ray at 60°), compactly hugging ray
    right_rad = np.deg2rad(th0)
    nx, ny = np.sin(right_rad), -np.cos(right_rad)
    for val, r_pos in [(0, 0.99), (25, 0.74), (50, 0.49), (75, 0.24), (100, 0.0)]:
        px = r_pos * np.cos(right_rad) + 0.038 * nx
        py = r_pos * np.sin(right_rad) + 0.038 * ny
        ax_leg.text(px, py, f"{val}", ha="left", va="center", fontsize=7.3, color="#1A1A1A")

    # Rotated title cleanly offset so its axis-aligned bbox never overlaps 25/50/75
    tx = 0.72
    ty = 0.34
    ax_leg.text(
        tx, ty, "符号不确定性 (%)",
        ha="center", va="center", fontsize=7.7, color="#1A1A1A", rotation=60.0,
    )


def _draw_africa_map(fig: plt.Figure, cfg: dict, rng: np.random.Generator) -> None:
    ax_map = fig.add_axes([0.042, 0.365, 0.495, 0.620])
    ax_map.set_xlim(-19.5, 53.0)
    ax_map.set_ylim(-36.2, 38.5)
    ax_map.set_aspect("equal")
    ax_map.axis("off")

    world = _load_world_lonlat()
    fan_grid = cfg["fan_grid"]

    # Render each African territory
    for iso in sorted(_AFRICA_ISO):
        if iso not in world:
            continue
        polys = world[iso]
        cpath = _compound_path(polys)
        clip_patch = PathPatch(cpath, facecolor="none", edgecolor="none", transform=ax_map.transData)
        ax_map.add_patch(clip_patch)

        is_white_country = iso in _NORTH_WHITE_ISO or iso in _SOUTH_WHITE_ISO

        # Choose sub-national polygon scale to mimic admin-1/2 granularity
        all_pts = np.vstack(polys)
        area_span = (all_pts[:, 0].max() - all_pts[:, 0].min()) * (all_pts[:, 1].max() - all_pts[:, 1].min())
        if is_white_country:
            step = 6.2 if area_span > 180 else 3.2
        elif iso in ("COD", "SDN", "TCD", "MLI", "NER", "MRT", "AGO", "MOZ", "ETH", "TZA", "ZMB", "NAM", "BWA"):
            step = 4.5
        elif area_span > 80:
            step = 3.5
        else:
            step = 2.4

        cells = _voronoi_cells_for_country(polys, step, rng)
        cell_verts = []
        cell_colors = []
        cell_edges = []

        for poly, cx, cy in cells:
            if is_white_country:
                cell_verts.append(poly)
                cell_colors.append("#FFFFFF")
                cell_edges.append("#CBD0D5")
            elif iso in ("MRT", "MLI", "NER", "TCD", "SDN", "ERI") and cy > _sahel_lat_limit(cx):
                cell_verts.append(poly)
                cell_colors.append("#FFFFFF")
                cell_edges.append("#CBD0D5")
            else:
                prev, unc = _sample_region_bivariate(iso, cx, cy, rng)
                rgb = _bivariate_color(prev, unc, fan_grid)
                cell_verts.append(poly)
                cell_colors.append(rgb)
                cell_edges.append("#66626C")

        coll = PolyCollection(
            cell_verts,
            facecolors=cell_colors,
            edgecolors=cell_edges,
            linewidths=0.18 if not is_white_country else 0.28,
            zorder=2 if is_white_country else 3,
        )
        coll.set_clip_path(clip_patch)
        ax_map.add_collection(coll)

        # Draw crisp outer country boundary
        for p in polys:
            bp = Polygon(
                p, closed=True, facecolor="none",
                edgecolor="#9A9DA3" if is_white_country else "#5B5962",
                linewidth=0.38 if is_white_country else 0.42,
                zorder=4,
            )
            ax_map.add_patch(bp)

    # Small dark-crimson coastal eastern patch near KwaZulu-Natal/southern Mozambique border
    kzn_poly = np.array([
        [30.1, -31.1], [31.3, -29.8], [32.3, -28.6], [32.85, -27.2],
        [32.1, -27.1], [31.2, -28.1], [30.2, -29.6], [29.7, -30.5],
    ])
    if "ZAF" in world:
        zaf_clip = PathPatch(_compound_path(world["ZAF"]), facecolor="none", edgecolor="none", transform=ax_map.transData)
        ax_map.add_patch(zaf_clip)
        kzn_patch = Polygon(
            kzn_poly, closed=True,
            facecolor=_bivariate_color(1.45, 10.0, fan_grid),
            edgecolor="#504E56", linewidth=0.25, zorder=3.5,
        )
        kzn_patch.set_clip_path(zaf_clip)
        ax_map.add_patch(kzn_patch)

    _draw_fan_legend(fig, fan_grid)


def _draw_forest_panels(fig: plt.Figure, cfg: dict, rng: np.random.Generator) -> None:
    """Panels b (temperature) and c (elevation) forest/caterpillar plots."""
    c_neg = cfg["c_neg"]
    c_pos = cfg["c_pos"]
    c_gray = cfg["c_gray_bar"]

    n_pts = 440
    # Synthetic baseline temperature (°C; 1901-1930) matching reference distribution
    temps = np.concatenate([
        rng.uniform(13.2, 16.0, 5),
        rng.uniform(16.0, 21.4, 108),
        rng.uniform(21.4, 27.1, 215),
        rng.uniform(27.1, 29.5, 112),
    ])
    temps = np.sort(temps)

    prev_b = np.empty(n_pts)
    err_lo_b = np.empty(n_pts)
    err_hi_b = np.empty(n_pts)
    err_lo_wide_b = np.empty(n_pts)
    err_hi_wide_b = np.empty(n_pts)
    cat_b = np.zeros(n_pts, dtype=int)  # -1 blue, 0 gray, +1 red

    for i, t in enumerate(temps):
        if t < 21.4:
            # Significant positive shift at cooler highland temperatures
            m = 1.28 + 0.08 * (21.4 - t) / 5.0 + rng.normal(0, 0.36)
            m = np.clip(m, 0.48, 2.35)
            hw = rng.uniform(0.55, 1.35)
            prev_b[i] = m
            err_lo_b[i] = hw * 0.65
            err_hi_b[i] = hw * 0.85
            err_lo_wide_b[i] = hw * 0.92
            err_hi_wide_b[i] = hw * 1.42
            cat_b[i] = 1
        elif t > 27.05:
            # Significant negative shift at hottest lowland temperatures
            m = -0.96 - 0.12 * (t - 27.05) / 2.5 + rng.normal(0, 0.25)
            m = np.clip(m, -1.55, -0.45)
            hw = rng.uniform(0.45, 1.05)
            prev_b[i] = m
            err_lo_b[i] = hw * 0.78
            err_hi_b[i] = hw * 0.58
            err_lo_wide_b[i] = hw * 1.15
            err_hi_wide_b[i] = hw * 0.85
            cat_b[i] = -1
        else:
            # Null / insignificant gray band with smooth downward slope crossing 0
            frac = (t - 21.4) / (27.05 - 21.4)
            m = 0.58 * (1.0 - frac) - 0.52 * frac + rng.normal(0, 0.28)
            hw = rng.uniform(0.55, 1.15)
            prev_b[i] = m
            err_lo_b[i] = hw * 0.65
            err_hi_b[i] = hw * 0.65
            err_lo_wide_b[i] = hw * 1.05
            err_hi_wide_b[i] = hw * 1.05
            cat_b[i] = 0

    # Panel b axes
    ax_b = fig.add_axes([0.635, 0.425, 0.118, 0.548])
    ax_b.axvline(0.0, color="#1A1A1A", lw=0.85, linestyle=(0, (4, 4)), zorder=1)

    for i in range(n_pts):
        y = temps[i]
        x = prev_b[i]
        if cat_b[i] == 0:
            ax_b.plot([x - err_lo_wide_b[i], x + err_hi_wide_b[i]], [y, y],
                      color=c_gray, lw=0.65, alpha=0.55, zorder=2)
            ax_b.plot([x - err_lo_b[i], x + err_hi_b[i]], [y, y],
                      color=c_gray * 0.86, lw=1.15, alpha=0.62, zorder=2.2)
        else:
            col = c_pos if cat_b[i] == 1 else c_neg
            ax_b.plot([x - err_lo_wide_b[i], x + err_hi_wide_b[i]], [y, y],
                      color=col, lw=0.48, alpha=0.48, zorder=3)
            ax_b.plot([x - err_lo_b[i], x + err_hi_b[i]], [y, y],
                      color=col, lw=1.05, alpha=0.84, zorder=3.5)
            ax_b.scatter([x], [y], s=12.0, color=col, edgecolors="none", zorder=4)

    ax_b.set_xlim(-3.2, 4.9)
    ax_b.set_ylim(12.2, 30.2)
    ax_b.set_xticks([-2.5, 0.0, 2.5])
    ax_b.set_xticklabels(["−2.5", "0", "2.5"], fontsize=8.4)
    ax_b.set_yticks([15, 20, 25, 30])
    ax_b.tick_params(axis="both", labelsize=8.4, length=3.5, width=0.7, color="#222222")
    ax_b.set_xlabel("异常率 (%)", fontsize=8.8, labelpad=6)
    ax_b.set_ylabel("平均温度 (°C; 1901–1930)", fontsize=8.8, labelpad=5)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.7)
    ax_b.spines["bottom"].set_linewidth(0.7)

    # Panel c: Elevation (inversely correlated with temperature + realistic spread)
    elev = np.empty(n_pts)
    for i, t in enumerate(temps):
        if cat_b[i] == 1:
            if t < 15.8:
                elev[i] = rng.uniform(1950, 2550)
            else:
                elev[i] = rng.choice([rng.uniform(560, 960), rng.uniform(1060, 2080)], p=[0.20, 0.80])
        elif cat_b[i] == -1:
            elev[i] = rng.uniform(10, 560)
        else:
            # Gray points span lowland to ~1950m smoothly
            elev[i] = rng.uniform(20, 1980)

    ax_c = fig.add_axes([0.855, 0.425, 0.118, 0.548])
    ax_c.axvline(0.0, color="#1A1A1A", lw=0.85, linestyle=(0, (4, 4)), zorder=1)

    for i in range(n_pts):
        y = elev[i]
        x = prev_b[i]
        if cat_b[i] == 0:
            ax_c.plot([x - err_lo_wide_b[i], x + err_hi_wide_b[i]], [y, y],
                      color=c_gray, lw=0.65, alpha=0.55, zorder=2)
            ax_c.plot([x - err_lo_b[i], x + err_hi_b[i]], [y, y],
                      color=c_gray * 0.86, lw=1.15, alpha=0.62, zorder=2.2)
        else:
            col = c_pos if cat_b[i] == 1 else c_neg
            ax_c.plot([x - err_lo_wide_b[i], x + err_hi_wide_b[i]], [y, y],
                      color=col, lw=0.48, alpha=0.48, zorder=3)
            ax_c.plot([x - err_lo_b[i], x + err_hi_b[i]], [y, y],
                      color=col, lw=1.05, alpha=0.84, zorder=3.5)
            ax_c.scatter([x], [y], s=12.0, color=col, edgecolors="none", zorder=4)

    ax_c.set_xlim(-3.2, 4.9)
    ax_c.set_ylim(-85, 2610)
    ax_c.set_xticks([-2.5, 0.0, 2.5])
    ax_c.set_xticklabels(["−2.5", "0", "2.5"], fontsize=8.4)
    ax_c.set_yticks([0, 500, 1000, 1500, 2000, 2500])
    ax_c.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax_c.tick_params(axis="both", labelsize=8.4, length=3.5, width=0.7, color="#222222")
    ax_c.set_xlabel("异常率 (%)", fontsize=8.8, labelpad=6)
    ax_c.set_ylabel("高程 (m)", fontsize=8.8, labelpad=5)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.7)
    ax_c.spines["bottom"].set_linewidth(0.7)


def _draw_timeseries_panels(fig: plt.Figure, cfg: dict, rng: np.random.Generator) -> None:
    """Panel d: four regional time series (1901-2014) with envelopes & shared legend."""
    years = np.arange(1901, 2015)
    t_norm = (years - 1901.0) / (2014.0 - 1901.0)
    n = len(years)

    c_obs = cfg["c_ts_obs"]
    c_cf = cfg["c_ts_cf"]
    c_obs_fill = cfg["c_ts_obs_fill"]
    c_cf_fill = cfg["c_ts_cf_fill"]

    specs = [
        ("中部区域",  0.19, 0.04, 0.16, 0.50, 0.25, 0.25, None, None),
        ("东部区域",  0.34, 0.06, 0.22, 0.68, 0.30, 0.30, None, None),
        ("南部区域",  0.66, 0.09, 0.38, 0.90, 0.44, 0.44, 1.0,  -0.60),
        ("西部区域", -0.37, 0.06, 0.19, 0.36, 0.22, 0.24, None, -0.60),
    ]

    x0 = 0.056
    gap = 0.066
    total_w = 0.928
    w = (total_w - 3.0 * gap) / 4.0
    y0, h = 0.112, 0.222

    for idx, (title, end_trend, noise_std, band0, band_grow, cf_band, cf_end, clip_hi, clip_lo) in enumerate(specs):
        ax = fig.add_axes([x0 + idx * (w + gap), y0, w, h])

        # Counterfactual series: noisy stationary oscillation around 0
        cf_mean = rng.normal(0.0, noise_std * 0.72, n)
        cf_mean = np.convolve(cf_mean, [0.2, 0.6, 0.2], mode="same")
        cf_spread = cf_band * (1.0 + 0.12 * t_norm)
        cf_hi = cf_mean + cf_spread * 0.78 + np.abs(rng.normal(0.0, cf_band * 0.35, n))
        cf_lo = cf_mean - cf_spread * 0.78 - np.abs(rng.normal(0.0, cf_band * 0.35, n))
        if clip_lo is not None:
            cf_lo = np.maximum(cf_lo, clip_lo)
        if clip_hi is not None:
            cf_hi = np.minimum(cf_hi, clip_hi)

        # Historical observed series: accelerating shift with widening envelope
        if end_trend >= 0:
            trend = end_trend * (0.35 * t_norm + 0.65 * t_norm ** 2.2)
        else:
            trend = end_trend * (0.52 * t_norm + 0.48 * t_norm ** 1.8)
        obs_mean = trend + rng.normal(0.0, noise_std, n)
        # Keep slight autocorrelation spike realism in final decade
        obs_mean[-18:] += rng.normal(0.0, noise_std * 0.45, 18)

        spread_hi = band0 + band_grow * (t_norm ** 1.55)
        spread_lo = band0 + (band_grow * 0.48 if end_trend >= 0 else band_grow * 0.88) * (t_norm ** 1.25)
        obs_hi = obs_mean + spread_hi * 0.72 + rng.normal(0.0, 0.08, n)
        obs_lo = obs_mean - spread_lo * 0.72 + rng.normal(0.0, 0.08, n)

        # Enforce clean upper/lower clipping (matches flat segments at +1.0 / -0.6 in ref)
        if clip_hi is not None:
            obs_hi = np.minimum(obs_hi, clip_hi)
            obs_mean = np.minimum(obs_mean, clip_hi - 0.12)
        if clip_lo is not None:
            obs_lo = np.maximum(obs_lo, clip_lo)
            obs_mean = np.maximum(obs_mean, clip_lo + 0.08)

        # Zero reference dash-dot line
        ax.axhline(0.0, color="#111111", lw=0.85, linestyle=(0, (3, 3, 1, 3)), zorder=1)

        # Counterfactual shaded envelope & lines
        ax.fill_between(years, cf_lo, cf_hi, color=c_cf_fill, alpha=0.52, edgecolor="none", zorder=2)
        ax.plot(years, cf_hi, color=c_cf, lw=0.55, alpha=0.85, zorder=2.5)
        ax.plot(years, cf_lo, color=c_cf, lw=0.55, alpha=0.85, zorder=2.5)
        ax.plot(years, cf_mean, color=c_cf, lw=1.95, zorder=3.5)

        # Historical observed shaded envelope & lines
        ax.fill_between(years, obs_lo, obs_hi, color=c_obs_fill, alpha=0.45, edgecolor="none", zorder=3)
        ax.plot(years, obs_hi, color=c_obs, lw=0.60, alpha=0.88, zorder=4)
        ax.plot(years, obs_lo, color=c_obs, lw=0.60, alpha=0.88, zorder=4)
        ax.plot(years, obs_mean, color=c_obs, lw=2.05, zorder=5)

        ax.set_title(title, fontsize=9.2, pad=8, color="#1A1A1A")
        ax.set_xlim(1896, 2018)
        ax.set_ylim(-0.62, 1.06)
        ax.set_xticks([1900, 1925, 1950, 1975, 2000])
        ax.set_yticks([-0.5, 0.0, 0.5, 1.0])
        ax.set_yticklabels(["−0.5", "0", "0.5", "1.0"], fontsize=8.3)
        ax.tick_params(axis="both", labelsize=8.3, length=3.5, width=0.7, color="#222222")
        ax.set_xlabel("年份", fontsize=8.8, labelpad=5)
        ax.set_ylabel("异常率 (%)", fontsize=8.8, labelpad=3)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.7)
        ax.spines["bottom"].set_linewidth(0.7)

    # Custom shared legend centered below Panel d (box fill + thick horizontal bar)
    class _BandLineHandler:
        def legend_artist(self, legend, orig_handle, fontsize, handlebox):
            x0_, y0_ = handlebox.xdescent, handlebox.ydescent
            w_, h_ = handlebox.width, handlebox.height
            rect = Patch(facecolor=orig_handle[0], edgecolor="none")
            from matplotlib.patches import Rectangle
            r = Rectangle((x0_, y0_ - 0.1 * h_), w_, h_ * 1.2,
                          facecolor=orig_handle[0], edgecolor="none",
                          transform=handlebox.get_transform())
            l = Line2D([x0_, x0_ + w_], [y0_ + 0.5 * h_, y0_ + 0.5 * h_],
                       color=orig_handle[1], lw=2.0,
                       transform=handlebox.get_transform())
            handlebox.add_artist(r)
            handlebox.add_artist(l)
            return r

    h_cf = (c_cf_fill, c_cf)
    h_obs = (c_obs_fill, c_obs)
    fig.legend(
        handles=[h_cf, h_obs],
        labels=["历史反事实基准", "历史观测工况"],
        handler_map={tuple: _BandLineHandler()},
        loc="lower center",
        bbox_to_anchor=(0.515, 0.015),
        ncol=2,
        frameon=False,
        fontsize=8.8,
        handlelength=1.4,
        columnspacing=3.0,
        handletextpad=0.65,
    )


def main() -> None:
    rng = np.random.default_rng(20240364)
    cfg = _get_color_config()

    # Exact aspect ratio of reference 2167 x 1674 (~1.2945)
    fig = plt.figure(figsize=(10.36, 8.00), facecolor="#FFFFFF")

    _draw_africa_map(fig, cfg, rng)
    _draw_forest_panels(fig, cfg, rng)
    _draw_timeseries_panels(fig, cfg, rng)

    # Nature-style bold lowercase panel labels
    fig.text(0.012, 0.974, "a", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.583, 0.974, "b", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.804, 0.974, "c", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.012, 0.360, "d", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
