# 质检器契约（当前版）

三句话：

1. 仓库里有 **28 条**登记在 `lib/gate/specs.py` 的检查器调用，覆盖 **10 个 step**（9 个阶段 + `tool`）；
2. 这些脚本的参数与退出码**高度异构** —— 同一个 `2` 在不同脚本里是「跳过」、是「不可用」、
   也是「结构没准备好」；
3. 所以归一化**只按登记表逐条查表**，表里没有的码一律 fail。**不可用不算通过**。

---

## 1. 为什么要有这一层

退出码本来只是「进程怎么死的」，仓库里却长期把它当「检查结果」。实测到四类混淆：

| # | 位置 | 事实 | 后果 |
|---:|---|---|---|
| 1 | `lib/publication/__main__.py:51` | `return result["status"] != "PASS"` | 自述 `UNVERIFIED` 也退 **1**，与真 FAIL 分不开 |
| 2 | `lib/delivery/__main__.py:97` | 同一写法，另加 smoke 一项 | 同上；`NOT_APPLICABLE` 也退 1 |
| 3 | `lib/problem_contract/__main__.py:32` | `return 1 if hard else 0` | 只有 hard 进退出码；缺契约时 `core.py:603` 给 `NOT_APPLICABLE` ⇒ **退 0** |
| 4 | `lib/visualization/__main__.py:37-38` | 状态取 FAIL 还是 PASS 只看 issues 空不空 | 零图零清单时 issues 为空 ⇒ **自述 PASS** |

第 3 条的**退 0** 与第 4 条的**自述 PASS** 是同一类：把「没有可查对象」读成了「可以放行」。

还有两类不是混淆，而是**结论质量**问题：

| 类 | 位置 | 事实 |
|---|---|---|
| 崩了也退 1 | `lib/result_contract/__main__.py:24` 调用 `core.py:118` | 缺 `results/validation-spec.json` 直接抛 `FileNotFoundError`；退出码 1，与「判了失败」同形 |
| `assemble` 的异常码 | `lib/paper_structure/__main__.py:73` | `return exc.code`；`StructureError` 自带的码被原样当退出码。登记的是 `check` 子命令（0/1 两态），不走这里 |

---

## 2. 登记表

完整表在 `lib/gate/specs.py`；每条自带 `name / step / argv / exit_meaning`，以及
`mutates / blocking / status_field / requires` 等字段。按 step 的分布：

```text
analysis     check_contract.py、md_formula_wrap
audit        check_receipts.py、lib.problem_contract、lib.result_contract
write        check_skeleton.py、lib.problem_contract、lib.paper_content、
             lib.paper_structure、md_formula_wrap、cjk_quotes
format       check_skeleton.py、lib.publication、cjk_quotes、pdf_fonts
verify       check_skeleton.py、lib.result_contract、lib.publication、lib.delivery、pdf_fonts
code         lib.problem_contract
drawio       lib.problem_contract
cross        lib.problem_contract
figreview    lib.visualization
tool         asset_manifest、runtime/doctor.py、lib/web/healthcheck.py、check_verdict.py
```

**参数不统一，也不去统一**：`check_skeleton.py` 收 `--root/--stage/--json`；
`lib.publication` 的 `--root` 必须写在子命令**之前**；`runtime/doctor.py` 与
`lib/web/healthcheck.py` 不收任何参数。登记表照抄各自的原生形状。

`drawio` 只登记 `lib.problem_contract`：`check_skeleton.py --stage drawio` 仍要 `paper/`，而 ⑦ 首次执行
发生在 `write` 之前，登记进去只会永远 `needs-input`。

---

## 3. 归一规则（按判定顺序）

| 顺序 | 规则 | 说明 |
|---:|---|---|
| 1 | 起不来 / 超时 | `error` —— 不是 fail，也不是 pass |
| 2 | 登记为停用 / 库模块 | `unavailable` |
| 3 | stderr 含 `Traceback (most recent call last)` | `error` —— **崩了不是判了失败** |
| 4 | 自述 `status`（`status_field`） | 按 `status_meaning` 映射；自述 PASS 但退出码非 0 ⇒ 改判 fail |
| 5 | 退出码是计数 | 非 0 ⇒ fail，理由写「exit N = 检出 N 个」 |
| 6 | `exit_meaning` 查表 | 表里写 skipped/unavailable 且输出含标记 ⇒ 提升为 `unavailable` |
| 7 | 退出码 0 | pass；但输出含 `[CHECK_UNAVAILABLE]` ⇒ `unavailable`；输出说「跳过」且该条 opt-in ⇒ skipped |
| 8 | 其余 | `nonzero_means`（默认 fail）—— **不默认 pass** |

第 5 条本仓库当前没有登记实例（`exit_code_is_count` 保留给计数型脚本；`paper_structure` 的 `assemble` 不在登记表里）。

第 4 条有一条**只能单向**的规则：自述 `UNVERIFIED` 而退出码 1，归一成 `unavailable`
（不是 fail）。这是全套规则里最重要的一条 —— 「未验证」必须与「判失败」分开，
否则下一步该修什么完全相反。

---

## 4. 三种「没做」，不许混成一种

| 语义 | 何时用 | 报告写法 |
|---|---|---|
| `not-applicable` | 本来就没有可查对象（纯建模题没有数据文件） | `NA（本来就没有：…）` |
| `needs-input` | 应该有但还没交（缺附件 / 缺清单 / 缺台账） | `NA（待补：…）` |
| `unavailable` | 检查器跑不起来（缺依赖 / 缺工具 / 脚本崩了） | `不可用（补环境后重跑：…）` |

`not-applicable` **不拦链**；`needs-input` 与 `unavailable` 都**让 pass 为假** —— 缺产物不能算通过。三者都**不许写成 PASS**。


---

## 5. pass 判定

```python
pass = total > 0 and fail == 0 and error == 0 and unavailable == 0 \
       and len(blocking_skips) == 0 and mutating_skipped == []
```

`summary["blocking_skips"]` 是 `skip_kind == "needs-input"` 的条目名列表；`not-applicable` 不计入。

两个刻意的选择：

- `total == 0` 时 **pass 为假**，理由写「本步没有登记任何检查器」—— 空闸比没有闸更坏；
- `not-applicable` 不进判定；`needs-input` **拦链**（`blocking_skips`）；被跳过的改写型检查器同样不让 pass 为真（`mutating_skipped == []`）。两者都必须连原因一起打印；`report.render_text` 会单列一段
  「没查（报 NA，不报 PASS）」。

---

## 6. 适配层修不掉的四类（登记在案，不许当「已通过」）

| 类 | 实例 | 事实 |
|---|---|---|
| 零对象自述 PASS | `lib.paper_content` | 没有 `reports/PAPER_CONTENT_PLAN.json` 时自述 `PASS`、退 0 |
| 零对象自述 PASS | `lib.visualization audit` | 没有 `figures/` 时同样自述 `PASS`、退 0 |
| 崩溃与失败同码 | `lib.result_contract validate` | 缺 spec 文件时 traceback + 退 1 |
| 参数即语义 | `check_skeleton.py` | `--stage` 四个取值各自判不同面；本表登记 write / format / verify 三条（drawio 档要 `paper/`，首次 ⑦ 还没有） |

前两条由 `requires` 输入守卫**部分**兜住：`specs.py` 给这两条登记了
`requires=("reports/PAPER_CONTENT_PLAN.json",)` 与
`requires=("figures", "reports/figure_map.json")`，对象不存在时直接报 `needs-input`，不跑脚本。
**这是输入守卫，不是结论改写** —— 对象在、脚本仍自述 PASS 时，本层照样采信
（那时它确实查过了）。

---

## 7. 实测样本（python 3.13.7，空工作区）

| 命令（登记表实际调用形状） | 退出码 | 自述 status |
|---|---:|---|
| `python -m lib.web.check_contract --root <空工作区> --json` | 2 | `FAIL` |
| `python -m lib.web.check_receipts --root <空工作区> --json` | **0** | **`PASS`** |
| `python lib/web/check_skeleton.py --root <空工作区> --stage format --json` | 2 | `FAIL` |
| `python -m lib.web.check_verdict --root <空工作区> --stage verify --json` | 2 | —（缺侧车时不输出） |
| `python -m lib.problem_contract --root <空工作区> --stage code --json` | **0** | **`NOT_APPLICABLE`** |
| `python -m lib.result_contract --root <空工作区> validate` | 1 | —（traceback） |
| `python -m lib.publication --root <空工作区> check` | 1 | `UNVERIFIED` |
| `python -m lib.paper_structure check --root <空工作区>` | 1 | `FAIL` |
| `python -m lib.paper_content --root <空工作区> check` | **0** | **`PASS`** |
| `python -m lib.delivery --root <空工作区> check` | 1 | `FAIL` |
| `python -m lib.visualization --root <空工作区> audit` | **0** | **`PASS`** |
| `python runtime/doctor.py` | 1 | — |
| `python lib/web/healthcheck.py` | 1 | —（128 项通过 + 6 项 HTTP 端点未起服务） |

表在 **python 3.13.7** 下实测，`--root` 指向一个空工作区（没有 `paper/`、`reports/`、`产物/`）。
最后两行是「本机环境」而不是「仓库有问题」：doctor 报缺失依赖，healthcheck 报 128 项通过 + 6 项起不了服务的 HTTP 端点。
`check_receipts` 在没有回执时返回 0（本来就没有台账要查）；`problem_contract` 在空工作区自述 `NOT_APPLICABLE`、退 0。

同一批命令走适配层之后（`python -m lib.gate run --step verify --include-mutating`）：

```text
闸 verify：5 条（pass 0 / fail 0 / skipped 5 / unavailable 0 / error 0）
  ○ check_skeleton.py [needs-input] 对象不存在：paper
  ○ lib.result_contract [needs-input] 对象不存在：results/validation-spec.json
  ○ lib.publication [needs-input] 对象不存在：paper
  ○ lib.delivery [needs-input] 对象不存在：reports/SUBMISSION_MANIFEST.json、产物
  ○ pdf_fonts [needs-input] 退出码 2 登记为跳过：跳过：没有可查的 PDF（扫描面 paper/ paper_appendix/ 产物/）
  没查（报 NA，不报 PASS）：
    ○ check_skeleton.py（needs-input）：对象不存在：paper
    ○ lib.result_contract（needs-input）：对象不存在：results/validation-spec.json
    ○ lib.publication（needs-input）：对象不存在：paper
    ○ lib.delivery（needs-input）：对象不存在：reports/SUBMISSION_MANIFEST.json、产物
    ○ pdf_fonts（needs-input）：退出码 2 登记为跳过：跳过：没有可查的 PDF（扫描面 paper/ paper_appendix/ 产物/）
  要处理：check_skeleton.py、lib.result_contract、lib.publication、lib.delivery、pdf_fonts
  判定：不通过（含不可用/失败/缺输入/空闸）
```

三处关键差异：**崩了**与**判了失败**在 raw 表里已能分开（`result_contract` 的 traceback 退 1；
归一器把它记 error，不记 fail）、**未验证**与**失败**分开了（UNVERIFIED → unavailable）、
**缺输入**没有伪装成 pass —— `needs-input` 现在会拦链（上例 5 条全拦）。

---

## 8. 怎么加一条

1. 先在 `lib/gate/specs.py` 登记 `name / step / argv`；
2. 抄该脚本 **docstring 里的退出码** 进 `exit_meaning`；docstring 没写就读源码的 `return`；
3. 有 `status` 字段就填 `status_field` + `status_meaning`（比读退出码准）；
4. 会写工作区就标 `mutates=True`（默认不跑，要跑加 `--include-mutating`）；
5. 需要某个输入才成立就填 `requires`；
6. 跑 `python -m lib.gate verify` —— 它查「脚本/模块在不在、退出码表有没有未知状态」；
7. 跑 `python -m unittest regression.test_gate_contract regression.test_gate_checks -v`。

**不要**为了让某一步变绿去改 `exit_meaning`，也**不要**把 `unavailable` 映射成 `pass`。

---

## 9. 复跑

```bash
python -m lib.gate list
python -m lib.gate verify
python -m lib.gate run --step verify --include-mutating   # verify 含写回执的 validate
python -m lib.gate run --json
python -m lib.gate one pdf_fonts
python -m unittest regression.test_gate_contract regression.test_gate_checks -v
```

---

## 10. 与既有自检工具的分工

| 工具 | 管什么 | 不管什么 |
|---|---|---|
| `lib/web/check_verdict.py` | 一份裁决侧车会不会被打回 | 裁决内容好不好；是否过期 |
| `lib/web/check_skeleton.py` | 正文骨架/表格/符号/措辞 | 图件是否嵌入字体 |
| `lib/gate`（specs/classify/runner/report） | **跨检查器的退出码归一与汇总** | `lib/gate/checks/` 的判据实现（新增判据见 §11） |
| `regression/` | 判据本身对不对 | 这次交付是否合格 |

一句话：`lib/gate` 的**契约层**不新增判据，它只回答「这一批检查器各自说了什么，合起来算不算通过」；新增判据在 `lib/gate/checks/`，取舍见 §11。

---

## 11. 移植取舍：看了什么、搬了什么、为什么不搬

这一层不是凭空设计的，是对着另一个同源的 Node 插件项目（48 个唯一质检脚本 / 49 条清单）
逐项比对之后**只搬缺的那部分**。判断标准两条：**判据是否真的缺**、**搬进来会不会造成第二个真相源**。

| 对方资产 | 本仓库的对应物 | 处置 |
|---|---|---|
| 48 个唯一质检脚本、49 条清单（表格/摘要/强调/符号/假设/措辞/图注/引用…） | `lib/web/check_skeleton.py` 的 20 组 `_CONTENT_CHECK_FUNCS` 已覆盖同名判据 | **不搬** —— 搬进来就是第二套实现 |
| 裸 LaTeX 检查（散文里缺 `$` 包围） | 无 | **搬**（`lib/gate/checks/md_formula_wrap.py`） |
| 中文直引号规范化 | 无 | **搬**（`lib/gate/checks/cjk_quotes.py`） |
| PDF 字体嵌入检查 | 无（`lib/visualization` 只查图内字号与压盖） | **搬**（`lib/gate/checks/pdf_fonts.py`，改用 PyMuPDF，不依赖 pdffonts） |
| 资产 `MANIFEST.sha256`（字节级哨兵） | 只有 `test_atlas_repo_assets.py` 的「在不在」 | **搬**（`lib/gate/checks/asset_manifest.py` + atlas 清单） |
| `lib/gates.js`：逐脚本退出码表 + 五态归一 + 串行跑 | 无 | **搬架构**（`lib/gate/` 的 specs / classify / runner / report 四个模块 + CLI） |
| `figure_text_budget.py`（图内文字预算） | `lib/visualization/quality.py` 的 `texts_overlap` / `legend_*_overlap` | 不搬（实现不同、口径重叠） |
| `simulated_review.py`（模拟评审） | `skills/12Rubric-final/` 自己的判词体系 | 不搬（会与既有判词冲突） |
| 16 个模板目录 | `skills/9Paper-writing/templates/` 的 3 个模板工程（`zh/cumcm-latex`、`en/apmcm-latex`、`en/mcm-latex`，含 `roles.json` / `structure.default.json`） | 不搬 —— 只拷 `.cls` 与 `sections/` 会让模板工程缺少元数据，反而多出一堆不可编译目录 |
| `assets/rules/` 的 14 份判据 | `skills/_references/math_modeling_norms.md` + `docs/CONTENT_QUALITY.md` + `docs/PAPER_ROLES.md` | 不搬（同一条纪律写两处必然漂移） |
| `doctor` 的「缺失 → 损失能力 → 严重度」叙述 | `runtime/doctor.py` 只给机器判据，SKILL 的表格原来只写「用途」 | **搬叙述**（`skills/doctor/SKILL.md` 两张表改写成损失 + 严重度） |
| 三态「没做」语义与 NA 口径 | 只有 `UNVERIFIED / NOT_APPLICABLE`，没有 `needs-input` 与 `unavailable` | **搬**（`classify.py` + `skills/_references/gate_reporting.md`） |

一句话：**搬的是「判据层缺的那几条」与「怎么读检查器结论」这套工程约定**；
对方的判据实现与模板资产，本仓库大多已有更贴自己布局的版本。
