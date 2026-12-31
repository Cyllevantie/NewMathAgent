# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#EF0000", "#356598", "#999999"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(3)]
    elif os.getenv("NMA_FIG_CMAP"):
        colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.85, .48, .15])
    return colors


# 按方位角区间估读。纵轴无刻度，使用距图顶的相对位置。
# 各列依次为一组局部峰谷，空格分隔相邻列，逗号分隔不连续点簇。
bands = [
    [(-74, '230-256 218-251 217,238-270 232-246 247-273 237-263 189-217,232-252 247-277 261-274 211-254 242-269 241-257 245-259'),
     (-44, '237-253 248-270 239-261 189-205,220,241'),
     (-28, '212-228 220-256 234-247 216-244 187-209,223-234 230-266 186-202,218-249 212-248 214-242 221-234 164-190,220-232 173-210 145-163,179 109-135,147-159'),
     (6, '105-121,133-145 144-166,180-205 177-205 172,200-219 138-154,176-183,226 226-248 193-215,222-252 213-238 211-253 175-199,208-243 220,246-254 220-239'),
     (40, '210-216,234-247 217-245 159-165,182-199,221-231,259-265 214-258 234-263 234-255 249-273 185,203-211,230-239,252-271 256-272 190-207,238-271 202-254 152-172,190-231,244,259 192,216-235 217-229,253-269 231-248 225-247,264-274 216-253 222-230,243-265 216-230,244-261 203-228,244-260')],
    [(-74, '424-444,458-476 425-448,464 429-445,458-487 450-477,499-510 404-444,472-476 467-518 438-477 384-391,403-415,451-464 395-420,434-441,453-470 458-477 468-509 470-488,509-518 450-491 457-499 480'),
     (-44, '474-490 457-505 471-492 472-485'),
     (-28, '457-482 438-447,460-474 403-428,435-444,459-478 420-475 430-450,465-481 403-419,430-446 410-444 390-414 360-385,394 398-409,435-470 418-443 417-453 403-434 421-429'),
     (6, '424,438-472 400-412,423-452 432-457 412-458 401-419,438,454,467-485 394-422 404-430,446 403-426 404-423,451,466 440-452 426-450,462-481 473'),
     (40, '487-502 407-419,430-471 411-447,457-472 431-474 404,419-443,454-464 434,477-481,493 438,477-489,510-542 449-470,479-490 429-446,457-484 458-483 457-491 446-457,469-479,489-508 406-436,477,504 447-459,477,504,524-536 437-461 416-457 436-451,475-486 426-437,448,467 486-502 495-524')]
    ,
    [(-74, '658-686,708-714 674-697 684-712 672-703 692-724 707-733 663-676,692-701 670-695 695-715 705-719 693-724 695-710 695-704 717-741'),
     (-44, '711-732 681-708 687-696 668-679,690-698'),
     (-28, '682-715 661-675,688-728 664-670,692-712 634-654,666 661-703 665,686,713-733 684-710,718 705-725 702-718 638-660,674-692 680-715 717-738 699-731 685-709,723-730 729'),
     (6, '716-721 713-732 658-689,706-725 684-708 698-727 682-716,724-735 647-682,694 669-680,692-716 648-666,679 677-694 673-697 694-710'),
     (40, '690-706 669-695 647-663,672-691 649-678 672-707 629,643-653,683-700 654-662,683-696 680-696 683-695,704-722 651-674,682-702 650-660,683 649-678 666-688 692-711 663-695 624-646,653-680,690-708 682-719 578-584,600-612,622,648,687,704-720 667,692,708-720')]
]


def sample_band(groups, rng):
    angles, levels = [], []
    for start, columns in groups:
        stop = {-74: -50 if groups is bands[0] else -48, -44: -39, -28: -6.5, 6: 29, 40: 74.5}[start]
        for a0, column in zip(np.linspace(start, stop, len(columns.split())), columns.split()):
            x = a0 + rng.uniform(-.32, .32)
            for span in column.split(','):
                values = list(map(int, span.split('-')))
                lo, hi = values[0], values[-1]
                n = 1 + int(np.ceil((hi-lo)/4.8))
                a = x + rng.normal(0, .29, n)
                y = np.linspace(lo, hi, n) + rng.uniform(-1, 1, n)
                angles.extend(a)
                levels.extend(y)
    return angles, levels


def main():
    colors = _resolve_colors()
    rng = np.random.default_rng(9009)
    fig = plt.figure(figsize=(8.65, 9.45), dpi=100)
    ax = fig.add_axes([42.7/865, 189.3/945, 776/865, 713.2/945])
    ax.set(xlim=(-75, 75), ylim=(755.7, 42.5), yticks=[])
    for spine in ax.spines.values():
        spine.set_linewidth(2.1)
    ax.set_xticks(np.arange(-60, 61, 30))
    ax.set_xticks(np.arange(-70, 71, 10), minor=True)
    ax.tick_params(axis='x', direction='in', width=2.1, length=10, labelsize=41, pad=7)
    ax.tick_params(axis='x', which='minor', direction='in', width=2.1, length=5.8)
    for label in ax.get_xticklabels():
        label.set_fontfamily('Arial')
    ax.set_xlabel('方位角（°）', fontsize=40, labelpad=7)
    for groups, color, title, x, y in zip(bands, colors, ['双层组', '中间组', '表面修饰层组'],
                                           [-70, -54, -72.5], [103, 345, 572]):
        a, b = sample_band(groups, rng)
        edge = np.array(matplotlib.colors.to_rgb(color))*.95
        ax.scatter(a, b, s=94, marker='8', c=[color], linewidths=.55, edgecolors=[edge])
        ax.text(x, y, title, color=color, fontsize=43, va='center')
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.text(.0001, .0001, " ", fontsize=.1, va="bottom")
    fig.text(.9999, .9999, " ", fontsize=.1, va="top", ha="right")
    fig.savefig(out_png, dpi=240, bbox_inches='tight', pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == '__main__':
    main()

