"""Check the shared mathematical rules against small counterexamples."""
import itertools
import math
import operator
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NORMS = ROOT / "skills/_references/math_modeling_norms.md"
PROOF = ROOT / "skills/10Math-proof-gate/SKILL.md"


class SamplingCertificateTests(unittest.TestCase):
    def setUp(self):
        self.text = NORMS.read_text(encoding="utf-8-sig")
        rule = re.search(r"`m\s*(>=|>|<=|<)\s*E`", self.text)
        self.assertIsNotNone(rule, "The scalar certificate must state its comparison")
        self.compare = {">": operator.gt, ">=": operator.ge,
                        "<": operator.lt, "<=": operator.le}[rule.group(1)]

    def test_safe_endpoints_do_not_certify_an_unsafe_interior(self):
        values = [0.1 - 4 * t * (1 - t) for t in (0, 0.5, 1)]
        self.assertGreater(min(values[0], values[2]), 0)
        self.assertLess(values[1], 0)
        self.assertFalse(self.compare(0.1, 4.0))

    def test_a_reliable_bound_with_sufficient_margin_is_accepted(self):
        self.assertTrue(self.compare(0.4, 0.1))
        self.assertFalse(self.compare(0.1, 0.1))

    def test_nonnegative_constraints_can_allow_equality(self):
        self.assertIn("`m >= E`", self.text)
        self.assertFalse(self.compare(0.0, 0.0))
        self.assertGreaterEqual(0.0 - 0.0, 0.0)

    def test_geometric_error_is_propagated_to_the_constraint(self):
        position_error, lipschitz, margin = 0.02, 10.0, 0.1
        self.assertTrue(self.compare(margin, position_error))
        self.assertFalse(self.compare(margin, lipschitz * position_error))
        self.assertIn("E=L\\varepsilon", self.text)
        self.assertIn("同量纲", self.text)

    def test_sampled_derivative_maximum_is_not_a_global_bound(self):
        derivative = lambda t: 2 * math.pi * math.sin(2 * math.pi * t)
        sampled = max(abs(derivative(t)) for t in (0, 0.5, 1))
        self.assertLess(sampled, 1e-12)
        self.assertGreater(abs(derivative(0.25)), 6)
        self.assertIn("不能直接充当连续全域上界", self.text)

    def test_proof_gate_uses_the_shared_certificate(self):
        text = PROOF.read_text(encoding="utf-8-sig")
        self.assertIn("math_modeling_norms.md", text)
        self.assertIn("标量采样证书", text)
        self.assertNotIn("曲率上界全窗采样取 max", text)
        self.assertNotIn("\\varepsilon(h)+", text)


class StatisticalConditionsTests(unittest.TestCase):
    def test_non_normal_errors_do_not_destroy_ols_unbiasedness(self):
        slopes, intercepts = [], []
        xs = (0.0, 1.0, 2.0)
        for errors in itertools.product((-1.0, 1.0), repeat=len(xs)):
            ys = [1 + 2 * x + e for x, e in zip(xs, errors)]
            mean_y = sum(ys) / len(ys)
            slope = sum((x - 1) * (y - mean_y) for x, y in zip(xs, ys)) / 2
            slopes.append(slope)
            intercepts.append(mean_y - slope)
        self.assertAlmostEqual(sum(slopes) / len(slopes), 2)
        self.assertAlmostEqual(sum(intercepts) / len(intercepts), 1)
        self.assertIn("残差非正态不自动使点估计或预测失效", NORMS.read_text(encoding="utf-8-sig"))

    def test_periodic_chain_has_a_stationary_distribution(self):
        transition = ((0.0, 1.0), (1.0, 0.0))
        step = lambda p: tuple(sum(p[i] * transition[i][j] for i in range(2))
                               for j in range(2))
        self.assertEqual(step((0.5, 0.5)), (0.5, 0.5))
        self.assertEqual(step((1.0, 0.0)), (0.0, 1.0))
        self.assertEqual(step(step((1.0, 0.0))), (1.0, 0.0))
        text = NORMS.read_text(encoding="utf-8-sig")
        self.assertIn("有限状态链至少存在一个平稳分布", text)
        self.assertIn("不可约且非周期", text)

    def test_pearson_is_defined_for_non_gaussian_data(self):
        xs, ys = (-1.0, 0.0, 1.0), (-2.0, 0.0, 2.0)
        corr = sum(x * y for x, y in zip(xs, ys)) / math.sqrt(
            sum(x * x for x in xs) * sum(y * y for y in ys))
        self.assertAlmostEqual(corr, 1)
        text = NORMS.read_text(encoding="utf-8-sig")
        self.assertNotIn("Pearson 要求正态", text)
        self.assertTrue("有限且正的方差" in text, "State the population correlation conditions")


class ProofPremiseTests(unittest.TestCase):
    def test_a_stronger_premise_does_not_certify_the_original_claim(self):
        actual_domain = {-1, 0, 1}
        proof_domain = {0, 1}
        self.assertTrue(all(x >= 0 for x in proof_domain))
        self.assertFalse(all(x >= 0 for x in actual_domain))
        self.assertFalse(actual_domain <= proof_domain)
        text = PROOF.read_text(encoding="utf-8-sig")
        self.assertIn("实际前提蕴含复推前提", text)
        self.assertNotIn("任何等价/更强前提下都成立", text)


if __name__ == "__main__":
    unittest.main()
