"""全球多区域空间格局分布与时空演变差异对比地图 (d00158)
1:1 standalone Matplotlib replication of Sci Adv spatial distribution & change figure.
"""
import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

_WORLD_B85 = 'c-n1!*|Ob6uI#^@XELII8c5zZ$(CicWZA93K6Xcc$&LH(msOY&TngLUdsvH$tN{fi5{du&KfnCz!~guB|NQ4FW!ulP-Cyham+UKTeE&1Qmj7=5Ij{Ry=Xw7;e<OdFcNG01ujl)<`*~gKqVk%u)&Kr?`=4+ByqO<J$Nl@h(Ru&1Z0iNb{KbA>^_bV;t<Ep&JG;RB|Mm0zo918E|L51SzE*t;`&;I}LtZ|=<@rIht*4`P5A&7wh5gIAp(;-~|FquF=Qzj{u2G@&lU&J0s>q$o5B(mt`>DUa`E@?^-tH^a(;sC%{juJ%Q;i#x8<@9w=_AOe5^bbIKW}WTf9n08{jS-x=<C;w-`~w!`035(bqj;;VQXFQ;2!+0k9lot%(^`5As1?M?AGM1k1X>S*Zg~z_q99~)#lK?R=s$)vA*wSKL7n>*L=x2zjPT|d6GH%=QjUBGLTIludP4a7dh6i?vEVn_jLci%*ndHWuM=^E;ZNY`UqO9g64R%^^WzVdW&`ahSn!EdGlV^RWG?7Z8~SwuDe!dzhB+fyVf%ddHngOIWf&{WS>(tmuH)oy>#T|Io6HH8t!sWcFC?IvB&3CUFyv?C$9;dzg!=+K3sQXw{5}p{d$BJmm0b==I?siK11%@Ca|p$xOAp;W5%<sTO7Jjb)K6%-};W%sNGjSWi6a*qN~p6y8c>ab1=Gp$hqc8KeVhLnvR8TR2#^(^oIPk$-bQ*C=<JGWR3oaM?7@pR=M};Hl^ufvpj{4pnN^e$gCZ(?8-7+r%Yzi>D>?eDj(R_iaF;H&ZjtKiP@yE&e>WBy#CtPQoMgtVSdObRqkPpT3Oe+Hk;ca6I<8%vqusGxGty<;?^CktNgpH&7sSKo@>Y+GwfaQFFLf{zOQbp_2b1Jx*fG$*42u>UJ>qVKBs@P9*S`6bO7Z(*D#QbP8c2eQ9nbUyx8_B%LvEU{^PIy?L68V-z%5q3a)FL7I^R`FRAzGS4WdQRMb+@daTpW8JRP?{<?Cxhl%Wr(bGkz?S9jG$+)-B(amxk^3ZZ79I{VXUU%QYdHNg|8|eAa>jme1|Cg>k{g|~QWQgqshQ7MpV|T2V&^oV3j6rcjL1eeWa$3nG%LnSRCpCw<5Dqcjw9Ngw!_$^8JhtA|npv7_XWmcmw-vca-ma@uHs-l(i@vC@M?7qTbeWfRHm{fPalgJFW?rl8J>K9nZsr8^@GY9HA-~D)eh`_pBDDd#96WXqu35iqO;#~EvYPs`kGu{i)`7nd%gVz~65Y3IJt+(n$@Z7eQ$wVOd0C$>_t4$>Svyh|>;2h7K9$V*VY9P(Ad-y*%hug5J9C?#Q~I6G+@)4<-CeiwCplf^VXFHX-Hh#eJykhC)z45{Ag^A}G}Ob|Pjgq)+v_?eybjVi%DTzbBRb>}s=HZL_eS-F-2Gf(v=XxL)#~eUyKYuJ)_K}>8N;e3SI?RG7n=8bnUQR3W{-Qm4%*hnxpX(n5QP0zv)<Q6tKwQuC$65f){34hYy8R9L$hy4r)eG$>z%hr;-jonNw!2ouYhrA)Q?>Ii0^T_4motG`9iR5S7g_T3D7mJcY6Q6RonZgt#ujRaKTxvWcTBt`7xk=saUm9&Si$yj;6Xk&YT8YU~CRfGc#XxN%H!u{3D*$n(n%uvEKXaxYR*}U}(N+*aFnC6bF0RK9*g0EYDER`(>o&V5z^iA6wVGryhoU;644L%U)35(fp(<&gaXGr;Rr07quhygm#3ptVz;^Jk+B+HnX>J8Wfp1eG`$qQ?6tqw3c&~TbEH>uRCN`WM(!!=+u)n>pKs#p)thR)bL-M8XsAAhpmlnPL{@GGFS7?DMstu4)fC0&Yd!Q?YckfY+Fq+V6(HMTV!^r-!x)G<Se{@S*iwBX2sbKqf5_ilI=2dQuWMfX3dMP{IxpTW)q?=ik!;*c5TbG4!o|1@pi27EVlZ2`G9MjhDVs|#q%NLi`a0|b!L8;E>Q6^WdF;lOgI>F%TzGVA9fP&=Am%}<l#3SZW~T>%hr)x%_UI#d-%go!+ObtH`(Oow^XsCZIeTW<(yChK^~2nVWDM$i>`fj``4J(<6dCZ4m>|*s>U9AP8RcvZo^sIv4JBjx7)=3<*n&|7VgLydGB*>*E&TGj}mq59(p6UU&yt)8C?KCysUU!y+ZQuU*DvVd_D5=HoJZE{Bro0qBe-P;^+lw<hZ*XEwWTu9e^;E&HWm6(~G$yML`DrEyXl@$QN#Pj9?Aqg3Pp+73lS4PZ_U829D^lCTC|=19j;=DDJe`Og7n4WH^Vq`_)6j1U`)L)hv!MZ;b<~(g%aMsDuHrpSydgu<vUGCOT9)7)@3Z!QiSlZNG>c)3}!13o`hr$wMWWDuSeLAJhYZ3rv6m_KL|#C|v^#&A_%1fgdLT(AE~aOV};WWV`+9;d6;N+a_j2OwllcWC#%<UW9><TWnkW&Yf+YX?XVHA3+fjR<{@W5KZq+U5lotjed~)OYYvp3)x*HcLH{MpZbU_-l#Y;j<I;;S|KL3=eOuO;?w2ywzU@sz=>iv?ogGPDcKTTkeJ=wjACF_l@+wiz_e4xG4Y7BA^iy9^i}S>V4O~JVjkzTLJbhgxK43wR9|}EUKv|p!6aw;am{O7FCo9#9(m1uuawXRb~Cjuf7bg6OPDi?%`9KmWyWoTu3`Zz!$K0DM$hbJ$B%M5GfnPGT&feyYV|$PJyMfp#IPGyjC94KH3P}MoBLcT5l<Dzal|tl`oc@X6j@`e@ln^&u8!G7BsgRoB#aEpG3=?E28Ye|Pz3-7kpQ;_01kF@y?g{O2bqQrM^_I<5DAHgs~U^C)v(PJei~RWn3b}ggWOyV5AN0%-&Gbq%P~<bf~W>JMI50&!Lx9frz3n9b)xI?&B(5+tBM?=JKQLAd4u3EmyQN$yxrx<HWWLMM;VsOj$g;Fi4?Xj29yYHwAOpS0~NaL*#fjCheY?3&`|TTQV}2D{4<@7cDqa5MnE2Tu&^z)=HZ37i!AuR<9p$38vt>}(WyfdC+xXJA}5UY5fHdp5j%|(&@JNB^v$8yVeq>wg>#L7-3*<v|C=L)cs9~zDH7RCx_8Y4h{w?a#OZFA?IiNOL}5E@M-|H|=(`0J(51H$E~id#Gi%KOd$Bq}WDnMD@iqf^){8DnK~;5DFURaXM<I9DC6X~Lc+ELUtWY;a!w>T{0`FphX=r(>|Gb@xhHsP4W!>E=LE)+AKFf(EITMl}N?@P*Co<=Y7r0Z^G?ai!Sd%eolByr)#pca37l8V@Tfq*ywa9|_IcD2c<Lv6rV|NSb&T!KJrA69h#Siyj{PFqy9E^EJ%rUemU;Ulx`NPu>puM@Zwg(-Xfm&f$3|}NnUz%yswb$Ga>2VU+KFct_zG(&wx79dCU0WmDU3Mgv!8_iYd*6V;%wzPJKq+4-i(ttx#yzwyTRa6>%yF@!Kr)KxC4(n7Kj@f`akxvQe%DUPNeKT;V1j#gKK%R{XQyarJJEeRl>O<4-mFf=umw~$a{*6;f%m|~#QJwN7c%sbw|4JwXwu`v%<^fe)2`u>A6Lt~51y;GLB89Airqc1We?_yk2wnh1s9z%_QksWr=Pc-ph(8{K;Ro}BwZ{HVfR4YIl_nr0JjI(;Wro0RgwXg5{}Bu+v1n7rl=ir%!Bl(m4vS397a19y3qZDAR?&tsk{K7QQLCXB3kLXyw-&jHqp4H_@edrqxxx8JUUoO;rVtFXjih-4zl*ZSq<#4Ig+K;<ar>A!)Zo&gGuNqji?K#1~SgZx@eY)sQwg1-8Bz4yIYeINQk&Tr)JZeFSs%%pTs70*!A+}^@_Q9s(!9Vhn5nxJwIRCCqtyMIc+suHXU=?EOcD!v&|RT-Y9zRT|OO$=X~|Z9X|ivQ+&g-g6z<xEf~q!57=Lw+2IQ}zcppk4!^o)rXj**u??EsHl$49Pdf)$)6T|QI6U9k+>|Z*-6N>8%llqk=IqUvb=cf{d|rK22t*Ih)3^gw{Ev}Q<e37bP7omUaDE9w<`L_;22VipHVUp4PsDkU)l#Oe2N5Cg{VD@!xiZVpB)HCQtG+NI{I4E{Xi|*>)bBonp6!JMW!h53v8L+SlVHB$iwDvX=b<_CyTv%9(T36!x<Z>x?Ri9Jr~gI*0o!-(gPvR0NKIYM?&(p1A%~rkmmfz%M~4IUIz9R)^<10ocXCL)Wk$nXkBb@f>!-ZL%7R<F9x6d7p^T@HZ@=o%&v2GTv&S$qCID$W7lDlZDmAV7Zc$etYj`f5aqhdXQ=hB4>b1@XT-IX@s(UO5;<m^>j99)SZjrZut{l;=5FvL24)X`GdP2K~pX6?f?b{s)8+%7K!!VCAxM=G3NS3CHyDBK^^fuJ=Pzh*s$hW)>S$Uf;UUA3Hl}F^rCH57QSTaJ>LqwhmIaWGyuAtw4UZlQxT(gm90)MgFJ%HJkfLFKN!)-dnE-5kp3}l_+p5e|2*wyU?j&eUd{!)TwP=c4D47Xv>Zgp-)O~4XCPTI|9ILpp)=}56D=tCMlW;i!FW3K=jR`nm!m_%&V+D!?UlbzZfDYr*rhh2ij5UEw;r7XMQz$WQ$%NA~BF>~ZWSkb!zw{W1FgK-Q%v-mA+AV(_}S@QSaR<K!4^=g^~oK20e7+Qr#+f0m9g?ell$`<p=;A)nbya(3ZA>tf{kToN59l@c~Z~RYo(;wfhu!F843E{&*gBdCpJ2_aVq&Z5fo1-dX5FRMo>2=8JF8*J$6iT-ghMD)F_(ug}|08Rq_HK=~#7lJFbR%ayu%}=G*)T*IfNHX&M)70~$014p$W7qD*hGqj72$#UU)&=h^y?_hFH&SF7SRzq3v&ZC@qug1wEB+C?!4MFI@dRlC|fL%N{A6`n55tb_FUq_$YC#z{0?sru~Wh!0fAqP>7T^7PRgvHYvHk_y%RSP;JriT7M0NxBj=#qc=}8&B&Eb&@GCfAetSK+&5k@#)%_Qy%6Ur-R=)cuK%5?n3o56OlHn9NisSzf$7#XhbDVzt_Ceg3eh<`z27jlNUPxy|vIMLY6yIV%Oi@}FyJ!Bhm?`<ZviWmUu;Z(4*J6`hoONYKM%l8hjCm_@zr`m5OzOIcFW<k;n>Z(bs|%h`G&Y^i|3rAXI<Vr{eOCsTQLzSWkg(7dPtO20YHZU3m?pNY4he?TqcdMrslPgfT}?*S;Vw2_KH7(eF*S&+BQ1gEb_a-W^cXq<vcFAkFiz`Zchn7&aC!0cM0l)0-0NYshk=SjYXw&$H3$uQ7s62!KC(Kg&C%v-Gc0&sUi_cagGPcQO8sDsMa3TrXa?fl&B3!OX^g!Fj!Y766yrHG1Fn?=Nf!84bBPS3JrqM&dvhJl)!nqiX4080!zgghwx>u{(j_BS0WBVi69k@1#iJ)O?n@xNHF%iHwTiqq6^TnU-#@&XK+)O?*#-gSmb-nLjf#9>1odlFPI*L9FMCasgZnHz9X(LTX3+TJwWy7#o?sAWVDU43{o;(^m}0$lqsCC=ErRCHmIm3IM}ueJYnp93g;->f468M7?%NmR>ic<jDCQv<#nX79mtFhxT*KU>Z8+K|buDb;6lbebK*>0oN)5YYm?5!8!+A^;lrcRChx-8CaTI>I+mb@129yb}4RIiQ*)1}+31}oGp$^3f%zByT$DnhN{jfYBhPC>psznoP{|Oyc*4Vio{#b~>r5>)HxH_R$HZX$dr6yz-`n8c035o)gz9<|o=Q2uWd%ovHiX}M#?$AfKK`UT;4&a1&rGw`ZN8|-tz{lhfwL$;I%v3XGV1tA@Z!Os9_FQ`u+FXvJ5$yl&5CS<f-Y=1|mX0hG<G59iwu32Tz-lmZ2}%3aF^e9UxGk{isZ5JkEnm|E2&>4{tXses&by;x5J>nekOZqQvF{O|Uu|Jf6|*MC8^=Z<$ci}*tpqz@&gxFO!rau9*s|?%f{PA*`7pwaZz`em`4m$DSWv5u3<%h(gMrl|QB7~m5{Fj0m|CZ!yPKn|5zXXSiO(TG^`ubW(HfzD%WBz%qS@mTp0%DhCx#(c08%7NdZr4FRV8uQWk)2wg*hl!ouwg%<Bq|plrbV<zA(2%N%gV_539PRlw>^|9%~c;R0YYOqePQmcsP%J=t*<fwu`jd{M1=pat|vx!+V)2T09O%g8Y0ozfsFfWJQyQ&|PC@0Sqy_L5E|lm-$>q(j}oO9rxvUTpQu0=(0eaU2uBhM7<W{-!+8-y3(Z%OG?SWTZ!f(R2=t`s{=AW;=DIKn7XaoDBkmE&8*zv_z#$Zs-|ooL6%o&o#hB`QYm|XY;Uq<q}Z+4J+BG87Yo-CbtQ~+&EhU@$BI|vR%k>rHp>pJ;Nk7BUnPRM?qAgAm`|*t1=*hW4AdU=JI&3wl#WaX#y#`q@l=Vd^8B!0K7EuAD|0ORwS47fi2;myj{te+a++`c{QH-c)SVSS=Ni$&jt|M}2E#uxr3{b=DQLDE`MrrTAa%^wD9?hTiBDev#cGDm>;Di~iNiu^1P^@B*0p2L74j*kt{6@QcGXG96^igWl<rk6S5c3G{h;Y;{Z@vu8q;L@6SVg0DNj2D#T6e<%405d$eYhO)!Qp6#ZRDal{JK^?)6FCoWE}6ZS(y+&E_R1joQCz=M!11JSX=37s);Fz5E)PnK>1BUf<Mtj}^&CtSrF81M5>C!K;;w{JPjNywV^Y@M5fU2k%lxx_gS-Jf5QSe|g$s7jWE9nE_LISRLhnv}ExB<-pP>r!=XnR3mFzrM%^^^6>8NDK+#%bk7Vg6Rlf`#o?(oe`Yy!+oNzz7F01mxY!KK(R<1bYq`x~<S0p8jqUV`_y$=z!ni&0@imWlxx3yymDs%?y@{JMEX7=vvSi14wSlpO<F)C8%iXg$J6;Wc$<k7b?7XQ3mpbK-c(YoI?kR#5v}$d6(OU9F^<5d-Z@<hXTxU%^w`y775_H;XhP_%b{<lxd@&?s|6ud7%yGh8j*6Xh~|MO;j;5q-^EVMUNk!?>{I<m+!TSgJ!!sccDp(zkKjOJlHaCX?Ud2IzQ96TS#QIEiDx-)wyA*4Zsr~$As5G=!u<|i_>Kj2`uk2N!T8OI+k3b-Ia!9XT60f{CG3vp~MA>##pb7DSy{aw;vYp3?@kpdyCi#Cj{ZPjz6>rnpf-Ty9&*w1^_50N1l2Cf}ehgq$rwrJ>BpmeXoYOq8?vrwxU&KiM31=bf(n8^@ZX9Yx&d7_s#-^L1~4PX+I|5rW5Uaj`Yzw41uf)K4fGi~62yrh@{lO|w@lyJB_R3Y%3AWmsm=VCrkcd#+nAJiZXHLC@+Q-dLm0$E%(j4RTZjO8#TQZFH<VWbg$$-qH&6@TOeSvTA0u@Xv*D8m$zQ(N-zQ1CXRXc!*60({Ex47mSd=bMXO1JJKIfCq{n!y~fSIx$`%QsFcDnncwve~Uk1q?fw6!bx$-5`~HOSg|`N=z=hF?<jQ909x4`%Z2_TC0sn_Njt8fJQ(>n=DavfWghBMDr%Kx!2)87%5B47QH&QZA;p9v$`%s-&Ov3VaV|&l+>&#8%(Iqfp_Wa`volPzIlg_fAd4(%9!9i*$*#aK+C7hQMiEm1@PeG0%Rbobgi%}imRKOQ94wv^!;Kf^_~>T#VuGf=hgW|gf!oO6LYxV<8bNGBVL>SZGS3$^rO5f!E7s2?0!c1Ch$IWgE{_XvBr&Y;tmtifs)-@j0of)7{SAw;ZLggUiZ!oCgNjl~Z45^&q0(wN@-0=gA@~v&hrBqxf`&>p0MT>pQHN+$N(cN9emX4bL2VL<ug*+vBDj3Vfll6q6U8rZBov-oJN$QJN6jVMofKiKq-s(jD6qxZpK%UW@T&@(l$0F;*<8Un36e8<)Y)v2CC_cQUWrc!iQB+7_n@I?;;)x=v%BGLJF1nBg4|VgZ5~ZX{_*aM4%f9j@EtG-tlFkjmswv0X~NF$gd@mKD&EQ0uYh8P#vwBEAQ;ic$)!f(qM48)2-EP)lES84vLI`nP&kPV4kS-nu{w72p#MZJe6LUv)s$A)H>b0cMOg9lHN?0mkrfPB&=Q}YY{^z#g2fFZfo>F8mbYM0W<^;gM(Tnmm)Ppd`eTmhQAInjcC>9ZrDZt|t_D@Zc1ogG6fA-khP4>(;l4P#i@8Gz-snQ?>Efp81+q+uu{p_Qcj%=s7>P~524Q!>kQkA2_-=>~H67K2kHVHD|Mo$$B#dPI{8*b!HQnlY2V;rjW);c##An3ikSDk2;);?SY)Z5MdQ2lQ#qF7k69fvJL`lSnH+&z*aZy|->cNI{4u!BUe)=M8j|m#J6R9sA1eB*YUpIO=95En3IukxPelc3q&i-(~9i%|%y^Ov(*!B6tPkPVi*85{r)5@tBip0D#kcYIq*6DxY4?v+V!%Ip$cAgrB@5@8ii(be?V5Q45Jd<B7GS26p^-;%m^vCsnI6IU_zWi`uW^?L=MXy8|6lSc>W};MjjSI8-&WG|qa_(b+nJ;-2xi#Xnh!(Z()1NX3?RNM1!JaDtBs`MU3<e~xT3g)f>hHe^|EP`I{i?CvjNfpCM_=&PjHp+(sL?4N-BTuOLBb->*<-RY(jvFMyr)n9=n#zUyz(04s118kp6Jyi=KA!NJ)R%%=Q}ll<+kc$Lqpv&qdFuA2pM5vY8#M!1FuPJ)y(z<IiD@~v^#|qN5wk2AI3u6;o6eyPs{^MUG<NtAVTVVGQ0EV@uYYJZ7Dh$&L0MW0k5HTagGWFp{6LHdXF7_Am<xJVKyMoydf*N<|V&Y^LGo}Ln1R^3e<8XbT*K4O{jkwNv|0AnnFsMnLRuU4?8j9=j5n##G0ULOi#Uq2Y>x89xxvU8YjrHJa$tJd9Mnvs0VUYqudb@X2GJEf~9LvrTU8@6a8EaA5_cWM?oWQZRBiHph>1l2jY!0by@G1w8IFQ$zf_)%K<CAYmmpwBOWGmNrU!c-s%oD&6fLMs7_}qnbRzj$!LU{tyCCV=6rb0tZ9`t+3069wfNGW$*p#;Z!+f{3u**6nPdO%r|)8vjw49EPWiw>rUs=@oK=qt9_GANAlKTqCex8%^<>#=noQ~sDUJ>NK=B{diK_QBUKMN&n!4&5AZw%k>y6T0&vUyV(kGBY0b;FJI4q~_`&;!2X2NZ3k){tr@{nkOj7Guw1xBE^J`@~6XQjc3A0V8qv|-;dP;f$cVoyaQ5g<4^x3V#Ry<4DvU-`GBR9)c=4}7@>9JO~>YV}%*fj&ib3AW-X8b4+7&?8HIAn=BIKCGnww|~9yf*lfuqzm6XY{ZXFM7t_IfQV$_tFH!Up}NWfbtB@Q>&DN`Yq>eg%`irX&i*PevQ1Br&$2MDm3D3>1kq6W2oY4|V>Bp`iKFZc^(<RG&9fVt7{!bRz_nV_(2S8}g<1#%<zR0QS)p{^okHcF=Zbnd=e<Tw5MX3j83akhn!xqysCU6s0X=x-0btnzx>9K8hlc51TTXBf)AQn|Ge(+{<ofhMlU&>2$DzGrrYJb{=q)dkQUD#D4<l!}rf3ggy&WbT$51m@OcbLyL7^hcGBQG(^}sME%UOfsB~$_r!3asO6ArevK7&<4V+ulI$w>P~;YaxK>Mre%NEhR;H6>rZ$?}@umT<>Re*Qqbq{^tSO}pg#72@T^N3RR?D`+iVV(E&QPXVif8UcIV9`OWL;U)aB<NA=5xNMwOWZhRIs241{AtB%9#x^qHF4!EonUZcF^oeVl?V=|3vjCyTWK}n>XkftNc6448-yVq}$)Q*PZgatEu8|6pLfR<TxrMSjWX~f9&IzV{>UuyqI2rO6l#Ch(tQYpHMkhf%A_?D+7IaEeNcJ?dv_|Xwo0u$8nRIfCRuh6{@py;Rn4*vYHBC5pD{*#G_;l5COCI}1fEjXG^g{0<6o<{;cO0VpLwLJ~4~vozgkpRQX-dI#f0N~OKTyj%qix_>r$Cw^PYSw%SXiAyV-914Q5$FE2NE^S$Y5oAimn-(l|UB_;ld~o>@EjG5pPBSLQYbN1R$wrWQCp<#Vu~l`^Ca&6Jje_ys#idON`<?d#+$(E3YphwO1W^`E@PUqMty%>4FVPQA&<}sFKMUhQDF*QHn&HM^h4#UxCT2rSL&vrTYd5ib4@=C9GH@SOS0rN5p;rQZgXx3w~1;nS(R1Xh=%0x&QD+0)q_Gy1VkF%AvmhpdCuCZ5V71DbJ+)2OyG{Q@<j+3B)duvd!68K$bXm3FFcG=x4Aas#YMww<C%RGN^<;XM07a>6v0k`!3^)oRZRkOzQG~|5;+JvrgBF0m{4*)|T&}JS-K1dvBoDqBy-3aAPXGoG4L*GNA=_TTcE3i951p6;xj978U5Rtr#(DDG~qlPL|3YLw4`QgUcV&tcb8jp(jdCl{EeVsZ`hMefx{TDaY0sO3PVm(khfolP8CxNE?o>J!ShNRYs{Oy*>f(mhC&6a~=RDR3c}GPa6RJB1h~ofl{b`Z8>klu@{EZ$C1kzbcN`|!A}+4WI8-SS-{grvJ+HZvSpJsAzIwXvq>^p5&dq6xT#n)t+B6By8GgJ2fo1I)`Y^C)21Yoy3}_rr6NOBVQB0;1cpmirmF$dwd^=l7~JgT66i@FoZSuBz~j)}g#tOVX6fbO_!A`B4p1C3G}H?}<%D~)j7T3^{1LRrl4H7tLM;Q8W-u8U!bDjT!j4WSVRY!2fagD{M{vjq`2O?1*AahiB)($NYCB)Z>nZ;E?X5sFZAnr+^f_v7_ER270%Yb_?<~=rDpQ`YN6CUTF-ikK&e%D7P{f+lV^Xo{i2v#{Wm29pjfz9ouy`CQXFVRu&mxiI_V|ee(O)6pUn?r7so39!Gt453d4ykkL^_L;CMIL0LV1DYLEWNe4U6WE#Dp~0{rvuq^opBn<Fv+I41NV`w<Gfy0pM%G2ttJe4mc?Fj2jTq*M~GoqJE+t%?mM=vjXpfO$>l`iAgNRTw$xL?rO-AAPuFaP8G};_BL9t>;Zn37l5Y#RmIuf17$Pyevfs?{w2dd7R|n;g9+*2<>_QDR=jxOW0B&Y{s#Qi?DSsBhxdga;yB%?cMm>P^GI%wEW9z}9KIcv+sv}!5t$80@)E$z0s5fF<V=m>{!1w2avX*QF2X-hn;{qHGWq+KI`}=BpMX?`BS2BjB7pACvUR)P3I8au{NS&+A<(t9Lh%n@zsRn;wq*$jh5a>LNi-2~98R|u$L50f>|7U04yyuBpWc3s&l@k)0Met0lOV}54?nNNnJ4{YJgCeA1U~%f6HTe4k$9McYI4VkrbvlU)*f0<_QgzcaqXK5^H`MQRa~$L<D{wrlNH(%*fq3{?vJnkE5mgg?S2I5!C^g@yS9Yn``_LIa6GcI4`tE_qMp3*V~o~(efz%VtIf}6FN*T=KYKJ+H;}@Xu?70-jJni^4ozr%Qp%kv&@ysX(-vK_EYe_9T5TS>+{Silg3mVEP=i^$ha{yqc|@5+ccO&JbcoYYRg!B&2nf<(D01l8XS3ZFV_jPojcX5pv0^6$>|a431iYkeFD=va%CGKFU45j=57Bv;|62*Y-*vy=hvl%4MbtQZNUpm8c*oHHNwBC6d&r@1+F}za%N4ZEgfubGjT$iFs%v>U?PYfja5Fy7Mj8c!9+TmmpZM=L-{cc#_pRne9vEB*>xn%2U-FhI7~9K(IGWfDf(xzB`S9i6CjLdk*wLi*-I|XK7;6B@-btN4-!)t|YhGEA{mY@IobwY+S<G6gDOIHN?tcGmZCF0Wf}*jvASgMR3Pq4!3v|BlsJXoO@HrDwo*a#qd2NsMM}3{oAIY;R%l4GS;VgcdmFlxFpRZu^o5B0@`<lbE&Y0lZYB~gFrSCbtnd1z%siHvL+7%yvUD?D=x2Ygg$di_{9iXd_;dCuisIBZzSxG%&zX^cY?>PLRN5Q!J(oX2s?sz4XEKg)Odk01WNCgyafx#LjL^~D>R;W7ID<<GVwRAUMWsh7gc}_f%Hr|wkRQINMYLc_K@*bk*E`}bJfYxa%bp9=|^6Aa;Ec<QT50IK|Cbz8duXWLtebip4L{=eOtaS>&&mj?10JIq)Kf$JG&%kGAuj@69lI9HVb?3hchTqGir{qqo4pWSXiyM?nVWyEhGeBsMdM<&asH?9QII(Nj9MMNOE4EafIHma5L;4A3>I5ZBboEM{7K+E!{gz?Wl|6e#l#|d6Bwf1~-;q)C+{R$HBshX(<A0V-%RE6kYmK97P0dVig+1JS)oPnyuf=q>LGht#-nH0D5P}4_6AC+f-%pSTZwhc6klLwMt#M`XoR$>%mMbNEosSY!&2)EQ(Iw#!D6LE{?VR{UiPY1P^eWVuS|}y@C9-LOn2H&B4S$-hfg0UdY%vJ!V@=&h@j}K-|4q&M6c@Sj#lTd=gF(e+BwZnQ7)R$f>DbWfwR)a(6BIk5C0dEP?ZeuUtM}I}M2^O^)yiZjPK54&t`v?J|MQ75Vk0TQ_n=NR3x}Ow7mMCieJXgBXDZ$Y8OR3lU)YWcq97D4bsg^?0+>`6dn!hr=-_ZPKcF6RNvdJpOp17}?&TW^6TF?bzuD3;pO3pFP=I>KX1aS~5ZG!y9lC~OLXATy4w<Ar*0$*5n?yYcq|X5i1bTDMxL4y&b&!VbNp}?CM7Yj@&CINNtwb6h6SOUuCn10~Q1yy{mUKkN`(YfWZlSF5yayEf4-0Jwn(ox_4P*-xZK~cCmRGgf1|%cF^3I?SH<QRfYC^UCBGKn;uc_5|v?)B0aK&2#jq`#<P@t||03In&q*_g`Ldt>sSZW*eaF$%pds(t$O0*To{}mS!Lm0N21S&%Q*s9Fj;s({D)wv5UbXV<cE5S$i=9RID33L16T`eQ`_M61zGrX$TRuiIGuxUp3qK6h?x?bh;AFFn3Hv67edDL|=)CrjXVFkelXrWn0M-DKn12Mb;%Wi1O;g2`#Y+GtW#}QI23B`@(uq`R9*C=AtZ+gh1bV#$+z~8MOh$qg-UA8N<xKtf)Y-dUslr4<6M&ef-BmhkwTC82Y-%X;agD#4TF*K-k=hT9yDsa&ul=Wi#6=MIg4!T;W(#c`mC5n$>Bu*8t5lZ|scJX2$3l#T#x~F_<QtJTTDUgeDj2_*Z9&*lgqr^I;C$0d^#(E?o@(a48L?v$sq6idS;HstO1-R(}MlnEl&8y2@g!x~xI`1t(=df<b%`6#j5m!r)_(+Jm`HueQ-dWf)DA1>NBWzhv9_a+zmEPio@c2(<RvGD}Ku<ruU+Df+4Q2}X{IqboS`#teToM%O0m=)V1)2$&pXMbK=!afGGcldl9*JMj&;`gteTi=$MHzm!K`ED78SFrcdcszOdmvAWqMb%{bj5mrg|KLSX-<lreV)A<K<|dP0xnWRagg@X+Z4%1&EzT6({0WzP=Y@kv{Cpj;FG{R6Y%T>WHmV0SJeYjYh9B1YH6jeqq4)YiY{bPym1Pn9xmG+BkTNaS3QIv>h`W}sbg#;y|kN2OOoybz%BsX35#uO7<cwhXP9YhV=33XK%S30TF*<>#4wvXf8G6k4f0lU?C+E%DL_;UwpsCf4gqz|TLHM6Wcj_^$~X1%R0p`ID#4pCvJ<AEzZ%LZ)l^6pDG^VV9UJn5cY28FaH?RG;)ZD>uBQ13hf74qL^PAj=7f%OWif{e2FM1#td>cwN_D~NGgNaa`t?<X(e{vxJhqSljWeF?%{9dS7{6Ut6d{LCGGn)AGm*m%lsE!4l|AhYtU5uSRu2J2h-4lCb~NXDEpf6mb?&1LEq8a`qRcmr@U9ER1r7D&TH-e!<q7+}&IfI&)nzwV0g|u{m|C6(rl@*4ex#yRl3HO-0%Woa77CXwpoLs6d_c1<<QREPRSiB}xGSKK0)${|PmJrBa~(EBcF&6Bol=Jq-hR*yoKUF7=>ViiaE-ZZo>XoC5D+S(c=c9sZ33;6`a=X9i0;8T3Y_f_Qzogh#Mf-7U0+ZcgmbflOgE~bsJ~+=EI|gIle`o?WUQ+8I;;VTcq!?yp7my0-Y7_a-(4fPeR_h{KPd46A&=|<a?oB0YU81DvZbz;Wg~>K6Q!nv)M_}#tF~Pdpffb&#vuNXRxs!zBPWWHW5iiqpg<<x7lhaA7GU#Ysei~pNm5*i^mUCZd2THpB|(2_DHQC*UNdWw5`O_H92NV-fZ)XHPx1SAH@bW{rHNnLjYG%!lA1l6rsjhJ$srMfwA`9nJ-g6R^V2yv78P$M)V;{bSE<D)HgH*Kh;Q;_^?u25ZjWLhPz*0m-8stjhorQ{P*GKrwm#)gozD9e=K=8nLq#t%?Tbn4>YxW=)$~Z_NRL>k<1#<1diCo!nX`KoX76=(R<T`L%NjAwv(4;Kcu_+z6nJ0R`FCs74l-fq8u<=}_Rv}O@fE}7kRC^3dwrHS6B2224MfW|&t@yr5${3c5oG8J5`46EV6=BXq*_cP$Ih!MYtel!y9*&2{v_x4lqhA&HsHWU77j*Xzat>&_Gi&a+c?=Ix8QJkQkWgv#qYoTB&%?i)D7?RQlbo~MrWU5T|;Tgcb5Y+qV!q4Oz@$N8H7pW=3-q<Xah!5xg90n5_}pYWNVrb>(whdoGF=$zN~FAdp1Kb04eOBvg{KBz&<zwTi5{}0V1fmso<lOi0m9?EZc1^9h+;k()Jrx&!~)FSLN-h3fjE=Skr7o5z5YCGH%Ucz8*p79?hveRH*SBWJ1xjBJsW<g%J6EBjAVTAYS-#qM-Xpc)De-mzMKPxJn9gfszhZar7k@hLmJO)`$K2<xe38Y%6%e4z84{Dfxj$73d|N1&~s`M9sA)Jt>DoyHfAtO9}G@5>^aT4M*MycZ}r_KmGbn`Os`t8T(6%Hso<(F1#SosNmgKGwRLJ$UQ_Cts><6;-l63?>*_aqL_}<V=kw5u9)6lb^zxL0Rz{yAR$)c7|~Pu^s_)%+mzod&^nXQo$N?~>L7AKD+M@Y5&og|ud|*+u_cavU5RXpnx-wWS~;Cvxo3H9yq@s7f|`<hBnB8txx*U2`}&8fOWby-+j#&>m$6D9T12*uladVDU5qExS=gnJvl(HaL;&M*!zP2LaE>>Lihhce`tQXoqr7j*{f|dk1;3~=E9#{hcj!qN1<JarG|ME7tr_ZNAF2-4=bt`_nDzu9O4KFgSwhiT@4g5*AgM`OR_t6*O_T>0D>GdN^PEjB+v(yJ9&gD0U$2<AaAAQCLFYMBAvvyjAuM$R^TJRuGhe$-tG;oTNi%hhH4OjAFr0JVOUY#_Ks;du9(M01VNfeQn)-$6MaPnr7{I+7uL(&Y4eB%0x51LxhUDW#<yzuzbUI7e?xuKpEA-Bjei^4m?0cHAo^>on&ftdV&hV3`YCl4aZI`_JQRlst7H!Qk-x!!01%!Yi*;%~8T?TcvxnKNq0;b4=+}+Rt0m?v0$RelgbYuo=oUauX#c+CiP{aZZa8k}58LVB8zzTG9hQoFbP&AHo-aG<quCN+7swZ-y-Y;0yriD=fkZqxV<=HI#Xw&FqKU8Z_)=Sb&u95V0YE=!nHH$6X!B;mli*U50Tv>tJk|_v3>g5RuFXZ3t&U3)*QO{LkcAm7TIw{!0mq2te9I0om1p3$kJb9*|J`hgI;-5QZoIV783W^+#ke%YqHHbmQzHOW!p}N&nU&jx8GWEFNRGz;-3cVV7M>X{n=Vv{i!+?;da<<BgfH-ztj-n!nyMr$Jq9@ZJ@gF?L$fLUu)YvMJLKRUDGWc@VJ}x++-40H50uYGm+qyb7>0GbLG4U}M>ebt^U7nk1&JxXb#nMyT{ZX{IYR(s&0=g7MA(#3P)e}r6##$iJfB59X=sUM%V4Tu|gGFQsziurJN6@h9%1<2%P_#(i_=afSSx4gh6J&i4Z{GM!7w!C{W;Pw6VMALqK&!#PwT!fQS_cx!I)EeVvo35P(^V`(`Uj@kQ-+2%!*4D+IT)?JBAr}#Nc5=mt(lxyp#dO!z+MdruSsHmK-pbLQnR1-p-t9JV>*D~BkekOth+yb_0dO7j-*7;5<R`y9SxIWb6xTFYz4x=@q!k4!TEJE#|VyoM<+ghLcRNzby)~zgA9QOQ_35*W{B2(!;4x#ei2O42r#FnrHL%lo+X+ZI>}n(0GG3c#MnKAfu>EN)?S^j);9zQtC2ao=l>dJb_tv8MzYEQRO=$^#cTGQr_u!eTBd50*~JbP_1=QRY;Ak3;`zfjrQ~n36_o{i-GZv)!SRL74mD=%L;@v<JIv~cM$~$?2b2KxCTQ*YT4PaxY0J530Ox{ShNH5&b64F#$O?)TQPY5u8{!U7##T25NhN2%l+^=qqe~)1?5kp%DF~3PrD3kCSd7B&t$d%97d827o`3%QQTX&5AN|qX2(-b2o?~U?{;VLq1&DEzNNmbyoWM72E)u^mQB}gw05nX#hc8MPUS0CYFpBE!J1ODFQOoAF``!EX1e48FS-n%HQuK{qINUGn&TxSC4p47zof*!jP*g`eh_ocxQVCYEZEE*YFe;(=ao=|3Xe#d1SZbi7bZ9GHlM|&)I8a4@A|>r;PwUgF5p-|A`A3S#X4<7((S?a&PvizOjKY-3NzB!;7CyqkVT-Cl_5hsIXHq9(SHq2FmC^*wuZH4IfilZcx0chpRn;<MZ>B@*UQGt*fVGN#WCa<xJxPl|mfiYgI8BvN8Ok!wzkU*v*`~e}&=Acvp8J7r<5r*_m^TpUDQ2crd9>bn&sJj;1TlH${^a|aj6^0k=1Se_#Q_zi<l7c9%w>z(n+X&2>%Nmik9zhZL%(@-P}WoOa&W_bBK5Z9+^wEM&<rZ0nS^?4ss9@2CI&?2IG?+GrxsvEVbZ$A+Xx&`x!qi@tfFG~dK^Ay0h{$gL1x3wa3&Ww=^k0A?&NQOe-$gcx-b&RMn&*UL23px;YGt7ie0O_3<DN4Xl>ED{XT0!qNuw-%))44+}>rqyBe8M+PpX|)Om)lqL%fwEi>Gd8qcuDQ0}_8ak2cuTcP9iV{$i;bddyoyqx>%pW>@rD;?2dk3V#-_V$oMFNlj0W-={UUn<a|sWtlqt_Fpq+$$?m7~u<o`0JV2_|{u|K(P|X!QlzFZZ%R0ym8d^g`gozBzA5}>GB;kq93^IPqq9yN*_HV+WM1*P;mA$J>ds>S3hDA(1xo2AyZJ2s#Jk?Bzxc`rqCxR)9s0H9{_WebSn5(4HERD;X--Q<$7?G>XS=Vk}Pk{DX1Wvhv>O6S>B2MGo3v96QFb>L#cdqr(c<!K)S3Cf%KGTN5?efcNjDJ9J0j!`eUuuV;=0+i0Gu_)1_GS(pIMfn-w9lVZ|?1Uk+JFulm$FFLnWjCOxRx3TrNV@~-~Hu#9Q7gw!$pUY-eiPqYl^U*C1f*JwIV`cYj)_1UUrnjBeU7UPctBq|fi0+DXbrA3m>QaSx~l$A*5NkdhNUPY955Mv9{Tp$0yxm+($jc<2`c(<Y=>*jU3N&>H*#7=i!oBQu~%IYrL)n)!rc#{%|fuZiLp_D%I1^QD~@7bav>FZYPEfaa*0-Zk?QfW10GlmP1?u2?sl6mTC;ok^R=r#;fZ@Xh()dp8z-aT2mZg};R$~s)Bd02&}Uvc9#cNgHy0?vAbfxGsNdg%U}t5ZZ!LYod_JB|Jz<^*lV%LegOs;RV}vQRPSa-asjMXr|W&?IoD2Lq9yL^s%46v5h0e}6V*t4Uz7GSv=Y*Q*#}NkYkTnLqMnpbreRdMX<<iLW5R_uCtZ8A*6FDcwDinACU{?mBQqx$xC!UXJMz`hq`b-_w57ly=y^oZB}`|KvT~Rj43p&^$QQxT+gb<29KSOgG|t^W0q5w={ie!!lgMtlz!=TMntVs_{%+X<7dDeGzfKB}R?PSz@S5uFj2)n0?C{a8RG8#_`zbMb?nAn1ml~hog~0Dqsl{#;JC-D~JEnTX`_<R%S@WQi|H<{90ehg&#l<<^)_14uFcy<?5p|Bp8qmEu<LYDC-TQM}hXhu3j3a!Dx?onWKoZ2I@gc-;qE}?$MDC$k^wa?r*<JfPZbRXsh!c)w1nX4;&gf69P_2*!0*?yd`vT7zj`NFdiYk*A;bSSm)KNj|Sl053SFZ!DxQUAaWM!N^P8WLYrs7;&gTv`1P;lyUpCnsL1tyDAMth4;fau1c_EoDxsZE54#_rrdP6LrC}L#K=%sph=HLWE})H}bw@46b^or)--i<B$Ul=GT_TIC0W=T+B@ClS)G~&u5QAPeo@2S__lvf~=nwJrY(V!KdB0GMm-^ceYvIm5Dim28M*T#<jyRWRv`1|~d6M*BMg7--^6_Vhi+Cm3Qn#V<AXe^KS}JrqiW43wrseCG#b%jRKea&nZm2Y(M0jKDYC(^dZT##xL_dnpl8o7-?_Lgw{N?4TIK4->24lT5u<1n+Lb|prxb4}MJqf0Bs@)>wM4;HQ>qq_mRW2+giY19S<GrP(h`GbyOB`6SwcfXHziY>{bL%adwPi8$;+y*CuO@;j{ZJ~h`?B^i<wPpy*4!03fj2)eBED=Jb}EB5(<KUBig)xNq*oNjVTyfV1)aK`a%@|YDoK{sEy3>s+gVfV*Oml$UDTB{eENU?AF7d=a{'

# ---------------------------------------------------------------------------
# ISO-3 regional groupings (excluding ATA & GRL to match reference layout)
# ---------------------------------------------------------------------------
_SA_ISO = {
    "ARG", "BOL", "BRA", "CHL", "COL", "ECU", "FLK",
    "GUF", "GUY", "PRY", "PER", "SUR", "URY", "VEN",
}
_AF_ISO = {
    "DZA", "AGO", "BEN", "BWA", "BFA", "BDI", "CMR", "CAF", "TCD",
    "COG", "COD", "CIV", "DJI", "EGY", "GNQ", "ERI", "ETH", "GAB",
    "GMB", "GHA", "GIN", "GNB", "KEN", "LSO", "LBR", "LBY", "MDG",
    "MWI", "MLI", "MRT", "MAR", "MOZ", "NAM", "NER", "NGA", "RWA",
    "SEN", "SLE", "SOM", "ZAF", "SSD", "SDN", "SWZ", "TZA", "TGO",
    "TUN", "UGA", "SAH", "ZMB", "ZWE",
}

# Country baseline intensity weights (0..1) mimicking global multi-region density
_BASE_2015 = {
    # Very high intensity hubs
    "IND": 0.90, "BGD": 0.92, "CHN": 0.78, "PAK": 0.80, "JPN": 0.84,
    "KOR": 0.82, "PRK": 0.62, "TWN": 0.86, "VNM": 0.82, "THA": 0.74,
    "PHL": 0.80, "IDN": 0.66, "MYS": 0.62, "LKA": 0.78, "NPL": 0.72,
    "NGA": 0.86, "RWA": 0.86, "BDI": 0.84, "UGA": 0.80, "MWI": 0.76,
    "GHA": 0.74, "KEN": 0.68, "ETH": 0.72, "TZA": 0.66, "CMR": 0.62,
    "CIV": 0.64, "BEN": 0.70, "TGO": 0.72, "SLE": 0.68, "LBR": 0.62,
    "GIN": 0.58, "SEN": 0.60, "GMB": 0.66, "GNB": 0.62, "BFA": 0.66,
    "MOZ": 0.56, "ZWE": 0.60, "ZMB": 0.50, "AGO": 0.50, "COD": 0.58,
    "COG": 0.42, "GAB": 0.36, "GNQ": 0.56, "CAF": 0.44, "SSD": 0.52,
    "SDN": 0.44, "MDG": 0.58, "ZAF": 0.64, "SWZ": 0.68, "LSO": 0.64,
    "SOM": 0.48, "ERI": 0.50, "DJI": 0.54, "TCD": 0.36, "NER": 0.34,
    "MLI": 0.36, "MRT": 0.24, "NAM": 0.24, "BWA": 0.28,
    # Europe
    "GBR": 0.78, "IRL": 0.64, "FRA": 0.74, "DEU": 0.80, "NLD": 0.86,
    "BEL": 0.84, "LUX": 0.78, "CHE": 0.72, "AUT": 0.68, "ITA": 0.76,
    "ESP": 0.68, "PRT": 0.68, "POL": 0.72, "CZE": 0.72, "SVK": 0.66,
    "HUN": 0.68, "ROU": 0.66, "BGR": 0.62, "GRC": 0.64, "SRB": 0.64,
    "HRV": 0.62, "BIH": 0.58, "SVN": 0.62, "ALB": 0.64, "MKD": 0.60,
    "MNE": 0.54, "UKR": 0.64, "BLR": 0.52, "MDA": 0.68, "LTU": 0.54,
    "LVA": 0.48, "EST": 0.44, "DNK": 0.68, "SWE": 0.36, "NOR": 0.28,
    "FIN": 0.28, "ISL": 0.14, "RUS": 0.28,
    # Middle East & North Africa & Central Asia
    "EGY": 0.54, "MAR": 0.62, "TUN": 0.64, "DZA": 0.28, "LBY": 0.18,
    "SAH": 0.10, "TUR": 0.68, "SYR": 0.58, "IRQ": 0.56, "IRN": 0.56,
    "AFG": 0.62, "SAU": 0.28, "YEM": 0.60, "OMN": 0.32, "ARE": 0.48,
    "QAT": 0.58, "KWT": 0.54, "JOR": 0.62, "ISR": 0.78, "PSE": 0.80,
    "LBN": 0.76, "ARM": 0.60, "GEO": 0.56, "AZE": 0.60, "UZB": 0.58,
    "TJK": 0.58, "KGZ": 0.48, "TKM": 0.32, "KAZ": 0.22, "MNG": 0.12,
    # Americas
    "USA": 0.52, "CAN": 0.14, "MEX": 0.66, "GTM": 0.68, "SLV": 0.76,
    "HND": 0.60, "NIC": 0.54, "CRI": 0.62, "PAN": 0.56, "BLZ": 0.42,
    "CUB": 0.64, "HTI": 0.74, "DOM": 0.70, "JAM": 0.70, "PRI": 0.76,
    "TTO": 0.66, "BHS": 0.36,
    "BRA": 0.56, "ARG": 0.44, "COL": 0.60, "VEN": 0.50, "PER": 0.50,
    "ECU": 0.60, "BOL": 0.40, "CHL": 0.44, "PRY": 0.46, "URY": 0.48,
    "GUY": 0.28, "SUR": 0.26, "GUF": 0.22, "FLK": 0.14,
    # SE Asia / Oceania
    "MMR": 0.66, "LAO": 0.50, "KHM": 0.64, "BRN": 0.56, "TLS": 0.58,
    "PNG": 0.36, "AUS": 0.14, "NZL": 0.32, "FJI": 0.44, "SLB": 0.34,
    "VUT": 0.34, "NCL": 0.26,
}

# Growth amplification 2015 -> 2070 by region
_GROW_2070 = {
    "NGA": 0.26, "COD": 0.28, "ETH": 0.24, "TZA": 0.26, "AGO": 0.26,
    "MOZ": 0.26, "ZMB": 0.25, "ZWE": 0.22, "MWI": 0.24, "UGA": 0.24,
    "KEN": 0.22, "SDN": 0.22, "SSD": 0.24, "TCD": 0.22, "NER": 0.24,
    "MLI": 0.22, "BFA": 0.22, "GHA": 0.22, "CIV": 0.22, "CMR": 0.24,
    "SEN": 0.20, "GIN": 0.22, "MDG": 0.25, "ZAF": 0.22, "NAM": 0.16,
    "BWA": 0.18, "SOM": 0.22, "BRA": 0.18, "ARG": 0.16, "COL": 0.18,
    "PER": 0.18, "ECU": 0.18, "BOL": 0.18, "PRY": 0.18, "VEN": 0.16,
    "IND": 0.14, "PAK": 0.18, "BGD": 0.12, "AFG": 0.20, "IRQ": 0.20,
    "YEM": 0.20, "EGY": 0.20, "SAU": 0.14, "IRN": 0.14, "TUR": 0.14,
    "CHN": 0.12, "IDN": 0.16, "PHL": 0.16, "VNM": 0.14, "MMR": 0.16,
    "MEX": 0.15, "USA": 0.12, "CAN": -0.02, "RUS": 0.00, "AUS": 0.02,
}


def _decode_world():
    raw = json.loads(zlib.decompress(base64.b85decode(_WORLD_B85)).decode("utf-8"))
    countries = {}
    for iso, rings in raw.items():
        if iso in ("ATA", "GRL"):
            continue
        decoded_rings = []
        for r in rings:
            x, y = r[0], r[1]
            pts = [(x / 5.0, y / 5.0)]
            for i in range(2, len(r), 2):
                x += r[i]
                y += r[i + 1]
                pts.append((x / 5.0, y / 5.0))
            decoded_rings.append(pts)
        countries[iso] = decoded_rings
    return countries


def _rasterize_countries(countries, lon_min, lon_max, lat_min, lat_max, nx, ny, include_iso=None):
    """Return (land_mask, base15_grid, grow_grid) on a (ny, nx) grid where row 0 is lat_max."""
    mask_img = Image.new("L", (nx, ny), 0)
    b15_img = Image.new("L", (nx, ny), 0)
    g70_img = Image.new("L", (nx, ny), 128)
    dm = ImageDraw.Draw(mask_img)
    db = ImageDraw.Draw(b15_img)
    dg = ImageDraw.Draw(g70_img)

    sx = (nx - 1) / (lon_max - lon_min)
    sy = (ny - 1) / (lat_max - lat_min)

    for iso, rings in countries.items():
        if include_iso is not None and iso not in include_iso:
            continue
        bval = int(np.clip(_BASE_2015.get(iso, 0.35) * 255, 0, 255))
        gval = int(np.clip(128 + _GROW_2070.get(iso, 0.08) * 255, 0, 255))
        for ring in rings:
            px = [((lon - lon_min) * sx, (lat_max - lat) * sy) for lon, lat in ring]
            if len(px) >= 3:
                dm.polygon(px, fill=255)
                db.polygon(px, fill=bval)
                dg.polygon(px, fill=gval)

    land = np.array(mask_img) > 127
    base15 = np.array(b15_img, dtype=np.float32) / 255.0
    grow70 = (np.array(g70_img, dtype=np.float32) - 128.0) / 255.0
    return land, base15, grow70


def _gauss_blob(lon, lat, c_lon, c_lat, s_lon, s_lat, amp):
    return amp * np.exp(-0.5 * (((lon - c_lon) / s_lon) ** 2 + ((lat - c_lat) / s_lat) ** 2))


def _synthesize_fields(lon_min, lon_max, lat_min, lat_max, nx, ny, countries,
                       include_iso=None, seed_offset=0):
    """Synthesize continuous intensity (2015, 2070) and relative change field on real landmasses."""
    land, base15, grow70 = _rasterize_countries(
        countries, lon_min, lon_max, lat_min, lat_max, nx, ny, include_iso=include_iso
    )
    lons = np.linspace(lon_min, lon_max, nx)
    lats = np.linspace(lat_max, lat_min, ny)
    LON, LAT = np.meshgrid(lons, lats)

    # Smooth geographic density boosters matching major real-world high-density belts
    boost = (
        _gauss_blob(LON, LAT, 79, 25, 11, 7, 0.36)      # Indo-Gangetic plain
        + _gauss_blob(LON, LAT, 114, 31, 10, 9, 0.36)   # East China
        + _gauss_blob(LON, LAT, 106, -7, 8, 3, 0.28)    # Java / Indonesia
        + _gauss_blob(LON, LAT, 121, 15, 4, 5, 0.18)    # Philippines
        + _gauss_blob(LON, LAT, 138, 36, 4, 4, 0.24)    # Japan
        + _gauss_blob(LON, LAT, 6, 50, 12, 6, 0.26)     # Western/Central Europe
        + _gauss_blob(LON, LAT, 12, 43, 6, 4, 0.18)     # Italy
        + _gauss_blob(LON, LAT, 31, 29, 3, 5, 0.24)     # Nile delta & valley
        + _gauss_blob(LON, LAT, 5, 8, 12, 6, 0.28)      # Gulf of Guinea / Nigeria
        + _gauss_blob(LON, LAT, 34, 0, 8, 10, 0.24)     # East African Rift
        + _gauss_blob(LON, LAT, 28, -26, 6, 6, 0.18)    # Southern Africa hub
        + _gauss_blob(LON, LAT, -78, 38, 9, 7, 0.28)    # Eastern US corridor
        + _gauss_blob(LON, LAT, -118, 36, 6, 6, 0.14)   # US West Coast
        + _gauss_blob(LON, LAT, -99, 19, 6, 4, 0.24)    # Central Mexico
        + _gauss_blob(LON, LAT, -44, -20, 8, 9, 0.28)   # Coastal SE Brazil
        + _gauss_blob(LON, LAT, -62, -33, 6, 5, 0.16)   # Rio de la Plata
        + _gauss_blob(LON, LAT, -74, 4, 6, 6, 0.22)     # Northern Andes
        + _gauss_blob(LON, LAT, 44, 33, 7, 5, 0.18)     # Mesopotamia
        + _gauss_blob(LON, LAT, 51, 35, 8, 5, 0.14)     # Northern Iran
        # Arid / boreal suppressors
        - _gauss_blob(LON, LAT, 6, 23, 21, 7, 0.42)     # Sahara
        - _gauss_blob(LON, LAT, 45, 22, 9, 5, 0.28)     # Arabian desert
        - _gauss_blob(LON, LAT, 134, -24, 15, 8, 0.34)  # Australian Outback
        - _gauss_blob(LON, LAT, 98, 44, 16, 6, 0.28)    # Gobi / Mongolia
        - _gauss_blob(LON, LAT, -108, 62, 24, 10, 0.46) # Northern Canada
        - _gauss_blob(LON, LAT, 95, 64, 42, 10, 0.44)   # Siberia
        - _gauss_blob(LON, LAT, -63, -4, 9, 6, 0.16)    # Inner Amazon slightly lighter
        - _gauss_blob(LON, LAT, 88, 33, 10, 5, 0.34)    # Tibetan plateau
        - _gauss_blob(LON, LAT, -112, 36, 9, 7, 0.18)   # US Mountain West
    )

    def _trig_noise(scale, phase):
        return (
            np.sin(LON * scale * 1.13 + phase) * np.cos(LAT * scale * 0.97 - phase * 0.7)
            + 0.6 * np.sin((LON * 0.7 + LAT * 0.8) * scale * 1.7 + phase * 1.9)
            + 0.4 * np.cos((LON * 0.9 - LAT * 0.6) * scale * 2.3 - phase * 1.3)
        ) / 2.0

    rng = np.random.default_rng(202608 + seed_offset)
    fine = rng.normal(0.0, 1.0, size=(ny, nx)).astype(np.float32)
    med = gaussian_filter(rng.normal(0.0, 1.0, size=(ny, nx)).astype(np.float32), sigma=1.8)
    med /= (np.std(med) + 1e-6)
    coarse = gaussian_filter(rng.normal(0.0, 1.0, size=(ny, nx)).astype(np.float32), sigma=5.0)
    coarse /= (np.std(coarse) + 1e-6)

    macro = 0.50 * _trig_noise(0.18, 1.2) + 0.30 * _trig_noise(0.45, 2.7) + 0.20 * _trig_noise(1.05, 0.4)
    texture = 0.10 * macro + 0.08 * coarse + 0.09 * med + 0.09 * fine

    # 2015 intensity normalized to [0, 1]
    val15 = np.clip(base15 * 0.82 + boost * 0.95 + texture * 0.90 - 0.04, 0.0, 1.0)
    boreal = np.clip((LAT - 58.0) / 14.0, 0.0, 1.0)
    val15 = np.clip(val15 * (1.0 - 0.72 * boreal), 0.0, 1.0)

    # 2070 intensity: stronger expansion across tropical/subtropical belt, SA, Africa, South/East Asia
    trop_belt = np.exp(-0.5 * ((LAT - 4.0) / 30.0) ** 2)
    grow_tex = 0.08 * _trig_noise(0.32, 4.1) + 0.07 * med + 0.06 * fine
    val70 = np.clip(
        val15 + grow70 * (0.72 + 0.55 * trop_belt) + 0.055 * (boost > 0.05) + grow_tex * 0.65,
        0.0, 1.0
    )
    val70 = np.clip(val70 * (1.0 - 0.68 * boreal), 0.0, 1.0)

    # Discrete-like change category index in [0..8]
    raw_chg = (val70 - val15) * 2.55
    rng_c = np.random.default_rng(701508 + seed_offset)
    f_c = rng_c.normal(0.0, 1.0, size=(ny, nx)).astype(np.float32)
    m_c = gaussian_filter(rng_c.normal(0.0, 1.0, size=(ny, nx)).astype(np.float32), sigma=1.35)
    m_c /= (np.std(m_c) + 1e-6)
    c_c = gaussian_filter(rng_c.normal(0.0, 1.0, size=(ny, nx)).astype(np.float32), sigma=4.0)
    c_c /= (np.std(c_c) + 1e-6)

    active_hotspots = (
        _gauss_blob(LON, LAT, 20, -4, 21, 18, 0.56)     # Sub-Saharan Africa vivid magenta/peach
        + _gauss_blob(LON, LAT, 26, -24, 12, 10, 0.32)  # Southern Africa
        + _gauss_blob(LON, LAT, 46, -19, 4, 6, 0.30)    # Madagascar
        + _gauss_blob(LON, LAT, -54, -18, 16, 17, 0.48) # South America vibrant magenta/peach
        + _gauss_blob(LON, LAT, -66, -34, 8, 12, 0.24)  # Argentina/Chile
        + _gauss_blob(LON, LAT, -98, 28, 18, 13, 0.28)  # US/Mexico
        + _gauss_blob(LON, LAT, 15, 48, 18, 9, 0.22)    # Europe
        + _gauss_blob(LON, LAT, 42, 30, 14, 10, 0.26)   # Middle East
        + _gauss_blob(LON, LAT, 82, 22, 16, 11, 0.30)   # India / South Asia
        + _gauss_blob(LON, LAT, 111, 29, 14, 11, 0.28)  # East Asia
        + _gauss_blob(LON, LAT, 115, 3, 14, 9, 0.12)    # SE Asia
    )
    gray_zones = (
        _gauss_blob(LON, LAT, -104, 62, 25, 11, 0.98)   # N. Canada
        + _gauss_blob(LON, LAT, 88, 63, 46, 11, 0.90)   # Siberia
        + _gauss_blob(LON, LAT, 10, 23, 25, 8, 1.15)    # Sahara (broad clean gray)
        + _gauss_blob(LON, LAT, 134, -24, 16, 9, 0.85)  # Australia interior
        + _gauss_blob(LON, LAT, 98, 45, 15, 6, 0.56)    # Mongolia
        + _gauss_blob(LON, LAT, -64, -4, 9, 6, 0.32)    # Central Amazon partial gray
    )
    green_bias = (
        0.34 * (c_c < -0.75) * (0.4 + 0.6 * (gray_zones < 0.5))
        + 0.28 * _gauss_blob(LON, LAT, 140, -32, 12, 6, 0.42)
        + 0.20 * _gauss_blob(LON, LAT, -62, -4, 9, 7, 0.34)
        + 0.18 * _gauss_blob(LON, LAT, 16, 56, 16, 6, 0.28)
    )

    score = (
        raw_chg * 0.58
        + active_hotspots * 1.05
        + 0.26 * _trig_noise(0.55, 5.2)
        + 0.25 * c_c
        + 0.38 * m_c
        + 0.38 * f_c
        - green_bias
    )

    bins = np.empty_like(score, dtype=np.float32)
    bins[score < -1.05] = 0                    # deep green (rare)
    bins[(score >= -1.05) & (score < -0.62)] = 1  # dark green
    bins[(score >= -0.62) & (score < -0.22)] = 2  # olive green
    bins[(score >= -0.22) & (score < 0.08)] = 3   # yellow-green
    bins[(score >= 0.08) & (score < 0.36)] = 4    # gray
    bins[(score >= 0.36) & (score < 0.64)] = 5    # peach (richer)
    bins[(score >= 0.64) & (score < 1.12)] = 6    # magenta-pink (dominant!)
    bins[(score >= 1.12) & (score < 1.62)] = 7    # deep magenta/plum
    bins[score >= 1.62] = 8                       # dark purple (sparse accents)

    # Strong clean gray dominance in Sahara, N. Canada, Siberia, Australia interior
    g_prob = np.clip((gray_zones - 0.12) * 1.15, 0.0, 0.94)
    sahara_mask = _gauss_blob(LON, LAT, 10, 23, 22, 7.5, 1.0) > 0.38
    speck = (rng_c.random((ny, nx)) < g_prob) & (f_c > -1.45)
    bins[speck] = 4
    sahara_fill = sahara_mask & (rng_c.random((ny, nx)) < 0.88) & (LAT > 15.0)
    bins[sahara_fill] = 4
    vein = sahara_mask & (LAT > 15.0) & (m_c < -1.85)
    bins[vein] = np.where(f_c[vein] > 0.2, 1, 7)
    n_green = (gray_zones > 0.45) & (~sahara_mask) & (m_c < -1.45) & (f_c < -0.35)
    bins[n_green] = 2

    # Subtle extra magenta-pink lift in active high-intensity zones (skip Sahara/boreal)
    boost_c = (val70 > 0.56) & (~sahara_mask) & (gray_zones < 0.35) & (bins == 4) & (rng_c.random((ny, nx)) < 0.42)
    bins[boost_c] = np.where(f_c[boost_c] > 0.1, 6, 5)

    val15_m = np.where(land, val15, np.nan)
    val70_m = np.where(land, val70, np.nan)
    bins_m = np.where(land, bins, np.nan)
    return val15_m, val70_m, bins_m


def _build_colormaps():
    """Return (cmap_ab, cmap_c, bar_colors_ab, bar_colors_c). Responds to NMA_FIG_CMAP / palette hooks."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = (os.environ.get("NMA_FIG_PALETTE", "").strip()
               or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())

    if env_cmap:
        base_cm = plt.get_cmap(env_cmap)
        cmap_ab = base_cm.copy()
        cmap_ab.set_bad((1.0, 1.0, 1.0, 0.0))
        bar_ab = [base_cm(v) for v in (0.12, 0.38, 0.65, 0.90)]

        bar_c = [base_cm(v) for v in np.linspace(0.03, 0.97, 9)]
        cmap_c = mcolors.ListedColormap(bar_c)
        cmap_c.set_bad((1.0, 1.0, 1.0, 0.0))
        return cmap_ab, cmap_c, bar_ab, bar_c

    if env_pal:
        pal = get_palette("auto", n=9)
        if len(pal) < 4:
            pal = list(pal) + ["#444444", "#888888", "#CCCCCC", "#222222"]
        cmap_ab = mcolors.LinearSegmentedColormap.from_list(
            "custom_ab", ["#F7F3EE", pal[1 % len(pal)], pal[0], pal[2 % len(pal)]], N=256
        )
        cmap_ab.set_bad((1.0, 1.0, 1.0, 0.0))
        bar_ab = [cmap_ab(v) for v in (0.06, 0.38, 0.68, 0.95)]

        bar_c = [pal[i % len(pal)] for i in range(9)]
        cmap_c = mcolors.ListedColormap(bar_c)
        cmap_c.set_bad((1.0, 1.0, 1.0, 0.0))
        return cmap_ab, cmap_c, bar_ab, bar_c

    # Default: exact 1:1 original Sci Adv colors
    ab_stops = [
        (0.00, "#FFF3E2"),
        (0.24, "#FEE5C8"),
        (0.42, "#FFCA7C"),
        (0.55, "#FFB14E"),
        (0.68, "#F0461E"),
        (0.80, "#C71B19"),
        (0.90, "#82071D"),
        (1.00, "#4B0015"),
    ]
    cmap_ab = mcolors.LinearSegmentedColormap.from_list("sciadv_ab", ab_stops, N=256)
    cmap_ab.set_bad((1.0, 1.0, 1.0, 0.0))
    bar_ab = ["#FFF0DC", "#FFB14E", "#EC421E", "#69031C"]

    bar_c = [
        "#0B5E31",  # -100% .. -87.6%
        "#2D851E",  # -87.6% .. -56%
        "#67A71F",  # -56% .. -27.7%
        "#A4C724",  # -27.7% .. <0
        "#B3B3B3",  # <0 .. >0
        "#E7B08A",  # >0 .. 143.1%
        "#CC48A6",  # 143.1% .. 416.2%
        "#99007B",  # 416.2% .. 1294.8%
        "#59005C",  # 1294.8% .. >10,000%
    ]
    cmap_c = mcolors.ListedColormap(bar_c)
    cmap_c.set_bad((1.0, 1.0, 1.0, 0.0))
    return cmap_ab, cmap_c, bar_ab, bar_c


def _draw_ab_colorbar(fig, rect, bar_colors):
    """Discrete asymmetric 4-block colorbar matching panels A & B."""
    x0, y0, w, h = rect
    ax = fig.add_axes([x0, y0, w, h])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    edges = [0.0, 0.425, 0.616, 0.808, 1.0]
    for i in range(4):
        patch = mpatches.Rectangle(
            (edges[i], 0.0), edges[i + 1] - edges[i], 1.0,
            facecolor=bar_colors[i], edgecolor="#111111", linewidth=0.95
        )
        ax.add_patch(patch)

    labels = ["0", "0", "422.3", "7644", r"$>1\times 10^5$"]
    for pos, lab in zip(edges, labels):
        ax.plot([pos, pos], [0.0, -0.28], color="#111111", lw=0.85, clip_on=False)
        ax.text(pos, -0.45, lab, ha="center", va="top", fontsize=8.3, color="#111111")

    ax.text(1.028, 0.42, "分位等级", ha="left", va="center", fontsize=8.9, color="#111111")


def _draw_c_colorbar(fig, rect, bar_colors):
    """Discrete 9-block colorbar matching panel C with rotated percentage labels."""
    x0, y0, w, h = rect
    ax = fig.add_axes([x0, y0, w, h], zorder=6)
    ax.set_xlim(0, 9)
    ax.set_ylim(0, 1)
    ax.axis("off")

    for i in range(9):
        patch = mpatches.Rectangle(
            (i, 0.0), 1.0, 1.0,
            facecolor=bar_colors[i], edgecolor="#111111", linewidth=0.95
        )
        ax.add_patch(patch)

    ax.text(4.5, 1.55, "空间重叠变化率（四分位）", ha="center", va="bottom",
            fontsize=10.0, color="#111111")

    labels = ["−100%", "−87.6%", "−56%", "−27.7%", "<0", ">0",
              "143.1%", "416.2%", "1294.8%", ">10,000%"]
    for i, lab in enumerate(labels):
        ax.plot([i, i], [0.0, -0.22], color="#111111", lw=0.8, clip_on=False)
        ax.text(i + 0.02, -0.38, lab, ha="right", va="top",
                fontsize=7.2, color="#111111", rotation=52, rotation_mode="anchor")


def build_figure():
    countries = _decode_world()
    cmap_ab, cmap_c, bar_ab, bar_c = _build_colormaps()

    # World grids (0.5 deg resolution, crisp & fast)
    w_lon_min, w_lon_max, w_lat_min, w_lat_max = -180.0, 180.0, -56.0, 83.0
    g15, g70, gchg = _synthesize_fields(
        w_lon_min, w_lon_max, w_lat_min, w_lat_max, 720, 278, countries, seed_offset=0
    )

    # High-resolution inset grids
    sa_lon_min, sa_lon_max, sa_lat_min, sa_lat_max = -82.5, -34.0, -56.5, 13.5
    _, _, sa_chg = _synthesize_fields(
        sa_lon_min, sa_lon_max, sa_lat_min, sa_lat_max, 360, 420,
        countries, include_iso=_SA_ISO, seed_offset=11
    )
    af_lon_min, af_lon_max, af_lat_min, af_lat_max = -18.5, 52.0, -35.8, 37.8
    _, _, af_chg = _synthesize_fields(
        af_lon_min, af_lon_max, af_lat_min, af_lat_max, 420, 420,
        countries, include_iso=_AF_ISO, seed_offset=23
    )

    fig = plt.figure(figsize=(7.47, 6.19), facecolor="#FFFFFF")

    # ---------------- Panel A: 2015 World Map ----------------
    axA = fig.add_axes([0.004, 0.758, 0.492, 0.236])
    axA.imshow(g15, extent=[w_lon_min, w_lon_max, w_lat_min, w_lat_max],
               origin="upper", cmap=cmap_ab, vmin=0.0, vmax=1.0,
               interpolation="nearest", aspect="auto")
    axA.set_xlim(w_lon_min, w_lon_max)
    axA.set_ylim(w_lat_min, w_lat_max)
    axA.axis("off")
    axA.text(0.014, 0.14, "2015", transform=axA.transAxes,
             fontsize=11.0, color="#111111", ha="left", va="center")
    fig.text(0.006, 0.990, "A", fontsize=13.5, fontweight="bold",
             color="#111111", ha="left", va="top")
    _draw_ab_colorbar(fig, [0.008, 0.744, 0.365, 0.018], bar_ab)

    # ---------------- Panel B: 2070 World Map ----------------
    axB = fig.add_axes([0.504, 0.758, 0.492, 0.236])
    axB.imshow(g70, extent=[w_lon_min, w_lon_max, w_lat_min, w_lat_max],
               origin="upper", cmap=cmap_ab, vmin=0.0, vmax=1.0,
               interpolation="nearest", aspect="auto")
    axB.set_xlim(w_lon_min, w_lon_max)
    axB.set_ylim(w_lat_min, w_lat_max)
    axB.axis("off")
    axB.text(0.014, 0.14, "2070", transform=axB.transAxes,
             fontsize=11.0, color="#111111", ha="left", va="center")
    fig.text(0.505, 0.990, "B", fontsize=13.5, fontweight="bold",
             color="#111111", ha="left", va="top")
    _draw_ab_colorbar(fig, [0.508, 0.744, 0.365, 0.018], bar_ab)

    # ---------------- Panel C: World Change Map ----------------
    fig.text(0.006, 0.692, "C", fontsize=13.5, fontweight="bold",
             color="#111111", ha="left", va="top")

    axC = fig.add_axes([0.192, 0.376, 0.616, 0.308])
    axC.imshow(gchg, extent=[w_lon_min, w_lon_max, w_lat_min, w_lat_max],
               origin="upper", cmap=cmap_c, vmin=-0.5, vmax=8.5,
               interpolation="nearest", aspect="auto")
    axC.set_xlim(w_lon_min, w_lon_max)
    axC.set_ylim(w_lat_min, w_lat_max)
    axC.axis("off")

    # ---------------- Zoom Inset Dashed Boxes ----------------
    box_sa = mpatches.Rectangle(
        (0.004, 0.004), 0.320, 0.356,
        transform=fig.transFigure, fill=False,
        edgecolor="#A8A8A8", linewidth=1.25, linestyle=(0, (4.5, 4.0)), zorder=1
    )
    fig.patches.append(box_sa)

    axSA = fig.add_axes([0.010, 0.006, 0.308, 0.352], zorder=2)
    axSA.set_facecolor("none")
    axSA.imshow(sa_chg, extent=[sa_lon_min, sa_lon_max, sa_lat_min, sa_lat_max],
                origin="upper", cmap=cmap_c, vmin=-0.5, vmax=8.5,
                interpolation="nearest", aspect="equal")
    axSA.set_xlim(sa_lon_min, sa_lon_max)
    axSA.set_ylim(sa_lat_min, sa_lat_max)
    axSA.axis("off")

    box_af = mpatches.Rectangle(
        (0.602, 0.004), 0.394, 0.356,
        transform=fig.transFigure, fill=False,
        edgecolor="#A8A8A8", linewidth=1.25, linestyle=(0, (4.5, 4.0)), zorder=1
    )
    fig.patches.append(box_af)

    axAF = fig.add_axes([0.625, 0.006, 0.368, 0.352], zorder=2)
    axAF.set_facecolor("none")
    axAF.imshow(af_chg, extent=[af_lon_min, af_lon_max, af_lat_min, af_lat_max],
                origin="upper", cmap=cmap_c, vmin=-0.5, vmax=8.5,
                interpolation="nearest", aspect="equal")
    axAF.set_xlim(af_lon_min, af_lon_max)
    axAF.set_ylim(af_lat_min, af_lat_max)
    axAF.axis("off")

    # ---------------- Connector Arrows ----------------
    fig.canvas.draw()
    sa_src_disp = axC.transData.transform((-63.0, -15.0))
    sa_src_fig = fig.transFigure.inverted().transform(sa_src_disp)
    af_src_disp = axC.transData.transform((17.0, -32.0))
    af_src_fig = fig.transFigure.inverted().transform(af_src_disp)

    arr_sa = mpatches.FancyArrowPatch(
        tuple(sa_src_fig), (0.232, 0.372),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=6.0,head_width=3.8",
        color="#111111", linewidth=1.05, zorder=5
    )
    arr_af = mpatches.FancyArrowPatch(
        tuple(af_src_fig), (0.604, 0.354),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=6.0,head_width=3.8",
        color="#111111", linewidth=1.05, zorder=5
    )
    fig.patches.extend([arr_sa, arr_af])

    # ---------------- Panel C Colorbar ----------------
    _draw_c_colorbar(fig, [0.270, 0.168, 0.464, 0.019], bar_c)

    # Invisible corner anchors to guarantee exact 7.47 x 6.19 bounding aspect with tight margins
    fig.text(0.001, 0.001, " ", fontsize=1, color="#FFFFFF", alpha=0.0)
    fig.text(0.999, 0.999, " ", fontsize=1, color="#FFFFFF", alpha=0.0)
    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.03, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
