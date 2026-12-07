# -*- coding: utf-8 -*-
"""④ 计算后端探测哨兵：1D 串行、2D 限并发、GPU 只在批量大时建议。"""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "skills" / "4Coding-and-computation" / "scripts" / "detect_compute.py"
REF = PROJECT / "skills" / "4Coding-and-computation" / "references" / "compute-backends.md"
SKILL = PROJECT / "skills" / "4Coding-and-computation" / "SKILL.md"


def _load_detector():
    spec = importlib.util.spec_from_file_location("detect_compute", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def run(problem: str, batch: int = 0) -> dict:
    p = subprocess.run(
        [sys.executable, str(SCRIPT), "--problem", problem, "--batch", str(batch)],
        cwd=str(PROJECT), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=30)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


class ComputeBackendTests(unittest.TestCase):
    def test_1d_pde_is_cpu_serial(self):
        d = run("1d-pde")
        self.assertEqual(d["recommended_backend"], "cpu-serial")
        self.assertEqual(d["workers"], 1)

    def test_2d_pde_caps_parallel_workers(self):
        d = run("2d-pde")
        self.assertEqual(d["recommended_backend"], "cpu-parallel")
        self.assertLessEqual(d["workers"], 3)
        self.assertGreaterEqual(d["workers"], 1)

    def test_monte_carlo_backend_is_cpu_or_gpu(self):
        d = run("monte-carlo", 200000)
        self.assertIn(d["recommended_backend"], ("cpu-parallel", "gpu-batched"))
        if d["recommended_backend"] == "gpu-batched":
            self.assertEqual(d["workers"], 1)

    def test_skill_points_to_policy_and_detector(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("compute-backends.md", text)
        self.assertIn("detect_compute.py", text)
        self.assertIn("GPU", text)
        self.assertTrue(REF.is_file())

    def test_cv_ml_and_bootstrap_emit_parallel_env_hints(self):
        for problem in ("cv-ml", "bootstrap"):
            d = run(problem, 5000)
            self.assertEqual(d["recommended_backend"], "cpu-parallel")
            self.assertGreaterEqual(d["workers"], 1)
            self.assertEqual(d["env_hints"].get("OMP_NUM_THREADS"), "1")
            self.assertEqual(d["env_hints"].get("OPENBLAS_NUM_THREADS"), "1")
            self.assertEqual(d["env_hints"].get("MKL_NUM_THREADS"), "1")

    def test_milp_and_lp_recommend_cpu_serial_with_solver_threads(self):
        for problem in ("milp", "lp"):
            d = run(problem)
            self.assertEqual(d["recommended_backend"], "cpu-serial")
            self.assertEqual(d["workers"], 1)
            self.assertEqual(d["env_hints"], {})
            self.assertTrue(any("线程" in r for r in d["reasons"]), d["reasons"])

    def test_cpu_payload_reports_avail_ram_and_caps_by_avail_ram(self):
        d = run("auto")
        self.assertIn("ram_gb", d["cpu"])
        self.assertIn("avail_ram_gb", d["cpu"])
        mod = _load_detector()
        for problem in ("monte-carlo", "cv-ml"):
            backend, workers, _ = mod._recommend(
                problem, 1000, [], {"torch": False, "cupy": False, "jax": False},
                16, 32, 64.0, avail_ram_gb=4.0,
            )
            self.assertEqual(backend, "cpu-parallel")
            self.assertEqual(workers, 2)


if __name__ == "__main__":
    unittest.main()
