import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter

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

# ---------------------------------------------------------------------------
# Inlined offline Natural Earth 110m world polygons (176 ISO-3 countries)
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
# Color palette & recolor support
# ---------------------------------------------------------------------------
_DEFAULT_BINS = ["#004DA8", "#00A9E6", "#73DFFF", "#FFBEBE", "#FF7F7F", "#730000"]


def resolve_bin_colors() -> list[str]:
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.06, 0.94, 6)]
    if pal_name or custom_raw:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            cm = LinearSegmentedColormap.from_list("recolor_bins", pal, N=256)
            return [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.04, 0.96, 6)]
    return list(_DEFAULT_BINS)


# ---------------------------------------------------------------------------
# North Polar Lambert Azimuthal Equal-Area projection (lon_0 = -10 deg)
# ---------------------------------------------------------------------------
_LON0 = -8.0


def proj_polar(lons: np.ndarray, lats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Project (lon, lat) in degrees to North Polar LAEA (x, y) in unit-sphere rad."""
    dlon = np.deg2rad(lons - _LON0)
    colat = np.deg2rad(np.clip(90.0 - lats, 0.0, 120.0))
    r = 2.0 * np.sin(0.5 * colat)
    x = r * np.sin(dlon)
    y = -r * np.cos(dlon)
    return x, y


def inv_proj_polar(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Inverse North Polar LAEA: (x, y) -> (lon, lat) in degrees."""
    r = np.hypot(x, y)
    r_clip = np.clip(r * 0.5, 0.0, 1.0)
    colat = 2.0 * np.arcsin(r_clip)
    lat = 90.0 - np.rad2deg(colat)
    lon = (np.rad2deg(np.arctan2(x, -y)) + _LON0 + 180.0) % 360.0 - 180.0
    return lon, lat


def _subdivide_ring(ring: np.ndarray, max_deg: float = 2.0) -> np.ndarray:
    """Insert intermediate vertices along long segments so polar arcs curve smoothly."""
    pts = [ring[0]]
    for i in range(len(ring) - 1):
        p0, p1 = ring[i], ring[i + 1]
        dist = max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1]))
        if dist > max_deg and abs(p1[0] - p0[0]) < 180.0:
            n = int(np.ceil(dist / max_deg))
            for k in range(1, n + 1):
                t = k / n
                pts.append(p0 * (1.0 - t) + p1 * t)
        else:
            pts.append(p1)
    return np.asarray(pts, dtype=np.float64)


# ---------------------------------------------------------------------------
# Map extent & rasterized land masks
# ---------------------------------------------------------------------------
_XLIM = (-0.755, 0.755)
_YLIM = (-0.635, 0.675)


def build_polar_geometry(world: dict[str, list[np.ndarray]]):
    """Collect northern hemisphere country polygons projected to polar (x, y)."""
    land_polys: list[tuple[str, np.ndarray]] = []
    for iso, rings in world.items():
        for ring in rings:
            if np.max(ring[:, 1]) < 36.0:
                continue
            r_sub = _subdivide_ring(ring, max_deg=2.0)
            px, py = proj_polar(r_sub[:, 0], r_sub[:, 1])
            xy = np.column_stack([px, py])
            if (
                np.max(xy[:, 0]) < _XLIM[0] - 0.12
                or np.min(xy[:, 0]) > _XLIM[1] + 0.12
                or np.max(xy[:, 1]) < _YLIM[0] - 0.12
                or np.min(xy[:, 1]) > _YLIM[1] + 0.12
            ):
                continue
            land_polys.append((iso, xy))
    return land_polys


def rasterize_land_mask(
    land_polys: list[tuple[str, np.ndarray]],
    nx: int,
    ny: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Rasterize land mask and circumpolar boreal/Arctic study domain mask."""
    xs = np.linspace(_XLIM[0], _XLIM[1], nx)
    ys = np.linspace(_YLIM[0], _YLIM[1], ny)
    XX, YY = np.meshgrid(xs, ys)
    pts = np.column_stack([XX.ravel(), YY.ravel()])

    land = np.zeros(pts.shape[0], dtype=bool)
    is_grl = np.zeros(pts.shape[0], dtype=bool)
    is_isl = np.zeros(pts.shape[0], dtype=bool)
    is_can = np.zeros(pts.shape[0], dtype=bool)
    is_usa = np.zeros(pts.shape[0], dtype=bool)
    is_rus = np.zeros(pts.shape[0], dtype=bool)
    is_fen = np.zeros(pts.shape[0], dtype=bool)

    fen_codes = {"NOR", "SWE", "FIN"}
    for iso, xy in land_polys:
        path = MplPath(xy)
        inside = path.contains_points(pts)
        land |= inside
        if iso == "GRL":
            is_grl |= inside
        elif iso == "ISL":
            is_isl |= inside
        elif iso == "CAN":
            is_can |= inside
        elif iso == "USA":
            is_usa |= inside
        elif iso == "RUS":
            is_rus |= inside
        elif iso in fen_codes:
            is_fen |= inside

    LON, LAT = inv_proj_polar(XX, YY)
    land = land.reshape(ny, nx)
    is_grl = is_grl.reshape(ny, nx)
    is_isl = is_isl.reshape(ny, nx)
    is_can = is_can.reshape(ny, nx)
    is_usa = is_usa.reshape(ny, nx)
    is_rus = is_rus.reshape(ny, nx)
    is_fen = is_fen.reshape(ny, nx)

    # Circumpolar permafrost / boreal domain mask matching reference
    domain = np.zeros((ny, nx), dtype=bool)

    # Alaska
    domain |= is_usa & (LAT >= 57.5) & (LON < -130.0)
    # Canada (exclude high Arctic archipelago interiors except southern islands & edges)
    can_south = is_can & (LAT >= 51.0) & (LAT <= 72.5)
    # Keep northern Quebec / Labrador / mainland tundra / southern Baffin
    archipelago_hole = (
        (LAT > 71.0) & (LON > -126.0) & (LON < -64.0)
        & ~((LON > -82.0) & (LAT < 73.5) & (LAT > 67.0))
    )
    baffin_inner = (LAT > 65.5) & (LAT < 72.0) & (LON > -78.0) & (LON < -64.0)
    # Allow sparse edges on Baffin, mostly mask out interior
    domain |= can_south & ~archipelago_hole & ~(baffin_inner & (LAT > 68.2))
    # Southern boundary of boreal zone in Western/Eastern Canada
    west_can_cut = is_can & (LON < -118.0) & (LAT < 54.5)
    central_can_cut = is_can & (LON >= -118.0) & (LON < -88.0) & (LAT < 51.8)
    east_can_cut = is_can & (LON >= -88.0) & (LAT < 50.8)
    domain &= ~(west_can_cut | central_can_cut | east_can_cut)

    # Iceland
    domain |= is_isl

    # Fennoscandia (Norway, Sweden, Finland; mask out Svalbard > 74N)
    domain |= is_fen & (LAT >= 57.2) & (LAT <= 73.5)

    # Russia / Siberia (northern Eurasia above ~54-59N boreal limit)
    rus_south_lim = (
        55.2
        + 2.8 * np.exp(-((LON - 40.0) / 22.0) ** 2)
        - 2.2 * np.exp(-((LON - 95.0) / 25.0) ** 2)
        + 1.8 * np.exp(-((LON - 155.0) / 22.0) ** 2)
    )
    # Slightly higher southern cutoff on European Russia west of Urals
    rus_south_lim = np.where(LON < 55.0, np.maximum(rus_south_lim, 56.5), rus_south_lim)
    # Mask out far-north Russian islands (Novaya Zemlya north tip, Severnaya Zemlya, Franz Josef)
    rus_high_islands = (LAT > 74.5) & (LON > 42.0) & (LON < 115.0)
    rus_far_east_tip = (LON > 175.0) | (LON < -165.0)
    domain |= is_rus & ((LAT >= rus_south_lim) | (rus_far_east_tip & (LAT >= 61.0))) & ~rus_high_islands

    # Strictly keep Greenland uncolored gray
    domain &= ~is_grl

    return XX, YY, LON, LAT, domain


def _fbm(shape: tuple[int, int], seed: int, scales: tuple[float, ...], weights: tuple[float, ...]) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros(shape, dtype=np.float64)
    for sc, w in zip(scales, weights):
        raw = rng.standard_normal(shape)
        sm = gaussian_filter(raw, sigma=sc, mode="nearest") if sc > 0 else raw
        std = sm.std()
        if std > 1e-8:
            sm /= std
        acc += w * sm
    std = acc.std()
    return acc / std if std > 1e-8 else acc


def _bin_values(val: np.ndarray, edges: list[float]) -> np.ndarray:
    """Map continuous field to integer bin indices 0..5 using explicit thresholds."""
    return np.digitize(val, edges[1:-1], right=False).astype(np.float64)


def _quantize_latlon(
    val: np.ndarray,
    LON: np.ndarray,
    LAT: np.ndarray,
    domain: np.ndarray,
    dlat: float,
    dlon_eq: float,
    rng_seed: int,
    noise_amp: float = 0.0,
) -> np.ndarray:
    """Aggregate fine field onto discrete reduced lat-lon grid blocks (no continuous swirling)."""
    out = np.full_like(val, np.nan, dtype=np.float64)
    lat_idx = np.floor((LAT + 90.0) / dlat).astype(np.int32)
    lon_norm = (LON + 180.0) % 360.0
    rng = np.random.default_rng(rng_seed)

    # Process each discrete latitude band separately using its fixed band-center cos(lat)
    for lb in np.unique(lat_idx[domain]):
        band_mask = domain & (lat_idx == lb)
        if not np.any(band_mask):
            continue
        lat_c = (lb + 0.5) * dlat - 90.0
        n_lon = max(16, int(round(360.0 * max(np.cos(np.deg2rad(lat_c)), 0.12) / dlon_eq)))
        dlon_band = 360.0 / n_lon
        lon_idx_band = np.floor(lon_norm[band_mask] / dlon_band).astype(np.int32)
        vals_band = val[band_mask]
        agg_band = np.empty_like(vals_band)
        for lo in np.unique(lon_idx_band):
            cm = lon_idx_band == lo
            mean_v = float(np.nanmean(vals_band[cm]))
            if noise_amp > 0:
                mean_v += rng.normal(0.0, noise_amp)
            agg_band[cm] = mean_v
        out[band_mask] = agg_band
    return out


# ---------------------------------------------------------------------------
# Generate synthetic fields matched closely to the 8 reference panels
# ---------------------------------------------------------------------------
def build_fields(LON: np.ndarray, LAT: np.ndarray, domain: np.ndarray):
    ny, nx = LON.shape
    # Reusable spatial terms (Gaussian lobes in lon-lat space)
    def lobe(lon0: float, lat0: float, slon: float, slat: float) -> np.ndarray:
        dl = ((LON - lon0 + 180.0) % 360.0) - 180.0
        return np.exp(-0.5 * ((dl / slon) ** 2 + ((LAT - lat0) / slat) ** 2))

    # Common boreal vs tundra gradient
    n_coarse = _fbm((ny, nx), 11, (22.0, 9.0, 3.5), (0.55, 0.30, 0.15))
    n_fine = _fbm((ny, nx), 23, (4.5, 1.8, 0.65, 0.0), (0.35, 0.30, 0.22, 0.13))
    n_fine2 = _fbm((ny, nx), 37, (6.0, 2.2, 0.8, 0.0), (0.38, 0.28, 0.20, 0.14))
    n_inv_a = _fbm((ny, nx), 51, (16.0, 6.0, 2.0), (0.50, 0.32, 0.18))
    n_inv_b = _fbm((ny, nx), 67, (12.0, 4.5, 1.5), (0.40, 0.35, 0.25))
    n_cmip_a = _fbm((ny, nx), 79, (18.0, 7.0, 2.2), (0.50, 0.30, 0.20))
    n_cmip_b = _fbm((ny, nx), 93, (11.0, 4.0, 1.3), (0.38, 0.34, 0.28))

    # --- Row a: Mean annual NEE (g C m-2 yr-1), edges [-inf, -50, -30, 0, 30, 50, inf] ---
    a_edges = [-1e9, -50.0, -30.0, 0.0, 30.0, 50.0, 1e9]

    # a2: Upscaling (fine pixel detail, balanced pastel pink tundra & deep/medium blue boreal)
    f_a_up = (
        -21.0
        + 2.5 * (LAT - 63.0)
        + 52.0 * lobe(-68.0, 58.0, 14.0, 5.8)   # Quebec / Labrador source hotspot
        + 36.0 * lobe(-156.0, 68.5, 16.0, 4.8)  # Northern Alaska tundra source
        + 30.0 * lobe(112.0, 66.5, 30.0, 5.8)   # Broad central-north Siberia pale-pink band
        + 26.0 * lobe(158.0, 67.5, 20.0, 4.8)   # Chukotka / NE Siberia
        - 32.0 * lobe(90.0, 58.2, 34.0, 4.6)    # Southern Siberia sink
        - 30.0 * lobe(132.0, 59.0, 24.0, 4.4)   # SE Siberia sink
        - 30.0 * lobe(44.0, 61.5, 19.0, 4.8)    # European Russia sink
        - 26.0 * lobe(22.0, 63.5, 14.0, 4.8)    # Fennoscandia sink
        - 30.0 * lobe(-118.0, 58.5, 19.0, 4.6)  # Western Canada boreal sink
        + 15.0 * n_coarse
        + 23.0 * n_fine
    )
    a2_bins = _bin_values(np.where(domain, f_a_up, np.nan), a_edges)
    a2_bins[~domain] = np.nan

    # a3: Inversion (chunky discrete grid blocks: deep blue boreal belt, wide pink Arctic tundra belt)
    f_a_inv = (
        -35.0
        + 4.4 * (LAT - 63.0)
        - 30.0 * lobe(94.0, 60.2, 42.0, 4.0)    # Wide deep-blue Siberian boreal belt
        - 34.0 * lobe(34.0, 61.5, 20.0, 4.4)    # Deep-blue Scandinavia/NW Russia belt
        - 33.0 * lobe(-115.0, 60.8, 26.0, 4.2)  # Wide deep-blue Canadian boreal belt
        + 36.0 * lobe(166.0, 67.5, 26.0, 6.2)   # Broad pink Chukotka / Bering Strait
        + 32.0 * lobe(-152.0, 68.8, 22.0, 5.2)  # Pink Alaska North Slope
        + 32.0 * lobe(-66.0, 56.5, 15.0, 6.0)   # Pink northern Quebec / Labrador
        + 78.0 * lobe(-19.0, 65.0, 6.0, 2.5)    # Dark maroon Iceland
        + 28.0 * lobe(88.0, 70.0, 32.0, 4.5)    # Pink Arctic Siberia coast
        + 16.0 * n_inv_a
    )
    f_a_inv_q = _quantize_latlon(f_a_inv, LON, LAT, domain, dlat=1.85, dlon_eq=2.05, rng_seed=101, noise_amp=8.5)
    a3_bins = _bin_values(f_a_inv_q, a_edges)
    a3_bins[~domain] = np.nan

    # a4: CMIP6 (dominated by light sky-cyan -29 to 0, thinner medium-blue southern rim, sparse pink)
    f_a_cmip = (
        -13.5
        + 0.65 * (LAT - 64.0)
        - 20.0 * lobe(80.0, 56.5, 36.0, 3.0)    # Medium-blue southern Siberia rim
        - 22.0 * lobe(18.0, 60.2, 15.0, 3.2)    # Medium-blue southern Sweden/Finland
        - 22.0 * lobe(-122.0, 55.8, 18.0, 3.0)  # Medium-blue western Canada rim
        - 16.0 * lobe(145.0, 59.5, 18.0, 3.2)   # Blue far east Siberia
        + 21.0 * lobe(-66.0, 57.5, 11.0, 4.5)   # Pale pink Quebec/Labrador coast
        + 20.0 * lobe(-19.0, 65.0, 6.0, 2.8)    # Pale pink Iceland
        + 16.0 * lobe(-76.0, 66.0, 9.0, 3.2)    # Pale pink Baffin edge
        + 15.0 * lobe(170.0, 66.5, 14.0, 3.2)   # Pale pink Chukotka edge
        + 9.5 * n_cmip_a
    )
    f_a_cmip_q = _quantize_latlon(f_a_cmip, LON, LAT, domain, dlat=1.05, dlon_eq=1.18, rng_seed=102, noise_amp=3.8)
    a4_bins = _bin_values(f_a_cmip_q, a_edges)
    a4_bins[~domain] = np.nan

    # --- Row b: Annual NEE trend (g C m-2 yr-1), edges [-inf, -2, -1, 0, 1, 2.1, inf] ---
    b_edges = [-1e9, -2.0, -1.0, 0.0, 1.0, 2.1, 1e9]

    # b2: Upscaling trend (fine pixel, predominantly blue with central Siberia dark-blue pool & pink patches)
    f_b_up = (
        -0.65
        + 0.045 * (LAT - 64.0)
        - 1.15 * lobe(108.0, 64.0, 22.0, 5.5)   # Strong deep-blue pool central-east Siberia
        - 0.70 * lobe(45.0, 61.5, 22.0, 4.5)    # Medium-blue European Russia
        - 0.55 * lobe(-110.0, 60.0, 20.0, 4.5)  # Blue western Canada
        + 1.05 * lobe(-68.0, 57.5, 13.0, 5.5)   # Pink eastern Canada / Quebec
        + 0.85 * lobe(150.0, 68.0, 18.0, 4.5)   # Pink NE Siberia
        + 0.80 * lobe(-156.0, 68.5, 14.0, 4.2)  # Pink northern Alaska
        + 0.75 * lobe(75.0, 69.5, 18.0, 3.8)    # Pink Arctic Siberia coast
        + 0.45 * n_coarse
        + 0.85 * n_fine2
    )
    b2_bins = _bin_values(np.where(domain, f_b_up, np.nan), b_edges)
    b2_bins[~domain] = np.nan

    # b3: Inversion trend (chunky discrete grid blocks, vivid balanced 6-color mosaic)
    f_b_inv = (
        -0.12
        + 0.08 * (LAT - 64.5)
        - 1.55 * lobe(88.0, 59.5, 26.0, 4.2)    # Deep-blue southern Siberia block
        - 1.15 * lobe(-106.0, 58.0, 16.0, 4.2)  # Deep-blue central Canada
        + 1.65 * lobe(-146.0, 66.5, 12.0, 4.2)  # Maroon/red Alaska-Yukon
        + 1.45 * lobe(-68.0, 57.0, 12.0, 5.0)   # Pink/maroon Quebec-Labrador
        + 1.45 * lobe(166.0, 67.0, 18.0, 4.8)   # Pink/red Chukotka
        + 2.35 * lobe(-19.0, 65.0, 6.0, 2.5)    # Dark maroon Iceland
        + 1.35 * lobe(24.0, 64.0, 12.0, 4.5)    # Pink/maroon Scandinavia
        + 1.18 * n_inv_b
    )
    f_b_inv_q = _quantize_latlon(f_b_inv, LON, LAT, domain, dlat=1.85, dlon_eq=2.05, rng_seed=201, noise_amp=1.08)
    b3_bins = _bin_values(f_b_inv_q, b_edges)
    b3_bins[~domain] = np.nan

    # b4: CMIP6 trend (medium discrete blocks, mostly cyan/blue with mottled pink & rare maroon)
    f_b_cmip = (
        -0.38
        + 0.03 * (LAT - 64.0)
        - 0.72 * lobe(90.0, 58.5, 28.0, 4.0)
        - 0.65 * lobe(-118.0, 60.5, 18.0, 4.5)
        + 0.85 * lobe(-68.0, 58.0, 11.0, 4.8)
        + 0.78 * lobe(158.0, 67.5, 16.0, 4.2)
        + 0.72 * lobe(26.0, 63.0, 12.0, 4.5)
        + 0.75 * n_cmip_b
    )
    f_b_cmip_q = _quantize_latlon(f_b_cmip, LON, LAT, domain, dlat=1.05, dlon_eq=1.18, rng_seed=202, noise_amp=0.68)
    b4_bins = _bin_values(f_b_cmip_q, b_edges)
    b4_bins[~domain] = np.nan

    return a2_bins, a3_bins, a4_bins, b2_bins, b3_bins, b4_bins


# ---------------------------------------------------------------------------
# In situ observation stations (lon, lat, bin_idx 0..5)
# ---------------------------------------------------------------------------
_STATIONS_A = [
    # Alaska North Slope & interior
    (-156.6, 71.3, 5), (-155.2, 70.6, 5), (-149.6, 68.6, 3), (-149.3, 68.9, 5),
    (-145.7, 68.2, 2), (-148.0, 64.9, 2), (-165.4, 64.5, 1), (-161.2, 61.3, 1),
    # Western & Northern Canada
    (-138.2, 68.4, 1), (-133.5, 68.7, 2), (-133.0, 64.9, 0), (-123.3, 61.8, 1),
    (-118.4, 62.5, 5), (-115.4, 62.5, 5), (-113.5, 56.5, 0), (-105.0, 54.5, 2),
    (-94.1, 58.7, 1), (-76.5, 62.2, 2),
    # Greenland coast & Svalbard
    (-51.7, 64.2, 1), (-20.6, 74.5, 0), (15.6, 78.2, 1),
    # Fennoscandia (Norway, Sweden, Finland)
    (18.8, 68.4, 1), (19.6, 67.1, 2), (20.2, 64.3, 2), (17.5, 60.4, 0),
    (24.2, 67.4, 2), (26.6, 67.4, 1), (24.3, 61.8, 0), (27.1, 69.0, 3),
    (14.5, 62.0, 2), (15.8, 60.8, 5), (12.1, 63.3, 2), (11.5, 60.2, 3),
    (13.2, 59.5, 1), (21.5, 65.8, 1),
    # Russia / Siberia
    (31.0, 64.5, 0), (61.5, 67.2, 2), (83.2, 69.4, 3), (126.5, 72.4, 5),
    (128.0, 66.8, 2), (147.8, 70.8, 3), (161.3, 68.7, 5), (176.2, 64.7, 0),
]

_STATIONS_B = [
    # Alaska North Slope (maroon warming/source trend)
    (-156.6, 71.3, 5), (-155.1, 70.5, 5),
    # Western Canada (maroon) & Hudson margin (deep blue)
    (-119.5, 62.6, 5), (-118.2, 62.1, 5), (-105.0, 54.8, 0),
    # Fennoscandia (maroon, pink, deep blue)
    (18.8, 68.3, 5), (19.4, 67.1, 5), (20.1, 65.3, 3), (17.5, 60.6, 0),
    (14.2, 61.5, 5),
]


# ---------------------------------------------------------------------------
# Panel drawing helpers
# ---------------------------------------------------------------------------
def _plot_base_map(ax: plt.Axes, land_polys: list[tuple[str, np.ndarray]], data_grid=None, cmap=None, norm=None):
    ax.set_facecolor("#FFFFFF")
    # Fill land in flat #E0E0E0 light gray
    for _iso, xy in land_polys:
        patch = PathPatch(
            MplPath(xy),
            facecolor="#E0E0E0",
            edgecolor="none",
            zorder=1,
        )
        ax.add_patch(patch)

    # Raster data layer over land
    if data_grid is not None and cmap is not None and norm is not None:
        ax.imshow(
            data_grid,
            extent=[_XLIM[0], _XLIM[1], _YLIM[0], _YLIM[1]],
            origin="lower",
            interpolation="nearest",
            cmap=cmap,
            norm=norm,
            zorder=2,
            aspect="auto",
        )

    # Crisp thin gray coastline & country border outlines drawn ABOVE raster
    for _iso, xy in land_polys:
        ax.plot(xy[:, 0], xy[:, 1], color="#636363", linewidth=0.48, zorder=3)

    ax.set_xlim(_XLIM)
    ax.set_ylim(_YLIM)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.85)


def _plot_stations(ax: plt.Axes, stations: list[tuple[float, float, int]], bin_colors: list[str], size: float = 44.0):
    lons = np.array([s[0] for s in stations])
    lats = np.array([s[1] for s in stations])
    cols = [bin_colors[s[2]] for s in stations]
    px, py = proj_polar(lons, lats)
    ax.scatter(
        px,
        py,
        s=size,
        c=cols,
        edgecolors="#0B0B0B",
        linewidths=1.05,
        zorder=5,
    )


def _draw_centered_legend(
    fig: plt.Figure,
    y_center: float,
    title: str,
    labels: list[str],
    bin_colors: list[str],
    renderer,
):
    """Draw a publication-style centered horizontal legend strip with exact measured spacing."""
    fig_w, fig_h = fig.get_size_inches() * fig.dpi
    sw_w_px = fig_h * 0.0255
    sw_h_px = fig_h * 0.0255
    gap_title_px = fig_w * 0.011
    gap_sw_lbl_px = fig_w * 0.0055
    gap_item_px = fig_w * 0.019

    # Create temporary invisible text objects to measure exact pixel widths
    t_title = fig.text(0.5, y_center, title, fontsize=10.6, va="center", ha="left", color="#111111")
    w_title = t_title.get_window_extent(renderer=renderer).width

    t_labels = []
    w_labels = []
    for lbl in labels:
        tl = fig.text(0.5, y_center, lbl, fontsize=10.1, va="center", ha="left", color="#111111")
        t_labels.append(tl)
        w_labels.append(tl.get_window_extent(renderer=renderer).width)

    total_w = w_title + gap_title_px
    for i, wl in enumerate(w_labels):
        total_w += sw_w_px + gap_sw_lbl_px + wl
        if i < len(w_labels) - 1:
            total_w += gap_item_px

    cur_x = (fig_w - total_w) * 0.5
    t_title.set_position((cur_x / fig_w, y_center))
    cur_x += w_title + gap_title_px

    sw_w = sw_w_px / fig_w
    sw_h = sw_h_px / fig_h
    for color, tl, wl in zip(bin_colors, t_labels, w_labels):
        rect = Rectangle(
            (cur_x / fig_w, y_center - sw_h * 0.5),
            sw_w,
            sw_h,
            transform=fig.transFigure,
            facecolor=color,
            edgecolor="#111111",
            linewidth=0.75,
            zorder=10,
        )
        fig.patches.append(rect)
        cur_x += sw_w_px + gap_sw_lbl_px
        tl.set_position((cur_x / fig_w, y_center))
        cur_x += wl + gap_item_px


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    bin_colors = resolve_bin_colors()
    cmap = ListedColormap(bin_colors)
    cmap.set_bad(color=(0, 0, 0, 0))
    norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5], ncolors=6)

    world = load_world_lonlat()
    land_polys = build_polar_geometry(world)

    # Fine polar raster grid (300 x 256 gives crisp satellite-style pixel density in Upscaling)
    _XX, _YY, LON, LAT, domain = rasterize_land_mask(land_polys, nx=300, ny=256)
    a2_bins, a3_bins, a4_bins, b2_bins, b3_bins, b4_bins = build_fields(LON, LAT, domain)

    # Exact reference aspect ratio: 1808 / 956 = 1.8912
    fig = plt.figure(figsize=(12.0, 6.345), facecolor="#FFFFFF")

    pw = 0.2415
    gx = 0.0085
    x0 = (1.0 - (4 * pw + 3 * gx)) * 0.5
    ph = 0.392
    y_bot_a = 0.576
    y_bot_b = 0.056

    col_titles = ["现场观测", "尺度上推", "反演模拟", "多模式集成"]
    row_a_grids = [None, a2_bins, a3_bins, a4_bins]
    row_b_grids = [None, b2_bins, b3_bins, b4_bins]

    # Row panel labels a & b (bold, top-left above first panel)
    fig.text(x0 - 0.001, y_bot_a + ph + 0.007, "a", fontsize=15.0, fontweight="bold", va="bottom", ha="left", color="#000000")
    fig.text(x0 - 0.001, y_bot_b + ph + 0.007, "b", fontsize=15.0, fontweight="bold", va="bottom", ha="left", color="#000000")

    for j in range(4):
        xp = x0 + j * (pw + gx)

        # Row a subplot
        ax_a = fig.add_axes([xp, y_bot_a, pw, ph])
        _plot_base_map(ax_a, land_polys, row_a_grids[j], cmap, norm)
        if j == 0:
            _plot_stations(ax_a, _STATIONS_A, bin_colors, size=46.0)
        ax_a.text(
            0.032,
            0.945,
            col_titles[j],
            transform=ax_a.transAxes,
            fontsize=11.0,
            va="top",
            ha="left",
            color="#111111",
            zorder=8,
        )

        # Row b subplot
        ax_b = fig.add_axes([xp, y_bot_b, pw, ph])
        _plot_base_map(ax_b, land_polys, row_b_grids[j], cmap, norm)
        if j == 0:
            _plot_stations(ax_b, _STATIONS_B, bin_colors, size=46.0)
        ax_b.text(
            0.032,
            0.945,
            col_titles[j],
            transform=ax_b.transAxes,
            fontsize=11.0,
            va="top",
            ha="left",
            color="#111111",
            zorder=8,
        )

    # Render once to measure exact text extents for pixel-perfect centered legends
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()

    _draw_centered_legend(
        fig,
        y_center=0.538,
        title=r"2001–2020 年平均净通量 ($\mathrm{g\ C\ m^{-2}\ yr^{-1}}$)",
        labels=["$<-50$", "$-49$ 至 $-30$", "$-29$ 至 $0$", "1 至 30", "31 至 50", "$>50$"],
        bin_colors=bin_colors,
        renderer=renderer,
    )
    _draw_centered_legend(
        fig,
        y_center=0.020,
        title=r"2001–2020 年净通量趋势 ($\mathrm{g\ C\ m^{-2}\ yr^{-1}}$)",
        labels=["$<-2$", "$-1.9$ 至 $-1.0$", "$-0.9$ 至 $0$", "0.1 至 1.0", "1.1 至 2.0", "$>2.1$"],
        bin_colors=bin_colors,
        renderer=renderer,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
