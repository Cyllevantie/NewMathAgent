"""1:1 Replication of Nature Climate Change Fig. 4 (d00064).

全球分区空间分布地图与时序折线—堆叠柱状复合面板（纯矢量多边形地图 + 四面板联动统计）。
支持 NewMathAgent 实时换色 (NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP)。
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
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_colormap, get_palette

# 中文字体与公式字体设置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 紧凑 delta 编码的纯矢量世界各国多边形与数值（离线自包含，零外部文件依赖）
_WORLD_VEC_B64 = (
    "eNqFXVuS5baO3Mv9liJIEKSk2YrDS7grmJi9j0i8EtRpO9zurqojURQfeCQyWf/7n//W//zPXxe3g0Y//vqrXsdf9PBB/T6eoxz9"
    "OOmo5f2qzq/6Mb8819fn+uz9uuhfPH/0/tv0+7Z+RHJni/tuvfj9s1qeDV16Qz9o/UvzY35/2KQFenvz/jyueG8e86u6HjXbv475"
    "UXn/J+m2fUOr+++/f/99/HUyvW9I13rDZu81HzDk3ci6Sf5iI/quP+T3VmiuPm9z82d+1frrvXE18F77PqHKHeX4q8/h5vvtsQzu"
    "vEv+XPrm8hw67kPGXIeQjktepbyf6AA96+OyvrbXaDJX85v5hCY/YulIs7GZV68JsOe9Vz82CG0N3hoN6NF9FL1xTULVT2RKL5nS"
    "9XVdbfV5UfeWyKZ9rIvH/LSsT9lm7dKRIJ1oPtZVZEPT1m33YX2SudELit556TzKAlvdk0vXZ6tpW6ssl5J+O6JN6WYdB6x0GQRe"
    "o1fslZpeLVfIA1eH6nqxebUuYnn4e0Utepu9ue6Otr5do/9+N2QZ68zpjPZDv7Hb+uEblGRFzVaqrhhbSF3+Yp07XVEsg8fSm+qL"
    "zfbOejCskKIrsB26rGN129qu1ztiPF/bLANsG7J1Tv7+8+5u9473wewrvvoGiq1Wua5LLp8Bjtbq6pbvNNmbZe61gvan6SJ+/4Mt"
    "TH6Z2yu5/LGm6dj6ctV1T7UFbu/or9nchFRfbGY7q+3Adfdsn62dd2JsRJ7bHyHmFMazHTZr0Kf+rrF2qzWYV3cYwrdFvnld0MxM"
    "FFjevEamyev6cFJMLkvrNYxDeptkFN/FMa99fCGS3SUToGa+wtjNHzXYZcvS2sJb9s7enHxBateud6DaOFqxxoaONx/gcii8ku37"
    "y79ifdAt3eU1LdK/YXP77jSOwW5vR5rux0d8lJr+WsJ36TxfMb227eEHFP6z+lZB19Bx0NTmcDgB/aKKxX2vbmYzhgwbL1txrVmS"
    "Pd+Xe1m2uGZDPczwu6NuuNvc1nO4+WoBwrtfhg74suC9+JfXoWOwPEcX72T7Ysgu4Plnurc1sTMc4XKvUXajS/5g0r7Jn81dt/Xm"
    "+kpVrZav0bkV+rMa/r1X1CxUm2Hb0ToRdfPpPD2F9nKNxDCz2TxmumNuo7c6svtWozq3GsVWI3O6eSIs2CJzO2a/3ze1rtFqafiq"
    "N6+3LLsNc5tRX9MIIy6lmGLfP+ovZdrJO3C28JHSE1b7NtzOtQNeVf71DtB72fxf3thWfwfzG5c+69I/Wjkq7/UkkyAP1lFkCHdq"
    "2J8a7pyOgrGfez7z4d3NfINxL95G/Kyu960Whcq//gq39LAeFgJD9Gieoh4WiLXDXFLRV2zPWA3otmDoGcc4vL6DCN5frPzZfFRw"
    "1Ma8ut62a2oY5bwQLMKtETJ5dNfAxeNHQ42rTb7HoCyrjXCnhj0p+lp29Ywpqw7EWqrsvrI9r5GpK2iqsRx1LVZ4yXfcKkeEM7s5"
    "PtEKWO+m/xXcnnNQq3okf966Guen+vyYs9OBEPNBqU2exuY1dt0MXSw/WxBFfK38N+15bN/p+Mswe9H8mTp4Vf1WqzMGqOvabgne"
    "WHv07doFoUzYCXMA0p/awy1EADnEK2ha51GFh8tqvqpcK8M1/5tzZubtJF3pav3fNOmvNqerDF9uMSuxkxq+OaXRtg3Oan11zknj"
    "VlrLTybZjdEao/YUaVUWrK1Cbba7/2m26fQVLcW75nTwcWv0M9YD2JKwEqbUEhWJdtVPim/vehW5LaKUYcpL3alzrAEZoZF6tCGW"
    "JKtJCAC5y+xAsxmQREn7XiQHK2p/Ls07NM2QDSx5um4G3cTvXbq8ZkMGJFhKNHQ9dIvtzDz0dcFY00DEc1O8i6HINurSqltr1nww"
    "ooJTjfyp8RdbIObz0ua8FJsNWn1r4RncXTNkACM2g5mLFNKveXm8G+7CfOaK7nZKuXqJJJvCRK0lPd6OP4ZPlAgqGiaehFaiYfYB"
    "gTnZi5INCFqxTus5vJvMmkxZ5dmd1936RD6CQPTYa2RRz/yQLYrwkF6m5tKxWgFiZPSXh9jwYkNtSFhA9uFmW9KvuR+WCAXWtIar"
    "HDKFYiee6Quv9RZtw3lqmEj3Ee9CnZfWnLi5A2zH5vIoPono4GTAi8iAJgBfSMLRNajlAFDmHb4bLNFr8h8MU7+ORMMCiVm5rusJ"
    "ArnqUwteoMh1t6UNEcNI+E7oeJuvhpUAPujY2Cyrriy6315fchVH/gKBKqsLgxBwOcD5pkWXqifhJTKTnGorWsSQEZzZJM9+G7rA"
    "fHvrxS1VwQjQMooaGYVtHM9AI2zykPR8bvH31jxtw24OIsZ+bfBiOOVpkaoYr+ZOQSeasbt8cA5U2BGAt9W3H+/A3nda5iVlyzMl"
    "e2f/DVfuYc/1nvYMjixrxM+69EYUuFooSQn+imBPR44PmDVMmNq4V6u+TNWxVHS0G9rGCOL4AzlF39p5NQkJ4e0x/u/KrDeaqdsz"
    "G5jY2c3rWVf6tPaf4RGmAbYlB0x3W40AwuPwmtuVtiFl9GOVNjSSDFnBGtWrz8l6rdzteQWmcZoBi6G453Z71qXojWB+HQOzWDLB"
    "4BRBfsp9IgO31IUgwgpHPNPNettGsn56dNdt4vkgHTaNKjhGrObtjouvQhAMM/UD3Mfb48p+NDdPnp1H8spiDd+obQIU0z1et2eI"
    "hItFAtqBM0k/Rqy7d9s3EaeckCAxI8j6JV8CtDkFpCe9K6O/RmGis9XWfGQI5hZo+r7y6GXpktPqC2y25nU1PI38xW4Rhy0YcIUB"
    "nND2JmeKTdgGy1tvY6zWa9kSdEs3nsNBh7ZCvhWpvRM3FMeTAL+ZD771NWXWJrhy8Zb910BD2fYB3iM9YixptAOQMLNI5AE2BZAK"
    "AYkM3/2s5i4Yp0Am5HXY6yRn/ayaLwhh+bNZQNLw3L6yNHCNb3+vuty7QlRdE7ZuAzLRwx7+bq6Rq8RySk7vE0PyI5cz5jJaQVq7"
    "4/LXmI+90Mp6ijMUgLMOQmCrLvSW8Jsspr81Y9FKAyyuNweuY4TfJQw4yLGK5rhZfdyb1/ihT4hDsmUByLjS6J3mIR9d/r6xexWu"
    "RRitOSh6RmrR0ttCfx37ZbFaAVCPup5cc9yk2Z875prKQAC/s+2ccPotyhuR77hDzui8BubNUjwd62FhT0VTMnPtAQ6bE0p4suF3"
    "FpuC45G/ijj/4RDg+96DcoPlm/dSijYI9zWimtVLjV2yi360ZPcg91/zvdeFTohXItq0d9Tw+rwm5PHmqLWHBaYwD55KOoTN61KA"
    "NBnjfFopL9k1e0WOkvtNRYcv5t9inZGjmm3DPWYpvM5OOVzEEJPZBnxNxxuo1HXlZQ9mmE/7E6aCjuFxiaFJZsxWc29QWztBqKxV"
    "j5OTiarQLU+SIYK1UMeCB85GVw2D2QYdwcvyFEfc39nrJUHZkE0AmKDO/0JPWMF0zA3cDTBA0J9tOTQdXXbkqfqzq7/ByWpGrmTS"
    "T0RADeZoOfBsEZ+uP8NrvtonBUuHYYmkO2Nl+U0jJ/Y8twnQaD+qsd+aGCf954lwYAGuTUfipEg+ajYkayFMw/6Gt2NPaxe6do4t"
    "zApXVLaNH9l483XHDuWzevO0pKc/n1lmC/giN21YJCM4+6lfUwSdDePo9iufarHRua/Hb4uFAIVy2/h2koe+SOTYBU2DL1ZMlx2t"
    "rxgeM+ZwteVgN9s9ybXCdZQUFDbcmznBI11TEfLmVEmYEM19H5drvWO9Id7lMO9Q+QbktFr9e7PZbTMX+IIWMBh6OBDOUxIC+XgD"
    "TOGcCjJzfQs5aPX7U7Ip4fFbikr7nE0HZCq2DvhNoETiFca6qdnoVCtZoZ+sW6abbEL18lpKhuYe8OXU4A1oA2iKVRVYuSvFeuo7"
    "imnupvtTRKkWyBBc3Np7axsWIrUf5VEnW8yb3uhv0UNqYyC27ZXESddpnOsPJ20u3PJB8US33pEqMWMnoJCHYBUytWsugS6dqrmS"
    "YojCWt3TwzRj47gR6ZJJWqQGdIr2Ayoxy8e6ecjzbEOKxKywP6oCicujxoImcDzr4pYcWqSG4nuisuAr28PP4tyI5tZNZvfdz83z"
    "6lTrscTLw41whu8wka+fkXJT2+0cJJP1tNsQ+HXjzxiM3Su9r0u+WUdYwvZJ1mre9b6nMmUwEkpCWgAnJLRHB1pfHbjDFFMqSwX6"
    "Sht8Q4mt1PyCmjkTlFFw2EiGc+HSv1ZvGviMihMd0IXswwHhoIwkZai3RGyWrTDF61YMisVslOLTonbNnetJH2gDMasdRc7ptC0V"
    "pFzNCpX0PGW2v6mknHBCLZJRcsQMqINEFXMpcgKWN3x0x+3Z63U1vMtYBZ/ZlvPJGthyrK1y1L8ISHI83RKVTH+0ZVWlzljNM1iA"
    "1GEzvlNc7w8PrKbQWwbtAQTB00CDnl7T+FqluhrDenfdSjoNSDA0E7I6MhPiR7AXwz7LLnUcHIMCdqelDo9cJOK9DGeUVXuNPQ6B"
    "qnSQL1lLkhDeq+lvq2Mj3yKPfrbCE9aCvQgPuZMVASvHZqsCx1jNlYLma1BeQ2K2s0WqwQqX4uSeSijbdwiFWH9QDcYbO2LIwiQY"
    "hgkVp6xJJDwk2YipGE4teDZOYdMy87CiICH75EaPOjPXyoE3nJRZNR2t1SyyVGTv0F4JATaO+L+WSq99XKsFrNIxLl5t5jY82ogK"
    "Mty+p+6+mkmFYTC5kacnOz0LBLWkZNQp1tWznGrJ6IoX73VL+wIGhEaooT8nyF+AOFPLDQDa2TXo+joeTGnLHfz6ASYLwoAdMY8g"
    "HW8wpx9ARjUePnBysvGgd7IKI2OzRIUFTXKMJkcFI1PEi9oDBpo9C58/nIF1rOPGr9IL57B1RwmjjGAoFWYMvonyW40JuRVl2Hs5"
    "tTjR1teOr7U5dZDtPeGie8QRf6I8Xx7clcMo2DicXnt/+1hKEBeaghdrmG8fjfau/GeYRoQ36PYcUXmO4ncqVkGh6LaVEQPFB3Qh"
    "ohyZh3Y8xZ5cg77nxDq/yW3s663u+wAY7aQYOgU8NqSwB/w2/shNo1S7K+ln7Kji6vUbO98jfHciOCqsTp5UIf2/OlUHaQZc+nFj"
    "QTzVphRquWJD9wSX9OddT88tLVhH1lwpR6SuAo7AhmdQk2Z8uZjJIABZ7D1aDKYSSZ5urijKnQmS6Coe2iQEAxK0YdQnQbzmC9yL"
    "3lITLrNMM8RI13FTRrZq+D1TQDnZ/MxY6nCAqW07/3Ygve680zNGZ68iF68RYwlyVz/MFX3dQUcqIcSxZVhjjg3NZejhDFIvNiFK"
    "2hgE0pgUbFYhrlMwcyOobs9zXBwyDw4v1TVioC0Tb6C0ujy2edvIKHfDcMhxWEaDdGtGDKX1iczQm4FeJUWcgGrMxz6+3dsxhhc/"
    "2HlrMqANUZUW1ZPLsqTEu0zKI4lIMogIObSV/Ey2xyIWuwCwZFtZC62pq6OUxmenIdSNyxXFt+TxIa5CDB/c3pUhEKss2TYKjU3C"
    "hg1t7A6vT6HHELMDFQ/Iyl/r0n27BACDlb3qbb1vQilRDngmsK1ZlxnvX+1OWoAGrmGatDEVTGBkPaHRcOa98D//pay4nBWfSXAc"
    "5QAGirrXBpUrm3VKlDNKtZqU3ItPR7GlG0yAMhtuHx3vS1csi+UaZnJJ7R0DqX1suevto6yiFyM2tjnaIi2lA4ojWPnmjdnYFF4b"
    "4X1WO1Nc1BkzeXb40OOVNi8q/8CEKpJHohYzPDAAvJFNY6rYQ5Yhkj4x3g9CMaap8wK12IpugYAPFIjOyJS31UWZZ43VvHpmxDFF"
    "0ghgcdaSOWg01vs8WmU7a7HkjDZYc6l3JIcsOvCXK6DOFOx7gCsrrGtQ6y70PkAxwoH0c0gkLSiE7KHLXwNrBAzBc4n6XGgDolTd"
    "I5bhKCaAWqZqOWyRjJEbNOQG3qUdxfkTbLnzpSNT5LWaonI9CkKmvAJ/eJlzKhk96OszhuJKM2CmHMYK/EjnoDhzGbWhiNJ5cY5c"
    "i/moFjNz/DYB5FJeDr8yfFOJjTspwKa7rFGSwNJMKHTmBq1yvVPIQlQoy/ms2cKuqlRBsWNLhqF9n1GnfouxctW3Tq+3Apq103D3"
    "anfzUmL2TwX0RxzuKMSUohpl8DQ98sBcTIrACdSys1Crgsooa5wjcR/A6rUs7ixIGcqmTayttJ5WDyBNucyVAeP6FUWFbKICys1Z"
    "ujYDpTkqSYvpdiiY8iM2ccgwRyryuwCzGpG9qmTER0S0gQPsRyrq7vJg93kW/42AqQw6D2qFNP3nLdFoKf4uFeE/nmlUyEAmCQWy"
    "cNZCywlbY0l6zl/8fhXWYvEmdpLLdljD1fN2A/RL+BmIr5KMb7E7HWS11UiLdhqD+puyD6TogMT9BG25qQSI1AVkpihfAC4UkLYX"
    "lcXfIo6f4zIr2bpjw6SI2vZP4uOdSz5UuQl1J4p9GOjSOr0B290Y3BBdDciHI7nnaXYb4DIf7TjSTGGFjSW4pGNH1YDZAOvNBJoj"
    "0/Wc/5i42JRogyBSYISBu6vQJMHtu8Vp86AMuqF6B4COl+mBpTHV9sTIqgPTm+iK9IH+f4gy2Il/JktqG6OEYIDush5OCMoAz8tL"
    "xrb3G3CRp5SSY7i6Z+VrmbRZKp5pAmVSD2XlfACKgGdN80QlOKOodG/I4uy5EIOzx2n/JZ5zzYSQotgVal1bZGGUynzhgxc3lPPh"
    "Bwag7ALLZKQY7arB62CGMMoYcwTrANRYSTlfP1SNhK28TZnlNQ1T81o54L1mwQHW//q6pv1B/iL41WwHth7a9yWQeNbnPWeR1fCT"
    "blxYiwNeV3QLYrSQWckCLyxS1x+FDkw5KML3bjBfO6rXlxiVfok/Rj5ZngPoXhlHj6Vn6RkfJv6MzbP0o3eg2rQVSZFwJ3pxUauS"
    "qejqT0U1kFlbxB6cxN9NKhIi80xFzoYhDodMMPADdp52MQlEn6zuIkaom9F29c6PhgkO3mE/JyYNOCWgBhE4zZg+EsxHuKohvGSH"
    "5TMBtcUJNezHGlHgyC2rI5pCoyTiWePky/Q6NX3Y24u+a5gJ7rrXhx+UpHJs1to2+RZZe4BdfFl17USJes27s/H2Uxj6fsLBfkQK"
    "xSoHysmawNbXYzmn3HDoTYtF5zu4fyn0jp7xZjRL8E2DChaFmiF9wsNY1iIdfYlHsXKzS5CMn57eMBlWQuKsI1bScoKNd+LwR4g3"
    "KRPPHwGpVeG51xWUsH7aCC2uNehJ1PgVMnpIznEglXjirnjOrZMCEzoTgqrSyyUgvf3W4tUqZ3RURUvY4dxr8zbNjx/BEwbMjwi7"
    "iBNq0LUwPpx7j3R9LRkPv6lvxQP3pY/Wz1BrN9Z70SYpvcC7wqkNpxxnUlx2SR8IFYTGDQOQKWBdUrQHDiPpBnzWyOnapqYEQgf5"
    "/j+doF3TkVvXJ01qALsu+sfj+qzro65ipDgDc9+P08GRK0sA2X6kssjFWt51kqC14MaAo43Q3FQv+FU8OqIe+bCT0L+FBPKOYzC2"
    "5CvxJ2vgDqKHvGOz3vvN7ev8AMRoodH6yiGHMdWQWhMHq2ReTzkSq8nor2vQlgwUCGm7eHKTDrvUcUgUU9NAUELTdomjTFLb5Zwl"
    "4AHarDIk/pwdAycOApYMZ/AnkkWOzXlBpPqbbGkBVtmPCPLaoJFYhjyoT2kkkws2P8l/r/MiWtrJlLHl4z9o6RtBgIrSRgaeI+cz"
    "936Yu5/qRt6VX2fyqwbbConHTgwJkAcljU5nW69el5qR48CFMMg12GVZqw/FuH8VMrY9wGS3I1s1ucYpH4vocn2PHtMCQYT1ky13"
    "jUwdrOl4Iqd+c1qeJEH9YRWQMNuLEDrLiNeGNEl4AYGgqQuoSJ3aXWQSDEQ+XNPITy7nBVvWPJQps80/cZh7axPZ5qxCT/7gGPVT"
    "+ueghtKWmJsOPkxH95ch13N011WvVyARSI7teD4Uma7RXNJD5D1GEfYrPDRbECzpOk8GmQS9C8F0BV2/isKCtGW3CVlNOKRUWn2v"
    "a5R3q450fdOQIrwUhPfRdwZK1Kw0ptmEg4FoVKESsDO/mXi1SXmu0vjJON9LveiSQgY2HKesJx+WQpmZQ1+JA/r+k/PpB5s4jxOz"
    "awkNx7CE0JPgdIYZELauY5N6tANUS3BwQqY5JNKXHl3SN4UhcCpDcXtfpjIcu3IFDrNgxy2Ln/YGfCY5H7XSzyPbVMJ4IceYvnLD"
    "37L1/WC3FAVmkk/XBKXE2bCWts2N0akv/WGi19Key1NEQwvtnvKq+x8Rk6Vr7HemtjeY2SzOCNTRhGq+TkWJ7OV8qqp3/CfNYC1D"
    "TzeISy/kvVbyEoPQLVEsWBX1CBGMtNdFhNiyarB9zxr5MJSvTLIE7OpMhaXNSScB4XCErDiW3F0/SZuGpQGLcxmB/qjkMYHHPYh8"
    "tJ0SUnTWu5NQ79WCEt16VI6H0reK6a/HJiDILr0DS4fF9s7nuAJQdNTN6hXGx+0fkV8PEeefRH4ycbeoHFsQCRqeS/nzaJDvst0o"
    "+k1lUgyst6psInvus55bK0auHQ9Dw4OOaT/xtUcAFUdO5Whnze1SgYXws2GJchMncc5gKGn53KXWA4gQDWlntgT/IOcbmF8QHNTS"
    "M+mdfh9swZ9TmT9s/fZLTO5HG8vk9qiKsxu7x3TjU3OJ+TR/zpJC6lL9Q3WHspiipOSfgBN9fQrX7NPwD/K+on6bb2TTIV8nqJDD"
    "Le8Ux/f2LE0gZ3gIgdngs8ilbTvNoWbtmxj0WfVijlMEKPNcYtm1f5H+SeJwLUVh/3WOetsZ8n4u9ZIBxdEw7zabdd1JuOYCLgFJ"
    "uLITl9ovkxbrj22yCgLLNbc7/OWXJxmHM81TGysUldPxAL91f+pMbtcffg4iTDUurLdTcN5iUS91H6dSn6LRvIEUjAnfuZ0RVQx7"
    "jsPmkLTZZ5bbOCv7MvCBJndJ+3g3EyHvK/vhHWADh4bJBLIvncZ7CQYJMsuEie1nmyQRxdWWJrCCZJV2EcX2QguttF1wVz3PrAEb"
    "nZHA5ccwdjR2uUoC2Oupv6igAKkZKTwWzawHL/HgncyycTSdS8Kfc15qcm7t4MRpsEfdCazU9Xnh8xTnTJwgOKfObn1c4nb7wZUd"
    "avgZ5AJ165rz8CtGDEzR3O0divPoDc11o4Xu97Ehsxn+reyrQVgL0V2CU+w46B5ySvPwnIWIeWfZYbEflR3O7hqzKZvV83kjIOCP"
    "OkeIxnaEYaTItGarHCkvQHC/X90v4G89PR/QBfDjDM44FuEEV6mgoC1Os62W2psPovLRpe9aO5uorlo/SLKu7SgWKGnvZ8H3L5gK"
    "ZwesyLIe9D3LgeJXFdQjdHsRyFgvxczS6iQDNAdc/YaxYgOeBmRkDiaLig4k/s1tr7jdfLbBiHpdHFPmcu4w38CrvGxryIa7kxTb"
    "9Rae+I+ECcDBIxT1wFCTXEeU0UOrAJAdaZNCTxXI9DSJ4MDgo444V0jpfvs5FC1zFbKpuVYTbS8EZ1ZGRMuzmtBH1+fmM6kTGAym"
    "yfzWcL5m6OnIVJ/141ORC9g8QNP1XlQ9mAXPBTEmOw78wiMk0fKQiwprwOFWn2l+kh6WoNY5DpW2U9PjK7bCWEigxoFMc3BHIQpE"
    "5iLF6eQfyUrFRLKgg9gPVKq/zub7dXyUGWaDNXbliRd+CVWC4VCVw9Dil5f8kuiR16Uc8dhOvuKkzGM4s7tpDR71OVNJN6y6Rs60"
    "G7ENGE8qTr+/A+R5BFnFPEJ6NsofEfuF5yFmDIK2FKug7i7Ob0mgdyymMc8pKSPKK/5bC8rHhFCq540q2sC2ycEoQyNlPyu/gAJ3"
    "KfruCL82gC4xPOkzsxXEPfCbGsyggxaYUNhH+0k6Mp+vkeMEoI8dTTGXEauPlyywfjR+FaBThpYYfTMl//InOR+A/O9af7IYqQON"
    "n/B4/2h9gPUQEhRPXSIQhPIvfkgoRmTzl+5RKfDPctij7djKfsSldI8p2Yn2u4DvhijyctBfs/4KttTLj1gjGKheKIawXDqGfVWu"
    "HlPtdbMpnAK1cdy8F4xKnE+9/96D4oE2o2bGllVzqzpFQ9M03JwInpxxaVtwtx2Rik8nPPOagOnK6USAMu/mvcgKnNOaHrfUenco"
    "VVyJWpJsL3zp14EuHO/KrU7NHpwovCnEVefN++/KiBit4m7qfQkKUy6d7Fw+jgflsCmONM1bTUr/remejilNAUrDYPmNgS9C50wf"
    "6f6dwkwxDHxcfhxOlGjSac5BWSmILLZ0xEQqk41gj3FUHtu/aQHHQfr7WJSfHiuR9JdQDP8dFPw5GfHHMRu0GY161MhGT0q/I67u"
    "O9VwFPJkCn8vQE+ZynvLFg6gtefIGLsGVY8ozpg/J8nUOJddavpjiveeKQX8w7GNXmae9m7052h4BEA+2GkZ6r///r//B4Xhweg="
)


def _decode_world_maps() -> dict[str, tuple[int, int, list[tuple[float, list[tuple[float, float]]]]]]:
    raw = zlib.decompress(base64.b64decode(_WORLD_VEC_B64))
    data = json.loads(raw.decode("utf-8"))
    result = {}
    for key in ("m1", "m2"):
        mw, mh, entries = data[key]
        polys = []
        for val_x10, flat in entries:
            cx, cy = flat[0], flat[1]
            pts = [(float(cx), float(cy))]
            for i in range(2, len(flat), 2):
                cx += flat[i]
                cy += flat[i + 1]
                pts.append((float(cx), float(cy)))
            polys.append((val_x10 / 10.0, pts))
        result[key] = (mw, mh, polys)
    return result


def _resolve_colors_and_cmap():
    use_nma_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    use_nma_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if use_nma_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        colors = {
            "low": pal[1],
            "mid": pal[4],
            "high": pal[0],
            "world": "#111827",
            "elec": pal[1],
            "smr": pal[3],
            "s1": "#2C3E50",
            "s2": pal[3],
            "s3": pal[1],
            "s4": pal[2],
            "s5": "#9E9E9E",
        }
    else:
        # 100% 忠实采样自原图
        colors = {
            "low": "#7AB8F5",
            "mid": "#F49C96",
            "high": "#F56A61",
            "world": "#0E0E0E",
            "elec": "#78B7F5",
            "smr": "#6C8496",
            "s1": "#374E5A",
            "s2": "#728794",
            "s3": "#BAC7CF",
            "s4": "#B6BD36",
            "s5": "#9B9B9B",
        }

    if use_nma_cmap:
        cmap_name = os.environ.get("NMA_FIG_CMAP", "viridis")
        try:
            cmap = plt.get_cmap(cmap_name)
        except Exception:
            cmap = get_colormap()
    else:
        # 精确还原原图淡薰衣草紫 -> 白 -> 浅粉 -> 砖红 -> 深暗红渐变
        cmap = LinearSegmentedColormap.from_list(
            "ncc_shift",
            [
                (0.00, "#78201C"),
                (0.20, "#9F4943"),
                (0.46, "#C9928D"),
                (0.69, "#E9D1CF"),
                (0.84, "#FFFFFF"),
                (1.00, "#CFC8E6"),
            ],
        )
    return colors, cmap


def _draw_world_map(ax, mw, mh, polys, cmap, norm, title):
    ax.set_facecolor("#FFFFFF")
    for val, pts in polys:
        ax.add_patch(
            Polygon(
                pts,
                closed=True,
                facecolor=cmap(norm(val)),
                edgecolor="#141414",
                linewidth=0.52,
                joinstyle="round",
                zorder=2,
            )
        )
    ax.set_xlim(-6, mw + 6)
    ax.set_ylim(-6, mh + 6)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.axis("off")
    ax.set_title(title, fontsize=11.0, color="#111111", pad=4, fontweight="normal")


def _draw_colorbar(ax, cmap, norm):
    grad = np.linspace(8.0, -42.0, 256).reshape(-1, 1)
    ax.imshow(
        grad,
        aspect="auto",
        cmap=cmap,
        norm=norm,
        extent=[0, 1, -42.0, 8.0],
        origin="upper",
        interpolation="bicubic",
    )
    ax.set_xlim(0, 1)
    ax.set_ylim(-42.0, 8.0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    ticks = [(0, "0%"), (-10, "-10%"), (-20, "-20%"), (-30, "-30%"), (-40, "-40%")]
    for yv, lab in ticks:
        ax.plot([0.0, 0.22], [yv, yv], color="#FFFFFF", linewidth=1.0, solid_capstyle="butt", clip_on=False)
        ax.plot([0.78, 1.0], [yv, yv], color="#FFFFFF", linewidth=1.0, solid_capstyle="butt", clip_on=False)
        ax.text(
            1.22,
            yv,
            lab,
            ha="left",
            va="center",
            fontsize=8.6,
            color="#1A1A1A",
        )
    ax.text(
        1.15,
        13.0,
        "异质参数导致的\n2030–2100 节点\n投资变化幅度",
        ha="center",
        va="bottom",
        fontsize=9.0,
        color="#111111",
        linespacing=1.30,
    )


def _draw_panel_b(ax, colors):
    # 参考虚线：x=0, y=0, 对角线 y=x
    ax.axvline(0, color="#BCBCBC", linestyle="--", linewidth=0.95, zorder=1)
    ax.axhline(0, color="#BCBCBC", linestyle="--", linewidth=0.95, zorder=1)
    ax.plot([-1.2, 24.2], [-1.2, 24.2], color="#BCBCBC", linestyle="--", linewidth=0.95, zorder=1)

    groups = [
        ("低风险分区", (0.12, 4.70), (0.62, 0.90), colors["low"], (0.28, 7.15), "left"),
        ("全球均值", (3.70, 8.85), (3.98, 5.42), colors["world"], (4.55, 7.15), "left"),
        ("中风险分区", (7.30, 12.55), (6.72, 10.65), colors["mid"], (8.10, 14.35), "left"),
        ("高风险分区", (21.30, 33.80), (23.02, 24.75), colors["high"], (20.15, 35.80), "right"),
    ]

    for name, p_cur, p_2c, col, (lx, ly), ha in groups:
        ax.plot(
            [p_cur[0], p_2c[0]],
            [p_cur[1], p_2c[1]],
            color="#B0B0B0",
            linestyle=":",
            linewidth=1.1,
            zorder=2,
        )
        ax.scatter(p_cur[0], p_cur[1], s=145, marker="o", facecolor=col, edgecolor=col, linewidth=0.6, zorder=4)
        ax.scatter(p_2c[0], p_2c[1], s=195, marker="^", facecolor=col, edgecolor=col, linewidth=0.6, zorder=4)
        ax.text(lx, ly, name, color=col, fontsize=9.5, fontweight="normal", ha=ha, va="center")

    ax.set_xlim(-1.2, 24.2)
    ax.set_ylim(-1.2, 37.8)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xticklabels(["0%", "+5%", "+10%", "+15%", "+20%"], fontsize=9.0, color="#222222")
    ax.set_yticks([0, 10, 20, 30])
    ax.set_yticklabels(["0%", "+10%", "+20%", "+30%"], fontsize=9.0, color="#222222")
    ax.set_xlabel("异质参数导致的 2030–2100 均值主指标变化", fontsize=9.8, color="#111111", labelpad=6)
    ax.set_ylabel("异质参数导致的 2030–2100 均值副指标变化", fontsize=9.8, color="#111111", labelpad=6)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#444444")
    ax.spines["bottom"].set_color("#444444")
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(axis="both", width=0.85, length=3.8, color="#444444")

    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#000000", markersize=8.5, label="基准策略"),
        Line2D([0], [0], marker="^", color="none", markerfacecolor="#000000", markersize=9.5, label="强约束情景（无政策响应）"),
    ]
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.48, -0.168),
        ncol=2,
        frameon=False,
        fontsize=9.2,
        handletextpad=0.45,
        columnspacing=1.8,
    )


def _draw_panel_c(ax_l, ax_r, colors):
    yrs = np.array([2030, 2040, 2050, 2060, 2070, 2080, 2090, 2100], dtype=float)

    # 左图：基准策略
    elec_uni_l = np.array([0.02, 0.08, 0.14, 0.42, 1.05, 1.15, 2.50, 5.05])
    elec_dif_l = np.array([0.02, 0.08, 0.12, 0.30, 0.42, 0.54, 1.22, 2.72])
    smr_uni_l = np.array([0.24, 1.04, 1.26, 1.88, 2.66, 3.55, 5.15, 7.05])
    smr_dif_l = np.array([0.24, 0.86, 1.05, 1.62, 2.48, 2.90, 4.08, 5.62])

    # 右图：强约束情景（无政策响应）
    elec_uni_r = np.array([0.02, 0.22, 0.46, 1.52, 2.25, 3.35, 5.10, 11.10])
    elec_dif_r = np.array([0.02, 0.14, 0.24, 1.12, 1.50, 2.25, 3.92, 8.62])
    smr_uni_r = np.array([0.24, 1.48, 1.52, 0.16, 0.02, 0.0, 0.0, 0.0])
    smr_dif_r = np.array([0.24, 1.08, 1.10, 0.12, 0.01, 0.0, 0.0, 0.0])

    c_elec = colors["elec"]
    c_smr = colors["smr"]
    for ax, eu, ed, su, sd, title in [
        (ax_l, elec_uni_l, elec_dif_l, smr_uni_l, smr_dif_l, "基准策略"),
        (ax_r, elec_uni_r, elec_dif_r, smr_uni_r, smr_dif_r, "强约束情景\n（无政策响应）"),
    ]:
        ax.plot(yrs, su, color=c_smr, linestyle=(0, (3.2, 2.2)), linewidth=1.45, zorder=2)
        ax.plot(yrs, sd, color=c_smr, linestyle="-", linewidth=1.45, zorder=3)
        ax.plot(yrs, eu, color=c_elec, linestyle=(0, (3.2, 2.2)), linewidth=1.45, zorder=4)
        ax.plot(yrs, ed, color=c_elec, linestyle="-", linewidth=1.45, zorder=5)
        ax.set_xlim(2027, 2103)
        ax.set_ylim(-0.4, 11.9)
        ax.set_xticks([2040, 2060, 2080, 2100])
        ax.set_xticklabels(["2040", "2060", "2080", "2100"], fontsize=8.8, color="#222222")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_color("#444444")
        ax.spines["bottom"].set_linewidth(0.85)
        ax.tick_params(axis="x", width=0.85, length=3.5, color="#444444")
        ax.set_title(title, fontsize=10.5, color="#111111", pad=8, linespacing=1.22)

    ax_l.set_yticks([0, 3, 6, 9])
    ax_l.set_yticklabels(["0", "3", "6", "9"], fontsize=8.8, color="#222222")
    ax_l.spines["left"].set_color("#444444")
    ax_l.spines["left"].set_linewidth(0.85)
    ax_l.tick_params(axis="y", width=0.85, length=3.5, color="#444444")
    ax_l.set_ylabel("新型场景全局产出\n（EJ·yr$^{-1}$）", fontsize=9.8, color="#111111", labelpad=6, linespacing=1.25)

    ax_r.spines["left"].set_visible(False)
    ax_r.set_yticks([])
    ax_r.tick_params(axis="y", length=0)


def _draw_panel_d(axes, colors):
    groups = [
        ("全球\n基准策略", [20, 50, 30, 0, 0], [16, 55, 28, 1, 0], "7.9 EJ", "8.3 EJ"),
        ("全球\n强约束情景\n（无响应）", [28, 56, 15, 1, 0], [29, 57, 14, 0, 0], "10.1 EJ", "12.0 EJ"),
        ("高风险分区\n基准策略", [15, 43, 42, 0, 0], [12, 49, 38, 1, 0], "2.3 EJ", "2.5 EJ"),
        ("高风险分区\n强约束情景\n（无响应）", [35, 46, 18, 1, 0], [35, 50, 15, 0, 0], "2.5 EJ", "3.5 EJ"),
    ]
    stack_cols = [colors["s4"], colors["s3"], colors["s2"], colors["s1"], colors["s5"]]

    for idx, (ax, (title, left_v, right_v, tot_l, tot_r)) in enumerate(zip(axes, groups)):
        xs = [0.0, 1.0]
        bw = 0.86
        for xi, vals, tot_lab in [(xs[0], left_v, tot_l), (xs[1], right_v, tot_r)]:
            bottom = 0.0
            for v, col in zip(vals, stack_cols):
                if v > 0:
                    ax.bar(xi, v, width=bw, bottom=bottom, color=col, edgecolor="none", zorder=2)
                    if v >= 10:
                        ax.text(
                            xi,
                            bottom + v * 0.5,
                            f"{v}%",
                            ha="center",
                            va="center",
                            fontsize=8.2,
                            color="#111111",
                            bbox=dict(
                                boxstyle="round,pad=0.18,rounding_size=0.18",
                                facecolor="#FFFFFF",
                                edgecolor="#1A1A1A",
                                linewidth=0.75,
                            ),
                            zorder=4,
                        )
                    bottom += v
            ax.text(xi, bottom + 2.2, tot_lab, ha="center", va="bottom", fontsize=8.3, color="#111111")

        ax.set_xlim(-0.55, 1.55)
        ax.set_ylim(0, 108)
        ax.set_xticks(xs)
        ax.set_xticklabels(
            ["统一低风险参数", "异质分区参数"],
            fontsize=8.0,
            color="#1E1E1E",
            rotation=42,
            ha="right",
            rotation_mode="anchor",
        )
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_color("#444444")
        ax.spines["bottom"].set_linewidth(0.8)
        ax.tick_params(axis="x", width=0.8, length=3.2, color="#444444", pad=2)
        ax.set_title(title, fontsize=8.8, color="#111111", pad=8, linespacing=1.18)

        if idx == 0:
            ax.set_yticks([0, 25, 50, 75, 100])
            ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=8.8, color="#222222")
            ax.spines["left"].set_color("#444444")
            ax.spines["left"].set_linewidth(0.8)
            ax.tick_params(axis="y", width=0.8, length=3.2, color="#444444")
            ax.set_ylabel("2100 年集中式输出结构占比", fontsize=9.6, color="#111111", labelpad=6)
        else:
            ax.spines["left"].set_visible(False)
            ax.set_yticks([])
            ax.tick_params(axis="y", length=0)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00064.png")
    colors, cmap = _resolve_colors_and_cmap()
    world_maps = _decode_world_maps()
    norm = Normalize(vmin=-42.0, vmax=8.0)

    # 严格匹配原图 2166×1585 纵横比 (ar = 1.367)
    fig = plt.figure(figsize=(12.30, 9.00), facecolor="#FFFFFF")

    # 面板 a：左上两幅世界地图 + 共享垂直色条（放大地图并居中对齐色条）
    ax_map1 = fig.add_axes([0.008, 0.700, 0.362, 0.228])
    ax_map2 = fig.add_axes([0.008, 0.455, 0.362, 0.228])
    ax_cb = fig.add_axes([0.376, 0.568, 0.019, 0.138])
    mw1, mh1, polys1 = world_maps["m1"]
    mw2, mh2, polys2 = world_maps["m2"]
    _draw_world_map(ax_map1, mw1, mh1, polys1, cmap, norm, "基准策略")
    _draw_world_map(ax_map2, mw2, mh2, polys2, cmap, norm, "强约束情景（无政策响应）")
    _draw_colorbar(ax_cb, cmap, norm)

    # 面板 b：右上散点配对图
    ax_b = fig.add_axes([0.558, 0.578, 0.415, 0.348])
    _draw_panel_b(ax_b, colors)

    # 面板 c：左下双子图折线图
    ax_cl = fig.add_axes([0.072, 0.165, 0.188, 0.218])
    ax_cr = fig.add_axes([0.282, 0.165, 0.188, 0.218])
    _draw_panel_c(ax_cl, ax_cr, colors)

    # 面板 c 底部双列图例
    c_left_handles = [
        Line2D([0], [0], color=colors["elec"], linewidth=1.7, label="路径 A（电解协同）"),
        Line2D([0], [0], color=colors["smr"], linewidth=1.7, label="路径 B（重整基线）"),
    ]
    c_right_handles = [
        Line2D([0], [0], color="#1A1A1A", linestyle=(0, (3.2, 2.2)), linewidth=1.4, label="统一低风险参数"),
        Line2D([0], [0], color="#1A1A1A", linestyle="-", linewidth=1.4, label="异质分区参数"),
    ]
    fig.legend(
        handles=c_left_handles,
        loc="upper left",
        bbox_to_anchor=(0.095, 0.095),
        frameon=False,
        fontsize=8.9,
        handlelength=1.8,
        labelspacing=0.45,
    )
    fig.legend(
        handles=c_right_handles,
        loc="upper left",
        bbox_to_anchor=(0.285, 0.095),
        frameon=False,
        fontsize=8.9,
        handlelength=1.8,
        labelspacing=0.45,
    )

    # 面板 d：右下 4 组堆叠柱状图
    d_x0 = 0.556
    d_w = 0.094
    d_gap = 0.015
    axes_d = [
        fig.add_axes([d_x0 + i * (d_w + d_gap), 0.165, d_w, 0.218])
        for i in range(4)
    ]
    _draw_panel_d(axes_d, colors)

    # 面板 d 底部横向图例
    d_handles = [
        Patch(facecolor=colors["s1"], edgecolor="none", label="组分 I"),
        Patch(facecolor=colors["s2"], edgecolor="none", label="组分 II"),
        Patch(facecolor=colors["s3"], edgecolor="none", label="组分 III"),
        Patch(facecolor=colors["s4"], edgecolor="none", label="组分 IV"),
        Patch(facecolor=colors["s5"], edgecolor="none", label="其他"),
    ]
    fig.legend(
        handles=d_handles,
        loc="center",
        bbox_to_anchor=(0.768, 0.032),
        ncol=5,
        frameon=False,
        fontsize=9.0,
        handlelength=1.1,
        handleheight=1.1,
        handletextpad=0.45,
        columnspacing=1.5,
    )

    # 面板字母标注 a, b, c, d（左上角粗体小写，严谨对齐）
    fig.text(0.010, 0.960, "a", fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.492, 0.960, "b", fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.010, 0.440, "c", fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.492, 0.440, "d", fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
