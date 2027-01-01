"""Single-source-of-truth scientific color context resolver shared across U4, Studio, Python plots, and Workbench."""

from __future__ import annotations

import hashlib
import json
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from core.figures.palette_engine import (
    derive_palette_tokens,
    hex_to_rgb,
    load_custom_color_prefs,
    load_palettes_catalog,
    normalize_hex,
)

DEFAULT_PALETTE_ID = "cur_npg"
DEFAULT_CMAP_ID = "parula"

# Curated vivid, high-contrast academic palettes & colormaps for autonomous agent selection
CURATED_AGENT_PALETTES: tuple[str, ...] = (
    "cur_npg",
    "cur_science",
    "cur_okabe",
    "cur_tol_vibrant",
    "cur_cobalt_coral",
    "cur_nejm",
    "cur_lancet",
    "cur_teal_orange",
    "cur_spring_field",
    "cur_retro_sci",
)
CURATED_AGENT_CMAPS: tuple[str, ...] = (
    "parula",
    "ylorrd",
    "inferno",
    "viridis",
    "mako",
    "coolwarm",
    "rdbu",
    "rdylbu",
)


@dataclass(frozen=True)
class EffectiveColorContext:
    """Resolved scientific palette, continuous/diverging colormap, alpha, and semantic tokens."""

    palette_id: str
    palette_name: str
    colors: tuple[str, ...]
    raw_colors: tuple[str, ...]
    alpha_pct: float
    cmap_id: str
    cmap_name: str
    cmap_kind: str
    cmap_stops: tuple[str, ...]
    favorite_palettes: tuple[str, ...]
    favorite_colormaps: tuple[str, ...]
    tokens: dict[str, Any]
    config_dir: Path | None = None

    def to_env_dict(self) -> dict[str, str]:
        """Serialize effective color settings into subprocess environment variables."""
        env: dict[str, str] = {
            "NMA_FIG_PALETTE": self.palette_id,
            "NMA_FIG_PALETTE_ALPHA": f"{self.alpha_pct:g}",
            "NMA_FIG_CMAP": self.cmap_id,
        }
        if self.config_dir is not None:
            env["NMA_CONFIG_DIR"] = str(self.config_dir.resolve())
        if self.raw_colors:
            env["NMA_FIG_CUSTOM_COLORS"] = json.dumps(list(self.raw_colors))
        if self.cmap_stops:
            env["NMA_FIG_CUSTOM_CMAP_STOPS"] = json.dumps(list(self.cmap_stops))
        return env

    def to_dict(self) -> dict[str, Any]:
        """Serialize into a JSON-safe metadata dictionary."""
        return {
            "palette_id": self.palette_id,
            "palette_name": self.palette_name,
            "colors": list(self.colors),
            "raw_colors": list(self.raw_colors),
            "alpha_pct": self.alpha_pct,
            "cmap_id": self.cmap_id,
            "cmap_name": self.cmap_name,
            "cmap_kind": self.cmap_kind,
            "cmap_stops": list(self.cmap_stops),
            "favorite_palettes": list(self.favorite_palettes),
            "favorite_colormaps": list(self.favorite_colormaps),
        }


def _parse_json_hex_list(raw: str | None) -> list[str] | None:
    text = str(raw or "").strip()
    if not text:
        return None
    try:
        parsed = json.loads(text)
    except ValueError:
        return None
    if not isinstance(parsed, list):
        return None
    cleaned = [normalize_hex(str(item)) for item in parsed if str(item).strip()]
    return cleaned if len(cleaned) >= 2 else None


def _discover_config_dir(
    config_dir: Path | None = None,
    app_paths: Any | None = None,
    env: Mapping[str, str] | None = None,
) -> Path | None:
    if config_dir is not None:
        return Path(config_dir).resolve()
    if app_paths is not None and getattr(app_paths, "config_dir", None) is not None:
        return Path(app_paths.config_dir).resolve()
    source_env = env if env is not None else os.environ
    env_cfg = str(source_env.get("NMA_CONFIG_DIR") or "").strip()
    if env_cfg:
        cand = Path(env_cfg).resolve()
        if cand.exists() or cand.parent.exists():
            return cand
    env_root = str(source_env.get("NMA_APP_ROOT") or "").strip()
    if env_root:
        cand = (Path(env_root) / "config").resolve()
        if cand.exists() or cand.parent.exists():
            return cand
    repo_cfg = (Path(__file__).resolve().parents[2] / "config").resolve()
    if repo_cfg.is_dir():
        return repo_cfg
    return None


def _discover_cwd_work_dir() -> Path | None:
    """Detect active workspace work/ directory from cwd when scripts run without an explicit ws object."""
    try:
        cwd = Path.cwd().resolve()
    except OSError:
        return None
    for cand in (cwd, cwd.parent, cwd.parent.parent):
        if (cand / "reports" / "FIGURE_PLAN.json").is_file() or (cand / "figures" / "house_style.json").is_file():
            return cand
        if (cand / "reports" / "TASK_CONTRACT.json").is_file():
            return cand
    return None


def _read_workspace_plan_colors(ws: Any | None, *, fallback_cwd: bool = False) -> dict[str, Any]:
    reports_dir = getattr(ws, "reports_dir", None) if ws is not None else None
    if reports_dir is None and fallback_cwd:
        wdir = _discover_cwd_work_dir()
        reports_dir = (wdir / "reports") if wdir is not None else None
    if reports_dir is None:
        return {}
    plan_path = Path(reports_dir) / "FIGURE_PLAN.json"
    if not plan_path.is_file():
        return {}
    try:
        raw = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _read_workspace_house_style_colors(ws: Any | None, *, fallback_cwd: bool = False) -> dict[str, Any]:
    figures_dir = getattr(ws, "figures_dir", None) if ws is not None else None
    if figures_dir is None and fallback_cwd:
        wdir = _discover_cwd_work_dir()
        figures_dir = (wdir / "figures") if wdir is not None else None
    if figures_dir is None:
        return {}
    hs_path = Path(figures_dir) / "house_style.json"
    if not hs_path.is_file():
        return {}
    try:
        raw = json.loads(hs_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _read_figure_entry_colors(ws_plan: Mapping[str, Any], fig_id: str | None) -> dict[str, Any]:
    fid = str(fig_id or "").strip()
    if not fid or not isinstance(ws_plan, Mapping):
        return {}
    for item in ws_plan.get("figures") or ():
        if isinstance(item, Mapping) and str(item.get("fig_id") or "").strip() == fid:
            return dict(item)
    return {}


def _pick_workspace_seed_palette(ws: Any | None, *, fallback_cwd: bool = False) -> tuple[str, str]:
    """Deterministically pick an academic palette & colormap pair from the paper/workspace identity."""
    seed = ""
    reports_dir = getattr(ws, "reports_dir", None) if ws is not None else None
    ws_root = getattr(ws, "root", None) if ws is not None else None
    if reports_dir is None and fallback_cwd:
        wdir = _discover_cwd_work_dir()
        if wdir is not None:
            reports_dir = wdir / "reports"
            ws_root = wdir.parent if wdir.name == "work" else wdir
    if reports_dir is not None:
        contract = Path(reports_dir) / "TASK_CONTRACT.json"
        if contract.is_file():
            try:
                data = json.loads(contract.read_text(encoding="utf-8-sig"))
                if isinstance(data, dict):
                    seed = str(data.get("project_id") or data.get("title") or "").strip()
            except (OSError, ValueError):
                seed = ""
    if not seed and ws_root is not None:
        seed = Path(ws_root).name
    if not seed:
        return DEFAULT_PALETTE_ID, DEFAULT_CMAP_ID
    digest = hashlib.sha256(seed.encode("utf-8", errors="replace")).digest()
    pal_idx = int.from_bytes(digest[:4], "big") % len(CURATED_AGENT_PALETTES)
    cmap_idx = int.from_bytes(digest[4:8], "big") % len(CURATED_AGENT_CMAPS)
    return CURATED_AGENT_PALETTES[pal_idx], CURATED_AGENT_CMAPS[cmap_idx]


def resolve_effective_color_context(
    *,
    palette_id: str | None = None,
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float | None = None,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    ws: Any | None = None,
    fig_id: str | None = None,
    config_dir: Path | None = None,
    app_paths: Any | None = None,
    figures_dir: Path | None = None,
    respect_env: bool = True,
    inherit_ui_prefs: bool | None = None,
    env: Mapping[str, str] | None = None,
) -> EffectiveColorContext:
    """Resolve active palette and colormap.

    - Atlas/preview calls (`ws is None` and `inherit_ui_prefs` not False) read `config/figure_color_prefs.json` active selection.
    - Paper/workspace generation (`ws is not None` or `inherit_ui_prefs=False`) NEVER inherits Atlas preview clicks;
      precedence is: explicit request > env > per-figure plan > paper FIGURE_PLAN.json > house_style.json > workspace seed.
    """
    source_env = env if env is not None else os.environ
    eff_cfg_dir = _discover_config_dir(config_dir=config_dir, app_paths=app_paths, env=source_env)
    use_ui_prefs = (ws is None) if inherit_ui_prefs is None else bool(inherit_ui_prefs)
    fallback_cwd = ws is None and not use_ui_prefs
    prefs = (
        load_custom_color_prefs(eff_cfg_dir, figures_dir)
        if eff_cfg_dir is not None
        else {
            "active_palette_id": DEFAULT_PALETTE_ID,
            "active_cmap_id": DEFAULT_CMAP_ID,
            "active_alpha_pct": 0.0,
            "active_custom_colors": [],
            "active_custom_cmap_stops": [],
            "favorite_palettes": [],
            "favorite_colormaps": [],
        }
    )
    ws_plan = _read_workspace_plan_colors(ws, fallback_cwd=fallback_cwd)
    ws_hs = _read_workspace_house_style_colors(ws, fallback_cwd=fallback_cwd)
    fig_entry = _read_figure_entry_colors(ws_plan, fig_id)
    seed_pal, seed_cmap = _pick_workspace_seed_palette(ws, fallback_cwd=fallback_cwd)

    # 1) Palette ID
    req_pal = str(palette_id or "").strip()
    env_pal = str(source_env.get("NMA_FIG_PALETTE") or "").strip() if respect_env else ""
    fig_pal = str(fig_entry.get("palette_id") or "").strip()
    ws_pal = str(ws_plan.get("palette_id") or "").strip() or str(ws_hs.get("palette_id") or "").strip()
    pref_pal = str(prefs.get("active_palette_id") or "").strip() if use_ui_prefs else ""
    eff_palette_id = req_pal or env_pal or fig_pal or ws_pal or pref_pal or seed_pal or DEFAULT_PALETTE_ID

    # 2) Custom discrete colors (only inherit from lower priority if palette_id wasn't overridden to a different ID)
    eff_custom_colors: list[str] | None = None
    if custom_colors:
        cleaned = [normalize_hex(str(c)) for c in custom_colors if str(c).strip()]
        if len(cleaned) >= 2:
            eff_custom_colors = cleaned
    else:
        same_as_env_pal = bool(req_pal and env_pal and req_pal.lower() == env_pal.lower())
        if not req_pal or same_as_env_pal:
            env_custom = _parse_json_hex_list(source_env.get("NMA_FIG_CUSTOM_COLORS")) if respect_env else None
            if env_custom:
                eff_custom_colors = env_custom
        if eff_custom_colors is None and not req_pal and not env_pal and not fig_pal:
            if isinstance(ws_plan.get("custom_colors"), list) and len(ws_plan["custom_colors"]) >= 2:
                eff_custom_colors = [normalize_hex(str(c)) for c in ws_plan["custom_colors"] if str(c).strip()]
            elif (
                use_ui_prefs
                and not ws_pal
                and isinstance(prefs.get("active_custom_colors"), list)
                and len(prefs["active_custom_colors"]) >= 2
            ):
                eff_custom_colors = [normalize_hex(str(c)) for c in prefs["active_custom_colors"] if str(c).strip()]

    # 3) Alpha / lightness blend
    eff_alpha = 0.0
    if alpha_pct is not None:
        eff_alpha = float(alpha_pct)
    else:
        env_alpha = str(source_env.get("NMA_FIG_PALETTE_ALPHA") or "").strip() if respect_env else ""
        if env_alpha:
            try:
                eff_alpha = float(env_alpha)
            except ValueError:
                eff_alpha = 0.0
        elif isinstance(ws_plan.get("alpha_pct"), (int, float)):
            eff_alpha = float(ws_plan["alpha_pct"])
        elif use_ui_prefs and isinstance(prefs.get("active_alpha_pct"), (int, float)):
            eff_alpha = float(prefs["active_alpha_pct"])
    eff_alpha = max(0.0, min(85.0, eff_alpha))

    # 4) Continuous / diverging colormap ID
    req_cmap = str(cmap_id or "").strip()
    env_cmap = str(source_env.get("NMA_FIG_CMAP") or "").strip() if respect_env else ""
    fig_cmap = str(fig_entry.get("cmap_id") or "").strip()
    ws_cmap = str(ws_plan.get("cmap_id") or "").strip() or str(ws_hs.get("cmap_id") or "").strip()
    pref_cmap = str(prefs.get("active_cmap_id") or "").strip() if use_ui_prefs else ""
    eff_cmap_id = req_cmap or env_cmap or fig_cmap or ws_cmap or pref_cmap or seed_cmap or DEFAULT_CMAP_ID

    # 5) Custom colormap stops
    eff_custom_stops: list[str] | None = None
    if custom_cmap_stops:
        cleaned_stops = [normalize_hex(str(c)) for c in custom_cmap_stops if str(c).strip()]
        if len(cleaned_stops) >= 2:
            eff_custom_stops = cleaned_stops
    else:
        same_as_env_cmap = bool(req_cmap and env_cmap and req_cmap.lower() == env_cmap.lower())
        if not req_cmap or same_as_env_cmap:
            env_stops = _parse_json_hex_list(source_env.get("NMA_FIG_CUSTOM_CMAP_STOPS")) if respect_env else None
            if env_stops:
                eff_custom_stops = env_stops
        if eff_custom_stops is None and not req_cmap and not env_cmap and not fig_cmap:
            if isinstance(ws_plan.get("custom_cmap_stops"), list) and len(ws_plan["custom_cmap_stops"]) >= 2:
                eff_custom_stops = [normalize_hex(str(c)) for c in ws_plan["custom_cmap_stops"] if str(c).strip()]
            elif (
                use_ui_prefs
                and not ws_cmap
                and isinstance(prefs.get("active_custom_cmap_stops"), list)
                and len(prefs["active_custom_cmap_stops"]) >= 2
            ):
                eff_custom_stops = [normalize_hex(str(c)) for c in prefs["active_custom_cmap_stops"] if str(c).strip()]

    tokens = derive_palette_tokens(
        eff_palette_id,
        cmap_id=eff_cmap_id,
        custom_colors=eff_custom_colors,
        custom_stops=eff_custom_stops,
        alpha_pct=eff_alpha,
        config_dir=eff_cfg_dir,
        figures_dir=figures_dir,
    )
    pal = tokens["palette"]
    cm = tokens["cmap"]
    is_native = eff_palette_id.lower() == "native"
    return EffectiveColorContext(
        palette_id="native" if is_native else str(pal.get("id") or eff_palette_id),
        palette_name="模板原色 (Native)" if is_native else str(pal.get("name") or eff_palette_id),
        colors=tuple(tokens["colors"]),
        raw_colors=tuple(tokens.get("raw_colors") or tokens["colors"]),
        alpha_pct=float(pal.get("alpha_pct") or eff_alpha),
        cmap_id=str(cm.get("id") or eff_cmap_id),
        cmap_name=str(cm.get("name") or eff_cmap_id),
        cmap_kind=str(cm.get("kind") or "sequential"),
        cmap_stops=tuple(cm.get("stops") or ()),
        favorite_palettes=tuple(str(x) for x in (prefs.get("favorite_palettes") or []) if str(x).strip()),
        favorite_colormaps=tuple(str(x) for x in (prefs.get("favorite_colormaps") or []) if str(x).strip()),
        tokens=tokens,
        config_dir=eff_cfg_dir,
    )


def _color_distance(hex_a: str, hex_b: str) -> float:
    ra, ga, ba = hex_to_rgb(hex_a)
    rb, gb, bb = hex_to_rgb(hex_b)
    return math.sqrt((ra - rb) ** 2 + (ga - gb) ** 2 + (ba - bb) ** 2)


def pick_recolour_palettes(
    base_ctx: EffectiveColorContext,
    *,
    count: int = 4,
    requested_palette_ids: Sequence[str] | None = None,
    figures_dir: Path | None = None,
) -> list[EffectiveColorContext]:
    """Select `count` visually distinct palettes, preferring requested IDs, then custom & favorite palettes."""
    target_n = max(1, min(6, int(count)))
    cfg_dir = base_ctx.config_dir
    prefs = load_custom_color_prefs(cfg_dir, figures_dir) if cfg_dir is not None else {}
    cat = load_palettes_catalog(figures_dir)

    ordered_ids: list[str] = []
    if requested_palette_ids:
        for pid in requested_palette_ids:
            cleaned = str(pid or "").strip()
            if cleaned and cleaned not in ordered_ids:
                ordered_ids.append(cleaned)

    # Prioritize user's custom palettes + favorites + curated high-contrast journal palettes
    candidate_pool: list[str] = []
    for item in prefs.get("custom_palettes") or []:
        cid = str(item.get("id") or "").strip()
        if cid and cid not in candidate_pool:
            candidate_pool.append(cid)
    for fid in base_ctx.favorite_palettes:
        if fid and fid not in candidate_pool:
            candidate_pool.append(fid)
    for fallback in (
        "cur_npg",
        "cur_science",
        "cur_okabe",
        "cur_tol_vibrant",
        "cur_cobalt_coral",
        "cur_nejm",
        "cur_lancet",
        "cur_teal_orange",
    ):
        if fallback not in candidate_pool:
            candidate_pool.append(fallback)
    for item in (cat.get("palettes") or [])[:40]:
        pid = str(item.get("id") or "").strip()
        if pid and pid not in candidate_pool:
            candidate_pool.append(pid)

    chosen: list[EffectiveColorContext] = []
    chosen_ids: set[str] = set()

    def _resolve_one(pid: str) -> EffectiveColorContext:
        return resolve_effective_color_context(
            palette_id=pid,
            alpha_pct=base_ctx.alpha_pct,
            cmap_id=base_ctx.cmap_id,
            custom_cmap_stops=list(base_ctx.cmap_stops) if base_ctx.cmap_stops else None,
            config_dir=cfg_dir,
            figures_dir=figures_dir,
            respect_env=False,
        )

    # First honor explicitly requested palette IDs
    for pid in ordered_ids:
        if len(chosen) >= target_n:
            break
        ctx = _resolve_one(pid)
        if ctx.palette_id not in chosen_ids:
            chosen.append(ctx)
            chosen_ids.add(ctx.palette_id)

    # Fill remaining slots greedily by maximum visual distance of primary/secondary colors
    remaining_candidates = [
        _resolve_one(pid)
        for pid in candidate_pool
        if pid not in chosen_ids
    ]
    # Keep current palette out of first auto-pick unless requested so user sees genuine alternatives
    if not chosen and remaining_candidates:
        first = next((c for c in remaining_candidates if c.palette_id != base_ctx.palette_id), remaining_candidates[0])
        chosen.append(first)
        chosen_ids.add(first.palette_id)

    while len(chosen) < target_n:
        best_cand: EffectiveColorContext | None = None
        best_dist = -1.0
        for cand in remaining_candidates:
            if cand.palette_id in chosen_ids:
                continue
            c0 = cand.colors[0] if cand.colors else "#1D4E89"
            c1 = cand.colors[1] if len(cand.colors) > 1 else c0
            min_d = min(
                _color_distance(c0, ex.colors[0] if ex.colors else "#000000")
                + 0.6 * _color_distance(c1, ex.colors[1] if len(ex.colors) > 1 else "#000000")
                for ex in chosen
            )
            # Slight bonus if different from base palette
            if cand.palette_id != base_ctx.palette_id:
                min_d += 25.0
            if min_d > best_dist:
                best_dist = min_d
                best_cand = cand
        if best_cand is None:
            break
        chosen.append(best_cand)
        chosen_ids.add(best_cand.palette_id)

    return chosen
