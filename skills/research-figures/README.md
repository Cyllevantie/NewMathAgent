# figure-director

论文图导演 + 142 张原子图库。主图走 claim 链：`reports/CLAIMS.json` →
`reports/figure_map.json` → `director/build_specs.py` 生成 `figures/spec` →
`figures/make_figures.py` 用 `director/render_panels.py::render_bound` 渲染（默认 160×100 mm，
保存前 `director/page.py::assert_fit`）。

| 模块 | 内容 | 入口 |
|---|---|---|
| `atlas` | 142 张原子图、panel 入口、panel context/layout、颜色家族 | `atlas/SKILL.md` |
| `director` | claim → figure map → panel plan → 组合图 | `director/README.md` |
| `data-figures` | bundle/spec/lock、source data、图计划与数据门禁 | `data-figures/README.md` |
| `diagrams` | draw.io 示意图、手写 XML、复刻、校验/导出 | `diagrams/README.md` |

常用入口：

```bash
python skills/research-figures/data-figures/scripts/resolve_context.py --write
python skills/research-figures/data-figures/scripts/figure_lock.py verify --root .
python skills/research-figures/director/build_specs.py --claims reports/CLAIMS.json --map reports/figure_map.json --out figures/spec
python skills/research-figures/director/gate.py .
python skills/research-figures/diagrams/scripts/check_layout.py figures/fig_roadmap.drawio --flow
```

`atlas` 的 141 模板全部有 `draw(ax|fig, data)`；`director` 负责把它们按 claim 组合成图。
