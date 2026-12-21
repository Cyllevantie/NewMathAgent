import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from scipy.ndimage import gaussian_filter

try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except ImportError:
    PALETTE = ['#2B6CB0', '#D97724', '#2F855A', '#805AD5', '#C53030', '#718096']
    CMAP = plt.cm.viridis

# ----------------- 全局样式 -----------------
plt.rcParams['font.sans-serif'] = [
    'Microsoft YaHei', 'SimHei', 'WenQuanYi Micro Hei', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
np.random.seed(42)


# ----------------- 合成港口场与误差纹理生成工具 -----------------
def soft_rect(X, Y, x0, x1, y0, y1, edge=0.02):
    fx = 0.5 * (np.tanh((X - x0) / edge) - np.tanh((X - x1) / edge))
    fy = 0.5 * (np.tanh((Y - y0) / edge) - np.tanh((Y - y1) / edge))
    return fx * fy


def make_ground_truth(case_id=1, N=160):
    lin = np.linspace(0.0, 1.0, N)
    X, Y = np.meshgrid(lin, lin)

    if case_id == 1:
        # 港区集装箱堆场与泊位装卸效率场
        img = 0.42 + 0.04 * (X - 0.5) + 0.03 * (Y - 0.5)
        # 左上对角集装箱贝位纹理块
        mask_tl = soft_rect(X, Y, 0.06, 0.50, 0.52, 0.94, edge=0.01)
        diag_tl = 0.5 + 0.5 * np.sin(46.0 * (X + Y))
        val_tl = 0.25 + 0.55 * diag_tl
        img = img * (1 - 0.92 * mask_tl) + val_tl * (0.92 * mask_tl)

        # 右上斜向岸桥轨迹条纹块
        mask_tr = soft_rect(X, Y, 0.54, 0.94, 0.52, 0.94, edge=0.01)
        diag_tr = 0.5 + 0.5 * np.sin(38.0 * (X - 0.85 * Y))
        val_tr = 0.22 + 0.62 * diag_tr
        img = img * (1 - 0.92 * mask_tr) + val_tr * (0.92 * mask_tr)

        # 左下低效拥堵暗方块
        mask_bl = soft_rect(X, Y, 0.06, 0.44, 0.06, 0.44, edge=0.01)
        img = img * (1 - 0.90 * mask_bl) + 0.12 * (0.90 * mask_bl)

        # 右下高负荷装卸圆盘
        r_disc = np.sqrt((X - 0.68) ** 2 + (Y - 0.29) ** 2)
        disc_mask = 1.0 / (1.0 + np.exp((r_disc - 0.22) / 0.008))
        img = img * (1 - disc_mask) + 0.86 * disc_mask

        # 中部水平短杆
        mask_bar = soft_rect(X, Y, 0.28, 0.47, 0.45, 0.51, edge=0.006)
        img = img * (1 - 0.85 * mask_bar) + 0.92 * (0.85 * mask_bar)

        return np.clip(gaussian_filter(img, sigma=0.6), 0.0, 1.0)

    else:
        # 同心圆泊位扩散与右侧棋盘网格场
        img = 0.38 + 0.05 * np.sin(3.0 * X)
        cx, cy = 0.32, 0.54
        r = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
        # 同心环
        rings = 0.5 + 0.5 * np.cos(42.0 * r) * np.exp(-2.2 * r)
        img = img + 0.46 * rings
        # 右侧棋盘格
        mask_chk = soft_rect(X, Y, 0.54, 0.94, 0.08, 0.90, edge=0.01)
        chk = 0.5 + 0.5 * np.tanh(8.0 * np.sin(26.0 * X) * np.sin(26.0 * Y))
        val_chk = 0.20 + 0.62 * chk
        img = img * (1 - 0.92 * mask_chk) + val_chk * (0.92 * mask_chk)
        return np.clip(gaussian_filter(img, sigma=0.6), 0.0, 1.0)


def degrade_field(gt, method='input', case_id=1):
    N = gt.shape[0]
    lin = np.linspace(0.0, 1.0, N)
    X, Y = np.meshgrid(lin, lin)
    rng = np.random.RandomState(42 + case_id * 10 + len(method))

    if method == 'input':
        # 强高斯模糊 + 块状失真
        deg = gaussian_filter(gt, sigma=6.5)
        deg = 0.75 * deg + 0.25 * gaussian_filter(gt, sigma=1.5)
        deg += rng.normal(0.0, 0.035, size=gt.shape)
        deg = gaussian_filter(deg, sigma=1.2)
        return np.clip(deg, 0.0, 1.0)

    elif method == 'ours':
        # 高保真重构：保留清晰边缘与细微纹理
        deg = gaussian_filter(gt, sigma=0.75)
        deg = 0.92 * gt + 0.08 * deg
        deg += rng.normal(0.0, 0.003, size=gt.shape)
        return np.clip(deg, 0.0, 1.0)

    elif method == 'method_a':
        # 局部平滑过度但中频保留不足
        deg = gaussian_filter(gt, sigma=3.0)
        deg = 0.85 * deg + 0.15 * gaussian_filter(gt, sigma=0.8)
        deg += rng.normal(0.0, 0.012, size=gt.shape)
        return np.clip(deg, 0.0, 1.0)

    else:
        # 方法B：有伪影与散斑噪声
        deg = gaussian_filter(gt, sigma=2.2)
        deg += rng.normal(0.0, 0.025, size=gt.shape)
        deg = gaussian_filter(deg, sigma=0.7)
        # 叠加微弱网格伪影
        artifact = 0.015 * np.sin(55.0 * X) * np.sin(55.0 * Y)
        return np.clip(deg + artifact, 0.0, 1.0)


# ----------------- 主绘图函数 -----------------
def plot_figure():
    cmap_img = LinearSegmentedColormap.from_list(
        'portfield',
        [PALETTE[0], '#89B4E8', '#F4C892', PALETTE[1], '#9B2C2C'],
        N=256
    )
    cmap_err = LinearSegmentedColormap.from_list(
        'errmap',
        ['#FFFFFF', '#D8ECF8', '#8CC4E0', '#4A90B8', '#1F4E78'],
        N=256
    )

    fig = plt.figure(figsize=(12.2, 5.4), facecolor='#FFFFFF')
    # 显式使用 GridSpec 留足安全间距
    outer = gridspec.GridSpec(
        1, 3, width_ratios=[2.25, 2.55, 0.14],
        wspace=0.18, left=0.045, right=0.935, top=0.88, bottom=0.07
    )

    # 左侧：2组 × (主对比行 + 误差行)
    left_gs = gridspec.GridSpecFromSubplotSpec(
        4, 5, subplot_spec=outer[0],
        height_ratios=[1.0, 0.78, 1.0, 0.78],
        hspace=0.26, wspace=0.08
    )

    # 中区：放大候选科学场大图面板
    mid_gs = gridspec.GridSpecFromSubplotSpec(
        1, 3, subplot_spec=outer[1], wspace=0.10
    )

    # 右区：误差色标
    cbar_gs = gridspec.GridSpecFromSubplotSpec(
        1, 1, subplot_spec=outer[2]
    )

    col_names = ['输入', '本文方法', '方法A', '方法B', '真值']
    col_methods = ['input', 'ours', 'method_a', 'method_b', 'gt']

    # 典型指标数值（PSNR / SSIM）
    metrics_table = {
        1: [(22.1, 0.322), (35.5, 0.900), (24.7, 0.714), (25.0, 0.563), None],
        2: [(22.2, 0.407), (35.3, 0.919), (24.2, 0.726), (25.6, 0.628), None]
    }

    row_titles = ['样本 1', '样本 2']

    # 放大 ROI 框坐标 (x0, y0, w, h) 在归一化坐标中
    roi_boxes = {
        1: (0.50, 0.50, 0.38, 0.38),
        2: (0.16, 0.34, 0.42, 0.42)
    }

    # 绘制 2 组对比 + 误差行
    for r_idx, case_id in enumerate([1, 2]):
        gt = make_ground_truth(case_id=case_id, N=180)
        main_row = r_idx * 2
        err_row = main_row + 1

        # 左侧组名标注
        ax_tag = fig.add_subplot(left_gs[main_row, 0])
        ax_tag.axis('off')
        ax_tag.text(
            -0.18, 0.55, row_titles[r_idx],
            transform=ax_tag.transAxes, fontsize=8.5, fontweight='bold',
            va='center', ha='center', rotation=90, color='#222222'
        )

        ax_err_tag = fig.add_subplot(left_gs[err_row, 0])
        ax_err_tag.axis('off')
        ax_err_tag.text(
            -0.18, 0.50, '误差',
            transform=ax_err_tag.transAxes, fontsize=8.0,
            va='center', ha='center', rotation=90, color='#333333'
        )

        gt_field = gt
        for c_idx, (cname, cmeth) in enumerate(zip(col_names, col_methods)):
            ax = fig.add_subplot(left_gs[main_row, c_idx])
            field = gt_field if cmeth == 'gt' else degrade_field(gt_field, cmeth, case_id)

            ax.imshow(field, cmap=cmap_img, origin='lower', vmin=0.0, vmax=1.0, aspect='equal')

            # 绘制红色局部放大 ROI 框
            rx, ry, rw, rh = roi_boxes[case_id]
            rect = Rectangle(
                (rx, ry), rw, rh, linewidth=1.15, edgecolor='#D92B2B',
                facecolor='none', zorder=5
            )
            ax.add_patch(rect)

            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_linewidth(0.65)
                spine.set_edgecolor('#666666')

            # 顶部列名与底部 PSNR / SSIM 指标
            if r_idx == 0:
                ax.set_title(cname, fontsize=9.0, pad=12, color='#111111', fontweight='bold')
                if metrics_table[case_id][c_idx] is not None:
                    psnr, ssim = metrics_table[case_id][c_idx]
                    ax.text(
                        0.5, 1.03, f'{psnr:.1f} / {ssim:.3f}',
                        transform=ax.transAxes, fontsize=7.8,
                        ha='center', va='bottom', color='#1A202C',
                        fontweight='bold' if c_idx == 1 else 'normal'
                    )
            else:
                if metrics_table[case_id][c_idx] is not None:
                    psnr, ssim = metrics_table[case_id][c_idx]
                    ax.text(
                        0.5, -0.08, f'{psnr:.1f} / {ssim:.3f}',
                        transform=ax.transAxes, fontsize=7.6,
                        ha='center', va='top', color='#1A202C',
                        fontweight='bold' if c_idx == 1 else 'normal'
                    )

            # 下排：局部放大视图 + 误差热图
            ax_err = fig.add_subplot(left_gs[err_row, c_idx])
            if cmeth == 'gt':
                # 真值局部放大
                iy0 = int(ry * field.shape[0])
                iy1 = int((ry + rh) * field.shape[0])
                ix0 = int(rx * field.shape[1])
                ix1 = int((rx + rw) * field.shape[1])
                crop = field[iy0:iy1, ix0:ix1]
                ax_err.imshow(crop, cmap=cmap_img, origin='lower', vmin=0.0, vmax=1.0, aspect='equal')
            else:
                # 均匀噪声纹理背景 + 放大区域误差场
                N_crop = 42
                err_map = np.zeros((N_crop, N_crop), dtype=float)
                if cmeth == 'input':
                    # 粗纹理强误差
                    noise = np.random.RandomState(101 + case_id).normal(0.12, 0.075, (N_crop, N_crop))
                    yy, xx = np.mgrid[0:N_crop, 0:N_crop]
                    circ = ((xx - 26) ** 2 + (yy - 20) ** 2 < 13 ** 2).astype(float)
                    err_map = np.clip(np.abs(noise) + 0.08 * circ, 0.0, 0.32)
                    err_map = gaussian_filter(err_map, sigma=1.1)
                elif cmeth == 'ours':
                    # 极低误差
                    noise = np.random.RandomState(202 + case_id).normal(0.012, 0.015, (N_crop, N_crop))
                    yy, xx = np.mgrid[0:N_crop, 0:N_crop]
                    circ = ((xx - 26) ** 2 + (yy - 20) ** 2 < 12 ** 2).astype(float)
                    err_map = np.clip(np.abs(noise) + 0.006 * circ, 0.0, 0.32)
                    err_map = gaussian_filter(err_map, sigma=1.2)
                elif cmeth == 'method_a':
                    # 局部块状与边缘误差
                    yy, xx = np.mgrid[0:N_crop, 0:N_crop]
                    ring = np.exp(-((np.sqrt((xx - 22) ** 2 + (yy - 22) ** 2) - 11.5) ** 2) / 5.0)
                    noise = np.random.RandomState(303 + case_id).normal(0.03, 0.03, (N_crop, N_crop))
                    err_map = np.clip(0.09 * ring + np.abs(noise), 0.0, 0.32)
                    err_map = gaussian_filter(err_map, sigma=1.0)
                else:
                    # 方法B：高频散斑误差
                    noise = np.random.RandomState(404 + case_id).normal(0.09, 0.065, (N_crop, N_crop))
                    yy, xx = np.mgrid[0:N_crop, 0:N_crop]
                    ring = np.exp(-((np.sqrt((xx - 24) ** 2 + (yy - 21) ** 2) - 10.5) ** 2) / 6.0)
                    err_map = np.clip(np.abs(noise) + 0.045 * ring, 0.0, 0.32)
                    err_map = gaussian_filter(err_map, sigma=0.9)

                ax_err.imshow(err_map, cmap=cmap_err, origin='lower', vmin=0.0, vmax=0.32, aspect='equal')

            ax_err.set_xticks([])
            ax_err.set_yticks([])
            for spine in ax_err.spines.values():
                spine.set_linewidth(0.55)
                spine.set_edgecolor('#888888')

    # ----------------- 中间区域：三幅代表性重构场放大面板 -----------------
    sample_titles = ['Sample 1', 'Sample 2', 'Sample 3']
    for idx in range(3):
        ax_m = fig.add_subplot(mid_gs[0, idx])
        lin = np.linspace(-1.0, 1.0, 180)
        X, Y = np.meshgrid(lin, lin)

        if idx == 0:
            # Sample 1：复现多纹理组合场（棋盘+斜条纹+圆盘+暗块+水平短杆）
            field = 0.32 + 0.03 * Y - 0.02 * X
            # 左上橙棋盘格
            mask_tl = soft_rect(X, Y, -0.90, -0.10, 0.10, 0.90, edge=0.025)
            chk = 0.5 + 0.5 * np.tanh(6.0 * np.sin(18.0 * X) * np.sin(18.0 * Y))
            val_tl = 0.52 + 0.36 * chk
            field = field * (1 - 0.90 * mask_tl) + val_tl * (0.90 * mask_tl)
            # 右上橙色斜条纹
            mask_tr = soft_rect(X, Y, 0.10, 0.90, 0.10, 0.90, edge=0.025)
            stp = 0.5 + 0.5 * np.sin(14.0 * (X + 0.9 * Y))
            val_tr = 0.38 + 0.56 * stp
            field = field * (1 - 0.90 * mask_tr) + val_tr * (0.90 * mask_tr)
            # 左下深蓝方块
            mask_bl = soft_rect(X, Y, -0.82, -0.28, -0.78, -0.22, edge=0.02)
            field = field * (1 - 0.92 * mask_bl) + 0.08 * (0.92 * mask_bl)
            # 右下高负荷红色圆盘
            r_d = np.sqrt((X - 0.32) ** 2 + (Y + 0.32) ** 2)
            m_d = 1.0 / (1.0 + np.exp((r_d - 0.40) / 0.025))
            d_val = 0.78 + 0.04 * np.sin(9.0 * X) * np.cos(9.0 * Y)
            field = field * (1 - m_d) + d_val * m_d
            # 短杆
            m_bar = soft_rect(X, Y, -0.42, -0.02, 0.08, 0.18, edge=0.015)
            field = field * (1 - 0.8 * m_bar) + 0.88 * (0.8 * m_bar)
            field = gaussian_filter(field, sigma=1.4)

        elif idx == 1:
            # Sample 2：浅蓝背景 + 中心偏下高负荷红色圆盘
            field = 0.30 + 0.02 * Y - 0.02 * X
            r_d = np.sqrt((X + 0.02) ** 2 + (Y + 0.08) ** 2)
            m_d = 1.0 / (1.0 + np.exp((r_d - 0.40) / 0.018))
            d_val = 0.84
            field = field * (1 - m_d) + d_val * m_d
            field = gaussian_filter(field, sigma=1.8)

        else:
            # Sample 3：浅蓝背景 + 中心对称红色圆盘
            field = 0.32 + 0.015 * Y - 0.015 * X
            r_d = np.sqrt((X - 0.00) ** 2 + (Y + 0.05) ** 2)
            m_d = 1.0 / (1.0 + np.exp((r_d - 0.40) / 0.018))
            d_val = 0.85
            field = field * (1 - m_d) + d_val * m_d
            field = gaussian_filter(field, sigma=1.8)

        field = np.clip(field, 0.0, 1.0)
        ax_m.imshow(field, cmap=cmap_img, origin='lower', extent=[-1, 1, -1, 1], vmin=0.0, vmax=1.0)

        ax_m.set_title(sample_titles[idx], fontsize=9.5, pad=8, color='#111111', fontweight='bold')
        ax_m.set_xticks([-1, 0, 1])
        ax_m.set_yticks([-1, 0, 1])
        ax_m.tick_params(labelsize=7.5, length=2.5, pad=2)
        for spine in ax_m.spines.values():
            spine.set_linewidth(0.65)
            spine.set_edgecolor('#555555')

    # ----------------- 右侧：误差热图色标 -----------------
    ax_cbar = fig.add_subplot(cbar_gs[0, 0])
    ax_cbar.set_facecolor('#FFFFFF')
    sm = plt.cm.ScalarMappable(cmap=cmap_err, norm=plt.Normalize(vmin=0.0, vmax=0.32))
    sm.set_array([])
    cbar = fig.colorbar(sm, cax=ax_cbar)
    cbar.ax.tick_params(labelsize=7.5, length=2.5, pad=2)
    cbar.set_ticks([0.0, 0.1, 0.2, 0.3])
    cbar.set_label('绝对误差 |预测 - 真值|', fontsize=8.2, labelpad=8, color='#222222')
    cbar.outline.set_linewidth(0.6)
    cbar.outline.set_edgecolor('#666666')

    return fig


if __name__ == '__main__':
    fig = plot_figure()
    fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.show()