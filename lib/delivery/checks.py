"""产物的合规判据。

核心一条：**产物根目录下只允许提交项 + `其余文件/`** —— 不靠自觉，用白名单钉住，
多出任何一个东西都报错并指出它该去哪。CUMCM / APMCM 的分组形状还允许
`支撑材料/` 与 `原始数据/` 两个目录，提交项按来源落在其中
（见 `core.submission_destination()`）；MCM/ICM 只留一个 PDF。

本模块的判据**不在任何阶段的 instructions 指纹里**（设计取舍，见 `lib/web/server.py`
`_LIB_INSTRUCTION_USERS` 段的注释）：交付件在链尾 `final=True` 的打包里总会用当前代码
重跑 `check()`，所以**交付层**不受「旧回执」影响；受影响的只有 ⑮ 门禁早查的结论 ——
改这里的判据后，显式「从 ⑫ 重跑」一次即可（⑮ 的终件组同轮会重查）。
"""
import hashlib
import json
import re
from pathlib import Path

from .core import (DEMO_HTML, GROUPED_DIRS, OTHER_DIR, OTHER_SUBDIRS, RAW_DIR,
                   SUPPORT_DIR, load_manifest, walk_files)

# 会去**加载资源**的标签。`<a href>` 不算 —— 那是跳转，不加载，离线也不影响渲染。
# 值允许三种写法：双引号 / 单引号 / **无引号**（`src=app.js` 是合法 HTML，必须一起认）。
# `(?<![-\w])` 防 `data-src=` 这类前缀撞上 `src`。
_RESOURCE_REF = re.compile(
    r"""<(script|link|img|iframe|source|embed|object)\b[^>]*?(?<![-\w])(?:src|href)\s*=\s*"""
    r"""(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))""",
    re.I)
# CSS 里的 `url(...)` 同样会加载本地文件（`style="background:url(app.png)"` / `<style>` 块）——
# 只查标签属性会漏掉样式里引的图，那会一路绿到交付、打开才白屏。
_CSS_URL = re.compile(r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^)"']*?))\s*\)""", re.I)
# HTML 注释里的内容**不会加载**：先剥掉再判，否则注释掉的外链会假报，
# 而注释里的 `<script>引擎原文</script>` 又会被三维判据误当成"真的内联了"。
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
_SCRIPT_BLOCK = re.compile(r"<script\b[^>]*>(.*?)</script\s*>", re.I | re.S)
_ABS_URL = re.compile(r"^[a-z][a-z0-9+.-]*://", re.I)


def _without_html_comments(html):
    return _HTML_COMMENT.sub("", html)


def _resource_refs(html):
    """(标签/位置, 引用的 URL)：标签属性（含无引号）与 CSS `url(...)` 两处都收。"""
    html = _without_html_comments(html)
    for tag, dq, sq, bare in _RESOURCE_REF.findall(html):
        yield f"<{tag.lower()}>", (dq or sq or bare).strip()
    for dq, sq, bare in _CSS_URL.findall(html):
        yield "CSS url()", (dq or sq or bare).strip()


def demo_html_issues(root, html_path=None):
    """`demo/demo.html` 必须**自包含**：双击即用、离线可用。

    为什么是机器判据而不是散文：这条规矩一旦破，产物里的 `demo.html` 打开就是**白屏**，
    而打包本身、清单对账、页数检查**全都不会报错** —— 一路绿到交付，打开才发现。
    「多文件开发 + 打包时合并」的写法还会额外漏掉 `vendor/` 里的库，所以从源头就要求单文件。

    判据：文件里不得出现指向**本地文件**的资源引用；也不得引 `http(s)://` 资源
    （离线环境加载不到，且比赛现场可能没网）。`data:` 内联与 `#` 锚点放行。

    `html_path` 给定时直接读它 —— 交付层的 `check` 传**提交包**里的 `demo.html`：
    工作区那份是好的、打包进去的是陈旧/残缺的提交件时，只查工作区会放行。
    """
    root = Path(root).resolve()
    path = Path(html_path) if html_path is not None else root / "demo/demo.html"
    if not path.is_file():
        return []                                   # 没有 demo 的题不判（有的题不做 demo）
    try:
        html = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return [f"{DEMO_HTML} 读不出来：{exc}"]
    bad = []
    for label, url in _resource_refs(html):
        if not url or url.startswith("#") or url.startswith("data:"):
            continue
        if _ABS_URL.match(url):
            bad.append(f"{label} 引了联网资源 {url!r} —— 离线打不开，把库内联进去")
        else:
            bad.append(f"{label} 引了本地文件 {url!r} —— 提交件里没有它，页面会白屏")
    if bad:
        return [f"{DEMO_HTML} 不是自包含的单文件（必须双击即用、离线可用）：" + "；".join(sorted(set(bad)))]
    return []


DEMO_3D_ENGINE = "skills/16Web-demo/assets/scene3d.js"
# 引擎是**框架**（住在仓库里、和判据同一个包），按 __file__ 定位而不是按 root ——
# 否则对着一份没有 skills/ 的导出工作区跑 check 会假报"找不到引擎源文件"。
_DEMO_ENGINE_FILE = Path(__file__).resolve().parents[2] / DEMO_3D_ENGINE


def _fold_eol(text):
    """逐字比对的宽恕范围：只折叠行尾（CRLF → LF、去行尾空白），不折叠内容。

    为什么只宽恕行尾：agent 抄引擎时行尾/末尾空格会因编辑器不同而变化（那是格式），
    但改一个字符（哪怕是缩进）就不是"内联原文"了（那是内容）—— 后者必须报出来。
    """
    return "\n".join(line.rstrip()
                     for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"))


def demo_3d_issues(root, html_path=None):
    """`demo/demo.html` **如果用了三维**，必须逐字内联三维内核。

    当前口径：三维只要求物理建模类；非物理类（数据统计/优化/判定/排序）默认二维，
    不强制 3D，也不再要求「三维豁免」行。页面里出现 `Scene3D`（含注释/文字，算"想用"）
    才要求引擎；真正的内联只认 **script 块内**的整段原文：
      · 没出现 → 2D demo，放行；
      · 出现（调用或贴了引擎）→ 引擎整段原文必须在 script 块内；否则重跑 ⑯ 内联，
        不允许把引擎贴进 HTML 注释/页面文字/`<style>`。

    逐字比对的作用不变：引擎原文是接口，改引擎要改源文件、重跑 ⑯。`html_path` 给定时
    直接读它（交付层 `check` 传提交包里的 demo.html）。
    """
    root = Path(root).resolve()
    path = Path(html_path) if html_path is not None else root / "demo/demo.html"
    if not path.is_file():
        return []                                  # 没有 demo 的题不判
    try:
        html = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return [f"{DEMO_HTML} 读不出来：{exc}"]
    # 2D demo 不碰 Scene3D：放行。只看脚本块，报告/正文里提到不算。
    # 先判这一条再找引擎源文件：非物理类本来就不需要引擎，缺源文件不能误报。
    if "Scene3D" not in html:
        return []
    engine_path = _DEMO_ENGINE_FILE
    if not engine_path.is_file():
        return [f"找不到三维引擎源文件 {DEMO_3D_ENGINE} —— 这条判据拿它做逐字比对，缺了它判不了"]
    try:
        engine = _fold_eol(engine_path.read_text(encoding="utf-8", errors="replace"))
    except OSError as exc:
        return [f"三维引擎源文件读不出来：{exc}"]
    scripts = "\n".join(m.group(1) for m in _SCRIPT_BLOCK.finditer(_without_html_comments(html)))
    if engine and engine in _fold_eol(scripts):
        return []
    return [f"{DEMO_HTML} 使用了 Scene3D/三维视图，但没有在 **script 块内**逐字内联三维内核"
            f"（{DEMO_3D_ENGINE} 的整段原文，逐字、只折叠行尾）。"
            f"按 skills/16Web-demo/SKILL.md「动态三维模型」重跑 ⑯：物理建模类必须内联引擎；"
            f"非物理类如果不需要三维，就不要调用 Scene3D，直接用二维图表。"
            f"把引擎贴进 HTML 注释/页面文字/`<style>` 不算内联。"]


# 论文工程里的图是**副本**：`\paperfigure`/`\appfigure` 写的是 `figures/<stem>.pdf`
# （见 `skills/9Paper-writing/templates/_base/macros.tex`），而编译目录是 `paper/` 与
# `paper_appendix/` ⇒ LaTeX 实际读的是 `paper/figures/`、`paper_appendix/figures/`。
# 根 `figures/` 才是登记簿与 `lib.visualization.evidence.audit` 的对象；副本没同步时，
# 论文编译进去的是**旧图**，而审计只看根目录 —— 一路绿到交付。副本同步靠手工脚本，
# 没有机械保证，所以这里逐张比对。
FIGURE_COPY_DIRS = ("paper/figures", "paper_appendix/figures")
# 附录工程专有件：⑯ 的 headless 截图（`lib/web/appendix_demo_figure.py` 生成），
# 不是数据图、不进根 `figures/manifest.json` ⇒ 不在"副本同源"的比对范围里。
FIGURE_COPY_EXEMPT = {"demo_shot.pdf"}


def paper_figure_copy_issues(root):
    """`paper/figures/`、`paper_appendix/figures/` 的 PDF 必须与根 `figures/` 的同名 PDF 同源。

    判据是逐张 `sha256`：同名但字节不同 ⇒ 论文编译用的是旧图；根目录没有同名源 ⇒
    副本来源不明（改名/残留）。`demo_shot.pdf` 是附录专有件，跳过。

    为什么不能只靠 `lib.visualization.evidence.audit`：它扫的是根 `figures/`（登记簿那一层），
    而**编译真正读的是工程副本**。两者不一致时，登记、复核、审计全绿，PDF 里却是旧图。
    """
    root = Path(root).resolve()
    base = root / "figures"
    issues = []
    for rel in FIGURE_COPY_DIRS:
        d = root / rel
        if not d.is_dir():
            continue
        for p in sorted(d.iterdir()):
            if not p.is_file() or p.suffix.lower() != ".pdf":
                continue
            if p.name.casefold() in FIGURE_COPY_EXEMPT:
                continue
            src = base / p.name
            if not src.is_file():
                issues.append(f"{rel}/{p.name} 在根 figures/ 下没有同名源文件 —— "
                              f"副本来源不明（图已改名/删除？），论文编译会读到它")
                continue
            try:
                same = (hashlib.sha256(p.read_bytes()).digest()
                        == hashlib.sha256(src.read_bytes()).digest())
            except OSError as exc:
                issues.append(f"{rel}/{p.name} 读不出来：{exc}")
                continue
            if not same:
                issues.append(f"{rel}/{p.name} 与根 figures/{p.name} 的 sha256 不一致 —— "
                              f"论文编译用的是**旧图**；把根 figures/ 的这份重新同步进 "
                              f"{rel}/ 后重编译")
    return issues


def _appendix_pdf_issues(root):
    """接线：附录 PDF 的纸面/大小判据住在 `lib.publication.checks`（与主 PDF 的体检同处）。"""
    from lib.publication.checks import appendix_pdf_issues
    return appendix_pdf_issues(root)


PHYSICAL3D_QA_REPORT = "reports/FIG_GEOMETRY_3D_QA.json"


def _qa_part_problems(part, name):
    """Collect `errors`/`warnings` from one QA part, including a merged wrapper.

    `make_geometry_split.py` merges the per-figure QA outputs as
    ``{"shared": {"report": {"parts": {"pdf": {...}, "png": {...}}}}``.  A
    checker that only reads the top level sees no errors on that shape — the
    actual per-part verdict lives one level down.
    """
    problems = []
    if not isinstance(part, dict):
        return [f"{PHYSICAL3D_QA_REPORT}.parts.{name} 必须是对象"]
    if "ok" in part and part.get("ok") is not True:
        problems.append(f"物理立体图 QA [{name}] 的 ok 不是 true")
    for err in part.get("errors") or []:
        problems.append(f"物理立体图 QA [{name}] 错误：{err}")
    for warn in part.get("warnings") or []:
        problems.append(f"物理立体图 QA [{name}] 警告：{warn}")
    nested = part.get("report")
    if isinstance(nested, dict):
        if "ok" in nested and nested.get("ok") is not True:
            problems.append(f"物理立体图 QA [{name}] 的嵌套报告 ok 不是 true")
        for err in nested.get("errors") or []:
            problems.append(f"物理立体图 QA [{name}] 嵌套报告错误：{err}")
        for warn in nested.get("warnings") or []:
            problems.append(f"物理立体图 QA [{name}] 嵌套报告警告：{warn}")
        subparts = nested.get("parts")
        if isinstance(subparts, dict):
            for sub, subpart in sorted(subparts.items()):
                problems.extend(_qa_part_problems(subpart, f"{name}.{sub}"))
    return problems


def physical3d_issues(root):
    """第五类物理立体图（Route A/B）的 QA 报告必须落盘、通过，且不能早于图。

    这只消费 ⑦ 自己 SKILL 规定要写的 `reports/FIG_GEOMETRY_3D_QA.json`，不重跑
    `qa_physical3d.py`（驱动跑它需要 manifest 里没有的 width/font 参数）。判据分三层：
      ① 一旦出现 `figures/*.scene.json` 或任一 `figures/fig_geometry*.pdf`，报告必须存在；
      ② 报告 `ok` 必须为 true，且各 part（含合并报告里嵌套的 `pdf`/`png`/`scene`）
         的 `errors` 为空；
      ③ 报告不能早于 PDF（改图后没重跑 QA 的陈旧报告不算数）。
    另外把 `warnings` 也当问题：字体/宽度/压实体在 QA 脚本里只出 warning、退出码仍 0，
    若这里不读，3D 图仍可"一路绿"到交付。
    """
    root = Path(root).resolve()
    figures = root / "figures"
    geometry_pdfs = sorted(figures.glob("fig_geometry*.pdf"))
    has_3d = bool(geometry_pdfs) or any(figures.glob("*.scene.json"))
    if not has_3d:
        return []
    report_path = root / PHYSICAL3D_QA_REPORT
    if not report_path.is_file():
        return [f"存在物理立体图，但缺 {PHYSICAL3D_QA_REPORT} —— ⑦ 必须跑 "
                f"`qa_physical3d.py --report {PHYSICAL3D_QA_REPORT}`，不能只目检"]
    try:
        report = json.loads(report_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return [f"{PHYSICAL3D_QA_REPORT} 不可读：{exc}"]
    if not isinstance(report, dict):
        return [f"{PHYSICAL3D_QA_REPORT} 根节点必须是对象"]
    issues = []
    if report.get("ok") is not True:
        issues.append(f"{PHYSICAL3D_QA_REPORT} 的 ok 不是 true（QA 未通过）")
    parts = report.get("parts")
    if not isinstance(parts, dict):
        issues.append(f"{PHYSICAL3D_QA_REPORT} 缺 parts 对象")
        parts = {}
    for name, part in sorted(parts.items()):
        issues.extend(_qa_part_problems(part, name))
    if geometry_pdfs:
        try:
            newest = max(p.stat().st_mtime for p in geometry_pdfs)
            if report_path.stat().st_mtime < newest:
                issues.append(f"{PHYSICAL3D_QA_REPORT} 早于 figures/fig_geometry*.pdf —— "
                              f"图改过但没重跑 QA，报告已过期")
        except OSError:
            pass
    return issues


def _suggest(name):
    """一个不该出现在根目录的东西，该挪去哪。"""
    low = name.lower()
    if low.endswith((".tex", ".aux", ".log", ".out", ".toc", ".bbl", ".blg", ".synctex.gz")):
        return f"{OTHER_DIR}/正文/（LaTeX 工程）"
    if low.endswith((".py", ".sh", ".bat")) or low.endswith((".json", ".npz", ".csv")):
        return (f"{SUPPORT_DIR}/（要打包的代码/结果）或 "
                f"{OTHER_DIR}/辅助脚本/（不作提交项的脚本与中间数据）")
    if low.endswith(".md"):
        return f"{OTHER_DIR}/内部报告/（审查报告）"
    if low.endswith((".pdf", ".xlsx", ".html", ".png", ".svg")):
        return "要么进提交清单（reports/SUBMISSION_MANIFEST.json），要么进 " + OTHER_DIR
    return OTHER_DIR


def _missing_attachments(root, items):
    """`request/attachments/**` 与 `data/**` 下有没有"没进提交件、也没声明排除"的文件。

    `items` 里每一项的**真实源**（`resolve_source` 给的，可能带子目录）算"已交代"；
    清单里的 `exclude` 声明的也算。两者都没有的，逐条报出来。
    """
    from .core import load_excludes, resolve_source, submission_profile
    if submission_profile(root).get("single_pdf"):
        return []                       # MCM/ICM submits the PDF only
    try:
        excludes = load_excludes(root)
    except ValueError as exc:
        return [str(exc)]
    covered = set()
    for i in items:
        try:
            src = (i.get("source") or "").strip() or resolve_source(root, i["path"])
        except ValueError:
            continue                                   # 重名歧义等由打包那步报，这里不重复
        covered.add(Path(src).as_posix().lower())
    for e in excludes:
        covered.add(e["path"].lower())
    missing = []
    for base in ("request/attachments", "data"):
        d = Path(root).resolve() / base
        if not d.is_dir():
            continue
        for _p, rel in walk_files(d):
            if f"{base}/{rel}".lower() not in covered:
                missing.append(f"{base}/{rel}")
    if not missing:
        return []
    show = "、".join(missing[:6]) + ("…" if len(missing) > 6 else "")
    return [f"这些**题目附件/数据**没进提交件（共 {len(missing)} 件）：{show} —— "
            f"要么写进清单 items（嵌套的用 source 指真实路径），要么在清单的 exclude 里"
            f"声明为什么不用提交（如「临时中间文件」）"]


def _submission_path(out, name, grouped):
    """Find one declared item in a grouped or legacy flat submission root."""
    if grouped:
        for sub in GROUPED_DIRS:
            candidate = out / sub / name
            if candidate.exists():
                return candidate
    return out / name


def check(root, output_dir, items=None):
    """返回问题清单（空 = 合规）。`items` 省略时从清单文件重读。"""
    root = Path(root).resolve()
    out = Path(output_dir).resolve()
    issues = []
    if not out.is_dir():
        return [f"产物目录不存在：{out}"]
    try:
        items = items if items is not None else load_manifest(root)
    except ValueError as exc:
        return [str(exc)]

    declared = [i["path"] for i in items]
    from .core import (APPENDIX_PDF, ai_pdf_name, ai_pdf_required,
                       appendix_pdf_required, body_pdf_name, grouped_layout,
                       support_archive_name)
    grouped = grouped_layout(root)

    # ① 根目录白名单。Grouped roots hold the paper PDFs (body, optional
    # appendix/AI statement), the optional official support archive,
    # `其余文件/`, `支撑材料/` and `原始数据/`; declared support items must
    # live under the two grouped folders, not at the root.
    actual = sorted(p.name for p in out.iterdir())
    allowed = {OTHER_DIR}
    if grouped:
        allowed |= set(GROUPED_DIRS)
        allowed |= {body_pdf_name(root), "正文.pdf"}
        if appendix_pdf_required(root):
            allowed.add(APPENDIX_PDF)
        if ai_pdf_required(root):
            allowed.add(ai_pdf_name(root))
        archive = support_archive_name(root)
        if archive:
            allowed.add(archive)
    else:
        allowed |= set(declared)
    for name in actual:
        if name not in allowed:
            issues.append(f"产物根目录出现不该提交的东西：{name!r} —— 应挪去 {_suggest(name)}")

    # ①·2 解释器缓存不许藏在子目录里。只查顶层的话，`其余文件/辅助脚本/__pycache__`
    #     会一路绿到交付；生成的 run_all.py 若没关字节码写入，用户跑一次就会生成它。
    caches = sorted(p.relative_to(out).as_posix() for p in out.rglob("__pycache__")
                    if p.is_dir())
    if caches:
        issues.append("提交包里出现解释器缓存：" + "、".join(caches[:8])
                      + (" …" if len(caches) > 8 else "")
                      + " —— 从提交件里删掉；生成的 run_all.py 应在导入前设 "
                        "sys.dont_write_bytecode = True")
    else:
        pycs = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.pyc"))
        if pycs:
            issues.append("提交包里出现 .pyc：" + "、".join(pycs[:8])
                          + (" …" if len(pycs) > 8 else ""))

    # ② 清单声明的每一项都要在产物里，且非空
    for name in declared:
        p = _submission_path(out, name, grouped)
        if not p.exists():
            where = (f"{SUPPORT_DIR} 或 {RAW_DIR}" if grouped
                     else "产物根目录")
            issues.append(f"清单声明了 {name!r}，但{where}里没有（打包时漏了，或清单写错）")
        elif p.is_file() and p.stat().st_size == 0:
            issues.append(f"{name!r} 是空文件（0 字节）—— 提交件不能是空壳")

    # ③ 其余文件的分层
    other = out / OTHER_DIR
    if other.is_dir():
        for name in sorted(p.name for p in other.iterdir()):
            if name not in OTHER_SUBDIRS and (other / name).is_dir():
                issues.append(f"{OTHER_DIR}/ 下多了一个分类目录 {name!r} —— "
                              f"约定只有 {list(OTHER_SUBDIRS)}")
    elif OTHER_DIR in actual:
        issues.append(f"{OTHER_DIR} 是文件，应该是目录")

    # ④ demo 必须自包含（白屏是"一路绿到交付、打开才发现"的那类故障）。
    #    判据对着**提交包里的** `out/demo.html`，不是工作区那份 —— 打包进去的是
    #    陈旧/残缺的提交件时，只查工作区会放行（而交付出去的就是那份坏的）。
    demo_path = _submission_path(out, DEMO_HTML, grouped)
    issues.extend(demo_html_issues(root, demo_path))
    from .browser_probe import SPEC_REL, receipt_status as browser_receipt_status

    if demo_path.is_file() and (root / SPEC_REL).exists():
        probe = browser_receipt_status(root, demo_path)
        if probe["status"] != "PASS":
            issues.append(f"候选包 {DEMO_HTML} 的浏览器执行未验过（{probe['reason']}）。"
                          "核对后运行 python -m lib.delivery demo-probe 再打包。")

    # ④·2 物理建模类的 demo 主视图必须是数据驱动三维；非物理类默认二维，不要求引擎。
    #     用了 Scene3D 就必须逐字内联引擎 —— 与④同一个故障族：主视图悄悄退回
    #     二维曲线，打包/清单/页数检查全都不会报错。
    issues.extend(demo_3d_issues(root, demo_path))

    # ④·3 论文工程里的图件副本必须与根 figures/ 同源（编译读 paper/figures/，审计只看根目录）
    issues.extend(paper_figure_copy_issues(root))

    # ④·4 附录 PDF 的纸面与大小（主 PDF 的体检在 publication.inspect，只量 paper/main.pdf；
    #     附录是另一个工程、另一个 PDF，没有别的判据覆盖它）
    issues.extend(_appendix_pdf_issues(root))

    # ④·4b 第五类物理立体图的 QA 报告（⑦ 自写的报告不能被当成"自证"直接放行：
    #     驱动在这里读它的 ok/errors/warnings，并要求报告不早于图）
    issues.extend(physical3d_issues(root))

    # ④·5 题目附件**一个都不能漏**
    #   为什么值得单列：`provisional_items` 只看顶层，所以 `request/attachments/附件3/`
    #   这类嵌套目录里的 4 个模板 xlsx 会**一件都进不了提交包**，而且**没有任何东西会告诉你** ——
    #   一路绿灯到交付，打开才发现附件不全。这类"静默漏"比"明确报错"贵得多。
    #   范围刻意收窄到 `request/attachments/**` + `data/**`：那才是"题目附件/数据"的
    #   无歧义定义（提交清单本来就在收这两处）。`request/problem.md`/`problem.pdf` 是链的
    #   **输入**、不是附件，不进这条判据 —— 否则每次都会对着它误报，验收就成了狼来了。
    issues.extend(_missing_attachments(root, items))

    # ⑤ 同一份代码不能既是提交件又躺在辅助脚本里
    aux = other / "辅助脚本"
    if aux.is_dir():
        both = sorted({n for n in declared
                       if n.lower().endswith(".py") and (aux / n).exists()})
        if both:
            issues.append(f"这些 .py 既在提交件、又留在 {OTHER_DIR}/辅助脚本/：{both} —— "
                          "提交件只能有一份，否则分不清哪个是提交的")

    # ⑤·2 核心提交件必须在清单里：白名单只挡"多了什么"；
    #   不补这一项，漏声明正文 PDF/附录/运行说明/AI 说明会一路绿到交付。
    issues.extend(required_items_issues(root, items))

    # ⑥ 提交清单 ↔ 正文末页（P32）清单表 的名字集合 —— 两者都由 ⑨ 首产（末页表以清单为来源），
    #   但 ⑬/⑭ 可能只改其中一边，不再天然一致，"两边必须一致"必须有人机械核
    #   （说明见 `checklist_consistency_issues`）。
    issues.extend(checklist_consistency_issues(root))
    return issues


class CandidateRejected(ValueError):
    def __init__(self, issues):
        self.issues = tuple(issues)
        more = f"（另有 {len(self.issues) - 1} 条）" if len(self.issues) > 1 else ""
        super().__init__("产物不合规：" + self.issues[0] + more)


def require_compliant(root, candidate, items):
    """正式发布前校验实际待切换的目录。"""
    issues = check(root, candidate, items)
    if issues:
        raise CandidateRejected(issues)


# 提交清单里这几个文件由**排在 format 之后**的阶段产出，verify 时还不该存在。
LATE_ITEMS = {"demo.html"}


def precheck_groups(root, items=None, *, only=None):
    """Run the requested deliverable checks. All groups remain the default."""
    from .core import resolve_source
    root = Path(root).resolve()
    names = ("manifest", "items", "required", "checklist", "figure_copy", "appendix", "physical3d")
    selected = set(names if only is None else only)
    if selected.difference(names):
        raise ValueError(f"未知的交付预检组：{sorted(selected.difference(names))}")
    groups = {key: [] for key in names if key in selected}
    manifest_items = None
    manifest_groups = selected & {"manifest", "items", "required", "checklist"}
    if manifest_groups:
        try:
            manifest_items = items if items is not None else load_manifest(root)
        except ValueError as exc:
            # 图件副本、附录和物理三维可以独立检查。
            for key in ({"manifest"} if "manifest" in groups else manifest_groups):
                groups[key].append(str(exc))
    if "items" in groups:
        for item in manifest_items or []:
            name = item["path"]
            if name in LATE_ITEMS:
                continue
            try:
                src = item["source"] or resolve_source(root, name)
            except ValueError as exc:
                groups["items"].append(f"提交清单里的 {name!r} 无法定位：{exc}")
                continue
            if not (root / src).exists():
                groups["items"].append(
                    f"提交清单声明了 {name!r}，但工作区里没有对应的 {src!r}")
    if manifest_items is not None:
        if "required" in groups:
            groups["required"] = required_items_issues(root, manifest_items)
        if "checklist" in groups:
            groups["checklist"] = checklist_consistency_issues(root)
    for key, check_group in (("figure_copy", paper_figure_copy_issues),
                             ("appendix", _appendix_pdf_issues), ("physical3d", physical3d_issues)):
        if key in groups:
            groups[key] = check_group(root)
    return groups


def precheck(root, items=None):
    """**早期**校验：清单在不在、声明的东西到齐没有。

    为什么要早查：**严格对账**发生在整链收口时（中途的阶段性打包只收不判），
    那时才发现「清单没写」或「清单里少了一个 .py」，已经白跑很久。
    内容组由 ⑨ 收尾自检，图件副本/附录 PDF 的终件组在 ⑮ 拦。

    `demo.html` 是例外 —— 它由排在 verify 之后的 `16Web-demo` 产出，此刻本就不该存在。
    另核一件：清单 ↔ 正文末页清单表的名字集合一致 ——
    见 `checklist_consistency_issues`。

    分组归属见 `precheck_groups()`；本函数保持扁平字符串列表的旧接口。
    """
    return [text for texts in precheck_groups(root, items).values()
            for text in texts]


# 提交清单 ↔ 正文末页清单表（P32）的一致性 —— 解耦后的机器判据

# 清单与末页表都由 ⑨ 首产（末页表以清单为来源），但 ⑬/⑭ 可能只碰其中一边 ⇒
#   两边不再天然一致，「两边必须逐项一致」这条必须机械核对
#   （规则写了、没人核，就等于没有）。
A1_TABLE_REL = "paper/sections/A1_materials.tex"


_CELL_SPLIT_RE = re.compile(r"(?<!\\)&")          # 未转义的 & 才是分列
_INLINE_COMMENT_RE = re.compile(r"(?<!\\)%")     # 未转义的 % 才是行内注释
_CELL_WRAPPERS_RE = (
    re.compile(r"\\multicolumn\{[^{}]*\}\{[^{}]*\}\{([^{}]*)\}"),
    re.compile(r"\\multirow\{[^{}]*\}\{[^{}]*\}\{([^{}]*)\}"),
    re.compile(r"\\(?:makecell|textbf|texttt|emph|underline)\{([^{}]*)\}"),
)
_A1_HEADER_NAMES = {"文件", "文件名", "说明"}


def _a1_table_names(text):
    """末页清单表表体里每行第一列登记的名字（`、` 拆开；转义与常见命令还原）。

    只看 `\\midrule`/`\\hline` 之后、`\\bottomrule`/`\\end{tabular}` 之前的行；
    模板占位符（`<由 … 生成：文件名>` 这类尖括号片段）不算名字 —— 占位符没填
    恰恰是要抓的形态（"只剩占位符"是最严重的形态问题）。

    解析要处理这几类假 FAIL：先按**未转义的** `&`/`%` 切分
    （否则文件名里的 `\\&` 在主列切分时就被截断）；剥 `\\multicolumn`/`\\makecell`
    等包装命令；容忍行尾带空格的 `\\\\`；跳过表头词（`\\hline` 起表的稿子）。
    """
    names, in_body = [], False
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("\\midrule") or s.startswith("\\hline"):
            in_body = True
            continue
        if s.startswith("\\bottomrule") or s.startswith("\\end{tabular"):
            break
        if not in_body or not s or s.startswith("%"):
            continue
        if not s or "&" not in s:
            continue
        first = _CELL_SPLIT_RE.split(s, 1)[0]
        # **先切列、再切行内注释**：`q1.py % 注 & 说明` 里注释符出现在列分隔之前，
        #   先切注释会把 `&` 一起吃掉 ⇒ 整行被跳过。
        first = _INLINE_COMMENT_RE.split(first, 1)[0].strip()
        first = re.sub(r"\\+\s*$", "", first.strip()).strip()   # 行尾 `\\`（后面可能带空格）
        for rx in _CELL_WRAPPERS_RE:            # 允许两层包装（如带样式的 multicolumn）
            prev = None
            while prev != first:
                prev, first = first, rx.sub(r"\1", first)
        for part in first.split("、"):
            for a, b in (("\\_", "_"), ("\\%", "%"), ("\\&", "&"), ("\\#", "#")):
                part = part.replace(a, b)
            part = part.strip().strip("{}").strip()
            if part and not part.startswith("<") and part not in _A1_HEADER_NAMES:
                names.append(part)
    return names


# 没有 required_items_issues 时，清单只写 run_all.py 也能过白名单/对账：
#   打包里没有正文 PDF / 附录A / 运行说明 / AI 工具说明，仍会静默漏交付。


def required_items_issues(root, items=None):
    """清单必须声明**核心提交件**（按模板 submission profile）。

    CUMCM 是正文 PDF / 附录A / 运行说明 / AI 工具说明；APMCM 是正文 PDF + AI 说明 +
    `支撑材料/` 与 `原始数据/` 里的提交项；MCM 只有正文 PDF。Control Sheet 由用户自行
    找表、签字和上传。

    为什么要有它：白名单只挡「多了什么」，②只核「声明了的在不在」——一份**漏掉**正文 PDF
    的清单可以一路绿到交付。`demo.html` **不在**必交集合里：纯机理/纯证明题合法跳过 demo
    （`16Web-demo` SKILL），但只要盘上已经有 `demo/demo.html` 而清单没声明它，就报 ——
    那才是「⑯ 产出了但清单漏了」的形态。
    """
    root = Path(root).resolve()
    from .core import (AI_TOOLS_PDF, APPENDIX_PDF, BODY_PDF, DEMO_HTML, MANUAL,
                       ai_pdf_name, ai_pdf_required, appendix_pdf_required,
                       body_pdf_name, submission_profile, support_archive_name)
    try:
        items = items if items is not None else load_manifest(root)
    except ValueError as exc:
        return [str(exc)]
    declared = {str(i["path"]) for i in items}
    profile = submission_profile(root)
    if profile.get("single_pdf"):
        # MCM/ICM has one counted PDF; no appendix/AI-tools/manual/code are submitted.
        body = body_pdf_name(root)
        if not (body in declared or BODY_PDF in declared):
            return [f"提交清单没有声明正文 PDF（{body}）—— 这是 MCM/ICM 的唯一提交件"]
        extra = sorted(declared - {body, BODY_PDF})
        if extra:
            return ["MCM/ICM 只提交一个 PDF，清单含多余项：" + "、".join(extra)]
        return []
    if profile.get("support_submit") is True:
        body = body_pdf_name(root)
        support = support_archive_name(root)
        issues = []
        if not (body in declared or BODY_PDF in declared):
            issues.append(f"提交清单没有声明正文 PDF（{body}）")
        if not support:
            issues.append("模板声明了 support_submit，但没有可用的 support 命名")
        elif support not in declared:
            issues.append(f"提交清单没有声明支撑材料压缩包（{support}）")
        return issues
    if profile.get("support"):
        # APMCM default: the team picks what to archive from `支撑材料/`; the
        # delivery layer lists those files and leaves zipping to the user.
        body = body_pdf_name(root)
        support = support_archive_name(root)
        issues = []
        if not (body in declared or BODY_PDF in declared):
            issues.append(f"提交清单没有声明正文 PDF（{body}）")
        if support and support in declared:
            issues.append(f"支撑材料压缩包由用户从 `支撑材料/` 选择文件后自行压包；"
                          f"提交清单只列平铺的提交文件名（当前含 {support}）")
        if appendix_pdf_required(root) and APPENDIX_PDF not in declared:
            issues.append(f"附录未合并进正文，提交清单必须声明 {APPENDIX_PDF}"
                          "（先编译 paper_appendix/main.pdf）")
        ai = ai_pdf_name(root)
        if ai_pdf_required(root) and ai not in declared:
            issues.append(f"提交清单没有声明 AI 使用说明（{ai}）—— "
                          "APMCM 的英文 AI 说明是提交件根上的独立 PDF")
        if (root / "demo/demo.html").is_file() and DEMO_HTML not in declared:
            issues.append("盘上已有 demo/demo.html，但提交清单没有声明它 —— "
                          "⑯ 的产物会被漏出提交包")
        return issues
    need = {APPENDIX_PDF, MANUAL}
    if ai_pdf_required(root):
        need.add(AI_TOOLS_PDF)
    missing = sorted(n for n in need if n not in declared)
    body_ok = body_pdf_name(root) in declared or BODY_PDF in declared
    issues = []
    if not body_ok:
        issues.append("提交清单没有声明正文 PDF（论文标题.pdf 或 正文.pdf）—— "
                      "这是必交件，漏声明 = 它不会被打包")
    if missing:
        issues.append("提交清单没有声明核心提交件：" + "、".join(missing)
                      + "（这些是必交件；漏声明 = 它们不会被打包/不会被对账）")
    if (root / "demo/demo.html").is_file() and DEMO_HTML not in declared:
        issues.append("盘上已有 demo/demo.html，但提交清单没有声明它 —— "
                      "⑯ 的产物会被漏出提交包")
    return issues


def checklist_consistency_issues(root):
    """清单 ↔ 正文末页清单表 的**名字集合**必须相等（减掉论文本身）。两边不都在就不判。

    口径（两处 SKILL 同一条）：清单 = 全部提交项；末页表 = 支撑材料、不含正文 PDF。
    合并行（`q1.py、q2.py、q3.py`）按顿号拆开 —— 所以比的是**名字集合**；
    `desc` 与「说明」的文字对应关系机器判不了，仍需 ⑭ 对账时人核。
    修复方向：表缺 → ⑨ 的生成脚本按清单重跑（或 ⑭ 依「交付包」节的修补权处理）；
    表多/清单少 → 先核哪边是真实提交面（打包以**清单**为准），两边改到一致。
    """
    root = Path(root).resolve()
    from .core import BODY_PDF, MANIFEST_REL, body_pdf_name
    table = root / A1_TABLE_REL
    if not (table.is_file() and (root / MANIFEST_REL).is_file()):
        return []                       # 两边不都在 ⇒ 不判（旧工作区 / 无交付层夹具）
    try:
        items = load_manifest(root)
    except ValueError:
        return []                       # 清单坏了/缺了：load_manifest 那一路的文案已经有人管
    declared = {str(i["path"]) for i in items}
    expect = declared - {body_pdf_name(root), BODY_PDF}
    try:
        got = set(_a1_table_names(table.read_text(encoding="utf-8", errors="replace")))
    except OSError as exc:
        return [f"正文末页清单表读不出来：{exc}"]
    issues = []
    if expect - got:
        issues.append("正文末页清单表少了这些提交项：" + "、".join(sorted(expect - got))
                      + "（表与清单两边必须逐项一致；表还是模板占位符？）")
    if got - expect:
        issues.append("正文末页清单表多了清单里没有的名字：" + "、".join(sorted(got - expect))
                      + "（改了表没改清单？两边必须逐项一致）")
    return issues


def report(root, output_dir, items=None, *, smoke_result=None):
    from .smoke import receipt_status

    issues = check(root, output_dir, items)
    from .browser_probe import SPEC_REL, receipt_status as browser_receipt_status
    from .core import grouped_layout

    demo_path = _submission_path(Path(output_dir).resolve(), DEMO_HTML, grouped_layout(root))
    browser_probe = browser_receipt_status(root, demo_path)
    browser_required = demo_path.is_file() and (Path(root) / SPEC_REL).exists()
    fresh_smoke = smoke_result is not None
    if smoke_result is None:
        try:
            previous = json.loads((Path(root) / "reports/DELIVERY_CHECK.json").read_text(encoding="utf-8-sig"))
            smoke_result = previous.get("smoke") if isinstance(previous, dict) else None
        except (OSError, ValueError):
            smoke_result = None
    smoke_result = receipt_status(output_dir, smoke_result)
    if fresh_smoke:
        smoke_result["reused"] = False
    return {"schema_version": 1, "output_dir": str(Path(output_dir).resolve()),
            "status": "PASS" if not issues else "FAIL", "issues": issues,
            "smoke": smoke_result, "browser_probe": browser_probe,
            "coverage": [{"checker": "delivery.layout", "id": "delivery.layout", "status": "PASS" if not issues else "FAIL",
                          "reason": "checked", "required": True},
                         {"checker": "delivery.smoke", "id": "delivery.smoke", "status": smoke_result["status"],
                          "reason": smoke_result["reason"], "required": False},
                         {"checker": "delivery.browser_probe", "id": "delivery.browser_probe",
                          "status": browser_probe["status"], "reason": browser_probe["reason"],
                          "required": browser_required}]}
