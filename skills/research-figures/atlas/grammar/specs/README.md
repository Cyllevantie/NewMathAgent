# 生成 spec

`tools/compose_figure.py` 读一个 JSON，生成一图一文件夹。

## 字段

| 字段 | 必填 | 含义 |
|---|---|---|
| `index` / `name` / `id` / `folder` | 是 | 新图的索引、名字、id、文件夹名 |
| `blueprint` | 是 | `grammar/blueprints/` 里的 id |
| `view` | 是 | 蓝图里的 view id |
| `params` | 否 | 覆盖 `STYLE["demo"]` 的几何参数 |
| `labels` | 否 | 覆盖 `STYLE["demo"]` 的 `label_*` 文字 |
| `reference` | 否 | 指定参考图文件夹或索引；默认取 blueprint view 的第一个例子 |
| `description` / `when` / `avoid` | 否 | 写进 manifest |
| `style_pack` / `drawing_mode` / `primitives` | 否 | 覆盖 blueprint 的标签 |

## 拼接 plan（stitch）

`check_composition.py --plan` 读一个 stitch plan，检查面板数、槽位、heavy 数量、
最小尺寸、留白、比例偏差和共享变量方向。字段：

| 字段 | 必填 | 含义 |
|---|---|---|
| `mode` | 是 | 固定 `stitch` |
| `intent` | 是 | `views` / `compare` / `showcase` / `mixed` |
| `layout` | 是 | `grammar/layouts.json` 的 id，或 `custom` |
| `panels` | 是 | 2–4 个面板；按顺序对应槽位，也可写 `slot` 显式指定 |
| `panels[].ref` | 是 | D 索引、图型 id 或名字 |
| `panels[].fit` | 否 | `contain`（默认）/ `redraw` / `stretch` |
| `panels[].shared_var` | 否 | views 的共享变量名 |
| `panels[].axis` | 否 | `{"x":"A","y":"B"}`；用来检查共享变量方向 |
| `shared_scale` | compare 必填 | `true` 表示同类面板统一量程 |
| `shared_legend` | compare 必填 | `true` 表示共享图例/色标 |

示例：

```json
{
  "mode": "stitch",
  "intent": "views",
  "layout": "S2_h",
  "panels": [
    {"ref": "D22", "slot": "left", "label": "AB",
     "shared_var": "B", "axis": {"x": "A", "y": "B"}, "fit": "contain"},
    {"ref": "D28", "slot": "right", "label": "BC",
     "shared_var": "B", "axis": {"x": "C", "y": "B"}, "fit": "contain"}
  ]
}
```

现成示例：[`example_stitch_views.json`](example_stitch_views.json)、
[`example_stitch_compare.json`](example_stitch_compare.json)、
[`example_stitch_3up.json`](example_stitch_3up.json)、
[`example_stitch_3up_band.json`](example_stitch_3up_band.json)、
[`example_stitch_4up.json`](example_stitch_4up.json)。

## 命令

```bash
python tools/compose_figure.py --list-blueprints
python tools/compose_figure.py --spec grammar/specs/example_cylinder.json \
  --out-dir C:/tmp/compose_demo
python grammar/checks/check_composition.py --plan grammar/specs/example_stitch_views.json
```

输出：`figure.py` / `manifest.json` / `README.md` / `example.png`。

生成后登记：

```bash
python tools/rebuild_index_md.py
python tools/build_catalog.py
python tools/build_taxonomy.py
python tools/make_index.py
```

## 边界

生成器复制最接近的参考图，并用 `STYLE["demo"].update(...)` 覆盖参数；
几何超出参考图支持的参数时，直接改参考图的 `figure.py`，不要堆 spec。
