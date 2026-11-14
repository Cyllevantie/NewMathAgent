# 生成的颜色家族

这里放 `tools/generate_color_family.py` 生成的家族；文件名形如
`C11_<slug>.json`，带 `provenance`。

- 不要手写或手改这里的 JSON；生成器会做对比度/ΔE/灰度检查。
- 生成失败不会落盘；只有 `check_color_families.py` 通过才会写入。
- 生成的家族和 C1–C10 一样是**参考菜单**，不是自动轮换源；论文级仍由
  `paper_color_plan` 决定用哪几个（默认 1–2 个，超出预算写 `exception_reason`）。
- 交付 `figure.py` 不 import 本目录；颜色在生成期物化成字面值。
