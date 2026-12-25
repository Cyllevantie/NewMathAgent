# -*- coding: utf-8 -*-
"""d00250: 全球碳排放空间气泡分布地图（1:1 复刻自 Nat Sustain Fig. 2）"""
from __future__ import annotations

import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Natural Earth 110m simplified world coastlines (zlib + base85, zero external deps)
_WORLD_B85 = (
    'c-n1!*|Ob6uI#^@XELII8c5zZ$(CicWZA93K6Xcc$&LH(msOY&TngLUdsvH$tN{fi5{du&KfnCz!~guB|NQ4FW!ulP-Cyham+UKT'
    'eE&1Qmj7=5Ij{Ry=Xw7;e<OdFcNG01ujl)<`*~gKqVk%u)&Kr?`=4+ByqO<J$Nl@h(Ru&1Z0iNb{KbA>^_bV;t<Ep&JG;RB|Mm0z'
    'o918E|L51SzE*t;`&;I}LtZ|=<@rIht*4`P5A&7wh5gIAp(;-~|FquF=Qzj{u2G@&lU&J0s>q$o5B(mt`>DUa`E@?^-tH^a(;sC%'
    '{juJ%Q;i#x8<@9w=_AOe5^bbIKW}WTf9n08{jS-x=<C;w-`~w!`035(bqj;;VQXFQ;2!+0k9lot%(^`5As1?M?AGM1k1X>S*Zg~z'
    '_q99~)#lK?R=s$)vA*wSKL7n>*L=x2zjPT|d6GH%=QjUBGLTIludP4a7dh6i?vEVn_jLci%*ndHWuM=^E;ZNY`UqO9g64R%^^WzV'
    'dW&`ahSn!EdGlV^RWG?7Z8~SwuDe!dzhB+fyVf%ddHngOIWf&{WS>(tmuH)oy>#T|Io6HH8t!sWcFC?IvB&3CUFyv?C$9;dzg!=+'
    'K3sQXw{5}p{d$BJmm0b==I?siK11%@Ca|p$xOAp;W5%<sTO7Jjb)K6%-};W%sNGjSWi6a*qN~p6y8c>ab1=Gp$hqc8KeVhLnvR8T'
    'R2#^(^oIPk$-bQ*C=<JGWR3oaM?7@pR=M};Hl^ufvpj{4pnN^e$gCZ(?8-7+r%Yzi>D>?eDj(R_iaF;H&ZjtKiP@yE&e>WBy#CtP'
    'QoMgtVSdObRqkPpT3Oe+Hk;ca6I<8%vqusGxGty<;?^CktNgpH&7sSKo@>Y+GwfaQFFLf{zOQbp_2b1Jx*fG$*42u>UJ>qVKBs@P'
    '9*S`6bO7Z(*D#QbP8c2eQ9nbUyx8_B%LvEU{^PIy?L68V-z%5q3a)FL7I^R`FRAzGS4WdQRMb+@daTpW8JRP?{<?Cxhl%Wr(bGkz'
    '?S9jG$+)-B(amxk^3ZZ79I{VXUU%QYdHNg|8|eAa>jme1|Cg>k{g|~QWQgqshQ7MpV|T2V&^oV3j6rcjL1eeWa$3nG%LnSRCpCw<'
    '5Dqcjw9Ngw!_$^8JhtA|npv7_XWmcmw-vca-ma@uHs-l(i@vC@M?7qTbeWfRHm{fPalgJFW?rl8J>K9nZsr8^@GY9HA-~D)eh`_p'
    'BDDd#96WXqu35iqO;#~EvYPs`kGu{i)`7nd%gVz~65Y3IJt+(n$@Z7eQ$wVOd0C$>_t4$>Svyh|>;2h7K9$V*VY9P(Ad-y*%hug5'
    'J9C?#Q~I6G+@)4<-CeiwCplf^VXFHX-Hh#eJykhC)z45{Ag^A}G}Ob|Pjgq)+v_?eybjVi%DTzbBRb>}s=HZL_eS-F-2Gf(v=XxL'
    ')#~eUyKYuJ)_K}>8N;e3SI?RG7n=8bnUQR3W{-Qm4%*hnxpX(n5QP0zv)<Q6tKwQuC$65f){34hYy8R9L$hy4r)eG$>z%hr;-jon'
    'Nw!2ouYhrA)Q?>Ii0^T_4motG`9iR5S7g_T3D7mJcY6Q6RonZgt#ujRaKTxvWcTBt`7xk=saUm9&Si$yj;6Xk&YT8YU~CRfGc#Xx'
    'N%H!u{3D*$n(n%uvEKXaxYR*}U}(N+*aFnC6bF0RK9*g0EYDER`(>o&V5z^iA6wVGryhoU;644L%U)35(fp(<&gaXGr;Rr07quhy'
    'gm#3ptVz;^Jk+B+HnX>J8Wfp1eG`$qQ?6tqw3c&~TbEH>uRCN`WM(!!=+u)n>pKs#p)thR)bL-M8XsAAhpmlnPL{@GGFS7?DMstu'
    '4)fC0&Yd!Q?YckfY+Fq+V6(HMTV!^r-!x)G<Se{@S*iwBX2sbKqf5_ilI=2dQuWMfX3dMP{IxpTW)q?=ik!;*c5TbG4!o|1@pi27'
    'EVlZ2`G9MjhDVs|#q%NLi`a0|b!L8;E>Q6^WdF;lOgI>F%TzGVA9fP&=Am%}<l#3SZW~T>%hr)x%_UI#d-%go!+ObtH`(Oow^XsC'
    'ZIeTW<(yChK^~2nVWDM$i>`fj``4J(<6dCZ4m>|*s>U9AP8RcvZo^sIv4JBjx7)=3<*n&|7VgLydGB*>*E&TGj}mq59(p6UU&yt)'
    '8C?KCysUU!y+ZQuU*DvVd_D5=HoJZE{Bro0qBe-P;^+lw<hZ*XEwWTu9e^;E&HWm6(~G$yML`DrEyXl@$QN#Pj9?Aqg3Pp+73lS4'
    'PZ_U829D^lCTC|=19j;=DDJe`Og7n4WH^Vq`_)6j1U`)L)hv!MZ;b<~(g%aMsDuHrpSydgu<vUGCOT9)7)@3Z!QiSlZNG>c)3}!1'
    '3o`hr$wMWWDuSeLAJhYZ3rv6m_KL|#C|v^#&A_%1fgdLT(AE~aOV};WWV`+9;d6;N+a_j2OwllcWC#%<UW9><TWnkW&Yf+YX?XVH'
    'A3+fjR<{@W5KZq+U5lotjed~)OYYvp3)x*HcLH{MpZbU_-l#Y;j<I;;S|KL3=eOuO;?w2ywzU@sz=>iv?ogGPDcKTTkeJ=wjACF_'
    'l@+wiz_e4xG4Y7BA^iy9^i}S>V4O~JVjkzTLJbhgxK43wR9|}EUKv|p!6aw;am{O7FCo9#9(m1uuawXRb~Cjuf7bg6OPDi?%`9Km'
    'WyWoTu3`Zz!$K0DM$hbJ$B%M5GfnPGT&feyYV|$PJyMfp#IPGyjC94KH3P}MoBLcT5l<Dzal|tl`oc@X6j@`e@ln^&u8!G7BsgRo'
    'B#aEpG3=?E28Ye|Pz3-7kpQ;_01kF@y?g{O2bqQrM^_I<5DAHgs~U^C)v(PJei~RWn3b}ggWOyV5AN0%-&Gbq%P~<bf~W>JMI50&'
    '!Lx9frz3n9b)xI?&B(5+tBM?=JKQLAd4u3EmyQN$yxrx<HWWLMM;VsOj$g;Fi4?Xj29yYHwAOpS0~NaL*#fjCheY?3&`|TTQV}2D'
    '{4<@7cDqa5MnE2Tu&^z)=HZ37i!AuR<9p$38vt>}(WyfdC+xXJA}5UY5fHdp5j%|(&@JNB^v$8yVeq>wg>#L7-3*<v|C=L)cs9~z'
    'DH7RCx_8Y4h{w?a#OZFA?IiNOL}5E@M-|H|=(`0J(51H$E~id#Gi%KOd$Bq}WDnMD@iqf^){8DnK~;5DFURaXM<I9DC6X~Lc+ELU'
    'tWY;a!w>T{0`FphX=r(>|Gb@xhHsP4W!>E=LE)+AKFf(EITMl}N?@P*Co<=Y7r0Z^G?ai!Sd%eolByr)#pca37l8V@Tfq*ywa9|_'
    'IcD2c<Lv6rV|NSb&T!KJrA69h#Siyj{PFqy9E^EJ%rUemU;Ulx`NPu>puM@Zwg(-Xfm&f$3|}NnUz%yswb$Ga>2VU+KFct_zG(&w'
    'x79dCU0WmDU3Mgv!8_iYd*6V;%wzPJKq+4-i(ttx#yzwyTRa6>%yF@!Kr)KxC4(n7Kj@f`akxvQe%DUPNeKT;V1j#gKK%R{XQyar'
    'JJEeRl>O<4-mFf=umw~$a{*6;f%m|~#QJwN7c%sbw|4JwXwu`v%<^fe)2`u>A6Lt~51y;GLB89Airqc1We?_yk2wnh1s9z%_QksW'
    'r=Pc-ph(8{K;Ro}BwZ{HVfR4YIl_nr0JjI(;Wro0RgwXg5{}Bu+v1n7rl=ir%!Bl(m4vS397a19y3qZDAR?&tsk{K7QQLCXB3kLX'
    'yw-&jHqp4H_@edrqxxx8JUUoO;rVtFXjih-4zl*ZSq<#4Ig+K;<ar>A!)Zo&gGuNqji?K#1~SgZx@eY)sQwg1-8Bz4yIYeINQk&T'
    'r)JZeFSs%%pTs70*!A+}^@_Q9s(!9Vhn5nxJwIRCCqtyMIc+suHXU=?EOcD!v&|RT-Y9zRT|OO$=X~|Z9X|ivQ+&g-g6z<xEf~q!'
    '57=Lw+2IQ}zcppk4!^o)rXj**u??EsHl$49Pdf)$)6T|QI6U9k+>|Z*-6N>8%llqk=IqUvb=cf{d|rK22t*Ih)3^gw{Ev}Q<e37b'
    'P7omUaDE9w<`L_;22VipHVUp4PsDkU)l#Oe2N5Cg{VD@!xiZVpB)HCQtG+NI{I4E{Xi|*>)bBonp6!JMW!h53v8L+SlVHB$iwDvX'
    '=b<_CyTv%9(T36!x<Z>x?Ri9Jr~gI*0o!-(gPvR0NKIYM?&(p1A%~rkmmfz%M~4IUIz9R)^<10ocXCL)Wk$nXkBb@f>!-ZL%7R<F'
    '9x6d7p^T@HZ@=o%&v2GTv&S$qCID$W7lDlZDmAV7Zc$etYj`f5aqhdXQ=hB4>b1@XT-IX@s(UO5;<m^>j99)SZjrZut{l;=5FvL2'
    '4)X`GdP2K~pX6?f?b{s)8+%7K!!VCAxM=G3NS3CHyDBK^^fuJ=Pzh*s$hW)>S$Uf;UUA3Hl}F^rCH57QSTaJ>LqwhmIaWGyuAtw4'
    'UZlQxT(gm90)MgFJ%HJkfLFKN!)-dnE-5kp3}l_+p5e|2*wyU?j&eUd{!)TwP=c4D47Xv>Zgp-)O~4XCPTI|9ILpp)=}56D=tCMl'
    'W;i!FW3K=jR`nm!m_%&V+D!?UlbzZfDYr*rhh2ij5UEw;r7XMQz$WQ$%NA~BF>~ZWSkb!zw{W1FgK-Q%v-mA+AV(_}S@QSaR<K!4'
    '^=g^~oK20e7+Qr#+f0m9g?ell$`<p=;A)nbya(3ZA>tf{kToN59l@c~Z~RYo(;wfhu!F843E{&*gBdCpJ2_aVq&Z5fo1-dX5FRMo'
    '>2=8JF8*J$6iT-ghMD)F_(ug}|08Rq_HK=~#7lJFbR%ayu%}=G*)T*IfNHX&M)70~$014p$W7qD*hGqj72$#UU)&=h^y?_hFH&SF'
    '7SRzq3v&ZC@qug1wEB+C?!4MFI@dRlC|fL%N{A6`n55tb_FUq_$YC#z{0?sru~Wh!0fAqP>7T^7PRgvHYvHk_y%RSP;JriT7M0Nx'
    'Bj=#qc=}8&B&Eb&@GCfAetSK+&5k@#)%_Qy%6Ur-R=)cuK%5?n3o56OlHn9NisSzf$7#XhbDVzt_Ceg3eh<`z27jlNUPxy|vIMLY'
    '6yIV%Oi@}FyJ!Bhm?`<ZviWmUu;Z(4*J6`hoONYKM%l8hjCm_@zr`m5OzOIcFW<k;n>Z(bs|%h`G&Y^i|3rAXI<Vr{eOCsTQLzSW'
    'kg(7dPtO20YHZU3m?pNY4he?TqcdMrslPgfT}?*S;Vw2_KH7(eF*S&+BQ1gEb_a-W^cXq<vcFAkFiz`Zchn7&aC!0cM0l)0-0NYs'
    'hk=SjYXw&$H3$uQ7s62!KC(Kg&C%v-Gc0&sUi_cagGPcQO8sDsMa3TrXa?fl&B3!OX^g!Fj!Y766yrHG1Fn?=Nf!84bBPS3JrqM&'
    'dvhJl)!nqiX4080!zgghwx>u{(j_BS0WBVi69k@1#iJ)O?n@xNHF%iHwTiqq6^TnU-#@&XK+)O?*#-gSmb-nLjf#9>1odlFPI*L9'
    'FMCasgZnHz9X(LTX3+TJwWy7#o?sAWVDU43{o;(^m}0$lqsCC=ErRCHmIm3IM}ueJYnp93g;->f468M7?%NmR>ic<jDCQv<#nX79'
    'mtFhxT*KU>Z8+K|buDb;6lbebK*>0oN)5YYm?5!8!+A^;lrcRChx-8CaTI>I+mb@129yb}4RIiQ*)1}+31}oGp$^3f%zByT$DnhN'
    '{jfYBhPC>psznoP{|Oyc*4Vio{#b~>r5>)HxH_R$HZX$dr6yz-`n8c035o)gz9<|o=Q2uWd%ovHiX}M#?$AfKK`UT;4&a1&rGw`Z'
    'N8|-tz{lhfwL$;I%v3XGV1tA@Z!Os9_FQ`u+FXvJ5$yl&5CS<f-Y=1|mX0hG<G59iwu32Tz-lmZ2}%3aF^e9UxGk{isZ5JkEnm|E'
    '2&>4{tXses&by;x5J>nekOZqQvF{O|Uu|Jf6|*MC8^=Z<$ci}*tpqz@&gxFO!rau9*s|?%f{PA*`7pwaZz`em`4m$DSWv5u3<%h('
    'gMrl|QB7~m5{Fj0m|CZ!yPKn|5zXXSiO(TG^`ubW(HfzD%WBz%qS@mTp0%DhCx#(c08%7NdZr4FRV8uQWk)2wg*hl!ouwg%<Bq|p'
    'lrbV<zA(2%N%gV_539PRlw>^|9%~c;R0YYOqePQmcsP%J=t*<fwu`jd{M1=pat|vx!+V)2T09O%g8Y0ozfsFfWJQyQ&|PC@0Sqy_'
    'L5E|lm-$>q(j}oO9rxvUTpQu0=(0eaU2uBhM7<W{-!+8-y3(Z%OG?SWTZ!f(R2=t`s{=AW;=DIKn7XaoDBkmE&8*zv_z#$Zs-|oo'
    'L6%o&o#hB`QYm|XY;Uq<q}Z+4J+BG87Yo-CbtQ~+&EhU@$BI|vR%k>rHp>pJ;Nk7BUnPRM?qAgAm`|*t1=*hW4AdU=JI&3wl#WaX'
    '#y#`q@l=Vd^8B!0K7EuAD|0ORwS47fi2;myj{te+a++`c{QH-c)SVSS=Ni$&jt|M}2E#uxr3{b=DQLDE`MrrTAa%^wD9?hTiBDev'
    '#cGDm>;Di~iNiu^1P^@B*0p2L74j*kt{6@QcGXG96^igWl<rk6S5c3G{h;Y;{Z@vu8q;L@6SVg0DNj2D#T6e<%405d$eYhO)!Qp6'
    '#ZRDal{JK^?)6FCoWE}6ZS(y+&E_R1joQCz=M!11JSX=37s);Fz5E)PnK>1BUf<Mtj}^&CtSrF81M5>C!K;;w{JPjNywV^Y@M5fU'
    '2k%lxx_gS-Jf5QSe|g$s7jWE9nE_LISRLhnv}ExB<-pP>r!=XnR3mFzrM%^^^6>8NDK+#%bk7Vg6Rlf`#o?(oe`Yy!+oNzz7F01m'
    'xY!KK(R<1bYq`x~<S0p8jqUV`_y$=z!ni&0@imWlxx3yymDs%?y@{JMEX7=vvSi14wSlpO<F)C8%iXg$J6;Wc$<k7b?7XQ3mpbK-'
    'c(YoI?kR#5v}$d6(OU9F^<5d-Z@<hXTxU%^w`y775_H;XhP_%b{<lxd@&?s|6ud7%yGh8j*6Xh~|MO;j;5q-^EVMUNk!?>{I<m+!'
    'TSgJ!!sccDp(zkKjOJlHaCX?Ud2IzQ96TS#QIEiDx-)wyA*4Zsr~$As5G=!u<|i_>Kj2`uk2N!T8OI+k3b-Ia!9XT60f{CG3vp~M'
    'A>##pb7DSy{aw;vYp3?@kpdyCi#Cj{ZPjz6>rnpf-Ty9&*w1^_50N1l2Cf}ehgq$rwrJ>BpmeXoYOq8?vrwxU&KiM31=bf(n8^@Z'
    'X9Yx&d7_s#-^L1~4PX+I|5rW5Uaj`Yzw41uf)K4fGi~62yrh@{lO|w@lyJB_R3Y%3AWmsm=VCrkcd#+nAJiZXHLC@+Q-dLm0$E%('
    'j4RTZjO8#TQZFH<VWbg$$-qH&6@TOeSvTA0u@Xv*D8m$zQ(N-zQ1CXRXc!*60({Ex47mSd=bMXO1JJKIfCq{n!y~fSIx$`%QsFcD'
    'nncwve~Uk1q?fw6!bx$-5`~HOSg|`N=z=hF?<jQ909x4`%Z2_TC0sn_Njt8fJQ(>n=DavfWghBMDr%Kx!2)87%5B47QH&QZA;p9v'
    '$`%s-&Ov3VaV|&l+>&#8%(Iqfp_Wa`volPzIlg_fAd4(%9!9i*$*#aK+C7hQMiEm1@PeG0%Rbobgi%}imRKOQ94wv^!;Kf^_~>T#'
    'VuGf=hgW|gf!oO6LYxV<8bNGBVL>SZGS3$^rO5f!E7s2?0!c1Ch$IWgE{_XvBr&Y;tmtifs)-@j0of)7{SAw;ZLggUiZ!oCgNjl~'
    'Z45^&q0(wN@-0=gA@~v&hrBqxf`&>p0MT>pQHN+$N(cN9emX4bL2VL<ug*+vBDj3Vfll6q6U8rZBov-oJN$QJN6jVMofKiKq-s(j'
    'D6qxZpK%UW@T&@(l$0F;*<8Un36e8<)Y)v2CC_cQUWrc!iQB+7_n@I?;;)x=v%BGLJF1nBg4|VgZ5~ZX{_*aM4%f9j@EtG-tlFkj'
    'mswv0X~NF$gd@mKD&EQ0uYh8P#vwBEAQ;ic$)!f(qM48)2-EP)lES84vLI`nP&kPV4kS-nu{w72p#MZJe6LUv)s$A)H>b0cMOg9l'
    'HN?0mkrfPB&=Q}YY{^z#g2fFZfo>F8mbYM0W<^;gM(Tnmm)Ppd`eTmhQAInjcC>9ZrDZt|t_D@Zc1ogG6fA-khP4>(;l4P#i@8Gz'
    '-snQ?>Efp81+q+uu{p_Qcj%=s7>P~524Q!>kQkA2_-=>~H67K2kHVHD|Mo$$B#dPI{8*b!HQnlY2V;rjW);c##An3ikSDk2;);?S'
    'Y)Z5MdQ2lQ#qF7k69fvJL`lSnH+&z*aZy|->cNI{4u!BUe)=M8j|m#J6R9sA1eB*YUpIO=95En3IukxPelc3q&i-(~9i%|%y^Ov('
    '*!B6tPkPVi*85{r)5@tBip0D#kcYIq*6DxY4?v+V!%Ip$cAgrB@5@8ii(be?V5Q45Jd<B7GS26p^-;%m^vCsnI6IU_zWi`uW^?L='
    'MXy8|6lSc>W};MjjSI8-&WG|qa_(b+nJ;-2xi#Xnh!(Z()1NX3?RNM1!JaDtBs`MU3<e~xT3g)f>hHe^|EP`I{i?CvjNfpCM_=&P'
    'jHp+(sL?4N-BTuOLBb->*<-RY(jvFMyr)n9=n#zUyz(04s118kp6Jyi=KA!NJ)R%%=Q}ll<+kc$Lqpv&qdFuA2pM5vY8#M!1FuPJ'
    ')y(z<IiD@~v^#|qN5wk2AI3u6;o6eyPs{^MUG<NtAVTVVGQ0EV@uYYJZ7Dh$&L0MW0k5HTagGWFp{6LHdXF7_Am<xJVKyMoydf*N'
    '<|V&Y^LGo}Ln1R^3e<8XbT*K4O{jkwNv|0AnnFsMnLRuU4?8j9=j5n##G0ULOi#Uq2Y>x89xxvU8YjrHJa$tJd9Mnvs0VUYqudb@'
    'X2GJEf~9LvrTU8@6a8EaA5_cWM?oWQZRBiHph>1l2jY!0by@G1w8IFQ$zf_)%K<CAYmmpwBOWGmNrU!c-s%oD&6fLMs7_}qnbRzj'
    '$!LU{tyCCV=6rb0tZ9`t+3069wfNGW$*p#;Z!+f{3u**6nPdO%r|)8vjw49EPWiw>rUs=@oK=qt9_GANAlKTqCex8%^<>#=noQ~s'
    'DUJ>NK=B{diK_QBUKMN&n!4&5AZw%k>y6T0&vUyV(kGBY0b;FJI4q~_`&;!2X2NZ3k){tr@{nkOj7Guw1xBE^J`@~6XQjc3A0V8q'
    'v|-;dP;f$cVoyaQ5g<4^x3V#Ry<4DvU-`GBR9)c=4}7@>9JO~>YV}%*fj&ib3AW-X8b4+7&?8HIAn=BIKCGnww|~9yf*lfuqzm6X'
    'Y{ZXFM7t_IfQV$_tFH!Up}NWfbtB@Q>&DN`Yq>eg%`irX&i*PevQ1Br&$2MDm3D3>1kq6W2oY4|V>Bp`iKFZc^(<RG&9fVt7{!bR'
    'z_nV_(2S8}g<1#%<zR0QS)p{^okHcF=Zbnd=e<Tw5MX3j83akhn!xqysCU6s0X=x-0btnzx>9K8hlc51TTXBf)AQn|Ge(+{<ofhM'
    'lU&>2$DzGrrYJb{=q)dkQUD#D4<l!}rf3ggy&WbT$51m@OcbLyL7^hcGBQG(^}sME%UOfsB~$_r!3asO6ArevK7&<4V+ulI$w>P~'
    ';YaxK>Mre%NEhR;H6>rZ$?}@umT<>Re*Qqbq{^tSO}pg#72@T^N3RR?D`+iVV(E&QPXVif8UcIV9`OWL;U)aB<NA=5xNMwOWZhRI'
    's241{AtB%9#x^qHF4!EonUZcF^oeVl?V=|3vjCyTWK}n>XkftNc6448-yVq}$)Q*PZgatEu8|6pLfR<TxrMSjWX~f9&IzV{>Uuyq'
    'I2rO6l#Ch(tQYpHMkhf%A_?D+7IaEeNcJ?dv_|Xwo0u$8nRIfCRuh6{@py;Rn4*vYHBC5pD{*#G_;l5COCI}1fEjXG^g{0<6o<{;'
    'cO0VpLwLJ~4~vozgkpRQX-dI#f0N~OKTyj%qix_>r$Cw^PYSw%SXiAyV-914Q5$FE2NE^S$Y5oAimn-(l|UB_;ld~o>@EjG5pPBS'
    'LQYbN1R$wrWQCp<#Vu~l`^Ca&6Jje_ys#idON`<?d#+$(E3YphwO1W^`E@PUqMty%>4FVPQA&<}sFKMUhQDF*QHn&HM^h4#UxCT2'
    'rSL&vrTYd5ib4@=C9GH@SOS0rN5p;rQZgXx3w~1;nS(R1Xh=%0x&QD+0)q_Gy1VkF%AvmhpdCuCZ5V71DbJ+)2OyG{Q@<j+3B)du'
    'vd!68K$bXm3FFcG=x4Aas#YMww<C%RGN^<;XM07a>6v0k`!3^)oRZRkOzQG~|5;+JvrgBF0m{4*)|T&}JS-K1dvBoDqBy-3aAPXG'
    'oG4L*GNA=_TTcE3i951p6;xj978U5Rtr#(DDG~qlPL|3YLw4`QgUcV&tcb8jp(jdCl{EeVsZ`hMefx{TDaY0sO3PVm(khfolP8Cx'
    'NE?o>J!ShNRYs{Oy*>f(mhC&6a~=RDR3c}GPa6RJB1h~ofl{b`Z8>klu@{EZ$C1kzbcN`|!A}+4WI8-SS-{grvJ+HZvSpJsAzIwX'
    'vq>^p5&dq6xT#n)t+B6By8GgJ2fo1I)`Y^C)21Yoy3}_rr6NOBVQB0;1cpmirmF$dwd^=l7~JgT66i@FoZSuBz~j)}g#tOVX6fbO'
    '_!A`B4p1C3G}H?}<%D~)j7T3^{1LRrl4H7tLM;Q8W-u8U!bDjT!j4WSVRY!2fagD{M{vjq`2O?1*AahiB)($NYCB)Z>nZ;E?X5sF'
    'ZAnr+^f_v7_ER270%Yb_?<~=rDpQ`YN6CUTF-ikK&e%D7P{f+lV^Xo{i2v#{Wm29pjfz9ouy`CQXFVRu&mxiI_V|ee(O)6pUn?r7'
    'so39!Gt453d4ykkL^_L;CMIL0LV1DYLEWNe4U6WE#Dp~0{rvuq^opBn<Fv+I41NV`w<Gfy0pM%G2ttJe4mc?Fj2jTq*M~GoqJE+t'
    '%?mM=vjXpfO$>l`iAgNRTw$xL?rO-AAPuFaP8G};_BL9t>;Zn37l5Y#RmIuf17$Pyevfs?{w2dd7R|n;g9+*2<>_QDR=jxOW0B&Y'
    '{s#Qi?DSsBhxdga;yB%?cMm>P^GI%wEW9z}9KIcv+sv}!5t$80@)E$z0s5fF<V=m>{!1w2avX*QF2X-hn;{qHGWq+KI`}=BpMX?`'
    'BS2BjB7pACvUR)P3I8au{NS&+A<(t9Lh%n@zsRn;wq*$jh5a>LNi-2~98R|u$L50f>|7U04yyuBpWc3s&l@k)0Met0lOV}54?nNN'
    'nJ4{YJgCeA1U~%f6HTe4k$9McYI4VkrbvlU)*f0<_QgzcaqXK5^H`MQRa~$L<D{wrlNH(%*fq3{?vJnkE5mgg?S2I5!C^g@yS9Yn'
    '``_LIa6GcI4`tE_qMp3*V~o~(efz%VtIf}6FN*T=KYKJ+H;}@Xu?70-jJni^4ozr%Qp%kv&@ysX(-vK_EYe_9T5TS>+{Silg3mVE'
    'P=i^$ha{yqc|@5+ccO&JbcoYYRg!B&2nf<(D01l8XS3ZFV_jPojcX5pv0^6$>|a431iYkeFD=va%CGKFU45j=57Bv;|62*Y-*vy='
    'hvl%4MbtQZNUpm8c*oHHNwBC6d&r@1+F}za%N4ZEgfubGjT$iFs%v>U?PYfja5Fy7Mj8c!9+TmmpZM=L-{cc#_pRne9vEB*>xn%2'
    'U-FhI7~9K(IGWfDf(xzB`S9i6CjLdk*wLi*-I|XK7;6B@-btN4-!)t|YhGEA{mY@IobwY+S<G6gDOIHN?tcGmZCF0Wf}*jvASgMR'
    '3Pq4!3v|BlsJXoO@HrDwo*a#qd2NsMM}3{oAIY;R%l4GS;VgcdmFlxFpRZu^o5B0@`<lbE&Y0lZYB~gFrSCbtnd1z%siHvL+7%yv'
    'UD?D=x2Ygg$di_{9iXd_;dCuisIBZzSxG%&zX^cY?>PLRN5Q!J(oX2s?sz4XEKg)Odk01WNCgyafx#LjL^~D>R;W7ID<<GVwRAUM'
    'Wsh7gc}_f%Hr|wkRQINMYLc_K@*bk*E`}bJfYxa%bp9=|^6Aa;Ec<QT50IK|Cbz8duXWLtebip4L{=eOtaS>&&mj?10JIq)Kf$JG'
    '&%kGAuj@69lI9HVb?3hchTqGir{qqo4pWSXiyM?nVWyEhGeBsMdM<&asH?9QII(Nj9MMNOE4EafIHma5L;4A3>I5ZBboEM{7K+E!'
    '{gz?Wl|6e#l#|d6Bwf1~-;q)C+{R$HBshX(<A0V-%RE6kYmK97P0dVig+1JS)oPnyuf=q>LGht#-nH0D5P}4_6AC+f-%pSTZwhc6'
    'klLwMt#M`XoR$>%mMbNEosSY!&2)EQ(Iw#!D6LE{?VR{UiPY1P^eWVuS|}y@C9-LOn2H&B4S$-hfg0UdY%vJ!V@=&h@j}K-|4q&M'
    '6c@Sj#lTd=gF(e+BwZnQ7)R$f>DbWfwR)a(6BIk5C0dEP?ZeuUtM}I}M2^O^)yiZjPK54&t`v?J|MQ75Vk0TQ_n=NR3x}Ow7mMCi'
    'eJXgBXDZ$Y8OR3lU)YWcq97D4bsg^?0+>`6dn!hr=-_ZPKcF6RNvdJpOp17}?&TW^6TF?bzuD3;pO3pFP=I>KX1aS~5ZG!y9lC~O'
    'LXATy4w<Ar*0$*5n?yYcq|X5i1bTDMxL4y&b&!VbNp}?CM7Yj@&CINNtwb6h6SOUuCn10~Q1yy{mUKkN`(YfWZlSF5yayEf4-0Jw'
    'n(ox_4P*-xZK~cCmRGgf1|%cF^3I?SH<QRfYC^UCBGKn;uc_5|v?)B0aK&2#jq`#<P@t||03In&q*_g`Ldt>sSZW*eaF$%pds(t$'
    'O0*To{}mS!Lm0N21S&%Q*s9Fj;s({D)wv5UbXV<cE5S$i=9RID33L16T`eQ`_M61zGrX$TRuiIGuxUp3qK6h?x?bh;AFFn3Hv67e'
    'dDL|=)CrjXVFkelXrWn0M-DKn12Mb;%Wi1O;g2`#Y+GtW#}QI23B`@(uq`R9*C=AtZ+gh1bV#$+z~8MOh$qg-UA8N<xKtf)Y-dUs'
    'lr4<6M&ef-BmhkwTC82Y-%X;agD#4TF*K-k=hT9yDsa&ul=Wi#6=MIg4!T;W(#c`mC5n$>Bu*8t5lZ|scJX2$3l#T#x~F_<QtJTT'
    'DUgeDj2_*Z9&*lgqr^I;C$0d^#(E?o@(a48L?v$sq6idS;HstO1-R(}MlnEl&8y2@g!x~xI`1t(=df<b%`6#j5m!r)_(+Jm`HueQ'
    '-dWf)DA1>NBWzhv9_a+zmEPio@c2(<RvGD}Ku<ruU+Df+4Q2}X{IqboS`#teToM%O0m=)V1)2$&pXMbK=!afGGcldl9*JMj&;`gt'
    'eTi=$MHzm!K`ED78SFrcdcszOdmvAWqMb%{bj5mrg|KLSX-<lreV)A<K<|dP0xnWRagg@X+Z4%1&EzT6({0WzP=Y@kv{Cpj;FG{R'
    '6Y%T>WHmV0SJeYjYh9B1YH6jeqq4)YiY{bPym1Pn9xmG+BkTNaS3QIv>h`W}sbg#;y|kN2OOoybz%BsX35#uO7<cwhXP9YhV=33X'
    'K%S30TF*<>#4wvXf8G6k4f0lU?C+E%DL_;UwpsCf4gqz|TLHM6Wcj_^$~X1%R0p`ID#4pCvJ<AEzZ%LZ)l^6pDG^VV9UJn5cY28F'
    'aH?RG;)ZD>uBQ13hf74qL^PAj=7f%OWif{e2FM1#td>cwN_D~NGgNaa`t?<X(e{vxJhqSljWeF?%{9dS7{6Ut6d{LCGGn)AGm*m%'
    'lsE!4l|AhYtU5uSRu2J2h-4lCb~NXDEpf6mb?&1LEq8a`qRcmr@U9ER1r7D&TH-e!<q7+}&IfI&)nzwV0g|u{m|C6(rl@*4ex#yR'
    'l3HO-0%Woa77CXwpoLs6d_c1<<QREPRSiB}xGSKK0)${|PmJrBa~(EBcF&6Bol=Jq-hR*yoKUF7=>ViiaE-ZZo>XoC5D+S(c=c9s'
    'Z33;6`a=X9i0;8T3Y_f_Qzogh#Mf-7U0+ZcgmbflOgE~bsJ~+=EI|gIle`o?WUQ+8I;;VTcq!?yp7my0-Y7_a-(4fPeR_h{KPd46'
    'A&=|<a?oB0YU81DvZbz;Wg~>K6Q!nv)M_}#tF~Pdpffb&#vuNXRxs!zBPWWHW5iiqpg<<x7lhaA7GU#Ysei~pNm5*i^mUCZd2THp'
    'B|(2_DHQC*UNdWw5`O_H92NV-fZ)XHPx1SAH@bW{rHNnLjYG%!lA1l6rsjhJ$srMfwA`9nJ-g6R^V2yv78P$M)V;{bSE<D)HgH*K'
    'h;Q;_^?u25ZjWLhPz*0m-8stjhorQ{P*GKrwm#)gozD9e=K=8nLq#t%?Tbn4>YxW=)$~Z_NRL>k<1#<1diCo!nX`KoX76=(R<T`L'
    '%NjAwv(4;Kcu_+z6nJ0R`FCs74l-fq8u<=}_Rv}O@fE}7kRC^3dwrHS6B2224MfW|&t@yr5${3c5oG8J5`46EV6=BXq*_cP$Ih!M'
    'Ytel!y9*&2{v_x4lqhA&HsHWU77j*Xzat>&_Gi&a+c?=Ix8QJkQkWgv#qYoTB&%?i)D7?RQlbo~MrWU5T|;Tgcb5Y+qV!q4Oz@$N'
    '8H7pW=3-q<Xah!5xg90n5_}pYWNVrb>(whdoGF=$zN~FAdp1Kb04eOBvg{KBz&<zwTi5{}0V1fmso<lOi0m9?EZc1^9h+;k()Jrx'
    '&!~)FSLN-h3fjE=Skr7o5z5YCGH%Ucz8*p79?hveRH*SBWJ1xjBJsW<g%J6EBjAVTAYS-#qM-Xpc)De-mzMKPxJn9gfszhZar7k@'
    'hLmJO)`$K2<xe38Y%6%e4z84{Dfxj$73d|N1&~s`M9sA)Jt>DoyHfAtO9}G@5>^aT4M*MycZ}r_KmGbn`Os`t8T(6%Hso<(F1#So'
    'sNmgKGwRLJ$UQ_Cts><6;-l63?>*_aqL_}<V=kw5u9)6lb^zxL0Rz{yAR$)c7|~Pu^s_)%+mzod&^nXQo$N?~>L7AKD+M@Y5&og|'
    'ud|*+u_cavU5RXpnx-wWS~;Cvxo3H9yq@s7f|`<hBnB8txx*U2`}&8fOWby-+j#&>m$6D9T12*uladVDU5qExS=gnJvl(HaL;&M*'
    '!zP2LaE>>Lihhce`tQXoqr7j*{f|dk1;3~=E9#{hcj!qN1<JarG|ME7tr_ZNAF2-4=bt`_nDzu9O4KFgSwhiT@4g5*AgM`OR_t6*'
    'O_T>0D>GdN^PEjB+v(yJ9&gD0U$2<AaAAQCLFYMBAvvyjAuM$R^TJRuGhe$-tG;oTNi%hhH4OjAFr0JVOUY#_Ks;du9(M01VNfeQ'
    'n)-$6MaPnr7{I+7uL(&Y4eB%0x51LxhUDW#<yzuzbUI7e?xuKpEA-Bjei^4m?0cHAo^>on&ftdV&hV3`YCl4aZI`_JQRlst7H!Qk'
    '-x!!01%!Yi*;%~8T?TcvxnKNq0;b4=+}+Rt0m?v0$RelgbYuo=oUauX#c+CiP{aZZa8k}58LVB8zzTG9hQoFbP&AHo-aG<quCN+7'
    'swZ-y-Y;0yriD=fkZqxV<=HI#Xw&FqKU8Z_)=Sb&u95V0YE=!nHH$6X!B;mli*U50Tv>tJk|_v3>g5RuFXZ3t&U3)*QO{LkcAm7T'
    'Iw{!0mq2te9I0om1p3$kJb9*|J`hgI;-5QZoIV783W^+#ke%YqHHbmQzHOW!p}N&nU&jx8GWEFNRGz;-3cVV7M>X{n=Vv{i!+?;d'
    'a<<BgfH-ztj-n!nyMr$Jq9@ZJ@gF?L$fLUu)YvMJLKRUDGWc@VJ}x++-40H50uYGm+qyb7>0GbLG4U}M>ebt^U7nk1&JxXb#nMyT'
    '{ZX{IYR(s&0=g7MA(#3P)e}r6##$iJfB59X=sUM%V4Tu|gGFQsziurJN6@h9%1<2%P_#(i_=afSSx4gh6J&i4Z{GM!7w!C{W;Pw6'
    'VMALqK&!#PwT!fQS_cx!I)EeVvo35P(^V`(`Uj@kQ-+2%!*4D+IT)?JBAr}#Nc5=mt(lxyp#dO!z+MdruSsHmK-pbLQnR1-p-t9J'
    'V>*D~BkekOth+yb_0dO7j-*7;5<R`y9SxIWb6xTFYz4x=@q!k4!TEJE#|VyoM<+ghLcRNzby)~zgA9QOQ_35*W{B2(!;4x#ei2O4'
    '2r#FnrHL%lo+X+ZI>}n(0GG3c#MnKAfu>EN)?S^j);9zQtC2ao=l>dJb_tv8MzYEQRO=$^#cTGQr_u!eTBd50*~JbP_1=QRY;Ak3'
    ';`zfjrQ~n36_o{i-GZv)!SRL74mD=%L;@v<JIv~cM$~$?2b2KxCTQ*YT4PaxY0J530Ox{ShNH5&b64F#$O?)TQPY5u8{!U7##T25'
    'NhN2%l+^=qqe~)1?5kp%DF~3PrD3kCSd7B&t$d%97d827o`3%QQTX&5AN|qX2(-b2o?~U?{;VLq1&DEzNNmbyoWM72E)u^mQB}gw'
    '05nX#hc8MPUS0CYFpBE!J1ODFQOoAF``!EX1e48FS-n%HQuK{qINUGn&TxSC4p47zof*!jP*g`eh_ocxQVCYEZEE*YFe;(=ao=|3'
    'Xe#d1SZbi7bZ9GHlM|&)I8a4@A|>r;PwUgF5p-|A`A3S#X4<7((S?a&PvizOjKY-3NzB!;7CyqkVT-Cl_5hsIXHq9(SHq2FmC^*w'
    'uZH4IfilZcx0chpRn;<MZ>B@*UQGt*fVGN#WCa<xJxPl|mfiYgI8BvN8Ok!wzkU*v*`~e}&=Acvp8J7r<5r*_m^TpUDQ2crd9>bn'
    '&sJj;1TlH${^a|aj6^0k=1Se_#Q_zi<l7c9%w>z(n+X&2>%Nmik9zhZL%(@-P}WoOa&W_bBK5Z9+^wEM&<rZ0nS^?4ss9@2CI&?2'
    'IG?+GrxsvEVbZ$A+Xx&`x!qi@tfFG~dK^Ay0h{$gL1x3wa3&Ww=^k0A?&NQOe-$gcx-b&RMn&*UL23px;YGt7ie0O_3<DN4Xl>ED'
    '{XT0!qNuw-%))44+}>rqyBe8M+PpX|)Om)lqL%fwEi>Gd8qcuDQ0}_8ak2cuTcP9iV{$i;bddyoyqx>%pW>@rD;?2dk3V#-_V$oM'
    'FNlj0W-={UUn<a|sWtlqt_Fpq+$$?m7~u<o`0JV2_|{u|K(P|X!QlzFZZ%R0ym8d^g`gozBzA5}>GB;kq93^IPqq9yN*_HV+WM1*'
    'P;mA$J>ds>S3hDA(1xo2AyZJ2s#Jk?Bzxc`rqCxR)9s0H9{_WebSn5(4HERD;X--Q<$7?G>XS=Vk}Pk{DX1Wvhv>O6S>B2MGo3v9'
    '6QFb>L#cdqr(c<!K)S3Cf%KGTN5?efcNjDJ9J0j!`eUuuV;=0+i0Gu_)1_GS(pIMfn-w9lVZ|?1Uk+JFulm$FFLnWjCOxRx3TrNV'
    '@~-~Hu#9Q7gw!$pUY-eiPqYl^U*C1f*JwIV`cYj)_1UUrnjBeU7UPctBq|fi0+DXbrA3m>QaSx~l$A*5NkdhNUPY955Mv9{Tp$0y'
    'xm+($jc<2`c(<Y=>*jU3N&>H*#7=i!oBQu~%IYrL)n)!rc#{%|fuZiLp_D%I1^QD~@7bav>FZYPEfaa*0-Zk?QfW10GlmP1?u2?s'
    'l6mTC;ok^R=r#;fZ@Xh()dp8z-aT2mZg};R$~s)Bd02&}Uvc9#cNgHy0?vAbfxGsNdg%U}t5ZZ!LYod_JB|Jz<^*lV%LegOs;RV}'
    'vQRPSa-asjMXr|W&?IoD2Lq9yL^s%46v5h0e}6V*t4Uz7GSv=Y*Q*#}NkYkTnLqMnpbreRdMX<<iLW5R_uCtZ8A*6FDcwDinACU{'
    '?mBQqx$xC!UXJMz`hq`b-_w57ly=y^oZB}`|KvT~Rj43p&^$QQxT+gb<29KSOgG|t^W0q5w={ie!!lgMtlz!=TMntVs_{%+X<7dD'
    'eGzfKB}R?PSz@S5uFj2)n0?C{a8RG8#_`zbMb?nAn1ml~hog~0Dqsl{#;JC-D~JEnTX`_<R%S@WQi|H<{90ehg&#l<<^)_14uFcy'
    '<?5p|Bp8qmEu<LYDC-TQM}hXhu3j3a!Dx?onWKoZ2I@gc-;qE}?$MDC$k^wa?r*<JfPZbRXsh!c)w1nX4;&gf69P_2*!0*?yd`vT'
    '7zj`NFdiYk*A;bSSm)KNj|Sl053SFZ!DxQUAaWM!N^P8WLYrs7;&gTv`1P;lyUpCnsL1tyDAMth4;fau1c_EoDxsZE54#_rrdP6L'
    'rC}L#K=%sph=HLWE})H}bw@46b^or)--i<B$Ul=GT_TIC0W=T+B@ClS)G~&u5QAPeo@2S__lvf~=nwJrY(V!KdB0GMm-^ceYvIm5'
    'Dim28M*T#<jyRWRv`1|~d6M*BMg7--^6_Vhi+Cm3Qn#V<AXe^KS}JrqiW43wrseCG#b%jRKea&nZm2Y(M0jKDYC(^dZT##xL_dnp'
    'l8o7-?_Lgw{N?4TIK4->24lT5u<1n+Lb|prxb4}MJqf0Bs@)>wM4;HQ>qq_mRW2+giY19S<GrP(h`GbyOB`6SwcfXHziY>{bL%ad'
    'wPi8$;+y*CuO@;j{ZJ~h`?B^i<wPpy*4!03fj2)eBED=Jb}EB5(<KUBig)xNq*oNjVTyfV1)aK`a%@|YDoK{sEy3>s+gVfV*Oml$'
    'UDTB{eENU?AF7d=a{'
)


def load_world_lonlat() -> dict[str, list[np.ndarray]]:
    raw = zlib.decompress(base64.b85decode(_WORLD_B85.encode("ascii")))
    encoded = json.loads(raw.decode("utf-8"))
    out: dict[str, list[np.ndarray]] = {}
    for code, rings in encoded.items():
        polys: list[np.ndarray] = []
        for delta in rings:
            arr = np.asarray(delta, dtype=np.float64).reshape(-1, 2)
            coords = np.cumsum(arr, axis=0) * 0.2
            if len(coords) < 2 or np.max(np.abs(np.diff(coords[:, 0]))) > 180.0:
                continue
            polys.append(coords)
        if polys:
            out[code] = polys
    return out


def _resolve_class_colors() -> list[str]:
    """Return 5 class colors (small -> large). Exact original colors by default."""
    default_colors = ["#FF33FF", "#CC66FF", "#9999FF", "#66CCFF", "#33FFFF"]
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            return [pal[i] for i in range(5)]
        return [pal[i % len(pal)] for i in range(5)]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 5)]
    return default_colors


def _generate_emission_points(seed: int = 202604) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generate realistic global emission-hub coordinates matching reference density & quantiles.

    Returns (lon, lat, cls_idx [0..4], size_scale [0.85..1.18]).
    cls_idx: 0 -> 0-48, 1 -> 48-147, 2 -> 147-320, 3 -> 320-694, 4 -> 694-29,995
    """
    rng = np.random.default_rng(seed)

    # (center_lon, center_lat, sigma_lon, sigma_lat, n_points, class_probs)
    # Dominated by cyan/sky-blue hubs with crisp pinpoint magenta accents (matching original!)
    p_hub   = [0.10, 0.12, 0.18, 0.28, 0.32]   # major coastal/industrial hubs (cyan-heavy)
    p_dense = [0.14, 0.16, 0.22, 0.26, 0.22]   # dense corridors (balanced, blue/cyan base)
    p_mid   = [0.12, 0.15, 0.23, 0.26, 0.24]   # regional clusters
    p_core  = [0.34, 0.24, 0.18, 0.14, 0.10]   # Beijing/North China pinpoint magenta core
    p_pin   = [0.48, 0.28, 0.14, 0.06, 0.04]   # small sparse secondary dots

    clusters = [
        # --- North America ---
        (-74.0, 40.7, 2.8, 2.0, 28, p_hub),      # US Northeast (NY/NJ/PA/MA)
        (-81.5, 40.2, 3.6, 2.0, 30, p_dense),    # Ohio Valley / PA / WV
        (-87.2, 41.2, 3.6, 2.2, 26, p_hub),      # Great Lakes / Chicago / Detroit
        (-84.0, 34.2, 3.4, 2.4, 22, p_mid),      # US Southeast
        (-81.5, 27.6, 1.5, 2.0, 10, p_mid),      # Florida
        (-95.5, 29.8, 2.5, 1.6, 18, p_hub),      # Texas Gulf Coast / Houston / LA
        (-97.0, 32.8, 2.2, 1.6, 12, p_mid),      # Dallas / Oklahoma
        (-93.2, 38.2, 3.6, 2.2, 14, p_mid),      # Midwest
        (-105.0, 39.7, 1.5, 1.4, 7, p_pin),      # Colorado
        (-118.2, 34.0, 1.3, 1.2, 12, p_dense),   # Southern California
        (-121.8, 37.8, 1.2, 1.2, 7, p_pin),      # Bay Area
        (-122.4, 47.2, 1.2, 1.5, 6, p_pin),      # Pacific NW
        (-114.0, 53.6, 1.6, 1.3, 8, p_hub),      # Alberta oil sands
        (-79.4, 43.8, 2.4, 1.5, 12, p_hub),      # Southern Ontario / Montreal
        (-99.1, 19.4, 2.4, 1.6, 20, p_dense),    # Central Mexico
        (-100.3, 25.6, 1.6, 1.4, 8, p_mid),      # Monterrey
        (-94.0, 18.2, 1.8, 1.2, 6, p_mid),       # Veracruz / Tabasco
        (-61.5, 10.6, 1.5, 1.0, 3, p_hub),       # Trinidad / Venezuela coast
        (-66.9, 10.5, 1.8, 1.0, 4, p_mid),       # Caracas
        (-74.0, 5.2, 1.8, 2.4, 7, p_pin),        # Colombia

        # --- South America ---
        (-46.5, -23.5, 2.4, 1.8, 18, p_hub),     # Sao Paulo / Rio
        (-43.2, -19.8, 1.8, 1.5, 8, p_mid),      # Minas Gerais
        (-36.5, -9.8, 1.6, 2.6, 8, p_hub),       # NE Brazil coast
        (-48.5, -27.5, 1.5, 1.8, 7, p_mid),      # Southern Brazil
        (-58.4, -34.6, 2.4, 1.6, 15, p_hub),     # Buenos Aires / Rosario / Montevideo
        (-64.2, -31.4, 1.5, 1.5, 5, p_pin),      # Cordoba
        (-70.6, -33.4, 1.0, 1.8, 6, p_mid),      # Santiago / Valparaiso
        (-77.0, -12.0, 1.0, 2.2, 4, p_pin),      # Peru coast

        # --- Europe (Inset a) ---
        (-1.8, 52.8, 2.0, 2.0, 26, p_hub),       # UK
        (-6.8, 53.3, 1.0, 1.0, 4, p_mid),        # Ireland
        (4.8, 51.6, 1.8, 1.4, 24, p_hub),        # Benelux
        (7.8, 51.0, 2.4, 1.6, 36, p_dense),      # Rhine-Ruhr / West Germany
        (11.8, 49.5, 2.4, 1.7, 26, p_dense),     # South / Central Germany
        (13.2, 52.6, 2.2, 1.4, 18, p_mid),       # Berlin / East Germany
        (2.4, 48.8, 2.2, 1.6, 20, p_dense),      # Northern France / Paris
        (4.5, 45.2, 2.0, 1.6, 14, p_mid),        # Lyon / Marseille
        (-0.8, 45.0, 1.8, 1.8, 7, p_pin),        # SW France
        (-3.7, 40.4, 2.2, 1.8, 13, p_dense),     # Central Spain / Madrid
        (1.6, 41.4, 1.6, 1.4, 11, p_hub),        # Catalonia / Valencia
        (-5.8, 37.4, 1.8, 1.2, 8, p_mid),        # Andalusia
        (-8.6, 39.8, 0.9, 1.8, 6, p_mid),        # Portugal
        (10.5, 45.2, 2.4, 1.1, 24, p_hub),       # Po Valley / N. Italy
        (13.0, 41.8, 2.0, 1.8, 15, p_dense),     # Central/South Italy
        (14.6, 37.6, 1.2, 0.9, 5, p_mid),        # Sicily
        (18.5, 50.8, 2.8, 1.6, 26, p_hub),       # Poland / Silesia
        (15.2, 49.8, 1.8, 1.2, 14, p_dense),     # Czechia
        (16.8, 47.6, 2.6, 1.5, 16, p_mid),       # Austria / Hungary / Slovakia
        (24.5, 45.4, 2.6, 1.6, 15, p_mid),       # Romania / Bulgaria
        (20.0, 43.8, 2.0, 1.8, 11, p_pin),       # Balkans
        (23.5, 38.4, 1.6, 1.4, 9, p_mid),        # Greece
        (11.8, 56.0, 1.8, 1.4, 10, p_mid),       # Denmark / S. Sweden
        (17.5, 59.8, 2.2, 2.0, 8, p_pin),        # Sweden / Norway
        (24.8, 61.5, 2.0, 1.8, 5, p_pin),        # Finland
        (30.8, 49.8, 3.0, 2.0, 16, p_mid),       # Ukraine / Belarus
        (36.5, 48.2, 2.4, 1.6, 12, p_hub),       # Donbas / E. Ukraine
        (29.0, 40.6, 2.2, 1.4, 14, p_hub),       # NW Turkey / Istanbul / Izmir
        (34.5, 38.8, 2.4, 1.6, 9, p_mid),        # Central Anatolia

        # --- Middle East (Inset b — clean desert interior, tight coastal/Gulf clusters) ---
        (31.5, 30.8, 1.1, 0.9, 6, p_hub),        # Cairo / Nile Delta / Suez
        (35.8, 33.0, 0.9, 1.2, 7, p_dense),      # Levant
        (44.4, 33.3, 1.3, 1.1, 8, p_hub),        # Iraq / Baghdad
        (47.8, 30.2, 1.1, 0.9, 7, p_hub),        # Basra / Kuwait
        (39.4, 21.8, 0.8, 1.1, 5, p_hub),        # Jeddah / Red Sea
        (46.8, 24.8, 1.0, 0.9, 3, p_mid),        # Riyadh
        (50.2, 25.8, 1.1, 0.9, 6, p_hub),        # Dammam / Bahrain / Qatar
        (54.8, 24.8, 1.1, 0.9, 6, p_hub),        # UAE / Abu Dhabi / Dubai
        (58.0, 23.2, 1.0, 0.8, 3, p_hub),        # Oman / Muscat
        (51.4, 35.4, 1.8, 1.1, 8, p_hub),        # Tehran / N. Iran
        (52.5, 31.2, 1.5, 1.2, 4, p_mid),        # Central/South Iran
        (56.4, 27.2, 1.0, 0.9, 3, p_hub),        # Strait of Hormuz
        (45.2, 14.5, 0.8, 1.0, 2, p_pin),        # Yemen

        # --- Russia & Central Asia ---
        (37.6, 55.7, 2.6, 1.8, 20, p_hub),       # Moscow region
        (30.3, 59.9, 1.5, 1.2, 7, p_mid),        # St. Petersburg
        (47.5, 53.5, 3.4, 2.4, 15, p_mid),       # Volga
        (60.5, 56.8, 3.0, 2.2, 14, p_hub),       # Urals
        (49.5, 40.5, 2.0, 1.5, 9, p_hub),        # Baku / Caucasus
        (71.5, 50.0, 4.0, 2.8, 12, p_hub),       # Kazakhstan
        (66.0, 41.0, 2.8, 1.8, 10, p_mid),       # Uzbekistan / Turkmenistan
        (82.9, 55.0, 3.0, 1.8, 7, p_hub),        # Novosibirsk / Kuzbass

        # --- Africa ---
        (3.4, 6.5, 1.5, 1.0, 6, p_hub),          # Lagos / Niger Delta
        (28.0, -26.2, 1.4, 1.2, 6, p_hub),       # Johannesburg / Highveld
        (31.0, -29.8, 1.0, 1.0, 4, p_hub),       # Durban
        (18.5, -33.9, 0.8, 0.8, 3, p_pin),       # Cape Town
        (3.0, 36.6, 2.8, 1.0, 7, p_mid),         # Algiers / Tunis
        (-6.8, 33.8, 1.4, 1.2, 5, p_pin),        # Morocco

        # --- South, East & Southeast Asia (Inset c) ---
        (67.2, 25.0, 1.4, 1.3, 6, p_hub),        # Karachi / Sindh
        (73.8, 31.5, 1.8, 1.6, 14, p_hub),       # Punjab / Lahore / Islamabad
        (77.2, 28.6, 2.2, 1.8, 24, p_dense),     # Delhi NCR / Haryana / W. UP
        (82.0, 25.8, 2.8, 1.6, 20, p_dense),     # Indo-Gangetic Plain / Bihar
        (88.3, 22.8, 2.0, 1.6, 18, p_hub),       # Kolkata / West Bengal / Bangladesh
        (72.6, 22.2, 1.8, 1.6, 16, p_hub),       # Gujarat
        (73.2, 18.8, 1.5, 1.5, 14, p_hub),       # Mumbai / Pune
        (79.5, 21.8, 2.4, 1.8, 15, p_mid),       # Central India coal belt
        (78.2, 16.5, 2.0, 2.0, 12, p_mid),       # Hyderabad / Deccan
        (78.2, 12.2, 1.8, 1.8, 12, p_hub),       # Bengaluru / Chennai
        (84.5, 20.5, 1.6, 1.5, 8, p_hub),        # Odisha coast
        (76.5, 9.5, 1.2, 1.2, 5, p_pin),         # Kerala / Tamil Nadu tip

        # China (bright cyan/blue outer shell with concentrated magenta core in North China!)
        (116.4, 39.2, 2.8, 2.0, 56, p_core),     # Beijing-Tianjin-Hebei magenta core
        (113.5, 36.8, 2.6, 2.0, 36, p_dense),    # Shanxi / Henan
        (118.5, 36.4, 2.4, 1.6, 30, p_hub),      # Shandong
        (120.2, 31.4, 2.5, 1.9, 44, p_hub),      # Yangtze River Delta / Shanghai
        (114.2, 30.8, 2.6, 2.0, 28, p_dense),    # Hubei / Hunan / Anhui
        (113.4, 23.0, 2.2, 1.6, 30, p_hub),      # Pearl River Delta / HK / Shenzhen
        (118.2, 25.4, 1.6, 1.6, 14, p_mid),      # Fujian coast
        (105.6, 30.4, 2.2, 1.8, 22, p_dense),    # Sichuan / Chongqing
        (108.9, 34.4, 2.0, 1.5, 14, p_mid),      # Xi'an / Shaanxi
        (103.5, 36.2, 1.8, 1.4, 8, p_mid),       # Lanzhou / Qinghai
        (123.5, 41.8, 2.4, 2.0, 24, p_hub),      # Liaoning / Shenyang / Dalian
        (126.2, 45.2, 2.2, 1.5, 10, p_mid),      # Jilin / Harbin
        (111.5, 40.8, 2.2, 1.4, 11, p_hub),      # Inner Mongolia
        (87.6, 43.8, 2.4, 1.4, 10, p_hub),       # Xinjiang / Urumqi
        (102.7, 25.0, 1.8, 1.5, 9, p_mid),       # Yunnan / Guangxi
        (109.5, 20.5, 1.5, 1.2, 6, p_mid),       # Hainan / Zhanjiang

        # Korea, Japan, Taiwan
        (127.6, 36.8, 1.3, 1.6, 18, p_hub),      # South Korea
        (135.5, 34.8, 1.6, 1.0, 18, p_hub),      # Kansai / Osaka / Nagoya
        (139.6, 35.6, 1.4, 1.0, 20, p_dense),    # Tokyo / Kanto
        (131.5, 33.6, 1.2, 1.0, 9, p_mid),       # Kyushu / Hiroshima
        (140.8, 39.2, 1.2, 1.8, 6, p_mid),       # Tohoku
        (141.6, 43.2, 1.0, 0.8, 4, p_mid),       # Hokkaido
        (120.9, 24.0, 0.7, 1.2, 8, p_hub),       # Taiwan

        # Southeast Asia
        (105.8, 21.0, 1.4, 1.0, 11, p_dense),    # Northern Vietnam
        (106.8, 10.8, 1.2, 1.0, 6, p_mid),       # Southern Vietnam
        (100.6, 13.8, 1.4, 1.2, 10, p_hub),      # Bangkok / Thailand
        (101.6, 3.2, 1.4, 1.6, 10, p_hub),       # Malay Peninsula / Singapore
        (98.5, 3.8, 1.2, 1.1, 4, p_mid),         # North Sumatra
        (96.2, 16.8, 1.0, 1.0, 4, p_pin),        # Myanmar
        (121.0, 14.4, 1.2, 1.5, 8, p_mid),       # Philippines / Manila
        (107.6, -6.9, 2.2, 0.8, 10, p_hub),      # Java
        (114.5, -1.5, 2.4, 1.8, 5, p_mid),       # Borneo

        # --- Oceania ---
        (145.0, -37.8, 1.2, 1.0, 6, p_mid),      # Melbourne
        (151.2, -33.8, 1.0, 1.0, 5, p_hub),      # Sydney / Newcastle
        (138.6, -34.9, 0.8, 0.8, 3, p_pin),      # Adelaide
        (153.0, -27.5, 0.8, 0.8, 3, p_mid),      # Brisbane
        (115.8, -32.0, 0.8, 0.8, 2, p_pin),      # Perth
        (174.8, -36.8, 1.0, 1.4, 4, p_hub),      # New Zealand North
        (172.6, -43.5, 0.8, 0.8, 3, p_hub),      # New Zealand South
    ]

    lons_list, lats_list, cls_list, scale_list = [], [], [], []
    for clon, clat, slon, slat, n_pts, probs in clusters:
        p = np.asarray(probs, dtype=np.float64)
        p /= p.sum()
        lons_list.append(rng.normal(clon, slon, size=n_pts))
        lats_list.append(rng.normal(clat, slat, size=n_pts))
        cls_list.append(rng.choice(5, size=n_pts, p=p))
        scale_list.append(rng.uniform(0.86, 1.15, size=n_pts))

    # Prominent iconic cyan/blue hubs matching the original figure's visual anchors
    anchor_hubs = [
        (-118.0, 56.0, 4, 1.16),   # Alberta north
        (-59.5, 13.0, 4, 1.18),    # Caribbean/Barbados
        (-34.8, -8.0, 4, 1.15),    # Recife NE Brazil
        (-47.5, -14.0, 2, 1.02),   # Central Brazil
        (58.5, 22.6, 4, 1.18),     # Oman tip (clean lone cyan bubble!)
        (37.5, 20.5, 4, 1.12),     # Red Sea central
        (31.2, 14.5, 1, 0.95),     # Sudan isolated dot in inset b
        (28.5, -30.5, 4, 1.22),    # South Africa SE
        (3.5, 6.2, 4, 1.14),       # Lagos
        (174.5, -37.2, 4, 1.14),   # NZ
        (151.0, -33.6, 3, 1.10),   # Sydney
        (145.0, -37.8, 3, 1.08),   # Melbourne
        (60.0, 55.0, 4, 1.18),     # Urals
        (88.0, 44.0, 4, 1.16),     # Xinjiang
        (100.2, 13.8, 4, 1.16),    # Thailand
        (120.5, 23.8, 4, 1.15),    # Taiwan
        (135.5, 34.8, 4, 1.20),    # Japan Kansai
        (139.8, 35.6, 4, 1.18),    # Japan Kanto
        (117.0, 39.0, 4, 1.22),    # North China
        (120.8, 31.2, 4, 1.22),    # East China
        (113.5, 22.8, 4, 1.18),    # South China
        (14.0, 50.8, 4, 1.16),     # Central Europe
        (3.5, 51.8, 4, 1.14),      # Benelux
        (-81.0, 40.5, 4, 1.18),    # US Midwest/East
        (-95.0, 29.8, 4, 1.16),    # Houston
        (-46.5, -23.5, 4, 1.18),   # Sao Paulo
        (-58.4, -34.6, 4, 1.16),   # Buenos Aires
        (18.5, -34.0, 0, 0.90),    # Cape Town tiny magenta dot
        (-73.0, -41.0, 0, 0.90),   # S Chile dot
        (-68.0, -25.0, 0, 0.90),   # Andes dot
        (-77.5, -2.0, 0, 0.90),    # Ecuador dot
    ]
    lons_list.append(np.array([a[0] for a in anchor_hubs]))
    lats_list.append(np.array([a[1] for a in anchor_hubs]))
    cls_list.append(np.array([a[2] for a in anchor_hubs], dtype=int))
    scale_list.append(np.array([a[3] for a in anchor_hubs]))

    lon = np.clip(np.concatenate(lons_list), -179.0, 179.0)
    lat = np.clip(np.concatenate(lats_list), -84.0, 84.0)
    cls_idx = np.concatenate(cls_list)
    scales = np.concatenate(scale_list)
    return lon, lat, cls_idx, scales


def _build_coast_segments(world_polys: dict[str, list[np.ndarray]]) -> list[np.ndarray]:
    """Strip shared internal land borders by quantized-segment deduplication, keeping outer coastlines."""
    # Map rounded undirected segment -> set of owning country codes
    edge_owners: dict[tuple[tuple[int, int], tuple[int, int]], set[str]] = {}
    all_edges: list[tuple[str, np.ndarray, np.ndarray, tuple[tuple[int, int], tuple[int, int]]]] = []
    # Quantize to 0.4 deg grid (Natural Earth 110m delta step is 0.2 deg)
    q = 2.5
    for code, rings in world_polys.items():
        for coords in rings:
            if len(coords) < 2:
                continue
            p0s = coords[:-1]
            p1s = coords[1:]
            for p0, p1 in zip(p0s, p1s):
                a = (int(round(p0[0] * q)), int(round(p0[1] * q)))
                b = (int(round(p1[0] * q)), int(round(p1[1] * q)))
                if a == b:
                    continue
                key = (a, b) if a <= b else (b, a)
                s = edge_owners.get(key)
                if s is None:
                    edge_owners[key] = {code}
                else:
                    s.add(code)
                all_edges.append((code, p0, p1, key))

    # Also build midpoint lookup at 0.6 deg for slightly offset shared borders
    mid_owners: dict[tuple[int, int], set[str]] = {}
    mq = 1.6
    for code, p0, p1, _ in all_edges:
        mk = (int(round(0.5 * (p0[0] + p1[0]) * mq)), int(round(0.5 * (p0[1] + p1[1]) * mq)))
        s = mid_owners.get(mk)
        if s is None:
            mid_owners[mk] = {code}
        else:
            s.add(code)

    # Keep only segments NOT shared by >=2 countries (true coastlines + sea margins)
    segs: list[np.ndarray] = []
    for code, p0, p1, key in all_edges:
        if len(edge_owners[key]) >= 2:
            continue
        mk = (int(round(0.5 * (p0[0] + p1[0]) * mq)), int(round(0.5 * (p0[1] + p1[1]) * mq)))
        # Neighbor midpoint check for tiny rounding mismatches along straight borders
        is_shared = len(mid_owners[mk]) >= 2
        if is_shared:
            continue
        segs.append(np.vstack([p0, p1]))
    return segs


def _draw_map_layer(
    ax: plt.Axes,
    coast_segs: list[np.ndarray],
    lon: np.ndarray,
    lat: np.ndarray,
    cls_idx: np.ndarray,
    scales: np.ndarray,
    colors: list[str],
    base_sizes: list[float],
    xlim: tuple[float, float],
    ylim: tuple[float, float],
    coast_lw: float = 0.55,
    edge_lw: float = 0.32,
) -> None:
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("auto")
    ax.set_xticks([])
    ax.set_yticks([])

    # Filter points inside slight padding of view window for speed and crisp clipping
    pad_x = (xlim[1] - xlim[0]) * 0.08
    pad_y = (ylim[1] - ylim[0]) * 0.08
    in_view = (
        (lon >= xlim[0] - pad_x)
        & (lon <= xlim[1] + pad_x)
        & (lat >= ylim[0] - pad_y)
        & (lat <= ylim[1] + pad_y)
    )

    # Draw largest class FIRST (zorder=1) so smallest magenta dots sit crisply on top (zorder=5)
    for c in (4, 3, 2, 1, 0):
        mask = in_view & (cls_idx == c)
        if not np.any(mask):
            continue
        ax.scatter(
            lon[mask],
            lat[mask],
            s=base_sizes[c] * (scales[mask] ** 2),
            c=colors[c],
            edgecolors="#222222",
            linewidths=edge_lw,
            alpha=0.94,
            zorder=1 + (4 - c),
        )

    # Draw coastlines ON TOP of bubbles (signature detail in the original figure!)
    lc = LineCollection(
        coast_segs,
        colors="#7E8285",
        linewidths=coast_lw,
        linestyles="solid",
        zorder=7,
    )
    ax.add_collection(lc)

    # Crisp black panel border
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#000000")
        sp.set_linewidth(1.65)
        sp.set_zorder(12)


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00250.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Reference dimensions: 1501 x 743 -> AR = 2.0202
    fig = plt.figure(figsize=(10.0, 4.95), facecolor="#FFFFFF")

    world_polys = load_world_lonlat()
    coast_segs = _build_coast_segments(world_polys)
    lon, lat, cls_idx, scales = _generate_emission_points()
    colors = _resolve_class_colors()

    # Exact Plate Carree extents derived from reference border pixel measurements
    main_xlim, main_ylim = (-180.0, 180.0), (-90.0, 90.0)
    box_a = ((-15.5, 40.2), (34.6, 70.0))     # Europe
    box_b = ((29.5, 62.3), (10.0, 38.0))      # Middle East
    box_c = ((60.0, 150.0), (4.5, 55.0))      # South & East Asia

    # Main world map panel: [left, bottom, width, height] in figure coords
    ax_main = fig.add_axes([0.0929, 0.1703, 0.8212, 0.8290], zorder=1)
    main_sizes = [4.5, 11.5, 32.0, 86.0, 195.0]
    _draw_map_layer(
        ax_main,
        coast_segs,
        lon,
        lat,
        cls_idx,
        scales,
        colors,
        main_sizes,
        main_xlim,
        main_ylim,
        coast_lw=0.55,
        edge_lw=0.28,
    )

    halo = [pe.withStroke(linewidth=2.8, foreground="#FFFFFF", alpha=0.92)]

    # Draw thick black locator rectangles (a, b, c) on the main map
    for label, (xl, yl), txt_dx, txt_dy in [
        ("a", box_a, 1.6, 1.2),
        ("b", box_b, 1.3, 1.2),
        ("c", box_c, 2.0, 1.6),
    ]:
        rect = Rectangle(
            (xl[0], yl[0]),
            xl[1] - xl[0],
            yl[1] - yl[0],
            fill=False,
            edgecolor="#000000",
            linewidth=1.65,
            zorder=10,
        )
        ax_main.add_patch(rect)
        ax_main.text(
            xl[0] + txt_dx,
            yl[1] - txt_dy,
            label,
            ha="left",
            va="top",
            fontfamily="DejaVu Sans",
            fontsize=14.5,
            fontweight="bold",
            color="#000000",
            path_effects=halo,
            zorder=11,
        )

    # Zoomed inset panels (exact positions matching reference overlaps)
    inset_specs = [
        ("a", [0.0005, 0.0202, 0.2590, 0.3324], box_a, [6.5, 16.5, 45.0, 122.0, 265.0], 0.60, 0.34),
        ("b", [0.0336, 0.3769, 0.1926, 0.3324], box_b, [6.0, 15.0, 40.0, 105.0, 220.0], 0.62, 0.36),
        ("c", [0.7022, 0.0202, 0.2968, 0.3324], box_c, [6.0, 15.5, 42.0, 114.0, 250.0], 0.58, 0.32),
    ]
    for label, pos, (xl, yl), sizes, clw, elw in inset_specs:
        ax_in = fig.add_axes(pos, zorder=8)
        _draw_map_layer(
            ax_in,
            coast_segs,
            lon,
            lat,
            cls_idx,
            scales,
            colors,
            sizes,
            xl,
            yl,
            coast_lw=clw,
            edge_lw=elw,
        )
        ax_in.text(
            0.022,
            0.968,
            label,
            transform=ax_in.transAxes,
            ha="left",
            va="top",
            fontfamily="DejaVu Sans",
            fontsize=15.0,
            fontweight="bold",
            color="#000000",
            path_effects=halo,
            zorder=13,
        )

    # Bottom-center legend (no box, exact positions matching reference)
    ax_leg = fig.add_axes([0.260, 0.005, 0.442, 0.158], zorder=4)
    ax_leg.set_facecolor("none")
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    ax_leg.text(
        0.50,
        0.80,
        "碳排放当量 (ktCO$_2$e, 100年)（分位数分级）",
        ha="center",
        va="center",
        fontsize=12.0,
        color="#111111",
    )

    leg_xs = [0.165, 0.332, 0.498, 0.665, 0.855]
    leg_sizes = [18.0, 42.0, 82.0, 148.0, 245.0]
    leg_labels = ["0–48", "48–147", "147–320", "320–694", "694–29,995"]
    for i, (lx, ls, lbl) in enumerate(zip(leg_xs, leg_sizes, leg_labels)):
        ax_leg.scatter(
            [lx],
            [0.42],
            s=ls,
            c=colors[i],
            edgecolors="#222222",
            linewidths=0.45,
            alpha=0.95,
            zorder=3,
        )
        ax_leg.text(
            lx,
            0.12,
            lbl,
            ha="center",
            va="center",
            fontsize=10.4,
            color="#111111",
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.008, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
