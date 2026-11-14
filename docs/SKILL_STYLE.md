# Skill 文档与代码注释写法

本文件约束 `skills/**/SKILL.md`、`skills/_references/*.md` 的说明文字，以及代码注释的写法。参考 MathModelAgent 的写法：**一段只做一件事，先规则后理由，不写变更记录**。参考的是叙述方式，不是它的阶段划分或判据深度。

## 六条规则

1. **现在时、命令式**：写“本阶段做 X”，不写“以前是 Y、这次改成 X”。
2. **标题只写功能**：`## 收尾自修（仅限文字/格式白名单）`，不写日期、`新增`、`已拆分`、`从 ⑩ 前移`。
3. **理由最多一句**：规则之后只留“否则会……”。事故经过、用户原话、耗时统计放 `docs/` 或阶段报告。
4. **公共纪律只写一处**：阶段 SKILL 只写“引用 `_references/stage_discipline.md` + 本阶段适用哪几条”，不复制正文。可以留一行 `_tmp/ tmp/` 的定位提示（本轮探针在哪、下轮先复用），但不要把 1.1 的完整正文再抄一遍。
5. **概念用当前名字**：不写“旧口径/旧版/曾经”；需要对比时写“当前口径是 X”。
6. **契约不动**：代码块、命令、路径、阈值、JSON 字段、阶段编号、哨兵字符串一律不改；只改自然语言。

## 推荐骨架

```text
# 标题
一两句职责。

## 阶段边界
## 输入与产出
## 工作流程
## 判据与自检
## 交回与失败处理
## 参考
```

阶段特有章节（如“动态三维模型”“计算架构决策”）可以插在“工作流程”之前或之后；但“阶段边界”在前，“交回”在后。

## 写法对照

```text
❌ 20xx-xx 新增：这里以前出过事故，用户要求……
✅ 重画只清屏，不改画布尺寸；否则 120% 缩放下列图会被重复放大。
```

```text
❌ （20xx-xx 实测：5 个 verify agent 空转 80 分钟）
✅ 交卷前必须确认后台任务已结束；否则进程不会退出，裁决也不会再变。
```

```text
❌ 全阶段复制 9 行探针复用说明
✅ 通用纪律见 `_references/stage_discipline.md`。本阶段适用：一（含 1.1 探针复用）。
```

## 代码注释

代码注释用同一套风格，细则见 `skills/4Coding-and-computation/SKILL.md` 的「代码风格」：

- 文件头只写 1–2 行模块用途；函数/类 docstring 1–3 行，说明输入输出与口径。
- 行内只写 why / 单位 / 口径 / 坑，不复述代码；不写装饰横幅。
- 不写日期、事故经过、用户原话、旧版本对比；要留理由就写一句“否则会……”。

```bash
python skills/4Coding-and-computation/scripts/check_comment_style.py --root . --strict --include-skills
```

## 自检

```bash
python -m unittest discover -s regression -p "test_skill_style.py" -v
```

检查器硬拦四类：标题日期/变更词、事故叙述词、复制粘贴的统计段、未闭合的代码围栏；description 超过 260 字只警告、不硬失败，避免为了过检删触发词。扫描面是 `skills/**/SKILL.md` 与 `skills/_references/*.md`；各 skill 自己的 `references/` 不在这份检查里。它不替代人读。改动 Skill 后还要跑 `python lib/web/healthcheck.py` 与 `test_doc_drift.py`。
