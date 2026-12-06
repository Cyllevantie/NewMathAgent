"""Content-quality contract: task-fidelity mapping and typed repair routing.

Offline only: fabricate a request + modeling report + review verdict and call the
real content_quality module (no model runner, no competition code).
Locks the intent behind docs/CONTENT_QUALITY.md:
  * model/semantic mismatch with the problem statement is a defect even when the
    reviewer tries to tag it soft;
  * constraint/stochastic/task errors route back to analysis, not writing.
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "lib" / "web"))
import content_quality as cq
from content_quality import REQUIRED, task_contract_issues, enforce
from stage_catalog import stage_ids
from lib.publication.task_documents import read_task_documents

STAGES = stage_ids()


class StageTableCopyTest(unittest.TestCase):
    """路由测试读取的阶段顺序须与运行时一致。"""

    def test_local_stages_match_driver(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent))   # 单跑本模块时 regression/ 不在 sys.path
        from test_workflow import load_server
        with tempfile.TemporaryDirectory() as tmp:
            srv = load_server(Path(tmp))       # 隔离工作区：别拿真仓库当 ROOT 跑模块级自检
            self.assertEqual(STAGES, [st["id"] for st in srv.STAGES])


def make_root():
    root = Path(tempfile.mkdtemp())
    (root / "request").mkdir()
    (root / "reports").mkdir()
    (root / "request/problem.md").write_text(
        "每种作物预期销售量每年相对2023年约±5%变化。三年内所有土地至少种一次豆类。",
        encoding="utf-8")
    (root / "reports/ANALYSIS_MODELING_REPORT.md").write_text(
        "模型将销量写为逐年连乘 d_t = d_2023 * prod(1+u_k)。豆类只要求地块种过即可。",
        encoding="utf-8")
    return root


def write_contract(root, source_ref, model_ref):
    spec = {"schema_version": 1, "requirements": [{
        "id": "demand_ref",
        "source": {"file": "request/problem.md", "quote": "每年相对2023年约±5%变化"},
        "source_semantics": {"quantifier": "each", "scope": "each crop", "unit": "kg",
                             "time_reference": source_ref},
        "model_semantics": {"quantifier": "each", "scope": "each crop", "unit": "kg",
                            "time_reference": model_ref},
        "model_anchor": {"file": "reports/ANALYSIS_MODELING_REPORT.md",
                         "quote": "模型将销量写为逐年连乘"},
        "status": "mapped"}]}
    (root / "reports/TASK_CONTRACT.json").write_text(
        json.dumps(spec, ensure_ascii=False), encoding="utf-8")


def checks_for(root, state_by_id):
    ev_q1 = {"file": "request/problem.md", "quote": "相对2023年约±5%变化"}
    ev_q2 = {"file": "reports/ANALYSIS_MODELING_REPORT.md", "quote": "逐年连乘"}
    return [{"id": cid, "status": state_by_id.get(cid, "passed"),
             "reason": "checked", "evidence": [ev_q1, ev_q2]}
            for cid in REQUIRED["review"]]


class ContentQualityTest(unittest.TestCase):
    def test_mapped_contract_passes_and_mismatch_flags(self):
        root = make_root()
        write_contract(root, "fixed_base", "fixed_base")
        self.assertEqual(task_contract_issues(root), [])
        write_contract(root, "fixed_base", "growth_chain")   # 题面固定基期 vs 模型连乘
        issues = task_contract_issues(root)
        self.assertEqual(len(issues), 1)
        self.assertIn("demand_ref", issues[0])

    def test_explicit_document_has_one_contract_for_review_and_publication(self):
        root = make_root()
        self.addCleanup(shutil.rmtree, root)
        write_contract(root, "fixed_base", "fixed_base")
        contract_path = root / "reports/TASK_CONTRACT.json"
        spec = json.loads(contract_path.read_text(encoding="utf-8"))
        requirement = spec["requirements"][0]
        requirement["id"] = "decision.memo"
        (root / "request/problem.md").write_text("给调度负责人写一至两页备忘录。", encoding="utf-8")
        requirement["source"]["quote"] = "给调度负责人写一至两页备忘录"
        model_path = root / requirement["model_anchor"]["file"]
        model_path.write_text("向调度负责人交付推荐班次和适用条件。", encoding="utf-8")
        requirement["model_anchor"]["quote"] = "向调度负责人交付推荐班次和适用条件"
        requirement["source_semantics"] = requirement["model_semantics"] = {
            "quantifier": "one", "scope": "调度负责人备忘录", "unit": "page",
            "time_reference": "not_applicable",
        }
        document = {"role": "memo", "audience": "调度负责人", "min_pages": 1, "max_pages": 2}
        requirement["paper_document"] = document
        contract_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(task_contract_issues(root), [])
        self.assertEqual(read_task_documents(root), {"decision.memo": document})

        for overrides, message in (
            ({"role": "abstract"}, "paper_document.role"),
            ({"audience": ""}, "paper_document.audience"),
            ({"max_pages": True}, "paper_document.max_pages"),
            ({"min_pages": 3}, "paper_document.min_pages 大于 max_pages"),
        ):
            with self.subTest(overrides=overrides):
                requirement["paper_document"] = {**document, **overrides}
                contract_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
                self.assertTrue(any(message in e for e in task_contract_issues(root)))
                with self.assertRaisesRegex(ValueError, message):
                    read_task_documents(root)

    def test_publication_reader_ignores_old_contract_without_documents(self):
        root = make_root()
        self.addCleanup(shutil.rmtree, root)
        (root / "reports/TASK_CONTRACT.json").write_text(
            '{"schema_version": 0, "requirements": [null]}', encoding="utf-8")
        self.assertEqual(read_task_documents(root), {})
        self.assertTrue(task_contract_issues(root))

    def test_soft_tagged_stochastic_error_still_routes_to_analysis(self):
        root = make_root()
        write_contract(root, "fixed_base", "fixed_base")
        decision = {"schema_version": 2, "stage": "review", "input_digest": "d",
                    "status": "REVISE", "reason": "structured",
                    "checks": checks_for(root, {"stochastic_semantics": "failed"}),
                    "issues": [{"id": "s1", "category": "stochastic_model",
                                "check_ids": ["stochastic_semantics"], "severity": "soft",
                                "evidence": "模型把固定基期波动写成逐年连乘",
                                "fix": "d_t = d_2023*(1+u_t)",
                                "recheck": "re-run"}]}
        out = enforce(root, "review", decision, STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual(out["target"], "analysis")
        self.assertEqual([i["severity"] for i in out["issues"]], ["hard"])

    def test_passed_review_is_unchanged(self):
        root = make_root()
        decision = {"schema_version": 2, "stage": "review", "input_digest": "d",
                    "status": "APPROVED", "reason": "structured",
                    "checks": checks_for(root, {}), "issues": []}
        out = enforce(root, "review", decision, STAGES)
        self.assertEqual(out["status"], "APPROVED")

    def test_multi_check_issue_routes_to_earliest_producer_regardless_of_order(self):
        """一条 issue 挂多个 failed 检查时，按最早的生产阶段路由，与书写顺序无关。"""
        root = make_root()
        for order in (["implementation_fidelity", "task_fidelity"],
                      ["task_fidelity", "implementation_fidelity"]):
            checks = [{"id": c, "status": "failed" if c in order else "passed", "reason": "ok",
                       "evidence": [{"file": "request/problem.md", "quote": "相对2023年约±5%变化"}]}
                      for c in REQUIRED["audit"]]
            out = enforce(root, "audit", {"schema_version": 2, "stage": "audit", "input_digest": "d",
                                          "reason": "structured", "status": "REVISE", "checks": checks,
                                          "issues": [{"id": "i1", "category": "implementation",
                                                      "check_ids": order, "severity": "hard",
                                                      "evidence": "e", "fix": "f", "recheck": "r"}]}, STAGES)
            self.assertEqual(out["target"], "analysis")   # 题意级缺陷优先回 analysis

    def test_design_proof_failure_routes_to_analysis(self):
        """设计层数学/证明义务在 ③ 判；失败回 ②，不留给 ⑩。"""
        root = make_root()
        checks = [{"id": c, "status": "failed" if c == "design_proof" else "passed",
                   "reason": "ok",
                   "evidence": [{"file": "request/problem.md", "quote": "相对2023年约±5%变化"}]}
                  for c in REQUIRED["review"]]
        out = enforce(root, "review", {
            "schema_version": 2, "stage": "review", "input_digest": "d",
            "reason": "structured", "status": "REVISE", "checks": checks,
            "issues": [{"id": "d1", "category": "task_interpretation",
                        "check_ids": ["design_proof"], "severity": "hard",
                        "evidence": "箱恒等式端点写成 T", "fix": "改成 T_cov",
                        "recheck": "端点探针"}]}, STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual(out["target"], "analysis")

    def test_result_proof_failure_routes_to_code(self):
        """结果层数学一致性在 ⑤ 判；失败回 ④。"""
        root = make_root()
        checks = [{"id": c, "status": "failed" if c == "result_proof" else "passed",
                   "reason": "ok",
                   "evidence": [{"file": "request/problem.md", "quote": "相对2023年约±5%变化"}]}
                  for c in REQUIRED["audit"]]
        out = enforce(root, "audit", {
            "schema_version": 2, "stage": "audit", "input_digest": "d",
            "reason": "structured", "status": "REVISE", "checks": checks,
            "issues": [{"id": "r1", "category": "validation",
                        "check_ids": ["result_proof"], "severity": "hard",
                        "evidence": "闭合相对 T 而非 covered end", "fix": "重算端点",
                        "recheck": "端点探针"}]}, STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual(out["target"], "code")

    def test_audit_claim_tag_on_result_check_cannot_handoff_to_writing(self):
        """optimality 属结果可信度检查：即使标 claim 也必须回生产阶段。"""
        root = make_root()
        checks = [{"id": c, "status": "failed" if c == "optimality" else "passed",
                   "reason": "ok", "evidence": [{"file": "request/problem.md",
                                                 "quote": "相对2023年约±5%变化"}]}
                  for c in REQUIRED["audit"]]
        out = enforce(root, "audit", {"schema_version": 2, "stage": "audit", "input_digest": "d",
                                      "reason": "structured", "status": "REVISE_CLAIM",
                                      "checks": checks,
                                      "issues": [{"id": "c1", "category": "claim",
                                                  "check_ids": ["optimality"], "severity": "soft",
                                                  "evidence": "数值对但措辞过强",
                                                  "fix": "降级措辞", "recheck": "seen"}]}, STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual(out["target"], "code")

    def test_failed_check_with_empty_issues_cannot_pass(self):
        """侧车自相矛盾（某必查项 failed 却 status=PASS 且 issues:[]）必须拦下。

        覆盖率校验若挂在 `if typed:` 里面 —— issues 为空时 typed 也为空 ⇒ 整段被跳过 ⇒
        这份侧车被原样放行为 PASS。加上 v2 没有 v1 那条「批准不能与未解决项矛盾」的兜底
        （`workflow_quality.read_verdict` 只对 `schema_version==1` 生效），
        结果就是"自认未证明最优性/比较有效性"的审计静默过关、直达写作与终验。
        """
        root = make_root()
        checks = [{"id": c, "status": "failed" if c in {"optimality", "comparison_validity"} else "passed",
                   "reason": "ok", "evidence": [{"file": "request/problem.md",
                                                 "quote": "相对2023年约±5%变化"}]}
                  for c in REQUIRED["audit"]]
        out = enforce(root, "audit", {"schema_version": 2, "stage": "audit", "input_digest": "d",
                                      "reason": "structured", "status": "PASS",
                                      "checks": checks, "issues": []}, STAGES)
        self.assertEqual(out["status"], "UNVERIFIED")
        self.assertEqual(out["reason"], "verdict_malformed")

    def test_all_checks_passed_with_no_issues_still_passes(self):
        """反向护栏：全部检查 passed 且无 issue 时仍正常放行，别把合法空集也拦死。"""
        root = make_root()
        checks = [{"id": c, "status": "passed", "reason": "ok",
                   "evidence": [{"file": "request/problem.md", "quote": "相对2023年约±5%变化"}]}
                  for c in REQUIRED["audit"]]
        out = enforce(root, "audit", {"schema_version": 2, "stage": "audit", "input_digest": "d",
                                      "reason": "structured", "status": "PASS",
                                      "checks": checks, "issues": []}, STAGES)
        self.assertEqual(out["status"], "PASS")

    def test_audit_claim_only_handoff_still_works_for_textual_checks(self):
        """门禁必查项若含文稿类检查（如 narrative_consistency），纯 claim 仍可交接写作。"""
        import content_quality as cq
        original = cq.REQUIRED["audit"]
        cq.REQUIRED["audit"] = ["narrative_consistency"]
        try:
            root = make_root()
            out = enforce(root, "audit", {"schema_version": 2, "stage": "audit", "input_digest": "d",
                                          "reason": "structured", "status": "REVISE_CLAIM",
                                          "checks": [{"id": "narrative_consistency", "status": "failed",
                                                      "reason": "ok",
                                                      "evidence": [{"file": "request/problem.md",
                                                                    "quote": "相对2023年约±5%变化"}]}],
                                          "issues": [{"id": "c1", "category": "claim",
                                                      "check_ids": ["narrative_consistency"],
                                                      "severity": "soft", "evidence": "措辞过强",
                                                      "fix": "降级措辞", "recheck": "seen"}]}, STAGES)
            self.assertEqual(out["status"], "REVISE_CLAIM")
            self.assertIsNone(out.get("target"))
        finally:
            cq.REQUIRED["audit"] = original

    def test_audit_model_issue_cannot_be_waved_as_claim(self):
        root = make_root()
        checks = [{"id": c, "status": "failed" if c == "stochastic_semantics" else "passed",
                   "reason": "ok", "evidence": [{"file": "request/problem.md",
                                                 "quote": "相对2023年约±5%变化"}]}
                  for c in REQUIRED["audit"]]
        out = enforce(root, "audit", {"schema_version": 2, "stage": "audit", "input_digest": "d",
                                      "reason": "structured", "status": "REVISE_CLAIM",
                                      "checks": checks,
                                      "issues": [{"id": "m1", "category": "stochastic_model",
                                                  "check_ids": ["stochastic_semantics"], "severity": "hard",
                                                  "evidence": "随机过程不符题意", "fix": "改模型",
                                                  "recheck": "re-run"}]}, STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual(out["target"], "analysis")


class CrossNarrativeHandoffTest(unittest.TestCase):
    """11Cross-question-check：**纯措辞类判词不该把整链停下**。

    判词全是 `narrative_consistency` + `category=claim`（文稿表述不自洽）时，若每轮都判 FAIL
    ⇒ 整链停在 ⑪（`severity` 若不被消费，soft 与 hard 一样拦链）。
    处置与 `audit` 同一条路 —— 纯 claim 交写作（REVISE_CLAIM ⇒ 清单进 ⑨ 的 hint + 终验核查），
    不拦链；而挂在 `comparison_validity` 上的实质项（反推成 validation）照旧 NEEDS_FIX。
    """

    def _verdict(self, failed, issues):
        return {"schema_version": 2, "stage": "cross", "input_digest": "d",
                "reason": "structured", "status": "FAIL",
                "checks": [{"id": c, "status": "failed" if c in failed else "passed",
                            "reason": "ok",
                            "evidence": [{"file": "request/problem.md",
                                          "quote": "相对2023年约±5%变化"}]}
                           for c in REQUIRED["cross"]],
                "issues": issues}

    def test_narrative_only_verdict_hands_off_to_writing(self):
        root = make_root()
        out = enforce(root, "cross", self._verdict(
            ["narrative_consistency"],
            [{"id": "Y-1", "category": "claim", "check_ids": ["narrative_consistency"],
              "severity": "soft", "evidence": "图 1 的「主档」标注与正文定义相反",
              "fix": "改图注", "recheck": "重看图"}]), STAGES)
        self.assertEqual(out["status"], "REVISE_CLAIM",
                         "纯措辞类判词应当交接写作，而不是把链停在 ⑪")
        self.assertIsNone(out.get("target"))

    def test_a_substantive_issue_on_comparison_validity_triggers_prior_gate_miss(self):
        """反向守卫：在 Z4(cross) 若强行挂 comparison_validity 等 Z1 实质项，
        将被 5-Zone 边界拦截为 prior_gate_miss_requires_human，绝不自动回退 Z1。
        """
        root = make_root()
        verdict = {"schema_version": 2, "stage": "cross", "input_digest": "d",
                   "reason": "structured", "status": "FAIL",
                   "checks": [{"id": "narrative_consistency", "status": "failed",
                               "reason": "ok",
                               "evidence": [{"file": "request/problem.md",
                                             "quote": "相对2023年约±5%变化"}]}],
                   "issues": [{"id": "Y-9", "category": "validation",
                               "check_ids": ["narrative_consistency"],
                               "severity": "hard", "evidence": "两问的对比基准不同却并列",
                               "fix": "统一基准", "recheck": "重算"}]}
        out = enforce(root, "cross", verdict, STAGES)
        self.assertEqual(out["status"], "FAIL")
        self.assertEqual(out["reason"], "prior_gate_miss_requires_human")
        self.assertIsNone(out.get("target"))
        self.assertTrue(out.get("hold_for_user"))
        self.assertEqual(out.get("prior_gate_miss_target"), "code")


def rubric_decision(root, failed, issues, status="FAIL"):
    """rubric 的 v2 侧车：**必须逐项声明全部必查项**，通过项也要写。"""
    anchor = {"file": "request/problem.md", "quote": "相对2023年约±5%变化"}
    return {"schema_version": 2, "stage": "rubric", "input_digest": "d", "reason": "structured",
            "status": status,
            "checks": [{"id": cid, "status": "failed" if cid in failed else "passed",
                        "reason": "checked", "evidence": [anchor]}
                       for cid in REQUIRED["rubric"]],
            "issues": issues}


def rubric_issue(iid, category, check_ids, tier=None, basis=None):
    d = {"id": iid, "category": category, "check_ids": check_ids, "severity": "hard",
         "evidence": "判词原文", "fix": "改法", "recheck": "复验",
         # ⑫ 的 fatal/must 判词必须带 basis（题面/模型/结果或论文原句锚点）。
         "basis": basis if basis is not None else [
             {"file": "request/problem.md", "quote": "相对2023年约±5%变化"}]}
    if tier:
        d["tier"] = tier
    return d


class RubricRoutingTest(unittest.TestCase):
    """⑫ 只做风味：claim→⑬、presentation→⑭；生产类一律停下交人，不回退。

    这里守的不变量：
      ① 论文侧 claim → 正向交 13Repair-by-rubric-verdict，不回退 write；
      ② presentation → 放行并投递给 ⑭；
      ③ 模型/结果/实现/证明类类别不路由到生产阶段，也不交 ⑬ 改事实 —— 停下交人；
      ④ 只剩 optional 时放行，不卡链。
    """

    def test_paper_side_claim_goes_forward_to_fix(self):
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"],
            [rubric_issue("r1", "claim", ["rubric_trace"], "must")]), STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual(out["target"], "fix")

    def test_a_layout_only_redline_is_deferred_not_routed_downstream(self):
        """⑫ 的硬项全是版式类时：**不许**路由到排在 ⑫ 之后的 14Layout-and-format。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_redline"],
            [rubric_issue("r1", "presentation", ["rubric_redline"], "must")]), STAGES)
        self.assertNotEqual(out.get("target"), "format",
                            "target 落到了后序阶段 —— 驱动会拒绝，黄灯无法执行")
        self.assertEqual(out["status"], "PASS")
        self.assertEqual(out["reason"], "advisories_deferred")
        self.assertEqual([a["id"] for a in out.get("advisories") or []], ["r1"],
                         "延后项必须留在 advisories 里（驱动据此投递给 ⑭）")

    def test_fatal_redline_tagged_presentation_holds_for_human(self):
        """fatal 红线不许借 `presentation` 变成"⑭ 再修"的延后项，也不回退 code。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_redline"],
            [rubric_issue("r1", "presentation", ["rubric_redline"], "fatal")]), STAGES)
        self.assertEqual(out["status"], "FAIL")
        self.assertEqual(out["reason"], "prior_gate_miss_requires_human")
        self.assertTrue(out.get("hold_for_user"))
        self.assertIsNone(out.get("target"))
        self.assertEqual([i["id"] for i in out["issues"]], ["r1"])

    def test_cn_fatal_redline_tagged_claim_still_holds_for_human(self):
        """中文稿的 fatal 合规红线即使填 claim，也由 validation 反推、转人工。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_redline"],
            [rubric_issue("r1", "claim", ["rubric_redline"], "fatal")]), STAGES)
        self.assertEqual(out["status"], "FAIL")
        self.assertEqual(out["reason"], "prior_gate_miss_requires_human")
        self.assertTrue(out.get("hold_for_user"))

    def test_fatal_downstream_item_holds_for_human_instead_of_pass(self):
        """fatal 落在 ⑭ 之后（例如版式）时，不能 PASS + advisories_deferred。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"],
            [rubric_issue("r1", "presentation", ["rubric_trace"], "fatal")]), STAGES)
        self.assertEqual(out["status"], "FAIL")
        self.assertEqual(out["reason"], "fatal_downstream_requires_human")
        self.assertTrue(out.get("hold_for_user"))
        self.assertNotEqual(out["reason"], "advisories_deferred")

    def test_fatal_downstream_does_not_drop_other_hard_items(self):
        """同批的 claim hard 项不能被 fatal 版式项挤掉。"""
        root = make_root()
        issues = [
            rubric_issue("f1", "presentation", ["rubric_trace"], "fatal"),
            rubric_issue("c1", "claim", ["rubric_trace"], "must"),
        ]
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"], issues), STAGES)
        self.assertEqual(out["status"], "FAIL")
        self.assertEqual({i["id"] for i in out["issues"]}, {"f1", "c1"})

    def test_english_fatal_redline_goes_to_repair_not_code(self):
        """English compliance redlines are paper-side; ⑬ must receive them."""
        root = make_root()
        (root / "paper").mkdir()
        (root / "paper/structure.json").write_text(json.dumps({
            "template": "en/apmcm-latex", "language": "en",
        }), encoding="utf-8")
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_redline"],
            [rubric_issue("r1", "presentation", ["rubric_redline"], "fatal")]), STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual(out["target"], "fix")
        self.assertEqual([i["id"] for i in out["issues"]], ["r1"])

    def test_plain_redline_tagged_presentation_can_still_defer(self):
        """反向对照：普通（must）红线仍由审查者分类；presentation 可放行并延后给 ⑭。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_redline"],
            [rubric_issue("r1", "presentation", ["rubric_redline"], "must")]), STAGES)
        self.assertEqual(out["status"], "PASS")
        self.assertEqual(out["reason"], "advisories_deferred")
        self.assertIsNone(out.get("target"))
        self.assertEqual([a["id"] for a in out.get("advisories") or []], ["r1"])

    def test_a_claim_plus_a_layout_item_hands_only_the_claim_to_fix(self):
        """claim + 版式混在一起：只把 claim 交给 ⑬，版式项进 advisories。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace", "rubric_redline"],
            [rubric_issue("r1", "claim", ["rubric_trace"], "must"),
             rubric_issue("r2", "presentation", ["rubric_redline"], "must")]), STAGES)
        self.assertEqual(out["target"], "fix")
        self.assertEqual([i["id"] for i in out["issues"]], ["r1"],
                         "⑬ 只该拿到论文侧（claim）那一项")
        self.assertEqual([a["id"] for a in out.get("advisories") or []], ["r2"])

    def test_offscope_category_holds_instead_of_rolling_back(self):
        """模型/实现类类别不出现在 ⑫ 的必查项里；出现了就停下交人，不回退生产阶段。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"],
            [rubric_issue("r1", "constraint_model", ["rubric_trace"], "must")]), STAGES)
        self.assertEqual(out["status"], "FAIL")
        self.assertEqual(out["reason"], "prior_gate_miss_requires_human")
        self.assertTrue(out.get("hold_for_user"))
        self.assertIsNone(out.get("target"))
        self.assertEqual([i["id"] for i in out["issues"]], ["r1"])

    def test_optional_only_remains_pass(self):
        """没必要评分满分：严重的和中等的处理完就行。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"],
            [rubric_issue("r1", "claim", ["rubric_trace"], "optional")]), STAGES)
        self.assertEqual(out["status"], "PASS")
        self.assertEqual(out["reason"], "only_optional_remain")
        self.assertEqual(len(out["advisories"]), 1)

    def test_optional_offscope_is_upgraded_and_held(self):
        """反洗白：模型/实现类判词标了 optional 也升回 must，并转人工。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"],
            [rubric_issue("r1", "implementation", ["rubric_trace"], "optional")]), STAGES)
        self.assertEqual(out["status"], "FAIL")
        self.assertEqual(out["reason"], "prior_gate_miss_requires_human")
        self.assertEqual(out["issues"][0]["tier"], "must")

    def test_optional_offscope_without_basis_is_malformed(self):
        """不能借 optional 绕过 basis，再靠反洗白升回 must。"""
        root = make_root()
        issue = rubric_issue("r1", "implementation", ["rubric_trace"], "optional")
        issue.pop("basis")
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"], [issue]), STAGES)
        self.assertEqual(out["status"], "UNVERIFIED")
        self.assertEqual(out["reason"], "verdict_malformed")
        self.assertIn("basis", out["issues"][0]["evidence"])

    def test_rubric_prior_gate_miss_advisory_is_allowed(self):
        """⑫ 可以用生产类别记录上游漏检，但只作硬 advisory，不路由、不拦链。"""
        root = make_root()
        decision = rubric_decision(root, [], [], status="PASS")
        decision["advisories"] = [{
            "id": "PGM-1", "category": "validation", "severity": "hard",
            "prior_gate_miss": True,
            "why_not_blocking": "由 ⑤ 负责；⑫ 不回退生产阶段，交人决定是否重开",
            "evidence": "论文 §4 与 RESULT_AUDIT_REPORT 的结论不一致",
            "fix": "人工决定是否重开 ⑤", "recheck": "读 ⑤ 的最终裁决"}]
        out = enforce(root, "rubric", decision, STAGES)
        self.assertEqual(out["status"], "PASS")
        self.assertEqual([a["id"] for a in out.get("advisories") or []], ["PGM-1"])

    def test_rubric_prior_gate_miss_advisory_needs_marker_and_hard(self):
        root = make_root()
        for patch in ({"prior_gate_miss": False}, {"severity": "soft"}):
            with self.subTest(patch=patch):
                decision = rubric_decision(root, [], [], status="PASS")
                adv = {"id": "PGM-1", "category": "validation", "severity": "hard",
                       "prior_gate_miss": True,
                       "why_not_blocking": "由 ⑤ 负责",
                       "evidence": "e", "fix": "f", "recheck": "r"}
                adv.update(patch)
                decision["advisories"] = [adv]
                out = enforce(root, "rubric", decision, STAGES)
                self.assertEqual(out["status"], "UNVERIFIED")
                self.assertEqual(out["reason"], "verdict_malformed")

    def test_sidecar_advisories_survive_when_issues_exist(self):
        """有 issue 时，侧车原本的 advisories 不能被 _rubric_route 覆盖丢掉。"""
        root = make_root()
        decision = rubric_decision(
            root, ["rubric_trace"],
            [rubric_issue("r1", "claim", ["rubric_trace"], "must")], status="FAIL")
        decision["advisories"] = [{
            "id": "OPT-1", "category": "claim", "severity": "soft",
            "evidence": "可选措辞", "fix": "可改可不改", "cost": "10 分钟"}]
        out = enforce(root, "rubric", decision, STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertIn("OPT-1", [a["id"] for a in out.get("advisories") or []])

    def test_required_is_flavor_only(self):
        """⑫ 的必查项只保留风味/呈现/合规；模型适配不再进 ⑫ 的反推表。"""
        self.assertEqual(set(REQUIRED["rubric"]),
                         {"rubric_paper_adaptation", "rubric_trace", "rubric_redline"})
        self.assertNotIn("rubric_adaptation", cq.RESULT_CHECK_CATEGORY)
        self.assertNotIn("rubric_evidence", cq.FATAL_CHECK_CATEGORY)
        self.assertNotIn("rubric_originality", cq.FATAL_CHECK_CATEGORY)

    def test_paper_adaptation_claim_routes_forward_to_fix(self):
        """论文呈现层的适配问题可以交 ⑬，不再被模型层反推表拉回 analysis。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_paper_adaptation"],
            [rubric_issue("r1", "claim", ["rubric_paper_adaptation"], "must")]), STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual(out["target"], "fix")

    def test_paper_adaptation_presentation_is_deferred_to_format(self):
        """符号表/版式问题走 presentation：⑫ 当下修不了，放行并投递给 ⑭。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_paper_adaptation"],
            [rubric_issue("r1", "presentation", ["rubric_paper_adaptation"], "must")]), STAGES)
        self.assertEqual(out["status"], "PASS")
        self.assertEqual(out["reason"], "advisories_deferred")
        self.assertEqual([a["id"] for a in out["advisories"]], ["r1"])

    def test_fatal_paper_adaptation_cannot_be_washed_into_a_layout_deferral(self):
        """fatal 的论文侧适配不能填 presentation 被延后 —— 必须交 ⑬ 补写。"""
        root = make_root()
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_paper_adaptation"],
            [rubric_issue("r1", "presentation", ["rubric_paper_adaptation"], "fatal")]), STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual(out["target"], "fix")

    def test_tier_is_rejected_outside_rubric(self):
        """别的门禁写 tier 没有意义，且会让人误以为"标了 optional 就不拦"——直接拒。"""
        root = make_root()
        anchor = {"file": "request/problem.md", "quote": "相对2023年约±5%变化"}
        checks = [{"id": c, "status": "failed" if c == "task_fidelity" else "passed",
                   "reason": "ok", "evidence": [anchor]} for c in REQUIRED["verify"]]
        out = enforce(root, "verify", {
            "schema_version": 2, "stage": "verify", "input_digest": "d", "reason": "structured",
            "status": "FAIL", "checks": checks,
            "issues": [dict(rubric_issue("v1", "claim", ["task_fidelity"]), tier="optional")]}, STAGES)
        self.assertEqual(out["status"], "UNVERIFIED")
        self.assertEqual(out["reason"], "verdict_malformed")

    def test_rubric_must_without_basis_is_malformed(self):
        """⑫ 的 fatal/must 判词必须带题面/模型/结果或论文原句锚点。"""
        root = make_root()
        issue = rubric_issue("r1", "claim", ["rubric_trace"], "must")
        issue.pop("basis")
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"], [issue]), STAGES)
        self.assertEqual(out["status"], "UNVERIFIED")
        self.assertEqual(out["reason"], "verdict_malformed")
        self.assertIn("basis", out["issues"][0]["evidence"])

    def test_rubric_basis_quote_must_exist_in_the_project(self):
        root = make_root()
        issue = rubric_issue(
            "r1", "claim", ["rubric_trace"], "must",
            basis=[{"file": "request/problem.md", "quote": "项目里没有这句话"}])
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"], [issue]), STAGES)
        self.assertEqual(out["status"], "UNVERIFIED")
        self.assertIn("basis", out["issues"][0]["evidence"])

    def test_rubric_basis_cannot_cite_its_own_report(self):
        """判词不许自证：拿 RUBRIC_REVIEW 自己当依据，等于用「我这么判」证明「这么判对」。"""
        root = make_root()
        (root / "reports/RUBRIC_REVIEW.md").write_text("判词原文\n", encoding="utf-8")
        issue = rubric_issue(
            "r1", "claim", ["rubric_trace"], "must",
            basis=[{"file": "reports/RUBRIC_REVIEW.md", "quote": "判词原文"}])
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"], [issue]), STAGES)
        self.assertEqual(out["status"], "UNVERIFIED")
        self.assertIn("自证", out["issues"][0]["evidence"])

    def test_rubric_basis_self_reference_cannot_be_hidden_by_path_spelling(self):
        """`..` 或绝对路径也要被自证守卫拦住 —— _evidence 会 resolve，守卫不能只比字面。"""
        root = make_root()
        review = root / "reports/RUBRIC_REVIEW.md"
        review.write_text("判词原文\n", encoding="utf-8")
        for name in ("reports/../reports/RUBRIC_REVIEW.md", str(review.resolve())):
            with self.subTest(name=name):
                issue = rubric_issue(
                    "r1", "claim", ["rubric_trace"], "must",
                    basis=[{"file": name, "quote": "判词原文"}])
                out = enforce(root, "rubric", rubric_decision(
                    root, ["rubric_trace"], [issue]), STAGES)
                self.assertEqual(out["status"], "UNVERIFIED")
                self.assertIn("自证", out["issues"][0]["evidence"])

    def test_rubric_optional_may_omit_basis(self):
        root = make_root()
        issue = rubric_issue("r1", "claim", ["rubric_trace"], "optional")
        issue.pop("basis")
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"], [issue]), STAGES)
        self.assertEqual(out["status"], "PASS")
        self.assertEqual(out["reason"], "only_optional_remain")

    def test_offscope_fatal_cannot_be_washed_into_fix(self):
        """生产类 fatal 不吃「两侧都可能」：不路由到 ⑬，也不回退生产阶段。"""
        root = make_root()
        for category in ("constraint_model", "implementation", "experiment"):
            with self.subTest(category=category):
                out = enforce(root, "rubric", rubric_decision(
                    root, ["rubric_trace"],
                    [rubric_issue("r1", category, ["rubric_trace"], "fatal")]), STAGES)
                self.assertEqual(out["status"], "FAIL")
                self.assertEqual(out["reason"], "prior_gate_miss_requires_human")
                self.assertIsNone(out.get("target"))
        # 反向对照：论文侧 claim 仍可走 fix。
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"],
            [rubric_issue("r1", "claim", ["rubric_trace"], "fatal")]), STAGES)
        self.assertEqual(out["target"], "fix")

    def test_stage_order_missing_fix_is_reported_as_driver_side(self):
        """阶段表漏了 fix → 报 stage_order_mismatch（驱动侧问题），不是裁决 JSON 的错。"""
        root = make_root()
        without_fix = [s for s in STAGES if s != "fix"]
        out = enforce(root, "rubric", rubric_decision(
            root, ["rubric_trace"],
            [rubric_issue("r1", "claim", ["rubric_trace"])]), without_fix)
        self.assertEqual(out["status"], "UNVERIFIED")
        self.assertEqual(out["reason"], "stage_order_mismatch")


class FixDispositionTest(unittest.TestCase):
    """13Repair-by-rubric-verdict 的逐条处置表。

    没有这道校验，一份「什么都没做、也没说为什么」的报告，与一份「逐条核过、两条判词
    被证伪所以没改」的报告，在驱动眼里**完全一样** —— 而这两者对下一步的意义正好相反。
    """

    def setUp(self):
        self.root = make_root()
        (self.root / "reports").mkdir(exist_ok=True)

    def write(self, spec):
        (self.root / "reports/FIX_REPORT.json").write_text(
            json.dumps(spec, ensure_ascii=False), encoding="utf-8")

    def item(self, key, **kw):
        return dict({"id": key, "disposition": "fixed", "evidence": "paper/sections/1.tex:9 已改写",
                     "recheck": "grep -c X -> 0"}, **kw)

    def test_missing_table_is_reported_only_when_there_are_verdicts(self):
        issues = cq.fix_disposition_issues(self.root, ["r1"])
        self.assertEqual(len(issues), 1)
        self.assertIn("FIX_REPORT.json", issues[0])
        # 反向对照：本轮没有任何 must/fatal 判词 → 13Repair-by-rubric-verdict 无事可做，不该强收一张空表。
        self.assertEqual(cq.fix_disposition_issues(self.root, []), [])

    def test_every_required_id_must_have_a_disposition(self):
        self.write({"schema_version": 1, "stage": "fix", "items": [self.item("r1")]})
        self.assertEqual(cq.fix_disposition_issues(self.root, ["r1"]), [])
        issues = cq.fix_disposition_issues(self.root, ["r1", "r2"])
        self.assertEqual(len(issues), 1)
        self.assertIn("r2", issues[0])

    def test_fixed_requires_recheck_not_just_evidence(self):
        self.write({"schema_version": 1, "stage": "fix",
                    "items": [self.item("r1", recheck="   ")]})
        issues = cq.fix_disposition_issues(self.root, ["r1"])
        self.assertTrue(any("recheck" in i for i in issues), issues)

    def test_evidence_is_mandatory_for_every_disposition(self):
        """这一条是「复核了没有」的唯一机器凭据：说 which 是假的，就要指出论文里本来有它。"""
        for disp in ("not_reproduced", "deferred", "out_of_scope"):
            self.write({"schema_version": 1, "stage": "fix",
                        "items": [self.item("r1", disposition=disp, evidence="")]})
            issues = cq.fix_disposition_issues(self.root, ["r1"])
            self.assertTrue(any("evidence" in i for i in issues), f"{disp}: {issues}")
            # 带证据就通过 —— not_reproduced 与 fixed 一样是合格产出
            self.write({"schema_version": 1, "stage": "fix",
                        "items": [self.item("r1", disposition=disp, evidence="论文里本来就有")]})
            self.assertEqual(cq.fix_disposition_issues(self.root, ["r1"]), [])

    def test_illegal_disposition_and_duplicate_id_rejected(self):
        self.write({"schema_version": 1, "stage": "fix", "items": [self.item("r1", disposition="大概改了吧")]})
        self.assertTrue(any("disposition 非法" in i
                            for i in cq.fix_disposition_issues(self.root, ["r1"])))
        self.write({"schema_version": 1, "stage": "fix", "items": [self.item("r1"), self.item("r1")]})
        self.assertTrue(any("重复" in i for i in cq.fix_disposition_issues(self.root, ["r1"])))

    def test_wrong_stage_or_schema_rejected(self):
        self.write({"schema_version": 1, "stage": "rubric", "items": []})
        self.assertTrue(any("stage" in i for i in cq.fix_disposition_issues(self.root, [])))
        self.write({"schema_version": 2, "stage": "fix", "items": []})
        self.assertTrue(any("schema_version" in i
                            for i in cq.fix_disposition_issues(self.root, [])))


    def test_mixed_dispositions_retain_unclosed_obligations(self):
        result = cq.unresolved_fix_items(self.root, [
            {"id": "r1", "tier": "must", "category": "claim"},
            {"id": "r2", "tier": "fatal", "category": "claim"},
            {"id": "r3", "tier": "optional", "category": "claim"},
            {"id": "r4", "tier": "must", "category": "implementation"},
        ], {
            "r1": {"disposition": "fixed"},
            "r2": {"disposition": "out_of_scope"},
            "r3": {"disposition": "deferred"},
            "r4": {"disposition": "not_reproduced"},
        })
        self.assertEqual([issue["id"] for issue in result], ["r1", "r2", "r4"])
        self.assertEqual(result[-1]["target"], "audit")


class AdvisoriesIsNotASideDoorTests(unittest.TestCase):
    """`advisories` 是**轻微/可选**那条通道，能不能算轻微由 category 定，不由审查者说了算。

    **constraint_model** 这类实质项塞进 `advisories`（哪怕明写「会改变论文报出的不确定性」）
    本该是拦链的 must 项。校验若只作用在 `issues` 上、`advisories` 一个字都不查，等于开了
    一扇绕开拦截的侧门。
    """

    def _verdict(self, root, advisories):
        return {"schema_version": 2, "stage": "review", "input_digest": "d",
                "status": "APPROVED", "reason": "structured",
                "checks": checks_for(root, {}), "issues": [], "advisories": advisories}

    def test_substantive_advisory_is_rejected(self):
        root = make_root()
        out = enforce(root, "review", self._verdict(root, [
            {"id": "A-1", "category": "constraint_model",
             "evidence": "口径不确定性里混进了一个报告自己判定「违反 P4」的变体",
             "fix": "剔除该变体后重报不确定性"}]), STAGES)
        self.assertEqual(out["status"], "UNVERIFIED")
        self.assertEqual(out["reason"], "verdict_malformed")
        self.assertIn("A-1", out["issues"][0]["evidence"])

    def test_light_advisory_still_passes(self):
        """反向对照：真正的轻微项（措辞/版式/引用编号）必须留着 —— 别把口子焊死。"""
        root = make_root()
        out = enforce(root, "review", self._verdict(root, [
            {"id": "A-2", "category": "presentation",
             "evidence": "§11.7 仍写 R1–R13，而 §12 已新增 R14",
             "fix": "三处统一改 R1–R14",
             "why_not_blocking": "只改交叉引用编号，不改任何数值、方程或判据"},
            {"id": "A-3", "category": "claim",
             "evidence": "「严格相同」措辞过强，建议加一句披露",
             "fix": "改为「数值上与…一致」",
             "why_not_blocking": "只动一句归因措辞，结论与数值不变"}]), STAGES)
        self.assertEqual(out["status"], "APPROVED")

    def test_rubric_advisories_are_unaffected(self):
        """rubric 是这条通道的正当主人：它的 advisories 本来就该是 optional 那三类。"""
        root = make_root()
        ev = {"file": "request/problem.md", "quote": "相对2023年约±5%变化"}
        decision = {"schema_version": 2, "stage": "rubric", "input_digest": "d",
                    "status": "APPROVED", "reason": "structured",
                    "checks": [{"id": cid, "status": "passed", "reason": "checked",
                                "evidence": [ev]} for cid in REQUIRED["rubric"]],
                    "issues": [],
                    "advisories": [{"id": "R-1", "category": "presentation",
                                    "evidence": "图注编号可读性", "fix": "统一格式",
                                    "cost": "10 分钟"}]}
        out = enforce(root, "rubric", decision, STAGES)
        self.assertEqual(out["status"], "APPROVED")


class AdvisoryChannelTests(unittest.TestCase):
    """`issues` 是**拦链**通道，`advisories` 是**不拦链**通道。选错通道 = 白写。

      · **登记/自述类**塞进 `issues`（哪怕自己写着「本身不构成回退理由」）会被反洗白规则
        升成 must 拦链 —— 真正该拦的只有一条时，也白拖一轮；
      · 本门禁四个必查项**全部**在 `RESULT_CHECK_CATEGORY` 里 ⇒ `issues` 的 category 一律被
        反推成实质类 ⇒ `severity` 一律 hard ⇒ **写 soft/info 完全不起作用**。
    """

    def setUp(self):
        self.root = make_root()

    def _verdict(self, issues=(), advisories=()):
        return {"schema_version": 2, "stage": "review", "input_digest": "d",
                "status": "NEEDS_FIX", "reason": "structured",
                "checks": checks_for(self.root, {"model_assumptions": "failed"}),
                "issues": list(issues), "advisories": list(advisories)}

    _HARD = {"id": "R-1", "category": "constraint_model", "check_ids": ["model_assumptions"],
             "severity": "hard", "evidence": "e", "fix": "f", "recheck": "r"}

    def test_info_inside_issues_is_ignored_not_rejected(self):
        """`severity: info` 塞在 `issues` 里：**不判不符、也不起作用** —— 仍按 hard 拦链。

        刻意不在这里判 `verdict_malformed` 逼它挪去 `advisories`：那等于给 agent 一个
        「这条不影响交付」的自述式合法表达，而它可能判错，判错就少一道兜底。宁可白拖一轮，
        也不放过一条。（省这一轮靠 SKILL 里「登记/自述类走 advisories」的自觉。）
        """
        out = enforce(self.root, "review",
                      self._verdict(issues=[dict(self._HARD, severity="info")]), STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX", "info 不该被当成放行信号")
        self.assertEqual([i["severity"] for i in out["issues"]], ["hard"], "info 仍按 hard 拦链")

    def test_soft_inside_issues_is_still_allowed_but_becomes_hard(self):
        """反向护栏：`soft` 不判不符（它只在别的门禁可能作数），但本门禁仍算 hard —— 会拦链。"""
        out = enforce(self.root, "review",
                      self._verdict(issues=[dict(self._HARD, severity="soft")]), STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual([i["severity"] for i in out["issues"]], ["hard"])

    def test_advisory_without_why_not_blocking_is_rejected(self):
        """逼审查者为「不拦链」给出理由：说不出哪个数值/方程/判据不会变，它就是实质缺陷。"""
        out = enforce(self.root, "review", self._verdict(advisories=[
            {"id": "adv-1", "category": "presentation", "evidence": "e", "fix": "f"}]), STAGES)
        self.assertEqual(out["status"], "UNVERIFIED")
        self.assertIn("why_not_blocking", out["issues"][0]["evidence"])

    def test_advisory_with_a_blank_why_is_rejected(self):
        out = enforce(self.root, "review", self._verdict(advisories=[
            {"id": "adv-1", "category": "presentation", "evidence": "e", "fix": "f",
             "why_not_blocking": "   "}]), STAGES)
        self.assertEqual(out["status"], "UNVERIFIED")

    def test_a_complete_advisory_passes_and_does_not_block(self):
        """带齐 category + why_not_blocking 的文稿项：放行，且不出现在 issues 里。"""
        out = enforce(self.root, "review", self._verdict(
            issues=[self._HARD],
            advisories=[{"id": "adv-1", "category": "claim", "evidence": "§17 自述措辞",
                         "fix": "改述",
                         "why_not_blocking": "只动一句自述，不改任何数值、方程、判据或交付件"}]), STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual([i["id"] for i in out["issues"]], ["R-1"])
        self.assertEqual([a["id"] for a in out.get("advisories") or []], ["adv-1"])


class ReportWordingRouteTests(unittest.TestCase):
    """`report_wording`：**报告层**措辞建议的专用通道，路由回 `analysis`。

    为什么单开一个：`claim`→write、`presentation`→format、`diagram`→drawio 三条**都回不到
    analysis**，于是"建模报告某句措辞不成立"这类建议只能去 ⑧ 论文撰写绕一圈 —— 而 write
    不改编报告，那句错话就一直在报告里，下一轮门禁重新记一遍（同一句错话会被反复提）。
    """

    def setUp(self):
        self.root = make_root()

    def _verdict(self, advisories):
        return {"schema_version": 2, "stage": "review", "input_digest": "d",
                "status": "NEEDS_FIX", "reason": "structured",
                "checks": checks_for(self.root, {"model_assumptions": "failed"}),
                "issues": [{"id": "R-1", "category": "constraint_model",
                            "check_ids": ["model_assumptions"], "severity": "hard",
                            "evidence": "e", "fix": "f", "recheck": "r"}],
                "advisories": advisories}

    def test_report_wording_advisory_routes_to_analysis(self):
        out = enforce(self.root, "review", self._verdict([
            {"id": "adv-1", "category": "report_wording",
             "evidence": "§6 P2 那句等价性断言措辞不成立",
             "fix": "改为…", "why_not_blocking": "只改报告里一句话，不动数值与判据"}]), STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual([a["id"] for a in out.get("advisories") or []], ["adv-1"])
        self.assertEqual(cq.TARGETS["report_wording"], "analysis",
                         "必须回写那份报告的阶段 —— 否则 write 改不了报告，错话一直留着")

    def test_report_wording_does_not_open_a_whitewash_hole(self):
        """作为 **issue** 时它一样会被反推成实质类 —— 不会因为名字里有 wording 就放行。

        反推看的是 `check_ids`（哪些必查项 failed），跟 category 叫什么无关。
        review 四个必查项全在反推表里 ⇒ 任何 issue 都躲不过。
        """
        out = enforce(self.root, "review", {
            "schema_version": 2, "stage": "review", "input_digest": "d",
            "status": "NEEDS_FIX", "reason": "structured",
            "checks": checks_for(self.root, {"model_assumptions": "failed"}),
            "issues": [{"id": "R-1", "category": "report_wording",
                        "check_ids": ["model_assumptions"], "severity": "soft",
                        "evidence": "模型假设不成立", "fix": "f", "recheck": "r"}]}, STAGES)
        self.assertEqual(out["status"], "NEEDS_FIX")
        self.assertEqual([i["severity"] for i in out["issues"]], ["hard"],
                         "填成 report_wording 也照样按实质类拦链")
        self.assertEqual(out["target"], "analysis")

    def test_a_substantive_category_cannot_ride_in_advisories(self):
        """反向护栏：实质类仍然进不了 advisories —— 这条守卫没被新类别撑开。"""
        out = enforce(self.root, "review", self._verdict([
            {"id": "adv-9", "category": "constraint_model",
             "evidence": "模型约束写错", "fix": "f", "why_not_blocking": "影响不大"}]), STAGES)
        self.assertEqual(out["status"], "UNVERIFIED")
        self.assertIn("adv-9", out["issues"][0]["evidence"])


class VerifyRequiredChecksPinnedTest(unittest.TestCase):
    def test_verify_required_checks_are_pinned(self):
        """⑮ 的必查项被删/改回旧列表时，不能因为用例现取 REQUIRED 而假绿。"""
        self.assertEqual(set(REQUIRED["verify"]), {
            "narrative_consistency",
            "figure_coverage", "content_coverage"})


if __name__ == "__main__":
    unittest.main()
