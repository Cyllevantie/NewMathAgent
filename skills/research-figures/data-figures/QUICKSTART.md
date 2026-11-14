# 数据图快速开始

数据图模块把四套方法收进同一个入口：

- **数据图型库（data-recipe-library）**：11 个模板全部有通用实现（云雨、ROC+CI、Taylor、相关矩阵、预测边缘、3D 调参曲面、SHAP、半边小提琴、环形热图、组成组合、和弦）；数据不适配时按 fallback 降级；
- **比较与拼版（comparison-and-composition）**：分组柱、消融、组成分解、宽画布、黑边柱、hatch、legend panel、拼版；
- **投稿契约与质控（publication-contract）**：Figure contract、hero+evidence、多面板证据架构、渲染 QA、source data；
- **场图与 3D 内核（field-and-3d-core）**：场图/等高线/3D 曲面/语义色阶/导出登记/目检签名。

## 快速开始

```powershell
python skills/research-figures/data-figures/scripts/resolve_context.py --write
python skills/research-figures/data-figures/scripts/figure_lock.py verify --root .
python skills/research-figures/data-figures/scripts/audit_studio.py --root .
```

④ 交数据层（不画布）：

```python
import sys
sys.path.insert(0, "skills/research-figures/data-figures/scripts")
import studio

ctx = studio.context(".")
studio.save_claims(".", [{
    "claim_id": "Q3.1",
    "statement": "目标量由表面推进到中心。",
    "claim_type": "threshold_event", "evidence_shape": "series",
    "section": "Q3", "importance": "primary",
    "evidence_refs": [{"bundle": "q3_field", "structure": "grid",
                       "fields": {"x": "r", "y": "t", "z": "value"}}],
    "falsifier": "若设定时间窗内前沿没有推进到中心，则 claim 不成立。",
}])
studio.save_data(
    ".", "q3_field", {"r": r, "t": t, "value": value},
    claims=["Q3.1"],
    sources=["results/q3.json", "code/q3.py"],
    structures=[{"kind": "grid", "x": "r", "y": "t", "value": "value"}],
    statistics={"interval": {"kind": "none", "method": "不适用"},
                "test": {"kind": "none", "p_values": False},
                "unit": "确定性模拟", "paired": False},
    field_roles={"r": ["x", "spatial"], "t": ["y", "time"], "value": ["value"]},
    units={"r": "cm", "t": "h", "value": "单位"},
)
```

⑦ 渲染（唯一写者）：

```python
from director.render_panels import render_bound
specs = json.load(open("figures/spec/q3_field.json"))
with studio.style(ctx, width_mm=160) as settings:
    fig = studio.canvas(ctx, width_mm=160, height_mm=110)
    render_bound(fig, specs["panels"], root=".")
    studio.save_figure(fig, ".", "q3_field", ctx, settings,
                       sources=studio.lock_sources(".", "q3_field"),
                       script="figures/make_figures.py",
                       claim="目标量由表面推进到中心。", caption="...",
                       source_data={"a": (("t", "x", "value"), rows)},
                       meta={"intervals": "无统计区间", "exclusions": "无"})
```

声明式 spec 可直接用 `scripts/render_specs.py`；它逐图验锁，一张失败只跳过该图。
特殊拼版在 spec 里写 `render.mode="custom"`。

## 文件

- `README.md`：入口与阶段边界；
- `references/catalog.md`：42+ 图型的数据契约；
- `references/composition.md`：hero+evidence / 面板角色；
- `references/style.md`：配色、字体、字号、3D、导出；
- `references/language.md`：模板语言解析；
- `references/qa.md` / `statistics.md` / `source-data.md`：门禁；
- `references/ecosystem.md`：外部参考与授权原则；
- `references/module-map.md`：数据图型库 / 比较与拼版 / 投稿契约的逐项落点与实现状态；
- `references/decoupling.md`：④/⑦ 解耦契约、figure lock、权限与回退路由；
- `assets/style.tokens.json`：分类色/字体/字号/画布/3D 边线的唯一来源；连续量色阶仍走 `config/visualization.json` 的 `quantity_cmap`；
- `scripts/figure_lock.py`：bundle/manifest 语义/source/claim 的锁，`build` / `verify`；
- `scripts/render_specs.py`：⑦ 的默认声明式渲染器（可复制成 `figures/make_figures.py`）；
- `scripts/smoke_recipes.py`：对 6 个通用模板（SHAP 组合、ROC+CI、半边小提琴相关矩阵、环形热图、组成+云雨+箱线、和弦）做形状/API 冒烟渲染（合成数据，不写生产图）。
- `scripts/studio.py`：已实现 `save_data`、`save_claims`、`save_figure`、`render_spec`。半栏图先
  `with studio.style(ctx, width_mm=80)`，再用 `studio.canvas(ctx, width_mm=80)`；两处宽度要一致。
- `scripts/derive_views.py`：纯变换派生视图（slice/group/aggregate/difference/ratio/
  threshold_crossing/resample/melt_pivot/normalize/cumulative）。
- `director/build_specs.py`：⑦ 从 `CLAIMS.json` + `figure_map.json` 生成 spec
  （figure_map 是 spec 的唯一归属）。

## 边界

- 数据/claim/bundle/manifest/lock 归 ④；所有数据图的视觉编码、spec、渲染与图面/构图归 ⑦；
  ⑧ 只判不改。
- ⑦ 可以改 `figure_map` 的 atlas/field_map 与 `figures/spec` 的 options/layout/caption，
  不能改 manifest 的 claims/structures/fields/statistics、`CLAIMS.json`、bundle、lock。
- 不新增阶段，不改 17 阶段编号。
- 非数据图（draw.io 路线图/流程图）继续走 `skills/research-figures/diagrams`。
- 外部模板的模拟数据必须替换；没有真实区间/标签就不画 CI/ROC。
