"""Batch 4: verify runner-owned execution of selected audit probes."""

import asyncio
import copy
import json
import shutil
import unittest
from unittest.mock import patch

try:
    from test_implementation_contract import _write, make_root, impl
except ImportError:  # allowing python -m unittest regression.test_audit_probe_execution
    from regression.test_implementation_contract import _write, make_root, impl


class AuditProbeExecutionTests(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.contract_path = self.root / impl.CONTRACT_REL
        self.audit_path = self.root / impl.AUDIT_REL
        self.probe_path = self.root / "_tmp/audit_q3.py"
        self.input_path = self.root / "data/probe-input.txt"
        self.entry = "Q3-OT-MAP"
        self.selected_probe = (
            'from pathlib import Path\n'
            'observed = int(Path("data/probe-input.txt").read_text())\n'
            'assert observed % 4 == 0\n'
            'print(f"observed={observed}")\n'
        )

    def _read(self, path):
        return json.loads(path.read_text(encoding="utf-8"))

    def _change(self, path, apply):
        data = self._read(path)
        apply(data)
        _write(path, json.dumps(data, ensure_ascii=False))

    def _select(self):
        self._change(self.contract_path, lambda data: data["entries"][0].update(strength="primary"))
        self._change(self.audit_path, lambda data: data["entries"][self.entry].update(
            probe_inputs=["data/probe-input.txt"], probe_execution={"status": "PASS", "stdout": "claimed run"}))
        _write(self.input_path, "76")
        _write(self.probe_path, self.selected_probe)

    def test_actual_receipt_replaces_claim_and_leaves_supporting_probes_unrun(self):
        self._select()
        def add_contract(data):
            row = dict(data["entries"][0], id="supporting-check", strength="supporting")
            data["entries"].append(row)
        self._change(self.contract_path, add_contract)
        def add_evidence(data):
            data["entries"]["supporting-check"] = copy.deepcopy(data["entries"][self.entry])
        self._change(self.root / impl.EVIDENCE_REL, add_evidence)
        def add_audit(data):
            data["entries"]["supporting-check"] = dict(data["entries"][self.entry],
                                                       independent_probe="_tmp/not-selected.py")
        self._change(self.audit_path, add_audit)
        _write(self.root / "_tmp/not-selected.py", 'from pathlib import Path\nPath("unexpected").touch()\n')

        self.assertEqual(impl.validate(self.root, "audit", require_probe_execution=False), [])
        self.assertEqual(impl.audit_floor(self.root)["status"], "UNVERIFIED")
        self.assertEqual(impl.run_audit_probes(self.root), {self.entry: "PASS"})
        self.assertIsNone(impl.audit_floor(self.root))
        receipt = self._read(self.audit_path)["entries"][self.entry]["probe_execution"]
        self.assertEqual(receipt["entry_id"], self.entry)
        self.assertEqual(receipt["returncode"], 0)
        self.assertEqual(receipt["stdout"].strip(), "observed=76")
        self.assertEqual(receipt["binding"]["code_fingerprint"], impl.code_fingerprint(self.root))
        self.assertIn("data/probe-input.txt", receipt["binding"]["inputs"])
        self.assertFalse((self.root / "unexpected").exists())

    def test_receipt_argv_survives_a_checkout_root_move(self):
        self._select()
        self.assertEqual(impl.run_audit_probes(self.root), {self.entry: "PASS"})
        audit = self._read(self.audit_path)
        receipt = audit["entries"][self.entry]["probe_execution"]
        receipt["argv"][2] = "D:/old/checkout/" + receipt["binding"]["script"]
        _write(self.audit_path, json.dumps(audit, ensure_ascii=False))
        self.assertEqual(impl.audit_probe_execution_issues(self.root), [])

    def test_changed_probe_code_contract_or_input_invalidates_receipt(self):
        self._select()
        impl.run_audit_probes(self.root)
        for path in (self.probe_path, self.input_path, self.root / "code/q3.py", self.contract_path):
            with self.subTest(path=path.name):
                original = path.read_bytes()
                try:
                    path.write_bytes(original + b"\n")
                    self.assertTrue(any("回执已过期" in issue for issue in impl.audit_probe_execution_issues(self.root)))
                    self.assertIsNotNone(impl.mathproof_floor(self.root))
                finally:
                    path.write_bytes(original)

    def test_failing_probe_holds_audit_without_blaming_solver(self):
        self._select()
        _write(self.probe_path, 'print("observed=19")\nraise SystemExit(7)\n')
        self.assertEqual(impl.run_audit_probes(self.root), {self.entry: "FAIL"})
        decision = impl.audit_floor(self.root)
        self.assertEqual(decision["status"], "UNVERIFIED")
        self.assertEqual(decision["reason"], "implementation_audit_probe_unverified")
        self.assertTrue(decision["hold_for_user"])
        self.assertNotIn("target", decision)
        receipt = self._read(self.audit_path)["entries"][self.entry]["probe_execution"]
        self.assertEqual(receipt["returncode"], 7)
        self.assertIn("observed=19", receipt["stdout"])

    def test_timeout_cannot_certify_a_pass(self):
        self._select()
        _write(self.probe_path, "import time\ntime.sleep(2)\n")
        with patch.object(impl.probe_execution, "PROBE_TIMEOUT_SECONDS", 0.2):
            self.assertEqual(impl.run_audit_probes(self.root), {self.entry: "UNVERIFIED"})
        self.assertIn("超时", impl.audit_probe_execution_issues(self.root)[0])

    def test_confirmed_implementation_failure_keeps_existing_route(self):
        self._select()
        self._change(self.audit_path, lambda data: data["entries"][self.entry].update(
            verdict="FAIL", target="code"))
        self.assertEqual(impl.run_audit_probes(self.root), {})
        self.assertEqual(impl.audit_floor(self.root)["target"], "code")

    def test_normal_audit_exit_invokes_runner_before_gate(self):
        try:
            from test_workflow import load_server
        except ImportError:  # pragma: no cover - discover adds the tests directory
            from regression.test_workflow import load_server

        self._select()
        _write(self.root / impl.ENABLED_REL, "{}")
        agent_audit = self.audit_path.read_text(encoding="utf-8")
        server = load_server(self.root)
        stage = server.STAGES[server.STAGE_IDX["audit"]]

        async def run_stage(_prompt, stage_id, cap=None):
            self.assertEqual(stage_id, "audit")
            _write(self.audit_path, agent_audit)
            _write(self.root / "reports/RESULT_AUDIT_REPORT.md", "实际独立审查 " * 32)
            return 0, "", False

        server._call = run_stage
        self.assertEqual(asyncio.run(server.run_stage(stage)), "ok")
        self.assertIsNone(impl.audit_floor(self.root))
        receipt = self._read(self.audit_path)["entries"][self.entry]["probe_execution"]
        self.assertEqual(receipt["stdout"].strip(), "observed=76")
