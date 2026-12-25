import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import butter, filtfilt, iirnotch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal or cmap_name:
        pal = get_palette("auto")
        c_raw = pal[0]
        c_bp = pal[1]
        c_bs = pal[2]
        c_damp = pal[3]
        if cmap_name:
            cm = plt.get_cmap(cmap_name)
            bg2 = mcolors.to_hex(
                0.70 * np.array(cm(0.28)[:3]) + 0.30 * np.array([1.0, 1.0, 1.0])
            )
            bg3 = mcolors.to_hex(
                0.55 * np.array(cm(0.62)[:3]) + 0.45 * np.array([1.0, 1.0, 1.0])
            )
            bg4 = mcolors.to_hex(
                0.70 * np.array(cm(0.82)[:3]) + 0.30 * np.array([1.0, 1.0, 1.0])
            )
        else:
            r2 = np.array(mcolors.to_rgb(pal[0]))
            r3 = np.array(mcolors.to_rgb(pal[1]))
            r4 = np.array(mcolors.to_rgb(pal[2]))
            bg2 = mcolors.to_hex(0.30 * r2 + 0.70 * np.ones(3))
            bg3 = mcolors.to_hex(0.24 * r3 + 0.76 * np.ones(3))
            bg4 = mcolors.to_hex(0.30 * r4 + 0.70 * np.ones(3))
        return {
            "raw": c_raw,
            "bp": c_bp,
            "bs": c_bs,
            "damp": c_damp,
            "bg": ["#FFFFFF", bg2, bg3, bg4],
            "txt_raw": c_raw,
            "txt_damp": c_damp,
        }
    return {
        "raw": "#808080",
        "bp": "#262626",
        "bs": "#1C1C1C",
        "damp": "#B44648",
        "bg": ["#FFFFFF", "#D8D8D8", "#DFDFDF", "#D8D8D8"],
        "txt_raw": "#737373",
        "txt_damp": "#B44648",
    }


def _pulse_train(t, period, phase, amp=1.0, sharp=1.0, bipolar=False):
    """Synthesize a crisp periodic multi-component reference pulse signal."""
    u = ((t + phase) % period) / period
    pre = 0.22 * np.exp(-0.5 * ((u - 0.14) / (0.042 * sharp)) ** 2)
    dip1 = -0.32 * np.exp(-0.5 * ((u - 0.25) / (0.015 * sharp)) ** 2)
    peak = 1.00 * np.exp(-0.5 * ((u - 0.285) / (0.016 * sharp)) ** 2)
    dip2 = -0.45 * np.exp(-0.5 * ((u - 0.32) / (0.018 * sharp)) ** 2)
    hump = 0.34 * np.exp(-0.5 * ((u - 0.56) / (0.068 * sharp)) ** 2)
    if bipolar:
        dip1 *= 1.55
        dip2 *= 1.65
        hump *= 0.85
    return amp * (pre + dip1 + peak + dip2 + hump)


def _bandpass(sig, fs, low=0.5, high=40.0, order=3):
    nyq = 0.5 * fs
    b, a = butter(order, [low / nyq, min(high / nyq, 0.96)], btype="band")
    return filtfilt(b, a, sig)


def _notch(sig, fs, freqs, q=6.0):
    pad = int(fs * 0.5)
    padded = np.pad(sig, (pad, pad), mode="reflect")
    out = padded.copy()
    for f0 in freqs:
        b, a = iirnotch(f0, Q=q, fs=fs)
        out = filtfilt(b, a, out)
    return out[pad:-pad]


def _generate_columns(rng):
    fs = 200.0

    # Column 1: 静置 (0 to 2.85 s)
    t1 = np.linspace(0.0, 2.85, int(2.85 * fs) + 1)
    base1 = _pulse_train(t1, period=0.62, phase=0.22, amp=0.044, sharp=0.92)
    raw1 = base1 + 0.004 * rng.normal(size=t1.size) + 0.003 * np.sin(2 * np.pi * 0.4 * t1)
    bp1 = _bandpass(raw1, fs, 0.5, 40.0)
    bs1 = _bandpass(raw1 + 0.0018 * rng.normal(size=t1.size), fs, 0.5, 40.0)
    damp1 = _pulse_train(t1, period=0.62, phase=0.22, amp=0.046, sharp=0.88) + 0.0035 * rng.normal(size=t1.size)
    damp1 = _bandpass(damp1, fs, 0.6, 38.0)

    # Column 2: 敲击 (0 to 2.85 s)
    t2 = np.linspace(0.0, 2.85, int(2.85 * fs) + 1)
    base2 = _pulse_train(t2, period=0.62, phase=0.36, amp=0.036, sharp=0.92)
    env2 = 0.72 + 0.16 * np.sin(2 * np.pi * 0.85 * t2 + 0.5)
    env2 *= np.where(t2 > 2.52, 1.18, 1.0)
    env2 *= np.where(t2 < 0.36, 1.12, 1.0)
    tap_fund = (
        0.044 * np.sin(2 * np.pi * 7.25 * t2 + 0.3)
        + 0.025 * np.sin(2 * np.pi * 8.15 * t2 + 1.1)
    ) * env2
    tap_harm = (
        0.011 * np.sin(2 * np.pi * 15.2 * t2 + 0.4)
        + 0.009 * np.sin(2 * np.pi * 19.6 * t2 + 1.8)
    ) * (0.85 + 0.15 * np.cos(2 * np.pi * 1.3 * t2))
    raw2 = base2 + tap_fund + tap_harm + 0.005 * rng.normal(size=t2.size)
    bp2 = _bandpass(raw2, fs, 0.5, 40.0) * 0.88
    bs2_core = _notch(bp2, fs, [7.25, 8.15], q=5.5) * 0.72
    bs2 = bs2_core + 0.018 * np.sin(2 * np.pi * 17.8 * t2) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.9 * t2))
    bs2 += 0.005 * rng.normal(size=t2.size)
    bs2 = np.clip(bs2, -0.072, 0.072)
    damp2 = (
        _pulse_train(t2, period=0.62, phase=0.36, amp=0.042, sharp=0.92)
        + 0.006 * np.sin(2 * np.pi * 7.6 * t2)
        + 0.004 * rng.normal(size=t2.size)
    )
    damp2 = _bandpass(damp2, fs, 0.6, 36.0)

    # Column 3: 步进 (0 to 1.32 s) — calmer broadband jitter matching reference
    t3 = np.linspace(0.0, 1.32, int(1.32 * fs) + 1)
    base3 = _pulse_train(t3, period=0.25, phase=0.08, amp=0.022, sharp=0.95, bipolar=True)
    walk_low = (
        0.006 * np.sin(2 * np.pi * 1.15 * t3 + 0.4)
        + 0.005 * np.sin(2 * np.pi * 2.05 * t3 - 0.3)
    )
    walk_jit = (
        0.011 * rng.normal(size=t3.size)
        + 0.009 * np.sin(2 * np.pi * 14.5 * t3)
        + 0.007 * np.sin(2 * np.pi * 23.0 * t3 + 1.0)
    )
    raw3 = 0.42 * base3 + walk_low + walk_jit
    bp3 = _bandpass(raw3, fs, 0.5, 40.0) * 0.92
    bs3 = _notch(bp3, fs, [1.15, 2.05], q=4.5) * 0.90 - 0.014 * (1.0 - 0.85 * t3 / 1.32)
    damp3 = (
        _pulse_train(t3, period=0.24, phase=0.05, amp=0.042, sharp=0.88, bipolar=True)
        + 0.005 * rng.normal(size=t3.size)
        + 0.003 * np.sin(2 * np.pi * 11.0 * t3)
    )
    damp3 = _bandpass(damp3, fs, 0.6, 38.0)

    # Column 4: 拉伸 (0 to 2.00 s) — quieter baseline + distinct sparse transient spikes
    t4 = np.linspace(0.0, 2.00, int(2.00 * fs) + 1)
    base4 = _pulse_train(t4, period=0.33, phase=0.09, amp=0.022, sharp=0.95, bipolar=True)
    bursts = (
        0.068 * np.exp(-0.5 * ((t4 - 0.14) / 0.020) ** 2)
        - 0.036 * np.exp(-0.5 * ((t4 - 0.19) / 0.018) ** 2)
        + 0.042 * np.exp(-0.5 * ((t4 - 0.57) / 0.022) ** 2)
        + 0.088 * np.exp(-0.5 * ((t4 - 0.89) / 0.021) ** 2)
        - 0.034 * np.exp(-0.5 * ((t4 - 0.95) / 0.020) ** 2)
        + 0.046 * np.exp(-0.5 * ((t4 - 1.38) / 0.024) ** 2)
        - 0.030 * np.exp(-0.5 * ((t4 - 1.62) / 0.022) ** 2)
        + 0.040 * np.exp(-0.5 * ((t4 - 1.84) / 0.020) ** 2)
    )
    ring4 = (
        0.015 * np.sin(2 * np.pi * 10.2 * t4 + 0.2)
        + 0.011 * np.sin(2 * np.pi * 15.1 * t4 + 1.4)
        + 0.007 * np.sin(2 * np.pi * 24.5 * t4)
    )
    raw4 = 0.45 * base4 + bursts + ring4 + 0.009 * rng.normal(size=t4.size)
    bp4 = _bandpass(raw4, fs, 0.5, 40.0) * 0.90
    bs4 = _notch(bp4, fs, [10.2, 15.1], q=5.0) * 0.85
    damp4 = (
        _pulse_train(t4, period=0.33, phase=0.09, amp=0.044, sharp=0.88, bipolar=True)
        + 0.004 * rng.normal(size=t4.size)
    )
    damp4 = _bandpass(damp4, fs, 0.6, 36.0)

    return [
        {
            "title": "静置",
            "t": t1,
            "tmax": 2.85,
            "ticks": [(0.0, "0"), (1.0, "1"), (2.0, "2")],
            "raw": raw1,
            "bp": bp1,
            "bs": bs1,
            "damp": damp1,
            "label_bs": "带通滤波\n0.5–40 Hz",
        },
        {
            "title": "敲击",
            "t": t2,
            "tmax": 2.85,
            "ticks": [(0.0, "0"), (1.0, "1"), (2.0, "2")],
            "raw": raw2,
            "bp": bp2,
            "bs": bs2,
            "damp": damp2,
            "label_bs": "带阻滤波\n7, 8 Hz",
        },
        {
            "title": "步进",
            "t": t3,
            "tmax": 1.32,
            "ticks": [(0.0, "0"), (0.5, ""), (1.0, "1")],
            "raw": raw3,
            "bp": bp3,
            "bs": bs3,
            "damp": damp3,
            "label_bs": "带阻滤波\n1, 2 Hz",
        },
        {
            "title": "拉伸",
            "t": t4,
            "tmax": 2.00,
            "ticks": [(0.0, "0"), (0.5, ""), (1.0, "1"), (1.5, ""), (2.0, "2")],
            "raw": raw4,
            "bp": bp4,
            "bs": bs4,
            "damp": damp4,
            "label_bs": "带阻滤波\n10, 15 Hz",
        },
    ]


def build_figure(out_png: Path):
    rng = np.random.default_rng(202504)
    colors = _resolve_colors()
    cols = _generate_columns(rng)

    fig = plt.figure(figsize=(7.60, 5.64), facecolor="#FFFFFF")
    ax = fig.add_axes([0.118, 0.165, 0.835, 0.700])
    ax.set_xlim(0.0, 4.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_facecolor("#FFFFFF")

    # Background shaded columns
    for i, bg in enumerate(colors["bg"]):
        ax.axvspan(i, i + 1, color=bg, zorder=0, lw=0)

    # Vertical divider lines
    for xdiv in [1.0, 2.0, 3.0]:
        ax.axvline(xdiv, color="#1A1A1A", lw=1.25, zorder=3)

    # Row vertical centers in [0, 1]
    y_raw = 0.852
    y_bp = 0.572
    y_bs = 0.250
    y_damp = 0.068

    # Plot waveforms
    for i, c in enumerate(cols):
        xn = i + c["t"] / c["tmax"]
        ax.plot(xn, y_raw + c["raw"], color=colors["raw"], lw=0.95, zorder=2, solid_capstyle="round")
        ax.plot(xn, y_bp + c["bp"], color=colors["bp"], lw=0.92, zorder=2, solid_capstyle="round")
        ax.plot(xn, y_bs + c["bs"], color=colors["bs"], lw=0.92, zorder=2, solid_capstyle="round")
        ax.plot(xn, y_damp + c["damp"], color=colors["damp"], lw=1.00, zorder=2, solid_capstyle="round")

        # Column title above box
        ax.text(
            i + 0.5,
            1.028,
            c["title"],
            transform=ax.get_xaxis_transform(),
            ha="center",
            va="bottom",
            fontsize=12.6,
            color="#111111",
        )

        # Row 3 (bandpass/bandstop) label inside each column
        ax.text(
            i + 0.12,
            0.365,
            c["label_bs"],
            ha="left",
            va="bottom",
            fontsize=10.3,
            color="#111111",
            linespacing=1.24,
            zorder=4,
        )

    # Left-column series labels
    ax.text(
        0.045,
        0.922,
        "常规基线",
        ha="left",
        va="bottom",
        fontsize=10.6,
        color=colors["txt_raw"],
        zorder=4,
    )
    ax.text(
        0.12,
        0.654,
        "带通滤波\n0.5–40 Hz",
        ha="left",
        va="bottom",
        fontsize=10.3,
        color="#111111",
        linespacing=1.24,
        zorder=4,
    )
    ax.text(
        0.045,
        0.142,
        "阻尼缓冲层",
        ha="left",
        va="bottom",
        fontsize=10.6,
        color=colors["txt_damp"],
        zorder=4,
    )

    # Build combined custom x-ticks across the 4 columns
    tick_locs = []
    tick_labels = []
    for i, c in enumerate(cols):
        for val, lbl in c["ticks"]:
            tick_locs.append(i + val / c["tmax"])
            tick_labels.append(lbl)
    # Trailing "2" at the right boundary of column 4 is already included above
    ax.set_xticks(tick_locs)
    ax.set_xticklabels(tick_labels, fontsize=11.5, color="#111111")
    ax.tick_params(axis="x", which="major", direction="out", length=6.0, width=1.25, pad=4.5, colors="#111111")
    ax.set_yticks([])

    # Outer frame border
    for spine in ax.spines.values():
        spine.set_color("#1A1A1A")
        spine.set_linewidth(1.75)
        spine.set_zorder(5)

    # Axis titles and panel letter
    ax.set_ylabel("输出信号 (a.u.)", fontsize=12.4, color="#111111", labelpad=8)
    ax.set_xlabel("时间 (s)", fontsize=12.4, color="#111111", labelpad=7)
    fig.text(0.050, 0.922, "D", fontsize=22, fontweight="bold", ha="left", va="top", color="#000000")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00501.png"))
    )
    build_figure(out_path)
