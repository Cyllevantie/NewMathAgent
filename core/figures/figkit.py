"""Point-calibrated Matplotlib publication canvas synchronized with the unified scientific color context."""

from __future__ import annotations

import pathlib
from typing import Any, Mapping, Sequence

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.colors import to_hex, to_rgb  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from core.figures.color_context import resolve_effective_color_context
from core.figures.palette_engine import build_matplotlib_colormap
from lib.visualization.quality import encode_pdf_figure_metadata

_PT_PER_MM = 72.0 / 25.4
FONTS = pathlib.Path(__file__).resolve().parent / "html_templates" / "fonts"
FAMILY = "Lexend"
_profile_faces: list[Any] = []
_ACTIVE_PALETTE_ID: str = ""

TEXT_WIDTH = 453.54  # pt (~160mm full column default)

INK = "#111827"
GREY = "#5A6577"
LEADER = "#3C4654"
RULE = "#94A3B8"
PALE = "#E2E8F0"
BLUE = "#1D4E89"
ORANGE = "#D97706"
PALETTE: tuple[str, ...] = ("#1D4E89", "#2A9D8F", "#D97706", "#B91C1C", "#64748B", "#7C3AED")
RANK_ANCHORS: list[str] = ["#1F2C6E", "#6B74B4", "#C9B28C", "#EFD07A"]

MIN_TYPE = 8.0
FS = {"head": 9.5, "title": 9.5, "label": 9.0, "tick": 8.2, "note": 8.2, "small": 8.0}
LW = {"spine": 0.85, "tick": 0.8, "line": 1.6, "thin": 0.75, "rule": 0.65, "leader": 0.65, "edge": 0.6, "ring": 0.85}
MARK = 4.8
NAMED = 5.8
TINT = 0.50
SHADE = 0.30
TICK = 3.2
OFFSET = 5.0

KINDS: dict[str, tuple[str, str, str]] = {"a": ("o", BLUE, "Primary"), "b": ("s", ORANGE, "Baseline")}


def use(
    width: float | None = None,
    *,
    width_mm: float | None = None,
    kinds: Mapping[str, tuple[str, str, str]] | None = None,
    palette_id: str | None = None,
    cmap_id: str | None = None,
    config_dir: pathlib.Path | None = None,
    lang: str = "zh",
    faces: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Configure printed slot width (pt or mm), active scientific color palette/colormap, marks, and publication fonts."""
    global TEXT_WIDTH, BLUE, ORANGE, PALETTE, RANK_ANCHORS, _ACTIVE_PALETTE_ID

    color_ctx = resolve_effective_color_context(
        palette_id=palette_id,
        cmap_id=cmap_id,
        config_dir=config_dir,
        respect_env=True,
        inherit_ui_prefs=False,
    )
    _ACTIVE_PALETTE_ID = str(color_ctx.palette_id or "")
    PALETTE = tuple(color_ctx.colors) if color_ctx.colors else PALETTE
    BLUE = PALETTE[0]
    ORANGE = PALETTE[2] if len(PALETTE) > 2 else (PALETTE[1] if len(PALETTE) > 1 else ORANGE)
    if len(color_ctx.cmap_stops) >= 2:
        RANK_ANCHORS = list(color_ctx.cmap_stops)

    manager = font_manager.fontManager
    if faces is None:
        family = FAMILY
        cand_files = [
            (FONTS / f"Lexend-{style}.ttf", weight)
            for style, weight in (("Regular", 400), ("SemiBold", 600), ("Bold", 700))
            if (FONTS / f"Lexend-{style}.ttf").is_file()
        ]
    else:
        for p in faces.values():
            manager.addfont(str(pathlib.Path(p).resolve()))
        family = font_manager.FontProperties(fname=faces["reg"]).get_name()
        cand_files = [
            (pathlib.Path(faces[role]).resolve(), weight)
            for role, weight in (("reg", 400), ("bold", 700))
            if role in faces
        ]

    entries = [font_manager.FontEntry(fname=str(p), name=family, weight=w, size="scalable") for p, w in cand_files]
    for entry in _profile_faces:
        if entry in manager.ttflist:
            manager.ttflist.remove(entry)
    _profile_faces[:] = entries
    if entries:
        manager.ttflist[:0] = entries

    if width_mm is not None and float(width_mm) > 20.0:
        TEXT_WIDTH = float(width_mm) * _PT_PER_MM
    elif width is not None and float(width) > 40.0:
        TEXT_WIDTH = float(width)

    if kinds:
        KINDS.clear()
        KINDS.update(kinds)
    else:
        KINDS["a"] = ("o", BLUE, KINDS.get("a", ("o", BLUE, "Primary"))[2])
        KINDS["b"] = ("s", ORANGE, KINDS.get("b", ("s", ORANGE, "Baseline"))[2])

    serif_stack = (
        ["SimSun", "STSong", "Noto Serif SC", "Times New Roman", "STIXGeneral", "DejaVu Serif"]
        if str(lang).lower().startswith("zh")
        else ["Times New Roman", "STIXGeneral", "DejaVu Serif"]
    )
    sans_stack = (
        ["SimHei", "Microsoft YaHei", "Noto Sans CJK SC", family, "DejaVu Sans"]
        if str(lang).lower().startswith("zh")
        else [family, "DejaVu Sans", "Liberation Sans"]
    )
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": serif_stack,
            "font.sans-serif": sans_stack,
            "mathtext.fontset": "stix",
            "font.size": FS["tick"],
            "text.color": INK,
            "axes.edgecolor": INK,
            "axes.labelcolor": INK,
            "axes.linewidth": LW["spine"],
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.labelsize": FS["label"],
            "axes.titlesize": FS["title"],
            "axes.unicode_minus": False,
            "xtick.color": INK,
            "ytick.color": INK,
            "xtick.direction": "out",
            "ytick.direction": "out",
            "xtick.major.size": TICK,
            "ytick.major.size": TICK,
            "xtick.major.width": LW["tick"],
            "ytick.major.width": LW["tick"],
            "xtick.major.pad": 2.2,
            "ytick.major.pad": 2.2,
            "xtick.labelsize": FS["tick"],
            "ytick.labelsize": FS["tick"],
            "lines.linewidth": LW["line"],
            "lines.solid_capstyle": "round",
            "lines.markersize": MARK,
            "legend.frameon": False,
            "legend.fontsize": FS["note"],
            "mathtext.default": "regular",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "figure.dpi": 72,
            "savefig.dpi": 300,
            "figure.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )
    return {
        "width_pt": TEXT_WIDTH,
        "width_mm": round(TEXT_WIDTH / _PT_PER_MM, 2),
        "palette_id": color_ctx.palette_id,
        "colors": list(PALETTE),
        "cmap_id": color_ctx.cmap_id,
        "cmap": build_matplotlib_colormap(
            color_ctx.cmap_id,
            custom_stops=list(color_ctx.cmap_stops) if color_ctx.cmap_stops else None,
            config_dir=color_ctx.config_dir,
        ),
    }


class Canvas:
    """Point-calibrated publication canvas (x runs right, y runs down from the top-left corner)."""

    def __init__(self, height: float, width: float | None = None):
        self.W = float(width or TEXT_WIDTH)
        self.H = float(height)
        self.fig = plt.figure(figsize=(self.W / 72.0, self.H / 72.0))

    def axes(self, x: float, y: float, w: float, h: float, offset: float = OFFSET) -> Any:
        ax = self.fig.add_axes([x / self.W, 1.0 - (y + h) / self.H, w / self.W, h / self.H])
        for side in ("left", "bottom"):
            ax.spines[side].set_position(("outward", offset))
        return ax

    def text(
        self,
        x: float,
        y: float,
        s: str,
        size: float = FS["note"],
        weight: str = "normal",
        ha: str = "left",
        va: str = "baseline",
        color: str = INK,
        **kw: Any,
    ) -> Any:
        return self.fig.text(
            x / self.W,
            1.0 - y / self.H,
            s,
            fontsize=size,
            fontweight=weight,
            ha=ha,
            va=va,
            color=color,
            **kw,
        )

    def rule(self, x0: float, x1: float, y: float, lw: float = LW["rule"], color: str = RULE) -> None:
        self.fig.add_artist(
            Line2D(
                [x0 / self.W, x1 / self.W],
                [1.0 - y / self.H, 1.0 - y / self.H],
                lw=lw,
                color=color,
                solid_capstyle="butt",
            )
        )

    def header(self, x: float, y: float, s: str) -> Any:
        return self.text(x, y, s, FS["head"], "bold")

    def panel_title(self, x: float, y: float, letter: str, title: str) -> None:
        self.text(x, y, f"({letter})", FS["title"], "bold")
        self.text(x + 15.5, y, title, FS["title"])

    def key(self, x: float, y: float, kinds: Sequence[str] | None = None, align: str = "right", gap: float = 14.0) -> None:
        items = []
        for k in kinds or list(KINDS):
            t = self.text(0, y, KINDS[k][2], FS["note"])
            items.append((k, t, text_width(KINDS[k][2], FS["note"])))
        lead = MARK + 3.2
        total = sum(lead + w for _, _, w in items) + gap * max(0, len(items) - 1)
        cx = x - total if align == "right" else x
        for k, t, w in items:
            marker, color, _ = KINDS[k]
            self.fig.add_artist(
                Line2D(
                    [(cx + MARK / 2.0) / self.W],
                    [1.0 - (y - 2.5) / self.H],
                    marker=marker,
                    ls="",
                    ms=MARK if marker == "o" else MARK * 0.886,
                    mfc=tint(color),
                    mec=color,
                    mew=LW["edge"],
                    transform=self.fig.transFigure,
                )
            )
            t.set_x((cx + lead) / self.W)
            cx += lead + w + gap

    def save(self, path: str | pathlib.Path) -> pathlib.Path:
        out = pathlib.Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        meta = (
            {
                "Keywords": encode_pdf_figure_metadata(
                    placed_width_mm=self.W / _PT_PER_MM,
                    palette=_ACTIVE_PALETTE_ID or None,
                )
            }
            if out.suffix.lower() == ".pdf"
            else None
        )
        self.fig.savefig(out, metadata=meta)
        plt.close(self.fig)
        return out


def text_width(s: str, size: float, weight: str = "normal") -> float:
    """Measure exact printed width of text in points from glyph outlines."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath

    family = _profile_faces[0].name if _profile_faces else FAMILY
    box = TextPath((0, 0), s, size=size, prop=FontProperties(family=family, weight=weight)).get_extents()
    return float(box.x1)


def axis_label(name: str, better: str | None = None, sub: str | None = None) -> str:
    """Build an axis label with optional direction-of-improvement arrow and unit subline."""
    arrow = {"low": " \u2190", "high": " \u2192", None: ""}[better]
    return name + arrow + (f"\n{sub}" if sub else "")


def frame(ax: Any, xticks: Sequence[float], yticks: Sequence[float], xfmt: str = "%g", yfmt: str = "%g") -> None:
    """Set explicit ticks and clip spines strictly to the first and last ticks (range frame)."""
    ax.set_xticks(xticks)
    ax.set_yticks(yticks)
    ax.set_xticklabels([(xfmt % v).replace("-", "\u2212") for v in xticks])
    ax.set_yticklabels([(yfmt % v).replace("-", "\u2212") for v in yticks])
    ax.spines["bottom"].set_bounds(min(xticks), max(xticks))
    ax.spines["left"].set_bounds(min(yticks), max(yticks))


def tint(color: str, t: float = TINT) -> str:
    """Blend a color by fraction t toward white."""
    r, g, b = to_rgb(color)
    return to_hex((r + (1.0 - r) * t, g + (1.0 - g) * t, b + (1.0 - b) * t))


def shade(color: str, t: float = SHADE) -> str:
    """Blend a color by fraction t toward black."""
    return to_hex(tuple(v * (1.0 - t) for v in to_rgb(color)))


def points(ax: Any, x: Sequence[float], y: Sequence[float], kind: str, named: bool = False) -> Any:
    """Plot ordinary marks tinted and named focal marks larger, deeper, and ringed in white."""
    marker, color, _ = KINDS[kind]
    d = NAMED if named else MARK
    side = d if marker == "o" else d * 0.886
    idx = list(KINDS).index(kind) if kind in KINDS else 0
    return ax.scatter(
        x,
        y,
        s=side ** 2,
        marker=marker,
        facecolors=shade(color) if named else tint(color),
        edgecolors="white" if named else color,
        linewidths=LW["ring"] if named else LW["edge"],
        zorder=5 if named else 4 - idx * 0.1,
        clip_on=False,
    )


def beside(ax: Any, xy: tuple[float, float], s: str, side: str = "right", dy: float = 0.0) -> Any:
    """Place a direct label cleanly beside a mark without a leader line."""
    gap = NAMED / 2.0 + 3.0
    dx, ha = (gap, "left") if side == "right" else (-gap, "right")
    return ax.annotate(
        s,
        xy,
        xytext=(dx, dy),
        textcoords="offset points",
        ha=ha,
        va="center",
        fontsize=FS["note"],
        linespacing=1.12,
        zorder=6,
    )


def callout(
    ax: Any,
    xy: tuple[float, float],
    s: str,
    to: str = "up",
    length: float = 12.0,
    ha: str | None = None,
    shift: float = 0.0,
) -> Any:
    """Label a point with a crisp straight leader line."""
    ux, uy = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}[to]
    ax.annotate(
        "",
        xy,
        xytext=(ux * length, uy * length),
        textcoords="offset points",
        zorder=6,
        arrowprops={"arrowstyle": "-", "lw": LW["leader"], "color": LEADER, "shrinkA": 0.0, "shrinkB": NAMED / 2.0 + 1.4},
    )
    far = length + 1.8
    if uy:
        return ax.annotate(
            s,
            xy,
            xytext=(shift, uy * far),
            textcoords="offset points",
            ha=ha or "center",
            va="bottom" if uy > 0 else "top",
            fontsize=FS["note"],
            linespacing=1.12,
            zorder=6,
        )
    return ax.annotate(
        s,
        xy,
        xytext=(ux * far, shift),
        textcoords="offset points",
        ha="left" if ux > 0 else "right",
        va="center",
        fontsize=FS["note"],
        linespacing=1.12,
        zorder=6,
    )


def stat(ax: Any, s: str, x: float = 1.0) -> Any:
    """Place a concise panel summary statistic at the upper-right of the plotting area."""
    return ax.text(x, 1.0, s, transform=ax.transAxes, ha="right", va="top", fontsize=FS["note"])


def xlabel(ax: Any, s: str, xticks: Sequence[float]) -> Any:
    """Center the x-axis label on the range-frame spine rather than the full axes box."""
    lo, hi = ax.get_xlim()
    return ax.set_xlabel(s, labelpad=3.2, x=((min(xticks) + max(xticks)) / 2.0 - lo) / max(1e-9, hi - lo))


def reference(ax: Any, y: float, x0: float, x1: float) -> Any:
    """Draw a subtle horizontal dashed reference line in data coordinates."""
    return ax.plot([x0, x1], [y, y], color=RULE, lw=LW["thin"], dashes=(3, 2), zorder=1, solid_capstyle="butt")


_M1 = np.array(
    (
        (0.4122214708, 0.5363325363, 0.0514459929),
        (0.2119034982, 0.6806995451, 0.1073969566),
        (0.0883024619, 0.2817188376, 0.6299787005),
    )
)
_M2 = np.array(
    (
        (0.2104542553, 0.7936177850, -0.0040720468),
        (1.9779984951, -2.4285922050, 0.4505937099),
        (0.0259040371, 0.7827717662, -0.8086757660),
    )
)


def to_oklab(hex_color: str) -> np.ndarray:
    c = np.array(to_rgb(hex_color))
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return _M2 @ np.cbrt(_M1 @ c)


def from_oklab(ok: np.ndarray) -> str:
    lin = np.clip(np.linalg.inv(_M1) @ ((np.linalg.inv(_M2) @ ok) ** 3), 0.0, 1.0)
    return to_hex(np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1.0 / 2.4) - 0.055))


def ramp(n: int, anchors: Sequence[str] | None = None) -> list[str]:
    """Interpolate n perceptually uniform colors in OKLab using active colormap stops by default."""
    anc = list(anchors) if anchors else list(RANK_ANCHORS)
    if len(anc) < 2:
        anc = ["#1F2C6E", "#EFD07A"]
    oks = [to_oklab(a) for a in anc]
    segs = len(oks) - 1
    out: list[str] = []
    for u in np.linspace(0.0, 1.0, max(1, int(n))):
        k = min(int(u * segs), segs - 1)
        t = u * segs - k
        out.append(from_oklab(oks[k] * (1.0 - t) + oks[k + 1] * t))
    return out
