# -*- coding: utf-8 -*-
"""NewMathAgent 健康检查：技能一致性 / 模板 / 引用 / Web 端点 / 上传往返 / JS。"""
import json, re, sys, urllib.request
from pathlib import Path
if __package__:
    from .stage_catalog import StageCatalogError, load_stages, stage_ids, stage_skills, sync
else:
    from stage_catalog import StageCatalogError, load_stages, stage_ids, stage_skills, sync

# 让输出在 GBK 控制台下也不崩：打印报错行会在异常**非空**时抛
#   UnicodeEncodeError —— 也就是**这个工具只在"真有问题"的时候崩掉**，恰好在最需要它
#   说话的时候闭嘴（负对照 exit=1，却一行报错都看不见，就是这么来的）。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# 仓库根**从本文件位置推**，不写死绝对路径：
#   写死 `Path(r"…")` 的话，换台机器、换个目录名、
#   或者把仓库拷到别处，这个体检就会去检查**另一个不存在的树**（而且它会报"缺 skill"，
#   看起来像仓库坏了，其实是它自己找错了地方）。本文件住 `lib/web/` ⇒ parents[2] 才是根。
ROOT = Path(__file__).resolve().parents[2]
SK = ROOT / "skills"
ok, bad = [], []
def ck(cond, msg):
    (ok if cond else bad).append(msg)

# 1) skills 一致性
try:
    stages = load_stages(ROOT / "lib/web/server.py")
except StageCatalogError as exc:
    print(f"阶段元数据不可读：{exc}")
    sys.exit(1)
workflow = stage_skills(stages)
for d in workflow:
    p = SK / d / "SKILL.md"
    ck(p.exists(), f"缺 skill 目录/文件 {d}")
    if p.exists():
        t = p.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---", t, re.S)
        ck(m and f"name: {d}" in m.group(1), f"{d}: frontmatter name 不匹配")
        ck("allowed-tools" in (m.group(1) if m else ""), f"{d}: 缺 allowed-tools")
        # 每个阶段必须对通用纪律「明确表态」：引用 stage_discipline.md（豁免理由也写在同一行块里）。
        # 这条是防漂移的关键 —— 新增阶段忘了加会被体检直接抓出来，而不是靠人记得。
        ck("_references/stage_discipline.md" in t,
           f"{d}: 未引用通用纪律（应在 SKILL 里引用 _references/stage_discipline.md 并写明适用项或豁免理由）")
for extra in ["doctor", "_references"]:
    ck((SK / extra / "SKILL.md").exists(), f"缺辅助 skill {extra}")
ck((SK / "_references" / "stage_discipline.md").exists(), "缺通用纪律文件 _references/stage_discipline.md")
# 2) 模板：动态发现 `templates/<语言>/<族>/main.tex` —— 新增族自动进体检，
#    不维护一份会和目录树漂移的硬编码清单。
_tpl_root = SK / "9Paper-writing" / "templates"
_tpl_mains = sorted(_tpl_root.glob("*/*/main.tex"))
ck(bool(_tpl_mains), "模板缺失：templates/<语言>/<族>/main.tex 一个都没有")
for _main in _tpl_mains:
    _fam = _main.parent.relative_to(_tpl_root).as_posix()
    _dir = _main.parent
    ck((_dir / "sections").is_dir(), f"模板 {_fam} 缺 sections/")
    ck((_dir / "blocks").is_dir(), f"模板 {_fam} 缺 blocks/")
    ck((_dir / "roles.json").is_file(), f"模板 {_fam} 缺 roles.json")
    ck((_dir / "structure.default.json").is_file(), f"模板 {_fam} 缺 structure.default.json")
    try:
        _roles = json.loads((_dir / "roles.json").read_text(encoding="utf-8"))
        ck(isinstance(_roles.get("roles"), dict) and bool(_roles["roles"]),
           f"模板 {_fam}/roles.json 没有 roles")
    except Exception as exc:
        ck(False, f"模板 {_fam}/roles.json 不可读：{exc}")
    _text = _main.read_text(encoding="utf-8")
    ck("\\input{paper-structure.tex}" in _text, f"模板 {_fam}/main.tex 未接入 paper-structure.tex")
    _body = _text.split("\\begin{document}", 1)[-1]
    ck("\\papertitle" not in _body and "\\abstractcn" not in _body,
       f"模板 {_fam}/main.tex 仍是旧正文（应只留稳定外壳）")
ck((_tpl_root / "_base" / "preamble.tex").is_file(), "模板共享层缺 _base/preamble.tex")
# 3) 引用无残留旧编号
hits = []
for p in SK.rglob("SKILL.md"):
    t = p.read_text(encoding="utf-8")
    for old in ["2analysis-modeling","3coding-visual","5writing","6verity"]:
        if re.search(rf"(?<![0-9a-z-]){old}", t): hits.append(f"{p.name}: 残留 {old}")
ck(not hits, "无旧编号残留 " + ("; ".join(hits[:5]) if hits else ""))
# 4) 前端 JS 语法
try:
    import subprocess
    html = (ROOT / "lib" / "web" / "static" / "index.html").read_text(encoding="utf-8")
    js = "\n".join(re.findall(r"<script>(.*?)</script>", html, re.S))
    tmp = ROOT / "runtime" / "_chk.js"; tmp.parent.mkdir(exist_ok=True); tmp.write_text(js, encoding="utf-8")
    r = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
    ck(r.returncode == 0, "index.html JS 语法: " + r.stderr[:200])
except Exception as e:
    ck(False, "JS 检查异常 " + str(e))
# 5) python 编译
try:
    import py_compile
    for f in ["server.py", "content_quality.py", "workflow_quality.py", "attest.py",
              "healthcheck.py", "check_innovation.py", "implementation_contract.py",
              "check_implementation_contract.py"]:
        py_compile.compile(str(ROOT / "lib" / "web" / f), doraise=True)
    ck(True, "lib/web/*.py 全部编译通过")
    # 交付包模块：忘了建/写坏时这里直接红，而不是等到收口打包才发现。
    for f in ["__init__.py", "core.py", "checks.py", "__main__.py"]:
        ck((ROOT / "lib" / "delivery" / f).exists(), f"缺 lib/delivery/{f}")
        py_compile.compile(str(ROOT / "lib" / "delivery" / f), doraise=True)
    ck(True, "lib/delivery/*.py 全部编译通过")
    # 角色化结构装配器：新包忘了建/写坏时这里直接红。
    for f in ["__init__.py", "core.py", "__main__.py"]:
        ck((ROOT / "lib/paper_structure" / f).is_file(), f"缺 lib/paper_structure/{f}")
        py_compile.compile(str(ROOT / "lib/paper_structure" / f), doraise=True)
    ck(True, "lib/paper_structure/*.py 全部编译通过")
    # 质检器契约层：登记表与归一器写坏时这里直接红，而不是等到某个阶段跑闸才发现。
    for f in ["__init__.py", "__main__.py", "classify.py", "specs.py", "runner.py",
              "report.py", "cli.py"]:
        ck((ROOT / "lib/gate" / f).is_file(), f"缺 lib/gate/{f}")
        py_compile.compile(str(ROOT / "lib/gate" / f), doraise=True)
    ck(True, "lib/gate/*.py 全部编译通过")
    for f in ["__init__.py", "_scan.py", "md_formula_wrap.py", "cjk_quotes.py",
              "pdf_fonts.py", "asset_manifest.py"]:
        ck((ROOT / "lib/gate/checks" / f).is_file(), f"缺 lib/gate/checks/{f}")
        py_compile.compile(str(ROOT / "lib/gate/checks" / f), doraise=True)
    ck(True, "lib/gate/checks/*.py 全部编译通过")
    sys.path.insert(0, str(ROOT))
    from lib.delivery.core import (OTHER_DIR, STAGES_PARENT, STAGES_POINTER, SUBMISSION_PARENT,
                               SUBMISSION_POINTER, delivery_name)
    ck(OTHER_DIR == "其余文件", "产物里的归档子目录名变了（打包与校验必须一致）")
    ck((SUBMISSION_PARENT, SUBMISSION_POINTER, STAGES_PARENT, STAGES_POINTER)
       == ("提交作品", "最新作品", "各阶段产物", "最新产物"),
       "两个「最新」指针的目录名变了（CLI、归档、前端都按这四个名字认）")
    try:
        delivery_name("TEST", __import__("datetime").datetime(2026, 9, 18, 19, 13, 0))
        ck(True, "归档目录名可生成")
    except Exception as e:
        ck(False, "归档目录名生成失败 " + str(e))
except Exception as e:
    ck(False, "lib/web/delivery 模块编译或自检失败 " + str(e))

BASE = "http://127.0.0.1:8901"
def get(p):
    try: return urllib.request.urlopen(BASE + p, timeout=5).status
    except Exception as e: return str(e)
ck(get("/") == 200, f"GET / -> {get('/')}")
for ep in ["/api/state", "/api/workspace", "/api/pdf", "/api/files?kind=reports", "/api/guardrails"]:
    code = get(ep)                      # 只发一次请求：每条断言各发两次是多余的往返，且 BASE 端口写死
    ck(code == 200, f"GET {ep} -> {code}")

# 7) 阶段身份、顺序与显示副本从 STAGES 派生；职责文字仍由对应文档维护。
try:
    srv = (ROOT / "lib" / "web" / "server.py").read_text(encoding="utf-8")
    ids = stage_ids(stages)
    ck(bool(ids), f"从 server.py 的 STAGES 字面量读取 {len(ids)} 个阶段")

    # 收尾**不重判内容判官**：`server.py` 里不许再长出"收尾按名单重跑判官"那段循环 ——
    #   11 过后正文就定了，12/13/14 只打磨措辞与版式；重判内容会把已定的正文拉回来重跑，
    #   所以这里守住这条约束，别让那段循环静默回来。
    ck(not re.search(r"^RECHECK_STAGES\s*=", srv, re.M),
       "server.py 里又定义了 RECHECK_STAGES —— 收尾重判已被用户明确删除，别让它悄悄回来；"
       "注释里可以提到它（说明为什么删），但**不许再有那个名单**")
    ck("_later_paper_owner" in srv,
       "缺 `_later_paper_owner`：内容判官会因 ⑬/⑭ 打磨措辞而被拉回来重跑（用户明确不要）")

    drift = sync(ROOT)
    ck(not drift, "阶段显示/文档元数据漂移；运行 python lib/web/stage_catalog.py --write：" + ", ".join(drift))
except Exception as e:
    ck(False, "前后端阶段表一致性检查异常 " + str(e))

print(f"通过 {len(ok)} 项；异常 {len(bad)} 项：")
for b in bad: print("  ✗", b)
print("OK:" if not bad else f"共 {len(ok)} 项通过")
sys.exit(1 if bad else 0)
