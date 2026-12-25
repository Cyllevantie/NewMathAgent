import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LogNorm
from matplotlib.ticker import LogLocator, LogFormatterMathtext, NullFormatter
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _smooth_1d(arr: np.ndarray, win: int) -> np.ndarray:
    if win <= 1:
        return arr
    kernel = np.hanning(win + 2)[1:-1]
    kernel /= kernel.sum()
    pad = win // 2
    padded = np.pad(arr, pad, mode="edge")
    return np.convolve(padded, kernel, mode="valid")[: arr.size]


def _build_synthetic_data(seed: int = 42):
    rng = np.random.default_rng(seed)

    # Time grid: 08:00 to 20:00 (hours)
    t_spec = np.linspace(8.0, 20.0, 620)
    nt = t_spec.size

    # Event window boundaries (hours)
    t_ft_l, t_ft_r = 11.00, 13.00       # Foreshock transient outer black dashed
    t_pc_l, t_pc_r = 12.50, 12.83       # Purple core (~12:30 - 12:50)
    t_sw_l, t_sw_r = 16.00, 17.00       # Solar wind red dashed
    t_bs_l, t_bs_r = 18.08, 18.25       # Bow shock blue dotted (~18:05 - 18:15)

    # Smooth transition factors
    in_ft = (t_spec >= t_ft_l) & (t_spec <= t_ft_r)
    in_pc = (t_spec >= t_pc_l) & (t_spec <= t_pc_r)
    sheath_sig = 1.0 / (1.0 + np.exp(-(t_spec - 18.17) / 0.035))
    ramp = np.exp(-0.5 * ((t_spec - 18.14) / 0.07) ** 2)

    # ------------------------------------------------------------------
    # Panel (a): Ion differential energy intensity E/q (keV Q^-1)
    # ------------------------------------------------------------------
    ny_a = 64
    e_a = np.logspace(np.log10(0.022), np.log10(32.0), ny_a)
    log_e_a = np.log10(e_a)

    # Beam energy slightly wanders; dips slightly in purple core; broadens & drops in sheath
    beam_center = np.full(nt, 0.06)  # ~1.15 keV/Q
    beam_center += 0.025 * np.sin((t_spec - 8.0) * 0.55)
    beam_center -= 0.055 * np.exp(-0.5 * ((t_spec - 12.66) / 0.14) ** 2)
    beam_center += rng.normal(0.0, 0.008, nt)
    beam_center = _smooth_1d(beam_center, 5)
    # Small jagged wobble during purple core
    pc_wobble = 0.09 * np.sin((t_spec - 12.5) * 45.0) * np.exp(-0.5 * ((t_spec - 12.66) / 0.12) ** 2)
    beam_center += pc_wobble

    # Proton core + alpha shoulder in solar wind
    log_ion = np.full((ny_a, nt), 3.72, dtype=float)
    # Background gentle gradient
    log_ion += 0.22 * np.exp(-0.5 * ((log_e_a[:, None] - (-1.1)) / 0.55) ** 2)
    log_ion += 0.18 * np.exp(-0.5 * ((log_e_a[:, None] - 0.1) / 0.70) ** 2)

    # Main narrow solar wind proton beam
    sw_core = 3.58 * np.exp(-0.5 * ((log_e_a[:, None] - beam_center[None, :]) / 0.088) ** 2)
    # Warm shoulders around main beam
    sw_wing = 2.48 * np.exp(-0.5 * ((log_e_a[:, None] - (beam_center[None, :] + 0.04)) / 0.25) ** 2)
    # Alpha particle secondary ridge (~2.2-2.6 keV/Q -> log10 ~ 0.39)
    alpha_band = 1.68 * np.exp(-0.5 * ((log_e_a[:, None] - (beam_center[None, :] + 0.42)) / 0.095) ** 2)
    # Slight temporal intensity modulation
    sw_mod = 1.0 + 0.03 * np.sin((t_spec - 8.0) * 1.1)

    # Foreshock transient suprathermal plume & core disruption
    ft_env = np.zeros(nt)
    ft_env += 0.72 * np.exp(-0.5 * ((t_spec - 11.45) / 0.38) ** 2)
    ft_env += 0.58 * np.exp(-0.5 * ((t_spec - 12.15) / 0.36) ** 2)
    ft_env += 1.05 * np.exp(-0.5 * ((t_spec - 12.63) / 0.17) ** 2)
    # Fine vertical wisps inside foreshock transient
    ft_wisps = (0.75 + 0.45 * np.abs(_smooth_1d(rng.normal(0.0, 1.0, nt), 3))) * ft_env
    # Strong depletion notch right around 12:45 in the beam
    core_dip = 0.65 * np.exp(-0.5 * ((t_spec - 12.71) / 0.055) ** 2)
    core_dip += 0.28 * np.exp(-0.5 * ((t_spec - 12.56) / 0.05) ** 2)
    sw_flux = (sw_core + sw_wing + alpha_band) * sw_mod[None, :] * (1.0 - 0.55 * core_dip[None, :])

    # Add suprathermal diffuse ions (3 - 30 keV/Q) inside foreshock transient
    high_e_mask = np.clip((log_e_a[:, None] - 0.35) / 0.9, 0.0, 1.0)
    ft_plume = 1.15 * ft_wisps[None, :] * np.exp(-0.5 * ((log_e_a[:, None] - 1.02) / 0.55) ** 2)
    ft_plume += 0.70 * ft_wisps[None, :] * high_e_mask * (0.6 + 0.4 * rng.random((ny_a, nt)))
    # Pre-shock faint reflected ions (17:45 - 18:08)
    preshock = 0.55 * np.exp(-0.5 * ((t_spec - 17.95) / 0.22) ** 2) * (t_spec < 18.14)
    ft_plume += 0.65 * preshock[None, :] * np.exp(-0.5 * ((log_e_a[:, None] - 0.85) / 0.42) ** 2)

    # Magnetosheath broad thermalized spectrum (>18:10)
    sh_center = -0.05 + 0.03 * np.sin((t_spec - 18.2) * 3.8)
    sh_core = 2.75 * np.exp(-0.5 * ((log_e_a[:, None] - sh_center[None, :]) / 0.44) ** 2)
    sh_wings = 1.55 * np.exp(-0.5 * ((log_e_a[:, None] - (sh_center[None, :] - 0.08)) / 0.85) ** 2)
    sh_tex = 1.0 + 0.14 * _smooth_1d(rng.normal(0.0, 1.0, nt), 2)
    sh_flux = (sh_core + sh_wings) * sh_tex[None, :]

    # Shock ramp oscillatory zebra stripes (18:05 - 18:17)
    ramp_osc = 0.55 * np.sin((t_spec - 18.08) * 140.0) * ramp
    log_ion += (1.0 - sheath_sig[None, :]) * sw_flux + sheath_sig[None, :] * sh_flux + ft_plume
    log_ion += ramp_osc[None, :] * np.exp(-0.5 * ((log_e_a[:, None] - 0.1) / 0.55) ** 2)

    # Realistic detector speckles + dark top edge
    noise_a = rng.normal(0.0, 0.16, (ny_a, nt))
    noise_a *= (0.45 + 0.85 * (log_ion < 4.5))
    log_ion += noise_a
    # Subtle dark top band (>22 keV/Q) with very sparse bright count pixels
    top_dark = (log_e_a > 1.32)
    log_ion[top_dark, :] -= 0.45
    # A few tiny sparse bright speck pixels matching detector hot pixels
    hot_idx = rng.choice(nt, size=14, replace=False)
    for idx in hot_idx:
        if rng.random() > 0.3:
            iy = rng.integers(ny_a - 9, ny_a - 2)
            log_ion[iy, idx] = 7.45

    ion_flux = 10.0 ** np.clip(log_ion, 3.3, 7.6)

    # ------------------------------------------------------------------
    # Panel (b): Proton number density n_H (cm^-3)
    # ------------------------------------------------------------------
    n_h = np.full(nt, 1.15, dtype=float)
    # Gentle slow rise around 08:30-10:30 then calm near 1.0
    n_h += 0.10 * np.sin((t_spec - 8.5) * 0.55)
    n_h[t_spec < 9.0] -= 0.12 * (9.0 - t_spec[t_spec < 9.0])
    # Foreshock transient small wiggles (11:00 - 12:30)
    ft_small = (t_spec >= 11.00) & (t_spec < 12.50)
    n_h[ft_small] += _smooth_1d(rng.normal(0.0, 0.12, ft_small.sum()), 3)
    # Distinct small dip at ~11:15
    n_h -= 0.32 * np.exp(-0.5 * ((t_spec - 11.28) / 0.045) ** 2)
    n_h += 0.22 * np.exp(-0.5 * ((t_spec - 11.38) / 0.05) ** 2)
    # Sharp bipolar oscillation inside purple core (12:30 - 12:50)
    n_h -= 0.52 * np.exp(-0.5 * ((t_spec - 12.56) / 0.032) ** 2)
    n_h += 0.42 * np.exp(-0.5 * ((t_spec - 12.66) / 0.038) ** 2)
    n_h -= 0.62 * np.exp(-0.5 * ((t_spec - 12.76) / 0.032) ** 2)
    n_h += 0.22 * np.exp(-0.5 * ((t_spec - 12.92) / 0.045) ** 2)
    # Calm solar wind declining slowly toward 0.96
    sw_slow = (t_spec >= 13.0) & (t_spec < 18.08)
    n_h[sw_slow] = 1.06 - 0.11 * ((t_spec[sw_slow] - 13.0) / 5.08) + _smooth_1d(rng.normal(0.0, 0.025, sw_slow.sum()), 6)
    # Small calm noise 08:00 - 11:00
    pre_ft = t_spec < 11.0
    n_h[pre_ft] += _smooth_1d(rng.normal(0.0, 0.025, pre_ft.sum()), 7)
    # Sharp bow shock jump at 18:08 -> magnetosheath plateau ~4.35
    bs_step = 1.0 / (1.0 + np.exp(-(t_spec - 18.12) / 0.018))
    sh_noise = _smooth_1d(rng.normal(0.0, 0.12, nt), 3)
    sh_drift = 4.30 + 0.12 * np.sin((t_spec - 18.2) * 1.6) + sh_noise
    n_h = n_h * (1.0 - bs_step) + sh_drift * bs_step
    # Subtle overshoot spike right at shock front
    n_h += 0.28 * np.exp(-0.5 * ((t_spec - 18.18) / 0.035) ** 2)
    n_h = np.clip(n_h, 0.3, 4.75)

    # ------------------------------------------------------------------
    # Panel (c): High-energy electron spectrogram (5 coarse energy bins)
    # ------------------------------------------------------------------
    t_c = np.linspace(8.0, 20.0, 140)
    e_c_edges = np.array([34.0, 74.0, 148.0, 292.0, 575.0, 1180.0])
    nc_e = len(e_c_edges) - 1
    nc_t = t_c.size

    # Base log10 intensity per coarse energy channel
    base_c = np.array([1.12, 0.80, 0.56, 0.34, 0.10])
    log_ec = np.repeat(base_c[:, None], nc_t, axis=1)

    # Subtle vertical cadence striations across all times
    col_mod = _smooth_1d(rng.normal(0.0, 0.11, nc_t), 2)
    log_ec += col_mod[None, :] * np.array([1.2, 0.9, 0.55, 0.3, 0.15])[:, None]
    log_ec += rng.normal(0.0, 0.075, (nc_e, nc_t)) * np.array([1.0, 0.85, 0.55, 0.35, 0.2])[:, None]

    # Mild pre-transient enhancement 11:00 - 12:25
    ft_c = np.exp(-0.5 * ((t_c - 11.45) / 0.42) ** 2) * 0.44
    ft_c += np.exp(-0.5 * ((t_c - 12.15) / 0.35) ** 2) * 0.46
    log_ec[0, :] += 1.02 * ft_c
    log_ec[1, :] += 0.55 * ft_c
    log_ec[2, :] += 0.25 * ft_c

    # Huge intense burst right before / inside purple core (~12:24 - 12:44)
    burst_c = np.exp(-0.5 * ((t_c - 12.56) / 0.21) ** 2)
    burst_sharp = np.exp(-0.5 * ((t_c - 12.56) / 0.13) ** 2)
    log_ec[0, :] += 2.28 * burst_sharp + 0.58 * burst_c
    log_ec[1, :] += 1.65 * burst_sharp + 0.58 * burst_c
    log_ec[2, :] += 0.90 * burst_sharp + 0.32 * burst_c
    log_ec[3, :] += 0.45 * burst_sharp
    log_ec[4, :] += 0.18 * burst_sharp

    # Slight depletion right after burst near 12:55-13:05
    dip_c = np.exp(-0.5 * ((t_c - 12.92) / 0.12) ** 2)
    log_ec[0, :] -= 0.42 * dip_c
    log_ec[1, :] -= 0.22 * dip_c

    # Slight brightening in bottom bin before 10:30 and in magnetosheath (>18:10)
    log_ec[0, :] += 0.28 * np.exp(-0.5 * ((t_c - 9.0) / 1.1) ** 2)
    sh_c = 1.0 / (1.0 + np.exp(-(t_c - 18.14) / 0.08))
    sh_c_fade = np.exp(-0.5 * ((t_c - 18.65) / 1.05) ** 2)
    log_ec[0, :] += 0.85 * sh_c * (0.55 + 0.45 * sh_c_fade)
    log_ec[1, :] += 0.36 * sh_c * (0.55 + 0.45 * sh_c_fade)
    log_ec[2, :] += 0.12 * sh_c * sh_c_fade

    # Slight darkening at top edge so highest channel stays near black
    log_ec[4, :] = np.clip(log_ec[4, :], 0.05, 0.55)
    ec_flux = 10.0 ** np.clip(log_ec, 0.1, 3.72)

    # ------------------------------------------------------------------
    # Panel (d): Low/mid-energy electron spectrogram (fine energy grid)
    # ------------------------------------------------------------------
    ny_d = 60
    e_d = np.logspace(np.log10(0.025), np.log10(28.0), ny_d)
    log_e_d = np.log10(e_d)

    # Solar wind power-law-like smooth vertical decay from ~10^8.6 at bottom to ~10^2.9 at top
    # Shape tuned to match original orange->magenta->purple->black transition heights
    sw_prof_d = 2.95 + 5.55 * np.exp(-np.clip((log_e_d + 1.62) / 0.96, 0.0, 4.0) ** 1.08)
    log_ed = np.repeat(sw_prof_d[:, None], nt, axis=1)

    # Magnetosheath strongly heated spectrum (>18:10)
    sh_prof_d = 3.00 + 6.72 * np.exp(-np.clip((log_e_d + 1.56) / 1.24, 0.0, 4.0) ** 1.18)
    sh_d_env = 1.0 / (1.0 + np.exp(-(t_spec - 18.13) / 0.04))
    sh_d_env *= (0.94 + 0.12 * np.exp(-0.5 * ((t_spec - 19.3) / 0.95) ** 2))
    log_ed = log_ed * (1.0 - sh_d_env[None, :]) + sh_prof_d[:, None] * sh_d_env[None, :]

    # Shock front vertical thin high-energy spike (18:05 - 18:15)
    bs_spike_d = np.exp(-0.5 * ((t_spec - 18.13) / 0.06) ** 2)
    log_ed += 0.95 * bs_spike_d[None, :] * np.exp(-0.5 * ((log_e_d[:, None] - 0.55) / 0.65) ** 2)

    # Foreshock transient vertical wispy plumes extending up to ~18 keV
    ft_d_cols = np.zeros(nt)
    ft_d_cols += 0.72 * np.exp(-0.5 * ((t_spec - 11.15) / 0.07) ** 2)
    ft_d_cols += 0.85 * np.exp(-0.5 * ((t_spec - 11.34) / 0.05) ** 2)
    ft_d_cols += 0.50 * np.exp(-0.5 * ((t_spec - 11.75) / 0.18) ** 2)
    ft_d_cols += 0.65 * np.exp(-0.5 * ((t_spec - 12.18) / 0.14) ** 2)
    ft_d_cols += 1.35 * np.exp(-0.5 * ((t_spec - 12.63) / 0.19) ** 2)
    ft_d_cols *= (0.7 + 0.5 * np.abs(_smooth_1d(rng.normal(0.0, 1.0, nt), 2)))

    # Suprathermal plume height distribution (0.2 keV -> 20 keV)
    plume_shape_d = np.exp(-0.5 * ((log_e_d[:, None] - 0.45) / 0.68) ** 2)
    log_ed += 1.55 * ft_d_cols[None, :] * plume_shape_d
    # Slight low-energy depletion cavity right at 12:35 - 12:50
    cav_d = np.exp(-0.5 * ((t_spec - 12.68) / 0.08) ** 2) * (log_e_d[:, None] < -0.5)
    log_ed -= 0.42 * cav_d

    # Slight natural temporal ripples in calm solar wind & magnetosheath
    ed_col = _smooth_1d(rng.normal(0.0, 0.075, nt), 4)
    log_ed += ed_col[None, :] * (0.4 + 0.6 * sh_d_env[None, :])
    log_ed += rng.normal(0.0, 0.14, (ny_d, nt)) * (0.55 + 0.45 * (log_e_d[:, None] > 0.2))
    ed_flux = 10.0 ** np.clip(log_ed, 2.75, 9.35)

    # ------------------------------------------------------------------
    # Panel (e): Magnetic field |B|, Bx, By, Bz (nT)
    # ------------------------------------------------------------------
    t_b = np.linspace(8.0, 20.0, 2400)
    nb = t_b.size

    # Baseline smooth components
    bx = np.full(nb, 2.00)
    by = np.full(nb, -0.55)
    bz = np.full(nb, 0.55)

    # 08:00 - 08:40 slightly rotated interval
    early = 1.0 / (1.0 + np.exp((t_b - 8.68) / 0.04))
    bx += -0.25 * early
    by += 1.45 * early
    bz += 0.35 * early

    # Gentle drift 08:40 - 18:05
    bx += 0.18 * np.sin((t_b - 9.0) * 0.42) + 0.045 * (t_b - 12.0)
    by += -0.35 * np.clip((t_b - 9.5) / 6.5, 0.0, 1.0) + 0.16 * np.sin((t_b - 8.5) * 0.72)
    bz += -0.45 * np.exp(-0.5 * ((t_b - 11.4) / 2.2) ** 2) + 0.15 * np.sin((t_b - 8.0) * 0.95)

    # Very subtle background noise in calm regions
    bx += _smooth_1d(rng.normal(0.0, 0.045, nb), 7)
    by += _smooth_1d(rng.normal(0.0, 0.045, nb), 7)
    bz += _smooth_1d(rng.normal(0.0, 0.045, nb), 7)

    # Small disturbance in foreshock transient (11:00 - 12:30)
    ft_b = np.exp(-0.5 * ((t_b - 11.35) / 0.25) ** 2)
    bx += 1.15 * np.exp(-0.5 * ((t_b - 11.27) / 0.03) ** 2)
    bx += _smooth_1d(rng.normal(0.0, 0.24, nb), 5) * ft_b
    by += _smooth_1d(rng.normal(0.0, 0.26, nb), 5) * ft_b
    bz += _smooth_1d(rng.normal(0.0, 0.26, nb), 5) * ft_b

    # Strong oscillations inside purple core (12:30 - 12:52)
    pc_b = np.exp(-0.5 * ((t_b - 12.66) / 0.13) ** 2)
    bx += (0.55 * np.sin((t_b - 12.5) * 58.0) + _smooth_1d(rng.normal(0.0, 0.55, nb), 3)) * pc_b
    by += (0.70 * np.cos((t_b - 12.5) * 48.0) + _smooth_1d(rng.normal(0.0, 0.55, nb), 3)) * pc_b
    bz += (0.85 * np.sin((t_b - 12.5) * 70.0) + _smooth_1d(rng.normal(0.0, 0.62, nb), 3)) * pc_b

    # Bow shock ramp overshoot (~18:05 - 18:18) + turbulent magnetosheath (>18:15)
    sh_b = 1.0 / (1.0 + np.exp(-(t_b - 18.14) / 0.015))
    ov_b = np.exp(-0.5 * ((t_b - 18.10) / 0.032) ** 2)
    turb_amp = sh_b * (1.0 + 0.5 * np.exp(-0.5 * ((t_b - 18.24) / 0.12) ** 2))

    sh_bx = 4.95 - 0.15 * np.sin((t_b - 18.2) * 2.1) + rng.normal(0.0, 0.42, nb) * turb_amp + _smooth_1d(rng.normal(0.0, 0.28, nb), 5)
    sh_by = -3.15 - 0.65 * np.clip((t_b - 18.2) / 1.8, 0.0, 1.0) + rng.normal(0.0, 0.44, nb) * turb_amp + _smooth_1d(rng.normal(0.0, 0.30, nb), 5)
    sh_bz = 1.85 - 0.65 * np.clip((t_b - 18.2) / 1.8, 0.0, 1.0) + rng.normal(0.0, 0.42, nb) * turb_amp + _smooth_1d(rng.normal(0.0, 0.26, nb), 5)

    bx = bx * (1.0 - sh_b) + sh_bx * sh_b + 4.10 * ov_b + 1.8 * ov_b * np.sin((t_b - 18.08) * 260.0)
    by = by * (1.0 - sh_b) + sh_by * sh_b - 2.30 * ov_b + 1.9 * ov_b * np.cos((t_b - 18.08) * 230.0)
    bz = bz * (1.0 - sh_b) + sh_bz * sh_b + 2.50 * ov_b + 1.6 * ov_b * np.sin((t_b - 18.08) * 290.0)

    b_mag = np.sqrt(bx ** 2 + by ** 2 + bz ** 2)

    return {
        "t_spec": t_spec,
        "e_a": e_a,
        "ion_flux": ion_flux,
        "n_h": n_h,
        "t_c": t_c,
        "e_c_edges": e_c_edges,
        "ec_flux": ec_flux,
        "e_d": e_d,
        "ed_flux": ed_flux,
        "t_b": t_b,
        "b_mag": b_mag,
        "bx": bx,
        "by": by,
        "bz": bz,
        "events": (t_ft_l, t_ft_r, t_pc_l, t_pc_r, t_sw_l, t_sw_r, t_bs_l, t_bs_r),
    }


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Theme / recolor hooks
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    cmap_name = cmap_env if cmap_env else "inferno"
    cmap = plt.get_cmap(cmap_name)

    if use_palette:
        pal = get_palette("auto")
        # Ensure at least 6 distinct colors
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        c_b_mag = "#1A1A1A"
        c_bx = pal[0]
        c_by = pal[1]
        c_bz = pal[2]
        c_ft_line = pal[3]
        c_pc = pal[4]
        c_sw = pal[5]
        c_bs = pal[0]
        c_pc_fill = pal[4]
        c_sw_fill = pal[5]
        c_bs_fill = pal[0]
    else:
        c_b_mag = "#000000"
        c_bx = "#1F77B4"
        c_by = "#FF7F0E"
        c_bz = "#2CA02C"
        c_ft_line = "#000000"
        c_pc = "#800080"
        c_sw = "#E60000"
        c_bs = "#0022FF"
        c_pc_fill = "#A84AC9"
        c_sw_fill = "#FF8080"
        c_bs_fill = "#6D8BFF"

    data = _build_synthetic_data(seed=42)
    t_spec = data["t_spec"]
    t_ft_l, t_ft_r, t_pc_l, t_pc_r, t_sw_l, t_sw_r, t_bs_l, t_bs_r = data["events"]

    # Match reference image aspect ratio: 1533 x 2142 (AR = 0.716)
    fig = plt.figure(figsize=(7.6, 10.62), facecolor="#FFFFFF")

    # Main 5-row vertical layout with narrow colorbar column on the right
    gs = gridspec.GridSpec(
        5, 2,
        figure=fig,
        width_ratios=[1.0, 0.032],
        height_ratios=[1.52, 1.00, 1.52, 1.52, 1.00],
        hspace=0.145,
        wspace=0.022,
        left=0.115,
        right=0.870,
        top=0.950,
        bottom=0.055,
    )

    ax_a = fig.add_subplot(gs[0, 0])
    cax_a = fig.add_subplot(gs[0, 1])

    ax_b = fig.add_subplot(gs[1, 0], sharex=ax_a)
    ax_c = fig.add_subplot(gs[2, 0], sharex=ax_a)
    cax_c = fig.add_subplot(gs[2, 1])

    ax_d = fig.add_subplot(gs[3, 0], sharex=ax_a)
    cax_d = fig.add_subplot(gs[3, 1])

    ax_e = fig.add_subplot(gs[4, 0], sharex=ax_a)

    all_axes = [ax_a, ax_b, ax_c, ax_d, ax_e]

    # ------------------------------------------------------------------
    # Panel (a): Ion differential energy intensity
    # ------------------------------------------------------------------
    im_a = ax_a.pcolormesh(
        t_spec,
        data["e_a"],
        data["ion_flux"],
        cmap=cmap,
        norm=LogNorm(vmin=2.2e3, vmax=3.8e7),
        shading="auto",
        rasterized=True,
    )
    ax_a.set_yscale("log")
    ax_a.set_ylim(0.022, 32.0)
    ax_a.set_ylabel(r"能荷比 $E/q\ (\mathrm{keV\ Q^{-1}})$", fontsize=10.2, labelpad=6)
    ax_a.set_yticks([1e-1, 1e0, 1e1])
    ax_a.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax_a.yaxis.set_minor_formatter(NullFormatter())

    cb_a = fig.colorbar(im_a, cax=cax_a)
    cb_a.set_label("离子微分能量通量\n" + r"$(\mathrm{cm^{-2}\ sr^{-1}\ s^{-1}})$", fontsize=9.6, labelpad=7)
    cb_a.set_ticks([1e4, 1e5, 1e6, 1e7])
    cb_a.ax.yaxis.set_major_formatter(LogFormatterMathtext())
    cb_a.ax.yaxis.set_minor_formatter(NullFormatter())
    cb_a.ax.tick_params(labelsize=9.2, width=0.8, length=3.5)

    # Top region labels cleanly centered above panel (a)
    label_y = 1.036
    ax_a.text(0.5 * (t_ft_l + t_ft_r), label_y, "激波前瞬态扰动", transform=ax_a.get_xaxis_transform(),
              ha="center", va="bottom", fontsize=10.2, color="#000000")
    ax_a.text(0.5 * (t_sw_l + t_sw_r), label_y, "太阳风区", transform=ax_a.get_xaxis_transform(),
              ha="center", va="bottom", fontsize=10.2, color="#000000")
    ax_a.text(0.5 * (t_bs_l + t_bs_r), label_y, "弓激波", transform=ax_a.get_xaxis_transform(),
              ha="center", va="bottom", fontsize=10.2, color="#000000")

    # ------------------------------------------------------------------
    # Panel (b): Proton number density n_H
    # ------------------------------------------------------------------
    ax_b.plot(data["t_spec"], data["n_h"], color="#000000", linewidth=1.45, zorder=4)
    ax_b.set_ylim(-0.25, 4.95)
    ax_b.set_yticks([0, 2, 4])
    ax_b.set_ylabel(r"质子密度 $n_{\mathrm{H}}\ (\mathrm{cm^{-3}})$", fontsize=10.2, labelpad=8)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)

    # ------------------------------------------------------------------
    # Panel (c): Coarse high-energy electron spectrogram
    # ------------------------------------------------------------------
    # Build cell edges for pcolormesh
    dt_c = (data["t_c"][1] - data["t_c"][0]) * 0.5
    t_c_edges = np.concatenate([[data["t_c"][0] - dt_c], 0.5 * (data["t_c"][:-1] + data["t_c"][1:]), [data["t_c"][-1] + dt_c]])
    im_c = ax_c.pcolormesh(
        t_c_edges,
        data["e_c_edges"],
        data["ec_flux"],
        cmap=cmap,
        norm=LogNorm(vmin=1.2, vmax=5.5e3),
        shading="flat",
        rasterized=True,
    )
    ax_c.set_yscale("log")
    ax_c.set_ylim(34.0, 1180.0)
    ax_c.set_ylabel(r"电子能量 $E\ (\mathrm{keV})$", fontsize=10.2, labelpad=6)
    ax_c.set_yticks([1e2, 1e3])
    ax_c.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax_c.yaxis.set_minor_formatter(NullFormatter())

    cb_c = fig.colorbar(im_c, cax=cax_c)
    cb_c.set_label("电子微分数量通量\n" + r"$(\mathrm{cm^{-2}\ sr^{-1}\ s^{-1}\ keV^{-1}})$", fontsize=9.6, labelpad=7)
    cb_c.set_ticks([1e1, 1e2, 1e3])
    cb_c.ax.yaxis.set_major_formatter(LogFormatterMathtext())
    cb_c.ax.yaxis.set_minor_formatter(NullFormatter())
    cb_c.ax.tick_params(labelsize=9.2, width=0.8, length=3.5)

    # ------------------------------------------------------------------
    # Panel (d): Fine low/mid-energy electron spectrogram
    # ------------------------------------------------------------------
    im_d = ax_d.pcolormesh(
        t_spec,
        data["e_d"],
        data["ed_flux"],
        cmap=cmap,
        norm=LogNorm(vmin=5.5e2, vmax=2.2e9),
        shading="auto",
        rasterized=True,
    )
    ax_d.set_yscale("log")
    ax_d.set_ylim(0.025, 28.0)
    ax_d.set_ylabel(r"电子能量 $E\ (\mathrm{keV})$", fontsize=10.2, labelpad=6)
    ax_d.set_yticks([1e-1, 1e0, 1e1])
    ax_d.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax_d.yaxis.set_minor_formatter(NullFormatter())

    cb_d = fig.colorbar(im_d, cax=cax_d)
    cb_d.set_label("电子微分数量通量\n" + r"$(\mathrm{cm^{-2}\ sr^{-1}\ s^{-1}\ keV^{-1}})$", fontsize=9.6, labelpad=7)
    cb_d.set_ticks([1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9])
    cb_d.ax.yaxis.set_major_formatter(LogFormatterMathtext())
    cb_d.ax.yaxis.set_minor_formatter(NullFormatter())
    cb_d.ax.tick_params(labelsize=9.2, width=0.8, length=3.5)

    # ------------------------------------------------------------------
    # Panel (e): Magnetic field magnitude and components
    # ------------------------------------------------------------------
    ax_e.plot(data["t_b"], data["b_mag"], color=c_b_mag, linewidth=1.25, label=r"$|B|$", zorder=6)
    ax_e.plot(data["t_b"], data["bx"], color=c_bx, linewidth=1.15, label=r"$B_x$", zorder=5)
    ax_e.plot(data["t_b"], data["by"], color=c_by, linewidth=1.15, label=r"$B_y$", zorder=4)
    ax_e.plot(data["t_b"], data["bz"], color=c_bz, linewidth=1.15, label=r"$B_z$", zorder=3)
    ax_e.set_ylim(-7.6, 12.6)
    ax_e.set_yticks([-5, 0, 5, 10])
    ax_e.set_ylabel(r"磁场强度 $B\ (\mathrm{nT})$", fontsize=10.2, labelpad=6)
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)

    leg = ax_e.legend(
        loc="center left",
        bbox_to_anchor=(1.02, 0.49),
        frameon=False,
        fontsize=9.8,
        handlelength=1.8,
        labelspacing=0.45,
        handletextpad=0.6,
    )
    for line in leg.get_lines():
        line.set_linewidth(1.5)

    # ------------------------------------------------------------------
    # Shared vertical event lines & translucent interval shadings
    # ------------------------------------------------------------------
    for ax in all_axes:
        is_line_panel = ax in (ax_b, ax_e)
        if is_line_panel:
            ax.axvspan(t_pc_l, t_pc_r, color=c_pc_fill, alpha=0.38, linewidth=0, zorder=1)
            ax.axvspan(t_sw_l, t_sw_r, color=c_sw_fill, alpha=0.40, linewidth=0, zorder=1)
            ax.axvspan(t_bs_l, t_bs_r, color=c_bs_fill, alpha=0.32, linewidth=0, zorder=1)

        # Black dashed outer foreshock transient boundaries
        ax.axvline(t_ft_l, color=c_ft_line, linestyle=(0, (4.2, 2.8)), linewidth=1.45, zorder=7)
        ax.axvline(t_ft_r, color=c_ft_line, linestyle=(0, (4.2, 2.8)), linewidth=1.45, zorder=7)
        # Purple dashed inner core boundaries
        ax.axvline(t_pc_l, color=c_pc, linestyle=(0, (4.2, 2.8)), linewidth=1.45, zorder=7)
        ax.axvline(t_pc_r, color=c_pc, linestyle=(0, (4.2, 2.8)), linewidth=1.45, zorder=7)
        # Red dashed solar wind boundaries
        ax.axvline(t_sw_l, color=c_sw, linestyle=(0, (4.2, 2.8)), linewidth=1.50, zorder=7)
        ax.axvline(t_sw_r, color=c_sw, linestyle=(0, (4.2, 2.8)), linewidth=1.50, zorder=7)
        # Blue dotted bow shock boundaries
        ax.axvline(t_bs_l, color=c_bs, linestyle=(0, (1.4, 2.0)), linewidth=1.60, zorder=7)
        ax.axvline(t_bs_r, color=c_bs, linestyle=(0, (1.4, 2.0)), linewidth=1.60, zorder=7)

    # ------------------------------------------------------------------
    # Shared x-axis styling & panel labels (a-e)
    # ------------------------------------------------------------------
    ax_a.set_xlim(8.0, 20.0)
    xticks = [10, 12, 14, 16, 18, 20]
    xticklabels = ["10:00", "12:00", "14:00", "16:00", "18:00", "20:00"]

    for ax in all_axes:
        ax.set_xticks(xticks)
        ax.tick_params(axis="x", direction="out", length=4.0, width=0.85, labelsize=9.6)
        ax.tick_params(axis="y", direction="out", length=4.0, width=0.85, labelsize=9.5)
        ax.tick_params(axis="y", which="minor", direction="out", length=2.2, width=0.65)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_linewidth(0.85)
        if ax in (ax_a, ax_c, ax_d):
            for sp in ("top", "right"):
                ax.spines[sp].set_linewidth(0.85)
        if ax is not ax_e:
            plt.setp(ax.get_xticklabels(), visible=False)

    ax_e.set_xticklabels(xticklabels)
    ax_e.set_xlabel("2023年10月1日", fontsize=10.4, labelpad=7)

    # Panel letters (a, b, c, d, e) aligned consistently on the far left
    panel_letters = [("a", ax_a), ("b", ax_b), ("c", ax_c), ("d", ax_d), ("e", ax_e)]
    fig.canvas.draw()
    for letter, ax in panel_letters:
        pos = ax.get_position()
        fig.text(
            0.012,
            pos.y1 + 0.008,
            letter,
            fontsize=13.5,
            fontweight="bold",
            ha="left",
            va="top",
            color="#000000",
        )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
