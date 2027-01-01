"""Unified scientific color palette engine, semantic role derivation, and custom color preferences."""

from __future__ import annotations

import colorsys
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Sequence

from lib.utils.atomic_write import atomic_write_json

_FIGURES_DIR = Path(__file__).resolve().parent
_HEX_RE = re.compile(r"^#?[0-9a-fA-F]{6}$")

LEGACY_PALETTE_ALIASES: dict[str, str] = {
    "ink": "cur_lancet",
    "blue": "cur_slate_teal",
    "mist": "cur_morandi",
    "print": "cur_print_gray",
    "npg": "cur_npg",
    "aaas": "cur_science",
    "lancet": "cur_lancet",
    "nejm": "cur_nejm",
    "okabe_ito": "cur_okabe",
    "qinglan": "cur_slate_teal",
    "morandi": "cur_morandi",
    "tol_muted": "cur_tol_muted",
}

LEGACY_STYLE_OVERRIDES: dict[str, tuple[str, ...]] = {
    "ink": ("#1E293B", "#334155", "#475569", "#64748B", "#0F766E", "#B45309"),
    "blue": ("#1D4E89", "#0081A7", "#2A9D8F", "#D97706", "#64748B", "#B91C1C"),
    "mist": ("#4A5D73", "#6B8E78", "#B5838D", "#9B89B3", "#C99E67", "#5E716A"),
    "print": ("#111827", "#374151", "#6B7280", "#1F2937", "#4B5563", "#9CA3AF"),
}

# 29 low-saturation publication palettes (canonical SSOT; re-exported by plot_utils.ACADEMIC_PALETTES).
ACADEMIC_PALETTES: dict[str, tuple[str, ...]] = {
    "slate_teal": ("#1f4e79", "#2e7d6f", "#c97b3a", "#7f4f7d", "#5b6c7d", "#a63a50"),
    "oxford_blue": ("#1b365d", "#3d6b99", "#789cc0", "#c26a4a", "#5d737e", "#94a3b8"),
    "forest_ochre": ("#24594a", "#518a74", "#c68b3b", "#8a4f42", "#475569", "#8ea49a"),
    "crimson_steel": ("#8f2d3c", "#355c7d", "#6c5b7b", "#c06c84", "#4f6d7a", "#99b898"),
    "nordic_mist": ("#2e4057", "#4d7c8a", "#7f9c96", "#c2847a", "#8d99ae", "#5c6b73"),
    "editorial_ink": ("#1e293b", "#0f766e", "#b45309", "#6d28d9", "#475569", "#be123c"),
    "cobalt_amber": ("#1d4ed8", "#d97706", "#0d9488", "#64748b", "#9333ea", "#dc2626"),
    "sage_terracotta": ("#3a6b5c", "#c86d51", "#4a6fa5", "#8a7968", "#6b8e78", "#a84a4a"),
    "marine_coral": ("#1c5d99", "#d96b52", "#4a8f8c", "#6b7280", "#8e6c88", "#b38a58"),
    "mineral_gray": ("#334155", "#0284c7", "#059669", "#d97706", "#7c3aed", "#e11d48"),
    "deep_indigo": ("#283655", "#4d648d", "#d09683", "#36688d", "#6c7a89", "#a3485a"),
    "pine_copper": ("#2b5848", "#b86b35", "#3b6e8c", "#7c6a58", "#5f8575", "#944654"),
    "plum_petrol": ("#5c3d6e", "#2b6e75", "#c47d3b", "#4e5d6c", "#8f5d7a", "#4a8976"),
    "cerulean_sand": ("#246a9c", "#c29252", "#3a7d7c", "#5e6a75", "#8f4f5c", "#6c8ebf"),
    "charcoal_jade": ("#2d3748", "#2c7a7b", "#c05621", "#553c9a", "#718096", "#9b2c2c"),
    "baltic_rust": ("#274c77", "#b55d4c", "#6096ba", "#8b8c89", "#4a7c59", "#a37c40"),
    "olive_cobalt": ("#4a6741", "#2b59c3", "#b86f52", "#5c677d", "#829356", "#7a3b69"),
    "burgundy_slate": ("#7d2e46", "#3d5a80", "#52796f", "#bc6c25", "#6c757d", "#98c1d9"),
    "pacific_clay": ("#1d4e89", "#c96f53", "#0081a7", "#6d6875", "#4f772d", "#b5838d"),
    "steel_gold": ("#354f52", "#ca8a04", "#2f6690", "#6b705c", "#9e2a2b", "#52796f"),
    "alpine_violet": ("#3c4f76", "#8c5383", "#3a7d6c", "#c47c48", "#6b7280", "#ab4e68"),
    "denim_sienna": ("#2c5282", "#b75d3b", "#387d7a", "#5f6c7b", "#805ad5", "#975a16"),
    "fjord_moss": ("#1f5673", "#588157", "#bc6c25", "#5a6978", "#7f4f6b", "#3a86a8"),
    "graphite_cyan": ("#374151", "#0e7490", "#b45309", "#4f46e5", "#047857", "#be185d"),
    "harbor_bronze": ("#264653", "#b5743c", "#2a9d8f", "#6c757d", "#8d5b4c", "#457b9d"),
    "ink_print": ("#111827", "#4b5563", "#9ca3af", "#1f2937", "#6b7280", "#374151"),
    "cobalt_teal": ("#1e3a8a", "#0f766e", "#d97706", "#6b21a8", "#475569", "#b91c1c"),
    "storm_rose": ("#334e68", "#a64253", "#3e7cb1", "#5c6f68", "#9f7aea", "#b7791f"),
    "verdigris_umber": ("#2b6cb0", "#2f855a", "#9c4221", "#5a67d8", "#718096", "#97266d"),
}


def normalize_hex(value: str, fallback: str = "#1D4E89") -> str:
    """Normalize a 6-digit hex color string to uppercase #RRGGBB."""
    cleaned = str(value or "").strip()
    if len(cleaned) == 9 and cleaned.startswith("#"):
        cleaned = cleaned[:7]
    if not _HEX_RE.match(cleaned):
        return fallback.upper()
    return ("#" + cleaned.lstrip("#")).upper()


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convert #RRGGBB to integer (r, g, b) in 0..255."""
    h = normalize_hex(hex_color)[1:]
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(r: float, g: float, b: float) -> str:
    """Convert numeric RGB components to uppercase #RRGGBB."""
    ri = max(0, min(255, int(round(r))))
    gi = max(0, min(255, int(round(g))))
    bi = max(0, min(255, int(round(b))))
    return f"#{ri:02X}{gi:02X}{bi:02X}"


def mix_hex(a: str, b: str, t: float) -> str:
    """Linearly interpolate between two hex colors with weight t in [0, 1]."""
    clamped = max(0.0, min(1.0, float(t)))
    ar, ag, ab = hex_to_rgb(a)
    br, bg, bb = hex_to_rgb(b)
    return rgb_to_hex(
        ar + (br - ar) * clamped,
        ag + (bg - ag) * clamped,
        ab + (bb - ab) * clamped,
    )


def relative_luminance(hex_color: str) -> float:
    """Compute WCAG 2.1 relative luminance for a hex color."""
    channels: list[float] = []
    for c in hex_to_rgb(hex_color):
        v = c / 255.0
        channels.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_ratio(a: str, b: str) -> float:
    """Compute WCAG contrast ratio between two hex colors."""
    la = relative_luminance(a)
    lb = relative_luminance(b)
    hi, lo = (la, lb) if la >= lb else (lb, la)
    return (hi + 0.05) / (lo + 0.05)


def derive_role_slot(base_hex: str) -> dict[str, str]:
    """Derive solid/tint/soft/ink semantic color variants with guaranteed >=4.5:1 ink contrast."""
    solid = normalize_hex(base_hex)
    tint = mix_hex(solid, "#FFFFFF", 0.78)
    soft = mix_hex(solid, "#FFFFFF", 0.90)
    ink = mix_hex(solid, "#0F172A", 0.45)
    for step in (0.58, 0.72, 0.85, 0.96):
        if contrast_ratio(ink, tint) >= 4.5 and contrast_ratio(ink, "#FFFFFF") >= 4.5:
            break
        ink = mix_hex(solid, "#0F172A", step)
    if contrast_ratio(ink, tint) < 4.5:
        ink = "#0F172A"
    return {
        "solid": solid,
        "tint": tint,
        "soft": soft,
        "ink": ink,
    }


@lru_cache(maxsize=4)
def load_palettes_catalog(figures_dir: Path | None = None) -> dict[str, Any]:
    """Load the bundled 232 scientific discrete palettes and 25 continuous/diverging colormaps."""
    base = (figures_dir or _FIGURES_DIR).resolve()
    path = base / "palettes.json"
    if not path.is_file():
        return {
            "schema_version": 1,
            "default_favorite_palettes": ["npg", "aaas", "lancet", "nejm", "okabe_ito", "qinglan", "morandi", "tol_muted"],
            "default_favorite_colormaps": ["parula", "coolwarm", "viridis", "cividis", "rdbu", "mako"],
            "palettes": [],
            "colormaps": [],
        }
    return json.loads(path.read_text(encoding="utf-8-sig"))


@lru_cache(maxsize=4)
def load_icons_catalog(figures_dir: Path | None = None) -> dict[str, Any]:
    """Load the bundled offline scientific thin-line SVG icon catalog."""
    base = (figures_dir or _FIGURES_DIR).resolve()
    path = base / "icons.json"
    if not path.is_file():
        return {"schema_version": 1, "categories": [], "icons": []}
    return json.loads(path.read_text(encoding="utf-8-sig"))


def render_icons_catalog_markdown(figures_dir: Path | None = None) -> str:
    """Render a compact, copy-paste-ready Markdown reference of all bundled vector SVG icons for U4 HTML flowcharts."""
    cat = load_icons_catalog(figures_dir)
    icons = [it for it in (cat.get("icons") or []) if isinstance(it, dict) and it.get("id") and it.get("d")]
    by_cat: dict[str, list[dict[str, Any]]] = {}
    for ic in icons:
        cname = str(ic.get("cat") or "通用")
        by_cat.setdefault(cname, []).append(ic)
    lines = [
        f"# 科研流程图内置矢量图标速查库（共 {len(icons)} 枚 · 100% 支持 `--c1..--c6` 实时换色）",
        "",
        "## 使用方式",
        "将下方任一图标的 `SVG 图元` 嵌入外层 `<svg>` 即可（尺寸按卡片需要选 `16px–26px`，颜色务必用 `var(--c1)`..`var(--c6)` 或 `currentColor`，禁止写死无关硬编码色）：",
        "```html",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--c1)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">',
        "  <!-- 粘贴下方对应图标的图元 -->",
        "</svg>",
        "```",
        "若需要本篇论文专属微型示意（如小型趋势曲线、小网格、简单几何/物理示意），也可直接在卡片中编写 10–30 行简洁内联 `<svg>`，沿用 `--c1..--c6` 色板变量。",
        "",
    ]
    for cname, rows in by_cat.items():
        lines.append(f"## {cname}（{len(rows)}）")
        lines.append("")
        lines.append("| ID | 含义 | SVG 图元 (`viewBox=\"0 0 24 24\"`) |")
        lines.append("| --- | --- | --- |")
        for ic in rows:
            lines.append(f"| `{ic['id']}` | {ic.get('name', ic['id'])} | `{ic['d']}` |")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def default_color_prefs(figures_dir: Path | None = None) -> dict[str, Any]:
    """Return default persisted user color preferences structure."""
    cat = load_palettes_catalog(figures_dir)
    return {
        "schema_version": 1,
        "active_palette_id": "cur_slate_teal",
        "active_cmap_id": "parula",
        "active_alpha_pct": 0.0,
        "active_custom_colors": [],
        "active_custom_cmap_stops": [],
        "favorite_palettes": list(
            cat.get("default_favorite_palettes")
            or ["cur_npg", "cur_science", "cur_lancet", "cur_nejm", "cur_okabe", "cur_slate_teal", "cur_morandi", "cur_tol_muted"]
        ),
        "favorite_colormaps": list(cat.get("default_favorite_colormaps") or ["parula", "coolwarm", "viridis", "cividis", "rdbu", "mako"]),
        "custom_palettes": [],
        "custom_colormaps": [],
        "palette_renames": {},
        "colormap_renames": {},
    }


def load_custom_color_prefs(config_dir: Path, figures_dir: Path | None = None) -> dict[str, Any]:
    """Load persisted user custom palettes, colormaps, favorites, and renames from config/."""
    base = default_color_prefs(figures_dir)
    prefs_path = config_dir / "figure_color_prefs.json"
    if not prefs_path.is_file():
        return base
    try:
        raw = json.loads(prefs_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return base
    if not isinstance(raw, dict):
        return base
    merged = {**base}
    for key in (
        "active_palette_id",
        "active_cmap_id",
        "active_alpha_pct",
        "active_custom_colors",
        "active_custom_cmap_stops",
        "favorite_palettes",
        "favorite_colormaps",
        "custom_palettes",
        "custom_colormaps",
        "palette_renames",
        "colormap_renames",
    ):
        if key in raw and raw[key] is not None:
            merged[key] = raw[key]
    return merged


def save_custom_color_prefs(config_dir: Path, prefs: dict[str, Any], figures_dir: Path | None = None) -> dict[str, Any]:
    """Validate and atomically persist user custom color preferences to config/figure_color_prefs.json."""
    current = load_custom_color_prefs(config_dir, figures_dir)
    merged = {**current}
    if isinstance(prefs.get("active_palette_id"), str) and prefs["active_palette_id"].strip():
        merged["active_palette_id"] = prefs["active_palette_id"].strip()[:80]
    if isinstance(prefs.get("active_cmap_id"), str) and prefs["active_cmap_id"].strip():
        merged["active_cmap_id"] = prefs["active_cmap_id"].strip()[:80]
    if isinstance(prefs.get("active_alpha_pct"), (int, float)):
        merged["active_alpha_pct"] = round(max(0.0, min(85.0, float(prefs["active_alpha_pct"]))), 2)
    if isinstance(prefs.get("active_custom_colors"), list):
        merged["active_custom_colors"] = [
            normalize_hex(str(c)) for c in prefs["active_custom_colors"][:16] if str(c).strip()
        ]
    if isinstance(prefs.get("active_custom_cmap_stops"), list):
        merged["active_custom_cmap_stops"] = [
            normalize_hex(str(c)) for c in prefs["active_custom_cmap_stops"][:10] if str(c).strip()
        ]
    for list_key in ("favorite_palettes", "favorite_colormaps"):
        if isinstance(prefs.get(list_key), list):
            seen: list[str] = []
            for item in prefs[list_key]:
                sid = str(item or "").strip()[:80]
                if sid and sid not in seen:
                    seen.append(sid)
            merged[list_key] = seen
    if isinstance(prefs.get("custom_palettes"), list):
        clean_pals: list[dict[str, Any]] = []
        for entry in prefs["custom_palettes"][:120]:
            if not isinstance(entry, dict):
                continue
            pid = str(entry.get("id") or "").strip()[:80]
            name = str(entry.get("name") or pid).strip()[:80]
            colors = [normalize_hex(str(c)) for c in (entry.get("colors") or []) if str(c).strip()][:16]
            if pid and len(colors) >= 2:
                clean_pals.append(
                    {
                        "id": pid,
                        "name": name or pid,
                        "source": "自定义",
                        "curated": False,
                        "colors": colors,
                    }
                )
        merged["custom_palettes"] = clean_pals
    if isinstance(prefs.get("custom_colormaps"), list):
        clean_cmaps: list[dict[str, Any]] = []
        for entry in prefs["custom_colormaps"][:80]:
            if not isinstance(entry, dict):
                continue
            cid = str(entry.get("id") or "").strip()[:80]
            name = str(entry.get("name") or cid).strip()[:80]
            kind = str(entry.get("kind") or "sequential").strip()
            if kind not in ("sequential", "diverging"):
                kind = "sequential"
            stops = [normalize_hex(str(c)) for c in (entry.get("stops") or []) if str(c).strip()][:10]
            if cid and len(stops) >= 2:
                clean_cmaps.append({"id": cid, "name": name or cid, "kind": kind, "stops": stops})
        merged["custom_colormaps"] = clean_cmaps
    for map_key in ("palette_renames", "colormap_renames"):
        if isinstance(prefs.get(map_key), dict):
            cleaned_map: dict[str, str] = {}
            for k, v in list(prefs[map_key].items())[:300]:
                sk = str(k or "").strip()[:80]
                sv = str(v or "").strip()[:80]
                if sk and sv:
                    cleaned_map[sk] = sv
            merged[map_key] = cleaned_map

    config_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(config_dir / "figure_color_prefs.json", merged)
    return merged


def resolve_palette(
    palette_id: str,
    *,
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    config_dir: Path | None = None,
    figures_dir: Path | None = None,
) -> dict[str, Any]:
    """Resolve any discrete palette ID (232 bundled, custom, or legacy alias) into normalized hex colors."""
    pid = str(palette_id or "qinglan").strip()
    pid_low = pid.lower()

    if custom_colors:
        raw_colors = [normalize_hex(c) for c in custom_colors if str(c).strip()]
        if len(raw_colors) >= 2:
            return _apply_alpha_to_palette(
                {"id": pid or "custom", "name": pid or "自定义色板", "source": "自定义", "colors": raw_colors},
                alpha_pct,
            )

    if config_dir is not None:
        prefs = load_custom_color_prefs(config_dir, figures_dir)
        for item in prefs.get("custom_palettes") or []:
            if str(item.get("id") or "").lower() == pid_low:
                return _apply_alpha_to_palette(dict(item), alpha_pct)

    cat = load_palettes_catalog(figures_dir)
    for item in cat.get("palettes") or []:
        if str(item.get("id") or "").lower() == pid_low:
            return _apply_alpha_to_palette(dict(item), alpha_pct)

    if pid_low in LEGACY_STYLE_OVERRIDES:
        return _apply_alpha_to_palette(
            {
                "id": pid_low,
                "name": pid_low,
                "source": "经典学术",
                "colors": list(LEGACY_STYLE_OVERRIDES[pid_low]),
            },
            alpha_pct,
        )

    alias = LEGACY_PALETTE_ALIASES.get(pid_low)
    if alias:
        for item in cat.get("palettes") or []:
            if str(item.get("id") or "").lower() == alias:
                return _apply_alpha_to_palette(dict(item), alpha_pct)

    # Bridge the 29 plot_utils.ACADEMIC_PALETTES keys so callers never silently degrade to qinglan.
    if pid_low and pid_low in ACADEMIC_PALETTES:
        return _apply_alpha_to_palette(
            {
                "id": pid_low,
                "name": pid_low.replace("_", " ").title(),
                "source": "plot_utils",
                "colors": list(ACADEMIC_PALETTES[pid_low]),
            },
            alpha_pct,
        )

    # Fallback to first bundled palette (or qinglan default)
    for item in cat.get("palettes") or []:
        if str(item.get("id") or "").lower() == "qinglan":
            return _apply_alpha_to_palette(dict(item), alpha_pct)
    first = (cat.get("palettes") or [None])[0]
    if isinstance(first, dict):
        return _apply_alpha_to_palette(dict(first), alpha_pct)
    return _apply_alpha_to_palette(
        {"id": "qinglan", "name": "青岚学术", "source": "科研精选", "colors": list(LEGACY_STYLE_OVERRIDES["blue"])},
        alpha_pct,
    )


def _apply_alpha_to_palette(meta: dict[str, Any], alpha_pct: float) -> dict[str, Any]:
    a = max(0.0, min(85.0, float(alpha_pct or 0.0)))
    raw_colors = [normalize_hex(c) for c in (meta.get("colors") or [])]
    colors = [mix_hex(c, "#FFFFFF", a / 100.0) for c in raw_colors] if a > 0.0 else list(raw_colors)
    return {**meta, "raw_colors": raw_colors, "colors": colors, "alpha_pct": a}


def resolve_colormap(
    cmap_id: str = "parula",
    *,
    custom_stops: Sequence[str] | None = None,
    config_dir: Path | None = None,
    figures_dir: Path | None = None,
) -> dict[str, Any]:
    """Resolve any continuous/diverging colormap ID (25 bundled or custom) into hex stops."""
    cid = str(cmap_id or "parula").strip()
    cid_low = cid.lower()
    if custom_stops:
        stops = [normalize_hex(c) for c in custom_stops if str(c).strip()]
        if len(stops) >= 2:
            return {"id": cid or "custom_cmap", "name": cid or "自定义渐变", "kind": "sequential", "stops": stops}

    if config_dir is not None:
        prefs = load_custom_color_prefs(config_dir, figures_dir)
        for item in prefs.get("custom_colormaps") or []:
            if str(item.get("id") or "").lower() == cid_low:
                return dict(item)

    cat = load_palettes_catalog(figures_dir)
    for item in cat.get("colormaps") or []:
        if str(item.get("id") or "").lower() == cid_low:
            return dict(item)
    first = (cat.get("colormaps") or [None])[0]
    if isinstance(first, dict):
        return dict(first)
    return {
        "id": "parula",
        "name": "Parula (3D 二次曲面)",
        "kind": "sequential",
        "stops": ["#352A87", "#0363E1", "#1485D4", "#06A7C6", "#38B99E", "#92BF73", "#D9BA56", "#FCCE2E", "#F9FB0E"],
    }


def sample_colormap(stops: Sequence[str], t: float) -> str:
    """Sample a hex color from an ordered list of colormap stops at t in [0, 1]."""
    if not stops:
        return "#1D4E89"
    if len(stops) == 1:
        return normalize_hex(stops[0])
    clamped = max(0.0, min(1.0, float(t)))
    scaled = clamped * (len(stops) - 1)
    idx = min(len(stops) - 2, int(scaled))
    frac = scaled - idx
    return mix_hex(stops[idx], stops[idx + 1], frac)


def _is_harsh_warm_red(hex_color: str) -> bool:
    """Return True for high-saturation red/coral/crimson hues that overwhelm structural flowchart frames."""
    r, g, b = hex_to_rgb(hex_color)
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    h_deg = h * 360.0
    return s >= 0.48 and v >= 0.45 and (h_deg <= 24.0 or h_deg >= 332.0)


def _is_calm_cool_anchor(hex_color: str) -> bool:
    """Return True for calm blue/navy/indigo/teal hues suited to primary structural flowchart frames (--c1)."""
    r, g, b = hex_to_rgb(hex_color)
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    h_deg = h * 360.0
    return 155.0 <= h_deg <= 265.0 and 0.15 <= s <= 0.92 and 0.20 <= v <= 0.88


def _anchor_rank(hex_color: str) -> tuple[int, float]:
    """Rank cool structural anchor candidates: prefer deeper navy/cobalt/steel blues over very bright cyan."""
    r, g, b = hex_to_rgb(hex_color)
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    h_deg = h * 360.0
    is_deep_blue = 0 if (195.0 <= h_deg <= 250.0 and v <= 0.72) else (1 if 185.0 <= h_deg <= 255.0 else 2)
    return (is_deep_blue, abs(v - 0.52) + abs(s - 0.58) * 0.4)


def order_colors_for_diagram(colors: Sequence[str]) -> list[str]:
    """Semantically order a discrete palette for HTML/SVG flowcharts so `--c1` is a calm cool structural color.

    Data charts (Matplotlib `get_palette()`) keep their exact original order. For structural flowcharts,
    only palettes whose first two slots contain a high-chroma red/coral (e.g., `cur_npg`, `cur_nejm`,
    `cur_science`, `cur_lancet`, `cur_cobalt_coral`) are reordered so deep navy/blue anchors `--c1`,
    secondary calm colors follow, and vivid red/coral moves to accent slots (`--c5`/`--c6`).
    """
    norm = [normalize_hex(c) for c in colors if str(c).strip()]
    if len(norm) < 3:
        return norm
    head_has_harsh_red = _is_harsh_warm_red(norm[0]) or _is_harsh_warm_red(norm[1])
    if not head_has_harsh_red:
        return norm

    calm = [c for c in norm if not _is_harsh_warm_red(c)]
    harsh = [c for c in norm if _is_harsh_warm_red(c)]
    if not calm:
        return norm

    if _is_harsh_warm_red(norm[0]):
        cool_cands = [c for c in calm if _is_calm_cool_anchor(c)]
        if cool_cands:
            best_anchor = min(cool_cands, key=_anchor_rank)
            calm_rest = [c for c in calm if c != best_anchor]
            # Keep cool/teal/slate tones ahead of pale warm tones when promoting anchor
            cool_rest = [c for c in calm_rest if _is_calm_cool_anchor(c)]
            other_rest = [c for c in calm_rest if not _is_calm_cool_anchor(c)]
            ordered_calm = [best_anchor, *cool_rest, *other_rest]
        else:
            ordered_calm = calm
    else:
        ordered_calm = calm

    return [*ordered_calm, *harsh]


def derive_palette_tokens(
    palette_id: str = "qinglan",
    *,
    cmap_id: str = "parula",
    custom_colors: Sequence[str] | None = None,
    custom_stops: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    config_dir: Path | None = None,
    figures_dir: Path | None = None,
    diagram_role_order: bool = False,
) -> dict[str, Any]:
    """Derive 6 semantic color role slots, neutral printing colors, colormap stops, and CSS variables."""
    pal = resolve_palette(
        palette_id,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        config_dir=config_dir,
        figures_dir=figures_dir,
    )
    cmap = resolve_colormap(
        cmap_id,
        custom_stops=custom_stops,
        config_dir=config_dir,
        figures_dir=figures_dir,
    )
    colors = list(pal.get("colors") or ["#1D4E89", "#2A9D8F", "#D97706", "#B91C1C"])
    slot_colors = order_colors_for_diagram(colors) if diagram_role_order else colors
    slots = [derive_role_slot(slot_colors[i % len(slot_colors)]) for i in range(6)]
    is_print = str(palette_id or "").strip().lower() == "print"
    neutral = {
        "canvasBg": "#FFFFFF",
        "wireStroke": "#1F2937" if is_print else "#475569",
        "inkPrimary": "#111827",
        "inkMuted": "#4B5563" if is_print else "#64748B",
        "gridLine": "#E2E8F0",
    }

    css_vars: dict[str, str] = {
        "--canvas-bg": neutral["canvasBg"],
        "--wire-stroke": neutral["wireStroke"],
        "--ink-primary": neutral["inkPrimary"],
        "--ink-secondary": "#374151" if is_print else "#334155",
        "--ink-muted": neutral["inkMuted"],
        "--grid-line": neutral["gridLine"],
        # Compatibility tokens for existing HTML templates using themes.css variables
        "--bg": neutral["canvasBg"],
        "--surface": "#FFFFFF",
        "--ink": neutral["inkPrimary"],
        "--muted": neutral["inkMuted"],
        "--line": mix_hex(slots[0]["solid"], "#CBD5E1", 0.55),
        "--accent": slots[0]["solid"],
        "--accent-2": slots[1]["solid"],
        "--soft": slots[0]["soft"],
        "--soft-2": slots[1]["soft"],
        "--badge": slots[0]["tint"],
    }
    for idx, sl in enumerate(slots, start=1):
        css_vars[f"--c{idx}"] = sl["solid"]
        css_vars[f"--c{idx}-solid"] = sl["solid"]
        css_vars[f"--c{idx}-tint"] = sl["tint"]
        css_vars[f"--c{idx}-soft"] = sl["soft"]
        css_vars[f"--c{idx}-light"] = mix_hex(sl["solid"], "#FFFFFF", 0.62)
        css_vars[f"--c{idx}-mid"] = mix_hex(sl["solid"], "#FFFFFF", 0.34)
        css_vars[f"--c{idx}-dark"] = mix_hex(sl["solid"], "#0F172A", 0.28)
        css_vars[f"--c{idx}-ink"] = sl["ink"]
    for idx in range(6, 8):
        css_vars[f"--c{idx + 1}"] = normalize_hex(slot_colors[idx % len(slot_colors)])

    cmap_stops = [normalize_hex(s) for s in (cmap.get("stops") or ["#352A87", "#38B99E", "#F9FB0E"]) if str(s).strip()]
    if len(cmap_stops) < 2:
        cmap_stops = ["#352A87", "#38B99E", "#F9FB0E"]
    sampled_cmap = [sample_colormap(cmap_stops, i / 7.0) for i in range(8)]
    for idx, hex_val in enumerate(sampled_cmap, start=1):
        css_vars[f"--cmap-{idx}"] = hex_val
    for idx in range(64):
        css_vars[f"--cmap-s{idx}"] = sample_colormap(cmap_stops, idx / 63.0)
    css_vars["--cmap-grad"] = f"linear-gradient(90deg, {', '.join(cmap_stops)})"
    css_vars["--cmap-grad-v"] = f"linear-gradient(180deg, {', '.join(cmap_stops)})"

    return {
        "palette": pal,
        "cmap": {**cmap, "stops": cmap_stops, "sampled": sampled_cmap},
        "colors": colors,
        "raw_colors": list(pal.get("raw_colors") or colors),
        "slots": slots,
        "neutral": neutral,
        "css_vars": css_vars,
    }


def css_vars_block(tokens: dict[str, Any], selector: str = ":root, body") -> str:
    """Format derived palette CSS custom properties into a CSS rule block."""
    cv = tokens.get("css_vars") or {}
    lines = [f"  {k}: {v};" for k, v in cv.items()]
    return f"{selector} {{\n" + "\n".join(lines) + "\n}"


def build_matplotlib_colormap(
    cmap_id: str = "parula",
    *,
    custom_stops: Sequence[str] | None = None,
    config_dir: Path | None = None,
    figures_dir: Path | None = None,
) -> Any:
    """Build a Matplotlib LinearSegmentedColormap from any bundled or custom colormap ID."""
    from matplotlib.colors import LinearSegmentedColormap

    cm = resolve_colormap(
        cmap_id,
        custom_stops=custom_stops,
        config_dir=config_dir,
        figures_dir=figures_dir,
    )
    stops = list(cm.get("stops") or ["#352A87", "#38B99E", "#F9FB0E"])
    return LinearSegmentedColormap.from_list(f"nma_{cm['id']}", stops, N=256)
