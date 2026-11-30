"""Run the project smoke tests, framework suite, or competition-workspace checks."""
import argparse
import os
from pathlib import Path
import sys
import unittest

from .workspace_cases import WORKSPACE_ENV, is_workspace_case


ROOT = Path(__file__).resolve().parent
QUICK = (
    "test_data_freeze",
    "test_figure_legend_layout",
    "test_figure_lock",
    "test_figure_map_binding",
    "test_panel_readiness",
    "test_problem_contract_v2",
    "test_result_contract",
    "test_stage_catalog",
    "test_stage_documents",
    "test_time_grid",
    "test_doc_drift",
    "test_skill_style",
    "test_workflow.WorkflowTests.test_unknown_verdict_is_not_pass",
    "test_workflow.WorkflowTests.test_old_analysis_approval_cannot_override_new_review",
    "test_workflow.WorkflowTests.test_nonzero_exit_with_report_is_execution_failure",
    "test_workflow.WorkflowTests.test_missing_gate_report_never_collects",
    "test_workflow.WorkflowTests.test_a_passing_gate_still_mirrors_and_packages",
)


def cases(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from cases(test)
        else:
            yield test


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--quick", action="store_const", const="quick", dest="scope",
                       help="常用契约和驱动冒烟测试（默认）")
    scope.add_argument("--full", action="store_const", const="full", dest="scope",
                       help="全量框架回归，包括真实模板编译和 atlas 渲染")
    scope.add_argument("--workspace", action="store_const", const="workspace", dest="scope",
                       help="依赖对应赛题产物的回归")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)
    selected = args.scope or "quick"
    sys.path.insert(0, str(ROOT))
    loader = unittest.TestLoader()
    if selected != "workspace":
        os.environ.pop(WORKSPACE_ENV, None)
    if selected == "quick":
        suite = loader.loadTestsFromNames(QUICK)
    else:
        if selected == "workspace":
            required = ("reports/CLAIMS.json", "figures/DATA_MANIFEST.json")
            missing = [path for path in required if not (ROOT.parent / path).is_file()]
            if missing:
                parser.error("工作区回归缺少赛题产物 " + "、".join(missing))
            os.environ[WORKSPACE_ENV] = "1"
        suite = loader.discover(str(ROOT))
        if selected == "workspace":
            if loader.errors:
                print("\n".join(loader.errors), file=sys.stderr)
                return 1
            suite = unittest.TestSuite(test for test in cases(suite) if is_workspace_case(test))
    print(f"回归范围 {selected}，已选 {suite.countTestCases()} 项", flush=True)
    result = unittest.TextTestRunner(verbosity=2 if args.verbose else 1).run(suite)
    return 0 if result.wasSuccessful() and result.testsRun else 1


if __name__ == "__main__":
    sys.exit(main())
