# -*- coding: utf-8 -*-
"""5-Zone decoupling (Z1-Z5), Z1 Exit Seal, Arbitrator 3-way triage, and Global Project Assistant tests."""
import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "regression"))

import lib.web.arbitrator as arbitrator
import lib.web.assistant as assistant
import lib.web.content_quality as cq
from test_workflow import load_server


def _make_workspace(tmp_dir: str) -> Path:
    root = Path(tmp_dir)
    (root / "request").mkdir(parents=True, exist_ok=True)
    (root / "reports").mkdir(parents=True, exist_ok=True)
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "request" / "problem.md").write_text("相对2023年约±5%变化", encoding="utf-8")
    return root


class FiveZoneBoundaryTests(unittest.TestCase):
    def test_zone_partition_covers_all_17_stages_cleanly(self):
        s = load_server(Path(tempfile.mkdtemp()))
        all_stage_ids = [st["id"] for st in s.STAGES]
        zoned_ids = [sid for _zid, _label, sids in cq.ZONES for sid in sids]
        self.assertEqual(zoned_ids, all_stage_ids)
        self.assertEqual(len(cq.ZONES), 5)
        self.assertEqual(cq.stage_zone("analysis"), "Z1")
        self.assertEqual(cq.stage_zone("drawio"), "Z2")
        self.assertEqual(cq.stage_zone("mathproof"), "Z3")
        self.assertEqual(cq.stage_zone("cross"), "Z4")
        self.assertEqual(cq.stage_zone("verify"), "Z5")

    def test_exhaustive_post_z1_gate_matrix_never_recommends_cross_zone_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_workspace(tmp)
            order = [sid for _z, _l, sids in cq.ZONES for sid in sids]
            anchor = {"file": "request/problem.md", "quote": "相对2023年约±5%变化"}
            for gate in ("mathproof", "cross", "verify", "rubric"):
                req_checks = cq.REQUIRED[gate]
                for cid in req_checks:
                    for cat in cq.TARGETS:
                        if gate == "mathproof" and cat not in cq.MATH_PROOF_CATEGORIES:
                            continue
                        issue = {
                            "id": "T-1",
                            "category": cat,
                            "check_ids": [cid],
                            "severity": "hard",
                            "evidence": "e",
                            "fix": "f",
                            "recheck": "r",
                        }
                        if gate == "rubric":
                            issue["tier"] = "must"
                            issue["basis"] = [anchor]
                        dec = {
                            "schema_version": 2,
                            "stage": gate,
                            "input_digest": "d",
                            "reason": "structured",
                            "status": "FAIL",
                            "checks": [
                                {
                                    "id": c,
                                    "status": "failed" if c == cid else "passed",
                                    "reason": "ok",
                                    "evidence": [anchor],
                                }
                                for c in req_checks
                            ],
                            "issues": [issue],
                        }
                        out = cq.enforce(root, gate, dec, order)
                        tgt = out.get("target")
                        if tgt:
                            self.assertFalse(
                                cq.is_cross_zone_backward(gate, tgt),
                                f"gate={gate} check={cid} cat={cat} leaked cross-zone target={tgt}",
                            )

    def test_z1_exit_seal_blocks_drawio_when_task_contract_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_workspace(tmp)
            (root / "config" / "content_quality.json").write_text("{}", encoding="utf-8")
            (root / "reports" / "TASK_CONTRACT.json").write_text('{"schema_version": 2}', encoding="utf-8")
            s = load_server(root)
            seal = s._prefigure_input_floor()
            self.assertIsNotNone(seal)
            self.assertTrue(seal.get("z1_exit_seal"))
            self.assertEqual(seal.get("reason"), "task_contract_failed")
            self.assertEqual(seal.get("target"), "analysis")

    def test_verify_to_fix_is_strictly_capped_at_one_round(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_workspace(tmp)
            s = load_server(root)
            self.assertEqual(s.VERIFY_FIX_MAX_ROUNDS, 1)
            self.assertEqual(s._fix_max_rounds("verify"), 1)
            self.assertEqual(s._fix_max_rounds("rubric"), s.RUBRIC_FIX_MAX_ROUNDS)

    def test_generalized_handback_zone_guard_holds_cross_zone_handback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_workspace(tmp)
            s = load_server(root)
            cross_stage = next(st for st in s.STAGES if st["id"] == "cross")
            code_idx = s.STAGE_IDX["code"]
            pending = s._build_pending(
                cross_stage, "failure", "blocked", "cross handback",
                handback=code_idx,
                decision={"status": "FAIL", "reason": "handback", "issues": []},
            )
            self.assertTrue(pending.get("hold_for_user"))
            self.assertTrue(pending.get("prior_gate_miss"))
            self.assertEqual(pending.get("prior_gate_miss_target"), "code")
            self.assertEqual(pending.get("prior_gate_miss_zone"), "Z1")
            self.assertIsNone(pending.get("recommended"))
            self.assertIsNone(s._autopilot_decision(pending))


class ArbitratorAndAutopilotTests(unittest.TestCase):
    def test_parse_arbitration_rejects_cross_zone_local_target(self):
        raw = json.dumps({
            "verdict": "LOCAL_REPAIR",
            "is_redline": False,
            "local_target": "code",
            "repair_hint": "回 ④ 重算",
            "rationale": "尝试跨域",
        }, ensure_ascii=False)
        res = arbitrator.parse_arbitration_response(raw, "verify")
        self.assertEqual(res["verdict"], "ESCALATE_HUMAN")
        self.assertTrue(res["is_redline"])
        self.assertIsNone(res["local_target"])

    def test_parse_arbitration_handles_malformed_json(self):
        res = arbitrator.parse_arbitration_response("not json", "cross")
        self.assertEqual(res["verdict"], "ESCALATE_HUMAN")
        self.assertTrue(res["is_redline"])

    def test_autopilot_triage_dismiss_false_positive_resumes_next_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_workspace(tmp)
            s = load_server(root)
            cross_stage = next(st for st in s.STAGES if st["id"] == "cross")
            s.state["autopilot"] = True
            s.state["pending"] = s._build_pending(
                cross_stage, "failure", "blocked", "prior_gate_miss_requires_human",
                decision={
                    "status": "FAIL",
                    "reason": "prior_gate_miss_requires_human",
                    "hold_for_user": True,
                    "prior_gate_miss": True,
                    "prior_gate_miss_target": "code",
                    "prior_gate_miss_zone": "Z1",
                    "issues": [{"id": "C1", "severity": "hard", "evidence": "e", "fix": "f"}],
                },
            )
            fake_llm = lambda _prompt: json.dumps({
                "verdict": "DISMISS_FALSE_POSITIVE",
                "is_redline": False,
                "local_target": None,
                "repair_hint": "",
                "rationale": "上游 ⑤ 已认证通过，本条属下游误判。",
            }, ensure_ascii=False)
            with patch.object(s, "_call_readonly_claude", side_effect=fake_llm), \
                 patch.object(s, "_start_chain") as mock_start:
                asyncio.run(s._autopilot_fire())
                mock_start.assert_called_once()
            self.assertIsNone(s.state.get("pending"))
            self.assertIn("cross", s._load_waivers())
            self.assertEqual(s.state["start_index"], s.STAGE_IDX["rubric"])

    def test_autopilot_triage_local_repair_routes_to_fix(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_workspace(tmp)
            s = load_server(root)
            cross_stage = next(st for st in s.STAGES if st["id"] == "cross")
            s.state["autopilot"] = True
            s.state["pending"] = s._build_pending(
                cross_stage, "failure", "blocked", "prior_gate_miss_requires_human",
                decision={
                    "status": "FAIL",
                    "reason": "prior_gate_miss_requires_human",
                    "hold_for_user": True,
                    "prior_gate_miss": True,
                    "prior_gate_miss_target": "code",
                    "prior_gate_miss_zone": "Z1",
                    "issues": [{"id": "C2", "severity": "hard", "evidence": "e", "fix": "f"}],
                },
            )
            fake_llm = lambda _prompt: json.dumps({
                "verdict": "LOCAL_REPAIR",
                "is_redline": False,
                "local_target": "fix",
                "repair_hint": "按 registry 数值更新表 2 引用",
                "rationale": "上游事实源正确，仅论文引用偏差。",
            }, ensure_ascii=False)
            with patch.object(s, "_call_readonly_claude", side_effect=fake_llm), \
                 patch.object(s, "_start_chain") as mock_start:
                asyncio.run(s._autopilot_fire())
                mock_start.assert_called_once()
            self.assertEqual(s.state.get("fix_loop_return"), "cross")
            self.assertEqual(s.state["start_index"], s.STAGE_IDX["fix"])

    def test_autopilot_triage_escalate_redline_halts_for_human(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_workspace(tmp)
            s = load_server(root)
            verify_stage = next(st for st in s.STAGES if st["id"] == "verify")
            s.state["autopilot"] = True
            s.state["pending"] = s._build_pending(
                verify_stage, "failure", "blocked", "prior_gate_miss_requires_human",
                decision={
                    "status": "FAIL",
                    "reason": "prior_gate_miss_requires_human",
                    "hold_for_user": True,
                    "prior_gate_miss": True,
                    "prior_gate_miss_target": "code",
                    "prior_gate_miss_zone": "Z1",
                    "issues": [{"id": "V9", "severity": "hard", "evidence": "e", "fix": "f"}],
                },
            )
            fake_llm = lambda _prompt: json.dumps({
                "verdict": "ESCALATE_HUMAN",
                "is_redline": True,
                "local_target": None,
                "repair_hint": "",
                "rationale": "上游结果违反物理守恒，属硬红线。",
            }, ensure_ascii=False)
            with patch.object(s, "_call_readonly_claude", side_effect=fake_llm), \
                 patch.object(s, "_start_chain") as mock_start:
                asyncio.run(s._autopilot_fire())
                mock_start.assert_not_called()
            self.assertIsNotNone(s.state.get("pending"))
            self.assertEqual(s.state["pending"]["arbitration"]["verdict"], "ESCALATE_HUMAN")


class AssistantAndUITests(unittest.TestCase):
    def test_assistant_snippet_sandboxing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_workspace(tmp)
            (root / ".env").write_text("SECRET=1", encoding="utf-8")
            (root / "README.md").write_text("readme", encoding="utf-8")
            (root / "reports" / "SUMMARY.md").write_text("ok summary", encoding="utf-8")
            self.assertIsNone(assistant.read_project_snippet(root, ".env"))
            self.assertIsNone(assistant.read_project_snippet(root, "README.md"))
            self.assertIsNone(assistant.read_project_snippet(root, "../outside.txt"))
            self.assertEqual(assistant.read_project_snippet(root, "reports/SUMMARY.md"), "ok summary")

    def test_assistant_action_whitelist_blocks_cross_zone_rollback(self):
        pending = {"stage": "verify", "actions": ["retry", "rollback"]}
        raw = [
            {"type": "open_board", "label": "看看板"},
            {"type": "decision", "action": "rollback", "stage": "code", "label": "回④"},
            {"type": "decision", "action": "dismiss", "label": "驳回"},
            {"type": "unknown_exec", "cmd": "rm -rf"},
        ]
        safe = assistant.sanitize_actions(raw, pending)
        self.assertEqual([a["type"] for a in safe], ["open_board", "decision"])
        self.assertEqual(safe[1]["action"], "dismiss")

    def test_assistant_endpoints_and_ui_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_workspace(tmp)
            s = load_server(root)
            snap = asyncio.run(s.assistant_snapshot())
            self.assertEqual(len(snap["zones"]), 5)
            fake_llm = lambda _p: '当前状态正常。\n```json-actions\n[{"type":"open_board","label":"打开看板"}]\n```'
            with patch.object(s, "_call_readonly_claude", side_effect=fake_llm):
                res = asyncio.run(s.assistant_chat(s.AssistantChatReq(message="现在怎么样？")))
            self.assertTrue(res["ok"])
            self.assertEqual(res["reply"], "当前状态正常。")
            self.assertEqual(res["actions"][0]["type"], "open_board")

        html = (PROJECT / "lib/web/static/index.html").read_text(encoding="utf-8")
        self.assertIn('<button data-v="board">门禁看板<span id="board_badge"></span></button>', html)
        self.assertNotIn("📋 门禁看板", html)
        self.assertIn('id="assist_btn"', html)
        self.assertIn('id="assist_drawer"', html)
        self.assertIn('id="assist_ctx"', html)
        self.assertIn('id="assist_clear"', html)
        self.assertIn('_assistSummary', html)
        self.assertIn('/api/assistant/chat', html)
        self.assertIn('/api/arbitrate', html)

    def test_assistant_does_not_compact_under_half_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_workspace(tmp)
            s = load_server(root)
            st = s.state2dict()
            bd = s._build_kanban_board()
            calls = []

            def fake_llm(prompt):
                calls.append(prompt)
                return "目前一切正常。"

            res = assistant.ask_assistant(
                root,
                "进度如何？",
                [{"role": "user", "content": "你好"}, {"role": "assistant", "content": "你好！"}],
                st,
                bd,
                context_budget_tokens=16000,
                call_llm=fake_llm,
            )
            self.assertTrue(res["ok"])
            self.assertFalse(res["compacted"])
            self.assertEqual(len(calls), 1)
            self.assertEqual(len(res["history"]), 4)
            self.assertLess(res["context"]["ratio"], 0.50)

    def test_assistant_auto_compacts_when_context_exceeds_half_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_workspace(tmp)
            s = load_server(root)
            st = s.state2dict()
            bd = s._build_kanban_board()
            long_hist = [
                {"role": "user" if i % 2 == 0 else "assistant", "content": f"第{i}轮讨论：" + ("详细记录" * 60)}
                for i in range(8)
            ]
            seen_prompts = []

            def fake_llm(prompt):
                seen_prompts.append(prompt)
                if "待压缩对话" in prompt:
                    return "已确认Z1-Z3完成，当前聚焦Z4一致性。"
                return "收到，已基于压缩记忆继续解答。"

            res = assistant.ask_assistant(
                root,
                "总结一下当前状态",
                long_hist,
                st,
                bd,
                context_budget_tokens=1600,
                call_llm=fake_llm,
            )
            self.assertTrue(res["ok"])
            self.assertTrue(res["compacted"])
            self.assertTrue(res["context"]["compacted"])
            self.assertIn("已确认Z1-Z3完成", res["summary"])
            # 保留最近 RECENT_TURNS_KEEP (4) 轮 + 本轮 user/assistant (2) = 6
            self.assertEqual(len(res["history"]), assistant.RECENT_TURNS_KEEP + 2)
            self.assertEqual(len(seen_prompts), 2)

            # 验证摘要调用抛异常时自动降级为抽取式压缩
            def flaky_llm(prompt):
                if "待压缩对话" in prompt:
                    raise RuntimeError("summarizer timeout")
                return "降级压缩后正常回答。"

            res2 = assistant.ask_assistant(
                root,
                "继续",
                long_hist,
                st,
                bd,
                context_budget_tokens=1600,
                call_llm=flaky_llm,
            )
            self.assertTrue(res2["ok"])
            self.assertTrue(res2["compacted"])
            self.assertIn("[压缩对话]", res2["summary"])

            # 验证服务端 /api/assistant/chat 支持 summary 入参并透传压缩字段
            with patch.object(s, "_call_readonly_claude", side_effect=fake_llm):
                api_res = asyncio.run(s.assistant_chat(
                    s.AssistantChatReq(message="继续", history=long_hist[:2], summary="旧记忆")
                ))
            self.assertTrue(api_res["ok"])
            self.assertEqual(api_res["summary"], "旧记忆")
            self.assertIn("context", api_res)


if __name__ == "__main__":
    unittest.main()
