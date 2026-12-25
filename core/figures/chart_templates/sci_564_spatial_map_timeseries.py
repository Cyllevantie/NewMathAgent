"""d00564 — 区域空间归因分布地图与多区域时序响应曲线（One Earth Fig. 3 1:1 复刻）。

Standalone pure-code Matplotlib script (no runtime external data dependencies).
Chinese-localized and domain-desensitized.
Supports dynamic theming via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP.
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
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Embedded compressed vector geometry (sub-region polygons, department borders, panel curves)
_GEOM_B85 = (
    "c-pkR$*wIsk|p*pF%A`+J(=H7qnsuZf~pzRKqw)zBnU|8-?gu=hGzSmjHrS1Chx3E-*h?~qxJT0fBE14xBugR{ZIe>|NhHA{L}Lv"
    ">h9;S&wp6u{P|y*qkjH(PVfKx*T4Li|Msu{<6r*UfBql;`j>zBx4%4}$3Oo)|Dn(K(K&1R=fD2JYfs<>eCGax$C|`#y|~we`)2#z"
    "Z-2d))ZPl)*XVz6?G1R2_xZXvaPQ-N{u#vOeZDO{Kk@#?{=@kH`SUM-zNyuLF)j4b>X{fLU~7P*X3QZQ*TbLp5{J<0#1O~i^9St{"
    "Q`Sa%hx{2D@Z=Ot{(da97mjC)cZypTK5+)reVuw;eIKvqq~REsSuq@bUYHHf(87%P9p{-?1^#BQx6h(aI9Ro3a)@*N>2sXTPx`FK"
    "pLT#%-p-!ZiTgX?hkd=HDV2?LzF%7o-yBBf(Q<;GQZzvem=pe4e2nI3LSMMp<*4(k+1=?CeUBAi(a$sdLH*$O1(P+Nh1Wg!gi+tg"
    "8+$b3_NV{Pi6Jh3zHsP7jWXZIXCZvr3mcz)9{l<#@#T|)@2iaXGULPZvrc~pH+X*5+L#QU=kTHa`18_<uGQ@45FZZdozQ-&hTPkW"
    "H38+F(9f&cUf(tC8uO@qzL*O#N@07C6WTA$!TYCZ0M2~(l+5uyzXqQl8}H{7jPbs1H!k0N`ioB@IsJ&@wHNN$HDfQ_8cb>UHG2<}"
    "<q6~)S0PdS(1tu<e1M5)#{@O5X?qDm9}fpu*W3J=XX1BDeBL5_Mw*|7`5*egFdPqYy;Px#2z|b<0CSDr@zfo6f3N*SqTWRg`Y!Ja"
    "izf7?P#;QN(t4DgX!Pf^GWMOo^=#Y^nl2H@IQBc`6+_gVjaAb-IR~ZZJyISn(U|X?Kbvzn%1RjbPWb(O-=9JJrRWB&AeGwepS61r"
    "*yL`k>z(M&o@4t4Wf>&3_3U(^ex3*UUwnS99dDO9aN)Je=LauPu2t<12rA~KRuDVQldvwc+D;31W9{!W&3@E7E}QWM=ip%d?OGUo"
    "+(;+;^KqLepI0Bb1yT-QjiemD3P<JbUqpFEiQL0@D!7SOy^B2)VqMHioQ=+O?9O{__#W2t9*n-k_YiMI^A+ddYX&=bT8oTBe+qb?"
    "!vQ?2#ijh5FSPfeb6?`u3;W!(f~9Wy{foGv3%HiTi=mzVg>l8}fapqB=bwF$X6thpTb!-7$(9_omy)=oFgZS?ZP&#7b+8FyWj+*t"
    "Ck#^TPdXKlch`s;SvRy83E^kyqU`C`Hy-IyxfiFfu7P)Fj-Ai{@U_r!ZXT^2`BpMHf<<=_XTs!(Y^}dWSbMk4#E`|A^mZ&*;d;nQ"
    "wNm4BwKi(pF0E{gN!ypdH!DWQQG8m#hIzzCJ`Fz?Wg+3xC$y&mkDj{!GdvTA%1y`58XcRq3WC+uJu~`Bvp7Di)r(2Q#~34Wnq$2C"
    "$IQ;?6U<Lne;v#b_ZzXfzR^fKpOwhZhhGVt+<iTpb!X`3nz0W_PrTP>bZHBY{w~-sU)A<bj3qfmF)riT;JVw6)bI2A6<HI1o(P<#"
    "hwXR#558{dby#434vDoEd^~5wJscO)ds2decz=>eeo=qsWvf3F<lsn=0?qeG`Ewx$eZE#Q$$p!UwtINhef^$sM*GuCWZgff?47aC"
    "9Zd@QZm6-AIICB5`S58wa$aWTNs)&*SG5mQWZ(}+#$)@6f}@VyzZt3Lz3hi6`tx=#D$q7)QZ0$*4xjM-9=XxUXSNMl!jk2?fEUh}"
    "l^q-$=U4QdLX>WPN=ZXkx3N|S)MZRdSucee;<`Ts?Co!9D4a>bRU>(g3#Y|g;FL_EKaved@*~W};tjMPe6AK_<7+$D`ZHHA7H_g4"
    "M-Oq?8|2dyupxJUXv9p<YqEuPoA3JG_CvhNt}iz*q}kXYzeBvru3T)=+l`+WvPOdBsXr_Kew@zkX9vHl$FsT4dp17=N^>)@@$__i"
    "zfDZz+E^Uv2o{)D?Tods*4!FvtrlnIb6P59lI<H?M_WNZ*Qr`yX+K+|q;_4kaiO*N<#fm=ysT>7kO9bRePryH9~b*k!Jaot(Vw5c"
    "B8C>PoL2{6@u!@3aV-AC*J%hJskNt9V83;rHte@9PQ5`;G{f{@#J--N^GYDK&UjyTT`pw&yDpzPN{vDo8GQ?BwZF%~Qc~@Zcsj51"
    "IQ+{p9E?$_rS}bH`LIL#mnO+?48OjrHq4v3NT}NS<w4qvAMxo5q9S*B!?y0GaAg2X*%kV~%Bv{&k+Ae?^-}E#gJyQ|5N%QLI~huu"
    "2hCQ0^v(0-LA$vih^khE^#d_+?5o_OkSOI9cF9v)B*NhZugKG^or1Qo=@M`AU6kf)kk9Kd;c3xC4!=ni0~-I~<!kC(B$dstg81G6"
    "_uZiR{VLvGhNN5Z7QXH7hzEVv5?8Q^ac%`8sEG+}q6P8ix67CQw6(QuU&f{BR;C8@BhuzR*3b~{?_b%yN_Hn%Seo1q`F!=~8cjLx"
    "FPEmbKJRW=;ty(Rz|=(5@^WZPvVVQ|-qJwp^YWu>Qun9V>5kRwM77j?6AgSR$g=DXQGZEs{ShbYi$$<NL6%hq9Y43`0L@}fa9=HJ"
    "3ZC`OjRY!^)FpPXoag<ywto5Czpy=UF6T=M0)FY!s)87-PI{RSzm>SZdu@qU3G2Ep<2^^8nde+KO#LKtT>49X*D7CFH^8VREY*kA"
    "?l0sqEgK78PP{+fjdF=8l;A#lxPykbsj%2DY}>#=ff<!DrFAf)(h`1}SG;E1NB)1Yjt=$OwlfHex_7V$zORUNN77C)d_j>#vk?HQ"
    "c(Wj%^E4w1LN)v_EgaAantF7ob&VS}r%#W!kLUuCKCaEAQ|4rKpJ`qcm#p9-5qzkD9T`i@-X5qJr>=64bt&O=ci*d@cPSOTpF13P"
    "t@ieU2GpB#;dNH(J@|BqIv=_)p@QbgF1W-*G%F^qimHIQ)0Od&7FLuZs1mf8P!~3W@qSOTxxacKH<~VpQx=^O78w#2?{z5kjFbA8"
    "K3eS-4W1KC7+k8co|*BI;^3aEd)D4(nnY(lb8p2`D=xMcnXRVX6Mp{Q0L|K4Xf&7ScDyUObj3-%Dyh@B>G_vXOs^c(wHm0@zkYtb"
    "hh%D?bwMJQ*raxAk6}yH)uz|URPtd0-|i<hY@f>(+T<;!5au+QOSyICusRqrzi7ng=7gT<#0%@wyyCu<I+$GaG|k;K9&<E27Ss3L"
    "gm!sy<LUYBWAbjaDc+_&(9g)&#VhHybM#_octPI&I2)e)2KBNmgK_b{v}(3>eE1jIKEzzmkRX1NSo~yzZ9{rN(XGdu9UJvrso;e^"
    "Dg_)EO>uR@6eb#5Ap?KjHp9;^Bo)*hEt$iE4Ig){e=kp1ZM=dSyj}z3OS`JJ<amMf@$Yb}wwLj<qyE2=zoFfzim=dlS#8*Yb3nBr"
    "Yri*4og?}ZRM@pXr?~qRgQ8uNJ`{1j`ASk{SIExxIe?Z~j7Qy2QcElUxeiaXr^k1B(@@NjwMe_bs#WcRGvj6FWePukKWzBJCQgWj"
    "J`FCDaw}Bp8C0lF?U!W7$9}k$blh{+P*UeRyq#KZElFKUKHDmH;X4aZNL%4dh4gJF)-?2!m4~0}IvMVTTUJqBX$E=;%MyIv7fYkQ"
    "sD(usD{>=43?F4->ta7sfp_JJy7vvO2jbm?MX9KtS-w(h)Q(j?y;l_7rHSXAG_|H-Pj~~)Cz&VO>?4g2J{ca5v~!yb3w41WK3Th~"
    "n!Vlom0(Z%U9FuZXNtxIWh5!LKP!<z9+=4Z_N3XxTHXtPJfNd(M^W^OnHWv8g0a7*f<IQQ$V^{JIQ0K5ck24#F}>0>lpW2JNV(H{"
    "DE$6C*3)t)F2W__+=rVPS(aL8m-w;Y>01xE-?GScED2L3U8H5qlG`DB`S-*U<-%~T0uFr8lC<~kh~<mu-Ty0cuS;}+{OY}S$y8`}"
    "eU4U7n4=Y!FmOwYoh*Yq3)NC(fCkEf{*mNPZU;7(0m*M#w1ea~B}(XhOM)dVdlC#6tR&h<#@tB8E69!h^s@Vm>|~hLyR$*{q!y(2"
    "m^ENHdZy^q2Td!ipp%h>h5LTqn+8VjdlP}9v%>AZ{c=E1jp{CicEy@kNoL{+b+<|FS*ckqHRyZXN(RNgc3_9Brw#9ZPt4Ydu_94w"
    "KM;_s=7Vs1**2W#{&lwm#T|rGoe0w$xA&E==-m@1#T#7K5*P!z^zU)Fpa1@!zy9Sv{r7+QFaPyl{#D<z&pQ!E1o6N!c0>@3d4dmo"
    "35>xR9a%OvtnWwrZo@KkBw&J`1o#gB=z7@LQ~|%7*5Rh!n2aMKWkZ@iI#COz;EN}omt0^>sl}Lb!kX{m9O-g|ufgFZ_D60b>s`Ck"
    "cYb<&;i6x^;_wlJXIx~Cc)8LeH8^{h7F^9zlj!H-9*tYg&(}2A`qf%S{`GSr-r5JWjcl#V0t2XPZteFlZmCUZ7TVH#81sA?^U~hW"
    "Ycbr?QGMQqb{V;drO4RN>lLzxZE!EC-!jt}&zAAf@89m^=_SZZMsVukmo3`j#JSD3^cFO7ZBZf`1h<F_tzO&PhJ%s9O_L#ES$I+%"
    "uJ_ISZF7v&z4RJ-z2=r?uf1im6K>k|uX$zbNE08i%WJ+Y%aOfZr$)9DVee!9Uiv-#USf}**L2R7kI}1syoYSQJjXqRd|b-v&lVdv"
    "#DHz0naq$e3AV7igY14ZxcWK++`$!4C?853A`u8E298wM3yK3z%{-u<;;$xj*GK%+1P5}&-57J{8S{3S2d7rNEwN82``;qR#ysT{"
    ">f^0rJ2wuoh6i=w7W+1#I``9r?hWkPmd<HTLOqUS;lYiUS3BZCCN$?q?AioBbflsn-nvWX*SDZMQ>4$X>KOdWm>Xff8Y-U(LLHhv"
    "-gm%i#!QL*;^R7^A1NI4hYSD59qq-GYyP-RzDJ&l+s~eUyORf+upBPt%YJN8<5^zjWqThzIHKa7K3vxOb8!i?fMQ7o66V7#+Lj1q"
    "E%?aTFcp#Q{Nqa>?G+y`bVOUxAK5F~H$Jl3YtImu4FA?8CRmS4m14|`;v-VNoTxQ5XPk^N935BVp>}+ZR4l@}WXFbtVb9H-tUn)?"
    "9>$`j(MR#;j|87EJ1_ZL#N&Rx<wWVm?eZc;yLGsjs%bB<4IPSfZp63ywJ{pGO|1vQT2EePHjIrnN96g5r@hcxqssWJU2b1&*FB+j"
    "-6O)f<K?F%?n_R!x~J$iW+&W!phcDX-XT5;!J*rw-OCYF6!6Q9-4LNkEw3>`bY}T?B6gq^($1nMcEEK+H(cZK)!xhR5kmc$QAI}Y"
    "_<$i`*)6z1Cw5&gfyLU}byGfDy`JRSDbG(io+5z20$Lw1f7sC!p6OP_(DPiXpx&PBl13LY!x2p@y+P$ASyxYc^5HUUFRotULMSpI"
    "Y>g~`uVXE2mt{<jot%WlEE_wVtDfWl2fx;#bFcB~qUPcaoh3#}3{Uoen$GR;ARczZMQn#{l6}FZdhtuphx`!*pA?-oqQ`I-*)VQ9"
    "g*{vk;v82p;0kls9fkra4t|8GFoHoAPY01`X&AAf3*xh{5H+Kv?r=W2OaB!W@*Oo&At6hRLT~hdTgjMFDALBmchbkQz*3<LMA*l;"
    "BFsk2y6|;&N08AymL1MV-f8en$_~*trbM{vR91RVwYU-OX!IFZi2}UiJz5UY5y$BG5K$R=#yBhy&RV)N`ht2w`-}lIhWIx51QFZs"
    "rtg)Mox*lL2Ssjzc$s}_`t0y`aeUP58NWs(`^%7GH5p`ur{Wfb<@E}R*6z-GHD*n$iLiGLpZA3WirF0BMC>>UzRzB?!XirSPmXu}"
    "J+#d`1@T_ZGzSOG^q(+Om}ZIs3f3eFa3eKS7;J=g$vc$5X(jH$zE@?nKk|OB?u&61*X`)qm({4g>YrDntnxQ9*3~ae8u6iPu-%Cj"
    "AlCK3$U7U@=wTl4iPk+Rd2I=#!}om~7?J9@zxGn3s(naCrgEE(@e-8ku)_JCp?dkShRKq<JXpqRcXzOH)$Z`ZrAM}}%1$Y$x!VV$"
    "B|-XJ=)jWkTE%E3l)<6s;@+?}5;dS!t`^$HyNho-)XE;7@lzAl>_N=((h^=d2$Ln<gmL<@xPQSp($IA4Pxx8|{1S*N(SO1>%XZqi"
    "Fw++gm~~GL;%t?uPifb?YQoLUc)=T{T9bg7v}*MqR0UPeIv=5;0rUBW&#|6H?NX$`56%{C<0;L>%QRFwl0#8auYWSOvD}-XSE&+!"
    "*TC>4FRTHxkZAux44nv!p<J`!vSC+jL8&tEai(VLJwv8_3m%5eb46^`YJr_gwD}`pl}O8lbqYRn)T3|Zg3F<=ng!dAucGywbakx<"
    "iteXJ#f!WlCf%$h$QgU%>=|$E37<l{3%h;mdGH(-=NBVMhcF_OB@1vP+jhZ?e=$r;_T!@N!hT!EJ8C1k4<WP<j{BX6JU5F52FoWJ"
    "Xr?yl5mpP{Ya~r(9cKZnCqG>Z>lcI6^&sG`z~z#V4#y=4ua>a_e;@!4hdr%RL#zR1ck}R{t%yJe1!WRj^q;##_cP;l((`g$H<t9j"
    "V5=5+`4jLFWf)`Xbc}n_l!zF9Ca**RYd&y4yNVfzFsA#^>5Qw#VMIN}YhtM)5CrE4GTdo5f^0t!F7LOU6oa*DN{1k<1H!p;M5VDp"
    "=_jLyb;X_(fhsK7nNxj3Ua1Ok{I2lUa3SkjwScYQU}rsV{)E^Z!A`bRDq_U_@P@t^Y9E<axvT99$Ii^#usQ3?tajigzoEw*`ke|U"
    "9%*UQ%PeasygTEnPy7_GBTlHJZ|4J_4J(`r{PsjfNdWGqDkDXwYSWq7K!1+5`p~r=l?uWl>)O<cm7?}>+}Wxrc1mYvn70Dfks?J9"
    "LtxxS#y-+;N3nL0Bt)hPJ#P|ns20#M;&3IW!{OBlDyX(iQ|D|JRQcMQ)>t}UVO?Pja<KL+RnGnLY0P%f5+~+t7gV3y)%ddmQ}Txo"
    "H-S4vDrkuHn&}CD0w;r*a1F6Je$v%gVLu<<E1BbU1J{#pWM8Rp<Oo+Tu&qo8aj+|!v8-0YTv{?5c6bznA+G*UJVA^H5!NAJh>?&i"
    "OFNL`L5v^siZ8pO&@w=CHx+`kO>!_YS#s6mBl3++xsMjyMFWPMY(5iwV>4e0U*KkgAS`J2`HAk948^Yi(L}Il54705;5vLieNih="
    "qGkAUV!+O5vEWIpq#O%Q*-mJ&4ijR`9*wJAxA>Opr~?j1QiyB@f2qGshX_%$4TmZ*f?NI-GBmf9JS2^|?Y8_i6#fW@d=Z3=*oJ_6"
    "%{Z%rHXPWxP08?g^QqYk^Riu<QDnLZg>Co75$^gm=E9+*!V2|Vpa{IAH$O%cfX*7G0Py87{P4gd#3tz1lDhY%UT~*oiIp398@g@+"
    "x_Wfo97yBfxCu?9SjkN<KFTtiZZ)E`n|^va-C%EquCZN7dzV6R*GiAm|JdCj?qbLkNyieabD7LY+S|2vkJp0nXelDt7Ie02m(Y1)"
    "$hV5#6V_I*&1=e@AmCK(`T@_9aV_k)mF-zVtZNViVAvl4f~0RvV>_-8&y!wvE$}m4%El|ot;1e54AV97L$k>ZVNXLhVdcB!%cys0"
    "8yT;epO=)&{!I4S?rQ;=9dw~Hgg67y4lbK5EW*B`Hj`~=8*Jtn)4U4j_~lt=hS}xDKG()_RS+JLtUF;3wF%RkU@$R?R(;SO_9Q=w"
    "=~ZQj2PqS^4d!Ew`&Ya42k`QkGw)He=)(30f}4j~bYW{daH-9^kgY`PrJv7UEbHlEo!4DD+EVQ=gb=|L(Z8<44~@t>c`F6{iswt7"
    "UdAGo@Y1#sTUd%|Juk(Qu#O15pL8a8WiC@<Jw8gt$~eH+ne+;u9k197<lwjqT@z~hmMv8XN$GaF0R(FYyjI4qi{BP)6V|TR^EX|="
    "O0TQL8V<3})JCwQJtvs`VEca8^Sb}lPBv0lq+b0=XQAIq?M}SHP4iCe&QO;iy!RdaDJ=1ak5A9d3q^;y6w4<Zeq#1*pkvrl&^!Ic"
    "mc5nuyssSu@vKX)PK^!*q-X0%*MR*KgneR>PQgOAu-Q^Diu1Cipb&P0BUYjedRr<b82QR6Sx(f}8p#wLLo_02DNV$@(-Iw#fh>g_"
    ">Pbu|;NUJJyzm!i;Lw!CxR}Q$nSm}f<p!}gEkh2Ck*2`6nX$H)@XEPCbXy89Gs}q3wA&>^akXR{(F+&D|8_{RNT$xAE1wOM%>D<N"
    "$A*afXZFAfaLEshvC27ll*WcM{V-9C_P?+c_J>w`@wZ1_1l&QVAOQ4YrdHAOPd^zyHNJl%H`y@9TUY$L%|K**&1N);+Zp)m*<##}"
    "W@9t(XPSwvX)>7@=3-2y$vPqctsqpQ7cV|2uagXMZz*<WJ2Z$8stu_dc=(;8Y9ZV#U~bi#PWQNC;7;x(POc(>np~jNnM&sJos7kd"
    "ACs||O(dQ<HO%EXG55CRsJ--ruQN7=<J2<L1&=7S8j_zkzs)o@m(b3XUddRLQ(1BB06ddooBV_$+C?Rd8JX-$2^YbTrH4y%AMZ2c"
    "(WBm-BJ`D(m=M6vGo{kSpc;~fC}I!affSz9%*-MtVoY7)m;gBW%Rgmry02&(pBCLw2&MI6yn@Xa8;QNT4$VO(D{H-k?~#XOC^pr&"
    "*Nk;zBOz4pmU2&oNFNo%bNJR=aUME0Da9nt+tHlj|5Xq4q$DGSadgRsj?2u>Ncm2s>#(XMYs3V_h#?ZCS;FosLMBO&?;?qd)hf(m"
    "P+BA=7d|bjfKEzvW4OMs@6eN8P0G@*81|$Ok^V|LYu@kIbhzlXB1r|mzp6YwFFH$Uyvce-F|XOI%io(4q5GMI^)?*0f#KQeEZkD)"
    "M6<LlY+CfHjGA1DH5~InU{RWckq?(w;FZ#%G|=Q4M`5Cgcp=!qc3;8X5^O0HqFFj%oVeL-VQopoX*6r=kZj6cEo`sab%^n@ZvwAC"
    "ThKRx+^Yp6#C%n;nEJiuo|LW1<A=N27Je!Z?E%1CYmOUN|1#DXOIax_ejbsS)#sh>b8a@IR;g{o16$<<z7a@V?{SA)jAxtJ=O2W)"
    "N^Yex)3TAEMXQ(aR$1YMwX?`gR%fa!41*VCMy9ws+iW*~Lu>|y{hL-p+PSNXYt5c5)WTIOo<SI@Sq{iA)gnIRm-eK`y|;vQ%ktLt"
    "-W2}2rM>lyeXA2&eB!}t`JjJ6Yt^VXzZ?m%gU#NXrpaLf!Pb|IP|2^wScuJT4jMutx@HEc=Esq@?!HY}&Ls_*NlcZH)9Lzq5L+bz"
    "UzTR~k&&I<s9n0v19PvXg|?<yg9=O9UAsviEeE?HV}ofth;B9aipj2Gc8%+ZvuCF(`pVdaOxW5f<SS9e2Rg@GPak3V#?%`9m{!3?"
    "b<7chh^m(!&MHbrG0)3$R9oVZ!OG{-*rqmOncAS=t=xDt>{Tt@9Ql~j*`(^i`3T%Qj;7OV%Kl}<a^h+$`*;yc3exlP)`PD~y=KZf"
    "vws;@Rw62WSL_recQ`4t{)p!9>*PuxcRHD5;n{Fq6NT-5N4%4BpMxBPSB$x^qa<T4syq$hAm-MwK;TG^?P<v74*xVaBkyjt8v@b*"
    "Uq41+eM;l)C*yhJ)CwbO`OT10mB!@6Ji+y5L8sTHydqEn!uwEOpyH*4Z$_3{BE5HBl$ioJszV6${Eih3?6~-uot~UfnT6$I&8FOo"
    "*N8NM?!^~(P(-=Y-oK$XxURLr>#Kb`H~>t|lOj1TreCmw3FvoRpA?DVi$#9JPB#vpZ_`%c8~pIDQ@g<t#EuLBho^g+KIqML9QeG0"
    "EgEkgMSdU~ux_4SK&xGfr-0veTn<DeV`YYPx=tvGJRQu)E<eNudCzW&#>&@m=;*9WMZonq8SzQmK<&<`0g26AhOjfZ3GbL3|882S"
    "sH(pf;Ra@kI&@5C`4}ftT{HrbDrUO4nAHIRh#aXdQh`E8RZ&{>u`k}m!lE&#%Ti1<5M@;qzE|JbD0Zk3mZKJELJ=SEp&@UHCdbza"
    "%VP$<)I}WZ=qTwV<>{F3=N3C0!4a(3hY$F1(VCY*f9yL=s8rsB$?^Je{T7h=$DxJ@O?+Ik2HrW3{lwXBM=f~VJ*Ka4M$+r%(*U!#"
    "<70=rvNNvlPI+WXq+@oGyv=*KNY14bXmQZydU=xKU|`s&igw25@%3VPLlf7Uel9A)Sm7cim9g$+_^_6iTw1;G3>7YBLXe5L*aa0X"
    "vt{(1@s>mGOWccDB=9%^kD73K^$o?j8ql59e{er87TS?8uGr2?e3Hvdv1ovtqUHKVzgKCIYxI1tgZnsm?_y;qEGI?mCuQbxS`u45"
    "8c50I3Nj~-U9cq!Sh+?Z;_=nqqf}L#8UfjTie+Nx_=`NRDPtB<|Bb89Cwe1ek@mqxwoGpus{DPx=~Gf{k3*v3VwDxhZ;{wT9eWXT"
    "N)tel(0P#hzKDL(25>RxX_3f%KtGE_@`GF51WedA16;mECI&>Ong024lIw#~Af8>dYjKQ8{tv>zieyv`Upt2;2X8!@7)s8UayJ(4"
    "%4+)%ObqUBqh?va1?^gFWMMAWt-=Ix+dDV1M0VhMm4NT&s6n+0OqwMPh0UWd7*#3yphGkS>s}1O+Fv~}_)Y7bVQspTvEt16(>+zl"
    ">8I#wZaibobQK@Ljdn3s%2TbC6!|_R3ARNY+_SPhA>7yZ?g6)1B&P_AfF0cPcVpq2_C7?E<=v+EwRbT><4lbYqP>bFNaLp^ENXth"
    "0v3sk2V6;!3`j%VZ7;9Vv54gq)}a<$-sLasI@2?e05p~okZ!4iXw4!G_d(!osWV#minyhNki7diPq(bKsJ(F^LhkO*C%F}6GeQ-*"
    "pIFnZ=P!Oww>bHOSlA--uZANJpM&VmBJ;5}k)P)>+;$K<DfqN3Qt%zH-lf`F0rKJT!`^C4YekV;{?`2Xgn_)+`2zL`u@oDbmCeiv"
    "+s=eaDaF2)!aceGKKH~DJ2})V|2{W46tRevund^*<cdApC?xerr9;clBR>CtTf2s!mv1)nNJG#g<>i5t^GG;8hy#A45Icwi4)`S>"
    "7vo-fq~60!KhoNt*Ie@Wz+j_2^3Xfr`X4O>H}0cb_&{WQd>(Nw9+@wBj2_bieyuIv!emg4uO+;suZOSaW79UK-aH23%nNsYJ&9#_"
    "f?4b?^djf$TaNpxr%UY`5W(9$*-GYX1@dOGnTs5XZ4NM^nQu0hmYmpHcBEu9!7|oxphhpZ;0mC;a-j1!siqC0TqhnfBsDoi6?+Xp"
    "3w|-!yO~l`U1sq0P`JD!ROV%+ax3L((8--xgAS2I3qy&+T2$V+dK#5HE{_d(S#W%qL-vHl!M7dxR65uf`@~ZKu!A6SClza?g&oa_"
    "d9~V7SV3=xjI7cLK}%|JN$^QZRqqPMFPQc*#Lt2(;~|P8WssinV$=mlF}#m6Bh~l9e4I%Mfg%?pzt7{`MTiCSfkV!o$00@(T(95@"
    "Y(*cUzf7x`WanZE(id+&-!twt3DP4&hcF>N>T&ee=`GSi==Kenyy%g}L?17SLfDZb<&`KNNg&9T^f+(?P*?0nN`Iers-z0aYAKvk"
    "?+7SFG(A%087ra*VLXqnY(`Ao*T387k#5g}FC#T;*Rgk9_<oy4PaT9@^0X3;_99e(B^TBqj@$?i%M(__CBng;7K6nug1V(UW)L@;"
    "0@Db03OswPIMT1rilJ1G<KBd43hwj`CG0&taNjy;AJEB(=6l+G#TcI+H1pCbJ?Z-4v&DItgjafX@gkr)pqWtC*E1Kz`~>EXsb@EH"
    "Jt{6N>(qpI(%{|X2NV@XtgctApxhAgZW4|XRTIoKW3h=^@G482^pRp&sqD6T5^PY_j_KeytJAAI*+$HApEhl=vR!or3u#-G?3z-W"
    "zQ*_qN?A)~ugh^zUbeCqE_y*ZJd%mnSOvm`mG61eAEB&_RXYV&qWv3~1-Dh}zTrC}JEyT~u=9DPon<y?9U^8Xw~<#xilobFwWQE3"
    "RVlh9E0AC%70$f%hFE;!V%TJzM;cx`3hZKCv77TBHduM_sLq$`^1uSz<r-2)hOp4yGGYjR2pFzTqRXx*piiTliVF<vnhI&KT+>Pu"
    ";V)Bj%a7lZI1gNeo>ZH@Nz20uW1(^rvLARCtCEvS>IiG_#4=K<Qk1mvs(<AYIbdP!v(wH>iEA)g+u<JeE{rqiUBcMIk@72DOzYJx"
    "0uFnN^C|V3{FP*la#}UE-^cUo^!Q9^(VC2uw10T&mAA$iBDR;3*{zyP1hkj5<J4JnV>A6*aTDw3A_&TcCEBn2N*6yVTv6$tE`Cxz"
    "XJeKB6>ce!nKMrq%XY^a>tB^QZ@ws)o4Uv|p|e#%G2?oJ9lv&IX+5qCN`-l?WxRS$@^&QkzPYu~otCn~vvNl(VxJ=zSo_W0G+M^+"
    "bhNElIOl!}S;i22=v%MTE!4T1PRvxHWp(B%<v`0-miyfn$dje84cd+!0H|bmPN2l(c{dvq^1<C?dy_7)C4SDZRS(lKQgXRyti4Y%"
    ")1BXhX&$mAW4~O8+FZ^8RTHASz3+ZlZij1cv#zVF2GWz)$;A=k8E{Ei@KmWw>?W)J-AZ1p#cJGh+@kSGbu*lVU3lcW8ZI=Z!ek}a"
    "*>I^?2=bwj*|VbiKi%<N_Y6+mE{ldc!C{NMn{Qb)R_1VJ2YTacFsde{E9GJ41K)3qb=ax2SHO%8P^mBa=j->vI*yewrn(ed3`-T7"
    "_`D{E<zzg0#=72##ot$!W_9r`VO0_lcJVHRj)?SVe8w!!C8k;9`zm+i>@AfJ`>rSh53*Za4B?8m9Ufi7><Y9K-utz&kZo7-2p%j|"
    "xG4w(7pGX1522~_1<Izn)EdmK0ne0&P*{v}QND!zTiw`NS<_YZw3sze<#h;GNkwU0!%$UapAsugII<f8b(i>G;KAh#i>2aH(bg#t"
    "*t<*{&zwv^iRV9@T93rlm{UjWtQjBj)Z$csh~|i7>Veyo^8C1YwA@Vp65;CMaA%C3UMHUY8H|?ZTtAbcAf%f7JeR9}m^4JTlV_`J"
    "9pA?+N5)L-qf7W<&J*DRDx{5HN>2w**u~7?hM)jx{(4==V$@u_f?|)x&^(F83A$h)GnPnR;Zi&D{9ytVQSfJHivKXjkr>wp{&9D1"
    "x%77}fbZJvRES(_BQ2btFDF0my}{?Tb&$*NZnec&6rBv@qv^8ReLlYgCWa+g?n#)f#)J!Hv0S4n78dU0Gvh%V;_g@()pgY=GhGa~"
    "*x`fBXmw-6Jl=|ls*kPruMzG~7U}c-D3a;g)p%MI2S_wQT@Sw+_}(8_Y4P>K5`jeT#o$rCbEY3ZKa#XLZe>ga+qrlyQ!-rPb>!=p"
    "F;Xsar0_P2fHhZk*LCgdeeYC>ia}7fO6o{i3yf8-rkxlI=(6<tt8Bd#7mO8jS$koXr(xu!i+GcDvVh2p5Mq^B164Fib?h(RJ7I=0"
    "x_cPYP4k3Z?T4J9%iQ4dbhRFsx4e%jkzQPw5JS1DD@nF6(=F#z*daSJ3y049^!&m~_RKI)XI5ocsgp&+SmrEH!Z#T;`NW-n@4T~>"
    "_1ol+$>%NG2=~Nwi^hm$cY@{4omo>_S*Ns6u4*T2h7H`2mXxT+$r877cqvi1GsOz8H2F?jL6LO^kreUKavv3z-)&{YbdBDz&OoNT"
    "=2xT0pXb?CY_@)`orrTaZ_eHRm35tkMYYplICa_yVLPuv-Efn_vp=sTv#4J=6j|Fvc9gaKVoaX1qyt(k#ny6FE(p-h_)mG;6#|5>"
    "fQH)Fy8eVU)v(eoPc3{`mpGpe-zx|B`{z<G!i2tVrDf!`5NAVq?qWo4I?n}((#23`sxCO>DWl3F;w9<WT)BY+d36g&y+w>yi{7$O"
    ";j(yxn{tW%Qdt?=Q3YIQn%c{y%TG{OW#>$&LON@bTe=aJbc1l0TjIQ9WwcGf&ff~@Dxj{~oexSkh$6WFyDnq4`!a^}q!U9JOFR(P"
    "WvznmJwsubR$U&RZ<9r#ARcAOdTH$H^u)bKabq1<+dZ+uNI^1G7pqr6cBy*Gd`iNdKj+)}$`#R(=PqKvli*glb`(t40i|rSM0}Z2"
    "!!HAW7%;NP=yCGHOSJrfC3T7Gcv#LvQ~9tuid<SA<PcplTaiCqGP#p~y}yTSa{KQn+$XN->Bwty@l3E`rF4@Si+yK_5b|_S%e7qe"
    "xR{owahLNHJQZIfK?ioRrF&S|f>}ke72OoV76vLtZ)P5Lv?bl^N7yJap~%CerPA*h^L0uxN`mvi%;yA1lqF`j>@i!sYK*g3>KvyZ"
    "d}6|-XCQxxWg%fr4_xPc5mL@{x~PYlKwWI}sm#cbBtKWHRKD01cajS(KFr8^C8O3;JHO777n4ts;ykc<I>GCM*d^WCAKs#-xez|N"
    "-E+rpw+!7`(A#n#?oDY=G&d58DOWoCl(Ci`=j3h;u9dEJy-#F7pXYO3Q02&5t-R8P3!gp(H=o2#?##P$fwl3uk#!FnANBTX1eO?7"
    "VO<A0SKhhxWxtnaN0_(SgCLD1CP)WQ3LZT#hE?ZS`WzA!PtG6_G!ZKCI^f!f+&^o8gi&$HQ@F*BJ{#req?CS8RLL2bNK&^Pak#Iy"
    "s77HeE2(d&;RqO|xh_6PI90!}D#+G_>U>hfu~e7tTHZHXdSEKgwzXlXal5UbnW=CXZ@Vp$%M!WU*A<d7-n$lc$6PudS98GcLE18Z"
    "8Ltev(*C&$@FI%CMbS|A)iu!sb=v{T_^zS);uan&V_n>ECsUomKb~KCqEM&sPVB2O*jBb^;;p4b$u-^7@Tqc1$Aa*iEfLq4Bu7{z"
    "si2^nSTI2q_l4WgmIzvq2sz-fGUl$7&JQIbt+xUnu&t*;r96pbJQMfKARC>Gl;SdU!k|E0+5=`vgmEI47a2SHwqpk`mkK7s<z=5>"
    "hQ0161L%BlDjqCjnKqS9IQhYSYchA7@F8V3$_i?7s3p7YOu<H4TM_yb@GJ?#9KL0RBJaMd%ao5AmWGA_uUv&Y+Ql#=1UyE}I9HK)"
    "&<W}&S$LmSgciB9sIV0Ob+B})O0Xk)@0QPp+I4kl_*S&BKkFQcCBasNs=KhEuy%u{M|^{(&lE-Yw1j0~uN})H7S`?kL{ZA+Ln#Vv"
    "?QJcmaXomxSybAoKVi9{yn>*sM$$6k5}DXM$8IEu3p<ZzW6Xp(d+uFWZ-=0FzZO|BFM%Z%4b*P%><epkxVv;6XgAr+C;aue1U+`="
    "%_1zZ7=diAi>vM|$0D%JM6$Ay?e0;E-ZsMVam%g3k~3Kq_!{L>?nXhK971c9OT5=9vHv)>rV=pV1)Q6?&BU>ZN_byzo5`t9c_DRb"
    "A(3CAf_fsi9pQ|ws3{p)G_XF9BgLH8XU!-WR@5`G;8>BK{I(<Kw=+WuOK#;Ua2d{ujN(gd#z&%`Nh44q!>7?%*H3KYEl1;RLAg%a"
    "j7I*lm1xEY7|&n4lePk9WND9r;4U8tc!ph!ghtCwZVyX>O4Sa_K)}!^Tnq()T@IlX6Eob9)y5S?SrXksEWHAj_yksDzj&m%X~^jP"
    "Q)ecZK4{)o&(ZJZ?K!pAzj8zsniPUoWy4`-xsIU}hDtSnaKo!G#IA6)IKZ3e;H3`BWd^COw0cr_XU(s)6I8TM`(i;)??M?&G~l`#"
    ")aA+rf|UUSe&=F-)rXrdDyf2=7oV6ym{rcE>%k#`#I)<#VU>`jDrP;_5B=l36Z4UNC_jcb?UxG~QlacfuQ44yj!^nrMFeiW*8LjG"
    "ub0o;g<1Hz6_=R7n0UDy>r5i5@kv$CtUY12ktG4&<zijZ1=(K3_XxWd2FuUhO1eGnW7Yk2=?y;a>Nv0zTP3OXA9aM4$Az_ZZ)FhT"
    "lS*%xDP=IfrBZ}Q?8lz);QGXI3*QRLd&b*nir-gx3i106LYTbjPI_MQgR#Qv5q4m4!}zG$2c=M#Y{JDaZ~K|9akUO7#UUG@VjU<("
    "tyk@yYgKoYkJn5Q-+EABcwLZ=wXJW3C}0<iqe!U$30BJ9Dg95V+D&#YJ$);fqxn`i7uLK9D_lcG!xhc}NB{G<^40_PP)Qgdj^Co="
    "6wf_8WKp<P#W$H<qLm&dbXBkwzYGCIw|qII;rk`RdLCNy;{YTSKshb~fC45iOiy?Vun{}F>OBC*X#rWt-s#7{4;|;A60Rd-B>+SC"
    "))~1-Nx&~PyclA~anTYm*2h&wkk9O5aIVMUU|=;bhBL!)_!!bEUJU=XbCaOsdmW<)e}Ln}q438G_!Xj$R3S{O5b#R?j$;~O|3BM>"
    "Lk^x_F)!))Bjx<_=U@IQ8jWg_Jp#t%ttBPLYtBQ@%e{k-oB4*|Xx_khCFc^S|E6FVevjeV<BsijICuE^B&K+>@s=gKzo5gDP!{wS"
    "t9npaOO|Baz`mmRynOWB-;DXAt|eK6QK{ZLIE`01lbvawULUTIg5b^2POR(~*cD@>%=vbjG_I+5&2aWuFxJBbTEcKNL}s8EH`JfM"
    "X-W-1R}W>N0ExPI!4t)S$ifO8UUcbF0uI)eR<ORHBa?efeXQOb>aXVSpDS>gSob6Yot-M#nD;INqwThNSPA<^@WV~X{So`?CTp80"
    "-3SYBJ5XA<&pex5=|l308rKoSyzgp+)zS*mHOL8O=^NBUI_Rf-qfvzAx`d1^HyQ;2$IY(9>|YmjL)KB(QEtcp6LEgL#!^*rwBCcL"
    ")ci;%&pZeYLp<QLZ~J=rkw+od+$9dOM6!z?Fd+q8#&>Hx1*w!Q{mQ7ztF<)pj#Dc8`}pkw{G+wa$a1)@w)rHX)mTbW#PhDJjV6Aw"
    "8QNxqKBB2qkK4jOX&deGG=%qq_0JOy2)1HCS-#|iqu<vWjS%((DabWtQ>(F5wxgy}5d}FQ?{GN!QWMnRdoueLq-?bF1e@(7iGsvo"
    "X75Ves}Wb5EM!s{TqSM#`igv;%g)}^j$94%NMi73T4t1eq`<IqINd$2A7)L>8eMN0k9?8;8NK)0?6HJQnZ(k;(+T2Y8W`8ec=n`|"
    "S7=7)-fyIQH*8o+KY)_n;$T5ZTNn2TzxJX~$D~tDt&lzBHOXJiiVp-s>K9bR_gh|-&dJY*xA~JeXz|G9$UjPcGvJWaXE`&K^@+c~"
    "TMcZH#{oukSuqIvz>>sJk-2u+nn70|SvxA~C`SyKxv)R4^AM2#^}dqsKvr67s@#sL;y3S}UJyF-3sB1GMsA|El2z`m+>#uFr@W#o"
    "vgJ-IH{q*m&4h8=8Oz;>rCDr3fba0MvQt>fP+`TMKqF|y5ERE&lvLC=xUbi6Wiip`>T_5~=44HCz$_JI?Ah~19Q?u=O_hE_K_T<o"
    "Ovw2%mgN)F*0rpJH9rNpBs?DlLajATbW67;O21z_H;)ntu=Q$isG8yjc+*+WCA_b}JFRY*i$Aktd*ZYW8#1|<_p^I}<p9R%xb65n"
    "+ap7NmlnbA(t7|DeV!EYVu)ZKkBHjzyCEw-G2a(&?|vier^zXfXT%D5>`Av`$6s%E%#qDHtj#7BICreAKuBjjuSz`kre+zL?$EqJ"
    "abH+@Sr&DrBU}bnbrvLhycm~3z<8m39AMEkf5m3=Qixr;STEPlSyk_1R3Q$y#M*H2WA1(Woao3)j_39P4kxtZc}Kc%(_M@+CXXTE"
    "S)xsR$}=v${@x_|tP+iF7ptP)i8sT%hTgiPt1{(l7vR(57w+g1Me$tTZH6P6Y46(*YT^%ygZBp^J&@;wmX;~bt)a??Yy4Ft;J3$|"
    "e(wMi#4xI27eg5RctcqbJ8>CHZW7ifh2dG&LIMcQLPNzS*9>C>tNq3pv1%Vc#yPmqxbaH)CH{1;H-6?nzHz`4Y&vN+l7D#Fgq;kh"
    ";;eKh=_Yn^5MrtAX$4U39Jp>xG3o<8lL6P{c<0wEYfD)@4TspnEk8b(49DGwCC;$=mk#Tpqo1}w`0<sGVR-Q(HU8!sYf&NJ+EJ4h"
    "yU>37^E*Ic+~v%prsw+IiX$)k{k3O-SBUI-v@cJ`!$SWV+fSMZ;h7>jz3#Dpe+0Bm?vv?1{LTiJJG2w`5)**f1GOP_>~y>}?rGU1"
    "{JQal<B)W~_6(^gbix^6aC-<(f2$1L!^y6n((37eSc|uN%pz|$Tc(W<_{k9>;eGy!$$!&&BT)U41=MM}+XHD|?!+!qGKW{8-8SOM"
    "Q|h!YGr7C^{k>%T84q|W_24}(EVD7p%mJ5~-*A8LExfs9C9v(89H1GJ9q_67d18m~u|J3W&EybGL;k!W-CW6)#fbYnu|ve~c)feH"
    "!;~%^i3>eu+Rp>tc{d>>#$#rr+HB|7V5CBQwnC@ayZ0JL<9r%nbl;RnTV>D-T?;q4U2l6V@+-n6y^yd&c4pRri?BIxkKNxC3?MsB"
    "(Lk*0#)Q#vh#vhnD{hB3QZg?a1bNLNz5S*%wx0_sxy3Wk{_cX%{UwAupD(E8UF(y1lLDr<x(FZi?Dsr|{w^oMz%x-pq?)=jzw>vr"
    "4erFLo)B_*+aZK{A=Q058IKHS;52mgx0Gk>-u3Wo3GLW@+6$v$mTsOh>|Uv{<iOy(W#N6El|uePpHaEvTZ>sR?kpk7>+UyRSx%6J"
    "D6c8SV}r#cw6~pRHN5}(4)Pv8Et#2&XYjC@Qr0o0m}kY<EaIUNs;4{b&)e=1DCrbd7*~Jn@!L*3(-yDU#c|%;6j&I0w3645rmV59"
    "cot@_@{=!nl48wPx6fEde*2Rq$R9T|JV7>w{>Yz4K402p#$G#kgdSWbN|GC_Pi1#Aq3}L&u{I>qRpw%@p>{q3DDF-#=hx<)dGz>7"
    "CLFrP#W}LEk%6R+tz;nT#W<{*1GhWF(Cz;+#>u`(yU>MjZ}LXg(`qN1?2X&<zP_Db0z(4PR!nSor)}_!vd<DrX+4lx!_|-nqjqe+"
    ")${U*VuY0T^%y8gFV!j&FHSjG4n}0zi3f=ohxC@LuQa6R<nu#%%Ylfi;iQnv403T92{+~d*r`~`Q2JaF%yB)yT1?TS$5+~<PR-%o"
    "vSfIBhv?-Bx$OPAi?yAbVR`jnI}#SyovfqSu?xkZy3~vhyAHK>f@fN|w*0(OWTF(6IzuXiAJeRR2g^L9E!DCUAnwc~!5W7(=bkDW"
    "$th_M37@Y^FBoK*_UuNqBOSq%afT84p`BPs+VuQLN!V`0Jef$lSt2gmxFH$%eI9Atr)&No_xR8LPYq%d$MEeNAsi<~GLN&;5kIcP"
    "g#qZGeFWW^R`5Xv1*v=o!r|^-EahbU<h}avpejXx`Y%bwyD1Aa9;I8`xU!tWK<&4Z7#3X_95gw7Wvm4ZlV{@hFyL|QIA)Vi&cVe6"
    "mzarJVcG;KYAP@3lDV<x#6n6_j%iZd*j*D-crkrrywAgMuTFw|f|M^Xi_RMv1F`f;R!_eo{`~S*qlceJyi#&S%0GtK_ku;$>vb$p"
    "0{qN)DqPGSssryi<q)xRF`IWvav6S&3f<vl>2C1IT}F%_rVJ<dL;dY!TeQoVvdyQ2yy_h>Qn-1S`uBZgtXGEqzj;~z1}Pb){2x8c"
    "@AjTD@;QGk^SoT#!wM)LpR?gIDUFUH^E-IX^=m^&I8Mn*W$LZWcE81B3+Xt+$u1`Sed+o>8F!`fgs+jQ#^SxATpq$s^~oJ1sscP?"
    "UeI?So_tiV@c<gC<@lm%D2;R%e2fe^KO9dRNL%Adbn3p<l#kHU9bSL+8)c<$Vv0t+lMesml$2Y>F7!y)8Stnv{TBiNZYmn~=H#lv"
    "vu7-a{s;M|^!6}VeE_Rrdr}sQ(YuHM^FG}Y1o4He^*v+?q*rIaxA!Z!pArT|dCriTi^w%8QIgX@VF@p6HD!&0BG610Ya5yg)6bPe"
    "O1-bBBDl~4^>WjBPZK&%zBl1_<z~29-ONCI+?j($&SAwYr{Q_L&C7e=?&Ul2^I6jPPXFO_j8r1o+l}=mhRf;-t8_Y_pSx%53eMm="
    ">=cY7(9XQHlmxS;Qt{r;cl4M3fF_7#CuiX_Vtqg4*=M35E4XX;H$5^_HyzZTBc+47kAKOp{!V6uAGb0q_UvsZR^EP8W_9LLi3$!~"
    "0Xue!I^Ngah2>OFRbt29yk$m^@$0q|s~8XSr@5@jw`(i&nF{-TWoA6@W@D+k>n_VAYEs_Pr`oQnsI)S2;T5}fZV0%}akiP>)rIba"
    "U2XkY`E3}DtSfPJ-~Pj{j>jx<QjcvYB13zP-m&U3H1C+HjJ0Cy-70@!7lem4&6&?MocsJ8-j`l;l=gehUS@*(ZkF#UNtiJi3}e_C"
    "oMQM-o^PZp-YKu$(=)7J&C0irE7hq&mG;ivgWf(lYh7vI)+Kj9>r%i-eR^hwBDko>*PUw(?#*2Uo*`x3EC`=BhM>~TrH0{LgFqYs"
    "lNeuEFka;mMD$_6W5gFytJ8f!2`kSaG~odwqxVg7h&287O;)>X@cMmU`FY)V%=3MD9F9*sjz9Lxe%`I8fCbuLKw8(gY2DZ%v$vb)"
    "*UuGYr*_pD;p=Yuef?E($K2smLHAor0GWI*Mr!h#Ns`a!Oq1R2+@O>mf!n30^V`3a?sri@7Wyq$@N&@sBip$#7xCt<JSQew|6u%H"
    "#=^FHOulYxgFBy>P}0jt&kL)6;gSsa{j2;zc;EB&K4LkrgRD8>aGakjyqz5r!h6<5s33gZK9Mif`J45;O~S9N+--l=<BA$akg?M{"
    "tNW4PCXXgouW+(_W-skd7fS3hDB)}F!NDXXmf^ygmiRt=S<RLft;5g0i>sL&ftz3dpzdH=2x9>wf3^4rWz=`w2k@4j0kz8?iL7lO"
    "=1no2o5=CK8oP^@GkvxnXLru?c)#v)U7VAW0%*JIK_l%^cL*xX0ujeAq^D0elUBHfGgF%TJce|iuW3(E<I~NxF`>A1X!Q%D_=1ai"
    "K_As`xN=DgM19nKJ;IOs)mGoxxt#965WlWBXUl}IMW0X7>-8H#%`qxGoxgYOkkG&1i6C>kYaqF5zs2cCOq1U0Ax<IeJ@_mA$gB>h"
    "aPK6#>2<p`!1=#BoFV-F>xM9KAi-5(0c3@?6WM+ET9Z&5$4)Mg)NbJoSc`694wNbGGLtf=Yq#41syKD0wB_&Z<`CX@MIlgSj{zEy"
    "fM0&tB#+W%z&O!fsnFk-sC4_}hLL{|*&%<nuzh_hKO=K%p}oYVGuDu}-{iLwhjV@7x%~2CS>P|6{{e!JljZ9oc#^@|L*!yR1uE|a"
    "`?$c=>7T>Dq)TRrgSmuy<d0_U5~si==?m>8?H#tu`9Z&T4hfP<r<@>`KSzB3WvjvV`57qG?>mK6SPt6iZr6h6L9r-lYsr@1$WXSQ"
    "WZekACoaip%u^DEcaJPs_v-^vR$Lk8pY@RGnb4gAJN*7DvhVhZNWI%9EVj4LHsj0->J5<o`t_v%TX!)>IHHqFm-|N?%>8K43A<yE"
    "H??~O`>3hpiOGx@KYLOL%ezQ;W$8iksiYMd*4o7BxEPFEO~Rv#9Z~z%?V7PzVoVCv#a$v{16k0!tFcjdGDba_UR)rCSi&wg`jd*W"
    "^~Z~gqbuu*Kdwb>t}8qFalZ@<lfNBPt@K8`GhBK{&H8k*%-7h@nVuPXA^5mFFeqc#4Ginx-buu?4&*ky>}oz)g88$nzWgJ)b59SI"
    "gG+V20><&X7&n~OiWQS?A*|59clXLA=csPIbGlZ|c<24FS&VBZ14h8$&_eyAla^RmJ3?4nVzHRm%I~)^XT9o5Z#X!YhweB$35I;U"
    "%&+6{1bxTQ6tu)xd}C+YXQ3;bnyKKh<(N!>P1$;0H!iVkh<d**tzkT0cD1|Lxt%=Cl&w6?&xz-Zo71x-eA`nULFgGhKn4wj$F*ju"
    "PDJRQxXt{0Pjx4{%)s&EE*G><{9v&q-s{v7-Mj|G^JJ_^-93$2vX{-@)Jn<PA6|cNuJc9Adj4#-d+YLMQ??S3PAlR_-Jax&6n+lg"
    "(6iq2wu-~KPTBbCt4aiOcrlnmpC-7zcAG}kUX!P-hsevp&HADq^Lq8HsC-}k<u%@I?}g9xPpsRNI9iUH?A2^+R_vinVNE}6))BEF"
    "q%}ftD8B_RSE_!=cWqz0e7D{;U&rh_7WCHhwAXNg$%({^%vN74tqXH9nZY%368E056^3QRLZ0mH>NC&DkGGP#Ypmxe#R_vF*k-Mf"
    "e{o3n+gVce{-EY{64p)1QlYY6l5O<o<LbQdzU}INS02G&DN~Jrg-+dk(g*A5Y=piO#0s<CNx~%_3YW{I$@?zXm}&g#eSYEiJuH^$"
    "-3B%`EFqS}Dq|&_*em0ei{SeAEVgQWD_6vOUsz`)jOTmK?|FLiZ{P`WQ+99~tTqR+2<^AO%bld89;_66aYd328%9tz)%r**vn-if"
    "C#y3jE7}^rtZ!3}MA8RAkq`Cep<QLb>uXW3rl%0ESXKIGy96+(1FLJ~pv-i@@3F4d1cmoqg(iwMJCg2QgA38>0^-6dI4-<W@}P@v"
    "?^m)$?RRTYAn86=@~yEDJ$aqSb%nyuZ<j1)uP)$|@>np&yo5gRyan0t`!AoF+b7l{VAM8upF6)2ChbQmhuGbpcl_l)|DXTzfBn~g"
    "{mVc6+h6|U^Ot}4C-Mhx)$pz(`qm70-OUowLUD8PtSh2-(-s$}EfKvENwEU!1uC*LQEy!ZgI*-3vbQ#Rk^c&QSK<q_$@y~mNktI;"
    "e)-{|D;vXi5Y>$6-3>)_6_em=2o>K&9o{}|LR$&V_$0nfy_Ay>dU5RDI~K*4hi^lwKs))pesM)%y%@C7yEATP=@%)AAc9vD@hE}^"
    "O-f)fQy+M@Q-sBlj1$(I<1)f}toS*uOd3I)gnCNcT~9_ePV7t1i@5;pW}K=2<xjSu8V3G^t@u1Wq4<GntKnCF{!Sh0+(L)tpJH>W"
    "+tPk%W4HdDd#Y)$b;O=tvUb~6I1qgD(UUc`{TOdcW5OZSTez|+pAk;$GkZcazGQ}@`@Ho0R`FbMY%PtHBPj`mk<K)lm1cIO<y&cX"
    "R$9K5X5D@IEho*#N%L_|K&9X<%sw>&=#k15lDQEdd{n+A&DHt-=F;OvEIqw{q_>O_pJZE2zjGF<@3+h}!ntC<Y1Y+NL;j)E6K7ZX"
    "i{h%3HGgTVDhu)5Q(6Z^E2*c-Q>SS2_+)+JilK1&Me$pNN_<k;Nlx6E1@uU3ws!bk`LSjoqkc<^186;=9Z^re+F^EXk2m%z(gp-e"
    "xuX-iO>=Wnucs&UO&MA|L?{B~PS^OQP0m3jOb^<0jr3<nRKj(mrj~xzB$|fXrzK+3xIcpcoj)RfMLa+#f%x6#K+f-;PTblpO?f->"
    "mp1Vo-&-3F`Fgs?o!v)IXr>2aw>@!0{d<G-bl7_O?!FTfw&Pl=t)}1EwfgHVBONGY>?zJ+(NkNv1rQNdWP!)Uq7>1%Y~>e(ldiV#"
    "E9mLX1n#&C`iXa5=Lwa4K7w!R4?*}2I-Vp1G<~<puKr_cM*92_Y3i8a<`^6-L0qW$w1nb9@n@Q+wG&!#)<9`B+bhi|4y%5LaT%qR"
    "7~iyhmN=eS;up@eG1R84+T**YntE#SM9dzhXU2(};4S$jGj6FlcWg?Z#SVp9JV$pR9$KPwbES{mzceYY^LIxp-BK&vQY-O{YNI#w"
    "^L@XhD|VH*MOIo8wXvgbGPDwRw-Pt8((V<aQ*V!ZZ6&eo_UX4I8it%te#<Psv~jrO`$Vn8rL37|Fs+5!*wYU#WhIigc3jkTerZy6"
    ">F-6|i4EUzDR#>!&H_YvaTmMB*=3s(PJdrRJIyD&&i$5j^={mZddrXbJc*v1C(^of*QtrAS)cD&IB6E(z2S}$(Nr6I`tfn6#U(yH"
    "PT@(c@aZc|)0rcocr~0EN!*FtH(nqv<0K9QpDFI-B*sO*6N>A1Kfxarx8_NA@7Xh<{AAq3C*8~E`?^2jB_#;9C5gNx2(R%s-dm)o"
    "^fTvm&j~0I#OH)sd{Ex`xNZ1%c#I7+AKVvTK_XJ{vP*axSxRqP3(O&$LLcY%jcg<mY-&l>w$tx+VDWFC8p|cYJ&a&cbYP4FSa+cw"
    "Hx5$b3GF9-)rO=X6n7X-`9)DpqqY`*)&lYHgU}y3Nas}t9>ry}@T5lB(igNq?)_vRv6nIv>R}G=jAiwP+NHFpL7{Qm;&>kaZT*Xe"
    "^MqNt-TQ?jE-D3YDFtFLGj1U$I*i=MHS@-yk`Gm&-Kjs?v;g;amzf^nX&5Ti(}*378g~&`%ZuVij`)#?v3JvmUpdkg-;tONYEc54"
    "EskyWlG@^a1V4LGoM*MUpvd=nt+ckQ$JI^0EqNEDcj|XSdh({>jbo~jCe*9~tusBCHK!4{$1JV;rzd_%YYD^$TYAOm34MP@?~y9>"
    "NHBVq!8su#wYB)O7KF<5jy2Oy;~GG4yeQtDYHR6tEeMtIE#RH?+nEUSdg41#OVq^ZiT%!W5!^o0t?cVP4IVcyPzgk(Byv*%CAvMd"
    "dq3lC|NPg#{Ko<V3+dJ8hon}2I&ADJ{OxD(ibIO=pp?vuLRTR-A!-c;1(I_uqdJcfs~9P7d8`VLvc4{R$&}G4A+1afC*(}4o5?C7"
    "dZKQBDqS~%S>+jv_`_yh)sTt%4QY!y|KSLG6qAsvE#iiv8<1mo3PN-ua=guszT1VaZ?YXn2Q5@ea2bWy#5$st#|S2FTa)9@-l=N}"
    "Lpd<3&V*8%laBo9QVB2sY*+)T(O#w?`kv8y4Qv%yd-<>(&%Y6_ujS+x3B7&Vu=?KTt3_pq5P1IO0E@rAYUHR05rSx@H-OJlUY%VN"
    "8WBPHp~H>4oW}$<@~RSCuRvO9!GGmKgO?Ci+MMPq8R%yVT=Q8`GF4Hd*Zs9jg|@#hzoF_c5`*^+dMLOSZ9}25FY1x`8)Dq>yCe}R"
    "UiGzU9fiuii2XwjQ6MYqE~;=+qMUeYloJm*jhz_tBvDEtphU?r&-5hTZWJ|eyGPk_p9D%U9`0bH-7sjV(h|Bif)Vh<If;|i;~e+M"
    "d>cXJ;L+s@t6td4ZdKY(5rb5vFv2l7(q%=!eORL^Pk}hx_vuIwynm;IbhFJw1TlOj9qQci;2N!P06TW5f>Ck&mCFIsx-!`aF*moV"
    "#x8r@^i)hc2y2I}jJGMy9(yZM5P=nTGI?JW5gZBB;G%$>@<rAEKtGheXa~zMiHTB*ort(>B&*a_*0}ao_$7l4_+IP(dbCN+)f0*q"
    "3!-PmC$+o2bec19LO><_?jebXBhaJbejRNqjO<CI^P-n`SL!rKC_57Fi{2;K3H$U>AO}1Qj9wr{^ku^og#zb;6%88x8JK9J@HUi|"
    "d7OTuCKSijMjRJv9$wVK%lQE<6sysL2$y(xN5M#a5jrUejrin}5qgHHMR{6HJD=R@C9KvHg|r7JtG9$?N^gOjJuP~X(6DY)6AI@7"
    "McH*eX>;eX#*lT-@haOvj4Jvzj6{X$dqNn=sqqDjFc6Zn!AoUp1T#EWO9DNi=uc4fWN+bq#~>9HKsT`(hg>zW=yS%YtaAka1w~N2"
    "gyVu9(MxbDxpCBy7DCLX>R!ByL(UT#Duw<)L)BCd<Q-&l<tgx?s?PEH{Y9`<Mq>qDmPoHgWPyuCjLTLd%9RuyChnO`@l!_q6Zw9k"
    "Cet`G)#AX#bil}Sts>c|#~YDKb`(^(nGw|*4ED>Vv=@pm#VSOq%YjnSJJ`~fs*zi0LdI<hO7aOnVIe;YLFt4N^L_=8%g>{<RVY=z"
    "RAieaw}fi?BFI-oN%K+Zfrz>CRMH6fYk~%J1Sg9gJubSdN1Y(@5NYGh8n?-$cQMfmRG}<wt`RpOd|kbH-{T++jT}Q0;<#S>M^!I8"
    "ZzYgoqxV2u)MK9=uBNI!Gb4(J7HJ%f-V3m*;@LT&twNG8>i5)Q^J&cdoLJzat{IAmx%%dNy|>`j*5oAs$6$pa0I8NaDgoN}`~?ci"
    "3MW`Ws!lW)CEO=&1vtue*Gfk`x7<fg$khTxlLT=hXLf&O_Xw;T*ip!5YVZ-}V7dxaiCP5Y#?uvz>ORW_oTBz&vP^bxcvR&j)E}49"
    "0yW>{#)vxWJtCdVmv6Bi#DsvU_~9Y1Z@?Zpft4_rSnv_NA&t_G73$$*C7Z%iM>iSVKx+zEba)%@wHe}9B*nsu=Asd9Sh%^?$F&T?"
    "tqM2vdJ}=X-{9DaSCcWLIz)Nn5tdORP#9|q(|0G6llyi#f~)KeZ+%g9G-c@jU9Y-&U;`Z}3314NMmuN=z^5w{P{|M0I1A7S$l0H0"
    "Ml^!2kS7Q}`TazlkX(fEH@+J2VDi%4$%RO5lw*?#@%|3|%;?ZKPI9K9Dm)50&$*JT|85bCC}vQZ%^qkb5b6mf@r1s_Nw=?3<0r~E"
    "$p@6uml3}VANmB*o?NEbMY@&NWU}dj_qr&49o##0>pf8wPa!}k`Krlu*psnvBxB+F&C78_lWu9rtFWwuW;Ag^=fJ=3pO_GSNpb-`"
    "(H)A<=|}NFx*+Q!PA;T)X-$5x<d;uLFAE+z5BJ}SO^*ySv1v!|1bXEPCC{U0MjaH9U5)>i8**?KdS-OmloN0dyt)x12v%%s$$7X3"
    "3u4#i1jAn>xSc4#5Y_09yd@|kk?16O#(nY~&<$&7ph1#hPP{+x5#Mb~wfewuQLIEBY8Q<qs$uKs9)jE=P){I_1(%?@^b7bxFm+-g"
    "iNx^DaM_UIlazx8clz0J#lab*Ht?dN&uSY%?D=l<Y~cMRFu1kFC+m*fr%KIH)@+fZEfL6D0dw&r_wTc!o3>F8ml0q7lt4%>idQ*&"
    "7xV@=M;n!JqY=o7`h*Qj&bP*wX-YIdnywaC8tjgC0ozJ&7QbkxCs*pF<^8g;3W+P1y{g2mO&(oC_3tRo)$o#v+ufp9*k_OzH8$9G"
    "{j-{e2E&?m9ppa$5UA~h#8Adf4`%bW&GfsS_9q1jMZ>%r)l_EIGXq;kYVxvC5OKUv*mvN;i>-Vm>@5TUntjgn2(fi`E-%4CL+A3H"
    "9M5+O({XI=48|2kQMn>p(0DWWY9^=iSz_3iT**&RYPB5|_Uz<D`<+z#h{U>RMaCMZz=_{VK#-VJ?-884qqI0fWOOmi9gTZ32z6R6"
    "WY0@zMC~;^q~$I>!)-;QK%G%LZZt#88|@J_Y0iaqFv*PMur?VAb<)q0zc8=L5jBt~!C_@QtOspIJAhFQmK_>El3_t$2F+-P|DRHZ"
    "<84BiSA}!Jh+;INWfUK$)q!``PH}}F6t8<3Rmf_L$TIX9S+SP5JfRvtmTf)W{eNCSl1Q_rSe6}(Go{7YOhz9WojWw%H&TmW)UFPj"
    "PHbRGaKGrxFpS4-J)ADS%m{K<(9dW(c?}Br+w`p~UQH#^Ahq!m5Rm-UW)1-tp6}?$*woC+{MOboyQGUBw?j?0yELkG{L*&Wu1Lrk"
    "ncO1#RO5PHRKtU4avxtrzJ@(gvAK1>2hBd0utk?i(h~+gwV=)|Nu8^`i;LGN+Tj=i+QSW^gUZO%TWc^7YPPAAChkjDdQKaJSEMd8"
    "Q1KL1r40f-&P6po$+nYz=gVzhTPWO?RkRbAnY1`38b<Xal6$PcjOsb(y8)pyik6rAJN5%<P%bYe+H4vu`#oKz(%jUQ!j4mLZ2cu7"
    "ImbN5d$!j9iLj@rvw$w;D<sM}j#>)1P9fGg;JW577Ycf#5;b2rmaESg=cTar9rr2}Ikzp6U=FPBI57MA;MM6~PgjgmsFoP|-Q$Jk"
    "U!jv;qX~}=J#zNx8O5ud*PRplo!B<QL^DdPCO@FMBflZ!p<rkuMahg79p358;Cfb3kf&My$xfy{IiQMpD9JgsrT2}b2Ljd8L}8yL"
    "sq9AHrg&Ls4n#<a)|GMe^;FZ;6lQA_DPliqAUjPOoz|y*7;`J|6_RXc^i_cEP1HtcMMwC#{f-{k5IV-M5-;>Av&a0|cDaicb&+hf"
    "*)1xxPSiG*oq~fIzcAyq;xkfvTs20*%C1mmLL)3xje4m1M0cT@V%zyM7bLx!Jvr+JYoNgn>Oel$gZOrvdiYh38yR|hKS&?iAcQ?9"
    "NKem62^B_6sGy;bs1mIshQ+h3#Jr;>vbZ*CtQ>#0BjvN+g9Sqyu<~j@QIhLDUt_i;MK1)Q7B97%-<rSEHFhG|Pm$5BM!|we4xcq$"
    "7w(0<w$z%!uG)x6GALW-CvQK=@l659K`;;~$*DhOAL;R^@E&+Z6g8eCYNVI_LA(iiI7i5_=J?#4GNmQd(}OW1h<oG<lFdMwSK@V|"
    "&E4q>t-#v&=~0cZz=s~Ah&3y7CzQ4NBsRar^6cm+U-tOXX1@2tH&ooK&IQ=RGLXr9qTSFQ{wX@Ao_Ka?NGU=5*Q7N1okySjU^sKw"
    "Iy2g&v+<-eB{SL+Bi48}{WUvnmDW?Nd5^S$NWJzLw80?yrzNCJaA|BK<=651{=G2LzY*X$qn@4am_~8r>x3w6`o@;OA1v7t$Y`dY"
    "MI+gcRDZXOqTz~dJG%N_6zxju#2{-r1*<&K?g>S(;!-b0adYxkPi=8Ct>lTjlD&irqF&NPv(iPwC||cl(+wBdQNC%^Jw`yS5pPtY"
    "9p5J>I0lyO9fFlToh5cs;+iO~Z2ZkAvk>uIQZRJ?HBLFC@+l$950x!HTi#DkKXTL(J+1jLOwa15{%n%T%Rl>0|C5sXxTBo#C(=7b"
    "()F0|$8F!ktt}2$X-A?D#6^h@>5(e%cShgeGEZ`VP1ecvl%H)f0Q+~}Ve}=1%J&pTpW3uZ{kt2r9D6#6lAOAKwmov5|It&Dhfcbb"
    "6}4Pa)N%|=E-_|VL9`4(j1TJAoN>aDI*_8aLXpE6LRx)y(qlmF9r9O{a!Jv~Jw+n-6s25Zo8~6n`|k2PO1Xqs<es9GLyJ23(aTOg"
    "(u`78*zAsO0eeSsut|pXWMp4b*d`q;_~3ccG(K^P8GLILC5D}n*4#mV$G^t(UN?9(1*FzE0zN78F?%Tq{UB?8Ai6^QY<W9PKe}nn"
    "lHbG=c|;^KGfKVEbDM*8CpXqF-WGEw_mbUyw#nb!zw@r>@x8l87m!UcOmQpma@iw}kiRqfo`&;8KJcUuKXjalB*ag`IYuY5#BaHM"
    "e#Iu16j|6q%wbQ_i1*OAOZ>*j{r`zZtV;J-;bo|FeD5x6wk3{;VALAP`XvN^uoB&!jCMc@JexO{&xls5(PQw3(Fry(YL`^3xkVK!"
    "tx7Y6af}`VH)1?Qp}Q7heKe{G{zxbRFkt%GP6)Twikt=keCU}#1ec}|HI_XDF^#_;*R`TyaHq_hjPf#CL082nFOvTnTWXAk0p~3M"
    "E1`nOW=Uuyw1OUhi24LRNn1O6Y4QFtqC!pgUJEKZumUw@_?YRojN@`7Zcgz*#m)Tp(|E+cQ<@O5!bzMwkSmNLYkw&4otQ*LD0cru"
    "G53_1m_Zb#g^TGTTrj${BIR0%nI<XXwyUud<!opngj$1SN+YB8Gf*jpA}NqR1#B}{#r!QMJ4Kr_W=WxRJrb}Hi6?Z!4q%EB1xUa}"
    "J+MZj$0?y&!ze~iF<N~`tHwq6T@O}`8;Nuh!o3nCY6l{vXe02>ibSf6A(~O^xT5aWh{0Mx_3D74)f1{=%y40IAkz35l{9l~)4TyW"
    "?xTh2qSs`NV1~FO^EB=57$x_dAtI@&??|;2$kgJ`6uZ<Sm3$a!7=yNC=>CdpYBA!Hj-)B3YDM2dg>!9qc!g*vIe8#Ws+)TB6k+&K"
    "N^x3C4rPj|SMB=OS8^u|=4p6N+E|S^b2)|~i@M`D*7cW$kwHa%kng_4^g2y$pvWy>qFX?dz5O+pUG#cqCl|6NKNvF?GEIZM2s(Ym"
    "KJbS|X`FbWw|S3fIhX?WlonkG<%Cdba!h>DNM`>rQXI;TrgbAEI!_LaF<MXn2Id%}rRqEkP+2`V)fto!B|vAm6%!L(gqNMLZmP?K"
    "sk-QW!*0=qZqFFKBJ{rQBsVpq9Uolx+mO?tM%OQa_m0&<Yt^H+QcDACK^?K+%S9_J4fLb6#~cjy%!+Y?4f8LxW{+WnG~lYt&q|1v"
    "vmMRALMH$!?pI7pF0g{3jxh&wMtiCd+;vp`u0<A6vD8U(o{}@TMtSsq<Ihw&rbizquqev#02W0aPe7_HPan4xQHhNGpOvFU7@D>|"
    "Vr~dUWwWiOVD1|Ec|W;RFY1%;h%|ikBnU77y+s4DQS^_XkkDi5q>EzEd5zpHyEIDS=`FZaF@vT+ypouBlYPu5^?`gA8VI(Zh72vr"
    "NS=B|oD;=<z=*Fro6(G_Hf1W<zqDzpCqI6~?44XBwJAmBZ*A@e@)KDU@b4p~^&C-P;?z(D*jvoK!S_*>t~MqEkTyF`H#OFrQp#FF"
    "P?3%#p%HN`GiC+RNxI*|m>nFgTB4j*qnM_=7UTSAsxnt?==oLfK6z29t;X~iUu~LgDkiJsxDh0znlcO4^`pt7A=A@Vi1Uuw&dhHm"
    "QSJUp!8tw5A}T+c$6}kDCC4vq!~MhrF^uS#E4o>dj54I-tIfWDh+JqXszDwWPYOAB_AhPIzKHM5!?qK{7)lIIAc{@bTkX9>dk6s5"
    "y^Q-&z9qP%$#EBiaI6@0U03p+mum?^2jwCH_CZ0vxX)*bu9%TCvRh+`u8VkZ#6EgW;S*^jaszyVt70YBx<X!dyY1HqT8s>!S6)wU"
    "fc7Pf{jcZ=zhi_6``E!b@ehz=AAVOu@MeuE(H$;9SMHdE$_SJ9gqYl#49@N!ypi9gcPp$kdiA!NxEHp?0O9Yp>%4H{{r`kJsn?i-"
    "g+6C;o8R%UkqL64!IKUYS&S#;lzLL_mgGOMgOfn?7wE}fU_}3Iqx#cdz!f7`LK+jt$OJ+s>J^>7I}mGL_BAOWjYe{*@1e{40<tLd"
    "`AUqz-*mt4zq#M<=wmse4vg%Ds)f&3afa!-^>Pn|S24wEUSv;nlT+J_PW@kP`b4TrTZ>6=I6AfQuKcA%KGc)CJmu%EcP-eY2m^d@"
    "YVuXJVkfJHD|V$c*u8$Y+%9O>KEZZ<b6H0hi8XGh<w_QWl|V|wE?fUeMs&?3P5PWmBCf(NGocuTxLG48CBG`M6HhenFR4~wtW!Ff"
    "q{4o{cdT@Ql^9xD?Jz`XxWt>IDB_i<#IVs5E)~ZLw2V?GjEf7By&r_WL$R<ch0`%uDdu^Qb|9)@D3@#e{u+fR?m(jz**D|+QVo;p"
    "8YU}T2^^>OCM5>cg}-q>*PY@W?G1(N!n%;SCTxoQK#8(`$xSu=%5H$nY&WC3zdYdMLe}`){grx|_ltPZs~4hJj>R`BV-9;_2~zNa"
    "96i&gvx$F~pDi`zZ}DvlUaQ8Gn7-;qm_THc@E5ofg}Jq`dFmYTvR^S+?!=vXf5yv+!fuI`(Bvh~!eS!@FqNoE=*4%=2qb2txN)K&"
    "TstxFywq&WT=gN`y}Y#4xnGs;6t$iiHT^joK)W0P|CZ&TMnlN$F;Pfa&!RgDNg|iwK1i7=j%+6%nBAhang(ARgYP(%(C`FrG7pUL"
    "Se8qY?s-P_2PK-Gq#d_KgPOw0XQa+TI||RwPI3^G2Q#Lcx{Mkl>uFGUQZ7KXg?Rk0mK?Hu<F%sNh=hDciOD6hN>sI<XrW~ifsx8*"
    "Nd?-YI_|z)RPo$bKtb%-w-bX&>2$uLC?vU4zVpdfek6C&k=&U^EX*{bc2h>%noPKLq;RGYv_!0fH)83&p32}UB<hre;>MyUYp*e!"
    "sOKtzF=fjwi&uiWgF~4k#{SMg&9txhaWfJ{<&EThAQM(vj}t?nl6=EH<Y3zqwafwyU%o?%V!eS)D^@1_YV+Gij7Q{`uT)J@DDpy_"
    "FeP02IYTD}x}7f<`x9%DyU$V+ni17tc4ElW3Nc$Ny571heMv#iVUJRB8>zn&#nC@QOlq5&$XZPXFeQ<g<CnIZnj$LSNK8ZmPfaKh"
    "%aaJHdx;4zJh~HAW2vqv8BGUp)*x$@8b7177%+Wb5Tk6RY$azq5@#!>cl^@SQUI&tY#FvTBHeTHvyxDaPu7xpSxNOviYZc8<K`fN"
    "o+&C<C~Pkh$dv+zt?X1hNwmR~l#*Mb7zw61v=hsZp5W$4g7%vieR8~REjnN%M+#CpqgbJbZPL;71WFiGOUl|dQpLQex@D6Rap6cC"
    "rAo1$EwQ38V|ArXrUk85QDQ;xTwiU@8Gucwv<D^Hj?|XIBaK#iGG$qCpDBt!Nw<1Dp=#57)L+`%57qM}#u2zkaF2HqgFaU%+t*I4"
    "=%-HHWg=Kl%(HVd1^v5upP2T@WjEuFx?Kj9Z*f+r=#X4e9hwyT<6k8b@SK#-DX~6JqDWtDC-Y&>ju>rQC7M*&%~z8t63u7PM6M|="
    "HBLWiM~nJnBgR6e2tT73T}o!FrO5HiEGU`DQ-1`J8^i!*h6}bF+9nPl%1(%~b1yqGLaI2tVm0EHDk%39W@nVxFdl(4GNWixWK?_#"
    "vo}ij2ZrKAnkTIt4c7|DPO)30PmVZ>o0SLYnJJ>J2NkhVxn-IZ(N<zE71!a8`=7shVr|bmN{u<~KW&JXPGh@5>v!6<RHG?XH7Py1"
    "mX#he-Ici#N>8RjPy2p27s07=XG9);5=dkqInjbgiA1`YT@t!i3tPTw+U{7>w#JgSQe4!MUY1RQH7b315!bjIZFBjh>7?tx)mMA;"
    "@KRgIb@<)nNlGco%ZgrOYFjZ3_p9yX2*GEh>R&yDD%Vt~H$^A=$(?#ppF#Pg)vhH435LT_OD+kt5;|d<eZ>;@gmyydXFbIr_MY0J"
    "gE<ACNRk}XoNf^QY@gWW-myzL_|VZZx1Ap`Qu1aC>Ggg#yc3;%^A*|T0_CA{wnCXwlhOy)+);>Am_N&ZC8yfwiIvIJ_BZN@%^zVJ"
    "^KXP{<hGVVF=hxjijKXh($uN_m$u-mo%)GBmM7JZI&CI&(v#8C_oU)d?(!=FVg8-!NQwr!PtLzr6KQ@$1L3E?msy%W%PfUn{`s$e"
    "`Nzkx3@t`_OCE_CXlgVe`@v*;swpt7rNFeB%se$!1c&kYq8M^lcM6o7sf~TsBoB=gaV*u(NT{VJ<Ho8CLRu-ndEAL`CnFU;8!?Ep"
    "&QyIo)d{bu@_5Y!&9w-Q@9C+0ZmI(_Q@zx=V=fuB(G0j_DCFGno96z-iM&N8ay>XA?;_v!6$hrM!yaQI?<bff%oO4|Q;6sK+2pLI"
    "-(itu#R~M|2YLv1zbIvG-MKn_5<}dlLp-0JvSdW5SeY?Ss$ACs4{}kAuTon`Gn81+8}yz6%Tp9~OTnhC*Tk$Q5V^T_MnW-<MoVP@"
    "`;!aIXZ|<kHF!?qhGR%!$NC$^LDOubLgOQ)e@J1`eWbUi6bma2bG1}QZzptqsWsWclXjulDceK}weKf>(5MNdT9R`nbV8l-mFl^#"
    "Sh`fz$7e_;Xb|gn$C9%18L1d#O$no8_(v}Z1uha^nu=z?Dqb`~HI~j`^O&jpqF7G`6Cyn~LQjlptS18jWX1fR7u6KvapLb<s#t?h"
    "aN9_~OYdtj802A}E5uNIRg@XAPE5*_ebGz>QnMsBf04b$Z?e}O2}K$7k|MIEDbd9f_cNPnBw9~RiGEsY>+xsZ)UTy104>#JYN;+0"
    "+nkf7e9_UK&U#8G&{NPq+fq)L(9cLIEJlr4(?&f%+nieKJ7#;O5cbt#Pph3&v;7`5RdY{e)?>N`cafTM;)qlNe#F@IRI^IiAQXBQ"
    "8NyWFb;YDQt46+P)s)nsrYsddg7IY+E-|BqJ}B`K%C@nSJvsE0vYaa=iJX2?e*TzSBvQ3q1I^s2xa+30SW`LXmI^TEa?G5Y6XW>r"
    "7##;a<GQn&Ux|^1MkN(EPoagWDlEG6z*h=uPer}wH}Ao$14<T<s<h{!rK+?iz5nEZ&L3F?cKex-z{v{Y`kzzNlP4uB$cYTT_f>gP"
    "UjMMjH2$QPC%P7=y5@2B(%=%~gT9)it>~$nzg_tHmzE#ZvP~UJ+ypIYH(Hs$w6$P{aE04{{Qs!J?cb_zyVJqm>0s|2Dje*S5^yB;"
    "JXJ|ZX`=X?Vsb|c0FDY2=J3!)DI=k{6;9d<$|})gxeuqGxMr~p&F~YmNVov!7m*6;mGx64(<6x8ut`=E|DC$~*4C`wv^6_`7Rx}i"
    "xX;=2BPGq3K;;S#vDfvp#nztjeYjE@EmgWmhqV1HqS1dG(R7}BES}K=J*P3`>%f+HU|VX6b==|$zY-UgFl;J&OAyv>g2Ti-B{#6!"
    "qu()7PPFh%Un+^25}1_;BCp+AR2)LEyKNzJT8pw_O6$~CREoA#-BKc7lFlwW^_<9QS&&Nl(XXs_BYbink(NtrYe`T`@=#>X^zIQR"
    "YNQ`!p=88pa(;@@jzS4U(p^F->5FQ35{>~kZ2KgXdH<9;rbR}bB`JkwR7yW<#KJf$f|#5nB|s@HtW$|eF~17t^pV<T%*R=Nr0ukg"
    "phs0TrzhDDa%#<>*NP{h)ss{b;efRkh+B(CSX;U#t%hPT&i5-))#MhL@0R%JmWsdLpJkE50hu8WUQaYb5=YNjDBaCIzi0yp+Rvu1"
    "7>)HUx=8G=fl`eY|BjuGI5vqiBZ@TP4b0SHy<Aig^d3Rh-=!kDoPZH?zr=TB-CwwEq;`xN$@th!Pm$4xdd42}RL&GqpwhoJ=^)#e"
    "M$!UE;wDxJn{$<L5v`P=mrat*N;IL|9{rB-i(L0VA@R-ceoh)g%-<+k>558zDg|Ghp3wIu-f=RN-7zJ1Bsl50=-kX-JuzKmydzIs"
    "59QsQDJN%cD=FXT&FwW(Hn)-N@FOYs=2H@iQjkzom)(>oC!y~V>?dZR+)qsC%&eJ0EsEX}OIHwPWm=GsT7MBz@B1=WlU2)CgL6__"
    "lrO)O&}F1H^?6kwDgR@gKLdD-T1rzH?SpH~A1N&TyZK8#%aeXqQkOLh<)V}xwAPfKCpGo2FFa42$MeK_OqzjT<#|5$jMVl$i@U{r"
    "x04ldw<P_i9H=Qn+jr{J{v~TZEwLi0DqrhA+mtk}eP?=`kqz6)t!1zNv(4%GPRxV$kM;k5nUyu4O5iLNDmzk*O&sUyc)%EjI!?@R"
    "F`*?@m<5Rat}(1Gnb4GdV8=2XlXVWbIhm)s#`~j5jToJ>c%l@eR#T{Y3qf}~rQw!%zGLP^*S-9E!g`Iu`cA_7NW%K~O<NS%4GHAq"
    "o)?SwS0Yr-t-qg-D=W>YUDI6?<6C#i0L<x7oXHvq)g=8#SHz^D+9OWEPMLgn3f0|d4t8ov{$k&kW&hcx5X5>?v`t(n<z!ZjV@557"
    "@YERVL$!2D=8y<^O?qyl=$6dwO1~^_Y<fd6uY}?zpBPxn17Q?hRe6x;H8@9fog9cFQ&ca)-;HARq0WlFK~fcHv0_+fq+JUJO&2d?"
    "v>wq;Mb$=f6V5)vF;Rm2f=}`bUa_8l>q5^M0Md3sCB%`-+cSn}+Bt5;P;1tlG73xn<svwulMvgi4qd4&d+J43sM1bC(H>71*(W*M"
    "8~sw6RU&UsD1wyL|4aWA|LzgQ(kgtFtp08M^axNYgc5UMa5+{mKH9sypI>~<YYL?~DU@c%ePV=QmbkrCdKoWR{Z^cLD^mS^r?IR)"
    "Och{jq;7xDpKSh8N|v)53*V*<6}w-_&5U<TNlM0^+7uCUzDB|do_fcK8(@zJ(gxmXBkr^j$4aPwy|Jb&;#plde$n#9x(6k>2+e=r"
    "MQElXCCT&0C<-TH(`QshCdFh{TI#v|{c&fevJU5Ot7>A@$Nlqht;eXvZ^>D+g=p25qE%ZW678u8{Z^+zGT}^Z^Xt=EDtMe!M0B|>"
    "zxr55GAQlQNZO<Oj^5+B0Q;$K_x`B^>PZKb9yA(BKNR2J)ApdBj8p&SY#}>&)O?>JX0njkJ1Umu{ON<zBMN_OaVaXF7DVOSmV%#K"
    "(oKDD$C)z9&$vuqimH~p$&xlIt>Ep^??}#ENgwsA&SxjolLn}S46ncIgUI$6-6>S^?dY86G_E^}wtRA*l;Smc*(Lo}4_Y@l<L&RQ"
    "tEv^LzQu2~L6XWSUeoK0UzAHKM3R(ZBW_ixwt8xtsg}n6wmoMXaxyQMnBU&d#Z4f~^N5z`c&S9{_H9cVsVzrDL{jcfu4=i5kdLS~"
    "=_TasNmk#KJ-H`ivAVlf!{l*Ycgh4?erc22^!#?f9_i^3-<o}tp5%=k^&fmr8immksxh1G_`8;soh&Q$H_M8LoXNefo0KqFmap8_"
    "lErKWq8^{_J^2Twsrqs`94)oY^t<FXIm^!{cTD?~#<Sx^+EWRoo?O-G%b0U6bN=M#*pr{*3~IiphfKcnQmxHE`)(PTq=YMRk=D0g"
    "y|j5Vc`ii?bWvn1)Yj7PTG9~CFGczP+t#_<01$#uuqE+;P|TKM?|Tu#phtr~<M%LuypB|@{9p;*?tZbXqd^d>MCCEmP$3XBZ&uPr"
    "npbqR?ug;B1$Q%WH+`lL8CrcuWK?b{u$GYFcPt8uavbxivp3u%!b}XYEKTyJv@q|I`7j_tEKX*0B{zUrt5?uZ=00L++OSgT+xrJ#"
    "7E}!"
)

_DEFAULT_SWATCHES = [
    "#8F71CE",
    "#D0B6F5",
    "#FFD0DA",
    "#FFA19F",
    "#FF6968",
    "#FF3131",
    "#F60202",
    "#8D0008",
    "#4C0009",
]

_DEFAULT_ZERO_COLOR = "#AB2856"
_DEFAULT_CALLOUT_COLOR = "#707070"
_DEFAULT_CURVE_COLOR = "#5C5C5C"
_DEFAULT_BORDER_COLOR = "#0A0A0A"

# Normalized colorbar block widths matching reference (narrow end-caps for <-5 and >30)
_CB_WIDTHS = np.array([23, 99, 102, 101, 101, 103, 98, 100, 24], dtype=float)


def _load_geom() -> dict:
    raw = zlib.decompress(base64.b85decode(_GEOM_B85.encode("ascii")))
    return json.loads(raw.decode("utf-8"))


def _resolve_colors() -> tuple[list[str], str, str, str]:
    """Return (9 bin colors, zero_line_color, callout_color, curve_color)."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_c = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        swatches = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.06, 0.96, 9)]
    else:
        swatches = list(_DEFAULT_SWATCHES)

    if pal_name or custom_c:
        pal = get_palette("auto")
        zero_c = pal[0]
        callout_c = pal[1] if len(pal) > 1 else _DEFAULT_CALLOUT_COLOR
        curve_c = pal[2] if len(pal) > 2 else _DEFAULT_CURVE_COLOR
        if not cmap_name:
            # Blend discrete ramp cleanly if only discrete palette override is requested
            base = matplotlib.colors.LinearSegmentedColormap.from_list("nma_ramp", pal[: min(5, len(pal))])
            swatches = [matplotlib.colors.to_hex(base(v)) for v in np.linspace(0.0, 1.0, 9)]
    else:
        zero_c = _DEFAULT_ZERO_COLOR
        callout_c = _DEFAULT_CALLOUT_COLOR
        curve_c = _DEFAULT_CURVE_COLOR

    return swatches, zero_c, callout_c, curve_c


def _make_compound_path(groups: list[list[list[list[float]]]]) -> MplPath:
    verts = []
    codes = []
    for rings in groups:
        for ring in rings:
            arr = np.asarray(ring, dtype=float)
            if len(arr) < 4:
                continue
            verts.append(arr)
            c = np.full(len(arr), MplPath.LINETO, dtype=np.uint8)
            c[0] = MplPath.MOVETO
            c[-1] = MplPath.CLOSEPOLY
            codes.append(c)
    if not verts:
        return MplPath(np.zeros((0, 2)))
    return MplPath(np.vstack(verts), np.concatenate(codes))


def build_figure() -> plt.Figure:
    geom = _load_geom()
    swatches, zero_color, callout_color, curve_color = _resolve_colors()

    fig = plt.figure(figsize=(13.6, 10.0), dpi=240, facecolor="#FFFFFF")

    # Central map axes aligned to exact normalized figure coordinates
    mx0, mx1, my0, my1 = geom["map_box"]
    ax_map = fig.add_axes([mx0, my0, mx1 - mx0, my1 - my0], frameon=False)
    ax_map.set_xlim(0.0, 1.0)
    ax_map.set_ylim(0.0, 1.0)
    ax_map.set_xticks([])
    ax_map.set_yticks([])

    # 1. Draw colored sub-region polygons by bin index (seal AA seams with matching edge)
    for bin_key in sorted(geom["districts"].keys(), key=int):
        idx = int(bin_key)
        fc = swatches[max(0, min(8, idx))]
        dgroups = geom["districts"][bin_key]
        if not dgroups:
            continue
        dpath = _make_compound_path(dgroups)
        ax_map.add_patch(
            PathPatch(
                dpath,
                facecolor=fc,
                edgecolor=fc,
                linewidth=0.55,
                zorder=2,
            )
        )

    # 2. Draw crisp black department & district borders (exclude stray scalebar text speck)
    clean_borders = []
    for grp in geom["borders"]:
        keep_grp = []
        for ring in grp:
            arr = np.asarray(ring, dtype=float)
            if len(arr) >= 4:
                if arr[:, 0].max() < 0.50 and arr[:, 1].max() < 0.12:
                    continue
                keep_grp.append(ring)
        if keep_grp:
            clean_borders.append(keep_grp)
    if clean_borders:
        bpath = _make_compound_path(clean_borders)
        ax_map.add_patch(
            PathPatch(
                bpath,
                facecolor=_DEFAULT_BORDER_COLOR,
                edgecolor="none",
                zorder=4,
            )
        )

    # 3. Six regional time-series panels (left 3, right 3)
    # Row y-ranges in bottom-up figure coordinates matching reference horizontal bars
    row_defs = [
        (0.7160, 0.9562, 0.9562, 0.9945),  # Top row
        (0.3908, 0.6316, 0.6316, 0.6698),  # Middle row
        (0.0652, 0.3060, 0.3060, 0.3442),  # Bottom row
    ]
    panels = [
        # (key, x0, x1, row_idx, title_zh, show_xlabel)
        ("L0", 0.0522, 0.2488, 0, "通贝斯", False),
        ("L1", 0.0522, 0.2488, 1, "皮乌拉", False),
        ("L2", 0.0522, 0.2488, 2, "兰巴耶克", True),
        ("R0", 0.7995, 0.9960, 0, "卡哈马卡", False),
        ("R1", 0.7995, 0.9960, 1, "圣马丁", False),
        ("R2", 0.7995, 0.9960, 2, "拉利伯塔德", True),
    ]

    # Overlay axes spanning full figure for headers, callout lines, scale bar, colorbar, labels
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=10)
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.set_xticks([])
    ax_ov.set_yticks([])

    for key, x0, x1, r_idx, title_zh, show_xlabel in panels:
        py0, py1, hy0, hy1 = row_defs[r_idx]
        pw = x1 - x0
        ph = py1 - py0

        ax = fig.add_axes([x0, py0, pw, ph], facecolor="#FFFFFF")
        ax.set_xlim(3.2, 12.4)
        ax.set_ylim(-8.13, 63.34)

        # Panel splines: thick black left, bottom, top; hide right
        for side in ("left", "bottom", "top"):
            ax.spines[side].set_color("#111111")
            ax.spines[side].set_linewidth(1.9)
        ax.spines["right"].set_visible(False)

        # Ticks
        ax.set_yticks([0, 20, 40, 60])
        ax.set_yticklabels(["0", "20", "40", "60"], fontsize=13.0, color="#1A1A1A")
        ax.set_xticks([5, 7, 9, 11])
        ax.set_xticklabels(["5月", "7月", "9月", "11月"], fontsize=13.0, color="#1A1A1A")
        ax.tick_params(axis="both", which="major", width=1.4, length=4.5, color="#1A1A1A", pad=4)

        # Time-series curve ink groups (filled solid crisp strokes, no double outlines)
        cgroups = geom["curves"].get(key, [])
        if cgroups:
            data_groups = []
            for rings in cgroups:
                drings = []
                for ring in rings:
                    arr = np.asarray(ring, dtype=float)
                    if len(arr) < 4:
                        continue
                    xs = 3.2 + arr[:, 0] * (12.4 - 3.2)
                    ys = -8.13 + arr[:, 1] * (63.34 - (-8.13))
                    drings.append(np.column_stack([xs, ys]))
                if drings:
                    data_groups.append(drings)
            if data_groups:
                cpath = _make_compound_path(data_groups)
                ax.add_patch(
                    PathPatch(
                        cpath,
                        facecolor=curve_color,
                        edgecolor="none",
                        alpha=0.78,
                        zorder=3,
                    )
                )

        # Dashed zero reference line (drawn cleanly on top across full width)
        ax.axhline(
            0.0,
            color=zero_color,
            linestyle=(0, (5.2, 3.6)),
            linewidth=2.3,
            zorder=5,
        )

        # Header box directly above panel (matching reference black-framed strip)
        hdr = Rectangle(
            (x0, hy0),
            pw,
            hy1 - hy0,
            facecolor="#FFFFFF",
            edgecolor="#111111",
            linewidth=1.9,
            zorder=11,
        )
        ax_ov.add_patch(hdr)
        ax_ov.text(
            0.5 * (x0 + x1),
            0.5 * (hy0 + hy1),
            title_zh,
            ha="center",
            va="center",
            fontsize=14.2,
            fontweight="normal",
            color="#111111",
            zorder=12,
        )

        if show_xlabel:
            ax_ov.text(
                0.5 * (x0 + x1),
                0.015,
                "时间",
                ha="center",
                va="center",
                fontsize=15.0,
                color="#111111",
                zorder=12,
            )

    # Shared vertical y-axis labels centered on row 1 (left and right columns)
    y_mid = 0.5 * (row_defs[1][0] + row_defs[1][1])
    ax_ov.text(
        0.013,
        y_mid,
        "归因响应值（每千单元）",
        ha="center",
        va="center",
        rotation=90,
        fontsize=15.5,
        color="#111111",
        zorder=12,
    )
    ax_ov.text(
        0.761,
        y_mid,
        "归因响应值（每千单元）",
        ha="center",
        va="center",
        rotation=90,
        fontsize=15.5,
        color="#111111",
        zorder=12,
    )

    # 4. Callout lines + dots linking the 6 panel headers to their regional locations
    callouts = [
        # (start_x, start_y, dot_x, dot_y)
        (0.2585, 0.9754, 0.3799, 0.9008),  # 通贝斯 (L0)
        (0.2585, 0.6507, 0.3524, 0.6490),  # 皮乌拉 (L1)
        (0.2585, 0.3251, 0.3895, 0.5236),  # 兰巴耶克 (L2)
        (0.7470, 0.9754, 0.5169, 0.7108),  # 卡哈马卡 (R0)
        (0.7470, 0.6507, 0.6621, 0.6135),  # 圣马丁 (R1)
        (0.7470, 0.3251, 0.5162, 0.3552),  # 拉利伯塔德 (R2)
    ]
    for sx, sy, dx, dy in callouts:
        ax_ov.plot(
            [sx, dx],
            [sy, dy],
            color=callout_color,
            linewidth=3.4,
            solid_capstyle="butt",
            zorder=12,
        )
    dot_xs = [c[2] for c in callouts]
    dot_ys = [c[3] for c in callouts]
    ax_ov.scatter(
        dot_xs,
        dot_ys,
        s=115,
        color=callout_color,
        edgecolors="none",
        zorder=13,
    )

    # 5. Scale bar (bottom-left of central map)
    sb_x0, sb_x1 = 0.3565, 0.4400
    sb_y = 0.1886
    ax_ov.plot([sb_x0, sb_x1], [sb_y, sb_y], color="#111111", linewidth=1.25, zorder=12)
    for i, tx in enumerate(np.linspace(sb_x0, sb_x1, 6)):
        th = 0.0175 if i in (0, 5) else 0.0090
        ax_ov.plot([tx, tx], [sb_y, sb_y + th], color="#111111", linewidth=1.25, zorder=12)
    ax_ov.text(
        sb_x1 + 0.007,
        sb_y + 0.002,
        "100 km",
        ha="left",
        va="bottom",
        fontsize=12.8,
        color="#111111",
        bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.8),
        zorder=12,
    )

    # 6. Discrete 9-block colorbar (bottom center)
    cb_x0, cb_x1 = 0.3992, 0.6576
    cb_y0, cb_y1 = 0.0594, 0.1034
    cb_w = cb_x1 - cb_x0
    cb_h = cb_y1 - cb_y0
    fracs = _CB_WIDTHS / _CB_WIDTHS.sum()
    edges = np.concatenate([[0.0], np.cumsum(fracs)]) * cb_w + cb_x0
    for i in range(9):
        rect = Rectangle(
            (edges[i], cb_y0),
            edges[i + 1] - edges[i],
            cb_h,
            facecolor=swatches[i],
            edgecolor="none",
            zorder=12,
        )
        ax_ov.add_patch(rect)

    # Colorbar title & tick labels
    ax_ov.text(
        0.5 * (cb_x0 + cb_x1),
        cb_y1 + 0.022,
        "归因响应值（每千单元）",
        ha="center",
        va="center",
        fontsize=15.0,
        color="#111111",
        zorder=12,
    )
    tick_specs = [
        (edges[1], "<-5"),
        (edges[2], "0"),
        (edges[4], "10"),
        (edges[6], "20"),
        (edges[8], ">30"),
    ]
    for tx, tlbl in tick_specs:
        ax_ov.text(
            tx,
            cb_y0 - 0.012,
            tlbl,
            ha="center",
            va="top",
            fontsize=12.8,
            color="#111111",
            zorder=12,
        )

    # Anchor figure edges cleanly to keep tight bbox AR aligned with reference (1.360)
    ax_ov.plot([0.002, 0.998], [0.002, 0.002], alpha=0.0, linewidth=0.1)
    ax_ov.plot([0.002, 0.998], [0.998, 0.998], alpha=0.0, linewidth=0.1)

    return fig


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
