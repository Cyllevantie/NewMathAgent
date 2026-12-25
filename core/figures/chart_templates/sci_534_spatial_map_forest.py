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
from matplotlib.patches import Rectangle
import matplotlib.patheffects as pe
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt, gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# ---------------------------------------------------------------------------
# Standalone Natural Earth 110m world polygons (Robinson projection)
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

_ROB_LATS = np.arange(0.0, 95.0, 5.0)
_ROB_X = np.array([
    1.0000, 0.9986, 0.9954, 0.9900, 0.9822, 0.9730, 0.9600, 0.9427, 0.9216, 0.8962,
    0.8679, 0.8350, 0.7986, 0.7597, 0.7186, 0.6732, 0.6213, 0.5722, 0.5322,
])
_ROB_Y = np.array([
    0.0000, 0.0620, 0.1240, 0.1860, 0.2480, 0.3100, 0.3720, 0.4340, 0.4958, 0.5571,
    0.6176, 0.6769, 0.7346, 0.7903, 0.8435, 0.8936, 0.9394, 0.9761, 1.0000,
])
_CS_X = CubicSpline(_ROB_LATS, _ROB_X, bc_type="natural")
_CS_Y = CubicSpline(_ROB_LATS, _ROB_Y, bc_type="natural")


def project_robinson(lons: np.ndarray, lats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    al = np.clip(np.abs(lats), 0.0, 90.0)
    return 0.8487 * _CS_X(al) * np.deg2rad(lons), 1.3523 * _CS_Y(al) * np.sign(lats)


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
# Color system & theme recolor hook
# ---------------------------------------------------------------------------
def _build_colormaps():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    # Exact reference sampled ramps (low -> high)
    pot_hex = [
        "#FCF370", "#F3DF64", "#E1B84C", "#CF9135",
        "#BD6A1D", "#AA4E13", "#96370D", "#831F06", "#6F0700",
    ]
    cov_hex = [
        "#D7F2ED", "#C5E2DB", "#9FC3B8", "#7AA495",
        "#548473", "#407263", "#32665B", "#235A52", "#154E49",
    ]

    if recolor:
        pal = get_palette("auto")
        if cmap_env:
            cmap_pot = plt.get_cmap(cmap_env)
        else:
            c0 = pal[0] if len(pal) > 0 else "#4DBBD5"
            c1 = pal[2] if len(pal) > 2 else "#00A087"
            c2 = pal[3] if len(pal) > 3 else "#3C5488"
            cmap_pot = LinearSegmentedColormap.from_list("pot_theme", ["#F2F6FA", c0, c2], N=256)
        # Contrasting cover ramp driven by palette
        cov_low = "#FCE8E6"
        cov_mid = pal[1] if len(pal) > 1 else "#E64B35"
        cov_high = pal[4] if len(pal) > 4 else "#841F27"
        if cov_mid.lower() == cov_high.lower():
            cov_high = "#2C1654"
        cmap_cov = LinearSegmentedColormap.from_list("cov_theme", [cov_low, cov_mid, cov_high], N=256)
        land_rgb = np.array([205, 210, 222], dtype=np.float32) / 255.0
    else:
        cmap_pot = LinearSegmentedColormap.from_list("pot_ref", pot_hex, N=256)
        cmap_cov = LinearSegmentedColormap.from_list("cov_ref", cov_hex, N=256)
        land_rgb = np.array([0xB2, 0xB2, 0xB2], dtype=np.float32) / 255.0

    return cmap_pot, cmap_cov, land_rgb, recolor


# ---------------------------------------------------------------------------
# Fast multi-scale noise helpers
# ---------------------------------------------------------------------------
def _norm01(arr: np.ndarray, lo_p: float = 0.0, hi_p: float = 100.0) -> np.ndarray:
    lo = float(np.percentile(arr, lo_p))
    hi = float(np.percentile(arr, hi_p))
    if hi - lo < 1e-9:
        return np.zeros_like(arr, dtype=np.float32)
    return np.clip((arr - lo) / (hi - lo), 0.0, 1.0).astype(np.float32)


def _fbm(h: int, w: int, sigmas: list[float], weights: list[float], seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    base = rng.standard_normal((h, w)).astype(np.float32)
    for idx, (s, wt) in enumerate(zip(sigmas, weights)):
        n = base if idx == 0 else rng.standard_normal((h, w)).astype(np.float32)
        layer = gaussian_filter(n, sigma=s, mode="nearest") if s > 0 else n
        layer = (layer - layer.mean()) / (layer.std() + 1e-8)
        acc += wt * layer
    return _norm01(acc, 1.0, 99.0)


def _ridged_fbm(h: int, w: int, sigmas: list[float], weights: list[float], seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    for s, wt in zip(sigmas, weights):
        n = rng.standard_normal((h, w)).astype(np.float32)
        layer = gaussian_filter(n, sigma=s, mode="nearest")
        layer = (layer - layer.mean()) / (layer.std() + 1e-8)
        ridge = 1.0 - np.abs(layer)
        ridge = np.clip(ridge, 0.0, 1.0) ** 1.8
        acc += wt * ridge
    return _norm01(acc, 1.0, 99.0)


def _compose_rgb(
    pot: np.ndarray,
    cov: np.ndarray,
    cov_mask: np.ndarray,
    cmap_pot,
    cmap_cov,
    bg_rgb: np.ndarray | None = None,
) -> np.ndarray:
    pot_rgb = cmap_pot(np.clip(pot, 0.0, 1.0))[..., :3].astype(np.float32)
    cov_rgb = cmap_cov(np.clip(cov, 0.0, 1.0))[..., :3].astype(np.float32)
    if bg_rgb is not None:
        rgb = bg_rgb.copy()
        rgb = np.where(np.isfinite(pot[..., None]), pot_rgb, rgb)
    else:
        rgb = pot_rgb
    m = cov_mask[..., None].astype(np.float32)
    return np.clip(rgb * (1.0 - m) + cov_rgb * m, 0.0, 1.0)


# ---------------------------------------------------------------------------
# Panel a: coarse diagonal gradient + tilted rectangular teal plantation grid
# ---------------------------------------------------------------------------
def _make_panel_a(h: int, w: int, cmap_pot, cmap_cov) -> np.ndarray:
    rng = np.random.default_rng(101)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / w
    yn = yy / h

    # Diagonal potential gradient: bright yellow top-left -> dark maroon right/bottom
    grad = 1.25 * xn + 0.58 * yn - 0.14
    grad += 0.16 * (_fbm(h, w, [28, 12, 5], [1.0, 0.5, 0.25], seed=102) - 0.5)

    # Subtle tilted coarse blockiness mimicking 1km interpolated raster cells
    ang = np.deg2rad(-16.0)
    xr = (xx - w * 0.5) * np.cos(ang) - (yy - h * 0.5) * np.sin(ang)
    yr = (xx - w * 0.5) * np.sin(ang) + (yy - h * 0.5) * np.cos(ang)
    cell = 26.0
    bx = np.floor(xr / cell).astype(np.int32)
    by = np.floor(yr / cell).astype(np.int32)
    # Random per-cell jitter + smooth radial bump inside cell
    fx = (xr / cell) - bx - 0.5
    fy = (yr / cell) - by - 0.5
    hash_v = np.sin(bx * 127.1 + by * 311.7) * 43758.5453
    cell_jit = (hash_v - np.floor(hash_v)) - 0.5
    pot = np.clip(grad + 0.14 * cell_jit + 0.09 * (0.25 - (fx * fx + fy * fy)), 0.0, 1.0)
    pot = np.clip(np.power(pot, 0.92), 0.0, 1.0)

    # Slight sharp patch variation in top-left yellow zone
    sub_b = (np.floor(xr / 12.0).astype(np.int32) * 37 + np.floor(yr / 12.0).astype(np.int32) * 91)
    sub_j = np.sin(sub_b * 12.9898) * 43758.5453
    sub_j = (sub_j - np.floor(sub_j)) - 0.5
    pot = np.clip(pot + 0.055 * sub_j, 0.0, 1.0)

    # Dark reddish-brown right side contrast boost
    pot = np.where(xn > 0.42, np.clip(pot * 1.12 + 0.12, 0.0, 1.0), pot)

    # Cover mask: right edge solid deep teal block + lower-right tilted parcel grid
    cov_mask = np.zeros((h, w), dtype=np.float32)
    cov_val = np.full((h, w), 0.88, dtype=np.float32)

    # Large right-edge contiguous patch
    n_edge = _fbm(h, w, [18, 7, 2], [1.0, 0.55, 0.3], seed=103)
    right_blob = (xn > 0.82 - 0.07 * n_edge - 0.05 * (1.0 - yn)) & (yn < 0.72 + 0.12 * n_edge)
    cov_mask[right_blob] = 1.0
    cov_val[right_blob] = 0.86 + 0.10 * n_edge[right_blob]

    # Small upper-center-left coastal/valley pocket
    upper_blob = (xn > 0.36) & (xn < 0.62) & (yn < 0.15 + 0.06 * n_edge) & (n_edge > 0.52)
    cov_mask[upper_blob] = 1.0
    cov_val[upper_blob] = 0.78 + 0.14 * n_edge[upper_blob]

    # Tilted rectangular parcel grid (plantation/logging strips) in central-right & lower-right
    ga = np.deg2rad(-13.5)
    gx = (xx - w * 0.65) * np.cos(ga) - (yy - h * 0.68) * np.sin(ga)
    gy = (xx - w * 0.65) * np.sin(ga) + (yy - h * 0.68) * np.cos(ga)
    # Strips along gx with roads every 16 px, subdivided along gy every 44 px
    strip_id_x = np.floor(gx / 11.0).astype(np.int32)
    strip_id_y = np.floor(gy / 38.0).astype(np.int32)
    in_strip_x = (np.mod(gx, 11.0) > 2.2) & (np.mod(gx, 11.0) < 9.4)
    in_strip_y = (np.mod(gy, 38.0) > 3.0) & (np.mod(gy, 38.0) < 35.0)
    # Region envelope for the rectangular blocks
    env = (
        ((xn > 0.33) & (xn < 0.84) & (yn > 0.60 - 0.16 * (xn - 0.33)) & (yn < 0.96))
        | ((xn > 0.50) & (xn < 0.86) & (yn > 0.32) & (yn < 0.68))
    )
    sh = np.sin(strip_id_x * 47.2 + strip_id_y * 19.7) * 9123.3
    sprob = sh - np.floor(sh)
    # Break some strips up organically
    fine_n = _fbm(h, w, [1.6, 0.7], [1.0, 0.6], seed=104)
    grid_mask = env & in_strip_x & in_strip_y & (sprob > 0.22) & (fine_n > 0.30)
    cov_mask[grid_mask] = 1.0
    cov_val[grid_mask] = 0.72 + 0.22 * fine_n[grid_mask]

    # Diagonal lower-left sparse teal corridor
    diag_band = (np.abs((yn - 0.88) + 0.30 * (xn - 0.35)) < 0.045) & (xn > 0.28) & (xn < 0.72) & (fine_n > 0.42)
    cov_mask[diag_band] = 1.0
    cov_val[diag_band] = 0.76 + 0.16 * fine_n[diag_band]

    # Lower-right teal corner cluster
    lr_noise = _fbm(h, w, [8, 3, 1], [1.0, 0.6, 0.4], seed=105)
    lr = (xn > 0.76) & (yn > 0.56) & (lr_noise > 0.44)
    cov_mask[lr] = 1.0
    cov_val[lr] = 0.82 + 0.15 * lr_noise[lr]

    # Pale low-cover clearings (tiny whitish-mint specks like water/bare ground)
    sp = _fbm(h, w, [2.2, 0.8], [1.0, 0.8], seed=106)
    speck_env = (
        ((xn > 0.50) & (xn < 0.60) & (yn < 0.14))
        | ((xn > 0.34) & (xn < 0.44) & (yn > 0.42) & (yn < 0.62))
        | ((xn > 0.80) & (xn < 0.88) & (yn > 0.44) & (yn < 0.54))
    )
    specks = (speck_env & (sp > 0.74)) | ((xn > 0.28) & (sp > 0.905))
    cov_mask[specks] = 1.0
    cov_val[specks] = 0.06 + 0.14 * rng.random(specks.sum())

    # Scattered single-pixel dark teal specks in brown zone
    tiny = (xn > 0.20) & (rng.random((h, w)) > 0.986) & (cov_mask < 0.5)
    cov_mask[tiny] = 1.0
    cov_val[tiny] = 0.76

    return _compose_rgb(pot, cov_val, cov_mask, cmap_pot, cmap_cov)


# ---------------------------------------------------------------------------
# Panel b: coarse blocky IDW-textured orange/brown field + scattered teal patches
# ---------------------------------------------------------------------------
def _make_panel_b(h: int, w: int, cmap_pot, cmap_cov) -> np.ndarray:
    rng = np.random.default_rng(201)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # Slightly rotated blocky grid mimicking multi-resolution interpolated tiles
    ang = np.deg2rad(-8.0)
    xr = (xx - w * 0.5) * np.cos(ang) - (yy - h * 0.5) * np.sin(ang)
    yr = (xx - w * 0.5) * np.sin(ang) + (yy - h * 0.5) * np.cos(ang)

    # Coarse tile layer
    cs = 34.0
    bx = np.floor(xr / cs).astype(np.int32)
    by = np.floor(yr / cs).astype(np.int32)
    fx = (xr / cs) - bx - 0.5
    fy = (yr / cs) - by - 0.5
    hv = np.sin(bx * 91.3 + by * 217.9) * 43758.5453
    tile_val = (hv - np.floor(hv)).astype(np.float32)

    # Secondary smaller offset tile layer for organic patchwork
    cs2 = 17.0
    bx2 = np.floor((xr + 8.0) / cs2).astype(np.int32)
    by2 = np.floor((yr + 5.0) / cs2).astype(np.int32)
    hv2 = np.sin(bx2 * 53.7 + by2 * 149.1) * 28471.321
    tile_val2 = (hv2 - np.floor(hv2)).astype(np.float32)

    # Radial smooth spot inside each cell (classic IDW interpolation bullseye)
    spot = np.exp(-((fx * 2.1) ** 2 + (fy * 2.1) ** 2))
    spot_sign = np.where((np.sin(bx * 19.1 + by * 73.3)) > 0.0, 1.0, -1.0)

    macro = _fbm(h, w, [36, 16, 6], [1.0, 0.6, 0.3], seed=202)
    # Mostly rich burnt orange / dark brown (high potential: 0.45..0.95)
    pot = 0.68 + 0.24 * (macro - 0.5) + 0.26 * (tile_val - 0.5) + 0.14 * (tile_val2 - 0.5) + 0.11 * spot * spot_sign
    # Darker band across lower-left/mid-top
    yn = yy / h
    xn = xx / w
    pot += 0.10 * np.exp(-((yn - 0.18) / 0.24) ** 2) * (1.0 - 0.5 * xn)
    pot -= 0.10 * np.exp(-((xn - 0.72) / 0.25) ** 2 - ((yn - 0.68) / 0.24) ** 2)
    pot = np.clip(pot, 0.18, 0.99)

    # Irregular dark teal clusters scattered throughout (strongest left & top)
    n_cov = _fbm(h, w, [14, 5, 1.8, 0.8], [0.8, 0.7, 0.6, 0.5], seed=203)
    fine = _fbm(h, w, [1.3, 0.6], [1.0, 0.7], seed=204)
    bias = 0.09 * (1.0 - xn) + 0.07 * (1.0 - yn) + 0.04 * np.exp(-((xn - 0.48) / 0.18) ** 2 - ((yn - 0.82) / 0.14) ** 2)
    raw_m = (n_cov + 0.32 * fine + bias)
    cov_mask = (raw_m > 0.92).astype(np.float32)

    # Crisp small blocky teal specks scattered across whole panel
    sp_blocks = np.floor(xr / 5.0).astype(np.int32) * 131 + np.floor(yr / 5.0).astype(np.int32) * 317
    sb_rand = np.sin(sp_blocks * 12.989) * 43758.5453
    sb_rand = sb_rand - np.floor(sb_rand)
    extra = (sb_rand > 0.955) & (n_cov > 0.44)
    cov_mask[extra] = 1.0

    # Deep dark brown/teal contrast along top edge clusters
    cov_val = np.clip(0.76 + 0.22 * fine, 0.55, 0.98)

    # A few tiny crisp pale-white/mint specks near lower-left and far right edge
    pale = (
        ((xn > 0.25) & (xn < 0.36) & (yn > 0.78) & (fine > 0.82) & (n_cov > 0.55))
        | ((xn > 0.93) & (yn > 0.18) & (yn < 0.42) & (fine > 0.78))
        | ((xn > 0.76) & (xn < 0.88) & (yn > 0.62) & (yn < 0.76) & (fine > 0.88))
    )
    cov_mask[pale] = 1.0
    cov_val[pale] = 0.05 + 0.12 * rng.random(pale.sum())

    return _compose_rgb(pot, cov_val, cov_mask, cmap_pot, cmap_cov)


# ---------------------------------------------------------------------------
# Panel c: pale yellow terrain with winding dark-teal U-shaped river/valley loop
# ---------------------------------------------------------------------------
def _make_panel_c(h: int, w: int, cmap_pot, cmap_cov) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / w
    yn = yy / h

    # Base sunlit pale yellow field with crisp fine grain
    macro = _fbm(h, w, [26, 9, 3.0, 0.9], [0.7, 0.6, 0.5, 0.45], seed=301)
    grain = _fbm(h, w, [1.2, 0.5], [1.0, 0.9], seed=302)
    pot = np.clip(0.03 + 0.20 * macro + 0.13 * (grain - 0.35), 0.0, 0.48)

    # Construct main winding river/basin centerline curves in normalized coords
    def _curve_dist(pts: list[tuple[float, float]]) -> np.ndarray:
        arr = np.array(pts, dtype=np.float32)
        t = np.linspace(0.0, 1.0, len(arr))
        ts = np.linspace(0.0, 1.0, 320)
        xs = CubicSpline(t, arr[:, 0])(ts) * w
        ys = CubicSpline(t, arr[:, 1])(ts) * h
        mask = np.zeros((h, w), dtype=bool)
        iy = np.clip(np.round(ys).astype(np.int32), 0, h - 1)
        ix = np.clip(np.round(xs).astype(np.int32), 0, w - 1)
        mask[iy, ix] = True
        return distance_transform_edt(~mask).astype(np.float32)

    # Strong organic domain warp + jagged edge noise matching natural meandering valley ridges
    wx = (_fbm(h, w, [18, 7, 2.5], [1.0, 0.55, 0.3], seed=303) - 0.5) * 0.065
    wy = (_fbm(h, w, [18, 7, 2.5], [1.0, 0.55, 0.3], seed=304) - 0.5) * 0.065
    pts_main = [
        (0.08, 1.00), (0.11, 0.72), (0.15, 0.50), (0.21, 0.34),
        (0.28, 0.28), (0.33, 0.44), (0.31, 0.63), (0.35, 0.71),
        (0.45, 0.60), (0.56, 0.48), (0.62, 0.34), (0.64, 0.16),
        (0.71, 0.10), (0.75, 0.27), (0.70, 0.45), (0.58, 0.56),
        (0.45, 0.67), (0.39, 0.85), (0.41, 1.02),
    ]
    pts_left = [(0.19, 0.48), (0.20, 0.68), (0.24, 0.88), (0.27, 1.02)]
    pts_lake = [(0.16, 0.04), (0.27, 0.09), (0.38, 0.16), (0.45, 0.24)]

    d_main = _curve_dist(pts_main)
    d_left = _curve_dist(pts_left)
    d_lake = _curve_dist(pts_lake)

    # Apply multi-scale noise perturbation to distance field; keep top-left corner clean yellow
    warp = (wx + wy) * w * 0.62
    edge_n = _fbm(h, w, [4.5, 1.6, 0.7], [0.9, 0.7, 0.55], seed=306)
    thick = 4.6 + 5.8 * _fbm(h, w, [16, 5.5, 2.0], [1.0, 0.55, 0.3], seed=305)
    # Broad irregular upper-left basin offset rightwards so label 'c' sits on clean pale yellow
    lake_d = np.hypot((xx - 0.31 * w) * 0.90, (yy - 0.14 * h) * 1.15) - 0.105 * w + warp * 1.15
    corridor_d = np.minimum(d_main + warp * 0.55 - thick, d_left + warp * 0.48 - thick * 0.62)
    corridor_d = np.minimum(corridor_d, d_lake + warp * 0.6 - 14.0)
    corridor_d = np.minimum(corridor_d, lake_d)

    # Keep upper-left corner strictly open pale yellow for crisp black label 'c'
    corner_clear = np.exp(-((xn - 0.05) / 0.13) ** 2 - ((yn - 0.06) / 0.16) ** 2)
    corridor_d += 38.0 * corner_clear

    # Orange-amber riparian halo right along corridor banks
    halo = np.exp(-np.clip(corridor_d, 0.0, None) / 8.5)
    pot = np.clip(pot + 0.46 * halo * (0.55 + 0.65 * grain), 0.0, 0.92)

    # Dark teal corridor fill with crisp feathered/speckled banks
    cov_mask = ((corridor_d < 1.2 + 5.5 * (edge_n - 0.5)) | ((corridor_d < 6.5) & (grain > 0.76))).astype(np.float32)

    # Scattered amber/orange stippled patches on right & upper-right side
    r_patch = _fbm(h, w, [9.5, 3.0, 0.9], [0.85, 0.75, 0.6], seed=307)
    r_env = (xn > 0.55) & (yn < 0.76)
    pot = np.where(r_env & (r_patch > 0.56), np.clip(pot + 0.38 * (r_patch - 0.52) * 2.2, 0.0, 0.88), pot)
    # Tiny teal specks scattered on right plateau & top-right corner
    r_teal = ((xn > 0.78) & (yn < 0.28) & (grain > 0.70) & (r_patch > 0.56)) | (r_env & (r_patch > 0.82) & (grain > 0.66))
    cov_mask[r_teal] = 1.0

    # Pale grey-mint bare specks in lower-center-right
    pale = (xn > 0.48) & (xn < 0.92) & (yn > 0.56) & (grain > 0.89) & (r_patch < 0.44)
    cov_val = np.clip(0.74 + 0.18 * macro + 0.08 * grain, 0.58, 0.96)
    cov_mask[pale] = 1.0
    cov_val[pale] = 0.08

    # Subtle bright yellow ridge highlight in bottom-right
    pot = np.where((xn > 0.68) & (yn > 0.72) & (cov_mask < 0.5), np.clip(pot * 0.70, 0.0, 0.28), pot)

    return _compose_rgb(pot, cov_val, cov_mask, cmap_pot, cmap_cov)


# ---------------------------------------------------------------------------
# Panel d: dense slate-teal fractured mosaic interlaced with yellow/amber corridors
# ---------------------------------------------------------------------------
def _make_panel_d(h: int, w: int, cmap_pot, cmap_cov) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / w
    yn = yy / h

    macro = _fbm(h, w, [28, 12, 4.5], [1.0, 0.7, 0.5], seed=401)
    med = _fbm(h, w, [6.5, 2.2, 0.9], [0.9, 0.8, 0.65], seed=402)
    fine = _fbm(h, w, [1.2, 0.5], [1.0, 0.9], seed=403)
    ridge = _ridged_fbm(h, w, [14, 5.5, 2.0], [0.85, 0.65, 0.45], seed=404)

    # Clearings denser on far-left, right edge, and sweeping bottom-right (finer organic grain)
    clear_bias = (
        0.22 * np.exp(-((xn - 0.10) / 0.16) ** 2 - ((yn - 0.62) / 0.45) ** 2)
        + 0.25 * np.exp(-((xn - 0.87) / 0.17) ** 2 - ((yn - 0.48) / 0.34) ** 2)
        + 0.16 * np.exp(-((xn - 0.48) / 0.15) ** 2 - ((yn - 0.65) / 0.20) ** 2)
        - 0.12 * np.exp(-((xn - 0.42) / 0.26) ** 2 - ((yn - 0.25) / 0.28) ** 2)
    )
    clear_field = 0.40 * macro + 0.34 * med + 0.32 * fine + 0.24 * ridge + clear_bias
    cov_mask = (clear_field < 0.78).astype(np.float32)

    # Potential inside yellow/amber corridors: pale gold core with amber-brown rims
    pot = np.clip(0.08 + 0.52 * (1.0 - macro) * 0.55 + 0.36 * (0.82 - clear_field) * 1.8 + 0.20 * (fine - 0.5), 0.0, 0.84)
    pot = np.where((xn > 0.78) & (yn > 0.36) & (yn < 0.68), np.clip(pot * 0.62, 0.0, 0.45), pot)

    # Deep slate-teal cover with fine tonal mottling
    cov_val = np.clip(0.68 + 0.22 * (1.0 - med) + 0.12 * fine, 0.48, 0.96)

    # Tiny subtle water flecks only (remove large smooth pale oval artifact at top edge)
    lake_n = _fbm(h, w, [4.5, 1.4], [1.0, 0.6], seed=405)
    tiny_pool = (lake_n > 0.89) & (fine > 0.64)
    cov_mask[tiny_pool] = 1.0
    cov_val[tiny_pool] = 0.14 + 0.10 * lake_n[tiny_pool]

    # Scatter subtle fine amber/orange stipple across lower-right teal patches
    stip = (xn > 0.35) & (yn > 0.35) & (fine > 0.73) & (med > 0.50) & (cov_mask > 0.5)
    cov_mask[stip] = 0.0
    pot[stip] = 0.40 + 0.28 * fine[stip]

    return _compose_rgb(pot, cov_val, cov_mask, cmap_pot, cmap_cov)


# ---------------------------------------------------------------------------
# Panel e: dendritic branching yellow ridge network transitioning to teal stipple
# ---------------------------------------------------------------------------
def _make_panel_e(h: int, w: int, cmap_pot, cmap_cov) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / w
    yn = yy / h

    # Multi-scale ridged noise gives gorgeous dendritic riverine/ridge branches
    r1 = _ridged_fbm(h, w, [18, 9.0, 4.5], [1.0, 0.75, 0.45], seed=501)
    r2 = _ridged_fbm(h, w, [11, 5.0, 2.2], [0.9, 0.75, 0.5], seed=502)
    # Slight warp to make branches wind organically
    macro = _fbm(h, w, [26, 10], [1.0, 0.5], seed=503)
    fine = _fbm(h, w, [1.4, 0.6], [1.0, 0.85], seed=504)
    branch = 0.56 * r1 + 0.44 * r2 + 0.14 * (fine - 0.5)

    # Diagonal transition: upper-left heavily bright yellow network, lower-right dense deep teal
    diag = 0.58 * xn + 0.55 * yn - 0.20
    thresh = np.clip(0.38 + 0.44 * diag, 0.26, 0.86)
    cov_mask = (branch < thresh).astype(np.float32)

    # Add broad dark teal river channel curving across bottom-left -> bottom-center
    river_y = 0.88 - 0.18 * xn + 0.03 * np.sin(xn * 8.0)
    river = np.abs(yn - river_y) < 0.038 + 0.015 * macro
    cov_mask[river] = 1.0

    # Yellow network inside open ridges (pale yellow -> amber right along borders)
    edge_band = np.clip((thresh + 0.09 - branch) / 0.11, 0.0, 1.0)
    pot = np.clip(0.06 + 0.26 * edge_band + 0.18 * macro + 0.16 * (fine - 0.4), 0.0, 0.72)

    # Rich orange-brown stipple inside central-right forested core
    stip_env = np.exp(-((xn - 0.58) / 0.34) ** 2 - ((yn - 0.56) / 0.36) ** 2)
    stip_n = _fbm(h, w, [1.1, 0.5], [1.0, 0.9], seed=505)
    stip = (stip_env * stip_n > 0.44) & (cov_mask > 0.5)
    cov_mask[stip] = 0.0
    pot[stip] = 0.46 + 0.34 * stip_n[stip]

    # Deep teal cover with smooth tonal contrast
    cov_val = np.clip(0.66 + 0.24 * (1.0 - macro) + 0.10 * fine, 0.46, 0.96)
    cov_val[river] = 0.80 + 0.10 * fine[river]

    return _compose_rgb(pot, cov_val, cov_mask, cmap_pot, cmap_cov)


# ---------------------------------------------------------------------------
# Panel f: bold high-contrast yellow plateau, brown rims, pale silver clearings & teal cores
# ---------------------------------------------------------------------------
def _make_panel_f(h: int, w: int, cmap_pot, cmap_cov) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / w
    yn = yy / h

    macro = _fbm(h, w, [26, 11, 4.0], [1.0, 0.75, 0.5], seed=601)
    med = _fbm(h, w, [7.0, 2.5, 1.0], [0.85, 0.75, 0.65], seed=602)
    fine = _fbm(h, w, [1.2, 0.5], [1.0, 0.95], seed=603)
    ridge = _ridged_fbm(h, w, [15, 6.0, 2.2], [0.9, 0.7, 0.45], seed=604)

    # Strong organic domain warp so terrain forms rugged volcanic ridges (not a round bullseye)
    wx = (_fbm(h, w, [20, 8.0], [1.0, 0.55], seed=605) - 0.5) * 0.26
    wy = (_fbm(h, w, [20, 8.0], [1.0, 0.55], seed=606) - 0.5) * 0.26
    xw = xn + wx
    yw = yn + wy

    yellow_right = np.exp(-((xw - 0.86) / 0.26) ** 2 - ((yw - 0.70) / 0.34) ** 2)
    yellow_mid_top = np.exp(-((xw - 0.66) / 0.24) ** 2 - ((yw - 0.16) / 0.24) ** 2)
    yellow_left = np.exp(-((xw - 0.18) / 0.16) ** 2 - ((yw - 0.68) / 0.30) ** 2)
    dark_core = (
        0.75 * np.exp(-((xw - 0.38) / 0.20) ** 2 - ((yw - 0.48) / 0.22) ** 2)
        + 0.70 * np.exp(-((xw - 0.58) / 0.18) ** 2 - ((yw - 0.36) / 0.19) ** 2)
        + 0.45 * ridge
    )
    teal_ul = np.exp(-((xw - 0.06) / 0.15) ** 2 - ((yw - 0.16) / 0.22) ** 2)
    teal_ll = np.exp(-((xw - 0.16) / 0.16) ** 2 - ((yw - 0.90) / 0.15) ** 2)

    score = (
        0.46 * macro + 0.30 * med + 0.22 * fine
        + 0.44 * yellow_right + 0.28 * yellow_mid_top + 0.24 * yellow_left
        - 0.32 * dark_core - 0.30 * teal_ul - 0.26 * teal_ll
    )

    # Vibrant potential field (yellow plateau -> amber ridges -> deep maroon outcrops)
    pot = np.clip(1.06 - score * 1.12, 0.02, 0.98)
    pot = np.where((dark_core > 0.58) & (pot > 0.32), np.clip(pot * 1.15 + 0.10, 0.0, 0.99), pot)
    pot = np.where((yellow_right > 0.36) & (med > 0.34), np.clip(pot * 0.46, 0.0, 0.26), pot)

    # Teal forest pockets (irregular broken ridges & valleys)
    cov_mask = np.zeros((h, w), dtype=np.float32)
    cov_val = np.full((h, w), 0.78, dtype=np.float32)

    teal_mask = (
        ((teal_ul + 0.36 * med + 0.20 * fine) > 0.76)
        | ((teal_ll + 0.34 * med + 0.16 * fine) > 0.74)
        | ((dark_core > 0.44) & (med < 0.38) & (fine > 0.30))
        | ((xw > 0.52) & (xw < 0.76) & (yw > 0.44) & (yw < 0.70) & (med < 0.42) & (fine > 0.40))
    )
    cov_mask[teal_mask] = 1.0
    cov_val[teal_mask] = np.clip(0.74 + 0.22 * fine[teal_mask], 0.54, 0.98)

    # Organic broken pale silver-cyan bare ridge patches (non-circular)
    bare_env = (
        np.exp(-((xw - 0.36) / 0.10) ** 2 - ((yw - 0.42) / 0.14) ** 2)
        + 0.85 * np.exp(-((xw - 0.56) / 0.11) ** 2 - ((yw - 0.32) / 0.10) ** 2)
        + 0.70 * np.exp(-((xw - 0.46) / 0.08) ** 2 - ((yw - 0.56) / 0.09) ** 2)
    )
    bare_mask = (bare_env + 0.52 * ridge + 0.36 * med + 0.28 * fine > 1.38) & (~teal_mask)
    cov_mask[bare_mask] = 1.0
    cov_val[bare_mask] = np.clip(0.05 + 0.24 * (1.0 - fine[bare_mask]), 0.0, 0.30)

    # Crisp dark teal speckling along yellow/maroon transition zones
    speck = (fine > 0.78) & (dark_core > 0.38) & (cov_mask < 0.5)
    cov_mask[speck] = 1.0
    cov_val[speck] = 0.74

    return _compose_rgb(pot, cov_val, cov_mask, cmap_pot, cmap_cov)


# ---------------------------------------------------------------------------
# Scale bar helper
# ---------------------------------------------------------------------------
def _draw_scale_bar(ax, x0: float, y0: float, width: float, labels: list[str], color: str = "#FFFFFF"):
    tick_h = 0.048
    lw = 1.6
    halo = [pe.withStroke(linewidth=2.0, foreground="#000000", alpha=0.45)] if color.upper() == "#FFFFFF" else []
    # Baseline
    ax.plot(
        [x0, x0 + width], [y0, y0], color=color, lw=lw, transform=ax.transAxes,
        solid_capstyle="butt", zorder=12, path_effects=halo,
    )
    # Ticks: major at 0, 0.5, 1.0; minor at 0.25, 0.75
    for frac, hmul in [(0.0, 1.0), (0.25, 0.55), (0.5, 1.0), (0.75, 0.55), (1.0, 1.0)]:
        xt = x0 + frac * width
        ax.plot(
            [xt, xt], [y0, y0 + tick_h * hmul], color=color, lw=lw * 0.9,
            transform=ax.transAxes, zorder=12, path_effects=halo,
        )
    # Labels above ticks
    for frac, lab in zip([0.0, 0.5, 1.0], labels):
        xt = x0 + frac * width
        ax.text(
            xt, y0 + tick_h + 0.025, lab,
            color=color, fontsize=11.0, fontweight="normal",
            ha="center", va="bottom", transform=ax.transAxes, zorder=12,
            path_effects=halo,
        )


# ---------------------------------------------------------------------------
# Middle row: global tropical map (Robinson projection + land-masked raster)
# ---------------------------------------------------------------------------
def _build_world_panel(ax, cmap_pot, cmap_cov, land_rgb: np.ndarray, recolor: bool):
    world = load_world_lonlat()

    # Robinson bounds tightly cropped to tropical belt matching reference framing
    lon_min, lon_max = -124.0, 166.0
    lat_min, lat_max = -39.0, 36.0
    x_min, _ = project_robinson(np.array([lon_min]), np.array([0.0]))
    x_max, _ = project_robinson(np.array([lon_max]), np.array([0.0]))
    _, y_min = project_robinson(np.array([0.0]), np.array([lat_min]))
    _, y_max = project_robinson(np.array([0.0]), np.array([lat_max]))
    xmin, xmax = float(x_min[0]), float(x_max[0])
    ymin, ymax = float(y_min[0]), float(y_max[0])

    # Raster resolution matching panel aspect ratio (~1393 x 368 px)
    rw, rh = 1360, 380

    def to_px(lons: np.ndarray, lats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        rx, ry = project_robinson(lons, lats)
        px = (rx - xmin) / (xmax - xmin) * (rw - 1)
        py = (ymax - ry) / (ymax - ymin) * (rh - 1)
        return px, py

    # Inverse lookup table: pixel -> approx (lon, lat)
    px_lin = np.linspace(0, rw - 1, rw, dtype=np.float32)
    py_lin = np.linspace(0, rh - 1, rh, dtype=np.float32)
    rx_grid = xmin + (px_lin / (rw - 1)) * (xmax - xmin)
    ry_grid = ymax - (py_lin / (rh - 1)) * (ymax - ymin)
    lat_lut = np.linspace(-60.0, 60.0, 500)
    _, ry_lut = project_robinson(np.zeros_like(lat_lut), lat_lut)
    lat_rows = np.interp(ry_grid, ry_lut, lat_lut).astype(np.float32)
    xf_rows = (0.8487 * _CS_X(np.clip(np.abs(lat_rows), 0.0, 90.0))).astype(np.float32)
    LON = np.rad2deg(rx_grid[None, :] / xf_rows[:, None]).astype(np.float32)
    LAT = np.broadcast_to(lat_rows[:, None], (rh, rw)).copy()

    # Land mask via PIL polygon fill
    mask_img = Image.new("L", (rw, rh), 0)
    draw_m = ImageDraw.Draw(mask_img)
    for polys in world.values():
        for coords in polys:
            px, py = to_px(coords[:, 0], coords[:, 1])
            pts = list(zip(px.tolist(), py.tolist()))
            if len(pts) >= 3:
                draw_m.polygon(pts, fill=255)
    land_mask = np.asarray(mask_img) > 127

    # Construct geographic tropical envelope weights (Amazon, C.America, Congo, W.Africa, Madagascar, SE Asia, Indonesia, NG)
    def _gauss(lon0: float, lat0: float, sx: float, sy: float) -> np.ndarray:
        return np.exp(-0.5 * (((LON - lon0) / sx) ** 2 + ((LAT - lat0) / sy) ** 2)).astype(np.float32)

    # Active tropical biome regions where data pixels appear
    reg_amazon_core = _gauss(-61.0, -3.5, 11.5, 7.8)
    reg_brazil_arc = _gauss(-49.0, -7.0, 9.5, 8.2) + 0.65 * _gauss(-41.0, -10.5, 6.5, 6.0)
    reg_sa_nw = _gauss(-74.0, 4.5, 6.5, 6.5) + 0.72 * _gauss(-84.5, 11.0, 7.5, 4.8)
    reg_mexico_carib = _gauss(-97.5, 19.5, 7.5, 5.2) + 0.85 * _gauss(-76.5, 20.5, 7.5, 3.4)
    reg_brazil_south = _gauss(-53.0, -18.0, 9.0, 6.0)
    reg_congo_core = _gauss(20.0, -1.5, 9.5, 6.8) + 0.85 * _gauss(22.5, -10.5, 8.0, 6.2)
    reg_wafrica = _gauss(-5.5, 7.0, 9.5, 3.2) + 0.90 * _gauss(11.0, 6.2, 8.0, 3.6)
    reg_eafrica = _gauss(36.0, -6.5, 6.2, 8.5) + 0.75 * _gauss(38.0, 3.5, 6.5, 4.5)
    reg_madag = _gauss(46.8, -19.0, 3.2, 6.8)
    reg_india = 0.65 * _gauss(75.5, 14.5, 4.0, 6.5) + 0.75 * _gauss(91.5, 23.0, 5.2, 4.8)
    reg_seasia = _gauss(100.8, 16.5, 6.8, 6.2) + 0.85 * _gauss(105.0, 11.5, 4.5, 5.2)
    reg_maritime = (
        _gauss(101.5, -1.0, 5.0, 5.8)     # Sumatra & Malay
        + _gauss(114.5, 0.2, 5.8, 4.4)    # Borneo
        + _gauss(119.5, -2.8, 5.2, 3.6)   # Sulawesi
        + _gauss(122.0, 12.8, 3.6, 5.0)   # Philippines
        + _gauss(139.0, -5.0, 7.5, 3.6)   # New Guinea
        + _gauss(110.5, -7.2, 5.5, 2.0)   # Java
    )
    reg_aus_tip = 0.55 * _gauss(144.0, -16.5, 4.0, 4.0)

    active = np.maximum.reduce([
        reg_amazon_core, reg_brazil_arc, reg_sa_nw, reg_mexico_carib, reg_brazil_south,
        reg_congo_core, reg_wafrica, reg_eafrica, reg_madag, reg_india, reg_seasia,
        reg_maritime, reg_aus_tip,
    ])
    # Clip strictly to tropical band matching reference (~25S to ~27N, slight dip in SE Brazil/Madagascar)
    lat_env = np.clip((LAT + 25.5) / 3.5, 0.0, 1.0) * np.clip((26.5 - LAT) / 4.0, 0.0, 1.0)
    # Exclude Sahara/Arabia cleanly
    dry_mask = (LAT > 12.5) & (LON > -18.0) & (LON < 62.0)
    # Exclude southern Argentina/Australia interior
    south_dry = (LAT < -21.0) & (LON < -58.0)
    # Exclude dry central Brazil Cerrado patches slightly
    active = active * lat_env
    active[dry_mask | south_dry] = 0.0

    # High-resolution mottled raster fields
    n_big = _fbm(rh, rw, [14, 5.5, 2.2], [0.9, 0.7, 0.5], seed=701)
    n_fine = _fbm(rh, rw, [1.5, 0.65], [1.0, 0.85], seed=702)
    n_cov = _fbm(rh, rw, [9.5, 3.5, 1.3], [0.9, 0.7, 0.6], seed=703)

    # Potential stronger on fringes (Brazil east/south, C.America, W.Africa, Thailand, Sumatra, Madagascar)
    pot_field = np.clip(
        0.10 + 0.34 * n_big + 0.20 * (n_fine - 0.3)
        + 0.24 * (reg_mexico_carib + reg_seasia + 0.7 * reg_wafrica)
        + 0.16 * (reg_brazil_arc + 0.5 * reg_madag + 0.4 * reg_maritime),
        0.0, 0.96,
    )
    # Cover density strongest inside Amazon, Congo, Borneo, New Guinea, Gabon/Cameroon
    cov_bias = (
        0.52 * reg_amazon_core
        + 0.48 * reg_congo_core
        + 0.38 * _gauss(114.5, 0.5, 4.0, 3.2)   # Borneo core
        + 0.40 * _gauss(139.0, -5.0, 6.2, 2.8)  # New Guinea core
        + 0.28 * _gauss(-74.0, 1.5, 5.0, 5.0)   # Western Amazon / Andes slope
        + 0.22 * reg_brazil_south
        + 0.20 * _gauss(24.0, -14.5, 7.0, 4.5)  # Southern Miombo
    )
    cov_field = np.clip(0.32 + 0.34 * n_cov + 0.16 * n_fine + cov_bias, 0.0, 0.99)

    # Compose land canvas
    canvas = np.ones((rh, rw, 3), dtype=np.float32)
    canvas[land_mask] = land_rgb

    # Where data pixels exist over tropical land
    show_data = land_mask & ((active + 0.28 * (n_fine - 0.42)) > 0.46)
    show_pot = show_data & (pot_field > 0.14)
    # Cover overrides potential in denser forested areas, retaining subtle stipple mix like reference
    show_cov = show_data & ((cov_field + 0.20 * (n_fine - 0.5)) > 0.69)
    # Allow small bright yellow clearings inside fringes
    if recolor:
        # In recolor mode, make sure both ramps display brightly & distinctly
        show_pot = show_data & (pot_field > 0.05)
        show_cov = show_data & ((cov_field + 0.16 * (n_fine - 0.5)) > 0.62)

    pot_rgb = cmap_pot(np.clip(pot_field, 0.0, 1.0))[..., :3].astype(np.float32)
    cov_rgb = cmap_cov(np.clip(cov_field, 0.0, 1.0))[..., :3].astype(np.float32)

    canvas[show_pot] = pot_rgb[show_pot]
    canvas[show_cov] = cov_rgb[show_cov]

    # Add crisp grey dry-core pockets inside East/Northeast Brazil & dry Savanna
    dry_savanna = land_mask & ((reg_brazil_arc * (1.0 - n_big) > 0.46) | (reg_eafrica * (1.0 - n_cov) > 0.50))
    canvas[dry_savanna & (n_fine < 0.62)] = land_rgb

    ax.imshow(canvas, extent=[xmin, xmax, ymin, ymax], origin="upper", aspect="auto", interpolation="nearest", zorder=1)

    # Draw crisp white country borders ON TOP of land & raster
    for polys in world.values():
        for coords in polys:
            rx, ry = project_robinson(coords[:, 0], coords[:, 1])
            ax.plot(rx, ry, color="#FFFFFF", lw=0.68, alpha=0.92, zorder=3)

    # 6 inset zoom markers (a..f) with black square boxes, dashed leader lines, and bold labels
    markers = [
        # (label, lon, lat, dx_deg, dy_deg, ha, va)
        ("a", -78.5, 21.3, 12.5, 6.2, "left", "bottom"),
        ("b", -71.5, 8.2, -13.5, -10.5, "right", "top"),
        ("c", 101.2, 14.5, 11.5, -6.5, "left", "top"),
        ("d", -48.5, -5.2, 6.5, 10.5, "left", "bottom"),
        ("e", 17.5, 1.2, -4.5, 13.5, "center", "bottom"),
        ("f", 105.0, -5.8, -11.5, -4.5, "right", "center"),
    ]
    box_w = 0.056
    box_h = 0.050
    for lab, lon, lat, dlon, dlat, ha, va in markers:
        mx_arr, my_arr = project_robinson(np.array([lon, lon + dlon]), np.array([lat, lat + dlat]))
        mx, my = float(mx_arr[0]), float(my_arr[0])
        tx, ty = float(mx_arr[1]), float(my_arr[1])
        rect = Rectangle(
            (mx - box_w / 2, my - box_h / 2), box_w, box_h,
            facecolor="none", edgecolor="#000000", lw=1.25, zorder=8,
        )
        ax.add_patch(rect)
        # Leader line starting from box edge toward label
        ax.plot([mx, tx], [my, ty], color="#000000", lw=1.0, ls=(0, (2.2, 1.5)), zorder=7)
        ax.text(
            tx, ty, lab,
            color="#000000", fontsize=12.5, fontweight="bold",
            ha=ha, va=va, zorder=9,
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.8, alpha=0.88),
        )

    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_facecolor("#FFFFFF")


def _draw_vert_colorbar(fig, rect: list[float], cmap, title: str, title_ha: str, label_side: str):
    cax = fig.add_axes(rect)
    grad = np.linspace(1.0, 0.0, 256).reshape(-1, 1)
    cax.imshow(grad, aspect="auto", cmap=cmap, extent=[0, 1, 0, 1], interpolation="bicubic")
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)

    # Title above colorbar
    if title_ha == "left":
        cax.text(-0.08, 1.06, title, transform=cax.transAxes, ha="left", va="bottom",
                 fontsize=12.2, color="#111111", linespacing=1.18)
    else:
        cax.text(1.08, 1.06, title, transform=cax.transAxes, ha="right", va="bottom",
                 fontsize=12.2, color="#111111", linespacing=1.18)

    # High / Low labels beside bar
    if label_side == "right":
        cax.text(1.30, 0.94, "高", transform=cax.transAxes, ha="left", va="center", fontsize=11.5, color="#111111")
        cax.text(1.30, 0.05, "低", transform=cax.transAxes, ha="left", va="center", fontsize=11.5, color="#111111")
    else:
        cax.text(-0.30, 0.94, "高", transform=cax.transAxes, ha="right", va="center", fontsize=11.5, color="#111111")
        cax.text(-0.30, 0.05, "低", transform=cax.transAxes, ha="right", va="center", fontsize=11.5, color="#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_pot, cmap_cov, land_rgb, recolor = _build_colormaps()

    # Exact target aspect ratio: 1393 / 1066 = 1.30675
    fig_w, fig_h = 11.7, 8.95
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")

    # Tight full-bleed 3-row layout with crisp thin white dividers
    gap_y = 0.004
    gap_x = 0.0022
    top_y0 = 0.671
    top_h = 1.0 - top_y0
    bot_y0 = 0.0
    bot_h = 0.326
    mid_y0 = bot_y0 + bot_h + gap_y
    mid_h = top_y0 - mid_y0 - gap_y
    col_w = (1.0 - 2.0 * gap_x) / 3.0

    # Generate high-res synthetic close-up rasters (matching ~462x350 pixel ratio)
    ph, pw = 360, 480
    panels_top = [
        ("a", _make_panel_a(ph, pw, cmap_pot, cmap_cov), 0.11, 0.095, 0.36, ["0", "2", "4 km"], "#FFFFFF", "#111111"),
        ("b", _make_panel_b(ph, pw, cmap_pot, cmap_cov), 0.45, 0.095, 0.33, ["0", "1", "2 km"], "#FFFFFF", "#FFFFFF"),
        ("c", _make_panel_c(ph, pw, cmap_pot, cmap_cov), 0.36, 0.095, 0.34, ["0", "30", "60 km"], "#1A1A1A", "#111111"),
    ]
    panels_bot = [
        ("d", _make_panel_d(ph, pw, cmap_pot, cmap_cov), 0.16, 0.075, 0.25, ["0", "10", "20 km"], "#FFFFFF", "#FFFFFF"),
        ("e", _make_panel_e(ph, pw, cmap_pot, cmap_cov), 0.45, 0.110, 0.26, ["0", "10", "20 km"], "#FFFFFF", "#FFFFFF"),
        ("f", _make_panel_f(ph, pw, cmap_pot, cmap_cov), 0.07, 0.068, 0.25, ["0", "10", "20 km"], "#FFFFFF", "#FFFFFF"),
    ]

    for i, (lab, img, sx, sy, sw, slabels, scol, lcol) in enumerate(panels_top):
        ax = fig.add_axes([i * (col_w + gap_x), top_y0, col_w, top_h])
        ax.imshow(img, aspect="auto", origin="upper", interpolation="bilinear")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        lhalo = [pe.withStroke(linewidth=2.0, foreground="#000000", alpha=0.35)] if lcol.upper() == "#FFFFFF" else []
        ax.text(
            0.032, 0.955, lab, transform=ax.transAxes,
            color=lcol, fontsize=17.0, fontweight="bold", ha="left", va="top", zorder=12,
            path_effects=lhalo,
        )
        _draw_scale_bar(ax, sx, sy, sw, slabels, color=scol)

    # Middle global tropical map
    ax_map = fig.add_axes([0.0, mid_y0, 1.0, mid_h])
    _build_world_panel(ax_map, cmap_pot, cmap_cov, land_rgb, recolor)

    # Side colorbars neatly inside left/right ocean margins of middle band
    _draw_vert_colorbar(
        fig, [0.008, mid_y0 + 0.016, 0.025, 0.205],
        cmap_pot, "潜在恢复\n强度指数", title_ha="left", label_side="right",
    )
    _draw_vert_colorbar(
        fig, [0.967, mid_y0 + 0.016, 0.025, 0.205],
        cmap_cov, "现有表层\n覆盖密度", title_ha="right", label_side="left",
    )

    for i, (lab, img, sx, sy, sw, slabels, scol, lcol) in enumerate(panels_bot):
        ax = fig.add_axes([i * (col_w + gap_x), bot_y0, col_w, bot_h])
        ax.imshow(img, aspect="auto", origin="upper", interpolation="bilinear")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        lhalo = [pe.withStroke(linewidth=2.0, foreground="#000000", alpha=0.35)] if lcol.upper() == "#FFFFFF" else []
        ax.text(
            0.032, 0.955, lab, transform=ax.transAxes,
            color=lcol, fontsize=17.0, fontweight="bold", ha="left", va="top", zorder=12,
            path_effects=lhalo,
        )
        _draw_scale_bar(ax, sx, sy, sw, slabels, color=scol)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.01, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
