# -*- coding: utf-8 -*-
"""NewMathAgent Web 驱动：以 ZCode CLI 逐阶段驱动 skill 链。
FastAPI + SSE；阶段编排 + 门禁回退；可复用 reports 断点续跑。
用法: python server.py [--port 8901]   （在 new math agent 根目录下启动）
"""
import asyncio, atexit, ctypes, hashlib, io, json, math, os, re, shutil, stat, subprocess, sys, threading, time, uuid
import webbrowser   # 整链跑完时把 ⑯ 的 demo 用系统默认浏览器打开（见 `_open_demo_page`）
from ctypes import wintypes
from urllib.parse import urlparse
from pathlib import Path
from datetime import datetime
from collections import deque
from workflow_quality import StageReceipts, atomic_json, fingerprint, read_verdict

import uvicorn
from fastapi import FastAPI, HTTPException, Request, UploadFile, File, Form
from fastapi.responses import (HTMLResponse, FileResponse, JSONResponse,
                               StreamingResponse)
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib.visualization.evidence import audit as audit_figures
from lib import check_coverage
from lib.web import kernel as kernel_mod
from lib.web.kernel.process import collect_process_output


def _figure_check_coverage(checker, *, data=None, returncode=0, error=None):
    """Report execution separately from the figure checker's legacy issue-list API."""
    declared = any((ROOT / rel).exists() for rel in
                   ("reports/FIGURE_PLAN.md", "reports/figure_map.json",
                    "reports/CLAIMS.json", "figures/manifest.json"))
    if error:
        status, reason = ("UNVERIFIED", error) if declared else ("NOT_APPLICABLE", "not_declared")
    elif not isinstance(data, dict) or not isinstance(data.get("issues"), list):
        status, reason = "UNVERIFIED", "checker_output_not_verified"
    elif data["issues"]:
        status, reason = "FAIL", "checker_findings"
    elif (returncode != 0 or data.get("status") not in (None, "PASS")
          or checker == "figure_plan" and data.get("status") != "PASS"):
        status, reason = "UNVERIFIED", "checker_exit_or_status_not_verified"
    else:
        status = "PASS"
        reason = ("empirical_literal_scope; labels and compatible thresholds are not source-certified"
                  if checker == "figure_binding" else "declared_plan_scope")
    check_coverage.record(check_coverage.row(checker, checker, status, reason, required=declared))


def _checker_json(proc, name, what, label="⑧ 绘图门禁"):
    """Parse a checker's JSON stdout; empty output is an environment gap, not PASS.

    `json.loads(proc.stdout or "{}")` used to turn a pre-print crash (missing
    import, syntax error, killed interpreter) into an empty issue list — the
    ⑧ floor then showed green although that checker never ran.  Empty output
    must leave a log line, same as a raised exception.
    """
    raw = (proc.stdout or "").strip()
    if not raw:
        log(f"⚠️ {label}：{name} 没有输出（rc={getattr(proc, 'returncode', '?')}）"
            f"—— 本次机械地板**少跑**了{what}")
        return None
    return json.loads(raw)


def _audit_studio_issues():
    """Run the shared figure skill's static check for the ⑧ mechanical floor.

    The driver cannot see whether the agent actually ran it, so run it here.
    Missing script / non-JSON output is not a figure failure: it is an
    environment gap and must not block the chain.
    """
    script = ROOT / "skills/research-figures/data-figures/scripts/audit_studio.py"
    if not script.is_file():
        # 缺脚本 = 这项机械检查没跑，不是"图没问题"。⑧ 的结论因此少了一条依据，
        #   必须在日志里看得见（否则从面板上完全读不出"这一类检查根本没跑"）。
        log("⚠️ ⑧ 绘图门禁：找不到 skills/research-figures/data-figures/scripts/audit_studio.py —— "
            "本次机械地板**少跑**了绘图静态检查（环境缺件，不是图不合格）")
        return []
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), "--root", str(ROOT), "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
        )
        data = _checker_json(proc, "audit_studio", "绘图静态检查")
        if data is None:
            return []
        return list(data.get("issues") or [])
    except Exception as exc:                # noqa: BLE001
        # 不能静默吞：脚本崩了/超时/输出不是 JSON 时，⑧ 的机械地板会**少跑**这一类检查，
        #   而面板上只会看到「图全过了」—— 那是一句假话。日志里留一条，人能追到原因。
        log(f"⚠️ ⑧ 绘图门禁：audit_studio 静态检查未能运行"
            f"（{type(exc).__name__}: {exc}）—— 本次机械地板**少跑**了这项检查")
        return []


def _check_review_packet_issues():
    """Run hard rendered-body & design-lock checks on registered figures for ⑧."""
    try:
        from lib.visualization.review_packet import hard_issues
        return hard_issues(ROOT)
    except Exception as exc:
        log(f"⚠️ ⑧ 绘图门禁：review_packet 检查异常（{exc}）")
        return []


def _check_director_issues():
    """Run figure-director's claim / figure_map / panel / evidence gate for ⑧.

    ``reports/CLAIMS.json`` is ④'s claim table and ``reports/figure_map.json``
    is ⑦'s routing artifact.  When neither exists this is a legacy workspace
    and the gate is skipped; when one exists the pair is required, so a
    half-written map cannot silently pass.
    """
    script = ROOT / "skills/research-figures/director/gate.py"
    if not script.is_file():
        _figure_check_coverage("figure_binding", error="checker_missing")
        log("⚠️ ⑧ 绘图门禁：找不到 skills/research-figures/director/gate.py"
            "（director_gate）—— "
            "本次机械地板**少跑**了 figure_map/claim/panel 检查（环境缺件，不是图不合格）")
        return []
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), str(ROOT)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
        )
        data = _checker_json(proc, "director_gate", "figure_map/claim/panel 检查")
        _figure_check_coverage("figure_binding", data=data, returncode=proc.returncode)
        if data is None:
            return []
        return [str(x) for x in (data.get("issues") or [])]
    except Exception as exc:                # noqa: BLE001
        _figure_check_coverage("figure_binding", error=f"checker_error: {exc}")
        log(f"⚠️ ⑧ 绘图门禁：director gate 未能运行"
            f"（{type(exc).__name__}: {exc}）—— 本次机械地板**少跑**了 "
            f"figure_map/claim/panel 检查")
        return []


def _check_figure_mix_issues():
    """Run the figure-level duplicate / line-budget check for the ⑧ floor.

    Per-figure checks cannot see that one 3D surface was rendered twice, or
    that the support set drifted into an all-line batch.  Those are selection
    failures, so they must fail the gate with an actionable list.
    """
    script = ROOT / "skills/research-figures/data-figures/scripts/check_figure_mix.py"
    if not script.is_file():
        log("⚠️ ⑧ 绘图门禁：找不到 skills/research-figures/data-figures/scripts/check_figure_mix.py —— "
            "本次机械地板**少跑**了重复图/图型混排检查（环境缺件，不是图不合格）")
        return []
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), "--root", str(ROOT), "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
        )
        data = _checker_json(proc, "check_figure_mix", "重复图/图型混排检查")
        if data is None:
            return []
        return list(data.get("issues") or [])
    except Exception as exc:                # noqa: BLE001
        log(f"⚠️ ⑧ 绘图门禁：check_figure_mix 未能运行"
            f"（{type(exc).__name__}: {exc}）—— 本次机械地板**少跑**了重复图/图型混排检查")
        return []


def _check_figure_plan_issues():
    """Run the ⑦ figure-plan coverage/placement check for the ⑧ floor.

    A missing plan is not an environment gap: ⑦ is required to write it.  A
    plan that omits a manifest figure, marks a main figure as appendix-eligible,
    or points ``absorbed_by`` at a non-existent figure is a hard figure-gate
    failure -- otherwise ⑨/⑭ each invent a different allocation.
    """
    script = ROOT / "skills/7Route-diagram/scripts/check_figure_plan.py"
    if not script.is_file():
        _figure_check_coverage("figure_plan", error="checker_missing")
        log("⚠️ ⑧ 绘图门禁：找不到 skills/7Route-diagram/scripts/check_figure_plan.py —— "
            "本次机械地板**少跑**了图计划检查（环境缺件，不是图不合格）")
        return []
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), "--root", str(ROOT),
             "--stage", "drawio", "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        data = _checker_json(proc, "check_figure_plan", "图计划检查")
        _figure_check_coverage("figure_plan", data=data, returncode=proc.returncode)
        if data is None:
            return []
        return list(data.get("issues") or [])
    except Exception as exc:                # noqa: BLE001
        _figure_check_coverage("figure_plan", error=f"checker_error: {exc}")
        log(f"⚠️ ⑧ 绘图门禁：check_figure_plan 未能运行"
            f"（{type(exc).__name__}: {exc}）—— 本次机械地板**少跑**了图计划检查")
        return []


def _check_spec_claims_issues():
    """Run ④'s figure data-contract check at ⑤, before ⑥/⑦.

    With a manifest this checks ``DATA_MANIFEST.json`` (claim/statistics/fields/
    supported encodings); legacy workspaces fall back to ``figures/spec``.  ⑤ is
    the data-contract gate before the figure stages; ⑦ only draws, and ⑧ is
    visual-only, so data issues must route to ④ through ⑤.
    """
    script = ROOT / "skills/research-figures/data-figures/scripts/check_spec_claims.py"
    if not script.is_file():
        log("⚠️ ⑤ 图契约：找不到 skills/research-figures/data-figures/scripts/check_spec_claims.py —— "
            "本次机械地板**少跑**了 spec claim/statistics 检查（环境缺件，不是图不合格）")
        return []
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), "--root", str(ROOT),
             "--stage", "audit", "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        data = _checker_json(proc, "check_spec_claims", "spec claim/statistics 检查",
                             label="⑤ 图契约")
        if data is None:
            return []
        return list(data.get("issues") or [])
    except Exception as exc:                # noqa: BLE001
        log(f"⚠️ 图契约：check_spec_claims 未能运行"
            f"（{type(exc).__name__}: {exc}）—— 本次机械地板**少跑**了这项检查")
        return []


def _audit_claim_quality_floor():
    """⑤ 检查 ④ 的命题交付，完全独立于 ⑦ 的 figure_map。"""
    claims = ROOT / "reports/CLAIMS.json"
    check = "claim_quality"
    if not claims.exists() and not (ROOT / "figures/DATA_MANIFEST.json").exists():
        check_coverage.record(check_coverage.row(check, check, "NOT_APPLICABLE", "no_claim_contract"))
        return None

    script = ROOT / "skills/research-figures/director/check_claim_quality.py"
    recheck = "python skills/research-figures/director/check_claim_quality.py --claims reports/CLAIMS.json"
    try:
        if not script.is_file():
            raise FileNotFoundError("缺少 check_claim_quality.py")
        proc = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(script), "--claims", str(claims)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        data = _checker_json(proc, "check_claim_quality", "命题质量检查", label="⑤ 结果可信度审计")
        findings = data.get("issues") if isinstance(data, dict) else None
        if (not isinstance(findings, list) or data.get("checker") != check
                or data.get("ok") is not (not findings)
                or proc.returncode != (1 if findings else 0)):
            raise ValueError("命题检查器的输出结构或退出状态不一致")
        for item in findings:
            if not isinstance(item, dict) or any(
                not isinstance(item.get(key), str) or not item[key].strip()
                for key in ("code", "where", "message")
            ):
                raise ValueError("命题检查器的问题缺少 code、where 或 message")
            if item["code"] in {"checker_error", "input_unreadable"}:
                raise ValueError(item["message"])
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        evidence = f"{type(exc).__name__}: {exc}"
        check_coverage.record(check_coverage.row(check, check, "UNVERIFIED", evidence, required=True))
        return {"status": "UNVERIFIED", "reason": "claim_quality_unverified", "hold_for_user": True,
                "issues": [{"id": check, "severity": "hard", "evidence": evidence,
                            "fix": "恢复命题检查器或输入文件的可读性，再试一次 ⑤。",
                            "recheck": recheck}]}

    status = "FAIL" if findings else "PASS"
    check_coverage.record(check_coverage.row(check, check, status, "reports/CLAIMS.json", required=True))
    if not findings:
        return None
    return {
        "status": "NEEDS_FIX", "reason": "claim_quality_failed", "target": "code",
        "issues": [{"id": check, "severity": "hard", "category": "implementation", "target": "code",
                    "evidence": "reports/CLAIMS.json：" + "；".join(
                        f"{item['where']} [{item['code']}] {item['message']}" for item in findings
                    ),
                    "details": [{"id": item["where"], "kind": item["code"],
                                 "evidence": item["message"]} for item in findings],
                    "fix": "回 ④ 修正生成 CLAIMS 的源代码并重新导出；独立命题拆开，各自绑定证据与反证条件。",
                    "recheck": recheck}],
    }


def _check_figure_lock_issues():
    """Run the data-lock check at ⑤, before ⑦ re-renders.

    ``--no-meta`` is deliberate: ``figures/<id>.meta.json`` and the manifest
    claim are **⑦'s rendering products**.  At ⑤ they still describe the
    previous render, so checking them would blame ④ for a claim it has just
    re-signed (⑦ rewrites meta when it re-renders).

    A data-only bundle without a lock is also filtered out: it may be read
    directly by a figure renderer (``director/render_panels.py``); on a first
    run that script does not exist yet, so ``figure_lock.verify`` cannot tell
    it from a broken ④ delivery.  A **DATA_MANIFEST entry** without a lock is
    always a real ④ failure; a spec is ⑦'s and is judged by ⑧ instead.
    """
    script = ROOT / "skills/research-figures/data-figures/scripts/figure_lock.py"
    if not script.is_file():
        log("⚠️ ⑤ 图契约：找不到 skills/research-figures/data-figures/scripts/figure_lock.py —— "
            "本次机械地板**少跑**了数据锁检查（环境缺件，不是图不合格）")
        return []
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), "verify", "--root", str(ROOT),
             "--no-meta", "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
        )
        data = _checker_json(proc, "figure_lock", "数据锁检查", label="⑤ 图契约")
        if data is None:
            return []
        problems = [str(x) for x in (data.get("issues") or [])]
    except Exception as exc:                # noqa: BLE001
        log(f"⚠️ 图契约：figure_lock verify 未能运行"
            f"（{type(exc).__name__}: {exc}）—— 本次机械地板**少跑**了数据锁检查")
        return []
    return [p for p in problems
            if not ("[lock:contract]" in p and "有 figures/data/" in p
                    and "没有 figures/" in p)]


def _figure_policy_text():
    """Per-run claim-first hint for the ⑦ prompt.

    Reads the same checker as ⑧ so the prompt names the current mix instead of
    a hard-coded figure list.
    """
    generic = ("claim-first：主图面板必须来自 `reports/panel_candidates.json` 的候选池；"
               "hero 的 atlas 家族要匹配 `primary_claim` 的 `claim_type × evidence_shape`"
               "（不匹配写 `hero_exception`）；主图至少记录 2 个不同家族的 `alternatives` "
               "和淘汰理由。同一 `(claim_id, atlas, fields)` 证据只出现一次。"
               "数据不足不回 ④：先用 allowed op 或换编码，仍不够就图级 "
               "`claim_support: limited` + `limitation`。⑦ 只画图，不改 claim、"
               "不写数据/实验 backlog。")
    script = ROOT / "skills/research-figures/data-figures/scripts/check_figure_mix.py"
    if not script.is_file():
        return generic
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("fma_check_figure_mix", script)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        result = mod.check(ROOT)
    except Exception:                       # noqa: BLE001 - prompt must still build
        return generic
    parts = [generic]
    if str(result.get("mode") or "") == "claim_first":
        parts.append(
            f"当前混排：atlas 型 {result.get('atlas_types') or 0} 种；"
            f"claim 类型计数 {result.get('claim_type_counts') or {}}。"
            f"按候选池的 when/avoid 和 `director/check_visual_repetition.py` 的 "
            f"family_panels 判断，不要为凑配额硬换图。")
    all_field = [x for x in (result.get("issues") or []) if "全是场图" in str(x)]
    if all_field:
        parts.append("当前整张图都是场图：" + "；".join(all_field)
                     + "。换一个分布/比较面板，或在 VISUAL_REVIEW 说明为什么全用场图。")
    geom = [x for x in (result.get("issues") or [])
            if "旧几何图仍在" in str(x) or "几何图重复" in str(x)]
    if geom:
        parts.append("几何图重复：" + "；".join(geom))
    excluded = [x for x in (result.get("advisories") or [])
                if "included=false" in str(x)]
    if excluded:
        parts.append("支撑图去留：" + "；".join(excluded)
                     + "。有独立 claim 的必须保留并登记；确认全量覆盖后才按 absorbed 处理"
                       "（保留 bundle/spec，移除旧产物），不要只把 included 改 false 来藏图。")
    parts.append("图内解释性文字必须用 `reports/FIGURE_CONTEXT.json` 的模板语言"
                 "（数据名/化学名/方法名可保留原文）；英文说明句会被 ⑧ 打回。"
                 "多 agent 的图全部回来后再由主 agent 判重/登记。")
    parts.append("改完跑 `python skills/research-figures/data-figures/scripts/check_figure_mix.py "
                 "--root .` 直到 PASS。")
    return "\n".join(parts)


def _check_roadmap_design_issues():
    """Reject a roadmap that is still the fixed reference skeleton."""
    script = ROOT / "skills/7Route-diagram/scripts/check_roadmap_design.py"
    if not (ROOT / "figures" / "fig_roadmap.drawio").is_file():
        return []
    if not script.is_file():
        log("⚠️ ⑧ 绘图门禁：找不到 skills/7Route-diagram/scripts/check_roadmap_design.py —— "
            "本次机械地板**少跑**了流程图设计检查（环境缺件，不是图不合格）")
        return []
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), "--root", str(ROOT), "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        data = _checker_json(proc, "check_roadmap_design", "流程图设计检查")
        if data is None:
            return []
        return list(data.get("issues") or [])
    except Exception as exc:                # noqa: BLE001
        log(f"⚠️ ⑧ 绘图门禁：check_roadmap_design 未能运行"
            f"（{type(exc).__name__}: {exc}）—— 本次机械地板**少跑**了流程图设计检查")
        return []


def _check_roadmap_renderer_issues():
    """Require DRAWIO_REPORT.md to name the actual roadmap renderer.

    DrawIO is optional; the matplotlib fallback is allowed.  What is not allowed
    is switching renderers without a trace: the same project then produces a
    different flowchart on a machine without DrawIO and nobody can tell why.
    """
    script = ROOT / "skills/7Route-diagram/scripts/check_renderer.py"
    if not ((ROOT / "figures" / "fig_roadmap.drawio").is_file()
            or (ROOT / "figures" / "fig_roadmap.pdf").is_file()):
        return []
    if not script.is_file():
        log("⚠️ ⑧ 绘图门禁：找不到 skills/7Route-diagram/scripts/check_renderer.py —— "
            "本次机械地板**少跑**了渲染器留痕检查（环境缺件，不是图不合格）")
        return []
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), "--root", str(ROOT), "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        data = _checker_json(proc, "check_renderer", "渲染器留痕检查")
        if data is None:
            return []
        return list(data.get("issues") or [])
    except Exception as exc:                # noqa: BLE001
        log(f"⚠️ ⑧ 绘图门禁：check_renderer 未能运行"
            f"（{type(exc).__name__}: {exc}）—— 本次机械地板**少跑**了渲染器留痕检查")
        return []


def _check_flowchart_issues():
    """Run the connectivity check on ``figures/fig_roadmap.drawio``.

    ``check_layout.py --flow`` catches the failure the generic geometry check
    missed: a whole branch with no incoming arrow, or a diamond with only one
    exit.  It is only run when the drawio source exists; a missing roadmap is
    already caught by the figure audit.
    """
    drawio = ROOT / "figures" / "fig_roadmap.drawio"
    script = ROOT / "skills/research-figures/diagrams/scripts/check_layout.py"
    if not drawio.is_file():
        return []
    if not script.is_file():
        log("⚠️ ⑧ 绘图门禁：找不到 skills/research-figures/diagrams/scripts/check_layout.py —— "
            "本次机械地板**少跑**了流程图连通性检查（环境缺件，不是图不合格）")
        return []
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), str(drawio), "--flow"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
        )
        text = (proc.stdout or "") + (proc.stderr or "")
        if "FAIL 0" in text:
            return []
        lines = [ln.strip() for ln in text.splitlines() if "FAIL" in ln and "FAIL 0" not in ln]
        return ["fig_roadmap: " + ln for ln in lines] or (
            ["fig_roadmap: check_layout --flow 未通过：\n" + text.strip()[:1200]]
            if proc.returncode else [])
    except Exception as exc:                # noqa: BLE001
        log(f"⚠️ ⑧ 绘图门禁：流程图连通性检查未能运行"
            f"（{type(exc).__name__}: {exc}）—— 本次机械地板**少跑**了这项检查")
        return []


from lib.publication import layout_review
from lib.publication.checks import audit as audit_publication
from lib.publication.task_documents import TASK_CONTRACT_PATH, read_task_documents
from lib.result_contract.core import audit as audit_results, report as result_report
from lib.result_contract.execution import execution_enabled
from lib.problem_contract import core as problem_contract
import check_innovation
import content_quality, upstream_review, workflow_quality, arbitrator, assistant
import implementation_contract as impl_contract
import upload_guard                      # 上传路径/体量守卫（纯函数，见 lib/web/upload_guard.py）
from receipt_ledger import receipt_ledger_issues
from content_quality import (enforce as enforce_content, REQUIRED as CONTENT_CHECKS,
                             TARGETS as CONTENT_TARGETS, task_contract_issues,
                             read_fix_dispositions, unresolved_fix_items,
                             ZONES, ZONE_OF, ZONE_RANK, ZONE_NAMES,
                             stage_zone, is_cross_zone_backward)

# 项目自己的模型配置：`.env` 中保存 ZCode provider 密钥和运行参数。
DOTENV = ROOT / ".env"
_DOTENV_KNOWN = ("ZCODE_API_KEY", "WEBDRIVER_ZCODE", "WEBDRIVER_MODEL",
                 "FMA_EFFORT", "FMA_ZCODE_MODE",
                 # 出站代理策略，见下面「出站代理」那段
                 "FMA_API_PROXY", "FMA_NO_PROXY_EXTRA",
                 # 阶段技能隔离（默认 1；调试项目 Skill 工具时设 0）
                 "FMA_DISABLE_SKILLS", "FMA_ZCODE_DISALLOWED",
                 "FMA_ZCODE_WORKFLOW_MODE", "ZCODE_PERSONAL_PROVIDER_CONFIG_FILE")


def _load_dotenv(path=None):
    """读项目根 `.env` 并**塞进 `os.environ`**。返回 (读到的键, 出问题的行)。

    规则刻意从简（不引第三方库）：
      · 一行一条 `KEY=VALUE`；`#` 起头的整行是注释；空行忽略；
      · 允许 `export KEY=VALUE`；值两侧成对的 `'` 或 `"` 会被剥掉；
      · 值里可以有 `=`（只按**第一个** `=` 切）；
      · **空值 = 没设**（`KEY=` 只是把那行摆出来，不会塞一个空串进环境）；
      · **不覆盖已存在的环境变量** —— 显式 `set` 的（或临时调试时 `$env:X=...`）优先，
        否则 `.env` 会把人当场设的值悄悄盖掉，那是最难查的一类故障；
      · 文件不存在 = 什么都不做（**不是错误**：有人就用机器配置跑）；
      · 格式坏的行（没有 `=`）跳过并记下来，不炸 —— 一行手滑不该让驱动起不来。
    """
    p = Path(path or DOTENV)
    got, bad = [], []
    try:
        text = p.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return got, bad
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        if "=" not in line:
            bad.append(f"第 {n} 行没有 `=`：{raw.strip()[:60]}")
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if v[:1].isspace() and v.lstrip().startswith("#"):
            # `KEY= # 说明` ⇒ **值是空的**（等号后先空白再井号 = 整段是注释）。
            # 判据必须看**strip 之前**：`KEY=#abc`（井号紧跟等号）是**值** —— 密钥/口令以 `#`
            #   开头是常见的，把它当注释会静默变成"没设"。这两条的区别只在等号后那一个空白。
            v = ""
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            v = v[1:-1]                      # 成对引号：里面的 `#` 是**内容**，不当注释
        else:
            # 未加引号的值：` #`（空白 + 井号）起是**行内注释**，切掉。
            #   不加这一步，`.env.example` 里那一批"取消注释就能用"的行会出错 ——
            #   例如 `# FMA_STALL_SILENT=300        # 判假死` 取消注释后，注释会被算进值
            #   ⇒ 数字解析失败退回默认（以为设了 300，其实没有）；
            #   更糟的是 `WEBDRIVER_MODEL=x # 主力模型` ⇒ 模型名带着注释去调用，直接失败且看不出原因。
            #   规则照 POSIX dotenv 惯例：`#` **只有前面有空白**时才算注释（`a#b` 是值本身）。
            v = re.split(r"\s+#", v, 1)[0].strip()
        if not k:
            bad.append(f"第 {n} 行的键是空的：{raw.strip()[:60]}")
            continue
        if not v:
            # 空值 = **没设**，不往环境里塞一个空字符串：
            #   `KEY=` 写在 `.env` 里只是"把这行显式摆出来"（`.env.example` 整个就是这形状），
            #   而塞进去的空串会让按 `"KEY" in env` 判存在的工具以为"设了但值是空的"。
            #   驱动自己那几处读的都是真值判断（`os.environ.get(k) or ""`），不受影响。
            continue
        if k in os.environ and os.environ[k]:
            continue                      # 已存在的优先（见上面的规则）
        os.environ[k] = v
        got.append(k)
    return got, bad


_DOTENV_KEYS, _DOTENV_BAD = _load_dotenv()


def _mask_key(v):
    # 只露头 4 位、尾 2 位 —— 够你确认"是不是那一把"，又不至于把密钥打进日志（日志会被翻）
    v = str(v or "")
    return (v[:4] + "…" + v[-2:]) if len(v) > 10 else ("（已设）" if v else "（未设）")


def _model_config_status():
    """Return the single ZCode kernel's model-profile configuration status."""
    status = kernel_mod.ZCodeKernel.configuration_status(ROOT)
    return {**status, "kernel": "zcode", "note": _zcode_model_config_note(status)}


def _validate_dotenv_values(values):
    for key, value in values.items():
        if value is None:
            continue
        if len(str(key).splitlines()) > 1 or len(str(value).splitlines()) > 1:
            raise ValueError(f"配置值不能包含换行：{key}")


def _write_dotenv_keys(values):
    """更新 `.env` 里指定的几行，**其余行一字不动**（注释、`FMA_*` 旋钮、`WEBDRIVER_*` 都得留着）。

    `values[k] is None` = **不动这一项**（不重写、也不新加）。这是给"留空 = 不改"用的：
    面板上密钥是打码显示的，用户不改就不会重填，此时绝不能把原来那条有效值抹成空
    —— `_load_dotenv` 里空值等于没设（`:89-94`），写进去等于把密钥删了。

    三条硬边界（都是**改一个文件里唯一那份密钥**该有的谨慎）：
      ① **读不出来就抛**，绝不 `lines = []` 继续 —— 那会把整个 `.env` 截成三行、把别的配置
         静默删光，还回一句"已保存"。
      ② **原子写**：写同目录临时文件再 `os.replace`。`.env` 里是唯一一份密钥，写一半崩就没了。
      ③ **值里不许有换行/回车**：值会被原样拼成 `键=值`，一个换行就能在文件里**伪造出**任意
         配置键（允许 `.env` 配置 ZCode 启动器路径和个人 provider 文件路径）。
         键名同理（现在是硬编码三件套，防的是将来加键时手滑）。
    """
    # 判据必须与**读取端**一致：`_load_dotenv` 用 `text.splitlines()` 切行，而
    #   `str.splitlines()` 认的不止 `\r\n`。所以以切完仍是一行作为唯一判据。
    _validate_dotenv_values(values)
    bom = False
    if DOTENV.is_file():
        raw = DOTENV.read_bytes()                                     # 见 ①：读不出来就让它抛
        bom = raw[:3] == b"\xef\xbb\xbf"
        lines = raw.decode("utf-8-sig").splitlines()
    else:
        lines = []
    done, out = set(), []
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#"):          # 注释与空行原样留着（`# KEY=` 不算键）
            out.append(line)
            continue
        body = s[7:].strip() if s.lower().startswith("export ") else s
        k = body.split("=", 1)[0].strip() if "=" in body else ""
        if k in values and values[k] is not None and k not in done:
            out.append(f"{k}={values[k]}")
            done.add(k)
        else:
            out.append(line)
    for k, v in values.items():                  # 文件里没有的键，补到末尾
        if v is not None and k not in done:
            out.append(f"{k}={v}")
            done.add(k)
    text = "\n".join(out) + "\n"
    tmp = DOTENV.with_name(DOTENV.name + "." + uuid.uuid4().hex[:8] + ".tmp")
    # 原文件有 BOM 就带回去（`utf-8-sig` 读会把它吃掉，写的时候得自己补）
    try:
        tmp.write_bytes((("﻿" if bom else "") + text).encode("utf-8"))
        os.replace(tmp, DOTENV)                  # 见 ②：原子替换
    finally:
        tmp.unlink(missing_ok=True)
    return sorted(done)


# 出站代理：只把 **API 端点** 摘出代理

# 目标：API 端点直连，其余（外网搜索等）照旧走系统/环境代理。
# 方向要记清：项目里**没有**任何"允许 7897 端口"的适配（7897 只出现在这段注释里）；
# 策略是**反过来的** —— 把 API 主机从代理里**摘出去**。
#
# 为什么要按主机摘代理 —— 卡在「谁读环境变量、谁读注册表」不一致：
#   · ZCode（Node/undici）**不读** Windows 系统代理（注册表 ProxyEnable=1、
#     ProxyServer=127.0.0.1:7897，Clash 的「系统代理」开关改的就是它），只读 HTTPS_PROXY
#     这类**环境变量** ⇒ 环境里没有就直连 ⇒ 梯子开不开都通。
#     在终端里直接运行 ZCode 也遵循这套代理行为。
#   · Python（urllib/requests）**读**注册表：本机 `urllib.request.getproxies()` 会返回
#     `{'https': 'http://127.0.0.1:7897', ...}`（环境变量一个都没有）⇒ 梯子一关、7897 没人听，
#     就是 connection refused。驱动自己、以及阶段 agent 跑的 Python 脚本都在这条路上。
#   · `no_proxy` 环境变量对**两条路都有效**（Node 读它；Python 的 `proxy_bypass()` 拿它去拦
#     注册表来的代理）⇒ 正确做法是**只把 API 主机摘出代理**，外网搜索照旧走梯子。
#
# 两条实现约束：
#   ① 不许把厂商域名（如 `api.deepseek.com`）**硬编码**进来。ZCode endpoint 由已物化配置
#      里的 `provider.baseUrl` 提供。硬编码一个域名 = **换端点那天
#      静默失效**（新端点悄悄走梯子，梯子一关又是 connection refused）。
#   ② 光改子进程那一次 `env` 拷贝不够 ⇒ **驱动自己跑的 Python 没被保护**（上面第二条）。
#      所以策略要写在模块级 `os.environ` 里，整棵进程树一致。
# 放模块级而不放 `__main__`：要覆盖"驱动 spawn 的 Python 工具"，就得改自身的 `os.environ`；
# 而 agent `from server import STAGES` 时跟着改一遍是**无害**的（只往 NO_PROXY 加主机）。

_PUBLIC_SUFFIX_SLD = {"co", "com", "net", "org", "gov", "edu", "ac", "mil"}
_FMA_PROXY_MODES = ("auto", "system", "off")


def _api_proxy_mode():
    """出站代理策略（`.env` 里的 `FMA_API_PROXY`）：

      · `auto`（默认）：**API 端点直连**，其余（外网搜索等）照旧走系统/环境代理；
      · `system`：一个字节都不改 —— 与直接运行 ZCode 时一致，代理按环境变量配置；
      · `off`：`NO_PROXY=*`，**所有**出站都直连（没梯子、或不想让任何东西走代理时用）。
    """
    m = (os.environ.get("FMA_API_PROXY") or "auto").strip().lower()
    return m if m in _FMA_PROXY_MODES else "auto"


def _api_direct_hosts(base_url=None):
    """从当前内核端点推出「该直连的主机」——**不写死任何厂商域名**。"""
    if base_url is None:
        base_url = globals().get("_ACTIVE_API_BASE_URL")
        if base_url is None:
            try:
                base_url = kernel_mod.ZCodeKernel.configured_api_base_url(ROOT)
            except Exception:
                base_url = ""
    url = base_url or ""
    try:
        host = (urlparse(url or "").hostname or "").strip().lower()
    except ValueError:
        host = ""
    if not host:
        return []
    out = [host]
    parts = host.split(".")
    # 顺带把父域也摘掉（api.deepseek.com → .deepseek.com）：同一家的其它子域也不必绕代理。
    # 但要躲开 `com.cn` / `co.uk` 这类公共后缀 —— 否则会把整个顶级域都摘出去。
    if (len(parts) >= 3 and parts[-1].isalpha()
            and not host.replace(".", "").isdigit()
            and parts[-2] not in _PUBLIC_SUFFIX_SLD):
        out.append("." + ".".join(parts[-2:]))
    return out


def _api_no_proxy_extra():
    """`FMA_NO_PROXY_EXTRA`：手填的额外直连主机（逗号/分号/空格分隔）。"""
    return [h.strip().lower() for h in re.split(r"[,;\s]+", os.environ.get("FMA_NO_PROXY_EXTRA", ""))
            if h.strip()]


def _proxy_policy_hosts(base_url=None):
    return _api_direct_hosts(base_url) + _api_no_proxy_extra()


def _apply_proxy_policy(env=None, base_url=None):
    """把「API 直连」写进 `NO_PROXY`/`no_proxy`（两个名字都写：Node 认大写的，urllib 两个都认）。

    幂等：重复调用不会把同一个主机堆两遍。`env=None` 时改的是 `os.environ` 本身。
    `base_url`：显式给一个端点（而不是读 `os.environ`）——「测试连接」要按**刚填、还没保存**
      的那个端点推直连主机，否则测的是**旧端点**的代理策略。
    返回本次**新增**的主机（日志用）。
    """
    e = os.environ if env is None else env
    mode = _api_proxy_mode()
    if mode == "system":
        return []
    if mode == "off":
        hosts = ["*"]
    else:
        hosts = _proxy_policy_hosts(base_url)
        if not hosts:
            return []
    base = {x.strip() for name in ("NO_PROXY", "no_proxy")
            for x in (e.get(name) or "").split(",") if x.strip()}
    added = [h for h in hosts if h not in base]      # 两个名字里都没有过，才算"本次新增"
    for name in ("NO_PROXY", "no_proxy"):
        cur = [x.strip() for x in (e.get(name) or "").split(",") if x.strip()]
        cur += [h for h in hosts if h not in cur]
        e[name] = ",".join(cur)
    return added


def _mask_proxy_url(v):
    """代理地址里可能带 `user:pass@`，日志中将凭据遮盖。"""
    v = str(v or "")
    if "@" in v:
        pre, _, post = v.partition("@")
        scheme = pre.split("//")[0] + "//" if "//" in pre else ""
        return f"{scheme}***@{post}"
    return v


def _detected_proxy():
    """这台机器现在**有没有**东西在拦出站？环境变量优先，其次 Windows 注册表（Clash 改的是它）。"""
    for k in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        if os.environ.get(k):
            return f"环境变量 {k}={_mask_proxy_url(os.environ[k])}"
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Internet Settings") as k:
                if winreg.QueryValueEx(k, "ProxyEnable")[0]:
                    return f"Windows 系统代理 {_mask_proxy_url(winreg.QueryValueEx(k, 'ProxyServer')[0])}"
        except (OSError, ImportError, IndexError):
            pass
    return ""


def _proxy_note(base_url=None, source=None):
    """给人看的一行：这一轮 API 到底走不走梯子。

    为什么值得单列一行：这类故障的症状是"梯子开着/关着时好时坏"，而原因藏在
    "谁读环境变量、谁读注册表"里 —— 日志里不写明，下次还得从零查一遍。
    """
    mode = _api_proxy_mode()
    det = _detected_proxy()
    tail = (f"；本机探测到 {det}，API 不走它（外网搜索仍走）" if det
            else "；本机没探测到任何代理，全是直连")
    if mode == "system":
        return f"🌐 网络：策略=system（一个字节都不改，完全跟随环境）{tail}"
    if mode == "off":
        return f"🌐 网络：策略=off（NO_PROXY=*，所有出站都直连）{tail}"
    hosts = _proxy_policy_hosts(base_url) if base_url is not None else _proxy_policy_hosts()
    if not hosts:
        endpoint = source or "ZCode provider.baseUrl"
        return (f"🌐 网络：策略=auto，但 `{endpoint}` 没设（或没解析出主机）"
                "⇒ **没给任何主机摘代理**；需要时配置 ZCode provider endpoint 或 `FMA_NO_PROXY_EXTRA`"
                f"{tail}")
    src = source or ("ZCode provider.baseUrl" if _api_direct_hosts() else "FMA_NO_PROXY_EXTRA")
    return f"🌐 网络：策略=auto；API 直连名单 [{', '.join(hosts)}]（来自 {src}）{tail}"


REPORTS = ROOT / "reports"; REPORTS.mkdir(exist_ok=True)
LOG_DIR = ROOT / "runtime"; LOG_DIR.mkdir(exist_ok=True)

MODEL = os.environ.get("WEBDRIVER_MODEL", "")          # 空 = 用 ZCode 档案中的模型
# 阶段推理档位：默认 max；可用 FMA_EFFORT=low/medium/high/xhigh/max 覆盖。
# 某些代理环境下 effort 档位可能没有可观测差异；这里仍统一用 max，保证行为一致。
STAGE_EFFORT = (os.environ.get("FMA_EFFORT", "max") or "max").strip().lower()
if STAGE_EFFORT not in ("low", "medium", "high", "xhigh", "max"):
    STAGE_EFFORT = "max"
# 阶段链（与 skills/ 一致）

STAGES = [
    # ⓪ 读题：上传的原件交给 AI 读一遍、亮黄灯等人确认了才往下跑。
    #   插在**下标 0**，①…⑯ 的 id 与显示编号**一个都不动**（重排编号会牵连全仓引用）。
    #   **不给 gate**：门禁的 target 必须是严格前序（见 ⑧ 那段"⑦ 不能指自己"的注释），
    #      第 0 个阶段没有前序，配 gate 只会拿到一个点不动的推荐目标。
    #   它只在"`request/_inbox/` 里还有没确认的原件"时才亮灯（判据 `_intake_unconfirmed`）
    #   —— 所以既有的全链跑法（没有 inbox）行为一字不变。
    {"id": "intake", "name": "题目读取", "skill": "0Intake-readproblem",
     "report": "INTAKE_REPORT.md", "gate": None},
    {"id": "literature", "name": "文献定向",  "skill": "1Literature-orientation", "report": "LITERATURE_DIRECTION.md",   "gate": None},
    {"id": "analysis", "name": "建模设计",    "skill": "2Modeling-design",     "report": "ANALYSIS_MODELING_REPORT.md","gate": None},
    {"id": "review", "name": "建模评审门禁",      "skill": "3Modeling-review-gate",          "report": "MODELING_REVIEW_REPORT.md", "gate": "REVISE->analysis"},
    {"id": "code", "name": "编码计算",        "skill": "4Coding-and-computation",         "report": "RESULTS_REPORT.md",         "gate": None},
    # audit 排在 robustness 之前：audit 只读 + 小脚本复核（便宜），robustness 要跑
    #   扰动/bootstrap（贵）。audit 先审实现保真（代码实现 == 建模报告的中心公式/规则），
    #   再审「这份结果可不可信」（泄漏/分析单位/样本量/标签口径）。
    #   实现错或结果不可信时，robustness 在它上面做的所有扰动全是白做 —— 便宜的放前面先筛废品。
    #   关于 experiment 路由：audit 的 8 个实质必查项（共 9 个必查项，除 claim_scope 外）全部在 RESULT_CHECK_CATEGORY
    #     反推表里，所以 audit 上任何 failed 的 category 都会被掰回 analysis/code ——
    #     `TARGETS["experiment"]="robustness"` 在 audit 上**根本不可达**。
    #     换序的收益因此只有成本论那一条，与路由无关。守着这条事实的用例是
    #     regression/test_defect_fixtures.py 的
    #     `test_E_reviewer_category_is_overridden_by_check_id_at_audit`。
    {"id": "audit", "name": "结果可信度审计",       "skill": "5Result-credibility-audit",          "report": "RESULT_AUDIT_REPORT.md",    "gate": "NEEDS_FIX->code"},
    {"id": "robustness", "name": "稳健性",  "skill": "6Robustness",            "report": "ROBUSTNESS_REPORT.md",      "gate": None},
    {"id": "drawio", "name": "技术路线图",      "skill": "7Route-diagram",                "report": "DRAWIO_REPORT.md",          "gate": None},
    # 绘图门禁：⑦ 之后**所有图都在盘上了**（数据图按 ④ 的 bundle/spec 渲染，非数据图也来自 ⑦），
    #   这是最早能对**全集**做检查的位置。在这一步拦住，就不必让 ⑨⑩⑪⑫ 在注定被退回的
    #   图上接着干活；而 ⑮ 验收那条图闸门仍在（它管"成稿后图又被动过"的晚场）。
    #   失败默认回 ⑦（画法/契约；它的下标严格小于这里，`_target_index` 合法）。
    #   冻结数据异常挂起等人工确认，托管不从 ⑧ 回退到上游。
    {"id": "figreview", "name": "绘图门禁", "skill": "8Figure-gate", "report": "FIGURE_REVIEW_REPORT.md", "gate": "FAIL->drawio"},
    {"id": "write", "name": "论文撰写",       "skill": "9Paper-writing",               "report": "paper/main",                "gate": None},
    # ⑩ 只审论文文本：论文公式/措辞 vs ⑤ 已认证的设计/代码 + 论文自己的推导/前提/结论范围。
    #   “代码实现 == 公式”已前移到 ⑤（⑩ 之前一整条 ⑥⑦⑧⑨），否则代码 bug 要等论文写完
    #   才被发现、回退 ④ 会作废整条下游。认证缺失/FAIL/指纹过期由 mathproof_floor 先拦。
    {"id": "mathproof", "name": "数学论证门禁",   "skill": "10Math-proof-gate",             "report": "MATH_PROOF_REPORT.md",      "gate": "REVISE->write"},
    {"id": "cross", "name": "跨问一致性",       "skill": "11Cross-question-check",         "report": "CROSS_QUESTION_REVIEW.md",  "gate": "FAIL->fix"},
    {"id": "rubric", "name": "评分标终审",      "skill": "12Rubric-final",               "report": "RUBRIC_REVIEW.md",          "gate": "FAIL->fix"},
    # fix：按评分判词定点返修。**不是 write 的替代品** —— write 在 mathproof/cross 上的
    #   回退边一字未动；fix 只服务 rubric 一家，只做论文侧（措辞/结构/摘要/结论表述）。
    #   动手前须逐条复核判词属实，不属实的记 not_reproduced 不动稿。不带门禁：
    #   它本身就是门禁的产物；跑完由 ⑫↔⑬ 环路把判词交回 ⑫ 复评（见 `_back_to_judge`）。
    {"id": "fix", "name": "按评分判词返修",         "skill": "13Repair-by-rubric-verdict",                  "report": "FIX_REPORT.md",             "gate": None},
    # format 独占模板/排版层（`paper/_base/` 与 main.tex 导言区），写作者不碰。
    #   提交清单 / 正文末页清单表 / 运行说明 由 ⑨ 收尾首产（见 `ARTIFACTS["write"]`）——
    #   停在 ⑨ 就是完整稿，本阶段对它们只做对账与版式层修补
    #   （塞不下 / 叠印 / 合并行这类版式问题仍是它的活），不再从零写。
    #   它排在**内容判据之后**：先把内容判据定稿，再排这一道 ~2h 的工序，
    #   否则每改一句措辞都要重排一次。它改过 `paper/` 之后那几个内容判官的**回执会失配，
    #   但那不算"判决过期"** —— 见 `_review_object_stale` 的例外与 `state["layout_superseded"]`
    #   （口径：版式改动不作废内容判据；收尾也不再重判它们）。
    #   它不带 gate —— 它的失败模式是「改不干净」，由它自己的编译 + 逐页视觉验收发现并继续修；
    #   真需要动内容时，由它写 HANDBACK_REQUEST.md 交回 write（驱动已支持）。
    {"id": "format", "name": "排版与版式",      "skill": "14Layout-and-format",                "report": "FORMAT_REPORT.md",          "gate": None},
    # ⑮ 是**终件确认**，不是内容返修调度器：文本质量/结构/图表内容/数值/引用/数学论证
    #   已在 ③/⑤/⑥/⑧/⑨/⑩/⑪ 收口。本关只做
    #   终件一致性、编译、页数/模板/版式、PDF 视觉、提交包完整性；默认回退目标仍是
    #   14Layout-and-format（版式/编译/超页，秒级），不该为此重跑整篇写作。
    #   终件上再发现内容/图问题，按「前序门禁漏检」记录；例外路径仍可显式指定 target。
    {"id": "verify", "name": "验收",      "skill": "15Verification",               "report": "VERIFY_REPORT.md",          "gate": "FAIL->format"},
    # rubric：**成稿风味门禁**。只读 ③/⑤/⑥/⑩/⑪ 的最终裁决并信任，不重做模型/结果/
    #   证据/结构审计；只判 AI 痕迹、论文呈现与论文侧合规红线，产出「严重/中等/轻微」
    #   三级判词。论文侧 claim 交给紧随其后的 13Repair-by-rubric-verdict 就地改写，
    #   不回退 write 重跑整篇；presentation 延后给 ⑭。任何需要生产阶段的类别由
    #   `_rubric_route` 判「前序门禁漏检」并交人，**不回退生产阶段**。
    {"id": "demo", "name": "交互Demo",        "skill": "16Web-demo",               "report": "DEMO_REPORT.md",            "gate": None},
]

# **收尾不再对内容判官重判**：⑩数学论证门禁 / ⑪跨问一致性
#   判的是**内容**，它们过了就是内容定稿；
#   ⑫评分标终审 / ⑬按评分判词返修 / ⑭排版与版式 之后只动措辞与版式。拿"文件字节变了"把内容
#   判官拉回来重判，等于**把打磨当成改内容**（每轮会多三次门禁复评、每次十几分钟，
#   而它们判的东西一个字没变）。
#   · ⑫ 的复评**没有丢**：那是 ⑫↔⑬ 环路的事（判词处理完立刻回 ⑫，见 `_back_to_judge`）。
#   · ⑮验收 排在 ⑭ 之后、⑯Demo 之前 ⇒ 它对着的一直是**正文**的最终稿。
#     一个已知的例外：⑯ 不再"只写 `demo/`"，它还会往 `paper_appendix/`
#       里补 demo 那一节（标题 + 图 A1 + 介绍）并重编 `附录A.pdf`。所以**附录**在 ⑮ 之后还会
#       变一次。这是可接受的：那一节是**新增的展示内容**，不改动任何已有推导/数值，与"版式打磨"
#       同一性质。它**不会**让已通过的裁决失效 —— 不是靠"附录没有哈希绑定"（`lib/publication`
#       确实不绑附录，但产物/输入指纹里原本有它），而是靠 `_DEMO_OWNED_PATHS`：
#       ⑯ 的附录改动已从 write/format 的产物指纹与 verify 的输入指纹里排除。
#   · 谁在什么时候被打磨过，痕迹留在 `state["layout_superseded"]`（面板可见），需要时手动重跑。

# 运行状态

app = FastAPI(title="NewMathAgent Web Driver")
state = {"running": False, "stopping": False, "run_id": None, "cur": None,
         "log": deque(maxlen=4000),
         "stages": {s["id"]: "idle" for s in STAGES},
         "stage_t": {s["id"]: {"elapsed": 0.0, "start": None} for s in STAGES},
         "progress": {"done": 0, "total": len(STAGES)}, "rounds": {},
         "cost_by_stage": {},
         "run_start": None, "elapsed_base": 0.0, "run_completed": False,
         "halt_gate": False, "halt_reason": "",
         # start_index：本轮 **从第几个阶段起跑**（`/api/start` 带 `from_stage` 时置）。
         # 一次性：`run_all` 读走就归零（与 seed_hints 同一范式），免得下一次点「开始全链」被陈旧起点带走。
         "start_index": 0,
         # 人工决策（黄灯）

         # pending：待决策上下文，前端全靠它渲染面板。None = 无待决策
         "pending": None,
         # retry_cap: sid → 本次生效的墙钟上限覆盖值（面板点「延长」时写）。run_all 绝不可清它
         "retry_cap": {},
         # seed_hints: sid → 决策续跑时注入给该阶段的 hint（一次性，用完清空）
         "seed_hints": {},
         # hint_src: sid → 该阶段**上一轮拿到的回执目录**（回退投递时记）。交回那条路上
         # 要用它回查"它被要求修的是什么"（见 `_borrowed_upstream_issues`）。
         # 不随 run_all 清：交回发生在**下一轮**（决策后才跑），清了就查不到了。
         "hint_src": {},
         # attempts: sid → 累计被执行了几次（跨决策累加，仅供面板显示）
         "attempts": {},
         # waived: sid → {digest, at, note} 「接受并披露」的机器可读留痕
         "waived": {},
         # force_retry: sid → 在超时黄灯上选了「取消并重试」，看门狗读到它才杀进程
         "force_retry": None,
         # last_tail: 最近一次失败阶段的原始输出尾巴，供 _halt 带进 pending
         "last_tail": "",
         # stale_instr: 已交付、但**做法要求**（SKILL/规范/驱动注入指令）在其后变过的阶段。
         # 它们不自动重跑（见 _input_split 的说明），但必须让人看得见 —— 面板上会显示
         # 「N 个阶段是按旧要求交付的」并提供「按新指令重跑」入口，否则就是静默放行。
         "stale_instr": set(),
         # adv_by_stage: sid → 该阶段裁决里的**轻微/可选项**（带成本估计）。它们不进返修，
         #   但要不要为它多跑一轮得看它们 —— 只躺在报告里等于看不见。
         "adv_by_stage": {},
         # issues_by_stage: sid → 该阶段裁决里**未解决的门禁判据**（`decision["issues"]`）。
         #   为什么要有它：这批东西只活在 `state["pending"]` 里 —— **黄灯一收就没了**
         #     （回退时它们被折进上游提示带走，此后没有任何地方按阶段看得到"这一关判了什么"）。
         #     存一份之后，阶段行上的建议角标既能看建议、也能看判据，且**判据还在**这件事本身就有信息量。
         #   口径与 `adv_by_stage` 对齐：门禁没过就留着、过了就撤。
         "issues_by_stage": {},
         # verdict_by_stage: sid → 该阶段最后一次门禁裁决的留档（过没过都记）。
         #   与 issues_by_stage 的口径故意不同：那个只留"没结清的"（过了就撤，否则
         #   读面板的人会以为还没修）；这个什么都留 —— 门禁过了以后，
         #   面板里仍要看得到这一关最终判了什么（⑤⑫ 那样的留档要看得到）。
         #   落盘 `runtime/quality/verdict_by_stage.json`，重启后面板照旧。
         "verdict_by_stage": {},
         # fix_required: 12Rubric-final 判词里 must/fatal 的 issue id，供 13Repair-by-rubric-verdict 交处置表时逐条对账。
         #   必须**在 rubric 那一关就地**存下：13Repair-by-rubric-verdict 一改 paper/，rubric 的 input_digest
         #     就变了，事后重读裁决只会读到 UNVERIFIED。
         "fix_required": [],
         # fix_required_owner: 这批 `fix_required` 是哪一个门禁交下来的。
         #   没有 owner 时，⑪ 留下的清单会被 ⑫ 的**首评**误当成“上一轮清单”，
         #   `_demote_new_soft_on_recheck` 把 ⑫ 自己的首评 soft 全部降成 advisory ⇒ 假 PASS，
         #   ⑫ 的 AI 模板残留判据会被跳过 ⑬。
         "fix_required_owner": "",
         "fix_required_issues": [],
         # fix_handoff_appendix: ⑪/⑫ 把判词交给 ⑬ 时，记下附录正文的基线指纹。
         #   ⑪/⑫ 的输入指纹只看 paper/，⑬ 只改附录时 `_review_object_stale` 看不见；
         #   交接回来时用它补判一次（见 `_appendix_sections_digest`）。
         "fix_handoff_appendix": "",
         # preserve_fix_rounds: 「再试一次」是同一批判词换一轮，不是新链。
         #   `_apply_decision` 的 retry 置位，`run_all` 消费后清掉 —— 否则每次重试都把
         #   `fix_rounds` 清空、又白送 3 轮（⑪ 每轮扩一个扫描面就成了无限续杯）。
         "preserve_fix_rounds": False,
         # pause_to_halt: 按了「暂停」—— 从当前阶段停下后**转黄灯**，把出口留好。
         #   与「停止」（硬停、不给决策入口）是两件事，见 /api/pause 与 /api/stop。
         "pause_to_halt": False,
         # autopilot：**一键托管**。开着的时候驱动自己处理两类挂起：
         #   · `kind == "overtime"` ⇒ **自动延长**本次限时（不杀进程，任务继续跑）；
         #   · 有 `recommended` 回退目标 ⇒ **按它推荐的那个阶段自动回退**。
         #   其余挂起（没有可自动执行的动作）照旧留给人 —— 托管不是"无条件放行"。
         # `autopilot_armed`：本轮挂起后要不要在 `run_all` 收尾时落实（见 `_autopilot_fire`）。
         "autopilot": False, "autopilot_armed": False,
         # 托管自动回退的时刻表。跨 run 累计（`run_all` 刻意不清它）—— 每次回退都会
         #   起一条新链，而新链会清 `fix_rounds` ⇒ 各门禁自己的"最多 3 轮"挡不住跨 run 的循环，
         #   所以闸只能加在这里，见 `AUTOPILOT_SPIN_WINDOW`。
         #   闸拦的是速率不是次数：慢循环（一轮一小时、每轮都在真干活）与快自旋（门禁秒判
         #   失败、一轮几秒）都是 3 次，次数分不开这两者，却会把前者掐死。所以只留
         #   "窗口内回退过密"这一条。
         #   计数也不能按键分桶：`_autopilot_fire` 写计数在 `await _apply_decision(req)`
         #   之后，而那一刻 `_redo_from` 已经把 `state["pending"]` 清成 None ⇒ 键会变成
         #   `"None->code"`，判据读的却是 `"audit->code"` ⇒ 两个桶永不相等、`n >= 3` 恒假，
         #   闸是死的。不按键分桶 ⇒ 这一类错不可能再犯。
         "auto_rollback_times": []}
_sub = []          # SSE 订阅者

@app.middleware("http")
async def no_store(request, call_next):
    """给页面/静态加 no-store（避免浏览器缓存旧 JS 导致按钮失效），并挡掉跨站写请求。

    为什么要挡：`multipart/form-data` 与 `urlencoded` 属于 CORS **simple request**，
    不触发预检，因此任意网页都能在本服务开着时向 127.0.0.1:8901 发 POST。
    带 `Origin: http://evil.example` 的 `POST /api/upload`（multipart）与
    `POST /api/problem-text` 都会被受理 —— 也就是可以把 `request/problem.md` 整体换掉，
            而链随后以 ZCode yolo 模式把题面交给阶段 agent。
    规则：**不带 Origin/Referer 的放行**（curl/CLI/脚本都不带），带了就必须是本机。
    """
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin") or request.headers.get("referer") or ""
        if origin and not re.match(r"^https?://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?(/|$)",
                                   origin, re.I):
            return JSONResponse({"detail": "跨站请求被拒：Origin 不是本机"}, status_code=403)
    resp = await call_next(request)
    # 默认一律 no-store（页面/静态/接口都不该被浏览器缓存）。
    # **例外**：端点自己已经写明 Cache-Control 的，尊重它 —— `/api/read` 的 png/jpg/pdf
    #   要 `private, max-age=60`，否则这里会把 FileResponse 的 ETag 一起废掉（no-store 的
    #   语义是"连存都不许存"，浏览器就不会再发 If-None-Match）。判据用"有没有"而不是
    #   路径白名单：以后再有端点要缓存，不必回来改这里。
    if "cache-control" not in resp.headers:
        resp.headers["Cache-Control"] = "no-store"
    return resp
HANDBACK = REPORTS / "HANDBACK_REQUEST.md"
FIGURE_COLOR_PLAN = "reports/color_plan.json"

def emit(evt, data):
    msg = json.dumps({"evt": evt, "data": data}, ensure_ascii=False)
    for q in list(_sub):
        try: q.put_nowait(msg)
        except Exception: pass

def _stdout_shadows_the_log():
    """自检：本进程的 stdout 是不是**就指向** `runtime/web_run.log`？

    是的话，这个文件上就有**两个写者**：`log()` 用 `open("a")` 自己写，进程 stdout
      也往里写。stdout 是块缓冲的，冲下来时按它自己的 fd 位置落盘 —— 会把 `log()`
      刚追加的行**整段覆盖掉**。
      症状：文件前段全是 `log()` 的行，从某个偏移起全是 `INFO:` 行，分界点正是用
      `nohup … >> runtime/web_run.log 2>&1` 启动服务的时刻；同期 `web 就绪`/超时黄灯行
      全部消失。这个文件是排查问题时唯一的依据，丢了它等于事后无据可查。
      返回 True 表示检测到冲突（调用方负责打警告）。
    """
    try:
        import os
        logf = LOG_DIR / "web_run.log"
        if not logf.exists():
            return False
        a, b = os.stat(logf), os.fstat(1)
        return (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)
    except Exception:
        return False


def log(msg):
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    state["log"].append(line)
    emit("log", line)
    # 写文件必须**留痕**，不能静默丢。
    #   症状：`runtime/web_run.log` 里 `log()` 写的行会出现成段缺失（`web 就绪`、那一刻起的
    #   超时黄灯行都不在文件里，而同期的 🧹 / 暂停行在），而同样的代码在 `python -c` 进程里
    #   写同一个文件又是好的 —— 原因见 `_stdout_shadows_the_log`：同一文件被两个写者覆盖。
    #   不能写成 `open(…).write(…)`：那靠**临时对象被 refcount 回收时 close** 来落盘，
    #   失败路径既不留痕也不上抛（写得进写不进，调用方看不出来）。
    #   这个文件是排查问题的唯一依据，丢了它等于事后无据可查。
    #   所以：显式 `with`（保证 close/flush）+ 失败记进 `state["log_write_errors"]`
    #   （面板 `/api/state` 能看到），并原样打给 stdout。
    try:
        with (LOG_DIR / "web_run.log").open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception as exc:
        err = f"{datetime.now().strftime('%H:%M:%S')} {type(exc).__name__}: {exc}"
        errs = state.setdefault("log_write_errors", [])
        errs.append(err[:200])
        del errs[:-20]                      # 只留最近 20 条
        try:
            print(f"⚠️ 日志写文件失败：{err}", flush=True)
        except Exception:
            pass

def _paper_profile():
    """Current paper profile: explicit template selection wins over a stale paper."""
    from lib.paper_profile import active_profile
    return active_profile(ROOT)


def _paper_language():
    from lib.paper_profile import active_language
    return active_language(ROOT)


def _paper_page_limit(default=30):
    # Read the active profile's policy first: a just-switched English template
    # must not inherit the stale CUMCM 30-page budget.
    rel = str(_paper_profile().get("publication") or "").strip()
    if rel:
        try:
            value = json.loads((ROOT / rel).read_text(encoding="utf-8-sig")).get("max_counted_pages")
            if isinstance(value, int) and value > 0:
                return value
        except (OSError, ValueError, AttributeError):
            pass
    try:
        from lib.publication.checks import load_policy
        value = load_policy(ROOT).get("max_counted_pages")
        if isinstance(value, int) and value > 0:
            return value
    except Exception:
        pass
    return default


def _paper_figure_width(default=160.0):
    value = _paper_profile().get("figure_width_mm")
    if isinstance(value, (int, float)) and value > 0:
        return float(value)
    return default


def _paper_template_id():
    """当前论文模板族：与 `_paper_profile` 同一优先级，再退配置与唯一 roles.json。"""
    tpl = _paper_profile().get("template")
    if isinstance(tpl, str) and tpl.strip():
        return tpl.strip()
    # 前端选中的模板也记在 delivery.local.json；effective_profile 还没写时以它为准。
    try:
        _cfg_tpl = _delivery_config().get("template")
        if _cfg_tpl:
            return _cfg_tpl
    except Exception:
        pass
    found = sorted((ROOT / "skills/9Paper-writing/templates").glob("*/*/roles.json"))
    if len(found) == 1:
        return found[0].parent.relative_to(ROOT / "skills/9Paper-writing/templates").as_posix()
    # Multiple families and no saved selection: keep the historical CUMCM
    # default instead of passing the literal "<template>" to assemble.
    default = ROOT / "skills/9Paper-writing/templates/zh/cumcm-latex/roles.json"
    if default.is_file():
        return "zh/cumcm-latex"
    return None


def _latest_mathproof_baseline():
    """⑩ 的上一版 paper 快照 / 上一轮报告（不依赖 `reports/` 还在不在）。

    回退到 ⑨ 时 `reports/MATH_PROOF_REPORT.md` 会被移进 cache；旧 SKILL 的
    `cache/*_paper` 又早就不是实际路径（实际是 `<产物根>/cache/<时间>/论文撰写/paper`）。
    这段只找路径并注入提示，不读内容；找不到就明确告诉 ⑩ 按首轮走，别让它自己猜。
    """
    try:
        cache = _cache_dir()
    except Exception:  # noqa: BLE001 —— 产物配置坏掉时退回默认产物根
        cache = ROOT / "产物" / "cache"

    def newest(items, *, dirs=False):
        found = []
        for p in items:
            try:
                if (p.is_dir() if dirs else p.is_file()):
                    found.append((p.stat().st_mtime, p))
            except OSError:
                continue
        return max(found, default=(0, None))[1]

    paper = newest(cache.glob("*/论文撰写/paper"), dirs=True)
    report = newest([
        REPORTS / "MATH_PROOF_REPORT.md",
        *cache.glob("*/数学论证门禁/MATH_PROOF_REPORT.md"),
        *(LOG_DIR / "quality" / "feedback").glob("*/*/MATH_PROOF_REPORT.md"),
    ])

    def rel(p):
        if p is None:
            return ""
        try:
            return p.relative_to(ROOT).as_posix()
        except ValueError:
            return str(p)

    return rel(paper), rel(report)


def _current_upstream_reviews():
    if not (ROOT / upstream_review.REVIEW_REL).is_file():
        return []
    try:
        return upstream_review.current_requests(ROOT, _workspace_source_digest() or _source_digest())
    except (OSError, TypeError, ValueError, AttributeError) as exc:
        return [{"status": "UNVERIFIED", "reason": f"上游复核记录无法读取：{exc}"}]


def _record_upstream_review(stage, decision):
    """更新复核记录和终件报告，不参与门禁路由或托管。"""
    sid = stage["id"]
    try:
        if sid == "mathproof" and decision.get("stage") == sid:
            payload = decision.get("upstream_review_requests")
            if payload:
                for issue in upstream_review.register(ROOT, _workspace_source_digest() or _source_digest(), payload):
                    log(f"⑩ {issue}")
        elif sid == "audit" and (ROOT / upstream_review.REVIEW_REL).is_file():
            for issue in upstream_review.apply_audit(ROOT, _workspace_source_digest() or _source_digest()):
                log(f"⑤ {issue}")
        elif sid == "verify" and (ROOT / upstream_review.REVIEW_REL).is_file():
            path = REPORTS / stage["report"]
            text = path.read_text(encoding="utf-8-sig")
            updated = upstream_review.verify_report_text(text, _current_upstream_reviews())
            if updated != text:
                upstream_review.write_verify_report(path, updated)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        log(f"⚠️ 上游复核记录未更新：{exc}")


def prompt_for(stage):
    sid, skill, rep = stage["id"], stage["skill"], stage["report"]
    # ⚠️ pid 是**唯一会变**的东西，所以它必须在提示词**最末尾**。
    #   成本清单核实的 F3 / P1-8：原来 pid 落在这段提示的第 484 字节，于是每个阶段、
    #   每次重启后的前缀缓存全部 miss —— 前缀里只要有一个字节不同，后面几千 token 就不能复用。
    #   挪到尾部之后，前缀（工作区路径 + 阶段 + 技能 + 硬红线）逐字节稳定，只剩尾巴不同。
    #   注意 `ROOT` 也进前缀：换机器/换目录仍会 miss，那是物理必然，不在这里处理。
    base = f"""你在工作区 {ROOT} 执行「NewMathAgent」建模工作流。
阶段链与产物契约见工作区根 AGENTS.md（内核已自动装配进上下文，不必再读一遍）；
阶段清单见 docs/STAGE_CHAIN.md，本阶段必读 docs 见 docs/READING_MAP.md。
再打开 skills/{skill}/SKILL.md，按其全部要求完成「{sid}」阶段。
只做该阶段，不要跳级、不要动其它阶段的产出。完成后按该 SKILL.md 要求写报告。
输入契约（若存在）来自 reports/ 下前序报告；README.md 里有每个报告含义。"""
    # 技能边界：项目自己的阶段技能是 `skills/<name>/SKILL.md` 文件，不是用户级 Skill 工具。
    # 技能边界：项目自己的阶段技能是 `skills/<name>/SKILL.md` 文件，不依赖 CLI 技能发现。
    #   把这条写死进每个阶段，避免“本机恰好装了 scibox-diagram 之类”
    #   时 agent 改走另一套做法（会踩环境依赖坑）。
    base += ("\n\n【技能边界】本阶段的全部做法依据都在工作区 `skills/` 下；"
             "需要某个技能时**直接读 `skills/<name>/SKILL.md`**。"
             "禁止调用、读取或模仿工作区以外的技能，也禁止调用任何项目外 skill。"
             "如果本机没有某个技能，按仓库内对应 SKILL.md 的兜底路径做，不要去找替代技能。")
    # 所有阶段统一硬红线：禁止从 Git 历史恢复用户已删除的归档/历史文件。
    #   这条不是某一个 SKILL 的局部纪律 —— 阶段 agent 可能用 `git show HEAD:...`
    #   把工作区已删掉的旧报告/旧 core.py 捞回来复用，必须由驱动对每个阶段注入。
    base += ("\n\n【硬红线·Git 历史】本阶段**禁止使用任何 git 命令**"
             "（尤其 git show / git log / git cat-file / git ls-tree / git checkout / "
             "git restore / git archive / git diff <rev> / git grep <rev>）。"
             "只能读取当前工作区文件；用户已经删除的归档不得用 git 恢复，"
             "历史版本也不得作为本轮结论、模型结构或探针内核的依据。"
             "需要规范/文献时读 skills/ 与 docs/，不要读 Git 历史。")
    # Workflow 是后台任务，结束回合不会取消它；交卷时还挂着，ZCode 就不会退出。
    #   报告已写完、后台还留着 verify agent 时，阶段会继续空转，日志里只有
    #   每 10 分钟一条「自动延长」。所有阶段统一注入，别只写在 ⑧ 的 SKILL 里。
    base += ("\n\n【后台 Workflow 必须收尾】`Workflow` 工具调用后会在后台继续跑，"
             "**结束回合不会取消它**。如果你用它做交叉复核/验证，必须在写最终报告、输出最终答复"
             "**之前**等它结束（收到完成通知，或 journal 里 `started` 条数 == `result` 条数）；"
             "等不及就显式 `TaskStop` 取消。交卷时还留着后台 Workflow ⇒ ZCode 不会退出；"
             "驱动会在「回合结束 + 报告落盘 + 600 秒没有主 agent 输出」后强制结束进程树并按正常完成收尾，"
             "剩下没回来的复核结果**直接作废**（面板锁存在时不收）。"
             "后台 Agent 子任务同理：要么等它回来，要么显式停掉，不要留给下一轮。")
    if sid == "code":
        base += ("\n\n【图数据契约·交付前自检】本阶段写 `reports/CLAIMS.json`（`studio.save_claims`）"
                 "与 `figures/DATA_MANIFEST.json` v2（`studio.save_data`）后，必须跑 "
                 "`python skills/research-figures/data-figures/scripts/check_spec_claims.py --root . --stage code` "
                 "、`python lib/web/check_claim_data_sufficiency.py --root .` 和 "
                 "`python skills/research-figures/director/check_claim_quality.py --claims reports/CLAIMS.json` 并修到 PASS。"
                 "一条 claim 写一个可证伪的命题，独立命题分别绑定证据；不靠换标点过检查。"
                 "claim 必须有 `claim_type`（12 类）与 `evidence_shape`（11 种）；"
                 "manifest 写 `claims` / `structures` / `fields.roles` / `statistics` / `sources`；"
                 "不写 panels、recipe、layout、宽高、field_mapping 等视觉键。"
                 "claim 里的 p 值必须在 `statistics.test` 登记且不能混用两个口径；"
                 "写「第 1 名/名次」要说明是 π 名次还是交付 AggRank；"
                 "`structures` 只能引用 bundle 里真实存在的字段；"
                 "`min_drawable` 不满足就补数据或降级 claim，不能等到 ⑦ 才发现。"
                 "【派生量口径自检】每条 claim 的 statement/字段单位/statistics.unit 必须写出实际"
                 "分子/分母/变换；凡写「率/比例/占比/均值」，先在 `code/` 里找生成该字段的表达式"
                 "并逐字对照。manifest/CLAIMS/lock 三处一致不等于正确：三处一起把"
                 "「每列最小值细胞占比」写成「列级删失率」也必须在本阶段改掉并重签 lock；"
                 "若代码本身与题意不符，先修代码/重算，不能把错误代码固化成 manifest；"
                 "结果报告里的口径措辞不作数，以代码计算为准，但必须同步 RESULTS_REPORT 里"
                 "同名图数据口径（如 FIG-06）。不要等 ⑤ 的图数据契约复核。"
                 "失败在本阶段修并重签 lock，不要交给 ⑦、也不要等到 ⑧。"
                 "【返修重跑】读当前 gate_decision 的全部 issues（含 soft），并回溯 ⑤/⑥ 回执里"
                 "指向 figures/DATA_MANIFEST.json、CLAIMS、统计口径的 AUD/ADV；能在数据层一次改完的"
                 "全部清掉，不要只修 hard，否则 ⑧ 会继续回退。"
                 "【独立验证图】结果报告里已有、但目前只有表格的独立证据（模型对照/消融/负控制、"
                 "TSTR/生成评价负控制、已算过的敏感性扫描），若现有 manifest 条目没有覆盖同一 claim，"
                 "必须补独立支撑 bundle + claim；不要重复主图证据，也不要为凑图硬造数据。"
                 "补完跑 `check_spec_claims` 与 `check_claim_data_sufficiency`；"
                 "图级判重/混排由 ⑦ 选完编码后跑 `check_figure_mix`。")
    if sid == "code":
        base += ("\n\n【实现保真契约（硬要求）】从 "
                 "`reports/ANALYSIS_MODELING_REPORT.md` 提取每问**会进论文的中心公式/选择规则**，"
                 "写 `reports/IMPLEMENTATION_CONTRACT.json`：每条给 "
                 "`id/problem/label/statement/invariant/check_kind/tolerance/model_anchor`。"
                 "`check_kind` 用 `identity|selection_min|space|scope|equation|inequality|"
                 "threshold_backsub|ranking_consistency|custom`；"
                 "`identity/selection_min/equation/inequality` 必须给正数 `tolerance`，"
                 "`threshold_backsub` 建议附可执行 `backsub_spec`（硬约束表达式与变量映射），"
                 "便于校验器自动复算可行域残差；"
                 "`model_anchor.quote` 必须是建模报告里逐字存在的原文。实现后写 "
                 "`reports/IMPLEMENTATION_EVIDENCE.json`：每条给 "
                 "`code_anchor{file,symbol}`、`probe`（能在当前 code/ 上重跑的 .py）、"
                 "`passed`、`evidence`（实际残差/集合/端点值）、`code_fingerprint`"
                 "（用驱动注入的 code/ 指纹原样抄）。中心公式实现不出来、或与题面/设计矛盾 → "
                 "写 `reports/HANDBACK_REQUEST.md` 回 `analysis`，**不要**用一个“看起来像”的"
                 "公式糊过去。收尾跑 `python lib/web/check_implementation_contract.py --stage code` 到 PASS，"
                 "失败按点名条目修契约、锚点或自检证据。驱动复验并记录代码/契约/证据版本，通过后才交⑤。")
    if sid == "code":
        base += ("\n\n【方法实现说明·事实层】读 `reports/METHODS.json`（② 的方法清单）；"
                 "逐 `method_id` 写 `reports/IMPLEMENTATION_NOTES.json`："
                 "`status` 取 `implemented|equivalent|deviates|not_implemented|added_in_code`，"
                 "前三种及 `added_in_code` 写 `implemented_as` 与 `where`（如 `code/q1.py:solve`），"
                 "`not_implemented` 在 `note` 写原因；若代码新引入 ② 未登记的算法/变换/几何耦合，写进顶层 `added_methods`。"
                 "只写“模型说 X、代码实际 Y”，"
                 "**不写** `draw/skip/merge/integrate/figure_id/target/necessity/"
                 "why_diagram/visual_kind` 等图决策字段 —— "
                 "机理图决策只归 ⑦。`METHODS.json` 不存在时写空 `notes` + "
                 "`no_methods_reason`；存在时必须逐条覆盖。schema 见 "
                 "`skills/7Route-diagram/references/mechanism-decisions.md`。收尾跑 "
                 "`python skills/7Route-diagram/scripts/check_mechanism_decisions.py "
                 "--root . --stage code` 到 PASS。\n\n"
                 "【算力探测与智能优化规程】涉及多进程/GPU 前先跑 "
                 "`python skills/4Coding-and-computation/scripts/detect_compute.py --problem <形态>` 核对并发上限；"
                 "若 ② 选用 MEALPY / GA / PSO / DE / GWO / WOA 等元启发式算法，"
                 "必须按 `skills/metaheuristic-optimization/SKILL.md` 核对版本、编码可行性、评估预算与多种子独立重算。")
    if sid == "code":
        base += ("\n\n【注释风格（硬要求）】参考 EasyRead / MathModelAgent："
                 "注释只解释非显然的“为什么 / 口径 / 单位 / 坑”，不要复述代码。"
                 "**禁止装饰性横幅/分隔线**："
                 "`# --------------------------------------------------------------------------- #`、"
                 "`# ===== 标题 =====`、`# ----- 数据质量 -----`、`/** ... **/` 大块框一律不要；"
                 "文件头只写 1–2 行模块用途，函数/类 docstring 1–3 行说明输入输出与口径，"
                 "不写 ASCII art。**不把事故编年史写进代码**：`20xx-xx` 日期、`事故`、`旧版`、"
                 "`以前`、`曾经`、`之前` 这类历史复盘放 `docs/` 或阶段报告，代码里只留一句"
                 "“这里必须 X，否则 Y”。新写/改动的文件收尾跑 "
                 "`python skills/4Coding-and-computation/scripts/check_comment_style.py "
                 "--root . --strict --files <本轮新写/改动的 code/*.py>`，issues 必须为 0。"
                 "【注释语言随模板】看 `runtime/effective_profile.json` 的 language："
                 "英文模板（APMCM/MCM）的模块/函数 docstring 与 `#` 注释用英文；"
                 "会出现在论文/附录的 `print`、表头、标签字符串也优先英文，"
                 "内部数据键可保留原样；中文模板用中文。只换自然语言，变量名、输出、"
                 "报告字段不变。"
                 "APMCM 附录会收录全部 `code/**/*.py`，所以英文模板收尾检查不要加 "
                 "`--files` 只查本轮改动，要扫整个 `code/`（中文注释会缺字）。"
                 "返修只改点名处，不要为了统一风格重写整份代码。")
    if sid == "code":
        base += ("\n\n【平铺提交件兼容（硬要求）】提交包不带 `skills/`、`lib/`、"
                 "`config/`；`figures_data.py` 这类需要 `studio` / `lib.visualization` / "
                 "`config/visualization.json` 的**可选图数据层工具**必须自降级：顶部 "
                 "`try: import studio` / `except ImportError: studio = None`；`main()` 先取 root，"
                 "`studio is None or not (root/'config'/'visualization.json').is_file()` 时"
                 "**静默 return 0**，再调 `studio.context`。不要伪造假 studio，不要把项目工具"
                 "塞进包，也不要打印一段“缺少什么所以跳过”的说明；数值主链 q1/q2/q3/t0 不受影响。"
                 "`run_all.py` 捕获这个可选层的 ImportError 时同样只记一行或静默跳过，"
                 "不要向用户解释缺少什么。")
    if sid == "code":
        base += ("\n\n【提交包字节码（硬要求）】生成的 `run_all.py` 以及"
                 "用户会直接运行的 `figures_data.py` / `validate_results.py` / `innovation.py`，"
                 "必须在**导入项目模块之前**写 `sys.dont_write_bytecode = True`。否则用户在"
                 "提交包根目录跑一次就会生成 `__pycache__/`，随后 `lib.delivery check` 判"
                 "“根目录出现不该提交的东西”。`其余文件/辅助脚本/` 同样会生成嵌套缓存，"
                 "交付检查会扫。不要靠运行说明让用户手动设环境变量，代码里的这一行才是硬保证。"
                 "\n\n【交付前一键预检】全部产物写完后运行 "
                 "`python skills/4Coding-and-computation/scripts/preflight_code.py --root .` "
                 "一次核对字节码守卫、契约/台账、图数据充分性与注释风格，修到零 FAIL 再收尾。")
    if sid in ("audit", "robustness"):
        base += ("\n\n【图数据充分性归本阶段】`figures/DATA_MANIFEST.json` v2 是 ④ 的图数据契约；"
                 "逐条确认 claim 需要的字段/网格/单位确实在 `figures/data/<id>.npz` 里，"
                 "`structures` / `fields.roles` 与数据一致。缺字段、claim 与数据不符、"
                 "manifest 与 lock 语义不一致 → `implementation_fidelity` 回 ④（冻结前）；"
                 "**不要留给 ⑦ 或 ⑧**：⑦ 只作图，不判数据充分性。"
                 "跑 `check_spec_claims.py --stage audit`、`check_claim_data_sufficiency.py` 与 "
                 "`figure_lock.py verify --no-meta`；三者都要过。")
    if sid == "audit":
        base += ("\n\n【实现保真：本阶段第一必做项（从 ⑩ 前移）】读 "
                 "`reports/IMPLEMENTATION_CONTRACT.json`、`IMPLEMENTATION_EVIDENCE.json` 与建模报告，"
                 "逐条**独立复核**，不得直接采信 ④ 的 `passed/evidence`："
                 "① 先按建模报告每问的中心公式/规则做**覆盖检查**，确认 ④ 没漏登记会进论文的"
                 "关键项；漏项写在 IMPLEMENTATION_AUDIT.json 的 gaps（不要塞进 entries），"
                 "回 ④ 补契约+证据（公式本身错才回 ②）；"
                 "② 自己写独立探针（`_tmp/audit_impl_<id>.py`，先 "
                 "`sys.path.insert(0, 'code')`），在**当前 code/** 上重跑；"
                 "`identity` 重算残差，`selection_min` 与穷举最小集对照，`space` 检查 λ=0/1 端点"
                 "与插值空间，`scope` 检查阈值/拟合范围是否与声明一致，`equation/inequality` "
                 "重算两边或界；③ 每条写 `reports/IMPLEMENTATION_AUDIT.json`："
                 "`verdict`（PASS/FAIL/UNVERIFIED）、`independent_probe`、`evidence`（实际数值）、"
                 "`target`（PASS=none；实现错/证据缺=code；设计公式错/含糊=analysis；"
                 "UNVERIFIED 也要写 code 或 analysis，不能写 none）、`code_fingerprint`；"
                 "④ 结论写进 `RESULT_AUDIT_REPORT.md` 的「实现保真」节；侧车 "
                 "`implementation_fidelity` 必须与 audit 一致：有 FAIL 就 failed + NEEDS_FIX，"
                 "不能写 PASS；⑤ 代码实际表达式与报告公式冲突时，以题面/建模报告为事实基准："
                 "代码错回 ④，公式错回 ②；**不要用改论文措辞掩盖**。收尾跑 "
                 "关键条目（strength=primary/strong）的 PASS 项另列 `probe_inputs` 文件名单。"
                 "交回前跑 `python lib/web/check_implementation_contract.py --stage audit --probe-plan`，"
                 "驱动在阶段结束后运行独立短探针并生成回执。"
                 "`[FINDING]` 是你的审计结论，不是格式错。")
    if sid == "mathproof":
        base += ("\n\n【职责拆分】代码是否实现了设计公式，由 ⑤ 的 "
                 "`reports/IMPLEMENTATION_AUDIT.json` 认证；本阶段**不再重做代码实现审计**。"
                 "先跑 `python lib/web/check_implementation_contract.py --stage mathproof`："
                 "① ⑤ 认证缺失/FAIL/指纹过期 → 这是机械前置，由实现保真地板处理"
                 "（缺失→audit，FAIL/过期→code/analysis）；不要写 implementation/"
                 "task_interpretation 判词（⑩ 只判论文侧，上游根因不归它路由）。"
                 "② 认证 PASS → 逐条把 contract id 写进 `MATH_PROOF_REPORT.md` 的对照表"
                 "（论文位置 / 论文公式与措辞 / ⑤认证 / 判定），再按 SKILL 审论文自己的推导、"
                 "前提、余项与结论范围；③ 论文公式/方法句/定义/数值上界与 ⑤ 认证不一致 → "
                 "NEED_REPAIR 回 `write`；⑩ 不判设计/代码谁错，设计数学归 ③、结果归 ⑤。"
                 "收尾跑 `python lib/web/check_implementation_contract.py --stage mathproof-final`"
                 "（额外验本报告的契约对照表；开工前那次 `--stage mathproof` 只验 ⑤ 认证）。"
                 "【Step 1d 强制全题型执行】无论是否含 Theorem/Proof，一律按 "
                 "`skills/10Math-proof-gate/references/math-exposition-audit.md` 执行 Step 1d："
                 "核查公式-求解器同构（禁空壳公式）、子模型显式定义、符号/单位双向闭环、"
                 "优化/排序目标方向与约束、核心推导留正文、纸笔量级/量纲复算与代码哨兵正文具象核对。")
        _paper_snap, _prev_report = _latest_mathproof_baseline()
        if _paper_snap:
            base += ("\n\n【增量基线（驱动注入，别自己猜路径）】"
                     f"上一版 paper 快照：`{_paper_snap}`；"
                     + (f"上一轮报告：`{_prev_report}`。" if _prev_report else
                        "上一轮报告：未找到（按首轮补全，但仍先用快照 diff）。")
                     + "开工先 diff `paper/`（有 `paper_appendix/` 时一并）列出改动文件/行；"
                     "只重审上轮 flagged 所在小节 + diff 命中行。未变条目直接沿用上轮结论"
                     "与探针结果，不再重跑全套 19 条契约/28 条断言/6 路复核；"
                     "本轮独立复核体总数 ≤2，只对改动/flag 起，不要为未变条目新起 Workflow。")
        else:
            base += ("\n\n【增量基线（驱动注入）】没有找到上一版 paper 快照/上一轮报告 —— "
                     "按首轮全文审计；但先 `ls -dt 产物/cache/*/论文撰写/paper` 与 "
                     "`runtime/quality/feedback/*/*/MATH_PROOF_REPORT.md` 再判定，"
                     "不要因为 `reports/MATH_PROOF_REPORT.md` 不在就误判成首轮。")
    if sid == "mathproof" and _paper_language() == "en":
        base += ("\n\n【English proof mode】论文正文是英文；强声称扫描用英文模式"
                 "（Theorem/Proposition/Proof/we prove/exact/orthogonal/unbiased 等），"
                 "报告仍用中文。不要把中文证明模板句当成论文原文。")
    if sid == "cross" and _paper_language() == "en":
        base += ("\n\n【English cross-check mode】英文模板的 Summary 在 "
                 "`paper/blocks/summary.tex`；`paper_appendix/` 只在存在时查，MCM 无独立附录。"
                 "符号/数值/图题核对仍按 `paper/` 的实际文件，不套中文“问题二/三”章节名。")
    if sid == "fix":
        base += ("\n\n【返修边界】本阶段是**执行器**，不是复审：⑪/⑫/⑮ 已经独立判过，"
                 "**不得 spawn Agent/Workflow 做自证、对抗复核或 post-edit audit**。"
                 "判词真实性只用一次 grep/diff/读原文核对；不属实写 not_reproduced，"
                 "模型/数值/实现类写 out_of_scope，都不改稿。"
                 "每条 claim 先做判词三对照：读命中句前后文 + 题面/模型/结果"
                 "（`request/problem.md`、`ANALYSIS_MODELING_REPORT.md`、"
                 "`PROBLEM_CONTRACT.json`、`RESULTS_REPORT.md`）；建议与题面/模型相反 "
                 "→ not_reproduced，要求改模型/数值/结论 → out_of_scope。"
                 "批量改完再编译（`paper/` 两遍；"
                 "有 `paper_appendix/` 才再编两遍），不要每改一条就 xelatex；页数上限读 "
                 "`paper/structure.json.publication`，不要套 CUMCM 的 30 页；涨了按 SKILL 压或交 ⑭，"
                 "不要用再开复核体找压缩点。")
        # 交接单必须写进 prompt：⑬ 的 SKILL 以 ⑫ 为主，但驱动现在也会把 ⑪/⑮ 的判词
        # 交给它。不指名来源，agent 会去读 RUBRIC_REVIEW.md（可能早已 PASS/不是当前版本），
        # 而真正要处置的 CROSS/VERIFY 判词一条都没看 —— 或者拿错报告去复核。
        _src = str(state.get("fix_loop_return") or "")
        _src_stage = next((s for s in STAGES if s["id"] == _src), None)
        _ids = [str(x) for x in (state.get("fix_required") or []) if str(x).strip()]
        if _src_stage is not None:
            base += (f"\n\n【本轮交接单（驱动注入，判词来源以此为准）】本阶段由"
                     f"「{_src_stage['name']}」把判词交下来，判词原文在 "
                     f"`reports/{_src_stage['report']}` 及其 `.verdict.json`。"
                     f"上一轮点名要你处置的 id："
                     + ("、".join(_ids) if _ids else "（裁决里的 issues，没记到具体 id）")
                     + "。只按这份交接裁决逐条处置；**不要把其它门禁的报告当成本轮判词来源**"
                       "（⑫ 的 RUBRIC_REVIEW 只有在交接方就是 ⑫ 时才读）。"
                       "改完由驱动跳回该门禁复评；不要自己改裁决侧车。")
        else:
            base += ("\n\n【本轮交接单（驱动注入）】本轮没有门禁交接单（或交接方已丢弃）—— "
                     "按 SKILL 读 ⑫ 的 `reports/RUBRIC_REVIEW.md` 与 "
                     "`RUBRIC_REVIEW.verdict.json` 里的 must/fatal 判词处置。")
    if sid == "drawio":
        base += ("\n\n【图导演链·硬顺序】先读 ④ 已写的 `reports/CLAIMS.json`、"
                 "`figures/DATA_MANIFEST.json` 的 claim 与 `reports/FIGURE_TASKS.md`（不重写 CLAIMS）："
                 "每条 claim 一个命题，"
                 "`claim_type` 取 trend/spatial_structure/distribution_shift/contrast/ranking/"
                 "composition/relationship/response_surface/threshold_event/sensitivity/"
                 "convergence/mechanism，"
                 "`evidence_refs` 指向 bundle 字段或 results，`falsifier` 写可证伪条件；"
                 "schema 见 `skills/research-figures/PHASE1C_CONTRACT.md`。写 figure_map 前先跑 "
                 "`python skills/research-figures/director/recommend_panels.py --claims reports/CLAIMS.json "
                 "--out reports/panel_candidates.json --shortlist-out reports/panel_shortlist.json --quiet`。"
                 "先读 `reports/panel_shortlist.json`，从试绑通过的 atlas、bundle、fields、field_map 选一项，"
                 "先做一张小样，再展开各 claim 的备选。短名单为空或画法不合适再查完整池的该条 claim。"
                 "hero 默认选 "
                 "`applicable=\"hero\"` 的候选（跨级要写 `hero_exception`）；有合适 `support` 级候选时优先配一个，"
                 "不要拿 hero 级模板硬当 support；保持家族和模板多样；候选池不是 figure_map，"
                 "**不要手填模板**。再写 "
                 "`reports/figure_map.json`：按 claim 分组，figure 写 "
                 "`figure_id/figure_level/primary_claim/supporting_claim_ids/width_mm/height_mm/"
                 "absorbed_bundles`，panel 写 `panel_id/role/claim_id/atlas/bundle/fields/field_map/why`。"
                 "先用 check_figure_map.py 试绑，随即在 DRAWIO_REPORT.md 落已确认的选型和几何决策。再跑 "
                 "`python skills/research-figures/director/plan_colors.py --root . --map reports/figure_map.json`，"
                 "保留同题已有配色，再跑 "
                 "`python skills/research-figures/director/build_specs.py --claims reports/CLAIMS.json "
                 "--map reports/figure_map.json --out figures/spec`，再跑 "
                 "`python skills/research-figures/director/build_panel_plan.py --claims reports/CLAIMS.json "
                 "--map reports/figure_map.json --out reports/panel_plan.json`。"
                 "figure_map 用 `layout.mode` 声明版式（single/side_by_side/stack）；"
                 "stack 由生成器按模板 axes_rect 对齐上下排 axes 左右边，不要手改 panel_plan。"
                 "写 `reports/VISUAL_REVIEW.md`（可先跑 "
                 "`python skills/research-figures/director/build_visual_review.py --map reports/figure_map.json "
                 "--plan reports/panel_plan.json --out reports/VISUAL_REVIEW.md` 生成骨架，再把 "
                 "`_待填_` 全部换成具体理由）；有 scene 面板时骨架会自动生成 `## 设计检查` 表"
                 "（渲染前编译+审计），不要手改，改过 scene/rect 后用 `--refresh-design` "
                 "只刷新该节；跑 "
                 "`python skills/research-figures/director/check_visual_repetition.py --map reports/figure_map.json "
                 "--plan reports/panel_plan.json`，重复的视觉家族在图 `why_repeated` 写理由，"
                 "重复布局写 `layout_exception`。⑧ 的 `director/gate.py` 会检查 panel_plan 与 "
                 "VISUAL_REVIEW。**figure_map 必须在 spec 之前**；"
                 "没有 figure_map 归属的 spec 不许存在（build_specs 会报错，⑧ 的 "
                 "`director/gate.py` 也会打回）；盘上遗留的旧 bundle 名 spec 要先删除或迁移到新 "
                 "figure_id，不能留成 orphan。"
                 "【视觉编码权·硬要求】`figures/DATA_MANIFEST.json` v2 + `reports/CLAIMS.json` 是 "
                 "④ 交的数据与事实契约；`reports/figure_map.json` 与 `figures/spec/*.json` 是"
                 "**本阶段的产物**。面板只能从 `reports/panel_candidates.json` 的候选池选；"
                 "hero 必须落在 primary_claim 的首发家族（否则写 `hero_exception`），主图写 "
                 "`alternatives`（≥2 个不同家族 + 淘汰理由）。"
                 "spec 带 `bundle` + `field_map`，用 `director/render_panels.py::render_bound` 渲染。"
                 "不许改 manifest 的 claims/structures/fields/statistics、`reports/CLAIMS.json`、"
                 "lock。**支撑图走 `composite_plan` v2**：在 `figures/composite_plan.json` 写 "
                 "`schema_version: 2` 的 `composites`，每张 1–4 个面板（面板可来自不同 bundle，"
                 "写 `bundle/recipe/fields/field_mapping/options/axes_mm`，并写 `absorbed`），"
                 "跑 `render_composites.py` 渲这份计划；没有 v2 计划时不生成合成图，"
                 "不存在固定图库。超过 4 个面板会被拒绝，多出的证据另起一张。"
                 "**排版默认参考视觉重量**："
                 "线/柱/点/哑铃可 4 个挤一张；场图、矩阵、3D、瀑布建议一张只放 1 个并占大块"
                 "（面积 ≥28% 画布，宽或高 ≥50%），最多再配 2 个轻面板；云雨算轻面板，建议 ≤3 个面板；"
                 "3D 响应面用 quantity=response_surface（coolwarm）。以上排版/配比/数量只是"
                 "默认参考，实际由你按 claim 和版面决定，目标是美观、种类多、颜色协调；"
                 "画面尽量填满，不要留大片空白。缺 bundle/字段的合成图会跳过并点名，"
                 "不要为了凑图改数据。图库覆盖不到的 claim 先判断能否用 Scene IR："
                 "在 figure_map 面板写 `atlas:\"custom:scene\"` + `scene:{...}`（对象+关系，"
                 "不写像素），先跑 `python skills/research-figures/director/check_scene.py "
                 "--scene <file> --width-mm <面板宽>`；预设与机制 schematic 都不贴合时才自写，"
                 "并写 `off_pool_reason`，写法见 `skills/research-figures/director/scenes/README.md`。"
                 "只有 Scene IR 也表达不了时才在 `figures/make_figures.py` 的 custom "
                 "分支里用 `studio`/`charts` 直接画，spec 只锁语义。"
                 "**数据充分性不归本阶段判**：claim 需要的字段/网格是否真的存在"
                 "由 ⑤/⑥ 审计；锁报 `[lock:data]` 或 manifest 与锁不一致时，停止数据图渲染并在 "
                 "`DRAWIO_REPORT.md` 记账，不要写 HANDBACK_REQUEST，也不要从 `code/outputs` 另取数据。"
                 "\n\n【主图·按 figure_map 生成】每问主图不再是独立 plate 脚本："
                 "`reports/figure_map.json` 的每个 main figure 由 1–4 个 atlas 面板组成，"
                 "hero 面板承担该问主 claim；面板只能从 `reports/panel_candidates.json` 的候选池选，"
                 "池外要写 `off_pool_reason`。在 `figures/make_figures.py` 里用 "
                 "`director/render_panels.py::render_bound`（spec 带 `bundle` + `field_map`）"
                 "或 `render`（面板已带 `data`）按 spec 的 panels 渲染，面板 `rect_mm` 取 "
                 "`reports/panel_plan.json`（由 `director/build_panel_plan.py` 生成），"
                 "不要另写 plate 脚本。"
                 "画布默认 160×100 mm，内容多时最高 120 mm；超了先拆面板/拆图。"
                 "所有图保存前调 `director/page.py::assert_fit(width,height)`"
                 "（A4 210×297 mm；CUMCM 正文内容框 163.2×259.3 mm，英文模板按 "
                 "`figure_width_mm`/`page.py::body_mm` 的实际版心），超框直接报错。"
                 "图内语言=模板语言（`reports/FIGURE_CONTEXT.json`；例如 CUMCM 当前模板解析为中文），"
                 "不要硬写中文或中文字体；图内只写面板短描述（如「三时刻截面」）；"
                 "3 个及以上且 claim/字段不同的多面板图按顺序用大写 A/B/C… 角标；2 个并排对比或同 claim 同字段不加字母；"
                 "保存前 `figure_text_guard` 会拦截整图标题、小写 a/b/c 面板字母、`Panel a: …` 说明句和来源脚注。"
                 "面板的 role/why/atlas 必须写进 figure_map；⑧ 的 `director/gate.py` 会查 "
                 "claim 覆盖、panel role、重复证据和 spec 归属。只重画数据图、没有 figure_map "
                 "的 ⑦ 会被 ⑧ 的机械地板打回。"
                 "【图级判重与混排·硬要求】" + _figure_policy_text() +
                 "【sci-box 部件拼接】模板不是整张用或整张不用：只适配一个面板时，"
                 "就把那个面板（05 拆半小提琴 / 08 半小提琴 / 10 云雨+箱线 / 07 3D 面）"
                 "与本题的场图/折线拼成一张，不适配的部件（相关矩阵/分组树/ROC/Taylor）不画。"
                 "每个面板仍要写清 claim/字段/口径，不能借模板造假统计。"
                 "【图内标题】正式标题交 ⑨ 的 LaTeX caption；需要一句 claim 补充时用 6–7 pt 常规字，"
                 "放在图内空位/中间/下边，顶部留给标题、不要加粗、不要做成 header。"
                 "【技术路线图·构图自己设计】flow1/flow2 是**语法参考**（输入带 → 共用模型 → "
                 "条件菱形 → 各问支链 → 结果文档/胶囊），不是要逐像素复刻的底图；每题的输入、真实"
                 "分支、支链数量和结果都不同，按本题证据链自己排。先修排版再谈字号：不许有悬空节点、"
                 "缺入口的支链、只有单出口的菱形、没有「是/否」标签的菱形出口、箭头悬空；"
                 "输入母线要画成汇流大括号（卡底下方一条横线 + 每卡一条可见短引线 + 中点一根主干），"
                 "不要贴着卡底变成下划线；主干直接穿过容器虚线边是允许的，不要为它开白口或分段。"
                 "框间距要够长，箭头头不能吃掉箭杆（否则只剩三角形，check_layout --flow 会判 FAIL）。"
                 "`scripts/flow1_roadmap.py` 只是示例（2026A）的一份参考实现，节点数量/顺序/列数不能当填空模板；"
                 "先在 `reports/ROADMAP_DESIGN.md` 写本题的问数、真实分支、支链步数和结果文档数，"
                 "再按它重排/另写。导出前必须跑 "
                 "`python skills/research-figures/diagrams/scripts/check_layout.py figures/fig_roadmap.drawio --flow`"
                 "（0 FAIL）；⑧ 会把这个检查当机械地板。**按一页 A4 的宽高比设计**"
                 "（W:H≈0.68–0.71；160 mm 宽时高约 226 mm），不要画成 0.59 的窄长条；"
                 "宽度不够先加宽列/横向间距，不要只往下堆框。不要只把画布放大来掩盖拥挤。"
                 "【几何图】按需画，记录各图回答的问题。同一模型回答同一问题时合并；要解释整体、"
                 "局部边界、剖面或参数化等不同问题时，同一模型可以拆成多张。不同模型分开；无几何关系可为零张。"
                 "图 id 用本题 manifest 的登记。二维截面与尺寸关系用等比例矢量图。物理立体图查看 "
                 "`docs/GEOMETRY.md` 的选型与自检，每张用 180 mm 多视角画布，按正文 163.2 mm 置入检查字号。"
                 "仅物理立体图逐张跑 `qa_physical3d.py`，合并写 `reports/FIG_GEOMETRY_3D_QA.json`（ok=true）。"
                 "仅真正重复或已被替换的图移除 PDF/SVG/PNG/scene.json 和 manifest 登记。"
                 "【图计划·硬要求】所有图登记/复核完后，跑 "
                 "`python skills/7Route-diagram/scripts/build_figure_plan.py --root . --write` "
                 "生成 `reports/FIGURE_PLAN.md` 初稿；**若它已存在（返修轮），必须加 `--force` "
                 "重建**——旧计划的 `absorbed_by`/尺寸会过期，不能直接沿用。再按实际复核结果修 "
                 "`章节`/`放置`/`备注`；"
                 "表头必须是 `| id | 类型 | claim | 放置 | 章节 | 尺寸 | body_must | absorbed_by | 备注 |`。"
                 "路线图、每问主图（数据图或可选综合图）、题意/几何示意图 `body_must=true`，永远不能放附录；"
                 "被 figure_map 吸收的 spec 也要一行（`absorbed_by` 指向承载图，`尺寸=—`），"
                 "不要把它的 PDF 再插进论文；**只有全部 panel 都被主图/合成图覆盖的 spec 才能 "
                 "absorbed_by**，部分重复的 spec 要保留其余 panel、继续渲染。跑 "
                 "`python skills/7Route-diagram/scripts/check_figure_plan.py --root . --stage drawio` "
                 "直到 PASS；⑧ 的机械地板也会跑它。`reports/FIGURE_TASKS.md` 是 ④ 的任务清单，"
                 "只读不写。")
    if sid == "drawio" and _paper_language() == "en":
        base += (f"\n\n【English figure width】当前英文模板的正文图宽上限是 "
                 f"{_paper_figure_width():.1f} mm（见 `paper/structure.json.figure_width_mm`），"
                 "不要沿用 CUMCM 的 160 mm 默认值；半栏约一半。图内文字必须英文，"
                 "使用 `labels.en.json` / `FIGURE_CONTEXT.json` / `FIGURE_LABELS.json:labels_en`，"
                 "不要用中文标签或事后改图像素。保存前按同一宽度调用 "
                 "`director/page.py::assert_fit(width, height, root)`。")
    if sid == "drawio":
        base += ("\n\n【方法清单与机理图·单一决策点】先读 `reports/METHODS.json`（② 的方法事实）"
                 "与 `reports/IMPLEMENTATION_NOTES.json`（④ 的实际实现差异）；缺 METHODS 时"
                 "从 `ANALYSIS_MODELING_REPORT.md` 补提，并在 inventory 的 "
                 "`source_status.methods=fallback_extracted` + `fallback_reason` 记明。"
                 "写 `reports/METHOD_INVENTORY.json`（只合并事实，**不写决策**）和 "
                 "`reports/MECHANISM_DECISIONS.json`（**唯一** draw/integrate/merge/skip 决策）："
                 "每个 `method_id` 恰好一条，`decision` 取 `draw` / `integrate:<figure_id>` / "
                 "`merge:<figure_id>` / `skip:<reason>`。无配额，0 张图合法；但 "
                 "`necessity=low` 不得出图，`draw` 必须给 `figure_id/view/question/answers/"
                 "complements/loss_if_skipped/claim/necessity/why_diagram/visual_kind`，"
                 "并进 `FIGURE_PLAN.md` + `figures/manifest.json`；`integrate` 目标必须是"
                 "正文数据图且在 figure_map/spec 里真有 `role=mechanism`/`role=inset`/"
                 "`custom:scene`/`mechanism_inset` 面板，"
                 "写 `where_in_figure`；`merge` 目标必须在正文；draw/integrate/merge 目标都不能是 "
                 "`absorbed_by` 的非独立 spec，也不能 `included=false`；"
                 "`skip` 写清不画代价（≥8 字）。"
                 "已有几何/机理图必须在 inventory 里有对应方法并写 `draw`，不能留无主图；"
                 "② 清单漏了它时，inventory 用 `source_status.methods=supplemented` + "
                 "`fallback_reason` 补一条，source 含 `reports/DRAWIO_REPORT.md`。"
                 "`DRAWIO_REPORT.md` 的几何/机理表或非数据图示清单是同一轮的人读视图："
                 "draw 记录必须与 JSON 对齐。"
                 "不要等 ②/④ 做图决策，也不要在 ②/④ 写 draw/skip。schema、字段与决策规则见 "
                 "`skills/7Route-diagram/references/mechanism-decisions.md`。收尾跑 "
                 "`python skills/7Route-diagram/scripts/check_mechanism_decisions.py "
                 "--root . --stage drawio` 和 "
                 "`python skills/7Route-diagram/scripts/check_geometry_decisions.py --root .` "
                 "到 PASS。")
    if sid == "figreview":
        base += ("\n\n【director 机械地板】驱动会跑 `python skills/research-figures/director/gate.py .`："
                 "查 `reports/CLAIMS.json` + `reports/figure_map.json` 的 claim 覆盖、每面板一个 role、"
                 "`(claim_id, atlas, fields)` 重复证据、`reports/panel_plan.json` 的 rect/布局签名、"
                 "`reports/VISUAL_REVIEW.md` 的每图理由，以及 `figures/spec/*.json` 的 figure_map 归属。"
                 "两份文件都没有 = legacy 工作区直接跳过；只有一份或 panel_plan/VISUAL_REVIEW 缺失 = 硬失败。"
                 "同时跑 `check_figure_plan.py`，其中包含 `check_mechanism_decisions.py`："
                 "有 `METHODS.json`/`METHOD_INVENTORY.json`/`MECHANISM_DECISIONS.json` 时，⑦ 的每方法 "
                 "draw/integrate/merge/skip 必须覆盖完整；draw 进计划/manifest，"
                 "integrate 目标必须有 mechanism 面板，skip 必须写代价。"
                 "`check_visual_repetition.py` 只做软统计，重复家族/布局要在 figure_map 写 `why_repeated`、"
                 "panel_plan 写 `layout_exception`。"
                 "【数据契约·不是 ⑧ 的判据】manifest 的 claims/structures/fields/statistics、"
                 "bundle/lock 问题**不判 FAIL、不路由**：写 `reports/KNOWN_DATA_ISSUES.json`，"
                 "严重到影响主 claim 时该图 `withheld`（不进论文）。只有图面/画法问题写 "
                 "`category: diagram`、`target: drawio`。`spec` 的 claim/statistics 与 manifest "
                 "不一致属于 ⑦ 的图面问题，写 `diagram` 交 ⑦，不要写成数据问题。"
                 "冻结后没有 ⑧→⑤ 的边；数据层问题由用户收尾时决定是否开新一轮。")
    if sid == "robustness":
        base += ("\n\n【子 agent 并发硬上限】同时最多 3 个；超过的排队，等前一批收齐再开下一批，"
                 "不要按「结论 × 扰动」一次开一排。每批开之前查可用内存（PowerShell："
                 "`[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)`）："
                 "小于 2 GB 只开 1 个，2–4 GB 最多 2 个，4 GB 以上才用 3 个；内存不足宁可顺序跑。"
                 "子 agent 只写 `_tmp/robust/<lens>/`，主 agent 串行收口后再开下一批；用 Workflow 时"
                 "同样分批 pipeline，不要一次 parallel 铺十几路。")
        base += ("\n\n【⑥交付】本题有图数据交接时，写完本轮稳健性产物后运行 "
                 "`python lib/web/check_robustness_handoff.py --root . --write`。"
                 "该命令核验本轮证据、声明充分性和派生视图，通过后签署 `DATA_FREEZE.json`。"
                 "按报错补本轮产物；先复用已保存的数值结果，不默认重跑主求解器。")
    if sid == "write":
        base += ("\n\n【图计划·先扣图面】先读 `reports/FIGURE_PLAN.md`（⑦ 定稿）与 "
                 "`figures/manifest.json`：`body_must=true` 的图**必须进正文、不能进附录**；"
                 "`absorbed_by` 非 `—` 的 spec 不单独插入；`body_must=false` 的可选图正文/附录都可以，"
                 "`placement` 只是推荐位置，不能同一张图两边各放一次。在 `reports/WRITING_PLAN.md` "
                 "写「图面预算」：表头必须有 `正文承载` 列，按你实际放正文的图取 Σ(W×H)，按当前"
                 "模板版心折页（CUMCM 163.2×259.3 mm；英文模板按 `figure_width_mm` 与实际版心，"
                 f"当前图宽 {_paper_figure_width():.1f} mm），先从 {_paper_page_limit()} 个计页"
                 "扣掉，再分配文字额度。附录图的 `正文承载` "
                 "填 `正文句：<章节>｜<正文原句>`、`正文图：<正文图 id>`、`正文表：<表号>` 或 "
                 "`细节补充：<章节>`；claim 含限制性结论（不能把/不能当作/不能宣称/不能据此/"
                 "不能作/不足/方向相反/未达/失效/不可识别/"
                 "不成立/负结果/代价/偏离/未通过/失败）时，**必须用 `正文句` 且原句逐字在正文**，"
                 "不能只写细节补充；不要求每张附录图都搬进正文。缺计划或计划与 manifest 对不上，"
                 "写 `reports/HANDBACK_REQUEST.md` 交回 ⑦，不要自己猜。写完跑 "
                 "`python skills/7Route-diagram/scripts/check_figure_plan.py --root . --stage write`。")
    if sid == "write":
        base += ("\n\n【主方法冷读】按⑨步骤 6.5，只凭正文先复述各问决定主答案的规则，"
                 "用一个小输入核对输出，再与⑤认证的规则对照。只补影响读者判断的段落。")
        base += ("\n\n【行文硬规矩】①摘要写方法/结果/结论，**保留主结果必要条件、适用范围及观测/预测性质**；"
                 "不罗列内部流程瑕疵或笼统不足，未证明的结论不得写成成功；严禁在摘要或正文插入 AI 模型润色脚注；"
                 "②正文、图注、表题与表格单元格**不写审计型或长解释型括号**"
                 "（`（主）`、`（对照档）`、`（平均…）` 等；允许 `（a）`/`（b）`、短范围与短交叉引用）；"
                 "③正文段落**不用 `\\paragraph{}`/`\\subparagraph{}` 段首标签**，直接进入内容；"
                 "④正文**不写内部流程/台账话语**（`登记表`、`只读`、`存储底数`、`transform_base`、"
                 "`工作流`/`pipeline`、`台账`、`创新台账`、`未跑项`、`不宣称创新`、`结果契约`、`负控制`、"
                 "`L0约定`、`U5`、`未达要求`、`软判据`、`硬判据`、`预注册`、`预先声明`、`主口径`、"
                 "`审计`、`门禁`、`回执`、`关卡`、`同源`、`判合规`、`缺陷合规`、`不合规`、`检出限合规`、"
                 "`套绝对阈值`），可用正常数学词（`判据`、`门槛`、`有效位`、`覆盖区间`、`代价为`）与"
                 "实际求解器名（`Gurobi`/`SciPy`）；"
                 "承载结论的正文段突出主指标、关键差值或区间与关键方法名；"
                 "不设固定处数、数字或方向词配额，不要求逐个数字段落加粗；"
                 "有数值结果但完全没有结果数字强调时须补充重点，表格、图注、条目标签不能代替正文。"
                 "用 `\\ResultValue{...}` 时主指标写成 `\\textbf{\\ResultValue{...}}`；"
                 "摘要每问主数字继续加粗。⑥正文**不写模板/内部表清单**（`空白模板`、`已填写`、"
                 "`标准化评分表`、`主表`、`阈值表`、`描述符表`、`校准参考表`）；正常数据溯源（如附件文件名）可写。"
                 "写完全文跑 `python lib/web/check_skeleton.py`，这几类必须 PASS。")
        base += ("\n\n【数学表达与叙事弧】遵循 `skills/9Paper-writing/references/contest-writing-profiles.md` "
                 "的国赛/美赛内容档：公式-求解器同构（禁空壳公式）、点名子模型全给显式定义、"
                 "优化/排序写明 `\\min/\\max` 与 `s.t.` 约束、预处理具象点名代码处理过的原始异常值、"
                 "提倡渐进式建模与三层结果解读、§7 建设性缺点一对一配对具体技术改进与迁移边界。")
    if sid == "write":
        base += ("\n\n【正文边界】只写模型、结果、验证与重要限制；不写题目/附件的数据覆盖说明、"
                 "项目交付/门禁/图登记/披露话术。若存在 `reports/_KNOWN_WRITING_RESIDUALS.md`，"
                 "只写影响结论或适用范围的重要项；小问题、图登记与交付类问题不写。")
        base += ("\n\n【返修轮边界】若本阶段是带回执的返修轮（提示/feedback 里有 "
                 "⑩/⑪/⑫ 判词），**跳过 6.5 的 claims/format 两个审稿子 agent**：只按回执逐条落地、"
                 "一次 diff/引用核对、批量改完再编译；不要把“首写审稿面板”当返修默认。"
                 "返修轮开面板会重复门禁已做的审查，只会拖慢。")
    if sid == "write":
        base += ("\n\n【公式来源·实现保真】写中心公式/选择规则前，读 "
                 "`reports/IMPLEMENTATION_CONTRACT.json` 与 "
                 "`reports/IMPLEMENTATION_AUDIT.json`：论文里的公式/规则必须逐条对齐 ⑤ 已认证的"
                 "条目（PASS），不得把 FAIL/UNVERIFIED 的条目写成已成立结论；论文措辞与 "
                 "⑤ 认证的代码/设计不一致时，⑩ 会按 NEED_REPAIR 回 ⑨。需要新公式/改公式 → "
                 "写 `reports/HANDBACK_REQUEST.md` 回 `audit` 或 `analysis`，不要自创一个"
                 "“论文里好看”的式子。")
    if sid == "write" and _paper_language() == "en":
        base += ("\n\n【English paper mode】本阶段输出英文论文；`reports/**` 继续中文，"
                 "不要把中文报告/图计划整段抄进论文。先读 `skills/9Paper-writing/references/english-writing.md`。"
                 "论文标题、Summary/Abstract、关键词、章节、表头/每个表格单元格/表注、"
                 "图注/表题、正文和参考文献全部英文；方法名/模型名/单位/符号可保留拉丁写法。"
                 "图内文字归 ⑦（`labels.en.json`、`FIGURE_CONTEXT.json`、`FIGURE_LABELS.json:labels_en`），"
                 "⑨ 不手改渲染图；题注由 ⑨ 用英文写。"
                 "按两遍写：先从中文 reports 生成语言中立的章节/claim/数值/图表计划，再写英文 LaTeX；"
                 "不要先写中文论文再整篇翻译。先跑 `python -m lib.paper_content scaffold --root .`"
                 "生成 `reports/PAPER_CONTENT_PLAN.json`（section/claim/result/figure/table/moves，"
                 "语言中立）；核对每个 primary claim 有落点后，把 `status` 改成 `final`。"
                 "术语先跑 `python -m lib.paper_content terms --root .`（只从英文 Notations 与 "
                 "`DATA_MANIFEST` 字段/单位补候选，手写优先，不翻译）；输出里的 `unresolved` "
                 "是核对清单：按 `reports/` 的实际含义和学科惯用英文名直接生成，外部依据记 "
                 "`source`，不逐字直译，也不要因生成器没识别就空着；再按 "
                 "`reports/PAPER_TERMS.json`（id -> English，不是翻译表）统一。"
                 "页数与摘要填充率按 `paper/structure.json.publication` 的 policy。"
                 "MCM 的 `Report on Use of AI` 用英文写在论文末尾：事实源 `reports/AI_TOOL_USAGE.json`，"
                 "块 `paper/blocks/ai_report.tex` 必须以 `\\aireport` 开始，逐项写工具/用途/query/output/人工核验，"
                 "内容写工具与核验信息，位置在 References/附录之后且不计 25 页；"
                 "APMCM 的 AI 声明写在独立英文 AI 使用说明 "
                 "`<problem><team>ai.pdf`（`make_ai_tools_pdf.py --language en`，事实源同一 JSON），"
                 "放在提交件根并由清单声明；MCM 的 AI 报告在论文块内。"
                 "APMCM 的 Control Sheet 由用户自行找表、签字和上传；"
                 "提交件根分 `支撑材料/` 与 `原始数据/`，清单声明实际交付的文件。"
                 "写完跑 `python -m lib.paper_content check --root .` "
                 "与 `python lib/web/check_skeleton.py`，英文正文/表格/图注出现 CJK、计划仍为 "
                 "scaffold、或图语言契约仍为中文会被判失败。"
                 "\n\n")
    if sid == "format":
        base += ("\n\n【图计划·保正文主图】读 `reports/FIGURE_PLAN.md`：`body_must=true` 的图"
                 "（路线图/每问主图/题意示意）**禁止**迁附录；正文超页时可以迁 `body_must=false` "
                 "的可选图，`placement` 只是推荐位置。迁完跑 "
                 "`python skills/7Route-diagram/scripts/check_figure_plan.py --root . --stage format`，"
                 "并确认同一张图没有正文/附录各放一次。")
        # ⑭ 反复跑 `python -m lib.delivery check` 时，清单里声明了 ⑯ 才产出的 demo.html
        # ⇒ 每次都报「demo.html 不在产物里」，反复触发「延长」。
        # SKILL 已写“不要当对账判据”，这里再由驱动钉死命令层。
        base += ("\n\n【不要跑整包 delivery check（硬要求）】本阶段**不要**运行 "
                 "`python -m lib.delivery check` / `report` / `package`：清单声明了 "
                 "`demo.html`，而它要等链尾 ⑯ 才产出；链中途这三条命令必然报"
                 "「清单声明了 'demo.html'，但产物里没有」——那是**时序、不是缺件**。"
                 "本阶段只按 `reports/SUBMISSION_MANIFEST.json` ↔ 工作区盘面 ↔ 正文末页清单表"
                 "三方对账；打包由驱动在每个阶段收尾统一做，链尾 `final=True` 才严格 check。"
                 "**绝不许**为了让它变绿去删清单里的 demo.html 行。")
    if sid == "format" and _paper_language() == "en":
        base += ("\n\n【English format mode】英文模板的正文工程是 `paper/`；APMCM 默认在正文 PDF"
                 "末尾启用 appendix 角色，顺序固定为 A.1 Interactive Demo（demo 截图）→ "
                 "A.2 Supplementary Figures → A.3 Supplementary Tables → "
                 "A.4 Software and Source Code → A.5 Source Code Listings；"
                 "只有显式关掉该角色时才编独立英文 `paper_appendix/`（存在才编）；"
                 "英文模板按自己的附录工程组织。APMCM 生成独立**英文** AI 使用说明 "
                 "`<problem><team>ai.pdf`；CUMCM 的 `AI工具使用详情.pdf` 为中文；"
                 "MCM 的 AI 报告在 `paper/` 内；APMCM 的"
                 "Control Sheet 与 `fj.zip` 由用户自行处理；提交件根分 `支撑材料/`"
                 "（代码、结果、图表数据、demo、运行说明）与 `原始数据/`（题目附件）。"
                 "页数/纸面按 `paper/structure.json.publication`，图宽按 "
                 "`figure_width_mm`，按英文模板口径。图内文字、表头/单元格、图注/表题"
                 "用英文；中文写在 `reports/` 与注释里。")
        if _paper_template_id() == "en/apmcm-latex":
            base += ("APMCM 编译前先跑 `python -m lib.paper_structure code-listings "
                     "--root . --out paper`，让附录 `code-listings.tex` 与当前 `code/**/*.py` "
                     "一致；再编译两遍。")
        base += "\n\n"
    if sid == "write" and (REPORTS / "RESULT_AUDIT_REPORT.md").exists():
        # audit 可能给出 REVISE_CLAIM / 写作红线：写论文前必须读 audit 报告并按其"写作红线/§结论表述"落实
        base += ("\n\n注意：reports/RESULT_AUDIT_REPORT.md 是 5Result-credibility-audit 审计报告。若其整题结论为 REVISE_CLAIM 或含"
                 "「写作红线/须如实表述/不得夸大/须明示」等条目，写论文时必须逐条落实到对应结论表述里"
                 "（如 f5 语义、判据代理、同义反复断言改写、模型假设披露），不得把需修正的表述原样写进论文。")
    if sid == "write" and (REPORTS / "MATH_PROOF_REPORT.md").exists():
        # mathproof REVISE 回退：成稿被数学论证门禁拦下 → 按修改清单补推导/降级，不推倒整篇
        base += ("\n\n注意：reports/MATH_PROOF_REPORT.md 是 10Math-proof-gate 数学论证门禁回执。若其「整题门禁裁决：REVISE」，"
                 "请逐条按其中「修改清单」修订论文：对需补推导的断言在对应小节补等式级推导（显式写所用前提；"
                 "依赖整周期/均匀加权等理想化的结论补一致余项上界，或把『恒等于零』改称『有界可忽略』）；"
                 "对需降级的断言按清单建议措辞改写（删去或替换『定理|证明|命题』字样，改称数值观测/经验断言并如实披露）。"
                 "数值仿真/合成谱只作推导后的一致性校验，不得充当证明。修改清单给出的可替换句/式必须逐字采纳或写成逐字等价的 LaTeX，"
                 "禁止意译重述；只改动 M-清单列出的文件/行，不重写其它小节。"
                 "改完自检镜像一致性：命题正文/图注/摘要/后文引用/代码回归的斜率、系数、符号、方向、量级须与修复后方程自洽（修 A 不许引 B 翻转反转），"
                 "定量归因不靠放宽参数凑界。改完重编译 paper/main.pdf；保留其余正确内容，不推倒重写。")
    if sid == "analysis" and (REPORTS / "MODELING_REVIEW_REPORT.md").exists():
        # REVISE 回退重做建模：必须按评审回执修订，不能从零盲写
        base += ("\n\n注意：reports/MODELING_REVIEW_REPORT.md 是 3Modeling-review-gate 门禁的上一轮评审回执。"
                 "若其裁决为 REVISE，请逐项按其中「修改清单」修订你这份建模报告（修正数学错误、补口径），"
                 "并更新版本号与修订历史说明如何吸收回执；保留正确的主干，不要从零重写整套框架。")
    if sid == "analysis" and (ROOT / "config/content_quality.json").exists():
        # content-quality 契约：题意→模型 映射必须在建模阶段落盘，否则后续门禁全部 NEEDS_FIX→analysis
        base += ("\n\n本工作区启用了 content-quality（config/content_quality.json 存在）。"
                 "除建模报告外，**必须另写 reports/TASK_CONTRACT.json**，格式与逐字锚点要求见 docs/CONTENT_QUALITY.md「题意契约」"
                 "及 2Modeling-design SKILL 的 TASK_CONTRACT 说明：覆盖题面每条硬条件/交付要求，"
                 "source.quote 为 request/ 下文件原样文本，model_anchor.quote 为本报告原文，"
                 "source_semantics/model_semantics 的 quantifier/scope/unit/time_reference 如实对照且一致。"
                 "题面『每年相对 2023 ±5%』是固定基期波动而非逐年连乘；『所有土地/全部面积』不得弱化为『种过即可/发生过一次』。"
                 "写完后自测 quotes 能在对应文件中逐字命中（子串匹配）。")
    if sid == "review":
        base += ("\n\n【主规则小例】由 review-intent 按③语义闭合表，引用题面和报告原句，"
                 "用最小输入复核各问的关键答案规则，写预期与实际输出。")
    if sid == "analysis":
        base += ("\n\n【主方法】按②步骤 4 写可独立引用的核心规则。"
                 "让④能从本题输入得到目标输出，写明会改变这个输出的方向、条件和操作。")
        base += ("\n\n【方法清单·事实层】在建模报告之外写 `reports/METHODS.json`："
                 "只列需要图/机理决策的模型对象、变换、边界、中心数值方案、事件判据、"
                 "数据处理链或算法回路（通常 3–8 条，不是把所有参数都登记）。每条写 "
                 "`method_id/name/kind/problem/statement/equations/objects/relations/"
                 "where_used`；`kind` 取 `model|mechanism|transformation|numerical|"
                 "algorithm|event|data|assumption|other`。**不要写** `draw/skip/merge/"
                 "integrate/figure_id/target/necessity/why_diagram/visual_kind` "
                 "等图决策字段 —— 画不画、并进哪张图"
                 "只由 ⑦ 决定。真正没有方法级对象时写空 `methods` + `no_methods_reason`。"
                 "schema 见 `skills/7Route-diagram/references/mechanism-decisions.md`。"
                 "收尾跑 `python skills/7Route-diagram/scripts/check_mechanism_decisions.py "
                 "--root . --stage analysis` 到 PASS。")
        base += ("\n\n【多视角面板硬规则】`panel.lenses` 里声明的每个视角，`items` 里都至少要有"
                 "一条同 `lens` 的候选（rejected 也算）；某个视角超时/中断没交回候选时，"
                 "不得把它写进 `panel.lenses` 充数——删掉后不足 4 个不同视角仍然不通过，"
                 "要重跑缺口视角。区间尺度或近零主指标优先使用 `primary_guard` v2"
                 "（`schema_version=2`，显式声明 `mode/scale_type/unit/limit`）；"
                 "锁定 `kill_if` 与负控制前先核对数据尺度与负控制可证伪性"
                 "（避免高维局部置换导致结构性不变而误降级）；"
                 "交卷前跑 `python lib/web/check_innovation.py --stage design` 到 PASS。")
    if sid == "write":
        _tpl = _paper_template_id() or "<template>"
        _profile_arg = (" --profile runtime/effective_profile.json"
                        if (ROOT / "runtime/effective_profile.json").is_file() else "")
        base += ("\n\n【结构计划（P1）】本阶段按角色计划生成正文：复制模板后先运行 "
                 f"`python -m lib.paper_structure assemble --root . --template {_tpl}"
                 f"{_profile_arg} --out paper`，"
                 "生成 `paper/paper-structure.tex` 与 `paper/structure.json`；"
                 "以 structure.json 的 enabled/order/problem_count 为准。"
                 "`paper/paper-structure.tex` 与 `paper/structure.json` 是生成物，不许手改；"
                 "APMCM 的 assemble 还会生成 `paper/code-listings.tex`（全部 `code/**/*.py`，"
                 "排除 outputs/cache），也不要手改；代码改动后跑 "
                 "`python -m lib.paper_structure code-listings --root . --out paper` 重生成。"
                 "`paper/main.tex` 是 14Layout-and-format 的稳定外壳，不要改。"
                 "收尾写标题后运行 `python -m lib.paper_structure sync-title --root . --out paper`，"
                 "再重编译两遍。")
    if sid in ("audit", "mathproof"):
        # ⑤ 要独立写 IMPLEMENTATION_AUDIT 的 code_fingerprint；⑩ 要核对 ⑤ 认证的是不是
        #   当前代码。驱动只在 code/robustness 注入过 .meta.json 那段，这里单独给一个值，
        #   口径与 `implementation_contract.code_fingerprint()` / `_code_fp()` 完全一致。
        base += (f"\n\n【实现保真·当前 code/ 指纹】`{_code_fp()}`。"
                 "⑤ 写 `IMPLEMENTATION_AUDIT.json` 的 `code_fingerprint` 时**原样抄这个值**"
                 "（不是抄 ④ evidence 里的旧值）；⑩ 用它判断 ⑤ 认证的是不是当前代码。"
                 "代码在认证之后改过 ⇒ 认证过期，必须重审，不能给论文背书。")
    if sid in ("code", "robustness"):
        # 【方法标记】纪律（_references/stage_discipline.md 第四节）要求凡落盘到
        # code/outputs/ 的中间产物都写同名 .meta.json，并把「驱动注入的 code/ 指纹」抄进
        # `_code_fp`，好让「改了脚本」这一最常见的方法变更在**产物层可机器比对**。
        # 这里必须真把 `_code_fp()` 注入 prompt：只定义函数而不注入，纪律文档与实现是断的，
        #   `.meta.json` 里那个字段无从填写。
        #   ⚠ 下面这段是 stage_discipline.md §4 的**注入副本**：改 §4 必须同步改这里
        #   （`regression/test_doc_drift.py` 有逐字哨兵；只改一处 = 两份口径打架）。
        base += (f"\n\n【方法标记】当前 code/ 目录指纹：`{_code_fp()}`。"
                 "凡落盘到 `code/outputs/` 的中间产物，必须同时写一个同名 `.meta.json`，"
                 "把上面这个值**原样**抄进 `_code_fp` 字段（连同 `_method` 与 `_params`）。"
                 "重跑时先扫 `code/outputs/*.meta.json` 逐项比对：方法与参数都一致才可复用，"
                 "不一致的必须重算并标注「作废旧产物（方法变更：A → B）」——"
                 "不得因为「文件在、名字对」就复用。**别把 _code_fp 写成 code/ 里的常量**"
                 "（常量在被哈希的目录里，写回注入值就会改指纹，永远没有不动点）；"
                 "复用判定要**同时比 `_method` 与 `_params`**，指纹只是附加佐证。"
                 "口径见 stage_discipline.md 第四节。")
    if sid == "demo":
        base += ("\n\n【展示级工作台与模态分流】开工先读 `skills/16Web-demo/references/ui-design-system.md`："
                 "按题面领域与 `figures/spec/color_plan.json`（若存在）自主选定浅色科研风或深色精密控制台风与 CSS 配色变量；"
                 "采用「左侧编号导航 + `01 研究概览`（Hero/代表性视觉/KPI/分问卡）+ 逐问工作台」结构，"
                 "把数据来源与自检收进侧边抽屉，严禁在主页面底部堆放调试按钮。"
                 "非物理/非空间几何题**严禁**引入 `scene3d.js` 或硬拼 3D 点云，优先使用整洁 1-2-5 刻度的 2D 交互图表（可按需内联 `skills/16Web-demo/assets/chart2d.js`）。")
    if stage.get("gate"):
        digest = _input_digest(stage)
        verdict = Path(rep).with_suffix(".verdict.json").name
        example = {"schema_version": 1, "stage": sid, "input_digest": digest,
                   "status": "UNVERIFIED", "issues": []}
        if (ROOT / "config/content_quality.json").exists():
            example["schema_version"] = 2
            example["checks"] = []
            if sid == "rubric":
                base += ("\n先读取 docs/CONTENT_QUALITY.md 的 ⑫ 段。只读 ③/⑤/⑥/⑩/⑪ 的最终报告"
                         "与 .verdict.json，信任其 PASS；不要重做模型/结果/实现/题意/证明/结构审计。"
                         "只判 rubric_trace / rubric_paper_adaptation / rubric_redline。"
                         "模型/结果/实现/证明类问题只写报告里的 prior_gate_miss advisory"
                         "（severity=hard、prior_gate_miss=true），不写 issue。"
                         f"本阶段必查ID：{json.dumps(CONTENT_CHECKS.get(sid, []))}。"
                         "checks每项含id、status(passed/failed/not_applicable)、reason、"
                         "evidence数组（每项file为相对路径、quote为文件中原样存在的文本）。"
                         "不适用也需依据；失败项必须关联具体修复issue。")
            elif sid in {"mathproof", "cross", "verify"}:
                base += ("\n先读取 docs/CONTENT_QUALITY.md（五类阶段域边界）。信任前序冻结域门禁的 PASS，"
                         "不跨回 Z1/Z2 重审建模、代码或实验设计；只判本阶段负责的文本/证明/一致/终件检查。"
                         "若发现疑似前序漏检且非本域可修问题，只在 advisories 记 prior_gate_miss=true"
                         "（severity=hard、写清 why_not_blocking），不写跨域 issue。"
                         f"本阶段必查ID：{json.dumps(CONTENT_CHECKS.get(sid, []))}。"
                         "checks每项含id、status(passed/failed/not_applicable)、reason、"
                         "evidence数组（每项file为相对路径、quote为文件中原样存在的文本）。"
                         "不适用也需依据；失败项必须关联具体修复issue。")
            else:
                base += ("\n先读取 docs/CONTENT_QUALITY.md。逐项核对题面、模型、实现与成稿；"
                         "前序审查PASS不免除题意复查。每项问题填写category与check_ids；"
                         "题意/模型/实现/实验缺陷不能通过写入局限变成措辞问题。"
                         f"本阶段必查ID：{json.dumps(CONTENT_CHECKS.get(sid, []))}。"
                         "checks每项含id、status(passed/failed/not_applicable)、reason、"
                         "evidence数组（每项file为相对路径、quote为文件中原样存在的文本）。"
                         "不适用也需依据；失败项必须关联具体修复issue。")
        base += ("\n\nWeb 驱动裁决协议（补充技能中的报告格式）：完成 Markdown 审查报告后，另写 "
                 f"reports/{verdict}，JSON 结构为 {json.dumps(example, ensure_ascii=False)}。"
                 "status 必须按证据填写 PASS/APPROVED/CLEAN/FAIL/REVISE/REVISE_SOFT/REVISE_HARD/"
                 "NEEDS_FIX/REVISE_CLAIM/UNVERIFIED 之一。未执行检查不得当作通过；未完成必要检查用 UNVERIFIED。"
                 "每个尚未解决问题须有 id、severity(hard/soft/info)、evidence、fix、recheck 字符串；"
                 "全部问题解决才可 PASS，不能以重试耗尽为由放行。可选 target 指定需要返修的前序阶段 id。"
                 # `fix` 写的是**要求**、不是范文：
                 #   门禁判词里若写出整句现成措辞（例如「…加速约 2.27 倍（对照档）…0.889 倍（主档）」），
                 #   ⑨ 会逐字照抄进摘要 —— 而「（…档）」正是 9Paper-writing 明令禁止的
                 #   括注形态（硬判据④）。根因：门禁只读 CONTENT_QUALITY.md、**不受写作规范约束**，
                 #   于是"判词教出来的措辞"能一路漏过写作侧的机械检查。
                 "★ `fix` 写的是**要求**（该改成什么事实、什么口径），**不是给下游抄的成品句**："
                 "不要为了示范而写出整句现成措辞；确需举例时，示例里**不许**出现写作规范明令禁止的形态"
                 "（括注补充、引号、以及「…档」这类限定小句）—— 实测「（对照档）」「（主档）」"
                 "就是这么被照抄进摘要的。落地措辞一律服从 skills/9Paper-writing 的写作规范，"
                 "由该阶段自己决定怎么表达；你只需在 recheck 里写清**核查判据**。"
                 "本阶段只审查，不修改被审查的代码、论文或上游报告（包括追加 APPROVED 标记）；"
                 "input_digest 原样抄写，不得自行更新以掩盖审核期间的输入变更。")
        if sid == "verify":
            if (ROOT / layout_review.REPORT_REL).is_file():
                try:
                    base += "\n\n【⑮ 版式改前对照】" + layout_review.verify_note(ROOT)
                except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
                    base += f"\n\n【⑮ 版式改前对照】差异台账未能读取：{exc}。按 Step 1 回查改前基线。"
            base += ("\n\n【⑮ 收尾自修例外】只允许 15Verification SKILL 的「收尾自修」白名单"
                     "（解释型括号/表图编号/LaTeX 注释字面/符号表漏登/模板残留/名称-实现不符/"
                     "浮体位/错别字）；每处必须写 reports/FINAL_POLISH.json 并重编译核页数。"
                     "白名单外仍只读，不准改数值、模型、公式、结论、图元、数据或代码。")
        if sid == "rubric":
            base += ("\n\n【⑫ 专属判词约束】`fatal`/`must` issue 必须另带 `basis`：锚点列表 "
                     "[{\"file\": \"request/problem.md\", \"quote\": \"原文\"}]，说明题面/模型/"
                     "结果或论文原句依据；驱动会逐条核 quote，缺 basis 或核不到 = "
                     "verdict_malformed。只有最终 tier=optional 可省。只判三个风味/呈现/合规 "
                     "check_id；模型/结果/实现/证明类问题不写 issue，只用 prior_gate_miss advisory。"
                     "AI 痕迹（`rubric_trace`）只许改表达，不得反转题目取舍、因果、A/B、数值、"
                     "模型、结论或声称强度。")
    if sid == "audit":
        pending_reviews = [row for row in _current_upstream_reviews() if row["status"] != "closed"]
        if pending_reviews:
            base += ("\n\n【⑩ 留给⑤的上游疑点】先读 `reports/UPSTREAM_REVIEW_REQUESTS.json`，"
                     "按本阶段技能核对请求编号与现有独立探针。待处理编号："
                     + json.dumps([row.get("id") for row in pending_reviews if row.get("id")], ensure_ascii=False))
            try:
                versions = upstream_review.evidence_versions(ROOT)
            except OSError:
                versions = {}
            if versions:
                base += "。本轮处置的证据版本 " + json.dumps(versions, ensure_ascii=False)
    # ── 唯一会变的一段必须放在**最后**：pid ──
    #   它每重启一次就变，放前面等于把整段前缀缓存作废（成本清单 F3 / P1-8 的实测：
    #   pid 原在提示词第 484 字节，前缀 100% miss）。放最后，前缀逐字节稳定。
    base += ("\n\n【硬红线】驱动此刻的 pid 是 " + str(os.getpid())
             + "（也写在 runtime/driver.pid）。**永不许按进程名杀进程**"
             "（taskkill /IM、Stop-Process -Name python 之类一律不行）：驱动本身就是个 python.exe，"
             "在 tasklist 里跟你起的后台计算长得一模一样，杀掉它这一轮白跑、不留任何诊断（真实发生过）。"
             "要停自己的后台任务只用 TaskStop；它之后底层子进程还在跑是正常的、不归你管。"
             "**你自己起的真跑飞的进程**是唯一例外，且只能「按 pid、且先读 runtime/driver.pid 跳过它」"
             "（读不到那个文件 ⇒ 一个都不杀）—— 完整三步见 skills/_references/stage_discipline.md 第七节。")
    log("启动阶段 " + sid + "（内核 ZCode）")
    return base

def _artifact_ok(stage):
    rep = stage["report"]
    m = REPORTS / rep if not rep.startswith("paper") else (ROOT / "paper" / "main.pdf")
    if not m.exists(): return False
    if stage["id"] == "write":
        # 角色化模板：⑨ 的成功不再只是 main.pdf >80B —— 结构文件必须存在且可解析。
        tpl = _paper_template_id()
        if tpl and (ROOT / "skills/9Paper-writing/templates" / tpl / "roles.json").is_file():
            for rel in ("paper/structure.json", "paper/paper-structure.tex"):
                p = ROOT / rel
                if not p.is_file() or p.stat().st_size == 0:
                    return False
            try:
                plan = json.loads((ROOT / "paper/structure.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return False
            if str(plan.get("template") or "") != tpl:
                return False
            if not isinstance(plan.get("problem_count"), int) or plan["problem_count"] < 1:
                return False
            if not plan.get("enabled"):
                return False
    if rep == "RESULTS_REPORT.md":
        # 编码阶段要求：结果报告 + code/ 非空；启用内容质量时还必须交实现契约与自检证据。
        #   这两份是 ⑤ 做“代码实现 == 公式/规则”独立复核的输入。
        ok = m.stat().st_size > 200 and (ROOT / "code").exists() and any((ROOT / "code").iterdir())
        if ok and impl_contract.enabled(ROOT):
            ok = ((ROOT / impl_contract.CONTRACT_REL).is_file()
                  and (ROOT / impl_contract.EVIDENCE_REL).is_file())
        # ② 交了方法事实时，④ 必须补“代码实际怎么实现”；否则 ⑦ 只能拿模型
        #   措辞去判断机理图。legacy 工作区没有 METHODS.json，不受这条约束。
        if ok and (REPORTS / "METHODS.json").is_file():
            ok = (REPORTS / "IMPLEMENTATION_NOTES.json").is_file()
        return ok
    if stage["id"] == "audit" and (impl_contract.enabled(ROOT)
                                   or (ROOT / impl_contract.CONTRACT_REL).is_file()):
        # ⑤ 启用契约时必须交独立复核；否则门禁无法区分“审过了”与“只扫了一眼”。
        return m.stat().st_size > 80 and (ROOT / impl_contract.AUDIT_REL).is_file()
    return m.stat().st_size > 80


def _receipt_store():
    return StageReceipts(LOG_DIR / "quality" / "stages.json")


def _source_digest():
    """「题目本身」的摘要 —— 只含**题目给的事实**。

    `plan.md` **不在**这里：它是 ① 文献定向（`0Start-mathmodel`）
      **自己写的产出**（`skills/0Start-mathmodel/SKILL.md` 明写「生成/更新 plan.md」），
      不能被当成题目输入。把它算进来的后果四连：某一轮之后 `plan.md` 出现或内容变化 ⇒ 下一次点「开始全链」
      就被判成「换题」⇒ ① 刚打包好的 `提交作品/最新作品` 被**整目录改名归档**、指针清空；
      ② `各阶段产物/最新产物` 同样被归档清空；③ 工作区原件（reports/code/…）全搬进 cache；
      ④ `_invalidate_from(0)` 把**全部**回执照废 ⇒ 整链从 ① 重跑（④ 是小时级）。
      而题目根本没换 —— 「重启/再点一次就整链重跑」的诡异感有一半来自这里。

    改了 `plan.md` 仍然**会**让读它的阶段失效 —— 那由 `_input_split` 的 artifacts 半份管
    （`art` 里保留着 `plan.md`），作用域精确，不再顺带清空提交件。
    """
    return fingerprint(ROOT, ["request", "data"])


def _workspace_source_digest():
    """`workspace.json` 里记录的上一轮输入摘要；没有/读不出来返回 None。

    这**不等于**“输入变了”：第一次跑、旧版文件、被清理掉都会是 None。
    但 None 时也不能安全地从中间阶段起跑 —— 没有版本记录就无从证明旧产物对应当前输入。
    """
    path = LOG_DIR / "quality" / "workspace.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    digest = data.get("source_digest")
    return digest if isinstance(digest, str) and digest else None


def _late_start_block_reason(from_stage):
    """从中间阶段起跑 + 输入已变更 ⇒ 返回给用户看的 409 文案；允许则 None。

    为什么只在 `/api/start` 挡、不在 `run_all` 里强制改回 ①：
      用户明确点了“从 ⑨/⑯ 重跑”，静默改成全链会让人以为按钮坏了。
    正常“改代码/报告、不改 request/data”时摘要相同，不会被拦；只有题面/附件变了才拦。
    """
    if not from_stage:
        return None
    idx = STAGE_IDX.get(from_stage, 0)
    if idx <= 0:
        return None
    prev = _workspace_source_digest()
    if prev is not None and prev == _source_digest():
        return None
    why = "输入已变更（`request/` 或 `data/` 与上一轮不同）" if prev else \
          "工作区没有可核对的输入版本记录"
    return (f"{why}，旧产物不能复用于当前输入；不能从「{STAGES[idx]['name']}」起跑。"
            "请点 ▶ 开始全链（会从 ⓪ 读题 起跑；或先恢复上一轮输入后再从该阶段重跑）。")


def _prepare_workspace():
    """A new problem/input set cannot inherit generated files from the previous one."""
    path = LOG_DIR / "quality" / "workspace.json"
    digest = _source_digest()
    try:
        previous = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        previous = {}
    if not isinstance(previous, dict) or previous.get("source_digest") != digest:
        # 换题 = 归档两个「最新」指针（`提交作品/最新作品`、`各阶段产物/最新产物`）。
        # P1 起归档名只按时间；用户要自定义名称时走「📦 归档本题并换新」的弹框。
        info = _rotate_pointers(reason="输入已变更（换题）", problem_id="")
        # 轮转**在搬源之前**：轮转失败会抛 RotationBlocked，此时工作区原件一件未动、
        #   还能原地救人；顺序反过来的话源已搬走而归档又没成。落点跟着本轮归档名走，
        #   于是 cache 里的「工作区原件」与两个「最新」归档**同名**，从 cache 里一眼对得上。
        RELS = ["reports", "code", "results", "figures", "paper", "demo",
                "paper_appendix", "运行说明.md"]
        _stash_paths(RELS, dest_root=_cache_dir() / info["name"] / "工作区原件")
        # 返修回执也必须搬走（与 `_redo_from` 的 start_i==0 分支同一处置）：
        #   `receipt_ledger_issues()` 读 `runtime/quality/feedback/` 是**无 run_id 过滤的
        #   全目录 glob**，残留一条上一题的 `gate_decision.json` 就会让新一轮 ② 建模设计
        #   **必然**挂在「缺返修台账」自检上 —— 而且那条提示是**假事实**（本轮根本没收到
        #   回执），「再试一次」也出不来，只有回退到 ① 才顺带清掉；不搬走就会每次换题
        #   都在第 2 步白亮一次黄灯。
        _stash_paths(["runtime/quality/feedback"],
                     dest_root=_cache_dir() / info["name"] / "回执")
        # 它与 RELS 是**同一步**要搬的两批（见上一段），搬不动同样会让
        #   新一轮 ② 挂在假台账上 —— 所以它也要进 stuck 判据。
        stuck = [r for r in RELS + ["runtime/quality/feedback"] if _has_content(ROOT / r)]
        if stuck:
            # 换题的全部意义就是「新题不许继承旧题的产物」。搬不走就**不能往下跑**：
            #   否则新题会在上一题的 reports/paper/code 上面跑，而回执紧接着就被
            #   `_invalidate_from(0)` 清空 ⇒ 没有任何人会发现问题（跨盘搬不动时
            #   会 8/8 一件都没搬走，链却照常往下跑，还 log「已归档」）。
            #   此刻两个「最新」**已经归档**了；但 `rotate_pointer` 对**空指针**返回 None，
            #   所以重试只会重建空骨架、**不会产出第二份归档** —— 关掉占用的程序再按「开始全链」即可。
            raise RotationBlocked(
                f"工作区原件没能全部搬走：{stuck} —— 关掉占用它们的程序"
                f"（Acrobat / Excel / 编辑器）后重试。两个「最新」已归档到 {info['name']}/，"
                f"重试不会重复归档。")
        REPORTS.mkdir(exist_ok=True)
        _invalidate_from(0)
        atomic_json(path, {"source_digest": digest, "run_id": state["run_id"],
                           "problem_id": _delivery_config()["problem_id"]})
        log("首次建立版本记录或输入已变更：两个「最新」已归档，当前轮使用独立输入版本。")
    elif not str(previous.get("problem_id") or "").strip():
        # 缺少 problem_id 的 workspace.json 只有 source_digest/run_id。
        #   在这里补记一次题目标识，否则**手动归档**与下一次自动轮转都会拿到空标识 ——
        #   归档名只剩时间戳，与既有 `A题_…` 的命名及「提交件归档 / 阶段产物归档 /
        #   工作区原件 三处同名」那条对账约定都不符。
        pid = _delivery_config()["problem_id"]
        if pid:
            atomic_json(path, {**previous, "problem_id": pid})


def _canon(value, code_type):
    """常量的规范化文本表示：集合/字典按排序输出，避免 PYTHONHASHSEED 导致的跨进程顺序漂移。"""
    if isinstance(value, code_type):
        return _code_fingerprint(value)
    if isinstance(value, (set, frozenset)):
        return "{" + ",".join(sorted(_canon(v, code_type) for v in value)) + "}"
    if isinstance(value, dict):
        return "{" + ",".join(f"{_canon(k, code_type)}:{_canon(v, code_type)}"
                              for k, v in sorted(value.items(), key=lambda kv: repr(kv[0]))) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(_canon(v, code_type) for v in value) + "]"
    return repr(value)


def _code_fingerprint(code):
    """对已加载的 code 对象取指纹（递归包含常量里的嵌套 code；常量表示规范化）。"""
    h = hashlib.sha256()
    h.update(code.co_code)
    h.update(repr(code.co_names).encode("utf-8"))
    h.update(repr(code.co_varnames).encode("utf-8"))
    parts = [_canon(const, type(code)) for const in code.co_consts]
    h.update("|".join(parts).encode("utf-8"))
    return h.hexdigest()


def _module_fingerprint(mod):
    """模块内**已加载**函数的指纹。不读磁盘——服务无热重载，磁盘改动在重启前并未生效。"""
    h = hashlib.sha256()
    for name, obj in sorted(vars(mod).items()):
        code = getattr(obj, "__code__", None)
        if code is not None and getattr(obj, "__module__", "") == mod.__name__:
            h.update(name.encode("utf-8"))
            h.update(_code_fingerprint(code).encode("utf-8"))
    return h.hexdigest()


def _prompt_fingerprint():
    """发给 agent 的注入指令指纹——取**已加载**的 prompt_for（进程内真正会被交付的那份）。

    不能读磁盘源码：边跑边改文件会让指纹变化、但交付的仍是旧函数，从而写出"已按新指令执行"
    的假回执。改盘后重启，指纹才变 → 该阶段失效并重跑。
    """
    return _code_fingerprint(prompt_for.__code__)[:12]


def _gate_logic_fingerprint():
    """门禁裁决逻辑指纹——同样取已加载模块（理由同上）。"""
    h = hashlib.sha256()
    for mod in (content_quality, workflow_quality, impl_contract):
        h.update(_module_fingerprint(mod).encode("ascii"))
    return h.hexdigest()[:12]


# 库/规范 → **真正依赖它的阶段**。为什么要有这张表：
#
# 不能用 `if index >= at("code"): ins += ["visualization", "result_contract", ...]`
# 这样的 blanket（"④ 及之后一律打包给"）：改一行画图库（`lib/visualization/*`）
# ⇒ **每个下游阶段一起失效**，包括只审数值/口径/泄漏的 ⑤。这条 blanket 必须拆。
#
# 代价恰好落在最不该的地方：④⑥ 这类小时级生产阶段有 `stale-instr` 宽待保着，
# 而门禁**重判要真花时间**（⑤ 一次 163.7 min）。
#
# 门禁现在也**只标记不重跑了**（见 `_input_split`）⇒ 加一条真依赖的代价
#   从"163 分钟"降成"面板上一行蓝条"。这个不对称消失之后，就该往"真"的方向靠 ——
#   漏一条的代价（拿着旧判据静默判过）一点没变，多一条的代价却没了。
#
# 表的依据 = **开发会话原始记录里的每一次工具调用**（`tmp/deps_classify.py` 读取
# 本工作区对应的会话记录，**含 PowerShell/Grep/Glob**）。
#   **别拿只记七个工具名的旧日志当依据**：那种日志里 `PowerShell` 的调用一条都没有
#      （当前渲染器对每个 `tool_use` 都记；白名单已删）。按旧日志挖出来的结论是残的。
#   按完整记录重挖 + 分类（`tmp/deps_classify.py`：`Get-Item`/`Test-Path`/列目录这类
#   **只探文件**的不算，只算真读了内容 / 真跑了那个模块）——
#     ⑤ 结果可信度审计：`visualization` **5 次**（`& $py -m lib.visualization audit` 真在跑它）、
#        `result_contract` 8 次
#     ⑥ 稳健性：`visualization` 1 次、`result_contract` 4 次（`-m lib.result_contract audit/validate`）
#     ⑭ 排版与版式：`result_contract` 1 次（`Select-String lib/result_contract/*.py` 真读）
#     ⑦ 技术路线图：`config/result_contract.json` 1 次（python 里真的 open 了它）
#   ⇒ 按日志挖出来的"0 命中 ⇒ 摘"会漏掉三条真依赖（⑤ 的 `visualization`、⑥ 的两条）
#     —— 根因就是白名单漏记：它们**全是经 PowerShell 用的**。
#
# 两条纪律：
#   ① **没有运行证据的阶段保守给全**（⑬按评分判词返修/⑭排版与版式/⑮验收/⑯交互Demo 等）。给多了只是多跑
#      一轮；给少了会让阶段**漏掉真变化** —— 后者危险得多。
#   ② 只在**有足够访问量且零命中**时才敢摘（本表用的门槛是 ≥50 次记录访问）。样本太小的
#      "没读到"分不清"不需要"还是"这次恰好没读"。摘错了的代价同上。
# 改动这张表后，跑一次 `tmp/deps_classify.py`（读**会话原始记录**，不是日志）与表对照
# —— 那是它的对账单。不要从只记七个工具名的旧日志里挖：
# 拿它当依据会**系统性漏掉经 PowerShell 的访问**，那样会摘错条。
# `results/` 下**派生的登记/校验件**：**两侧都不进指纹** —— 与 `figures/` 同一条理由
# （见 `_output_digest` 里那段论证）：负责它们的机制是 `python -m lib.result_contract audit`
# （驱动在 `_gate_decision` 里对 ⑤/⑬ 直接跑它），不是指纹。
#
# 为什么要把它们排除：
#   ⑤ 的判词会要求"重新 build"结构化结果，并且同时写着"**先复用已保存结果，
#   不默认重跑优化器**"。可 `results/registry.json` 住在 ④ 的输入与产物指纹里 ⇒
#   一执行那句判词，④ 的哈希就失配 ⇒ **小时级的 ④ 从零重跑**，两句话自相矛盾。
#   更糟的是 ④ 一旦被启动，它的回执就地作废（不可逆），修好指纹也回不去了。
#   交付物 `result1–4.xlsx` 照旧进指纹 —— 它们是真交付，变了就该让下游失效。
_DERIVED_RESULT_FILES = ("results/registry.json", "results/validation.json",
                         "results/metric-spec.json", "results/validation-spec.json")

# 内容 ↔ 版式 的解耦（见 `_input_split` 末尾那段注释）：
#   `_LAYOUT_OWNED_PATHS` = `14Layout-and-format` 独占或由它经手的路径（导言区、编译产物、
#   版式报告；提交清单与运行说明 ⑨ 首产、⑭ 对账修补 —— 同属"版式侧"）；
#   `_CONTENT_SIDE_STAGES` = 只认内容的那几个阶段。
#   两者只在 `_input_split` 的 artifacts 指纹里用 —— **不是**把它们从产物里删掉，
#   只是"它们变了不算内容变了"。13 真改了 `paper/sections/` 时，10/11/12 仍会失效。
_LAYOUT_OWNED_PATHS = ("paper/_base", "paper/base", "paper/main.tex", "paper/main.pdf",
                       # 表里凡是 `paper/**/*.pdf` 与 `paper/main.<ext>` 的条目其实**永远不会生效**
                       #    —— `workflow_quality._is_paper_build_output` 已经把所有编译产物排除在
                       #    指纹之外了。留着是**声明"这些归版式侧"**（人读），不是运行需要：
                       #    对 `_CONTENT_SIDE_STAGES` 而言这几条本就不在它们输入里（`_input_split`
                       #    的 art 只含 request/data/前序报告/paper/code），本表是**防御性**的 ——
                       #    防将来给内容侧加输入时把版式侧文件算了进去。
                       "paper/page-map.json", "paper/main.aux", "paper/main.log",
                       "paper/main.out", "paper/texput.log", "reports/FORMAT_REPORT.md",
                       "reports/SUBMISSION_MANIFEST.json", "运行说明.md")
_CONTENT_SIDE_STAGES = {"mathproof", "cross", "rubric", "fix"}

# ⑯ demo 按契约会**合法改写**这些附录路径（`lib/web/appendix_demo_figure.py`：整段插入
#   demo 展示块 + 把 13 处图号顺延；随后重编 `附录A.pdf`）。而 `write`/`format` 的产物与
#   `verify` 的输入都含 `paper_appendix` —— 不排除它们，每次重启都会把这些回执判失配，
#   重跑 ⑨（无 fix 回执时）/⑭/⑮；若 ⑨ 重跑又重写附录 ⇒ 永续循环。
#   与 `_LAYOUT_OWNED_PATHS` 对内容判官是同一条思路：**后序阶段的合法打磨，不算前序产物被改**；
#   demo 的改动由 demo 自己的回执负责。
_DEMO_OWNED_PATHS = ("paper_appendix/sections/A_appendix.tex",
                     "paper_appendix/figures",
                     "paper_appendix/main.pdf")

# ⑫评分标终审 ↔ ⑬按评分判词返修 的**自动来回修上限**：
#   ⑬ 只是 ⑫ 的工具步骤 —— ⑫ 变绿则 ⑬ 自动也绿（`_rubric_hands_off()` 直接跳过它）；
#   ⑫ 没过则把判词交给 ⑬ 就地改写，**改完回到 ⑫ 复评**，最多来回这么多轮；
#   到顶还不过 ⇒ 转黄灯问人（不再自动回 13）。轮数按门禁记在 `state["fix_rounds"]`，每轮 run_all 清零。
RUBRIC_FIX_MAX_ROUNDS = 3
# Z5(⑮ verify) → Z4(⑬ fix) 是唯一受控的相邻域纯文字小修通道，严格限流 1 轮。
VERIFY_FIX_MAX_ROUNDS = 1


def _fix_max_rounds(sid):
    """按门禁返回 ⑬ 定点返修环路的轮数上限（⑮ 严格限 1 轮，其余用 RUBRIC_FIX_MAX_ROUNDS）。"""
    return VERIFY_FIX_MAX_ROUNDS if sid == "verify" else RUBRIC_FIX_MAX_ROUNDS
# ⑮ 的**协议失败**（没报告 / 侧车坏 / 报告与侧车冲突）自动重跑上限：
#   这类失败没有上游可修的东西，黄灯里的「再试一次」就是重跑 ⑮ 自己。
#   不让人手点：拿到有效裁决前自动重跑；到顶才转黄灯。
#   其它门禁仍只重试 1 次，保持既有的最坏耗时口径。
PROTOCOL_AUTO_RETRY_MAX = 3
# 哪些门禁可以走「论文侧判词 ⇒ 交 ⑬ 定点改写 ⇒ 改完回本门禁复评」这条正向路。
#   · ⑫ 评分标终审：命中 claim 类判词时亮黄灯，等 ⑬ 处理后再返回 ⑫ 复评；
#   · ⑮ 验收：与 ⑫ 同理（判完给 ⑬ 改，改完直接跳回 ⑮ 再检）。⑮ 自己会重新编译
#     （SKILL 的 Step 7/8），所以跳过 ⑭ 不会留下一份旧 PDF；真把版式弄坏了，⑮ 会判出
#     presentation 类判词、目标正是 ⑭，那时才去跑它 —— 自纠正。
#   · ⑪ 跨问一致性：非走这条路不可。⑪ 的纯 claim 判词本该走
#     `hints["write"]`（把清单塞给 ⑨），可 ⑨ 排在 ⑪ **之前** ⇒ 那句是死代码，
#     于是它落到 `_halt("REVISE_CLAIM 缺少后续写作阶段", kind="driver")` ——
#     不但停下，还因为 kind=driver 把「接受并披露」那个出口一起收掉了。
#     而它的判词全是文稿措辞，⑬ 正是干这个的；⑬ 在 ⑪ 之后 ⇒ 顺理成章。
_FIX_HANDOFF_JUDGES = {"rubric", "cross", "verify"}
# 一键托管自动回退的「自旋闸」。
#   为什么必须有闸：托管看到"有推荐回退目标"就回退，而每一次回退都会起一条新的 `run_all`，
#     新链开头把 `state["fix_rounds"]`（⑫/⑮ 的"最多 3 轮"）清空 ⇒ 上限永远从 0 重数，
#     无人值守时会一直烧下去（例如 ⑮ 的 claim 循环每轮都要重跑 ⑭/⑮/⑬，一轮就是小时级）。
#   而且不止 ⑮：凡是 `_default_repair_target` 指向合法前序的门禁（review→analysis、
#     audit→code、mathproof→write、cross→write、verify→format、figreview→drawio）都中招，
#     普通失败（非 claim、根本没有轮数计数器）也一样循环。
#     ⑫ 是唯一安全的 —— 它的默认目标是后序的 ⑬，会被 `_target_index` 拒掉。
#   ⇒ 闸只能加在托管自己的动作上，不能指望各门禁自己的轮数。
#   闸拦的是速率，不是"总次数 ≤ 3"：要防的是自旋（门禁秒判失败 ⇒ 一轮几秒），
#     而慢循环（一轮一小时、每轮都在真干活）与快自旋都是 3 次 —— 次数分不开这两者，
#     只拦次数会把慢循环掐死。⇒ 只拦速率：窗口内回退过密才算自旋。
#     判据用"窗内次数"而不是"两条之间的间隔"，是因为**一轮跑多久**取决于阶段本身（④ 一小时、
#     门禁几分钟），固定间隔阈值会把"正常的快门禁"误判成自旋。
# `state["auto_rollback_times"]` **刻意不在 run_all 里清** —— 清了就等于没闸（见上）。
#   守着这条的是 `regression/test_workflow.py::test_the_spin_guard_survives_a_new_run`
#   （AST 找 run_all 的赋值目标 + 一条"它确实会清 fix_rounds"的正对照）。
# 两个字面量（不读环境变量）：`_num` 定义在 2217 行、比这一段**晚**，模块级用不了它。
#   要调就改这里。
AUTOPILOT_SPIN_WINDOW = 1800     # 观察窗（秒）= 30 分钟
AUTOPILOT_SPIN_MAX = 4           # 窗内允许的自动回退次数；到第 5 次判自旋

_LIB_INSTRUCTION_USERS = {
    "lib/visualization": {"code", "drawio", "figreview", "write", "format",
                      "audit", "robustness",              # ← 加回（见上：白名单漏记）
                      "verify", "mathproof", "cross", "rubric", "fix", "demo"},
    "config/visualization.json": {"code", "drawio", "figreview", "write", "format",
                                  "verify", "cross", "rubric", "fix", "demo"},
    "docs/VISUALIZATION.md": {"code", "drawio", "figreview", "write", "format",
                              "verify", "cross", "rubric", "fix", "demo"},
    "docs/GEOMETRY.md": {"drawio", "figreview"},
    # 共享绘图方法库：④ 出图、⑦ 改图、⑧ 判图都直接读它。改了 SKILL/tokens/
    # catalog/studio.py 而这三段不标 stale，旧回执就会按旧画风/旧语言继续跑。
    "skills/research-figures/data-figures": {"code", "drawio", "figreview", "verify"},
    # ⑤ 的机械地板现在也跑数据锁（④/⑤ 用 `--no-meta`）。文件不在上面的整目录
    #   entry 的 audit 成员里，不单列的话改锁校验后 ⑤ 的旧回执会原样复用。
    "skills/research-figures/data-figures/scripts/figure_lock.py":
        {"code", "audit", "drawio", "figreview", "verify"},
    # 图 spec claim/statistics 判据：④ 交付前自检、⑤ 机械地板共用。
    # ⑧ 只判图，不再跑这个数据契约检查（否则会 ⑧→④→⑤⑥⑦ 循环）；⑮ 也不再跑。
    "skills/research-figures/data-figures/scripts/check_spec_claims.py":
        {"code", "audit"},
    "skills/research-figures/director/check_claim_quality.py": {"code", "audit", "figreview"},
    "skills/research-figures/director/check_common.py": {"code", "audit", "figreview"},
    "lib/result_contract": {"code", "audit", "robustness", "drawio", "format",
                        "write", "cross"},
    "config/result_contract.json": {"code", "audit", "drawio", "cross"},
    "docs/RESULT_CONTRACT.md": {"code", "audit", "robustness", "cross"},
    # 骨架/版式判据：⑨/⑭/⑦ 的 SKILL 都要求 agent 手工运行它。
    # 它不在任何阶段的包导入链上，也不被 `_prompt_fingerprint()` 哈希（那只哈希 server.py）——
    # 不显式放进这张表，改完检查器后旧回执会被原样复用，新判据一次都没跑过
    # （守它的是 `regression/test_doc_drift.py`）。
    "lib/web/check_skeleton.py": {"write", "format", "drawio"},
    "lib/check_coverage.py": {"analysis", "review", "audit", "figreview", "mathproof",
                               "cross", "rubric", "verify", "write", "format", "drawio"},
    # 图计划判据：⑦ 写计划、⑧ 机械地板、⑨ 排图面、⑭ 判哪些可选图可迁。
    # 不显式列入，改判据后旧回执会按旧判据复用（同 check_skeleton 的教训）。
    "skills/7Route-diagram/scripts/check_figure_plan.py":
        {"drawio", "figreview", "write", "format"},
    # 创新台账判据：② 写、③ 审、④ 测、⑤ 复核、⑥ 稳健性、⑨ 引用。改它必须让这些阶段失配，
    # 否则旧回执会按旧 schema 复用（同 check_skeleton 的教训）。
    "lib/web/check_innovation.py": {"analysis", "review", "code", "audit", "robustness", "write"},
    # 实现保真契约：④ 写契约/证据、⑤ 独立复核、⑩ 引用认证。
    # 判据本身进入这些阶段的 instructions 指纹，改检查逻辑后旧回执不会静默复用。
    # ⑮ 只读 IMPLEMENTATION_AUDIT（输入），不再跑这些 checker。
    "lib/web/implementation_contract.py": {"code", "audit", "mathproof"},
    "lib/web/upstream_review.py": {"audit", "mathproof", "verify"},
    "lib/web/check_implementation_contract.py": {"code", "audit", "mathproof"},
    "lib/web/audit_probe_execution.py": {"audit", "mathproof"},
    "config/implementation_contract.json": {"code", "audit", "mathproof"},
    "lib/delivery/browser_probe.py": {"demo"},
    "lib/delivery/browser_probe.js": {"demo"},
    # 创新门禁的**开关**：文件存在 = ③⑤ 的机械地板要跑台账核对。
    #   开关本身也是判据 —— 加/删它必须让 ③⑤ 的裁决失配（否则旧回执会按"没开"的
    #   旧结论复用，台账再坏也拦不住）。⑫ 不跑台账，故不在表内。
    "config/innovation.json": {"review", "audit"},
    # 子 agent 角色定义是面板判据：改了 verify-*/review-* 的 prompt，旧回执不能静默复用。
    "config/agents.json": {"literature", "analysis", "review", "audit", "robustness",
                           "code", "drawio", "figreview", "write", "mathproof",
                           "cross", "rubric", "verify", "demo"},
    # 问题契约：④ 写、⑤/⑪/⑫/⑮ 读；检查器与文档变了必须让这些阶段失配，
    # 否则旧回执会按旧契约语义复用。
    "lib/problem_contract": {"code", "audit", "robustness", "drawio", "figreview",
                             "write", "format", "cross", "rubric", "verify"},
    "config/problem_contract.json": {"code", "audit", "robustness", "drawio", "figreview",
                                     "write", "format", "cross", "rubric", "verify"},
    "docs/PROBLEM_CONTRACT.md": {"code", "figreview", "write", "format",
                                 "cross", "rubric", "verify"},
    # 角色化结构装配器：⑨ 生成、⑭/⑮ 读 structure.json；改判据必须让这些阶段失配。
    "lib/paper_structure": {"write", "format"},
    # English content plan/terms/figure-table coverage: ⑨ writes, ⑭ checks.
    "lib/paper_content": {"write", "format"},
    "lib/publication/task_documents.py": {"analysis", "review"},
}

# 这张表（以及 `_REFERENCE_USERS`）**按历史访问证据手维护** —— 新阶段/新引用不会自动进表。
#   已知真空（与 docs/KNOWN_GAPS.md 的 G2 同族）：`lib/delivery` 的判据不在任何 instructions
#   指纹里。为什么可以接受：交付件的**链尾**打包（`_collect_outputs(final=True)`）永远用当前
#   代码重跑 `check()`，旧回执骗不过那一次；受影响的是 ⑫ 的交付内容组与 ⑮ 的终件组 ——
#   改 `lib/delivery` 的判据后，显式从 ⑨ 或 ⑮ 重跑一次即可（改 content_quality 的模块级表同理）。

# `skills/_references/**` → **真正读它的阶段**。为什么拆掉"整目录"：
#
# 不能用 `ins = [..., "skills/_references", ...]` —— **整个目录**进每个阶段的指纹。
# 后果：往 `math_modeling_norms.md` 加一节「行文用词：不要用故」（一条**只管论文措辞**的
# 规矩）⇒ 目录哈希变 ⇒ **全部 16 个阶段**的「做法要求」指纹一起变。生产阶段有 stale
# 宽待保着（只标 `done(stale-instr)`，不重跑）；**门禁不享受宽待**（见 `_input_split`
# 的说明：判据一变必须重判）⇒ ③⑤ 真的从头重判一遍。这条规矩跟建模评审毫无关系。
#
# 与 `_LIB_INSTRUCTION_USERS` 同一套办法、同一套纪律（上面的两条，此处不重复）：
# 表的依据 = **会话原始记录里的每一次工具调用**（`tmp/deps_classify.py`，含 PowerShell）。
# （不能用"运行日志里的真实文件访问"当依据 —— 那个依据是**残的**，见上面 `_LIB_INSTRUCTION_USERS`
#   那段：日志只记七个工具名。按完整记录**重核过这张表**：成员一条不改，
#   下面这些数字随之更新为"真读了内容"的口径。）
# 各阶段的访问量表：
#
#   阶段            带路径的工具调用   norms  discipline
#   ② 建模设计          4210           18       11
#   ③ 建模评审门禁       2883           38        5
#   ④ 编码计算          2697            0       15
#   ⑦ 技术路线图         1481            0*       7      （*探过 1 次，没读内容）
#   ⑨ 论文撰写          1423            2        3
#   ⑤ 结果可信度审计     1396          **0**   **0**    ← 两条都 ≥50 且零命中 ⇒ 敢摘。
#                                                      这个"0"是**按完整记录重新核过**的
#                                                        （只按日志算时依据是残的）
#   ⑧ 绘图门禁          1305            0        4
#   ⑥ 稳健性            1017            0        8
#   ⑭ 排版与版式         1013            0        1
#   ⑩ 数学论证门禁        124            4        0
#   ① 文献定向           114            7        3      ← 命中是真的，但访问量本就小 ⇒ 保守给全
#   ⑫⑬⑭⑮⑯              从未运行                  ⇒ 无证据 ⇒ 保守给全
#
# `internal_leak_words.md` 全阶段 0 命中，但**不是**没人用：它的消费者是 SKILL 文本里
# 点名它的那两个阶段（`skills/15Verification/SKILL.md` 两处、`skills/9Paper-writing/SKILL.md` 一处）
# —— 摘"零命中"要靠这个交叉证据，不能只看访问记录。
# 同一份记录也把 `_LIB_INSTRUCTION_USERS` 的三条"零命中"**证伪了**（见那段注释）：
#   "零命中 ⇒ 摘"这个方法本身没问题，问题在**依据残了** —— 换依据重核之后，这里一条没改。
_REFERENCE_USERS_DEFAULT = {"cross", "verify", "rubric", "fix", "demo", "literature"}

_REFERENCE_USERS = {
    "math_modeling_norms.md": {"literature", "analysis", "review", "write", "mathproof"},
    "stage_discipline.md": {"literature", "analysis", "review", "code", "robustness",
                            "drawio", "figreview", "write", "format"},
    "internal_leak_words.md": {"write", "verify"},
    "gate_reporting.md": {"drawio", "figreview", "write", "format", "verify"},
    "SKILL.md": set(),          # `_references/` 的目录索引，记录里无人读
}
# 上面每条都并入"证据不足"的阶段 —— 纪律①：给多了只是多跑一轮，给少了会让阶段漏掉真变化。
_REFERENCE_USERS = {f: users | _REFERENCE_USERS_DEFAULT
                    for f, users in _REFERENCE_USERS.items()}


# 前序报告：哪些**不必**进本阶段的输入指纹

# `_input_split` 的默认是"**所有**前序阶段的报告全收"（保守，见下面的纪律）。这条默认
# 有一个代价：**上游阶段写自己的报告，会把所有后继阶段一起作废** —— 哪怕它报告里说的
# 那件事一个字没变。⑬⑭ 正卡在 ⑮ 前面，于是每次 ⑬/⑭ 落笔（哪怕它判"判词不属实、不动稿"，
# 报告照样重写一份）⑮ 就失配一次；`_back_to_judge` 的「⑬ 有没有动稿」判据读的也是这份
# 指纹 ⇒ ⑬ 自己的记录成了"改过稿"的自证（同 `lib/web/receipt_ledger.py` 那句「**返修记录不许
# 自证**」）。⑭ 的输入里 ⑬ 的返修记录同理 —— 那是 ~2h 一次的空跑。
#
# 摘的依据与纪律（与上面两张表同一套，`tmp/deps_classify.py` 那条线）：
#   依据 = **开发会话原始记录里的每一次工具调用**（按本工作区归档的会话记录），
#   不是 `web_run.log`（那份只记 7 个工具名，是残的）。
#   统计口径（"提过这个报告名"的调用次数 / 该阶段可认身份的会话数）：
#     ① ⑬ fix（4 个会话）：只碰自己的 FIX_REPORT.md。
#     ② ⑭ format（5 个会话）：**0 次**提到 FIX_REPORT.md —— 它只排 paper/，不关心 ⑬ 说了什么。
#     ③ ⑮ verify（3 个会话）：FIX_REPORT.md **1 次**、FORMAT_REPORT.md **1 次** ——
#        都是 `Get-Content ... -First 200 / -Tail 14`，当**上下文**扫一眼，不是它的判据来源。
#
# 为什么摘了**不会漏掉真变化**（这条是关键，不是"零命中就摘"）：
#   ⑬ 除了报告只有 `paper/`；⑭ 除了报告只有 `paper/`、`paper_appendix/`、
#   `reports/SUBMISSION_MANIFEST.json`、`运行说明.md`（见 `ARTIFACTS`）。而这些**全都**
#   在 ⑮ 的输入里（附录与提交件这次一并补上，见 `_EXTRA_INPUT_PATHS`）——
#   报告只是叙述"改了什么"，东西本身已经由产物那一份盯着了。
#   ⇒ 摘掉叙述**不会**让任何一个真改动漏网；反过来，叙述重写不再冒充"审查对象变了"。
_REPORT_INPUT_EXCLUDE = {
    "format": {"FIX_REPORT.md"},                      # ⑭ 只排 paper/，从不读 ⑬ 的记录
    "verify": {"FIX_REPORT.md", "FORMAT_REPORT.md"},  # ⑮ 的两份"都只是扫过一眼"
}

# 阶段 → 除前序报告外还要算进输入的路径（补的是"真在看、但不在指纹里"的东西）。
# ⑮ 验收逐项对账的就是提交件本身，而 `paper_appendix/`（附录A.pdf 的 LaTeX 工程）、
#   `reports/SUBMISSION_MANIFEST.json`（提交清单）、`运行说明.md` 原本不在指纹里 ——
#   改了附录，⑮ 的回执照样判"新鲜"；下表把它们补进来（给少了那一侧，与上面的"给多了"一起修）。
_EXTRA_INPUT_PATHS = {
    # 创新台账拆成四份：② design / ④ measurement / ⑥ robustness / ⑨ paper，
    #   ⑤ 的复核仍是独立的 INNOVATION_AUDIT.json。这里只把**该阶段只读**的那几份
    #   放进输入指纹：每份文件只由它的拥有者写，所以不会出现"跑完自己失配"。
    "review": ["reports/INNOVATION_LEDGER.json"],
    "code": ["reports/INNOVATION_LEDGER.json", "reports/METHODS.json"],
    # ⑤ 也做图 spec claim/statistics 的早期核对：spec/brief/lock 变了必须重审，
    # 否则旧回执会按旧 claim 放行（这正是 FIG-06/07 到 ⑧ 才暴露的那条缝）。
    "audit": ["reports/INNOVATION_LEDGER.json", "reports/INNOVATION_MEASUREMENT.json",
              "reports/IMPLEMENTATION_CONTRACT.json", "reports/IMPLEMENTATION_EVIDENCE.json",
              "reports/PROBLEM_CONTRACT.json",
              "figures/DATA_MANIFEST.json", "figures/*.lock.json",
              "reports/CLAIMS.json", "reports/panel_candidates.json"],
    "robustness": ["reports/INNOVATION_LEDGER.json", "reports/INNOVATION_MEASUREMENT.json",
                   "reports/INNOVATION_AUDIT.json", "reports/PROBLEM_CONTRACT.json",
                   "figures/DATA_MANIFEST.json", "figures/*.lock.json",
                   "reports/CLAIMS.json"],
    # ⑨ 的结构计划来自读题事实与运行期 profile；两者原先不在指纹里，这里补上。
    "write": ["reports/INTAKE.json", "runtime/effective_profile.json",
              "reports/INNOVATION_LEDGER.json", "reports/INNOVATION_MEASUREMENT.json",
              "reports/INNOVATION_ROBUSTNESS.json", "reports/INNOVATION_AUDIT.json",
              "reports/IMPLEMENTATION_CONTRACT.json", "reports/IMPLEMENTATION_AUDIT.json",
              "reports/PROBLEM_CONTRACT.json", "reports/FIGURE_PLAN.md"],
    # ⑩ 只审论文，但它必须读 ⑤ 已认证的实现契约/证据/复核；这几份变了，旧论文裁决
    #   可能仍在给旧代码背书 —— 必须重判。⑩ 自己不再把 code/ 当主要审计对象。
    "mathproof": ["reports/IMPLEMENTATION_CONTRACT.json",
                  "reports/IMPLEMENTATION_EVIDENCE.json",
                  "reports/IMPLEMENTATION_AUDIT.json"],
    # ⑬ 现在会按 IMPLEMENTATION_AUDIT 判断“中心公式能不能改”；⑪ 也可能核对跨问公式。
    #   不让它们随认证变化重跑，就会拿旧认证改新公式。
    "cross": ["reports/IMPLEMENTATION_CONTRACT.json", "reports/IMPLEMENTATION_AUDIT.json",
              "reports/PROBLEM_CONTRACT.json"],
    "fix": ["reports/IMPLEMENTATION_CONTRACT.json", "reports/IMPLEMENTATION_AUDIT.json"],
    # ⑭ 只读 ⑦ 的图计划（正文/附录归属），不能自己改 plan；plan 变了必须重判排版。
    "format": ["reports/FIGURE_PLAN.md", "reports/PROBLEM_CONTRACT.json"],
    # ⑦/⑧ 的图清单与图意契约：改了 task list / claim / recipe，图和门禁都必须重判。
    # ④/⑦ 解耦后还要看数据包与 spec：④ 重出 bundle、改了字段/claim，⑦ 必须重渲。
    # 锁文件按图逐个存在，下面 `_input_paths` 里用 glob 动态补（不能写死名单）。
    # ④ 的任务清单是 ⑦ 的输入；⑦ 自己的 FIGURE_PLAN.md 是输出，不能列进 ⑦ 的输入
    # （否则 ⑦ 写完 plan 就把自己的输入指纹改了，run_stage 会判 unverified）。
    "drawio": ["reports/FIGURE_TASKS.md", "reports/CLAIMS.json",
               "reports/METHODS.json", "reports/IMPLEMENTATION_NOTES.json",
               "reports/PROBLEM_CONTRACT.json",
               "reports/panel_candidates.json", "reports/FIGURE_POLISH_QUEUE.json",
               "runtime/effective_profile.json", "config/delivery.local.json",
               "figures/data", "figures/DATA_MANIFEST.json",
               "skills/research-figures/director",
               "skills/research-figures/atlas/atlas_runtime",
               "skills/research-figures/atlas/figures/data",
               "skills/research-figures/atlas/panel_registry.json",
               "skills/research-figures/PHASE1C_CONTRACT.md",
               "skills/research-figures/diagrams"],
    "figreview": ["reports/FIGURE_TASKS.md", "reports/FIGURE_PLAN.md",
                  "reports/METHODS.json", "reports/IMPLEMENTATION_NOTES.json",
                  "reports/METHOD_INVENTORY.json", "reports/MECHANISM_DECISIONS.json",
                  "reports/PROBLEM_CONTRACT.json",
                  "reports/panel_candidates.json",
                  "reports/FIGURE_CONTEXT.json", "reports/FIGURE_LABELS.json",
                  "figures/manifest.json",
                  "figures/data", "figures/DATA_MANIFEST.json", "figures/spec",
                  "figures/composite_plan.json",
                  "figures/make_composites.py",
                  "reports/CLAIMS.json", "reports/figure_map.json",
                  "reports/panel_plan.json", "reports/VISUAL_REVIEW.md", "reports/synth_registry.json",
                  "skills/research-figures/director",
                  "skills/research-figures/atlas/atlas_runtime",
                  "skills/research-figures/atlas/figures/data",
                  "skills/research-figures/atlas/panel_registry.json",
                  "skills/research-figures/PHASE1C_CONTRACT.md",
                  "skills/research-figures/diagrams"],
    "verify": ["paper_appendix", "reports/SUBMISSION_MANIFEST.json", "运行说明.md",
               "reports/FIGURE_PLAN.md",
               "figures/data", "figures/DATA_MANIFEST.json", "figures/spec",
               "figures/composite_plan.json",
               "figures/make_composites.py",
               "reports/INNOVATION_LEDGER.json",
               "reports/INNOVATION_MEASUREMENT.json", "reports/INNOVATION_ROBUSTNESS.json",
               "reports/INNOVATION_PAPER.json", "reports/INNOVATION_AUDIT.json",
               "reports/IMPLEMENTATION_CONTRACT.json", "reports/IMPLEMENTATION_EVIDENCE.json",
               "reports/IMPLEMENTATION_AUDIT.json", "reports/PROBLEM_CONTRACT.json"],
}


def _tool_dirs():
    """`config/runtime.local.json` 里配的外部工具目录（texlive/pandoc/drawio…）。读不到 = 空。"""
    try:
        cfg = json.loads((ROOT / "config/runtime.local.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    dirs = cfg.get("tool_directories") if isinstance(cfg, dict) else None
    return [d.strip() for d in (dirs or []) if isinstance(d, str) and d.strip()]


def _tool_identity(path):
    """把一个工具目录折成 `(名字, 版本)` —— **不看盘符与父目录**。

    `D:\\texlive\\2026\\bin\\windows` → `("texlive", "2026")`；
    `E:\\pandoc\\pandoc-3.6.4` → `("pandoc", "3.6.4")`。
    找不到版本号的（自己手工放的一堆二进制）退回末级目录名、版本记 `""` ——
    那种情况挪目录仍会让指纹变，这是**明知**的取舍（没有版本就只剩路径可认）。
    """
    parts = [p for p in Path(path).parts if not re.fullmatch(r"[A-Za-z]:[\\/]?", p)]
    for i, part in enumerate(parts):
        m = re.search(r"\d+(?:\.\d+)*", part)
        if m:
            name = parts[i - 1] if i else (part[:m.start()].strip("-_ .") or part)
            return name, m.group(0)
    return (parts[-1] if parts else str(path)), ""


def _env_identity():
    """解释器与工具链的**身份**（版本口径）——**不含它们在盘上的位置**。

    为什么要有它（见 `_input_paths` 里那条）：不这么做就得把
      `config/runtime.local.json` **整份按字节**哈希进 ④ 及下游的输入指纹。可那文件的内容
      就是几条**本机绝对路径**（python 在哪、texlive/pandoc/drawio 在哪）——
      换盘符、换安装目录、重装到别处，**字节变了而事实没变** ⇒ 整条链从 ④ 起重跑
      （④ 是小时级）。这正是「改一处怎么又整链重跑」那一类：**把指针当成了事实**。
    所以哈希事实而不是位置：解释器版本 + 每个工具目录的 (名字, 版本)。工具升级 ⇒ 变（该变）；
      换个目录装同一个版本 ⇒ 不变（不该变）。
    """
    bits = [f"python={sys.implementation.name}{'.'.join(map(str, sys.version_info[:3]))}"]
    for d in _tool_dirs():
        name, ver = _tool_identity(d)
        bits.append(f"{name}@{ver or '?'}")
    return ";".join(bits)


def _stage_index(sid, stages=None):
    """该 id 在**当前链**里的下标；不在链里返回 `None`。

    不许写成 `next(i for i, s in enumerate(STAGES) ...)` —— 阶段链是**可裁剪**的
      （回归用例常把 `STAGES` 换成单个阶段，真实链也可能被换题/回退改短）：
      链里没有 `code` / `write` 时它会抛 `StopIteration`，而那两个异常类**自己的 `str()` 是空的**
      ⇒ `run_all` 的兜底 except 记成「驱动异常：」+ 什么都没有 ⇒ 面板上一个查不出原因的黄灯。
      三个 `never_collects` 用例就是被它噎住的 —— 链在门禁之前就崩了，
      而 `assert_not_called` 照样通过 ⇒ 那三条断言**恒真**。
    """
    for i, s in enumerate(STAGES if stages is None else stages):
        if s["id"] == sid:
            return i
    return None


def _has_figure_manifest() -> bool:
    """New data contract is active once ④ writes ``figures/DATA_MANIFEST.json``.

    Legacy workspaces (only ``figures/spec``) keep the old ownership until ④
    reruns, so their receipts and ⑦ inputs do not suddenly lose the spec.
    """
    return (ROOT / "figures" / "DATA_MANIFEST.json").is_file()


def _input_paths(stage):
    """本阶段「产物所依据的事实」的**路径清单** —— `_input_split` 那半份指纹就是它的哈希。

    单独抽出来是为了**可测**：`regression/test_stale_noise.py` 要断言「某份报告摘掉之后
      没有任何真产物漏网」（`test_dropping_a_record_loses_no_deliverable`），而那需要看
      **清单**，不是看哈希值。行为一字未变（同一个列表进同一个 `fingerprint`）。
    """
    index = _stage_index(stage["id"])
    i_code = _stage_index("code")
    art = ["request", "data", "plan.md"]
    # 前序报告**按阶段各摘各的**：默认全收（保守），只摘 `_REPORT_INPUT_EXCLUDE` 里
    #   有证据、且"报告说的东西已经由产物那一份盯着"的那些（见那张表的说明）。
    _skip_reports = _REPORT_INPUT_EXCLUDE.get(stage["id"], ())
    for previous in STAGES[:index]:
        rep = previous["report"]
        if rep in _skip_reports:
            continue
        art.append("paper" if rep.startswith("paper") else "reports/" + rep)
    art += _expand_rels(_EXTRA_INPUT_PATHS.get(stage["id"], []))
    if stage["id"] in {"write", "format", "verify"} and (ROOT / TASK_CONTRACT_PATH).is_file():
        try:
            tracks_task_documents = bool(read_task_documents(ROOT))
        except ValueError:
            tracks_task_documents = True
        if tracks_task_documents:
            art.append(TASK_CONTRACT_PATH.as_posix())
    if stage["id"] == "verify" and (ROOT / upstream_review.REVIEW_REL).is_file():
        art += [upstream_review.REVIEW_REL, impl_contract.CONTRACT_REL]
    if stage["id"] == "verify" and (ROOT / layout_review.REPORT_REL).is_file():
        art.append(layout_review.REPORT_REL)
    # Legacy workspaces have only spec (④ wrote it).  Keep it in the figure
    # stages' inputs until the next ④ run emits DATA_MANIFEST.json; otherwise
    # old receipts would look stale for a contract they never ran under.
    if not _has_figure_manifest():
        art = [p for p in art if p != "figures/DATA_MANIFEST.json"]
        if stage["id"] in ("audit", "robustness", "drawio", "figreview"):
            art.append("figures/spec")
    if stage["id"] in ("drawio", "figreview", "verify"):
        # 一图一锁，名单由盘上现算；新增/删除一张图也会让指纹变。
        art += [p.relative_to(ROOT).as_posix()
                for p in sorted((ROOT / "figures").glob("*.lock.json"))]
    if stage["id"] == "write":
        # 结构计划依赖模板角色表与默认 profile；它们变了必须让 ⑨ 失配。
        tpl = _paper_template_id()
        if tpl:
            tdir = ROOT / "skills/9Paper-writing/templates" / tpl
            for rel in ("roles.json", "structure.default.json"):
                p = tdir / rel
                if p.is_file():
                    art.append(p.relative_to(ROOT).as_posix())
    if any(s["id"] == "code" for s in STAGES[:index]):
        art += ["code", "results"]
        # `figures/` **刻意不在**这里（`skills/8Figure-gate/SKILL.md` 说的"它搬过家"就是这件）：
        #   画图脚本住 `figures/make_figures.py`，而图的内容里没有任何数值结论 ——
        #   把它算进输入指纹，改一行配色就要连锁重跑 ⑤⑥⑦⑧。图谱自己靠
        #   `lib.visualization.evidence` 的登记表（脚本/数据/配置的签名）判"过期了要重渲"，
        #   比整目录哈希精确。脚本若被写进 `code/` 就落回这个指纹里 ⇒
        #   `regression/test_stale_noise.py::test_the_data_figure_script_lives_under_figures` 抓它。
    if i_code is not None and index >= i_code:
        # 依赖决定所有数值结果 —— 那是**事实**变了，不是要求变了。
        # `config/runtime.local.json` **不在**这里：它是"工具装在哪"的
        #   **指针**（本机绝对路径），按字节哈希进去 ⇒ 换盘符/换安装目录就把 ④ 及下游整条链
        #   重跑一遍。改成在 `_input_split` 末尾按**身份**（版本）计入，见 `_env_identity`。
        art += ["requirements.txt", "requirements.lock.txt"]
    # 裁决侧车（`<report>.verdict.json`）**不放这里** —— 它是本阶段的**产物**，不是输入。
    #   放进去会让阶段自我失效：跑完写出侧车 → 输入指纹变了 → 下一句 `_input_digest(stage)
    #   != inputs` 判定「执行期间输入被改动」→ 整链 UNVERIFIED 硬挂（会把 22 个用例打红）。
    #   侧车已经在 `_output_digest` 里（那边才是它该在的地方）。
    return art


def _input_split(stage):
    """把阶段的输入拆成两半。**它们失效的语义完全不同，混在一起是错的。**

    - `artifacts`（返回第 1 项）——**产物所基于的事实**：题面/数据/plan/前序阶段的报告/
      code/结果/解释器环境。变了 ⇒ 产物真的可能过期，**必须重做**。
    - `instructions`（返回第 2 项）——**做法要求**：本阶段的 SKILL、`_references`、工作区说明
      `AGENTS.md`、驱动发给它的注入指令、各模块与规范文档。变了 ⇒ 产物**可能**
      要按新要求重做 —— 但「要不要」是**价值判断**，驱动判不了：改一个错别字和改一条门禁
      规则，在字节层面一模一样。

    两半混在同一个 digest 里时，后果有两个，都很疼：
      ① **改一个错别字 = 全链从零重跑**（其中 code 一步就是小时级）；
      ② **人手工认证过的产物，会被一句文档改动推翻** —— 而「人手工修好 agent 改不过的东西」
         正是 `attest` 存在的理由，等于它的出口被它自己要修的那件事堵死了。

    现在的处置：
      · `artifacts` 变了 → 照旧**自动重做**（这是真的过期，没得商量）；
      · `instructions` 变了 → 贵的生产阶段**只标记不重跑**（状态 `done(stale-instr)` +
        `state["stale_instr"]`），由人看着标记决定要不要按新要求重来；
      · **门禁也走同一条路**：不能把门禁排除在外（「重做便宜、判据一变
        必须重判」），但那条理由自相矛盾 —— 既然承认「字节层面分不清错别字与判据变更」，
        就不该对门禁假定分得清。那样做的代价：加一条只管论文措辞的规矩，把 ③ 建模评审门禁
        整段拉起来重判。现在统一为**只标记、不重跑**；**事实（artifacts）变了仍旧自动重跑**
        —— 那是「论文里的数与你交出去的代码不是一回事」的唯一防线。
    """
    index = _stage_index(stage["id"])
    i_write = _stage_index("write")
    i_code = _stage_index("code")

    # artifacts：题目给的事实 + 上游产物 + 环境

    art = _input_paths(stage)

    # instructions：做法要求

    ins = ["skills/" + stage["skill"], "AGENTS.md"]
    # `skills/_references` **按文件**给，不再是整目录—— 见 _REFERENCE_USERS
    #   上面那段：整目录进指纹会让该目录下任何一次编辑命中**全部 16 个阶段**，而门禁不享受
    #   stale 宽待 ⇒ 改一条只管论文措辞的规矩也要把 ③⑤ 拖起来真重判。
    for _ref, _users in _REFERENCE_USERS.items():
        if stage["id"] in _users:
            ins.append("skills/_references/" + _ref)
    # 库/规范：**按阶段真实依赖**给，不再是"≥④ 一律打包"（见 _LIB_INSTRUCTION_USERS 的表）
    for path, users in _LIB_INSTRUCTION_USERS.items():
        if stage["id"] in users:
            ins.append(path)
    # ⑫ 只读上游裁决 + 风味审查，不再自动跑内容检查器（创新/骨架/图计划/结果契约）；
    #   那些判据由各自的阶段/门禁自检，改判据只让对应阶段失配。
    if i_write is not None and index >= i_write:
        ins += ["lib/publication", "config/publication.json",
                "config/publication.apmcm-2026.json", "config/publication.mcm-icm-2026.json",
                "docs/PUBLICATION.md",
                "docs/CUMCM_2026_REQUIREMENTS.md", "docs/WRITING_QUALITY.md"]
    if stage.get("gate"):
        ins += ["docs/CONTENT_QUALITY.md", "config/content_quality.json"]
    ins_fp = fingerprint(ROOT, ins) + ":" + _prompt_fingerprint()
    if stage.get("gate"):
        ins_fp += ":" + _gate_logic_fingerprint()   # 裁决逻辑就是判据，一变必须重判
    # 内容侧阶段（判内容的与按判词改文字的）**不看版式侧**：
    #   `14Layout-and-format` 排在它们**之后**，而它独占 `paper/_base/`（导言区）并重编 PDF。
    #   若仍按整份 `paper/` 判，它每动一次版式就作废一次 10/11/12/13 的回执 ⇒ 下一轮
    #   重修 13→14→15（14 一次 ~2h）。
    #   ⇒ 对这四个阶段，**版式侧的文件不进输入指纹**；`paper/sections/`、`main.tex`（含摘要）、
    #     `references.tex` 这些**内容**照旧算 —— 所以 13 真改了文字，10/11/12 仍会被判失效。
    #   `15Verification` **不在**这个名单里：它要看的正是最终成品（含版式）。
    excl = list(_DERIVED_RESULT_FILES)
    if stage["id"] in _CONTENT_SIDE_STAGES:
        excl += list(_LAYOUT_OWNED_PATHS)
    # ⑮ 的输入含 `paper_appendix`（它要核对附录）；但 ⑯ 之后的合法附录改动
    #   不该让它在下一轮重启时重跑 —— 排除 demo 的领地（见 `_DEMO_OWNED_PATHS`）。
    if stage["id"] == "verify":
        excl += list(_DEMO_OWNED_PATHS)
    art_fp = fingerprint(ROOT, art, exclude=excl)
    if stage["id"] == "verify" and layout_review.REPORT_REL in art:
        try:
            asset_fp = layout_review.current_asset_version(ROOT)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            asset_fp = "UNVERIFIED"
        art_fp = hashlib.sha256(f"{art_fp}:{asset_fp}".encode("utf-8")).hexdigest()
    # 解释器/工具链按**身份**计入，不按"装在哪"（见 `_env_identity`）：
    #   ④ 及下游的数值结果取决于**哪个版本**的 python 与求解器，不取决于它的盘符。
    if i_code is not None and index >= i_code:
        art_fp += ":" + _env_identity()
    return art_fp, ins_fp


def _input_digest(stage):
    art, ins = _input_split(stage)
    return art + ":" + ins


# 版式改动不作废内容判据

# ⑭排版只做版式手术（浮体/间距/表宽/页数压缩），它改完**不该**把
# ⑩数学论证门禁 / ⑪跨问一致性 / ⑫评分标终审 拉回来重判 —— 排版不改正确性。
# 代价：⑭ 每次落笔 `paper/sections/*.tex`（例如式(14) 后的 `\par\vspace{9pt}`），
# 收尾复验就要把三个内容判官各重跑一遍（十几分钟 ×3），而它们判的东西一个字没变。
#
# 判据不能是"⑭ 跑过没有"（那会把**⑬ 刚返修过**的情形一起吃进去 —— ⑫ 必须复评！），
#   所以 ⑭ 跑完时**盖一个戳**：`paper/` 的**内容视图**（与内容判官看到的同一套排除规则）的指纹。
#   「被版式覆盖」= 当前内容视图指纹 == 戳 ⇒ 说明**此后没人再改过正文**，只有 ⑭ 动过版式
#   ⇒ 内容判官的旧裁决仍然有效，不重判。
#   ⑬ 一改正文，指纹就与戳不符 ⇒ 照旧重判（这条是安全的那一侧，不能松）。
# 已知代价（明确接受）：⑭ 压页数时若真**删了段落**，内容判官也不会重判 ——
#   字节层面分不清"删段"与"挪浮体"。痕迹留在 `state["layout_superseded"]` 与日志里，
#   需要时手动从该阶段重跑。
_CONTENT_JUDGE_STAGES = ("mathproof", "cross", "rubric")


def _later_paper_owner(stage, owners=None):
    """本阶段**之后**有没有「拥有 `paper/` 且回执有效」的阶段？返回它的 id，否则 None。

    = 「论文此后又被合法打磨过（⑬ 按判词返修 / ⑭ 排版与版式）」这件事的机器判据。
    只比**事实半份**（`artifacts` + `outputs`），**不比 `instructions`** —— 改一条共享的做法
    要求（`AGENTS.md`）不该让这条失效；与 `_taken_over_by` 用的是同一套判据。

    为什么要有它：⑩⑪⑫ 是**内容判官**，它们判完就是内容定稿；
      之后 ⑫⑬⑭ 只打磨措辞与版式，却因为「它读的那个 `paper/sections/*.tex` 字节变了」被
      拉回来重判 —— 口径：「11 过后，已经表示正文就是没问题了，12 和 13 只是打磨一下语句，
      那肯定和之前做的对不上啊」。判据放在**命令序列**上（"此后只有打磨者动过论文"），
      而不是"哪个文件变了"——字节层面分不清打磨与改内容。
    """
    store = _receipt_store()
    for ostage in STAGES[STAGE_IDX[stage["id"]] + 1:]:
        if "paper" not in ARTIFACTS.get(ostage["id"], []):
            continue
        if owners is not None and ostage["id"] not in owners:
            continue
        orec = store.records.get(ostage["id"]) or {}
        try:
            oart, _oins = _input_split(ostage)
            oout = _output_digest(ostage)
        except Exception:                       # noqa: BLE001 —— 判据算不出来就当他没打磨
            continue
        if (orec.get("artifacts") == oart and orec.get("outputs") == oout
                and _artifact_ok(ostage)):
            return ostage["id"]
    return None


def _polisher_owners(sid):
    """该内容判官的"打磨者"名单 —— **单一出处**（`_layout_superseded` 与它那条日志都读这里）。

    为什么要有这个函数：「谁算打磨者」只能有一个地方知道。名单若同时写进
      `_layout_superseded` 和 `_back_to_judge` 的日志各一份 ⇒ 两处真值就会漂
      （`cross` 的名单收成 `("format",)` 后，日志还可能在说"此后只有⑬⑭打磨过论文"）。
    """
    # `rubric` 与 `cross` 都**只认 `format`**：
    #   · ⑫（rubric）判完就结束了，⑬ 只是它的**工具步骤** ⇒ ⑬ 改完必须回 ⑫ 复评，
    #     所以 ⑬ 不能算"不重判的打磨者"（把 `fix` 算进去会静默掐掉那条设计路径）。
    #   · ⑪（cross）：⑪ 把 claim 判词交给 ⑬ 时它自己还没结束 ⇒ ⑬ 的改动作废它的裁决 ⇒ 必须回评。
    #     代价：⑬ 可能把附录表里的 `\mp0.013` 改成 `-0.013/+0.020`（**动了数值**），
    #     而那条判词正是 ⑪ 为这张表提的，却没人复查。
    #   · `mathproof`（⑩）保留 `("fix","format")` —— 它不在 `_FIX_HANDOFF_JUDGES` 里，
    #     从不把判词交给 ⑬，所以 ⑬ 对它而言确实只是打磨。
    return ("format",) if sid in ("rubric", "cross") else ("fix", "format")


def _layout_superseded(stage):
    """内容判官的裁决是不是**仍然有效**（此后只有打磨者动过论文）？是 → 不重判。

    谁算"打磨者"**一律看 `_polisher_owners`**（单一出处）：
      · ⑫评分标终审 / ⑪跨问一致性 → **只有 `format`**。⑬ 对这两关都不是"打磨者"：
        对 ⑫ 它是**工具步骤**（「13 只是负责处理 12 的工具步骤…当 12 没过，
        就亮黄灯，等待 13 处理后再返回 12」）；对 ⑪ 是同样的关系，口径也明确：
        「13、14 只打磨，但是 **11 这里还没结束**」⇒ ⑬ 改完必须回 ⑪ 复评。
      · ⑩数学论证门禁 → `fix`、`format`：⑩ 从不把判词交给 ⑬（不在 `_FIX_HANDOFF_JUDGES`），
        所以 ⑬ 对它而言确实只是打磨 ⇒ 不重判。
    """
    sid = stage["id"]
    if sid not in _CONTENT_JUDGE_STAGES:
        return False
    return _later_paper_owner(stage, owners=_polisher_owners(sid)) is not None


_APPENDIX_SECTIONS = ("paper_appendix/sections", "paper_appendix/main.tex")


def _appendix_sections_digest():
    """附录正文的当前指纹（只给“⑬ 只改了附录”这条交接判据用）。

    为什么不把 `paper_appendix/sections` 加进 ⑪/⑫ 的**输入指纹**：
    ⑯ demo 会合法改写 `paper_appendix/sections/A_appendix.tex`（插入展示节、顺延图号）。
    一旦进指纹，每次完整重跑都会让 ⑪/⑫ 失效 ⇒ ⑪→⑫→⑬→…→⑯ 永续环，
    正是 `_DEMO_OWNED_PATHS` 当初要堵的那条。这里改成**只在交接那一刻记基线**：
    ⑬ 真改了附录、而该门禁的输入指纹又只看 `paper/` 时，用基线强制它回评一次。
    """
    try:
        return fingerprint(ROOT, list(_APPENDIX_SECTIONS))
    except Exception:                       # noqa: BLE001 —— 判据算不出来时不要拦住返修
        return ""


def _handoff_appendix_moved(ret_sid):
    """⑬ 是否改过附录，而当前门禁的输入指纹看不到它？

    ⑮ 的输入虽然含 `paper_appendix`，但 `A_appendix.tex` 在 `_DEMO_OWNED_PATHS`
    里被排除（防 ⑯ 的合法改写造成永续环）⇒ ⑬ 只改这个文件时 ⑮ 也看不见。
    交接基线只在“⑪/⑫/⑮ → ⑬ → 回来”这段存在，⑯ 在其后，故不会误伤 demo。
    """
    if ret_sid not in ("cross", "rubric", "verify"):
        return False
    before = str(state.get("fix_handoff_appendix") or "")
    if not before:
        return False
    now = _appendix_sections_digest()
    return bool(now and now != before)


def _review_object_stale(stage):
    """该阶段的**审查对象**（artifacts + 自己的产物）是否已变 —— **不看 instructions**。

    为什么不能用 `store.matches`（整份 digest）判：只看指令变了的阶段会被标成
      `done(stale-instr)` 并且**刻意不重存回执**（见 `_input_split` 的宽待），于是整份
      digest 必然失配。用 matches 判的话，收尾复验会把它们统统重跑一遍 ——
      正好把「贵的阶段只标记不重跑」那套宽待整个抵消掉（改一处说明就会把 14Layout-and-format
      重跑了一遍）。这里只比 `artifacts` 与 `outputs`：**指令变了不算审查对象变了**。

    旧回执没有 `artifacts` 字段（值为 None）→ 与任何当前值都不等 → 照旧重跑，安全。

    内容判官的**例外**（口径「版式改动不作废内容判据」）：`paper/` 的
      内容视图与 ⑭ 离开时的戳一致（= 此后只有版式被改过）⇒ 它们的裁决仍然有效，
      **不算审查对象变了**。见 `_layout_superseded` 那段说明与它写明的已知代价。
    """
    rec = _receipt_store().records.get(stage["id"])
    if not isinstance(rec, dict):
        return True                       # 没跑过 → 当作需要跑
    if _layout_superseded(stage):
        state.setdefault("layout_superseded", set()).add(stage["id"])
        return False
    art, _ = _input_split(stage)
    return rec.get("artifacts") != art or rec.get("outputs") != _output_digest(stage)


def _save_receipt(stage, manual=False):
    """按当前盘面写回执。**所有写回执的地方都走这里。**

    三处各写各的迟早会漏字段 —— `artifacts`/`instructions` 是拆开存的两半，
    漏了就会让「只有指令变了」的宽待判定永远不成立（静默退回"一改就全跑"的老毛病）。
    """
    art, ins = _input_split(stage)
    _receipt_store().save(stage["id"], art + ":" + ins, _output_digest(stage),
                          state["run_id"], manual=manual,
                          artifacts=art, instructions=ins)
    # 刚按当前盘面重写过 = 它不再"按旧要求交付"，标记录到此为止。
    state["stale_instr"].discard(stage["id"])


# `figures/` 两侧都不进指纹（设计说明，别再写回整目录哈希）：
# · 把整目录算进输入，⑥ 往 figures/ 写稳健性图就会让 code/drawio 的回执全部失效，
#   而 code 自己的交付物一个没动；
# · 图的完整性 + 新鲜度由 figures/manifest.json 的逐张 sha256 与
#   `python -m lib.visualization audit` 负责；驱动再整目录哈希一遍是重复且更粗；
# · ④/⑦ 解耦后，数据图层（figures/data、spec、*.lock.json）由 ARTIFACTS["code"]
#   + figure_lock.py verify 盯；code/ 与 results/ 保留在 artifacts，因为它们变了数值真的会变。


def _output_digest(stage):
    rels = _expand_rels(ARTIFACTS.get(stage["id"], []))
    # A legacy ④ receipt includes figures/spec because ④ wrote it.  Keep that
    # hash stable until the next ④ run switches the workspace to DATA_MANIFEST;
    # the legacy ⑦ never owned it, so it must not enter ⑦'s output digest.
    if not _has_figure_manifest():
        rels = [r for r in rels if r != "figures/DATA_MANIFEST.json"]
        if stage["id"] == "code":
            rels.append("figures/spec")
        elif stage["id"] == "drawio":
            rels = [r for r in rels if r != "figures/spec"]
    # `figures/` 里**渲染出来的成品**刻意不进任何阶段指纹（输入侧见 _input_digest）：
    #   若把整目录 figures/ 塞进 code 的产物，再按 `ARTIFACTS["drawio"]` 白名单去排除
    #   drawio 写的图 —— 那个白名单是静态的，而**画什么图由题目决定**：
    #   上一题的 fig_flow_q1..q4 / fig_pipeline 根本不存在，而 drawio 真正写的
    #   fig_coupling / fig_geometry / fig_mesh / fig_shrink_coord 一个都没被排除。
    #   后果是第一轮跑完 drawio 后，续跑 code 时输出指纹必然失配 → 最重的阶段
    #   （小时级优化/仿真）从零重跑，并级联拖垮整条下游。
    #   ④/⑦ 解耦后**数据图层**是例外：`figures/data` / `figures/DATA_MANIFEST.json` /
    #   `*.lock.json` 是 ④ 的交付物（不含像素），必须进 ④ 的产物指纹 —— 否则 bundle 被改了 ④ 的
    #   回执照样算新鲜；`figure_lock.py verify` 再从语义上兜一层。
    #   成品图的**完整性 + 新鲜度**仍由 figures/manifest.json 逐张 sha256 + `python -m
    #   visualization audit` 负责（15Verification 会跑它）。
    if stage.get("gate"):
        rels.append("reports/" + str(Path(stage["report"]).with_suffix(".verdict.json")))
    excl = list(_DERIVED_RESULT_FILES)
    # ⑯ 的合法附录改动不算 write/format 的「产物被改」（见 `_DEMO_OWNED_PATHS`）。
    if stage["id"] in ("write", "format"):
        excl += list(_DEMO_OWNED_PATHS)
    if stage["id"] == "format" and not (ROOT / layout_review.REPORT_REL).is_file():
        rels = [rel for rel in rels if rel != layout_review.REPORT_REL]
    return fingerprint(ROOT, rels, exclude=excl)


def _invalidate_from(index):
    """作废 index 及之后**全部**阶段的回执。仅用于"输入源变更/用户指定重做"这类整体失效。"""
    _receipt_store().invalidate(s["id"] for s in STAGES[index:])
    for s in STAGES[index:]:
        state["stages"][s["id"]] = "idle"


def _invalidate_stage(index):
    """只作废该阶段自身的回执——下游是否重跑**由其输入指纹决定**（见 run_stage 的复用判定）。

    若把"阶段重跑即作废其后全部"当成规则，drawio 重绘几张流程图片也会把 robustness
    （1 小时级）拖下水 —— 而它的输入没变，回执本可复用。所以判据必须落在**输入指纹**上：
    某阶段重跑后产出若与上次**逐字节相同**，其下游指纹不变 ⇒ 下游直接复用跳过。
    """
    s = STAGES[index]
    _receipt_store().invalidate([s["id"]])
    state["stages"][s["id"]] = "idle"


def _record_quality(stage, status, reason, **extra):
    path = LOG_DIR / "quality" / "events.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    event = {"time": datetime.now().isoformat(), "run_id": state["run_id"],
             "stage": stage["id"], "status": status, "reason": reason, **extra}
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def _write_hil_decision(stage, reason, pending=None):
    """挂起时自动生成一页纸的人工决策清单。

    不生成它，挂起就只留一行日志，人工要翻 30 条 issue 才知道卡在哪、该怎么定 —— 这一步把
    "看在哪、有哪几个选项、每个选项的代价"直接落成 reports/HIL_DECISION.md。

    `pending` 由 _build_pending 构造；有它就把「agent 推荐回退到哪个阶段、候选有哪些、
    来源是哪」一并写进去 —— 界面上的下拉默认值取的就是这里的 recommended。
    """
    dec = _gate_decision(stage) if stage.get("gate") else {"issues": []}
    issues = dec.get("issues") or []
    L = [f"# 人工决策清单（{datetime.now().strftime('%m-%d %H:%M')}）", "",
         f"- **卡在阶段**：`{stage['id']}`（skill `{stage.get('skill', '')}`）",
         f"- **原因**：{reason}",
         f"- **本轮返修轮次**：`{json.dumps(state.get('rounds', {}), ensure_ascii=False)}`", ""]
    if dec.get("coverage"):
        L += ["## 机械检查覆盖", "", "| checker | 检查 | 状态 | 范围或原因 |",
              "|---|---|---|---|"]
        for item in dec["coverage"]:
            reason_text = str(item.get("reason", "")).replace("|", "/").replace("\n", " ")
            L.append(f"| {item['checker']} | {item['id']} | {item['status']} | {reason_text[:180]} |")
        L.append("")
    if issues:
        L += ["## 门禁未解决项（按 category 标出应返修的阶段）", "",
              "| id | severity | category | 建议返修阶段 | 证据（截断） |", "|---|---|---|---|---|"]
        for i in issues:
            L.append(f"| {i.get('id')} | {i.get('severity')} | {i.get('category')} | "
                     f"{i.get('target') or CONTENT_TARGETS.get(i.get('category'), '?')} | "
                     f"{str(i.get('evidence'))[:90]} |")
        L.append("")
        details = [(i, d) for i in issues for d in (i.get("details") or [])
                   if isinstance(d, dict)]
        if details:
            L += ["## 逐条明细（面板的「🛠 手工修复」里同一份）", ""]
            for i, d in details:
                L.append(f"- **{d.get('id')}**（{d.get('kind') or '条目'}，"
                         f"→ {CONTENT_TARGETS.get(i.get('category'), d.get('target') or '?')}）")
                if d.get("evidence"):
                    L.append(f"  - 依据：{d['evidence']}")
                if d.get("fix"):
                    L.append(f"  - 怎么改：{d['fix']}")
            L.append("")
    if pending:
        rec = pending.get("recommended")
        src_label = {"handback": "agent 主动交回", "verdict": "门禁裁决给出",
                     "default": "默认映射"}.get(pending.get("recommended_source"), "—")
        L += ["## agent 的建议", "",
              f"- **推荐回退到**：`{rec or '（无）'}`（来源：{src_label}）",
              f"- 可选前序阶段："
              + "、".join((f"**{c['id']}**" if c["id"] == rec else c["id"])
                          + ("（产物未变，回退过去会直接跳过）" if c.get("unchanged") else "")
                          for c in (pending.get("candidates") or []))
              or "（无前序阶段）", ""]
        if pending.get("kind") == "overtime":
            L += ["## 任务状态", "",
                  f"- ⏱ **超时但进程仍在运行**（{pending.get('limit_kind')}）—— 不杀进程，等你决定",
                  f"- 当前限时：{int(pending.get('retry_cap_default', 0))} 秒"
                  f"（可延长至 {int(pending.get('retry_cap_max', 0))} 秒）", ""]
            if pending.get("estimate"):
                e = pending["estimate"]
                L.append(f"- 缩比预估：按 {e['scale']:.0%} 规模试跑得总时长约 "
                         f"**{int(e['total_est_s'] / 60)} 分钟**")
            else:
                L.append("- 缩比预估：**该阶段无法预估剩余时间**（脚本未打印 `[SCALE_ESTIMATE]`）")
            L.append("")
    L += ["## 三个选项（界面上的按钮，选一个即可）", "",
          "1. **接受并披露**：把未解决项记入 `reports/_KNOWN_WRITING_RESIDUALS.md` 后继续，"
          "并写机器可读的 `runtime/quality/waivers.json`（**输入一变豁免自动失效、门禁重新生效**）；"
          "适合「残余增益极小 / 纯措辞」类问题。",
          "2. **回退重跑**：退到你选的那个阶段重跑——该阶段及之后的产物会**移入 `cache/`（不删除，可恢复）**，"
          "已完成且输入未变的阶段按回执自动跳过。",
          "3. **再试一次**：本阶段原样重跑（可临时把本次限时设长一些）；"
          "重跑提示里会带上上次失败的原始输出。", "",
          f"> 原始回执：`reports/{stage['report']}`；返修回执副本见 `runtime/quality/feedback/`。"]

    (REPORTS / "HIL_DECISION.md").write_text(chr(10).join(L), encoding="utf-8")
    log("已生成人工决策清单 reports/HIL_DECISION.md")


# ⓪ 读题：上传原件 → AI 读 → 人确认

# 契约：上传题目就是**上传一个文件夹**，交给 AI 自己读取并分析，AI 读完之后
#   把读到的东西展示给用户、让用户核对"读得对不对"，核对通过才进链。
#
# 两条地基：
#   ① **agent 绝不能在阶段内搬文件**：`run_stage` 入口取 `_source_digest()`（:2745），成功
#      分支比对不等就判 `unverified`（:2956-2962），而那个 digest 就是 `request/`+`data/`
#      的内容哈希（:639-653）⇒ 任何阶段执行期间改动这两个目录都会被当场挂起。
#      ⇒ AI 只**提案**（机读 JSON），搬文件由服务端在链外（确认那一刻）做。
#   ② **确认时的搬运会触发一次换题轮转**：`_prepare_workspace()`（:656-705）比对 digest，
#      不等就把 `reports/` 整份搬进 cache（`RELS` 见 :676-677）并 `_invalidate_from(0)`。
#      ⇒ 读题产物必须**另存一份在 `runtime/quality/intake/`**（`runtime/` 既不在 RELS、
#      也不在 `_source_digest` 里，轮转搬不走），确认时快照、短路时幂等恢复回 `reports/`。
INTAKE_DIR = LOG_DIR / "quality" / "intake"
INBOX_REL = "request/_inbox"
INBOX_NEW_REL = "request/_inbox.new"
INTAKE_JSON_REL = "reports/INTAKE.json"
INTAKE_REPORT_REL = "reports/INTAKE_REPORT.md"


def _inbox_path():
    return ROOT / INBOX_REL


def _intake_transaction_path():
    return INTAKE_DIR / "pending_confirmation.json"


def _inbox_files():
    """inbox 里**原件**的相对路径（posix、相对仓库根），稳定排序。

    用 `_walk_tree`（:4991）而不是 `rglob`：它不跟随符号链接/Windows 目录联结点
      —— 上传内容是不可信输入，遍历时跟出去读到工作区外面是实打实的越界。
    """
    base = _inbox_path()
    if not base.is_dir():
        return []
    out = []
    for p, _rel in _walk_tree(base, ROOT):          # 产出 (路径, 工作区相对路径) 两个值
        if p.is_file():
            out.append(INBOX_REL + "/" + p.relative_to(base).as_posix())
    return sorted(out)


def _inbox_has_content():
    return bool(_inbox_files())


def _intake_confirmed():
    """人工确认的留痕（`runtime/quality/intake/confirmed.json`）；没有/读坏都返回 None。

    落在 `runtime/quality/intake/` 而不是 `runtime/quality/manual/`（attest 那个）：
      attest 的语义是"以当前盘面重新认证某阶段"，这里是"人做了一次判断" —— 混在一个目录里
      日后必被误读。
    """
    try:
        rec = json.loads((INTAKE_DIR / "confirmed.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return rec if isinstance(rec, dict) else None


def _intake_proposal():
    """AI 的机读提案（`reports/INTAKE.json`）。缺失/写坏都返回 `{}`（面板照常能画）。

    **这是不可信输入**（AI 写的），所以在**读这一层**做一次类型归一化：
      `subquestions`/`files` 被写成字符串、`problem` 被写成列表时，下游的 `len(...)`、
      `.get(...)` 会当场抛 ⇒ `/api/intake` 500、确认页**整张表消失**（而那时链正停在黄灯上，
      用户既看不到也不能确认）。收口在这里，所有调用点一次覆盖。
    """
    try:
        rec = json.loads((ROOT / INTAKE_JSON_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(rec, dict):
        return {}
    if not isinstance(rec.get("files"), list):
        rec["files"] = []
    rec["files"] = [x for x in rec["files"] if isinstance(x, dict)]
    prob = rec.get("problem")
    if not isinstance(prob, dict):
        rec["problem"] = {}
    else:
        if not isinstance(prob.get("subquestions"), list):
            prob["subquestions"] = []
        if not isinstance(prob.get("uncertain"), list):
            prob["uncertain"] = []
    if not isinstance(rec.get("notes"), list):
        rec["notes"] = []
    return rec


def _intake_unconfirmed():
    """待提交记录跨重启生效，即使原件已经移出 inbox 也继续等确认。"""
    if _intake_transaction_path().exists():
        return True
    if not _inbox_has_content():
        return False
    rec = _intake_confirmed()
    return rec is None or rec.get("digest") != _source_digest()


def _default_target(rel):
    """这份原件确认后该去哪：默认全进 `request/attachments/`（保留原相对结构）。

    为什么默认不是 `data/`：只有**落在 `request/` 内**的文件才能当题意锚点
      （`lib/web/content_quality.py:212-213` 硬判 `source.file` 必须在 `request/` 下），
      而 `data/` 在 skills 层没有任何契约。所以 `data/` 只留给"明显是数据集、本来也当不了
      锚点"的大文件，由 AI 显式指定。
    """
    return f"request/attachments/{rel}"


def _intake_ai_facts():
    """AI **自称**读到的量（页数/字数/小问数/附件数）。

    这几个数字是**纯信息**，不参与判定：绿/黄 chips 需要"机械抽取 vs AI"的确定性对照，
    而机械读题整条已拆 ⇒ 只剩"和原 PDF 对得上吗"这条线索，不再有绿/黄判定。
    """
    prop = _intake_proposal()
    ai_problem = (prop.get("problem") or {}) if isinstance(prop.get("problem"), dict) else {}
    return {"chars": ai_problem.get("chars"), "pages": ai_problem.get("pages"),
            "subquestions": len(ai_problem.get("subquestions") or []) or None,
            "files": len(prop.get("files") or []) or None}


def _intake_panel_fields():
    """确认页要的数据。**每次都从盘上现算**，不靠 pending 快照。

    为什么不能只存快照：`_load_pending()` 的"缺字段的快照"分支（:2500）会调
      `_build_pending(...)` 整份重算 —— 只存在于快照里的字段会被静默丢掉，用户重启之后
      看到一个只有「再试一次」的空面板，而且**看不出少了东西**。
    长文本（题面、机械抽取、AI 报告）**不进这里**：`/api/state` 每 4 秒轮询一次，
      把几万字的正文塞进每一轮会把面板拖慢。前端按 `paths` 现取。
    """
    prop = _intake_proposal()
    # 按**整条相对路径**配对，基名只在**全表唯一**时兜底 ——
    #   若改成按基名直接 `ai_rows[Path(p).name] = item`（后写顶前写），两份不同子目录下的
    #   **同名**附件（`附件3/result1.xlsx` 与 `附件4/result1.xlsx`，正是附件包的常态）会被
    #   渲染成**同一个目标**：用户不改直接确认 ⇒ 后写的盖前写的、两份原件一起被删，毫无提示。
    by_full, by_base = {}, {}
    for item in (prop.get("files") or []):
        if not isinstance(item, dict):
            continue
        p = str(item.get("path") or "").replace("\\", "/").strip()
        if not p:
            continue
        by_full[p] = item
        by_base.setdefault(Path(p).name, []).append(item)
    rows = []
    for rel in _inbox_files():
        sub = rel[len(INBOX_REL) + 1:]
        uniq = by_base.get(Path(rel).name) or []
        hit = by_full.get(sub) or by_full.get(rel) or (uniq[0] if len(uniq) == 1 else {})
        rows.append({
            "path": rel,
            # 缺 role 时一律按最保守的 `attachment` 落，即"当普通附件收进 request/attachments/"：
            #   机械读题拆掉后没有机械判定可回退，而 AI 没给角色本不该发生（SKILL 的 schema
            #   要求每份都填）；真缺了也不能猜成 problem/data 那种有更强语义的角色。
            "role": str(hit.get("role") or "attachment"),
            "target": str(hit.get("target") or _default_target(sub)),
            "why": str(hit.get("why") or ""),
        })
    return {
        "files": rows,
        "intake_recovery": _intake_transaction_path().exists(),
        "facts": _intake_ai_facts(),
        "json_path": INTAKE_JSON_REL,
        "report_path": INTAKE_REPORT_REL,
        "problem_path": "request/problem.md",
    }


def _snapshot_intake():
    """把读题产物抄一份到 `runtime/quality/intake/`（轮转搬不走的地方）。返回抄了几个。"""
    INTAKE_DIR.mkdir(parents=True, exist_ok=True)
    n = 0
    for rel in (INTAKE_JSON_REL, INTAKE_REPORT_REL):
        src = ROOT / rel
        if src.is_file():
            _intake_write_bytes(INTAKE_DIR / Path(rel).name, src.read_bytes())
            n += 1
    return n


def _restore_intake_artifacts():
    """把快照幂等地恢复到 `reports/`（内容相同就跳过）。返回恢复的文件名。"""
    done = []
    for name in (Path(INTAKE_JSON_REL).name, Path(INTAKE_REPORT_REL).name):
        src = INTAKE_DIR / name
        dst = REPORTS / name
        if not src.is_file():
            continue
        try:
            if dst.is_file() and dst.read_bytes() == src.read_bytes():
                continue
            REPORTS.mkdir(exist_ok=True)
            dst.write_bytes(src.read_bytes())
            done.append(name)
        except OSError as exc:                       # noqa: BLE001 —— 恢复失败不该让链停下
            log(f"⚠️ 读题产物恢复失败（{name}）：{exc}")
    return done


def _intake_hint():
    """交给 ① 的提示：读题结论在哪、人工改过什么。

    为什么要它：确认之后从 ① 起跑，而那次 `_prepare_workspace` 会把 `reports/` 整份
      搬进 cache（换题轮转）⇒ `reports/INTAKE_REPORT.md` 可能正躺在归档里。这份快照路径
      **跨换题存活**，所以 ① 照这个指针一定读得到。
    """
    rec = _intake_confirmed() or {}
    parts = [f"【读题结论】上一轮已人工确认（{rec.get('at', '')}）。"
             f"报告：`runtime/quality/intake/{Path(INTAKE_REPORT_REL).name}`"
             f"（`reports/` 下那份可能已被换题轮转归档）；机读提案："
             f"`runtime/quality/intake/{Path(INTAKE_JSON_REL).name}`。"
             f"请以它为准理解题意，但**仍要自己逐字核对 `request/` 原文**。"]
    if rec.get("corrections"):
        parts.append("【人工更正】" + str(rec["corrections"]))
    if rec.get("human_edits"):
        parts.append("【人工改过的分类】" + "；".join(map(str, rec["human_edits"])))
    return "\n".join(parts)


INTAKE_ROLES = ("problem", "attachment", "data", "ignore", "needs_manual")


def _validate_roles(rows):
    """把确认页那张表校验成 `[(原件, 落点 or None, 角色)]`。不合法抛 `HTTPException(400)`。

    只算不落盘 —— 这是"全成或全不动"的第一步：校验不过时**一件都不许动**。
    """
    inbox = set(_inbox_files())
    if not rows:
        raise HTTPException(400, "确认表是空的 —— 重新选一次文件夹再传")
    plan, seen_problem = [], 0
    for row in rows:
        if not isinstance(row, dict):
            raise HTTPException(400, "确认表里有格式不对的行")
        rel = str(row.get("path") or "").replace("\\", "/").strip()
        role = str(row.get("role") or "").strip()
        if rel not in inbox:
            raise HTTPException(400, f"确认表里有一份不在待确认清单里的原件：{rel!r}")
        if role not in INTAKE_ROLES:
            raise HTTPException(400, f"「{rel}」的角色不认识：{role!r}"
                                     f"（只能是 {'/'.join(INTAKE_ROLES)}）")
        if role == "problem":
            seen_problem += 1
        if role in ("ignore", "needs_manual"):
            plan.append((rel, None, role))
            continue
        raw = str(row.get("target") or "").strip()
        if not raw:
            raise HTTPException(400, f"「{rel}」要挪位置但没给目标路径")
        try:
            target = upload_guard.safe_rel_path(raw)
        except upload_guard.UploadRejected as exc:
            raise HTTPException(400, f"「{rel}」的目标路径不合法：{exc}") from exc
        if not (target.startswith("request/") or target.startswith("data/")):
            raise HTTPException(
                400, f"「{rel}」的目标只能落在 request/ 或 data/ 下（收到 {target!r}）"
                     "—— 只有 work 区里的这两处会进链的输入指纹")
        # 目标不许还在 `_inbox` 里：确认的最后一步会把 `_inbox` 整个删掉 ⇒ 搬进它自己
        #   = **原件静默消失**，而确认记录还写着"已搬运"。这不是假想的路径 —— AI 的
        #   提案里 `problem.file` 就是 `request/_inbox/…` 这个形状，写串了会被原样预填进来。
        if target.startswith(INBOX_REL + "/") or target.startswith(INBOX_NEW_REL + "/"):
            raise HTTPException(400, f"「{rel}」的目标不能还在 {INBOX_REL}/ 里 ——"
                                     "那个目录在确认的最后会被整个删掉，等于把原件丢了")
        dst = (ROOT / target)
        try:
            if not dst.resolve().is_relative_to(ROOT.resolve()):
                raise HTTPException(400, f"「{rel}」的目标跑到工作区外面了：{target!r}")
        except OSError as exc:
            raise HTTPException(400, f"「{rel}」的目标路径无法解析：{exc}") from exc
        plan.append((rel, target, role))
    if seen_problem > 1:
        raise HTTPException(400, f"标成了 {seen_problem} 份「题面」—— 只能有一份")
    # 表内部**两行指向同一个落点**也要拦，与上一条同源但方向不同：预演只比"目标位置上
    #   **已存在**的文件"，而那时目标还不存在 ⇒ 判不出来；真搬的时候后一件会**静默盖掉**
    #   前一件，然后 `_inbox` 一删，两份原件都没了。
    #   最常见的触发路径不是人手写错，而是确认页把两份不同子目录下的**同名**附件渲染成同一个目标。
    by_target = {}
    for rel, target, _role in plan:
        if target:
            by_target.setdefault(target, []).append(rel)
    dup = {t: v for t, v in by_target.items() if len(v) > 1}
    if dup:
        bad = "；".join(f"{t} ← {' 与 '.join(v)}" for t, v in list(dup.items())[:3])
        raise HTTPException(400, f"有 {len(dup)} 处**两行指向同一个落点**（会互相覆盖）：{bad} ——"
                                 "把其中一行的目标路径改掉（例如加上父目录名）再确认")
    # **反向完备性**（与上面两条同一族，后果最重）：上面的校验只管"表里的每一行都在 inbox
    #   里"，**从不检查反方向**。而 `_materialize_inbox` 最后会把整个 `_inbox/` 删掉 —— 于是
    #   只要表**短了一行**，那一份原件既不会被搬（不在 plan 里）、也不会进 `kept/`（那里只收
    #   表里标了 ignore/needs_manual 的）⇒ **直接消失、无任何留痕**。
    #   可达路径不止"人少写一行"：面板按 DOM 行数收集（`_ikCollect`），DOM 表比服务端的
    #   `files` 短时就会少收；CLI/接口调用方同理。所以这一条必须堵在服务端。
    missing = sorted(set(_inbox_files()) - {rel for rel, _t, _r in plan})
    if missing:
        raise HTTPException(
            400, f"确认表里少了 {len(missing)} 份原件：{'、'.join(missing[:5])}"
                 f"{'…' if len(missing) > 5 else ''} —— 确认的最后一步会把整个 `_inbox/` 清掉，"
                 f"没列进表的原件会**直接丢失**（既不会被搬走、也不会留底）。"
                 f"把它们补进表里（标「忽略（不动它）」也行）再确认")
    return plan


def _intake_write_bytes(dst, data):
    """同目录替换，失败不会覆盖上一次完成的文件。"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f".{dst.name}.intake-{uuid.uuid4().hex}")
    try:
        tmp.write_bytes(data)
        tmp.replace(dst)
    finally:
        tmp.unlink(missing_ok=True)


def _intake_file_sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _intake_copy_verified(src, dst, expected, *, replace=False):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_file():
        if _intake_file_sha256(dst) == expected:
            return
        if not replace:
            raise OSError(f"目标已有内容不同的文件：{dst}")
    tmp = dst.with_name(f".{dst.name}.intake-{uuid.uuid4().hex}")
    try:
        shutil.copy2(src, tmp)
        if _intake_file_sha256(tmp) != expected:
            raise OSError(f"副本与原件的 SHA256 不一致：{dst}")
        tmp.replace(dst)
    finally:
        tmp.unlink(missing_ok=True)


def _materialize_inbox(plan, problem_text, batch_digest):
    """先核验落点，再逐件复制。提交之前原件始终留在 inbox。"""
    if problem_text is None:
        problem_text = _intake_proposal().get("problem", {}).get("text")
    if not str(problem_text or "").strip():
        raise HTTPException(400, "题面文本是空的（AI 的读题结果里也没有题面文本）—— 不能这么确认")
    problem_md = str(problem_text).encode("utf-8")
    kept_dir = INTAKE_DIR / "kept" / batch_digest
    copies = []
    for rel, target, role in plan:
        src = ROOT / rel
        dst = ROOT / target if target else kept_dir / Path(rel).relative_to(INBOX_REL)
        try:
            expected = _intake_file_sha256(src)
            if dst.exists() and (not dst.is_file() or _intake_file_sha256(dst) != expected):
                raise HTTPException(400, f"「{dst.relative_to(ROOT)}」已存在且与原件不一致 —— 请检查落点")
        except OSError as exc:
            raise HTTPException(500, f"无法核验原件或落点「{rel}」：{exc}。上传暂存区保留。") from exc
        copies.append((src, dst, expected, role))
    for src, dst, expected, role in copies:
        try:
            _intake_copy_verified(src, dst, expected)
            if role == "problem":
                canonical = ROOT / "request" / ("problem" + src.suffix.lower())
                _intake_copy_verified(src, canonical, expected, replace=True)
        except OSError as exc:
            raise HTTPException(
                500, f"保全「{src.relative_to(ROOT)}」→「{dst.relative_to(ROOT)}」失败：{exc}。上传暂存区保留。"
            ) from exc
    _intake_write_bytes(ROOT / "request/problem.md", problem_md)


def _prepare_confirmation(plan, corrections, run_id):
    """冻结本次人工确认内容，让重启后重试仍用原来的分类和正文。"""
    human_edits = []
    prop = _intake_proposal()
    ai_roles = {}
    for item in (prop.get("files") or []):
        if isinstance(item, dict):
            ai_roles[str(item.get("path") or "").replace("\\", "/")] = str(item.get("role") or "")
    for rel, target, role in plan:
        was = ai_roles.get(rel) or ai_roles.get(Path(rel).name) or ""
        if was and was != role:
            human_edits.append(f"{Path(rel).name}：AI 判 {was} → 人改 {role}")
    rec = {
        "stage": "intake",
        "at": datetime.now().isoformat(),
        "run_id": run_id,
        "problem_sha256": _intake_file_sha256(ROOT / "request/problem.md"),
        "table": [{"path": r, "target": t, "role": g} for r, t, g in plan],
        "human_edits": human_edits,
        # 键名必须是 `corrections`：`_intake_hint`（交给 ① 的那段提示）读的就是它。
        #   写单边（这里叫 `note`、那边读 `corrections`）会让人在确认页写的"更正说明"
        #   **从来没进过 ①**。两处必须对齐，改的时候别只改一边。
        "corrections": corrections or "",
    }
    return rec


def _append_confirm_section(rec, batch_id):
    """往 `reports/INTAKE_REPORT.md` 追加一段人工确认记录（照 `_append_residual` 的惯例：
    追加、带机器可 grep 的标记）。给提交件与评委看"题面读法经人工核对"。"""
    p = ROOT / INTAKE_REPORT_REL
    text = p.read_text(encoding="utf-8") if p.is_file() else ""
    marker = f"<!-- intake-batch:{batch_id} -->"
    if marker in text:
        return
    stamp = datetime.fromisoformat(rec["at"]).strftime("%Y-%m-%d %H:%M")
    lines = [f"\n\n## [HIL-CONFIRM {stamp}] 人工确认", "", marker, "",
             f"- 确认时间：{rec['at']}（run_id={rec['run_id']}）",
             f"- 题面文本哈希：`{rec['problem_sha256'][:16]}`"]
    if rec["human_edits"]:
        lines.append("- 人工改过分类：" + "；".join(rec["human_edits"]))
    else:
        lines.append("- 人工改过分类：无（与 AI 的判定一致）")
    if rec.get("corrections"):
        lines += ["", "人工更正说明：", "",
                  "> " + str(rec["corrections"]).replace("\n", "\n> ")]
    _intake_write_bytes(p, (text + "\n".join(lines) + "\n").encode("utf-8"))


def _commit_intake_confirmation(transaction):
    """移出整批原件前，先校验待提交记录与原件及落点仍对应。"""
    batch_id = transaction["batch_id"]
    if not re.fullmatch(r"[0-9a-f]{32}", batch_id):
        raise ValueError("确认事务的批次 ID 无效")
    archive = INTAKE_DIR / "inbox_backup" / batch_id
    inbox = _inbox_path()
    if inbox.exists() and archive.exists():
        raise ValueError("当前 inbox 与该批备份同时存在，请先确认哪一批是待提交原件")
    original = archive if archive.exists() else inbox
    if not original.is_dir() or fingerprint(original, ["."]) != transaction["batch_digest"]:
        raise ValueError(f"原件批次与待提交记录不符，请核对 {original.relative_to(ROOT)}")
    final_source = fingerprint(ROOT, ["request", "data"], exclude=[INBOX_REL])
    if final_source != transaction["final_digest"]:
        raise ValueError("正式题面或数据已经改动，请恢复待提交时的文件后重试")
    # 重启时保留件也可能被改动。复用相同副本，缺失则从完整的原件补回。
    kept_dir = INTAKE_DIR / "kept" / transaction["batch_digest"]
    for row in transaction["confirmation"]["table"]:
        if row["target"] is None:
            subpath = Path(row["path"]).relative_to(INBOX_REL)
            src = original / subpath
            _intake_copy_verified(src, kept_dir / subpath, _intake_file_sha256(src))
    if original == inbox:
        archive.parent.mkdir(parents=True, exist_ok=True)
        inbox.rename(archive)

    digest = _source_digest()
    if digest != transaction["final_digest"]:
        raise ValueError("原件移出后，正式输入与待提交记录不一致")
    if not (ROOT / INTAKE_JSON_REL).is_file():
        raise ValueError("缺少本批的读题提案 reports/INTAKE.json，无法保存确认快照")
    rec = dict(transaction["confirmation"], digest=digest)
    _append_confirm_section(rec, batch_id)
    _snapshot_intake()
    atomic_json(INTAKE_DIR / "confirmed.json", rec)
    return rec, archive


def _restore_intake_confirmation(reason):
    """用独立事务重建黄灯，普通 pending 即使没落盘也能继续提交。"""
    stage = STAGES[STAGE_IDX["intake"]]
    p = _build_pending(stage, "intake", "awaiting_confirmation", reason)
    p["actions"] = ["confirm"]
    state["halt_gate"] = True
    state["stages"]["intake"] = "awaiting_user"
    _set_pending(p)
    return p


async def _do_intake_confirm(stage, req):
    """把确认记录与读题快照安全落盘，再从 ① 起跑。"""
    path = _intake_transaction_path()
    try:
        if path.exists():
            transaction = json.loads(path.read_text(encoding="utf-8"))
        else:
            if not (ROOT / INTAKE_JSON_REL).is_file():
                raise HTTPException(400, "AI 的读题结果不在盘上（缺 reports/INTAKE.json）"
                                         "—— 先点「再试一次」让它读一遍")
            plan = _validate_roles(req.roles or [])
            batch_digest = fingerprint(_inbox_path(), ["."])
            _materialize_inbox(plan, req.problem_text, batch_digest)
            transaction = {
                "batch_id": uuid.uuid4().hex,
                "batch_digest": batch_digest,
                "final_digest": fingerprint(ROOT, ["request", "data"], exclude=[INBOX_REL]),
                "confirmation": _prepare_confirmation(plan, req.corrections, state.get("run_id", "")),
            }
            atomic_json(path, transaction)
        rec, archive = _commit_intake_confirmation(transaction)
        path.unlink()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        reason = f"读题确认未提交：{exc}。原件保留，修复后可继续确认。"
        if path.exists():
            _restore_intake_confirmation(reason)
        raise HTTPException(500, reason) from exc

    # 确认和快照已经落盘，此时只清理有完整落点的冗余副本。
    try:
        if archive.resolve().parent != (INTAKE_DIR / "inbox_backup").resolve():
            raise OSError("备份目录越界")
        shutil.rmtree(archive)
    except OSError as exc:
        log(f"⚠️ 读题已确认，冗余原件备份仍保留在 {archive.relative_to(ROOT)}：{exc}")
    moved = sum(bool(row["target"]) for row in rec["table"])
    _record_quality(stage, "confirmed",
                    f"人工确认读题（搬运 {moved} 件；人工改过 {len(rec['human_edits'])} 项）")
    state.setdefault("seed_hints", {})["literature"] = _intake_hint()
    _set_pending(None)
    # 确认读题后自动开启一键托管；只作用于 confirm，不影响其它起链方式。
    state["autopilot"] = True
    state["autopilot_armed"] = False
    log("✅ [intake] 读题结果已人工确认 → 搬运 " + str(moved) +
        f" 件、inbox 已清；从 ① 文献定向 起跑（读题结论快照在 runtime/quality/intake/）")
    log("🤖 读题确认后已自动开启一键托管（可再点「托管」取消）")
    return {"ok": True, "action": "confirm", "autopilot": True,
            "resume_from": "literature", "resume_index": STAGE_IDX["literature"],
            "resumed": True}


def _driver_exc_text(exc):
    """兜底 except 里那句"驱动异常"的人话 —— **一定带上异常类型名**。

    为什么不能只写 `f"驱动异常：{exc}"`：`StopIteration`、`KeyError` 这类异常
      异常**自己的 `str()` 是空的** ⇒ 面板上只剩「驱动异常：」四个字 + 什么都没有，
      既看不出是驱动挂了还是阶段挂了，也看不出挂在哪一步 —— 查不出原因的哑谜。
      真实代价：三个阶段状告"never_collects"的用例被这个噎住之后，`assert_not_called`
      照样通过，于是它们**恒真**了好几个月没人发现（见 `_stage_index` 那段）。
    """
    msg = str(exc).strip()
    return f"驱动异常：{type(exc).__name__}" + (f"：{msg}" if msg else "（这个异常自己不带消息）")


def _halt(stage, reason, status="blocked", *, kind="failure", decision=None, tail=None, handback=None):
    """挂起并转黄灯等人工决策。

    技术状态（failed/unverified/blocked）降级存进 pending["status"]，
      `state["stages"][sid]` 统一置 `awaiting_user` —— 前端据此显示黄灯。
      events.jsonl 仍按技术状态记一条，保留「这一步技术上确实失败了」这个事实。
    """
    sid = stage["id"]
    if tail is None:
        # run_stage 失败时把原始输出留在 state["last_tail"] —— 重试的 prompt 必须带上它，
        # 否则就是把同一个 prompt 原样再发一遍，大概率同样失败。
        tail = state.get("last_tail", "")
    state["halt_gate"] = True
    state["halt_reason"] = reason
    try:
        p = _build_pending(stage, kind, status, reason, decision=decision, tail=tail, handback=handback)
    except Exception as exc:
        log(f"（待决策上下文构造失败：{exc}）")
        p = None
    _set_pending(p)
    # 托管：只**置位**，不在这里落实。`_halt` 是在 `run_all` 内部调的，那一刻 `running`
    #   还是 True ⇒ `_apply_decision` 会以"链正在运行"回 409、`_start_chain` 也会抢 state。
    #   真正的落实在 `run_all` 的 finally（那里 `running` 已置 False）。
    if p is not None and state.get("autopilot"):
        state["autopilot_armed"] = True
    state["stages"][sid] = "awaiting_user"
    _record_quality(stage, status, reason)
    log(f"{sid} 挂起：{reason}；保留草稿，不收集为正式交付。**等待人工决策**。")
    _tick(sid)
    try:
        _write_hil_decision(stage, reason, p)
    except Exception as exc:            # 决策清单生成失败不影响挂起语义
        log(f"（人工决策清单生成失败：{exc}）")
    try:
        emit("pending", state2dict())   # 面板立刻出现，不等 run_all 的 finally（最坏会晚 WAIT_AFTER_KILL 秒）
    except Exception:
        pass

# Windows 存活探测（ctypes，无第三方依赖）

# 目的：区分「子进程真在远程长推理（握着 ESTABLISHED 连接）」与「代理静默掐断连接后子进程干等假死」。
_tcp_pid_cache = None
def _established_tcp_pids():
    """返回持有任意 ESTABLISHED TCP 连接的 PID 集合（GetExtendedTcpTable）。"""
    global _tcp_pid_cache
    if _tcp_pid_cache is not None:
        return _tcp_pid_cache
    sz = wintypes.DWORD(0)
    fn = ctypes.windll.iphlpapi.GetExtendedTcpTable
    fn(None, ctypes.byref(sz), False, 2, 5, 0)                     # AF_INET, TCP_TABLE_OWNER_PID_ALL
    buf = ctypes.create_string_buffer(max(int(sz.value), 256))
    r = fn(ctypes.cast(buf, ctypes.c_void_p), ctypes.byref(sz), False, 2, 5, 0)
    pids = set()
    if r == 0:
        n = ctypes.c_ulong.from_buffer(buf).value
        for i in range(n):
            off = 4 + i * 24
            if off + 24 > len(buf): break
            row = (ctypes.c_ulong * 6).from_buffer(buf, off)
            if row[0] == 5:                                        # MIB_TCP_STATE_ESTABLISHED
                pids.add(row[5])
    _tcp_pid_cache = pids
    return pids

def _refresh_tcp():
    global _tcp_pid_cache
    _tcp_pid_cache = None
    return _established_tcp_pids()

def _proc_cpu_seconds(pid):
    """进程累计 CPU 秒；进程已退出/查不到返回 None。"""
    h = ctypes.windll.kernel32.OpenProcess(0x1000 | 0x00100000, False, pid)  # QUERY_LIMITED|SYNCHRONIZE
    if not h:
        return None
    try:
        c, e, k, u = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
        if not ctypes.windll.kernel32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u)):
            return None
        def _s(ft): return (ft.dwHighDateTime << 32 | ft.dwLowDateTime) / 1e7
        return _s(k) + _s(u)
    finally:
        ctypes.windll.kernel32.CloseHandle(h)

def _snapshot_pids():
    """{pid: ppid} 快照（CreateToolhelp32Snapshot），用于找进程树的全部后代。"""
    procs = {}
    INVALID = wintypes.HANDLE(-1).value
    snap = ctypes.windll.kernel32.CreateToolhelp32Snapshot(0x2, 0)   # TH32CS_SNAPPROCESS
    if snap in (None, INVALID, 0): return procs
    class PE(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                    ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
                    ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                    ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]
    try:
        e = PE(); e.dwSize = ctypes.sizeof(PE)
        ok = ctypes.windll.kernel32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            procs[int(e.th32ProcessID)] = int(e.th32ParentProcessID)
            ok = ctypes.windll.kernel32.Process32NextW(snap, ctypes.byref(e))
    except Exception:
        pass
    finally:
        ctypes.windll.kernel32.CloseHandle(snap)
    return procs

def _tree_cpu_seconds(pid):
    """阶段进程树的累计 CPU 秒。计算子进程在烧 CPU 时也算“活着”，
    避免内核等待本地长计算时被误判假死。取不到则退回只看单进程。"""
    try:
        procs = _snapshot_pids()
        desc = set()
        stack = [pid]
        while stack:
            p = stack.pop()
            for k, v in procs.items():
                if v == p and k not in desc and k != pid:
                    desc.add(k); stack.append(k)
    except Exception:
        return _proc_cpu_seconds(pid)
    total = 0.0; seen = False
    for p in ([pid] + sorted(desc)):
        s = _proc_cpu_seconds(p)
        if s is not None:
            total += s; seen = True
    return total if seen else None

def _kill_tree(pid):
    try:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)],
                       capture_output=True, timeout=20)
    except Exception:
        pass

def _selected_api_endpoint():
    """Return the active ZCode endpoint and its diagnostic label."""
    return kernel_mod.ZCodeKernel.configured_api_base_url(ROOT), "ZCode provider.baseUrl"


_ACTIVE_API_BASE_URL, _ACTIVE_API_SOURCE = _selected_api_endpoint()
_apply_proxy_policy(base_url=_ACTIVE_API_BASE_URL)


def _kernel_worker(cmd, sh):
    """在线程里跑 ZCode。Windows 事件循环对管道 readline 的 wait_for 取消不可靠，
    故把阻塞读取移出事件循环；看门狗在外部用 ctypes 探测子进程是否真在干活。
    线程内只往 sh 里写（GIL 保护下安全），日志交给主循环定时排空（emit 只能在事件循环线程）。"""
    # 内核对象由 `_call` 放进 sh，worker 与阶段 spawn 使用同一份配置和事件解析器。
    def startup_failed(exc):
        message = f"{type(exc).__name__}: {str(exc)[:200]}"
        try:
            sh["rc"] = -1
            sh["tail"] = message
            lines = sh.get("lines")
            if lines is not None:
                lines.append(f"  ✗ [{sh.get('sid') or '?'}] 启动阶段进程失败: {message}")
        finally:
            sh["done"] = True

    try:
        kern = sh.get("kernel") or kernel_mod.ZCodeKernel()
        # 出站代理：只把 API 端点摘出代理（规则与理由见上面 `_apply_proxy_policy()` 那段）。
        #   模块级已经改过 `os.environ`，这里这份拷贝自然带着；
        # 再调一次是**幂等**的兜底 —— `_kernel_worker` 也是可被单测直接调用的入口。
        env = os.environ.copy()
        # 内核注入的环境变量（隔离 HOME / ZCode 的两个 provider-config 路径 / 进程内开关）。
        #   漏这一步的后果实测过：ZCode 拿到的是**继承来的** USERPROFILE，于是
        #   「无法定位 CLI ZCode Built-in Provider Config」→ exit 1，而 web_run.log 里
        #   只看到一句 CLI 报错，看不出是驱动没传。走 sh 取而不是加参数，理由见上面那段。
        env.update((sh.get("kernel_env") if isinstance(sh, dict) else None) or {})
        base_url = None
        if kern is not None:
            endpoint = getattr(kern, "api_base_url", None)
            spec = sh.get("kernel_spec") if isinstance(sh, dict) else None
            if callable(endpoint) and spec is not None:
                try:
                    base_url = endpoint(spec) or None
                except Exception as exc:
                    L = sh.get("lines", []).append if isinstance(sh, dict) else None
                    if L:
                        L(f"  ⚠ [{sh.get('sid', '?')}] 读取内核 API 端点失败：{type(exc).__name__}: {str(exc)[:120]}")
        _apply_proxy_policy(env, base_url=base_url)
        # hook 的 tool_calls.jsonl 用 FMA_STAGE 归属阶段；不注入的话，
        # 日志里 stage 永远为空，工具调用证据无法按阶段归档。
        env["FMA_STAGE"] = str(sh.get("sid") or "")
        # 运行归属取派发快照，避免线程延迟后被下一条链的状态覆盖。
        env["FMA_WORKFLOW_RUN_ID"] = str(sh.get("workflow_run_id") or "")
        env["FMA_SOURCE_DIGEST"] = str(sh.get("source_digest") or "")
        p = subprocess.Popen(cmd, cwd=str(ROOT), stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env)
    except Exception as exc:
        # argv/env 构造或 Popen 失败时都要放掉 _call 的等待者。
        startup_failed(exc)
        return
    sh["pid"] = p.pid
    # 登记 pid：暂停兜底会据此找到当前驱动创建且仍活跃的阶段子进程。
    _register_stage_pid(p.pid)
    # 工具调用日志的展示长度：110 字符在宽屏日志面板里只占左半行，
    #   后半截命令被吞掉，看起来像“前端截断”。500 与 hook 的 tool_calls.jsonl
    #   上限对齐；前端 LOG_LINE_MAX=3000 仍是最后一道保险。
    short = lambda s, n=500: (s or "").replace("\n", " ")[:n]
    L = sh["lines"].append
    tail = ""
    sid = sh["sid"]
    try:
        for raw in io.TextIOWrapper(p.stdout, encoding="utf-8", errors="replace"):
            sh["last_out"] = time.time()
            # 把 tail **边跑边**发布到 sh，不能只在收尾时 `sh["tail"] = tail`：超时黄灯是在
            #   进程**还活着**时构造的（_call 里读 `sh.get("tail","")`）⇒ 只在收尾发布的话，
            #   空 tail，`_parse_scale_estimate` 恒 None，面板永远显示「无法预估剩余时间」，
            #   而 stage_discipline.md 第二节明确要求驱动从输出里抓 `[SCALE_ESTIMATE]` 给用户看。
            #   放在循环开头发布，最多滞后一轮，无所谓。
            sh["tail"] = tail
            raw = raw.strip()
            if not raw:
                continue
            try:
                obj = json.loads(raw)
            except Exception:
                # 非 JSON 行：可能是 CLI 报错/提示，保留供诊断
                tail = (tail + raw)[-4000:]
                if any(k in raw for k in ("Error", "error", "失败", "denied")):
                    L(f"  ⚠ [{sid}] 非JSON: {short(raw, 160)}")
                continue
            _remember_main_session_event(obj, sh)
            # 事件解析归内核；状态机（回合结束 / 用量）统一走 _absorb_note。
            notes = []
            if kern is not None:
                _n = kern.parse_line(obj)
                if _n is not None:
                    notes.append(_n)
                notes.extend(kern.scan_content(obj) or [])
            if not notes:
                continue
            for _note in notes:
                _absorb_note(_note, sh)
                if _note.tail:
                    tail = (tail + _note.tail)[-4000:]
                if _note.log:
                    L(_note.log)
                if _note.data.get("tool"):
                    L(f"  🛠 [{sid}] {_note.data.get('tool')}: {_note.data.get('arg', '')}")
                elif _note.kind == kernel_mod.base.KIND_SUBAGENT:
                    _record_subagent(sid, _note.data, sh)
                    # 子 agent 派遣/回话：面板上要能看出「派了谁」。
                    #   这不只是好看 —— 多 agent 编排要判断「子 agent 到底有没有起」，
                    #   而 ZCode 把这三类事件落成 catch-all（见 kernel/zcode.py:_as_subagent）。
                    _who = _note.data.get("agent_type") or _note.data.get("agent_id") or "?"
                    _desc = _note.data.get("description") or ""
                    L(f"  🧩 [{sid}] 子agent {_who}" + (f": {_desc}" if _desc else ""))
                elif _note.kind == kernel_mod.base.KIND_TOOL_ERROR:
                    L(f"  ✗ [{sid}] 工具报错: {short(str(_note.data.get('text', ''))[-400:])}")
    except Exception as exc:
        # 不能裸 `pass`：worker 里除 Popen 之外的任何异常（读管道出错、解码、p.wait 竞态）
        #   若不留痕迹，`_call` 只还回 (-1, "", False)，run_stage 只打一句
        #   「执行第 1 次失败 rc=-1 stalled=False artifact=False」—— 诊断为空，人查不出原因。
        L(f"  ✗ [{sid}] 读输出线程异常: {type(exc).__name__}: {str(exc)[:200]}")
    try:
        p.wait()
    except Exception as exc:
        L(f"  ⚠ [{sid}] 等待进程退出时异常: {type(exc).__name__}: {str(exc)[:120]}")
    # `early_exit`：主 agent 已交卷、报告已落盘，看门狗主动结束了它留下的后台任务。
    #   这是**正常完成**，不是被打断 —— rc 必须按 0 交回去，否则 run_stage 会走失败/
    #   回滚路径，把刚写好的裁决一起撤掉。
    worker_rc = 0 if sh.get("early_exit") else (
        p.returncode if p.returncode is not None else -1)
    if worker_rc == 0 and sh.get("turn_failed"):
        worker_rc = 1
        failure = sh.get("turn_failure") or "turn.failed"
        tail = (tail + "\n" + "turn.failed: " + str(failure))[-4000:]
        L(f"  ✗ [{sid}] 内核报告主回合失败，但进程返回 0，按失败收尾: {failure}")
    sh["rc"] = worker_rc
    sh["tail"] = tail
    sh["done"] = True

# 运行参数：默认值在代码里，可被 `.env` / 环境变量覆盖

# 为什么放 `.env` 而**不是** `config/runtime.local.json`：后者被整份哈希进 ④ 及下游的
#   **输入指纹**（见 `_env_identity`）—— 往那儿加一个旋钮 = 动一下就让 ④ 起整链重跑。
#   `.env` 不进任何阶段的指纹 ⇒ 改它只影响驱动自己，重启即生效。
# 默认值与代码里那一版**一字不差** ⇒ 不填 = 老行为，没有任何既有回执因此失配。
# 填了但填错（不是数字）⇒ 用默认值并在启动日志里报一行，**不**让驱动起不来。
_RUNTIME_ENV_BAD = []


def _num(name, default):
    """读一个数值型运行参数（秒/次数）。空 = 用默认；非法值 = 用默认**并记一行**。"""
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return default
    try:
        return int(float(raw))              # 容忍 `1800` 与 `1800.0`
    except ValueError:
        _RUNTIME_ENV_BAD.append(f"{name}={raw!r} 不是数字 ⇒ 用默认 {default}")
        return default


def _flag(name, default):
    """读一个开关。认 `1/true/yes/on` 与 `0/false/no/off`；别的值用默认并记一行。"""
    raw = (os.environ.get(name) or "").strip().lower()
    if not raw:
        return default
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    _RUNTIME_ENV_BAD.append(f"{name}={raw!r} 不是开关值（1/0/true/false）⇒ 用默认 {default}")
    return default


ZCODE_MODE = (os.environ.get("FMA_ZCODE_MODE") or "yolo").strip().lower()
if ZCODE_MODE not in ("yolo", "edit"):
    _RUNTIME_ENV_BAD.append(
        f"FMA_ZCODE_MODE={ZCODE_MODE!r} 不是 ZCode 权限模式（yolo/edit）⇒ 用默认 yolo")
    ZCODE_MODE = "yolo"


STALL_SILENT = _num("FMA_STALL_SILENT", 300)   # 无输出+无连接+无CPU 连续这么久 → 判假死
STALL_CONN = _num("FMA_STALL_CONN", 1200)      # 仅有半开连接而无输出/CPU 的最长容忍
STALL_SAMPLE = _num("FMA_STALL_SAMPLE", 5)     # 看门狗采样间隔（秒）

# 人工决策（黄灯）

MAX_ATTEMPTS_PER_STAGE = 1   # 每阶段只执行 1 次：失败即转黄灯交用户决定（见 AGENTS.md 工作流说明）
# 「延长本次限时」的口径：
#     默认 30 分钟 → 到点亮黄灯问 → 你**追加** 10 分钟 ⇒ 本次临时上限 40 分钟
#     → 40 到点**再问一次** → 再追加…（反复迭代，直到 CALL_HARD_CAP）
#     这一轮的临时上限**只属于这一次执行**：`run_stage` 收尾会 pop 掉，下次重跑退回 30。
#
#   默认上限与延长天花板必须是**两个**量：合成一个 `RETRY_CAP_MAX = 1800`（既是默认上限、
#   又是天花板）会让「延长」**永远延不出去**；而 extend 若实现成**替换**
#   （`retry_cap = 你填的值`），填 10 就把上限从 30 **缩短**成 10 —— 与按钮上的「延长」二字
#   正好相反，且已跑过的时间仍算数 ⇒ 超限条件恒成立，那一轮等于被直接掐死。
RETRY_CAP_DEFAULT = _num("FMA_RETRY_CAP_DEFAULT", 1800)   # 不延长时的单次墙钟上限 = 30 分钟
RETRY_CAP_EXTRA_MAX = _num("FMA_RETRY_EXTRA_MAX", 3600)   # 一次「延长」最多**追加**多少 = 60 分钟
#   这个常量是**唯一出处**：面板输入框的 max 由 /api/hil 里 `retry_extra_max` 下发
#     （index.html 把它写进 `$('dc_cap').max`），前端提交时的钳位也照那个 max 走。
#     别在 HTML 或 JS 里再写一个硬编码的 30 —— 改一处不改另一处会出现"能填 60 但只发 30"。
RETRY_CAP_EXTRA_MIN = _num("FMA_RETRY_EXTRA_MIN", 600)    # 一次「延长」至少追加多少 = 10 分钟
# 天花板压在 CALL_HARD_CAP（3h）：那本来就是单次调用的墙钟硬上限，再高也没意义。
# （假死容忍**不跟**这个上限走 —— 它封在 STALL_SILENT / STALL_CONN，见 _effective_limits。）
RETRY_CAP_MAX = _num("FMA_RETRY_CAP_MAX", 10800)          # 反复延长后的**总上限天花板**
RETRY_CAP_MIN = RETRY_CAP_EXTRA_MIN          # 兼容旧名：等于 RETRY_CAP_EXTRA_MIN
# 超限（墙钟上限 / 假死）时是否仍强杀。False = 转黄灯但让任务继续跑，由用户决定（默认）；
# 置 True 则退回旧行为（立即强杀并走失败路径）。
OVERTIME_KILL = _flag("FMA_OVERTIME_KILL", False)
# 环境类启动错误自动重试一次，不占用阶段失败次数。
AUTO_RETRY_ENV_ERROR = _flag("FMA_AUTO_RETRY_ENV_ERROR", True)
CALL_HARD_CAP = _num("FMA_CALL_HARD_CAP", 10800)   # 单次内核调用硬上限（秒）= 3h。抬高它的唯一理由是：
                        # **这个上限拦的是"慢但真在干活"，不是假死** —— 真假死由看门狗负责（无输出+无
                        # CPU+无连接 300s；仅有连接宽限 STALL_CONN=1200s），比它灵敏得多。下面这一例：
                        # code 跑 112min 仍在做真活（网格 N 400→3200、长时间步 60→5s、26 项校验、
                        # 重导 result1-4.xlsx），被 120min 掐断后重试要从头读上下文+重写报告，
                        # 代价远超多等 30 分钟。改需重启生效。
CALL_PROTOCOL_CAP = _num("FMA_CALL_PROTOCOL_CAP", 900)  # 协议级修复（只补写 .verdict.json）的短上限
WAIT_AFTER_KILL = _num("FMA_WAIT_AFTER_KILL", 60)       # 看门狗强杀后最多再等读循环结束多久（秒）
# 「主 agent 已交卷，但后台任务还持有进程」的收尾

#   Workflow/后台 Agent 会让 ZCode 在所有后台任务结束后才退出。主 agent 已经
#   输出最终答复、报告也已落盘时，继续等只会陪后台复核空转（只剩少数 verify agent
#   时进程仍会空转，日志里只有每 10 分钟一次自动延长）。
#   看门狗按 `_result_exit_ready` 结束进程树，并按**正常完成**（rc=0）收尾 —— 不是
#   被打断，不走回滚/还原快照那条路。
RESULT_EXIT_QUIET = _num("FMA_RESULT_EXIT_QUIET", 60)   # 收到最终 result 后再等多久（秒）
TURN_EXIT_QUIET = _num("FMA_TURN_EXIT_QUIET", 600)      # 回合结束+报告落盘后，再等多久（秒）


def _absorb_note(note, sh):
    """把内核解析出来的一条 StreamNote 落到 sh 上（**驱动侧唯一**的状态机）。

    状态机留在驱动中，回合结束是看门狗与兜底的共同起点，事件解析和收尾判据保持一致。
    内核只负责把一行 stdout 翻译成 kind，这里负责全部判据。
    """
    if note is None:
        return
    kind = note.kind
    data = note.data or {}
    sid_in = data.get("session_id")
    if sid_in and not sh.get("session_id"):
        sh["session_id"] = sid_in        # init 事件带的会话 id，用来过滤子 agent 的收尾事件
    if kind == kernel_mod.base.KIND_MAIN_MESSAGE:
        # 主 agent 又说话了（后台任务回来把它唤醒）⇒ 上一个「回合结束」作废，重新计时。
        sh["turn_end_at"] = 0.0
        return
    if kind == kernel_mod.base.KIND_RESULT:
        sh["result_seen"] = True
        sh["turn_end_at"] = time.time()
        _merge_usage(sh, data)
        return
    if kind == kernel_mod.base.KIND_TURN_FAILED:
        # ZCode 也会转发子 agent 的事件。只记主会话的失败，避免一个子任务
        #   失败就把整阶段判成失败。session_id 在 turn.started 原始事件上先登记。
        if sh.get("session_id") and sid_in and sid_in != sh["session_id"]:
            return
        sh["turn_failed"] = True
        sh["turn_failure"] = str(data.get("failure_message") or "turn.failed")[:200]
        return
    if kind == kernel_mod.base.KIND_TURN_END:
        # 子 agent 的 hook / 回合完成也会被转发；只认主会话的收尾事件。
        #   这条过滤必须在 turn_end 分支里做：只过滤 hook_response 时，
        #   子 agent 的 stop_hook_summary 仍会把主 agent 的计时清零，兜底就永远不触发。
        if sh.get("session_id") and sid_in and sid_in != sh["session_id"]:
            return
        sh["turn_end_at"] = time.time()
        _merge_usage(sh, data)
        return
    _merge_usage(sh, data)


def _remember_main_session_event(obj, sh):
    """记下 ZCode 的主 session id；turn.started 本身不产生可展示的 StreamNote。"""
    if not isinstance(obj, dict) or obj.get("type") != "turn.started":
        return
    sid = obj.get("sessionId")
    if not sid:
        return
    sid = str(sid)
    if not sh.get("session_id"):
        sh["session_id"] = sid
    if sid == sh.get("session_id"):
        # 同一主会话开始新回合时，之前回合的失败不代表这次调用失败。
        sh["turn_failed"] = False
        sh.pop("turn_failure", None)


def _merge_usage(sh, data):
    """把用量/上下文累进 sh（成本计量用；内核能给多少就记多少，缺的不猜）。"""
    if not isinstance(data, dict):
        return
    if data.get("usage") is not None:
        sh["last_usage"] = data["usage"]
    for src, dst in (("total_tokens", "total_tokens"), ("context_window", "context_window"),
                     ("context_used", "context_used"), ("cache_hit", "cache_hit"),
                     ("token_count", "token_count"), ("projection", "projection")):
        if data.get(src) is not None:
            sh[dst] = data[src]


def _note_stream_event(obj, sh):
    """保留驱动回归入口，按 ZCode 事件契约吸收一行。"""
    _absorb_note(kernel_mod.ZCodeKernel().parse_line(obj), sh)

def _stage_report_file(sid):
    """本阶段声明的报告文件（盘上存在才返回）。write 的 report 是 `paper/main`，按 ROOT 找。"""
    stage = next((s for s in STAGES if s["id"] == sid), None)
    if not stage:
        return None
    rel = str(stage.get("report") or "")
    if not rel:
        return None
    for base in (REPORTS, ROOT):
        p = base / rel
        if p.is_file():
            return p
        for suf in (".tex", ".pdf", ".md"):
            q = p.with_suffix(suf)
            if q.is_file():
                return q
    return None


def _result_exit_ready(sid, t0, sh, now):
    """主 agent 已交卷、报告已落盘、回合结束后再无输出 → 可以结束进程树。

    只认两种“回合结束”：`result`（会话最终事件）或 `system/stop_hook_summary`
    （主 agent 的回合收尾）。后台 Agent 子任务回来时 CLI 会**唤醒**主 agent，stdout
    会继续更新 `last_out`，这里自然不成立 —— 正常的面板等待不会被误杀。
    报告必须在本阶段开跑之后写过（mtime >= t0-5），防止拿上一轮的旧报告判完成。
    """
    # 内核自己会等后台任务（zcode 的 -p 会等到没有后台 Agent/Bash/workflow 才退出）；
    #   这种内核下「回合结束 + 报告落盘」**不能**当收尾判据 —— 第一个回合结束时后台复核往往
    #   还在跑，杀掉进程树就把它们的结果作废了。只认 result（会话终止）才允许提前收。
    if sh.get("waits_bg") and not sh.get("result_seen"):
        return False
    turn_end = float(sh.get("turn_end_at") or 0)
    if not turn_end:
        return False
    # 面板锁还在 ⇒ 主 agent 可能正等子 agent（⑨ 的“写后审稿”就是先落稿再开面板），
    # 报告可能只是草稿。锁协议见 skills/_references/stage_discipline.md 第八节。
    if (ROOT / ".fma_panel_lock").exists():
        return False
    need = RESULT_EXIT_QUIET if sh.get("result_seen") else TURN_EXIT_QUIET
    if now - turn_end < need:
        return False
    # 用“回合结束”而不是“最后一行 stdout”计时：Stop hook 之后的 result/system
    # 收尾行不该把计时清零（那样一次多余的系统事件就能让兜底永远不触发）；
    # 真正被唤醒时会有主 agent 的 assistant 事件，`_note_stream_event` 已把
    # turn_end_at 清 0。
    rep = _stage_report_file(sid)
    try:
        return bool(rep and rep.stat().st_mtime >= t0 - 5)
    except OSError:
        return False


# 人工决策（黄灯）：上限、预估解析、待决策上下文


# 单次墙钟上限的按阶段默认值。只有一个全局默认（30 分钟）时，
#   各阶段的固有耗时差着一个量级：④ 编码计算一轮约 52 分钟 ⇒ 每轮必然弹一次超时黄灯
#   要人点「延长」，而「停止」就在同一面板上 —— 离丢掉整段重算只差一次点错，
#   所以这个默认值必须按阶段给。
#   这里只给有长尾证据的阶段抬高默认值；用户点过「延长」仍以他的值为准，
#   天花板仍是 `RETRY_CAP_MAX`。
#   **别因此关掉这盏灯**：它管的是"长时间没动静"，该看见的时候还得看见（假死由
#      `STALL_SILENT`/`STALL_CONN` 管，比它灵敏得多）。想全局调就改 `.env` 的
#      `FMA_RETRY_CAP_DEFAULT`；想给别的阶段也抬，往这张表里加。
STAGE_CAP_DEFAULT = {
    "code": 5400,       # ④：90 分钟（约为实际一轮耗时的 1.7 倍）
    # 下面几个是文字/版式阶段的耗时依据：
    #   · ⑪ cross：单轮 30–41 分钟，默认 30 分钟会频繁触发延长；
    #   · ⑭ format：常被连续延长，按 2h 给；
    #   · ⑮ verify：长跑可达 89 分钟（见 SKILL 注释），按 2.5h 给。
    # 只抬“不延长时的默认值”，天花板仍是 RETRY_CAP_MAX；假死由 STALL_SILENT/CONN 判。
    "cross": 5400,
    "format": 7200,
    # ⑫ rubric：现在只做风味审查（AI 痕迹/论文呈现 + 合规两路），不再跑全文内容扫描；
    #   按 1h 给，避免把旧的 2h 内容扫描预算继续留给一个更窄的门禁。
    "rubric": 3600,
    "verify": 9000,
}


def _default_cap(sid):
    """该阶段**不延长时**的默认墙钟上限（秒）。**单一出处** ——
    `_effective_limits` 与面板下发的 `retry_cap_default` 都走它，否则会出现
    「面板说默认 30 分钟、实际给 ④ 的是 90 分钟」这种自相矛盾。"""
    return STAGE_CAP_DEFAULT.get(sid) or RETRY_CAP_DEFAULT


def _effective_limits(sid, cap=None, has_conn=False):
    """本次调用实际生效的 (墙钟上限, 静默容忍)。

    用户点「延长本次限时」会把覆盖值写进 state["retry_cap"][sid]；这里**每轮现读**——
    与 state["stopping"] 同一范式，所以看门狗每 5s 采样都能拿到最新值，
    「点了按钮就救回正在跑的那一次」由此成立。

    cap（协议级修复的短上限）优先于用户覆盖：格式修复不该被延长到几小时。

    **墙钟上限与假死容忍是解耦的**。不要把用户给的总时长也拿去抬静默容忍，理由曾是
      "否则 STALL_CONN=1200 会先于 CALL_HARD_CAP 触发，用户设的 3 小时等于没设" ——
      这条不成立：先触发只是**问你一次**（黄灯不杀进程，任务照跑），而绑在一起的
      代价是**真·死进程要等满上限才被发现** —— 上限能一路追加到 3 小时，就是瞎等 3 小时。
      所以：上限可以往上追加，假死容忍**封在 STALL_SILENT / STALL_CONN**。
      代价如实说：慢但在等 API 的阶段会每 20 分钟亮一次黄灯问你，答一次「再延长」继续。
    """
    override = (state.get("retry_cap") or {}).get(sid)
    # 不给延长的**默认**上限是 RETRY_CAP_DEFAULT（30 分钟）；用户延长过就用他的（已累加），
    # 两者都夹在 RETRY_CAP_MAX（= CALL_HARD_CAP）之内 —— 天花板高于默认值，
    # 「延长」才真的能延长（两者同为 1800 时等于延不动）。
    cap_s = min(cap or override or _default_cap(sid), RETRY_CAP_MAX)
    limit = STALL_CONN if has_conn else STALL_SILENT
    return cap_s, limit


SCALE_RE = re.compile(r"\[SCALE_ESTIMATE\]\s*scale=([\d.]+)\s+elapsed=([\d.]+)s\s+total_est=(\d+)s")


def _parse_scale_estimate(text):
    """从子进程输出里抓最近一条 [SCALE_ESTIMATE] 行（SKILL 要求长脚本打印）。

    抓不到返回 None —— 面板就写「该阶段无法预估剩余时间」，**不编数字**。
    """
    hits = SCALE_RE.findall(text or "")
    if not hits:
        return None
    scale, elapsed, total = hits[-1]
    return {"scale": float(scale), "elapsed_s": float(elapsed), "total_est_s": int(total)}


def _code_fp():
    """**code/ 源码**目录指纹。注入 prompt 供 SKILL 写进产物 .meta.json 的 _code_fp，
    使「方法变没变」在产物层面可机器比对（详见 _references/stage_discipline.md 第四节）。

    必须排除 `code/outputs/`：那是**产物**，写一个 npz 就会改整目录指纹 ⇒ 该值退化成
    批次戳，每轮都把上一版产物全判成「方法变了」（实测：注入值
    cb5256c098fe，盘上 6 份 .meta.json 记的是 e3f944903258 ⇒ scan_reuse 永远 stale）。
    """
    try:
        return fingerprint(ROOT, ["code"], exclude=("code/outputs",))[:12]
    except Exception:
        return ""


def _default_repair_target(stage_id):
    """门禁失败时的默认回退目标。这张表与 STAGES[].gate 字符串必须一致，
    由 regression 的 test_gate_strings_agree_with_default_repair_map 强制。

    `verify: format` 只对**真·版式/图资产/编译**失败生效；⑮ 的协议失败
    （`no_report`/`verdict_malformed`/`verdict_conflict`）在 `_build_pending` 里
    单独置空推荐目标，引导「再试一次」重跑 ⑮，不套这条默认映射。
    """
    return {"review": "analysis", "audit": "code", "mathproof": "write",
            "cross": "fix", "verify": "format", "rubric": "fix",
            # 图缺陷的**默认**目标是 ⑦：它是唯一渲染图的**前序**阶段，画法/契约/登记都归它。
            # 冻结输入异常不使用默认回退目标。
            "figreview": "drawio"}.get(stage_id)


def _rubric_hands_off():
    """12Rubric-final 有没有 must/fatal 判词要 13Repair-by-rubric-verdict 处理？没有就该跳过 fix（省一次 agent 调用）。

    **现读裁决，不看内存标志**：断点续跑时 rubric 靠回执被跳过、`state["fix_required"]`
      是空的，用标志判会把该做的返修一起跳掉。
    只在裁决**明确通过**（PASS/APPROVED/CLEAN）且没有未解决项时才跳过。
      读不出来、UNVERIFIED、裁决缺失 → 一律返回 True —— **宁可多跑一次 fix，
      也不要漏掉该做的返修**。
    """
    stage = next((s for s in STAGES if s["id"] == "rubric"), None)
    if stage is None:
        return True                     # 没有 rubric 阶段 → 不做跳过判断
    # ⑫ 已被人「接受并披露 / 豁免」⇒ ⑬ 也跳过：⑬ 只是 ⑫ 的工具步骤，跳过 ⑫ 就该跟着
    #   跳过 ⑬。豁免后裁决里那条 FAIL 还在，只看裁决会误判成"要修"。
    if str(state["stages"].get("rubric") or "").startswith("done(disclosed"):
        return False
    try:
        decision = _gate_decision(stage)
    except Exception:
        return True
    if decision.get("status") not in {"PASS", "APPROVED", "CLEAN"}:
        return True
    return bool(decision.get("issues"))


# 人工定点修复后的重新认证（attest）

# 问题：回执答的是「盘面跟上次成功时一样吗」。人工修好的产物，答案必然是「不一样」——
# 于是驱动认为该阶段需要重做，而重做恰恰要**推翻刚做好的人工修正**。回执模型在
# 「人工修改」这一种情况下是反的。
#
# 这件事必须有**一等**的动作，不能靠手改 runtime/quality/stages.json 绕过 —— 手改容易
# 把别的工程的旧产物从 cache 里按文件名捞回来。`attest` 就是为此设的。
MANUAL_DIR = LOG_DIR / "quality" / "manual"


# 每个阶段对应哪些**客观校验**。空列表 = 该阶段本来就没有客观可验的东西
# （纯文稿类：文献方向、跨问一致性）—— 那时由人来担这个判断，不阻塞。
# 数学论证现在也要核实现契约的结构（⑩ 只审论文，但必须逐条登记 ⑤ 的认证项）。
#
# 必须**按阶段**选，不能一把梭全跑：这几个校验都是**全工作区级**的
#   （result_contract 查 results/、publication 查 paper/、visualization 查 figures/）。
#   全跑的话，认证任何一个阶段都会被**与它无关**的过期图/过期结果挡死 ——
#   例如上一轮留下的 7 张图快照过期，会让连 `attest literature` 这样的纯文稿阶段都被拒。
#   那样 attest 在中途基本没法用，等于没做。
_MANUAL_CHECK_FOR = {
    "analysis":   ["task_contract", "receipt_ledger"],
    "review":     ["task_contract"],
    "code":       ["result_contract", "visualization", "implementation_contract",
                   "problem_contract"],
    "robustness": ["result_contract", "problem_contract"],
    "audit":      ["result_contract", "implementation_contract", "problem_contract"],
    "drawio":     ["visualization", "problem_contract"],
    "figreview":  ["problem_contract"],
    "write":      ["publication", "visualization", "problem_contract"],
    "format":     ["publication", "visualization", "problem_contract"],
    "mathproof":  ["implementation_contract"], "cross": ["problem_contract"],
    "verify":     ["publication", "visualization", "result_contract",
                   "implementation_contract", "problem_contract"],
    "fix":        ["publication", "visualization"],
    "literature": [], "demo": [],
}


def _manual_checks(stage_id):
    """人工认证前必跑的**客观校验**（按阶段选，见 `_MANUAL_CHECK_FOR`）。

    返回 {"ran": [...], "failed": [...]}。原则：**能客观验的必须验，验不过就不许认证** ——
    否则等于替驱动撒谎，把人手改过的 verdict 洗成 PASS。但**没得验的就不验**，
    不能拿无关阶段的检查当门。
    """
    ran, failed = [], []
    want = _MANUAL_CHECK_FOR.get(stage_id, [])

    def run(label, fn):
        try:
            problems = fn()
        except Exception as exc:                     # 跑不起来也算失败，不放行
            failed.append(f"{label} 无法执行：{exc}")
            return
        ran.append(label)
        if problems:
            failed.append(f"{label}：{'; '.join(str(p) for p in problems)[:400]}")

    if "result_contract" in want and (ROOT / "config/result_contract.json").exists():
        run("result_contract audit", lambda: audit_results(ROOT, rendered=False))
    if "implementation_contract" in want and (impl_contract.enabled(ROOT)
                                               or (ROOT / impl_contract.CONTRACT_REL).is_file()):
        _impl_stage = stage_id if stage_id in ("code", "audit", "mathproof") else "audit"
        # 人工认证只跑**结构/覆盖**；实质 FAIL 是 ⑤ 的判词，不能由 attest 洗成通过。
        run("implementation contract", lambda: impl_contract.structural_issues(ROOT, _impl_stage))
    if "problem_contract" in want and problem_contract.enabled(ROOT):
        _pc_stage = stage_id if stage_id in problem_contract.CHECK_STAGES else "all"
        run("problem contract",
            lambda: problem_contract.hard_problems(ROOT, _pc_stage))
    if "publication" in want and (ROOT / "config/publication.json").exists() \
            and (ROOT / "paper" / "main.pdf").exists():
        run("publication check", lambda: audit_publication(ROOT))
    if "visualization" in want and (ROOT / "config/visualization.json").exists() \
            and (ROOT / "figures" / "manifest.json").exists():
        run("visualization audit", lambda: audit_figures(ROOT))
    if "task_contract" in want and (ROOT / "config/content_quality.json").exists() \
            and (REPORTS / "TASK_CONTRACT.json").exists():
        run("task contract", lambda: task_contract_issues(ROOT))
    # 人工认证也不能替"返修记录自证"背书：探针只在版本/返修记录里出现 = 正文没改。
    if "receipt_ledger" in want and (ROOT / "config/content_quality.json").exists():
        run("receipt ledger", lambda: receipt_ledger_issues(ROOT))
    return {"ran": ran, "failed": failed}


def _taken_over(idx, store):
    """本阶段的「产物变了」是否已被某个**后序阶段**的合法回执解释掉？

    典型情形：`format` 的职责就是改 `write` 写出来的 `paper/`（浮体位置、表宽、溢出压缩）。
    format 跑完且回执有效之后，write 自己的产出指纹必然与它上次成功的回执对不上 ——
    但那是 **format 干的**，不是「有人改了 write 的产物」。不排除的话：
      · 面板会永久把 `产物已改` 挂在 write 头上（本文件自己的注释说这个标记的用途是
        「人工改过哪个阶段」的机器判据）；
      · `_attest_default` 会默认把 attest 指向 write，诱导人去认证一份自己没动过的东西。
    （接管路径顺手重存回执会把标记压掉，也会抹掉「人工认证」标记；
    所以改成在**读取侧**解释，两边都不牺牲。）

    判据：存在后序阶段 T，其回执有效，且 T 的产物集与本阶段的产物集有交集。
    """
    mine = set(ARTIFACTS.get(STAGES[idx]["id"], []))
    for t in STAGES[idx + 1:]:
        theirs = set(ARTIFACTS.get(t["id"], []))
        if not (mine & theirs):
            continue
        try:
            orec = store.records.get(t["id"]) or {}
            # 与 `_later_paper_owner` / `_taken_over_by` 同一套判据：**只比事实半份**
            #   （artifacts + outputs）。拿整份 digest（含 instructions）比时，改一条共享的
            #   `AGENTS.md` 就会让所有 owner 的匹配落空 ⇒ 面板误报「产物已改」、
            #   attest 默认指错阶段。
            oart, _oins = _input_split(t)
            if (orec.get("artifacts") == oart
                    and orec.get("outputs") == _output_digest(t)
                    and _artifact_ok(t)):
                return t["id"]
        except Exception:
            continue
    return None


def _attest_default(cur_sid):
    """attest 的默认目标 = **最后一个「产物被改过」的非门禁阶段**（含当前阶段自身）。

    为什么不能读 `pending["attest_default"]`：那个值是黄灯亮起那一刻算的，
    而人**总是先改文件、再点认证**，所以盘面已经又变了。必须现算。
    """
    idx = STAGE_IDX[cur_sid]
    store = _receipt_store()
    best = None
    for s in STAGES[:idx + 1]:
        if s.get("gate") or not _artifact_ok(s):
            continue                          # 门禁不做 attest；产物不在盘上不能认证
        try:
            rec = store.records.get(s["id"]) or {}
            # 同上：被后序阶段（如 format）解释掉的变更不算「有人改了这个阶段」。
            changed = (bool(rec) and rec.get("outputs") != _output_digest(s)
                       and _taken_over(STAGE_IDX[s["id"]], store) is None)
        except Exception:
            changed = False
        if changed:
            best = s["id"]
    if best is None:
        cur = STAGES[idx]
        if not cur.get("gate") and _artifact_ok(cur):
            best = cur["id"]      # 卡在非门禁阶段自己（如 code 崩了、人手工跑完脚本）
    return best


def _artifact_hashes(stage_id):
    """被认证阶段声明的产物的 sha256 —— 审计留痕用，让「人改了什么」事后可追。"""
    out = {}
    for rel in ARTIFACTS.get(stage_id, []):
        p = ROOT / rel
        if p.is_file():
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file():
                    out[str(f.relative_to(ROOT))] = hashlib.sha256(f.read_bytes()).hexdigest()[:16]
    return out


def _do_attest(target, note, cur_sid=None):
    """人工定点修复后的重新认证。`cur_sid=None` 表示当前没有黄灯（CLI 独立调用）。

    所有校验都在这儿，缺一不可：
      · 目标必须是已知阶段（且当有黄灯时，必须是当前阶段或其**前序**）
      · **门禁阶段不能认证** —— 要放行门禁请用 disclose，否则会把人工改过的
        verdict 洗成 PASS
      · 产物必须真的在盘上 —— 对不存在的产物写回执等于撒谎
      · 客观校验（页数/结果契约/图证据）必须过 —— 过不了就不许认证
      · 写盘后**重新读盘**自检，确认落盘的是它自己算的那份
    """
    if target not in STAGE_IDX:
        raise HTTPException(400, f"未知的认证目标 {target!r}")
    ti = STAGE_IDX[target]
    if cur_sid is not None and ti > STAGE_IDX[cur_sid]:
        raise HTTPException(400, f"认证目标必须是当前阶段或其前序阶段，收到 {target!r}")
    st = STAGES[ti]
    if st.get("gate"):
        raise HTTPException(400, "门禁阶段不能人工认证 —— 要放行门禁请用「接受并披露」"
                                 "（人工把 verdict 洗成 PASS 会造成同样污染）")
    if target == "intake":
        # ⓪ 读题用「确认」而不是「人工认证」：认证的语义是"产物没坏、只是被手工重做了"，
        #   它会写 manual 回执并把这一阶段直接标完成 —— 那就把"这批上传原件还没被人核对过"
        #   这件事绕过去了，而**核对正是这一步的全部意义**。
        raise HTTPException(400, "读题这一步请用「确认」而不是「人工认证」——"
                                 "确认会把你核对过的题面与分类落盘并留下审计痕")
    if not _artifact_ok(st):
        raise HTTPException(400, f"{target} 的产物不在盘上（reports/{st['report']}），"
                                 "不能凭空认证 —— 那等于往 stages.json 里撒谎")
    checks = _manual_checks(target)
    if checks["failed"]:
        raise HTTPException(400, "客观校验未通过，不能认证：" + "；".join(checks["failed"]))
    _in_art, _in_ins = _input_split(st)
    in_d, out_d = _in_art + ":" + _in_ins, _output_digest(st)
    try:
        store = _receipt_store()
        store.save(target, in_d, out_d, state["run_id"], manual=True,
                   artifacts=_in_art, instructions=_in_ins)
        # 自检必须**重新读盘**再比，不能写成 `store.matches(...)`：那是同一个内存对象刚被
        # 自己写过，恒为 True，这条「防污染最后一道」就成了假的。
        if not StageReceipts(LOG_DIR / "quality" / "stages.json").matches(target, in_d, out_d):
            raise HTTPException(500, "回执落盘后自检失败，拒绝继续（防污染的最后一道）")
        trail = _record_manual(target, note, in_d, out_d, checks)
    except HTTPException:
        raise
    except Exception as exc:
        # 回执可能已写、留痕没写成。回执本身是对的（当前盘面），所以不清；只如实报错。
        raise HTTPException(500, f"认证过程中出错（回执可能已写入，请刷新查看）：{exc}")
    state["stages"][target] = "done(manual)"
    # 回执刚按**当前盘面**（含最新指令）重写过 → 它不再"按旧要求交付"，标记到此为止。
    # 不摘的话面板会同时说「人工认证」和「按旧要求交付」，自相矛盾。
    state["stale_instr"].discard(target)
    _set_pending(None)
    _tick(target)
    where = f"[{cur_sid}]" if cur_sid else "[CLI]"
    log(f"🔧 {where} 人工认证 {target}：以当前盘面重新认证（校验 {checks['ran'] or '无可用项'}）；"
        f"留痕 {trail.relative_to(ROOT)}")
    emit("state", state2dict())
    return {"ok": True, "action": "attest", "attested": target,
            "checks_ran": checks["ran"], "trail": str(trail.relative_to(ROOT)),
            # 认证的语义是「这一步的产物已被人工修好、按盘面复用」⇒ 起点就是它自己
            # （`run_stage` 会命中刚重写的回执、判复用），随后往下走。
            "resume_from": target,
            "resume_index": STAGE_IDX.get(target, 0), "resumed": True}


async def _attest_without_pending(req):
    """没有黄灯时的 attest（CLI 独立调用）。必须显式给 `--stage`。"""
    if not req.stage:
        raise HTTPException(400, "没有待决策项时必须用 --stage 指定要认证的阶段")
    return _do_attest(req.stage, req.note)


def _record_manual(stage_id, note, in_digest, out_digest, checks):
    """把人工认证落成审计留痕。**没有这一步的「重新认证」就是污染** ——
    上次手改 verdict 之所以被登记为一次污染，正是因为什么都没留下。"""
    MANUAL_DIR.mkdir(parents=True, exist_ok=True)
    path = MANUAL_DIR / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{stage_id}.json"
    atomic_json(path, {"stage": stage_id, "at": datetime.now().isoformat(),
                       "note": note, "run_id": state["run_id"],
                       "input_digest": in_digest, "output_digest": out_digest,
                       "checks_ran": checks["ran"],
                       "artifacts": _artifact_hashes(stage_id)})
    return path


def _action_set(sid, kind, status, has_artifact, attest_default,
                *, stale=False, stale_findings_ok=False, limit_kind="cap", capped=False):
    """这个黄灯**现在**允许哪些处置。

    单一事实来源：`_build_pending`（算黄灯）与 `_load_pending`（复活旧黄灯时对账）
      都调它。分开写迟早漂移，而漂移的后果是面板给出**做不成事的按钮**。

    为什么要单独抽出来：复活一条**旧快照**时，字段齐全、语义也没过期，
      但驱动的**动作集变了**（例如新增了「只重做图（不重算）」）—— 旧快照的 `actions`
      里没有它，重启后那个按钮**根本不会出现**，看起来像功能没生效。
      所以不能走"在复活路径里**直接调 `_build_pending` 重算整份**"这条路：
      `test_a_current_pending_survives_untouched` 钉着它（那条护栏 monkeypatch `_build_pending`
      抛异常，测的就是"本版写的 pending 不许重算"）；而且 `_build_pending` 一旦抛错，
      外层的 `except` 会把**整个黄灯**吞掉（比少个按钮严重得多）。
      所以：只算动作集，拿现成的输入，不碰别的东西。
    """
    if kind == "overtime":
        # 超时的出路与**裁决新鲜度无关**，必须排在两条 stale 分支之前：
        #   排在它们之后的话，只要那份裁决同时是"过期"的（复活旧黄灯时按当前盘面重算
        #   就会撞上），actions 被压成 `['retry']` ⇒ 面板上延长控件整组不显示
        #   （⑪跨问一致性超时那盏灯就是这么把控件整组丢掉的）。
        #   延长的语义是"别杀它、再给点时间"，跟"那份裁决是否按旧判据写的"毫不相干。
        #   它同时**先于**下面的「读题确认」：超时说明这一步还没跑完，那时给「确认」按钮
        #     等于让人在不存在的结论上签字。
        #   「延长」只对**墙钟上限**那一类有意义：
        #     · 假死/静默灯（`limit_kind="stall"`）：延长的是墙钟上限，而它管的是"没输出"，
        #       点了不但没用，还会因为 cap_s 变了让键变化 ⇒ **下一轮 5 秒后又原样亮一遍**；
        #     · 协议级修复（`capped=True`，`CALL_PROTOCOL_CAP=900`）：`_effective_limits` 里
        #       `cap` 永远压过用户覆盖 ⇒ 点「延长」只写进 state 却对它毫无作用，日志还写
        #       「追加 10 分钟」是骗人的（状态栏会写 40 分钟、实际仍是 15 分钟）。
        #     这两种情况**不给延长按钮**，文案里另说该用什么。
        actions = (["retry", "extend"] if (limit_kind == "cap" and not capped) else ["retry"])
    elif sid == "intake":
        # ⓪ 读题这一步的出路只有两条：
        #   · `confirm`：把人核对过的题面与分类落盘、然后从 ① 起跑（这是它的放行动作）；
        #   · `retry`：让它重读一遍（`kind != "intake"` 时 —— 例如它自己跑失败了 —— 只有重试）。
        # 不给 `rollback`：它在链首，`_target_index` 必拒（target 必须是严格前序，见 ⑧
        #   那段"⑦ 不能指自己"的注释）⇒ 那会是一个"点下去必然 400"的按钮；
        # 不给 `disclose`：disclose 的语义是"认下已知残余、写进论文"（会写 `waivers.json`
        #   与 `_KNOWN_WRITING_RESIDUALS.md`）—— 这里根本没有产物缺陷，是让人**确认一份事实**，
        #   套上去会把审计痕写歪；
        # 不给 `attest`：人工认证会写 manual 回执，反而把"这批原件还没被确认"绕过去。
        actions = ["confirm", "retry"] if kind == "intake" else ["retry"]
    elif stale and not stale_findings_ok:
        # 被审正文已经变了 → 只有一条出路：重跑本门禁。**不给 rollback** ——
        # findings 指向的文字已不存在，退过去等于拿旧地图找新路。
        actions = ["retry"]
    elif stale_findings_ok:
        # 正文没动，只是要求/判据变了 → findings 仍然指着真实存在的文字，回退是有意义的。
        # 两条路都给：重判（拿一份按新要求写的裁决）或直接退上游改（省一次 20 分钟重审）。
        actions = ["retry", "rollback", "disclose"]
    elif kind == "driver":
        # 驱动异常 / 交付包收集失败：没有可披露的产物结论
        actions = ["retry", "rollback"]
    elif not has_artifact or status == "unverified":
        # 无产物 → 没东西可披露；unverified → 产物与被审对象不对应，披露它不安全
        actions = ["retry", "rollback"]
    else:
        actions = ["retry", "rollback", "disclose"]
    # attest 与上面的动作**正交**：上面答的是「这个卡住的阶段怎么办」，
    # attest 答的是「手工改了**前面某个阶段**的产物，别让它重跑」。
    # 只要存在可认证的目标（有产物 + 非门禁）就提供，与当前黄灯类型无关。
    # `attest`（人工认证）**不给读题的黄灯**：认证会写 manual 回执、把这一阶段
    #   直接标完成 —— 那就把"这批上传原件还没被人核对过"这件事绕过去了，而**核对正是这一步的
    #   全部意义**。要放行请用它的专属动作 `confirm`（见 `_do_intake_confirm`）。
    if attest_default and sid != "intake":
        actions = actions + ["attest"]
    return actions


def _borrowed_upstream_issues(stage):
    """非门禁阶段**交回**时，把它上一轮拿到的**上游门禁回执**里的未解决项借过来。

    为什么需要它：⑥稳健性 交回 ④编码计算 时，
    它自己**不是门禁**（`gate=None`）⇒ `_build_pending` 给它 `{}` ⇒ pending 的 `issues`
    天然为空，两个消费者于是**一起失明**：

      · `_figure_only_defects([])` = False ⇒ 明明是纯图缺陷（⑧ 那 6 条 `category` 全是
        `diagram`），也把 ④ 的 `code/`+`results/` **整包**搬进 cache（86 MB / 4 个阶段）
        ⇒ ④ 回来得自己 robocopy 搬回（约 90 s；**想不起来就是从零重算，小时级**）；
      · `_has_actionable_feedback({})` = False ⇒ 给 ④ 的提示词写成「上游门禁这次**没有跑完**…
        **仅供排查**…**与本阶段无关**」—— 而那张交回单**正是**它要执行的返修单。

    借的对象 = **本阶段上一轮拿到的回执**（回退时记进 `state["hint_src"][sid]` 的那个
    feedback 目录）—— 那正是它被要求去修的那批缺陷。两条硬边界（**宁可少借，不可借错**）：

      · 只认**门禁**的裁决（`gate` 非空）：非门禁的"裁决"是空壳，没有判据可言；
      · **不判"前序/下游"**：判一个阶段的那个门禁常常排在它**之后**（⑧绘图门禁 在 ⑦ 之后，
        它才是审 ⑦ 的图的那个门禁）—— 写成"只认前序"会把它误杀；
      · 查不到 / 读不出 ⇒ 返回 `None` ⇒ 调用方按**空**处理，与今天一样保守
        （与 `_figure_only_defects` 同一条纪律：宁可多算一次，不可拿旧数当新数）。

    **残余风险（已知，接受）**：判据是"⑦ 上一轮拿到的回执全 diagram"，而 ⑦ 交回的**动机**
      不在回执里（它 SKILL 的另一条触发词是"画图所需的关键数据缺失"）。若它这次的动机其实是
      数据缺失、而上一轮回执恰好是 ⑧ 那份全 diagram 的 FAIL ⇒ 会被判成纯图 ⇒ 数值产物不搬。
      为什么接受：`figure_only` 只决定**搬不搬**，不决定**跑不跑** —— ④ 照样跑、照样拿到交回单，
      真要重算随时能重算；数值真出问题还有 ⑤ 在盯。**保守那一侧没动**（借不到 ⇒ 照搬）。
    """
    if stage.get("gate"):
        return None                     # 门禁自己有裁决，不需要借
    folder = (state.get("hint_src") or {}).get(stage["id"])
    if not folder:
        return None
    try:
        obj = json.loads((ROOT / folder / "gate_decision.json").read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        return None
    src = str(obj.get("stage") or "")
    # **刻意不要求它是"前序"**：判一个阶段的那个门禁常常排在它**之后** —— ⑧绘图门禁 在
    #   ⑦技术路线图 之后，它才是审 ⑦ 的图的那个门禁 —— 写成"只认前序"会把它**误杀**。
    #   真正的"相关性"由 `hint_src` 本身保证 —— 那条记录**只在回退投递时**写下，
    #   也就是"这个阶段被要求按这份回执返修"的那一刻。
    if src not in STAGE_IDX or not STAGES[STAGE_IDX[src]].get("gate"):
        return None
    issues = [i for i in (obj.get("issues") or []) if isinstance(i, dict)]
    return issues or None


def _build_pending(stage, kind, status, reason, *, verdict="", decision=None, tail="",
                   handback=None, limit_kind="cap", capped=False):
    """构造待决策上下文。前端面板全靠它渲染。

    `handback` 由调用方（run_all）预先算好并传入 —— 本函数**不自己调 check_handback**，
    因为那个函数有副作用（会把上轮遗留的 HANDBACK 归档放行），埋在「构造一个 dict」里不合适。
    """
    sid = stage["id"]
    idx = next((i for i, s in enumerate(STAGES) if s["id"] == sid), 0)
    dec = decision if decision is not None else ({} if not stage.get("gate") else _gate_decision(stage))
    if handback is not None and not dec.get("issues"):
        # 交回那条路（见 `_borrowed_upstream_issues`）：借上游门禁的未解决项，否则
        #   `_figure_only_defects` 与 `_has_actionable_feedback` 会一起失明。
        dec = dict(dec, issues=_borrowed_upstream_issues(stage) or [])
    # 裁决过期时 `issues` 是空的（那份裁决按旧要求写的，不参与路由），但它查出来的东西
    # **不能丢** —— 人对下一轮该怎么办，靠的就是这批 findings。放进 `stale_issues` 里展示。
    stale = dec.get("reason") == "verdict_stale"
    # 过期里还要再分一层：**被审的正文动没动**。
    #   · 正文动了（artifacts 段变）→ findings 指的东西已经不是现在这份，只能重判；
    #   · 只是做法要求/判据/驱动代码变了 → 正文一个字没动，findings 仍然成立，
    #     退给上游是**有意义**的，不该堵死（改一次
    #     `skills/_references/` 就让在飞裁决作废，而上游报告没变 —— 那种情况要重判 20+ 分钟纯属浪费）。
    stale_findings_ok = stale and not (dec.get("stale_digest") or {}).get("artifacts_changed")
    issues = ((dec.get("stale_issues") if stale else dec.get("issues")) or [])[:12]

    # 推荐的回退目标，优先级：agent 显式交回 > 裁决给的 target > 默认映射
    # 正文真的动了才例外：上游没有可修的东西，该重做的是**本门禁**。
    hold_for_user = bool(dec.get("hold_for_user"))
    prior_gate_miss = bool(dec.get("prior_gate_miss"))
    prior_target = dec.get("prior_gate_miss_target")
    prior_zone = dec.get("prior_gate_miss_zone")
    if handback is not None:
        hb_sid = STAGES[handback]["id"]
        if sid == "figreview" and hb_sid != "drawio":
            hold_for_user = True
            prior_gate_miss = True
            prior_target = prior_target or hb_sid
            prior_zone = prior_zone or stage_zone(hb_sid)
        elif stage.get("gate") and is_cross_zone_backward(sid, hb_sid):
            hold_for_user = True
            prior_gate_miss = True
            prior_target = prior_target or hb_sid
            prior_zone = prior_zone or stage_zone(hb_sid)
    if hold_for_user or (stale and not stale_findings_ok):
        recommended, source = None, "none"
    elif handback is not None:
        recommended, source = STAGES[handback]["id"], "handback"
    elif sid == "verify" and str(dec.get("reason") or "") in VERIFY_PROTOCOL_RETRY_REASONS:
        recommended, source = None, "none"
    else:
        raw = dec.get("target")
        fb = _default_repair_target(sid)
        recommended, source = None, "none"
        for cand, src in ((raw, "verdict"), (fb, "default")):
            if not cand:
                continue
            try:
                cand_sid = STAGES[_target_index(cand, idx)]["id"]
                if is_cross_zone_backward(sid, cand_sid):
                    continue
                recommended, source = cand_sid, src
                break
            except Exception:
                continue

    # 候选 = 当前阶段之前的全部前序阶段。unchanged=True 的项回退过去会直接 done(skip)，
    # 前端灰显并加注，免得用户以为「回退了却什么都没发生」。
    #
    # `out_changed` 单独算：它答的是「这个阶段的**产物**跟它上次成功时比变了吗」。
    # 这正是「人工改过哪个阶段的产物」的机器判据 —— attest 的默认目标就选它。
    store = _receipt_store()
    candidates = []
    for i, s in enumerate(STAGES[:idx]):
        try:
            out_cur = _output_digest(s)
            rec = store.records.get(s["id"]) or {}
            # `and not _taken_over(...)`：format 改过 paper 之后，write 的产出指纹必然
            #   与它自己的回执对不上 —— 但那是 format 干的，不该挂「产物已改」到 write 头上。
            out_changed = (bool(rec) and rec.get("outputs") != out_cur
                           and _taken_over(i, store) is None)
            unch = bool(store.matches(s["id"], _input_digest(s), out_cur))
        except Exception:
            out_changed, unch = False, False
        candidates.append({"id": s["id"], "unchanged": unch, "out_changed": out_changed,
                           "attestable": s.get("gate") is None})

    # attest 默认目标见 _attest_default()：最后一个「产物被改过」的非门禁前序阶段。
    # 这个值是**黄灯亮起那一刻**算的；人改文件必然在其后，所以界面上的按钮可能滞后。
    #    `_apply_decision` 里的 attest 分支**不看这里**，以当前盘面重算 —— 否则
    #    「先改文件再点认证」会被一个过期的 actions 列表挡在门外。
    attest_default = _attest_default(sid)
    # 默认目标可能是**当前阶段自己**（卡在非门禁阶段，如 code 崩了、人手工跑完脚本）。
    # 而 candidates 只含严格前序 —— 不补进去的话，前端把默认值赋给下拉会赋不中，
    # 整个单选框被反选成空、用户也没法显式选它。服务端靠 `req.stage or _attest_default`
    # 恰好兜住，但面板表现为空白。
    if attest_default and not any(c["id"] == attest_default for c in candidates):
        # out_changed 要算**真值**：硬编码 True 会让面板给一个其实没被改过的阶段
        #   挂上「产物已改」（demo 全链跑完后就会这样）。
        _cur = store.records.get(sid) or {}
        try:
            _oc = bool(_cur) and _cur.get("outputs") != _output_digest(stage)
        except (OSError, TypeError, ValueError):
            _oc = False
        candidates.append({"id": attest_default, "unchanged": False, "out_changed": _oc,
                           "attestable": not stage.get("gate"),
                           # 它不是合法回退目标时（== 当前阶段、或已排到当前阶段之后）
                           #   打标，前端据此注明「仅用于人工认证」并在回退时拦下 ——
                           #   否则面板会给一个点下去必然 400 的选项 —— 非门禁阶段失败时
                           #   attest_default 常是**当前阶段自己**。
                           "only_attest": STAGE_IDX.get(attest_default, -1) >= idx})

    # 用户主动暂停的灯，即使半成品还没通过 artifact 校验，也要保留「接受并披露」：
    #   暂停的语义是"先停在这里看盘面"，不是"这一阶段没产物"；把 disclose 收掉会让
    #   面板又回到"只剩重跑/回退"的老问题。`_load_pending` 的 paused 分支同样按 True 算。
    has_artifact = _artifact_ok(stage) or kind == "paused"
    # 动作集见 `_action_set`（单一事实来源 —— 复活旧黄灯时也要拿它现算对账）。
    actions = _action_set(sid, kind, status, has_artifact, attest_default,
                          stale=stale, stale_findings_ok=stale_findings_ok,
                          limit_kind=limit_kind, capped=capped)

    if hold_for_user:
        actions = [action for action in actions if action != "disclose"]
    if (prior_gate_miss or hold_for_user) and stage.get("gate"):
        if "dismiss" not in actions:
            actions = actions + ["dismiss"]
        if sid in _FIX_HANDOFF_JUDGES and "local_fix" not in actions:
            actions = actions + ["local_fix"]
    out = {"stage": sid, "zone": stage_zone(sid), "kind": kind, "status": status, "reason": reason,
            **({"hold_for_user": True} if hold_for_user else {}),
            **({"prior_gate_miss": True} if prior_gate_miss else {}),
            **({"prior_gate_miss_target": prior_target} if prior_target else {}),
            **({"prior_gate_miss_zone": prior_zone} if prior_zone else {}),
            **({"arbitration": dec.get("arbitration")} if isinstance(dec.get("arbitration"), dict) else {}),
            "verdict": verdict, "report": stage.get("report", ""), "issues": issues,
            # 轻微/可选项**不进返修、不拦链**，但必须让人在决策面板上看得见 ——
            # 「加个对比会更好」这类要靠成本估计判断值不值得为它多跑一轮，
            # 只写在报告里等于没提。见 12Rubric-final 的 tier 设计。
            # 轻微/可选：面板默认**折叠**显示（见 index.html 的 renderDecision）。
            # 一轮定点返修会留下几十条文字痕迹（一轮 23 条是常见量级，全是"只改一句/
            # 不改任何数值/订正引用"级），全铺开会把面板淹掉、也让人误以为"问题这么多"。
            # 上限放到 40（一次展开够看完），同时给总数 —— 前端要如实说「共 N 条」，
            # 不能只报"显示几条"让人以为是全部。
            "advisories": (dec.get("advisories") or [])[:40],
            "advisories_total": len(dec.get("advisories") or []),
            "recommended": recommended, "recommended_source": source,
            "candidates": candidates, "actions": actions,
            "attest_default": attest_default,
            # 「延长」是**追加**：默认追加 RETRY_CAP_EXTRA_MIN（10 分钟），一次最多追加
            # RETRY_CAP_EXTRA_MAX（60 分钟），反复追加总天花板 RETRY_CAP_MAX。
            # `retry_cap_default` 是**当前已生效的上限**（含之前追加过的），面板拿它显示
            # 「30 → 40 分钟」。
            "retry_cap_default": _effective_limits(sid)[0],
            "retry_extra_default": RETRY_CAP_EXTRA_MIN,
            "retry_extra_max": RETRY_CAP_EXTRA_MAX,
            "retry_cap_max": RETRY_CAP_MAX,
            "retry_cap_min": RETRY_CAP_MIN,
            "attempts": dict(state.get("attempts") or {}), "tail": (tail or "")[-1500:],
            "has_artifact": bool(has_artifact),
            "estimate": _parse_scale_estimate(tail),
            # ⑬ 暂停/失败时把交接方一起落进 pending：驱动重启后
            # `_load_pending` 据此恢复 `fix_loop_return`，否则「再试一次」还是会
            # 从 ⑬ 直接走去 ⑭，跳过 ⑪/⑫。
            "fix_handoff": (str(state.get("fix_loop_return") or "")
                            if sid == "fix" else ""),
            # 交接时的附录基线也要跨进程存活：否则暂停-重启后 ⑬ 只改附录，
            # ⑪/⑫ 仍然会被“输入指纹只看 paper/”骗过去、跳过复评。
            "fix_handoff_appendix": (str(state.get("fix_handoff_appendix") or "")
                                     if sid == "fix" else ""),
            # 复评批的 id 与轮数也要落盘：驱动重启后 `_load_pending` 靠它恢复
            # 「上一轮清单」与「同一批已修几轮」，否则重启会把同一批当成首轮
            # （新 soft 被错降级 / 已到顶的批次又白送 3 轮）。
            "fix_required": [str(x) for x in (state.get("fix_required") or [])
                             if str(x).strip()],
            "fix_required_owner": str(state.get("fix_required_owner") or ""),
            "fix_required_issues": _fix_required_issues(),
            "fix_rounds": {str(k): int(v) for k, v in (state.get("fix_rounds") or {}).items()
                           if isinstance(v, (int, float))},
            "created_at": datetime.now().isoformat()}
    # ⓪ 读题的面板字段**从盘上现算**合进来，不靠快照：
    #   `_load_pending()` 的"早期驱动写下的快照"分支会调本函数**整份重算** ——
    #   只存在于快照里的字段会被静默丢掉 ⇒ 重启之后用户看到一个只有「再试一次」的空面板，
    #   而且**看不出少了东西**。现算既修这个，也让重启前后的黄灯内容一致。
    if sid == "intake" and kind == "intake":
        try:
            out.update(_intake_panel_fields())
        except Exception as exc:                      # noqa: BLE001 —— 面板画不全也不该吞掉黄灯
            log(f"⚠️ 读题面板字段构造失败（不影响「确认 / 再试一次」两个按钮）：{exc}")
    return out


# 披露豁免（机器可读）

# 「接受并披露」必须落成显式标记，不能靠写 reason 散文 ——
# reports/_KNOWN_WRITING_RESIDUALS.md §0 记着这条：机器只读 status 不读 reason ——
# 只靠写 reason 散文的话，人只能去手改 .verdict.json 把 REVISE 洗成 PASS。
WAIVER_FILE = LOG_DIR / "quality" / "waivers.json"


def _load_waivers():
    try:
        return json.loads(WAIVER_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_waivers(w):
    WAIVER_FILE.parent.mkdir(parents=True, exist_ok=True)
    WAIVER_FILE.write_text(json.dumps(w, ensure_ascii=False, indent=2), encoding="utf-8")


def _waived(sid, stage):
    """该阶段是否被人工豁免**且输入未变**。输入一变豁免自动失效、门禁重新生效。"""
    rec = _load_waivers().get(sid)
    if not rec:
        return None
    try:
        if rec.get("digest") != _input_digest(stage):
            return None
    except Exception:
        return None
    return rec


def _append_residual(stage, reason, verdict, issues, note, run_id):
    """把披露写进 _KNOWN_WRITING_RESIDUALS.md（**追加**，不重写）。

    该文件是下游 agent 会读的活交付件，现有内容被逐字引用 —— 所以新章节必须带
    [HIL-DISCLOSE ...] 标记，让人和 grep 都能把它与人工撰写的章节区分开。
    """
    p = REPORTS / "_KNOWN_WRITING_RESIDUALS.md"
    hdr = (f"\n\n## [HIL-DISCLOSE {datetime.now().strftime('%Y-%m-%d %H:%M')}] "
           f"人工降级披露：{stage['id']}\n\n"
           f"> 由 Web 驱动 `/api/decision(action=disclose)` 写入。**未经修复**；"
           f"下游引用本阶段结论时必须回源复核。\n\n"
           f"- 卡住原因：{reason}\n- 门禁裁决：`{verdict or '—'}`\n"
           f"- 用户批注：{note or '（无）'}\n"
           f"- 机器可读标记：`runtime/quality/waivers.json` 的 `{stage['id']}`（输入一变即失效）\n")
    if issues:
        hdr += ("\n| 编号 | 严重度 | 类别 | 证据 | 处置 |\n|---|---|---|---|---|\n"
                + "".join(f"| HIL-{run_id}-{k+1} | {i.get('severity','')} | {i.get('category','')} | "
                          f"{str(i.get('evidence',''))[:80]} | 未修复，按门禁裁决承担 |\n"
                          for k, i in enumerate(issues[:20])))
    with p.open("a", encoding="utf-8") as f:
        f.write(hdr)
    return p


# 阶段 agent PID 登记与暂停兜底

# 暂停请求遇到“驱动 running 标志已清空，但阶段仍显示 running”的叠链残留时，
#   用登记表识别由当前驱动实例创建且仍存活的阶段进程；不会在启动时扫描或收容进程。
STAGE_PIDS = LOG_DIR / "quality" / "stage_pids.json"
# 驱动自己的 pid 档案（`runtime/driver.pid`）。
#
# 阶段 agent 要清进程时必须按 pid 操作，并先读这份档案跳过驱动：驱动本体也是 python.exe，
#   跟阶段自己的后台计算长得一模一样；按进程名 `taskkill /F` 会把驱动一起杀掉，
#   控制台与日志随之中断，而且不给对方写日志的机会，事后很难判断是谁杀的。
#
# 档案两个用途：
#   ① 阶段 agent 的纪律里点名"`runtime/driver.pid` 里那个 pid 永远不许碰"
#      （`AGENTS.md` 与 `skills/_references/stage_discipline.md` 都有明确说明）；
#   ② 下一任驱动启动时能说出**上一任没有正常退出**（而不是只留一句泛泛的"被外部强杀"），
#      并把 pid 打进就绪横幅 —— 下次再出这种事，一眼就知道死的是哪个 pid。
DRIVER_PID = LOG_DIR / "driver.pid"


def _driver_pid_record():
    """读 `runtime/driver.pid`。读不到 / 坏了 / 结构不对都返回 None。

    它只是个**线索**：任何情况下都不许把服务带崩（与 `_restore_stale_instr` 同一条纪律）。
    """
    try:
        d = json.loads(DRIVER_PID.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) and d.get("pid") else None


def _write_driver_pid(port):
    """启动时把自己的 pid / 端口 / 启动时刻写下来。"""
    try:
        atomic_json(DRIVER_PID, {"pid": os.getpid(), "port": int(port),
                                 "python": sys.executable, "cwd": str(ROOT),
                                 "started_at": datetime.now().isoformat(timespec="seconds")})
    except OSError as exc:                                          # noqa: BLE001
        log(f"⚠️ 写不进 runtime/driver.pid（{exc}）—— 阶段 agent 那条"
            f"「别杀这个 pid」就只能靠纪律了")


def _clear_driver_pid():
    """正常退出时撤掉自己那份档案。**只删自己的** —— 别人（例如刚重启的下一任）写的那份不许动。"""
    rec = _driver_pid_record()
    if rec and int(rec.get("pid") or 0) == os.getpid():
        try:
            DRIVER_PID.unlink()
        except OSError:
            pass


@ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)
def _console_ctrl(event):
    """控制台事件处理器：**用来把"人关窗口"和"被强杀"分开**。

    Windows 给控制台进程发的事件里：`2`=关闭窗口、`5`=注销、`6`=关机。
    而 **`taskkill /F` 一个事件都不发** —— 这就是那条分水岭：现场是
    阶段 agent 把驱动当 stray python `taskkill /F` 掉，什么痕迹都没留下，下一任驱动
    只能看到"pid 档案还在、而那个 pid 死了"，于是那句话只能写成含糊的"被杀/崩了/断电"。
    收到事件 ⇒ **是人手动关的**（那是最常见的重启方式）⇒ 如实记一行、并把 pid 档案撤掉
    （当作正常退出）⇒ 下一任启动时不必再报那句吓人的话 —— 而**没收到事件**的那一档
    才真的该被人看见。

    返回 `False` = 交回系统默认处理（我们只留痕，不阻塞退出）。
    这个回调对象必须**挂在模块级**（放局部会被 GC 掉，那样处理器会静默失效）。
    """
    if event in (2, 5, 6):
        try:
            log("🪟 控制台窗口被关闭（或系统注销/关机）—— 这是**手动**停的，不是被强杀。"
                "已撤掉 pid 档案；下次启动不会再报「上一任没有正常退出」。")
            _clear_driver_pid()
        except Exception:                                           # noqa: BLE001 —— 退出路径上绝不许再抛
            pass
    return False


def _pid_alive(pid):
    """这个 pid 现在还活着吗？（用既有的进程快照，不另起 PowerShell；查不到就当活着，别误报。）"""
    try:
        return int(pid) in _snapshot_pids()
    except Exception:                                               # noqa: BLE001
        return True


def _stage_pid_entry(e):
    """登记表里的一条 → `(pid, 记它的那个驱动的 pid 或 None)`；读不出来返回 None。

    兼容两种形态：老版本只存 `int`（那时还没记 driver），新版存 `{"pid":…,"driver":…}`。
    """
    if isinstance(e, int):
        return (e, None)
    if isinstance(e, dict) and isinstance(e.get("pid"), int):
        d = e.get("driver")
        return (e["pid"], d if isinstance(d, int) else None)
    return None


def _live_stage_pids() -> list[int]:
    """Stage agents registered by this driver that are still alive.

    Used only by the pause fallback when ``state["running"]`` is already false
    but a stage row still says ``running`` (an overlapping old chain cleared
    the flag).  Never returns this driver's own pid or another driver's agents.
    """
    try:
        entries = json.loads(STAGE_PIDS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    for raw in entries if isinstance(entries, list) else []:
        entry = _stage_pid_entry(raw)
        if not entry:
            continue
        pid, driver = entry
        if pid == os.getpid() or (driver is not None and driver != os.getpid()):
            continue
        if _pid_alive(pid):
            out.append(pid)
    return out


def _register_stage_pid(pid):
    """登记阶段 agent pid 与创建它的驱动实例，供暂停兜底识别本实例的活跃子进程。

    为什么要记 driver：这份登记表是**跨实例共享**的一个文件。同时活着两个驱动时
      （例如手动 `python lib/web/server.py --port 8902` 再起一个做试验 —— `run.bat`
      有端口探测会挡，手动起挡不住），暂停兜底不能把**另一实例正在用的阶段 agent**
      当成当前实例的子进程。记下 spawn 者后，只会返回由当前驱动实例创建且仍存活的阶段进程。
    只留最近 50 条，防无限增长。
    """
    try:
        STAGE_PIDS.parent.mkdir(parents=True, exist_ok=True)
        try:
            data = json.loads(STAGE_PIDS.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = []
        data = [e for e in data if (_stage_pid_entry(e) or (None,))[0] != pid]
        atomic_json(STAGE_PIDS, (data + [{"pid": int(pid), "driver": os.getpid()}])[-50:])
    except Exception:
        pass


# 待决策项的落盘（重启存活）

PENDING_FILE = LOG_DIR / "quality" / "pending_decision.json"


def _record_pending_error(what, exc):
    """待决策项落盘失败必须留痕。

    原来这里是 `except Exception: pass`：盘满/只读/路径出错时，内存里的黄灯一切正常，
      重启之后却只剩「已停止」—— 用户完全看不出"那份 pending 根本没写下去"。
    与 `log()` 的写失败同一口径：记进 `state["log_write_errors"]`（面板 `/api/state`
      能看到），并打一行日志。
    """
    err = f"{datetime.now().strftime('%H:%M:%S')} {what}：{type(exc).__name__}: {exc}"
    errs = state.setdefault("log_write_errors", [])
    errs.append(err[:200])
    del errs[:-20]                      # 只留最近 20 条
    try:
        log(f"⚠️ {err}")
    except Exception:
        pass


def _set_pending(p):
    """设置/清除待决策项并落盘。不落盘的话，黄灯状态下关掉服务器，用户回来只会看到「已停止」。

    写盘必须走 `atomic_json`（先写临时文件再 `replace`）：直接 `write_text` 写到一半
      被强杀，盘上会留下**半份 JSON** —— 重启时 `_load_pending()` 解析失败，黄灯静默消失。
    失败不再吞掉：见 `_record_pending_error`。
    """
    state["pending"] = p
    try:
        if p:
            atomic_json(PENDING_FILE, p)
        else:
            PENDING_FILE.unlink(missing_ok=True)
    except Exception as exc:
        _record_pending_error("待决策项落盘失败", exc)


# `_build_pending` **总会**算出来的字段。重启时从盘上复活的那份 pending 若缺其中任何一个，
# 说明它是**旧驱动**序列化下来的 —— 缺的字段（截断上限、默认值、推荐的落点…）
# 仍是过时判断，照原样复活等于把旧代码的判断当成现状显示给用户。
# 缺字段的三种典型形态：`retry_cap_max=1800`（实际已是 10800）、`retry_extra_default` 缺失
# （面板算不出"追加 N 分钟后上限 = …"）、`advisories_total` 缺失（面板把 12 条说成全部）。
PENDING_FRESH_KEYS = ("advisories_total", "retry_extra_default", "retry_extra_max")


def _pending_from_an_older_driver(p):
    """这份复活的 pending 缺新字段吗？（缺任一 PENDING_FRESH_KEYS 即判是）"""
    return any(k not in (p or {}) for k in PENDING_FRESH_KEYS)


def _stage_ran_this_round(stage):
    """这一轮该阶段是**真跑了**，还是被**复用**（输入与回执一致）？

    收尾自检（题意契约锚点 / 返修台账）只在**真跑过**时才做。
      `run_stage` 在复用那条路上也返回 "ok"，但状态置的是 `done(skip)` —— 那一轮阶段
      **根本没执行**，盘上的契约/台账是**上一轮留下的**。拿它自检等于让一个没跑过的阶段
      为上一轮的残留负责；而它改不了（重试还是复用，输入没变）⇒ **死循环，出不来**。
      典型形态：回退到 ⑧ write 后走到 ②，analysis 被复用，台账却是上一轮的、答的是旧回执
      → 自检报「receipt 指错了」当场挂起；重试仍复用 → 卡死。

      执行的标志是 `done`：复用是 `done(skip)`；人工认证/披露另有 `attest` 那条路的客观校验把关。
    """
    return state["stages"].get(stage["id"]) == "done"


def _pending_went_stale(p):
    """复活的黄灯所依据的那份**门禁裁决**，现在还成立吗？

    成立条件：阶段仍是门禁、产物还在、且 `_gate_decision` 不是因为「裁决过期」而失效。
    任何一条不满足都返回 False（照旧原样复活）—— 这个函数**只负责认出过期**，
    其余情形一律不动，免得把好黄灯也重算没了。
    """
    sid = (p or {}).get("stage")
    if sid not in STAGE_IDX:
        return False
    stage = STAGES[STAGE_IDX[sid]]
    if not stage.get("gate") or not _artifact_ok(stage):
        return False
    try:
        return _gate_decision(stage).get("reason") == "verdict_stale"
    except Exception:
        return False


def _load_pending():
    """启动时读回待决策项（与 _clock_load 同一套路）。

    必须校验 `stage` 仍然是已知阶段。理由：这个文件是**跨版本存活**的 —— 阶段被增删或
    改名之后（新增 format、调换 audit/robustness 顺序都会发生），旧文件会被原样复活，
    而 `_apply_decision` 第一行就是 `next(s for s in STAGES if s["id"] == sid)` →
    StopIteration → **每个决策动作都 500**，且黄灯清不掉（只能 /api/start 或手删文件）。
    宁可在读入时丢掉它并记一条日志。
    """
    def _mark(p):
        """把黄灯对应的阶段行也标上。

        只恢复 `pending` 的话，面板说「等待决策」、进度里那一行却是 idle ——
        两处自相矛盾，而且阶段行不再高亮，人容易以为面板是上一次的残留。
        """
        sid = (p or {}).get("stage")
        if sid in state["stages"]:
            state["stages"][sid] = "awaiting_user"

    try:
        if _intake_transaction_path().exists():
            _restore_intake_confirmation("上一次读题确认尚未提交。请继续确认，已核验的文件会复用。")
            return
        if PENDING_FILE.exists():
            p = json.loads(PENDING_FILE.read_text(encoding="utf-8"))
            if (p and p.get("kind") == "intake" and not _intake_unconfirmed()
                    and (_intake_confirmed() or {}).get("digest") == _source_digest()):
                _set_pending(None)
                return
            # 驱动重启后恢复 ⑬ 的交接方：pending 是跨进程落盘的，内存态
            # `fix_loop_return` 不是。没有这一步，暂停-重启-再试一次仍会跳过 ⑪/⑫。
            if p and p.get("stage") == "fix" and p.get("fix_handoff"):
                state["fix_loop_return"] = str(p["fix_handoff"])
            if p and p.get("stage") == "fix" and p.get("fix_handoff_appendix"):
                state["fix_handoff_appendix"] = str(p["fix_handoff_appendix"])
            # 复评批跨进程恢复：`fix_required` 用来识别「上一轮清单」，
            # `fix_rounds` 用来延续同一批的 3 轮上限。早期版本写下的 pending 没有这两个字段
            # —— 那就当首轮处理，不报错（与「旧快照整份重算」同一保守方向）。
            if p and isinstance(p.get("fix_required"), list):
                state["fix_required"] = [str(x) for x in p["fix_required"] if str(x).strip()]
            if p and p.get("fix_required_owner"):
                state["fix_required_owner"] = str(p["fix_required_owner"])
            if p:
                state["fix_required_issues"] = (p.get("fix_required_issues") or [])
            if p and isinstance(p.get("fix_rounds"), dict):
                state["fix_rounds"] = {
                    str(k): int(v) for k, v in p["fix_rounds"].items()
                    if isinstance(v, (int, float))}
            if p and p.get("kind") == "overtime" and p.get("stage") in STAGE_IDX:
                # 超时黄灯的语义是「**进程还在跑**，只是超了限时，等你决定延长还是取消」。
                #   进程一死这个语义就不成立了 —— 原样复活会给出两个**报成功却什么都不做**的
                #   按钮（extend 只写 retry_cap 不起链；retry 只设 force_retry/resume_action，
                #   而消费它们的那条链已经不存在），面板还会把不存在的任务画成「运行中」。
                #   降级成失败类：保留「要不要重来」的决定权，但不再假装任务还活着。
                # 去掉 overtime 专有字段：`limit_kind` / `estimate` / `retry_cap_default`
                # 在失败黄灯里没有意义，而前端**不看 kind** 就渲染「缩比预估」——
                # 会对着一个已经死掉的任务报预估（残留字段就是这三个）。
                p = {k: v for k, v in p.items()
                     if k not in ("limit_kind", "estimate", "retry_cap_default")}
                p = dict(p, kind="failure", status="interrupted",
                         # 降级后要和普通失败黄灯一样能选：overtime 的 actions 只有
                         # ["retry","extend"](+attest)，永远不含 disclose —— 必须直接补上，
                         # 否则重启后拿不到「接受并披露」这个最省的出口。
                         # 中断的产物能不能披露本来就是人判断的事，直接给。
                         actions=["retry", "rollback", "disclose"],
                         reason=("【进程已不在】" + str(p.get("reason") or "")
                                 + " —— 服务在超时等待期间退出/重启，超时状态无法继续；"
                                   "原任务是死是活请自行核实产物后再决定。"))
                _set_pending(p)
                state["halt_gate"] = True
                _mark(p)
                log("⚠️ 发现遗留的超时黄灯：进程已不在，已降级为失败类黄灯（不再提供「延长」）。")
            elif p and p.get("stage") in STAGE_IDX and p.get("kind") == "paused":
                # 用户主动暂停的灯不是「门禁裁决过期」：输入/图在这之后变了，也不该把
                #   「回到目标阶段 / 接受并披露」两个出口收掉。旧的 stale 分支会把 actions
                #   压成 ['retry']，面板上就只剩重跑；用户实际想先看盘面再决定回退还是披露。
                #   这里保留暂停语义，并按当前盘面重算动作集（不重算 issues/verdict）。
                p = dict(p, status="paused",
                         actions=_action_set(p["stage"], "paused", "paused", True,
                                             p.get("attest_default")))
                p["reason"] = ("你按了暂停：输入/图在这之后有变化；仍可重跑本阶段、"
                               "回退到目标阶段或接受披露，请按当前盘面核实后再选。")
                _set_pending(p)
                state["halt_gate"] = True
                _mark(p)
                log("ℹ️ 复活的黄灯是用户暂停：保留重跑/回退/披露/认证四个出口"
                    "（不因输入变化压成只重跑）")
            elif p and p.get("stage") in STAGE_IDX and _pending_went_stale(p):
                # 复活的黄灯里存着**旧的裁决结论**（issues/target/actions 都是上次算的）。
                #   若这期间判据或驱动代码变过，那份裁决已经作废 —— 按旧结论渲染会给出
                #   一个**做不成事的按钮**：推荐回退上游，而回退时交出去的回执其实是
                #   「裁决过期」，上游拿着一句"去补 .verdict.json"白忙一场。
                #   所以按当前盘面重算一份。
                st = STAGES[STAGE_IDX[p["stage"]]]
                #   文案必须跟实现一致：`_build_pending` 会**看被审正文动没动**来决定给不给
                #   回退那条路（见那里的 stale_findings_ok）。这里不许写成"不管三七二十一就重跑"：
                #   那样面板会一边写着"只提供重跑"、一边把 rollback 按钮摆在下面，自相矛盾。
                _sd = (_gate_decision(st).get("stale_digest") or {})
                if _sd.get("artifacts_changed"):
                    _why = ("门禁裁决**过期**：被审的报告在这份裁决之后被改过 —— findings 指向的文字"
                            "已经不在现在这份里，只能**重跑本门禁**。下面列的是上一轮查出的，仅供参考。")
                    _note = "被审报告变过 → 只能重跑本门禁"
                else:
                    _why = ("门禁裁决**过期**：只有做法要求/判据变了，**被审的报告一个字没动** —— "
                            "它上一轮查出的条目仍指着现在这份报告里真实存在的文字，"
                            "可以当普通回执**退给上游**，也可以**重跑本门禁**拿一份按新要求写的裁决。")
                    _note = "被审报告没动 → 回退与重跑都可选"
                p = _build_pending(st, p.get("kind") or "failure", "stale", _why)
                _set_pending(p)
                state["halt_gate"] = True
                _mark(p)
                log(f"⚠️ 复活的黄灯所依据的裁决已过期（判据/输入变过）→ 已按当前盘面重算：{_note}")
            elif p and p.get("stage") in STAGE_IDX and _pending_from_an_older_driver(p):
                # 缺少新字段的 pending 不能照原样复活，否则会把过时判断当成现状显示给用户
                #   （`retry_cap_max=1800` 而实际已是 10800、缺 `retry_extra_default`
                #   导致面板算不出追加后的上限、缺 `advisories_total` 导致面板把
                #   "带下来的 12 条"说成全部）。
                #   按当前盘面重算一份 —— 黄灯本身留着，只是字段换成本版的。
                st = STAGES[STAGE_IDX[p["stage"]]]
                p = _build_pending(st, p.get("kind") or "failure", p.get("status") or "blocked",
                                   p.get("reason") or "见回执")
                _set_pending(p)
                state["halt_gate"] = True
                _mark(p)
                log("⚠️ 复活的黄灯缺新字段 → 已按当前盘面重算，"
                    "避免用旧口径的值渲染面板。")
            elif p and p.get("stage") in STAGE_IDX:
                # `actions` 必须**按当前驱动现算**。
                #   面板上的按钮**只由这份快照决定**：驱动新增一个动作之后（例如
                #   「只重做图（不重算）」），旧快照的 actions 里没有它 —— 重启后那个新按钮
                #   **根本不会出现**，看起来像功能没生效。收窄时更糟：旧快照给出一个
                #   后端已不认的动作，点下去只会拿到 400。
                #   上面三条分支各管一种"旧"（超时语义已失效 / 裁决过期 / 缺新字段），
                #   这一条管第四种：**字段齐全、语义没过期，但动作集变了** —— 前三条都放它过。
                #
                #   只换 `actions`，**不整体重建**：`_build_pending` 在不带 `handback`
                #   参数时会算出另一套 recommended（丢掉 agent 主动交回给出的那个建议）。
                #   `actions` 是"这个黄灯现在允许你怎么处置"，与推荐谁是两件事。
                _st = STAGES[STAGE_IDX[p["stage"]]]
                # 只算动作集，**不调 `_build_pending`** —— 那个会连 recommended 一起重算
                # （丢掉 agent 主动交回给的建议），而且它一旦抛错，外层 except 会把整个
                # 黄灯吞掉。`stale*` 传 False：真的过期会在上面那条分支就重算了，走到这儿
                # 的都是没过期的好黄灯。
                _fresh = _action_set(_st["id"], p.get("kind") or "failure",
                                     p.get("status") or "blocked", _artifact_ok(_st),
                                     p.get("attest_default"))
                if p.get("hold_for_user") and "disclose" in _fresh:
                    _fresh.remove("disclose")
                if sorted(_fresh) != sorted(p.get("actions") or []):
                    log(f"⚠️ 复活的黄灯里 actions={sorted(p.get('actions') or [])} 与当前驱动现算的 "
                        f"{sorted(_fresh)} 不一致 → 已按当前盘面重算动作集，免得面板少给/多给按钮。")
                    p = dict(p, actions=_fresh)
                _set_pending(p)
                state["halt_gate"] = True
                _mark(p)
            elif p:
                log(f"⚠️ 忽略过期的待决策项（stage={p.get('stage')!r} 已不是已知阶段）—— "
                    f"多半是阶段增删/改名前的残留；黄灯未恢复，链可从当前进度继续。")
    except Exception as exc:
        log(f"⚠️ 待决策项读取失败，已忽略：{exc}")


# 按阶段挂 MCP：文件存在才传 --mcp-config，不存在就完全保持旧行为。
# literature 用文献 MCP（PubMed/Crossref/arXiv 等）；demo 用浏览器 MCP（Playwright 等）。
STAGE_MCP = {
    "literature": ROOT / "config" / "mcp" / "literature.json",
    "demo": ROOT / "config" / "mcp" / "browser.json",
}

# 可选：给某个阶段的**最终回复**套 JSON Schema（--json-schema）。
# 默认空：阶段产物是文件（报告/verdict.json），硬套 schema 会逼 stage 双写或改报告格式。
# 只有确实需要「最终回复就是机器可读 JSON」时才在这里加一条，例如：
#   STAGE_JSON_SCHEMA = {"audit": ROOT / "config" / "schemas" / "audit.json"}
STAGE_JSON_SCHEMA = {}


# ── 内核账本：成本 / 会话 / 上下文（成本清单 P0-1、P1-15 的落点）──
#
# 为什么要单独一份 jsonl：ZCode 不报美元（全仓库 0 处 costUsd），只能 token × 单价。
# 统一记入：
#   {ts, run_id, sid, kernel, model, tokens, context_window, context_used, cost_usd, session_id}
# 单价读 config/model_profile.json 的 prices（单位：美元 / 百万 token）；没配就算不出，
# cost_usd 写 null 而不写 0 —— 0 会被读成「免费」，null 才是「没这个数」。
COST_LOG = LOG_DIR / "cost.jsonl"
SESSION_MAP = LOG_DIR / "sessions.json"


def _price_table():
    try:
        prof = kernel_mod.zcode.load_model_profile(ROOT)
    except Exception:
        prof = {}
    prices = (prof or {}).get("prices") or {}

    def num(key):
        val = prices.get(key)
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            return 0.0
        return float(val) if math.isfinite(val) and val > 0 else 0.0

    return {"in": num("inputPerMTok"), "out": num("outputPerMTok"),
            "cache_r": num("cacheReadPerMTok"), "cache_w": num("cacheWritePerMTok")}


def _cost_from_usage(usage, prices):
    """按 usage 算美元。一个 token 字段都拿不到就返回 None（不要假装 0）。"""
    if not isinstance(usage, dict):
        return None

    def pick(*keys):
        for k in keys:
            v = _accounting_number(usage.get(k))
            if v is not None:
                return v
        return 0.0

    inp = pick("input_tokens", "inputTokens", "prompt_tokens")
    out = pick("output_tokens", "outputTokens", "completion_tokens")
    cr = pick("cache_read_input_tokens", "cacheReadTokens", "cache_read_tokens")
    cw = pick("cache_creation_input_tokens", "cacheWriteTokens", "cache_creation_tokens")
    if not any((inp, out, cr, cw)):
        return None
    amount = (inp * prices["in"] + out * prices["out"]
              + cr * prices["cache_r"] + cw * prices["cache_w"]) / 1000000.0
    return round(amount, 8) if math.isfinite(amount) and amount >= 0 else None


def _accounting_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or value < 0:
        return None
    return float(value)


def _accounting_token(value):
    number = _accounting_number(value)
    return int(number) if number is not None else None


def _usage_token_count(usage, *keys):
    if not isinstance(usage, dict):
        return None
    for key in keys:
        value = _accounting_token(usage.get(key))
        if value is not None:
            return value
    return None


SUBAGENT_LOG = LOG_DIR / "subagents.jsonl"


def _record_subagent(sid, data, sh):
    """把一条子 agent 事件落盘（runtime/subagents.jsonl）。

    为什么单独一份：主 agent 的「派活 -> 回报 -> 再派」是多 agent 编排的主循环，
    而 ZCode 的子 agent 事件在线上没有独立 type（全落 catch-all 的 session.updated，
    见 kernel/zcode.py 的 _as_subagent）。驱动这里统一成一条结构化记录，
    编排器只读这份日志，不必理解内核原始事件。

    与 _record_kernel_accounting 同一条纪律：旁路，写失败只留日志，不影响阶段结论。
    """
    try:
        row = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "sid": sid,
            "agent_id": (data or {}).get("agent_id", ""),
            "agent_type": (data or {}).get("agent_type", ""),
            "description": (data or {}).get("description", ""),
            "status": (data or {}).get("status", ""),
        }
        SUBAGENT_LOG.parent.mkdir(parents=True, exist_ok=True)
        with SUBAGENT_LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + chr(10))
    except Exception as exc:
        log("子agent 台账写入失败（" + type(exc).__name__ + "）：" + str(exc)[:120])


def _active_model_name():
    """读取当前生效的 ZCode 模型名（供日志与 cost.jsonl 记账使用）。"""
    try:
        prof = kernel_mod.zcode.load_model_profile(ROOT) or {}
        model_id = str(prof.get("modelId") or "").strip()
        if model_id and not kernel_mod.zcode._is_example_value(model_id):
            return model_id
    except Exception:
        pass
    if MODEL:
        return MODEL
    try:
        return str(kernel_mod.ZCodeKernel.configuration_status(ROOT).get("model") or "")
    except Exception:
        return ""


def _record_kernel_accounting(sh, sid, kern):
    """把这次调用的用量写进 cost.jsonl，并把 session_id 记进 sessions.json。

    一个 try 包住全部：账本是**旁路**，写失败绝不能影响阶段结论（产物已经在盘上了）。
    但也不能静默 —— 打一行日志，否则「成本表怎么一直是空的」查不出来。
    """
    try:
        usage = sh.get("last_usage")
        cost = None
        cost_source = "unreported"
        prices = _price_table()
        # 单价全 0 = 没配价格。这时算出来必然是 0.0，而 0 会被读成「免费」，
        #   所以判据是「配没配价」而不是「算不算得出」：没配就写 null。
        if any(prices.values()):
            cost = _cost_from_usage(usage, prices)
            if cost is not None:
                cost_source = "price_table"
        row = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "run_id": sh.get("workflow_run_id") or "",
            "sid": sid,
            "kernel": getattr(kern, "name", "?"),
            "model": sh.get("model") or _active_model_name() or MODEL or "",
            "tokens": sh.get("total_tokens"),
            "context_window": sh.get("context_window"),
            "context_used": sh.get("context_used"),
            "cost_usd": cost,
            "cost_source": cost_source,
            "usage": usage,
            "session_id": sh.get("session_id") or "",
            "rc": sh.get("rc"),
            "tail_chars": len(sh.get("tail") or ""),
        }
        COST_LOG.parent.mkdir(parents=True, exist_ok=True)
        with COST_LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + chr(10))
        input_tokens = _usage_token_count(usage, "input_tokens", "inputTokens", "prompt_tokens")
        output_tokens = _usage_token_count(usage, "output_tokens", "outputTokens", "completion_tokens")
        cache_read_tokens = _usage_token_count(
            usage, "cache_read_input_tokens", "cacheReadInputTokens", "cacheReadTokens", "cache_read_tokens")
        cache_write_tokens = _usage_token_count(
            usage, "cache_creation_input_tokens", "cacheCreationInputTokens", "cacheWriteTokens",
            "cache_creation_tokens")
        total_tokens = _accounting_token(row["tokens"])
        detailed_tokens = [value for value in
                           (input_tokens, output_tokens, cache_read_tokens, cache_write_tokens)
                           if value is not None]
        if total_tokens is None and detailed_tokens:
            total_tokens = sum(detailed_tokens)
        token_reported = total_tokens is not None or bool(detailed_tokens)
        if not row["run_id"] or row["run_id"] == state.get("run_id"):
            summary = state.setdefault("cost_by_stage", {}).setdefault(sid, {
                "calls": 0,
                "cost_reported_calls": 0,
                "tokens_reported_calls": 0,
                "priced_cost_calls": 0,
                "cost_usd_total": 0.0,
                "total_tokens": 0,
                "input_tokens": 0,
                "output_tokens": 0,
            })
            summary["calls"] += 1
            if cost is not None:
                summary["cost_reported_calls"] += 1
                summary["cost_usd_total"] = round(summary["cost_usd_total"] + cost, 8)
                summary["priced_cost_calls"] += 1
            if token_reported:
                summary["tokens_reported_calls"] += 1
            summary["total_tokens"] += total_tokens or 0
            summary["input_tokens"] += input_tokens or 0
            summary["output_tokens"] += output_tokens or 0
        if row["session_id"]:
            # 续会话（--resume）的唯一依据：内核给的 session id 必须落盘，
            #   否则进程一退就丢，返修只能从头跑（成本清单 P1-15）。
            data = {}
            if SESSION_MAP.is_file():
                try:
                    data = json.loads(SESSION_MAP.read_text(encoding="utf-8")) or {}
                except Exception:
                    data = {}
            data[sid] = row["session_id"]
            tmp = SESSION_MAP.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, SESSION_MAP)
    except Exception as exc:
        log("⚠️ 内核账本写入失败（" + type(exc).__name__ + "）：" + str(exc)[:160]
            + " —— 不影响本阶段结论，但成本/续会话会缺这一条")


def _resume_session_for(sid):
    """返修时能不能续会话。FMA_RESUME=1 才启用（默认关：会话历史可能与新产物不一致）。"""
    if os.environ.get("FMA_RESUME") != "1":
        return ""
    try:
        data = json.loads(SESSION_MAP.read_text(encoding="utf-8")) or {}
    except Exception:
        return ""
    return str(data.get(sid) or "")


async def _call(prompt, sid, cap=None):
    # 阶段执行固定使用 ZCode。找不到 CLI 时明确失败，不切换到其他执行器。
    kern = kernel_mod.get_kernel()
    if kern.find_executable() is None:
        log("⚠️ 未找到 " + kern.display + " 可执行文件（未安装 / 正在更新），本次调用放弃。")
        return (-1, kern.name + " not found", False)
    resume_session_id = _resume_session_for(sid)
    active_model = MODEL
    zmod = getattr(kernel_mod, "zcode", None)
    if not active_model and zmod is not None:
        try:
            prof = zmod.load_model_profile(ROOT) or {}
            cand = str(prof.get("modelId") or "").strip()
            if cand and not zmod._is_example_value(cand):
                active_model = cand
        except Exception:
            pass
    spec = kernel_mod.base.CallSpec(
        prompt=prompt, sid=sid, cwd=ROOT, root=ROOT,
        model=active_model, effort=STAGE_EFFORT,
        agents_file=ROOT / "config" / "agents.json",
        mcp_file=STAGE_MCP.get(sid),
        schema_file=STAGE_JSON_SCHEMA.get(sid),
        mode=ZCODE_MODE,
        stream_detail=(os.environ.get("FMA_STREAM_DETAIL") == "1"),
        disable_skills=(os.environ.get("FMA_DISABLE_SKILLS", "1") != "0"),
        session_id=resume_session_id,
    )
    try:
        kern.prepare(spec)
    except Exception as exc:
        # 配置物化失败 = 内核拿不到模型/密钥；硬跑只会 401 或偷偷走用户全局配置（更坏）。
        log("⚠️ 内核配置物化失败（" + type(exc).__name__ + "）：" + str(exc)[:200] + " → 本次调用放弃")
        return (-1, "kernel prepare failed", False)
    cmd = kern.build_argv(spec)
    # 内核要的环境变量（隔离 HOME / ZCode 的两个 provider-config 路径 / 进程内开关）。
    #   ⚠️ 这一段**必须**真的进到子进程环境里：漏了它，ZCode 内核的隔离与
    #   ZCODE_BUILTIN_PROVIDER_CONFIG_FILE 全不生效，真机表现是
    #   「无法定位 CLI ZCode Built-in Provider Config」→ exit 1，而日志里看不出是漏传。
    #   走 sh 而不是加参数：既有测试桩都是 (cmd, sh) 两参数（见 _kernel_worker 注释）。
    try:
        kernel_env = kern.env_overrides(spec) or {}
    except Exception as exc:
        log("⚠️ 内核 env 计算失败（" + type(exc).__name__ + "）：" + str(exc)[:160] + " → 本次调用放弃")
        return (-1, "kernel env failed", False)
    # yolo 不等于「无条件执行」（alwaysAsk 与 Hook 仍能拦），面板日志必须显示实际模式。
    log("  ⚙ [" + sid + "] 内核=" + kern.name
        + " 模式=" + ZCODE_MODE
        + ("" if not spec.model else " 模型=" + spec.model))
    sh = {"pid": None, "rc": None, "tail": "", "done": False,
          "stalled": False, "sid": sid, "last_out": time.time(), "lines": [],
          "workflow_run_id": state.get("run_id") or "", "source_digest": _source_digest(),
          # 主 agent 的回合结束时间 / 是否收到最终 result / 是否由看门狗按“已交卷”收尾
          "turn_end_at": 0.0, "result_seen": False, "early_exit": False,
          "session_id": resume_session_id, "turn_failed": False,
          # ZCode 会自行等后台任务结束，不可用「回合结束 + 报告落盘」提前结束进程树，
          #   否则会中断它正在等待的
          #   子 agent，等于把后台复核结果直接作废（正是历史 80 分钟空转要解决的问题）。
          "waits_bg": bool(getattr(kern, "waits_for_background", False)),
          "model": active_model,
          "kernel": kern, "kernel_spec": spec, "kernel_env": kernel_env}
    task = asyncio.create_task(asyncio.to_thread(_kernel_worker, cmd, sh))
    pid = None
    def drain():
        # worker 线程只往 lines 里攒；这里在事件循环线程里真正 log/emit（线程安全）
        if sh["lines"]:
            for s in sh["lines"]:
                log(s)
            sh["lines"].clear()
    try:
        # 等 worker 把子进程 pid 写出（进程刚拉起）
        for _ in range(200):
            if sh["pid"] is not None:
                pid = sh["pid"]; break
            await asyncio.sleep(0.05)
        idle_since, last_cpu, t0 = time.time(), None, time.time()
        # 循环条件**不能**写成 `and pid is not None`：Popen 若慢于那 10 秒（首次启动时
        #   安全软件扫描 ZCode 启动器时），`pid` 永远是 None → 整个看门狗**一次都不进**
        #   → `state["stopping"]` 永远不会被读到、`/api/stop` 对这次调用完全无效、阶段永久
        #   停在 running、`state["running"]` 恒 True —— 与下面那段注释描述的故障同源。
        #   改成一进循环就重读 pid（worker 写进 sh 之后立刻可见），没拿到就只跳过"需要 pid 的"
        #   动作（强杀/CPU/连接探测），**但 stopping 检查与 drain 照常做**。
        while not sh["done"]:
            await asyncio.sleep(STALL_SAMPLE)
            drain()
            if pid is None:
                pid = sh["pid"]
            if sh["done"]:
                break
            if state["stopping"]:
                if pid is not None:
                    _kill_tree(pid)
                sh["stalled"] = True
                log(f"{sid} 被用户停止，已强杀进程树"); break
            # 用户在超时黄灯上选了「取消并重试」→ 这时才杀（这是唯一在超时后杀进程的路径）
            if state.get("force_retry") == sid:
                state["force_retry"] = None
                if pid is not None:
                    _kill_tree(pid)
                sh["stalled"] = True
                log(f"  🔁 [{sid}] 用户选择「取消并重试」→ 已强杀进程树")
                break
            now = time.time()
            if pid is None:
                # 还没拿到 pid（Popen 慢）：做不了强杀/CPU/连接探测，也**不该**按超时判它
                # —— 但也不能无限等下去（那正是"看门狗永不生效"）。给 5 分钟宽限。
                if now - t0 > 300:
                    sh["stalled"] = True
                    log(f"  🔴 [{sid}] 300 秒仍未拿到子进程 pid（Popen 未返回）→ 放弃等待")
                    break
                continue
            # 主 agent 已交卷（回合结束事件）+ 本阶段报告已落盘 + 回合结束后再无输出：
            # 后台 Workflow 还挂着也不等了 —— 结束进程树，按**正常完成**收尾。
            # 不设这条的话，CPU 会被后台任务一直顶着，假死判据永远不响，只能等 3 小时硬上限。
            if _result_exit_ready(sid, t0, sh, now):
                _kill_tree(pid)
                sh["early_exit"] = True
                sh["rc"] = 0          # 即使读循环没在 WAIT_AFTER_KILL 内收尾，也按完成交回
                log(f"  ✅ [{sid}] 主 agent 已交卷且报告已落盘，后台任务仍持有进程 → "
                    f"结束进程树，按正常完成收尾")
                break
            out_recent = (now - sh["last_out"]) < 8
            cpu = _tree_cpu_seconds(pid)          # 整棵进程树（含计算子进程）的 CPU，长计算不误判
            cpu_up = (cpu is not None and last_cpu is not None and cpu - last_cpu > 0.4)
            if cpu is not None:
                last_cpu = cpu
            has_conn = pid in _refresh_tcp()
            if out_recent or cpu_up:
                idle_since = now                      # 有真实进展(输出/CPU)才重置计时
            # 上限与静默容忍都从 state 现读（用户可临时延长；见 _effective_limits）
            cap_s, limit = _effective_limits(sid, cap, has_conn)
            over_stall = (now - idle_since) > limit
            over_cap = (now - t0) > cap_s
            if not (over_stall or over_cap):
                # 已回到限内（用户延长了 / 输出与 CPU 恢复）→ 自动解除黄灯回绿
                p = state.get("pending")
                if p and p.get("kind") == "overtime" and p.get("stage") == sid:
                    _set_pending(None)
                    state["stages"][sid] = "running"
                    log(f"  🟢 [{sid}] 已回到限内 → 黄灯解除，继续运行")
                    emit("state", state2dict())
                # 重新武装黄灯 —— 放在 pending 判断**外面**。
                #   复位若写在 `if p and p.get("kind")=="overtime"` 里面就不成立：
                #   `/api/decision(action=extend)` 自己就 `_set_pending(None)` 了，
                #   于是下一轮采样时 p 恒为 None → 复位**永不执行** → 这个阶段从此
                #   不再亮超时黄灯（code 延长 10 分钟后就再没亮过，
                #   人以为只是没到点，实际它已经跑了 58 分钟）。
                sh.pop("overtime_at", None)
                continue
            if OVERTIME_KILL:
                _kill_tree(pid); sh["stalled"] = True
                log(f"  🔴 [{sid}] {'假死检测' if over_stall else '单次调用硬上限'}超限 → 已强杀，交由重试")
                break
            # —— 转黄灯：**不杀进程**，任务继续跑，等用户决定 ——
            # 去重键必须是「**在这个限值下**报过没有」，不能是"报过没有"这一个布尔。
            #   布尔的话：用户延长限时 → 到点后**再也不会**亮（即上面那个
            #   跑了 58 分钟没人管的另一半）。限值一变就重新武装，才是「延长十分钟
            #   → 十分钟后再问你一次」那个设计意图。
            #   仍然每 STALL_SAMPLE=5s 一轮，但不加锁的话同一限值下会 5 秒刷一次面板。
            # 键里**不能带 `limit`**：`limit` 由 `has_conn` 决定
            #   （有连接时 1200、闲着 300），而 `has_conn` 是每 5 秒现查一次 OS 连接表 ——
            #   于是同一盏灯在两次采样之间键就变，**反复重发**。日志里的形态（`runtime/web_run.log`）：
            #   同一阶段、同一上限 60/70 分钟的两条记录相隔只有 10 秒，一串一串地来。
            #   `kind` 也一并改成**不依赖连接**的判据（否则 idle 落在 300~1200 秒之间时
            #   kind 会在 stall/cap 间翻转，照样重发）：超了墙钟上限就是 cap，否则是 stall。
            overtime_key = (int(cap_s), "cap" if over_cap else "stall")
            if sh.get("overtime_at") != overtime_key:
                st = next(s for s in STAGES if s["id"] == sid)
                # 两种超限可能同时成立，以**墙钟上限**为准（与上面那个键同一判据，别两处不一样）
                _is_cap = bool(over_cap)
                # 「最后输出」是这次 80 分钟空转能一眼看出来的关键：CPU 有增量（后台
                # Workflow 还在调 API）但主 agent 早已交卷，只报「已运行 N 分钟」会骗人。
                desc = (f"已运行 {int((now - t0) / 60)} 分钟（上限 {int(cap_s / 60)} 分钟）；"
                        f"最后输出在 {int(now - sh.get('last_out', t0)) // 60} 分钟前" if _is_cap
                        else f"{int(now - idle_since)} 秒无输出/无 CPU（容忍 {int(limit)} 秒）")
                p = _build_pending(st, "overtime", "overtime",
                                   f"超时，但**任务仍在运行**：{desc}。不杀进程，等你决定。",
                                   decision={}, tail=sh.get("tail", ""),
                                   limit_kind="cap" if _is_cap else "stall", capped=bool(cap))
                p["limit_kind"] = "cap" if _is_cap else "stall"
                p["cap_forced"] = bool(cap)          # 协议级修复的短上限：延长对它无效（见 _action_set）
                _set_pending(p)
                state["stages"][sid] = "awaiting_user"
                sh["overtime_at"] = overtime_key
                log(f"  ⏱ [{sid}] {desc} → 转黄灯等待决策（**任务继续运行**）")
                emit("pending", state2dict())
                # 一键托管：超时这一档**当场**落实（不能等整链停下 —— 那就不叫延长了）。
                #   `_apply_decision` 对 overtime 是明确放行的（链还在跑正是它的场景），
                #   而 extend 只写 retry_cap、不启新链（resumed=False）。
                if state.get("autopilot"):
                    await _autopilot_fire()
    except Exception as e:
        # 看门狗自己出错时**必须补杀**：只记日志就往下走的话，子进程变成孤儿，
        #   而 run_stage 立刻判 failed 并允许重试 → 同工作区两个 agent 并写产物。
        log(f"[{sid}] watchdog 异常: {e} → 已补杀进程树以免孤儿")
        try:
            if pid is not None:
                _kill_tree(pid)
            sh["stalled"] = True
        except Exception:
            pass
    # 必须有上限：worker 线程阻塞在 `for raw in TextIOWrapper(p.stdout…)` 上，只要还有进程
    # 持有那个管道的写端（taskkill 被吞掉/失败的脱离孙进程），读循环就永不 EOF →
    # run_stage 永不返回 → 该阶段永远显示 running、state["running"] 恒 True、/api/stop 失效。
    #
    # 这里**不能**用 `asyncio.wait_for(task, ...)`：`task` 是 `asyncio.to_thread(...)` 包出来的，
    #   线程已经在跑，executor future **不可取消** —— wait_for 超时后会继续等这个 future，
    #   那个"60 秒上限"是假的（WAIT_AFTER_KILL=2 时仍然等满子进程的 30 秒）。
    #   改成轮询 `sh["done"]`（worker 收尾时置位）—— 它是真正的"读循环结束了"信号，
    #   而且不依赖取消能力。超时后**不等** task，直接带着当前 sh 返回，让链按 stalled 走重试。
    deadline = time.time() + WAIT_AFTER_KILL
    while not sh["done"] and time.time() < deadline:
        try:
            drain()
        except Exception:
            pass
        await asyncio.sleep(0.25)
    if not sh["done"]:
        if sh.get("early_exit"):
            # 已按“主 agent 交卷 + 报告落盘”收尾，只是某个脱离进程还握着管道写端。
            # 这不是阶段失败：rc 已经是 0，不能再把 stalled 交回去，否则 run_stage
            # 会把刚写好的裁决当失败回滚。
            log(f"[{sid}] 已按交卷收尾，但子进程读循环未在 {WAIT_AFTER_KILL}s 内结束 "
                f"→ 仍按正常完成交回")
        else:
            log(f"[{sid}] 强杀后子进程读循环仍未结束（{WAIT_AFTER_KILL}s 超时）→ 放弃等待，按失败重试")
            sh["stalled"] = True
    try:
        drain()
    except Exception:
        pass
    stalled = bool(sh["stalled"]) and not sh.get("early_exit")
    _record_kernel_accounting(sh, sid, kern)
    return (sh["rc"] if sh["rc"] is not None else -1), sh["tail"], stalled

# 计时：跨重跑/跨重启累计

# 规则：阶段 elapsed = 该阶段历次运行片段的累计；总耗时 = elapsed_base + 本次 run_all 的墙钟。
# run_all 完整收口(run_completed)后，下一次 start 才整体归零（换题/重跑起点）；中途 stop/关机/挂起一律续跑累计。
CLOCK_FILE = LOG_DIR / ".runclock.json"

def _clock_persist():
    try:
        data = {
            "base": float(state.get("elapsed_base", 0.0) or 0.0),
            "done": bool(state.get("run_completed", False)),
            "stage": {s: float(state["stage_t"][s]["elapsed"] or 0.0) for s in state["stage_t"]},
        }
        CLOCK_FILE.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass

def _clock_load():
    """服务器启动时读回上次计时：未收口(关机/中断) → 续跑累计；已收口 → 数值仍显示，待下次 start 归零。"""
    try:
        if not CLOCK_FILE.exists():
            return
        data = json.loads(CLOCK_FILE.read_text(encoding="utf-8"))
        state["elapsed_base"] = float(data.get("base", 0.0) or 0.0)
        state["run_completed"] = bool(data.get("done", False))
        for s, e in (data.get("stage") or {}).items():
            if s in state["stage_t"]:
                state["stage_t"][s]["elapsed"] = float(e or 0.0)
    except Exception:
        pass

def _finalize_stage(sid):
    """结算某阶段"进行中片段"的耗时（累加进 elapsed 并清 start），防止 stop/杀进程时丢计时。"""
    st = state["stage_t"][sid]
    if st["start"]:
        st["elapsed"] = round(float(st["elapsed"]) + (time.time() - st["start"]), 1)
        st["start"] = None

def _code_check_versions():
    versions = {"code_fingerprint": impl_contract.code_fingerprint(ROOT)}
    for key, rel in (("contract_sha256", impl_contract.CONTRACT_REL),
                     ("evidence_sha256", impl_contract.EVIDENCE_REL)):
        path = ROOT / rel
        versions[key] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    return versions


def _code_completion_floor(stage, *, record=True):
    """执行与④命令行相同的契约检查，并在现有质量日志留版本回执。"""
    if not impl_contract.enabled(ROOT):
        return None
    versions = {}
    try:
        versions = _code_check_versions()
        problems = impl_contract.validate(ROOT, "code")
        status = "FAIL" if problems else "PASS"
        if not versions["code_fingerprint"]:
            status = "UNVERIFIED"
            problems.append("无法读取当前 code/ 指纹")
        elif _code_check_versions() != versions:
            status = "UNVERIFIED"
            problems.append("实现保真检查期间代码、契约或证据已改变，需按当前版本重新核验")
    except (OSError, TypeError, ValueError) as exc:
        status, problems = "UNVERIFIED", [f"实现保真检查无法完成：{exc}"]
    if record:
        _record_quality(stage, status, "implementation_code_check",
                        checker="implementation_contract", versions=versions, issues=problems)
    if status == "PASS":
        return None
    return {"status": status, "reason": "implementation_code_check_failed",
            "hold_for_user": True,
            "issues": [{"id": "implementation_code_check", "severity": "hard",
                        "category": "implementation", "target": "code",
                        "evidence": "\n".join(problems),
                        "fix": "修复点名的④契约、锚点或自检证据后复验；先复用已保存的数值结果。",
                        "recheck": "python lib/web/check_implementation_contract.py --stage code"}]}


def _record_demo_probe(stage, frozen_evidence):
    from lib.delivery.browser_probe import record

    try:
        result = record(ROOT, require_spec=True, frozen_evidence=frozen_evidence)
    except (OSError, ValueError) as exc:
        result = {"status": "UNVERIFIED", "reason": "browser_receipt_write_failed",
                  "detail": str(exc), "required": True}
    _record_quality(stage, result["status"], "demo_browser_probe", probe=result)
    log(f"⑯ 浏览器探针 {result['status']}：{result['reason']}")
    return result


async def run_stage(stage, round_hint="", repair_only=False, fix_handoff=False):
    sid = stage["id"]; state["cur"] = sid
    state["stages"][sid] = "running"
    emit("state", state2dict())
    art_digest, ins_digest = _input_split(stage)
    inputs = art_digest + ":" + ins_digest
    source_inputs = _source_digest()
    store = _receipt_store()
    out_digest = _output_digest(stage)
    # 返修跑：先把**改前**那一版报告留一份快照，跑完 diff 成一页（`_write_revision_diff`）。
    #   判据是 `round_hint` 非空 —— `run_all` 只在带着回执/人工要求重跑时才传它，新跑与复用
    #   都不会有，于是不留快照（"改前改后"在那两种情形下不成立）。
    #   要防的坏法是**修 A 坏 B**：回执里写着"可放行部分／保留，勿重写"，可那是散文 ——
    #   下一轮评审得重读整份报告才可能发现越界改动，极容易漏（出过这种情况：已独立验证正确的
    #   一个数值在返修里被改错）。落成一页 diff，门禁与人都能直接看到清单外的改动在哪。
    _rev_before = None
    if round_hint:
        _rep = REPORTS / stage["report"]
        if _rep.is_file():
            _rev_before = LOG_DIR / "quality" / f"_rev_{sid}_before.md"
            _rev_before.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(_rep, _rev_before)
            except OSError:
                _rev_before = None
    # 「只有指令变了」的宽待：产物所基于的**事实**没变、产物本身也没被改，只是做法要求
    #   （SKILL / _references / AGENTS.md / 驱动注入指令）变了 —— 那**不自动重跑**，
    #   只标 `done(stale-instr)` 并记进 state["stale_instr"] 让人看得见。
    #   理由：改一个错别字和改一条门禁规则在字节层面一模一样，驱动判不了「要不要重做」；
    #   而错判成"要重做"的代价是小时级的 code 从零重来，且会**推翻人手工认证的产物**
    #   （那正是 attest 要解决的问题，不能被它自己要修的东西堵死）。
    #   **门禁也走这条路**，不许额外把它排除在外：
    #   "门禁重做很便宜、判据一变必须重判"这条理由本身就自相矛盾 ——
    #   既然承认「驱动用字节分不清错别字与判据变更」，凭什么对门禁就假定它分得清？
    #   否则的后果：往 `_references` 加一条**只管论文措辞**的规矩，就会把 ③ 建模评审门禁
    #   整段拉起来真重判。所以口径统一：**只标记、不重跑**，由人看着标记决定要不要
    #   按新要求重来（面板上那条蓝条会列出来）。**事实（artifacts）变了仍旧自动重跑** ——
    #   那是「论文里的数与你交出去的代码不是一回事」的唯一防线。
    # 人工「接受并披露」的豁免**必须在回执复用之前问**：
    #   排在三条复用近路（stale / ok(skip) / taken-over）**之后**的话，"回执与当前
    #   盘面一致"会先一步返回 `ok`，人明确点过的披露根本没人读 ⇒ 黄灯原地再现、出不去。
    #   触发路径：⑫评分标终审 的 `12 → 13` 交接会**重存一份与当前输入相符的回执**
    #   （`_save_receipt`），此后用户对着 ⑫ 点「接受并披露」→ 下一次跑 ⑫ 命中复用
    #   ⇒ 返回 `ok` ⇒ 裁决里那条 FAIL 被重新读出来 ⇒ 又是同一盏黄灯。
    #   语义上也该如此：豁免是**人的显式决定**，优先级高于"回执说没人动过"。
    #   （输入一变豁免自动失效 —— `_waived` 比的是 digest；`round_hint`/`repair_only`
    #    这两条强制重跑的通道照旧不被豁免拦住。）
    _wrec = _waived(sid, stage)
    # 带交接单来的 ⑬ **不能被豁免吞掉**：⑫/⑮ 刚判出
    #   NEEDS_FIX 把活交给它，若它挂着人工「接受并披露」就 `return "waived"` ——
    #   判词一次都没被重新看过、链却报成功。豁免是人对**那一次**判词的放行，
    #   而这一次是**新的**判词（`fix_loop_return` 非空），照旧要跑。
    if _wrec and not round_hint and not repair_only and not fix_handoff:
        state["stages"][sid] = "done(disclosed)"
        log(f"{sid}: 已由人工披露放行（{_wrec.get('at', '')}），且输入未变 → 跳过执行。")
        _tick(sid)
        return "waived"
    _rec = store.records.get(sid) or {}
    if (_artifact_ok(stage) and not round_hint and not repair_only and not fix_handoff
            and _rec.get("artifacts") == art_digest
            and _rec.get("outputs") == out_digest
            and not store.matches(sid, inputs, out_digest)
            # 门禁的**机械地板**在复用路径上也要过：地板是程序说了算的
            #   客观审计（题意契约/结构化结果/版式/图表/提交清单），便宜且不需要人。
            #   若门禁一走 `stale` 就早返回，它们**整批停摆**；又因为这条路刻意不重存回执
            #   ⇒ 之后每一轮都还是 stale ⇒ **永远不跑**。
            #   地板不过就不走近路、让它真跑 —— `_gate_decision` 会拿同一条地板判失败，
            #   并把正确的返修目标（analysis/code/format/drawio）交给黄灯。
            and _mechanical_floor(stage) is None):
        if sid == "code" and _code_completion_floor(stage) is not None:
            return "code-implementation-floor"
        state["stale_instr"].add(sid)
        # 人工认证过的阶段继续显示为「人工认证」 —— attest 的整个意义就是留下「这一阶段是人放行的」
        #   这个可见痕迹，被 stale 覆盖掉等于又把信息弄丢了（前端明确要求几种完成长得不一样）。
        #   它仍然进 stale_instr（蓝条会列出来），两个信息都在。
        state["stages"][sid] = "done(manual)" if store.is_manual(sid) else "done(stale-instr)"
        log(f"{sid}: 产物与其依据的事实都没变，只有**做法要求**（SKILL/规范/注入指令）变了 "
            f"→ 不重跑，标 {state['stages'][sid]}。要按新要求重来请用「按新指令重跑」"
            f"（门禁也一样：从该阶段重跑）。")
        _tick(sid)
        return "stale"
    if (_artifact_ok(stage) and not round_hint and not repair_only and not fix_handoff
            and _receipt_store().matches(sid, inputs, out_digest)
            and not (sid == "audit" and store.is_manual(sid) and impl_contract.audit_probe_execution_issues(ROOT))):
        if sid == "code" and _code_completion_floor(stage) is not None:
            return "code-implementation-floor"
        # 人工认证过的阶段不能被画成「干净通过」—— 前端明确要求三种完成长得不一样
        # （干净 / 已披露 / 人工认证）。attest 写回执时打了 manual 标记，
        # 这里按标记复现状态；只要该阶段后来真的重跑过，标记就没了。
        if store.is_manual(sid):
            state["stages"][sid] = "done(manual)"
            log(f"{sid}: 人工认证的产物仍在盘上且输入未变 → 复用（done(manual)）。")
            _tick(sid)
            return "manual"      # 单独一个返回值：run_all 必须据此跳过后面的「重存回执」，
                                 #   那条 save 用默认 manual=False，会把认证标记抹掉。
        state["stages"][sid] = "done(skip)"
        log(f"{sid}: 输入及产物哈希与成功回执一致，复用。")
        _tick(sid)
        return "ok"
    # 「被 format 接管」：format 排在 write 之后，它的职责就是**改 write 写的节文件**
    #   （浮体位置、表宽、溢出压缩…）。那是精修，不是让 write 重做的理由 ——
    #   write 重做会推翻 format 的成果，然后 format 再跑一次，形成乒乓。
    #   判定放在**只读侧**：不重写任何回执，只看「format 是不是刚跑过且之后没人动过」。
    #   一旦 format 的输入/产物任一失配（format 自己也要重跑），这条就不成立，自动回到正常判定。
    # 「被下游接管」的适用面：
    #   · ⑨ 的产物是 `paper/` + `paper_appendix/`、⑬ 的产物含 `paper/`，这两个目录会被
    #     **后继阶段合法改写**（⑭ 版式精修、⑮ 并不写）⇒ 它们的 `outputs` 半份必然对自己的
    #     回执失配，走不到上面那条 `stale` 近路。
    #   · 只认 ⑨ 一家是不够的。⑬ 少了这条的后果：⑭ 每跑一次（它的版式手术会落进
    #     `paper/sections/*.tex`），⑬ 的回执必失配 ⇒ 下一轮 ⑬ 又被拉起来重跑一遍
    #     —— 这正是要解耦掉的那条环路：⑭⑮ 不该跟 ⑫⑬ 绑在一起。
    #   · **⑬ 还要多一个闸**：⑫ 刚刚判出判词、把活交下来时（`fix_loop_return`），
    #     这一轮**必须真跑** ⑬，不能被"被接管"吞掉 —— 否则「12 没过 → 等 13 处理 → 回 12」
    #     这条设计路径会被静默跳过。只有**没有新判词要处置**的那些轮次才适用接管。
    if ((sid in _PAPER_OWNED_STAGES or sid in _CONTENT_JUDGE_STAGES)
            and not round_hint and not repair_only and _artifact_ok(stage)
            and not fix_handoff):
        # 判据抽成 `_taken_over_by()`，与启动反推（`_restore_stale_instr`）共用同一份 ——
        #   否则同一盘面「链上算的」与「重启反推的」会不一致。
        owner = _taken_over_by(stage)
        if owner is not None:
            # 被下游接管只免掉「重判内容」，不免该阶段自己的机械地板：若这里直接
            #   返回 taken-over，复跑/重启后地板会整批停摆。⑫ 已经没有内容地板
            #   （只有 ③⑤⑧⑮ 等还带），所以这一步对 ⑫ 是空操作。
            if _mechanical_floor(stage) is not None:
                return "floor"
            rec_self = store.records.get(sid) or {}
            if rec_self.get("instructions") != ins_digest:
                # write **自己的**做法要求也变了（例如改了 skills/9Paper-writing）→ 按 stale 处理：
                # 产物保留、但如实标出来"它是按旧要求做的"。不能因为被接管了就把它
                # 画成干净通过（前端明确要求几种完成长得不一样）。
                state["stale_instr"].add(sid)
                state["stages"][sid] = ("done(manual)" if store.is_manual(sid)
                                        else "done(stale-instr)")
                log(f"{sid}: 已被 {owner} 接管，但本阶段的**做法要求**也变过 → "
                    f"标 {state['stages'][sid]}（不重写，以免推翻下游改动）。")
                _tick(sid)
                return "stale"
            # 必须返回一个**独立** outcome：返回 "ok" 会落进 run_all 的公共尾巴，
            #   被那里的 `_save_receipt()`（默认 manual=False）把「人工认证」标记抹掉 ——
            #   第 3 轮就退化成 `done`，面板从此把「人放行的」画成「干净通过」。
            state["stages"][sid] = "done(manual)" if store.is_manual(sid) else "done(skip)"
            if sid in _CONTENT_JUDGE_STAGES:
                # 内容判官的例外：被打的是**审查对象**（`paper/`）的版式侧，不是它的产物。
                state.setdefault("layout_superseded", set()).add(sid)
                log(f"{sid}: 它的审查对象此后只被 {owner} 的**版式**改过（正文一字未动）→ "
                    f"按「版式改动不作废内容判据」保留原裁决、不重判。"
                    f"要重判请从该阶段重跑（面板上选它）。")
            else:
                log(f"{sid}: 论文已被 {owner} 接管（它的产物未被改动）→ 不重写，避免推翻下游改动。")
            _tick(sid)
            return "taken-over"
    # 人工「接受并披露」的豁免（机器可读）。输入一变 digest 就对不上 → 豁免自动失效、门禁重新生效。
    # （人工「接受并披露」的检查已上移到回执复用之前 —— 见那段注释；这里不再重复。）
    # ⓪ 读题：人工已确认、且输入没变 ⇒ **不重跑 AI**。
    #   放在 `_invalidate_stage` **之前**：这是一次"复用"，不该作废自己的回执；
    #   也放在 `_stash_markers_for_restore` 之前：不该把自己的产物搬走。
    #   `round_hint` 非空 = 用户点了「再试一次」⇒ 必须真重跑（那是"重读一遍"的唯一出口）。
    if sid == "intake" and not round_hint and not repair_only:
        _crec = _intake_confirmed()
        if _crec and _crec.get("digest") == _source_digest():
            restored = _restore_intake_artifacts()
            state["stages"][sid] = "done(confirmed)"
            _save_receipt(stage)
            _tick(sid)
            log("⓪ 读题：已由人工确认（" + str(_crec.get("at", "")) + "）⇒ 不重跑"
                + ("，并恢复产物 " + "、".join(restored) if restored else "")
                + " —— 直接进 ① 文献定向")
            return "confirmed"
    index = next(i for i, st in enumerate(STAGES) if st["id"] == sid)
    _invalidate_stage(index)
    state["stages"][sid] = "running"
    _finalize_stage(sid)
    state["stage_t"][sid]["start"] = time.time()
    rc, tail, stalled = -1, "", False
    env_retry_left = 1 if AUTO_RETRY_ENV_ERROR else 0
    attempt, limit_attempts = 0, MAX_ATTEMPTS_PER_STAGE
    markers_restore = None            # 见 `_stash_markers_for_restore` 的 docstring
    _succeeded = False                # 本轮走到了"成功"分支吗（见 finally 里那条判据）
    implementation_blocked = False
    writing_handoff_blocked = False
    demo_browser_blocked = False
    # Remove only the completion marker; keep implementation/sections available for repair.
    # Archiving prevents a no-op or failed invocation from passing on an old report/PDF.
    # repair_only：仅裁决格式/一致性问题 → 只清侧车，保留报告本体（审查结论仍有效）。
    #
    # **暂存只做一次，放在重试循环之外**：
    #   若每次尝试都重建一份闭包：第 1 次尝试已经把源件**搬进** `_pending_markers/`，
    #   第 2 次再调时 `tgt.exists()` ⇒ 全跳过 ⇒ 拿到的是**空 mapping** ⇒ 这次若被打断，
    #   `markers_restore(force=True)` 遍历空表什么都不做、随后 rmtree 把那份删掉
    #   ⇒ `reports/` 与暂存**两头都没有**（下游回执的 artifacts 半份随即失配 ⇒ 下游整段重跑）。
    #   可复现的触发路径：环境类错误 `rc=-1 + "not found"`（ZCode 启动器暂时不可用）触发第 2 次尝试。
    #   `rep` / `markers` 三个分支与 attempt 无关，hoist 出来语义不变。
    rep = stage["report"]
    if repair_only and not rep.startswith("paper"):
        _markers = ["reports/" + str(Path(rep).with_suffix(".verdict.json"))]
    else:
        _markers = (["paper/main.pdf"] if rep.startswith("paper") else
                    ["reports/" + rep, "reports/" + str(Path(rep).with_suffix(".verdict.json"))])
    if sid == "fix":
        _markers.append("reports/FIX_REPORT.json")
    if sid == "format":
        _markers.append(layout_review.REPORT_REL)
    markers_restore = _stash_markers_for_restore(sid, _markers)
    try:
        frozen_demo_evidence = None
        if sid == "demo":
            from lib.delivery.browser_probe import evidence_version

            frozen_demo_evidence = evidence_version(ROOT)
        layout_before, layout_before_error = None, None
        if sid == "format":
            authors = {owner: (store.records.get(owner) or {}).get("outputs") for owner in ("write", "fix")}
            try:
                layout_before = layout_review.begin(ROOT, source_digest=source_inputs, author_receipts=authors)
            except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
                layout_before_error = str(exc)
        while attempt < limit_attempts:
            attempt += 1
            if state["stopping"]:
                break
            note = round_hint
            # ⑨/⑩/⑬/⑭ 的返修轮：除了门槛提示，再钉一条“只改点名处、不重做全篇”。
            # 只在**确实是返修**时加（有回执/交接单）；「人工重试」可能是上次写到一半
            # 崩了、根本没有可复评的清单，不能拿增量提示拦住它正常重写。
            _repair_round = bool(fix_handoff) or bool(
                note and not note.lstrip().startswith("【人工重试】"))
            if sid in _TEXT_REPAIR_STAGES and _repair_round:
                _inc = _incremental_repair_note(sid)
                if _inc and _inc.strip() not in note:
                    note = (note + _inc).strip()
            if attempt > 1:
                note += f"\n第 {attempt} 次执行：上次失败或未生成有效产物。失败摘要：{tail[-1500:]}"
            state["attempts"][sid] = int((state.get("attempts") or {}).get(sid, 0)) + 1
            rc, tail, stalled = await _call(prompt_for(stage) + "\n" + note, sid,
                                            cap=CALL_PROTOCOL_CAP if repair_only else None)
            if state["stopping"]:
                break
            if rc == 0 and not stalled and not _artifact_ok(stage) and HANDBACK.exists():
                # agent 按 SKILL 主动交回上游（9Paper-writing/11Cross-question-check：发现前序问题 → 写
                # reports/HANDBACK_REQUEST.md 并结束本轮，此时本就不该产出产物）。产物门禁在此不适用：
                # 若照常判失败，会"重试全部无产物 → 挂起"，正确的动作（退回 code 补算）永远执行不到，
                # 而且每次重试都被催产物，等于逼 agent 在未核实的数值上硬把论文写出来。
                # 交给 run_all 的 check_handback 消费它。
                state["stages"][sid] = "awaiting_review"
                _record_quality(stage, "handback", "阶段按 SKILL 交回上游问题，本轮不产生产物")
                log(f"{sid}: 检测到 reports/HANDBACK_REQUEST.md，按交回上游处理（不判失败）。")
                # 这条出路**必须把上一份原路搬回**：
                #   它有意不产出报告，于是 `finally` 里两个分支都不成立（没 stopping、
                #   `_artifact_ok` 也假）⇒ 上一份报告与裁决侧车被**扣在 `_pending_markers/` 里**，
                #   `reports/` 空着 ⇒ `gate_result()` 只能给 UNVERIFIED ⇒ run_all 在裁决检查
                #   那儿就 halt，**根本走不到 `check_handback`** ⇒ 交回单推荐的"退回 code 补算"
                #   永远执行不到（MODELING_REVIEW_REPORT.md 与侧车会双双消失）。
                if markers_restore is not None:
                    markers_restore()
                    log(f"↩️ [{sid}] 按交回上游处理且本轮不产生产物 —— 把开跑前搬走的那一份搬回来了")
                _tick(sid)
                return "ok"
            if (sid == "code" and rc == 0 and not stalled and not HANDBACK.exists()
                    and _code_completion_floor(stage) is not None):
                implementation_blocked = True
                return "code-implementation-floor"
            if rc == 0 and not stalled and _artifact_ok(stage):
                if sid == "audit" and not HANDBACK.exists():
                    try:
                        measured = await asyncio.to_thread(impl_contract.run_audit_probes, ROOT)
                    except (OSError, RuntimeError, ValueError) as exc:
                        log(f"⑤ 关键探针执行回执未能写入：{exc}")
                        _record_quality(stage, "unverified", "implementation_audit_probe_receipt", error=str(exc))
                        return "unverified"
                    if measured:
                        _record_quality(stage, "executed", "implementation_audit_probe_receipt", probes=measured)
                    if state["stopping"]:
                        break
                elif sid == "write" and not HANDBACK.exists():
                    from lib.paper_content.core import writing_handoff_issues

                    issues = writing_handoff_issues(ROOT, require_current_plan=True)
                    if issues:
                        writing_handoff_blocked = True
                        state["last_tail"] = "\n".join(issues)
                        log("⑨ 写作交付未通过：" + "，".join(issues))
                        return "write-handoff-floor"
                elif sid == "demo":
                    probe = await asyncio.to_thread(_record_demo_probe, stage, frozen_demo_evidence)
                    if state["stopping"]:
                        break
                    if probe.get("required") and probe["status"] != "PASS":
                        demo_browser_blocked = True
                        return "demo-browser-floor"
                # 门禁这一路只比 **artifacts 半份**。
                #   若写成 `_input_digest(stage) != inputs` —— 那是**整份**（事实 + 做法要求），
                #   于是「门禁执行期间改了一句 AGENTS.md / SKILL」就会被判成
                #   "输入在该阶段执行期间被改动，不能冒充成功交付"**硬挂**。
                #   而 `_input_split` 的整套设计恰恰相反：改了做法要求 → 只标 stale，不硬挂
                #   （见该函数 docstring 与上面那段宽待注释）。两处自相矛盾。
                #   典型后果：加 ⑧ 的同时顺手改了 AGENTS.md，正在跑的 ③ 建模评审
                #   门禁当场挂成 `unverified`，而它审的那份报告一个字都没动 —— 而它给出的
                #   提示还指错了方向（"往 request/data 放文件、或改了被审论文/代码"，两件都没发生）。
                #   真正要防的是**门禁改了被审对象**，那在 artifacts 半份里；做法要求变了交给
                #   回执/stale 机制在下一轮处理。
                if (_source_digest() != source_inputs
                        or (stage.get("gate")
                            and _input_split(stage)[0] != art_digest)):
                    _record_quality(stage, "unverified", "审核/执行期间输入发生变更")
                    state["stages"][sid] = "unverified"
                    _tick(sid)
                    return "unverified"
                if sid == "format" and (layout_before is not None or layout_before_error is not None):
                    try:
                        if layout_before_error is not None:
                            raise ValueError(layout_before_error)
                        layout_review.finish(ROOT, layout_before)
                    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
                        _record_quality(stage, "UNVERIFIED", "layout_before_after", evidence=str(exc))
                        atomic_json(ROOT / layout_review.REPORT_REL, {"schema_version": 1, "status": "UNVERIFIED",
                                    "reason": str(exc), "changes": [], "asset_paths": []})
                if sid == "format":
                    _log_measure_layout(ROOT)
                # 成功：清掉可能存在的超时黄灯 —— 「等待决策期间它自己跑完了 → 自动转绿」
                pend = state.get("pending")
                if pend and pend.get("stage") == sid:
                    _set_pending(None)
                    log(f"  🟢 [{sid}] 任务在等待决策期间自行完成 → 黄灯解除")
                state["stages"][sid] = "done" if not stage.get("gate") else "awaiting_review"
                _succeeded = True          # ← 见 finally 里那条"保留新产物还是原路搬回"的判据
                if not stage.get("gate"):
                    _save_receipt(stage)
                _record_quality(stage, "executed", "进程成功且本次生成完成产物")
                if _rev_before is not None:
                    # 辅助留证，**绝不许**它把阶段带崩：出错只记一行日志。
                    try:
                        _write_revision_diff(sid, _rev_before)
                    except Exception as exc:      # noqa: BLE001
                        log(f"⚠️ {sid}: 返修改动对照生成失败（不影响本阶段结果）：{exc}")
                _tick(sid)
                return "ok"
            # 环境类错误（ZCode 启动器暂时不可用）自动重试一次，不占用阶段失败次数。
            if rc == -1 and env_retry_left > 0 and "not found" in (tail or ""):
                env_retry_left -= 1
                limit_attempts += 1          # 不占用阶段尝试额度
                log(f"{sid} 环境错误（ZCode 启动器未找到）→ 自动重试一次")
                continue
            log(f"{sid} 执行第 {attempt} 次失败 rc={rc} stalled={stalled} artifact={_artifact_ok(stage)}")
    finally:
        state["retry_cap"].pop(sid, None)    # 「临时延长」只生效于这一次执行
        # 开跑前搬走的那一份怎么处置（见 `_stash_markers_for_restore`）：
        #   · 阶段**被打断**且没产出有效产物 ⇒ **原路搬回** —— 「只不过按了暂停」不该
        #     让上一份完好的报告永久躺进 cache、更不该顺带把 ④–⑯ 全判成要重跑；
        #   · 产出了有效产物 ⇒ 旧副本作废，丢掉；
        #   · 失败（非打断）⇒ 副本留在 `runtime/quality/_pending_markers/<sid>/` 可恢复，
        #     下一轮成功时清掉。（失败那条路**不**回填：`test_noop_cannot_reuse_old_completion_marker`
        #     钉的就是「不出产物就不许拿旧产物冒充完成」。）
        if markers_restore is not None:
            # 判据不能只是「产物在不在」，要看「**这次有没有真的产出可接受的东西**」——
            #   只看产物会**丢数据**：门禁的 SKILL 要求「先落骨架」（§6.1），而 `_artifact_ok` 只看
            #   "文件在、>80 字节"，一份 **562 字节的骨架**照样通过 ⇒ "写了骨架就被打断" 会被
            #   当成"产出了有效产物" ⇒ 驱动把开跑前那份**完好的裁决丢掉**。
            #   实例：⑮验收 的 26 KB 报告 + 15 KB 裁决被 562 字节的骨架顶掉，按一次暂停
            #   就没了（要从 redo 的 cache 里捞回来才能复原）。
            #   回执是**跑之前刚被作废**的（`_invalidate_stage`），只有真正成功才会被重新写上
            #   ⇒ 拿它当判据既准确、又不用猜"多大算真产物"。
            #   必须**新读一份**：`store` 是 run_stage 进来时的快照，那时回执还在，
            #     拿它判会永远为真。
            #   但**只看回执又会漏掉门禁**：门禁的回执由 `run_all`
            #   在裁决定下之后才写，`run_stage` 这一层不写 ⇒ 门禁**真跑成功**时 `_produced`
            #   也是 False ⇒ `drop` 那条永不执行 ⇒ 副本一直留着，而下一轮
            #   `_stash_markers_for_restore` 见到 `tgt.exists()` 就跳过（"多尝试要累积"）
            #   ⇒ 开跑前那份既没被保护、打断时还跟着 `rmtree` 一起被删。
            #   所以判据是**三条取或**（任一成立 = 本轮真的产出了可接受的东西）：
            #     ① 走到了成功分支（`_succeeded`，最准）
            #     ② 回执已被写下（`_produced`）
            #     ③ 进程正常退出、产物在盘上、且门禁的裁决侧车**不是** UNVERIFIED
            #        —— 兜住"agent 刚写完就被按暂停"那一瞬间：那种新产物是完整的，
            #        不该被旧产物换回去。骨架会被 ③ 排除（骨架的 status 就是 UNVERIFIED）。
            _produced = bool(_receipt_store().records.get(sid))
            _keep_new = _succeeded or _produced or (
                rc == 0 and not stalled
                and not (implementation_blocked or writing_handoff_blocked or demo_browser_blocked)
                and _artifact_ok(stage)
                and not _looks_like_a_skeleton(stage))
            if state["stopping"] and not _keep_new:
                markers_restore(force=True)      # 覆盖盘上那份半成品（骨架）—— 见 _restore 的说明
                log(f"↩️ [{sid}] 被打断且未产出有效产物 —— 把开跑前搬走的那一份搬回来了")
                # **回执也要跟着恢复**：
                #   `run_stage` 一开跑就 `_invalidate_stage(index)` 把回执照废，而这里
                #   又把产物**原路搬回** ⇒ 盘面已经等于开跑前那一版 ⇒ **旧回执重新成立**
                #   （裁决侧车也在 `_stage_rels` 里、一并搬回 ⇒ 裁决与产物仍然对应）。
                #   不补这一步的后果：**暂停一次**，该阶段从此**永远没有回执**
                #   ⇒ 之后每一轮点「开始全链」都重跑它（③ 建模评审门禁 会被反复重判）。
                #   只在**这一条路**补：产物已原路搬回、盘面确实等于旧产物 ⇒ 如实；
                #   失败/部分产出那条路**照旧不回填**（「不出产物就不许拿旧产物冒充完成」，
                #   由 `test_noop_cannot_reuse_old_completion_marker` 钉着）。
                _save_receipt(stage)
            elif _keep_new:
                # 只有**真的成功过**才作废旧副本。写成 `elif _artifact_ok(stage)` 就自相矛盾：
                #   它和本函数上方写的"失败（非打断）⇒ 副本留在 _pending_markers 可恢复"打架，
                #   一次失败的尝试只要留下了半份报告，旧副本就被 drop 掉了。
                markers_restore(drop=True)
    status = "stopped" if state["stopping"] else "failed"
    state["stages"][sid] = status
    state["last_tail"] = tail          # 供 _halt 带进 pending，重试时拼回 prompt
    _record_quality(stage, status, f"rc={rc}; stalled={stalled}")
    _tick(sid)
    return status


def _tick(sid):
    """推进：累计更新耗时并广播。"""
    st = state["stage_t"][sid]
    if st["start"]:
        st["elapsed"] = round(float(st["elapsed"]) + (time.time() - st["start"]), 1)
        st["start"] = None
    state["progress"]["done"] = sum(1 for s in STAGES if str(state["stages"][s["id"]]).startswith("done"))
    _clock_persist()
    emit("state", state2dict())

# 阶段别名表（**单一出处**：`_resolve_stage_id` 与 `_target_index` 共用一份）。
# 表里只有"主表（skill 目录名 → id）之外"的额外写法。
#
# 查表必须两侧同一套归一化：查表用的是 `.lower()`，而键若是**原样大小写**的 skill
#    目录名，那么目录按「序号+英文」命名（`9Paper-writing` / `14Layout-and-format`）时，
#    **16 个 skill 名就一个都查不中**（查表侧小写、键侧大写）。后果两条，都不轻：
#      ① `HANDBACK_REQUEST.md` 写 `target: 9Paper-writing` ⇒ `check_handback` 抛
#         「target 不是已知阶段」⇒ 整链按"驱动异常"停机；
#      ② 裁决里的 target 写 skill 名 ⇒ `_target_index` 静默退回默认映射 ⇒ 黄灯推荐的回退
#         阶段是错的（不报错，最坏的一种）。
#    所以：键统一小写（表里照旧写人类可读的原名，构建时 lower 一遍）。
_LEGACY_STAGE_ALIASES = {
    # 改名前的旧目录名 —— 老工作区遗留的 HANDBACK/裁决里可能就是这些，照旧认，不要 400/停机。
    "1literature": "literature", "2modeling": "analysis", "4review": "review",
    "5coding": "code", "6robustness": "robustness", "7drawio": "drawio",
    "8figreview": "figreview", "10figreview": "figreview", "9writing": "write",
    "9format": "format", "14format": "format", "10mathproof": "mathproof",
    "10cross": "cross", "12rubric": "rubric", "13fix": "fix", "14fix": "fix",
    "11verity": "verify", "15verify": "verify", "web-demo": "demo",
    # 更早的一批名字（`lib/web/healthcheck.py` 的「无旧编号残留」清单里就有它们）
    "2analysis-modeling": "analysis", "3coding-visual": "code",
    "5writing": "write", "6verity": "verify",
    # 人类口语/文档里出现过的写法（3analysis 是历史说明中的旧行标签）
    "3analysis": "analysis", "writing": "write", "formatting": "format",
    "绘图门禁": "figreview",
}


def _stage_aliases():
    """skill 目录名（小写）+ 旧名 + 口语名 → 阶段 id。**键一律小写**，查表侧同样 lower。"""
    table = {s["skill"].lower(): s["id"] for s in STAGES}
    table.update({k.lower(): v for k, v in _LEGACY_STAGE_ALIASES.items()})
    return table


def _resolve_stage_id(name):
    """把 HANDBACK 里写的 target（阶段 id 或 skill 名/别名）解析成 STAGES 里的 id；不认识返回 None。"""
    aliases = _stage_aliases()
    t = aliases.get((name or "").strip().lower(), (name or "").strip().lower())
    return t if any(s["id"] == t for s in STAGES) else None


def check_handback(cur_idx):
    """Return a validated earlier stage; malformed requests block instead of disappearing.

    区分两种"不行"，处置相反：
    - **target 不是已知阶段**（缺字段/拼错/乱写）→ 真·格式错误，抛错拦住，不许无声消失。
    - **target 是已知阶段但不是当前阶段的前序**（index >= cur_idx）→ 只可能是**上一轮遗留**的
      HANDBACK（本轮还没跑到它，不可能是本轮提出的）。这类必须归档放行：本函数在每个阶段都被
      无条件调用，而旧实现对 index >= cur_idx 一律抛 ValueError —— 链首 cur_idx=0 时任何 target
      都满足该条件，于是上一轮 write 按 SKILL 交回 code 后留下的 HANDBACK 会把整条链顶死在
      ① 文献阶段（被 run_all 的 except 吞成"驱动异常"），每次重启 100% 复现，HIL_DECISION 给的
      三条建议都治不好 —— 这就是"砖"。
    """
    if not HANDBACK.exists():
        return None
    text = HANDBACK.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"^\s*target\s*[:：]\s*([a-z0-9_-]+)\s*$", text, re.M | re.I)
    if not match:
        raise ValueError("HANDBACK_REQUEST.md 缺少有效 target")
    name = match.group(1)
    resolved = _resolve_stage_id(name)
    if resolved is None:
        raise ValueError(f"HANDBACK_REQUEST.md 的 target 不是已知阶段：{name}")
    index = next(i for i, s in enumerate(STAGES) if s["id"] == resolved)
    if index >= cur_idx:
        # 落点必须走**选定产物目录**下的 cache：不传 `dest_root`
        #   会落到旧常量 `CACHE = ROOT/"cache"` —— 那是**项目根**下的第二个 cache 根，
        #   不在 `CLEANUP_RELS` 里 ⇒ 🧹清理永远不动它、面板的产物视图也看不见它。
        #   所有默认落点调用者都必须传 `dest_root`。
        from lib.delivery.core import delivery_name
        # `delivery_name` 对含 `\/:*?"<>|` 的题目标识**会抛 ValueError**（它自己的约定），
        #   而题目标识是 `.env`/面板可填的。这里不设防的话 ⇒ 一个手滑的标识（例如
        #   `A题:B`）会把链炸成"驱动异常"，而不是一条能看懂的提示。照 `_delivery_status`
        #   与 `_redo_from` 那两处的处置一致（同一类问题）。
        try:
            _stamp = delivery_name(_recorded_problem_id())
        except ValueError as exc:
            _stamp = "题目标识非法"
            log(f"⚠️ 题目标识不能用作归档目录名（{exc}）—— 这份交回单改按「{_stamp}」暂存")
        _stash_paths(["reports/HANDBACK_REQUEST.md"],
                     dest_root=_cache_dir() / _stamp / "旧交回单")
        log(f"⚠️ 发现上轮遗留的 HANDBACK_REQUEST.md（target={name} 在第 {cur_idx + 1} 阶段"
            f"不构成前序返修）→ 已移入 <产物>/cache/ 暂存并继续全链，不阻断本轮。")
        return None
    return index


def _target_index(target, cur_idx):
    aliases = _stage_aliases()
    # 与姊妹函数 _resolve_stage_id 保持同一套归一化（strip+lower）。只在那一边做的话，
    # verdict 里写 "Drawio" / " drawio " 会**静默**退回默认映射（write），
    # 而同样的写法写在 HANDBACK_REQUEST.md 里却能解析 —— 同义不同命的坑。
    t = (target or "").strip().lower()
    target = aliases.get(t, t)
    index = next((i for i, s in enumerate(STAGES) if s["id"] == target), None)
    if index is None or index >= cur_idx:
        raise ValueError(f"返修目标必须是有效前序阶段，收到 {target!r}")
    return index


def _innovation_floor(stage_id):
    """创新台账的机械地板（③ 审设计 / ⑤ 审实测与复核）。

    只在该工作区**显式启用**时跑：`config/innovation.json` **存在**就是开关，与
    content_quality / result_contract / publication / visualization 同一约定。
    没有这个文件时一律跳过 —— 那批全链用例大多不碰台账，拿新判据去拦会把它们成片打红
    （它们测的是编排，不是创新台账）。

    ⑫ 不再跑这一条：论文侧台账由 ⑨ 的 `check_innovation --stage write` 自检，⑫ 只读
    ③/⑤ 的最终裁决。⑫ 再跑一遍就是第二个内容审计，而且会把 ⑨ 的问题回退到生产阶段。
    """
    check_stage = {"analysis": "design", "review": "design",
                   "audit": "audit"}.get(stage_id)
    if check_stage is None or not (ROOT / "config/innovation.json").exists():
        return None
    result = check_innovation.report(ROOT, check_stage)
    check_coverage.record_many(result["coverage"])
    problems = result["issues"]
    if not problems:
        return None
    # 目标按**谁有权改**分：③ 只审设计，台账归 ②；⑤ 的实测/复核归 ④（⑤ 是门禁，
    #   不能改自己的输入）。设计台账自己的缺口（没有 no_adoption_reason / 基线卡 /
    #   panel 不全）优先回 ②；否则 audit 的 measurement/audit 缺口回 ④。
    design_markers = ("panel", "schema_version", "`report`", "`items` 必须", "`items` 至少",
                      "items[", "`baselines` 至少", "baselines[", "模型层", "不能为空",
                      "没有 adopted", "core 必须是", "primary_guard", "baseline_id", "kind=",
                      "缺创新台账", "创新台账不可读")
    text = " ".join(problems)
    if stage_id == "review" or any(marker in text for marker in design_markers):
        target = "analysis"
    elif stage_id == "audit":
        target = "code"
    else:
        target = "analysis"
    # category 只在这两条里选：台账缺/对不上是**数据完整性**，adopted 未复核/未落地是
    #   **验证**问题。别用图/版式类 category —— 那会把返修目标带到别的阶段去。
    category = "data_integrity" if stage_id == "audit" else "validation"
    fixes = {
        "analysis": "回 ② 建模设计补齐 reports/INNOVATION_LEDGER.json：基线卡、≥3 个候选、"
                    "closure 视角；innovation 补失败模式/可证伪 test/主答案护栏，"
                    "contribution 补朴素基线卡/contribution_evidence；schema 见 "
                    "skills/2Modeling-design/references/innovation-ledger.md",
        "review": "回 ② 建模设计补齐 reports/INNOVATION_LEDGER.json：基线卡、≥3 个候选、"
                  "closure 视角；innovation 补失败模式/可证伪 test/主答案护栏，"
                  "contribution 补朴素基线卡/contribution_evidence；schema 见 "
                  "skills/2Modeling-design/references/innovation-ledger.md",
        "audit": "回 ④ 编码计算补齐 adopted 项的 measurement（innovation：baseline/intervention/"
                 "delta/source/passed/primary；contribution：delta 或定性 evidence）；"
                 "reports/INNOVATION_AUDIT.json 由 ⑤ 复核后写，④ 不要代写；"
                 "测失败就改 downgraded + downgrade_reason",
    }
    # fix 按**目标**选，不按发现它的阶段选：audit 发现设计台账缺口时 target=analysis，
    #   文案必须是「回 ②」；照 stage_id 取会写成「回 ④」，返修目标与文案打架。
    fix = fixes["analysis"] if target == "analysis" else fixes["audit"]
    return {"status": "NEEDS_FIX", "reason": "innovation_ledger_failed", "target": target,
            "issues": [{"id": "innovation_ledger", "severity": "hard", "category": category,
                        "target": target,
                        "evidence": f"创新台账机械核对不过（check_innovation --stage {check_stage}）："
                                    + "; ".join(problems),
                        "fix": fix,
                        "recheck": f"python lib/web/check_innovation.py --stage {check_stage}"}]}


def _check_caption_duplicates(root: Path) -> list[str]:
    """Check duplicate figure numbers or duplicate \\label across paper/ and paper_appendix/."""
    has_tex = any((root / rel).is_dir() and any((root / rel).glob("*.tex"))
                  for rel in ("paper/sections", "paper_appendix/sections"))
    if not has_tex:
        return []
    script = ROOT / "skills/11Cross-question-check/scripts/caption_inventory.py"
    if not script.is_file():
        return []
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("fma_caption_inventory", script)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        data = mod.build(root)
    except Exception:  # noqa: BLE001
        return []
    dups = data.get("duplicates") or []
    return [f"{d.get('kind')}重复: {d.get('key')} ({d.get('locations')})"
            for d in dups if isinstance(d, dict)]


def _log_measure_layout(root: Path) -> None:
    """Non-blocking PDF layout baseline/margin check logged after format completes."""
    pdf = root / "paper/main.pdf"
    script = ROOT / "skills/14Layout-and-format/scripts/measure_layout.py"
    if not pdf.is_file() or not script.is_file():
        return
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("fma_measure_layout", script)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        prof = mod.resolve_profile(root) if hasattr(mod, "resolve_profile") else mod.DEFAULT_PROFILE
        res = mod.measure(
            pdf,
            baseline=prof.get("baseline", mod.NOMINAL_BASELINE),
            margin_targets=prof.get("margins"),
            margin_mode=prof.get("margin_mode", "exact"),
            min_share=prof.get("min_share", mod.MIN_NOMINAL_SHARE),
        )
        issues = res.get("issues") or []
        if issues:
            log(f"⚠️ format: measure_layout 提醒: {'; '.join(str(x) for x in issues)}")
    except Exception:  # noqa: BLE001
        pass


def _mechanical_floor(stage):
    """门禁的**机械地板**：程序说了算的客观审计（题意契约/结构化结果/版式/图表/提交清单）。

    与 agent 的裁决分开：这批检查便宜、客观、不需要人，所以门禁在
      **复用路径**（`stale`）上也要过一遍 —— 若它一走早返回，地板整批停摆，
      又因为那条路刻意不重存回执 ⇒ 之后每一轮都还是 stale ⇒ **永远不跑**。
    返回一个 decision dict（不返回 = 地板通过）或 None。
    """
    if not stage.get("gate") and stage["id"] != "analysis":
        return None
    # 创新台账由 ③ 审设计、⑤ 审实测与复核；⑫ 不再重跑 —— 论文侧台账是 ⑨ 的自检项。
    #   ⑮ 只做终件确认，不再重跑内容判据。
    if stage["id"] in {"analysis", "review", "audit"}:
        failed = _innovation_floor(stage["id"])
        if failed is not None:
            return failed
    if (ROOT / "config/content_quality.json").exists() and stage["id"] in {"review", "audit"}:
        problems = task_contract_issues(ROOT)
        if problems:
            return {"status": "NEEDS_FIX", "reason": "task_contract_failed", "target": "analysis",
                    "issues": [{"id": "task_contract", "severity": "hard", "evidence": "; ".join(problems),
                                "fix": "按 docs/CONTENT_QUALITY.md 对照原题修复题意到模型的映射，不能只改披露措辞",
                                "recheck": "逐项复核 reports/TASK_CONTRACT.json 与原题及模型"}]}
    if stage["id"] == "audit" and ((ROOT / "config/result_contract.json").exists()
                                   or execution_enabled(ROOT)):
        results = result_report(ROOT, rendered=False)
        if results["status"] != "PASS":
            return {"status": results["status"], "reason": "result_contract_failed", "target": "code",
                    "issues": [{"id": "result_contract", "severity": "hard",
                                "category": "validation", "target": "code",
                                "evidence": "; ".join(results["issues"]),
                                "fix": "按 docs/RESULT_CONTRACT.md 补全或刷新结构化结果及独立校验；先复用已保存结果，不默认重跑优化器",
                                "recheck": "python -m lib.result_contract audit"}]}
    # 论文数值引用对账（rendered=True）归 Z3（mathproof 门禁前查），坏了域内回 ⑨ 重新 export；
    # Z4(cross) 不再重查 Z1 results/registry.json（该域在 Z1 出口已冻结）。
    if stage["id"] == "mathproof" and ((ROOT / "config/result_contract.json").exists()
                                       or execution_enabled(ROOT)):
        base = result_report(ROOT, rendered=False)
        if base["status"] != "PASS":
            return {"status": base["status"], "reason": "result_contract_failed",
                    "target": "code",
                    "issues": [{"id": "result_contract", "severity": "hard",
                                "category": "validation", "target": "code",
                                "evidence": "; ".join(base["issues"]),
                                "fix": "按 docs/RESULT_CONTRACT.md 补全或刷新结构化结果及"
                                       "独立校验；先复用已保存结果，不默认重跑优化器",
                                "recheck": "python -m lib.result_contract audit"}]}
        results = result_report(ROOT, rendered=True)
        if results["status"] != "PASS":
            return {"status": results["status"], "reason": "result_contract_failed",
                    "target": "write",
                    "issues": [{"id": "result_contract", "severity": "hard",
                                "category": "claim", "target": "write",
                                "evidence": "; ".join(results["issues"]),
                                "fix": "回 ⑨ 重新 export paper/result-values.tex/json，"
                                       "使论文数值引用与 results/registry.json 同步；"
                                       "先复用已保存结果，不默认重跑优化器",
                                "recheck": "python -m lib.result_contract audit --rendered"}]}
    if (ROOT / "config/problem_contract.json").exists() and stage["id"] in (
            problem_contract.CHECK_STAGES - {"verify", "cross"}):
        failed = problem_contract.floor(ROOT, stage["id"])
        if failed is not None:
            return failed
    # 实现保真：④ 交契约+自检证据，⑤ 独立复核；
    #   ⑤ 的门禁由机械地板再兜一层，防“审计文件写了 FAIL、报告却写 PASS”被放行。
    #   ⑩ 只核对论文与 ⑤ 已认证的代码/设计，不再重做代码实现审计；但认证过期/未通过时
    #   不得给论文背书 —— 由 mathproof_floor 在下游再拦一次。
    if stage["id"] == "audit":
        failed = impl_contract.audit_floor(ROOT)
        if failed is not None:
            return failed
    if stage["id"] == "mathproof":
        # 先看契约在不在：没有契约是 ④ 没交，直接回 ④，不要让 ⑤ 空跑一趟。
        if (impl_contract.enabled(ROOT)
                and not (ROOT / impl_contract.CONTRACT_REL).is_file()
                and not (state.get("waived") or {}).get("audit")):
            return {"status": "NEEDS_FIX", "reason": "implementation_contract_missing",
                    "target": "code",
                    "issues": [{"id": "implementation_contract", "severity": "hard",
                                "category": "implementation",
                                "evidence": "启用了实现保真契约，但缺 reports/IMPLEMENTATION_CONTRACT.json",
                                "fix": "回 ④ 从建模报告提取中心公式/选择规则并写契约/证据；"
                                       "⑩ 不能在无契约时给论文背书",
                                "recheck": "python lib/web/check_implementation_contract.py --stage code"}]}
        # ⑤ 被人工「接受并披露」时，不因为它没写审计而卡 ⑩；否则 ⑩ 必须拿到认证。
        if (impl_contract.enabled(ROOT)
                and not (ROOT / impl_contract.AUDIT_REL).is_file()
                and not (state.get("waived") or {}).get("audit")):
            return {"status": "NEEDS_FIX", "reason": "implementation_audit_missing",
                    "target": "audit",
                    "issues": [{"id": "implementation_audit", "severity": "hard",
                                "category": "implementation",
                                "evidence": "缺 reports/IMPLEMENTATION_AUDIT.json："
                                            "⑤ 没有交付实现保真的独立复核",
                                "fix": "回 ⑤ 按契约逐条独立复推并写审计；"
                                       "⑩ 不能在无认证时给论文背书",
                                "recheck": "python lib/web/check_implementation_contract.py --stage audit"}]}
        if not (state.get("waived") or {}).get("audit"):
            failed = impl_contract.mathproof_floor(ROOT)
            if failed is not None:
                return failed
    # 命题质量只依赖 ④ 的交付，⑤ 在图计划和渲染之前独立检查。
    if stage["id"] == "audit" and (ROOT / "config/visualization.json").is_file():
        failed = _audit_claim_quality_floor()
        if failed is not None:
            return failed
    # 图 spec 的 claim/statistics/unit 与数据锁是 ④ 的契约，不是 ⑦ 的画布；由 **⑤ 的机械地板**
    # 在 ⑥/⑦ 之前抓住。⑧ 不再重复判数据契约（否则又会走 ⑧→④→⑤⑥⑦ 的整链循环）；
    # robustness 依赖的 claim（κ/敏感性）由 ⑥ 在拿到 ROBUSTNESS_REPORT 后交回 ④。
    if (stage["id"] == "audit"
            and (ROOT / "config/visualization.json").exists()
            and (any((ROOT / "figures" / "spec").glob("*.json"))
                 or any((ROOT / "figures" / "data").glob("*.npz"))
                 or any((ROOT / "figures").glob("*.lock.json")))):
        problems = _check_figure_lock_issues()
        if problems:
            return {"status": "NEEDS_FIX",
                    "reason": "figure_lock_failed", "target": "code",
                    "issues": [{"id": "figure_lock", "severity": "hard",
                                "category": "data_integrity",
                                "evidence": "; ".join(problems),
                                "fix": "回 ④ 重出 figures/data + spec + lock"
                                       "（`studio.save_bundle` 会一起重签），再跑 "
                                       "`figure_lock.py verify --no-meta`；⑤ 只判、不代改 spec，"
                                       "也不要在 ⑦ 渲染之后再补锁。",
                                "recheck": "python skills/research-figures/data-figures/scripts/"
                                           "figure_lock.py verify --root . --no-meta"}]}
        if ((ROOT / "figures" / "DATA_MANIFEST.json").is_file()
                or any((ROOT / "figures" / "spec").glob("*.json"))):
            problems = _check_spec_claims_issues()
            if problems:
                return {"status": "NEEDS_FIX",
                        "reason": "figure_spec_claims_failed", "target": "code",
                        "issues": [{"id": "figure_spec_claims", "severity": "hard",
                                    "category": "data_integrity",
                                    "evidence": "; ".join(problems),
                                    "fix": "回 ④ 修 DATA_MANIFEST.json 的 claims/structures/"
                                           "fields/statistics，并同步 reports/CLAIMS.json "
                                           "与 figures/<id>.lock.json；这是 ④ 的锁内契约，"
                                           "⑦ 只作图不能改，⑤ 只判、不代改，⑧ 也不再判数据。"
                                           "修完重跑 check_spec_claims、"
                                           "check_claim_data_sufficiency 与 "
                                           "figure_lock verify --no-meta。",
                                    "recheck": "python skills/research-figures/data-figures/scripts/"
                                               "check_spec_claims.py --root . --stage audit"}]}
    if stage["id"] == "cross":
        dups = _check_caption_duplicates(ROOT)
        if dups:
            return {"status": "NEEDS_FIX", "reason": "caption_duplicates",
                    "target": "write",
                    "issues": [{"id": "caption_duplicates", "severity": "hard",
                                "category": "presentation",
                                "evidence": "; ".join(dups),
                                "fix": "回 ⑨ 消除重复显式图号或重复 \\label，使正文/附录图题与标签全局唯一",
                                "recheck": "python skills/11Cross-question-check/scripts/caption_inventory.py --root ."}]}
    if stage["id"] == "verify":
        from lib.publication.checks import policy_path
        _policy_file = policy_path(ROOT)
    else:
        _policy_file = None
    if stage["id"] == "verify" and _policy_file is not None and _policy_file.is_file():
        report = audit_publication(ROOT, detail=True)
        problems = report["issues"]
        if problems:
            _prose = set(report.get("prose_issues") or [])
            _prose_problems = [p for p in problems if p in _prose]
            _layout_problems = [p for p in problems if p not in _prose]
            if _layout_problems:
                return {"status": "FAIL", "reason": "publication_check_failed",
                        "target": "format",
                        "issues": [{"id": "publication", "severity": "hard",
                                    "category": "presentation",
                                    "evidence": "; ".join(_layout_problems),
                                    "fix": ("按 docs/PUBLICATION.md 修复页数、物理页映射或裁切问题，"
                                            "保留核心证据；摘要内容欠写属 ⑨ 的自检项"
                                            "（前序漏检），本阶段不再回 ⑨ 补写"),
                                    "recheck": "python -m lib.publication check"}]}
            if _prose_problems:
                log("⚠️ ⑮ 终件确认：摘要内容欠写属 ⑨ 的自检项（前序漏检），"
                    "不再回 ⑨ 补写；请在 VERIFY_REPORT 的「前序门禁漏检」里记一条")
    if stage["id"] == "verify" and (ROOT / "config/visualization.json").exists():
        problems = audit_figures(ROOT)
        if problems:
            # 图表登记/过期资产/视觉复核 → format（重渲染脚本、重新登记、重新目检都是它的活）。
            # 若根子在图本身画错了，format 按「返修只动清单内」交回 drawio / code。
            return {"status": "FAIL", "reason": "figure_evidence_failed", "target": "format",
                    "issues": [{"id": "figures", "severity": "hard", "evidence": "; ".join(problems),
                                "fix": "按 docs/VISUALIZATION.md 修复图表登记、过期资产或视觉复核",
                                "recheck": "python -m lib.visualization audit"}]}
    if stage["id"] == "figreview" and (ROOT / "config/visualization.json").exists():
        problems = list(dict.fromkeys(
            audit_figures(ROOT) + _audit_studio_issues()
            + _check_director_issues()
            + _check_review_packet_issues()
            + _check_figure_mix_issues() + _check_figure_plan_issues()
            + _check_flowchart_issues() + _check_roadmap_design_issues()
            + _check_roadmap_renderer_issues()))
        upstream = [p for p in problems if str(p).startswith(
            ("[lock:data]", "check_claim_quality:", "CLAIMS.json 缺失："))]
        visual = [p for p in problems if p not in upstream]
        issues = []
        if upstream:
            issues.append({"id": "figure_input", "severity": "hard", "category": "data_integrity",
                           "evidence": "\n".join(upstream),
                           "fix": "冻结输入无效。隔离受影响的图，保留现有产物并交人工确认。",
                           "recheck": "python lib/web/check_robustness_handoff.py --root ."})
        if visual:
            issues.append({"id": "figures", "severity": "hard", "category": "diagram",
                           "target": "drawio", "evidence": "\n".join(visual),
                           "fix": "由 ⑦ 修画法、spec、过期资产或视觉复核，只重渲受影响的图。",
                           "recheck": "python -m lib.visualization audit"})
        if issues:
            return {"status": "FAIL", "reason": "figure_evidence_failed",
                    "target": "drawio", "issues": issues}
    # 与上面四个客观审计同一个开关约定：只在**启用该配置**的工作区里跑。
    #   少了这个 gate 时，任何没有提交清单的工作区都会在 verify 卡死 —— 会把
    #   22 个全链用例一次打红（它们大多不碰交付层）。
    if stage["id"] == "verify" and DELIVERY_CFG.exists():
        # ⑮ 只接 ⑭ 能修的终件组：图件副本 / 附录 PDF 的 A4 或大小。
        #   提交清单/末页表/必交件/物理三维 QA 是 ⑨/⑦ 的首产，由它们自己的收尾自检；
        #   ⑫ 不再重跑 —— 否则最后一关又变成内容返修口。
        # `demo.html` 是例外：它由排在 verify **之后**的 16Web-demo 产出，此刻本就不该存在。
        from lib.delivery.checks import precheck_groups
        groups = {key: texts for key, texts in
                  precheck_groups(ROOT, only=("figure_copy", "appendix")).items() if texts}
        if groups:
            label = {"manifest": "提交清单", "items": "清单声明文件",
                     "required": "必交件", "checklist": "末页清单表",
                     "figure_copy": "图件副本", "appendix": "附录 PDF",
                     "physical3d": "物理三维图 QA"}
            issues = [{"id": f"delivery_{key}", "severity": "hard",
                       "category": "presentation", "target": "format",
                       "evidence": f"[{label[key]}] " + "; ".join(texts),
                       "fix": "回 ⑭ 修复图件副本 / 附录 PDF 的 A4/大小/编译/打包问题；清单本身不动。",
                       # 不能写 `--root .` —— argparse 的全局选项必须在子命令**之前**，
                       #   那个形式会报 "unrecognized arguments"。
                       #   命令在项目根跑，`--root` 默认就是 cwd。
                       "recheck": "python -m lib.delivery check  # 仅收口打包后"}
                      for key, texts in groups.items()]
            return {"status": "FAIL", "reason": "delivery_manifest_incomplete",
                    "target": "format", "issues": issues}
    return None


def _read_sidecar_digest(report_path):
    """读裁决侧车里记的 input_digest（没有/读不出返回 None）。只给 _gate_decision 用。"""
    try:
        data = json.loads(Path(report_path).with_suffix(".verdict.json").read_text(encoding="utf-8"))
        digest = data.get("input_digest")
        return digest if isinstance(digest, str) and digest else None
    except Exception:                       # noqa: BLE001 —— 读不到就当没有，走原来的严格判据
        return None


def _prefigure_input_floor():
    """Z1(0–6) 统一出口冻结闸：进入 Z2(⑦ drawio) 前一次性锁死全部上游契约。"""
    from lib.web.check_robustness_handoff import floor as robustness_handoff_floor

    def _seal(dec):
        if isinstance(dec, dict):
            return dict(dec, z1_exit_seal=True)
        return dec

    if (ROOT / "config/visualization.json").is_file():
        cq = _audit_claim_quality_floor()
        if cq is not None:
            return _seal(cq)
    rh = robustness_handoff_floor(ROOT)
    if rh is not None:
        return _seal(rh)
    if (ROOT / "config/content_quality.json").exists() and (REPORTS / "TASK_CONTRACT.json").is_file():
        problems = task_contract_issues(ROOT)
        if problems:
            return _seal({"status": "NEEDS_FIX", "reason": "task_contract_failed", "target": "analysis",
                          "issues": [{"id": "task_contract", "severity": "hard",
                                      "evidence": "; ".join(problems),
                                      "fix": "Z1 出口冻结闸：对照原题修复 reports/TASK_CONTRACT.json",
                                      "recheck": "逐项复核 reports/TASK_CONTRACT.json"}]})
    if (ROOT / "config/result_contract.json").exists() or execution_enabled(ROOT):
        results = result_report(ROOT, rendered=False)
        if results["status"] != "PASS":
            return _seal({"status": results["status"], "reason": "result_contract_failed", "target": "code",
                          "issues": [{"id": "result_contract", "severity": "hard",
                                      "category": "validation", "target": "code",
                                      "evidence": "; ".join(results["issues"]),
                                      "fix": "Z1 出口冻结闸：按 docs/RESULT_CONTRACT.md 补全或刷新结构化结果及独立校验",
                                      "recheck": "python -m lib.result_contract audit"}]})
    if (ROOT / "config/problem_contract.json").exists():
        pc = problem_contract.floor(ROOT, "audit")
        if pc is not None:
            return _seal(pc)
    if impl_contract.enabled(ROOT) and not (state.get("waived") or {}).get("audit"):
        ic = impl_contract.audit_floor(ROOT)
        if ic is not None:
            return _seal(ic)
    if ((ROOT / "config/visualization.json").exists()
            and (any((ROOT / "figures" / "spec").glob("*.json"))
                 or any((ROOT / "figures" / "data").glob("*.npz"))
                 or any((ROOT / "figures").glob("*.lock.json")))):
        problems = _check_figure_lock_issues()
        if problems:
            return _seal({"status": "NEEDS_FIX", "reason": "figure_lock_failed", "target": "code",
                          "issues": [{"id": "figure_lock", "severity": "hard",
                                      "category": "data_integrity",
                                      "evidence": "; ".join(problems),
                                      "fix": "Z1 出口冻结闸：回 ④ 重出 figures/data + spec + lock",
                                      "recheck": "python skills/research-figures/data-figures/scripts/"
                                                 "figure_lock.py verify --root . --no-meta"}]})
        if ((ROOT / "figures" / "DATA_MANIFEST.json").is_file()
                or any((ROOT / "figures" / "spec").glob("*.json"))):
            problems = _check_spec_claims_issues()
            if problems:
                return _seal({"status": "NEEDS_FIX", "reason": "figure_spec_claims_failed", "target": "code",
                              "issues": [{"id": "figure_spec_claims", "severity": "hard",
                                          "category": "data_integrity",
                                          "evidence": "; ".join(problems),
                                          "fix": "Z1 出口冻结闸：回 ④ 修 DATA_MANIFEST.json 与 lock",
                                          "recheck": "python skills/research-figures/data-figures/scripts/"
                                                     "check_spec_claims.py --root . --stage audit"}]})
    return None


def _enforce_zone_floor_guard(stage_id, decision):
    """全局域边界守卫：任何后序域门禁/地板不得给出跨域向后回退推荐（仅保留 verify→fix 1 轮特例）。"""
    if not isinstance(decision, dict):
        return decision
    raw_tgt = _resolve_stage_id(str(decision.get("target") or ""))
    if raw_tgt and is_cross_zone_backward(stage_id, raw_tgt):
        return dict(decision, status="FAIL", reason="prior_gate_miss_requires_human",
                    prior_reason=decision.get("reason") or "",
                    target=None, hold_for_user=True, prior_gate_miss=True,
                    prior_gate_miss_target=raw_tgt,
                    prior_gate_miss_zone=stage_zone(raw_tgt))
    return decision


def _figure_input_issue(issue):
    category = str(issue.get("category") or "").strip().lower()
    target = _resolve_stage_id(str(issue.get("target") or ""))
    return category in {"data_integrity", "implementation"} or (
        target is not None and STAGE_IDX[target] < STAGE_IDX["drawio"])


def _hold_figreview_input_failure(decision):
    """Keep upstream failures visible without turning them into figure rework."""
    issues = [issue for issue in (decision.get("issues") or []) if isinstance(issue, dict)]
    target = _resolve_stage_id(str(decision.get("target") or ""))
    upstream_target = target is not None and STAGE_IDX[target] < STAGE_IDX["drawio"]
    if any(_figure_input_issue(issue) for issue in issues) or upstream_target:
        return dict(decision, status="FAIL", reason="figure_input_invalid",
                    target=None, hold_for_user=True)
    return decision


def _stage_verdict_issues(stage):
    """读这一阶段的裁决侧车，返回 (hard, soft) 两组 typed issues。

    为什么门禁地板之外还要读它：⑤ 的 `audit_floor` 只按契约/GAP 造一条
    `implementation_fidelity` 摘要，`_gate_decision` 一旦在地板处早返回，
    `RESULT_AUDIT_REPORT.verdict.json` 里的 `figure_spec_scope`（图 spec 量名/分母）
    和 soft claim 就**永远进不了 HIL / 面板** —— 用户看到的是“去某个文件里没通过”。
    这里只补展示与返修清单，不改地板的 status/target（路由仍以地板为准）。
    """
    report = str(stage.get("report") or "").strip()
    if not report:
        return [], []
    path = (REPORTS / report).with_suffix(".verdict.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        return [], []
    rows = [i for i in (data.get("issues") or []) if isinstance(i, dict)]
    hard = [i for i in rows if str(i.get("severity") or "").lower() == "hard"]
    soft = [i for i in rows if str(i.get("severity") or "").lower() != "hard"]
    return hard, soft


def _remember_fix_batch(stage, issues):
    """Keep the original review with this handoff, even when ⑬ has changed its input digest."""
    rows = [dict(issue) for issue in issues
            if isinstance(issue, dict) and str(issue.get("id") or "").strip()]
    review_digest = _input_digest(stage) if rows else ""
    for issue in rows:
        issue["id"] = str(issue["id"]).strip()
        issue["review_digest"] = review_digest
    state["fix_required"] = [issue["id"] for issue in rows]
    state["fix_required_owner"] = stage["id"]
    state["fix_required_issues"] = rows


def _fix_required_issues():
    """Older pending snapshots remember IDs only; strict mode still treats them as required."""
    rows = {issue.get("id"): issue for issue in (state.get("fix_required_issues") or [])
            if isinstance(issue, dict) and isinstance(issue.get("id"), str)}
    return [rows.get(key, {"id": key}) for key in state.get("fix_required") or []]


def _fix_needs_dispositions():
    # 启用内容质量时强制对账。无配置的旧工作区仍可用原有格式；一旦提供处置表也要验。
    return (ROOT / "config/content_quality.json").is_file() or (REPORTS / "FIX_REPORT.json").is_file()


def _clear_fix_batch():
    state["fix_required"] = []
    state["fix_required_owner"] = ""
    state["fix_required_issues"] = []


def _new_fix_batch(prev_ids, decision):
    """当前 issues 是不是**新一批**（与上一轮判词 id 完全不相交）？

    用于把 `RUBRIC_FIX_MAX_ROUNDS` 从「整条链的总轮数」改回「同一批判词的轮数」。
    上一批已全部关闭、本轮是新判词时，给新的 3 轮；否则沿用旧轮数。
    """
    prev = {str(x).strip() for x in (prev_ids or []) if str(x).strip()}
    cur = {str(i.get("id") or "").strip()
           for i in (decision.get("issues") or []) if isinstance(i, dict)}
    cur.discard("")
    return bool(prev and cur and not (prev & cur))


def _demote_new_soft_on_recheck(stage, decision):
    """复评轮只拦「上一轮清单里的问题」和本轮改动直接引入的 hard。

    首轮必须全量扫完所有交付面（见 ⑪ SKILL 的「首轮全量、复评增量」）。复评轮若再
    发现清单外的 soft/claim，说明它属于首轮漏扫的既有项 —— 这不是 ⑬ 修坏了，也不该
    把整链停在这上面：每轮都能找到一个新面，永远收敛不了（实测 R4→R5→R6→R7 四轮）。

    只降 soft/claim；hard 仍拦链（尤其 ⑬ 的改动引入的回归）。判据用 id 是否在上一轮
    `fix_required` 里 —— 所以复评必须沿用原 id，SKILL 与复评提示里都写死了。
    """
    if not isinstance(decision, dict):
        return decision
    sid = str(stage.get("id") or "")
    prior = {str(x).strip() for x in (state.get("fix_required") or []) if str(x).strip()}
    if sid not in _FIX_HANDOFF_JUDGES or not prior:
        return decision
    # 只降级**本门禁自己**交出去的上一批。否则 ⑪ 留下的 id 会让 ⑫ 的首评
    # 把 R-01/W-02 这类自己的 soft 全当“清单外新 soft”降成 advisory ⇒ 直接 PASS，
    # ⑬ 被跳过。轮数 >0 是“复评轮”的机械判据（重试会播种 1）。
    if str(state.get("fix_required_owner") or "") != sid:
        return decision
    if int((state.get("fix_rounds") or {}).get(sid, 0)) <= 0:
        return decision
    if str(decision.get("status") or "").upper() not in {"REVISE_CLAIM", "NEEDS_FIX", "FAIL"}:
        return decision
    issues = [i for i in (decision.get("issues") or []) if isinstance(i, dict)]
    if not issues:
        return decision
    fresh = [i for i in issues
             if str(i.get("severity") or "").lower() == "soft"
             and str(i.get("id") or "").strip() not in prior]
    if not fresh:
        return decision
    kept = [i for i in issues if i not in fresh]
    advisories = list(decision.get("advisories") or [])
    for item in fresh:
        advisories.append(dict(
            item,
            why_not_blocking=str(item.get("why_not_blocking") or
                "复评轮新发现的 soft/claim 项，不在上一轮清单内；按「首轮全量、复评增量」"
                "不拦链，记入下一轮首轮全量扫描")))
    if not kept:
        out = dict(decision, issues=[], status="PASS",
                   reason="only_new_soft_advisories", advisories=advisories)
        out.pop("target", None)
    else:
        out = dict(decision, issues=kept, advisories=advisories)
    log(f"{stage['name']} 复评轮发现 {len(fresh)} 条清单外 soft 判词 ⇒ 降为 advisories"
        f"（首轮全量、复评增量；上一轮未关闭的 {len(kept)} 条/hard 仍拦链）")
    return out


def _read_gate_verdict(stage, *, require_report_verdict=False):
    strict = (ROOT / "config/content_quality.json").exists()
    # 门禁裁决也享受「只有做法要求变了 ⇒ 不重判」那条宽待（与回执同口径）。
    #   背景：侧车记的是"这份裁决是在哪版输入上做的"（`input_digest` = artifacts:instructions）。
    #   而**批量改 SKILL / 规范**会让每个门禁的 instructions 半份都变 ⇒ 侧车一律判"过期" ⇒
    #   每个门禁都会白重判一遍（点「开始全链」之后 ①② 复用、③ 却被拉起重判）。
    #   这与上面那条口径矛盾（"改一个错别字和改一条门禁规则在字节层面一模一样" ⇒
    #   不能因此把贵的阶段拉起来；**事实（artifacts）变了才必须重判**）。
    #   做法：侧车记的 artifacts 半份与当前**相同** ⇒ 拿侧车记的那份 digest 去读它自己
    #   （两边自洽 ⇒ 裁决有效）；artifacts 不同 ⇒ 照旧判过期（正文/报告真变了）。
    _digest = _input_digest(stage)
    _recorded = _read_sidecar_digest(REPORTS / stage["report"])
    if _recorded and _recorded.split(":")[0] == _digest.split(":")[0]:
        _digest = _recorded
    decision = read_verdict(REPORTS / stage["report"], stage["id"], _digest,
                            allow_v2=strict, require_report_verdict=require_report_verdict)
    if strict:
        if decision.get("reason") == "verdict_conflict":
            # 正文裁决行与侧车 JSON 冲突：两侧结论不可信，且侧车的 status/target 是 agent 写的、
            # 未经 enforce 校验 —— 绝不放行（否则可被洗成 REVISE_CLAIM 条件放行或拿非法 target
            # 崩驱动）。统一判 UNVERIFIED 并要求重产一致裁决。
            conflict = decision.get("conflict") or {}
            return {"status": "UNVERIFIED", "reason": "verdict_conflict",
                    "issues": [{"id": "verdict_conflict", "severity": "hard",
                                "evidence": f"报告末尾裁决行={conflict.get('markdown')!r}，"
                                            f"侧车 JSON status={conflict.get('json')!r}；两者必须一致",
                                "fix": "只改其一使其一致（报告末尾裁决行或 .verdict.json 的 status），"
                                       "并保证 v2 侧车含 checks 与 typed issues",
                                "recheck": "重读报告末尾裁决行与侧车 JSON"}]}
        decision = enforce_content(ROOT, stage["id"], decision, [s["id"] for s in STAGES])
    return decision


def _figreview_floor_with_findings(stage, floor):
    """Keep a current, completed upstream finding alongside a mechanical figure failure."""
    try:
        decision = _read_gate_verdict(stage, require_report_verdict=True)
    except (OSError, ValueError) as exc:
        log(f"⑧ 侧车时效无法核对，保留机械检查结果：{exc}")
        return _hold_figreview_input_failure(floor)
    if decision.get("reason") == "structured" and decision.get("status") == "FAIL":
        issues = list(floor.get("issues") or [])
        present = {issue.get("id") for issue in issues if isinstance(issue, dict)}
        for issue in decision.get("issues") or []:
            if issue["severity"] != "hard" or not _figure_input_issue(issue) or issue in issues:
                continue
            key = issue["id"]
            while key in present:
                key = "sidecar-" + key
            issues.append(dict(issue, id=key))
            present.add(key)
        floor = dict(floor, issues=issues)
    return _hold_figreview_input_failure(floor)


@check_coverage.gate(lambda: ROOT)
def _gate_decision(stage):
    if not stage.get("gate"):
        # ② 没有 agent 评审门禁，但创新台账是它自己的硬产物：缺 lens 候选时
        # 当场判 NEEDS_FIX，不能等 ③ 才发现“多视角其实没跑完”。
        if stage["id"] == "analysis":
            floor = _mechanical_floor(stage)
            if floor is not None:
                return floor
        return {"status": "PASS", "reason": "not_gate", "issues": []}
    # 先过机械地板 —— 程序说了算的那几条，与 agent 的裁决分开（见 _mechanical_floor）。
    floor = _mechanical_floor(stage)
    if floor is not None:
        if stage["id"] == "figreview":
            return _figreview_floor_with_findings(stage, floor)
        if stage["id"] == "audit" and floor.get("reason") == "implementation_fidelity_failed":
            # 地板只给一条契约摘要；⑤ 的 typed 裁决里还有图 spec / 措辞两类。
            # 把 hard 放进 issues（面板与 HIL 都渲染），soft 放 advisories
            # （不拦链，但决策卡默认折叠显示）。
            hard, soft = _stage_verdict_issues(stage)
            if hard:
                old = list(floor.get("issues") or [])
                covers_impl = any(str(i.get("category") or "") == "implementation"
                                  for i in hard)
                if covers_impl:
                    # 地板的 details 是逐条 GAP；裁决 issue 是汇总句。两者拼起来：
                    # 面板显示裁决的完整 fix/evidence，展开后仍能逐条看 7 条。
                    details = next((i.get("details") for i in old
                                    if isinstance(i, dict) and i.get("details")), None)
                    if details:
                        hard = [dict(i, details=details)
                                if str(i.get("id") or "").startswith("implementation_fidelity")
                                else i for i in hard]
                merged = hard if covers_impl else old + hard
                floor = dict(floor, issues=merged, floor_issues=old)
                if soft:
                    floor["advisories"] = soft
            elif soft:
                floor = dict(floor, advisories=soft)
        return _enforce_zone_floor_guard(stage["id"], floor)
    decision = _read_gate_verdict(stage)
    decision = _demote_new_soft_on_recheck(stage, decision)
    if stage["id"] == "figreview":
        decision = _hold_figreview_input_failure(decision)
    return _enforce_zone_floor_guard(stage["id"], decision)


def gate_result(stage):
    decision = _gate_decision(stage)
    status = decision["status"]
    if status in {"PASS", "APPROVED", "CLEAN"}:
        return "ok"
    # A claim correction is an explicit conditional handoff to writing, not a numerical failure.
    # 可达路径：门禁的必查项里有**不在 `RESULT_CHECK_CATEGORY` 反推表**里的那几条
    #   （audit 的 `claim_scope`、cross 的 `narrative_consistency`、
    #   verify 的 `content_coverage` / `narrative_consistency`），审查者把它们填成
    #   category=claim，且**全部**未解决项都是 claim 时，`enforce` 才判 REVISE_CLAIM。
    #   rubric 走 `_rubric_route`，只会给 PASS / NEEDS_FIX，不会给出这个状态 ⇒
    #   非门禁与 rubric 都不受影响。
    #   这里不能写死 `and stage["id"] == "audit"` —— 那是只有 audit 有这条通道的年代
    #   留下的，`cross` 加进来时不跟着改 ⇒ **⑪ 的纯 claim
    #   判词就根本走不到 `claim_revision`**，落进下面 `verdict not in {...}` 的通用分支
    #   当场 `_halt` 转黄灯（⑪ 一直判失败的成因有一半是这个）。
    #   所以不再列举阶段名：能产出 REVISE_CLAIM 的只有上面那三条必查项，
    #     而 `enforce` 已经保证"没有具体 failed 检查就不许挂这个状态"。
    if status == "REVISE_CLAIM":
        return "claim_revision"
    return status


# 门禁「**没跑完**」而不是「判你不合格」时的 reason。这类裁决里没有可执行的修法 ——
# 它们说的是「裁决侧车缺了 / 格式错了 / 根本没报告」，而那是**门禁自己**该交的东西。
PROTOCOL_REASONS = {"no_report", "verdict_malformed", "verdict_conflict", "verdict_stale",
                    "conflicting_verdict", "missing_verdict"}
# ⑮ 的协议失败：可以自动重跑 ⑮ 自己，不转黄灯。与 PROTOCOL_REASONS 分开 ——
#   verdict_stale 是「按旧判据/旧正文写的裁决」，重跑一次也要真正重判，不享受
#   「只补侧车」的增量语义。
VERIFY_PROTOCOL_RETRY_REASONS = {"no_report", "verdict_malformed", "verdict_conflict",
                                 "conflicting_verdict", "missing_verdict"}

# 机械地板失败 = 程序判的“材料没交齐/没过”，不是门禁已经做完了一次内容评审。
# 这类失败后的「再试一次」必须按**首评**跑，不能按复评增量：
# 上一轮根本没有可复核的完整裁决，按复评浅查会把新 soft 全降成 advisory 而假 PASS。
_MECHANICAL_FLOOR_REASONS = {
    "result_contract_failed",
    "publication_check_failed", "figure_evidence_failed", "delivery_manifest_incomplete",
    "check_coverage_unverified", "problem_contract_unverified", "figure_input_invalid",
    "claim_quality_failed", "claim_quality_unverified",
    # 其余机械地板：名单按「_mechanical_floor 可能返回的 reason」补齐，
    # 否则 cross/rubric 的台账/题意/问题契约失败会被当复评，retry 种 fix_required。
    "innovation_ledger_failed", "task_contract_failed",
    "figure_lock_failed", "figure_spec_claims_failed",
    "problem_contract_", "implementation_", "mathproof_contract_rows_missing",
}
# 这两种 hold 没有「上一轮完整风味裁决」可复评：⑫ 上一轮要么看到越界类别、
#   要么看到 fatal 版式项，都不是可增量复核的清单。点「再试一次」必须按首评重跑。
_NO_RECHECK_REASONS = {"prior_gate_miss_requires_human", "fatal_downstream_requires_human"}


def _is_recheckable_failure(p):
    """黄灯里的失败是否有“上一轮完整内容裁决”可复评？

    只有 `kind=failure`、技术状态不是 unverified/failed/interrupted、且原因不是协议/机械
    地板失败的，才算。普通超时（overtime）有单独的强制重跑路径，不走这里。
    """
    if not isinstance(p, dict) or p.get("kind") != "failure":
        return False
    # 内容门禁判否统一用 `blocked`（见 `_halt(... "blocked", kind="failure")`）；
    # unverified / failed / interrupted / stale / paused 都不是“已完成的内容评审”。
    if str(p.get("status") or "").lower() != "blocked":
        return False
    reason = str(p.get("reason") or "")
    bad = set(PROTOCOL_REASONS) | _MECHANICAL_FLOOR_REASONS | _NO_RECHECK_REASONS
    return not any(r in reason for r in bad)


def _fold_in_deferred_advisories(hints, stage, target, sid):
    """把门禁的**延后建议**按去向折进各阶段的 `hints`，返回实际投递的条数。

    为什么需要它：`run_all` 那条投递的条件是
    `any(s["id"] == dest for s in STAGES[index + 1:])` —— **只发下游**。
    而 advisory 的正当去处**多数在上游**：`claim`→write、`presentation`→format、
    `diagram`→drawio（对 rubric 都是上游）；`constraint_model`→analysis（对 review 也是上游）。
    否则这个机制只有面板可见、从不落地：一条明写
    「会改变论文报出的不确定性」的建议就这么躺着，没有任何阶段会去执行它。

    回退**正是被指的那个阶段唯一会再跑一次的时机**，所以在这里补上：**从 `target` 到链尾**
    每个待重跑的阶段（上界若写成门禁 `sid`，format/verify/demo 排在门禁之后就会漏发），把它名下的建议接在自己的返修回执后面。
    """
    try:
        dec = _gate_decision(stage)
    except Exception:
        return 0
    lo = STAGE_IDX[target]          # 上界**不是** sid —— 见本函数上方注释：
    sent = 0
    for s in STAGES[lo:]:           # 门禁之后还会重跑的阶段（format/verify/demo）也要发到

        mine = [a for a in (dec.get("advisories") or [])
                if CONTENT_TARGETS.get(a.get("category"), "write") == s["id"]]
        # 去掉**已经投过**的那些：`run_all` 的 `by_target`
        #   在**决策那一刻**就往 `hints[dest]` 追加过同一批建议（它管"目标阶段排在门禁之后"
        #   的那些），而这里回退时又追加一遍 ⇒ 同一个 `hints[dest]` 里同一句话出现两次，
        #   agent 会当成两条要求逐条处置。判据用文本包含（`_adv_text` 带 id，够唯一）。
        _have = str(hints.get(s["id"], ""))
        mine = [a for a in mine if _adv_text(a) not in _have]
        if not mine:
            continue
        # 与 `run_all` 那条投递同款：**按 severity 分两段**（见 `_adv_is_must`）——
        #   一律写「按成本决定是否落实」的话，会把降级下来的 hard/must 项说成可选。
        musts = [a for a in mine if _adv_is_must(a)]
        opts = [a for a in mine if not _adv_is_must(a)]
        segs = []
        if musts:
            segs.append(f"前序门禁**必做**的延后项（{len(musts)} 条，必须落实）："
                        + "；".join(_adv_text(a) for a in musts))
        if opts:
            segs.append(f"前序门禁可选建议（{len(opts)} 条，可核查、按成本决定是否落实并说明）："
                        + "；".join(_adv_text(a) for a in opts))
        hints[s["id"]] = (str(hints.get(s["id"], "")) + "\n" + "\n".join(segs)).strip()
        sent += len(mine)
    if sent:
        log(f"  ↪ [{sid}] 的 {sent} 条延后建议已随回执交给回退路径上的阶段")
    return sent


def _has_actionable_feedback(decision):
    """这份裁决是不是一份**能给回退目标执行的**返修回执？

    为什么必须分：回退到某阶段时，驱动把失败门禁的裁决当「返修回执」投给回退目标
      （`_apply_decision` 的 rollback 分支）。但门禁**执行失败**时（没写出报告、裁决侧车
      格式错），它的裁决是 `UNVERIFIED`、`stage/target` 都是 None，issues 里只有一条
      「去补 `.verdict.json`」—— **那是门禁自己的产物**。把它投给 `analysis` 的后果：
      于是 analysis 跑去追 `reports/MODELING_REVIEW_REPORT.verdict.json`（4review 的东西），
      拿着一条与本阶段无关、也无法执行的指令干活，最后整段失败。
    """
    if not decision:
        return False
    if decision.get("reason") == "verdict_stale":
        # 过期裁决的 findings **可能**照样是有效回执：被审的正文没动过时，它们指的就是
        # 现在这份报告里真实存在的文字（变的只是做法要求/判据）。那种情况下对上游来说
        # 这就是一份普通返修回执，不能说成"门禁没跑完"。
        return bool(decision.get("stale_issues")) and not (
            (decision.get("stale_digest") or {}).get("artifacts_changed"))
    if not decision.get("issues"):
        return False
    return decision.get("reason") not in PROTOCOL_REASONS


def _save_feedback(stage, target=None):
    """把门禁的回执落盘，并在同一个目录里记下**路由**（这份回执要求谁返修）。

    为什么连路由一起写：`round_hint` / `state["hint_src"]` / `seed_hints` **全是内存态** ——
      驱动一旦在返修中途被杀（真实发生过：⑤ 判 NEEDS_FIX(6 条) → 托管自动回退 ④ →
      ④ 跑到一半驱动被杀），重启后提示就没了，被退回来的阶段会被当成**普通重跑**：
      它照样跑、门禁照样重判，但它**不知道上一轮被点名的 6 条是什么** ⇒ 大概率原样再犯、白烧一轮。
      把 target 写进 `route.json` 之后，这一条就能从盘上认回来（见 `_recovered_repair_hint`）。
    `target` 缺省 None（调用方没给路由时）：那样只记 `judge`，认回那条路会跳过它 —— 宁可少借，不可借错。
    """
    folder = LOG_DIR / "quality" / "feedback" / (state["run_id"] or "manual") / uuid.uuid4().hex[:8]
    folder.mkdir(parents=True, exist_ok=True)
    # 回退端点紧跟着就会把它记进 `state["hint_src"]`（见那里的注释）—— 交回那条路要用。
    state["_last_feedback_folder"] = str(folder.relative_to(ROOT))
    # Include machine-detected failures even if the model's report said PASS.
    decision = _gate_decision(stage)
    # 过期裁决投给回退目标时要**当成普通回执**写下去：上游读的是 `issues`，
    #   而过期裁决的 issues 是空的（findings 在 `stale_issues` 里、不参与路由）。
    #   被审正文没动过时那批 findings 就是真回执 —— 照原样转过去，别让上游拿到一份空壳。
    if decision.get("reason") == "verdict_stale" and _has_actionable_feedback(decision):
        decision = dict(decision, issues=decision["stale_issues"],
                        reason="content_repair_required")
    atomic_json(folder / "gate_decision.json", decision)
    # 路由：这份回执**要求谁**返修（重启后靠它把提示认回来）。缺 target 就留空 ——
    #   认回那条路只认有 target 的条目（宁可少借，不可借错）。
    #
    # **必须写在 `feedback/` 之外**（这里选 `runtime/quality/routes/<run>/<uid>.json`）：
    #   `receipt_ledger._receipts()` 是 `feedback/*/*/*.json` 无差别 glob（它的 docstring 说
    #   只要"带 issues 的回执"，实现里没有这个过滤），而 `receipt_ledger_issues()` 会拿
    #   **mtime 最新的那一个**当"最近一次回执"去和台账声明比对。把这个文件放进同一个目录
    #   （它必然比 `gate_decision.json` 新）⇒ ②建模设计收尾的台账自检**必然**报
    #   "receipt 指错了"并当场硬挂 —— 一条因为"多写了一个文件"而废掉整条链的坑。
    #   目录名与 uid 刻意和回执目录**同名**，认回时据此还原出回执目录（见 `_recovered_repair_hint`）。
    atomic_json(LOG_DIR / "quality" / "routes" / folder.parent.name / (folder.name + ".json"),
                {"judge": stage["id"], "target": str(target or ""),
                 "run_id": state.get("run_id") or "",
                 "at": datetime.now().isoformat(timespec="seconds")})
    for p in (REPORTS / stage["report"], HANDBACK):
        if p.is_file():
            shutil.copy2(p, folder / p.name)
    # 投递即出队：交回单拷进 feedback 目录之后，从 `reports/` 移除。
    #
    #   泄漏是真的会发生的：⑦ 写完交回单停下等决策；选了「只重做图」，
    #   那条动作**没有走 `_redo_from`** → 连带跳过了它的清理 → 交回单留在盘上 →
    #   链条从 ① 重走，走到 ③ 时 `check_handback` 看到它 —— `target: code`（下标 3）
    #   在 ③（下标 2）看来是**下游**，不构成「前序返修」→ 判无效 → **搬进 cache**。
    #   于是 ④ 真正开跑时清单已不在 `reports/`，而提示还让它去那儿读 —— **投递失败**。
    #
    #   `_redo_from` **也会**清它（它清的理由不同：黄灯要跟着灭）。所以这一句在
    #   正常回退路径上是**冗余**的（把那句拿掉测试照样绿）。
    #   留着它是因为**投递**才是语义上的"消息已送达"时刻：将来再有谁写出一条绕过
    #   `_redo_from` 的回退路径，交回单也不会再泄漏到下游去。
    hb = HANDBACK.is_file()
    if hb:
        HANDBACK.unlink(missing_ok=True)
    _record_quality(stage, "repair_requested", "保留返修证据", feedback=str(folder.relative_to(ROOT)))
    if _has_actionable_feedback(decision):
        return f"先读取 {folder} 中的返修回执，按具体问题修复并说明复验结果。保留正确内容。"
    # 交回那条路：被交回的阶段**不是门禁** ⇒ 它自己的"裁决"是空壳
    #   （`_gate_decision` 返回 `not_gate` / issues 为空）⇒ `_has_actionable_feedback` 必然
    #   False ⇒ 会落进下面那条「没有跑完…仅供排查…与本阶段无关」的模板，而那份交回单
    #   **正是**本轮要执行的返修单 —— **提示词是反的**。全靠 ④ 自己没听（它照样去读了
    #   交回单）才没出事。这里必须把它说正。
    if hb:
        return (f"下游「{stage.get('name') or stage['id']}」上一轮按 SKILL **交回上游**："
                f"它修不了的那批问题在 {folder}（`HANDBACK_REQUEST.md` 就是清单，"
                f"同目录还有它自己的报告）。**那份清单就是本轮要执行的返修单**，"
                f"逐条执行并说明复验结果；清单之外的正确产物直接复用，别顺手重写。")
    # 门禁没跑完 → 如实说清，别把「它自己缺产物」伪装成「你错了」。
    return (f"⚠️ 上游门禁「{stage['id']}」这次**没有跑完**（它自己的产物缺失或裁决未生成），"
            f"不是它判你不合格。它的原始输出留在 {folder}，**仅供排查**，"
            f"里面那条修法是针对门禁自己产物的，与本阶段无关。"
            "你按本阶段 SKILL 的自检清单重做并交齐产物即可，不要去补别的阶段的产物。")


def _unsettled_feedback(sid):
    """这一阶段**还没有结清**的那份门禁回执（每个判官只认最新的一条路由）；没有返回 None。

    返回 `(判官, 回执目录的相对路径, 裁决 dict)` 或 None。

    **两个消费者共用这一份判据**：提示词（`_recovered_repair_hint`）与面板角标
      （`_restore_issues_by_stage`）—— 各写一套的话，迟早出现"提示词说欠返修、面板说干净"
      这种自相矛盾，而人只看得到面板那一半。

    三条边界（缺一不可）：
      · **只认门禁的裁决** —— 非门禁的"裁决"是空壳（`gate` 为空），它的路由一律不看；
      · **回执与路由都还在盘上** —— 换题轮转会把 `feedback/` 整份搬进 cache，而 `routes/`
        不跟着走（路由档在 `runtime/quality/routes/`，不在 `feedback/` 里，理由见 `_save_feedback`）；
      · **该阶段手上没有回执记录** —— `invalidate()` 是 **pop** ⇒ 记录没了 = 退活还没交付；
        有记录 = 这一轮交付过（或它本就会被复用/接管），**不能拿旧回执压它**。
        这一条同时就是"用掉就失效"，不需要额外状态；而且它是把那五条**复用近路**一起让开的
        唯一办法 —— `run_stage` 里豁免/回执复用/stale-instr/taken-over/读题**共同前置都是
        `not round_hint`**，非空提示一给，它们全部失效。最要命的是 taken-over：⑨论文撰写/⑬返修
        被 ⑭排版 改过 `paper/` 之后回执**必然**对不上（那正是 taken-over 存在的理由），
        按"对不上"判就会把整篇论文重新拉起来跑。
        判据只认"记录在不在"，不要去挑记录里的字段：`StageReceipts.save` 存的是
        `inputs`/`outputs`，而 `_save_receipt` 存的是拆开的 `artifacts`/`instructions`，
        挑字段会漏掉一半回执。
      · **同一判官只认最新路由** —— 一个判官后来改判给 `code`，它旧的 `drawio` 路由就作废；
        否则重启会把 ⑧ 已经修完的 7 条旧判据重新挂到 ⑦ 头上（见 前端角标）。
      另外：人工「接受并披露」过的直接跳过 —— 那是人的显式决定，优先级高于一份旧回执。

    **只读** `runtime/quality/`，**一个字节都不往 `reports/` 写** —— 往 `reports/` 放交回单
      正是"交回单泄漏到下游"那类坑的入口（一个留在盘上的 `HANDBACK_REQUEST.md` 会被下游阶段
      读到并误认成"给我的返修单"，见 `_save_feedback` 里"投递即出队"那段）。
    """
    if sid not in STAGE_IDX:
        return None
    base = LOG_DIR / "quality" / "routes"
    if not base.is_dir():
        return None
    fb_base = LOG_DIR / "quality" / "feedback"
    # Only the **latest route of each judge** counts.  A judge may have an
    # older route to drawio and a newer one to code (or vice versa); selecting
    # per target would resurrect the stale one and show ⑧'s old findings on
    # ⑦'s panel after a restart.  If the newest route has no feedback folder,
    # treat that judge as having no unsettled receipt -- do not fall back to
    # an older route.
    latest_by_judge: dict[str, tuple[float, Path, dict]] = {}
    for route in base.glob("*/*.json"):
        try:
            d = json.loads(route.read_text(encoding="utf-8-sig"))
            key = route.stat().st_mtime
        except (OSError, ValueError):
            continue
        judge = str(d.get("judge") or "") if isinstance(d, dict) else ""
        # 不能写 `STAGES[STAGE_IDX[judge]]`：回归用例会把 STAGES 截短（例如只留
        #   ①/②/④/⑨），而 `STAGE_IDX` 仍是**全局 17 阶段**的下标 —— 一个 judge=audit
        #   的旧路由会让 STAGES[5] 越界，整个驱动记成「IndexError」黄灯。
        judge_stage = next((s for s in STAGES if s["id"] == judge), None)
        if judge_stage is None or not judge_stage.get("gate"):
            continue                                   # 边界①：只认门禁的裁决
        previous = latest_by_judge.get(judge)
        if previous is None or key > previous[0]:
            latest_by_judge[judge] = (key, route, d)
    best = None
    for key, route, d in latest_by_judge.values():
        if str(d.get("target") or "") != sid:
            continue
        if not (fb_base / route.parent.name / route.stem).is_dir():
            continue                                   # 回执被轮转搬走/清理掉了
        if best is None or key > best[0]:
            best = (key, route, str(d.get("judge") or ""))
    if best is None:
        return None
    # 同 `judge` 那条：`STAGES` 可能被回归/裁剪成短链，不能用全局 STAGE_IDX 去索引。
    sid_stage = next((s for s in STAGES if s["id"] == sid), None)
    if sid_stage is None or _waived(sid, sid_stage):
        return None
    # 边界②：`invalidate()` 是 pop ⇒ "记录不在"才是"退活还没交付"
    #   （attest 不必单独挡：认证会把 `manual` 标记写进**回执**里 ⇒ 落在这一条上 ✓）
    if _receipt_store().records.get(sid):
        return None
    folder = LOG_DIR / "quality" / "feedback" / best[1].parent.name / best[1].stem
    try:
        decision = json.loads((folder / "gate_decision.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        decision = {}
    return (best[2], folder.relative_to(ROOT), decision if isinstance(decision, dict) else {})


def _recovered_repair_hint(sid):
    """重启之后，把"这一阶段还欠一次返修"从**盘上**认回成提示词；认不出返回 None。

    为什么需要它：返修提示（`round_hint` / `state["hint_src"]` / `state["seed_hints"]`）
      全是**内存态**。返修中途被杀时：⑤ 结果可信度审计 判 NEEDS_FIX（6 条）→
      托管自动回退 ④编码计算 → ④ 跑到一半**驱动被阶段 agent 误杀** ⇒ 重启后提示没了，
      ④ 会被当成一次**普通重跑**：它照样跑、⑤ 照样重判，但它不知道上一轮
      被点名的 6 条是什么 ⇒ 大概率原样再犯、白烧一整轮。
    判据见 `_unsettled_feedback`（与面板角标**同一份**）。
    """
    found = _unsettled_feedback(sid)
    if not found:
        return None
    judge, folder, _decision = found
    log(f"♻️ [{sid}] 从盘上认回一份**未结清的返修回执**（判官 {judge}）——"
        f"重启把内存里的提示弄丢了，这份不会丢")
    return (f"盘上有一份**未结清的返修回执**（判官 {judge}）：先读 {folder} 里的 `gate_decision.json`，"
            f"**逐条核对**其中每一处是否已在当前产物里落实 —— 已落实的在报告里说明（并给出复验证据），"
            f"未落实的按它修。保留正确内容，只动清单内。"
            f"若那份回执与当前产物完全不符、或你上一轮已经处理过：**说明白即可**，"
            f"不要为了对上它去改本来正确的东西。")


# 判词留档的落盘点（📝 浮层的"最终判词"段；见 state["verdict_by_stage"] 的注释）。
VERDICT_LOG_REL = "runtime/quality/verdict_by_stage.json"


def _save_verdicts():
    try:
        atomic_json(ROOT / VERDICT_LOG_REL, dict(state.get("verdict_by_stage") or {}))
    except OSError as exc:
        # 留档写不动最坏的后果只是"重启后看不到" —— 不该拖停整条链，记一行继续。
        log(f"⚠️ 判词留档写盘失败（只影响重启后的显示）：{exc}")


def _gate_stage_ids():
    """有门禁的阶段 id —— 判词只属于它们。

    非门禁阶段没有"裁决"这回事：`_gate_decision` 对它们返回 `PASS / not_gate`，
    那只是流程占位，不是审查结论。旧代码把这份占位也记进了 `verdict_by_stage`，
    于是 ⑯ 交互Demo 这种链尾非门禁阶段在 📝 里长出一句"最终判词：已通过"。
    """
    return {s["id"] for s in STAGES if s.get("gate")}


def _note_verdict(sid, entry):
    """记录某**门禁**阶段最后一次裁决（内存 + 落盘）。

    非门禁阶段调用 = 清掉旧占位，不产生新判词（见 `_gate_stage_ids`）。
    """
    if sid not in _gate_stage_ids():
        if state.get("verdict_by_stage", {}).pop(sid, None) is not None:
            _save_verdicts()
        return
    state.setdefault("verdict_by_stage", {})[sid] = entry
    _save_verdicts()


def _restore_verdicts_by_stage():
    """启动时把判词留档读回内存（面板 📝 的"最终判词"段）。

    读的是**自己落的档**、不从回执反推（对照 `_restore_issues_by_stage`）：
    这个功能的口径是"面板显示过什么就留什么——过没过都记"，而回执只在"判了要返修"
    时才存在，**干净通过的裁决在回执体系里根本没有对应文件**，反推不出来。
    只读 + 只写内存，没有文件副作用，可以放模块级。
    """
    try:
        data = json.loads((ROOT / VERDICT_LOG_REL).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return
    if isinstance(data, dict):
        gates = _gate_stage_ids()
        cleaned = {str(k): v for k, v in data.items()
                   if str(k) in gates and isinstance(v, dict)}
        state["verdict_by_stage"] = cleaned
        if cleaned != data:
            # 非门禁阶段的 `PASS/not_gate` 占位不留在留档里 —— 启动时顺手清盘，
            # 否则面板里那句"最终判词"会一直留着。
            _save_verdicts()


def _restore_issues_by_stage():
    """启动时从**盘上**把那批"未结清的门禁判据"填回 `state["issues_by_stage"]`（面板上的 📝 角标）。

    为什么必须反推：`issues_by_stage` 是**内存态**（门禁没过时写、过了就 pop），而那份回执
      **在盘上**。驱动在返修中途被杀（返修中途被杀：⑤ 判 NEEDS_FIX(6 条) → 回退 ④ → 驱动被杀）
      之后重启，面板上那个 📝 角标与点开的判词会**整批消失** —— 人看到的是一排干净的阶段，
      实际上有一关判了 6 条、活还没干完。
      与 `_restore_stale_instr` 同一范式、同一个理由：**重启不该抹掉"还有活没干完"这个事实**。
    判据与提示词**共用** `_unsettled_feedback`（见那里的三条边界）。
    只读 + 只写内存，没有文件副作用 ⇒ 可以放模块级（不像 `_recover_pending_markers` 会搬文件）。
    """
    for stage in STAGES:
        found = _unsettled_feedback(stage["id"])
        if not found:
            continue
        judge, _folder, decision = found
        issues = [i for i in (decision.get("issues") or []) if isinstance(i, dict)]
        if not issues:
            continue
        state["issues_by_stage"][stage["id"]] = issues
        log(f"♻️ [{stage['id']}] 重启后从盘上恢复 {len(issues)} 条未解决判据（判官 {judge}）"
            f"—— 面板上那个 📝 角标不该因为重启就消失")


def _write_revision_diff(sid, before_path):
    """返修跑完后，把「改前 / 改后」两版报告 diff 成一页，落到 reports/_REVISION_DIFF.md。

    为什么要有它：返修最典型的坏法不是"没改对"，而是**改 A 时顺手弄坏了本来正确的 B**。
    评审回执里虽然写了「可放行部分／保留，勿重写」，但那是散文——下一轮评审得重读整份报告
    才可能发现越界改动，极容易漏。这里把两版逐行对比**落成一页**，门禁和人工都能直接看到
    「清单外的改动」在哪，也正好配合 `_references/stage_discipline.md` 第五节的
    「返修只动清单内」纪律（agent 自证 + 驱动留证）。
    """
    stage = next((s for s in STAGES if s["id"] == sid), None)
    if stage is None or str(stage["report"]).startswith("paper"):
        return
    rep = stage["report"]
    cur, before = REPORTS / rep, Path(before_path)
    if not (cur.is_file() and before.is_file()):
        return
    import difflib
    a = before.read_text(encoding="utf-8", errors="replace").splitlines()
    b = cur.read_text(encoding="utf-8", errors="replace").splitlines()
    diff = list(difflib.unified_diff(a, b, fromfile=rep + "（返修前）",
                                     tofile=rep + "（返修后）", lineterm="", n=2))
    added = sum(1 for x in diff if x.startswith("+") and not x.startswith("+++"))
    removed = sum(1 for x in diff if x.startswith("-") and not x.startswith("---"))
    head = [
        "# 返修改动对照（" + sid + "）", "",
        "- 改动：**+" + str(added) + " / -" + str(removed) + " 行**（原报告 " + str(len(a)) + " 行）",
        "- **逐行确认每一处改动都能对应到上一轮回执的某一条**；出现回执清单**之外**的改动，",
        "  就是「修 A 坏 B」的候选，必须回退或在本轮说明理由。",
        "- 上一轮回执（含「可放行部分／保留，勿重写」清单）见 runtime/quality/feedback/ 下对应目录。",
        "", "```diff",
    ]
    (REPORTS / "_REVISION_DIFF.md").write_text(
        chr(10).join(head + diff + ["```", ""]), encoding="utf-8")
    log(f"{sid}: 已生成返修改动对照 reports/_REVISION_DIFF.md（+{added}/-{removed} 行）")


_FILE_IN_TEXT_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_./-]*\.(?:md|tex|py|json|xlsx|csv)")
# 判词里对被审文字的**引用形态**：直角引号、行内代码、加粗。三种都当"原句"候选。
_QUOTED_RE = re.compile(r"[「『]([^」』\n]{6,160})[」』]|`([^`\n]{6,160})`|\*\*([^*\n]{6,160})\*\*")


def _locate_targets(*texts, limit=4):
    """从判词文本里**定位要改哪儿**：候选文件 → 在其中搜引用的原句 → 给出 文件:行。

    为什么要它：黄灯上原本只有「我已手工修好」一个按钮，
      而判词说的是「§8 第 5 条的 Δr 分句」「§5.6 的 (v) 行」这类**章节坐标** ——
      人拿到手得去 1700+ 行的报告里自己找。所以把位置机械地算出来。

    判词通常**同时含两样东西**：文件路径（`reports/RESULTS_REPORT.md`）与
    **引用的原句**（「Δr 口径（网格，V10）」）。拿后者在前者里搜，命中即给行号 ——
    这是纯文本检索，不猜语义，找不到就老实返回空（前端会显示「未定位到，请手工检索」）。
    """
    text = "\n".join(str(t or "") for t in texts)
    files = []
    for m in _FILE_IN_TEXT_RE.finditer(text):
        cand = m.group(0).lstrip("./")
        if cand not in files and (ROOT / cand).is_file():
            files.append(cand)
        if len(files) >= limit:
            break
    quoted = []
    for m in _QUOTED_RE.finditer(text):
        s = (m.group(1) or m.group(2) or m.group(3) or "").strip()
        s = re.sub(r"\*+", "", s)                    # 去掉加粗星号再搜
        if len(s) >= 6 and s not in quoted and not s.endswith((".md", ".py", ".json")):
            quoted.append(s)
    out = []
    for rel in files:
        try:
            lines = (ROOT / rel).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        # 取**最具体**的那处命中，不是第一处：判词里既有
        #   「**Δr 口径**（网格，V10）」（长、全文只此一处）也有「**不动任何数值**」
        #   （短、通用、文件前部就命中）—— 取第一个会把位置指到无关的行上去。
        #   判据取「引文最长者胜」（越长越具体），并列时取靠前的行。
        # 判词常要求改**多处**（例如写着「两处定点文字修改」）→ 每个文件报最多 4 处。
        # 滤掉短引文：`不动任何数值` 这类只有 6 个字的通用短语会命中文件随便一处，
        # 而真正要改的那句（`**Δr 口径**（网格，V10）`、`比 3analysis §17.2 …`）都长得多。
        # 匹配前两边都要归一化：判词引的常是**加粗**或**行内代码**里的原句
        #   （`**Δr 口径**（网格，V10）`、`` `主指标` ``…），而报告里那行**带着标记**。
        #   只去引文一侧的标记 = 粗体引文永远匹配不上（⑤ 那条判词引的正是带 `**` 的
        #   句子，只归一化一侧就会一处都定位不到）。展示的上下文仍用**原文**，不动它。
        norm = lambda s: re.sub(r"[*`]", "", s)          # noqa: E731
        hits = []
        for q in quoted[:24]:
            if len(q) < 12:
                continue
            nq = norm(q)
            at = next((i for i, ln in enumerate(lines, 1) if nq in norm(ln)), None)
            if at is not None:
                hits.append((len(q), at, q))
        # 引文越长越具体 → 排前面；**并列时取靠前的行**（`reverse=True` 会把行号也倒过来，
        # 否则会指到后一处 —— 同一个引文在报告里出现两次时，先出现的那处才是
        # 判词在说的那处）。
        hits.sort(key=lambda x: (-x[0], x[1]))
        seen_lines = set()
        for _, hit, q in hits:
            if hit in seen_lines:
                continue
            seen_lines.add(hit)
            # 连**上下文一起给**：只给行号，人还得自己去第 971 行数 —— 与"找不到位置"没差。
            lo, hi = max(1, hit - 3), min(len(lines), hit + 3)
            out.append({"file": rel, "line": hit, "snippet": lines[hit - 1].strip()[:110],
                        "matched": q[:60],
                        "context": [{"n": i, "text": lines[i - 1][:150], "hit": i == hit}
                                    for i in range(lo, hi + 1)]})
            if len(out) >= limit:
                break
        if len(out) >= limit:
            break
    return out


def _protocol_repair(decision, report_path, stage=None):
    """只在"报告本体已写好、只是没给出合法 v2 侧车"时允许只补侧车。

    其它协议失败（引文不实、必查项缺失、issue 结构错、md/json 冲突、身份/摘要不符）一律整段重审——
    宁可多花时间，也不让"只补一张格式合法的侧车"把上一轮的错误结论洗成通过。
    """
    reason = str(decision.get("reason") or "")
    if reason != "verdict_malformed":
        return False
    report = Path(report_path)
    if not report.is_file():
        return False
    # 「文件存在」不等于「报告本体已写好」：§6.1 骨架会把裁决词写成（待填），
    #   这时只补侧车 = 把未审报告洗成合法裁决。
    try:
        text = report.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    if "（待填）" in text:
        return False
    # 没有本阶段的成品结构（裁决段/结论段）就不是「报告本体已写好」；
    #   不能只看文件是否存在，半截报告会被补侧车洗成合法裁决。
    if not any(marker in text for marker in ("整题门禁裁决", "整题结论", "## 结论")):
        return False
    if stage is not None and _looks_like_a_skeleton(stage):
        return False
    evidence = " ".join(str(i.get("evidence") or "") for i in (decision.get("issues") or [])
                        if isinstance(i, dict))
    return "需要 version 2 结构化裁决" in evidence


def _verdict_repair_hint(decision):
    issues = decision.get("issues") or []
    detail = str(issues[0].get("evidence") or "")[:300] if issues and isinstance(issues[0], dict) else ""
    return ("报告本体已写好，只是缺少合法的 v2 裁决侧车：**只补写 reports/<REPORT>.verdict.json**"
            "（schema_version=2 + stage + input_digest 原样 + status + issues + checks），"
            "不要改动报告本体、不要重做审查。问题：" + (detail or str(decision.get("reason") or "")))


def _protocol_retry_hint(decision, report_path, stage=None):
    """协议失败后的重跑提示：按失败类型给**最小且安全**的动作。

    只有「报告本体已在盘上、只是侧车缺/坏或两边冲突」才允许不重做审查；
    没报告、裁决过期（正文/判据变了）都必须重判 —— 否则一份按旧事实写的 PASS
    会被提示词洗成当前版本的有效裁决。
    """
    reason = str(decision.get("reason") or "")
    if _protocol_repair(decision, report_path, stage):
        return _verdict_repair_hint(decision)
    if reason == "no_report":
        return ("上一轮没有写出报告：重新检查当前被审对象并写出报告与裁决；"
                "不要只补一份空报告/空侧车，也不要假定上一轮已经审完。")
    if reason in {"verdict_conflict", "conflicting_verdict"}:
        return ("报告与裁决侧车已被暂存，不能只改一边：按当前被审对象重新审查并重出"
                "一份一致的裁决；不得沿用上一轮 findings。")
    if reason in {"verdict_malformed", "missing_verdict"}:
        return ("报告/裁决不可轻修（证据锚点不实、必查项缺失或报告仍是骨架）："
                "按当前被审对象重新审查并重出裁决；不得只补侧车或沿用旧结论。")
    if reason == "verdict_stale":
        if (decision.get("stale_digest") or {}).get("artifacts_changed"):
            return ("上一轮裁决按旧正文写成，且被审对象已经变化：必须在新正文上重新审查，"
                    "不得沿用旧 findings；可以复用工具/探针，但结论要按当前版本重出。")
        return ("上一轮裁决按旧判据写成，正文未变：可复用 findings，但必须按当前判据"
                "重新出裁决并更新 input_digest，不得只改侧车状态。")
    return ("上一轮未获得有效裁决：按当前被审对象重新检查并出裁决；"
            "不能假定上一轮已经审完，也不能只补回执。")


def _adv_is_must(adv):
    """这条**延后建议**是不是必做的？

    必须有这个判据：`_rubric_route` 会把「目标阶段排在门禁
      **之后**」的**硬项**降级进 `advisories` —— 它们此刻确实修不了（那个阶段还没跑），
      放行并留痕是对的。但这样一来 `advisories` 里就**混着两种完全不同的东西**：
        · `tier: optional` 的真·可选项；
        · `severity: hard` / `tier: must` 的**必做项**。
      ⑫ 那一轮的实际情形：13 条里有 **RB-6、RB-19 两条是 hard+must** ——
      「figures/fig_roadmap.content.json 里那 10 处含内部词的图内文字」（内部词泄漏进图，
      评委直接看得见）与「交付 PDF 在标题层认不出稳健性检验模块」（官方四大项之一）。
      而投递文案统一写着「可选建议、按成本决定是否落实」⇒ 把两条红线级要求说成了可以不做。
      降级时 `tier`/`severity` 被原样保留（`dict(i, deferred=True)`）⇒ 这里判得出来。
    """
    if str(adv.get("tier") or "").strip().lower() in {"must", "hard", "fatal", "blocker"}:
        return True
    return str(adv.get("severity") or "").strip().lower() in {"hard", "fatal"}


def _adv_text(adv):
    """一条建议摊成一行提示文本（带 id，便于下游与报告对账）。"""
    body = str(adv.get("fix") or adv.get("evidence") or adv.get("id") or "")
    aid = str(adv.get("id") or "").strip()
    return (f"[{aid}] {body}" if aid else body)


_TEXT_REPAIR_STAGES = {"write", "mathproof", "fix", "format"}


def _incremental_repair_note(sid):
    """非门禁文字阶段的返修轮：只改点名处，不从头重做。

    ⑪/⑫/⑮ 走 `_rubric_recheck_hint`；这里补 ⑨/⑩/⑬/⑭ —— 它们的 prompt 只说了
    “返修边界”，没写“不要重写/重排/重扫全篇”。实际表现是：一个括号判词也把整篇
    重读一遍、整本重排/重渲，和门禁复评一样拖时间。
    """
    if sid == "write":
        return ("\n\n【增量返修（驱动注入）】只改回执/判词**点名的段落**；未点名段落原样保留，"
                "不要重写全文、不要重开 claims/format 审稿面板；批量改完只编译一次。")
    if sid == "mathproof":
        return ("\n\n【增量返修（驱动注入）】只复查上一轮 flagged 项 + diff 命中的公式/小节；"
                "未变条目沿用上一轮结论与探针结果；独立复核体 ≤2，不要重跑全套。")
    if sid == "fix":
        return ("\n\n【增量返修（驱动注入）】只处置交接单点名的 id 与相邻句；"
                "不要重新通读全篇、不要重开 Agent/Workflow 复核；批量改完只编译一次。")
    if sid == "format":
        return ("\n\n【增量返修（驱动注入）】只重排被点名页/浮体；视觉只重渲**改动页 + 抽检 2–3 页**，"
                "其余页沿用上一轮已签结论；不要重做全篇版式或整本逐页重看。")
    return ""


def _rubric_recheck_hint(sid="rubric"):
    """⑫/⑪/⑮ 的**复评轮**提示：只复核上一轮清单，不再扫新面。

    为什么必须收紧（实测）：
      · ⑬ 每一轮都把拿到的判词改完了，下一轮门禁也确认关闭了；
      · 但旧提示写着「发现清单外的新问题照旧报，该 FAIL 就 FAIL」⇒ 门禁每轮都扩大
        扫描面（第 4 轮才第一次扫附录图题），又报一条**首轮漏扫的既有 soft**；
      · 驱动按"总轮数"计，第 3 轮后直接转黄灯，那条新判词一次都没交给 ⑬；
      · 用户点「再试一次」又会清空轮数，于是 10→1→3→1 无限续杯。
    ⇒ 首轮必须**全量扫完所有交付面**；复评轮只做两件事：复核上一轮 `fix_required`
      里的判词是否关闭、看 `_REVISION_DIFF.md` 的改动块有没有引入新矛盾。
      复评轮新发现的 soft/claim 一律进 `advisories`，不进 `issues`；hard 只有由本轮
      diff 直接引入才拦链。同一问题沿用原 id —— 驱动按 id 判"是不是上一轮的"。
    """
    ids = [str(x) for x in (state.get("fix_required") or []) if str(x).strip()]
    tail = (("上一轮点名 / 尚未关闭的判词是：" + "、".join(ids)
             + "（判词原文在上一版裁决里；本轮不是首评，不要再全量扫一遍）。")
            if ids else
            "上一轮未记录具体判词 id —— 直接读上一版裁决，逐条复核它点名的那些项；"
            "仍不要重开首轮那套全量审查。")
    # 把上一版判词的 id + 证据摘要直接放进提示：`run_stage` 开场会把
    # `reports/<REPORT>.verdict.json` 搬进 `runtime/quality/_pending_markers/<sid>/`
    # （防打断时丢旧产物），复评时盘上那份可能不在；让 agent 去翻暂存/cache 会浪费十几分钟，
    # 也容易拿错版本。这里给摘要，原文仍可按 id 在旧报告/暂存里定位。
    _prev = (state.get("verdict_by_stage") or {}).get(sid) or {}
    _prev_issues = [i for i in (_prev.get("issues") or []) if isinstance(i, dict)][:8]
    if _prev_issues:
        _lines = []
        for _it in _prev_issues:
            _iid = str(_it.get("id") or "").strip() or "(无 id)"
            _why = str(_it.get("fix") or _it.get("evidence") or "").strip().replace("\n", " ")
            _lines.append(f"- [{_iid}] {_why[:180]}")
        _rep = next((s.get("report") for s in STAGES if s.get("id") == sid), "") or ""
        tail += ("\n上一版判词摘要（只按这些 id / 证据复核；不要为了找原文重读全篇）：\n"
                 + "\n".join(_lines)
                 + (f"\n若需要判词原文：先读 `reports/{_rep}.verdict.json`；若它在本轮运行中被"
                    f"暂存（盘上不在），副本在 `runtime/quality/_pending_markers/{sid}/` 下，"
                    f"不要为此翻 `产物/cache/` 或重扫全篇。" if _rep else ""))
    # 增量到什么程度，**按门禁分档**：
    #   ⑮ 判出来后交给 ⑬ 处理，⑬ 处理完交回 ⑮，然后 ⑮ **不重新全部审核、只审查改过的**，
    #   不然太浪费时间 —— ⑮ 一条实测 **89 分钟**，全量重跑一遍纯属浪费。
    n = int((state.get("fix_rounds") or {}).get(sid, 0))
    hard_clause = ("hard（数值/模型/实现）只有**由本轮 diff 直接引入**才写进 `issues`，"
                   "否则也进 `advisories`。" if sid != "rubric" else
                   "模型/数值/实现/证明类发现只写 `prior_gate_miss` advisory（severity=hard），"
                   "不写 `issues`、不判 FAIL。")
    policy = (
        "**本轮只做两件事，不扫新面**：① 逐条复核上一轮清单里的判词是否真的落实"
        "（重跑上一轮探针 / grep 旧串 / 读当前文件）；② 对照 `reports/_REVISION_DIFF.md` "
        "与 `reports/FIX_REPORT.json` 的改动块，看有没有**由本轮改动直接引入**的新矛盾；"
        "若本轮不是 ⑬ 改稿（没有 diff / FIX_REPORT），就直接对照上一轮判词的证据锚点。"
        "**先确认 `_REVISION_DIFF.md` 的 fromfile 是论文改动而不是上一份门禁报告** ——"
        "⑬ 正向交接不保证生成论文 diff，拿错对象比不看更糟。"
        "`FIX_REPORT.json` 是 ⑬ 的**自证**，不能单独作为关闭依据；必须对当前文件重新取证"
        "（grep 旧串/读原文/重跑上一轮探针），必要时用 ⑬ 留下的 `_tmp/*.before` 做真实 diff。"
        "**不要**重扫首轮没覆盖的面，**不要**新增检查族，**不要**对全篇做第二轮全量审查——"
        "那会让每轮都发现一个首轮漏掉的既有项，永远收敛不了。"
        "**不要为复评重开子 agent 面板**：首轮才允许按维度 spawn；复评轮由主 agent 自己"
        "按清单 + diff 复核（重开面板会把同一批判词再审一遍，实测是 20–40 分钟的纯浪费）。"
        "复评轮新发现的问题：soft/claim（措辞、口径、图注、表述不自洽）**一律写进 "
        "`advisories`**，不得写进 `issues`、不得判 FAIL；" + hard_clause +
        "同一问题复评时必须沿用原 ID；新问题才用新 ID。"
    )
    if sid == "verify":
        head = (f"【这是第 {n} 轮**复评**，不是首评 —— 只审改动波及的范围】"
                "上一轮你已判过（可能交过 ⑬ 定点改写），本轮**不必重跑全部检查项**。")
        # ⑮ 独有的「不许省」：它判的是**成品 PDF**，而 ⑬ 改的是 `.tex` ——
        # 少了重编译，它审的就是一份与正文不符的旧 PDF（那是它存在的主要理由）。
        scope = ("**仍必须做的三件（不能省）**：① 重新编译（`Step 7`，两遍 xelatex）——"
                 "⑬ 改的是 `.tex`，不重编译就是在审一份旧 PDF；② 核页数/版心（`publication check`）；"
                 "③ 只对**改动落到的那几页**重跑逐页视觉（其余页沿用上一轮已签的结论，"
                 "在报告里写明哪些页是复用的）。**复评轮不重开 `verify-*` 四个维度子 agent**。")
        guard = ("⚠️ 两条不许省的：结论仍须是**完整**的 status；**编译与计页不是可选项**；"
                 "上一轮清单里的 hard 未关闭照旧 FAIL。")
    elif sid == "rubric":
        head = (f"【这是第 {n} 轮**复评**，不是首评 —— 走增量】上一轮你已判过并交 ⑬ 按判词定点改写，"
                "本轮**不必重做风味审查**。")
        scope = ("**复评轮不重开 2 个风味子 agent（论文呈现/AI 痕迹 + 合规）**：上一轮未点名的维度"
                 "沿用上一轮结论（本关不打分），只对 `fix_required` 项和 diff 命中的维度重新取证；"
                 "仍须给完整 status。")
        guard = ("⚠️ 两条不许省的：结论仍须是**完整**的 status；"
                 "上一轮清单里的 hard 未关闭照旧 FAIL。")
    else:  # cross
        head = (f"【这是第 {n} 轮**复评**，不是首评 —— 走增量】上一轮你已判过（可能交过 ⑬ 定点改写），"
                "本轮**不必重盘全篇**。")
        scope = ("**复评轮不重开独立跨问审查子 agent**：只复核 `fix_required` 项与 diff 命中的"
                 "章节/图题；未点名的章节沿用上一轮结论。")
        guard = ("⚠️ 结论仍须是**完整**的 status；上一轮清单里的 hard 未关闭照旧 FAIL。")
    return (head + tail
            + "再对照 `reports/_REVISION_DIFF.md`（若存在；驱动自动生成的改动前后一页对照）确认："
              "① 点名的那几项是否真的落实；② 有没有**清单外**的越界改动"
              "（动了清单外的东西 = 修 A 坏 B，要单独指出；但清单外的既有 soft 只记 "
              "advisories，不拦链）。"
            + scope + policy + guard)


def _looks_like_a_skeleton(stage):
    """盘上那份**确证**是门禁按 §6.1 先落的骨架吗？

    确证的判据 = 裁决侧车在盘上、且 `status` 是 `UNVERIFIED`（骨架的固定特征）——
    门禁的骨架**必须**同时写报告与侧车，所以这一条抓得住它。

    侧车**不在**时返回 False（="不知道"）—— 这一侧是**保守**的那一侧：宁可留着盘上
      那份可能的新产物，也不要拿旧版把它盖掉（"agent 写完报告、还没写侧车就被杀"是真实存在的
      时序；把新的换回旧的，比留着骨架更糟）。
    与之相对，`run_stage` 里判"本轮有没有产出可接受的东西"用的是它**取反** ——
      那里"不知道"要按"没产出"处理（保守方向相反，因为那边的问题是"要不要把旧的搬回来"）。
    """
    if not stage.get("gate"):
        return False
    path = REPORTS / str(Path(stage["report"]).with_suffix(".verdict.json"))
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        return False
    return str(data.get("status") or "").strip().upper() == "UNVERIFIED"


def _open_demo_page():
    """整链跑完时，把 ⑯ 产出的 `demo/demo.html` 用**系统默认浏览器**打开。

    契约：链条跑到末尾 ⑯ 结束时，自动打开它创建的 demo 页面。

    为什么由**驱动**开、而不是前端 `window.open`：链尾那一下**没有用户手势**，浏览器会把
      没有手势的 `window.open` 直接拦掉（GitHub 标识那处的口径不同 —— 那里选的
      是"前端试、拦了就明说"，因为标识本来就要能单独点）。驱动走 `webbrowser` 调系统默认
      浏览器，不受这条限制。
    **静默失败**：没装浏览器、无 GUI、文件不存在、`webbrowser` 自己抛异常 —— 一律只是"没开成"，
      返回值说明结果，**绝不让交付收尾挂掉**（`run_all` 里这行在 `run_completed` 之后，
      真抛出去会把它变成驱动级 halt）。
    不想被弹窗打扰：设环境变量 `NEWMATHAGENT_NO_OPEN=1` 整条关掉。
    """
    if os.environ.get("NEWMATHAGENT_NO_OPEN"):
        return False
    demo = ROOT / "demo" / "demo.html"
    if not demo.is_file():
        return False
    try:
        # `as_uri()` 给出 `file:///…`（反斜杠会转成正斜杠）—— demo 是离线单文件，
        # 双击即用，所以 file:// 打开与交付件的行为一致，不需要驱动再挂一条路由。
        return bool(webbrowser.open(demo.resolve().as_uri()))
    except Exception:
        return False


def _maybe_collect_outputs(stage):
    """⑨ 起同步本阶段已就绪的提交预览，正式包仍等待链尾验收。"""
    if STAGE_IDX[stage["id"]] < STAGE_IDX["write"] or state["stopping"]:
        return
    try:
        _collect_outputs(final=False)
    except Exception as exc:                        # noqa: BLE001
        log(f"⚠️ {stage['id']}: 阶段性打包跳过（不影响本阶段结果）：{exc}")


def _intake_passed_without_receipt():
    """⓪ 读题**走过人工确认那条路**时算不算"过" —— 纯盘面判据，不看回执。

    为什么 ⓪ 需要一条**自己的**判据：它的"通过"是**人工确认**，而 `_do_intake_confirm`
      （`/api/decision` 的 confirm 分支）只做三件事 —— 把题面/附件落盘
      （`_materialize_inbox`）、记一条 confirmation、然后从 ① 起跑；**它从来不写 ⓪ 的回执**，
      也不设 `state["stages"]["intake"]`。所以 `runtime/quality/stages.json` 里会有
      literature/analysis/review/code/audit/robustness/drawio/figreview 的条目，
      drawio/figreview 的条目，**唯独没有 `intake`**。
      ⇒ `_backfill_before` 那套"产物在盘 + 回执对得上"的复用判据对 ⓪ **永远不成立**，
        于是用户在确认页点完确认、链从 ① 起跑之后，⓪ 就被画成灰色（面板上明明显示着耗时 7m47s）。

    判据三条**同时**成立才算过，少一条留灰（宁可留灰也不撒谎）：
      · `reports/INTAKE_REPORT.md` 在盘上且非空 —— 与 `_artifact_ok` 同一把尺；
      · `request/problem.md` 在盘上 —— 那是 `_materialize_inbox` **无条件**写下的题面，
        它存在就说明确认这一步真的落地了（不是"AI 读完了但没人确认"）；
      · `_intake_unconfirmed()` 为假 —— inbox 已清空（或本来就空）⇒ 没有等着人确认的原件。
    """
    stage = next((s for s in STAGES if s["id"] == "intake"), None)
    if stage is None or not _artifact_ok(stage):
        return False
    if not (ROOT / "request" / "problem.md").is_file():
        return False
    return not _intake_unconfirmed()


def _backfill_before(index):
    """「从所选阶段起跑」时，把 index **之前**的阶段按盘面如实标上（**不调 agent**）。

    为什么需要：起点改成可选之后，上游那些阶段
    `run_all` 这一轮**根本不会走到**，`for sid in state["stages"]: idle` 刚把它们全刷成
    idle ⇒ 面板会把「上一轮已经做完、回执也齐」的 ①–⑧ 画成灰色，看着像"白跑了"。

    判据与 `run_stage` 的复用近路**同一套**（产物在盘上 + 回执的事实半份/产物半份都对得上），
    对不上的**留 idle 并记一行日志** —— 如实说"这一段这次没跑、且它并不满足复用条件"，
    绝不画成绿的（那才是真正的谎）。

    这里**不做展示区镜像**：`code/` 实测 108M，为一次"跳过"再走一遍整棵产物树不值当，
    而那些阶段的快照本来就是上一轮留下的、与盘面一致。
    （写这句时**刻意不写那个函数名** —— `regression/test_workflow.py` 有一条源码级钉子，
    按 `async def run_stage` → `async def run_all` 切片判"镜像不许挂进 run_stage 内部"，
    本函数正好落在那段切片里，写上函数名会让那条钉子误报。）
    """
    store = _receipt_store()
    for s in STAGES[:index]:
        sid = s["id"]
        if _waived(sid, s):
            state["stages"][sid] = "done(disclosed)"
            continue
        try:
            art, _ins = _input_split(s)
            out = _output_digest(s)
        except Exception as exc:                       # noqa: BLE001 —— 判据算不出就如实留灰
            log(f"⚠️ [{sid}] 复用判定算不出来（{exc}）→ 状态留 idle")
            continue
        rec = store.records.get(sid) or {}
        reused = _artifact_ok(s) and rec.get("artifacts") == art and rec.get("outputs") == out
        # ⓪ 是唯一一个「通过」不写回执的阶段（人工确认那条路，见
        #   `_intake_passed_without_receipt` 的说明）—— 不补这一条，它一被确认就画成灰色。
        if sid == "intake" and not reused:
            reused = _intake_passed_without_receipt()
        if reused:
            # 判据只看**事实半份**（与 `run_stage` 的复用近路同口径），所以「只有做法要求
            #   变过」的阶段在这里也会算"复用" —— 但那不该被画成干净通过：`_restore_stale_instr`
            #   启动时刚把它标成 `done(stale-instr)`（「按旧要求交付」的唯一可见痕迹），
            #   回填若写成 `done(skip)` 就把这条信息抹了。两个信息都给：状态带 stale 标记。
            _stale = sid in (state.get("stale_instr") or ())
            state["stages"][sid] = ("done(manual)" if store.is_manual(sid)
                                    else ("done(stale-instr)" if _stale else "done(skip)"))
        else:
            log(f"⚠️ [{sid}] 不满足复用条件（产物或回执对不上）—— 本轮从「"
                f"{STAGES[index]['name'] if index < len(STAGES) else '链尾'}」起跑、"
                f"没走它，状态如实留 idle。要它跑就把起点选到它或更早。")
    state["progress"]["done"] = sum(1 for s in STAGES
                                    if str(state["stages"][s["id"]]).startswith("done"))


async def run_all():
    state["run_id"] = uuid.uuid4().hex[:8]
    state["cost_by_stage"] = {}
    state["stopping"] = False
    # pause_to_halt 是**一次性信号**：上一轮暂停过、这一轮是重新起的，
    # 不清掉的话这轮会因为一个陈旧信号在收尾时莫名转黄灯。
    # （与 force_retry / resume_action 同一范式。）
    state["pause_to_halt"] = False
    state["halt_gate"] = False
    state["halt_reason"] = ""
    if state.get("run_completed"):
        for value in state["stage_t"].values():
            value.update(elapsed=0.0, start=None)
        state["elapsed_base"] = 0.0
    state["run_completed"] = False
    state["running"] = True
    for sid in state["stages"]:
        state["stages"][sid] = "idle"
    state["rounds"] = {}
    # 这轮会重新推导：每个阶段跑过 run_stage 时若仍"只有指令变了"会重新加回来。
    # 但**只清起点及之后**的：起点之前的阶段这一轮
    #   **根本走不到**，run_stage 不会把它们的标记重新加回来；而 `_backfill_before`
    #   正是读这一份集合来如实保留「按旧要求交付」的标记。整份清掉 ⇒ 那些阶段被画成
    #   干净的 ✅ 复用、面板蓝条上一整排 chip 当场消失 —— 正是上面那句注释要避免的
    #   "静默放行"（8 个阶段由 `done(stale-instr)` 变 `done(skip)`，蓝条 15 项掉到 7 项）。
    _start_i = int(state.get("start_index") or 0)
    state["stale_instr"] = {s for s in (state.get("stale_instr") or ())
                            if s in STAGE_IDX and STAGE_IDX[s] < _start_i}
    # 各门禁↔⑬ 自动来回修的轮数（见 RUBRIC_FIX_MAX_ROUNDS）。
    # 「再试一次」不是新链：它只是同一批判词换一轮，轮数不能清空 ——
    #   否则每次重试都白送 3 轮，⑪ 每轮扩一个扫描面就成了无限续杯。
    #   只有用户显式「开始全链 / 从所选阶段重跑」才清（`preserve_fix_rounds` 默认 False）。
    _preserve_rounds = state.pop("preserve_fix_rounds", False)
    if not _preserve_rounds:
        state["fix_rounds"] = {}
        # 全新一条链没有“上一轮判词”可复评；旧 id 留着会让首轮 soft 被误降级。
        _clear_fix_batch()
    # ⑬ 的交接单：哪一关把「论文侧定点改写」交给了它。取值见 `_FIX_HANDOFF_JUDGES`。
    # 从 ⑬ 重试（start_index == fix）时必须保留 —— 暂停/失败后「再试一次」靠它回跳；
    # 其余起点才清（新链没有可回跳的对象）。
    if _start_i != STAGE_IDX["fix"]:
        state["fix_loop_return"] = ""
        state["fix_handoff_appendix"] = ""
    # 只被 ⑭ 版式改过、因此免于重判的内容判官（见 _layout_superseded）
    state["layout_superseded"] = set()
    # 清掉可能泄漏下来的两个「一次性信号」：`force_retry` 只被 `_call` 的看门狗**循环体内**
    #   消费，若子进程赶在下一次采样（STALL_SAMPLE=5s）前自己成功结束，循环直接从条件处退出，
    #   标志就留下了 —— 之后任何一次重跑该阶段都会在 5 秒内被误杀。`resume_action` 同理，
    #   会被**下一个**失败阶段 pop 走，把指名道姓属于别的阶段的 hint 塞进它的 prompt。
    #   （泄漏由代码结构决定；危害是时序相关的，所以这是防漏而非已复现的缺陷。）
    state["force_retry"] = None
    state["resume_action"] = None
    state["progress"] = {"done": 0, "total": len(STAGES)}
    state["run_start"] = time.time()
    # 绝不清 state["retry_cap"]：用户点「延长本次限时」是先写它、再让链继续，
    #   在这里清掉等于把用户的延长静默吃掉。清空只发生在 /api/start。
    hints = dict(state.get("seed_hints") or {})     # 决策续跑时注入的提示（一次性）
    state["seed_hints"] = {}
    # 起点：`/api/start` 的 `from_stage` 落在这里（一次性 —— 读走就归零，
    #   免得下一次点「开始全链」还被上一轮的起点带走）。缺省 0 = 从 ① 走、靠回执逐级复用。
    index = int(state.get("start_index") or 0)
    state["start_index"] = 0
    if index:
        # 起点**可以等于 `len(STAGES)`**（"链尾"）：⑯ 被「接受并披露」时
        #   `_set_start_index(STAGE_IDX['demo'] + 1)` = 16，语义是"直接去收交付"。
        #   直接写 `STAGES[index]['name']` ⇒ IndexError，而这一行在下面的
        #   `try:` **之外** ⇒ 异常逃出线程、`finally` 不执行 ⇒ `state["running"]` 永远停在
        #   True ⇒ 之后点「开始全链」回「已在运行」、任何决策 409、链尾收交付也走不到，
        #   只能重启驱动（而黄灯已被 `_set_start_index` 清掉，看着像"点了没反应"）。
        #   两处一起管：取值兜住链尾 + 整块进 try（任何起跑期异常都转黄灯，不再死线程）。
        pass
    normal_end = False
    log(f"开始全链 run_id={state['run_id']}")
    # 本链的**栅栏令牌**。`state["run_id"]` 是全局的，谁后起谁覆盖它；于是「旧链还活着、
    #   新链已起」时，旧链会**毫无察觉地继续跑**，两条链同时写产物与回执（起过一次：
    #   新链起了之后，旧链的 ④ 编码计算 才跑完并写下回执，随后被新链的写者用旧快照盖掉
    #   —— 下一次重启时 ④ 被当成「没跑过」而整段重来）。
    #   旧链在阶段边界发现令牌变了就收手：产物与回执只留新链那一份。
    my_run = state["run_id"]
    try:
        try:
            _prepare_workspace()
        except RotationBlocked as exc:
            # 换题归档没做成 ⇒ **本轮根本没开始**：工作区原件一件未动、已改的指针名已回滚。
            #   转黄灯让用户处理（多半是归档目录被别的程序占着），别硬着头皮往下跑 ——
            #   那样新题会继承旧题的工作区产物，正是 `_prepare_workspace` 要防的那件事。
            # 挂到 ① 文献定向 上，不是 `STAGES[0]`（插了 ⓪ 读题之后，
            #   `STAGES[0]` 已经变成"读题"了 —— 会让这条归档失败挂成"读题阶段没归档"，
            #   指错方向）。
            _halt(STAGES[STAGE_IDX["literature"]],
                  f"换题归档未完成，本轮未开始（工作区原件一件未动）：{exc}",
                  "blocked", kind="failure")
            return

        # 已确认的读题产物**每一轮都要在盘上**。
        #   病因链：确认那一步（换题轮转）会把 `reports/` 整份搬进 cache ⇒ `reports/INTAKE_REPORT.md`
        #   在**从 ① 起跑的那一轮**里是**缺席**的，而 `_input_paths` 把前序阶段的报告全收进
        #   `art`（intake 也是前序）⇒ ①–⑯ 的回执记下的是"这个文件不存在"。
        #   下一轮点「开始全链」：`run_stage` 的 intake 短路恢复那份报告 ⇒ 文件**从无到有** ⇒
        #   ①–⑯ 的输入指纹**全变** ⇒ 整链真重跑一遍（15 个阶段，含小时级的 ④⑥）。
        #   ⇒ 恢复必须挪到"每轮都走"的位置：轮转之后、任何阶段之前。
        #   （不去改 `_REPORT_INPUT_EXCLUDE` 把读题报告排除掉：那等于让 16 个阶段对"读题结论
        #     被改过"永远失敏，代价更大。）
        if (_intake_confirmed() or {}).get("digest") == _source_digest():
            _restore_intake_artifacts()

        # 上游回填**必须排在轮转与恢复之后**，不能像原先那样排在 `_prepare_workspace()`
        #   前面：那条路（首次建立版本记录 / 输入已变更）会 ① 把 `reports/` 整份轮转进
        #   cache、② `_invalidate_from(0)` 把刚回填上去的状态连同一切刷回 idle。
        #   排在前面 = ⓪ 先被标成 `done(skip)`、转手又被刷成灰的；而 `_artifact_ok('intake')`
        #   要的那份读题报告还要等上面这行把快照恢复回来才在盘上。
        #   确认这一步（把原件搬出 inbox）**必然**改动输入 ⇒ 每道新题第一次「从 ① 起跑」
        #   都走这条路 ⇒ ⓪ 恒灰。（`regression/test_intake.py` 的
        #   `..._survives_the_rotation_of_its_own_run` 钉着。）
        if index:
            # 兜底照旧：判据算炸了要转黄灯收干净，不能把 `running` 留在 True
            #   （下面那个大 `try` 的 `finally` 现在也能兜住，这里显式再收一次）。
            try:
                log(f"▶️ 本次从「{STAGES[index]['name'] if index < len(STAGES) else '链尾'}」起跑"
                    f"（上游不跑、按盘面如实回填状态）。")
                _backfill_before(index)
            except Exception as exc:                    # noqa: BLE001
                _halt(STAGES[min(index, len(STAGES) - 1)], _driver_exc_text(exc), "failed",
                      kind="driver")
                state["running"] = False
                state["cur"] = None
                emit("state", state2dict())
                return

        def _reset_rounds_for_new_batch(j, decision):
            """上一轮判词已全部关闭、本轮是**新一批** ⇒ 轮数重新计。

            口径：`RUBRIC_FIX_MAX_ROUNDS` 管的是「同一批判词改 3 轮还不过」，
            不是「整条链一共只许修 3 轮」。旧实现只按总轮数计，会出现两种错：
              · 第 3 轮刚把上一批改完，复评又发现一条**新**判词 → 直接转黄灯，
                新判词一次都没交给 ⑬（本次 R7-01 就是这样被卡住的）；
              · 点一次「再试一次」清空轮数 → 又白送 3 轮（`preserve_fix_rounds` 已堵）。
            判据：当前 issues 的 id 与上一轮 `fix_required` **完全不相交** ⇒ 上一批已关闭，
            这是新一批。复评轮的新 soft 已由 `_demote_new_soft_on_recheck` 降为 advisory，
            所以这里主要是新 hard / 回归；给它们独立的 3 轮。
            """
            sid = str(j.get("id") or "")
            if _new_fix_batch(state.get("fix_required"), decision):
                state.setdefault("fix_rounds", {})[sid] = 0
                _max_r = _fix_max_rounds(sid)
                n = len([i for i in (decision.get("issues") or []) if isinstance(i, dict)])
                log(f"{j['name']} 上一轮判词已全部关闭，本轮 {n} 条是**新一批**"
                    f" ⇒ 轮数重新计（第 1 / {_max_r} 轮）")

        def _back_to_judge(ret_sid, unresolved):
            nonlocal index
            j = next((s for s in STAGES if s["id"] == ret_sid), None)
            if j is None:
                return "forward"
            rounds = int((state.get("fix_rounds") or {}).get(ret_sid, 0))
            _max_r = _fix_max_rounds(ret_sid)
            if rounds >= _max_r:
                log(f"{j['name']} 已自动来回修 {rounds} 轮（上限 {_max_r}）"
                    f"仍未过 ⇒ 转黄灯交人决定（可回退、可披露，也可再点「再试一次」再加一轮）")
                _halt(j, f"{j['name']} 的返修环路已到上限（{_max_r} 轮）仍未通过"
                         f"—— 判词没被处置完，交人决定", "blocked", kind="failure")
                return "halt"
            state.setdefault("fix_rounds", {})[ret_sid] = rounds + 1
            _stale = _review_object_stale(j)
            # ⑪/⑫ 的输入指纹只看 `paper/`（见 `_appendix_sections_digest` 的说明）。
            # ⑬ 若只改了 `paper_appendix/`，`_review_object_stale` 会返回 False；不补这一眼
            # 就会把它当成“没动稿、回去空转”，直接 forward 越过 ⑪/⑫ —— 而它们的 SKILL
            # 明确把附录题注/附录正文算在审查面里。实测 R7-01/R8-01 两条都落在附录，
            # ⑬ 改完后驱动没回 ⑪，就是这条缝。
            _appendix_moved = (not _stale) and _handoff_appendix_moved(ret_sid)
            needs_audit = any(issue.get("target") == "audit" for issue in unresolved)
            if unresolved and (needs_audit or (not _stale and not _appendix_moved)):
                reason = ("⑬ 仍有实现或结果判词需⑤复核" if needs_audit
                          else "⑬ 未能关闭全部必做判词，请核对原文与处置证据")
                _halt(STAGES[STAGE_IDX["fix"]], reason, decision={
                    "status": "NEEDS_FIX", "reason": "fix_unresolved",
                    "issues": unresolved, "hold_for_user": True,
                })
                return "halt"
            if not _stale and not _appendix_moved:
                # 两种原因**必须分开说**：
                #   一律报"没有改动"是错的，实际有两种情形 ——
                #   ① ⑬ 真没动稿；② ⑬ 动了稿，但**按内容判官豁免口径**不算数
                #      （`_layout_superseded`：此后只有打磨者动过论文 ⇒ 裁决仍有效）。
                #   据那句错日志误判过一整轮「13 怎么没改啊」，所以这里如实区分。
                if _layout_superseded(j):
                    # 名单从 `_polisher_owners` 现取 —— 别在这里再写一份（
                    #   硬编码名单的话，`cross` 一收窄它当场就说错）。
                    _who = " / ".join({"format": "⑭ 排版与版式",
                                       "fix": "⑬ 按判词返修"}[o] for o in _polisher_owners(j["id"]))
                    log(f"13 改过 {j['name']} 的审查对象，但按**内容判官豁免**口径"
                        f"（此后只有{_who}打磨过论文）⇒ 它的裁决仍有效，不复评，越过它继续往下。")
                else:
                    # ⑬ 没动稿（判词不属实 / 判它 not_reproduced）⇒ 那一关的裁决不会变，回评是空转。
                    # **这一轮也占额度**（见上），所以不会无限来回；这里按"越过它继续往下"处理，
                    # 由调用方把 index 指到 `ret_sid + 1` —— 从 ⑬ 直接 `index += 1` 只会撞回 ⑮。
                    log(f"13 这一轮没有改动 {j['name']} 的审查对象（paper/ 的正文）⇒ "
                        f"它的裁决不会变，不复评，越过它继续往下（这一轮已计入上限）。")
                return "forward"
            if _appendix_moved:
                # 刚才是 `_layout_superseded` 把它标成“只被版式打磨”了；附录正文变了，
                # 这个豁免不成立，把痕迹撤掉（否则面板会显示一条假的“版式覆盖”）。
                state.setdefault("layout_superseded", set()).discard(j["id"])
                log(f"13 只改到了附录，而 {j['name']} 的输入指纹只看 paper/ ⇒ "
                    f"按交接时的附录基线强制回评（第 {rounds + 1} / {RUBRIC_FIX_MAX_ROUNDS} 轮）")
            index = STAGE_IDX[ret_sid]
            log(f"13 处理完成 ⇒ 回 {j['name']} 复评（第 {rounds + 1} / {RUBRIC_FIX_MAX_ROUNDS} 轮）")
            return "back"

        while index < len(STAGES) and not state["stopping"]:
            if state["run_id"] != my_run:
                log(f"⚠️ 本链（run_id={my_run}）已被 run_id={state['run_id']} 取代，"
                    f"停止后续阶段 —— 免得两条链同时写产物与回执。")
                return
            stage = STAGES[index]
            round_hint = hints.pop(stage["id"], "")
            # 内存里没有提示 ≠ 这一阶段不欠返修：驱动可能是**在返修中途被杀**的
            #   （重启后 `hints`/`hint_src`/`seed_hints` 全空）。从盘上认回那一份 ——
            #   认不出（或它已经交付过）就返回 None，与从前一字不差。
            #   注意这条**不会**让它多跑：只有"没有有效回执"才会认回提示，而那种阶段本来就要跑。
            if not round_hint:
                round_hint = _recovered_repair_hint(stage["id"]) or ""
            # ⑫ 的**复评轮**走增量（⑬ 修完再回 ⑫ 重判本该快很多，因为 ⑫ 之前判过一次），
            #   而驱动做不到：
            #   `_back_to_judge` 把 index 指回 ⑫ 后，⑫ 的输入指纹因为 `paper/` 被 ⑬ 改过而失配
            #   ⇒ 照旧**从零重打整份评分标**（全维度重读全篇）。
            #   但**没有任何东西被删**：⑫ 上一次的回执与裁决都还在盘上
            #   （`state["fix_required"]` 还专门存了上一轮点名要 ⑬ 处置的判词 id）。
            #   ⇒ 这一轮完全有条件只做增量：逐条复核那几项 + 用 `_REVISION_DIFF.md` 看清单外
            #     有没有越界改动。提示里写清"仍要给完整 status、仍可判 FAIL"，避免它为了省事放水。
            if (stage["id"] in _FIX_HANDOFF_JUDGES
                    and int((state.get("fix_rounds") or {}).get(stage["id"], 0)) > 0):
                round_hint = (round_hint + "\n" + _rubric_recheck_hint(stage["id"])).strip()

            # 交接单：**哪一关**把“论文侧定点改写”交给了 ⑬。
            # **不在 ⑬ 开工时清空**：⑬ 被暂停/失败后用户点「再试一次」时，
            # `run_all` 会重新进入 ⑬，这时交接单必须还在 —— 否则 ⑬ 跑完会
            # 直接走到 ⑭，跳过交接方（⑪）和它后面的 ⑫。
            # 清空时机：
            #   · ⑬ 真正跑完并走 `_back_to_judge` 之后（back/forward/halt 都清）；
            #   · 用户在黄灯上选择 retry 以外的动作（rollback/disclose/attest/stop）；
            #   · 新链不是从 ⑬ 起跑（run_all 顶部，说明这次重试不成立）。
            # 交接单同时落进 pending（`fix_handoff`），驱动重启也能恢复。
            _fix_handoff = ""
            if stage["id"] == "fix":
                _fix_handoff = str(state.get("fix_loop_return") or "")
            # 13Repair-by-rubric-verdict 无事可做时跳过

            # rubric 明确通过、没有 must/fatal 判词时，fix 没有任何东西要改 ——
            # 每次干净跑都白调一次 agent 不值当。带 hint（面板上点了「再试一次」）时不跳。
            #   `and not _fix_handoff`：带着交接单来的 ⑬ **必须真跑** ——
            #     ⑫ 可能刚刚 PASS（`_rubric_hands_off()` 于是返回 False ⇒ 判"无事可做"），
            #     但 ⑮ 的判词正等着它改。少了这一条，⑮ 那份交接单会被静默吞掉。
            if stage["id"] == "fix" and not round_hint and not _fix_handoff \
                    and not _rubric_hands_off():
                log("12Rubric-final 没有 must/fatal 判词，跳过 13Repair-by-rubric-verdict（省一次调用）。"
                    "要强制跑就从 12Rubric-final 重跑 —— 它会重新判词。")
                state["stages"]["fix"] = "done(skip)"
                _save_receipt(stage)
                # 这条跳过**同样要镜像**：它是唯一一条"阶段完成却不经过
                #   `run_stage` 尾部"的路径（其余复用路径都在下面 `_snapshot_stage` 之后），
                #   少了它，「每个阶段每轮镜像一次」这条不变量就有一条缝 —— 展示区里 ⑬ 那格
                #   会停在上一轮的副本上，而别的阶段都是新的。`fig_before=None` = 不做图差分，
                #   照上一轮记下的图键回填（⑬ 不画图，正合适）。
                _snapshot_stage(stage)
                _tick(stage["id"])
                index += 1
                continue
            if stage["id"] == "drawio":
                failure = _prefigure_input_floor()
                if failure is not None:
                    failure = dict(failure, hold_for_user=True)
                    _halt(stage, "绘图尚未启动：⑤⑥交付的声明或冻结证据未通过", decision=failure)
                    break
            # 记下跑之前的图登记表 —— 跑完比一比就知道这一阶段画/重渲了哪些图
            # （`figures/` 不在 `ARTIFACTS` 里，图的归属只能这样现算）。
            fig_before = _figure_index()
            # 本阶段的协议重试用同一份预算：no_report 重跑与后面的 UNVERIFIED
            #   协议重跑不能各自用满 3 次，否则同一阶段一条链最多执行 7 次。
            protocol_retries = 0
            outcome = await run_stage(stage, round_hint=round_hint,
                                      fix_handoff=_fix_handoff)
            if state["stopping"]:
                break
            if outcome == "code-implementation-floor":
                decision = _code_completion_floor(stage, record=False)
                _halt(stage, "implementation_code_check_failed：④实现保真收尾未通过",
                      "unverified" if not decision or decision["status"] == "UNVERIFIED" else "blocked",
                      decision=decision)
                break
            if outcome == "write-handoff-floor":
                _halt(stage, "⑨ 首页证据或题面要求的独立文书未通过收尾核对",
                      decision={"status": "FAIL", "reason": "writing_handoff_failed", "target": "write"})
                break
            if outcome == "demo-browser-floor":
                from lib.delivery.browser_probe import HTML_REL, receipt_status

                probe = receipt_status(ROOT, ROOT / HTML_REL)
                observation = probe.get("observed") or {}
                detail = probe.get("detail") or observation.get("detail") or observation.get("reason")
                reason = f"⑯ 浏览器交互未验过：{probe['reason']}" + (f"（{detail}）" if detail else "")
                _halt(stage, reason, "blocked" if probe["status"] == "FAIL" else "unverified",
                      decision={"status": probe["status"], "reason": "demo_browser_probe",
                                "hold_for_user": True})
                break
            if outcome == "floor":
                # 被下游接管的复用路径上机械地板不过：不能静默放行。把 decision.reason
                #   拼进挂起原因，否则 _is_recheckable_failure 认不出这是地板失败，会按复评跑。
                _floor_dec = _gate_decision(stage)
                _halt(stage,
                      f"复用路径上的机械地板未通过：{_floor_dec.get('reason', '')}",
                      "unverified" if _floor_dec.get("status") == "UNVERIFIED" else "blocked",
                      kind="failure", decision=_floor_dec)
                break
            # ⑮ 首轮没写出报告时 run_stage 会直接判 failed，走不到下面的
            #   「verdict == UNVERIFIED」协议重试块。no_report 也要自动重来，
            #   但这是全量重做 —— 没有报告可复用，提示词不能要求「沿用上一轮」。
            if (stage["id"] == "verify" and outcome == "failed"
                    and not state["stopping"] and not HANDBACK.exists()
                    and (state.get("resume_action") or {}).get("stage") != stage["id"]
                    and not _artifact_ok(stage)):
                for attempt in range(1, PROTOCOL_AUTO_RETRY_MAX + 1):
                    if state["stopping"]:
                        break
                    protocol_retries += 1
                    log(f"{stage['name']} 未写出报告：自动重跑 {attempt}/{PROTOCOL_AUTO_RETRY_MAX}")
                    outcome = await run_stage(
                        stage,
                        round_hint=("上一轮没有写出 VERIFY_REPORT.md：重新完成终件检查并"
                                    "写出报告与裁决侧车；不要只补一份空报告。"))
                    if outcome == "ok":
                        break
                if state["stopping"]:
                    break
            if outcome not in ("ok", "waived", "manual", "stale", "taken-over", "confirmed"):
                # 超时黄灯上用户选了「取消并重试 / 回退」→ 由本链落实，不 _halt
                nxt = _consume_resume_action(stage, index, hints)
                if nxt is not None:
                    index = nxt
                    continue
                hint = ("输入（题面/数据/plan.md 或门禁阶段的被审对象）在该阶段执行期间被改动，"
                        "本轮产物与进入时的输入不再对应，不能冒充成功交付。"
                        "常因：运行中往 request//data/ 放了文件、或门禁阶段自己改了被审的论文/代码。"
                        if outcome == "unverified" else "")
                _halt(stage, f"阶段未成功完成：{outcome}" + (f" —— {hint}" if hint else ""),
                      outcome, kind="failure")
                break
            if stage["id"] == "robustness":
                failure = _prefigure_input_floor()
                if failure is not None:
                    _halt(stage, "⑥交付未通过，暂不启动⑦", decision=failure)
                    break
            unresolved_fix = []
            if stage["id"] == "fix" and _fix_needs_dispositions():
                dispositions, problems = read_fix_dispositions(ROOT, state.get("fix_required") or [])
                if problems:
                    _halt(stage, "⑬ 逐条处置不合规：" + problems[0], decision={"hold_for_user": True})
                    break
                unresolved_fix = unresolved_fix_items(ROOT, _fix_required_issues(), dispositions)
            # 阶段完成（含 5 条复用路径：`ok(skip)` / `manual` / `stale` / `taken-over` /
            #   `waived`）→ 镜像进「各阶段产物」。放在这里而不是 `run_stage` 内部，三个理由：
            #   ① `run_stage` 的成功分支在**门禁裁决之前**，会把被否的产物先摆进展示区；
            #   ② 它有 6 条早返回，都不是「阶段完成」；
            #   ③ 只有放在这里才**同时覆盖复用路径** —— 否则功能上线后第一次按「开始全链」、
            #      16 个阶段全 `ok(skip)` 秒过时，「最新产物」是空的。
            # 非门禁阶段在这里就落定；**门禁**不行：它的裁决要等下面
            #   `gate_result()` 才算，协议返修还会**重写裁决侧车** —— 在这里镜像等于把
            #   「被门禁否掉的那一版」和「被取代的 UNVERIFIED 裁决」先摆进展示区。
            #   门禁的镜像挪到裁决定下来之后（见 `_record_quality(stage, verdict, …)` 下面）。
            if not stage.get("gate"):
                _snapshot_stage(stage, fig_before)
                _maybe_collect_outputs(stage)
            # ⓪ 读题跑完 ⇒ **停在这儿等人核对**（AI 读完后把读到的东西展示给用户、
            #   让用户核对"读得对不对"，确认了才继续）。判据是**纯盘面**的（inbox 里还有没被
            #   确认过的原件，见 `_intake_unconfirmed`）—— 所以既有的全链跑法（工作区里没有
            #   `request/_inbox/`，包括几十条回归用例）行为一字不变。
            #   必须**自己补一次 `_save_receipt`**：通用那条回执在这句 `break` 之后才写，
            #   少了它读题产物就没有回执 ⇒ 每点一次「开始全链」都重烧一次读题（一次是分钟级）。
            if stage["id"] == "intake" and _intake_unconfirmed():
                _save_receipt(stage)
                _halt(stage, "题目已读完，请核对 AI 读到的内容（题面正文 / 每份原件的去向）"
                             "—— 确认后从 ① 文献定向 起跑；不认可就点「再试一次」重读",
                      "awaiting_confirm", kind="intake")
                break
            # 交接单只由 ⑬ 真跑完后的 `_back_to_judge` 调用点处理。
            if outcome == "waived":
                # 人工已「接受并披露」：该阶段的门禁结论**不再生效** ——
                # 否则报告里那条 FAIL 会被重新读出来、又把它打回黄灯，形成死循环。
                # 豁免本身绑定输入指纹，输入一变 _waived() 就返回 None、门禁自动重新生效。
                state["stages"][stage["id"]] = "done(disclosed)"
                _tick(stage["id"])
                index += 1
                continue
            if outcome == "confirmed":
                # ⓪ 读题：人工已确认、产物已恢复 ⇒ 状态由 `run_stage` 置好了，
                #   这里只越过"复用态被覆写成 done"那段（与 `waived` 同一处置）。
                index += 1
                continue
            if outcome == "stale":
                # 只有「做法要求」变了 → 不重跑，保留产物，只标状态 + 记进 stale_instr。
                # 与 manual 同理：必须**跳过下面那条重存回执**，否则状态会被打回 done，
                # 面板上的提示就没了（而且重存会把当前 digest 写进去，"要求变过"这件事被抹掉）。
                # 人工认证过的保持「人工认证」标记（两个信息叠加，不互相覆盖）。
                state["stages"][stage["id"]] = ("done(manual)" if _receipt_store().is_manual(stage["id"])
                                                else "done(stale-instr)")
                _tick(stage["id"])
                index += 1
                continue
            if outcome == "taken-over":
                # 被 14Layout-and-format 精修接管：状态已由 run_stage 按 is_manual 设好，
                # 这里**只负责跳过下面那条重存回执** —— 它会用默认 manual=False 抹掉认证标记。
                _tick(stage["id"])
                index += 1
                continue
            if outcome == "manual":
                # 人工认证过的阶段：标 done(manual) 并**跳过下面的重存回执** ——
                # 那条 save 不带 manual 标记，会把认证标记抹掉，前端就再也画不出「人工认证」标记。
                state["stages"][stage["id"]] = "done(manual)"
                _tick(stage["id"])
                index += 1
                continue
            verdict = gate_result(stage)
            # 裁决缺失/格式错：一般门禁只重试 1 次（重试 2 次会把最坏耗时翻倍）；
            #   ⑮ 的**协议失败**例外 —— 它没有上游可修的东西，黄灯里的「再试一次」
            #   就是重跑 ⑮ 自己。这里自动重跑，拿到有效裁决前不麻烦人；到上限才转黄灯。
            # 格式/一致性类失败只补侧车，不重做审查、不清报告本体。
            if verdict == "UNVERIFIED" and not state["stopping"]:
                pending = _gate_decision(stage)
                reason = str(pending.get("reason") or "")
                # 机械地板 / 检查器缺件 / 上游缺件：重跑本阶段改不了程序判出的缺件，
                #   不能当协议失败重跑；hold_for_user 直接转黄灯。
                if (pending.get("hold_for_user")
                        or any(r in reason for r in _MECHANICAL_FLOOR_REASONS)):
                    _halt(stage, reason or "机械检查未通过",
                          "unverified" if pending.get("status") == "UNVERIFIED" else "blocked",
                          kind="failure", decision=pending)
                    break
                auto = (stage["id"] == "verify"
                        and reason in VERIFY_PROTOCOL_RETRY_REASONS)
                remaining = max(0, PROTOCOL_AUTO_RETRY_MAX - protocol_retries)
                limit = remaining if auto else min(1, remaining)
                for attempt in range(1, limit + 1):
                    if state["stopping"]:
                        break
                    pending = _gate_decision(stage)
                    report_path = REPORTS / stage["report"]
                    repair = _protocol_repair(pending, report_path, stage)
                    # 首轮已全量检查；协议重跑只补缺口（报告/侧车/冲突），不重开全量扫描。
                    outcome = await run_stage(
                        stage, round_hint=_protocol_retry_hint(pending, report_path, stage),
                        repair_only=repair)
                    if outcome != "ok":
                        break
                    verdict = gate_result(stage)
                    if verdict != "UNVERIFIED":
                        break
                    if attempt < limit:
                        log(f"{stage['name']} 协议失败：第 {attempt}/{limit} 次自动重跑仍未拿到"
                            f"有效裁决，继续重跑 ⑮")
                if auto and limit > 1 and verdict == "UNVERIFIED" and not state["stopping"]:
                    log(f"{stage['name']} 已自动重跑 {limit} 次仍未拿到有效裁决 ⇒ 转黄灯交人")
            if state["stopping"]:
                break
            if outcome not in ("ok", "waived") or verdict == "UNVERIFIED":
                _halt(stage, "未获得当前版本的明确有效裁决", "unverified", kind="failure")
                break
            decision = _gate_decision(stage)
            if outcome == "ok" and verdict != "UNVERIFIED":
                _record_upstream_review(stage, decision)
            if verdict == "ok" and str(state.get("fix_required_owner") or "") == stage["id"]:
                # 本关已通过，这一批判词关闭；不清的话下一个门禁的首评会继承它
                # （`_demote_new_soft_on_recheck` 另有 owner 闸，这里再把状态收干净）。
                _clear_fix_batch()
            _record_quality(stage, verdict, decision["reason"], issues=decision.get("issues", []))
            # 门禁的镜像/阶段性打包**不在这里**（见下面 `index += 1` 之前那段）：
            #   这里只算出了 `decision`，**裁决还没被处置** —— FAIL/stale/到顶的交回都排在
            #   下面好几十行（`_halt(...)` + `break`）。在这儿就镜像+打包的话，等于
            #   「被门禁否掉的那一版」照样进了展示区、还进了 `提交作品/最新作品/`，
            #   而紧接着的挂起文案写着「保留草稿，**不收集为正式交付**」—— 自相矛盾。
            #   形态（三个 `never_collects` 用例钉着）：
            #   `cross` 判 FAIL 的那一轮，`_collect_outputs` 会被调 1 次、
            #   快照日志先于「cross 挂起」出现。
            # 门禁**通过**之后就不再挂「N 条建议」的角标（
            #   12 评审过了之后那个带 13 的建议角标就不需要显示）。两条理由：
            #   ① 自相矛盾 —— 那一行已经是 ✅ 了，旁边还挂个"还有 13 件要不要做"，
            #      读面板的人不知道该信哪个；
            #   ② 该投递的机器侧**在决策那一刻就已经投递了** —— 下面 `by_target` 那段会把
            #      目标阶段在后面（⑬⑭…）的建议折进那个阶段的提示里（标着"可选、按成本决定"）。
            #   原文一个字都不会丢：整份建议仍在 `reports/RUBRIC_REVIEW.md` 的裁决里、
            #   也仍在 HIL 决策面板上；这里撤掉的只是**阶段行上那个入口**。
            #   代价：目标阶段**在前面**的建议（`CONTENT_TARGETS` 映射回
            #   ②/④ 那些，例如 `report_wording`→analysis）不会被任何后续阶段带走 ⇒
            #   它们此后只存在于报告里，面板上不再提醒。这是已知且接受的取舍。
            if decision.get("advisories"):
                # 这段是**机器侧唯一的投递通道**，PASS 与否都要走（差一点就被
                #   跟"角标"一起关掉）：建议的目标阶段若排在后面（⑬⑭…），就折进那个阶段的提示。
                # 而且必须**按 severity 分两段写**（见 `_adv_is_must`）：`advisories` 里混着
                #   「真·可选项」与「降级下来的必做项」，一句话盖过去就会把红线级要求说成可选。
                by_target = {}
                for adv in decision["advisories"]:
                    dest = CONTENT_TARGETS.get(adv.get("category"), "write")
                    by_target.setdefault(dest, []).append(adv)
                for dest, advs in by_target.items():
                    if not any(s["id"] == dest for s in STAGES[index + 1:]):
                        continue
                    lines = []
                    for must, label in ((True, f"**必做**的延后项（{dest} 阶段必须落实，"
                                               f"它排在门禁之后、门禁当时修不了）："),
                                        (False, f"可选建议（{dest} 阶段可核查、"
                                                f"按成本决定是否落实）：")):
                        picked = [a for a in advs if _adv_is_must(a) is must]
                        if picked:
                            lines.append("前序门禁" + label + "；".join(_adv_text(a) for a in picked))
                    if lines:
                        hints[dest] = (hints.get(dest, "") + "\n" + "\n".join(lines)).strip()
            # 阶段行上的建议角标：
            #   · 门禁未通过 ⇒ 全部留着（用户靠它按成本决定做不做）；
            #   · 门禁通过   ⇒ 只留**必做项**。**不能全撤**：⑫ 是 PASS 的，
            #     可那 13 条里有 2 条是 hard+must（图内内部词泄漏、PDF 标题层认不出稳健性检验
            #     模块）—— 一个 ✅ 行旁边什么都不挂，这两条就再没有任何人看得到。
            #     要撤的是"13 条可选建议"那堆噪音，不是把必做项一起藏起来。
            if verdict != "ok":
                if decision.get("advisories"):
                    state["adv_by_stage"][stage["id"]] = decision["advisories"]
                else:
                    # 复评后**一条建议都没有**时，旧的必须撤掉（
                    #   "这个随着每次复评更新"）。缺这个 `else` ⇒ 那一批**上一轮的**
                    #   建议会原封不动挂在阶段行上 —— 面板显示的是旧裁决的建议，
                    #   而它对应的裁决早就不存在了。判据本身仍由 `issues_by_stage` 那段
                    #   如实反映（🚧 那一栏不吃这条路径）。
                    state["adv_by_stage"].pop(stage["id"], None)
            else:
                _must = [a for a in (decision.get("advisories") or []) if _adv_is_must(a)]
                if _must:
                    state["adv_by_stage"][stage["id"]] = _must
                else:
                    state["adv_by_stage"].pop(stage["id"], None)
            # 判据角标（见 `issues_by_stage`）：门禁没过就留着这一关判了什么，过了就撤 ——
            #   过了还挂着会让人以为"这条还没修"。
            if verdict != "ok" and decision.get("issues"):
                state["issues_by_stage"][stage["id"]] = decision["issues"]
            else:
                state["issues_by_stage"].pop(stage["id"], None)
            # 判词留档：过没过都记（门禁过了以后，面板也要显示最终的判词）。
            #   不动上面那条"过了就撤"的语义 —— 那是防误读"还没修"；这一条只是把
            #   「这一关最终判了什么」留一份给面板浮层（⑤⑫ 那两关要看得到）。
            _note_verdict(stage["id"], {
                "status": str(decision.get("status") or ("PASS" if verdict == "ok" else "FAIL")),
                "reason": str(decision.get("reason") or ""),
                "issues": [i for i in (decision.get("issues") or []) if isinstance(i, dict)],
                "passed": verdict == "ok",
                "at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            })
            # 门禁失败 / agent 交回上游

            # 不能按默认映射**自动回退**：那条路把最坏耗时放大到 6 次执行，
            # 且人在关键决策上插不上手。现在一律转黄灯，把「agent 推荐退到哪个阶段」
            # 算出来交给用户定（界面上的下拉默认选中它就是）。
            hb = check_handback(index)
            if hb is not None:
                hb_sid = STAGES[hb]["id"]
                cross_zone = bool(stage.get("gate")) and is_cross_zone_backward(stage["id"], hb_sid)
                hold = (stage["id"] == "figreview" and hb_sid != "drawio") or cross_zone
                reason = ("图阶段发现上游输入异常，等人工确认"
                          if (stage["id"] == "figreview" and hb_sid != "drawio")
                          else (f"{stage['id']} 发现疑似前序域（{stage_zone(hb_sid)}→`{hb_sid}`）"
                                f"问题，已拦截跨域自动回退并转人工/仲裁"
                                if cross_zone else f"{stage['id']} 按 SKILL 交回上游：建议退到 `{hb_sid}`"))
                _halt(stage, reason, "blocked", kind="failure", handback=hb, decision=decision)
                break
            # rubric 的正向出路

            # 其余四个门禁只有"回退"一条路；rubric 多一条：claim 类判词（措辞/摘要/结论表述/
            # 创新点的表达）交给紧随其后的 13Repair-by-rubric-verdict 就地改写，不回退 write 重跑整篇。
            # 这里**不停机**：裁决仍留在 RUBRIC_REVIEW.verdict.json 里，13Repair-by-rubric-verdict 读它当判词。
            #   模型/数值/实现类判词不会走到这儿 —— _rubric_route 遇到它们就改成向后回退，
            #   落到下面的通用 _halt（黄灯，由用户定退到哪个生产阶段）。
            if (stage["id"] in _FIX_HANDOFF_JUDGES and decision.get("target") == "fix"
                    and verdict not in {"ok", "claim_revision"}):
                _reset_rounds_for_new_batch(stage, decision)
                _done = int((state.get("fix_rounds") or {}).get(stage["id"], 0))
                _max_r = _fix_max_rounds(stage["id"])
                if _done >= _max_r:
                    log(f"{stage['name']} 已自动来回修 {_done} 轮仍未过 ⇒ "
                        f"转黄灯交人决定（可回退、可披露，也可再点「再试一次」再加一轮）")
                else:
                    log(f"{stage['id']} 判词为论文侧修改（{len(decision.get('issues') or [])} 项），"
                        f"交 13Repair-by-rubric-verdict 定点改写，改完回本门禁复评"
                        f"（第 {_done + 1} / {_max_r} 轮）")
                    _remember_fix_batch(stage, decision.get("issues") or [])
                    state["stages"][stage["id"]] = "done(conditional)"
                    state["fix_loop_return"] = stage["id"]   # 13 跑完据此跳回本门禁
                    # ⑪/⑫ 的输入指纹只覆盖 `paper/`，但它们的审查面含附录；⑬ 只改附录时
                    # `_review_object_stale` 会误判“没动审查对象”。记下交接时的附录基线，
                    # `_back_to_judge` 用它补这一眼（不把附录并进长期指纹，避免 ⑯ 的合法
                    # 附录改写造成永续环，见 `_appendix_sections_digest`）。
                    state["fix_handoff_appendix"] = _appendix_sections_digest()
                    _save_receipt(stage)
                    _tick(stage["id"])
                    # 用 `STAGE_IDX["fix"]` 而不是 `index += 1`：对 ⑫ 是等价的（⑬ 紧跟其后），
                    #   但 ⑮ 验收 排在 ⑬ **之后** ⇒ 只有显式跳回去才到得了 ⑬。
                    index = STAGE_IDX["fix"]
                    continue
            if verdict not in {"ok", "claim_revision"}:
                if decision.get("reason") == "verdict_stale":
                    # 裁决过期 ≠ 门禁判了不合格。它是**按旧要求**写的（判据/输入在那之后变过：
                    # 改过 `skills/_references/`、门禁 SKILL、或驱动代码），改 `.verdict.json`
                    # 改不动"它是在另一套要求下审出来的"这件事。
                    # 但出路要看**被审的正文动没动**（见 `_build_pending` 那段说明）：
                    d = decision.get("stale_digest") or {}
                    n = len(decision.get("stale_issues") or [])
                    if d.get("artifacts_changed"):
                        why = (f"门禁裁决**过期**：被审的报告在这份裁决之后被改过，"
                               f"findings 指向的文字已经不在现在这份里 —— 只能在新正文上重判"
                               f"（不是它判了不合格，也不是上游的错）。上一轮它查出 {n} 条，仅供参考。")
                    else:
                        why = (f"门禁裁决**过期**：只有做法要求/判据变了，**被审的报告一个字没动** —— "
                               f"它上一轮查出的 {n} 条仍然指着现在这份报告里真实存在的文字，"
                               f"可以当普通回执退给上游，也可以重跑本门禁拿一份按新要求写的裁决。")
                    _halt(stage, why + f"（记录指纹 {str(d.get('recorded'))[-12:]}，"
                                       f"当前 {str(d.get('current'))[-12:]}）",
                          "stale", kind="failure", decision=decision)
                    break
                _halt(stage, f"门禁未通过（{verdict}）：{decision.get('reason', '') or '见回执'}",
                      "blocked", kind="failure", decision=decision)
                rec = (state.get("pending") or {}).get("recommended")
                if rec:      # 计数降级为「这条返修路径被回退过几次」，供面板参考，不再当闸
                    k = f"{stage['id']}->{rec}"
                    state["rounds"][k] = state["rounds"].get(k, 0) + 1
                break
            if verdict == "claim_revision":
                if not any(s["id"] == "write" for s in STAGES[index + 1:]):
                    # ⑮ 验收 这一档（口径：「15 判完给 13 改，正如 12 判完给 13 改一样」）：
                    #   它后面没有写作阶段，但「论文侧定点改写」这件活 ⑬ 就是为它造的 ——
                    #   交给 ⑬、改完跳回 ⑮ 复评（与 ⑫↔⑬ 同一套）。⑮ 自己会**重新编译**
                    #   （SKILL 的 Step 7 编译 + Step 8 逐页视觉），所以跳过 ⑭ 不会留下一份
                    #   旧 PDF；万一 ⑬ 那一改把版式弄坏（补一行表格顶超页），⑮ 判出的
                    #   presentation 类判词目标正是 ⑭ ⇒ 那时才去跑 ⑭，自纠正。
                    _reset_rounds_for_new_batch(stage, decision)
                    _done = int((state.get("fix_rounds") or {}).get(stage["id"], 0))
                    _max_r = _fix_max_rounds(stage["id"])
                    if stage["id"] in _FIX_HANDOFF_JUDGES and _done < _max_r:
                        log(f"{stage['id']} 判词全为论文侧（{len(decision.get('issues') or [])} 项）"
                            f"且本关之后没有写作阶段 ⇒ 交 13Repair-by-rubric-verdict 定点改写，"
                            f"改完回本门禁复评（第 {_done + 1} / {_max_r} 轮）")
                        _remember_fix_batch(stage, decision.get("issues") or [])
                        state["stages"][stage["id"]] = "done(conditional)"
                        state["fix_loop_return"] = stage["id"]
                        state["fix_handoff_appendix"] = _appendix_sections_digest()
                        _save_receipt(stage)
                        _tick(stage["id"])
                        index = STAGE_IDX["fix"]
                        continue
                    if stage["id"] in _FIX_HANDOFF_JUDGES:
                        log(f"{stage['name']} 已自动来回修 {_done} 轮仍未过 ⇒ 转黄灯交人决定")
                        _halt(stage, f"{stage['name']} 的论文侧判词自动来回修已达上限"
                                     f"（{_max_r} 轮）", "blocked",
                              kind="failure", decision=decision)
                        break
                    _halt(stage, "REVISE_CLAIM 缺少后续写作阶段", kind="driver")
                    break
                # 报告名要**跟着当前阶段走**：写死 `RESULT_AUDIT_REPORT.md` 的话，
                #   而 cross（11Cross-question-check）现在也走这条纯 claim 通道 ⇒ ⑨ 会被指去看一份
                #   ⑨ 会被指去看一份跟它无关的报告。用 `stage["report"]`：audit 仍是
                #   RESULT_AUDIT_REPORT.md，cross 就是 CROSS_QUESTION_REVIEW.md。
                hints["write"] = (f"必须逐项落实 {stage['report']} 中的 REVISE_CLAIM；"
                                  f"后续终验须核查。")
            # `_ran_now` 必须在下面那条状态赋值**之前**取。
            #   `_stage_ran_this_round()` 读的就是 `state["stages"][sid]`，而下面那句会把
            #   复用留下的 `done(skip)` 覆盖成 `done` ⇒ 复用的阶段被当成「这一轮真跑过」。
            #   典型形态：⑪结果可信度审计 判 NEEDS_FIX → 回退到 ⑤编码计算
            #   → ②建模设计 被复用，可它的返修台账答的是 ③建模评审 那份回执，而回退时
            #   `_save_feedback` 又把审计的裁决另存进了 feedback/（成了最新的一份）
            #   ⇒ 自检报「receipt 指错了」当场挂起；重试仍是复用 ⇒ **死循环，出不来**。
            _ran_now = _stage_ran_this_round(stage)   # 见该函数的注释：复用不能做收尾自检
            # 状态回写：**只跳过"复用"那一种**（`done(skip)`），别的一律写。
            #   别拿 `_ran_now` 当这里的条件 —— 那个函数的判据是 `status == "done"`，而
            #   **门禁真跑完时状态是 `awaiting_review`**（等裁决，见 `run_stage` 里那句
            #   `"done" if not gate else "awaiting_review"`）⇒ 拿它当条件会把门禁的状态**写漏**，
            #   于是门禁永远停在 `awaiting_review`、面板渲染成 ⏸/黑 —— 看着像"没通过"，
            #   而裁决其实早就 PASS、链早就走到下一阶段了。有人报过
            #   "绘图门禁怎么是黑的、不是通过了吗"，根因就是 `if _ran_now:` 这个条件。
            #   能走到这一行的只有三种：真跑完的非门禁（`done`，写回同值）、**真跑完的门禁**
            #   （`awaiting_review`，必须写）、**复用**（`done(skip)`，不写）；其余路径
            #   （manual / stale / taken-over / waived / rubric→fix）都在上面 `continue` 掉了。
            if state["stages"].get(stage["id"]) != "done(skip)":
                state["stages"][stage["id"]] = ("done(conditional)" if verdict == "claim_revision"
                                                else "done")
            _save_receipt(stage)
            _tick(stage["id"])
            # 门禁的镜像 + 阶段性打包**在这里**：上面所有「否掉 / 过期 / 到顶 / 交回上游」
            #   的出路都已经 `_halt(...)` + `break` 走了，能走到这一行的门禁 = **这一版被认可**
            #   （通过，或判词交给 ⑬ 定点改写走的是更上面那条 `continue`）⇒ 摆进展示区、
            #   收进 `提交作品/最新作品/` 才是诚实的。非门禁阶段在上面（`if not stage.get("gate")`）
            #   已经镜像+打包过，这里只补门禁。
            if stage.get("gate"):
                _snapshot_stage(stage, fig_before)
                _maybe_collect_outputs(stage)
            index += 1
            # 3analysis 收尾自检：题意契约的锚点还指得到原文吗

            # 契约（先写）与建模报告（后定稿）是**同一个阶段的两个产物**，却以必然互相
            # 矛盾的顺序产出 —— 报告一改，契约里逐字引用的原文就找不到了。撞过这种情况：
            # 门禁 4review 在 40 分钟后才拦下，那时 agent 上下文早没了、人也被卡在下一个阶段。
            # 前移到这儿：当场挂起、指名哪几条锚点、也不用白跑一轮 review。
            # 只在**契约文件存在**时才判。这条检查的语义是「你交出去的契约与报告自洽吗」，
            #   缺文件/结构错是**另一类**失败（产物没交），由下游门禁报 —— 那儿的文案本来
            #   就写清了"必须先写该契约"。不这么分的话：断点续跑时 analysis 靠回执被跳过，
            #   这里仍会拿一个"本来就没有契约"的工作区把链拦下（全链用例当场变红）。
            if (stage["id"] == "analysis" and _ran_now and not state["stopping"]
                    and (ROOT / "config/content_quality.json").exists()
                    and (REPORTS / "TASK_CONTRACT.json").is_file()):
                problems = task_contract_issues(ROOT)
                if problems:
                    _halt(stage, f"题意契约自检不过（{len(problems)} 条）：{problems[0]}",
                          "blocked", kind="failure")
                    for p in problems[:6]:
                        log(f"  · {p}")
                    break
            # 返修台账：返修记录**不许自证

            # 「本轮返修复验记录」里写「§15.1 该句改『≤0.98%』」时，那句话本身就是 `≤0.98%`
            # 的一次出现 —— 拿"全文检索"当自检，记录自己把自己证明了。
            # 同一份报告里可能有三处这类假命中：`≤0.98%` / `66600 s` / `M3`+`热供给` 全在版本表
            # 或返修记录里，正文一处未改；还有一种前缀碰撞（要 `q4.moist_max_at_tend`，只加了
            # `..._minus_60s`）。后果是 review 每轮重查、每轮打回，反复返工。
            # 前移到阶段收尾：当场挂起、指名哪条探针是"自证"，不用白跑一轮 review。
            # 与题意契约自检同一个开关约定：只在启用严格模式时生效。
            if (stage["id"] == "analysis" and _ran_now and not state["stopping"]
                    and (ROOT / "config/content_quality.json").exists()):
                problems = receipt_ledger_issues(ROOT)
                if problems:
                    _halt(stage, f"返修台账自检不过（{len(problems)} 条）：{problems[0]}",
                          "blocked", kind="failure")
                    for p in problems[:6]:
                        log(f"  · {p}")
                    break
            if _fix_handoff:
                _act = _back_to_judge(_fix_handoff, unresolved_fix)
                if _act == "halt":
                    break  # 整批仍需复核，留给黄灯重试/回退。
                state["fix_loop_return"] = ""
                state["fix_handoff_appendix"] = ""
                if _act == "back":
                    continue  # 原门禁复评时沿用这一批，直到有效裁决关闭它。
                _clear_fix_batch()
                # "forward"（⑬ 没动稿：判词不属实 / 判它 not_reproduced）⇒ **越过**刚交接的
                # 那一关再往前。从 ⑬ 直接 `index += 1` 走到的是 ⑭，再往前就**又撞回 ⑮** ⇒
                # 而 ⑮ 读到的还是那份没变的裁决 ⇒ 再交接 ⑬ …… 无界空转。
                # 只有审查对象未变且必做判词已核实结案时才 forward；已跑过的阶段无需重做。
                # 但"没跑过"的不算（暂停之后续跑就会撞上）：
                #   交接单可能来自**排在 ⑬ 前面**的门禁（⑪ 跨问一致性 / ⑫ 评分标终审）——
                #   ⑪ 交接时 `index` 被直接指到 ⑬，**⑫ 从没跑过**；此时 `forward` 的
                #   `max(index + 1, 11 + 1)` = `max(14, 12)` = 14 ⇒ 直接落到 ⑭，
                #   **⑫ 一次都不评**，尾段「收尾不再重判任何判官」⇒ 此后永远不跑。
                #   所以这里改成：**只跳过已经跑过（done*）的阶段**，第一个没跑过的就回去跑它。
                _after = STAGE_IDX[_fix_handoff] + 1
                while (_after < index
                       and str(state["stages"].get(STAGES[_after]["id"], "")).startswith("done")):
                    _after += 1
                # `_after < index` 不成立时（交接的是 ⑫ 自己、或中间全跑过了）保持原语义，
                # 也就不会把 `index` 指回 ⑬ 自己而空转。
                index = _after if _after < index else max(index + 1, _after)
        # **收尾不再重判任何判官**。
        #   原循环的用途是「谁在成稿上做的判断，其结论必须对应当前版本」——但新顺序里排在
        #   内容判官之后的是 ⑫评分标终审 / ⑬按评分判词返修 / ⑭排版与版式，它们只**打磨措辞与版式**：
        #   口径：「11 过后，已经表示正文就是没问题了，12 和 13 只是打磨一下语句，那肯定和
        #   之前做的对不上啊」⇒ 用"文件字节变了"把 ⑩⑪ 拉回来重判，就是把打磨当成改内容
        #   （每轮多三次门禁复评、每次十几分钟，而它们判的东西一个字没变）。
        #   兜底没丢：⑮验收 本来就排在 ⑭ 之后、⑯Demo 之前（⑯ 还会往
        #   `paper_appendix/` 补一节 demo 展示，见 `_open_demo_page` 上面那段 —— 那是**新增展示**，
        #   不改已有推导，与打磨同性质）；⑫ 的复评由
        #   ⑫↔⑬ 环路负责（见 `_back_to_judge`）；⑬ 的处置对账由 `read_fix_dispositions` 负责。
        #   痕迹：被打磨过的内容判官进 `state["layout_superseded"]`，面板上看得见、需要时可手动重跑。
        if index == len(STAGES) and not state["stopping"] and not state["halt_gate"]:
            if _collect_outputs() is False:
                _halt(STAGES[-1], "交付包收集失败", "failed", kind="driver")
            else:
                normal_end = True
                state["run_completed"] = True
                # 整链跑完 → 把 ⑯ 产出的 demo 用系统默认浏览器打开。
                # 放在 `run_completed` **之后**：面板的状态与"自动开"是同一件事的两面，
                # 先置位再开浏览器，即使开失败，前端该弹的赠言浮层照弹。
                _open_demo_page()
    except Exception as exc:
        if state.get("run_id") == my_run:
            _halt(STAGES[min(index, len(STAGES) - 1)], _driver_exc_text(exc), "failed", kind="driver")
    finally:
        # A new chain may have replaced this one while its last stage was still
        # finishing.  The old chain must not clear the new chain's running/cur
        # flags or its stage timers — doing so makes /api/pause answer
        # "链没在跑" while an agent is still alive.
        if state.get("run_id") != my_run:
            log(f"⚠️ 旧链 run_id={my_run} 收尾：状态已归新链 "
                f"run_id={state.get('run_id')}，不覆盖 running/cur/阶段计时")
        else:
            state["running"] = False
            state["cur"] = None
            if state["run_start"]:
                state["elapsed_base"] = round(float(state["elapsed_base"]) + time.time() - state["run_start"], 1)
                state["run_start"] = None
            for sid in state["stage_t"]:
                _finalize_stage(sid)
            state["progress"]["done"] = sum(str(v).startswith("done") for v in state["stages"].values())
            # 按的是「暂停」→ 停到**黄灯**，不是硬停。
            #   硬停会把链丢在一个没有决策入口的死状态里：产物停在半路，人却只能干看着，
            #   要接着做只能重新点「开始全链」（还得自己猜从哪续）。转黄灯后，
            #   面板上就能直接选「再试一次 / 回退到某阶段 / 接受并披露 / 我已手工修好」。
            if state.pop("pause_to_halt", False) and not normal_end and not state["halt_gate"]:
                try:
                    _halt(STAGES[min(index, len(STAGES) - 1)],
                          "你按了暂停：下面是停在这一步的上下文，接着选下一步",
                          "paused", kind="paused")
                except Exception as exc:
                    log(f"（暂停转黄灯失败，按硬停处理：{exc}）")
            # 一键托管：走到这里 `state["running"]` 已经是 False ⇒ 可以安全地落实
            #   （回退 + 起新链）。置位见 `_halt`；超时那一档在 `_call` 的看门狗里当场落实。
            if state.pop("autopilot_armed", False):
                try:
                    await _autopilot_fire()
                except Exception as exc:                    # noqa: BLE001 —— 托管绝不拖垮收尾
                    log(f"⚠️ 托管自动执行异常（已转人工）：{exc}")
            _clock_persist()
            emit("state", state2dict())
            emit("end", state2dict())
            log("链完成并收集交付物" if normal_end else "链停止或挂起；未产生本轮正式交付")


def state2dict():
    el = float(state.get("elapsed_base", 0.0) or 0.0)
    if state.get("run_start"):
        el += time.time() - state["run_start"]
    elapsed = round(el, 1)
    return {"running": state["running"], "cur": state["cur"], "run_id": state["run_id"],
            "stages": dict(state["stages"]), "stage_t": {k: dict(v) for k, v in state["stage_t"].items()},
            "progress": dict(state["progress"]), "rounds": dict(state["rounds"]),
            # 本次链运行的跨内核阶段用量与费用汇总；逐次明细仍保存在 runtime/cost.jsonl。
            "cost_by_stage": {k: dict(v) for k, v in (state.get("cost_by_stage") or {}).items()},
            "elapsed_total": elapsed,
            # 做法要求变过、但产物没重跑的已完成阶段。**必须暴露** —— 不暴露就是静默放行。
            "stale_instr": sorted(state.get("stale_instr") or []),
            # 只被 ⑭ 版式改过、因此**免于重判**的内容判官。必须暴露 —— 不暴露就是静默放行
            # （用户口径见 _layout_superseded 那段：需要时从该阶段手动重跑）。
            "layout_superseded": sorted(state.get("layout_superseded") or []),
            # 日志写文件失败过几次 —— 不暴露就又是"静默丢证据"（见 log() 的注释）。
            "log_write_errors": list(state.get("log_write_errors") or [])[-5:],
            # 一键托管开着没有 —— 前端那个按钮的高亮全靠它（不暴露的话刷新后按钮会显示成关的，
            # 而驱动其实还在托管，两边说的不是一回事）。
            "autopilot": bool(state.get("autopilot")),
            "run_completed": state["run_completed"], "halt_gate": state.get("halt_gate", False),
            "halt_reason": state.get("halt_reason", ""),
            # 人工决策（黄灯）：pending 是前端渲染面板的唯一依据
            "pending": state.get("pending"),
            "upstream_reviews": _current_upstream_reviews(),
            # 各阶段的轻微/可选项。带 pending 的那些已经进了面板，这里另外暴露是为了
            # **判词全部通过（只剩轻微项）时也看得见** —— 那时没有黄灯，面板不出现。
            "advisories": {k: v for k, v in (state.get("adv_by_stage") or {}).items() if v},
            # 各阶段**未解决的门禁判据**（会阻断的那批）。与 `advisories` 同一套口径暴露 ——
            # 面板把两者分段显示：判据在上、建议在下。
            "issues": {k: v for k, v in (state.get("issues_by_stage") or {}).items() if v},
            # 判词留档（过没过都记）：面板 📝 用它显示"这一关最终判了什么"。
            "verdicts": {k: v for k, v in (state.get("verdict_by_stage") or {}).items()
                         if v and k in _gate_stage_ids()},
            # 产物落在哪、归档会叫什么名字。工具栏要显示它 —— 路径是用户选的，得能一眼看到。
            "delivery": _delivery_status(),
            # 「清理全部残留」按钮的显隐依据（只在整链跑完且还有残留时为真）
            "can_cleanup": _can_cleanup(),
            "retry_cap": dict(state.get("retry_cap") or {}),
            "attempts": dict(state.get("attempts") or {}),
            "board_counts": _build_kanban_board()["counts"],
            "log": list(state["log"])[-200:]}


def _kanban_issue_card(stage, item, *, col: str, rounds: int, max_rounds: int, kind: str = "gate") -> dict:
    """将一条门禁判词/建议/挂起项归一化成前端看板卡片。"""
    sid = str(stage["id"])
    rep = str(stage.get("report") or "")
    report_rel = rep if rep.startswith("paper") else (f"reports/{rep}" if rep else "")
    if isinstance(item, dict):
        iid = str(item.get("id") or item.get("check_id") or "")
        tier = str(item.get("tier") or item.get("severity") or ("optional" if kind == "advisory" else "must"))
        target = str(item.get("target") or item.get("category") or "")
        summary = str(item.get("summary") or item.get("message") or item.get("reason") or "").strip()
        evidence = str(item.get("evidence") or item.get("quote") or "").strip()
        fix_hint = str(item.get("fix") or item.get("suggestion") or "").strip()
    else:
        iid = ""
        tier = "optional" if kind == "advisory" else "must"
        target = ""
        summary = str(item or "").strip()
        evidence = ""
        fix_hint = ""
    return {
        "id": iid or f"{sid}:{abs(hash(summary)) % 100000}",
        "kind": kind,
        "column": col,
        "tier": tier,
        "stage_id": sid,
        "stage_name": stage.get("name") or sid,
        "report": report_rel,
        "target": target,
        "rounds": rounds,
        "max_rounds": max_rounds,
        "summary": summary or f"{stage.get('name') or sid} 门禁项",
        "evidence": evidence,
        "fix_hint": fix_hint,
    }


def _build_kanban_board() -> dict:
    """聚合各门禁未结清/已闭环判词与 ⑦ 图表任务卡片，生成 4 泳道看板。"""
    columns = {"ready": [], "running": [], "blocked": [], "done": []}
    advisories = []
    stage_by_id = {s["id"]: s for s in STAGES}
    issues_map = state.get("issues_by_stage") or {}
    verdict_map = state.get("verdict_by_stage") or {}
    adv_map = state.get("adv_by_stage") or {}
    fix_rounds = state.get("fix_rounds") or {}
    pending = state.get("pending") if isinstance(state.get("pending"), dict) else None
    pend_sid = str(pending.get("stage") or "") if pending else ""
    cur_sid = str(state.get("cur") or "")
    is_running = bool(state.get("running"))
    fix_ret = str(state.get("fix_loop_return") or "")

    for s in STAGES:
        sid = s["id"]
        rounds = int(fix_rounds.get(sid, 0) or 0)
        max_r = _fix_max_rounds(sid)
        gate_spec = str(s.get("gate") or "")
        gate_target = gate_spec.split("->", 1)[1].strip() if "->" in gate_spec else ""
        active_for_sid = is_running and (
            cur_sid == sid
            or (gate_target and gate_target != "fix" and cur_sid == gate_target)
            or (cur_sid == "fix" and fix_ret == sid)
        )
        raw_issues = list(issues_map.get(sid) or [])
        if raw_issues:
            if (pend_sid == sid and pending) or rounds >= max_r:
                col = "blocked"
            elif active_for_sid:
                col = "running"
            else:
                col = "ready"
            for item in raw_issues:
                columns[col].append(_kanban_issue_card(
                    s, item, col=col, rounds=rounds, max_rounds=max_r, kind="gate"
                ))
        elif pend_sid == sid and pending:
            pend_issues = list(pending.get("issues") or [])
            if pend_issues:
                for item in pend_issues:
                    columns["blocked"].append(_kanban_issue_card(
                        s, item, col="blocked", rounds=rounds, max_rounds=max_r, kind="gate"
                    ))
            else:
                columns["blocked"].append(_kanban_issue_card(
                    s,
                    {
                        "id": f"pending-{sid}",
                        "tier": "fatal" if pending.get("kind") in {"failure", "driver"} else "must",
                        "target": str(pending.get("target") or "人工决策"),
                        "summary": str(pending.get("reason") or "等待人工决策"),
                    },
                    col="blocked", rounds=rounds, max_rounds=max_r, kind="gate"
                ))

        vd = verdict_map.get(sid)
        if isinstance(vd, dict) and vd.get("passed") and not raw_issues and pend_sid != sid:
            rep = str(s.get("report") or "")
            report_rel = rep if rep.startswith("paper") else (f"reports/{rep}" if rep else "")
            columns["done"].append({
                "id": f"{sid}-pass",
                "kind": "gate",
                "column": "done",
                "tier": "done",
                "stage_id": sid,
                "stage_name": s.get("name") or sid,
                "report": report_rel,
                "target": "已通过",
                "rounds": rounds,
                "max_rounds": max_r,
                "summary": f"{s.get('name') or sid} 门禁已通过（{vd.get('status') or 'PASS'}）",
                "evidence": str(vd.get("at") or ""),
                "fix_hint": "",
            })

        for item in list(adv_map.get(sid) or []):
            advisories.append(_kanban_issue_card(
                s, item, col="advisory", rounds=rounds, max_rounds=max_r, kind="advisory"
            ))

    fig_board_path = REPORTS / "FIGURE_BOARD.json"
    if fig_board_path.is_file():
        try:
            fb = json.loads(fig_board_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            fb = None
        if isinstance(fb, dict):
            draw_stage = stage_by_id.get("drawio") or {"id": "drawio", "name": "技术路线图"}
            for card in (fb.get("cards") or []):
                if not isinstance(card, dict):
                    continue
                fid = str(card.get("figure_id") or "").strip()
                if not fid:
                    continue
                st = str(card.get("status") or "")
                col = "done" if st == "done" else "blocked"
                warns = [str(w) for w in (card.get("warnings") or []) if w]
                columns[col].append({
                    "id": f"fig:{fid}",
                    "kind": "figure",
                    "column": col,
                    "tier": "done" if col == "done" else "fatal",
                    "stage_id": "drawio",
                    "stage_name": draw_stage.get("name") or "技术路线图",
                    "figure_id": fid,
                    "image": str(card.get("image") or ""),
                    "report": "reports/FIGURE_BOARD.json",
                    "target": f"耗时 {card.get('elapsed_s', 0)}s",
                    "rounds": 0,
                    "max_rounds": 0,
                    "summary": f"{fid}（{fb.get('mode', 'preview')}）"
                               + (f" · {len(warns)} 条提醒" if warns else ""),
                    "evidence": str(card.get("error") or (warns[0] if warns else "")),
                    "fix_hint": "",
                })

    arbs = arbitrator.load_arbitration_log(ROOT)
    for idx_a, arb in enumerate(arbs[-20:]):
        if not isinstance(arb, dict):
            continue
        asid = str(arb.get("stage") or "")
        astage = stage_by_id.get(asid) or {"id": asid, "name": asid}
        verdict_a = str(arb.get("verdict") or "ESCALATE_HUMAN")
        is_red = bool(arb.get("is_redline"))
        col_a = "blocked" if (verdict_a == "ESCALATE_HUMAN" and is_red) else "done"
        columns[col_a].append({
            "id": f"arb:{idx_a}:{asid}",
            "kind": "arbitration",
            "column": col_a,
            "tier": "fatal" if (verdict_a == "ESCALATE_HUMAN" and is_red) else ("must" if verdict_a == "LOCAL_REPAIR" else "done"),
            "stage_id": asid,
            "stage_name": astage.get("name") or asid,
            "report": "reports/ARBITRATION_LOG.json",
            "target": str(arb.get("local_target") or verdict_a),
            "rounds": 0,
            "max_rounds": 0,
            "summary": f"[{verdict_a}] {arb.get('rationale') or ''}",
            "evidence": str(arb.get("repair_hint") or arb.get("reason") or ""),
            "fix_hint": str(arb.get("repair_hint") or ""),
        })

    zones_summary = []
    for zid, zlabel, sids in ZONES:
        z_states = [state["stages"].get(zsid, "idle") for zsid in sids]
        z_done = sum(1 for st_v in z_states if str(st_v).startswith("done"))
        zones_summary.append({
            "id": zid,
            "label": zlabel,
            "stages": list(sids),
            "done": z_done,
            "total": len(sids),
            "complete": z_done == len(sids),
        })

    counts = {
        "ready": len(columns["ready"]),
        "running": len(columns["running"]),
        "blocked": len(columns["blocked"]),
        "done": len(columns["done"]),
        "advisory": len(advisories),
        "active": len(columns["ready"]) + len(columns["running"]) + len(columns["blocked"]),
    }
    return {
        "schema_version": 1,
        "columns": columns,
        "advisories": advisories,
        "zones": zones_summary,
        "arbitrations": arbs[-20:],
        "counts": counts,
    }

# 质量护栏清单（前端"质量护栏"面板；以后加护栏=在此加一行）

GUARDRAILS = [
    {"g": "门禁/审查", "items": [
        {"n": "建模门禁 ③ review", "d": "数学/题意/机理/数据 4 维独立子 agent 评审；两轮修复仍失败则挂起，缺失或冲突裁决不放行"},
        {"n": "结果审计 5Result-credibility-audit", "d": "先独立复核代码实现是否等于建模公式/规则，再拦泄漏(训练/测试)、小样本高 AUC 虚高、非识别点值当结论、可复现性抽查"},
        {"n": "跨问一致 ⑪ cross", "d": "全链符号/口径/数值自洽；抓论文与 code 矛盾"},
        {"n": "数学论证 10Math-proof-gate", "d": "只审论文：论文公式/措辞 vs ⑤ 已认证设计/代码；定理/命题/证明字样须带可复核等式推导+前提声明；禁仿真代证明；不重做代码实现审计；REVISE(回 write)"},
        {"n": "终验 15Verification", "d": "编译/版式/终件一致性/提交包完整性终检"},
        {"n": "成稿风味门禁 12Rubric-final", "d": "只读 ③/⑤/⑥/⑩/⑪ 的最终裁决并信任；只判 AI 痕迹、"
                                       "论文呈现与论文侧合规红线，产出严重/中等/轻微三级判词；只报证伪不掉的项；"
                                       "论文侧交 13Repair-by-rubric-verdict 就地改，不回退生产阶段"},
        {"n": "按评分判词返修 13Repair-by-rubric-verdict", "d": "只做论文侧（措辞/结构/摘要/结论表述）。动手前逐条复核判词属实，"
                                      "不属实的记 not_reproduced 不动稿；主观第一人称按论文语言（中文「本文」，英文 this paper/we）。"
                                      "模型/数值类判词不由本阶段处理"},
    ]},
    {"g": "质量纪律", "items": [
        {"n": "诚实降级", "d": "不夸大结论；标签循环/依据不足如实写明，可执行交付并置(REVISE_CLAIM)"},
        {"n": "任务交付完备性", "d": "不因统计不显著/方差大/样本少回避题面要求的产出物；负结果转译成可执行策略"},
        {"n": "数学结构挖掘", "d": "进代码前先找单调/凸/可分/对偶结构；定理须被用到、防假定理"},
        {"n": "数学推理双层验证", "d": "独立反证复核(子 agent 找反例/重推) + 数值交叉探测(单调/凸/判据/上界抽查)，出反例即退回"},
        {"n": "经验结论对照 code 输出", "d": "write 不沿用建模前旧推测句；凡由算才知的结论先对 outputs 核实"},
        {"n": "写作用词规范", "d": "论文用学术语，禁 harness 术语泄漏(速查卡/审计/交付/口径等)，定稿自检"},
    ]},
    {"g": "工程能力", "items": [
        {"n": "非破坏暂存 cache", "d": "回退/打断前产物移入 cache/ 可恢复，不误删；断点续跑"},
        {"n": "看门狗判活", "d": "ctypes 查 EST/CPU 区分假死与长计算，300s 静默强杀重试"},
        {"n": "技术路线图 ⑦ drawio", "d": "⑧ 绘图门禁之前产出 fig_roadmap + 各问流程（问题路由树 / X 问泳道 + matplotlib 兜底）"},
        {"n": "交互落地 16Web-demo", "d": "PDF 定稿后产出可运行交互工具 + UI 截图入论文"},
        {"n": "全阶段计时", "d": "总耗时 + 每阶段耗时实时显示"},
    ]},
]

@app.get("/api/guardrails")
async def guardrails():
    return {"groups": GUARDRAILS}

class StartReq(BaseModel):
    stages: list[str] | None = None   # None=全链；或指定子集 id
    output_dir: str | None = None     # 产物路径；None/空/项目根 → <根>/产物/
    problem_id: str | None = None     # 兼容旧配置/测试
    template: str | None = None       # 模板族 id；None=沿用配置，空=默认
    team_number: str | None = None    # 英文赛事队号（如 2600001）
    problem_chosen: str | None = None # 英文赛事选题（auto 或 A-F）
    contest_year: str | None = None   # 英文赛事年份（如 2026）
    # from_stage：**从哪个阶段起跑**（缺省 = ① 开始，靠回执逐级复用）。
    # 为什么要有它：不设起点时 `run_all` 的起点恒为 0，
    #   于是"从 ⑨ 重跑"实际是"从 ① 走一遍、靠回执跳过"—— 而**上游门禁会把它拦下来**：
    #   复用的门禁若裁决过期（`gate_result == "UNVERIFIED"`），`run_all` 会当场把它**真跑一遍**
    #   （见那里 `if verdict == "UNVERIFIED"` 那段）。上游那些问题不必再管
    #   （「回到 9 才对」），而"从所选阶段重跑"这个按钮的字面意思本来就是"从那里开始"。
    from_stage: str | None = None


def _set_start_index(i):
    """记下本轮**从第几个阶段起跑**（下标级）；返回该下标。**顺带丢掉"起点之前"那盏黄灯。**

    为什么顺手丢：链这一轮**不会**走到起点之前（起点已明确选在这里），留着那盏灯
      等于在面板上挂一个关于"链永远不去的那一步"的问题 —— 点它还回 409（`running=True`），
      看着像界面坏了（点「暂停→清空→从 ⑨ 重跑」后，⑤ 的 paused 黄灯会留在面板上）。
      只丢**起点之前**的：起点及其之后的黄灯照留 —— 链真的会走到它，那是真问题。
    """
    i = max(0, min(int(i or 0), len(STAGES)))
    # ⓪ 读题还没确认时，**不许从它后面起跑**（口径：「确认后才能跑」）。
    #   为什么必须拦：那时 `request/` 里还是**没定稿**的输入 —— 题面可能还是机械抽取那份、
    #   附件还堆在 `_inbox/` 里没各就各位。从 ① 起跑等于拿半成品开跑，而后面每一步都建在
    #   "题读对了"这个假设上，最后交付出去才发现附件不全/题意理解偏了 —— 那时候返工是小时级。
    #   只拦"从 ⓪ 之后起跑"：从 ⓪ 起跑（含上传后的自动起跑）正是**产生**那份确认的路径，
    #     拦了它这个功能就永远启动不了。确认过之后 `_intake_unconfirmed()` 自动为假 ⇒ 不拦。
    if _intake_transaction_path().exists():
        raise HTTPException(409, "读题确认正在恢复，请在 ⓪ 的面板继续提交本批原件")
    if i > STAGE_IDX["intake"] and _intake_unconfirmed():
        raise HTTPException(
            409, "这批上传的原件**还没确认读题结果**（`request/_inbox/` 里还有东西）——"
                 "请先在面板的 ⓪ 读题那盏灯上核对并点「✓ 确认并开始跑链」，"
                 "或者从 ⓪ 重跑让 AI 重读一遍。"
                 "现在从后面起跑，用的是没定稿的题面与还没各就各位的附件。")
    p = state.get("pending") or {}
    psid = p.get("stage")
    if i > STAGE_IDX["fix"] and psid == "fix" and p.get("fix_handoff") and p.get("fix_required"):
        raise HTTPException(409, "⑬仍有必做判词待复核。请先处理返修黄灯，再开始后续阶段。")
    state["start_index"] = i
    if not i:
        return i
    if psid in STAGE_IDX and STAGE_IDX[psid] < i:
        log(f"↪️ 本次从「{STAGES[i]['name'] if i < len(STAGES) else '链尾'}」起跑 ⇒ "
            f"丢弃起点之前的黄灯（{STAGES[STAGE_IDX[psid]]['name']}）—— 这一轮不会走到那一步。")
        _set_pending(None)
        state["halt_gate"] = False
        state["halt_reason"] = ""
        state["stages"][psid] = "idle"
    return i


def _set_start_from(sid):
    """`_set_start_index` 的阶段名版本（`from_stage` 那条路用）。"""
    return _set_start_index(STAGE_IDX[sid] if sid else 0)


@app.get("/api/start/preflight")
async def start_preflight(from_stage: str | None = None):
    """给「从所选阶段重跑」的**清空确认框**用：先问清这一轮能不能从该阶段起跑。

    为什么要在清空之前问：`/api/redo` 会先把该阶段及之后的产物移进 cache，然后前端
    才调 `/api/start`；输入已变更时 `/api/start` 返回 409 —— 用户已经确认过清空，
    却只看到「已清空，但没能开始」。这里把同一判据提前，界面就能在**动手前**把
    「只能从 ① 起跑」说清楚，用户点取消则一个文件都不动。

    只读判断，不修改任何状态；`from_stage` 为空/⓪ 读题 时永远允许（全链本来就会重新
    建立输入版本并归档旧产物）。
    """
    if from_stage is not None and from_stage not in STAGE_IDX:
        raise HTTPException(400, f"未知阶段 {from_stage}")
    reason = _late_start_block_reason(from_stage)
    return {"ok": reason is None, "detail": reason or ""}


@app.post("/api/start")
async def start(req: StartReq):
    if state["running"]: raise HTTPException(400, "已在运行")
    # 「不归档删除本题」正在跑 ⇒ 别起链（见 `wipe_problem` 开头那段独占闸的说明）。
    #   300 秒自动失效：万一那次删除半路挂了没清掉标志，也不该把起链永久锁死。
    if time.time() - (state.get("wiping_at") or 0.0) < 300:
        raise HTTPException(409, "正在删除本题的产物 —— 等它跑完再起链")
    if req.stages is not None:
        raise HTTPException(400, "当前只支持全链运行；请使用阶段重跑接口选择续跑起点")
    if req.from_stage is not None and req.from_stage not in STAGE_IDX:
        raise HTTPException(400, f"未知阶段 {req.from_stage}")
    # 输入变了就不能从中间起跑：旧产物已不适用于当前输入，而这一轮又不会跑上游。
    #   这里返回 409 让前端 alert，不静默改回 ①（不替用户做“跑全链”的决定）。
    #   注意：只在 **输入摘要真的变了/没有版本记录** 时拦；正常改代码/报告后 ⑨→⑯ 不受影响。
    _late_block = _late_start_block_reason(req.from_stage)
    if _late_block:
        raise HTTPException(409, _late_block)
    # 没找到模型配置也要**留一行**：面板在那之前已经弹过确认框（只提示不硬拦），
    #   这里管的是托管/命令行起链那条路 —— 出问题时日志里得看得出"这一轮压根没配密钥"。
    #   判据与开屏页/`_model_config_note()` 同一份（看生效值，不是看 .env 有没有那个文件）。
    _mc = _model_config_status()
    if not _mc["configured"]:
        log(f"⚠️ 当前 {_mc.get('kernel') or '模型'} 内核没有可用配置（缺 {'、'.join(_mc['missing'])}）。照常起链。")
    _set_start_from(req.from_stage)
    # 产物设置随本轮生效并落盘（下次打开页面还在）。
    if (req.output_dir is not None or req.problem_id is not None or req.template is not None
            or req.team_number is not None or req.problem_chosen is not None
            or req.contest_year is not None):
        cfg = _delivery_config()
        pid = cfg["problem_id"] if req.problem_id is None else req.problem_id
        tpl = cfg["template"] if req.template is None else str(req.template).strip()
        if tpl and tpl not in {t["id"] for t in _paper_templates()}:
            raise HTTPException(400, f"未知模板：{tpl}")
        team_no = cfg["team_number"] if req.team_number is None else req.team_number
        prob_ch = cfg["problem_chosen"] if req.problem_chosen is None else req.problem_chosen
        c_year = cfg["contest_year"] if req.contest_year is None else req.contest_year
        team_no, prob_ch, c_year = _validate_contest_meta(team_no, prob_ch, c_year)
        # 先校验题目标识再落盘：含 Windows 保留字符的标识一旦进配置，
        #   之后每一次回退/清空都会 500。P1 起面板不再填它，但旧配置/CLI 仍要挡。
        if str(pid or "").strip():
            from lib.delivery.core import delivery_name
            try:
                delivery_name(pid)
            except ValueError as exc:
                raise HTTPException(400, f"题目标识不能这么写：{exc}")
        try:
            _save_delivery_config(cfg["output_dir"] if req.output_dir is None else req.output_dir,
                                  pid, tpl, team_number=team_no,
                                  problem_chosen=prob_ch, contest_year=c_year)
            if (req.template is not None or req.team_number is not None
                    or req.problem_chosen is not None or req.contest_year is not None) and tpl:
                _write_effective_profile(tpl)
        except OSError as exc:
            raise HTTPException(400, f"产物设置写不进去：{exc}")
    # 全链重开才清「临时延长」与决策遗留。run_all 绝不清 retry_cap（见那里的注释）。
    state["retry_cap"] = {}
    state["seed_hints"] = {}
    state["attempts"] = {}
    state["force_retry"] = None
    state["running"] = True
    threading.Thread(target=lambda: asyncio.run(run_all()), daemon=True).start()
    return {"ok": True}

# 每阶段的产物（用于"从某阶段重跑"时清其后）
ARTIFACTS = {
    # ⓪ 读题的两个产物：人读的报告 + **机读的提案**。提案必须一起列进来 —— 否则
    #   `_output_digest` 管不住它（改了它回执照样算新鲜），而确认页读的正是它。
    "intake": ["reports/INTAKE_REPORT.md", "reports/INTAKE.json"],
    "literature": ["reports/LITERATURE_DIRECTION.md"],
    # 3analysis 有两个**以上**产物，别只列报告：题意契约与返修台账都是它写的，
    #   回退/清空时漏掉它们，新的一轮就会在旧契约/旧台账上开跑 ——
    #   台账尤其危险：旧台账答的是旧回执，新的一轮若没写台账，`check_receipts` 会拿
    #   旧的那份去核对，要么假通过、要么因为"答错回执"把全新的一轮当场挂起。
    "analysis": ["reports/ANALYSIS_MODELING_REPORT.md", "reports/TASK_CONTRACT.json",
                 "reports/RECEIPT_LEDGER.json", "reports/INNOVATION_LEDGER.json",
                 "reports/METHODS.json"],
    # 下游各写自己的 sidecar：design 台账不再被 ④⑥⑨ 改写（否则 ② 回执每轮自失效）。
    "review": ["reports/MODELING_REVIEW_REPORT.md"],
    # ④ 的数据与事实层（与 ⑦ 解耦）：数据包 / DATA_MANIFEST / 数据锁。spec 是 ⑦ 的
    #   视觉契约，不在 ④ 这里；`figures/*.lock.json` 是**通配**，`_expand_rels()` 会
    #   展开成具体文件，没有锁时它不产生记录。
    "code": ["reports/RESULTS_REPORT.md", "reports/FIGURE_TASKS.md",
             "reports/CLAIMS.json", "reports/panel_candidates.json",
             "reports/INNOVATION_MEASUREMENT.json",
             "reports/IMPLEMENTATION_CONTRACT.json", "reports/IMPLEMENTATION_EVIDENCE.json",
             "reports/IMPLEMENTATION_NOTES.json",
             "reports/PROBLEM_CONTRACT.json",
             "figures/data", "figures/DATA_MANIFEST.json", "figures/*.lock.json",
             "code", "results"],
    # ⑦ 的产物是**视觉编码 + 数据图渲染 + 非数据图**。spec 归 ⑦；数据包/manifest/lock
    #   是 ④ 的产物，不在 ⑦ 这里（回退 ⑦ 不该搬数据层）。
    "drawio": ["reports/DRAWIO_REPORT.md", "reports/FIGURE_PLAN.md", FIGURE_COLOR_PLAN,
               "reports/CLAIMS.json", "reports/figure_map.json",
               "reports/panel_plan.json", "reports/VISUAL_REVIEW.md",
               "reports/panel_shortlist.json", "reports/synth_registry.json",
               "reports/METHOD_INVENTORY.json", "reports/MECHANISM_DECISIONS.json",
               "figures/spec",
               "figures/make_figures.py", "figures/make_composites.py",
               "figures/composite_plan.json",
               "figures/make_geometry_3d.py", "figures/make_roadmap.py",
               "figures/manifest.json", "figures/source_data",
               "figures/*.meta.json", "figures/*.pdf", "figures/*.png",
               "figures/*.svg",
               "figures/fig_roadmap.png", "figures/fig_roadmap.pdf",
               "figures/fig_geometry*.png", "figures/fig_geometry*.pdf"],
    # `FIGURE_POLISH_QUEUE.json` 是 ⑧ 写给 ⑦ 的**跨阶段交办单**，刻意不列在这里：
    #   回退到 ⑦ 时若把它当 ⑧ 的产物暂存走，⑦ 就看不到要改哪几张图了。
    #   它由 `_EXTRA_INPUT_PATHS["drawio"]` 进 ⑦ 的输入；整链清理时随 reports/ 一起归档。
    "figreview": ["reports/FIGURE_REVIEW_REPORT.md"],
    "robustness": ["reports/ROBUSTNESS_REPORT.md", "reports/INNOVATION_ROBUSTNESS.json"],
    "audit": ["reports/RESULT_AUDIT_REPORT.md", "reports/INNOVATION_AUDIT.json",
              "reports/IMPLEMENTATION_AUDIT.json"],
    # write/format 现在管**两个** LaTeX 工程：paper/（正文）与 paper_appendix/（附录A）。
    # 附录是独立编译的第二个 PDF，`A_code`/`\appendixBcn` 那条「源码排进论文」的路已按用户
    # 要求去掉（源码改以散装 .py 提交）。
    # 提交清单与运行说明.md 也在这里：⑨ 是第一声明者（停在 ⑨ 就是完整稿，
    # 正文末页 P32 的清单表不该等到 ⑭ 才填）。
    # 回退到 ≤⑨（或整链清空）时会连它们一起暂存；⑭ 的「读着清单再修补」重跑不搬。
    "write": ["paper", "paper_appendix", "reports/SUBMISSION_MANIFEST.json", "运行说明.md",
              "reports/AI_TOOL_USAGE.json", "reports/INNOVATION_PAPER.json"],
    # format 的产物是**整个 paper/**（导言区 + 各节版式 + 编译出的 PDF），
    # 回退/暂存时与 write 同样处理：整目录进 cache/。
    # 提交清单 / 正文末页清单表 / 运行说明.md 由 ⑨ 首产；它负责**对账与修补**
    # （所以仍声明在这里：镜像里该看到它对过账的那一份；own_only 下不重复暂存）。
    "format": ["reports/FORMAT_REPORT.md", layout_review.REPORT_REL, "paper", "paper_appendix",
               "reports/SUBMISSION_MANIFEST.json", "运行说明.md"],
    "mathproof": ["reports/MATH_PROOF_REPORT.md"],
    "cross": ["reports/CROSS_QUESTION_REVIEW.md"],
    "verify": ["reports/VERIFY_REPORT.md"],
    "rubric": ["reports/RUBRIC_REVIEW.md"],
    # ⑬ 的判词可能落在附录（实测 R7-01/R8-01 都在 A_appendix.tex）。这里仍只声明
    # `paper/`：附录归 write/format 的产物，且 ⑯ 会合法改写它；⑬ 改附录的“是否要回评”
    # 由 `fix_handoff_appendix` 交接基线判（见 `_appendix_sections_digest`），
    # 不靠把整个附录并进 ⑬ 的产物指纹（那会被 ⑯ 的改写误伤）。
    "fix": ["reports/FIX_REPORT.md", "reports/FIX_REPORT.json", "paper"],
    # demo 也写 `paper_appendix/`：把首屏截图安成附录第一页的图 A1 并重编
    # 附录A.pdf。这是本阶段唯一的"越界"产物（契约如此要求）；正文 `paper/` 仍然不碰。
    # ⑯ 是链尾阶段，没有下游会接管 `paper_appendix`，所以不必进 `_PAPER_OWNED_STAGES`。
    "demo": ["reports/DEMO_REPORT.md", "demo", "paper_appendix"],
}
STAGE_IDX = {s["id"]: i for i, s in enumerate(STAGES)}

# 产物里**含整份 `paper/`** 的非门禁阶段 ⇒ 它们会被后继阶段合法改写（⑭ 的版式手术落进
# `paper/_base/` 与 `paper/sections/*.tex`），产物指纹必然对自己的回执失配。
# `run_stage` 据此走「被下游接管」那条近路（判据见 `_taken_over_by`），而不是重做一遍。
# 加阶段时若它的 ARTIFACTS 里也有 `paper`，必须加进这里 —— 否则它会每轮被无谓重跑。
_PAPER_OWNED_STAGES = {"write", "fix"}

# 非破坏性暂存：回退/打断前把产物移入 cache/，绝不删除（可恢复）

CACHE = ROOT / "cache"
DELIVERY_CFG = ROOT / "config" / "delivery.local.json"


def _delivery_config():
    """产物路径设置。读不到 / 字段缺失都用默认（空 → `<根>/产物/`）。"""
    try:
        value = json.loads(DELIVERY_CFG.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        value = {}
    if not isinstance(value, dict):
        value = {}
    return {"output_dir": str(value.get("output_dir") or "").strip(),
            "problem_id": str(value.get("problem_id") or "").strip(),
            "template": str(value.get("template") or "").strip(),
            "team_number": str(value.get("team_number") or "").strip(),
            "problem_chosen": str(value.get("problem_chosen") or "").strip(),
            "contest_year": str(value.get("contest_year") or "").strip()}


def _validate_contest_meta(team_number, problem_chosen, contest_year):
    """校验英文赛事元数据（队号/题号/年份），允许空串（走模板默认）。"""
    tn = str(team_number or "").strip()
    if tn and not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", tn):
        raise HTTPException(400, "队号只允许 1–32 位字母、数字、下划线或连字符")
    pc = str(problem_chosen or "").strip()
    if pc:
        if pc.lower() == "auto":
            pc = "auto"
        elif len(pc) == 1 and "A" <= pc.upper() <= "F":
            pc = pc.upper()
        else:
            raise HTTPException(400, "题号只允许 auto 或 A–F")
    cy = str(contest_year or "").strip()
    if cy and not re.fullmatch(r"20\d{2}", cy):
        raise HTTPException(400, "赛事年份格式应为 4 位年份（如 2026）")
    return tn, pc, cy


def _save_delivery_config(output_dir, problem_id, template=None, *,
                          team_number=None, problem_chosen=None, contest_year=None):
    """存产物设置。**归一化在这一层做** —— 单一收口。

    为什么不让各调用方自己 `_store_output_dir`：写这份配置的路有**四条**
      （`POST /api/delivery`、`POST /api/start`、`POST /api/archive`、以及页面上的「选…」后随链保存），
      只在其中一条上归一化等于没做 —— 用户实际走的是 `/api/start` 那条。
      放错那一条的话，归一化等于没接到真正在用的落盘入口。
    """
    current = _delivery_config()
    payload = {
        "output_dir": _store_output_dir(output_dir),
        "problem_id": problem_id or "",
        "template": current["template"] if template is None else (template or ""),
    }
    for key, val in (("team_number", team_number),
                     ("problem_chosen", problem_chosen),
                     ("contest_year", contest_year)):
        final = current[key] if val is None else str(val).strip()
        if final:
            payload[key] = final
    atomic_json(DELIVERY_CFG, payload)


def _is_unc_path(p):
    r"""是不是网络路径（`\\host\share`）。

    抽成模块级的：`/api/browse` 与**产物路径的写入端**（`_store_output_dir`）共用同一把尺子。
    写入端也必须挡住 —— 存下一个 UNC 产物根之后，「删除全部内容」的 `rmtree` 会直接打到
    远端共享上（`\\evil-host\share\cache` 这种），而那是**别人机器上的目录**。
    """
    s = str(p).replace("/", "\\")
    return s.startswith("\\\\") or Path(s).drive.startswith("\\\\")


def _store_output_dir(picked):
    """把用户**选/填**的产物目录归一化成要落盘的写法。

    为什么仓内存**相对**路径：`config/delivery.local.json` 是跟着仓库一起被拷走的
      （本仓无 git）—— 存绝对路径会让新机器把产物写到**旧机器**的路径去（或凭空新建一棵
      `C:\\Users\\...` 树）。落在仓内就存相对，跟着仓库走。
      `regression/test_local_decoupling.py::test_the_shipped_delivery_config_is_not_pinned_to_a_machine`
      就是为这条立的哨兵。
    仓外只能存绝对 —— 那是**显式**选的（`resolve_output_dir` 本来就允许产物落仓外，
      `regression/test_delivery.py` 钉着这条）。选仓外是合法用法，不是错误。
    选中的正好是仓库根 ⇒ 存空串：`resolve_output_dir` 对"等于 root"本来就回落 `<root>/产物`
      （`lib/delivery/core.py:107-119`），存相对串 `"."` 反而会让它在仓根**原地**归档。
    """
    s = str(picked or "").strip()
    if not s:
        return ""
    if _is_unc_path(s):
        # 网络路径：产物会写到**别人的机器**上，归档/清理/删除每一步都要过网络；
        #   「删除全部内容」的 rmtree 更会直接打到远端共享。落盘前就断开。
        raise HTTPException(400, "不支持网络路径（UNC）—— 产物目录请选本机磁盘上的目录")
    p = Path(s)
    if not p.is_absolute():
        p = ROOT / p
    try:
        p = p.resolve()
        rel = p.relative_to(ROOT.resolve())
    except (OSError, ValueError):
        return str(p)                      # 仓外（或解析不了）：只能存绝对
    rels = rel.as_posix()
    return "" if rels in (".", "") else rels


def _delivery_dir():
    from lib.delivery.core import resolve_output_dir
    return resolve_output_dir(ROOT, _delivery_config()["output_dir"])


def _cache_dir():
    """归档落点：`<选定目录>/cache/` —— 产物路径可改，cache 跟着走。

    用户的要求：「回退暂存放入选定文件夹里新建的 cache，按时间命名一个文件夹放进去」。
    默认产物目录是 `<项目根>/产物/`，所以默认落点是 `<项目根>/产物/cache/`。
    """
    return _delivery_dir() / "cache"


def _recorded_problem_id():
    """`workspace.json` 里记着的「**当前这道题**」的标识。

    P1 起**归档目录名只按时间**（自动换题不询问名称；手动归档才用用户填的名称），
    本函数仍用于：① 回退/HANDBACK 的 cache 暂存子目录；② 「删除本题」时按前缀清理
    旧版留下的 cache。读不到就退到面板配置，再没有给空串。
    """
    try:
        prev = json.loads((LOG_DIR / "quality" / "workspace.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        prev = {}
    if isinstance(prev, dict) and str(prev.get("problem_id") or "").strip():
        return str(prev["problem_id"]).strip()
    return _delivery_config()["problem_id"]


def _submission_dir():
    """**提交件根**：`<产物根>/提交作品/最新作品/` —— `package` / `check` 的对象。

    与 `_delivery_dir()`（产物根）的分工要一直分清：产物根下面还有 `cache/`、
      `各阶段产物/`、`其他产物/` 三个**不是提交件**的目录，而 `checks.py` 的白名单
      只看传入目录那一层 ⇒ 传产物根进去必然 FAIL（23 条，前三条还叫 agent
      把 `各阶段产物` 挪进 `其余文件/`）。
    """
    from lib.delivery.core import resolve_submission_dir
    return resolve_submission_dir(ROOT, _delivery_config()["output_dir"])


def _stage_dir():
    """**阶段快照根**：`<产物根>/各阶段产物/最新产物/` —— 每阶段跑完往里镜像一份。"""
    from lib.delivery.core import resolve_stage_dir
    return resolve_stage_dir(ROOT, _delivery_config()["output_dir"])


def _submission_preview_dir():
    """提交预览随阶段快照一起轮转，与正式包分开。"""
    return _stage_dir() / "提交预览"


def _paper_templates():
    """可选的论文模板族（扫 `skills/9Paper-writing/templates/*/*/roles.json`）。"""
    base = ROOT / "skills/9Paper-writing/templates"
    out = []
    for p in sorted(base.glob("*/*/roles.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        out.append({"id": p.parent.relative_to(base).as_posix(),
                    "label": str(data.get("label") or p.parent.name),
                    "description": str(data.get("description") or "")})
    return out


def _write_effective_profile(template):
    """把前端选中的模板族落成 runtime/effective_profile.json（结构沿用模板默认）。"""
    base = ROOT / "skills/9Paper-writing/templates" / template
    data = json.loads((base / "structure.default.json").read_text(encoding="utf-8"))
    data["profile"] = "frontend_selection"
    data["template"] = template
    cfg = _delivery_config()
    if template.startswith("en/") or "team_number" in data:
        for key in ("team_number", "problem_chosen", "contest_year"):
            if cfg.get(key):
                data[key] = cfg[key]
    atomic_json(ROOT / "runtime/effective_profile.json", data)


def _delivery_status():
    """前端工具栏显示用：产物落在哪、归档会叫什么名字。"""
    from lib.delivery.core import delivery_name, resolve_output_dir
    cfg = _delivery_config()
    out = resolve_output_dir(ROOT, cfg["output_dir"])
    # 归档名只按时间；只有手动归档时用户填的名称才做前缀。
    name, error = delivery_name(""), ""
    sub, stg = _submission_dir(), _stage_dir()
    preview = _submission_preview_dir()
    # `output_dir` 给**配置原值**（可能为空串）、解析后的绝对路径另放 `resolved` ——
    #   与 `GET /api/delivery` 口径一致。给解析值的话，前端 `fillDelivery` 同时被
    #   `/api/delivery`（原值）与 `/api/state`（解析值）喂 ⇒ 每次 SSE 推事件与 4s 轮询都把
    #   用户刚填进「产物路径」框的内容冲成已保存的绝对路径，「留空 = 用默认」在界面上消失。
    # `*_exists` 看**有没有东西**、不是「目录在不在」：轮转为了保证结构立即可见会无条件
    #   建回两个**空**指针，只看 is_dir() 会让面板对一个空提交件报绿灯。
    return {"output_dir": cfg["output_dir"], "resolved": str(out),
            "problem_id": cfg["problem_id"], "template": cfg["template"],
            "team_number": cfg["team_number"],
            "problem_chosen": cfg["problem_chosen"],
            "contest_year": cfg["contest_year"],
            "templates": _paper_templates(),
            "archive_name": name, "error": error, "exists": out.is_dir(),
            # 两个「最新」指针的落点（换题时的归档就是把这俩整目录改名）。
            "submission_dir": str(sub), "stage_dir": str(stg),
            "submission_exists": sub.is_dir() and any(sub.iterdir()),
            "stage_exists": stg.is_dir() and any(stg.iterdir()),
            "preview_dir": str(preview),
            "preview_exists": preview.is_dir() and any(preview.iterdir()),
            # 项目根：前端据此把路径显示成相对形式，项目内一眼看得懂、项目外才显示全路径。
            "root": str(ROOT)}


class RotationBlocked(Exception):
    """换题/手动归档做不下去（指针目录被占用等）。

    抛出即**中止本轮**，且此时工作区原件一件未动、已改的指针名已回滚 ——
    「要么整份归档、要么原地不动」，不留半改半没的中间态。
    """


def _rotate_pointers(reason, problem_id):
    # 命令行打包与 Web 归档可能来自不同进程，使用同一个提交件锁。
    from lib.delivery.core import package_lock

    try:
        with package_lock(_submission_dir()):
            return _rotate_pointers_locked(reason, problem_id)
    except (OSError, ValueError) as exc:
        raise RotationBlocked(str(exc)) from exc


def _rotate_pointers_locked(reason, problem_id):
    """把两个「最新」指针整目录改名成 `<题目标识_日期_时间>/`，再建两个空的。

    与 `package()` 的分工：**轮转管指针目录这个名字，`package()` 管指针目录里面的内容。**
      `package()` 只在自己的 `out.parent` 里造 `.{name}.building-<uuid8>` / `.{name}.old-<uuid8>`
      然后换 `out` 自己，从不碰兄弟目录；轮转只 rename 整个指针、从不进它的内容。
      Web 轮转发生在 `_prepare_workspace` 或空闲时的 `/api/archive`；
      与命令行打包的互斥由提交件锁保障。

    为什么不再"把产物整包切进 cache"：那个语义在新结构下是错的
      —— 会把 `cache/`、两个指针、`其他产物/` 一起端进 cache（而且它那道「cache 在产物目录里
      就跳过」的自守卫在默认布局下恒为真，这个按钮本来就是空转的）。

    返回 `{"name": 归档名, "rotated": [被改名的目录…]}`；`name` 也用作 cache 里
    「工作区原件」的子目录名，于是三处同名、一眼对得上。
    """
    from lib.delivery.core import (STAGES_PARENT, STAGES_POINTER, SUBMISSION_PARENT,
                               SUBMISSION_POINTER, delivery_name, rotate_pointer,
                               unique_boundary_name)
    root = _delivery_dir()
    pairs = [(root / SUBMISSION_PARENT / SUBMISSION_POINTER, root / SUBMISSION_PARENT),
             (root / STAGES_PARENT / STAGES_POINTER, root / STAGES_PARENT)]

    try:
        name = delivery_name(problem_id)
    except ValueError:
        # 题目标识带 Windows 保留字符 → 退到只用时间。不因为一个名字挡住整个归档。
        name = delivery_name("")
    # 撞名要查**三个**地方：两个指针的 parent，**以及 `cache/`** —— 同一个 name
    #   既当 `提交作品/<name>/`、`各阶段产物/<name>/`，也当 `cache/<name>/`（工作区原件
    #   与返修回执落在它下面）。只查前两个的话，同一秒内连续两次换题会拿到同名，
    #   于是 `工作区原件/reports` 已存在 → 移动撞名失败 → 整批搬不走。
    try:
        name = unique_boundary_name([parent for _, parent in pairs] + [_cache_dir()], name)
    except ValueError as exc:
        raise RotationBlocked(str(exc)) from exc

    # ① 先探测可写性 —— 把「改到一半才发现搬不动」的窗口压到最小。
    #   每一步的 OSError 都要收敛成 RotationBlocked：放它裸逃出去，
    #   /api/archive 会变成 HTTP 500、run_all 会把它记成「驱动异常」，都不是这条路的语义。
    for _, parent in pairs:
        try:
            parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise RotationBlocked(f"建不出 {parent}（{exc}）") from exc
        probe = parent / f".rotate-probe-{uuid.uuid4().hex[:8]}"
        try:
            probe.write_text("", encoding="utf-8")
            probe.unlink()
        except OSError as exc:
            raise RotationBlocked(
                f"{parent} 不可写（{exc}）—— 关掉占用它的程序后重试") from exc

    # ②′ 处理 `package()` 崩溃留下的中间件：
    #   · `.<指针名>.old-<uuid8>` —— `package()` 在两次 rename 之间被杀留下的**完整**上一份包。
    #     认它、当作待归档对象，崩一次也自愈。**挑最新那份**：多份残留说明崩过多次，
    #     旧的那份内容更旧（取 `sorted()[0]` = 最旧的一份，可能把很旧的包当成本轮边界，
    #     而更新的那份永远躺在隐藏目录里没人看得见）。其余留着不删，但在日志里点名。
    #   · `.<指针名>.building-<uuid8>` —— 还在建的**半成品**，永远没人收，直接清掉。
    orphaned = {}          # parent → [没位置可归的残留]，② 之后一并交给归档
    for pointer, parent in pairs:
        for junk in sorted(parent.glob(f".{pointer.name}.building-*")):
            try:
                _remove_path(junk)
                log(f"🧹 清掉上次打包中断留下的半成品：{junk.name}")
            except OSError:
                pass
        try:
            leftovers = [p for p in sorted(parent.glob(f".{pointer.name}.old-*"),
                                            key=lambda p: p.stat().st_mtime, reverse=True)
                         if p.is_dir()]      # 只收编**目录**：残留若是文件，rename 上去会把
        except OSError:                       # 指针路径变成文件，后面 mkdir 就抛 FileExistsError
            leftovers = []
        if len(leftovers) > 1:
            log(f"⚠️ {parent.name}/ 下有 {len(leftovers)} 份打包残留，收编最新的那份，"
                f"其余留着：{', '.join(p.name for p in leftovers[1:])}")
        if leftovers and pointer.exists():
            # 指针还在（说明没崩在两次 rename 之间）⇒ 这份残留**没有位置可归**。
            #   直接 `continue` 的话 ⇒ 它永久留在盘上、连一行日志都没有，而 dot 目录
            #   面板看不见。现在把它交给本轮归档，看得见、有日期、可恢复。
            orphaned.setdefault(id(parent), []).append(leftovers[0])
        elif leftovers:
            try:
                leftovers[0].rename(pointer)
            except OSError as exc:
                raise RotationBlocked(f"收编打包残留失败（{leftovers[0].name}）：{exc}") from exc
            log(f"↩️ 收编上次打包中断留下的残留 → {pointer.name}")

    # ② 逐个改名；任一失败就**把已改的改回来**，不留半截状态。
    done = []
    orphaned_moved = []
    orphaned_moved_paths = []
    try:
        for pointer, parent in pairs:
            dest = rotate_pointer(pointer, parent, name)
            if dest is not None:
                done.append((pointer, dest))
            # 把没位置可归的残留一并交给本轮归档（见上面 `orphaned` 那段）
            for extra in orphaned.get(id(parent), []):
                try:
                    bucket = (dest if dest is not None else (parent / name))
                    # 记下「这个 bucket 是刚建的」—— 回滚时要把它一起收掉，
                    #   否则失败会留下一个空的归档目录。
                    made_bucket = (dest is None and not bucket.exists())
                    bucket.mkdir(parents=True, exist_ok=True)
                    tgt = bucket / ("旧残留-" + extra.name.lstrip("."))
                    extra.rename(tgt)
                    orphaned_moved.append((tgt, extra, bucket if made_bucket else None))
                    orphaned_moved_paths.append(str(tgt))
                    log(f"📦 顺带收走一份没位置可归的打包残留 → {tgt.name}")
                except OSError as exc:
                    log(f"⚠️ 打包残留 {extra.name} 搬不走（{exc}）—— 它仍在原地")
    except Exception as exc:
        for tgt, extra, made in reversed(orphaned_moved):   # 残留也要跟着回滚，不留半截状态
            try:
                if tgt.exists() and not extra.exists():
                    tgt.rename(extra)
                if made is not None:                        # 顺带收掉刚建的空 bucket
                    try:
                        made.rmdir()
                    except OSError:
                        pass
            except OSError:
                log(f"⚠️ 残留回滚失败：{tgt} → {extra}（请手工改回）")
        for pointer, dest in reversed(done):
            try:
                if dest.is_dir() and not pointer.exists():
                    dest.rename(pointer)
            except OSError:
                log(f"⚠️ 轮转回滚失败：{dest} → {pointer}（请手工改回）")
        raise RotationBlocked(str(exc)) from exc

    # ③ 建回两个空指针：结构立即可见，且下一轮的产物有地方落。
    for pointer, _ in pairs:
        try:
            pointer.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise RotationBlocked(f"建不回空指针 {pointer}（{exc}）："                                   f"已归档的 {name}/ 不受影响") from exc

    detail = "、".join(d.name for _, d in done) or "两个指针都是空的，只建了骨架"
    log(f"📦 {reason}：归档 → {name}/（{detail}）")
    return {"name": name, "rotated": [str(d) for _, d in done],
            "orphaned": orphaned_moved_paths}


# 各阶段产物：每阶段跑完镜像一份

#
# 落点 `<产物根>/各阶段产物/最新产物/<中文阶段名>/`，供人按阶段翻账。
# 换题时整个「最新产物」被 `_rotate_pointers` 改名归档 —— 所以这里只管往里写。

def _expand_rels(rels):
    """Expand simple ``*``/``?`` patterns against ROOT (used for per-figure locks).

    `figures/<id>.lock.json` is one file per figure, so ARTIFACTS cannot list a
    single directory for it.  A missing pattern expands to nothing — the first
    lock appearing then changes the digest, which is exactly when ④'s output
    really did change.
    """
    out = []
    for rel in rels:
        if "*" in rel or "?" in rel:
            out.extend(p.relative_to(ROOT).as_posix() for p in sorted(ROOT.glob(rel)))
        else:
            out.append(rel)
    return list(dict.fromkeys(out))


_FIGURE_RENDER_SUFFIXES = {".pdf", ".svg", ".png"}


def _is_figure_render(rel):
    """Rendered figure files are owned by the registry/attribution diff, not ARTIFACTS.

    The glob `figures/*.png|pdf|svg` is only for **stashing on redo**; if the
    snapshot mirror also used it, a figure retired from the manifest but still
    on disk would be copied back into the showcase after being deleted.
    """
    p = Path(str(rel))
    return (len(p.parts) > 1 and p.parts[0] == "figures"
            and p.suffix.lower() in _FIGURE_RENDER_SUFFIXES)


def _stage_rels(sid, *, figure_only=False, own_only=False):
    """该阶段该有的产物相对路径。**单一事实来源** —— 回退暂存与阶段镜像共用这一份。

    依据是 `ARTIFACTS`，而它自己的注释就写着「这是归档提示、**不是穷举清单**」——
      渲染成品（`figures/*.pdf|svg|png`）一个阶段都没列（完整性由 `figures/manifest.json` 管），
      所以**成品图不走这张表**，由 `_figure_paths_changed()` 从登记表差分里现算。
      ④/⑦ 解耦后 `figures/data` / `figures/DATA_MANIFEST.json` / `figures/*.lock.json`
      是 ④ 的数据层交付物，列在 `ARTIFACTS["code"]` 里，回退 ④ 时随它一起暂存；
      `figures/spec` 是 ⑦ 的视觉契约，列在 `ARTIFACTS["drawio"]`。

    `own_only=True`（**回退暂存**用）：**只留"本阶段是它的第一声明者"的那些路径**。

      为什么必须有它：`paper/` 同时被 ⑨ 论文撰写
      （第一声明者 = 它的产物）、⑬ 按评分判词返修、⑭ 排版与版式 三处声明 —— 因为后两者
      都要**就地改**论文。于是「从 ⑫ 评分标终审 重跑」时，`_redo_from` 把 ⑪..⑮ 的声明
      统统暂存，**`paper/` 与 `paper_appendix/` 被整目录搬进 cache** ⇒ ⑫ 的审查对象没了、
      面板上"论文不见了"（cache 里会躺着 51 个 paper 文件 + 29 个附录文件）。

      语义上也该如此：⑬⑭ 是「读着现有论文再改」的阶段，它们的重跑**不需要**旧论文先消失
      （产物"是不是新的一版"由 `run_stage` 的完成标记负责，`paper/main.pdf` 在它那儿）。
      而 ⑨ 重跑时 `paper/` 仍会被搬走 —— 它是第一声明者。

    只对**暂存**开这个开关，**镜像**（展示区）仍按原样：⑭ 那一格本来就该看到论文。
    """
    if figure_only and sid == "code":
        return []
    rels = _expand_rels(ARTIFACTS.get(sid, []))
    if not _has_figure_manifest():
        rels = [r for r in rels if r != "figures/DATA_MANIFEST.json"]
        if sid == "code":
            rels.append("figures/spec")
        elif sid == "drawio":
            rels = [r for r in rels if r != "figures/spec"]
    stage = next((s for s in STAGES if s["id"] == sid), None)
    if stage and stage.get("gate"):
        rels += [r[:-3] + ".verdict.json" for r in rels if r.startswith("reports/")]
    if own_only:
        me = next((i for i, s in enumerate(STAGES) if s["id"] == sid), None)
        first = {}
        for i, s in enumerate(STAGES):
            for rel in ARTIFACTS.get(s["id"], []):
                first.setdefault(rel, i)
        rels = [r for r in rels if me is None or first.get(r, me) >= me]
    return rels


def _figure_index():
    """`{图语义键: 该条登记的内容签名}`；读不到就 None（放弃图这一路，只记一行日志）。"""
    from lib.visualization.evidence import load, signature
    try:
        return {k: signature(v) for k, v in (load(ROOT).get("figures") or {}).items()}
    except Exception:
        return None


def _read_snapshot(dest):
    """读该阶段上一轮的 `.snapshot.json`；没有或坏了 → `{}`。"""
    try:
        data = json.loads((dest / ".snapshot.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _figure_paths_changed(before):
    """阶段跑前/跑后比图登记表：**新增或内容变了的**图 → `(文件相对路径, 图键)`。

    为什么不用一张手维护的「阶段 → 图」映射：`ARTIFACTS` 里 `figures/` 无人认领，
      而图的真正归属由**登记表自己**记着（每条有 `script`）。差分因此自动覆盖
      ⑦（数据图 `figures/make_figures.py` + 非数据图 `make_flow_figures.py`）、
      ⑥（若画了稳健性图）—— 不需要事先知道脚本叫什么，也不会因为换张图就漏。
      ④/⑦ 解耦后 ④ 不再登记图（它只写 `figures/data`/`spec`/`lock`），所以数据图
      的归属天然落在 ⑦；④ 的产物由 `ARTIFACTS["code"]` 单独盯。
      `before is None`（登记表读不到）⇒ 返回空，宁可少镜像也不瞎猜。
    """
    after = _figure_index()
    if before is None or after is None:
        return [], []
    keys = sorted(k for k, sig in after.items() if before.get(k) != sig)
    return _figure_rels_for(keys), keys


_FIGURE_ATTR = ROOT / "runtime" / "quality" / "figure_attribution.json"


def _figure_attr_path():
    """阶段↔图 归属表的落点：`runtime/quality/figure_attribution.json`。

    为什么不放在快照目录里：`.snapshot.json` 住在
      `产物/各阶段产物/最新产物/<阶段>/`，而**换题归档**与**回退**都会把这个目录整份搬走 ⇒
      归属随之丢失 ⇒ 纯复用的一轮里，那个阶段的图**整批不进展示区**，而且盘上没有任何
      标记说明漏了图（`missing: []` + `complete: true` 读起来像"这一阶段本来就没有图"）。
      `runtime/` 这两条路都不动它 ✓。
    """
    return _FIGURE_ATTR


def _load_figure_attr():
    try:
        data = json.loads(_figure_attr_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_figure_attr(data):
    try:
        _figure_attr_path().parent.mkdir(parents=True, exist_ok=True)
        atomic_json(_figure_attr_path(), data)
    except OSError as exc:              # 展示区，绝不拖垮本轮
        log(f"⚠️ 阶段↔图 归属表写不进去（不影响本轮）：{exc}")


def _figure_rels_for(keys):
    """给定图键 → 它名下**当前在盘上**的所有文件 + 它的脚本。

    登记表每条自己的 `artifacts`/`sources` **与** `glob(key.*)` 一起用：
      只按 key 前缀 glob 会漏掉**文件名与 key 不同名**（或只差大小写）的图 ——
      登记表才是权威。
    """
    from lib.visualization.evidence import load
    try:
        figs = load(ROOT).get("figures") or {}
    except Exception:
        return []
    rels, seen = [], set()
    for key in keys:
        entry = figs.get(key) or {}
        cands = [str(a) for a in (entry.get("artifacts") or [])]
        cands += [str(s) for s in (entry.get("sources") or [])]
        cands.append(str(entry.get("script") or ""))
        try:
            cands += [p.relative_to(ROOT).as_posix()
                      for p in sorted((ROOT / "figures").glob(f"{key}.*"))]
        except OSError:
            pass
        for rel in cands:
            if rel and rel not in seen and (ROOT / rel).exists():
                seen.add(rel)
                rels.append(rel)
    return rels


_CONTENT_COMPARE_MAX = 1 << 20          # ≤1 MiB 的文件直接比内容


def _copy_if_changed(src, dst):
    """没变就跳过；变了才覆盖（`copy2` 保留 mtime）。

    小文件**比内容**、大文件比 `(size, mtime_ns)`：后者会在
      「内容变了、但大小与 mtime 恰好相同」时漏更新（脚本刻意回写 mtime、或同一秒内
      两次写同样长度），而展示区漏更新的代价是**你以为看到的是这一轮的**。
      报告与脚本都在 1 MiB 以内，比内容是廉价的；大文件（`code/outputs/*.npz` 那种）
      仍走 size+mtime —— 哈希一遍的 IO 成本≈复制一遍，省不下来。
    """
    if dst.is_file():
        s, d = src.stat(), dst.stat()
        if s.st_size == d.st_size:
            if s.st_size > _CONTENT_COMPARE_MAX:
                if s.st_mtime_ns == d.st_mtime_ns:
                    return False
            elif src.read_bytes() == dst.read_bytes():
                return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def _is_reparse_point(p):
    """是不是「会把你带到别处去」的重解析点（符号链接 / 目录联结点 / 装入点）。

    `Path.is_symlink()` **抓不住 Windows 目录联结点**（联结点的
      `is_symlink()` 返回 **False**，而 `st_reparse_tag` 是 0xA0000003）。靠它就是错的：守卫
      那样做，联结点会被 `_walk_tree` 跟进去，把**外部目录整份拷进产物树**。
      改用 reparse 属性位 —— 它对符号链接、联结点、装入点一视同仁。
    """
    try:
        st = os.lstat(p)
    except OSError:
        return False
    return bool(getattr(st, "st_file_attributes", 0)
                & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def _walk_tree(src, root):
    """遍历 `src`（**不跟随符号链接/联结点**），依次产出 `(路径, 工作区相对路径)`。

    必须自己走、不能用 `Path.rglob`：`rglob` 会**跟进联结点** ——
      自指的联结点让它抛错、把整次镜像半途作废；指向外部的会把**外部内容整份拷进
      产物树**。判据是 reparse 属性位（`_is_reparse_point`）：`is_symlink()` **抓不住**
      Windows 目录联结点（返回 False），只有属性位对符号链接与联结点一视同仁。
    """
    if _is_reparse_point(src):
        # 根也要查：`src` 本身若是联结点（例如把 `figures/`
        #   变成一个指向别处的联结点），只查子项的话 ⇒ 它会被整个跟进/整体跳过，
        #   两种后果都不对。这里直接**不看**它，由调用方按「源里没东西」处理。
        return
    stack = [src]
    while stack:
        cur = stack.pop()
        try:
            children = sorted(cur.iterdir(), key=lambda p: p.name)
        except OSError:
            continue
        for p in children:
            if "__pycache__" in p.parts or _is_reparse_point(p):
                continue
            yield p, p.relative_to(root).as_posix()
            if p.is_dir():
                stack.append(p)


def _remove_path(p):
    """删一个文件/目录（目录容忍非空）。**调用方负责兜异常。**"""
    if p.is_dir():
        shutil.rmtree(p, ignore_errors=True)
    elif p.exists():
        p.unlink(missing_ok=True)


def _mirror_paths(rels, dest, *, extra_delete=()):
    """把 `ROOT/<rel>` **增量镜像**到 `dest/<rel>`（保留工作区相对结构）。返回失败清单。

    幂等 = **对齐**，不是累加：源里有的更新/新增，源里没有的在目标里删掉。
      累加会让上轮画过、这轮不画的图继续挂着 —— 看起来像现在的产物，
      正撞「不冒充本轮成功」那条纪律。`extra_delete` 是「上一轮镜像过、这一轮不在
      集合里」的那些（图会改名/退役，光靠逐 rel 对齐盖不到它们）。
    目录**保留工作区相对结构**（`编码计算/code/outputs/…`），与 cache 用基名的约定
      **故意不同**：展示区要能直接跟 `reports/RESULTS_REPORT.md` 这类路径对上、
      能跨阶段同名对比（`论文撰写/paper/` vs `排版与版式/paper/`）。
    不用 `package()` 那套 staging+swap：`code/`(108M)+`results/`(34M) 全量拷一次 142M，
      而重跑与收尾复验很常见；增量让第二次近乎为零。
    **每一步都兜异常**：一个被占用的文件不该让整次镜像半途作废 ——
      否则盘上留着上一轮的 `.snapshot.json` 继续自称 `complete: true`，比明说"没做全"更糟。
    """
    failed = []

    def _try(what, fn):
        try:
            fn()
        except OSError as exc:
            failed.append(f"{what}（{exc.__class__.__name__}）")

    for rel in dict.fromkeys(extra_delete):
        _try(f"清旧 {rel}", lambda r=rel: _remove_path(dest / r))

    for rel in dict.fromkeys(rels):
        src, tgt = ROOT / rel, dest / rel
        if not src.exists():
            # 源没了 → 目标里那份也删掉（对齐）。回退把源搬走是常态。
            _try(f"删旧 {rel}", lambda t=tgt: _remove_path(t))
            continue
        if not src.is_dir():
            _try(rel, lambda s=src, t=tgt: _copy_if_changed(s, t))
            continue
        wanted = set()
        for p, r in _walk_tree(src, ROOT):
            wanted.add(r)
            if p.is_dir():
                _try(r, lambda d=dest / r: d.mkdir(parents=True, exist_ok=True))
            else:
                # 单文件被占（Acrobat/Excel 开着报告是常态）→ 跳过继续，不拖垮整批
                _try(r, lambda s=p, t=dest / r: _copy_if_changed(s, t))
        if not tgt.is_dir():
            continue
        # 对齐：目标里多出来的（源已不产出的）删掉
        def _prune(t=tgt, w=wanted):
            # 用 `_walk_tree`（**不跟随符号链接/联结点**）而不是 `t.rglob`：
            #   `rglob` 会**跟进联结点** —— 镜像区里若有一个指向工作区外的联结点，
            #   这一趟「对齐删除」就会去删**工作区外**的文件（这正是把拷贝那趟
            #   守卫换掉时漏掉的另一半：只换了拷贝，没换删除）。深的先删靠相对路径排序保证。
            for p, rel_p in sorted(_walk_tree(t, dest), key=lambda x: x[1], reverse=True):
                if "__pycache__" in p.parts:
                    continue
                # 相对 **`dest`** 算（不是 ROOT）：`p` 在目标目录下，而 `wanted` 是
                #   工作区相对路径 —— 拿 ROOT 去算会得到 `产物/各阶段产物/…/code/x`，
                #   与 `wanted` 里的 `code/x` 对不上 ⇒ **刚镜像过去的文件被自己删光**
                #   （`_mirror_paths` 之后目标里只剩空目录，就是这么来的）。
                if rel_p in w:
                    continue
                # 逐条兜异常：一个被占用的旧文件不该让**其余**的对齐删除全被跳过
                try:
                    if p.is_file():
                        p.unlink(missing_ok=True)
                    elif p.is_dir():
                        try:
                            p.rmdir()
                        except OSError:
                            pass            # 还非空 → 留着，下轮再说
                except OSError as exc:
                    failed.append(f"{rel_p}（删不掉 {exc.__class__.__name__}）")
        _try(f"清理 {rel}", _prune)
    return failed


def _snapshot_stage(stage, fig_before=None):
    """把该阶段的产物镜像一份进 `各阶段产物/最新产物/<中文阶段名>/`。

    **绝不抛**：展示区不是交付件，它的失败不该让小时级的链停下来
      （与 `_write_revision_diff` 同一范式）。失败如实记进 `.snapshot.json` 的
      `complete: false` + `failed`/`missing` 清单 —— 比一个看起来完整实则半旧的目录诚实。

    `.snapshot.json` **先写一份 `complete: false`**、跑完再改成终值：
      否则镜像中途崩掉时，盘上留着的是**上一轮**那份 `complete: true`，读起来像这一轮
      做全了。（同一处也钉住 `complete` 的判据：`failed` 为空**且** `missing` 为空 ——
      清单里声明了却不在盘上的产物若被按存在性过滤掉，标记照样会报 true。）

    图那一侧靠**记录键**对齐：`.snapshot.json` 里记着这个阶段名下
      有哪些图键；下一轮即便被复用跳过（差分为空），也照记录把它们的**当前文件**再镜像
      一次（#21 的回填），而登记表里已经消失的键、以及上一轮镜像过而这一轮不在集合里的
      图文件，会被删掉（#16/#17/#20 的对齐）—— 否则“幂等=对齐”这句话对 `figures/`
      根本不成立。
    """
    try:
        sid = stage["id"]
        declared = list(dict.fromkeys(_stage_rels(sid)))
        missing = [r for r in declared if not (ROOT / r).exists()]
        present = [r for r in declared
                   if (ROOT / r).exists() and not _is_figure_render(r)]
        name = str(stage.get("name") or sid).strip()
        if not name or any(c in name for c in '\\/:*?"<>|'):
            name = sid                              # 防御性：展示名不该带保留字符
        dest = _stage_dir() / name
        prev = _read_snapshot(dest)

        fig_rels, new_keys = _figure_paths_changed(fig_before)
        registry = _figure_index()
        # 归属的**权威**放在 `runtime/` 下、**不随快照被搬走**（见
        #   `_figure_attr_path`）：`.snapshot.json` 里的那份会被**归档/回退**整目录搬走 ⇒
        #   纯复用的一轮里该阶段的图整批不进展示区，而盘上没有任何标记说明漏了图。
        attr = _load_figure_attr()
        known = set(attr.get(sid) or []) | set(prev.get("figure_keys") or [])
        if registry is None:
            # 登记表读不到 ⇒ 只保留已知的键（宁可少动，也别把好图删了）
            keys = sorted(known)
        else:
            keys = sorted((known | set(new_keys)) & set(registry))
        attr[sid] = keys
        _save_figure_attr(attr)
        fig_rels = _figure_rels_for(keys)
        prev_rels = set(prev.get("figure_rels") or []) | set(_figure_rels_for(sorted(known - set(keys))))
        stale_figs = [r for r in prev_rels if r not in set(fig_rels)]

        rels = list(dict.fromkeys(present + [r for r in fig_rels if (ROOT / r).exists()]))
        if not rels and not stale_figs:
            # 一条都不在盘上 → **不建目录**（与 `_stash_paths`「不预建空目录」同一纪律：
            # 一次回退建 12 个空文件夹，从里面反而看不出哪几步真有内容）。
            return None

        stamp = {"stage": sid, "name": name,
                 "at": datetime.now().isoformat(timespec="seconds")}
        # 第一次写失败时，盘上留着的是**上一轮**那份（可能是 `complete: true`）——
        #   读起来像这一轮做全了。所以写失败就把它删掉：**没有标记**比一个说谎的标记诚实。
        try:
            atomic_json(dest / ".snapshot.json",
                        {**stamp, "complete": False, "rels": rels,
                         "figure_keys": keys, "figure_rels": fig_rels,
                         "failed": [], "missing": []})
        except OSError as exc:
            try:
                (dest / ".snapshot.json").unlink(missing_ok=True)
            except OSError:
                pass
            log(f"⚠️ [{sid}] 阶段快照的标记写不进去（{exc}）—— 已删掉旧标记，免得它冒充本轮")
            return None
        failed = _mirror_paths(rels, dest, extra_delete=stale_figs)
        # `complete` 只看**镜像本身**有没有失败；`missing`（清单里声明了却不在盘上）
        #   如实记进同一个文件、**不**翻 complete —— 因为 `ARTIFACTS` 自己写着
        #   「这是归档提示、不是穷举清单」（`analysis` 的 TASK_CONTRACT/RECEIPT_LEDGER
        #   本来就是条件性的），拿它当"该到齐"的判据会天天误报。要判「齐没齐」的读者
        #   直接看 `missing` 字段。
        atomic_json(dest / ".snapshot.json", {
            **stamp, "complete": not failed, "failed": failed,
            "missing": missing, "rels": rels, "figure_keys": keys, "figure_rels": fig_rels})
        if failed or missing:
            log(f"⚠️ [{sid}] 阶段快照不完整（不影响本轮）："
                f"镜像失败 {len(failed)} 项、清单里缺 {len(missing)} 项"
                + (f"；例：{'; '.join((failed + missing)[:3])}" if (failed or missing) else ""))
        return dest
    except Exception as exc:                        # noqa: BLE001 —— 展示区，绝不拖垮本轮
        log(f"⚠️ [{stage.get('id')}] 阶段快照失败（不影响本轮）：{exc}")
        return None


def _move_or_copy(src, dst):
    """把 `src` 搬到 `dst`：同盘 `rename`；**只有真跨盘**才退到「先拷临时名 → 原子改名 → 删源」。

    为什么不能 `except OSError` 一律退复制（那是一条**永久删数据**的缺陷）：
      Windows 上目录里有文件被别的进程开着时，整目录 `rename` 会以 `WinError 5`
      （`errno 13`）失败 —— 那是**被占用**，不是跨盘。旧写法一律退复制：`copytree` 读
      被占文件是允许的、能成功；`rmtree(源)` 走到被占文件才抛错；外层再把**完整的副本**
      清掉 ⇒ 源里除被占文件外的文件全没了、归档一份没建成。
      现在：占用类错误**原样上抛**（由调用方跳过它继续搬其余的），只有 `errno 18` /
      `winerror 17` 才走复制。
    """
    from lib.delivery.core import is_cross_device_error
    try:
        src.rename(dst)
        return
    except OSError as exc:
        if not is_cross_device_error(exc):
            raise
    tmp = dst.with_name(f".{dst.name}.copying-{uuid.uuid4().hex[:8]}")
    try:
        if src.is_dir():
            shutil.copytree(src, tmp)
        else:
            shutil.copy2(src, tmp)
        tmp.rename(dst)
    except Exception:
        if tmp.is_dir():
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            tmp.unlink(missing_ok=True)
        raise
    try:
        shutil.rmtree(src) if src.is_dir() else src.unlink()
    except OSError:
        pass          # 源删不干净 → 留着残源，绝不动已经落好的那一份


_PENDING_MARKERS = ROOT / "runtime" / "quality" / "_pending_markers"


def _has_content(p):
    """这个路径里**有没有真东西**？空目录算「没有」。

    `reports/` 在模块加载时就被建出来了（`REPORTS.mkdir`），所以首跑时它是个空目录 ——
    把它当「工作区原件」搬进 cache 只会留下 `cache/<名>/工作区原件/reports/` 这种空壳
    （看到过这种空壳），也违反「不预建空目录」那条纪律。
    """
    p = Path(p)
    return p.is_file() or (p.is_dir() and any(p.iterdir()))


def _stash_markers_for_restore(sid, markers):
    """把「完成标记 + 报告本体」搬到一个**固定、可原路搬回**的暂存位。

    与 `_stash_paths` 的区别只有一个，但很关键：落点固定、**能搬回来**。

    为什么需要它（「诡异重跑」的成因）：`run_stage` 在**开跑前**把
      markers 搬走，本意是「防半成品冒充完成」（`test_noop_cannot_reuse_old_completion_marker`
      钉着这条）。但它把**报告本体**也搬了，而落点是 `cache/<ts>_reports_*.md` 这种
      一次性名字、没人会去搬回。于是：**阶段被打断（暂停/强杀）⇒ 上一份完好的报告
      永远躺在 cache 里**，而所有下游回执的 artifacts 半份随即失配 ⇒ 整链从 ① 重跑。
      形态：③ 被暂停三次 ⇒ 三份 `MODELING_REVIEW_REPORT.md`（连同侧车）全进
      `cache/20260925_00*_...`，④–⑯ 全部被判「要重跑」—— 而实际只是按了一下暂停。

    返回一个 callable：`f()` = 把还没被重新产出的那些**搬回原位**；
    `f(drop=True)` = 丢弃副本（本轮已产出新产物 ⇒ 旧副本作废）。
    """
    dest = _PENDING_MARKERS / sid
    dest.mkdir(parents=True, exist_ok=True)
    mapping = []
    for rel in dict.fromkeys(markers):
        src = ROOT / rel
        tgt = dest / rel.replace("/", "_").replace("\\", "_")
        if tgt.exists():          # 前一次尝试已经搬过 ⇒ 别覆盖（多尝试要累积，不能只剩最后一次）
            continue
        if not src.exists():
            continue
        try:
            _move_or_copy(src, tgt)
        except OSError:
            continue
        mapping.append((tgt, src))

    def _restore(drop=False, force=False):
        """`drop=True` = 丢弃副本（本轮**真的**产出了新产物 ⇒ 旧副本作废）。
        `force=True` = **覆盖**盘上那份半成品。

        `force` 解决的是这个问题：只用 `and not src.exists()` 是"别覆盖本阶段
          已经写出来的东西"，在**半成品**（门禁按 §6.1 先落的骨架）面前正好帮倒忙：
          骨架「存在」⇒ 旧那份完好的报告搬不回来。⑮验收 的 26 KB 报告被 562 字节
          的骨架顶掉，按一次暂停就没了。判"这轮到底有没有真产出"是 `run_stage` 的事
          （它看回执），这里只按它的结论执行。
        """
        if not drop:
            for tgt, src in mapping:
                if not tgt.exists():
                    continue
                if src.exists() and not force:
                    continue
                try:
                    # 用 `os.replace`（Windows 上是 MOVEFILE_REPLACE_EXISTING）**一步**覆盖。
                    #   写成"先 `src.unlink()` 再 `_move_or_copy`"就错了：
                    #   high）：目标被 Acrobat/Word 占着时 unlink 抛 PermissionError
                    #   → `except OSError: continue` 跳过这个文件，
                    #   可下一行**无条件** `rmtree(dest)` 把 `_pending_markers/` 里那份
                    #   **唯一的好副本也删了** ⇒ 骨架留着、原件永久消失。
                    #   `os.replace` 失败时两边都还在，注释里说的"副本仍在可恢复"才是真的。
                    os.replace(tgt, src)
                except OSError:
                    # 单个文件搬不动（被占用）就留着它，**绝不**顺手删掉 —— 下一轮还能恢复
                    log(f"⚠️ 恢复 {src.name} 失败（多半被别的程序占着），副本仍在 "
                        f"{dest} 里，可手动取回")
                    continue
        # 只清**已经搬走**的那些；搬不动的连同目录一起留着（无条件 rmtree 会连它一起删）
        for tgt, _ in mapping:
            tgt.unlink(missing_ok=True)
        try:
            dest.rmdir()
        except OSError:
            pass              # 还有没搬回去的文件 → 目录留着，人可以来取

    return _restore


def _stash_paths(rels, dest_root=None):
    """把给定产物（相对 ROOT）暂存走 —— **移动，不删除**。

    两种落点：
      · `dest_root=None`（默认）→ `cache/<时间戳>_<名>/`，每个 rel 一个独立子目录；
      · 传了 `dest_root` → **全部塞进同一个目录** `dest_root/<名>/`。回退/重跑走这条，
        落点是 `<选定目录>/cache/<题目标识_日期_时间>/`（用户要的"按时间命名一个文件夹，
        把残留阶段都放进去"，这样从 cache 里一眼能看出是哪一轮、哪几个阶段）。

    单个文件搬不动（被别的进程占着 → WinError 32、权限、跨盘）时**跳过它继续搬其余的**：
    中断会留下「一半在 cache/、一半在原地」的坏状态，异常还会被上层吞成「驱动异常」。
    失败清单只写进日志（返回值仍是"成功暂存的列表"，调用方语义不变）。
    """
    failed = []
    if not rels: return []
    root = ROOT.resolve()
    cache = CACHE.resolve()
    dest_root = Path(dest_root).resolve() if dest_root is not None else None
    # 源**必须**在工作区内（这是真正要守的：不许把工作区外的东西搬走）。
    #   落点则允许在工作区外 —— 用户可以把产物目录选到项目外面去；那条
    #   "暂存目录必须位于工作区内"的旧守卫只对默认 cache/ 有意义，所以只对它保留。
    if dest_root is None and not cache.is_relative_to(root):
        raise ValueError("暂存目录必须位于当前工作区内")
    # 不在这里预建目录：回退会把「该阶段起」的**每一段**都试搬一次，而大多数阶段
    #   这次根本没产物 —— 预建的话 cache 里会多出一堆空文件夹（一次回退建了 12 个
    #   空目录，只有 1 个真装了东西）。改成**有东西要搬时**才建（见下面 dest.parent.mkdir）。
    stashed = []
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f") + "_" + uuid.uuid4().hex[:6]
    for rel in dict.fromkeys(rels):
        p = ROOT / rel
        resolved = p.resolve()
        if resolved == root or not resolved.is_relative_to(root):
            raise ValueError(f"拒绝越界或无效暂存路径: {rel}")
        if resolved.is_relative_to(dest_root or cache):
            raise ValueError(f"拒绝把暂存落点自己搬走: {rel}")
        if not _has_content(p): continue        # 不存在的、以及**空目录**：没有可保留的东西
        # 传了 dest_root 时用**基名** —— 上层已经按阶段分了文件夹（`<时间>/建模设计/`），
        # 再拼成 `reports_ANALYSIS_MODELING_REPORT.md` 就是同一件事说两遍。
        name = (Path(rel).name if dest_root is not None
                else rel.replace("\\", "_").replace("/", "_").rstrip("_"))
        dest = (dest_root / name) if dest_root is not None else (CACHE / f"{ts}_{name}")
        if dest_root is None and not dest.resolve().is_relative_to(cache):
            raise ValueError("暂存目标越界")
        dest.parent.mkdir(parents=True, exist_ok=True)   # 真要搬了才建
        try:
            _move_or_copy(p, dest)
        except OSError as exc:
            # 单个文件搬不动（被别的进程占着、权限）不该让整批中断 ——
            # 那会留下"一半在 cache/、一半在原地"的状态，且异常还会被上层吞成
            # 「驱动异常」。跳过它、记下来，其余照搬。（跨盘**不算**搬不动：
            # `_move_or_copy` 会复制过去。）
            failed.append(f"{rel}（{exc.__class__.__name__}）")
            continue
        stashed.append(rel)
    if failed:
        log(f"⚠️ 有 {len(failed)} 个产物未能暂存（仍留在原地，不影响继续运行）：{'; '.join(failed)}")
    return stashed

def _collect_outputs(final=True):
    """同步阶段预览，或验收并发布链尾的正式提交包。"""
    try:
        from lib.delivery.checks import require_compliant
        from lib.delivery.core import build_plan, load_manifest, package, provisional_items

        manifest = REPORTS / "SUBMISSION_MANIFEST.json"
        if not final:
            items = load_manifest(ROOT) if manifest.exists() else provisional_items(ROOT)
            if not items:
                log("阶段性打包：盘上还没有可收的提交件")
                return False
            preview = _submission_preview_dir()
            missing = [source for source, _ in build_plan(ROOT, items)[0]
                       if not (ROOT / source).exists()]
            package(ROOT, preview, items, allow_missing=True)
            gap = f"（当前清单还有 {len(missing)} 项待产出）" if missing else ""
            log(f"阶段性打包：已更新提交预览 → {preview}{gap}，尚未正式验收")
            return True

        items = load_manifest(ROOT)
        out = _submission_dir()
        run_smoke = "smoke" in json.loads(manifest.read_text(encoding="utf-8-sig"))
        delivery_check = None

        def validate_candidate(candidate):
            nonlocal delivery_check
            require_compliant(ROOT, candidate, items)
            if not run_smoke:
                return
            from lib.delivery.checks import CandidateRejected, report as delivery_report
            from lib.delivery.smoke import smoke

            result = smoke(candidate, python=sys.executable)
            if result["status"] != "PASS":
                details = result.get("evidence") or next(
                    (row["evidence"] for row in result.get("checks", []) if row.get("evidence")), "")
                reason = f"{result['status']} / {result['reason']}"
                if details:
                    reason += f"（{details[:300]}）"
                raise ValueError(f"提交包独立运行未通过：{reason}")
            delivery_check = delivery_report(ROOT, candidate, items, smoke_result=result)
            if delivery_check["issues"]:
                raise CandidateRejected(delivery_check["issues"])
            if delivery_check["smoke"]["status"] != "PASS":
                raise ValueError(f"提交包独立运行回执未能核验：{delivery_check['smoke']['reason']}")

        package(ROOT, out, items, validate_candidate=validate_candidate)
    except Exception as exc:
        log(f"打包产物失败: {exc}")
        return False

    if delivery_check is not None:
        delivery_check["output_dir"] = str(out)
        try:
            atomic_json(REPORTS / "DELIVERY_CHECK.json", delivery_check)
        except OSError as exc:
            log(f"⚠️ 正式提交包已验收发布，但无法保存运行回执：{exc}")
    return True


# 「清理全部残留」搬哪些。**只搬本轮的生成物**，不碰框架本身
# （lib/web/ skills/ docs/ regression/ lib/delivery/ config/ 这些是代码不是产物），
# 也不碰产物目录自己（那是落点）。
CLEANUP_RELS = ["reports", "code", "results", "figures", "paper", "paper_appendix",
                "demo", "运行说明.md"]


def _can_cleanup():
    """按钮显不显示：**整链跑完**且工作区里确实还有残留。

    只写完还不够 —— 中途把 reports/code 搬走，回退与重跑就没东西可用了
    （它们读的正是这些目录）。
    """
    return bool(state["run_completed"]) and any((ROOT / r).exists() for r in CLEANUP_RELS)


def _figure_only_defects(issues):
    """这批未解决项是不是**全是"图本身的产出"缺陷**（`category == "diagram"`）。

    是的话，回退到 ④ 只该**重画图**，不该动它的数值产物 —— 见 `_redo_from` 的 `figure_only`。

    口径收紧到"**每一条**都是 diagram 且至少有一条"：只要混进一条别的类别
      （implementation / data_integrity / validation…），就说明数值本身也可能有问题，
      那必须照旧把 `code/`、`results/` 搬走、让它重算。宁可多算一次，不可拿旧数当新数。

    ④/⑦ 解耦后的路由：纯 `diagram` 缺陷由 ⑧ 直接回 ⑦（⑦ 拥有渲染）；只有
      `[lock:data]`（bundle/source 在锁之后变了）不由图步骤回退，那时 category 是
      `data_integrity`，本函数返回 False、`figure_only` 不生效 —— 数据层该搬就搬。
    """
    cats = [str(i.get("category") or "") for i in (issues or []) if isinstance(i, dict)]
    return bool(cats) and all(c == "diagram" for c in cats)


def _taken_over_by(stage):
    """本阶段（⑨ 论文撰写 / ⑬ 按评分判词返修 / ⑩⑪⑫ 三个内容判官）被哪个**后继的论文打磨者**接管了？

    为什么 ⑬ 也在内：⑭排版排在 ⑬ 之后，而它的版式手术会落进
      `paper/sections/*.tex`（定点位移 `\\par\\vspace{9pt}`，见 `reports/FORMAT_REPORT.md` 的 F-1），
      与 ⑬ 改的是**同一批文件** —— 路径层面分不开"这是版式改的还是内容改的"。
      `_LAYOUT_OWNED_PATHS` 那条解耦只覆盖 `paper/_base/` 等少数路径，够不着 `sections/`，
      于是 ⑭ 每跑一次、⑬ 的回执必失配 ⇒ 下一轮 ⑬ 又被拉起来重跑一遍（只改
      `paper/_base/preamble.tex` 并重编 PDF，下一轮 `calls = ['fix']`；不改则零调用）。
      口径：「如果 12 判断过了，那就没 13 什么事了，后续什么 14、15 都跟 12 和 13 没关系了」。

    判「接管者的产物还在盘上」只比**事实半份**（`artifacts` + `outputs`），**不比
      `instructions`**：改一条**共享的**做法要求（`AGENTS.md`）会让拥有者
      自己的回执也失效 —— 拿整份 digest 去比必然落空 ⇒ 接管失效 ⇒ **⑨ 整篇重写**。
      而这条分支的本意只是「论文已被下游合法改写过（⑭ 版式精修 / ⑬ 按判词返修），
      别再重写一遍把它推翻」。所以判据就该是「它的产物还没被动过」。
    """
    sid = stage["id"]
    # 两类适用：① 产物含 `paper/` 的（⑨⑬，被下游改写的是**产物**）；② 内容判官（⑩⑪⑫，
    # 被改写的是**审查对象** —— 口径「打磨不作废内容判决」，见 `_layout_superseded`）。
    if sid in _CONTENT_JUDGE_STAGES:
        if not _layout_superseded(stage):
            return None
        # 实际打磨者可能是 `fix`（`_polisher_owners("mathproof")` 含 fix）—— 别再写死
        #   "format"，否则日志/痕迹会把「正文被 fix 改过」写成「只被 format 版式改过」。
        return _later_paper_owner(stage, owners=_polisher_owners(sid)) or "format"
    if sid not in _PAPER_OWNED_STAGES:
        return None
    return _later_paper_owner(stage)


def _purge_stage_snapshots(sids, dest):
    """把被回退阶段的**展示区快照**移进 `dest/<阶段名>/快照/`（移动，不删除）。

    为什么必须动它：回退把工作区产物搬进 cache 了，而展示区里那份是
    **同一批产物的副本** —— 留着它，用户翻账时会看到"这一轮明明退掉了、快照却还在"，
    和「当前与历史分得清」这条设计相冲。
    """
    moved = 0
    for sid in sids:
        stage = next((s for s in STAGES if s["id"] == sid), None)
        if stage is None:
            continue
        name = str(stage.get("name") or sid)
        src = _stage_dir() / name
        if not src.is_dir():
            continue
        try:
            tgt = dest / name / "快照"
            if tgt.exists():
                shutil.rmtree(tgt, ignore_errors=True)
            tgt.parent.mkdir(parents=True, exist_ok=True)
            src.rename(tgt)
            moved += 1
        except OSError as exc:              # 展示区，别把回退带崩
            log(f"⚠️ 展示区快照搬不动（{name}）：{exc}")
    if moved:
        log(f"🧹 已把 {moved} 个阶段的展示区快照一并移入 cache（可恢复）")


def _purge_pointers(dest):
    """整链清空时，把两个「最新」指针里的内容移进 `dest/最新/`（移动，不删除），再建回空骨架。"""
    from lib.delivery.core import (STAGES_PARENT, STAGES_POINTER, SUBMISSION_PARENT,
                               SUBMISSION_POINTER)
    root = _delivery_dir()
    moved = []
    for pointer in (root / SUBMISSION_PARENT / SUBMISSION_POINTER,
                    root / STAGES_PARENT / STAGES_POINTER):
        if not pointer.is_dir() or not any(pointer.iterdir()):
            continue
        try:
            tgt = dest / "最新" / pointer.parent.name
            if tgt.exists():
                shutil.rmtree(tgt, ignore_errors=True)
            tgt.parent.mkdir(parents=True, exist_ok=True)
            pointer.rename(tgt)             # 整个指针搬走，再懒建回空骨架
            pointer.mkdir(parents=True, exist_ok=True)
            moved.append(pointer.name)
        except OSError as exc:
            log(f"⚠️ 两个「最新」指针搬不动（{pointer.name}）：{exc}")
    if moved:
        log(f"🧹 整链清空：已把 {'、'.join(moved)} 里的旧内容移入 cache（可恢复）")


def _redo_from(sid, keep_rounds=False, figure_only=False):
    """作废 sid 及其后全部回执，并把它们的产物**非破坏性**暂存到 cache/。返回暂存清单。

    抽出来是为了让 /api/redo（用户手动重跑）与「回退」决策共用同一套经过验证的语义。
    """
    start_i = STAGE_IDX[sid]
    # 判词留档：被作废的这几个阶段即将重判，旧的"最终判词"不能继续挂在面板上冒充现任 ——
    #   与 issues_by_stage "过了就撤"同一口径（面板上留着的必须对得上现状）。
    for _s in STAGES[start_i:]:
        state.get("verdict_by_stage", {}).pop(_s["id"], None)
    _save_verdicts()
    # 先暂存、后作废：反过来（先 _invalidate_from）时若暂存中途抛错（Windows 上
    #   有别的进程占着文件 → WinError 32，Excel/Acrobat/编辑器开着报告是常态），
    #   回执已经清空、产物只搬了一半 —— 状态是错的。先搬，搬不动就不作废。
    # 落点：`<选定目录>/cache/<题目标识_日期_时间>/` —— 残留阶段全部塞进**同一个**时间文件夹，
    # 而不是每个 rel 一个 `cache/<ts>_<名>/`。这样从 cache 里一眼能看出是哪一轮、哪几个阶段。
    from lib.delivery.core import delivery_name
    # 题目标识非法时**退化**，绝不为一个名字把整条回退路炸掉：
    #   面板可能填出 `题目标识:日期.时间` 这类非法名，而 `/api/start` 只
    #   `except OSError` 没校验就落了盘；若这里抛 ValueError，之后每次
    #   `/api/redo` 或「回退到 X」都会 500，而黄灯那条路在调用本函数**之前**
    #   就清了 pending ⇒ 面板消失、产物没搬、链也没起。
    try:
        # 用**记录值**（这道题的标识），与两个「最新」的归档、以及面板显示的落点同口径；
        #   用面板框里的值的话 ⇒ 在面板改了标识后，提示写 A 而实际建的是 B。
        _stamp = delivery_name(_recorded_problem_id())
    except ValueError:
        log("⚠️ 题目标识含 Windows 保留字符 —— 本次暂存目录名退到只用时间戳")
        _stamp = delivery_name("")
    dest = _cache_dir() / _stamp
    # **按阶段分文件夹**：`<时间>/建模设计/ANALYSIS_MODELING_REPORT.md`、`<时间>/编码计算/code/`…
    #   而不是把 `reports/xxx.md`、`paper/` 通通拍平进同一个目录。用户要的就是这个形状：
    #   从 cache 里一眼看出"这一轮退到了哪几步、每步留下了什么"。
    # 门禁的**裁决侧车**也是产物（`run_stage` 的 markers 同此口径）——
    # 漏了它，新一轮门禁会带着旧裁决开跑；而旧裁决的指纹必然对不上，白亮一次「裁决过期」。
    # **纯图缺陷：不搬 ④ 的数值产物**。
    #
    #   动机与判据（这件事该**自动**判，不该让人在两个按钮里选）：
    #   ④/⑦ 解耦后，纯 `diagram` 缺陷由 ⑧ 直接回 ⑦（⑦ 拥有 `figures/make_figures.py`），
    #   不会再建议回 ④。但用户仍可在面板上手动选 ④；若回执全是 `diagram`，那说明
    #   只是图面问题，不该把 `code/outputs/*.npz` 与 `results/*.xlsx` 整包搬走逼它重算。
    #   而 `ARTIFACTS["code"]` 现在含 `figures/data`/`spec`/`*.lock.json` —— `figure_only=True`
    #   时连数据层也不搬（数据没变，重算/重出 bundle 都是白跑）。
    #   交回单 §4 的口径不变：「这一单**一条都不许触发重算**」。
    #
    #   判据由 `_figure_only_defects` 给（**每一条**未解决项都是 diagram）。此时：
    #     · 该阶段的**产物一件不搬** —— 数值没问题，搬走只会白跑小时级；
    #     · 但它的**回执照样作废**（下面的 `_invalidate_from`）→ 它仍会重跑
    #       （重跑 ≠ 重算：提示会明确要求只改画图脚本、只重渲染）。
    #   非纯图缺陷（混进 implementation / data_integrity / validation 等）走原路，照搬不误。
    # 「哪个阶段有哪些产物」的唯一出处是 `_stage_rels()` —— 阶段镜像（`_snapshot_stage`）
    #   用的是同一份，免得两处各维护一套、迟早漂移。
    def _rels(s):
        # `own_only=True`：只搬"本阶段是第一声明者"的产物。见 `_stage_rels` 的说明 ——
        #   少了它，「从 ⑫ 重跑」会把 ⑬⑭ 共同声明的 `paper/`、`paper_appendix/` 整目录
        #   搬进 cache，⑫ 的审查对象当场就没了。
        paths = _stage_rels(s["id"], figure_only=figure_only, own_only=True)
        if sid == "drawio":
            # 同题局部返修继承色表。换题随 reports/ 归档。
            paths = [rel for rel in paths if rel != FIGURE_COLOR_PLAN]
        return paths

    # 「整链从头重跑」的判据：目标阶段是**链上第一个真正干活的阶段**。
    #   三处都写死 `start_i == 0` 的话 —— ⓪ 读题（只读题、只写自己的报告）插到下标 0 之后，
    #   那个条件对"从 ① 文献定向 重跑"**永远不再成立** ⇒ 上一轮的提交件指针与返修回执不再
    #   被收走，面板会挂着"提交件 → …（已生成）"，而那份包其实是上一轮的（两条既有用例
    #   `test_a_full_wipe_also_clears_the_showcase_and_the_two_pointers` /
    #   `test_full_wipe_archives_artifacts_and_receipts` 当场变红）。
    _from_top = start_i <= STAGE_IDX["literature"]
    cleared = []
    for s in STAGES[start_i:]:                       # 非破坏性：移入 cache/，可恢复
        cleared += _stash_paths(_rels(s), dest_root=dest / s["name"])
    _invalidate_from(start_i)
    if _from_top:
        # **整链清空**（从 ① 文献定向 重跑）时必须把**回执**一起收走，否则新的一轮会当场卡死：
        #   回执留在 runtime/quality/feedback/ 里，而新的一轮 ② 建模设计 是**没有回执**的一轮
        #   —— 收尾自检 `check_receipts` 会看到「有回执、没台账」，要它凭空交一份台账
        #   （台账要答的那份回执根本不属于这一轮），于是全链在第 2 步挂起、白跑一遍。
        #   只清产物不清回执 = 把上一轮的语义泄漏进新一轮。
        #   只在整链从头重跑时做（`_from_top`）：**局部回退**（回退到 ② 建模设计）时那份回执正是
        #     analysis 要答的，收了就等于把返修回执弄丢了。
        cleared += _stash_paths(["runtime/quality/feedback"], dest_root=dest / "回执")
    # 展示区也要跟着走：工作区产物已经搬进 cache 了，而
    #   `各阶段产物/最新产物/<阶段名>/` 里还挂着**同一批已经被搬走的**东西 ——
    #   用户翻账时会看到"不存在的东西"。这里把被回退阶段的快照也移进 cache
    #   （与工作区原件落进同一个时间文件夹、`<阶段名>/快照/`），可恢复、不删除。
    _purge_stage_snapshots([s["id"] for s in STAGES[start_i:]], dest)
    if _from_top:
        # 整链清空 = 从头画，阶段↔图的归属也跟着归零（否则新的一轮会带着旧的归属）
        _save_figure_attr({})
        # 整链清空：「两个最新」指针里装的是**上一题/上一轮**的提交件与阶段快照，
        #   而它们不在工作区里 —— 不处理的话 `submission_exists` 仍是 True、面板显示
        #   "有提交件"，链其实停在 ①；对那份旧包跑 `delivery check` 还会判 PASS
        #   （它确实是上一轮合规的包）。移进 cache 的 `最新/` 下，可恢复。
        _purge_pointers(dest)
    HANDBACK.unlink(missing_ok=True)
    # 黄灯必须跟着一起灭。`_redo_from` 把阶段全打回 idle、产物也搬走了，
    #   而 pending 描述的是**某个阶段的某个产物现在该拿它怎么办** —— 产物都不在了，
    #   留着它等于让面板对着一个不存在的对象等决策（整链清空后 UI 仍显示
    #   「等待你决策：重跑本门禁」，而那份报告已经被搬进 cache）。
    #   局部回退（rollback 决策）那条路本来就在调用方清过，这里再清一次是幂等的。
    _set_pending(None)
    state["halt_gate"] = False
    state["halt_reason"] = ""
    state["last_tail"] = ""
    if _from_top:
        # 整链清空连**人工决策清单**一起收走：它记的是上一轮那次挂起的判据与回执，
        # 新一轮从头跑时它已经没有任何指代对象，留着只会误导（`_halt` 每次都会重写它）。
        cleared += _stash_paths(["reports/HIL_DECISION.md"], dest_root=dest / "回执")
    for k in state["stages"]:
        state["stages"][k] = "idle"
    state["progress"] = {"done": 0, "total": len(STAGES)}
    if not keep_rounds:
        state["rounds"] = {}
    return cleared


class StageReq(BaseModel):
    stage: str

@app.post("/api/redo")
async def redo(req: StageReq):
    """清空某阶段及其后全部产物 → 重跑会从该阶段开始（前序已有产物会自动跳过）。"""
    if state["running"]:
        raise HTTPException(409, "运行中不能移动阶段产物，请先停止并等待执行结束")
    if _intake_transaction_path().exists():
        raise HTTPException(409, "读题确认正在恢复，请先在 ⓪ 的面板继续提交")
    sid = req.stage
    if sid not in STAGE_IDX:
        raise HTTPException(400, f"未知阶段 {sid}")
    cleared = _redo_from(sid)
    # 被清掉的阶段，它的**决策面板也要跟着作废**。
    #   点「暂停当前阶段→清空→从⑨重跑」后，⑩ 的 `paused` 黄灯会**留在面板上** ——
    #   那个阶段的产物与回执都已被清空，面板却还在问"这一步怎么办"（而 `running=True` 时
    #   点它还回 409），看起来像"没反应"或"界面错乱"。`/api/start` 不清 pending
    #   （它只清 retry_cap / seed_hints / attempts —— `paused` 是留给用户决策的入口）。
    #   判据：pending 指向的阶段 **≥ 被清空的阶段** ⇒ 它的上下文已被清掉 ⇒ 丢弃。
    p = state.get("pending")
    if p and p.get("stage") in STAGE_IDX and STAGE_IDX[p["stage"]] >= STAGE_IDX[sid]:
        log(f"已清空 {sid} 及之后 ⇒ 丢弃指向 {p['stage']} 的残留决策面板（它的产物已作废）")
        _set_pending(None)
    log(f"已把 {sid} 及之后产物暂存至 cache/（未删除，可恢复）: {cleared}")
    return {"ok": True, "cleared": cleared}


class DeliveryReq(BaseModel):
    output_dir: str | None = None
    problem_id: str | None = None
    template: str | None = None
    team_number: str | None = None
    problem_chosen: str | None = None
    contest_year: str | None = None


@app.get("/api/delivery")
async def get_delivery():
    """当前产物设置，以及正式包、提交预览与阶段快照的路径。"""
    return _delivery_status()


@app.post("/api/delivery")
async def set_delivery(req: DeliveryReq):
    """保存产物设置。题目标识先过一遍校验 —— 含 Windows 保留字符就拒，别等归档时才炸。"""
    from lib.delivery.core import delivery_name, resolve_output_dir
    cfg = _delivery_config()
    out_dir = cfg["output_dir"] if req.output_dir is None else req.output_dir
    pid = cfg["problem_id"] if req.problem_id is None else req.problem_id
    tpl = cfg["template"] if req.template is None else str(req.template).strip()
    team_no = cfg["team_number"] if req.team_number is None else req.team_number
    prob_ch = cfg["problem_chosen"] if req.problem_chosen is None else req.problem_chosen
    c_year = cfg["contest_year"] if req.contest_year is None else req.contest_year
    if req.template is not None and state.get("running"):
        raise HTTPException(409, "阶段运行中不能切换模板；先暂停/结束本轮再切换")
    if tpl and tpl not in {t["id"] for t in _paper_templates()}:
        raise HTTPException(400, f"未知模板：{tpl}")
    team_no, prob_ch, c_year = _validate_contest_meta(team_no, prob_ch, c_year)
    if str(pid or "").strip():
        try:
            delivery_name(pid)
        except ValueError as exc:
            raise HTTPException(400, str(exc))
    _save_delivery_config(out_dir, pid, tpl, team_number=team_no,
                          problem_chosen=prob_ch, contest_year=c_year)     # 归一化在 _save_delivery_config 里收口
    meta_changed = (req.team_number is not None or req.problem_chosen is not None
                    or req.contest_year is not None)
    if req.template is not None or meta_changed:
        try:
            if tpl:
                _write_effective_profile(tpl)
            elif req.template is not None:
                (ROOT / "runtime/effective_profile.json").unlink(missing_ok=True)
        except OSError as exc:
            raise HTTPException(500, f"模板选择写不进 runtime/effective_profile.json：{exc}")
    return {"ok": True, "resolved": str(resolve_output_dir(ROOT, out_dir)), "template": tpl,
            "team_number": team_no, "problem_chosen": prob_ch, "contest_year": c_year}


class ArchiveReq(BaseModel):
    name: str | None = None          # 手动归档的可选名称；空 = 只用时间
    problem_id: str | None = None    # 兼容旧前端/测试
    output_dir: str | None = None


@app.post("/api/archive")
async def archive_delivery(req: ArchiveReq):
    """**手动轮转**：把两个「最新」指针归档成 `<名称_日期_时间>/`（名称可空 = 只用时间）。

    换题时这件事是自动的（`_prepare_workspace` → `_rotate_pointers`）；这个按钮留给两种
    正当需求：① 输入没变也想划一条边界（把这题冻结成一份归档再在其上做实验）；
    ② 自动轮转被占用文件挡回时的手动恢复出口。

    名称只在**手动**归档时询问；自动换题一律只用时间戳。顺带把产物路径存下来。
    """
    if state["running"]:
        raise HTTPException(409, "运行中不能归档产物，请先停止")
    cfg = _delivery_config()
    archive_name = req.name if req.name is not None else (req.problem_id or "")
    archive_name = str(archive_name or "").strip()
    if archive_name:
        from lib.delivery.core import delivery_name
        try:
            delivery_name(archive_name)
        except ValueError as exc:
            raise HTTPException(400, f"归档名不能这么写：{exc}")
    if req.output_dir is not None:
        _save_delivery_config(req.output_dir, cfg["problem_id"], cfg["template"])
    try:
        info = _rotate_pointers(reason="手动归档", problem_id=archive_name)
    except RotationBlocked as exc:
        raise HTTPException(400, f"归档未完成（两个「最新」都还在原地）：{exc}") from exc
    # 如实回答：两个「最新」都是空的时候 `rotate_pointer` 只建骨架、**不建归档目录**
    #   （`rotated` 为空）。此时回一个 `archived_to` 指向不存在的路径，前端就会打出
    #   「已归档 → X/」——冒充成功。旧实现在同等情形回 400，这里保留那个诚实度。
    # 只收编了残留也算「有事发生」—— 否则接口说「两个「最新」都是空的，什么都没有」，
    #   而盘上明明多出一个带日期的归档目录。
    created = bool(info["rotated"] or info.get("orphaned"))
    resp = {"ok": True, "name": info["name"], "rotated": info["rotated"], "created": created}
    if created:
        # 报**真正被改名的那些落点**：硬编码成 `提交作品/<name>` 的话，
        #   而「链只跑到一半就点归档」是常态 —— 那时只有 `各阶段产物/最新产物` 非空、
        #   `提交作品/最新作品` 还没东西（⑨ 起每阶段收尾才同步；再早的链它从未建过）⇒ 回的是一个**从未建过**的
        #   路径，正是同一个函数上面那条注释要防的「冒充成功」。
        resp["archived_to"] = list(info["rotated"])
    else:
        resp["note"] = "两个「最新」都是空的（没有什么可归档的），只把骨架目录建了回来"
    return resp


class WipeReq(BaseModel):
    confirm: str = ""


#: 删本题要原样打出来的暗号（照 `#wipe_btn` 手输"清空"的先例：不可逆的操作不能一键完成）
WIPE_CONFIRM_WORD = "删除本题"
#: 「删除全部内容」的暗号。与上面那个**必须不同**：这条连题面一起删，
#   用同一个词就拦不住"想删产物、手一滑把题面也删了"。
WIPE_ALL_CONFIRM_WORD = "删除全部"

#: 「删除全部内容」比「不归档删除本题」**多删**的顶层东西 —— 跑题时吃进来的原件、草稿，
#: 以及 ⓪/① 自己生成的规划件。都不是框架（`lib/ skills/ docs/ regression/ config/` 一样不在此列）。
#: `plan.md`/`todo.md` 是 `0Start-mathmodel` 每道题生成在项目根的两份产出（`_input_paths` 里
#:   ① 的输入清单就有 `plan.md`）；`tmp/`（**不带下划线**那个）是各阶段探针与"改前副本"的落点
#:   （`skills/_references/stage_discipline.md` 与 7/9/13/14/15 的 SKILL 都明写往这儿写），
#:   与 `_tmp/` 是**两个**目录，两个都要收（`stage_discipline.md` 自己就提醒过"另有散落的在 tmp/"）。
# `cache` 也可能出现在根目录；当前暂存都传 `dest_root`，但根级目录仍可能残留。
# 既然「删除全部内容」承诺回到刚 clone，就不能留下第二个 cache 根。
WIPE_ALL_EXTRA_RELS = ["request", "data", "_tmp", "tmp", "cache", "plan.md", "todo.md"]


@app.post("/api/wipe-problem")
async def wipe_problem(req: WipeReq):
    """「不归档删除本题」：删产物与状态，**保留题面与附件**（全部口径见 `_wipe`）。"""
    return await _wipe(req, "products")


@app.post("/api/wipe-all")
async def wipe_everything(req: WipeReq):
    """「删除全部内容」：把这道题在机器上留下的一切删干净，回到刚 clone 的状态。

    比「不归档删除本题」多删：`request/`（题面、附件、`_inbox/`）、`data/`（数据集落点）、
      `_tmp/` 与 `tmp/`（阶段草稿与探针）、`plan.md`/`todo.md`（每道题的规划件）、
      `产物/cache/` 里**全部**归档（含往届，不可恢复）、`runtime/quality/` 整棵
      （含 `intake/kept/` 那份"不动它"的原件副本）、`runtime/.watch_*.json`。
    `__pycache__` **不删**：那是 Python 给项目自己的代码做的缓存，不是题的产物
      （用户明确要求"只删题的产物，别动项目自己的东西"）。
    保留面只剩框架本体与本机配置 —— 也就是说，删完**下一次要重新上传赛题**。
    另立端点而不给 `wipe-problem` 加参数：两条路的暗号、确认文案、删除面都不同，
      共用一个入口时面板少传一个字段就从"删产物"变成"连题面一起删"。
    """
    return await _wipe(req, "everything")


async def _wipe(req: WipeReq, scope: str):
    """**不归档、直接删掉产物与状态**（`products`）/ 连原件一起删（`everything`）。

    这是全仓**第一条真删数据的路径**。别的都是 `rename`（归档）或 `move`（🧹 清理、
      「清空全部」也是移进 cache）—— 所以这里三道闸：运行中 409、必须原样打暗号、
      每一步删了什么逐条回给面板并写日志（人要能看出"到底动了什么"）。
    边界随 `scope` 分两档，**框架本体两档都不碰**（`lib/ skills/ docs/ regression/ config/`、
      `AGENTS.md`、`.env`、`config/*.local.json`、项目自带的试跑示例目录 都是项目自己的东西，不是题的产物）：
      · `products`（不归档删除本题）：删产物 + 删状态，**保留题面与附件** ——
        `request/`（题面、附件、`_inbox/`）与 `data/` 一个字节都不动，那是传进来的原件；
      · `everything`（删除全部内容）：连 `request/`、`data/`、`_tmp/`、`产物/cache/` 的全部归档、
        `runtime/quality/` 整棵（含 `intake/kept/` 那份"不动它"的原件副本）一起删 ——
        目标是"回到刚 clone 的状态"，所以下一次要重新上传赛题。
    必须自己补的三件事（归档靠 `rename` 天然办到，删除得显式做）：
      ① 重建两个**空**的「最新」指针 —— `_delivery_status` 与 `lib/delivery/checks.py` 都假定
         那两层结构在（`resolve_output_dir` 只拼路径、不建目录）；
      ② 收掉内存里的黄灯与轮次态，否则面板上还挂着一盏指向已删文件的灯；
      ③ **把 `workspace.json` 重写成当前的 `_source_digest()`** —— 否则下一次点「开始全链」会因为
         digest 对不上被当成**换题**，白跑一轮 `_rotate_pointers` + `_invalidate_from(0)`
         （产物已经没了，那一轮转只会产出两个空归档目录）。
    """
    every = scope == "everything"
    if not every and _intake_transaction_path().exists():
        raise HTTPException(409, "读题确认还在恢复，保留原件与事务记录。请先在 ⓪ 面板继续提交。")
    word = WIPE_ALL_CONFIRM_WORD if every else WIPE_CONFIRM_WORD
    if state["running"]:
        raise HTTPException(409, "有链正在跑 —— 先停掉再删（绝不在它跑着的时候动它的文件）")
    if (req.confirm or "").strip() != word:
        raise HTTPException(400, f"没确认：请原样输入「{word}」")
    # 一个真正的独占闸：光看 `state["running"]` 是
    #   "先查后做"，中间那个窗口里 `/api/start` 照样能起链 —— 而这条删除要遍历好几个目录，
    #   期间链已经把阶段状态写成 stage2 了，wipe 第⑥步又把它刷回 idle ⇒ 黄灯重新点亮、
    #   托管模式下还会"删完又起链"。用一个**带时间戳**的标志把窗口关掉，`/api/start` 侧也认它。
    #   用时间戳而不是布尔：万一中途抛异常没能清掉，300 秒后自动失效 —— 免得一次失败把
    #   "起链"永久锁死（那种故障比它要防的竞态更烦人）。**放在确认暗号之后**：暗号打错不该占着闸。
    state["wiping_at"] = time.time()
    from lib.delivery.core import (STAGES_PARENT, STAGES_POINTER, SUBMISSION_PARENT,
                                   SUBMISSION_POINTER)
    out_root = _delivery_dir()
    # 产物根**可以被用户设到仓外任意目录**（`resolve_output_dir` 对仓外绝对路径原样返回，
    #   只挡"等于项目根"这一种）。而「删除全部内容」要在它下面整棵删 `cache/`、
    #   删两个父目录里**除指针外的所有子目录** —— 万一那是个跟本项目无关的目录，
    #   里面同名的 `cache/` 就会被连坐 rmtree。所以先把"这是不是本项目的产物根"认出来：
    #   两个「最新」指针是我们建的，它们在 ⇒ 认作自己的地盘；仓内（默认 `<根>/产物/`）
    #   也认。**认不出的只做指针本身那点活**（那两处是我们建的路径，删不到别人），
    #   整棵删一律跳过并在日志里说明 —— 宁可留个尾巴，不可删错别人的目录。
    def _inside(p, base):
        try:
            p.resolve().relative_to(base.resolve())
            return True
        except (OSError, ValueError):
            return False

    ours = (_inside(out_root, ROOT)
            or (out_root / SUBMISSION_PARENT / SUBMISSION_POINTER).is_dir()
            or (out_root / STAGES_PARENT / STAGES_POINTER).is_dir())
    if not ours:
        log(f"⚠️ 产物根 {out_root} 认不出是本项目的（仓外、且没有两个「最新」指针）"
            f"—— 只清指针本身，不整棵删 cache/ 与其他归档目录")
    removed = []
    failed = []          # 删不掉的项：必须回给面板（下面 `runtime/web_run.log` 会被本函数删掉，
                         #   只写日志的话警告自己也会被冲掉）

    def _rm(p, label):
        """删一个文件/目录，**删不掉也不算失败**（记进 `failed` 回给面板）—— 被别的程序
        占着时宁可留个尾巴让人看见，也不要删到一半抛异常、留下说不清的状态。"""
        try:
            if p.is_dir():
                shutil.rmtree(p)
            elif p.exists():
                p.unlink()
            else:
                return
            removed.append(label)
        except OSError as exc:                                        # noqa: BLE001
            failed.append(label)
            log(f"⚠️ 删不掉 {label}：{exc}（被别的程序占着？关掉再删一次）")

    # ① 本题在工作区里的产物（清单与 🧹 清理**同一份**，不另立一套）；
    #    「删除全部内容」再带上跑题吃进来的原件与阶段草稿（repo 里那些脚本、skills、文档都不在此列）
    for rel in CLEANUP_RELS + (WIPE_ALL_EXTRA_RELS if every else []):
        _rm(ROOT / rel, rel + ("/" if (ROOT / rel).is_dir() else ""))
    # ② 两个「最新」指针的**内容**（指针本身马上重建）
    for pointer in (out_root / SUBMISSION_PARENT / SUBMISSION_POINTER,
                    out_root / STAGES_PARENT / STAGES_POINTER):
        _rm(pointer, str(pointer.relative_to(out_root)) + "/")
        try:
            pointer.mkdir(parents=True, exist_ok=True)                # 骨架要留
        except OSError as exc:                                        # noqa: BLE001
            log(f"⚠️ 空指针建不回来（{pointer}）：{exc}")
    # ②b 归档出来的**兄弟目录**（`<产物根>/各阶段产物/<题目标识_日期_时间>/` 这种）。
    #     换题轮转与「📦 归档本题并换新」都是把两个「最新」**就地改名**成同级目录 ——
    #     上面的循环只清两个指针本身，这些兄弟一个都碰不到。不清的话，"删除全部内容"
    #     跑完之后面板上是空的、`产物/` 里却躺着一摞用户认不出来的旧归档
    #     （否则用户认不出这些归档是什么、也不知道该删哪些）。
    #     **只在 `everything` 口径下删**：`products` 的承诺是"删本题的产物"，
    #     而这些归档正是用户当初**特意**点「📦 归档本题并换新」留下来的东西，
    #     连坐删掉就与那个按钮上的字和确认框里的承诺都不符（与 cache 那条同一个道理）。
    if every and ours:                                                # 认不出是谁的地盘就不整棵删
        for parent in (out_root / SUBMISSION_PARENT, out_root / STAGES_PARENT):
            if not parent.is_dir():
                continue
            for child in sorted(parent.iterdir()):
                if child.name in (SUBMISSION_POINTER, STAGES_POINTER):
                    continue                                          # 指针刚重建，跳过
                _rm(child, f"{parent.name}/{child.name}/")
    # ③ 归档与清理的落点 —— **只清本题的那一份，别动往届**。
    #    `cache/<归档名>/` 里躺着的是**被轮转出去的那道题**的产物原件；`cache/` 下按题分目录，
    #    把整棵 rmtree 会**连带删掉上一题唯一的副本** —— 那正是确认框里承诺"保留"的东西。
    #    归档名就是 `<题目标识>_<日期_时间>`，而本题的标识由 `workspace.json` 记着
    #    （`_recorded_problem_id()`），按前缀精确匹配即可。
    pid_prefix = str(_recorded_problem_id()).strip()
    cache = out_root / "cache"
    if cache.is_dir() and ours:       # 认不出的产物根：连按前缀删也免了（同 ②b 的理由）

        if every and ours:
            # 「删除全部内容」的语义就是"一题都不留"。往届归档是不可恢复的，所以**逐条报名字**
            #   再删 —— 删完就没法再数了，日志是唯一能回看"到底删掉了哪几题"的地方。
            for child in sorted(cache.iterdir()):
                log(f"（连往届一起删：cache/{child.name}）")
            _rm(cache, "cache/（含全部归档）")
        elif not pid_prefix:
            # 认不出"本题"是谁（`workspace.json` 里没记题目标识）⇒ **一个都不删**。
            #   猜错的代价是删掉上一题唯一的副本，而那是不可恢复的；留着最多是占点空间。
            log(f"⚠️ 认不出本题标识，cache/ 一律保留（{len(list(cache.iterdir()))} 项）")
        else:
            for child in sorted(cache.iterdir()):
                if not child.name.startswith(pid_prefix + "_"):
                    log(f"（保留往届归档：cache/{child.name}）")
                    continue
                _rm(child, f"cache/{child.name}")
            if cache.is_dir() and not any(cache.iterdir()):
                _rm(cache, "cache/")             # 空了就把壳也收掉
    if ours:
        _rm(out_root / "其他产物", "其他产物/")
    # ④ 本题状态：回执 / 黄灯 / 工作区记录 / 返修台账（`feedback/` 尤其要清 ——
    #    它是**无 run_id 过滤的全目录 glob**，残留一条旧回执会让新一轮 ② 必然假报"缺返修台账"）
    qdir = LOG_DIR / "quality"
    kept_dir = INTAKE_DIR / "kept"
    if every:
        # 「删除全部内容」把这一层整棵收掉 —— **包括** `intake/kept/`（下面是"不删"的理由，
        #   那一档只属于 `products`）。题面与原件在 ① 已经删了，kept/ 里那份副本留着才是自相矛盾：
        #   用户要的是"回到刚 clone"，留一份他看不见的原件副本，下次换题只会当垃圾堆在那儿。
        for child in sorted(qdir.iterdir()) if qdir.is_dir() else []:
            if child == INTAKE_DIR and kept_dir.is_dir():
                log(f"（连「不动它」的原件副本一起删：{kept_dir.relative_to(ROOT)}/）")
        _rm(qdir, "runtime/quality/")
    elif qdir.is_dir():
        for child in sorted(qdir.iterdir()):
            # `runtime/quality/intake/kept/` **不能删**：
            #   那是"明确要求不动它"（角色选 `ignore`/`needs_manual`）的原件的**唯一一份** ——
            #   `_materialize_inbox` 是把它们 copy 进 kept/ **再** rmtree 掉 `_inbox/` 的。
            #   删了就正好毁掉确认框里承诺"会留"的东西（与 R4 那个 cache 错法是同一类）。
            #   它的位置在 `runtime/quality/` 下，而这一层是整目录遍历删 —— 必须显式绕开。
            if kept_dir.is_dir() and child == INTAKE_DIR:
                # intake/ 下只删状态（confirmed.json 等），kept/ 整棵留着
                for sub in sorted(child.iterdir()):
                    if sub == kept_dir:
                        log(f"（保留「不动它」的原件：{kept_dir.relative_to(ROOT)}）")
                        continue
                    _rm(sub, f"runtime/quality/intake/{sub.name}")
                continue
            _rm(child, f"runtime/quality/{child.name}")
    # `.watch_*.json` 是 `runtime/health_check.py` 写的两个签名文件（`:216` 进度、`:325` 输入指纹）——
    #   不删的话，下一题首跑会拿上一题的输入指纹比出"输入变更！"的**假警报**。
    for name in ("web_run.log", ".runclock.json", "_chk.js",
                 ".watch_progress.json", ".watch_input.json"):
        _rm(LOG_DIR / name, f"runtime/{name}")
    # ⑤ 重建工作区记录（digest 记成**现在**的 —— 见上面第 ③ 条）
    if every:
        # 题目标识是**每题**的，不是本机配置：删干净后必须清零，否则下一题会继承上一题的
        #   `seeing-sound-…`（面板已不提供编辑入口，留着就再也改不掉）。
        #   `output_dir` / `template` 是本机偏好，保留。
        try:
            _cfg = _delivery_config()
            _save_delivery_config(_cfg["output_dir"], "", _cfg["template"])
        except OSError as exc:                                        # noqa: BLE001
            log(f"⚠️ 题目标识清零失败：{exc}（产物已删，下次启动仍会带着旧标识）")
    try:
        qdir.mkdir(parents=True, exist_ok=True)
        atomic_json(qdir / "workspace.json",
                    {"source_digest": _source_digest(), "run_id": state["run_id"],
                     "problem_id": _delivery_config()["problem_id"]})
    except OSError as exc:                                            # noqa: BLE001
        log(f"⚠️ 工作区记录写不回去：{exc}")
    # ⑥ 内存态：黄灯、轮次、进度，以及**阶段状态全部回到 idle**
    #    （产物和回执都删了，面板上还留着一排完成标记就是撒谎；照 `_start_chain` 重置的那几项来）
    state["wiping_at"] = 0.0                     # 独占闸放行（见开头那段注释）
    _set_pending(None)                           # 用文档化的那一个（它同时把盘上那份删掉）
    # 光清 `pending` 不够：页头的「已挂起 · <原因>」读的是 `halt_gate`/`halt_reason`，
    #   不清就会在删干净之后继续显示**上一轮**的失败原因。
    #   照 `_redo_from` 与 `/api/stop` 那两处的处置，一并收掉。
    state["halt_gate"] = False
    state["halt_reason"] = ""
    state["stale_instr"] = set()
    state["layout_superseded"] = set()
    state["run_completed"] = False
    state["attempts"] = {}
    state["retry_cap"] = {}
    state["seed_hints"] = {}
    state["force_retry"] = None
    state["rounds"] = {}
    state["adv_by_stage"] = {}          # 阶段行上的 📝N 建议条数
    state["issues_by_stage"] = {}       # 📝 面板上半段：该阶段未解决的门禁判据
    # 📝 的"最终判词"留档（过没过都记）。落盘那份就在 `runtime/quality/` 下，
    #   上面整目录删的时候**已经连文件一起删了** —— 这里只同步内存（不再 `_save_verdicts()`，
    #   那会把刚删掉的档立刻写回来）。
    state["verdict_by_stage"] = {}
    # 类型必须与初始化（`:508` `"waived": {}`）和唯一的写点（`:7280`
    #   `state["waived"][sid] = rec`）一致：写成 `set()` 的话，删完之后第一次
    #   「接受并披露」会在**已经落盘之后**抛 `TypeError`（`'set' object does not
    #   support item assignment`）⇒ 盘上多一条 waivers.json、内存与 pending 全没更新。
    state["waived"] = {}
    state["fix_required"] = []          # 同样是类型对齐：初始化 `:529` 是 `[]`，写点也一律赋列表
    state["preserve_fix_rounds"] = False
    state["elapsed_base"] = 0.0
    for value in state["stage_t"].values():
        value.update(elapsed=0.0, start=None)
    for sid in state["stages"]:
        state["stages"][sid] = "idle"
    state["progress"] = {"done": 0, "total": len(STAGES)}
    fail_txt = (f"；⚠️ 没删掉 {len(failed)} 项：{', '.join(failed[:8])}"
                f"{'…' if len(failed) > 8 else ''}（关掉占用它的程序后再点一次）") if failed else ""
    if every:
        log(f"🗑 删除全部内容：删了 {len(removed)} 项（{', '.join(removed[:8])}"
            f"{'…' if len(removed) > 8 else ''}）{fail_txt}；"
            f"**保留**框架本体与本机配置 —— 下次要重新上传赛题")
        kept_txt = ["框架本体（lib/ skills/ docs/ regression/ config/）", ".env 与本机配置",
                    "项目自带的试跑示例目录"]
    else:
        log(f"🗑 不归档删除本题：删了 {len(removed)} 项（{', '.join(removed[:8])}"
            f"{'…' if len(removed) > 8 else ''}）{fail_txt}；"
            f"**保留** request/（题面与附件）、data/、框架本体")
        kept_txt = ["request/（题面与附件）", "data/",
                    "框架本体（lib/ skills/ docs/ regression/ config/）"]
    return {"ok": True, "removed": removed, "failed": failed, "kept": kept_txt, "scope": scope,
            "resolved": str(out_root)}


@app.post("/api/cleanup")
async def cleanup():
    """把工作区里剩下的生成物**移进** `<选定目录>/其他产物/`。

    只在整链跑完之后可用 —— 中途搬走 `reports/`、`code/` 这些，回退与重跑就没东西可读了
    （它们读的正是这些目录）。是**移动**不是复制：搬完项目根就干净了，
    产物目录里那份（提交件 + 其他产物/）才是留下的一整套。
    """
    if state["running"]:
        raise HTTPException(409, "运行中不能清理，请先暂停或停止")
    if _intake_transaction_path().exists():
        raise HTTPException(409, "读题确认正在恢复，请先在 ⓪ 的面板继续提交")
    if not state["run_completed"]:
        raise HTTPException(400, "整链还没跑完 —— 中途搬走这些，回退和重跑就没东西可用了")
    present = [rel for rel in CLEANUP_RELS if (ROOT / rel).exists()]
    if not present:
        return {"ok": True, "moved": [], "dest": str(_delivery_dir() / "其他产物")}
    dest_root = _delivery_dir() / "其他产物"
    moved = _stash_paths(present, dest_root=dest_root)
    log(f"🧹 已把 {len(moved)} 项残留移入 {dest_root}")
    # 说清代价：搬走的正是 `stage_discipline` 第一节要求"返修时直接复用"
    #   的那批产物，而**驱动的回退暂存只找 `cache/`**（`_stash_paths` 的落点是 `<产物>/其他产物/`，
    #   两个地方）⇒ 清理之后再回退/重跑，agent 会以为盘上什么都没有，受影响的量就得重算
    #   （④ 编码计算那种是小时级）。要复用就先手动 cp 回去（前端确认框里也写了同样的提示）。
    log("   （清理后若要从某阶段重跑：上一版产物在这个目录下按阶段名分文件夹，"
        "先 cp 回对应工作区目录再点重跑，否则会重算）")
    return {"ok": True, "moved": moved, "dest": str(dest_root)}


# 人工决策（黄灯）入口


class DecisionReq(BaseModel):
    action: str                       # retry | rollback | disclose | extend | attest | confirm | dismiss | local_fix
    stage: str | None = None          # rollback / attest / local_fix 的目标阶段
    extra_seconds: int | None = None  # extend：**追加**多少秒（不是新的总上限，见 RETRY_CAP_* 注释）
    note: str = ""
    bypass_hold: bool = False         # 仅仲裁非红线自动披露时内部使用
    # 只有 `confirm`（⓪ 读题确认）用得上；缺省一律不影响既有调用方

    problem_text: str | None = None   # 人核对/改过的题面正文（None = 不改，用 AI/机械那份）
    roles: list | None = None         # 逐份原件的去向：[{path, role, target}, …]
    corrections: str | None = None    # 人工更正说明（会进 ① 的提示）


def _call_readonly(prompt: str, *, timeout: int = 90) -> str:
    """用 ZCode 做一次只读调用，供仲裁器与全局项目助手使用。"""
    result = _run_zcode_prompt(prompt, timeout=timeout, sid_prefix="readonly", readonly=True)
    if not result.get("ok"):
        raise RuntimeError(result.get("detail") or "ZCode 只读调用失败")
    return result.get("reply") or ""


def _autopilot_decision(p):
    """托管模式下，**这一次挂起**该自动做什么？返回 `DecisionReq` 或 None（交给用户）。

    用户口径：「阶段超时**自动延长**，推荐回退什么就**自动按照他说的回退**，
    再点一次就取消托管」。所以只认这两类，其余一律交人 —— 尤其是**没有推荐目标**的
    失败、以及「接受并披露」这种要担责任的放行，托管**不替用户做**。
    """
    if not state.get("autopilot") or not isinstance(p, dict) or p.get("hold_for_user"):
        return None
    acts = p.get("actions") or []
    sid = p.get("stage")
    if p.get("kind") == "overtime" and "extend" in acts:
        return DecisionReq(action="extend", stage=sid)          # 不传 extra_seconds ⇒ 用默认追加量
    rec = p.get("recommended")
    if isinstance(rec, str) and rec.strip() and "rollback" in acts:
        rec = rec.strip()
        if (sid == "figreview" and rec != "drawio") or is_cross_zone_backward(sid, rec):
            return None
        # 自旋闸：只看**速率**，不看总次数 —— 见 `AUTOPILOT_SPIN_WINDOW`。
        #   慢循环（一轮一小时、每轮都在真干活）永远够不到这个阈值 ⇒ 托管就一直开着；
        #   秒判自旋（一轮几秒）几十秒内就撞上 ⇒ 那时停下来才是对的。
        #   这里**不按键分桶**（按 `"<挂起阶段>-><目标>"` 分桶的话，写计数那侧求键晚一步、
        #     求出了 `"None->code"`，两个桶永不相等 ⇒ 闸是死的）。自旋是**全局**性质，
        #     本来也不该按键分 —— 换个键接着自旋一样是自旋。
        now = time.time()
        recent = _recent_rollbacks(now)
        if len(recent) >= AUTOPILOT_SPIN_MAX:
            log(f"🤖 托管：最近 {AUTOPILOT_SPIN_WINDOW // 60} 分钟内已自动回退 {len(recent)} 次"
                f"（上限 {AUTOPILOT_SPIN_MAX}）⇒ 每一轮都短到不可能是真在干活，判为**自旋**"
                f"⇒ **自动关掉托管**，这一盏交给你决定")
            state["autopilot"] = False
            state["autopilot_armed"] = False
            return None
        return DecisionReq(action="rollback", stage=rec)
    return None


def _recent_rollbacks(now=None):
    """窗口**内**的自动回退时刻（升序）。窗口外的一律不算 —— 这正是"慢循环不触发闸"的实现。

    单一出处：判闸（`_autopilot_decision`）与记账（`_autopilot_fire`）都走它，
    免得两边各写一遍过滤条件、日后又长出第二个"两边不一致"（旧闸就是这么死的）。
    """
    now = time.time() if now is None else now
    return sorted(t for t in (state.get("auto_rollback_times") or [])
                  if now - float(t) < AUTOPILOT_SPIN_WINDOW)


async def _autopilot_fire():
    """把托管该做的那一步落地。**只能在 `state["running"]` 已经是 False 之后调**。"""
    p = state.get("pending")
    if state.get("autopilot") and isinstance(p, dict) and arbitrator.should_arbitrate(p) and not p.get("arbitration"):
        sid = str(p.get("stage") or "")
        log(f"⚖️ 托管：对 {sid} 的跨域/卡点挂起拉起按需只读仲裁…")
        arb = await asyncio.to_thread(arbitrator.run_arbitration, ROOT, p, call_llm=_call_readonly)
        p["arbitration"] = arb
        state["last_arbitration"] = arb
        emit("state", state2dict())
        verdict_a = arb.get("verdict")
        log(f"⚖️ 仲裁结论：{verdict_a}（redline={bool(arb.get('is_redline'))}）— {arb.get('rationale', '')}")
        req = None
        if verdict_a == "DISMISS_FALSE_POSITIVE":
            req = DecisionReq(action="dismiss", note=f"[仲裁驳回误判] {arb.get('rationale', '')}")
        elif verdict_a == "LOCAL_REPAIR":
            tgt = arb.get("local_target")
            hint = arb.get("repair_hint") or arb.get("rationale") or ""
            rounds = int((state.get("fix_rounds") or {}).get(sid, 0))
            if tgt == "fix" and sid in _FIX_HANDOFF_JUDGES and rounds < _fix_max_rounds(sid):
                req = DecisionReq(action="local_fix", stage="fix", note=hint)
            elif (tgt in STAGE_IDX and sid in STAGE_IDX
                  and STAGE_IDX[tgt] < STAGE_IDX[sid]
                  and not is_cross_zone_backward(sid, tgt)):
                req = DecisionReq(action="rollback", stage=tgt, note=hint)
        elif verdict_a == "ESCALATE_HUMAN" and not arb.get("is_redline"):
            req = DecisionReq(action="disclose",
                              note=f"[仲裁诚实降级披露] {arb.get('rationale', '')}",
                              bypass_hold=True)
        if req is None:
            log("🤖 托管：仲裁建议转交人工确认（硬红线或无可安全自动修复的域内目标），保持挂起。")
            return
    else:
        req = _autopilot_decision(p)
    if req is None:
        if state.get("autopilot") and p:
            log(f"🤖 托管：这次挂起（{p.get('kind')}）没有可自动执行的动作 ⇒ 留给你决定")
        return
    log(f"🤖 托管：自动执行 `{req.action}`" + (f" → {req.stage}" if req.stage else "")
        + ("（阶段超时自动延长）" if req.action == "extend" else ""))
    try:
        r = await _apply_decision(req)
    except Exception as exc:                            # noqa: BLE001 —— 托管失败就退回人工
        log(f"⚠️ 托管自动执行失败（已转人工）：{exc}")
        return
    if r.get("resumed"):
        if req.action == "rollback":
            # 记进**跨 run** 的时刻表（`run_all` 刻意不清它 —— 清了闸就没了，见
            #   AUTOPILOT_SPIN_WINDOW 那段）。只记"真的落实了"的那些。
            #   时刻表的读写都走 `_recent_rollbacks`；这里**不按键分桶** —— 按键分桶的话
            #     `state["pending"]["stage"]` 求键，而这一行是在 `await _apply_decision(req)`
            #     **之后**跑的，那一刻 `_redo_from` 已经把 pending 清成 None ⇒ 记到了
            #     `"None->code"`，与判据读的 `"audit->code"` 永不相等，闸形同虚设。
            now = time.time()
            recent = _recent_rollbacks(now) + [now]
            state["auto_rollback_times"] = recent
            log(f"🤖 托管：自动回退（最近 {AUTOPILOT_SPIN_WINDOW // 60} 分钟内第 {len(recent)} 次；"
                f"≥{AUTOPILOT_SPIN_MAX} 次判自旋并关掉托管）")
        _set_start_index(r.get("resume_index", 0))
        _start_chain()


def _start_chain():
    """起一条新的整链线程。端点必须自己先置 running —— 与 /api/start 同一模式：
    run_all 是进线程后才置的，中间有窗口，用户连点两次会起两条链。

    已经有一条链在跑时**喊一声**：新链会覆盖 `state["run_id"]`，旧链下一处阶段边界
      就会靠栅栏令牌自己收手（见 run_all 顶部），但那之前它会继续写 —— 有一条日志
      才知道发生过「两条链」。这正是「莫名其妙作废」的入口条件，不该是静默的。
    """
    if state["running"]:
        log("⚠️ 已有一条链在跑，仍起新链 —— 旧链会在下一处阶段边界凭 run_id 栅栏自行收手。"
            "若旧链此刻正阻塞在 _call 的看门狗里，它的产物与回执仍可能与新链交叠。")
    state["running"] = True
    threading.Thread(target=lambda: asyncio.run(run_all()), daemon=True).start()


def _retry_hint(sid, pending, note):
    """重试的提示。必须带上上次失败的原始输出 —— 否则就是把同一个 prompt 再发一遍。"""
    h = f"【人工重试】上一次执行 {sid} 失败。原始失败输出：\n" + (pending.get("tail") or "")[:1500]
    if note:
        h += "\n用户要求：" + note
    return h


def _consume_resume_action(stage, index, hints):
    """把「超时黄灯」上的决定交给**正在跑的那条链**落实。

    为什么不让端点自己起新链：超时黄灯时旧 run_all 还活着（阻塞在 _call 的看门狗里），
    起新链会与它抢 state。所以端点只把决定写进 state["resume_action"]，
    看门狗杀完进程、run_stage 返回失败后，由这里落实。

    返回新的 index（继续跑）或 None（按普通失败处理）。
    """
    act = state.pop("resume_action", None)
    if not act:
        return None
    # 必须校验这个决定**属于哪个阶段**。`resume_action` 是全局一次性槽位，而它的写入方
    #   （超时黄灯上的 retry/rollback）与消费方隔着看门狗：若目标阶段赶在看门狗下一轮采样
    #   （≤5s）之前自己成功退出，槽位就没人消费、一路留到**后面某个失败阶段**手里
    #   —— 对 robustness 选的「回退到 code」会被 verify 的失败执行掉：产物被搬进
    #   cache/、从 code 重跑 9 个阶段、还把 verify 的返修回执当 code 的修复指令注入 prompt。
    if act.get("stage") != stage["id"]:
        log(f"⚠️ 丢弃一个不属于本阶段的遗留决定：resume_action(stage={act.get('stage')!r}) "
            f"出现在 {stage['id']} —— 它的目标阶段当时自己跑完了，没人消费它。")
        state["force_retry"] = None
        return None
    state["force_retry"] = None          # 决定已被消费，把「取消并重试」的信号一起收走
    if act["action"] == "retry":
        hints[stage["id"]] = act.get("hint", "")
        _set_pending(None)
        log(f"🔁 [{stage['id']}] 按用户决定取消并重试本阶段")
        return index
    if act["action"] == "rollback":
        tgt = act["target"]
        # 纯图缺陷 → 不搬 ④ 的数值产物（判据见 `_figure_only_defects`）。这里按**当前阶段**
        # 的裁决取 issues（本函数消费的是超时黄灯的决定，pending 已清）；非门禁阶段的裁决是
        # 空壳 ⇒ 借它上一轮拿到的上游门禁回执（见 `_borrowed_upstream_issues`），借不到就保守按"非纯图"。
        cleared = _redo_from(tgt, keep_rounds=True,
                             figure_only=_figure_only_defects(
                                 (_gate_decision(stage).get("issues")
                                  or _borrowed_upstream_issues(stage) or [])))
        for s in STAGES[STAGE_IDX[tgt]:index + 1]:
            hints[s["id"]] = act.get("hint", "")
        _set_pending(None)
        log(f"↩ [{stage['id']}] 按用户决定回退到 {tgt}；产物已暂存 cache/（未删除）: {cleared}")
        return STAGE_IDX[tgt]
    return None


async def _apply_decision(req: DecisionReq) -> dict:
    """校验并落实一个人工决策。协程 —— 测试要直接 await 它，不走 HTTP 线程。"""
    p = state.get("pending")
    if _intake_transaction_path().exists():
        if req.action != "confirm":
            raise HTTPException(409, "读题确认正在恢复，请继续提交已核验的文件")
        if (p or {}).get("kind") != "intake":
            p = _restore_intake_confirmation("上一笔读题确认尚未提交，请继续确认。")
    # attest 是唯一允许"无黄灯"执行的动作（它答的是「手工改了某阶段的产物，以当前盘面
    #   重新认证」，与有没有黄灯无关），但它**不能**在链正在跑时执行：
    #   `_do_attest` 一律返回 resumed=True，端点据此再起一条 run_all —— 而 run_all 既不看
    #   state["running"]、一进来就把所有阶段重置为 idle，于是两条链共享同一份 state、
    #   都在写回执、都在调模型（超时黄灯期间链**确实还在跑**，那正是它的定义）。
    if req.action == "attest" and state["running"]:
        raise HTTPException(409, "链正在运行，不能做人工认证 —— 请先「⏹ 停止」，"
                                 "或等它跑完/亮黄灯后再认证")
    if not p and req.action != "attest":
        raise HTTPException(409, "当前没有待决策项")
    if not p:
        return await _attest_without_pending(req)
    # `overtime` 的语义是「**进程还在跑**，只是超了限时」。链已死时它不成立 ——
    #   形态：超时黄灯期间按 ⏹ 停止后，run_all 走 stopping 出口 break（既不走 _halt
    #   也不清 pending），盘上留下一个没有链的 overtime pending。此时点「延长」会把
    #   阶段设成 running 且永不回绿、点「再试一次」只写一个没人消费的信号 —— 两个按钮
    #   都报成功却什么都不做。降级成失败黄灯，让它走正常那套（起新链）。
    overtime = p.get("kind") == "overtime" and state["running"]
    # 超时黄灯时链仍在跑，那正是要决策的场景 → 必须放行；其余运行中一律拒绝
    if state["running"] and not overtime:
        raise HTTPException(409, "链正在运行且不是超时等待态，请先停止")
    # attest 例外：它答的是「手工改了前面某个阶段的产物」，与黄灯发生在哪一阶段无关，
    # 而 p["actions"] 是黄灯那一刻的快照（人改文件在其后，快照必然过期）。它自带完整校验
    # （非门禁 / 产物在盘上 / 客观校验通过 / 回执自检），所以不走这张白名单。
    _allow_extra = (
        (req.action == "disclose" and req.bypass_hold)
        or (req.action == "dismiss" and (p.get("prior_gate_miss") or p.get("hold_for_user") or p.get("arbitration")))
        or (req.action == "local_fix" and (p.get("stage") in _FIX_HANDOFF_JUDGES or p.get("arbitration")))
    )
    if req.action != "attest" and not _allow_extra and req.action not in (p.get("actions") or []):
        raise HTTPException(400, f"当前场景不支持动作 {req.action}（可用：{p.get('actions') or []}）")
    sid = p["stage"]
    stage = next(s for s in STAGES if s["id"] == sid)
    if (sid == "fix" and p.get("fix_handoff") and p.get("fix_required")
            and req.action in {"disclose", "attest"}):
        raise HTTPException(400, "⑬还有必做判词待复核。请重试本阶段或回退到能处理问题的阶段。")
    # ⑬ 的交接单只在「再试一次 / 延长」时保留 —— 这两种动作会让同一轮 ⑬ 继续跑，
    # 跑完必须回跳交接方。回退/披露/认证/停止则放弃这次回跳，标记必须清掉，防止悬空。
    if sid == "fix" and req.action not in ("retry", "extend"):
        state["fix_loop_return"] = ""
        state["fix_handoff_appendix"] = ""
        _clear_fix_batch()
    eff = None
    if req.extra_seconds is not None:
        eff = max(RETRY_CAP_EXTRA_MIN, min(RETRY_CAP_EXTRA_MAX, int(req.extra_seconds)))

    # ① 延长本次限时：不杀进程、不起链，任务一秒没停，看门狗下一轮采样就现读到新上限
    if req.action == "extend":
        # 链已经没了（`kind=overtime` 但 `running=False`：典型是超时黄灯期间按了「停止」，
        #   `run_all` 走 stopping 出口 break、既不走 `_halt` 也不清 pending）。这时「延长」
        #   没有任何在跑的任务可延：照旧执行只会 `_set_pending(None)` + 把阶段置成 running
        #   ⇒ 面板上那盏灯永久停在"正在跑"、链却不存在，用户连重试入口都没了。
        #   与 retry/rollback 的 `overtime` 判据同一口径：链不在就拒绝，状态一律不动。
        if not overtime:
            raise HTTPException(
                409, "这条超时黄灯对应的链已经停了（没有正在跑的任务），「延长」没有可延的对象 —— "
                     "请点「再试一次」重新跑，或「回退」到前面的阶段")
        # **追加**，不是替换。口径：默认 30 分钟到点 → 问 → 加 10 ⇒ 临时上限 40
        #   → 40 到点再问 → 再加…（上限为 CALL_HARD_CAP）。
        #   写成替换的话，填 10 会把上限从 30 **缩短**成 10，而阶段此时已跑 30 分钟 ⇒
        #   超限恒成立、黄灯立刻又亮（配合那个一次性布尔锁还会把它永久压住，58 分钟没提醒）。
        #   按钮上写着「延长」，语义就该是往上加。
        # 到顶就别再"假延长"：`new_cap <= cur`
        #   时照样清黄灯、置 running，并声称"下一次超限会立刻再问你"—— 而**键没变**
        #   （`(cap_s, kind)` 一模一样）⇒ 它再也不会亮，那次调用从此没有墙钟兜底。
        #   现在直接告诉用户"到顶了、这条按钮没用了"，不改任何状态、也不清黄灯。
        cur = _effective_limits(sid)[0]
        eff = eff or RETRY_CAP_EXTRA_MIN
        if cur >= RETRY_CAP_MAX:
            raise HTTPException(
                400, f"已经是总上限 {RETRY_CAP_MAX // 60} 分钟，不能再延长了 —— "
                     f"要么让它继续跑（不点任何按钮，黄灯不影响它），要么「再试一次」/「回退」")
        new_cap = min(cur + eff, RETRY_CAP_MAX)
        state["retry_cap"][sid] = new_cap
        _set_pending(None)
        state["stages"][sid] = "running"
        log(f"⏱ [{sid}] 用户延长本次限时：追加 {eff // 60} 分钟 "
            f"（{cur // 60} → {new_cap // 60} 分钟）→ 任务继续运行")
        emit("state", state2dict())
        return {"ok": True, "action": "extend", "effective_seconds": new_cap,
                "resume_from": sid, "resumed": False}

    # ② 再试一次
    if req.action == "retry":
        hint = _retry_hint(sid, p, req.note)
        if overtime:
            # 取消正在跑的那一次：看门狗每 5s 采样会读到 force_retry 并强杀，
            # 随后由 _consume_resume_action 在本链内重跑本阶段
            state["force_retry"] = sid
            state["resume_action"] = {"action": "retry", "hint": hint, "stage": sid}
            _set_pending(None)
            log(f"🔁 [{sid}] 用户选择取消并重试 → 已通知看门狗强杀，随后在本链内重跑")
            emit("state", state2dict())
            return {"ok": True, "action": "retry", "effective_seconds": eff,
                    "resume_from": sid, "resumed": False}
        state["seed_hints"] = {sid: hint}
        if eff:
            state["retry_cap"][sid] = eff
        # 这是同一批判词的下一轮，不是新链：`run_all` 不要清 `fix_rounds`。
        # 只有**本阶段确实有未结的返修批**才保留；重试 write 这类生产阶段时，
        # 上一关的 `fix_required`/轮数与本阶段无关，留着会让它的首评 soft 被误降级。
        #
        # 门禁重试（尤其是超时/骨架失败后的「再试一次」）若只在 `fix_rounds[sid]`
        # 已经存在时才保留轮数：这类失败没走过 ⑬，轮数恒为 0，
        # 于是每次重试都被当成首评，把整篇重扫一遍（⑮ 可能连跑多次、每次 30–50 分钟）。
        # 只要黄灯里带着上一轮的 issues，就按“同一批复评”接上：把 id 记进
        # `fix_required`、轮数至少记 1，`_rubric_recheck_hint` 才会注入增量提示。
        _recheck_ids = []
        if sid in _FIX_HANDOFF_JUDGES and _is_recheckable_failure(p):
            _recheck_ids = [str(i.get("id")).strip()
                            for i in (p.get("issues") or [])
                            if isinstance(i, dict) and str(i.get("id") or "").strip()]
        if _recheck_ids:
            _remember_fix_batch(stage, p.get("issues") or [])
            state.setdefault("fix_rounds", {})[sid] = max(
                1, int((state.get("fix_rounds") or {}).get(sid, 0)))
            state["preserve_fix_rounds"] = True
            log(f"🔁 [{sid}] 复评重试：沿用上一轮 {len(_recheck_ids)} 条判词 id，"
                f"只做增量复核（不再全量重扫）")
        else:
            state["preserve_fix_rounds"] = bool(
                sid == "fix" or (state.get("fix_rounds") or {}).get(sid))
        _set_pending(None)
        log(f"🔁 [{sid}] 用户选择再试一次（本次限时 {eff or '默认'}）")
        return {"ok": True, "action": "retry", "effective_seconds": eff,
                "resume_from": sid, "resume_index": STAGE_IDX[sid], "resumed": True}

    # ③ 回退到指定阶段
    if req.action == "rollback":
        target = req.stage or p.get("recommended")
        if target not in STAGE_IDX:
            raise HTTPException(400, f"未知的回退目标 {target!r}")
        try:
            _target_index(target, STAGE_IDX[sid])   # 复用同一套校验：必须是当前阶段的前序
        except ValueError as e:
            raise HTTPException(400, str(e))
        feedback = _save_feedback(stage, target=target)
        hints = {s["id"]: feedback for s in STAGES[STAGE_IDX[target]:]}   # 见上：不含 sid 上界
        # 记下「这一轮谁拿到了哪一份回执」—— 交回那条路要用它回查缺陷清单
        #   （见 `_borrowed_upstream_issues`）。记在**回退区间内每个阶段**头上：
        #   它们唯一会再跑一次的时机就是现在，而其中一个可能交回上游。
        _src = state.pop("_last_feedback_folder", None)
        if _src:
            for _s in STAGES[STAGE_IDX[target]:]:
                state["hint_src"][_s["id"]] = _src
        # 指向上游的 advisories 不这么接就**永远送不到**（见 `_fold_in_deferred_advisories`）。
        #   回退正是那个阶段唯一会再跑一次的时机 —— 在这里把它名下的建议一并交给它。
        _fold_in_deferred_advisories(hints, stage, target, sid)
        # 人工在**回退**时补的要求也要带上 —— 与 `retry` 那条路（`_retry_hint(note)`）对齐。
        #   只有 retry 用 `req.note`、回退把它丢掉的话：在面板上写了要求，回退过去的
        #   生产阶段却看不到（口径改成「摘要计入正文额度」后想让 ⑭ 排版与版式
        #   顺手压掉超出的那一页，这句话传不进去，只能靠它自己跑检查才发现）。
        if (req.note or "").strip():
            for _k in list(hints):
                hints[_k] = (str(hints[_k]) + f"\n用户要求：{req.note.strip()}").strip()
        if overtime:
            state["force_retry"] = sid
            state["resume_action"] = {"action": "rollback", "target": target,
                                      "hint": hints.get(target, feedback), "stage": sid}
            _set_pending(None)
            log(f"↩ [{sid}] 用户选择回退到 {target} → 已通知看门狗强杀，随后在本链内回退")
            emit("state", state2dict())
            return {"ok": True, "action": "rollback", "target": target,
                    "resume_from": target, "resumed": False}
        # 纯图缺陷（未解决项**全是** category=diagram）→ 不搬 ④ 的数值产物：
        #   数值没问题，搬了只会逼它从零重算（交回单 §4 自己写着"一条都不许重算"）。
        #   判据在 `_figure_only_defects`，**自动**判 —— 不给人多一个按钮去选。
        _fig_only = _figure_only_defects(p.get("issues") or [])
        # `_redo_from` **自己会** `_set_pending(None)`（在它把事情办成之后）。
        #   这里先清一次的话 —— `_redo_from` 中途抛错（例如题目标识非法）
        #   就变成「面板已消失、产物没搬、链也没起」：只看到一个 500，连重试的
        #   入口都没了。清 pending 必须**晚于**回退成功。
        cleared = _redo_from(target, keep_rounds=True, figure_only=_fig_only)
        state["seed_hints"] = hints
        if _fig_only:
            log(f"↩ [{sid}] 用户选择回退到 {target}；**缺陷全是图本身的产出** → "
                f"该阶段的数值产物原地保留（不重算），只作废回执让它重画。清理清单: {cleared}")
        else:
            log(f"↩ [{sid}] 用户选择回退到 {target}；产物已暂存 cache/（未删除，可恢复）: {cleared}")
        return {"ok": True, "action": "rollback", "target": target,
                "resume_from": target, "resume_index": STAGE_IDX[target],
                "cleared": cleared, "resumed": True}

    # ③b 人工定点修复后重新认证（attest）
    # 场景：门禁/某阶段怎么改都过不去，人手工把产物改好了。此时**不能**让驱动把
    # 「盘面变了」当成「该阶段要重做」—— 重做恰恰会推翻人工修正。
    # 本动作以当前盘面**重新写回执**，让该阶段被复用，链从它后面继续。
    if req.action == "attest":
        # 不读 p["attest_default"]（那是黄灯那一刻的快照，人改文件在其后），也不看
        #   p["actions"] —— 以当前盘面现算，否则「先改文件再点认证」会被挡在门外。
        return _do_attest(req.stage or _attest_default(sid), req.note, cur_sid=sid)

    # ⑤ 确认读题（⓪）：把核对过的题面与分类落盘，然后从 ① 文献定向 起跑。
    #   只有这一处做**文件搬运** —— 因为 `run_stage` 里"阶段执行期间改 request/data
    #     就判 unverified"（见 `_intake_unconfirmed` 上面那段），搬文件绝不能在
    #     阶段内做。放在这里 = 链没在跑，安全。
    if req.action == "confirm":
        if sid != "intake":
            raise HTTPException(400, "「确认」只在 ⓪ 读题那盏灯上有意义")
        return await _do_intake_confirm(stage, req)

    # ④ 接受并披露：必须写机器可读的豁免，不能只写 reason 散文
    if req.action == "disclose":
        rec = {"digest": _input_digest(stage), "at": datetime.now().isoformat(), "note": req.note}
        w = _load_waivers(); w[sid] = rec; _save_waivers(w)
        state["waived"][sid] = rec
        _append_residual(stage, p.get("reason", ""), p.get("verdict", ""),
                         p.get("issues") or [], req.note, state.get("run_id", ""))
        _set_pending(None)
        log(f"✅ [{sid}] 用户选择接受并披露 → 已写 runtime/quality/waivers.json 与 "
            f"reports/_KNOWN_WRITING_RESIDUALS.md；**输入一变该豁免自动失效、门禁重新生效**")
        # 「披露」的语义是**这一步收下了、继续往下**⇒ 起点是**它的下一阶段**，不是它自己。
        #   用 sid 当起点会让链走到它、命中豁免、`continue` —— 结果一样，但白走一趟；
        #   而如果它是最后一个阶段，起点 = 链尾 ⇒ run_all 直接去收交付。
        _nxt = STAGE_IDX[sid] + 1
        return {"ok": True, "action": "disclose",
                "resume_from": (STAGES[_nxt]["id"] if _nxt < len(STAGES) else ""),
                "resume_index": _nxt, "resumed": True}

    # ⑥ 驳回下游误判（跨域质疑经仲裁或人工确认为假阳性）：记录豁免并放行到下一阶段
    if req.action == "dismiss":
        rec = {"digest": _input_digest(stage), "at": datetime.now().isoformat(),
               "note": req.note, "dismissed_false_positive": True}
        w = _load_waivers(); w[sid] = rec; _save_waivers(w)
        state["waived"][sid] = rec
        arbitrator.append_arbitration_note(ROOT, sid, "dismiss", req.note)
        _set_pending(None)
        log(f"⚖️ [{sid}] 驳回下游误判 → 已写入 waivers.json 并放行下一阶段（输入变更自动失效）")
        _nxt = STAGE_IDX[sid] + 1
        return {"ok": True, "action": "dismiss",
                "resume_from": (STAGES[_nxt]["id"] if _nxt < len(STAGES) else ""),
                "resume_index": _nxt, "resumed": True}

    # ⑦ 本域兜底定点修（交 ⑬ fix 或域内目标）
    if req.action == "local_fix":
        tgt = (req.stage or "").strip() or ("fix" if sid in _FIX_HANDOFF_JUDGES else "")
        if tgt == "fix" and sid in _FIX_HANDOFF_JUDGES:
            issues_batch = list(p.get("issues") or [])
            if issues_batch:
                _remember_fix_batch(stage, issues_batch)
            state["stages"][sid] = "done(conditional)"
            state["fix_loop_return"] = sid
            state["fix_handoff_appendix"] = _appendix_sections_digest()
            state["preserve_fix_rounds"] = True
            if (req.note or "").strip():
                state["seed_hints"] = {"fix": f"【本域兜底定点修】{req.note.strip()}"}
            arbitrator.append_arbitration_note(ROOT, sid, "local_fix", req.note)
            _set_pending(None)
            log(f"🔧 [{sid}] 本域兜底定点修 → 交 13Repair-by-rubric-verdict 改写后回 {sid} 复评")
            return {"ok": True, "action": "local_fix", "target": "fix",
                    "resume_from": "fix", "resume_index": STAGE_IDX["fix"], "resumed": True}
        if tgt in STAGE_IDX and STAGE_IDX[tgt] < STAGE_IDX[sid] and not is_cross_zone_backward(sid, tgt):
            return await _apply_decision(DecisionReq(action="rollback", stage=tgt, note=req.note))
        raise HTTPException(400, f"local_fix 不支持目标 {tgt!r}（仅限本域或 ⑬ fix）")

    raise HTTPException(400, f"未知动作 {req.action}")


@app.post("/api/arbitrate")
async def arbitrate_pending():
    """对当前挂起黄灯按需拉起一次只读仲裁，返回三态裁决并写入 pending。"""
    p = state.get("pending")
    if not isinstance(p, dict):
        raise HTTPException(409, "当前没有待仲裁的挂起黄灯")
    arb = await asyncio.to_thread(arbitrator.run_arbitration, ROOT, p, call_llm=_call_readonly)
    p["arbitration"] = arb
    state["last_arbitration"] = arb
    emit("state", state2dict())
    return {"ok": True, "arbitration": arb}


class AssistantChatReq(BaseModel):
    message: str
    history: list = []
    summary: str = ""
    focus_files: list[str] = []


@app.get("/api/assistant/snapshot")
async def assistant_snapshot():
    """返回全局项目助手所需的压缩快照（五域进度、看板、卡点、摘要）。"""
    return assistant.build_project_snapshot(ROOT, state2dict(), _build_kanban_board())


@app.post("/api/assistant/chat")
async def assistant_chat(req: AssistantChatReq):
    """全局项目助手对话：只读诊断 + 返回白名单受控动作建议。"""
    st = state2dict()
    bd = _build_kanban_board()
    return await asyncio.to_thread(
        assistant.ask_assistant,
        ROOT, req.message, req.history, st, bd,
        summary=req.summary, focus_files=req.focus_files, call_llm=_call_readonly,
    )


@app.post("/api/decision")
async def decision(req: DecisionReq):
    # 起链放在端点：_apply_decision 只改状态，测试才能直接 await 它驱动整条路径
    r = await _apply_decision(req)
    if r.get("resumed"):
        # 续跑的**起点**必须由决定说了算：
        #   无条件 `_start_chain()` 的话 ⇒ `run_all` 从 ① 走一遍。①–④ 靠回执能跳过，
        #   但**上游那条裁决过期的门禁**（这里是 ⑤ 结果可信度审计）会在复用之后被
        #   `run_all` 当场真跑一遍 ⇒ 点「接受并披露」⑪、期望去 ⑫，结果**回到了 ⑤**。
        #   `_apply_decision` 一直有 `resume_from` 字段，端点却从没读过它 —— 这次接上。
        _set_start_index(r.get("resume_index", 0))
        _start_chain()
    return r

@app.get("/api/hil")
async def hil():
    """「手工修复」面板的数据：逐条未解决项 + **改哪儿（文件:行）** + 判词原文。

    为什么单独一个端点，而不是塞进 `/api/state`：
      ① **位置会变** —— 人每改一处，它下面所有行的行号就挪了；每次打开面板都现读现算才对。
      ② **`attest_default` 必须现算** —— 它自己的 docstring 就写着「那个值是黄灯亮起那一刻
         算的，而人**总是先改文件、再点认证**」。可面板一直读的是 `pending` 里的**快照**，
         于是"人改完文件之后，认证按钮反而不出现"（把 ⑤ 判词要求的三处
         改完之后，按钮整个不见了 —— 因为它算的是改之前的盘面）。这里改成调用时现算。
    """
    p = state.get("pending") or {}
    sid = p.get("stage")
    stage = next((s for s in STAGES if s["id"] == sid), None)
    issues = []
    for it in (p.get("issues") or []):
        if not isinstance(it, dict):
            continue
        issues.append({
            "id": it.get("id"), "severity": it.get("severity"), "category": it.get("category"),
            "evidence": it.get("evidence"), "fix": it.get("fix"), "recheck": it.get("recheck"),
            # 逐条明细（契约 GAP 等）必须原样带到面板；只传摘要会让 HIL 又退回
            # “去 IMPLEMENTATION_AUDIT.json 里没通过”的一句话。
            "details": it.get("details") if isinstance(it.get("details"), list) else [],
            "targets": _locate_targets(it.get("evidence"), it.get("fix"), it.get("recheck")),
        })
    try:
        att = _attest_default(sid) if sid in STAGE_IDX else None
    except Exception:                          # noqa: BLE001 —— 面板数据，绝不许 500
        att = None
    return {"stage": sid, "stage_name": (stage or {}).get("name", ""),
            "report": (stage or {}).get("report", ""), "reason": p.get("reason"),
            "attest_default": att, "issues": issues,
            "advisories_total": p.get("advisories_total", 0)}


@app.post("/api/pause")
async def pause():
    """**暂停**：从当前阶段停下，并**转黄灯** —— 面板上接着选「再试一次 / 回退到某阶段 /
    接受并披露 / 我已手工修好」。当前阶段的在跑进程会被收掉，回来时从它重试。

    与「停止」的分工：暂停把**出口留好**；停止是硬停，不给决策入口。
    两者都会同时取消一键托管，避免收尾后自动起下一条链。
    """
    running_stage = next((sid for sid, value in (state.get("stages") or {}).items()
                          if str(value) == "running"), "")
    active_stage = str(state.get("cur") or running_stage or "")
    if not state["running"] and not active_stage:
        raise HTTPException(400, "链没在跑，无需暂停")
    state["stopping"] = True          # 与停止复用同一个"请求中断"信号
    state["pause_to_halt"] = True     # 区别只在收尾时要不要建黄灯
    # 暂停是人的明确动作：同时收掉一键托管，否则收尾时 `_autopilot_fire`
    # 会按推荐目标自动起下一条链 —— 用户看到的就是"我明明暂停了，它又跑了"。
    was_auto = bool(state.get("autopilot") or state.get("autopilot_armed"))
    state["autopilot"] = False
    state["autopilot_armed"] = False
    # 叠链遗留：新链已把 running 置 True，旧链的 finally 又把它清成 False，
    # 于是面板看到“链没在跑”，但某个阶段的 agent 还活着。此时没有
    # run_all 会去消费 stopping，pause 必须自己收掉这些已登记的阶段进程。
    if not state["running"]:
        killed = []
        for pid in _live_stage_pids():
            _kill_tree(pid)
            killed.append(pid)
        stage = next((s for s in STAGES if s["id"] == active_stage), None)
        if stage is not None:
            _halt(stage, "你按了暂停：下面是停在这一步的上下文，接着选下一步",
                  "paused", kind="paused")
        else:
            for sid, value in state["stages"].items():
                if str(value) == "running":
                    state["stages"][sid] = "stopped"
        log(f"收到暂停请求（running=false 但阶段仍在跑）：已收掉 "
            f"{len(killed)} 个阶段进程并转黄灯")
        _clock_persist()
        return {"ok": True, "autopilot": False, "killed": killed}
    _clock_persist()
    log("收到暂停请求：从当前阶段停下并转黄灯，由你决定下一步"
        + ("；已同时取消一键托管，收尾后不会自动起下一阶段" if was_auto else ""))
    return {"ok": True, "autopilot": False}


@app.post("/api/stop")
async def stop():
    """**停止**：硬停，不给决策面板（黄灯若已亮着则一并收起）。

    要"停下但保留出口"用 `POST /api/pause`。
    """
    state["stopping"] = True
    state["pause_to_halt"] = False    # 硬停：即使之前请求过暂停，也不建黄灯
    # 硬停=放弃这轮交接，避免 ⑬ 的“回跳某门禁”标记悬空到下一次开始。
    state["fix_loop_return"] = ""
    state["fix_handoff_appendix"] = ""
    # 硬停=放弃这轮交接，连“上一批”一起收掉；否则下一次首评会继承旧 owner。
    _clear_fix_batch()
    # 硬停同样不许托管在收尾时再起一条链（与暂停同一处置）。
    state["autopilot"] = False
    state["autopilot_armed"] = False
    if state.get("halt_gate"):
        state["halt_gate"] = False
        state["halt_reason"] = ""
        _set_pending(None)
        for sid, value in state["stages"].items():
            if value == "awaiting_user":
                state["stages"][sid] = "stopped"
    _clock_persist()          # 尽快落盘，防停机丢累计计时
    return {"ok": True, "autopilot": False}

class AutopilotReq(BaseModel):
    on: bool

@app.post("/api/autopilot")
async def autopilot(req: AutopilotReq):
    """一键托管开关。开着时驱动自动做两件事：
      · 阶段**超时** ⇒ 自动延长本次限时；
      · 有 `recommended`（agent 推荐的回退目标）⇒ 自动按它回退。
    再点一次即取消。其余挂起（没有可自动执行的动作）照旧留给用户 —— 托管不是无条件放行。
    """
    state["autopilot"] = bool(req.on)
    state["autopilot_armed"] = False          # 关掉时顺手撤销还没落实的那一步
    if req.on:
        log("🤖 已开启一键托管：阶段超时自动延长、有推荐目标时自动按其回退"
            "（再点一次取消）")
    else:
        log("🤖 已取消一键托管：之后的挂起都交给你决定")
    # 开启时若**此刻**正挂着一个可自动执行的决定，立刻落实（不用等到下一次挂起）
    if req.on:
        try:
            await _autopilot_fire()
        except Exception as exc:                        # noqa: BLE001
            log(f"⚠️ 托管开启时自动执行异常（已转人工）：{exc}")
    emit("state", state2dict())
    return {"ok": True, "autopilot": state["autopilot"]}

@app.get("/api/state")
async def get_state(): return state2dict()


@app.get("/api/board")
async def get_board():
    """门禁判词与图表任务的 4 泳道看板视图（只读）。"""
    return _build_kanban_board()

# 报告文件名 → 生成它的阶段 id。STAGES 的 report 字段是权威来源；另有几份
# 由生产阶段顺手写、但不在 STAGES.report 里的报告，在这里补登。
_REPORT_STAGE_EXTRA = {
    "WRITING_PLAN.md": "write",          # ⑨ 写作前分配篇幅预算
    "EDITORIAL_CHANGES.md": "write",     # ⑨ 的删移/改写依据
    "FIGURE_TASKS.md": "code",           # ④ 的数据图任务清单（⑦ 读它）
    "FIGURE_PLAN.md": "drawio",          # ⑦ 的最终图计划（⑨/⑭/⑮ 读它）
}
# 不是阶段产物、但会出现在 reports/ 的说明文件：给一个人类可读标签，不硬套阶段号。
_REPORT_STAGE_LABEL_EXTRA = {
    "HIL_DECISION.md": "人工决策",       # 驱动在需要人拍板时生成
}


def _report_stage_map():
    m = {s["report"]: s["id"] for s in STAGES
         if isinstance(s.get("report"), str) and s["report"].endswith(".md")}
    m.update(_REPORT_STAGE_EXTRA)
    return m


_REPORT_STAGE = _report_stage_map()
_STAGE_ORDER = {s["id"]: i for i, s in enumerate(STAGES)}
# 验收报告置顶：它是评委/用户最先要看的最终结论。其余报告按阶段倒序；
# ⑯ Demo 是验收之后的附加交付，紧随验收之后，但不再压过验收。
_REPORT_TOP = {"verify"}


def _files_payload(kind: str = "reports"):
    """报告/图列表：报告按**阶段倒序**（验收置顶，其余⑯→⓪，同阶段再按 mtime 倒序）；
    图按 mtime 倒序。

    为什么报告不按 mtime：工作区经过打包/搬运后，很多报告的 mtime 会变成同一秒，
    再按 mtime 排等于退回字母序。报告天然属于某个阶段，阶段号才是稳定的“生成顺序”。
    验收报告单独置顶（最终结论优先）；无阶段的说明文件（HIL_DECISION）排在阶段报告之后。
    """
    base = REPORTS if kind == "reports" else ROOT / "figures"
    pattern = "*.md" if kind == "reports" else "*.png"
    if not base.exists():
        return {"files": []}
    rows = []
    for p in base.rglob(pattern):
        try:
            st = p.stat()
        except OSError:
            continue
        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        row = {"name": rel, "size": st.st_size,
               "mtime": datetime.fromtimestamp(st.st_mtime).isoformat()}
        order = -1
        if kind == "reports":
            sid = _REPORT_STAGE.get(p.name)
            if sid:
                row["stage"] = sid
                order = 10_000 if sid in _REPORT_TOP else _STAGE_ORDER.get(sid, -1)
            elif p.name in _REPORT_STAGE_LABEL_EXTRA:
                row["stage_label"] = _REPORT_STAGE_LABEL_EXTRA[p.name]
        rows.append((order, st.st_mtime, rel, row))
    if kind == "reports":
        rows.sort(key=lambda x: (-x[0], -x[1], x[2]))
    else:
        rows.sort(key=lambda x: (-x[1], x[2]))
    return {"files": [x[-1] for x in rows[:200]]}


@app.get("/api/files")
async def files(kind: str = "reports"):
    return _files_payload(kind)


async def _save_inbox(files, paths):
    """一键传文件夹：保住结构收进 `request/_inbox/`，然后自动起链读题。

    这里不返回**机械抽取**的题面当确认页的对照列：机械读题整条已拆
      （见 `_intake_panel_fields` 的说明），上传现在只负责把原件收好。
    """
    if paths and len(paths) != len(files):
        raise HTTPException(400, f"相对路径的条数与文件数对不上（{len(paths)} vs {len(files)}）"
                                 "—— 请用页面上的「选文件夹」，不要手工拼 FormData")
    rels = list(paths) if paths else [(f.filename or "") for f in files]
    sizes = [getattr(f, "size", None) for f in files]
    know_sizes = sizes if all(isinstance(x, int) for x in sizes) else None
    try:
        keep, skipped = upload_guard.plan_inbox(rels, know_sizes)
    except upload_guard.UploadRejected as exc:
        raise HTTPException(400, str(exc)) from exc
    keep_set = set(keep)
    # 先写 `_inbox.new/` 再整目录切换：中途失败不能留下半份 inbox（那会让确认页少列文件，
    #   而用户以为传完了）—— 与 `delivery.package` 的"先建新的再切换"同一手法。
    staging = ROOT / INBOX_NEW_REL
    if staging.exists():
        shutil.rmtree(staging, ignore_errors=True)
    saved, total = [], 0
    try:
        for f, raw in zip(files, rels):
            rel = upload_guard.safe_rel_path(raw)
            if rel not in keep_set:
                continue
            dst = staging / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            n = 0
            with open(dst, "wb") as out:
                while True:                            # 流式：`await f.read()` 会整份进内存
                    chunk = await f.read(1 << 20)
                    if not chunk:
                        break
                    n += len(chunk)
                    total += len(chunk)
                    if n > upload_guard.MAX_FILE_BYTES or total > upload_guard.MAX_TOTAL_BYTES:
                        raise HTTPException(
                            400, "超过体量上限（单件 "
                                 f"{upload_guard.MAX_FILE_BYTES // (1024 * 1024)} MiB / 整批 "
                                 f"{upload_guard.MAX_TOTAL_BYTES // (1024 * 1024)} MiB）"
                                 "—— 只传这道题需要的材料；确实需要就这么传的话告诉我，我调上限")
                    out.write(chunk)
            saved.append(rel)
    except HTTPException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    except OSError as exc:
        shutil.rmtree(staging, ignore_errors=True)
        raise HTTPException(500, f"落盘失败：{exc}") from exc
    if not saved:
        shutil.rmtree(staging, ignore_errors=True)
        raise HTTPException(400, "这批上传里没有可用的文件")
    if _intake_transaction_path().exists():
        # 上面流式接收上传时，旧 inbox 可能刚刚进入确认。完整的新上传留在 staging。
        raise HTTPException(409, "⓪ 正在恢复上一笔确认，请先完成确认再换题")
    old = _inbox_path()
    if old.exists():
        shutil.rmtree(old, ignore_errors=True)
    try:
        staging.rename(old)
    except OSError as exc:
        raise HTTPException(500, f"切换 _inbox 失败：{exc}") from exc
    log(f"📥 上传文件夹：收了 {len(saved)} 件到 {INBOX_REL}/"
        + (f"（跳过 {len(skipped)} 件系统垃圾：{'、'.join(skipped[:3])}…）" if skipped else "")
        + " ⇒ 自动开始读题（读完会停下等你确认）")
    # 自动起链读题。只跑 ⓪：`_intake_unconfirmed()` 会在它跑完后把链停在黄灯上。
    # 起链前**再查一次**运行态：入口那次 409 检查与这里
    #   隔着一整段流式落盘（大文件夹要几十秒），中间完全可能已经有链起来了（用户点了「开始全链」、
    #   或上一批上传的自动起链还在跑）⇒ 无条件起链会变成**两条链同时写产物与回执**，
    #   而那正是 `_start_chain` 自己警告过的场景。这里收下文件但不起链，并说清怎么继续。
    if state["running"]:
        log("⚠️ 上传已收好，但**有链正在跑** ⇒ 不起新链。停掉之后从 ⓪ 重跑即可读题。")
        return {"ok": True, "saved": saved, "skipped": skipped, "reading": False,
                "note": "文件已收好；但有链正在跑，没有自动开始读题 —— 停掉之后从 ⓪ 重跑即可。"}
    state["retry_cap"] = {}
    state["seed_hints"] = {}
    state["attempts"] = {}
    state["force_retry"] = None
    _set_start_index(0)
    _start_chain()
    return {"ok": True, "saved": saved, "skipped": skipped, "reading": True}


@app.get("/api/intake")
async def intake_texts():
    """读题确认页要的**长文本**：AI 读到的那份题面。

    为什么单开一个端点、而不是塞进 `/api/state`：那个 payload 每 4 秒轮询一次，
      把几万字的题面塞进去会把面板拖慢（`_intake_panel_fields` 里刻意只给路径，就是为了这条）。
    端点只返回 AI 读到的那份题面；确认页用内嵌原 PDF 与渲染后的 AI 题面对照。
    """
    fields = _intake_panel_fields()
    prop = _intake_proposal()
    pr = prop.get("problem") if isinstance(prop.get("problem"), dict) else {}
    return {"ok": True, "ai": str((pr or {}).get("text") or ""),
            "report_path": fields.get("report_path", "")}


def _upload_size_error(exc):
    """把 `upload_guard.UploadRejected` 的文案搬成 HTTP 400（老三条与 folder 同一口径）。"""
    return HTTPException(400, str(exc))


def _check_declared_sizes(fs):
    """在**读文件之前**用 `UploadFile.size` 先拒一次。

    为什么不能只靠流式检查：流式要先把最多 64 MiB 读进内存/写到盘上才发现超限，
      而 `size` 是 multipart 头里现成的 —— 能早拒就早拒（problem 的 PDF 尤其：
      它接下来还要整份交给 PyMuPDF）。size 缺失（分块传输）时留给流式那道。
    整批判据与 `upload_guard.plan_inbox` 用同一组常量，不另写一套数字。
    """
    total_declared = 0
    for f in fs:
        size = getattr(f, "size", None)
        if not isinstance(size, int):
            continue
        if size > upload_guard.MAX_FILE_BYTES:
            raise _upload_size_error(upload_guard.UploadRejected(
                f"单个文件超过 {upload_guard.MAX_FILE_BYTES // (1024 * 1024)} MiB："
                f"{f.filename}（{size / (1024 * 1024):.1f} MiB）",
                "大文件先裁剪或压缩；确实需要就这么传的话告诉我，我调上限"))
        total_declared += size
    if total_declared > upload_guard.MAX_TOTAL_BYTES:
        raise _upload_size_error(upload_guard.UploadRejected(
            f"整批超过 {upload_guard.MAX_TOTAL_BYTES // (1024 * 1024)} MiB（"
            f"{total_declared / (1024 * 1024):.1f} MiB）",
            "只传这道题需要的材料；或告诉我实际包多大，我调上限"))


async def _stream_upload_to(f, dst, budget, *, strip_probe=False, reject_empty=False):
    """流式落盘并卡体量上限，返回 `(写入字节数, 是否读到过非空白内容)`。

    与 `_save_inbox` 的落盘循环同一手法：`await f.read()` 会把整份文件读进内存，
      而这里的上限正是防"误选了一个几 GB 的文件夹"。
    `budget` 是整批**还剩**的字节数（`MAX_TOTAL_BYTES - 已写入`）—— 超了就在写盘途中拒，
      不必等整批收完。`strip_probe` 给题面用：`bytes.strip()` 与原来的空内容判据逐字一致；
      `reject_empty` 在收完时判空并抛 400（0 字节 PDF 也要走"题面是空的"，不是 fitz 的 500）。
    落盘走"同目录临时文件 + `replace`"：被拒/中途断掉时**绝不碰**目标位置上的旧文件
      （原来的 `read()` 是先读完整的再写，失败不会毁掉上一份题面/附件；流式必须自己保证
      这一点）。失败只删临时文件 —— 否则一个被拒的 64 MiB 上传会留在请求目录里冒充"已收好"。
    """
    n, meaningful = 0, False
    tmp = Path(dst).with_name(Path(dst).name + ".uploading." + uuid.uuid4().hex)
    try:
        with open(tmp, "wb") as out:
            while True:
                chunk = await f.read(1 << 20)
                if not chunk:
                    break
                n += len(chunk)
                if n > upload_guard.MAX_FILE_BYTES:
                    raise _upload_size_error(upload_guard.UploadRejected(
                        f"单个文件超过 {upload_guard.MAX_FILE_BYTES // (1024 * 1024)} MiB："
                        f"{f.filename}",
                        "大文件先裁剪或压缩；确实需要就这么传的话告诉我，我调上限"))
                if n > budget:
                    raise _upload_size_error(upload_guard.UploadRejected(
                        f"整批超过 {upload_guard.MAX_TOTAL_BYTES // (1024 * 1024)} MiB",
                        "只传这道题需要的材料；或告诉我实际包多大，我调上限"))
                if strip_probe and chunk.strip():
                    meaningful = True
                out.write(chunk)
        if reject_empty and not meaningful:
            raise HTTPException(400, "上传的题面文件是空的（0 字节），已拒绝")
        tmp.replace(dst)
    except BaseException:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return n, meaningful


@app.post("/api/upload")
async def upload(kind: str = Form(...), files: list[UploadFile] = File(...),
                 paths: list[str] = Form(default=[])):
    """上传。kind 四种：

      · `folder`（**主入口**）：一键传整个文件夹 —— 保住目录结构收进
        `request/_inbox/`，然后**自动起链读题**，读完停下等人确认（见 `_intake_unconfirmed`）。
      · `problem` / `attachment` / `data`：老三条（CLI/回退/回归仍在用），行为不变。
    """
    if state["running"]:
        raise HTTPException(409, "运行中不能更换题目或数据，请先停止")
    if _intake_transaction_path().exists():
        raise HTTPException(409, "⓪ 正在恢复上一笔确认，请先完成确认再上传")
    if kind == "folder":
        return await _save_inbox(files, paths or [])
    # 老三条（problem/attachment/data）过去**没有任何体量/件数上限**：`await f.read()`
    #   把整份文件读进内存再写盘 —— 误选一个几 GB 的文件夹就能把进程撑爆，而且这类上传
    #   与 `folder` 一样会换掉 request/data 里的事实基准。这里与 `_save_inbox` 用同一组
    #   常量（`upload_guard.MAX_*`），别让两条入口各说各话。
    if len(files) > upload_guard.MAX_FILES:
        raise HTTPException(
            400, f"文件太多（{len(files)} 件，上限 {upload_guard.MAX_FILES}）：这个包可能选错了文件夹"
                 " —— 只传这道题需要的材料；数据文件多的话打包成 .zip 一起传（或告诉我要放宽上限）")
    saved = []
    try:
        if kind == "problem":
            target = ROOT / "request"; target.mkdir(exist_ok=True)
            if not files: raise HTTPException(400, "题面不能为空")
            f0 = files[0]
            # 先按 size 拒（不读内容）—— PDF 接下来还要整份交给 PyMuPDF，越早拒越好
            _check_declared_sizes(files[:1])
            name = (f0.filename or "problem").lower()
            if name.endswith((".pdf",)):
                pdf_path = target / "problem.pdf"
                tmp_pdf = target / f".problem.{uuid.uuid4().hex}.tmp.pdf"
                # 流式落盘到临时文件：校验通过后再原子替换 request/problem.pdf，
                #   避免坏文件/扫描件覆盖已有题面或残留脏 PDF。
                try:
                    await _stream_upload_to(
                        f0, tmp_pdf, upload_guard.MAX_TOTAL_BYTES - 0,
                        strip_probe=True, reject_empty=True)
                    import fitz
                    try:
                        doc = fitz.open(stream=tmp_pdf.read_bytes(), filetype="pdf")
                        try:
                            text = "\n".join(p.get_text() for p in doc)
                        finally:
                            doc.close()
                    except Exception:
                        raise HTTPException(400, "该 PDF 无法读取或已损坏，请重新导出可复制文字的 PDF，或改传 .txt/.md")
                    if len(text.strip()) < 15:
                        raise HTTPException(400, "该 PDF 无文字层（像是扫描件）。请上传可复制文字的 PDF，或把题面贴成 .txt")
                    os.replace(tmp_pdf, pdf_path)
                finally:
                    try:
                        tmp_pdf.unlink(missing_ok=True)
                    except OSError:
                        pass
                saved.append("request/problem.pdf")
                (target / "problem.md").write_text("# 上传的题目（自 problem.pdf 提取）\n\n" + text, encoding="utf-8")
                saved.append("request/problem.md（PDF 提取文本）")
            elif name.endswith((".md", ".txt")):
                # 空内容必须拒：`/api/problem-text`（纯文本路径）明确拒绝空文本，而这里
                #   照样写盘的话 —— 一个 0 字节的 p.txt 就能把 request/problem.md 清空，
                #   且 _source_digest 变化会连带把旧产物归档，链随后以空题面开跑。
                #   判据仍是 `bytes.strip()`（流式里逐块探），不是"文件大小 == 0"。
                md_path = target / "problem.md"
                await _stream_upload_to(
                    f0, md_path, upload_guard.MAX_TOTAL_BYTES - 0,
                    strip_probe=True, reject_empty=True)
                saved.append("request/problem.md")
            elif name.endswith((".doc", ".docx")):
                raise HTTPException(400, "暂不直接支持 .doc/.docx 题面；请在 Word 里另存为 PDF 或用复制粘贴存成 .txt 再传")
            else:
                raise HTTPException(400, f"题面只支持 .pdf/.md/.txt（收到 .{name.rsplit('.',1)[-1]}）")
        else:
            if kind == "attachment": target = ROOT / "request" / "attachments"
            elif kind == "data": target = ROOT / "data"
            else: raise HTTPException(400, "kind 必须是 problem/attachment/data")
            target.mkdir(parents=True, exist_ok=True)
            _check_declared_sizes(files)
            total = 0
            for f in files:
                name = Path(f.filename or "file").name
                n, _ = await _stream_upload_to(
                    f, target / name, upload_guard.MAX_TOTAL_BYTES - total)
                total += n
                saved.append(str((target / name).relative_to(ROOT)).replace("\\", "/"))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))
    log(f"上传完成: {saved}")
    return {"ok": True, "saved": saved}

@app.post("/api/problem-text")
async def set_problem_text(text: str = Form(...)):
    """手动覆盖题面（PDF 抽取不准时用）。"""
    if state["running"]:
        raise HTTPException(409, "运行中不能更换题面，请先停止")
    t = text.strip()
    if not t: raise HTTPException(400, "题面不能为空")
    (ROOT / "request").mkdir(exist_ok=True)
    (ROOT / "request" / "problem.md").write_text(t, encoding="utf-8")
    log("已手动覆盖 request/problem.md")
    return {"ok": True, "path": "request/problem.md"}

@app.get("/api/workspace")
async def workspace():
    """列出 request/ 与 data/ 下现有文件，方便确认题目已放好。"""
    out = {"request": [], "data": []}
    for sub in ("request", "data"):
        d = ROOT / sub
        if d.exists():
            for p in sorted(d.rglob("*")):
                if p.is_file():
                    out[sub].append(str(p.relative_to(ROOT)).replace("\\", "/"))
    return out

@app.get("/api/pdf")
async def pdfs():
    paper = ROOT / "paper"; out = []
    if paper.exists():
        for p in sorted(paper.rglob("*.pdf")):
            out.append({"name": str(p.relative_to(ROOT)).replace("\\", "/"), "size": p.stat().st_size,
                        "mtime": datetime.fromtimestamp(p.stat().st_mtime).isoformat()})
    return {"pdfs": out}

#: 「测试连接」的墙钟上限。够慢网络握一次手 + 回一句短话；再久就不是"慢"了，是通不了。
TEST_CONNECT_TIMEOUT = 120


def _zcode_model_config_note(status):
    source = "ZCode 模型档案" if status.get("source") == "model_profile" else "本机 ZCode provider"
    return (f"配置来源：{source}；模型={status.get('model') or '（未设）'}；"
            f"端点={status.get('base_url') or '（未设）'}；"
            f"密钥变量={status.get('api_key_env') or '（本机登录态）'}；"
            f"密钥已设置={bool(status.get('api_key_present'))}")


def _zcode_test_profile(req):
    profile = dict(kernel_mod.zcode.load_model_profile(ROOT) or {})
    provider = dict(profile.get("provider") or {})
    fields_set = _request_fields_set(req) if req is not None else set()
    source = Path(str(profile.get("_source") or "")).name
    if source == "model_profile.json.example":
        personal = kernel_mod.zcode._provider_configuration(
            kernel_mod.zcode._personal_provider_config_path())
        if personal.get("has_api_key") and personal.get("model_id") and personal.get("base_url"):
            profile["modelId"] = personal["model_id"]
            profile["contextWindow"] = personal.get("context_window")
            profile["reasoningLevel"] = personal.get("reasoning_level") or ""
            provider.update({
                "providerId": personal.get("provider_id") or "",
                "providerName": personal.get("provider_name") or "",
                "apiType": personal.get("api_type") or "",
                "baseUrl": personal.get("base_url") or "",
            })
    if req and "model" in fields_set:
        model = (req.model or "").strip()
        if not model:
            raise HTTPException(400, "ZCode 连接测试需要填写模型名")
        profile["modelId"] = re.sub(r"\[[^\]]*\]\s*$", "", model).strip()
        if not profile["modelId"]:
            raise HTTPException(400, "ZCode 模型名不能为空")
    elif req and req.model is not None and req.model.strip():
        profile["modelId"] = re.sub(r"\[[^\]]*\]\s*$", "", req.model.strip()).strip()
    if req and req.provider_id is not None and req.provider_id.strip():
        provider["providerId"] = req.provider_id.strip()
    if req and req.provider_name is not None and req.provider_name.strip():
        provider["providerName"] = req.provider_name.strip()
    if req and req.api_type is not None and req.api_type.strip():
        api_type = req.api_type.strip()
        if api_type not in kernel_mod.zcode.VALID_API_TYPES:
            raise HTTPException(
                400,
                f"provider.apiType 无效：{api_type}（可选：{', '.join(kernel_mod.zcode.VALID_API_TYPES)}）",
            )
        provider["apiType"] = api_type
    if req and "provider_base_url" in fields_set:
        base_url = kernel_mod.zcode._normalize_base_url(req.provider_base_url)
        if not base_url:
            raise HTTPException(400, "ZCode 连接测试需要填写 provider.baseUrl")
        try:
            parsed = urlparse(base_url)
        except ValueError as exc:
            raise HTTPException(400, f"provider.baseUrl 无效：{exc}") from exc
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise HTTPException(400, "provider.baseUrl 必须是带 http:// 或 https:// 的 URL")
        if kernel_mod.zcode._is_example_value(base_url):
            raise HTTPException(400, "provider.baseUrl 不能使用示例占位值")
        provider["baseUrl"] = base_url
    elif req and req.provider_base_url is not None and req.provider_base_url.strip():
        provider["baseUrl"] = kernel_mod.zcode._normalize_base_url(req.provider_base_url)
    if req and "context_window" in fields_set:
        if req.context_window is None:
            profile["contextWindow"] = None
        elif req.context_window > 0:
            profile["contextWindow"] = int(req.context_window)
    if req and req.reasoning_level is not None:
        profile["reasoningLevel"] = req.reasoning_level.strip()
    profile["provider"] = provider
    profile["isolate"] = True
    if req and ({"model", "provider_base_url"} & fields_set):
        profile["_explicit_provider_override"] = True
    base_url = str(provider.get("baseUrl") or "").strip()
    if not kernel_mod.zcode._profile_has_usable_provider(profile):
        raise HTTPException(400, "ZCode 连接测试需要可用的模型名和 provider.baseUrl")
    try:
        parsed = urlparse(base_url)
    except ValueError as exc:
        raise HTTPException(400, f"provider.baseUrl 无效：{exc}") from exc
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(400, "provider.baseUrl 必须是带 http:// 或 https:// 的 URL")
    return profile


def _zcode_secrets(kernel, spec, env, profile, api_key_override):
    provider = profile.get("provider") if isinstance(profile.get("provider"), dict) else {}
    env_key = str(provider.get("apiKeyEnv") or "").strip()
    secrets = [api_key_override, env.get(env_key, "") if env_key else ""]
    config_path = env.get("ZCODE_PERSONAL_PROVIDER_CONFIG_FILE")
    if not config_path:
        config_path = kernel._home_dir(spec) / ".zcode" / "v2" / "provider_config.json"
    try:
        data = json.loads(Path(config_path).read_text(encoding="utf-8"))
        rules = (((data.get("config") or {}).get("providerConfigRules") or {}).get("providerRules") or [])
        secrets.extend(str(((rule.get("config") or {}).get("access") or {}).get("apiKey") or "")
                       for rule in rules if isinstance(rule, dict))
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    return [value for value in secrets if value]


def _scrub_secrets(value, secrets):
    text = str(value or "")
    for secret in sorted(set(secrets), key=len, reverse=True):
        text = text.replace(secret, _mask_key(secret))
    return text


def _run_zcode_process(cmd, *, cwd, env, timeout):
    proc = subprocess.Popen(
        cmd, cwd=str(cwd), env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout, stderr, timed_out = collect_process_output(proc, timeout=timeout)
    completed = subprocess.CompletedProcess(
        cmd, proc.returncode if proc.returncode is not None else -1,
        stdout.decode("utf-8", "replace"), stderr.decode("utf-8", "replace"))
    return completed, timed_out


def _run_zcode_prompt(prompt, *, timeout, sid_prefix, readonly=False,
                      profile_override=None, api_key_override="",
                      require_provider_config=False):
    kernel = kernel_mod.ZCodeKernel()
    if kernel.find_executable() is None:
        return {"ok": False, "detail": "未找到 ZCode CLI，请检查 WEBDRIVER_ZCODE 与 Node 配置"}

    sid = f"{sid_prefix}-{uuid.uuid4().hex[:10]}"
    work = ROOT / "_tmp" / "kernel-probe" / sid
    work.mkdir(parents=True, exist_ok=True)
    profile = profile_override or kernel_mod.zcode.load_model_profile(ROOT) or {}
    spec = kernel_mod.base.CallSpec(
        prompt=prompt, sid=sid, cwd=work, root=ROOT,
        model=str(profile.get("modelId") or MODEL), effort=STAGE_EFFORT,
        agents_file=ROOT / "config" / "agents.json", mode="edit" if readonly else ZCODE_MODE,
        stream_detail=True, disable_skills=True,
        model_profile_override=profile,
        disallowed_tools=(" ".join(sorted(set(
            (os.environ.get("FMA_ZCODE_DISALLOWED") or kernel_mod.zcode.DISALLOWED_DEFAULT).split())
            | ({"Write", "Edit", "MultiEdit", "Bash", "PowerShell"} if readonly else set())))
            if readonly else None),
    )
    home_parent = kernel._home_dir(spec).parent
    started = time.time()
    endpoint = ""
    secrets = [api_key_override] if api_key_override else []
    env = os.environ.copy()
    try:
        kernel.prepare(spec, api_key_override=api_key_override)
        if require_provider_config:
            prepared_path = kernel._home_dir(spec) / ".zcode" / "v2" / "provider_config.json"
            prepared = kernel_mod.zcode._provider_configuration(prepared_path)
            expected_provider = profile.get("provider") if isinstance(profile.get("provider"), dict) else {}
            expected_base_url = kernel_mod.zcode._normalize_base_url(expected_provider.get("baseUrl") or "")
            prepared_base_url = kernel_mod.zcode._normalize_base_url(prepared.get("base_url") or "")
            expected_api_type = str(expected_provider.get("apiType") or "").strip()
            if (not prepared.get("has_api_key")
                    or prepared.get("model_id") != str(profile.get("modelId") or "").strip()
                    or prepared_base_url != expected_base_url
                    or (expected_api_type and prepared.get("api_type") != expected_api_type)
                    or (expected_provider.get("providerId")
                        and prepared.get("provider_id") != str(expected_provider.get("providerId")))):
                raise RuntimeError("隔离配置未包含本次测试指定的模型、端点和凭据")
        env.update(kernel.env_overrides(spec) or {})
        endpoint = kernel.api_base_url(spec)
        secrets = _zcode_secrets(kernel, spec, env, profile, api_key_override)
        _apply_proxy_policy(env, base_url=endpoint)
        cmd = kernel.build_argv(spec)
        proc, timed_out = _run_zcode_process(cmd, cwd=work, env=env, timeout=timeout)
        if timed_out:
            return {"ok": False, "detail": f"{timeout} 秒内没有回应 —— 多半是端点或代理不通",
                    "ms": int((time.time() - started) * 1000),
                    "proxy": _proxy_note(base_url=endpoint, source="ZCode provider.baseUrl")}
    except subprocess.TimeoutExpired:
        return {"ok": False, "detail": f"{timeout} 秒内没有回应 —— 多半是端点或代理不通",
                "ms": int((time.time() - started) * 1000),
                "proxy": _proxy_note(base_url=endpoint, source="ZCode provider.baseUrl")}
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        secrets = list(dict.fromkeys(
            secrets + _zcode_secrets(kernel, spec, env, profile, api_key_override)))
        detail = _scrub_secrets(f"{type(exc).__name__}: {str(exc)[:220]}", secrets)
        return {"ok": False, "detail": detail,
                "proxy": _proxy_note(base_url=endpoint, source="ZCode provider.baseUrl")}
    finally:
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(home_parent, ignore_errors=True)

    failure = ""
    response = ""
    result_seen = False
    for line in (proc.stdout or "").splitlines():
        try:
            obj = json.loads(line)
        except (TypeError, ValueError):
            continue
        note = kernel.parse_line(obj)
        if note is None:
            continue
        if note.kind == kernel_mod.base.KIND_TURN_FAILED:
            failure = str(note.data.get("failure_message") or "turn.failed")
        elif note.kind == kernel_mod.base.KIND_RESULT:
            result_seen = True
            response = note.tail or response
        elif note.tail:
            response = (response + note.tail)[-1000:]
    ok = proc.returncode == 0 and result_seen and not failure
    if failure:
        detail = failure
    elif not result_seen:
        detail = f"ZCode 没返回最终 result 事件（退出码 {proc.returncode}）"
        stderr = _scrub_secrets((proc.stderr or "").strip(), secrets)
        if stderr:
            detail += "；CLI stderr：" + stderr[-400:]
    else:
        detail = (proc.stderr or "").strip()
        if proc.returncode != 0:
            detail = f"ZCode 退出码 {proc.returncode}" + ("；" + detail if detail else "")
    return {"ok": ok, "returncode": proc.returncode,
            "ms": int((time.time() - started) * 1000),
            "reply": _scrub_secrets(response[:400], secrets),
            "detail": _scrub_secrets(detail[:600], secrets),
            "proxy": _proxy_note(base_url=endpoint, source="ZCode provider.baseUrl")}


async def _test_zcode_config(req=None):
    profile = _zcode_test_profile(req)
    api_key = (req.api_key or "").strip() if req else ""
    return await asyncio.to_thread(
        _run_zcode_prompt, "只回两个字：可以", timeout=TEST_CONNECT_TIMEOUT,
        sid_prefix="probe", readonly=True, profile_override=profile,
        api_key_override=api_key, require_provider_config=True)


@app.get("/api/model_config")
async def get_model_config():
    """开屏配置页问一次：配好了没、现在生效的是什么。

    为什么不塞进 `/api/state`：那个 payload 每 4 秒轮询一次，而"配没配好"是**启动期**的
      一次性状态（同 `/api/hil`、`/api/intake` 那两条"位置会变/长文本别进轮询"的纪律）。
    """
    return {"ok": True, **_model_config_status()}


class ModelProfileReq(BaseModel):
    model: str | None = None
    context_window: int | None = None
    reasoning_level: str | None = None
    isolate: bool | None = None
    provider_id: str | None = None
    provider_name: str | None = None
    api_type: str | None = None
    provider_base_url: str | None = None
    api_key: str | None = None


def _request_fields_set(req):
    fields = getattr(req, "model_fields_set", None)
    if fields is None:
        fields = getattr(req, "__fields_set__", set())
    return fields


def _restore_file_bytes(path: Path, original: bytes | None):
    if original is None:
        path.unlink(missing_ok=True)
        return
    temp = path.with_name(path.name + ".restore." + uuid.uuid4().hex)
    try:
        temp.write_bytes(original)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def _model_profile_path():
    """模型档案的落点：`config/model_profile.json`（有 `.example` 兜底）。

    为什么单独一份文件、而不是塞进 `.env`：`.env` 只有字符串三键，而这里要表达
    「上下文窗口 = 1000000 / 500000」「推理档位」这种**结构化**选择，且 ZCode 内核要把它
    物化成自己的 `provider_config.json`（见 `lib/web/kernel/zcode.py:prepare`）。
    它同样**不进任何阶段的指纹**（和 `.env` 一样属于驱动侧旋钮，见 `_env_identity` 那段纪律）。
    """
    live = ROOT / "config" / "model_profile.json"
    if live.is_file():
        return live
    return ROOT / "config" / "model_profile.json.example"


def _load_model_profile():
    p = _model_profile_path()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


@app.get("/api/kernel")
async def get_kernel():
    """Report the ZCode launcher and non-secret model profile state."""
    kern = kernel_mod.get_kernel()
    launcher = []
    try:
        launcher = [str(x) for x in (kern._resolve_launcher() or [])]   # noqa: SLF001
    except Exception:
        launcher = []
    prof = kernel_mod.zcode.load_model_profile(ROOT) or {}
    provider = prof.get("provider") or {}
    return {
        "ok": True,
        "kernel": "zcode",
        "display": kern.display,
        "launcher": launcher,
        "waits_for_background": bool(getattr(kern, "waits_for_background", False)),
        "available": kernel_mod.available(),
        "model_profile": {
            "source": prof.get("_source", ""),
            "model": prof.get("modelId", ""),
            "context_window": prof.get("contextWindow"),
            "reasoning_level": prof.get("reasoningLevel", ""),
            "reasoning_by_stage": prof.get("reasoningByStage") or {},
            "provider_id": provider.get("providerId", ""),
            "api_type": provider.get("apiType", ""),
            "api_key_env": provider.get("apiKeyEnv", ""),
            "isolate": bool(prof.get("isolate", True)),
        },
    }


@app.get("/api/model_profile")
async def get_model_profile():
    """开屏配置页问一次：当前模型档案（上下文窗口 / 推理档 / 是否隔离）。"""
    data = _load_model_profile()
    configuration = kernel_mod.ZCodeKernel.configuration_status(ROOT)
    profile = kernel_mod.zcode.load_model_profile(ROOT)
    profile_provider = data.get("provider") if isinstance(data.get("provider"), dict) else {}
    using_user_provider = configuration.get("source") == "user_provider"
    return {
        "ok": True,
        "model": (configuration.get("model") if using_user_provider else data.get("modelId")) or "",
        "context_window": (configuration.get("context_window") if using_user_provider
                            else data.get("contextWindow")),
        "reasoning_level": (configuration.get("reasoning_level") if using_user_provider
                            else data.get("reasoningLevel")) or "",
        "isolate": bool(data.get("isolate", True)),
        "provider_base_url": (configuration.get("base_url") if using_user_provider
                               else profile_provider.get("baseUrl")) or configuration.get("base_url") or "",
        "provider_id": (configuration.get("provider_id") if using_user_provider
                        else profile_provider.get("providerId")) or "",
        "provider_name": (configuration.get("provider_name") if using_user_provider
                          else profile_provider.get("providerName")) or "",
        "api_type": (configuration.get("api_type") if using_user_provider
                     else profile_provider.get("apiType")) or "",
        "api_key_env": profile_provider.get("apiKeyEnv") or configuration.get("api_key_env") or "ZCODE_API_KEY",
        "api_key_present": configuration.get("api_key_present", False),
        "credential_source": configuration.get("credential_source"),
        "has_user_provider": configuration.get("has_user_provider", False),
        "kernel": "zcode",
        "source": str(profile.get("_source") or "").replace("\\", "/"),
    }


@app.post("/api/model_profile")
async def set_model_profile(req: ModelProfileReq):
    """写模型档案。**只改传进来的字段**（留空 = 不改），与 `/api/model_config` 同一语义。

    上下文窗口的取值约束：必须是正整数；给 0 或负数一律 400 —— 静默夹取会让
    「我明明选了 500K，怎么还在压缩」这种问题查不到根因。
    """
    global _ACTIVE_API_BASE_URL, _ACTIVE_API_SOURCE
    live = ROOT / "config" / "model_profile.json"
    data = _load_model_profile()
    if req.model is not None and req.model.strip():
        data["modelId"] = req.model.strip()
    fields_set = _request_fields_set(req)
    if "context_window" in fields_set and req.context_window is None:
        data["contextWindow"] = None
    elif req.context_window is not None:
        if req.context_window <= 0:
            raise HTTPException(400, "context_window 必须是正整数（1000000 / 500000 …）")
        data["contextWindow"] = int(req.context_window)
    if req.reasoning_level is not None:
        data["reasoningLevel"] = req.reasoning_level.strip()
    if req.isolate is not None:
        data["isolate"] = bool(req.isolate)
    provider = data.setdefault("provider", {})
    if not isinstance(provider, dict):
        provider = {}
        data["provider"] = provider
    for field, key in ((req.provider_id, "providerId"),
                       (req.provider_name, "providerName")):
        if field is not None and field.strip():
            provider[key] = field.strip()
    if req.api_type is not None and req.api_type.strip():
        api_type = req.api_type.strip()
        if api_type not in kernel_mod.zcode.VALID_API_TYPES:
            raise HTTPException(
                400,
                f"provider.apiType 无效：{api_type}（可选：{', '.join(kernel_mod.zcode.VALID_API_TYPES)}）",
            )
        provider["apiType"] = api_type
    if req.provider_base_url is not None:
        base_url = kernel_mod.zcode._normalize_base_url(req.provider_base_url)
        if base_url:
            try:
                parsed = urlparse(base_url)
            except ValueError as exc:
                raise HTTPException(400, f"provider.baseUrl 无效：{exc}") from exc
            if parsed.scheme not in ("http", "https") or not parsed.hostname:
                raise HTTPException(400, "provider.baseUrl 必须是带 http:// 或 https:// 的 URL")
            provider["baseUrl"] = base_url
    api_key = (req.api_key or "").strip()
    key_name = ""
    if api_key:
        key_name = str(provider.get("apiKeyEnv") or "ZCODE_API_KEY").strip()
        if key_name != "ZCODE_API_KEY":
            raise HTTPException(400, "面板只保存 ZCODE_API_KEY；其他 apiKeyEnv 请在 .env 中配置")
        provider["apiKeyEnv"] = key_name
    dotenv_values = {key_name: api_key} if api_key else {}
    try:
        _validate_dotenv_values(dotenv_values)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

    payload = json.dumps(data, ensure_ascii=False, indent=2)
    temp_profile = live.with_name(live.name + "." + uuid.uuid4().hex + ".tmp")
    dotenv_before = None
    dotenv_written = False
    try:
        live.parent.mkdir(parents=True, exist_ok=True)
        temp_profile.write_text(payload, encoding="utf-8")
        if api_key:
            dotenv_before = DOTENV.read_bytes() if DOTENV.is_file() else None
            _write_dotenv_keys(dotenv_values)
            dotenv_written = True
        os.replace(temp_profile, live)
    except ValueError as exc:
        temp_profile.unlink(missing_ok=True)
        raise HTTPException(400, str(exc)) from exc
    except OSError as exc:
        temp_profile.unlink(missing_ok=True)
        if dotenv_written:
            try:
                _restore_file_bytes(DOTENV, dotenv_before)
            except OSError as rollback_exc:
                raise HTTPException(500, f"模型档案写入失败：{exc}；.env 回滚失败：{rollback_exc}") from exc
        raise HTTPException(500, f"model_profile.json 写入失败：{exc}") from exc
    if api_key:
        os.environ[key_name] = api_key
    _ACTIVE_API_BASE_URL, _ACTIVE_API_SOURCE = _selected_api_endpoint()
    _apply_proxy_policy(base_url=_ACTIVE_API_BASE_URL)
    log("🧩 ZCode 模型档案已更新：contextWindow=%s reasoningLevel=%s" % (
        data.get("contextWindow"), data.get("reasoningLevel") or "-"))
    return {"ok": True, "model": data.get("modelId") or "",
            "context_window": data.get("contextWindow"),
            "reasoning_level": data.get("reasoningLevel") or "",
            "provider_base_url": (data.get("provider") or {}).get("baseUrl") or "",
            "api_type": (data.get("provider") or {}).get("apiType") or "",
            "api_key_env": (data.get("provider") or {}).get("apiKeyEnv") or "ZCODE_API_KEY",
            "api_key_present": bool((os.environ.get((data.get("provider") or {}).get("apiKeyEnv") or "ZCODE_API_KEY") or "").strip()),
            "isolate": bool(data.get("isolate", True)),
            "kernel": "zcode",
            "source": "config/model_profile.json"}


@app.post("/api/model_config/test")
async def test_model_config(req: ModelProfileReq | None = None):
    """Test the current ZCode form values in an isolated, temporary configuration."""
    return await _test_zcode_config(req)


@app.get("/api/browse")
async def browse(path: str = ""):
    """列**子目录名**（产物路径选择器用）。只给目录名，不给文件、不给大小/内容。

    为什么必须有它：
      浏览器出于安全**不会**把本地文件夹的绝对路径交给网页（`webkitdirectory` 只给相对路径），
      所以"点着选一个目录"这件事只能由服务端来列。
    为什么**不**套 `/api/read` 那条 `is_relative_to(ROOT)`：产物目录**允许落在仓外**
      （`lib/delivery/core.py:resolve_output_dir`，`regression/test_delivery.py` 钉着），
      而"选一个仓外目录"必须先能浏览到仓外 —— 套 ROOT 包含性会让这条路走不通。
    因此这是一条**比 `/api/read` 宽**的读端点：它能在本机任意目录里**枚举子目录名**。
      可接受的边界是：① 服务只绑 `127.0.0.1`；② 有 Origin 中间件挡跨站驱动（`:456` 起，注释里
      记着攻击形态）；③ 它**只回目录名**，不回文件、不回内容、不回大小/mtime；④ 不跟随
      符号链接/联结点（照 `lib/delivery/safe_walk.is_reparse_point`），免得顺着软链跑出预期范围。
      要收紧的话，收在这里：把下面的 `roots` 换成白名单。
    """
    raw = str(path or "").strip()
    # **UNC 一律拒**：这条端点走 GET，而 Origin 中间件只查
    #   非 GET 方法（见 `no_store` 的注释：simple request 才需要挡）。于是恶意页面可以用
    #   `GET /api/browse?path=\\攻击者主机\share` 让**本机**去连那台机器的 SMB（NTLM 凭据转发面）。
    # 判据必须**归一化分隔符之后再判**，而且要判**解析之后**的路径：Windows 把 `/` 与 `\`
    #   当同一个字符，只看 `\\` / `//` 开头会被这些写法绕开（三条都
    #   一路走到了 `is_dir()`）：
    #       `\/evil-host\share`   `/\evil-host/share`   `./\\evil-host/share`
    #   归一化 + `resolve()` 之后再查，这几条、三反斜杠、`\\?\` 扩展前缀就都盖住了。
    _is_unc = _is_unc_path            # 判据共用模块级那一份（`_store_output_dir` 也认它）
    if not raw:
        base = ROOT
    elif _is_unc(raw):
        raise HTTPException(400, "不支持网络路径（UNC）—— 产物目录请选本机磁盘上的目录")
    else:
        base = Path(raw) if Path(raw).is_absolute() else ROOT / raw
    try:
        base = base.resolve()
    except OSError as exc:                                   # 坏路径（含非法字符）
        raise HTTPException(400, f"路径读不了：{exc}") from exc
    if _is_unc(base):                                        # 解析之后又变成 UNC 的那种
        raise HTTPException(400, "不支持网络路径（UNC）—— 产物目录请选本机磁盘上的目录")
    if not base.is_dir():
        raise HTTPException(404, f"不是一个目录：{base}")
    # 丢线程 + `os.scandir`：
    #   ① 这是同步 IO，直接放在 async 端点里会把整个事件循环（SSE、4 秒轮询）**冻住**；
    #   ② `sorted(iterdir())` 会先把**整层**目录物化再排序，500 的上限在排序**之后**才生效
    #      ⇒ 一个几十万项的目录（或慢速网络盘）照样能把内存与时间吃满。`scandir` 边走边收、
    #      够了就停，且 `entry.is_dir()` 直接来自目录扫描（不再每项一次 stat）。
    def _list():
        # `entry.is_symlink()` 免费但从目录扫描里来，只认符号链接；Windows 的**目录联结点**
        # 同样是重解析点，得走 `is_reparse_point`（一次 stat）—— 好在循环本身就卡在 500 项。
        from lib.delivery.safe_walk import is_reparse_point
        names, more = [], False
        with os.scandir(base) as it:
            for entry in it:
                try:
                    if entry.is_dir() and not entry.is_symlink() \
                            and not is_reparse_point(Path(entry.path)):
                        # 早停判据放在"这一项**确实会被收进 names**"之后（
                        #   在循环头上判 `len(names) >= 500` 的话，而一个目录里
                        #   完全可能有一堆**文件**夹在目录之间 ⇒ 收满 500 个目录之后，只要后面
                        #   还有任意一个条目（哪怕又是文件），就会把 truncated 报成真 ⇒
                        #   面板提示"目录太多只列了前 500 个"，其实**已经列全了**。
                        if len(names) >= 500:
                            more = True
                            break
                        names.append(entry.name)
                except OSError:
                    continue
        return sorted(names, key=str.lower), more
    try:
        dirs, truncated = await asyncio.to_thread(_list)
    except OSError as exc:
        raise HTTPException(403, f"列不了这个目录：{exc}") from exc
    parent = "" if base.parent == base else str(base.parent)   # 到了盘根就没有上级
    return {"ok": True, "path": str(base), "parent": parent, "dirs": dirs,
            "truncated": truncated,
            "is_repo": base == ROOT.resolve(),
            "is_output": base == _delivery_dir().resolve()}


_PICK_DIR_LOCK = threading.Lock()


class PickDirReq(BaseModel):
    initial_dir: str | None = None


def _run_native_dir_dialog(initial_dir: str) -> tuple[bool, str, str]:
    """在独立子进程里弹原生系统文件夹选择框（避免 Tk 主线程亲和性冲突）。"""
    script = (
        "import sys, tkinter as tk, tkinter.filedialog as fd\n"
        "try:\n"
        "    import ctypes\n"
        "    ctypes.windll.shcore.SetProcessDpiAwareness(1)\n"
        "except Exception:\n"
        "    pass\n"
        "sys.stdout.reconfigure(encoding='utf-8')\n"
        "init_dir = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else None\n"
        "r = tk.Tk()\n"
        "r.withdraw()\n"
        "r.attributes('-topmost', True)\n"
        "r.update()\n"
        "p = fd.askdirectory(parent=r, title='选择产物目录', initialdir=init_dir, mustexist=False)\n"
        "r.destroy()\n"
        "print(p or '')\n"
    )
    kwargs = {
        "capture_output": True,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "timeout": 300,
    }
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    if flags:
        kwargs["creationflags"] = flags
    try:
        proc = subprocess.run([sys.executable, "-c", script, initial_dir], **kwargs)
    except Exception as exc:
        return False, "", str(exc)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
        return False, "", detail
    return True, (proc.stdout or "").strip(), ""


@app.post("/api/pick_dir")
async def pick_dir(req: PickDirReq):
    """唤起本机原生系统文件夹选择弹窗；不可用时告知前端降级回 `/api/browse`。"""
    raw = str(req.initial_dir or "").strip()
    if raw and _is_unc_path(raw):
        raise HTTPException(400, "不支持网络路径（UNC）—— 产物目录请选本机磁盘上的目录")
    init_base = None
    if raw:
        cand = Path(raw) if Path(raw).is_absolute() else ROOT / raw
        try:
            cand = cand.resolve()
            if _is_unc_path(cand):
                raise HTTPException(400, "不支持网络路径（UNC）—— 产物目录请选本机磁盘上的目录")
            if cand.is_dir():
                init_base = cand
        except HTTPException:
            raise
        except OSError:
            init_base = None
    if init_base is None:
        d = _delivery_dir()
        if d.is_dir() and not _is_unc_path(d):
            init_base = d
        else:
            init_base = ROOT

    if not _PICK_DIR_LOCK.acquire(blocking=False):
        raise HTTPException(409, "系统目录选择框已打开，请先在弹窗中完成选择或取消")
    try:
        ok, picked, detail = await asyncio.to_thread(_run_native_dir_dialog, str(init_base))
    finally:
        _PICK_DIR_LOCK.release()

    if not ok:
        return {"ok": False, "fallback": True, "detail": detail}
    if not picked:
        return {"ok": True, "cancelled": True, "path": ""}
    if _is_unc_path(picked):
        raise HTTPException(400, "不支持网络路径（UNC）—— 产物目录请选本机磁盘上的目录")
    try:
        resolved = Path(picked).resolve()
    except OSError as exc:
        raise HTTPException(400, f"路径读不了：{exc}") from exc
    if _is_unc_path(resolved):
        raise HTTPException(400, "不支持网络路径（UNC）—— 产物目录请选本机磁盘上的目录")
    return {"ok": True, "cancelled": False, "path": str(resolved)}


# `/api/read` 只放行"面板要展示的东西"。`is_relative_to(ROOT)` 只保证没出工作区，
#   而工作区里躺着 `.env`（密钥）、`.git/`、`runtime/`、`lib/`、`skills/` 这些与展示无关
#   的文件 —— 一条 `GET /api/read?path=.env` 就能把密钥读回浏览器。安全关键，按**白名单**。
READ_ALLOWED_DIRS = {"reports", "figures", "paper", "paper_appendix", "demo",
                     "request", "data", "results", "code", "产物"}
READ_ALLOWED_ROOT_FILES = {"运行说明.md"}
# Host 必须是本机。为什么需要：服务只绑 127.0.0.1，但浏览器的**同源策略看的是名字**
#   —— DNS rebinding 让 `evil.example` 解析到 127.0.0.1 后，页面里的 `fetch('/api/read…')`
#   带的是 `Host: evil.example`，服务端不查 Host 就会把它当本机请求受理。
#   `testserver` 是 FastAPI/Starlette TestClient 的默认 Host（回归测试用）。
READ_ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1", "testserver"}
READ_TEXT_MAX = 2 * 1024 * 1024          # 文本预览上限 2 MiB


def _read_host_ok(host):
    """Host 头是否指本机（允许带端口、允许 IPv6 方括号写法）。

    用 `urlparse` 而不是自己切冒号：`127.0.0.1:80@evil.com` 这类带 userinfo 的畸形
      Host 自己切会只看冒号前那段、误判成本机；`urlparse` 会把 userinfo 单独拎出来，
      这里见到就拒。IPv6 字面量按 RFC 要带方括号（`[::1]:8901`），裸 `::1` 也认。
    """
    h = str(host or "").strip().lower()
    if not h:
        return False
    if h == "::1":
        return True
    try:
        parsed = urlparse("//" + h)
        if parsed.username or parsed.password:
            return False
        parsed.port                          # 非法端口（非数字/越界）在这里抛 ValueError
    except ValueError:
        return False
    return (parsed.hostname or "").lower() in READ_ALLOWED_HOSTS


def _read_allowed(fp, root):
    """按**相对路径**判白名单（在 `resolve()` 之后调用，符号链接已展开）。"""
    parts = fp.relative_to(root).parts
    if not parts:
        return False
    if any(seg.startswith(".") for seg in parts):   # `.env`、`.git/config`、reports/.hidden
        return False
    if len(parts) == 1:
        return parts[0] in READ_ALLOWED_ROOT_FILES
    return parts[0] in READ_ALLOWED_DIRS


READ_CACHE_HEADERS = {"Cache-Control": "private, max-age=60"}


@app.get("/api/read")
async def read(path: str, request: Request):
    # 必须用**路径包含关系**，不能用字符串前缀：`str(fp).startswith(str(ROOT))` 会把
    #   名字以工作区名开头的**兄弟目录**放进来 —— ROOT=`…\w` 时
    #   `GET /api/read?path=../w-evil/secret.txt` 返回 200 并吐出目录外的文件内容。
    #   只查 `exists()` 也不够：`path=""` 时 `ROOT/"" == ROOT`，读到的是**目录**，
    #   抛 PermissionError → 未捕获的 500。改成要求「非空 + 在根内 + 是文件」。
    if not _read_host_ok(request.headers.get("host")):
        raise HTTPException(403, "Host 不是本机地址，已拒绝")
    if not path.strip():
        raise HTTPException(400, "path 不能为空")
    root = ROOT.resolve()
    fp = (ROOT / path).resolve()
    if not fp.is_relative_to(root): raise HTTPException(403, "越界")
    # 白名单必须在 `resolve()` **之后**判：`reports/../../.env` 这种写法解析前看着像
    #   reports 里的东西，解析后才是真正要读的文件。
    if not _read_allowed(fp, root): raise HTTPException(403, "这个位置不在可读白名单里")
    if not fp.is_file(): raise HTTPException(404, "不存在或不是文件")
    if fp.suffix.lower() in (".png",".jpg",".pdf"):
        # 图片/PDF 给短缓存：FileResponse 自带 ETag/Last-Modified，但前提是浏览器肯存
        #   —— 上面 `no_store` 中间件见到端点已写 Cache-Control 就会让路。
        return FileResponse(str(fp), headers=READ_CACHE_HEADERS)

    def _read_text_capped():
        # 双保险：先看字节数（不读内容），再在文本模式里多读一个字符兜住竞态。
        if fp.stat().st_size > READ_TEXT_MAX:
            raise HTTPException(
                413, f"文件超过 {READ_TEXT_MAX // (1024 * 1024)} MiB，面板不预览这么大的文本"
                     " —— 直接用编辑器打开它")
        with fp.open("r", encoding="utf-8", errors="replace") as fh:
            text = fh.read(READ_TEXT_MAX + 1)
        if len(text) > READ_TEXT_MAX:
            raise HTTPException(
                413, f"文件超过 {READ_TEXT_MAX // (1024 * 1024)} MiB，面板不预览这么大的文本")
        return text

    # 必须丢线程跑：同步 `read_text` 放在 async 端点里会把整个事件循环（含 SSE 与
    #   4 秒轮询）一起冻住 —— 与 `/api/browse` 的 `_list` 同一条纪律。
    txt = await asyncio.to_thread(_read_text_capped)
    return {"text": txt}

@app.get("/api/stream")
async def stream():
    q = asyncio.Queue(); _sub.append(q)
    async def gen():
        try:
            yield "data: " + json.dumps({"evt":"hello"}) + "\n\n"
            while True:
                msg = await q.get()
                yield "data: " + msg + "\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            if q in _sub: _sub.remove(q)
    return StreamingResponse(gen(), media_type="text/event-stream")

app.mount("/static", StaticFiles(directory=str(ROOT/"lib"/"web"/"static")), name="static")

@app.get("/", response_class=HTMLResponse)
async def index():
    # 必须 `no-store`：整个前端是**内联**在这一个文件里的，浏览器一旦
    #   缓存住旧页面，驱动换了新逻辑、面板却还在发老请求 —— 用户会看到"功能没生效"，
    #   而重启驱动**不会**让浏览器重新取页面（修好的「自动开始」按了没反应）。
    #   面板本身每次都要 `/api/state`，多这几百字节的 HTML 传输没有代价。
    return HTMLResponse((ROOT/"lib"/"web"/"static"/"index.html").read_text(encoding="utf-8"),
                        headers={"Cache-Control": "no-store, must-revalidate",
                                 "Pragma": "no-cache", "Expires": "0"})

def _restore_stale_instr():
    """启动时从**回执**反推「按旧要求交付」的那批阶段，填回 `state["stale_instr"]`。

    为什么必须反推：`state["stale_instr"]` 是**内存态**，而阶段的
      `done(stale-instr)` 是**持久态**（在回执里）。重启之后面板会写成「已完成交付」、
      那条蓝条也消失 —— 于是「这一阶段是按旧要求做的、要不要按新要求重来」这个**唯一
      的可见痕迹**没了，人再也想不起来该不该重判。
      判据与 `run_stage` 里那条完全一致：回执里的 `artifacts`/`outputs` 两半都与当前
      一致，**只有 `instructions` 对不上** ⇒ 就是「做法要求变了、产物没变」。
    """
    store = _receipt_store()
    for stage in STAGES:
        sid = stage["id"]
        rec = store.records.get(sid) or {}
        try:
            # 三样都要在同一个 try 里：只兜 `_input_split` 的话，
            #   `_output_digest` 一抛就把**模块导入**打崩 —— 服务根本起不来，
            #   而这是启动期自检，绝不许把服务带崩。
            art_digest, ins_digest = _input_split(stage)
            out_digest = _output_digest(stage)
        except Exception:                       # noqa: BLE001 —— 启动期自检，绝不许把服务带崩
            continue
        # 必须 `_artifact_ok`：蓝条那句「产物仍在盘上，只是按旧要求做的」
        #   不能对着一个**产物根本不在盘上**的阶段说（例如 `fix` 跳过执行却存了回执）。
        if (rec.get("artifacts") != art_digest or rec.get("instructions") == ins_digest
                or not _artifact_ok(stage)):
            continue
        # 判据必须与 `run_stage` 那条**逐条对齐**，否则同一盘面
        #   「重启反推的集合」与「链上算的集合」会不一致：
        #   · ⑨ 这类「产物被下游合法改写」的阶段，outputs 半份**必然**对不上 ——
        #     只看 outputs 就永远反推不出它，蓝条在重启后对它那一格还是消失；
        #   · 门禁的**机械地板**不过时链上不会标 stale（会真跑）—— 反推也必须跟着排除。
        if rec.get("outputs") != out_digest and _taken_over_by(stage) is None:
            continue
        # 机械地板也要**在 try 里**：它会走
        #   `precheck` → `resolve_source`，而那条路现在可能因"清单里的基名有歧义"抛错 ⇒
        #   抛在这里就是把**模块导入**打崩（服务根本起不来、agent 一 import 就死）。
        #   这是启动期自检 —— 按本函数的既定纪律，任何异常都只跳过这一个阶段。
        try:
            if stage.get("gate") and _mechanical_floor(stage) is not None:
                continue
        except Exception:                       # noqa: BLE001 —— 启动期自检，绝不许把服务带崩
            continue
        state["stale_instr"].add(sid)
        if state["stages"].get(sid) in (None, "idle"):
            state["stages"][sid] = ("done(manual)" if store.is_manual(sid)
                                    else "done(stale-instr)")


def _recover_pending_markers():
    """启动时把「**开跑前搬走、进程却没了**」的那些原件搬回原位。

    为什么必须有它（"任意阶段如果没电了暂停续跑，会不会出现东西
      丢失的情况，能不能续跑上"）—— 结论是**能续跑，但会丢一份东西、还会连带下游重跑**：

      `_stash_markers_for_restore` 在**开跑前**把报告（门禁连裁决侧车）从 `reports/`
      **搬进** `runtime/quality/_pending_markers/<sid>/`，而把它们搬回去的 `_restore` 只活在
      **那个进程的内存里**。断电 / 硬杀（不是按暂停 —— 那条路会走 `interrupt` 分支并搬回）
      之后它就不存在了 ⇒ 上一份**完好的报告**永远扣在暂存里，`reports/` 里是骨架或空白。
      后果两条：
        ① 被打断的那个阶段：回执已被 `_invalidate_stage` 作废 ⇒ 重跑（这条是对的）；
        ② 它的**下游**：那些报告在 `_input_split` 的 artifacts 半份里 ⇒ 文件不在盘上 ⇒
           指纹成片失配 ⇒ 下游整段重跑（小时级）—— 而那份报告其实完好地躺在暂存里。
      而且**下一轮还会继续恶化**：重跑时 `_stash_markers_for_restore` 见 `tgt.exists()` 就跳过
      ⇒ 新一次的 mapping 是空的 ⇒ 连"打断时搬回"这条兜底也失效了。
      启动时搬回来，盘面就等于"那次跑之前"的样子 ⇒ 下游回执重新成立，而被中断的那一阶段
      自己仍然没有回执 ⇒ 照旧重跑（"不出产物就不许冒充完成"没被破坏）。

    判据（**只在盘上那份不在了、或明显是骨架时才搬回**）：
      · 目标文件不存在 ⇒ 搬回；
      · 门禁且裁决侧车是 `UNVERIFIED`（= §6.1 的骨架）⇒ 搬回；
      · 其余（盘上已有一份像样的新产物）⇒ **不动它**，只记一行日志说明暂存里还留着上一版
        —— 绝不拿旧版冒充新一轮的产物。
    """
    base = _PENDING_MARKERS
    if not base.is_dir():
        return
    for d in sorted(base.iterdir()):
        if not d.is_dir() or d.name not in STAGE_IDX:
            continue
        st = STAGES[STAGE_IDX[d.name]]
        rep = st["report"]
        rels = (["paper/main.pdf"] if rep.startswith("paper") else
                ["reports/" + rep, "reports/" + str(Path(rep).with_suffix(".verdict.json"))])
        for rel in rels:
            stash = d / rel.replace("/", "_")
            target = ROOT / rel
            if not stash.is_file():
                continue
            if target.exists() and not _looks_like_a_skeleton(st):
                # 盘上那份是**新的**（不是骨架）⇒ 不搬回，而且**要把暂存清掉**
                #   留着它不只是"多占点地方" ——
                #   `_stash_markers_for_restore` 见 `tgt.exists()` 就跳过、不进 mapping
                #   ⇒ 该阶段的**防半成品机制从此永久失效**（mapping 永远为空，被打断也搬不回
                #   任何东西），而且每次启动都重记一行同样的日志。
                #   删掉是安全的：盘上那份是更新的产物，这份旧副本已经作废（与 in-process 那条
                #   `_restore(drop=True)` 的语义一致）。
                try:
                    stash.unlink()
                    log(f"ℹ️ [{st['name']}] 的 `{rel}`：盘上已是更新的产物 ⇒ 丢弃暂存里的旧副本")
                except OSError:
                    pass
                continue
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(stash, target)
            except OSError as exc:
                log(f"⚠️ 恢复 [{st['name']}] 的 `{rel}` 失败（{exc}）—— 副本仍在 "
                    f"runtime/quality/_pending_markers/{d.name}/ 里")
                continue
            log(f"↩️ [{st['name']}] 上次开跑前搬走的 `{rel}` 已搬回（进程当时被强杀/断电，"
                f"没人搬它）—— 下游回执因此重新成立；该阶段自己没有回执，照旧重跑")
        try:
            d.rmdir()               # 都搬回去了才删目录；还有剩的就留着（人能来取）
        except OSError:
            pass


if not os.environ.get("FMA_STAGE"):
    # 阶段 agent 被 `_kernel_worker` 注入 FMA_STAGE；它们常 `from server import STAGES`
    #   或门禁函数。这些恢复动作会跑指纹/机械地板、写 runtime/web_run.log，甚至重写
    #   verdict 档 —— 不能让一个"只是 import 一下"的子进程在正式产物旁边再跑一遍。
    #   服务器自己是 `__main__`、没有 FMA_STAGE，照旧在启动时恢复。
    _clock_load()               # 服务器启动即读回计时（中途关机/中断后续跑累计；收口后待下次 start 归零）
    _load_pending()             # 读回待决策项：黄灯状态下重启服务器，面板应当还在
    _restore_stale_instr()      # 从回执反推「按旧要求交付」，重启后蓝条不许消失
    _restore_issues_by_stage()  # 从盘上反推「还有哪一关判了没结清」，重启后 📝 角标不许消失
    _restore_verdicts_by_stage()  # 判词留档读回内存：重启后 📝 里的「最终判词」还在（过没过都留）
# `_recover_pending_markers()`搬文件，因此只在服务器 main 入口执行。

if __name__ == "__main__":
    import argparse
    _prev = _driver_pid_record()
    if _prev and not _pid_alive(_prev.get("pid")):
        # 到这一步说明**既不是 Ctrl+C、也不是关窗口**（两者都会撤掉这份档案）⇒ 真被强杀了。
        log(f"⚠️ 上一任驱动（pid {_prev.get('pid')}，起于 {_prev.get('started_at') or '?'}）"
            f"**没有留下正常退出的记录** —— 既不是 Ctrl+C 停的（那会撤档），也不是**关窗口**停的"
            f"（那会留一行「控制台窗口被关闭」）⇒ 多半是被 **taskkill 之类强杀**，或者崩溃/断电。"
            f"阶段 agent 误把驱动当成 stray python 杀掉（见 AGENTS.md「绝不许杀进程」）。"
            f"如果阶段子进程仍在运行，不会在启动时扫描或清理；这一轮从哪接着跑由面板决定。")
    _recover_pending_markers()
    _load_pending()          # 幂等：按 PENDING_FILE 重建 pending 与阶段状态
    # 把当前 ZCode 模型配置状态打出来，密钥只报状态、不回显。
    log(_model_config_status()["note"])
    log(_proxy_note(base_url=_ACTIVE_API_BASE_URL, source=_ACTIVE_API_SOURCE))
    for line in _DOTENV_BAD:
        log(f"⚠️ .env 这一行没读懂（已跳过）：{line}")
    for line in _RUNTIME_ENV_BAD:
        # 填错一个看门狗参数不该让驱动起不来，但**必须说出来** —— 否则就是"填了没生效"
        log(f"⚠️ 运行参数没读懂（改用默认值）：{line}")
    if DOTENV.is_file() and not _DOTENV_KEYS:
        log(f"⚠️ {DOTENV.name} 在，但里面一条可用配置都没读到 —— 是不是键写错了？"
            f"认这些名字：{'、'.join(_DOTENV_KNOWN)}")
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8901)
    a = ap.parse_args()
    if _stdout_shadows_the_log():
        # 必须**在第一次 log() 之前**报出来：那时文件还没被覆盖，人还来得及改启动方式。
        print("⚠️ stdout 正指向 runtime/web_run.log —— 这个文件上就有两个写者，"
              "`log()` 写的行会被进程自身的输出缓冲整段覆盖掉（实测丢过一整晚）。"
              "请改成 `python lib/web/server.py > 别处.log 2>&1`，或干脆不重定向。",
              flush=True)
    # 装控制台事件处理器：**关窗口**会发事件、`taskkill /F` 不会 —— 靠它把两者分开
    #   （见 `_console_ctrl` 的说明）。装不上也不影响运行，只是少一条留痕。
    try:
        ctypes.windll.kernel32.SetConsoleCtrlHandler(_console_ctrl, True)
    except Exception as exc:                                        # noqa: BLE001
        log(f"（控制台事件处理器没装上：{exc} —— 关窗口时少一行留痕，不影响运行）")
    _write_driver_pid(a.port)
    atexit.register(_clear_driver_pid)        # 正常退出（Ctrl+C / uvicorn 收尾）时撤档
    zcode = kernel_mod.available().get("zcode", {})
    launcher = zcode.get("exe") or "未找到"
    log(f"web 就绪 http://127.0.0.1:{a.port}  kernel=zcode  launcher={launcher}  pid={os.getpid()}")
    if not zcode.get("ok"):
        log("⚠️ 未找到 ZCode CLI。请按 docs/ENVIRONMENT.md 安装并配置后再运行阶段。")
    uvicorn.run(app, host="127.0.0.1", port=a.port)
