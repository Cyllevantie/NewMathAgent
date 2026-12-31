# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as Curve
from matplotlib.patches import PathPatch
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(5)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.92, .71, .55, .35, .12])
    return ["#f1ce92", "#a9b3b9", "#97a4ab", "#758c9a", "#587988"]


# Approximate sample centers in the reference diagram, grouped by shade.
groups = [
    """48,357 91,159 95,390 108,242 130,275 132,365 134,271 137,419 139,275
    141,510 147,194 167,221 174,118 180,316 205,157 207,481 208,262 223,510
    248,485 252,480 252,501 260,180 279,74 283,79 335,554 370,119 380,521
    398,90 409,533 422,117 423,175 437,509 456,458 458,142 462,101 472,429
    492,205 497,198 497,252 497,458 500,158 501,202 501,388 501,507 513,230
    514,328 534,390 541,100 541,245 542,429 545,142 562,286 568,316 583,470 584,197""",
    """206,319 223,363 227,328 241,325 248,240 250,209 255,258 258,292 266,186
    274,357 275,293 277,378 277,445 281,275 284,369 295,363 297,236 299,217
    310,463 311,177 319,450 326,432 331,227 338,232 341,453 346,407 346,440
    351,221 356,469 362,416 365,216 366,175 376,414 376,483 381,419 388,181
    390,247 393,450 397,412 398,260 402,467 403,410 404,259 405,264 413,243
    419,392 428,304 437,214 437,255 437,412 439,357 442,282 442,342 448,413
    460,383 464,243 471,299 472,388 474,285 488,342 492,290 494,349 495,313 504,318""",
    """218,283 265,323 270,337 272,258 279,333 297,254 301,371 301,390 303,406
    310,203 312,395 313,426 326,390 328,238 333,395 337,205 347,449 348,217
    362,448 363,428 368,235 375,233 382,224 390,259 393,408 393,423 397,207
    416,259 416,281 416,448 424,290 429,370 432,386 433,330 434,320 437,378
    442,291 446,306 449,357 459,266 460,319 435,345 442,288 299,406 338,351""",
    """284,314 289,349 291,308 307,268 311,299 312,357 333,369 337,279 341,250
    343,334 347,327 347,388 350,252 351,364 352,352 360,286 362,363 371,309
    380,323 391,284 392,377 394,309 394,398 397,383 399,283 399,341 404,288
    405,295 410,310 416,307 417,341 418,353 421,316 396,305 373,289 367,345
    407,318 346,339 370,314 411,324 336,353 391,257 401,358 378,294 395,316""",
    """297,331 301,308 303,339 312,313 314,327 315,287 315,307 319,368 320,363
    323,296 324,352 326,291 327,323 327,347 328,270 330,298 331,332 331,363
    332,254 334,345 335,296 335,325 338,310 341,283 341,384 342,370 343,274
    344,357 346,289 346,381 347,350 348,306 348,375 351,266 352,336 353,318
    355,239 355,342 356,259 356,331 356,356 356,381 360,304 363,338 363,346
    363,396 364,265 366,342 367,333 367,351 368,261 368,296 369,319 369,324
    369,386 370,249 370,287 370,401 371,364 371,377 372,332 374,295 375,388
    376,264 376,348 376,358 378,367 379,392 380,333 380,385 381,280 382,339
    383,251 383,296 384,361 390,298 390,326 390,333 391,351 392,340 394,357
    395,271 395,371 396,318 398,303 398,353 399,361 401,315 402,308 403,333
    404,361 404,369 405,341 405,380 408,302 409,323 412,361 412,372 415,318
    418,376 423,324 428,343 300,329 329,267 340,276 356,261 372,244 380,288
    386,293 403,319 396,332 401,339 390,382 374,362 369,361 352,350 337,361
    342,381 353,311 325,294 332,349 314,363 374,266 402,327 356,339 379,379 356,347 364,354 375,341 378,357 366,392 388,356 345,367 385,300 346,357 350,334 342,344 330,352 419,322 405,313"""
]


def draw():
    scale = .72
    fig = plt.figure(figsize=(6.29, 5.99))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 629), ylim=(599, 0))
    ax.set_axis_off()
    ink = "#231f20"
    for group, shade in zip(groups, colors()):
        xy = np.fromstring(group.replace(",", " "), sep=" ").reshape(-1, 2) + .5
        ax.scatter(*xy.T, s=(9.7 * scale)**2, color=[shade], linewidths=0)

    def stroke(points, width, style="solid"):
        curve = Curve(points, [Curve.MOVETO] + [Curve.CURVE4]*(len(points)-1))
        ax.add_patch(PathPatch(curve, fill=False, edgecolor=ink, lw=width*scale,
                               linestyle=style, capstyle="round", zorder=2))

    stroke([(198,332), (197,297),(221,251),(230,222),
            (240,193),(256,181),(289,173),
            (338,159),(385,159),(424,182),
            (455,200),(465,235),(488,262),
            (506,284),(519,328),(502,370),
            (492,393),(467,414),(446,445),
            (421,482),(403,497),(356,493),
            (297,488),(274,489),(256,431),
            (248,405),(238,387),(223,372),
            (211,355),(204,343),(198,332)], 3.5, (0,(2.4,3.35)))
    stroke([(172,384),(221,338),(247,328),(328,317)], 2.4)
    ax.plot([316,328,318], [313,317,323], color=ink, lw=2.3*scale, zorder=3)
    ax.text(40,49,"a",color=ink,fontsize=38*scale,weight="black",
            fontfamily="DejaVu Sans",va="center")
    for char, x, y, angle in zip("适用域", [287,348,410], [157,146,157], [16,1,-20]):
        ax.text(x,y,char,fontsize=25*scale,color=ink,rotation=angle,
                ha="center",va="center",rotation_mode="anchor")
    ax.text(457,89,"域外",color=ink,fontsize=26*scale,rotation=-24,ha="center",va="center")
    ax.text(159,419,"训练\n样本",color=ink,fontsize=25*scale,linespacing=1.1,ha="center",va="center")
    return fig


if __name__ == "__main__":
    fig = draw()
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

