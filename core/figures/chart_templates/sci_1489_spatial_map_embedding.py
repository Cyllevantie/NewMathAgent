"""Reusable offline Natural Earth 110m world polygons (176 ISO-3 countries, 0.2 deg quantized, ~18 KB).
NOTE: Final replicated templates MUST remain 100% standalone (copy/inline _WORLD_B85 + decoder into the template .py, do NOT import from _lib at runtime).
"""
from __future__ import annotations
import base64, json, zlib
import numpy as np
from scipy.interpolate import CubicSpline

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
_ROB_X = np.array([1.0000,0.9986,0.9954,0.9900,0.9822,0.9730,0.9600,0.9427,0.9216,0.8962,0.8679,0.8350,0.7986,0.7597,0.7186,0.6732,0.6213,0.5722,0.5322])
_ROB_Y = np.array([0.0000,0.0620,0.1240,0.1860,0.2480,0.3100,0.3720,0.4340,0.4958,0.5571,0.6176,0.6769,0.7346,0.7903,0.8435,0.8936,0.9394,0.9761,1.0000])
_CS_X = CubicSpline(_ROB_LATS, _ROB_X, bc_type="natural")
_CS_Y = CubicSpline(_ROB_LATS, _ROB_Y, bc_type="natural")

def project_robinson(lons: np.ndarray, lats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    al = np.clip(np.abs(lats), 0.0, 90.0)
    return 0.8487 * _CS_X(al) * np.deg2rad(lons), 1.3523 * _CS_Y(al) * np.sign(lats)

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


# Estimated reference coordinates (PC units x 100000 or degrees x 10), grouped by display color.
REFERENCE = {
    "#f0b4b4": [(1637, 2479), (1481, 1825), (1855, 1721), (1948, 1555), (1761, 1223), (1761, 984), (1761, 974), (1927, -2389)],
    "#e6bef0": [(-2381, 2448)],
    "#aad2e6": [(-2661, 2396), (-3097, 1452), (-3491, 1078), (-2900, 912), (-1353, 808), (-1343, 808), (-3356, 434), (-3273, 102)],
    "#dc7878": [(1938, 2334)],
    "#e696a0": [(1907, 2282)],
    "#d2b4f0": [(-1125, 2251), (-1114, 2251), (-2952, 1431), (-2526, 829), (-1685, -1268), (-1260, -1839)],
    "#dcbef0": [(-1301, 1888), (-2692, 1535)],
    "#aae6e6": [(-3647, 1825)],
    "#fadcdc": [(1958, 1680), (1927, 1618), (526, -3033)],
    "#dcc8f0": [(-2474, 1670)],
    "#b4bef0": [(-2194, 1638), (-2183, 1638), (-2536, 1493), (-2204, 476), (-3138, -978), (-2183, -1029)],
    "#beb4f0": [(-3491, 1628), (-2619, 1285), (-3678, 1171), (-1893, 455), (-1758, 92), (-1644, -552), (-574, -593), (-1945, -687), (-1830, -1050), (-1727, -1196), (-1913, -2047), (152, -2659)],
    "#c8f0f0": [(-3035, 1576)],
    "#e6b4e6": [(-2349, 1545), (-606, 1535), (-284, 1192), (-709, 486), (-346, -510), (-35, -1175), (-118, -1964)],
    "#f0b4dc": [(744, 1535), (-1478, 1161), (-450, -1507), (1377, -2223), (339, -2732)],
    "#f0e6c8": [(-3273, 1493), (-2567, 1057), (-2412, 891), (-3170, 279), (-2349, -2), (-2329, -292), (-3803, -324), (-3055, -479), (-3149, -863), (-3024, -863), (-3294, -1196), (-3035, -1559)],
    "#8cc8e6": [(-3190, 1337)],
    "#96d2dc": [(-3460, 1265), (-3471, 1202)],
    "#c8d2c8": [(-2848, 1265)],
    "#78bedc": [(-3253, 1254)],
    "#96b4e6": [(-3066, 1254), (-3014, 1234), (-2329, -1341)],
    "#faf0e6": [(-2900, 1244), (-2007, 154), (-2349, -64), (-2360, -126), (-3107, -448), (-2194, -635), (-2028, -780), (-3045, -926)],
    "#96c8e6": [(-3304, 1234)],
    "#aad2dc": [(-2796, 1223), (-2661, 922)],
    "#dcdcf0": [(-2952, 1213), (-2536, -1476), (-1779, -1746)],
    "#c8dce6": [(-3356, 1202)],
    "#dcdcfa": [(-2910, 1182), (-2235, -324), (-917, -1860)],
    "#bed2d2": [(-3398, 1151)],
    "#f0e6be": [(-3045, 1140), (-2401, 559), (-2422, 289), (-2038, 216), (-2308, 206), (-1934, -178), (-3087, -573), (-3356, -1019)],
    "#d2aabe": [(-2308, 1119), (-1561, 133), (-408, -2192)],
    "#9696dc": [(-2889, 1109)],
    "#8caad2": [(-3377, 1099)],
    "#dcdcc8": [(-3221, 1099), (-2526, -884)],
    "#8c96d2": [(-3336, 1057)],
    "#aadcd2": [(-3035, 1047)],
    "#82b4d2": [(-3388, 1026)],
    "#aab4aa": [(-2972, 1005)],
    "#f0e6e6": [(-3232, 995), (-2567, 766), (-2453, 631), (-720, -1424)],
    "#96aac8": [(-3128, 984)],
    "#6e96c8": [(-3408, 933)],
    "#f0dcbe": [(-3014, 933), (-3211, -2)],
    "#c8b4f0": [(-3522, 922), (-2370, -1081)],
    "#a0e6e6": [(-3273, 922)],
    "#6ea0be": [(-3128, 922)],
    "#c8dcdc": [(-2723, 912), (-2993, 777), (-3201, 725)],
    "#8cbedc": [(-3460, 901)],
    "#d2e6f0": [(-2962, 881)],
    "#b4d2f0": [(-3014, 870)],
    "#96b4c8": [(-3087, 860)],
    "#a0bee6": [(-3803, 849)],
    "#64bedc": [(-3190, 839)],
    "#a0c8e6": [(-3751, 818)],
    "#a0b4c8": [(-3107, 818)],
    "#a0c8c8": [(-3211, 777)],
    "#b4dcdc": [(-3439, 704)],
    "#6e78d2": [(-3128, 704)],
    "#dcbec8": [(-2848, 704)],
    "#c896b4": [(-2910, 694), (-844, -1465), (-1031, -1891)],
    "#bedcdc": [(-2744, 683)],
    "#dcf0e6": [(-2682, 673)],
    "#b4d2c8": [(-3003, 621)],
    "#82a096": [(-2785, 621)],
    "#e6dcbe": [(-2651, 611), (-3180, -770), (-2484, -811)],
    "#78d2d2": [(-3356, 600)],
    "#c8b4a0": [(-2848, 600)],
    "#beb4a0": [(-2578, 590)],
    "#1e0000": [(-2111, 580), (-1934, -458), (-1000, -1268), (-14, -2348), (-128, -2431)],
    "#bec8c8": [(-3024, 569)],
    "#96beaa": [(-2754, 569)],
    "#d2d2b4": [(-2692, 559)],
    "#d2f0f0": [(-3304, 548)],
    "#140000": [(-2100, 528), (-1924, -407), (-14, -2296), (557, -2379)],
    "#dcd2be": [(-3014, 507)],
    "#b4dce6": [(-3377, 497)],
    "#c8a0c8": [(-2640, 486)],
    "#d2aaaa": [(-3066, 476)],
    "#f0e6dc": [(-2952, 476), (-3668, 455), (-3626, 112)],
    "#dcb4b4": [(-2578, 476)],
    "#d2beb4": [(-2775, 465)],
    "#d2c8a0": [(-2516, 445), (-2474, 112)],
    "#a08cdc": [(-2370, 434), (-2401, 393)],
    "#e6dcc8": [(-2640, 413), (-2619, 289)],
    "#a08cc8": [(-3014, 382), (-1706, -1756), (-1363, -2161)],
    "#c8a0b4": [(-2931, 372)],
    "#e6d2be": [(-2640, 372)],
    "#dcc896": [(-2526, 362)],
    "#aab4be": [(-3273, 310), (-221, -863), (-211, -863), (-1965, -1310), (-855, -1964), (-491, -2088), (-1394, -2244), (-1052, -2306), (-720, -2369), (-1550, -2670), (-1696, -2991), (-1073, -3002), (-1291, -3147), (-1394, -3168), (-990, -3168), (-1208, -3386)],
    "#dcc8c8": [(-2962, 299)],
    "#e6c8b4": [(-2972, 247)],
    "#d2be82": [(-2702, 247), (-2796, -479), (-3003, -645)],
    "#e6d2aa": [(-2516, 247), (-2557, -22), (-2920, -116)],
    "#f0e6d2": [(-3138, 206), (-3201, -386)],
    "#d2aae6": [(-1903, 206), (-429, -469), (-761, -542), (-865, -1704)],
    "#d2beaa": [(-2837, 196)],
    "#dcc8a0": [(-2702, 175), (-2495, 164), (-3118, 102)],
    "#c8b482": [(-2599, 164), (-2412, -365), (-2547, -552)],
    "#c8c8b4": [(-2433, 164)],
    "#dcc8be": [(-3097, 144)],
    "#d2c8aa": [(-2215, 144), (-2225, -1528)],
    "#b4bedc": [(-3201, 102)],
    "#dcd2aa": [(-2464, 50), (-2256, -531)],
    "#b4c8e6": [(-1664, 29)],
    "#e6dcb4": [(-2599, 19), (-2215, -583), (-2516, -1144)],
    "#dcc878": [(-2837, 9)],
    "#bebeb4": [(-2256, -2)],
    "#dcbe78": [(-2900, -12), (-2651, -106), (-2879, -178), (-2640, -375)],
    "#f0dcc8": [(-2952, -64)],
    "#e6d2a0": [(-2567, -74), (-2848, -728), (-2775, -884)],
    "#e6d296": [(-2474, -116), (-2412, -469), (-2702, -863), (-2692, -967), (-2765, -978)],
    "#f0e6b4": [(-3522, -126), (-2619, -1652)],
    "#beb496": [(-2235, -126)],
    "#dcc88c": [(-3107, -147), (-2412, -427), (-2765, -936)],
    "#c8c882": [(-2536, -147)],
    "#460000": [(-1550, -147)],
    "#a0c882": [(-3024, -168)],
    "#f0dcb4": [(-3190, -189), (-2547, -676), (-2827, -791)],
    "#e6c88c": [(-3128, -189), (-2266, -199), (-3035, -324)],
    "#b4be64": [(-2547, -199)],
    "#c8c8be": [(-2433, -230)],
    "#c8be96": [(-2941, -240)],
    "#c8c8d2": [(-2007, -251), (-1529, -313), (-1810, -386), (-1976, -583), (-2215, -1320), (-1716, -1362), (-2017, -1476), (-2277, -2472)],
    "#dcd2b4": [(-3024, -261)],
    "#aab4b4": [(-429, -272), (-1602, -1434), (-1114, -2649)],
    "#dcbe6e": [(-2671, -282)],
    "#d2b46e": [(-2713, -303)],
    "#d2be78": [(-2931, -324)],
    "#b4aa78": [(-2464, -324)],
    "#a0b450": [(-2526, -365)],
    "#faf0f0": [(-3138, -396)],
    "#aa8c8c": [(-2734, -396)],
    "#788cdc": [(-2308, -427)],
    "#c8a0d2": [(-2183, -458)],
    "#c8be8c": [(-2723, -469)],
    "#dcc882": [(-2464, -469), (-2754, -687)],
    "#b4bed2": [(-2298, -479)],
    "#d296aa": [(-2609, -490)],
    "#c8a082": [(-2671, -531)],
    "#e6b4b4": [(1377, -531), (-336, -1808), (-55, -2161), (412, -2503), (443, -2877), (329, -3292)],
    "#b4c8f0": [(-1799, -552), (-1758, -635), (-2028, -1227), (-3066, -1320), (-1872, -1486)],
    "#aa8c96": [(-2848, -573)],
    "#bea078": [(-2495, -573)],
    "#8c6ec8": [(-2349, -573)],
    "#d2be6e": [(-2723, -583)],
    "#a06eb4": [(-2422, -583)],
    "#c8a08c": [(-2474, -625)],
    "#b4aadc": [(-1872, -625), (-1187, -2047), (-1571, -2939)],
    "#e6dcaa": [(-2599, -635)],
    "#ff0000": [(-1415, -635), (-1457, -676)],
    "#dcbe64": [(-2702, -645)],
    "#826eaa": [(-2318, -656)],
    "#bec8d2": [(-3834, -687), (-3824, -687), (-2443, -1413), (-1872, -1953)],
    "#8c82aa": [(-2080, -708)],
    "#dcdcbe": [(-1768, -708), (-2931, -2317)],
    "#7878aa": [(-2215, -739)],
    "#aaa082": [(-2640, -749)],
    "#f0f0dc": [(-2453, -749), (-2121, -863), (-2484, -874)],
    "#c8aae6": [(-1218, -749), (-1280, -1465)],
    "#a096dc": [(-1872, -780)],
    "#aa78dc": [(-1509, -791)],
    "#beb48c": [(-2599, -811), (-2588, -884)],
    "#a0aadc": [(-1913, -822), (-958, -1600)],
    "#a0b478": [(-2412, -832)],
    "#a0a0e6": [(-1457, -853)],
    "#968cd2": [(-2235, -905)],
    "#b4aabe": [(-772, -905), (-772, -915)],
    "#a096a0": [(-2080, -946), (-1363, -2794)],
    "#aaa0dc": [(-2422, -957)],
    "#a0968c": [(-2516, -998)],
    "#dcaab4": [(-471, -998), (-159, -998), (-149, -998), (-377, -1279), (-221, -1891), (-595, -2016)],
    "#b4aa82": [(-2578, -1009)],
    "#8c8caa": [(-2453, -1009)],
    "#b4a0c8": [(-2059, -1019)],
    "#b496e6": [(-1934, -1050), (-772, -1725)],
    "#beb482": [(-2609, -1061), (-2619, -1102)],
    "#aa96d2": [(-1218, -1071)],
    "#bea0dc": [(-2329, -1081)],
    "#b496be": [(-2277, -1102), (-149, -2721)],
    "#a078b4": [(-2111, -1133)],
    "#d2be8c": [(-2661, -1144)],
    "#96a0b4": [(-1976, -1154)],
    "#d2b4be": [(-2495, -1196)],
    "#dcdcb4": [(-2734, -1206)],
    "#8c8cbe": [(-2422, -1206)],
    "#82a08c": [(-2370, -1206)],
    "#646ec8": [(-2287, -1216)],
    "#8282dc": [(-1965, -1216)],
    "#c896be": [(-294, -1227)],
    "#96a0a0": [(-2163, -1237), (-1197, -2223), (-1135, -2244), (-1176, -2742)],
    "#8c78b4": [(-1176, -1237)],
    "#bee6aa": [(1408, -1247), (-2516, -1746), (-2734, -1922), (-2287, -2202), (-2360, -2503), (-2557, -2524), (-2619, -2659), (1221, -2804), (-3304, -3022), (-834, -3178), (-3045, -3282), (-2142, -3303)],
    "#a08cbe": [(-1156, -1279)],
    "#be82b4": [(-294, -1289)],
    "#be8282": [(-772, -1330), (-813, -1351)],
    "#beb4c8": [(-1145, -1341)],
    "#a082dc": [(-1394, -1351)],
    "#9682dc": [(-2121, -1382), (-1467, -1382)],
    "#a096c8": [(-1083, -1393)],
    "#f0d2dc": [(-668, -1393), (-958, -1912)],
    "#a096e6": [(-1519, -1403)],
    "#8c6ed2": [(-1415, -1403)],
    "#a0a0be": [(-1145, -1413)],
    "#8278be": [(-1664, -1424)],
    "#96aaaa": [(-1561, -1434)],
    "#9682c8": [(-2318, -1445)],
    "#dcaabe": [(-668, -1445), (-107, -1538), (-367, -1652), (-97, -1849), (-336, -2587), (-419, -3095)],
    "#dcd296": [(-2651, -1455)],
    "#aa96dc": [(-1125, -1465)],
    "#beb4dc": [(-1384, -1476)],
    "#b4b4c8": [(-2401, -1497)],
    "#a08cb4": [(-2111, -1507)],
    "#9678a0": [(-1488, -1507)],
    "#b48cb4": [(-803, -1507)],
    "#a0aae6": [(-1612, -1528)],
    "#a0a0c8": [(-1561, -1528)],
    "#f0dcf0": [(-408, -1538)],
    "#8c8cdc": [(-2526, -1548)],
    "#b4a0dc": [(-2069, -1548)],
    "#6e82dc": [(-2453, -1559)],
    "#dcd2a0": [(-2298, -1559)],
    "#aa96e6": [(-1623, -1580)],
    "#a0a0d2": [(-1021, -1590), (-896, -1621)],
    "#7896be": [(-2443, -1621)],
    "#dcd2f0": [(-1509, -1631), (-1145, -1829), (-1311, -1933), (-1509, -2950)],
    "#b4aac8": [(-1394, -1631)],
    "#beaadc": [(-1322, -1663)],
    "#96828c": [(-1052, -1663)],
    "#a0c896": [(-2505, -1673), (1543, -3386)],
    "#b4b4be": [(-2266, -1673)],
    "#beaab4": [(-637, -1673), (-990, -2130), (-979, -2503)],
    "#bec8a0": [(-2453, -1694)],
    "#785a8c": [(-1031, -1725)],
    "#786ea0": [(-2017, -1746)],
    "#9682be": [(-1882, -1777)],
    "#a078a0": [(-751, -1818)],
    "#c882aa": [(-595, -1818)],
    "#aa82b4": [(-1042, -1829)],
    "#dcb4aa": [(640, -1839), (651, -2306)],
    "#e6d2f0": [(-657, -1860)],
    "#dcb4be": [(-170, -1860)],
    "#aa82be": [(-1083, -1870)],
    "#78966e": [(-2329, -1881)],
    "#f0b4c8": [(765, -1933)],
    "#8cb478": [(-2173, -1943)],
    "#826ec8": [(-1644, -1953)],
    "#8caa8c": [(-2298, -1964)],
    "#c8dcb4": [(-1965, -1964)],
    "#7864c8": [(-1592, -1995)],
    "#f0dcdc": [(-543, -1995), (-149, -2337)],
    "#beb4e6": [(-284, -2005), (-657, -2420), (-429, -2555)],
    "#b4c8aa": [(-2308, -2016)],
    "#5a3cb4": [(-1332, -2026)],
    "#8c96a0": [(-2100, -2036), (-1457, -3074)],
    "#a096d2": [(-1457, -2036)],
    "#c8c8dc": [(-2038, -2047)],
    "#b4d296": [(-2246, -2067), (-2516, -2099), (-2484, -2151)],
    "#6450b4": [(-1529, -2067)],
    "#e6f0dc": [(-2298, -2088)],
    "#aac882": [(-2609, -2109), (-2588, -2161)],
    "#aaaabe": [(-2028, -2109), (-1976, -2109)],
    "#c8dcaa": [(-2412, -2119), (-2370, -2379), (-2547, -3022)],
    "#96c882": [(-2142, -2119)],
    "#b4aad2": [(-1405, -2119)],
    "#dcf0d2": [(-2308, -2151), (567, -2991)],
    "#8c78c8": [(-1301, -2161)],
    "#7878a0": [(-1997, -2171), (-1415, -2846)],
    "#b4b4aa": [(1689, -2192), (1024, -2348), (1616, -2431), (1221, -3126), (1076, -3220), (183, -3272), (775, -3272), (1377, -3334), (806, -3355), (1024, -3386), (879, -3490)],
    "#be96a0": [(-190, -2244)],
    "#f0b4be": [(370, -2254), (370, -2265), (993, -2618), (90, -2929), (837, -2939), (536, -3106), (723, -3126), (298, -3220), (391, -3386), (651, -3490)],
    "#dce6f0": [(-1872, -2275)],
    "#788c96": [(-1747, -2285), (-1644, -2670), (-1426, -2742), (-1135, -3230)],
    "#be788c": [(-211, -2296)],
    "#828ca0": [(-1976, -2337)],
    "#beaac8": [(-824, -2337)],
    "#b4e6aa": [(-2443, -2420), (630, -3002), (-2204, -3365), (-2349, -3375), (-2163, -3490)],
    "#aaaab4": [(-1654, -2462)],
    "#c8f0aa": [(-1841, -2503), (-2464, -2535), (-2381, -2732), (-2215, -3022), (-2204, -3022), (-2630, -3095)],
    "#a0a0b4": [(-1602, -2503)],
    "#788c8c": [(-1519, -2566), (-1363, -2898)],
    "#e6f0d2": [(-2298, -2576), (-2505, -2628)],
    "#8c96aa": [(-1810, -2576)],
    "#a0dc78": [(-2183, -2597)],
    "#82d250": [(-2391, -2618)],
    "#b4e696": [(-2391, -2680)],
    "#b496d2": [(-87, -2701)],
    "#8cc88c": [(-2142, -2721)],
    "#bed2b4": [(-1924, -2732)],
    "#8cdc78": [(-2277, -2753)],
    "#96a0aa": [(-1135, -2784), (-1156, -2971), (-1208, -3240)],
    "#8c82be": [(-1457, -2804)],
    "#646e78": [(-938, -2846), (-1218, -2991)],
    "#c8a0aa": [(775, -2846)],
    "#78788c": [(-1280, -2856)],
    "#828c8c": [(-1311, -2919)],
    "#aa8282": [(443, -2960)],
    "#6e7882": [(-1280, -2981)],
    "#96aa96": [(1138, -3002)],
    "#a0a0aa": [(-1426, -3012), (-1509, -3106)],
    "#a0a096": [(1128, -3064)],
    "#b4f0aa": [(-1685, -3106)],
    "#a0b4a0": [(-875, -3116)],
    "#aabeaa": [(848, -3137), (38, -3168)],
    "#dc8282": [(993, -3189)],
    "#8caa96": [(1170, -3344), (1159, -3396)],
    "#a0b496": [(1502, -3344)],
    "#aac8aa": [(100, -3375)],
    "#a0dc96": [(-2630, -3417)],
}
SITES = {
    "#f0faff": [(-66, 734), (-5, 734), (4, 734), (95, 734), (104, 734), (195, 734), (204, 734), (295, 734), (304, 734), (304, 729), (304, 726), (304, 723), (304, 720), (305, 720), (304, 718), (304, 715), (304, 714), (279, 712), (295, 712), (305, 709), (204, 707), (210, 705), (215, 705), (-66, 705), (-6, 705), (103, 705), (194, 705), (5, 704), (95, 704), (304, 701), (177, 700), (180, 700), (171, 699), (173, 696), (-66, 695), (-6, 695), (-5, 695), (4, 695), (95, 695), (104, 695), (156, 695), (159, 695), (170, 695), (164, 694), (165, 691), (175, 691), (142, 688), (139, 686), (142, 678), (127, 668), (127, 668), (119, 658), (248, 655), (116, 654), (242, 653), (248, 652), (241, 650), (216, 649), (104, 648), (95, 642), (92, 639), (212, 638), (204, 633), (74, 632), (65, 630), (67, 630), (195, 630), (188, 628), (-66, 626), (182, 624), (210, 615), (45, 614), (176, 611), (177, 607), (204, 606), (181, 605), (209, 605), (-66, 605), (-6, 605), (44, 605), (190, 605), (192, 605), (209, 605), (210, 605), (4, 603), (213, 602), (272, 601), (283, 601), (277, 599), (283, 597), (237, 597), (-6, 596), (-66, 595), (-39, 595), (-37, 595), (-23, 595), (-6, 595), (-5, 595), (47, 595), (195, 595), (226, 595), (-6, 595), (-5, 595), (4, 595), (204, 595), (276, 595), (231, 593), (-41, 590), (58, 590), (103, 590), (181, 589), (107, 588), (-66, 586), (95, 584), (-58, 583), (-28, 583), (172, 583), (-63, 581), (104, 581), (110, 580), (-60, 579), (230, 579), (238, 579), (95, 578), (112, 578), (171, 578), (213, 578), (238, 576), (113, 575), (94, 574), (192, 574), (236, 574), (105, 570), (-66, 569), (172, 568), (104, 567), (121, 565), (204, 564), (-66, 562), (-62, 562), (204, 561), (106, 561), (-59, 559), (147, 557), (-60, 555), (82, 554), (204, 554), (-52, 553), (-56, 551), (112, 551), (-10, 551), (82, 551), (114, 551), (136, 550), (195, 550), (125, 549), (129, 549), (195, 549), (-6, 549), (104, 547), (190, 547), (120, 546), (123, 545), (-51, 544), (113, 544), (-40, 543), (85, 543), (142, 543), (4, 542), (83, 541), (-39, 540), (-42, 538), (-36, 538), (-58, 538), (4, 538), (-32, 537), (-42, 527), (-45, 524), (38, 523), (-49, 521), (17, 519), (-66, 518), (27, 516), (21, 513), (-54, 512), (-50, 512), (-66, 505), (-60, 505), (8, 505), (5, 504), (-33, 502), (-17, 502), (-13, 502), (-29, 501), (-4, 500), (-44, 499), (-6, 496), (0, 496), (-66, 495), (-31, 495), (-22, 491), (-27, 490), (-45, 482), (-29, 471), (301, 457), (304, 455), (302, 454), (131, 453), (127, 452), (304, 450), (304, 447), (297, 447), (304, 447), (127, 445), (295, 444), (304, 444), (295, 441), (304, 441), (305, 441), (-66, 440), (147, 440), (304, 439), (-19, 438), (304, 436), (304, 436), (304, 433), (100, 432), (158, 431), (159, 431), (304, 430), (305, 430), (46, 430), (283, 430), (283, 429), (40, 428), (98, 428), (304, 428), (146, 427), (35, 425), (37, 425), (170, 425), (304, 425), (281, 424), (304, 424), (100, 423), (152, 423), (104, 422), (178, 422), (304, 422), (304, 419), (305, 419), (285, 418), (295, 416), (304, 416), (189, 416), (96, 414), (86, 413), (117, 412), (29, 412), (100, 409), (286, 409), (274, 407), (283, 407), (277, 406), (11, 405), (17, 405), (104, 405), (261, 405), (16, 405), (17, 405), (44, 405), (144, 405), (246, 405), (250, 405), (242, 403), (258, 403), (23, 401), (12, 397), (79, 397), (8, 396), (6, 395), (17, 395), (102, 395), (192, 395), (231, 395), (256, 395), (5, 395), (235, 395), (236, 395), (4, 394), (0, 393), (36, 392), (4, 391), (266, 391), (100, 390), (4, 389), (236, 389), (95, 388), (264, 388), (202, 388), (239, 388), (154, 386), (143, 384), (169, 384), (246, 384), (209, 383), (202, 381), (263, 381), (236, 378), (-4, 378), (96, 377), (204, 377), (155, 375), (244, 375), (104, 374), (154, 374), (204, 374), (235, 374), (210, 374), (238, 374), (267, 374), (69, 373), (247, 373), (52, 370), (24, 370), (131, 370), (132, 370), (-66, 369), (133, 369), (233, 369), (285, 367), (4, 366), (-25, 363), (-24, 363), (-5, 363), (4, 363), (195, 363), (204, 363), (259, 363), (284, 363), (-67, 362), (-43, 362), (-42, 362), (-38, 362), (-37, 362), (-33, 362), (-5, 362), (105, 362), (115, 362), (148, 362), (195, 362), (214, 362), (219, 362), (220, 362), (225, 362), (235, 362), (242, 362), (244, 362), (245, 362), (251, 362), (252, 362), (253, 362), (256, 362), (258, 362), (260, 362), (266, 362), (267, 362), (272, 362), (276, 362), (305, 362), (110, 361), (-50, 361)],
    "#dce6f0": [(267, 710), (208, 699), (204, 698), (179, 696), (220, 604), (-66, 557), (100, 403)],
    "#d2dcdc": [(202, 701), (79, 635)],
    "#145050": [(150, 679)],
    "#5a6e6e": [(177, 662), (278, 614)],
    "#1e5050": [(126, 660), (123, 659)],
    "#32505a": [(271, 645)],
    "#3c4650": [(255, 630)],
    "#28323c": [(266, 630)],
    "#505a64": [(294, 628), (264, 616), (275, 616), (282, 614), (85, 568)],
    "#50788c": [(279, 628), (294, 622)],
    "#3c5050": [(266, 626), (284, 626)],
    "#46646e": [(288, 626), (255, 616)],
    "#323c3c": [(261, 625)],
    "#466e78": [(296, 625)],
    "#465a64": [(254, 619)],
    "#323c46": [(257, 619), (116, 422)],
    "#506e82": [(267, 618)],
    "#5a6e78": [(286, 614), (112, 430)],
    "#646e78": [(275, 612)],
    "#46505a": [(243, 612)],
    "#8cd2f0": [(305, 611), (135, 591), (129, 586), (273, 586), (273, 586)],
    "#aae6e6": [(179, 601), (176, 600), (176, 595)],
    "#96dcbe": [(259, 595), (256, 595), (256, 591)],
    "#5abea0": [(248, 595)],
    "#bee6dc": [(265, 595), (244, 594), (269, 593), (240, 592), (265, 591), (237, 586), (242, 568)],
    "#e6d2c8": [(-30, 591), (-33, 590)],
    "#8cdcc8": [(220, 584)],
    "#5a5046": [(-60, 574)],
    "#78d2dc": [(163, 565)],
    "#c8f0f0": [(95, 562), (98, 561)],
    "#e6dcd2": [(-26, 559)],
    "#96dce6": [(115, 559)],
    "#64d2dc": [(120, 557)],
    "#f0e6dc": [(-17, 544), (-26, 541), (-6, 533)],
    "#96d2c8": [(233, 543)],
    "#b4dcdc": [(194, 541)],
    "#dcc8aa": [(-6, 540)],
    "#e6dcc8": [(-15, 539), (17, 512)],
    "#e6d2b4": [(-9, 539)],
    "#f0e6d2": [(-37, 532), (-6, 529)],
    "#e6dcbe": [(-19, 532), (-23, 505), (-28, 504), (-9, 504), (29, 494), (42, 494)],
    "#e6dcb4": [(-3, 526), (-21, 501), (-23, 497), (-23, 497)],
    "#aad2e6": [(167, 526)],
    "#c8d2b4": [(46, 524)],
    "#e6d2a0": [(-5, 522), (-11, 509), (-23, 507)],
    "#dcc88c": [(2, 522)],
    "#dcc882": [(-15, 518), (-19, 518)],
    "#e6dcaa": [(-10, 518)],
    "#f0e6c8": [(-6, 516)],
    "#dcdcd2": [(35, 516), (35, 516)],
    "#e6e6c8": [(-44, 515)],
    "#e6dca0": [(-37, 514)],
    "#d2b46e": [(-31, 514)],
    "#f0e6be": [(-8, 512), (15, 505)],
    "#dcc896": [(13, 512)],
    "#dcc878": [(-14, 511)],
    "#dcd2aa": [(10, 509)],
    "#dcbe78": [(-29, 509)],
    "#dcbe6e": [(-5, 509)],
    "#dcc86e": [(-51, 505), (-53, 502)],
    "#b4c8e6": [(129, 504)],
    "#3c6ec8": [(136, 504)],
    "#3c6ed2": [(139, 504)],
    "#82a0dc": [(132, 503)],
    "#b4bef0": [(157, 501)],
    "#466ed2": [(142, 500)],
    "#f0dcfa": [(304, 497)],
    "#f0e6b4": [(-15, 495)],
    "#c8b46e": [(33, 494)],
    "#dcbef0": [(306, 493)],
    "#e6bef0": [(302, 489)],
    "#8282a0": [(90, 489)],
    "#d2c896": [(42, 488)],
    "#e6b4f0": [(258, 488), (290, 473), (294, 472)],
    "#d2c88c": [(35, 486), (40, 482)],
    "#b4b4e6": [(156, 482)],
    "#a0a0b4": [(93, 482), (87, 478), (88, 474)],
    "#82826e": [(73, 481)],
    "#9682dc": [(170, 481), (172, 476), (165, 476), (167, 473)],
    "#be82e6": [(213, 480)],
    "#dcdcb4": [(35, 479)],
    "#c8b4f0": [(192, 479)],
    "#a050dc": [(207, 478)],
    "#8c64dc": [(182, 477)],
    "#a082e6": [(186, 477)],
    "#9646d2": [(204, 477)],
    "#a082dc": [(177, 476)],
    "#b482e6": [(197, 475)],
    "#bebed2": [(92, 474), (94, 470)],
    "#aa64dc": [(204, 472)],
    "#d2b4f0": [(211, 472)],
    "#c8aae6": [(179, 470), (179, 468), (180, 464), (181, 464)],
    "#be78dc": [(207, 470), (205, 466)],
    "#e6b4e6": [(287, 469), (294, 463)],
    "#b478dc": [(200, 467)],
    "#dc82dc": [(296, 466)],
    "#beaae6": [(166, 462)],
    "#a046c8": [(201, 462)],
    "#b4aadc": [(144, 461), (152, 451)],
    "#6446b4": [(151, 459)],
    "#5a3cb4": [(154, 459)],
    "#785abe": [(156, 459)],
    "#b478d2": [(201, 458)],
    "#f0b4dc": [(283, 453), (284, 449), (288, 448)],
    "#beaadc": [(161, 451)],
    "#1e143c": [(145, 449)],
    "#b4aad2": [(153, 447)],
    "#aaaad2": [(142, 446)],
    "#1e1432": [(152, 440)],
    "#b4aac8": [(157, 438)],
    "#beaac8": [(165, 438)],
    "#a0c878": [(34, 437), (34, 433)],
    "#a0c882": [(42, 437)],
    "#bed2b4": [(52, 435)],
    "#788c96": [(108, 434)],
    "#5a6e82": [(115, 433)],
    "#f0b4c8": [(258, 432), (254, 425)],
    "#646482": [(119, 430)],
    "#bee6aa": [(29, 430)],
    "#b4aabe": [(138, 429)],
    "#c8f0aa": [(-43, 428)],
    "#a0dc78": [(-27, 425)],
    "#d2aabe": [(187, 424)],
    "#b4aab4": [(155, 420)],
    "#78c85a": [(31, 420)],
    "#c8aabe": [(185, 420)],
    "#dcaabe": [(203, 420)],
    "#d28296": [(213, 419), (215, 419)],
    "#8cdc78": [(22, 418)],
    "#f0b4be": [(255, 418), (250, 414)],
    "#e68296": [(262, 417)],
    "#3c1e32": [(161, 416)],
    "#e6b4b4": [(218, 415), (218, 412), (225, 412), (225, 384), (227, 376)],
    "#78d25a": [(21, 414)],
    "#dcaab4": [(210, 414), (208, 411)],
    "#5ac83c": [(16, 413)],
    "#96788c": [(155, 413)],
    "#825a6e": [(159, 413)],
    "#5a965a": [(82, 406)],
    "#b4f0aa": [(3, 405), (-2, 401), (-61, 375), (-61, 374)],
    "#aae6aa": [(3, 401)],
    "#a0dcaa": [(37, 399)],
    "#a0beaa": [(97, 397)],
    "#508c5a": [(89, 395)],
    "#aac8aa": [(85, 391)],
    "#b4e6aa": [(13, 389)],
    "#6e645a": [(137, 378)],
    "#501414": [(231, 377), (231, 374), (273, 370)],
    "#f0b4b4": [(281, 374)],
    "#dcb4aa": [(220, 371), (216, 370), (217, 370)],
    "#a0b4aa": [(111, 370), (110, 366)],
}
COMPARISON = {
    "#ffff1e": [(-3128, 2033), (-1280, 1804), (-3388, 1680), (-3637, 1649), (-2952, 1452), (-2952, 1441), (-3367, 1410), (-3356, 1410), (-2806, 1358), (-2817, 1213), (-2630, 1161)],
    "#aa2896": [(-1311, 1472), (-1301, 1472), (-1322, 1452), (-1239, 1452), (-1239, 1431), (-1322, 1420), (-1239, 1420), (-3460, 1410), (-1322, 1410), (-1311, 1410), (-1249, 1410), (-3460, 1400), (-1311, 1400), (-1301, 1400), (-3066, 1234), (-3336, 1130), (-2349, 663), (-2349, 652), (-2173, 569), (-2246, 465), (-1820, 455), (-2329, 393), (-2069, 393), (-2225, 362), (-2028, 362), (-1924, 362), (-1779, 351), (-3055, 247), (-2131, 237), (-1872, 237), (-1924, 185), (-1664, 144), (-2173, 133), (-2702, 81), (-2225, 81), (-1779, 40), (-2215, 19), (-1675, -12), (-2298, -168), (-1903, -189), (-2422, -240), (-1830, -261), (-1675, -272), (-1779, -313), (-1529, -324), (-2651, -344), (-2651, -355), (-1478, -666), (-1913, -676), (-1810, -770), (-1810, -780), (-2090, -1019)],
    "#ffff00": [(-3097, 1389), (-2941, 1234), (-2972, 1192), (-3149, 1161), (-3107, 1109), (-2630, 1088), (-2630, 1047), (-2972, 964), (-2837, 870), (-2993, 849), (-3190, 808), (-2972, 798), (-2796, 673), (-2661, 642), (-2817, 621), (-2661, 476), (-2557, 465), (-3118, 445), (-2599, 237), (-2806, 50), (-2578, -85), (-2121, -106)],
    "#fafa1e": [(-3242, 1358), (-3242, 1348), (-3149, 1275), (-3419, 1088), (-3419, 1078), (-3533, 1026), (-3522, 1026), (-2837, 1026), (-3533, 1016), (-2391, 818), (-1934, 279), (-1934, 268), (-1997, 154), (-2993, -427)],
    "#f0fafa": [(-3398, 1337), (-3325, 1327), (-3066, 1306), (-3014, 1285), (-3221, 1275), (-3211, 1213), (-3242, 1171), (-2910, 1119), (-3502, 1109), (-2910, 1109), (-3502, 1099), (-2920, 1036), (-2702, 1036), (-2567, 995), (-2754, 912), (-2453, 891), (-2640, 849), (-2391, 735), (-2433, 694), (-2163, 652), (-2349, 569), (-2246, 548), (-2246, 538), (-2173, 507), (-2048, 476), (-1913, 434), (-2163, 330), (-1851, 320), (-2007, 310), (-1747, 289), (-1799, 279), (-1664, 216), (-1768, 133), (-1768, 123), (-1612, 61), (-1820, -22), (-1664, -95), (-1488, -240), (-875, -427), (-1052, -552), (-927, -573), (-855, -718), (-813, -770), (-2412, -780), (-2318, -926), (-2059, -1092), (-1903, -1133), (-294, -1247), (-1862, -1258), (-1851, -1258), (-1851, -1268), (-1841, -1268), (-2142, -1289), (-1965, -1320), (-2028, -1382), (-1550, -1413), (-1851, -1424), (-1540, -1424), (-1571, -1580), (-1644, -1694), (-336, -1735), (-1540, -1746), (-875, -1849), (-699, -1881), (-263, -1891), (-304, -1901), (-824, -1964), (-388, -1984), (69, -2327), (-45, -2420)],
    "#f0e614": [(-3118, 1223), (-2578, 642), (-2640, 538), (-2163, 424), (-2100, 144), (-1893, -22), (-1882, -22), (-2121, -64), (-2131, -562), (-2246, -573), (-2142, -728)],
    "#1ec8e6": [(-3003, 1099), (-3097, 1026), (-3138, 922), (-3055, 912), (-3170, 735), (-3107, 642), (-3159, 580), (-2806, 548), (-3097, 528), (-3170, 517), (-3253, 434), (-3003, 413), (-3128, 362), (-2682, 330), (-2931, 310), (-2837, 258), (-3076, 133), (-2775, 112), (-2505, 81), (-2495, 81), (-2734, -43), (-2671, -54), (-1841, -116), (-2567, -126), (-2920, -147), (-2910, -147), (-2806, -334), (-2059, -1299), (-2059, -1310)],
    "#fafa14": [(-3242, 1088), (-3253, 984), (-3242, 984), (-3180, 860), (-3128, 839), (-3294, 756), (-3253, 735), (-2640, 715), (-2516, 548), (-3045, 497), (-2536, 403), (-2516, 299), (-2640, 29), (-2298, 29), (-2443, -22), (-2972, -74), (-2266, -106), (-2401, -157), (-2391, -157), (-2526, -282), (-2692, -458), (-2692, -469), (-1779, -542), (-1633, -583), (-1841, -853), (-1830, -853)],
    "#e6f0fa": [(-3315, 1047), (-3450, 1005), (-3170, 1005), (-3471, 964), (-2837, 943), (-3460, 922), (-3315, 922), (-3315, 912), (-3263, 912), (-3253, 912), (-2920, 901), (-2910, 901), (-3263, 849), (-2671, 766), (-3377, 756), (-2557, 725), (-3336, 683), (-3045, 683), (-3284, 559), (-2962, 559), (-3284, 548), (-3377, 507), (-3367, 507), (-2464, 486), (-2318, 476), (-2464, 465), (-2391, 434), (-3450, 403), (-2609, 393), (-2619, 382), (-2609, 382), (-2370, 372), (-3325, 362), (-3315, 362), (-3201, 362), (-2183, 330), (-3003, 310), (-3138, 279), (-3377, 247), (-3138, 227), (-2744, 227), (-2453, 227), (-2443, 227), (-2516, 216), (-2381, 196), (-2225, 185), (-2235, 164), (-2671, 154), (-2298, 123), (-3003, 112), (-2630, 112), (-3138, 81), (-2557, 9), (-2547, 9), (-2028, 9), (-2547, -2), (-2806, -22), (-3045, -64), (-2837, -74), (-2474, -116), (-2827, -126), (-2993, -147), (-2837, -178), (-1644, -199), (-2339, -230), (-2806, -240), (-1747, -240), (-2754, -251), (-2661, -261), (-1581, -261), (-2723, -303), (-2090, -303), (-2723, -313), (-2453, -324), (-1592, -344), (-1592, -355), (-2567, -365), (-2920, -375), (-2734, -386), (-1446, -386), (-1675, -427), (-2827, -448), (-2765, -479), (-2360, -500), (-1706, -521), (-2651, -542), (-1208, -542), (-2318, -552), (-2308, -614), (-1986, -635), (-1083, -645), (-1602, -656), (-1125, -656), (-1779, -687), (-1280, -687), (-1830, -697), (-990, -697), (-2349, -708), (-1540, -728), (-2256, -791), (-1893, -791), (-1166, -801), (-1415, -811), (-2100, -832), (-1758, -843), (-2028, -853), (-1758, -853), (-2215, -863), (-1260, -863), (-907, -905), (-844, -936), (-834, -936), (-834, -946), (-834, -957), (-824, -957), (-2007, -978), (-1166, -1050), (-647, -1081), (-1332, -1102), (-1322, -1102), (-1332, -1112), (-1197, -1123), (-699, -1133), (-1031, -1154), (-813, -1164), (-803, -1164), (-1353, -1196), (-1353, -1206), (-990, -1216), (-896, -1237), (-647, -1237), (-1239, -1247), (-1156, -1247), (-917, -1247), (-917, -1258), (-1280, -1268), (-917, -1299), (-761, -1299), (-1457, -1310), (-1083, -1310), (-1311, -1351), (-1311, -1362), (-1000, -1372), (-834, -1393), (-834, -1403), (-606, -1434), (-896, -1455), (-481, -1569), (-637, -1600), (-419, -1818), (-471, -1849)],
    "#a0148c": [(-2765, 995), (-2702, 600), (-2588, 559), (-2578, 320), (-2298, 299), (-2235, 268), (-1841, 144), (-1685, 102), (-2017, 81), (-1893, 61), (-2111, 19), (-1965, -33), (-2017, -54), (-2360, -64), (-1924, -106), (-1727, -178), (-2069, -209), (-1893, -230), (-2028, -272), (-2173, -324), (-1945, -344), (-1841, -386), (-2142, -469), (-1913, -562), (-2183, -645), (-2266, -718), (-2059, -760)],
    "#14c8fa": [(-3388, 964), (-3398, 860), (-3346, 829), (-3377, 424), (-3419, 330), (-3408, 330), (-3408, 320), (-2308, 216), (-2308, 206), (-3003, 196), (-3087, 9), (-3149, -2), (-2931, -2), (-2765, -168), (-2484, -209), (-2381, -292), (-2806, -324), (-2329, -344), (-1675, -344), (-1758, -417), (-2381, -427), (-2619, -448), (-2609, -448), (-1820, -500), (-2567, -552), (-1125, -573), (-1841, -614), (-1197, -625), (-1415, -645), (-1685, -656), (-1457, -749), (-1322, -770), (-2329, -791), (-2183, -791), (-2173, -801), (-834, -853), (-844, -863), (-834, -863), (-1176, -874), (-1176, -884), (-917, -988), (-907, -988), (-1602, -1040), (-803, -1040), (-792, -1040), (-1249, -1050), (-1249, -1061), (-1114, -1112), (-1415, -1133), (-1415, -1144), (-1270, -1164), (-616, -1164), (-1197, -1175), (-720, -1206), (-1073, -1227), (-824, -1247), (-1363, -1289), (-1363, -1299), (-1000, -1299), (-990, -1299), (-678, -1299), (-855, -1310), (-1550, -1330), (-1239, -1351), (-1228, -1351), (-907, -1372), (-969, -1445), (-481, -1486), (-637, -1517), (-574, -1528), (-554, -1611), (-554, -1818)],
    "#fafa00": [(-2640, 933), (-3003, 725), (-2713, 683), (-2889, 559), (-2858, 351), (-2567, 133), (-2246, -220), (-2235, -261), (-2090, -625), (-2048, -635)],
    "#14c8ff": [(-2536, 933), (-2547, 881), (-2017, 227), (-1758, 206), (-1747, 206), (-1550, -178), (-1540, -178), (-1457, -313), (-1446, -313), (-875, -510), (-2848, -521), (-1000, -604), (-896, -645), (-772, -687), (-2391, -863), (-2381, -874), (-1976, -1092), (-1965, -1092), (-304, -1154), (-1830, -1175), (-1830, -1185), (-1872, -1341), (-1550, -1341), (-273, -1341), (-1934, -1393), (-1592, -1486), (-1592, -1497), (-325, -1642), (-1571, -1652), (-325, -1652), (-1571, -1663), (-336, -1818), (-803, -1839), (-1343, -1891), (-782, -1891), (-398, -1912), (-907, -1933), (-657, -1964), (-190, -1964), (-304, -1974), (-730, -1984), (-824, -2130), (-24, -2130), (-439, -2182), (-429, -2182), (-668, -2244), (-668, -2254), (-284, -2317), (-284, -2327), (-14, -2327), (-3, -2327), (-128, -2462)],
    "#1ec8ff": [(-1903, 829), (-1903, 818), (-1280, 486), (-917, 71), (-917, 61), (-1187, -33), (-66, -1133), (-76, -1237), (1201, -1403), (-2381, -1413), (318, -1673), (-1612, -1766), (-1612, -1777), (225, -1984), (235, -1984), (-1291, -2317), (547, -2400), (557, -2400), (547, -2410), (557, -2410), (-1405, -2452), (1055, -2628), (422, -2690), (484, -2701), (-24, -2773), (-24, -2784), (-2204, -2846)],
    "#00befa": [(-3055, 798), (-3221, 642), (-3014, 600), (-2941, 465), (-2827, 434), (-3076, 362), (-2744, 330), (-2879, 206), (-2640, -168)],
    "#14aaf0": [(-2484, 787), (-2142, -199), (-2277, -344), (-2100, -375), (-2204, -407), (-1924, -438), (-1965, -718)],
    "#14bee6": [(-2775, 756), (-1779, -106), (-1986, -189)],
    "#f0e60a": [(-2516, 631), (-2474, 372), (-2370, 289), (-2422, 112), (-2381, 81), (-2069, -116), (-2007, -407), (-2266, -469), (-2256, -469), (-2007, -521)],
    "#14b4f0": [(-2433, 590), (-2100, 559), (-2100, 548), (-2734, 476), (-2111, 330), (-2111, 320), (-2443, 310), (-2215, -64), (-1260, -770), (-1903, -905), (-1955, -915)],
    "#00beff": [(-3273, 289), (-3232, 279), (-2869, 164), (-2920, 112), (-2578, -251), (-1374, -676), (-1509, -822)],
    "#a02896": [(-2287, -863)],
    "#f0f0fa": [(-2007, -1019)],
    "#28c8fa": [(-574, -1133)],
}
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Ellipse, FancyBboxPatch
from matplotlib.colors import to_rgb
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
# 重点样本，坐标相对于各子图左上角，以 578 格为边长。
samples=[
[(57,148),(139,150),(81,151),(89,164),(79,170),(110,193),(122,195),(113,199),(101,211),(149,210),(72,211),(87,227),(126,245),(336,384)],
[(139,150),(81,151),(90,153),(55,157),(61,160),(89,162),(86,167),(78,170),(78,184),(181,187),(110,193),(122,195),(70,198),(94,200),(116,198),(111,200),(81,205),(117,205),(87,206),(55,209),(101,211),(73,212),(214,220),(87,227),(294,234),(86,238),(79,240),(126,245),(169,246),(103,254),(234,257),(135,264),(181,276),(198,282),(247,302),(296,302),(192,309),(159,317),(193,328),(227,340),(275,348),(377,350),(354,352),(260,353),(205,353),(305,360),(287,365),(331,380),(336,384),(322,387),(231,400),(414,402),(329,416),(306,419),(345,424),(318,430),(364,430),(319,457),(382,464),(436,472),(371,477),(248,478),(426,501),(381,508)],
[(61,160),(79,184),(149,184),(181,187),(70,198),(58,199),(81,205),(87,206),(55,209),(119,209),(180,209),(110,216),(94,221),(102,228),(86,238),(101,240),(212,251),(117,257),(235,257),(143,260),(135,264),(113,271),(182,276),(172,278),(198,282),(207,287),(206,299),(245,302),(252,305),(242,312),(173,317),(159,317),(194,328),(228,340),(263,342),(193,345),(276,348),(260,353),(206,353),(270,355),(280,358),(305,360),(287,365),(318,366),(299,367),(265,370),(295,373),(499,376),(290,379),(332,380),(321,387),(332,387),(232,400),(414,402),(349,416),(306,419),(344,424),(295,427),(309,425),(348,424),(318,430),(363,430),(352,430),(312,432),(341,450),(260,463),(355,463),(382,464),(436,472),(371,477),(248,478),(484,494),(423,500),(430,503)],
[(93,183),(94,221),(101,229),(117,257),(113,271)]]
special=[(101,195),(77,217),(370,274),(270,332),(214,335),(279,341),(280,382),(211,383),(160,393),(497,406),(332,421),(256,431),(198,434),(324,435),(363,437),(396,455),(437,462),(419,474)]
cmap=os.getenv('NMA_FIG_CMAP')
pal=list(get_palette("auto")) if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS') else []
def color(c,i):
    if pal: return pal[i%len(pal)]
    if cmap: return plt.get_cmap(cmap)((i*0.37)%1)
    return c
def measured(data):
    xy=[]; colors=[]
    for c,v in data.items():
        rgb=np.array(to_rgb(c))
        if data is SITES and (rgb.min()>.83 or np.ptp(rgb)<.075): continue
        if data is COMPARISON:
            if np.ptp(rgb)<.35: continue
            i=np.argmin(np.linalg.norm(rgb-np.array([to_rgb(x) for x in keys]),axis=1))
            c=keys[i]
        else:
            i=round(12*matplotlib.colors.rgb_to_hsv(rgb)[0])
        if data is REFERENCE and (rgb.mean()<.43 or np.ptp(rgb)>.59):
            continue
        if data is SITES:
            v=[(x,y) for x,y in v if y<600 or (145<=x<=158 and y>670) or (x>=260 and rgb[2]>.8)]
        xy.extend(v);colors.extend([color(c,i)]*len(v))
    return np.array(xy),colors
keys=['#ffff00','#aa228e','#11c6ff']
fig=plt.figure(figsize=(2167/180,1417/180))
def panel(x,y,letter):
    ax=fig.add_axes([x/2167,1-(y+578)/1417,578/2167,578/1417])
    for s in ax.spines.values(): s.set_linewidth(.52)
    ax.tick_params(labelsize=9.8,width=.55,length=3,pad=4)
    fig.text((x-(18 if letter=='e' else 118))/2167,1-(y-16)/1417,letter,fontsize=13.4,fontweight="black",fontfamily='DejaVu Sans')
    return ax
def frame(ax):
    ax.set_xlim(-.04,.02);ax.set_ylim(-.035,.025)
    for setter,vals in [(ax.set_xticks,range(-4,3)),(ax.set_yticks,range(-3,3))]:
        setter([v/100 for v in vals],[f'{v/100:.2f}' if v else '0' for v in vals])
    ax.set_xlabel("主成分1",fontsize=9.4,labelpad=5)
    ax.set_ylabel("主成分2",fontsize=9.4,labelpad=4)
def local(ax,x,y,label):
    ax.text(x/578,1-y/578,label,ha="left",va="center",transform=ax.transAxes,fontsize=9.3,zorder=10)
def marker(ax,v,m,c,shadow=False):
    x,y=np.array(v).T
    if shadow:
        ax.scatter((x+5)/578,1-(y+5)/578,transform=ax.transAxes,s=28,marker=m,c='#777777',linewidths=1,zorder=4)
    ax.scatter((x+2)/578,1-(y+1)/578,transform=ax.transAxes,s=26,marker=m,c=[c],edgecolors="black",linewidths=.9,zorder=5)
ref,rc=measured(REFERENCE)
rng=np.random.default_rng(9039)
# 遮挡区域按局部散布补点
cloud=[]
for x,y,w,h,n,c in [(90,145,19,23,40,'#50a8cc'),(121,221,22,36,105,'#dfb459'),(130,288,18,30,137,'#d4b049'),(175,321,24,26,66,'#6654c8'),(167,372,18,34,86,'#5147a9'),(247,406,28,25,58,'#6444b3'),(256,519,15,17,41,'#3d5765'),(159,493,11,11,20,'#8adb42')]:
    cloud.extend(rng.normal([x,y],[w,h],(n,2)))
    rc.extend([color(c,round(12*matplotlib.colors.rgb_to_hsv(to_rgb(c))[0]))]*n)
allxy=np.vstack([ref/1e5,np.array(cloud)*[.06,-.06]/578+[-.04,.025]])
for j,(x,y,title) in enumerate([(118,40,'公元470年以前'),(844,40,'公元470—540年'),(118,763,'公元540—620年'),(844,763,'公元620年以后')]):
    ax=panel(x,y,'abcd'[j]);frame(ax)
    ax.set_title(title,fontsize=9.5,pad=5)
    rgba=matplotlib.colors.to_rgba_array(rc)
    rgba[:len(ref),3]=.91;rgba[len(ref):,3]=.24
    ax.scatter(*allxy.T,c=rgba,s=25,linewidths=0)
    marker(ax,samples[j],'>',color('red',0),True)
    if j==0:
        marker(ax,special,'o',color('lime',1))
        marker(ax,[(65,161),(74,160),(56,182)],'<',color('lime',1))
        ax.add_patch(FancyBboxPatch((.298,.66),.68,.318,boxstyle="round,pad=0.001,rounding_size=.008",fc="white",ec="#cccccc",lw=1,transform=ax.transAxes,zorder=3))
        for h,label in [(32,'甲地样本'),(102,'古代晚期'),(138,'标准布局样本'),(174,'非标准布局样本')]:
            local(ax,250,h,label)
        for h,m in [(32,'>'),(138,'o'),(174,'<')]:
            marker(ax,[(205,h)],m,color('red',0) if h==32 else color('lime',1))
ax=panel(1481,40,'e')
ax.set_facecolor('#f0f8ff')
edges=set()
for rings in load_world_lonlat().values():
    for ring in rings:
        if ring[:,0].min()>31 or ring[:,0].max()<-7 or ring[:,1].min()>74 or ring[:,1].max()<35: continue
        ax.fill(*ring.T,fc='white',ec='white',lw=.4)
        for p,q in zip(ring,np.roll(ring,1,axis=0)):
            seg=tuple(sorted([tuple(p),tuple(q)]))
            edges.symmetric_difference_update([seg])
ax.add_collection(LineCollection(list(edges),colors='black',linewidths=.42))
ax.set_xlim(-7,31);ax.set_ylim(35.8,73.8)
ax.set_xticks([0,10,20,30],['0°','10°东','20°东','30°东'])
ax.set_yticks([40,50,60,70],[f'{v}°北' for v in [40,50,60,70]])
ax.yaxis.tick_right();ax.tick_params(length=0,labelsize=9.3)
ax.set_title('参考样本来源地',fontsize=9.5,pad=5)
sites,sc=measured(SITES)
ax.scatter(*(sites/10).T,c=sc,s=26,alpha=.86,lw=0,zorder=2)
ax.set_axisbelow(False);ax.grid(color="black",ls=(0,(1,1)),lw=.86)
ax=panel(1566,763,'f');frame(ax)
for w,h,c in [(.053,.015,'#edf8fe'),(.046,.010,'#e8f1f6')]:
    ax.add_patch(Ellipse((-.018,.0-.0056),w,h,angle=-44,fc=c,ec='none'))
comp,cc=measured(COMPARISON)
for x,y,w,h,n,i in [(-.029,.006,.0019,.003,54,0),(-.023,.0005,.002,.003,40,0),(-.021,-.002,.0016,.003,91,1),(-.03,.003,.0017,.003,42,2),(-.024,-.002,.003,.003,28,2)]:
    more=rng.normal([x,y],[w,h],(n,2))
    ax.scatter(*more.T,s=12,c=[color(keys[i],i)],lw=0,zorder=2)
ax.scatter(*(comp/1e5).T,s=12,c=cc,lw=0,zorder=3)
for y,s in [(32,'现代样本'),(67,'基尔组'),(102,'慕尼黑组'),(143,'中世纪早期'),(180,'甲地、乙地、'),(210,'丙地、丁地')]:local(ax,280,y,s)
for i,y in enumerate([67,102,193]):
    ax.scatter([262/578],[1-y/578],transform=ax.transAxes,s=25,c=[color(keys[i],i)],edgecolors='black' if i!=1 else 'none',linewidths=.4)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.025,facecolor="#FFFFFF")
plt.close(fig)
