"""Standalone 1:1 pure-code replication of d00588.

Northwestern South America & Panama temporal phenomenon emergence map
with procedural Andean shaded relief (DEM + hillshade), Y-shaped continuous
diffusion ribbon, Lake Maracaibo cutout, inset focus box, north arrow,
200 km scale bar, and Chinese-localized desensitized cartographic styling.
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
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Inlined Natural Earth world geometry (from _lib/geo_world_110m.py, zero external deps)
_WORLD_B85 = "c-n1!*|Ob6uI#^@XELII8c5zZ$(CicWZA93K6Xcc$&LH(msOY&TngLUdsvH$tN{fi5{du&KfnCz!~guB|NQ4FW!ulP-Cyham+UKTeE&1Qmj7=5Ij{Ry=Xw7;e<OdFcNG01ujl)<`*~gKqVk%u)&Kr?`=4+ByqO<J$Nl@h(Ru&1Z0iNb{KbA>^_bV;t<Ep&JG;RB|Mm0zo918E|L51SzE*t;`&;I}LtZ|=<@rIht*4`P5A&7wh5gIAp(;-~|FquF=Qzj{u2G@&lU&J0s>q$o5B(mt`>DUa`E@?^-tH^a(;sC%{juJ%Q;i#x8<@9w=_AOe5^bbIKW}WTf9n08{jS-x=<C;w-`~w!`035(bqj;;VQXFQ;2!+0k9lot%(^`5As1?M?AGM1k1X>S*Zg~z_q99~)#lK?R=s$)vA*wSKL7n>*L=x2zjPT|d6GH%=QjUBGLTIludP4a7dh6i?vEVn_jLci%*ndHWuM=^E;ZNY`UqO9g64R%^^WzVdW&`ahSn!EdGlV^RWG?7Z8~SwuDe!dzhB+fyVf%ddHngOIWf&{WS>(tmuH)oy>#T|Io6HH8t!sWcFC?IvB&3CUFyv?C$9;dzg!=+K3sQXw{5}p{d$BJmm0b==I?siK11%@Ca|p$xOAp;W5%<sTO7Jjb)K6%-};W%sNGjSWi6a*qN~p6y8c>ab1=Gp$hqc8KeVhLnvR8TR2#^(^oIPk$-bQ*C=<JGWR3oaM?7@pR=M};Hl^ufvpj{4pnN^e$gCZ(?8-7+r%Yzi>D>?eDj(R_iaF;H&ZjtKiP@yE&e>WBy#CtPQoMgtVSdObRqkPpT3Oe+Hk;ca6I<8%vqusGxGty<;?^CktNgpH&7sSKo@>Y+GwfaQFFLf{zOQbp_2b1Jx*fG$*42u>UJ>qVKBs@P9*S`6bO7Z(*D#QbP8c2eQ9nbUyx8_B%LvEU{^PIy?L68V-z%5q3a)FL7I^R`FRAzGS4WdQRMb+@daTpW8JRP?{<?Cxhl%Wr(bGkz?S9jG$+)-B(amxk^3ZZ79I{VXUU%QYdHNg|8|eAa>jme1|Cg>k{g|~QWQgqshQ7MpV|T2V&^oV3j6rcjL1eeWa$3nG%LnSRCpCw<5Dqcjw9Ngw!_$^8JhtA|npv7_XWmcmw-vca-ma@uHs-l(i@vC@M?7qTbeWfRHm{fPalgJFW?rl8J>K9nZsr8^@GY9HA-~D)eh`_pBDDd#96WXqu35iqO;#~EvYPs`kGu{i)`7nd%gVz~65Y3IJt+(n$@Z7eQ$wVOd0C$>_t4$>Svyh|>;2h7K9$V*VY9P(Ad-y*%hug5J9C?#Q~I6G+@)4<-CeiwCplf^VXFHX-Hh#eJykhC)z45{Ag^A}G}Ob|Pjgq)+v_?eybjVi%DTzbBRb>}s=HZL_eS-F-2Gf(v=XxL)#~eUyKYuJ)_K}>8N;e3SI?RG7n=8bnUQR3W{-Qm4%*hnxpX(n5QP0zv)<Q6tKwQuC$65f){34hYy8R9L$hy4r)eG$>z%hr;-jonNw!2ouYhrA)Q?>Ii0^T_4motG`9iR5S7g_T3D7mJcY6Q6RonZgt#ujRaKTxvWcTBt`7xk=saUm9&Si$yj;6Xk&YT8YU~CRfGc#XxN%H!u{3D*$n(n%uvEKXaxYR*}U}(N+*aFnC6bF0RK9*g0EYDER`(>o&V5z^iA6wVGryhoU;644L%U)35(fp(<&gaXGr;Rr07quhygm#3ptVz;^Jk+B+HnX>J8Wfp1eG`$qQ?6tqw3c&~TbEH>uRCN`WM(!!=+u)n>pKs#p)thR)bL-M8XsAAhpmlnPL{@GGFS7?DMstu4)fC0&Yd!Q?YckfY+Fq+V6(HMTV!^r-!x)G<Se{@S*iwBX2sbKqf5_ilI=2dQuWMfX3dMP{IxpTW)q?=ik!;*c5TbG4!o|1@pi27EVlZ2`G9MjhDVs|#q%NLi`a0|b!L8;E>Q6^WdF;lOgI>F%TzGVA9fP&=Am%}<l#3SZW~T>%hr)x%_UI#d-%go!+ObtH`(Oow^XsCZIeTW<(yChK^~2nVWDM$i>`fj``4J(<6dCZ4m>|*s>U9AP8RcvZo^sIv4JBjx7)=3<*n&|7VgLydGB*>*E&TGj}mq59(p6UU&yt)8C?KCysUU!y+ZQuU*DvVd_D5=HoJZE{Bro0qBe-P;^+lw<hZ*XEwWTu9e^;E&HWm6(~G$yML`DrEyXl@$QN#Pj9?Aqg3Pp+73lS4PZ_U829D^lCTC|=19j;=DDJe`Og7n4WH^Vq`_)6j1U`)L)hv!MZ;b<~(g%aMsDuHrpSydgu<vUGCOT9)7)@3Z!QiSlZNG>c)3}!13o`hr$wMWWDuSeLAJhYZ3rv6m_KL|#C|v^#&A_%1fgdLT(AE~aOV};WWV`+9;d6;N+a_j2OwllcWC#%<UW9><TWnkW&Yf+YX?XVHA3+fjR<{@W5KZq+U5lotjed~)OYYvp3)x*HcLH{MpZbU_-l#Y;j<I;;S|KL3=eOuO;?w2ywzU@sz=>iv?ogGPDcKTTkeJ=wjACF_l@+wiz_e4xG4Y7BA^iy9^i}S>V4O~JVjkzTLJbhgxK43wR9|}EUKv|p!6aw;am{O7FCo9#9(m1uuawXRb~Cjuf7bg6OPDi?%`9KmWyWoTu3`Zz!$K0DM$hbJ$B%M5GfnPGT&feyYV|$PJyMfp#IPGyjC94KH3P}MoBLcT5l<Dzal|tl`oc@X6j@`e@ln^&u8!G7BsgRoB#aEpG3=?E28Ye|Pz3-7kpQ;_01kF@y?g{O2bqQrM^_I<5DAHgs~U^C)v(PJei~RWn3b}ggWOyV5AN0%-&Gbq%P~<bf~W>JMI50&!Lx9frz3n9b)xI?&B(5+tBM?=JKQLAd4u3EmyQN$yxrx<HWWLMM;VsOj$g;Fi4?Xj29yYHwAOpS0~NaL*#fjCheY?3&`|TTQV}2D{4<@7cDqa5MnE2Tu&^z)=HZ37i!AuR<9p$38vt>}(WyfdC+xXJA}5UY5fHdp5j%|(&@JNB^v$8yVeq>wg>#L7-3*<v|C=L)cs9~zDH7RCx_8Y4h{w?a#OZFA?IiNOL}5E@M-|H|=(`0J(51H$E~id#Gi%KOd$Bq}WDnMD@iqf^){8DnK~;5DFURaXM<I9DC6X~Lc+ELUtWY;a!w>T{0`FphX=r(>|Gb@xhHsP4W!>E=LE)+AKFf(EITMl}N?@P*Co<=Y7r0Z^G?ai!Sd%eolByr)#pca37l8V@Tfq*ywa9|_IcD2c<Lv6rV|NSb&T!KJrA69h#Siyj{PFqy9E^EJ%rUemU;Ulx`NPu>puM@Zwg(-Xfm&f$3|}NnUz%yswb$Ga>2VU+KFct_zG(&wx79dCU0WmDU3Mgv!8_iYd*6V;%wzPJKq+4-i(ttx#yzwyTRa6>%yF@!Kr)KxC4(n7Kj@f`akxvQe%DUPNeKT;V1j#gKK%R{XQyarJJEeRl>O<4-mFf=umw~$a{*6;f%m|~#QJwN7c%sbw|4JwXwu`v%<^fe)2`u>A6Lt~51y;GLB89Airqc1We?_yk2wnh1s9z%_QksWr=Pc-ph(8{K;Ro}BwZ{HVfR4YIl_nr0JjI(;Wro0RgwXg5{}Bu+v1n7rl=ir%!Bl(m4vS397a19y3qZDAR?&tsk{K7QQLCXB3kLXyw-&jHqp4H_@edrqxxx8JUUoO;rVtFXjih-4zl*ZSq<#4Ig+K;<ar>A!)Zo&gGuNqji?K#1~SgZx@eY)sQwg1-8Bz4yIYeINQk&Tr)JZeFSs%%pTs70*!A+}^@_Q9s(!9Vhn5nxJwIRCCqtyMIc+suHXU=?EOcD!v&|RT-Y9zRT|OO$=X~|Z9X|ivQ+&g-g6z<xEf~q!57=Lw+2IQ}zcppk4!^o)rXj**u??EsHl$49Pdf)$)6T|QI6U9k+>|Z*-6N>8%llqk=IqUvb=cf{d|rK22t*Ih)3^gw{Ev}Q<e37bP7omUaDE9w<`L_;22VipHVUp4PsDkU)l#Oe2N5Cg{VD@!xiZVpB)HCQtG+NI{I4E{Xi|*>)bBonp6!JMW!h53v8L+SlVHB$iwDvX=b<_CyTv%9(T36!x<Z>x?Ri9Jr~gI*0o!-(gPvR0NKIYM?&(p1A%~rkmmfz%M~4IUIz9R)^<10ocXCL)Wk$nXkBb@f>!-ZL%7R<F9x6d7p^T@HZ@=o%&v2GTv&S$qCID$W7lDlZDmAV7Zc$etYj`f5aqhdXQ=hB4>b1@XT-IX@s(UO5;<m^>j99)SZjrZut{l;=5FvL24)X`GdP2K~pX6?f?b{s)8+%7K!!VCAxM=G3NS3CHyDBK^^fuJ=Pzh*s$hW)>S$Uf;UUA3Hl}F^rCH57QSTaJ>LqwhmIaWGyuAtw4UZlQxT(gm90)MgFJ%HJkfLFKN!)-dnE-5kp3}l_+p5e|2*wyU?j&eUd{!)TwP=c4D47Xv>Zgp-)O~4XCPTI|9ILpp)=}56D=tCMlW;i!FW3K=jR`nm!m_%&V+D!?UlbzZfDYr*rhh2ij5UEw;r7XMQz$WQ$%NA~BF>~ZWSkb!zw{W1FgK-Q%v-mA+AV(_}S@QSaR<K!4^=g^~oK20e7+Qr#+f0m9g?ell$`<p=;A)nbya(3ZA>tf{kToN59l@c~Z~RYo(;wfhu!F843E{&*gBdCpJ2_aVq&Z5fo1-dX5FRMo>2=8JF8*J$6iT-ghMD)F_(ug}|08Rq_HK=~#7lJFbR%ayu%}=G*)T*IfNHX&M)70~$014p$W7qD*hGqj72$#UU)&=h^y?_hFH&SF7SRzq3v&ZC@qug1wEB+C?!4MFI@dRlC|fL%N{A6`n55tb_FUq_$YC#z{0?sru~Wh!0fAqP>7T^7PRgvHYvHk_y%RSP;JriT7M0NxBj=#qc=}8&B&Eb&@GCfAetSK+&5k@#)%_Qy%6Ur-R=)cuK%5?n3o56OlHn9NisSzf$7#XhbDVzt_Ceg3eh<`z27jlNUPxy|vIMLY6yIV%Oi@}FyJ!Bhm?`<ZviWmUu;Z(4*J6`hoONYKM%l8hjCm_@zr`m5OzOIcFW<k;n>Z(bs|%h`G&Y^i|3rAXI<Vr{eOCsTQLzSWkg(7dPtO20YHZU3m?pNY4he?TqcdMrslPgfT}?*S;Vw2_KH7(eF*S&+BQ1gEb_a-W^cXq<vcFAkFiz`Zchn7&aC!0cM0l)0-0NYshk=SjYXw&$H3$uQ7s62!KC(Kg&C%v-Gc0&sUi_cagGPcQO8sDsMa3TrXa?fl&B3!OX^g!Fj!Y766yrHG1Fn?=Nf!84bBPS3JrqM&dvhJl)!nqiX4080!zgghwx>u{(j_BS0WBVi69k@1#iJ)O?n@xNHF%iHwTiqq6^TnU-#@&XK+)O?*#-gSmb-nLjf#9>1odlFPI*L9FMCasgZnHz9X(LTX3+TJwWy7#o?sAWVDU43{o;(^m}0$lqsCC=ErRCHmIm3IM}ueJYnp93g;->f468M7?%NmR>ic<jDCQv<#nX79mtFhxT*KU>Z8+K|buDb;6lbebK*>0oN)5YYm?5!8!+A^;lrcRChx-8CaTI>I+mb@129yb}4RIiQ*)1}+31}oGp$^3f%zByT$DnhN{jfYBhPC>psznoP{|Oyc*4Vio{#b~>r5>)HxH_R$HZX$dr6yz-`n8c035o)gz9<|o=Q2uWd%ovHiX}M#?$AfKK`UT;4&a1&rGw`ZN8|-tz{lhfwL$;I%v3XGV1tA@Z!Os9_FQ`u+FXvJ5$yl&5CS<f-Y=1|mX0hG<G59iwu32Tz-lmZ2}%3aF^e9UxGk{isZ5JkEnm|E2&>4{tXses&by;x5J>nekOZqQvF{O|Uu|Jf6|*MC8^=Z<$ci}*tpqz@&gxFO!rau9*s|?%f{PA*`7pwaZz`em`4m$DSWv5u3<%h(gMrl|QB7~m5{Fj0m|CZ!yPKn|5zXXSiO(TG^`ubW(HfzD%WBz%qS@mTp0%DhCx#(c08%7NdZr4FRV8uQWk)2wg*hl!ouwg%<Bq|plrbV<zA(2%N%gV_539PRlw>^|9%~c;R0YYOqePQmcsP%J=t*<fwu`jd{M1=pat|vx!+V)2T09O%g8Y0ozfsFfWJQyQ&|PC@0Sqy_L5E|lm-$>q(j}oO9rxvUTpQu0=(0eaU2uBhM7<W{-!+8-y3(Z%OG?SWTZ!f(R2=t`s{=AW;=DIKn7XaoDBkmE&8*zv_z#$Zs-|ooL6%o&o#hB`QYm|XY;Uq<q}Z+4J+BG87Yo-CbtQ~+&EhU@$BI|vR%k>rHp>pJ;Nk7BUnPRM?qAgAm`|*t1=*hW4AdU=JI&3wl#WaX#y#`q@l=Vd^8B!0K7EuAD|0ORwS47fi2;myj{te+a++`c{QH-c)SVSS=Ni$&jt|M}2E#uxr3{b=DQLDE`MrrTAa%^wD9?hTiBDev#cGDm>;Di~iNiu^1P^@B*0p2L74j*kt{6@QcGXG96^igWl<rk6S5c3G{h;Y;{Z@vu8q;L@6SVg0DNj2D#T6e<%405d$eYhO)!Qp6#ZRDal{JK^?)6FCoWE}6ZS(y+&E_R1joQCz=M!11JSX=37s);Fz5E)PnK>1BUf<Mtj}^&CtSrF81M5>C!K;;w{JPjNywV^Y@M5fU2k%lxx_gS-Jf5QSe|g$s7jWE9nE_LISRLhnv}ExB<-pP>r!=XnR3mFzrM%^^^6>8NDK+#%bk7Vg6Rlf`#o?(oe`Yy!+oNzz7F01mxY!KK(R<1bYq`x~<S0p8jqUV`_y$=z!ni&0@imWlxx3yymDs%?y@{JMEX7=vvSi14wSlpO<F)C8%iXg$J6;Wc$<k7b?7XQ3mpbK-c(YoI?kR#5v}$d6(OU9F^<5d-Z@<hXTxU%^w`y775_H;XhP_%b{<lxd@&?s|6ud7%yGh8j*6Xh~|MO;j;5q-^EVMUNk!?>{I<m+!TSgJ!!sccDp(zkKjOJlHaCX?Ud2IzQ96TS#QIEiDx-)wyA*4Zsr~$As5G=!u<|i_>Kj2`uk2N!T8OI+k3b-Ia!9XT60f{CG3vp~MA>##pb7DSy{aw;vYp3?@kpdyCi#Cj{ZPjz6>rnpf-Ty9&*w1^_50N1l2Cf}ehgq$rwrJ>BpmeXoYOq8?vrwxU&KiM31=bf(n8^@ZX9Yx&d7_s#-^L1~4PX+I|5rW5Uaj`Yzw41uf)K4fGi~62yrh@{lO|w@lyJB_R3Y%3AWmsm=VCrkcd#+nAJiZXHLC@+Q-dLm0$E%(j4RTZjO8#TQZFH<VWbg$$-qH&6@TOeSvTA0u@Xv*D8m$zQ(N-zQ1CXRXc!*60({Ex47mSd=bMXO1JJKIfCq{n!y~fSIx$`%QsFcDnncwve~Uk1q?fw6!bx$-5`~HOSg|`N=z=hF?<jQ909x4`%Z2_TC0sn_Njt8fJQ(>n=DavfWghBMDr%Kx!2)87%5B47QH&QZA;p9v$`%s-&Ov3VaV|&l+>&#8%(Iqfp_Wa`volPzIlg_fAd4(%9!9i*$*#aK+C7hQMiEm1@PeG0%Rbobgi%}imRKOQ94wv^!;Kf^_~>T#VuGf=hgW|gf!oO6LYxV<8bNGBVL>SZGS3$^rO5f!E7s2?0!c1Ch$IWgE{_XvBr&Y;tmtifs)-@j0of)7{SAw;ZLggUiZ!oCgNjl~Z45^&q0(wN@-0=gA@~v&hrBqxf`&>p0MT>pQHN+$N(cN9emX4bL2VL<ug*+vBDj3Vfll6q6U8rZBov-oJN$QJN6jVMofKiKq-s(jD6qxZpK%UW@T&@(l$0F;*<8Un36e8<)Y)v2CC_cQUWrc!iQB+7_n@I?;;)x=v%BGLJF1nBg4|VgZ5~ZX{_*aM4%f9j@EtG-tlFkjmswv0X~NF$gd@mKD&EQ0uYh8P#vwBEAQ;ic$)!f(qM48)2-EP)lES84vLI`nP&kPV4kS-nu{w72p#MZJe6LUv)s$A)H>b0cMOg9lHN?0mkrfPB&=Q}YY{^z#g2fFZfo>F8mbYM0W<^;gM(Tnmm)Ppd`eTmhQAInjcC>9ZrDZt|t_D@Zc1ogG6fA-khP4>(;l4P#i@8Gz-snQ?>Efp81+q+uu{p_Qcj%=s7>P~524Q!>kQkA2_-=>~H67K2kHVHD|Mo$$B#dPI{8*b!HQnlY2V;rjW);c##An3ikSDk2;);?SY)Z5MdQ2lQ#qF7k69fvJL`lSnH+&z*aZy|->cNI{4u!BUe)=M8j|m#J6R9sA1eB*YUpIO=95En3IukxPelc3q&i-(~9i%|%y^Ov(*!B6tPkPVi*85{r)5@tBip0D#kcYIq*6DxY4?v+V!%Ip$cAgrB@5@8ii(be?V5Q45Jd<B7GS26p^-;%m^vCsnI6IU_zWi`uW^?L=MXy8|6lSc>W};MjjSI8-&WG|qa_(b+nJ;-2xi#Xnh!(Z()1NX3?RNM1!JaDtBs`MU3<e~xT3g)f>hHe^|EP`I{i?CvjNfpCM_=&PjHp+(sL?4N-BTuOLBb->*<-RY(jvFMyr)n9=n#zUyz(04s118kp6Jyi=KA!NJ)R%%=Q}ll<+kc$Lqpv&qdFuA2pM5vY8#M!1FuPJ)y(z<IiD@~v^#|qN5wk2AI3u6;o6eyPs{^MUG<NtAVTVVGQ0EV@uYYJZ7Dh$&L0MW0k5HTagGWFp{6LHdXF7_Am<xJVKyMoydf*N<|V&Y^LGo}Ln1R^3e<8XbT*K4O{jkwNv|0AnnFsMnLRuU4?8j9=j5n##G0ULOi#Uq2Y>x89xxvU8YjrHJa$tJd9Mnvs0VUYqudb@X2GJEf~9LvrTU8@6a8EaA5_cWM?oWQZRBiHph>1l2jY!0by@G1w8IFQ$zf_)%K<CAYmmpwBOWGmNrU!c-s%oD&6fLMs7_}qnbRzj$!LU{tyCCV=6rb0tZ9`t+3069wfNGW$*p#;Z!+f{3u**6nPdO%r|)8vjw49EPWiw>rUs=@oK=qt9_GANAlKTqCex8%^<>#=noQ~sDUJ>NK=B{diK_QBUKMN&n!4&5AZw%k>y6T0&vUyV(kGBY0b;FJI4q~_`&;!2X2NZ3k){tr@{nkOj7Guw1xBE^J`@~6XQjc3A0V8qv|-;dP;f$cVoyaQ5g<4^x3V#Ry<4DvU-`GBR9)c=4}7@>9JO~>YV}%*fj&ib3AW-X8b4+7&?8HIAn=BIKCGnww|~9yf*lfuqzm6XY{ZXFM7t_IfQV$_tFH!Up}NWfbtB@Q>&DN`Yq>eg%`irX&i*PevQ1Br&$2MDm3D3>1kq6W2oY4|V>Bp`iKFZc^(<RG&9fVt7{!bRz_nV_(2S8}g<1#%<zR0QS)p{^okHcF=Zbnd=e<Tw5MX3j83akhn!xqysCU6s0X=x-0btnzx>9K8hlc51TTXBf)AQn|Ge(+{<ofhMlU&>2$DzGrrYJb{=q)dkQUD#D4<l!}rf3ggy&WbT$51m@OcbLyL7^hcGBQG(^}sME%UOfsB~$_r!3asO6ArevK7&<4V+ulI$w>P~;YaxK>Mre%NEhR;H6>rZ$?}@umT<>Re*Qqbq{^tSO}pg#72@T^N3RR?D`+iVV(E&QPXVif8UcIV9`OWL;U)aB<NA=5xNMwOWZhRIs241{AtB%9#x^qHF4!EonUZcF^oeVl?V=|3vjCyTWK}n>XkftNc6448-yVq}$)Q*PZgatEu8|6pLfR<TxrMSjWX~f9&IzV{>UuyqI2rO6l#Ch(tQYpHMkhf%A_?D+7IaEeNcJ?dv_|Xwo0u$8nRIfCRuh6{@py;Rn4*vYHBC5pD{*#G_;l5COCI}1fEjXG^g{0<6o<{;cO0VpLwLJ~4~vozgkpRQX-dI#f0N~OKTyj%qix_>r$Cw^PYSw%SXiAyV-914Q5$FE2NE^S$Y5oAimn-(l|UB_;ld~o>@EjG5pPBSLQYbN1R$wrWQCp<#Vu~l`^Ca&6Jje_ys#idON`<?d#+$(E3YphwO1W^`E@PUqMty%>4FVPQA&<}sFKMUhQDF*QHn&HM^h4#UxCT2rSL&vrTYd5ib4@=C9GH@SOS0rN5p;rQZgXx3w~1;nS(R1Xh=%0x&QD+0)q_Gy1VkF%AvmhpdCuCZ5V71DbJ+)2OyG{Q@<j+3B)duvd!68K$bXm3FFcG=x4Aas#YMww<C%RGN^<;XM07a>6v0k`!3^)oRZRkOzQG~|5;+JvrgBF0m{4*)|T&}JS-K1dvBoDqBy-3aAPXGoG4L*GNA=_TTcE3i951p6;xj978U5Rtr#(DDG~qlPL|3YLw4`QgUcV&tcb8jp(jdCl{EeVsZ`hMefx{TDaY0sO3PVm(khfolP8CxNE?o>J!ShNRYs{Oy*>f(mhC&6a~=RDR3c}GPa6RJB1h~ofl{b`Z8>klu@{EZ$C1kzbcN`|!A}+4WI8-SS-{grvJ+HZvSpJsAzIwXvq>^p5&dq6xT#n)t+B6By8GgJ2fo1I)`Y^C)21Yoy3}_rr6NOBVQB0;1cpmirmF$dwd^=l7~JgT66i@FoZSuBz~j)}g#tOVX6fbO_!A`B4p1C3G}H?}<%D~)j7T3^{1LRrl4H7tLM;Q8W-u8U!bDjT!j4WSVRY!2fagD{M{vjq`2O?1*AahiB)($NYCB)Z>nZ;E?X5sFZAnr+^f_v7_ER270%Yb_?<~=rDpQ`YN6CUTF-ikK&e%D7P{f+lV^Xo{i2v#{Wm29pjfz9ouy`CQXFVRu&mxiI_V|ee(O)6pUn?r7so39!Gt453d4ykkL^_L;CMIL0LV1DYLEWNe4U6WE#Dp~0{rvuq^opBn<Fv+I41NV`w<Gfy0pM%G2ttJe4mc?Fj2jTq*M~GoqJE+t%?mM=vjXpfO$>l`iAgNRTw$xL?rO-AAPuFaP8G};_BL9t>;Zn37l5Y#RmIuf17$Pyevfs?{w2dd7R|n;g9+*2<>_QDR=jxOW0B&Y{s#Qi?DSsBhxdga;yB%?cMm>P^GI%wEW9z}9KIcv+sv}!5t$80@)E$z0s5fF<V=m>{!1w2avX*QF2X-hn;{qHGWq+KI`}=BpMX?`BS2BjB7pACvUR)P3I8au{NS&+A<(t9Lh%n@zsRn;wq*$jh5a>LNi-2~98R|u$L50f>|7U04yyuBpWc3s&l@k)0Met0lOV}54?nNNnJ4{YJgCeA1U~%f6HTe4k$9McYI4VkrbvlU)*f0<_QgzcaqXK5^H`MQRa~$L<D{wrlNH(%*fq3{?vJnkE5mgg?S2I5!C^g@yS9Yn``_LIa6GcI4`tE_qMp3*V~o~(efz%VtIf}6FN*T=KYKJ+H;}@Xu?70-jJni^4ozr%Qp%kv&@ysX(-vK_EYe_9T5TS>+{Silg3mVEP=i^$ha{yqc|@5+ccO&JbcoYYRg!B&2nf<(D01l8XS3ZFV_jPojcX5pv0^6$>|a431iYkeFD=va%CGKFU45j=57Bv;|62*Y-*vy=hvl%4MbtQZNUpm8c*oHHNwBC6d&r@1+F}za%N4ZEgfubGjT$iFs%v>U?PYfja5Fy7Mj8c!9+TmmpZM=L-{cc#_pRne9vEB*>xn%2U-FhI7~9K(IGWfDf(xzB`S9i6CjLdk*wLi*-I|XK7;6B@-btN4-!)t|YhGEA{mY@IobwY+S<G6gDOIHN?tcGmZCF0Wf}*jvASgMR3Pq4!3v|BlsJXoO@HrDwo*a#qd2NsMM}3{oAIY;R%l4GS;VgcdmFlxFpRZu^o5B0@`<lbE&Y0lZYB~gFrSCbtnd1z%siHvL+7%yvUD?D=x2Ygg$di_{9iXd_;dCuisIBZzSxG%&zX^cY?>PLRN5Q!J(oX2s?sz4XEKg)Odk01WNCgyafx#LjL^~D>R;W7ID<<GVwRAUMWsh7gc}_f%Hr|wkRQINMYLc_K@*bk*E`}bJfYxa%bp9=|^6Aa;Ec<QT50IK|Cbz8duXWLtebip4L{=eOtaS>&&mj?10JIq)Kf$JG&%kGAuj@69lI9HVb?3hchTqGir{qqo4pWSXiyM?nVWyEhGeBsMdM<&asH?9QII(Nj9MMNOE4EafIHma5L;4A3>I5ZBboEM{7K+E!{gz?Wl|6e#l#|d6Bwf1~-;q)C+{R$HBshX(<A0V-%RE6kYmK97P0dVig+1JS)oPnyuf=q>LGht#-nH0D5P}4_6AC+f-%pSTZwhc6klLwMt#M`XoR$>%mMbNEosSY!&2)EQ(Iw#!D6LE{?VR{UiPY1P^eWVuS|}y@C9-LOn2H&B4S$-hfg0UdY%vJ!V@=&h@j}K-|4q&M6c@Sj#lTd=gF(e+BwZnQ7)R$f>DbWfwR)a(6BIk5C0dEP?ZeuUtM}I}M2^O^)yiZjPK54&t`v?J|MQ75Vk0TQ_n=NR3x}Ow7mMCieJXgBXDZ$Y8OR3lU)YWcq97D4bsg^?0+>`6dn!hr=-_ZPKcF6RNvdJpOp17}?&TW^6TF?bzuD3;pO3pFP=I>KX1aS~5ZG!y9lC~OLXATy4w<Ar*0$*5n?yYcq|X5i1bTDMxL4y&b&!VbNp}?CM7Yj@&CINNtwb6h6SOUuCn10~Q1yy{mUKkN`(YfWZlSF5yayEf4-0Jwn(ox_4P*-xZK~cCmRGgf1|%cF^3I?SH<QRfYC^UCBGKn;uc_5|v?)B0aK&2#jq`#<P@t||03In&q*_g`Ldt>sSZW*eaF$%pds(t$O0*To{}mS!Lm0N21S&%Q*s9Fj;s({D)wv5UbXV<cE5S$i=9RID33L16T`eQ`_M61zGrX$TRuiIGuxUp3qK6h?x?bh;AFFn3Hv67edDL|=)CrjXVFkelXrWn0M-DKn12Mb;%Wi1O;g2`#Y+GtW#}QI23B`@(uq`R9*C=AtZ+gh1bV#$+z~8MOh$qg-UA8N<xKtf)Y-dUslr4<6M&ef-BmhkwTC82Y-%X;agD#4TF*K-k=hT9yDsa&ul=Wi#6=MIg4!T;W(#c`mC5n$>Bu*8t5lZ|scJX2$3l#T#x~F_<QtJTTDUgeDj2_*Z9&*lgqr^I;C$0d^#(E?o@(a48L?v$sq6idS;HstO1-R(}MlnEl&8y2@g!x~xI`1t(=df<b%`6#j5m!r)_(+Jm`HueQ-dWf)DA1>NBWzhv9_a+zmEPio@c2(<RvGD}Ku<ruU+Df+4Q2}X{IqboS`#teToM%O0m=)V1)2$&pXMbK=!afGGcldl9*JMj&;`gteTi=$MHzm!K`ED78SFrcdcszOdmvAWqMb%{bj5mrg|KLSX-<lreV)A<K<|dP0xnWRagg@X+Z4%1&EzT6({0WzP=Y@kv{Cpj;FG{R6Y%T>WHmV0SJeYjYh9B1YH6jeqq4)YiY{bPym1Pn9xmG+BkTNaS3QIv>h`W}sbg#;y|kN2OOoybz%BsX35#uO7<cwhXP9YhV=33XK%S30TF*<>#4wvXf8G6k4f0lU?C+E%DL_;UwpsCf4gqz|TLHM6Wcj_^$~X1%R0p`ID#4pCvJ<AEzZ%LZ)l^6pDG^VV9UJn5cY28FaH?RG;)ZD>uBQ13hf74qL^PAj=7f%OWif{e2FM1#td>cwN_D~NGgNaa`t?<X(e{vxJhqSljWeF?%{9dS7{6Ut6d{LCGGn)AGm*m%lsE!4l|AhYtU5uSRu2J2h-4lCb~NXDEpf6mb?&1LEq8a`qRcmr@U9ER1r7D&TH-e!<q7+}&IfI&)nzwV0g|u{m|C6(rl@*4ex#yRl3HO-0%Woa77CXwpoLs6d_c1<<QREPRSiB}xGSKK0)${|PmJrBa~(EBcF&6Bol=Jq-hR*yoKUF7=>ViiaE-ZZo>XoC5D+S(c=c9sZ33;6`a=X9i0;8T3Y_f_Qzogh#Mf-7U0+ZcgmbflOgE~bsJ~+=EI|gIle`o?WUQ+8I;;VTcq!?yp7my0-Y7_a-(4fPeR_h{KPd46A&=|<a?oB0YU81DvZbz;Wg~>K6Q!nv)M_}#tF~Pdpffb&#vuNXRxs!zBPWWHW5iiqpg<<x7lhaA7GU#Ysei~pNm5*i^mUCZd2THpB|(2_DHQC*UNdWw5`O_H92NV-fZ)XHPx1SAH@bW{rHNnLjYG%!lA1l6rsjhJ$srMfwA`9nJ-g6R^V2yv78P$M)V;{bSE<D)HgH*Kh;Q;_^?u25ZjWLhPz*0m-8stjhorQ{P*GKrwm#)gozD9e=K=8nLq#t%?Tbn4>YxW=)$~Z_NRL>k<1#<1diCo!nX`KoX76=(R<T`L%NjAwv(4;Kcu_+z6nJ0R`FCs74l-fq8u<=}_Rv}O@fE}7kRC^3dwrHS6B2224MfW|&t@yr5${3c5oG8J5`46EV6=BXq*_cP$Ih!MYtel!y9*&2{v_x4lqhA&HsHWU77j*Xzat>&_Gi&a+c?=Ix8QJkQkWgv#qYoTB&%?i)D7?RQlbo~MrWU5T|;Tgcb5Y+qV!q4Oz@$N8H7pW=3-q<Xah!5xg90n5_}pYWNVrb>(whdoGF=$zN~FAdp1Kb04eOBvg{KBz&<zwTi5{}0V1fmso<lOi0m9?EZc1^9h+;k()Jrx&!~)FSLN-h3fjE=Skr7o5z5YCGH%Ucz8*p79?hveRH*SBWJ1xjBJsW<g%J6EBjAVTAYS-#qM-Xpc)De-mzMKPxJn9gfszhZar7k@hLmJO)`$K2<xe38Y%6%e4z84{Dfxj$73d|N1&~s`M9sA)Jt>DoyHfAtO9}G@5>^aT4M*MycZ}r_KmGbn`Os`t8T(6%Hso<(F1#SosNmgKGwRLJ$UQ_Cts><6;-l63?>*_aqL_}<V=kw5u9)6lb^zxL0Rz{yAR$)c7|~Pu^s_)%+mzod&^nXQo$N?~>L7AKD+M@Y5&og|ud|*+u_cavU5RXpnx-wWS~;Cvxo3H9yq@s7f|`<hBnB8txx*U2`}&8fOWby-+j#&>m$6D9T12*uladVDU5qExS=gnJvl(HaL;&M*!zP2LaE>>Lihhce`tQXoqr7j*{f|dk1;3~=E9#{hcj!qN1<JarG|ME7tr_ZNAF2-4=bt`_nDzu9O4KFgSwhiT@4g5*AgM`OR_t6*O_T>0D>GdN^PEjB+v(yJ9&gD0U$2<AaAAQCLFYMBAvvyjAuM$R^TJRuGhe$-tG;oTNi%hhH4OjAFr0JVOUY#_Ks;du9(M01VNfeQn)-$6MaPnr7{I+7uL(&Y4eB%0x51LxhUDW#<yzuzbUI7e?xuKpEA-Bjei^4m?0cHAo^>on&ftdV&hV3`YCl4aZI`_JQRlst7H!Qk-x!!01%!Yi*;%~8T?TcvxnKNq0;b4=+}+Rt0m?v0$RelgbYuo=oUauX#c+CiP{aZZa8k}58LVB8zzTG9hQoFbP&AHo-aG<quCN+7swZ-y-Y;0yriD=fkZqxV<=HI#Xw&FqKU8Z_)=Sb&u95V0YE=!nHH$6X!B;mli*U50Tv>tJk|_v3>g5RuFXZ3t&U3)*QO{LkcAm7TIw{!0mq2te9I0om1p3$kJb9*|J`hgI;-5QZoIV783W^+#ke%YqHHbmQzHOW!p}N&nU&jx8GWEFNRGz;-3cVV7M>X{n=Vv{i!+?;da<<BgfH-ztj-n!nyMr$Jq9@ZJ@gF?L$fLUu)YvMJLKRUDGWc@VJ}x++-40H50uYGm+qyb7>0GbLG4U}M>ebt^U7nk1&JxXb#nMyT{ZX{IYR(s&0=g7MA(#3P)e}r6##$iJfB59X=sUM%V4Tu|gGFQsziurJN6@h9%1<2%P_#(i_=afSSx4gh6J&i4Z{GM!7w!C{W;Pw6VMALqK&!#PwT!fQS_cx!I)EeVvo35P(^V`(`Uj@kQ-+2%!*4D+IT)?JBAr}#Nc5=mt(lxyp#dO!z+MdruSsHmK-pbLQnR1-p-t9JV>*D~BkekOth+yb_0dO7j-*7;5<R`y9SxIWb6xTFYz4x=@q!k4!TEJE#|VyoM<+ghLcRNzby)~zgA9QOQ_35*W{B2(!;4x#ei2O42r#FnrHL%lo+X+ZI>}n(0GG3c#MnKAfu>EN)?S^j);9zQtC2ao=l>dJb_tv8MzYEQRO=$^#cTGQr_u!eTBd50*~JbP_1=QRY;Ak3;`zfjrQ~n36_o{i-GZv)!SRL74mD=%L;@v<JIv~cM$~$?2b2KxCTQ*YT4PaxY0J530Ox{ShNH5&b64F#$O?)TQPY5u8{!U7##T25NhN2%l+^=qqe~)1?5kp%DF~3PrD3kCSd7B&t$d%97d827o`3%QQTX&5AN|qX2(-b2o?~U?{;VLq1&DEzNNmbyoWM72E)u^mQB}gw05nX#hc8MPUS0CYFpBE!J1ODFQOoAF``!EX1e48FS-n%HQuK{qINUGn&TxSC4p47zof*!jP*g`eh_ocxQVCYEZEE*YFe;(=ao=|3Xe#d1SZbi7bZ9GHlM|&)I8a4@A|>r;PwUgF5p-|A`A3S#X4<7((S?a&PvizOjKY-3NzB!;7CyqkVT-Cl_5hsIXHq9(SHq2FmC^*wuZH4IfilZcx0chpRn;<MZ>B@*UQGt*fVGN#WCa<xJxPl|mfiYgI8BvN8Ok!wzkU*v*`~e}&=Acvp8J7r<5r*_m^TpUDQ2crd9>bn&sJj;1TlH${^a|aj6^0k=1Se_#Q_zi<l7c9%w>z(n+X&2>%Nmik9zhZL%(@-P}WoOa&W_bBK5Z9+^wEM&<rZ0nS^?4ss9@2CI&?2IG?+GrxsvEVbZ$A+Xx&`x!qi@tfFG~dK^Ay0h{$gL1x3wa3&Ww=^k0A?&NQOe-$gcx-b&RMn&*UL23px;YGt7ie0O_3<DN4Xl>ED{XT0!qNuw-%))44+}>rqyBe8M+PpX|)Om)lqL%fwEi>Gd8qcuDQ0}_8ak2cuTcP9iV{$i;bddyoyqx>%pW>@rD;?2dk3V#-_V$oMFNlj0W-={UUn<a|sWtlqt_Fpq+$$?m7~u<o`0JV2_|{u|K(P|X!QlzFZZ%R0ym8d^g`gozBzA5}>GB;kq93^IPqq9yN*_HV+WM1*P;mA$J>ds>S3hDA(1xo2AyZJ2s#Jk?Bzxc`rqCxR)9s0H9{_WebSn5(4HERD;X--Q<$7?G>XS=Vk}Pk{DX1Wvhv>O6S>B2MGo3v96QFb>L#cdqr(c<!K)S3Cf%KGTN5?efcNjDJ9J0j!`eUuuV;=0+i0Gu_)1_GS(pIMfn-w9lVZ|?1Uk+JFulm$FFLnWjCOxRx3TrNV@~-~Hu#9Q7gw!$pUY-eiPqYl^U*C1f*JwIV`cYj)_1UUrnjBeU7UPctBq|fi0+DXbrA3m>QaSx~l$A*5NkdhNUPY955Mv9{Tp$0yxm+($jc<2`c(<Y=>*jU3N&>H*#7=i!oBQu~%IYrL)n)!rc#{%|fuZiLp_D%I1^QD~@7bav>FZYPEfaa*0-Zk?QfW10GlmP1?u2?sl6mTC;ok^R=r#;fZ@Xh()dp8z-aT2mZg};R$~s)Bd02&}Uvc9#cNgHy0?vAbfxGsNdg%U}t5ZZ!LYod_JB|Jz<^*lV%LegOs;RV}vQRPSa-asjMXr|W&?IoD2Lq9yL^s%46v5h0e}6V*t4Uz7GSv=Y*Q*#}NkYkTnLqMnpbreRdMX<<iLW5R_uCtZ8A*6FDcwDinACU{?mBQqx$xC!UXJMz`hq`b-_w57ly=y^oZB}`|KvT~Rj43p&^$QQxT+gb<29KSOgG|t^W0q5w={ie!!lgMtlz!=TMntVs_{%+X<7dDeGzfKB}R?PSz@S5uFj2)n0?C{a8RG8#_`zbMb?nAn1ml~hog~0Dqsl{#;JC-D~JEnTX`_<R%S@WQi|H<{90ehg&#l<<^)_14uFcy<?5p|Bp8qmEu<LYDC-TQM}hXhu3j3a!Dx?onWKoZ2I@gc-;qE}?$MDC$k^wa?r*<JfPZbRXsh!c)w1nX4;&gf69P_2*!0*?yd`vT7zj`NFdiYk*A;bSSm)KNj|Sl053SFZ!DxQUAaWM!N^P8WLYrs7;&gTv`1P;lyUpCnsL1tyDAMth4;fau1c_EoDxsZE54#_rrdP6LrC}L#K=%sph=HLWE})H}bw@46b^or)--i<B$Ul=GT_TIC0W=T+B@ClS)G~&u5QAPeo@2S__lvf~=nwJrY(V!KdB0GMm-^ceYvIm5Dim28M*T#<jyRWRv`1|~d6M*BMg7--^6_Vhi+Cm3Qn#V<AXe^KS}JrqiW43wrseCG#b%jRKea&nZm2Y(M0jKDYC(^dZT##xL_dnpl8o7-?_Lgw{N?4TIK4->24lT5u<1n+Lb|prxb4}MJqf0Bs@)>wM4;HQ>qq_mRW2+giY19S<GrP(h`GbyOB`6SwcfXHziY>{bL%adwPi8$;+y*CuO@;j{ZJ~h`?B^i<wPpy*4!03fj2)eBED=Jb}EB5(<KUBig)xNq*oNjVTyfV1)aK`a%@|YDoK{sEy3>s+gVfV*Oml$UDTB{eENU?AF7d=a{"


def load_world_lonlat() -> dict[str, list[np.ndarray]]:
    raw = json.loads(zlib.decompress(base64.b85decode(_WORLD_B85.encode("ascii"))).decode("utf-8"))
    out: dict[str, list[np.ndarray]] = {}
    for code, rings in raw.items():
        decoded: list[np.ndarray] = []
        for flat in rings:
            arr = np.asarray(flat, dtype=np.float64).reshape(-1, 2)
            pts = np.cumsum(arr, axis=0) / 5.0
            decoded.append(pts)
        out[code] = decoded
    return out


# Map extent (lon, lat) aligned to Panamá, Bogotá, Quito
LON_MIN, LON_MAX = -83.02, -67.90
LAT_MIN, LAT_MAX = -1.16, 12.46

# Refined Lake Maracaibo shoreline polygon (closed lon/lat loop)
LAKE_MARACAIBO = np.array([
    [-71.61, 10.65], [-71.52, 10.64], [-71.45, 10.57], [-71.42, 10.42],
    [-71.36, 10.26], [-71.22, 10.08], [-71.09, 9.88], [-71.04, 9.65],
    [-71.08, 9.42], [-71.18, 9.20], [-71.34, 9.07], [-71.56, 9.04],
    [-71.75, 9.09], [-71.89, 9.23], [-71.97, 9.45], [-72.01, 9.68],
    [-71.96, 9.93], [-71.84, 10.17], [-71.72, 10.39], [-71.65, 10.55],
    [-71.61, 10.65],
], dtype=float)

# Tablazo strait opening into Gulf of Venezuela
TABLAZO_STRAIT = np.array([
    [-71.66, 10.97], [-71.54, 10.97], [-71.50, 10.78], [-71.51, 10.60],
    [-71.61, 10.60], [-71.62, 10.79], [-71.66, 10.97],
], dtype=float)


def _catmull_rom(pts: np.ndarray, samples_per_seg: int = 16) -> np.ndarray:
    """Smooth polyline interpolation through control points."""
    p = np.asarray(pts, dtype=float)
    if len(p) < 3:
        return p
    ext = np.vstack([p[0] + (p[0] - p[1]), p, p[-1] + (p[-1] - p[-2])])
    out = []
    for i in range(len(p) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        t = np.linspace(0.0, 1.0, samples_per_seg, endpoint=False)[:, None]
        t2, t3 = t * t, t * t * t
        seg = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * t
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        )
        out.append(seg)
    out.append(p[-1:])
    return np.vstack(out)


def _dist_to_polyline(lon_grid: np.ndarray, lat_grid: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """Exact minimum Euclidean distance (deg) from grid cells to polyline segments."""
    d_min = np.full(lon_grid.shape, np.inf, dtype=np.float32)
    for i in range(len(pts) - 1):
        ax, ay = float(pts[i, 0]), float(pts[i, 1])
        bx, by = float(pts[i + 1, 0]), float(pts[i + 1, 1])
        dx, dy = bx - ax, by - ay
        len2 = dx * dx + dy * dy
        if len2 < 1e-12:
            continue
        t = np.clip(((lon_grid - ax) * dx + (lat_grid - ay) * dy) / len2, 0.0, 1.0)
        px = ax + t * dx
        py = ay + t * dy
        d = np.hypot(lon_grid - px, lat_grid - py)
        np.minimum(d_min, d, out=d_min)
    return d_min


def _ridge_profile(lon_grid: np.ndarray, lat_grid: np.ndarray, pts: np.ndarray,
                   width: float, height: float, power: float = 1.6) -> np.ndarray:
    spts = _catmull_rom(pts, samples_per_seg=8)
    d = _dist_to_polyline(lon_grid, lat_grid, spts)
    return height * np.exp(-np.power(d / width, power))


def _build_dem_and_hillshade(lon_grid: np.ndarray, lat_grid: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Synthesize realistic Andean & Sierra Nevada shaded relief purely mathematically."""
    elev = np.zeros_like(lon_grid, dtype=np.float32)

    # Sierra Nevada de Santa Marta (prominent triangular peak inside inset box)
    d_sn = np.hypot((lon_grid + 73.68) / 0.48, (lat_grid - 10.82) / 0.38)
    sn = 0.96 * np.exp(-np.power(d_sn, 1.35))
    elev = np.maximum(elev, sn)

    # Serranía del Perijá
    perija = np.array([[-73.32, 8.35], [-73.12, 9.15], [-72.92, 9.95], [-72.72, 10.62]])
    elev = np.maximum(elev, _ridge_profile(lon_grid, lat_grid, perija, 0.28, 0.62, 1.4))

    # Cordillera Oriental (Colombia)
    oriental = np.array([
        [-76.45, 1.25], [-75.65, 2.35], [-74.92, 3.45], [-74.22, 4.45],
        [-73.55, 5.45], [-72.88, 6.48], [-72.65, 7.42],
    ])
    elev = np.maximum(elev, _ridge_profile(lon_grid, lat_grid, oriental, 0.56, 0.72, 1.5))

    # Cordillera de Mérida (Venezuela)
    merida = np.array([
        [-72.52, 7.52], [-71.88, 8.05], [-71.15, 8.58], [-70.35, 9.08],
        [-69.45, 9.65], [-68.45, 10.05],
    ])
    elev = np.maximum(elev, _ridge_profile(lon_grid, lat_grid, merida, 0.44, 0.68, 1.5))

    # Coastal Range of Venezuela (north edge near Coro/Puerto Cabello)
    falc = np.array([[-70.4, 10.95], [-69.6, 11.15], [-68.7, 10.72], [-67.9, 10.42]])
    elev = np.maximum(elev, _ridge_profile(lon_grid, lat_grid, falc, 0.34, 0.38, 1.6))

    # Cordillera Central (Colombia)
    central = np.array([
        [-77.05, 1.15], [-76.50, 2.25], [-76.05, 3.45], [-75.62, 4.72],
        [-75.50, 5.95], [-75.32, 6.95],
    ])
    elev = np.maximum(elev, _ridge_profile(lon_grid, lat_grid, central, 0.45, 0.78, 1.45))

    # Cordillera Occidental (Colombia)
    occidental = np.array([
        [-77.75, 0.90], [-77.10, 2.10], [-76.72, 3.55], [-76.38, 5.05],
        [-76.22, 6.62],
    ])
    elev = np.maximum(elev, _ridge_profile(lon_grid, lat_grid, occidental, 0.38, 0.56, 1.5))

    # Ecuadorian Andes
    ecuador = np.array([
        [-78.95, -1.25], [-78.65, -0.35], [-78.30, 0.45], [-77.65, 1.05],
    ])
    elev = np.maximum(elev, _ridge_profile(lon_grid, lat_grid, ecuador, 0.58, 0.80, 1.5))

    # Serranía de Baudó & Panama highlands
    pan_w = np.array([[-83.1, 8.85], [-82.3, 8.65], [-81.2, 8.55], [-80.2, 8.65]])
    elev = np.maximum(elev, _ridge_profile(lon_grid, lat_grid, pan_w, 0.25, 0.36, 1.6))
    pan_e = np.array([[-78.9, 9.28], [-78.0, 8.92], [-77.4, 8.15]])
    elev = np.maximum(elev, _ridge_profile(lon_grid, lat_grid, pan_e, 0.20, 0.28, 1.6))

    # Multi-octave ridged dendritic fBm texture for authentic mountain gullies
    rng = np.random.default_rng(42)
    h, w = lon_grid.shape
    noise_acc = np.zeros((h, w), dtype=np.float32)
    amp_sum = 0.0
    for sigma, amp in [(16.0, 0.36), (8.0, 0.28), (4.0, 0.20), (2.0, 0.13), (0.9, 0.08)]:
        raw = rng.standard_normal((h, w)).astype(np.float32)
        sm = gaussian_filter(raw, sigma=sigma)
        sm /= (np.std(sm) + 1e-6)
        ridged = 1.0 - np.abs(np.tanh(sm * 0.9))
        noise_acc += amp * ridged
        amp_sum += amp
    noise_norm = noise_acc / amp_sum

    # Second anisotropic ridge octave to mimic SW-NE eroded Andean valleys
    raw2 = rng.standard_normal((h, w)).astype(np.float32)
    sm2 = gaussian_filter(raw2, sigma=(4.5, 2.2))
    sm2 /= (np.std(sm2) + 1e-6)
    ridge2 = 1.0 - np.abs(np.tanh(sm2 * 0.85))

    # Fine micro-relief (kept subtle for publication-grade smoothness)
    fine = gaussian_filter(rng.standard_normal((h, w)).astype(np.float32), sigma=1.4)
    fine /= (np.std(fine) + 1e-6)

    dem = elev * (0.68 + 0.46 * noise_norm + 0.16 * ridge2) + 0.025 * (elev > 0.08) * fine
    dem = gaussian_filter(np.clip(dem, 0.0, 1.05), sigma=0.7)

    # Classic NW Hillshade (azimuth 315°, altitude 40°)
    dx = (LON_MAX - LON_MIN) / w
    dy = (LAT_MAX - LAT_MIN) / h
    gy, gx = np.gradient(dem * 3.1, dy, dx)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az = np.deg2rad(315.0)
    alt = np.deg2rad(40.0)
    hs = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    hs = np.clip(0.5 + (hs - np.mean(hs)) * 0.78, 0.0, 1.0)
    return dem, hs


def _branch_field(lon_grid: np.ndarray, lat_grid: np.ndarray,
                  ctrl_lon: list[float], ctrl_lat: list[float],
                  ctrl_r: list[float], ctrl_t: list[float],
                  n_samples: int = 220) -> tuple[np.ndarray, np.ndarray]:
    """Compute smooth ribbon occupancy weight and temporal index along a curved path."""
    pts = np.column_stack([ctrl_lon, ctrl_lat])
    spts = _catmull_rom(pts, samples_per_seg=max(8, n_samples // max(1, len(pts) - 1)))
    seg_len = np.hypot(np.diff(spts[:, 0]), np.diff(spts[:, 1]))
    s_dense = np.concatenate([[0.0], np.cumsum(seg_len)])
    s_dense /= s_dense[-1]

    # Parameterize control radius & time uniformly over original arc length
    seg_c = np.hypot(np.diff(ctrl_lon), np.diff(ctrl_lat))
    s_ctrl = np.concatenate([[0.0], np.cumsum(seg_c)])
    s_ctrl /= s_ctrl[-1]
    r_dense = np.interp(s_dense, s_ctrl, ctrl_r)
    t_dense = np.interp(s_dense, s_ctrl, ctrl_t)

    # Evaluate distance normalized by local half-width
    min_nd = np.full(lon_grid.shape, 99.0, dtype=np.float32)
    best_t = np.zeros(lon_grid.shape, dtype=np.float32)
    # Use coarse subsample for fast vectorized field (step ~ 3)
    idx = np.linspace(0, len(spts) - 1, 105).astype(int)
    px, py = spts[idx, 0], spts[idx, 1]
    pr, pt = r_dense[idx], t_dense[idx]
    for k in range(len(idx)):
        d = np.hypot(lon_grid - px[k], lat_grid - py[k]) / max(pr[k], 1e-3)
        mask = d < min_nd
        min_nd[mask] = d[mask]
        best_t[mask] = pt[k]

    # Weight > 0 inside ribbon (nd <= 1), sharp soft feather near edge
    weight = np.clip((1.03 - min_nd) / 0.08, 0.0, 1.0)
    return weight, best_t


def _build_emergence_field(lon_grid: np.ndarray, lat_grid: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Build Y-shaped continuous spatiotemporal emergence ribbon."""
    # Branch 1: Main spine — Ecuador -> Central Colombia -> Darién (white) -> West Panama (yellow/orange)
    b1_lon = [-78.55, -78.38, -77.90, -77.08, -76.22, -75.95, -76.30, -76.88, -77.52,
              -78.15, -78.80, -79.48, -80.18, -81.12, -82.12, -83.12]
    b1_lat = [-1.28, -0.18, 0.92, 2.08, 3.55, 4.92, 6.22, 7.22, 7.90,
              8.42, 8.98, 9.10, 8.88, 8.50, 8.64, 9.02]
    b1_r = [0.98, 1.00, 0.98, 1.08, 1.32, 1.56, 1.48, 1.15, 0.80,
            0.78, 0.72, 0.60, 0.60, 0.72, 0.78, 0.84]
    b1_t = [0.24, 0.27, 0.37, 0.48, 0.54, 0.55, 0.56, 0.69, 0.86,
            0.96, 0.96, 0.88, 0.72, 0.68, 0.59, 0.52]

    # Branch 2: Central Colombia -> Santander -> Perijá white northern tip (inside inset box)
    b2_lon = [-74.72, -73.72, -73.08, -73.12, -73.25, -73.12, -72.82, -72.58]
    b2_lat = [3.75, 4.68, 5.88, 7.05, 8.05, 8.92, 9.80, 10.64]
    b2_r = [0.95, 0.92, 0.76, 0.58, 0.44, 0.33, 0.25, 0.16]
    b2_t = [0.54, 0.54, 0.55, 0.60, 0.74, 0.90, 0.96, 0.98]

    # Branch 3: Eastern Cordillera -> Venezuela Cordillera de Mérida -> east frame edge
    b3_lon = [-73.10, -72.42, -71.55, -70.65, -69.62, -68.62, -67.75]
    b3_lat = [7.10, 7.75, 8.38, 8.98, 9.52, 9.95, 10.22]
    b3_r = [0.52, 0.50, 0.47, 0.45, 0.44, 0.44, 0.44]
    b3_t = [0.53, 0.44, 0.34, 0.27, 0.24, 0.22, 0.21]

    # Smooth inner fill around Bogotá so western & eastern arms form a wide natural U-saddle
    b4_lon = [-75.85, -74.92, -74.02, -73.32]
    b4_lat = [3.55, 4.18, 4.68, 5.45]
    b4_r = [1.08, 1.02, 0.88, 0.68]
    b4_t = [0.54, 0.54, 0.54, 0.55]

    w1, t1 = _branch_field(lon_grid, lat_grid, b1_lon, b1_lat, b1_r, b1_t)
    w2, t2 = _branch_field(lon_grid, lat_grid, b2_lon, b2_lat, b2_r, b2_t)
    w3, t3 = _branch_field(lon_grid, lat_grid, b3_lon, b3_lat, b3_r, b3_t)
    w4, t4 = _branch_field(lon_grid, lat_grid, b4_lon, b4_lat, b4_r, b4_t)

    # Soft distance-weighted blend of temporal values
    w_sum = w1 + w2 + w3 + w4
    mask_alpha = np.clip(np.maximum.reduce([w1, w2, w3, w4]), 0.0, 1.0)
    # Prioritize sharp transitions where branches meet by weighting with smooth occupancy
    num = w1 * t1 + w2 * t2 + w3 * t3 + w4 * t4
    t_field = np.where(w_sum > 1e-4, num / np.maximum(w_sum, 1e-4), 0.0)

    # Smooth the temporal gradient slightly for organic transitions while keeping ribbon crisp
    num_s = gaussian_filter(t_field * mask_alpha, sigma=14.0)
    den_s = gaussian_filter(mask_alpha, sigma=14.0)
    t_smooth = np.where(den_s > 1e-3, num_s / np.maximum(den_s, 1e-3), t_field)

    # Blend edge subtly (1.3px AA)
    mask_smooth = gaussian_filter(mask_alpha, sigma=0.9)
    return np.clip(mask_smooth, 0.0, 1.0), np.clip(t_smooth, 0.0, 1.0)


def _rasterize_land_mask(wdata: dict, lon_vec: np.ndarray, lat_vec: np.ndarray) -> tuple[np.ndarray, list[np.ndarray]]:
    """Rasterize countries intersecting map extent into a boolean land mask."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    ny, nx = len(lat_vec), len(lon_vec)
    dpi = 100
    f = Figure(figsize=(nx / dpi, ny / dpi), dpi=dpi)
    canvas = FigureCanvasAgg(f)
    ax = f.add_axes([0, 0, 1, 1])
    ax.set_xlim(LON_MIN, LON_MAX)
    ax.set_ylim(LAT_MIN, LAT_MAX)
    ax.axis("off")
    f.patch.set_facecolor("white")
    ax.set_facecolor("white")

    kept_rings: list[np.ndarray] = []
    for code, rings in wdata.items():
        for ring in rings:
            arr = np.asarray(ring, dtype=float)
            if arr.ndim != 2 or arr.shape[1] != 2 or len(arr) < 3:
                continue
            if (arr[:, 0].max() < LON_MIN - 0.5 or arr[:, 0].min() > LON_MAX + 0.5
                    or arr[:, 1].max() < LAT_MIN - 0.5 or arr[:, 1].min() > LAT_MAX + 0.5):
                continue
            ax.add_patch(Polygon(arr, closed=True, facecolor="black", edgecolor="black", lw=0.3))
            kept_rings.append(arr)

    # Carve out Lake Maracaibo & Tablazo Strait as crisp white inland water
    ax.add_patch(Polygon(LAKE_MARACAIBO, closed=True, facecolor="white", edgecolor="white", lw=0.4))
    ax.add_patch(Polygon(TABLAZO_STRAIT, closed=True, facecolor="white", edgecolor="white", lw=0.4))

    canvas.draw()
    buf = np.asarray(canvas.buffer_rgba())[:, :, 0]
    # Note: image row 0 is top (LAT_MAX), matching extent=[LON_MIN, LON_MAX, LAT_MIN, LAT_MAX] origin='upper'
    land_mask = (buf < 128)
    return land_mask, kept_rings


def _get_colormaps():
    """Return land ramp and emergence colormap honoring theme recolor env vars."""
    ext_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    ext_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    ext_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor = bool(ext_cmap or ext_pal or ext_custom)

    if recolor:
        pal = get_palette("auto")
        c_cmap = plt.get_cmap(ext_cmap if ext_cmap else "viridis")
        # Shift land color to muted slate-blue/gray-teal in recolor mode for strong visual distinction
        land_cmap = LinearSegmentedColormap.from_list(
            "land_recolor",
            ["#334857", pal[1] if len(pal) > 1 else "#4A6678", "#7B8C98", "#B6C0C7", "#EAEFF2"],
        )
        return land_cmap, c_cmap, True

    # Exact reference colors sampled from lib1_05170_p01.png
    land_cmap = LinearSegmentedColormap.from_list(
        "land_ref",
        [
            (0.00, "#506753"),
            (0.22, "#59715B"),
            (0.45, "#6A7557"),
            (0.66, "#887957"),
            (0.84, "#A79473"),
            (0.96, "#C9BDA9"),
            (1.00, "#EAE5DC"),
        ],
    )
    emergence_cmap = LinearSegmentedColormap.from_list(
        "emergence_ref",
        [
            (0.00, "#A00000"),
            (0.16, "#E30804"),
            (0.30, "#F82E0F"),
            (0.44, "#F77E14"),
            (0.56, "#F8B822"),
            (0.70, "#FFEA06"),
            (0.84, "#FFF97A"),
            (0.94, "#FFFFFF"),
            (1.00, "#FFFFFF"),
        ],
    )
    return land_cmap, emergence_cmap, False


def _draw_north_arrow(ax, x_c: float, y_bot: float, width: float, height: float) -> None:
    """Draw classic notched cartographic north arrow with 'N' centered below."""
    left_wing = np.array([
        [x_c, y_bot + height],
        [x_c - width * 0.5, y_bot],
        [x_c, y_bot + height * 0.22],
    ])
    right_wing = np.array([
        [x_c, y_bot + height],
        [x_c + width * 0.5, y_bot],
        [x_c, y_bot + height * 0.22],
    ])
    ax.add_patch(Polygon(left_wing, closed=True, facecolor="#FFFFFF", edgecolor="#111111", lw=1.25, zorder=11))
    ax.add_patch(Polygon(right_wing, closed=True, facecolor="#D6D8D5", edgecolor="#111111", lw=1.25, zorder=11))
    ax.text(x_c, y_bot - height * 0.08, "N", fontsize=15, fontweight="normal",
            ha="center", va="top", color="#111111", zorder=12)


def _draw_scale_bar(ax, lon0: float, lat0: float, total_km: float = 200.0) -> None:
    """Draw crisp 0-100-200 km cartographic scale bar with 25 km subdivisions."""
    km_per_deg = 111.32 * np.cos(np.deg2rad(lat0))
    span_deg = total_km / km_per_deg
    ax.plot([lon0, lon0 + span_deg], [lat0, lat0], color="#111111", lw=1.8, solid_capstyle="butt", zorder=11)
    for step in range(0, 9):
        km = step * 25
        xk = lon0 + km / km_per_deg
        if km % 100 == 0:
            th = 0.23
            lw = 1.55
        elif km % 50 == 0:
            th = 0.16
            lw = 1.15
        else:
            th = 0.11
            lw = 0.95
        ax.plot([xk, xk], [lat0, lat0 + th], color="#111111", lw=lw, zorder=11)
    for km, lbl in [(0, "0"), (100, "100"), (200, "200 km")]:
        xk = lon0 + km / km_per_deg
        ax.text(xk, lat0 + 0.28, lbl, fontsize=9.8, color="#111111",
                ha="left" if km == 200 else "center", va="bottom", zorder=12)
    # Center '200' over tick while keeping 'km' tucked neatly left of Ecuador coast
    ax.texts[-1].set_position((lon0 + (200.0 - 26.0) / km_per_deg, lat0 + 0.28))
    ax.texts[-1].set_ha("left")


def build_figure() -> plt.Figure:
    wdata = load_world_lonlat()
    land_cmap, emergence_cmap, _ = _get_colormaps()

    nx, ny = 960, 880
    lon_vec = np.linspace(LON_MIN, LON_MAX, nx, dtype=np.float32)
    lat_vec = np.linspace(LAT_MAX, LAT_MIN, ny, dtype=np.float32)  # row 0 = north (origin='upper')
    lon_grid, lat_grid = np.meshgrid(lon_vec, lat_vec)

    land_mask, rings = _rasterize_land_mask(wdata, lon_vec, lat_vec)
    dem, hs = _build_dem_and_hillshade(lon_grid, lat_grid)
    ribbon_alpha, ribbon_t = _build_emergence_field(lon_grid, lat_grid)

    # Colorize base terrain with gentle hillshade
    land_rgb = land_cmap(np.clip(dem, 0.0, 1.0))[..., :3]
    shade_land = (0.85 + 0.30 * hs)[..., None]
    base_rgb = np.clip(land_rgb * shade_land, 0.0, 1.0)

    # Subtle coastal shadow inside land edge
    coast_dist = distance_transform_edt(land_mask)
    coast_darken = np.clip(0.90 + 0.10 * (coast_dist / 3.0), 0.90, 1.0)[..., None]
    base_rgb = base_rgb * coast_darken

    # Colorize temporal emergence ribbon & blend delicate Andean relief onto it
    rib_rgb = emergence_cmap(ribbon_t)[..., :3]
    relief_strength = (0.17 - 0.10 * (ribbon_t ** 2.0))
    rib_shaded = np.clip(rib_rgb * (1.0 - (relief_strength * (0.52 - hs) * 1.45)[..., None]), 0.0, 1.0)

    a = ribbon_alpha[..., None]
    comp_rgb = base_rgb * (1.0 - a) + rib_shaded * a

    # Pure white ocean & Lake Maracaibo background
    final_rgb = np.ones((ny, nx, 3), dtype=np.float32)
    final_rgb[land_mask] = comp_rgb[land_mask]

    # Exact figure layout matching reference 1780 x 1665 (AR = 1.069)
    fig = plt.figure(figsize=(7.42, 6.94), facecolor="#FFFFFF")
    ax = fig.add_axes([0.075, 0.048, 0.881, 0.873])
    ax.set_xlim(LON_MIN, LON_MAX)
    ax.set_ylim(LAT_MIN, LAT_MAX)
    ax.set_facecolor("#FFFFFF")
    ax.imshow(final_rgb, extent=[LON_MIN, LON_MAX, LAT_MIN, LAT_MAX],
              origin="upper", interpolation="bilinear", aspect="auto", zorder=1)

    # Draw crisp national boundaries & coastlines on top, hiding stray segments inside Lake Maracaibo
    lake_path = MplPath(LAKE_MARACAIBO)
    strait_path = MplPath(TABLAZO_STRAIT)
    for arr in rings:
        pts_plot = arr.copy().astype(float)
        inside = lake_path.contains_points(pts_plot) | strait_path.contains_points(pts_plot)
        if np.any(inside):
            # Mask vertices inside lake so matplotlib breaks the line cleanly across water
            pts_plot[inside] = np.nan
        ax.plot(pts_plot[:, 0], pts_plot[:, 1], color="#141414", lw=0.82, solid_joinstyle="round", zorder=5)
    # Cover any chord spanning across Lake Maracaibo with crisp white interior before outlining lake
    ax.add_patch(Polygon(LAKE_MARACAIBO, closed=True, facecolor="#FFFFFF", edgecolor="#141414", lw=0.84, zorder=6))
    ax.add_patch(Polygon(TABLAZO_STRAIT, closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=6))
    ax.plot(TABLAZO_STRAIT[[0, 1, 2, 3], 0], TABLAZO_STRAIT[[0, 1, 2, 3], 1], color="#141414", lw=0.72, zorder=7)
    ax.plot(TABLAZO_STRAIT[[4, 5, 6], 0], TABLAZO_STRAIT[[4, 5, 6], 1], color="#141414", lw=0.72, zorder=7)

    # Inset focus rectangle (Sierra Nevada de Santa Marta + northern Perijá white tip)
    ix0 = LON_MIN + 0.557 * (LON_MAX - LON_MIN)
    ix1 = LON_MIN + 0.721 * (LON_MAX - LON_MIN)
    iy0 = LAT_MIN + 0.789 * (LAT_MAX - LAT_MIN)
    iy1 = LAT_MIN + 0.961 * (LAT_MAX - LAT_MIN)
    ax.add_patch(Rectangle((ix0, iy0), ix1 - ix0, iy1 - iy0,
                           fill=False, edgecolor="#111111", lw=1.25, zorder=8))

    # City markers & Chinese-localized labels (generous offsets to avoid overlaps)
    cities = [
        ("巴拿马城", -79.52, 8.98, (2, -11), "center", "top"),
        ("波哥大", -74.08, 4.61, (9, 0), "left", "center"),
        ("基多", -78.47, -0.18, (9, 0), "left", "center"),
    ]
    for name, cx, cy, (dx_pt, dy_pt), ha, va in cities:
        ax.scatter([cx], [cy], s=42, color="#0C0C0C", edgecolor="none", zorder=10)
        ax.annotate(
            name, xy=(cx, cy), xytext=(dx_pt, dy_pt), textcoords="offset points",
            fontsize=13.0, color="#111111", ha=ha, va=va, fontweight="normal", zorder=11,
        )

    # North arrow (top-left inside frame)
    _draw_north_arrow(ax, x_c=LON_MIN + 0.061 * (LON_MAX - LON_MIN),
                      y_bot=LAT_MIN + 0.878 * (LAT_MAX - LAT_MIN),
                      width=0.78, height=1.18)

    # 200 km scale bar (bottom-left inside frame)
    _draw_scale_bar(ax, lon0=LON_MIN + 0.010 * (LON_MAX - LON_MIN),
                    lat0=LAT_MIN + 0.056 * (LAT_MAX - LAT_MIN), total_km=200.0)

    # Legend box (bottom-right corner inside frame, desensitized Chinese title)
    lx0, lx1 = 0.802, 0.999
    ly0, ly1 = 0.001, 0.220
    ax.add_patch(Rectangle((lx0, ly0), lx1 - lx0, ly1 - ly0,
                           transform=ax.transAxes, facecolor="#DFE2DE", alpha=0.90,
                           edgecolor="#5B5F58", lw=0.65, zorder=12))
    ax.text(0.901, 0.200, "现象涌现时期", transform=ax.transAxes,
            fontsize=11.0, fontweight="bold", color="#111111",
            ha="center", va="top", zorder=13)

    # Vertical colorbar inside legend panel
    cb_x0, cb_x1 = 0.820, 0.880
    cb_y0, cb_y1 = 0.015, 0.162
    grad = np.linspace(1.0, 0.0, 256)[:, None]
    cb_ax = fig.add_axes([
        0.075 + cb_x0 * 0.881,
        0.048 + cb_y0 * 0.873,
        (cb_x1 - cb_x0) * 0.881,
        (cb_y1 - cb_y0) * 0.873,
    ])
    cb_ax.imshow(grad, cmap=emergence_cmap, aspect="auto", origin="upper", vmin=0.0, vmax=1.0)
    cb_ax.set_xticks([])
    cb_ax.set_yticks([])
    for sp in cb_ax.spines.values():
        sp.set_edgecolor("#7A7D77")
        sp.set_linewidth(0.45)

    # Period tick labels aligned cleanly right of colorbar
    epoch_labels = [
        (0.93, "2010年后"),
        (0.72, "2000年代"),
        (0.50, "1990年代"),
        (0.28, "1980年代"),
        (0.07, "1970年代"),
    ]
    for frac_y, lbl in epoch_labels:
        ax.text(cb_x1 + 0.012, cb_y0 + frac_y * (cb_y1 - cb_y0), lbl,
                transform=ax.transAxes, fontsize=9.8, color="#141414",
                ha="left", va="center", zorder=14)

    # Crisp outer frame border
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#141414")
        sp.set_linewidth(1.15)

    # Panel label 'A'
    fig.text(0.044, 0.946, "A", fontsize=20, fontweight="bold", color="#111111",
             ha="left", va="top")

    return fig


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    # Save figure preserving exact canvas aspect ratio
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
