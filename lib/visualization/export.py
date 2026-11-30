"""Export vector PDF/SVG and PNG preview at the intended physical size."""
import os
import uuid
import warnings

from matplotlib.text import Text

from .evidence import path_in, register
from .quality import (MONO_WARN_RATIO, content_coverage, inspect_png,
                      legend_data_overlap, legend_patch_overlap,
                      legend_scatter_overlap, missing_legend,
                      near_monochrome, texts_overlap)


def export(fig, root, figure_id, *, sources, script, claim, caption, settings, included=True):
    # Do not use tight cropping: it changes the declared physical width.
    issues = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        # Locators keep extra tick artists beyond the visible limits; those are
        # not drawn by Axis and must not be reported as clipped visible text.
        hidden_ticks = set()
        for ax in fig.axes:
            for axis in (ax.xaxis, ax.yaxis):
                low, high = sorted(axis.get_view_interval())
                for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                    if not low <= tick.get_loc() <= high:
                        hidden_ticks.update((id(tick.label1), id(tick.label2)))
        for text in fig.findobj(Text):
            if id(text) in hidden_ticks or not text.get_visible() or not text.get_text().strip():
                continue
            if text.get_fontsize() < settings["min_font_size"]:
                issues.append("文字小于最小字号: " + text.get_text())
            box = text.get_window_extent(renderer)
            if not (box.width and box.height):
                continue
            # Text entirely outside the canvas is not visible (mplot3d creates
            # off-screen labels for its far axes); flag only text that is
            # partially clipped and therefore actually readable-but-cut.
            if (box.x1 < 0 or box.y1 < 0 or box.x0 > fig.bbox.width
                    or box.y0 > fig.bbox.height):
                continue
            if box.x0 < -1 or box.y0 < -1 or box.x1 > fig.bbox.width + 1 or box.y1 > fig.bbox.height + 1:
                issues.append("文字超出画布: " + text.get_text())
        # 多序列没图例：图例是编码的一部分，不是装饰。直接标注可替代。
        issues.extend(missing_legend(fig))
        # 图例压柱/填充：折线版 legend_data_overlap 看不到 hist/bar。
        issues.extend(legend_patch_overlap(fig))
        # 图例压散点：折线/柱都看不到的第三种。
        issues.extend(legend_scatter_overlap(fig))
        # 图例压数据：在**画完但还没存**时查最准（需要 renderer 的显示坐标）。
        # 挡下来的是"图例落在稠密曲线上"这类人眼一看就废的问题。
        issues.extend(legend_data_overlap(fig))
        # 注记互相压：越界、小字号、图例压曲线各有人管，
        # 而"一段注记压住另一段注记"三道都不管。`fig_geometry` 里标签间距取 4.6 时，
        # 「对流传质／水分出」的第二行会压到下方四行首行（改 6.2 才够）。
        # 判据是 bbox 重叠**面积占比**，所以"挤但没压"（6.2 时净空仅 5 px）它抓不到 ——
        # 那属于排版余量，仍靠目检；别把它当"排版没问题"的证明。
        # 压掉一大半才挡复核，压住一角只报（避免标点/上下标挨着就拦下整条链）。
        overlap_errors, overlap_warnings = texts_overlap(fig)
        issues.extend(overlap_errors)
        for w in overlap_warnings:
            print(f"⚠️ 注记提醒：{w}", flush=True)
        artifacts = []
        # Validate identifier before constructing output filenames.
        import re
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", figure_id):
            raise ValueError("Invalid figure id")
        for suffix in (".pdf", ".svg", ".png"):
            rel = f"figures/{figure_id}{suffix}"
            out = path_in(root, rel)
            out.parent.mkdir(parents=True, exist_ok=True)
            # Draw to a sibling temp file and replace atomically: Windows
            # viewers keep a read handle on an open PNG, and a direct
            # ``savefig`` then fails with OSError.
            tmp = out.with_name(f"{out.stem}.{uuid.uuid4().hex}.tmp{suffix}")
            fig.savefig(tmp, dpi=settings["dpi"], facecolor="white",
                        format=suffix.lstrip("."))
            os.replace(tmp, out)
            artifacts.append(rel)
            if suffix == ".png":
                # 位图三查。**error 进 auto_issues 挡复核**，
                # warning（边界暗像素偏多）只报不挡 —— 它是启发式，误伤真图不值当。
                png_errors, png_warnings = inspect_png(out, settings, figure_id=figure_id)
                issues.extend(png_errors)
                for w in png_warnings:
                    print(f"⚠️ 位图提醒：{w}", flush=True)
                # 近乎单色**只提醒**（不进 auto_issues）：折线图的大片白底、流程图的同色方框
                # 都会命中，误伤真图不值当。它给的是"值得看一眼"的信号 —— 场图低值区占 76%
                # 时，色阶低端会把一大片画成同色、白网格线全被吃掉，正是它要提示的情形。
                mono, modal = near_monochrome(out)
                if mono >= MONO_WARN_RATIO:
                    print(f"⚠️ 近单色提醒：{figure_id} 的非白像素 {mono:.0%} 是同一个颜色"
                          f" rgb{modal} —— 若这是场图，说明该窗口内场近乎平坦，"
                          f"考虑改成剖面/折线，或裁色阶低端（config 的 _slice_note）", flush=True)
                # 信息密度：内容框只占画布一小块时提醒（不挡复核 —— 地图/稀疏散点
                # 可能本来就这样；⑦/⑧ 结合 claim 判断）。这是用户点名的
                # “一大批空白只用上非常非常小一部分”。
                try:
                    cc = content_coverage(out)
                    if cc["bbox_area_ratio"] < 0.30:
                        print(f"⚠️ 信息密度提醒：{figure_id} 的内容框只占画布 "
                              f"{cc['bbox_area_ratio']:.0%}（非白像素 {cc['coverage']:.1%}）"
                              f"—— 检查是否大片空白、只用了很小一块；考虑改半栏/裁范围/拆面板。",
                              flush=True)
                except Exception:        # noqa: BLE001 —— 辅助提醒，绝不挡出图
                    pass
        issues.extend(str(w.message) for w in caught if "Glyph" in str(w.message)
                      or "constrained_layout" in str(w.message))
    return register(root, figure_id, artifacts=artifacts, sources=sources, script=script,
                    claim=claim, caption=caption, width_mm=float(fig.get_figwidth() * 25.4),
                    height_mm=float(fig.get_figheight() * 25.4),
                    auto_issues=sorted(set(issues)), included=included)
