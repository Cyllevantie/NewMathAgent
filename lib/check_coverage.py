"""Collect checker coverage in the existing gate decision, without a separate ledger."""
from contextvars import ContextVar
from contextlib import contextmanager


STATUSES = {"PASS", "FAIL", "UNVERIFIED", "NOT_APPLICABLE"}
_CURRENT = ContextVar("check_coverage", default=None)


def row(checker, check_id, status, reason, *, required=False):
    """Describe one actual check or a stated applicability boundary."""
    if status not in STATUSES or not str(reason).strip():
        raise ValueError("coverage needs a known status and a nonempty reason")
    return {"checker": checker, "id": check_id, "status": status,
            "reason": str(reason), "required": bool(required)}


def record(item):
    """Publish checker-owned facts to the current gate context when present."""
    if not isinstance(item, dict):
        raise ValueError("coverage row must be an object")
    value = row(item["checker"], item["id"], item["status"], item["reason"],
                required=item.get("required", False))
    current = _CURRENT.get()
    if current is not None:
        current[(value["checker"], value["id"])] = value
    return value


def record_many(items):
    for item in items:
        record(item)


@contextmanager
def capture():
    """Provide an isolated collector for an existing checker report."""
    rows = {}
    token = _CURRENT.set(rows)
    try:
        yield rows
    finally:
        _CURRENT.reset(token)
