"""Mark checks that intentionally need generated competition artifacts."""
import os
import unittest


WORKSPACE_ENV = "FMA_REGRESSION_WORKSPACE"


def workspace_case(test):
    test.requires_competition_workspace = True
    return unittest.skipUnless(
        os.environ.get(WORKSPACE_ENV) == "1",
        "需要对应赛题的工作区产物；用 python -m regression --workspace",
    )(test)


def is_workspace_case(test):
    cls = type(test)
    method = getattr(cls, test._testMethodName, None)
    return (getattr(cls, "requires_competition_workspace", False)
            or getattr(method, "requires_competition_workspace", False))
