# -*- coding: utf-8 -*-
"""实现保真契约的结构/覆盖/指纹校验。

这些用例只测**机制**：契约是否覆盖、锚点是否还指得到、代码/证据/审计是否同一版、
⑤ 的 FAIL 能不能正确路由。数学本身是否成立由 ④/⑤ 的探针负责，不在这里假装证明。
"""
import asyncio
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "lib" / "web"))

import implementation_contract as impl  # noqa: E402

QUOTE = r"A\Sigma_S A^\top=\Sigma_t"


def _write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_root():
    root = Path(tempfile.mkdtemp())
    (root / "reports").mkdir()
    (root / "code").mkdir()
    _write(root / "reports" / "ANALYSIS_MODELING_REPORT.md",
           "# 建模报告\n\n## Q3\n\n" + QUOTE + "\n")
    _write(root / "code" / "q3.py",
           "def gaussian_ot(sigma_s, sigma_t):\n"
           "    return sigma_s\n")
    _write(root / "code" / "verify_implementation.py",
           "print('probe placeholder')\n")
    _write(root / "_tmp" / "audit_q3.py", "print('independent probe')\n")
    contract = {
        "schema_version": 1,
        "entries": [{
            "id": "Q3-OT-MAP",
            "problem": "Q3",
            "label": "高斯 OT 映射",
            "statement": "T(z)=mu_t+A(z-mu_S)，A 由目标协方差定义",
            "invariant": QUOTE,
            "check_kind": "identity",
            "tolerance": 1e-8,
            "model_anchor": {
                "file": "reports/ANALYSIS_MODELING_REPORT.md",
                "quote": QUOTE,
            },
        }],
    }
    _write(root / "reports" / "IMPLEMENTATION_CONTRACT.json",
           json.dumps(contract, ensure_ascii=False, indent=2))
    fp = impl.code_fingerprint(root)
    evidence = {
        "schema_version": 1,
        "stage": "code",
        "code_fingerprint": fp,
        "entries": {
            "Q3-OT-MAP": {
                "code_anchor": {"file": "code/q3.py", "symbol": "gaussian_ot"},
                "probe": "code/verify_implementation.py",
                "passed": True,
                "evidence": "code/verify_implementation.py: ||A Sigma_S A^T - Sigma_t||=1.1e-13",
                "tolerance": 1e-8,
            }
        },
    }
    _write(root / "reports" / "IMPLEMENTATION_EVIDENCE.json",
           json.dumps(evidence, ensure_ascii=False, indent=2))
    audit = {
        "schema_version": 1,
        "stage": "audit",
        "code_fingerprint": fp,
        "entries": {
            "Q3-OT-MAP": {
                "verdict": "PASS",
                "independent_probe": "_tmp/audit_q3.py",
                "evidence": "_tmp/audit_q3.py: 独立重算 ||A Sigma_S A^T - Sigma_t||=2.0e-13",
                "target": "none",
            }
        },
    }
    _write(root / "reports" / "IMPLEMENTATION_AUDIT.json",
           json.dumps(audit, ensure_ascii=False, indent=2))
    _write(root / "reports" / "MATH_PROOF_REPORT.md",
           "# 数学论证\n\n## 实现契约对照\n| 契约项 | 论文位置 | ⑤ 认证 | 判定 |\n"
           "|---|---|---|---|\n| Q3-OT-MAP | 6.2 式(3) | PASS | OK |\n\n"
           "## 整题门禁裁决：APPROVED\n")
    return root


class ImplementationContractTests(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)

    def _code_runner(self, *, checked=True):
        from test_workflow import load_server

        if checked:
            _write(self.root / impl.ENABLED_REL, "{}")
        s = load_server(self.root)
        stage = s.STAGES[s.STAGE_IDX["code"]]
        calls = []
        async def runner(prompt, sid, cap=None):
            calls.append(sid)
            if sid != "code":
                raise AssertionError(f"不应执行下游阶段 {sid}")
            _write(self.root / "reports/RESULTS_REPORT.md", "已生成结果 " * 50)
            return 0, "", False

        s._call = runner
        return s, stage, calls

    def _code_check_events(self):
        path = self.root / "runtime/quality/events.jsonl"
        return [event for event in map(json.loads, path.read_text(encoding="utf-8").splitlines())
                if event.get("reason") == "implementation_code_check"]

    def test_code_completion_blocks_invalid_existing_contract_before_audit(self):
        s, stage, calls = self._code_runner()
        _write(self.root / impl.CONTRACT_REL, '{"schema_version": 1, "entries": []}')
        s._prepare_workspace = lambda: None
        s.state["start_index"] = s.STAGE_IDX["code"]
        asyncio.run(s.run_all())
        self.assertEqual(calls, ["code"])
        self.assertTrue(s._artifact_ok(stage), "测试必须有存在性检查认可的产物")
        self.assertNotIn("code", s._receipt_store().records)
        self.assertEqual(s.state["pending"]["stage"], "code")
        self.assertEqual(s.state["pending"]["issues"][0]["id"], "implementation_code_check")
        self.assertEqual([e["status"] for e in self._code_check_events()], ["FAIL"])

    def test_code_completion_records_checked_versions_and_reuses_results(self):
        s, stage, calls = self._code_runner()
        self.assertEqual(asyncio.run(s.run_stage(stage)), "ok")
        self.assertIn("code", s._receipt_store().records)
        receipt, = self._code_check_events()
        self.assertEqual(receipt["status"], "PASS")
        self.assertEqual(receipt["versions"], {
            "code_fingerprint": impl.code_fingerprint(self.root),
            "contract_sha256": hashlib.sha256((self.root / impl.CONTRACT_REL).read_bytes()).hexdigest(),
            "evidence_sha256": hashlib.sha256((self.root / impl.EVIDENCE_REL).read_bytes()).hexdigest(),
        })
        self.assertEqual(asyncio.run(s.run_stage(stage)), "ok")
        self.assertEqual(calls, ["code"], "复用不能再次调用求解阶段")

    def test_code_completion_keeps_legacy_workspace_without_contract(self):
        s, stage, calls = self._code_runner(checked=False)
        (self.root / impl.CONTRACT_REL).unlink()
        (self.root / impl.EVIDENCE_REL).unlink()
        self.assertEqual(asyncio.run(s.run_stage(stage)), "ok")
        self.assertEqual(calls, ["code"])
        self.assertEqual(self._code_check_events(), [])

    def test_valid_contract_passes_all_stages(self):
        for stage in ("code", "audit", "mathproof", "mathproof-final"):
            self.assertEqual(impl.validate(self.root, stage), [], stage)
        self.assertIsNone(impl.audit_floor(self.root))
        self.assertIsNone(impl.mathproof_floor(self.root))

    def test_missing_contract_is_a_missing_deliverable(self):
        (self.root / "reports" / "IMPLEMENTATION_CONTRACT.json").unlink()
        problems = impl.validate(self.root, "code")
        self.assertTrue(any("IMPLEMENTATION_CONTRACT.json" in p for p in problems), problems)
        # 老工作区没有契约时机械地板不启用，避免把历史题整链打红。
        self.assertIsNone(impl.audit_floor(self.root))
        self.assertIsNone(impl.mathproof_floor(self.root))

    def test_switch_turns_missing_contract_into_a_code_rollback(self):
        _write(self.root / "config" / "implementation_contract.json", "{}")
        (self.root / "reports" / "IMPLEMENTATION_CONTRACT.json").unlink()
        decision = impl.audit_floor(self.root)
        self.assertEqual(decision["status"], "NEEDS_FIX")
        self.assertEqual(decision["target"], "code")

    def test_anchor_quote_must_still_exist_in_model_report(self):
        report = self.root / "reports" / "ANALYSIS_MODELING_REPORT.md"
        report.write_text("# 建模报告（已改写，锚点失效）\n", encoding="utf-8")
        problems = impl.validate(self.root, "code")
        self.assertTrue(any("model_anchor.quote" in p for p in problems), problems)

    def test_code_anchor_must_point_to_a_real_symbol(self):
        path = self.root / "reports" / "IMPLEMENTATION_EVIDENCE.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["entries"]["Q3-OT-MAP"]["code_anchor"]["symbol"] = "no_such_function"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        problems = impl.validate(self.root, "code")
        self.assertTrue(any("code_anchor.symbol" in p for p in problems), problems)

    def test_evidence_must_cover_every_contract_entry(self):
        contract_path = self.root / "reports" / "IMPLEMENTATION_CONTRACT.json"
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        entry = dict(contract["entries"][0])
        entry["id"] = "Q3-OT-MAP-2"
        contract["entries"].append(entry)
        contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
        problems = impl.validate(self.root, "code")
        self.assertTrue(any("漏了这些契约项" in p and "Q3-OT-MAP-2" in p
                            for p in problems), problems)

    def test_code_fingerprint_mismatch_invalidates_evidence(self):
        _write(self.root / "code" / "q3.py",
               "def gaussian_ot(sigma_s, sigma_t):\n"
               "    return sigma_s  # changed after evidence\n")
        problems = impl.validate(self.root, "code")
        self.assertTrue(any("code_fingerprint" in p and "不一致" in p
                            for p in problems), problems)

    def test_audit_fail_routes_to_code_and_is_not_structural(self):
        path = self.root / "reports" / "IMPLEMENTATION_AUDIT.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["entries"]["Q3-OT-MAP"].update(
            {"verdict": "FAIL", "target": "code",
             "evidence": "_tmp/audit_q3.py: 代码返回源基映射，选中的 3 元集不是最小 AggRank"})
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        problems = impl.validate(self.root, "audit")
        self.assertTrue(any(p.startswith("[FINDING]") for p in problems), problems)
        self.assertEqual(impl.structural_issues(self.root, "audit"), [])
        self.assertEqual(len(impl.findings(self.root)), 1)
        decision = impl.audit_floor(self.root)
        self.assertEqual(decision["status"], "NEEDS_FIX")
        self.assertEqual(decision["target"], "code")
        self.assertEqual(decision["issues"][0]["category"], "implementation")

    def test_audit_fail_on_design_routes_to_analysis(self):
        path = self.root / "reports" / "IMPLEMENTATION_AUDIT.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["entries"]["Q3-OT-MAP"].update(
            {"verdict": "FAIL", "target": "analysis",
             "evidence": "reports/ANALYSIS_MODELING_REPORT.md: 目标协方差公式本身写错"})
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        decision = impl.audit_floor(self.root)
        self.assertEqual(decision["status"], "NEEDS_FIX")
        self.assertEqual(decision["target"], "analysis")
        self.assertEqual(decision["issues"][0]["category"], "task_interpretation")

    def test_missing_audit_is_unverified_not_a_code_rollback(self):
        (self.root / "reports" / "IMPLEMENTATION_AUDIT.json").unlink()
        decision = impl.audit_floor(self.root)
        self.assertEqual(decision["status"], "UNVERIFIED")
        self.assertEqual(decision["reason"], "implementation_audit_missing")
        # ⑩ 的机械地板不因“审计缺失”直接回 ④ —— 可能是 ⑤ 被人工豁免，交给 ⑩ 的 SKILL 判。
        self.assertIsNone(impl.mathproof_floor(self.root))

    def test_unreadable_audit_is_unverified_not_a_code_rollback(self):
        (self.root / "reports" / "IMPLEMENTATION_AUDIT.json").write_text(
            "{not json", encoding="utf-8")
        decision = impl.audit_floor(self.root)
        self.assertEqual(decision["status"], "UNVERIFIED")
        self.assertEqual(decision["reason"], "implementation_audit_unreadable")

    def test_mathproof_cert_check_does_not_require_its_own_report_table(self):
        """⑩ 开工前先验 ⑤ 认证；此时它自己的对照表还没写，不能因此判认证失败。"""
        _write(self.root / "reports" / "MATH_PROOF_REPORT.md", "# 骨架（未填）\n")
        self.assertEqual(impl.validate(self.root, "mathproof"), [])
        self.assertTrue(any("「实现契约对照」表没有逐条登记" in p
                            for p in impl.validate(self.root, "mathproof-final")))

    def test_mathproof_requires_each_contract_id_in_its_report(self):
        _write(self.root / "reports" / "MATH_PROOF_REPORT.md",
               "# 数学论证\n\n没有逐条登记\n")
        problems = impl.validate(self.root, "mathproof-final")
        self.assertTrue(any("「实现契约对照」表没有逐条登记" in p and "Q3-OT-MAP" in p
                            for p in problems), problems)

    def test_mathproof_floor_asks_for_a_report_retry_when_rows_are_missing(self):
        _write(self.root / "reports" / "MATH_PROOF_REPORT.md",
               "# 数学论证\n\n只有一句“与代码一致”。\n")
        decision = impl.mathproof_floor(self.root)
        self.assertEqual(decision["status"], "UNVERIFIED")
        self.assertEqual(decision["reason"], "mathproof_contract_rows_missing")

    def _compare_paper_rule(self, rows, final, *, other_sections=""):
        _write(self.root / "reports" / "MATH_PROOF_REPORT.md",
               "# 数学论证\n\n## 实现契约对照（论文与认证）\n"
               "| 契约 id | 论文位置 | 论文表达 | ⑤ 认证 | 判定 |\n"
               "| :--- | --- | --- | --- | --- |\n" + "\n".join(rows) + "\n\n"
               + other_sections + f"\n## 整题门禁裁决：{final}\n")
        issues = []
        impl._check_mathproof(self.root, {"Q2-RULE": {}}, issues)
        return issues

    def test_wrong_direction_cannot_be_reported_as_pass(self):
        rows = ["| Q2-RULE | 5.2 | 按平均秩选最大的三项 | PASS | NEED_REPAIR |"]
        self.assertTrue(any("整题裁决却写成通过" in issue
                            for issue in self._compare_paper_rule(rows, "APPROVED")))
        self.assertEqual(self._compare_paper_rule(rows, "REVISE_HARD"), [])

    def test_paper_only_penalty_cannot_invent_a_contract_id(self):
        first = "| Q2-RULE | 5.2 | 用绝对偏差评价候选 | PASS | OK |"
        invented = "| L2-PENALTY | 5.3 | 加二次罚项 | PASS | OK |"
        problems = self._compare_paper_rule([first, invented], "APPROVED")
        self.assertTrue(any("未登记的契约 id" in issue and "L2-PENALTY" in issue
                            for issue in problems))
        negative = "## 论文侧回查\n发现认证未包含二次罚项，按真实计算规则修正正文。\n"
        self.assertEqual(self._compare_paper_rule([first], "REVISE_HARD", other_sections=negative), [])

    def test_plain_text_selection_rule_is_a_valid_comparison(self):
        row = "| `Q2-RULE` | 5.2 | 按平均秩从小到大选前三项，并列按候选编号 | PASS | OK |"
        self.assertEqual(self._compare_paper_rule([row], "APPROVED"), [])

    def test_repeated_id_or_id_only_in_another_table_fails_coverage(self):
        row = "| Q2-RULE | 5.2 | 使用认证规则 | PASS | OK |"
        self.assertTrue(any("重复的契约 id" in issue
                            for issue in self._compare_paper_rule([row, row], "APPROVED")))
        unrelated = "## 另一张表\n| 契约 id | 判定 |\n|---|---|\n| Q2-RULE | OK |\n"
        self.assertTrue(any("没有逐条登记" in issue and "Q2-RULE" in issue
                            for issue in self._compare_paper_rule([], "APPROVED", other_sections=unrelated)))

    def test_mathproof_floor_blocks_stale_certification(self):
        _write(self.root / "code" / "q3.py",
               "def gaussian_ot(sigma_s, sigma_t):\n"
               "    return sigma_t  # changed after ⑤\n")
        decision = impl.mathproof_floor(self.root)
        self.assertEqual(decision["status"], "NEEDS_FIX")
        self.assertEqual(decision["target"], "audit")
        self.assertIn("认证后改过", decision["issues"][0]["evidence"])

    def test_mathproof_floor_does_not_back_unpassed_audit(self):
        path = self.root / "reports" / "IMPLEMENTATION_AUDIT.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["entries"]["Q3-OT-MAP"].update(
            {"verdict": "FAIL", "target": "code",
             "evidence": "_tmp/audit_q3.py: 残差 9.29，远超容差 1e-8"})
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        decision = impl.mathproof_floor(self.root)
        self.assertEqual(decision["status"], "NEEDS_FIX")
        self.assertEqual(decision["target"], "code")

    def test_audit_must_not_reuse_the_code_authors_probe(self):
        path = self.root / "reports" / "IMPLEMENTATION_AUDIT.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["entries"]["Q3-OT-MAP"]["independent_probe"] = "code/verify_implementation.py"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        problems = impl.validate(self.root, "audit")
        self.assertTrue(any("同一个文件" in p for p in problems), problems)

    def test_audit_can_report_a_contract_gap(self):
        path = self.root / "reports" / "IMPLEMENTATION_AUDIT.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["gaps"] = [{"id": "Q2-TOP3-MIN",
                         "evidence": "reports/ANALYSIS_MODELING_REPORT.md §5.1 的最小 AggRank 规则未进契约",
                         "target": "code"}]
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.assertTrue(any("漏登记" in p for p in impl.validate(self.root, "audit")))
        decision = impl.audit_floor(self.root)
        self.assertEqual(decision["status"], "NEEDS_FIX")
        self.assertEqual(decision["target"], "code")
        # 面板/HIL 要能逐条显示，不能只剩“去 IMPLEMENTATION_AUDIT.json 里看”一句。
        detail = decision["issues"][0]["details"][0]
        self.assertEqual(detail["id"], "Q2-TOP3-MIN")
        self.assertEqual(detail["kind"], "GAP")
        self.assertIn("不改代码", detail["fix"])
        self.assertIn("最小 AggRank", decision["issues"][0]["evidence"])

    def test_evidence_self_fail_cannot_be_covered_by_a_pass_audit(self):
        """④ 自检明确 passed=false 时，⑤ 写 PASS 也不能把这条盖过去。"""
        path = self.root / "reports" / "IMPLEMENTATION_EVIDENCE.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["entries"]["Q3-OT-MAP"]["passed"] = False
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        decision = impl.audit_floor(self.root)
        self.assertEqual(decision["status"], "NEEDS_FIX")
        self.assertEqual(decision["target"], "code")

    def test_cli_returns_zero_on_a_valid_contract(self):
        import subprocess
        proc = subprocess.run(
            [sys.executable, str(PROJECT / "lib" / "web" / "check_implementation_contract.py"),
             "--root", str(self.root), "--stage", "audit"],
            capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_finding_does_not_hide_behind_a_pass_report(self):
        """⑤ 审计 FAIL 时，即使报告正文写 PASS，机械地板也不能放行。"""
        path = self.root / "reports" / "IMPLEMENTATION_AUDIT.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["entries"]["Q3-OT-MAP"].update(
            {"verdict": "UNVERIFIED", "target": "code",
             "evidence": "_tmp/audit_q3.py: 未能复算，缺输入"})
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(impl.audit_floor(self.root)["status"], "NEEDS_FIX")

    def test_threshold_backsub_catches_infeasible_recommendation(self):
        path = self.root / "reports" / "IMPLEMENTATION_CONTRACT.json"
        contract = json.loads(path.read_text(encoding="utf-8"))
        _write(self.root / "results" / "rec.json", json.dumps({"G": {"value": 0.70, "unit": "1"}}))
        contract["entries"].append({
            "id": "Q1-THRESH-BACKSUB",
            "problem": "Q1",
            "label": "推荐门槛回代约束",
            "statement": "推荐阈值 G 必须满足 0.63 - G >= 0",
            "invariant": "0.63 - G >= 0",
            "check_kind": "threshold_backsub",
            "tolerance": 1e-6,
            "model_anchor": {"file": "reports/ANALYSIS_MODELING_REPORT.md", "quote": QUOTE},
            "backsub_spec": {
                "params": {"G": {"artifact": "results/rec.json", "pointer": "/G"}},
                "constraints": [{"id": "C1", "expression": "0.63 - G", "relation": ">=", "rhs": 0.0}],
            },
        })
        path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
        issues = impl.validate(self.root, "code")
        self.assertTrue(any("[FINDING] Q1-THRESH-BACKSUB" in x and "C1" in x for x in issues), issues)

        _write(self.root / "results" / "rec.json", json.dumps({"G": {"value": 0.60, "unit": "1"}}))
        issues2 = impl.validate(self.root, "code")
        self.assertFalse(any("[FINDING] Q1-THRESH-BACKSUB" in x for x in issues2), issues2)

    def test_ranking_consistency_catches_reversed_reported_order(self):
        path = self.root / "reports" / "IMPLEMENTATION_CONTRACT.json"
        contract = json.loads(path.read_text(encoding="utf-8"))
        contract["entries"].append({
            "id": "Q2-RANK-ORDER",
            "problem": "Q2",
            "label": "实体排序方向一致性",
            "statement": "降序排列必须与评分一致",
            "invariant": "score[i] >= score[i+1]",
            "check_kind": "ranking_consistency",
            "tolerance": 0.0,
            "model_anchor": {"file": "reports/ANALYSIS_MODELING_REPORT.md", "quote": QUOTE},
            "ranking_spec": {
                "direction": "desc",
                "scores": {"A": 0.91, "B": 0.72, "C": 0.45},
                "reported_order": ["C", "B", "A"],
            },
        })
        path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
        issues = impl.validate(self.root, "code")
        self.assertTrue(any("[FINDING] Q2-RANK-ORDER" in x and "排序一致性失败" in x for x in issues), issues)

        contract["entries"][-1]["ranking_spec"]["reported_order"] = ["A", "B", "C"]
        path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
        issues2 = impl.validate(self.root, "code")
        self.assertFalse(any("[FINDING] Q2-RANK-ORDER" in x for x in issues2), issues2)


if __name__ == "__main__":
    unittest.main()
